"""24/12/2026 (R52): 6 editais de prefeituras do interior de outros estados esperavam o Claude no Chrome porque a cidade
estava no meio do título. Com as provas do próprio edital (o título, o texto certificado e o Território ou a Esfera), a regra da titular os reconhece."""
import sqlite3
from datetime import date

from conftest import AGORA, ev

from eldorado.base.cartorio.auditoria import auditar, fora_do_escopo
from eldorado.base.missao.regras_portao import cidade_do_titulo_provada as cidade


def test_a_cidade_vale_com_o_titulo_e_o_texto_do_edital():
    assert cidade("edital ciclo carnavalesco de garanhuns 2027", "Município de Garanhuns") == ("garanhuns", "PE")
    assert cidade("Chamamento Público 2/2026: Guia de Captação em Araçariguamaaté 05 de fev. de 2027",
                  "a Prefeitura de Araçariguama torna público") == ("aracariguama", "SP")
    assert cidade("Chamamento Público 3/2026 – Cultura em São Miguel das Matasaté 22 de jan. de 2027",
                  "Prefeitura de São Miguel das Matas") == ("sao miguel das matas", "BA")


def test_sem_as_duas_provas_nao_se_elimina():
    assert cidade("edital ciclo carnavalesco de garanhuns 2027", "inscrições abertas") is None               # só o título
    assert cidade("MMA lança edital do Fundo de Adaptação", "município de Eldorado do Sul") is None           # só o texto
    assert cidade("Projeto fortalece agricultura familiar no Careiro", "município de Careiro") is None        # notícia


def test_a_revisao_do_escopo_usa_o_texto_certificado():
    c = sqlite3.connect(":memory:")
    c.executescript("CREATE TABLE livro(id TEXT, titulo TEXT, orgao TEXT, uf TEXT, link_oficial TEXT, link_divulgacao TEXT, situacao TEXT);"
                    "CREATE TABLE passaporte(livro_id TEXT, fase TEXT); CREATE TABLE livro_dados(livro_id TEXT, abrangencia TEXT);"
                    "CREATE TABLE certidao(livro_id TEXT, item TEXT, valor TEXT, trecho TEXT, situacao TEXT);")
    ciclo, gar = "edital ciclo carnavalesco de garanhuns 2027", "Município de Garanhuns"
    casos = {"PE": (ciclo, gar, "Nacional", gar, "nacional", "analise externa"),                     # a ficha «nacional» vinha da UF «BR» do agregador
             "ES": (ciclo, "todo o território nacional", "Municipal", gar, "nacional", "preparacao"),
             "MG": ("edital descentra 2026 prefeitura belo horizonte", "Município de Belo Horizonte", "Municipal", "", None, "analise externa"),  # capital
             "GO": ("Edital de fomento em Anápolis 2026", "Prefeitura de Anápolis", "Municipal", "", None, "analise externa"),     # Goiás fica
             "NA": ("edital nacional com oficina em garanhuns", "Brasil", "privada", gar, "nacional", "analise externa"),         # nacional fica
             "AR": (ciclo, gar, "Municipal", gar, None, "arquivo"),                                     # a edição passada fica no arquivo
             "FA": (ciclo, gar, "Municipal", gar, None, "farol"),                                       # Farol: a titular decide
             "captacao-1": (ciclo, gar, "Municipal", gar, None, "analise externa")}                     # R44
    for lid, (t, terr, esf, trecho, abr, fase) in casos.items():
        c.execute("INSERT INTO livro VALUES (?, ?, '', 'BR', '', '', 'em trabalho')", (lid, t))
        c.execute("INSERT INTO passaporte VALUES (?, ?)", (lid, fase))
        c.execute("INSERT INTO livro_dados VALUES (?, ?)", (lid, abr))
        c.execute("INSERT INTO certidao VALUES (?, 'Território', ?, ?, 'comprovado')", (lid, terr, trecho))
        c.execute("INSERT INTO certidao VALUES (?, 'Esfera', ?, '', 'comprovado')", (lid, esf))
    assert set(fora_do_escopo(c)) == {"PE", "ES"}


def test_a_auditoria_expurga_com_o_motivo_e_so_o_da_fila(gravador, bancos):
    evs = []
    for lid, titulo, terr in (("PE", "edital ciclo carnavalesco de garanhuns 2027", "Município de Garanhuns"),
                              ("BR", "edital nacional de projetos sociais 2027", "Brasil")):
        evs.append(ev("livro.criado", id=lid, missao="oportunidades", chave=lid, titulo=titulo, orgao=None, uf="BR",
                      link_oficial=f"https://alteditais.com.br/oportunidades/{lid}", estrela="sem", selo_livro="sem", informacoes_validadas=0,
                      situacao="em trabalho", criado_em=AGORA, atualizado_em=AGORA))
        de = None
        for para in ("recepcao", "certificacao", "preparacao", "analise externa"):
            evs.append(ev("livro.passagem", livro_id=lid, de=de, para=para, em=AGORA, autorizado_por="regencia"))
            de = para
        for item, valor in (("Território", terr), ("Esfera", "Municipal" if lid == "PE" else "privada")):
            evs.append(ev("certidao.gravada", livro_id=lid, item=item, valor=valor, trecho=valor, pagina=1, fase="certificacao",
                          situacao="comprovado", em=AGORA))
    assert not gravador.aplicar(evs).recusados
    r = {x.livro: x for x in auditar(bancos["biblioteca"], date(2026, 12, 24))}
    assert r["PE"].validacao == "expurgado" and "garanhuns" in "; ".join(r["PE"].motivos) and r["PE"].dados["municipio"] == "garanhuns"
    assert r["BR"].validacao != "expurgado"
