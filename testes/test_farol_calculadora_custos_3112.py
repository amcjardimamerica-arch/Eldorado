"""R118 (titular, 31/12/2026, 20h24: «Remova o icone de 2026 e 2027. o padrão será 2027 / Explique melhor na apresentação quanto a associação recebe e
quanto é o custo e quanto é o imposto descontado / coloque ao lado do nome o percentual / essa explicação deve ser uma nota abaixo do dashboard no
relatório / O botão de icone de lucro real deve ser removido / Coloque o fundo das paginas do farol com o mesmo fundo estrelado do Eldorado […] exceto na
agenda»)."""
import re
from pathlib import Path

from test_farol_calculadora_tela_3112 import CAL, CSS, JS, node

from eldorado.base.painel import dados

PAGINA = Path("eldorado/base/painel/pagina")
CEU = "radial-gradient(ellipse 60% 60% at 38% 48%,#1E2742 0,#121A31 42%,#0A0F1F 78%,#070A15 100%)"


def rotina(nome):
    t = (PAGINA / nome).read_text(encoding="utf-8")
    i = t.index("  function ceuEm(cvId,raizId,fator=1){")
    return t[i: t.index("\n  }\n", i)]


def test_o_ano_e_o_regime_nao_tem_botao():
    assert "cal-ano" not in JS and "Regime da empresa" not in CAL and "Lucro presumido" not in CAL and "Simples Nacional" not in CAL
    assert 'calNovo=quem=>({quem,ano:"2027",lei:"todas",regime:"real"' in CAL and 'ano:"2027",lei:"todas",regime:"real"' in JS[: JS.index("/* a calculadora (R104")]


def test_o_percentual_fica_ao_lado_do_nome_de_cada_area():
    assert "<b>${esc(a.curto)} <i>${porc(pct)}</i></b>" in CAL
    p = node('const r=M.reparte(G,base("pj")),q=M.reparte(G,base("pf"));sai([r.partes.map(x=>[x.id,x.pct]),q.partes.map(x=>[x.id,x.pct]),M.reparte(G,M.digita(base("pj"),"liquido","1.000.000,00")).direta.pct])')
    pj, pf = dict(p[0]), dict(p[1])
    assert (pj["rouanet18"], pj["esporte"], pj["esporte_inclusao"], pj["pronon"], pj["pronas"], pj["crianca"], pj["idoso"], p[2]) == (4, 2, 4, .8, .8, .8, .8, 1.6)
    assert (pf["rouanet18"], pf["esporte"], pf["crianca"]) == (6, 7, 6)


def test_cada_forma_diz_quanto_chega_quanto_desconta_e_quanto_custa():
    tres = CAL[CAL.index("function calTres(r,x)"): CAL.index("const calDivide=")]
    assert all(x in tres for x in ("Associação recebe", "Projeto recebe", "Fundo recebe", "Imposto descontado", "Custo")) and "calTres(r,x)" in CAL[CAL.index("function calPoe("):]
    # os 34% e os 24% da despesa, conferidos com o motor
    c = node('const l=a=>M.lado(G,M.digita(base("pj"),"liquido",a),1000).linhas.filter(x=>x.despesa).map(x=>[x.id,x.abate,x.despesa,x.custo]);sai([l("1.000.000,00"),l("200.000,00")])')
    assert c[0] == [["rouanet26_doacao", 400, 340, 260], ["rouanet26_patrocinio", 300, 340, 360], ["direta", 0, 340, 660]]
    assert [x[2] for x in c[1]] == [240, 240, 240]
    assert "T.irpj+T.csll+(r.imposto==null||r.liquido>T.parcela_isenta_adicional?T.adicional:0)" in CAL


def test_a_nota_da_doacao_direta_fica_no_relatorio_logo_abaixo_da_mesa():
    nota, rel = CAL[CAL.index("function calNota(r)"): CAL.index("function calDetalhe(r)")], CAL[CAL.index("const calRel=r=>"): CAL.index("function calPoe(")]
    assert rel.index('id="cal-nota"') < rel.index("Partes do relatório") and "calExplica" not in CAL[CAL.index("function calDetalhe(r)"): CAL.index("function calRes(r)")]
    for x in ("quanto custa e de onde sai o desconto", "Lucro acima de R$ 240.000,00 no ano", "Lucro de até R$ 240.000,00 no ano", "fora do limite", "Nesta conta", "CSLL", "é conta nossa",
              "não publicou resposta", "a pessoa física não desconta nada"):
        assert x in nota, x
    assert '$("cal-nota").innerHTML=calNota(r)' in CAL and '"cal-nota":' in JS


def test_o_ceu_do_farol_e_estrelado_em_todas_as_paginas_menos_na_agenda():
    assert "imagem(s)" in rotina("ceu-estrelado.js") and "ceuEm(" not in (PAGINA / "dashboard.html").read_text(encoding="utf-8")   # R141 e R142: o céu de estrelas é do Farol e do Calendário, numa rotina só
    html = (PAGINA / "farol.html").read_text(encoding="utf-8")
    assert '<div id="fg-ceu" aria-hidden="true"><canvas id="fg-estrelas"></canvas></div>' in html and '<script src="ceu-estrelado.js"></script>' in html
    assert 'toggle("ceu",rota.p!=="agenda"&&' in JS and f"body.noite.ceu{{--fundo:#0A0F1F;background:{CEU} fixed}}" in CSS
    assert "ceu-estrelado.js" in dados.VERSIONADOS and re.search(r"#fg-estrelas\{position:fixed[^}]*z-index:-1;pointer-events:none", CSS)
    assert ".fg-cab>p" in CSS[CSS.index("body.noite.ceu :is("):] and "text-shadow:0 0 2px #0A0F1F" in CSS                     # o texto solto não se perde nas estrelas
