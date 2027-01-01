"""R133 (titular, 01/01/2027: «Ao selecionar o tipo do recurso os botões devem adequar a destinação. ICMS não tem pessoa fisica, portanto não deve ter o
botão ou opções que não se apliquem […] Quero que a parte amarela do liquido seja melhor desenhada para ter movimento de água natural […] adeque para ter
apenas botões úteis»)."""
import json
import re

from test_farol_calculadora_tela_3112 import CSS, JS, PAG, G, T, node

OUT = T["outros"]
AGUA = (PAG / "farol-agua.js").read_text(encoding="utf-8")


def linha(ini):
    """O trecho da tela que começa em «ini», até o fim da linha: as funções curtas da calculadora cabem numa linha."""
    i = JS.index(ini)
    return JS[i:JS.index("\n", i)]


def troca(passos):
    """Roda os botões de verdade da tela: «pf» e «pj» são os de quem paga; o resto é a aba do imposto. Devolve o que a pessoa vê depois de cada toque."""
    partes = "\n".join(linha(x) for x in ("const calPaga=", "const calQuemBt=", "function calPara(", "function calVaiTrib("))
    return node('const calTrib=()=>tela.cal.trib||"ir",calDado=()=>G.tributos.outros.lista.find(x=>x.id===calTrib()),calMeta=()=>tela.cal.meta||{},calNovo=q=>({quem:q,meta:{}}),'
                'tela={cal:{quem:"pj",meta:{},nota:"conta da empresa"}};' + partes +
                ';sai(D.passos.map(p=>{if(p==="pf"||p==="pj"){tela.calQ="";calPara(p);if(p==="pf")tela.cal.nota="conta da pessoa";}else calVaiTrib(p);'
                'return {trib:calTrib(),quem:tela.cal.quem,nota:tela.cal.nota,botoes:[...calQuemBt().matchAll(/data-v="(\\w+)"/g)].map(x=>x[1])};}))', passos=passos)


def test_so_aparece_quem_paga_o_imposto():
    for t in OUT["lista"]:
        v = troca([t["id"]])[0]
        assert v["botoes"] == ([q for q in ("pf", "pj") if q in t["quem"]] if len(t["quem"]) > 1 else []), t["id"]
    assert next(t for t in OUT["lista"] if t["id"] == "icms")["quem"] == ["pj"] and troca(["ir"])[0]["botoes"] == ["pf", "pj"]
    assert "sem_pf" not in json.dumps(OUT) + JS and "Calcular para empresa" not in JS


def test_trocar_de_imposto_guarda_as_duas_contas():
    a, b, c, d, e = troca(["pf", "icms", "iptu", "icms", "ir"])
    assert (a["quem"], b["quem"], c["quem"], d["quem"], e["quem"]) == ("pf", "pj", "pf", "pj", "pf")
    assert b["nota"] == "conta da empresa" and c["nota"] == e["nota"] == "conta da pessoa" and b["trib"] == "icms"
    assert troca(["pf", "icms", "pj", "iss"])[-1]["quem"] == "pj"                                # quem escolheu empresa continua empresa


def test_sem_imposto_nao_ha_botao_morto():
    est = JS[JS.index("const calEst="):JS.index("const calDica=")]
    assert '" vz nd"' in est and '" sz nd"' in est and JS.count("calEst()") >= 4                   # ao abrir e a cada valor, no de renda e nos outros
    some = re.search(r"\.ck\.vz :is\(([^{]*)\{display:none\}", CSS).group(1)
    assert all(x in some for x in (".ck-r", ".ck-i", ".ck-pc", "cal-limpa", ".ck.nd .fg-bt[data-a=cal-zera]", ".ck.sz", "#cal-prontas:empty"))
    pe = JS[JS.index("const calPe="):JS.index("/* o estado da mesa")]
    assert re.search(r"\$\{al\?bt\(\"cal-rel\"", pe) and re.search(r"\$\{tem\?bt\(\"cal-word\"", pe)
    assert 'if(!l.length)return "";' in linha("const calProntas=")


def test_cada_comando_existe_uma_vez():
    tela = JS[JS.index("/* a calculadora (R104"):JS.index("/* =================== A BIBLIOTECA")]
    assert [tela.count(f'bt("{x}"') for x in ("cal-word", "cal-copia", "cal-zera", "cal-limpa")] == [1, 1, 1, 1]
    partes = JS[JS.index("const CAL_REL="):JS.index("const calPrazo=")]
    assert '"entram"' not in partes and '"divisoes"' not in partes and "Impostos novos" in partes
    assert "length>1" in JS[JS.index("calPartesO=()"):JS.index("calRelK=()")]                      # «Tudo somado» só com dois impostos


def test_os_textos_sao_do_imposto_e_da_pessoa_da_conta():
    vale = linha("const calVale=").split(",calAvisoO=")[0]
    r = node('let tela={cal:{}},trib="";const calTrib=()=>trib;' + vale + ';const O=G.tributos.outros,v={};for(const t of O.lista)for(const q of t.quem){trib=t.id;tela.cal={quem:q};const P=O.programas[t.programa];'
             'v[t.id+"-"+q]=JSON.stringify([P.cuidados.filter(x=>calVale(x[2])).map(x=>x[0]),O.fora.filter(([a])=>calVale(O.fora_de[a])),O.nao_confirmado.filter(x=>calVale(x.so)).map(x=>x.texto)]);}sai(v);')
    assert set(r) == {"icms-pj", "iss-pj", "iss-pf", "iptu-pj", "iptu-pf"}
    assert "alíquota abaixo de 4%" not in r["iptu-pf"] and "dentro do Simples" not in r["iptu-pf"] + r["iss-pf"] and "dentro do Simples" in r["iss-pj"]
    assert all("Goyazes" not in r[k] and "Fundo Protege" not in r[k] for k in r if k != "icms-pj") and "Jataí" not in r["icms-pj"]
    vistos = json.dumps(list(r.values()), ensure_ascii=False)
    assert all(a in vistos for a, _ in OUT["fora"])                                                # nada do que não entra se perde: cada item está em alguma aba
    assert set(OUT["fora_de"]) <= {a for a, _ in OUT["fora"]}
    assert "CSLL" not in OUT["aviso_pf"] and "ICMS" not in OUT["aviso_pf"]
    ids = linha("const LEI_DE=")
    assert all(x in ids for x in ("contribuinte_icms", "contribuinte_iss_iptu", "pessoa_fisica", 'x.sem_percentual!=="não abate"')) and "leisDaConta().map(" in JS
    w = node('const e=M.digitaOutro(base("pf"),"iptu","3000");sai(JSON.stringify(M.papeis("destinacao",{est:{perfil:{}},G},"2027-01-01",{e,nome:""})))')
    assert "CSLL" not in w and "imposto de renda de quem apoia" in w


def test_o_maximo_nunca_passa_do_limite():
    txt = re.search(r'maxTxt=v=>`[^`]*`', JS).group(0)
    r = node("const reais=n=>'R$ '+n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2})," + txt + ";sai([11280,18750,1875.99,0.05,99.999,711952941.18].map(maxTxt))")
    assert r[:3] == ["Máx. R$ 11.280", "Máx. R$ 18.750", "Máx. R$ 1.875"] and r[3] == "Máx. R$ 0,05" and r[5] == "Máx. R$ 711.952.941"
    assert "Máx. ${redondo(" not in JS


def test_as_deducoes_da_pessoa_leem_o_ponto_de_milhar():
    a, b, c = node('const p=t=>M.reparte(G,M.digita(M.digita(base("pf"),"bruto","180.000"),"fixo",t)).imposto;'
                   'sai([p("30.000"),p("30.000,00"),M.digita(base("pj"),"fixo","9.4").fixo])')
    assert a == b and c == 9.4


def test_zero_esvazia_e_apagar_volta_ao_maximo():
    for q in ("pf", "pj"):
        z, p, v = node('const e=M.digita(base("%s"),"imposto","100.000,00"),t=(c,x)=>M.reparte(G,M.digita(e,c,x)).total;sai([t("destino","0"),t("pct","0"),t("destino","")])' % q)
        assert z == p == 0 and v > 0


def test_so_a_area_que_passou_fica_vermelha():
    nivel = JS[JS.index("function calNivel(r,a,g)"):JS.index("/* a água dos tanques")]
    cab = JS[JS.index("const num2="):JS.index("const calAjuda=")] + JS[JS.index("const calDireta="):JS.index("/* o que a despesa economiza")]
    js = ('let tela={cal:{}};const reais=n=>"R$ "+n,esc=x=>x,moeda=reais;' + cab + JS[JS.index("const calDesp="):JS.index("/* a forma em uso")].replace("calArea=()=>", "calArea_=()=>") +
          JS[JS.index("const calForma="):JS.index("/* quanto do limite já foi usado")] + nivel +
          ';const ve=(q,f)=>{let e=M.digita(base(q),"imposto","20.000,00");e=f(e);tela.cal=e;const r=M.reparte(G,e);return Object.fromEntries(G.tributos[q].areas.map(a=>[a.id,calNivel(r,a,"").alem]));};'
          'sai([ve("pf",e=>M.digita(e,"destino","5.000,00")),ve("pj",e=>({...e,div:{rouanet18:{n:1e6}}})),ve("pj",e=>e)])')
    pf, pj, normal = node(js)
    assert pf["fundos"] and not pf["esporte"] and pj["cultura"] and not pj["esporte"] and not any(normal.values())


def test_a_agua_tem_fisica_e_respeita_quem_pede_menos_movimento():
    html, dados = (PAG / "farol.html").read_text(encoding="utf-8"), (PAG.parent / "dados.py").read_text(encoding="utf-8")
    assert html.index('src="farol-agua.js"') < html.index('src="farol-gestao.js"') and '"farol-agua.js"' in dados
    assert "prefers-reduced-motion" in AGUA and "visibilitychange" in AGUA and "IntersectionObserver" in AGUA     # parada, escondida ou fora da vista, não gasta
    assert ".agua .ck-l::before{display:none}" in CSS and "window.FarolAgua&&" in JS                            # sem o desenho, ficam as camadas lisas
    assert not re.search(r"fetch\(|localStorage|XMLHttp", AGUA)
    r = node('''let q=null,fila=[],t=0;const g=new Proxy({},{get:(o,k)=>k in o?o[k]:()=>({addColorStop(){}}),set:(o,k,v)=>(o[k]=v,true)}),i={style:{flexGrow:"1"},classList:{contains:()=>false}},l={style:{height:"40%"},querySelectorAll:()=>[i]},
      tem=new Set();global.window=global;global.devicePixelRatio=1;global.matchMedia=()=>({matches:false});global.requestAnimationFrame=f=>{fila.push(f);return 1};global.getComputedStyle=()=>({getPropertyValue:()=>"#2A74C6"});
      global.MutationObserver=class{constructor(f){this.f=f;q.muda=f}observe(){}disconnect(){}};
      global.document={hidden:false,addEventListener(){},createElement:()=>({setAttribute(){},getContext:()=>g}),querySelectorAll:()=>[q]};
      q={clientWidth:200,clientHeight:200,isConnected:true,prepend(){},addEventListener(){},querySelector:()=>l,classList:{contains:x=>tem.has(x),add:x=>tem.add(x)}};
      require("./eldorado/base/painel/pagina/farol-agua.js");const A=window.FarolAgua,anda=s=>{const n=[];for(let k=0;k<s*60;k++){t+=1000/60;const f=fila;fila=[];f.forEach(x=>x(t));const e=A.estado(q);n.push([e.nivel,Math.max(...e.y.map(Math.abs))]);}return n;};
      A.olha();const sobe=anda(6),antes=A.estado(q).nivel;l.style.height="92%";q.muda();const enche=anda(6);tem.add("vazio");q.muda();const some=anda(6);sai({antes,sobe:sobe.map(x=>x[1]),enche,some,fila:fila.length});''')
    nivel, onda = [x[0] for x in r["enche"]], [x[1] for x in r["enche"]]
    assert abs(r["antes"] - .4) < .02 and abs(nivel[-1] - .92) < .02                              # assenta no valor
    assert nivel[5] < .7 and max(onda[:90]) > 2 and max(onda) < 21                                # sobe com inércia e balança sem sair do tanque
    assert max(onda[-60:]) < max(onda[:90])                                                       # e acalma
    assert r["some"][-1][0] < .01 and r["fila"] == 0                                              # vazio, o desenho para
    assert G["tributos"]
