"""R138 (titular, 01/01/2027): os planos da segunda busca no SEI de Goiânia estão na ficha de quem os entregou, e o formulário em branco não conta."""
import json
import re
from pathlib import Path

import pytest

from eldorado.base.painel import oscs, oscs_processos, oscs_sei

ARQUIVO = sorted(Path("verificacao/oscs").glob("planos-goiania-*.json"))[-1]
NOVO = json.loads(ARQUIVO.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def saida():
    return oscs.montar()


def test_cada_plano_da_segunda_busca_entra_na_ficha_e_no_processo_da_entidade(saida):
    fichas = {c[:8]: f for c, f in saida["oscs_fichas.json"].items() if f.get("planos_sei")}
    falta = [z["p"] for z in NOVO["planos"] if not any(x["p"] == z["p"] for x in (fichas.get(z["c"][:8]) or {}).get("planos_sei") or [])]
    assert len(NOVO["planos"]) >= 147 and not falta
    ps = oscs_processos.processos(saida, oscs_processos.ler()["pecas"], oscs_sei.ler())[0]
    novo = {(re.sub(r"\D", "", z["p"]), z["c"][:8]) for z in NOVO["planos"]}
    com = [p for p in ps if any((n, p["cn"][:8]) in novo for n in p["pr"])]
    assert len(com) >= 20 and all(any("SEI da Prefeitura de Goiânia" in x[2] for x in p["pd"]) for p in com)   # o recurso com número tem o plano


def test_formulario_em_branco_e_plano_de_outra_entidade_ficam_de_fora():
    docs = {z["n"] for z in NOVO["planos"]}
    assert not docs & {"12507720", "12117355", "10180029", "10742055", "10078494", "12533814", "11629526", "12527542"}
    assert NOVO["sem_plano"] == 17 and NOVO["de_outra"] == 4


def test_a_segunda_busca_soma_e_nao_troca_o_que_havia():
    d = oscs_sei.ler()
    assert d["documentos"] >= 3190 and "17 processos" in oscs_sei.motivo(d)[0][1]
    assert d["presidentes"]["00886895000103"]["nome"] == "Wesley Rodrigues Magalhães"
    assert d["presidentes"]["15253686000108"]["nome"] == "Christiano Quinan"


def test_o_arquivo_nao_tem_dado_pessoal():
    t = ARQUIVO.read_text(encoding="utf-8")
    assert not re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}|ag[êe]ncia|conta corrente|\bRG\b|gabinete", t, re.I)
