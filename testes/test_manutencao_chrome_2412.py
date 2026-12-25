"""A manutenção de 24/12/2026 no caminho de ida e volta do Claude no Chrome.

1. O veredito que não dá para ler (vazio, cortado no meio, com outra estrutura) só diz respeito a ele (R18, R41): derrubava a etapa a cada
   passagem, nenhum veredito depois dele entrava e o lote do dia não saía. Ele vai a importados/ com a marca da recusa, o aviso diz o arquivo
   e os livros à espera, e a entrega corrigida entra mesmo com o nome repetido.
2. O lote de documentos recusado segue pendente (R41): ele contava como respondido, e o aviso se fechava com o próprio arquivo recusado.
3. A fila de documentos (R34, R36, R42): de 2.760 documentos mandados ao Claude, 1.900 repetiam o que ele já tinha decidido ou eram de livro
   vivo, espalhados em 269 lotes sem resposta. Vale a decisão dele sobre o endereço, dada depois da leitura; o que passa 3 dias sem resposta
   volta em lotes de até 100 grupos, só com o que segue devido, e a resposta que chega depois ainda entra."""

import json
import os
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from test_linha_cartorio import AGORA, livro

from eldorado.base.cartorio import analise_externa as ae
from eldorado.base.cartorio import expurgo_claude
from eldorado.base.cartorio import manutencao_expurgo as mx
from eldorado.base.cerebro.revisao_alarmes import revisar
from eldorado.base.nucleo.eventos import ler

HOJE = date.today().isoformat()
DEFEITOS = {"vazio": b"", "cortado": b'{"lote": "x", "vereditos": [{"livro_id": "L-1", "deci', "lista": b'[{"livro_id": "L-1"}]', "texto": b'"nada a fazer"',
            "veredito-texto": b'{"lote": "x", "vereditos": ["L-1"]}', "sem-vereditos": b'{"lote": "x"}', "outro-alfabeto": b"\xff\xfe\x00{"}


@pytest.fixture(autouse=True)
def _registro_do_ensaio(tmp_path, monkeypatch):
    """O registro do que o sistema liberou (expurgos/) é o do ensaio, não o do repositório."""
    monkeypatch.setattr(expurgo_claude, "PASTA", tmp_path / "expurgos")


class _Diario:
    def __init__(self):
        self.ev = []

    def emitir(self, tipo, modulo, dados):
        self.ev.append(SimpleNamespace(tipo=tipo, dados=dados))

    def alarmes(self):
        return [e.dados for e in self.ev if e.tipo == "alarme.aberto"]


def _casa(tmp_path, monkeypatch):
    """A pasta da verificação num ensaio, sem o repositório (nada vem de fora)."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(ae, "trazer_vereditos_novos", lambda p: [])
    for p in ("vereditos", "lotes", "expurgo/vereditos/importados"):
        (tmp_path / "verificacao" / p).mkdir(parents=True)
    return tmp_path / "verificacao"


def _passagem(raiz, diario):
    return ae.no_analise_externa([], {"dados": str(raiz), "pasta": "verificacao"}, SimpleNamespace(diario=diario))[0]


# ------------------------------------------------------------------- 1. o veredito que não dá para ler
@pytest.mark.parametrize("defeito", DEFEITOS)
def test_o_veredito_que_nao_da_para_ler_nao_para_a_etapa(defeito, gravador, bancos, tmp_path, monkeypatch):
    assert gravador.aplicar([e for i in ("L-1", "L-2") for e in livro(i, "analise externa")]).ok
    pasta = _casa(tmp_path, monkeypatch)
    (pasta / "lotes/lote-a.json").write_text(json.dumps({"livros": [{"livro_id": "L-1"}]}), encoding="utf-8")
    (pasta / "lotes/lote-b.json").write_text(json.dumps({"livros": [{"livro_id": "L-2"}]}), encoding="utf-8")
    (pasta / "vereditos/veredito-lote-a.json").write_bytes(DEFEITOS[defeito])
    os.utime(pasta / "vereditos/veredito-lote-a.json", (0, 0))
    (pasta / "vereditos/veredito-lote-b.json").write_text(json.dumps(
        {"lote": "lote-b", "vereditos": [{"livro_id": "L-2", "decisao": "descartar", "motivo": "notícia"}]}), encoding="utf-8")
    d = _Diario()
    r = _passagem(tmp_path, d)
    assert r["importados"] == 1 and r["recusados"] == 1 and r["lote"] == f"lote-{HOJE}"                      # o seguinte entrou, e o lote do dia saiu
    assert [e.dados["livro_id"] for e in d.ev if e.tipo == "veredito.gravado"] == ["L-2"]
    aviso, = d.alarmes()
    assert aviso["mensagem"].startswith("veredito veredito-lote-a.json fora do formato: ") and aviso["rastro"] == "L-1"
    imp = pasta / "vereditos/importados"
    assert not list((pasta / "vereditos").glob("*.json")) and not ae.entrou(imp / "veredito-lote-a.json") and ae.entrou(imp / "veredito-lote-b.json")
    assert (imp / "veredito-lote-a.json").read_bytes() == DEFEITOS[defeito]                                   # o arquivo fica como chegou
    assert (imp / "veredito-lote-a.json").stat().st_mtime > 0                                                 # com a hora de agora: a gravação o leva
    d2 = _Diario()
    _passagem(tmp_path, d2)
    assert d2.alarmes() == []                                                                                 # um aviso, não um por passagem


def test_o_ultimo_expurgo_da_sala_ignora_o_veredito_recusado(tmp_path):
    from eldorado.base.painel.sala import _ultima_importacao_com_descarte
    corpo = json.dumps({"vereditos": [{"livro_id": "L-1", "decisao": "descartar"}]})
    (tmp_path / "veredito-lote-2026-12-20.json").write_text(corpo, encoding="utf-8")
    for n, c in {"veredito-lote-2026-12-21.json": corpo.encode(), "veredito-lote-2026-12-22.json": DEFEITOS["lista"]}.items():
        (tmp_path / "caixa").mkdir(exist_ok=True)
        (tmp_path / "caixa" / n).write_bytes(c)
        ae.guardar_recusado(tmp_path / "caixa" / n, tmp_path, "nada entrou")
    assert _ultima_importacao_com_descarte(tmp_path)["em"].startswith("2026-12-20")


def test_a_entrega_corrigida_entra_com_o_mesmo_nome_e_apaga_o_aviso(gravador, bancos, diario, tmp_path, monkeypatch):
    assert gravador.aplicar(livro("L-1", "analise externa")).ok
    pasta = _casa(tmp_path, monkeypatch)
    nome, imp = "veredito-lote-a.json", pasta / "vereditos/importados"
    (pasta / "vereditos" / nome).write_bytes(DEFEITOS["cortado"])                                             # um lote que o sistema não conhece
    _passagem(tmp_path, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    c = bancos["cerebro"]
    assert revisar(c, pasta / "expurgo", bancos["biblioteca"]) == []                                          # nada voltou ainda: aceso
    (pasta / "lotes/lote-a.json").write_text(json.dumps({"livros": [{"livro_id": "L-1"}]}), encoding="utf-8")
    certo = json.dumps({"lote": "lote-a", "vereditos": [{"livro_id": "L-1", "decisao": "descartar", "motivo": "notícia"}]}).encode()
    entra = ae.nome_na_caixa(imp, nome, certo)
    assert entra and entra != nome
    (pasta / "vereditos" / entra).write_bytes(certo)
    d = _Diario()
    assert _passagem(tmp_path, d)["importados"] == 1 and d.alarmes() == []
    (_, motivo), = revisar(c, pasta / "expurgo", bancos["biblioteca"])
    assert "foi entregue de novo" in motivo


def test_o_aviso_do_veredito_ilegivel_espera_a_resposta_dos_livros_do_lote(gravador, bancos, tmp_path):
    """Com os livros conhecidos, só a resposta deles fecha; sem saber de quem tratava, 3 dias à vista (o que ficou sem resposta já foi reenviado)."""
    antigo = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
    from eldorado.base.nucleo.eventos import criar
    def aviso(nome, rastro, em):  # noqa: E306
        return criar("alarme.aberto", "analise externa", {"gravidade": "media", "modulo": "analise externa", "aberto_em": em, "rastro": rastro,
                                                          "mensagem": f"veredito {nome}.json fora do formato: não deu para ler"})
    agora = datetime.now(timezone.utc).isoformat()
    assert gravador.aplicar([*livro("L-1", "analise externa"), aviso("veredito-a", "L-1", antigo), aviso("veredito-b", None, antigo),
                             aviso("veredito-c", None, agora)]).ok
    nome = dict(bancos["cerebro"].execute("SELECT id, substr(mensagem, 10, 10) FROM alarme"))
    fecham = lambda: {nome[i] for i, _ in revisar(bancos["cerebro"], tmp_path / "expurgo", bancos["biblioteca"])}  # noqa: E731
    assert fecham() == {"veredito-b"}
    assert gravador.aplicar([criar("veredito.gravado", "chrome", {"livro_id": "L-1", "origem": "chrome", "decisao": "descartar", "motivo": "x", "em": agora})]).ok
    assert fecham() == {"veredito-a", "veredito-b"}


# ------------------------------------------------------------------- 2. o lote de documentos recusado
def _ha(**k):
    return (datetime.now(timezone.utc) - timedelta(**k)).isoformat()


def _doc(b, i, url=None, lido=AGORA, leitor=None):
    b.execute("INSERT INTO documento (id, url, sha256, obtido_em, leitor) VALUES (?,?,?,?,?)", (i, url or f"https://x.org/edital-{i}", f"s{i}", lido, leitor))


def _grupos(pasta, lote, *ids, criado=None):
    criado = criado or _ha(hours=1)
    (pasta / f"{lote}.json").write_text(json.dumps({"lote": lote, "criado_em": criado, "atualizado_em": criado, "grupos": [
        {"grupo": f"G-{i}", "chave": f"x.org/{i}", "documentos": [{"documento_id": i, "url": f"https://x.org/edital-{i}"}]} for i in ids]}), encoding="utf-8")


def _entrega(pasta, lote, *ids, corpo=None):
    (pasta / "vereditos" / f"veredito-{lote}.json").write_bytes(corpo if corpo is not None else json.dumps(
        {"lote": lote, "vereditos": [{"grupo": f"G-{i}", "decisao": "descartar", "motivo": "notícia"} for i in ids]}).encode())


@pytest.mark.parametrize("defeito", DEFEITOS)
def test_o_veredito_de_documentos_que_nao_da_para_ler_nao_para_a_etapa(defeito, bancos, tmp_path):
    pasta, d = tmp_path / "expurgo", _Diario()
    (pasta / "vereditos").mkdir(parents=True)
    _grupos(pasta, "lote-chrome-documentos-a", 1)
    _grupos(pasta, "lote-chrome-documentos-b", 2)
    _entrega(pasta, "lote-chrome-documentos-a", corpo=DEFEITOS[defeito])
    _entrega(pasta, "lote-chrome-documentos-b", 2)
    r = mx.executar(bancos["biblioteca"], bancos["cerebro"], d, pasta)
    assert r["veredito-lote-chrome-documentos-b.json"] == {"descartar": 1}
    aviso, = d.alarmes()
    assert aviso["mensagem"].startswith("veredito veredito-lote-chrome-documentos-a.json fora do formato: ")
    imp = pasta / "vereditos/importados"
    assert not ae.entrou(imp / "veredito-lote-chrome-documentos-a.json") and ae.entrou(imp / "veredito-lote-chrome-documentos-b.json")
    assert not list((pasta / "vereditos").glob("*.json"))


def test_o_lote_de_documentos_recusado_segue_pendente_ate_a_entrega_inteira(gravador, bancos, diario, tmp_path, monkeypatch):
    """13/12/2026: 1 de 2 grupos entregues, nada importado, e o lote saiu da lista do Claude como respondido."""
    pasta = _casa(tmp_path, monkeypatch) / "expurgo"
    lote, vizinho = "lote-chrome-documentos-2026-12-13-auto-12", "lote-chrome-documentos-2026-12-13-auto-123"
    _grupos(pasta, lote, 1, 2)
    _grupos(pasta, vizinho, 3)
    for i in (1, 2, 3):
        _doc(bancos["biblioteca"], i)
    _entrega(pasta, vizinho, 3)                                                                               # o de nome parecido não responde por ele
    _entrega(pasta, lote, 1)
    mx.executar(bancos["biblioteca"], bancos["cerebro"], diario, pasta)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    junto = lambda: ae.gerar_lote(bancos["biblioteca"], date(2026, 12, 13))["expurgo_junto"]  # noqa: E731
    fecham = lambda: [m for _, m in revisar(bancos["cerebro"], pasta, bancos["biblioteca"])]  # noqa: E731
    assert junto() == [f"{lote}.json"] and fecham() == []
    assert not ae.entrou(pasta / "vereditos/importados" / f"veredito-{lote}.json")
    _entrega(pasta, lote, 1, 2)                                                                               # a entrega inteira, com o mesmo nome
    d = _Diario()
    mx.executar(bancos["biblioteca"], bancos["cerebro"], d, pasta)
    assert d.alarmes() == [] and junto() == [] and fecham() == [f"o veredito do {lote} foi importado"]
    _entrega(pasta, lote, corpo=DEFEITOS["cortado"])                                                          # e uma terceira, estragada, não apaga nada
    mx.executar(bancos["biblioteca"], bancos["cerebro"], _Diario(), pasta)
    guardados = sorted((pasta / "vereditos/importados").glob(f"veredito-{lote}*.json"))
    assert [f for f in guardados if ae.lote_do_veredito(f) == lote and ae.entrou(f)] and len(guardados) == 4 and junto() == []


def test_o_defeito_no_meio_da_entrega_nao_importa_metade(bancos, tmp_path):
    """Um campo com outro tipo (o prazo como lista, o título como número) não pode parar a importação depois de metade dela feita."""
    pasta, d = tmp_path / "expurgo", _Diario()
    (pasta / "vereditos").mkdir(parents=True)
    _grupos(pasta, "lote-chrome-documentos-a", 1, 2)
    _entrega(pasta, "lote-chrome-documentos-a", corpo=json.dumps({"lote": "lote-chrome-documentos-a", "vereditos": [
        {"grupo": "G-1", "decisao": "oportunidade", "titulo": 2026, "link_oficial": "https://x.org/edital-1", "trecho": "até 10/01/2027", "prazo_inscricao": 1},
        {"grupo": "G-2", "decisao": "vincular", "livro_id": ["L-1"]}]}).encode())
    r = mx.executar(bancos["biblioteca"], bancos["cerebro"], d, pasta)
    assert r["veredito-lote-chrome-documentos-a.json"] == {"oportunidade": 1, "recusado": 1}
    achado, = [e.dados for e in d.ev if e.tipo == "achado.entregue"]
    assert achado["titulo"] == "2026" and ae.entrou(pasta / "vereditos/importados/veredito-lote-chrome-documentos-a.json")


# ------------------------------------------------------------------- 3. a fila de documentos
def _livro(b, i, url, situacao, veredito=None, em=None, unido_a=None):
    b.execute("INSERT INTO livro (id, missao, chave, titulo, situacao, justificativa_exclusao, link_oficial, criado_em, atualizado_em) "
              "VALUES (?, 'oportunidades', ?, ?, ?, ?, ?, ?, ?)", (i, i, i, situacao, "x" if situacao == "excluido" else None, url, AGORA, AGORA))
    if veredito:
        b.execute("INSERT INTO veredito (livro_id, origem, decisao, em) VALUES (?, 'chrome', ?, ?)", (i, veredito, em or _ha(days=5)))
    if unido_a:
        b.execute("INSERT INTO uniao (livro_que_fica, livro_unido, em, motivo) VALUES (?, ?, ?, 'o mesmo edital')", (unido_a, i, AGORA))


def _executar(bancos, pasta, **k):
    d = _Diario()
    r = mx.executar(bancos["biblioteca"], bancos["cerebro"], d, pasta, **k)
    return r, {e.dados["documento_sha256"] for e in d.ev if e.tipo == "documento.descartado"}, \
        {e.dados["documento_sha256"]: e.dados["livro_id"] for e in d.ev if e.tipo == "achado.entregue" and "vinculo" in e.dados["id"]}


def _na_fila(pasta):
    return {d["url"] for x in pasta.glob("lote-*.json") for g in json.loads(x.read_text(encoding="utf-8"))["grupos"] for d in g["documentos"]}


@pytest.mark.parametrize("decisao", ["descartar", "encerrada", "arquivar"])
def test_a_decisao_do_claude_sobre_o_livro_vale_para_a_leitura_do_endereco(decisao, bancos, tmp_path):
    """O documento do livro que o Claude descartou voltava a ele como novidade: 1.600 dos 2.760 da fila de 24/12."""
    b, pasta = bancos["biblioteca"], tmp_path / "expurgo"
    _livro(b, "L-1", "https://www.x.org/edital-1/", "excluido", decisao)
    _livro(b, "L-2", "https://x.org/edital-2", "unido", decisao)                                              # o veredito é o do livro unido…
    _livro(b, "L-3", "https://x.org/outro", "excluido")
    b.execute("INSERT INTO uniao (livro_que_fica, livro_unido, em, motivo) VALUES ('L-3', 'L-2', ?, 'o mesmo')", (AGORA,))
    _livro(b, "L-4", "https://x.org/edital-4", "excluido")                                                    # saiu pela regra, sem veredito
    _livro(b, "L-5", "https://x.org/edital-5", "excluido", "valido")                                          # o Claude o achou bom, e ele saiu depois
    _livro(b, "L-6", "https://x.org/edital-6", "excluido", decisao, em=_ha(days=30))
    _doc(b, 1, "http://x.org/edital-1")
    for i in (2, 4, 5):
        _doc(b, i)
    _doc(b, 6, lido=_ha(days=10))                                                                             # a página lida de novo depois da decisão
    _, saiu, _ = _executar(bancos, pasta)
    assert saiu == {"s1", "s2"} and _na_fila(pasta) == {"https://x.org/edital-4", "https://x.org/edital-5", "https://x.org/edital-6"}


def test_a_ultima_decisao_sobre_o_endereco_e_a_que_vale(bancos, tmp_path):
    """O Claude descartou o livro e, depois, achou outro bom no mesmo endereço (ou o contrário): vale a mais nova."""
    b, pasta = bancos["biblioteca"], tmp_path / "expurgo"
    for n, (velha, nova) in enumerate((("descartar", "valido"), ("valido", "descartar")), 1):
        _livro(b, f"L-{n}a", f"https://x.org/edital-{n}", "excluido", nova, em=_ha(days=2))
        _livro(b, f"L-{n}b", f"https://x.org/edital-{n}", "excluido", velha, em=_ha(days=9))
        _doc(b, n)
    _, saiu, _ = _executar(bancos, pasta)
    assert saiu == {"s2"} and _na_fila(pasta) == {"https://x.org/edital-1"}


def test_o_documento_de_livro_vivo_nao_vai_ao_claude(bancos, tmp_path):
    b, pasta = bancos["biblioteca"], tmp_path / "expurgo"
    _livro(b, "L-1", "https://www.x.org/edital-1/", "em trabalho")
    _livro(b, "L-2", "https://x.org/edital-2", "unido", "descartar", unido_a="L-1")                           # vive no livro que ficou
    for i in (1, 2, 3):
        _doc(b, i)
    b.execute("INSERT INTO achado (id, motor, encontrado_em, link_divulgacao, dados, decisao, documento_id) "              # o 3, em uso por um achado
              "VALUES ('a', 'dou', ?, 'https://y.org', '{}', 'aceito', 3)", (AGORA,))
    r, saiu, vinculos = _executar(bancos, pasta)
    assert not saiu and not vinculos and _na_fila(pasta) == set() and r["lotes"] == []


def test_a_decisao_num_lote_vale_para_o_mesmo_endereco_com_outro_numero(bancos, tmp_path):
    """O número do documento só vale num banco (N-02): refeito o banco, o que o Claude respondeu não tinha efeito, e o endereço voltava a ele."""
    b, pasta = bancos["biblioteca"], tmp_path / "expurgo"
    (pasta / "vereditos").mkdir(parents=True)
    _livro(b, "L-1", "https://y.org/a", "em trabalho")
    _livro(b, "L-0", "https://y.org/b", "unido", unido_a="L-1")
    _livro(b, "L-9", "https://y.org/c", "excluido")
    lote = "lote-chrome-documentos-2026-12-14-auto"
    _grupos(pasta, lote, 1, 2, 3, 4, 5, 6, criado=_ha(days=4))
    decisoes = [{"decisao": "descartar"}, {"decisao": "vincular", "livro_id": "L-0"}, {"decisao": "vincular", "livro_id": "L-9"},
                {"decisao": "oportunidade", "link_oficial": "https://x.org/edital-4", "trecho": "até 10/01/2027"}, {"decisao": "oportunidade"},
                {"decisao": "descartar"}]
    _entrega(pasta, lote, corpo=json.dumps({"lote": lote, "vereditos": [{"grupo": f"G-{i}", **v} for i, v in enumerate(decisoes, 1)]}).encode())
    for i in range(1, 6):
        _doc(b, 100 + i, f"https://x.org/edital-{i}")
    _doc(b, 106, "https://x.org/edital-6", lido=_ha(days=3))                                                  # lido de novo depois do lote
    r, saiu, vinculos = _executar(bancos, pasta)                                                              # a passagem que importa: o resto espera a próxima
    assert r[f"veredito-{lote}.json"]["descartar"] == 3 and not saiu and not vinculos
    _, saiu, vinculos = _executar(bancos, pasta)
    assert saiu == {"s101", "s103", "s105"} and vinculos == {"s102": "L-1"} and _na_fila(pasta) >= {"https://x.org/edital-6"}
    assert not [x for x in pasta.glob("lote-*.json") if lote not in x.name and "edital-4" in x.read_text(encoding="utf-8")]
    assert (pasta / f"{lote}.json").exists() and mx.fila_de_documentos(pasta)["lotes"] == 1                   # o respondido fica onde está e não é espera


def test_o_lote_sem_resposta_volta_em_3_dias_so_com_o_que_segue_devido(gravador, bancos, diario, tmp_path):
    b, pasta = bancos["biblioteca"], tmp_path / "expurgo"
    (pasta / "vereditos").mkdir(parents=True)
    velho, outro, novo, vazio = (f"lote-chrome-documentos-2026-12-{d}-auto" for d in (10, 11, 20, 21))
    _grupos(pasta, velho, 1, 2, 3, criado=_ha(days=4))
    _grupos(pasta, outro, 3, 4, criado=_ha(days=3, hours=1))
    _grupos(pasta, novo, 4, 5, criado=_ha(days=2))                                                            # o 4 já foi pedido de novo
    os.utime(pasta / f"{velho}.json", (0, 0))
    _grupos(pasta, vazio, 6, criado=_ha(days=1))
    for i in (1, 3, 4, 5, 6):                                                                                 # o 2 não está mais no banco
        _doc(b, i)
    _livro(b, "L-1", "https://x.org/edital-1", "excluido", "descartar", em=_ha(days=1))                       # o 1 e o 6 foram resolvidos por fora
    _livro(b, "L-6", "https://x.org/edital-6", "excluido", "descartar", em=_ha(hours=1))
    b.commit()
    mx.executar(b, bancos["cerebro"], diario, pasta, importar=False)                                          # nas travas, a pasta de verdade não se mexe
    assert {x.stem for x in pasta.glob("lote-*.json")} >= {velho, outro, novo, vazio} and not (pasta / "substituidos").exists()
    for x in pasta.glob("lote-*.json"):
        if x.stem not in (velho, outro, novo, vazio):
            x.unlink()
    r, saiu, _ = _executar(bancos, pasta)
    fora = {x.stem for x in (pasta / "substituidos").glob("*.json")}
    assert fora == {velho, outro, vazio} and saiu == {"s1", "s6"} and r["lotes_substituidos"] == 3
    assert (pasta / "substituidos" / f"{velho}.json").stat().st_mtime > 1e9                                   # a gravação só leva o que mudou no ciclo
    reenviado, = [x for x in pasta.glob("lote-*.json") if x.stem != novo]
    assert {g["documentos"][0]["documento_id"] for g in json.loads(reenviado.read_text(encoding="utf-8"))["grupos"]} == {3}
    assert mx.fila_de_documentos(pasta) == {"lotes": 2, "grupos": 3, "desde": json.loads((pasta / f"{novo}.json").read_text())["criado_em"]}
    _entrega(pasta, velho, 1, 2)                                                                              # a resposta que chega depois ainda é conferida (R41)…
    mx.executar(b, bancos["cerebro"], diario, pasta)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert [m for _, m in revisar(bancos["cerebro"], pasta, b)] == [f"o que seguia devido do {velho} voltou ao Claude em outro lote"]
    _entrega(pasta, velho, 1, 2, 3)                                                                           # …e entra inteira (R42)
    d = _Diario()
    assert mx.executar(b, bancos["cerebro"], d, pasta)[f"veredito-{velho}.json"] == {"descartar": 3} and d.alarmes() == []


@pytest.mark.parametrize("onde", [".", "substituidos"])
def test_o_que_ja_foi_ao_claude_so_sai_com_o_veredito(onde, bancos, tmp_path):
    """R36: enquanto ele não responde, a leitura espera, mesmo que um achado do mesmo endereço tenha sido descartado pelo portão. A que veio
    depois do pedido é outra leitura."""
    b, pasta = bancos["biblioteca"], tmp_path / "expurgo"
    (pasta / onde).mkdir(parents=True)
    _grupos(pasta / onde, "lote-chrome-documentos-2026-12-10-auto", 1, criado=_ha(days=4))
    _doc(b, 1)
    _doc(b, 2)
    _doc(b, 3, "https://x.org/edital-1", lido=_ha(hours=3))
    bancos["cerebro"].executemany("INSERT INTO achado_descartado (id, motor, link, descartado_em) VALUES (?, 'dou', ?, ?)",
                                  [(f"a{i}", f"https://x.org/edital-{i}", AGORA) for i in (1, 2)])
    _, saiu, _ = _executar(bancos, pasta)
    lote, = pasta.glob("lote-*.json")
    assert saiu == {"s2", "s3"} and [d["documento_id"] for d in json.loads(lote.read_text(encoding="utf-8"))["grupos"][0]["documentos"]] == [1]


def test_a_sala_diz_quantos_lotes_de_documentos_esperam(bancos, tmp_path):
    from eldorado.base.painel import sala
    texto = lambda: next(json.dumps(i, ensure_ascii=False) for i in sala.montar(bancos["biblioteca"], bancos["cerebro"], tmp_path, [])["instrumentos"]  # noqa: E731
                         if i["id"] == "es_expurgo")
    assert "à espera do Claude" not in texto()
    (tmp_path / "verificacao/expurgo").mkdir(parents=True)
    _grupos(tmp_path / "verificacao/expurgo", "lote-chrome-documentos-2026-12-20-auto", 1, 2, criado="2026-12-20T08:00:00+00:00")
    assert "1 lote(s) com 2 leituras à espera do Claude desde 2026-12-20" in texto()


def test_o_lote_sai_cheio_ou_depois_de_6_horas_com_goias_primeiro(bancos, tmp_path):
    """R38: Goiás primeiro, também nos endereços dos diários, que não dizem o estado; e, dentro, o que tem sinal de oportunidade."""
    b, pasta = bancos["biblioteca"], tmp_path / "expurgo"
    goias = ("goias.gov.br/cultura", "www.catalao.go.gov.br", "www.mpgo.mp.br/portal", "data.queridodiario.ok.org.br/5208707/ato",
             "www-storage.voxtecnologia.com.br")
    for i in range(1, 100):
        _doc(b, i, lido=_ha(hours=3))
    r, _, _ = _executar(bancos, pasta)
    assert r["lotes"] == [] and (r["documentos_ao_chrome"], r["esperam_lote"]) == (0, 99)
    _doc(b, 200, "https://y.org/pagina", lido=_ha(hours=3), leitor="interceptador · busca no domínio")
    for i in range(201, 252):
        _doc(b, i, f"https://{goias[i % len(goias)]}/edital-{i}", lido=_ha(hours=4))
    r, _, _ = _executar(bancos, pasta)
    partes = [[g["documentos"][0]["url"][8:] for g in json.loads((pasta / x).read_text(encoding="utf-8"))["grupos"]] for x in r["lotes"]]
    assert [len(x) for x in partes] == [100, 51] and all(x.startswith(goias) for x in partes[0][:51]) and partes[1][-1] == "y.org/pagina"
    assert r["lotes"] == sorted(r["lotes"])                                                                   # a lista do Claude é por nome
    assert _executar(bancos, pasta)[0]["lotes"] == [] and len(list(pasta.glob("lote-*.json"))) == 2           # nada se repete na passagem seguinte
    _doc(b, 300, lido=_ha(hours=7))
    assert _executar(bancos, pasta)[0]["documentos_ao_chrome"] == 1


def test_o_nome_do_lote_diz_o_que_ele_pede(tmp_path):
    """13/12/2026: dois ciclos ao mesmo tempo deram o nome «-auto-12» a lotes diferentes, e o veredito de um foi recusado pelo outro."""
    um, outro, igual = (mx._lote_chrome(tmp_path / p, [{"id": i, "url": f"https://x.org/edital-{i}", "grupo": f"x.org/{i}"}])
                        for p, i in (("a", 1), ("b", 2), ("c", 1)))
    assert um.name != outro.name and um.name == igual.name


def test_cada_ato_do_diario_e_um_pedido(bancos, tmp_path):
    """Dois chamamentos da mesma edição do diário iam num grupo só, com uma decisão para os dois."""
    pasta = tmp_path / "expurgo"
    for i, url in enumerate(("do_2026.pdf#ato-7", "do_2026.pdf#ato-9", "chamamento-2026#info", "chamamento-2026#topo"), 1):
        _doc(bancos["biblioteca"], i, f"https://goiania.go.gov.br/{url}")
    _executar(bancos, pasta)
    lote, = pasta.glob("lote-*.json")
    assert [len(g["documentos"]) for g in sorted(json.loads(lote.read_text(encoding="utf-8"))["grupos"], key=lambda g: g["chave"])] == [2, 1, 1]


def test_o_lote_do_dia_acompanha_os_lotes_de_documentos(gravador, bancos, tmp_path, monkeypatch):
    """R42: com os mesmos livros na fila, o lote do dia não era refeito e seguia listando os lotes de documentos já respondidos."""
    assert gravador.aplicar(livro("L-1", "analise externa")).ok
    pasta = _casa(tmp_path, monkeypatch)
    lista = lambda: json.loads((pasta / f"lotes/lote-{HOJE}.json").read_text(encoding="utf-8"))["expurgo_junto"]  # noqa: E731
    _grupos(pasta / "expurgo", "lote-chrome-documentos-a", 1)
    assert ae.atualizar_lote_do_dia(bancos["biblioteca"], pasta / "lotes", date.today())["mudou"] and lista() == ["lote-chrome-documentos-a.json"]
    assert not ae.atualizar_lote_do_dia(bancos["biblioteca"], pasta / "lotes", date.today())["mudou"]
    (pasta / "expurgo/lote-chrome-documentos-a.json").unlink()
    assert ae.atualizar_lote_do_dia(bancos["biblioteca"], pasta / "lotes", date.today())["mudou"] and lista() == []


def test_a_gravacao_tira_do_repositorio_o_lote_substituido(tmp_path):
    """O ciclo o guarda em substituidos/; sem isto, a fotografia do ciclo seguinte o trazia de volta para a fila. O que só falta na máquina fica."""
    from test_gravacao_uniao_0312 import _clone, _git, _gravar
    origem, base = tmp_path / "origem.git", "verificacao/expurgo"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origem))
    ciclo = _clone(origem, tmp_path / "ciclo")
    (ciclo / base / "substituidos").mkdir(parents=True)
    for n in "abc":
        _grupos(ciclo / base, f"lote-chrome-documentos-{n}", 1)
    _git(ciclo, "add", base)
    _git(ciclo, "commit", "-q", "-m", "semente")
    _git(ciclo, "push", "-q", "origin", "HEAD:main")
    (ciclo / ".inicio_ciclo").touch()
    (ciclo / base / "lote-chrome-documentos-a.json").rename(ciclo / base / "substituidos/lote-chrome-documentos-a.json")
    os.utime(ciclo / base / "substituidos/lote-chrome-documentos-a.json", (4e9, 4e9))
    (ciclo / base / "lote-chrome-documentos-b.json").unlink()
    r = _gravar(ciclo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _git(origem, "ls-tree", "-r", "--name-only", "main", base).split() == [
        f"{base}/lote-chrome-documentos-b.json", f"{base}/lote-chrome-documentos-c.json", f"{base}/substituidos/lote-chrome-documentos-a.json"]
