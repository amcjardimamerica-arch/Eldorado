"""R117 (titular, 31/12/2026, 19h13): «O eldorado não tem tela nem formato de celular. Ele abre somente no computador e celular é bloqueado / Exclua todas
configurações de celular do sistema por serão inúteis»."""
import re
from pathlib import Path

PAGINA = Path("eldorado/base/painel/pagina")
ANTIGA = Path("eldorado/base/painel/paginas")
TERCEIROS = {"m3d-motores.js"}                                                      # o motor 3D de fora, que não se mexe
FONTES = {p: p.read_text(encoding="utf-8") for p in [*sorted(PAGINA.rglob("*")), *sorted(ANTIGA.rglob("*"))] if p.suffix in (".html", ".css", ".js") and p.name not in TERCEIROS and "three" not in p.name.lower()}


def test_nenhuma_pagina_tem_formato_de_celular():
    assert len(FONTES) > 25
    for p, t in FONTES.items():
        for m in re.finditer(r"@(?:media|container)[^{;]*?max-width:\s*(\d+)px", t):
            assert int(m[1]) >= 900, f"{p.name}: {m[0]}"                               # de 900 pontos para cima é janela de computador
        assert not [x for x in ('name="viewport"', "safe-area-inset", "tap-highlight", "overflow-scrolling", "inputmode") if x in t], p.name
    js = FONTES[PAGINA / "farol-gestao.js"]
    assert "calMedida" not in js and "Levar para o celular" not in js and 'bt("ics","Levar para outra agenda"' in js      # o arquivo de agenda continua


def test_o_celular_continua_bloqueado_no_painel_e_no_farol():
    painel, farol = FONTES[PAGINA / "dashboard.html"], FONTES[PAGINA / "farol-gestao.js"]
    assert "if(ehCelular()){" in painel and "Acesso por celular não é permitido." in painel
    assert "if(ehCelular()){" in farol and "O Farol abre só no computador, como o painel." in farol


def test_a_janela_estreita_do_computador_rola_em_vez_de_cortar():
    for f in ("dashboard.html", "farol-gestao.css"):
        assert re.search(r"overflow-x:auto\}body(\.fg)?\{min-width:900px;overflow-x:clip\}", FONTES[PAGINA / f]), f
