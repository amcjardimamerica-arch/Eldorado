"""02/01/2027 (a conferência da rede de segurança do prazo): o que a dúvida ainda recusava e o que voltava a passar por aberto.

O tema do edital não é a etapa da data; o edital velho da mesma página não fecha o novo; o ano não vem de qualquer vizinha; a etapa da proposta
entregue não é prazo de inscrição; e a tarja «Últimos dias» e vinte páginas fora do ar não mudam o que se entrega."""
import time
from datetime import date, timedelta

import pytest
from test_sete_itens_0201_2 import FORA, HOJE, LISTA, _pagina, acionar, hoje  # noqa: F401
from test_sete_itens_0201_2_duvida import NOVAS, SETENTA, VENCIDA, _lista

from eldorado.motores.leitura.prazo_vigente import prazo_duvidoso, prazo_vigente

FIM = date(2027, 1, 31)
VAZIA = "<html><body><div id='app'></div></body></html>"


def _aceito(texto):
    return prazo_vigente(texto, HOJE) or getattr(prazo_duvidoso(texto, HOJE), "dia", None)


# ------------------------------------------------------------------ o tema do edital não é o rótulo da data
@pytest.mark.parametrize("texto", [
    "Edital de Pagamento por Serviços Ambientais: prazo 31/01/2027", "A chamada pública para pagamento por serviços ambientais vai até 31/01/2027.",
    "Chamamento público de pagamento de serviços ambientais até 31/01/2027", "Vigência do chamamento: até 31/01/2027", "Vigência da seleção: até 31/01/2027",
    "Vigência do programa: até 31/01/2027", "Edital retificado: inscrição, análise e julgamento em fluxo contínuo até 31/01/2027",
    "Projetos devem ser finalizados no sistema até 31/01/2027", "A prestação de contas é simplificada e o edital vai até 31/01/2027",
    "Campanha de apoio a entidades vai até 31/01/2027", "Results-based grants: deadline January 31, 2027", "Pagamento por resultados: prazo até 31/01/2027",
    "O pagamento é feito em duas parcelas, e a chamada segue até 31/01/2027", "Edital para pagamento de bolsas a coletivos: até 31/01/2027"])
def test_o_tema_do_edital_nao_recusa_a_pagina(texto):
    assert _aceito(texto) == FIM


@pytest.mark.parametrize("texto", [
    "Pagamento dos projetos selecionados: até 31/01/2027", "O pagamento do edital será feito até 31/01/2027", "Resultado do edital: até 31/01/2027",
    "Vigência do termo: até 31/01/2027", "Edital de homologação das propostas: até 31/01/2027", "Os projetos devem ser finalizados até 31/01/2027",
    "A campanha vai até 31/01/2027", "Recurso contra o resultado do edital até 31/01/2027", "Prestação de contas até 31/01/2027"])
def test_a_etapa_que_rotula_a_data_continua_recusada(texto):
    assert _aceito(texto) is None


# ------------------------------------------------------------------ o edital velho da mesma página não fecha o novo
@pytest.mark.parametrize("texto", [
    "Edital 02/2027 de Fomento\nSituação: aberto\nRecebe planos de execução descentralizada até 31/01/2027\nOutros editais\nEdital 01/2026\nInscrições encerradas",
    "Chamadas\nChamada Cultura\nStatus: encerrada\nChamada Meio Ambiente\nStatus: aberta\nRecursos disponíveis e avaliação por comissão, com prazo até 31/01/2027",
    "Edital de Publicação de Livros\nInscrição no webinar até 20/12/2026\nPrazo para publicação de originais: até 31/01/2027",
    "Oportunidades\nEdital Juventude - inscrições até 18/12/2026\nEdital Eventos Culturais - até 31/01/2027\nEdital Avaliação de Políticas - até 31/01/2027",
    "Editais\nPrêmio Vida: inscrições até 15/12/2026\nResultados Transformadores: chamada até 31/01/2027",
    "Edital 3/2027\nEtapas\nInscrições para oficina preparatória: até 22/12/2026\nDivulgação dos vencedores em março, envio até 31/01/2027",
    "Chamada de patrocínio a eventos aberta até 31/01/2027.\nEdital 2026\nInscrições até 10/12/2026"])
def test_o_outro_edital_da_pagina_nao_fecha_a_duvida(texto):
    assert _aceito(texto) == FIM


@pytest.mark.parametrize("texto", [
    "Edital Semear\nInscrições até 10/12/2026\nOs eventos podem aderir até 31/01/2027", "Edital Semear\nInscrições encerradas\nOs eventos podem aderir até 31/01/2027",
    "Edital Semear\nStatus: encerrado\nOs eventos podem aderir até 31/01/2027"])
def test_o_mesmo_edital_fechado_continua_recusado(texto):
    assert _aceito(texto) is None


# ------------------------------------------------------------------ o ano que falta
@pytest.mark.parametrize("texto", [
    "Edital 2026: inscrições até 20 de fevereiro; vigência até 31/12/2026", "Inscrições até 20 de fevereiro; vigência até 31/12/2026",
    "Inscrições até 20 de fevereiro. Os projetos serão executados até 31/12/2027", "Inscrições até 20 de fevereiro. O evento será em 10/03/2027",
    "Edital 2026: inscrições até 20 de fevereiro. Resultado em 15/03/2027",
    "Inscrições até 20 de fevereiro. " + "O instituto apoia projetos de associações. " * 5 + "Publicado em 02/01/2027"])
def test_o_ano_so_vem_do_resultado_ou_da_publicacao_ao_lado(texto):
    assert prazo_vigente(texto, HOJE) is None


def test_o_ano_escrito_antes_que_concorda_com_o_da_vizinha_nao_atrapalha():
    assert prazo_vigente("Edital 2027: inscrições até 31 de janeiro. Resultado em 15/03/2027", HOJE) == FIM
    assert prazo_vigente("Publicado em 20/12/2026. Inscrições até 31 de janeiro. Resultado em 15/03/2027", HOJE) == FIM


@pytest.mark.parametrize("fim", ["Página atualizada em 02/01/2027.", "O resultado sai em 20/04/2027.", "Os projetos serão executados até 31/12/2027."])
def test_a_pagina_permanente_sem_o_ano_nao_reabre(fim):
    from eldorado.motores.canal.motor import CfgFonte, MotorCanal
    corpo = (f"<h1>Edital de Apoio a Projetos Sociais</h1><p>O Instituto seleciona projetos de organizações da sociedade civil.</p>"
             f"<p>As inscrições vão até 15 de março. {fim}</p>")
    pagina, fonte = f"<html><head>%s</head><body><main>{corpo}</main></body></html>", CfgFonte(nome="x", url="https://x.org.br/edital", tipo="pagina", texto_da_pagina=True)
    motor = MotorCanal.__new__(MotorCanal)
    motor._continuo = lambda *_a: False
    assert motor._da_propria_pagina(fonte, (pagina % "").encode()) is None
    declara = '<meta property="article:published_time" content="2027-01-02">'
    assert motor._da_propria_pagina(fonte, (pagina % declara).encode()).extra["fim"] == "2027-03-15"


def test_muitas_datas_sem_ano_numa_linha_so_sao_rapidas():
    for pedaco in ("inscrições até 31/01. ", "de 5 a 31 de janeiro, ", "Inscrições até 31 de janeiro. " + "O instituto apoia projetos de associações. " * 2,
                   "O prazo para envio das propostas do lote vai até o dia 31 de janeiro na sede da entidade. "):
        inicio = time.process_time()
        prazo_vigente((pedaco * 4000)[:80000], HOJE)
        assert time.process_time() - inicio < 4, pedaco


# ------------------------------------------------------------------ a etapa da proposta entregue
ETAPAS = [
    "Triagem das propostas: 31/01/2027", "Seleção das propostas: 31/01/2027", "Habilitação das candidaturas: 31/01/2027", "Ajustes nas propostas: 31/01/2027",
    "As propostas serão lidas em 31/01/2027", "Defesa das propostas: 31/01/2027", "Defesa oral das propostas\n31/01/2027", "Envio do plano de trabalho pela OSC vencedora: 31/01/2027",
    "Convocação e entrega do plano de trabalho: 31/01/2027", "Apresentação do plano de trabalho e documentos de habilitação: 31/01/2027",
    "Entrega da documentação pelas entidades habilitadas: 31/01/2027", "Entrega de documentos pelas OSCs classificadas: 31/01/2027",
    "Apresentação dos projetos ao público em 31/01/2027", "Credenciamento dos participantes: 31/01/2027, às 8h", "Credenciamento para a feira: 31/01/2027",
    "O programa termina em 31/01/2027", "A programação acaba em 31/01/2027", "Application results: January 31, 2027", "Application review: January 31, 2027",
    "Decisions on applications by January 31, 2027", "Applications for the 2028 round open January 31, 2027", "Reports are due January 31, 2027",
    # a mesma família, sem palavra conhecida: com a inscrição fechada, só a data que fala de inscrição é certa
    "Pitch das propostas: 31/01/2027", "Complementação da documentação pelas OSCs: 31/01/2027", "Encaminhamento dos projetos ao Ministério: 31/01/2027"]


@pytest.mark.parametrize("etapa", ETAPAS)
@pytest.mark.parametrize("antes", ("Inscrições até 10/12/2026\n", "Inscrições encerradas\n"))
def test_a_etapa_da_proposta_entregue_nao_e_prazo_certo(antes, etapa):
    assert _aceito(antes + etapa) is None


@pytest.mark.parametrize("etapa", ["Triagem das propostas: 31/01/2027", "Apresentação do plano de trabalho e documentos de habilitação: 31/01/2027", "O programa termina em 31/01/2027"])
def test_a_etapa_sozinha_na_pagina_do_financiador_nao_e_gravada_como_fim(etapa):
    assert prazo_vigente(f"O Instituto seleciona projetos de associações.\n{etapa}", HOJE) is None


@pytest.mark.parametrize("texto", [
    "Edital para seleção de projetos: inscrições até 31/01/2027", "Seleção de projetos culturais até 31/01/2027", "Seleção de propostas: envio até 31/01/2027",
    "Credenciamento de entidades: até 31/01/2027", "As inscrições do programa terminam em 31/01/2027", "Entrega das propostas e dos documentos de habilitação até 31/01/2027",
    "Applications open January 5, 2027. Applications close January 31, 2027", "Applications are open until January 31, 2027",
    "Applications open January 5, 2027 to January 31, 2027", "Apresentação de propostas: até 31/01/2027",
    "Edital 1\nInscrições até 10/12/2026\nEdital 2\nEnvio das propostas: 31/01/2027"])
def test_a_inscricao_de_verdade_continua_lida(texto):
    assert prazo_vigente(texto, HOJE) == FIM


def test_a_entrega_depois_da_inscricao_fechada_e_duvida():
    """O edital em duas fases: a versão anterior aceitava, e a data não some; só não é certa."""
    texto = "Inscrições até 10/12/2026\nEnvio das propostas até 31/01/2027"
    assert prazo_vigente(texto, HOJE) is None and prazo_duvidoso(texto, HOJE).dia == FIM


# ------------------------------------------------------------------ a tarja «Últimos dias» ao lado do nome
@pytest.mark.parametrize("titulo,nome", [
    ("Edital Semear Últimos dias", "Edital Semear"), ("Edital Semear Últimas horas", "Edital Semear"), ("Prêmio Vida Nova ÚLTIMOS DIAS", "Prêmio Vida Nova"),
    ("Edital Semear d-10", "Edital Semear"), ("Edital Últimos dias", "Edital Últimos dias"), ("Edital 30 dias para o fim do racismo", "Edital 30 dias para o fim do racismo")])
def test_a_tarja_ao_lado_do_nome_nao_vira_outro_edital(titulo, nome):
    from eldorado.motores.descoberta.texto_do_financiador import nome_na_chave, sem_contador
    assert sem_contador(titulo) == nome and nome_na_chave(sem_contador(titulo)) == nome_na_chave(nome)


# ------------------------------------------------------------------ a lista que mudou, com muitas páginas fora do ar antes da boa
@pytest.mark.parametrize("ruim", (FORA, VAZIA))
@pytest.mark.parametrize("quantas", (25, 40, 59))
def test_a_boa_depois_de_muitas_que_nao_abrem_sai_no_mesmo_dia(quantas, ruim, acionar):  # noqa: F811
    ruins, boa = SETENTA[:quantas], SETENTA[60]
    site = {LISTA: _lista([*ruins, boa]), boa: FORA, **dict.fromkeys(ruins, ruim)}
    acionar(HOJE, site)
    site.update({boa: _pagina("<p>Inscrições até 20/01/2027.</p>"), LISTA: _lista([NOVAS[0], *ruins, boa]), NOVAS[0]: VENCIDA})
    achados, pedidos, _m = acionar(HOJE + timedelta(days=1), site)
    assert achados == [boa] and all(pedidos.count(u) <= 2 for u in ruins)                # uma leitura só de cada uma no dia
