"""25/12/2026: o leitor do prazo revisado por dentro. O que ele ainda calava e o que ele lia da etapa errada, com as frases dos editais reais em
que cada defeito apareceu. Uma data errada fecha um edital aberto (R10, R13); na dúvida, não se encerra (R70)."""
from datetime import date, timedelta

import pytest
from test_edicao_nova_2512 import Linha
from test_linha_cartorio import VALORES, livro

from eldorado.base.cartorio import datas_da_inscricao as D
from eldorado.base.cartorio.certificacao import Pagina, localizar
from eldorado.base.nucleo.contratos import Achado
from eldorado.motores.pilotos.extratores import extrair

ITEM = "Prazo de inscrição"
HOJE = date.today()
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()


def _br(d: date) -> str:
    return f"{d:%d/%m/%Y}"


def _extenso(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _le(texto: str) -> str | None:
    r = D.prazo([(1, texto)])
    return r and r[0]


def _certidao(*textos: str) -> dict | None:
    return localizar(ITEM, [Pagina("a" * 64, n, t) for n, t in enumerate(textos, 1)])


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _voo(linha, paginas: list[str], enderecos: list[str] | None = None) -> None:
    """O livro sem o prazo e o voo do Interceptador com estas páginas, uma por endereço; depois, a passagem seguinte."""
    linha.gravar([e for e in livro("P", "preparacao", itens=tuple(VALORES)) if e.dados.get("item") != ITEM])
    linha.passagem(Achado(id="interceptador-P-12", motor="interceptador", encontrado_em=HOJE.isoformat(), titulo="Edital de fomento cultural P",
                          link_divulgacao="https://goias.gov.br/cultura/edital-P.pdf", dados={"livro_id": "P", "itens": extrair(paginas, [ITEM])}))
    linha.passagem()


# --------------------------------------------------------------------------------- P1. a data certa que o leitor calava
@pytest.mark.parametrize(("texto", "prazo"), [
    # a hora sai do texto, e «até» ou «a» ficava sozinho depois da data: parecia o começo de um período que não se fechou
    ("Propostas podem ser de R$ 5 a 23 milhões e poderão ser enviadas até o dia 29 de janeiro de 2027 A Chamada Pública de Projetos Estruturantes",
     "até 29 de janeiro de 2027"),
    ("1 Publicação do Edital de Chamamento Público 09/12/2026 2 Prazo final para envio das propostas 13/01/2027, até as 17h 3 Etapa competitiva de "
     "avaliação das propostas 14/01/2027 a 05/02/2027", "até 13/01/2027"),
    ("Faz renovação? Não Período de Inscrição: Até 09/11/2026, até 17h (horário de Brasília) Disponi", "até 09/11/2026"),
    ("Fim do período de inscrições – PRORROGADO: 19/06/2026 até às 18h00 (Horário de Brasília).", "até 19/06/2026"),
    ("Início do Recebimento dos Envelopes: 09/11/2026 a partir das 09h e Término do Recebimento dos Envelopes: 09/11/2027 até as 16h. O presente",
     "até 09/11/2027"),
    ("A data limite para o envio das propostas até às 23h59min do dia 02/11/2026, a qual deverá ser encaminhada através do SEI.", "até 02/11/2026"),
    ("O prazo para envio das propostas se encerra às 18h do dia 16 de julho de 2026 A Fundação publicou a chamada no site.", "até 16 de julho de 2026"),
    # os dois-pontos fecham o rótulo: a palavra do rótulo anterior não é a etapa desta data
    ("Carga horária Não divulgada Quando ocorre: Período de Inscrição: Até 05/01/2027 Disponibilidade: Temporária", "até 05/01/2027"),
    # «gratuitas, realizadas exclusivamente»: quem se realiza é a inscrição
    ("O edital corre em fluxo e as inscrições são gratuitas, realizadas exclusivamente por meio da plataforma Prosas até o dia 31 de agosto de 2027, "
     "ou até o esgotamento total da verba.", "até 31 de agosto de 2027"),
    ("As inscrições serão gratuitas e realizadas exclusivamente pelas coordenações dos cursos, no período de 24/11/2026 a 22/02/2027.",
     "24/11/2026 a 22/02/2027"),
    # a fórmula de abertura dos editais: a etapa vem depois da data
    ("torna público que, no período de 10 de janeiro de 2027 a 27 de março de 2027, estarão abertas as inscrições para a seleção de três (3) projetos",
     "10 de janeiro de 2027 a 27 de março de 2027"),
    ("Até o dia 05 de fevereiro de 2027, está aberto o período de inscrições para arquitetos e urbanistas.", "até 05 de fevereiro de 2027"),
    ("torna público que no período de 22/03/2024 à 01/04/2024 estará aberto prazo para o Credenciamento de Propostas de Organizações da Sociedade Civil",
     "22/03/2024 a 01/04/2024"),
    # «até» colado na data diz que ela é o fim, venha o que vier
    ("As inscrições vão até 10/10/2026, enquanto houver recursos.", "até 10/10/2026"),
])
def test_a_data_da_inscricao_que_o_leitor_calava(texto, prazo):
    assert _le(texto) == prazo


@pytest.mark.parametrize("texto", [
    "Prazo de inscrição: 10/10/2026 até as vagas se esgotarem.",
    "Prazo de inscrição: 10/10/2026 até que as vagas sejam preenchidas.",
    "Prazo para envio de propostas: 30/07/2026, enquanto durarem os recursos disponíveis.",
    "O período de inscrição é de 16 de abril de 2018 até as 23 horas e 59 minutos do dia 11 disso, para aqueles que desejarem o apoio",
    "As inscrições são para projetos realizados por coletivos entre 01/01/2021 e 31/12/2025.",
    "No período de 01/04/2027 a 30/04/2027 serão realizados os projetos selecionados.",
    "No período de 01/04/2027 a 30/04/2027 serão recebidos os documentos dos projetos selecionados.",
    "Nos seminários regionais, de 10/02/2027 a 12/02/2027, estarão abertas as inscrições para as rodas de conversa.",
])
def test_o_comeco_e_a_execucao_continuam_fora_do_prazo(texto):
    assert _le(texto) is None


def test_a_noticia_da_edicao_passada_nao_encerra_o_premio_aberto(linha):
    """Prêmio Isabel Salgado (no Farol, encerra em 05/01/2027): o leitor calava a data certa, e a da notícia de fevereiro ficava sozinha."""
    fim, passada = HOJE + timedelta(days=11), HOJE - timedelta(days=305)
    _voo(linha, [f"Prêmio Isabel Salgado – Formação em Gestão de Projetos Sociais\nCarga horária\nNão divulgada\nQuando ocorre:\nPeríodo de Inscrição:\n"
                 f"Até {_br(fim)}\nDisponibilidade:\nTemporária\nInvestimento\nGratuito",
                 "Galeria de fotos - 2ª Edição do Prêmio\nVeja todas as fotos\n" + "O esporte transforma comunidades inteiras. " * 12,
                 f"Prêmio Isabel Salgado\n{_br(passada)}\nO Prêmio Isabel Salgado está com inscrições abertas até {_extenso(passada)} para projetos sociais."])
    assert linha.fase() != "arquivo" and linha.ficha()[1:3] == ("aberta", fim.isoformat())


def test_a_eleicao_de_chapas_nao_da_o_prazo_do_edital(linha):
    """ABIY, 3º Edital (inscrições de 10/01 a 27/03/2027): valia o «até» da inscrição de chapas para a diretoria, de 2020."""
    abre, fim = HOJE + timedelta(days=16), HOJE + timedelta(days=92)
    _voo(linha, [f"ABIY lança o 3o Edital de Projetos Sociais\nInscrições começam no dia {_extenso(abre)}!\nO 3° Edital de Projetos Sociais apoia projetos.",
                 "Todos os associados que quiserem concorrer à Diretoria poderão inscrever suas chapas até às 23h59 do dia 09 de Setembro de 2020, por e-mail.",
                 "1. APRESENTAÇÃO\nA Associação, por intermédio do Comitê Especial de Projetos Sociais (CEPS), torna público que, no período de "
                 f"{_extenso(abre)}\na {_extenso(fim)}, estarão abertas as inscrições para a seleção de três (3) projetos sociais."])
    assert linha.fase() != "arquivo" and linha.ficha()[1:3] == ("aberta", fim.isoformat())


# --------------------------------------------------------------------------------- 2. a hora e o «de» entre as duas datas do período
@pytest.mark.parametrize(("texto", "prazo"), [
    # Transpetro em Movimento: lia «até 11 de novembro», o dia em que as inscrições abrem
    ("O período de inscrição será das 8h de 11 de novembro às 17h59 de 25 de novembro de 2026, no horário de Brasília.",
     "11 de novembro a 25 de novembro de 2026"),
    ("As inscrições vão das 10h de 14 de dezembro de 2026 às 23h59 de 29 de janeiro de 2027, e as provas estão previstas para 4 de abril.",
     "14 de dezembro de 2026 a 29 de janeiro de 2027"),
    ("Data Inscrições 12h00 de 27/03/2025 a 18h00 de 30/04/2025 (horários de Brasília) Resultado do credenciamento Até 11/07/2025", "27/03/2025 a 30/04/2025"),
    ("5.1. A inscrição deverá ser efetuada, das 10 horas de 04/08/2025 às 23h59min (horário oficial de Brasília) de 15/09/2025, pela internet.",
     "04/08/2025 a 15/09/2025"),
])
def test_a_hora_entre_as_datas_nao_parte_o_periodo(texto, prazo):
    [p] = D.prazos(texto)
    assert _le(texto) == prazo and texto[p.ini:p.ate].endswith(p.fim)                              # a prova continua no lugar dela


# --------------------------------------------------------------------------------- 3. o evento e a entrega de quem já foi escolhido
@pytest.mark.parametrize("texto", [
    # Congresso GIFE: lia «8 a 10 de junho de 2027», os dias do congresso; as inscrições vão até 31/01/2027
    "Estão abertas as inscrições para o 14º Congresso GIFE, de 8 a 10 de junho de 2027, na cidade de Salvador (BA).",
    "Fotos: apresentação dos jovens do Projeto Golfinho Rotador, no Encontro Jovem Mar, Praia do Forte/BA, 05 a 09/11/2015.",
    "Fase 4 - Anúncio dos finalistas Anúncio das inscrições finalistas (email e redes sociais) 11/01/2027 Fase 5 - Cerimônia de premiação",
    # a segunda etapa: Justiça Federal do Ceará (a inscrição era até 25/11/2026), Iniciativa Amazônia+10 e Fundação Salvador Arena
    "As instituições habilitadas deverão apresentar o projeto detalhado no período de 07 de janeiro a 06 de fevereiro de 2027. A previsão é que",
    "Foram aprovadas 54 pré-propostas, que serão convidadas a apresentar propostas finais até o dia 08/12/2026 A Iniciativa Amazônia+10 divulgou o resultado",
    "As organizações que tiverem suas cartas aprovadas serão convidadas por e-mail a submeterem propostas completas até 13 de julho de 2026, conforme",
    "OSCs semifinalistas deverão apresentar o projeto em formato de “Elevator De 04/11 a 13/11/25 Pitch” Divulgação das propostas finalistas 18/11/2025",
])
def test_o_dia_do_evento_e_a_segunda_etapa_nao_sao_o_prazo(texto):
    assert _le(texto) is None


@pytest.mark.parametrize(("texto", "prazo"), [
    # «projetos selecionados» no rótulo de antes, o convite geral e o registro no conselho não fazem da entrega uma segunda etapa
    ("estimativa de 15 a 25 projetos selecionados no total Prazo de inscrição 2º ciclo: submissões de 15/10/2026, às 11:00, até 14/12/2026, às 18:00.",
     "15/10/2026 a 14/12/2026"),
    ("Os projetos aprovados serão conhecidos em janeiro no site do Fundo Inscrições e envio de projetos até 10/12/2026.", "até 10/12/2026"),
    ("Ficam as organizações da sociedade civil convidadas a apresentar propostas até o dia 08/12/2026.", "até 08/12/2026"),
    ("As entidades habilitadas no CMDCA poderão apresentar projetos até 30/11/2026.", "até 30/11/2026"),
    # o nome da chamada não é o evento: o verbo é das inscrições
    ("As inscrições para o Fórum das OSCs foram prorrogadas até o dia 23 de novembro de 2026.", "até 23 de novembro de 2026"),
])
def test_a_entrega_aberta_a_todos_continua_a_ser_o_prazo(texto, prazo):
    assert _le(texto) == prazo


def test_o_congresso_nao_estica_o_prazo_da_chamada():
    """GIFE (L-f52ccffd5f1980d0): a certidão trazia o último dia do congresso, quatro meses depois do fim das inscrições."""
    c = _certidao("Estão abertas as inscrições para o 14º Congresso GIFE, de 8 a 10 de junho de 2027, na cidade de Salvador (BA).",
                  "A diversidade de organizações, territórios e perspectivas presentes no encontro. As solicitações podem ser feitas até 31 de janeiro de "
                  "2027. Os critérios de seleção e o formulário estão disponíveis no site.")
    assert (c["valor"], c["pagina"]) == ("31 de janeiro de 2027", 2)
