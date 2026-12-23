"""A análise (fase F9 do plano): a previsão da próxima abertura, o calendário e a história de cada livro.

A previsão: das aberturas do PROGRAMA em anos anteriores (programas.py: as edições ficam em livros diferentes, pela R22; as
datas de todas servem), o mês provável da próxima edição; o alerta 30 dias antes; a confiança cresce com os anos que abriram
no mesmo mês; com uma edição só, sem previsão. Vale para os livros que esperam a próxima edição (no arquivo) e para os
encerrados; nunca é certidão: é previsão, e o livro diz isso. Na época de cada programa, o Espião o procura (R57: «prever»).
"""
from __future__ import annotations

import sqlite3
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .programas import DEPOIS, INTERVALO_MIN, edicoes_do_chrome, esperada, na_epoca, nome_para_busca, objetivos, programas, um_por_nome

ALERTA_DIAS = 30


def _data(t: str | None) -> date | None:
    if not t:
        return None
    try:
        return date.fromisoformat(str(t)[:10])
    except ValueError:
        return None


def aberturas(con: sqlite3.Connection) -> dict[str, list[date]]:
    """As datas em que cada livro abriu: o início das inscrições e a publicação dos achados (uma por ano)."""
    por: dict[str, list[date]] = defaultdict(list)
    for lid, ini in con.execute("SELECT livro_id, inscricao_inicio FROM livro_dados WHERE inscricao_inicio IS NOT NULL"):
        if (d := _data(ini)):
            por[lid].append(d)
    # 17/11/2026 (C-08, R57): só a publicação — a data em que o motor ACHOU não é a abertura de uma edição
    for lid, pub in con.execute("SELECT livro_id, publicado_em FROM achado WHERE livro_id IS NOT NULL"):
        if (d := _data(pub)):
            por[lid].append(d)
    saida = {}
    for lid, ds in por.items():
        por_ano: dict[int, date] = {}
        for d in sorted(ds):
            por_ano.setdefault(d.year, d)                       # a primeira data de cada ano: a abertura daquela edição
        saida[lid] = sorted(por_ano.values())
    return saida


SEM_BASE = {"proxima_abertura_prevista": None, "alerta_em": None, "confianca": 0.0, "anos": []}


def prever(datas: list[date], hoje: date | None = None) -> dict[str, Any] | None:
    hoje = hoje or date.today()
    if not datas:
        return None
    if len({d.year for d in datas}) < 2 and (max(datas) - min(datas)).days < INTERVALO_MIN:
        # 17/11/2026 (C-08, R57: «a previsão só vale com datas de edições anteriores»): uma edição só é «sem base» — sem
        # data, sem alerta (2.156 previsões tinham data e alerta com uma data só)
        return SEM_BASE
    meses = [d.month for d in datas]
    dia = int(statistics.median(d.day for d in datas))
    mes = statistics.mode(reversed(meses))                    # no empate (dezembro e janeiro), vale o mês da última edição
    ano = hoje.year if date(hoje.year, mes, min(dia, 28)) > hoje else hoje.year + 1
    prevista = date(ano, mes, min(dia, 28))
    iguais = sum(1 for m in meses if abs(m - mes) <= 1 or abs(m - mes) == 11)
    confianca = round(min(0.95, 0.35 + 0.2 * (iguais - 1)) if len(datas) > 1 else 0.3, 2)
    return {"proxima_abertura_prevista": prevista.isoformat(), "alerta_em": (prevista - timedelta(days=ALERTA_DIAS)).isoformat(),
            "confianca": confianca, "anos": sorted({d.year for d in datas})}



def _sem_mecanismo(con: sqlite3.Connection) -> str:
    """R60: o filtro do mecanismo, quando a Biblioteca já tem o tipo do livro (versão 16)."""
    try:
        tem = "tipo_livro" in {r[1] for r in con.execute("PRAGMA table_info(livro_dados)")}
    except sqlite3.Error:
        tem = False
    return " AND COALESCE(d.tipo_livro, '') <> 'mecanismo'" if tem else ""

def calcular(con: sqlite3.Connection, diario, hoje: date | None = None, cerebro: sqlite3.Connection | None = None) -> dict[str, int]:
    """A previsão dos livros que esperam a próxima edição (o arquivo) e dos encerrados; o evento previsao.calculada."""
    hoje = hoje or date.today()
    alvo = {r[0] for r in con.execute("SELECT p.livro_id FROM passaporte p JOIN livro_dados d ON d.livro_id = p.livro_id "
                                      "JOIN livro l ON l.id = p.livro_id WHERE (p.fase = 'arquivo' OR d.situacao_prazo = 'encerrada') "
                                      "AND l.situacao NOT IN ('excluido', 'unido')" + _sem_mecanismo(con))}
    # C-08: nada de previsão para livro morto; C-24 (R60): nem para o mecanismo (acompanha-se a lei, não as edições)
    mortos = {r[0] for r in con.execute("SELECT v.livro_id FROM previsao v JOIN livro l ON l.id = v.livro_id "
                                        "LEFT JOIN livro_dados d ON d.livro_id = v.livro_id "
        "WHERE (l.situacao IN ('excluido', 'unido')" + (" OR d.tipo_livro = 'mecanismo'" if _sem_mecanismo(con) else "") +
        ") AND v.proxima_abertura_prevista IS NOT NULL")}
    ab, prog = aberturas(con), programas(con, hoje)
    do_programa = {lid: p["edicoes"] for p in prog if len(p["edicoes"]) > 1 for lid in p["livros"]}
    do_chrome = edicoes_do_chrome(con)
    motores = defaultdict(set)
    for lid, m in con.execute("SELECT livro_id, motor FROM achado WHERE livro_id IS NOT NULL"):
        motores[lid].add(m)
    feitas = 0
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    atuais = {r[0]: (r[1], r[2], r[3]) for r in con.execute("SELECT livro_id, proxima_abertura_prevista, alerta_em, confianca FROM previsao")}
    for lid in sorted(alvo):
        # 23/12/2026: as datas são as do programa (todas as edições); sem ele, as que o Chrome leu na fonte ou as do livro
        datas = do_programa.get(lid) or do_chrome.get(lid) or ab.get(lid, [])
        p = prever(datas, hoje)
        if p is None:
            # nenhuma data de edição: a previsão antiga, feita da data em que o motor ACHOU o livro, sai (398 das 490 em 23/12)
            if not (lid in atuais and atuais[lid][0]):
                continue
            p = SEM_BASE
        if atuais.get(lid) == (p["proxima_abertura_prevista"], p["alerta_em"], p["confianca"]):
            continue                                      # só grava quando a previsão muda (antes: a mesma, a cada passagem)
        # a marca do Chrome fica com as datas dele: a próxima passagem as lê de novo (sem ela, a edição lida na fonte se perdia)
        quem = "claude no chrome (edições anteriores)" if lid in do_chrome else ", ".join(sorted(motores.get(lid, [])))
        diario.emitir("previsao.calculada", "analise", {"livro_id": lid, "motores_que_encontraram": quem,
                                                        "datas_encontrado": ", ".join(d.isoformat() for d in (do_chrome.get(lid) or datas)),
                                                        "proxima_abertura_prevista": p["proxima_abertura_prevista"], "alerta_em": p["alerta_em"],
                                                        "confianca": p["confianca"], "calculada_em": agora})
        feitas += 1
    for lid in sorted(mortos):                          # C-08: a previsão do livro excluído ou unido é esvaziada
        diario.emitir("previsao.calculada", "analise", {"livro_id": lid, "motores_que_encontraram": "", "datas_encontrado": "",
                                                        "proxima_abertura_prevista": None, "alerta_em": None, "confianca": 0.0, "calculada_em": agora})
    buscas = 0
    if cerebro is not None:                             # R57 (a finalidade «prever»): na época do programa, o Espião o procura
        try:
            ja = {r[0] for r in cerebro.execute("SELECT id FROM espiao_objetivo WHERE id LIKE 'epoca:%'")}
            for o in objetivos(prog, hoje, ja):
                diario.emitir("espiao.objetivo", "analise", o)
                buscas += 1
        except sqlite3.Error:                           # o Cérebro de um esquema antigo: sem a fila de objetivos
            pass
    return {"livros_esperando": len(alvo), "previsoes": feitas, "esvaziadas_de_livro_morto": len(mortos), "buscas_na_epoca": buscas}


def proximas(con: sqlite3.Connection, hoje: date | None = None, dias: int = 150) -> list[dict[str, Any]]:
    """Para a tela: os programas que devem abrir nos próximos meses, em ordem de data. `base` = quantas edições sustentam a data;
    com uma só não há previsão (R57): a linha diz quando foi a última e que a busca volta naquela época."""
    hoje = hoje or date.today()
    saida = []
    for p in um_por_nome(programas(con, hoje), hoje):
        if p["uf"] not in (None, "", "BR", "GO"):
            continue
        alvo = esperada(p["edicoes"], hoje)
        if (alvo - p["edicoes"][-1]).days < INTERVALO_MIN or alvo < hoje - timedelta(days=DEPOIS):
            alvo = alvo.replace(year=alvo.year + 1)
        if alvo > hoje + timedelta(days=dias):
            continue
        saida.append({"data": alvo.isoformat(), "livro_id": p["livro"], "titulo": nome_para_busca(p["titulo"], 18), "base": len(p["edicoes"]),
                      "edicoes": [d.isoformat() for d in p["edicoes"]], "buscando": na_epoca(p, hoje) is not None})
    return sorted(saida, key=lambda x: (x["data"], x["titulo"]))


def calendario(con: sqlite3.Connection, hoje: date | None = None, dias: int = 365) -> list[dict[str, Any]]:
    """As abertas (o prazo) e as previstas (a próxima abertura), em ordem de data."""
    hoje = hoje or date.today()
    ate = (hoje + timedelta(days=dias)).isoformat()
    itens = [{"data": f, "tipo": "encerramento", "livro_id": i, "titulo": t} for i, t, f in con.execute(
        "SELECT l.id, l.titulo, d.inscricao_fim FROM livro l JOIN livro_dados d ON d.livro_id = l.id WHERE d.situacao_prazo = 'aberta' "
        "AND d.inscricao_fim >= ? AND l.situacao NOT IN ('excluido', 'unido')", (hoje.isoformat(),))]
    itens += [{"data": p, "tipo": "abertura prevista", "livro_id": i, "titulo": t, "alerta_em": a, "confianca": c} for i, t, p, a, c in con.execute(
        "SELECT l.id, l.titulo, v.proxima_abertura_prevista, v.alerta_em, v.confianca FROM previsao v JOIN livro l ON l.id = v.livro_id "
        "WHERE v.proxima_abertura_prevista BETWEEN ? AND ? AND v.confianca > 0 AND l.situacao NOT IN ('excluido', 'unido')",
        (hoje.isoformat(), ate))]                         # C-08: só a previsão com base, de livro vivo
    return sorted(itens, key=lambda x: x["data"])


def historia(con: sqlite3.Connection, lid: str) -> list[dict[str, Any]]:
    """A história do livro: os achados, as certidões, as passagens, os relatórios e as transferências, em ordem."""
    linhas = []
    for em, m, t in con.execute("SELECT encontrado_em, motor, titulo FROM achado WHERE livro_id = ?", (lid,)):
        linhas.append({"em": em, "o_que": f"achado pelo motor {m}", "detalhe": t})
    for em, i, s, v in con.execute("SELECT em, item, situacao, valor FROM certidao WHERE livro_id = ?", (lid,)):
        linhas.append({"em": em, "o_que": f"certidão {s}: {i}", "detalhe": v})
    for em, de, para, por in con.execute("SELECT em, de, para, autorizado_por FROM passagem WHERE livro_id = ?", (lid,)):
        linhas.append({"em": em, "o_que": f"passagem {de or 'início'} → {para}", "detalhe": por})
    for em, fase, gerou in con.execute("SELECT em, fase, gerou FROM relatorio_etapa WHERE livro_id = ?", (lid,)):
        linhas.append({"em": em, "o_que": f"relatório da etapa {fase}", "detalhe": gerou})
    for em, v in con.execute("SELECT em, versao_formato FROM transferencia WHERE livro_id = ?", (lid,)):
        linhas.append({"em": em, "o_que": "transferido ao Farol", "detalhe": v})
    return sorted(linhas, key=lambda x: str(x["em"]))


def no_analise(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem: a previsão da próxima abertura dos livros que esperam a próxima edição."""
    from pathlib import Path
    p = Path(parametros.get("dados", "dados")) / "biblioteca.db"
    if not p.exists():
        return []
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    c = p.with_name("cerebro.db")
    cer = sqlite3.connect(f"file:{c}?mode=ro", uri=True) if c.exists() else None
    try:
        return [calcular(con, contexto.diario, cerebro=cer)]
    finally:
        con.close()
        if cer is not None:
            cer.close()
