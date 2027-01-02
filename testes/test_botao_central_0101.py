"""R139 (titular, 01/01/2027): o pássaro volta sempre ao lugar dele no botão central, e as opções do menu não ficam sobre o botão."""
import re
from pathlib import Path

P = Path("eldorado/base/painel/pagina")
JS, CSS, FAROL = ((P / n).read_text(encoding="utf-8") for n in ("amc-menu.js", "amc-menu.css", "farol-gestao.css"))


def test_o_pouso_e_medido_pelo_desenho_e_nao_pela_tela_encolhida():
    """Com a página rolada o botão está em 58%: a medida da tela vinha encolhida e o pássaro ficava 28 pontos ao lado e 53 acima."""
    casa = re.search(r"V\.home = \(root\) => \{.+", JS).group(0)
    assert "V.pouso(" in casa and "getBoundingClientRect" not in casa and "V.rel(" not in casa
    pouso = re.search(r"V\.pouso = .+", JS).group(0)
    assert "V.offsetIn(el, root)" in pouso and "getBoundingClientRect" not in pouso
    guia = JS[JS.index("D.guia = {"):JS.index("D.revoada = {")]
    assert "V.pouso(btn, root)" in guia and "V.rel(" not in guia                                 # o pouso nos botões usa a mesma medida
    assert "const lk = V.pouso(root.querySelector('.lockup'), root)" in JS                       # e o voo de surpresa também


def test_a_fila_de_opcoes_e_o_passaro_pousado_ficam_abaixo_do_botao_central():
    num = lambda rx: float(re.search(rx, CSS).group(1))  # noqa: E731
    alto, linha = num(r"\.pg\{position:relative;height:auto!important;padding:(\d+)px 0 0"), num(r"\.pg \.row\{position:absolute!important;top:(\d+)px")
    vao = num(r"\.row \.amc-sub\{position:absolute!important;top:calc\(100% \+ (\d+)px\)")
    logo, botao, folga = 98, 48, 4                     # a altura da logomarca, a do botão principal e a borda de dentro da fila, medidas no navegador
    passaro = 98 * 0.5 * 0.754                         # pousado, o pássaro tem metade do tamanho (BW = 98)
    assert "const BW = 98;" in JS and "r.y + 3], 0.5)" in JS
    assert alto + linha + botao + vao + folga + 3 - passaro >= alto + logo
    assert f"height:{vao:.0f}px" in CSS and "amc-sub amc-keep" in JS          # o caminho do mouse até a fila não fecha o menu


def test_o_botao_grande_no_alto_e_pequeno_ao_rolar_continua():
    # R145 (titular, 02/01/2027): o tamanho passou de 100% e 58% para 70% e 46%; o resto da R139 continua
    assert "body.amc-compacto #amc-topo .pg{transform:scale(.46)}" in CSS
    assert ".pg:is(:hover,.is-open),body.amc-compacto #amc-topo .pg:focus-within{transform:scale(.7)}" in CSS      # aberto, não encolhe no meio do caminho
    for movimento in ("flourish(bird)", "bird.chirp()", "bird.anim('peck', 500)", "V.life(root, bird"):
        assert movimento in JS, movimento
