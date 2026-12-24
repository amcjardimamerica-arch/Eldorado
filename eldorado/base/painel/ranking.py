"""O ranking de empresas (titular, 25/10/2026: a aba "Ranking de empresas" estava zerada: o arquivo ranking_apoiadores.json
era a estrutura vazia do Eldorado0, e ninguém montava o ranking a partir das empresas e incentivos da Biblioteca).

As duas listas:
  destinação tributária  as empresas com incentivo fiscal registrado: o patrocínio pela Lei Rouanet (o Salic, com o valor:
                         verificado) e os maiores contribuintes do ICMS de Goiás (o potencial para o Goyazes e os
                         incentivos estaduais);
  doação e patrocínio    as empresas sem incentivo fiscal registrado (o patrocínio direto, o instituto, o marketing social).
A pontuação (0 a 100, com o motivo) é a do impacto social comprovado (R74, impacto_social.py), igual nas duas listas.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from . import impacto_social
from .porte_fiscal import aplicar as aplicar_porte

LEIS = [
    {
        "chave": "rouanet",
        "nome": "Lei Rouanet (cultura)",
        "curto": "Rouanet",
        "lei": "Lei 8.313/1991",
        "orgao": "MinC / Salic",
        "teto": "4% do IRPJ devido (Lucro Real)",
        "porta": "o projeto aprovado no Salic; a empresa patrocina e deduz",
        "cor": "#D63A6B",
    },
    {
        "chave": "goyazes",
        "nome": "Lei Goyazes (cultura, Goiás)",
        "curto": "Goyazes",
        "lei": "Lei estadual 13.613/2000",
        "orgao": "Secult-GO",
        "teto": "parte do ICMS devido",
        "porta": "o projeto aprovado no Goyazes; a empresa contribuinte do ICMS-GO patrocina",
        "cor": "#B8860B",
    },
    {
        "chave": "esporte",
        "nome": "Lei de Incentivo ao Esporte",
        "curto": "Esporte",
        # 17/11/2026 (C-21): a Lei 11.438/2006 foi revogada pela Lei Complementar 222, de 26/11/2025, que tornou o incentivo
        # permanente e eleva a dedução do IRPJ a 3% a partir do ano-calendário de 2028
        "lei": "Lei Complementar 222/2025 (antes, Lei 11.438/2006)",
        "orgao": "Ministério do Esporte",
        "teto": "2% do IRPJ devido (3% a partir de 2028)",
        "porta": "o projeto aprovado na LIE",
        "cor": "#7CB518",
    },
    {
        "chave": "pronon",
        "nome": "PRONON (oncologia)",
        "curto": "PRONON",
        "lei": "Lei 12.715/2012",
        "orgao": "Ministério da Saúde",
        "teto": "1% do IRPJ devido",
        "porta": "a instituição credenciada no PRONON",
        "cor": "#2F79D0",
    },
    {
        "chave": "pronas",
        "nome": "PRONAS/PCD (pessoa com deficiência)",
        "curto": "PRONAS",
        "lei": "Lei 12.715/2012",
        "orgao": "Ministério da Saúde",
        "teto": "1% do IRPJ devido",
        "porta": "a instituição credenciada no PRONAS/PCD",
        "cor": "#12A5B5",
    },
    {
        "chave": "fia",
        "nome": "Fundo da Infância e da Adolescência",
        "curto": "FIA",
        "lei": "ECA, art. 260",
        "orgao": "os conselhos de direitos",
        "teto": "1% do IRPJ devido",
        "porta": "o depósito no fundo do conselho, com o projeto chancelado",
        "cor": "#E0A100",
    },
    {
        "chave": "idoso",
        "nome": "Fundo da Pessoa Idosa",
        "curto": "Idoso",
        "lei": "Lei 12.213/2010",
        "orgao": "os conselhos da pessoa idosa",
        "teto": "1% do IRPJ devido",
        "porta": "o depósito no fundo do conselho",
        "cor": "#8C6D3F",
    },
]
ORIGEM_TRIB, ORIGEM_DOA = "destinação tributária", "doação e patrocínio"
# 24/12/2026 (titular: "inclua a opção ESG nas empresas de patrocínio e de destinação tributária"): a opção ESG de cada empresa,
# igual nas duas listas. A empresa que ninguém pesquisou fica sem opção; a pesquisada cujo site não foi lido fica «não verificado»
# (R45: sem leitura, nenhuma conclusão, nem a de que cabe criar).
ESG_OPCOES = ("ESG declarado", "cabe criar ESG", "ESG não verificado")
_ESG_DA_PESQUISA = {"ESG declarado": ESG_OPCOES[0], "ações sociais sem programa": ESG_OPCOES[1], "nada encontrado": ESG_OPCOES[1],
                    "não verificado": ESG_OPCOES[2]}
_ESG_NEGA = re.compile(r"(?i)\bn[ãa]o\b|nenhum|\bsem\b|prov[áa]vel|a confirmar|pr[óo]pria entidade|^\W*$")
_ESG_PAGINA = re.compile(r"(?i)sustent|sustain|\besg\b|\basg\b|social|impact|respons|\bcsr\b|commitment|governan")
_ESG_INSTITUTO = re.compile(r"(?i)institut|funda[çc]|foundation|fondation")
_DO_PERFIL = ("pagina_esg", "relatorio_sustentabilidade", "instituto_ou_fundacao", "pesquisado_em")
NIVEIS = {"Destinadora ativa": 1, "Grande contribuinte do ICMS": 2, "Parceira social": 3, "A qualificar": 5}


def _din(v: float) -> str:
    return f"R$ {v / 1e6:.1f} mi".replace(".", ",") if v >= 1e6 else f"R$ {round(v / 1e3)} mil" if v >= 1e3 else f"R$ {v:.0f}"


def esg_da_empresa(pesquisa: dict | None, perfil: tuple | None) -> dict[str, Any] | None:
    """A opção ESG da empresa, com a prova: a da pesquisa das empresas de Goiás; na falta dela, a do perfil (a página de ESG, o
    relatório ou o instituto encontrados). None = ninguém pesquisou."""
    g = pesquisa or {}
    opcao = _ESG_DA_PESQUISA.get(g.get("esg") or "")
    if opcao == ESG_OPCOES[1] and not g.get("site_conferido_por"):   # há notícia de ação social, mas ninguém leu o site da empresa
        opcao = ESG_OPCOES[2]
    if opcao:
        e = {"opcao": opcao, "achado": g["esg"], **{k: g.get(k) for k in ("tipo", "resumo", "prova", "programa", "argumento", "em")}}
        return {k: v for k, v in e.items() if v}
    if not perfil:
        return None
    pagina, relatorio, instituto, em = perfil
    for txt, vale, tipo in ((pagina, _ESG_PAGINA, "página"), (relatorio, _ESG_PAGINA, "relatório"), (instituto, _ESG_INSTITUTO, "instituto")):
        if txt and vale.search(txt) and not _ESG_NEGA.search(txt):
            return {"opcao": ESG_OPCOES[0], "achado": ESG_OPCOES[0], "tipo": tipo, "prova": str(txt)[:300], "em": str(em or "")[:10]}
    return {"opcao": ESG_OPCOES[2], "achado": "não verificado", "resumo": "A pesquisa não achou página de ESG; falta ler o site da empresa.",
            "em": str(em or "")[:10]}


def _dar_nota(sociais: list[dict[str, Any]]) -> None:
    """R74: a nota do impacto social. A nota é da empresa (R61): a linha com mais provas, a matriz no empate, recebe a soma dos
    estabelecimentos do mesmo CNPJ de oito dígitos; as outras linhas ficam só com as próprias provas."""
    grupos: dict[str, list[dict]] = defaultdict(list)
    for x in sociais:
        x["nota"] = impacto_social.nota(x["provas"], x["programa"], x["perfil"])
        c = re.sub(r"\D", "", str(x["e"]["cadastro"].get("cnpj") or ""))
        if len(c) in (8, 14):
            grupos[c[:8]].append({**x, "matriz": c[8:12] == "0001", "x": x})
    for g in grupos.values():
        if len(g) < 2:
            continue
        dona = max(g, key=lambda y: (y["nota"]["base"], y["matriz"]))
        pv = dona["provas"]
        for y in g:
            if y is not dona:
                pv = impacto_social.juntar(pv, y["provas"])
        prog = max((y["programa"] for y in g), key=lambda t: t[0])
        perfil = next((y["perfil"] for y in g if impacto_social.em_goias(y["perfil"])), dona["perfil"])
        dona["x"]["nota"], dona["x"]["provas"] = impacto_social.nota(pv, prog, perfil), pv
    for x in sociais:
        x["e"]["pontuacao"], x["e"]["pontos_lista"] = x["nota"], x["nota"]["base"]
        x["e"]["valor_social"] = round(max(sum(x["provas"]["por_lei"].values()), x["provas"]["declarado"]))


def montar(bib: sqlite3.Connection, molde) -> dict[str, Any]:
    fmt = bib.row_factory
    bib.row_factory = None
    try:
        from ..especial.ativas import ativas as _ativas
        tem_ficha = "ficha" in {r[1] for r in bib.execute("PRAGMA table_info(empresa)")}
        empresas = bib.execute(
            "SELECT cnpj, razao_social, nome_fantasia, uf, municipio_ibge, porte, atividade_principal, regime_tributario, site, "
            "descoberta_por, " + ("ficha" if tem_ficha else "NULL") + " FROM empresa WHERE " + _ativas(bib)   # R61: sem as excluídas
        ).fetchall()
        inc = defaultdict(list)
        for cnpj, lei, ano, valor, comprovado, fonte in bib.execute("SELECT cnpj, lei, ano, valor, comprovado, fonte FROM incentivo"):
            inc[cnpj].append({"lei": lei, "ano": ano, "valor": valor, "comprovado": bool(comprovado), "fonte": fonte})
    except sqlite3.Error:
        empresas, inc = [], {}
    try:
        cur = bib.execute("SELECT * FROM empresa_perfil")
        nomes = [c[0] for c in cur.description]
        perfis = {x["cnpj"]: x for x in (dict(zip(nomes, linha, strict=True)) for linha in cur)}
    except sqlite3.Error:                                         # o banco antigo, sem os perfis
        perfis = {}
    finally:
        bib.row_factory = fmt
    saida, sociais = [], []
    for cnpj, razao, fantasia, uf, mun, porte, atividade, regime, site, por, ficha in empresas:
        regs = inc.get(cnpj, [])
        rou = [x for x in regs if (x["lei"] or "").lower() == "rouanet"]
        icms = [x for x in regs if (x["lei"] or "").upper() == "ICMS"]
        valor_rou = max((x["valor"] or 0 for x in rou), default=0)     # 24/12/2026: a mesma soma do Salic, lida em três varreduras, contava três vezes
        nivel = (
            "Destinadora ativa" if rou else "Grande contribuinte do ICMS" if icms else "Parceira social" if por == "importacao" else "A qualificar"
        )
        programas = (
            [{"chave": "rouanet", "verificado": True, "historico": True, "prova": f"Salic · {_din(valor_rou)}"}]
            if rou
            else []
        ) + ([{"chave": "goyazes", "verificado": False, "historico": False, "prova": "contribuinte do ICMS-GO (o potencial)"}] if icms else [])
        saida.append(
            {
                "uid": cnpj or razao,
                "nome": fantasia or razao,
                "origem": ORIGEM_TRIB if regs else ORIGEM_DOA,
                "site": site,
                "cadastro": {
                    "cnpj": cnpj,
                    "razao_social": razao,
                    "nome_fantasia": fantasia,
                    "uf": uf,
                    "municipio": mun,
                    "porte": porte,
                    "cnae_principal": atividade,
                    "regime": regime,
                },
                "programas": programas,
                "nivel": nivel,
                "nivel_ordem": NIVEIS[nivel],
                "potencial": {"apurou": False},
                "apoia": ", ".join(p["chave"] for p in programas),
                "valor_rouanet": valor_rou,
                "incentivos": [{"lei": x["lei"], "ano": x["ano"], "valor": x["valor"], "fonte": x["fonte"]} for x in regs][:12],
            }
        )
        # a ficha do Eldorado0 (25/10/2026): o cadastro completo, o potencial, o Salic, a avaliação e os programas validados
        try:
            f = json.loads(ficha) if ficha else {}
        except ValueError:
            f = {}
        e0 = f.get("eldorado0") or {}
        e = saida[-1]
        # 24/12/2026: o cadastro da ficha (endereço, telefone, sócios) aparece em toda empresa que o tem, não só na do Eldorado0
        e["cadastro"] = {**(f.get("cadastro") or {}), **{k: v for k, v in e["cadastro"].items() if v}}
        go = f.get("pesquisa_go") or {}
        for k in ("programa", "endereco_da_porta"):
            if go.get(k):
                e[k] = go[k]
        if f.get("porte_fiscal"):                                  # 24/12/2026: a receita, os impostos e o que cabe em cada lei
            e["porte_fiscal"] = f["porte_fiscal"]
        perfil = perfis.get(cnpj)
        esg = esg_da_empresa(go, tuple(perfil.get(k) for k in _DO_PERFIL) if perfil else None)
        if esg:
            e["esg"] = esg
        if e0:
            for k in ("potencial", "salic", "faixa", "via_de_entrada", "condicao"):
                if e0.get(k):
                    e[k] = e0[k]
            prog = {p["chave"]: p for p in (e0.get("programas") or []) if isinstance(p, dict) and p.get("chave")}
            for p in e["programas"]:
                prog.setdefault(p["chave"], p)
            e["programas"] = list(prog.values())
            e["apoia"] = ", ".join(prog)
            if e0.get("origem") in (ORIGEM_TRIB, ORIGEM_DOA):
                e["origem"] = e0["origem"]
            if e0.get("nivel") == "Parceira social":
                e["nivel"], e["nivel_ordem"] = e0["nivel"], 1
            if (e0.get("avaliacao") or {}).get("porta_de_entrada"):
                e["porta_de_entrada"] = e0["avaliacao"]["porta_de_entrada"]
            e["valor_rouanet"] = max(e["valor_rouanet"], float((e0.get("salic") or {}).get("total") or 0))
        if go.get("via_de_entrada"):                               # a porta de entrada pesquisada vale mais que a genérica do Eldorado0
            e["via_de_entrada"] = go["via_de_entrada"]
        sociais.append({"e": e, "provas": impacto_social.provas(regs, f, perfil), "programa": impacto_social.programa(f, perfil, esg), "perfil": perfil})
    _dar_nota(sociais)
    aplicar_porte(saida)                                           # 24/12/2026: o site e o porte valem para toda a empresa
    for e in saida:                                                # o arquivo enxuto: o que se repete fica de fora
        e.pop("incentivos", None)
        e["cadastro"].pop("cnaes_secundarios", None)
        c = e["cadastro"]
        if c.get("a_completar"):                                   # 24/12/2026: o que já chegou sai da lista do que falta
            tem = {"site": e["site"], "cnae": c.get("cnae_principal"), "qsa": c.get("qsa"), "contato": c.get("telefone") or c.get("email")}
            c["a_completar"] = [x for x in c["a_completar"] if not tem.get(x)]
    for origem in (ORIGEM_TRIB, ORIGEM_DOA):
        lista = sorted(
            [e for e in saida if e["origem"] == origem], key=lambda e: (-e["pontos_lista"], -e["valor_social"], -e["valor_rouanet"], e["nome"] or "")
        )  # o desempate: quem mais destinou
        for n, e in enumerate(lista, 1):
            e["n_na_lista"] = e["posicao"] = n
    r = molde("ranking_apoiadores.json")
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    trib = [e for e in saida if e["origem"] == ORIGEM_TRIB]
    doa = [e for e in saida if e["origem"] == ORIGEM_DOA]
    r.update(
        {
            "gerado_em": agora,
            "por_pagina": 100,
            "catalogo_de_leis": LEIS,
            "empresas": sorted(saida, key=lambda e: (e["origem"], e["n_na_lista"])),
            "regra": "R74: a nota de 0 a 100 mede o impacto social comprovado da empresa, igual nas duas listas",
            "total": len(saida),
            "nas_duas_listas": 0,
            "com_cnpj": sum(1 for e in saida if e["cadastro"].get("cnpj")),
            "com_cnae": sum(1 for e in saida if e["cadastro"].get("cnae_principal")),
            "com_site": sum(1 for e in saida if e["site"]),
            "com_programa": sum(1 for e in saida if e["programas"]),
            "com_potencial": sum(1 for e in saida if any(p["chave"] == "goyazes" for p in e["programas"])),
            "da_base_publica": sum(1 for e in saida if e["programas"]),
            "niveis": dict(sorted({k: sum(1 for e in saida if e["nivel"] == k) for k in {e["nivel"] for e in saida}}.items(), key=lambda kv: -kv[1])),
        }
    )
    for chave, lst, rot in (("destinacao_tributaria", trib, "Destinação tributária"), ("patrocinio_privado", doa, "Doação e patrocínio")):
        r.setdefault("listas", {})[chave] = {
            "rotulo": rot,
            "total": len(lst),
            "paginas": [{"n": i // 100 + 1, "de": i + 1, "ate": min(i + 100, len(lst))} for i in range(0, len(lst), 100)],
            "criterios": [{"chave": k, "rotulo": t, "peso": n, "porque": q} for k, t, n, q in impacto_social.CRITERIOS],
            "teto": 100,
            "confianca_media": round(1 - sum(len(e["pontuacao"]["a_pesquisar"]) for e in lst) / (5 * len(lst)), 2) if lst else 0,
            "esg": {o: sum(1 for e in lst if (e.get("esg") or {}).get("opcao") == o) for o in ESG_OPCOES},
            "criterios_sem_dado": ["o programa social próprio e os projetos em Goiás das empresas ainda não pesquisadas"],
        }
    return r
