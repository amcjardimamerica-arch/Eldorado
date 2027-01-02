"""R141 e R144 (titular, 01/01/2027, 19h56 e 21h10): a paisagem de dia nas páginas do Eldorado, menos o Calendário; o Calendário e o Farol no céu de estrelas."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from eldorado.base.painel import dados

P = Path("eldorado/base/painel/pagina")
HTML, JS, CENA, CSS, MENU, FAROL = ((P / n).read_text(encoding="utf-8") for n in
                                    ("dashboard.html", "eldorado-dia.js", "fundo-serra.js", "eldorado-dia.css", "amc-menu.js", "farol.html"))


def test_a_paisagem_esta_em_todas_as_paginas_do_eldorado():
    paginas = set(re.findall(r'"(v-[a-z-]+)"', JS[JS.index("PAGINAS=["): JS.index("];", JS.index("PAGINAS=["))]))
    todas = set(re.findall(r'<section id="(v-[a-z-]+)"', HTML)) - {"v-piloto-posto", "v-interceptador-posto"}
    assert paginas == {x for x in todas if not x.startswith("v-f-")} - {"v-calendario"} == {"v-inicio", "v-editais", "v-bussola", "v-cartorio"}   # R144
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
    assert "ceuEm(" not in HTML and 'ESCURAS=["v-calendario"]' in MENU   # R144: no Eldorado, as estrelas só no Calendário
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


def test_o_calendario_tem_o_ceu_de_estrelas_de_antes():
    """R144: «Na parte eldorado, calendário, volte ao fundo preto estrelado que estava antes»."""
    ceu = (P / "ceu-estrelado.js").read_text(encoding="utf-8")
    assert '<div id="sj"><canvas class="estrelas" id="sj-estrelas" aria-hidden="true"></canvas>' in HTML
    assert 'ceuEm("sj-estrelas","sj");' in ceu and '<script src="ceu-estrelado.js"></script>' in HTML
    assert "background:radial-gradient(ellipse 60% 60% at 38% 48%,#1E2742 0,#121A31 42%,#0A0F1F 78%,#070A15 100%)" in HTML[HTML.index("\n#sj{"):][:900]
    assert "#sj .estrelas{position:fixed;inset:0;" in HTML


def test_o_inicio_tem_so_a_trilha_sobre_a_paisagem():
    """R144: «remova o desenho do topo. Mantenha apenas a trilha do sistema […] da forma que está, apenas removendo o fundo. Não refaça»."""
    menu = (P / "amc-menu.css").read_text(encoding="utf-8")
    assert "url(arte/trilha-inicio.webp)" in menu and "cabecalho-sem-logo" not in menu + HTML
    dado = (P / "arte/trilha-inicio.webp").read_bytes()
    assert dado[:4] == b"RIFF" and dado[12:16] == b"VP8X" and dado[20] & 0x10 and len(dado) < 130_000       # com transparência: sem fundo
    assert [int.from_bytes(dado[i:i + 3], "little") + 1 for i in (24, 27)] == [3072, 294]                   # a faixa da trilha, no dobro do tamanho
    assert "header::before" not in CSS and "header::after" not in CSS                                       # nenhum véu claro por trás


@pytest.mark.skipif(not shutil.which("node"), reason="sem o Node")
def test_a_faixa_dos_livros_nunca_mostra_data_invalida():
    """R144: a faixa azul saiu com «Dados dos livros de Invalid Date», porque a hora dos livros veio «desconhecida»."""
    funcao = HTML[HTML.index("function textoDosLivros(L){"): HTML.index('document.addEventListener("DOMContentLoaded",()=>{ try{ const L=(window.DADOS||{}).livros_de')]
    casos = '["2027-01-01T23:41:09+00:00","desconhecida","","2027-99-99T00:00","01/01/2027",null,0]'
    r = subprocess.run(["node", "-e", funcao + f"for(const c of {casos}) console.log(textoDosLivros(c))"], capture_output=True, text=True,
                       env={"TZ": "America/Sao_Paulo", "PATH": "/usr/bin:/bin:/usr/local/bin:" + str(Path(shutil.which("node")).parent)}, check=True)
    linhas = r.stdout.strip().split("\n")
    assert len(linhas) == 7 and "01/01" in linhas[0] and "20:41" in linhas[0]
    assert all(x == "Os números desta página podem estar atrasados. A próxima atualização entra sozinha em alguns minutos." for x in linhas[1:])
    assert "Invalid" not in r.stdout and "b.textContent=textoDosLivros(L);" in HTML


def test_a_guarda_apagada_durante_o_download_e_pedida_de_novo():
    """R144, a origem da faixa: o ciclo apagava a guarda de uma hora antes enquanto a publicação a baixava, e os livros saíam velhos."""
    passos = yaml.safe_load(Path(".github/workflows/painel.yml").read_text(encoding="utf-8"))["jobs"]["publicar"]["steps"]
    um, dois = (next(i for i, p in enumerate(passos) if p.get("id") == n) for n in ("guarda_restaurada", "guarda_de_novo"))
    assert dois == um + 1 and passos[dois]["if"] == "${{ !steps.guarda_restaurada.outputs.cache-matched-key }}"
    assert passos[dois]["with"] == passos[um]["with"] and passos[dois]["uses"] == passos[um]["uses"]
