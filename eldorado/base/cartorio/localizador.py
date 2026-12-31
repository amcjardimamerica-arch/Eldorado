"""O índice de localização de cada livro (titular, 24/12/2026 — R69): «o índice deve ser de forma que identificar o prazo,
local, objeto e valor para individualizar cada livro e agregar outros pelo índice e simplificando a pesquisa».

    PRAZO · LOCAL · OBJETO · VALOR          ex.: 2027-02-15 · GO-SENADOR-CANEDO · ASS-GES-ACOLHIMENTO-IDOSOS · 600000

  PRAZO   o último dia da inscrição (AAAA-MM-DD); CONTINUO (fluxo contínuo ou programa de lei); ? sem informação
  LOCAL   GO-<MUNICÍPIO>, GO, <UF>-CAP, <UF>, BR ou INT (a regra de território do Comandante); ? sem informação
  OBJETO  a área, o benefício (as siglas do Comandante) e até três palavras próprias do nome e do objeto, na ordem do nome
  VALOR   o maior valor em dinheiro do edital (US e EU antes do número quando não é real); 0 quando não há dinheiro (a cessão
          de espaço, o troféu); ? sem informação

O índice é de um livro só: entre os livros vivos, dois livros nunca ficam com o mesmo índice (o segundo ganha /2). O que ele
faz: (1) INDICA o livro que já existe, porque a mesma oportunidade cai no mesmo prazo, com o local e o valor compatíveis, e o
objeto confirma; (2) AGREGA os livros vizinhos (a mesma oportunidade em outra edição); (3) SIMPLIFICA a pesquisa: qualquer
parte do índice acha o livro. Parte que falta fica com «?» e nunca prova nada sozinha: na dúvida, não une.
"""
from __future__ import annotations

import html
import json
import math
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

from ..missao.valor import valor_inteiro

SEM = "?"
MENOR_VALOR = 500
CONTINUO = "CONTINUO"
_CONTINUO = re.compile(r"fluxo continuo|\bcontinu[oa]\b|permanente|ano todo|ano inteiro|a qualquer (tempo|momento)|"
                       r"sem prazo (final|de encerramento)|vigencia da lei")
_SEM_DINHEIRO = re.compile(r"sem (valor|recurso|repasse|premi)[a-z ]*(financeir|em dinheiro|monetari)|sem repasse|cessao gratuita|nao ha (repasse|valor)|"
                           r"sem dinheiro|trofeu|certificado de reconhecimento")
_ESCALA = {"mil": 1e3, "milhao": 1e6, "milhoes": 1e6, "million": 1e6, "bilhao": 1e9, "bilhoes": 1e9, "billion": 1e9, "k": 1e3, "mi": 1e6, "bi": 1e9}
_MOEDA = re.compile(r"(r\$|us\$|u\$|usd|eur|€|£|\$)\s*(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d{1,2})?(?!\d))"
                    r"\s*(milhoes|milhao|million|bilhoes|bilhao|billion|mil|mi|bi|k)?\b")
_MOEDA_DEPOIS = re.compile(r"\b(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d{1,2})?)\s*(milhoes|milhao|bilhoes|bilhao|mil)?\s*(?:de\s+)?(reais|euros?|dolares)\b")
# as palavras que não dizem o que a oportunidade é (a forma do edital, a notícia, o proponente, o lugar genérico)
GERAIS = set("""a o as os e de da do das dos em no na nos nas um uma ao aos por para com sem que como sobre entre pela pelo ate mais seu sua seus suas
edital editais chamamento chamada chamadas publico publica publicos publicas processo selecao seletivo concurso abre abrem aberto aberta abertos abertas
inscricao inscricoes inscreva projeto projetos programa programas apoio apoiar apoia premio premios premiacao guia rapido completo captacao captar recursos
recurso fundo fundos instituto fundacao associacao associacoes lanca lancam lancado novo nova novos novas site portal home pagina noticia noticias blog
edicao resultado final preliminar prazo prazos prorroga prorrogado prorrogada encerrado encerrada oferece oferecem destina recebe recebem receber podem pode
seleciona selecionar selecionados iniciativa iniciativas organizacoes organizacao sociedade civil osc oscs ong ongs entidade entidades fins lucrativos social
sociais cultura cultural culturais municipal municipio estado estadual federal nacional internacional brasil brasileiro brasileira brasileiros brasileiras
goias secretaria prefeitura governo ministerio termo fomento colaboracao parceria parcerias anexo pdf aviso retificado retificacao arquivos mil milhao milhoes
reais valor total cada execucao realizacao desenvolvimento financiamento financeiro oportunidade oportunidades acoes acao area areas atividades atividade
interesse meio partir proposta propostas objeto objetivo objetivos objetos selecionar destinado destinada destinados conforme inclusive todo toda todos
todas outros outras serem sera sao ser tem ter visa visando forma tipo the and for grants grant call proposals applications apply funding ngos nonprofits
nonprofit fund foundation programme program organizations projects support with from open small financiavel captados doacoes dedutiveis doacao lei leis janeiro
fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro primeira segunda terceira semestre anual ano anos dia dias mes brazil
categoria categorias pessoa pessoas fisica fisicas juridica juridicas geral
html index php www http https gov org com esta estao nossa causa estados banco grupo nao
politica aldir blanc pnab paulo gustavo ciclo convocacao descritas diversas formas incentivar manifestacoes
receberem celebracao linguagens voltados voltadas""".split())


# 31/12/2026 (o teste de carga): os mesmos textos eram lidos de novo a cada comparação (183 mil vezes por etapa para 9 mil livros); as contas que só
# dependem do texto ficam guardadas
@lru_cache(maxsize=16384)
def normal(t: str | None) -> str:
    t = unicodedata.normalize("NFKD", html.unescape(t or "").lower())
    return re.sub(r"\s+", " ", t if t.isascii() else "".join(c for c in t if not unicodedata.combining(c)))


def _numero(bruto: str) -> float:
    m = re.fullmatch(r"(\d{1,3}(?:[.,]\d{3})+)(?:[.,](\d{1,2}))?", bruto)
    if m:
        return float(re.sub(r"\D", "", m.group(1)) + "." + (m.group(2) or "0"))
    return float(bruto.replace(",", "."))


def valores(*textos: str | None) -> set[tuple[str, int]]:
    """Os valores em dinheiro escritos no texto: {(moeda, valor inteiro)}; os menores que 500 (o ingresso, a taxa) não identificam."""
    achados: set[tuple[str, int]] = set()
    for t in textos:
        n = re.sub(r"(?<=[a-z])(ate \d)", r" \1", normal(t).replace("r $", "r$"))    # «R$ 90 milaté 5 de jan.» (o agregador cola)
        for m in _MOEDA.finditer(n):
            moeda = {"r$": "", "eur": "EU", "€": "EU", "£": "GB"}.get(m.group(1), "US")
            v = _numero(m.group(2)) * _ESCALA.get(m.group(3) or "", 1)
            if v >= MENOR_VALOR:
                achados.add((moeda, int(v)))
        for m in _MOEDA_DEPOIS.finditer(n):
            v = _numero(m.group(1)) * _ESCALA.get(m.group(2) or "", 1)
            if v >= MENOR_VALOR:
                achados.add(({"r": "", "e": "EU", "d": "US"}[m.group(3)[0]], int(v)))
    return achados


@cache
def _municipios() -> list[tuple[str, str]]:
    """Os 246 municípios de Goiás: (o nome sem acento, a sigla do índice), do nome mais longo ao mais curto."""
    try:
        d = json.loads((Path(__file__).resolve().parents[3] / "config/missao/territorio_goias.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [(normal(m), re.sub(r"[^A-Z0-9]+", "-", normal(m).upper()).strip("-")) for m in sorted(d.get("municipios", []), key=len, reverse=True)]


@cache
def _nomes() -> dict[str, str]:
    try:
        d = json.loads((Path(__file__).resolve().parents[3] / "config/missao/territorio_goias.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {re.sub(r"[^A-Z0-9]+", "-", normal(m).upper()).strip("-"): m for m in d.get("municipios", [])}


def lugar(indice: str | None) -> str | None:
    """O nome escrito do município de Goiás do índice («Goiânia»), para as telas; None nos outros locais."""
    p = (indice or "").split(" · ")
    return _nomes().get(p[1][3:]) if len(p) == 4 and p[1].startswith("GO-") else None


def local(sigla: str | None, uf: str | None, *textos: str | None) -> str:
    """O LOCAL do Comandante; quando ele não diz nada, a UF do livro. O município de Goiás sai por extenso (o Comandante grava
    «GO-?» ou só a primeira palavra)."""
    s = sigla or SEM
    if s == SEM or "?" in s.split("-")[0]:
        u = (uf or "").upper()
        s = "INT" if u == "IN" else "GO-?" if u == "GO" else u if re.fullmatch(r"[A-Z]{2}", u) else SEM
    if not s.startswith("GO-"):
        return s
    juntos = " | ".join(normal(t) for t in textos if t)
    for nome, cod in _municipios():
        if nome == "goias":
            if re.search(r"(cidade|municipio|prefeitura( municipal)?) de goias\b", juntos):
                return "GO-GOIAS"
        elif nome in juntos and re.search(rf"\b{re.escape(nome)}\b", juntos):     # são 246 nomes por livro de Goiás: a busca simples antes da outra
            return f"GO-{cod}"
    return "GO" if s == "GO-?" else s


def palavras(t: str | None) -> list[str]:
    """As palavras próprias, na ordem do texto (sem as gerais, os números, os códigos e os lugares do sistema)."""
    return list(_palavras(t))


@lru_cache(maxsize=16384)
def _palavras(t: str | None) -> tuple[str, ...]:
    saida: list[str] = []
    for w in re.findall(r"[a-z0-9]+", normal(t)):
        if len(w) < 3 or w in GERAIS or w in saida or w.isdigit() or re.fullmatch(r"(?=.*\d)[a-z0-9]{5,}|\d+[a-z]{1,2}|[0-9a-f]{6,}", w):
            continue
        saida.append(w)
    return tuple(saida)


def _titulo(t: str | None) -> str:
    """O título sem o sufixo de lugar e sem o código do agregador (a mesma limpeza da identidade)."""
    from .identidade import titulo_normal
    return titulo_normal(html.unescape(t or ""))


_MES = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}
_ATE = re.compile(r"ate (\d{1,2}) de (jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-z]*\.? de (20\d\d)")


def prazo_do_titulo(titulo: str | None) -> str | None:
    """O prazo que o próprio título traz («até 30 de abr. de 2027»), só com o ano escrito."""
    m = _ATE.search(normal(titulo))
    try:
        return date(int(m.group(3)), _MES[m.group(2)], int(m.group(1))).isoformat() if m else None
    except ValueError:
        return None


def partes(lv: dict[str, Any]) -> dict[str, str]:
    """As quatro partes do índice de um livro (os campos de `carregar`)."""
    prazo = str(lv.get("fim") or "")[:10]
    if not re.fullmatch(r"20\d\d-\d\d-\d\d", prazo):
        sem_fim = CONTINUO if _CONTINUO.search(normal(lv.get("prazo_texto"))) else SEM
        prazo = CONTINUO if lv.get("tipo_livro") == "mecanismo" else prazo_do_titulo(lv.get("titulo")) or sem_fim
    texto_valor = normal(lv.get("valor_texto"))
    vs = valores(lv.get("valor_texto")) or valores(lv.get("titulo"))
    if vs:
        moeda, v = max(vs, key=lambda x: (x[1], x[0]))
        valor = f"{moeda}{v}"
    elif lv.get("valor_max"):
        valor = str(int(lv["valor_max"]))
    else:
        valor = "0" if _SEM_DINHEIRO.search(texto_valor) else SEM
    nome = palavras(_titulo(lv.get("titulo")))
    do_objeto = palavras(lv.get("objeto_texto"))
    proprias = [w for w in nome if w in do_objeto] + [w for w in nome if w not in do_objeto] + [w for w in do_objeto if w not in nome]
    escolhidas = proprias[:3]
    objeto = "-".join([lv.get("area") or "GER", *([lv["beneficio"]] if lv.get("beneficio") not in (None, SEM) else []), *(w.upper() for w in escolhidas)])
    return {"prazo": prazo, "local": local(lv.get("local"), lv.get("uf"), lv.get("titulo"), lv.get("orgao"), lv.get("municipio"), lv.get("territorio")),
            "objeto": objeto, "valor": valor}


def montar(p: dict[str, str]) -> str:
    return " · ".join(p[k] for k in ("prazo", "local", "objeto", "valor"))


# ---------------------------------------------------------------- o índice de todos os livros
def carregar_se_der(con: sqlite3.Connection | None, classificados: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """`carregar`; vazio sem banco ou num banco que ainda não tem todas as tabelas (os ensaios)."""
    if con is None:
        return []
    try:
        return carregar(con, classificados)
    except sqlite3.Error:
        return []


def gravados(con: sqlite3.Connection) -> dict[str, str | None]:
    """O índice gravado em cada livro (vazio no banco anterior à versão 19)."""
    try:
        return dict(con.execute("SELECT livro_id, indice FROM livro_dados").fetchall())
    except sqlite3.Error:
        return {}


def carregar(con: sqlite3.Connection, classificados: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Os livros que não estão excluídos nem unidos, com as partes do índice e o que confirma (os valores, as palavras)."""
    from ..comandante.organizar import classificar
    from .edicao import aberturas
    from .identidade import numeros_gravados
    formato = con.row_factory                                        # a conexão é do Cartório: o formato volta ao fim
    try:
        do_comandante = {x["id"]: x for x in (classificar(con) if classificados is None else classificados)}
        con.row_factory = sqlite3.Row
        provas: dict[str, dict[str, str]] = defaultdict(dict)
        for r in con.execute("SELECT livro_id, item, valor, trecho FROM certidao WHERE situacao = 'comprovado' "
                             "AND item IN ('Objeto', 'Valor', 'Prazo de inscrição', 'Território') ORDER BY id"):
            provas[r["livro_id"]][r["item"]] = valor_inteiro(r["valor"], r["trecho"]) if r["item"] == "Valor" else r["valor"]
        linhas = [dict(r) for r in con.execute(
            "SELECT l.id, l.titulo, l.orgao, l.uf, l.link_oficial AS oficial, l.link_divulgacao AS divulgacao, l.estrela, l.criado_em, "
            "d.inscricao_fim AS fim, d.inscricao_inicio AS ini, d.municipio, d.tipo_livro, d.valor_max, p.fase, "
            "(SELECT v.decisao FROM veredito v WHERE v.livro_id = l.id AND v.origem = 'chrome' ORDER BY v.em DESC, v.id DESC LIMIT 1) AS veredito "
            "FROM livro l LEFT JOIN livro_dados d ON d.livro_id = l.id LEFT JOIN passaporte p ON p.livro_id = l.id "
            "WHERE l.situacao NOT IN ('excluido', 'unido') ORDER BY l.criado_em, l.id")]
    finally:
        con.row_factory = formato
    abertas, numeros = aberturas(con), numeros_gravados(con)
    for lv in linhas:
        lv["edital_numero"] = numeros.get(lv["id"])
        if lv["veredito"] and lv["id"] in abertas:                   # 25/12/2026: o veredito da edição passada não separa nem une a atual
            ultimo = con.execute("SELECT decisao FROM veredito WHERE livro_id = ? AND origem = 'chrome' AND em >= ? ORDER BY em DESC, id DESC LIMIT 1",
                                 (lv["id"], abertas[lv["id"]])).fetchone()
            lv["veredito"] = ultimo[0] if ultimo else None
        c, q = do_comandante.get(lv["id"], {}), provas.get(lv["id"], {})
        lv.update(local=c.get("local"), area=c.get("area"), beneficio=c.get("objeto"), objeto_texto=q.get("Objeto"), valor_texto=q.get("Valor"),
                  prazo_texto=q.get("Prazo de inscrição"), territorio=q.get("Território"))
        completar(lv)
    return linhas


def completar(lv: dict[str, Any]) -> dict[str, Any]:
    """As partes do índice e as provas da comparação, postas no próprio livro."""
    lv["partes"] = partes(lv)
    lv["valores"] = valores(lv.get("valor_texto"), lv.get("titulo"))
    lv["nome"] = set(palavras(_titulo(lv.get("titulo"))))
    lv["objeto_palavras"] = set(palavras(lv.get("objeto_texto")))
    return lv


def indices(livros: list[dict[str, Any]]) -> dict[str, str]:
    """O índice de cada livro, sem repetir: o segundo livro com as mesmas quatro partes ganha /2 (na ordem de entrada)."""
    vistos: Counter = Counter()
    saida = {}
    for lv in livros:
        i = montar(lv["partes"])
        vistos[i] += 1
        saida[lv["id"]] = i if vistos[i] == 1 else f"{i} /{vistos[i]}"
    return saida


# ---------------------------------------------------------------- o livro que já existe
# Medido nos 3.894 livros de 24/12/2026 (lido par a par): com o mesmo prazo e o mesmo valor, o nome em comum acerta sempre; com
# valores diferentes, o nome igual engana (a mesma chamada da Energisa em seis estados, cada uma com o seu valor). Com o prazo e um
# valor de peso iguais, basta uma palavra rara em comum: o nome do financiador ou do prêmio (Impactarte, Isabel Salgado).
NOME, NOME_CONTINUO, NOME_SEM_VALOR, NOME_SITES = 0.45, 0.70, 0.80, 0.60      # quanto do nome precisa ser comum
PESO, PESO_SEM_VALOR = 9.0, 8.0                                              # e quão raras são as palavras em comum
RARA_ATE, NOME_RARO, VALOR_DE_PESO = 12, 0.25, 10_000                        # a palavra em até 12 livros; o valor que identifica
OBJETO = 0.40                                                                # com as quatro partes iguais, quanto do objeto é comum
# a parte que distingue os editais irmãos (a mesma data e o mesmo órgão, cada um com a sua linguagem ou o seu espaço)
IRMAOS = frozenset("""teatro teatros circo danca musica audiovisual cinema literatura livro fotografia artesanato capoeira museus museu biblioteca
bibliotecas pontos pontoes telefilme longa curta documentario games opera carnaval natal esporte saude educacao idoso crianca fomento premiacao""".split())
# 25/12/2026: o conselho diz o público do edital (o 01/2026 do Conselho do Idoso de Sergipe engoliu o 01/2026 do Conselho da Criança)
_CONSELHO = {"cmdca": "crianca", "cedca": "crianca", "cmi": "idoso", "cmdpi": "idoso", "cedipi": "idoso", "cedpi": "idoso", "idosa": "idoso", "idosos": "idoso",
             "idosas": "idoso", "criancas": "crianca"}
_ANO = re.compile(r"\b(20[12]\d)\b")


AREAS = frozenset({"esporte", "saude", "educacao"})        # a notícia do patrocínio cita a área que quiser: sozinhas, não provam outro edital


@lru_cache(maxsize=16384)
def _linguagens(t: str | None) -> frozenset[str]:
    return frozenset(x for w in re.findall(r"[a-z]+", normal(t)) if (x := _CONSELHO.get(w, w)) in IRMAOS)


def irmaos(a: str | None, b: str | None, sem: frozenset[str] = frozenset()) -> bool:
    """Cada título tem a sua palavra das que distinguem os editais irmãos: «teatro» × «dança», «fomento» × «premiação», «idoso» × «criança»."""
    ta, tb = _linguagens(a) - sem, _linguagens(b) - sem
    return bool(ta - tb and tb - ta)


def pesos(livros: list[dict[str, Any]]) -> dict[str, float]:
    """A palavra rara vale mais: ln(livros / livros que a têm)."""
    df = Counter(w for lv in livros for w in lv["nome"])
    return {w: math.log(max(2, len(livros)) / n) for w, n in df.items()}


def separa(a: dict[str, Any], b: dict[str, Any], abertura: bool = True) -> str | None:
    """A prova de que são livros DIFERENTES, mesmo com o nome parecido (o motivo), ou None. A data de abertura só separa quando
    o resto não é certo (`abertura`): é a data mais mal lida (o dia da notícia, o da prorrogação)."""
    from .identidade import VEREDITO_FORA, VEREDITO_VALIDO, numeros_do_edital, outra_comarca
    pa, pb = a["partes"], b["partes"]
    if pa["prazo"] != pb["prazo"]:
        return "o prazo"
    if abertura and a.get("ini") and b.get("ini") and a["ini"] != b["ini"]:
        return "a abertura"
    la, lb = pa["local"], pb["local"]
    if la != lb and not {la, lb} & {SEM, "BR", "INT"} and not la.startswith(lb + "-") and not lb.startswith(la + "-"):
        return "o local"
    if outra_comarca(a.get("titulo"), b.get("titulo")):
        return "a comarca"
    va, vb = a["valores"], b["valores"]
    if va and vb and not va & vb:
        return "o valor"
    na, nb = numeros_do_edital(a), numeros_do_edital(b)
    if na and nb and not na & nb:
        return "o número do edital"
    anos = [set(_ANO.findall(x.get("titulo") or "")) for x in (a, b)]
    if anos[0] and anos[1] and not anos[0] & anos[1]:
        return "a edição"
    if irmaos(a.get("titulo"), b.get("titulo")):
        return "o objeto"
    da, db = a.get("veredito"), b.get("veredito")
    if (da in VEREDITO_VALIDO and db in VEREDITO_FORA) or (db in VEREDITO_VALIDO and da in VEREDITO_FORA):
        return "a leitura do Chrome"
    if {a.get("fase"), b.get("fase")} != {"arquivo"} and any(x.get("fase") == "arquivo" and x.get("veredito") in VEREDITO_FORA for x in (a, b)):
        return "um deles já foi descartado"
    return None


def mesmo_livro(a: dict[str, Any], b: dict[str, Any], peso: dict[str, float], maior: float | None = None) -> tuple[float, str] | None:
    """(a semelhança, o motivo), se o índice mostra que b é o livro a: o prazo é o mesmo, o local e o valor são compatíveis e o
    objeto (o nome) confirma. Sem prazo, o índice não prova."""
    from .identidade import dois_documentos, toponimos
    pa, pb = a["partes"], b["partes"]
    if pa["prazo"] == SEM or pa["prazo"] != pb["prazo"]:
        return None
    comum = a["nome"] & b["nome"]
    raro = math.log(max(2, len(peso)))                               # a palavra nova (o achado que ainda não tem livro)
    soma = lambda ws: sum(peso.get(w, raro) for w in ws)             # noqa: E731
    p = soma(comum)
    s = 2 * p / ((soma(a["nome"]) + soma(b["nome"])) or 1.0)
    valor = a["valores"] & b["valores"]
    continuo = pa["prazo"] == CONTINUO
    # quantos livros há (o peso da palavra de um livro só). 31/12/2026 (o teste de carga): `maior` vem de quem compara muitos pares; achá-lo aqui lia todas
    # as palavras do acervo a cada par
    livros = math.exp(max(peso.values(), default=0.0) if maior is None else maior)
    rara = any(livros / math.exp(peso.get(w, raro)) <= RARA_ATE for w in comum - toponimos())
    certo = rara and s >= NOME_RARO and any(v >= VALOR_DE_PESO for _m, v in valor)
    if valor:
        nome = p >= PESO and s >= (NOME_CONTINUO if continuo else NOME) and bool(comum - toponimos())
        # as quatro partes iguais: o mesmo prazo, a mesma cidade ou estado, o mesmo valor de peso e o objeto certificado em comum
        oa, ob = (x["nome"] | x["objeto_palavras"] for x in (a, b))
        oa, ob = oa - toponimos(), ob - toponimos()
        quatro = (not continuo and pa["local"] == pb["local"] and pa["local"] not in (SEM, "BR", "INT") and len(oa & ob) >= 2
                  and len(oa & ob) >= OBJETO * min(len(oa), len(ob)) and any(v >= VALOR_DE_PESO for _m, v in valor))
        if quatro and not (nome or certo):
            comum, s = oa & ob, max(s, OBJETO)
        if not (nome or certo or quatro) or (s < NOME_SITES and not continuo and dois_documentos(a, b)):
            return None
    elif continuo or p < PESO_SEM_VALOR or s < NOME_SEM_VALOR or not comum - toponimos() or dois_documentos(a, b):
        return None
    if separa(a, b, abertura=not (valor and s >= NOME_SITES)):
        return None
    quanto = ""
    if valor:
        moeda, v = max(valor, key=lambda x: x[1])
        quanto = f", o mesmo valor ({moeda or 'R$'} {f'{v:,}'.replace(',', '.')})"
    nomes = ", ".join(sorted(comum, key=lambda w: (-peso.get(w, raro), w))[:4])
    return s, f"o mesmo índice: o mesmo prazo ({pa['prazo']}), local compatível{quanto} e o mesmo objeto ({nomes})"


def repetidos(livros: list[dict[str, Any]]) -> list[tuple[str, str, float, str]]:
    """Os pares do mesmo livro pelo índice, do mais certo ao menos: [(a, b, semelhança, motivo)]. O catálogo (R44) e os
    mecanismos (R60: «nada é unido sem ela») ficam de fora."""
    peso = pesos(livros)
    maior = max(peso.values(), default=0.0)
    por_prazo: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for lv in livros:
        if lv["partes"]["prazo"] != SEM and not lv["id"].startswith("captacao-") and lv.get("tipo_livro") != "mecanismo":
            por_prazo[lv["partes"]["prazo"]].append(lv)
    saida = []
    for lista in por_prazo.values():
        for k, a in enumerate(lista):
            for b in lista[k + 1:]:
                if (a["nome"] & b["nome"] or a["valores"] & b["valores"]) and (m := mesmo_livro(a, b, peso, maior)):
                    saida.append((a["id"], b["id"], *m))
    return sorted(saida, key=lambda x: (-x[2], x[0], x[1]))


class Fichario:
    """O fichário da entrada: o achado novo procura o seu livro pelo índice ANTES de o Cartório criar outro. Os livros são lidos
    uma vez, no primeiro achado que traz prazo, e os criados na mesma rodada entram nele."""

    def __init__(self, con: sqlite3.Connection | None):
        self._con = con
        self._livros: list[dict[str, Any]] | None = None
        self._peso: dict[str, float] = {}
        self._maior = 0.0

    def ficha(self, achado: Any) -> dict[str, Any]:
        d = achado.dados or {}
        itens = {k: (v or {}).get("valor") if isinstance(v, dict) else v for k, v in (d.get("itens") or {}).items()}
        texto_prazo = str(itens.get("Prazo de inscrição") or "")
        iso = re.fullmatch(r"\s*(20\d\d-\d\d-\d\d).*", str(d.get("fim") or texto_prazo), re.S)
        return completar({"id": achado.id, "titulo": achado.titulo, "orgao": d.get("orgao"), "uf": d.get("uf"), "oficial": achado.link_oficial,
                          "divulgacao": achado.link_divulgacao, "fim": iso.group(1) if iso else None, "ini": None, "prazo_texto": texto_prazo,
                          "objeto_texto": itens.get("Objeto"), "valor_texto": itens.get("Valor"), "territorio": itens.get("Território")})

    def achar(self, achado: Any) -> tuple[str, str] | None:
        """(o livro que já existe, o motivo), ou None. Com mais de um livro possível, só o mais parecido."""
        f = self.ficha(achado)
        if f["partes"]["prazo"] == SEM or not f["nome"]:
            return None
        if self._livros is None:
            self._livros = [lv for lv in carregar_se_der(self._con) if not lv["id"].startswith("captacao-") and lv.get("tipo_livro") != "mecanismo"]
            self._peso = pesos(self._livros)
            self._maior = max(self._peso.values(), default=0.0)
        melhor = max(((*m, lv["id"]) for lv in self._livros if (m := mesmo_livro(f, lv, self._peso, self._maior))), default=None)
        return (melhor[2], melhor[1]) if melhor else None

    def lembrar(self, livro: str, achado: Any) -> None:
        if self._livros is not None:
            self._livros.append({**self.ficha(achado), "id": livro})
