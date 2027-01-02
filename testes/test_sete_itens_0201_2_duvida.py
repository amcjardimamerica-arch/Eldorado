"""02/01/2027 (terceira revisão do item 2 do parecer dos motores): a rede de segurança do leitor de prazo.

Três revisões acharam frases novas que o leitor recusava e a versão anterior aceitava. Remendar frase por frase não acaba: a pergunta do exige_prazo
passa a ter três respostas (o prazo lido, o prazo duvidoso e nenhum), e a página duvidosa entra com a marca «prazo a conferir», sem data de fim."""
import json
import time
from datetime import date, timedelta

import pytest
import test_sete_itens_0201_2 as base
from test_sete_itens_0201_2 import FORA, HOJE, LISTA, PAG, _pagina, _site, acionar, hoje  # noqa: F401

from eldorado.motores.leitura.prazo_vigente import leitura_ampla, prazo_duvidoso, prazo_vigente

FIM = date(2027, 1, 31)

# todas as frases das revisões que a versão anterior (648a355a2c) aceitava
ACEITAS = [
    # a primeira revisão
    "Chamamento Público para celebração de termo de colaboração com OSC. Prazo para entrega da documentação: até 31/01/2027.",
    "OBJETO: celebração de termo de fomento. Entrega dos envelopes: até 31/01/2027 às 17h.",
    "Chamamento público para seleção de OSC para execução de serviço socioassistencial. Recebimento dos envelopes até 31/01/2027.",
    "A Secretaria publicou o edital de chamamento público. Os interessados têm até 31/01/2027 para participar.",
    "Edital de premiação cultural: prazo até 31/01/2027",
    "As OSCs interessadas em assumir a execução do projeto devem submeter suas propostas até o dia 31 de janeiro de 2027.",
    "As inscrições são gratuitas, online e podem ser realizadas entre 2 de janeiro e 31 de janeiro de 2027.",
    "As inscrições são gratuitas, abertas a todos, e devem ser realizadas até 31 de janeiro de 2027.",
    "As inscrições, gratuitas, devem ser realizadas neste site até 31 de janeiro de 2027.",
    "Período de inscrições 05 de janeiro de 2027 (terça-feira) a 31 de janeiro de 2027",
    # a segunda
    "Serão selecionados 20 projetos. Prazo: 31/01/2027.", "Serão selecionadas 10 organizações da sociedade civil. As interessadas têm até 31/01/2027.",
    "Cada projeto selecionado receberá até R$ 50 mil. Prazo: 31/01/2027", "Serão selecionados até 20 projetos, que devem ser inscritos até 31/01/2027.",
    "Podem participar projetos executados por OSCs. Prazo até 31/01/2027.", "Os projetos devem ser realizados em Goiás. Prazo: 31/01/2027.",
    "Projetos com foco em resultados sociais. Prazo: 31/01/2027", "O Instituto apoia eventos e oficinas. O edital fica aberto até 31/01/2027.",
    "Dúvidas e esclarecimentos pelo e-mail contato@x.org. Prazo: 31/01/2027", "Grants support events and workshops. Deadline: January 31, 2027",
    "A oficina de capoeira paga o transporte. O chamamento fica aberto até 31/01/2027", "Editais abertos publicados por cinco órgãos. O próximo prazo fecha em 31/01/2027",
    "As inscrições iniciam no dia 05/01/2027 e finalizam no dia 31/01/2027.", "Inscrições iniciando em 05/01/2027 e finalizando em 31/01/2027",
    "Recebimento das inscrições iniciando no dia 07 de janeiro de 2027 e finalizando no dia 31 de janeiro de 2027",
    "Abertura das inscrições na plataforma | 38 dias | 10.01.2027 | 31.01.2027",
    "Os projetos deverão ser concluídos em 12 meses. Prazo para envio: 31/01/2027.",
    "Os projetos deverão ser concluídos em 12 meses e as propostas enviadas até 31/01/2027.",
    "As atividades devem ser concluídas em 12 meses e os projetos podem ser inscritos até 31/01/2027.",
    "Inscrições de projetos, atividades e ações terminam em 31/01/2027.",
    # a terceira
    "A proposta deverá ser devidamente cadastrada e enviada para análise até as 23h59 do dia 31 de janeiro de 2027.",
    "Envie sua proposta para análise até 31/01/2027", "O projeto deverá ser encaminhado para análise até 31/01/2027.",
    "As propostas serão recebidas para análise até 31/01/2027.", "O projeto, com sua documentação, deverá ser enviado para avaliação até 31/01/2027",
    "Prazo final de inscrição.....31/01/2027\nResultado.....15/02/2027", "Inscrições...........................31/01/2027",
    "Prazo final para envio das propostas…31/01/2027", "Inscrições até.31/01/2027", "Prazo de inscrição: das 9h.05/01/2027 às 18h.31/01/2027",
    "Chamada de patrocínio a eventos aberta até 31/01/2027.", "Solicitações de patrocínio para eventos devem ser feitas até 31/01/2027.",
    "Os eventos devem ser cadastrados na plataforma até 31/01/2027.", "Fundação recebe propostas de oficinas, seminários e congressos até 31/01/2027.",
    "As entidades podem aderir ao edital de premiação até 31/01/2027", "Para participar da avaliação, envie o projeto até 31/01/2027",
    "O edital, publicado hoje, recebe projetos até 31/01/2027.", "Entidades selecionadas em anos anteriores podem participar até 31/01/2027",
    "Prazo para apresentação de projetos a serem executados em 2027: 31/01/2027",
    "As propostas da rodada 1, que incluem uma verificação de elegibilidade, devem ser enviadas até 31/01/2027.",
    "Registration deadlines: • 15 January 2027 for films completed in 2025. • 31 January 2027 for films completed in 2026",
    "As inscrições estão abertas. A inscrição é paga: R$ 90 por conto até 15/01/2027 e R$ 100 de 16/01/2027 a 31/01/2027.",
    "Período de inscrição no site: Cultura: 05/01/2027 a 20/01/2027 PRONAS e PRONON: 05/01/2027 a 31/01/2027",
    # a mesma família, das 127 linhas boas da terceira
    "Mande a sua ideia até 31/01/2027.", "Secretaria publica edital do Fundo do Idoso; inscrições seguem até 31/01/2027",
    "Resultado do edital passado já saiu, e o novo edital recebe inscrições até 31/01/2027.", "Prêmio seleciona projetos executados por OSCs até 31/01/2027.",
    "Empresa abre seleção de projetos para patrocínio até 31/01/2027.", "Pedidos de apoio a eventos: até 31/01/2027.",
    "Vigência da chamada: até 31/01/2027. Inscrições pelo site.", "Recebimento dos envelopes e sessão pública até 31/01/2027 às 9h",
    "Data limite para recebimento e abertura dos envelopes: 31/01/2027", "Inscrição e avaliação das propostas até 31/01/2027", "Inscrições e divulgação: 31/01/2027",
    "Os interessados em obter esclarecimentos e inscrever projetos têm até 31/01/2027", "Os projetos devem ser inscritos pelo sistema de avaliação até 31/01/2027",
    "Podem concorrer projetos selecionados em outros editais até 31/01/2027, último dia de inscrição.", "Inscrições online, resultado em fevereiro: até 31/01/2027",
    "As inscrições serão realizadas mediante publicação deste edital até 31/01/2027", "Os projetos aprovados em 2026 podem se inscrever de novo até 31/01/2027",
    "Inscrições abertas! Resultado em março. Até 31/01/2027.", "Recebimento de projetos para execução em 2027: até 31/01/2027", "Prazo de publicidade do edital e recebimento de propostas: 31/01/2027",
    "Apresentação de propostas para celebração de parceria até 31/01/2027", "Projetos para realização de eventos: inscrições até 31/01/2027."]


@pytest.mark.parametrize("texto", ACEITAS)
def test_nenhuma_frase_que_a_versao_anterior_aceitava_e_recusada(texto):
    lido = prazo_vigente(texto, HOJE)
    assert lido == FIM or lido is None and prazo_duvidoso(texto, HOJE), texto


@pytest.mark.parametrize("texto", [
    "As propostas devem ser enviadas até o dia 31 de janeiro. O resultado da seleção será divulgado até 20 de março de 2027.",
    "Inscrições até 31/01. Resultado: 20/03/2027", "As inscrições vão até 31 de janeiro. O resultado sai até 20/03/2027.",
    "Inscrições até o dia 31/01, com resultado em 20/03/2027",
    "A proposta deverá ser devidamente cadastrada e enviada para análise até as 23h59 do dia 31 de janeiro de 2027.",
    "Envie sua proposta para análise até 31/01/2027", "O projeto deverá ser encaminhado para análise até 31/01/2027.",
    "As propostas serão recebidas para análise até 31/01/2027.", "O projeto, com sua documentação, deverá ser enviado para avaliação até 31/01/2027",
    "Prazo final de inscrição.....31/01/2027\nResultado.....15/02/2027", "Inscrições...........................31/01/2027",
    "Prazo final para envio das propostas…31/01/2027", "Inscrições até.31/01/2027", "Prazo de inscrição: das 9h.05/01/2027 às 18h.31/01/2027",
    "Registration deadlines: • 15 January 2027 for films completed in 2025. • 31 January 2027 for films completed in 2026",
    "As inscrições estão abertas. A inscrição é paga: R$ 90 por conto até 15/01/2027 e R$ 100 de 16/01/2027 a 31/01/2027.",
    "Período de inscrição no site: Cultura: 05/01/2027 a 20/01/2027 PRONAS e PRONON: 05/01/2027 a 31/01/2027",
    # formas reais das certidões, com a data trocada
    "Registration deadlines: • 9 January 2027 for films completed between 1st October and 31 December 2025. • 31 January 2027 for films completed in 2026",
    "Plataforma XX Até as 17h do dia 31/01/20271 Previsão do resultado preliminar A partir de 21/03/2027",
    "O apoio vale para projetos realizados durante o ano de 2026 ... Inscrições até 18h do dia 31 de janeiro de 2027",
    "Fundo realiza inscrições de projetos sociais até 31 de janeiro DATA • 24/01/2027 à 31/01/2027"])
def test_as_frases_que_o_leitor_passa_a_ler(texto):
    assert prazo_vigente(texto, HOJE) == FIM


def test_a_inscricao_sem_ano_toma_o_da_data_que_vem_depois_na_linha():
    for texto in ("Inscrições até 31 de janeiro. Atualizado em 02/01/2027", "Edital prorroga inscrições até 31 de janeiro 05/12/2026 15:40",
                  "Inscrições seguem até 31/01 20 de dezembro de 2026"):
        assert prazo_vigente(texto, HOJE) == FIM, texto
    assert prazo_vigente("Inscrições até 10 de dezembro. Atualizado em 02/01/2027", HOJE) is None
    assert prazo_vigente("Inscrições até 31 de janeiro. Publicado em 20/12/2025", HOJE) is None
    assert prazo_vigente("Inscrições até 31/01", HOJE, publicado="2027-01-02") == FIM
    assert prazo_vigente("Inscrições até 10 de dezembro. Resultado: 20/01/2027", HOJE) is None


@pytest.mark.parametrize("texto", [
    "Inscrições até 10/12/2026\nO festival acaba em 31/01/2027", "Inscrições até 10/12/2026\nA feira começa em 20/01/2027 e termina em 31/01/2027",
    "Inscrições até 10/12/2026.\nAs propostas serão abertas em 31/01/2027.", "Inscrições até 10/12/2026.\nAs propostas serão julgadas em 31/01/2027.",
    "Applications closed on December 10, 2026\nProposals will be opened on January 31, 2027", "Inscrições gratuitas. O curso termina em 31/01/2027",
    "Inscrições: de 01/12/2026 a 10/12/2026\nAs propostas vencedoras serão conhecidas em 31/01/2027", "A exposição finaliza em 31/01/2027",
    "Prazo de inscrição: 10/12/2026\nAs candidaturas aprovadas serão conhecidas em 31/01/2027", "Mandato termina em 31/01/2027",
    "Inscrições: aulas: 05/12/2026 a 10/12/2026 Festival: 20/01/2027 a 31/01/2027"])
def test_o_evento_que_acaba_e_a_proposta_julgada_nao_sao_inscricao(texto):
    assert prazo_vigente(texto, HOJE) is None and not prazo_duvidoso(texto, HOJE)


@pytest.mark.parametrize("texto", [
    "As inscrições do festival terminam em 31/01/2027", "As inscrições para o curso acabam em 31/01/2027", "Inscrições abertas. Termina em 31/01/2027",
    "O prazo da feira acaba em 31/01/2027"])
def test_a_inscricao_do_evento_que_termina_continua_lida(texto):
    assert prazo_vigente(texto, HOJE) == FIM


# ------------------------------------------------------------------ o que continua sem prazo
@pytest.mark.parametrize("texto", [
    "Resultado final até 31/01/2027", "O resultado será divulgado até 31/01/2027", "Resultado preliminar das inscrições até 31/01/2027",
    "Recurso contra o indeferimento das inscrições: até 31/01/2027", "O prazo para interpor recurso é até 31/01/2027", "Prazo de recurso\naté 31/01/2027",
    "Homologação das inscrições: 31/01/2027", "Período de execução do projeto: até 31/01/2027", "Prazo de vigência: até 31/01/2027",
    "O pagamento será feito até 31/01/2027", "Entrega do relatório final até 31/01/2027", "Prazo para o julgamento das propostas: 31/01/2027",
    "Inscrições no site. Publicado em 31/01/2027", "Prazo curto. Atualizado em: 31/01/2027 às 10h", "O evento acontece até 31/01/2027", "O festival vai até 31/01/2027",
    "As entidades têm até 31/01/2027 para apresentar recurso", "Os selecionados têm até 31/01/2027 para assinar o termo.", "Recurso. Prazo: até 31/01/2027",
    "A abertura das propostas será até 31/01/2027", "Results will be announced until January 31, 2027",
    # a página que diz que a inscrição já venceu ou está fechada
    "Inscrições até 10/12/2026. Os eventos podem aderir até 31/01/2027", "Inscrições encerradas. Os eventos podem aderir até 31/01/2027",
    "As inscrições terminaram. Os eventos podem aderir até 31/01/2027", "Applications are now closed. Events may join until January 31, 2027",
    "Edital encerrado.\nOs eventos podem aderir até 31/01/2027"])
def test_a_data_claramente_de_outra_etapa_e_a_inscricao_fechada_nao_sao_duvida(texto):
    assert prazo_vigente(texto, HOJE) is None and prazo_duvidoso(texto, HOJE) is None


@pytest.mark.parametrize("texto", [
    "Inscrições abertas em 10/12/2026. As entidades devem aderir ao festival até 31/01/2027",       # o começo da inscrição não é o fim dela
    "Inscrições até 10/12/2026, prorrogadas. Os eventos podem aderir até 31/01/2027", "Edição 2025: inscrições encerradas.\nOs eventos podem aderir até 31/01/2027",
    "Turma 1: inscrições até 10/12/2026; para os eventos da outra, ficam abertas de 05/01/2027 até 31/01/2027",
    "As inscrições ainda não estão encerradas. Os eventos podem aderir até 31/01/2027"])
def test_so_a_inscricao_mesmo_fechada_tira_a_duvida(texto):
    assert prazo_duvidoso(texto, HOJE).dia == FIM


def test_a_leitura_ampla_e_a_da_versao_anterior():
    for texto, dia in (("Inscrições abertas. Resultado: 31/01/2027", FIM), ("Resultado: 31/01/2027", None), ("prazo" + " x" * 90 + " 31/01/2027", None),
                       ("prazo até 31/12/2029", None), ("Deadline: January 31, 2027", FIM), ("plazo: 31 de enero de 2027", FIM), ("até 31/01/2026", None)):
        assert max((d for *_x, d in leitura_ampla(texto, HOJE)), default=None) == dia, texto
    assert [d for *_x, d in leitura_ampla("até 31 de janeiro", HOJE, publicado="2026-12-28")] == [FIM]


def test_a_corrente_de_linhas_so_com_a_data_e_rapida():
    for linha in ("até 31/01/2027\n", "a 31/01/2027\n", "Chamada de patrocínio a eventos aberta até 31/01/2027 "):
        inicio = time.process_time()
        prazo_vigente(linha * 5000, HOJE)
        prazo_duvidoso(linha * 5000, HOJE)
        assert time.process_time() - inicio < 6, linha


# ------------------------------------------------------------------ no motor
DUVIDA = _pagina("<p>Chamada de patrocínio a eventos aberta até 31/01/2027.</p>")


@pytest.fixture
def com_achados(acionar, monkeypatch):  # noqa: F811
    """O mesmo acionamento, guardando os achados inteiros (a marca e a falta do fim)."""
    from eldorado.motores.canal import motor as mm
    guardados, original = [], mm.MotorCanal._achado

    def achado(self, *a):
        r = original(self, *a)
        guardados.extend([r] if r else [])
        return r
    monkeypatch.setattr(mm.MotorCanal, "_achado", achado)
    return acionar, guardados


def test_a_pagina_duvidosa_entra_com_a_marca_e_sem_fim(com_achados):
    rodar, guardados = com_achados
    achados, _p, m = rodar(HOJE, _site(DUVIDA))
    assert achados == [PAG]
    dados = guardados[0].dados
    assert dados["prazo_a_conferir"].startswith("31/01/2027: ") and "patrocinio a eventos aberta" in dados["prazo_a_conferir"]
    assert not dados.get("fim") and json.dumps(dados, ensure_ascii=False, default=str)
    assert "prazo a conferir: 1 página(s) entraram com o prazo duvidoso (exige_prazo)" in m.relatorio
    assert rodar(HOJE + timedelta(days=1), _site(DUVIDA))[0] == []                        # entregue uma vez só


def test_a_pagina_com_o_prazo_lido_nao_leva_a_marca(com_achados):
    rodar, guardados = com_achados
    _a, _p, m = rodar(HOJE, _site(base.ABERTA))
    assert "prazo_a_conferir" not in guardados[0].dados and "prazo a conferir" not in " ".join(m.relatorio)


def test_a_duvidosa_nao_vai_para_a_fila_das_que_nao_abriram(com_achados):
    """A página abriu e o edital citado não: com o prazo duvidoso escrito nela, entra já, com a marca."""
    rodar, guardados = com_achados
    pdf = "https://fundo.exemplo.org.br/arquivos/edital-vida-nova.html"
    divulga = _pagina(f'<p>Chamada de patrocínio a eventos aberta até 31/01/2027. <a href="{pdf}">Edital completo Vida Nova</a></p>')
    achados, _p, m = rodar(HOJE, _site(divulga, **{pdf: FORA}))
    assert achados == [PAG] and guardados[0].dados["prazo_a_conferir"] and not m.estado._nao_abriu("Lista")


def test_a_pagina_so_com_outra_etapa_continua_recusada(acionar):  # noqa: F811
    achados, _p, m = acionar(HOJE, _site(_pagina("<p>O resultado será divulgado até 31/01/2027.</p>")))
    assert not achados and "sem prazo de inscrição vigente na página lida" in " ".join(m.relatorio)


def test_a_pagina_do_financiador_continua_a_exigir_o_prazo_lido():
    from eldorado.motores.canal import motor as mm
    assert mm._prazo_vigente_no_texto("Chamada de patrocínio a eventos aberta até 31/01/2027.") is None


def test_o_motor_modelo_explica_a_duvida():
    from pathlib import Path
    assert "prazo_a_conferir" in Path("eldorado/base/motor_modelo/modelo.toml").read_text(encoding="utf-8")


# ------------------------------------------------------------------ a fila: a rodada presa e o site calado por uma só página
B = "https://fundo.exemplo.org.br"
SETENTA = [f"{B}/editais/edital-de-projetos-sociais-{i:03d}/" for i in range(70, 0, -1)]
NOVAS = [f"{B}/editais/edital-de-projetos-sociais-{i:03d}/" for i in range(80, 70, -1)]
RELIDA = f"{B}/editais/edital-de-projetos-sociais-999/"
VENCIDA = _pagina("<p>Inscrições até 20/12/2026.</p>")


def _lista(links):
    return _pagina("".join(f'<p><a href="{u}">Edital de seleção de projetos sociais {u[-4:-1]}</a></p>' for u in links))


def test_a_lista_que_muda_na_releitura_apaga_a_rodada_e_a_prorrogacao_e_lida(acionar):  # noqa: F811
    site = {LISTA: _lista([RELIDA, *SETENTA]), RELIDA: VENCIDA, **dict.fromkeys(SETENTA, FORA)}
    acionar(HOJE, site)                                                                   # a fila transborda, e a rodada guarda as lidas
    site.update({**dict.fromkeys(SETENTA, VENCIDA), LISTA: _lista([NOVAS[0], RELIDA, *SETENTA]), NOVAS[0]: VENCIDA})
    for _ in range(3):
        m = acionar(HOJE + timedelta(days=1), site)[2]
    assert not m.estado.rodada("Lista")
    site.update({RELIDA: _pagina("<p>Inscrições até 20/01/2027.</p>"), LISTA: _lista([*NOVAS[:2], RELIDA, *SETENTA]), NOVAS[1]: VENCIDA})
    assert acionar(HOJE + timedelta(days=5), site)[0] == [RELIDA]


@pytest.mark.parametrize("vezes", (1, 2, 3, 6))
def test_uma_pagina_que_nunca_abre_nao_cala_as_boas_do_mesmo_site(vezes, acionar):  # noqa: F811
    ruins, boa = SETENTA[:12], SETENTA[20]
    site = {LISTA: _lista([*ruins, boa]), boa: FORA, **dict.fromkeys(ruins, FORA)}
    acionar(HOJE, site)
    site.update({boa: _pagina("<p>Inscrições até 05/01/2027.</p>"), LISTA: _lista([NOVAS[0], *ruins, boa]), NOVAS[0]: VENCIDA})
    assert [u for _ in range(vezes) for u in acionar(HOJE + timedelta(days=1), site)[0]] == [boa]


def test_na_fila_o_site_que_abriu_uma_pagina_so_e_calado_depois_de_tres_falhas_seguidas(acionar):  # noqa: F811
    nove = SETENTA[:9]
    site = {LISTA: _lista(nove), **dict.fromkeys(nove, FORA)}
    acionar(HOJE, site)
    aberta = base.ABERTA
    site.update({nove[0]: aberta, nove[3]: aberta})
    assert acionar(HOJE + timedelta(days=1), site)[0] == [nove[0], nove[3]]               # duas falhas entre as boas não calam o site


def test_a_lista_mudada_com_o_site_fora_do_ar_pede_cada_pagina_uma_vez_no_dia(acionar):  # noqa: F811
    """Antes, vinte falhas seguidas paravam a leitura, e a página boa depois delas esperava dias (a conferência de 02/01/2027)."""
    site = {LISTA: _lista(SETENTA[:50]), **dict.fromkeys(SETENTA, FORA)}
    acionar(HOJE, site)
    site[LISTA] = _lista([NOVAS[0], *SETENTA[:50]])
    site[NOVAS[0]] = VENCIDA
    primeiro, segundo = (acionar(HOJE + timedelta(days=1), site)[1] for _ in range(2))
    assert set(SETENTA[:50]) <= set(primeiro) and not set(SETENTA[:50]) & set(segundo)


# ------------------------------------------------------------------ o limpador do contador
@pytest.mark.parametrize("pedaco", ("12 dias, ", "12 dias e 3 horas, ", "12 dias e 3 horas ", "3 horas, "))
def test_a_lista_longa_de_duracoes_nao_trava_o_limpador(pedaco):
    from eldorado.motores.descoberta.texto_do_financiador import sem_contador
    inicio = time.process_time()
    sem_contador("atendimento às " + pedaco * 60)
    sem_contador("Faltam " + pedaco * 60)
    assert time.process_time() - inicio < 2


@pytest.mark.parametrize("nome", ("Edital 30 dias para o fim do racismo", "Edital Últimos dias", "Edital D-10", "Prêmio 21 dias para o fim da violência"))
def test_o_nome_verdadeiro_do_edital_fica_inteiro(nome):
    from eldorado.motores.descoberta.texto_do_financiador import sem_contador
    assert sem_contador(nome) == nome


@pytest.mark.parametrize("titulo,nome", [
    ("Faltam 12 dias para o fim do Programa Semear", "Programa Semear"), ("Edital Semear: últimos dias", "Edital Semear"), ("Últimos dias!", ""),
    ("Edital Semear 3 dias para o fim das inscrições", "Edital Semear"), ("Edital Semear – faltam 3 dias", "Edital Semear"), ("Edital Semear | D-10", "Edital Semear")])
def test_o_contador_continua_saindo_do_nome(titulo, nome):
    from eldorado.motores.descoberta.texto_do_financiador import sem_contador
    assert sem_contador(titulo) == nome
