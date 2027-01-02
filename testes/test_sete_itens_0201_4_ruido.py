"""Revisão do item 4 (02/01/2027): a lista comum de palavras não traz a notícia de quem apoia, a compra nem o extrato de licitação."""
from __future__ import annotations

import pytest

from eldorado.motores.canal.motor import _sem_acento
from eldorado.motores.descoberta.palavras_de_entrada import chama_edital, sem_falsos_barrados
from testes.test_sete_itens_0201_4 import _busca, motores  # noqa: F401 — os motores carregados uma vez

NOTICIA = ("Empresa financia projetos sociais há 10 anos", "Vereador apoia entidades em Goiânia", "Governo apoia organizações com R$ 2 milhões",
           "Banco financia projetos sociais desde 2026", "Deputada apoia associações atingidas pela chuva", "Cantora apoia ONGs de proteção animal",
           "Fábrica apoia projetos comunitários na região norte", "Senador apoiará entidades filantrópicas")
APOIO_ABERTO = ("Instituto apoia organizações sociais com até R$ 50 mil", "Empresa apoia projetos sociais em 2027",
                "Inscrições abertas: fundo financia projetos sociais", "Programa Semear 2027 apoia organizações da sociedade civil",
                "Fundação financia projetos comunitários; prazo vai a 30 de março", "Fundo abre chamada e financia ONGs",
                "Instituto seleciona projetos sociais", "Fundação recebe projetos e apoia ONGs", "Banco apoia até 20 projetos sociais: envie sua proposta")
COMPRA = ("Credenciamento de médicos por Chamamento Público nº 3/2026", "Locação de imóvel - Chamamento Público nº 2/2026",
          "Aquisição de gêneros alimentícios – Chamamento Público nº 1/2027", "Compra de alimentos da agricultura familiar: Chamamento Público nº 4/2027",
          "Contratação de empresa de engenharia – Chamamento Público nº 9/2027", "Permissão de uso de quiosques, Chamamento Público nº 6/2027",
          "Credenciamento de clínicas e laboratórios (Chamamento Público nº 8/2027)")
CHAMAMENTO_BOM = ("Hospital Municipal – Chamamento Público nº 5/2027", "Setor de Compras: Chamamento Público nº 5/2027",
                  "Secretaria da Agricultura Familiar – Chamamento Público nº 1/2027", "Edital de Credenciamento – Chamamento Público nº 3/2027",
                  "Credenciamento de entidades por Chamamento Público nº 3/2027", "Secretaria de Saúde | Chamamento Público nº 7/2027",
                  "Locação de espaço por entidades sem fins lucrativos – Chamamento Público nº 2/2027")
EXTRATO_RUIM = ("Extrato de Edital de Credenciamento de médicos", "Extrato de Edital de Concorrência nº 9/2026", "Extrato do Edital nº 12/2026 – Pregão Eletrônico",
                "Extrato do Edital de Leilão nº 3/2026", "Extrato do Edital de Intimação", "Extrato do Edital de Concurso Público nº 1/2026",
                "Extrato do Edital de Processo Seletivo Simplificado nº 2/2026", "Extrato do Edital de Convocação de Aprovados",
                "Extrato da Chamada Pública nº 1/2027 – gêneros alimentícios da agricultura familiar",
                "Extrato do Edital de Chamamento Público nº 4/2027 para locação de imóvel")
EXTRATO_BOM = ("Extrato do Edital de Chamamento Público nº 02/2027", "Extrato do Edital nº 04/2027 – seleção de organizações da sociedade civil",
               "Extrato do Edital de Credenciamento de entidades para termo de colaboração", "Extrato do Edital de Concurso de Projetos nº 01/2027",
               "Extrato do Edital de Chamamento Público nº 2/2027 – Comissão Permanente de Licitação",
               "Extrato do Edital de Processo Seletivo nº 3/2027 para organizações da sociedade civil",
               "Extrato do Edital de Chamamento Público nº 6/2027 – Serviço de acolhimento de idosos",
               "Extrato do Edital de Credenciamento de comunidades terapêuticas", "Extrato do Edital nº 7/2027")


def test_apoia_e_financia_so_chamam_com_uma_palavra_de_quem_abre():
    assert not [t for t in NOTICIA if chama_edital(_sem_acento(t))]
    assert not [t for t in APOIO_ABERTO if not chama_edital(_sem_acento(t))]


def test_a_compra_escrita_antes_do_chamamento_nao_entra_pela_lista_comum():
    assert not [t for t in COMPRA if chama_edital(_sem_acento(t))]
    assert not [t for t in CHAMAMENTO_BOM if not chama_edital(_sem_acento(t))]


def test_o_extrato_de_licitacao_de_cargo_e_de_prestador_continua_barrado():
    assert not [t for t in EXTRATO_RUIM if "extrato" not in sem_falsos_barrados(_sem_acento(t))]
    assert not [t for t in EXTRATO_BOM if "extrato" in sem_falsos_barrados(_sem_acento(t))]


@pytest.mark.parametrize("titulo, aceitavam", [       # quantos motores aceitavam antes do item 4, com os termos deles
    ("Empresa financia projetos sociais há 10 anos", 2), ("Vereador apoia entidades em Goiânia", 4), ("Governo apoia organizações com R$ 2 milhões", 1)])
def test_a_noticia_nao_passa_em_mais_motores_do_que_antes(motores, titulo, aceitavam):       # noqa: F811
    assert sum(m._passa_lexico(titulo) for m in _busca(motores)) <= aceitavam
