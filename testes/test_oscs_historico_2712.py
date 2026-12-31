"""R97 (titular, 27/12/2026): as seis colunas, os botões de ano, a janela com quem enviou e o total recebido."""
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


def _rec(**k):
    return {"origem": "Fulana", "tipo": "emenda", "ano": 2025, "situacao": "pago", "esfera": "estadual", "fonte": "https://x.gov.br", **k}


def test_as_seis_colunas_na_ordem():
    cab = re.search(r'<div class="os-ent"><div class="os-cab" aria-hidden="true">(.+?)</div>', JS).group(1)
    cab = re.sub(r"'\+.+?\+'", "", cab)          # R99: com anos marcados, o título do total diz quais
    assert re.findall(r"<span[^>]*>([^<]+)</span>", cab) == ["Entidade", "Área de atuação", "Recursos por ano", "Origem", "Total recebido", "Dados"]
    for nome in ("municipal", "estadual", "federal"):
        assert re.search(rf'\["[MEF]","{nome}","#[0-9A-F]{{6}}"\]', JS), nome
    assert len(set(re.findall(r'"(?:municipal|estadual|federal)","(#[0-9A-F]{6})"', JS))) == 3, "as três letras têm cores distintas"


def test_o_historico_soma_so_o_pago_e_uma_vez():
    e = {"recursos": [_rec(valor=100, pago=100, empenhado=150), _rec(valor=100, pago=100, dup=True), _rec(situacao="indicado", valor=900, destinado=900),
                      _rec(tipo="empresa", esfera="federal", situacao="captado", valor=40), _rec(tipo="empresa", esfera="", ano=None, situacao="publicado", valor=7),
                      _rec(situacao="não acatada", valor=5)]}
    assert O.historico(e) == [[2025, "f", 0, 40, 0], [2025, "e", 1, 100, 1], [0, "", 0, 0, 1]]


def test_os_cinco_anos_avancam_sozinhos():
    assert O.anos_dos_botoes([[[2024, "f", 1, 9, 0]]], 2026) == [2022, 2023, 2024, 2025, 2026]
    assert O.anos_dos_botoes([[[2027, "m", 1, 9, 0]], []], 2026) == [2023, 2024, 2025, 2026, 2027]
    assert O.anos_dos_botoes([[[2099, "m", 1, 9, 0]]], 2026)[-1] == 2026, "ano errado na fonte não desloca os botões"


def test_o_total_da_lista_e_a_soma_dos_anos():
    lista = O.montar()["oscs_goias.json"]
    for linha in lista["linhas"]:
        assert abs(sum(h[3] for h in linha[19]) - linha[7]) <= 9, linha[0]
    for e in O._ler(O.PASTA, "oscs-go")["entidades"]:
        for r in e.get("recursos") or []:
            assert r.get("esfera", "") in ("", "municipal", "estadual", "federal") and r.get("especie"), e["cnpj"]


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_a_janela_do_ano_fecha_com_a_lista(tmp_path):
    for nome, v in O.montar().items():
        (tmp_path / nome).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    prova = tmp_path / "prova.js"
    prova.write_text(PROVA.replace("ONDE", str(tmp_path)).replace("TELA", str((PAGINA / "oscs.js").resolve())), encoding="utf-8")
    r = subprocess.run(["node", str(prova)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]


PROVA = r"""
const fs=require("fs"); const ev={}; const caixa={dataset:{},innerHTML:"",addEventListener:(n,f)=>ev[n]=f,scrollIntoView(){}};
let modal=""; global.window=global; global.document={getElementById:i=>i==="oscs-caixa"?caixa:null}; window.abreModal=(a,b)=>{modal=a+b;};
global.fetch=u=>Promise.resolve({ok:true,json:()=>Promise.resolve(JSON.parse(fs.readFileSync("ONDE/"+u.replace("dados/","").split("?")[0],"utf8")))});
eval(fs.readFileSync("TELA","utf8"));
const espera=()=>new Promise(r=>setTimeout(r,250)), clica=d=>ev.click({target:{closest:()=>({dataset:d})}}), diz=(c,m)=>{if(!c){console.log(m);process.exit(1);}};
const D=JSON.parse(fs.readFileSync("ONDE/oscs_goias.json","utf8")), real=v=>v?"R$ "+Number(v).toLocaleString("pt-BR",{maximumFractionDigits:0}):"R$ 0";
(async()=>{window.desenhaOscs(); await espera(); const li=caixa.innerHTML.split('class="os-l"');
  diz(li.length===61&&li.slice(1).every(x=>(x.match(/class="os-ano k/g)||[]).length===5),"cinco botões de ano em cada linha");
  const com=D.linhas.filter(l=>l[19].length); clica({hist:com[0][0],ano:String(D.anos[4])}); await espera();
  for(const l of com.slice(0,400)) for(const a of D.anos){const v=l[19].filter(h=>h[0]===a); if(!v.length)continue; modal=""; clica({hist:l[0],ano:String(a)});
    const t=v.reduce((s,h)=>s+h[3],0), pin=[...modal.matchAll(/class="os-pin"><b>([^<]+)</g)].map(x=>+x[1].replace(/[^\d-]/g,""));
    diz(Math.abs(pin[0]-t)<=9&&Math.abs(pin[1]-l[7])<=9,l[0]+" "+a+": janela "+pin+" lista "+t+" "+l[7]); diz(!/undefined|NaN|\[object/.test(modal),"janela "+l[0]);
    diz((modal.match(/sem pagamento verificado<\/h4>/g)||[]).length===(v.some(h=>h[4])?1:0),"o não pago aparece à parte: "+l[0]+" "+a);}
  clica({ano:String(D.anos[2])}); clica({ano:String(D.anos[3])}); clica({ano:String(D.anos[2])}); clica({esf:"f"}); clica({so:"emenda"}); const c=caixa.innerHTML.match(/data-ent="\d+"/g).map(x=>x.match(/\d+/)[0]);
  diz(c.length&&c.every(n=>D.linhas.find(l=>l[0]===n)[19].some(h=>h[0]===D.anos[3]&&h[1]==="f"&&h[2])),"os filtros de ano, origem e emenda");
})();
"""
