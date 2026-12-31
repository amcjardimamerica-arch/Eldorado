"""31/12/2026 — os nove motores de fundações e da Justiça: o que o parecer de cada um achou, com a sua trava."""
import tomllib
from pathlib import Path

import pytest

from eldorado.base.cartorio.identidade import _prova_de_outro, generico, numeros_do_edital, titulo_normal
from eldorado.base.cartorio.indice import Indice
from eldorado.base.missao.oportunidades import MissaoOportunidades
from eldorado.base.nucleo.contratos import Achado
from eldorado.motores.canal.motor import Configuracao, MotorCanal
from eldorado.motores.descoberta.pistas import Pista

CONFIG = Path(__file__).resolve().parents[1] / "eldorado/motores/canal/config"
PAGINAS = Path(__file__).parent / "paginas/ministerios-publicos"
MPT = "https://www.prt18.mpt.mp.br/servicos/editais-de-destinacao-de-recursos-bens?task=baixa&format=raw&arq="


def cfg(motor):
    return tomllib.loads((CONFIG / f"{motor}.toml").read_text(encoding="utf-8"))


def passa(motor, titulo, link="https://site.exemplo.org.br/x", fonte=None):
    m = MotorCanal.__new__(MotorCanal)
    m.cfg = Configuracao(**cfg(motor))
    m._lexico_fonte = next(f for f in m.cfg.fonte if f.nome == fonte).lexico if fonte else None
    return m._passa_lexico(titulo, "", link)


# ------------------------------------------------- MPT-GO: o número do edital conta na identidade do livro
def do_mpt(numero, procedimento, arq):
    return Achado(id=f"mptgo-{arq}", motor="mptgo-destinacao", encontrado_em="2026-12-31", link_divulgacao=MPT + arq, link_oficial=None,
                  titulo=f"Edital de destinação de recursos ou bens nº {numero} — {procedimento}",
                  dados={"uf": "GO", "orgao": "Ministério Público do Trabalho em Goiás (PRT 18ª Região)"})


A, B = do_mpt("010657.2025", "000221.2025.18.003-3", "aaa"), do_mpt("004369.2026", "000414.2024.18.003-9", "bbb")


def test_dois_editais_da_lista_do_mpt_sao_dois_livros(diario):
    """Os 30 editais da tabela caíam num livro só: o título só muda no número, e a chave tirava o número."""
    indice = Indice(None, MissaoOportunidades(), diario)
    (la, nova_a, _), (lb, nova_b, _) = indice.resolver(A), indice.resolver(B)
    assert nova_a and nova_b and la != lb


def test_o_mesmo_edital_do_mpt_volta_ao_mesmo_livro(diario):
    """O «arq=» do endereço é um código do site: se ele mudar, o edital continua sendo o mesmo."""
    indice = Indice(None, MissaoOportunidades(), diario)
    livro = indice.resolver(A)[0]
    assert indice.resolver(do_mpt("010657.2025", "000221.2025.18.003-3", "outro-codigo"))[:2] == (livro, False)


def test_o_numero_do_mpt_e_prova_de_outro_edital():
    fichas = [{"titulo": x.titulo, "fim": "2027-01-10"} for x in (A, B)]
    assert [set(numeros_do_edital(f)) for f in fichas] == [{"10657"}, {"4369"}]              # e não o do procedimento
    assert _prova_de_outro(*fichas)


def test_o_titulo_que_nao_e_da_tabela_do_mpt_segue_como_era():
    assert not generico(titulo_normal("Edital de destinação de recursos ou bens para entidades sociais de Anápolis"))


def test_a_tabela_do_mpt_pede_os_mais_novos():
    """Sem iSortingCols, o servidor da tabela (DataTables 1.9) não ordena: vinham os 30 mais antigos."""
    corpo = cfg("mptgo-destinacao")["fonte"][0]["cadeia"][1]["corpo"]
    assert corpo["iSortingCols"] == "1" and corpo["bSortable_1"] == "true" and (corpo["iSortCol_0"], corpo["sSortDir_0"]) == ("1", "desc")


# ------------------------------------------------- MPF: a região da página que existe
@pytest.mark.parametrize("url, arquivo", [("bens-para-doacao", "9f28ac412f48.html"), ("noticias", "a5c9af82cdc7.html")])
def test_a_regiao_lida_no_mpf_existe_na_pagina(url, arquivo):
    from selectolax.lexbor import LexborHTMLParser
    f = next(f for f in cfg("mpu-destinacao")["fonte"] if f["url"].endswith(f"/pr-go/{'transparencia/' if url != 'noticias' else ''}{url}"))
    no = LexborHTMLParser((PAGINAS / arquivo).read_text(encoding="utf-8", errors="replace")).css_first(f["seletor"])
    assert no is not None and len(" ".join(no.text(separator=" ").split())) > 200


# ------------------------------------------------- o ruído que o Chrome descartou, e o bom que fica
RUIM = [
    ("mptgo-destinacao", "Com recursos destinados pelo MPT-GO, novo hangar do Graer é inaugurado em Goiânia", ""),
    ("mptgo-destinacao", "Notificações por Edital", ""),
    ("mpu-destinacao", "pregao201511edital.pdf", ""),
    ("mpu-destinacao", "Edital de Chamamento 4ª CCR nº 04/2026 4ª CCR", ""),
    ("mpu-destinacao", "edital pdf 59a2191f", "https://www.mpf.mp.br/o-mpf/unidades/pr-sp/noticias/abertas-as-inscricoes-para-estagio-em-direito/edital-pdf"),
    ("mpgo-destinacao", "Marca do Projeto Destina (PDF)", ""),
    ("mpgo-destinacao", "Projeto Destina", "https://www.mpgo.mp.br/portal/system/images/W1siZiIs/V.jpg"),
    ("mpgo-destinacao", "Ato PGJ n. 93/2026 Institui o Cadastro ELAS, destinado a mulheres em situação de vulnerabilidade", ""),
    ("judiciario-tjgo", "12 - Edital Preliminar PCD Indeferido TJGO", ""),
    ("judiciario-tjgo", "04 - Edital Compilado", "https://www.tjgo.jus.br/files/concursos/servidoresserventuario/04-EDITAL.pdf"),
    ("judiciario-tjgo", "EDITAL | English translation", "https://dictionary.cambridge.org/dictionary/portuguese-english/edital"),
    ("judiciario-tjgo", "Comarca cadastra entidades para receber recursos", "https://www.tjmt.jus.br/noticias/2026/11/comarca"),
    ("novo-bancos-publicos", "programa gas do povo", ""),
    ("novo-bancos-publicos", "bnb selecao acoes fundo de investimento financeiro", ""),
    ("empresas-editais-incentivados", "oficinas do canto da primavera estao com as inscricoes abertas", ""),
    ("fundacoes-nacionais", "chamada cnpq fndct no 06 2026 universal", ""),
    ("fundacoes-nacionais", "inscricoes abertas", "https://fundoecos.org.br/status_edital/inscricoes-abertas/"),
    ("novo-fundacoes-institutos", "Confira os editais abertos para o mês de março - GIFE", ""),
    ("novo-fundacoes-institutos", "Baixe o pôster oficial do edital", ""),
    ("novo-internacional", "Big Bets Fellowships", ""),
    ("novo-internacional", "Recoverable Grants FAQ", ""),
]
BOM = [
    ("mptgo-destinacao", "Cadastro de órgãos e entidades para solicitação de bens e recursos oriundos de reversões", ""),
    ("mptgo-destinacao", "Edital de destinação de recursos ou bens nº 010657.2025 — 000221.2025.18.003-3", ""),
    ("mpu-destinacao", "bens e valores", "https://www.mpf.mp.br/o-mpf/unidades/pr-ap/transparencia/bens-e-valores"),
    ("mpu-destinacao", "Edital de doação de bens nº 02/2026", "https://www.mpf.mp.br/o-mpf/unidades/pr-go/noticias/edital"),
    ("mpgo-destinacao", "CADASTRAMENTO", "https://www.mpgo.mp.br/portal/conteudo/banco-de-cadastro-de-entidades"),
    ("mpgo-destinacao", "Ato PGJ n. 10/2027 Abre edital de cadastro para a destinação de valores", ""),
    ("judiciario-tjgo", "PDF EDITAL No 01/2026 - tjgo.jus.br", "https://www.tjgo.jus.br/files/2026/01%20-%20Janeiro/Edital%2001.2026%20Destinacao.pdf"),
    ("judiciario-tjgo", "Edital de Credenciamento N°001/2026 - Desenvolvimento Social", "https://goias.gov.br/social/edital-de-credenciamento-em-fluxo-continuo-n001-2026/"),
    ("judiciario-tjgo", "EDITAL 01/2026 - ABERTURA DE INSCRIÇÕES PARA CADASTRAMENTO DE ...", "https://assets.tjrn.jus.br/tjrn-site/edital012026.pdf"),
    ("novo-bancos-publicos", "Programa de Patrocínios 2027", ""),
    ("novo-bancos-publicos", "EDITAL DECHAMAMENTOPÚBLICOSRRF09 Nº 1, DE 27 DE OUTUBRO DE 2026", ""),
    ("empresas-editais-incentivados", "Chamamento Público nº 07/2026 - Secretaria Executiva (SE) | PRONAS/PCD", ""),
    ("fundacoes-nacionais", "Fundo Social da Sicredi abre inscrições", "https://www.sicredi.com.br/coop/cerrado-go/noticias/fundo-social-2027"),
    ("fundacoes-nacionais", "Inscrições para o Fundo Social 2027", "https://www.sicredi.com.br/coop/planaltocentral/noticias/fundo-social"),
    ("fundacoes-nacionais", "edital 50o 4o 2026 paisagens prioritarias", "https://fundoecos.org.br/edital/edital-50o-4o-2026/"),
    ("novo-fundacoes-institutos", "premio shell de teatro abre inscricoes para a categoria destaque nacional.html", "https://www.shell.com.br/imprensa/press-releases-2026/premio.html"),
    ("novo-internacional", "Call for projects 2027", "https://uefafoundation.org/news/call-for-projects-2027/"),
    ("novo-internacional", "Human Rights Fund 2027", "https://www.netherlandsandyou.nl/web/brazil/human-rights-fund"),
    ("novo-internacional", "Convocatoria de ayudas 2027", "https://www.ibermusicas.org/convocatoria"),
]


@pytest.mark.parametrize("motor, titulo, link", RUIM)
def test_o_que_o_chrome_descartou_nao_vira_livro(motor, titulo, link):
    assert not passa(motor, titulo, link or "https://site.exemplo.org.br/x")


@pytest.mark.parametrize("motor, titulo, link", BOM)
def test_o_bom_continua_entrando(motor, titulo, link):
    assert passa(motor, titulo, link or "https://site.exemplo.org.br/x")


# 31/12/2026 (a revisão adversária dos vetos de hoje, defeitos 22 a 32): o edital bom que os vetos tinham passado a barrar
GOIAS, BNDES = "https://goias.gov.br/", "https://www.bndes.gov.br/wps/portal/site/home/financiamento/produto/"
BOM_DA_REVISAO = [
    ("judiciario-tjgo", "edital de chamada pública nº 002/2026", "https://pncp.gov.br/pncp-api/v1/orgaos/01753722000180/compras/2026/176/arquivos/1"),
    ("judiciario-tjgo", "Edital de Chamamento Público 03/2027", "https://x.go.gov.br/licitacao/1"),
    ("judiciario-tjgo", "Edital de Chamamento Público MROSC 01/2027", "https://x.go.gov.br/licitacao/1"),
    ("judiciario-tjgo", "Edital de Chamamento Público 01/2027 - Lei 13.019/2014", "https://x.go.gov.br/licitacao/1"),
    ("judiciario-tjgo", "Edital de destinação de recursos de prestação pecuniária", "https://www.tjgo.jus.br/licitacao/edital.pdf"),
    ("judiciario-tjgo", "Edital de cadastramento de instituições para prestação pecuniária", "https://www.tjgo.jus.br/licitacao/edital.pdf"),
    ("judiciario-tjgo", "Edital de prestações pecuniárias 2027 - Comarca de Anápolis", "https://pncp.gov.br/pncp-api/v1/orgaos/1"),
    ("judiciario-tjgo", "EDITAL CHAMAMENTO PUBLICO DOACAO GRATUITA DE BENS", "https://sescgo.com.br/licitacao/1"),
    ("mpgo-destinacao", "Ato PGJ nº 14/2027 Abre edital para cadastro de OSCs", ""),
    ("mpgo-destinacao", "Ato PGJ nº 16/2027 Edital de seleção de projetos para o Fundo de Direitos Difusos", ""),
    ("mpgo-destinacao", "Ato PGJ 17/2027 Abre inscrições para projetos com recursos de TAC", ""),
    ("mpgo-destinacao", "Ato PGJ 18/2027 edital de cadastramento de instituições sem fins lucrativos", ""),
    ("empresas-editais-incentivados", "Edital do fundo da criança amplia em 15 dias inscrições para entidades", ""),
    ("empresas-editais-incentivados", "Programa Goyazes amplia em 30 dias prazo de inscrições", ""),
    ("empresas-editais-incentivados", "Convocação pública do Conselho Municipal do Idoso: chamamento de projetos ao Fundo do Idoso", ""),
    ("empresas-editais-incentivados", "Edital de convocação do Conselho Municipal da Criança para seleção de projetos FIA", ""),
    ("empresas-editais-incentivados", "Retificação do edital de chamamento público Conanda nº 1/2027", ""),
    ("empresas-editais-incentivados", "Retificação do edital de chamamento do Conanda para organizações da sociedade civil", ""),
    ("empresas-editais-incentivados", "Chamamento público Pronas recebe mais de 100 projetos", ""),
    ("empresas-editais-incentivados", "Edital de incubadoras sociais 2027", ""),
    ("empresas-editais-incentivados", "Secretaria esclarece dúvidas do edital de chamamento público Goyazes", ""),
    ("novo-bancos-publicos", "Programa Pontos de Cultura BB 2027", ""),
    ("novo-bancos-publicos", "Programa de pontos de cultura BNB", ""),
    ("novo-bancos-publicos", "Programa Pontos de Leitura - Edital 2027", ""),
    ("novo-bancos-publicos", "Aviso de alteração do edital de patrocínio 2027", ""),
    ("novo-bancos-publicos", "Aviso de alteração - Chamada Pública BNDES Sementes 2027", ""),
    ("novo-bancos-publicos", "Aviso de alteração - Edital CAIXA de Apoio ao Artesanato", ""),
    ("novo-bancos-publicos", "Programa de financiamento à infraestrutura social de entidades filantrópicas", ""),
    ("novo-bancos-publicos", "Edital de patrocínio ao automobilismo 2027", ""),
    ("mptgo-destinacao", "MPT-GO destina bens a entidades: prazo aberto até 30 de janeiro", ""),
    ("mptgo-destinacao", "MPT-GO destina recursos para projetos sociais: seleção pública aberta", ""),
    ("novo-internacional", "Funding FAQ: request for applications 2027", ""),
    ("novo-internacional", "Grant FAQ and application guidelines for NGOs", ""),
    ("novo-internacional", "Global Society Fellowship open call for NGOs", ""),
    ("novo-internacional", "International Fellowship for nonprofit leaders: grant applications open", ""),
    ("novo-fundacoes-institutos", "Edital Prêmio Fundação BB de Tecnologia Social", "https://www.fbb.org.br/documento/premio-tecnologia-social-regulamento-2027/"),
    *[("novo-bancos-publicos", t, "") for t in (
        "Programa CAIXA de Apoio ao Artesanato Brasileiro 2027", "Programa CAIXA de Apoio a Festivais de Teatro e Dança",
        "Programa de Ocupação dos Espaços da CAIXA Cultural 2027", "Programa CAIXA de Incentivo ao Esporte",
        "Programa de Adoção de Entidades Culturais", "programa bnb de cultura 2027", "programa bb de patrocinios 2027",
        "Programa Banco do Brasil Rouanet 2027/2028", "Edital de patrocínio 2027 - Diretoria de Marketing",
        "Edital de seleção de projetos sociais de entidades: mobilidade urbana e acessibilidade")],
    ("novo-bancos-publicos", "Chamada pública BNDES Periferias 7º ciclo", BNDES + "bndes-periferias"),
    ("novo-bancos-publicos", "Seleção pública BNDES Fundo Socioambiental projetos de entidades sem fins lucrativos", BNDES + "fundo-socioambiental"),
    *[("empresas-editais-incentivados", t, "") for t in (
        "edital de chamamento publico 01 2027 conselho municipal dos direitos da crianca e do adolescente fia",
        "Edital de Chamamento Público nº 03/2027 - Conselho Municipal dos Direitos da Pessoa Idosa - Fundo do Idoso",
        "Edital de chamamento público para execução de atividades esportivas por organizações da sociedade civil",
        "Edital Pontos de Cultura Goiás 2027 - Política Nacional Aldir Blanc",
        "Edital de patrocínio Equatorial Goiás para projetos culturais em Porangatu",
        "Retificação do edital de chamamento público do Goyazes - prazo prorrogado",
        "inscricoes para o programa goyazes encerram na proxima sexta",
        "Chamamento público para realização do Festival Internacional de Cinema Ambiental - FICA 2027",
        "Chamamento público de organização da sociedade civil para realizar o Canto da Primavera 2027",
        "Prefeitura de Quirinópolis abre inscrições para quatro editais da Política Nacional Aldir Blanc",
        "CulturaAparecida abre inscrições para editais da Lei Aldir Blanc nesta quarta-feira (11)")],
    ("fundacoes-nacionais", "edital de chamada publica de projetos gee 001 2026 programa de eficiencia energetica pee aneel", ""),
    ("fundacoes-nacionais", "Inscrições abertas", "https://www.fundacaotoyotadobrasil.org.br/edital-2027"),
    ("fundacoes-nacionais", "Chamada pública Instituto apoio a projetos de recuperação de nascentes bioinsumos agricultura familiar", ""),
    ("fundacoes-nacionais", "Edital Fundação Abrinq recebe inscrições - leilao solidario", ""),
    ("mpgo-destinacao", "Ato PGJ n. 12/2027 Institui o edital de cadastro de organizações da sociedade civil para receber recursos do Projeto Destina", ""),
    ("mpgo-destinacao", "Ato PGJ n. 13/2027 Abre chamamento público de projetos sociais", ""),
    ("mpgo-destinacao", "Edital de chamamento público 01/2027 para associações",
     "https://www.mpgo.mp.br/transparencia/licitacao_contratos_convenios/edital_chamamento_01_2027"),
    ("judiciario-tjgo", "Edital de Chamamento Público nº 02/2027 - organizações da sociedade civil - Senador Canedo",
     "https://senadorcanedo.go.gov.br/licitacao/edital-02-2027.pdf"),
    ("judiciario-tjgo", "Chamamento público entidades sociais MROSC Goiás",
     GOIAS + "social/wp-content/uploads/sites/24/licitacao/chamamento-publico/2027/edital.pdf"),
    ("judiciario-tjgo", "Edital de cadastramento de entidades", "https://www.tjgo.jus.br/licitacao/edital.pdf"),
    ("judiciario-tjgo", "Edital de destinação de recursos de prestação pecuniária às entidades de Anápolis",
     "https://pncp.gov.br/pncp-api/v1/orgaos/01067479000146/compras/2027/1/arquivos/1"),
    ("judiciario-tjgo", "Comarca de Luziânia abre edital: prestações pecuniárias financiam reforma de entidades", ""),
    ("mptgo-destinacao", "MPT-GO destina recursos a entidades sem fins lucrativos: veja como se inscrever no edital", ""),
    ("mptgo-destinacao", "Edital do MPT-GO viabiliza cadastro de entidades para receber bens", ""),
    ("mpu-destinacao", "Planilha de bens para doação - edital 03/2027 PR-GO", "https://www.mpf.mp.br/o-mpf/unidades/pr-go/transparencia/x"),
    ("mpu-destinacao", "Edital de chamamento de entidades", "https://www.mpdft.mp.br/portal/pdf/servicos/edital_01_2027.pdf"),
    ("novo-fundacoes-institutos", "Chamamento Público 2027/001 - edital completo", "https://fbb.org.br/documento/chamamento-publico-2027-001/"),
    ("novo-fundacoes-institutos", "Edital Fundação Banco do Brasil Ecoforte Redes 2027", "https://www.fbb.org.br/documento/edital-ecoforte-redes-2027/"),
    ("novo-internacional", "Call for proposals 2027 - guidelines and FAQ", ""),
    ("novo-internacional", "Global Fellowship and grants for grassroots organizations 2027", ""),
]
# e o ruído que motivou cada veto, que continua fora
RUIM_DA_REVISAO = [
    ("novo-bancos-publicos", "Programa Pontos BB", ""),
    ("novo-bancos-publicos", "Programa de Vantagens", ""),
    ("judiciario-tjgo", "Credenciamento de clínicas", "https://x.go.gov.br/licitacao/1"),
    ("empresas-editais-incentivados", "Pronas recebe mais de 100 projetos", ""),
    ("mpgo-destinacao", "Ato PGJ nº 20/2027 Designa promotores para a comissão", ""),
    ("mptgo-destinacao", "MPT destina recursos para compra de veículos da Polícia Civil", ""),
    ("novo-internacional", "Fellowship FAQ", ""),
    ("empresas-editais-incentivados", "governo de goias recebe premio pela lei aldir blanc", ""),
    ("novo-fundacoes-institutos", "Chamada da mandioca", "https://www.fbb.org.br/documento/cartilha-da-mandioca/"),
    ("novo-bancos-publicos", "Equipe de automobilismo do programa", ""),
    *[("novo-bancos-publicos", t, "") for t in (
        "programa pontos", "programa de vantagens nordeste mais", "programa de compliance publico pcp", "programa mpe fgo", "Todos os programas sociais",
        "acoes e programas.aspx", "avaliacao de politicas e programas", "monitoramento de programas projetos acoes e atividades",
        "programa de financiamento a infraestrutura sustentavel", "rede credenciada dos programas sociais", "selecao diretor funcef",
        "fic selecao rf longo prazo", "Edital da Seleção Pública FI 01/2026(PDF - 202 kB)", "AVISO DE ALTERAÇÃO DE EDITAL",
        "Chamada de projetos de mobilidade urbana sustentável para realização de estudos de pré-viabilidade")],
    ("novo-bancos-publicos", "programa de credito imobiliario", "https://www.bb.com.br/site/pra-voce/financiamentos/financiamento-imobiliario/x/"),
    *[("empresas-editais-incentivados", t, "") for t in (
        "2o festival internacional de cinema de goiania abre inscricoes para filmes de todos os generos",
        "9o anapolis festival de cinema esta com inscricoes abertas para oficinas e workshop",
        "Comunicado de Revogação do Edital do Conselho da Juventude", "Edital de Convocação Pública do Conselho Municipal da Juventude",
        "Edital de convocação do conselho municipal de promoção da igualdade racial", "Retificação do Edital nº 1/2026 (Eleição do Conanda)",
        "com opcoes para todas as idades governo de goias abre inscricoes para atividades esportivas em 2026",
        "goias amplia em 433 as inscricoes em atividades esportivas para pessoas com deficiencia",
        "governo de goias ajuda artistas de rua a realizarem inscricao na lei aldir blanc",
        "governo de goias recebe 6 282 inscricoes nos editais da lei aldir blanc",
        "governo de goias abre inscricoes para editais da lei paulo gustavo",
        "oficinas da mostra de teatro nacional de porangatu tenpo estao com as inscricoes abertas",
        "movimento reciclar abre inscricoes para voluntarios que atuarao no motogp brasil 2026",
        "secult goias abre inscricoes para oficina de pocket video", "inscricoes no programa goyazes serao paralisadas por 20 dias")],
    ("fundacoes-nacionais", "ANEEL Envia Ao TCU Edital Do Leilão De Transmissão Nº 01/2026", ""),
    ("fundacoes-nacionais", "bndes bioinsumos 2o ciclo chamada permanente", ""),
    ("mpgo-destinacao", "Ato SPGJAI n. 1/2026 Revoga o Ato SPGJAI n. 1/2025 e aprova o Edital do Regimento Interno", ""),
    ("mpgo-destinacao", "Edital de Chamamento de Interessados", "https://www.mpgo.mp.br/transparencia/licitacao_contratos_convenios/edital_chamamento_interessados"),
    ("judiciario-tjgo", "edital de credenciamento n. 02/2026", "https://pncp.gov.br/pncp-api/v1/orgaos/10514375000123/compras/2026/3/arquivos/2"),
    ("judiciario-tjgo", "GO OBJETO Contratação através de edital - DEMAE - Caldas Novas", "https://www.demae.go.gov.br/licitacao/arquivos/chamamento/001-2026/Edital.pdf"),
    ("judiciario-tjgo", "Edital INSTRUMENTO DE CHAMAMENTO PÚBLICO Nº 01/2026 ... organizações sociais",
     GOIAS + "saude/wp-content/uploads/sites/34/licitacao/chamamento-publico/2026/01-poli-mozarlandia/edital.pdf"),
    ("judiciario-tjgo", "Verbas de prestação pecuniária financiam reforma da Casa ... - TJGO", ""),
    ("mptgo-destinacao", "MPT/AL destina recursos para aquisição de veículos pela Vigilância da Saúde em Arapiraca", ""),
    ("mptgo-destinacao", "Destinação de recursos pelo MPT e Justiça do Trabalho viabiliza aquisição de dois veículos para a ABIN no Amazonas", ""),
    ("mpu-destinacao", "PLANILHA-DOACAO-BENS-NOVO.pdf", "https://www.mpf.mp.br/o-mpf/unidades/pr-ap/transparencia/arquivos/planilha-doacao-bens-novo.pdf"),
    ("mpu-destinacao", "Planilha de Custos e Formacao de Precos - Anexo II do Edital.xls", ""),
    ("mpu-destinacao", "Edital de projetos sociais", "https://www.mpdft.mp.br/portal/pdf/servicos/Caderno_BIM_MPDFT_Edicao_1_2020.pdf"),
    ("novo-fundacoes-institutos", "selecao participativa de variedades de mandioca na agricultura familiar",
     "https://fbb.org.br/documento/selecao-participativa-de-variedades-de-mandioca-na-agricultura-familiar/"),
    ("novo-internacional", "Ford Global Fellowship", ""),
    ("novo-internacional", "Fellowship Selection Criteria", ""),
]


@pytest.mark.parametrize("motor, titulo, link", BOM_DA_REVISAO)
def test_o_edital_bom_que_o_veto_de_hoje_barrava_volta_a_entrar(motor, titulo, link):
    assert passa(motor, titulo, link or "https://site.exemplo.org.br/x")


@pytest.mark.parametrize("motor, titulo, link", RUIM_DA_REVISAO)
def test_o_ruido_que_motivou_o_veto_continua_fora(motor, titulo, link):
    assert not passa(motor, titulo, link or "https://site.exemplo.org.br/x")


def test_a_noticia_de_outro_site_continua_fora():
    assert not passa("fundacoes-nacionais", "Fundação abre inscrições", "https://portal.exemplo.com.br/noticias/fundacao")
    assert not passa("novo-internacional", "Call for projects 2027", "https://site.exemplo.org/news/call")


# ------------------------------------------------- a busca aberta não empresta o órgão do motor a outro site
@pytest.mark.parametrize("link, orgao", [("https://www.senadorcanedo.go.gov.br/edital-1", None), ("https://www.tjgo.jus.br/files/2026/edital-1", "Tribunal de Justiça")])
def test_o_orgao_do_tribunal_so_vale_no_site_do_tribunal(tmp_path, link, orgao):
    m = MotorCanal(CONFIG / "judiciario-tjgo.toml", dados=tmp_path / "d", ponte=tmp_path / "p")
    m.cfg.leitura.documentos = m.cfg.leitura.paginas_dos_achados = m.cfg.leitura.seguir_oficial = False
    fonte = next(f for f in m.cfg.fonte if f.tipo == "metabusca")
    a = m._achado(fonte, Pista(link=link, titulo="Edital de seleção de projetos sociais", origem="busca"), 0)
    assert (a.dados["orgao"] or "").startswith(orgao) if orgao else a.dados["orgao"] is None
