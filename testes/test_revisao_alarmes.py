"""O ciclo de vida dos alarmes (titular, 25/10/2026): o que se resolveu é fechado; o que não se resolveu fica aceso."""
from eldorado.base.cerebro.revisao_alarmes import revisar
from eldorado.base.nucleo.eventos import criar


def test_os_alarmes_resolvidos_sao_fechados(bancos, gravador):
    ev = lambda m, msg, em: criar("alarme.aberto", "t", {"gravidade": "alta", "modulo": m, "mensagem": msg, "aberto_em": em})  # noqa: E731
    assert gravador.aplicar([
        ev("workflow:passagem", "o nó encaminhar falhou depois de 1 tentativa(s): AttributeError", "2026-10-24T01:00:00+00:00"),
        ev("workflow:passagem", "o nó farol falhou depois de 1 tentativa(s): ValueError", "2026-10-24T01:00:00+00:00"),
        ev("gravador", "evento recusado (livro.unido, x): biblioteca.uniao: IntegrityError: UNIQUE constraint failed", "2026-10-25T00:00:00+00:00"),
        ev("gravador", "evento recusado (livro.criado, y): CHECK constraint failed", "2026-10-25T00:00:00+00:00")]).ok
    c = bancos["cerebro"]
    c.execute("INSERT INTO execucao(id, workflow, versao, inicio, estado) VALUES ('e', 'passagem', 1, '2026-10-25T00:00:00+00:00', 'concluida')")
    c.execute("INSERT INTO execucao_passo VALUES ('e', 1, 'encaminhar', 'concluido', NULL, NULL, '2026-10-25T01:00:00+00:00')")
    c.commit()
    fechados = {msg for (i, msg) in [(i, c.execute("SELECT mensagem FROM alarme WHERE id = ?", (i,)).fetchone()[0]) for i, _ in revisar(c)]}
    assert any("encaminhar" in m for m in fechados) and any("UNIQUE" in m for m in fechados)          # resolvidos
    assert not any("farol" in m for m in fechados) and not any("CHECK" in m for m in fechados)       # não resolvidos: abertos


def test_o_veredito_recusado_fecha_quando_o_lote_e_importado(tmp_path):
    """08/11/2026: o alarme «veredito de documentos recusado (R41)» do lote de 05/11 ficava aceso para sempre."""
    import sqlite3

    from eldorado.base.cerebro.revisao_alarmes import revisar
    c = sqlite3.connect(":memory:")
    c.executescript("CREATE TABLE execucao_passo(no TEXT, estado TEXT, em TEXT); CREATE TABLE alarme(id INTEGER, modulo TEXT, mensagem TEXT, "
                    "aberto_em TEXT, fechado_em TEXT);")
    c.execute("INSERT INTO alarme VALUES (1, 'expurgo', 'veredito de documentos recusado (R41, nada parcial): 158 de 172 grupos do "
              "lote-chrome-documentos-2026-11-05-auto', '2026-11-07T17:51:40+00:00', NULL)")
    assert revisar(c, tmp_path) == []
    (tmp_path / "vereditos" / "importados").mkdir(parents=True)
    (tmp_path / "vereditos" / "importados" / "veredito-lote-chrome-documentos-2026-11-05-auto.json").write_text("{}")
    assert [a for a, _ in revisar(c, tmp_path)] == [1]


def test_a_recepcao_parada_fecha_quando_todos_os_livros_seguiram():
    """03/12/2026 (al-8133): o aviso da recepção parada já trazia a solução (os livros seguiram) e ficava aceso para sempre."""
    import sqlite3

    from eldorado.base.cerebro.revisao_alarmes import revisar
    c = sqlite3.connect(":memory:")
    c.executescript("CREATE TABLE execucao_passo(no TEXT, estado TEXT, em TEXT); CREATE TABLE alarme(id INTEGER, modulo TEXT, mensagem TEXT, "
                    "aberto_em TEXT, fechado_em TEXT);")
    c.execute("INSERT INTO alarme VALUES (1, 'cartorio', '8 livro(s) parado(s) na recepção há mais de 24 h (8 seguiram à preparação): "
              "op-bdda6f400ec9 (desde 2026-11-05T17:17, entrou por: o prazo está aberto)', '2026-11-26T02:28:21+00:00', NULL)")
    c.execute("INSERT INTO alarme VALUES (2, 'cartorio', '3 livro(s) parado(s) na recepção há mais de 24 h (2 seguiram à preparação): "
              "L-1 (desde 2026-11-05T17:17, entrou por: x)', '2026-11-26T02:28:21+00:00', NULL)")
    assert [a for a, _ in revisar(c)] == [1]          # o 2 tem um livro que não seguiu: fica aceso


def test_o_aviso_da_marca_legislativa_fecha_e_outro_item_invalido_fica():
    """03/12/2026 (al-8154): a marca {"lei", "motor"} não chega mais à Pertinência; o aviso antigo dela fecha."""
    import sqlite3

    from eldorado.base.cerebro.revisao_alarmes import revisar
    c = sqlite3.connect(":memory:")
    c.executescript("CREATE TABLE execucao_passo(no TEXT, estado TEXT, em TEXT); CREATE TABLE alarme(id INTEGER, modulo TEXT, mensagem TEXT, "
                    "aberto_em TEXT, fechado_em TEXT);")
    c.execute("INSERT INTO alarme VALUES (1, 'pertinencia', \"item inválido separado na Pertinência (ValidationError: Object missing "
              "required field `id`); origem: congresso-nacional; conteúdo: {'lei': 'leg-x', 'motor': 'congresso-nacional'}\", "
              "'2026-11-26T09:39:57+00:00', NULL)")
    c.execute("INSERT INTO alarme VALUES (2, 'pertinencia', \"item inválido separado na Pertinência (ValidationError: x); origem: "
              "espiao; conteúdo: {'titulo': 'y'}\", '2026-11-26T09:39:57+00:00', NULL)")
    assert [a for a, _ in revisar(c)] == [1]
