"""R99 (titular, 27/12/2026, 9h15): os anos como filtro, um ou vários; a ficha com todas as fontes de todos os anos; o clique fora fecha."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.painel import oscs as O

PAGINA = Path("eldorado/base/painel/pagina")
JS = (PAGINA / "oscs.js").read_text(encoding="utf-8")


def test_a_legenda_e_a_frase_do_total_sairam():
    assert "os-leg" not in JS and "Só entra na soma" not in JS and "em todos os anos lidos. " not in JS
    assert re.search(r'letra\(k,cheia,t\)\{return .+os-sr', JS), "o que a letra quer dizer continua no texto acessível"


def test_o_clique_fora_fecha_a_janela():
    assert "getBoundingClientRect" in JS and 'addEventListener("pointerdown"' in JS and "m.close()" in JS


def test_o_presidente_vem_com_a_origem_e_o_celular_fica_fora():
    d = O._ler(O.PASTA, "oscs-go")
    p = [e["presidente"] for e in d["entidades"] if e.get("presidente")]
    assert len(p) > 800 and all(x["nome"] and x["cargo"] and x["origem"] in ("Receita Federal", "documento da emenda") for x in p)
    assert all(x.get("ano") and x.get("data") for x in p if x["origem"] == "documento da emenda") and any(x.get("receita") for x in p)
    e = {"cnpj": "11222333000181", "nome": "Casa", "contato": {"whatsapp": ["(62) 99999-0000"], "fonte": "Processo 1"}}
    assert any("celular" in f for f in O.so_publico({"entidades": [e]}))
    assert any("presidente" in f for f in O.so_publico({"entidades": [{"cnpj": "1", "nome": "Casa", "presidente": {"nome": "X", "telefone": "1"}}]}))
    for x in d["entidades"]:                             # o celular só com o site da própria entidade lido
        for t in (x.get("contato") or {}).get("telefones") or []:
            assert (x.get("site") or {}).get("lido") or not re.match(r"\(\d\d\) [6-9]\d{3,4}-", t), x["cnpj"]


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_os_anos_marcados_mandam_na_lista_nas_letras_no_total_e_na_janela(tmp_path):
    for nome, v in O.montar().items():
        (tmp_path / nome).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    prova = tmp_path / "prova.js"
    prova.write_text(PROVA.replace("ONDE", str(tmp_path)).replace("TELA", str((PAGINA / "oscs.js").resolve())), encoding="utf-8")
    r = subprocess.run(["node", str(prova)], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]


PROVA = r"""
const fs=require("fs"); const ev={}; const caixa={dataset:{},innerHTML:"",addEventListener:(n,f)=>ev[n]=f,scrollIntoView(){}};
let modal=""; global.window=global; global.document={getElementById:i=>i==="oscs-caixa"?caixa:null}; window.abreModal=(a,b)=>{modal=a+b;};
global.fetch=u=>Promise.resolve({ok:true,json:()=>Promise.resolve(JSON.parse(fs.readFileSync("ONDE/"+u.replace("dados/","").split("?")[0],"utf8")))});
eval(fs.readFileSync("TELA","utf8"));
const espera=()=>new Promise(r=>setTimeout(r,250)), clica=d=>ev.click({target:{closest:()=>({dataset:d})}}), diz=(c,m)=>{if(!c){console.log(m);process.exit(1);}};
const D=JSON.parse(fs.readFileSync("ONDE/oscs_goias.json","utf8")), FI=JSON.parse(fs.readFileSync("ONDE/oscs_fichas.json","utf8"));
const DIN=v=>v>=1e9?"R$ "+(v/1e9).toFixed(1).replace(".",",")+" bi":v>=1e6?"R$ "+(v/1e6).toFixed(1).replace(".",",")+" mi":v>=1e3?"R$ "+Math.round(v/1e3)+" mil":"R$ "+Math.round(v);
const linhas=()=>caixa.innerHTML.split('class="os-l"').slice(1).map(x=>x.split("</li>")[0]), conta=()=>+caixa.innerHTML.match(/role="status">([\d.]+) entidade/)[1].replace(/\./g,"");
function confere(anos){let antes=1e18; for(const x of linhas()){const id=x.match(/data-ent="(\d+)"/)[1], l=D.linhas.find(l=>l[0]===id), v=l[19].filter(h=>!anos.length||anos.includes(h[0])), t=v.reduce((s,h)=>s+h[3],0);
  diz([...x.matchAll(/data-hist="\d+" data-ano="(\d+)"/g)].map(y=>+y[1]).join()===(anos.length?anos:D.anos).join(),"os botões da linha são os anos marcados: "+id);
  diz(!anos.length||v.length,"só entra quem tem recurso nos anos marcados: "+id);
  const letras=[...x.matchAll(/aria-hidden="true">([MEF])</g)].map(y=>y[1]).join(""), quer=["m","e","f"].filter(k=>v.some(h=>h[1]===k)).join("").toUpperCase(); diz(letras===quer,"letras "+id+" "+letras+" "+quer);
  const val=(x.match(/class="os-v">([^<]+)</)||[])[1]; diz(t?val===DIN(t):!val,"total "+id+" "+val+" "+DIN(t)); diz(t<=antes,"ordem pelo valor dos anos marcados: "+id); antes=t;}}
(async()=>{window.desenhaOscs(); await espera(); const A=D.anos; confere([]); const todas=conta(); diz(todas===D.linhas.length,"sem ano marcado, todas");
  const quantas=an=>D.linhas.filter(l=>l[19].some(h=>an.includes(h[0]))).length;
  clica({ano:String(A[4])}); confere([A[4]]); diz(conta()===quantas([A[4]]),"um ano");
  clica({ano:String(A[2])}); confere([A[2],A[4]]); diz(conta()===quantas([A[2],A[4]]),"dois anos somam as entidades de um e de outro"); diz(caixa.innerHTML.includes("em "+A[2]+" e "+A[4]),"a tela diz quais anos");
  const id=linhas()[0].match(/data-ent="(\d+)"/)[1], l=D.linhas.find(l=>l[0]===id); clica({hist:id,ano:String(A[4])}); await espera();
  const pin=[...modal.matchAll(/class="os-pin"><b>([^<]+)</g)].map(x=>+x[1].replace(/[^\d-]/g,"")), s=a=>l[19].filter(h=>a.includes(h[0])).reduce((t,h)=>t+h[3],0);
  diz(Math.abs(pin[0]-s([A[4]]))<=9&&Math.abs(pin[1]-s([A[2],A[4]]))<=9,"a janela soma só os anos marcados"); diz(!modal.includes("<summary>Antes de "),"nem mostra os outros");
  clica({ent:id}); const anos=[...new Set(FI[id].recursos.filter(r=>!r.dup).map(r=>r.ano||0))]; diz((modal.match(/<details class="os-dob" open>/g)||[]).length===anos.length,"a ficha mostra todos os anos: "+anos);
  diz((modal.match(/<tr><td><b>/g)||[]).length===FI[id].recursos.filter(r=>!r.dup).length,"e todos os recursos de todas as fontes"); diz(!/undefined|NaN|\[object/.test(modal),"ficha");
  for(const m of D.linhas.filter(l=>l[19].length).slice(0,300)){clica({ent:m[0]}); diz(!/undefined|NaN|Infinity|\[object/.test(modal),"ficha "+m[0]);}
  clica({ano:String(A[4])}); clica({ano:String(A[2])}); confere([]); diz(conta()===todas,"tirando todos, volta o período inteiro");
})();
"""
