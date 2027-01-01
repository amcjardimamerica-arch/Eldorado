"""R134 (titular, 01/01/2027, «finalize tudo»): cada motor lê as próprias lições, a lição conta uso e acerto até virar permanente ou ser
arquivada, e quem publica e paga o próprio edital não fica na lista de divulgadores. A lição nunca barra nem tira livro."""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from test_linha_cartorio import livro
from test_motores_espiao_3112 import D, _aplicar

from eldorado.banco.cerebro_db import esquema as cerebro_db
from eldorado.base.aprendizado import licoes_motor as L
from eldorado.base.cartorio import analise_externa as X
from eldorado.base.cerebro import aprendizado as A

AGORA = datetime.now(timezone.utc)
FRIO = "https://www.portal.com.br/blog/nota-{}"


@pytest.fixture
def cer(tmp_path):
    con = cerebro_db.abrir(tmp_path / "cer" / "cerebro.db") if (tmp_path / "cer").mkdir() is None else None
    yield con
    con.close()


def _achado(b, lid, link, motor="site-capta", dec=None, em=None):
    if not b.execute("SELECT 1 FROM livro WHERE id = ?", (lid,)).fetchone():
        b.execute("INSERT INTO livro(id, missao, chave, titulo, situacao, criado_em, atualizado_em) VALUES (?, 'op', ?, 'Edital', 'aguardando', 'x', 'x')",
                  (lid, lid))
    b.execute("INSERT INTO achado(id, motor, encontrado_em, link_divulgacao, titulo, dados, decisao, livro_id) VALUES (?,?,?,?,'Edital','{}','aceito',?)",
              (f"a-{motor}-{lid}", motor, "2026-12-01", link, lid))
    if dec:
        b.execute("INSERT INTO veredito(livro_id, origem, decisao, em) VALUES (?, 'chrome', ?, ?)", (lid, dec, em or (AGORA - timedelta(days=20)).isoformat()))
    b.commit()


def test_o_endereco_da_licao_e_o_site_e_a_primeira_pasta():
    assert A.endereco_da_licao("https://www.Portal.com.br/Blog/nota-1?x=1") == "portal.com.br/blog"
    assert A.endereco_da_licao("https://portal.com.br/nota-1") == "portal.com.br/" == A.endereco_da_licao("https://portal.com.br")
    assert A.endereco_da_licao(None) is None


def test_a_licao_do_motor_nasce_conta_uso_e_acerto_e_vira_permanente(bancos, cer):
    b = bancos["biblioteca"]
    for i in range(A.MOTOR_MIN):
        _achado(b, f"F{i}", FRIO.format(i), dec="descartar")
        _achado(b, f"M{i}", f"https://misto.org.br/editais/{i}", dec="descartar")
        _achado(b, f"I{i}", f"https://so-completa.org.br/x/{i}", motor="interceptador", dec="descartar")
    _achado(b, "M9", "https://misto.org.br/editais/bom", dec="arquivar")                     # edital de verdade: o endereço não é frio
    for i in range(A.MOTOR_MIN - 1):
        _achado(b, f"P{i}", f"https://pouco.org.br/x/{i}", dec="descartar")
    d, q0 = D(), AGORA - timedelta(days=10)
    r = A.usar_licoes_dos_motores(b, cer, d, q0)
    assert (r["frios"], r["novas"], r["lista"]) == (1, 1, {"site-capta": {"portal.com.br/blog": A.MOTOR_MIN}})
    assert [(x["modulo"], x["o_que"]) for x in d.de("aprendizado.registrado")] == [("site-capta", A.LICAO_MOTOR + "portal.com.br/blog")]
    _aplicar(cer, d)
    assert A.usar_licoes_dos_motores(b, cer, D(), q0 + timedelta(hours=2)) is None             # uma vez por dia
    for i in range(3):                                                                         # lidos DEPOIS da lição: 3 usos, 3 acertos
        _achado(b, f"N{i}", FRIO.format(f"n{i}"), dec="descartar", em=(AGORA - timedelta(days=5)).isoformat())
    d = D()
    assert A.usar_licoes_dos_motores(b, cer, d, AGORA - timedelta(days=2))["novas"] == 0
    assert (d.de("aprendizado.usado")[0]["usos"], d.de("aprendizado.usado")[0]["resultado"]) == (3, 1.0)
    _aplicar(cer, d)
    temp = [dict(zip(("id", "modulo", "o_que", "evidencia", "usos", "resultado", "criado_em", "expira_em"), x, strict=True)) for x in cer.execute(
        "SELECT id, modulo, o_que, evidencia, usos, resultado, criado_em, expira_em FROM aprendizado_temporario")]
    assert len(A.Aprendizado(D()).avaliar(temp)["promovidos"]) == 1


def test_um_livro_aproveitado_tira_o_endereco_e_arquiva_a_licao_permanente(bancos, cer):
    b = bancos["biblioteca"]
    for i in range(A.MOTOR_MIN):
        _achado(b, f"F{i}", FRIO.format(i), dec="descartar")
    cer.execute("INSERT INTO aprendizado_permanente(modulo, o_que, promovido_em) VALUES ('site-capta', ?, 'x')", (A.LICAO_MOTOR + "portal.com.br/blog",))
    _achado(b, "BOM", FRIO.format("bom"), dec="valido")
    d = D()
    r = A.usar_licoes_dos_motores(b, cer, d, AGORA)
    assert (r["frios"], r["arquivadas"]) == (0, 1) and d.de("aprendizado.arquivado")[0]["arquivado"] == 1


def _com_licao(b, cer):
    for i in range(A.MOTOR_MIN):
        _achado(b, f"F{i}", FRIO.format(i), dec="descartar")
    d = D()
    A.usar_licoes_dos_motores(b, cer, d, AGORA)
    _aplicar(cer, d)


def test_o_livro_de_outro_motor_ou_de_outro_endereco_nao_leva_o_aviso(bancos, cer):
    b = bancos["biblioteca"]
    _com_licao(b, cer)
    _achado(b, "NOVO", FRIO.format("novo"))
    _achado(b, "DOIS", FRIO.format("dois"))
    _achado(b, "DOIS", "https://fundacao.org.br/edital", motor="site-prosas")
    avisos = A.livros_de_endereco_frio(b, cer)
    assert "NOVO" in avisos and "DOIS" not in avisos and "8 livros de portal.com.br/blog" in avisos["NOVO"]
    assert A.livros_de_endereco_frio(b, cerebro_db.abrir(":memory:")) == {}                     # sem a lista, ninguém muda de lugar


def test_no_lote_do_claude_o_livro_vai_para_o_fim_com_o_aviso_e_continua_nele(gravador, bancos, cer, monkeypatch):
    b = bancos["biblioteca"]
    assert gravador.aplicar(livro("A1", "analise externa") + livro("B1", "analise externa")).ok
    _com_licao(b, cer)
    _achado(b, "A1", FRIO.format("a1"))
    _achado(b, "B1", "https://fundacao.org.br/edital/1")
    antes = [x["livro_id"] for x in X.gerar_lote(b, date.today())["livros"]]
    de_verdade = A.livros_de_endereco_frio
    monkeypatch.setattr(A, "livros_de_endereco_frio", lambda bib: de_verdade(bib, cer))
    lote = X.gerar_lote(b, date.today())["livros"]
    assert sorted(antes) == sorted(x["livro_id"] for x in lote) == ["A1", "B1"]                  # nenhum sai
    assert [x["livro_id"] for x in lote] == ["B1", "A1"] and "não aproveitou nenhum" in lote[1]["licao_do_motor"] and "licao_do_motor" not in lote[0]


def test_sem_informar_o_cerebro_ele_e_lido_ao_lado_da_biblioteca(tmp_path):
    from eldorado.banco.biblioteca import esquema as biblioteca
    b, c = biblioteca.abrir(tmp_path / "biblioteca.db"), cerebro_db.abrir(tmp_path / "cerebro.db")
    _com_licao(b, c)
    _achado(b, "NOVO", FRIO.format("novo"))
    assert "NOVO" in A.livros_de_endereco_frio(b)


# ---------------------------------------------------------------- a lista de trabalho de cada motor
def _licao(con, texto, livro_id, em):
    con.execute("INSERT INTO aprendizado_temporario(modulo, o_que, evidencia, usos, criado_em, expira_em) VALUES ('analise externa', ?, ?, 0, ?, ?)",
                (texto, f"veredito do Chrome para {livro_id} (lote-x)", em.isoformat(), (em + timedelta(days=29)).isoformat()))
    con.commit()


def test_a_lista_de_trabalho_soma_por_motor_e_nao_se_perde_quando_a_licao_vence(bancos, cer, tmp_path):
    b, q0 = bancos["biblioteca"], AGORA - timedelta(days=3)
    _achado(b, "L-1", "https://portal.com.br/1", motor="site-capta")
    _licao(cer, 'Prazo sem ano. | Motor: {"motor": "dou", "perdeu_ou_ruido": "R4", "parametro_novo": "herdar o ano da publicação"}', "L-9", q0 - timedelta(hours=2))
    _licao(cer, "Página de lista virou livro; falar com fulano@exemplo.org.", "L-1", q0 - timedelta(hours=1))
    d = D()
    assert L.atualizar(b, cer, d, tmp_path / "saida", q0) == {"novas": 2, "motores": 2}
    _aplicar(cer, d)
    t = L.trabalho(cer)
    assert t["dou"]["ruido"] == {"R4": 1} and t["dou"]["temas"]["data e edição passada"]["exemplos"][0]["fazer"] == "herdar o ano da publicação"
    assert t["site-capta"]["licoes"] == 1                                                       # sem motor na lição: o que trouxe o livro
    texto = (tmp_path / "saida" / "LICOES-POR-MOTOR.md").read_text(encoding="utf-8")
    assert "## dou" in texto and "fulano@" not in texto and "fulano@" not in json.dumps(t)       # o repositório é público
    assert L.atualizar(b, cer, D(), None, q0 + timedelta(hours=1)) is None                       # uma vez por dia
    cer.execute("DELETE FROM aprendizado_temporario")                                            # venceram
    _licao(cer, 'Outra. | Motor: {"motor": "dou", "perdeu_ou_ruido": "R4 e R9"}', "L-8", AGORA - timedelta(hours=1))
    d = D()
    assert L.atualizar(b, cer, d, None, AGORA)["novas"] == 1
    _aplicar(cer, d)
    assert L.trabalho(cer)["dou"]["licoes"] == 2 and L.trabalho(cer)["dou"]["ruido"] == {"R4": 2, "R9": 1}


def test_o_ciclo_chama_as_duas_e_a_gravacao_leva_a_lista():
    t = Path("eldorado/base/cerebro/aprendizado.py").read_text(encoding="utf-8")
    no = t[t.index("def no_aprendizado"):]
    assert "usar_licoes_dos_motores(bib, cer, contexto.diario)" in no and "atualizar(bib, cer, contexto.diario" in no
    assert " relatorios/aprendizado " in Path("scripts/gravar.sh").read_text(encoding="utf-8")


def test_quem_publica_e_paga_o_proprio_edital_nao_e_divulgador():
    r = json.loads(Path("config/missao/republicadores.json").read_text(encoding="utf-8"))
    todos = {x for v in r.values() if isinstance(v, list) for x in v}
    assert not {"movimentobemmaior.org.br", "movimentoeconomico.com.br"} & todos
    assert {"prosas.com.br", "captadores.org.br", "exame.com"} <= todos                          # a lista continua valendo para os outros
