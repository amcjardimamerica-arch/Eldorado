"""24/12/2026: a remontagem dos bancos pela fotografia lia 2,9 GB de eventos de uma vez (mais de 13 GB de memória) e era
encerrada pelo sistema. A leitura aos poucos entrega os mesmos eventos, na mesma ordem, com poucos arquivos abertos."""
import gzip
import json

from eldorado.base.nucleo import eventos as E


def _linha(i):
    return json.dumps({"id": f"{i:06d}", "tipo": "medicao.registrada", "modulo": "t", "em": "2026-12-24T00:00:00+00:00", "dados": {}})


def _montar(tmp_path):
    ev, op = tmp_path / "eventos" / "2026" / "12", tmp_path / "operacao" / "2026" / "12"
    ev.mkdir(parents=True)
    op.mkdir(parents=True)
    for k in range(20):                                         # arquivos que se cruzam no tempo, um deles fora de ordem por dentro
        ids = [k * 10 + j * 3 for j in range(12)]
        (ev / f"a{k:02d}.jsonl").write_text("\n".join(map(_linha, [ids[0], *reversed(ids[1:])] if k == 4 else ids)) + "\n")
    (op / "t.jsonl.gz").write_bytes(gzip.compress("\n".join(map(_linha, range(1, 200, 7))).encode()))
    (op / "t.jsonl").write_text(_linha(999) + "\n")             # já tem a cópia .gz ao lado: não é lido
    (ev / "vazio.jsonl").write_text("")
    return tmp_path / "eventos"


def test_a_leitura_aos_poucos_e_igual_a_leitura_inteira(tmp_path):
    pasta = _montar(tmp_path)
    li, lp, oi, op = {}, {}, {}, {}
    inteira = [e.id for e in E.ler(pasta, pular={}, origem=oi, lidos=li)]
    poucos = [e.id for e in E.ler_para_aplicar(pasta, pular={}, origem=op, lidos=lp, limite=0)]
    assert poucos == inteira == sorted(inteira) and len(inteira) > 200
    assert lp == li and set(op) == set(oi)


def test_o_arquivo_ja_aplicado_e_pulado(tmp_path):
    pasta = _montar(tmp_path)
    ja = {str(a): a.stat().st_size for a in pasta.rglob("a0*.jsonl")}
    ids = [e.id for e in E.ler_para_aplicar(pasta, pular=ja, lidos={}, limite=0)]
    assert ids == [e.id for e in E.ler(pasta, pular=ja, lidos={})] and len(ids) < 200


def test_o_arquivo_so_e_aberto_quando_chega_a_vez(tmp_path):
    pasta = _montar(tmp_path)
    lidos: dict = {}
    leitura = E.ler_para_aplicar(pasta, lidos=lidos, limite=0)
    next(leitura)
    assert len(lidos) <= 3                                      # e não os 22 de uma vez
