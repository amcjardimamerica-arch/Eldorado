"""A manutenção preditiva do Comandante, do Espião e do Interceptador (24/12/2026). Cada seção é um achado medido na produção.

1. O livro voado espera 30 minutos (R26). Em 7 dias, 54% dos 1.867 voos voltavam ao mesmo livro em menos de 30 minutos: só o livro esgotado era
   segurado, e a volta seguinte começava pelos que tinham acabado de pousar. A vaga fica para os outros livros da fila e, sem eles, o tempo é do
   Espião (R55)."""

import sqlite3
import threading
import time
from types import SimpleNamespace

import pytest

from eldorado.base.cerebro import pilotos_permanentes as PP


# --------------------------------------------------------------------------------- 1. o livro voado espera 30 minutos (R26)
class _Parar(threading.Event):
    """As esperas do laço encurtadas: o ensaio roda em milésimos."""

    def wait(self, timeout=None):
        return super().wait(min(timeout or 0.0, 0.01))


def _voo_de_ensaio(monkeypatch, tmp_path, encaminhar):
    """O voo de verdade, com o livro, a autorização do Comandante e o encaminhamento de ensaio."""
    monkeypatch.setattr(PP, "ENVIADOS_AO_CHROME", {})
    monkeypatch.setattr("eldorado.motores.pilotos.interceptador.carregar",
                        lambda con, ids: [SimpleNamespace(id=i, titulo=f"Edital {i}", faltam=["Valor"]) for i in ids])
    monkeypatch.setattr("eldorado.base.comandante.pilotos.autorizar", lambda *a, **k: {"alvo": k.get("alvo")})
    ctx = {"con": None, "dados": tmp_path, "diario": SimpleNamespace(emitir=lambda *a: None), "enc": SimpleNamespace(encaminhar=encaminhar, interceptador=None)}

    class Vaga:
        def __init__(self, dados=None, eventos=None, k=0):
            self.k, self.feitos, self.ctx = k, 0, None

        def contexto(self):
            return ctx

        def fechar(self):
            pass

    return Vaga


def _laco(monkeypatch, tmp_path, vagas, fila, encaminhar, ate):
    """O laço de verdade do Interceptador (a volta, as vagas e o reabastecimento) até a condição e mais meio segundo: se o Espião o espera, e o que
    ele disse."""
    dito = []
    monkeypatch.setattr(PP, "_Vaga", _voo_de_ensaio(monkeypatch, tmp_path, encaminhar))
    monkeypatch.setattr(PP, "paralelos_agora", lambda: vagas)
    monkeypatch.setattr(PP, "_contexto", lambda dados, diario: (dados, sqlite3.connect(":memory:"), None, None))
    monkeypatch.setattr("eldorado.motores.pilotos.interceptador.fila", fila)
    sqlite3.connect(tmp_path / "biblioteca.db").close()                        # o reabastecimento lê a fila por outra conexão
    parar = _Parar()
    diario = SimpleNamespace(pasta=tmp_path, emitir=lambda tipo, modulo, dados: dito.append(dados))
    fio = threading.Thread(target=PP.voar_interceptador, args=(tmp_path, diario, parar), daemon=True)
    fio.start()
    try:
        limite = time.monotonic() + 10
        while not ate() and time.monotonic() < limite:
            time.sleep(0.01)
        time.sleep(0.5)                                                          # as voltas seguintes: é nelas que o livro voltava
        return PP.INTERCEPTADOR_COM_FILA.is_set(), [d["motivo"] for d in dito if d.get("marcador") == "piloto:interceptador"]
    finally:
        parar.set()
        fio.join(5)


@pytest.mark.parametrize("fim", ["interceptador · plano de voo (3 passos, 1 achados)", "interceptador · adiado (o orçamento da passagem)",
                                 "motor sites-do-terceiro-setor", None])
def test_todo_livro_voado_espera_30_minutos(monkeypatch, tmp_path, fim):
    def encaminhar(lv, ate):
        if fim is None:
            raise RuntimeError("o site derrubou o voo")
        return fim, None

    vaga = _voo_de_ensaio(monkeypatch, tmp_path, encaminhar)()
    if fim is None:
        with pytest.raises(RuntimeError):
            PP._voo_interceptador(vaga, threading.Event(), "L-voado", None, 10)
    else:
        PP._voo_interceptador(vaga, threading.Event(), "L-voado", None, 10)
    pouso = PP.ENVIADOS_AO_CHROME["L-voado"]
    assert "L-voado" in PP._aguardando_chrome(pouso + 29 * 60) and "L-voado" not in PP._aguardando_chrome(pouso + 31 * 60)


def test_a_vaga_liberada_vai_para_o_outro_livro_da_fila_e_depois_para_o_espiao(monkeypatch, tmp_path):
    voados, na_fila = [], [("L-1", False), ("L-2", False), ("L-de-antes", True)]     # o de antes voou há 10 minutos, noutro processo: a Biblioteca o diz

    def encaminhar(lv, ate):
        voados.append(lv.id)
        if lv.id == "L-2":
            na_fila.insert(2, ("L-novo", False))                                 # chega à preparação enquanto os outros voam
        return "interceptador · plano de voo (3 passos, 1 achados)", None

    fila = lambda con, hoje: [SimpleNamespace(id=i, recente=r) for i, r in na_fila]  # noqa: E731
    com_fila, dito = _laco(monkeypatch, tmp_path, 1, fila, encaminhar, lambda: "L-novo" in voados and not PP.INTERCEPTADOR_COM_FILA.is_set())
    assert voados == ["L-1", "L-2", "L-novo"]                                    # cada um uma vez, e nunca o voado há menos de 30 minutos
    assert not com_fila                                                          # sem outro livro, o Espião não espera o Interceptador
    assert dito[-1] == "aguardando: 4 livro(s) na fila, todos voados há menos de 30 minutos"               # a Sala mostra o sinal: ele diz a verdade


def test_a_fila_vazia_continua_a_dizer_que_esta_vazia(monkeypatch, tmp_path):
    leituras = []
    _, dito = _laco(monkeypatch, tmp_path, 1, lambda con, hoje: leituras.append(1) or [], None, lambda: len(leituras) > 1)
    assert set(dito) == {"aguardando: a fila de livros está vazia"}


def test_a_hora_adiante_do_relogio_nao_segura_o_livro(gravador, bancos):
    """A tentativa gravada por uma máquina com o relógio adiantado: o livro ficaria sem voo até essa hora chegar."""
    from datetime import datetime, timedelta, timezone

    from conftest import ev
    from test_linha_cartorio import livro

    from eldorado.motores.pilotos.interceptador import fila
    agora, evs = datetime.now(timezone.utc), []
    for lid, minutos in (("L-agora-ha-pouco", -10), ("L-antes", -40), ("L-adiante", 90 * 24 * 60)):
        em = (agora + timedelta(minutes=minutos)).isoformat(timespec="seconds")
        evs += [*livro(lid, "preparacao", itens=["Objeto"]), ev("tentativa.registrada", livro_id=lid, fase="preparacao", ferramenta="abordagem 12",
                                                                 numero=1, em=em, resultado="{}", proxima_em=None)]
    assert gravador.aplicar(evs).ok
    na_fila = {lv.id: lv.recente for lv in fila(bancos["biblioteca"], agora.date().isoformat())}
    assert na_fila == {"L-agora-ha-pouco": True, "L-antes": False, "L-adiante": False}


def test_o_reabastecimento_nao_traz_o_livro_voado_ha_pouco(monkeypatch, tmp_path):
    voados, leituras, solta = [], [], threading.Event()

    def encaminhar(lv, ate):
        voados.append(lv.id)
        if lv.id == "L-longo":
            solta.wait(5)                                                        # o voo longo segura a volta aberta, com duas vagas livres
        return "interceptador · plano de voo (3 passos, 1 achados)", None

    def fila(con, hoje):
        leituras.append(1)
        PP._marcar_enviado("L-da-volta-anterior")                                # voou na volta anterior, e a Biblioteca ainda não o mostra
        livros = [("L-longo", False)] + ([("L-da-volta-anterior", False), ("L-novo", False), ("L-de-antes", True)] if len(leituras) > 1 else [])
        return [SimpleNamespace(id=i, recente=r) for i, r in livros]

    try:
        _laco(monkeypatch, tmp_path, 3, fila, encaminhar, lambda: "L-novo" in voados)
        assert sorted(voados) == ["L-longo", "L-novo"]                           # as duas vagas correm juntas: a ordem não importa
    finally:
        solta.set()
