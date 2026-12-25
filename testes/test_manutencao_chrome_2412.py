"""A manutenção de 24/12/2026 no caminho de ida e volta do Claude no Chrome.

1. O veredito que não dá para ler (vazio, cortado no meio, com outra estrutura) só diz respeito a ele (R18, R41): derrubava a etapa a cada
   passagem, nenhum veredito depois dele entrava e o lote do dia não saía. Ele vai a importados/ com a marca da recusa, o aviso diz o arquivo
   e os livros à espera, e a entrega corrigida entra mesmo com o nome repetido.
2. O lote de documentos recusado segue pendente (R41): ele contava como respondido, e o aviso se fechava com o próprio arquivo recusado."""

import json
import os
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from test_linha_cartorio import AGORA, livro

from eldorado.base.cartorio import analise_externa as ae
from eldorado.base.cartorio import manutencao_expurgo as mx
from eldorado.base.cerebro.revisao_alarmes import revisar
from eldorado.base.nucleo.eventos import ler

HOJE = date.today().isoformat()
DEFEITOS = {"vazio": b"", "cortado": b'{"lote": "x", "vereditos": [{"livro_id": "L-1", "deci', "lista": b'[{"livro_id": "L-1"}]', "texto": b'"nada a fazer"',
            "veredito-texto": b'{"lote": "x", "vereditos": ["L-1"]}', "sem-vereditos": b'{"lote": "x"}', "outro-alfabeto": b"\xff\xfe\x00{"}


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
def _grupos(pasta, lote, *ids, criado=AGORA):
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
