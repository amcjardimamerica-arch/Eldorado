"""R141 e R142 (titular, 01/01/2027: «faça», ao plano de mostrar no gráfico a atuação cadastrada por baixo da comprovada e de o Farol oferecer a ficha mais nova do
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
    assert any("ficha mais nova no seu Drive" in a for a in v["avisos"])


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
      await olhaDrive();const ids=dr.mais.map(x=>x.id),t=fichasDoDrive();ficaDaqui("b");await olhaDrive();sai({ids,t,resta:dr.mais.length,lista:lista().length});""")
    assert v["ids"] == ["b"] and "não está neste navegador" in v["t"] and v["resta"] == 0 and v["lista"] == 1


def test_sem_conseguir_olhar_o_drive_nada_sobe():
    v = _tela("""comeca(ficha("Velha",0));poeNuvem("a",ficha("Nova",16));CAIU=true;await enviaDrive();CAIU=false;const antes=PEDIDOS.includes("guarda");
      const b=DR.baixa;DR.baixa=async()=>{throw new Error("caiu")};await olhaDrive();await enviaDrive();DR.baixa=b;sai({antes,depois:PEDIDOS.includes("guarda"),preso:dr.indo});""")
    assert v == {"antes": False, "depois": False, "preso": False}


def test_o_navegador_sem_a_ficha_diz_como_ela_chega():
    v = _tela("""comeca();const ligado=semFicha({});DR.desliga();sai({ligado,vazia:semFicha({}),cheia:semFicha({razao_social:"X"}),evento:semFicha({experiencias:[{}]})});""")
    assert v["ligado"] == v["cheia"] == v["evento"] == "" and 'data-a="dr-liga"' in v["vazia"] and 'data-m="copia"' in v["vazia"]


def test_a_atuacao_cadastrada_aparece_sem_valer_ponto():
    v = _tela("""const E=p=>({perfil:{experiencias:[1,2,3].map(i=>({id:"e"+i,titulo:"E"+i,ano:"2025",area:"cultura",provas:i===1&&p?[{tipo:"relatorio"},{tipo:"fotos"},{tipo:"presenca"}]:[]}))}}),R=p=>M.radar(E(p),G,"2027-01-01"),z=R(0),c=R(1),n=M.radar({perfil:{experiencias:[]}},G,"2027-01-01");
      sai({zero:radarSvg(z),com:radarSvg(c),nada:radarSvg(n),mini:radarMini(z),v:[z,c].map(r=>r.eixos.find(x=>x.id==="cultura").v),prov:z.provadas});""")
    assert v["v"] == [0, 33] and v["prov"] == 0, "a linha tracejada não soma ponto: a conta da R91 é a mesma"
    assert 'class="ra-d"' in v["zero"] and 'class="ra-p"' not in v["zero"] and 'class="ra-o"' in v["zero"] and "à espera de prova: Cultura, até 100" in v["zero"]
    assert v["com"].index('class="ra-d"') < v["com"].index('class="ra-p"'), "a cadastrada fica por baixo da comprovada"
    assert 'class="ra-d"' not in v["nada"] and 'class="ra-d"' in v["mini"]
    css = (PAG / "farol-gestao.css").read_text(encoding="utf-8")
    assert re.search(r"\.ra-d\{[^}]*stroke-dasharray", css) and "cadastrada, falta a prova" in JS and "comprovada, a que vale ponto" in JS


def test_a_fundacao_nao_vira_atividade_nem_prova_de_experiencia():
    """A data de fundação não diz que a associação nunca parou, e a certidão do cartório prova um marco, não o que ela faz."""
    v = _tela("""const f={id:"x",nome:"X",orgao:"O",base:[],requisitos:[{doc:"experiencia",nome:"Experiência"}]},E=t=>({perfil:{fundada_em:"1983-04-24",experiencias:[{id:"1",titulo:"T",tipo:t,provas:[{tipo:"outro"}]}]}});
      sai({marco:M.inscricao(f,E("marco"),"2027-01-01").itens?.[0].ok,evento:M.inscricao(f,E("evento"),"2027-01-01").itens?.[0].ok,ficha:M.ficha(E("marco")).map(x=>x.rotulo||x.nome||x[0]||JSON.stringify(x))});""")
    assert v["marco"] is False and v["evento"] is True and "Data de fundação" in v["ficha"] and "Data de abertura" not in v["ficha"]
    assert "Em atividade desde" not in (PAG / "farol-motor.js").read_text(encoding="utf-8")
