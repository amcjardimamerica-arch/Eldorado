"""Parecer de certificação P1 (14/12/2026): a mesma oportunidade vinda de fontes diferentes vira UM livro (o Prêmio Isabel
Salgado tinha 14 livros, 9 no Farol), e o que só se parece continua separado."""
import sqlite3

from eldorado.base.cartorio.identidade import grupos, titulo_normal


def test_o_codigo_do_agregador_sai_do_titulo():
    assert titulo_normal("edital descentra 2026 prefeitura belo horizonte em77k4") == "edital descentra 2026 prefeitura belo horizonte"
    assert titulo_normal("premio isabel salgado 3a edicao categoria raizes  e84ca536-0b36-46f3-829a-3") == \
        "premio isabel salgado 3a edicao categoria raizes"
    assert titulo_normal("Edital FAPESC 052/2026: Recursos para Pesquisa 2026encerrado").endswith("pesquisa 2026")
    assert titulo_normal("Edital Funarte Aberta 2026 - Centro de Teatroaté 30 de abr. de 2027") == "edital funarte aberta 2026 centro de teatro"
    assert titulo_normal("Fundo covid19") == "fundo covid19" and titulo_normal("Petrobras hpc2025") == "petrobras hpc2025"   # palavra fica
    assert titulo_normal("PNAB Goiás - Teatro — Goiás") == "pnab goias teatro"


def _banco(livros, vereditos=()):
    con = sqlite3.connect(":memory:")
    con.executescript("""CREATE TABLE livro(id, titulo, uf, link_oficial, link_divulgacao, estrela, criado_em, situacao);
      CREATE TABLE livro_dados(livro_id, inscricao_fim, inscricao_inicio, municipio, esfera, abrangencia, area, codigo);
      CREATE TABLE certidao(id INTEGER PRIMARY KEY, livro_id, item, valor, situacao);
      CREATE TABLE passaporte(livro_id, fase); CREATE TABLE veredito(id INTEGER PRIMARY KEY, livro_id, origem, decisao, em);""")
    for i, t, uf, link, fim, fase in livros:
        con.execute("INSERT INTO livro VALUES (?,?,?,?,?,'sem','2026-11-01','em trabalho')", (i, t, uf, link, link))
        con.execute("INSERT INTO livro_dados VALUES (?,?,NULL,NULL,NULL,NULL,NULL,NULL)", (i, fim))
        con.execute("INSERT INTO passaporte VALUES (?,?)", (i, fase))
    for lid, dec in vereditos:
        con.execute("INSERT INTO veredito(livro_id, origem, decisao, em) VALUES (?,'chrome',?,'2026-12-10')", (lid, dec))
    return con


def _juntos(con):
    return [{f, *(u for u, _ in us)} for f, us in grupos(con)]


def test_a_mesma_oportunidade_de_fontes_diferentes_vira_um_livro():
    f = "2027-01-05"
    con = _banco([("is1", "Prêmio Isabel Salgado tem inscrições abertas para a terceira edição", "BR", "https://www.correiobraziliense.com.br/a", f, "farol"),
                  ("is2", "Prêmio Isabel Salgado destina R$ 975 mil a iniciativas sociais", "BR", "https://prosas.com.br/editais/19305", f, "farol"),
                  ("is3", "OSCs lideradas por atletas podem receber R$ 90 mil no Prêmio Isabel Salgado", "BR", "https://vagas.terceirosetor.net/x", f, "farol"),
                  ("is4", "Prêmio Isabel Salgado abre edital para inscrições de projetos", None, "https://cbat.org.br/noticia/107569", f, "farol"),
                  ("is5", "premio isabel salgado edicao instituto isabel salgado g6iv4p", "BR", "https://capitaai.com.br/captacao/y", f, "farol")],
                 vereditos=[("is1", "valido"), ("is2", "valido")])
    juntos = _juntos(con)
    assert {"is1", "is2", "is3", "is4", "is5"} in juntos
    assert any("o mesmo nome próprio" in m for _, us in grupos(con) for _, m in us)


def test_o_que_so_se_parece_continua_separado():
    f = "2026-12-20"
    con = _banco([
        # números de edital diferentes (SEACULT 03 × 04)
        ("sc3", "Edital SEACULT nº 03/2026 Prêmio Mestres da Cultura Popular Tocantinense", "TO", "https://seacult.to.gov.br/a", f, "farol"),
        ("sc4", "Edital SEACULT nº 04/2026 Prêmio Mestres da Cultura Popular Tocantinense", "TO", "https://seacult.to.gov.br/b", f, "farol"),
        # irmãos do mesmo órgão, documentos oficiais diferentes (Funarte Aberta: Centro Técnico × Centro de Teatro)
        ("fu1", "Programa Funarte Aberta 2026 Ocupação da Sala Multiuso do Centro Técnico", "BR", "https://www.gov.br/funarte/editais/cta.pdf", f, "farol"),
        ("fu2", "Programa Funarte Aberta 2026 Ocupação Gratuita dos Teatros Dulcina", "BR", "https://www.gov.br/funarte/editais/teatro.pdf", f, "farol"),
        # só o lugar em comum (dois editais de Alto Horizonte)
        ("ah1", "PNAB Alto Horizonte fomento a projetos culturais ciclo dois", "GO", "https://altohorizonte.go.gov.br/a", f, "preparacao"),
        ("ah2", "Termo de Execução Cultural Festivais Alto Horizonte", "GO", "https://diariomunicipal.com.br/b", f, "preparacao"),
        # só a data em comum (prorrogadas até 15 de agosto)
        ("pr1", "Inscrições para editais da Lei Aldir Blanc em Taquara são prorrogadas até 15 de agosto", None, "https://x.com.br/1", f, "arquivo"),
        ("pr2", "Inscrições para o Prêmio Fieg de Sustentabilidade são prorrogadas até 15 de agosto", "GO", "https://y.com.br/2", f, "arquivo"),
        # o vivo nunca com o arquivado, nem vereditos que discordam
        ("lo1", "Prêmio da L’Oréal Paris oferece R$ 120 mil a organizações", "BR", "https://a.com.br/1", f, "farol"),
        ("lo2", "Prêmio da L’Oréal Paris doa R$ 120 mil a OSCs", "BR", "https://b.com.br/2", f, "arquivo"),
        ("ik1", "IKI Small Grants soluções baseadas na natureza", "BR", "https://c.com.br/1", f, "analise externa"),
        ("ik2", "IKI Small Grants call soluções baseadas na natureza", "BR", "https://d.com.br/2", f, "analise externa"),
        # estados diferentes
        ("es1", "Edital Periferias Fortes Ekloos Nordeste", "PE", "https://e.com.br/1", f, "preparacao"),
        ("es2", "Edital Periferias Fortes Ekloos Sudeste", "SP", "https://g.com.br/2", f, "preparacao"),
    ], vereditos=[("ik1", "valido"), ("ik2", "descartar")])
    juntos = _juntos(con)
    for par in (("sc3", "sc4"), ("fu1", "fu2"), ("ah1", "ah2"), ("pr1", "pr2"), ("lo1", "lo2"), ("ik1", "ik2"), ("es1", "es2")):
        assert not any(set(par) <= g for g in juntos), par


def test_o_livro_vivo_nunca_e_engolido_pelo_arquivado():
    f = "2027-02-19"
    con = _banco([("vivo", "Itaipu lança editais de patrocínio para ações esportivas e culturais", None, "https://cidades.com.br/x", f, "farol"),
                  ("arq", "Itaipu lança editais de patrocínio para ações esportivas e culturais", None, "https://cidades.com.br/x", f, "arquivo")])
    g = grupos(con)
    assert g and g[0][0] == "vivo"
