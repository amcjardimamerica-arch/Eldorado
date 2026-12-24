"""A rede neural vigia os sites ORIGINAIS dos livros (titular, 23/10/2026): com o histórico do livro, ele tem um site de
divulgação e um site original (a origem confirmada). A rede percorre os SITES dos livros com origem confirmada (primeiro o
nunca visitado, depois o visitado há mais tempo; no empate, o dos arquivados, que esperam a próxima edição) e pede a um
motor o mapa do site; o motor entrega as URLs novas que têm a ver com o livro, e elas entram pela Pertinência e pelo Cartório
(no livro arquivado, é a nova oportunidade, que volta pela recepção).
"""
from __future__ import annotations

import re
import sqlite3
import time
from typing import Any

NUMERO = re.compile(r"n[º°o.]*\s*0*(\d{1,4})\s*[/_-]\s*(20\d\d)", re.I)
ORDEM_DAS_FASES = ("arquivo", "preparacao", "analise externa", "validacao", "farol", "certificacao")


def livros_com_origem(con: sqlite3.Connection, limite: int = 200) -> list[dict[str, Any]]:
    con.row_factory = sqlite3.Row
    linhas = con.execute("SELECT l.id, l.titulo, l.orgao, l.link_oficial, p.fase FROM livro l JOIN livro_dados d ON d.livro_id = l.id "
                         "JOIN passaporte p ON p.livro_id = l.id WHERE d.origem = 'confirmado' AND l.link_oficial IS NOT NULL "
                         "AND l.situacao NOT IN ('excluido', 'unido')").fetchall()
    livros = []
    for r in sorted(linhas, key=lambda r: (ORDEM_DAS_FASES.index(r["fase"]) if r["fase"] in ORDEM_DAS_FASES else 9, r["id"]))[:limite]:
        m = NUMERO.search(r["titulo"] or "")
        livros.append({"id": r["id"], "titulo": r["titulo"], "orgao": r["orgao"], "link_oficial": r["link_oficial"], "fase": r["fase"],
                       "numero": f"{int(m.group(1))}/{m.group(2)}" if m else None})
    return livros


INTERVALO_DIAS = 7          # cada domínio, uma vez por semana (vinte vezes por mês não acha mais; nunca, perde a próxima edição)
LIMITE_DOMINIO_S = 60.0     # um site lento não come a passagem inteira: o que faltou fica para a semana seguinte
RESERVA = ("fundacoes-nacionais", "novo-internacional")   # quem lê o site do livro que só os pilotos trouxeram: o do Brasil, o de fora

# o endereço hospedado em serviço de terceiros não tem mapa do financiador (o drive.google.com era visitado toda semana);
# 24/12/2026: nem o depósito de arquivos, onde o Claude acha o PDF do edital
HOSPEDEIROS = re.compile(r"(?:^|\.)(?:google|forms|goo|gle|bit|instagram|facebook|youtube|linkedin|whatsapp|dropbox|sharepoint|typeform|jotform|"
                         r"amazonaws|cloudfront|cloudinary|oraclecloud)\.\w+$")


def dominio(link: str) -> str:
    return link.split("//", 1)[-1].split("/", 1)[0].lower()


def visitas(registro) -> dict[str, dict[str, str]]:
    """{domínio: {motor: a última visita}}, do Cérebro (qualquer motor lê a mesma tabela)."""
    out: dict[str, dict[str, str]] = {}
    for mid in registro.ids():
        con = getattr(getattr(registro.obter(mid), "estado", None), "con", None)
        if con is None:
            continue
        try:
            for motor, dom, em in con.execute("SELECT motor, dominio, verificado_em FROM motor_mapa_dominio"):
                out.setdefault(dom.lower(), {})[motor] = em
        except sqlite3.Error:
            pass
        return out
    return out


def fila(con: sqlite3.Connection, registro, agora_iso: str | None = None) -> tuple[list[tuple[str, str, dict[str, Any]]], dict[str, int]]:
    """22/12/2026 (auditoria): a fila POR SITE, não por livro. Antes: 200 livros em ordem de id e um motor obrigatório — em 14
    dias só 66 dos 336 sites oficiais foram abertos, 213 nunca, e 183 nunca seriam (os livros que só os pilotos trouxeram não
    têm motor). Agora cada site entra uma vez; primeiro o nunca visitado, depois o visitado há mais tempo; o visitado na
    semana não entra. Volta [(domínio, motor, livro)] e a conta."""
    from datetime import datetime, timedelta, timezone

    from .livros_motores import motores_do_livro
    corte = (datetime.fromisoformat(agora_iso) if agora_iso else datetime.now(timezone.utc)) - timedelta(days=INTERVALO_DIAS)
    capaz = {m for m in registro.ids() if hasattr(registro.obter(m), "vigiar_original")}
    feitas, por_site = visitas(registro), {}
    for lv in livros_com_origem(con, limite=100_000):
        dom = dominio(lv["link_oficial"])
        if dom and not HOSPEDEIROS.search(dom):
            por_site.setdefault(dom, lv)                                     # o primeiro livro do site, na ordem das fases
    conta = {"sites": len(por_site), "em_dia": 0, "sem_motor": 0}
    devidos = []
    for dom, lv in por_site.items():
        antes = feitas.get(dom, {})
        ultima = max(antes.values(), default="")
        if ultima and datetime.fromisoformat(ultima) > corte:
            conta["em_dia"] += 1
            continue
        reserva = RESERVA[0] if dom.endswith(".br") else RESERVA[1]
        # o motor que já conhece o site (guarda o que viu dele); senão o do livro; senão o de reserva
        candidatos = sorted(antes, key=lambda m: antes[m], reverse=True) + motores_do_livro(con, lv["id"]) + [reserva]
        motor = next((m for m in candidatos if m in capaz), None)
        if motor is None:
            conta["sem_motor"] += 1
            continue
        devidos.append((ultima, dom, motor, lv))
    devidos.sort(key=lambda x: (x[0], ORDEM_DAS_FASES.index(x[3]["fase"]) if x[3]["fase"] in ORDEM_DAS_FASES else 9, x[1]))
    conta["devidos"] = len(devidos)
    return [(d, m, lv) for _, d, m, lv in devidos], conta


def vigiar(con: sqlite3.Connection, registro, orcamento_s: float = 120, diario=None) -> tuple[list, dict[str, int]]:
    """Os mapas dos sites originais, um site por vez, até o orçamento de tempo do batimento."""
    inicio, achados = time.monotonic(), []
    if orcamento_s <= 0:
        return [], {"livros": 0, "novidades": 0, "sem_motor": 0}
    a_fazer, conta = fila(con, registro)
    conta |= {"livros": 0, "novidades": 0, "falhas": 0}
    for dom, mid, lv in a_fazer:
        resta = orcamento_s - (time.monotonic() - inicio)
        if resta <= 5:
            break
        conta["livros"] += 1
        motor = registro.obter(mid)
        if diario is not None and hasattr(motor, "estado"):          # o que o motor aprende vai ao Cérebro pelo diário
            motor.estado.diario = diario
        try:
            novos = motor.vigiar_original(lv, limite_s=min(LIMITE_DOMINIO_S, resta))
        except Exception as e:  # noqa: BLE001 — um site com defeito não derruba a vigília dos outros
            conta["falhas"] += 1
            print(f"  originais — {dom}: {type(e).__name__}: {str(e)[:120]}", flush=True)
            continue
        conta["novidades"] += len(novos)
        achados += novos
    return achados, conta
