"""R132 (titular, 01/01/2027: «a calculadora só funciona com imposto de renda e não tem Goyazes e outras fontes estaduais e municipais. Pesquise e implante
a opção de outras destinações tributárias»)."""
import json
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

G = gestao.para_a_pagina()
OUT = G["tributos"]["outros"]
PAGINA = Path("eldorado/base/painel/pagina")
TELA = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")


def roda(casos):
    """Cada caso: quem apoia e os passos. ("iss", v) escreve o imposto; ("iss", forma, v) destina; ("ir", campo, v) escreve no imposto de renda."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    js = """const M=require("./eldorado/base/painel/pagina/farol-motor.js"),{G,casos}=JSON.parse(require("fs").readFileSync(0,"utf8"));
      process.stdout.write(JSON.stringify(casos.map(([quem,...p])=>{let e={quem,ano:"2027",lei:"todas",regime:"real",setor:"geral"};
        for(const x of p)e=x[0]==="ir"?M.digita(e,x[1],x[2]):x.length===2?M.digitaOutro(e,x[0],x[1]):M.divideOutro(G,e,x[0],x[1],x[2]);
        const o=M.outros(G,e);return {o,ir:M.reparte(G,e),soma:M.somaTudo(G,e),por:Object.fromEntries(o.lista.map(t=>[t.id,t])),
          alertas:Object.fromEntries(o.lista.map(t=>[t.id,M.alertasOutro(G,e,t.id).map(a=>a[1]).join(" ")])),
          word:JSON.stringify(M.papeis("destinacao",{est:{perfil:{razao_social:"Associação Modelo"}},G},"2027-01-01",{e,nome:"Empresa Modelo"}))};})));"""
    r = subprocess.run(["node", "-e", js], input=json.dumps({"G": {"tributos": G["tributos"], "incentivos": G["incentivos"]}, "casos": casos}), capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def tres(t):
    return t["total"], t["volta"], t["custo"]


def test_o_iss_e_o_iptu_seguem_a_lei_de_goiania():
    a, b, c, d, e, f, g = roda([
        ["pj", ["iss", "30.000,00"], ["iss", "gyn_marca", "max"]], ["pj", ["iss", "30.000,00"], ["iss", "gyn_fundo", "max"]], ["pj", ["iss", "30.000,00"]],
        ["pj", ["iss", "100.000,00"], ["iss", "gyn_marca", "max"]], ["pj", ["iss", "100.000,00"], ["iss", "gyn_fundo", "max"]],
        ["pf", ["iptu", "3.000,00"]], ["pj", ["iss", "30.000,00"], ["iss", "gyn_marca", "25.000,00"]]])
    assert tres(a["por"]["iss"]) == (18750, 15000, 3750)                   # com a marca voltam 80%, até metade do imposto
    assert tres(b["por"]["iss"]) == (15000, 15000, 1500) and b["por"]["iss"]["fundo"] == 1500
    assert tres(c["por"]["iss"]) == (15000, 15000, 0)                      # a doação sem a marca é a que custa zero, e já vem posta
    assert tres(d["por"]["iss"]) == (20000, 16000, 4000) and tres(e["por"]["iss"]) == (20000, 20000, 2000)
    assert tres(f["por"]["iptu"]) == (1500, 1500, 0) and "icms" not in f["por"]
    assert g["por"]["iss"]["volta"] == 15000 and g["por"]["iss"]["passaTeto"] == 5000 and "R$ 5.000,00" in g["alertas"]["iss"]


def test_o_goyazes_volta_tudo_sem_limite_por_empresa():
    a, b, c, pf = roda([["pj", ["icms", "40.000,00"], ["icms", "goyazes", "100.000,00"]], ["pj", ["icms", "40.000,00"], ["icms", "goyazes", "600.000,00"]],
                        ["pj", ["icms", "40.000,00"]], ["pf", ["icms", "40.000,00"]]])
    assert tres(a["por"]["icms"]) == (100000, 100000, 0) and "cerca de 3 meses" in a["alertas"]["icms"]
    assert b["por"]["icms"]["volta"] == 480000 and "R$ 120.000,00" in b["alertas"]["icms"] and "R$ 500.000,00" in b["alertas"]["icms"]
    assert c["por"]["icms"]["total"] == 0                                  # sem percentual na lei, a conta não sugere valor
    assert not pf["soma"]["linhas"]


def test_o_iss_e_o_iptu_dividem_o_maximo_por_investidor():
    a, b = roda([["pj", ["iss", "100000"], ["iptu", "30000"]], ["pj", ["iss", "100000"], ["iptu", "30000"], ["iptu", "gyn_doacao", "max"]]])
    assert (a["por"]["iss"]["total"], a["por"]["iptu"]["total"]) == (20000, 0)
    assert (b["por"]["iss"]["total"], b["por"]["iptu"]["total"]) == (5000, 15000)


def test_em_qualquer_ordem_a_conta_fecha_e_nao_passa_do_limite():
    sorte, casos = random.Random(132), []
    formas = {t["id"]: [f["id"] for f in OUT["programas"][t["programa"]]["formas"]] for t in OUT["lista"]}
    for _ in range(500):
        p = [[i, f"{sorte.choice([800, 9000, 30000.5, 120000, 777777.77]):.2f}".replace(".", ",")] for i in formas]
        for _ in range(sorte.randint(0, 6)):
            i = sorte.choice(list(formas))
            p.append([i, sorte.choice(formas[i]), sorte.choice(["max", "0", "150,55", "4999,99", "18000", "26000", "300000"])])
        casos.append(["pj", *p])
    for caso, r in zip(casos, roda(casos), strict=True):
        aceito = 0
        for t in r["o"]["lista"]:
            us = [f for f in t["formas"] if f["v"]]
            assert t["volta"] <= t["limite"] + .005 and abs(sum(f["volta"] for f in us) - t["volta"]) < .01, caso
            assert abs(t["total"] + t["fundo"] - t["volta"] - t["custo"]) < .01 and abs(sum(f["custo"] for f in us) - t["custo"]) < .02, caso
            assert all(f["volta"] <= f["v"] * f["devolve"] / 100 + .011 and f["volta"] >= -.001 for f in us), caso
            aceito += t["volta"] if t["programa"] == "goiania" else 0
        assert aceito <= 20000.01, caso
        assert abs(r["soma"]["custo"] - r["soma"]["recebe"] - r["soma"]["fundo"] + r["soma"]["volta"]) < .02, caso


def test_os_outros_impostos_nao_mexem_no_de_renda_e_a_soma_fecha():
    ir = [["ir", "bruto", "2.000.000,00"], ["ir", "liquido", "500.000,00"]]
    so, com, sem = roda([["pj", *ir], ["pj", *ir, ["icms", "40.000,00"], ["icms", "goyazes", "100.000,00"], ["iss", "30.000,00"], ["iss", "gyn_marca", "max"]],
                         ["pj", ["iss", "30.000,00"]]])
    assert so["ir"] == com["ir"] and so["ir"]["economia"] > 0
    assert [x["id"] for x in com["soma"]["linhas"]] == ["ir", "icms", "iss"]
    assert com["soma"]["volta"] == round(so["ir"]["economia"] + 115000, 2) and com["soma"]["custo"] == round(so["ir"]["bolso"] + 3750, 2)
    assert [x["id"] for x in sem["soma"]["linhas"]] == ["iss"]             # vale sem o imposto de renda: o lucro presumido também usa


def test_os_numeros_sao_os_do_texto_da_lei_na_biblioteca():
    def texto(i):
        return re.sub(r"\s+", " ", " ".join(str(b[1]) for b in json.loads(Path(f"verificacao/farol_leis/{i}.json").read_text(encoding="utf-8"))["blocos"]))
    lei, dec, goy, ins = texto("gyn-7957-2000"), texto("gyn-2871-2015"), texto("decreto-go-10227-2023"), texto("goyazes-in1")
    P = OUT["programas"]
    assert P["goiania"]["teto"] == 20000 and "investimento dos recursos desta Lei é de R$ 20.000,00" in lei
    assert P["goiania"]["projeto"]["maximo"] == 60000 and "R$ 60.000,00 (sessenta mil reais) por projeto" in lei
    assert P["goiania"]["porcao"] == 50 and "são de 50% (cinquenta por cento)" in lei and "03 (três) anos" in lei
    f = {x["id"]: (x["devolve"], x["fundo"]) for x in P["goiania"]["formas"]}
    assert f == {"gyn_doacao": (100, 0), "gyn_fundo": (100, 10), "gyn_marca": (80, 0)} and "dedução de 80%" in dec and "equivalentes a 10%" in dec
    assert P["goyazes"]["formas"][0]["devolve"] == 100 and P["goyazes"]["teto"] is None and "no percentual de 100% (cem por cento) do valor aplicado no projeto" in goy
    assert P["goyazes"]["projeto"]["maximo"] == 500000 and "c) R$ 500.000,00" in ins
    c = next(x for x in G["incentivos"] if x["id"] == "cultura_goiania")
    assert "R$ 20.000,00 por investidor" in c["limite"] and "edital de cada ano fixa" not in c["limite"]
    cat = {re.sub(r"^https?://", "", x["url"]) for x in json.loads(Path("config/farol_gestao/leis.json").read_text(encoding="utf-8"))["itens"]}
    assert all(any(re.sub(r"^https?://", "", y["url"]) in cat for y in p["fontes"]) for p in P.values())


def test_a_tela_tem_uma_aba_por_imposto_e_a_mesma_mesa():
    aba = TELA[TELA.index("const calAbas="):TELA.index("const calQuemBt=")]
    assert "G.tributos.outros.lista" in aba and "Imposto de renda" in aba and "Tudo somado" in aba
    mesa = TELA[TELA.index("function tOutro()"):TELA.index("function calPoeO(")]
    ordem = [mesa.rindex(x) for x in ('id="cal-outro"', 'id="cal-otq"', "calFormaO(t,f,i)", 'id="cal-res"', 'id="cal-rel"')]
    assert ordem == sorted(ordem)
    forma = TELA[TELA.index("const calTresO="):TELA.index("const calNumO=")]
    assert all(x in forma for x in ("Projeto recebe", "Imposto descontado", "Custo", 'type="range"', "cal-omax"))
    assert "trib:tela.cal.trib" in TELA and "setor:tela.cal.setor,trib,outros}" in TELA      # trocar de aba ou limpar uma não apaga as outras
    assert len(OUT["fora"]) >= 6 and all(a and b for a, b in OUT["fora"]) and OUT["nao_confirmado"]
    for p in OUT["programas"].values():
        assert p["quem_recebe"] and p["como"] and p["cuidados"] and all(f["url"].startswith("https://") for f in p["fontes"])


def test_o_word_leva_os_outros_impostos():
    so_iss, tudo, nada = roda([["pj", ["iss", "30000"], ["iss", "gyn_marca", "max"]],
                               ["pj", ["ir", "imposto", "100000"], ["icms", "40000"], ["icms", "goyazes", "50000"]], ["pj", ["ir", "imposto", "100000"]]])
    assert "R$ 18.750,00" in so_iss["word"] and "1. O que muda para quem apoia" in so_iss["word"] and "3. Como fazer" not in so_iss["word"]
    assert "Programa Goyazes" in tudo["word"] and "Tudo somado" in tudo["word"] and "1. O que muda para quem doa" in tudo["word"]
    assert "Os outros impostos" not in nada["word"] and "3. Como fazer" in nada["word"]
