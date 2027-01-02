"""Revisão do item 3 (02/01/2027): no índice com datas, cada família de mapas tem a sua vez, e o mapa dos editais abre.

Antes o rodízio só valia no índice sem datas: com doze mapas de notícias mais novos, o mapa dos editais nunca era aberto.
"""
from __future__ import annotations

from eldorado.motores.descoberta.estrutura_site import MAPAS_INTERNOS, _mapas_do_mais_novo
from testes.test_sete_itens_0201_3 import MAPA, _indice, _ler, _paginas

B = "https://cidade.exemplo/"
EDITAL = f"{B}editais/chamamento-osc/"


def _site(datas: bool, por_mapa: int = 1000) -> dict[str, str]:
    """Doze mapas de notícias, todos mais novos que o mapa dos editais."""
    dia = lambda d: f"2026-12-{d:02d}" if datas else None      # noqa: E731
    site = {MAPA: _indice(*((f"{B}post-sitemap{n}.xml", dia(10 + n)) for n in range(1, 13)), (f"{B}editais-sitemap.xml", dia(5))),
            f"{B}editais-sitemap.xml": _paginas((EDITAL, dia(5)))}
    for n in range(1, 13):
        site[f"{B}post-sitemap{n}.xml"] = _paginas(*((f"{B}noticia-{n}-{j}/", dia(10 + n)) for j in range(por_mapa)))
    return site


def test_no_indice_com_datas_o_mapa_dos_editais_abre_e_o_edital_aparece():
    for datas in (True, False):
        pedidos: list[str] = []
        pistas = _ler(_site(datas, 2000), pedidos)
        assert f"{B}editais-sitemap.xml" in pedidos and len(pedidos) == 1 + MAPAS_INTERNOS, datas
        assert EDITAL in {p.link for p in pistas} and len(pistas) == 2000, datas      # nem o corte final o tira
        assert pistas[0].link.startswith(f"{B}noticia-12-"), datas                    # a mais nova continua na frente


def test_com_o_filtro_da_fonte_o_mapa_do_mesmo_nome_abre_primeiro():
    for datas in (True, False):
        for filtro in ("/editais/", r"/(?:editais|chamadas)/\d+", r"/edital-"):
            pedidos: list[str] = []
            _ler(_site(datas, 1), pedidos, prefere=filtro, mapas_internos=1)
            assert pedidos[1:] == [f"{B}editais-sitemap.xml"], (datas, filtro)


def test_o_nome_parecido_ou_o_mapa_de_assunto_nao_passa_na_frente():
    nomes = [f"{B}{n}" for n in ("post-sitemap.xml", "editorial-sitemap.xml", "editais_category-sitemap.xml", "wp-sitemap-posts-edital-1.xml")]
    for datas in (True, False):
        ordem = [u for u, _ in _mapas_do_mais_novo([(u, f"2026-12-{9 - i:02d}" if datas else None) for i, u in enumerate(nomes)], "/editais/")]
        assert ordem[0] == nomes[3] and ordem[-1] == nomes[2], datas
    # o filtro que exclui uma pasta não chama o mapa dela
    assert _mapas_do_mais_novo([(nomes[0], "2026-12-09"), (f"{B}noticias.xml", "2026-12-01")], r"^(?!.*noticias).*")[0][0] == nomes[0]


def test_na_virada_do_mes_o_mapa_do_mes_que_acabou_ainda_abre():
    """O índice por mês com muitas famílias paradas: o rodízio não pode trocar o mês de dezembro por oito mapas velhos."""
    velhas = [(f"{B}{n}-sitemap.xml", "2020-03-01") for n in ("galeria", "evento", "banner", "equipe", "video", "obra", "menu", "faq", "popup")]
    itens = [*velhas, (f"{B}sitemap-post-2026-12.xml", "2026-12-31"), (f"{B}sitemap-post-2027-01.xml", "2027-01-02"),
             (f"{B}sitemap-post-2026-11.xml", "2026-11-30")]
    ordem = [u for u, _ in _mapas_do_mais_novo(itens)]
    assert ordem[:2] == [f"{B}sitemap-post-2027-01.xml", f"{B}sitemap-post-2026-12.xml"]


def test_a_familia_parada_ha_anos_nao_tira_a_vez_das_noticias_novas():
    """Oito mapas de 2020 (equipe, galeria, banner…) tomavam seis das oito vagas, e os editais de meados de dezembro sumiam."""
    velhas = ("page", "evento", "time", "galeria", "video", "parceiro", "banner", "slide")
    site = {MAPA: _indice(*((f"{B}post-sitemap{n}.xml", f"2026-12-{10 + n}") for n in range(1, 13)), *((f"{B}{v}-sitemap.xml", "2020-01-01") for v in velhas))}
    for n in range(1, 13):
        site[f"{B}post-sitemap{n}.xml"] = _paginas((f"{B}edital-osc-{n}/", f"2026-12-{10 + n}"), *((f"{B}noticia-{n}-{j}/", f"2026-12-{10 + n}") for j in range(199)))
    for v in velhas:
        site[f"{B}{v}-sitemap.xml"] = _paginas((f"{B}{v}/", "2020-01-01"))
    pedidos: list[str] = []
    links = {p.link for p in _ler(site, pedidos)}
    assert pedidos[1:] == [f"{B}post-sitemap{n}.xml" for n in range(12, 4, -1)]
    assert {f"{B}edital-osc-{n}/" for n in range(5, 13)} <= links


def test_a_familia_recente_e_a_que_lembra_edital_continuam_com_a_vez():
    noticias = [(f"{B}post-sitemap{n}.xml", f"2026-12-{10 + n}") for n in range(1, 13)]
    for nome, dia in (("page", "2026-11-20"), ("edital", "2020-01-01"), ("chamadas", "2021-05-01"), ("oportunidade", "2019-01-01"), ("grants", None), ("projeto", "2026-10-15")):
        ordem = [u for u, _ in _mapas_do_mais_novo([*noticias, (f"{B}{nome}-sitemap.xml", dia)])]
        assert ordem.index(f"{B}{nome}-sitemap.xml") <= 2, nome
