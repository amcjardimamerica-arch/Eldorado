"""Navegação do painel (titular, 31/12/2026): «abrem algumas paginas antes da pagina que o botão indica»; e a velocidade."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PAGINA = Path("eldorado/base/painel/pagina")
HTML = (PAGINA / "dashboard.html").read_text(encoding="utf-8")
MENU = (PAGINA / "amc-menu.js").read_text(encoding="utf-8")


def _navega(passos: str) -> list[str]:
    """O trecho de navegação da própria página, com um relógio de mentira: devolve as páginas que apareceram, em ordem."""
    codigo = HTML[HTML.index("const VISTAS=["):HTML.index('document.querySelectorAll(".subnav button").forEach(b=>b.onclick')]
    prova = """
const abertas=[], fila=new Map(); let n=0;
const setTimeout=(f)=>{fila.set(++n,f);return n}, clearTimeout=k=>fila.delete(k), relogio=()=>{while(fila.size)for(const [k,f] of [...fila]){fila.delete(k);f()}};
const el=()=>({classList:{add(){},remove(){},toggle(){},contains(){return false}},dataset:{}}), els={}, $=i=>els[i]=els[i]||el();
const window={}, document={body:el(),querySelectorAll:()=>[],dispatchEvent(){}}, requestAnimationFrame=f=>f();
const CustomEvent=function(t,o){this.detail=o.detail}, location={hash:"",pathname:"/",search:""}, history={pushState:(a,b,u)=>{location.hash=u[0]==="#"?u:""}};
CODIGO
const modulo=window.modulo, troca=window.trocaVista; window.trocaVista=v=>{abertas.push(v);troca(v)}; troca("inicio"); relogio();
PASSOS
console.log(JSON.stringify([...abertas,location.hash]));
""".replace("CODIGO", codigo.replace("trocaVista(v)", "window.trocaVista(v)")).replace("PASSOS", passos)
    r = subprocess.run(["node", "-e", prova], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_o_botao_abre_so_a_pagina_que_ele_indica():
    assert _navega('modulo("eldorado","bussola"); relogio();') == ["bussola", "#bussola"]                     # o menu
    assert _navega('modulo("eldorado"); mostra("cartorio"); relogio();') == ["cartorio", "#cartorio"]         # os botões da página
    assert _navega('modulo("eldorado","bussola"); modulo("eldorado","neural"); relogio();') == ["neural", "#neural"]   # vale o último
    assert _navega('modulo("farol","f-documentos",true);') == ["f-documentos", "#f-documentos"]               # quem chega pelo endereço
    assert _navega('modulo("eldorado"); relogio(); window.irInicio(); relogio();') == ["calendario", "inicio", ""]


def test_o_menu_e_o_endereco_pedem_a_pagina_direto():
    assert "window.modulo(m[0],m[1])" in MENU and "location.replace('farol.html#empresas/'" in MENU      # R128: as empresas moram no Farol
    assert not re.search(r"window\.modulo\((m\[0\]|'eldorado')\)", MENU)                      # sem a página, o módulo abre a primeira dele
    inicio = HTML[HTML.index("function iniciar(){\n"):HTML.index("window.amcPeloEndereco)window")]
    assert 'modulo(v.startsWith("f-")?"farol":"eldorado",v,true)' in inicio                   # direto na do endereço, sem o Início antes


def test_os_arquivos_grandes_so_vem_com_a_pagina_que_os_usa():
    """O ranking (27 MB), as empresas (23 MB) e o Cartório (4 MB) vinham na abertura de qualquer página."""
    ranking = (PAGINA / "farol-empresas.js").read_text(encoding="utf-8")                      # R128: o ranking só é baixado no Farol, quando a parte abre
    assert 'cx.classList.contains("oculto")) return;' in ranking[ranking.index("window.desenhaApoiadores=function"):][:500]
    assert "ranking_apoiadores" not in HTML and 'fetch("dados/ranking_apoiadores.json",{cache:"no-cache"})' in ranking
    assert "IntersectionObserver" in HTML[HTML.index("if(!EMP){box.innerHTML"):][:500]
    assert 'if(e.detail==="cartorio"){ler();' in HTML and 'if(vAtual==="bussola") carregaAchadosDia()' in HTML
    assert r"GRANDES=/^dados\/(empresas|" in HTML and 'cache:"no-cache"' in HTML               # e só baixam de novo se mudaram
    assert HTML.count('fetch("dados/fluxo_oportunidades.json?v=') == 1 and "window._CEDO" in HTML   # o calendário e o mapa leem uma vez
    assert (PAGINA / "arte/trilha-inicio.webp").stat().st_size < 130_000   # R142: no topo do Início, só a trilha
