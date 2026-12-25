"""25/12/2026: o prazo de inscrição, data por data. O sistema só reconhecia 64% das frases em que o Claude no Chrome provou o prazo, e às
vezes trazia a data de outra etapa. Sem o prazo não há estrela (R10); com a data errada, o edital aberto vai para o arquivo. As frases são
de editais e notícias reais, lidos pelos motores."""
import time
from datetime import date

import pytest

from eldorado.base.cartorio import auditoria
from eldorado.base.cartorio import datas_da_inscricao as D
from eldorado.base.cartorio.certificacao import Pagina, localizar
from eldorado.motores.leitura import normalizar as N
from eldorado.motores.pilotos.extratores import extrair

ITEM = "Prazo de inscrição"


def _le(texto):
    r = D.prazo([(1, texto)])
    return r and r[0]


def _certidao(*textos):
    return localizar(ITEM, [Pagina("a" * 64, n, t) for n, t in enumerate(textos, 1)])


@pytest.mark.parametrize(("texto", "prazo"), [
    # a hora, o dia da semana e o fuso no meio da data
    ("As propostas podem ser enviadas a partir de 13 de março de 2024, até as 23:59 horas (horário de Brasília) de 07 de maio de 2024.",
     "13 de março de 2024 a 07 de maio de 2024"),
    ("9.3. O prazo para a submissão da candidatura no SGA se inicia às 00h01 do dia 16 de julho de 2026 e se encerra às 23h59 do dia 31 de julho de 2026.",
     "16 de julho de 2026 a 31 de julho de 2026"),
    ("O período de inscrições será das 12:00 horas do dia 09 de outubro de 2026 às 23:59 horas do dia 18 de outubro de 2026.",
     "09 de outubro de 2026 a 18 de outubro de 2026"),
    ("2.4 Prazo de inscrição De 08:00 horas do dia 14/10/2026 até às23;59 horas do dia 20/10/2026. As inscrições serão realizadas online.",
     "14/10/2026 a 20/10/2026"),
    ("Período para inscrição: 18/09/2023, a partir das 8h, a 17/10/2023, até 18h (horário de Brasília).", "18/09/2023 a 17/10/2023"),
    ("As inscrições começam na terça-feira, dia 29 de setembro e segue até o dia 29 de outubro, pela plataforma Baru 2.0.",
     "29 de setembro a 29 de outubro"),
    ("2.4. A inscrição será rejeitada se o formulário for enviado após as 23h59min do dia 22 de outubro de 2026, observado o horário oficial.",
     "até 22 de outubro de 2026"),
    # o verbo e o nome da chamada entre a inscrição e a data
    ("As inscrições para os editais da Lei Paulo Gustavo foram prorrogadas até o dia 23 de novembro.", "até 23 de novembro"),
    ("As inscrições para o processo seletivo são gratuitas e estarão abertas de 21 de setembro de 2026 a 19 de outubro de 2026, pelo site.",
     "21 de setembro de 2026 a 19 de outubro de 2026"),
    ("As propostas poderão solicitar até R$ 1 milhão e devem ser enviadas até 30 de outubro, às 23h59.", "até 30 de outubro"),
    ("A proposta completa deverá ser submetida até 14 de janeiro de 2027, de acordo com as condições.", "até 14 de janeiro de 2027"),
    ("Estão abertas até 30 de outubro as inscrições para o Edital Não Incentivado 2026 do Instituto.", "até 30 de outubro"),
    ("I - Prazo de inscrição: da data de publicação deste regulamento até 28 de maio de 2026; II - Divulgação dos finalistas: 03 de junho.",
     "até 28 de maio de 2026"),
    ("As inscrições para o festival Canta Goiás foram prorrogadas até o dia 23 de novembro de 2026.", "até 23 de novembro de 2026"),
    ("Inscrições abertas para o Conta Cultura. De 21 de março a 20 de abril, exclusivamente via Correios, pelo Serviço Sedex.", "21 de março a 20 de abril"),
    # vários períodos da mesma inscrição: o fim é o do último
    ("As inscrições deverão ser feitas pelo site do FNS, em quatro períodos ao longo do ano: de 15 a 30 de abril, de 1º a 30 de junho, "
     "de 1º a 30 de agosto e de 1º a 30 de outubro de 2026.", "15 de abril a 30 de outubro de 2026"),
    ("INSCRIÇÕES NO SITE Cultura, esporte, FIA, Idoso, reciclagem: 11/05/2026 à 30/09/2026 PRONAS e PRONON: 11/05/2026 à 15/12/2026",
     "11/05/2026 a 15/12/2026"),
])
def test_a_frase_que_o_sistema_nao_lia_da_o_prazo(texto, prazo):
    assert _le(texto) == prazo


@pytest.mark.parametrize(("texto", "prazo"), [
    # ANATER: a data vem ANTES da etapa; lida ao contrário, dava a da oficina ou a do resultado
    ("CRONOGRAMA DAS ETAPAS DATAS ETAPA 30/06/2026 Publicação do Edital 003/2026 no Diário Oficial da União – DOU 03/07/2026 Data limite para impugnação "
     "do Edital 16/07/2026 Início do prazo para envio das propostas 22/07/2026 Oficina virtual de esclarecimento de dúvidas 31/07/2026 Encerramento do "
     "prazo para envio das propostas 28/08/2026 Divulgação do resultado da seleção", "até 31/07/2026"),
    # FAPEG: a data vem DEPOIS da etapa, e o cabeçalho só diz «DATAS»
    ("6. CRONOGRAMA DATAS Publicação da Chamada no DOE na página eletrônica da FAPEG. 25/06/2026 Prazo limite para impugnação do Edital 16/07/2026 "
     "Limite para Inscrições na plataforma SPARKX FAPEG De 25/06/2026 até 11/08/2026 às 17h 1ª ETAPA: ENQUADRAMENTO Divulgação do resultado preliminar "
     "A partir de 14/08/2026", "25/06/2026 a 11/08/2026"),
    # Pirenópolis: a célula termina em ponto
    ("Descrição da Etapa: Datas: Publicação do Edital de Chamamento Público. 16/09/2025 Envio das propostas pelas OSCs (mínimo 30 dias). De 17/09/2025 a "
     "17/10/2025 Etapa competitiva de avaliação das propostas pela Comissão de Seleção. 20/10/2025 a 23/10/2025", "17/09/2025 a 17/10/2025"),
    # Goiânia (COMPIR): o cabeçalho «DATAS» colado na primeira data
    ("5 – DAS DATAS 01/10/2025 Lançamento do Edital da convocação de entidades 06/10/2025 a 13/10/2025 Inscrição de Candidaturas junto à SEMASDH "
     "14/10/2025 a 17/10/2025 Avaliação das candidaturas pela Comissão", "06/10/2025 a 13/10/2025"),
    # Funbio: a lista com marcadores, cada um começando pela data
    ("Timeline • 10 de setembro de 2026 Início do Período de Submissão de Propostas • 9 de outubro de 2026 1ª Reunião de Esclarecimento de Dúvidas "
     "• 9 de novembro de 2026 Data limite para submissão de propostas • 4 de novembro de 2026 3ª Reunião de Esclarecimento de Dúvidas",
     "até 9 de novembro de 2026"),
    ("30 de junho de 2026 – Encerramento das inscrições; 15 de julho de 2026 – Divulgação dos habilitados; 1º de agosto de 2026 – Pagamento",
     "até 30 de junho de 2026"),
])
def test_na_tabela_a_data_e_a_da_linha_da_inscricao(texto, prazo):
    assert _le(texto) == prazo


@pytest.mark.parametrize("texto", [
    "Período de avaliação das propostas recebidas: Até 13/10/2024. Divulgação das propostas selecionadas: 20/10/2024.",
    "Análise documental dos projetos inscritos: fase eliminatória 20/10/2026 a 26/10/2026.",
    "Publicação da lista final de inscrições deferidas em 13/10/2026.",
    "O resultado das propostas será divulgado até 3 de fevereiro de 2026.",
    "Envio do comprovante de submissão da proposta no Salic: até 18h do dia 15/07/2026.",
    "As propostas selecionadas devem ser apresentadas até 10/12/2026 ao comitê.",
    "O prazo para apresentação das contrarrazões vai até 10/10/2026.",
    "O projeto é encaminhado pelo Executivo ao Congresso até 31 de agosto de 2026.",
    "As inscrições serão abertas em 10/10/2026.",
    "A abertura das inscrições será no dia 10/10/2026.",
    "As inscrições iniciam em 14 de julho de 2026.",
    "Os projetos devem ter sido realizados entre 1º de janeiro de 2021 e 1º de outubro de 2026.",
    "Prazo de vigência do credenciamento: até 31/12/2030.",
    "O encontro com os inscritos acontece nos dias 12 e 13 de maio de 2026.",
    "Prazo de inscrição: 10/10/2026 até o preenchimento das vagas.",
    "Prazo: Apresentação de Emendas a projeto terminativo em Comissão (Art. 122). De 05/05/2026 a 11/05/2026. Perante a CAE.",
])
def test_a_data_de_outra_etapa_nao_e_o_prazo(texto):
    assert _le(texto) is None


def test_na_tabela_sem_direcao_conhecida_a_resposta_e_nenhuma():
    """A mesma linha pode dar a data de antes ou a de depois: sem cabeçalho que diga, a leitura não escolhe."""
    tabela = "10/08/2026 Limite do envio das propostas 20/08/2026 Julgamento 30/08/2026 Assinatura do termo 10/09/2026"
    assert _le(tabela) is None
    assert _le("ETAPA DATA Lançamento do edital " + tabela) == "até 20/08/2026"
    assert _le("DATA ETAPA " + tabela) == "até 10/08/2026"
    # a etapa sozinha não diz se a data é o começo ou o fim
    assert _le("ETAPA DATA Lançamento do edital " + tabela.replace("Limite do envio", "Envio")) is None


@pytest.mark.parametrize(("texto", "prazo"), [
    ("Período de recebimento de propostas: De 16/07 a 13/08/2024 (até 23h59min – horário de Brasília). – Prorrogado até 03/09/2024 • Período de avaliação "
     "das propostas recebidas: Até 13/10/2024", "16/07 a 03/09/2024"),
    ("Encerramento das inscrições 17/08/2026. Fica prorrogado: Encerramento das inscrições prorrogadas para 31/08/2026", "até 31/08/2026"),
    ("As inscrições vão de 3/12/2025 a 5/1/2026 - PRORROGADO ATÉ 28/02/2026 - pelo site.", "3/12/2025 a 28/02/2026"),
    # a prorrogação sem o ano recebe o do prazo antigo; em janeiro, o seguinte
    ("Inscrições De 17/06/2026 até 15/07/2026 Atualizado em 15/07/2026: Inscrições prorrogadas até 27/07", "até 27/07/2026"),
    ("As inscrições vão até 20 de dezembro de 2026. As inscrições foram prorrogadas até 15 de janeiro.", "até 15 de janeiro de 2027"),
])
def test_a_prorrogacao_vence_o_prazo_antigo(texto, prazo):
    assert _le(texto) == prazo


def test_o_que_a_errata_riscou_nao_conta():
    velho = "9.3 O prazo para a submissão da candidatura no SGA se inicia às 00h01 do dia 04 de fevereiro de 2026 e se encerra às 23h59 do dia 20 de fevereiro de 2026."
    novo = velho.replace("04 de fevereiro", "07 de fevereiro").replace("20 de fevereiro", "02 de março")
    assert _le(f"Onde se lê: “{velho}” Leia-se: “{novo}”") == "07 de fevereiro de 2026 a 02 de março de 2026"
    assert _le(f"{velho} {novo}") is None                     # sem a errata, são dois prazos: não se escolhe aqui


def test_a_pagina_com_varios_editais_nao_da_o_prazo_de_um_deles():
    pagina = ("Whirlpool: as organizações podem se inscrever até o dia 31 de julho. Fundo Casa: as inscrições seguem abertas até o dia 22 de julho. "
              "Glocal: as inscrições estão abertas até o dia 30 de junho.")
    assert _le(pagina) is None and len(D.prazos(pagina)) == 3
    assert _le("Inscrições até 09/11/2026. As propostas deverão ser enviadas até o dia 09 de novembro de 2026.") is not None      # o mesmo, dito duas vezes


@pytest.mark.parametrize(("texto", "certo", "errado"), [
    # o resultado, a portaria citada e o período das obras vinham no lugar do prazo
    ("As inscrições estão abertas de 1º a 20 de dezembro de 2025. Para submeter seu projeto, basta acessar o formulário de inscrição e estar dentro dos "
     "critérios exigidos, conforme o documento oficial. O resultado será divulgado até 3 de fevereiro de 2026.", "2025-12-20", "2026-02-03"),
    ("Cada participante poderá inscrever apenas uma proposta. As propostas devem estar relacionadas a trabalhos realizados, lançados ou estreados entre 1º de "
     "janeiro de 2021 e 1º de outubro de 2026. As inscrições são gratuitas e devem ser realizadas até 16 de outubro de 2026.", "2026-10-16", "2026-10-01"),
    ("As inscrições podem ser feitas até o dia 31 de outubro de 2026 e o resultado preliminar será divulgado até 13 de novembro de 2026.", "2026-10-31", "2026-11-13"),
])
def test_a_certidao_traz_a_data_da_inscricao_e_nao_a_da_etapa_vizinha(texto, certo, errado):
    _, _, fim = auditoria.ler_prazo(_certidao(texto)["valor"], False, None, date(2025, 12, 1))
    assert fim.isoformat() == certo != errado


def test_so_o_comeco_da_lugar_ao_fim_que_o_edital_diz():
    v = _certidao("As propostas podem ser enviadas a partir de 13 de março de 2024, até as 23:59 horas (horário de Brasília) de 07 de maio de 2024.")["valor"]
    assert auditoria.ler_prazo(v, False, None, date(2024, 4, 1))[1:] == (date(2024, 3, 13), date(2024, 5, 7))


def test_quando_as_duas_leituras_concordam_fica_a_que_diz_mais():
    assert _certidao("Inscrições dos projetos\n24/07/2026\n30/07/2026\nResultado\npreliminar\n03/08/2026")["valor"] == "24/07/2026 30/07/2026"
    # o começo das inscrições, que a leitura de antes perdia: é dele que sai a previsão da próxima abertura (R57)
    v = _certidao("As inscrições estarão abertas do dia 26/10/2026 até o dia 20/11/2026, no site.")["valor"]
    assert auditoria.ler_prazo(v, False, None, date(2026, 11, 1)) == ("aberta", date(2026, 10, 26), date(2026, 11, 20))


def test_o_continuo_continua_continuo_salvo_o_que_diz_ate_quando():
    """R70: o contínuo sem fim é aberto; o que diz o fim, fecha nele."""
    sem_fim = ("As propostas são recebidas em fluxo contínuo. O envio das propostas do primeiro ciclo se inicia às 8h do dia 22/04/2026 e se encerra às "
               "23h59 do dia 30/05/2026.")
    v = _certidao(sem_fim)["valor"]
    assert _le(sem_fim) and auditoria.ler_prazo(v, False, None, date(2026, 12, 25)) == ("aberta", None, None)
    for com_fim in ("Prazo para submissão: Fluxo contínuo até 30/06/2028. Contato para dúvidas no site.",
                    "O edital é de fluxo contínuo: as propostas poderão solicitar até R$ 1 milhão e devem ser enviadas até as 18h do dia 30/06/2028."):
        v = _certidao(com_fim)["valor"]
        assert auditoria.ler_prazo(v, False, None, date(2026, 12, 25)) == ("aberta", None, date(2028, 6, 30))


def test_enquanto_houver_recursos_e_aberto_e_com_data_vale_a_data():
    frase = "As inscrições permanecem abertas enquanto houver disponibilidade de recursos"
    v = _certidao(frase)["valor"]
    assert auditoria.conferir_certidao(ITEM, v) is None and auditoria.ler_prazo(v, False, None, date(2026, 12, 25)) == ("aberta", None, None)
    v = "inscrições até 10/10, enquanto houver recursos"
    assert auditoria.ler_prazo(v, False, date(2026, 9, 1), date(2026, 12, 25)) == ("encerrada", None, date(2026, 10, 10))


def test_a_prova_e_o_texto_da_pagina_da_data():
    capa = "EDITAL Nº 1/2026\nSeleção de projetos"
    texto = "4. INSCRIÇÕES\nAs inscrições estarão abertas de 26/10/2026, às 8h, até as 18h do dia 20/11/2026,\nno site do órgão."
    valor, trecho, pagina = D.prazo([(1, capa), (7, texto), (8, "Anexo I")])
    assert (valor, pagina) == ("26/10/2026 a 20/11/2026", 7) and trecho in texto and "20/11/2026" in trecho
    c = _certidao(capa, "O período de inscrições será das 12:00 horas do dia 09 de outubro\nde 2026 às 23:59 horas do dia 18 de\noutubro de 2026, no site.")
    assert (c["valor"], c["pagina"]) == ("09 de outubro de 2026 a 18 de outubro de 2026", 2)
    assert "18 de outubro de 2026" in c["trecho"] and "\n" not in c["trecho"]


def test_a_data_que_nao_existe_nao_vira_certidao():
    """A régua da conferência vale já na leitura: a certidão que ela recusaria voltava a ser gravada a cada passagem."""
    texto = "As inscrições vão até 29/02/2026, às 18h."
    assert _certidao(texto) is None and extrair([texto], [ITEM]) == {}


def test_o_interceptador_le_as_datas_pela_mesma_regua():
    texto = ("Inscrições abertas. O resultado das inscrições sai entre 01/12/2026 a 05/12/2026.\nAs inscrições serão recebidas de 26/10/2026, às 8h, até as 18h do dia "
             "20/11/2026, no site.")
    r = extrair(["capa", texto], [ITEM])[ITEM]
    assert (r["valor"], r["pagina"]) == ("26/10/2026 a 20/11/2026", 2) and r["trecho"] in texto


@pytest.mark.parametrize(("periodo", "lido_em", "comeco", "fim"), [
    ("1º de fevereiro a 31 de outubro", date(2026, 12, 10), date(2026, 2, 1), date(2026, 10, 31)),      # saía aberto até 1º/02/2027
    ("20 de dezembro a 30 de janeiro", date(2026, 3, 10), date(2025, 12, 20), date(2026, 1, 30)),
    ("30/11 a 28/02", date(2026, 12, 10), date(2026, 11, 30), date(2027, 2, 28)),
])
def test_no_periodo_sem_ano_o_comeco_nao_passa_do_fim(periodo, lido_em, comeco, fim):
    assert N.datas(periodo, lido_em) == [comeco, fim]


def test_so_o_periodo_sem_ano_tem_o_ano_acertado():
    # duas datas soltas não são um período, e o ano que o texto escreve não muda
    assert N.datas("Resultado em 15 de novembro; inscrições até 31 de outubro", date(2026, 12, 10)) == [date(2026, 11, 15), date(2026, 10, 31)]
    assert N.datas("20/12/2026 a 30/01/2026", date(2026, 3, 1)) == [date(2026, 12, 20), date(2026, 1, 30)]


@pytest.mark.parametrize("texto", [
    "10/10/2026 a 20/10/2026 Fulano de Tal " * 6000,          # a escala de férias do diário: milhares de datas seguidas
    "• 10/10/2026 Envio das propostas " * 5000,
    "( a" * 60000,
    "10/10/2026 – " + "." * 150000,
    "propostas devem ser " * 15000 + "enviadas até 10/10/2026",
])
def test_o_texto_grande_nao_prende_a_leitura(texto):
    ha = time.monotonic()
    D.prazo([(1, texto)])
    assert time.monotonic() - ha < 25                         # mede-se em 1 a 4 s; sem o limite da tabela, passava de minutos
