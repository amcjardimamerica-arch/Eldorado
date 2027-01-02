"""R156 e R157 (titular, 02/01/2027): o Legislativo também abre com os 25 últimos achados, sem painel atrás das colunas. As Arquivadas abrem com as 25 encerradas mais recentes; 100 ou todas, só a pedido, e sem pesar nas outras páginas."""
import functools
import http.server
import json
import shutil
import threading
from datetime import date, timedelta
from pathlib import Path

import pytest

from eldorado.base.painel.dados import arquivadas

P = Path("eldorado/base/painel/pagina")
HOJE = date.today()


def _itens(n=130):
    itens = [{"id": f"E{k:03d}", "titulo": f"Edital {k} <b>x</b>", "orgao": "Órgão", "uf": "GO" if k % 10 == 0 else "SP", "area": "Cultura", "inicio": None,
              "fim": (HOJE - timedelta(days=k + 2)).isoformat(), "url": "", "selo": "", "estado_export": "encerrado", "etapa": "arquivo"} for k in range(n)]
    return [{**itens[0], "id": "ADIANTE", "fim": "2111-01-01", "uf": "TO"}, {**itens[0], "id": "SEM-DATA", "fim": None}, *reversed(itens)]


def test_o_arquivo_de_toda_pagina_leva_so_as_25_encerradas_mais_recentes():
    tudo, resumo = arquivadas(_itens(), HOJE.isoformat() + "T10:00:00")
    assert [x["id"] for x in resumo["arquivados"]] == [f"E{k:03d}" for k in range(25)]                  # nem a de 2111 nem a sem data abrem a lista
    assert resumo["arquivados_total"] == len(tudo["itens"]) == 132 and [x["id"] for x in tudo["itens"][-2:]] == ["ADIANTE", "SEM-DATA"]
    assert resumo["arquivados_ufs"] == ["GO", "SP", "TO"] and resumo["arquivados_areas"] == ["Cultura"]
    assert arquivadas([], HOJE.isoformat())[1] == {"arquivados": [], "arquivados_total": 0, "arquivados_ufs": [], "arquivados_areas": []}


def test_a_geracao_do_site_separa_a_lista_inteira():
    d = Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")
    assert 'arquivos["arquivados.json"], _resumo = arquivadas([' in d and 'arquivos["fluxo_oportunidades.json"].update(_resumo)' in d
    assert '"encerrado": _f["arquivados_total"]' in d                                                  # a aba continua contando todas


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    sync = pytest.importorskip("playwright.sync_api")
    raiz = tmp_path_factory.mktemp("arquivadas")
    shutil.copytree(P, raiz, dirs_exist_ok=True)
    (raiz / "dados").mkdir(exist_ok=True)
    tudo, resumo = arquivadas(_itens(), HOJE.isoformat() + "T10:00:00")
    aberta = {"id": "MINHA", "titulo": "Edital em que me inscrevi", "orgao": "Órgão", "uf": "GO", "area": "Cultura", "inicio": None, "fim": (HOJE + timedelta(days=30)).isoformat()}
    fluxo = {"em": tudo["em"], "validacao": {"aplicada": True}, "itens_por_uf": {"GO": [aberta]}, **resumo}
    (raiz / "dados/fluxo_oportunidades.json").write_text(json.dumps(fluxo), encoding="utf-8")
    (raiz / "dados/arquivados.json").write_text(json.dumps(tudo), encoding="utf-8")
    casas = ["Câmara Municipal de Goiânia", "Assembleia Legislativa de Goiás (ALEGO)", "Congresso Nacional"]
    atos = [{"id": f"A{k}", "casa_nome": casas[2 if k < 110 else k % 3], "tipo": "Projeto de lei", "titulo": f"PL {k} <b>x</b>", "entidade": "", "autor": "", "numero": "",
             "apresentado_em": "2026-12-01", "url": "https://exemplo.org", "movimentacoes": []} for k in range(140)]
    leg = {"itens": atos, "por_casa": dict.fromkeys(casas, 1), "por_tipo": {"Projeto de lei": 140}}
    (raiz / "dados/legislativo.json").write_text(json.dumps(leg), encoding="utf-8")
    molde = (P.parent / "molde/dashboard-dados.json").read_text(encoding="utf-8")
    (raiz / "dashboard-dados.js").write_text(f"window.DADOS={molde};", encoding="utf-8")

    class Mudo(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Mudo, directory=str(raiz)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync.sync_playwright() as pw:
        try:
            nav = pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            srv.shutdown()
            pytest.skip(f"sem navegador: {str(e)[:80]}")
        yield nav, f"http://127.0.0.1:{srv.server_address[1]}/dashboard.html"
        nav.close()
    srv.shutdown()


@pytest.fixture
def abre(site):
    nav, url = site
    paginas = []

    def _abre(sem_lista=False):
        pg = nav.new_page(viewport={"width": 1366, "height": 768}, reduced_motion="reduce")
        paginas.append(pg)
        pg.pedidos = []
        pg.on("request", lambda r: pg.pedidos.append(r.url) if "arquivados.json" in r.url else None)
        for pesado in ("**/giroscopio/**", "**/fundo-serra.js*", *(["**/arquivados.json*"] if sem_lista else [])):
            pg.route(pesado, lambda r: r.abort())
        pg.set_default_timeout(12000)
        pg.goto(url)
        pg.add_style_tag(content="#dec-janela{display:none!important}")
        pg.wait_for_function("()=>window._FLUXO&&document.getElementById('ed-qtd')")
        pg.evaluate("()=>{document.getElementById('portao').classList.add('oculto');document.getElementById('app').classList.remove('oculto');mostra('editais')}")
        pg.click('[data-aba="encerrado"]')
        pg.wait_for_selector(".arq-mf")
        return pg

    yield _abre
    for pg in paginas:
        pg.close()


def _linhas(pg, n):
    pg.wait_for_function("n=>document.querySelectorAll('.arq-mf').length===n", arg=n)
    return pg.inner_text("#ed-legenda")


def test_abre_com_25_e_busca_o_resto_so_a_pedido(abre):
    pg = abre()
    assert "Mostrando 25 de 132" in _linhas(pg, 25) and pg.input_value("#ed-qtd") == "25"
    assert pg.locator("#ed-qtd option").evaluate_all("l=>l.map(o=>o.value)") == ["25", "100", "0"]
    assert pg.pedidos == [] and "Edital 0 <b>x</b>" in pg.locator(".arq-mf").first.inner_text()         # a mais recente, e o texto do edital nunca vira código
    pg.select_option("#ed-qtd", "100")
    assert "Mostrando 100 de 132" in _linhas(pg, 100)
    pg.select_option("#ed-qtd", "0")
    assert "Mostrando 132 de 132" in _linhas(pg, 132)
    pg.select_option("#ed-qtd", "25")
    _linhas(pg, 25)
    assert len(pg.pedidos) == 1                                                                        # a lista inteira é baixada uma vez só


def test_o_filtro_de_estado_procura_na_lista_inteira(abre):
    pg = abre()
    assert pg.locator("#ed-uf option").evaluate_all("l=>l.map(o=>o.value)") == ["", "GO", "SP", "TO"]    # o TO não está entre as 25 e pode ser escolhido
    pg.select_option("#ed-uf", "GO")
    assert "Mostrando 14 de 14" in _linhas(pg, 14)


def test_o_que_a_titular_marcou_nao_some_nas_25(abre):
    pg = abre()
    pg.evaluate("()=>localStorage.setItem('amc_decisoes',JSON.stringify({MINHA:{estado:'inscrito'}}))")
    pg.select_option("#ed-uf", "GO")
    pg.select_option("#ed-uf", "")
    _linhas(pg, 26)
    assert pg.locator(".arq-sep b").first.text_content() == "Marcadas por você" and "Edital em que me inscrevi" in pg.locator(".arq-mf").first.inner_text()


def test_sem_a_lista_inteira_a_pagina_avisa_e_mostra_as_recentes(abre):
    pg = abre(sem_lista=True)
    pg.select_option("#ed-qtd", "100")
    pg.wait_for_function("()=>/não carregou/.test(document.getElementById('ed-legenda').innerText)")
    assert pg.locator(".arq-mf").count() == 25


def _legislativo(abre):
    pg = abre()
    pg.click('[data-aba="legislativo"]')
    pg.wait_for_selector(".leg-ato")
    return pg


def test_o_legislativo_mostra_25_e_aumenta_a_pedido(abre):
    pg = _legislativo(abre)
    conta = lambda: (pg.locator(".leg-ato").count(), pg.inner_text("#leg-resumo"))  # noqa: E731
    assert pg.locator("#leg-qtd option").evaluate_all("l=>l.map(o=>o.value)") == ["25", "100", "0"] and pg.input_value("#leg-qtd") == "25"
    assert conta()[0] == 25 and "mostrando 25 de 140" in conta()[1] and "25 de 120 ato(s)" in pg.inner_text(".leg-n")
    assert "PL 0 <b>x</b>" in pg.locator(".leg-ato").first.inner_text()                                 # o mais recente primeiro, e nunca como código
    for valor, n in (("100", 100), ("0", 140), ("25", 25)):
        pg.select_option("#leg-qtd", valor)
        assert conta()[0] == n
    pg.select_option("#leg-casa", "Câmara Municipal de Goiânia")                                        # nenhum está entre os 25: o filtro procura em todos
    assert conta()[0] == 10 and "mostrando 10 de 10" in conta()[1]


def test_o_legislativo_nao_tampa_a_paisagem_nem_mostra_o_selo(abre):
    pg = _legislativo(abre)
    fundos = pg.evaluate("""()=>['leg-caixa','leg-lista','v-editais'].map(i=>{const c=getComputedStyle(document.getElementById(i));
        return [c.backgroundColor,c.backgroundImage,c.backdropFilter,c.boxShadow,c.borderTopWidth].join('|')})""")
    assert set(fundos) == {"rgba(0, 0, 0, 0)|none|none|none|0px"}
    assert pg.evaluate("()=>getComputedStyle(document.querySelector('.leg-topo h3')).color") == "rgb(11, 42, 107)"          # o título se lê no fundo claro
    pg.wait_for_selector('.selo-box[data-para="ed-grade"]', state="attached")
    assert pg.evaluate("()=>[...document.querySelectorAll('.selo-box')].every(s=>!s.offsetParent)")
    assert "lidos às" not in pg.inner_text("#v-editais")
