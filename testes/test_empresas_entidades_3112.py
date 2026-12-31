"""R117 (titular, 31/12/2026): «transfira estes ícones para o Farol criando um ícone novo […] onde o novo icone vai chamar Empresas e Entidades».
O Ranking de empresas e as Entidades de Goiás saíram das Oportunidades abertas do Eldorado e são a quinta parte do Farol."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PAG = Path("eldorado/base/painel/pagina")
PAINEL, FAROL, GESTAO, EMPRESAS, CSS, PEDIDO, MENU = ((PAG / n).read_text(encoding="utf-8") for n in (
    "dashboard.html", "farol.html", "farol-gestao.js", "farol-empresas.js", "farol-empresas.css", "empresas-pedido.js", "amc-menu.js"))
LISTA = json.loads(re.sub(r"(\w+):\[", r'"\1":[', re.search(r"window\.FAROL_EMP=(\{.+?\});", FAROL).group(1)))


def test_o_farol_tem_o_botao_e_o_eldorado_nao_tem_mais_as_abas():
    assert '["empresas","Empresas e Entidades"]' in GESTAO and '"Empresas e Entidades":"empresas"' in MENU and '"Associação", "Empresas e Entidades", "Biblioteca"' in MENU
    assert re.findall(r'<button data-aba="([a-z_]+)"', PAINEL) == ["em_andamento", "encerrado", "legislativo"]
    for resto in ("emp-ranking-caixa", "rank-apoiadores", "oscs-caixa", "desenhaOscs", "desenhaApoiadores", "empresas-pedido.js", 'src="oscs', "oscs.css", "biblioteca-historico"):
        assert resto not in PAINEL, resto
    for icone in ("empresas:`<path", "entidades:`<circle"):
        assert icone in GESTAO, icone
    assert 'id="emp-caixa"' in PAINEL                                                            # as Oportunidades de Empresas, de Em andamento, não mudaram


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_o_endereco_antigo_leva_ao_lugar_novo_com_a_mesma_empresa():
    codigo = re.search(r'<script>(\(function\(\)\{var m=/\^#empresas.+?)</script>', PAINEL).group(1)
    assert PAINEL.index(codigo) < PAINEL.index("<style>")                                       # antes de baixar o resto do painel
    prova = "for(const h of ['#empresas','#empresas/16638936000182','#empresas/entidades','#editais','#empresasx','']){let r='';const location={hash:h,replace:x=>{r=x}};" + codigo + ";console.log(r)}"
    r = subprocess.run(["node", "-e", prova], capture_output=True, text=True, timeout=30, check=True).stdout.split("\n")[:6]
    assert r == ["farol.html#empresas/goias", "farol.html#empresas/16638936000182", "farol.html#empresas/entidades", "", "", ""]
    assert "location.replace('farol.html#empresas/'+(v.slice(9)||'goias'))" in MENU               # e com o painel já aberto
    assert "dashboard.html#empresas" not in GESTAO + PEDIDO + EMPRESAS


def test_nada_do_ranking_ficou_para_tras():
    for f in ("window.carregaEmpresas", "window.desenhaApoiadores=function", "window.fichaEmpresa", "window.empLista", "window.historicoRouanet", "window.abrirPergaminhoEmpresa",
              "window.EMPV", "window.abreModal=abreModal", "_DOSS", "${_siteHtml(e)}", "${_porteHtml(e.porte_fiscal)}", "AMCPedidos.pedirDoRanking(x)"):
        assert f in EMPRESAS, f
        assert f not in PAINEL, f
    # todo desenho que o código usa veio junto
    usadas = set(re.findall(r'class="(ep-[a-z-]+)', EMPRESAS + PEDIDO))
    sem = {c for c in usadas if f".{c}" not in CSS + PEDIDO}
    assert len(usadas) > 40 and sem <= SEM_DESENHO, sem - SEM_DESENHO
    for janela in ("#modal .mcab", ".fdoc-t{", ".doss{", ".cfg-t{", ".hist-barra{", ".rel-janela{"):
        assert janela in CSS, janela


# já não tinham desenho próprio no painel
SEM_DESENHO = {"ep-conf", "ep-crit-f", "ep-crit-t", "ep-dupla-box", "ep-prog-c", "ep-prog-d", "ep-prog-e", "ep-prog-l", "ep-prog-p", "ep-prog-s", "ep-progs-t"}


def test_as_telas_so_sao_baixadas_com_a_parte_aberta_e_levam_a_versao(tmp_path):
    todos = [n for g in LISTA.values() for n in g]
    assert LISTA["js"] == ["farol-empresas.js", "empresas-pedido.js", "oscs-arquivo.js", "oscs.js", "oscs-trilha.js", "oscs-parlamentares.js", "oscs-emendas.js", "oscs-processos.js"]
    assert all((PAG / n).exists() for n in todos) and not re.search(r'(?:src|href)="(?:farol-empresas|oscs|empresas-pedido|pergaminho)', FAROL)
    assert "abreEmp(a)" in GESTAO and "await carregaEmp()" in GESTAO and "if(rota.h===h)AMCEmpresas.mostra(" in GESTAO     # o último pedido vale
    letras = re.findall(r"url\((arte/[^)]+)\)", CSS)
    assert len(letras) == 5 and all((PAG / u).exists() for u in letras)                         # as letras do pergaminho estão guardadas aqui
    from eldorado.base.painel import dados
    assert set(todos) <= set(dados.VERSIONADOS)
    for n in {*dados.VERSIONADOS, "dashboard.html", "farol.html"}:
        (tmp_path / n).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(PAG / n, tmp_path / n)
    dados._versionar(tmp_path)
    pronto = (tmp_path / "farol.html").read_text(encoding="utf-8")
    for n in todos:
        assert re.search(re.escape(n) + r"\?v=\w+", pronto), n                                      # o navegador nunca fica com a tela antiga


def test_o_pedido_vira_processo_na_mesma_pagina():
    assert 'window.dispatchEvent(new CustomEvent("amc-pedido"))' in PEDIDO and 'window.addEventListener("amc-pedido",()=>{if(recebePedidos())redesenhaDepois();});' in GESTAO
    assert PEDIDO.count('href="#caso/') == 3 and "if(!F.edital(a))deOutra(a);" in GESTAO           # também quando a associação do pedido não é a que está em uso
    assert 'if(!ev.target.closest("#fg-dialogo"))return;' in GESTAO                                # o formulário do pedido não aciona o botão de outra janela
    assert "else{desenhar();if(rota.p===\"empresas\"" in GESTAO                                     # trocar a associação refaz a afinidade das empresas
    assert 'function abreModal(cab,corpo){if($("fg-emp").hidden)return;' in EMPRESAS and 'if($("fg-emp").hidden) return true;' in EMPRESAS
    assert 'history.replaceState(null,"","#empresas")' in GESTAO                                   # a ficha fechada não reabre ao voltar
    assert "else if(porCima())return;" in GESTAO and "fechaEmp();" in GESTAO                       # o Esc fecha só a ficha; mudar de tela fecha a ficha aberta


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_as_duas_bibliotecas_convivem_na_mesma_pagina():
    """A tela das Entidades e a da Biblioteca se ligam à mesma biblioteca: a segunda não pode desligar a primeira."""
    js = (PAG / "biblioteca-historico.js").read_text(encoding="utf-8")
    prova = "global.window=global;global.document={addEventListener(){}};" + js + """
const o=[];let vista=false;BibliotecaHistorico.liga({desenha:()=>o.push('farol'),abre:t=>o.push('janela '+t)});
BibliotecaHistorico.liga({vale:()=>vista,desenha:()=>o.push('entidades'),abre:t=>o.push('ficha '+t)});
__d();__a('x');vista=true;__a('y');console.log(o.join());"""
    fecho = "window.BibliotecaHistorico={liga:"
    assert js.count(fecho) == 1
    prova = prova.replace(fecho, "global.__d=function(){desenha();};global.__a=function(t){abre(t,'');};" + fecho)
    r = subprocess.run(["node", "-e", prova], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr[-600:]
    assert r.stdout.strip() == "farol,entidades,janela x,ficha y"


def test_os_dados_continuam_nos_mesmos_arquivos():
    """Só a tela mudou de lugar: quem gera e quem lê os dados (o Interceptador, o Comandante, a Sala) não foi tocado."""
    from eldorado.base.painel import dados, oscs, ranking  # noqa: F401
    fonte = Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")
    assert '"ranking_apoiadores.json"' in fonte and '"farol_empresas.json"' in fonte
    assert 'fetch("dados/ranking_apoiadores.json",{cache:"no-cache"})' in EMPRESAS and 'json("farol_empresas")' in PEDIDO and 'pegar("abas")' in GESTAO
    for chave in ("ranking_empresas", "oscs"):
        assert f"CONTA_E.{chave}" in GESTAO, chave


def test_as_cores_do_farol_nao_apagam_as_telas_que_vieram_do_painel():
    """31/12/2026: «.fg h4» pintava de azul-marinho os títulos no céu azul-marinho, e «.fg table» cortava a ficha no celular."""
    css = (PAG / "farol-empresas.css").read_text(encoding="utf-8")
    assert "#oscs-caixa .bh :is(h4,th){color:inherit}" in css
    assert "#modal :is(.ep-leis,.cfg-t){font-size:11.5px}" in css


def test_quem_deixa_o_ranking_aberto_recebe_a_lista_nova_ao_voltar():
    js = (PAG / "farol-empresas.js").read_text(encoding="utf-8")
    trecho = js[js.index('"visibilitychange"'):][:420]
    assert "36e5" in trecho and '$("modal").open' in trecho and 'AMCEmpresas.mostra("ranking")' in trecho
