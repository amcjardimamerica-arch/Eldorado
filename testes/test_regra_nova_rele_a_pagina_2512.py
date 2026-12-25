"""25/12/2026 (validação diária): mudou o filtro ou o leitor da fonte, a página é relida, mesmo sem mudança no site. Antes a correção só
valia no dia em que o site mudasse (a lista pública do Prosas: «sem mudança» em 45 de 46 leituras)."""
import pytest
from servidor_local import criar_servidor
from test_motor_entrada import montar

PAGINA = '<html><body><a href="/e/1">Edital de chamamento para OSC</a><a href="/e/2">Prêmio para associações culturais</a></body></html>'
FONTE = '[[fonte]]\nnome = "Lista"\nurl = "{base}/lista.html"\ntipo = "pagina"\n'


@pytest.fixture(scope="module")
def site():
    srv, estado = criar_servidor({"/lista.html": (200, PAGINA.encode(), "text/html; charset=utf-8")})
    yield f"http://127.0.0.1:{estado.porta}"
    srv.shutdown()


def _pistas(tmp_path, site, fonte=FONTE, lexico='termos = ["edital"]'):
    m = montar(tmp_path, site, fonte, lexico)
    return m, m._descobrir_bruto(m.cfg.fonte[0])


def test_sem_mudanca_no_site_nem_na_regra_a_pagina_nao_e_relida(tmp_path, site):
    assert len(_pistas(tmp_path, site)[1]) == 2
    assert _pistas(tmp_path, site)[1] is None


def test_o_filtro_novo_rele_a_pagina_uma_vez(tmp_path, site):
    _pistas(tmp_path, site)
    assert len(_pistas(tmp_path, site, lexico='termos = ["edital", "prêmio"]')[1]) == 2
    assert _pistas(tmp_path, site, lexico='termos = ["edital", "prêmio"]')[1] is None


def test_a_assinatura_antiga_vale_e_nao_manda_reler_tudo_no_dia_da_implantacao(tmp_path, site):
    from eldorado.motores.descoberta import vigilancia
    m, _ = _pistas(tmp_path, site)
    m.estado.gravar_assinatura("Lista", vigilancia.assinatura(PAGINA.encode()), "2026-12-24T00:00:00+00:00")
    assert _pistas(tmp_path, site)[1] is None
    assert len(_pistas(tmp_path, site, lexico='termos = ["prêmio"]')[1]) == 2       # e a regra que mudar depois é percebida


def test_a_releitura_pedida_na_fonte_vale_tambem_sobre_a_assinatura_antiga(tmp_path, site):
    from eldorado.motores.descoberta import vigilancia
    m, _ = _pistas(tmp_path, site)
    m.estado.gravar_assinatura("Lista", vigilancia.assinatura(PAGINA.encode()), "2026-12-24T00:00:00+00:00")
    pedida = FONTE + 'releitura = "o leitor melhorou"\n'
    assert len(_pistas(tmp_path, site, pedida)[1]) == 2
    assert _pistas(tmp_path, site, pedida)[1] is None
