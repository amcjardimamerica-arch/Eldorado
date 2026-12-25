"""A HISTÓRIA COMPLETA DE CADA LIVRO (titular, 02/11/2026): cada livro com todas as suas informações ligadas, sem
separação. Quando dois livros se unem, só as certidões comprovadas e os achados passam ao livro que fica; os vereditos,
as tentativas, os relatórios das etapas, as previsões, as leis, as transferências e as passagens continuavam presos ao
livro unido. Aqui o livro reúne a FAMÍLIA inteira (ele e, em cadeia, todos os que se uniram a ele) e cada linha diz de
qual livro veio. Só leitura: nada se move nem se apaga (a trava dos livros)."""
from __future__ import annotations

import json
import sqlite3
from typing import Any

from ..missao import itens as I
from .regua import estado, orgaos_lidos

# tabela: (colunas, ordem) — tudo o que a Biblioteca guarda de um livro. O rowid: no mesmo segundo vale a ordem de chegada, e
# não a do índice por livro (24/12/2026)
TABELAS = {
    "certidoes": ("certidao", "item, valor, situacao, fase, trecho, pagina, documento_id, justificativa, em, rowid AS id", "item, em"),
    "achados": ("achado", "id, motor, encontrado_em, publicado_em, link_divulgacao, link_oficial, titulo, decisao, motivo, documento_id, pista, "
                          "veio_de_copia_arquivada", "encontrado_em"),
    "vereditos": ("veredito", "origem, decisao, motivo, como_encontrou, em", "em, rowid"),
    "tentativas": ("tentativa", "fase, ferramenta, numero, resultado, em, proxima_em", "em"),
    "relatorios": ("relatorio_etapa", "fase, gerou, aprendeu, faltou, analise, em", "em, rowid"),
    "passagens": ("passagem", "*", "em"),
    "previsoes": ("previsao", "motores_que_encontraram, datas_encontrado, proxima_abertura_prevista, alerta_em, confianca, calculada_em", "calculada_em"),
    "leis": ("livro_lei", "lei_id, papel, em", "em"),
    "transferencias": ("transferencia", "em, versao_formato", "em"),
    "analises_rede": ("analise_rede", "nota, pertinencia, explicacao, modelo_versao, em", "em, rowid"),
    "empresas": ("vinculo_livro", "cnpj, papel, em", "em, rowid"),
}


def familia(con: sqlite3.Connection, livro: str) -> list[str]:
    """O livro e, em cadeia, todos os livros que se uniram a ele (o primeiro é o próprio livro). 24/12/2026: menos o que voltou a ser livro."""
    ids = [r[0] for r in con.execute(
        "WITH RECURSIVE f(id) AS (SELECT ? UNION SELECT u.livro_unido FROM uniao u JOIN f ON u.livro_que_fica = f.id JOIN livro l ON l.id = u.livro_unido "
        "WHERE l.situacao IN ('unido', 'excluido')) SELECT id FROM f", (livro,))]
    return [livro] + [i for i in ids if i != livro]


def _linhas(con: sqlite3.Connection, tabela: str, colunas: str, ordem: str, ids: list[str]) -> list[dict[str, Any]]:
    try:
        cur = con.execute(f"SELECT livro_id, {colunas} FROM {tabela} WHERE livro_id IN ({','.join('?' * len(ids))}) ORDER BY {ordem}", ids)
    except sqlite3.Error:
        return []
    nomes = [d[0] for d in cur.description]
    out = []
    for r in cur.fetchall():
        x = dict(zip(nomes, r, strict=False))
        de = x.pop("livro_id")
        if de != ids[0]:
            x["de_livro"] = de          # a linha veio de um livro unido a este
        out.append(x)
    return out


def historia_completa(con: sqlite3.Connection, livro: str) -> dict[str, Any]:
    antes = con.row_factory                 # a conexão é compartilhada (o site): o formato das linhas volta como estava
    con.row_factory = None
    ids = familia(con, livro)
    con.row_factory = sqlite3.Row
    try:
        lv = con.execute("SELECT * FROM livro WHERE id = ?", (livro,)).fetchone()
        dd = con.execute("SELECT * FROM livro_dados WHERE livro_id = ?", (livro,)).fetchone()
        pp = con.execute("SELECT fase, entrou_em FROM passaporte WHERE livro_id = ?", (livro,)).fetchone()
        un = [dict(r) for r in con.execute(f"SELECT * FROM uniao WHERE livro_que_fica IN ({','.join('?' * len(ids))}) ORDER BY em", ids)]
    finally:
        con.row_factory = None
    try:
        return _montar(con, livro, ids, lv, dd, pp, un)
    finally:
        con.row_factory = antes


def _itens(certidoes: list[dict[str, Any]], tipos: dict[int, str | None]) -> dict[str, dict[str, Any]]:
    """25/12/2026 (R31, R40, R46): o que o livro diz de cada um dos 12 itens, pela régua única. A página escolhia sozinha e ficava com a certidão
    mais antiga: em 2.858 itens, 591 deles no Farol, mostrava a herdada do Eldorado0 no lugar da que o Claude leu no edital."""
    copias = [dict(c) for c in certidoes]
    I.do_edital(copias, tipos)
    return {item: {"situacao": c["situacao"] if I.resolvido(c) else "contestado", "valor": c["valor"]} for item, c in I.melhor(copias).items()}


def _na_tela(con: sqlite3.Connection, livro: dict[str, Any] | None, dados: dict[str, Any] | None) -> None:
    """O órgão e o estado do livro como as outras telas os mostram (R40): o que o edital diz, não o da página em que o motor o achou."""
    if livro:
        livro["orgao"] = orgaos_lidos(con, livro["id"]).get(livro["id"]) or livro.get("orgao")
        if dados:
            dados["uf"] = estado(dados.get("uf") or livro.get("uf"), dados.get("abrangencia"))


def _edicoes_passadas(h: dict[str, Any], tipos: dict[int, str | None]) -> list[dict[str, Any]]:
    """25/12/2026: as edições que ESTE livro guardou antes da atual (`edicao.py`), a mais recente primeiro. As certidões do que muda a cada edição
    saem da ficha da atual e vão, com as do programa que já existiam, para a página «Oportunidade anterior»."""
    from . import edicao
    motivos = {p["em"]: p["motivo"] for p in h["passagens"] if not p.get("de_livro") and p.get("para") == "recepcao"
               and str(p.get("motivo") or "").startswith(edicao.MARCA)}                 # as outras passagens do livro são da mesma hora
    abriu = sorted(motivos)
    if not abriu:
        return []
    passadas = [c for c in h["certidoes"] if c["situacao"] == edicao.PASSADA]
    h["certidoes"] = [c for c in h["certidoes"] if c["situacao"] != edicao.PASSADA]
    saida = []
    for desde, em in zip(["", *abriu], abriu, strict=False):
        dela = [{**c, "situacao": "comprovado" if c["valor"] else "dispensado"} for c in passadas if desde <= (c["em"] or "") < em]
        dela += [c for c in h["certidoes"] if c["item"] not in edicao.ITENS and (c["em"] or "") < em]
        ficha = max((r for r in h["relatorios"] if r["fase"] == "arquivo" and r["em"] <= em and edicao.FICHA.search(r["gerou"] or "")),
                    key=lambda r: r["em"], default=None)
        titulo, link = edicao.FICHA.search(ficha["gerou"]).groups() if ficha else ((h["livro"] or {}).get("titulo"), None)
        fim = edicao.fim_da_anterior(motivos[em])
        saida.append({"livro": {**(h["livro"] or {}), "titulo": titulo, "link_oficial": link if link and link.startswith("http") else None, "estrela": "sem"},
                      "dados": {**(h["dados"] or {}), "inscricao_inicio": None, "inscricao_fim": fim and fim.isoformat(), "situacao_prazo": "encerrada",
                                "valor_min": None, "valor_max": None},
                      "certidoes": dela, "itens": _itens([c for c in dela if not c.get("de_livro")], tipos), "uniao": None,
                      "edicao": {"abriu_a_atual_em": em}})
    return saida[::-1]


def _montar(con, livro, ids, lv, dd, pp, un) -> dict[str, Any]:
    h: dict[str, Any] = {"livro": dict(lv) if lv else None, "dados": dict(dd) if dd else None, "passaporte": dict(pp) if pp else None,
                         "familia": ids, "unioes": un}
    for chave, (tab, cols, ordem) in TABELAS.items():
        h[chave] = _linhas(con, tab, cols, ordem, ids)
    _na_tela(con, h["livro"], h["dados"])
    # as certidões dos unidos que já foram copiadas na união não se repetem
    vistos, cert, todas = set(), [], h["certidoes"]
    for c in todas:
        k = (c["item"], c["valor"])
        if c.get("de_livro") and k in vistos:
            continue
        vistos.add(k)
        cert.append(c)
    h["certidoes"] = cert
    docs = {x["documento_id"] for x in (*cert, *h["achados"]) if x.get("documento_id")}
    lidos, h["documentos"], tipos = docs | {c["documento_id"] for c in todas if c.get("documento_id")}, [], {}
    if lidos:
        marcas = ",".join("?" * len(lidos))
        cur = con.execute(f"SELECT id, url, tipo, paginas, oficial, drive_id, leitor, obtido_em FROM documento WHERE id IN ({marcas})", list(lidos))
        h["documentos"] = [dict(zip([d[0] for d in cur.description], r, strict=False)) for r in cur.fetchall()]
        tipos = {x["id"]: x["tipo"] for x in h["documentos"]}
        h["documentos"] = [x for x in h["documentos"] if x["id"] in docs]
    # a escada de cada achado (o degrau que conseguiu, o motor e a fonte), para a página das etapas do livro
    if h["achados"]:
        ids_a = [a["id"] for a in h["achados"]]
        esc = {}
        for i, d in con.execute(f"SELECT id, dados FROM achado WHERE id IN ({','.join('?' * len(ids_a))})", ids_a):
            try:
                e = (json.loads(d or "{}") or {}).get("escada")
            except ValueError:
                e = None
            if isinstance(e, str):
                try:
                    e = json.loads(e.replace("'", '"'))
                except ValueError:
                    e = {"degrau": e}
            if e:
                esc[i] = e
        for a in h["achados"]:
            if a["id"] in esc:
                a["escada"] = esc[a["id"]]
    # a oportunidade anterior: a edição passada do próprio livro e os livros unidos a este (o mais recente primeiro), com os dados e as
    # certidões de cada um
    h["anteriores"] = _edicoes_passadas(h, tipos)
    h["itens"] = _itens([c for c in h["certidoes"] if not c.get("de_livro")], tipos)      # as do próprio livro, como a régua da estrela
    for outro in reversed(ids[1:]):
        try:
            cur = con.execute("SELECT * FROM livro WHERE id = ?", (outro,))
            lv2 = cur.fetchone()
            if not lv2:
                continue
            lv2 = dict(zip([c[0] for c in cur.description], lv2, strict=False))
            cur = con.execute("SELECT * FROM livro_dados WHERE livro_id = ?", (outro,))
            dd2 = cur.fetchone()
            dd2 = dict(zip([c[0] for c in cur.description], dd2, strict=False)) if dd2 else None
        except sqlite3.Error:
            continue
        _na_tela(con, lv2, dd2)
        h["anteriores"].append({"livro": lv2, "dados": dd2, "certidoes": [c for c in h["certidoes"] if c.get("de_livro") == outro],
                                "itens": _itens([c for c in todas if c.get("de_livro") == outro], tipos),
                                "uniao": next((u for u in h["unioes"] if u.get("livro_unido") == outro), None)})
    primeiro = h["achados"][0] if h["achados"] else None
    h["motor_que_gerou"] = primeiro["motor"] if primeiro else None
    h["motores"] = sorted({a["motor"] for a in h["achados"]})
    for c in (*h["certidoes"], *(c for a in h["anteriores"] for c in a["certidoes"])):
        c.pop("id", None)                    # o número da linha só serve à régua
    return json.loads(json.dumps(h, default=str))
