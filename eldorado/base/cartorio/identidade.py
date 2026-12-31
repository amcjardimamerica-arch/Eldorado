"""A identidade das oportunidades (titular, 24/10/2026): a mesma oportunidade não pode ter mais de um livro. O que já tem
livro agrega ao livro existente; o que está repetido no banco é reunido num só livro.

Mesma oportunidade = o mesmo título (sem acentos, pontuação e o sufixo de estado/cidade que o sistema acrescenta) E pelo
menos uma prova a mais: o mesmo link (oficial ou de divulgação), ou o mesmo prazo final e o mesmo território. Nunca une
com conflito: prazos finais diferentes (edições diferentes) ou municípios diferentes. Títulos genéricos ("Edital 2026",
"Chamamento público nº 06/2026") só se unem com o mesmo link.

A união é completa e nada se apaga: os achados e as certidões do livro unido passam ao livro que fica, os links que faltam
são completados, e o unido ganha a situação "unido" (a tabela uniao aponta para o que ficou).
"""
from __future__ import annotations

import html
import re
import sqlite3
import unicodedata
from collections import defaultdict
from collections.abc import Container
from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Any

from ..missao.itens import melhor
from ..missao.territorio import cidade_citada, nome_de_cidade

PALAVRAS_VAZIAS = {"de", "da", "do", "das", "dos", "e", "a", "o", "as", "os", "para", "em", "no", "na", "nos", "nas", "por", "com",
                   "edital", "editais", "chamamento", "chamada", "publico", "publica", "processo", "selecao", "n", "numero",
                   "abre", "abertas", "inscricoes", "inscricao", "aviso", "como", "uma", "um", "sobre", "programa"}
RANK = {"ouro": 3, "prata": 2, "bronze": 1, "sem": 0, None: 0}


LUGARES = ("acre", "alagoas", "amapa", "amazonas", "bahia", "ceara", "distrito federal", "espirito santo", "goias", "maranhao",
           "mato grosso", "mato grosso do sul", "minas gerais", "para", "paraiba", "parana", "pernambuco", "piaui", "rio de janeiro",
           "rio grande do norte", "rio grande do sul", "rondonia", "roraima", "santa catarina", "sao paulo", "sergipe", "tocantins",
           "brasil", "nacional", "internacional")


# 14/12/2026 (parecer de certificação P1): o código que o agregador cola no fim do título (AltEditais: um identificador
# "e84ca536-0b36-46f3-…"; Capitaai: "em77k4", "g6iv4p"; Editais do Brasil: "3aabf684"; o "2026encerrado"; o "até 30 de abr.
# de 2027" do guia) fazia o mesmo edital nunca ter o mesmo nome — 1.193 livros com o código no título.
_CAUDA_AGREGADOR = (re.compile(r"\s[0-9a-f]{8}(?:\s[0-9a-f]{1,12}){1,4}$"),          # o identificador (uuid), inteiro ou cortado
                    re.compile(r"\s(?=[a-z0-9]{5,16}$)(?=[a-z]*\d)(?=\d*[a-z])(?![a-z]{2,}\d{2,4}$)[a-z0-9]+$"))  # o código misto


def sem_codigo_do_agregador(t: str) -> str:
    """O título normalizado sem o código do agregador no fim (nunca tira uma palavra como "covid19" ou "hpc2025")."""
    t = re.sub(r"\b(20\d{2})encerrad[oa]\b", r"\1", t)
    t = re.sub(r"\s*ate \d{1,2} de [a-z]{3,9} de 20\d{2}$", "", t)
    for _ in range(3):
        novo = t
        for rx in _CAUDA_AGREGADOR:
            novo = rx.sub("", novo).strip()
        if novo == t:
            break
        t = novo
    return t


_LIDO_DUAS_VEZES = re.compile("[ÃÂâ][^\x00-\x7f]")


_PONTUACAO = "–—“”‘’…•"


def _lido_certo(t: str) -> str:
    """O texto em utf-8 lido como latin-1, de volta às letras dele; o texto certo, em que a conversão falha, fica como está. 31/12/2026: o motor já
    entrega o «–» arrumado, e ele sozinho fazia a conversão do texto inteiro falhar: aí vale letra a letra, se todas as outras se convertem."""
    try:
        return t.encode("cp1252").decode("utf-8")
    except UnicodeError:
        pass
    try:
        return re.sub(rf"[^\x00-\x7f{_PONTUACAO}]+", lambda m: m.group(0).encode("cp1252").decode("utf-8"), t)
    except UnicodeError:
        return t


def sem_codigo_de_pagina(texto: str | None) -> str:
    """O texto com as letras dele, sem o código da página: «&#8211;» é «–», «PrÃªmio» é «Prêmio».

    25/12/2026: 185 livros vivos tinham o título assim («Edital nº 001/2026 &#8211; Inscrições abertas»), 170 deles do Espião."""
    t = texto or ""
    if _LIDO_DUAS_VEZES.search(t):
        t = _lido_certo(t)
    for _ in range(2):                            # «&amp;#8211;»: o código dentro do código
        if "&" in t:
            t = html.unescape(t)
    return t


@lru_cache(maxsize=131072)                        # 31/12/2026 (o teste de carga): 86 mil chamadas por etapa para 9 mil títulos; o texto só depende do título
def titulo_normal(t: str | None) -> str:
    t = sem_codigo_de_pagina(t)                   # 25/12/2026: «X &#8211; Y» e «X – Y» são o mesmo título (o código entrava como palavra: «8211»)
    t = re.sub(r"(?i)(?<=[a-zà-ú])(até\s+\d{1,2}\s+de\s)", r" \1", t)    # o "até" colado ("Centro de Teatroaté 30 de abr.")
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    # o sufixo de lugar acrescentado pelo sistema (" — Goiás", " — Goiás / Cidade", " — Brasil"), repetido ou não; só o que
    # É um lugar (25/10/2026: " - Circo", " - Dança" saíam junto e os editais da PNAB ficavam com o mesmo nome)
    while True:
        m = re.search(r"\s+[—–-]\s+([^—–-]{2,60})$", t)
        if not m or not (m.group(1).strip().split(" / ")[0].strip() in LUGARES or " / " in m.group(1)):
            break
        t = t[: m.start()]
    return sem_codigo_do_agregador(re.sub(r"[^a-z0-9]+", " ", t).strip())


_TABELA_MPT = re.compile(r"\bdestinacao de recursos ou bens n?o? ?\d{6} 20\d\d\b")


def generico(t: str) -> bool:
    """Título que não identifica a oportunidade sozinho (poucas palavras próprias)."""
    if _TABELA_MPT.search(t):                     # 31/12/2026: na tabela do MPT o título só muda no número («nº 010657.2025»): 30 editais viraram 1 livro
        return True
    proprias = [w for w in t.split() if w not in PALAVRAS_VAZIAS and not w.isdigit() and len(w) > 2]
    return len(proprias) < 3


def _link(u: str | None) -> str:
    return re.sub(r"^https?://(www\.)?", "", (u or "").strip().lower()).rstrip("/")


NUMERO_DO_ATO = re.compile(r"\b\d{1,4}\s*/\s*20\d\d\b")


def lugar_normal(t: str | None) -> str:
    """«Três Ranchos - Go» e «Três Ranchos» são o mesmo lugar."""
    return titulo_normal(t).removesuffix(" go")


def ato_do_generico(titulo: str | None, link: str | None, lugar: str | None = None) -> str | None:
    """O que identifica o título genérico: o próprio título com o número, o lugar e o link (R22). Os vários atos do MESMO edital na mesma edição do
    Diário (o aviso, o edital, os envelopes: `…pdf#ato-390`, `#ato-391`) têm o mesmo número e o mesmo lugar, e ficam num livro só; sem número, vale
    o ato. None para o título que identifica sozinho."""
    t = titulo_normal(titulo)
    if not link or not generico(t):
        return None
    u = _link(link)
    if NUMERO_DO_ATO.search(titulo or ""):
        u = re.sub(r"#ato-\d+$", "", u)
    if _TABELA_MPT.search(t):                     # o número e o procedimento já estão no título; o «arq=» do endereço é um código do site
        u = u.split("?")[0]
    return f"{t}|{lugar_normal(lugar)}|{u}"


def indice(lv: dict[str, Any]) -> str | None:
    """A chave do índice (titular, 25/10/2026): NÍVEL · ÁREA · SITE; o prazo e o objeto confirmam depois, e o nome é a
    última parte. Sem nível ou sem site, o livro não tem índice (vale o nome e o link)."""
    nivel, area, _prazo, site = (lv.get("codigo") or "? · ? · ? · ?").split(" · ")
    return None if "?" in (nivel, site) else f"{nivel} · {area} · {site}"


def mesma_oportunidade(a: dict[str, Any], b: dict[str, Any]) -> str | None:
    """O motivo, se a e b são a mesma oportunidade; None, se não (ou se há conflito). A ordem da titular: o índice
    identifica (nível, área e site), o prazo e o objeto confirmam ou separam, e o nome é a última parte."""
    ia, ib = indice(a), indice(b)
    if ia and ia == ib:
        if a.get("fim") and b.get("fim") and a["fim"] != b["fim"]:
            return None                                              # prazos diferentes: edições ou oportunidades diferentes
        if not nome_muito_diferente(a, b):
            return f"o mesmo índice ({ia}), o prazo compatível e o mesmo nome"
    if not a["t"] or a["t"] != b["t"]:
        return None
    if a.get("fim") and b.get("fim") and a["fim"] != b["fim"]:
        return None                                                  # prazos diferentes: edições diferentes
    if a.get("municipio") and b.get("municipio") and a["municipio"] != b["municipio"]:
        return None
    if a.get("uf") and b.get("uf") and a["uf"] != b["uf"] and "BR" not in (a["uf"], b["uf"]):
        return None                                                  # UFs diferentes nunca se unem («BR» é a fonte que não disse o estado)
    links_a = {x for x in (_link(a.get("oficial")), _link(a.get("divulgacao"))) if x}
    links_b = {x for x in (_link(b.get("oficial")), _link(b.get("divulgacao"))) if x}
    if links_a & links_b:
        return "o mesmo título e o mesmo link"
    if generico(a["t"]):
        return None                                                  # o genérico só se une pelo link
    territorio = (not a.get("uf") or not b.get("uf") or a["uf"] == b["uf"])
    if a.get("fim") and a.get("fim") == b.get("fim") and territorio:
        return "o mesmo título, o mesmo prazo final e o mesmo território"
    return None


# ------------------------------------------------------------------ a mesma oportunidade por características (01/11/2026)
# Titular, 01/11/2026: "é inadmissível abrir uma oportunidade e não ligar a um livro que já exista dela ou criar 2 livros
# da mesma oportunidade". A regra acima só reconhecia o índice igual ou o TÍTULO idêntico: a mesma oportunidade divulgada
# com outro título, em outro canal (o site da prefeitura e o Diário Oficial, o portal e a notícia), nunca era unida
# (ex.: op-690f9928042c e op-6e1743f5d723, Colinas do Sul). Agora as características também identificam, com provas de
# diferença que separam o que só se parece (as categorias da PNAB Goiás, os editais 09 e 10 de Goiânia, SEJUS-PI 02 e 03).
VAZIAS_CAR = PALAVRAS_VAZIAS | {"premio", "premios", "premiacao", "cultural", "cultura", "projeto", "projetos", "goias", "brasil", "go",
                                "nacional", "pdf", "aberto", "publicado", "diario", "oficial"}
HOSTS_GERAIS = ("pncp.gov.br", "prosas", "instagram", "facebook", "mapas", "youtube", "linkedin", "in.gov.br", "queridodiario",
                "editais.org", "x.com", "twitter", "google", "bit.ly", "wordpress.com", "wixsite", "blogspot")


def _palavras(t: str | None) -> set[str]:
    return {w for w in titulo_normal(t).split() if w not in VAZIAS_CAR and len(w) > 2 and not w.isdigit()}


_LEI_CITADA = re.compile(r"\b(?:lei|lc|decreto)(?:[\s-]+(?:complementar|federal|estadual|municipal|distrital|lei))*\s*(?:n[º°o.]*)?\s*\d[\d.]*"
                         r"(?:\s\d{3}\b)?(?:\s*/\s*\d{2,4})?")


def sem_a_lei(t: str | None) -> str:
    """O título em minúsculas e sem acento, sem a lei que ele cita. 25/12/2026: «… PNAB (Lei nº 14.399/2022)» dava os números 14 e 399 a todo edital
    da PNAB, e dois editais de números diferentes pareciam ter um em comum. «nº 09.004/2026» é um número só."""
    return re.sub(r"\b(\d{1,3})\.(\d{3})(?=\s*/\s*20\d\d\b)", r"\1\2", _LEI_CITADA.sub(" ", _sem_acento(t or "")))


def _numeros(t: str | None) -> set[str]:
    """Os números do edital no título ("nº 09/2026", "Edital 10", "02/2026", "Chamamento 001/2026")."""
    bruto = sem_a_lei(t)
    achados = {m.lstrip("0") or "0" for m in re.findall(r"\b(\d{1,6})\s*/\s*20\d{2}\b", bruto)}
    achados |= {m.lstrip("0") or "0" for m in re.findall(r"\b(\d{6})\.20\d{2}\b(?!\.\d)", bruto)}    # 31/12/2026: o número do MPT (o do procedimento segue com «.18»)
    rx = r"(?:\bn[º°o.]?\s*|\bnumero\s+|\bedital\s+|\bchamada\s+|\bchamamento\s+)(\d{1,4})\b"
    return achados | {m.lstrip("0") or "0" for m in re.findall(rx, bruto)}


@lru_cache(maxsize=16384)
def _do_edital(titulo: str | None, gravado: str | None, *links: str | None) -> frozenset[str]:
    from ..comandante.organizar import numero_no_arquivo
    if do_titulo := {n for n in _numeros(titulo) if not re.fullmatch(r"20\d\d", n)}:      # «Edital 2026»: o ano não é o número
        return frozenset(do_titulo)
    if m := re.match(r"\s*0*(\d{1,4})\b", gravado or ""):
        return frozenset({m[1]})
    return frozenset(n.split("/")[0] for n in map(numero_no_arquivo, links) if n)


def numeros_do_edital(lv: dict[str, Any]) -> frozenset[str]:
    """O número do edital: o do título; na falta, o que a ficha guarda; na falta, o do nome do arquivo. 25/12/2026: dois editais ABERTOS (o 005/2026 de
    Sergipe e o 05/2026 do Espírito Santo) sumiram no livro de outro porque o título não traz o número, e o endereço do documento traz."""
    return _do_edital(lv.get("titulo"), lv.get("edital_numero"), lv.get("oficial"), lv.get("divulgacao"))


def _host(u: str | None) -> str:
    m = re.match(r"https?://(www\.)?([^/]+)", (u or "").strip().lower())
    return m.group(2) if m else ""


@lru_cache(maxsize=65536)
def comarca(titulo: str | None) -> tuple[str, ...]:
    """O nome da comarca no título («Comarca de Caldas Novas divulga edital…» → caldas, novas): a primeira palavra e as que seguem, enquanto
    forem de nome de lugar."""
    m = re.search(r"\bcomarca d[aeo]s? (.+)", titulo_normal(titulo))
    nome: list[str] = []
    for w in (m.group(1).split() if m else ()):
        if w in PALAVRAS_VAZIAS:
            continue
        if nome and w not in toponimos():
            break
        nome.append(w)
    return tuple(nome)                               # fica guardado para o próximo pedido: quem recebe não pode mudar


def outra_comarca(a: str | None, b: str | None) -> bool:
    """25/12/2026: o edital da Comarca de Vazante (MG) entrou no livro do da Comarca de Caldas Novas: o mesmo prazo, e «comarca» e «destinação» como
    nome próprio. Cada comarca faz o seu edital das penas pecuniárias."""
    ca, cb = comarca(a), comarca(b)
    return bool(ca and cb) and ca[:len(cb)] != cb[:len(ca)]


def outro_municipio(a: str | None, b: str | None) -> bool:
    """«Cachoeira» e «Cachoeira Dourada» não se contradizem: a ficha antiga guardava só o começo do nome."""
    ma, mb = titulo_normal(a), titulo_normal(b)
    return bool(ma and mb) and not (f"{ma} ".startswith(f"{mb} ") or f"{mb} ".startswith(f"{ma} "))


def _prova_de_outro(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """O que separa em toda regra: o prazo, a abertura, a comarca, o município, o número do edital, e a linguagem ou o público dos editais irmãos."""
    from .localizador import AREAS, irmaos
    if any(a.get(k) and b.get(k) and a[k] != b[k] for k in ("fim", "ini")):
        return True
    ta, tb = a.get("titulo"), b.get("titulo")
    if outra_comarca(ta, tb) or irmaos(ta, tb, AREAS) or outro_municipio(a.get("municipio"), b.get("municipio")):
        return True
    na, nb = numeros_do_edital(a), numeros_do_edital(b)
    return bool(na and nb and not na & nb)


def conflito(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Prova de que são oportunidades DIFERENTES (nunca se unem, nem em cadeia)."""
    if _prova_de_outro(a, b):
        return True
    pa, pb = _palavras(a.get("titulo")), _palavras(b.get("titulo"))
    jt = len(pa & pb) / max(1, len(pa | pb))
    return .3 <= jt < .85 and bool(pa - pb) and bool(pb - pa) and _irmaos(a.get("titulo"), b.get("titulo"))


def _irmaos(ta: str | None, tb: str | None) -> bool:
    """Títulos da mesma família com a parte própria diferente ("PNAB Goiás - Teatro" × "PNAB Goiás - Circo")."""
    a, b = titulo_normal(ta).split(), titulo_normal(tb).split()
    comum = 0
    for x, y in zip(a, b, strict=False):
        if x != y:
            break
        comum += 1
    return comum >= 2


def mesma_por_caracteristicas(a: dict[str, Any], b: dict[str, Any]) -> str | None:
    """O motivo, se a e b são a mesma oportunidade pelas características (o título pode ser diferente)."""
    if not (a.get("fim") and a.get("fim") == b.get("fim") and a.get("ini") and a.get("ini") == b.get("ini")):
        return None                                                  # o mesmo período de inscrição é obrigatório
    if conflito(a, b):
        return None
    ha = {_host(a.get("oficial")), _host(a.get("divulgacao"))} - {""}
    hb = {_host(b.get("oficial")), _host(b.get("divulgacao"))} - {""}
    sites = sorted(h for h in ha & hb if not any(g in h for g in HOSTS_GERAIS) and h != "gov.br")
    pa, pb = _palavras(a.get("titulo")), _palavras(b.get("titulo"))
    jt = len(pa & pb) / max(1, len(pa | pb))
    oa, ob = _palavras(a.get("objeto")), _palavras(b.get("objeto"))
    jo = len(oa & ob) / max(1, len(oa | ob)) if oa and ob else 0.0
    va, vb = titulo_normal(a.get("valor")), titulo_normal(b.get("valor"))
    mesmo_valor = bool(va and va == vb and re.search(r"\d", va))
    if sites and jo >= .5:
        return f"o mesmo site ({sites[0]}), o mesmo período de inscrição ({a['ini']} a {a['fim']}) e o mesmo objeto"
    if sites and mesmo_valor and jt >= .2:
        return f"o mesmo site ({sites[0]}), o mesmo período de inscrição ({a['ini']} a {a['fim']}) e o mesmo valor"
    if jt >= .85 and (sites or jo >= .5):
        return f"o mesmo nome e o mesmo período de inscrição ({a['ini']} a {a['fim']})"
    return None


# ------------------------------------------------------------------ o código da oportunidade (25/10/2026)
AREAS = (("CUL", r"cultur|arte|patrim|audiovis|music|teatr|danca|literat|aldir|pnab|rouanet"), ("ESP", r"esport|atleta|paradesport|lazer"),
         ("EDU", r"educa|escol|ensino|bolsa de estudo|capacita"), ("AMB", r"ambient|clima|sustent|florest|agua|biodivers|cerrado"),
         ("SAU", r"saude|sus\b|hospital|medic"), ("SOC", r"assistencia social|social|crianca|idoso|vulnerab|fome|direitos da"),
         ("CIE", r"ciencia|tecnolog|inovac|pesquisa|cnpq|fapeg|finep"), ("DIR", r"direitos humanos|igualdade|mulher|lgbt|racial|indigen"))
NIVEL = {"internacional": "INT", "federal": "FED", "nacional": "FED", "estadual": "EST", "municipal": "MUN", "privada": "PRI"}


def _sem_acento(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def codigo(lv: dict[str, Any]) -> str:
    """NÍVEL · ÁREA · PRAZO · SITE (o que falta fica marcado com ?)."""
    esfera, abr = (lv.get("esfera") or "").lower(), (lv.get("abrangencia") or "").lower()
    nivel = NIVEL.get(esfera) or ("INT" if "internac" in abr else "MUN" if abr.startswith("municipal") else "EST" if abr.startswith("estadual")
                                  else "FED" if abr == "nacional" else "?")
    if nivel in ("EST", "MUN") and lv.get("uf"):
        nivel += "-" + str(lv["uf"]).upper()
    fonte = _sem_acento(lv.get("area") or "") or _sem_acento(lv.get("titulo") or "")
    areas = [a for a, rx in AREAS if re.search(rx, fonte)]
    area = areas[0] if len(areas) == 1 else ("MUL" if areas else "?")
    prazo = (lv.get("fim") or "").replace("-", "")[:8] or "SEM-PRAZO"
    site = re.sub(r"^www\.", "", (re.sub(r"^https?://", "", (lv.get("oficial") or "").lower()).split("/")[0])) or "?"
    return f"{nivel} · {area} · {prazo} · {site}"


NUM = re.compile(r"n[ºo°.]*\s*(\d{1,4})\s*/\s*(\d{2,4})")


def _tokens(t: str) -> set[str]:
    return {w for w in t.split() if w not in PALAVRAS_VAZIAS and len(w) > 2 and not w.isdigit()}


def nome_muito_diferente(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Com o mesmo código, só se separa com o nome muito diferente: números de edital diferentes, objetos certificados
    diferentes, ou pouco em comum nos nomes (o caso da Aldir Blanc: os mesmos dados e objetos diferentes)."""
    na, nb = NUM.search(_sem_acento(a.get("titulo") or "")), NUM.search(_sem_acento(b.get("titulo") or ""))
    if na and nb and (int(na.group(1)), na.group(2)[-2:]) != (int(nb.group(1)), nb.group(2)[-2:]):
        return True
    oa, ob = _tokens(titulo_normal(a.get("objeto"))), _tokens(titulo_normal(b.get("objeto")))
    if oa and ob and len(oa & ob) / len(oa | ob) < 0.4:
        return True
    ta, tb = _tokens(a["t"]), _tokens(b["t"])
    if not ta or not tb or len(ta & tb) / len(ta | tb) < 0.5:
        return True
    # cada nome com uma palavra ou um número que o outro não tem: são objetos diferentes (a PNAB Goiás: Circo × Dança;
    # o Goyazes: até R$ 20 mil × de R$ 20 mil a R$ 250 mil); os repetidos de verdade diferem só por acréscimos de um lado
    da, db = set(a["t"].split()) - set(b["t"].split()), set(b["t"].split()) - set(a["t"].split())
    substantivas = lambda x: {w for w in x if (w.isdigit() or (w not in PALAVRAS_VAZIAS and len(w) > 2))}  # noqa: E731
    return bool(substantivas(da)) and bool(substantivas(db))



from .origem import link_especifico  # noqa: E402 — C-14


def _link_normal(url: str) -> str:
    return re.sub(r"^https?://(www\.)?", "", (url or "").strip().lower()).rstrip("/")


def mesmo_link_especifico(a: dict[str, Any], b: dict[str, Any]) -> str | None:
    """17/11/2026 (C-14): o mesmo link oficial específico (o documento ou a página daquela oportunidade) — 33 links repetidos
    entre livros vivos, 9 no Farol (PRONON 06/2026 em 4 livros, APC Japão em 3). O conflito (datas, município, número do
    edital) continua impedindo a união."""
    from ..comandante.organizar import DIARIO, um_so_edital
    if DIARIO.search(a.get("oficial") or "") and not um_so_edital(_link_normal(a["oficial"])):
        return None                                               # 31/12/2026: o Diário Oficial inteiro traz os atos de todos
    if link_especifico(a.get("oficial")) and _link_normal(a["oficial"]) == _link_normal(b.get("oficial") or ""):
        return "o mesmo link oficial específico (o mesmo documento da oportunidade)"
    return None

# ------------------------------------------------------------------ o mesmo nome próprio e o mesmo prazo (14/12/2026)
# Parecer de certificação P1: a notícia, o agregador e o financiador dão títulos diferentes à mesma oportunidade ("Prêmio
# Isabel Salgado destina R$ 975 mil…" × "OSCs lideradas por atletas podem receber… no Prêmio Isabel Salgado"), com links de
# sites diferentes e quase sempre sem o início da inscrição — 14 livros do Isabel Salgado, 9 no Farol, e as regras acima
# juntavam 1 grupo só. O que os identifica: o MESMO PRAZO FINAL e pelo menos 2 palavras RARAS do nome (o nome próprio do
# prêmio, do financiador, do programa). Nunca une: com conflito (datas, município, número do edital, estados diferentes),
# irmãos do mesmo órgão com documentos diferentes (Funarte Aberta: Centro Técnico × Centro de Teatro), livro vivo com livro
# arquivado, nem livros com vereditos do Chrome que discordam. Na dúvida (o grupo com qualquer conflito), não une nada.
PALAVRAS_DE_NOTICIA = {"abre", "abertas", "abertos", "aberto", "recebe", "recebem", "lanca", "lancam", "lancado", "oferece", "destina", "podem",
                       "pode", "receber", "ate", "iniciativas", "organizacoes", "oscs", "osc", "sociais", "social", "inscricoes", "novo", "nova",
                       "apoio", "apoiar", "apoia", "premio", "premios", "projetos", "instituto", "fundacao", "that", "the", "and", "for",
                       "grants", "call", "esta", "estao", "seleciona", "selecionar", "prorroga", "prorrogado", "concorrer", "candidaturas",
                       "oportunidade", "oportunidades", "reais", "milhoes", "prefeitura", "governo", "secretaria", "federal", "estadual",
                       "municipal", "entidades", "fins", "lucrativos", "ongs", "acoes", "acao", "iniciativa", "terceira", "segunda",
                       "primeira", "edicao", "guia", "captacao", "prazos", "noticias", "inscreva", "participe", "saiba", "mais",
                       "prorrogadas", "prorrogada", "prorrogam", "anuncia", "anunciam", "publica", "divulga", "amplia", "ampliam",
                       "fortalece", "fortalecem", "geram", "gera", "estados", "geral", "cronograma", "vagas", "taxas", "finalistas",
                       "selecionados", "selecionadas", "resultado", "resultados", "legenda", "aberta", "encerra", "encerram", "lancada",
                       "janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro",
                       "dezembro", "semana", "hoje", "amanha", "ultimos", "ultimas", "dias", "brasileiros", "brasileiras", "brasileira",
                       # 25/12/2026: as palavras do modelo dos editais da PNAB e dos fundos da infância, iguais em toda cidade
                       "ambientes", "espacos", "continuada", "continuadas", "continuado", "continuados", "manutencao", "infancia", "adolescencia"}
RARA_ATE, RARAS_EM_COMUM = 20, 2          # a palavra é rara em até 20 livros vivos; 2 raras em comum com o mesmo prazo final
FASES_VIVAS = {"recepcao", "preparacao", "validacao", "analise externa", "farol"}
VEREDITO_VALIDO, VEREDITO_FORA = {"valido"}, {"descartar", "arquivar", "encerrada"}
HOSTS_DE_ARQUIVO = ("oraclecloud", "amazonaws", "googleapis", "drive.google", "dropbox", "cloudfront", "blob.core", "sharepoint")


_TOPONIMOS: set[str] | None = None


def toponimos() -> set[str]:
    """As palavras de nome de lugar (os 246 municípios de Goiás, os estados e as capitais): o lugar sozinho nunca identifica
    a oportunidade (PNAB Alto Horizonte × outro edital de Alto Horizonte com o mesmo prazo)."""
    global _TOPONIMOS
    if _TOPONIMOS is None:
        import json
        from pathlib import Path
        nomes = list(LUGARES)
        try:
            t = json.loads((Path(__file__).resolve().parents[3] / "config/missao/territorio_goias.json").read_text(encoding="utf-8"))
            nomes += t.get("municipios", []) + [x for v in t.get("outros_estados", {}).values() for x in (v.get("nome"), v.get("capital")) if x]
        except (OSError, ValueError):
            pass
        _TOPONIMOS = {w for n in nomes for w in titulo_normal(n).split() if len(w) > 3}
    return _TOPONIMOS


def palavras_raras(t: str | None) -> set[str]:
    return {w for w in titulo_normal(t).split()
            if len(w) > 3 and w not in VAZIAS_CAR and w not in PALAVRAS_DE_NOTICIA and not any(c.isdigit() for c in w)}


def conflito_firme(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """O conflito que separa pelo prazo final e o nome próprio: as provas de sempre, estados diferentes (o nacional convive com qualquer estado) e
    os irmãos do mesmo órgão (o mesmo site, documentos oficiais diferentes)."""
    if _prova_de_outro(a, b):
        return True
    ua, ub = (a.get("uf") or "").upper(), (b.get("uf") or "").upper()
    return bool(ua and ub and ua != ub and "BR" not in (ua, ub)) or dois_documentos(a, b)


def dois_documentos(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """O mesmo site com dois documentos oficiais diferentes: costumam ser editais irmãos (Funarte Aberta: um por espaço). 25/12/2026: menos quando a
    página oficial de um é a de divulgação do outro (o regulamento em PDF e a página do Labora 2027, um no Farol e o outro parado)."""
    oa, ob = a.get("oficial"), b.get("oficial")
    if not (link_especifico(oa) and link_especifico(ob)) or _host(oa) != _host(ob) or any(g in _host(oa) for g in HOSTS_GERAIS + HOSTS_DE_ARQUIVO):
        return False
    na, nb = _link_normal(oa), _link_normal(ob)
    return na != nb and na != _link_normal(b.get("divulgacao")) and nb != _link_normal(a.get("divulgacao"))


def _contexto(con: sqlite3.Connection) -> tuple[dict[str, str], dict[str, str]]:
    """A fase de cada livro e a última decisão do Chrome (para não unir vivo com arquivado, nem vereditos que discordam)."""
    fase: dict[str, str] = {}
    ultimo: dict[str, str] = {}
    try:
        fase = dict(con.execute("SELECT livro_id, fase FROM passaporte").fetchall())
    except sqlite3.Error:
        pass
    try:
        from .edicao import aberturas
        abertas = aberturas(con)                       # 25/12/2026: o veredito da edição passada não discorda do da atual
        for lid, dec, em in con.execute("SELECT livro_id, decisao, em FROM veredito WHERE origem = 'chrome' ORDER BY em, id"):
            if (em or "") >= abertas.get(lid, ""):
                ultimo[lid] = dec
    except sqlite3.Error:
        pass
    return fase, ultimo


def pelo_nome_proprio(livros: list[dict[str, Any]], fase: dict[str, str], veredito: dict[str, str]) -> list[tuple[list[str], str]]:
    """Os grupos do mesmo prazo final e do mesmo nome próprio: [(ids, motivo)]. Só o grupo sem nenhum conflito interno."""
    raras = {lv["id"]: palavras_raras(lv.get("titulo")) for lv in livros}
    df: dict[str, int] = defaultdict(int)
    for ws in raras.values():
        for w in ws:
            df[w] += 1
    por_fim: dict[str, list[dict]] = defaultdict(list)
    for lv in livros:
        if lv.get("fim"):
            por_fim[lv["fim"]].append(lv)
    vivo = lambda x: fase.get(x) in FASES_VIVAS if fase.get(x) else None   # noqa: E731

    def compativeis(a: dict, b: dict) -> bool:
        va, vb = vivo(a["id"]), vivo(b["id"])
        if va is not None and vb is not None and va != vb:
            return False                                             # o vivo nunca se une ao arquivado por esta regra
        da, db = veredito.get(a["id"]), veredito.get(b["id"])
        return not ((da in VEREDITO_VALIDO and db in VEREDITO_FORA) or (db in VEREDITO_VALIDO and da in VEREDITO_FORA))
    saida = []
    for fim, lista in por_fim.items():
        if len(lista) < 2 or len(lista) > 400:
            continue
        pai = {lv["id"]: lv["id"] for lv in lista}

        def raiz(x: str, pai: dict[str, str] = pai) -> str:
            while pai[x] != x:
                x = pai[x]
            return x
        comuns: dict[str, set[str]] = defaultdict(set)              # o livro → as palavras raras que o ligaram
        for k, a in enumerate(lista):
            for b in lista[k + 1:]:
                comum = {w for w in raras[a["id"]] & raras[b["id"]] if df[w] <= RARA_ATE}
                if len(comum) >= RARAS_EM_COMUM and comum - toponimos() and compativeis(a, b):
                    ra, rb = raiz(a["id"]), raiz(b["id"])
                    if ra != rb:
                        pai[rb] = ra
                    comuns[a["id"]] |= comum
                    comuns[b["id"]] |= comum
        comp: dict[str, list[dict]] = defaultdict(list)
        for lv in lista:
            comp[raiz(lv["id"])].append(lv)
        for membros in comp.values():
            if len(membros) < 2:
                continue
            if any(conflito_firme(x, y) or not compativeis(x, y) for k, x in enumerate(membros) for y in membros[k + 1:]):
                continue                                             # na dúvida, não une
            nomes = sorted(set().union(*(comuns[m["id"]] for m in membros)), key=lambda w: (df[w], w))
            saida.append(([m["id"] for m in membros], f"o mesmo prazo final ({fim}) e o mesmo nome próprio ({', '.join(nomes[:4])})"))
    return saida


def numeros_gravados(con: sqlite3.Connection) -> dict[str, str]:
    """O número do edital que a ficha guarda (o banco dos ensaios não tem a coluna)."""
    try:
        return dict(con.execute("SELECT livro_id, edital_numero FROM livro_dados WHERE edital_numero IS NOT NULL").fetchall())
    except sqlite3.OperationalError as e:
        if "no such" not in str(e):
            raise
        return {}


def _municipios(con: sqlite3.Connection, da_ficha: dict[str, str | None]) -> dict[str, str]:
    """O município de cada livro, pelo nome inteiro: o da ficha, quando é uma cidade de verdade; senão, o do Território certificado. 25/12/2026: a ficha
    dizia «nacional», e o chamamento de Manaus tinha engolido o de Aparecida de Goiânia, com o mesmo texto de modelo e o mesmo prazo."""
    certificado: dict[str, list[dict[str, Any]]] = defaultdict(list)
    cur = con.execute("SELECT * FROM certidao WHERE item = 'Território' AND situacao = 'comprovado'")
    nomes = [c[0] for c in cur.description]
    for r in cur:
        certificado[r[nomes.index("livro_id")]].append(dict(zip(nomes, r, strict=True)))
    saida = {}
    for lid, ficha in da_ficha.items():
        cidade = nome_de_cidade((ficha or "").split())
        if not cidade and lid in certificado:
            cidade = cidade_citada(melhor(certificado[lid])["Território"]["valor"])
        if cidade:
            saida[lid] = cidade[0]
    return saida


def _livros(con: sqlite3.Connection) -> list[dict[str, Any]]:
    con.row_factory = sqlite3.Row
    linhas = con.execute(
        "SELECT l.id, l.titulo, l.uf, l.link_oficial AS oficial, l.link_divulgacao AS divulgacao, l.estrela, l.criado_em, "
        "d.inscricao_fim AS fim, d.inscricao_inicio AS ini, d.municipio, d.esfera, d.abrangencia, d.area, "
        "(SELECT c.valor FROM certidao c WHERE c.livro_id = l.id AND c.item = 'Valor' AND c.situacao = 'comprovado' ORDER BY c.id DESC LIMIT 1) AS valor, "
        "(SELECT c.valor FROM certidao c WHERE c.livro_id = l.id AND c.item = 'Objeto' AND c.situacao = 'comprovado' ORDER BY c.id DESC LIMIT 1) AS objeto, "
        "(SELECT COUNT(*) FROM certidao c WHERE c.livro_id = l.id AND c.situacao = 'comprovado') AS certs "
        "FROM livro l LEFT JOIN livro_dados d ON d.livro_id = l.id WHERE l.situacao NOT IN ('excluido', 'unido')").fetchall()
    con.row_factory = None
    saida = [{**dict(r), "t": titulo_normal(r["titulo"])} for r in linhas]
    numeros, municipios = numeros_gravados(con), _municipios(con, {lv["id"]: lv["municipio"] for lv in saida})
    for lv in saida:
        lv |= {"municipio": municipios.get(lv["id"]), "edital_numero": numeros.get(lv["id"]), "codigo": codigo(lv)}
    return saida


def grupos(con: sqlite3.Connection) -> list[tuple[str, list[tuple[str, str]]]]:
    """Os livros repetidos: [(o livro que fica, [(o unido, o motivo)])]. Os candidatos vêm de duas chaves (o código
    completo e o nome); as uniões se encadeiam (A = B e B = C: os três num só livro)."""
    livros = _livros(con)
    por_id = {lv["id"]: lv for lv in livros}
    baldes: dict[str, list[dict]] = defaultdict(list)
    for lv in livros:
        if indice(lv):
            baldes["indice:" + indice(lv)].append(lv)                 # o índice identifica os candidatos
        if lv["t"]:
            baldes["nome:" + lv["t"]].append(lv)
        if lv.get("ini") and lv.get("fim"):                            # 01/11/2026: o período identifica os de título diferente
            baldes[f"periodo:{lv['ini']}|{lv['fim']}"].append(lv)
        if link_especifico(lv.get("oficial")):                         # 17/11/2026 (C-14): o mesmo documento oficial
            baldes["oficial:" + _link_normal(lv["oficial"])].append(lv)
    pai: dict[str, str] = {}
    membros_de: dict[str, list[dict]] = {lv["id"]: [lv] for lv in livros}
    catalogo = com_o_catalogo(con) if con is not None else {lv["id"] for lv in livros if do_catalogo(lv["id"])}

    def raiz(x: str) -> str:
        while pai.get(x, x) != x:
            x = pai.get(x, x)
        return x

    def dois_do_catalogo(ra: str, rb: str) -> bool:
        return all(any(x["id"] in catalogo for x in membros_de[r]) for r in (ra, rb))
    motivos: dict[str, str] = {}
    for lista in baldes.values():
        if len(lista) < 2:
            continue
        if len(lista) > 400:                                           # um balde gigante: só os de nome igual se comparam
            sub: dict[str, list] = defaultdict(list)
            for x in lista:
                sub[x["t"]].append(x)
            lista = [x for v in sub.values() if len(v) > 1 for x in v]
        for k, a in enumerate(lista):
            for b in lista[k + 1:]:
                if raiz(a["id"]) == raiz(b["id"]):
                    continue
                m = mesma_oportunidade(a, b) or mesma_por_caracteristicas(a, b) or mesmo_link_especifico(a, b)
                if m:
                    ra, rb = raiz(a["id"]), raiz(b["id"])
                    if dois_do_catalogo(ra, rb) or any(conflito(x, y) for x in membros_de[ra] for y in membros_de[rb]):
                        continue                                     # 01/11/2026: nunca em cadeia sobre um conflito
                    pai[rb] = ra
                    membros_de[ra] = membros_de[ra] + membros_de.pop(rb)
                    motivos[b["id"]] = motivos.get(b["id"]) or m
                    motivos[a["id"]] = motivos.get(a["id"]) or m
    # 14/12/2026 (parecer P1): o mesmo prazo final e o mesmo nome próprio, com títulos e links de sites diferentes
    fase, veredito = _contexto(con) if con is not None else ({}, {})
    for ids, m in pelo_nome_proprio(livros, fase, veredito):
        for b in ids[1:]:
            ra, rb = raiz(ids[0]), raiz(b)
            if ra == rb:
                continue
            if dois_do_catalogo(ra, rb) or any(conflito_firme(x, y) for x in membros_de[ra] for y in membros_de[rb]):
                continue                                             # nunca em cadeia sobre um conflito
            pai[rb] = ra
            membros_de[ra] = membros_de[ra] + membros_de.pop(rb)
            motivos[b] = motivos.get(b) or m
            motivos[ids[0]] = motivos.get(ids[0]) or m
    # 24/12/2026 (R69): o índice de localização (o prazo, o local, o objeto e o valor) indica o livro que já existe
    from . import localizador
    do_indice = {lv["id"]: lv for lv in localizador.carregar_se_der(con)}
    for ia, ib, _s, m in localizador.repetidos(list(do_indice.values())):
        ra, rb = raiz(ia), raiz(ib)
        if ra == rb or ia not in por_id or ib not in por_id:
            continue
        if dois_do_catalogo(ra, rb) or any(localizador.separa(do_indice[x["id"]], do_indice[y["id"]], abertura=False) for x in membros_de[ra]
                                           for y in membros_de[rb] if x["id"] in do_indice and y["id"] in do_indice):
            continue                                                 # nunca em cadeia sobre um conflito
        pai[rb] = ra
        membros_de[ra] = membros_de[ra] + membros_de.pop(rb)
        motivos[ib] = motivos.get(ib) or m
        motivos[ia] = motivos.get(ia) or m
    comp: dict[str, list[dict]] = defaultdict(list)
    for x in list(pai):
        comp[raiz(x)].append(por_id[x])
    for r in list(comp):
        comp[r].append(por_id[r])
    saida = []
    for membros in comp.values():
        membros = list({m["id"]: m for m in membros}.values())
        # 14/12/2026: o livro vivo (do Farol, da esteira) nunca é engolido por um arquivado — fica o vivo, depois o melhor selo
        # 25/12/2026 (R44): sem um do Farol no grupo, o do catálogo fica: ele nunca sai do sistema
        no_farol = any(fase.get(x["id"]) == "farol" for x in membros)
        membros.sort(key=lambda x: (fase.get(x["id"]) == "arquivo", not no_farol and not do_catalogo(x["id"]), -RANK.get(x["estrela"], 0), -x["certs"],
                                    x["criado_em"] or ""))
        fica = membros[0]
        saida.append((fica["id"], [(m["id"], motivos.get(m["id"], "a mesma oportunidade")) for m in membros[1:]]))
    return [g for g in saida if g[1]]


def quem_ficou(livro: str, uniao: dict[str, str], vivos: Container[str]) -> str:
    """O livro vivo a que as uniões levam. Para no primeiro vivo: o par unido nos dois sentidos dava voltas e nunca chegava."""
    vistos = {livro}
    while livro not in vivos and uniao.get(livro) and uniao[livro] not in vistos:
        livro = uniao[livro]
        vistos.add(livro)
    return livro


def do_catalogo(livro: str) -> bool:
    """R44: o livro do catálogo das oportunidades conhecidas da titular, que nunca sai do sistema."""
    return str(livro).startswith("captacao-")


def engole_catalogo(fica: str, unido: str) -> bool:
    """27/12/2026 (R44): o livro do catálogo das oportunidades conhecidas (captacao-*) nunca sai do sistema por ser reunido a um livro
    comum. A página «Campaigns» do Global Fund for Women, achada pelo Espião, engoliu o captacao-254, e o livro que ficou foi ao
    arquivo minutos depois. O catálogo ainda recebe os repetidos dele."""
    return do_catalogo(unido) and not do_catalogo(fica)


def com_o_catalogo(con: sqlite3.Connection) -> set[str]:
    """25/12/2026 (R44): os livros vivos do catálogo, e os que já guardam um dele. A titular listou essas oportunidades uma a uma: duas nunca se reúnem
    sozinhas. 89 das 256 estavam dentro de outros livros, várias só por um endereço geral em comum (a página do Conanda era o link oficial de seis),
    e 11 delas tinham sumido do sistema junto com o livro que as guardava."""
    situacao = dict(con.execute("SELECT id, situacao FROM livro").fetchall())
    vivos = {i for i, s in situacao.items() if s not in ("excluido", "unido")}
    try:
        uniao = dict(con.execute("SELECT livro_unido, livro_que_fica FROM uniao ORDER BY em, rowid").fetchall())
    except sqlite3.OperationalError as e:
        if "no such" not in str(e):
            raise
        uniao = {}                                                   # o banco dos ensaios não tem todas as tabelas
    return {quem_ficou(i, uniao, vivos) for i in situacao if do_catalogo(i)} & vivos


def unir(con: sqlite3.Connection, diario, fica: str, unido: str, motivo: str) -> bool:
    """A união completa (por eventos; nada se apaga). 24/12/2026 (R22): três passos da mesma passagem unem livros, cada um com o seu critério
    de quem fica, e o banco só mostra as uniões depois de aplicadas: o mesmo par era unido nos dois sentidos, e a oportunidade ficava sem
    livro vivo (11 grupos, um com a inscrição aberta). O que já se uniu nesta passagem não se une de novo; quem ficou é seguido até o fim. E dois
    do catálogo não se reúnem, nem um por passo (`com_o_catalogo`). O livro que a validação vai tirar nesta mesma passagem não é o que fica: a
    oportunidade sairia com ele (`resgate.vai_sair`)."""
    from .resgate import vai_sair
    feitas = vars(diario).setdefault("unioes_da_passagem", {})
    fica = quem_ficou(fica, feitas, ())
    if fica == unido or unido in feitas or {fica, unido} & vars(diario).get("separados_da_passagem", set()):
        return False                                             # 31/12/2026 (R28): o banco ainda mostra juntos os que esta passagem separou
    if vai_sair(con, fica, date.today()) and not vai_sair(con, unido, date.today()):
        fica, unido = unido, fica
    if "com_o_catalogo" not in vars(diario):
        vars(diario)["com_o_catalogo"] = com_o_catalogo(con)
    catalogo = vars(diario)["com_o_catalogo"]
    if fica in catalogo and unido in catalogo:
        return False
    if unido in catalogo:
        catalogo.add(fica)
    feitas[unido] = fica
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    diario.emitir("livro.unido", "identidade", {"livro_que_fica": fica, "livro_unido": unido, "em": agora, "motivo": motivo})
    for (aid,) in con.execute("SELECT id FROM achado WHERE livro_id = ?", (unido,)).fetchall():
        diario.emitir("livro.vinculado", "identidade", {"achado_id": aid, "livro_id": fica})
    con.row_factory = sqlite3.Row
    ja = {(r["item"], r["valor"]) for r in con.execute("SELECT item, valor FROM certidao WHERE livro_id = ?", (fica,))}
    for c in con.execute("SELECT * FROM certidao WHERE livro_id = ? AND situacao IN ('comprovado', 'dispensado')", (unido,)).fetchall():
        if (c["item"], c["valor"]) in ja:
            continue
        sha = con.execute("SELECT sha256 FROM documento WHERE id = ?", (c["documento_id"],)).fetchone() if c["documento_id"] else None
        doc = {"documento_sha256": sha[0]} if sha and sha[0] else {"documento_id": c["documento_id"]}   # N-02: pela assinatura
        diario.emitir("certidao.gravada", "identidade", {"livro_id": fica, "item": c["item"], "valor": c["valor"], **doc,
                                                         "pagina": c["pagina"], "trecho": c["trecho"], "fase": c["fase"], "situacao": c["situacao"],
                                                         "justificativa": (c["justificativa"] or "") + f" (da união com o livro {unido})", "em": c["em"]})
    a = con.execute("SELECT link_oficial, link_divulgacao FROM livro WHERE id = ?", (fica,)).fetchone()
    b = con.execute("SELECT link_oficial, link_divulgacao FROM livro WHERE id = ?", (unido,)).fetchone()
    con.row_factory = None
    if a and b and ((not a["link_oficial"] and b["link_oficial"]) or (not a["link_divulgacao"] and b["link_divulgacao"])):
        diario.emitir("livro.links", "identidade", {"id": fica, "link_oficial": a["link_oficial"] or b["link_oficial"],
                                                    "link_divulgacao": a["link_divulgacao"] or b["link_divulgacao"], "atualizado_em": agora})
    diario.emitir("livro.situacao", "identidade", {"id": unido, "situacao": "unido", "atualizado_em": agora})
    return True


def sem_livro_vivo(con: sqlite3.Connection) -> list[tuple[str, str]]:
    """24/12/2026 (R22: unir nunca apaga a oportunidade): [(o livro que volta, a etapa dele)], um por grupo de livros reunidos em que nenhum
    ficou vivo: o do Farol ou da esteira antes do arquivado, o dado por válido, o de nome próprio, o de mais certidões. O grupo com um livro
    excluído, ou que o Claude no Chrome descartou, já teve a sua decisão."""
    situacao, titulo = {}, {}
    for lid, sit, tit in con.execute("SELECT id, situacao, titulo FROM livro"):
        situacao[lid], titulo[lid] = sit, tit
    pai: dict[str, str] = {}

    def raiz(x: str) -> str:
        while pai.get(x, x) != x:
            x = pai[x]
        return x

    juntos: dict[str, set[str]] = defaultdict(set)
    pares = con.execute("SELECT livro_que_fica, livro_unido FROM uniao").fetchall()
    for a, b in pares:
        pai[raiz(b)] = raiz(a)
    for par in pares:
        juntos[raiz(par[0])] |= set(par)
    mortos = [ids for ids in juntos.values() if all(situacao.get(i) == "unido" for i in ids)]
    if not mortos:
        return []
    fase = dict(con.execute("SELECT livro_id, fase FROM passaporte").fetchall())
    veredito = dict(con.execute("SELECT livro_id, lower(trim(decisao)) FROM veredito ORDER BY id").fetchall())   # a última decisão, de qualquer origem
    certs = dict(con.execute("SELECT livro_id, COUNT(*) FROM certidao WHERE situacao IN ('comprovado', 'dispensado') GROUP BY livro_id").fetchall())

    def peso(i: str) -> tuple:
        return (fase.get(i) == "farol", fase.get(i) not in ("arquivo", None), veredito.get(i) == "valido", not generico(titulo_normal(titulo[i])),
                certs.get(i, 0))

    volta = [max(sorted(ids), key=peso) for ids in mortos if not any(veredito.get(i) == "descartar" for i in ids)]
    return [(i, fase.get(i) or "preparacao") for i in sorted(volta)]


def separar_os_da_mesma_edicao(con: sqlite3.Connection, diario, hoje: str) -> int:
    """24/12/2026 (R22, R25): dois chamamentos abertos da SEMASDH de Goiânia (a Central de Libras e as vagas para idosos, este já validado pelo
    Claude no Chrome) sumiram no livro da UPA Guanabara só por terem saído na mesma edição do Diário, e as certidões deles se misturaram às
    dela. O Comandante não une mais assim (`organizar.um_so_edital`); o que ele uniu e ainda tem a inscrição aberta volta a ser livro, com os
    achados e as certidões dele. Uma vez só: a união é reconhecida pelas certidões copiadas, e a volta as contesta no livro que ficou. 31/12/2026: volta
    também o edital de outro número (o 05/2026 da SECULT-ES, aberto até fevereiro, estava no 002). A validação desta passagem ainda lê os dois juntos: ela
    os pula (`separados_da_passagem`), e a seguinte os valida, já separados."""
    from ..comandante.organizar import DIARIO, endereco_do_documento, um_so_edital
    from ..nucleo.correcoes import identidade_da_certidao
    from .passaporte import SITUACAO
    voltam = 0
    numero = numeros_gravados(con)
    separados = vars(diario).setdefault("separados_da_passagem", set())
    for fica, unido, titulo, a, b, etapa, pelo_documento, situacao, titulo_fica, div_a, div_b in con.execute(
            "SELECT u.livro_que_fica, u.livro_unido, y.titulo, x.link_oficial, y.link_oficial, p.fase, u.motivo LIKE '%o mesmo documento oficial (%', "
            "x.situacao, x.titulo, x.link_divulgacao, y.link_divulgacao FROM uniao u "
            "JOIN livro x ON x.id = u.livro_que_fica JOIN livro y ON y.id = u.livro_unido JOIN livro_dados d ON d.livro_id = y.id "
            "LEFT JOIN passaporte p ON p.livro_id = y.id WHERE y.situacao = 'unido' AND x.situacao NOT IN ('excluido', 'unido') "
            "AND d.inscricao_fim >= ?", (hoje,)).fetchall():
        da, db = endereco_do_documento(a), endereco_do_documento(b)
        copiadas = [c for (c,) in con.execute("SELECT id FROM certidao WHERE livro_id = ? AND situacao = 'comprovado' AND justificativa LIKE ?",
                                              (fica, f"%(da união com o livro {unido})%"))]
        na, nb = _do_edital(titulo_fica, numero.get(fica), a, div_a), _do_edital(titulo, numero.get(unido), b, div_b)
        if not (pelo_documento and DIARIO.search(db) or na and nb and not na & nb) or (da and da == db and um_so_edital(db)) or not copiadas:
            continue
        for lid, sit in ((unido, SITUACAO.get(etapa, "em trabalho")), (fica, situacao)):
            diario.emitir("livro.situacao", "identidade", {"id": lid, "situacao": sit,
                                                           "atualizado_em": datetime.now(timezone.utc).isoformat(timespec="seconds")})
            separados.add(lid)
        for (achado,) in con.execute("SELECT id FROM achado WHERE livro_id = ? AND (titulo = ? OR id LIKE ?)",
                                     (fica, titulo, f"interceptador-{unido}-%")).fetchall():
            diario.emitir("livro.vinculado", "identidade", {"achado_id": achado, "livro_id": unido})
        for c in copiadas:
            diario.emitir("certidao.contestada", "identidade", {**identidade_da_certidao(con, c), "situacao": "contestado"})
        voltam += 1
    return voltam


def no_unir_repetidos(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem: a revisão do banco; as oportunidades idênticas em mais de um livro são reunidas num só."""
    from pathlib import Path

    from .passaporte import SITUACAO
    p = Path(parametros.get("dados", "dados")) / "biblioteca.db"
    if not p.exists():
        return [{"unidos": 0}]
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        # 25/10/2026: o código de cada livro é o do Comandante (LOCAL·ÁREA·NATUREZA·OBJETO), gravado no nó organizar_livros
        # 01/11/2026 (titular): a localização conferida pelas provas antes da busca (a UF, o município e a esfera errados
        # da importação separavam duplicados e escondiam outros); o que muda é aplicado e a próxima passagem já compara certo
        from .localizacao import correcoes

        loc = 0
        for c in correcoes(con):
            if "uf" in c or "municipio" in c:
                atual = con.execute("SELECT l.uf, d.municipio FROM livro l JOIN livro_dados d ON d.livro_id = l.id WHERE l.id = ?",
                                    (c["livro_id"],)).fetchone() or (None, None)
                contexto.diario.emitir("livro.localizado", "identidade", {"livro_id": c["livro_id"], "uf": c.get("uf", atual[0]),
                                                                           "municipio": c.get("municipio", atual[1]), "motivo": c["motivo"]})
            if "esfera" in c:
                contexto.diario.emitir("livro.esfera", "identidade", {"livro_id": c["livro_id"], "esfera": c["esfera"]})
            loc += 1
        separados = separar_os_da_mesma_edicao(con, contexto.diario, date.today().isoformat())      # antes das uniões, que os pulam
        n = 0
        for fica, unidos in grupos(con):
            for unido, motivo in unidos:
                n += not engole_catalogo(fica, unido) and unir(con, contexto.diario, fica, unido, motivo)
        voltam = sem_livro_vivo(con)
        for lid, etapa in voltam:
            contexto.diario.emitir("livro.situacao", "identidade", {"id": lid, "situacao": SITUACAO.get(etapa, "em trabalho"),
                                                                    "atualizado_em": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    finally:
        con.close()
    return [{"unidos": n, "localizados": loc, "voltaram_a_vida": len(voltam), "separados": separados}]
