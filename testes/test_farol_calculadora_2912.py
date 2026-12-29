"""R104 (titular, 29/12/2026: «quero que o farol tenha uma espécie de calculadora de tributos […] Preenchendo um campo os demais
devem ser calculados»): a conta de quanto a pessoa física e a empresa abatem do imposto nas leis de incentivo."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

G = gestao.para_a_pagina()
JS = Path("eldorado/base/painel/pagina/farol-gestao.js").read_text(encoding="utf-8")
MOTOR = Path("eldorado/base/painel/pagina/farol-motor.js").read_text(encoding="utf-8")


def conta(*passos, quem="pf", ano="2027", lei="todas", regime="real"):
    """Preenche os campos na ordem, como a pessoa faria, e devolve a conta."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    js = """const M=require("./eldorado/base/painel/pagina/farol-motor.js"),{G,e,p}=JSON.parse(require("fs").readFileSync(0,"utf8"));
      process.stdout.write(JSON.stringify(M.calculaTributos(G,p.reduce((a,[c,v])=>M.digita(a,c,v),e))));"""
    dado = {"G": {"tributos": G["tributos"], "incentivos": G["incentivos"]}, "e": {"quem": quem, "ano": ano, "lei": lei, "regime": regime}, "p": passos}
    r = subprocess.run(["node", "-e", js], input=json.dumps(dado), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def test_o_exemplo_oficial_da_receita():
    # perguntas 21 e 21.1 da Receita: imposto de 15% de R$ 10.000,00, limite de 4% cortado para 3,6%
    r = conta(("imposto", "10.000,00"), ("destino", "1.000,00"), quem="pj", ano="2026", lei="audiovisual")
    assert (r["limite"], r["abate"], r["excede"]) == (360, 360, 640)
    r = conta(("imposto", "10.000,00"), ("destino", "200,00"), quem="pj", ano="2026", lei="audiovisual")
    assert (r["abate"], r["excede"], r["semVolta"]) == (200, 0, 0)


def test_a_tabela_da_pessoa_fisica():
    casos = {29145.60: 0, 120000: 22095.34, 88200.01: 13350.34, 88200: 13350.33, 70000: 6605.86, 60000: 2901.19}
    for bruto, imposto in casos.items():
        r = conta(("bruto", f"{bruto:.2f}".replace(".", ",")))
        assert abs(r["imposto"] - imposto) <= 0.011, (bruto, r["imposto"])
    # a isenção de quem ganha até R$ 60.000,00 no ano, com o desconto da declaração simplificada
    assert conta(("bruto", "60.000,00"), ("fixo", "12.000,00"))["imposto"] == 0
    r = conta(("bruto", "120.000,00"), ("fixo", "30.000,00"))
    assert (r["liquido"], r["imposto"], r["limite"]) == (90000, 13845.34, 969.17) and not r["avisos"]


@pytest.mark.parametrize(("quem", "campos"), [("pf", ("bruto", "liquido", "imposto", "destino")), ("pj", ("bruto", "liquido", "imposto", "destino"))])
@pytest.mark.parametrize("valor", [70000, 85000, 120000, 1500000])
def test_qualquer_campo_devolve_a_mesma_conta(quem, campos, valor):
    fixo = ("fixo", "20.000,00" if quem == "pf" else "12,5")
    base = conta(fixo, ("bruto", f"{valor},00"), quem=quem)
    for c in campos[1:]:
        r = conta(fixo, (c, f"{base[c]:.2f}".replace(".", ",")), quem=quem)
        for k in ("bruto", "liquido", "imposto", "limite", "destino"):
            assert abs(r[k] - base[k]) <= max(1.5, base[k] * 1e-4), (c, k, r[k], base[k])


def test_o_teto_conjunto_nao_conta_duas_vezes():
    p27, p26 = (conta(("imposto", "1.000.000,00"), quem="pj", ano=a) for a in ("2027", "2026"))
    assert (p27["limitePct"], p27["limite"], p26["limitePct"], p26["limite"]) == (9.2, 92000, 9, 90000)
    cultura = {x["pct"] for x in p27["leis"] if x.get("teto") == "cultura"}
    assert cultura == {4}                                                          # Lei Complementar 242/2026: cultura e esporte sem corte em 2027
    assert conta(("imposto", "10.000,00"))["limite"] == 700 and conta(("imposto", "10.000,00"), lei="sem_esporte")["limite"] == 600
    assert conta(("imposto", "10.000,00"), lei="crianca_declaracao")["limite"] == 300


def test_o_adicional_nao_entra_no_limite():
    r = conta(("liquido", "1.000.000,00"), quem="pj")
    assert (r["imposto"], r["adicional"], r["csll"], r["limite"]) == (150000, 76000, 90000, 13800)
    # doação direta (Lei 9.249): 1,6% do lucro, e o que volta é 15% + 10% + 9% dela
    assert (r["direta"]["doar"], r["direta"]["volta"]) == (16000, 5440)


def test_so_o_lucro_real_abate():
    for regime in ("presumido", "simples"):
        r = conta(("bruto", "1.000.000,00"), quem="pj", regime=regime)
        assert r["sem"] == G["tributos"]["pj"]["sem_abatimento"] and "limite" not in r


def test_dois_valores_escritos_acertam_o_terceiro():
    r = conta(("bruto", "2.000.000,00"), ("liquido", "300.000,00"), quem="pj")
    assert (r["bruto"], r["liquido"], r["fixo"], r["exemplo"]) == (2000000, 300000, 15, False)
    r = conta(("bruto", "120.000,00"), ("liquido", "90.000,00"))
    assert (r["bruto"], r["fixo"], r["imposto"]) == (120000, 30000, 13845.34)
    assert conta(("bruto", "2.000.000,00"), quem="pj")["exemplo"] is True
    r = conta(("imposto", "10.000,00"), ("pct", "3"))
    assert (r["destino"], r["abate"], r["limite"]) == (300, 300, 700)
    r = conta(("destino", "1.000,00"), ("imposto", "50.000,00"))                 # quem manda é o último campo da renda
    assert r["imposto"] == 50000 and r["destino"] == 3500
    assert "imposto" not in conta(("imposto", "500"), ("imposto", ""))


def test_rouanet_artigo_26_devolve_so_uma_parte():
    r = conta(("imposto", "100.000,00"), quem="pj", lei="rouanet26_patrocinio")
    assert (r["limite"], r["destino"], r["abate"], r["semVolta"], r["excede"]) == (4000, 13333.33, 4000, 9333.33, 0)
    r = conta(("imposto", "10.000,00"), ("destino", "500,00"), lei="rouanet26_doacao")
    assert (r["abate"], r["semVolta"]) == (400, 100)


def test_avisa_quando_a_declaracao_simplificada_sai_mais_barata():
    r = conta(("bruto", "100.000,00"))
    assert any("simplificada" in a and "R$ 11.744,34" in a for a in r["avisos"])
    assert any("altas rendas" in a for a in conta(("bruto", "700.000,00"), ("fixo", "50.000,00"))["avisos"])
    assert any("não há imposto devido" in a for a in conta(("bruto", "20.000,00"))["avisos"])


def test_a_tela_tem_os_campos_que_ele_pediu_e_nada_e_guardado():
    assert "Quanto dá para abater" in JS and "Limpar os campos" in JS and "function deduz(" not in JS
    for c in ("Faturamento bruto no ano", "Lucro líquido no ano", "Imposto de renda devido no ano", "Percentual destinado", "Rendimento bruto no ano", "Valor destinado"):
        assert c in JS, c
    cal = JS[JS.index("/* a calculadora (R104"): JS.index("const tLeis=()=>")]
    assert "salva(" not in cal and "poe(" not in cal and "localStorage" not in cal and "fetch(" not in cal
    T = json.dumps(G["tributos"], ensure_ascii=False)
    assert not re.search(r"—|–", T) and G["tributos"]["conferido_em"] >= "2026-12-29"
    ids = {x["id"] for x in G["incentivos"]}
    assert {x["lei"] for q in ("pf", "pj") for x in G["tributos"][q]["opcoes"] if "lei" in x} <= ids
    assert "29145" not in MOTOR and "29145" not in JS                          # a tabela fica só no arquivo de regras
