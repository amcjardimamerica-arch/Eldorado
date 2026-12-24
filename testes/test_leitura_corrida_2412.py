"""24/12/2026 (titular: «faça mais testes e avaliações do Farol e veja seu desempenho sem a atuação aqui do claude»): o sistema,
sozinho, perdia a data escrita na tabela do cronograma e as condições que eliminam a associação. Os textos são de editais reais."""
import pytest

from eldorado.base.cartorio import leitura_corrida as L
from eldorado.base.cartorio.certificacao import Pagina, localizar
from eldorado.base.farol import casos as F


def _item(item, texto):
    return (localizar(item, [Pagina("a" * 64, 1, texto)]) or {}).get("valor")


@pytest.mark.parametrize(("texto", "prazo"), [
    ("ETAPA\nDATA\n1\nPublicação do Edital de Chamamento Público\n01/12/2025\n2\nEnvio das propostas pelas OSCs\nAté o dia\n31/12/2025\n3\nEtapa competitiva de avaliação das propostas\n05/01/2026", "Até o dia 31/12/2025"),
    ("2\nEnvio das propostas pelas OSCs\n13/02 a 15/03/2026\n3\nAvaliação das propostas pela Comissão de Seleção\n16/03 a 18/03/2026", "13/02 a 15/03/2026"),
    ("2.4 Prazo de inscrição\nDe 07 horas do dia 13/10/2026 até às 17 horas do dia 26/10/2026.", "13/10/2026 até às 17 horas do dia 26/10/2026"),
    ("Encerramento do período de submissão de propostas (60\ndias corridos após a publicação)\n30/10/2026, às 23h59\nComunicação do resultado", "30/10/2026"),
    ("As inscrições serão realizadas entre 3/12/2025 (quarta-feira) e 5/1/2026 (segunda-feira) - PRORROGADO ATÉ 28/02/2026.", "28/02/2026"),
    ("Inscrições dos projetos\n24/07/2026\n30/07/2026\nResultado\npreliminar\n03/08/2026", "24/07/2026 30/07/2026"),
    ("O período de inscrição se iniciará a partir do dia 30/07/2026 e se encerrará no dia\n27/08/2026 às 23:59", "27/08/2026"),
    ("DATA E HORA LIMITE PARA IMPUGNAÇÃO:\n23:59 h DO DIA 06/10/2026\nDATA E HORA FINAL DAS PROPOSTAS:\n08:00 h DO DIA 09/10/2026", "09/10/2026"),
    ("As inscrições permanecem abertas enquanto houver disponibilidade de recursos", "enquanto houver disponibilidade"),
])
def test_o_prazo_na_tabela_do_cronograma(texto, prazo):
    assert prazo in (_item("Prazo de inscrição", texto) or "")


@pytest.mark.parametrize("texto", [
    "Análise das propostas pela Comissão\n12/11/2026 a 19/11/2026",
    "Interposição de recursos contra o resultado das inscrições\n13/01/2026 a 19/01/2026",
    "As inscrições iniciam em\n14 de julho de 2026",
    "Recebe inscrições para editais com aporte de até R$ 1,5 milhão por projeto\n20/08/2026",
])
def test_a_data_de_outra_etapa_nao_vira_prazo(texto):
    assert L.prazo([(1, texto)]) is None


def test_as_condicoes_que_eliminam_entram_nos_requisitos():
    v = _item("Requisitos", "Poderão participar as Organizações da Sociedade Civil definidas no artigo 2º. Texto do meio.\nA OSC deverá estar inscrita no respectivo Conselho "
                            "Municipal de Assistência Social.\nPossuir, no mínimo, 3 (três) anos de existência, com cadastro ativo.")
    assert "Conselho Municipal de Assistência Social" in v and "3 (três) anos de existência" in v
    assert L.condicoes([(1, "Organizações com orçamento institucional de até R$ 200.000,00 no ano de 2025")]) == ["orçamento institucional de até R$ 200.000,00"]
    # a comissão do conselho, o convênio em rede e o critério de pontos não são condição de quem se inscreve
    assert not L.condicoes([(1, "A Comissão registrada pelo CMDCA julgará. Deverá possuir mais de 5 (cinco) anos de inscrição no CNPJ para orientar a organização que com ela atuar em rede. "
                                "Terão prioridade as organizações com sede no Município de Goiânia.")])


def test_o_nao_do_edital_e_o_nome_do_orgao_nao_se_perdem():
    assert _item("Requisitos", "que NÃO possuam projetos anteriormente aprovados em fase de captação de recursos.").startswith("NÃO possuam")
    assert _item("Órgão / financiador", "ofício do Ministério do\n2026. A Secretaria de Estado da\nCultura torna público") == "Secretaria de Estado da Cultura"
    assert _item("Território", "de todo território nacional") == "todo território nacional"


def test_os_documentos_pedidos_entram_nos_anexos_e_chegam_ao_farol():
    texto = ("Conforme o Anexo I deste edital.\nEstatuto Social devidamente registrado em cartório;\nAta de eleição da atual diretoria, registrada;\nComprovante de endereço da sede da OSC;\n"
             "Certidão de regularidade com a Fazenda do\nEstado (CND Estadual);\nCertificado atualizado de Regularidade Fiscal do FGTS (CRF);\nCertidão Negativa de Débitos Trabalhistas (CNDT);")
    v = _item("Anexos", texto)
    assert v.startswith("Anexo I")
    lidos = {d["id"]: d["origem"] for d in F.exigidos("", v, False)}
    assert {k for k, o in lidos.items() if o == "edital"} >= {"estatuto", "ata_eleicao", "endereco", "certidao_estadual", "crf_fgts", "cndt"}
    assert not L.documentos([(1, "certidão de reconhecimento de utilidade pública estadual e certidão negativa criminal estadual")])


def test_a_inscricao_no_cneas_e_condicao():
    v = _item("Requisitos", "Requisitos para participar: estar cadastrada no Cadastro Nacional de Entidades de Assistência Social, CNEAS.")
    assert "Cadastro Nacional de Entidades" in v
