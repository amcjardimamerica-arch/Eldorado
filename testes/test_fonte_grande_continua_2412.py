"""24/12/2026: o AltEditais relia as mesmas 225 páginas recusadas a cada acionamento, batia nos 20 minutos e nunca passava delas
(sem terminar a leitura desde 15/12). A fonte interrompida continua de onde parou, sem reler e sem perder o resto."""
import time

import pytest
from servidor_local import criar_servidor
from test_motor_entrada import montar

LISTA = "".join(f'<a href="/e/{i}">Edital de chamamento para OSC número {i}</a>' for i in range(9))


@pytest.fixture(scope="module")
def site():
    srv, estado = criar_servidor({"/lista.html": (200, f"<html><body>{LISTA}</body></html>".encode(), "text/html; charset=utf-8")})
    yield f"http://127.0.0.1:{estado.porta}"
    srv.shutdown()


def _acionar(tmp_path, site, monkeypatch, bons=(8,)):
    """Um acionamento em que cabem 4 páginas; só as `bons` são oportunidade (as outras, lidas e recusadas)."""
    relogio, lidas = [0.0], []
    m = montar(tmp_path, site, '[[fonte]]\nnome = "Lista"\nurl = "{base}/lista.html"\ntipo = "pagina"\n', 'termos = ["edital"]')
    m.cfg = m.cfg.model_copy(update={"acesso": m.cfg.acesso.model_copy(update={"tempo_maximo_s": 35})})
    original = m._achado

    def achado(fonte, pista, n):
        relogio[0] += 10
        i = int(pista.link.rsplit("/", 1)[-1])
        lidas.append(i)
        return original(fonte, pista, n) if i in bons else None

    m._achado = achado
    m._subpaginas = lambda: iter(())
    with monkeypatch.context() as mp:
        mp.setattr(time, "monotonic", lambda: relogio[0])
        entregues = [a.link_divulgacao.rsplit("/", 1)[-1] for a in m.buscar(None)]
    return lidas, entregues, m


def test_a_fonte_interrompida_continua_de_onde_parou(tmp_path, site, monkeypatch):
    l1, e1, m1 = _acionar(tmp_path, site, monkeypatch)
    l2, e2, m2 = _acionar(tmp_path, site, monkeypatch)
    l3, e3, m3 = _acionar(tmp_path, site, monkeypatch)
    assert l1 == [0, 1, 2, 3] and l2 == [4, 5, 6, 7] and l3 == [8]      # antes: [0, 1, 2, 3] para sempre
    assert e1 == e2 == [] and e3 == ["8"]                               # o edital do fim da lista chega
    assert m1.incompleto and m2.incompleto and not m3.incompleto
    assert m3.estado._fonte("Lista")["situacao"] == "lida" and not m3.estado.rodada("Lista")


def test_terminada_a_rodada_a_pagina_recusada_volta_a_ser_lida(tmp_path, site, monkeypatch):
    for _ in range(3):
        _acionar(tmp_path, site, monkeypatch)
    monkeypatch.setenv("ELDORADO_FORCAR", "1")
    m = montar(tmp_path, site, '[[fonte]]\nnome = "Lista"\nurl = "{base}/lista.html"\ntipo = "pagina"\n', 'termos = ["edital"]')
    m.estado.gravar_assinatura("Lista", "a página mudou", "2026-12-24T00:00:00+00:00")
    monkeypatch.setattr(m, "_subpaginas", lambda: iter(()))
    assert len(list(m.buscar(None))) == 8                               # as 8 recusadas são relidas; a entregue não se repete
