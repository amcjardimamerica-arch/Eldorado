"""R107 (titular, 29/12/2026, 19h08: «indique os valores máximos que podem ser destinados para cada lei. Faça opções de destinação para
cada lei e valor total máximo […] De lucro de empresas deixe na média do mercado […] permitindo alteração»)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

G = gestao.para_a_pagina()
PAGINA = Path("eldorado/base/painel/pagina")
JS = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
PEDIDO = (PAGINA / "empresas-pedido.js").read_text(encoding="utf-8")


def node(js, **dado):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    dado["G"] = {"tributos": G["tributos"], "incentivos": G["incentivos"]}
    cab = 'const M=require("./eldorado/base/painel/pagina/farol-motor.js"),D=JSON.parse(require("fs").readFileSync(0,"utf8")),{G}=D;const sai=x=>process.stdout.write(JSON.stringify(x));'
    r = subprocess.run(["node", "-e", cab + js], input=json.dumps(dado), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def divide(*passos, quem="pj", ano="2027", setor="geral", regime="real", imposto="1.000.000,00"):
    """Escreve o imposto e mexe nas leis na ordem, como a pessoa faria."""
    r = node('let e=M.digita(D.e,"imposto",D.imposto);for(const [k,v] of D.p)e=["destino","pct","imposto","bruto"].includes(k)?M.digita(e,k,v):M.divide(G,e,k,v);sai(M.reparte(G,e));',
             e={"quem": quem, "ano": ano, "lei": "todas", "regime": regime, "setor": setor}, p=passos, imposto=imposto)
    r["d"] = {x["id"]: x["v"] for x in r.get("partes", []) if x["v"]}
    return r


def test_cada_lei_mostra_o_seu_maximo_e_o_total_nao_conta_duas_vezes():
    r = divide()
    assert {x["id"]: x["maximo"] for x in r["partes"]} == {"rouanet18": 40000, "rouanet26_doacao": 98522.17, "rouanet26_patrocinio": 130718.95, "audiovisual": 40000,
                                                         "esporte_inclusao": 40000, "esporte": 20000, "crianca": 8000, "idoso": 8000, "pronon": 8000, "pronas": 8000}
    assert (r["limite"], r["limitePct"], r["destino"], r["abate"], r["bolso"]) == (92000, 9.2, 92000, 92000, 0)
    assert divide(ano="2026")["limite"] == 90000
    p = divide(quem="pf", imposto="10.000,00")
    assert {x["id"]: x["maximo"] for x in p["partes"] if x["devolve"] == 100} == {"esporte": 700, "crianca": 600, "idoso": 600, "crianca_declaracao": 300, "idoso_declaracao": 300, "rouanet18": 600, "audiovisual": 600}
    assert (p["limite"], p["d"]) == (700, {"crianca": 600, "esporte": 100})


def test_quem_divide_o_limite_cede_e_quem_soma_fica_como_esta():
    r = divide(("audiovisual", "10.000,00"))
    assert r["d"] == {"rouanet18": 30000, "audiovisual": 10000, "esporte": 20000, "crianca": 8000, "idoso": 8000, "pronon": 8000, "pronas": 8000} and r["excede"] == 0
    r = divide(("rouanet26_patrocinio", "max"))
    assert "rouanet18" not in r["d"] and (r["abate"], r["excede"]) == (90196.09, 0)    # a despesa baixa o imposto e, com ele, os limites
    r = divide(("esporte", "30.000,00"))                                          # passou do limite próprio: avisa e não conta
    assert (r["abate"], r["excede"]) == (92000, 10000) and "passam do limite" in r["avisos"][0]
    assert any("esporte comum e o de inclusão" in a for a in divide(("esporte_inclusao", "5.000,00"))["avisos"])


def test_a_pessoa_fisica_fica_em_seis_por_cento_e_so_o_esporte_leva_a_sete():
    k = {"quem": "pf", "imposto": "10.000,00"}
    assert divide(("esporte", "max"), **k)["d"] == {"esporte": 700}
    r = divide(("crianca", ""), ("crianca_declaracao", "max"), ("idoso_declaracao", "max"), **k)
    assert r["d"] == {"crianca_declaracao": 300, "idoso_declaracao": 300, "esporte": 100} and r["abate"] == 700
    r = divide(("esporte", ""), ("crianca", "900,00"), **k)
    assert (r["abate"], r["excede"]) == (600, 300)                                  # sem esporte, o que passa de 6% não volta
    assert divide(("crianca", ""), ("esporte", ""), ("crianca_declaracao", "500,00"), **k)["abate"] == 300


def test_o_total_escrito_se_divide_e_a_divisao_acompanha_a_renda():
    r = divide(("destino", "46.000,00"))
    assert (r["d"]["rouanet18"], r["d"]["esporte"], r["d"]["crianca"], r["destino"]) == (20000, 10000, 4000, 46000)
    r = divide(("esporte", "max"), ("imposto", "2.000.000,00"))
    assert r["d"]["esporte"] == 40000 and r["destino"] == 184000
    r = divide(("esporte", "5.000,00"), ("imposto", "2.000.000,00"))                # valor escrito não muda sozinho
    assert r["d"]["esporte"] == 5000
    r = divide(("pct", "15"))
    assert (r["destino"], r["excede"]) == (150000, 58000)


def test_a_doacao_direta_soma_por_fora_e_so_parte_volta():
    r = divide(("direta", "max"))
    lucro = 1000000 / .15
    assert abs(r["direta"]["v"] - lucro * .016) < .02 and abs(r["direta"]["volta"] - lucro * .016 * .34) < .05
    # a despesa baixa o imposto de 15%, e os limites baixam junto
    assert r["limite"] == round((1000000 - r["direta"]["v"] * .15) * .092, 2) and r["excede"] == 0
    assert abs(r["bolso"] - (r["direta"]["v"] - r["direta"]["volta"])) < .05


def test_a_margem_vem_do_setor_e_o_numero_da_empresa_vale_mais():
    S = G["tributos"]["pj"]["setores"]
    assert len(S["lista"]) >= 12 and S["lista"][0]["id"] == "geral" and S["conferido_em"] >= "2026-12-29" and S["fontes"] and "ponto de partida" in S["aviso"]
    for x in S["lista"]:
        assert abs(x["margem"] - x["liquida"] / .66) <= .13 and x["empresas"] >= 5, x
    js = 'let e=M.digita(D.e,"bruto","100.000.000,00");const a=M.reparte(G,e);e=M.digita(e,"fixo","10");const b=M.reparte(G,e);sai([a.fixo,a.imposto,a.exemplo,b.fixo,b.imposto,b.exemplo])'
    assert node(js, e={"quem": "pj", "ano": "2027", "regime": "real", "setor": "comercio"}) == [4.1, 615000, True, 10, 1500000, False]
    casos = {"4711-3/02": "comercio", "10.71-6-00": "agro", "1011201": "alimentos", "3514000": "energia", "9430800": "geral", "": "geral"}
    assert node("sai(D.c.map(k=>M.setorDoCnae(G.tributos.pj,k)))", c=list(casos)) == list(casos.values())


def test_a_meta_do_projeto_vira_numero_de_doadores():
    js = 'let e=M.digita(D.e,"imposto",D.i);sai(D.l.map(l=>M.metaDoProjeto(G,e,l,"50.000,00")))'
    a, b = node(js, e={"quem": "pj", "ano": "2027", "regime": "real", "setor": "geral"}, i="1.000.000,00", l=["esporte", "direta"])
    assert (a["cada"], a["n"], a["imposto"]) == (20000, 3, 2500000) and abs(a["bruto"] - 2500000 / .15 / .094) < 1
    assert b["n"] == 1 and abs(b["lucro"] - 50000 / .016) < .01
    c, = node(js, e={"quem": "pf", "ano": "2027"}, i="10.000,00", l=["crianca_declaracao"])
    assert (c["cada"], c["n"]) == (300, 167)


def test_a_simulacao_em_word_leva_o_maximo_e_a_proposta():
    js = '''let e=M.digita(D.e,"imposto","1.000.000,00");e=M.divide(G,e,"direta","10.000,00");
      const d=M.papeis("destinacao",{est:{perfil:{razao_social:"Associação Modelo"}},G},"2026-12-29",{e,nome:"Empresa Modelo",projeto:"Escolinha",meta:M.metaDoProjeto(G,e,"esporte","50.000,00")});sai(d)'''
    d = node(js, e={"quem": "pj", "ano": "2027", "regime": "real", "setor": "geral"})
    t = json.dumps(d["blocos"], ensure_ascii=False)
    for x in ("À Empresa Modelo", "Associação Modelo", "Escolinha", "Esporte comum", "Passo a passo", "Doação direta à associação", "31/12/2027", "contador"):
        assert x in t, x
    assert "undefined" not in t and "NaN" not in t and "{ano}" not in t and d["nome"].startswith("RASCUNHO")


def test_a_tela_segue_os_passos_e_nada_e_guardado():
    cal = JS[JS.index("/* a calculadora (R104"): JS.index("const tLeis=()=>")]
    for x in ("Quem vai doar", "Quanto paga de imposto", "O mesmo valor em cada forma de destinar", "Quanto vai para cada área", "Alertas contábeis e como fazer", "Quanto falta para o projeto", "Total máximo pelas leis",
              "Setor da empresa", "Usar o máximo", "Baixar a simulação em Word", "Escolher a empresa no Eldorado"):
        assert x in cal, x
    assert "salva(" not in cal and "poe(" not in cal and "localStorage" not in cal and "fetch(" not in cal and not re.search(r"—|–", cal)
    for x in ("cal-max", "cal-tudo", "cal-zera", "cal-word", "cal-copia", "cal-emp", "cal-sug"):
        assert f'"{x}":' in JS and f'bt("{x}"' in JS, x
    areas = " ".join(a["explica"] for a in G["tributos"]["pj"]["areas"])
    assert "dividem um limite só" in areas and "soma com as outras" in areas
    for q in ("pf", "pj"):
        for o in G["tributos"][q]["opcoes"]:
            assert o["id"] in ("todas", "sem_esporte") or all(o.get(k) for k in ("recebe", "precisa", "faz")), o["id"]


def test_o_pedido_leva_a_estimativa_do_eldorado():
    ini, fim = PEDIDO.index("const meio="), PEDIDO.index("function doRanking(")
    p = {"apurou": True, "base_do_calculo": "receita estimada", "faturamento": {"min": 100, "max": 300}, "lucro_estimado": {"min": 10, "max": 30}, "irpj": {"devido_min": 2, "devido_max": 4}}
    assert node(PEDIDO[ini:fim] + ";sai([estimativa(D.p),estimativa({apurou:false}),estimativa(null)])", p=p) == [{"bruto": 200, "liquido": 20, "imposto": 3, "de": "receita estimada"}, None, None]
    assert "base:estimativa(e.potencial)" in PEDIDO and "function calEmpresa(" in JS
