"""R109 (titular, 31/12/2026: «calculo da receita federal sobre novos impostos / Veja os impactos na calculadora / A calculadora deve ser mais objetiva
e com um layout que caiba na tela sem precisar ficar subindo e descendo a página. Coloque um relatorio na parte inferior da pagina»)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

G = gestao.para_a_pagina()
T = G["tributos"]
PAG = Path("eldorado/base/painel/pagina")
JS = (PAG / "farol-gestao.js").read_text(encoding="utf-8")
CSS = (PAG / "farol-gestao.css").read_text(encoding="utf-8")
CAL = JS[JS.index("/* a calculadora (R104"): JS.index("const tLeis=()=>")]


def node(js, **d):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    cab = ('const M=require("./eldorado/base/painel/pagina/farol-motor.js"),D=JSON.parse(require("fs").readFileSync(0,"utf8")),{G}=D,'
           'base=(q,a)=>({quem:q,ano:a||"2027",lei:"todas",regime:"real",setor:"geral"}),sai=x=>process.stdout.write(JSON.stringify(x));')
    r = subprocess.run(["node", "-e", cab + js], input=json.dumps({"G": {"tributos": T, "incentivos": G["incentivos"]}, **d}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def test_o_imposto_novo_so_alcanca_o_patrocinio_com_marca():
    conta = 'const e=M.divide(G,M.digita(base("pj",D.a),"imposto","1.000.000,00"),D.id,"50.000,00"),r=M.reparte(G,e);sai([M.consumo(G,e,r),M.alertas(G,e,r).filter(x=>x[0]==="novo")])'
    c, al = node(conta, a="2027", id="rouanet26_patrocinio")
    assert c["pct"] == 10.5 and c["v"] == 50000 and c["imposto"] == 4751.13 and c["cem"] == 9.5 and c["desde"] == "2027-03-01"      # por fora: 50.000 menos 50.000/1,105
    assert len(al) == 1 and "4.751,13" in al[0][1]
    c, al = node(conta, a="2027", id="rouanet26_doacao")                                 # doação sem contrapartida não paga
    assert c["v"] == 0 and c["imposto"] == 0 and al == []
    assert node(conta, a="2026", id="rouanet26_patrocinio")[0] is None                    # em 2026 é só teste na nota


def test_o_imposto_novo_nao_muda_o_limite_das_leis():
    com, sem = node('const l=()=>["pj","pf"].map(q=>M.reparte(G,M.digita(base(q),"imposto","100.000,00")).limite),a=l();delete G.tributos.novos;sai([a,l()])')
    assert com == sem == [9200, 7000] and "Não mudam o limite" in T["novos"]["resumo"]


def test_a_renda_alta_devolve_o_ganho_pelo_imposto_minimo():
    conta = 'const e={...M.digita(base("pf"),"bruto",D.b),isentos:D.i},r=M.reparte(G,e);sai([M.minimo(G,e,r),r.abate,r.imposto])'
    m, ab, imp = node(conta, b="240.000,00", i=1760000)
    assert m["total"] == 2000000 and m["pct"] == 10 and m["valor"] == 200000 and m["perde"] == ab > 0
    assert m["complemento"] == round(200000 - imp + ab, 2)
    m, ab, imp = node(conta, b="240.000,00", i=0)
    assert m["pct"] == 0 and m["perde"] == 0
    assert node(conta, b="400.000,00", i=500000)[0]["pct"] == 5                           # R$ 900 mil: 900/60 menos 10
    m = node(conta, b="900.000,00", i=0)[0]
    assert m["pct"] == 5 and m["perde"] == 0                                              # a tabela já cobre o mínimo


def test_os_textos_dos_impostos_novos_tem_fonte():
    n = T["novos"]
    assert "github.com/ReceitaFederal" in json.dumps(n["fontes"]) and len(n["fontes"]) >= 5
    assert "não traz as leis de incentivo" in n["calculadora"] and n["pj"] and n["pf"]
    assert not re.search(r"—|–", json.dumps(n, ensure_ascii=False)) and T["conferido_em"] >= "2026-12-31"


def test_cada_forma_diz_o_que_entra_e_cada_area_tem_nome_curto():
    for q in ("pf", "pj"):
        assert all(a.get("curto") and f'{a["id"]}:`' in CAL for a in T[q]["areas"])         # cada área tem o seu desenho
        assert all(o.get("curto") and o.get("entra") for o in T[q]["opcoes"] if o.get("area"))


def test_a_mesa_cabe_na_tela_e_o_relatorio_fica_no_pe():
    f = CAL[CAL.index("function tCalculadora()"):]
    ordem = [f.rindex(x) for x in ("${topo}", 'id="cal-prontas"', "calTanque(r,a)", 'id="cal-det"', 'id="cal-res"', 'id="cal-rel"')]
    assert ordem == sorted(ordem) and "Relatório" in CAL
    assert re.search(r"\.ck\{--ck-h:clamp\([^;]*100vh", CSS) and ":has(#fg-cal)" in CSS      # os tanques acompanham a altura da tela
    assert "prefers-reduced-motion:reduce){.ck-l" in CSS and "<aside" not in CAL
    for x in ("Alertas", "Impostos novos", "Quais projetos entram", "De onde vem a conta", "Quem recebe e como faz"):
        assert x in CAL, x
    assert "salva(" not in CAL and "localStorage" not in CAL and "fetch(" not in CAL and not re.search(r"—|–", CAL)


def test_sair_do_campo_nao_refaz_a_tela():
    # visto no site em 31/12: refazer a tela ao sair do campo engolia o primeiro clique no botão ao lado
    assert "calFecha(t);return;}" in JS and "calPoe();return;}" not in JS[JS.index('document.addEventListener("change"'):]
    f = CAL[CAL.index("function calFecha(t)"): CAL.index("function calMuda(t)")]
    assert "calPoe" not in f and "desenhar" not in f
