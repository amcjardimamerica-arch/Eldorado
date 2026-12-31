"""A SOLUÇÃO DE CADA LIVRO DA FILA (titular, 20/12/2026 — R65).

«Crie um mecanismo que solucione todas as pendencias e buscas de livros na fila. Cada livro na fila deve ter uma solução
com estrela de ouro ou dispensa. Estrela de prata e bronze so cabe se o sistema conseguir as informações parciais».

A cada passagem do Comandante (e pelo comando `eldorado resolver-fila`), cada livro vivo na preparação e na análise externa
recebe uma solução, lida de novo pela régua única de hoje (o prazo por `auditoria.prazo`, a estrela por `itens.nivel`):

  encerrada        o prazo encerrou                                  → arquivo
  ouro             os 12 itens resolvidos, prazo aberto ou contínuo  → Farol
  parcial prata    prazo e link original; os meios do sistema já se esgotaram (o Interceptador no teto da R26 ou o livro já
                   na análise externa)                               → Farol, com o que faltou no relatório da etapa
  parcial bronze   prazo aberto, e o Claude no Chrome já leu o livro (titular, 22/12/2026: «Só depois do Chrome») → Farol;
                   antes disso o bronze fica para o Chrome (ou em busca, na preparação com tentativas)
  catálogo         livro do catálogo (R44) sem prazo aberto          → arquivo, à espera da próxima edição (não vai ao Chrome)
  chrome           sem estrela (sem prazo): só o Claude no Chrome valida ou dispensa (R11 e R39 continuam) → análise externa
  em busca         na preparação, o Interceptador ainda tem tentativas → fica

A dispensa continua sendo só do Claude no Chrome (R11): o mecanismo nunca dispensa um item nem descarta um livro sozinho.
A certidão de prazo do Chrome que a régua antiga contestava (o "contínuo" de 17/12/2026) volta a valer quando a régua de
hoje a aceita, para o livro validado não voltar ao Chrome.
"""
from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from ..missao import itens as I

FASES = ("preparacao", "analise externa")
SOLUCOES = ("ouro", "parcial prata", "parcial bronze", "encerrada", "catalogo", "chrome", "em busca")
DESTINO = {"ouro": "farol", "parcial prata": "farol", "parcial bronze": "farol", "encerrada": "arquivo", "catalogo": "arquivo",
           "chrome": "analise externa", "em busca": None}
# as passagens autorizadas pela Regência (cerebro/regencia.py): da preparação ao Farol passa-se pela validação
CAMINHO = {("preparacao", "farol"): ("validacao", "farol")}


def catalogo(livro: str) -> bool:
    return livro.startswith("captacao-")


def decidir(fase: str, estrela: str, prazo: str, eh_catalogo: bool, esgotado: bool, lido: bool = False) -> str:
    """A solução de um livro (uma decisão pura). `prazo`: aberta | encerrada | sem prazo; `esgotado`: os meios do sistema
    já se esgotaram (o teto da R26 ou o livro já na análise externa); `lido`: o Claude no Chrome já leu o livro (um veredito
    do Chrome ou uma certidão da verificação externa). Titular, 22/12/2026: o bronze só vai ao Farol depois do Chrome."""
    if prazo == "encerrada":
        return "encerrada"
    aberta = prazo == "aberta"
    if aberta and estrela == "ouro":
        return "ouro"
    if eh_catalogo and not aberta:
        return "catalogo"
    if aberta and estrela == "bronze" and not lido:
        return "em busca" if fase == "preparacao" and not esgotado else "chrome"
    if aberta and estrela in ("prata", "bronze"):
        return f"parcial {estrela}" if esgotado or estrela == "bronze" else "em busca"
    if fase == "preparacao" and not esgotado:
        return "em busca"
    return "chrome"


def _certidoes(con: sqlite3.Connection, lids: set[str]) -> tuple[dict[str, list[dict]], list[int]]:
    """As certidões que valem para a régua de hoje; e as do Chrome que a régua antiga contestou e a de hoje aceita (só as da edição atual)."""
    from ..cartorio import edicao
    from ..cartorio.auditoria import conferir_certidao
    abertas, alheias = edicao.aberturas(con), I.copias_de_livro_vivo(con)
    con.row_factory = sqlite3.Row
    todas: dict[str, list[dict]] = {}
    reabilitar: list[int] = []
    for c in con.execute("SELECT * FROM certidao WHERE situacao IN ('comprovado', 'dispensado', 'contestado') ORDER BY id"):
        c = dict(c)
        if c["livro_id"] not in lids:
            continue
        if c["situacao"] == "contestado":
            if c["id"] in alheias or c.get("fase") not in I.FASES_VALIDADAS or conferir_certidao(c["item"], c.get("valor"), c.get("fase")) \
                    or edicao.da_passada(c, abertas):
                continue
            c["situacao"] = "comprovado"
            reabilitar.append(c["id"])
        elif c["situacao"] == "comprovado" and conferir_certidao(c["item"], c.get("valor"), c.get("fase")):
            continue
        todas.setdefault(c["livro_id"], []).append(c)
    return todas, reabilitar


# as fases de certidão que provam que o livro foi lido fora dos motores: o Claude no Chrome ou a titular
LEITURA_DO_CHROME = ("verificacao externa", "titular")


def _ultimo_veredito_do_chrome(con: sqlite3.Connection) -> dict[str, str]:
    """O último veredito de cada livro. 25/12/2026: o da edição passada não vale para a que abriu depois dele."""
    from ..cartorio import edicao
    try:
        linhas = con.execute("SELECT livro_id, decisao, em FROM veredito WHERE origem LIKE '%chrome%' ORDER BY rowid").fetchall()
    except sqlite3.Error:
        return {}
    abertas = edicao.aberturas(con)
    return {lid: str(dec or "").strip().lower() for lid, dec, em in linhas if (em or "") >= abertas.get(lid, "")}


def lidos_pelo_chrome(con: sqlite3.Connection) -> set[str]:
    """Os livros cujo último veredito do Claude no Chrome os deu por válidos (a leitura que libera o bronze ao Farol, titular
    22/12/2026). O veredito que arquiva, encerra ou descarta não libera: o Chrome disse que não é oportunidade aberta."""
    return {lid for lid, dec in _ultimo_veredito_do_chrome(con).items() if dec == "valido"}


def negados_pelo_chrome(con: sqlite3.Connection) -> set[str]:
    """Os livros cujo último veredito do Chrome os arquivou, encerrou ou descartou: nunca vão ao Farol como bronze."""
    return {lid for lid, dec in _ultimo_veredito_do_chrome(con).items() if dec != "valido"}


def ja_nesta_passagem(diario) -> set[str]:
    """22/12/2026: os livros que esta mesma passagem já moveu ou decidiu (a importação dos vereditos do Chrome roda antes do
    Comandante, e o banco só os vê na passagem seguinte). Sem isto, a solução da fila movia de novo o livro que o veredito
    do Chrome acabara de arquivar (5 dos 7 livros do Farol voltaram à análise externa em 22/12)."""
    try:
        evs = diario.eventos()
    except Exception:  # noqa: BLE001 — o diário sem leitura (o ensaio) não tem passagem a respeitar
        return set()
    return {str((e.dados or {}).get("livro_id")) for e in evs if e.tipo in ("livro.passagem", "veredito.gravado")} - {"None"}


def avaliar(con: sqlite3.Connection, hoje: date) -> list[dict[str, Any]]:
    """A solução de cada livro vivo na preparação e na análise externa, sem mover nada."""
    from ...motores.pilotos.interceptador import no_teto
    from ..cartorio import edicao, origem
    from ..cartorio.auditoria import ler_prazo, publicacoes, referencia_do_prazo
    abertas = edicao.aberturas(con)
    con.row_factory = sqlite3.Row
    livros = [dict(r) for r in con.execute(
        "SELECT l.*, p.fase, d.origem, d.situacao_prazo AS ficha_prazo, d.inscricao_fim AS ficha_fim FROM livro l "
        "JOIN passaporte p ON p.livro_id = l.id LEFT JOIN livro_dados d ON d.livro_id = l.id "
        "WHERE p.fase IN (?, ?) AND l.situacao NOT IN ('excluido', 'unido')", FASES)]
    lids = {lv["id"] for lv in livros}
    todas, reabilitar = _certidoes(con, lids)
    reab = set(reabilitar)
    try:
        teto = no_teto(con)
    except sqlite3.Error:
        teto = set()
    publicado = publicacoes(con)
    lidos = lidos_pelo_chrome(con)
    negados = negados_pelo_chrome(con)
    saida = []
    for lv in livros:
        certs = todas.get(lv["id"], [])
        validas = {k: v for k, v in I.melhor(certs).items() if I.resolvido(v)}
        cert_prazo = validas.get("Prazo de inscrição")
        ref = referencia_do_prazo(cert_prazo, publicado.get(lv["id"]), hoje)
        prazo, inicio, fim = ler_prazo((cert_prazo or {}).get("valor") or "", False, ref, hoje)
        estrela = I.nivel(validas, lv.get("origem") == origem.CONFIRMADO) if prazo != "encerrada" else "sem"
        esgotado = lv["fase"] == "analise externa" or lv["id"] in teto
        lido = lv["id"] not in negados and (lv["id"] in lidos or any(c.get("fase") in LEITURA_DO_CHROME and (c.get("em") or "") >= abertas.get(lv["id"], "")
                                                                     for c in certs))
        sol = decidir(lv["fase"], estrela, prazo, catalogo(lv["id"]), esgotado, lido)
        saida.append({"id": lv["id"], "fase": lv["fase"], "solucao": sol, "estrela": estrela, "prazo": prazo,
                      "inicio": inicio.isoformat() if inicio else None, "fim": fim.isoformat() if fim else None,
                      "ficha": (lv.get("ficha_prazo"), lv.get("ficha_fim")), "faltou": I.faltando(validas),
                      "reabilitar": [c["id"] for c in certs if c.get("id") in reab]})
    return saida


MOTIVO = {
    "ouro": "solução da fila (R65): estrela de ouro com o prazo aberto — ao Farol",
    "parcial prata": "solução da fila (R65): estrela de prata, informação parcial depois dos meios do sistema — ao Farol",
    "parcial bronze": "solução da fila (R65): estrela de bronze, informação parcial lida pelo Claude no Chrome — ao Farol",
    "encerrada": "solução da fila (R65): o prazo encerrou — ao arquivo",
    "catalogo": "solução da fila (R65): catálogo sem edital aberto (R44) — ao arquivo, à espera da próxima edição",
    "chrome": "solução da fila (R65): sem estrela, ou bronze ainda não lido — só o Claude no Chrome valida ou dispensa (R11, R39)",
}
# o bronze que a régua de 20/12 levou ao Farol sem a leitura do Chrome (antes da decisão da titular de 22/12/2026)
BRONZE_NO_FAROL = "solução da fila (R65): estrela de bronze"
BRONZE_AO_CHROME = ("solução da fila (R65): estrela de bronze sem a leitura do Claude no Chrome — volta ao Chrome "
                    "(titular, 22/12/2026: «Só depois do Chrome»)")


def bronze_sem_leitura_no_farol(con: sqlite3.Connection, excluir: set[str] | None = None) -> list[str]:
    """Os livros bronze no Farol que o Claude no Chrome ainda não leu, por qualquer caminho: os da solução da fila e os de
    antes dela. 22/12/2026 (auditoria): a volta ao Chrome só olhava o motivo de 20/12, e 82 bronzes que entraram entre
    29/10 e 07/12 («estrela de ouro», pela régua daquele tempo) ficavam no Farol sem leitura nenhuma, contados como
    validados. O catálogo (R44) fica de fora: sem edital aberto ele espera no arquivo."""
    from ..cartorio import edicao
    try:
        linhas = con.execute(
            "SELECT p.livro_id FROM passaporte p JOIN livro l ON l.id = p.livro_id "
            "JOIN passagem g ON g.livro_id = p.livro_id AND g.id = (SELECT MAX(id) FROM passagem q WHERE q.livro_id = p.livro_id) "
            "WHERE p.fase = 'farol' AND l.situacao NOT IN ('excluido', 'unido') AND g.para = 'farol' "
            "AND (g.motivo LIKE ? OR (l.estrela = 'bronze' AND l.id NOT LIKE 'captacao-%'))",
            (BRONZE_NO_FAROL + "%",)).fetchall()
        abertas = edicao.aberturas(con)
        lidas = {r[0] for r in con.execute("SELECT livro_id, MAX(em) FROM certidao WHERE fase IN (?, ?) GROUP BY livro_id", LEITURA_DO_CHROME)
                 if (r[1] or "") >= abertas.get(r[0], "")}
    except sqlite3.Error:
        return []
    lidos = (lidos_pelo_chrome(con) | lidas) - negados_pelo_chrome(con)
    return sorted(r[0] for r in linhas if r[0] not in lidos and r[0] not in (excluir or ()))


def resolver_fila(con: sqlite3.Connection, diario, hoje: date | None = None, ensaio: bool = False,
                  excluir: set[str] | None = None) -> dict[str, Any]:
    """Dá a solução a cada livro da fila e move o livro (pelo Passaporte, com o relatório da etapa). `ensaio`: só conta.
    `excluir`: os livros que o Comandante já moveu nesta passagem (contados, não movidos de novo)."""
    from ..cartorio.passaporte import Passaporte
    from ..nucleo.correcoes import identidade_da_certidao
    from ..nucleo.eventos import agora
    hoje = hoje or date.today()
    avaliados = avaliar(con, hoje)
    conta = {s: 0 for s in SOLUCOES} | {"movidos": 0, "certidoes_reabilitadas": 0, "total": len(avaliados)}
    passaporte = None if ensaio else Passaporte(con, diario, maximo=10)
    excluir = set(excluir or ()) | (set() if ensaio else ja_nesta_passagem(diario))
    voltar = bronze_sem_leitura_no_farol(con, excluir)          # titular, 22/12/2026: o bronze só fica no Farol depois do Chrome
    conta["bronze_ao_chrome"] = len(voltar)
    for lid in [] if ensaio else voltar:
        ok = True
        for passo in ("arquivo", "analise externa"):     # pela Regência, do Farol ao Chrome passa-se pelo arquivo
            ok, _ = passaporte.mover(lid, passo, BRONZE_AO_CHROME if passo == "analise externa" else f"{BRONZE_AO_CHROME} (caminho autorizado)",
                                     {"gerou": BRONZE_AO_CHROME, "faltou": None, "analise": "interna"})
            if not ok:
                break
        conta["movidos"] += int(ok)
    for x in avaliados:
        conta[x["solucao"]] += 1
        destino = DESTINO[x["solucao"]]
        if ensaio or destino is None or destino == x["fase"] or x["id"] in excluir:
            continue
        if x["solucao"] == "chrome":       # da preparação ao Chrome quem leva é o Comandante (comandar), com a lista do que buscar
            continue
        for cid in x["reabilitar"]:          # a certidão do Chrome que a régua de hoje aceita volta a valer
            diario.emitir("certidao.contestada", "comandante", {**identidade_da_certidao(con, cid), "situacao": "comprovado"})
            conta["certidoes_reabilitadas"] += 1
        if (x["prazo"], x["fim"]) != tuple(x["ficha"]):   # a ficha do livro passa a dizer o prazo lido hoje (sem laço no Farol)
            diario.emitir("livro.datas", "comandante", {"livro_id": x["id"], "inscricao_inicio": x["inicio"], "inscricao_fim": x["fim"],
                                                        "situacao_prazo": x["prazo"]})
        if x["solucao"].startswith(("ouro", "parcial")):
            diario.emitir("selo.calculado", "comandante", {"id": x["id"], "estrela": x["estrela"], "atualizado_em": agora()})
        rel = {"gerou": MOTIVO[x["solucao"]], "faltou": ", ".join(x["faltou"]) or None, "analise": "interna"}
        ok = True
        for passo in CAMINHO.get((x["fase"], destino), (destino,)):
            ok, _ = passaporte.mover(x["id"], passo, MOTIVO[x["solucao"]] if passo == destino else f"{MOTIVO[x['solucao']]} (caminho autorizado)", rel)
            if not ok:
                break
        conta["movidos"] += int(ok)
    if not ensaio:
        diario.emitir("medicao.registrada", "comandante", {"marcador": "comandante:solucao_fila", "nivel": "componente", "em": agora(),
                                                           "valor": float(conta["total"]), "motivo": str({k: v for k, v in conta.items() if v})[:500]})
    return conta
