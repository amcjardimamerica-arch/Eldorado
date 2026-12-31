"""R110 (titular, 31/12/2026): um processo por recurso, com as seis peças, e o que ainda falta de cada ano."""

import copy
import json
import re
from collections import Counter
from functools import cache
from pathlib import Path

from eldorado.base.painel import oscs as O
from eldorado.base.painel import oscs_processos as X

PAG = Path("eldorado/base/painel/pagina")


@cache
def tudo():
    return O.montar()


def recursos():
    return [(c, r) for c, f in tudo()["oscs_fichas.json"].items() for r in f.get("recursos") or []]


def test_todo_recurso_com_processo_desde_2020_diz_as_seis_pecas():
    v = [r for _, r in recursos() if r.get("pz")]
    assert len(v) > 8000 and all(re.fullmatch(r"[apfncs]{6}", r["pz"]) for r in v)
    pagos = [r for _, r in recursos() if r.get("situacao") == "pago" and (r.get("ano") or 0) >= 2020 and not r.get("dup") and X.AUTOMATICO not in (r.get("especie") or "")]
    assert pagos and all(r.get("pz") for r in pagos)


def test_a_conta_fecha_com_os_processos_e_nada_some():
    q = tudo()["oscs_processos.json"]
    ps, auto = X.processos(copy.deepcopy(tudo()), X.ler().get("pecas") or {})
    assert sum(z[2].get("total", 0) for z in q["linhas"]) == sum(p["aberto"] for p in ps) and sum(q["automaticos"].values()) == len(auto)
    assert sum(z[2].get("sem_processo", 0) for z in q["linhas"]) == sum(not p["aberto"] for p in ps)
    for _, _, c, _ in q["linhas"]:
        assert sum(c.get(g, 0) for g in ("completo", "parte", "falta", "andamento", "simples")) == c.get("total", 0)


def test_so_diz_que_tem_a_peca_que_tem():
    termos, planos, _ = X.bases(tudo())
    pecas = X.ler().get("pecas") or {}
    for p in X.processos(copy.deepcopy(tudo()), pecas)[0]:
        tem, pl = {x[0] for x in p["pd"]}, planos.get(p["inst"]) or {}
        if p["pz"][1] == "a":
            assert pl or tem & {"plano", "projeto"}
        if p["pz"][2] == "a":
            assert pl.get("pa") or "parecer" in tem
        if p["pz"][3] == "a":
            assert (termos.get(p["inst"]) or {}).get("u") or tem & {"termo", "extrato"}
        if p["pz"][4] == "a":
            assert p["pago"] > 0 or "pago" in p["sit"]


def test_o_mesmo_numero_de_processo_na_mesma_entidade_e_um_processo_so():
    fichas = {"1": {"recursos": [{"ano": 2025, "tipo": "emenda", "esfera": "estadual", "em": f"e2025/{n}", "processo": "2025.0000.1234.567", "situacao": "pago", "valor": 10} for n in (1, 2)]},
              "2": {"recursos": [{"ano": 2025, "tipo": "emenda", "esfera": "estadual", "em": "e2025/1", "processo": "2025.0000.1234.567", "situacao": "pago", "valor": 10}]}}
    ps, _ = X.agrupar(fichas, {}, {"e2025/1": {"n": "1"}, "e2025/2": {"n": "2"}})
    assert Counter(p["cn"] for p in ps) == {"1": 1, "2": 1} and next(p for p in ps if p["cn"] == "1")["pago"] == 20


def test_a_leitura_das_pecas_nao_leva_texto_nem_dado_pessoal_ao_site():
    lido = X.ler()
    assert lido.get("pecas") and lido.get("lido_em") and lido.get("motivos")
    t = json.dumps(lido["pecas"], ensure_ascii=False)
    assert not re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}|@|\bCPF\b|\bRG\b", t)
    for v in lido["pecas"].values():
        for tipo, data, onde, url in v:
            assert re.fullmatch(r"[a-z]+", tipo) and len(onde) < 120 and (not url or url.startswith("https://")) and (not data or re.fullmatch(r"\d{4}-\d\d-\d\d", data))


def test_a_tela_mostra_as_pecas_e_o_quadro_do_que_falta():
    js, os_, html = ((PAG / n).read_text(encoding="utf-8") for n in ("oscs-processos.js", "oscs.js", "dashboard.html"))
    assert "OscsProcessos.linha(r)" in os_ and "OscsProcessos.quadro()" in os_ and "O que já temos de cada processo, e o que falta" in js
    assert html.index('src="oscs.js') < html.index('src="oscs-processos.js')
    assert '"oscs-processos.js"' in Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")


def test_o_instrumento_da_lista_repetida_leva_o_plano_ao_processo():
    """R112: o valor é contado uma vez só, e o convênio entra no processo da emenda, no do mesmo valor ou, sem par, num processo próprio."""
    b = {"ano": 2024, "tipo": "emenda", "esfera": "federal", "situacao": "pago"}
    fichas = {"1": {"recursos": [{**b, "em": "f2024/7", "valor": 300}, {**b, "inst": "900001", "valor": 295, "dup": True},
                                 {**b, "mecanismo": "outra emenda", "valor": 80}, {**b, "inst": "900002", "valor": 80, "dup": True},
                                 {**b, "inst": "900003", "valor": 55, "dup": True}]}}
    ps, _ = X.agrupar(fichas, {}, {"f2024/7": {"n": "7", "pl": [{"cv": "900001"}]}})
    assert {p["inst"]: p["pago"] for p in ps} == {"900001": 300, "900002": 80, "900003": 0} and all(p["aberto"] for p in ps)


def test_todo_plano_lido_de_entidade_da_lista_esta_num_processo():
    _, planos, _ = X.bases(tudo())
    ps, _ = X.processos(copy.deepcopy(tudo()), X.ler().get("pecas") or {})
    tem = {p["inst"] for p in ps}
    citados = {r["inst"] for f in tudo()["oscs_fichas.json"].values() for r in f.get("recursos") or [] if r.get("inst") in planos and (r.get("ano") or 0) >= X.DESDE}
    assert citados and citados <= tem
