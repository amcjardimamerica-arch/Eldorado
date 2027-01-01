"""O filtro do Espião conferido contra as 1.506 páginas que o Claude no Chrome já julgou (22/12/2026, auditoria): barrar a
notícia velha e o resultado já divulgado sem perder nenhum edital válido. É o gabarito permanente: regra nova passa por aqui."""
import json
from datetime import date
from pathlib import Path

from eldorado.motores.pilotos import pagina_passada as P

CASOS = json.loads(Path("testes/dados/espiao_vereditos.json").read_text(encoding="utf-8"))["casos"]
VALIDO = {"valido", "aberta", "itens_do_edital"}
SABIDOS = {"Incentivos fiscais para doações - Abong"}                     # o artigo jurídico de 2010, válido por engano


def _motivo(c):
    return P.motivo(c["titulo"], c["url"], c["datas"], date.fromisoformat(c["dia"]), "fluxo contínuo" if c["continuo"] else "")


def test_nenhum_edital_valido_e_barrado():
    validos = [c for c in CASOS if c["chrome"] in VALIDO]
    assert len(validos) >= 55
    assert {c["titulo"] for c in validos if _motivo(c)} <= SABIDOS


def test_barra_ao_menos_um_sexto_do_que_nao_servia():
    ruins = [c for c in CASOS if c["chrome"] not in VALIDO]
    assert sum(bool(_motivo(c)) for c in ruins) / len(ruins) >= 0.17


def test_os_casos_de_cada_regra():
    hoje = date(2026, 12, 22)
    m = lambda t, u="https://x.org/a", d=(), txt="": P.motivo(t, u, list(d), hoje, txt)  # noqa: E731
    assert m("Prêmio Culturas 2007", d=["2007-10-17"]) and m("Edital de projetos", "https://x.org/2023/edital")
    assert m("Resultado final do edital 2/2026", d=["2027-03-01"])                               # resultado, mesmo com data futura
    assert m("Edital 2025", d=["2025-01-10", "2027-01-10"]) is None                              # há data futura
    assert m("Apoio a projetos", d=["2020-01-01"], txt="Recebemos projetos em fluxo contínuo.") is None
    assert m("Programa de Doação de software", d=["2020-01-01"]) is None
    assert m("Página sem data nenhuma") is None
    assert m("Notícia da fundação", d=["2020-01-01"], txt="em busca da melhoria contínua")       # a palavra solta não livra


def test_o_espiao_usa_o_filtro_nos_tres_caminhos():
    s = Path("eldorado/motores/pilotos/espiao.py").read_text(encoding="utf-8")
    assert s.count("pagina_passada.conferir(") == 3                                             # a missão, a listagem aberta e a varredura


# ---------- 24/12/2026 (manutenção): a página de outra coisa ----------

GABARITO = json.loads(Path("testes/dados/espiao_vereditos.json").read_text(encoding="utf-8"))


def _outra(c):
    return P.outra_coisa(c["titulo"], c["url"], c["datas"], date.fromisoformat(c["dia"]), c["prazo"], c["valor"], "fluxo contínuo" if c["continuo"] else "")


def test_a_pagina_de_outra_coisa_nao_leva_nenhum_edital_valido():
    lidos = [c for c in CASOS if c["prazo"] is not None]
    assert len(lidos) >= 1460
    assert not [c["titulo"] for c in lidos if c["chrome"] in VALIDO and _outra(c)]
    passavam = [c for c in lidos if c["chrome"] == "descartar" and not _motivo(c)]                 # o descarte que o filtro de 22/12 não via
    assert sum(bool(_outra(c)) for c in passavam) / len(passavam) >= 0.11


def test_nenhum_livro_bom_dos_outros_motores_sairia_pelo_titulo():
    """O pior caso: a página não mostra o prazo e fala de valores e datas. Só pelo título, nenhum livro bom sairia; pelo endereço de matéria,
    só os do governo (que o Espião nem lê) e a notícia que traz o prazo escrito."""
    bons = GABARITO["bons"]
    assert len(bons) >= 600
    saem = [(t, u, m) for t, u in bons if (m := P.outra_coisa(t, u, ["2027-01-31"], date(2026, 12, 24), False, True))]
    assert {m for _t, _u, m in saem} <= {"valores e datas de outra coisa, sem chamada nem prazo"}
    assert len([u for _t, u, _m in saem if ".gov.br/" not in u and ".leg.br/" not in u]) <= 3


def test_os_casos_da_pagina_de_outra_coisa():
    hoje = date(2026, 12, 24)
    o = lambda t, u="https://x.org/a", d=("2027-02-01",), prazo=False, valor=True, txt="": P.outra_coisa(t, u, list(d), hoje, prazo, valor, txt)  # noqa: E731
    # o concurso público e a vaga, mesmo com o prazo de inscrição; a seleção de projetos e de entidades, nunca
    assert o("Concurso BNB 2026: edital com 500 vagas", prazo=True) and o("Câmara publica edital para concurso com 62 vagas", prazo=True)
    assert o("Concurso público de projetos para OSC") is None and o("Goiânia vai selecionar dez organizações para oferecer 70 vagas de acolhimento") is None
    assert o("Maio de 2026", prazo=True) and o("Outubro 2026 - Instituto X") and o("Maio de 2026 traz edital") is None
    # o título diz que é de outra coisa: só fica de fora sem a chamada e sem o prazo
    for t in ("Quem Somos | Instituto Y", "Fundação Z entrega 200 cestas", "Fórum das cidades", "Entenda o Marco Regulatório"):
        assert o(t, d=()) and o(t, prazo=True) is None and o(t, txt="Recebemos propostas em fluxo contínuo.") is None
        assert o(t, "https://x.org/edital-de-apoio") is None                                    # o endereço nomeia a chamada
    assert o("Quem somos nós: o edital de apoio a entidades") is None and o("Sobre a chamada de projetos") is None
    assert o("Equipe - atendimento a qualquer tempo") is None                                    # o fluxo contínuo escrito no próprio título
    # a matéria e o arquivo que falam de valores e datas; o programa de uma empresa (endereço curto) e a página que diz como pedir passam
    assert o("Festa arrecadou alimentos", "https://jornal.com.br/2026/08/festa") and o("Balanço do ano", "https://x.org/files/balanco.pdf")
    assert o("Uma cidade melhor", "https://jornal.com.br/uma-cidade-melhor-para-todos-os-moradores")
    assert o("Troco Solidário - Loja", "https://loja.com.br/troco-solidario") is None and o("Loja Solidária", "https://loja.com.br/solidaria/") is None
    assert o("Uma cidade melhor", "https://jornal.com.br/2026/08/festa", txt="Saiba quem pode participar") is None
    assert o("Uma cidade melhor", "https://jornal.com.br/2026/08/festa", d=()) is None                       # sem data nenhuma, na dúvida passa
    assert o("Uma cidade melhor", "https://jornal.com.br/2026/08/festa", d=("2026-08-01",), valor=False) is None
    assert o("Uma cidade melhor", "https://jornal.com.br/2026/08/festa", d=("2026-08-01",))                     # fala de valores
    assert o("Uma cidade melhor", "https://jornal.com.br/2026/08/festa", d=("2027-02-01",), valor=False)         # ou de uma data que ainda vem


def test_a_pagina_lida_passa_pelas_duas_conferencias():
    hoje = date(2026, 12, 24)
    materia = "https://jornal.com.br/2026/12/uma-cidade-melhor"
    assert P.conferir("Quem Somos | Instituto Y", "https://y.org.br/quem-somos", "Desde 1990 o Instituto Y apoia entidades.", hoje)
    assert P.conferir("Uma cidade melhor", materia, "A prefeitura gastou R$ 2 milhões na praça, aberta em 10/12/2026.", hoje)
    assert P.conferir("Uma cidade melhor", materia, "Serão R$ 2 milhões para entidades. Inscrições até 31/01/2027.", hoje) is None      # traz o prazo
    assert P.conferir("Quem Somos | Instituto Y", "https://y.org.br/quem-somos", "As inscrições vão de 10/01/2027 a 31/01/2027.", hoje) is None
    # o prazo que já passou também é de uma chamada (a edição encerrada vai ao arquivo, com a próxima prevista); o resultado sai pela primeira conferência
    assert P.conferir("Uma cidade melhor", materia, "Foram R$ 2 milhões para entidades. Inscrições até 10/12/2026.", hoje) is None
    assert "já aconteceu" in P.conferir("Resultado final do edital 2/2026", "https://y.org.br/edital-2", "Inscrições até 31/01/2027.", hoje)


def test_na_virada_do_ano_o_edital_do_ano_que_acabou_ainda_entra():
    """Em 01/01/2027 o Espião passou a recusar toda página com 2026 no endereço, e os editais de dezembro fecham em janeiro e fevereiro."""
    u = "https://fundacaoalfa.org/edital-2026.pdf"
    assert P.motivo("Edital Alfa", u, [], date(2027, 1, 1)) is None
    assert P.motivo("Edital Alfa", u, [], date(2027, 6, 1)) == "página de um ano anterior, sem data futura"
    assert P.motivo("Edital Alfa", u.replace("2026", "2025"), [], date(2027, 1, 1)) == "página de um ano anterior, sem data futura"
