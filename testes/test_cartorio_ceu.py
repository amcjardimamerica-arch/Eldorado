"""02/11/2026 (titular): o Cartório sob o mesmo fundo das outras etapas. R141 (01/01/2027, titular: «pode implantar em todas as páginas do eldorado»):
esse fundo passou do céu estrelado para a paisagem de dia."""
from pathlib import Path

P = Path("eldorado/base/painel/pagina")


def test_o_cartorio_tem_o_fundo_das_outras_etapas():
    h = (P / "dashboard.html").read_text(encoding="utf-8")
    assert "#cl2,#cl3,#cl4{background:transparent!important" in h and "ca-ceu" not in h and "body:has(#v-cartorio:not(.oculto)){background" not in h
    assert '"v-cartorio"' in (P / "eldorado-dia.js").read_text(encoding="utf-8").split("PAGINAS=")[1][:120]
    css = (P / "eldorado-dia.css").read_text(encoding="utf-8")
    assert "#v-cartorio :is(.pn,.kpi," in css and "(.c2-topo,.s3-topo,.a4-topo)>div:first-child" in css   # o texto solto ganha o vidro e continua legível
