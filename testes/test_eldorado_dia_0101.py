"""R141 (titular, 01/01/2027, 19h56): a paisagem de dia em todas as páginas do Eldorado, e o Farol no céu de estrelas."""
import re
from pathlib import Path

from eldorado.base.painel import dados

P = Path("eldorado/base/painel/pagina")
HTML, JS, CENA, CSS, MENU, FAROL = ((P / n).read_text(encoding="utf-8") for n in
                                    ("dashboard.html", "eldorado-dia.js", "fundo-serra.js", "eldorado-dia.css", "amc-menu.js", "farol.html"))


def test_a_paisagem_esta_em_todas_as_paginas_do_eldorado():
    paginas = set(re.findall(r'"(v-[a-z-]+)"', JS[JS.index("PAGINAS=["): JS.index("];", JS.index("PAGINAS=["))]))
    todas = set(re.findall(r'<section id="(v-[a-z-]+)"', HTML)) - {"v-piloto-posto", "v-interceptador-posto"}
    assert paginas == {x for x in todas if not x.startswith("v-f-")} == {"v-inicio", "v-calendario", "v-editais", "v-bussola", "v-cartorio"}
    assert HTML.count('<div id="eld-dia" aria-hidden="true" hidden><canvas></canvas></div>') == 1
    assert HTML.index('src="fundo-serra.js"') < HTML.index('src="eldorado-dia.js"') and 'href="eldorado-dia.css"' in HTML
    assert "#eld-dia{position:fixed;inset:0;z-index:-1;pointer-events:none" in CSS   # atrás de tudo, sem tomar o clique
    for n in ("fundo-serra.js", "eldorado-dia.css", "eldorado-dia.js"):
        assert n in dados.VERSIONADOS, n
    for n in re.findall(r'"([a-z0-9]+\.webp)"', CENA):
        assert (P / "arte/dia" / n).stat().st_size > 5000, n
    assert len(list((P / "arte/dia").glob("*.webp"))) == 8


def test_o_farol_continua_no_ceu_de_estrelas():
    assert '<script src="ceu-estrelado.js"></script>' in FAROL and '<div id="fg-ceu" aria-hidden="true"><canvas id="fg-estrelas"></canvas></div>' in FAROL
    for n in ("fundo-serra", "eldorado-dia", "eld-dia", "arte/dia"):
        assert n not in FAROL, n
    assert "ceuEm(" not in HTML and "ESCURAS=[]" in MENU   # e as estrelas não voltam ao Eldorado
    assert all(r.lstrip().startswith(("body.eld-dia", "#eld-dia", "@media", "/*")) for r in CSS.splitlines() if "{" in r)   # o estilo só vale no Eldorado


def test_as_aves_e_o_passaro_sao_os_que_a_titular_aprovou():
    voo = CENA[CENA.index("const BANDO"): CENA.index("function aves(t)")]
    assert dict(re.findall(r'b\("(\w+)", (\d)', voo)) == {"caninde": "4", "tucano": "3", "garca": "5"}
    assert "[[0, 0, 0], [-2.9, .85, .5], [-4.3, -.75, -.5]]" in voo                       # os três tucanos juntos
    assert "POUSO = [0.0382, 0.0405, 0.5152]" in CENA or re.search(r"POUSO\s*=\s*\[0?\.0382", CENA)
    bico = CENA[CENA.index("o bico de canário"):]
    alto, ponta = (tuple(map(float, re.search(n + r" = \[0, (0?\.\d+)[^,]*, (0?\.\d+)\]", bico).groups())) for n in ("T0", "P1"))
    meio = tuple(map(float, re.search(r"M1 = \[0, (0?\.\d+)[^,]*, (0?\.\d+)\]", bico).groups()))
    reta = alto[0] + (ponta[0] - alto[0]) * (meio[1] - alto[1]) / (ponta[1] - alto[1])
    assert abs(meio[0] - reta) < .01 and .15 < ponta[1] - alto[1] < .205                 # reto e pontudo, um pouco menor que o de antes (0,208)


def test_a_paisagem_para_quando_ninguem_ve_ou_quem_olha_pede_menos_movimento():
    assert "prefers-reduced-motion:reduce" in CENA and "document.hidden" in CENA and "cv.hidden" in CENA
    assert "caixa.hidden=cv.hidden=!dia" in JS and "@media print{#eld-dia{display:none}}" in CSS
