"""A segunda leva de defeitos pequenos da coleta, 25/12/2026: a leitura que passava por boa sem ser, e a página boa que passava por recusada.

1. O mapa do site (a segunda etapa da R49): a página sem data levava a data da seguinte, e a seguinte, que era a nova, sumia; o mapa de 8.000
   páginas sem data prendia o motor por 23 segundos; e a página nova sem data, num mapa em que as outras têm, nunca era entregue.
2. O site que não responde à segunda etapa recebia cinco pedidos, cada um com o tempo inteiro de espera; e o que não tem mapa nem feed (173 dos
   275 domínios) aparecia todo dia como «sem mudança», sem que nada nele tivesse sido lido.
3. A página achada pelo endereço entrava com uma frase do meio do texto no lugar do título («Não há prova teórica. Os exames são práticos…»).
4. Quem aprendeu a cópia arquivada num dia ruim lia a cópia para sempre, sem que ninguém perguntasse ao site se ele tinha voltado.
5. A palavra «captcha» em qualquer canto da página (o formulário de contato, o aviso de cookies) fazia dela uma página de desafio, em todos os
   degraus, até no do computador da titular; e a página de desafio com outras palavras virava livro («Checking your browser...»)."""

import time
from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from test_manutencao_coleta_2412 import (  # noqa: F401 — o calendário é um cenário do pytest
    BASE,
    Degrau,
    Passagens,
    abre_quando,
    calendario,
    escada,
    fora_do_ar,
    lista,
    pagina,
    situacao,
)

from eldorado.motores.acesso import escada as ESC
from eldorado.motores.acesso.escada import Bloqueado, Indisponivel, Passageiro, Resposta, avaliar
from eldorado.motores.canal import motor as M
from eldorado.motores.canal.motor import MotorCanal
from eldorado.motores.descoberta import subpaginas as S

HOJE = date(2026, 12, 25)


# ----------------------------------------------------------------------------------------------------------------- 1. o mapa do site
def mapa(*paginas) -> bytes:
    return ("<urlset>" + "".join(f"<url><loc>https://s.org/{u}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>" for u, d in paginas) + "</urlset>").encode()


def novas(conteudo: bytes, vistas=()) -> tuple[dict[str, str | None], set[str]]:
    """(as páginas novas com a data de cada uma, o que fica na memória)."""
    pistas, memoria, _ = S.novas({"https://s.org/sitemap.xml": conteudo}.get, "s.org", HOJE, set(vistas))
    return {p.link.removeprefix("https://s.org/"): p.data for p in pistas}, set(memoria)


def test_a_pagina_sem_data_nao_leva_a_data_da_seguinte_nem_a_esconde():
    ontem = (HOJE - timedelta(days=1)).isoformat()
    achadas, _ = novas(mapa(("sobre", None), ("edital-07-2026", ontem), ("contato", None), ("edital-08-2026", ontem), ("edital-01-2024", "2024-03-01")))
    assert achadas == {"edital-07-2026": ontem, "edital-08-2026": ontem}


def test_a_pagina_nova_sem_data_num_mapa_com_datas_tambem_e_entregue():
    antigas = [("noticia", "2026-01-10"), ("edital-01-2026", None), ("sobre", None)]
    achadas, memoria = novas(mapa(*antigas))
    assert achadas == {} and memoria == {"https://s.org/edital-01-2026"}                        # a primeira leitura é a base
    achadas, memoria = novas(mapa(*antigas, ("edital-02-2026", None), ("quem-somos", None)), memoria)
    assert achadas == {"edital-02-2026": None} and "https://s.org/edital-02-2026" in memoria
    assert novas(mapa(*antigas, ("edital-02-2026", None)), memoria)[0] == {}                     # e uma vez só


def test_o_mapa_grande_sem_datas_nao_prende_o_motor():
    grande = mapa(*[(f"noticia-{i}", None) for i in range(8000)], ("edital-09-2026", None))
    inicio = time.monotonic()
    assert novas(grande, {"https://s.org/edital-08-2026"})[0] == {"edital-09-2026": None}
    assert time.monotonic() - inicio < 5                                                         # levava 23 segundos


def test_o_indice_sem_datas_abre_os_mapas_mais_novos():
    """O WordPress divide o mapa e numera do mais velho para o mais novo; sem a data no índice, abria os três primeiros."""
    filhos = ["page-sitemap.xml", *[f"post-sitemap{i}.xml" for i in range(1, 13)], "category-sitemap.xml"]
    indice = "<sitemapindex>" + "".join(f"<sitemap><loc>https://s.org/{f}</loc></sitemap>" for f in filhos) + "</sitemapindex>"
    paginas = {"https://s.org/sitemap.xml": indice.encode(), "https://s.org/post-sitemap12.xml": mapa(("edital-12-2026", HOJE.isoformat()))}
    pedidos: list[str] = []

    def ler(url):
        pedidos.append(url)
        return paginas.get(url)

    pistas, _, _ = S.novas(ler, "s.org", HOJE, set())
    assert [p.link for p in pistas] == ["https://s.org/edital-12-2026"]
    assert [u.rsplit("/", 1)[-1] for u in pedidos[-3:]] == ["post-sitemap12.xml", "post-sitemap11.xml", "post-sitemap10.xml"]


# --------------------------------------------------------------------------------------- 2. o site calado e o que não tem mapa nem feed
FONTE = '\n[[fonte]]\nnome = "Editais"\nurl = "https://s.org/editais"\ntipo = "pagina"\n'
SEGUNDA = "subpáginas · s.org"


def com_segunda_etapa(tmp_path, degrau, fontes: str = FONTE) -> MotorCanal:
    (tmp_path / "m.toml").write_text((BASE % fontes).replace("subpaginas = false", "subpaginas = true").replace("paginas_dos_achados = false",
                                                                                                               "paginas_dos_achados = true"), encoding="utf-8")
    m = MotorCanal(tmp_path / "m.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.escada = escada(degrau)
    return m


def so_a_pagina(resto):
    return lambda u: pagina(lista(1))(u) if u.endswith("/editais") else resto(u)


def calado(_u):
    raise Passageiro("ConnectTimeout: o site não respondeu")


def nao_existe(_u):
    raise Indisponivel("status 404: a página não existe")


def pedidos_da_segunda(d: Degrau, site: str = "https://s.org") -> list[str]:
    return [u.removeprefix(site) for u in d.pedidos if u.startswith(site) and any(x in u for x in ("robots", "sitemap", "feed", "rss"))]


def test_o_site_que_nao_responde_recebe_um_pedido_e_o_motivo_fica_escrito(tmp_path, calendario):  # noqa: F811
    d = Degrau("1 · API", so_a_pagina(calado))
    m = com_segunda_etapa(tmp_path, d)
    list(m.buscar(None))
    assert pedidos_da_segunda(d) == ["/robots.txt"]                                              # eram cinco, cada um com o tempo inteiro
    f = m.estado._fonte(SEGUNDA)
    assert f["situacao"] == "o site não respondeu à segunda etapa" and not f.get("sem_mudanca")
    list(com_segunda_etapa(tmp_path, d).buscar(None))
    assert pedidos_da_segunda(d) == ["/robots.txt"]                                              # não é falha a repetir em cada acionamento
    calendario.dia += timedelta(days=1)
    list(com_segunda_etapa(tmp_path, d).buscar(None))
    assert pedidos_da_segunda(d) == ["/robots.txt"] * 2                                          # e no dia seguinte ele é procurado de novo (R49)


def test_um_site_que_responde_nao_faz_o_calado_parecer_vivo(tmp_path, calendario):  # noqa: F811
    d = Degrau("1 · API", lambda u: nao_existe(u) if u.startswith("https://s.org") and not u.endswith("/editais") else so_a_pagina(calado)(u))
    m = com_segunda_etapa(tmp_path, d, FONTE + FONTE.replace("Editais", "Outra").replace("s.org", "t.org"))
    list(m.buscar(None))
    assert pedidos_da_segunda(d, "https://t.org") == ["/robots.txt"] and len(pedidos_da_segunda(d)) > 1
    assert situacao(m, "subpáginas · t.org") == "o site não respondeu à segunda etapa" and situacao(m, SEGUNDA) == "sem mapa do site nem feed"


@pytest.mark.parametrize("recusa", [fora_do_ar, nao_existe])
def test_o_site_que_so_recusa_o_robots_tem_o_mapa_lido(tmp_path, calendario, recusa):  # noqa: F811
    novo = mapa(("edital-de-chamamento-07-2026", calendario.dia.isoformat()))

    def site(u):
        if u.endswith("/sitemap.xml"):
            return Resposta(u, 200, novo, "application/xml")
        return pagina(lista(1))(u) if "/edital-de-chamamento" in u else recusa(u)

    m = com_segunda_etapa(tmp_path, Degrau("1 · API", so_a_pagina(site)))
    assert "https://s.org/edital-de-chamamento-07-2026" in [a.link_divulgacao for a in m.buscar(None)]
    assert situacao(m, SEGUNDA) == "lida"


def test_o_site_sem_mapa_nem_feed_nao_passa_por_sem_mudanca(tmp_path, calendario):  # noqa: F811
    m = com_segunda_etapa(tmp_path, Degrau("1 · API", so_a_pagina(nao_existe)))
    list(m.buscar(None))
    f = m.estado._fonte(SEGUNDA)
    assert f["situacao"] == "sem mapa do site nem feed" and not f.get("sem_mudanca") and f["leituras"] == 1 and not f.get("falhas")


def test_o_mapa_lido_sem_nada_novo_continua_sem_mudanca(tmp_path, calendario):  # noqa: F811
    velho = mapa(("edital-de-chamamento-01-2024", "2024-03-01"))
    site = so_a_pagina(lambda u: Resposta(u, 200, velho, "application/xml") if u.endswith("/sitemap.xml") else nao_existe(u))
    m = com_segunda_etapa(tmp_path, Degrau("1 · API", site))
    list(m.buscar(None))
    assert situacao(m, SEGUNDA) == "sem mudança"


# ----------------------------------------------------------------------------------------------------- 3. o título da página achada pelo endereço
@pytest.mark.parametrize("declarado, endereco, titulo", [
    ("Processo seletivo da 42 São Paulo 2027 - Rede Filantropia", "processo seletivo 42 sao paulo 2027", "Processo seletivo da 42 São Paulo 2027"),
    ("Prefeitura de Piracanjuba | Edital Aldir Blanc 2026: Fomento à Cultura", "edital aldir blanc fomento cultura", "Edital Aldir Blanc 2026: Fomento à Cultura"),
    ("Chamamento Público – Termo de Fomento – 02/2026 » Instituto X", "chamamento publico termo fomento 02 2026", "Chamamento Público – Termo de Fomento – 02/2026"),
    ("Secretaria de Estado da Cultura", "edital de fomento 07 2026", None),                      # o título do portal, igual em todas as páginas
    ("Notícias - Governo de Goiás", "edital de fomento 07 2026", None),
    ("Edital", "edital de fomento 07 2026", None),
    (None, "edital de fomento 07 2026", None),
])
def test_o_titulo_que_a_pagina_declara_vale_quando_fala_do_endereco(declarado, endereco, titulo):
    assert M._titulo_da_pagina(declarado, endereco) == titulo


def achado_da_segunda(tmp_path, calendario, html: str, monkeypatch=None, lido=None) -> str:  # noqa: F811
    novo = mapa(("edital-formacao-42-sao-paulo", calendario.dia.isoformat()))
    respostas = {"/sitemap.xml": novo, "/edital-formacao-42-sao-paulo": html.encode()}
    site = so_a_pagina(lambda u: Resposta(u, 200, respostas[u.removeprefix("https://s.org")], "text/html") if u.removeprefix("https://s.org") in respostas
                       else nao_existe(u))
    m = com_segunda_etapa(tmp_path, Degrau("1 · API", site))
    if lido is not None:
        de_verdade = m.leitura.ler
        monkeypatch.setattr(m.leitura, "ler", lambda c, u, *a, **k: lido if "42-sao" in u else de_verdade(c, u, *a, **k))
    return next(a.titulo for a in m.buscar(None) if "42-sao" in a.link_divulgacao)


MIOLO = "<h2>Dúvidas</h2><p>Não há prova teórica no edital. Os exames são práticos, e o edital explica cada etapa da formação.</p>" + "<p>Formação gratuita.</p>" * 30


def test_a_pagina_achada_pelo_endereco_entra_com_o_titulo_dela(tmp_path, calendario):  # noqa: F811
    html = f"<!doctype html><html><head><title>Edital da formação 42 São Paulo - Rede Filantropia</title></head><body>{MIOLO}</body></html>"
    assert achado_da_segunda(tmp_path, calendario, html) == "Edital da formação 42 São Paulo"


def test_sem_titulo_que_fale_do_assunto_vale_o_que_valia(tmp_path, calendario):  # noqa: F811
    html = f"<!doctype html><html><head><title>Rede Filantropia</title></head><body>{MIOLO}</body></html>"
    assert achado_da_segunda(tmp_path, calendario, html).startswith("Não há prova teórica no edital")


def test_o_nome_do_arquivo_de_quem_fez_o_pdf_nao_e_titulo(tmp_path, calendario, monkeypatch):  # noqa: F811
    texto = "EDITAL Nº 42/2026 — SELEÇÃO PARA A FORMAÇÃO SÃO PAULO\n" + "Texto do edital. " * 60
    lido = SimpleNamespace(tipo="pdf", sha256="a" * 64, leitor="pdf", alertas=[], paginas=[SimpleNamespace(numero=1, texto=texto)], texto=texto,
                           dados={"titulo": "Microsoft Word - edital formacao 42 sao paulo v7 final.docx"})
    assert achado_da_segunda(tmp_path, calendario, "%PDF-1.7 " + "o arquivo " * 9, monkeypatch, lido) == "EDITAL Nº 42/2026 — SELEÇÃO PARA A FORMAÇÃO SÃO PAULO"


# ----------------------------------------------------------------------------------------------------------- 4. a cópia arquivada e o site que voltou
class ComRelogio(Degrau):
    """O degrau que anota também o tempo que lhe deram."""

    def __init__(self, nome, responde):
        super().__init__(nome, responde)
        self.tempos = []

    def buscar(self, url, tempo):
        self.tempos.append(tempo)
        return super().buscar(url, tempo)


def test_a_copia_arquivada_nao_fica_no_lugar_do_site_que_voltou(tmp_path, monkeypatch):
    no_ar = [False]
    api, copia = ComRelogio("1 · API", abre_quando(no_ar)), Degrau("6 · cópia arquivada", pagina(lista(1)))
    p = Passagens(tmp_path, monkeypatch, api, ComRelogio("3 · navegador leve", fora_do_ar), copia)
    assert p.ler() == "6 · cópia arquivada"                                                      # o dia ruim ensinou a cópia
    api.tempos.clear()
    assert p.ler(24) == "6 · cópia arquivada" and api.tempos == [ESC.TEMPO_LEVE_S]               # o site é pedido antes, uma vez e depressa
    no_ar[0] = True
    assert p.ler(24) == "1 · API"                                                                # voltou: a leitura é a dele
    lidas = len(copia.pedidos)
    assert p.ler(24) == "1 · API" and len(copia.pedidos) == lidas                                # e o que se aprende é o site


def test_o_site_que_so_a_copia_tem_nao_acorda_o_navegador(tmp_path, monkeypatch):
    """O navegador pesa no computador do ciclo: antes da cópia, só os degraus simples perguntam ao site."""
    navegador = Degrau("3 · navegador leve", fora_do_ar)
    p = Passagens(tmp_path, monkeypatch, Degrau("1 · API", fora_do_ar), navegador, Degrau("6 · cópia arquivada", pagina(lista(1))))
    p.ler()
    navegador.pedidos.clear()
    assert p.ler(24) == p.ler(24) == "6 · cópia arquivada" and navegador.pedidos == []


# ------------------------------------------------------------------------------------------------------------ 5. a página boa e a página de desafio
TEXTO = "<p>Chamamento público para organizações da sociedade civil, com o termo de colaboração e o plano de trabalho.</p>" * 25
CAPTCHA_NUM_CANTO = {
    "o formulário da página": f"<html><head><script src='https://www.google.com/recaptcha/api.js'></script></head><body>{TEXTO}</body></html>",
    "a folha de estilo": f"<html><head><link href='/assets/captcha.css' rel='stylesheet'></head><body>{TEXTO}</body></html>",
    "o aviso de cookies": f"<html><body><div class='cookies'><b>_grecaptcha</b> Utilizado pelo ReCaptcha do Google</div>{TEXTO}</body></html>",
    "o programa do Cloudflare": f"<html><head><script src='/cdn-cgi/challenge-platform/scripts/jsd/main.js'></script></head><body>{TEXTO}</body></html>",
    "o programa do Cloudflare na página curta": "<html><body><script src='/cdn-cgi/challenge-platform/scripts/jsd/main.js'></script>" + TEXTO[:600] + "</body></html>",
}
DESAFIOS = {
    "Cloudflare": "<html><head><title>Just a moment...</title><script src='/cdn-cgi/challenge-platform/h/b/orchestrate/chl_page/v1'></script></head>"
                  "<body><p>Verifying you are human. This may take a few seconds. s.org needs to review the security of your connection before proceeding.</p></body></html>",
    "o navegador conferido": "<html><head><title>Checking your browser...</title></head><body><h1>Checking your browser before accessing the site</h1>"
                             "<p>This process is automatic. Your browser will redirect to your requested content shortly.</p></body></html>",
    "CloudFront": "<html><head><title>ERROR: The request could not be satisfied</title></head><body><h1>The request could not be satisfied.</h1>"
                  "<p>Request blocked. We can't connect to the server for this app or website at this time. Generated by cloudfront.</p></body></html>",
    "F5": "<html><head><title>Request Rejected</title></head><body>The requested URL was rejected. Please consult with your administrator. "
          "Your support ID is: 1234567890</body></html>",
    "o aviso comprido do Google": "<html><body><p>Our systems have detected unusual traffic from your computer network. This page checks to see if it's really "
                                  "you sending the requests, and not a robot. " + "Why did this happen? This page appears when Google automatically detects requests. " * 11
                                  + "</p></body></html>",
}


@pytest.mark.parametrize("onde", CAPTCHA_NUM_CANTO)
def test_a_palavra_captcha_num_canto_da_pagina_boa_nao_e_desafio(onde):
    avaliar(Resposta("https://s.org/editais", 200, CAPTCHA_NUM_CANTO[onde].encode(), "text/html"))


@pytest.mark.parametrize("de_quem", DESAFIOS)
def test_a_pagina_de_desafio_continua_reconhecida(de_quem):
    with pytest.raises(Bloqueado, match="desafio"):
        avaliar(Resposta("https://s.org/editais", 200, DESAFIOS[de_quem].encode(), "text/html"))
