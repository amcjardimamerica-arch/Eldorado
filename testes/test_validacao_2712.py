"""27/12/2026 (validação diária): o catálogo engolido por um livro comum, o valor abreviado sem a escala, o endereço no lugar do
título, o código da página no título, o ruído da madrugada e a fonte do INAD fora do ar."""
import tomllib
from pathlib import Path
from types import SimpleNamespace

from eldorado.base.cartorio import identidade as I
from eldorado.base.missao.regras_portao import nao_e_oportunidade as motivo
from eldorado.base.missao.valor import VALOR, multiplicador, valor_inteiro
from eldorado.base.nucleo.contratos import Achado
from eldorado.base.nucleo.eventos import criar, ler

RAIZ = Path(__file__).resolve().parents[1]
EM = "2026-12-26T12:00:00+00:00"


def _livro(id_, titulo, link, estrela="sem"):
    return criar("livro.criado", "t", {"id": id_, "missao": "oportunidades", "chave": id_, "titulo": titulo, "link_divulgacao": link,
                                       "link_oficial": link, "estrela": estrela, "selo_livro": "sem", "informacoes_validadas": 0,
                                       "situacao": "em trabalho", "criado_em": EM, "atualizado_em": EM})


def test_o_livro_comum_nunca_engole_o_do_catalogo(bancos, gravador, diario, tmp_path):
    link = "https://www.globalfundforwomen.org/pt-br/campaigns/"
    assert gravador.aplicar([_livro("L-1", "Global Fund for Women", link, "prata"), _livro("captacao-254", "Global Fund for Women", link),
                             _livro("L-2", "Chamada CNPq 33/2026 Bolsas de Produtividade", "https://cnpq.br/chamada-33", "prata"),
                             _livro("L-3", "Chamada CNPq 33/2026: Bolsas de Produtividade", "https://cnpq.br/chamada-33")]).ok
    r = I.no_unir_repetidos([], {"dados": str(tmp_path)}, SimpleNamespace(diario=diario))
    # os dois da chamada se reúnem, e o repetido entra no do catálogo, que fica (31/12: juntado à correção de 25/12, R22; antes, ficavam os dois)
    assert r[0]["unidos"] == 2
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    b = bancos["biblioteca"]
    assert b.execute("SELECT situacao FROM livro WHERE id = 'captacao-254'").fetchone()[0] == "em trabalho"
    assert not b.execute("SELECT 1 FROM uniao WHERE livro_unido LIKE 'captacao-%'").fetchone()
    assert not I.engole_catalogo("captacao-041", "L-1") and not I.engole_catalogo("captacao-040", "captacao-042")
    for arq in ("organizar.py", "biblioteca.py"):                     # as outras duas uniões do Comandante também respeitam
        assert "engole_catalogo(" in (RAIZ / "eldorado/base/comandante" / arq).read_text(encoding="utf-8")


def test_o_valor_abreviado_guarda_a_escala():
    from eldorado.base.cartorio.certificacao import Certificacao  # noqa: F401 — o módulo carrega com o padrão novo
    from eldorado.motores.leitura.enriquecer import valores as do_canivete
    from eldorado.motores.leitura.normalizar import valores
    for texto, escrito, numero in (("Com R$ 14,9 mi, BNDES apoia sete projetos", "R$ 14,9 mi", 14_900_000), ("somando R$ 1,4 bi em", "R$ 1,4 bi", 1_400_000_000),
                                   ("social direto. R$ 29,5M Destinados", "R$ 29,5M", 29_500_000), ("até R$ 1,6 mil.", "R$ 1,6 mil", 1_600),
                                   ("R$ 3,2 milhões", "R$ 3,2 milhões", 3_200_000), ("R$ 2 bilhões", "R$ 2 bilhões", 2_000_000_000)):
        assert VALOR.search(texto).group(0) == escrito
        assert multiplicador(escrito) in (1_000, 1_000_000, 1_000_000_000)
        assert [round(v) for v in valores(texto)] == [numero]
        assert [round(v["valor"]) for v in do_canivete(texto)] == [numero]
        assert valor_inteiro(escrito.split(" m")[0].split(" b")[0].rstrip("M"), texto) == escrito   # o que já foi gravado cortado se completa
    # o que não é escala não vira escala: metro, minuto, palavra que começa igual, valor cheio
    for texto, escrito, numero in (("taxa de R$ 20 por m2", "R$ 20", 20), ("R$ 5.000 mirins", "R$ 5.000", 5_000), ("R$ 10 bilhetes", "R$ 10", 10),
                                   ("R$ 415.744,43 (quatrocentos e quinze mil)", "R$ 415.744,43", 415_744)):
        assert VALOR.search(texto).group(0) == escrito and multiplicador(escrito) == 1
        assert int(valores(texto)[0]) == numero


def test_o_titulo_da_pagina_toma_o_lugar_do_endereco():
    from eldorado.motores.canal.motor import CODIGO_DO_ENDERECO, _titulo_da_pagina
    # sem o título da página, sai ao menos o identificador; o endereço sem ele fica igual
    assert CODIGO_DO_ENDERECO.sub("", "edital 05 2026  0d90a84e 8e70 4a1b 9c2d 1234567890ab") == "edital 05 2026"
    assert CODIGO_DO_ENDERECO.sub("", "chamada publica 2026 covid19") == "chamada publica 2026 covid19"
    og = lambda t: {"metadados": [{"@type": "article"}, {"og:title": t}]}  # noqa: E731
    fim = "capes edital no 29 2026 programa catedra chico mendes universidade de birmingham  af84503b c3b3 436c 9d46"
    assert _titulo_da_pagina(fim, og("Programa Cátedra Chico Mendes 2026 &#8211; Capes")) == "Programa Cátedra Chico Mendes 2026 – Capes"
    assert _titulo_da_pagina(fim, og("AltEditais: a sua plataforma")) is None      # o nome do site não fala do edital
    assert _titulo_da_pagina(fim, og("Editais")) is None and _titulo_da_pagina(fim, None) is None and _titulo_da_pagina(fim, {}) is None


def test_o_codigo_da_pagina_nao_fica_no_titulo():
    a = lambda t: Achado(id="x", motor="espiao", encontrado_em="2026-12-27", link_divulgacao="https://a.org", dados={}, titulo=t).titulo  # noqa: E731
    assert a("Contrato para Produ&#231;&#227;o de publica&#231;&#227;o") == "Contrato para Produção de publicação"
    assert a("Funda&amp;ccedil;&amp;atilde;o Bunge") == "Fundação Bunge"
    assert a("P&D e Inovação") == "P&D e Inovação" and a(None) is None


def test_o_ruido_da_madrugada_de_27_12_e_barrado_e_o_edital_segue():
    for t in ("Global Fund for Women Jobs 2026: Remote Career Opportunities | People & Culture Officer",
              "Global Fund for Women Announces Multiple Remote Job Opportunities in People, Technology, and Development for 2026",
              "EDP Maratona de Lisboa 2027: inscrições abertas", "321 SOCIEDADE DE CRÉDITO DIRETO S.A.: balanço individual | RendaFixa.finance",
              "Tributação do Terceiro Setor: guia prático para doações de pessoas jurídicas – Thomazin Assessoria Contábil"):
        assert "não é edital" in str(motivo({"titulo": t, "url": ""})), t
    for t in ("Edital de apoio à Maratona Cultural de Goiânia 2027", "Call for proposals 2027: jobs and livelihoods for women",
              "Chamada de projetos de geração de emprego e renda 2027", "Edital 01/2027: incentivo tributário a projetos sociais"):
        assert motivo({"titulo": t, "url": ""}) is None, t


def test_a_fonte_do_inad_tem_a_pagina_que_responde():
    fontes = tomllib.loads((RAIZ / "eldorado/motores/canal/config/fundacoes-nacionais.toml").read_text(encoding="utf-8"))["fonte"]
    urls = {f["url"]: f["tipo"] for f in fontes}
    assert urls.get("https://institutoinad.org.br/mapeamento-de-oportunidades/") == "pagina"
    assert "https://institutoinad.org.br/sitemap.xml" not in urls
