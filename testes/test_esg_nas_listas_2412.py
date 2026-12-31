"""R71 (titular, 24/12/2026): a opção ESG nas empresas de patrocínio e de destinação tributária, igual nas duas listas."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from eldorado.base.painel.dados import _molde
from eldorado.base.painel.ranking import ESG_OPCOES, esg_da_empresa, montar

PAGINA = "".join(Path("eldorado/base/painel/pagina", n).read_text(encoding="utf-8") for n in ("farol-empresas.js", "farol-empresas.css"))   # R112 (31/12/2026): o Ranking mudou para o Farol, com o mesmo código


def _banco():
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE empresa (cnpj TEXT, razao_social TEXT, nome_fantasia TEXT, uf TEXT, municipio_ibge TEXT, porte TEXT, atividade_principal TEXT,
            regime_tributario TEXT, site TEXT, descoberta_por TEXT, ficha TEXT, excluida_em TEXT);
        CREATE TABLE incentivo (cnpj TEXT, lei TEXT, ano INTEGER, valor REAL, comprovado INTEGER, fonte TEXT);
        CREATE TABLE empresa_perfil (cnpj TEXT, pagina_esg TEXT, relatorio_sustentabilidade TEXT, instituto_ou_fundacao TEXT, pesquisado_em TEXT);""")
    for n, esg in enumerate(("ESG declarado", "ações sociais sem programa", "nada encontrado", "não verificado", None)):
        for lista in (0, 1):                                      # a mesma situação nas duas listas
            cnpj = f"{lista}{n}222333000181"
            ficha = json.dumps({"pesquisa_go": {"esg": esg, "resumo": "o resumo", "site_conferido_por": "cnpj"}} if esg else {})
            con.execute("INSERT INTO empresa (cnpj, razao_social, uf, ficha) VALUES (?, ?, 'GO', ?)", (cnpj, f"Empresa {lista}{n}", ficha))
            if lista:
                con.execute("INSERT INTO incentivo VALUES (?, 'ICMS', 2025, NULL, 0, 'x')", (cnpj,))
    return con


def test_as_duas_listas_tem_a_mesma_opcao_esg():
    r = montar(_banco(), _molde)
    for chave in ("destinacao_tributaria", "patrocinio_privado"):
        assert r["listas"][chave]["esg"] == dict(zip(ESG_OPCOES, (1, 2, 1), strict=True)), chave
    assert sum("esg" not in e for e in r["empresas"]) == 2       # a que ninguém pesquisou fica sem opção


def test_sem_leitura_do_site_nunca_se_diz_que_cabe_criar():
    assert esg_da_empresa({"esg": "ações sociais sem programa"}, None)["opcao"] == "ESG não verificado"   # só notícia, site não lido
    assert esg_da_empresa({"esg": "não verificado"}, None)["opcao"] == "ESG não verificado"
    assert esg_da_empresa(None, ("não encontrado", None, "não tem instituto", "2026-11-18"))["opcao"] == "ESG não verificado"
    assert esg_da_empresa(None, ("não encontrado página ESG; menu de sustentabilidade global", None, None, ""))["opcao"] == "ESG não verificado"
    assert esg_da_empresa(None, ("https://www.empresa.com.br/sustentabilidade", None, None, "2026-11-18"))["opcao"] == "ESG declarado"
    assert esg_da_empresa(None, None) is None and esg_da_empresa({}, None) is None
    lida = {"esg": "nada encontrado", "site_conferido_por": "cnpj"}                                      # vale a pesquisa que leu o site
    assert esg_da_empresa(lida, ("https://x/esg", None, None, ""))["opcao"] == "cabe criar ESG"


def test_a_pagina_filtra_e_mostra_a_opcao_esg():
    assert 'id="ep-esg"' in PAGINA and "(e.esg||{}).opcao!==F.esg" in PAGINA and 'window.EMPV.esg=""' in PAGINA
    assert all(f'"{o}"' in PAGINA for o in ESG_OPCOES)           # os nomes da página são os dos dados
    assert PAGINA.count("${_tagEsg(e)") >= 3                     # na coluna própria (R74), no alto da ficha e na seção ESG
    for classe, fundo in (("sim", "#00FF00"), ("criar", "#FFA62B"), ("cinza", "#FFFFFF")):    # uma cor para cada situação
        assert f"background:{fundo}}}" in PAGINA.split(f".ep-tag-esg.{classe}{{")[1][:80], classe


def test_o_que_ja_chegou_sai_da_lista_do_que_falta():
    con = _banco()
    ficha = json.dumps({"cadastro": {"qsa": [{"nome": "Fulana"}], "telefone": None, "a_completar": ["site", "cnae", "qsa", "contato"]}})
    con.execute("INSERT INTO empresa (cnpj, razao_social, uf, site, ficha) VALUES ('99888777000100', 'Empresa X', 'GO', 'https://x.com.br', ?)", (ficha,))
    e = next(e for e in montar(con, _molde)["empresas"] if e["nome"] == "Empresa X")
    assert e["cadastro"]["a_completar"] == ["cnae", "contato"]
