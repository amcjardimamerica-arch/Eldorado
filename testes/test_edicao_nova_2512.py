"""A edição nova do programa que o livro já guarda, e o prazo que a própria fonte informa (25/12/2026; R13, R25, R27, R70).

1. O livro é o programa: a edição nova abre o livro que esperava por ela no arquivo. O Labora 2027 do Fundo Brasil e o Prêmio Consciência
   Ambiental 2027 chegavam e eram arquivados na mesma passagem, como encerrados, pelo prazo da edição passada.
2. O que não prova outra edição não abre: a prorrogação, o título genérico, o que veio de outro documento, o livro que já guarda essa edição, e o
   que a titular ou o Claude no Chrome fechou. E nenhum prazo abre o livro duas vezes (R28).
3. O veredito, as buscas e as certidões da edição passada não contam para a atual; ficam na página «Oportunidade anterior» e na previsão (R57).
4. O prazo em dúvida vai ao Claude no Chrome, uma vez por data, em vez de encerrar calado: 36 livros em 25/12/2026. Os editais PNAB 01 e 07/2026
   de Aparecida e o 01/2026 de Brazabrantes já tinham fechado assim, antes da hora.
5. O livro cuja fonte diz que a inscrição está aberta não sai por «sem dados para o selo».
6. A data da publicação não é o prazo de inscrição, e a certidão contestada não esconde a que vale (73 itens de 53 livros, 20 no Farol)."""
import json
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import msgspec
import pytest
import zstandard
from conftest import AGORA, ev
from test_farol_criterios_2412 import TABELA_100
from test_linha_cartorio import VALORES, importar, livro

from eldorado.base.cartorio import analise_externa, auditoria, edicao, prazo_da_fonte
from eldorado.base.cartorio.cartorio import no_cartorio
from eldorado.base.cartorio.passaporte import Passaporte
from eldorado.base.cerebro.regencia import achado_para_evento
from eldorado.base.comandante import solucao
from eldorado.base.comandante.biblioteca import expurgar
from eldorado.base.missao import itens
from eldorado.base.missao.chave import chave
from eldorado.base.nucleo.contratos import Achado
from eldorado.base.nucleo.eventos import Diario, criar, ler

HOJE = date.today()
PASSADA, NOVA = date(2026, 4, 20), HOJE + timedelta(days=60)              # a edição que o livro guarda e a que chega
NOME = "Prêmio Alfa de Projetos Comunitários"


def _br(d: date) -> str:
    return f"{d:%d/%m/%Y}"


def _certidao(lid: str, item: str, valor: str, fase: str = "certificacao", em: str = AGORA, trecho: str | None = None, situacao: str = "comprovado"):
    return criar("certidao.gravada", "t", {"livro_id": lid, "item": item, "valor": valor, "trecho": trecho or valor, "pagina": 1, "fase": fase,
                                           "situacao": situacao, "em": em}, em)


def _programa(lid: str = "P", fim: date = PASSADA, titulo: str = f"{NOME} 2026", fase: str = "arquivo", com: tuple[str, ...] = tuple(VALORES), **dados):
    """O livro que espera no arquivo «a próxima oportunidade» (R13): a edição passada encerrou com o checklist completo."""
    criado, *resto = [e for e in livro(lid, fase, itens=com) if e.dados.get("item") != "Prazo de inscrição"]
    ficha = {"titulo": titulo, "orgao": "Fundo Alfa", "chave": chave(titulo, "Fundo Alfa", "GO") if lid == "P" else lid, "selo_livro": "ouro", "situacao": "aguardando",
             "link_oficial": f"https://fundoalfa.org.br/{lid.lower()}-2026.pdf"}
    return [criar("livro.criado", "t", criado.dados | ficha, AGORA), *resto,
            _certidao(lid, "Prazo de inscrição", f"de {_br(fim - timedelta(days=50))} a {_br(fim)}"),
            criar("livro.decupado", "t", {"livro_id": lid, "validacao": "aprovado", "validado_em": AGORA, "origem": "confirmado", "origem_motivo": "t",
                                          "abrangencia": "nacional", "inscricao_fim": fim.isoformat(), "situacao_prazo": "encerrada", **dados}, AGORA)]


def _fonte(n: str = "1", ate: date | None = NOVA, lid: str | None = None, titulo: str | None = None, trecho: str | None = None, motor: str = "site-do-fundo",
           link: str | None = None, dias: int = 0, **dados) -> Achado:
    """O achado como a fonte o entrega: o prazo lido com o trecho."""
    dia = (datetime.now(timezone.utc) - timedelta(days=dias)).date().isoformat()
    prazo = {"Prazo de inscrição": {"valor": f"até {_br(ate)}", "trecho": trecho or f"Inscrições até {_br(ate)}", "pagina": 2}} if ate else {}
    return Achado(id=f"f{n}", motor=motor, encontrado_em=f"{dia}T00:00:00+00:00", publicado_em=dia, titulo=titulo or f"{NOME} {(ate or NOVA).year}",
                  link_divulgacao=f"https://fonte.org/{n}", link_oficial=link or f"https://fundoalfa.org.br/novo-{n}.pdf",
                  dados={"orgao": "Fundo Alfa", "uf": "GO", "itens": prazo, **({"livro_id": lid} if lid else {}), **dados})


class Linha:
    """A passagem como ela é: cada nó lê o banco, emite, e os eventos dele são aplicados antes do seguinte."""
    def __init__(self, gravador, bancos, pasta):
        self.gravador, self.b, self.pasta, self.n = gravador, bancos["biblioteca"], pasta, 0

    def gravar(self, evs):
        r = self.gravador.aplicar(evs)
        assert r.ok, r

    def diario(self):
        self.n += 1
        return Diario(self.pasta / f"no{self.n}")

    def no(self, funcao, itens=(), **parametros):
        d = self.diario()
        r = funcao([*itens], {"dados": str(self.pasta), **parametros}, SimpleNamespace(diario=d))
        self.gravar(list(ler(self.pasta / f"no{self.n}")))
        return r

    def chegou(self, *achados, livro_id=None):
        """O achado aceito pela Regência; com o livro, já ligado a ele."""
        self.gravar([ev("achado.entregue", **achado_para_evento(a), decisao="aceito", motivo="oportunidade") for a in achados]
                    + [ev("livro.vinculado", achado_id=a.id, livro_id=livro_id) for a in achados if livro_id])

    def passagem(self, *achados):
        self.chegou(*achados)
        r = self.no(no_cartorio, [msgspec.to_builtins(a) for a in achados])
        self.no(auditoria.no_auditar)
        return r

    def mover(self, lid, para, motivo="t"):
        ok, porque = Passaporte(self.b, d := self.diario()).mover(lid, para, motivo, {"gerou": motivo})
        assert ok, porque
        self.gravar(list(ler(self.pasta / f"no{self.n}")))
        return d

    def fase(self, lid="P"):
        return self.b.execute("SELECT fase FROM passaporte WHERE livro_id = ?", (lid,)).fetchone()[0]

    def ficha(self, lid="P"):
        r = self.b.execute("SELECT p.fase, d.situacao_prazo, d.inscricao_fim, l.titulo, l.estrela, l.selo_livro FROM livro l JOIN passaporte p "
                           "ON p.livro_id = l.id JOIN livro_dados d ON d.livro_id = l.id WHERE l.id = ?", (lid,)).fetchone()
        return tuple(r)


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


# --------------------------------------------------------------------------------- 1. a edição nova abre o livro
def test_a_edicao_nova_abre_o_livro_que_esperava_no_arquivo(linha):
    """O mesmo livro, com o prazo e o título da edição que chegou; o selo guarda o que a passada alcançou; e a passagem seguinte não muda nada."""
    linha.gravar(_programa())
    valor = {"Valor": {"valor": "R$ 50.000,00", "trecho": "cada projeto recebe R$ 50.000,00", "pagina": 3}}
    r, repetido = linha.passagem(*(_fonte(n, itens=_fonte().dados["itens"] | valor) for n in ("1", "2")))        # dois canais, na mesma passagem
    assert r["faltam"] == repetido["faltam"] == ["Resultado", "Prazo de recurso", "Requisitos", "Anexos"]     # os da passada não contam mais
    aberta = ("preparacao", "aberta", NOVA.isoformat(), f"{NOME} {NOVA.year}", "bronze", "ouro")
    assert (r["livro"], r["novo"], r["prazo"]) == ("P", False, "aberta") and linha.ficha() == aberta
    situacao = {}
    for item, sit, valor in linha.b.execute("SELECT item, situacao, valor FROM certidao WHERE livro_id = 'P'"):
        situacao.setdefault(sit, {})[item] = valor
    assert set(situacao) == {"comprovado", "pendente"}                                                     # nada contestado: a passada era verdade
    assert set(situacao["pendente"]) == set(edicao.ITENS) and _br(PASSADA) in situacao["pendente"]["Prazo de inscrição"]
    assert set(situacao["comprovado"]) == {i for i in itens.DOZE if i not in edicao.ITENS} | {"Prazo de inscrição", "Valor"}   # o do programa continua
    assert linha.b.execute("SELECT COUNT(*) FROM certidao WHERE item = 'Valor' AND situacao = 'comprovado'").fetchone()[0] == 1
    assert linha.b.execute("SELECT link_oficial FROM livro WHERE id = 'P'").fetchone()[0] == "https://fundoalfa.org.br/novo-2.pdf"
    passos = linha.b.execute("SELECT COUNT(*) FROM passagem").fetchone()[0]
    for _ in range(3):
        linha.passagem()
        assert linha.ficha() == aberta
    assert linha.b.execute("SELECT COUNT(*) FROM passagem").fetchone()[0] == passos                         # R28: sem vai e volta


def test_a_edicao_que_chegou_antes_de_o_livro_esperar_por_ela_abre_depois(linha):
    """O anúncio de 2027 chegou com a edição de 2026 ainda aberta, ou foi engolido até 25/12/2026: o livro abre com o achado que ele já tem."""
    linha.gravar([*_programa(), *_programa("SO A PASSADA", titulo="Concurso Beta de Memória Oral 2026")])
    linha.chegou(_fonte("velho", PASSADA, dias=50), _fonte("novo", dias=20), livro_id="P")
    linha.chegou(_fonte("nasceu", titulo="Concurso Beta de Memória Oral 2027", dias=20), livro_id="SO A PASSADA")   # foi dele que o livro nasceu
    [r] = linha.passagem()
    assert (r["livro"], r["como"]) == ("P", "a edição nova que o livro já guardava") and linha.ficha()[:3] == ("preparacao", "aberta", NOVA.isoformat())
    assert linha.passagem() == [] and linha.fase("SO A PASSADA") == "arquivo"

    # e com a passada encerrada ontem e o livro ainda no Farol: primeiro ele encerra, depois abre
    nome = "Mostra Delta de Teatro Popular"
    linha.gravar(_programa("NO FAROL", titulo=f"{nome} 2026", fase="analise externa"))
    linha.mover("NO FAROL", "farol")
    linha.chegou(_fonte("antigo", PASSADA, titulo=f"{nome} 2026", dias=50), livro_id="NO FAROL")
    linha.passagem(_fonte("hoje", lid="NO FAROL", titulo=f"{nome} {NOVA.year}"))
    assert linha.fase("NO FAROL") == "arquivo" and "NO FAROL" not in edicao.aberturas(linha.b)
    linha.passagem()
    assert linha.ficha("NO FAROL")[:3] == ("preparacao", "aberta", NOVA.isoformat()) and "NO FAROL" in edicao.aberturas(linha.b)


def test_o_titulo_ganha_a_edicao_nova_e_guarda_o_nome():
    t = edicao.titulo_da_edicao
    assert t("Labora: fortalecer trabalhadores 2024 — Brasil", "Fundo Brasil lança o Labora 2027 (até 05/02/2027)") == \
        "Labora: fortalecer trabalhadores 2027 — Brasil"
    assert t("Edital nº 3/2025 do Fundo Alfa", "Edital nº 7/2026 do Fundo Alfa &#8211; Cultura") == "Edital nº 7/2026 do Fundo Alfa – Cultura"   # o número muda junto
    assert t("Prêmio Alfa", "Prêmio Alfa 2027") is None and t(f"{NOME} 2027", f"{NOME} 2026") is None      # sem o ano, ou com o mais novo, fica como está
    assert edicao.ano_do_titulo("Prêmio Alfa 2026: inscrições até 31 de jan. de 2027") == 2026             # a data citada não é a edição
    assert edicao.ano_do_titulo("Prêmio Alfa até 31/01/2027") == 0 and edicao.ano_do_titulo("Lei 14.903/2024, edital 5/2026") == 2026


# --------------------------------------------------------------------------------- 2. o que não prova outra edição não abre
def _nova(linha, a: Achado, lid: str = "P"):
    return edicao.nova(linha.b, lid, a, HOJE)


def test_so_a_fonte_com_o_prazo_e_o_trecho_abre_o_livro(linha):
    linha.gravar(_programa())
    assert _nova(linha, _fonte())["fim"] == NOVA
    sem_trecho = {"itens": {}, "fim": f"{NOVA} 23:59:00.000000"}
    for porque, a in {"o Interceptador leu outro documento": _fonte(motor="interceptador"), "o prazo já passou": _fonte(ate=HOJE - timedelta(days=1)),
                      "o título genérico não diz o programa": _fonte(titulo="EDITAL DE CHAMAMENTO PÚBLICO Nº 001/2027"),
                      "o campo do portal não traz o trecho": _fonte(ate=None, **sem_trecho), "a notícia não fala do prazo": _fonte(ate=None),
                      "o endereço é de outro programa": _fonte(link="https://fundoalfa.org.br/labora-lanca-quinto-edital-para-fortalecer-trabalhadores-informais/")}.items():
        assert _nova(linha, a) is None, porque
    trecho = {"itens": {}, "canivete": {"datas": [{"data": NOVA.isoformat(), "trecho": f"As inscrições vão até {_br(NOVA)}", "prazo": True}]}}
    assert _nova(linha, _fonte(ate=None, **trecho))["prazo"]["como"] == "trecho"                           # a data que o motor guardou com a frase
    generico = _fonte(titulo="EDITAL DE CHAMAMENTO PÚBLICO Nº 001/2027", link="https://www.fundoalfa.org.br/p-2026.pdf/")
    assert _nova(linha, generico)["fim"] == NOVA                                                           # no endereço do próprio livro, ele prova (R22)


def test_a_mesma_edicao_nao_e_outra(linha):
    """A prorrogação, a retificação e o livro que já guarda a edição desse ano: quem decide é o Claude (a lista do dia)."""
    perto = HOJE - timedelta(days=20)
    linha.gravar([*_programa("PERTO", perto, f"{NOME} {NOVA.year - 1}"), *_programa("DO ANO", titulo=f"{NOME} {NOVA.year}")])
    assert _nova(linha, _fonte(titulo=NOME), "PERTO") is None                                              # menos de 200 dias, e o título sem o ano
    prorrogado = f"Inscrições prorrogadas até {_br(NOVA)}"
    assert _nova(linha, _fonte(trecho=prorrogado), "PERTO") is None and _nova(linha, _fonte(), "DO ANO") is None
    assert (NOVA.year > perto.year) == bool(_nova(linha, _fonte(), "PERTO"))                               # o título diz o ano seguinte: é outra


def test_o_livro_fechado_por_decisao_nao_abre_sozinho(linha):
    """R11, R39: a titular arquivou; ou o Claude leu o edital e o programa está fora do perfil, ou já decidiu depois deste anúncio. O catálogo
    espera sempre a próxima edição (R44, R65)."""
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for lid in ("P", "TITULAR", "FORA", "DEPOIS", "ANTES", "captacao-900"):
        linha.gravar(_programa(lid))
    linha.gravar([criar("veredito.gravado", "t", {"livro_id": lid, "origem": "chrome", "decisao": d, "em": em}, em) for lid, d, em in (
        ("FORA", "arquivar", AGORA), ("captacao-900", "arquivar", AGORA), ("DEPOIS", "encerrada", agora), ("ANTES", "encerrada", AGORA))])
    linha.gravar([ev("livro.passagem", livro_id="TITULAR", de="arquivo", para="recepcao", em="2026-11-01T10:00:00+00:00", autorizado_por="regencia"),
                  ev("livro.passagem", livro_id="TITULAR", de="recepcao", para="arquivo", em="2026-11-02T10:00:00+00:00", autorizado_por="regencia",
                     motivo="pela titular: não nos interessa")])
    abre = {lid: _nova(linha, _fonte(), lid) for lid in ("P", "TITULAR", "FORA", "DEPOIS", "ANTES", "captacao-900")}
    assert {lid for lid, x in abre.items() if x} == {"P", "ANTES", "captacao-900"}
    assert abre["P"]["titulo"] == f"{NOME} {NOVA.year}" and abre["captacao-900"]["titulo"] is None         # o nome do catálogo não muda


def test_nenhum_prazo_abre_o_livro_duas_vezes(linha):
    """R28: a data era de outra coisa, o livro voltou ao arquivo, e o mesmo anúncio chega de novo no dia seguinte."""
    sem_ano = "Concurso Gama de Memória Oral"
    linha.gravar([*_programa(), *_programa("SEM ANO", titulo=sem_ano)])
    linha.passagem(_fonte(), _fonte("g", lid="SEM ANO", titulo=sem_ano))
    for lid in ("P", "SEM ANO"):
        assert linha.fase(lid) == "preparacao"
        linha.mover(lid, "arquivo", "o prazo encerrou")
        linha.gravar([ev("livro.datas", livro_id=lid, inscricao_inicio=None, inscricao_fim=PASSADA.isoformat(), situacao_prazo="encerrada")])
    assert linha.fase() == "arquivo" and _nova(linha, _fonte("2")) is None and _nova(linha, _fonte("h", titulo=sem_ano), "SEM ANO") is None
    depois = NOVA + timedelta(days=370)
    assert _nova(linha, _fonte("3", NOVA + timedelta(days=30))) is None                                    # a prorrogação da mesma edição: a lista do Claude
    assert _nova(linha, _fonte("4", depois))["fim"] == depois                                              # e a edição do ano seguinte abre


# --------------------------------------------------------------------------------- 3. o que é da edição passada fica com ela
def test_o_que_se_fez_na_edicao_passada_nao_conta_para_a_atual(linha):
    """O veredito, as buscas e a leitura do Claude valiam para o edital de antes: com eles, o de agora iria ao Farol sem ninguém ler (R65), e
    nem o Interceptador nem o motor o procurariam."""
    from eldorado.base.cartorio import identidade, localizador
    from eldorado.base.cerebro.livros_motores import ja_pesquisado
    from eldorado.base.farol.criterios import dos_livros
    from eldorado.base.painel.enquadramento import leituras_do_chrome
    from eldorado.motores.pilotos.interceptador import carregar, fila, voos_por_livro
    b, buscas = linha.b, ((1, "abordagem 1"), (2, "abordagem 1"), (1, "motor m"))
    linha.gravar([*_programa(), *(_certidao("P", item, valor, "verificacao externa") for item, valor in (("Valor", "R$ 20.000,00"), ("Objeto", "apoio a projetos"))),
                  criar("veredito.gravado", "t", {"livro_id": "P", "origem": "chrome", "decisao": "encerrada", "motivo": "fechou em abril", "em": AGORA}, AGORA),
                  *(criar("tentativa.registrada", "t", {"livro_id": "P", "fase": "preparacao", "ferramenta": f, "numero": n, "em": f"2026-10-22T1{n}:00:00+00:00",
                                                        "resultado": "sem"}, AGORA) for n, f in buscas)])
    b.execute("INSERT INTO documento (id, url, obtido_em, tipo, sha256) VALUES (7, 'https://fundoalfa.org.br/p-2026.pdf', ?, 'pdf', 's7')", (AGORA,))
    b.execute("INSERT INTO pagina (documento_id, numero, texto_zstd, caracteres) VALUES (7, 1, ?, 9)", (zstandard.ZstdCompressor().compress(TABELA_100.encode()),))
    b.execute("INSERT INTO certidao (livro_id, item, valor, documento_id, pagina, trecho, fase, situacao, em) VALUES ('P', 'Requisitos', 'nota mínima 60', 7, 1, 'nota', "
              "'certificacao', 'comprovado', ?)", (AGORA,))
    b.commit()

    def conta():
        [lv] = [x for x in localizador.carregar(b) if x["id"] == "P"]
        return {"a tela": "P" in leituras_do_chrome(b), "a fila do Comandante": "P" in solucao.lidos_pelo_chrome(b) | solucao.negados_pelo_chrome(b),
                "o índice": bool(lv["veredito"]), "a identidade": "P" in identidade._contexto(b)[1], "o teto do Interceptador": "P" in voos_por_livro(b),
                "a abordagem": bool(carregar(b, ["P"])[0].tentadas), "o motor": ja_pesquisado(b, "P", "m"), "os critérios do Farol": bool(dos_livros(b, ["P"]))}
    assert all(conta().values()), conta()
    linha.passagem(_fonte())
    assert not any(conta().values()), conta()
    [x] = [x for x in solucao.avaliar(b, HOJE) if x["id"] == "P"]
    assert (x["solucao"], x["estrela"]) == ("em busca", "bronze")                                          # o Interceptador procura o que falta
    assert [lv.tentadas for lv in fila(b, HOJE.isoformat()) if lv.id == "P"] == [set()]                    # com todas as abordagens de novo
    linha.mover("P", "analise externa")
    assert [x["solucao"] for x in solucao.avaliar(b, HOJE) if x["id"] == "P"] == ["chrome"]                 # o objeto que ele leu na passada não é a leitura desta
    linha.mover("P", "farol")
    assert solucao.bronze_sem_leitura_no_farol(b) == ["P"]
    linha.gravar([ev("veredito.gravado", livro_id="P", origem="chrome", decisao="valido", em=datetime.now(timezone.utc).isoformat(timespec="seconds")),
                  _certidao("P", "Valor", "R$ 50.000,00", "verificacao externa", em=datetime.now(timezone.utc).isoformat(timespec="seconds"))])
    assert "P" in solucao.lidos_pelo_chrome(b) and "P" in leituras_do_chrome(b)                             # e o que ele leu agora vale
    assert solucao.bronze_sem_leitura_no_farol(b) == []


def test_a_certidao_da_edicao_passada_nao_e_reaberta(linha):
    """A régua que devolve a certidão contestada sem razão (R46) não traz o «até 20 de abril» da passada para a edição atual."""
    b = linha.b
    linha.gravar([*_programa(), _certidao("P", "Prazo de inscrição", "até 20 de abril", trecho="publicado em 01/03/2026: até 20 de abril", situacao="contestado"),
                  *(_certidao("P", item, valor, "verificacao externa", situacao="contestado") for item, valor in (("Valor", "R$ 9.000,00"), ("Objeto", "apoio a projetos"))),
                  *_programa("OUTRO", titulo="Concurso Beta 2026"),
                  _certidao("OUTRO", "Prazo de inscrição", "até 20 de abril", trecho="publicado em 01/03/2026: até 20 de abril", situacao="contestado")])
    assert set(auditoria.a_reabrir(b)) == {"P", "OUTRO"} and len(solucao._certidoes(b, {"P"})[1]) == 2
    linha.passagem(_fonte())
    linha.passagem()
    contestadas = b.execute("SELECT item, valor FROM certidao WHERE livro_id = 'P' AND situacao = 'contestado'").fetchall()
    assert ("Prazo de inscrição", "até 20 de abril") in [tuple(c) for c in contestadas] and "P" not in auditoria.a_reabrir(b)
    assert len(solucao._certidoes(b, {"P"})[1]) == 1                                                      # o objeto é do programa: a leitura dele ainda vale
    assert linha.ficha()[:3] == ("preparacao", "aberta", NOVA.isoformat())


def test_a_edicao_passada_fica_na_pagina_do_livro_e_na_previsao(linha):
    from eldorado.base.analise import programas
    from eldorado.base.cartorio.historia import historia_completa
    linha.gravar(_programa())
    assert historia_completa(linha.b, "P")["anteriores"] == []
    linha.passagem(_fonte())
    h = historia_completa(linha.b, "P")
    [antes] = h["anteriores"]
    assert (antes["livro"]["titulo"], antes["livro"]["link_oficial"]) == (f"{NOME} 2026", "https://fundoalfa.org.br/p-2026.pdf")
    assert antes["dados"]["inscricao_fim"] == PASSADA.isoformat() and antes["edicao"]["abriu_a_atual_em"][:4] == str(HOJE.year)
    assert {c["item"] for c in antes["certidoes"] if c["situacao"] == "comprovado"} == set(itens.DOZE)      # os 12 itens da passada, como estavam
    assert {c["item"]: c["valor"] for c in h["certidoes"]}["Prazo de inscrição"] == f"até {_br(NOVA)}" and "Valor" not in {c["item"] for c in h["certidoes"]}
    assert edicao.passada(linha.b, "P", edicao.abertura(linha.b, "P")) == {"titulo": f"{NOME} 2026", "link": "https://fundoalfa.org.br/p-2026.pdf",
                                                                           "ate": PASSADA.isoformat()}
    [p] = programas.programas(linha.b, HOJE)
    assert len(p["edicoes"]) == 2 and p["edicoes"][0].year == 2026                                         # R57: duas edições, a previsão da próxima


# --------------------------------------------------------------------------------- 4. o prazo em dúvida vai ao Claude no Chrome
def test_o_prazo_em_duvida_vai_a_lista_do_claude_uma_vez_por_data(linha):
    """O livro encerrou por uma certidão automática, e a fonte (ou outra certidão) diz que a inscrição está aberta. Não entram: o que o Claude já
    leu no edital, sem notícia de prorrogação; o que ele decidiu depois; a cidade do interior de outro estado; e a palavra do Interceptador."""
    ontem, ate = HOJE - timedelta(days=2), HOJE + timedelta(days=40)
    livros = ("FONTE", "CERTIDAO", "LIDO", "PRORROGADO", "DECIDIDO", "LONGE", "INTERCEPTADOR", "SEM NOTICIA")
    for lid in livros:
        linha.gravar(_programa(lid, ontem, f"Concurso {lid.title()} de Memória {HOJE.year}", **({"abrangencia": "municipal_fora_go"} if lid == "LONGE" else {})))
    for lid in livros[:-1]:
        if lid != "CERTIDAO":
            linha.chegou(_fonte(lid, ate, titulo=f"Concurso {lid.title()} de Memória {HOJE.year}", motor="interceptador" if lid == "INTERCEPTADOR" else "fonte",
                                trecho=f"Inscrições prorrogadas até {_br(ate)}" if lid == "PRORROGADO" else None, dias=1), livro_id=lid)
    linha.gravar([_certidao("CERTIDAO", "Prazo de inscrição", f"até {_br(ate)}", trecho=f"As inscrições vão até {_br(ate)}"),
                  _certidao("CERTIDAO", "Prazo de inscrição", _br(ontem), trecho=f"Encerramento: {_br(ontem)}"),
                  *(_certidao(lid, "Prazo de inscrição", f"até {_br(ontem)}", "verificacao externa") for lid in ("LIDO", "PRORROGADO")),
                  ev("veredito.gravado", livro_id="DECIDIDO", origem="chrome", decisao="encerrada", em=datetime.now(timezone.utc).isoformat(timespec="seconds"))])
    duvida = prazo_da_fonte.em_duvida(linha.b, HOJE)
    assert set(duvida) == {"FONTE", "CERTIDAO", "PRORROGADO"} and len(prazo_da_fonte.em_duvida(linha.b, HOJE, 2)) == 2
    assert duvida["FONTE"] == {"ate": ate.isoformat(), "motor": "fonte", "link": "https://fundoalfa.org.br/novo-FONTE.pdf", "trecho": f"Inscrições até {_br(ate)}"}

    pasta = linha.pasta / "lotes"
    analise_externa.atualizar_lote_do_dia(linha.b, pasta, HOJE)
    lote = json.loads((pasta / f"lote-{HOJE}.json").read_text(encoding="utf-8"))
    assert {x["livro_id"]: x["reconferir_prazo"] for x in lote["livros"]} == duvida
    assert not any(x["verificacao_para_expurgo"] for x in lote["livros"]) and "'reconferir_prazo'" in lote["instrucoes"]
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    linha.gravar([ev("veredito.gravado", livro_id=lid, origem="chrome", decisao="encerrada", em=agora) for lid in duvida])
    assert prazo_da_fonte.em_duvida(linha.b, HOJE) == {}                                                   # respondido, não volta


def test_o_que_o_claude_confirma_sai_do_arquivo_para_o_farol(linha):
    """O caminho inteiro da dúvida: o lote, a resposta com o prazo do edital, e o livro no Farol."""
    ontem, ate, edital = HOJE - timedelta(days=2), HOJE + timedelta(days=40), "https://fundoalfa.org.br/fonte-2026.pdf"
    linha.gravar(_programa("FONTE", ontem, f"Concurso Beta de Memória Oral {HOJE.year}"))
    linha.chegou(_fonte("beta", ate, titulo=f"Concurso Beta de Memória Oral {HOJE.year}", dias=1), livro_id="FONTE")
    assert linha.fase("FONTE") == "arquivo" and set(prazo_da_fonte.em_duvida(linha.b, HOJE)) == {"FONTE"}
    lido = [{"item": "Prazo de inscrição", "valor": f"até {_br(ate)}", "trecho": f"inscrições até {_br(ate)}", "pagina": 3, "url": edital}]
    d = linha.diario()
    importar(json.dumps({"vereditos": [{"livro_id": "FONTE", "decisao": "valido", "motivo": "aberto", "itens": lido}]}), linha.b, d)
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    for _ in range(2):
        linha.passagem()
        assert linha.ficha("FONTE")[:3] == ("farol", "aberta", ate.isoformat())


def test_o_edital_novo_vai_ao_claude_com_o_da_edicao_anterior(linha, bancos):
    """Sem isso ele leria o site do programa e traria os itens do edital de antes. E o livro não vai ao fim da lista como quem já teve resposta,
    nem a Sala dá o lote por respondido."""
    from eldorado.base.painel import sala
    linha.gravar([*_programa(), criar("veredito.gravado", "t", {"livro_id": "P", "origem": "chrome", "decisao": "encerrada", "em": AGORA}, AGORA)])
    linha.passagem(_fonte())
    d = linha.diario()
    assert Passaporte(linha.b, d).mover("P", "analise externa", "R65: o Claude lê antes do Farol", {"gerou": "ao Claude"})[0]
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    lotes = linha.pasta / "verificacao" / "lotes"
    analise_externa.atualizar_lote_do_dia(linha.b, lotes, HOJE)
    [x] = json.loads((lotes / f"lote-{HOJE}.json").read_text(encoding="utf-8"))["livros"]
    assert x["edicao_anterior"] == {"titulo": f"{NOME} 2026", "link": "https://fundoalfa.org.br/p-2026.pdf", "ate": PASSADA.isoformat()}
    assert "reconferir_prazo" not in x and "retorno" not in x and set(x["faltam"]) >= {"Valor", "Requisitos", "Anexos"}
    [i] = [i for i in sala.montar(linha.b, bancos["cerebro"], linha.pasta, [])["instrumentos"] if i["id"] == "ve_bloqueadas"]
    assert (i["valor"], i["motivo"]) == (1, f"sem retorno: lote-{HOJE}")


# --------------------------------------------------------------------------------- 5. o que está aberto na fonte não sai por «sem dados»
def test_o_livro_aberto_na_fonte_nao_sai_por_sem_dados(linha):
    """R27: «o prazo não aberto». A regra não mudou: o que a fonte diz fechado, ou não diz, sai como antes."""
    ate = HOJE + timedelta(days=30)
    for lid, titulo in (("ABERTO", "Concurso Aberto de Memória 2026"), ("FECHADO", "Concurso Fechado de Memória 2026"), ("MUDO", "Concurso Mudo de Memória 2026")):
        linha.gravar([criar("livro.criado", "t", {"id": lid, "missao": "oportunidades", "chave": lid, "titulo": titulo, "uf": "GO", "orgao": "Fundo", "estrela": "sem",
                                                  "selo_livro": "sem", "situacao": "aguardando", "criado_em": AGORA, "atualizado_em": AGORA}, AGORA),
                      *(e for e in livro(lid, "arquivo", itens=[]) if e.tipo == "livro.passagem"),
                      criar("livro.decupado", "t", {"livro_id": lid, "validacao": "aprovado", "validado_em": AGORA, "situacao_prazo": "sem prazo", "abrangencia": "estadual_go",
                                                    "esfera": "estadual"}, AGORA)])
    linha.chegou(_fonte("a", ate, titulo="Concurso Aberto de Memória 2026"), livro_id="ABERTO")
    linha.chegou(_fonte("b", HOJE - timedelta(days=5), titulo="Concurso Fechado de Memória 2026"), livro_id="FECHADO")
    d = linha.diario()
    assert expurgar(linha.b, d, datetime.now(timezone.utc))["excluidos_sem_dados"] == 2
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert dict(linha.b.execute("SELECT id, situacao FROM livro").fetchall()) == {"ABERTO": "aguardando", "FECHADO": "excluido", "MUDO": "excluido"}


# --------------------------------------------------------------------------------- 6. a data certa, na régua e na tela
@pytest.mark.parametrize(("trecho", "vale"), [
    ("Publicado em: 13/04/2026 10:00", False), ("Atualizado em 26/10/2026 13h43", False), ("Publicação do resultado final 16/07/2026", False),
    ("Publicado no Diário Oficial Eletrônico do Município, Edição n.º 1961, datado de 08 de junho de 2026", False),
    ("I - Prazo de inscrição: da data de publicação deste regulamento até 28 de maio de 2026", True), ("Da publicação até 20 de junho de 2026", True),
    ("Publicado em 01/12/2026: inscrições de 4 a 13 de janeiro", True), ("30/11/2026", True), ("Encerramento: 30/11/2026", True)])
def test_a_data_da_publicacao_nao_e_o_prazo_de_inscricao(trecho, vale):
    """Por «Publicado em: 13/04/2026 10:00» encerrou um chamamento de CMDCA que ainda não tinha prazo certificado (R70)."""
    outro = auditoria.trecho_de_outro_assunto("Prazo de inscrição", "a data", trecho, "certificacao")
    assert (outro is None) == vale
    assert auditoria.trecho_de_outro_assunto("Prazo de inscrição", "a data", trecho, "verificacao externa") is None        # quem leu o edital responde


def test_a_certidao_contestada_nao_esconde_a_que_vale():
    """A tela passava todas as certidões do item, e a contestada mais nova ganhava da que está em pé (R40)."""
    cs = [{"id": 1, "item": "Valor", "valor": "R$ 10 mil", "situacao": "comprovado", "fase": "certificacao"},
          {"id": 2, "item": "Valor", "valor": "R$ 99", "situacao": "contestado", "fase": "verificacao externa", "trecho": "R$ 99", "pagina": 1},
          {"id": 3, "item": "Valor", "valor": "R$ 7 mil", "situacao": "pendente", "fase": "verificacao externa", "trecho": "R$ 7 mil", "pagina": 1},
          {"id": 4, "item": "Anexos", "valor": "Anexo I", "situacao": "contestado", "fase": "certificacao"}]
    m = itens.melhor(cs)
    assert (m["Valor"]["id"], m["Anexos"]["id"]) == (1, 4) and not itens.resolvido(m["Anexos"])              # só ela: aparece, e não conta
