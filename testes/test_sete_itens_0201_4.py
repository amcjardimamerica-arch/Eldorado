"""Item 4 do parecer dos motores (autorizado pela titular em 02/01/2027): uma só lista de palavras que chamam edital, para todos os motores de busca.

Antes cada motor tinha a sua, e cada uma esquecia uma forma: o «concurso de projetos para entidades» era recusado em quase todos, e o
«extrato do edital» nos diários de Goiás. Título daqui recusado por um motor é edital perdido.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from eldorado.base.missao.oportunidades import MissaoOportunidades
from eldorado.base.nucleo.contratos import Achado
from eldorado.motores.canal import motor as motor_py
from eldorado.motores.canal.motor import MotorCanal
from eldorado.motores.descoberta.subpaginas import SINAL

CONFIG = Path(__file__).resolve().parents[1] / "eldorado/motores/canal/config"

TITULOS = (
    "Chamamento Público nº 05/2027",
    "Aviso de Chamamento Público nº 03/2027 – Secretaria de Assistência Social",
    "Extrato do Edital de Chamamento Público nº 02/2027",
    "Extrato do Edital nº 04/2027 – seleção de organizações da sociedade civil",
    "Concurso de projetos para entidades sem fins lucrativos",
    "Edital de Concurso de Projetos nº 01/2027",
    "Prorrogação do Edital de Chamamento Público nº 05/2027",
    "Prorrogação das inscrições do edital de apoio a projetos sociais",
    "Convocação para seleção de OSC",
    "Convocação de organizações da sociedade civil para apresentação de propostas",
    "Instituto apoia organizações sociais com até R$ 50 mil",
    "Empresa apoia projetos sociais em 2027",
    "Edital PNAB 2027 – fomento a projetos culturais",
    "Política Nacional Aldir Blanc: edital de premiação de grupos culturais",
    "Edital Cultura Viva – Pontos e Pontões de Cultura",
    "Seleção de projetos sociais 2027",
    "Seleção pública de propostas de organizações da sociedade civil",
    "Chamada pública para seleção de entidades",
    "Credenciamento de entidades para termo de colaboração",
    "Inscrições abertas para projetos de organizações sociais",
    "Edital do Fundo da Infância e Adolescência (FIA) 2027",
    "Edital do Fundo do Idoso 2027 – seleção de projetos",
    "Edital de patrocínio a projetos sociais 2027",
    "Prêmio para organizações da sociedade civil – inscrições abertas",
    "Cadastramento de entidades para receber recursos de prestação pecuniária",
)

# os motores que não buscam edital ficam de fora, pelo papel que a titular deu a cada um (R70)
FORA_PELO_PAPEL = {
    "acompanha": "projetos de lei, leis de incentivo e atos do Legislativo: a palavra que chama edital não é o que eles procuram",
    "vigia": "a fonte não publica edital (os tribunais de contas, a página de notícias): é lida, e não cria livro",
    "pausa": "o endereço saiu do ar",
}
# a fonte com a lista estreita de propósito, dentro de um motor de busca; o resto do motor cobre os títulos
FONTES_ESTREITAS = {
    ("governo-federal", "CNPq"): "chamadas de pesquisa: só interessa a de extensão ou de sociedade civil",
    ("governo-federal", "FINEP"): "chamadas de inovação para empresa e universidade: só interessa a do terceiro setor",
    ("governo-federal", "PNCP"): "todas as compras públicas do país: só interessa a que diz OSC, parceria ou PNAB",
    ("do-goias", "atos legislativos"): "a fonte das leis; os editais da mesma edição vêm da fonte principal",
    ("do-goiania", "utilidade pública e Jardim América"): "a busca da sanção de uma lei; os editais vêm da fonte principal",
}


@pytest.fixture(scope="module")
def motores(tmp_path_factory):
    dados = tmp_path_factory.mktemp("dados")
    return [MotorCanal(p, dados) for p in sorted(CONFIG.glob("*.toml"))]


def _busca(motores):
    return [m for m in motores if m.cfg.motor.papel not in FORA_PELO_PAPEL]


def _motor(motores, id_):
    return next(m for m in motores if m.cfg.motor.id == id_)


def test_todo_motor_de_busca_aceita_os_titulos_padrao(motores):
    de_busca = _busca(motores)
    assert len(de_busca) >= 40
    recusas = [(m.cfg.motor.id, t) for m in de_busca for t in TITULOS if not m._passa_lexico(t)]
    assert not recusas, recusas[:20]


def test_a_fonte_com_lista_propria_tambem_aceita_e_a_estreita_diz_o_motivo(motores):
    recusas, estreitas = [], set()
    for m in _busca(motores):
        for f in m.cfg.fonte:
            if not f.lexico or (f.destino or m.cfg.motor.destino) == "especial":      # a base de empresas não procura edital
                continue
            if not f.lexico.entrada_comum:
                chaves = {c for c in FONTES_ESTREITAS if c[0] == m.cfg.motor.id and c[1] in f.nome}
                assert chaves, f"{m.cfg.motor.id} · {f.nome}: fora da lista comum sem o motivo escrito aqui"
                estreitas |= chaves
                continue
            m._lexico_fonte = f.lexico
            recusas += [(m.cfg.motor.id, f.nome, t) for t in TITULOS if not m._passa_lexico(t)]
            m._lexico_fonte = None
        assert m.cfg.lexico.entrada_comum, f"{m.cfg.motor.id}: o motor inteiro não fica fora da lista comum"
    assert not recusas, recusas[:20]
    assert estreitas == set(FONTES_ESTREITAS)


def test_a_palavra_solta_continua_barrando_onde_barrava(motores):
    """A lista comum tira do veto só a expressão do edital; o resto do título segue vetado."""
    barrados = {
        "do-goias": ("Extrato do Contrato nº 10/2027", "Extrato do Termo de Fomento nº 3/2027", "Edital de Concurso Público nº 01/2027",
                     "Edital de Convocação de Assembleia", "Resultado do Concurso de Projetos nº 01/2027",
                     "Extrato do Edital de Pregão Eletrônico nº 7/2027"),
        "do-goiania": ("Extrato do Contrato nº 10/2027", "Homologação do Chamamento Público nº 05/2027"),
        "dou": ("Aviso — Extrato de Termo de Fomento nº 3/2027", "Edital — Convocação de candidatos aprovados no concurso"),
        "novo-diarios-municipais-go": ("Convocação dos candidatos aprovados no processo seletivo", "Extrato do termo de fomento nº 2/2027"),
        "prefeituras-50-go": ("Concurso público da Prefeitura: inscrições abertas", "Convocação das entidades para eleição do conselho",
                              "Edital de convocação das entidades habilitadas no chamamento público nº 2/2027"),
        "governo-federal": ("Chamamento público para compra de alimentos da agricultura familiar", "Chamamento Público nº 7/2027 – Credenciamento de clínicas",
                            "Concurso de projetos de arquitetura para a nova sede"),
        "mptgo-destinacao": ("Chamamento público para locação de imóvel", "Empresa apoia novos servidores em 2027"),
    }
    passaram = [(i, t) for i, ts in barrados.items() for t in ts if _motor(motores, i)._passa_lexico(t)]
    assert not passaram, passaram


def test_o_motor_que_so_acompanha_ou_vigia_nao_recebe_a_lista(motores):
    assert not _motor(motores, "tcu")._passa_lexico("Edital de patrocínio a projetos sociais 2027")
    assert not _motor(motores, "alego-pl")._passa_lexico("Edital PNAB 2027 – fomento a projetos culturais")


def test_o_titulo_padrao_tambem_passa_pelo_portao_da_missao():
    """De nada vale o motor aceitar e a porta do livro recusar pelo mesmo título."""
    missao = MissaoOportunidades("2027-01-02")
    for t in TITULOS:
        ok, motivo = missao.portao(Achado(id="x", motor="m", encontrado_em="2027-01-02T00:00:00+00:00", titulo=t, dados={},
                                          link_divulgacao="https://entidade.exemplo.org.br/pagina"))
        assert ok, (t, motivo)


def test_a_pagina_do_concurso_de_projetos_e_candidata_no_mapa_sem_data():
    assert SINAL.search("https://cidade.exemplo/concurso-de-projetos-01-2027/")
    assert not SINAL.search("https://cidade.exemplo/concurso-publico-01-2027/")


def test_palavra_nova_na_lista_manda_reler_a_pagina_ja_lida(motores, monkeypatch):
    """A página sem mudança não é relida; sem isto, o edital recusado ontem pela palavra que faltava continuaria perdido."""
    busca, acompanha = _motor(motores, "site-abcr"), _motor(motores, "alego-pl")
    antes = [m._regra_da_fonte(m.cfg.fonte[0]) for m in (busca, acompanha)]
    monkeypatch.setattr(motor_py, "EXPRESSOES", motor_py.EXPRESSOES + "|palavra nova")
    depois = [m._regra_da_fonte(m.cfg.fonte[0]) for m in (busca, acompanha)]
    assert depois[0] != antes[0] and depois[1] == antes[1]
