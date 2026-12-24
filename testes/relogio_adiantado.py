"""O calendário adiantado dos testes (24/12/2026): a Qualidade roda, uma vez por semana, a bateria inteira 45 dias à frente. O cenário
com data fixa que vai vencer quebra aqui, no ensaio, e não no portão da produção (um edital de ensaio de 30/11/2026 quebrou uma trava em
01/12, e ninguém viu). Só o conftest importa este módulo, e só com ELDORADO_DIAS_A_FRENTE."""
import os
import sqlite3
import time
from datetime import datetime, timezone

import time_machine

A_FRENTE = 86400 * int(os.environ["ELDORADO_DIAS_A_FRENTE"])
time_machine.travel(time.time() + A_FRENTE, tick=True).start()

# a data dos arquivos e a do banco são as do sistema operacional, fora do alcance da biblioteca: andam junto
_stat, _utime, _connect = os.stat, os.utime, sqlite3.connect
_puro = _connect(":memory:", check_same_thread=False)


def _stat_adiantado(*a, **k):
    r = _stat(*a, **k)
    extra = {n: getattr(r, n) for n in ("st_blksize", "st_blocks", "st_rdev")}
    for n in ("st_atime", "st_mtime", "st_ctime"):
        extra |= {n: getattr(r, n) + A_FRENTE, f"{n}_ns": getattr(r, f"{n}_ns") + A_FRENTE * 10**9}
    return os.stat_result([*r[:7], *(int(x) + A_FRENTE for x in r[7:10])], extra)


def _data_do_banco(*a):
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    return _puro.execute(f"SELECT date({', '.join('?' * len(a))})", [agora if x == "now" else x for x in a]).fetchone()[0]


def _conectar(*a, **k):
    con = _connect(*a, **k)
    con.create_function("date", -1, _data_do_banco)
    return con


os.stat = _stat_adiantado
os.utime = lambda p, times=None, **k: _utime(p, times and tuple(x - A_FRENTE for x in times), **k)
sqlite3.connect = _conectar
