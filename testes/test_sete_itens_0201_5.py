"""Item 5 do parecer dos motores (autorizado pela titular em 02/01/2027): nenhum município goiano fica sem busca.

Dos 246, só 50 tinham fonte. O que já tem endereço oficial escrito no sistema ganha o site como fonte; o que não tem entra numa busca aberta
por grupo de cidades, todo dia, com a pergunta em rodízio. A relação dos 246 sai do código (canal/cobertura_municipios.py).
"""
from __future__ import annotations

import json
import re
import sqlite3
import tomllib
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from eldorado.motores.canal import motor as M
from eldorado.motores.canal.cobertura_municipios import relacao
from eldorado.motores.descoberta.municipios import citados, goianos
from eldorado.motores.descoberta.pistas import Pista

CONFIG = Path(__file__).resolve().parents[1] / "eldorado/motores/canal/config"
CIDADES = ["Santa Bárbara de Goiás", "Guaraíta", "Santa Isabel"]


def _fontes():
    return tomllib.loads((CONFIG / "prefeituras-50-go.toml").read_text(encoding="utf-8"))["fonte"]


# ------------------------------------------ a relação de cobertura
def test_cada_um_dos_246_municipios_tem_fonte_busca_ou_o_motivo_escrito():
    r = relacao(CONFIG)
    assert len(r) == 246 == len({x["municipio"] for x in r})
    assert not [x["municipio"] for x in r if x["situacao"] not in ("fonte", "busca")]
    assert all(x["motivo"] for x in r if x["situacao"] != "fonte")                 # quem só tem busca diz por que não tem fonte
    por = {x["municipio"]: x for x in r}
    assert por["Guapó"]["situacao"] == por["Maurilândia"]["situacao"] == "fonte"
    assert por["Santa Bárbara de Goiás"]["situacao"] == "busca"                     # sem endereço conhecido: nunca adivinhado
    assert por["Goiânia"]["situacao"] == por["Goiatuba"]["situacao"] == por["Aparecida de Goiânia"]["situacao"] == "fonte"


def test_o_municipio_que_ninguem_cobre_aparece_com_o_motivo(tmp_path):
    (tmp_path / "x.toml").write_text('[motor]\nid = "x"\ngrupo = "Executivo municipal"\n[[fonte]]\nnome = "Guapó — site"\n'
                                     'url = "https://guapo.go.gov.br/"\n', encoding="utf-8")
    por = {x["municipio"]: x for x in relacao(tmp_path)}
    assert por["Guapó"]["situacao"] == "fonte" and por["Ceres"]["situacao"] == "sem fonte" and por["Ceres"]["motivo"]


def test_a_relacao_diz_quem_respondeu_nos_ultimos_7_dias_e_o_erro_de_quem_nao_respondeu():
    con, hoje = sqlite3.connect(":memory:"), date(2027, 3, 10)
    con.execute("CREATE TABLE motor_fonte (motor, nome, leituras, sem_mudanca, achados, aceitos, barrados, falhas, ultimo_erro, ultima, situacao)")
    nome = {f["municipios"][0]: f["nome"] for f in _fontes() if f.get("municipios") and f["tipo"] != "metabusca"}
    for cidade, dias, situacao, erro in (("Guapó", 1, "lida", None), ("Maurilândia", 1, "erro", "tempo esgotado"), ("Ceres", 9, "lida", None)):
        con.execute("INSERT INTO motor_fonte VALUES ('prefeituras-50-go', ?, 1, 0, 0, 0, 0, 0, ?, ?, ?)",
                    (nome[cidade], erro, f"{hoje - timedelta(days=dias)}T12:00:00+00:00", situacao))
    por = {x["municipio"]: x for x in relacao(CONFIG, con, hoje)}
    assert por["Guapó"]["respondeu"] is True and not por["Guapó"]["motivo"]
    assert por["Maurilândia"]["respondeu"] is False and "tempo esgotado" in por["Maurilândia"]["motivo"]
    assert por["Ceres"]["respondeu"] is False and "7 dias" in por["Ceres"]["motivo"]
    assert por["Heitoraí"]["respondeu"] is False and "ainda não" in por["Heitoraí"]["motivo"]


def test_o_endereco_novo_e_do_proprio_municipio_e_cada_cidade_esta_num_lugar_so():
    """Site de um, nome de outro: o erro que mandaria o edital para a cidade errada. E quem tem site não gasta vaga da busca."""
    com_site, na_busca = set(), []
    for f in _fontes():
        for m in f.get("municipios", []):
            assert m in goianos(), m
            if f["tipo"] == "metabusca":
                na_busca.append(m)
                continue
            com_site.add(m)
            letras = re.sub(r"[^a-z]", "", M._sem_acento(m).lower())
            rotulo = urlsplit(f["url"]).hostname.split(".")[-4]
            assert urlsplit(f["url"]).hostname.endswith(".go.gov.br") and letras.startswith(rotulo), (m, f["url"])
    assert len(na_busca) == len(set(na_busca)) and not com_site & set(na_busca)


# ------------------------------------------ o custo por dia
def test_o_custo_diario_novo_e_pequeno():
    novas = [f for f in _fontes() if f.get("municipios")]
    buscas = [f for f in novas if f["tipo"] == "metabusca"]
    assert len(buscas) <= 24 and len(novas) - len(buscas) <= 120
    assert all(len(f["municipios"]) <= 6 and f["exige_prazo"] and len(f["termos_do_dia"]) >= 2 for f in buscas)


# ------------------------------------------ a busca por grupo de cidades
class _Busca:
    """A metabusca sem rede: guarda as perguntas; `pistas` e `relato` são a resposta."""
    pistas: list[Pista] = []
    relato = ["searxng: 3 pista(s), 3 nova(s)"]
    perguntas: list[str] = []
    criadas = 0

    def __init__(self, *a, **k):
        type(self).criadas += 1

    def consultar(self, termos, limite=20):
        type(self).perguntas.append(termos)
        return list(type(self).pistas), list(type(self).relato)


@pytest.fixture()
def motor(tmp_path, monkeypatch):
    def criar(grupos=1, dia=date(2027, 3, 10)):
        _Busca.pistas, _Busca.relato, _Busca.perguntas, _Busca.criadas = [], ["searxng: 3 pista(s), 3 nova(s)"], [], 0
        monkeypatch.setattr(M, "Metabusca", _Busca)
        monkeypatch.setattr(M, "hoje_local", lambda: dia)
        fontes = "".join(f'''[[fonte]]\nnome = "grupo {i}"\nurl = ""\ntipo = "metabusca"\nmunicipios = {json.dumps(CIDADES, ensure_ascii=False)}
termos_do_dia = ["chamamento ({{municipios}}) Goiás", "edital cultura ({{municipios}}) Goiás"]\nexige_prazo = true\n''' for i in range(grupos))
        (tmp_path / "m.toml").write_text('[motor]\nid = "m"\nnome = "m"\ncategoria = "c"\nfinalidade = "f"\n' + fontes +
                                         '[leitura]\npaginas_dos_achados = false\n[lexico]\ntermos = ["edital", "chamamento"]\ntermos_em = "titulo"\n', encoding="utf-8")
        return M.MotorCanal(tmp_path / "m.toml", dados=tmp_path / "d", ponte=tmp_path / "p")
    return criar


def test_a_pergunta_leva_as_cidades_e_muda_de_assunto_a_cada_dia(motor, monkeypatch):
    m = motor()
    for dia in (10, 11, 12):
        monkeypatch.setattr(M, "hoje_local", lambda d=dia: date(2027, 3, d))
        m._descobrir(m.cfg.fonte[0])
    a, b, c = _Busca.perguntas
    assert a == c != b and all('"Santa Bárbara de Goiás" OR "Guaraíta" OR "Santa Isabel"' in q for q in (a, b))


def test_so_fica_a_pagina_que_cita_uma_das_cidades_e_no_maximo_as_primeiras(motor):
    m = motor()
    bom = Pista(titulo="Edital de chamamento público 01/2027", link="https://jornal.exemplo/a", origem="x", resumo="Prefeitura de Santa Bárbara de Goiás")
    _Busca.pistas = [bom, Pista(titulo="Edital de chamamento de Ceres", link="https://jornal.exemplo/b", origem="x"),
                     Pista(titulo="Edital de Santa Isabel abre inscrições", link="https://jornal.exemplo/c", origem="x", resumo="Prefeitura no interior de SP")]
    assert m._descobrir(m.cfg.fonte[0]) == [bom]                                    # Santa Isabel também existe em São Paulo: sem Goiás, não fica
    _Busca.pistas = [Pista(titulo=f"Edital {i} de Guaraíta/GO", link=f"https://jornal.exemplo/{i}", origem="x") for i in range(20)]
    assert len(m._descobrir(m.cfg.fonte[0])) == M.PAGINAS_POR_GRUPO < 10             # as páginas abertas por busca têm teto


def test_a_busca_que_ninguem_respondeu_nao_conta_como_lida(motor):
    """Com todos os buscadores fora do ar, a cidade apareceria coberta sem ninguém ter olhado: fica como erro e tenta de novo."""
    m = motor()
    _Busca.relato = ["searxng: falhou (X: y); descansa 1 min", "ddgs-yahoo: descansando", "marginalia: desligado"]
    assert list(m.buscar(None)) == [] and m.estado._fonte("grupo 0")["situacao"] == "erro"
    _Busca.relato = ["searxng: 0 pista(s), 0 nova(s)"]
    assert list(m.buscar(None)) == [] and m.estado._fonte("grupo 0")["situacao"].startswith("vazia")     # respondeu, e não havia nada


def test_os_grupos_dividem_o_mesmo_descanso_dos_buscadores(motor):
    m = motor(grupos=3)
    list(m.buscar(None))
    assert len(_Busca.perguntas) == 3 and _Busca.criadas == 1                       # a rota que caiu no primeiro grupo não é tentada nos outros


def test_a_busca_por_cidades_exige_prazo_aberto_e_as_outras_fontes_seguem_como_eram(motor):
    m = motor()
    f = m.cfg.fonte[0]
    assert m._lexico_da(f).exige_prazo and m._lexico_da(f).termos == m.cfg.lexico.termos
    assert not m.cfg.lexico.exige_prazo and m._lexico_da(f.model_copy(update={"exige_prazo": False})) is None
    _Busca.pistas = [Pista(titulo="Edital de chamamento de Guaraíta", link="https://jornal.exemplo/1", origem="x", resumo="Goiás")]
    assert list(m.buscar(None)) == []
    _Busca.pistas = [Pista(titulo="Edital de chamamento de Guaraíta", link="https://jornal.exemplo/2", origem="x", resumo="Goiás. Inscrições até 30/03/2027")]
    m2 = motor(dia=date(2027, 3, 11))
    _Busca.pistas = [Pista(titulo="Edital de chamamento de Guaraíta", link="https://jornal.exemplo/2", origem="x", resumo="Goiás. Inscrições até 30/03/2027")]
    assert [a.link_divulgacao for a in m2.buscar(None)] == ["https://jornal.exemplo/2"]


def test_o_nome_da_cidade_no_texto():
    assert citados("PREFEITURA DE GUAPO, Goiás, lança edital", ["Guapó"]) == ["Guapó"]
    assert citados("Edital em Guapore, Goiás", ["Guapó"]) == []                            # a palavra inteira
    assert citados("Edital de Santa Isabel/GO", ["Santa Isabel"]) == ["Santa Isabel"] and citados("Edital de Santa Isabel/SP", ["Santa Isabel"]) == []
    assert citados("Edital 01", ["Panamá"], "https://panama.go.gov.br/edital-01/") == ["Panamá"]
    assert citados("Edital no Panamá", ["Panamá"]) == []                            # a palavra que também é país pede Goiás ao lado
