"""A janela da inscrição: qual data do texto é o COMEÇO, qual é o FIM e quando a duração dá o fim (titular, 24/12/2026).

O defeito medido no parecer dos motores: a única data do texto virava o fim do prazo, mesmo quando era a da publicação ou a do
início. «Fluxo contínuo desde 2026-04-22» (Semad 13/2026) e «durante 12 meses a partir da publicação (27/08/2026)» (SEDS
001/2026) saíam «encerrada», e o edital aberto ia para o arquivo. A regra agora:

  1. a data anunciada por «a partir de», «desde», «publicado em», «abertura» ou «reabre em» é começo, nunca fim;
  2. com a duração no texto («por 12 meses», «durante 1 ano»), o fim é o começo mais a duração;
  3. sem fim e sem duração: contínuo é aberto sem data; o resto fica «sem prazo» (o Claude no Chrome confirma), nunca «encerrada»;
  4. «fecha em X e reabre em Y»: entre as duas datas o programa continua, com a reabertura como começo.

Só lê texto; não grava nada.
"""
from __future__ import annotations

import calendar
import re
from datetime import date, timedelta

from ...motores.leitura import normalizar as N

# o que vem logo antes da data e a torna começo (até a data só cabem ligações curtas: «publicação no DOU (», «dia», «PNCP»)
_LIGA = r"(?:\s*(?:o|a|em|no|na|de|do|da|dia|data|dou|doe|dom|bae|pncp|edital|até|às?|\d{1,2}h\d{0,2})\b\.?|\s*[(,:;–-])*\s*$"
COMECO = re.compile(r"(?i)(?:a partir d[eoa]s?|desde|publica(?:d[oa]|ç[aã]o|cao)|lan[çc]ad[oa]|abertas? (?:em|a partir)|"
                    r"in[íi]cio|come[çc]a(?:m|ndo)?|iniciad[oa]s?|in[íi]cia(?:m|-se)?)" + _LIGA)
REABRE = re.compile(r"(?i)reabr(?:e|em|ir[áa]|ir[ãa]o|e-se|indo)" + _LIGA)
# «a partir de X até Y», «X a Y»: o Y não é começo ainda que o texto antes dele fale em publicação
FIM = re.compile(r"(?i)(?:até|at[eé] o|encerra\w*|termina\w*|fecha\w*|limite|prazo final|vence\w*|prorrogad\w*)" + _LIGA)
DURACAO = re.compile(r"(?i)\b(?:por|durante|pelo prazo de|vig[êe]ncia (?:m[áa]xima )?(?:de|por)|prazo (?:m[áa]ximo )?de|v[áa]lid[oa] por|at[ée])\s+"
                     r"(?:a vig[êe]ncia (?:m[áa]xima )?de\s+)?(?:mais\s+)?(\d{1,3}|um|uma|dois|duas|tr[êe]s|seis|doze|vinte e quatro)\s*(?:\([^)]{2,25}\)\s*)?"
                     r"(meses|m[êe]s|anos?|dias)\b(?:\s+(?!de anteced))?")
_POR_EXTENSO = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "tres": 3, "seis": 6, "doze": 12, "vinte e quatro": 24}
# «de 27/08/2026 por 12 meses»: a duração logo depois da data faz dela o começo
SEGUE_DURACAO = re.compile(r"(?i)\s*[,(]?\s*(?:por|durante|com vig[êe]ncia de)\s+(?:mais\s+)?(?:\d|um|dois|duas|tr[êe]s|seis|doze)")
# 31/12/2026: «Anual 01/02 a 31/10 (2026 encerrado; próxima 01/02/2027)», a Lei Rouanet: a data da próxima janela virava o último dia, e o programa
# fecharia no dia em que abre. Só no que se repete todo ano: a «próxima» de uma chamada encerrada não a reabre
PROXIMA = re.compile(r"(?i)pr[óo]xim[oa](?: (?:janela|abertura|per[íi]odo|edi[çc][ãa]o))?" + _LIGA)
ANUAL = re.compile(r"(?i)\banua(?:l|is|lmente)\b|(?:de|a|em) cada ano\b|todos? (?:os )?anos?\b")
CICLO = re.compile(r"(?i)(?:de|a|em) cada (?:m[êe]s|bimestre|trimestre|semestre|ano)\b|todo m[êe]s\b|todos os meses|mensalmente")
SEM_CHAMADA = re.compile(r"(?i)\bsem (?:chamadas?|edital|editais|sele[çc][ãa]o|inscri[çc][õo]es) abert[oa]s?\b")


def somar_meses(d: date, meses: int) -> date:
    a, m = divmod(d.month - 1 + meses, 12)
    return date(d.year + a, m + 1, min(d.day, calendar.monthrange(d.year + a, m + 1)[1]))


def _duracao(texto: str) -> tuple[int, str] | None:
    m = DURACAO.search(texto)
    if not m:
        return None
    n = m.group(1).lower()
    return (int(n) if n.isdigit() else _POR_EXTENSO[n]), m.group(2).lower()


def _mais(d: date, dur: tuple[int, str]) -> date:
    n, u = dur
    if u.startswith("dia"):
        return d + timedelta(days=n)
    return somar_meses(d, n * 12 if u.startswith("ano") else n)


def ler(texto: str, referencia: date | None) -> dict:
    """{'comecos': [...], 'fins': [...], 'reabre': data ou None, 'fim': data ou None, 'inicio': data ou None}.

    `fins` são as datas que o texto não anuncia como começo; `fim` é a maior delas ou o começo mais a duração."""
    comecos: list[date] = []
    fins: list[date] = []
    reabre: date | None = None
    for m in N.DATA.finditer(texto):
        antes = texto[max(0, m.start() - 48):m.start()]
        # a data é lida dentro do texto inteiro (o ano pela âncora), e casada pela posição
        d = _na_posicao(texto, m.start(), referencia)
        if d is None:
            continue
        if REABRE.search(antes) or (PROXIMA.search(antes) and ANUAL.search(texto)):
            reabre = d
        elif (COMECO.search(antes) or SEGUE_DURACAO.match(texto, m.end())) and not FIM.search(antes):
            comecos.append(d)
        else:
            fins.append(d)
    fim = max(fins) if fins else None
    dur = _duracao(texto)
    if fim is None and comecos and dur:
        fim = _mais(min(comecos), dur)
    todas = comecos + fins
    inicio = min(todas) if len(todas) > 1 or (comecos and not fins) else None
    return {"comecos": comecos, "fins": fins, "reabre": reabre, "fim": fim, "inicio": inicio}


def _na_posicao(texto: str, pos: int, referencia: date | None) -> date | None:
    for p, d in N.datas_com_posicao(texto, referencia):
        if p == pos:
            return d
    return None
