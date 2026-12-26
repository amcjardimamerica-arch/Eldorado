"""R92 (titular, 26/12/2026, 18h44: «Esse cadastro deve ser puxado automaticamente pelo Farol e tendo as informações do sistema»):
o cadastro que chega ao Drive entra sozinho na ficha. O que aqui se prende: nada que a pessoa escreveu se perde, tudo pode ser desfeito,
o link que liga o computador não vale para outro endereço, e o CNPJ não sai do navegador."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PAGINA = Path("eldorado/base/painel/pagina")
JS = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")

PREPARO = """
const m=new Map(),pedidos=[];globalThis.localStorage={getItem:k=>m.has(k)?m.get(k):null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)};
globalThis.fetch=async(u,o)=>{const d=JSON.parse(o.body);pedidos.push(d);return {json:async()=>d.token==="b".repeat(64)?{ok:false,erro:"usado"}:{ok:true,pagina:"https://exemplo.test/c/"}};};
new Function(require("fs").readFileSync("eldorado/base/painel/pagina/farol-drive.js","utf8")).call(globalThis);
const D=globalThis.FarolDrive,M=require("./eldorado/base/painel/pagina/farol-motor.js");
const P=[{id:"representante",tipo:"texto",onde:"perfil.representante"},{id:"email",tipo:"texto",onde:"perfil.email"},{id:"contador",tipo:"sim",onde:"resp.contador"},{id:"areas",tipo:"areas",onde:"perfil.areas"},{id:"cmas",tipo:"registro",onde:"registros.cmas"}];
const resp=(e,q)=>M.resposta(e,q,{},"2026-12-26");let n=0;const novo=p=>p+(++n),diz=x=>process.stdout.write(JSON.stringify(x));
"""


def _node(corpo):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    r = subprocess.run(["node", "-e", PREPARO + corpo], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def test_o_cadastro_completa_mostra_a_diferenca_e_se_desfaz():
    d = _node("""
      const E={perfil:{representante:"Ana",areas:["cultura"],experiencias:[{id:"e0",titulo:"Festa"}],registros:{}},pessoas:{diretoria:[{nome:"Ana"}]}};
      const c={respostas:{representante:"ANA.",email:"a@b.com",contador:"talvez",areas:["cultura","esporte"],cmas:"tem",diretoria:[{cargo:"Presidente",nome:"Bia"}],voluntarios_lista:[{nome:"Ivo",whatsapp:"62"}]},eventos:[{titulo:"festa"},{titulo:"Mutirão",ano:"2025"}],precisa:"Sede"};
      const r=D.junta(E,c,P,M.responder,resp,novo,"2026-12-26"),depois=JSON.parse(JSON.stringify(E));E.docs={estatuto:{tem:true,arquivos:[{id:"l1",cad:"c1"}]},ata:{tem:true,arquivos:[{id:"f1"},{id:"l2",cad:"c1"}]}};
      E.perfil.registros.cmas="nao";D.retira(E,{...r,id:"c1",docs:["estatuto"]},P,M.responder,resp);diz({r,depois,E});""")
    r, e, fim = d["r"], d["depois"], d["E"]
    assert e["perfil"]["representante"] == "Ana" and e["perfil"]["areas"] == ["cultura"] and e["pessoas"]["diretoria"] == [{"nome": "Ana"}]
    assert [x["id"] for x in r["preenchidos"]] == ["email", "cmas"] and e["perfil"]["email"] == "a@b.com"             # «talvez» não é resposta que o Farol conhece
    assert [x["id"] for x in r["diferentes"]] == ["areas", "pessoas.diretoria"]                                        # «ANA.» e «Ana» são a mesma resposta
    assert [x["titulo"] for x in e["perfil"]["experiencias"]] == ["Festa", "Mutirão"] and all(not x.get("provas") for x in e["perfil"]["experiencias"])
    assert fim["perfil"]["email"] == "" and fim["perfil"]["registros"]["cmas"] == "nao"                                # o que a pessoa mudou depois fica
    assert [x["titulo"] for x in fim["perfil"]["experiencias"]] == ["Festa"] and "voluntarios" not in fim["pessoas"] and "notas_cadastro" not in fim
    assert fim["docs"]["estatuto"]["tem"] is False and fim["docs"]["ata"]["arquivos"] == [{"id": "f1"}] and fim["docs"]["ata"]["tem"] is True


def test_o_link_liga_uma_vez_e_so_no_endereco_do_drive():
    d = _node("""
      const cod=o=>Buffer.from(JSON.stringify(o)).toString("base64url"),bom="https://script.google.com/macros/s/"+"a".repeat(30)+"/exec",t="c".repeat(64),nega=x=>{try{D.abreLink(x);return false;}catch(e){return true;}};
      (async()=>{const o=D.abreLink(cod({u:bom,t,p:"https://exemplo.test/c/"}));const antes=D.ligado();await D.ligaPor(o);const k=JSON.parse(m.get("amc_farol_drive")).k;let usado="";try{await D.ligaPor({...o,t:"b".repeat(64)});}catch(e){usado=e.message;}
      diz({antes,depois:D.ligado(),chave:/^[0-9a-f]{64}$/.test(k)&&k!==t,mandou:pedidos[0].nova===k&&pedidos[0].token===t,usado,ruins:[nega("lixo"),nega(cod({u:"https://outro.com/exec",t})),nega(cod({u:bom,t:"curto"})),nega("")]});})();""")
    assert d["antes"] is False and d["depois"] and d["chave"] and d["mandou"] and "já foi usado" in d["usado"] and d["ruins"] == [True] * 4


def test_a_ficha_guarda_o_que_veio_do_cadastro_ao_reabrir():
    js = (PAGINA / "farol.js").read_text(encoding="utf-8")
    t = js[js.index("function trazer(bruto)"):js.index("const perfilVazio")]
    assert all(f'"{k}"' in t for k in ("pessoas", "notas_cadastro", "cadastros", "arquivos_cadastro"))


def test_nada_e_enviado_antes_do_sim_e_o_segredo_sai_do_endereco():
    nav = JS[JS.index("function navega()"):][:700]
    assert 'startsWith("ligar/")' in nav and "history.replaceState" in nav and "ligaPor" not in nav
    porta = JS[JS.index("function janPorta("):JS.index("async function abrePorta(")]
    assert "ligaPor" not in porta and 'bt("dr-porta"' in porta and "seu próprio Drive" in porta
    recebe = JS[JS.index("async function recebeCadastro("):JS.index("/* o aviso no alto da Associação")]
    assert recebe.index("guardaDe(id,E)") < recebe.index("DR.guarda(") < recebe.index("DR.visto(")            # aqui, no Drive, e só então recebido


def test_o_cnpj_nao_sai_do_navegador_e_o_que_e_de_fora_tem_fonte():
    t = JS[JS.index("const SIS="):JS.index("/* outro computador: as fichas")]
    assert re.findall(r'l\("(\w+)"\)', t) == ["oscs_goias", "oscs_fichas"] and "?cnpj" not in t and "levantado_em" in t and t.count("fo(") == 3
    assert "provas" not in JS[JS.index('"sis-ev":'):][:420]
