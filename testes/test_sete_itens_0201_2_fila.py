"""02/01/2027 (revisão do item 2 do parecer dos motores): a fila das páginas que não abriram.

Com a fila cheia saíam as mais novas, para sempre; e a página que abriu, com o prazo vencido escrito nela, entrava na fila por causa do edital
citado fora do ar e era pedida em todo acionamento."""
from datetime import timedelta

import pytest
import test_sete_itens_0201_2 as base
from test_sete_itens_0201_2 import ABERTA, FORA, HOJE, LISTA, SEM_PRAZO, _pagina, acionar, hoje  # noqa: F401

from eldorado.motores.canal import motor as mm
from eldorado.motores.canal.estado import NAO_ABRIU_DIAS, NAO_ABRIU_MAXIMO

B = "https://fundo.exemplo.org.br"
TODAS = [f"{B}/editais/edital-de-projetos-sociais-{i:03d}/" for i in range(NAO_ABRIU_MAXIMO + 10, 0, -1)]      # a mais nova primeiro


def _n(u):
    return u.rstrip("/")[-3:]


def _lista(links):
    return _pagina("".join(f'<p><a href="{u}">Edital de seleção de projetos sociais {_n(u)}</a></p>' for u in links))


def _pdf(u, onde=B):
    return f"{onde}/arquivos/edital-projetos-sociais-{_n(u)}.html"


def _divulga(u, texto, onde=B):
    return _pagina(f'<p>{texto} <a href="{_pdf(u, onde)}">Edital completo de projetos sociais {_n(u)}</a></p>')


def _dia(acionar, n, site, vezes=1):  # noqa: F811
    """Os achados e os pedidos de um dia com tantos acionamentos."""
    achados, pedidos = [], []
    for _ in range(vezes):
        a, p, _m = acionar(HOJE + timedelta(days=n), site)
        achados, pedidos = achados + a, pedidos + p
    return achados, pedidos


# ------------------------------------------------------------------ a fila cheia
def test_com_a_fila_cheia_nenhuma_se_perde_nem_as_mais_novas(acionar):  # noqa: F811
    site = {LISTA: _lista(TODAS), **dict.fromkeys(TODAS, FORA)}
    _a, _p, m = acionar(HOJE, site)
    assert list(m.estado._nao_abriu("Lista")) == TODAS[:NAO_ABRIU_MAXIMO]                 # ficam as primeiras da lista
    site.update(dict.fromkeys(TODAS, ABERTA))
    achados = [u for n in range(1, 5) for u in _dia(acionar, n, site, 3)[0]]
    assert sorted(achados) == sorted(TODAS)                                               # todas, uma vez só
    assert _dia(acionar, 5, site)[1] == [LISTA]                                           # e a lista volta a ser «sem mudança»


def test_com_o_site_fora_muitos_dias_os_pedidos_sao_poucos_e_nada_se_perde(acionar):  # noqa: F811
    site = {LISTA: _lista(TODAS), **dict.fromkeys(TODAS, FORA)}
    acionar(HOJE, site)
    for n in range(1, 6):
        assert len(_dia(acionar, n, site, 6)[1]) <= 1 + 2 * (10 + 6), n                    # a lista e, com dois pedidos cada, as que não couberam e uma por acionamento
    site.update(dict.fromkeys(TODAS, ABERTA))
    assert sorted(u for n in range(6, 10) for u in _dia(acionar, n, site, 3)[0]) == sorted(TODAS)


def test_a_pagina_que_nao_abriu_passa_na_frente_da_que_so_espera_o_edital(acionar):  # noqa: F811
    espera, fora = TODAS[:NAO_ABRIU_MAXIMO], TODAS[NAO_ABRIU_MAXIMO:]
    site = {LISTA: _lista(TODAS), **{u: _divulga(u, "Veja o prazo no edital.") for u in espera}, **{_pdf(u): FORA for u in espera}, **dict.fromkeys(fora, FORA)}
    _a, _p, m = acionar(HOJE, site)
    assert set(fora) <= set(m.estado._nao_abriu("Lista"))
    site.update(dict.fromkeys(fora, ABERTA))
    assert sorted(_dia(acionar, 1, site)[0]) == sorted(fora)


# ------------------------------------------------------------------ a página que abriu e espera o edital citado
VENCIDAS = ["Inscrições até 10/03/2024.", "Recebimento dos envelopes até 10 de março de 2024, às 17h.", "As inscrições vão de 01/11/2026 a 20/12/2026.",
            "Encerramento das inscrições: 31/12/2026.", "As organizações têm até o dia 20 de dezembro de 2026 para enviar a proposta de inscrição."]
ESPERAM = ["Veja o prazo no edital.", "Inscrições abertas desde 10/12/2026. O prazo está no edital.", "Inscrições a partir de 15/12/2026.",
           "Início das inscrições: 20/12/2026.", "Inscrições até 20/12/2026, prorrogadas.", "Edição anterior: inscrições até 10/03/2024. Edital 2027 no anexo.",
           "As inscrições serão abertas de novo. Na primeira edição, foram até 10/03/2024.", "Prazo de inscrição de 30 dias, contados da publicação de 20/12/2026.",
           "Publicado em 10/12/2026.", "Impugnação do edital até 20/12/2026."]


@pytest.mark.parametrize("texto", VENCIDAS)
def test_a_pagina_que_abriu_com_o_prazo_vencido_nao_entra_na_fila(texto, acionar):  # noqa: F811
    u = TODAS[0]
    site = {LISTA: _lista([u]), u: _divulga(u, texto), _pdf(u): FORA}
    _a, _p, m = acionar(HOJE, site)
    assert not m.estado._nao_abriu("Lista") and "sem prazo de inscrição vigente" in " ".join(m.relatorio)
    assert _dia(acionar, 1, site, 3)[1] == [LISTA]


@pytest.mark.parametrize("texto", ESPERAM)
def test_na_duvida_a_pagina_espera_o_edital(texto, acionar):  # noqa: F811
    u = TODAS[0]
    site = {LISTA: _lista([u]), u: _divulga(u, texto), _pdf(u): FORA}
    acionar(HOJE, site)
    assert _dia(acionar, 1, {**site, _pdf(u): ABERTA})[0] == [u]


def test_setenta_paginas_vencidas_custam_um_pedido_por_dia(acionar):  # noqa: F811
    site = {LISTA: _lista(TODAS), **{u: _divulga(u, "Inscrições até 10/03/2024.") for u in TODAS}, **{_pdf(u): FORA for u in TODAS}}
    acionar(HOJE, site)
    assert _dia(acionar, 1, site, 6)[1] == [LISTA] and _dia(acionar, 2, site, 6)[1] == [LISTA]


def test_o_edital_fora_do_ar_e_pedido_em_intervalos_que_dobram(acionar):  # noqa: F811
    u = TODAS[0]
    site = {LISTA: _lista([u]), u: _divulga(u, "Veja o prazo no edital."), _pdf(u): FORA}
    acionar(HOJE, site)
    assert [n for n in range(1, 32) if _pdf(u) in _dia(acionar, n, site, 2)[1]] == [1, 2, 4, 8, 15, 22, 29]


def test_o_edital_que_abre_depois_de_uma_semana_ainda_e_entregue(acionar):  # noqa: F811
    u = TODAS[0]
    site = {LISTA: _lista([u]), u: _divulga(u, "Veja o prazo no edital."), _pdf(u): FORA}
    for n in range(10):
        acionar(HOJE + timedelta(days=n), site)
    site[_pdf(u)] = ABERTA
    assert [x for n in range(10, 17) for x in _dia(acionar, n, site)[0]] == [u]


def test_o_site_dos_editais_fora_do_ar_recebe_um_pedido_por_acionamento_e_os_outros_seguem(acionar):  # noqa: F811
    outro, boa = "https://arquivos.exemplo.org.br", TODAS[20]
    site = {LISTA: _lista(TODAS[:21]), **{u: _divulga(u, "Veja o prazo no edital.", outro) for u in TODAS[:20]}, **{_pdf(u, outro): FORA for u in TODAS[:20]},
            boa: _divulga(boa, "Veja o prazo no edital."), _pdf(boa): FORA}
    acionar(HOJE, site)
    achados, pedidos = _dia(acionar, 1, {**site, _pdf(boa): ABERTA})
    assert achados == [boa] and sum(p.startswith(outro) for p in pedidos) == 1


def test_a_recusada_por_outro_motivo_sai_da_fila(acionar, monkeypatch):  # noqa: F811
    """A página esperava o edital; no dia seguinte a leitura a recusou por outro motivo (o veto, a data antiga): não fica na fila o dia inteiro."""
    u = TODAS[0]
    site = {LISTA: _lista([u]), u: _divulga(u, "Veja o prazo no edital."), _pdf(u): FORA}
    acionar(HOJE, site)
    monkeypatch.setattr(mm.MotorCanal, "_velha_pela_pagina", lambda *_a: True)
    _a, _p, m = acionar(HOJE + timedelta(days=1), site)
    assert not m.estado._nao_abriu("Lista")


def test_a_pagina_sem_edital_citado_continua_como_antes(acionar):  # noqa: F811
    assert not _dia(acionar, 0, base._site(SEM_PRAZO))[0] and base.PAG not in _dia(acionar, 1, base._site(ABERTA))[1]


# ------------------------------------------------------------------ a segunda revisão: o fim da repetição, e só as que ficaram de fora voltam
def test_o_site_que_bloqueia_de_vez_para_de_ser_pedido_no_fim_do_prazo_da_fila(acionar):  # noqa: F811
    site = {LISTA: _lista(TODAS), **dict.fromkeys(TODAS, FORA)}
    acionar(HOJE, site)
    for n in (1, 20, 44, 45):
        assert len(_dia(acionar, n, site, 3)[1]) > 3, n
    for n in (*range(NAO_ABRIU_DIAS + 1, NAO_ABRIU_DIAS + 4), 92, 138):
        assert _dia(acionar, n, site, 3)[1] == [LISTA], n
    novas = [f"{B}/editais/edital-de-projetos-sociais-{i}/" for i in (901, 902)]          # a lista muda e o site volta: nada ficou preso
    site.update({LISTA: _lista(novas + TODAS), **dict.fromkeys([*novas, *TODAS], ABERTA.replace("31/01/2027", "30/06/2027"))})
    assert sorted(u for n in range(139, 143) for u in _dia(acionar, n, site, 3)[0]) == sorted(novas + TODAS)


def test_na_releitura_as_ja_lidas_e_recusadas_nao_sao_pedidas_de_novo(acionar):  # noqa: F811
    boas = [f"{B}/editais/edital-de-projetos-sociais-{i}/" for i in range(300, 340)]
    site = {LISTA: _lista(boas + TODAS), **dict.fromkeys(boas, SEM_PRAZO), **dict.fromkeys(TODAS, FORA)}
    acionar(HOJE, site)
    for n in range(1, 4):
        assert not set(boas) & set(_dia(acionar, n, site, 3)[1]), n
    site[boas[0]] = ABERTA
    site[LISTA] = _lista([f"{B}/editais/edital-de-projetos-sociais-400/", *boas, *TODAS])  # a lista mudou de verdade: todas são lidas
    assert _dia(acionar, 4, site)[0] == [boas[0]]


def test_quando_o_site_volta_aos_poucos_o_prazo_das_que_ficaram_de_fora_conta_de_novo(acionar):  # noqa: F811
    site = {LISTA: _lista(TODAS), **dict.fromkeys(TODAS, FORA)}
    acionar(HOJE, site)
    site[TODAS[0]] = SEM_PRAZO
    _a, _p, m = acionar(HOJE + timedelta(days=30), site)
    assert m.estado.transbordo("Lista")[0] == HOJE + timedelta(days=30)


@pytest.mark.parametrize("texto", [
    "Lote 1: inscrições até 20/12/2026. Lote 2: conforme o edital.", "Inscrições até 20/12/2026. Errata: o prazo foi ampliado, conforme o edital.",
    "Inscrições até 10/03/2024. Novo edital disponível.", "Inscrições até 20/12/2026. O 2º ciclo está no edital.", "Inscrições até 20/12/2026. O prazo foi estendido.",
    "Inscrições até 20/12/2026. Veja a segunda edição.", "Inscrições até 20/12/2026. A próxima chamada está no edital."])
def test_o_outro_lote_e_o_prazo_ampliado_esperam_o_edital(texto, acionar):  # noqa: F811
    u = TODAS[0]
    site = {LISTA: _lista([u]), u: _divulga(u, texto), _pdf(u): FORA}
    acionar(HOJE, site)
    assert _dia(acionar, 1, {**site, _pdf(u): ABERTA})[0] == [u]
