"""31/12/2026: o aprendizado da fila inteira lida no edital oficial (474 livros). Os casos são reais: o ruído medido é barrado
na entrada, e o edital parecido continua passando."""
import json
import sqlite3
from pathlib import Path

import pytest

from eldorado.base.cartorio.analise_externa import motor_de_origem
from eldorado.base.cartorio.origem import eh_republicador
from eldorado.base.missao.regras_portao import RUIDO_ENDERECO_3112, RUIDO_TITULO_1012, nao_e_oportunidade

RAIZ = Path(__file__).resolve().parents[1]

BARRA_TITULO = [
    "Concurso ANPD: inscrições abertas; veja como se inscrever!",
    "Concurso Receita Federal: sai edital com 146 vagas efetivas | Folha Dirigida",
    "FLD abre processo seletivo para Assessoria de Projetos em Agroecologia em Marechal Cândido Rondon (PR) - Fundação Luterana de Diaconia",
    "Estágio ENGIE e TAG 2027 | Oportunidades em 10 estados",
    "Empregos Ambientais – Vagas em todo o Brasil",
    "Fuvest abre inscrições para simulado 2027 - Acontece na Região • Portal de Notícias",
    "Quebradeiras de coco babaçu da Baixada Maranhense têm oportunidade de ingresso no ensino superior com 30 vagas oferecidas pela UEMA",
    "Mapa de doadores e editais para OSC | Terraética",
    "Quem Apoia | Editais para ONGs e OSCs",
    "Guia 3 — Editais para ONGs, OSCs e notícias do terceiro setor",
    "Notícias do terceiro setor no Brasil | Guia 3",
    "Calendário de editais 2027: lista por mês e por estado",
    "Chamada Pública 004/2026 – Agricultura Familiar Luisburgoaté 08 de jan. de 2027",
    "conselho municipal de saude de jaragua publica edital de eleicao",
    "Governo federal formaliza patrocínio de R$ 390 mil para o projeto Verão Interativo",
    "edital n 108 camdp ifc 2026 de 29 de dezembro de 2026 753227988",
]
BARRA_ENDERECO = [
    "https://folha.qconcursos.com/n/concurso-receita-federal-2026-edital",
    "https://blog.grancursosonline.com.br/concurso-anpd-inscricoes-abertas-2026/",
    "https://militares.estrategia.com/portal/noticias/concurso-eags-2027-edital-publicado-informacoes/",
    "https://certou.com.br/concurso-banco-do-brasil-edital-escriturario-salarios-vagas/",
    "https://conhecimento.fgv.br/sites/default/files/concursos/edital-auditor_bcn-2026.pdf",
    "https://cdn.bancoamazonia.com.br/bancoamazonia/32_Publicacao_Aviso_de_Julgamento_Lote_2_9ca354f591.pdf",
    "https://www.cnj.jus.br/wp-content/uploads/2026/11/organograma-completo-portaria-221-alteradapelasportarias-348-e-462.pdf",
]
PASSAM_TITULO = [
    "Concurso de Audiovisual 2025 - Prêmios",
    "Concurso Banco do Brasil de Fotografia 2027: inscrições abertas",
    "Concurso cultural Vozes do Cerrado: edital e inscrições",
    "Concurso de Fotografia Trabalho Decente – Olhares sobre o Mundo do Trabalho – Edital 10/2026",
    "Fundação abre processo seletivo para projetos de associações do Cerrado",
    "Processo seletivo para assessoria técnica gratuita a organizações da sociedade civil",
    "Edital apoia cursinhos populares para o ingresso no ensino superior",
    "Edital para ONGs que oferecem estágio e primeiro emprego a jovens",
    "Instituto Zurich abre edital para ONGs de educação",
    "Edital CMDCA 2027 – seleção de projetos de OSCs",
    "Fundação lança chamada pública para fortalecer a agricultura familiar em Goiás",
    "governo de goias lanca edital do programa de aquisicao de alimentos quilombola",
    "Fenae anuncia novo edital de responsabilidade social para o biênio 2027-2028 | Fenae Portal",
    "Goiânia vai selecionar dez organizações para oferecer 70 vagas de acolhimento a idosos",
    "Prêmio da L’Oréal Paris doa R$ 120 mil a OSCs que atuam pelas mulheres",
    "Projetos Sociais | Instituto Via de Acesso",
    "Edital de patrocínio 2027 do Funpresp-Jud",
]
PASSAM_ENDERECO = [
    "https://ica-ip.pt/pt/concursos/protocolo-luso-brasileiro/2026/protocolo-luso-brasileiro/",
    "https://www.fjuventude.pt/pt/projetos/concursos/9-concurso-nacional-de-jovens-empreendedores",
    "https://www.sanofi.com.br/pt/quem-somos/sustentabilidade/programa-conexao-sanofi-edital-2027",
    "https://doe.sp.gov.br/executivo/secretaria-da-justica-e-cidadania/edital-n-01-2026",
    "https://portal.fgv.br/noticias/fundacao-lanca-edital-projetos-sociais",
    "https://estrategiasocial.org.br/edital-2027",
    "https://www.goiania.go.gov.br/Download/legislacao/diariooficial/2026/do_20261209_000008920.pdf",
]


@pytest.mark.parametrize("titulo", BARRA_TITULO)
def test_o_ruido_lido_no_chrome_nao_volta_pelo_titulo(titulo):
    assert nao_e_oportunidade({"titulo": titulo})


@pytest.mark.parametrize("url", BARRA_ENDERECO)
def test_o_endereco_que_ja_diz_o_que_e_barra_mesmo_com_edital_no_titulo(url):
    assert nao_e_oportunidade({"titulo": "Edital 01/2026", "url": url})
    assert nao_e_oportunidade({"titulo": "Edital 01/2026", "link_oficial": url})


@pytest.mark.parametrize("titulo", PASSAM_TITULO)
def test_o_titulo_parecido_passa(titulo):
    assert not [m for rx, m in RUIDO_TITULO_1012 if rx.search(titulo)]


@pytest.mark.parametrize("url", PASSAM_ENDERECO)
def test_o_endereco_parecido_passa(url):
    assert not [m for rx, m in RUIDO_ENDERECO_3112 if rx.search(url)]


def test_os_divulgadores_do_dia_sao_indicio_e_nao_o_oficial():
    for u in ("https://www.portalconectaoficial.com.br/x", "https://impactanordeste.com.br/y", "https://ngosfunds.org/z", "https://atomgrants.com/"):
        assert eh_republicador(u), u
    for u in ("https://www.fundobrasil.org.br/edital/", "https://institutoacp.org.br/chamada-aberta", "https://solve.mit.edu/challenges/"):
        assert not eh_republicador(u), u
    d = json.loads((RAIZ / "config/missao/republicadores.json").read_text(encoding="utf-8"))
    todos = d["noticia"] + d["agregador"]
    assert len(todos) == len(set(todos))


def test_a_licao_do_chrome_sai_com_o_motor_que_trouxe_o_livro():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE achado (id INTEGER PRIMARY KEY, motor TEXT, encontrado_em TEXT, livro_id TEXT)")
    con.executemany("INSERT INTO achado (motor, encontrado_em, livro_id) VALUES (?,?,?)",
                    [("interceptador", "2026-12-01", "L-1"), ("espiao", "2026-12-02", "L-1"), ("dou", "2026-12-03", "L-1"),
                     ("interceptador", "2026-12-01", "L-2")])
    assert motor_de_origem(con, "L-1") == "espiao"          # o Interceptador só completa: quem trouxe foi o Espião
    assert motor_de_origem(con, "L-2") == "interceptador"
    assert motor_de_origem(con, "L-3") == "não registrado"
