"""24/12/2026: a memória do Cérebro expirava lendo a tabela inteira a cada linha (0,12 s × até 22 mil por dia)."""
import sqlite3

from conftest import AGORA, ev


def _reg(ref, texto="passagem concluída"):
    return ev("memoria.registrada", tabela="execucao_passo", ref=ref, texto=texto, em=AGORA)


def _exp(ref):
    return ev("memoria.expirada", tabela="execucao_passo", ref=ref)


def _refs(cer):
    return sorted(r[0] for r in cer.execute("SELECT ref FROM memoria"))


def test_expira_so_a_linha_pedida_e_a_que_entrou_na_mesma_aplicacao(gravador, bancos):
    cer: sqlite3.Connection = bancos["cerebro"]
    assert not gravador.aplicar([_reg("a:1"), _reg("a:2"), _reg("a:2", "duplicada"), _reg("a:3")]).recusados
    r = gravador.aplicar([_exp("a:1"), _reg("b:1"), _exp("b:1"), _exp("a:2")])
    assert not r.recusados and _refs(cer) == ["a:3"]
    assert cer.execute("SELECT COUNT(*) FROM memoria WHERE memoria MATCH '\"duplicada\"'").fetchone()[0] == 0   # sai também da busca
    r = gravador.aplicar([_exp("a:1")])                           # a linha que já saiu é dispensada, como antes
    assert not r.recusados and r.dispensados == 1


def test_a_tabela_e_lida_uma_vez_por_aplicacao(gravador, bancos):
    cer: sqlite3.Connection = bancos["cerebro"]
    gravador.aplicar([_reg(f"x:{i}") for i in range(30)])
    sql: list[str] = []
    cer.set_trace_callback(sql.append)
    gravador.aplicar([e for i in range(30) for e in (_exp(f"x:{i}"), _exp(f"ausente:{i}"))])   # a linha ausente não refaz o índice
    cer.set_trace_callback(None)
    assert _refs(cer) == []
    assert sum(s.startswith("SELECT rowid, tabela, ref FROM memoria") for s in sql) == 1
    assert not any("DELETE FROM memoria WHERE tabela" in s for s in sql)
