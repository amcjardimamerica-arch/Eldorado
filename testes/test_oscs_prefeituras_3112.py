"""R116: os termos das prefeituras e os projetos do Pronon, do Pronas e da Lei da Reciclagem entram na ficha da entidade com o plano que têm."""

import json
import re
from collections import Counter
from functools import cache
from pathlib import Path

from eldorado.base.painel import oscs, oscs_biblioteca, oscs_trilha

PASTA = Path("verificacao/oscs")


@cache
def lidos():
    return oscs._ler(PASTA, "termos-lidos")


def test_cada_termo_lido_tem_dono_ano_fonte_publica_e_nenhum_dado_pessoal():
    ins = lidos()["instrumentos"]
    assert sum(k.startswith("mun:") for k in ins) > 1000 and sum(not k.startswith("mun:") for k in ins) >= 28
    for k, x in ins.items():
        r = x["rec"]
        assert re.fullmatch(r"\d{14}", x["cn"]) and 2020 <= r["ano"] <= 2027 and r["fonte"].startswith("https://") and x["via"] and x["sel"][0] in oscs_trilha.SELECAO, k
    t = json.dumps(ins, ensure_ascii=False)
    assert not re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}|[\w.]+@[\w-]+\.\w|\bRG\b\s*n|conta corrente\s*n", t)


def test_o_termo_so_conta_como_dinheiro_recebido_quando_o_portal_mostra_o_repasse():
    sit = Counter(x["rec"]["situacao"] for x in lidos()["instrumentos"].values())
    assert set(sit) <= {"termo publicado", "empenhado", "pago", "aprovado", "assinado"} and sit["termo publicado"] > sit["pago"]


def test_o_termo_entra_na_ficha_uma_vez_e_nao_soma_de_novo_o_valor_que_ja_estava():
    rec = {"tipo": "prefeitura", "ano": 2025, "esfera": "municipal", "situacao": "pago", "fonte": "https://x", "especie": "convênio ou parceria"}
    d = {"entidades": [{"cnpj": "1", "recursos": [{**rec, "valor": 70, "mecanismo": "empenho"}]}]}
    t = {"instrumentos": {"mun:a-1:1/2025": {"cn": "1", "sel": ["nv", 0], "rec": {**rec, "valor": 70}}, "mun:a-2:2/2025": {"cn": "1", "sel": ["nv", 0], "rec": {**rec, "valor": 50}}}}
    for _ in range(2):
        oscs_trilha.incluir(d, t)
    rs = d["entidades"][0]["recursos"]
    assert [(r.get("inst"), bool(r.get("dup"))) for r in rs] == [(None, False), ("mun:a-1:1/2025", True), ("mun:a-2:2/2025", False)]


def test_os_projetos_de_incentivo_estao_na_biblioteca_com_itens_e_parecer():
    ps = [p for p in oscs_biblioteca.ler()["planos"] if p["id"].startswith("p")]
    ap = [p for p in ps if p.get("ap")]
    assert len(ap) >= 28 and all(p.get("mt") and p.get("it") and p.get("ju") for p in ap)
    assert all(abs(sum(i[4] for i in p["it"]) - p["v"][0]) < 2 for p in ap) and sum(bool(p.get("pa")) for p in ps if not p.get("ap")) >= 25
    assert not oscs_biblioteca.pessoal({"planos": ps})


def test_os_dois_caminhos_novos_estao_explicados():
    mods = {m["id"]: m for m in oscs_trilha.ler()["modalidades"]}
    assert all(mods[k]["base_legal"] and mods[k]["nao_confirmado"] for k in ("fed_pronon", "fed_reciclagem"))
