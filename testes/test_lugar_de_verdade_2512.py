"""O lugar do edital é um lugar de verdade, com o nome inteiro (25/12/2026; R20, R27, R30, R31, R46, R52).

1. A cidade se lê inteira e se confere na lista oficial: a ficha guardava «São», «Senador», «atuação» ou a região («Nordeste») em 140 dos 312 livros
   vivos com município, e os editais de Barro Alto, Cachoeira Dourada, Estrela do Norte e Lagoa Santa (GO) saíam como de Barro, Cachoeira, Estrela
   e Lagoa, de outros estados.
2. «Estado de conservação», «Secretaria de Estado da Educação» e «município de nascimento» eram o Território certificado de 228 livros vivos.
3. A leitura do Claude guarda o edital, menos o da prefeitura do interior de outro estado, que a titular mandou expurgar (R52): 44 voltariam.
4. A página do governo que anuncia a abertura não é menu: o patrocínio permanente do BNDES, de ouro, estava fora do Farol desde 14/12/2026."""
from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from conftest import AGORA, ev
from test_comandante_expurgo import _l
from test_edicao_nova_2512 import Linha, _br, _certidao
from test_selo_ao_encerrar_2512 import DEPOIS, PELO_PORTAO, SEM_DADOS, _como, _expulsar, _expurgo

from eldorado.base.cartorio import auditoria, localizacao, resgate
from eldorado.base.cartorio.certificacao import Pagina, localizar
from eldorado.base.missao import itens as I
from eldorado.base.missao import portao
from eldorado.base.missao.territorio import cidade_citada, lugar_inteiro
from eldorado.base.nucleo.eventos import ler

HOJE = date.today()
ABERTO = HOJE + timedelta(days=60)


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


# ------------------------------------------------------------------------------- 1. o nome inteiro, e só o que é cidade
@pytest.mark.parametrize("texto, cidade", [
    ("Prefeitura Municipal de São Paulo", "São Paulo"), ("edital do município do Rio de Janeiro para 2027", "Rio de Janeiro"),
    ("MUNICÍPIO DE SENADOR CANEDO-GO", "SENADOR CANEDO"), ("Prefeitura de Não-Me-Toque", "Não-Me-Toque"),
    ("Município de Alta Floresta D’Oeste, em Rondônia", "Alta Floresta D’Oeste"), ("Prefeitura Municipal de Barro Alto", "Barro Alto"),
    ("PREFEITURA MUNICIPAL DE SAO JOAO DALIANCA", "SAO JOAO DALIANCA"), ("Prefeitura de Guajará Mirim", "Guajará Mirim"),
    ("Fundo Municipal de Saúde de Posse", "Posse"), ("Secretaria Municipal de Cultura de Goiânia", "Goiânia"),
    ("Fundo Municipal dos Direitos da Criança de Rio Verde", "Rio Verde"), ("Fundação Cultural de Balneário Piçarras", "Balneário Piçarras"),
    ("a entidade da Prefeitura, e o município de Anápolis", "Anápolis"),
    ("Secretaria Municipal de Saúde", None), ("Fundo Municipal de Assistência Social", None), ("município de atuação da instituição", None),
    ("São Gabriel da Palha, município do Espírito Santo", None), ("municípios do estado", None), ("Prefeitura", None), (None, None)])
def test_o_nome_inteiro_da_cidade(texto, cidade):
    achou = cidade_citada(texto)
    assert (achou and achou[0]) == cidade


def test_a_ficha_guarda_a_cidade_inteira_e_a_regiao_nao_e_cidade(linha):
    """O caso do AltEditais: o Território «Nordeste, PE» virava o município «Nordeste», e a esfera, municipal."""
    casos = {"canedo": ("Município de Senador Canedo", "Senador Canedo"), "regiao": ("Nordeste, PE", None), "sao": ("MUNICÍPIO DE SÃO PAULO", "SÃO PAULO")}
    for lid, (territorio, _) in casos.items():
        _l(linha.b, lid, f"Edital de apoio a projetos {lid}", "Comissão organizadora", f"https://alfa.example.org/{lid}", uf=None)
        linha.b.commit()
        linha.gravar([_certidao(lid, "Território", territorio, fase="verificacao externa")])
    linha.no(auditoria.no_auditar)
    prova = localizacao.provas({"territorio": "Nordeste, PE"})
    assert dict(linha.b.execute("SELECT livro_id, municipio FROM livro_dados").fetchall()) == {lid: c[1] for lid, c in casos.items()}
    assert (prova["uf"], prova.get("municipio"), prova.get("esfera")) == ("PE", None, None)


@pytest.mark.parametrize("ficha, prova", [
    ({"territorio": "MUNICÍPIO DE PADRE BERNARDO - GO"}, ("GO", "Padre Bernardo", "municipal")), ({"territorio": "Jataí/GO"}, ("GO", "Jataí", "municipal")),
    ({"territorio": "Região da AMUREL/SC (Armazém, Braço do Norte, Grão-Pará, Gravatal)"}, ("SC", None, None)),
    ({"territorio": "Bacia do Rio Doce e Litoral Norte (MG/ES), 49 municípios"}, (None, None, None)), ({"territorio": "Estado do Pará"}, ("PA", None, None)),
    ({"orgao": "Secretaria Municipal de Cultura de Goiânia"}, (None, "Goiânia", "municipal")),
    ({"orgao": "Fundo Municipal de Assistência Social"}, (None, None, "municipal"))])
def test_a_localizacao_do_livro_so_com_lugar_que_existe(ficha, prova):
    p = localizacao.provas(ficha)
    assert (p.get("uf"), p.get("municipio"), p.get("esfera")) == prova


GOIANAS = {"barroalto": "Barro Alto", "cachoeiradourada": "Cachoeira Dourada", "estreladonorte": "Estrela do Norte", "lagoasanta": "Lagoa Santa", "ceres": "Ceres"}


@pytest.mark.parametrize("site", GOIANAS)
def test_o_edital_da_prefeitura_goiana_aberto_fica_no_farol(linha, site):
    """«Barro Alto» existe em Goiás e na Bahia, e o pedaço «Barro», só no Ceará: o edital aberto e lido pelo Claude saía até do Farol."""
    cidade = GOIANAS[site]
    _l(linha.b, site, "Edital de Chamamento Público nº 1/2027 – projetos de organizações da sociedade civil", f"Prefeitura Municipal de {cidade}",
       f"https://www.{site}.go.gov.br/editais/chamamento-1-2027.pdf", fase="farol", uf="GO", dias=5)
    linha.b.execute("UPDATE livro_dados SET validado_em = '2026-11-01T00:00:00+00:00'")      # validado antes das certidões: a passagem o confere em qualquer dia
    linha.b.commit()
    linha.gravar([_certidao(site, "Prazo de inscrição", f"até {_br(ABERTO)}", fase="verificacao externa"),
                  _certidao(site, "Esfera", "Municipal", fase="verificacao externa")])
    linha.no(auditoria.no_auditar)
    assert _como(linha, site)[0] != "excluido"
    assert tuple(linha.b.execute("SELECT abrangencia, municipio FROM livro_dados WHERE livro_id = ?", (site,)).fetchone()) == ("municipal_go", cidade)
    certas = {"Requisitos": {"valor": f"poderão participar organizações da sociedade civil com sede no município de {cidade}."}}
    assert (auditoria.restricao_de_participacao(certas) or (cidade, "GO"))[1] == "GO"


def test_a_cidade_que_so_existe_fora_de_goias_e_de_fora():
    """O nome que está em dois estados, e nenhum é Goiás, prova que o edital é de fora; o da capital é o da capital."""
    de = lambda texto: auditoria.cidade_e_uf(texto)  # noqa: E731
    assert de("Estado do Ceará — Prefeitura Municipal de Pedra Branca") == ("Pedra Branca", "CE") and de("Município de Cafelândia, PR")[1] == "PR"
    assert de("Prefeitura Municipal de Teresina") == ("Teresina", "PI") and de("Prefeitura de Palmas") == ("Palmas", "TO")
    assert [de(f"Prefeitura de {c}") for c in ("Lagoa Santa", "Valparaíso", "Santa Cruz")] == [None] * 3          # há uma em Goiás com esse nome, ou começo
    certas = {"Requisitos": {"valor": "organizações com sede no município de Pedra Branca há dois anos"}}
    assert auditoria.participacao(certas) == ("municipal_fora_go", "Pedra Branca")
    for texto, cidade in (("com sede no município de São José dos Campos há dois anos", ("São José dos Campos", "SP")),
                          ("com sede no município de Campinas ou região", ("Campinas", "SP")), ("do município de Barro Alto, com dois anos", None),
                          ("sediadas no município de Colíder / Mato Grosso", ("Colíder", "MT")), ("do município de atuação da entidade", None)):
        assert auditoria.restricao_de_participacao({"Requisitos": {"valor": f"organizações {texto}"}}) == cidade, texto


def test_o_fundo_de_saude_da_cidade_goiana_passa_no_portao():
    """O título cortado: «O Fundo Municipal de», com o nome no órgão. Saúde é uma cidade da Bahia, e aqui é o assunto do fundo."""
    ato = {"titulo": "Chamamento público de entidades — O Fundo Municipal de", "orgao": "FUNDO MUNICIPAL DE SAÚDE DE POSSE", "url": "https://sigpub.example/1#ato-3"}
    assert portao.R.municipal_fora_de_goias(ato) is None
    assert portao.R.municipal_fora_de_goias(ato | {"orgao": "FUNDO MUNICIPAL DE SAÚDE DE GARANHUNS"})


def test_sem_a_cidade_nomeada_o_portao_nao_elimina():
    """17/10/2026 (titular): sem cidade verificada não se elimina. «Direitos da Criança e do Adolescente» valia como o nome da cidade, e o edital do
    fundo da criança da capital paulista saiu do Farol como o de uma prefeitura do interior."""
    edital = {"titulo": "Publicação nº 071/CMDCA-SP/2026 – Edital do Fundo Municipal dos Direitos da Criança e do Adolescente – FUMCAD/SP", "uf": "SP"}
    assert portao.R.cidade_verificada(edital) is None and portao.motivo(edital) is None
    assert portao.R.cidade_verificada(edital | {"orgao": "Prefeitura Municipal de Bauru"}) == "Bauru"
    assert portao.motivo(edital | {"orgao": "Prefeitura Municipal de Bauru"}) == portao.DE_OUTRO_ESTADO


# ------------------------------------------------------------------------------- 2. o Território certificado
@pytest.mark.parametrize("texto, valor", [
    ("o bem está em bom estado de conservação do uso. Secretaria de Estado da Educação. Vale para o Estado de Goiás.", "Estado de Goiás"),
    ("a sede no município de nascimento; atendimento no Município de São José\ndos Campos na categoria geral", "Município de São José dos Campos"),
    ("O Município de Rondonópolis com recursos da PNAB seleciona projetos", "Município de Rondonópolis"),
    ("o atestado de matrícula, o estado de direito e o ESTADO DE MG, na capital", "ESTADO DE MG"),
    ("projetos em todo o território nacional", "todo o território nacional"), ("projetos em todo o Brasil", "em todo o Brasil"),
    ("o estado da arte da reciclagem no município de atuação da entidade", None), ("os municípios do estado; município do Espírito Santo", None)])
def test_o_territorio_certificado_e_um_lugar(texto, valor):
    r = localizar("Território", [Pagina("a" * 64, 1, texto)])
    assert (r and r["valor"]) == valor
    assert not r or valor in r["trecho"]


def test_a_regua_contesta_o_territorio_que_nao_e_lugar_e_o_claude_responde_como_quiser(linha):
    assert lugar_inteiro("Estado de São Paulo que tentam") == "Estado de São Paulo" and lugar_inteiro("em todo o país") is None
    _l(linha.b, "A", "Edital de apoio a projetos A", "Comissão organizadora", "https://alfa.example.org/a")
    _l(linha.b, "B", "Edital de apoio a projetos B", "Comissão organizadora", "https://alfa.example.org/b")
    linha.b.commit()
    linha.gravar([_certidao("A", "Território", "estado de conservação do"), _certidao("A", "Objeto", "apoio a projetos"),
                  _certidao("B", "Território", "Município de Mocoa, na Colômbia", fase="verificacao externa")])
    linha.gravar([ev("livro.decupado", livro_id=x, validacao="aprovado", validado_em="2027-06-01T00:00:00+00:00") for x in "AB"])     # nada mais os traz
    assert auditoria.a_recusar(linha.b) == {"A"}
    linha.no(auditoria.no_auditar)
    assert [tuple(x) for x in linha.b.execute("SELECT livro_id, item, situacao FROM certidao ORDER BY id")] == [
        ("A", "Território", "contestado"), ("A", "Objeto", "comprovado"), ("B", "Território", "comprovado")]
    assert auditoria.a_recusar(linha.b) == set()


# ------------------------------------------------------------------------------- 3. a prefeitura do interior de outro estado sai mesmo lida
@pytest.mark.parametrize("motivo, cidade", [
    ("Edital nº 01/SAS/2026 da Prefeitura de Mogi Guaçu/SP (oficial lido): seleção de OSC", ("Mogi Guaçu", "SP")),
    ("Edital oficial de Tubarão/SC (Chamamento Público 07/2026, Secretaria de Assistência Social)", ("Tubarão", "SC")),
    ("PNAB Jaguaretama-CE, Edital 01/2026, prazo 26/10/2026", ("Jaguaretama", "CE")), ("prêmio municipal da FUNCEP de Canindé-CE (PNAB)", ("Canindé", "CE")),
    ("Instituto Selo Social, em Salto-SP: restrita a organizações do município de Salto/SP", None),
    ("Chamamento da FAPAC para OSC indígena de Mâncio Lima/AC, encerrado", None), ("edital da empresa, só para entidades com sede no município de Colíder/MT", None),
    ("Edital da Prefeitura de Senador Canedo/GO", None), ("Edital da Prefeitura de Fortaleza/CE", None), ("Prefeitura de Cidade Nenhuma/SP", None), (None, None)])
def test_a_prefeitura_de_fora_que_o_veredito_nomeia(motivo, cidade):
    assert auditoria.prefeitura_de_fora(motivo) == cidade


def _lido(linha, lid: str, decisao: str, motivo: str, titulo: str, fase: str = "arquivo", saiu: str | None = SEM_DADOS):
    _l(linha.b, lid, titulo, None, f"https://alfa.example.org/{lid}", fase=fase, uf="BR", dias=30)
    linha.b.commit()
    linha.gravar([_certidao(lid, "Prazo de inscrição", "até 16/11/2026"), ev("veredito.gravado", livro_id=lid, origem="chrome", decisao=decisao, motivo=motivo, em=AGORA),
                  *([_expulsar(lid, saiu)] if saiu else [])])


def test_o_que_a_leitura_guarda_nao_inclui_a_prefeitura_de_fora(linha):
    """R52: os 44 que voltariam ao arquivo continuam fora, e o do estado e o da empresa voltam. O que o portão reconhece pelo título (o de Icó, no Ceará)
    saía e voltava a cada passagem: agora sai uma vez."""
    _lido(linha, "mogi", "arquivar", "Edital 01/2026 da Prefeitura de Mogi Guaçu/SP, só para OSC da cidade", "Edital de chamamento público nº 01/2026 de assistência")
    _lido(linha, "estado", "arquivar", "edital da Secretaria de Cultura do Piauí, só para o estado", "Edital de fomento à cultura nº 02/2026")
    _lido(linha, "empresa", "encerrada", "edital da empresa, só para entidades com sede no município de Colíder/MT", "Edital de projetos sociais da Energia Alfa")
    _lido(linha, "ico", "arquivar", "seleção de organização social para o hospital regional", "Aviso de Chamada Pública Nº 15.002/2026 PREFEITURA MUNICIPAL DE ICÓ/CE", saiu=None)
    assert resgate.reais(linha.b) == {"estado", "empresa", "ico"}
    for _ in range(3):
        linha.no(auditoria.no_auditar)
        _expurgo(linha)
        assert {lid: _como(linha, lid)[0] == "excluido" for lid in ("mogi", "estado", "empresa", "ico")} == \
            {"mogi": True, "estado": False, "empresa": False, "ico": True}
    d = linha.diario()
    auditoria.no_auditar([], {"dados": str(linha.pasta)}, SimpleNamespace(diario=d))
    assert not [e for e in ler(d.pasta) if e.dados.get("livro_id") == "ico" or e.dados.get("id") == "ico"]


@pytest.mark.parametrize("lido", [True, False])
@pytest.mark.parametrize("titulo", ["Edital 1/2027 da Prefeitura Municipal de Icó/CE", "Edital 1/2027 de projetos culturais"])
def test_a_regra_do_lugar_vale_no_farol_e_nao_toca_o_catalogo(linha, titulo, lido):
    """R30: a prefeitura do interior de outro estado sai também do Farol, pelo título ou pela cláusula de quem pode participar. R44: do catálogo, nunca."""
    for lid in ("F", "captacao-901"):
        _lido(linha, lid, "valido" if lido else "pendente", "lido", titulo, fase="farol", saiu=None)
        linha.gravar([_certidao(lid, "Prazo de inscrição", f"até {_br(ABERTO)}", fase="verificacao externa"),
                      _certidao(lid, "Requisitos", "organizações com sede no município de Icó/CE", fase="verificacao externa"),
                      ev("livro.situacao", id=lid, situacao="transferido ao farol", atualizado_em=DEPOIS)])
    linha.no(auditoria.no_auditar)
    assert (_como(linha, "F")[0], _como(linha, "captacao-901")[0]) == ("excluido", "transferido ao farol")


# ------------------------------------------------------------------------------- 4. a página do governo que anuncia a abertura
GOV = "https://www.gov.br/cultura/pt-br/assuntos/noticias/"
BNDES = ("Programa permanente de Patrocínios do BNDES (modalidade Escolha Direta)", "https://www.bndes.gov.br/wps/portal/site/home/transparencia/patrocinios")


@pytest.mark.parametrize("titulo, url, passa", [
    ("BNDES, BNB e Ministério do Meio Ambiente abrem 2º ciclo de apoio a projetos", "https://agenciadenoticias.bndes.gov.br/noticias/bndes-bnb-mma", True),
    ("Funarte lança editais de R$ 1,4 milhão para as artes", GOV + "funarte-lanca", True), ("Lei Rouanet", GOV + "inscricoes-abertas-para-projetos", True),
    ("Fundo Alfa 2027", "https://www.gov.br/x/assuntos/editais/inscricoes-abertas/fundo-alfa", True), (*BNDES, True),
    ("Prêmios", GOV + "premios", False), ("Ações e Programas", "https://www.gov.br/cultura/pt-br/acoes-e-programas", False), ("Editais", GOV + "editais", False),
    ("Ministra visita a obra do museu", GOV + "ministra-visita-museu", False), ("Patrocínios concedidos em 2025", "https://www.gov.br/x/transparencia/patrocinios", False)])
def test_a_pagina_do_governo_que_anuncia_a_abertura_passa(titulo, url, passa):
    assert (portao.motivo({"titulo": titulo, "url": url, "uf": "BR"}) is None) == passa


def test_o_patrocinio_permanente_lido_volta_ao_farol_e_fica(linha):
    """Aberto o ano todo, de ouro, lido em novembro e tirado pelo portão. O da chamada para pesquisador, que o portão de hoje também barra, não volta."""
    casos = {"bndes": BNDES, "cnpq": ("Chamada CNPq de bolsas para pesquisador", "https://www.gov.br/cnpq/pt-br/chamadas/bolsas-pesquisador")}
    for lid, (titulo, url) in casos.items():
        _l(linha.b, lid, titulo, "BNDES", url, fase="farol", dias=60)
        linha.b.commit()
        valores = {item: f"{item} do programa, R$ 9.000,00, 30 dias" for item in I.DOZE} | {
            "Prazo de inscrição": "fluxo contínuo", "Esfera": "federal", "Resultado": "20/12/2026", "Território": "todo o Brasil"}
        linha.gravar([_certidao(lid, item, valor, fase="verificacao externa") for item, valor in valores.items()])
        linha.gravar([ev("veredito.gravado", livro_id=lid, origem="chrome", decisao="itens_do_edital", motivo="fluxo contínuo", em=AGORA),
                      ev("livro.decupado", livro_id=lid, validacao="aprovado", validado_em=AGORA, origem="confirmado", origem_motivo="t"),
                      _expulsar(lid, PELO_PORTAO)])
    for _ in range(3):
        linha.no(auditoria.no_auditar)
        _expurgo(linha)
        assert _como(linha, "bndes") == ("transferido ao farol", "farol", "ouro", "sem")
        assert _como(linha, "cnpq")[0] == "excluido"


# ------------------------------------------------------------------------------- 5. o nome do edital, e não o do botão
def test_o_cartao_de_formato_desconhecido_da_o_nome_do_endereco():
    """No Farol Cultural, cada edital viraria um livro chamado «página do edital →»: 156 achados com esse título desde 17/11/2026."""
    from eldorado.motores.descoberta.estrutura_site import links

    def ler_pagina(corpo: str) -> list[tuple]:
        r = SimpleNamespace(conteudo=f"<main>{corpo}</main>".encode())
        return [(p.titulo, bool(p.extra.get("titulo_do_endereco"))) for p in links(lambda _u: r, "https://farolcultural.art/editais")]
    botao = '<p><a href="{}">página do edital →</a></p>'
    assert ler_pagina(botao.format("/e/premio-danca-senador-canedo-2026")) == [("premio danca senador canedo 2026", True)]
    assert ler_pagina(botao.format("/e/8812")) == [("página do edital →", False)]                      # o endereço não diz o que é
    cartao = '<div class="card"><h3>Prêmio de Dança</h3><a href="/e/1"><img src="x.png"></a><a href="/e/1">página do edital →</a></div>'
    assert ler_pagina(cartao) == [("Prêmio de Dança", False)]
