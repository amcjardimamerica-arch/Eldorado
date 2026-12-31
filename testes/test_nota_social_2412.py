"""R74 (titular, 24/12/2026): o ESG em coluna própria e a nota 100 só para o alto impacto social."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from eldorado.base.painel import impacto_social as I
from eldorado.base.painel.dados import _molde
from eldorado.base.painel.ranking import montar

PAGINA = Path("eldorado/base/painel/pagina/farol-empresas.js").read_text(encoding="utf-8")   # R116 (31/12/2026): o Ranking mudou para o Farol, com o mesmo código
FORTE = "11222333000181"


def _inc(lei, valor=None, ano=None, fonte="fonte oficial"):
    return {"lei": lei, "valor": valor, "ano": ano, "comprovado": True, "fonte": fonte}


def _nota(incentivos=(), ficha=None, perfil=None, esg=None):
    return I.nota(I.provas(list(incentivos), ficha or {}, perfil), I.programa(ficha or {}, perfil, esg), perfil, hoje=2026)


FORTES = [_inc("Rouanet", 9_000_000), _inc("Esporte", fonte="Esporte — fonte oficial (2023: R$ 500.000, 2024: R$ 500.000, 2025: R$ 400.000, 2026: R$ 100.000)"),
          _inc("Pronon", fonte="PRONON — fonte oficial (2024: R$ 90.000)")]
PERFIL = {"instituto_ou_fundacao": "Instituto Exemplo", "atuacao_goias": "COMPROVADA — projeto/programa em Goiás: Festival"}


def test_so_quem_tem_o_maximo_nos_cinco_criterios_chega_a_100():
    assert sum(c[2] for c in I.CRITERIOS) == 100
    cheia = _nota(FORTES, perfil=PERFIL)
    assert cheia["base"] == 100 and cheia["componentes"] == {k: n for k, _, n, _ in I.CRITERIOS}
    sem_goias = _nota(FORTES, perfil={**PERFIL, "atuacao_goias": "SEM ATUAÇÃO DECLARADA — a pesquisa achou: COMPROVADA por filial"})
    sem_programa = _nota(FORTES, perfil={**PERFIL, "instituto_ou_fundacao": "não encontrado"})
    assert sem_goias["base"] == 85 and sem_programa["base"] == 80


def test_imposto_pago_pat_e_cadastro_nao_dao_ponto():
    n = _nota([_inc("ICMS", ano=2025), _inc("PAT", fonte="adesão ativa no PAT · 155 trabalhadores")])
    assert n["base"] == 0 and n["porque"]
    pequena = _nota([_inc("ICMS", ano=2025), _inc("Rouanet", 39_139)])                      # tinha 100 na nota anterior
    assert pequena["base"] == 15, pequena


def test_a_mesma_soma_lida_tres_vezes_conta_uma():
    pv = I.provas([_inc("Rouanet", 48_000, fonte=f"Salic, varredura {i}") for i in range(3)], {"eldorado0": {"salic": {"total": 48_000}}}, None)
    assert pv["por_lei"] == {"rouanet": 48_000}


def test_o_edital_negado_a_parceria_e_o_grupo_nao_valem_como_programa_proprio():
    assert I.programa({}, {"programas_proprios": "Concurso de redação. Edital próprio: não encontrado."}, None)[0] == 12
    assert I.programa({}, {"instituto_ou_fundacao": "causa social; parceria com Instituto Fulano"}, None)[0] == 0
    assert I.programa({}, {"instituto_ou_fundacao": "Fundação Global (França)"}, None)[0] == 8
    assert I.programa({}, {"programas_proprios": "Edital de patrocínio anual"}, None)[0] == 20
    n = _nota()
    assert "ainda não pesquisado" in n["porque"] and n["a_pesquisar"] == ["programa", "goias"]    # R45: falta pesquisar é dito


def _banco():
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE empresa (cnpj TEXT, razao_social TEXT, nome_fantasia TEXT, uf TEXT, municipio_ibge TEXT, porte TEXT, atividade_principal TEXT,
            regime_tributario TEXT, site TEXT, descoberta_por TEXT, ficha TEXT, excluida_em TEXT);
        CREATE TABLE incentivo (cnpj TEXT, lei TEXT, ano INTEGER, valor REAL, comprovado INTEGER, fonte TEXT);
        CREATE TABLE empresa_perfil (cnpj TEXT, instituto_ou_fundacao TEXT, atuacao_goias TEXT);""")
    ficha = json.dumps({"eldorado0": {"pontos_lista": 100, "pontuacao": {"base": 100}, "origem": "destinação tributária"}})
    for cnpj, nome in ((FORTE, "Forte matriz"), ("11222333000262", "Forte filial"), ("99888777000100", "Só ICMS")):
        con.execute("INSERT INTO empresa (cnpj, razao_social, uf, site, atividade_principal, ficha) "
                    "VALUES (?, ?, 'GO', 'https://x.br', 'Comércio', ?)", (cnpj, nome, ficha))
    for x in FORTES:
        dona = "11222333000262" if x["lei"] == "Pronon" else FORTE
        con.execute("INSERT INTO incentivo VALUES (?, ?, ?, ?, 1, ?)", (dona, x["lei"], x["ano"], x["valor"], x["fonte"]))
    con.execute("INSERT INTO incentivo VALUES ('99888777000100', 'ICMS', 2025, NULL, 1, 'os 500 maiores')")
    con.execute("INSERT INTO empresa_perfil VALUES (?, ?, ?)", (FORTE, *PERFIL.values()))
    return con


def test_a_lista_segue_a_nota_social_e_a_nota_e_da_empresa():
    r = montar(_banco(), _molde)
    n = {e["nome"]: e["pontos_lista"] for e in r["empresas"]}
    assert n["Forte matriz"] == 100 and n["Forte filial"] < 100 and n["Só ICMS"] == 0          # a matriz soma a filial; a nota herdada não vale
    assert next(e for e in r["empresas"] if e["nome"] == "Forte matriz")["n_na_lista"] == 1
    assert all(e["pontuacao"]["porque"] for e in r["empresas"])                                # R20: todo número com o motivo
    assert [c["peso"] for c in r["listas"]["patrocinio_privado"]["criterios"]] == [30, 20, 15, 20, 15]


def test_o_esg_tem_coluna_propria_antes_da_nota():
    cab = PAGINA[PAGINA.index('<div class="ep-cab"'):]
    assert cab.index(">ESG</span>") < cab.index(">Nota social</span>")
    linha = PAGINA[PAGINA.index('<span class="ep-nome"><b>'):]
    assert linha.index('class="ep-cesg"') < linha.index('class="ep-esg"')
    assert "_tagEsg" not in linha[:linha.index("</span>")]                                     # não fica mais junto do nome
