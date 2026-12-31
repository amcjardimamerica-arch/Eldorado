"""26/12/2026 (validação diária): a notícia de concurso para emprego que o Espião trazia à fila do Chrome, e as duas fontes internacionais
com o endereço que saiu do ar."""
import tomllib
from pathlib import Path

import pytest

from eldorado.base.missao.regras_portao import nao_e_oportunidade as motivo
from eldorado.motores.acesso.escada import Bloqueado, Resposta, avaliar

RAIZ = Path(__file__).resolve().parents[1]


def test_a_noticia_de_concurso_para_emprego_nao_vira_livro():
    for titulo in ("Concurso Receita Federal 2026 tem salários de até R$ 22,9 mil",
                   "Receita Federal publica edital de concurso com salário de quase R$ 23 mil",
                   "Concurso Banco do Brasil 2026 e 2027: Edital de Escriturário, Salários e Vagas de TI",
                   "CEBRASPE IRBr Edital: 2026",
                   "Edital Agora: concursos abertos no Brasil, conferidos no edital"):
        assert "concurso para emprego" in str(motivo({"titulo": titulo, "url": ""})), titulo


def test_o_concurso_que_serve_a_associacao_continua_entrando():
    for titulo in ("4º Prêmio Brasil Tá pra Game: concurso de jogos digitais que promovem o turismo e a cultura",
                   "Concurso de projetos para organizações da sociedade civil — Edital 03/2026",
                   "Concurso Cultural de Quadrilhas Juninas 2027 — edital",
                   "Edital de concursos abertos a entidades culturais de Goiás",
                   "Goiânia vai selecionar dez organizações para oferecer 70 vagas de acolhimento a idosos",
                   "Edital de apoio a projetos de geração de trabalho, renda e salário digno"):
        assert motivo({"titulo": titulo, "url": ""}) is None, titulo


def test_a_proposicao_do_legislativo_nao_vira_livro_pelo_espiao():
    for titulo in ("PL 6900/2026: Política Nacional de Proteção | Câmara", "PEC 6/2026 — Altera o art. 156-A da Constituição Federal"):
        assert "ato legislativo" in str(motivo({"titulo": titulo, "url": ""})), titulo
    # a sigla no meio do título, ou o edital que cita a lei, segue entrando
    assert motivo({"titulo": "Edital 05/2026 — fomento a OSC nos termos do PL 10/2020", "url": ""}) is None


def test_as_fontes_internacionais_que_sairam_do_ar_tem_o_endereco_de_hoje():
    fontes = {f["nome"]: f["url"] for f in tomllib.loads(
        (RAIZ / "eldorado/motores/canal/config/novo-internacional.toml").read_text(encoding="utf-8"))["fonte"]}
    assert fontes["Karibu Foundation — chamadas"] == "https://www.karibu.no/our-partners/apply-for-a-grant/"
    assert fontes["WomenStrong International — chamadas"] == "https://www.womenstrong.org/work/grantmaking/"


def test_a_pagina_de_espera_do_site_nao_passa_por_leitura_nem_vira_livro():
    corpo = "<p>Please wait while your request is being verified, this can take a few seconds.</p>" * 3
    for titulo in ("One moment, please...", "Checking your browser...", "Just a moment"):
        with pytest.raises(Bloqueado):
            avaliar(Resposta("https://exemplo.org/edital.pdf", 200, f"<html><head><title>{titulo}</title></head><body>{corpo}</body></html>".encode(), "text/html"))
        assert "página de espera" in str(motivo({"titulo": titulo, "url": ""}))
    # a página comum que só cita a frase continua servindo
    avaliar(Resposta("https://exemplo.org/edital", 200, ("<html><head><title>Edital 01/2027</title></head><body>One moment, please... "
                                                         + "Edital de apoio a projetos sociais. " * 20 + "</body></html>").encode(), "text/html"))
