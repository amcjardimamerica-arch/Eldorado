"""R143 e R142 (titular, 01/01/2027: «faça», ao plano de mostrar no gráfico a atuação cadastrada por baixo da comprovada e de o Farol oferecer a ficha mais nova do
Drive sempre que abrir). As associações, os CNPJs e o Drive daqui são inventados."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

PAG = Path("eldorado/base/painel/pagina")
JS = (PAG / "farol-gestao.js").read_text(encoding="utf-8")
CAB = """global.D=JSON.parse(require("fs").readFileSync(0,"utf8"));const P="./eldorado/base/painel/pagina/";global.window=global;const L=require(P+"farol.js"),LG=L.logica||L;
const G=new Map();global.localStorage={getItem:k=>G.has(k)?G.get(k):null,setItem:(k,v)=>G.set(k,String(v)),removeItem:k=>G.delete(k)};global.GUARDA=G;
/* o Drive de mentira: uma pasta por associação, e a marca muda a cada gravação */
let passo=0;global.PEDIDOS=[];global.NUVEM={};global.CAIU=false;global.poeNuvem=(id,E)=>NUVEM[id]={txt:typeof E==="string"?E:JSON.stringify(E),em:new Date(Date.UTC(2027,0,1,12,++passo)).toISOString()};
global.fetch=async(u,o)=>{const d=JSON.parse(o.body);PEDIDOS.push(d.acao);if(CAIU)throw new Error("sem rede");let r={ok:true};
  if(d.acao==="lista")r.associacoes=Object.keys(NUVEM).map(id=>({pasta:"p"+id,nome:"Nuvem "+id,cadastros:[],arquivos:[],farol:{id,em:NUVEM[id].em,arquivo:"arq"+id}}));
  if(d.acao==="baixa"){const t=NUVEM[d.arquivo.slice(3)].txt;r={ok:true,nome:"f.json",tipo:"application/json",b64:Buffer.from(t).toString("base64")};}
  if(d.acao==="guarda"){poeNuvem(d.id,d.dados);r.tem=[];}
  return {json:async()=>r};};
G.set("amc_farol_drive",JSON.stringify({u:"https://script.google.com/x",k:"k",p:""}));
global.ficha=(nome,n,em)=>({perfil:{razao_social:nome,cnpj:"11222333000181",areas:[],registros:{},experiencias:Array.from({length:n},(_,i)=>({id:"e"+i,titulo:"Evento "+i,provas:[]}))},docs:{},casos:{},projetos:[],respostas:{},em:em||"2026-12-28T11:34:00.000Z"});
new Function(require("fs").readFileSync(P+"farol-drive.js","utf8")).call(global);window.FarolMotor=require(P+"farol-motor.js");
let ATIVA="a",EST=null;const ch=id=>"amc_farol_v1_"+id,lido=()=>EST=G.has(ch(ATIVA))?LG.trazer(G.get(ch(ATIVA))):LG.vazio();
global.comeca=E=>{if(E)G.set(ch("a"),JSON.stringify(E));G.set("amc_farol_lista",JSON.stringify([{id:"a",nome:"A"}]));lido();};
window.Farol={logica:LG,estado:()=>EST,aberto:()=>"",associacao:()=>ATIVA,gravar(){EST.em=new Date().toISOString();G.set(ch(ATIVA),JSON.stringify(EST));},guardou:()=>true,reler:lido,trocar:id=>{ATIVA=id;lido();}};
global.AVISOS=[];const AV={classList:{add(){},remove(){}},set textContent(t){AVISOS.push(t);},get textContent(){return "";}};global.document={getElementById:k=>k==="fg-aviso"?AV:{open:false,close(){}},querySelector:()=>null,addEventListener(){}};global.matchMedia=()=>({matches:false});global.location={hash:"",origin:"https://x",pathname:"/"};
global.sai=x=>{process.stdout.write(JSON.stringify(x));setTimeout(()=>process.exit(0),20);};(0,eval)(D.cod);setTimeout(()=>process.exit(3),20000);"""


def _tela(corpo):
    """As telas de verdade, com o Drive de mentira: o desenho da página inteira fica de fora, e cada parte é pedida pelo nome."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    cod = JS[:JS.index("(async function(){\n  if(ehCelular())")] + """
      cofre.todos=async()=>[];desenhar=()=>{};redesenhaDepois=()=>{};registra=()=>{};vai=()=>{};G={...D.G,areas:D.G.areas||{}};
      (async()=>{try{""" + corpo + """}catch(e){console.error(e);process.exit(2);}})();
    })();"""
    r = subprocess.run(["node", "-e", CAB], input=json.dumps({"cod": cod, "G": gestao.para_a_pagina()}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout, r.stderr[:1500]
    return json.loads(r.stdout)


def test_a_ficha_mais_nova_do_drive_e_oferecida_e_nada_passa_por_cima():
    v = _tela("""comeca(ficha("Velha",0));poeNuvem("a",ficha("Nova",16,"2027-01-01T10:00:00.000Z"));
      await olhaDrive();const tela=fichasDoDrive();await enviaDrive();await enviaDrive(1);const nuvem=JSON.parse(NUVEM.a.txt).perfil.razao_social,aqui=est().perfil.razao_social;
      await voltaDoDrive("pa");sai({tela,nuvem,aqui,depois:est().perfil.experiencias.length,nome:est().perfil.razao_social,lixo:lixo().map(x=>x.como),resta:dr.mais.length,mandou:PEDIDOS.includes("guarda"),avisos:AVISOS});""")
    assert "Há uma ficha mais nova no seu Drive" in v["tela"] and "16 eventos" in v["tela"] and "0 eventos" in v["tela"]
    assert v["nuvem"] == "Nova" and v["aqui"] == "Velha" and not v["mandou"], "sem a escolha da pessoa, nada sobe e nada é trocado aqui"
    assert v["nome"] == "Nova" and v["depois"] == 16 and v["lixo"] == ["trocada pela do Drive"] and v["resta"] == 0
    assert any("ficha no seu Drive para você conferir" in a for a in v["avisos"])   # a frase serve também à ficha só diferente e à associação nova


def test_ficar_com_a_daqui_envia_a_daqui_e_guarda_a_do_drive():
    v = _tela("""comeca(ficha("Minha",3,"2027-01-01T20:00:00.000Z"));poeNuvem("a",ficha("Outra",5));await olhaDrive();const t=fichasDoDrive();
      ficaDaqui("a");await new Promise(r=>setTimeout(r,300));await olhaDrive();sai({t,nuvem:JSON.parse(NUVEM.a.txt).perfil.razao_social,lixo:lixo().map(x=>x.nome),resta:dr.mais.length});""")
    assert "é diferente da que está aqui" in v["t"] and v["nuvem"] == "Minha" and v["lixo"] == ["Outra"] and v["resta"] == 0


def test_o_que_este_navegador_enviou_nao_volta_como_novidade():
    v = _tela("""comeca(ficha("Minha",3));await enviaDrive();est().perfil.telefone="62";await olhaDrive();const um=dr.mais.length,b1=PEDIDOS.filter(x=>x==="baixa").length;await olhaDrive();const b2=PEDIDOS.filter(x=>x==="baixa").length;
      const igual=JSON.parse(NUVEM.a.txt);igual.em="2027-01-02T00:00:00.000Z";est().perfil.telefone=undefined;delete est().perfil.telefone;poeNuvem("a",igual);await olhaDrive();sai({um,b1,b2,dois:dr.mais.length});""")
    assert v == {"um": 0, "b1": 1, "b2": 1, "dois": 0}, "a própria ficha e a igual não são oferecidas, e a mesma versão não é baixada duas vezes"


def test_a_associacao_que_so_esta_no_drive_e_oferecida_e_a_excluida_nao():
    v = _tela("""comeca(ficha("Minha",1));poeNuvem("a",ficha("Minha",1));poeNuvem("b",ficha("Segunda",4));poeNuvem("c",ficha("Tirada",4));GUARDA.set("amc_farol_lixo",JSON.stringify([{k:"x1",id:"c",nome:"Tirada"}]));
      await olhaDrive();const ids=dr.mais.map(x=>x.id),t=fichasDoDrive();ficaDaqui("b");await olhaDrive();sai({ids,t,resta:fichasDoDrive().length,lista:lista().length});""")
    assert v["ids"] == ["b"] and "não está neste navegador" in v["t"] and v["resta"] == 0 and v["lista"] == 1
    tela = JS[JS.index("function tAssociacao(){"):].split("\nfunction ", 1)[0]
    assert "${semFicha(E)}${fichasDoDrive()}" in tela, "a oferta e o aviso aparecem no alto da Associação"


def test_sem_conseguir_olhar_o_drive_nada_sobe():
    v = _tela("""comeca(ficha("Velha",0));poeNuvem("a",ficha("Nova",16));CAIU=true;await enviaDrive();CAIU=false;const antes=PEDIDOS.includes("guarda");
      const b=DR.baixa;DR.baixa=async()=>{throw new Error("caiu")};await olhaDrive();await enviaDrive();DR.baixa=b;sai({antes,depois:PEDIDOS.includes("guarda"),preso:dr.indo});""")
    assert v == {"antes": False, "depois": False, "preso": False}


def test_o_navegador_sem_a_ficha_diz_como_ela_chega():
    v = _tela("""comeca();const V=LV=>({...L.vazio(),...LV}),ligado=semFicha(V());DR.desliga();
      sai({ligado,vazia:semFicha(V()),cheia:semFicha(V({perfil:{cnpj:"1"}})),evento:semFicha(V({perfil:{experiencias:[{titulo:"x"}]}})),doc:semFicha(V({docs:{ata:{tem:true}}}))});""")
    assert v["ligado"] == v["cheia"] == v["evento"] == v["doc"] == "" and 'data-a="dr-liga"' in v["vazia"] and 'data-m="copia"' in v["vazia"]


def test_a_atuacao_cadastrada_aparece_sem_valer_ponto():
    v = _tela("""const E=p=>({perfil:{experiencias:[1,2,3].map(i=>({id:"e"+i,titulo:"E"+i,ano:"2025",area:"cultura",provas:i===1&&p?[{tipo:"relatorio"},{tipo:"fotos"},{tipo:"presenca"}]:[]}))}}),R=p=>M.radar(E(p),G,"2027-01-01"),z=R(0),c=R(1),n=M.radar({perfil:{experiencias:[]}},G,"2027-01-01");
      sai({zero:radarSvg(z),com:radarSvg(c),nada:radarSvg(n),mini:radarMini(z),v:[z,c].map(r=>r.eixos.find(x=>x.id==="cultura").v),prov:z.provadas});""")
    assert v["v"] == [0, 33] and v["prov"] == 0, "a linha tracejada não soma ponto: a conta da R91 é a mesma"
    assert 'class="ra-d"' in v["zero"] and 'class="ra-p"' not in v["zero"] and 'class="ra-o"' in v["zero"] and "à espera de prova: Cultura, até 100" in v["zero"]
    assert v["com"].index('class="ra-d"') < v["com"].index('class="ra-p"'), "a cadastrada fica por baixo da comprovada"
    assert 'class="ra-d"' not in v["nada"] and 'class="ra-d"' in v["mini"]
    css = (PAG / "farol-gestao.css").read_text(encoding="utf-8")
    assert re.search(r"\.ra-d\{[^}]*stroke-dasharray", css) and "cadastrada, falta a prova" in JS and "comprovada, a que vale ponto" in JS


def test_o_cnpj_nao_vira_atividade_nem_o_marco_prova_experiencia():
    """A data de abertura do CNPJ (é ela que o questionário pede) não diz que a associação nunca parou, e a certidão do cartório prova um marco, não o que ela faz."""
    v = _tela("""const f={id:"x",nome:"X",orgao:"O",base:[],requisitos:[{doc:"experiencia",nome:"Experiência"}]},E=t=>({perfil:{fundada_em:"1983-04-24",experiencias:[{id:"1",titulo:"T",tipo:t,provas:[{tipo:"outro"}]}]}});
      sai({marco:M.inscricao(f,E("marco"),"2027-01-01").itens?.[0].ok,evento:M.inscricao(f,E("evento"),"2027-01-01").itens?.[0].ok,ficha:M.ficha(E("marco")).map(x=>x.rotulo||x.nome||x[0]||JSON.stringify(x))});""")
    assert v["marco"] is False and v["evento"] is True and "Data de abertura" in v["ficha"]
    assert "Em atividade desde" not in (PAG / "farol-motor.js").read_text(encoding="utf-8")


# ---------- o que os dois revisores independentes conseguiram quebrar antes da publicação ----------
ESP = "const esp=m=>new Promise(r=>setTimeout(r,m)),nv=i=>JSON.parse(NUVEM[i||'a'].txt).perfil.razao_social,LX=()=>lixo().map(x=>x.nome);"


def test_o_que_se_digita_durante_a_troca_vai_para_excluidas():
    v = _tela(ESP + """comeca(ficha("Daqui",2));poeNuvem("a",ficha("DoDrive",16));await olhaDrive();const b=DR.baixa;DR.baixa=async i=>{const r=await b(i);await esp(120);return r;};
      const p=voltaDoDrive("pa");await esp(30);est().perfil.telefone="999";await p;sai({nome:est().perfil.razao_social,guardado:JSON.parse(GUARDA.get("amc_farol_v1_a")).perfil.razao_social,lixo:GUARDA.get("amc_farol_lixo_"+lixo()[0].k)});""")
    assert v["nome"] == v["guardado"] == "DoDrive" and "999" in v["lixo"]
    entra = JS[JS.index("function entra("):].split("\n", 1)[0]
    assert entra.index("F.gravar()") < entra.index("localStorage.setItem("), "a gravação que esperava não pode passar por cima da ficha que entrou"


def test_a_ficha_sem_nome_mas_com_conteudo_nao_e_tratada_como_vazia():
    v = _tela(ESP + """const E=ficha("",5,"2027-01-01T23:00:00.000Z");E.perfil.cnpj="";comeca(E);poeNuvem("a",ficha("DoDrive",1));await olhaDrive();const n=await trazFichas();sai({n,ev:est().perfil.experiencias.length,oferta:dr.mais.length});""")
    assert v == {"n": 0, "ev": 5, "oferta": 1}, "ligar o Drive não troca sozinho a ficha que tem algo escrito"


def test_o_anexo_que_falha_nao_transforma_a_propria_ficha_em_novidade():
    v = _tela(ESP + """comeca(ficha("Minha",1));est().docs={ata:{tem:true,arquivos:[{id:"f1",nome:"x.pdf"}]}};cofre.todos=async()=>[{id:"f1",nome:"x.pdf",tamanho:5,dados:new ArrayBuffer(5)}];const ff=fetch;
      globalThis.fetch=async(u,o)=>{if(JSON.parse(o.body).acao==="arquivo")throw new Error("caiu");return ff(u,o)};const n=[];for(let i=0;i<3;i++){est().perfil.telefone="6"+i;F.gravar();await enviaDrive();est().perfil.telefone="7"+i;F.gravar();await olhaDrive();n.push(dr.mais.length);}sai(n);""")
    assert v == [0, 0, 0]


def test_outro_computador_gravou_ha_pouco_e_a_falha_e_reenviada():
    v = _tela(ESP + """comeca(ficha("Minha",1));await enviaDrive();await olhaDrive();est().perfil.telefone="1";F.gravar();CAIU=true;await enviaDrive();CAIU=false;const falta=pende();await olhaDrive();await esp(60);const subiu=NUVEM.a.txt.includes("telefone"),resta=pende();
      poeNuvem("a",ficha("OutroPC",9));est().perfil.telefone="2";F.gravar();await enviaDrive();sai({falta,subiu,resta,nuvem:nv(),oferta:dr.mais.length});""")
    assert v == {"falta": ["a"], "subiu": True, "resta": [], "nuvem": "OutroPC", "oferta": 1}


def test_duas_escolhas_seguidas_sobem_as_duas_e_o_aviso_diz_o_que_nao_subiu():
    v = _tela(ESP + """comeca(ficha("A1",1));GUARDA.set("amc_farol_v1_b",JSON.stringify(ficha("B1",1)));GUARDA.set("amc_farol_lista",JSON.stringify([{id:"a",nome:"A1"},{id:"b",nome:"B1"}]));poeNuvem("a",ficha("A2",3));await enviaDrive(1);const aviso=AVISOS.at(-1);poeNuvem("b",ficha("B2",3));await olhaDrive();
      const ff=fetch;globalThis.fetch=async(u,o)=>{await esp(40);return ff(u,o)};ficaDaqui("a");await esp(10);ficaDaqui("b");await esp(900);sai({aviso,a:nv(),b:nv("b"),oferta:dr.mais.length,lixo:LX().sort()});""")
    assert "Não subiu: A1" in v["aviso"] and "Guardado no Drive: B1" in v["aviso"]
    assert v["a"] == "A1" and v["b"] == "B1" and v["oferta"] == 0 and v["lixo"] == ["A2", "B2"]


def test_o_drive_novo_recebe_tudo_de_novo():
    v = _tela(ESP + """comeca(ficha("Minha",1));await enviaDrive();delete NUVEM.a;await DR.ligaPor({u:"https://script.google.com/outro",t:"x",p:""});await enviaDrive(1);sai(Object.keys(NUVEM));""")
    assert v == ["a"]


def test_o_cadastro_de_quem_ja_esta_no_drive_espera_a_ficha_dela():
    v = _tela(ESP + """const ff=fetch;let visto=0;globalThis.fetch=async(u,o)=>{const d=JSON.parse(o.body),r=await(await ff(u,o)).json();if(d.acao==="visto")visto=1;if(d.acao==="lista"&&!visto)r.associacoes.push({pasta:"pc",nome:"Cad",arquivos:[],cadastros:[{id:"c9",em:"2027-01-01",cadastro:{respostas:{cnpj:"11222333000181",razao_social:"Segunda",telefone:"62 3000"}}}]});return{json:async()=>r}};
      comeca();poeNuvem("b",ficha("Segunda",4));await olhaDrive();const antes=Object.keys(NUVEM);await trazFichas();await puxaCadastros();sai({antes,nuvem:Object.keys(NUVEM),visto,tel:lerAssoc("b").perfil.telefone});""")
    assert v == {"antes": ["b"], "nuvem": ["b"], "visto": 1, "tel": "62 3000"}


def test_a_que_saiu_na_troca_destroca_no_mesmo_lugar():
    v = _tela(ESP + """comeca(ficha("Daqui",2));poeNuvem("a",ficha("DoDrive",16));await olhaDrive();await voltaDoDrive("pa");volta(lixo()[0].k);sai({nome:est().perfil.razao_social,lista:lista().length,lixo:LX()});""")
    assert v == {"nome": "Daqui", "lista": 1, "lixo": ["DoDrive"]}


# ---------- a segunda volta dos revisores ----------
DUAS = """const duas=()=>{GUARDA.set("amc_farol_v1_b",JSON.stringify(ficha("B1",1)));GUARDA.set("amc_farol_lista",JSON.stringify([{id:"a",nome:"A1"},{id:"b",nome:"B1"}]));};"""
CAD = """let visto=0;const f0=fetch,cad=(cnpj,nome)=>globalThis.fetch=async(u,o)=>{const d=JSON.parse(o.body),r=await(await f0(u,o)).json();if(d.acao==="visto")visto=1;if(d.acao==="lista"&&!visto)r.associacoes.push({pasta:"pc",nome:"Cad",arquivos:[],cadastros:[{id:"c9",em:"2027-01-01",cadastro:{respostas:{cnpj,razao_social:nome}}}]});return{json:async()=>r}};"""


def test_uma_que_falha_nao_segura_a_outra():
    v = _tela(ESP + DUAS + """comeca(ficha("A1",1));duas();const ff=fetch;globalThis.fetch=async(u,o)=>{const d=JSON.parse(o.body);if(d.acao==="guarda"&&d.id==="a")throw new Error("x");return ff(u,o)};await enviaDrive(1);sai({n:Object.keys(NUVEM),pende:pende(),aviso:AVISOS.at(-1)});""")
    assert v["n"] == ["b"] and v["pende"] == ["a"] and v["aviso"].startswith("Não subiu: A1.")


def test_a_mudanca_automatica_nao_inverte_a_recomendacao_e_sobe():
    v = _tela(ESP + DUAS + """comeca(ficha("A1",1,"2026-12-01T00:00:00.000Z"));duas();await enviaDrive(1);brutoEm={};EMD=null;M.emendas=()=>({nossas:[]});const antes=est().em;M.acompanhaEmendas=E=>{if(E.casos.X)return{mudou:false};E.casos.X={};return{mudou:true,novas:[1],andaram:[]}};
      poeNuvem("a",ficha("A1",16));await olhaDrive();seguirEmendas();await enviaDrive();sai({em:est().em===antes,intacta:!est().casos.X,b:NUVEM.b.txt.includes('"X"'),forte:/fg-bt forte" data-a="dr-usa"/.test(fichasDoDrive())});""")
    assert v == {"em": True, "intacta": True, "b": True, "forte": True}


def test_o_cadastro_so_espera_a_ficha_que_pode_ser_a_mesma():
    v = _tela(ESP + CAD + """comeca(ficha("A1",1));await enviaDrive();poeNuvem("z",ficha("Zeta",3));cad("99888777000166","Totalmente Outra");const b=DR.baixa;DR.baixa=async()=>{throw new Error("caiu")};await olhaDrive();await olhaDrive();const cedo=lista().length;await olhaDrive();sai({cedo,n:lista().map(x=>x.nome),tela:fichasDoDrive().includes("Nuvem z")});""")
    assert v["cedo"] == 1, "a queda passageira espera: ela pode ser a mesma associação, com o nome escrito de outro jeito"
    assert v["n"][-1] == "Totalmente Outra" and v["tela"], "a ilegível aparece na tela e não segura o cadastro dos outros"


def test_deixar_para_depois_nao_esconde_o_que_o_cadastro_espera():
    v = _tela(ESP + CAD + """comeca(ficha("A1",1));est().perfil.cnpj="1";F.gravar();await enviaDrive();poeNuvem("b",ficha("Segunda",4));cad("11222333000181","Segunda");await olhaDrive();ficaDaqui("b");const some=fichasDoDrive();await olhaDrive();sai({some,volta:fichasDoDrive().includes("Segunda"),visto});""")
    assert v == {"some": "", "volta": True, "visto": 0}


def test_excluir_esquece_o_drive_e_a_troca_dupla_nao_repete():
    v = _tela(ESP + """comeca(ficha("Primeira",9));await enviaDrive();await olhaDrive();PADRAO="a";guardaNoLixo("a","Primeira");saiDaLista("a");est().perfil.razao_social="Outra";registra();salva();await enviaDrive();const nuvem=nv(),oferta=dr.mais.length,n0=lixo().length;
      const p=voltaDoDrive("pa"),q=voltaDoDrive("pa");await p;await q;const n1=lixo().length-n0;volta(lixo()[0].k);volta(lixo()[0].k);sai({nuvem,oferta,n1,lista:lista().length});""")
    assert v == {"nuvem": "Primeira", "oferta": 1, "n1": 1, "lista": 1}


def test_o_que_mudou_durante_o_envio_ou_antes_desta_versao_sobe():
    v = _tela(ESP + """comeca(ficha("Minha",1));const ff=fetch;globalThis.fetch=async(u,o)=>{if(JSON.parse(o.body).acao==="guarda")await esp(60);return ff(u,o)};const p=enviaDrive();await esp(20);est().perfil.telefone="1";salva();enviaDrive();await p;await esp(200);const um=NUVEM.a.txt.includes("telefone");
      est().perfil.email="e@e";F.gravar();const N=JSON.parse(GUARDA.get("amc_farol_drive_em"));delete N.a.marca;delete N.a.foi;GUARDA.set("amc_farol_drive_em",JSON.stringify(N));GUARDA.set("amc_farol_drive_pende","[]");await olhaDrive();await esp(250);sai({um,dois:NUVEM.a.txt.includes("e@e"),pende:pende()});""")
    assert v == {"um": True, "dois": True, "pende": []}


# ---------- a terceira volta: o que muda enquanto um envio ou uma troca está em curso ----------
LENTO = """const ffL=fetch,lento=(ms,f)=>globalThis.fetch=async(u,o)=>{if(f(JSON.parse(o.body)))await esp(ms);return ffL(u,o)};
  const regL=()=>{const l=lista(),i=l.findIndex(x=>x.id===F.associacao()),n=est().perfil.razao_social||"Associação sem nome";if(i<0)l.push({id:F.associacao(),nome:n});else l[i].nome=n;GUARDA.set("amc_farol_lista",JSON.stringify(l))};"""
AB = ESP + DUAS + LENTO + """comeca(ficha("A1",1));duas();await enviaDrive(1);await olhaDrive();est().perfil.telefone="1";F.gravar();const b=ficha("B1",1);b.perfil.email="x";GUARDA.set("amc_farol_v1_b",JSON.stringify(b));anotaPende("b",1);lento(120,d=>d.acao==="guarda"&&d.id==="a");"""


def test_a_oferta_que_surge_durante_o_envio_segura_a_segunda():
    v = _tela(AB + """const p=enviaDrive();await esp(50);poeNuvem("b",ficha("OutroPC",30));await olhaDrive();await p;const la=nv("b");await voltaDoDrive("pb");sai({la,aqui:lerAssoc("b").perfil.razao_social,lixo:LX()});""")
    assert v == {"la": "OutroPC", "aqui": "OutroPC", "lixo": ["B1"]}


def test_a_excluida_durante_o_envio_nao_sobe_vazia():
    v = _tela(AB + """const p=enviaDrive(1);await esp(50);guardaNoLixo("b","B1");saiDaLista("b");await p;await esp(150);sai({la:nv("b"),pende:pende()});""")
    assert v == {"la": "B1", "pende": []}


def test_a_excluida_enquanto_subia_nao_e_trocada_pela_que_nasce_no_lugar():
    v = _tela(ESP + LENTO + """registra=regL;comeca(ficha("Primeira",9));PADRAO="a";lento(80,d=>d.acao==="guarda");const p=enviaDrive();await esp(40);guardaNoLixo("a","Primeira");saiDaLista("a");await p;globalThis.fetch=ffL;
      est().perfil.razao_social="Outra";registra();F.gravar();await olhaDrive();await esp(150);sai({of:dr.mais.length,la:nv()});""")
    assert v == {"of": 1, "la": "Primeira"}


def test_mudar_de_ideia_no_meio_da_troca_vale():
    v = _tela(ESP + LENTO + """comeca(ficha("Daqui",2));poeNuvem("a",ficha("DoDrive",16));await olhaDrive();lento(100,d=>d.acao==="baixa");const p=voltaDoDrive("pa");await esp(20);ficaDaqui("a");await p;await esp(200);await olhaDrive();await esp(200);sai({aqui:est().perfil.razao_social,la:nv(),lixo:LX()});""")
    assert v == {"aqui": "Daqui", "la": "Daqui", "lixo": ["DoDrive"]}


def test_o_cadastro_espera_tambem_quando_a_daqui_esta_vazia():
    v = _tela(ESP + CAD + """comeca();poeNuvem("a",ficha("Jardim",16));cad("11222333000181","Jardim");await olhaDrive();const cedo=visto;await trazFichas();await puxaCadastros();sai({cedo,n:lista().length,visto,nuvem:Object.keys(NUVEM)});""")
    assert v == {"cedo": 0, "n": 1, "visto": 1, "nuvem": ["a"]}


def test_a_trocada_nao_toma_o_lugar_de_outra_associacao():
    v = _tela(ESP + LENTO + """registra=regL;comeca(ficha("Um",2));PADRAO="a";poeNuvem("a",ficha("Dois",5));await olhaDrive();await voltaDoDrive("pa");await esp(5);guardaNoLixo("a","Dois");saiDaLista("a");Object.assign(est().perfil,{razao_social:"Nova outra",cnpj:"99888777000166"});registra();F.gravar();
      await olhaDrive();ficaDaqui("a");await esp(300);volta(lixo().find(x=>x.nome==="Um"||x.como==="trocada pela do Drive").k);await enviaDrive();sai({n:lista().length,la:nv()});""")
    assert v == {"n": 2, "la": "Nova outra"}


def test_a_apagada_de_vez_nao_volta_a_ser_oferecida():
    v = _tela(ESP + DUAS + """comeca(ficha("A1",1));duas();await enviaDrive(1);await olhaDrive();guardaNoLixo("b","B1");saiDaLista("b");pergunta=async()=>true;await apagaDeVez(lixo()[0].k).catch(()=>0);await olhaDrive();await trazFichas();const fim=[lixo().length,dr.mais.length,lista().length];await voltaDoDrive("pb");sai({fim,lista:lista().length,fora:Object.keys(fora())});""")
    assert v == {"fim": [0, 0, 1], "lista": 2, "fora": []}, "só volta quando a pessoa manda trazer"


def test_a_emenda_entra_quando_a_espera_acaba_e_o_arquivo_grande_nao_some_do_aviso():
    v = _tela(ESP + DUAS + """comeca(ficha("A1",1));duas();await enviaDrive(1);brutoEm={};EMD=null;M.emendas=()=>({nossas:[]});M.acompanhaEmendas=E=>{if(E.casos.X)return{mudou:false};E.casos.X={};return{mudou:true,novas:[1],andaram:[]}};const bx=DR.baixa;DR.baixa=async()=>{throw new Error("x")};
      poeNuvem("b",ficha("B1",1));await olhaDrive();seguirEmendas();const antes=!!lerAssoc("b").casos.X;DR.baixa=bx;await olhaDrive();await esp(800);const depois=!!lerAssoc("b").casos.X;
      brutoEm=null;est().docs={ata:{tem:true,arquivos:[{id:"f1",nome:"x.pdf"}]}};F.gravar();cofre.todos=async()=>[{id:"f1",nome:"x.pdf",tamanho:20000000,dados:new ArrayBuffer(5)}];await enviaDrive(1);await enviaDrive(1);sai({antes,depois,aviso:AVISOS.at(-1),erro:dr.erro});""")
    assert v["antes"] is False and v["depois"] is True
    assert v["aviso"] == "O Drive já estava em dia, menos 1 arquivo grande." and "1 arquivo grande ficou" in v["erro"]


def test_a_excluida_do_lugar_padrao_nao_volta_sozinha():
    v = _tela(ESP + LENTO + """registra=regL;PADRAO="a";comeca(ficha("Primeira",9));await enviaDrive();await olhaDrive();guardaNoLixo("a","Primeira");saiDaLista("a");await olhaDrive();const of=dr.mais.length,n=await trazFichas();await enviaDrive(1);sai({lista:lista().length,of,n,la:nv()});""")
    assert v == {"lista": 1, "of": 0, "n": 0, "la": "Primeira"}


def test_desfazer_a_exclusao_nao_faz_da_propria_ficha_uma_novidade():
    v = _tela(ESP + DUAS + """comeca(ficha("A1",1));duas();await enviaDrive(1);await olhaDrive();const b=lerAssoc("b");b.perfil.telefone="9";GUARDA.set("amc_farol_v1_b",JSON.stringify(b));guardaNoLixo("b","B1");saiDaLista("b");volta(lixo()[0].k);await enviaDrive(1);sai({of:dr.mais.length,subiu:NUVEM.b.txt.includes("telefone")});""")
    assert v == {"of": 0, "subiu": True}


def test_o_cadastro_completa_a_daqui_mesmo_com_uma_repetida_no_drive():
    v = _tela(ESP + CAD + """comeca(ficha("A1",1));await enviaDrive();await olhaDrive();poeNuvem("z",ficha("A1",4));cad("11222333000181","A1");await olhaDrive();sai({visto,n:lista().length,cad:(est().cadastros||lerAssoc("a").cadastros||[]).length});""")
    assert v == {"visto": 1, "n": 1, "cad": 1}


def test_a_do_drive_nao_desaloja_associacao_de_outro_cnpj():
    v = _tela(ESP + LENTO + """registra=regL;PADRAO="a";comeca(ficha("Um",3));await enviaDrive();await olhaDrive();guardaNoLixo("a","Um");saiDaLista("a");await esp(5);Object.assign(est().perfil,{razao_social:"Outra",cnpj:"99888777000166"});registra();F.gravar();await olhaDrive();ficaDaqui("a");await esp(200);
      volta(lixo().find(x=>x.como==="a do Drive, não usada").k);await enviaDrive(1);sai({n:lista().length,la:nv()});""")
    assert v == {"n": 2, "la": "Outra"}


def test_o_que_sai_enquanto_o_farol_olha_nao_e_oferecido():
    v = _tela(ESP + DUAS + LENTO + """comeca(ficha("A1",1));duas();await enviaDrive(1);await olhaDrive();poeNuvem("b",ficha("B2",5));poeNuvem("c",ficha("C",5));lento(60,d=>d.acao==="baixa");const p=olhaDrive();await esp(90);guardaNoLixo("b","B1");saiDaLista("b");await p;const um=dr.mais.map(x=>x.id);
      dr.mais=[];const q=olhaDrive();await esp(20);DR.desliga();await q;sai({um,dois:dr.mais.length});""")
    assert v == {"um": ["c"], "dois": 0}


def test_a_falha_de_leitura_nao_vira_falha_da_gravacao_e_a_guardada_leva_os_links():
    v = _tela(ESP + DUAS + """comeca(ficha("A1",1));duas();await enviaDrive(1);await olhaDrive();const D2=ficha("B2",5);D2.docs={ata:{tem:true,arquivos:[{id:"f9",nome:"x.pdf"}]}};poeNuvem("b",D2);const bx=DR.baixa;DR.baixa=async()=>{throw new Error("x")};est().perfil.telefone="1";F.gravar();await enviaDrive(1);const falha=GUARDA.get("amc_farol_drive_falha")||"";
      DR.baixa=bx;await olhaDrive();dr.tudo.find(a=>a.pasta==="pb").arquivos=[{farol:"f9",id:"q",url:"https://drive.google.com/file/d/q"}];ficaDaqui("b");sai({falha,url:JSON.parse(GUARDA.get("amc_farol_lixo_"+lixo()[0].k)).docs.ata.arquivos[0].url});""")
    assert v == {"falha": "", "url": "https://drive.google.com/file/d/q"}
