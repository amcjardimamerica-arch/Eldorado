"""R120 (titular, 27 e 31/12/2026): o que a entidade declarou no plano de trabalho entregue à Prefeitura de Goiânia está na ficha e no processo."""
import json
import re

import pytest

from eldorado.base.painel import oscs, oscs_sei


@pytest.fixture(scope="module")
def saida():
    return oscs.montar()


BANCO = re.compile(r"(?i)dados banc[áa]rios|(?<!\w)(?:ag[êe]ncia|ag\.|ag:|conta corrente|c/c)[:.]{0,2}\s{0,2}(?:n\w?[º°.]{0,2})?\s{0,2}:?\s{0,2}\d[\d.]{2,}")


def test_plano_liga_pelo_numero_e_cnpj_ou_pela_emenda_e_nada_por_suposicao():
    ps = [{"cn": "11111111000111", "pr": {"2640000000011"}, "ems": [], "rec": []}, {"cn": "22222222000122", "pr": set(), "ems": ["m2026/7.19"], "rec": []}]
    x = {"d": "2026-08-01", "t": "Emenda Parlamentar Municipal"}
    d = {"planos": [{**x, "n": "1", "p": "26.4.000000001-1", "c": "11111111000111"},
                    {**x, "n": "2", "p": "26.4.000000009-9", "c": "22222222000122", "em": "07.19"},
                    {**x, "n": "3", "p": "26.4.000000001-1", "c": "33333333000133"},       # outra entidade no mesmo número: não liga
                    {**x, "n": "4", "p": "26.4.000000008-8"}]}                             # sem CNPJ e sem processo conhecido: fica assim
    assert {i: [p["n"] for p in v] for i, v in oscs_sei.ligar(ps, d).items()} == {0: ["1"], 1: ["2"]}


def test_presidente_do_documento_mais_novo_e_o_da_receita_a_conferir():
    novo = {"nome": "Maria da Silva Souza", "cargo": oscs_sei.SEM_CARGO, "data": "2026-08-01", "processo": "26.4.1"}
    r = oscs_sei.presidente({"nome": "MARIA SILVA SOUZA", "cargo": "Presidente", "origem": "Receita Federal", "data": "2020-01-01"}, novo)
    assert r["cargo"] == "Presidente" and "receita" not in r and r["ano"] == 2026
    assert oscs_sei.presidente({"nome": "João Lima", "origem": "Receita Federal", "data": "2020-01-01"}, novo)["receita"]["nome"] == "João Lima"
    velho = {"nome": "Ana", "origem": "documento da emenda", "data": "2026-09-01"}
    assert oscs_sei.presidente(velho, novo) == velho


def test_nada_do_que_havia_na_ficha_sai():
    e = [{"cnpj": "1" * 14, "declarado": {"documento": "Espelho", "processo": "a", "data": "2026-05-01", "telefones": ["(62) 3000-0001"], "endereco": "Rua 1"}}]
    oscs_sei.completar_fichas(e, {"contatos": {"1" * 14: {"telefones": ["(62) 98000-0002"], "documento": "Plano de trabalho", "processo": "b", "data": "2026-08-01"}}})
    assert e[0]["declarado"]["telefones"] == ["(62) 98000-0002", "(62) 3000-0001"]
    assert e[0]["declarado"]["endereco"] == "Rua 1" and e[0]["declarado"]["documento"] == "Plano de trabalho"


def test_o_arquivo_publico_nao_tem_dado_pessoal():
    d = oscs_sei.ler()
    t = json.dumps(d, ensure_ascii=False)
    assert d["documentos"] >= 3000 and len(d["contatos"]) > 300 and len(d["presidentes"]) > 300
    assert not re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", t) and not BANCO.search(t)
    for p in d["planos"]:
        assert set(p) <= {"n", "p", "d", "c", "em", "de", "v", "ob", "og", "pg", "t", "im"}
        assert not re.search(r"[\w.+-]+@[\w-]+\.\w|\bCPF\b[^.;]{0,20}\d{6}|\b\d{11}\b|\b(?:ag[êe]ncia|conta corrente)\b\W{0,3}\d{3}", p.get("ob") or "", re.I), p["n"]
    assert not [e for c in d["contatos"].values() for e in c.get("emails") or [] if re.search(r"gabinete|vereador|gov\.br|leg\.br", e)]


def test_os_planos_de_goiania_aparecem_na_ficha_e_na_conta(saida):
    f = saida["oscs_fichas.json"]
    assert sum(bool(x.get("planos_sei")) for x in f.values()) > 300 and sum(bool(x.get("declarado")) for x in f.values()) > 350
    com = sum(z.get("1a", 0) for _, e, z, _ in saida["oscs_processos.json"]["linhas"] if e == "municipal")
    assert com >= 1600
    assert any(m[0] == "Goiânia" for m in saida["oscs_processos.json"]["motivos"])
    assert not [c for c, x in f.items() if oscs_sei.CONTA.search(json.dumps(x, ensure_ascii=False))]
    for x in f.values():                                               # o nome de pessoa jurídica que carrega o CPF do dono sai sem ele
        assert not re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", json.dumps(x.get("planos_sei") or "", ensure_ascii=False))
