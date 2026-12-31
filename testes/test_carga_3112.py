"""31/12/2026 (o teste de carga): o que pesa mais que o acervo quando ele cresce."""
from __future__ import annotations

import sqlite3

from eldorado.banco.biblioteca import esquema


def test_descartar_documento_nao_le_a_biblioteca_inteira(tmp_path):
    """O índice pelo documento: sem ele, cada documento descartado lia todas as certidões e todos os achados, duas vezes."""
    c = esquema.abrir(tmp_path / "biblioteca.db")
    for tabela in ("certidao", "achado"):
        plano = " ".join(r[3] for r in c.execute(f"EXPLAIN QUERY PLAN SELECT 1 FROM {tabela} WHERE documento_id = 1"))
        assert f"{tabela}_documento" in plano, plano


def test_o_banco_da_versao_anterior_ganha_os_indices(tmp_path):
    p = tmp_path / "biblioteca.db"
    c = esquema.abrir(p)
    for i in ("certidao_documento", "achado_documento", "uniao_unido"):
        c.execute(f"DROP INDEX {i}")
    c.execute("PRAGMA user_version = 20")
    c.commit()
    c.close()
    esquema.abrir(p).close()
    nomes = {r[0] for r in sqlite3.connect(p).execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert {"certidao_documento", "achado_documento", "uniao_unido"} <= nomes
