"""R133 (titular, 01/01/2027: «Ao selecionar o tipo do recurso os botões devem adequar a destinação. ICMS não tem pessoa fisica, portanto não deve ter o
botão ou opções que não se apliquem […] Quero que a parte amarela do liquido seja melhor desenhada para ter movimento de água natural […] adeque para ter
apenas botões úteis»)."""
import json
import re
import shutil
import subprocess

import pytest
from test_farol_calculadora_tela_3112 import CSS, JS, PAG, G, T, node

OUT = T["outros"]
AGUA = (PAG / "farol-agua.js").read_text(encoding="utf-8")


def tela(js):
    """As telas de verdade: o farol-gestao.js inteiro, sem a partida da página, com os dados publicados. «js» monta a conta em tela.cal e lê o HTML."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    cod = JS[:JS.index("(async function(){\n  if(ehCelular())")] + "\nG=DADOS.G;" + js + "\n})();"
    cab = ('global.DADOS=JSON.parse(require("fs").readFileSync(0,"utf8"));const L=require("./eldorado/base/painel/pagina/farol.js");global.sai=x=>process.stdout.write(JSON.stringify(x));global.window=global;'
           'window.FarolMotor=require("./eldorado/base/painel/pagina/farol-motor.js");window.Farol={logica:L.logica||L,estado:()=>({perfil:{},projetos:[],casos:{}}),aberto:()=>"",associacao:()=>"principal"};'
           'global.document={getElementById:()=>null,querySelector:()=>null,addEventListener(){}};global.matchMedia=()=>({matches:false});(0,eval)(DADOS.cod);')
    dados = json.dumps({"cod": cod, "G": {k: G[k] for k in ("tributos", "incentivos")}})
    r = subprocess.run(["node", "-e", cab], input=dados, capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


MONTA = """
const conta=(q,t,v,rel)=>{tela.calQ="";tela.cals={};tela.cal={...calNovo(q),area:"cultura",rel:rel||"alertas"};if(t==="ir"){if(v)tela.cal=M.digita(tela.cal,"imposto",v);}
  else{calVaiTrib(t);tela.cal.rel=rel||"alertas";if(v)tela.cal=M.digitaOutro(tela.cal,t,v);}return tCalculadora();};
const CASOS=[["pf","ir"],["pj","ir"],["pj","icms"],["pf","iss"],["pj","iss"],["pf","iptu"],["pj","iptu"]];
"""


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


def test_a_tela_desenhada_so_traz_os_botoes_do_imposto():
    r = tela(MONTA + 'sai(Object.fromEntries(CASOS.map(([q,t])=>{const h=conta(q,t,"40.000,00"),z=conta(q,t,""),b=x=>[...x.matchAll(/<button[^>]*data-a="(cal-[a-z]+)"/g)].map(y=>y[1]);return [q+"-"+t,[h,b(h),b(z),z]];})))')
    assert len(r) == 7
    for k, (h, b, z, hz) in r.items():
        assert ("cal-quem" in b) == ("icms" not in k), k
        assert ("Pessoa física" in h.split('id="cal-det"')[0]) == ("icms" not in k), k
        assert b.count("cal-word") == b.count("cal-copia") == (0 if k.endswith("icms") else 1), k        # o Goyazes não sugere valor: sem destinação, não há o que baixar
        assert not {"cal-word", "cal-copia", "cal-sug"} & set(z) and 'class="fg-cx ck vz nd ze"' in hz, k
    com = tela(MONTA + 'conta("pj","icms","40.000,00");tela.cal=M.divideOutro(G,tela.cal,"icms","goyazes","1000");const h=tCalculadora();tela.cal=M.digita({...calNovo("pf"),area:"cultura"},"fixo","15.000");sai([h,calEst()])')
    assert com[0].count('data-a="cal-word"') == 1 and com[1] == " vz nd"                          # com um campo escrito, o «Limpar» aparece mesmo sem imposto


def test_o_maximo_escrito_nos_botoes_da_tela_cabe_no_limite():
    r = tela(MONTA + 'const n=[];for(const [q,t] of CASOS)for(const v of ["30.000,77","1.234.567,89"]){conta(q,t,v);const c=calConta();if(t==="ir")for(const a of G.tributos[q].areas){tela.cal.area=a.id;const h=calDetalhe(calConta());'
             'for(const x of calOpcoes(c,a.id))n.push([(h.split(`data-a="cal-max" data-id="${x.id}"`)[1]||"").split("<")[0],calLei(calConta(),x).max]);}'
             'else{const o=calOT(),h=tCalculadora();for(const f of o.formas)n.push([(h.split(`data-a="cal-omax" data-id="${f.id}"`)[1]||"").split("<")[0],f.maximo]);}}sai(n)')
    assert len(r) > 40
    for txt, teto in r:
        m = re.search(r"Máx\. R\$\s*([\d.,]+)", txt)
        assert m, txt
        v = float(m.group(1).replace(".", "").replace(",", "."))
        assert v <= teto + 0.005 and teto - v < 1, (txt, teto)


def test_os_textos_da_tela_desenhada_sao_os_da_conta():
    r = tela(MONTA + 'const v={};for(const [q,t] of CASOS){const k=q+"-"+t;v[k]=Object.fromEntries((t==="ir"?CAL_REL:CAL_RELO).map(([p])=>[p,conta(q,t,"2.000.000,00",p).split(\'id="cal-parte"\')[1]]));}'
             'conta("pf","ir","100.000,00");v.janela=calProjetos("esporte")+calProjetos("cultura");v.biblioteca=bIncentivo(()=>true);sai(v)')
    so = {k: " ".join(v.values()) for k, v in r.items() if isinstance(v, dict)}
    assert "a empresa" not in r["janela"] and "Cosit" not in r["janela"]
    for k in ("iptu-pf", "iss-pf"):
        k = "-".join(reversed(k.split("-")))
        assert "dentro do Simples" not in so[k] and "CSLL" not in so[k], k
    assert "dentro do Simples" in so["pj-iss"] and "alíquota abaixo de 4%" not in so["pf-iptu"] + so["pj-iptu"]
    assert "Fundo Protege" in so["pj-icms"] and all("Fundo Protege" not in v for k, v in so.items() if k != "pj-icms")
    assert "15.270" not in r["pj-ir"]["novos"] and "214/2025" in r["pj-ir"]["novos"]             # cada imposto novo com a fonte dele
    assert "15.270" in r["pf-ir"]["novos"] and "214/2025" not in r["pf-ir"]["novos"]
    for x in T["nao_confirmado"]:
        if isinstance(x, dict):
            q = x["so"]["quem"][0]
            outro = {"pf": "pj", "pj": "pf"}[q]
            assert x["texto"][:40] in r[f"{q}-ir"]["fontes"] and x["texto"][:40] not in r[f"{outro}-ir"]["fontes"]
    tudo = r["biblioteca"]                                                                         # o que a aba não mostra continua inteiro na Biblioteca
    assert all(a.rstrip(".") in tudo for a, _ in OUT["fora"] + T["novos"]["pj"])
    assert all((x["texto"] if isinstance(x, dict) else x)[:40] in tudo for x in T["nao_confirmado"] + OUT["nao_confirmado"])


def test_todo_excesso_acende_o_tanque_e_so_o_dele():
    r = tela(MONTA + 'const ve=(q,v,div)=>{conta(q,"ir","100.000,00");tela.cal={...M.digita(tela.cal,"imposto",v)};tela.cal.div=Object.fromEntries(Object.entries(div).map(([k,n])=>[k,{n}]));const c=calConta();'
             'return Object.fromEntries(G.tributos[q].areas.map(a=>[a.id,calNivel(c,a,"").alem]));};const I=G.tributos.pj.opcoes.filter(x=>x.area==="esporte").map(x=>x.id);'
             'sai([ve("pf","100.000,00",{crianca:1000,crianca_declaracao:4000}),ve("pj","75.000,00",{[I[0]]:1000,[I[1]]:3000}),ve("pj","100.000,00",{[I[0]]:1000,[I[1]]:3000}),G.tributos.pf.opcoes.map(x=>x.id),I])')
    assert "crianca_declaracao" in r[3] and "crianca" in r[3] and len(r[4]) == 2, r[3:]
    assert r[0]["fundos"] and not r[0]["cultura"] and not r[0]["esporte"]                         # o limite próprio de 3% na declaração
    assert r[1]["esporte"] and not r[1]["cultura"] and not any(r[2].values())                     # comum mais inclusão acima do limite dos dois


def test_zero_e_apagar_valem_em_qualquer_ponto_da_conta():
    for q in ("pf", "pj"):
        cheio, volta, pct, so0, prej = node('const e=M.digita(base("%s"),"imposto","100.000,00"),t=x=>M.reparte(G,x).total,z=M.digita(e,"destino","0"),d=M.digita(base("%s"),"destino","1.000,00");'
                                            'sai([t(e),t(M.digita(z,"destino","")),t(M.digita(M.digita(e,"pct","0"),"pct","")),[t(M.digita(d,"pct","0")),M.reparte(G,M.digita(d,"pct","0")).imposto>0],t(M.digita(M.digita(d,"destino","0"),"destino","2.000,00"))])' % (q, q))
        assert cheio == volta == pct > 0 and so0 == [0, True] and abs(prej - 2000) < 1
    assert "Com prejuízo não há imposto devido" in linha("const calDica=")


def test_o_teclado_e_o_aviso_acompanham_o_botao():
    acoes = JS[JS.index('"cal-quem":b=>'):JS.index('"cal-emp":()=>')]
    for a, alvo in (("cal-max", "calFoco(`[data-a="), ("cal-sug", "calFoco(`[data-a="), ("cal-zera", 'calFoco("#cal-destino")'), ("cal-limpa", 'calFoco("#cal-bruto")')):
        assert alvo in acoes[acoes.index(f'"{a}":'):][:1100], a
    rel = acoes[acoes.index('"cal-rel":'):][:400]
    assert rel.index('closest("#cal-rel")') < rel.index("innerHTML") and '$("cal-partes").scrollIntoView' in rel   # antes de refazer; e o alerta leva aos alertas
    assert "Diminuiu no" in acoes[acoes.index('"cal-omax":'):][:600]
    assert 'calmo.addEventListener("change"' in AGUA and "ResizeObserver" in AGUA
