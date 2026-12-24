"""A manutenção preditiva de 24/12/2026: o que ainda não tinha quebrado, mas ia quebrar com o tamanho do histórico ou com o calendário.

1. A origem de cada evento sem um registro por evento (com o histórico de um ano, só ela passaria da memória do servidor).
2. O vencimento de 30 dias da memória do Cérebro num evento só, com a data do corte.
3. A virada do ano: o edital de dezembro com a inscrição aberta em janeiro não é página do ano passado; o endereço que leva o ano
   acompanha o calendário.
4. A certidão contestada pela prova: numa remontagem, 3.934 contestações caíam na certidão de outro livro.
5. O que a Biblioteca guarda de um livro se acha pelo livro: sem o índice, cada geração do site lia 351 mil linhas por livro.
6. A medição da Sala lê os dois bancos inteiros uma vez por hora (não a cada mapa) e só refaz o mapa quando um arquivo muda.
7. A implantação espera o que está em andamento, não o que nem começou: pedida, a coleta não começa motor novo.
8. A criação recusada porque a chave já é de outro livro fica um ciclo à vista e é encerrada: não é relida em toda partida.
9. A avaliação da decisão do Comandante vai à mesma decisão em qualquer banco (R62), com uma leitura só dos achados e das missões.
10. O fechamento apaga o mesmo alarme em qualquer banco (R62), e a remontagem não acende alarmes antigos na Sala: o registro que
    nunca vai caber é encerrado, com um aviso só.
11. Os 246 municípios de Goiás numa busca só, com a mesma resposta.
12. O ciclo que cai volta em seguida: o vigia chamado na hora, o limite de cada bloco, a guarda de reserva e as bibliotecas que
    instalam juntas.
13. O teste com data fixa que vai vencer quebra 45 dias antes, no ensaio de toda semana, e não no portão da produção.
14. O histórico só cresce com o que é novo: o endereço novo de cada site, e a regra, o módulo e o fluxo que mudaram.
15. Os botões da titular: o texto de fora nunca vira comando, e a gravação que não chegou aparece como falha.
16. A passagem sem o rastreador de memória, que gastava 2,7 vezes o processador de cada etapa."""

import gzip
import json
import random
import re
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import livro

import eldorado.banco.biblioteca.esquema as bib
import eldorado.banco.cerebro_db.esquema as cer
from eldorado.base.aprendizado.memoria import no_memorizar
from eldorado.base.cartorio import auditoria, historia
from eldorado.base.cerebro import mapa_arquivos
from eldorado.base.nucleo import correcoes
from eldorado.base.nucleo import eventos as E
from eldorado.base.nucleo.eventos import Evento, OrigemPorArquivo, criar, ler
from eldorado.base.nucleo.gravador import Gravador


# --------------------------------------------------------------------------------- 1. a origem de cada evento
def _id(dia: int, segundo: float, n: int = 0) -> str:
    t = datetime(2026, 11, dia, tzinfo=timezone.utc) + timedelta(seconds=segundo)
    return f"{int(t.timestamp() * 10**9):020d}-{n:06d}-{n:08x}"


def _gravar(arquivo: Path, ids: list[str], quem: str = "t") -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    linhas = b"".join(E._enc.encode(Evento(id=i, em=i, tipo="maquina.leitura", modulo=quem, dados={"em": i})) + b"\n" for i in ids)
    arquivo.write_bytes(gzip.compress(linhas) if arquivo.name.endswith(".gz") else linhas)


@pytest.mark.parametrize("limite", [0, E.LIMITE_LEITURA_INTEIRA])
def test_a_origem_do_recusado_e_achada_no_proprio_arquivo(tmp_path, monkeypatch, limite):
    """De que arquivo veio cada evento: só a faixa de identificadores de cada arquivo (eram 8,9 milhões de registros, 1,7 GB). As
    faixas se cruzam — arquivos do mesmo dia, e um que atravessa a meia-noite —; a resposta é conferida dentro do arquivo. Sem
    recusado, nenhum arquivo é aberto. Vale nas duas leituras: a inteira e a aos poucos."""
    sorteio, ev = random.Random(2412), tmp_path / "eventos"
    for dia in (1, 2, 3):
        for quem in ("um", "dois"):
            _gravar(ev / f"2026/11/{dia:02d}/{quem}.jsonl", sorted(_id(dia, sorteio.uniform(0, 86399), n) for n in range(40)), quem)
        _gravar(tmp_path / f"operacao/2026/11/{dia:02d}/passos.jsonl.gz", sorted(_id(dia, sorteio.uniform(0, 86399), n) for n in range(40)), "op")
    _gravar(ev / "2026/11/01/longo.jsonl", [_id(1, 86000), _id(2, 5), _id(3, 70000)], "longo")
    _gravar(ev / "2026/11/02/outro.jsonl", [_id(2, 5), _id(2, 6)], "outro")                          # o mesmo evento em dois arquivos
    origem = OrigemPorArquivo()
    todos = list(E.ler_para_aplicar(ev, origem=origem, limite=limite))
    assert len(todos) == 365
    alvo = next(e for e in todos if e.modulo == "dois" and _id(2, 40000) < e.id < _id(3, 0))
    assert origem.arquivos_de({alvo.id}) == {str(ev / "2026/11/02/dois.jsonl")}
    assert origem.arquivos_de({_id(2, 5)}) == {str(ev / "2026/11/01/longo.jsonl"), str(ev / "2026/11/02/outro.jsonl")}
    assert origem.arquivos_de({next(e for e in todos if e.modulo == "op").id}) == {str(tmp_path / "operacao/2026/11/01/passos.jsonl.gz")}
    monkeypatch.setattr(Path, "read_bytes", lambda a: pytest.fail(f"abriu {a} sem precisar"))
    assert origem.arquivos_de(set()) == set() and origem.arquivos_de({"99999999999999999999-000000-00000000"}) == set()


# ---------------------------------------------------------------------------------------- 2. a memória do Cérebro
def _memoria(con, n: int, em: str, tabela: str = "livro") -> None:
    con.executemany("INSERT INTO memoria(tabela, ref, texto, em) VALUES (?,?,?,?)", [(tabela, f"r{em[:10]}-{i}", f"edital de número {i}", em) for i in range(n)])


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


def test_depois_do_vencimento_a_exclusao_antiga_nao_leva_a_linha_nova(bancos, gravador):
    """A remontagem aplica juntos os vencimentos de antes (um por linha, pelo número dela) e os de agora (por data). O número da
    linha que venceu volta a ser usado pela seguinte: sem refazer o índice, a exclusão antiga levaria o registro novo."""
    con, velho, novo = bancos["cerebro"], "2026-11-01T00:00:00+00:00", "2026-12-20T00:00:00+00:00"
    registrar = lambda ref, em: criar("memoria.registrada", "aprendizado", {"tabela": "livro", "ref": ref, "texto": f"edital {ref}", "em": em})  # noqa: E731
    r = gravador.aplicar([registrar("a", velho), registrar("b", velho), criar("memoria.expirada", "aprendizado", {"tabela": "livro", "ref": "a"}),
                          criar("memoria.vencida", "aprendizado", {"em": "2026-12-01T00:00:00+00:00"}), registrar("c", novo),
                          criar("memoria.expirada", "aprendizado", {"tabela": "livro", "ref": "b"})])
    assert not r.recusados and r.dispensados == 1                                          # a linha «b» já tinha vencido
    assert [x for (x,) in con.execute("SELECT ref FROM memoria")] == ["c"]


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


def test_o_endereco_que_leva_o_ano_acompanha_a_virada():
    from eldorado.motores.canal.motor import enderecos_do_ano as e
    pnab = "https://goias.gov.br/cultura/pnab/edital-2026-pnab/"
    assert e(pnab, date(2026, 12, 31)) == [pnab]
    assert e(pnab, date(2027, 1, 1)) == [pnab.replace("2026", "2027"), pnab]
    assert e(pnab, date(2028, 3, 1)) == [pnab.replace("2026", "2028"), pnab.replace("2026", "2027"), pnab]
    assert e("https://www.gov.br/funarte/editais/{hoje:%Y}", date(2027, 1, 1)) == ["https://www.gov.br/funarte/editais/2027", "https://www.gov.br/funarte/editais/2026"]
    assert e("https://congresso.leg.br/loa/{hoje+365:%Y}", date(2027, 1, 2)) == ["https://congresso.leg.br/loa/2028", "https://congresso.leg.br/loa/2027"]
    assert e("https://x.gov.br/chamamentos-publicos-2026-lei-13-019-14/", date(2027, 1, 1))[0] == "https://x.gov.br/chamamentos-publicos-2027-lei-13-019-14/"
    # sem ano no caminho, com a data inteira ou com o ano só na consulta: o próprio endereço
    for u, lido in (("https://x.org/editais/", "https://x.org/editais/"), ("https://x.org/d/{hoje:%Y-%m-%d}", "https://x.org/d/2027-01-01"),
                    ("https://x.org/lista.asp?ano={hoje:%Y}", "https://x.org/lista.asp?ano=2027")):
        assert e(u, date(2027, 1, 1)) == [lido]


@pytest.fixture
def site_do_ano():
    """Um site com a página de 2026; a de 2027 ainda não existe, até ser publicada."""
    from servidor_local import criar_servidor

    def pagina(ano, extra=""):
        return (f"<html><head><title>Editais {ano}</title></head><body><main><h1>Editais {ano}</h1><p>{'Chamamento público para organizações. ' * 5}</p>"
                f'<a href="/arquivos/edital-1-{ano}.pdf">Edital de chamamento público nº 1/{ano} para organizações da sociedade civil</a>{extra}</main></body></html>').encode()
    html = "text/html; charset=utf-8"
    rotas = {"/editais-2026/": (200, pagina(2026), html)}
    srv, est = criar_servidor(rotas)
    yield f"http://127.0.0.1:{est.porta}", rotas, est, pagina
    srv.shutdown()


def _motor_do_ano(tmp_path, monkeypatch, base, hoje, alvo=False):
    import eldorado.motores.canal.motor as mm
    monkeypatch.setattr(mm, "hoje_local", lambda: hoje)
    rota = (f'[[alvo]]\nid = "a1"\nnome = "Edital do ano"\nenderecos = ["{base}/editais-{{hoje:%Y}}/"]\n' if alvo else
            f'[[fonte]]\nnome = "Editais 2026"\nurl = "{base}/editais-2026/"\ntipo = "pagina"\n')
    texto = ('[motor]\nid = "m-ano"\nnome = "Motor do ano"\ncategoria = "Portais"\nfinalidade = "teste"\n' + rota +
             '[acesso]\ndegraus = ["api"]\ntentativas = 1\nintervalo_s = 0\n[leitura]\ndocumentos = false\n[canivete]\nligado = false\nsubpaginas = false\nponte_br = false\n'
             + ('' if alvo else '[lexico]\ntermos = ["edital"]\n'))
    (tmp_path / "m-ano.toml").write_text(texto, encoding="utf-8")
    m = mm.MotorCanal(tmp_path / "m-ano.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.escada.intervalo_padrao = 0
    return m


def test_na_virada_o_motor_le_a_pagina_de_2026_ate_a_de_2027_existir(site_do_ano, tmp_path, monkeypatch):
    base, rotas, est, pagina = site_do_ano
    m = _motor_do_ano(tmp_path, monkeypatch, base, date(2027, 1, 2))
    assert [a.link_divulgacao for a in m.buscar(None)] == [f"{base}/arquivos/edital-1-2026.pdf"]        # a de 2027 é 404: lê a de 2026
    assert [r for r in m.relatorio if "a página do ano novo ainda não existe" in r] and not [r for r in m.relatorio if "não lida" in r]
    assert m.estado._fonte("Editais 2026").get("situacao") != "erro"                                       # nada de falha na Sala
    rotas["/editais-2027/"] = (200, "<html><head><title>Página não encontrada</title></head><body>o endereço mudou, veja o menu do site para achar</body></html>".encode(), "text/html")
    m = _motor_do_ano(tmp_path, monkeypatch, base, date(2027, 1, 3))
    m.estado.gravar_assinatura("Editais 2026", "", "2027-01-01")                                          # (o 200 com «não encontrada» não engana)
    m._descobrir(m.cfg.fonte[0])
    assert m.endereco_lido.endswith("/editais-2026/")
    rotas["/editais-2027/"] = (200, pagina(2027), "text/html; charset=utf-8")                             # publicada: passa a ser ela
    pistas = m._descobrir(m.cfg.fonte[0])
    assert m.endereco_lido.endswith("/editais-2027/") and [p.link for p in pistas] == [f"{base}/arquivos/edital-1-2027.pdf"]


def test_o_alvo_entrega_o_endereco_lido_e_nunca_o_modelo(site_do_ano, tmp_path, monkeypatch):
    """O alvo da LOA entregou em 29/10 um livro com o link «…/loa/{hoje+365:%Y}» (o modelo, sem a data): o link abria em erro."""
    base, _, _, _ = site_do_ano
    m = _motor_do_ano(tmp_path, monkeypatch, base, date(2026, 12, 24), alvo=True)
    links = [a.link_divulgacao for a in m.buscar(None)]
    assert links == [f"{base}/editais-2026/"]


# --------------------------------------------------------------------- 4. a certidão contestada pela prova (R62)
def _certidao(livro_id: str, item: str, valor: str, **extra) -> Evento:
    return criar("certidao.gravada", "teste", {"livro_id": livro_id, "item": item, "valor": valor, "fase": "certificacao", "situacao": "comprovado",
                                               "em": "2026-11-24T10:00:00+00:00", "pagina": 1, "trecho": f"trecho de {valor}"} | extra)


def _livro(lid: str) -> Evento:
    em = "2026-11-24T09:00:00+00:00"
    return criar("livro.criado", "teste", {"id": lid, "missao": "editais", "chave": lid, "titulo": f"edital {lid}", "situacao": "em trabalho",
                                           "criado_em": em, "atualizado_em": em})


def _bancos(pasta: Path) -> dict:
    pasta.mkdir(parents=True, exist_ok=True)
    livros = bib.abrir(pasta / "biblioteca.db")
    return {"biblioteca": livros, "especial": livros, "cerebro": cer.abrir(pasta / "cerebro.db")}


def _situacoes(b: dict) -> dict:
    return {(r[0], r[1]): r[2] for r in b["biblioteca"].execute("SELECT livro_id, valor, situacao FROM certidao")}


def test_a_contestacao_vai_a_mesma_certidao_em_qualquer_banco(tmp_path):
    """A certidão contestada na produção é a linha 2; numa remontagem em que uma certidão anterior não entrou, a linha 2 é de outro
    livro. A contestação leva a prova: cai na certidão certa, e nenhuma outra é tocada."""
    livros = [_livro("L1"), _livro("L2")]
    a, errada, c = _certidao("L1", "Objeto", "projetos culturais"), _certidao("L1", "Resultado", "maio de 1990"), _certidao("L2", "Objeto", "hortas")
    producao = _bancos(tmp_path / "producao")
    Gravador(producao).aplicar([*livros, a, errada, c])
    contesta = criar("certidao.contestada", "auditoria", correcoes.identidade_da_certidao(producao["biblioteca"], 2) | {"situacao": "contestado"})
    assert contesta.dados["livro_id"] == "L1" and contesta.dados["id"] == 2
    for nome, ordem in (("igual", [a, errada, c]), ("outra ordem", [c, a, errada]), ("sem a primeira", [errada, c])):
        b = _bancos(tmp_path / nome)
        rel = Gravador(b).aplicar([*livros, *ordem, contesta])
        assert not rel.recusados, rel.recusados
        assert {k for k, v in _situacoes(b).items() if v == "contestado"} == {("L1", "maio de 1990")}, nome
    b = _bancos(tmp_path / "sem a contestada")
    assert not Gravador(b).aplicar([*livros, a, c, contesta]).recusados
    assert set(_situacoes(b).values()) == {"comprovado"}                    # a certidão não está aqui: ninguém paga por ela


def test_a_auditoria_contesta_com_a_prova(tmp_path):
    b = _bancos(tmp_path / "b")
    Gravador(b).aplicar([_livro("L1"), _certidao("L1", "Objeto", "projetos culturais"), _certidao("L1", "Resultado", "maio de 1990")])
    res = list(auditoria.auditar(b["biblioteca"], date(2026, 11, 24)))
    diario = E.Diario(tmp_path / "ev")
    auditoria.aplicar(res, diario)
    emitidos = [e.dados for e in diario.eventos() if e.tipo == "certidao.contestada"]
    assert [d["livro_id"] for d in emitidos] == ["L1"] and all(len(d["prova"]) == 24 and d["situacao"] == "contestado" for d in emitidos)


def test_nenhum_lugar_contesta_a_certidao_so_pelo_numero():
    """Uma emissão nova só com o número da linha volta a tocar a certidão de outro livro numa remontagem (R62)."""
    import ast

    achadas = 0
    for arq in sorted(Path("eldorado").rglob("*.py")):
        for no in ast.walk(ast.parse(arq.read_text(encoding="utf-8"))):
            if isinstance(no, ast.Call) and getattr(no.func, "attr", "") == "emitir" and no.args and getattr(no.args[0], "value", None) == "certidao.contestada":
                achadas += 1
                chaves = {getattr(k, "value", None) for d in ast.walk(no) if isinstance(d, ast.Dict) for k in d.keys}
                assert "id" not in chaves, f"{arq}:{no.lineno} contesta pelo número: use identidade_da_certidao"
    assert achadas >= 4


def test_a_contestacao_antiga_recebe_a_prova_na_producao_e_nunca_a_de_outro_livro(tmp_path, monkeypatch):
    """As contestações antigas só têm o número. Na produção, o número diz a certidão e a ficha gravada em seguida diz o livro: a
    tradução só vale quando os dois concordam. A que não confere fica à vista (`sem_prova`) e não vira prova de outro livro."""
    producao = _bancos(tmp_path / "producao")
    eventos = [_livro("L1"), _livro("L2"), _certidao("L1", "Objeto", "projetos culturais"), _certidao("L1", "Resultado", "maio de 1990"),
               _certidao("L2", "Objeto", "hortas")]
    Gravador(producao).aplicar(eventos)
    pasta = tmp_path / "eventos" / "2026" / "11" / "24"
    pasta.mkdir(parents=True)
    linha = lambda i, tipo, dados: json.dumps({"id": i, "tipo": tipo, "modulo": "auditoria", "em": "2026-11-24T10:00:00+00:00", "dados": dados})  # noqa: E731
    (pasta / "x.jsonl").write_text("\n".join([
        linha("c1", "certidao.contestada", {"id": 2, "situacao": "contestado"}), linha("d1", "livro.decupado", {"livro_id": "L1"}),
        linha("c2", "certidao.contestada", {"id": 3, "situacao": "contestado"}), linha("d2", "livro.decupado", {"livro_id": "L1"}),
        linha("c3", "certidao.contestada", {"id": 99, "situacao": "contestado"}), linha("d3", "livro.decupado", {"livro_id": "L2"})]) + "\n", encoding="utf-8")
    tabela = tmp_path / "correcoes" / "contestacoes.json"
    ontem = datetime(2026, 11, 24, 12, tzinfo=timezone.utc)
    r = correcoes.gerar_contestacoes(tmp_path / "producao" / "biblioteca.db", tmp_path / "eventos", caminho=tabela, agora=ontem)
    assert (r["eventos"], r["sem_prova"], r["concluida_em"]) == (1, 2, None)
    monkeypatch.setattr(correcoes, "CONTESTACOES", tabela)
    b = _bancos(tmp_path / "remontagem")                                     # aqui a linha 2 é a certidão do livro L2
    antiga = Evento(id="c1", em="2026-11-24T10:00:00+00:00", tipo="certidao.contestada", modulo="auditoria", dados={"id": 2, "situacao": "contestado"})
    assert not Gravador(b).aplicar([eventos[0], eventos[1], eventos[3], eventos[4], antiga]).recusados
    assert _situacoes(b) == {("L1", "maio de 1990"): "contestado", ("L2", "hortas"): "comprovado"}
    sem_prova = Evento(id="c2", em="2026-11-24T10:00:00+00:00", tipo="certidao.contestada", modulo="auditoria", dados={"id": 2, "situacao": "contestado"})
    assert not Gravador(b).aplicar([sem_prova]).recusados                     # a produção não soube dizer de quem é: aqui ninguém paga por ela
    assert _situacoes(b)[("L2", "hortas")] == "comprovado"
    depois = correcoes.gerar_contestacoes(tmp_path / "producao" / "biblioteca.db", tmp_path / "eventos", caminho=tabela, agora=ontem + timedelta(days=2))
    assert depois["novos"] == 0 and depois["concluida_em"]                    # conclui sozinha: daí em diante não lê mais nada


# ------------------------------------------------------------------------- 5. a história do livro pelo índice
def test_tudo_o_que_e_do_livro_se_acha_pelo_livro(tmp_path):
    """A página de cada livro reúne 11 tabelas. Em quatro delas (os relatórios, os vereditos, as notas da rede e as empresas) a
    leitura por livro percorria a tabela inteira: 157 dos 206 s de cada geração do site, com 3.898 livros. Tabela nova na história
    do livro nasce com o índice."""
    con = bib.abrir(tmp_path / "b.db")
    inteiras = [tabela for tabela, _, _ in historia.TABELAS.values()
                if any(str(r[3]).startswith("SCAN") for r in con.execute(f"EXPLAIN QUERY PLAN SELECT * FROM {tabela} WHERE livro_id IN ('a', 'b')"))]
    assert not inteiras, f"lidas inteiras a cada livro: {inteiras}"


# ------------------------------------------------------------------------- 6. a medição da Sala sem reler tudo
def test_o_banco_inteiro_e_lido_uma_vez_por_hora_e_a_sala_diz_quando(tmp_path, monkeypatch):
    """A conferência da integridade lê os 2,9 GB dos dois bancos: era metade do tempo de cada medição do mapa (e do nó da passagem).
    A leitura íntegra vale por uma hora, com a hora à vista (R20); o banco corrompido fica vermelho e é lido de novo toda vez."""
    monkeypatch.setattr(mapa_arquivos, "_INTEGRIDADE", {})
    arquivo, lidas = tmp_path / "b.db", []
    con = bib.abrir(arquivo)
    con.executemany("INSERT INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?, 'x', '2026-12-24')", [(f"{n:06d}" + "x" * 90,) for n in range(3000)])
    con.commit()
    con.set_trace_callback(lambda sql: lidas.append(sql) if "quick_check" in sql else None)
    hora = mapa_arquivos._integridade(arquivo, con)
    assert hora and mapa_arquivos._integridade(arquivo, con) == hora and len(lidas) == 1
    quando, _ = mapa_arquivos._INTEGRIDADE[str(arquivo.resolve())]
    mapa_arquivos._INTEGRIDADE[str(arquivo.resolve())] = (quando - mapa_arquivos.INTEGRIDADE_A_CADA_S, hora)
    assert mapa_arquivos._integridade(arquivo, con) and len(lidas) == 2      # passou uma hora: lê de novo
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    con.close()
    pagina = 4096
    with arquivo.open("r+b") as f:                                          # o disco estraga páginas do meio do arquivo
        for n in range(arquivo.stat().st_size // pagina // 2, arquivo.stat().st_size // pagina):
            f.seek(n * pagina)
            f.write(b"\xff" * pagina)
    mapa_arquivos._INTEGRIDADE.clear()
    import sqlite3
    ruim = sqlite3.connect(arquivo)
    assert mapa_arquivos._integridade(arquivo, ruim) is None and mapa_arquivos._integridade(arquivo, ruim) is None
    assert not mapa_arquivos._INTEGRIDADE                                    # a leitura ruim não fica guardada


def test_o_mapa_so_e_refeito_quando_um_arquivo_do_sistema_muda(monkeypatch):
    """A Sala remontava o mapa (a árvore de 700 arquivos) duas vezes a cada medição. E quem recebe o mapa anota nele a medição:
    a anotação de um não aparece no mapa do outro."""
    lidos = {Path(p).relative_to(mapa_arquivos.RAIZ).as_posix() for p in mapa_arquivos._de_onde_sai()}
    assert not {n["id"] for n in mapa_arquivos.montar()["nos"] if n["existe"] and not n["id"].startswith("dados/")} - lidos
    datas, vezes = {"a.py": 1}, []
    monkeypatch.setattr(mapa_arquivos, "_MAPA", {})
    monkeypatch.setattr(mapa_arquivos, "_de_onde_sai", lambda: dict(datas))
    monkeypatch.setattr(mapa_arquivos, "_montar", lambda: vezes.append(1) or {"nos": [{"id": "a.py"}], "arestas": []})
    mapa_arquivos.montar()["nos"][0]["m"] = "medido"
    assert mapa_arquivos.montar()["nos"] == [{"id": "a.py"}] and len(vezes) == 1
    datas["a.py"] = 2
    mapa_arquivos.montar()
    assert len(vezes) == 2


# ------------------------------------------------------------------------- 7. a implantação e a coleta do dia
def test_com_a_implantacao_pedida_nenhum_motor_novo_comeca(bancos, diario, tmp_path, monkeypatch):
    """R09: a implantação aguarda o que está em andamento, até 45 min. Na coleta do dia a passagem continuava começando motores, não
    terminava nesse tempo e se perdia inteira (53 min em 24/12). O motor que está rodando termina e é gravado; os que faltam não são
    «adiados pelo governador» (sem alarme) e o alarme de adiamento deles não se fecha, porque não rodaram."""
    from eldorado.base.cerebro import regencia
    from eldorado.base.cerebro.governador import Governador, Leitura
    from eldorado.base.nucleo.contratos import Achado
    from eldorado.base.nucleo.registro import Registro
    rodaram, fechados = [], []

    class Motor:
        def __init__(self, mid):
            self.id = mid

        def buscar(self, plano):
            rodaram.append(self.id)
            regencia.IMPLANTACAO_PEDIDA.set()                               # o pedido chega com este motor rodando
            time.sleep(0.2)
            return [Achado(id=f"{self.id}-1", motor=self.id, titulo="Edital", link_divulgacao=f"https://x/{self.id}", encontrado_em="2026-12-24", dados={})]
    registro = Registro()
    for i in range(4):
        registro._modulos[f"m{i}"] = Motor(f"m{i}")
    monkeypatch.setattr(regencia, "carregar_registro", lambda _: registro)
    monkeypatch.setattr(regencia, "_governador", lambda *_: SimpleNamespace(
        paralelismo=lambda *_: 1, paralelismo_maximo=2, pode_iniciar=lambda _: True, aprender_custo=lambda *_: None, motivo=lambda: "", ler=lambda: Leitura(.2, .3, .4)))
    monkeypatch.setattr(regencia, "_fechar_adiamentos", lambda _d, motores, _di: fechados.append(motores))
    plano = {"passagem": "p", "motores": [{"modulo": f"m{i}", "janela_inicio": "", "janela_fim": "", "motivo": "teste"} for i in range(4)]}
    try:
        achados = regencia.no_acionar([{"plano": plano}], {"dados": str(tmp_path / "dados")}, SimpleNamespace(diario=diario, execucao=None))
    finally:
        regencia.IMPLANTACAO_PEDIDA.clear()
    assert rodaram == ["m0"] and [a["id"] for a in achados] == ["m0-1"] and fechados == [{"m0"}]
    emitidos = [e.tipo for e in ler(diario.pasta)]
    assert emitidos.count("achado.entregue") == 1 and emitidos.count("motor.execucao") == 1 and "alarme.aberto" not in emitidos
    ciclo = Path("eldorado/base/nucleo/comandos.py").read_text(encoding="utf-8")
    assert "import IMPLANTACAO_PEDIDA as implantar" in ciclo and Governador  # o ciclo e a coleta veem o mesmo pedido


# --------------------------------------------------------------------------------- 8. a recusa que nunca muda
def test_a_chave_que_ja_e_de_outro_livro_fica_um_ciclo_a_vista_e_e_encerrada(tmp_path, monkeypatch):
    """A criação de 09/11 («Prêmio Nacional de Inovação», chave de um livro excluído em 22/10) era relida e recusada em toda
    partida até 24/12, e o alarme reabria a cada vez: um livro por oportunidade (R22), a recusa não tem o que esperar."""
    from eldorado.base.nucleo import gravador as G
    from eldorado.base.nucleo.eventos import Diario, MarcaAplicados

    b, pasta = bib.abrir(tmp_path / "biblioteca.db"), tmp_path / "eventos"
    bancos = {"biblioteca": b, "especial": b, "cerebro": cer.abrir(tmp_path / "cerebro.db")}
    d = Diario(pasta, "um")
    for lid in ("L-dono", "L-repetido"):
        d.emitir("livro.criado", "t", livro(id=lid, chave="k").dados)

    def partida():
        m = MarcaAplicados(tmp_path, bancos)
        r = Gravador(bancos).aplicar(ler(pasta, pular=m.ja, origem=m.origem, lidos=m.lidos))
        m.gravar(r.recusados)
        abertos = bancos["cerebro"].execute("SELECT COUNT(*) FROM alarme WHERE fechado_em IS NULL").fetchone()[0]
        return len(r.recusados), r.dispensados, abertos, len(m.lidos)
    assert partida() == (1, 0, 1, 1) and partida() == (1, 0, 1, 1)                 # no mesmo ciclo: recusada, com um alarme só
    monkeypatch.setattr(G, "datetime", SimpleNamespace(fromisoformat=datetime.fromisoformat,
                                                       now=lambda tz: datetime.now(tz) + timedelta(hours=G.RECUSA_DEFINITIVA_H, minutes=1)))
    assert partida() == (0, 1, 0, 1)                                               # o ciclo seguinte: encerrada, e o alarme apaga
    assert partida() == (0, 0, 0, 0)                                               # e o arquivo dela não é mais relido
    assert [x[0] for x in b.execute("SELECT id FROM livro")] == ["L-dono"]


# --------------------------------------------------------------------------------- 9. a decisão pela assinatura
def test_a_avaliacao_vai_a_mesma_decisao_em_qualquer_banco(tmp_path):
    """O número da linha só vale num banco: na remontagem de 24/12, um terço das avaliações de dezembro caía numa decisão da etapa
    certa e nenhuma das de 18/12 em diante achava a sua. O Comandante aprendia com a recompensa de outra decisão (R62)."""
    from eldorado.base.aprendizado.avaliar import avaliar
    em = (datetime.now(timezone.utc) - timedelta(hours=30)).replace(microsecond=0)
    decisoes = [criar("comandante.decidiu", "t", {"em": (em + timedelta(seconds=i)).isoformat(), "etapa": "espiao", "acao": "voar a família",
                                                  "alvo": f"familia-{i}", "motivo": "t"}) for i in range(4)]
    missoes = [criar("espiao.missao", "t", {"em": (em + timedelta(minutes=5)).isoformat(), "familia": f"familia-{i}", "consulta": "x",
                                            "achados": 0}) for i in range(4)]

    def montar(nome: str, ordem: list):
        (tmp_path / nome).mkdir()
        b = bib.abrir(tmp_path / nome / "biblioteca.db")
        bancos = {"biblioteca": b, "especial": b, "cerebro": cer.abrir(tmp_path / nome / "cerebro.db")}
        assert Gravador(bancos).aplicar([*ordem, *missoes]).ok
        return bancos
    producao, outro = montar("producao", decisoes), montar("outro", decisoes[:0:-1])        # o outro: noutra ordem e sem a primeira
    emitidos: list[Evento] = []
    diario = SimpleNamespace(emitir=lambda tipo, modulo, dados: emitidos.append(criar(tipo, modulo, dados)))
    assert avaliar(tmp_path / "producao", diario)["avaliadas"] == 4
    alvo = "SELECT alvo, resultado, recompensa FROM comandante_decisao WHERE avaliada_em IS NOT NULL ORDER BY alvo"
    r = Gravador(producao).aplicar(emitidos)
    assert r.ok and not r.dispensados and len(producao["cerebro"].execute(alvo).fetchall()) == 4
    r = Gravador(outro).aplicar(emitidos)
    assert r.ok and r.dispensados == 1                                              # a que este banco não tem: dispensada, sem alarme
    assert outro["cerebro"].execute(alvo).fetchall() == producao["cerebro"].execute(alvo).fetchall()[1:]
    # a avaliação antiga (só o número) não toca nenhuma decisão numa remontagem: a decisão fica por avaliar, e é avaliada pela prova
    refeito = montar("refeito", decisoes)
    r = Gravador(refeito).aplicar([criar("comandante.avaliada", "t", {"id": 1, "resultado": "de outra", "recompensa": 1.0, "avaliada_em": "x"})])
    assert r.ok and r.dispensados == 1 and not refeito["cerebro"].execute(alvo).fetchall()


def test_a_avaliacao_le_os_achados_e_as_missoes_uma_vez_so(tmp_path, monkeypatch):
    """24/12: 30 s em toda passagem, uma busca no banco para cada uma das 20 mil decisões do mês."""
    import sqlite3

    from eldorado.base.aprendizado import avaliar as A
    b = bib.abrir(tmp_path / "biblioteca.db")
    c = cer.abrir(tmp_path / "cerebro.db")
    em = datetime.now(timezone.utc) - timedelta(days=3)
    for i in range(60):
        quando, avaliada = (em + timedelta(minutes=i)).isoformat(), em.isoformat() if i % 2 else None
        c.execute("INSERT INTO comandante_decisao(em, etapa, acao, motivo, alvo, avaliada_em, recompensa) VALUES (?, 'espiao', 'voar', 't', ?, ?, ?)",
                  (quando, f"f{i % 7}", avaliada, 1.0 if i % 2 else None))
        c.execute("INSERT INTO espiao_missao(em, familia, consulta, achados) VALUES (?, ?, 'x', 2)", ((em + timedelta(minutes=i, seconds=9)).isoformat(), f"f{i % 7}"))
    b.commit()
    c.commit()
    consultas: list[str] = []
    abrir = sqlite3.connect

    def espiar(*a, **k):
        con = abrir(*a, **k)
        con.set_trace_callback(consultas.append)
        return con
    monkeypatch.setattr(A.sqlite3, "connect", espiar)
    r = A.avaliar(tmp_path, SimpleNamespace(emitir=lambda *a: None))
    assert r["avaliadas"] == 30 and r["reavaliadas"] == 30
    assert sum("FROM achado" in q for q in consultas) == 2 and sum("FROM espiao_missao" in q for q in consultas) == 1


# --------------------------------------------------------------------------------- 10. o alarme pela assinatura
def test_o_fechamento_apaga_o_mesmo_alarme_em_qualquer_banco(tmp_path):
    """24/12 (R62): o fechamento apontava para o número da linha; na remontagem, cerca de 2 mil alarmes já resolvidos ficavam
    acesos na Sala, e outros, vivos, eram apagados no lugar deles."""
    from eldorado.base.nucleo import alarmes

    def montar(nome: str, avisos: list[tuple[str, str]]):
        (tmp_path / nome).mkdir()
        b = bib.abrir(tmp_path / nome / "biblioteca.db")
        bancos = {"biblioteca": b, "especial": b, "cerebro": cer.abrir(tmp_path / nome / "cerebro.db")}
        assert Gravador(bancos).aplicar([criar("alarme.aberto", m, {"gravidade": "alta", "modulo": m, "mensagem": t, "aberto_em": "2026-12-24T01:00:00+00:00"})
                                         for m, t in avisos]).ok
        return bancos

    def acesos(bancos) -> list[str]:
        return [r[0] for r in bancos["cerebro"].execute("SELECT mensagem FROM alarme WHERE fechado_em IS NULL ORDER BY mensagem")]
    avisos = [("dou", "caiu"), ("dou", "adiado"), ("espiao", "caiu")]
    producao, outro = montar("producao", avisos), montar("outro", [("gravador", "evento recusado"), *avisos])      # os números não batem
    emitidos: list[Evento] = []
    diario = SimpleNamespace(emitir=lambda tipo, modulo, dados: emitidos.append(criar(tipo, modulo, dados)))
    assert alarmes.fechar(diario, "revisao", producao["cerebro"], [2]) == 1
    for bancos in (producao, outro):
        r = Gravador(bancos).aplicar(emitidos)
        assert r.ok and not r.dispensados
    assert acesos(producao) == ["caiu", "caiu"] and acesos(outro) == ["caiu", "caiu", "evento recusado"]


def test_a_remontagem_nao_acende_alarmes_antigos_na_sala(tmp_path, monkeypatch):
    """Os fechamentos de antes de 24/12 só têm o número. Na remontagem (sem a marca dos arquivos aplicados), os alarmes abertos até o
    último deles são fechados; os que vieram depois, com a assinatura, ficam como estavam. Fora dela, nada muda."""
    import typer

    from eldorado.base.nucleo import comandos
    from eldorado.base.nucleo.eventos import Diario
    pasta, dados = tmp_path / "eventos", tmp_path / "dados"
    dados.mkdir()
    monkeypatch.setattr(comandos, "_cfg", lambda _c: (None, dados, pasta))
    d = Diario(pasta, "t")
    for hora, texto in (("01", "antigo A"), ("02", "antigo B"), ("23", "vivo")):
        d.emitir("alarme.aberto", "t", {"gravidade": "alta", "modulo": "t", "mensagem": texto, "aberto_em": f"2026-12-20T{hora}:00:00+00:00"})
    d.emitir("alarme.fechado", "t", {"id": 77, "fechado_em": "2026-12-20T05:00:00+00:00"})           # o número de outro banco

    def aplicar():
        with pytest.raises(typer.Exit) as fim:
            comandos.aplicar(None)
        con = cer.abrir(dados / "cerebro.db")
        try:
            return fim.value.exit_code, [r[0] for r in con.execute("SELECT mensagem FROM alarme WHERE fechado_em IS NULL")]
        finally:
            con.close()
    assert aplicar() == (0, ["vivo"])
    outro = Diario(pasta, "outro")
    outro.emitir("alarme.aberto", "t", {"gravidade": "alta", "modulo": "t", "mensagem": "novo", "aberto_em": "2026-12-21T00:00:00+00:00"})
    outro.emitir("alarme.fechado", "t", {"id": 78, "fechado_em": "2026-12-22T00:00:00+00:00"})
    assert aplicar() == (0, ["vivo", "novo"])                                                       # não é remontagem: nada se apaga


def test_a_remontagem_encerra_o_que_nunca_vai_caber_e_avisa_uma_vez_so(tmp_path, monkeypatch):
    """24/12 (R62): refeitos os bancos, 5.701 eventos antigos não cabiam neles (a certidão contestada só pelo número da linha, o
    achado que não está no histórico): 2.564 alarmes na Sala, e os arquivos deles relidos em toda partida. O que só esperava um
    arquivo lido depois é aplicado no fim; o antigo que não cabe é encerrado, com um aviso só. O recente, que ainda pode caber, e o
    que o programa não sabe gravar seguem recusados, cada um com o seu alarme."""
    import typer

    from eldorado.base.cerebro.revisao_alarmes import revisar
    from eldorado.base.nucleo import comandos
    pasta, dados = tmp_path / "eventos", tmp_path / "dados"
    dados.mkdir()
    monkeypatch.setattr(comandos, "_cfg", lambda _c: (None, dados, pasta))
    velho, agora = "2026-11-24T10:00:00+00:00", datetime.now(timezone.utc).isoformat()

    def gravar(arquivo: str, em: str, *eventos: tuple[str, dict]) -> None:
        linhas = [E._enc.encode(Evento(id=f"{arquivo[-7:-6]}{n}", em=em, tipo=tipo, modulo="t", dados=d)) for n, (tipo, d) in enumerate(eventos)]
        (pasta / arquivo).parent.mkdir(parents=True, exist_ok=True)
        (pasta / arquivo).write_bytes(b"\n".join(linhas) + b"\n")
    sha = "a" * 64
    gravar("2026/11/24/a.jsonl", velho, ("livro.criado", _livro("L1").dados), ("certidao.gravada", _certidao("L1", "Objeto", "hortas", documento_sha256=sha).dados),
           *[("certidao.contestada", {"id": n, "situacao": "contestado"}) for n in (901, 902)], ("livro.vinculado", {"achado_id": "nunca-gravado", "livro_id": "L1"}))
    gravar("2026/11/24/b.jsonl", velho, ("documento.registrado", {"sha256": sha, "url": "https://orgao.go.gov.br/edital.pdf", "obtido_em": velho}),
           ("documento.registrado", {"sha256": "b" * 64, "obtido_em": velho, "coluna_que_nao_existe": 1}))
    gravar("2026/12/24/c.jsonl", agora, ("livro.vinculado", {"achado_id": "ainda-nao-chegou", "livro_id": "L1"}))

    def aplicar() -> tuple[int, list[tuple[str, str]], set[str]]:
        with pytest.raises(typer.Exit) as fim:
            comandos.aplicar(None)
        con = cer.abrir(dados / "cerebro.db")
        try:
            marcados = {Path(a).name for a in json.loads((dados / "aplicados.json").read_text(encoding="utf-8"))["arquivos"]}
            return fim.value.exit_code, [tuple(r) for r in con.execute("SELECT modulo, mensagem FROM alarme WHERE fechado_em IS NULL ORDER BY modulo")], marcados
        finally:
            con.close()
    codigo, acesos, marcados = aplicar()
    assert codigo == 1 and [m for m, _ in acesos] == ["gravador", "gravador", "remontagem"]
    assert any("ainda-nao-chegou" in x for _, x in acesos) and any("coluna_que_nao_existe" in x for _, x in acesos)
    assert "3 registro(s) antigo(s)" in acesos[2][1] and "2 certidao.contestada, 1 livro.vinculado" in acesos[2][1]
    livros = bib.abrir(dados / "biblioteca.db")
    assert livros.execute("SELECT COUNT(*) FROM certidao c JOIN documento d ON d.id = c.documento_id WHERE d.sha256 = ?", (sha,)).fetchone()[0] == 1
    livros.close()
    assert marcados == {"a.jsonl"}                                            # só os arquivos dos recusados são relidos na próxima partida
    assert aplicar()[:2] == (codigo, acesos)                                  # e a partida seguinte não acende mais nada

    con = cer.abrir(dados / "cerebro.db")
    assert revisar(con) == []                                                 # o aviso fica um dia à vista e se fecha sozinho
    con.execute("UPDATE alarme SET aberto_em = ? WHERE modulo = 'remontagem'", ((datetime.now(timezone.utc) - timedelta(hours=25)).isoformat(timespec="seconds"),))
    assert [m for _, m in revisar(con)] == ["o aviso da remontagem dos bancos já ficou um dia à vista"]
    con.close()


# --------------------------------------------------------------------------------- 11. os 246 municípios numa busca só
def test_a_busca_unica_acha_os_mesmos_municipios_goianos():
    """24/12: cada texto era lido 246 vezes, uma por município (340 mil buscas em cada passagem, só na organização dos livros).
    A busca única responde o mesmo para cada município, em cada forma, e para os quase iguais."""
    import re
    import unicodedata

    from eldorado.base.missao.regras_portao import _municipio_goiano
    sem = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))  # noqa: E731
    nomes = [m for m in json.loads(Path("config/missao/territorio_goias.json").read_text(encoding="utf-8"))["municipios"] if len(m) > 3]
    assert len(nomes) > 240

    def um_a_um(texto: str) -> bool:
        t = sem(texto)
        return any(re.search(rf"\b(?:municipio|prefeitura|camara)(?: municipal)? de {re.escape(sem(m))}\b|\b{re.escape(sem(m))}\s*[-/(]\s*go\b", t) for m in nomes)
    r = random.Random(24)
    achou = 0
    for i, m in enumerate(nomes):
        formas = [f"Prefeitura Municipal de {m}", f"Edital 3/2026 - {m.upper()}/GO", f"{m} (GO)", f"Câmara de {m} abre seleção", f"Prefeitura de {m}zinho", f"{m} - Goiás", f"{m}/MG"]
        for texto in (formas if i % 25 == 0 else r.sample(formas, 2)):
            assert _municipio_goiano(texto) == um_a_um(texto), texto
            achou += _municipio_goiano(texto)
    assert achou > 200 and not _municipio_goiano("") and not _municipio_goiano("Prefeitura de São Paulo/SP")


# --------------------------------------------------------------------------------- 12. o ciclo que cai volta em seguida
def _fluxo(nome: str) -> dict:
    import yaml
    return yaml.safe_load(Path(f".github/workflows/{nome}.yml").read_text(encoding="utf-8"))


def _vigiar(tmp_path: Path, evento: str, ciclos: int, implantacao: str = "") -> tuple[int, str]:
    """Roda o passo do vigia com um «gh» de ensaio: a gravação há 5 min, `ciclos` na fila ou em andamento e a implantação."""
    import os
    import subprocess
    pedidos = tmp_path / f"pedidos-{evento}-{ciclos}-{bool(implantacao)}.txt"
    pedidos.write_text("")
    (tmp_path / "gh").write_text(f"""#!/usr/bin/env bash
case "$*" in
  *"/commits?"*) date -u -d '5 minutes ago' +%Y-%m-%dT%H:%M:%SZ ;;
  "run list"*eldorado.yml*"| length"*) echo {ciclos} ;;
  "run list"*implantar.yml*) echo "{implantacao}" ;;
  "workflow run"*) echo "$*" >> "{pedidos}" ;;
esac
""")
    (tmp_path / "sleep").write_text("#!/bin/sh\n")
    for f in ("gh", "sleep"):
        (tmp_path / f).chmod(0o755)
    passo = _fluxo("vigia")["jobs"]["vigiar"]["steps"][0]["run"]
    amb = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "GITHUB_EVENT_NAME": evento, "R": "x/y", "GITHUB_SERVER_URL": "", "GITHUB_RUN_ID": "1"}
    r = subprocess.run(["bash", "-e", "-c", passo], env=amb, capture_output=True, text=True, timeout=60)
    return r.returncode, pedidos.read_text()


def test_o_ciclo_que_caiu_e_religado_quando_termina_e_nao_horas_depois(tmp_path):
    """24/12: o vigia devia rodar a cada 30 min, mas o GitHub descarta os agendamentos: rodava a cada 6,8 horas. O fim do ciclo e o da
    implantação o chamam na hora; com a continuação na fila, ou uma implantação em andamento, ele não faz nada."""
    gatilho = _fluxo("vigia")[True]["workflow_run"]
    assert gatilho["types"] == ["completed"]
    assert set(gatilho["workflows"]) == {_fluxo("eldorado")["name"], _fluxo("implantar")["name"]}      # o nome de cada fluxo, por extenso
    for evento in ("workflow_run", "schedule"):
        codigo, pedidos = _vigiar(tmp_path, evento, 0)
        assert codigo == 1 and "eldorado.yml" in pedidos, evento
    assert _vigiar(tmp_path, "workflow_run", 1) == (0, "")
    assert _vigiar(tmp_path, "workflow_run", 0, "2026-12-24T17:00:00Z") == (0, "")


def test_um_bloco_travado_nao_segura_o_ciclo_e_a_guarda_do_painel_e_a_reserva():
    """24/12: cada bloco do laço tem limite (o maior dos últimos 90 ciclos levou 117 min); sem a guarda do ciclo, a do Painel vem antes
    da remontagem inteira, que leva até 4 horas."""
    passos = _fluxo("eldorado")["jobs"]["passagem"]["steps"]
    blocos = [p for p in passos if "bloco" in p.get("name", "") and "eldorado permanente" in p.get("run", "")]
    assert len(blocos) == 5 and all(120 < p["timeout-minutes"] <= 180 for p in blocos)
    reserva = next(p for p in passos if "actions/cache/restore" in p.get("uses", "") and "aplicados.json" in str(p["with"]["path"]))
    do_painel = next(p for p in _fluxo("painel")["jobs"]["publicar"]["steps"] if "actions/cache/save" in p.get("uses", ""))
    assert reserva["with"]["restore-keys"].split() == ["eldorado-bancos-", "painel-bancos-"]
    assert do_painel["with"]["key"].startswith("painel-bancos-") and do_painel["with"]["path"] == reserva["with"]["path"]


def test_as_versoes_fixadas_das_bibliotecas_combinam_entre_si():
    """24/12: o grupo dos motores (48 bibliotecas) nunca instalava de uma vez, porque duas versões fixadas eram incompatíveis (o Camoufox
    pede o Playwright abaixo de 1.63); a produção instalava uma por uma, e a última instalada desfazia a anterior."""
    import importlib.metadata as M
    import tomllib

    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    p = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]
    fixadas: dict[str, set[str]] = {}
    for r in (Requirement(x) for x in [*p.get("dependencies", []), *(x for g in p["optional-dependencies"].values() for x in g)]):
        fixadas.setdefault(canonicalize_name(r.name), set()).update(s.version for s in r.specifier if s.operator == "==")
    assert not [n for n, v in fixadas.items() if len(v) > 1]                    # a mesma biblioteca com duas versões
    conferidas, ruins = 0, []
    for nome in fixadas:
        try:
            pede = M.distribution(nome).requires or []
        except M.PackageNotFoundError:                                          # a Qualidade não instala todas
            continue
        for r in map(Requirement, pede):
            if r.marker is None or r.marker.evaluate({"extra": ""}):
                for v in fixadas.get(canonicalize_name(r.name), ()):
                    conferidas += 1
                    ruins += [] if r.specifier.contains(v, prereleases=True) else [f"{nome} pede {r}; fixada a {v}"]
    assert not ruins and conferidas > 0


def test_a_ponte_br_diz_quando_o_site_recusou(monkeypatch):
    """24/12: o teste da ponte respondia «ok» com a página recusada (403)."""
    from eldorado.motores.acesso import ponte_br
    from eldorado.motores.acesso.escada import Resposta
    monkeypatch.setattr(ponte_br, "configurada", lambda: True)
    for status, abriu in ((200, True), (403, False), (503, False)):
        monkeypatch.setattr(ponte_br, "buscar", lambda url, s=status: Resposta(url, s, b"x", "text/html"))
        r = ponte_br.diagnostico("https://cese.org.br/")
        assert r["ok"] is abriu and r["status"] == status and ("recusou" in r.get("erro", "")) is not abriu


# --------------------------------------------------------------------------------- 13. a bateria com o calendário à frente
def test_a_bateria_de_toda_semana_roda_com_o_calendario_45_dias_a_frente(tmp_path):
    """Um edital de ensaio com o prazo fixo em 30/11/2026 quebrou uma trava em 01/12; com o calendário de 23/01, doze falhavam. Com o
    calendário à frente, o teste que vai vencer falha antes, e a mudança entra com calma."""
    import os
    import subprocess
    import sys

    y = _fluxo("qualidade")
    trabalho = y["jobs"]["testes"]
    assert y[True]["schedule"] and "schedule' && '45' || '0'" in trabalho["env"]["ELDORADO_DIAS_A_FRENTE"]
    assert any("time-machine==" in p.get("run", "") for p in trabalho["steps"])
    assert "schedule" in y["concurrency"]["group"]                            # a fila das gravações da main não descarta o ensaio
    (tmp_path / "time_machine.py").write_text("import time\n\ndef travel(destino, tick):\n    print(round((destino - time.time()) / 86400), tick)\n"
                                              "    return type('V', (), {'start': lambda self: print('partiu')})()\n", encoding="utf-8")
    for dias, saida in (("45", ["45 True", "partiu"]), ("0", [])):
        r = subprocess.run([sys.executable, "-c", "import conftest"], capture_output=True, text=True, timeout=120, env=os.environ | {
            "ELDORADO_DIAS_A_FRENTE": dias, "PYTHONPATH": os.pathsep.join([str(tmp_path), str(Path("testes").resolve()), str(Path().resolve())])})
        assert r.returncode == 0 and r.stdout.splitlines() == saida, r.stdout + r.stderr


# --------------------------------------------------------------------------------- 14. o histórico só cresce com o que é novo
def test_a_visita_ao_site_grava_so_os_enderecos_novos(tmp_path):
    """Cada visita regravava a lista inteira dos endereços já vistos (até 1,4 MB por site; 38 MB num dia, em 23/12). O evento leva só
    os novos; o banco segue com todos, também com o evento antigo (a lista inteira), e a remontagem dá o mesmo."""
    from eldorado.motores.canal.estado import EstadoMotor

    b, diario = _bancos(tmp_path / "um"), E.Diario(tmp_path / "eventos")

    def mapas(x: dict) -> list[tuple]:
        return [tuple(r) for r in x["cerebro"].execute("SELECT vistas, urls, verificado_em FROM motor_mapa_dominio")]

    def visitar(dia: int, *paginas: str) -> list[str]:
        e = EstadoMotor(tmp_path / "um/cerebro.db", "m", diario)
        e.marcar_mapa("x.org", [f"https://x.org/{p}" for p in paginas], f"2026-12-{dia}T10:00:00+00:00")
        e.con.close()
        assert Gravador(b).aplicar(diario.eventos()).recusados == []
        return json.loads(diario.eventos()[-1].dados["vistas"])

    assert visitar(10, "a", "b") == ["https://x.org/a", "https://x.org/b"]
    assert visitar(17, "a", "b", "c") == ["https://x.org/c"]
    assert visitar(24, "b") == []
    assert mapas(b) == [(json.dumps([f"https://x.org/{p}" for p in "abc"]), 1, "2026-12-24T10:00:00+00:00")]
    diario.emitir("motor.mapa", "m", {"motor": "m", "dominio": "x.org", "verificado_em": "2026-12-25T10:00:00+00:00", "urls": 4,
                                      "vistas": json.dumps([f"https://x.org/{p}" for p in "abcd"])})
    outro = _bancos(tmp_path / "dois")
    for x in (b, outro):
        assert Gravador(x).aplicar(diario.eventos()).recusados == []
    assert mapas(b) == mapas(outro) and len(json.loads(mapas(b)[0][0])) == 4


def test_a_passagem_nova_nao_regrava_o_que_o_banco_ja_tem_igual(tmp_path, monkeypatch):
    """A lembrança do que já foi gravado era do processo, e cada passagem é um processo novo: as mesmas 81 regras, os mesmos 62 módulos
    e a mesma versão do fluxo voltavam a cada passagem (98% do que se gravou deles de 22 a 24/12 era repetido)."""
    from eldorado.base.cerebro.regras import no_regras
    from eldorado.base.fluxo.definicao import de_dicionario
    from eldorado.base.fluxo.executor import Executor
    from eldorado.base.nucleo.registro import carregar

    b, raiz = _bancos(tmp_path / "dados"), tmp_path / "raiz"
    (raiz / "config").mkdir(parents=True)
    (raiz / "modulos.toml").write_text('[[modulo]]\nclasse = "modulos_teste:MotorTeste"\n', encoding="utf-8")
    fluxo = de_dicionario({"workflow": {"id": "teste"}, "no": [{"id": "a", "tipo": "nos_teste:contar"}]})

    def passagem(n: int, regra: str) -> list[str]:
        monkeypatch.setattr(E, "_JA_EMITIDOS", {})                                    # o processo novo não lembra de nada
        (raiz / "config/regras.toml").write_text("".join(f'[[regra]]\ntema = "t"\nregra = "{r}"\ndata = "2026-12-{d}"\n'
                                                         for r, d in (("a antiga", 10), (regra, 20))), encoding="utf-8")
        diario = E.Diario(tmp_path / f"eventos-{n}")
        no_regras([], {"dados": str(tmp_path / "dados"), "raiz": str(raiz)}, SimpleNamespace(diario=diario))
        carregar(raiz / "modulos.toml", diario, tmp_path / "dados/cerebro.db")
        Executor(fluxo, tmp_path / f"eventos-{n}", cerebro=tmp_path / "dados/cerebro.db").executar()
        evs = [e for e in ler(tmp_path / f"eventos-{n}") if e.tipo in ("regra.registrada", "regra.substituida", "modulo.registrado", "workflow.versao")]
        assert Gravador(b).aplicar(evs).recusados == []
        return sorted(e.tipo for e in evs)

    assert passagem(1, "a nova") == ["modulo.registrado", "regra.registrada", "regra.registrada", "regra.substituida", "workflow.versao"]
    assert passagem(2, "a nova") == []
    assert passagem(3, "a novíssima") == ["regra.registrada", "regra.substituida"]     # o que muda é gravado na hora


# --------------------------------------------------------------------------------- 15. os botões da titular
def test_o_texto_de_fora_nunca_entra_no_comando_do_fluxo():
    """O nome do livro ou do alerta, com aspas ou cifrão, quebrava o comando que grava (ou virava outro comando)."""
    for f in sorted(Path(".github/workflows").glob("*.yml")):
        for trabalho in _fluxo(f.stem)["jobs"].values():
            for passo in trabalho.get("steps", []):
                assert not re.search(r"\$\{\{[^}]*(\binputs\b|event\.(inputs|issue|comment|pull_request|head_commit))", passo.get("run", "")), (f.name, passo.get("name"))


@pytest.mark.parametrize("fluxo", ["ciente", "arquivar"])
def test_o_botao_que_nao_gravou_aparece_como_falha(fluxo, tmp_path):
    """Sem conseguir enviar em cinco tentativas, o fluxo terminava como sucesso, e o painel seguia como se tivesse gravado."""
    import os
    import subprocess

    passo = next(p for p in _fluxo(fluxo)["jobs"][fluxo]["steps"] if p.get("name") == "Gravar")
    for envia, codigo in ((1, 0), (0, 1)):
        (tmp_path / "git").write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/chamadas\n[ "$1" != push ] || [ {envia} = 1 ]\n', encoding="utf-8")
        (tmp_path / "sleep").write_text("#!/bin/sh\n", encoding="utf-8")
        for x in ("git", "sleep"):
            (tmp_path / x).chmod(0o755)
        r = subprocess.run(["bash", "-e", "-c", passo["run"]], cwd=tmp_path, capture_output=True, text=True, timeout=60, env=os.environ | {
            "PATH": f"{tmp_path}:{os.environ['PATH']}", **{k: 'edital "novo" $(date)' for k in passo["env"]}})
        assert r.returncode == codigo, r.stdout + r.stderr
        assert ("::error::" in r.stdout) is bool(codigo)
    assert 'edital "novo" $(date)' in (tmp_path / "chamadas").read_text(encoding="utf-8")


# --------------------------------------------------------------------------------- 16. a passagem sem o rastreador de memória
def test_a_passagem_nao_liga_o_rastreador_de_memoria(tmp_path, monkeypatch):
    """O rastreador do Python anota cada alocação do processo inteiro: sete etapas gastavam 66 s de processador em vez de 24. O número
    dele ninguém lia; a memória por etapa da Sala é medida por fora, e continua."""
    from typer.testing import CliRunner

    from eldorado.base.nucleo.comandos import app

    monkeypatch.setattr(E, "_JA_EMITIDOS", {})                                    # o processo novo não lembra de nada
    monkeypatch.setattr("eldorado.base.nucleo.comandos.Governador.pode_iniciar", lambda self, *a, **k: True)   # a carga da máquina não decide
    cfg = tmp_path / "config/eldorado.toml"
    cfg.parent.mkdir()
    cfg.write_text(Path("config/eldorado.toml").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "w.toml").write_text(f'[workflow]\nid = "w"\n[[no]]\nid = "a"\ntipo = "nos_teste:rastreado"\nparametros = {{ arquivo = "{tmp_path}/visto" }}\n',
                                     encoding="utf-8")
    r = CliRunner().invoke(app, ["executar", str(tmp_path / "w.toml"), "--config", str(cfg)])
    assert r.exit_code == 0, r.output
    assert (tmp_path / "visto").read_text(encoding="utf-8") == "sem"
    assert [e.dados["marcador"] for e in ler(tmp_path / "eventos") if e.tipo == "medicao.registrada"] == ["memoria:a"]
