"""31/12/2026 (o teste de carga): o que pesa mais que o acervo quando ele cresce."""
from __future__ import annotations

import sqlite3

from eldorado.banco.biblioteca import esquema


def test_descartar_documento_nao_le_a_biblioteca_inteira(tmp_path):
    """O índice pelo documento: sem ele, cada documento descartado lia todas as certidões e todos os achados, duas vezes."""
    c = esquema.abrir(tmp_path / "biblioteca.db")
    for tabela in ("certidao", "achado"):
        plano = " ".join(r[3] for r in c.execute(f"EXPLAIN QUERY PLAN SELECT 1 FROM {tabela} WHERE documento_id = 1"))
        assert f"{tabela}_documento" in plano, plano


def test_o_banco_da_versao_anterior_ganha_os_indices(tmp_path):
    p = tmp_path / "biblioteca.db"
    c = esquema.abrir(p)
    for i in ("certidao_documento", "achado_documento", "uniao_unido"):
        c.execute(f"DROP INDEX {i}")
    c.execute("PRAGMA user_version = 20")
    c.commit()
    c.close()
    esquema.abrir(p).close()
    nomes = {r[0] for r in sqlite3.connect(p).execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert {"certidao_documento", "achado_documento", "uniao_unido"} <= nomes


def _plano(c, sql, *valores):
    return " ".join(r[3] for r in c.execute("EXPLAIN QUERY PLAN " + sql, valores))


def test_o_veredito_do_livro_nao_le_todos_os_vereditos(tmp_path):
    """Sem o índice pelo livro, cada livro lia a tabela inteira: era a maior parte do tempo de reunir os repetidos com nove estados a mais."""
    c = esquema.abrir(tmp_path / "biblioteca.db")
    for sql in ("SELECT v.decisao FROM veredito v WHERE v.livro_id = ? AND v.origem = 'chrome' ORDER BY v.em DESC, v.id DESC LIMIT 1",
                "SELECT lower(trim(decisao)) FROM veredito WHERE livro_id = ? AND origem LIKE '%chrome%' ORDER BY id DESC LIMIT 1"):
        assert "veredito_livro" in _plano(c, sql, "x"), sql


def test_as_perguntas_sobre_as_passagens_leem_so_a_sua_parte(tmp_path):
    """As mesmas perguntas do código (`edicao.aberturas`, `interceptador.voos_por_livro`, a rede e as marcas da titular) usam os índices parciais."""
    c = esquema.abrir(tmp_path / "biblioteca.db")
    for indice, sql, valores in (
            ("passagem_recepcao", "SELECT livro_id, MAX(em) FROM passagem WHERE para = 'recepcao' AND motivo LIKE ? GROUP BY livro_id", ("nova%",)),
            ("passagem_do_chrome", "SELECT livro_id, MAX(em) FROM passagem WHERE de = 'analise externa' GROUP BY livro_id", ()),
            ("passagem_farol", "SELECT livro_id, MIN(em) AS em FROM passagem WHERE para = 'farol' GROUP BY livro_id", ()),
            ("passagem_da_titular", "SELECT livro_id, para FROM passagem WHERE motivo LIKE 'pela titular%' ORDER BY em, id", ())):
        assert indice in _plano(c, sql, *valores), sql


def test_o_banco_da_versao_21_ganha_os_indices_da_22(tmp_path):
    p = tmp_path / "biblioteca.db"
    novos = {"veredito_livro", "passagem_recepcao", "passagem_do_chrome", "passagem_farol", "passagem_da_titular"}
    c = esquema.abrir(p)
    for i in novos:
        c.execute(f"DROP INDEX {i}")
    c.execute("PRAGMA user_version = 21")
    c.commit()
    c.close()
    esquema.abrir(p).close()
    c = sqlite3.connect(p)
    assert novos <= {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert c.execute("PRAGMA user_version").fetchone()[0] == esquema.VERSAO


def test_o_indice_dos_nomes_compara_como_antes():
    """As permutações são reaproveitadas: a assinatura de cada título é a mesma de um MinHash novo."""
    from datasketch import MinHash

    from eldorado.base.cartorio import indice
    nasce = indice.MinHash
    try:
        novos = []
        indice.MinHash = lambda *a, **k: novos.append(1) or nasce(*a, **k)
        indice._minhash.cache_clear()
        for t in ("edital de cultura de goias", "premio de musica 2027", ""):
            assert (indice._minhash(t).permutations == MinHash(num_perm=128).permutations).all()
            assert (indice._minhash(t).hashvalues == indice._minhash.__wrapped__(t).hashvalues).all()
        assert not novos, "cada título sorteava de novo as 128 permutações"
    finally:
        indice.MinHash = nasce


def test_o_texto_do_mesmo_titulo_se_le_uma_vez():
    from eldorado.base.cartorio import identidade, localizador
    for f in (identidade.titulo_normal, identidade.comarca, localizador.normal, localizador._palavras, localizador._linguagens):
        f.cache_clear()
        a, b = f("Prêmio de Música de Goiás 2027 – edição única"), f("Prêmio de Música de Goiás 2027 – edição única")
        assert a == b and f.cache_info().hits == 1, f.__name__
    lista = localizador.palavras("Prêmio Impactarte Energisa")
    lista.append("mexida")                                       # quem recebe a lista pode mudá-la sem estragar a guardada
    assert "mexida" not in localizador.palavras("Prêmio Impactarte Energisa")


def test_comparar_os_pares_nao_le_todas_as_palavras_a_cada_par(monkeypatch):
    """O peso da palavra mais rara é achado uma vez por acervo, e não a cada par: a conta crescia com o quadrado dos livros."""
    from eldorado.base.cartorio import localizador
    livros = [localizador.completar({"id": f"op-{i}", "titulo": f"Prêmio Impactarte Energisa {i % 2 and 'Sudeste' or 'Nordeste'}", "uf": "BR", "fim": "2027-05-10",
                                     "valor_texto": "R$ 250.000,00", "objeto_texto": "apoio a projetos de teatro"}) for i in range(8)]
    lidas = []

    class Pesos(dict):
        def values(self):
            lidas.append(1)
            return super().values()
    de_antes = localizador.pesos
    esperado = [(a["id"], b["id"], *m) for k, a in enumerate(livros) for b in livros[k + 1:]
                if (m := localizador.mesmo_livro(a, b, de_antes(livros)))]
    monkeypatch.setattr(localizador, "pesos", lambda ls: Pesos(de_antes(ls)))
    achados = localizador.repetidos(livros)
    assert achados and sorted(achados) == sorted(esperado)
    assert len(lidas) == 1, f"{len(lidas)} leituras de todas as palavras"


def test_o_site_de_divulgacao_se_reconhece_pelo_dominio_e_pelo_subdominio():
    from eldorado.base.cartorio import origem
    lista = origem._divulgadores()
    assert lista
    for r in lista:
        for d in (r, f"a.{r}", f"a.b.{r}", f"x{r}", f"{r}.org", "goias.gov.br"):
            url = f"https://{d}/edital"
            h = origem.dominio(url)
            assert origem.eh_republicador(url) == any(h == x or h.endswith("." + x) for x in lista), url
    assert not origem.eh_republicador(None)
