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
