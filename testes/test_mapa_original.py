"""O mapa do site original (titular, 23/10/2026): as URLs novas do livro no site da origem confirmada."""
import threading
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from conftest import AGORA, ev

from eldorado.base.cerebro.originais import livros_com_origem
from eldorado.motores.canal.motor import MotorCanal
from eldorado.motores.descoberta import mapa_original as M

RECENTE, ANTIGA = (date.today() - timedelta(days=5)).isoformat(), "2024-03-01"
URLS = {"/editais/edital-de-chamamento-7-2026-fundo-de-apoio-a-cultura-anapolina/": RECENTE,
        "/wp-content/uploads/2026/10/regulamento-fundo-anapolina.pdf": RECENTE,
        "/noticias/festa-junina-no-parque/": RECENTE,
        "/editais/edital-3-2024-fundo-de-apoio-a-cultura-anapolina/": ANTIGA}


@pytest.fixture
def site():
    urls = dict(URLS)
    acessos = []

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            acessos.append(self.path)
            b = f"http://127.0.0.1:{srv.server_address[1]}"
            if self.path == "/robots.txt":
                corpo, tipo = f"User-agent: *\nSitemap: {b}/sitemap_index.xml\n".encode(), "text/plain"
            elif self.path == "/sitemap_index.xml":
                corpo, tipo = (f'<?xml version="1.0"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                               f'<sitemap><loc>{b}/post-sitemap.xml</loc></sitemap></sitemapindex>').encode(), "application/xml"
            elif self.path == "/post-sitemap.xml":
                corpo = ('<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
                         "".join(f"<url><loc>{b}{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls.items()) + "</urlset>").encode()
                tipo = "application/xml"
            elif self.path.startswith(("/editais/", "/noticias/", "/fundo")):
                corpo, tipo = ("<html><body><main><h1>Fundo de Apoio à Cultura Anapolina</h1><p>" + "Edital de chamamento público. " * 10 +
                               "</p></main></body></html>").encode(), "text/html; charset=utf-8"
            else:
                corpo, tipo = None, None
            self.send_response(200 if corpo else 404)
            self.send_header("Content-Type", tipo or "text/plain")
            self.end_headers()
            self.wfile.write(corpo or b"")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", urls, acessos
    srv.shutdown()


def motor(tmp_path):
    (tmp_path / "m.toml").write_text('[motor]\nid = "teste"\nnome = "t"\ncategoria = "c"\nfinalidade = "f"\n\n[[fonte]]\nnome = "x"\nurl = "http://127.0.0.1:9/x"\n'
                                     '\n[acesso]\ndegraus = ["api"]\nintervalo_s = 0\n', encoding="utf-8")
    m = MotorCanal(tmp_path / "m.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.escada.intervalo_padrao = 0
    return m


def test_relevancia_para_o_livro():
    pal = M.palavras_proprias("Fundo de Apoio à Cultura Anapolina — Edital de Chamamento nº 7/2026")
    assert "anapolina" in pal and "cultura" not in pal                                                          # setor não conta
    assert M.relevancia("https://x/editais/edital-7-2026-x/", pal, "7/2026").startswith("o número do edital")
    assert M.relevancia("https://x/up/regulamento-anapolina.pdf", pal, None).startswith("arquivo com palavra")
    assert M.relevancia("https://x/noticias/festa-junina/", pal, None) is None


def test_a_noticia_do_financiador_nao_e_edital():
    """22/12/2026 (auditoria): a primeira volta com a fila nova trouxe 10 notícias da Petrobras; 256 das 326 de sempre eram assim."""
    pal = M.palavras_proprias("Petrobras anuncia seleção de R$ 250 milhões para projetos de catadores")
    casa = "https://agencia.petrobras.com.br/w/"
    assert M.relevancia(casa + "negocio/petrobras-anuncia-r-33-bilhoes-em-investimentos-no-refino", pal, None) is None
    assert M.relevancia(casa + "negocio/petrobras-vai-ofertar-21-milhoes-de-m-de-gas-natural", pal, "2/2026") is None
    assert M.relevancia(casa + "sociedade/edital-anuncia-r-250-milhoes-para-catadores", pal, None).startswith("palavras do livro")


def test_mapa_do_site_original(site, tmp_path):
    base, urls, acessos = site
    m = motor(tmp_path)
    livro = {"id": "L", "titulo": "Fundo de Apoio à Cultura Anapolina — Edital de Chamamento nº 7/2026", "link_oficial": f"{base}/fundo", "numero": "7/2026"}
    a = m.vigiar_original(livro)
    entregues = {x.link_divulgacao.replace(base, "") for x in a}
    assert entregues == {"/editais/edital-de-chamamento-7-2026-fundo-de-apoio-a-cultura-anapolina/", "/wp-content/uploads/2026/10/regulamento-fundo-anapolina.pdf"}
    assert all(x.dados["livro_id"] == "L" and x.dados["origem"] == "mapa do site original" for x in a)
    n = len(acessos)
    assert m.vigiar_original(livro) == [] and len(acessos) == n                                                  # uma vez por semana
    urls["/editais/edital-de-chamamento-8-2027-fundo-de-apoio-a-cultura-anapolina/"] = ANTIGA                    # a próxima edição aparece
    novo = m.vigiar_original({**livro, "numero": None}, intervalo_dias=0)
    assert [x.link_divulgacao.replace(base, "") for x in novo] == ["/editais/edital-de-chamamento-8-2027-fundo-de-apoio-a-cultura-anapolina/"]
    assert m.vigiar_original(livro, intervalo_dias=0) == []                                                      # nada novo


def _pagina(corpo):
    return type("R", (), {"conteudo": corpo.encode()})()


def test_a_volta_ao_site_le_o_mais_novo_primeiro_e_nao_adivinha_enderecos():
    """22/12/2026 (auditoria): em produção, o site de 21 mapas gastava os 60 s nos 13 mais velhos, depois de 13 tentativas de
    endereços que não existem. O mais novo vem primeiro, e o site que declara o mapa não é adivinhado."""
    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
    pedidos = []

    def buscar(u):
        pedidos.append(u)
        if u.endswith("/robots.txt"):
            return _pagina("Sitemap: https://x.org/sitemap_index.xml")
        if u.endswith("/sitemap_index.xml"):
            nomes = [f"post-sitemap{n}" for n in range(1, 22)] + ["category-sitemap", "author-sitemap"]
            return _pagina(f"<sitemapindex {ns}>" + "".join(f"<sitemap><loc>https://x.org/{n}.xml</loc></sitemap>" for n in nomes) + "</sitemapindex>")
        n = u.rsplit("/", 1)[-1][:-4]
        return _pagina(f"<urlset {ns}><url><loc>https://x.org/{n}/pagina</loc><lastmod>2026-12-01</lastmod></url></urlset>")
    pistas, completa = M.urls_recentes(buscar, "https://x.org")
    assert pistas[0].link == "https://x.org/post-sitemap21/pagina" and len(pistas) == 8 and not completa
    assert len(pedidos) == 10 and not any("category" in p or "author" in p for p in pedidos)


def test_sem_mapa_declarado_tenta_os_enderecos_de_costume_ate_o_primeiro_que_abre():
    pedidos = []

    def buscar(u):
        pedidos.append(u)
        if u.endswith("/wp-sitemap.xml"):
            return _pagina('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://y.org/a</loc></url></urlset>')
        raise ValueError("status 404: a página não existe")
    pistas, completa = M.urls_recentes(buscar, "https://y.org")
    assert [p.link for p in pistas] == ["https://y.org/a"] and completa
    assert pedidos[-1].endswith("/wp-sitemap.xml"), "achado o mapa, não procura mais"


def test_o_site_fora_do_ar_nao_gasta_o_tempo_dos_outros():
    """22/12/2026 (auditoria): em produção, um único site municipal sem resposta gastou os 126 s da volta."""
    pedidos = []

    def buscar(u):
        pedidos.append(u)
        raise ValueError("z.org: nenhum degrau conseguiu (1 · API: passageiro (ConnectTimeout); P · ponte BR: bloqueado (fora da lista))")
    with pytest.raises(M.SiteForaDoAr):
        M.urls_recentes(buscar, "https://z.org")
    assert len(pedidos) == 1


def test_a_leitura_leve_nao_sobe_aos_navegadores_nem_repete():
    from eldorado.motores.acesso import escada as E
    usados = []

    def degrau(nome, falha=True):
        def buscar(self, url, tempo):
            usados.append((nome, tempo))
            if falha:
                raise E.Passageiro("tempo esgotado")
            return E.Resposta(url=url, status=200, tipo="application/xml", conteudo=b"<urlset/>" + b" " * 100)
        return type("D", (), {"nome": nome, "pesado": False, "buscar": buscar})()
    e = E.Escada([degrau("1 · API"), degrau("2 · leve"), degrau("5 · Camoufox", False)], intervalo_padrao=0, dormir=lambda s: None)
    with pytest.raises(E.Bloqueado):
        e.buscar("https://w.org/robots.txt", leves=True)
    assert usados == [("1 · API", E.TEMPO_LEVE_S), ("2 · leve", E.TEMPO_LEVE_S)]
    e.buscar("https://w.org/a")                                                                # a leitura normal sobe a escada e aprende
    usados.clear()
    e.buscar("https://w.org/robots.txt", leves=True)
    assert [n for n, _ in usados] == ["5 · Camoufox"], "o degrau que o site já ensinou vale na leitura leve"


def test_a_rede_escolhe_os_livros_com_origem_confirmada(gravador, bancos):
    evs = []
    for i, (_fase, origem) in enumerate((("preparacao", "confirmado"), ("arquivo", "confirmado"), ("arquivo", "candidato"))):
        lid = f"L{i}"
        evs += [ev("livro.criado", id=lid, missao="oportunidades", chave=lid, titulo=f"Edital nº {i}/2026 do Fundo", orgao="Secult", uf="GO",
                   link_oficial="https://goias.gov.br/x", estrela="sem", selo_livro="sem", informacoes_validadas=0, situacao="em trabalho",
                   criado_em=AGORA, atualizado_em=AGORA),
                ev("livro.decupado", livro_id=lid, validacao="aprovado", validado_em=AGORA, origem=origem, origem_motivo="t"),
                ev("livro.passagem", livro_id=lid, de=None, para="recepcao", em=AGORA, autorizado_por="regencia")]
    assert gravador.aplicar(evs).ok
    bancos["biblioteca"].execute("UPDATE passaporte SET fase = CASE livro_id WHEN 'L0' THEN 'preparacao' ELSE 'arquivo' END")
    assert [x["id"] for x in livros_com_origem(bancos["biblioteca"])] == ["L1", "L0"]                           # arquivados primeiro; candidato fora
