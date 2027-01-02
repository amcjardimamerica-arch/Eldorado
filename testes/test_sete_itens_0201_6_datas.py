"""Item 6 do parecer dos motores, depois da revisão (02/01/2027): a data escrita errada no nome de uma edição não prende o caderno, e o dia que o
site diz não existir conta como resposta na cobrança do número pulado."""
from __future__ import annotations

import re
from datetime import date, timedelta

import pytest

from eldorado.motores.acesso.escada import Indisponivel
from eldorado.motores.descoberta.edicoes import Edicao, acertar_datas, anotar
from testes.test_sete_itens_0201_6 import GOIANIA, GOIAS, Site, caderno, ler, numeros, relogio, site_de_goiania, site_de_goias  # noqa: F401

ZERO = date(2026, 12, 1)


def certa(n: int) -> date:
    return ZERO + timedelta(days=n - 8900)


def nome(n: int, dia: date) -> str:
    return f"/Download/legislacao/diariooficial/2026/do_{dia:%Y%m%d}_{n:09d}.pdf"


@pytest.mark.parametrize("trocada", [
    (8904, date(2027, 12, 5)), (8904, date(2062, 12, 5)), (8904, date(2025, 12, 5)), (8904, date(2026, 12, 15)), (8902, date(2027, 12, 3)), (8900, date(2027, 12, 1))],
    ids=["ano seguinte", "ano 2062", "ano anterior", "dia à frente", "no meio da lista", "a mais antiga da lista"])
def test_a_data_trocada_no_nome_nao_prende_o_caderno(tmp_path, relogio, trocada):  # noqa: F811
    errada = dict([trocada])

    def lista(ate):
        return [nome(n, errada.get(n, certa(n))) for n in range(ate, 8899, -1)]
    estado = {"lista": lista(8904)}
    site = site_de_goiania(estado)
    vieram = numeros(ler(tmp_path, "do-goiania", GOIANIA, site)[0])
    estado["lista"] = lista(8912)
    relogio.dia += timedelta(days=8)
    novas, m = ler(tmp_path, "do-goiania", GOIANIA, site)
    vieram += numeros(novas)
    for _ in range(3):                                              # a fila pede seis por dia
        relogio.dia += timedelta(days=1)
        novas, m = ler(tmp_path, "do-goiania", GOIANIA, site)
        vieram += numeros(novas)
    assert set(vieram) >= {str(n) for n in range(8902, 8913)} and caderno(m)["ultima"] == 8912 and caderno(m)["faltam"] == {}


def caderno_de(*leituras):
    livro = {}
    for hoje, edicoes in leituras:
        anotar(livro, [Edicao(n, d, {}) for n, d in edicoes], hoje)
    return livro


def test_o_ano_trocado_em_janeiro_no_diario_que_mostra_uma_edicao_por_vez():
    """«02/01/2026» escrito em 04/01/2027: a cobrança seguinte procurava nos dias de um ano antes."""
    livro = caderno_de((date(2026, 12, 30), [(500, date(2026, 12, 30))]), (date(2027, 1, 4), [(501, date(2026, 1, 4))]),
                       (date(2027, 1, 7), [(503, date(2027, 1, 7))]))
    assert livro["ultima"] == 503 and livro["faltam"]["502"]["de"] == "2026-12-30" and livro["faltam"]["502"]["ate"] == "2027-01-07"
    livro = caderno_de((date(2027, 1, 4), [(501, date(2027, 1, 4))]), (date(2027, 1, 7), [(503, date(2072, 1, 7))]))
    assert livro["faltam"]["502"]["ate"] and livro["em"] <= "2027-01-07"


def test_a_numeracao_que_recomeca_com_as_duas_listas_na_tela_nao_e_data_errada():
    """Em janeiro as listas dos dois anos são lidas juntas: os números se repetem, e a edição nova é a de data maior."""
    velhas = [(n, date(2026, 1, 1) + timedelta(days=n)) for n in range(1, 251)]
    novas = [(n, date(2027, 1, 1) + timedelta(days=n)) for n in range(1, 6)]
    assert [(e.numero, e.data) for e in acertar_datas([Edicao(n, d, {}) for n, d in velhas + novas], date(2027, 1, 6), 250, velhas[-1][1])] == velhas + novas
    livro = caderno_de((date(2026, 9, 10), velhas), (date(2027, 1, 6), velhas + novas))
    assert livro["ultima"] == 5


def test_a_edicao_com_a_data_do_proximo_dia_util_e_a_sem_data_ficam_como_estao():
    vistas = [Edicao(10, date(2026, 12, 23), {}), Edicao(11, date(2026, 12, 28), {}), Edicao(12, None, {})]
    assert acertar_datas(vistas, date(2026, 12, 23)) == vistas


# ------------------------------------------------------------------ o dia sem edição que responde 404
def goias(edicoes, resposta):
    dentro = site_de_goias(edicoes)

    def responde(u):
        dia = re.search(r"edicoes_from_data/(.*)\.json|data/(.*)\.json", u)
        if dia and not edicoes.get(dia[1] or dia[2]):
            raise Indisponivel(resposta)
        return dentro.responde(u)
    return Site(responde)


@pytest.mark.parametrize(("resposta", "sai"), [("status 404: a página não existe", True), ("status 503", False)])
def test_o_dia_que_nao_existe_conta_como_resposta_e_o_site_fora_do_ar_nao(tmp_path, relogio, resposta, sai):  # noqa: F811
    relogio.dia = date(2026, 12, 11)
    edicoes = {"2026-12-10": [24901], "2026-12-14": [24903]}
    site, pedidos, cobrada = goias(edicoes, resposta), [], []
    for _ in range(12):
        _, m = ler(tmp_path, "do-goias", GOIAS, site)
        pedidos.append(len(site.pedidos))
        cobrada.append("24902" in caderno(m).get("faltam", {}))
        relogio.dia += timedelta(days=1)
    assert cobrada[-1] is not sai
    if sai:                                                         # três dias de resposta, e a cobrança acaba
        assert sum(cobrada) == 2 and pedidos[-1] <= 2
