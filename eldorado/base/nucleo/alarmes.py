"""Nenhum erro é engolido: todo erro vira um evento de alarme, e o erro continua subindo.

Lições do Eldorado0: o painel ficou congelado por quatro horas por um erro silenciado (27/09) e o Interceptador
ficou parado por cinco dias sem que ninguém visse (17/10 a 22/10).
"""
from __future__ import annotations

import sqlite3
import traceback
from contextlib import contextmanager
from typing import Iterable, Iterator

from loguru import logger

from .correcoes import identidade_do_alarme
from .eventos import Diario, Evento, agora

GRAVIDADES = ("baixa", "media", "alta", "critica")


def fechar(diario, modulo: str, con: sqlite3.Connection, numeros: Iterable[int], quando: str | None = None) -> int:
    """Fecha os alarmes pela assinatura (R62): o número da linha só vale no banco em que foi lido."""
    n = 0
    for numero in list(numeros):
        diario.emitir("alarme.fechado", modulo, {**identidade_do_alarme(con, numero), "fechado_em": quando or agora()})
        n += 1
    return n


class Alarmes:
    def __init__(self, diario: Diario):
        self.diario = diario

    def abrir(self, gravidade: str, modulo: str, mensagem: str, rastro: str | None = None) -> Evento:
        if gravidade not in GRAVIDADES:
            raise ValueError(f"gravidade desconhecida: {gravidade}")
        logger.bind(modulo=modulo).log("CRITICAL" if gravidade == "critica" else "ERROR", mensagem)
        return self.diario.emitir("alarme.aberto", modulo, {
            "gravidade": gravidade, "modulo": modulo, "mensagem": mensagem[:2000],
            "rastro": (rastro or "")[-8000:] or None, "aberto_em": agora()})

    @contextmanager
    def vigiar(self, modulo: str, gravidade: str = "alta") -> Iterator[None]:
        """Envolve um trabalho: se der erro, abre o alarme com o rastro e deixa o erro subir."""
        try:
            yield
        except Exception as e:
            self.abrir(gravidade, modulo, f"{type(e).__name__}: {e}", traceback.format_exc())
            raise
