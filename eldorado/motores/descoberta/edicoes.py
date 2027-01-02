"""O caderno de edições de um diário numerado (02/01/2027, item 6 do parecer dos motores): a última edição vista e os números que faltam ler.

O diário numera as edições em sequência: um salto no número é uma edição que saiu e não foi lida (o motor parado, a lista do dia que respondeu
vazia e se encheu depois, mais edições num dia do que o motor olha). A peça só faz a conta; quem pede os endereços é a fila da fonte
(motor._cadeia), e quem lembra é o Cérebro, por evento (estado.abrir_caderno). Nenhum endereço é inventado: o do número pulado vem da lista do
próprio site ou é a lista de um dia, na forma já configurada.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from typing import Any, Callable, Iterable

from .cadeia import Elo, _itens_html, _itens_json

SALTO = 60                 # mais números que isso de uma vez: a numeração mudou, não são edições perdidas
VEZES = 3                  # em quantos dias o site precisa responder sem o número para ele ser dado por inexistente
DIAS = 45                  # o que já não tem inscrição a abrir (o mesmo da fila do que não abriu)


@dataclass
class Edicao:
    numero: int
    data: date | None
    item: dict[str, Any]


def da_lista(conteudo: bytes, base: str, elo: Elo, campos: dict[str, str], para_data: Callable[[Any], date | None] | None = None) -> list[Edicao]:
    """Todas as edições que a lista mostra, também as que passam do limite de leitura do elo."""
    if para_data is None:
        from ..canal.motor import _para_data as para_data
    tudo = replace(elo, campos={**elo.campos, **{f"_{k}": v for k, v in campos.items()}}, limite=20000)
    saida = []
    for x in _itens_json(conteudo, tudo) if elo.formato == "json" else _itens_html(conteudo, base, tudo):
        if str(x.get("_numero") or "").isdigit():
            saida.append(Edicao(int(x["_numero"]), para_data(x.get("_data")), {k: x[k] for k in elo.campos}))
    return saida


def _dia(t: str | None) -> date | None:
    return date.fromisoformat(t) if t else None


def anotar(caderno: dict[str, Any], vistas: Iterable[Edicao], hoje: date) -> str | None:
    """Os números novos entram no caderno: o maior é a última edição, e os que faltam até ele passam a ser cobrados. Devolve o aviso, se houver."""
    vistas = sorted(vistas, key=lambda e: (e.data or date.min, e.numero))
    faltam = caderno.setdefault("faltam", {})
    if not vistas:
        return None
    ultima, em, nova = caderno.get("ultima"), _dia(caderno.get("em")), vistas[-1]
    if nova.numero < (ultima or 0) and not (nova.data and em and nova.data > em):
        return None                                                  # a lista mostra uma edição mais antiga que a última vista
    aviso = None
    if ultima is not None and nova.numero - ultima > SALTO:
        aviso = f"a numeração pulou da edição {ultima} para a {nova.numero}: os números do meio não são cobrados"
    elif ultima is not None:
        datas = {ultima: em, **{e.numero: e.data for e in vistas}}
        for n in range(ultima + 1, nova.numero):
            if n not in datas:
                antes, depois = max(x for x in datas if x < n), min(x for x in datas if x > n)
                de, ate = datas[antes], datas[depois]
            else:
                de = ate = datas[n]
            faltam.setdefault(str(n), {"de": de.isoformat() if de else None, "ate": ate.isoformat() if ate else None,
                                       "desde": hoje.isoformat(), "vezes": 0})
    if nova.numero != ultima:
        caderno.update(ultima=nova.numero, em=nova.data.isoformat() if nova.data else None)
    return aviso


def conferir(caderno: dict[str, Any], hoje: date, lida: Callable[[int], bool | None]) -> list[str]:
    """Depois da leitura. lida(n): True se a edição abriu; False se o site respondeu e ela não está lá; None se ainda não se sabe."""
    linhas, faltam = [], caderno.get("faltam", {})
    for n, x in list(faltam.items()):
        r = lida(int(n))
        if r is False and x.get("vez") != hoje.isoformat():
            x.update(vezes=x["vezes"] + 1, vez=hoje.isoformat())
        if r or x["vezes"] >= VEZES or (hoje - date.fromisoformat(x["desde"])).days > DIAS:
            del faltam[n]
            if not r:
                linhas.append(f"a edição {n} deixa de ser cobrada: " + (f"o site respondeu {VEZES} dias sem ela" if x["vezes"] >= VEZES
                                                                        else f"{DIAS} dias sem abrir"))
    if faltam:
        nomes, dias = list(faltam), [d for x in faltam.values() for d in (x["de"], x["ate"]) if d]
        quais = nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
        quando = " (de {:%d/%m} a {:%d/%m})".format(_dia(min(dias)), _dia(max(dias))) if dias else ""
        linhas.append(f"edições que falta ler: {quais}{quando}")
    return linhas
