"""R108 (titular, 30/12/2026, 18h10: «Quero entender na prática por que os 4% aumentam ou reduzem dependendo do caso […] separando cultura,
esporte, pronon, pronas e demais doações dedutiveis […] sugerir formas melhores de destinação que custem menos»)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

G = gestao.para_a_pagina()
T = G["tributos"]
JS = Path("eldorado/base/painel/pagina/farol-gestao.js").read_text(encoding="utf-8")


def node(js, quem="pj", imposto="1.000.000,00", ano="2027"):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    cab = 'const M=require("./eldorado/base/painel/pagina/farol-motor.js"),D=JSON.parse(require("fs").readFileSync(0,"utf8")),{G}=D;let e=D.i?M.digita(D.e,"imposto",D.i):D.e;const sai=x=>process.stdout.write(JSON.stringify(x));'
    dado = {"G": {"tributos": T, "incentivos": G["incentivos"]}, "e": {"quem": quem, "ano": ano, "lei": "todas", "regime": "real", "setor": "geral"}, "i": imposto}
    r = subprocess.run(["node", "-e", cab + js], input=json.dumps(dado), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def test_o_mesmo_valor_lado_a_lado():
    # manual do SESI, maio de 2026: artigo 18 custa zero, doação do artigo 26 custa 26% e patrocínio, 36%
    for imposto in ("1.000.000,00", None):
        r = node('sai(M.lado(G,e,"10.000,00"))', imposto=imposto)
        x = {y["id"]: (y["abate"], y["despesa"], y["custo"]) for y in r["linhas"]}
        assert x["rouanet18"] == (10000, 0, 0) and x["esporte"] == (10000, 0, 0) and x["direta"] == (0, 3400, 6600)
        assert x["rouanet26_doacao"] == (4000, 3400, 2600) and x["rouanet26_patrocinio"] == (3000, 3400, 3600)
        assert {y["v"] for y in r["linhas"]} == {10000}
    r = node('sai(M.lado(G,e,"1.000,00"))', imposto="30.000,00")                      # lucro de R$ 200 mil: sem o adicional
    x = {y["id"]: y for y in r["linhas"]}
    assert x["rouanet26_doacao"]["despesa"] == 240 and r["adicional"] is False
    x = {y["id"]: y["custo"] for y in node('sai(M.lado(G,e,"100,00"))', quem="pf", imposto="10.000,00")["linhas"]}
    assert (x["rouanet18"], x["rouanet26_doacao"], x["rouanet26_patrocinio"], x["esporte"]) == (0, 20, 40, 0)


def test_o_maximo_do_artigo_26_bate_com_o_limite_depois_da_despesa():
    r = node('e=M.divide(G,e,"rouanet26_doacao","max");sai(M.reparte(G,e))')
    p = {x["id"]: x for x in r["partes"]}["rouanet26_doacao"]
    imposto = 1000000 - p["v"] * .15
    assert abs(p["v"] * .4 - imposto * .04) < .02 and p["v"] == p["maximo"] and r["excede"] == 0
    assert abs(r["economia"] - r["abate"] - p["v"] * .34) < .02 and abs(r["bolso"] - p["v"] * .26) < .02
    # valor escrito: as outras leis se ajustam ao imposto menor
    r = node('e=M.divide(G,M.divide(G,e,"esporte","20.000,00"),"rouanet26_doacao","50.000,00");sai(M.reparte(G,e))')
    assert r["excede"] == 0 and {x["id"]: x["v"] for x in r["partes"]}["esporte"] < 20000


def test_as_divisoes_prontas_vao_da_mais_barata_a_que_mais_repassa():
    for quem in ("pj", "pf"):
        pronta = {x["id"]: x for x in node("sai(M.sugestoes(G,e))", quem=quem, imposto="100.000,00")}
        assert pronta["zero"]["custa"] == 0 and pronta["zero"]["melhor"] == 1 and pronta["doacao"]["chega"] > pronta["zero"]["chega"] and pronta["doacao"]["custa"] > 0
        assert set(pronta) == {x["id"] for x in T[quem]["sugestoes"]}
    pronta = node("sai(M.sugestoes(G,e).map(s=>M.reparte(G,s.e).excede))")
    assert pronta == [0, 0, 0, 0] and node("sai(M.sugestoes(G,e))", imposto=None) == []
    pj = {x["id"]: x for x in node("sai(M.sugestoes(G,e))")}
    assert pj["maximo"]["chega"] == max(x["chega"] for x in pj.values()) and pj["maximo"]["custa"] == max(x["custa"] for x in pj.values())


def test_os_alertas_seguem_a_divisao():
    a = json.dumps(node('e=M.divide(G,e,"rouanet26_patrocinio","100.000,00");sai(M.alertas(G,e,M.reparte(G,e)))'), ensure_ascii=False)
    for x in ("são custo da empresa", "Se a CSLL não aceitar", "artigo 18, a mesma quantia custa zero", "não fizer questão da marca"):
        assert x in a, x
    a = json.dumps(node('e={...e,div:{esporte:{p:1},direta:{m:1}}};sai(M.alertas(G,e,M.reparte(G,e)))'), ensure_ascii=False)
    assert "Ainda cabem" in a and "Preencha antes as leis que devolvem 100%" in a


def test_cada_area_diz_quais_projetos_entram_com_fonte():
    assert [a["id"] for a in T["pj"]["areas"]] == ["cultura", "esporte", "pronon", "pronas", "fundos", "dedutiveis"]
    for q in ("pf", "pj"):
        ids = {a["id"] for a in T[q]["areas"]}
        for o in T[q]["opcoes"]:
            assert o["id"] in ("todas", "sem_esporte") or (o["area"] in ids and o["tipo"]), o["id"]
        assert len(T[q]["cuidados"]) >= 5 and len(T[q]["como"]) >= 5
        assert all(i in {o["id"] for o in T[q]["opcoes"]} | {"direta"} for s in T[q]["sugestoes"] for i in s["leis"])
        for a in ids:
            e = T["enquadra"][a]
            assert e["regra"] and e["grupos"] and e["exemplos"] and all(f["url"].startswith("https://") for f in e["fontes"]), a
    c = T["enquadra"]["cultura"]
    assert {b for _, b in c["exemplos"]} == {"artigo 18", "artigo 26"} and "produto principal" in c["regra"]
    assert "Anexo IV" in json.dumps(c["fontes"], ensure_ascii=False) and not re.search(r"—|–", json.dumps(T, ensure_ascii=False))


def test_a_tela_explica_o_limite_e_mostra_as_areas():
    cal = JS[JS.index("/* a calculadora (R104"): JS.index("const tLeis=()=>")]
    for x in ("rendem mais ou menos",
              "imposto que deixa de ser pago", "Quais projetos entram", "Divisões prontas", "Para não perder o abatimento", "Custo final", "Imposto descontado", "Projetos recebem"):
        assert x in cal, x
    assert '"cal-sug":' in JS and "Sai do bolso" not in cal
