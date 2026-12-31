"""R113 (titular, 31/12/2026, 17h25: «Quero que a barra de envio de recurso seja nas possibilidades de envio de recurso, como audiovisual, artigo 18 ou
artigo 26. Ali que devem selecionar a quantidade da barra e referenciando nos recipientes maiores. / Melhore a explicação da doação direta»)."""
import json
import re

from test_farol_calculadora_tela_3112 import CAL, CSS, T, node

TANQUE = CAL[CAL.index("function calTanque(r,a)"): CAL.index("const calParteDe=")]
DETALHE = CAL[CAL.index("function calDetalhe(r)"): CAL.index("function calRes(r)")]


def test_a_barra_fica_na_forma_de_envio_e_nao_no_tanque():
    assert "<input" not in TANQUE and 'data-a="cal-area"' in TANQUE                       # o tanque só mostra e escolhe a área
    assert 'type="range"' in DETALHE and 'data-m="cal-r"' in DETALHE and "calOpcoes(r,a.id)" in DETALHE
    assert "calNivel(r,a,g)" in TANQUE and ".ck-q input" not in CSS


def test_a_barra_e_a_camada_do_tanque_tem_a_mesma_cor():
    nivel = CAL[CAL.index("function calNivel(r,a,g)"): CAL.index("function calTanque(r,a)")]
    assert 'class="cor${L0.indexOf(z)+1}"' in nivel and 'class="cor${i+1}' in DETALHE
    por_area = [sum(o.get("area") == a["id"] for o in T[q]["opcoes"]) for q in ("pf", "pj") for a in T[q]["areas"]]
    assert all(f".ck .cor{i}{{--c:" in CSS for i in range(1, max(por_area) + 1))             # nenhuma forma fica sem cor


def test_encher_uma_forma_tira_das_outras_do_mesmo_limite():
    c = node('let e=M.digita(base("pj"),"imposto","1.000.000,00");const p=()=>Object.fromEntries(M.reparte(G,e).partes.map(x=>[x.id,x.v]));'
             'e=M.divide(G,{...e,div:{}},"audiovisual",20000);const a=p();e=M.divide(G,e,"rouanet18","max");sai([a,p(),M.reparte(G,e).grupos.find(g=>g.id==="cultura")])')
    assert c[0]["audiovisual"] == 20000 and c[1]["rouanet18"] == 40000 and c[1]["audiovisual"] == 0
    assert c[2]["usado"] == c[2]["limite"] == 40000


def test_a_doacao_direta_explica_o_que_volta_com_a_conta_certa():
    d, q = T["pj"]["direta"], T["enquadra"]["dedutiveis"]
    assert [x[0] for x in d["explica"]] == ["O que é", "Quanto a empresa recupera", "Até quanto pode doar", "O que a associação entrega"]
    assert set(re.findall(r"\{(\w+)\}", json.dumps(d["explica"]))) == {"doa", "ate", "volta", "fica", "pct", "ano", "cabe"}
    r = node('const l=a=>M.reparte(G,M.digita(base("pj"),"liquido",a)).direta;sai([l("1.000.000,00"),l("200.000,00")])')
    assert (r[0]["doar"], r[0]["voltaMax"]) == (16000, 5440) and "R$ 16.000,00" in q["conta"] and "R$ 5.440,00" in q["conta"] and "R$ 10.560,00" in q["conta"]
    assert round(r[1]["voltaMax"] / r[1]["doar"], 2) == 0.24 and "24%" in json.dumps(q["lados"], ensure_ascii=False)
    assert len(q["passos"]) == 5 and q["lados"][0]["nome"] != q["lados"][1]["nome"] and any("não publicou resposta" in f["norma"] for f in q["fontes"])
    assert "calExplica(r)" in CAL[CAL.index("function calNota(r)"):] and not re.search(r"—|–", json.dumps([d, q], ensure_ascii=False))
