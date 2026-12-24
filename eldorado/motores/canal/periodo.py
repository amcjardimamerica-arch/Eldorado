"""O período de inscrição lido na página, antes de criar o livro (R70, titular, 24/12/2026).

Metade do que o Governo de Goiás trazia e mais da metade do Governo Federal já chegava encerrado: o motor criava o livro e só
depois o Cartório lia o prazo. Aqui a pergunta é uma só, e na dúvida a página entra: todas as datas de inscrição do texto já
passaram, e nada nele fala em prorrogação, reabertura ou inscrição contínua?
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date

INSCRICAO = re.compile(r"inscri[cç]|submiss|envio d[ae]s? propost|entrega d[ae]s? propost|recebimento d[ae]s? propost|prazo final|data limite")
ABERTO_SEM_FIM = re.compile(r"fluxo cont[ií]nuo|inscri[cç][oõ]es (?:permanentes|cont[ií]nuas)|cadastro permanente|a qualquer tempo|"
                            r"prazo indeterminado|enquanto (?:durar|houver)|at[eé] (?:o )?esgotamento|reabr")
DEPOIS = 220          # até onde a data ainda é da frase da inscrição


def _baixo(t: str) -> str:
    return unicodedata.normalize("NFC", t or "").lower()


def inscricao_vencida(texto: str, publicado: date | None, hoje: date) -> date | None:
    """O último dia da inscrição, se TODAS as datas de inscrição do texto já passaram; None se há prazo aberto, se o texto é de
    fluxo contínuo ou se nenhuma data de fim se lê (a data que só diz quando começou não encerra nada)."""
    from ...base.cartorio import janela
    t = re.sub(r"\s+", " ", _baixo(texto))[:200000]
    if ABERTO_SEM_FIM.search(t):
        return None
    fins: list[date] = []
    for m in INSCRICAO.finditer(t):
        lido = janela.ler(t[m.start():m.end() + DEPOIS], publicado)
        if lido["reabre"]:
            return None
        if lido["fim"]:
            fins.append(lido["fim"])
        elif lido["comecos"]:
            return None                       # sabe-se só quando abriu: o Cartório confere
    if not fins or max(fins) >= hoje:
        return None
    # uma data futura em qualquer lugar do texto (o cronograma de uma prorrogação escrito de outro jeito) deixa a página entrar
    from ..leitura import normalizar as N
    if any(d >= hoje for _, d in N.datas_com_posicao(t, publicado or max(fins))):
        return None
    return max(fins)
