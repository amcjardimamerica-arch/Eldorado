"""Os motores de cada livro e as pesquisas já feitas (comum ao encaminhamento e à vigilância dos sites originais; antes,
os dois se importavam um ao outro: o parecer do conselho, item 6)."""
from __future__ import annotations

import sqlite3
from functools import lru_cache


@lru_cache(maxsize=1)
def _apelidos() -> dict[str, str]:
    """22/12/2026: uma leitura das 59 configurações por processo — era uma por livro (13 s a cada 200 livros)."""
    from .pontuacao_motores import apelidos_leves  # 09/11/2026: sem importar o motor genérico (a publicação do painel não o tem)
    return apelidos_leves()


def motores_do_livro(con: sqlite3.Connection, livro: str) -> list[str]:
    """Os motores que trouxeram o livro, pelo nome de hoje (o nome anterior aponta para o motor que o reúne)."""
    ap = _apelidos()
    nomes = [ap.get(r[0], r[0]) for r in con.execute("SELECT DISTINCT motor FROM achado WHERE livro_id=? AND motor NOT IN ('interceptador', 'espiao') "
                                                     "ORDER BY motor", (livro,))]
    return list(dict.fromkeys(nomes))


def ja_pesquisado(con: sqlite3.Connection, livro: str, motor: str) -> bool:
    """O motor já procurou o que falta a este livro? 25/12/2026: a procura da edição passada não conta para a que abriu depois."""
    from ..cartorio.edicao import abertura
    ultima = con.execute("SELECT MAX(COALESCE(em, '')) FROM tentativa WHERE livro_id=? AND fase='preparacao' AND ferramenta=?",
                         (livro, f"motor {motor}")).fetchone()[0]
    return ultima is not None and ultima >= abertura(con, livro)
