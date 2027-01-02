"""Item 3 do parecer dos motores (autorizado pela titular em 02/01/2027): o mapa do site traz primeiro as páginas mais novas.

Antes a leitura parava nos 2.000 primeiros endereços, na ordem do site: o WordPress escreve do mais velho para o mais novo, e no
site grande a página de ontem nunca era vista. Agora: os mapas internos mais novos abrem antes, tudo se junta, e só então se corta.
"""
from __future__ import annotations

import tomllib
from datetime import date, timedelta
from pathlib import Path

from eldorado.motores.descoberta.estrutura_site import MAPAS_INTERNOS, mapa_do_site

RAIZ = Path(__file__).resolve().parents[1]
MAPA = "https://cidade.exemplo/wp-sitemap.xml"


class _R:
    def __init__(self, texto: str):
        self.conteudo = texto.encode()


def _indice(*mapas) -> str:
    itens = "".join(f"<sitemap><loc>{m[0]}</loc>{f'<lastmod>{m[1]}</lastmod>' if m[1] else ''}</sitemap>" for m in mapas)
    return f'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{itens}</sitemapindex>'


def _paginas(*paginas) -> str:
    itens = "".join(f"<url><loc>{u}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>" for u, d in paginas)
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{itens}</urlset>'


def _ler(site: dict[str, str], pedidos: list[str] | None = None, **k):
    def buscar(u):
        if pedidos is not None:
            pedidos.append(u)
        return _R(site[u])
    return mapa_do_site(buscar, MAPA, **k)


def _post(n: int) -> str:
    return f"https://cidade.exemplo/publicacao-{n}/"


def _wordpress(total: int, datas: bool) -> dict[str, str]:
    """O site de `total` publicações como o WordPress o escreve: 2.000 por mapa, da mais velha para a mais nova, o índice sem data."""
    dia = lambda n: (date(2020, 1, 1) + timedelta(days=n // 3)).isoformat() if datas else None      # noqa: E731
    nomes = [f"https://cidade.exemplo/wp-sitemap-posts-post-{i + 1}.xml" for i in range((total + 1999) // 2000)]
    site = {MAPA: _indice(*((n, None) for n in nomes))}
    for i, nome in enumerate(nomes):
        site[nome] = _paginas(*((_post(n), dia(n)) for n in range(i * 2000 + 1, min(total, (i + 1) * 2000) + 1)))
    return site


def test_no_site_de_6500_paginas_a_mais_nova_sai_com_data_e_sem_data():
    for datas in (True, False):
        pistas = _ler(_wordpress(6500, datas))
        assert len(pistas) == 2000 and pistas[0].link == _post(6500), datas
        assert {p.link for p in pistas} == {_post(n) for n in range(4501, 6501)}, datas       # as 2.000 mais novas, e nenhuma velha


def test_o_mapa_unico_de_mais_de_2000_paginas_entrega_as_de_data_mais_nova():
    paginas = [(_post(n), (date(2020, 1, 1) + timedelta(days=n)).isoformat()) for n in range(3000)]
    pistas = _ler({MAPA: _paginas(*paginas)})
    assert len(pistas) == 2000 and pistas[0].link == _post(2999) and pistas[0].data == paginas[2999][1]
    assert _post(999) not in {p.link for p in pistas}


def test_no_indice_sem_data_abre_o_de_numero_maior_e_nenhuma_familia_fica_de_fora():
    """Com vinte mapas de publicações, os oito que cabem na leitura não são só deles: o mapa dos editais também abre. Os mapas de
    assunto e de autor, que só repetem páginas, ficam para o fim."""
    base = "https://cidade.exemplo/wp-sitemap-"
    nomes = [f"{base}posts-post-{n}.xml" for n in range(1, 21)] + [f"{base}posts-page-1.xml", f"{base}posts-edital-1.xml"]
    nomes += [f"{base}taxonomies-post_tag-{n}.xml" for n in range(1, 31)] + [f"{base}users-1.xml"]
    pedidos: list[str] = []
    site = {MAPA: _indice(*((n, None) for n in nomes)), **{n: _paginas((n.removesuffix(".xml"), None)) for n in nomes}}
    _ler(site, pedidos)
    abertos = [p.removeprefix(base) for p in pedidos[1:]]
    assert len(abertos) == MAPAS_INTERNOS and abertos[0] == "posts-post-20.xml"
    assert {"posts-page-1.xml", "posts-edital-1.xml", "posts-post-19.xml"} <= set(abertos)
    assert not [a for a in abertos if "taxonomies" in a or "users" in a]


def test_o_indice_com_a_mesma_data_em_tudo_tambem_abre_o_de_numero_maior():
    nomes = [f"https://cidade.exemplo/post-sitemap{n}.xml" for n in range(1, 11)]
    pedidos: list[str] = []
    _ler({MAPA: _indice(*((n, "2026-12-30") for n in nomes)), **{n: _paginas() for n in nomes}}, pedidos, mapas_internos=2)
    assert pedidos[1:] == [nomes[9], nomes[8]]


def test_a_data_do_mapa_interno_ordena_a_pagina_sem_data_mas_nao_vira_data_dela():
    velho, novo = "https://cidade.exemplo/a.xml", "https://cidade.exemplo/b.xml"
    site = {MAPA: _indice((velho, "2021-01-01"), (novo, "2026-12-30")),
            velho: _paginas(*((_post(n), None) for n in range(10))), novo: _paginas((_post(99), None))}
    pistas = _ler(site, limite=5)
    assert pistas[0].link == _post(99) and pistas[0].data is None


def test_a_pagina_sem_data_nao_some_num_mapa_com_datas():
    """No mapa misturado, a página sem data pode ser a nova: o corte guarda lugar para ela."""
    paginas = [(_post(n), "2024-05-10") for n in range(3000)] + [("https://cidade.exemplo/edital-sem-data/", None)]
    pistas = _ler({MAPA: _paginas(*paginas)})
    assert len(pistas) == 2000 and "https://cidade.exemplo/edital-sem-data/" in {p.link for p in pistas}


def test_o_endereco_repetido_ou_a_data_ilegivel_nao_gastam_nem_furam_a_fila():
    paginas = [(_post(1), "Mon, 01 Jan 2018"), (_post(2), "2026-12-30"), (_post(2), None), (_post(3), "2026-12-01")]
    pistas = _ler({MAPA: _paginas(*paginas)}, limite=3)
    assert [p.link for p in pistas] == [_post(2), _post(3), _post(1)] and pistas[0].data == "2026-12-30"


def test_o_filtro_de_endereco_da_fonte_vale_antes_do_corte():
    """A fonte que só quer a pasta dos editais não perde o lugar para as outras páginas do site; estas ainda preenchem o que sobra
    (a contagem das barradas e a suspeita de lista vazia continuam iguais)."""
    paginas = [(_post(n), "2026-12-30") for n in range(3000)] + [("https://cidade.exemplo/editais/antigo/", "2026-03-01")]
    pistas = _ler({MAPA: _paginas(*paginas)}, prefere=r"/editais/")
    assert pistas[0].link == "https://cidade.exemplo/editais/antigo/" and len(pistas) == 2000


def test_o_motor_passa_o_filtro_da_fonte_e_diz_a_data_da_pagina_mais_nova(tmp_path):
    from eldorado.motores.canal.motor import CfgFonte, MotorCanal
    site = {MAPA: _paginas(*((_post(n), "2026-12-30") for n in range(2500)), ("https://cidade.exemplo/editais/fomento/", "2026-12-01"))}
    m = MotorCanal.__new__(MotorCanal)
    m.relatorio = []
    m.escada = type("E", (), {"buscar": staticmethod(lambda u: _R(site[u]))})()
    f = CfgFonte(nome="Mapa", url=MAPA, tipo="mapa", filtro={"link": "/editais/"})
    assert [p.link for p in m._descobrir(f)] == ["https://cidade.exemplo/editais/fomento/"]
    assert any("2000 página(s)" in x and "2026-12-30" in x for x in m.relatorio)


def test_a_secretaria_de_esporte_de_goias_tem_a_lista_de_publicacoes_com_data():
    """O endereço já estava no repositório (estudos/interceptador_esg_radar.py) e respondeu com 101 itens na rodada de 01/01/2027."""
    d = tomllib.loads((RAIZ / "eldorado/motores/canal/config/estaduais-go-gov.toml").read_text(encoding="utf-8"))
    assert [f for f in d["fonte"] if f["url"] == "https://goias.gov.br/esporte/feed/" and f["tipo"] == "feed"]
    assert "https://goias.gov.br/esporte/feed/" in (RAIZ / "estudos/interceptador_esg_radar.py").read_text(encoding="utf-8")
