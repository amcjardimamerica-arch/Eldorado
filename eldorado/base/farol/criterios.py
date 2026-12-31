"""Os critérios de julgamento do edital, lidos sem IA (titular, 24/12/2026: a chance de ganhar de cada associação).

A pontuação do Farol precisa saber o que a comissão mede (os critérios e os pesos), a nota de corte, as vagas, o valor por
projeto e o prazo do recurso. Tudo sai do texto do edital, com o trecho e a página, só com a biblioteca padrão.

A regra é PRECISÃO ANTES DE COBERTURA: um peso errado muda a chance calculada e engana a associação; um vazio só pede que
alguém leia. Por isso a tabela só vale quando ela mesma se confere: a soma dos pesos fecha com o total escrito, com 10 ou
com 100, ou todos os itens estão na mesma escala. O PDF devolve a tabela uma célula por linha, às vezes com os níveis de cada
nota no meio: a leitura tenta por rótulo (A, B, C) e por número que fecha a linha, e fica com a que se confere melhor.
"""
from __future__ import annotations

import re
import sqlite3
from collections import Counter, defaultdict
from typing import Any, NamedTuple

from ..missao.territorio import _norm

REGIAO = 260                       # quantas linhas uma tabela pode ocupar depois do cabeçalho
MAIS_ITENS = 30
_N = r"\d{1,3}(?:[.,]\d{1,2})?"
_EXT = r"(?: ?\([a-z ,]+\))?"       # o número por extenso: «10 (dez)»
_PT = r"(?:pontos?|pts?\b\.?)"
_FAIXA = re.compile(rf"^(?:pontuacao:? ?|notas?:? ?|valor:? ?)?(?:de )?(?:0+|1|zero)(?:[.,]0+)?{_EXT} ?(?:a|ate|-|–|e) ?({_N}){_EXT} ?{_PT}?[;.]?$")
_SO = re.compile(rf"^({_N}){_EXT}[;.]?$")
_PTS = re.compile(rf"^(?:ate |maximo(?: de)? |max\.? )?({_N}){_EXT} ?{_PT}[;.]?$")
_ATE = re.compile(rf"^(?:ate|maximo(?: de)?) ({_N})$")
_PCT = re.compile(rf"^({_N}) ?%[;.]?$")
_PESO = re.compile(rf"^peso:? ?({_N}){_EXT}[;.]?$")
# dentro da linha, depois do texto do critério
_DENTRO = re.compile(rf"\bpeso ?[:=-]? ?(?P<peso>{_N})\b|(?:\bde )?\b(?:0+|1|zero)(?:[.,]0+)?{_EXT} ?(?:a|ate|-|–) ?(?P<faixa>{_N}){_EXT}(?: ?{_PT})(?!\w)"
                     rf"|(?<![\d.,/])(?P<pts>{_N}){_EXT} ?{_PT}(?!\w)|(?<![\d.,/])(?P<pct>{_N}) ?%")
_CAUDA = re.compile(rf"(?:\s{{2,}}|\t)({_N})$")
_TOTAL = re.compile(r"^(?:pontuacao|nota|soma|valor|total|somatorio)\b.{0,40}?\b(?:total|global|geral|maxima|final|pontos|soma)\b|^(?:sub)?total\b")
_TOTAL_PROSA = re.compile(rf"(?:totalizando|perfazendo|somando|total de|soma(?:torio)? .{{0,30}}?|(?:pontuacao|nota) (?:total |global |"
                        rf"final )?maxima .{{0,50}}?|"
                          rf"(?:pontuacao|nota) total .{{0,40}}?|no maximo(?: de)? |maximo de |valor maximo de |ate (?:o (?:limite|maximo) de )?|"
                          rf"0 \(zero\) a |de 0 a )"
                          rf"\(?({_N})(?:{_EXT} {_PT}| ?\([a-z ]+{_PT}\))")
_JULGA = r"criterios?|quesitos?|itens? de avaliacao|parametros?|indicadores?|itens? avaliados?"
_CABECA = re.compile(r"^(?:n[o°º.]*|itens|item|criterios?|quesitos?|identificacao|descricao|do|de|da|por|o que|sera|avaliado|avaliacao|julgamento|selecao|"
                     r"merito|cultural|"
                     r"metodologia|pontuacao|pontos?|maxim[ao]s?|minim[ao]s?|pesos?|notas?|valor|total|criterio|e|dos?|das?|a|obrigatorios?|gerais|geral|"
                     r"especificos?|tabela|quadro|"
                     r"requisitos?|analise|classificacao|classificatorios?|eliminatorios?|atribuid[ao]s?|obtid[ao]s?|x|\(?0 a \d+\)?|\d|[|:()/–\-,.]|\s)+$")
_CLAUSULA = re.compile(r"^\d{1,2}\.\d{1,2}(?:\.\d{1,2})*\.? ?(?:[a-z]|$)")
_ROTULOS = {
    "letra": re.compile(r"^\(?([A-Za-z])(?:\)|\.|\s?[-–])(?:\s|$)|^([A-Z])(?:$|\s+(?=[A-ZÀ-Ú]))|^([B-DF-NP-Z])\s"),
    "numero": re.compile(r"^\(?(\d{1,2})(?:\)|\.|º|\s?[-–])(?:\s|$|(?=[A-ZÀ-Ú]))|^(\d{1,2})(?:\s+(?=[A-ZÀ-Ú])|$)"),
    "romano": re.compile(r"^\(?([IVXivx]{1,5})(?:\)|\.|\s?[-–])(?:\s|$)|^([IVX]{1,5})(?:\s|$)"),
}
_CAIXAS = (("letra", True), ("letra", False), ("numero", True), ("romano", True), ("romano", False))   # a lista «I, II» não se mistura com «i), ii)»
_ROMANOS = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"]
# o que não é nome de critério: os níveis da nota, as provas pedidas, o desempate
_FORA = re.compile(r"empate|elegibilidade|impedi|vedac|\batend\w+ .{0,20}\bcriterio|^(?:nao )?atend(?:e|imento)\b|^(?:sim|nao|cita|descreve|cumpre|"
                   r"comprovou)\b|\bpor cento\)|adiantamento|assinatura do contrato|pontuacao (?:minima|abaixo|total)|nota minima|^grau (?:pleno|"
                   r"satisfatorio|insatisfatorio)|"
                   r"^(?:acima|abaixo|mais|menos|ate|lote) ?(?:de|do|da|\(|\d|i|$)")
_PROVA = re.compile(r"^(?:anexo|declaracao|contrato|atestado|certidao|meio de comprovacao)")      # a coluna da prova lida no lugar da do critério


class Linha(NamedTuple):
    texto: str
    norma: str
    pagina: int


_COMPOSTO = re.compile(r"^\(?([A-Z])\.?(\d{1,2})[).]?(?:\s|$)")


class Peca(NamedTuple):
    tipo: str                      # t (texto), so, pts, faixa, pct, peso, dpts, dfaixa, dpct, dpeso, cauda, total
    valor: float
    linha: int
    texto: str = ""


def _num(t: str) -> float:
    return float(t.replace(",", "."))


def _linhas(paginas: list[tuple[int, str]]) -> list[Linha]:
    """As linhas com texto, sem o cabeçalho e o rodapé que se repetem e sem o número da página; a linha «| a | b |» vira células."""
    brutas: list[tuple[int, list[str]]] = []
    bordas: Counter[str] = Counter()
    for n, t in paginas:
        ls = [x for x in (re.sub(r"[\u200b\ufeff\u00ad]", "", y).replace("\u00a0", " ").strip() for y in (t or "").split("\n")) if x]
        brutas.append((n, ls))
        bordas.update({re.sub(r"\d+", "#", x) for x in (*ls[:5], *ls[-5:]) if not re.fullmatch(rf"\W*{_N}\W*", x)})
    repete = {x for x, k in bordas.items() if k >= max(3, len(paginas) * 0.2)}
    # o número da página: a mesma distância entre o número escrito na borda e a página em pelo menos um quarto delas
    dist = Counter(d for n, ls in brutas for d in {(int(x) - n, pe) for pe, borda in ((False, ls[:3]), (True, ls[-3:])) for x in borda
                                                   if re.fullmatch(r"\d{1,3}", x)})
    folha = next((d for d, k in dist.most_common(1) if k >= max(3, len(paginas) * 0.25)), None)
    saida = []
    for n, ls in brutas:
        for i, x in enumerate(ls):
            if i < 5 or i >= len(ls) - 5:
                if re.sub(r"\d+", "#", x) in repete:
                    continue
                topo, pe = i < 3, i >= len(ls) - 3
                if (topo or pe) and (re.fullmatch(r"\d{1,3} ?/ ?\d{1,3}", x) or folha and (pe if folha[1] else topo) and x == str(n + folha[0])):
                    continue
            if saida and x == "s" and re.search(r"\d ponto$", saida[-1].norma):
                u = saida.pop()
                saida.append(Linha(u.texto + x, u.norma + x, u.pagina))
                continue
            if saida and re.match(r"pontos?\b", _norm(x)) and len(x) < 12 and re.search(rf"(?<![\d.,/])\d{{1,3}}(?:,\d{{1,2}})?{_EXT}$", saida[-1].norma):
                u = saida.pop()                                   # «de 0 a 5» numa linha e «pontos» na outra
                saida.append(Linha(f"{u.texto} {x}", f"{u.norma} {_norm(x)}", u.pagina))
                continue
            if saida and x in ("I", "II") and re.fullmatch(r"[VX]?I{1,2}", saida[-1].texto):
                u = saida.pop()                                   # o «III» que a célula estreita partiu em «II» e «I»
                saida.append(Linha(u.texto + x, u.norma + x.lower(), u.pagina))
                continue
            for c in (x.strip("| ").split(" | ") if x.startswith("|") else [x]):
                if c.strip(" -|"):
                    saida.append(Linha(c.strip(), re.sub(r"\s+", " ", _norm(c)), n))
    return saida


def _so_numero(q: str) -> tuple[str, float] | None:
    q = q.strip("()[] ") if re.fullmatch(r"[(\[].*[)\]]", q) and "(" not in q[1:] else q
    for tipo, rx in (("so", _SO), ("faixa", _FAIXA), ("pts", _PTS), ("pts", _ATE), ("pct", _PCT), ("peso", _PESO)):
        m = rx.match(q)
        if m:
            return tipo, _num(m.group(1))
    return None


def _pecas(ls: list[Linha], a: int, b: int) -> list[Peca]:
    """A região em pedaços: o texto de cada célula e os números que podem ser peso, com o jeito em que apareceram."""
    saida: list[Peca] = []
    i = a
    while i < b:
        x = ls[i]
        if _TOTAL.search(x.norma) and len(x.norma) < 90 and not re.search(r"minim|\b0 a \d", x.norma):
            m = re.search(rf"({_N}){_EXT} ?(?:{_PT}|%)?[).;]?$", x.norma)
            valores = [_num(m.group(1))] if m else []
            j = i + 1
            while j < min(len(ls), i + 6):
                k = ("so", 0.0) if ls[j].norma in ("-", "x") else _so_numero(ls[j].norma)
                if not k or k[0] not in ("so", "pts", "pct"):
                    break
                valores.append(k[1])
                j += 1
            if valores:                                          # o total pode ter uma coluna para cada número da tabela
                saida.extend(Peca("total", v, i) for v in valores if v > 0)
                i = j
                continue
        if re.fullmatch(r"\d{1,2}(?: ?/ ?\d{1,2}){2,}", x.norma):      # os níveis numa célula só: «0 / 2 / 5»
            i += 1
            continue
        k = _so_numero(x.norma)
        if k:
            saida.append(Peca(k[0], k[1], i, x.texto))
            i += 1
            continue
        de, junto = 0, re.sub(r"\s+", " ", x.texto)
        for m in _DENTRO.finditer(x.norma):
            pedaco = junto[de:m.start()] if len(junto) == len(x.norma) else "" if de else junto
            if pedaco.strip():
                saida.append(Peca("t", 0, i, pedaco.strip()))
            saida.append(Peca("d" + str(m.lastgroup), _num(m.group(str(m.lastgroup))), i))
            de = m.end()
        if not de or re.search(r"\w{3}", junto[de:]) and len(junto) == len(x.norma):
            saida.append(Peca("t", 0, i, junto[de:].strip()))
        c = _CAUDA.search(x.texto)
        if c and not _DENTRO.search(x.norma):
            saida.append(Peca("cauda", _num(c.group(1)), i))
        i += 1
    return saida


def _rotulo(texto: str, estilo: str, maiuscula: bool | None = None) -> int:
    """A posição do rótulo na sequência (A, 1 e I são 1); 0 quando a linha não começa por rótulo."""
    m = _ROTULOS[estilo].match(texto)
    if not m:
        return 0
    r = next(g for g in m.groups() if g)
    if estilo != "numero" and maiuscula is not None and r[0].isupper() != maiuscula:
        return 0
    r = r.lower()
    if estilo == "numero":
        return int(r)
    if estilo == "romano":
        return _ROMANOS.index(r) + 1 if r in _ROMANOS else 0
    return ord(r) - 96


class Fila(NamedTuple):
    textos: list[Peca]
    valores: list[Peca]


class Lida(NamedTuple):
    nota: int                      # quanto a tabela se confere (ver _confere)
    rotulada: bool
    filas: list[Fila]
    pesos: list[float]
    multiplica: bool               # a coluna é de peso, que multiplica a nota
    totais: set[float]             # os totais escritos na linha do total
    embutida: bool                 # o número vinha na mesma linha do critério


def _por_rotulo(ps: list[Peca], estilo: str, maiuscula: bool) -> tuple[list[Fila], set[float]]:
    """Cada critério vai de um rótulo ao seguinte, na ordem (A, B, C): o número pode estar no começo, no meio ou no fim."""
    filas: list[Fila] = []
    linha = -1
    for i, p in enumerate(ps):
        if p.tipo == "total" and len(filas) >= 2:
            return filas, _totais(ps, i)
        r = _rotulo(p.texto, estilo, maiuscula) if p.tipo == "t" or p.tipo == "so" and estilo == "numero" and not (filas and not filas[-1].valores) else 0
        if r and p.linha != linha and (r == len(filas) + 1 or r == 1 and len(filas) == 1 and not (_firme(filas[0]) and not _firme(Fila([p], [])))):
            if r == 1:
                filas.clear()                                    # o «A» solto de uma frase antes da tabela
            filas.append(Fila([p] if p.tipo == "t" else [], []))
            linha = p.linha
            continue
        if not filas:
            continue
        if len(filas) >= 2 and p.tipo == "t" and filas[-1].valores and (r == 1 or _acabou(p)) or len(filas[-1].textos) > 60:
            break
        (filas[-1].textos if p.tipo == "t" else filas[-1].valores).append(p)
    return filas, set()


def _firme(f: Fila) -> bool:
    """O rótulo de verdade («A)», «(A)» ou sozinho na célula), que a letra «A» no começo de uma frase não substitui."""
    return bool(f.textos and re.match(r"\(?\w{1,5}(?:[).]|\s?[-–]|$)", f.textos[0].texto))


def _por_composto(ps: list[Peca]) -> tuple[list[Fila], set[float]]:
    """Os subcritérios com rótulo duplo («A.1», «A.2», «B.1»), cada um com os seus níveis."""
    filas: list[Fila] = []
    ultimo = ("", 0)
    for i, p in enumerate(ps):
        if p.tipo == "total" and len(filas) >= 2:
            return filas, _totais(ps, i)
        m = _COMPOSTO.match(p.texto) if p.tipo == "t" else None
        if m:
            r = (m.group(1), int(m.group(2)))
            if not (r[0] == ultimo[0] and r[1] == ultimo[1] + 1 or r[1] == 1 and (not ultimo[0] or ord(r[0]) == ord(ultimo[0]) + 1)):
                break
            filas.append(Fila([p], []))
            ultimo = r
        elif filas:
            (filas[-1].textos if p.tipo == "t" else filas[-1].valores).append(p)
    return filas, set()


def _totais(ps: list[Peca], i: int) -> set[float]:
    return {p.valor for p in ps[i:i + 6] if p.tipo == "total" and p.linha == ps[i].linha}


def _acabou(p: Peca) -> bool:
    """A tabela acabou: outra cláusula numerada, outro anexo, a regra do desempate ou o cabeçalho de outra tabela."""
    q = _norm(p.texto)
    return bool(_CLAUSULA.match(q) or re.match(r"(?:ANEXO|Anexo|CAP[IÍ]TULO|Cap[ií]tulo) ?[\dIVX]|(?:Art|ART)\.? ?\d+[.ºo°]", p.texto) or "empate" in q)


def _por_numero(ps: list[Peca], tipos: tuple[str, ...], cabeca: bool, clausula: bool = False) -> tuple[list[Fila], set[float]]:
    """Sem rótulo: o número fecha a linha da tabela, e o texto que veio antes dele é o critério. Com `cabeca`, a tabela termina
    no cabeçalho da seguinte (o edital com uma tabela por categoria); com `clausula`, os itens são «1.1», «1.2» e não encerram nada."""
    filas: list[Fila] = []
    textos: list[Peca] = []
    valores: list[Peca] = []
    totais: set[float] = set()
    for i, p in enumerate(ps):
        if p.tipo == "total" and len(filas) + bool(valores) >= 2:
            totais = _totais(ps, i)
            break
        if p.tipo == "t":
            if valores:
                filas.append(Fila(textos, valores))
                textos, valores = [], []
            if len(filas) >= 2 and (_acabou(p) and not (clausula and _CLAUSULA.match(_norm(p.texto))) or len(textos) > 45 or cabeca and _cabecalho(p.texto)):
                break
            textos.append(p)
        elif p.tipo in tipos and (textos or valores):
            valores.append(p)
    if valores:
        filas.append(Fila(textos, valores))
    return filas, totais


def _cabecalho(t: str) -> bool:
    q = _norm(t)
    return bool(_CABECA.match(q) and re.search(r"criterio|quesito|pontuacao|\bpesos?\b|\bnotas?\b|maxim[ao]", q))


def _limpo(f: Fila, primeira: bool, embutida: bool) -> list[Peca]:
    """O texto do critério sem o cabeçalho da tabela, sem a frase que apresenta a lista e sem a nota entre parênteses da linha anterior."""
    ts = list(f.textos)
    antes = [p for p in ts if p.linha <= f.valores[0].linha]
    if len(re.sub(r"\W", "", "".join(p.texto for p in antes))) >= 10:   # o que vem depois do número já é o nível da nota ou a tabela seguinte
        ts = antes
    if primeira:
        for i in range(len(ts) - 2, -1, -1):
            if _cabecalho(ts[i].texto) or re.search(rf"(?:{_JULGA}|seguintes?|abaixo|seguir)\b.*:$", _norm(ts[i].texto)):
                ts = ts[i + 1:]
                break
    elif any(_cabecalho(a.texto) and _cabecalho(b.texto) for a, b in zip(ts, ts[1:], strict=False)):   # o cabeçalho repetido na página nova
        ts = ts[max(i for i in range(1, len(ts)) if _cabecalho(ts[i].texto) and _cabecalho(ts[i - 1].texto)) + 1:] or ts
    elif ts and ts[0].texto.startswith("(") and not any(e.match(ts[0].texto) for e in (_COMPOSTO, *_ROTULOS.values())):
        fecha = next((i for i, p in enumerate(ts[:4]) if ")" in p.texto), -1)
        ts = ts[fecha + 1:]
    while len(ts) > 1 and _CABECA.match(_norm(ts[0].texto)) and len(ts[0].texto) > 3 and not any(e.match(ts[0].texto) for e in _ROTULOS.values()):
        ts.pop(0)
    if embutida:                                                  # o número na linha do critério: volta só até o começo da frase
        for i in range(len(ts) - 1, -1, -1):
            if re.match(r"[\W\d]*[A-ZÀ-Ú]|\(?[a-z]{1,4}\)", ts[i].texto) and len(ts[i].texto) > 3:
                return ts[i:]
    return ts


def _nome(ts: list[Peca]) -> tuple[str, str]:
    """O nome curto e o trecho literal (até 200 letras)."""
    bruto = re.sub(r"\s+", " ", " ".join(p.texto for p in ts)).strip()
    n = re.sub(r"^[\s•●○▪\-–—.:;)]+", "", re.sub(r"(?<=[a-zà-ú])- (?=[a-zà-ú])", "-", bruto))
    for e in (re.compile(r"^\d{1,2}(?:\.\d{1,2}){1,2}\.?\s"), _COMPOSTO, *_ROTULOS.values()):
        m = e.match(n)
        if m and (len(m.group(0).strip()) > 1 or not re.match(r"[AEO] [a-zà-ú]", n)):
            n = n[m.end():].strip()
            break
    n = re.sub(r"^(?:[\s•●○▪\-–—.:;)]+|[a-z]\s(?=[A-ZÀ-Ú]))", "", n)
    corte = re.search(r"(?<=\w{3}[\w)])(?:\s[-–—]\s|:\s|:$|;|\.\s|\.$|\s[•●▪]|\s\([Mm][áa]x|\s[-–(=:]+\s?(?:ate |de |peso )?\d+(?:,\d+)? ?(?:pontos|%)|"
                      r"\s\d+(?:,\d+)? pontos)", n)
    if corte and corte.start() >= 8:
        n = n[:corte.start()]
    if len(n) > 140:
        n = n[:140].rsplit(" ", 1)[0] + "…"
    return n.strip(" -–—:;.,("), _corta(bruto)


def _corta(t: str) -> str:
    return t if len(t) <= 200 else t[:200].rsplit(" ", 1)[0]


def _trecho_literal(ts: list[Peca], ls: list[Linha]) -> str:
    """As linhas do edital em que o critério está, como ele as escreveu (com os números que ficam no meio)."""
    if not ts:
        return ""
    t = re.sub(r"\s+", " ", " ".join(x.texto for x in ls[ts[0].linha:max(p.linha for p in ts) + 1]))
    return _corta(t[max(0, t.find(ts[0].texto)):].strip())


def _igual(a: float, b: float) -> bool:
    return abs(a - b) < 0.011


def _confere(valores: list[float], totais: set[float], prosa: set[float], rotulada: bool, pesos: bool) -> int:
    """Quanto a tabela se confere: 5 fecha com o total dela; 4 com o total escrito perto; 3 soma 10 ou 100; 2 são os pesos,
    rotulados um a um, da coluna «peso»; 1 todos os itens rotulados na mesma escala; 0 não serve."""
    n, soma = len(valores), sum(valores)
    if n < 2 or n > MAIS_ITENS or min(valores) <= 0 or valores == [float(i) for i in range(1, n + 1)]:
        return 0
    if any(_igual(soma, x) for x in totais):
        return 5
    if totais and not pesos:
        return 0
    if n >= 3 and any(_igual(soma, x) for x in prosa if x >= 10):
        return 4
    if n >= 3 and (_igual(soma, 10) or _igual(soma, 100)):
        return 3
    if rotulada and pesos and n >= 3 and max(valores) <= 10:
        return 2
    return 1 if rotulada and n >= 3 and len(set(valores)) == 1 and valores[0] in (3, 4, 5, 10, 20, 100) else 0


# os jeitos de o número aparecer numa mesma coluna, do mais claro ao mais fraco
_CLASSES = (("so", "pts"), ("so",), ("pts",), ("faixa",), ("pct",), ("peso",), ("dpeso",), ("dfaixa",), ("dpts",), ("dpts", "dfaixa"), ("dpts", "pts"),
            ("dpct",), ("cauda",))


def _tem_subitens(f: Fila) -> bool:
    """O número vinha antes da lista «a), b), c)»: a linha não termina nele, e o nome sairia do vizinho."""
    n = 0
    for p in f.textos:
        n += _rotulo(p.texto, "letra") == n + 1
    return n >= 3


def _candidatas(ps: list[Peca], prosa: set[float], tem_peso: bool) -> list[Lida]:
    achadas: list[Lida] = []

    def junta(col: list[float], totais: set[float], rotulada: bool, tipos: tuple[str, ...], filas: list[Fila], minimo: int = 1) -> None:
        pesos = tem_peso and tipos[0] in ("so", "peso", "dpeso", "pct")
        if tem_peso and "faixa" in tipos[0] and len(set(col)) == 1:
            return                                                # «0 a 10» para todos é a nota; o peso está em outra coluna
        nota = _confere(col, totais, prosa, rotulada, pesos)
        if nota >= minimo:
            achadas.append(Lida(nota, rotulada, filas[:len(col)], col, pesos, totais, tipos[0].startswith("d")))

    for estilo, maiuscula in (*_CAIXAS, ("composto", True)):
        filas, totais = _por_rotulo(ps, estilo, maiuscula) if estilo != "composto" else _por_composto(ps)
        for tipos in _CLASSES if len(filas) >= 2 else ():
            por = [[v.valor for v in f.valores if v.tipo in tipos] for f in filas]
            while len(por) > 2 and not por[-1] and not totais:     # o rótulo seguinte já era de outra lista
                por.pop()
            if not all(por):
                continue
            if not totais and len({len(v) for v in por[:-1]}) == 1:   # sem o total, a última linha apanha números do texto seguinte
                por[-1] = por[-1][:len(por[0])]
            if len({len(v) for v in por}) == 1:
                for k in reversed(range(len(por[0]))):
                    junta([v[k] for v in por], totais, True, tipos, filas)
            elif totais:                                          # um número a mais numa linha: valem as colunas que todas têm
                for k in reversed(range(min(len(v) for v in por))):
                    junta([v[k] for v in por], totais, True, tipos, filas, 5)
            junta([max(v) for v in por], totais, True, tipos, filas, 4)
            junta([v[-1] for v in por], totais, True, tipos, filas, 4)
            junta([v[0] for v in por], totais, True, tipos, filas, 3)
    for tipos in _CLASSES:
        for cabeca, clausula in ((True, False), (False, False), (False, True)):
            filas, totais = _por_numero(ps, tipos, cabeca, clausula)
            if len(filas) < 2 or len({len(f.valores) for f in filas}) != 1 or any(_tem_subitens(f) for f in filas[1:]):
                continue
            for k in reversed(range(len(filas[0].valores))):
                junta([f.valores[k].valor for f in filas], totais, False, tipos, filas, 4 if clausula else 1)
            if tipos == ("so",) and tem_peso and totais and len(filas[0].valores) == 1:
                faixa = {p.valor for p in ps[:next(i for i, p in enumerate(ps) if p.tipo == "total" and p.valor in totais)] if p.tipo == "faixa"}
                col = [f.valores[0].valor for f in filas]
                if len(faixa) == 1 and len(col) <= MAIS_ITENS and any(_igual(sum(col) * x, t) for x in faixa for t in totais):
                    achadas.append(Lida(5, False, filas, col, True, totais, False))   # peso x nota máxima = o total escrito
    return achadas


def _comeca_no_meio(texto: str, estilo: str) -> bool:
    return bool(re.match(r"\(?\w{1,4}[).]", texto)) and _rotulo(texto, estilo) > 1 and not any(_rotulo(texto, e) == 1 for e in _ROTULOS)


def _bons_nomes(itens: list[dict[str, Any]], rotulada: bool) -> bool:
    """O nome que começa no meio da frase mostra que o número não fechava a linha: a tabela foi lida torta."""
    nomes = [x["nome"] for x in itens]
    if any(len(n) < 4 or not re.search(r"[a-zA-ZÀ-ú]{3}", n) or _FORA.search(_norm(n)) or re.match(r"\d", n) for n in nomes):
        return False
    if len({_norm(n) for n in nomes}) < len(nomes) or sum(bool(_PROVA.match(_norm(n))) for n in nomes) >= 2:
        return False
    if not rotulada and any(_comeca_no_meio(itens[0]["trecho"], e) for e in _ROTULOS):
        return False                                              # a primeira linha é o item F: faltam os de cima
    minusculas = sum(n[0].islower() for n in nomes)
    return minusculas == 0 or rotulada and (minusculas == len(nomes) or minusculas <= len(nomes) / 2)


def _ancoras(ls: list[Linha]) -> list[int]:
    """As linhas onde uma tabela ou lista de julgamento pode começar."""
    saida = []
    for i, x in enumerate(ls):
        if not re.search(rf"\b(?:{_JULGA})\b|pontuacao", x.norma) or "empate" in x.norma:
            continue
        perto = " ".join(y.norma for y in ls[max(0, i - 3):i + 7])
        if re.search(r"pontuacao|\bpesos?\b|\bnotas?\b|\bpontos\b|criterios? (?:de|para) (?:avaliacao|julgamento|selecao)", perto):
            saida.append(i)
    return saida


def _de_julgamento(ls: list[Linha], a: int, f: Fila, nota: int) -> bool:
    """O cabeçalho logo acima do primeiro número é de julgamento, não de quantidade, produto, prova escolar ou preço. Quanto menos
    a tabela se confere, mais perto o cabeçalho tem de estar."""
    fim = min(p.linha for p in (*f.valores[:1], *f.textos[-1:]))
    topo = " ".join(x.norma for x in ls[max(0, a - 3, fim - (40 if nota >= 4 else 22)):fim + 1])
    return bool(re.search(rf"\b(?:{_JULGA})\b", topo) and re.search(r"pontua|\bpesos?\b|\bnotas?\b|\bpontos?\b", topo)
                and not re.search(r"\bquantidade\b|\bqtde?\b|\bunid(?:ade)?\b|valor unitario|disciplinas?\b|questoes", topo))


def _velha(ls: list[Linha], a: int) -> bool:
    """O lado «onde se lê» de uma retificação não vale mais."""
    antes = " ".join(x.norma for x in ls[max(0, a - 80):a + 1])
    return antes.rfind("onde se le") > max(antes.rfind("leia-se"), antes.rfind("leia se"))


def _tabela(ls: list[Linha], a: int, continua: bool = False) -> dict[str, Any] | None:
    """A tabela que começa na linha `a`, se ela se conferir. `continua`: logo depois do total de outra, sem cabeçalho próprio."""
    b = min(len(ls), a + REGIAO)
    ps = _pecas(ls, a, b)
    if not any(p.tipo not in ("t", "total") for p in ps):
        return None
    prosa = {_num(m.group(1)) for m in _TOTAL_PROSA.finditer(" ".join(x.norma for x in ls[max(0, a - 40):b]))}
    prosa |= {p.valor for p in ps if p.tipo == "pts" and p.valor >= 50}   # «100 pontos» sozinho no cabeçalho da coluna
    tem_peso = any(re.search(r"\bpesos?\b", x.norma) for x in ls[a:a + 10])
    for c in sorted(_candidatas(ps, prosa, tem_peso), key=lambda c: (-c.nota, not c.rotulada, -len(c.pesos))):
        if continua and c.nota < 5:
            return None
        itens, primeira = [], a
        for i, (f, v) in enumerate(zip(c.filas, c.pesos, strict=False)):
            ts = _limpo(f, i == 0 and not c.rotulada, c.embutida)
            nome, _ = _nome(ts)
            if i and c.rotulada and nome[:1].islower():           # o rótulo no meio da célula: o começo do nome ficou depois do número anterior
                sobra = [p for p in c.filas[i - 1].textos if p.linha > c.filas[i - 1].valores[-1].linha]
                if sobra and re.match(r"[A-ZÀ-Ú]\w{2}", sobra[0].texto) and len(sobra) <= 12:
                    ts = sobra + [p for p in ts if len(p.texto) > 3 or p is not ts[0]]
                    nome, _ = _nome(ts)
            primeira = ts[0].linha if ts and not i else primeira
            itens.append({"nome": nome, "peso": v, "trecho": _trecho_literal(ts, ls), "pagina": ls[ts[0].linha].pagina if ts else 0})
        if _bons_nomes(itens, c.rotulada) and (continua or _de_julgamento(ls, a, c.filas[0], c.nota)) and not _velha(ls, c.filas[0].valores[0].linha):
            fim = max(p.linha for f in c.filas for p in (*f.textos[:1], *f.valores))
            soma, escritos = round(sum(c.pesos), 2), prosa | c.totais
            return {"itens": itens, "nota": c.nota, "total": soma, "multiplica": c.multiplica and not any(_igual(soma, x) for x in escritos), "inicio": a,
                    "primeira": primeira, "fim": fim, "prosa": escritos, "bloco": any(_BLOCO.search(x.norma) for x in ls[fim + 1:fim + 3])}
    return None


def _tabelas(ls: list[Linha]) -> list[dict[str, Any]]:
    achadas: list[dict[str, Any]] = []
    ate = -1
    for a in _ancoras(ls):
        if a <= ate or _velha(ls, a):
            continue
        t = _tabela(ls, a)
        while t:
            achadas.append(t)
            ate = t["fim"]
            t = _tabela(ls, ate + 1, True) if t["nota"] == 5 else None
    return achadas


# ---------------------------------------------------------------------------------------------- a lista de critérios sem peso
_APRESENTA = re.compile(r"\bcriterios?\b[^:;.]{0,160}:$")
_JULGAR = re.compile(r"avalia|julga|selec|classifica|pontua|merito|analis")
_NAO_E = re.compile(r"^(?:copia|certida|declarac|comprov|document|estatuto|na[os]? |ser |ter |possu|estar|apresent|maior|menor|sorteio|idade|cuj|que |"
                    r"quando|caso|se |"
                    r"r\$|item|etapa|fase|\d|art)")
_MARCA = re.compile(r"^\s*(?:[•●○▪■➢✓]|[-–—]\s)")


def _sem_peso(ls: list[Linha]) -> list[dict[str, Any]]:
    """«As propostas serão avaliadas pelos seguintes critérios: a) ...; b) ...; c) ...»: a lista que não diz peso nenhum.
    Se algum item fala em pontos ou peso, a tabela existe e não se conferiu: aí nada volta."""
    for i, x in enumerate(ls):
        if not x.norma.endswith(":"):
            continue
        frase = " ".join(y.norma for y in ls[max(0, i - 2):i + 1])
        if not _APRESENTA.search(frase) or not _JULGAR.search(frase) or re.search(r"empate|elegib|habilita|impedi|prioriza|document|exigenc|cota|"
                        r"contas", frase):
            continue
        itens: list[list[Linha]] = []
        estilo = ""
        for y in ls[i + 1:i + 90]:
            if not itens:
                estilo = next((e for e in _ROTULOS if _rotulo(y.texto, e) == 1), "marca" if _MARCA.match(y.texto) else "")
                if not estilo:
                    break
                itens.append([y])
                continue
            if _MARCA.match(y.texto) if estilo == "marca" else _rotulo(y.texto, estilo) == len(itens) + 1:
                itens.append([y])
            elif itens[-1][-1].texto.endswith(".") or _acabou(Peca("t", 0, 0, y.texto)):
                break
            else:
                itens[-1].append(y)
        if not 3 <= len(itens) <= 15 or any(sum(len(y.texto) for y in it) > 420 for it in itens):
            continue
        texto = " ".join(y.norma for it in itens for y in it)
        if re.search(rf"\b{_PT}(?!\w)|\bpesos?\b|\d ?%|\bnota\b|r\$", texto):
            return []
        saida = []
        for it in itens:
            nome, trecho = _nome([Peca("t", 0, 0, y.texto) for y in it])
            saida.append({"nome": nome, "peso": None, "trecho": trecho, "pagina": it[0].pagina})
        nomes = [_norm(v["nome"]) for v in saida]
        if len(set(nomes)) == len(nomes) and not any(len(n) < 5 or _NAO_E.match(n) or _FORA.search(n) or _PROVA.match(n) for n in nomes):
            return saida
    return []


# ------------------------------------------------------------------------------------------------------------- os números soltos
_Q = r"(?<![\d.,/])(\d{1,3}(?:[.,]\d{1,2})?)(?: ?\([^)]{2,60}\))?"
_S = r"(?:[^.;]|\.(?! ))"           # dentro da mesma frase (o ponto do «1.000» e do «art.59» não encerra)
_SUPERA = r"(?:igual ou (?:superior|maior)|superior ou igual|maior ou igual|(?:igual|superior|maior))"
_CORTE = [re.compile(x) for x in (
    rf"\b(?:nota|pontuacao|media)(?: (?:final|total|geral|global))? minima(?: (?:final|total|exigida|para (?:a )?(?:aprovacao|classificacao|selecao)))?,?"
    rf"(?: (?:de|sera|e|igual|a|correspondente|equivalente|que|deve|devera|ser|com|:|ou|maior|superior)){{0,6}} {_Q} ?(%|por cento)?",
    rf"\b(?:desclassificad|eliminad|reprovad|nao (?:serao |sera )?(?:classificad|selecionad|aprovad)){_S}{{0,140}}?\b(?:nota|pontuacao|media|pontos|"
    rf"obtiver\w*|atingir\w*|alcancar\w*)"
    rf"{_S}{{0,60}}?\b(?:inferior|menor|abaixo|menos|minim[oa])(?: (?:a|de|que|do|total|final|dos?|pontos|igual)){{0,4}} {_Q} ?(%|por cento)?",
    rf"\b(?:classificad|aprovad|apt[oa]s?|selecionad|habilitad){_S}{{0,140}}?\b(?:nota|pontuacao|media){_S}{{0,50}}?\b{_SUPERA}(?: (?:a|de|ou|"
    rf"que)){{1,2}} {_Q} ?(%|por cento)?",
    rf"\b(?:obtiver\w*|atingir\w*|alcancar\w*|obtenham),? (?:no minimo|ao menos|pelo menos|o minimo de),? {_Q} ?(%|por cento)?(?= ?(?:pontos|do total|"
    rf"da (?:nota|pontuacao)))")]
_OUTRO_CORTE = re.compile(r"\bprova\b|enem|para ser certificad|r\$|meses|anos|excepcional|premio (?:melhor|revelacao|excelencia)|unica (?:concorrente|"
                        r"proposta|inscrit)|bonus|cotas?\b")
_POR_PARTE = re.compile(r"(?:em (?:qualquer|cada|algum|um dos|pelo menos)|por|no|do|de cada|qualquer) (?:um d[oe]s? )?(?:criterio|quesito|item|itens|bloco|"
                        r"quadro)")

_COISA = (r"(?:projetos?|propostas?|iniciativas?|osc'?s?|organizac(?:ao|oes)|entidades?|instituic(?:ao|oes)|premios?|proponentes?|premiad[oa]s?|"
          r"planos? de trabalho|agentes? culturais|"
          r"coletivos?|grupos?|candidaturas?|pontos? de cultura)")
_VAGAS_TOTAL = re.compile(rf"\b(?:total de|ao todo,?|totalizando) (?:serao selecionad\w+ )?(?:ate )?{_Q} (?:vagas|{_COISA})\b")
_VAGAS = re.compile(rf"\b(?:ser(?:a|ao) (?:selecionad|contemplad|premiad|apoiad|escolhid|financiad)\w*|selecionara|(?:para )?(?:a )?(?:selecao|"
                    rf"premiacao) de|selecionar|premiar|"
                    rf"contemplar|apoiar|havera|ofertad\w+|disponibilizad\w+),? (?:um total de |o total de |no maximo,? |ate )?{_Q} (?:vagas|(?:novos? |"
                    rf"melhores )?{_COISA})\b")
_OUTRA_VAGA = re.compile(r"por (?:proponente|municipio|osc|entidade|segmento|categoria|lote|regiao)|(?:de )?cada (?:proponente|osc|entidade|segmento|"
                        r"categoria|lote|regiao)|membros|comissao de|"
                         r"apenas 1|somente 1|desta natureza|(?:nesta|para a) fase|pre-? ?(?:qualific|selec)|fase 1|\bnivel\b|cargo|concurso|estagi|suplen|"
                         r"pareceristas|bolsistas|servidor")

_DINHEIRO = r"r\$ ?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?)(?: ?(mil(?:hao|hoes)?)\b)?(?: ?\([^)]{0,140}\))?"
_CADA = (r"(?:projeto|proposta|proponente|instituicao|entidade|osc|organizacao|iniciativa|premiad[oa]|coletivo|grupo|plano de trabalho|candidatura|"
         r"contemplad[oa])")
_VALOR_CADA = [re.compile(x) for x in (
    rf"{_DINHEIRO},? (?=(?:por|para cada|a cada|cada) {_CADA}\b)",
    rf"\b(?:por|para cada|a cada|de cada|cada) (?:projeto|proposta|proponente|osc|organizacao|entidade|instituicao|iniciativa)\b{_S}{{0,80}}?(?:e|sera|de|"
    rf"ate|maximo de|limitado a|:) (?:ate )?{_DINHEIRO}",
    rf"\b(?:valor(?:es)?|limite|teto|montante|apoio|aporte)(?: financeiro)? maximos?(?: (?:de|do|da|a|ser|solicitado|apoio|apoiado|financiamento|repasse|"
    rf"projeto|proposta|por|cada|para|sera|e|"
    rf"financiado|estipulado|em|ate|:)){{0,8}} {_DINHEIRO}",
    rf"\b(?:projetos?|propostas?|cada (?:osc|organizacao|entidade|instituicao)){_S}{{0,60}}?(?:no valor de|com valor|orcad[oa]s? em|solicitar|"
    rf"receber[aã]?o?)(?: \w+){{0,3}}? ate {_DINHEIRO}")]
_FAIXA_VALOR = re.compile(rf"\b(?:de|entre|minimo de|a partir de) (?:no minimo )?{_DINHEIRO},? (?:a|e|ate|e,? (?:no )?(?:o )?(?:valor )?maximo de|"
                        rf"e de no maximo) {_DINHEIRO}")
_NAO_E_VALOR = re.compile(r"valor (?:total|global)(?! (?:do|de cada) projeto)|costuma|historico de|ticket medio|recursos? (?:total|totais|globa)|dotacao|"
                        r"orcamento (?:total|global)|multa|diaria|contrapartida|bolsas?\b|hora|passage|"
                          r"faturamento|receita|patrimonio|salari|remunerac|por lote|valor maximo do edital|aluno|dispensa de licitacao|per capita|"
                          r"mensa(?:l|is)|exercicio de|"
                          r"(?:menos|mais|acima|abaixo) de r\$|geridos?|subprojeto|saque|despesas? (?:de|com)|percentual|bimestral|cada parcela|oscil|"
                          r"mercado|\bgrupo familiar")
_EXPLICITO = re.compile(rf"\b(?:por|cada|a cada|para cada|de cada) {_COISA}|{_COISA}[^.;]{{0,80}}\bcada\b")

_DIAS = rf"{_Q} dias?(?: (uteis|corridos|consecutivos))?"
_RECURSO = [re.compile(x) for x in (
    rf"\brecursos?\b{_S}{{0,170}}?\b(?:prazo|em|no|ate|de)(?: (?:maximo|impreterivel|improrrogavel|de|ate|e|sera)){{0,4}} {_DIAS}",
    rf"\bprazo(?: (?:maximo|impreterivel|improrrogavel|de|ate|e|sera)){{0,4}} {_DIAS}{_S}{{0,120}}?\b(?:recursos?|recorrer|interpo\w+)\b",
    rf"\b(?:tera|terao|havera|ate)(?: (?:o|prazo|de|ate)){{0,4}} {_DIAS}{_S}{{0,80}}?\b(?:interpor|apresentar|apresentacao de|interposicao de|"
    rf"protocolar)(?: \w+){{0,2}} recursos?\b")]
_INTERPOR = re.compile(r"interpo|recorrer|recurso administrativo|recursos? (?:contra|ao resultado|em face|da decisao|sobre o resultado)|(?:apresent\w+|"
                       r"cabe\w*|pedidos? de|fase de|impetra\w*|protocol\w+|"
                       r"entrar com|prazo (?:para|de)(?: o| os)?) (?:de |do |o |dos |os |para )?(?:\w+ de )?recurs|fase recursal")
_OUTRO_RECURSO = re.compile(r"contrarraz|contra-raz|reconsider|impugna|recursos? (?:financeir|public|recebid|transferid|orcament|repassad|remanescent|human|"
                        r"do fundo|da parceria|provenient)|repass|"
                            r"(?:analisara|julgara|decidira|apreciara|respondera)\b|sanc(?:ao|oes)|penalidade|advertencia|multa|rescis|prestac(?:ao|"
                            r"oes) de contas|(?:analis|julg|decid|respond|apreci)\w*(?: \w+){0,3} (?:os |o )?recursos?|"
                            r"recursos? (?:ser(?:a|ao) )?(?:analisad|julgad|decidid|respondid|apreciad)|devol|denuncia")


class _Texto:
    """O texto corrido de cada página, normalizado, com o caminho de volta para o trecho literal."""
    def __init__(self, ls: list[Linha]):
        por: dict[int, list[str]] = defaultdict(list)
        for x in ls:
            por[x.pagina].append(x.texto)
        nums = list(por)
        # a frase que passa de uma página para a outra: cada bloco leva o começo da página seguinte
        self.blocos = []
        for k, n in enumerate(nums):
            t = re.sub(r"\s+", " ", " ".join(por[n]))
            resto = re.sub(r"\s+", " ", " ".join(por[nums[k + 1]][:6])) if k + 1 < len(nums) else ""
            self.blocos.append((n, t, resto))

    def acha(self, padroes: list[re.Pattern[str]], filtro: str) -> list[tuple[re.Match[str], str, str, int]]:
        """[(o encontro, o contexto normalizado, o trecho literal, a página)], na ordem do edital."""
        saida = []
        for n, t, resto in self.blocos:
            q = _norm(t + " " + resto)
            if not re.search(filtro, q):
                continue
            limite, vistos = len(_norm(t)), []
            for rx in padroes:
                for m in rx.finditer(q):
                    if m.start() > limite or any(a < m.end() and m.start() < b for a, b in vistos):
                        continue
                    vistos.append((m.start(), m.end()))
                    a = max(q.rfind(". ", 0, m.start()), q.rfind("; ", 0, m.start()), m.start() - 160)
                    fins = [i for i in (q.find(". ", m.end()), q.find("; ", m.end()), m.end() + 90) if i >= 0]
                    saida.append((m, q[max(0, a):min(fins)], _literal(t + " " + resto, m.start(), m.end()), n))
        return saida


def _literal(t: str, a: int, b: int) -> str:
    """O trecho do texto original que corresponde às posições do normalizado (até 200 letras, em palavras inteiras)."""
    pos, ini, fim = 0, 0, len(t)
    base = len(t) - len(t.lstrip())
    for i, c in enumerate(t[base:], base):
        if pos <= a:
            ini = i
        if pos >= b:
            fim = i
            break
        pos += len(_norm(c)) if c != " " else 1
    ini = max(0, t.rfind(" ", 0, ini) + 1)
    if fim - ini > 200:
        ini = t.find(" ", fim - 200) + 1
    return t[ini:fim].strip()


def _maioria(votos: list[tuple[Any, str]]) -> tuple[Any, str]:
    """O valor que o edital mais repete, com o primeiro trecho dele; empate entre valores diferentes não decide."""
    if not votos:
        return None, ""
    conta = Counter(v for v, _ in votos).most_common(2)
    if len(conta) > 1 and conta[0][1] == conta[1][1]:
        return None, ""
    return conta[0][0], next(t for v, t in votos if v == conta[0][0])


def _corte(tx: _Texto, total: float | None, multiplica: bool) -> tuple[float | None, str]:
    """A nota de corte em pontos. O corte em porcentagem só vira pontos com o total conhecido; sem ele, volta só o trecho.
    `multiplica`: os pesos multiplicam a nota, e o corte pode passar da soma deles."""
    votos, so_trecho = [], ""
    for m, ctx, trecho, _ in tx.acha(_CORTE, r"minim|inferior|menor que|abaixo|superior"):
        v = _num(m.group(1))
        if v <= 0 or _POR_PARTE.search(ctx) or _OUTRO_CORTE.search(ctx):
            continue
        if m.group(2):
            if not total or multiplica:
                so_trecho = so_trecho or trecho
                continue
            v = round(total * v / 100, 2)
        if total and v > total and not multiplica:
            continue
        votos.append((v, trecho))
    v, trecho = _maioria(votos)
    return (v, trecho) if v is not None else (None, "" if votos else so_trecho)


def _vagas(tx: _Texto) -> int | None:
    for rx in (_VAGAS_TOTAL, _VAGAS):
        votos = [(int(m.group(1)), t) for m, ctx, t, _ in tx.acha([rx], r"vagas|seleci|premi|contempl|apoia|total")
                 if m.group(1).isdigit() and int(m.group(1)) and not _OUTRA_VAGA.search(ctx)]
        if votos:                                                 # números diferentes são vagas por categoria: não há um só para o edital
            return votos[0][0] if len({v for v, _ in votos}) == 1 else None
    return None


def _reais(numero: str, escala: str | None) -> float:
    v = float(numero.replace(".", "").replace(",", "."))
    return v * (1000 if escala == "mil" else 1_000_000 if escala else 1)


def _valor(tx: _Texto) -> dict[str, Any]:
    """O mínimo e o máximo de cada projeto; com valores por categoria, o maior. O que diz «por projeto» manda no «valor máximo» solto."""
    maximos: list[tuple[int, float, str]] = []
    minimos: list[tuple[int, float]] = []
    for m, ctx, trecho, _ in tx.acha([_FAIXA_VALOR], r"r\$"):
        if re.search(rf"\b{_COISA}\b", ctx) and not _NAO_E_VALOR.search(ctx):
            a, b = _reais(m.group(1), m.group(2) or (m.group(4) if "." not in m.group(1) else None)), _reais(m.group(3), m.group(4))
            if 500 <= a < b:
                forca = 2 if _EXPLICITO.search(ctx) else 1
                minimos.append((forca, a))
                maximos.append((forca, b, trecho))
    for m, ctx, trecho, _ in tx.acha(_VALOR_CADA, r"r\$"):
        if _NAO_E_VALOR.search(ctx):
            continue
        forca = 2 if _EXPLICITO.search(ctx) else 1 if re.search(rf"\b{_COISA}\b", ctx) else 0
        valores = [_reais(m.group(1), m.group(2))]
        if ":" in m.group(0):                                    # «por projeto são: I - pessoa física: até ...; II - pessoa jurídica: até ...»
            lista = re.split(r"\. (?:art|§|\d)", m.string[m.end():m.end() + 700])[0]
            valores += [_reais(a, b) for a, b in re.findall(rf"(?:; |[-–] |\) )[^;]{{0,120}}?: ?ate {_DINHEIRO}", lista)]
        maximos += [(forca, v, trecho) for v in valores if v >= 500]
    if not maximos:
        return {"min": None, "max": None, "trecho": ""}
    forca, v, trecho = max(maximos, key=lambda x: x[:2])
    menores = [a for f, a in minimos if f == forca and a < v]
    return {"min": min(menores) if menores else None, "max": v, "trecho": trecho}


def _recurso(tx: _Texto) -> tuple[int | None, bool | None, str]:
    votos = []
    for m, ctx, trecho, _ in tx.acha(_RECURSO, r"recurso|recorrer|interpo"):
        dias = m.group(1)
        if dias.isdigit() and 1 <= int(dias) <= 30 and _INTERPOR.search(ctx) and not _OUTRO_RECURSO.search(ctx):
            votos.append(((int(dias), True if m.group(2) == "uteis" else False if m.group(2) else None), trecho))
    v, trecho = _maioria(votos)
    return (v[0], v[1], trecho) if v else (None, None, "")


# ----------------------------------------------------------------------------------------------------------------------- a leitura
_BONUS = re.compile(r"\bbonus\b|\bextras?\b|bonificac|pontuacao adicional")


# «Pontuação máxima total (A)», «Subtotal»: é só um pedaço da nota, e sozinho enganaria o peso de cada critério
_BLOCO = re.compile(r"^sub-?total|^(?:pontuacao|nota|total|soma)\b.*(?:\((?:[a-z]|[ivx]+)\)|\b(?:criterio|bloco|eixo|parte|item) (?:[a-z]|[ivx]+|\d)\b)")


def _de_bonus(ls: list[Linha], a: int) -> bool:
    """A tabela de pontos extras: o título vem logo acima do primeiro item, sem outro título de critérios no meio. A frase corrida
    que só cita a pontuação extra não conta."""
    for x in reversed(ls[max(0, a - 9):a]):
        if _BONUS.search(x.norma) and re.match(r"\W*(?:pontuacao|pontos?|bonus|criterios?|tabela|quadro|descricao|identificacao|do ponto|extra)\b", x.norma):
            return True
        if re.search(r"obrigatori|^criterios (?:de|gerais)", x.norma):
            return False
    return False


def _escolhe(ts: list[dict[str, Any]], ls: list[Linha]) -> dict[str, Any] | None:
    """A primeira tabela que se confere bem; os blocos seguidos que só juntos fecham em 100 (ou no total escrito) viram uma só."""
    ts = [t for t in ts if not _de_bonus(ls, t["primeira"]) and not _BONUS.search(_norm(t["itens"][0]["nome"][:60]))]
    for i, t in enumerate(ts):
        junta, soma = list(t["itens"]), t["total"]
        for ant, o in zip(ts[i:], ts[i + 1:], strict=False):
            if t["nota"] < 5 or o["nota"] < 5 or o["inicio"] - ant["fim"] > 60:
                break
            junta, soma = junta + o["itens"], soma + o["total"]
            pedacos = t["bloco"] or o["bloco"] or not _igual(t["total"], o["total"])     # 50 + 50 pode ser uma tabela por categoria
            if soma <= 100.01 and (pedacos and _igual(soma, 100) or any(_igual(soma, x) for x in o["prosa"])):
                return {**t, "itens": junta, "total": round(soma, 2)}
    # sem fechar juntos, os blocos vizinhos de totais diferentes também são pedaços (as categorias de um edital têm o mesmo total)
    for a, b in zip(ts, ts[1:], strict=False):
        if a["nota"] == b["nota"] == 5 and b["inicio"] - a["fim"] <= 60 and not _igual(a["total"], b["total"]):
            a["bloco"] = b["bloco"] = True
    inteiras = [t for t in ts if not t["bloco"]]
    return next((t for t in inteiras if t["nota"] >= 3), max(inteiras, key=lambda t: t["nota"], default=None))


_TABELA_ALHEIA = re.compile(r"\d{1,3}\.\d{3}\b\D+\d|\b\d{3,}\b\D*\b\d{3,}\b|r\$\s?\d")


def _so_criterio(itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sem peso, a lista só vale se é de critérios: a tabela de preços ou de medidas («2.100 3.200») sai inteira, e o cabeçalho grudado sai do nome."""
    if itens and sum(1 for c in itens if c.get("peso") is None and _TABELA_ALHEIA.search(_norm(c["nome"]))) * 3 > len(itens):
        return []
    for c in itens:
        c["nome"] = re.sub(r"^(?:(?:Perguntas?|Pontos|Pontuação|Quesitos?)\s+){1,3}(?=[A-ZÀ-Ú])", "", c["nome"])
    return itens


def ler(paginas: list[tuple[int, str]]) -> dict[str, Any]:
    """O que a pontuação usa, de um documento: os critérios e os pesos, a nota de corte, as vagas, o valor por projeto e o recurso."""
    ls = _linhas(paginas)
    t = _escolhe(_tabelas(ls), ls)
    itens = t["itens"] if t else _sem_peso(ls)
    total, multiplica = (t["total"], t["multiplica"]) if t else (None, False)
    tx = _Texto(ls)
    corte, corte_trecho = _corte(tx, total, multiplica)
    if t and multiplica and (t["nota"] == 2 or corte and corte > t["total"]):
        # os pesos multiplicam a nota: o total em pontos é o escrito que é múltiplo da soma deles, se houver
        total = min((x for x in t["prosa"] if x >= max(corte or 0, t["total"]) and _igual(x % t["total"], 0)), default=None)
    dias, uteis, trecho = _recurso(tx)
    return {"criterios": _so_criterio(itens), "total": total, "corte": corte, "corte_trecho": corte_trecho, "vagas": _vagas(tx), "valor_projeto": _valor(tx),
            "recurso_dias": dias, "recurso_uteis": uteis, "recurso_trecho": trecho}


def _riqueza(r: dict[str, Any]) -> tuple[int, int, int]:
    com_peso = sum(1 for c in r["criterios"] if c["peso"] is not None)
    outros = sum(x is not None for x in (r["corte"], r["vagas"], r["valor_projeto"]["max"], r["recurso_dias"]))
    return com_peso > 0, bool(r["criterios"]), outros


def dos_livros(bib: sqlite3.Connection, ids: list[str]) -> dict[str, dict[str, Any]]:
    """{livro: o que foi lido}, para o painel: lê cada documento que certificou o livro e fica com o melhor; os números que
    faltam nele vêm dos outros documentos do mesmo livro. Sem o leitor de `zstd` (a máquina de desenvolvimento), devolve vazio."""
    try:
        import zstandard
    except ImportError:
        return {}
    dz = zstandard.ZstdDecompressor()
    saida: dict[str, dict[str, Any]] = {}
    lidos: dict[int, dict[str, Any]] = {}
    atuais = "AND situacao <> 'pendente' " if "situacao" in {r[1] for r in bib.execute("PRAGMA table_info(certidao)")} else ""
    for livro in dict.fromkeys(ids):
        # 25/12/2026: o documento que só provou a edição passada (a certidão «pendente») não dá os critérios da atual
        docs = [r[0] for r in bib.execute(f"SELECT DISTINCT documento_id FROM certidao WHERE livro_id = ? AND documento_id IS NOT NULL {atuais}"
                                          "ORDER BY documento_id DESC", (livro,))]
        for d in docs:
            if d not in lidos:
                lidos[d] = ler([(n, dz.decompress(t).decode("utf-8", "replace")) for n, t in
                                bib.execute("SELECT numero, texto_zstd FROM pagina WHERE documento_id = ? ORDER BY numero", (d,)) if t])
        achados = sorted((lidos[d] for d in docs), key=_riqueza, reverse=True)
        if not achados or not any(_riqueza(achados[0])):
            continue
        r = dict(achados[0])
        for o in achados[1:]:
            if r["corte"] is None and o["corte"] is not None and (not r["total"] or o["corte"] <= r["total"]):
                r.update(corte=o["corte"], corte_trecho=o["corte_trecho"])
            if r["vagas"] is None:
                r["vagas"] = o["vagas"]
            if r["valor_projeto"]["max"] is None:
                r["valor_projeto"] = o["valor_projeto"]
            if r["recurso_dias"] is None:
                r.update({k: o[k] for k in ("recurso_dias", "recurso_uteis", "recurso_trecho")})
        saida[livro] = r
    return saida
