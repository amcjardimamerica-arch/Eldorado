"""Os programas que se repetem: o mesmo edital, ano após ano, em livros diferentes (23/12/2026).

A regra R22 separa as edições (prazo diferente = livro diferente), e está certa: cada edição é uma oportunidade. A previsão,
porém, olhava um livro de cada vez e quase nunca via duas edições: em 23/12/2026, de 3.428 livros arquivados só 51 tinham
datas em dois anos. Aqui os livros do mesmo programa são postos lado a lado, sem unir nenhum: as datas de todas as edições
servem à previsão (R57: «só vale com datas de edições anteriores») e à busca na época em que o programa costuma abrir.

O mesmo programa = o nome próprio em comum (as palavras raras do título, sem o ano, o número e as palavras de edital), no
mesmo território. O que é incerto fica separado: melhor não prever do que prever errado.
"""
from __future__ import annotations

import html
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta
from typing import Any
from urllib.parse import unquote, urlsplit

from ..cartorio.edicao import INTERVALO_MIN, anteriores
from ..cartorio.identidade import titulo_normal, toponimos

ANOS_ATRAS = 6             # a edição mais velha que isso não diz quando o programa abre hoje
JANELA_TIPICA = 35         # sem a data de abertura, ela é estimada pelo encerramento (a mediana dos livros com as duas datas)
SEMELHANCA, PESO_MIN = 0.62, 13.0

_COMUNS = frozenset("""edital editais chamamento chamada chamadas publico publica publicos publicas processo selecao seleciona abre aberto
aberta abertas abertura inscricoes inscricao inscreva projetos projeto programa programas apoio apoiar apoia para com que ate mil milhao
milhoes reais sociais social cultura cultural culturais guia completo captacao captar capte recursos fundo premio instituto fundacao
associacao lanca lancam lanca novo nova novos segundo terceiro quarto quinto sobre site edicao noticias noticia portal home como mais seu
sua entre pela pelo dos das nos nas financiamento oportunidade oferece recebe iniciativas organizacoes sociedade civil osc oscs ong ongs
encerrado encerrada prorroga prorrogado prorrogada prorrogacao prazo resultado resultados final concurso municipal municipio estado
secretaria prefeitura federal estadual nacional termo anexo pdf arquivo arquivos aviso retificado retificacao diario oficial atos governo
brasil politica aldir blanc pnab paulo gustavo ciclo lei fomento incentivo incentivos fiscal fiscais patrocinio conselho direitos crianca
adolescente comunidade comunidades desenvolvimento and the for grants grant call proposals applications apply funding ngos
nonprofits fund foundation programme program 2nd open now home page""".split())
_SEM_NOME = re.compile(r"\d{1,4}|(?=[a-z]*\d)[a-z0-9]{4,}|[0-9a-f]{6,}")


def palavras_do_nome(titulo: str | None) -> frozenset[str]:
    """As palavras que podem ser o nome do programa (sem ano, número, código de agregador, lugar e palavra de edital)."""
    t = titulo_normal(html.unescape(titulo or ""))
    return frozenset(p for p in re.findall(r"[a-z0-9]{3,}", t) if p not in _COMUNS and not _SEM_NOME.fullmatch(p) and p not in toponimos())


def _d(t: Any) -> date | None:
    try:
        return date.fromisoformat(str(t)[:10]) if t else None
    except ValueError:
        return None


def _livros(con: sqlite3.Connection) -> list[dict[str, Any]]:
    tipo = "COALESCE(d.tipo_livro, '')" if "tipo_livro" in {r[1] for r in con.execute("PRAGMA table_info(livro_dados)")} else "''"
    linhas = con.execute(
        f"SELECT l.id, l.titulo, l.uf, d.municipio, d.inscricao_inicio, d.inscricao_fim, d.situacao_prazo, l.link_oficial, {tipo} "
        "FROM livro l JOIN livro_dados d ON d.livro_id = l.id WHERE l.situacao NOT IN ('excluido', 'unido')").fetchall()
    return [{"id": r[0], "titulo": r[1] or "", "uf": r[2], "municipio": r[3], "ini": _d(r[4]), "fim": _d(r[5]), "aberta": r[6] == "aberta",
             "site": (urlsplit(r[7] or "").hostname or "").removeprefix("www."), "nome": palavras_do_nome(r[1])}
            for r in linhas if r[8] != "mecanismo"]


def edicoes_do_chrome(con: sqlite3.Connection) -> dict[str, list[date]]:
    """As edições anteriores que o Claude no Chrome leu na fonte e declarou no veredito (guardadas na previsão do livro)."""
    try:
        linhas = con.execute("SELECT livro_id, datas_encontrado FROM previsao WHERE motores_que_encontraram LIKE '%claude no chrome%'").fetchall()
    except sqlite3.Error:
        return {}
    return {lid: ds for lid, t in linhas if (ds := [d for x in str(t or "").split(",") if (d := _d(x.strip()))])}


def _reais(con: sqlite3.Connection) -> set[str]:
    """Os livros que o Chrome leu e disse que são edital (aberto ou já encerrado), pelo último veredito."""
    try:
        ultimo = dict(con.execute("SELECT livro_id, decisao FROM veredito WHERE origem = 'chrome' ORDER BY em, id").fetchall())
    except sqlite3.Error:
        return set()
    return {lid for lid, d in ultimo.items() if d in ("valido", "encerrada")}


def _publicacoes(con: sqlite3.Connection) -> dict[str, date]:
    """A primeira publicação de cada livro. A data que um site repete em 4 ou mais livros é a da migração do site, não a de um
    edital (o Fundo Brasil tem 12/11/2024 em todos os editais antigos) e não conta."""
    pares = [(lid, d, urlsplit(link or "").hostname or "") for lid, p, link in con.execute(
        "SELECT livro_id, publicado_em, link_divulgacao FROM achado WHERE livro_id IS NOT NULL AND publicado_em IS NOT NULL") if (d := _d(p))]
    livros_na_data: dict[tuple[str, date], set[str]] = defaultdict(set)
    for lid, d, site in pares:
        livros_na_data[(site, d)].add(lid)
    saida: dict[str, date] = {}
    for lid, d, site in pares:
        if len(livros_na_data[(site, d)]) < 4 and (lid not in saida or d < saida[lid]):
            saida[lid] = d
    return saida


def abertura_do_livro(lv: dict[str, Any], publicado: date | None) -> date | None:
    """Quando esta edição abriu: o início das inscrições; a publicação, se combina com o encerramento; ou a estimativa por ele."""
    if lv["ini"]:
        return lv["ini"]
    if lv["fim"]:
        if publicado and 0 <= (lv["fim"] - publicado).days <= 200:
            return publicado
        return lv["fim"] - timedelta(days=JANELA_TIPICA)
    return publicado


def _territorio_conflita(a: dict[str, Any], b: dict[str, Any]) -> bool:
    if (a["municipio"] or b["municipio"]) and a["municipio"] != b["municipio"]:
        return True
    return bool(a["uf"] and b["uf"] and a["uf"] != b["uf"] and "BR" not in (a["uf"], b["uf"]))


def agrupar(livros: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Os livros do mesmo programa, em grupos de dois ou mais. Cada livro novo se compara com todos do grupo (sem corrente)."""
    conta = Counter(p for lv in livros for p in lv["nome"])
    n = max(1, len(livros))
    peso = {p: math.log(n / c) for p, c in conta.items()}
    total = {lv["id"]: sum(peso[p] for p in lv["nome"]) for lv in livros}
    por_palavra: dict[str, list[int]] = defaultdict(list)
    for i, lv in enumerate(livros):
        for p in lv["nome"]:
            if conta[p] <= 60:
                por_palavra[p].append(i)

    def semelhanca(a: dict[str, Any], b: dict[str, Any]) -> float:
        comuns = a["nome"] & b["nome"]
        w = sum(peso[p] for p in comuns)
        if len(comuns) < 2 or w < PESO_MIN or _territorio_conflita(a, b):
            return 0.0
        return 2 * w / (total[a["id"]] + total[b["id"]])

    pares: dict[tuple[int, int], float] = {}
    for indices in por_palavra.values():
        for k, i in enumerate(indices):
            for j in indices[k + 1:]:
                if (i, j) not in pares:
                    pares[(i, j)] = semelhanca(livros[i], livros[j])
    grupo = {i: [i] for i in range(len(livros))}
    de = {i: i for i in range(len(livros))}
    for (i, j), s in sorted(pares.items(), key=lambda x: -x[1]):
        if s < SEMELHANCA:
            break
        a, b = de[i], de[j]
        if a == b or any(pares.get((min(x, y), max(x, y)), 0.0) < SEMELHANCA * 0.7 for x in grupo[a] for y in grupo[b]):
            continue
        grupo[a] += grupo.pop(b)
        for x in grupo[a]:
            de[x] = a
    return [[livros[i] for i in g] for g in grupo.values() if len(g) > 1]


def edicoes(datas: list[date], hoje: date) -> list[date]:
    """A abertura de cada edição: datas a menos de 200 dias uma da outra são da mesma edição (fica a primeira)."""
    saida: list[date] = []
    for d in sorted(set(datas)):
        if d.year < hoje.year - ANOS_ATRAS or d > hoje + timedelta(days=60):
            continue
        if not saida or (d - saida[-1]).days >= INTERVALO_MIN:
            saida.append(d)
    return saida


def programas(con: sqlite3.Connection, hoje: date | None = None) -> list[dict[str, Any]]:
    """[{livros, livro, titulo, site, uf, edicoes, aberto}]: um registro por programa com ao menos uma edição datada. O livro
    que não se parece com nenhum outro é um programa de um livro só. Com duas edições, há base para prever (R57)."""
    hoje = hoje or date.today()
    pub, chrome, reais = _publicacoes(con), edicoes_do_chrome(con), _reais(con)
    # 25/12/2026: as edições que o próprio livro já guardou (a nova abre no mesmo livro), pela data em que cada uma encerrou
    passadas = {lid: [f - timedelta(days=JANELA_TIPICA) for f in fins] for lid, fins in anteriores(con).items()}
    livros = _livros(con)
    # a ficha do catálogo da titular (R44) é um tema de projeto, não uma edição: não se junta às outras pelo nome
    grupos = agrupar([lv for lv in livros if not lv["id"].startswith("captacao-")])
    juntos = {lv["id"] for g in grupos for lv in g}
    saida = []
    for g in grupos + [[lv] for lv in livros if lv["id"] not in juntos]:
        datas = [d for lv in g for d in [abertura_do_livro(lv, pub.get(lv["id"])), *chrome.get(lv["id"], []), *passadas.get(lv["id"], [])] if d]
        ed = edicoes(datas, hoje)
        if not ed:
            continue
        recente = max(g, key=lambda lv: (abertura_do_livro(lv, pub.get(lv["id"])) or date.min, len(lv["titulo"])))
        saida.append({"livros": sorted(lv["id"] for lv in g), "livro": recente["id"], "titulo": recente["titulo"], "site": recente["site"],
                      "uf": recente["uf"], "edicoes": ed, "aberto": any(lv["aberta"] for lv in g),
                      "edital": any(lv["id"] in reais or lv["id"] in chrome for lv in g)})
    return saida


# ------------------------------------------------------------------ a busca na época (R57: a finalidade «prever»)
ANTES, DEPOIS = 45, 60     # medido em 23/12/2026: 13 de 19 programas reabriram a até 45 dias da data da edição anterior
SO_UMA_ATE = 3             # anos: a edição única mais velha que isso não é sinal de programa vivo
TIPO = "edição na época"
_COLA = re.compile(r"\s*(?:[|»]|\s[-–—]\s).*$")
_RUIDO = re.compile(r"(?i)&#?\w+;|r\$\s*[\d.,]+\s*(?:milh(?:ões|oes|ão|ao)|mil|mi)?\b|até \d{1,2} de \w+\.? de \d{4}|\b20\d{2}\b|encerrado$|"
                    r"\b[0-9a-f]{4,8}(?:[ -][0-9a-f]{4,12})+\b|\bn[ºo°.]+\s*\d+(?:/\d+)?|\b\d+[aªoº]\b|"
                    r"\b(?:abre|abertas?|lan[cç]a(?:m)?|prorroga(?:do|da)?|inscri[cç][oõ]es|resultado|guia (?:completo|de capta[cç][aã]o))\b")


_SEM_PROGRAMA = re.compile(r"(?i)^\W*(?:\d+[aªoº]\s*)?(?:acesse|pdf|altera[cç][aã]o|cancelamento|o edital|recursos livres|"
                           r"como |apoio financeiro|plataformaosc|resultado|regras)\b")


def nome_para_busca(titulo: str, palavras: int = 11) -> str:
    """O nome do programa como se procura na internet: sem o ano, o código, o valor e as palavras da notícia."""
    t = unquote(html.unescape(titulo or ""))
    curto = _COLA.sub("", t)
    t = _RUIDO.sub(" ", curto if len(curto) >= 25 else t)
    t = re.sub(r"\.\.\.|[\"“”()\[\]:;·•]", " ", t)
    t = " ".join(p for p in t.split() if re.search(r"[^\W\d_]{2,}|^[aeoàéAEO]$", p))      # o número solto e o «01/» não ajudam a busca
    t = re.sub(r"\b(?=[a-z]*\d)(?=\d*[a-z])[a-z0-9]{6}\b", " ", t)        # o código do agregador («vy5qr7»)
    return " ".join(t.split()[:palavras]).strip(" -–—,./")


def tem_nome(titulo: str) -> bool:
    """O título diz qual é o programa? Sem duas palavras próprias, ou com cara de anexo e de aviso, a busca traria qualquer coisa."""
    return not _SEM_PROGRAMA.search(unicodedata.normalize("NFC", titulo or "")) and len(palavras_do_nome(nome_para_busca(titulo))) >= 2


def um_por_nome(ps: list[dict[str, Any]], hoje: date) -> list[dict[str, Any]]:
    """Os programas sem o repetido: o mesmo nome (a maior parte das palavras em comum) esperado na mesma época
    fica com o de mais edições. O programa que já tem uma edição aberta com o mesmo nome e no mesmo site sai."""
    abertos = [(palavras_do_nome(p["titulo"]), p["site"]) for p in ps if p["aberto"]]
    saida: list[tuple[frozenset[str], date, dict[str, Any]]] = []
    for p in sorted((p for p in ps if vale_acompanhar(p, hoje) and tem_nome(p["titulo"])), key=lambda p: (-len(p["edicoes"]), len(p["titulo"]), p["livro"])):
        nome, alvo = palavras_do_nome(p["titulo"]), esperada(p["edicoes"], hoje)
        if any(len(nome & n) >= 2 and len(nome & n) >= 0.5 * min(len(nome), len(n)) and (p["site"] and p["site"] == site) for n, site in abertos):
            continue
        if any(len(nome & n) >= 2 and len(nome & n) >= 0.6 * min(len(nome), len(n)) and abs((alvo - a).days) <= DEPOIS for n, a, _ in saida):
            continue
        saida.append((nome, alvo, p))
    return [p for _, _, p in saida]


def esperada(ed: list[date], hoje: date) -> date:
    """A abertura esperada mais próxima de hoje: o mês mais comum (no empate, o da última edição) e o dia do meio."""
    meses = [d.month for d in reversed(ed)]
    mes = max(meses, key=lambda m: (meses.count(m), -meses.index(m)))
    dia = min(28, sorted(d.day for d in ed)[len(ed) // 2])
    return min((date(a, mes, dia) for a in (hoje.year - 1, hoje.year, hoje.year + 1)), key=lambda d: abs((d - hoje).days))


def vale_acompanhar(p: dict[str, Any], hoje: date) -> bool:
    """O programa é edital de verdade (lido no Chrome), não está aberto agora e não morreu: com uma edição só, ela é recente."""
    return not p["aberto"] and p["edital"] and (len(p["edicoes"]) > 1 or p["edicoes"][-1].year >= hoje.year - SO_UMA_ATE)


def na_epoca(p: dict[str, Any], hoje: date) -> date | None:
    """A data esperada, se hoje está na janela de busca (45 dias antes a 60 depois) e a edição da vez ainda não apareceu."""
    if not vale_acompanhar(p, hoje):
        return None
    alvo = esperada(p["edicoes"], hoje)
    if not alvo - timedelta(days=ANTES) <= hoje <= alvo + timedelta(days=DEPOIS):
        return None
    return None if (alvo - p["edicoes"][-1]).days < INTERVALO_MIN else alvo


def objetivos(ps: list[dict[str, Any]], hoje: date, ja: set[str]) -> list[dict[str, Any]]:
    """Os objetivos do Espião para esta semana: uma busca por programa na época dele, com o ano da edição e o seguinte (muito
    edital aberto no fim do ano leva o ano que vem no nome). `ja` = os objetivos que o Cérebro já tem."""
    ano, semana, _ = hoje.isocalendar()
    saida: list[dict[str, Any]] = []
    for p in um_por_nome(ps, hoje):
        alvo = na_epoca(p, hoje)
        chave = f"epoca:{p['livro']}:{ano}-{semana:02d}"
        nome = nome_para_busca(p["titulo"])
        if alvo is None or chave in ja:
            continue
        edital = "" if re.search(r"(?i)edital|chamada|pr[eê]mio", nome) else "edital "
        consultas = [f"{nome} {edital}{alvo.year}", f"{nome} inscrições abertas {alvo.year + (1 if alvo.month >= 9 else 0)}"]
        saida.append({"id": chave, "tipo": TIPO, "alvo": nome[:200], "prioridade": 0,
                      "procurar": f"a nova edição, esperada perto de {alvo:%d/%m/%Y} ({len(p['edicoes'])} edição(ões) anterior(es))",
                      "consultas": json.dumps(consultas, ensure_ascii=False), "dominio": p["site"] or None, "usos": 0, "achados": 0})
    return saida
