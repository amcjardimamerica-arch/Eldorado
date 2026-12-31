"""31/12/2026 — o que a análise motor a motor achou no programa: cada defeito com a sua trava."""

from datetime import timedelta
from pathlib import Path

import pytest

from eldorado.motores.canal.motor import _prazo_vigente_no_texto as prazo
from eldorado.motores.canal.motor import hoje_local
from eldorado.motores.descoberta.fonte_oficial import candidatos
from eldorado.motores.leitura.atos import ato_do_endereco, recortar

RAIZ = Path(__file__).resolve().parents[1]
DIVULGADOR = "https://www.divulgador.exemplo.com.br/edital/cultura-viva"


def pagina(*links):
    return "<html><body>" + "".join(f'<a href="{h}">{t}</a>' for h, t in links) + "</body></html>"


def test_o_link_que_o_divulgador_chama_de_oficial_e_seguido():
    h = pagina(("https://www.secult.exemplo.mt.gov.br/-/cultura-viva-2027", "Link oficial"), ("https://www.finep.exemplo.gov.br/chamadas/789", "Página oficial do edital"))
    assert {c["url"] for c in candidatos(h, DIVULGADOR, "Cultura Viva")} == {"https://www.secult.exemplo.mt.gov.br/-/cultura-viva-2027",
                                                                             "https://www.finep.exemplo.gov.br/chamadas/789"}


@pytest.mark.parametrize("url", ["https://www.capta.org.br/edital/cultura-viva", "https://www.finep.exemplo.gov.br/", "https://www.divulgador.exemplo.com.br/oficial/1"])
def test_o_rotulo_nao_vale_para_outro_divulgador_pagina_inicial_nem_o_proprio_site(url):
    assert not candidatos(pagina((url, "Site oficial")), DIVULGADOR, "Cultura Viva")


def test_a_figura_do_anuncio_e_o_pdf_do_menu_nao_sao_o_edital():
    h = pagina(("https://site.exemplo.org.br/wp-content/uploads/2026/12/edital-cultura-viva.png", "edital cultura viva"),
               ("https://www.goiania.go.leg.br/institucional/presidentes-da-camara.pdf", "Presidentes"),
               ("https://site.exemplo.org.br/wp-content/uploads/2026/12/edital-cultura-viva.pdf", "Edital"))
    assert [c["url"][-4:] for c in candidatos(h, DIVULGADOR, "Câmara abre edital Cultura Viva")] == [".pdf"]


def test_o_prazo_e_reconhecido_nas_formas_em_que_os_sites_o_escrevem():
    d = hoje_local() + timedelta(days=30)
    pt = ("janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro").split()[d.month - 1]
    en = ("January February March April May June July August September October November December").split()[d.month - 1]
    es = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split()[d.month - 1]
    for t in (f"Inscrições até {d:%d/%m/%Y}", f"Inscrições até {d:%d/%m/%y}", f"Inscrições até {d:%d.%m.%Y}", f"inscrições até {d.day} de {pt} de {d.year}",
              f"Deadline: {d.day} {en} {d.year}", f"Deadline: {en} {d.day}, {d.year}", f"Fecha límite: {d.day} de {es} de {d.year}"):
        assert prazo(t) == d, t


def test_o_prazo_sem_o_ano_so_vale_com_a_data_da_publicacao():
    d = hoje_local() + timedelta(days=30)
    mes = ("janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro").split()[d.month - 1]
    t = f"Inscrições até {d.day} de {mes}"
    assert prazo(t) is None                                              # pode ser de qualquer ano
    assert prazo(t, publicado=(hoje_local() - timedelta(days=3)).isoformat()) == d
    assert prazo(t, publicado=(hoje_local() - timedelta(days=800)).isoformat()) is None       # a notícia antiga continua fora


DIARIO = """Município de Nova Roma
EDITAL DE CREDENCIAMENTO Nº 3/2026
O Fundo Municipal de Saúde de Nova Roma credencia prestadores de serviços médicos para a rede.
EDITAL DE CHAMAMENTO PÚBLICO Nº 9/2026
A Prefeitura de Alto Horizonte recebe propostas de organizações até 15/01/2027, na sede.
"""


def test_a_releitura_do_ato_nao_traz_o_edital_vizinho():
    assert [a["ordem"] for a in recortar(DIARIO)] == [1, 2]
    so = ato_do_endereco(DIARIO, "https://diario.exemplo/ed.pdf#ato-1", "Edital de Credenciamento nº 3/2026")
    assert "Nova Roma" in so and "Alto Horizonte" not in so and "15/01/2027" not in so
    assert ato_do_endereco(DIARIO, "https://diario.exemplo/ed.pdf#ato-1", "Festival de teatro de Anápolis") is None   # não é o mesmo ato: nada se lê
    assert ato_do_endereco(DIARIO, "https://diario.exemplo/ed.pdf#ato-7", "Edital de Credenciamento nº 3/2026") is None
    for f in ("eldorado/motores/pilotos/interceptador.py", "eldorado/motores/canal/motor.py"):
        assert "ato_do_endereco(" in (RAIZ / f).read_text(encoding="utf-8"), f


def livro(orgao, certificado):
    from eldorado.motores.pilotos.interceptador import Livro
    c = {"Órgão / financiador": {"situacao": "comprovado", "valor": certificado}} if certificado else {}
    return Livro("L-1", "Edital Conexões para Territórios Criativos", orgao, None, "https://divulgador.exemplo/x", "sem", None, c, set())


def _oficial(lv, url, texto="Edital Conexões para Territórios Criativos, inscrições abertas."):
    from eldorado.motores.leitura import leitores
    from eldorado.motores.pilotos.interceptador import Interceptador
    i = Interceptador.__new__(Interceptador)
    i.ia = None
    i._ler = lambda u, **_: (u, leitores.Leitura("html", "teste", "0" * 64, [leitores.Pagina(1, texto)]), b"")
    a = i._achado(lv, 1, [url])
    return a and a.link_oficial


def test_o_orgao_ja_certificado_reconhece_o_endereco_oficial():
    assert _oficial(livro(None, "Instituto Votorantim"), "https://www.institutovotorantim.org.br/editais/conexoes-territorios")
    assert not _oficial(livro(None, None), "https://www.institutovotorantim.org.br/editais/conexoes-territorios")
    assert not _oficial(livro(None, "Instituto Votorantim"), "https://www.institutovotorantim.org.br/")                       # a página inicial
    assert not _oficial(livro(None, "Instituto Votorantim"), "https://www.institutovotorantim.org.br/editais/x", "Vagas de estágio.")   # outro assunto
    assert not _oficial(livro(None, "Geledés Instituto da Mulher Negra"), "https://www.geledes.org.br/edital-conexoes-territorios/")    # o divulgador
