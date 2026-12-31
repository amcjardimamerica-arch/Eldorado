"""Os preços de compras públicas para o orçamento dos planos (titular, 24/12/2026: «Construir nessa ordem»; R78).

A fonte é a pesquisa de preços do Compras.gov.br, dados abertos do governo federal. O que buscar e de que se compõe cada item dos planos está
em config/farol_gestao/precos.json. De cada referência fica a mediana e a faixa central (do primeiro ao terceiro quarto) das compras dos últimos
12 meses (ou 24, quando são poucas), em verificacao/farol_precos.json. Só entra a compra cuja descrição diz o que é e cujo preço cabe na faixa
de uma unidade; com poucas compras, ou com preços espalhados demais, a referência fica de fora e o item do plano segue pedindo cotação.

    python -m eldorado.base.farol.precos --raiz .
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import quantiles
from typing import Any

from ..missao.territorio import _norm

BASE = "https://dadosabertos.compras.gov.br/modulo-pesquisa-preco/3_consultarServico"
FONTE = "Compras.gov.br, pesquisa de preços (dados abertos do governo federal)"
PAGINA_DA_FONTE = "https://dadosabertos.compras.gov.br/swagger-ui/index.html"
ESPALHADO = 6.0                                                      # terceiro quarto acima de 6 vezes o primeiro: a compra não é a mesma coisa


def chave(item: str) -> str:
    """A mesma conta de farol-plano.js: sem acento, só letras e números."""
    return re.sub(r"[^a-z0-9]+", " ", _norm(item)).strip()


def _texto(x: dict[str, Any]) -> str:
    """O que a compra diz que é, sem o nome do catálogo, que é igual para todas."""
    d = _norm(re.sub(r"\s+", " ", str(x.get("descricaoDetalhadaItem") or "")))
    cat = _norm(re.sub(r"\s+", " ", str(x.get("descricaoItem") or "")))
    return re.sub(r"\s+", " ", d.replace(cat, " ") if cat else d).strip()


def escolher(compras: list[dict[str, Any]], ref: dict[str, Any]) -> list[dict[str, Any]]:
    """As compras que são mesmo a referência; cada compra conta uma vez por preço."""
    procura, fora, (de, ate) = re.compile(ref["procura"]), re.compile(ref.get("fora") or r"(?!)"), ref["faixa"]
    vistos, saida = set(), []
    for x in compras:
        t, v = _texto(x), x.get("precoUnitario")
        if not isinstance(v, (int, float)) or not de <= v <= ate or not procura.search(t) or fora.search(t):
            continue
        k = (x.get("idCompra"), round(v, 2))
        if k not in vistos:
            vistos.add(k)
            saida.append(x)
    return saida


def _dia(x: dict[str, Any]) -> str:
    """O dia do preço: o do resultado, que é quando ele foi fechado; na falta dele, o da compra."""
    return str(x.get("dataResultado") or x.get("dataCompra") or "")[:10]


def recentes(compras: list[dict[str, Any]], agora: datetime, minimo: int) -> list[dict[str, Any]]:
    """O filtro de data da fonte deixa passar compra antiga: valem as dos últimos 12 meses; com poucas, as dos últimos 24; nunca mais velhas."""
    fica: list[dict[str, Any]] = []
    for dias in (365, 730):
        desde = (agora - timedelta(days=dias)).date().isoformat()
        fica = [x for x in compras if _dia(x) >= desde]
        if len(fica) >= minimo:
            break
    return fica


def resumir(compras: list[dict[str, Any]], minimo: int) -> dict[str, Any] | None:
    v = sorted(float(x["precoUnitario"]) for x in compras)
    if len(v) < minimo:
        return None
    q1, med, q3 = quantiles(v, n=4, method="inclusive")
    if q1 <= 0 or q3 / q1 > ESPALHADO:
        return None
    dias = sorted(_dia(x) for x in compras)
    return {"mediana": round(med, 2), "q1": round(q1, 2), "q3": round(q3, 2), "n": len(v), "de": _mes(dias[0]), "ate": _mes(dias[-1])}


def _mes(d: str) -> str:
    return f"{d[5:7]}/{d[:4]}" if re.match(r"\d{4}-\d\d", d) else ""


def compor(refs: dict[str, dict[str, Any]], nomes: dict[str, str], composicao: dict[str, list[list[Any]]]) -> dict[str, Any]:
    """O preço de cada item dos planos: a soma das referências, só quando todas têm preço. A conta fica escrita na descrição."""
    itens = {}
    for item, partes in composicao.items():
        if not all(r in refs for r, _ in partes):
            continue
        x = {k: round(sum(refs[r][k] * q for r, q in partes), 2) for k in ("mediana", "q1", "q3")}
        meses = [refs[r][k] for r, _ in partes for k in ("de", "ate") if refs[r][k]]
        meses.sort(key=lambda m: (m[3:], m[:2]))
        x |= {"n": sum(refs[r]["n"] for r, _ in partes), "de": meses[0] if meses else "", "ate": meses[-1] if meses else ""}
        if len(partes) > 1 or partes[0][1] != 1:
            x["descricao"] = " + ".join(f"{q} × {nomes[r]} (R$ {refs[r]['mediana']:.2f})".replace(".", ",") for r, q in partes)
        else:
            x["descricao"] = nomes[partes[0][0]]
        itens[chave(item)] = x
    return itens


def baixar(url: str, vezes: int = 4) -> dict[str, Any]:
    for k in range(vezes):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": "Eldorado/1.0", "Accept": "application/json"})
            with urllib.request.urlopen(r, timeout=90) as f:  # noqa: S310 — endereço fixo dos dados abertos
                return json.loads(f.read())
        except (OSError, ValueError, urllib.error.URLError):
            time.sleep(3 * (k + 1))
    return {}


def do_servico(codigo: int, desde: str, abrir: Callable[[str], dict[str, Any]] = baixar, paginas: int = 24) -> list[dict[str, Any]]:
    url = f"{BASE}?codigoItemCatalogo={codigo}&dataCompraInicio={desde}&tamanhoPagina=500&pagina="
    r = abrir(url + "1")
    lista = list(r.get("resultado") or [])
    for p in range(2, min(paginas, int(r.get("totalPaginas") or 1)) + 1):
        lista += abrir(f"{url}{p}").get("resultado") or []
    return lista


def montar(cfg: dict[str, Any], buscar: Callable[[int], list[dict[str, Any]]], agora: datetime) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    codigos = sorted({c for r in cfg["referencias"].values() for c in r["servicos"]})
    with ThreadPoolExecutor(5) as ex:
        por = dict(zip(codigos, ex.map(buscar, codigos), strict=True))
    refs, usadas = {}, {}
    for k, r in cfg["referencias"].items():
        usadas[k] = recentes(escolher([x for c in r["servicos"] for x in por[c]], r), agora, cfg["minimo_de_compras"])
        s = resumir(usadas[k], cfg["minimo_de_compras"])
        if s:
            refs[k] = s
    nomes = {k: r["nome"] for k, r in cfg["referencias"].items()}
    return {"fonte": FONTE, "url": PAGINA_DA_FONTE, "em": agora.date().isoformat(), "referencias": {k: {"nome": nomes[k], **v} for k, v in refs.items()},
            "itens": compor(refs, nomes, cfg["composicao"])}, usadas


def principal(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Os preços de compras públicas para os orçamentos do Farol")
    p.add_argument("--raiz", default=".")
    p.add_argument("--amostra", default="", help="grava aqui a descrição das compras usadas, para conferência")
    a = p.parse_args(argv)
    raiz, agora = Path(a.raiz), datetime.now(timezone.utc)
    cfg = json.loads((raiz / "config/farol_gestao/precos.json").read_text(encoding="utf-8"))
    desde = (agora - timedelta(days=730)).date().isoformat()
    x, usadas = montar(cfg, lambda c: do_servico(c, desde), agora)
    for k, u in usadas.items():
        r = x["referencias"].get(k)
        print(k, len(u), "compras", (r["q1"], r["mediana"], r["q3"]) if r else "sem preço", flush=True)
    if a.amostra:
        campos = ("precoUnitario", "nomeUnidadeMedida", "quantidade", "estado")
        ver = {k: [[*(u.get(c) for c in campos), _texto(u)[:260]] for u in v[:400]] for k, v in usadas.items()}
        Path(a.amostra).write_text(json.dumps(ver, ensure_ascii=False, indent=0), encoding="utf-8")
    destino = raiz / "verificacao/farol_precos.json"
    if len(x["referencias"]) < 5:                                    # a fonte não respondeu: vale o que já estava guardado
        print("a fonte não respondeu; fica o arquivo de antes")
        return 0 if destino.exists() else 1
    destino.write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
