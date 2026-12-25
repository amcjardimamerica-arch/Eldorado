"""O Aprendizado avalia as decisões do Comandante (a etapa A4): quando o resultado aparece, cada decisão recebe a sua
recompensa, e a política do Comandante reaprende com ela na passagem seguinte.
  coleta: o motor escolhido trouxe achado aceito naquele dia (todo motor lê todo dia, então o resultado sempre aparece);
  interceptador: o destino do livro, se o voo autorizado (os passos das 2 h seguintes, até a próxima decisão do mesmo livro) trouxe
          algum item; sem item, 0 (R57, 24/12/2026);
  espiao: R48 (08/11/2026) — a missão autorizada achou algo e a família trouxe achado ACEITO na Biblioteca nas 24 h seguintes (a família
          que não voou nas 2 h seguintes não é avaliada: a recompensa fica vazia, com o motivo)."""

from __future__ import annotations

import sqlite3
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from functools import cached_property
from pathlib import Path
from typing import Any

ESPERA_DESTINO_DIAS = 14   # 17/11/2026 (C-06): o prazo para o livro ganhar destino; depois, sem destino, vale como arquivo (0,5)


def pelo_destino(livros: list, dest: dict, em: str, agora: datetime) -> tuple[float | None, str | None]:
    """C-06 (R57): a recompensa da decisão é o MELHOR destino entre os livros dos achados aceitos — Farol 1, arquivo com
    edição 0,7, arquivo 0,5, unido 0,2, descartado 0 (a avaliação gravava só 0 e 1). Sem achado aceito: 0. Livro ainda sem
    destino: espera ESPERA_DESTINO_DIAS dias (None, None) e, depois, vale 0,5."""
    if not livros:
        return 0.0, "nenhum achado aceito"
    sem_livro = [x for x in livros if not x]
    livros = [x for x in livros if x]
    if not livros and sem_livro:                    # aceito, mas o livro ainda não nasceu: espera como o livro sem destino
        livros = ["_sem_livro_"]
    vals = [dest[x] for x in livros if x in dest]
    if vals:
        return max(vals), f"{len(livros)} livro(s); o melhor destino vale {max(vals)}"
    if agora - datetime.fromisoformat(em) < timedelta(days=ESPERA_DESTINO_DIAS):
        return None, None
    return 0.5, f"{len(livros)} livro(s) sem destino em {ESPERA_DESTINO_DIAS} dias: vale como arquivo"


class Aceitos:
    """24/12/2026: os livros dos achados aceitos, por motor e dia e, no Espião, por família e dia, numa leitura só. A revisão das
    decisões dos últimos 30 dias refazia a busca no banco para cada uma (cerca de 20 mil): 30 s em toda passagem."""

    def __init__(self, bib: sqlite3.Connection):
        self._motor: dict[tuple[str, str], list] = defaultdict(list)
        self._familia: dict[tuple[str, str], list] = defaultdict(list)
        self.erro_motor = self.erro_familia = None
        try:
            for motor, dia, livro in bib.execute("SELECT motor, substr(encontrado_em, 1, 10), livro_id FROM achado WHERE decisao = 'aceito'"):
                self._motor[motor, dia].append(livro)
        except sqlite3.Error as e:
            self.erro_motor = e
        try:
            for familia, dia, livro in bib.execute("SELECT json_extract(dados, '$.familia'), substr(encontrado_em, 1, 10), livro_id FROM achado "
                                                   "WHERE motor = 'espiao' AND decisao = 'aceito'"):
                self._familia[familia, dia].append(livro)
        except sqlite3.Error as e:
            self.erro_familia = e

    def do_motor(self, motor: str, dia: str) -> list:
        if self.erro_motor:
            raise self.erro_motor
        return self._motor.get((motor, dia), [])

    def da_familia(self, familia: str, de: str, ate: str) -> list:
        """Os livros dos achados aceitos da família de um dia a outro, os dois incluídos."""
        if self.erro_familia:
            raise self.erro_familia
        d0 = date.fromisoformat(de)
        dias = ((d0 + timedelta(days=i)).isoformat() for i in range((date.fromisoformat(ate) - d0).days + 1))
        return [x for d in dias for x in self._familia.get((familia, d), [])]


class Missoes:
    """As missões do Espião por família, na ordem da hora, numa leitura só (24/12/2026: cada decisão pendente lia as 47 mil). A decisão vale pela
    missão que ela autorizou: a primeira da família nas 2 h seguintes (08/11/2026)."""

    def __init__(self, cer: sqlite3.Connection, aceitos: Aceitos):
        self._cer, self._aceitos = cer, aceitos

    @cached_property
    def _por_familia(self) -> dict[str, tuple[list[str], list[int]]]:
        por: dict[str, tuple[list[str], list[int]]] = defaultdict(lambda: ([], []))
        for familia, em, achados in self._cer.execute("SELECT familia, em, achados FROM espiao_missao ORDER BY em"):
            por[familia][0].append(em)
            por[familia][1].append(achados or 0)
        return por

    def valor(self, familia: str, em: str, dest: dict, agora: datetime) -> tuple[float | None, str | None] | None:
        """A recompensa e o motivo (R48): sem achado na missão, 0; com achado, o destino dos livros que a família trouxe nas 24 h da decisão (R57).
        (None, None) enquanto eles não têm destino; None se a família não voou. 25/12/2026: a revisão do destino esquecia a missão, e todo «0» de
        ontem virava acerto pelos achados das outras missões da família: 99,9% no mês, onde eram 11%. E o dia é o de Brasília, que é o do achado:
        pelo de Greenwich, a missão das 21h à meia-noite procurava os achados no dia seguinte ao deles."""
        horas, achados = self._por_familia.get(familia, ([], []))
        i, decidiu = bisect_right(horas, em), datetime.fromisoformat(em)
        if i == len(horas) or horas[i] > (decidiu + timedelta(hours=2)).isoformat():
            return None
        if not achados[i]:
            return 0.0, "a missão autorizada trouxe 0 achado(s)"
        de, ate = ((quando - timedelta(hours=3)).date().isoformat() for quando in (decidiu, decidiu + timedelta(hours=24)))
        try:
            livros = self._aceitos.da_familia(familia, de, ate)
        except sqlite3.Error:
            livros = []
        rec, motivo = pelo_destino(livros, dest, em, agora)
        return rec, motivo and f"a missão autorizada trouxe {achados[i]} achado(s); {motivo}"


class Voos:
    """24/12/2026 (R57): a autorização do Interceptador vale o destino do livro, se o voo trouxe item. Valia 1 quando o voo abria uma
    página, mesmo sem item nenhum. Os passos e as decisões de todos os livros vêm numa leitura só, na primeira decisão de voo."""

    def __init__(self, bib: sqlite3.Connection, cer: sqlite3.Connection):
        self._bib, self._cer = bib, cer

    @cached_property
    def _passos(self) -> dict[str, tuple[list[str], list[int]]]:
        por: dict[str, tuple[list[str], list[int]]] = defaultdict(lambda: ([], []))
        for livro, em, itens in self._bib.execute(
                "SELECT livro_id, em, COALESCE(json_extract(resultado, '$.ia.aceitas'), 0) + COALESCE(json_array_length(resultado, '$.ia.extratores'), 0) "
                "FROM tentativa WHERE ferramenta LIKE '%abordagem %' AND json_valid(resultado) ORDER BY em"):
            por[livro][0].append(em)
            por[livro][1].append(itens)
        return por

    @cached_property
    def _decisoes(self) -> dict[str, list[str]]:
        por: dict[str, list[str]] = defaultdict(list)
        for livro, em in self._cer.execute("SELECT alvo, em FROM comandante_decisao WHERE etapa = 'interceptador' ORDER BY em"):
            por[livro].append(em)
        return por

    def valor(self, livro: str, em: str, dest: dict, agora: datetime) -> tuple[float | None, str | None] | None:
        """A recompensa e o motivo pelos passos do voo: os das 2 h seguintes, até a próxima decisão do mesmo livro (dali em diante são do voo
        seguinte). (None, None) enquanto o livro não tem destino; None sem passo nenhum."""
        horas, itens = self._passos.get(livro, ([], []))
        decisoes = self._decisoes.get(livro, [])
        i = bisect_right(decisoes, em)
        ate = min([(datetime.fromisoformat(em) + timedelta(hours=2)).isoformat(), *decisoes[i:i + 1]])
        voo = itens[bisect_left(horas, em):bisect_left(horas, ate)]
        if not voo:
            return None
        if not sum(voo):
            return 0.0, f"{len(voo)} passo(s) do plano de voo, nenhum item"
        rec, motivo = pelo_destino([livro], dest, em, agora)
        return rec, motivo and f"{len(voo)} passo(s) do plano de voo, {sum(voo)} item(ns); {motivo}"


def avaliar(dados: Path, diario, agora: datetime | None = None) -> dict[str, int]:
    agora = agora or datetime.now(timezone.utc)
    bib = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    cer = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True)
    conta = {"avaliadas": 0, "acertos": 0, "sem_execucao": 0}
    try:
        if not cer.execute("SELECT 1 FROM sqlite_master WHERE name = 'comandante_decisao'").fetchone():
            return conta
        maduras = (agora - timedelta(hours=2)).isoformat()
        from ..comandante.destino import destinos
        dest = destinos(bib)                                # C-06 (R57): o destino final de cada livro
        aceitos, voos = Aceitos(bib), Voos(bib, cer)
        missoes = Missoes(cer, aceitos)
        for did, etapa, alvo, em in cer.execute(
            "SELECT id, etapa, alvo, em FROM comandante_decisao WHERE avaliada_em IS NULL AND em < ?", (maduras,)
        ):
            rec, resultado = None, None
            if etapa == "coleta":
                dia = em[:10]
                livros = aceitos.do_motor(alvo, dia)
                if em[:10] < agora.date().isoformat():
                    rec, resultado = pelo_destino(livros, dest, em, agora)       # C-06 (R57): pelo destino dos livros
                    if rec is None and resultado is None:
                        continue
            elif etapa == "espiao":
                # R48 (titular, 08/11/2026): a recompensa é o ACHADO ACEITO NOVO da família nas 24 h depois da decisão (o dia
                # da decisão e o seguinte), não «alguma missão, a qualquer tempo depois, achou algo» (mediana de 114 missões
                # por avaliação: 0,736 de «acerto» sem significado). Avalia só depois de passadas as 24 h.
                if datetime.fromisoformat(em) + timedelta(hours=24) <= agora:
                    valor = missoes.valor(alvo, em, dest, agora)
                    if valor is None:
                        resultado = "a família não voou nas 2 h depois da decisão: sem avaliação"
                        conta["sem_execucao"] += 1
                    else:
                        rec, resultado = valor
            elif etapa == "interceptador":
                valor = voos.valor(alvo, em, dest, agora)
                if valor is not None:
                    rec, resultado = valor
                elif em < (agora - timedelta(hours=24)).isoformat():
                    resultado = "o voo não registrou passos em 24 h: sem avaliação"
                    conta["sem_execucao"] += 1
            elif etapa == "passagem":  # a escolha de pular: a etapa rodou (em sombra) e não rendeu?
                from ..comandante.escolher import rendeu

                ex = None
                try:
                    import json as _j

                    ex = _j.loads(cer.execute("SELECT contexto FROM comandante_decisao WHERE id = ?", (did,)).fetchone()[0] or "{}").get("execucao")
                except (ValueError, TypeError):
                    ex = None
                p_ = cer.execute("SELECT estado, saida FROM execucao_passo WHERE execucao = ? AND no = ?", (ex, alvo)).fetchone() if ex else None
                if p_ and p_[0] == "concluido":
                    rec, resultado = (
                        (0.0, "a etapa rodou e rendeu: pular estaria errado")
                        if rendeu(p_[1])
                        else (1.0, "a etapa rodou e não rendeu: pular estava certo")
                    )
                elif p_ and p_[0] == "pulado":
                    rec, resultado = None, "pulada de verdade (a avaliação vem da próxima passagem em que ela rodar)"
            if resultado is None:
                continue
            diario.emitir(
                "comandante.avaliada",
                "aprendizado",
                {"id": did, "em": em, "etapa": etapa, "alvo": alvo,        # R62: a assinatura da decisão, que vale em qualquer banco
                 "resultado": resultado, "recompensa": rec, "avaliada_em": agora.isoformat(timespec="seconds")},
            )
            conta["avaliadas"] += 1
            conta["acertos"] += int(rec == 1.0)
        conta["reavaliadas"] = reavaliar(cer, bib, dest, diario, agora, aceitos=aceitos, voos=voos, missoes=missoes)     # C-06: o destino mudou
    finally:
        bib.close()
        cer.close()
    return conta


def comparacao(bib: sqlite3.Connection, cer: sqlite3.Connection, dias: int = 14, k: int = 8) -> dict[str, Any]:
    """O rendimento da POLÍTICA EM VIGOR do Comandante contra a ordem fixa, nos mesmos dias (a Sala mostra).

    10/11/2026 (parecer da Sala, passo 8): só as decisões da política em vigor (Thompson, desde 09/11; antes, 225 dos 233
    motor-dias da janela eram da política antiga e o mostrador mostrava −4 medindo o que já não decide) e, quando a decisão
    traz a probabilidade de inclusão de todos os motores, o VALOR ESPERADO da política no dia: a soma de probabilidade ×
    resultado sobre os motores lidos, dividida por 8 (todo motor lê todo dia, o resultado de cada um é conhecido) — a média
    das 8 escolhas sorteadas oscilava 6 a 7 pontos por acaso. Mantém a unidade motor-dia (08/11) e as referências: o sorteio
    de 8 motores e a REGRA SIMPLES (os 8 de maior taxa até a véspera), a que a política precisa superar para acionar."""
    import json as _json
    desde = (datetime.now(timezone.utc) - timedelta(days=dias)).date().isoformat()
    try:
        cols = {r[1] for r in cer.execute("PRAGMA table_info(comandante_decisao)")}
        filtro = " AND politica = 'thompson'" if "politica" in cols else ""          # (o Arquivo antigo, sem a política)
        decs = cer.execute(f"SELECT alvo, substr(em, 1, 10), {'contexto' if 'contexto' in cols else 'NULL'} FROM comandante_decisao "
                           f"WHERE etapa = 'coleta'{filtro} AND recompensa IS NOT NULL AND em >= ?", (desde,)).fetchall()
        escolhas = {(a, d) for a, d, _c in decs}
        inclusao: dict[str, dict[str, float]] = {}
        for _a, d, c in decs:
            if d in inclusao:
                continue
            try:
                inc = (_json.loads(c or "{}") or {}).get("inclusao") or {}
            except ValueError:
                inc = {}
            if inc:
                inclusao[d] = {m: float(p) for m, p in inc.items()}
        dias_ = sorted({d for _a, d in escolhas})
        lidos: dict[str, set[str]] = {}
        historico: dict[str, set[str]] = {}
        for m, d in cer.execute("SELECT DISTINCT motor, substr(inicio, 1, 10) FROM execucao_motor"):
            historico.setdefault(d, set()).add(m)
            if d in dias_:
                lidos.setdefault(d, set()).add(m)
        com_achado = {(m, d) for m, d in bib.execute("SELECT DISTINCT motor, substr(encontrado_em, 1, 10) FROM achado WHERE decisao = 'aceito'")}
    except sqlite3.Error:
        return {"comandante": None, "ordem_fixa": None, "decisoes": 0, "politica": "thompson", "unidade": "motor-dia"}
    cm = [(a, d) for a, d in escolhas if a in lidos.get(d, set())]
    # o valor esperado por dia (com a inclusão de todos) ou, sem ela, o realizado (as escolhas do dia)
    por_dia: list[float] = []
    for d in dias_:
        v = lidos.get(d, set())
        inc = inclusao.get(d)
        if inc and v:
            tot = sum(inc.get(m, 0.0) for m in v)
            if tot > 0:
                por_dia.append(sum(inc.get(m, 0.0) * ((m, d) in com_achado) for m in v) / tot)
                continue
        esc = [(a, x) for a, x in cm if x == d]
        if esc:
            por_dia.append(sum((a, x) in com_achado for a, x in esc) / len(esc))
    fixa_n = sum(len(v) for v in lidos.values())
    n_lido: dict[str, int] = {}
    n_ace: dict[str, int] = {}
    regra: list[bool] = []
    for d in sorted(historico):
        if d in lidos:
            top = sorted(lidos[d], key=lambda m: -((n_ace.get(m, 0) + 1) / (n_lido.get(m, 0) + 2)))[:k]
            regra += [(m, d) in com_achado for m in top]
        for m in historico[d]:
            n_lido[m] = n_lido.get(m, 0) + 1
            n_ace[m] = n_ace.get(m, 0) + int((m, d) in com_achado)
    sorteio = (sum(sum((m, d) in com_achado for m in v) / len(v) for d, v in lidos.items() if v) / len(lidos)) if lidos else None
    return {
        "comandante": round(sum(por_dia) / len(por_dia), 3) if por_dia else None,
        "comandante_realizado": round(sum((a, d) in com_achado for a, d in cm) / len(cm), 3) if cm else None,
        "ordem_fixa": round(sum((m, d) in com_achado for d, v in lidos.items() for m in v) / fixa_n, 3) if fixa_n else None,
        "regra_simples": round(sum(regra) / len(regra), 3) if regra else None,
        "sorteio": round(sorteio, 3) if sorteio is not None else None,
        "decisoes": len(cm),
        "dias": len(dias_),
        "dias_valor_esperado": sum(1 for d in dias_ if d in inclusao),
        "unidade": "motor-dia",
        "politica": "thompson",
    }


def no_avaliar(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem (o Aprendizado, A4): avalia as decisões maduras do Comandante."""
    dados = Path(parametros.get("dados", "dados"))
    if not ((dados / "cerebro.db").exists() and (dados / "biblioteca.db").exists()):
        return []
    return [avaliar(dados, contexto.diario)]


def reavaliar(cer: sqlite3.Connection, bib: sqlite3.Connection, dest: dict, diario, agora: datetime, dias: int = 30,
              aceitos: Aceitos | None = None, voos: Voos | None = None, missoes: Missoes | None = None) -> int:
    """17/11/2026 (C-06, R57: «a recompensa de um livro é revista quando o destino muda»): as decisões de coleta e dos pilotos
    avaliadas nos últimos `dias` dias são recalculadas pelo destino atual dos livros e regravadas quando o valor mudou."""
    desde = (agora - timedelta(days=dias)).isoformat()
    n = 0
    try:
        decisoes = cer.execute(
            "SELECT id, etapa, alvo, em, recompensa FROM comandante_decisao WHERE etapa IN ('coleta', 'espiao', 'interceptador') AND avaliada_em >= ? "
            "AND recompensa IS NOT NULL", (desde,)).fetchall()
    except sqlite3.Error:                            # o Cérebro sem as colunas da avaliação: nada a rever
        return 0
    aceitos, voos = aceitos or Aceitos(bib), voos or Voos(bib, cer)
    missoes = missoes or Missoes(cer, aceitos)
    for did, etapa, alvo, em, rec in decisoes:
        try:
            if etapa == "coleta":
                novo, motivo = pelo_destino(aceitos.do_motor(alvo, em[:10]), dest, em, agora)
            else:
                novo, motivo = (voos if etapa == "interceptador" else missoes).valor(alvo, em, dest, agora) or (None, None)
        except sqlite3.Error:
            continue
        if novo is None or abs(novo - float(rec)) < 1e-9:
            continue
        diario.emitir("comandante.avaliada", "aprendizado", {"id": did, "em": em, "etapa": etapa, "alvo": alvo, "recompensa": novo,
                                                             "resultado": f"reavaliada (o destino mudou): {motivo}",
                                                             "avaliada_em": agora.isoformat(timespec="seconds")})
        n += 1
    return n
