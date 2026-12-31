"""31/12/2026 (parecer do Espião): a memória dos endereços recusados, a escolha pelo destino dos livros (R57), a consulta que não rende
e as lições do Claude que o sistema passa a usar sozinho — sempre como prioridade, nunca como bloqueio cego."""
from __future__ import annotations

import json
import random
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import pytest

from eldorado.banco.biblioteca.esquema import abrir as abrir_biblioteca
from eldorado.base.cerebro import aprendizado as A
from eldorado.base.cerebro import ciclo_pilotos as C
from eldorado.base.nucleo.eventos import Diario
from eldorado.motores.descoberta.pistas import Pista
from eldorado.motores.pilotos import espiao as E

AGORA = datetime.now(timezone.utc)
BOA = "Edital de seleção de projetos sociais: inscrições abertas para organizações da sociedade civil sem fins lucrativos."


@pytest.fixture(autouse=True)
def _voo_limpo():
    E.VOO.clear()
    yield
    E.VOO.clear()


def _espiao(tmp_path, links, paginas, abertos=None, diario=None, seed=1):
    def ler(u):
        if abertos is not None:
            abertos.append(u)
        return paginas.get(u)
    return E.Espiao(tmp_path / "cerebro.db", lambda q: ([Pista(titulo="p", link=u, origem="x") for u in links], ["searxng: 1 pista(s)"]), ler,
                    rnd=random.Random(seed), diario=diario)


# ---------------------------------------------------------------- a memória dos endereços recusados
LOJA, INICIAL = "https://loja.com.br/ofertas/sofa", "https://instituto-a.org.br/"
COMPRE = "Compre agora. " + "Sofá de três lugares com entrega em todo o país e pagamento em dez vezes. " * 8     # a página que se leu de fato
RECUSADAS = {LOJA: ("Ofertas", COMPRE), INICIAL: ("Instituto A", "Bem-vindo. " + "Conheça a nossa história e a nossa equipe. " * 12)}


def _envelhecer(e, dias):
    em = (AGORA - timedelta(days=dias)).isoformat()
    e.con.execute("UPDATE medicao SET em = ? WHERE marcador = ?", (em, E.MARCA_RECUSADOS))
    e.con.commit()
    e.con.close()
    E.VOO.clear()


def test_a_pagina_recusada_nao_e_aberta_de_novo_e_volta_no_prazo_dela(tmp_path):
    abertos: list[str] = []
    e = _espiao(tmp_path, [LOJA, INICIAL, "https://foradoar.org.br/x"], RECUSADAS, abertos)
    e.missao()
    assert len(abertos) == 3
    e = _espiao(tmp_path, [LOJA, INICIAL, "https://foradoar.org.br/x"], RECUSADAS, abertos)
    E.VOO.clear()                                                             # outra execução: vale o que está no Cérebro
    m = e.missao()
    assert abertos[3:] == ["https://foradoar.org.br/x"]                       # a que não abriu é tentada de novo (falha do momento)
    assert m["motivos"][E.MOTIVO_RECUSADO] == 2
    _envelhecer(e, 8)                                                         # a página inicial pode abrir edital: 7 dias
    del abertos[:]
    e = _espiao(tmp_path, [LOJA, INICIAL], RECUSADAS, abertos)
    e.missao()
    assert abertos == [INICIAL]
    e.con.execute("DELETE FROM medicao")
    e.con.commit()
    E.VOO.clear()
    del abertos[:]
    _espiao(tmp_path, [LOJA], RECUSADAS, abertos).missao()
    assert abertos == [LOJA]


def test_a_memoria_vale_30_dias_e_guarda_so_o_resumo_do_endereco(tmp_path):
    e = _espiao(tmp_path, [LOJA], RECUSADAS)
    e.missao()
    linha = e.con.execute("SELECT motivo FROM medicao WHERE marcador = ?", (E.MARCA_RECUSADOS,)).fetchone()[0]
    assert "loja" not in linha and "Compre" not in linha and len(linha) < 40    # R35: nem página, nem endereço
    _envelhecer(e, 29)
    assert len(_espiao(tmp_path, [LOJA], RECUSADAS).recusados) == 1
    e = _espiao(tmp_path, [LOJA], RECUSADAS)
    _envelhecer(e, 31)
    assert not _espiao(tmp_path, [LOJA], RECUSADAS).recusados


def test_a_memoria_vai_por_evento_da_operacao_e_vale_no_mesmo_voo(tmp_path):
    from eldorado.base.cerebro.retencao import MARCA_QUE_NAO_VENCE
    from eldorado.base.nucleo.eventos import TIPOS_OPERACAO
    d, abertos = Diario(tmp_path / "eventos", "voo"), []
    _espiao(tmp_path, [LOJA], RECUSADAS, abertos, d).missao()
    _espiao(tmp_path, [LOJA], RECUSADAS, abertos, d).missao()                 # os eventos ainda não foram aplicados
    assert abertos == [LOJA]
    ev = [x for x in d.eventos() if x.tipo == "medicao.registrada"]
    assert len(ev) == 1 and ev[0].tipo in TIPOS_OPERACAO                      # sai com a retenção de 30 dias
    assert not MARCA_QUE_NAO_VENCE.search(json.dumps(ev[0].dados, separators=(",", ":")).encode())


def test_a_vaga_da_pagina_ja_recusada_fica_para_uma_nova(tmp_path):
    ruins = [f"https://loja{i}.com.br/ofertas" for i in range(8)]
    boa = f"https://institutobom.org.br/edital-{date.today().year}"
    paginas = {u: ("Ofertas", COMPRE) for u in ruins} | {boa: ("Edital do Instituto Bom", BOA)}
    e = _espiao(tmp_path, [*ruins, boa], paginas)
    assert e.missao()["achados"] == []                                        # as 8 vagas foram para as lojas
    assert [a.link_divulgacao for a in e.missao()["achados"]] == [boa]


CASCAS = ["", "Carregando...", "Please enable JavaScript to view this page.", "Usamos cookies para melhorar a sua experiência. " * 20,
          "Para continuar, habilite o JavaScript no seu navegador. " * 12, "Just a moment... Verify you are human. " * 15, "Access denied. " * 40,
          "Carregando... " * 40, "Loading\n" * 90,
          "Ao continuar navegando, você concorda com a nossa política de privacidade. " * 9]


@pytest.mark.parametrize("casca", CASCAS)
def test_a_pagina_que_abriu_sem_conteudo_nao_entra_na_memoria(tmp_path, casca):
    u = "https://empresaficticia.com.br/investimento-social"
    assert _espiao(tmp_path, [u], {u: ("Empresa", casca)}).missao()["achados"] == []
    e = _espiao(tmp_path, [u], {u: ("Edital de patrocínio", BOA)})
    assert not e.recusados
    assert [a.link_divulgacao for a in e.missao()["achados"]] == [u]          # quando a página abre de verdade, o edital entra


def test_a_varredura_tambem_nao_guarda_a_casca(tmp_path):
    e = _espiao(tmp_path, [], {"https://empresaficticia.com.br/editais": ("Editais", CASCAS[2])})
    e.varredura(["empresaficticia.com.br"])
    assert not e.recusados


def test_o_aviso_no_rodape_de_uma_pagina_comprida_nao_e_casca():
    assert not E.sem_conteudo("Ofertas", COMPRE * 4 + " Este site é protegido pelo reCAPTCHA. Usamos cookies.")
    assert not E.sem_conteudo("Ofertas", COMPRE + " Usamos cookies.")
    assert not E.sem_conteudo("Ofertas", COMPRE + " Política de privacidade. Carregando...")


@pytest.mark.parametrize("url", [
    "https://fundacaocsn.org.br/envie-seu-projeto/", "https://flora.com.br/doacoes/", "https://patrocinios-petrobras.optimytool.com/pt",
    "https://selecao.simbi.social/roche", "https://brazil.embassy.gov.au/bras/direct_aid_program.html", "https://www.havan.com.br/troco-solidario",
    "https://empresa.com.br/programa-amigo-de-valor", "https://empresa.com.br/como-apoiamos", "https://www.snf.org/en/apply-now/",
    "https://www.rainforesttrust.org/get-involved/apply-for-funding/", "https://fundinnovation.dev/en",
    "https://empresa.com.br/conteudo.php?id=programa-amigo", "https://empresa.com.br/como-participar",
    "https://jornal.com.br/noticia/premio-abre-inscricoes",
    *[f"https://empresa.com.br{c}" for c in E.Espiao.CAMINHOS_VARREDURA]])
def test_a_pagina_permanente_volta_em_7_dias(url):
    assert E.recusa_curta(url)


@pytest.mark.parametrize("url", [LOJA, "https://loja.com.br/ofertas", "https://jornal.com.br/2026/02/projeto-social-recebe-computadores/",
                                 "https://jornal.com.br/noticias/cidade/programa-de-obras-no-centro", "https://empresa.com.br/produtos/tinta",
                                 "https://jornal.com.br/noticia/projeto-social-ganha-premio-literario", "https://jornal.com.br/materia/12-05-2020-doacao-de-sangue",
                                 "https://jornal.com.br/noticia.php?id=projeto-social", "https://loja.com.br/ofertas/sofa?utm_campaign=programa-social"])
def test_a_noticia_antiga_e_a_loja_esperam_30_dias(url):
    assert not E.recusa_curta(url)


# ---------------------------------------------------------------- a escolha da busca
def test_o_sorteio_de_reserva_continua_explorando(tmp_path):
    """Com as contagens inteiras de 31/12 (milhares de missões), o rastro de patrocínio levava 4.992 de 5.000 e as associações de Goiás, 0."""
    e = _espiao(tmp_path, [], {})
    e.destino_familia = {f: [6.0, 1100.0] for f in e.fams} | {"rastro_de_patrocinio": [368.2, 6652.8], "publico_apoio_empresa": [312.5, 7113.5],
                                                             "operador_avancado": [242.8, 6829.2], "associacoes_goias_eventos": [0.0, 292.0]}
    a, b = e._crenca("rastro_de_patrocinio", 1, 1)
    assert a + b == pytest.approx(102) and (a - 1) / 100 == pytest.approx(368.2 / 7021, abs=1e-6)       # a proporção não muda
    assert e._crenca("sem_ciclo", 3, 4) == (3, 4)
    e.destino_familia["pouca"] = [2.0, 8.0]
    assert e._crenca("pouca", 1, 1) == (3, 9)                                 # a evidência pequena fica como é
    n = Counter(e.escolher()[0] for _ in range(2000))
    assert set(n) == set(e.fams) and n["associacoes_goias_eventos"] >= 10     # toda família continua medida
    assert n.most_common(1)[0][0] == "rastro_de_patrocinio" and n["rastro_de_patrocinio"] < 1700


def test_a_familia_e_sorteada_pelo_destino_dos_livros(tmp_path):
    e = _espiao(tmp_path, [], {})
    e.con.execute("UPDATE espiao_familia SET a = 60, b = 1 WHERE nome = 'internacional_ingles'")      # achou muita página…
    e.con.execute("UPDATE espiao_familia SET a = 1, b = 60 WHERE nome = 'rastro_de_patrocinio'")
    e.destino_familia = {f: [0.0, 400.0] for f in e.fams} | {"rastro_de_patrocinio": [40.0, 360.0]}  # …mas o livro bom vem da outra
    assert sum(e.escolher()[0] == "rastro_de_patrocinio" for _ in range(30)) >= 28


def _objetivo(e, tipo, alvo, consultas):
    e.con.execute("INSERT INTO espiao_objetivo(id, tipo, alvo, prioridade, consultas) VALUES ('O1', ?, ?, 1, ?)", (tipo, alvo, json.dumps(consultas)))
    e.con.commit()


PREMIO = ['"Prêmio X" regulamento inscrições {ano}', '"Prêmio X" edições anteriores vencedores']


def test_a_consulta_fria_quase_nao_voa_e_nunca_some(tmp_path):
    e = _espiao(tmp_path, [], {})
    e.moldes_frios = {"prêmios": [C.molde(PREMIO[1])]}
    obj = {"tipo": "prêmios"}
    fria = sum(PREMIO[1] in e.consultas_uteis(obj, list(PREMIO), PREMIO) for _ in range(1000))
    assert 50 <= fria <= 160                                                 # 1 em 10: continua medida
    assert all(PREMIO[0] in e.consultas_uteis(obj, list(PREMIO), PREMIO) for _ in range(50))
    assert e.consultas_uteis(obj, [PREMIO[1]], [PREMIO[1]]) == [PREMIO[1]]    # sem outro jeito de perguntar, ela voa
    e.moldes_frios = {}
    assert e.consultas_uteis(obj, list(PREMIO), PREMIO) == PREMIO


def test_a_busca_dentro_de_um_site_que_o_espiao_recusa_nao_gasta_missao(tmp_path):
    e = _espiao(tmp_path, [], {})
    q = [f"site:cidade.go.gov.br edital {date.today().year}", '"Secretaria X" inscrições abertas']
    assert e.consultas_uteis({"tipo": "financiador conhecido"}, q, q) == q[1:]
    assert e.consultas_uteis({"tipo": "financiador conhecido"}, q[:1], q) == []
    assert e.consultas_uteis({"tipo": "financiador conhecido"}, q[:1], q[:1]) == q[:1]
    livre = ["site:institutobom.org.br edital"]
    assert e.consultas_uteis({"tipo": "financiador conhecido"}, livre, livre + q) == livre


def test_os_tipos_da_fila_sem_familia_passam_a_voar(tmp_path):
    e = _espiao(tmp_path, [], {})
    _objetivo(e, "distribuidoras de energia", "Distribuidora X", ['"Distribuidora X" edital projetos'])
    assert e.proximo_objetivo("publico_apoio_empresa")["id"] == "O1"


def _biblioteca():
    b = abrir_biblioteca(":memory:")
    b.execute("PRAGMA foreign_keys = OFF")
    return b


def _livro(b, i, link, *, dec=None, fase="analise externa", situacao="aguardando", dados=None, motor="espiao", em=None):
    em = em or AGORA.isoformat()
    if situacao == "excluido":
        b.execute("INSERT INTO livro(id, missao, chave, situacao, justificativa_exclusao, criado_em, atualizado_em) VALUES (?, 'op', ?, ?, 'x', ?, ?)",
                  (i, i, situacao, em, em))
    else:
        b.execute("INSERT INTO livro(id, missao, chave, situacao, criado_em, atualizado_em) VALUES (?, 'op', ?, ?, ?, ?)", (i, i, situacao, em, em))
    b.execute("INSERT INTO passaporte(livro_id, fase, entrou_em) VALUES (?, ?, ?)", (i, fase, em))
    b.execute("INSERT INTO achado(id, motor, encontrado_em, link_divulgacao, dados, decisao, livro_id) VALUES (?, ?, ?, ?, ?, 'aceito', ?)",
              (f"a-{i}", motor, em, link, json.dumps(dados or {}), i))
    if dec:
        b.execute("INSERT INTO veredito(livro_id, origem, decisao, em) VALUES (?, 'chrome', ?, ?)", (i, dec, em))


def test_o_ciclo_mede_o_jeito_de_perguntar_pelo_destino_do_livro(tmp_path):
    e, b = _espiao(tmp_path, [], {}), _biblioteca()
    _objetivo(e, "prêmios", "Prêmio X", PREMIO)
    e.con.execute("INSERT INTO espiao_objetivo(id, tipo, alvo, prioridade, consultas) VALUES ('O2', 'empresa do cadastro', 'Y', 1, '[]')")
    for q in (PREMIO[0].replace("{ano}", "2027"), PREMIO[1]):
        e.con.executemany("INSERT INTO espiao_missao(em, familia, consulta, objetivo) VALUES (?, 'operador_avancado', ?, 'O1')", [("2026-12-01", q)] * 250)
    for q in ('"Y" doações 2027', '"Y" instituto 2027'):
        e.con.executemany("INSERT INTO espiao_missao(em, familia, consulta, objetivo) VALUES (?, 'empresa_semente', ?, 'O2')", [("2026-12-01", q)] * 250)
    for i in range(10):
        _livro(b, f"R{i}", "https://a.org.br/x", fase="arquivo", dados={"familia": "operador_avancado", "consulta": PREMIO[0].replace("{ano}", "2027"), "objetivo": "O1"})
        _livro(b, f"V{i}", "https://b.org.br/x", situacao="excluido", dados={"familia": "operador_avancado", "consulta": PREMIO[1], "objetivo": "O1"})
        _livro(b, f"D{i}", "https://c.org.br/x", fase="arquivo", dados={"familia": "empresa_semente", "consulta": '"Y" doações 2027', "objetivo": "O2"})
    r = C.pelo_destino(b, e.con, ["operador_avancado"])
    assert r["moldes_frios"] == {"prêmios": ['"…" edições anteriores vencedores']}
    assert r["moldes_a_decidir"] == {"empresa do cadastro": ['"…" instituto {ano}']}      # medido, sem efeito: é decisão da titular
    assert r["destino"]["operador_avancado"] == [5.0, 495.0]                               # 10 no arquivo (0,5 cada), 500 missões
    b.execute("UPDATE passaporte SET fase = 'farol' WHERE livro_id = 'V1'")
    b.execute("UPDATE livro SET situacao = 'transferido ao farol', justificativa_exclusao = NULL WHERE id = 'V1'")
    assert C.pelo_destino(b, e.con, [])["moldes_frios"] == {}                              # trouxe um livro ao Farol: não é fria


# ---------------------------------------------------------------- as lições do Claude em uso
class D:
    def __init__(self):
        self.ev = []

    def emitir(self, t, m, d):
        self.ev.append((t, d))

    def de(self, t):
        return [d for x, d in self.ev if x == t]


def _aplicar(con, d):
    for x in d.de("aprendizado.registrado"):
        con.execute("INSERT INTO aprendizado_temporario(modulo, o_que, evidencia, usos, resultado, criado_em, expira_em) VALUES (?,?,?,?,?,?,?)",
                    tuple(x[k] for k in ("modulo", "o_que", "evidencia", "usos", "resultado", "criado_em", "expira_em")))
    for x in d.de("aprendizado.usado"):
        con.execute("UPDATE aprendizado_temporario SET usos = ?, resultado = ? WHERE id = ?", (x["usos"], x["resultado"], x["id"]))
    for x in d.de("medicao.registrada"):
        con.execute("INSERT INTO medicao(marcador, nivel, em, valor, motivo) VALUES (?,?,?,?,?)", tuple(x[k] for k in ("marcador", "nivel", "em", "valor", "motivo")))
    con.commit()


def test_a_licao_nasce_dos_descartes_e_um_acerto_a_desfaz(tmp_path):
    e, b = _espiao(tmp_path, [], {}), _biblioteca()
    antes = (AGORA - timedelta(days=20)).isoformat()
    for i in range(3):
        _livro(b, f"F{i}", "https://www.frio.com.br/p", dec="descartar", em=antes)
        _livro(b, f"M{i}", "https://misto.org.br/p", dec="descartar", em=antes)
        _livro(b, f"G{i}", "https://cidade.go.gov.br/p", dec="descartar", em=antes)
        _livro(b, f"O{i}", "https://sodeoutromotor.org.br/p", dec="descartar", em=antes, motor="site-prosas")
    _livro(b, "M9", "https://misto.org.br/q", dec="encerrada", em=antes, motor="site-prosas")       # edital de verdade, por outro motor
    _livro(b, "P1", "https://pouco.org.br/p", dec="descartar", em=antes)
    d, q0 = D(), AGORA - timedelta(days=10)
    assert A.usar_licoes(b, e.con, d, q0) == {"frios": 1, "novas": 1, "medidas": 0}
    assert d.de("aprendizado.registrado")[0]["o_que"] == A.LICAO_FRIO + "frio.com.br"
    _aplicar(e.con, d)
    assert A.dominios_frios(e.con) == {"frio.com.br"}
    assert A.usar_licoes(b, e.con, D(), q0 + timedelta(hours=2)) is None                            # uma vez por dia
    # os livros julgados DEPOIS da lição são o uso dela; com 3, o ciclo de sempre a torna permanente
    for i in range(3):
        _livro(b, f"N{i}", "https://frio.com.br/n", dec="descartar", em=(AGORA - timedelta(days=5)).isoformat())
    d = D()
    assert A.usar_licoes(b, e.con, d, AGORA - timedelta(days=2))["novas"] == 0                      # não se repete
    assert (d.de("aprendizado.usado")[0]["usos"], d.de("aprendizado.usado")[0]["resultado"]) == (3, 1.0)
    _aplicar(e.con, d)
    e.con.row_factory = __import__("sqlite3").Row
    temp = [dict(r) for r in e.con.execute("SELECT * FROM aprendizado_temporario")]
    e.con.row_factory = None
    assert len(A.Aprendizado(D()).avaliar(temp)["promovidos"]) == 1
    # um livro aproveitado: sai da lista e a lição permanente é arquivada
    e.con.execute("INSERT INTO aprendizado_permanente(modulo, o_que, promovido_em) VALUES ('espiao', ?, 'x')", (A.LICAO_FRIO + "frio.com.br",))
    _livro(b, "BOM", "https://frio.com.br/bom", dec="valido")
    d = D()
    assert A.usar_licoes(b, e.con, d, AGORA)["frios"] == 0
    assert d.de("aprendizado.arquivado")[0]["arquivado"] == 1


def test_o_dominio_frio_vai_para_o_fim_da_fila_sem_ser_barrado(tmp_path):
    ano = date.today().year
    frio, quente = f"https://frio.com.br/edital-{ano}", f"https://quente.org.br/edital-{ano}"
    paginas = {frio: ("Edital A", BOA), quente: ("Edital B", BOA)}
    abertos: list[str] = []
    e = _espiao(tmp_path, [frio, quente], paginas, abertos)
    e.frios = {"frio.com.br"}
    m = e.missao()
    assert abertos == [quente, frio] and len(m["achados"]) == 2               # aberto por último, e o edital bom entra
    assert m["motivos"] == {E.MOTIVO_FRIO: 1}                                 # fica escrito na missão


# ---------------------------------------------------------------- Portugal e o documento oficial
def test_a_pagina_de_portugal_so_entra_se_fala_do_brasil(tmp_path):
    ano = date.today().year
    a, b = f"https://fundacao.pt/edital-{ano}", f"https://jornal.pt/edital-{ano}"
    m = _espiao(tmp_path, [a, b], {a: ("Edital de apoio", BOA + " Entidades com sede em Portugal."),
                                   b: ("Edital de apoio", BOA + " Brasileiros também podem concorrer.")}).missao()
    assert [x.link_divulgacao for x in m["achados"]] == [b] and m["motivos"] == {E.MOTIVO_PORTUGAL: 1}


def test_a_pagina_do_jornal_nao_sai_com_o_selo_de_documento_oficial(tmp_path):
    ano = date.today().year
    jornal, dona = f"https://nossacausa.com/edital-{ano}", f"https://institutobom.org.br/edital-{ano}"
    m = _espiao(tmp_path, [jornal, dona], {jornal: ("Edital A", BOA), dona: ("Edital B", BOA)}).missao()
    assert {x.link_divulgacao: x.documento["oficial"] for x in m["achados"]} == {jornal: False, dona: True}


def test_a_rota_que_falha_e_so_devolve_zero_descansa_o_turno(tmp_path):
    e = _espiao(tmp_path, [], {})
    def missao(*linhas):
        e.con.execute("INSERT INTO espiao_missao(em, rotas) VALUES (?, ?)", (AGORA.isoformat(), json.dumps(linhas)))
    for _ in range(5):
        missao("muda: falhou (X); descansa 1 min", "viva: falhou (X); descansa 1 min")
        missao("muda: 0 pista(s), 0 nova(s)")
    missao("viva: 10 pista(s), 0 nova(s)")
    assert e.fora_do_ar("muda") and not e.fora_do_ar("viva")
