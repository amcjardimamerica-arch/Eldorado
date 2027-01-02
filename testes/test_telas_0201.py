"""R145, R146 e R147 (titular, 02/01/2027): o botão central menor, o calendário travado com filtro por tema e a leitura dupla na largura toda."""
import functools
import http.server
import json
import re
import shutil
import threading
from datetime import date, timedelta
from pathlib import Path

import pytest

P = Path("eldorado/base/painel/pagina")
PAG, CSS, FAROL = ((P / n).read_text(encoding="utf-8") for n in ("dashboard.html", "amc-menu.css", "farol-gestao.css"))
SJ = PAG[PAG.index('<div id="sj">'):PAG.index("</section>\n<section id=\"v-piloto-posto\"")]
CAL = PAG[PAG.index("  const CANON=["):PAG.index('$("sj-hoje").onclick=')]


def test_o_botao_central_menor_em_todas_as_paginas():
    """O tamanho mora num lugar só (amc-menu.css), que o Eldorado e o Farol carregam; nenhuma página o aumenta de volta."""
    assert "transform:scale(.7);transform-origin:50% 0" in CSS and "#amc-topo .pg{transform:scale(.46)}" in CSS
    assert all("amc-menu.css" in (P / n).read_text(encoding="utf-8") for n in ("dashboard.html", "farol.html"))
    for css in (CSS, FAROL, PAG):
        for regra, escala in re.findall(r"([^{}]*#amc-topo[^{}]*\.pg[^{} ]*)\{transform:(none|scale\([\d.]+\))", css):
            assert escala != "none" and float(escala[6:-1]) <= 0.7, regra


def test_as_letras_do_botao_menor_continuam_legiveis():
    botao, opcao = (float(re.search(rx, CSS).group(1)) for rx in (r"#amc-topo \.amc-main b\{font-size:([\d.]+)px", r"\.amc-sub \.amc-opt\.b3d\{font-size:([\d.]+)px"))
    assert botao * 0.7 >= 13.5 and opcao * 0.7 >= 12.5


def test_o_calendario_trava_o_objeto_e_so_a_lista_rola():
    assert "html:has(#v-calendario:not(.oculto)){overflow:hidden}" in PAG and "#sj{position:fixed;inset:0" in PAG
    assert "#sj #sj-lista{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain" in PAG


def test_o_filtro_por_tema_comeca_em_todos_e_nao_perde_edital():
    assert 'TEMA=""' in PAG and '<option value="">Todos os temas (${vale.length})</option>' in CAL and "return l.length?l:[GER[0]]" in CAL     # sem tema conhecido, Várias áreas
    assert "semFora(DOMES)" in CAL and "botaoFora(DOMES)" in CAL                                                       # R67: a um clique


def test_a_medida_do_mes_e_os_dias_que_faltam_continuam():
    for peca in ("for(let d=1;d<=nd;d++)", 'class="hj"', 'class="ult"', 'class="fx"', "falta(x.fim)", "${MES[mes].toLowerCase()}"):          # os dias que faltam: na caixa de baixo (R158)
        assert peca in CAL, peca


def test_o_campo_dos_dias_so_tem_dias():
    """Titular, 02/01/2027: «os dias do mês devem ter seu campo sem nome ou preenchimento de letras e informações, tendo somente os dias»."""
    assert "DSTQQSS" not in PAG and 'class="mais"' not in CAL
    regua = CAL[CAL.index('<div class="tira">'):CAL.index("cx.scrollTop=0")]
    assert 'class="par"' not in CAL and '"par"' not in CAL                                              # nenhum dia é pulado
    assert "nome(x)" not in regua and "br(x" not in regua


def test_a_leitura_dupla_usa_a_largura_toda_e_filtra():
    assert '<div id="s3-dupla-corpo">' in PAG and 'id="s3-dupla-corpo" class="ps"' not in PAG       # a classe «ps» prendia o corpo em 110 letras
    assert "Nada é liberado nem descartado por esta leitura" in PAG and 'aria-pressed' in PAG and "/^https?:/.test(x.documento" in PAG


@pytest.fixture(scope="module")
def tela(tmp_path_factory):
    """A página inteira num servidor local, com dados inventados e um navegador de verdade."""
    sync = pytest.importorskip("playwright.sync_api")
    raiz = tmp_path_factory.mktemp("site")
    shutil.copytree(P, raiz, dirs_exist_ok=True)
    (raiz / "dados").mkdir(exist_ok=True)
    hoje = date.today()
    fim = (date(hoje.year + hoje.month // 12, hoje.month % 12 + 1, 1) - timedelta(days=1)).isoformat()
    areas = ["Cultura", "Saúde; educação", "Meio ambiente", "assunto sem tema"]
    itens = [{"id": f"i{k}", "titulo": f"Edital {k} <b>x</b>", "orgao": "Órgão", "uf": "GO", "area": areas[k % 4], "inicio": None, "fim": fim,
              "checklist": {"Valor": {"s": "comprovado", "v": "R$ 10.000,50, em duas vezes"}, "Território": {"s": "comprovado", "v": "Senador Canedo"}}} for k in range(40)]
    vem = date.fromisoformat(fim) + timedelta(days=10)                                                        # abertos hoje, mas fecham no mês que vem
    itens += [{**itens[0], "id": f"v{k}", "titulo": f"Do mês que vem {k}", "inicio": hoje.isoformat(), "fim": (vem + timedelta(days=k)).isoformat()} for k in range(3)]
    (raiz / "dados/fluxo_oportunidades.json").write_text(json.dumps({"itens_por_uf": {"GO": itens}}), encoding="utf-8")
    lado = {"decisao": "pode", "motivo": "", "prazo": "", "anos": 0, "encerrado": False}
    grupos = ["discordam"] * 40 + ["sem prazo"] * 5 + ["concordam"] * 3
    dupla = [{"id": str(k), "titulo": f"Leitura {k} <img src=x>", "orgao": "Órgão", "documento": "javascript:alert(1)" if k else "https://exemplo.org", "na_divulgacao": False,
              "resultado": g, "divergencias": ["prazo"] if g == "discordam" else [], "sistema": lado, "ia": {**lado, "prazo": "2027-02-01"}, "provas": {"prazo": {"trecho": "até <i>1</i>", "existe": False}},
              "claude": None} for k, g in enumerate(grupos)]
    tot = {"lidos": 48, "concordam": 3, "discordam": 40, "sem_prazo": 5, "nao_abriram": 2, "aguardam_a_leitura_dupla": 0, "na_divulgacao": 0}
    (raiz / "dados/leitura_dupla.json").write_text(json.dumps({"totais": tot, "conferidos_pelo_claude": {}, "itens": dupla}), encoding="utf-8")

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
        pg = nav.new_page(viewport={"width": 1366, "height": 768}, reduced_motion="reduce")
        for pesado in ("**/giroscopio/**", "**/fundo-serra.js*"):                               # o 3D sem placa de vídeo prende o navegador do teste
            pg.route(pesado, lambda r: r.abort())
        pg.set_default_timeout(12000)
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/dashboard.html")
        pg.wait_for_load_state("networkidle")
        pg.add_style_tag(content="#dec-janela{display:none!important}")
        pg.evaluate("()=>{document.getElementById('portao').classList.add('oculto');document.getElementById('app').classList.remove('oculto')}")           # sem os outros dados do site, a entrada não abre sozinha
        yield pg
        nav.close()
    srv.shutdown()


def test_arquivo_que_falta_nao_trava_a_pagina(tela):
    """Sem dados/esquadrilha.json a página pedia o arquivo de novo na mesma hora, sem parar, e o navegador travava."""
    assert "if(window._ESQ) desenhaPostoPiloto(alvo)" in PAG
    pedidos = []
    tela.on("request", lambda r: pedidos.append(r.url) if "esquadrilha.json" in r.url else None)
    tela.evaluate("()=>{mostra('cartorio')}")
    tela.wait_for_timeout(1500)
    assert len(pedidos) <= 12, len(pedidos)


def toca(pg, seletor):
    """O clique pelo próprio elemento: sem placa de vídeo, o navegador do teste demora a dizer que a página parou de se mexer."""
    pg.eval_on_selector(seletor, "e=>e.click()")


def test_na_tela_de_verdade_a_pagina_nao_rola_e_o_filtro_funciona(tela):
    tela.evaluate("()=>{modulo('eldorado');mostra('calendario')}")
    tela.wait_for_function("()=>document.querySelectorAll('#sj .lin').length===40&&document.querySelector('#sj .palco').offsetHeight>0")
    topo = "()=>document.querySelector('#sj .palco').getBoundingClientRect().top"
    antes = tela.evaluate(topo)
    tela.mouse.move(1100, 400)
    tela.mouse.wheel(0, 400)
    tela.wait_for_function("()=>document.getElementById('sj-lista').scrollTop>100")
    tela.mouse.move(200, 500)
    tela.mouse.wheel(0, 900)
    assert tela.evaluate("()=>scrollY") == 0 and tela.evaluate(topo) == antes
    tela.evaluate("()=>{document.getElementById('sj-seg').focus();[...document.querySelectorAll('#sj .lin')].pop().focus();document.querySelector('#sj .destaque').scrollIntoView()}")
    assert tela.evaluate(topo) == antes and tela.evaluate("()=>document.querySelector('#sj .agenda').getBoundingClientRect().bottom<=innerHeight")      # nem o foco empurra o quadro
    for alvo in ("sj-ant", "sj-seg"):                                                       # nada por cima das setas do mês
        assert tela.evaluate("i=>{const b=document.getElementById(i).getBoundingClientRect();return document.elementFromPoint(b.x+b.width/2,b.y+b.height/2).id}", alvo) == alvo
    assert tela.input_value("#sj-tema") == "" and tela.evaluate("()=>document.querySelector('#sj-tema option').textContent") == "Todos os temas (40)"
    vistos = tela.evaluate("()=>{const c=document.getElementById('sj-lista');c.scrollTop=0;const r=c.getBoundingClientRect();return [...c.querySelectorAll('.lin')].filter(l=>{const b=l.getBoundingClientRect();return b.top>=r.top&&b.bottom<=r.bottom}).length}")
    assert vistos >= 7, vistos                                                              # em duas linhas, como a titular aprovou (R158)
    for tema, n in (("Cultura", 10), ("Educação", 10), ("Saúde", 10), ("Várias áreas", 10), ("", 40)):       # o de dois temas aparece nos dois
        tela.evaluate("v=>{const s=document.getElementById('sj-tema');s.value=v;s.dispatchEvent(new Event('change'))}", tema)
        assert tela.locator("#sj .lin").count() == n, tema
    assert "<b>" not in tela.inner_html("#sj .lin >> nth=0 >> .nome")
    tela.evaluate("()=>document.querySelector('#sj .lin').focus()")
    assert "R$ 10.000,50, em duas vezes" in tela.inner_text("#sj-info") and "R$" not in tela.inner_text("#sj-lista")       # o valor inteiro, só na caixa de baixo


@pytest.mark.parametrize(("larg", "alt"), [(1366, 768), (1920, 1080), (1280, 720)])
def test_o_objeto_3d_tem_o_tamanho_de_sempre(tela, larg, alt):
    """O giroscópio se enquadra pelo lado menor do quadro dele: a altura da janela menos 16, como antes de o objeto ser travado."""
    tela.set_viewport_size({"width": larg, "height": alt})
    tela.evaluate("()=>mostra('calendario')")
    tela.wait_for_function("a=>innerHeight===a&&document.querySelector('#sj .palco').offsetHeight===a-16", arg=alt, timeout=10000)   # a janela acabou de mudar de tamanho
    w, h = tela.evaluate("()=>{const q=document.getElementById('sj-objeto').getBoundingClientRect();return [q.width,q.height]}")
    nomes = tela.evaluate("""()=>[...document.querySelectorAll('#sj .gq')].every(g=>{const r=g.querySelector('.tira').getBoundingClientRect();
        return [...g.querySelectorAll('.nome,.onde')].every(t=>t.getBoundingClientRect().right<=r.left)&&g.querySelector('.tira').textContent===''})&&/^[\\d\\s]+$/.test(document.querySelector('#sj-dias .dd').textContent)""")
    tela.set_viewport_size({"width": 1366, "height": 768})
    assert h == alt - 16 and w >= h and nomes, (w, h, nomes)


@pytest.mark.parametrize(("larg", "alt"), [(1366, 768), (1920, 1080), (1280, 720)])
def test_todos_os_dias_do_mes_aparecem_e_o_titulo_fica_no_centro(tela, larg, alt):
    """Titular, 02/01/2027: «quero que cada dia seja mostrado e não resumido»; «o titulo calendário foi jogado para esquerda. volta para o local dele»."""
    tela.set_viewport_size({"width": larg, "height": alt})
    tela.evaluate("()=>mostra('calendario')")
    tela.wait_for_function("([l,a])=>innerWidth===l&&innerHeight===a&&document.querySelector('#sj .palco').offsetHeight===a-16&&document.querySelectorAll('#sj .lin').length", arg=[larg, alt], timeout=10000)
    m = tela.evaluate("""()=>{const r=q=>document.querySelector(q).getBoundingClientRect(),d=[...document.querySelectorAll('#sj-dias .dd b')],g=document.createRange();
        const nums=d.map(b=>{g.selectNodeContents(b);const q=g.getBoundingClientRect();return [q.left,q.right,getComputedStyle(b).visibility]});
        const t=r('#pv-titulo-txt'),a=r('#sj .agenda'),f=r('#pv-titulo'),x=r('#sj .destaque');
        return {dias:d.map(b=>+b.textContent),limpos:nums.every((n,i)=>n[2]==='visible'&&(!i||n[0]>=nums[i-1][1]+1)),centro:Math.abs((t.left+t.right)/2-innerWidth/2),folga:a.top-f.bottom,painel:a.width/innerWidth,esq:a.left/innerWidth,caixa:x.height>70&&x.bottom<=innerHeight}}""")
    tela.set_viewport_size({"width": 1366, "height": 768})
    hoje = date.today()
    ultimo = (date(hoje.year + hoje.month // 12, hoje.month % 12 + 1, 1) - timedelta(days=1)).day
    assert m["dias"] == list(range(1, ultimo + 1)) and m["limpos"], m
    assert m["centro"] < 12 and m["folga"] >= 0 and 0.38 < m["painel"] < 0.5 and m["esq"] >= 0.5 and m["caixa"], m                 # a janela não passa da metade da tela (R158)


def test_a_barra_de_prazo_nao_tem_texto_nenhum(tela):
    """Titular, 02/01/2027: a barra de prazo não deve ter texto dentro dela. Nem o número do último dia, nem conteúdo posto pelo estilo."""
    tela.evaluate("()=>mostra('calendario')")
    tela.wait_for_function("()=>document.querySelectorAll('#sj .lin').length")
    textos = tela.evaluate("""()=>[...document.querySelectorAll('#sj .tira,#sj .tira *')].flatMap(e=>[e.textContent.trim(),
        ...['::before','::after'].map(q=>getComputedStyle(e,q).content)]).filter(t=>!['','none','normal','""'].includes(t))""")
    assert tela.locator("#sj .tira .ult").count() and textos == [], textos[:5]


def test_a_rolagem_acaba_com_o_conteudo(tela):
    """O avião dos pilotos, parado lá embaixo na Bússola, esticava a rolagem das Oportunidades abertas muito além do conteúdo."""
    tela.evaluate("()=>{modulo('eldorado');mostra('bussola');const d=document.createElement('div');d.className='pil-aviao-vivo';d.id='aviao-teste';d.style.top='60000px';document.body.append(d)}")
    tela.wait_for_function("()=>document.documentElement.scrollHeight>60000")                       # o defeito, provocado
    assert "Identidade visual provis" not in PAG
    for pagina in ("editais", "inicio", "cartorio"):
        tela.evaluate("v=>mostra(v)", pagina)
        tela.wait_for_function("v=>!document.getElementById('v-'+v).classList.contains('oculto')", arg=pagina)
        sobra = tela.evaluate("()=>document.documentElement.scrollHeight-Math.max(innerHeight,document.getElementById('app').getBoundingClientRect().bottom+scrollY)")
        assert sobra <= 2, (pagina, sobra)
    tela.evaluate("()=>document.getElementById('aviao-teste').remove()")


def test_os_avioes_dos_pilotos_nao_abrem_rolagem_para_o_lado(tela):
    """02/01/2027: na ponta direita do trajeto, o balão do avião (mesmo invisível) passava da margem e a tela andava para o lado."""
    tela.evaluate("()=>{modulo('eldorado');mostra('bussola')}")
    tela.wait_for_function("()=>{const l=document.getElementById('mt-lista');return l&&l.offsetParent&&l.offsetWidth>0}")
    medidas = tela.evaluate("""async()=>{
      const L=document.documentElement, lista=document.getElementById('mt-lista'), agora=()=>new Date().toISOString(), saida=[];
      const linha=id=>{ let x=lista.querySelector(`[data-id="${id}"]`); if(!x){ x=document.createElement('div'); x.className='mt-item'; x.dataset.id=id; x.style.height='90px'; lista.append(x); } };
      for(const id of ['do-goias','piloto-interceptador']) linha(id);
      window._POS={estado:'em_voo',atualizado_em:agora(),missao:{motor:'do-goias',tipo:'resgate',alvo_titulo:'Um título bem comprido de edital, '.repeat(3)}};
      window._INT_VIVO={estado:'em_voo',atualizado_em:agora(),etapa:'lendo o edital',alvo:{titulo:'Um título bem comprido de edital, '.repeat(3)}};
      atualizarAviao(); atualizarAviaoInterceptador();
      for(const d of document.querySelectorAll('.pil-aviao-vivo')) for(const ponta of [0,.9999]){
        d.getAnimations().forEach(a=>{ a.pause(); a.currentTime=a.effect.getTiming().duration*ponta; });
        const q=d.getBoundingClientRect(), b=d.querySelector('.pil-balao').getBoundingClientRect();
        saida.push([d.id,L.scrollWidth-L.clientWidth,Math.min(q.left,b.left)>=0,Math.max(q.right,b.right)<=L.clientWidth]); }
      window._POS=null; window._INT_VIVO=null; atualizarAviao(); atualizarAviaoInterceptador(); return saida; }""")
    assert {m[0] for m in medidas} == {"pil-aviao-vivo", "int-aviao-vivo"} and len(medidas) == 4
    assert all(m[1:] == [0, True, True] for m in medidas), medidas


def test_na_tela_de_verdade_a_leitura_dupla_ocupa_a_janela(tela):
    tela.evaluate("()=>mostra('cartorio')")
    tela.wait_for_function("()=>{const l=document.querySelectorAll('#ld-lista .ld-l');return l.length===30&&l[0].offsetHeight>0}")
    larg = tela.evaluate("()=>{const p=document.getElementById('s3-dupla'),s=getComputedStyle(p),u=p.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight);return ['.ld-k','#ld-lista'].map(q=>p.querySelector(q).getBoundingClientRect().width/u)}")
    assert min(larg) > 0.98, larg
    assert tela.locator("#ld-lista .ld-l").count() == 30
    toca(tela, "#s3-dupla .ld-mais")
    assert tela.locator("#ld-lista .ld-l").count() == 40
    toca(tela, "#s3-dupla .ld-b")
    assert tela.locator("#s3-dupla .ld-p >> nth=0").is_visible() and tela.locator("#s3-dupla :is(img,blockquote i)").count() == 0
    assert tela.locator('#ld-lista a[href^="javascript"]').count() == 0
    toca(tela, '#s3-dupla [data-r="concordam"]')
    assert tela.locator("#ld-lista .ld-l").count() == 3


def _no_node(codigo: str):
    """Roda no Node os trechos verdadeiros da página que classificam o tema e mostram o valor."""
    import json
    import shutil
    import subprocess
    if not shutil.which("node"):
        pytest.skip("sem o Node aqui")
    i = PAG.index('  const CANON=[["Cultura"')
    temas = PAG[i:PAG.index("  const hoje=new Date()", i)]
    j = PAG.index("  const nome=x=>{const t=String(x.titulo")
    valor = PAG[j:PAG.index("  const alinha=", j)]
    r = subprocess.run(["node", "-e", temas + valor + f"\nconsole.log(JSON.stringify({codigo}))"], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[-400:]
    return json.loads(r.stdout)


def test_o_tema_nao_sai_de_pedaco_de_palavra():
    """Agricultura não é Cultura, deficiência e eficiência não são Ciência, resíduos sólidos não são idosos; e a área inteira conta, não só as 120 primeiras letras."""
    t = _no_node("""['agricultura familiar','Pessoa com deficiência','eficiência energética','resíduos sólidos','Inclusão social e produtiva','cultura, ciência e pessoas idosas']
      .map(a=>temas({area:a})).concat([temas({area:'Cultura',checklist:{'Área de atuação':{v:'Cultura; Saúde'}}})])""")
    assert t[0] == ["Segurança alimentar"] and t[1] == ["Pessoa com deficiência"]
    assert t[2] == ["Meio ambiente"] or "Ciência e tecnologia" not in t[2]
    assert "Pessoa idosa" not in t[3] and t[4] == ["Trabalho e renda"]
    assert t[5] == ["Cultura", "Ciência e tecnologia", "Pessoa idosa"] and t[6] == ["Cultura", "Saúde"]


def test_o_valor_nunca_e_cortado_no_meio_do_numero():
    """A linha não traz o valor (R158); a caixa de baixo mostra o valor inteiro, como está no livro, e só o comprovado."""
    v = _no_node("""[['R$ 75.000,00','comprovado'],['valor global estimado para a parceria de R$ 1.104.000,00','comprovado'],['R$ 5','pendente']]
      .map(([v,s])=>valor({checklist:{Valor:{s,v}}}))""")
    assert v == ["R$ 75.000,00", "valor global estimado para a parceria de R$ 1.104.000,00", ""]


def test_cada_mes_mostra_todos_os_que_fecham_nele_e_so_eles(tela):
    """Titular, 02/01/2027: «tendo sempre como premissa a data de encerramento dentro do mês para mostrar todas que fecham naquele mês»."""
    tela.evaluate("()=>{mostra('calendario');document.getElementById('sj-hoje').click()}")
    nomes = "()=>[...document.querySelectorAll('#sj .lin .nome')].map(e=>e.textContent)"
    deste = tela.evaluate(nomes)
    toca(tela, "#sj-seg")
    seguinte, rotulo = tela.evaluate(nomes), tela.inner_text("#sj-dias .rot")
    toca(tela, "#sj-hoje")
    assert len(deste) == 40 and not any("mês que vem" in n for n in deste)
    assert seguinte == [f"Do mês que vem {k}" for k in range(3)] and rotulo.startswith("3 editais fecham em"), (seguinte, rotulo)


def test_o_clique_no_edital_e_na_barra_dele_abre_o_livro(tela):
    """Titular, 02/01/2027: «abrir o livro da oportunidade ao clicar no indicador dela». O nome e a barra do prazo, na altura dele, abrem o mesmo livro."""
    tela.evaluate("()=>{mostra('calendario');document.getElementById('sj-hoje').click()}")
    tela.wait_for_function("()=>{const l=document.querySelectorAll('#sj .lin')[3];return l&&l.offsetHeight>0}")
    tela.evaluate("()=>{window._ficha=window.fichaOportunidade;window._abertos=[];window.fichaOportunidade=x=>{window._abertos.push(x.id)}}")
    pontos = tela.evaluate("""()=>{const l=document.querySelectorAll('#sj .lin')[3],r=l.getBoundingClientRect(),b=l.closest('.gq').querySelector('.tira').getBoundingClientRect();return [[r.left+40,r.top+20],[b.right-20,r.top+20]]}""")
    for x, y in pontos:
        tela.mouse.click(x, y)
    tela.evaluate("()=>document.querySelectorAll('#sj .lin')[3].focus()")
    tela.keyboard.press("Enter")
    abertos = tela.evaluate("()=>{window.fichaOportunidade=window._ficha;return window._abertos}")
    assert len(abertos) == 3 and len(set(abertos)) == 1, abertos


def test_cada_edital_em_duas_linhas_com_o_nome_a_area_e_a_cidade(tela):
    """Titular, 02/01/2027: o nome na primeira linha; embaixo, a área e o lugar com a cidade abreviada; sem data, sem dias e sem valor."""
    tela.evaluate("()=>mostra('calendario')")
    tela.wait_for_function("()=>{const b=document.querySelector('#sj .sj-ar');return b&&b.textContent}")
    altura, onde, inteira = tela.evaluate("()=>{const l=document.querySelector('#sj .lin');return [l.offsetHeight,l.querySelector('.onde').textContent,l.title]}")
    assert altura <= 50 and "Cultura" in onde and "Sen. Canedo-GO" in onde and "Senador Canedo (GO)" in inteira, (altura, onde, inteira)
    assert tela.locator("#sj :is(.resta,.val,.sep)").count() == 0
    assert tela.evaluate("()=>getComputedStyle(document.querySelector('#sj .sj-ar')).color") == "rgb(51, 65, 95)"                # a área legível, não o cinza claro de outra parte da página


def test_o_dia_do_calendario_e_o_daqui():
    """Depois das 21h de Brasília já é amanhã em Londres: a conta dos dias não pode adiantar."""
    assert "HJ=[hoje.getFullYear()" in CAL and "HJ=hoje.toISOString()" not in CAL


def test_mes_sem_edital_do_tema_diz_isso(tela):
    tela.evaluate("()=>{mostra('calendario');document.getElementById('sj-hoje').click();const s=document.getElementById('sj-tema');s.value=[...s.options].find(o=>o.value).value;s.dispatchEvent(new Event('change'));for(let i=0;i<30;i++)document.getElementById('sj-ant').click()}")
    nome, vazio = tela.evaluate("()=>[document.getElementById('sj-nome').textContent,(document.querySelector('#sj .vazio')||{}).textContent||'']")
    tela.evaluate("()=>{const s=document.getElementById('sj-tema');s.value='';s.dispatchEvent(new Event('change'));document.getElementById('sj-hoje').click()}")
    assert ": 0 editais em" in nome and "Nenhum" in vazio, (nome, vazio)
