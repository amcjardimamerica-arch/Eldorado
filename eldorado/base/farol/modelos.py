"""O modelo do órgão (titular, 24/12/2026: «Construir nessa ordem»; R77): os anexos que o edital manda preencher, lidos do documento
oficial e virados em partes que o Farol preenche no navegador (farol-pecas.js): o título, os campos, as opções, as tabelas e o texto da
declaração, na ordem do órgão.

Só o que a associação preenche entra: a minuta do termo, o recurso e o anexo só de leitura ficam de fora. O arquivo não é guardado (R35):
fica o texto do modelo, como o edital publicou, com o endereço e a página, e só enquanto o edital está aberto. Sem IA.
"""
from __future__ import annotations

import io
import re
import zipfile
from collections import Counter
from typing import Any
from xml.etree import ElementTree as ET

from ..missao.territorio import _norm

LETRAS_POR_MODELO, MODELOS_POR_EDITAL = 16000, 16
_ROTULO = re.compile(r"^\W*(ANEXO|AP[ÊE]NDICE|Anexo|Ap[êe]ndice)(?:\s*N[º°o.]+)?(\s+[IVXLC]{1,6}|\s*\d{1,2}|\s+[A-Z])\b(?:\s*[-–.]?\s*([A-Z])\b(?=\s*[-–—:.)]|\s*$))?\s*[-–—:.)]*\s*(.*)$")
_AVULSO = re.compile(r"^\W*(?:MODELO D[EOA]\b|FORMUL[ÁA]RIO D[EOA]\b|FICHA DE INSCRI|DECLARA[ÇC][ÃA]O D[EOA]\b|PLANO DE TRABALHO\W*$|ROTEIRO (?:DE|PARA)\b)")
# o tipo de cada anexo, pelo título e, na falta dele, pelo começo do texto; a ordem importa
_TIPOS: tuple[tuple[str, str], ...] = (
    ("fora", r"minuta|termo de (?:fomento|colaboracao|referencia|execucao|parceria|outorga|compromisso cultural|convenio)|acordo de cooperacao|\brecurso|renuncia ao prazo|"
             r"impugnacao|cronograma d[oe] (?:edital|chamamento|selecao)|criterios? de (?:avaliacao|selecao|pontuacao|julgamento|analise)|tabela de pontuacao|"
             r"relatorio (?:de|final|parcial)|prestacao de contas|glossario|legislacao|diretrizes|objeto detalhado|relacao de municipios|distribuicao de vagas|"
             r"recibo|barema|quadro de vagas|manual|avaliacao a ser|grupo tecnico|analise de elegibilidade|relatorio tecnico|\btemas\b|especificacoes tecnicas|apresentacao oral|matriz de avaliacao|plano de trabalho de referencia|"
             r"\borgao: \d|ficha de avaliacao|lista de verificacao da comissao"),
    ("dirigentes", r"relacao (?:nominal )?(?:atualizada )?d[eo]s dirigentes|dirigentes da entidade"),
    ("orcamento", r"planilha|orcament|plano de aplicacao|memoria de calculo|cronograma de desembolso|previsao de receitas"),
    ("plano", r"plano de trabalho|plano de acao|modelo de (?:projeto|proposta)|formulario d[eo] (?:projeto|proposta|apresentacao)|proposta (?:de trabalho|tecnica)|"
              r"(?:apresentacao|elaboracao) d[eo] (?:projeto|proposta)|projeto (?:cultural|tecnico|basico|social|esportivo)|roteiro"),
    ("declaracao", r"declara|autodeclara|termo de (?:ciencia|adesao|anuencia|responsabilidade|autorizacao|compromisso)|atestad"),
    ("carta", r"carta|anuencia|oficio|requerimento|solicitacao"),
    ("curriculo", r"curricul|portfolio|historico da (?:entidade|organizacao|osc)"),
    ("inscricao", r"formulario|ficha|inscricao|cadastro|check.?list|dados d[oa] (?:proponente|entidade|osc)"),
)
_DE_OUTRO = (r"etnico|racial|quilombol|indigena|pessoa com deficiencia|\bpcd\b|residencia|grupo ou coletivo|coletivos? sem|pessoa fisica|profissional|gestor (?:do|municipal)|"
             r"identidade de genero|laudo medico|membros? da equipe|parceir[ao]|instituicao executora|bolsista|uso de (?:voz|imagem)|menor de idade|\bmei\b|nome social|coletiva de anuencia")
_PEDE = re.compile(r"_{3,}|\.{6,}|…{2,}|\(\s*\)|\[[^\]]{3,90}\]|\bX{3,}\b|_\s*/\s*_|\(\s?(?:inserir|nome|cargo|informar|descrever|preencher)[^)]{0,80}\)", re.I)
_PESSOAL = (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[CPF]"), (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[e-mail do órgão]")


def tipo_de(titulo: str, corpo: str = "") -> str:
    """O que o anexo é: plano, orcamento, declaracao, dirigentes, carta, curriculo, inscricao, outro; «fora» não é para preencher."""
    t = _norm(titulo)
    for nome, rx in _TIPOS:
        if re.search(rx, t):
            return nome
    c = _norm(corpo[:700])
    if re.search(r"clausula primeira|que entre si celebram", c):
        return "fora"
    if re.search(r"\bdeclar(?:o|a|amos)\b", c):
        return "declaracao"
    return next((n for n, rx in _TIPOS if n not in ("fora", "carta") and re.search(rx, c[:260])), "outro")


def _maiusculas(t: str) -> bool:
    letras = [c for c in t if c.isalpha()]
    return len(letras) > 3 and sum(c.isupper() for c in letras) / len(letras) > .72


def _repetidas(paginas: list[tuple[int, str]]) -> set[str]:
    """O cabeçalho e o rodapé: a linha que se repete em boa parte das páginas (o número da página muda e não conta)."""
    c: Counter[str] = Counter()
    for _, t in paginas:
        ls = [x for x in (re.sub(r"\d+", "#", re.sub(r"\s+", " ", y)).strip() for y in t.split("\n")) if x]
        c.update({*ls[:9], *ls[-7:]})
    minimo = max(3, round(len(paginas) * .4))
    return {k for k, n in c.items() if n >= minimo and not re.match(r"ANEXO|Anexo", k)}


Linha = tuple[int, str]


def _linhas(paginas: list[tuple[int, str]]) -> list[Linha]:
    fora = _repetidas(paginas)
    saida: list[Linha] = []
    for n, t in paginas:
        for bruto in t.replace("\u200b", "").replace("\xa0", " ").replace("\u2010", "-").split("\n"):
            x = re.sub(r"[ \t]+", " ", bruto).strip()
            if re.fullmatch(r"(?:p[áa]g(?:ina|\.)?\s*)?\d{1,3}(?:\s*(?:/|de)\s*\d{1,3})?", x, re.I) or re.sub(r"\d+", "#", x) in fora:
                continue
            if re.search(r"documento assinado (?:digital|eletronica)mente|verificador .{0,20}crc|c[óo]digo de verifica|https?://\S+$", x, re.I) and len(x) < 220:
                continue
            saida.append((n, x))
    return saida


def _comeco(ls: list[Linha], i: int) -> tuple[str, str] | None:
    """A linha abre um anexo? (o rótulo, o resto da linha). A citação no meio da frase e a lista de anexos não abrem."""
    x = ls[i][1]
    m = _ROTULO.match(x)
    if m:
        resto = m[4].strip()
        if resto and (re.match(r"(?:deste|desse|do edital|da |e |ou |do |de |dos |das |no |na |,|;|\))", resto) or len(resto) > 170):
            return None
        if resto.endswith((";", ",")) or (m[1] in ("Anexo", "Apêndice") and resto.endswith(".")):
            return None
        antes = next((y for _, y in reversed(ls[max(0, i - 3):i]) if y), "")
        if antes and len(antes) > 60 and not re.search(r"[.;:!?)_]$", antes) and not _maiusculas(antes):
            return None                                             # a frase veio quebrada: «conforme o / Anexo II»
        return f"{m[1].upper().replace('APENDICE', 'APÊNDICE')} {m[2].strip()}{('-' + m[3]) if m[3] else ''}", resto
    return None


def _titulo(ls: list[Linha], i: int, resto: str) -> tuple[str, int]:
    """O título do anexo e a linha em que o corpo começa: o resto da linha do rótulo e as linhas em maiúsculas que vêm logo depois."""
    partes, j, vazias = [resto] if resto else [], i + 1, 0
    while j < len(ls) and len(partes) < 5:
        x = ls[j][1]
        if not x:
            vazias += 1
            j += 1
            if vazias > 8:
                break
            continue
        if _comeco(ls, j) or _PEDE.search(x) and partes:
            break
        sobe = _maiusculas(x) or not partes and len(x) < 110 and not x.endswith((":", ";"))
        if not sobe or (partes and re.match(r"\d+\s*[-–.)]|[IVX]+\s*[-–.]|DADOS |IDENTIFICA|SE[ÇC][ÃA]O |CAP[ÍI]TULO ", x)) or (partes and vazias > 3 and not _maiusculas(partes[-1])):
            break
        if re.search(r"^(?:EDITAL|CHAMAMENTO|PROCESSO|PREFEITURA|ESTADO D|MUNIC[ÍI]PIO|SECRETARIA|GOVERNO)\b", x) and (partes or len(x) < 90):
            j += 1                                                    # o nome do edital repetido no alto do anexo não é o título
            continue
        partes.append(x)
        vazias = 0
        j += 1
        if len(" ".join(partes)) > 150:
            break
    if len(partes) > 1 and not _maiusculas(partes[0]) and _maiusculas(partes[1]):
        partes = partes[1:] if len(set(_norm(partes[0]).split()) & set(_norm(" ".join(partes[1:])).split())) > 1 else partes[:1]   # o título escrito duas vezes
    t = re.sub(r"\s+", " ", " ".join(partes)).strip(" -–—:.\"“”")
    t = re.sub(r"\s+(?:À|A[OS]?|AO)\s+[^,]{2,60},$", "", t)
    return re.sub(r"^\(?(?:MODELO)\)?\s*[-–—:]\s*", "", t)[:180] or "", j


def separar(paginas: list[tuple[int, str]], com_tabela: set[int] | None = None) -> list[dict[str, Any]]:
    """Cada anexo do documento: o rótulo, o título, as páginas e as linhas do corpo."""
    ls = _linhas(paginas)
    abre = [(i, r) for i in range(len(ls)) if (r := _comeco(ls, i))]
    saida: list[dict[str, Any]] = []
    for k, (i, (rotulo, resto)) in enumerate(abre):
        fim = abre[k + 1][0] if k + 1 < len(abre) else len(ls)
        titulo, j = _titulo(ls, i, resto)
        corpo = ls[min(j, fim):fim]
        if sum(len(x) for _, x in corpo) < 90 and not (com_tabela and {n for n, _ in corpo} & com_tabela):                         # a lista de anexos: uma linha atrás da outra
            continue
        saida.append({"rotulo": rotulo, "titulo": titulo, "paginas": [ls[i][0], corpo[-1][0]], "linhas": corpo})
    por: dict[str, dict[str, Any]] = {}
    for a in saida:                                                   # o mesmo rótulo duas vezes no documento: fica o mais completo
        velho = por.get(a["rotulo"])
        if velho is None or sum(len(x) for _, x in a["linhas"]) > sum(len(x) for _, x in velho["linhas"]):
            por[a["rotulo"]] = a
    return sorted(por.values(), key=lambda a: a["paginas"][0])


# ------------------------------------------------------------------ o corpo vira partes: título, campo, opção, tabela, texto
_NUMERO = r"(?:\d{1,2}(?:\.\d{1,2}){0,3}\s*[-–.)]*|[IVX]{1,5}\s*[-–.)]|[a-zA-Z]\s*\))\s+"
_INSTRUI = re.compile(r"^\W*(?:\(|\[|obs|nota|orienta|instru|descrev|inform|indi[cq]|apresent|detalh|inser|relacion|especifi|explic|preench|liste|list[ae]r|demonstr|contextuali|"
                      r"cite|defin|aqui|escrev|mencion|neste (?:campo|item)|deve|quais|qual|como |exemplo|ex\.|at[ée] \d|m[áa]ximo|justifi(?:car|que))", re.I)
_ASSINA = re.compile(r"^\W*(?:nome|assinatura|cargo)\b.{0,90}(?:representante|dirigente|presidente|respons[áa]vel)", re.I)
_LIMITE = re.compile(r"(?:m[áa]ximo|at[ée]|limite)\s*(?:de\s*)?(\d[\d.]*)\s*(?:\([^)]{3,40}\)\s*)?(caracteres|palavras|linhas|p[áa]ginas|laudas|toques)", re.I)


def limite(t: str) -> dict[str, Any] | None:
    m = _LIMITE.search(t)
    return {"n": int(m[1].replace(".", "")), "de": _norm(m[2])} if m else None


def _rotulo_de_campo(x: str) -> str | None:
    """«Nome da entidade: ______» → «Nome da entidade»."""
    m = re.match(r"^([^:_\[]{2,110}?)\s*:\s*(?:[_.…\s/()-]*|\[[^\]]{2,90}\]|\([^)]{2,90}\))$", x) or re.match(r"^([^:_]{2,90}?)\s*[_…]{3,}[\s_.…]*$", x)
    if not m or m[1].count(" ") > 16:
        return None
    if x.endswith(":") and re.search(r"\bn[ãa]o\b|\bque\b|seguinte|abaixo|a saber|declar|\bem especial\b|\bobs\b|\bnota\b|exemplos?$|exceto|ex\.?$", m[1], re.I):
        return None                                                  # os dois-pontos que abrem uma lista, não um campo
    r = re.sub(rf"^{_NUMERO}", "", m[1]).strip(" -–•")
    return r if len(r) > 1 and re.search(r"[A-Za-zÀ-ú]{2}", r) else None


def blocos(linhas: list[Linha], tabelas: dict[int, list[list[list[str]]]] | None = None) -> list[list[Any]]:
    """As partes do modelo, na ordem: ["h", texto], ["campo", rótulo], ["op", texto], ["p", texto], ["i", instrução], ["tab", [linhas]]."""
    saida: list[list[Any]] = []
    larga = max((len(x) for _, x in linhas), default=0)
    acumula: list[str] = []
    postas: set[tuple[int, int]] = set()

    def fecha() -> None:
        if acumula:
            t = re.sub(r"\s+", " ", " ".join(acumula)).strip()
            acumula.clear()
            tit = re.match(rf"^((?:{_NUMERO})?[A-ZÀ-Ú][^():;]{{3,90}}?)\s*\((.{{25,}})\)\s*[:.]?$", t)
            tit = tit or re.match(rf"^({_NUMERO}[A-ZÀ-Ú][^():;]{{3,60}}?)\s*\((.{{25,}})$", t)
            if tit and (t.endswith(":") or re.match(_NUMERO, t)) and not re.search(r"\bdeclar", t[:60], re.I):
                saida.extend([["h", tit[1].strip()], ["i", tit[2].strip()]])
                return
            for quebra in re.split(r"(?<=\))\.?\s+(?=[A-ZÀ-Ú][A-ZÀ-Ú /,]{5,60}\s*\()", t):   # «JUSTIFICATIVA (Descrever…)»: o título e a instrução numa linha só
                m = re.match(rf"^((?:{_NUMERO})?[A-ZÀ-Ú][A-ZÀ-Ú /,ºª-]{{5,80}})\s*\(([^()]{{12,}}.*?)\)?\W*$", quebra)
                if m and _maiusculas(m[1]):
                    saida.extend([["h", m[1].strip()], ["i", m[2].strip()]])
                    t = ""
                elif quebra != t:
                    saida.append(["p", quebra])
                    t = "" if quebra in t else t
            if len(t) > 2:
                saida.append(["i" if _INSTRUI.match(t) and not _ASSINA.match(t) and len(t) < 900 and not re.search(r"\bdeclar[oa]", t, re.I) else "p", t])
    anterior = ""
    for pos, (n, x) in enumerate(linhas):
        segue = next((y for _, y in linhas[pos + 1:pos + 3] if y), "")
        for k, tb in enumerate((tabelas or {}).get(n, [])):           # a tabela entra onde a primeira célula dela aparece
            if (n, k) not in postas and x and any(x.startswith(re.sub(r"\s+", " ", c).strip()[:40]) for c in tb[0] if len(c.strip()) > 2):
                fecha()
                saida.append(["tab", tb])
                postas.add((n, k))
        if any((n, k) in postas and x and any(x in re.sub(r"\s+", " ", c) for ln in tb for c in ln) for k, tb in enumerate((tabelas or {}).get(n, []))):
            continue
        if not x:
            if acumula and re.search(r"[.;:!?)_]$", acumula[-1]):
                fecha()
            anterior = ""
            continue
        varios = re.findall(r"([A-ZÀ-Úa-z][^:_]{1,60}?)\s*:\s*[_.\s/()-]*(?=[A-ZÀ-Ú]|$)", x) if x.count(":") > 1 and re.search(r"[:_.\s]$", x) else []
        if len(varios) > 1 and re.fullmatch(r"(?:[^:_]{2,64}:[_.\s/()-]*)+", x):
            fecha()                                                  # «Cidade: Estado: CEP: Telefone:» numa linha só
            saida.extend(["campo", v.strip(" -–•")] for v in varios)
            anterior = x
            continue
        c = _rotulo_de_campo(x)
        if c and _maiusculas(c) and re.match(r"(?:DADOS|IDENTIFICA|INFORMA|QUADRO|DESCRI[ÇC][ÃA]O D[OE]S? (?:PROJETO|SERVI))", c) and segue.rstrip("_. ").endswith(":"):
            fecha()
            saida.append(["h", c])
            anterior = x
            continue
        op = re.match(r"^[-•\s]*[(\[]\s*[xX]?\s*[)\]]\s*(.{2,})$", x)
        if op:
            fecha()
            for parte in re.split(r"\s*[(\[]\s*[)\]]\s*", op[1]):
                if parte.strip():
                    saida.append(["op", parte.strip()[:300]])
        elif c and not (acumula and len(anterior) > larga * .8 and not re.search(r"[.;:!?_]$", anterior)):
            fecha()
            saida.append(["campo", c])
        elif len(x) < 120 and (_maiusculas(x) or re.match(rf"^{_NUMERO}[A-ZÀ-Ú]", x) and len(x) < 90 and not x.endswith((";", ",")) and not re.search(r"\bdeclar", x, re.I)
                               and not re.search(r"\b(?:de|d[aeo]s?|e|a|o|ou|com|para|por|em|n[ao]s?|à|ao)$", x) and not re.match(r"[a-zà-ú]", segue)) \
                and not re.search(r"[_….]{4,}", x):
            fecha()
            if saida and saida[-1][0] == "h" and _maiusculas(saida[-1][1]) and _maiusculas(x) and not re.match(_NUMERO, x) \
                    and (len(anterior) > larga * .6 or re.search(r"(?:\b(?:DE|D[AEO]S?|E|OU|E/OU|PARA|COM|EM|N[AO]S?|À|AO)|,)$", saida[-1][1])):
                saida[-1][1] += " " + x                              # o título quebrado em duas linhas
            else:
                saida.append(["h", x.rstrip(": ")])
        else:
            if re.match(rf"^(?:{_NUMERO}|[-•●▪])\s*\S", x) and acumula:
                fecha()
            acumula.append(x)
            if re.search(r"[.;:!?]$", x) and len(x) < larga * .8:
                fecha()
        anterior = x
    fecha()
    for n, lista in (tabelas or {}).items():
        for k, tb in enumerate(lista):
            if (n, k) not in postas:
                saida.append(["tab", tb])
    return _limpar(saida)


def _limpar(bl: list[list[Any]]) -> list[list[Any]]:
    """Tira o dado pessoal, a linha só de traços e o excesso; a instrução guarda o limite de tamanho que ela diz."""
    saida, total = [], 0
    for b in bl:
        if b[0] == "tab":
            b = ["tab", [[re.sub(r"\s+", " ", str(c or "")).strip()[:240] for c in ln[:9]] for ln in b[1][:40]]]
            total += sum(len(c) for ln in b[1] for c in ln)
        else:
            t = b[1]
            for rx, por in _PESSOAL:
                t = rx.sub(por, t)
            t = re.sub(r"_{4,}", "____", re.sub(r"\.{5,}|…{2,}", "____", t)).strip()
            if not re.search(r"[A-Za-zÀ-ú]{2}", t):
                continue
            b = [b[0], t[:2400]]
            lm = limite(t) if b[0] in ("i", "p", "campo", "h") else None
            if lm:
                b.append(lm)
            total += len(t)
        if total > LETRAS_POR_MODELO:
            break
        saida.append(b)
    return saida


def preenche(bl: list[list[Any]]) -> bool:
    """O anexo tem o que preencher (campo, opção, lacuna, tabela vazia ou declaração)?"""
    if any(b[0] in ("campo", "op") for b in bl):
        return True
    if any(b[0] == "tab" and any(not ln[-1] or re.search(r"clique|escolh(?:a|er) um item", ln[-1], re.I) for ln in b[1][1:] if ln) for b in bl):
        return True
    return any(b[0] != "tab" and (_PEDE.search(b[1]) or "____" in b[1] or re.search(r"\bdeclar(?:o|a|amos)\b", b[1], re.I)) for b in bl)


def montar(rotulo: str, titulo: str, linhas: list[Linha], url: str, paginas: list[int] | None, tabelas: dict[int, list[list[list[str]]]] | None = None) -> dict[str, Any] | None:
    corpo = " ".join(x for _, x in linhas)
    tipo = tipo_de(titulo, corpo)
    if tipo == "fora":
        return None
    bl = blocos(linhas, tabelas)
    if not bl or not preenche(bl) and tipo != "plano":
        return None
    if sum(b[0] == "campo" and bool(re.search(r"avaliador|pontuacao|parecerista|nota final", _norm(b[1]))) for b in bl) >= 2:
        return None                                                  # a ficha é da comissão, não da associação
    n = Counter(b[0] for b in bl)
    lacunas = n["campo"] + n["op"] + n["tab"]
    if tipo == "plano" and lacunas < 6 and len(re.findall(r"\bdever(?:á|a|ão|ao)\b", corpo)) >= 10:
        return None                                                  # as regras de como escrever a proposta, e não o papel para preencher
    if tipo == "outro" and (lacunas < 3 or lacunas < len(bl) * .25) or n["p"] > (90 if tipo == "plano" else 45) and lacunas < n["p"]:
        return None                                                  # um regulamento ou um estudo com um ou outro dois-pontos
    if tipo == "plano" and not lacunas and n["h"] < 3 and len(corpo) < 700:
        return None
    m = {"rotulo": rotulo, "titulo": titulo or rotulo, "tipo": tipo, "url": url, "paginas": paginas, "blocos": bl}
    if re.search(_DE_OUTRO, _norm(titulo)):
        m["quem"] = "outro"                                          # quem preenche é outra pessoa, ou só em certos casos
    return m


def do_documento(paginas: list[tuple[int, str]], url: str, tabelas: dict[int, list[list[list[str]]]] | None = None, avulso: str = "") -> list[dict[str, Any]]:
    """Os modelos de um documento lido. «avulso» é o nome do arquivo quando ele já é o próprio anexo."""
    achados = separar(paginas, set(tabelas or {}))
    saida = [m for a in achados if (m := montar(a["rotulo"], a["titulo"], a["linhas"], url, a["paginas"],
                                                {n: t for n, t in (tabelas or {}).items() if a["paginas"][0] <= n <= a["paginas"][1]}))]
    if not saida and avulso and paginas and len(paginas) <= 25:
        ls = _linhas(paginas)
        i = next((k for k, (_, x) in enumerate(ls) if x and (_AVULSO.match(x) or _maiusculas(x))), 0)
        titulo, j = _titulo(ls, i - 1, "") if ls else ("", 0)
        m = montar("", titulo if tipo_de(titulo) != "outro" else avulso, ls[j:] or ls, url, [paginas[0][0], paginas[-1][0]], tabelas)
        n = Counter(b[0] for b in m["blocos"]) if m else Counter()
        if m and m["tipo"] != "outro" and (m["tipo"] == "declaracao" or n["campo"] + n["op"] + 3 * n["tab"] >= max(3, n["p"] * .2)):
            saida = [m]
    return saida[:MODELOS_POR_EDITAL]


# ------------------------------------------------------------------ o arquivo Word ou LibreOffice: os parágrafos e as tabelas na ordem
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_O = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
_T = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"


def _texto_w(e: ET.Element) -> str:
    return "".join(x.text or "" if x.tag == _W + "t" else "\t" if x.tag == _W + "tab" else "\n" if x.tag == _W + "br" else "" for x in e.iter())


def do_word(conteudo: bytes) -> tuple[list[tuple[int, str]], dict[int, list[list[list[str]]]]] | None:
    """(as páginas, as tabelas) de um .docx ou .odt, só com a biblioteca padrão. Cada tabela vira uma «página» própria, para guardar a ordem."""
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
            nomes = set(z.namelist())
            alvo = "word/document.xml" if "word/document.xml" in nomes else "content.xml" if "content.xml" in nomes else ""
            if not alvo or z.getinfo(alvo).file_size > 30_000_000:
                return None
            bruto = z.read(alvo)
            if b"<!DOCTYPE" in bruto[:2000] or b"<!ENTITY" in bruto[:4000]:
                return None
            raiz = ET.fromstring(bruto)
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError):
        return None
    paginas: list[tuple[int, str]] = []
    tabelas: dict[int, list[list[list[str]]]] = {}
    texto: list[str] = []

    def vira() -> None:
        paginas.append((len(paginas) + 1, "\n".join(texto)))
        texto.clear()

    def tabela(ls: list[list[str]]) -> None:
        ls = [ln for ln in ls if ln]
        if not ls:
            return
        if len(ls) == 1 and len(ls[0]) == 1:                          # a moldura em volta de um texto
            texto.extend(ls[0][0].split("\n"))
            return
        vira()
        tabelas[len(paginas) + 1] = [ls]
        texto.append(next((c for c in ls[0] if c.strip()), ""))
        vira()
    corpo = raiz.find(f"{_W}body")
    if corpo is not None:
        for e in corpo.iter():
            if e.tag == _W + "p" and not e.get("_dentro"):
                texto.append(_texto_w(e))
            elif e.tag == _W + "tbl" and not e.get("_dentro"):
                for x in e.iter():
                    x.set("_dentro", "1")
                tabela([[_texto_w(c).strip() for c in r.findall(f"{_W}tc")] for r in e.findall(f"{_W}tr")])
    else:
        for e in raiz.iter():
            if e.tag in (_O + "p", _O + "h") and not e.get("_dentro"):
                texto.append("".join(e.itertext()))
            elif e.tag == _T + "table" and not e.get("_dentro"):
                for x in e.iter():
                    x.set("_dentro", "1")
                tabela([["".join(c.itertext()).strip() for c in r.findall(f"{_T}table-cell")] for r in e.iter(f"{_T}table-row")])
    vira()
    return paginas, tabelas
