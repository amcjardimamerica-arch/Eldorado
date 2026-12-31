"""R105 (titular, 28/12/2026): o destino de cada emenda na lei do orçamento, cada mudança de destino, o município e o processo de aprovação."""

import json
import re
import shutil
import subprocess
from functools import cache
from pathlib import Path

import pytest

from eldorado.base.painel import oscs as O
from eldorado.base.painel import oscs_emendas as X
from eldorado.base.painel import oscs_parlamentares as L

PAG = Path("eldorado/base/painel/pagina")


@cache
def tudo():
    return O.montar()


def emendas(esf):
    return [(int(k[-9:-5]), k, e) for k, v in tudo().items() if k.startswith("oscs_emendas_" + esf) for e in v["emendas"]]


def test_toda_emenda_do_estado_diz_o_destino_na_lei_e_cada_mudanca_a_portaria():
    v = emendas("e")
    assert {a for a, _, _ in v} >= set(range(2020, 2027)) and len(v) > 11000
    for _, k, e in v:
        atos = tudo()[k]["atos"]
        assert e.get("lei") and re.search(r"Lei|Portaria", atos[e["at0"]][0]), (k, e["n"])
        for data, ato, saiu, entrou, tipo in e.get("mu", []):
            assert re.fullmatch(r"\d{4}-\d\d-\d\d", data) and atos[ato][0].startswith("Portaria") and atos[ato][2].startswith("https://goias.gov.br/")
            assert saiu and entrou and tipo and set(tipo) <= {"destino", "valor", "objeto"}
    assert sum(any("destino" in m[4] for m in e.get("mu", [])) for a, _, e in v if a >= 2022) > 1800


def test_a_emenda_do_estado_e_da_uniao_paga_a_municipio_diz_qual():
    for esf in "ef":
        p = [x for _, _, e in emendas(esf) for x in e.get("pg", []) if x[3] == "m"]
        sem = [x for x in p if not (len(x) > 4 and x[4])]
        assert len(p) > 9000 and len(sem) < 0.01 * len(p), f"{esf}: {len(sem)} de {len(p)}"
    muns = set(O.grafia_dos_municipios().values())
    assert {x[4] for esf in "ef" for _, _, e in emendas(esf) for x in e.get("pg", []) if len(x) > 4 and x[4]} <= muns


def test_todo_pagamento_a_entidade_leva_a_uma_entidade_da_lista():
    """«indique 100% das emendas parlamentares que foram para OSCs»: nenhuma entidade paga fica como «outro destino»."""
    lista = {x[0] for x in tudo()["oscs_goias.json"]["linhas"]}
    nome = re.compile(r"\b(associa[cç]|apae|santa casa|caixa escolar|conselho escolar|cooperativa|instituto (?!federal|de previd)|obras sociais)", re.I)
    for esf in "efm":
        for _, _, e in emendas(esf):
            for x in e.get("pg", []):
                assert x[3] != "o" or x[2] in lista, x
                assert not (x[3] == "x" and nome.search(x[1])), x


def test_o_processo_e_as_etapas_aparecem_e_o_que_falta_e_dito():
    est = [e for a, _, e in emendas("e") if a >= 2022 and e.get("pg")]
    assert sum(bool(e.get("pr")) for e in est) > 0.75 * len(est)
    docs = [d for _, _, e in emendas("e") for x in e.get("pg", []) if len(x) > 12 for d in x[12]]
    assert len(docs) > 9000 and any(d.startswith("Plano de trabalho") for d in docs) and any(d.startswith("Parecer") for d in docs)
    for _, k, e in emendas("f"):
        for p in e.get("pl", []):
            assert p.get("n") and all(tudo()[k]["passos"][i] for _, i in p.get("h", []))
    assert sum(len(p.get("h", [])) for _, _, e in emendas("f") for p in e.get("pl", [])) > 40000


def test_nada_pessoal_no_banco_das_emendas():
    b = X.ler()
    assert set(b) == {"e", "f", "m"} and X.pessoal(b) == []
    assert X.pessoal({"e": {"anos": {"2026": [{"n": "1", "a": "Fulano, CPF 000.000.000-00"}]}}}) == ["e2026/1"]


def test_a_leitura_do_dia_completa_a_emenda_sem_repetir_pagamento():
    b = {"e": {"lido_em": "2026-12-29", "fonte": [], "atos": [["Lei", "2026-01-06", ""]],
               "anos": {"2026": [{"n": "7", "a": "Dep. Exemplo", "at0": 0, "lei": [["", "", "d", "", 100.0, ""]], "pg": [["2026-05-01", "Casa", "11222333000181", "o", "Goiânia", 60.0]]}]}}}
    r = {"tipo": "emenda", "esfera": "estadual", "chave": "e:2026:7", "ano": 2026, "autor": "Exemplo", "situacao": "pago", "mecanismo": "emenda estadual 7.1"}
    d = {"entidades": [{"cnpj": "11222333000181", "nome": "Casa", "municipio": "Goiânia", "recursos": [{**r, "chaves": ["e:2026:7"], "pago": 60.0}]}]}
    fora = {**r, "cnpj": "01067479000146", "credor": "MUNICIPIO DE ANAPOLIS", "pago": 40.0}
    c, n = X.completar(b, d, [fora])
    assert n == {"pagamentos": 1, "emendas": 0} and len(b["e"]["anos"]["2026"][0]["pg"]) == 1, "o que recebe não muda"
    assert c["e"]["anos"]["2026"][0]["pg"][1][1:6] == ["Municipio De Anapolis", "01067479000146", "m", "Anápolis", 40.0]
    assert X.completar(c, d, [fora])[1]["pagamentos"] == 0, "ler de novo não soma"
    nova = {**fora, "chave": "e:2027:5", "ano": 2027, "mecanismo": "emenda estadual 5"}
    c, n = X.completar(b, {}, [nova])
    assert n["emendas"] == 1 and c["e"]["anos"]["2027"][0]["n"] == "5", "a emenda do ano novo entra sozinha"


def test_o_que_o_dia_pagou_a_prefeitura_entra_no_parlamentar_uma_vez():
    novo = {"cnpj": "01067479000146", "credor": "MUNICIPIO DE ANAPOLIS", "chave": "e:2027:5", "ano": 2027, "esfera": "estadual", "tipo": "emenda",
            "mecanismo": "emenda estadual 5", "autor": "Dep. Exemplo", "pago": 100.0, "situacao": "pago", "valor": 100.0}
    v = L.novos_destinos([], [novo], Path("."))
    assert [(x["ano"], x["municipio"], x["pago"], x["tipo"]) for x in v] == [(2027, "Anápolis", 100.0, "prefeitura ou fundo municipal")]
    assert L.novos_destinos([{"a": 1}], [], Path(".")) == [{"a": 1}]


TELA = """
const fs=require("fs"); const caixa={dataset:{},innerHTML:"",addEventListener(){},scrollIntoView(){}}; let modal="";
globalThis.window=globalThis; globalThis.document={getElementById:i=>i==="oscs-caixa"?caixa:null,addEventListener(){},querySelector(){return null;}};
globalThis.fetch=async u=>({ok:true,json:async()=>JSON.parse(fs.readFileSync("ONDE/"+u.split("?")[0].replace("dados/",""),"utf8"))});
globalThis.abreModal=(a,b)=>{modal=a+b;};
for(const n of ["oscs.js","oscs-trilha.js","oscs-parlamentares.js","oscs-emendas.js"])(0,eval)(fs.readFileSync("PAGINA/"+n,"utf8"));
const zz=m=>new Promise(r=>setTimeout(r,m));
(async()=>{ window.desenhaOscs(); await zz(300); OscsUtil.vai("eme"); await zz(1500); const lista=caixa.innerHTML;
  OscsEmendas.abre("e2024/1000"); await zz(600); const est=modal; OscsEmendas.abre("f2023/202340370023"); await zz(900); const fed=modal;
  console.log(JSON.stringify({lista,est,fed,link:OscsEmendas.link({em:"e2024/1000"})})); process.exit(0);
})();
"""


@pytest.mark.skipif(not shutil.which("node"), reason="sem node")
def test_a_tela_mostra_a_lei_a_mudanca_o_processo_e_o_pagamento(tmp_path):
    for k, v in tudo().items():
        if k.startswith(("oscs_emendas", "oscs_goias")):
            (tmp_path / k).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    js = TELA.replace("ONDE", str(tmp_path)).replace("PAGINA", str(PAG))
    r = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60, check=True).stdout)
    assert "Emendas e processos" in r["lista"] and r["lista"].count("data-em=") > 20 and "com destino alterado" in r["lista"]
    for t in ("Destino que a lei deu", "Nerópolis", "Mudança de 14/11/2024", "Saiu", "Entrou", "Murilo Braga", "202400006120022", "Pagamentos", "Portaria nº 399/2024"):
        assert t in r["est"], t
    for t in ("Plano de trabalho aprovado", "Instrumento assinado", "proposta 44846/2023", "Abadiânia", "troca de destinatário não é publicada"):
        assert t in r["fed"], t
    assert "Ver o destino na lei e o processo" in r["link"]
    assert 'src="oscs-emendas.js"' in (PAG / "dashboard.html").read_text(encoding="utf-8")
