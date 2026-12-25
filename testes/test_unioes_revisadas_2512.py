"""O que os revisores independentes acharam nas uniões e nas voltas dos livros (25/12/2026; R10, R13, R17, R22, R25, R27, R69).

1. A regra automática dos «sem dados para o selo» não é leitura da página: o anúncio novo dela era recusado e apagado.
2. A chave do livro é do programa, sem o ano: a edição de 2027 do que saiu em 2026 por falta de dados abre o livro dele.
3. A união que dá voltas (A em B, B em A) não segura fora o livro que tem a prova; e o livro unido mais de uma vez segue a última união.
4. O que separa dois editais: o número (o do título, o da ficha ou o do nome do arquivo; nunca o da lei citada), o município pelo nome inteiro, a
   linguagem e o público. Dois editais ABERTOS (Sergipe 005/2026 e SECULT-ES 05/2026) tinham sumido dentro de outro.
5. O que é o mesmo edital: a página dele e o regulamento em PDF, a fonte nacional que não diz o estado, os atos dele na mesma edição do Diário.
6. O livro que a validação vai tirar nesta mesma passagem não é o que fica numa união."""
from datetime import date, timedelta

import msgspec
import pytest
from conftest import AGORA, ev
from test_edicao_nova_2512 import Linha, _certidao, _fonte
from test_linha_cartorio import livro
from test_manutencao_cartorio_2412 import DIARIO_DE_GOIANIA, _achado, _livro
from test_selo_ao_encerrar_2512 import DEPOIS, SEM_DADOS, _como, _expulsar, _expurgo, _publico, _reunir, _veredito

from eldorado.base.cartorio import auditoria, localizador, resgate
from eldorado.base.cartorio import identidade as D
from eldorado.base.cartorio.cartorio import no_cartorio
from eldorado.base.cartorio.indice import FORA, Indice
from eldorado.base.comandante.organizar import classificar, organizar
from eldorado.base.missao.oportunidades import MissaoOportunidades

HOJE = date.today()
INSTITUCIONAL = "Lei Alfa de Cultura Comunitária", "https://www.gov.br/cultura/pt-br/assuntos/lei-rouanet"       # o portão barra: página do governo
ABERTO = (HOJE + timedelta(days=60)).isoformat()


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _indice(linha) -> Indice:
    return Indice(linha.b, MissaoOportunidades(), linha.diario())


def _vai(idx: Indice, a) -> str:
    """Para onde o índice manda o achado: «novo», «fora» ou o livro."""
    lid, novo, como = idx.resolver(a)
    return "fora" if como.startswith(FORA) else ("novo" if novo else lid)


# ------------------------------------------------------------------------------- 1. a exclusão automática não leu a página
def test_a_pagina_que_so_a_regra_automatica_tirou_nao_e_recusada(linha):
    """Com o texto que o próprio expurgo grava («… (regra da titular, 26/10/2026)»): a palavra «titular» passava por leitura do edital."""
    canedo, sesc = "https://senadorcanedo.go.gov.br/cultura/edital-aldir-blanc", "https://sesc.org.br/compras/1"
    linha.gravar([_livro("CANEDO", "Prefeitura de Senador Canedo lança Edital Aldir Blanc", canedo),
                  _livro("LIDO", "Edital de compras do Sesc para alimentos", sesc), _livro("DELA", "Página geral de editais do portal", sesc + "2")])
    linha.no(auditoria.no_auditar)
    _expurgo(linha)
    [porque] = [r[0] for r in linha.b.execute("SELECT justificativa_exclusao FROM livro WHERE id = 'CANEDO'")]
    assert porque.startswith(resgate.SEM_DADOS) and "titular" in porque
    linha.gravar([_expulsar("LIDO", "descartado na análise externa: compra"), _expulsar("DELA", "Excluído (titular, 01/11/2026): página genérica")])
    idx = _indice(linha)
    assert _vai(idx, _achado(1, canedo, titulo="Prefeitura de Senador Canedo lança Edital Aldir Blanc", orgao="Secretaria de Cultura")) == "novo"
    assert _vai(idx, _achado(2, sesc, titulo="Edital de compras do Sesc para alimentos", orgao="Sesc")) == "fora"
    assert _vai(idx, _achado(3, sesc + "2", titulo="Página geral de editais do portal", orgao="Portal")) == "fora"


# ------------------------------------------------------------------------------- 2. a edição seguinte do que saiu por falta de dados
def _saiu(linha, lid: str = "P", porque: str = SEM_DADOS, titulo: str = "Prêmio Alfa de Projetos Comunitários 2026", fase: str = "analise externa", **ficha):
    """O livro que o expurgo tirou, com a chave que a missão dá ao programa («Fundo Alfa», GO)."""
    chave = MissaoOportunidades().chave(_fonte(titulo=titulo))
    criado, *resto = [e for e in livro(lid, fase, itens=["Objeto"]) if e.dados.get("item") != "Prazo de inscrição"]
    linha.gravar([msgspec.structs.replace(criado, dados=criado.dados | {"titulo": titulo, "orgao": "Fundo Alfa", "chave": chave, "situacao": "aguardando"} | ficha),
                  *resto, _expulsar(lid, porque)])


@pytest.mark.parametrize("fase", ["preparacao", "analise externa", "arquivo"])
def test_a_edicao_seguinte_abre_o_livro_que_saiu_por_falta_de_dados(linha, fase):
    """A chave não tem o ano: sem isto, o Prêmio Alfa 2027 seria recusado na entrada, todo ano. O livro volta com o prazo certificado e a estrela."""
    _saiu(linha, fase=fase)
    linha.chegou(_fonte())
    [r] = linha.no(no_cartorio, [msgspec.to_builtins(_fonte())])
    assert (r["livro"], r["novo"], r["prazo"], r["estrela"]) == ("P", False, "aberta", "prata")
    assert _como(linha, "P")[0] != "excluido" and linha.fase() == "preparacao"
    assert [tuple(x) for x in linha.b.execute("SELECT livro_id, decisao FROM achado")] == [("P", "aceito")]
    [volta] = [g for g, in linha.b.execute("SELECT gerou FROM relatorio_etapa WHERE livro_id = 'P'") if "voltou ao sistema" in g]
    assert volta == "o livro voltou ao sistema: site-do-fundo trouxe a inscrição aberta"
    for _ in range(2):
        linha.no(auditoria.no_auditar)
        _expurgo(linha)
        assert _como(linha, "P")[0] != "excluido" and _como(linha, "P")[2] == "prata"            # R28: sem vai e volta


def test_os_outros_achados_da_mesma_passagem_acham_o_livro_de_volta(linha):
    """Dois canais trazem a edição; o segundo só repete a notícia, sem o prazo: fica no livro, e o relatório da volta é um só."""
    _saiu(linha)
    dois = (_fonte("1"), _fonte("2", ate=None))
    linha.chegou(*dois)
    r = linha.no(no_cartorio, [msgspec.to_builtins(a) for a in dois])
    assert [x["livro"] for x in r] == ["P", "P"]
    assert linha.b.execute("SELECT COUNT(*) FROM relatorio_etapa WHERE gerou LIKE '%voltou ao sistema%'").fetchone()[0] == 1


@pytest.mark.parametrize("caso", ["sem prazo", "vencido", "lido e descartado", "titular", "municipio", "interceptador", "barrado hoje"])
def test_o_que_continua_fora(linha, caso):
    """A notícia sem prazo aberto, o que saiu por decisão ou pelo território, e o prazo lido em outro documento não reabrem nada."""
    achado = _fonte(ate=None) if caso == "sem prazo" else _fonte(ate=HOJE - timedelta(days=3)) if caso == "vencido" else \
        _fonte(motor="interceptador") if caso == "interceptador" else _fonte(titulo=INSTITUCIONAL[0]) if caso == "barrado hoje" else _fonte()
    porque = {"lido e descartado": "descartado na análise externa: compra", "titular": "Excluído (titular, 01/11/2026): página genérica"}.get(caso, SEM_DADOS)
    ficha = dict(zip(("titulo", "link_oficial"), INSTITUCIONAL, strict=True)) if caso == "barrado hoje" else {}
    _saiu(linha, porque=porque, **ficha)
    if caso == "municipio":
        linha.gravar([ev("livro.decupado", livro_id="P", validacao="aprovado", validado_em=AGORA, abrangencia="municipal_fora_go")])
    linha.chegou(achado)
    [r] = linha.no(no_cartorio, [msgspec.to_builtins(achado)])
    assert r == {"achado": achado.id, "livro_excluido": "P", "descartado": "chave de livro excluído"} and _como(linha, "P")[0] == "excluido"
    assert linha.b.execute("SELECT COUNT(*) FROM achado").fetchone()[0] == 0


@pytest.mark.parametrize("decisao, volta", [("descartar", False), ("arquivar", False), ("manter", True)])
def test_o_que_o_claude_disse_do_programa_vale_para_a_edicao_seguinte(linha, decisao, volta):
    _saiu(linha)
    linha.gravar([_veredito("P", decisao)])
    assert resgate.reabre(linha.b, "P", _fonte(), HOJE) is volta


def test_o_reunido_a_um_livro_que_saiu_reabre_o_que_ficou(linha):
    """O achado traz a chave do livro reunido (U); quem ficou com a oportunidade (P) saiu por falta de dados: é ele que volta."""
    _saiu(linha)
    linha.gravar([ev("livro.criado", id="U", missao="oportunidades", chave=MissaoOportunidades().chave(_fonte(titulo="Edital Alfa Comunidades")),
                     titulo="Edital Alfa Comunidades", situacao="em trabalho", criado_em=AGORA, atualizado_em=AGORA), *_reunir("U", "P")])
    a = _fonte(titulo="Edital Alfa Comunidades")
    linha.chegou(a)
    [r] = linha.no(no_cartorio, [msgspec.to_builtins(a)])
    assert (r["livro"], r["prazo"]) == ("P", "aberta") and _como(linha, "P")[0] != "excluido"


def test_o_banco_sem_as_tabelas_nao_reabre_nada():
    import sqlite3
    assert resgate.reabre(None, "P", _fonte(), HOJE) is False
    assert resgate.reabre(sqlite3.connect(":memory:"), "P", _fonte(), HOJE) is False


# ------------------------------------------------------------------------------- 3. as uniões que dão voltas, e a que vale
def test_a_uniao_que_da_voltas_nao_segura_fora_o_livro_com_a_prova(linha):
    """REAL foi reunido a B, e B a REAL: nenhum dos dois é o que ficou. O Claude leu REAL e o deu por real: ele volta, e B vai a ele. Quando o que
    ficou saiu por decisão, a prova do outro não o traz de volta."""
    for lid in ("REAL", "B", "COM DECISAO", "DECIDIDO"):
        _publico(linha, lid)
    linha.gravar([ev("livro.unido", livro_que_fica=f, livro_unido=u, em=AGORA, motivo="t") for f, u in (("B", "REAL"), ("REAL", "B"), ("DECIDIDO", "COM DECISAO"))]
                 + [ev("livro.situacao", id="B", situacao="unido", atualizado_em=DEPOIS), _expulsar("REAL"), _expulsar("COM DECISAO"),
                    _expulsar("DECIDIDO", "descartado na análise externa: não é oportunidade"),
                    _veredito("REAL", "encerrada"), _veredito("COM DECISAO", "encerrada")])
    voltam = resgate.a_voltar(linha.b, HOJE)
    assert set(voltam) == {"REAL"} and voltam["REAL"]["para"] == "arquivo"
    linha.no(auditoria.no_auditar)
    assert _como(linha, "REAL")[0] == "aguardando" and _como(linha, "COM DECISAO")[0] == "excluido"
    assert _vai(_indice(linha), _achado(1, "https://x.org/1", titulo="Edital de Cultura do Ministério B", uf=None)) in ("REAL", "novo")


def test_o_livro_unido_mais_de_uma_vez_segue_a_ultima_uniao(linha):
    """178 livros foram reunidos mais de uma vez; sem a ordem das datas, o achado de 9 deles saía do livro vivo e ia a um livro que não existe mais."""
    velho, novo = "2026-10-26T10:00:00+00:00", "2026-11-19T10:00:00+00:00"
    titulo, link = "Central de Editais para OSCs Nexus Social", "https://nexus.org/central"
    linha.gravar([_livro("VIVO", "Outro título que ficou no lugar", "https://nexus.org/editais"), _livro("SAIU", "Mais um título da central", "https://nexus.org/3"),
                  _livro("U", titulo, link), _expulsar("SAIU", "descartado na análise externa: t"),
                  ev("livro.unido", livro_que_fica="VIVO", livro_unido="U", em=novo, motivo="t"),          # gravada antes no banco, mas é a mais nova
                  ev("livro.unido", livro_que_fica="SAIU", livro_unido="U", em=velho, motivo="t"), ev("livro.situacao", id="U", situacao="unido", atualizado_em=DEPOIS)])
    assert _vai(_indice(linha), _achado(1, link, titulo=titulo)) == "VIVO"


# ------------------------------------------------------------------------------- 4. o que separa dois editais
@pytest.mark.parametrize("titulo, numeros", [
    ("Edital 003/2026 – PNAB (Lei nº 14.399/2022)", {"3"}), ("Fomento à cultura, Lei Federal 14.399/2022 e Decreto nº 11.740/2023", set()),
    ("Chamamento da LC 195/2022: edital nº 7/2026", {"7"}), ("CHAMADA PÚBLICA Nº 09.004/2026 – Aquiraz", {"9004"}), ("Chamamento Público nº 014/2026", {"14"})])
def test_a_lei_que_o_titulo_cita_nao_e_o_numero_do_edital(titulo, numeros):
    """Todo edital da PNAB cita a mesma lei: o 14 e o 399 dela eram «um número em comum» entre dois editais de números diferentes."""
    assert D._numeros(titulo) == numeros
    cita = {"titulo": f"{titulo} apoio a grupos", "uf": "GO"}
    assert D.numeros_do_edital(cita) == numeros


ALT = "https://alteditais.com.br/oportunidades/edital-de-chamamento-publico-de-arranjos-regionais-n-o-{}-2026-{}"
CAPITA = "https://capitaai.com.br/captacao/edital-{}2026-longametragem-arranjos-regionais"


@pytest.mark.parametrize("a, b", [
    ({"titulo": "Arranjos Regionais de Sergipe: ponto de partida", "divulgacao": ALT.format("002", "ponto-de-partida")},
     {"titulo": "Arranjos Regionais de Sergipe: circulação e difusão", "divulgacao": ALT.format("005", "circulacao-e-difusao")}),
    ({"titulo": "Edital SECULT-ES 2026: Produção de Longa-Metragem", "divulgacao": CAPITA.format("02")},
     {"titulo": "EDITAL 05/2026 COMERCIALIZAÇÃO LONGA-METRAGEM SECULT ES", "divulgacao": CAPITA.format("05")}),
    ({"titulo": "Roraima: projetos dos Pontos de Cultura", "edital_numero": "06"}, {"titulo": "Roraima: Pontos de Cultura da PNAB", "edital_numero": "007/2026"})])
def test_o_numero_que_nao_esta_no_titulo_tambem_separa(a, b):
    """O número da ficha e o do nome do arquivo valem quando o título não traz o dele: nas uniões, no índice e na fusão do Comandante."""
    a, b = a | {"fim": ABERTO, "uf": "SE", "oficial": "https://mapacultural.se.gov.br/oportunidade/95/"}, b | {"fim": ABERTO, "uf": "SE"}
    assert D.conflito(a, b) and D.conflito_firme(a, b) and localizador.separa(_partes(a), _partes(b)) == "o número do edital"
    mesmo = a | {"titulo": "Arranjos Regionais: outra notícia do mesmo edital"}
    assert not D.conflito(a, mesmo) and localizador.separa(_partes(a), _partes(mesmo)) is None


def _partes(lv: dict) -> dict:
    return {"id": lv["titulo"], "partes": {"prazo": lv["fim"], "local": "SE", "objeto": "", "valor": ""}, "valores": set(), "nome": set(), "fase": "farol"} | lv


def test_o_titulo_vence_a_ficha_e_o_ano_nao_e_numero():
    arquivo = "https://x.go.gov.br/uploads/Edital-no-007-2026.pdf"
    assert D.numeros_do_edital({"titulo": "Edital 003/2026", "edital_numero": "05", "oficial": arquivo}) == {"3"}
    assert D.numeros_do_edital({"titulo": "Edital 2026 de Cultura", "edital_numero": "05", "oficial": arquivo}) == {"5"}
    assert D.numeros_do_edital({"titulo": "Edital 2026 de Cultura", "oficial": arquivo}) == {"7"} == D.numeros_do_edital({"titulo": "Edital", "divulgacao": arquivo})
    assert D.numeros_do_edital({"titulo": "Edital 2026 de Cultura", "oficial": "https://x.go.gov.br/cultura"}) == frozenset()


MODELO = "Seleção de espaços, ambientes e iniciativas artístico-culturais, chamamento 004/2026"


def _na_edicao(linha, *livros, uf: str = "BR") -> set[frozenset[str]]:
    """Os livros, com o prazo e o Território certificado, e o que as uniões da passagem reuniriam."""
    for lid, titulo, link, territorio, ficha in livros:
        linha.gravar([_livro(lid, titulo, link, uf=uf),
                      ev("livro.decupado", livro_id=lid, validacao="aprovado", validado_em=AGORA, inscricao_fim=ABERTO, situacao_prazo="aberta", **ficha)]
                     + ([_certidao(lid, "Território", territorio, "certificacao", AGORA)] if territorio else []))
    return {frozenset({fica, *(u for u, _ in us)}) for fica, us in D.grupos(linha.b)}


@pytest.mark.parametrize("de_a, de_b, junta", [
    (("Município de Manaus", {}), ("Município de Aparecida de Goiânia", {}), False),                      # a ficha diz «nacional»: vale o Território certificado
    ((None, {"municipio": "Manaus"}), ("Prefeitura de Aparecida de Goiânia", {}), False),                 # o da ficha, quando é uma cidade de verdade
    (("Município de Aparecida de Goiânia", {"municipio": "Aparecida"}), ("Município de Aparecida de Goiânia", {}), True),       # a ficha antiga cortava o nome
    (("Município de Manaus", {}), ("em todo o país", {}), True)])                                         # sem cidade, nada se contradiz
def test_o_chamamento_de_uma_cidade_nao_engole_o_de_outra_com_o_mesmo_modelo(linha, de_a, de_b, junta):
    """O texto de modelo da PNAB, o mesmo nº 004/2026 e o mesmo prazo: o de Aparecida de Goiânia tinha sumido no livro do de Manaus."""
    juntos = _na_edicao(linha, ("A", MODELO, "https://alteditais.com.br/a", *de_a), ("B", MODELO + " da PNAB", "https://alteditais.com.br/b", *de_b))
    assert juntos == ({frozenset("AB")} if junta else set())


def test_o_numero_que_a_ficha_guarda_chega_as_unioes_e_ao_indice(linha):
    """Roraima: o 06 e o 07 de 2026 têm o mesmo prazo e o mesmo nome; só a ficha diz o número de cada um."""
    nome = "Roraima: apoio à rede dos Mestres Griôs Macuxi"
    juntos = _na_edicao(linha, ("SEIS", nome, "https://alteditais.com.br/a", None, {}), ("SETE", nome + ", segunda chamada", "https://alteditais.com.br/b", None, {}))
    assert juntos == {frozenset(("SEIS", "SETE"))}
    for lid, n in (("SEIS", "06"), ("SETE", "007/2026")):
        linha.b.execute("UPDATE livro_dados SET edital_numero = ? WHERE livro_id = ?", (n, lid))
    linha.b.commit()
    assert not D.grupos(linha.b)
    assert {x["id"]: x["edital_numero"] for x in localizador.carregar(linha.b)} == {"SEIS": "06", "SETE": "007/2026"}


def test_a_palavra_do_modelo_do_edital_nao_e_nome_proprio():
    """Toda cidade publica o mesmo texto de modelo da PNAB: duas palavras «raras» dele uniam os editais de duas cidades."""
    assert D.palavras_raras("Espaços e ambientes, ações continuadas e manutenção, infância e adolescência") == set()
    assert D.palavras_raras("Manutenção dos ambientes dos Mestres Griôs Macuxi") >= {"grios", "macuxi"}


@pytest.mark.parametrize("a, b, irmaos", [
    ("Fomento a projetos continuados de Pontões de Cultura", "Fomento a projetos continuados de Pontos de Cultura", True),
    ("Roraima: fomento a projetos culturais", "Roraima: premiação de projetos culturais", True),
    ("Edital de chamamento 01/2026 CEDIPI", "Edital 01/2026 CEDCA: apoio às OSCs", True), ("Fundo da pessoa idosa 2026", "CMDCA 2026", True),
    ("Fundo do Idoso 2026", "Edital do CMDPI 2026", False), ("Edital de Teatro", "Edital de Teatro e Dança", False)])
def test_a_linguagem_e_o_publico_separam_os_editais_irmaos(a, b, irmaos):
    assert localizador.irmaos(a, b) is irmaos is localizador.irmaos(b, a)
    assert D.conflito({"titulo": a}, {"titulo": b}) is irmaos is D.conflito_firme({"titulo": a}, {"titulo": b})


def test_a_noticia_do_patrocinio_que_cita_outra_area_nao_e_outro_edital():
    a, b = "MAPFRE recebe projetos incentivados em saúde e reciclagem", "MAPFRE abre seleção de projetos incentivados em cultura, esporte e inclusão"
    assert not D.conflito({"titulo": a}, {"titulo": b}) and not D.conflito_firme({"titulo": a}, {"titulo": b})
    assert localizador.irmaos(a, b)                                                       # no índice, onde o nome não decide sozinho, a área ainda conta


SERGIPE = "https://assistenciasocial.se.gov.br/uploads/EDITAL-01.2026-{}.pdf"
VOX = "https://www-storage.voxtecnologia.com.br/?m=sigpub.publicacao&f=3392&i=publicado_{}_2026-12-22_v1p1.pdf#ato-{}"


def test_o_mesmo_numero_na_mesma_cidade_pede_o_nome_ou_o_diario(linha):
    """O «Muda Mundo nº 01/26» de um vereador de Goiânia tinha engolido o 001/2026 da SEGENP, e o Conselho do Idoso de Sergipe, o da Criança."""
    capital, goiatuba, ranchos, sergipe = "Município de Goiânia", "Município de Goiatuba", "Município de Três Ranchos", "Estado de Sergipe"
    _na_edicao(linha, ("MUNDO", "Edital Muda Mundo nº 01/2026 - Fabrício Rosa", "https://fabriciorosa.com.br/mudamundo/edital", capital, {}),
               ("SEGENP", "Seleção de estagiários sociais nº 001/2026 – SEGENP", "https://www.goiania.go.gov.br/segenp/edital.html", capital, {}),
               ("CIDADE", "Apoio às festas populares, edital 004/2026", "https://goiatuba.go.gov.br/cultura/edital-004", goiatuba, {}),
               ("DIARIO", "Chamamento de grupos folclóricos nº 004/2026", "https://diariooficial.abc.go.gov.br/edicoes/760382", goiatuba, {}),
               ("NOTICIA", "Prefeitura abre seleção de blocos, edital 006/2026", "https://tresranchos.go.gov.br/noticias/selecao", ranchos, {}),
               ("AGM", "Chamamento de agremiações carnavalescas nº 006/2026", VOX.format("114697", 226), ranchos, {}), uf="GO")
    _na_edicao(linha, ("IDOSO", "Edital de chamamento público nº 01/2026 CEDIPI", SERGIPE.format("CEDIPI"), sergipe, {}),
               ("CRIANCA", "Edital de chamamento público nº 01/2026 CEDCA", SERGIPE.format("CEDCA"), sergipe, {}), uf="SE")
    livros = classificar(linha.b)
    onde = {"MUNDO": "GO-GOIANIA", "SEGENP": "GO-GOIANIA", "CIDADE": "GO-GOIATUBA", "DIARIO": "GO-GOIATUBA", "NOTICIA": "GO-TRESRANCHOS", "AGM": "GO-TRESRANCHOS",
            "IDOSO": "SE", "CRIANCA": "SE"}
    assert {x["id"]: x["local"] for x in livros} == onde and [x["numero"] for x in livros] == ["1", "1", "4", "4", "6", "6", "1", "1"]
    assert {frozenset(par[:2]) for par in organizar(livros)["unir"]} == {frozenset(("CIDADE", "DIARIO")), frozenset(("NOTICIA", "AGM"))}


# ------------------------------------------------------------------------------- 5. o que é o mesmo edital
PAGINA, REGULAMENTO = "https://www.fundobrasil.org.br/edital/edital-fortalecendo-trabalhadores-2027/", "https://www.fundobrasil.org.br/app/uploads/EditalLabora_v3.pdf"
FUNARTE = "https://www.gov.br/funarte/pt-br/editais/2026/funarte-aberta/{}.pdf"


@pytest.mark.parametrize("a, b, outro", [
    ({"oficial": PAGINA, "divulgacao": "https://prosas.com.br/1"}, {"oficial": REGULAMENTO, "divulgacao": PAGINA}, False),
    ({"oficial": PAGINA, "divulgacao": "https://prosas.com.br/1"}, {"oficial": REGULAMENTO, "divulgacao": "https://capta.org.br/2"}, True),
    ({"oficial": FUNARTE.format("sala-carlos-miranda")}, {"oficial": FUNARTE.format("teatro-de-arena")}, True),
    ({"oficial": PAGINA}, {"oficial": PAGINA}, False), ({"oficial": PAGINA}, {"oficial": "https://prosas.com.br/editais/19821"}, False)])
def test_a_pagina_do_edital_e_o_regulamento_dele_sao_um_so(a, b, outro):
    """O Labora 2027 estava em dois livros, um no Farol e o outro parado: dois documentos do mesmo site eram sempre dois editais."""
    assert D.dois_documentos(a, b) is outro is D.dois_documentos(b, a)
    assert D.conflito_firme(a, b) is outro


def test_a_fonte_nacional_nao_abre_outro_livro_do_mesmo_edital(linha):
    """O mesmo título e o mesmo endereço: a fonte nacional grava «BR», e o edital de Goiás virava dois livros. Dois estados de verdade nunca se unem."""
    titulo, link = "Edital Goyazes de Circulação Teatral", "https://goias.gov.br/cultura/edital-goyazes-de-circulacao"
    a = {"titulo": titulo, "t": D.titulo_normal(titulo), "oficial": link, "divulgacao": None, "links": {D._link(link)}}
    assert D.mesma_oportunidade(a | {"uf": "GO"}, a | {"uf": "BR"}) and D.mesma_oportunidade(a | {"uf": "GO"}, a | {"uf": "SP"}) is None
    linha.gravar([_livro("L", titulo, link, uf="GO", orgao="Secult")])
    for uf, vai in (("BR", "L"), ("GO", "L"), (None, "L"), ("SP", "novo")):
        assert _vai(_indice(linha), _achado(1, link, titulo=titulo, orgao="Agregador", uf=uf)) == vai


ATOS = ("EDITAL DE CHAMAMENTO PÚBLICO Nº 001/2026 - FMMA", "AVISO DO CHAMAMENTO PÚBLICO 001/2026 – CENTRO DE ACOLHIMENTO ANIMAL")


@pytest.mark.parametrize("como, vai", [
    ({}, "ALTO"), ({"localidade": "Alto Horizonte - GO"}, "ALTO"), ({"localidade": "Alto Paraíso de Goiás"}, "novo"), ({"localidade": None}, "novo"),
    ({"titulo": ATOS[1].replace("001/", "002/")}, "novo"), ({"edicao": "114697"}, "novo"), ({"orgao": "Fundo Municipal de Saúde"}, "novo")])
def test_os_atos_do_mesmo_edital_na_mesma_edicao_do_diario_sao_um_livro(linha, como, vai):
    """O edital e o aviso do 001/2026 de Alto Horizonte saíram na mesma edição, com títulos diferentes, e abriam dois livros. A edição e o número
    só bastam com o lugar, ou o órgão, dito nos dois e sem se contradizer."""
    como = {"titulo": ATOS[1], "edicao": "114696", "localidade": "Alto Horizonte", "orgao": None} | como
    dono = _achado(1, VOX.format("114696", 388), titulo=ATOS[0], orgao="Fundo Municipal do Meio Ambiente", localidade="Alto Horizonte", livro_id="ALTO")
    linha.gravar([_livro("ALTO", ATOS[0], VOX.format("114696", 388), orgao="Fundo Municipal do Meio Ambiente")])
    linha.chegou(dono)
    linha.gravar([ev("livro.vinculado", achado_id=dono.id, livro_id="ALTO")])
    outro = _achado(2, VOX.format(como["edicao"], 391), titulo=como["titulo"], orgao=como["orgao"], localidade=como["localidade"])
    assert _vai(_indice(linha), outro) == vai


def test_os_atos_que_chegam_na_mesma_passagem_tambem_sao_um_livro(linha):
    idx = _indice(linha)
    um, dois = (_achado(n, VOX.format("114696", 388 + n), titulo=t, orgao=None, localidade=lugar) for n, t, lugar in
                ((1, ATOS[0], "Alto Horizonte"), (2, ATOS[1], "Alto Horizonte - Go")))
    lid, novo, _ = idx.resolver(um)
    assert novo and idx.resolver(dois)[:2] == (lid, False)


def test_com_dois_editais_do_mesmo_numero_na_edicao_o_ato_sem_orgao_nao_escolhe(linha):
    """O 001/2026 do Fundo do Meio Ambiente e o da Câmara, na mesma cidade e na mesma edição: na dúvida, não une (R69)."""
    idx = _indice(linha)
    fundo, camara, sem_orgao = (idx.resolver(_achado(n, VOX.format("114696", 388 + n), titulo=t, orgao=orgao, localidade="Alto Horizonte"))
                                for n, t, orgao in ((1, ATOS[0], "Fundo Municipal do Meio Ambiente"), (2, "CHAMAMENTO Nº 001/2026 - PATROCÍNIO DO ANIVERSÁRIO", "Câmara"),
                                                    (3, ATOS[1], None)))
    assert fundo[1] and camara[1] and sem_orgao[1] and len({fundo[0], camara[0], sem_orgao[0]}) == 3


def test_a_mesma_edicao_e_o_mesmo_numero_de_duas_secretarias_sao_dois_editais(linha):
    """A UPA e a Central de Libras de Goiânia: a mesma edição, as duas com o nº 002/2026."""
    idx, prefeitura = _indice(linha), "Prefeitura de Goiânia › "
    um = _achado(1, DIARIO_DE_GOIANIA + "#ato-58", titulo="CHAMAMENTO PÚBLICO Nº 002/2026 — UPA GUANABARA", orgao=prefeitura + "Secretaria Municipal de Saúde")
    dois = _achado(2, DIARIO_DE_GOIANIA + "#ato-65", titulo="Chamamento Público nº 002/2026 – Central de Libras", orgao=prefeitura + "Secretaria Municipal da Mulher")
    a, b = idx.resolver(um), idx.resolver(dois)
    assert a[1] and b[1] and a[0] != b[0]


# ------------------------------------------------------------------------------- 6. o livro que vai sair não é o que fica
def test_o_livro_que_a_validacao_vai_tirar_nao_leva_o_outro_com_ele(linha):
    """O do Movimento Bem Maior, com selo, foi reunido ao da notícia que o portão tirou na mesma passagem: a oportunidade saía com ela."""
    barrado = dict(zip(("titulo", "link_oficial"), INSTITUCIONAL, strict=True))
    _publico(linha, "BOM", link="https://bemmaior.org/edital")
    _publico(linha, "OUTRO", link="https://bemmaior.org/outro")
    _publico(linha, "NOTICIA", titulo=barrado["titulo"], link=barrado["link_oficial"])
    _publico(linha, "LIDA", titulo=barrado["titulo"], link=barrado["link_oficial"])
    _publico(linha, "NEGADO", link="https://bemmaior.org/negado")
    _publico(linha, "NO FAROL", "farol", link="https://bemmaior.org/farol")
    linha.gravar([_veredito("LIDA", "encerrada"), _veredito("NEGADO", "descartar"), _veredito("NO FAROL", "descartar")])
    assert {x: resgate.vai_sair(linha.b, x, HOJE) for x in ("BOM", "NOTICIA", "LIDA", "NEGADO", "NO FAROL", "captacao-001", "NAO EXISTE")} == {
        "BOM": False, "NOTICIA": True, "LIDA": False, "NEGADO": True, "NO FAROL": False, "captacao-001": False, "NAO EXISTE": False}
    for fica, unido in (("NOTICIA", "BOM"), ("OUTRO", "NEGADO"), ("OUTRO", "NO FAROL")):             # a primeira é a única que troca de lugar
        linha.no(lambda _itens, _p, contexto, fica=fica, unido=unido: D.unir(linha.b, contexto.diario, fica, unido, "t"))
    assert [tuple(x) for x in linha.b.execute("SELECT livro_que_fica, livro_unido FROM uniao ORDER BY rowid")] == [("BOM", "NOTICIA"), ("OUTRO", "NEGADO"),
                                                                                                                 ("OUTRO", "NO FAROL")]
