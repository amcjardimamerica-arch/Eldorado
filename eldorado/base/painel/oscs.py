"""As organizações da sociedade civil de Goiás e os financiadores de projetos (R83, titular, 24/12/2026), na aba ao lado do
Ranking de empresas.

A origem são os arquivos de verificacao/oscs/ (o levantamento nas listas oficiais e nos sites); nenhum banco novo (R08). A lista
do site é compacta e a ficha de cada entidade só é baixada ao abrir. O financiador ligado a um motor é MEDIDO na configuração
dos motores a cada publicação, nunca copiado do levantamento (R20)."""
from __future__ import annotations

import gzip
import json
import re
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

PASTA = Path("verificacao") / "oscs"
MOTORES = Path(__file__).parents[2] / "motores" / "canal" / "config"
CHAVES_DE_ENDERECO = {"url", "urls", "enderecos"}
DE_TODOS = {"goias.gov.br", "gov.br", "sites.google.com", "docs.google.com", "instagram.com", "facebook.com", "linktr.ee"}
PUBLICO = ("cnpj", "nome", "razao", "municipio", "area", "natureza", "ano", "fontes", "pago", "site", "contato", "redes", "trajetoria",
           "trajetoria_fonte", "titulos", "projetos", "n_projetos", "recursos", "n_recursos", "apoiadores")
DA_FICHA = ("contato", "redes", "trajetoria", "trajetoria_fonte", "titulos", "projetos", "n_projetos", "recursos", "n_recursos", "apoiadores", "fontes")


def _host(url: str | None) -> str:
    return (urlsplit(str(url or "")).hostname or "").lower().removeprefix("www.")


def _ler(pasta: Path, prefixo: str) -> dict[str, Any]:
    """O levantamento mais recente (o nome termina na data)."""
    for f in sorted(pasta.glob(prefixo + "-20*.json*"), reverse=True):
        bruto = f.read_bytes()
        return json.loads(gzip.decompress(bruto) if f.suffix == ".gz" else bruto)
    return {}


def fontes_dos_motores(config: Path = MOTORES) -> dict[str, list[tuple[str, str]]]:
    """domínio -> [(motor, endereço)] do que os motores leem hoje."""
    saida: dict[str, list[tuple[str, str]]] = {}

    def anda(v: Any, chave: str, motor: str) -> None:
        if isinstance(v, dict):
            for k, x in v.items():
                anda(x, k, motor)
        elif isinstance(v, list):
            for x in v:
                anda(x, chave, motor)
        elif chave in CHAVES_DE_ENDERECO and str(v).startswith("http"):
            saida.setdefault(_host(v), []).append((motor, str(v)))

    for f in sorted(config.glob("*.toml")):
        t = tomllib.loads(f.read_text(encoding="utf-8"))
        anda(t, "", (t.get("motor") or {}).get("nome") or f.stem)
    return saida


def motores_do_financiador(x: dict[str, Any], fontes: dict[str, list[tuple[str, str]]]) -> list[str]:
    """Os motores que leem o site do financiador; nos domínios de muitos donos, só o mesmo endereço."""
    achou = set()
    for u in (x.get("pagina_editais"), x.get("site")):
        h = _host(u)
        achou |= {m for m, e in fontes.get(h, []) if h not in DE_TODOS or e.rstrip("/") == str(u).rstrip("/")}
    return sorted(achou)


def montar(raiz: Path = Path("."), config: Path = MOTORES) -> dict[str, Any]:
    d, f = _ler(raiz / PASTA, "oscs-go"), _ler(raiz / PASTA, "financiadores")
    ents = d.get("entidades") or []
    areas = [a for a, _ in Counter(e["area"] for e in ents).most_common()]
    muns = sorted({e["municipio"] for e in ents})
    nats = sorted({e.get("natureza") or "" for e in ents})
    ia, im, na = ({x: i for i, x in enumerate(v)} for v in (areas, muns, nats))
    linhas, fichas = [], {}
    for e in ents:
        ficha = {k: e[k] for k in DA_FICHA if e.get(k)}
        if set(ficha) - {"fontes"}:
            fichas[e["cnpj"]] = ficha
        s = e.get("site") or {}
        rec = e.get("recursos") or []
        linhas.append([e["cnpj"], e["nome"], e["razao"] if e["razao"].lower() != e["nome"].lower() else "", im[e["municipio"]], ia[e["area"]],
                       na[e.get("natureza") or ""], e.get("ano") or "", e.get("pago") or 0, e.get("n_recursos") or 0, e.get("n_projetos") or 0,
                       s.get("url") or "", 1 if s.get("lido") and s.get("confere") != "não confirmado" else 0,
                       max((r.get("ano") or 0 for r in rec if r["situacao"] in ("pago", "captado")), default=0),   # o último ano PAGO
                       sorted({r["tipo"] for r in rec if r.get("tipo")}), len(e.get("apoiadores") or [])])
    motores = fontes_dos_motores(config)
    fin = [{**{k: v for k, v in x.items() if v not in (None, "", [], {})}, "motores": motores_do_financiador(x, motores)} for x in f.get("financiadores") or []]
    return {
        "oscs_goias.json": {"levantado_em": d.get("levantado_em"), "regra": d.get("regra"), "fontes": d.get("fontes") or [],
                            "total": len(linhas), "areas": areas, "municipios": muns, "naturezas": nats, "linhas": linhas,
                            "contagem": {"com_site": sum(bool(x[10]) for x in linhas), "com_recurso": sum(x[8] > 0 for x in linhas),
                                         "com_valor_pago": sum(x[7] > 0 for x in linhas), "com_projeto": sum(x[9] > 0 for x in linhas)}},
        "oscs_fichas.json": fichas,
        "financiadores.json": {"levantado_em": f.get("levantado_em"), "total": len(fin), "com_motor": sum(bool(x["motores"]) for x in fin), "itens": fin},
    }


def so_publico(dados: dict[str, Any]) -> list[str]:
    """O que não pode ir ao repositório público: campo fora da lista, ou contato que não veio do site da própria entidade."""
    faltas = []
    for e in dados.get("entidades") or []:
        if set(e) - set(PUBLICO):
            faltas.append(f"{e['cnpj']}: {sorted(set(e) - set(PUBLICO))}")
        if e.get("contato") and not (e.get("site") or {}).get("lido"):
            faltas.append(f"{e['cnpj']}: contato sem o site da entidade lido")
        if re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", json.dumps(e, ensure_ascii=False)):
            faltas.append(f"{e['cnpj']}: CPF")
    return faltas
