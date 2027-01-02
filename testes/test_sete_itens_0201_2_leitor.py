"""02/01/2027 (revisão do item 2 e do item 7 do parecer dos motores): o leitor de prazo, as frases que a primeira versão errava.

O objeto do edital («celebração de termo», «execução de serviço», «premiação») era lido como outra etapa, e o chamamento a OSC perdia o prazo; e o
relatório final e o fim dos projetos passavam por prazo de inscrição."""
from datetime import date

import pytest

from eldorado.motores.leitura.prazo_vigente import prazo_vigente

HOJE, FIM = date(2027, 1, 2), date(2027, 1, 31)


@pytest.mark.parametrize("texto", [
    "Chamamento Público para celebração de termo de colaboração com OSC. Prazo para entrega da documentação: até 31/01/2027.",
    "OBJETO: celebração de termo de fomento. Entrega dos envelopes: até 31/01/2027 às 17h.",
    "Chamamento público para seleção de OSC para execução de serviço socioassistencial. Recebimento dos envelopes até 31/01/2027.",
    "A Secretaria publicou o edital de chamamento público. Os interessados têm até 31/01/2027 para participar.",
    "Edital de premiação cultural: prazo até 31/01/2027",
    "As OSCs interessadas em assumir a execução do projeto devem submeter suas propostas até o dia 31 de janeiro de 2027.",
    # a mesma família, com outras palavras
    "Seleção de entidade para execução de ações de acolhimento. Prazo: 31/01/2027",
    "Edital para oficinas de teatro nas escolas. Prazo até 31/01/2027",
    "Chamada para eventos comunitários: envio de projetos até 31/01/2027",
    "Foi divulgado o edital de fomento. As entidades têm até 31/01/2027 para enviar suas propostas.",
    "Edital publicado no Diário Oficial. O prazo termina em 31/01/2027.",
    "Propostas para execução em 2027 podem ser cadastradas até 31/01/2027",
    "Celebração de acordo de cooperação com associações. Recebimento da documentação: até 31/01/2027",
    "Quem quer apresentar palestras e oficinas poderá submeter propostas até 31/01/2027",
    "O edital destina recurso financeiro a projetos sociais. Prazo até 31/01/2027",
    "Os projetos passarão por avaliação técnica. Prazo para participar: até 31/01/2027",
    "Entrega das propostas para execução do serviço: até 31/01/2027",
    "Os projetos aprovados terão apoio técnico. Prazo para participar: até 31/01/2027", "Realizado em parceria com um instituto, o programa receberá propostas até 31/01/2027",
    "Edital para repasse de recursos do fundo do idoso. Prazo: até 31/01/2027",
    "Conheça a premiação, o regulamento e as inscrições, que seguem abertas até 31/01/2027"])
def test_o_objeto_do_edital_nao_e_outra_etapa(texto):
    assert prazo_vigente(texto, HOJE) == FIM


@pytest.mark.parametrize("texto", [
    "Celebração do termo de fomento: até 31/01/2027", "Execução do projeto: até 31/01/2027", "Execução de projetos: até 31/01/2027",
    "Período de execução do projeto contemplado: até 31/01/2027", "Prazo de execução do serviço: até 31/01/2027", "Premiação: até 31/01/2027",
    "Edital de fomento. Execução dos projetos: prazo até 31/01/2027", "Oficinas de elaboração até 31/01/2027", "Assinatura do termo de colaboração: até 31/01/2027",
    "A Secretaria vai publicar o edital até 31/01/2027", "O edital será publicado até 31/01/2027", "Publicação do edital: até 31/01/2027",
    "Recurso. Prazo: até 31/01/2027", "Caberá recurso contra o resultado. O prazo é até 31/01/2027",
    "As organizações selecionadas devem enviar os documentos até 31/01/2027", "As propostas selecionadas serão submetidas à diretoria até 31/01/2027",
    "As selecionadas têm até 31/01/2027 para enviar o plano", "Resultado preliminar. As entidades têm até 31/01/2027 para apresentar recurso.",
    "Os recursos deverão ser interpostos até 31/01/2027", "Os vencedores devem enviar os documentos até 31/01/2027", "Entrega dos documentos de habilitação dos aprovados: 31/01/2027",
    "Convocação dos aprovados: até 31/01/2027", "Chamamento para execução de serviço até 31/01/2027"])
def test_a_execucao_a_celebracao_e_a_premiacao_que_rotulam_a_data_continuam_fora(texto):
    assert prazo_vigente(texto, HOJE) is None


@pytest.mark.parametrize("texto", [
    "As inscrições são gratuitas, online e podem ser realizadas entre 2 de janeiro e 31 de janeiro de 2027.",
    "As inscrições são gratuitas, abertas a todos, e devem ser realizadas até 31 de janeiro de 2027.",
    "As inscrições, gratuitas, devem ser realizadas neste site até 31 de janeiro de 2027.",
    "A inscrição, para ter validade, deverá ser realizada dentro do período de 03/01/2027 a 31/01/2027",
    "As inscrições para a segunda edição do prêmio, que acontecerá em 2028, já estão abertas, e podem ser realizadas pelo site até 31/01/2027",
    "As inscrições para o evento, gratuitas, devem ser realizadas até 31/01/2027", "O credenciamento, sem custo, deve ser realizado até 31/01/2027",
    "As candidaturas, sem custo, poderão ser realizadas pelo formulário até 31/01/2027",
    "As inscrições são feitas pela internet, com login, e serão realizadas até 31/01/2027",
    "A primeira fase, com envio inicial das propostas, será realizada entre 9 de janeiro e 31 de janeiro de 2027"])
def test_a_inscricao_que_e_realizada_depois_da_virgula(texto):
    assert prazo_vigente(texto, HOJE) == FIM


@pytest.mark.parametrize("texto", [
    "Inscrições para a feira, gratuita, a ser realizado o encontro até 31/01/2027", "As inscrições valem para o festival, realizado até 31/01/2027",
    "Inscrições pelo site, e a feira será realizada até 31/01/2027", "Inscrições gratuitas, com aulas realizadas até 31/01/2027",
    "As inscrições são gratuitas, e o encontro será realizado de 20/01/2027 a 31/01/2027", "As inscrições já acabaram, e a seleção será realizada até 31/01/2027",
    "Inscrições encerradas, com resultado até 31/01/2027", "As inscrições são online, e os selecionados serão anunciados até 31/01/2027"])
def test_outra_coisa_realizada_depois_da_virgula_continua_fora(texto):
    assert prazo_vigente(texto, HOJE) is None


@pytest.mark.parametrize("texto", [
    "01/12/2026\nPublicação do edital\n20/12/2026\nInscrições\n15/02/2027\nResultado final",
    "Data\nEtapa\n01/12/2026\nPublicação do edital\n20/12/2026\nInscrições\n15/02/2027\nResultado final\n01/03/2027\nRecurso",
    "Cronograma\n01/12/2026\nLançamento\n05/12/2026\nPublicação do edital\n20/12/2026\nFim das inscrições\n15/02/2027\nResultado",
    "01/12/2026\nPublicação do edital\n10/12/2026 a 20/12/2026\nPeríodo de inscrição\n15/02/2027\nAnálise das propostas\n01/03/2027\nResultado",
    # empate: começa e acaba por etapa; ninguém sabe de quem é a data
    "Impugnação\n01/12/2026\nPublicação do edital\n20/12/2026\nInscrições\n15/02/2027\nResultado final"])
def test_o_cronograma_com_a_data_antes_nao_da_a_data_do_resultado(texto):
    assert prazo_vigente(texto, HOJE) is None


@pytest.mark.parametrize("texto", [
    "Publicação do edital\n10/12/2026\nImpugnação\n15/12/2026\nInscrições\n31/01/2027\nResultado\n10/02/2027",
    "Cronograma\nPublicação do edital\n10/12/2026\nInscrições\n31/01/2027\nResultado\nA definir",
    "Etapa\nData\nPublicação do edital\n10/12/2026\nEntrega dos envelopes\n31/01/2027\nResultado\n10/02/2027\nAssinatura do termo\n01/03/2027"])
def test_o_cronograma_com_a_etapa_em_cima_continua_lido(texto):
    assert prazo_vigente(texto, HOJE) == FIM


@pytest.mark.parametrize("texto", [
    "Período de inscrições 05 de janeiro de 2027 (terça-feira) a 31 de janeiro de 2027",
    "Inscrições: 05/01/2027 (terça) a 31/01/2027 (domingo)", "Inscrições: 05/01/2027 (ter) a 31/01/2027 (dom)",
    "Inscrições de 05/01/2027, terça-feira, até domingo, 31/01/2027",
    "Período de inscrições: 05/01/2027, às 9h (horário de Brasília), a 31/01/2027, às 18h (horário de Brasília)",
    "Inscrições no período de 00h (horário de Brasília) de 5 de janeiro de 2027 às 23h59 (horário de Brasília) de 31 de janeiro de 2027",
    "O período para recebimento de propostas terá início dia 05/01/2027 com término no dia 31/01/2027",
    "Inscrições: inicial: 05/01/2027 às 08h00 (horário de Brasília) - final: 31/01/2027 às 16h00"])
def test_o_dia_da_semana_e_o_horario_nao_partem_o_periodo(texto):
    assert prazo_vigente(texto, HOJE) == FIM


@pytest.mark.parametrize("texto", [
    "Inscrições abertas até 31/01/2027.\nEntrega do relatório final: até 30/11/2027.", "As inscrições vão até 31/01/2027. Os projetos terminam até 20/12/2027.",
    "Inscrições até 31/01/2027\nPrestação de contas: até 30/11/2027", "Inscrições até 31/01/2027\nEncerramento dos projetos\n30/11/2027",
    "Inscrições até 31/01/2027, e os projetos devem ser concluídos até 30/11/2027", "Inscrições até 31/01/2027. Término das atividades: 30/11/2027.",
    "Inscrições até 31/01/2027. As ações apoiadas deverão ser finalizadas até 30/11/2027.", "Inscrições até 31/01/2027. Envio do relatório de atividades até 30/11/2027",
    "Inscrições até 31/01/2027. A entrega dos documentos da prestação de contas vai até 30/11/2027", "Applications due January 31, 2027. Final report due by November 30, 2027.",
    "Applications due January 31, 2027. Submit your annual report by November 30, 2027."])
def test_o_relatorio_a_prestacao_de_contas_e_o_fim_do_projeto_nao_sao_inscricao(texto):
    assert prazo_vigente(texto, HOJE) == FIM
    assert prazo_vigente(texto, date(2027, 4, 2)) is None                        # a inscrição já fechou: a data do projeto não a reabre


@pytest.mark.parametrize("texto", [
    "Entrega da documentação até 31/01/2027", "Entrega dos envelopes\n31/01/2027", "Entrega das propostas até 31/01/2027", "Os projetos devem ser enviados até 31/01/2027",
    "O prazo para apresentar projetos termina em 31/01/2027", "O recebimento de projetos se encerra em 31/01/2027", "Envio do formulário até 31/01/2027",
    "As inscrições de projetos terminam em 31/01/2027", "O encerramento das inscrições será em 31/01/2027, limite final",
    "É preciso anexar o relatório de atividades da entidade. Prazo até 31/01/2027"])
def test_a_entrega_da_proposta_continua_a_ser_o_prazo(texto):
    assert prazo_vigente(texto, HOJE) == FIM


def test_a_tabela_e_a_linha_enormes_continuam_rapidas():
    import time
    for t in ("01/12/2026\nInscrições\n" * 9000, "os projetos sociais apoiados " * 7000 + " até 31/01/2027", "as propostas para execução " * 7000,
              "31/01/2027 (terça-feira) às 9h " * 6000, "entrega da " * 18000):
        inicio = time.process_time()
        prazo_vigente(t, HOJE)
        assert time.process_time() - inicio < 15
