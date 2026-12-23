"""A previsão pelo PROGRAMA e a busca na época da abertura (23/12/2026; R57: «a previsão só vale com datas de edições
anteriores» e a finalidade «prever»). O parecer mediu: 398 das 490 previsões não tinham data de edição nenhuma, e nenhuma busca
nascia delas."""
import json
import random
import sqlite3
from datetime import date

import pytest

from eldorado.base.analise import previsao as P
from eldorado.base.analise import programas as G

HOJE = date(2026, 12, 23)


class Diario:
    def __init__(self):
        self.ev = []

    def emitir(self, tipo, motor, dados):
        self.ev.append((tipo, dados))

    def de(self, tipo):
        return [d for t, d in self.ev if t == tipo]


@pytest.fixture()
def bib():
    b = sqlite3.connect(":memory:")
    b.executescript("""
      CREATE TABLE livro(id TEXT, titulo TEXT, uf TEXT, situacao TEXT, link_oficial TEXT);
      CREATE TABLE livro_dados(livro_id TEXT, municipio TEXT, inscricao_inicio TEXT, inscricao_fim TEXT, situacao_prazo TEXT, tipo_livro TEXT);
      CREATE TABLE passaporte(livro_id TEXT, fase TEXT);
      CREATE TABLE achado(livro_id TEXT, motor TEXT, publicado_em TEXT, achado_em TEXT, link_divulgacao TEXT);
      CREATE TABLE veredito(id INTEGER PRIMARY KEY, livro_id TEXT, origem TEXT, decisao TEXT, em TEXT);
      CREATE TABLE previsao(livro_id TEXT, motores_que_encontraram TEXT, datas_encontrado TEXT, proxima_abertura_prevista TEXT, alerta_em TEXT,
                            confianca REAL, calculada_em TEXT);""")
    # os livros que dão o peso às palavras (o nome próprio é a palavra rara)
    for i in range(400):
        _livro(b, f"X{i}", f"Assunto{chr(97 + i % 26)}{chr(97 + i // 26)} qualquer", real=False)
    return b


def _livro(b, lid, titulo, ini=None, fim=None, real=True, prazo="encerrada", fase="arquivo", publicado=None, uf="BR", site="https://exemplo.org.br/e"):
    b.execute("INSERT INTO livro VALUES (?, ?, ?, 'aguardando', ?)", (lid, titulo, uf, site))
    b.execute("INSERT INTO livro_dados VALUES (?, NULL, ?, ?, ?, NULL)", (lid, ini, fim, prazo))
    b.execute("INSERT INTO passaporte VALUES (?, ?)", (lid, fase))
    if real:
        b.execute("INSERT INTO veredito(livro_id, origem, decisao, em) VALUES (?, 'chrome', 'encerrada', '2026-12-01')", (lid,))
    if publicado:
        b.execute("INSERT INTO achado VALUES (?, 'm', ?, ?, ?)", (lid, publicado, publicado, site))


def _duas_edicoes(b):
    _livro(b, "A1", "Edital Jataizeiro Vagalume Comunitario 2025", "2025-02-05", "2025-03-05")
    _livro(b, "A2", "Edital Jataizeiro Vagalume Comunitario 2026", "2026-02-09", "2026-03-10")


def test_as_edicoes_em_livros_diferentes_dao_a_previsao(bib):
    _duas_edicoes(bib)
    d = Diario()
    P.calcular(bib, d, HOJE)
    ev = {x["livro_id"]: x for x in d.de("previsao.calculada")}
    assert ev["A2"]["proxima_abertura_prevista"].startswith("2027-02") and ev["A2"]["confianca"] > 0
    assert ev["A2"]["datas_encontrado"] == "2025-02-05, 2026-02-09"          # a origem da previsão vai escrita no livro
    assert bib.execute("SELECT COUNT(*) FROM livro WHERE situacao = 'unido'").fetchone()[0] == 0      # R22: nenhuma edição é unida


def test_a_previsao_sem_data_de_edicao_e_esvaziada(bib):
    _livro(bib, "S", "Edital Sem Data Nenhuma Guarirova")
    bib.execute("INSERT INTO previsao VALUES ('S', 'm', '2026-11-05', '2027-11-05', '2027-10-06', 0.5, '2026-11-05')")
    d = Diario()
    P.calcular(bib, d, HOJE)
    ev = [x for x in d.de("previsao.calculada") if x["livro_id"] == "S"]
    assert len(ev) == 1 and ev[0]["proxima_abertura_prevista"] is None and ev[0]["confianca"] == 0


def test_uma_edicao_so_nao_vira_previsao(bib):
    _livro(bib, "U", "Edital Guariroba Esplendor Comunitario", "2026-02-10", "2026-03-10")
    d = Diario()
    P.calcular(bib, d, HOJE)
    assert not [x for x in d.de("previsao.calculada") if x["proxima_abertura_prevista"]]
    linha = next(x for x in P.proximas(bib, HOJE) if x["livro_id"] == "U")
    assert linha["base"] == 1                                               # a tela separa: época da última edição, não previsão


def test_a_data_que_o_site_repete_nao_e_edicao(bib):
    for i, nome in enumerate(("Buritirana", "Cagaita", "Mangabeira", "Pequizeiro")):
        _livro(bib, f"R{i}", f"Edital {nome} Resplandecente {nome}al", publicado="2024-11-12", site="https://fundo.org.br/x")
    assert not [p for p in G.programas(bib, HOJE) if p["livro"].startswith("R")]


def test_a_busca_nasce_na_epoca_uma_vez_por_semana(bib):
    _duas_edicoes(bib)
    ps = G.programas(bib, HOJE)
    assert G.objetivos(ps, date(2026, 10, 1), set()) == []                   # fora da época: nenhuma busca
    um = G.objetivos(ps, date(2027, 1, 20), set())
    assert len(um) == 1 and um[0]["tipo"] == G.TIPO and "2027" in " ".join(json.loads(um[0]["consultas"]))
    assert G.objetivos(ps, date(2027, 1, 21), {um[0]["id"]}) == []           # a mesma semana não repete
    assert len(G.objetivos(ps, date(2027, 1, 28), {um[0]["id"]})) == 1       # a semana seguinte procura de novo


def test_a_edicao_ja_aberta_encerra_a_busca(bib):
    _duas_edicoes(bib)
    _livro(bib, "A3", "Edital Jataizeiro Vagalume Comunitario 2027", "2027-01-15", "2027-03-01", prazo="aberta", fase="farol")
    assert G.objetivos(G.programas(bib, date(2027, 1, 20)), date(2027, 1, 20), set()) == []


def test_calcular_manda_a_busca_ao_espiao(bib):
    from eldorado.banco.cerebro_db.esquema import abrir
    _duas_edicoes(bib)
    cer = abrir(":memory:")
    d = Diario()
    r = P.calcular(bib, d, date(2027, 1, 20), cerebro=cer)
    assert r["buscas_na_epoca"] == 1 and d.de("espiao.objetivo")[0]["id"].startswith("epoca:")


def test_o_espiao_atende_primeiro_o_que_esta_na_epoca(tmp_path):
    from eldorado.motores.pilotos.espiao import Espiao
    e = Espiao(tmp_path / "c.db", lambda q: ([], ["searxng: 0 pista(s), 0 nova(s)"]), lambda u: None, rnd=random.Random(1))
    e.con.executemany("INSERT INTO espiao_objetivo(id, tipo, alvo, prioridade, consultas, usos) VALUES (?, ?, ?, ?, ?, 0)",
                      [("OBJ-1", "financiador conhecido", "Secult-GO", 1, json.dumps(["site:goias.gov.br edital {ano}"])),
                       ("epoca:A2:2027-03", G.TIPO, "Jataizeiro Vagalume", 0, json.dumps(["Jataizeiro Vagalume edital 2027"]))])
    e.con.commit()
    assert e.missao()["familia"] == "operador_avancado"
    ordem = [r[0] for r in e.con.execute("SELECT objetivo FROM espiao_missao ORDER BY id")]
    assert ordem == ["epoca:A2:2027-03"]
    e.missao()
    assert e.con.execute("SELECT objetivo FROM espiao_missao ORDER BY id DESC LIMIT 1").fetchone()[0] == "OBJ-1"      # usado, não entra no rodízio


def test_o_nome_da_busca_sai_limpo():
    assert G.nome_para_busca("Edital Teia da Sociobiodiversidade 2025 – inscrições até 11/12 | Site X") == "Edital Teia da Sociobiodiversidade"
    assert "ão" not in G.nome_para_busca("Fundo doa R$ 1,5 milhão para comunidades ribeirinhas").split()
    assert not G.tem_nome("1ª Alteração do Cronograma, Tabela 2") and not G.tem_nome("Acesse aqui o formulário")


def test_a_tela_mostra_os_que_devem_abrir():
    fonte = open("eldorado/base/painel/pagina/dashboard.html", encoding="utf-8").read()
    assert "D.proximas_aberturas" in fonte and "sem previsão certa" in fonte
    assert 'D["proximas_aberturas"]' in open("eldorado/base/painel/dados.py", encoding="utf-8").read()
