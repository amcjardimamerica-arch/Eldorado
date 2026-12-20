"""20/12/2026: o aprendizado da verificação externa da fila inteira no Claude no Chrome (listas 9 a 17, 166 livros).

Os casos são reais: o ruído medido no Chrome é barrado e o que o Chrome validou continua passando."""
import json
import re
import sqlite3
import tomllib
import unicodedata
from datetime import date
from pathlib import Path

from eldorado.base.cartorio import auditoria as A
from eldorado.base.cartorio import origem as O
from eldorado.base.missao import regras_portao as P
from eldorado.motores.pilotos import espiao as E

RAIZ = Path(__file__).resolve().parents[1]


def _sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def _lexicos(motor, fonte=None):
    cfg = tomllib.loads((RAIZ / "eldorado/motores/canal/config" / f"{motor}.toml").read_text(encoding="utf-8"))
    if fonte is None:
        return [cfg.get("lexico", {})]
    return [f["lexico"] for f in cfg.get("fonte", []) if f.get("nome", "").startswith(fonte) and f.get("lexico")]


def _casa(lista, texto):
    return any(re.search(_sa(x[3:]), _sa(texto), re.I) for x in lista if x.startswith("re:"))


def _passa(lx, titulo):
    return _casa(lx.get("termos", []), titulo) and not _casa(lx.get("vetos", []), titulo)


def test_espiao_barra_concurso_turismo_ebook_e_oferta_publica():
    for h in ("militares.estrategia.com", "guiaviajarmelhor.com.br", "oikoseditora.com.br", "ofertaspublicas.xpi.com.br",
              "siteempresas.bovespa.com.br", "www.querolicitacao.com.br", "ibram-eventos.com.br", "patrociniofacil.comunidades.net"):
        assert E.RUIDO_DOMINIO.search(h), h
    for c in ("/grantee/global-greengrants-fund/", "/en/global-engagement/institutional-partners/x", "/storage/ebooks/1436.pdf"):
        assert E.RUIDO_CAMINHO.search(c), c


def test_espiao_mantem_o_que_o_chrome_validou():
    for h in ("premiosim.org.br", "fundobrasil.org.br", "patrocinios-petrobras.optimytool.com", "ccfhfoundation.org", "sanofi.com.br"):
        assert not E.RUIDO_DOMINIO.search(h), h
    assert not E.RUIDO_CAMINHO.search("/regulamento")


def test_portao_barra_concurso_relatorio_resultado_e_fornecedor():
    casos = ["Concurso público IFG: técnico administrativo", "Relatório anual da ONG Zoé 2025", "Demonstrações Financeiras 2025",
             "Urutaí oficializa resultado do edital", "Petrobras divulga 140 projetos da Seleção Cultural 2026",
             "Cadastro de fornecedores", "Credenciamento de imprensa EXPOSIBRAM"]
    for t in casos:
        assert P.nao_e_oportunidade({"titulo": t, "url": "https://exemplo.org/x"}), t


def test_portao_mantem_os_validos_de_20_12():
    for t in ("Prêmio SIM à Igualdade Racial 2027", "16ª Mostra Ecofalante de Cinema — regulamento",
              "Edital Geral 2027: Fortalecendo as bases da democracia", "Cartilha do Prêmio Cidadania na Periferia",
              "Edital de Chamamento Público nº 001/2026 (republicação) SEMASDH"):
        assert P.nao_e_oportunidade({"titulo": t, "url": "https://exemplo.org/edital"}) is None, t


def test_divulgadores_novos_sao_indicio():
    for u in ("https://nossacausa.com/2026/12/edital", "https://www.otempo.com.br/politica/x", "https://musicadacidade.com.br/editais-abertos/x",
              "https://oglobo.globo.com/rio/noticia/2026/09/28/x"):
        assert O.eh_republicador(u), u


def test_mpgo_noticias_so_vira_livro_com_edital_cadastro_ou_inscricao():
    lx = _lexicos("mpgo-destinacao", "MP-GO — notícias")[0]
    assert not _passa(lx, "Operação Anjo da Guarda IV: MPGO cumpre mandados contra suspeito")
    assert not _passa(lx, "MPGO participa de ações de educação ambiental")
    assert not _passa(lx, "MPGO fortalece, por meio do Destina, entidades de Goiânia")
    assert _passa(lx, "MPGO abre cadastro de entidades para receber recursos do Destina")
    assert _passa(lx, "Edital de chamamento: inscrições de projetos para penas pecuniárias")


def test_fundacoes_institutos_alego_e_diarios():
    f = _lexicos("novo-fundacoes-institutos")[0]
    assert _casa(f["vetos_endereco"], "https://www.institutolocaliza.org/siteinst-localiza-ssr/vem-com-a-gente")
    assert _casa(f["vetos_endereco"], "https://www.institutoaocp.org.br/concursos/436")
    assert _casa(f["vetos"], "Relatório anual 2020")
    assert not _casa(f["vetos"], "Edital Instituto John Deere 2026")
    al = _lexicos("alego-pl")[0]
    assert _casa(al["vetos"], "Edital de convocação — concurso público 2025")
    assert not _casa(al["vetos"], "Projeto de lei sobre organizações da sociedade civil")
    di = _lexicos("novo-diarios-municipais-go")[0]
    assert _casa(di["vetos_pagina"], "TERMO DE FOMENTO QUE ENTRE SI CELEBRAM O MUNICIPIO DE INDIARA E A APAE")
    assert not _casa(di["vetos_pagina"], "EDITAL DE CHAMAMENTO PUBLICO para celebracao de termo de fomento")


def test_ano_do_prazo_pela_data_lida_na_pagina():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE achado (livro_id TEXT, publicado_em TEXT, link_oficial TEXT, link_divulgacao TEXT, dados TEXT)")
    con.executemany("INSERT INTO achado VALUES (?,?,?,?,?)", [
        ("L1", None, None, "https://www.institutocpfl.org.br/abre-inscricoes", json.dumps({"canivete": {"publicacao": "2022-09-01"}})),
        ("L2", None, None, "https://x.com.br/2026/03/10/edital", json.dumps({"canivete": {"publicacao": "lixo"}})),
        ("L3", "2026-05-01", None, "https://y.org/a", json.dumps({"canivete": {"publicacao": "2020-01-01"}}))])
    pub = A.publicacoes(con)
    assert pub["L1"] == "2022-09-01"           # a data lida na página: o "7 de outubro" sem ano é de 2022, encerrado
    assert pub["L2"] == "2026-03-10"           # sem data válida na página, a do endereço
    assert pub["L3"] == "2026-05-01"           # a da fonte vale mais
    ref = date.fromisoformat(pub["L1"])
    assert A.ler_prazo("até 7 de outubro", False, ref, date(2026, 12, 20))[0] == "encerrada"
