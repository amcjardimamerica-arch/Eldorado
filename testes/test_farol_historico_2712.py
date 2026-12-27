"""R101 (titular, 27/12/2026, 11h44: «permitindo a avaliação melhor do farol nas chances de conseguir ganhar os editais abertos»)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import casos as F
from eldorado.base.farol import gestao

TEXTO = Path("config/farol_gestao/historico.json").read_text(encoding="utf-8")
G = gestao.para_a_pagina()


def _chance(**e):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    ed = {"id": "X", "titulo": "Edital", "orgao": "", "fim": "2027-03-01", "objeto": "", "url": "https://exemplo.org/e.pdf", "tipo": "apoio", "classe": "apta", **e.get("e", {})}
    f = {"emenda": False, "esfera": "privada", "publica": False, "areas": [], "territorio": "todo o Brasil", "lido": True, "condicoes": [], "documentos": [], "leis": [], "historico": {"edicoes": []}, **e.get("f", {})}
    r = subprocess.run(["node", "testes/farol_gestao.cjs"], input=json.dumps({"G": G, "prm": F.para_a_pagina(), "hoje": "2026-12-27", "faz": [["c", "chance", {"e": ed, "f": f, "est": {}, "c": {"criterios": "Experiência | 40\nOrçamento | 60"}}]]}),
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)["c"]


def test_cada_referencia_diz_a_amostra_e_a_fonte():
    r = G["historico"]["referencias"]
    assert len(r) > 10 and "não a chance" in json.loads(TEXTO)["o_que_e"]
    for x in r:
        re.compile(x["quando"])
        assert 0 <= x["selecionados"] <= x["concorreram"] and x["concorreram"] and x["amostra"] and x["periodo"] and x["url"].startswith("https://"), x["id"]


def test_o_edital_parecido_da_a_nota_a_buscar_e_nunca_uma_porcentagem():
    f = {"esfera": "federal", "publica": True}
    c = _chance(e={"orgao": "Ministério do Meio Ambiente e Mudança do Clima"}, f=f)
    assert c["historico"]["nome"] == "Ministério do Meio Ambiente" and c["estimativa"] is None and c["precisa"] > 70 and "propostas passaram" in c["porque"]
    g = _chance(e={"orgao": "Secretaria de Estado da Cultura de Goiás", "titulo": "PNAB: Pontos de Cultura"}, f={"esfera": "estadual", "publica": True})
    assert g["historico"]["id"] == "go_pontos" and g["historico"]["menor_nota"] == 77 == g["precisa"]
    assert _chance(e={"orgao": "Agência federal qualquer"}, f=f)["historico"]["id"] == "fed_geral"


def test_sem_lista_parecida_nada_e_dito():
    c = _chance(e={"orgao": "Fundação Exemplo", "titulo": "Chamada"})
    assert c["historico"] is None and c["precisa"] == 70 and "não é conhecido" in c["porque"]
    assert _chance(e={"orgao": "Secretaria da Bahia", "titulo": "PNAB: Pontos de Cultura"}, f={"esfera": "estadual", "publica": True})["historico"] is None
