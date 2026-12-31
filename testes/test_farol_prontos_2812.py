"""R103 (titular, 28/12/2026: «Faça uma verificação no farol de opções de projetos para ficar pré-prontos para associações
pegarem»): a prateleira de projetos prontos, que não depende de edital aberto."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

G = gestao.para_a_pagina()
PRONTOS = G["prontos"]["projetos"]
MODELOS = {m["id"]: m for m in G["planos"]["modelos"]}
FONTES = {c["ficha"]: c for c in G["continuos"]["fontes"]}
JS = Path("eldorado/base/painel/pagina/farol-gestao.js").read_text(encoding="utf-8")
PERFIL = {"razao_social": "Associação de Teste", "municipio": "Goiânia", "representante": "Fulano", "areas": ["cultura"], "experiencias": [], "registros": {}}


def _prateleira(perfil):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    js = """const M=require("./eldorado/base/painel/pagina/farol-motor.js"),{G,p}=JSON.parse(require("fs").readFileSync(0,"utf8"));
      const P=M.prateleira({perfil:p,docs:{},projetos:[],casos:{}},G,"2026-12-28",null);process.stdout.write(JSON.stringify({P,A:P.map(x=>M.adotar(x,"p1"))}));"""
    r = subprocess.run(["node", "-e", js], input=json.dumps({"G": G, "p": perfil}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def test_cada_projeto_pronto_tem_fonte_que_vale_em_2027():
    fichas = {f["id"] for f in G["inscricoes"]}
    assert len(PRONTOS) >= 10 and len({p["modelo"] for p in PRONTOS}) == len(PRONTOS)
    for p in PRONTOS:
        c = FONTES[p["fonte"]]
        assert p["modelo"] in MODELOS and p["fonte"] in fichas and c["tipo"] == "dinheiro" and c["situacao"] != "por_edital", p
        assert p["para"] and p["exige"] and p["falta"], p                                        # a pessoa sabe se serve e o que falta antes de pegar
    assert len({MODELOS[p["modelo"]]["areas"][0] for p in PRONTOS}) >= 5                          # associações de tipos diferentes, não só a de bairro
    assert "lir_reciclagem" not in {p["fonte"] for p in PRONTOS} or "lir_reciclagem" in fichas


def test_nenhum_modelo_fica_fora_da_prateleira():
    P = _prateleira(PERFIL)["P"]
    # R115 (titular, 31/12/2026): entram os já feitos por associações, e a ordem é a de quantas entidades já receberam por projeto assim; a fonte segue em cada par
    todos = [*MODELOS, *(m["id"] for m in G["feitos"]["modelos"])]
    assert {x["id"] for x in P} == set(todos) and len(P) == len(todos)
    assert {x["id"]: x["fonte"] for x in P if x.get("fonte")} == {p["modelo"]: p["fonte"] for p in PRONTOS}
    n = [(x["casos"] or {"entidades": 0})["entidades"] for x in P]
    assert n == sorted(n, reverse=True) and n[0] >= 4


def test_o_projeto_pronto_nao_inventa_nada_e_diz_o_que_falta():
    r = _prateleira(PERFIL)
    for x, a in zip(r["P"], r["A"], strict=True):
        assert x["modo"] == "estreia" and "primeira edição" in a["diagnostico"] and "[completar:" in a["diagnostico"], x["id"]
        assert "só como exemplo" in x["projeto"]["_hipotese"] and not [k for k in a if k.startswith("_")], x["id"]
        assert all(a[k] for k in ("objetivo", "metas", "cronograma", "equipe", "orcamento", "monitoramento", "sustentabilidade")) and not a.get("respostas"), x["id"]
        assert "edital" not in " ".join(str(v) for v in a.values()).lower(), x["id"]
    com = _prateleira({**PERFIL, "experiencias": [{"id": "e1", "titulo": "Horta comunitária", "texto": "Horta comunitária da escola", "area": "meio_ambiente", "ano": "2025"}]})["P"]
    horta = next(x for x in com if x["id"] == "horta_da_vizinhanca")
    assert horta["modo"] == "com experiência" and "Horta comunitária" in horta["projeto"]["diagnostico"]


def test_pegar_o_projeto_nao_abre_edital():
    assert "function tProntos(" in JS and 'href="#editais/prontos"' in JS and '"prontos"' in JS
    pega = JS[JS.index("  pega:b=>{"):]
    pega = pega[: pega.index("},") + 2]
    assert "casos" not in pega and "F.abrir" not in pega and "M.adotar(" in pega and "pj.fonte=p.fonte" in pega
    t = Path("config/farol_gestao/prontos.json").read_text(encoding="utf-8")
    assert not re.search(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}|Jardim América|—|–", t)
