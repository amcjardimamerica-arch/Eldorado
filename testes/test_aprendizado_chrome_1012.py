"""10/12/2026: o aprendizado da verificação externa da fila inteira no Claude no Chrome (990 vereditos, 979 livros).

Os casos são reais: o ruído medido no Chrome é barrado e as oportunidades que o Chrome validou continuam passando.
"""
import tomllib
from pathlib import Path

from eldorado.base.missao.regras_portao import nao_e_oportunidade
from eldorado.motores.pilotos import espiao as E

RAIZ = Path(__file__).resolve().parents[1]


def barra(titulo: str, url: str = "https://exemplo.org.br/edital") -> bool:
    return nao_e_oportunidade({"titulo": titulo, "url": url}) is not None


def test_ruido_medido_no_chrome_e_barrado_no_portao():
    assert barra("[Encerrado] Edital de Fomento à Cultura 2026")
    assert barra("Programa de Estágio 2027 — inscrições abertas")
    assert barra("O que é um edital de chamamento público e como funciona")
    assert barra("Conheça os vencedores do Prêmio Mulheres que Transformam")
    assert barra("Aviso ao mercado: emissão de debêntures")
    assert barra("Empresa recebe incentivo da Lei Rouanet")
    assert barra("Lista de ONGs de Goiânia")


def test_oportunidade_validada_no_chrome_continua_passando():
    assert not barra("Prêmio Isabel Salgado 2026 — inscrições abertas até 5 de janeiro")
    assert not barra("Conexão Sanofi 2027: inscrições abertas para projetos sociais")
    assert not barra("Prêmio SIM: vencedores receberão R$ 50 mil")
    assert not barra("Entrega de propostas: chamamento público para OSC")
    assert not barra("L'Oréal Paris vai premiar com R$ 120 mil iniciativas que transformam a vida de mulheres",
                      "https://revistamarieclaire.globo.com/carreira/noticia/2026/11/loreal-paris-vai-premiar.ghtml")


def test_espiao_barra_noticia_sem_sinal_e_mantem_a_que_anuncia_edital():
    assert E.RUIDO_DOMINIO.search("uol.com.br") and not E.SINAL_NO_ENDERECO.search("/economia/2026/11/mercado-fecha-em-alta.html")
    assert E.RUIDO_CAMINHO.search("/blog/como-captar-recursos")
    assert E.RUIDO_CAMINHO.search("/trabalhe-conosco")
    # a notícia que anuncia o edital (Isabel Salgado veio de um jornal) é pista
    assert E.SINAL_NO_ENDERECO.search("/esportes/2026/11/7541486-premio-isabel-salgado-tem-inscricoes-abertas.html")


def test_os_agregadores_mais_ruidosos_leem_o_status_da_ficha():
    for motor in ("site-alteditais", "site-capitaai", "site-farol-cultural"):
        cfg = tomllib.loads((RAIZ / "eldorado/motores/canal/config" / f"{motor}.toml").read_text(encoding="utf-8"))
        assert cfg["lexico"]["vetos_pagina"], motor
    modelo = (RAIZ / "eldorado/base/motor_modelo/modelo.toml").read_text(encoding="utf-8")
    assert "vetos_pagina" in modelo
