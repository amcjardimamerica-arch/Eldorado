"""O ciclo de vida dos alarmes (titular, 25/10/2026: a sala mostrava alarmes antigos, de causas já corrigidas, porque o
sistema abria alarmes e nada os fechava). A cada passagem, cada alarme aberto é conferido e fechado se a causa se resolveu:
  a falha de um nó          → o nó voltou a concluir depois do alarme
  a recusa de um evento     → "UNIQUE constraint failed": aquilo já estava no banco (a união, o livro, o achado): duplicata
  a carga acima de 85%      → as leituras do servidor depois do alarme estão abaixo de 85%
  o veredito recusado (R41) → o veredito daquele lote foi importado (08/11/2026: o de 05/11 ficava aceso para sempre)
  a entrega parcial (R41)   → os livros dela, os que faltavam e os que vieram, tiveram o veredito ou saíram da verificação (24/12/2026)
  o veredito fora do formato → foi entregue de novo e entrou, ou os livros do lote dele tiveram resposta (24/12/2026)
  10/11/2026 (parecer da Sala, passo 4): a carga do Comandante (comandante:carga), o motor preso além do orçamento que voltou
  a ler, o voo do Interceptador que caiu e o piloto voltou a voar, e a triagem aprendida recusada pela R41
O que não se resolveu continua aberto (e aceso na sala)."""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..nucleo import alarmes


def revisar(cer: sqlite3.Connection, expurgo: Path | None = None, bib: sqlite3.Connection | None = None) -> list[tuple[int, str]]:
    """Os alarmes resolvidos: [(o id, o motivo do fechamento)]."""
    volta = dict(cer.execute("SELECT no, MAX(em) FROM execucao_passo WHERE estado = 'concluido' GROUP BY no").fetchall())
    leituras = cer.execute("SELECT em, MAX(processador, memoria) FROM maquina ORDER BY em").fetchall() if \
        cer.execute("SELECT 1 FROM sqlite_master WHERE name = 'maquina'").fetchone() else []
    fechar = []
    for aid, modulo, msg, aberto in cer.execute("SELECT id, modulo, mensagem, aberto_em FROM alarme WHERE fechado_em IS NULL"):
        msg, aberto = msg or "", aberto or ""
        m = re.search(r"o nó ([a-z_]+) falhou", msg)
        if m and volta.get(m.group(1), "") > aberto:
            fechar.append((aid, f"o nó {m.group(1)} voltou a concluir"))
        elif modulo == "gravador" and "UNIQUE constraint failed" in msg:
            fechar.append((aid, "duplicata: aquilo já estava no banco"))
        elif expurgo is not None and (lt := re.search(r"recusado \(R41[^)]*\).*?do (lote-chrome-documentos-[\w-]+)", msg)) and \
                (como := _lote_resolvido(expurgo, lt.group(1))):
            fechar.append((aid, como))
        elif expurgo is not None and (fora := re.match(r"veredito (\S+?)(?:--[0-9a-f]{8})?\.json fora do formato", msg)) and \
                (_voltou_inteiro(expurgo if "documentos" in fora.group(1) else expurgo.parent, fora.group(1))):
            fechar.append((aid, f"o {fora.group(1)} foi entregue de novo, no formato, e entrou"))
        elif bib is not None and (cobrados := _da_entrega_recusada(cer, aid, msg)):
            # 24/12/2026 (R41): nada dela entrou. Só a parte que faltava não resolve: os que vieram na entrega recusada seguem à espera
            if not any(_ainda_devido(bib, x, aberto) for x in cobrados):
                fechar.append((aid, "os livros da entrega recusada do Chrome já tiveram resposta"))
        elif re.match(r"veredito (\S+ fora do formato: |de documentos recusado \(R41\): sem o 'lote')", msg) and \
                datetime.fromisoformat(aberto) < datetime.now(timezone.utc) - timedelta(days=3):
            # 24/12/2026: sem saber de quem ele tratava, não há resposta a esperar; o que ficou sem veredito já voltou ao Claude (R34: em 3 dias)
            fechar.append((aid, "o aviso ficou 3 dias à vista, e o que ficou sem resposta voltou ao Claude no Chrome"))
        elif modulo in ("governador", "comandante:carga") and "acima de 85%" in msg:
            # 10/11/2026 (parecer, passo 4): também o alarme do Comandante (o mesmo aviso, outro módulo): 12 abertos desde 28/10
            depois = [c for em, c in leituras if (em or "") > aberto]
            if depois and all((c or 0) < 0.85 for c in depois[-3:]):
                fechar.append((aid, "a carga voltou abaixo de 85%"))
        elif modulo == "regencia:coleta" and "preso(s) além do orçamento" in msg:
            # 10/11/2026 (parecer, passo 4): o motor abandonado numa passagem que depois voltou a ler sem erro
            nomes = [x.strip() for x in msg.rsplit(":", 1)[-1].split(",") if x.strip()]
            if nomes and all(_leu_depois(cer, n, aberto) for n in nomes):
                fechar.append((aid, f"o(s) motor(es) voltaram a ler sem erro: {', '.join(nomes)}"))
        elif modulo == "piloto:interceptador" and "falhou" in msg:
            # 10/11/2026 (parecer, passo 4): o voo que caiu, com voos avaliados depois dele (o piloto voltou a voar)
            if _voou_depois(cer, aberto):
                fechar.append((aid, "o Interceptador voltou a voar e os voos seguintes foram avaliados"))
        elif modulo == "piloto:espiao" and "falhou" in msg:
            # 26/11/2026 (manutenção da Sala): o voo permanente do Espião que caiu (TypeError «metadata_errors», 22/11) ficava
            # aceso para sempre; fecha quando o Espião pousou de um voo depois do alarme (o sinal «pousou» do piloto)
            if _espiao_pousou_depois(cer, aberto):
                fechar.append((aid, "o Espião voltou a voar e pousou depois do alarme"))
        elif modulo == "cartorio" and (rp := re.match(r"(\d+) livro\(s\) parado\(s\) na recepção .*?\((\d+) seguiram à preparação\)", msg)) \
                and rp.group(1) == rp.group(2):
            # 03/12/2026 (manutenção da Sala, al-8133): o aviso da recepção parada (C-10) já traz a solução — cada livro seguiu
            # à preparação na mesma passagem —, mas nada o fechava (aberto desde 26/11, sem repetir). Fecha quando todos os
            # livros listados seguiram; se algum ficou, segue aceso. Livro parado de novo abre um aviso novo.
            fechar.append((aid, f"os {rp.group(1)} livro(s) parados na recepção seguiram à preparação"))
        elif modulo == "pertinencia" and "item inválido separado" in msg and "conteúdo: {'lei': " in msg:
            # 03/12/2026 (al-8154): a marca do ato legislativo (já registrado na tabela de leis) não chega mais à Pertinência
            # como achado (pertinencia.no_decidir); o aviso antigo dela não tem mais causa. Outro item inválido segue aceso.
            fechar.append((aid, "a marca do ato legislativo não é mais decidida pela Pertinência (a lei já estava registrada)"))
        elif modulo == "remontagem" and datetime.fromisoformat(aberto) < datetime.now(timezone.utc) - timedelta(days=1):
            fechar.append((aid, "o aviso da remontagem dos bancos já ficou um dia à vista"))      # 24/12/2026: é informação, não falha
        elif modulo == "analise-externa" and "triagem-aprendida" in msg:
            # 10/11/2026 (parecer, passo 1; R53): a triagem do próprio sistema não passa mais pela conferência do Chrome (R41)
            fechar.append((aid, "a triagem aprendida é do sistema: a entrega completa do Chrome (R41) não se aplica a ela"))
    return fechar


def _lote_resolvido(expurgo: Path, lote: str) -> str | None:
    """O lote de documentos recusado que já se resolveu: a entrega inteira entrou ou, em 3 dias sem ela, ele foi substituído (24/12/2026, R34)."""
    if _voltou_inteiro(expurgo, f"veredito-{lote}"):
        return f"o veredito do {lote} foi importado"
    return f"o que seguia devido do {lote} voltou ao Claude em outro lote" if (expurgo / "substituidos" / f"{lote}.json").exists() else None


def _voltou_inteiro(pasta: Path, veredito: str) -> bool:
    """Há em importados/ uma entrega desse veredito que valeu. 24/12/2026: o recusado também vai a importados/, com a marca ao lado: o aviso
    da recusa se fechava com o próprio arquivo recusado, e o lote ficava sem resposta."""
    from ..cartorio.analise_externa import entrou, lote_do_veredito
    return any(entrou(p) and lote_do_veredito(p) == veredito.removeprefix("veredito-") for p in (pasta / "vereditos" / "importados").glob(f"{veredito}*.json"))


def _da_entrega_recusada(cer: sqlite3.Connection, aid: int, msg: str) -> list[str]:
    """Os livros da entrega parcial recusada: os que faltavam e os que vieram, guardados no alarme; no de antes de 24/12/2026, os 12 da mensagem.
    No veredito que não deu para ler, os livros do lote dele."""
    lista = re.search(r"entrega parcial do .*?faltam \d+ livro\(s\): (.+)", msg)
    if not lista and " fora do formato: " not in msg:
        return []
    guardados = cer.execute("SELECT rastro FROM alarme WHERE id = ?", (aid,)).fetchone()[0]
    return (guardados or "").split() or ([x.strip(" …") for x in lista.group(1).split(",")] if lista else [])


def _ainda_devido(bib: sqlite3.Connection, livro: str, desde: str) -> bool:
    """O livro cobrado do Chrome segue devido: vivo, numa etapa sem decisão (a conta de `conferir_completo`) e sem veredito desde a cobrança."""
    from ..cartorio.analise_externa import DECISIVAS_NAO, PENDENTES
    r = bib.execute("SELECT l.situacao, p.fase FROM livro l JOIN passaporte p ON p.livro_id = l.id WHERE l.id = ?", (livro,)).fetchone()
    if r is None or r[0] in ("excluido", "unido") or r[1] not in PENDENTES:
        return False
    depois = bib.execute("SELECT decisao FROM veredito WHERE livro_id = ? AND em >= ?", (livro, desde)).fetchall()
    return all(str(d or "").strip().lower() in DECISIVAS_NAO for (d,) in depois)


def _leu_depois(cer: sqlite3.Connection, motor: str, desde: str) -> bool:
    try:
        return cer.execute("SELECT 1 FROM execucao_motor WHERE motor = ? AND inicio > ? AND fim IS NOT NULL AND erro IS NULL LIMIT 1",
                           (motor, desde)).fetchone() is not None
    except sqlite3.Error:
        return False


def _voou_depois(cer: sqlite3.Connection, desde: str) -> bool:
    try:
        return cer.execute("SELECT 1 FROM comandante_decisao WHERE etapa = 'interceptador' AND em > ? AND recompensa IS NOT NULL LIMIT 1",
                           (desde,)).fetchone() is not None
    except sqlite3.Error:
        return False


def _espiao_pousou_depois(cer: sqlite3.Connection, desde: str) -> bool:
    try:
        return cer.execute("SELECT 1 FROM medicao WHERE marcador = 'piloto:espiao' AND em > ? AND motivo LIKE 'pousou%' LIMIT 1",
                           (desde,)).fetchone() is not None
    except sqlite3.Error:
        return False


def no_revisar_alarmes(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem (o início): fecha os alarmes cuja causa se resolveu."""
    p = Path(parametros.get("dados", "dados")) / "cerebro.db"
    if not p.exists():
        return [{"fechados": 0}]
    livros = p.with_name("biblioteca.db")
    cer = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    bib = sqlite3.connect(f"file:{livros}?mode=ro", uri=True) if livros.exists() else None
    try:
        resolvidos = revisar(cer, Path(parametros.get("expurgo", "verificacao/expurgo")), bib)
        alarmes.fechar(contexto.diario, "revisao", cer, [aid for aid, _motivo in resolvidos])
    finally:
        cer.close()
        if bib is not None:
            bib.close()
    return [{"fechados": len(resolvidos)}]
