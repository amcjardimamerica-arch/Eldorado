"""Item 7, depois da revisão (02/01/2027): o texto da página do financiador dá o prazo da inscrição e o nome do edital, e mais nada.

A página permanente traz o cronograma inteiro. O «fim» gravado era a última data dela (o relatório, o fim do projeto), e em abril o edital encerrado
em março entrava como aberto. O contador de dias criava um achado por dia; «serão encerradas em» derrubava o edital aberto; e o vestibular da
fundação «sem fins lucrativos» entrava como edital para entidades.
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from test_sete_itens_0201_7 import HOJE, M, ler, pagina, publicar
from test_sete_itens_0201_7 import site as site  # noqa: PLC0414 — o site de teste, com o mesmo servidor local

from eldorado.motores.descoberta.texto_do_financiador import chamada_da_pagina, nome_na_chave, sem_contador
from eldorado.motores.leitura.prazo_vigente import prazo_vigente

SEMEAR = "<h1>Programa Semear 2027</h1><p>Apoio a projetos de organizações da sociedade civil.</p>"
ATE = "<p>Inscrições abertas até 15/03/2027.</p>"
MARCO = date(2027, 3, 15)


@pytest.fixture(autouse=True)
def _o_dia(monkeypatch):
    monkeypatch.setattr(M, "hoje_local", lambda: HOJE)


def chamada(corpo: str, hoje: date = HOJE, titulo: str = "Instituto Exemplo"):
    return chamada_da_pagina(pagina(corpo, titulo).encode(), "https://exemplo.org.br/chamada", lambda t: prazo_vigente(t, hoje))


# ------------------------------------------------------------------ o fim é o prazo da inscrição

CRONOGRAMAS = [
    "<p>Inscrições abertas até 15/03/2027.</p><p>Entrega do relatório final: até 30/11/2027.</p>",
    "<p>As inscrições vão até 15/03/2027. Os projetos terminam até 20/12/2027.</p>",
    "<p>Inscrições abertas até 15/03/2027.</p><p>As atividades devem acontecer até 20/12/2027.</p>",
    "<p>Inscrições até 15/03/2027, e os kits chegam às entidades até 30/08/2027.</p>",
    "<p>Inscrições até 15/03/2027.</p><p>Prazo para envio da documentação: 20/05/2027.</p>",
    "<p>Inscrições: até 15/03/2027</p><p>Envio das propostas completas pelas selecionadas até 30/04/2027</p>",
    "<p>Envie seu projeto até 15/03/2027.</p><p>A contrapartida pode ser comprovada até 30/11/2027.</p>",
    "<p>As propostas devem ser enviadas até 15/03/2027.</p><p>O dinheiro precisa ser gasto até 31/12/2027.</p>",
    "<h2>Inscrições</h2><p>Inscreva-se. O prazo é 15/03/2027.</p><h2>Cronograma</h2><p>Uso do apoio até 30/11/2027.</p>",
    "<p>Applications are due by March 15, 2027.</p><p>Funds must be spent by November 30, 2027.</p>",
    "<p>Inscrições até 15/03/2027.</p><p>Inscreva-se como voluntário até 30/05/2027.</p>",
    "<p>Letters of inquiry due by March 15, 2027. Full proposals by invited organizations due June 30, 2027.</p>",
    "<p>Sua entidade tem até 15/03/2027 para se inscrever.</p><p>As obras vão até 30/11/2027.</p>",
]


@pytest.mark.parametrize("cronograma", CRONOGRAMAS)
def test_o_fim_e_o_da_inscricao_e_depois_dela_a_pagina_nao_e_edital_aberto(cronograma):
    assert chamada(SEMEAR + cronograma).prazo == MARCO
    assert chamada(SEMEAR + cronograma, date(2027, 4, 2)) is None


def test_a_prorrogacao_e_o_segundo_ciclo_continuam_a_dar_a_ultima_data():
    for corpo in ("<p>Inscrições até 15/03/2027.</p><p>Prazo prorrogado até 30/04/2027.</p>",
                  "<p>Inscrições: 1º ciclo até 15/03/2027; 2º ciclo até 30/04/2027.</p>", "<p>Inscrições de 10/01/2027 a 30/04/2027.</p>"):
        assert chamada(SEMEAR + corpo).prazo == date(2027, 4, 30), corpo


@pytest.mark.parametrize("periodo", [
    "As inscrições se iniciam em 05/01/2027 e vão até o dia 15/03/2027.",
    "O prazo de inscrição é das 08h do dia 05/01/2027 até as 23h59 do dia 15/03/2027.",
    "O período de inscrição inicia-se no dia 5 de janeiro de 2027 e se encerra às 18h do dia 15 de março de 2027.",
    "As inscrições abrem em 05/01/2027. As propostas devem ser inscritas até 15/03/2027.",
    "Inscreva-se. Período: 05/01/2027 a 15/03/2027.",
    "Inscreva-se. A chamada, que fica aberta até 15/03/2027, tem R$ 1 milhão.",
    "As inscrições vão, na forma do decreto, até 15/03/2027.",
    "Inscrições até 15/03/2027, na forma da Lei nº 13.019, de 31 de julho de 2014.",
])
def test_o_comeco_da_inscricao_nao_e_o_prazo_nem_fecha_a_pagina(periodo):
    """O ensaio com os livros: passado o primeiro dia da inscrição, a página aberta saía como encerrada."""
    for hoje in (HOJE, date(2027, 2, 10)):
        assert chamada(f"{SEMEAR}<p>{periodo}</p>", hoje).prazo == MARCO


def test_a_data_sem_dono_so_vale_quando_e_uma_so():
    """«Até 15/03» e «até 30/11», sem dizer de quê: a página entra sem o fim, e quem confere é a leitura do edital."""
    convite = "<p>Inscreva-se pelo formulário.</p>"
    assert chamada(SEMEAR + convite + "<p>Participe até 15/03/2027.</p>").prazo == MARCO
    duas = SEMEAR + convite + "<p>Participe até 15/03/2027.</p><p>Os kits chegam até 30/11/2027.</p>"
    for hoje in (HOJE, date(2027, 4, 2)):
        c = chamada(duas, hoje)
        assert (c.prazo, c.ultima) == (None, date(2027, 11, 30))
    assert chamada(SEMEAR + convite + "<p>Prazo: 15/03/2027</p><p>Os kits chegam até 30/11/2027.</p>").prazo == MARCO


def test_a_edicao_de_antes_na_pagina_nao_fecha_a_nova():
    c = chamada(SEMEAR + "<p>Inscrições da edição passada: até 15/03/2026.</p><p>Inscreva-se.</p><p>Prazo: 30/04/2027</p>")
    assert c is not None and c.prazo in (None, date(2027, 4, 30))


def test_o_periodo_que_reabre_sem_dizer_de_que_e_entra_sem_o_fim():
    """O edital reaberto («das 18h de 02/04 às 23h59 de 30/04») não se perde porque o primeiro período acabou."""
    c = chamada(SEMEAR + "<p>Inscrições de 05/01/2027 a 15/03/2027.</p><p>Sendo das 18h do dia 02/04/2027 até as 23h59 do dia 30/04/2027.</p>", date(2027, 4, 5))
    assert (c.prazo, c.ultima) == (None, date(2027, 4, 30))


def test_o_motor_grava_o_fim_da_inscricao_e_nao_grava_o_duvidoso(tmp_path, site, monkeypatch):
    publicar(site, pagina(SEMEAR + CRONOGRAMAS[0]))
    assert [a.dados["fim"] for a in ler(tmp_path / "a", site)] == ["2027-03-15"]
    duas = SEMEAR + "<p>Inscreva-se. Participe até 15/03/2027.</p><p>Os kits chegam até 30/11/2027.</p>"
    publicar(site, pagina(duas))
    [a] = ler(tmp_path / "b", site)
    assert "fim" not in a.dados
    monkeypatch.setattr(M, "hoje_local", lambda: date(2027, 4, 2))
    assert ler(tmp_path / "b", site) == []                                  # a mesma chamada, já entregue
    publicar(site, pagina(SEMEAR + CRONOGRAMAS[0]))
    assert ler(tmp_path / "c", site) == []


# ------------------------------------------------------------------ o contador de dias

@pytest.mark.parametrize("corpo", [
    "<h1>Faltam {n} dias para o fim do Programa Semear</h1><p>Organizações da sociedade civil. Inscrições abertas até 14/01/2027.</p>",
    "<h1>Editais</h1><p>Restam {n} dias e as inscrições estão abertas para organizações da sociedade civil até 14/01/2027.</p>",
    "<h1>Programa Semear: faltam só {n} dias!</h1><p>Organizações da sociedade civil. Inscrições abertas até 14/01/2027.</p>",
    "<h1>Faltam {n} dias!</h1><h2>Programa Semear</h2><p>Organizações da sociedade civil. Inscrições abertas até 14/01/2027.</p>",
    "<h1>{n} days left to apply for Community Grants</h1><p>For nonprofit organizations. Applications due January 14, 2027.</p>",
], ids=["no título", "na frase", "depois do nome", "sozinho", "em inglês"])
def test_o_contador_de_dias_nao_faz_um_achado_por_dia(tmp_path, site, monkeypatch, corpo):
    vieram = []
    for i in range(5):
        monkeypatch.setattr(M, "hoje_local", lambda i=i: HOJE + timedelta(days=i))
        publicar(site, pagina(corpo.replace("{n}", str(12 - i))))
        vieram += ler(tmp_path, site)
    assert len(vieram) == 1 and vieram[0].dados["fim"] == "2027-01-14"
    assert not any(x in vieram[0].titulo for x in ("12", "altam", "estam", "left"))


@pytest.mark.parametrize("titulo,limpo", [
    ("Faltam 12 dias para o fim do Programa Semear", "Programa Semear"),
    ("FALTAM 3 DIAS: edital com até R$ 165 mil para associações", "Edital com até R$ 165 mil para associações"),
    ("Falta 1 dia para se inscrever no Edital Água Limpa", "Edital Água Limpa"),
    ("Últimos dias para as inscrições do Prêmio Raízes", "Prêmio Raízes"),
    ("Último dia para enviar projetos ao Fundo Casa", None),
    ("Programa Semear (restam 2 semanas)", "Programa Semear"),
    ("Restam 2 dias, 3 horas e 10 minutos | Edital Semear", "Edital Semear"),
    ("Inscrições do Programa Semear encerram em 5 dias", "Inscrições do Programa Semear"),
    ("Only 5 days left: Small Grants 2027", "Small Grants 2027"),
    ("Últimos 3 dias!", ""),
    # o número que é do nome fica
    ("Prêmio 21 Dias de Ativismo", "Prêmio 21 Dias de Ativismo"),
    ("Edital 12/2027: 30 dias de cultura", "Edital 12/2027: 30 dias de cultura"),
    ("Programa 100 Dias na Escola", "Programa 100 Dias na Escola"),
    ("Edital sai na última semana de novembro", "Edital sai na última semana de novembro"),
    ("Edital Faltam Livros", "Edital Faltam Livros"),
])
def test_o_titulo_sem_o_contador(titulo, limpo):
    if limpo is None:
        assert "dia" not in sem_contador(titulo) and "Fundo Casa" in sem_contador(titulo)
    else:
        assert sem_contador(titulo) == limpo


# ------------------------------------------------------------------ o que é inscrição fechada

@pytest.mark.parametrize("frase", [
    "<p>Inscrições abertas. As inscrições serão encerradas em 15/03/2027.</p>",
    "<p>As inscrições serão encerradas às 18h do dia 15/03/2027.</p>",
    "<p>As inscrições se encerram em 15/03/2027.</p>",
    "<p>As inscrições encerram-se no dia 15/03/2027.</p>",
    "<p>As inscrições para o programa terminam em 15/03/2027.</p>",
    "<p>Inscrições encerradas em 15/03/2027.</p>",
    ATE + "<p>As inscrições para a edição de 2026 foram encerradas.</p>",
    ATE + "<p>O edital anterior, de 2025, está encerrado.</p>",
    ATE + "<h2>Edições anteriores</h2><p>Edital Cultura Viva: encerrado.</p>",
    ATE + "<p>As inscrições da última edição foram encerradas com 300 projetos.</p>",
    ATE + "<p>As inscrições poderão ser encerradas antes caso se atinja o limite.</p>",
    ATE + "<p>As inscrições podem ser suspensas a qualquer momento.</p>",
    ATE + "<p>Quando as inscrições estiverem encerradas, o resultado sai nesta página.</p>",
    ATE + "<p>O edital exige envelope fechado.</p>",
    ATE + "<p>Não há outros editais abertos.</p>",
    ATE + "<p>Não há taxa de inscrição.</p>",
    ATE + "<p>Não estamos recebendo inscrições por e-mail.</p>",
    "<p>Inscrições do 1º ciclo encerradas.</p><p>Inscrições do 2º ciclo até 15/03/2027.</p>",
    "<p>Applications due March 15, 2027. We are not accepting applications by mail.</p>",
    "<p>Applications due March 15, 2027. Once applications are closed, we review them.</p>",
    "<p>Applications due March 15, 2027. The 2026 call is now closed.</p>",
    "<p>Applications due March 15, 2027. We are not accepting applications from individuals.</p>",
])
def test_o_futuro_a_condicao_a_edicao_anterior_e_o_meio_nao_fecham_o_edital(frase):
    c = chamada(SEMEAR + frase)
    assert c is not None and c.prazo == MARCO


@pytest.mark.parametrize("frase", [
    "<p>As inscrições estão encerradas.</p>",
    "<p>As inscrições foram <strong>encerradas</strong> ontem.</p>",
    "<p>Inscrições encerradas</p>",
    "<h2>Inscrições</h2><p>Encerradas</p>",
    "<p>Após grande procura, as inscrições foram encerradas.</p>",
    "<p>As inscrições do Programa Semear 2027 estão suspensas.</p>",
    "<p>O edital está fechado no momento.</p>",
    "<p>No momento não há editais abertos.</p>",
    "<p>Não estamos recebendo projetos.</p>",
    "<p>We are not accepting applications at this time.</p>",
    "<p>The grant program is now closed.</p>",
    "<p>Recebemos propostas somente de organizações convidadas.</p>",
])
def test_a_inscricao_fechada_agora_continua_fora(frase):
    assert chamada(SEMEAR + frase + "<p>A próxima chamada recebe propostas até 30/09/2027.</p>") is None


# ------------------------------------------------------------------ quem pode pedir, e o que não é edital

@pytest.mark.parametrize("corpo", [
    "<h1>Credenciamento de fornecedores</h1><p>Somos uma associação sem fins lucrativos. Envio de propostas até 31/08/2027.</p>",
    "<h1>Vestibular 2027</h1><p>Inscrições abertas até 31/08/2027. A Fundação é uma entidade sem fins lucrativos.</p>",
    "<h1>Campanha Inverno Solidário</h1><p>Inscreva-se como doador e ajude associações de bairro até 31/08/2027.</p>",
    "<h1>Inverno Solidário</h1><p>Inscreva-se como doador e ajude associações de bairro até 31/08/2027.</p>",
    "<h1>Edital de credenciamento de fornecedores</h1><p>Para associações e empresas. Envio de propostas até 31/08/2027.</p>",
    "<h1>Edital Mestrado 2027</h1><p>Inscrições até 31/08/2027. Alunos de organizações da sociedade civil têm desconto.</p>",
    "<h1>Prêmio Jovem Talento</h1><p>O Instituto Exemplo é uma organização da sociedade civil. Estudantes: inscrições até 31/08/2027.</p>",
    "<h1>Prêmio Jovem Talento</h1><p>O Instituto Exemplo, associação sem fins lucrativos, abre inscrições a estudantes até 31/08/2027.</p>",
    "<h1>Prêmio Jovem Talento</h1><p>Estudantes: inscrições até 31/08/2027.</p><h2>Quem somos</h2><p>Organização da sociedade civil criada em 1990.</p>",
    "<h1>Prêmio Jovem Talento</h1><p>A ONG Exemplo abre inscrições a estudantes até 31/08/2027.</p>",
    "<h1>Young Talent Prize</h1><p>Students: applications due August 31, 2027. Example Foundation is a nonprofit organization.</p>",
])
def test_o_dono_do_site_nao_e_o_publico_e_o_que_nao_e_edital_fica_fora(corpo):
    assert chamada(corpo) is None


@pytest.mark.parametrize("corpo", [
    "<h1>Programa Semear</h1><p>Somos uma associação e apoiamos organizações da sociedade civil. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>A Fundação é uma entidade sem fins lucrativos.</p><p>Podem participar associações. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>Se a sua instituição é uma organização sem fins lucrativos, inscreva-se até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>O proponente é associação sem fins lucrativos. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>O Instituto Exemplo é uma casa que apoia associações. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>O objetivo é a seleção de organizações da sociedade civil. Inscrições até 15/03/2027.</p>",
    "<h1>Edital de apoio a cursinhos pré-vestibulares comunitários</h1><p>Para associações. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>Quem pode: associação sem fins lucrativos, com CNPJ ativo há dois anos. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>A Fundação Exemplo seleciona ONGs. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>Abre a certificação de organizações, coletivos e demais entidades. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>Quem pode: fundação privada, associação sem fins lucrativos ou cooperativa. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>Instituto Exemplo, as organizações aprovadas recebem R$ 20 mil. Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear</h1><p>Pessoa jurídica sem fins lucrativos (2 anos) e coletivos sem CNPJ (2 anos). Inscrições até 15/03/2027.</p>",
    "<h1>Doação de computadores</h1><p>Inscreva sua associação até 15/03/2027.</p>",
    "<h1>Campanha Troco do Bem</h1><p>Associações podem inscrever projetos até 15/03/2027.</p>",
    "<h1>Small Grants 2027</h1><p>We are a foundation that supports nonprofit organizations. Applications due March 15, 2027.</p>",
    "<h1>Small Grants 2027</h1><p>Your organization is a registered nonprofit? Apply by March 15, 2027.</p>",
])
def test_o_edital_de_entidade_continua_a_entrar(corpo):
    c = chamada(corpo)
    assert c is not None and c.prazo == MARCO


# ------------------------------------------------------------------ a segunda revisão (02/01/2027)

@pytest.mark.parametrize("linha", [
    "<p>Inscrições: até 15/03/2027</p>", "<p>Inscrições: de 2 de janeiro a 15 de março de 2027</p>", "<ul><li>Inscrições – até 15/03/2027</li></ul>",
    "<p>Candidaturas até 15/03/2027</p>", "<p>Inscrições (até 15/03/2027)</p>", "<p>Candidate-se até 15/03/2027</p>", "<p>Prazo: 15/03/2027</p>",
    "<p>Entrega das propostas até 15/03/2027</p>", "<p>Candidaturas: 02/01/2027 a 15/03/2027</p>", "<p>Envio de projetos: até 15/03/2027</p>",
    "<p>Inscrições | até 15/03/2027</p>", "<p>Data limite: 15 de março de 2027</p>"])
def test_a_chamada_com_pontuacao_entre_a_palavra_e_o_prazo(linha):
    c = chamada(SEMEAR + linha)
    assert c is not None and c.prazo == MARCO


PODEM = "<p>Podem participar organizações da sociedade civil.</p>"


@pytest.mark.parametrize("secao", [
    "<h2>Edital Semear 2026</h2><p>Inscrições encerradas</p>", "<h2>Semear 2025</h2><p>Situação: inscrições encerradas</p>", "<h2>Edital 2025</h2><p>Inscrições encerradas</p>",
    "<h2>2025</h2><p>As inscrições foram encerradas.</p>", "<h3>Edição 2025</h3><p>As inscrições foram encerradas.</p>",
    "<h2>Outros editais</h2><p>Edital Água Viva: inscrições encerradas</p>", "<h2>Edital Água Viva</h2><p>Inscrições encerradas</p>",
    "<h2>Semear 2024 e 2025</h2><h3>Resultado</h3><p>Edital encerrado.</p>", "<h2>Outras chamadas</h2><h3>Fundo Raízes</h3><p>As inscrições estão encerradas.</p>"])
def test_a_secao_da_edicao_de_antes_ou_de_outro_edital_nao_fecha_o_aberto(secao):
    c = chamada(f"<h1>Edital Semear 2027</h1>{PODEM}{ATE}{secao}")
    assert c is not None and c.prazo == MARCO


@pytest.mark.parametrize("secao", ["<h2>Situação</h2><p>As inscrições estão encerradas.</p>", "<h2>Semear 2027</h2><p>Inscrições encerradas</p>",
                                   "<h2>Edital Semear: inscrições encerradas</h2>", "<h2>Edital encerrado</h2><p>Obrigado.</p>"])
def test_a_secao_do_proprio_edital_continua_a_fechar(secao):
    assert chamada(f"<h1>Edital Semear 2027</h1>{PODEM}{secao}<p>A próxima chamada recebe propostas até 15/03/2027.</p>") is None


@pytest.mark.parametrize("corpo", [
    "<h1>Seed Grants 2027</h1><p>The Foundation is seeking proposals from nonprofits.</p><p>Applications open until March 15, 2027.</p>",
    "<h1>Seed Grants 2027</h1><p>The fund is now accepting applications from nonprofit organizations until March 15, 2027.</p>",
    "<h1>Seed Grants 2027</h1><p>The Foundation is inviting nonprofits to apply by March 15, 2027.</p>",
    "<h1>Seed Grants 2027</h1><p>The fund is open to nonprofits. Applications due March 15, 2027.</p>",
    "<h1>Seed Grants 2027</h1><p>We are looking at nonprofits in Brazil. Applications due March 15, 2027.</p>",
    "<h1>Programa Semear 2027</h1><p>Somos um fundo para organizações da sociedade civil.</p><p>Inscrições até 15/03/2027.</p>",
    "<h1>Programa Semear 2027</h1><p>Somos um programa da Fundação Exemplo para organizações da sociedade civil.</p><p>Inscrições até 15/03/2027.</p>",
    "<h1>Edital Semear 2027</h1><p>A Fundação é parceira de associações em todo o Brasil e recebe propostas até 15/03/2027.</p>"])
def test_quem_convida_a_entidade_nao_esta_falando_de_si(corpo):
    c = chamada(corpo)
    assert c is not None and c.prazo == MARCO


@pytest.mark.parametrize("corpo", [
    "<h1>Prêmio Jovem Talento</h1><p>Somos uma rede de organizações da sociedade civil. Estudantes: inscrições até 15/03/2027.</p>",
    "<h1>Young Talent Prize</h1><p>The Foundation is a registered nonprofit. Students: applications due March 15, 2027.</p>",
    "<h1>Young Talent Prize</h1><p>We are a charity. Students: applications due March 15, 2027.</p>"])
def test_a_casa_que_se_descreve_continua_a_nao_ser_o_publico(corpo):
    assert chamada(corpo) is None


@pytest.mark.parametrize("periodo", ["Período de seleção: 16/03/2027 a 30/05/2027", "Período de aceleração: 01/06/2027 a 30/11/2027", "Período de 01/06/2027 a 30/11/2027.",
                                     "Período das mentorias: 10/03/2027 a 30/05/2027", "Período para execução: 16/03/2027 a 30/11/2027"])
def test_o_periodo_de_outra_etapa_nao_reabre_a_pagina(periodo):
    html = f"{SEMEAR}<p>Inscrições: 02/01/2027 a 15/03/2027</p><p>{periodo}</p>"
    assert [getattr(chamada(html, date(2027, 3, d)), "prazo", None) for d in (13, 15, 16, 18)] == [MARCO, MARCO, None, None]
    assert chamada(html, date(2027, 3, 16)) is None


def test_o_periodo_de_inscricao_que_reabre_continua_a_valer():
    c = chamada(SEMEAR + "<p>Inscrições: 02/01/2027 a 15/03/2027</p><p>Período da 2ª rodada: 01/04/2027 a 30/04/2027</p>", date(2027, 4, 5))
    assert c is not None


@pytest.mark.parametrize("frase", [
    "Não estamos aceitando projetos de eventos.", "O instituto não está aceitando projetos de obras.", "We are not accepting projects outside Brazil.",
    "Não há previsão de novas chamadas em 2027.", "Não há no edital exigência de contrapartida.", "O evento de premiação é apenas para convidados.",
    "A seleção de pareceristas está encerrada.", "Com as inscrições encerradas, o sistema é fechado.", "Inscrições encerradas: o sistema não aceita envio após essa data.",
    "Não estamos recebendo propostas com fins políticos.", "We are not accepting proposals that involve construction.", "A seleção dos jurados foi encerrada.",
    "A cerimônia é somente para convidados.", "As inscrições para voluntários estão encerradas.",
    "Não estamos aceitando pedidos de patrocínio esportivo.", "We are not accepting applications for fellowships.", "O edital segue a Lei 8.666, revogada em 2023.",
    "Veja a lista dos projetos com inscrição cancelada."])
def test_o_que_a_casa_nao_aceita_nao_fecha_o_edital(frase):
    c = chamada(f"{SEMEAR}{ATE}<p>{frase}</p>")
    assert c is not None and c.prazo == MARCO


@pytest.mark.parametrize("frase", ["Edital revogado.", "Chamada cancelada.", "O edital foi anulado.", "Não estamos recebendo projetos neste momento.",
                                   "Não estamos recebendo projetos de organizações no momento.", "As inscrições estão canceladas.",
                                   "Não estamos recebendo pedidos de patrocínio neste momento.", "We are not accepting applications for funding now."])
def test_o_edital_revogado_ou_cancelado_fica_fora(frase):
    assert chamada(f"{SEMEAR}<p>Inscrições até 15/03/2027.</p><p>{frase}</p>") is None


@pytest.mark.parametrize("corpo", [
    "<h1>MBA em Gestão do Terceiro Setor</h1>", "<h1>Especialização em gestão de ONGs</h1>", "<h1>Tomada de preços 01/2027</h1><p>A associação recebe propostas.</p>",
    "<h1>Processo Seletivo 2027 - Analista de Projetos</h1><p>A Fundação apoia ONGs.</p>", "<h1>Chamada de propostas: auditoria independente</h1><p>A Fundação apoia ONGs.</p>"])
def test_o_curso_a_vaga_e_a_compra_da_casa_nao_sao_edital_de_entidade(corpo):
    assert chamada(f"{corpo}<p>Para associações.</p><p>Inscrições até 15/03/2027.</p>") is None


def test_o_processo_seletivo_de_projetos_continua_a_entrar():
    for nome in ("Processo Seletivo 2027 de projetos sociais", "Processo seletivo de organizações da sociedade civil"):
        assert chamada(f"<h1>{nome}</h1>{PODEM}{ATE}") is not None, nome


def test_o_total_de_inscritos_nao_faz_um_achado_por_dia(tmp_path, site, monkeypatch):
    vieram = []
    for i in range(4):
        monkeypatch.setattr(M, "hoje_local", lambda i=i: HOJE + timedelta(days=i))
        publicar(site, pagina(f"<h1>Editais</h1><p>Já recebemos {300 + i} inscrições de organizações da sociedade civil, abertas até 15/03/2027.</p>"))
        vieram += ler(tmp_path, site)
    assert len(vieram) == 1


def test_o_numero_do_edital_e_o_ano_continuam_na_chave():
    assert nome_na_chave("Semear: faltam 12d 03h") == nome_na_chave("Semear: faltam 11d 22h")
    for a, b in (("Edital nº 3 Semear", "Edital nº 4 Semear"), ("Semear 2027", "Semear 2028"), ("Edital 12/2027", "Edital 13/2027"), ("Chamada Pública 5", "Chamada Pública 6")):
        assert nome_na_chave(a) != nome_na_chave(b)


@pytest.mark.parametrize("titulo", [
    "Edital Semear: faltam 12d 03h 20min", "Edital Semear fecha em 12 dias", "Em 12 dias encerram-se as inscrições do Edital Semear", "Edital Semear: inscrições por mais 12 dias",
    "Edital Semear: você ainda tem 12 dias!", "Edital Semear D-12", "Edital Semear: deadline in 12 days", "Edital Semear: quedan 12 días"])
def test_as_outras_formas_do_contador_saem_do_nome(titulo):
    assert "12" not in sem_contador(titulo) and "Edital Semear" in sem_contador(titulo)


def test_a_data_impossivel_ou_a_falha_do_texto_nao_derruba_os_links(tmp_path, site, monkeypatch):
    link = "<p><a href='/edital-osc'>Edital de chamada de projetos 2027 para OSC</a></p>"
    publicar(site, pagina("<h1>Edital de chamada de projetos 2027</h1><p>Organizações da sociedade civil. Inscrições até 20/03/2027.</p>"), "/edital-osc")
    for n, dia in enumerate(("2027-02-30", "2027-00-00")):
        publicar(site, pagina("<h1>Editais</h1>" + ATE + link, cabeca=f'<meta property="article:published_time" content="{dia}T00:00:00">'))
        assert f"{site.base}/edital-osc" in [a.link_divulgacao for a in ler(tmp_path / str(n), site)], dia

    def quebra(*_a):
        raise RuntimeError("x")
    monkeypatch.setattr(M.MotorCanal, "_da_propria_pagina", quebra)
    assert f"{site.base}/edital-osc" in [a.link_divulgacao for a in ler(tmp_path / "q", site)]
