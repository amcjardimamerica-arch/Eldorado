"""24/12/2026 (titular: pesquisar sites, contatos, endereço e QSA das empresas com matriz em Goiás e aumentar a base do
Eldorado): o cadastro entra só acrescentando — o que já constava fica —, só com a matriz ativa em Goiás, e a empresa nova só no
lucro real (R61 (6) e R66). O repositório é público: nenhum contato de pessoa vem no arquivo."""
from __future__ import annotations

import json
import re
from pathlib import Path

from conftest import AGORA, ev

from eldorado.base.especial import pesquisa_empresas as P

PASTA = Path("verificacao/empresas")


def _rec(cnpj, **k):
    return {"cnpj": cnpj, "razao_social": "Empresa de Goiás S.A.", "uf": "GO", "municipio": "GOIANIA", "situacao": "ATIVA", "regime": "LUCRO REAL (2024)",
            "endereco": "Rua C-139, 10, Jardim América", "telefone": "(62) 3275-0200", "site": "https://empresa.com.br", "cnae_principal": "Comércio",
            "qsa": [{"nome": "FULANA DE TAL", "qualificacao": "Diretor"}], "fonte": "https://minhareceita.org/x", "pesquisado_em": "2026-12-24",
            "esg": {"classe": "ESG declarado", "resumo": "Tem instituto.", "prova": "https://empresa.com.br/esg", "instituto": "Instituto X",
                    "apoios": "Goyazes 2025: Festival X, em Goiânia"}, "porta": {"entrada": "Instituto X", "argumento": "Apoia o bairro."}, **k}


def _arquivo(tmp_path, *recs):
    arq = tmp_path / "cadastro-x.json"
    arq.write_text(json.dumps({"pesquisa": "teste", "empresas": list(recs)}), encoding="utf-8")
    return arq


def test_o_cadastro_so_acrescenta_e_nunca_apaga(tmp_path, bancos, diario, gravador):
    con = bancos["biblioteca"]
    ficha = json.dumps({"eldorado0": {"pontos_lista": 80}, "cadastro": {"telefone": "6230000000", "email": None}})
    gravador.aplicar([ev("empresa.registrada", cnpj="11222333000181", razao_social="Nome que já constava", uf="BR", site="https://ja.constava", ficha=ficha,
                         descoberta_por="importacao", descoberta_em=AGORA, atualizada_em=AGORA),
                      ev("empresa.perfil", cnpj="11222333000181", grupo_economico="Grupo que já constava", pagina_esg="não encontrado", pesquisado_em=AGORA)])
    r = P.importar_cadastro(_arquivo(tmp_path, _rec("11222333000181")), con, diario, "2026-12-24T12:00:00+00:00")
    rel = gravador.aplicar(diario.eventos())
    assert not rel.recusados, rel.recusados
    assert r["completadas"] == 1 and r["novas_no_cadastro"] == 0 and r["sites"] == 0 and r["perfis_completados"] == 1
    razao, uf, site, por, f = con.execute("SELECT razao_social, uf, site, descoberta_por, ficha FROM empresa WHERE cnpj = '11222333000181'").fetchone()
    f = json.loads(f)
    assert (razao, uf, site, por) == ("Nome que já constava", "GO", "https://ja.constava", "importacao")
    assert f["eldorado0"]["pontos_lista"] == 80 and f["cadastro"]["telefone"] == "6230000000"          # o que constava fica
    assert f["cadastro"]["endereco"].startswith("Rua C-139") and f["cadastro"]["qsa"][0]["nome"] == "FULANA DE TAL"
    g, esg, inst = con.execute("SELECT grupo_economico, pagina_esg, instituto_ou_fundacao FROM empresa_perfil WHERE cnpj = '11222333000181'").fetchone()
    assert (g, esg, inst) == ("Grupo que já constava", "https://empresa.com.br/esg", "Instituto X")


def test_so_matriz_ativa_em_goias_e_empresa_nova_so_no_lucro_real(tmp_path, bancos, diario, gravador):
    recs = [_rec("55444333000181"), _rec("66555444000101", regime="LUCRO PRESUMIDO (2024)"), _rec("77666555000101", uf="SP"),
            _rec("88777666000101", situacao="BAIXADA")]
    r = P.importar_cadastro(_arquivo(tmp_path, *recs), bancos["biblioteca"], diario, AGORA)
    assert r["novas_no_cadastro"] == 1 and r["fora_do_filtro_de_entrada"] == 1 and r["fora_de_goias"] == 2
    rel = gravador.aplicar(diario.eventos())
    assert not rel.recusados, rel.recusados
    assert [c for (c,) in bancos["biblioteca"].execute("SELECT cnpj FROM empresa")] == ["55444333000181"]
    atu, uf = bancos["biblioteca"].execute("SELECT atuacao_goias, sede_uf FROM empresa_perfil").fetchone()
    assert atu.startswith("COMPROVADA") and uf == "GO"


def test_o_cadastro_e_importado_uma_vez(tmp_path, bancos, diario, gravador):
    _arquivo(tmp_path, _rec("55444333000181"))
    assert len(P.importar_pasta(bancos["biblioteca"], diario, tmp_path)["importados"]) == 1
    gravador.aplicar(diario.eventos())
    _arquivo(tmp_path, _rec("55444333000181"))                                       # o arquivo segue no repositório: o relatório impede
    assert P.importar_pasta(bancos["biblioteca"], diario, tmp_path)["importados"] == []


def test_o_ranking_mostra_o_cadastro_da_ficha_sem_o_eldorado0(tmp_path, bancos, diario, gravador):
    from eldorado.base.painel.dados import _molde
    from eldorado.base.painel.ranking import montar
    P.importar_cadastro(_arquivo(tmp_path, _rec("55444333000181")), bancos["biblioteca"], diario, AGORA)
    gravador.aplicar(diario.eventos())
    e = montar(bancos["biblioteca"], _molde)["empresas"][0]
    assert e["cadastro"]["telefone"] == "(62) 3275-0200" and e["cadastro"]["qsa"] and e["via_de_entrada"] == "Instituto X"
    assert e["pontuacao"]["porque"]


def test_o_arquivo_publico_nao_traz_contato_de_pessoa_nem_cpf():
    for arq in [*PASTA.glob("cadastro-*.json"), *(PASTA / "importados").glob("cadastro-*[0-9].json")]:
        pac = json.loads(arq.read_text(encoding="utf-8"))
        assert pac["total"] == len(pac["empresas"]) == len({x["cnpj"] for x in pac["empresas"]})
        for x in pac["empresas"]:
            assert x["uf"] == "GO" and x["situacao"] == "ATIVA" and re.fullmatch(r"\d{14}", x["cnpj"]), x["cnpj"]
            assert all(set(q) <= {"nome", "qualificacao", "cnpj"} for q in x["qsa"]), x["cnpj"]
            assert not re.search(r"\*{3}\d|\bCPF\b", json.dumps(x, ensure_ascii=False)), x["cnpj"]
            assert "@" not in json.dumps({k: v for k, v in x.items() if k != "email"}, ensure_ascii=False), x["cnpj"]


def test_a_empresa_que_constava_em_outro_estado_passa_a_goias_e_guarda_a_sede_anterior(tmp_path, bancos, diario, gravador):
    con = bancos["biblioteca"]
    for cnpj, mun in (("11222333000181", "SAO PAULO"), ("55444333000181", "GOIANIA")):
        ficha = json.dumps({"cadastro": {"uf": "SP", "municipio": mun, "endereco": "Rua antiga, 1", "telefone": "(11) 5502-1200"}})
        gravador.aplicar([ev("empresa.registrada", cnpj=cnpj, razao_social="Empresa S.A.", uf="SP", municipio_ibge=mun, ficha=ficha,
                             descoberta_por="importacao", descoberta_em=AGORA, atualizada_em=AGORA)])
    recs = [_rec("11222333000181", telefone=None), _rec("55444333000181", telefone=None)]
    P.importar_cadastro(_arquivo(tmp_path, *recs), con, diario, AGORA)
    rel = gravador.aplicar(diario.eventos())
    assert not rel.recusados, rel.recusados
    achado = {c: (uf, m, json.loads(f)["cadastro"]) for c, uf, m, f in con.execute("SELECT cnpj, uf, municipio_ibge, ficha FROM empresa")}
    for uf, mun, cad in achado.values():
        assert uf == "GO" and mun == "GOIANIA" and cad["endereco"].startswith("Rua C-139") and cad["sede_anterior"]["endereco"] == "Rua antiga, 1"
    assert achado["11222333000181"][2]["telefone"] is None                    # o telefone era do outro município
    assert achado["55444333000181"][2]["telefone"] == "(11) 5502-1200"        # o mesmo município: o contato que constava fica
