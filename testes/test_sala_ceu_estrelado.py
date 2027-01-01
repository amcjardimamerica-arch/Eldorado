"""02/11/2026 (titular): a Sala de controle com o mesmo fundo do calendário e das Oportunidades abertas — o céu estrelado."""
from pathlib import Path

CEU = "radial-gradient(ellipse 60% 60% at 38% 48%,#1E2742 0,#121A31 42%,#0A0F1F 78%,#070A15 100%)"


def test_a_sala_tem_o_ceu_do_calendario():
    p = Path("eldorado/base/painel/pagina/dashboard.html").read_text(encoding="utf-8")
    assert f"body:has(#v-editais:not(.oculto)){{color:#f0e2c0;background:{CEU} fixed}}" in p and CEU in p.split("#sj .estrelas{")[0]
    # R140 (01/01/2027): a Sala mora no Farol, e o céu dela é o céu de estrelas da página do Farol; não há um segundo céu por cima
    pasta = Path("eldorado/base/painel/pagina")
    farol, sala = ((pasta / n).read_text(encoding="utf-8") for n in ("farol.html", "sala-controle.js"))
    assert 'id="fg-ceu"' in farol and farol.index('id="fg-ceu"') < farol.index('id="v-neural"') and "nv-estrelas" not in sala + p and "v-neural" not in p
    p += sala
    assert "#2A2470 0,transparent 60%" not in p and "for(const s of FUNDO)" not in p   # sem as nebulosas e os pontos fixos antigos
