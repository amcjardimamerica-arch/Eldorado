"""O valor em reais como está escrito no texto, sem nenhuma biblioteca de leitura: a tela e o cartório também o usam, e a
publicação do painel instala só o básico (24/12/2026)."""
from __future__ import annotations

import re

# 27/12/2026: a notícia abrevia («R$ 14,9 mi», «R$ 1,4 bi», «R$ 29,5M»), e o valor ficava sem a escala: R$ 14,9
_ESCALA = r"(?:\s*(?:milh(?:ões|oes|ão|ao)|bilh(?:ões|oes|ão|ao)|mil|mi|bi)\b|(?<=\d)(?-i:M)\b)?"
VALOR = re.compile(r"R\$\s*\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?" + _ESCALA + r"|R\$\s*\d+(?:,\d{1,2})?" + _ESCALA, re.I)


def multiplicador(texto: str | None) -> int:
    """A escala escrita no valor: mil, milhões (mi, M) ou bilhões (bi)."""
    t = texto or ""
    if re.search(r"(?i)(?<![a-z])bi(?:lh\w+)?\b", t):
        return 1_000_000_000
    if re.search(r"(?i)(?<![a-z])mi(?:lh\w+)?\b", t) or re.search(r"\dM\b", t):
        return 1_000_000
    return 1_000 if re.search(r"(?i)(?<![a-z])mil\b", t) else 1


def valor_inteiro(valor: str | None, trecho: str | None) -> str:
    """O valor como está escrito no trecho, inteiro (24/12/2026, R69): a leitura antiga cortava «R$ 30 milhões» em «R$ 30 mil»
    e «R$ 3,2 milhões» em «R$ 3». Devolve o próprio valor quando o trecho não diz mais nada."""
    v = (valor or "").strip()
    pos = (trecho or "").find(v) if re.fullmatch(r"R\$.{1,30}", v, re.I) else -1
    m = VALOR.match(trecho, pos) if pos >= 0 else None
    return m.group(0).strip() if m and len(m.group(0).strip()) > len(v) else v
