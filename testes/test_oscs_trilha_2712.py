"""R101 (titular, 27/12/2026, 11h44): cada recurso com o objeto e a trilha; os caminhos do dinheiro; o histórico dos editais."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.painel import oscs as O
from eldorado.base.painel import oscs_trilha as T

PAGINA = Path("eldorado/base/painel/pagina")
CNPJ = "11222333000181"


def _um(r, **t):
    d = {"levantado_em": "2026-12-27", "entidades": [{"cnpj": CNPJ, "nome": "Casa", "razao": "Casa", "recursos": [{"situacao": "pago", "valor": 10.0, "ano": 2025, **r}]}]}
    T.trilhar(d, {"instrumentos": {}, "modalidades": [{"id": "go_pnab", "codigo": "concorrencia"}], **t})
    return d["entidades"][0]["recursos"][0]


def test_todo_recurso_sai_com_a_trilha_e_o_que_falta_e_dito():
    p = O.montar()
    r = [x for f in p["oscs_fichas.json"].values() for x in f.get("recursos") or []]
    assert len(r) > 12000 and all(x["via"] and len(x["sel"]) == 2 for x in r)
    ids = {m["id"] for m in p["oscs_caminhos.json"]["modalidades"]}
    assert {x["via"] for x in r} <= ids and {x["sel"][0] for x in r} <= set(T.SELECAO)
    vale = [x for x in r if not x.get("dup")]
    assert sum(bool(x.get("objeto")) for x in vale) > 0.95 * len(vale), "só fica sem objeto o que a fonte não diz"
    assert all(bool(x.get("objeto")) == bool(x["obj_de"]) for x in r)
    assert {x["inst"] for x in r if x.get("inst")} <= set(p["oscs_termos.json"])


def test_o_objeto_vem_do_termo_e_a_selecao_do_que_ele_declara():
    ins = {"900001": {"o": "Oficinas de música", "t": "Termo de fomento", "g": "MINISTERIO DA CULTURA", "cn": CNPJ, "sel": ["concorrencia", 1, "O termo diz: decorrente do Edital"]}}
    x = _um({"esfera": "federal", "tipo": "governo federal", "especie": "convênio ou parceria", "mecanismo": "termo de fomento 900001"}, instrumentos=ins)
    assert (x["objeto"], x["obj_de"], x["sel"], x["via"], x["inst"]) == ("Oficinas de música", "instrumento", ["concorrencia", 1], "fed_cultura", "900001")
    y = _um({"esfera": "federal", "tipo": "governo federal", "especie": "convênio ou parceria", "mecanismo": "termo de fomento 900002"}, instrumentos=ins)
    assert "objeto" not in y and y["obj_de"] == "" and y["sel"] == ["nv", 0], "o que ninguém declara não é adivinhado"


def test_quem_nao_foi_selecionado_nao_conta_como_recurso():
    url = "https://goias.gov.br/cultura/lista.pdf"
    r = {"esfera": "federal", "tipo": "lei de incentivo", "especie": "Política Nacional Aldir Blanc", "situacao": "aprovado", "fonte": url}
    for dito, fica in (("INABILITADO", "não contemplada"), ("Suplente", "suplente"), ("Aprovado", "aprovado")):
        assert _um(r, projetos={url: {CNPJ: [["Festival", 10.0, "", 80, dito]]}})["situacao"] == fica
    e = {"recursos": [{"situacao": "suplente", "ano": 2025, "esfera": "federal", "tipo": "x", "valor": 5}]}
    assert O.historico(e) == [] and "suplente" in (PAGINA / "oscs.js").read_text(encoding="utf-8")


def test_a_planilha_da_seds_que_multiplica_pelos_meses_e_corrigida():
    ins = {f"seds:{CNPJ}:1/2023": {"o": "Auxílio", "cn": CNPJ, "v": ["2023-01-01", ""], "sel": ["concorrencia", 1, "x"], "pl": [120.0, 2280.0, ""], "via": "go_auxilio", "t": "Termo", "g": "SEDS"}}
    x = _um({"esfera": "estadual", "tipo": "governo estadual", "especie": "convênio ou parceria", "mecanismo": "termo de fomento 001/2023", "valor": 2280.0, "situacao": "termo publicado",
             "fonte": "https://goias.gov.br/social/74806-2/"}, instrumentos=ins)
    assert x["valor"] == 120.0 and x["por_ano"] == 1


def test_os_caminhos_dizem_a_fonte_e_a_previsao_diz_a_base():
    t = T.ler()
    for m in t["modalidades"]:
        assert m["codigo"] in T.SELECAO and m["como_o_dinheiro_sai"] and m["periodicidade"] and m["prestacao_contas"], m["id"]
        assert m["fontes"] or m["nao_confirmado"] or m["esfera"] == "privada", m["id"]
    h = t["historico"]
    assert "não" in h["como_ler"] and h["geral"]["Goiás"]["aberto"][0] > 300
    for o in h["orgaos"]:
        assert o["assinados"] <= o["propostas"] and o["previsao"]["firme"] <= len(o["anos"])
        assert "Se repetir" in o["previsao"]["texto"] if o["previsao"]["firme"] else "Se repetir" not in o["previsao"]["texto"]


def test_nada_pessoal_nos_arquivos_abertos():
    p = O.montar()
    tudo = json.dumps([p["oscs_termos.json"], p["oscs_caminhos.json"]], ensure_ascii=False)
    tudo = re.sub(r"[\w.]+@(ovg\.org|[\w.]+gov)\.br", "", tudo)      # o endereço do órgão, para onde se manda a proposta
    assert not re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|[\w.]+@[\w.]+\.\w|\(\d\d\) ?9\d{4}", tudo)
    assert not re.search(r"(?i)poss[íi]vel cliente|prioridade para contato", tudo)


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_a_tela_mostra_o_objeto_a_trilha_e_os_caminhos(tmp_path):
    for nome, v in O.montar().items():
        (tmp_path / nome).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    prova = tmp_path / "prova.js"
    prova.write_text(PROVA.replace("ONDE", str(tmp_path)).replace("PAGINA", str(PAGINA.resolve())), encoding="utf-8")
    r = subprocess.run(["node", str(prova)], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]


PROVA = r"""
const fs=require("fs"), ev={}, dv={}; const caixa={dataset:{},innerHTML:"",addEventListener:(n,f)=>ev[n]=f,scrollIntoView(){}};
let modal=""; global.window=global; global.document={getElementById:i=>i==="oscs-caixa"?caixa:null,addEventListener:(n,f)=>(dv[n]=dv[n]||[]).push(f)}; window.abreModal=(a,b)=>{modal=a+b;};
global.fetch=u=>Promise.resolve({ok:true,json:()=>Promise.resolve(JSON.parse(fs.readFileSync("ONDE/"+u.replace("dados/","").split("?")[0],"utf8")))});
for(const n of ["oscs.js","oscs-trilha.js"])(0,eval)(fs.readFileSync("PAGINA/"+n,"utf8"));
const espera=()=>new Promise(r=>setTimeout(r,300)), clica=d=>ev.click({target:{closest:()=>({dataset:d})}}), diz=(c,m)=>{if(!c){console.log(m);process.exit(1);}}, lixo=/undefined|NaN|\[object|null/;
(async()=>{const FI=JSON.parse(fs.readFileSync("ONDE/oscs_fichas.json","utf8")); window.desenhaOscs(); await espera();
  const id=Object.keys(FI).find(k=>(FI[k].recursos||[]).some(r=>/^\d{6}$/.test(r.inst||"")&&!r.dup)); clica({ent:id}); await espera();
  const n=FI[id].recursos.filter(r=>!r.dup).length; diz((modal.match(/<b>Objeto:<\/b>/g)||[]).length===n,"o objeto em cada recurso"); diz((modal.match(/class="os-tri"/g)||[]).length===n,"a trilha em cada recurso");
  const r=FI[id].recursos.find(r=>/^\d{6}$/.test(r.inst||"")), dv_={innerHTML:"",textContent:""}, det={open:true,classList:{contains:c=>c==="os-tri"},dataset:{via:r.via,sel:r.sel.join("|"),inst:r.inst},querySelector:()=>dv_};
  dv.toggle[0]({target:det}); await espera(); diz(dv_.innerHTML.includes(r.inst)&&dv_.innerHTML.includes("Prestação de contas")&&dv_.innerHTML.includes("Seleção")&&!lixo.test(dv_.innerHTML),"os detalhes do termo: "+dv_.innerHTML.slice(0,900));
  clica({cad:"cam"}); await espera(); const t=caixa.innerHTML; diz(/Chance histórica/.test(t)&&/Quando cada ministério/.test(t)&&/nota de corte/.test(t)&&!lixo.test(t),"a tela dos caminhos"+(t.match(/.{60}(undefined|NaN|null).{60}/)||[""])[0]);
  const C=JSON.parse(fs.readFileSync("ONDE/oscs_caminhos.json","utf8")); for(const m of C.modalidades){modal="";window.OscsTrilha.abre(m.id);await new Promise(r=>setTimeout(r,2));diz(modal.includes("Como a entidade é escolhida")&&!lixo.test(modal),"caminho "+m.id+(modal.match(/.{60}(undefined|NaN|null).{60}/)||[""])[0]);}
  for(let i=0;i<C.historico.orgaos.length;i++){modal="";dv.click.forEach(f=>f({target:{closest:s=>/data-org/.test(s)?{dataset:{org:String(i)}}:null}}));diz(modal.includes("Programas")&&!lixo.test(modal),"órgão "+i);}
})();
"""
