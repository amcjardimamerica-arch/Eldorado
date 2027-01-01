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


def test_na_virada_do_ano_o_edital_do_ano_que_acabou_ainda_entra():
    """Em 01/01/2027 o Espião passou a recusar toda página com 2026 no endereço, e os editais de dezembro fecham em janeiro e fevereiro."""
    u = "https://fundacaoalfa.org/edital-2026.pdf"
    assert P.motivo("Edital Alfa", u, [], date(2027, 1, 1)) is None
    assert P.motivo("Edital Alfa", u, [], date(2027, 6, 1)) == "página de um ano anterior, sem data futura"
    assert P.motivo("Edital Alfa", u.replace("2026", "2025"), [], date(2027, 1, 1)) == "página de um ano anterior, sem data futura"
