"""02/11/2026 (titular): o livro da oportunidade aprovado no canvas — capa (faixas na cor da estrela; sem estrela, sem
valores), página 1 (dados), 2 (placar, escada, esteira, tentativas), 3 (diário por data, hora de cada registro, o fim de
cada análise do Chrome, legislação e previsão) e 4 (a anterior em laranja, com o parecer) — montado com a história completa."""
from pathlib import Path

import pytest

P = Path("eldorado/base/painel/pagina")


def test_o_design_esta_dentro_do_livro_3d():
    """o objeto continua sendo o livro 3D da titular: as páginas aprovadas viram as texturas dele (nada o substitui)"""
    h = (P / "dashboard.html").read_text(encoding="utf-8")
    assert '<script src="livro-paginas.js"></script>' in h and 'href="livro-paginas.css"' in h
    assert "window.LivroPaginas.conteudo3D(o)" in h and "window.LivroPopup.abrir(c||conteudo(o||{}))" in h
    j = (P / "livro-paginas.js").read_text(encoding="utf-8")
    assert "window.abrirLivro3D =" not in j and "lp2-visor" not in j and "conteudo3D" in j and "dados/cartorio/" in j
    t = (P / "livro3d.js").read_text(encoding="utf-8")
    assert "if (pg.imagem) c.getContext('2d').drawImage(pg.imagem" in t and "if (cont.capaImagem)" in t


def test_as_regras_das_paginas():
    j = (P / "livro-paginas.js").read_text(encoding="utf-8")
    assert '["ouro", "prata", "bronze"].includes(s)' in j and "lp2-orn" in j          # a capa: metal da estrela ou só o ornamento
    assert "Etapa atual" in j and "Nesta etapa" in j and "Tentativas" in j and "o que cada degrau conseguiu" in j
    assert "Eliminou a oportunidade." in j and "Arquivou a oportunidade." in j and "Inseriu os dados na oportunidade." in j
    assert "Legislação aplicável" in j and "Próxima previsão" in j and "Parecer sobre a oportunidade anterior" in j
    c = (P / "livro-paginas.css").read_text(encoding="utf-8")
    assert "--band:#D17600" in c                                                        # a versão passada no laranja da logomarca


def test_so_o_livro_de_frente_e_com_luz_natural():
    """02/11/2026 (titular): sem «Ficha completa» no livro; aberto, o livro fica de frente para a tela (sem inclinação nem
    balanço) e a luz não estoura o papel; as páginas na proporção da página do 3D e o título da capa limitado"""
    h = (P / "dashboard.html").read_text(encoding="utf-8")
    assert "lp-ficha" not in h
    t = (P / "livro3d.js").read_text(encoding="utf-8")
    assert "I.group.rotation.x -= 0.07 * cp" not in t and "0.012 * Math.sin(t * 0.6)" not in t and "bookUpdate(I, s, { curl: 0 })" in t
    assert "new T.AmbientLight(0xffffff, 0.52)" in t
    assert "height:868px" in (P / "livro-paginas.css").read_text(encoding="utf-8")
    assert "cortaTit" in (P / "livro-paginas.js").read_text(encoding="utf-8")


def test_textos_reais_sobre_o_livro_e_fechar_so_fora():
    """02/11/2026 (titular): nada desenhado nas texturas — a capa e as páginas são elementos reais (nítidos, selecionáveis,
    atualizados) encaixados na capa e nas páginas do livro 3D; o clique no livro não o fecha, só o clique fora"""
    j = (P / "livro-paginas.js").read_text(encoding="utf-8")
    assert "lp2-camada" in j and "LP.areas()" in j and 'capaCor: "#0F1E3D"' in j and "setInterval" in j and "html2canvas(" not in j
    c = (P / "livro-paginas.css").read_text(encoding="utf-8")
    assert "user-select:text" in c and "width:620px;height:868px" in c
    t = (P / "livro3d.js").read_text(encoding="utf-8")
    assert "LP.areas = function" in t and "LP.dentro(ev)" in t and "overlay.querySelector('.lp-backdrop').addEventListener('click', LP.fechar)" not in t


def test_oportunidades_sem_o_texto_do_checklist():
    h = (P / "dashboard.html").read_text(encoding="utf-8")
    assert 'conhecido(s) · ${n("disp")} dispensado(s) · ${n("buscar")} a buscar' not in h


def test_na_primeira_abertura_as_paginas_mostram_o_texto():
    """02/01/2027 (R158): o livro 3D demora a se montar na primeira vez, e a camada dos textos desistia antes dele:
    as páginas ficavam em branco e só na segunda abertura o texto aparecia."""
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        try:
            navegador = p.chromium.launch()
        except Exception:                                                                                     # noqa: BLE001
            pytest.skip("sem navegador neste ambiente")
        pagina = navegador.new_page()
        pagina.set_content('<div class="lp-overlay"><div class="lp-dialog"></div></div>')
        pagina.evaluate("""()=>{window.pronto=false;const q={x:0,y:0,w:310,h:434},st={phase:'appear',a:0,o:0,f:0};
            window.LivroPopup={_state:st,areas:()=>window.pronto?{capa:q,esq:q,dir:q}:null,proxima(){}}}""")
        pagina.add_script_tag(path=str(P / "livro-paginas.js"))
        livro = {"historia": {"livro": {"id": "L-1", "titulo": "Edital do teste"}, "dados": {}, "documentos": [], "motores": []}}
        pagina.evaluate("o=>LivroPaginas.conteudo3D(o).then(()=>true)", livro)
        pagina.wait_for_timeout(300)                                                                          # o livro ainda se monta
        pagina.evaluate("()=>{window.pronto=true;Object.assign(LivroPopup._state,{phase:'open',a:1,o:1})}")
        pagina.wait_for_timeout(300)
        visto = pagina.evaluate("""()=>{const c=document.querySelector('.lp2-camada'),e=c.querySelector('.lp2-se');
            return [c.style.display,e.style.visibility,e.innerText.includes('Edital do teste')]}""")
        pagina.evaluate("()=>{LivroPopup._state.phase='hidden'}")
        pagina.wait_for_timeout(200)
        fechado = pagina.evaluate("()=>document.querySelector('.lp2-camada').style.display")
        navegador.close()
    assert visto == ["", "visible", True]
    assert fechado == "none"
