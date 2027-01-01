"""R131 (titular, 01/01/2027: «Quero que pesquise e confirme todos os dados e informações para a calculadora funcionar sem erro. Verifique todos demais
cálculos e corrija caso tenha erros. As informações devem compor a biblioteca»)."""
import json
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import acervo, gestao

G = gestao.para_a_pagina()
INC = {x["id"]: x for x in G["incentivos"]}
PAGINA = Path("eldorado/base/painel/pagina")
CAL = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")


def roda(casos):
    """Cada caso: quem doa e o que se escreve, na ordem. Devolve a conta inteira, os alertas e o que ficou guardado."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    js = """const M=require("./eldorado/base/painel/pagina/farol-motor.js"),{G,casos}=JSON.parse(require("fs").readFileSync(0,"utf8"));
      process.stdout.write(JSON.stringify(casos.map(([quem,...p])=>{let e={quem,ano:"2027",lei:"todas",regime:"real",setor:"geral"};
        for(const [c,v] of p)e=["bruto","liquido","imposto","fixo","destino","pct"].includes(c)?M.digita(e,c,v):M.divide(G,e,c,v);
        const r=M.reparte(G,e);return {...r,alertas:M.alertas(G,e,r),le:p.map(x=>M.lerValor(x[1]))};})));"""
    r = subprocess.run(["node", "-e", js], input=json.dumps({"G": {"tributos": G["tributos"], "incentivos": G["incentivos"]}, "casos": casos}), capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def volta(r):
    return {x["id"]: x["volta"] for x in r["partes"] if x["v"]}


def test_nenhuma_lei_aparece_sem_dado():
    for x in INC.values():
        for ano in ("2026", "2027"):
            assert x[f"percentual_efetivo_{ano}"] is not None or x.get("sem_percentual"), (x["id"], ano)
    assert {i: INC[i]["sem_percentual"] for i in ("pronon_pf", "pronas_pcd_pf", "esporte_goias")} == dict.fromkeys(("pronon_pf", "pronas_pcd_pf", "esporte_goias"), "não abate")
    assert "100%" in INC["goyazes"]["sem_percentual"] and "ICMS" in INC["goyazes"]["sem_percentual"]
    # a tela da calculadora, a lista de incentivos e o tipo de recurso leem o mesmo campo
    assert CAL.count("pcLei(x,2027)") >= 3 and "x.sem_percentual" in CAL
    assert "x.sem_percentual" in (PAGINA / "farol-acervo.js").read_text(encoding="utf-8")


def test_o_esporte_comum_e_o_de_inclusao_nao_somam():
    so, antes, depois, tres = roda([["pj", ["imposto", "100.000,00"], ["esporte", "max"]],
                                    ["pj", ["imposto", "100.000,00"], ["rouanet18", "0"], ["esporte", "max"], ["esporte_inclusao", "max"]],
                                    ["pj", ["imposto", "100.000,00"], ["rouanet18", "0"], ["esporte_inclusao", "max"], ["esporte", "max"]],
                                    ["pj", ["imposto", "100.000,00"], ["rouanet18", "2.000,00"], ["esporte", "2.000,00"], ["esporte_inclusao", "2.000,00"]]])
    assert so["limite"] == 9200 and volta(so)["esporte"] == 2000
    for r in (antes, depois):
        v = volta(r)
        assert v.get("esporte", 0) + v.get("esporte_inclusao", 0) == 4000 and r["excede"] == 0
    assert volta(depois) | {"esporte": 2000, "esporte_inclusao": 2000} == volta(depois)
    assert volta(tres)["rouanet18"] == volta(tres)["esporte"] == volta(tres)["esporte_inclusao"] == 2000
    assert "não somam" in INC["esporte_pj"]["limite"] and "juntos vão até 4%" in G["tributos"]["pj"]["teto"]


def test_a_soma_do_que_volta_nunca_passa_do_limite():
    sorte, leis = random.Random(131), ["rouanet18", "rouanet26_doacao", "rouanet26_patrocinio", "audiovisual", "esporte", "esporte_inclusao", "crianca", "idoso"]
    casos = []
    for _ in range(300):
        quem = sorte.choice(["pj", "pf"])
        minhas = [x for x in leis if quem == "pj" or x != "esporte_inclusao"]
        v = sorte.choice([20000, 300000, 4000000])
        casos.append([quem, ["imposto", v], *[[sorte.choice(minhas), sorte.choice(["max", round(v * sorte.uniform(0, .05), 2)])] for _ in range(4)], ["imposto", round(v * sorte.uniform(.3, 1.5), 2)]])
    for c, r in zip(casos, roda(casos), strict=True):
        v, direta = {x["id"]: x["volta"] for x in r["partes"]}, (r["direta"] or {}).get("volta", 0)
        assert abs(sum(v.values()) + direta - r["economia"]) < .05 and abs(r["economia"] + r["bolso"] - r["total"]) < .02 and r["bolso"] > -.02, c
        if c[0] == "pj":
            assert v["esporte"] + v["esporte_inclusao"] <= r["imposto"] * .04 + .03, c
        else:
            assert r["abate"] <= r["imposto"] * .07 + .03 and r["abate"] - v["esporte"] <= r["imposto"] * .06 + .03, c


def test_dois_valores_da_renda_valem_em_qualquer_ordem_e_apagar_esquece():
    a = [["bruto", "2.000.000,00"], ["liquido", "500.000,00"]]
    b = [["bruto", "2.000.000,00"], ["imposto", "75.000,00"]]
    for r in roda([["pj", *a], ["pj", *a[::-1]], ["pj", *b], ["pj", *b[::-1]]]):
        assert (r["bruto"], r["liquido"], r["imposto"], r["fixo"]) == (2000000, 500000, 75000, 25)
    limpo, so = roda([["pj", *a[::-1], ["liquido", ""]], ["pj", ["bruto", "2.000.000,00"]]])
    assert limpo["liquido"] == so["liquido"] == 188000                                      # sem o lucro escrito, volta a média do setor


def test_o_valor_escrito_de_outro_jeito_e_lido_certo():
    certos = {"1.000.000,00": 1e6, "1,000,000.00": 1e6, "1.000.000.00": 1e6, "1.000": 1000, "R$ 1.000,50": 1000.5, "1,5 milhão": 1.5e6, "12 mil": 12000, "1000000.5": 1000000.5}
    r = roda([["pj", *[["bruto", t] for t in certos], ["bruto", "abc"]], ["pj", ["bruto", "1.000.000,00"], ["fixo", "12.345"]], ["pj", ["imposto", "1.000,00"], ["esporte", "-50,00"]]])
    assert r[0]["le"] == [*certos.values(), None] and r[1]["fixo"] == 12.345
    assert all(x["v"] >= 0 and x["volta"] >= 0 for x in r[2]["partes"])


def test_a_dica_do_que_ainda_cabe_na_pessoa_fisica_conta_o_total():
    r = roda([["pf", ["imposto", "10.000,00"], ["esporte", "500,00"], ["crianca", "100,00"]]])[0]
    assert [x[1] for x in r["alertas"] if x[0] == "dica"] == ["Ainda cabem R$ 100,00 no total, com 100% de volta, em qualquer das leis."]


def test_a_lei_citada_sem_texto_fica_a_vista_e_entra_quando_e_lida(tmp_path):
    lidas, espera = {x["id"] for x in acervo.catalogo(Path("."))}, json.loads(acervo.CATALOGO.read_text(encoding="utf-8"))["a_ler"]
    assert all(x["norma"] and x["para_que"] and (x["url"] or x["onde"]) for x in espera)
    assert len(G["acervo"]["a_ler"]) == sum(x["id"] not in lidas for x in espera) and "a_ler" in (PAGINA / "farol-acervo.js").read_text(encoding="utf-8")
    (tmp_path / acervo.CATALOGO).parent.mkdir(parents=True)
    nova = {"id": "n", "norma": "Lei 9/2020", "nome": "n", "esfera": "federal", "tema": "t", "situacao": "em vigor", "url": "https://www.planalto.gov.br/n", "para_que": "p", "chaves": []}
    (tmp_path / acervo.CATALOGO).write_text(json.dumps({"temas": [], "itens": [], "a_ler": [nova]}), encoding="utf-8")
    assert not acervo.catalogo(tmp_path) and acervo.para_a_pagina(tmp_path)["a_ler"][0]["norma"] == "Lei 9/2020"
    from datetime import datetime, timezone
    texto = "<html><body><p>LEI Nº 9, DE 2 DE JANEIRO DE 2020</p><p>Art. 1º" + " O limite da doação é este." * 30 + "</p></body></html>"
    acervo.coletar(tmp_path, lambda u: texto.encode(), datetime(2027, 1, 3, tzinfo=timezone.utc))
    d = acervo.para_a_pagina(tmp_path)
    assert d["itens"][0]["tem_texto"] and not d["a_ler"]


def test_os_textos_nao_repetem_o_que_a_conferencia_derrubou():
    t = json.dumps([G["tributos"], G["incentivos"]], ensure_ascii=False)
    for errado in ("Mais opções", "A conta soma os dois", "em qualquer regime, com", "compra de cotas): 1%"):
        assert errado not in t, errado
    assert "não foi confirmado" not in Path("eldorado/base/painel/porte_fiscal.py").read_text(encoding="utf-8")
    assert re.search(r"Artigo 1º \(compra de cotas\): 3%", INC["audiovisual_pj"]["limite"])
