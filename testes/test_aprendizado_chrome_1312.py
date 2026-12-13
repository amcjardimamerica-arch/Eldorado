"""13/12/2026: o aprendizado da verificação externa no Claude no Chrome (19 livros e 141 documentos do expurgo).

Os casos são reais: o ruído medido no Chrome é barrado e o que o Chrome validou continua passando.
"""
import re
import tomllib
import unicodedata
from pathlib import Path

from eldorado.motores.pilotos import espiao as E

RAIZ = Path(__file__).resolve().parents[1]


def _sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _veta(motor, texto):
    cfg = tomllib.loads((RAIZ / "eldorado/motores/canal/config" / f"{motor}.toml").read_text(encoding="utf-8"))
    return any(re.search(_sa(x[3:]), _sa(texto), re.I) for x in cfg["lexico"]["vetos"] if x.startswith("re:"))


def test_espiao_barra_dicionario_revista_e_agregador_estrangeiro():
    for h in ("significados.com.br", "forbes.com.br", "bbc.com", "brasildefato.com.br", "developmentaid.org", "subventia.ai"):
        assert E.RUIDO_DOMINIO.search(h), h
    assert E.RUIDO_CAMINHO.search("/conteudos/como-fazer-um-projeto")
    assert E.RUIDO_CAMINHO.search("/juridico/estatuto-social")


def test_espiao_mantem_o_que_o_chrome_validou():
    # a página de edital do próprio financiador (válidos de 13/12) e a notícia que anuncia o edital
    assert not E.RUIDO_DOMINIO.search("fundobrasil.org.br")
    assert not E.RUIDO_CAMINHO.search("/edital/edital-fortalecendo-trabalhadores-informais-na-luta-por-direitos-2027/")
    assert not E.RUIDO_CAMINHO.search("/newsroom/stories/serving-communities/lowes-opens-2026-community-impact-grant-nominations")
    assert E.SINAL_NO_ENDERECO.search("/esportes/2026/11/premio-isabel-salgado-inscricoes-abertas.html")


def test_capitaai_barra_pmi_compra_e_pos_doutorado_mas_nao_o_credenciamento():
    assert _veta("site-capitaai", "Procedimento de Manifestação de Interesse — PMI 01/2026")
    assert _veta("site-capitaai", "Chamada para aquisição de gêneros alimentícios")
    assert _veta("site-capitaai", "Bolsa de pós-doutorado 2027")
    assert not _veta("site-capitaai", "Credenciamento de associações e cooperativas de catadores")
    assert not _veta("site-capitaai", "Edital de credenciamento de organizações da sociedade civil")
