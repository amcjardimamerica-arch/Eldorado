"""R102 (titular, 28/12/2026): «mapear onde cada parlamentar enviou emendas e para quais entidades»."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.painel import oscs as O
from eldorado.base.painel import oscs_parlamentares as L

PAGINA = Path("eldorado/base/painel/pagina")


def _e(**r):
    return {"cnpj": "11222333000181", "municipio": "Goiânia", "recursos": [{"tipo": "emenda", "situacao": "pago", "ano": 2021, "esfera": "municipal", "pago": 100.0, **r}]}


def _d(*es, destinos=()):
    return L.montar({"entidades": list(es)}, list(destinos))


def test_uma_grafia_so_para_cada_parlamentar_e_a_comissao_nao_se_parte():
    assert {L.nome(x) for x in ("Dep. Lucas do Vale", "Deputado Lucas do Vale", "LUCAS DO VALE", "Lucas do Vale")} == {"Lucas do Vale"}
    assert L.nome("Emenda da vereadora Aava Santiago") == "Aava Santiago" and L.nome("autor não informado na fonte") == L.SEM_NOME
    assert L.nomes("Aava Santiago; Fabrício Rosa") == ["Aava Santiago", "Fabrício Rosa"]
    assert len(L.nomes("Comissao de Desenvolvimento Econômico, Indústria e")) == 1
    p = _d(_e(autor="Lucas Vergilio"), {**_e(autor="Lucas Vergílio"), "cnpj": "2"})["linhas"]
    assert [x[0] for x in p] == ["Lucas Vergílio"] and len(p[0][2]) == 2


def test_o_mesmo_dinheiro_nao_conta_duas_vezes_e_pago_nao_se_soma_ao_indicado():
    e = _e(autor="Fulano")
    e["recursos"] += [{**e["recursos"][0], "dup": True}, {**e["recursos"][0], "pago": 0, "destinado": 70.0, "situacao": "indicado"}, {**e["recursos"][0], "situacao": "não acatada"}]
    assert _d(e)["linhas"][0][2] == [[2021, "m", "11222333000181", 0, 100, 70, 2, 0]]


def test_a_emenda_conjunta_vai_a_cada_um_marcada_sem_dividir():
    p = {x[0]: x[2][0] for x in _d(_e(autor="Fulano; Beltrano"))["linhas"]}
    assert set(p) == {"Fulano", "Beltrano"} and all(x[7] == 1 and x[4] == 100 for x in p.values())


def test_o_orgao_publico_fica_a_parte_e_nunca_vira_entidade():
    r = {"autor": "FULANO DE TAL", "esfera": "f", "ano": 2020, "municipio": "Goiânia", "tipo": "prefeitura", "quem": "MUNICIPIO DE GOIANIA", "pago": 500}
    d = _d(_e(autor="Fulano de Tal", esfera="federal"), destinos=[r])
    assert len(d["linhas"]) == 1 and d["linhas"][0][3] == [[2020, "f", 0, 0, 0, 500, 0]] and d["linhas"][0][2][0][4] == 100
    p = O.montar()
    pub = {x for x in p["oscs_parlamentares.json"]["quem"]}
    assert pub and not pub & {x[1] for x in p["oscs_goias.json"]["linhas"]}


def test_o_que_vem_do_onisciente_substitui_o_ano_lido_e_nao_soma(tmp_path):
    import gzip
    (tmp_path / L.PASTA).mkdir(parents=True)
    c = ["autor", "esfera", "ano", "municipio", "tipo", "quem", "pago"]
    for dia, v in (("2026-12-28", 10), ("2026-12-30", 25)):
        corpo = {"campos": c, "linhas": [["A", "f", 2020, "Goiânia", "prefeitura", "X", v]]}
        (tmp_path / L.PASTA / f"destinos-emendas-{dia}.json.gz").write_bytes(gzip.compress(json.dumps(corpo).encode()))
    assert [r["pago"] for r in L.ler(tmp_path)] == [25]


def test_os_anos_do_filtro_comecam_em_2020_e_a_linha_segue_com_cinco():
    g = O.montar()["oscs_goias.json"]
    assert g["filtro"][0] == 2020 and g["filtro"][-1] == g["anos"][-1] and len(g["anos"]) == 5


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_a_tela_soma_o_mesmo_que_as_fichas(tmp_path):
    for nome, v in O.montar().items():
        (tmp_path / nome).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    prova = tmp_path / "prova.js"
    prova.write_text(PROVA.replace("ONDE", str(tmp_path)).replace("PAGINA", str(PAGINA.resolve())), encoding="utf-8")
    r = subprocess.run(["node", str(prova)], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]


PROVA = r"""
const fs=require("fs"), ev={}, dv={}; const caixa={dataset:{},innerHTML:"",addEventListener:(n,f)=>ev[n]=f,scrollIntoView(){}};
let modal=""; global.window=global; global.document={getElementById:i=>i==="oscs-caixa"?caixa:null,addEventListener:(n,f)=>(dv[n]=dv[n]||[]).push(f)}; window.abreModal=(a,b)=>{modal=a+b;};
global.fetch=u=>Promise.resolve({ok:true,json:()=>Promise.resolve(JSON.parse(fs.readFileSync("ONDE/"+u.replace("dados/","").split("?")[0],"utf8")))});
for(const n of ["oscs.js","oscs-trilha.js","oscs-parlamentares.js"])(0,eval)(fs.readFileSync("PAGINA/"+n,"utf8"));
const espera=()=>new Promise(r=>setTimeout(r,300)), clica=d=>ev.click({target:{closest:()=>({dataset:d})}}), pl=d=>dv.click.forEach(f=>f({target:{closest:s=>/data-pl/.test(s)?{dataset:d}:null}})), diz=(c,m)=>{if(!c){console.log(m);process.exit(1);}}, lixo=/undefined|NaN|\[object|null/;
(async()=>{window.desenhaOscs(); await espera(); diz(/data-ano="2020"/.test(caixa.innerHTML),"o filtro de 2020"); clica({ano:"2020"}); diz(+caixa.innerHTML.match(/role="status">([\d.]+) entidade/)[1].replace(/\./g,"")>40,"2020 filtra"); clica({ano:"2020"});
  clica({cad:"par"}); await espera(); diz(/data-pl="/.test(caixa.innerHTML)&&!lixo.test(caixa.innerHTML),"a tela "+(caixa.innerHTML.match(/.{50}(undefined|NaN|null|\[object).{50}/)||[""])[0]);
  const L=JSON.parse(fs.readFileSync("ONDE/oscs_parlamentares.json","utf8"));
  for(let i=0;i<L.linhas.length;i++){modal="";pl({pl:String(i)});diz(modal.includes("Ano a ano")&&!lixo.test(modal),"parlamentar "+L.linhas[i][0]+(modal.match(/.{50}(undefined|NaN|null|\[object).{50}/)||[""])[0]);}
  const FI=JSON.parse(fs.readFileSync("ONDE/oscs_fichas.json","utf8")); let t=0; for(const c in FI)for(const r of FI[c].recursos||[])if(r.tipo==="emenda"&&!r.dup&&!(r.esfera!=="municipal"&&/goiania\.go\.gov\.br/.test(r.fonte))&&(!/[;,]/.test(r.autor||"")||/^comiss/i.test(r.autor)))t+=r.pago||0;
  const v=L.linhas.reduce((s,p)=>s+p[2].filter(x=>!x[7]).reduce((a,x)=>a+x[4],0),0); diz(Math.abs(v-t)<5e4,"soma "+v+" "+t);
  pl({plAno:"2020"}); diz(/em 2020/.test(caixa.innerHTML)&&/data-pl-ano="2020" aria-pressed="true"/.test(caixa.innerHTML),"o ano filtra"); pl({plEsf:"e"}); diz(/Nenhum parlamentar|data-pl="/.test(caixa.innerHTML),"a esfera filtra"); pl({plLimpa:"1"});
})();
"""


def test_o_municipio_com_e_sem_acento_e_um_so():
    from eldorado.base.painel import oscs as O
    ibge, d = set(O.grafia_dos_municipios().values()), O.montar()
    for nome in ("oscs_goias.json", "oscs_parlamentares.json"):
        m = [x for x in d[nome]["municipios"] if x not in (L.SEM_MUNICIPIO, O.FORA_DE_GOIAS)]  # R105: a entidade de outro estado que recebeu emenda para Goiás
        assert len({O._letras(x) for x in m}) == len(m) and set(m) <= ibge, sorted(set(m) - ibge)


def test_o_que_a_prefeitura_repassou_e_o_nome_a_conferir_nao_entram_no_total_do_parlamentar():
    """28/12/2026: a emenda do Estado ou da União que passou pela Prefeitura já está no que foi à Prefeitura; a ligação só pelo nome não é certa."""
    fonte = "https://www10.goiania.go.gov.br/transweb/Portal_Despesas.aspx"
    r = _d(_e(autor="Fulano", esfera="federal", fonte=fonte))["linhas"][0]
    assert r[2] == [[2021, "f", "11222333000181", 0, 100, 0, 1, 2]]
    r = _d({**_e(autor="Fulano", pago=0, destinado=70, situacao="indicado", conf=True), "nome": "Associação X"})["linhas"][0]
    assert not r[2] and r[3][0][5:] == [0, 70]
    assert O.historico({"recursos": [{"tipo": "emenda", "situacao": "indicado", "ano": 2020, "destinado": 5, "conf": True}]}) == []


def test_o_destinado_do_estado_sem_pagamento_na_fonte_nunca_aparece_como_pago():
    d = O.montar()
    p = d["oscs_parlamentares.json"]["linhas"]
    # 29/12/2026 (R105, que revoga a R102 neste ponto): o pagamento destes anos foi achado nos repasses do Estado; o que segue só destinado fica à parte
    for ano in (2020, 2021, 2024, 2025):
        banco = sum(x[5] for v in d.items() if v[0].startswith("oscs_emendas_e") for e in v[1]["emendas"] for x in e.get("pg", [])
                    if x[0][:4] == str(ano) and x[3] != "o" and not (len(x) > 9 and x[9]))
        assert 0 < sum(x[5] for q in p for x in q[3] if x[0] == ano and x[1] == "e") <= banco * 1.2, ano
        assert sum(x[6] for q in p for x in q[3] if x[0] == ano and x[1] == "e") > 2e7
    for f in d["oscs_fichas.json"].values():
        for r in f.get("recursos") or []:
            if r.get("tipo") == "emenda" and r["situacao"] == "indicado":
                assert not r.get("pago"), r


def test_nenhum_pagamento_da_base_antiga_ficou_para_tras():
    """O total recebido só sobe com a leitura nova: os números de 28/12/2026, antes dela, são o piso de cada esfera e ano."""
    from collections import Counter
    t = Counter()
    for x in O.montar()["oscs_goias.json"]["linhas"]:
        for ano, esf, emenda, v, _ in x[19]:
            if emenda:
                t[ano, esf] += v
    piso = {(2020, "f"): 32.2, (2022, "f"): 25.4, (2023, "f"): 27.8, (2024, "f"): 57.3, (2025, "f"): 109.8, (2024, "m"): 126.5, (2025, "m"): 129.5, (2023, "m"): 50, (2022, "m"): 25}
    assert not {k: t[k] for k, v in piso.items() if t[k] < v * 1e6}


def test_o_termo_da_saude_feito_com_emenda_e_a_mesma_emenda():
    from eldorado.base.painel.oscs_trilha import _termo_da_emenda
    em = {"tipo": "emenda", "esfera": "estadual", "situacao": "indicado", "ano": 2025}
    a, b = {**em, "destinado": 100.0, "fonte": "anexo"}, {**em, "valor": 100.0, "fonte": "https://goias.gov.br/saude/convenios-concedidos/", "inst": "ses:1"}
    c = {**b, "inst": "ses:2"}
    assert _termo_da_emenda({"recursos": [a, b, c]}) and b["dup"] and "dup" not in c and a["inst"] == "ses:1"
