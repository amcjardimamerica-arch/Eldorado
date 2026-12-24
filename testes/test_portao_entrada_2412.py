"""O portão da entrada lê o que o motor já trouxe (24/12/2026, manutenção preditiva; R70).

Achados desta manutenção, medidos sobre 12.943 achados aceitos em dois meses:
1. as regras de endereço (menu do governo, notícia, listagem de blog) liam o campo `url`, que nenhum achado traz: nunca valeram na entrada;
2. o motor do Diário entrega o começo de cada ato, e o portão só lia o título, quase sempre genérico: resultado, rescisão, termo já firmado e
   credenciamento de prestador entravam como edital aberto (167 de 249 atos dos municípios; 102 de 411 do DOU);
3. o edital de ano anterior só era barrado com «edital 001/2025» escrito desse jeito.
Nenhuma destas regras pode barrar o edital bom: a lista de ouro abaixo são chamamentos reais que passaram na medição."""
import pytest

from eldorado.base.missao.oportunidades import MissaoOportunidades
from eldorado.base.nucleo.contratos import Achado

HOJE = "2026-12-24"
VOX = "https://www-storage.voxtecnologia.com.br/?m=sigpub.publicacao&f=3392&i=publicado_114696_2026-12-22_v1p1.pdf#ato-"
DOU = "https://www.in.gov.br/web/dou/-/"


def passa(titulo, link="https://exemplo.org.br/edital", publicado=None, **dados):
    """O portão da missão, como a Pertinência o chama."""
    return MissaoOportunidades(HOJE).portao(Achado(id="a", motor=dados.pop("motor", "m"), encontrado_em=HOJE, titulo=titulo, link_divulgacao=link,
                                                    publicado_em=publicado, dados=dados))


def prazo(data):
    return {"datas": [{"data": data, "trecho": f"inscrições até {data}", "prazo": True}]}


# 1 · o endereço da página descoberta -------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("titulo,link", [
    ("Criança e Adolescente — Ministério dos Direitos Humanos", "https://www.gov.br/mdh/pt-br/navegue-por-temas/crianca-e-adolescente"),
    ("Ministério anuncia apoio a organizações sociais", "https://www.gov.br/mds/pt-br/noticias-e-conteudos/noticias/apoio-a-organizacoes"),
    ("Consultas", "https://pncp.gov.br/app/contratos?q=social"),
])
def test_pagina_institucional_descoberta_e_barrada_pelo_endereco(titulo, link):
    ok, motivo = passa(titulo, link)
    assert not ok and "página institucional" in motivo


def test_o_edital_no_pncp_nao_e_menu():
    assert passa("Seleção de projetos culturais para o festival de verão", "https://pncp.gov.br/app/editais/02164804000151/2026/26", uf="GO")[0]


def test_alvo_vigiado_programa_em_lei_e_pagina_com_inscricao_aberta_passam():
    """O alvo e o programa foram escolhidos (R60); a página com inscrição por vencer é notícia do edital, não menu."""
    menu = "https://www.gov.br/cultura/pt-br/assuntos/lei-rouanet"
    assert not passa("Lei Rouanet", menu)[0]
    assert passa("Lei Rouanet", menu, origem="programa (legislação e norma vigente)")[0]
    assert passa("Lei Rouanet", menu, origem="alvo f260-captacao-217 mudou")[0]
    assert passa("Apoio a projetos de organizações", menu, canivete=prazo("2027-01-20"))[0]
    assert not passa("Apoio a projetos de organizações", menu, canivete=prazo("2026-11-20"))[0], "o prazo vencido não abre a exceção"
    assert passa("Lei Rouanet", menu, livro_id="L-1")[0], "a informação pedida para um livro não passa pela regra do endereço"


# 2 · o começo do ato -----------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("titulo,inicio", [
    ("EDITAL DE CHAMAMENTO PÚBLICO Nº 06/2026 –", "FOMENTO CULTURAL A Secretaria Municipal de Educação, Cultura e Esporte de Nerópolis/GO, no âmbito da Política "
     "Nacional Aldir Blanc, torna público o Resultado Final da Etapa de Habilitação, após o encerramento do prazo recursal"),
    ("CHAMAMENTO PÚBLICO Nº 01/2026 – PNAB (FOMENTO) 1.", "OBJETO Resultado preliminar complementar da etapa de habilitação do Edital de Chamamento Público nº 01/2026"),
    ("CONTRATO DE CREDENCIAMENTO Nº 141/2026", "RESCISÃO AO CONTRATO DE CREDENCIAMENTO Nº 141/2026. OBJETO: FICA RESCINDIDO O CONTRATO"),
    ("CONTRATO", "DE CREDENCIAMENTO QUE FIRMAM O MUNICÍPIO DE LAGOA SANTA, ESTADO DE GOIÁS, ATRAVÉS DO FUNDO MUNICIPAL DE SAÚDE"),
    ("CHAMAMENTO PÚBLICO:", "Celebração sem chamamento público, por se tratar de recursos decorrentes de emenda parlamentar à lei orçamentária"),
    ("DESPACHO Nº 3420/2026", "Em razão do processo SEI, devidamente instruído, AUTORIZO a CELEBRAÇÃO DE TERMO DE FOMENTO entre as partes com a Associação"),
])
def test_ato_de_execucao_e_barrado_pelo_comeco_do_ato(titulo, inicio):
    ok, motivo = passa(titulo, VOX + "7", inicio=inicio, uf="GO")
    assert not ok and "ato de execução" in motivo


@pytest.mark.parametrize("titulo,inicio", [
    ("EDITAL DE CREDENCIAMENTO Nº 009/2026", "O Fundo Municipal de Saúde torna público o credenciamento de pessoas jurídicas para prestação de serviços médicos"),
    ("CHAMADA PÚBLICA Nº 006/2026", "aquisição de gêneros alimentícios da agricultura familiar para a alimentação escolar"),
    ("AVISO DE CHAMAMENTO PÚBLICO Nº 21/2026", "Procedimento Auxiliar de Pré-Qualificação Subjetiva de Licitantes, nos termos da Lei nº 14.133/2021"),
])
def test_compra_e_credenciamento_de_prestador_sao_barrados(titulo, inicio):
    ok, motivo = passa(titulo, VOX + "8", inicio=inicio, uf="GO")
    assert not ok and ("compra ou credenciamento" in motivo or "credenciamento/cadastro" in motivo or "gêneros" in motivo)


@pytest.mark.parametrize("titulo,inicio", [
    ("CHAMAMENTO PÚBLICO Nº 001/2026", "OBJETO: Seleção de Organização da Sociedade Civil (OSC) para celebração de Termo de Colaboração visando à gestão do Centro de "
     "Acolhimento Animal"),
    ("EDITAL DE CHAMAMENTO", "Edital de Chamamento Público nº 001/2026 O MUNICÍPIO DE CRISTALINA, Estado de Goiás, torna público o credenciamento de associações e "
     "cooperativas de catadores, com dispensa de licitação"),
    ("EDITAL DE CREDENCIAMENTO", "Credenciamento de Organizações da Sociedade Civil na área da saúde para eventual mútua cooperação no Município"),
    ("EDITAL DE CHAMAMENTO PÚBLICO Nº 001/2026 – PNAB", "O Município de Itajá, por meio da Secretaria Municipal de Educação, Cultura, Esporte e Turismo, torna pública"),
    ("EDITAL DE CREDENCIAMENTO ARTÍSTICO Nº 03/2026", "POLÍTICA NACIONAL ALDIR BLANC — CICLO 2 | credenciamento de pessoas físicas e jurídicas da cultura"),
    ("CHAMAMENTO PÚBLICO Nº 002/2026 — UPA GUANABARA", "O MUNICÍPIO DE GOIÂNIA torna público o chamamento para selecionar entidade sem fins lucrativos para o "
     "gerenciamento da unidade de saúde"),
    ("EDITAL DE CHAMAMENTO PÚBLICO Nº 001/2026", "(REPUBLICAÇÃO) 1. PREÂMBULO 1.1. O MUNICÍPIO DE GOIÂNIA, por meio da SECRETARIA MUNICIPAL DE POLÍTICAS PARA AS "
     "MULHERES, torna público o processo de seleção de organização da sociedade civil"),
])
def test_o_chamamento_para_a_associacao_passa(titulo, inicio):
    ok, motivo = passa(titulo, VOX + "9", inicio=inicio, uf="GO")
    assert ok, motivo


def test_o_diario_da_uniao_tambem_e_lido_pelo_comeco():
    ok, motivo = passa("Aviso — AVISO DE CHAMADA PÚBLICA Nº 1/2026", DOU + "aviso-de-chamada-publica-n-1/2026-752099300", motor="dou", uf="BR",
                       resumo="Objeto: credenciamento de pessoas jurídicas para prestação de serviços de tradução")
    assert not ok and "compra ou credenciamento" in motivo
    ok, motivo = passa("Edital — EDITAL DE SELEÇÃO DE PROJETOS Nº 2/2026", DOU + "edital-de-selecao-2-2026-752099301", motor="dou", uf="BR",
                       resumo="O Conselho Regional de Biologia torna pública a seleção de projetos de associações e entidades sem fins lucrativos, com base na Lei nº 14.133")
    assert ok, motivo
    ok, motivo = passa("Aviso de Licitação — CHAMAMENTO PÚBLICO Nº 4/2026", DOU + "chamamento-4-2026-752099302", motor="dou", uf="BR",
                       resumo="Seleção de projetos para o fomento de ações de igualdade racial")
    assert ok, f"a seção do DOU («Aviso de Licitação») não diz o que é o ato: {motivo}"


def test_o_titulo_sozinho_nao_vence_a_pagina_com_inscricao_aberta():
    """«TERMO DE FOMENTO Nº 002/2026», de Catalão, era o edital da criança e do adolescente, com inscrição até 20/11 (validado pelo Claude no Chrome)."""
    link = "https://www.catalao.go.gov.br/storage/notice/f6bf4d7139c33094476573e507318d19.pdf"
    assert passa("TERMO DE FOMENTO Nº 002/2026 - Prefeitura de Catalão", link, uf="GO", canivete=prazo("2027-01-20"))[0]
    assert not passa("Termo de Fomento", "https://acessoainformacao.senadorcanedo.go.gov.br/emendas/termo_fomento_6.pdf", uf="GO")[0]


def test_o_primeiro_termo_aditivo_e_extrato():
    ok, motivo = passa("EXTRATO DO 1º TERMO ADITIVO AO TERMO DE FOMENTO Nº 168/2025", VOX + "10", uf="GO",
                       inicio="OBJETO: prorrogação, por 12 meses, da vigência", canivete=prazo("2027-12-21"))
    assert not ok and "extrato" in motivo


# 3 · a edição de ano anterior --------------------------------------------------------------------------------------------------------------------
def test_edicao_de_ano_anterior_sem_prazo_vigente_e_barrada():
    assert not passa("Prêmio Aprendendo com Prazer 2025: inscrições abertas", "https://www.institutoarcor.org.br/premio-2025/")[0]


@pytest.mark.parametrize("extra", [{"fim": "2027-01-31"}, {"canivete": prazo("2027-01-31")}, {"publicado": "2026-11-30"}, {"livro_id": "L-1"},
                                   {"resumo": "inscrições em fluxo contínuo"}])
def test_o_ano_no_titulo_nao_barra_quem_ainda_vale(extra):
    assert passa("Programa de apoio a projetos sociais 2025", "https://instituto.org.br/programa", **extra)[0]


def test_a_virada_do_ano_tem_120_dias_de_folga():
    """Em janeiro, o edital do ano que acabou de passar ainda pode estar aberto (a mesma folga do Espião)."""
    a = Achado(id="a", motor="m", encontrado_em="2027-01-10", titulo="Edital 2026 de apoio a projetos sociais", link_divulgacao="https://i.org.br/e", dados={})
    assert MissaoOportunidades("2027-01-10").portao(a)[0]
    assert not MissaoOportunidades("2027-06-10").portao(a)[0]


def test_bolsa_para_iniciativa_de_ong_nao_e_chamada_para_pesquisador():
    assert passa("Karibu Foundation abre inscrições para iniciativas do Sul Global com bolsas de até US$ 20 mil")[0]
    assert not passa("Bolsas de doutorado para pesquisadores em biotecnologia")[0]
