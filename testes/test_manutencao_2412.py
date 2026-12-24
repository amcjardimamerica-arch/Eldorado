"""A manutenção preditiva de 24/12/2026: o que ainda não tinha quebrado, mas ia quebrar com o tamanho do histórico.

1. A leitura do histórico em fluxo (um dia de cada vez): a mesma ordem de antes, sem os 13 GB de memória.
2. A memória do Cérebro: a exclusão pelo índice e o vencimento de 30 dias num evento só.
3. A virada do ano: o edital de dezembro com a inscrição aberta em janeiro não é página do ano passado."""

import gzip
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from eldorado.banco.cerebro_db import esquema as cer
from eldorado.base.aprendizado.memoria import buscar, no_memorizar
from eldorado.base.nucleo import eventos as E
from eldorado.base.nucleo.eventos import Evento, EventoInvalido, OrigemPorArquivo, criar, ler


# ------------------------------------------------------------------------------------------- 1. a leitura em fluxo
def _id(dia: int, segundo: float, n: int = 0) -> str:
    t = datetime(2026, 11, dia, tzinfo=timezone.utc) + timedelta(seconds=segundo)
    return f"{int(t.timestamp() * 10**9):020d}-{n:06d}-{n:08x}"


def _gravar(arquivo: Path, ids: list[str], quem: str = "t") -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    linhas = b"".join(E._enc.encode(Evento(id=i, em=i, tipo="maquina.leitura", modulo=quem, dados={"em": i})) + b"\n" for i in ids)
    arquivo.write_bytes(gzip.compress(linhas) if arquivo.name.endswith(".gz") else linhas)


def _historico(raiz: Path) -> Path:
    """Três dias, com tudo o que o histórico real tem: a pasta permanente, a de operação (compactada) e a efêmera; o arquivo
    que atravessa a meia-noite; o relógio que volta alguns segundos na virada; o mesmo evento em dois arquivos; e um arquivo
    fora das pastas por dia."""
    sorteio, ev = random.Random(2412), raiz / "eventos"
    for dia in (1, 2, 3):
        for quem in ("um", "dois"):
            _gravar(ev / f"2026/11/{dia:02d}/{quem}.jsonl", [_id(dia, sorteio.uniform(0, 86399), n) for n in range(40)], quem)
        _gravar(raiz / f"operacao/2026/11/{dia:02d}/passos.jsonl.gz", [_id(dia, sorteio.uniform(0, 86399), n) for n in range(40)], "op")
        _gravar(raiz / f"dados/leitura_efemera/2026/11/{dia:02d}/leitura.jsonl", [_id(dia, sorteio.uniform(0, 86399), n) for n in range(9)], "ef")
    _gravar(ev / "2026/11/01/longo.jsonl", [_id(1, 86000), _id(1, 86399), _id(2, 5), _id(2, 90000), _id(3, 70000)], "longo")
    _gravar(ev / "2026/11/02/adiantado.jsonl", [_id(2, -20), _id(2, 5), _id(2, 6)], "adiantado")     # 23h59min40 do dia 1
    _gravar(ev / "solto.jsonl", [_id(1, 3), _id(3, 3)], "solto")
    return ev


def _ordem_antiga(pasta: Path) -> list[tuple[str, str]]:
    """A leitura de antes: tudo na memória, na ordem dos arquivos, e a ordenação (estável) pelo identificador."""
    arquivos = sorted(pasta.rglob("*.jsonl")) + sorted(E.pasta_efemera(pasta).rglob("*.jsonl")) + sorted(E.pasta_operacao(pasta).rglob("*.jsonl*"))
    evs = [E._dec.decode(linha) for a in arquivos for linha in E._conteudo(a).splitlines()]
    return [(e.id, e.modulo) for e in sorted(evs, key=lambda e: e.id)]


def test_a_leitura_em_fluxo_sai_na_mesma_ordem_de_antes(tmp_path):
    pasta = _historico(tmp_path)
    antiga = _ordem_antiga(pasta)
    lidos: dict[str, int] = {}
    assert [(e.id, e.modulo) for e in ler(pasta, lidos=lidos)] == antiga and len(antiga) > 300
    assert len(lidos) == 15 and all(Path(a).stat().st_size == t for a, t in lidos.items())      # cada arquivo lido uma vez
    # o arquivo já aplicado (mesmo tamanho) é pulado, e a ordem do resto não muda
    pular = {a: t for a, t in lidos.items() if a.endswith("um.jsonl")}
    assert [(e.id, e.modulo) for e in ler(pasta, pular=pular)] == [x for x in antiga if x[1] != "um"]


def test_a_leitura_guarda_so_um_dia_na_memoria(tmp_path, monkeypatch):
    """O histórico inteiro na memória eram 13 GB (8,9 milhões de eventos; o servidor tem 16 GB): sem a guarda dos bancos o
    sistema não conseguiria voltar. Nenhum arquivo de um dia é aberto antes de os eventos do dia anterior terem saído."""
    pasta = _historico(tmp_path)
    abertos: list[str] = []
    monkeypatch.setattr(E, "_conteudo", lambda a, _c=E._conteudo: (abertos.append(a.as_posix()), _c(a))[1])
    eventos = ler(pasta)
    assert not abertos                                                             # pedir a leitura não lê nada
    next(eventos)
    assert abertos and not [a for a in abertos if "/11/02/" in a or "/11/03/" in a]
    vistos = 1
    for e in eventos:
        vistos += 1
        if e.id >= _id(2, 3600):
            break
    assert [a for a in abertos if "/11/02/" in a] and not [a for a in abertos if "/11/03/" in a] and vistos > 100


def test_a_linha_corrompida_de_um_dia_seguinte_ainda_e_erro(tmp_path):
    pasta = _historico(tmp_path)
    with open(pasta / "2026/11/03/um.jsonl", "ab") as f:
        f.write(b'{"quebrado": \n')
    with pytest.raises(EventoInvalido, match="um.jsonl, linha 41"):
        list(ler(pasta))


def test_a_origem_do_recusado_e_achada_no_proprio_arquivo(tmp_path, monkeypatch):
    """De que arquivo veio cada evento, sem um registro por evento: só a faixa de cada arquivo. As faixas se cruzam (dois
    arquivos do mesmo dia); a resposta é conferida dentro do arquivo. Sem recusado, nenhum arquivo é aberto."""
    pasta = _historico(tmp_path)
    origem = OrigemPorArquivo()
    todos = list(ler(pasta, origem=origem))
    alvo = next(e for e in todos if e.modulo == "dois" and e.id > _id(2, 40000))
    dia = "2" if alvo.id < _id(3, 0) else "3"
    assert origem.arquivos_de({alvo.id}) == {str(pasta / f"2026/11/0{dia}/dois.jsonl")}
    assert origem.arquivos_de({_id(2, 5)}) == {str(pasta / "2026/11/01/longo.jsonl"), str(pasta / "2026/11/02/adiantado.jsonl")}
    compactado = next(e for e in todos if e.modulo == "op")
    assert origem.arquivos_de({compactado.id}) == {str(tmp_path / "operacao/2026/11/01/passos.jsonl.gz")}
    monkeypatch.setattr(E, "_conteudo", lambda a: pytest.fail(f"abriu {a} sem precisar"))
    assert origem.arquivos_de(set()) == set() and origem.arquivos_de({"99999999999999999999-000000-00000000"}) == set()


# ---------------------------------------------------------------------------------------- 2. a memória do Cérebro
def _memoria(con, n: int, em: str, tabela: str = "livro") -> None:
    con.executemany("INSERT INTO memoria(tabela, ref, texto, em) VALUES (?,?,?,?)", [(tabela, f"r{em[:10]}-{i}", f"edital de número {i}", em) for i in range(n)])


def test_apagar_uma_linha_da_memoria_usa_o_indice(bancos, gravador):
    """Cada exclusão varria a tabela de busca inteira (423 mil linhas, 0,13 s): 404 mil exclusões no histórico eram 15 horas de
    remontagem, e o passo do GitHub tem 4."""
    con = bancos["cerebro"]
    _memoria(con, 30, "2026-11-01T00:00:00+00:00")
    vistos: list[str] = []
    con.set_trace_callback(vistos.append)
    assert gravador.aplicar([criar("memoria.expirada", "aprendizado", {"tabela": "livro", "ref": "r2026-11-01-7"})]).ok
    con.set_trace_callback(None)
    assert con.execute("SELECT COUNT(*), SUM(ref='r2026-11-01-7') FROM memoria").fetchone()[:] == (29, 0)
    assert buscar(con, "número 8")[0] and not [x for x in buscar(con, "número 7")[0] if x["ref"] == "r2026-11-01-7"]   # saiu da busca
    procura = [s for s in vistos if "memoria" in s and s.lstrip().upper().startswith(("SELECT", "DELETE")) and "WHERE" in s]
    planos = [" ".join(r[3] for r in con.execute("EXPLAIN QUERY PLAN " + s)) for s in procura]
    assert planos and any("memoria_chave" in p for p in planos), planos
    assert not [p for p in planos if "SCAN memoria VIRTUAL TABLE INDEX 0:" in p and not p.endswith("0:=")], planos      # nada de varrer


def test_a_memoria_vencida_sai_num_evento_so(bancos, gravador, diario, tmp_path):
    """Eram de 2 a 28 mil eventos por dia (404 mil no histórico permanente), um para cada registro que passou dos 30 dias."""
    con, agora = bancos["cerebro"], datetime.now(timezone.utc)
    _memoria(con, 60, (agora - timedelta(days=40)).isoformat())
    _memoria(con, 5, (agora - timedelta(days=2)).isoformat())
    contexto = SimpleNamespace(diario=diario)
    assert no_memorizar([], {"dados": str(tmp_path)}, contexto)[0]["expirados"] == 60
    emitidos = [e for e in ler(tmp_path / "eventos") if e.tipo.startswith("memoria.")]
    assert [e.tipo for e in emitidos if e.tipo != "memoria.ponteiro"] == ["memoria.vencida"]
    assert not list((tmp_path / "eventos").rglob("*.jsonl")) or not [
        1 for a in (tmp_path / "eventos").rglob("*.jsonl") if b"memoria.vencida" in a.read_bytes()]       # telemetria: fora do histórico
    r = gravador.aplicar(emitidos)
    assert r.ok, r.recusados
    assert con.execute("SELECT COUNT(*) FROM memoria").fetchone()[0] == 5
    assert no_memorizar([], {"dados": str(tmp_path)}, contexto)[0]["expirados"] == 0                       # nada vencido: nada emitido
    assert len([e for e in ler(tmp_path / "eventos") if e.tipo == "memoria.vencida"]) == 1


def test_o_vencimento_nunca_alcanca_o_que_nao_e_temporario(bancos, gravador, monkeypatch):
    monkeypatch.setitem(E.CATALOGO, "memoria.vencida", (E.Alvo("cerebro", "alarme", "vencer", ("aberto_em",)),))
    r = gravador.aplicar([criar("memoria.vencida", "aprendizado", {"aberto_em": "2030-01-01T00:00:00+00:00"})])
    assert len(r.recusados) == 1 and "nada se apaga em alarme" in r.recusados[0][2]


def test_o_cerebro_da_versao_anterior_ganha_o_indice_sem_perder_nada(tmp_path):
    con = cer.abrir(tmp_path / "cerebro.db")
    _memoria(con, 3, "2026-12-20T00:00:00+00:00")
    con.execute("DROP INDEX memoria_chave")
    con.execute("PRAGMA user_version=13")
    con.close()
    con = cer.abrir(tmp_path / "cerebro.db")
    try:
        assert con.execute("PRAGMA user_version").fetchone()[0] == cer.VERSAO >= 14
        assert con.execute("SELECT tbl_name FROM sqlite_master WHERE name='memoria_chave'").fetchone()[0] == "memoria_content"
        assert con.execute("SELECT COUNT(*) FROM memoria").fetchone()[0] == 3 and buscar(con, "edital")[0]
        con.execute("INSERT INTO memoria(memoria) VALUES ('integrity-check')")                              # a busca continua íntegra
    finally:
        con.close()


# ------------------------------------------------------------------------------------------------ 3. a virada do ano
def test_a_virada_do_ano_nao_barra_o_edital_de_dezembro():
    """Em 1º de janeiro o Espião descartaria toda página com o ano anterior no endereço ou no título, sem data futura escrita
    (a maioria das páginas de edital só diz o prazo no PDF)."""
    from eldorado.motores.pilotos.pagina_passada import motivo

    def m(dia, titulo="Edital de apoio a projetos 2026", url="https://fundacao.org.br/edital-2026", datas=()):
        return motivo(titulo, url, list(datas), dia)
    for dia in (date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 31), date(2027, 4, 30)):
        assert m(dia) is None, dia
    assert m(date(2027, 5, 2)) and m(date(2027, 12, 24))                                        # passada a folga, é do ano passado
    assert m(date(2027, 1, 1), "Edital 2025", "https://fundacao.org.br/2025/edital")            # o de dois anos nunca volta
    assert m(date(2027, 1, 1), datas=["2025-10-01"])                                            # a página parada há mais de um ano segue fora
    assert m(date(2027, 1, 1), "Resultado final do edital 2026")                                # e o resultado também
