"""02/11/2026 (titular): a Sala de controle sob o céu estrelado. R140 (01/01/2027): a Sala mora no Farol, e o céu dela é o do Farol.
R141 (01/01/2027): o Calendário e as Oportunidades abertas passaram à paisagem de dia; o céu de estrelas ficou no Farol.
R142 (01/01/2027, 21h10): e voltou ao Calendário, só a ele."""
from pathlib import Path

CEU = "radial-gradient(ellipse 60% 60% at 38% 48%,#1E2742 0,#121A31 42%,#0A0F1F 78%,#070A15 100%)"


def test_a_sala_tem_o_ceu_de_estrelas_do_farol():
    pasta = Path("eldorado/base/painel/pagina")
    p, farol, sala, css = ((pasta / n).read_text(encoding="utf-8") for n in ("dashboard.html", "farol.html", "sala-controle.js", "farol-gestao.css"))
    assert p.count(CEU) == 1 and f"body.noite.ceu{{--fundo:#0A0F1F;background:{CEU} fixed}}" in css
    assert 'id="fg-ceu"' in farol and farol.index('id="fg-ceu"') < farol.index('id="v-neural"') and "nv-estrelas" not in sala + p and "v-neural" not in p
    p += sala
    assert "#2A2470 0,transparent 60%" not in p and "for(const s of FUNDO)" not in p   # sem as nebulosas e os pontos fixos antigos
