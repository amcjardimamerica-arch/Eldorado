"""O ciclo de aprendizado: temporário (30 dias) → permanente, se funcionou; arquivado, se falhou; vencido, sai.

O uso e o resultado decidem (conceito do Hermes: skills com contagem de uso e resultado). Nada da Biblioteca é
tocado: o temporário vive só no Cérebro.
"""
from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from ..nucleo.eventos import Diario, agora


class Aprendizado:
    def __init__(self, diario: Diario, retencao_dias: int = 30, usos_minimos: int = 3, promover_se: float = 0.7, arquivar_se: float = 0.3):
        if not 1 <= retencao_dias <= 30:
            raise ValueError("o temporário dura de 1 a 30 dias")
        self.diario, self.retencao = diario, retencao_dias
        self.usos_minimos, self.promover_se, self.arquivar_se = usos_minimos, promover_se, arquivar_se

    def registrar(self, modulo: str, o_que: str, evidencia: str | None = None, quando: datetime | None = None) -> dict[str, Any]:
        q = quando or datetime.now(timezone.utc)
        dados = {"modulo": modulo, "o_que": o_que, "evidencia": evidencia, "usos": 0, "resultado": None,
                 "criado_em": q.isoformat(), "expira_em": (q + timedelta(days=self.retencao)).isoformat()}
        self.diario.emitir("aprendizado.registrado", "aprendizado", dados)
        return dados

    def usar(self, id: int, usos: int, resultado: float) -> None:
        self.diario.emitir("aprendizado.usado", "aprendizado", {"id": id, "usos": usos, "resultado": resultado})

    def avaliar(self, temporarios: list[dict[str, Any]], quando: datetime | None = None) -> dict[str, list[int]]:
        """Decide o destino de cada temporário. Devolve os ids promovidos, arquivados e vencidos."""
        q = quando or datetime.now(timezone.utc)
        saida: dict[str, list[int]] = {"promovidos": [], "arquivados": [], "vencidos": []}
        for t in temporarios:
            usos, resultado = t.get("usos") or 0, t.get("resultado")
            if usos >= self.usos_minimos and resultado is not None and (resultado >= self.promover_se or resultado <= self.arquivar_se):
                arquivado = resultado <= self.arquivar_se
                self.diario.emitir("aprendizado.promovido", "aprendizado", {
                    "modulo": t.get("modulo"), "o_que": t["o_que"], "promovido_em": q.isoformat(), "origem_temporario": t["id"],
                    "medicao_que_provou": f"{usos} usos, resultado {resultado:.2f}", "arquivado": int(arquivado)})
                self.diario.emitir("aprendizado.expirado", "aprendizado", {"id": t["id"]})
                saida["arquivados" if arquivado else "promovidos"].append(t["id"])
            elif _data(t["expira_em"]) <= q:
                self.diario.emitir("aprendizado.expirado", "aprendizado", {"id": t["id"]})
                saida["vencidos"].append(t["id"])
        return saida


def _data(texto: str) -> datetime:
    """30/10/2026: a data sem fuso horário é lida como UTC (um aprendizado gravado sem fuso fazia o nó 'aprender' falhar —
    'can't compare offset-naive and offset-aware datetimes' — e a passagem inteira terminava em erro, a cada 2 minutos)."""
    d = datetime.fromisoformat(str(texto))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


# 31/12/2026 (parecer dos motores: 2.931 lições guardadas e nenhuma usada por programa; elas venciam em 30 dias). A primeira lição que o
# sistema usa sozinho: o domínio de que o Claude descartou 3 livros ou mais do Espião, sem um único aproveitado (de motor nenhum).
#   o uso: a pista desse domínio é aberta por ÚLTIMO na missão — nunca é barrada, e nada some;
#   a prova: a lição tem o ciclo do aprendizado — «usos» são os livros do domínio julgados DEPOIS dela, e «resultado», a fração que o
#   Claude também descartou. Com 3 usos, vira permanente (70% ou mais) ou é arquivada (30% ou menos);
#   a volta: um só livro aproveitado tira o domínio da lista no mesmo dia.
# No histórico: as lições de até 17/12 acertaram os 6 julgamentos seguintes; as de até 05/12, só 1 de 6 (vieram 4 editais já encerrados e 1
# arquivado). É por isso que a lição só muda a ORDEM e se desfaz com um acerto; ela não serve para barrar.
LICAO_FRIO, MARCA_FRIOS, FRIO_MIN = "domínio frio do Espião: ", "espiao:frios", 3


def _julgados(bib: sqlite3.Connection) -> dict[str, dict[str, tuple[str, bool, bool]]]:
    """domínio → livro → (quando foi julgado, se foi descartado, se veio do Espião), pelo último veredito do Claude ou da titular."""
    ultimo: dict[str, tuple[str, str]] = {}
    for lid, dec, em in bib.execute("SELECT livro_id, decisao, em FROM veredito WHERE origem IN ('chrome', 'titular') ORDER BY em, id"):
        ultimo[lid] = (dec, str(em))
    no_farol = {r[0] for r in bib.execute("SELECT livro_id FROM passaporte WHERE fase = 'farol'")}
    saida: dict[str, dict[str, tuple[str, bool, bool]]] = defaultdict(dict)
    for lid, motor, link in bib.execute("SELECT livro_id, motor, link_divulgacao FROM achado WHERE livro_id IS NOT NULL"):
        if lid not in ultimo and lid not in no_farol:
            continue
        dec, em = ultimo.get(lid, ("valido", ""))
        dom = (urlsplit(str(link or "")).hostname or "").lower().removeprefix("www.")
        if dom:
            antes = saida[dom].get(lid)
            saida[dom][lid] = (em, dec == "descartar" and lid not in no_farol, motor == "espiao" or bool(antes and antes[2]))
    return saida


def usar_licoes(bib: sqlite3.Connection, cer: sqlite3.Connection, diario: Diario, quando: datetime | None = None) -> dict[str, Any] | None:
    """Uma vez por dia: a lista dos domínios frios, as lições novas e a conta de cada lição já em uso."""
    q = quando or datetime.now(timezone.utc)
    ult = cer.execute("SELECT MAX(em) FROM medicao WHERE marcador = ?", (MARCA_FRIOS,)).fetchone()[0]
    if ult and q - _data(ult) < timedelta(hours=24):
        return None
    from ...motores.pilotos.espiao import FORA, GOVERNO
    dom = _julgados(bib)
    frios = {}
    for d, livros in dom.items():
        do_espiao = sorted(lid for lid, (_em, _desc, esp) in livros.items() if esp)
        if len(do_espiao) >= FRIO_MIN and all(desc for _em, desc, _e in livros.values()) and not (GOVERNO.search(d) or FORA.search(d)):
            frios[d] = do_espiao
    a = Aprendizado(diario)
    vivas: set[str] = set()
    medidas = 0
    for id_, o_que, usos, resultado, criado in cer.execute(
            "SELECT id, o_que, usos, resultado, criado_em FROM aprendizado_temporario WHERE modulo = 'espiao' AND o_que LIKE ?",
            (LICAO_FRIO + "%",)).fetchall():
        d = o_que.removeprefix(LICAO_FRIO)
        vivas.add(d)
        depois = [desc for em, desc, _e in dom.get(d, {}).values() if em and _data(em) > _data(criado)]
        novo = (len(depois), round(sum(depois) / len(depois), 3) if depois else None)
        if depois and novo != (usos, resultado):
            a.usar(id_, *novo)
            medidas += 1
    for id_, o_que in cer.execute("SELECT id, o_que FROM aprendizado_permanente WHERE modulo = 'espiao' AND arquivado = 0 AND o_que LIKE ?",
                                  (LICAO_FRIO + "%",)).fetchall():
        d = o_que.removeprefix(LICAO_FRIO)
        vivas.add(d)
        if d not in frios:                               # apareceu um livro aproveitado: a lição permanente é arquivada
            diario.emitir("aprendizado.arquivado", "aprendizado", {"id": id_, "arquivado": 1})
    novas = sorted(set(frios) - vivas)
    for d in novas:
        a.registrar("espiao", LICAO_FRIO + d, json.dumps({"descartados pelo Claude": len(frios[d]), "aproveitados": 0, "livros": frios[d][:10]},
                                                        ensure_ascii=False), q)
    diario.emitir("medicao.registrada", "aprendizado", {"marcador": MARCA_FRIOS, "nivel": "componente", "em": q.isoformat(), "valor": len(frios),
                                                        "motivo": json.dumps({d: len(v) for d, v in sorted(frios.items())}, ensure_ascii=False)})
    return {"frios": len(frios), "novas": len(novas), "medidas": medidas}


def dominios_frios(cer: sqlite3.Connection) -> set[str]:
    """A lista mais recente (o Espião a lê); vazia sem o Cérebro ou sem a medida."""
    try:
        r = cer.execute("SELECT motivo FROM medicao WHERE marcador = ? ORDER BY em DESC LIMIT 1", (MARCA_FRIOS,)).fetchone()
        return set(json.loads(r[0])) if r and r[0] else set()
    except (sqlite3.Error, ValueError):
        return set()


def no_aprendizado(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    p = Path(parametros.get("dados", "dados")) / "cerebro.db"
    temporarios: list[dict[str, Any]] = []
    if p.exists():
        con = sqlite3.connect(p)
        con.row_factory = sqlite3.Row
        try:
            temporarios = [dict(r) for r in con.execute("SELECT * FROM aprendizado_temporario")]
        finally:
            con.close()
    r = Aprendizado(contexto.diario).avaliar(temporarios)
    # 06/11/2026 (titular): o ciclo dos pilotos a cada 100 (missões do Espião; erros do Interceptador), pelo resultado real
    ciclo_feito: dict[str, Any] = {}
    b = Path(parametros.get("dados", "dados")) / "biblioteca.db"
    if p.exists() and b.exists():
        from .ciclo_pilotos import ciclo
        bib = sqlite3.connect(f"file:{b}?mode=ro", uri=True)
        cer = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
        try:
            ciclo_feito = ciclo(bib, cer, contexto.diario)
            from ..comandante.descartes import gravar_diario  # K3 (R57): as classes dos descartes e a lista de ruído
            gravar_diario(bib, cer, contexto.diario)
            usar_licoes(bib, cer, contexto.diario)               # 31/12/2026: as lições do Claude que o Espião usa
        except (sqlite3.Error, ValueError) as e:                 # 31/12/2026: uma data estranha num veredito não para a passagem
            ciclo_feito = {"erro": f"{type(e).__name__}: {str(e)[:120]}"}
        finally:
            bib.close()
            cer.close()
    return [{k: len(v) for k, v in r.items()} | {"avaliados": len(temporarios), "em": agora(), "ciclo_pilotos": list(ciclo_feito)}]
