"""R130 (titular, 01/01/2027): «O eldorado tem um botão no canto direito inferior que sobe a pagina para o topo. Aplique o mesmo botão no Farol quando a
pagina for longa»."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PAG = Path("eldorado/base/painel/pagina")
PAINEL, FAROL, CSS = ((PAG / n).read_text(encoding="utf-8") for n in ("dashboard.html", "farol.html", "farol-gestao.css"))
BOTAO = re.compile(r'<button id="btn-topo".+?</button>')
ROTINA = re.compile(r'\(function\(\)\{var b=document\.getElementById\("btn-topo"\).+?\}\);\}\)\(\);', re.S)


def test_o_farol_tem_o_mesmo_botao_do_eldorado():
    assert BOTAO.findall(FAROL) == BOTAO.findall(PAINEL) and len(BOTAO.findall(FAROL)) == 1
    assert ROTINA.search(FAROL).group(0) == ROTINA.search(PAINEL).group(0)
    estilo = re.search(r"<style>(#btn-topo\{.+?)</style>", PAINEL, re.S).group(1)
    assert estilo in CSS and "right:18px;bottom:18px" in estilo and (PAG / "img/logo-topo.png").exists()


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_o_botao_so_aparece_depois_de_descer_e_leva_ao_alto():
    prova = """const on={},c=new Set(),b={classList:{toggle:(k,v)=>v?c.add(k):c.delete(k)},addEventListener:(t,f)=>on[t]=f};let foi=null;
const window={scrollY:0,addEventListener:(t,f)=>on[t]=f,scrollTo:o=>foi=o},document={getElementById:()=>b,documentElement:{scrollTop:0}};
""" + ROTINA.search(FAROL).group(0) + """
const r=[];for(const y of [0,300,301,2000,0]){window.scrollY=y;on.scroll();r.push(c.has("ver"))}on.click();console.log(JSON.stringify([r,foi.top]))"""
    r = subprocess.run(["node", "-e", prova], capture_output=True, text=True, timeout=30, check=True).stdout.strip()
    assert r == "[[false,false,true,true,false],0]"
