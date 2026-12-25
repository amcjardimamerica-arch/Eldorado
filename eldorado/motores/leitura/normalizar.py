"""A normalização: datas, valores, números por extenso e CNPJ, a partir do texto literal.

Formas de data vistas nas 7.612 certidões reais do Eldorado0: 30/10/2026, 30/10/26, 2026-10-30, "30 de outubro de
2026" e datas sem o ano ("até o dia 4 de outubro"), cujo ano é deduzido pela data de referência do documento.
Os números por extenso têm regra própria: o number-parser foi descartado por não aceitar português (medido).
"""
from __future__ import annotations

import re
from datetime import date

from price_parser import Price
from validate_docbr import CNPJ

from ...base.missao.valor import VALOR, valor_inteiro  # noqa: F401 (o valor inteiro é o mesmo em todo o sistema)

MESES = {"janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
         "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
_MES = "|".join(MESES)
DATA = re.compile(rf"\b(?P<d1>\d{{1,2}})/(?P<m1>\d{{1,2}})(?:/(?P<a1>\d{{2,4}})|\s+de\s+(?P<a1b>\d{{4}}))?\b"
                  rf"|\b(?P<dp>\d{{1,2}})\.(?P<mp>\d{{1,2}})\.(?P<ap>\d{{4}})\b"
                  rf"|\b(?P<ai>\d{{4}})-(?P<mi>\d{{2}})-(?P<di>\d{{2}})\b"
                  rf"|\b(?P<dx>\d{{1,2}})º?\s+de\s+(?P<mx>{_MES})(?:\s+de\s+(?P<ax>\d{{4}}))?\b", re.I)
CNPJ_RX = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b")

UNIDADES = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8,
            "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15, "dezesseis": 16,
            "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60,
            "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300,
            "trezentas": 300, "quatrocentos": 400, "quatrocentas": 400, "quinhentos": 500, "quinhentas": 500, "seiscentos": 600,
            "seiscentas": 600, "setecentos": 700, "setecentas": 700, "oitocentos": 800, "oitocentas": 800, "novecentos": 900, "novecentas": 900}
MULTIPLICADORES = {"mil": 1_000, "milhão": 1_000_000, "milhao": 1_000_000, "milhões": 1_000_000, "milhoes": 1_000_000,
                   "bilhão": 1_000_000_000, "bilhao": 1_000_000_000, "bilhões": 1_000_000_000, "bilhoes": 1_000_000_000}
EXTENSO = re.compile(r"\b(?:(?:" + "|".join(sorted(UNIDADES, key=len, reverse=True)) + "|" + "|".join(MULTIPLICADORES) + r")(?:\s+e\s+|\s+|$))+", re.I)


# 24/12/2026 (parecer dos motores): a data sem o ano só passa para o ano seguinte quando fica perto da data do documento («até 15
# de janeiro» na notícia de dezembro). Longe disso, o ano seria inventado («18 de abril» lido em dezembro virava 2027 e o livro
# aparecia aberto): a data fica de fora, e o prazo vai ao Claude no Chrome
VIRADA_DE_ANO_DIAS = 100


def _virada_inventada(referencia: date, mes: int, dia: int) -> bool:
    try:
        ano = _ano(None, referencia, mes, dia)
        return ano > referencia.year and (date(ano, mes, dia) - referencia).days > VIRADA_DE_ANO_DIAS
    except ValueError:
        return False


def _ano(a: str | None, referencia: date, mes: int, dia: int) -> int:
    if a:
        n = int(a)
        return n + 2000 if n < 100 else n
    ano = referencia.year                        # sem ano: o do documento; se ficaria mais de 6 meses para trás, o seguinte
    try:
        if (referencia - date(ano, mes, dia)).days > 183:
            ano += 1
    except ValueError:
        pass
    return ano


def datas(texto: str, referencia: date | None = None, so_com_ano: bool = False) -> list[date]:
    """As datas do texto, sem a posição (`datas_com_posicao`)."""
    return [d for _, d in datas_com_posicao(texto, referencia, so_com_ano)]


def datas_com_posicao(texto: str, referencia: date | None = None, so_com_ano: bool = False) -> list[tuple[int, date]]:
    """(a posição, a data). Todas as datas do texto, na ordem em que aparecem (datas impossíveis são ignoradas).

    14/12/2026 (parecer de certificação, P1 — o ano inventado): a data sem o ano ("até 27 de fevereiro") recebe o ano pela
    data MAIS PRÓXIMA com o ano no próprio texto ("25 de fevereiro a 25 de março de 2021" → 2021; antes virava 2027 e o livro
    girava entre o arquivo e o Farol); sem âncora no texto, pela `referencia` — a data do DOCUMENTO, nunca a de hoje (a notícia
    de 2025 lida em dezembro de 2026 virava prazo de 2027). Sem âncora e sem referência, a data sem ano fica de fora: o ano
    não se inventa. `so_com_ano`: só as datas escritas com o ano (a data do próprio documento)."""
    lidas: list[tuple[int, int, int, int | None]] = []      # (posição, dia, mês, ano ou None)
    termina: dict[int, int] = {}                            # onde acaba cada data, pela posição em que começa
    for m in DATA.finditer(texto):
        g = m.groupdict()
        if g["d1"]:
            d, mes, a = int(g["d1"]), int(g["m1"]), g["a1"] or g["a1b"]     # 29/05 de 2026
        elif g["dp"]:                             # 22.05.2026 (só com o ano completo, para não confundir com valores)
            d, mes, a = int(g["dp"]), int(g["mp"]), g["ap"]
        elif g["ai"]:
            d, mes, a = int(g["di"]), int(g["mi"]), g["ai"]
        else:
            d, mes, a = int(g["dx"]), MESES[g["mx"].lower()], g["ax"]
        ano = None
        if a:
            n = int(a)
            ano = n + 2000 if n < 100 else n
        lidas.append((m.start(), d, mes, ano))
        termina[m.start()] = m.end()
    ancoras = []
    for pos, d, mes, ano in lidas:
        if ano is not None:
            try:
                ancoras.append((pos, date(ano, mes, d)))
            except ValueError:
                continue
    saida = []
    # num período sem o ano («23/03 a 08/04»), a virada inventada de uma ponta derruba a da outra
    virou = referencia is not None and not ancoras and any(_virada_inventada(referencia, mes, d) for _, d, mes, _a in lidas)
    for pos, d, mes, ano in lidas:
        try:
            if ano is None:
                if so_com_ano:
                    continue
                if ancoras:                       # a âncora mais próxima no texto (o empate fica com a seguinte: "X a Y de 2021")
                    apos, ancora = min(ancoras, key=lambda x: (abs(x[0] - pos), x[0] < pos))
                    if apos > pos:                # a data sem ano vem antes da âncora (o início do intervalo): não passa dela
                        ano = ancora.year - 1 if (mes, d) > (ancora.month, ancora.day) else ancora.year
                    else:
                        ano = _ano(None, ancora, mes, d)
                elif referencia is not None:
                    ano = _ano(None, referencia, mes, d)
                    if virou and ano > referencia.year:
                        continue
                else:
                    continue                      # sem âncora e sem a data do documento: não se inventa o ano
            saida.append((pos, date(ano, mes, d)))
        except ValueError:
            continue
    sem_ano = {pos for pos, _, _, ano in lidas if ano is None}
    for i, ((p1, d1), (p2, d2)) in enumerate(zip(saida, saida[1:], strict=False)):
        # 25/12/2026: num período («1º de fevereiro a 31 de outubro»), o começo não passa do fim: cada ponta recebia o seu ano, e o edital
        # lido em dezembro saía aberto até 1º de fevereiro do ano seguinte
        if d1 > d2 and {p1, p2} <= sem_ano and _ATE_O_FIM.fullmatch(texto, termina[p1], p2) and (d1.month, d1.day) != (2, 29):
            saida[i] = (p1, d1.replace(year=d2.year if (d1.month, d1.day) <= (d2.month, d2.day) else d2.year - 1))
    return saida


_ATE_O_FIM = re.compile(r"\s*(?:a|à|ao|até|ate|–|-)\s+(?:o\s+)?(?:dia\s+)?|\s*[–-]\s*", re.I)      # o que liga as duas pontas do período


def extenso(texto: str) -> int | None:
    """'trinta mil' → 30000; 'dois milhões e quinhentos mil' → 2500000. None se não for número por extenso."""
    palavras = re.findall(r"[a-zà-ú]+", texto.lower())
    total, grupo, achou = 0, 0, False
    for p in palavras:
        if p == "e":
            continue
        if p in UNIDADES:
            grupo += UNIDADES[p]
            achou = True
        elif p in MULTIPLICADORES:
            total += max(grupo, 1) * MULTIPLICADORES[p]
            grupo, achou = 0, True
        else:
            return None
    return total + grupo if achou else None


_PALAVRA_NO_FIM = re.compile(r"[^\W\d_]+$")


def valores(texto: str) -> list[float]:
    """Os valores em reais do texto, inclusive 'R$ 1,5 milhão', 'R$ 100 mil' e 'R$ 2,5 mi'."""
    saida = []
    for m in VALOR.finditer(texto):
        bruto = m.group(0)
        escala = (_PALAVRA_NO_FIM.findall(bruto) or [""])[0].lower()
        mult = (1_000 if escala in ("mil", "k") else 1_000_000_000 if escala.startswith("bi") else 1_000_000 if escala.startswith("mi") else 1)
        p = Price.fromstring(_PALAVRA_NO_FIM.sub("", bruto), decimal_separator=",")
        if p.amount is not None:
            saida.append(float(p.amount) * mult)
    ocupados = [m.span() for m in VALOR.finditer(texto)]
    inicio = "|".join(sorted((u for u in UNIDADES if u != "zero"), key=len, reverse=True))
    for m in re.finditer(rf"\b((?:{inicio})(?:\s+(?:e\s+)?[a-zà-ú]+){{0,8}}?)\s+(?:de\s+)?reais\b", texto, re.I):
        if any(a < m.end() and m.start() < b for a, b in ocupados):
            continue                                      # já lido como valor em reais
        n = extenso(m.group(1))
        if n:
            saida.append(float(n))
    return saida


def cnpjs(texto: str) -> list[str]:
    """Os CNPJ válidos (pelos dígitos verificadores), só com números."""
    v = CNPJ()
    return [re.sub(r"\D", "", c) for c in CNPJ_RX.findall(texto) if v.validate(re.sub(r"\D", "", c))]
