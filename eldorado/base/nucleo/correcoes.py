"""N-02 (manutenção de 25/11/2026; titular autorizou a regravação única em 25/11/2026): a certidão apontava para o
documento pelo NÚMERO do banco (documento_id, sequencial), uma chave que só vale num banco.

Desde a guarda dos bancos (C-01 de 23/11) a produção não é mais remontada dos eventos: a numeração da produção e a de
qualquer remontagem divergem. Numa remontagem, 1.214 certidões de 24 e 25/11 apontavam para um documento que não existe
(recusadas) e 754 para um documento que existe mas pode ser outro.

Daqui para frente os emissores gravam a assinatura (documento_sha256), que é a mesma em qualquer banco. Para as certidões
já gravadas com o número, a correção é uma TABELA DE TRADUÇÃO (o «upcasting» dos eventos): o comando
`eldorado corrigir-certidoes`, rodado na produção, grava em correcoes/certidoes_sha256.json, para cada evento afetado,
a assinatura do documento que a produção tem para aquele número. O gravador lê a tabela e aplica o evento pela
assinatura. Na produção nada muda (o evento já foi aplicado, com o documento certo); numa remontagem, a certidão
passa a apontar para o mesmo documento da produção. Nenhum evento é reescrito, nenhuma certidão é duplicada (R35).

24/12/2026 (manutenção; a mesma regra, R62): a CONTESTAÇÃO também apontava a certidão só pelo número da linha. Numa
remontagem feita em 24/12, de 8.318 contestações, 3.934 caíam na certidão de OUTRO livro e 411 não achavam nenhuma. A
contestação passa a levar o livro e a PROVA da certidão (o resumo do que ela diz e de onde: `prova_da_certidao`); as
antigas recebem a prova pela mesma tabela de tradução (correcoes/contestacoes.json), feita na produção pelo mesmo comando.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

ARQUIVO = Path("correcoes/certidoes_sha256.json")
CONTESTACOES = Path("correcoes/contestacoes.json")
DESDE_PADRAO = "2026-11-23"          # a guarda dos bancos (C-01): antes dela a numeração da produção era reproduzível
CONCLUIR_DEPOIS_H = 24               # 24 h sem certidão nova com o número: a correção dos emissores já está em produção

_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def mapa(caminho: Path | None = None, parte: str = "eventos") -> dict[str, Any]:
    """A tabela evento → tradução (lida uma vez; relida se o arquivo mudar)."""
    p = Path(caminho or ARQUIVO)
    try:
        mt = p.stat().st_mtime
    except OSError:
        return {}
    if _cache.get(str(p), (None,))[0] != mt:
        try:
            tabela = dict(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            tabela = {}
        _cache[str(p)] = (mt, tabela)
    return _cache[str(p)][1].get(parte) or {}


# ------------------------------------------------- a certidão pela prova (24/12/2026)
_CERTIDAO = ("SELECT c.id, c.livro_id, c.item, c.fase, c.em, c.pagina, c.valor, c.trecho, d.sha256 "
             "FROM certidao c LEFT JOIN documento d ON d.id = c.documento_id WHERE ")


def prova_da_certidao(linha: Any) -> str:
    """O resumo do que a certidão diz e de onde (o livro, o item, a fase, a hora, a página, o valor, o trecho e a assinatura
    do documento): o mesmo em qualquer banco. Duas certidões com a mesma prova são a mesma certidão gravada duas vezes."""
    return hashlib.sha256(json.dumps(list(linha)[1:9], ensure_ascii=False).encode("utf-8")).hexdigest()[:24]


def identidade_da_certidao(con: sqlite3.Connection, numero: int) -> dict[str, Any]:
    """O que o evento leva para achar a certidão em qualquer banco (o número segue junto, como atalho e para a leitura)."""
    linha = con.execute(_CERTIDAO + "c.id = ?", (numero,)).fetchone()
    return {"id": numero} if linha is None else {"id": numero, "livro_id": linha[1], "prova": prova_da_certidao(linha)}


def certidoes_da_prova(con: sqlite3.Connection, livro_id: str, prova: str, numero: int | None = None) -> list[int]:
    """As linhas deste banco com essa prova: a do número, quando é ela mesma; senão, as do livro. Vazio: a certidão não está aqui."""
    if numero is not None:
        linha = con.execute(_CERTIDAO + "c.id = ?", (numero,)).fetchone()
        if linha is not None and prova_da_certidao(linha) == prova:
            return [numero]
    return [r[0] for r in con.execute(_CERTIDAO + "c.livro_id = ?", (livro_id,)) if prova_da_certidao(r) == prova]


def _prova_do_alarme(mensagem: str | None) -> str:
    return hashlib.sha1((mensagem or "").encode("utf-8")).hexdigest()[:16]


def identidade_do_alarme(con: sqlite3.Connection, numero: int) -> dict[str, Any]:
    """24/12/2026 (R62): o que o fechamento leva para achar o alarme em qualquer banco: o módulo, a hora e a prova da mensagem."""
    try:
        linha = con.execute("SELECT modulo, aberto_em, mensagem FROM alarme WHERE id = ?", (numero,)).fetchone()
    except sqlite3.Error:
        linha = None
    if linha is None or not linha[1]:
        return {"id": numero}
    return {"id": numero, "modulo": linha[0], "aberto_em": linha[1], "prova": _prova_do_alarme(linha[2])}


def alarmes_da_prova(con: sqlite3.Connection, d: dict[str, Any]) -> list[int]:
    """Os alarmes ainda abertos com essa assinatura (o mesmo aviso aberto duas vezes no mesmo segundo fecha junto)."""
    if "prova" not in d:                                 # o fechamento de antes de 24/12/2026, só com o número da linha
        return [r[0] for r in con.execute("SELECT id FROM alarme WHERE id = ?", (d["id"],))]
    return [r[0] for r in con.execute("SELECT id, mensagem FROM alarme WHERE fechado_em IS NULL AND modulo IS ? AND aberto_em = ?",
                                      (d["modulo"], d["aberto_em"])) if _prova_do_alarme(r[1]) == d["prova"]]


def corrigir(tipo: str, evento_id: str, dados: dict[str, Any], caminho: Path | None = None) -> dict[str, Any]:
    """O evento pela assinatura do documento (certidao.gravada) ou pela prova (certidao.contestada), quando há a tradução dele."""
    if tipo == "certidao.contestada" and "prova" not in dados:
        tabela = caminho or CONTESTACOES
        traduzida = mapa(tabela).get(evento_id)
        if traduzida is None and evento_id in mapa(tabela, "sem_prova"):
            traduzida = ("", "")                         # a certidão já saiu da produção: aqui o número é de outra, e nenhuma é tocada
        return dados | {"livro_id": traduzida[0], "prova": traduzida[1]} if traduzida else dados
    if tipo != "certidao.gravada" or dados.get("documento_sha256") or not isinstance(dados.get("documento_id"), int):
        return dados
    sha = mapa(caminho).get(evento_id)
    if not sha:
        return dados
    d = {k: v for k, v in dados.items() if k != "documento_id"}
    d["documento_sha256"] = sha
    return d


def _arquivos(pasta: Path, desde: str) -> list[Path]:
    out = []
    for a in sorted(Path(pasta).rglob("*.jsonl")):
        partes = a.relative_to(pasta).parts
        if len(partes) >= 4 and all(x.isdigit() for x in partes[:3]) and "-".join(partes[:3]) >= desde:
            out.append(a)
    return out


def gerar(biblioteca: str | Path, eventos: str | Path = "eventos", desde: str = DESDE_PADRAO, caminho: Path | None = None,
          agora: datetime | None = None) -> dict[str, Any]:
    """Uma vez, na produção: a tradução de cada certidao.gravada com número (sem assinatura) desde `desde`.

    Incremental e idempotente: o que já está na tabela não é refeito. Conclui sozinha quando a última certidão com número
    tem mais de 24 h (os emissores já gravam a assinatura) — daí em diante não lê mais nada."""
    p = Path(caminho or ARQUIVO)
    atual = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if atual.get("concluida_em"):
        return {"concluida_em": atual["concluida_em"], "eventos": len(atual.get("eventos") or {}), "novos": 0}
    traduz: dict[str, str] = dict(atual.get("eventos") or {})
    sem_documento: dict[str, int] = dict(atual.get("sem_documento") or {})
    con = sqlite3.connect(f"file:{Path(biblioteca)}?mode=ro", uri=True)
    novos, ultimo = 0, None
    try:
        for a in _arquivos(Path(eventos), desde):
            for ln in a.read_bytes().splitlines():
                if b'"certidao.gravada"' not in ln:
                    continue
                ev = json.loads(ln)
                d = ev.get("dados") or {}
                if ev.get("tipo") != "certidao.gravada" or d.get("documento_sha256") or not isinstance(d.get("documento_id"), int):
                    continue
                ultimo = max(ultimo or "", ev.get("em") or "")
                if ev["id"] in traduz or ev["id"] in sem_documento:
                    continue
                r = con.execute("SELECT sha256 FROM documento WHERE id = ?", (d["documento_id"],)).fetchone()
                if r and r[0]:
                    traduz[ev["id"]] = r[0]
                    novos += 1
                else:
                    sem_documento[ev["id"]] = d["documento_id"]
    finally:
        con.close()
    momento = agora or datetime.now(timezone.utc)
    saida: dict[str, Any] = {"o_que_e": "N-02 (25/11/2026): a assinatura do documento de cada certidão gravada com o número do banco "
                             "(a tradução que o gravador usa numa remontagem; a produção não muda)",
                             "desde": desde, "gerada_em": momento.isoformat(timespec="seconds"), "ultima_certidao_com_numero": ultimo,
                             "eventos": traduz, "sem_documento": sem_documento}
    if ultimo is None or datetime.fromisoformat(ultimo.replace("Z", "+00:00")) < momento - timedelta(hours=CONCLUIR_DEPOIS_H):
        saida["concluida_em"] = momento.isoformat(timespec="seconds")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(saida, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    _cache.pop(str(p), None)
    return {"eventos": len(traduz), "novos": novos, "sem_documento": len(sem_documento), "concluida_em": saida.get("concluida_em")}


def _contestacoes_antigas(eventos: Path, desde: str) -> Iterator[tuple[dict[str, Any], str | None]]:
    """Cada contestação só com o número e o livro a que ela pertence, dito pelo próprio histórico: a auditoria contesta as
    certidões de um livro e grava em seguida a ficha dele (`livro.decupado`), no mesmo arquivo."""
    for a in _arquivos(eventos, desde):
        bruto = a.read_bytes()
        if b'"certidao.contestada"' not in bruto:
            continue
        espera: list[dict[str, Any]] = []
        for ln in bruto.splitlines():
            if b'"certidao.contestada"' in ln:
                ev = json.loads(ln)
                if ev.get("tipo") == "certidao.contestada" and "prova" not in (ev.get("dados") or {}):
                    espera.append(ev)
            elif espera and b'"livro.decupado"' in ln:
                ev = json.loads(ln)
                if ev.get("tipo") == "livro.decupado":
                    yield from ((x, ev["dados"].get("livro_id") if x.get("modulo") == ev.get("modulo") else None) for x in espera)
                    espera = []
        yield from ((x, None) for x in espera)


def gerar_contestacoes(biblioteca: str | Path, eventos: str | Path = "eventos", desde: str = DESDE_PADRAO, caminho: Path | None = None,
                       agora: datetime | None = None) -> dict[str, Any]:
    """Uma vez, na produção: a prova de cada certidão contestada só pelo número. Só vale a tradução em que a certidão do número
    é do livro que o histórico diz; a que não confere fica em `sem_prova`, à vista, e nunca aponta para outro livro.

    Incremental e idempotente, como `gerar`; conclui sozinha 24 h depois da última contestação sem a prova."""
    p = Path(caminho or CONTESTACOES)
    atual = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if atual.get("concluida_em"):
        return {"concluida_em": atual["concluida_em"], "eventos": len(atual.get("eventos") or {}), "novos": 0}
    traduz: dict[str, list[str]] = dict(atual.get("eventos") or {})
    sem_prova: dict[str, int] = dict(atual.get("sem_prova") or {})
    con = sqlite3.connect(f"file:{Path(biblioteca)}?mode=ro", uri=True)
    novos, ultimo = 0, None
    try:
        for ev, livro in _contestacoes_antigas(Path(eventos), desde):
            ultimo = max(ultimo or "", ev.get("em") or "")
            if ev["id"] in traduz or ev["id"] in sem_prova:
                continue
            quem = identidade_da_certidao(con, ev["dados"]["id"])
            dito = ev["dados"].get("livro_id")               # as de 25 a 31/12/2026 já dizem o livro, o item e o valor
            if quem.get("prova") and (dito or livro) in (None, quem["livro_id"]):
                traduz[ev["id"]] = [quem["livro_id"], quem["prova"]]
                novos += 1
            elif not dito:                                   # com o livro dito, o gravador acha a certidão pelo item e pelo valor
                sem_prova[ev["id"]] = ev["dados"]["id"]
    finally:
        con.close()
    momento = agora or datetime.now(timezone.utc)
    saida: dict[str, Any] = {"o_que_e": "24/12/2026 (R62): o livro e a prova de cada certidão contestada só pelo número da linha "
                             "(a tradução que o gravador usa numa remontagem; a produção não muda)",
                             "desde": desde, "gerada_em": momento.isoformat(timespec="seconds"), "ultima_so_com_o_numero": ultimo,
                             "eventos": traduz, "sem_prova": sem_prova}
    if ultimo is None or datetime.fromisoformat(ultimo.replace("Z", "+00:00")) < momento - timedelta(hours=CONCLUIR_DEPOIS_H):
        saida["concluida_em"] = momento.isoformat(timespec="seconds")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(saida, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    _cache.pop(str(p), None)
    return {"eventos": len(traduz), "novos": novos, "sem_prova": len(sem_prova), "concluida_em": saida.get("concluida_em")}
