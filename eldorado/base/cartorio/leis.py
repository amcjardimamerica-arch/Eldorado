"""17/11/2026 (C-21): o acompanhamento das leis — as 27 leis tinham a mesma data de atualização (22/10, a importação) e nada
conferia o andamento. A cada passagem, até LIMITE leis com link oficial e sem conferência há DIAS dias são lidas pela escada:
a página diz se a lei está revogada; a situação e a data são gravadas (lei.registrada)."""
from __future__ import annotations

import re
import sqlite3
import zlib
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

LIMITE, DIAS = 5, 7
# 25/12/2026: a ementa importada dizia que a Lei 14.260 era do esporte; ela trata da reciclagem (conferida no Planalto)
EMENTA_CERTA = {"lei-14260-2021": "Lei 14.260/2021: incentivos à indústria da reciclagem (artigo 4º alterado pela Lei Complementar 222/2025)"}
REVOGADA = re.compile(r"(?i)\b(revogad[ao]|revoga[çc][ãa]o total)\b")


ORCAMENTO_S, LIMITE_LEI_S = 120.0, 30.0   # 23/11/2026 (C-06): o acompanhamento das leis com prazo (sem ele, 2 h 55 presas no nó)
_tentadas: dict[str, str] = {}             # a lei → o dia da última tentativa neste processo (24/12/2026)


def _ler_com_limite(ler: Callable[[str], str | None], url: str, limite_s: float) -> str | None:
    """A leitura da lei com tempo limite: a que não responde segue sozinha em segundo plano e fica para a próxima passagem."""
    import threading
    saida: dict = {}

    def _ler():
        try:
            saida["t"] = ler(url)
        except Exception as e:  # noqa: BLE001
            saida["e"] = e
    t = threading.Thread(target=_ler, daemon=True)
    t.start()
    t.join(limite_s)
    if t.is_alive():
        raise TimeoutError(f"a lei não respondeu em {limite_s:.0f} s")
    if "e" in saida:
        raise saida["e"]
    return saida.get("t")


def acompanhar(con: sqlite3.Connection, diario, ler: Callable[[str], str | None], agora: datetime | None = None,
               orcamento_s: float = ORCAMENTO_S, limite_lei_s: float = LIMITE_LEI_S,
               so_na_hora: bool = False, normas: str | None = None) -> dict[str, Any]:
    """`so_na_hora` (22/12/2026): cada lei só é tentada na sua hora do dia. Duas leis cujo site não responde eram tentadas
    em TODA passagem e gastavam 60 s cada vez (57 passagens por dia). 24/12/2026: e uma só vez nessa hora (as passagens da
    mesma hora tentavam de novo, até 7 vezes, 30 s cada). `normas` (23/12/2026, R68): a pasta em que fica a impressão digital
    do texto (farol/normas.py); a redação que mudou é avisada."""
    agora = agora or datetime.now(timezone.utc)
    corte = (agora - timedelta(days=DIAS)).isoformat()
    try:
        leis = con.execute("SELECT id, esfera, numero, ementa, situacao, link_oficial FROM lei WHERE link_oficial IS NOT NULL AND link_oficial <> '' "
                           "AND COALESCE(atualizada_em, '') < ? ORDER BY atualizada_em", (corte,)).fetchall()
        if so_na_hora:
            hoje = agora.date().isoformat()
            leis = [x for x in leis if zlib.crc32(str(x[0]).encode()) % 24 == agora.hour and _tentadas.get(x[0]) != hoje]
        leis = leis[:LIMITE]
        sem_link = con.execute("SELECT COUNT(*) FROM lei WHERE link_oficial IS NULL OR link_oficial = ''").fetchone()[0]
    except sqlite3.Error:
        return {"conferidas": 0}
    import time
    lidas: dict[str, str] = {}
    feitas, mudaram, adiadas, fim = 0, [], 0, time.monotonic() + orcamento_s
    for lid, esfera, numero, ementa, situacao, link in leis:
        restante = fim - time.monotonic()
        if restante <= 1:                           # C-06: o orçamento acabou — as demais ficam para a próxima passagem
            adiadas += 1
            continue
        _tentadas[lid] = agora.date().isoformat()
        try:
            texto = _ler_com_limite(ler, link, min(limite_lei_s, restante)) or ""
        except Exception:  # noqa: BLE001 — a lei que não abriu (ou não respondeu a tempo) fica para a próxima passagem
            adiadas += 1
            continue
        if not texto:
            continue
        nova = "revogada" if REVOGADA.search(texto[:4000]) else (situacao if situacao and situacao != "revogada" else "vigente")
        diario.emitir("lei.registrada", "cartorio", {"id": lid, "esfera": esfera, "numero": numero, "ementa": EMENTA_CERTA.get(lid, ementa), "situacao": nova,
                                                     "link_oficial": link, "atualizada_em": agora.isoformat(timespec="seconds")})
        feitas += 1
        lidas[lid] = texto
        if nova != situacao:
            mudaram.append(f"{numero or lid}: {situacao} → {nova}")
    if normas is not None and lidas:
        from ..farol.normas import registrar
        nome = {x[0]: x[2] or x[0] for x in leis}
        mudaram += [f"{nome[i]}: a redação mudou" for i in registrar(normas, lidas, agora.date().isoformat())]
    return {"conferidas": feitas, "mudaram": mudaram, "leis_sem_link": sem_link, "adiadas": adiadas}
