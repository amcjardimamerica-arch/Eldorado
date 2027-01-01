"""R135 (titular, 01/01/2027): «Verifique por qual motivo o Farol não indicou a emenda […] que recebi ano passado. Ao ser diagnosticado uma emena e tendo
esta associação vinculo no sistema ela deve ser maepada e vinculado o acompanhamento da emenda». Os CNPJs e nomes daqui são inventados."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.painel.oscs_emendas_entidade import CAMPOS, por_entidade

PAG = Path("eldorado/base/painel/pagina")
MOTOR, JS = ((PAG / n).read_text(encoding="utf-8") for n in ("farol-motor.js", "farol-gestao.js"))
A, B = "11222333000181", "44555666000199"
FICHAS = {
    A: {"recursos": [
        {"tipo": "emenda", "mecanismo": "emenda estadual 77", "em": "e2025/77", "ano": 2025, "esfera": "estadual", "autor": "Dep. Fulano de Tal", "valor": 50000.0,
         "destinado": 50000.0, "empenhado": 50000.0, "pago": 50000.0, "situacao": "pago", "data": "2025-12-26", "processo": "202500005099999",
         "andamento": "Pago pelo Estado em 26/12/2025, Termo de Fomento 900/2025", "objeto": "Custeio", "orgao": "Secretaria", "fonte": "https://dadosabertos.go.gov.br/x"},
        {"tipo": "emenda", "dup": True, "ano": 2025, "esfera": "estadual", "autor": "Dep. Fulano de Tal", "valor": 50000.0, "situacao": "indicado"},
        {"tipo": "emenda", "em": "m2026/1.46", "ano": 2026, "esfera": "municipal", "autor": "Sicrana", "valor": 40000.0, "destinado": 40000.0, "empenhado": 40000.0,
         "situacao": "empenhado", "data": "2026-12-21"},
        {"tipo": "emenda", "em": "e2021/9", "ano": 2021, "esfera": "estadual", "autor": "Dep. Antigo", "valor": 10.0, "pago": 10.0, "situacao": "pago"},
        {"tipo": "emenda", "em": "m2025/5", "ano": 2025, "esfera": "municipal", "autor": "Vereador Recusado", "valor": 7.0, "situacao": "indicado",
         "andamento": "Não acatada"},
        {"tipo": "governo federal", "ano": 2025, "valor": 9.0, "situacao": "pago"},
    ]},
    B: {"recursos": [{"tipo": "emenda", "em": "f2025/20250001", "ano": 2026, "esfera": "federal", "autor": "Beltrano", "valor": 30.0, "pago": 30.0, "situacao": "pago"},
                     {"tipo": "emenda", "em": "f2025/20250001", "ano": 2025, "esfera": "federal", "autor": "Beltrano", "valor": 70.0, "pago": 70.0, "situacao": "pago"},
                     {"tipo": "emenda", "ano": 2026, "esfera": "federal", "autor": "X", "valor": 1.0, "conf": 1, "situacao": "pago"}]},
}
NOMES = {A: "Associação dos Moradores do Bairro Inventado", B: "Instituto Outro Nome Qualquer"}
REG = por_entidade(FICHAS, NOMES, "2027-01-01")
ONI = {"exercicio": 2026, "pagina": "https://exemplo.org/emendas.html", "entidades": {}, "emendas": [
    {"id": "M-1.46", "esfera": "municipal", "ano": 2026, "numero": "1.46", "parlamentar": "Sicrana", "entidade": "AMBI", "cnpj": A, "valor": 40000.0,
     "empenhado": 40000.0, "situacao": "Empenhada", "processo": "26.4.000000999-0"}]}


def node(js, **dados):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    cab = ('const D=JSON.parse(require("fs").readFileSync(0,"utf8")),M=require("./eldorado/base/painel/pagina/farol-motor.js");let n=0;const nid=p=>p+"novo"+(++n),'
           'est=(cnpj,x)=>({perfil:{cnpj,razao_social:"",areas:[]},casos:{},...x}),acha=(e,o,r)=>M.emendas(o===undefined?D.oni:o,e,r===undefined?D.reg:r).nossas,'
           'segue=(e,h,o,r)=>M.acompanhaEmendas(e,acha(e,o,r),h||"2027-01-01",nid,x=>"https://l/"+x.id),sai=x=>process.stdout.write(JSON.stringify(x));')
    r = subprocess.run(["node", "-e", cab + js], input=json.dumps({"oni": ONI, "reg": REG, **dados}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def test_a_emenda_do_ano_passado_so_no_registro_e_achada_e_vira_processo():
    v = node('const e=est("11.222.333/0001-81"),semreg=acha(e,D.oni,null).length,r=segue(e),r2=segue(e);sai({semreg,r,r2,casos:e.casos})')
    assert v["semreg"] == 1, "só com o Onisciente, a do ano passado não aparece: era o defeito"
    c = next(x for x in v["casos"].values() if x["emenda_chave"] == "e2025/77")
    assert c["estado"] == "em_execucao" and c["termo"] == "900/2025" and c["protocolo"] == "202500005099999" and c["valor_aprovado"] == "50.000,00"
    assert c["parcelas"] == [{"nome": "Pago, segundo a fonte pública", "em": "2025-12-26", "valor": "50.000,00", "recebida": True, "da_fonte": True, "pago_fonte": 50000}]
    assert "Fulano de Tal" in c["titulo"] and "Dep" not in c["titulo"] and not (c.get("execucao") or {}).get("fim"), "o fim da vigência a fonte não diz: não se inventa"
    assert len(v["r"]["novas"]) == 2 and not v["r2"]["novas"] and not v["r2"].get("mudou"), "na segunda vez nada nasce nem muda"


def test_o_processo_anda_com_a_fonte_e_nunca_volta():
    v = node('''const e=est("11222333000181");const f=(pago,sit)=>{const o=JSON.parse(JSON.stringify(D.oni));Object.assign(o.emendas[0],{pago,empenhado:sit?40000:0,situacao:sit||"Em análise"});return o;};
      const id="M-m2026x1x46",p=[];const passo=(o)=>{const r=segue(e,"2027-02-01",o,null);p.push([e.casos[id].estado,r.andaram.length]);};
      passo(f(0,""));passo(f(0,"Empenhada"));passo(f(15000,"Empenhada"));const parc1=e.casos[id].parcelas[0].valor;passo(f(40000,"Paga"));const parc2=e.casos[id].parcelas.map(x=>x.valor);
      e.casos[id].estado="prestacao_de_contas";e.casos[id].emenda_passo=2;passo(f(40000,"Paga"));e.casos[id].estado="selecionada";passo(f(40000,"Paga"));sai({p,parc1,parc2});''')
    assert v["p"] == [["submetida", 0], ["selecionada", 1], ["em_execucao", 1], ["em_execucao", 0], ["prestacao_de_contas", 1], ["selecionada", 0]]
    assert v["parc1"] == "15.000,00" and v["parc2"] == ["40.000,00"], "a parcela da fonte cresce, não se repete"


def test_o_que_a_pessoa_registrou_ou_tirou_e_respeitado():
    v = node('''const e=est("11222333000181",{casos:{"M-meu":{estado:"prestacao_de_contas",protocolo:"2025.0000.5099999",termo:"do meu jeito",parcelas:[{valor:"1"}]}},emendas_fora:{"m2026/1.46":"2027-01-01"}});
      const r=segue(e);sai({r,casos:e.casos})''')
    assert v["r"]["novas"] == [] and v["r"]["ligadas"] == 1 and list(v["casos"]) == ["M-meu"]
    c = v["casos"]["M-meu"]
    assert c["emenda_chave"] == "e2025/77" and c["termo"] == "do meu jeito" and c["estado"] == "prestacao_de_contas" and c["parcelas"] == [{"valor": "1"}]
    assert "emendas_fora" in JS[JS.index('"caso-apaga":'):][:700] and "delete (est().emendas_fora||{})" in JS, "tirar marca; pedir de novo desmarca"
    v = node('const L=require("./eldorado/base/painel/pagina/farol.js");sai((L.logica||L).trazer({perfil:{},emendas_fora:{x:"2027-01-01"}}).emendas_fora||{})')
    assert v == {"x": "2027-01-01"}, "a marca do que ela tirou sobrevive ao fechar e abrir a página"


def test_so_o_cnpj_cria_processo_e_a_antiga_fica_mapeada():
    v = node('''const e=est("",{perfil:{cnpj:"",razao_social:"Associação dos Moradores do Bairro Inventado",areas:[]}}),l=acha(e);const r=segue(e);
      const c=est("11222333000181"),lc=acha(c);segue(c);const h=est("11222333000181");segue(h,"2029-06-01");
      sai({nome:l.map(x=>x.nossa),novas:r.novas.length,mapeadas:lc.map(x=>x.chave||x.id).sort(),casos:Object.values(c.casos).map(x=>x.emenda_chave).sort(),depois:Object.keys(h.casos)})''')
    assert set(v["nome"]) == {"nome"} and v["novas"] == 0, "pelo nome, a pessoa confirma"
    assert v["mapeadas"] == ["M-1.46", "e2021/9", "e2025/77", "m2025/5"] and v["casos"] == ["e2025/77", "m2026/1.46"]
    assert v["depois"] == [], "fora dos três exercícios nada nasce sozinho"


def test_a_mesma_emenda_nas_duas_fontes_e_uma_so():
    v = node('''const e=est("11222333000181"),o=JSON.parse(JSON.stringify(D.oni));const a=acha(e).filter(x=>x.ano===2026).length;
      o.emendas[0].numero="146";const b=acha(e,o).filter(x=>x.ano===2026);o.emendas[0].valor=1;const c=acha(e,o).filter(x=>x.ano===2026).length;
      segue(e);const q=Object.keys(e.casos).length;e.casos["M-m2026x1x46"].emenda="g-m2026-1-46";segue(e);sai({a,b:b.length,c,n:q,n2:Object.keys(e.casos).length})''')
    assert v == {"a": 1, "b": 1, "c": 2, "n": 2, "n2": 2}


def test_a_emenda_paga_pelo_estado_aparece_paga():
    casos = [["Paga pelo Estado", {"pago_pelo_estado": 5}, 4], ["Empenhada pelo Estado", {}, 2], ["Indicada, sem empenho", {}, 1], ["Em análise no Estado", {}, 1],
             ["Indicação alterada", {}, 1], ["Não acatada", {}, 0], ["Pagamento efetuado", {}, 4], ["Empenhada", {"empenhado": 1}, 2], ["termo publicado", {}, 2],
             ["sem pagamento na fonte", {}, 1]]
    v = node("sai(D.casos.map(([s,x])=>M.passoEmenda({situacao:s,...x})))", casos=casos)
    assert v == [c[2] for c in casos]
    assert "ainda não publica empenho nem pagamento" not in JS


def test_o_arquivo_por_entidade_junta_as_partes_e_nao_repete():
    linhas = {c: [dict(zip(REG["campos"], x, strict=True)) for x in v[1]] for c, v in REG["itens"].items()}
    assert len(linhas[A]) == 4, "a linha repetida e o que não é emenda ficam fora"
    (f,) = linhas[B]
    assert f["pago"] == f["valor"] == 100.0 and f["ano"] == 2025 and f["numero"] == "20250001", "a paga em duas partes é uma só, no ano dela"
    e = next(x for x in linhas[A] if x["chave"] == "e2025/77")
    assert e["termo"] == "900/2025" and e["pago"] == 50000.0 and e["numero"] == "77" and tuple(REG["campos"]) == CAMPOS


def test_o_arquivo_entra_na_publicacao_e_o_cnpj_nao_vai_no_pedido():
    fonte = Path("eldorado/base/painel/oscs.py").read_text(encoding="utf-8")
    i = fonte.index('saida["oscs_emendas_entidade.json"]')
    assert i < fonte.index("guarda.limpar_tudo(saida)") < fonte.index("guarda.conferir(saida)"), "passa pela mesma guarda de dados proibidos"
    assert 'publico("oscs_emendas_entidade")' in JS and not re.search(r"publico\([^)]*cnpj", JS) and "fetch(" not in MOTOR
    assert "R135" in JS and "REG_ERRO" in JS and "emendas de anos anteriores não carregaram agora" in JS


def test_toda_associacao_do_navegador_e_acompanhada_pelas_telas_de_verdade():
    """As telas inteiras, com duas associações guardadas: a que está aberta e a outra. As duas ganham os processos, e a tela leva ao projeto."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    cod = JS[:JS.index("(async function(){\n  if(ehCelular())")] + """
      brutoEm=DADOS.oni;regEm=DADOS.reg;cruzaEmendas();clearTimeout(cruzaEmendas.t);seguirEmendas();clearTimeout(redesenhaDepois.t);
      tela.em.v="quem";const t=tEmendas(),c=Object.values(est().casos).find(x=>x.emenda_chave==="e2025/77"),d=daEmenda(c);clearTimeout(avisa.t);
      sai({meus:Object.keys(est().casos),outra:Object.keys(JSON.parse(localStorage.getItem("amc_farol_v1_b")).casos),sem:JSON.parse(localStorage.getItem("amc_farol_v1_c")).casos,t,d,aviso:AV.textContent});
    })();"""
    cab = ('global.DADOS=JSON.parse(require("fs").readFileSync(0,"utf8"));const P="./eldorado/base/painel/pagina/",L=require(P+"farol.js");global.sai=x=>process.stdout.write(JSON.stringify(x));global.window=global;'
           'const G=new Map();global.localStorage={getItem:k=>G.has(k)?G.get(k):null,setItem:(k,v)=>G.set(k,String(v)),removeItem:k=>G.delete(k)};'
           'const E={perfil:{cnpj:"11.222.333/0001-81",razao_social:"Inventada",areas:[],experiencias:[]},projetos:[],casos:{}};'
           'localStorage.setItem("amc_farol_lista",JSON.stringify([{id:"a",nome:"A"},{id:"b",nome:"B"},{id:"c",nome:"C"}]));'
           'localStorage.setItem("amc_farol_v1_b",JSON.stringify({perfil:{cnpj:"44555666000199"},casos:{}}));localStorage.setItem("amc_farol_v1_c",JSON.stringify({perfil:{},casos:{}}));'
           'window.FarolDrive={ligado:()=>false};window.FarolMotor=require(P+"farol-motor.js");window.Farol={logica:L.logica||L,estado:()=>E,aberto:()=>"",associacao:()=>"a",gravar(){},guardou:()=>true};'
           'global.AV={classList:{add(){},remove(){}}};global.document={getElementById:k=>k==="fg-aviso"?AV:null,querySelector:()=>null,addEventListener(){}};global.matchMedia=()=>({matches:false});(0,eval)(DADOS.cod);setTimeout(()=>process.exit(0),50);')
    r = subprocess.run(["node", "-e", cab], input=json.dumps({"cod": cod, "oni": ONI, "reg": REG}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout, r.stderr[:900]
    v = json.loads(r.stdout)
    assert sorted(v["meus"]) == ["M-e2025x77", "M-m2026x1x46"] and v["outra"] == ["M-f2025x20250001"] and v["sem"] == {}
    assert "3 emendas entraram no acompanhamento" in v["aviso"]
    assert "Fulano de Tal para a associação" in v["t"] and 'href="#caso/M-e2025x77"' in v["t"] and "Acompanhar como processo" in v["t"].split("em-ant")[1]
    assert "fim da vigência" in v["d"] and v["d"].count("900/2025") == 1 and "Ver na fonte oficial" in v["d"]
