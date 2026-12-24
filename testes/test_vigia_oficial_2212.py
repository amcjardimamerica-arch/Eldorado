"""A vigília dos sites oficiais por SITE (22/12/2026, auditoria): em 14 dias, 66 de 336 sites oficiais tinham sido abertos e
213 nunca, com 20% do tempo das passagens gasto ali. A fila cortava em 200 livros por ordem de id, pulava o livro que só os
pilotos trouxeram e deixava duas leis sem resposta gastarem 60 s em toda passagem."""
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from eldorado.base.cartorio.leis import acompanhar
from eldorado.base.cerebro import originais as O

AGORA = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


class Motor:
    def __init__(self, con, lento=0.0, quebra=()):
        self.estado, self.visitados, self.lento, self.quebra = SimpleNamespace(con=con, diario=None), [], lento, quebra

    def vigiar_original(self, livro, limite_s=None):
        dom = O.dominio(livro["link_oficial"])
        self.visitados.append(dom)
        time.sleep(self.lento)
        if dom in self.quebra:
            raise ValueError("site com defeito")
        return [dom]


class Registro:
    def __init__(self, **m):
        self.m = m

    def ids(self):
        return sorted(self.m)

    def obter(self, i):
        return self.m[i]


def _bancos(livros, visitas=(), motores=()):
    b, c = sqlite3.connect(":memory:"), sqlite3.connect(":memory:")
    b.executescript("CREATE TABLE livro (id, titulo, orgao, link_oficial, situacao); CREATE TABLE livro_dados (livro_id, origem);"
                    "CREATE TABLE passaporte (livro_id, fase); CREATE TABLE uniao (livro_unido); CREATE TABLE achado (livro_id, motor);")
    for i, (link, fase) in enumerate(livros):
        b.execute("INSERT INTO livro VALUES (?, 'Edital 1/2026', NULL, ?, 'em trabalho')", (f"L{i:04}", link))
        b.execute("INSERT INTO livro_dados VALUES (?, 'confirmado')", (f"L{i:04}",))
        b.execute("INSERT INTO passaporte VALUES (?, ?)", (f"L{i:04}", fase))
    b.executemany("INSERT INTO achado VALUES (?, ?)", motores)
    c.execute("CREATE TABLE motor_mapa_dominio (motor, dominio, verificado_em)")
    c.executemany("INSERT INTO motor_mapa_dominio VALUES (?, ?, ?)", visitas)
    return b, c


def test_todo_site_entra_uma_vez_mesmo_o_livro_so_dos_pilotos_e_alem_dos_duzentos():
    livros = [(f"https://site{i % 300}.org.br/edital/{i}", "arquivo") for i in range(600)] + [("https://fora.org/call", "farol")]
    b, c = _bancos(livros, motores=[("L0600", "espiao")])
    r = Registro(**{"fundacoes-nacionais": Motor(c), "novo-internacional": Motor(c)})
    f, conta = O.fila(b, r, AGORA.isoformat())
    assert conta["sites"] == conta["devidos"] == len(f) == 301 and conta["sem_motor"] == 0
    assert dict((d, m) for d, m, _ in f)["fora.org"] == "novo-internacional"


def test_primeiro_o_nunca_visitado_depois_o_mais_antigo_e_o_da_semana_nao_entra():
    d = lambda n: (AGORA - timedelta(days=n)).isoformat()  # noqa: E731
    livros = [("https://a.org.br/x", "arquivo"), ("https://b.org.br/x", "arquivo"), ("https://c.org.br/x", "arquivo"), ("https://n.org.br/x", "farol"),
              ("https://drive.google.com/x", "arquivo")]
    b, c = _bancos(livros, [("m1", "a.org.br", d(10)), ("m2", "b.org.br", d(30)), ("m1", "c.org.br", d(40)), ("m2", "c.org.br", d(2))])
    r = Registro(m1=Motor(c), m2=Motor(c), **{"fundacoes-nacionais": Motor(c)})
    f, conta = O.fila(b, r, AGORA.isoformat())
    assert [(x, m) for x, m, _ in f] == [("n.org.br", "fundacoes-nacionais"), ("b.org.br", "m2"), ("a.org.br", "m1")]
    assert conta["em_dia"] == 1                                       # o site visitado por qualquer motor na semana está em dia


def test_o_orcamento_vale_e_um_site_quebrado_nao_derruba_os_outros(monkeypatch):
    b, c = _bancos([(f"https://s{i}.org.br/x", "arquivo") for i in range(4)])
    m = Motor(c, quebra={"s1.org.br"})
    achados, conta = O.vigiar(b, Registro(**{"fundacoes-nacionais": m}), 60)
    assert len(achados) == 3 and conta["falhas"] == 1 and len(m.visitados) == 4
    assert O.vigiar(b, Registro(**{"fundacoes-nacionais": m}), 0)[0] == []


def test_a_lei_que_nao_responde_so_e_tentada_na_sua_hora(monkeypatch):
    monkeypatch.setattr("eldorado.base.cartorio.leis._tentadas", {})
    b = sqlite3.connect(":memory:")
    b.execute("CREATE TABLE lei (id, esfera, numero, ementa, situacao, link_oficial, atualizada_em)")
    b.executemany("INSERT INTO lei VALUES (?, 'f', '1', 'e', 'vigente', 'http://x', '')", [(f"lei-{i}",) for i in range(3)])
    lidas = []
    for h in range(24):
        acompanhar(b, SimpleNamespace(emitir=lambda *a: None), lambda u, h=h: lidas.append(h) or None, AGORA.replace(hour=h), so_na_hora=True)
    assert len(lidas) == 3                                            # cada lei, uma hora do dia (antes: as três, nas 24)


def test_a_lei_que_nao_responde_e_tentada_uma_vez_na_sua_hora(monkeypatch):
    """24/12: as passagens da mesma hora tentavam de novo a lei que não responde (até 7 vezes, 30 s cada)."""
    from eldorado.base.cartorio import leis
    monkeypatch.setattr(leis, "_tentadas", {})
    b = sqlite3.connect(":memory:")
    b.execute("CREATE TABLE lei (id, esfera, numero, ementa, situacao, link_oficial, atualizada_em)")
    b.executemany("INSERT INTO lei VALUES (?, 'f', '1', 'e', 'vigente', 'http://x', '')", [(f"lei-{i}",) for i in range(3)])
    lidas = []
    ler = lambda h: acompanhar(b, SimpleNamespace(emitir=lambda *a: None), lambda u: lidas.append(h) or None, h, so_na_hora=True)  # noqa: E731
    for m in range(24 * 6):                                            # uma passagem a cada 10 min, o dia inteiro
        ler(AGORA.replace(hour=m // 6, minute=m % 6 * 10))
    assert len(lidas) == 3
    for h in range(24):                                                # no dia seguinte, tenta de novo
        ler(AGORA.replace(hour=h) + timedelta(days=1))
    assert len(lidas) == 6
