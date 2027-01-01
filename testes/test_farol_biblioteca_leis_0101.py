"""R121 (titular, 31/12/2026, 20h52): «junte o banco de dados na biblioteca com toda a legislação aplicável»; «Todas as informações de cada tipo de
recurso captado deve ter orientação e dados na biblioteca para alimentar o sistema». E o marcador «conferido em parte» passa a dizer o que falta."""
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from eldorado.base.farol import acervo, gestao

PAGINA, CONFIG = Path("eldorado/base/painel/pagina"), Path("config/farol_gestao")
G = gestao.para_a_pagina()
LEIS, TIPOS = {x["id"]: x for x in acervo.catalogo(Path("."))}, G["recursos"]
TEXTO = {i: acervo.ler(Path("."), i) for i in LEIS}
# as 27 leis que o sistema já acompanhava no Farol
DO_BANCO = ("lei-8742-1993 lc-187-2021 res-cnas-109-2009 res-cnas-14-2014 res-cnas-182-2025 res-cnas-33-2012 cf88 lei-9608-1998 cmdca-goiania-77-2021 lei-8069-1990 "
            "lei-8313-1991 lcp-195-2022 lei-14399-2022 lei-go-13613-2000 lei-9615-1998 lc-222-2025 lei-11438-2006 lei-14260-2021 port-rfb-200-2022 lei-14133-2021 "
            "lei-13709-2018 lei-12527-2011 decreto-8726-2016 lei-13019-2014 lei-9790-1999 lei-10741-2003 lei-12213-2010").split()
# fora do gov.br, leg.br, jus.br e mp.br: as páginas do próprio órgão ou do Diário dele
PROPRIOS = ("normas.receita.fazenda.gov.br",)


def _oficial(url: str) -> bool:
    p = urlsplit(url)
    return p.scheme in ("http", "https") and bool(re.search(r"(^|\.)(gov|leg|jus|mp)\.br$", p.hostname or "")) or p.hostname in PROPRIOS


def test_cada_lei_tem_endereco_oficial_texto_e_os_artigos_que_importam():
    assert set(DO_BANCO) <= set(LEIS) and len(LEIS) >= 169
    temas = {t["id"] for t in G["acervo"]["temas"]}
    for i, x in LEIS.items():
        t = TEXTO[i]
        assert _oficial(x["url"]), (i, x["url"])
        assert x["tema"] in temas and x["situacao"] and x["nome"] and x["para_que"], i
        assert t.get("url") == x["url"] and re.match(r"20\d\d-\d\d-\d\d$", t["lida_em"]) and t["blocos"], i
        artigos = {b[0] for b in t["blocos"]}
        assert {c["art"] for c in x.get("chaves") or []} <= artigos, (i, [c["art"] for c in x["chaves"] if c["art"] not in artigos])
    destino = [x for x in LEIS.values() if x["tema"] == "destinacao"]
    assert len(destino) >= 15                                              # as de destinação de imposto, as primeiras que ele pediu


def test_a_leitura_acha_o_artigo_a_redacao_antiga_e_o_que_mudou(tmp_path):
    pagina = ("<html><body><p>LEI Nº 1, DE 2 DE JANEIRO DE 2020</p><p>Art. 1º O fundo recebe a doação." + " O conselho publica a conta do fundo todo ano." * 12 + "</p><p><strike>Art. 2º O limite é de 1%.</strike></p>"
              "<p>Art. 2º O limite é de {n}%.</p><p>§ 1º Vale para a empresa.</p><p>Art. 3º-A. Esta Lei entra em vigor.</p></body></html>")
    (tmp_path / "config/farol_gestao").mkdir(parents=True)
    lei = {"id": "x", "url": "https://www.planalto.gov.br/x", "norma": "Lei 1/2020", "nome": "n", "chaves": [{"art": "2", "para": "p"}]}
    (tmp_path / acervo.CATALOGO).write_text(json.dumps({"temas": [], "itens": [lei]}), encoding="utf-8")
    le = lambda n, dia: acervo.coletar(tmp_path, lambda u: pagina.replace("{n}", n).encode(), datetime(2026, 12, dia, tzinfo=timezone.utc), so={"x"})  # noqa: E731
    assert le("2", 1)["lidas"] == ["x"]
    b = acervo.ler(tmp_path, "x")["blocos"]
    assert ["2", "Art. 2º O limite é de 2%."] in b and any(y[0] == "2" and len(y) == 3 and "1%" in y[1] for y in b) and {"1", "2", "3-A"} <= {y[0] for y in b}
    assert not le("2", 8)["mudaram"] and le("3", 15)["mudaram"] == ["x: 2"]
    t = acervo.ler(tmp_path, "x")
    assert t["mudou"] == ["2"] and t["mudou_em"] == "2026-12-15"

    def caiu(u):
        raise OSError("fora do ar")
    assert acervo.coletar(tmp_path, caiu, datetime(2026, 12, 22, tzinfo=timezone.utc), so={"x"})["falhas"] and acervo.ler(tmp_path, "x") == t   # a fonte caiu: vale a última leitura


def test_cada_tipo_de_recurso_tem_orientacao_e_so_aponta_para_o_que_existe():
    fichas, incentivos, regimes = {f["id"] for f in G["inscricoes"]}, {x["id"] for x in G["incentivos"]}, {r["id"] for r in G["fases"]["regimes"]}
    assert len(TIPOS) >= 19 and len({x["id"] for x in TIPOS}) == len(TIPOS)
    for x in TIPOS:
        assert all(x[c] for c in ("nome", "resumo", "de_onde_vem", "quem_pode", "quando", "passos", "contas", "cuidado", "leis")), x["id"]
        assert set(x["fichas"]) <= fichas and set(x["incentivos"]) <= incentivos and set(x["regimes"]) <= regimes, x["id"]
        for le in x["leis"]:
            assert le["id"] in LEIS and le["diz"], (x["id"], le)
            assert not le.get("art") or le["art"] in {b[0] for b in TEXTO[le["id"]]["blocos"]}, (x["id"], le)
    for campo, todos in (("fichas", fichas), ("incentivos", incentivos), ("regimes", regimes)):     # nenhuma ficha, incentivo ou regime fica sem tipo
        assert set().union(*(x[campo] for x in TIPOS)) == todos, campo
    assert not re.search(r"\d+(,\d+)?%", json.dumps([x["resumo"] for x in TIPOS], ensure_ascii=False))   # o percentual vem do incentivo (R88), e não do texto


def test_a_marca_diz_o_que_falta_e_onde_perguntar():
    motivos = {"nao_publica", "nao_abriu", "so_no_orgao", "futuro"}
    parciais = [f for f in G["inscricoes"] if f["conferencia"] == "parcial"]
    for f in [*G["inscricoes"], *G["incentivos"]]:
        assert f["conferencia"] in ("confirmado", "parcial"), f["id"]
        if f["conferencia"] == "parcial":
            assert f.get("falta") and f["nao_confirmado"], f["id"]
        for n in f.get("nao_confirmado") or []:
            if isinstance(n, dict):
                assert n["texto"] and n["motivo"] in motivos and n["perguntar"], (f["id"], n)
        for c in f.get("conferido") or []:
            assert c["texto"] and c["url"].startswith("http"), f["id"]
    assert parciais                                                        # o que o órgão não publica continua em aberto
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    assert "falta confirmar: ${esc(falta)}" in js and "Onde perguntar:" in js and "O órgão não publica" in js


def test_a_base_legal_abre_a_lei_no_artigo():
    ligas = G["acervo"]["ligas"]
    assert len(ligas) >= 500
    for texto, partes in ligas.items():
        fim = 0
        for a, b, lei, art in partes:
            assert fim <= a < b <= len(texto) and lei in LEIS, texto
            assert not art or art in {y[0] for y in TEXTO[lei]["blocos"]}, (texto, art)
            fim = b
    assert ["lei-13019-2014", "39"] in [p[2:] for p in ligas["Lei 13.019/2014, artigo 39, inciso III"]]
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    assert js.count("baseLei(") >= 10 and "AC().doTipo(f.id)" in js and "AC().doRegime(rid)" in js


def test_o_texto_sai_num_arquivo_por_lei_e_a_pagina_so_recebe_o_indice(tmp_path):
    assert acervo.publicar(Path("."), tmp_path) == len(LEIS)
    d = json.loads((tmp_path / "lei-13019-2014.json").read_text(encoding="utf-8"))
    assert d["id"] == "lei-13019-2014" and any(b[0] == "33" for b in d["blocos"])
    assert len(json.dumps(G["acervo"], ensure_ascii=False)) < 260_000 and "blocos" not in json.dumps(G["acervo"])
    assert '_acervo.publicar(raiz, saida / "dados" / "leis")' in Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")
    html = (PAGINA / "farol.html").read_text(encoding="utf-8")
    assert html.index('src="farol-acervo.js"') < html.index('src="farol-gestao.js"')


def test_as_telas_abrem_sem_buraco(tmp_path):
    """As 19 páginas de tipo e as 170 de lei, com o código da própria tela: nada de «undefined», e todo artigo marcado está no texto."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    acervo.publicar(Path("."), tmp_path / "leis")
    (tmp_path / "G.json").write_text(json.dumps({**G, "leis": []}, ensure_ascii=False), encoding="utf-8")
    js = r"""const fs=require("fs"),D=process.argv[1];global.window=global;require("./eldorado/base/painel/pagina/farol-acervo.js");const A=window.FarolAcervo,G=JSON.parse(fs.readFileSync(D+"/G.json"));
      const esc=t=>String(t??"").replace(/[&<>"]/g,c=>"&#"+c.charCodeAt(0)+";"),web=u=>/^https?:/.test(u||""),sim=()=>true,mal=[],ruim=h=>/undefined|\[object|NaN/.test(h);
      A.liga({G:()=>G,esc,web,br:d=>String(d).split("-").reverse().join("/"),plural:(n,a,b)=>n+" "+(n===1?a:b),norm:t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase(),
        elo:(u,t)=>`<a href="${u}">${t}</a>`,bt:(a,t)=>`<button>${t}</button>`,conf:()=>"",dobra:(t,s,g,c)=>t+c,quadro:(t,n,c)=>t+c,desenha:()=>{},pegar:async f=>f.startsWith("leis/")?JSON.parse(fs.readFileSync(D+"/"+f+".json")):{modalidades:[]}});
      const volta=()=>{for(const r of G.recursos)if(ruim(A.tipos(sim,"",r.id)))mal.push(r.id);for(const x of G.acervo.itens){const h=A.normas(sim,"",x.id,"");if(ruim(h))mal.push(x.id);for(const c of x.chaves||[])if(!h.includes(`id="ac-${c.art}"`))mal.push(x.id+" "+c.art);}};
      volta();mal.length=0;setTimeout(()=>{volta();if(ruim(A.normas(sim,""))||ruim(A.tipos(sim,"","")))mal.push("lista");process.stdout.write(JSON.stringify(mal));},1500);"""
    r = subprocess.run(["node", "-e", js, str(tmp_path)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    assert json.loads(r.stdout) == []


def test_as_leis_sao_relidas_toda_semana():
    y = Path(".github/workflows/farol-leis.yml").read_text(encoding="utf-8")
    assert "eldorado.base.farol.acervo" in y and "cron:" in y and "verificacao/farol_leis" in y


def test_a_lei_abre_no_artigo_citado_e_a_busca_conta_a_expressao_inteira():
    """01/01/2027, visto no site: com o texto já baixado a página ficava no alto, e «utilidade pública» contava «utilidades» e «públicas» soltas."""
    js = (PAGINA / "farol-acervo.js").read_text(encoding="utf-8")
    assert 'chega(id+"/"+(art||""),art)' in js and 'chega("tipo/"+(b||""))' in js and 'S.ult="-"' in js
    assert "l.some(y=>y.arts.some(z=>z[2]))" in js
    assert ".bb>.fg-cx+.fg-cx{margin-top:14px}" in (PAGINA / "farol-gestao.css").read_text(encoding="utf-8")
