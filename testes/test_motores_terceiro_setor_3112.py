"""31/12/2026 — os motores dos sites de divulgação do terceiro setor: cada correção do parecer com a sua trava (sem rede)."""
import tomllib
from datetime import timedelta
from pathlib import Path

import pytest

from eldorado.motores.acesso.escada import Indisponivel, Resposta
from eldorado.motores.canal.motor import MotorCanal, hoje_local
from eldorado.motores.descoberta import estrutura_site, fonte_oficial
from eldorado.motores.descoberta.fonte_oficial import candidatos
from eldorado.motores.descoberta.pistas import Pista

CFG = Path(__file__).resolve().parents[1] / "eldorado/motores/canal/config"
ARQUIVO = "https://objectstorage.sa-saopaulo-1.oraclecloud.com/p/{}/n/gr1/b/prosas-prod/o/arquivos/005/082/338/original/Edital_002.2026.pdf"
AMAZON = "https://prosas-prod-files.s3.sa-east-1.amazonaws.com/arquivos/004/680/724/original/Edital_20.2026.pdf?X-Amz-Date=20261101T181048Z&X-Amz-Expires=3600"


def _cfg(m):
    return tomllib.loads((CFG / f"{m}.toml").read_text(encoding="utf-8"))


class Site:
    ultimo_degrau = "1 · teste"

    def __init__(self, paginas):
        self.paginas = paginas

    def buscar(self, url, *a, **k):
        if url not in self.paginas:
            raise Indisponivel(f"{url}: a página não existe")
        return Resposta(url, 200, self.paginas[url].encode(), "text/html")


@pytest.fixture
def motor(tmp_path):
    def criar(m, paginas=None):
        novo = MotorCanal(CFG / f"{m}.toml", dados=tmp_path / m, ponte=tmp_path / "ponte")
        novo.escada = Site(paginas or {})
        return novo
    return criar


# ---------------------------------------------------------------- Prosas: a lista nova e o link oficial que fica
def test_a_central_do_prosas_no_endereco_novo_entrega_os_editais_de_outro_subdominio(motor):
    central = "https://centraldeeditais.prosas.com.br/"
    m = motor("site-prosas", {central: "<body><main><p>Editais abertos nesta semana, por ordem de prazo de inscrição.</p>"
              '<a href="https://prosas.com.br/editais/20111-edital-comunidade-viva">Edital Comunidade Viva 2027</a>'
              '<a href="/editais/20112">Prêmio Bairro Vivo</a><a href="https://www.instagram.com/editais">Edital no Instagram</a></main></body>'})
    f = next(f for f in m.cfg.fonte if f.url == central)
    assert f.papel == "principal" and {p.link for p in m._descobrir(f)} == {
        "https://prosas.com.br/editais/20111-edital-comunidade-viva", central + "editais/20112"}
    assert any("listagem-editais" in x.url for x in m.cfg.fonte)                                  # a lista antiga continua lida


def test_sem_links_de_so_vale_o_proprio_site_e_o_nome_parecido_nao_entra():
    h = '<a href="https://prosas.com.br/editais/1">Edital A</a><a href="https://notaseprosas.com.br/2">Edital B</a><a href="/3">Edital C</a>'
    ler = lambda **k: [p.titulo for p in estrutura_site.links(lambda u: Resposta(u, 200, h.encode(), "text/html"), "https://x.prosas.com.br/", **k)]  # noqa: E731
    assert ler() == ["Edital C"] and ler(tambem=["prosas.com.br"]) == ["Edital A", "Edital C"]


def test_a_tela_de_edicao_do_prosas_nao_e_o_link_oficial():
    editar = '<a href="https://prosas.com.br/users/oportunidades/18659-edital-rede-viva/editar">Editar edital</a>'
    assert candidatos(editar, "https://prosas.com.br/editais/18659?widget=true", "Edital Rede Viva") == []      # a própria página
    assert [c["url"] for c in candidatos(editar, "https://www.divulgador.org.br/noticia", "Edital Rede Viva")] == ["https://prosas.com.br/editais/18659"]


def test_o_arquivo_que_vence_da_lugar_a_pagina_do_edital():
    for a in (ARQUIVO.format("tok1"), AMAZON):
        assert fonte_oficial.endereco_que_fica(a, "https://prosas.com.br/editais/16593?widget=true") == "https://prosas.com.br/editais/16593"
        assert fonte_oficial.endereco_que_fica(a, "https://jornadaequatorial.prosas.com.br/") == "https://jornadaequatorial.prosas.com.br/"
        assert fonte_oficial.endereco_que_fica(a, "https://www.divulgador.org.br/noticia") == a                 # fora da plataforma, o arquivo é o que se tem
    assert fonte_oficial.endereco_que_fica("https://x.gov.br/edital.pdf", "https://prosas.com.br/editais/1") == "https://x.gov.br/edital.pdf"


def test_o_achado_do_prosas_guarda_a_pagina_publica_do_edital(motor):
    fim = f"{hoje_local() + timedelta(days=30):%d/%m/%Y}"
    pagina = "https://prosas.com.br/editais/20111?widget=true"
    texto = f"<body><h1>Edital Comunidade Viva</h1><p>Inscrições até {fim} para organizações da sociedade civil de todo o país.</p>"
    editar = '<a href="https://prosas.com.br/users/oportunidades/20111-edital/editar">Editar edital</a>'
    anexo = f'<a href="{ARQUIVO.format("tok1")}">Edital completo</a>'
    for extra in (editar, editar + anexo):
        m = motor("site-prosas", {pagina: texto + extra + "</body>", ARQUIVO.format("tok1"): f"<p>Edital. Inscrições até {fim}.</p>"})
        a = m._achado(m.cfg.fonte[0], Pista(titulo="Edital Comunidade Viva", link=pagina, origem="links da página"), 0)
        assert a is not None and a.link_oficial == "https://prosas.com.br/editais/20111"


# ---------------------------------------------------------------- a notícia antiga com o prazo de outra
def test_o_prazo_do_conteudo_relacionado_nao_renova_a_noticia_antiga(motor):
    fim = f"{hoje_local() + timedelta(days=20):%d/%m/%Y}"
    m = motor("site-rede-filantropia")
    p = Pista(titulo="Escola abre edital", link="https://filantropia.ong/informacao/x/", origem="metabusca", data="2015-10-19", extra={"data_lida_na_pagina": True})
    velha = {"paginas": [f"Inscrições até 20/10/2015.\nConteúdo relacionado\nPrêmio de outro instituto: inscrições até {fim}"]}
    nova = {"paginas": [f"Inscrições prorrogadas até {fim}.\nConteúdo relacionado\nOutra notícia"]}
    assert m._velha_pela_pagina(p, velha) and not m._velha_pela_pagina(p, nova)


# ---------------------------------------------------------------- os vetos: o que sai (descartado pelo Claude) e o que fica (válido)
SAI = {
    "site-prosas": ["EDITAL Nº03/2026-EVENTOS DEX/PROEC/UEMS", "EDITAL DE SELEÇÃO SIMPLIFICADA Nº 115/2026 - CONTADORES",
                    "Central de Editais Acessar Perfil CADASTRE-SE", "EDITAL DE CHAMAMENTO PÚBLICO Nº 002/2026 - PREMIAÇÃO DE PONTOS E PONTÕES - OURINHOS"],
    "site-mapa-osc": ["Edital Conjunto 008/2026 PROPPI-DEX/PROEC-UEMS de Fluxo Contínuo Incubadora Elos"],
    "site-escola-aberta-3setor": ["Cruz Vermelha SP abre inscrições para cursos de primeiros socorros",
                                  "BC Marketing abre inscrições para imersão que ajuda OSCs a planejar 2027"],
    "site-abcr": ["ABCR abre seleção para Lideranças dos Grupos Temáticos", "inscricoes abertas para o 7o congresso hemisferico de captacao de recursos",
                  "apesar da crise organizacao faz campanha pedindo doacao extra e fatura premio"],
    "gife": ["14 congresso gife 2027 salvador ba inscricoes abertas", "ethos abre inscricoes para premio de jornalismo", "andi recebe premio ibero americano"],
    "site-rede-filantropia": ["Paulistano abre inscrições para fellowship em hematologia", "TJ CE abre inscrições para níveis médio e superior",
                              "FIFE 2026 anuncia virada de lote de inscrições no fim de setembro"],
    "site-observatorio-terceiro-setor": ["Cultura de Doação", "Fundação amplia debate sobre juventudes com videocast sobre acesso a oportunidades"],
    "site-rit": ["Página 1/26 EDITAL FAPERJ Nº 21/2026", "Categoria: Chamadas abertas – Fapesc"],
    "site-i3s": ["Edital"],
    "site-idis": ["Novo estudo da Plataforma Conjunta analisa oportunidades de fortalecimento institucional", "Fundo de Fomento à Filantropia"],
    "site-editais-culturais": ["Divulgação do Seu Evento, Show, Prêmio, Concurso, Festival"],
}
FICA = {
    "site-prosas": ["EDITAL DE CHAMAMENTO PÚBLICO Nº 025/2026 SELEÇÃO DE PROJETO PARA FIRMAR TERMO DE EXECUÇÃO CULTURAL", "Edital Ambev Brasilidades 2026",
                    "Prêmio Educação para Gentileza e Generosidade 2026 Escolas", "Edital Empresa X para projetos sociais em Uberlândia"],
    "site-escola-aberta-3setor": ["Edital seleciona projetos de associações de pacientes", "Concurso abre inscrições para projetos sociais: edital"],
    "site-abcr": ["Prêmio Isabel Salgado destina R$ 975 mil a iniciativas sociais", "Zurich Seguros abre edital de programa de capacitação e mentoria"],
    "gife": ["Prêmio SIM à Igualdade Racial 2027: últimas inscrições", "premio eco recebe inscricoes"],
    "site-rede-filantropia": ["Amgen abre inscrições para apoio a projetos de associações de pacientes", "Edital com inscrições permanentemente abertas incentiva"],
    "site-observatorio-terceiro-setor": ["Campanha Abrace uma Causa abre inscrições para ajudar organizações a captar recursos"],
    "site-idis": ["Einstein e IDIS abrem inscrições para o programa Territórios em Rede"],
}


@pytest.mark.parametrize("m", SAI)
def test_o_que_nao_e_edital_sai_pelo_titulo_e_o_edital_fica(motor, m):
    mc = motor(m)
    for t in SAI[m]:
        assert not mc._passa_lexico(t, "", "https://exemplo.org.br/editais/x"), t
    for t in FICA.get(m, []):
        assert mc._passa_lexico(t, "", "https://exemplo.org.br/editais/x"), t


def test_as_paginas_comerciais_da_bussola_e_a_categoria_do_i3s_saem_pelo_endereco(motor):
    b = motor("bussola-social")
    casa = "https://www.bussolasocial.com.br/"
    for u in (casa + "solucoes/selecao-mais-criteriosa", casa + "servicos/analise-selecao", casa + "bussola-inscricoes", "https://bussolasocial.com.br/"):
        assert not b._passa_lexico("Seleção de projetos", "", u), u
    for u in ("https://blog.bussolasocial.com.br/editais-e-oportunidades/edital-social-porto", "https://investidor.bussolasocial.com.br/petrobras/editais/763"):
        assert b._passa_lexico("Edital Social: inscrições abertas", "", u), u
    assert not motor("site-i3s")._passa_lexico("Edital aberto", "", "https://i3s.org.br/category/edital/")


def test_a_bussola_le_o_blog_e_as_listas_dos_investidores():
    urls = {f["url"] for f in _cfg("bussola-social")["fonte"]}
    assert {"https://blog.bussolasocial.com.br/editais-e-oportunidades", "https://bussolasocial.com.br/bussola-editais"} <= urls
    assert any(u.startswith("https://investidor.bussolasocial.com.br/") and u.endswith("/editais") for u in urls)


def test_do_mapa_da_abcr_so_entram_os_editais(motor):
    mapa = "https://captadores.org.br/wp-sitemap.xml"
    loc = lambda c: f"<url><loc>https://captadores.org.br/{c}/</loc><lastmod>{hoje_local()}</lastmod></url>"  # noqa: E731
    m = motor("site-abcr", {mapa: f"<urlset>{loc('editais/fundo-novo-abre-edital')}{loc('noticias/gerais/premio-2018')}</urlset>"})
    assert [p.link for p in m._descobrir(next(f for f in m.cfg.fonte if f.tipo == "mapa"))] == ["https://captadores.org.br/editais/fundo-novo-abre-edital/"]
