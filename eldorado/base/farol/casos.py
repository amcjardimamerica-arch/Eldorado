"""O caso de cada oportunidade no Farol: os FATOS do edital que a decisão usa (titular, 23/12/2026, R68).

O Eldorado acha e certifica; o Enquadramento diz se a associação pode participar; aqui cada oportunidade ganha o que falta
para decidir e preparar: a área, a esfera, as condições a conferir, os documentos pedidos (com o trecho do edital ou o artigo
da lei), o tempo mínimo de existência, as leis que regem, onde se presta contas e o histórico do financiador.

A decisão (o portão, a nota, o conselho de sete posições, o cronograma e os documentos) é feita na página (farol.js), com o
perfil da associação, que fica SÓ no navegador dela: o repositório e o site são públicos. Por isso nada aqui lê, supõe ou
publica documento, CNPJ ou situação da associação. Só leitura do banco, só a biblioteca padrão, sem IA.
"""
from __future__ import annotations

import json
import re
import sqlite3
import tomllib
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..cartorio.identidade import quem_ficou
from ..missao.territorio import _norm

PUBLICAS = ("federal", "estadual", "municipal")
_TEMAS = ("cultura", "esporte", "crianca_adolescente", "pessoa_idosa", "assistencia_social")
ANOS_DA_LEI = {"municipal": 1, "estadual": 2, "federal": 3}      # Lei 13.019/2014, artigo 33, inciso V, alínea a
# a parceria da Lei 13.019/2014 (o edital público de prêmio ou de cessão de espaço não segue o rol de documentos dela)
_PARCERIA = re.compile(r"termo de (?:fomento|colaboracao)|acordo de cooperacao|chamamento publico|credenciamento|emenda|fundo (?:municipal|estadual)|"
                       r"13\.?019|subvenc")
_OUTRO_RITO = re.compile(r"matchfunding|financiamento coletivo|\bpremi|patrocinio|cessao de (?:espaco|pauta)|bolsa")
# o dinheiro de pena ou de acordo judicial segue a regra do juízo ou da procuradoria, não o rol da Lei 13.019/2014
_JUDICIAL = re.compile(r"pecuniari|\bmpf\b|tribunal|corregedoria|vara (?:criminal|de execuc)|ministerio publico|"
                       r"procuradoria (?:regional )?do trabalho|\btac\b|\bmpt\b")
_INSTITUCIONAIS = {"estatuto", "ata_eleicao", "cnpj", "dirigentes", "endereco", "conta_bancaria", "certidao_federal", "crf_fgts"}
_REGISTROS = (("cmdca", "Conselho da Criança"), ("cmas", "Conselho de Assistência Social"), ("cmdpi", "Conselho da Pessoa Idosa"),
              ("lei_incentivo", "aprovado em lei de incentivo"), ("ingles", "em inglês"), ("porte", "porte ou acreditação"))


@lru_cache(maxsize=4)
def parametros(caminho: str | None = None) -> dict[str, Any]:
    p = Path(caminho) if caminho else Path(__file__).resolve().parents[3] / "config/farol.toml"
    return tomllib.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _ministerio_publico() -> dict[str, Any]:
    p = Path(__file__).resolve().parents[3] / "config/farol_cadastros_mp.json"
    return json.loads(p.read_text(encoding="utf-8"))


def cadastros_permanentes() -> list[dict[str, Any]]:
    """Os cadastros do Ministério Público que ficam abertos o ano todo, para qualquer associação (titular, 24/12/2026): só a regra pública."""
    return _ministerio_publico()["cadastros"]


def roteiro_do_mp() -> dict[str, Any]:
    """O roteiro para pedir os dois cadastros, na aba Inscrições do Farol (titular, 24/12/2026)."""
    return _ministerio_publico()["roteiro"]


def _trecho(texto: str, rx: str) -> str:
    """O pedaço do edital em que a exigência aparece, como ele escreveu (o texto normalizado tem o mesmo comprimento ou não serve)."""
    n = _norm(texto)
    m = re.search(rx, n)
    if not m:
        return ""
    if len(n) != len(texto):
        return texto[:160].strip()
    a = max(texto.rfind(";", 0, m.start()), texto.rfind(". ", 0, m.start()))
    if m.start() - a > 90:                                       # a frase longa: do começo de uma palavra, nunca do meio
        a = texto.find(" ", m.start() - 90, m.start())
    fins = [i for i in (texto.find(";", m.end()), texto.find(". ", m.end())) if i >= 0]
    return texto[a + 1 if a >= 0 else 0:min([*fins, m.end() + 90])].strip(" .;,")


def areas(texto: str, prm: dict[str, Any] | None = None) -> list[str]:
    t = _norm(texto or "")
    return [a["id"] for a in (prm or parametros())["area"] if re.search(a["padrao"], t)]


def exigidos(requisitos: str, anexos: str, publica: bool, prm: dict[str, Any] | None = None, judicial: bool = False,
             condicoes: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    """Os documentos: os que o edital cita (com o trecho); na parceria pública, também o rol da lei; sem citação, o conjunto de costume.
    No cadastro do Judiciário e do Ministério Público, a declaração de não parentesco; e a condição de registro pede a prova dele."""
    p = prm or parametros()
    texto = "; ".join(x for x in (requisitos, anexos) if x)
    n = _norm(texto)
    saida = [{"id": d["id"], "origem": "edital", "base": _trecho(texto, d["padrao"])} for d in p["documento"] if n and re.search(d["padrao"], n)]
    ja = {x["id"] for x in saida}
    if publica:
        saida += [{"id": d["id"], "origem": "lei", "base": d["norma"]} for d in p["documento"] if d.get("publica") and d["id"] not in ja]
    elif len(ja & _INSTITUCIONAIS) < 2:
        saida += [{"id": d["id"], "origem": "costume", "base": "o edital lido não lista os documentos; este é o conjunto usual"}
                  for d in p["documento"] if d.get("privada") and d["id"] not in ja]
    tem = {x["id"] for x in saida}
    if not publica:                                               # o projeto e o orçamento são pedidos sempre, mesmo fora da lista de documentos
        saida += [{"id": d["id"], "origem": "costume", "base": "todo edital de projeto pede"} for d in p["documento"]
                  if d.get("privada") and d.get("gera") == "plano" and d["id"] not in tem]
        tem = {x["id"] for x in saida}
    if judicial:
        saida += [{"id": d["id"], "origem": "costume", "base": "cadastro do Judiciário e do Ministério Público costuma pedir; confira no edital"}
                  for d in p["documento"] if d.get("judicial") and d["id"] not in tem]
    if "estatuto" in tem and "ata_eleicao" not in tem:           # quem pede o estatuto pede a prova de quem representa a associação
        saida.append({"id": "ata_eleicao", "origem": "costume", "base": "acompanha o estatuto: prova quem representa a associação"})
    for c in condicoes or []:
        doc = "cneas" if c["id"] == "cneas" else "conselho" if c["id"] in ("cmdca", "cmas", "cmdpi") else ""
        if doc and doc not in {x["id"] for x in saida}:
            saida.append({"id": doc, "origem": "edital", "base": c["nome"]})
    ordem = {d["id"]: i for i, d in enumerate(p["documento"])}
    return sorted(saida, key=lambda x: ordem[x["id"]])


def _condicoes(ficha: dict[str, Any]) -> tuple[list[dict[str, str]], int]:
    saida, anos = [], 0
    for c in ficha.get("condicoes") or []:
        m = re.match(r"(\d+) anos? de existência", c)
        if m:
            anos = int(m.group(1))
            continue
        chave = next((k for k, marca in _REGISTROS if marca in c), "")
        if not chave:
            chave = "ressalva" if "ressalva do Chrome" in c else "sede" if "sede fora" in c else "outra"
        saida.append({"id": chave, "nome": c})
    return saida, anos


def _com_o_cneas(cond: list[dict[str, str]], requisitos: str) -> list[dict[str, str]]:
    """O CNEAS elimina como o registro no conselho; «se houver» não é exigência."""
    n = _norm(requisitos)
    m = re.search(r"\bcneas\b|cadastro nacional de entidades de assistencia social", n)
    if not m or any(c["id"] == "cneas" for c in cond) or re.search(r"(?:se|quando|caso) (?:houver|tiver|possu)|dispensad", n[m.end():m.end() + 40]):
        return cond
    return [*cond, {"id": "cneas", "nome": "inscrição no Cadastro Nacional de Entidades de Assistência Social (CNEAS)"}]


def _leis_do_livro(bib: sqlite3.Connection) -> dict[str, list[str]]:
    saida: dict[str, list[str]] = defaultdict(list)
    try:
        for livro, lei in bib.execute("SELECT livro_id, lei_id FROM livro_lei"):
            saida[livro].append(lei)
    except sqlite3.Error:
        pass
    return saida


def _leis_do_caso(ligadas: list[str], leis: list[dict[str, Any]], esfera: str, temas: list[str]) -> list[str]:
    """As leis ligadas ao livro que tratam do assunto dele; sem nenhuma, as do assunto."""
    tema = {x["id"]: x.get("tema") for x in leis}
    por_tema = _leis_por_tema(leis, esfera, temas)
    proprias = [i for i in ligadas if tema.get(i) in temas and tema.get(i) in _TEMAS or i in por_tema]
    return list(dict.fromkeys([*proprias, *(por_tema if esfera or not proprias else [])]))[:8]


def _leis_por_tema(leis: list[dict[str, Any]], esfera: str, temas: list[str]) -> list[str]:
    """`esfera` vazia quando não é parceria pública; o Decreto 8.726/2016 só regula a parceria federal."""
    vivas = [x for x in leis if not str(x.get("situacao") or "").startswith("revogada")]
    das = [x["id"] for x in vivas if esfera and re.search("13019" + ("|8726" if esfera == "federal" else ""), x["id"])]
    return [*das, *(x["id"] for t in _TEMAS if t in temas for x in vivas if x.get("tema") == t)][:8]


def _contas(texto: str, prm: dict[str, Any], publica: bool) -> dict[str, str] | None:
    t = _norm(texto)
    c = next((x for x in prm["contas"] if re.search(x["padrao"], t)), None)
    if c:
        return {k: c[k] for k in ("fonte", "onde", "url")}
    if publica:
        return {"fonte": "Parceria pública", "onde": "no lugar e na forma que o termo assinado indicar", "url": ""}
    return None


def _historico(bib: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    """{a chave do financiador: quantos livros o Eldorado já guardou dele e as datas de encerramento conhecidas}."""
    from ..painel.enquadramento import chave
    saida: dict[str, dict[str, Any]] = defaultdict(lambda: {"livros": 0, "datas": set()})
    try:
        linhas = bib.execute("SELECT l.titulo, COALESCE(l.link_oficial, l.link_divulgacao), d.inscricao_fim FROM livro l "
                             "JOIN livro_dados d ON d.livro_id = l.id WHERE l.situacao NOT IN ('excluido', 'unido')")
        for titulo, link, fim in linhas:
            h = saida[chave(link, titulo or "")]
            h["livros"] += 1
            if fim:
                h["datas"].add(str(fim)[:10])
    except sqlite3.Error:
        pass
    return saida


def montar(bib: sqlite3.Connection, enquadramento: list[dict[str, Any]], linhas: list[Any], certs: dict[str, dict[str, str]],
           leis: list[dict[str, Any]], hoje: str) -> dict[str, dict[str, Any]]:
    """{id da oportunidade: o caso}. `enquadramento` é a saída da aba; `linhas`, os livros abertos e os mecanismos; `certs`, os itens."""
    from ..painel.enquadramento import LIDAS, chave, leituras_do_chrome
    prm = parametros()
    ditos, do_livro, hist = leituras_do_chrome(bib), _leis_do_livro(bib), _historico(bib)
    por_id = {r["id"]: {k: r[k] for k in r.keys()} for r in linhas}
    rx_emenda = re.compile(prm["emendas"]["padrao"])
    casos: dict[str, dict[str, Any]] = {}
    for ficha in (e for a in enquadramento for e in a["editais"]):
        d = por_id.get(ficha["id"], {})
        c = dict(certs.get(ficha["id"], {}))
        iguais = [certs.get(outro["id"], {}) for outro in ficha.get("iguais") or []]
        for outro in iguais:                                     # o que falta neste livro, o livro igual pode ter lido
            for k, v in outro.items():
                if v and k not in c:                             # 25/12/2026 (R11): o que o Claude dispensou neste vem vazio, e não falta
                    c[k] = v
        v = lambda k: str(c.get(k) or "")  # noqa: E731, B023
        tudo = " ".join((ficha["titulo"], v("Objeto"), v("Modalidade"), v("Requisitos"), ficha.get("url") or ""))
        esfera = next((e for e in PUBLICAS if e in _norm(v("Esfera") or str(d.get("esfera") or ""))), "")
        judicial = bool(_JUDICIAL.search(_norm(f"{tudo} {ficha.get('orgao') or ''}")))
        publica = bool(esfera and not judicial and not _OUTRO_RITO.search(_norm(ficha["titulo"])) and _PARCERIA.search(_norm(tudo)))
        temas = areas(" ".join((v("Área de atuação") or str(d.get("area_d") or ""), v("Objeto"), ficha["titulo"])), prm)
        cond, anos = _condicoes(ficha)
        cond = _com_o_cneas(cond, v("Requisitos"))
        origem_anos = "edital" if anos else ""
        if publica and not anos:
            anos, origem_anos = ANOS_DA_LEI[esfera], "Lei 13.019/2014, artigo 33, inciso V, alínea a"
        h = hist.get(chave(ficha.get("url"), ficha["titulo"]), {"livros": 0, "datas": set()})
        motivos = ficha.get("motivos") or []
        casos[ficha["id"]] = {
            "emenda": bool(rx_emenda.search(_norm(tudo))), "esfera": esfera or ("privada" if "privad" in _norm(v("Esfera")) else ""),
            "publica": publica, "judicial": judicial, "areas": temas, "area_texto": v("Área de atuação"),
            "territorio": next((m[len("vale para "):] for m in motivos if m.startswith("vale para ")), ""),
            "aceita": next((m for m in motivos if m.startswith("aceita ")), ""),
            "lido": ditos.get(ficha["id"], ("", ""))[0] in LIDAS,
            "condicoes": cond, "anos": anos, "anos_base": origem_anos,
            # a lista do que reunir segue a leitura mais exigente: a certidão que um livro igual pede não some porque este não tem anexo
            "documentos": exigidos(v("Requisitos"), v("Anexos") or next((x["Anexos"] for x in iguais if x.get("Anexos")), ""), publica, prm, judicial, cond),
            "requisitos": v("Requisitos"), "anexos": v("Anexos"), "modalidade": v("Modalidade"),
            "resultado": v("Resultado"), "recurso": v("Prazo de recurso"),
            "leis": _leis_do_caso(do_livro.get(ficha["id"]) or [], leis, esfera if publica else "", temas),
            "contas": _contas(f"{tudo} {ficha.get('orgao') or ''}", prm, publica),
            "historico": {"livros": h["livros"], "edicoes": sorted(x for x in h["datas"] if x < hoje)[-6:]},
        }
    return casos


def unidos(bib: sqlite3.Connection, desde: str = "2026-12-23") -> dict[str, str]:
    """R69 (24/12/2026): {o livro reunido: o livro que ficou}, desde que os casos existem (R68). O caso que a titular começou num
    livro que depois se juntou a outro segue o livro que ficou (a página muda a chave; os dados continuam só no navegador)."""
    todas = dict(bib.execute("SELECT livro_unido, livro_que_fica FROM uniao ORDER BY em").fetchall())
    vivos = {r[0] for r in bib.execute("SELECT id FROM livro WHERE situacao NOT IN ('excluido', 'unido')")}
    return {lid: quem_ficou(lid, todas, vivos) for (lid,) in bib.execute(
        "SELECT u.livro_unido FROM uniao u JOIN livro l ON l.id = u.livro_unido WHERE u.em >= ? AND l.situacao = 'unido'", (desde,))}


def historico_da_biblioteca(bib: sqlite3.Connection, hoje: str) -> dict[str, Any]:
    """O que a Biblioteca já ensinou: o que os editais mais cobram e o regime de prazo dos livros (a aba Biblioteca do Farol)."""
    prm = parametros()
    textos: dict[str, list[str]] = defaultdict(list)
    for livro, valor in bib.execute("SELECT c.livro_id, c.valor FROM certidao c JOIN livro l ON l.id = c.livro_id WHERE c.situacao = 'comprovado' "
                                    "AND c.item IN ('Requisitos', 'Anexos') AND l.situacao NOT IN ('excluido', 'unido') AND c.valor IS NOT NULL"):
        textos[livro].append(str(valor))
    conta: Counter[str] = Counter()
    for partes in textos.values():
        t = _norm("; ".join(partes))
        conta.update(d["id"] for d in prm["documento"] if re.search(d["padrao"], t))
    nome = {d["id"]: d["nome"] for d in prm["documento"]}
    regimes = {"data_marcada": 0, "sem_data": 0, "encerrada": 0}
    for fim, n in bib.execute("SELECT CASE WHEN COALESCE(d.inscricao_fim, '') = '' THEN 'sem_data' WHEN d.inscricao_fim >= ? THEN 'data_marcada' "
                              "ELSE 'encerrada' END, COUNT(*) FROM livro l JOIN livro_dados d ON d.livro_id = l.id "
                              "WHERE l.situacao NOT IN ('excluido', 'unido') GROUP BY 1", (hoje,)):
        regimes[fim] = n
    return {"editais_lidos": len(textos), "exigencias_mais_cobradas": [{"id": k, "exigencia": nome[k], "ocorrencias": n} for k, n in conta.most_common(14)],
            "regimes": regimes}


def para_a_pagina() -> dict[str, Any]:
    """Os parâmetros que a página usa para decidir (a regra e os endereços públicos; os padrões de busca ficam aqui)."""
    p = parametros()
    return {"pesos": p["pesos"], "cores": p["cores"], "marcos": p["prazos"]["marcos"], "aviso_emenda": p["emendas"]["aviso"],
            "documentos": {d["id"]: {k: d[k] for k in ("nome", "norma", "obter", "emitir", "validade", "certidao", "gera") if k in d} for d in p["documento"]},
            "areas": {a["id"]: a["nome"] for a in p["area"]}, "temas_lei": p["temas_lei"],
            "cadastros": cadastros_permanentes()}
