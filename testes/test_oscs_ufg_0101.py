"""R135 (titular, 01/01/2027): o plano da emenda do Estado que o SEI da UFG abre está no recurso a que pertence."""
import re
from pathlib import Path

import pytest

from eldorado.base.painel import oscs, oscs_processos

ARQUIVO = sorted(Path("verificacao/oscs").glob("planos-ufg-*.json"))[-1]


@pytest.fixture(scope="module")
def ps():
    return oscs_processos.processos(oscs.montar(), oscs_processos.ler()["pecas"])[0]


def test_o_plano_da_ufg_entra_no_recurso_certo(ps):
    com = {n: p for p in ps for n in p["pr"] if any("SEI da UFG" in x[2] for x in p["pd"])}
    assert com["202500005013542"]["cn"] == "00799205000189" and com["202500005013542"]["pz"][1] == "a"
    assert sum("SEI da UFG" in x[2] for p in ps for x in p["pd"]) >= 69              # nenhum plano achado fica sem recurso
    assert any("UFG" in m[0] for m in oscs_processos.ler()["motivos"])


def test_o_plano_de_uma_parte_nao_completa_a_emenda(ps):
    p = next(p for p in ps if "202500005013539" in p["pr"] and p["cn"] == "00799205000189")
    assert p["pz"][1] == "p" and {x[0] for x in p["pd"] if "SEI da UFG" in x[2]} == {"planoparte"}
    assert "planoparte:" in Path("eldorado/base/painel/pagina/oscs-processos.js").read_text(encoding="utf-8")


def test_o_arquivo_nao_tem_dado_pessoal():
    t = ARQUIVO.read_text(encoding="utf-8")
    assert not re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}|@|ag[êe]ncia|conta corrente", t, re.I)
