"""Os números oficiais dos bairros de Goiânia para a justificativa dos planos (titular, 24/12/2026: «Construir nessa ordem»; R78).

A fonte é o Censo 2022 do IBGE. Em Goiânia o IBGE não separa os resultados por bairro, e sim por Unidade Territorial de Planejamento (U.T.P.),
que leva o nome do bairro principal; é isso que o texto do plano diz. Só entram totais publicados, nunca conta de outra fonte. O resultado vai
para verificacao/farol_bairros.json e muda só quando o IBGE publica versão nova.

    python -m eldorado.base.farol.bairros --raiz .
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import urllib.request
import zipfile
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..missao.territorio import _norm

MUNICIPIO, NOME = "5208707", "Goiânia"
PASTA = ("https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/"
         "Agregados_por_SubDistrito_csv/")
FONTE = "IBGE, Censo 2022, resultados por Unidade Territorial de Planejamento de Goiânia"
URL = "https://www.ibge.gov.br/estatisticas/sociais/populacao/22827-censo-demografico-2022.html"
# o que cada coluna soma, pelo dicionário do IBGE
CONTAS = {"basico": {"pop": ("v0001",), "dom": ("v0007",)},
          "demografia": {"mulheres": ("v01008",), "c14": ("v01031", "v01032", "v01033"), "j24": ("v01034", "v01035"), "i60": ("v01040", "v01041")},
          "cor_ou_raca": {"negros": ("v01318", "v01320")},
          "alfabetizacao": {"p15": tuple(f"v{n:05d}" for n in range(644, 657)), "alfab": tuple(f"v{n:05d}" for n in range(748, 761))}}


def nome_do_bairro(utp: str) -> str:
    """Sem a sigla; o IBGE corta o nome comprido em 50 letras, e aqui ele volta inteiro."""
    n = re.sub(r"^U\.?T\.?P\.?\s*", "", utp).strip()
    for a, b in (("Suiça", "Suíça"), ("das Esmer", "das Esmeraldas"), ("Mansões Goian", "Mansões Goianas")):
        n = re.sub(rf"\b{a}\b", b, n)
    return re.sub(r"/Sant$", "", n)


def ler_csv(conteudo: bytes, municipio: str = MUNICIPIO) -> dict[str, dict[str, str]]:
    """Do arquivo do IBGE (um zip com um csv), as linhas do município, pelo código da unidade."""
    z = zipfile.ZipFile(io.BytesIO(conteudo))
    nome = next(n for n in z.namelist() if n.lower().endswith(".csv"))
    linhas = csv.DictReader(io.StringIO(z.read(nome).decode("latin-1")), delimiter=";")
    return {x["CD_SUBDIST"]: {k.lower(): v for k, v in x.items() if k} for x in linhas if str(x.get("CD_SUBDIST") or "").startswith(municipio)}


def _soma(linha: dict[str, str], colunas: tuple[str, ...]) -> int | None:
    """A soma das colunas; se o IBGE escondeu uma delas (X), não há número."""
    v = [str(linha.get(c, "")).strip() for c in colunas]
    return sum(int(x) for x in v) if all(re.fullmatch(r"\d+", x) for x in v) else None


def montar(tabelas: dict[str, dict[str, dict[str, str]]], agora: datetime) -> dict[str, Any]:
    lista: dict[str, dict[str, Any]] = {}
    for cod, b in tabelas["basico"].items():
        x: dict[str, Any] = {"cod": cod, "nome": nome_do_bairro(b["nm_subdist"])}
        for t, contas in CONTAS.items():
            for k, cols in contas.items():
                x[k] = _soma(tabelas.get(t, {}).get(cod, {}), cols)
        p15, alfab = x.pop("p15"), x.pop("alfab")
        x["nao_alfab"] = p15 - alfab if p15 and alfab and 0 <= p15 - alfab <= p15 * .4 else None
        if not x["pop"] or x["pop"] < 500:                            # unidade sem moradores: o número não diz nada do bairro
            continue
        for parte in re.split(r"/|\be\b(?= [A-Z])|\bou\b", x["nome"]):
            k = _norm(re.sub(r"\s+", " ", parte)).strip()
            if k and k != "zona rural":                                 # «Sul» sozinho é palavra comum: só vale com «setor» na frente
                lista.setdefault(k if len(k) >= 4 else f"setor {k}", {a: c for a, c in x.items() if c is not None})
    return {"fonte": FONTE, "url": URL, "municipio": NOME, "unidade": "unidade de planejamento", "em": agora.date().isoformat(), "lista": lista}


def _abrir(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Eldorado/1.0"}), timeout=300) as f:  # noqa: S310 — endereço fixo do IBGE
        return f.read()


def buscar(abrir: Callable[[str], bytes] = _abrir) -> dict[str, dict[str, dict[str, str]]]:
    """A versão mais nova de cada tabela: o nome do arquivo leva a data quando o IBGE corrige."""
    indice = abrir(PASTA).decode("utf-8", "replace")
    saida = {}
    for t in CONTAS:
        nomes = sorted(set(re.findall(rf'href="(Agregados_por_subdistritos_{t}_BR(?:_\d+)?\.zip)"', indice)))
        if nomes:
            saida[t] = ler_csv(abrir(PASTA + nomes[-1]))
    return saida


def principal(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Os números oficiais dos bairros de Goiânia para o Farol")
    p.add_argument("--raiz", default=".")
    a = p.parse_args(argv)
    destino = Path(a.raiz) / "verificacao/farol_bairros.json"
    x = montar(buscar(), datetime.now(timezone.utc))
    if len(x["lista"]) < 40:
        print("o IBGE não respondeu por inteiro; fica o arquivo de antes")
        return 0 if destino.exists() else 1
    try:                                                             # sem número novo, nada a gravar
        velho = json.loads(destino.read_text(encoding="utf-8"))
        if {**velho, "em": ""} == {**x, "em": ""}:
            return 0
    except (OSError, ValueError):
        pass
    destino.write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("unidades:", len({v["cod"] for v in x["lista"].values()}))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
