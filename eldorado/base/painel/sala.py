"""A sala de controle (o plano: base/painel/sala.py): cada mostrador ligado ao dado MEDIDO pelo sistema (titular,
24/10/2026: nenhum mostrador zerado por falta de ligação). Os 39 instrumentos das 9 etapas, o caminho do dado, os
compartimentos, as contagens, o índice de saúde, os alarmes abertos, os fluxos automáticos, a linha do tempo e o
histórico, calculados da Biblioteca, do Cérebro, do mapa dos arquivos e dos fluxos do GitHub. O que o sistema ainda
não mede fica cinza, dizendo isso (nunca um zero inventado).
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ETAPAS = {
    "regencia": ["rg_regencia", "pa_passagem", "pa_falhas", "al_abertos", "ma_cobertura", "ma_esgotados", "dg_finalidade", "ma_memoria_etapa"],
    "coleta": ["mo_saude", "mo_sinais", "mo_cadencia", "mo_retentativa", "mo_fora_da_fila", "es_coleta"],   # R56: sem mo_pendentes_local
    "certificacao": ["ca_12", "es_esteira_parada", "es_parcial"],
    "investigacao": ["pi_interceptador", "pi_espiao", "pi_piloto", "pi_missoes", "pi_vagas"],
    # 04/11/2026 (titular): a verificação externa e o expurgo são da etapa 5 (antes acendiam também as etapas 3 e 4)
    "externa": ["ve_para_o_chrome", "de_decisoes", "es_expurgo", "ve_bloqueadas", "ve_importado", "al_externa"],
    "repositorio": ["bd_integridade", "bd_copia", "bd_recusados", "ab_link_oficial", "es_banco_unico", "hi_crescimento"],
    "biblioteca": ["hi_uso", "es_orfaos"],
    # 09/11/2026 (titular): «O Comandante contra a ordem fixa» no lugar da idade do modelo
    "aprendizado": ["rn_auc", "rn_precisao", "rn_revocacao", "rn_brier", "cm_comparacao", "rn_treino", "cm_decisoes", "rn_acerto_50", "rn_rotulos"],
    "farol": ["fa_entrega", "fa_incompletas", "fa_ferramentas"],   # R140 (01/01/2027): só falhas; o prazo perto saiu
}
ORDEM = {"vermelho": 0, "amarelo": 1, "cinza": 2, "verde": 3}

# 17/11/2026 (titular, R59 — C-22): OPERAÇÃO é a condição do sistema funcionando; FALHA é o impedimento. Fila e dado parado à
# espera do Claude no Chrome ou da titular são indicadores de operação: aparecem na Sala com cor própria e pedem só o ciente;
# não pintam a etapa, não contam contra a Regência nem descontam do índice de saúde. Amarelo e vermelho ficam só para falha.
# 24/12/2026: o último veredito e os lotes sem retorno medem a mesma espera (o veredito recusado ou fora do formato abre alarme)
OPERACAO = {"ve_para_o_chrome", "de_decisoes", "es_expurgo", "ab_link_oficial", "ve_importado", "ve_bloqueadas"}


def efetivo(x: dict) -> str:
    """A cor que conta para a etapa, a Regência e o índice: o instrumento de operação fora da faixa conta como verde."""
    return "verde" if x.get("classe") == "operacao" and x.get("estado") in ("amarelo", "vermelho") else x.get("estado", "cinza")


# R140: a folga entre a validação e o site (o painel sai a cada 15 min; a gravação e a remontagem levam mais), e a idade do site no ar
TOLERA_ENTREGA_H, VELHO_H, CADA_INTEGRIDADE_H = 3, (2, 6), 6
_INTEGRIDADE: dict[str, tuple[float, dict[str, Any]]] = {}


def _bancos(bib: sqlite3.Connection, cer: sqlite3.Connection) -> list[dict[str, Any]]:
    """R140: a conferência do próprio SQLite nos dois bancos (páginas, tabelas e índices). Leva segundos: a mesma resposta vale por 6 h."""
    r = []
    for nome, con in (("Biblioteca", bib), ("Cérebro", cer)):
        arq = next((x[2] for x in con.execute("PRAGMA database_list") if x[1] == "main"), "") or ""
        antes = _INTEGRIDADE.get(arq) if arq else None
        if antes and time.monotonic() - antes[0] < CADA_INTEGRIDADE_H * 3600 and antes[1]["estado"] == "verde":
            r.append(antes[1])
            continue
        try:
            achado = [str(x[0]) for x in con.execute("PRAGMA integrity_check(5)")]
        except sqlite3.OperationalError as e:
            if (getattr(e, "sqlite_errorcode", 0) & 0xFF) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):      # ocupado não é defeito
                r.append({"nome": nome, "estado": "cinza", "motivo": "o banco estava ocupado; a próxima leitura confere"})
                continue
            achado = [f"{type(e).__name__}: {e}"]
        except sqlite3.DatabaseError as e:
            achado = [f"{type(e).__name__}: {e}"]
        ok = achado == ["ok"]
        x = {"nome": nome, "estado": "verde" if ok else "vermelho", "motivo": "íntegro" if ok else "; ".join(achado)[:240]}
        if arq:
            _INTEGRIDADE[arq] = (time.monotonic(), x)
        r.append(x)
    return r


def _causa(mensagem: str | None) -> str:
    """A causa de um alarme: a mensagem sem os números que variam de uma repetição para outra."""
    import re as _re
    return _re.sub(r"\d+", "#", str(mensagem or ""))[:90]   # troca os números ANTES de cortar («1%» e «17%»: a mesma causa)


def _idade_h(quando: str | None, agora: datetime) -> float | None:
    if not quando:
        return None
    try:
        q = datetime.fromisoformat(str(quando).replace("Z", "+00:00"))
    except ValueError:
        q = datetime.fromisoformat(str(quando)[:10]).replace(tzinfo=timezone.utc)
    if q.tzinfo is None:
        q = q.replace(tzinfo=timezone.utc)
    return round((agora - q).total_seconds() / 3600, 1)


# 02/11/2026 (titular): o expurgo e a pesquisa pelo Claude no Chrome só alertam acima de 50 itens ou quando o pendente
# mais antigo passa de 168 horas (1 semana)
LIMITE_CLAUDE_ITENS, LIMITE_CLAUDE_HORAS = 50, 168


def _ultima_importacao_com_descarte(pasta: Path | None = None) -> dict | None:
    """R56 (S14): a importação mais recente de veredito do Chrome que trouxe descartes (verificacao/vereditos/importados)."""
    import json as _json
    import re as _re

    from ..cartorio.analise_externa import entrou
    pasta = pasta or Path("verificacao/vereditos/importados")
    melhor = None
    for f in pasta.glob("veredito-*.json") if pasta.exists() else []:
        m = _re.search(r"(20\d\d-\d\d-\d\d)", f.name)
        if not m or (melhor and m.group(1) <= melhor["em"][:10]) or not entrou(f):      # 24/12/2026: do recusado nada foi descartado
            continue
        try:
            n = sum(1 for v in _json.loads(f.read_text(encoding="utf-8")).get("vereditos", []) if v.get("decisao") == "descartar")
        except (OSError, ValueError):
            continue
        if n:
            melhor = {"em": f"{m.group(1)}T23:59:00+00:00", "motivo": f"o veredito do Claude no Chrome: {n} descarte(s) ({f.stem[9:]})"}
    return melhor

def _alerta_claude(itens: int | None, idade_h: float | None) -> str:
    if itens is None:
        return "cinza"
    return "amarelo" if itens > LIMITE_CLAUDE_ITENS or (itens and idade_h is not None and idade_h > LIMITE_CLAUDE_HORAS) else "verde"


SEM_MEDIDA = {"regra": "sem medida: o instrumento fica cinza até haver a leitura"}


def _ciente(cer: sqlite3.Connection, tipo: str, chave: str) -> dict:
    """09/11/2026: o último «ciente» da titular (medicao «ciente:<tipo>:<chave>»): os livros vistos e quando."""
    try:
        r = cer.execute("SELECT em, motivo FROM medicao WHERE marcador = ? ORDER BY em DESC LIMIT 1", (f"ciente:{tipo}:{chave}",)).fetchone()
    except sqlite3.Error:
        return {}
    if not r:
        return {}
    try:
        return {"em": r[0], **json.loads(r[1] or "{}")}
    except ValueError:
        return {"em": r[0]}


# 09/11/2026 (titular): os relógios de cada etapa — os parâmetros mais importantes, e só com a faixa do bom e do ruim
RELOGIOS = {
    "regencia": ["rg_regencia", "ma_cobertura", "dg_finalidade"],
    "coleta": ["mo_saude", "mo_sinais"],
    "certificacao": ["ca_12", "es_esteira_parada"],
    "investigacao": ["pi_interceptador", "pi_missoes"],
    "externa": ["ve_para_o_chrome", "ve_importado"],
    "repositorio": ["bd_copia", "ab_link_oficial", "hi_crescimento"],
    "biblioteca": ["es_orfaos"],
    "aprendizado": ["rn_auc", "rn_precisao", "rn_revocacao", "rn_brier", "cm_comparacao", "cm_decisoes", "rn_acerto_50", "rn_rotulos"],
    "farol": ["fa_entrega", "fa_incompletas"],
}


def _relogios(inst: dict) -> None:
    """Marca o relógio: (1) todo instrumento que já tinha escala própria continua relógio, como antes de 09/11 (a titular:
    «mantenha os que existiam antes»); (2) os parâmetros importantes de cada etapa com a faixa numérica do bom e do ruim
    ganham o relógio (com a escala calculada, se faltar)."""
    for x in inst.values():
        e = x.get("escala")
        if e and len(e) == 2 and e[1] > e[0] and isinstance(x.get("valor"), (int, float)):
            x["relogio"] = True
    for ids in RELOGIOS.values():
        for i in ids:
            x = inst.get(i)
            f = (x or {}).get("faixa") or {}
            nums = [v for k in ("normal", "alarme") for v in (f.get(k) or []) if isinstance(v, (int, float))]
            if not x or not nums or not isinstance(x.get("valor"), (int, float)):
                continue
            x["relogio"] = True
            if not x.get("escala") or x["escala"][1] <= x["escala"][0]:
                pct = "%" in x.get("nome", "") or (max(nums) <= 100 and x["valor"] <= 100 and "(%)" in x.get("nome", ""))
                topo = 100 if pct else max([x["valor"], *nums]) * 1.3 or 1
                x["escala"] = [0, round(topo, 2) if topo < 10 else int(round(topo))]


def _licoes(inst: dict, cer: sqlite3.Connection) -> None:
    """09/11/2026 (titular): a cada alerta da Investigação, a lição do alerta (pelos dados que o explicam) e o «ciente» que a
    valida — a chave é o instrumento e o dia (um alerta novo, uma lição nova)."""
    from ..cerebro.ciclo_pilotos import ultimo
    hoje = datetime.now(timezone.utc).date().isoformat()
    _ci, oi = ultimo(cer, "interceptador")
    _ce, oe = ultimo(cer, "espiao")
    rend = oi.get("rendimento") or {}
    boas = [k for k, v in sorted(rend.items(), key=lambda t: -t[1]) if k.startswith("abordagem") and v > 0][:3]
    sem = [k for k, v in rend.items() if k.startswith("abordagem") and not v]
    for i in ETAPAS["investigacao"]:
        x = inst.get(i)
        if not x or x["estado"] not in ("amarelo", "vermelho"):
            continue
        if i == "pi_espiao":
            licao = (f"O Espião em alerta ({x['motivo'][:120]}): o Comandante passa a autorizar as famílias de melhor resultado real "
                     f"({', '.join(oe.get('preferir') or []) or 'sem ciclo ainda'}) e evitar {', '.join(oe.get('evitar') or []) or '—'}.")
        else:
            licao = (f"{x['nome']} em alerta ({x['motivo'][:120]}): o Interceptador começa pelas abordagens que rendem "
                     f"({', '.join(boas) or 'sem ciclo ainda'})" + (f" e deixa por último as que não obtiveram item ({', '.join(sem)})" if sem else "")
                     + "; a fila é a do Comandante (R43).")
        chave = f"{i}:{hoje}"
        c = _ciente(cer, "aprendizado", chave)
        x["licao"] = {"chave": chave, "texto": licao, "validada": bool(c), "validada_em": c.get("em") if c else None}


def _faixa(v: float | None, verde, amarelo, maior_melhor: bool = True) -> str:
    if v is None:
        return "cinza"
    if maior_melhor:
        return "verde" if v >= verde else "amarelo" if v >= amarelo else "vermelho"
    return "verde" if v <= verde else "amarelo" if v <= amarelo else "vermelho"


# 24/12/2026 (R59): o estudo, a sombra e o teste são observação: a falha deles não é do sistema e segue à vista no mapa dos arquivos
FLUXOS_DE_OBSERVACAO = ("estudo-", "experimentar-", "leitura-dupla", "ponte-teste", "sombra-")


def _github(agora: datetime) -> list[dict[str, Any]]:
    """Os fluxos automáticos (o sistema nervoso): a última execução de cada fluxo do GitHub. Lidos um a um (24/12/2026), como no mapa dos
    arquivos: as 60 últimas execuções de todos juntos são quase só o Painel e a Qualidade, e o Vigia faltou em 86 de 114 medições do dia."""
    token, repo = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not (token and repo):
        return []
    import re
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor

    def ler(arq: Path) -> dict[str, Any] | None:
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{repo}/actions/workflows/{arq.name}/runs?per_page=5",
                                         headers={"Authorization": f"Bearer {token}"})
            runs = json.loads(urllib.request.urlopen(req, timeout=20).read())["workflow_runs"]
            texto = arq.read_text(encoding="utf-8")
            r, nome = runs[0], re.search(r"^name:\s*(.+)$", texto, re.M)
            crons = [c.split() for c in re.findall(r'cron:\s*"([^"]+)"', texto)]
            minutos = (datetime.fromisoformat(r["updated_at"]) - datetime.fromisoformat(r["run_started_at"])).total_seconds() / 60
            return {
                "nome": nome.group(1).strip().strip("'\"") if nome else r["name"],
                "conclusao": r.get("conclusion"),
                # 29/10/2026: com a última execução, o resultado da última TERMINADA (o ciclo está sempre em execução, por desenho)
                "ultima_conclusao": next((x.get("conclusion") for x in runs if x.get("status") == "completed"), None),
                "situacao": r.get("status"),
                "idade_h": _idade_h(r.get("updated_at"), agora),
                # 25/12/2026 (R45): sem rodar além disto, o fluxo de agenda sai do verde: 8 dias na semanal, 26 h na de hora marcada (como os
                # motores), 12 h na de minutos ou horas (o GitHub atrasa e descarta: o Vigia, de 30 em 30 min, rodou a cada 7,3 h na mediana)
                "limite_h": min((192 if c[4] != "*" else 12 if c[1].startswith("*") else 26 for c in crons), default=None),
                "quando": r.get("updated_at"),
                "evento": r.get("event"),
                "url": r.get("html_url"),
                "duracao_min": round(minutos) if r.get("status") == "completed" else None,
                "ultimas": [{"situacao": x.get("status"), "conclusao": x.get("conclusion"), "quando": x.get("updated_at")} for x in runs],
            }
        except Exception:  # noqa: BLE001 — sem a API, ou nunca executado: o fluxo fica sem leitura
            return None

    arquivos = [p for p in sorted(Path(".github/workflows").glob("*.yml")) if not p.name.startswith(FLUXOS_DE_OBSERVACAO)]
    with ThreadPoolExecutor(max_workers=8) as juntos:               # todos ao mesmo tempo: a espera máxima segue a de um pedido só
        return [f for f in juntos.map(ler, arquivos) if f]


def montar(
    bib: sqlite3.Connection, cer: sqlite3.Connection, raiz: Path, motores: list[dict[str, Any]], agora: datetime | None = None,
    entrega: dict[str, Any] | None = None,
) -> dict[str, Any]:
    agora = agora or datetime.now(timezone.utc)
    iso = agora.isoformat(timespec="seconds")
    h24, h48 = (agora - timedelta(hours=24)).isoformat(), (agora - timedelta(hours=48)).isoformat()
    hoje = agora.date().isoformat()
    q = lambda con, sql, *a: con.execute(sql, a).fetchone()[0]  # noqa: E731
    inst: dict[str, dict[str, Any]] = {}

    def I(id_, nome, valor, estado, motivo, quando=None, escala=None, faixa=None, efeito=None, cadencia_h=None):  # noqa: E743
        # 06/11/2026 (parecer de teste do site, R45): sem régua (faixa), o instrumento não é verde — fica cinza, «sem régua»
        # (33 de 45 saíam verdes por padrão e nunca acenderiam); a cadência é a da publicação do painel (15 min) quando o
        # instrumento não tem a sua; «o que faz», «resultado» e «efeito» sempre preenchidos; as contagens como inteiros
        if faixa is None and estado == "verde":
            estado, motivo = "cinza", f"{motivo} · sem régua: falta a faixa do normal e do alarme"
        if isinstance(valor, float) and valor.is_integer():
            valor = int(valor)
        inst[id_] = {
            "id": id_,
            "nome": nome,
            "valor": valor,
            "estado": estado,
            "motivo": motivo,
            "faz": f"mede: {nome}",
            "resultado": motivo,
            "quando": quando,
            "idade_h": _idade_h(quando, agora),
            "cadencia_h": cadencia_h if cadencia_h is not None else 0.25,
            **({"escala": escala} if escala else {}),
            **({"faixa": faixa} if faixa else {}),
            "efeito": efeito or motivo,
        }

    # ---- os dados comuns
    reg = [m["id"] for m in motores if not str(m["id"]).startswith("piloto")]  # os pilotos são medidos à parte (Espião e Interceptador)
    from ..cerebro.sinais_motores import papel as _papel
    from ..cerebro.sinais_motores import sinais as _sinais
    _sin = {m: _sinais(cer, m) for m in reg}
    ult = {m: (i, e, n) for m, i, e, n in cer.execute(
        "SELECT motor, MAX(inicio), erro, COALESCE(achados, 0) + COALESCE(barrados, 0) FROM execucao_motor GROUP BY motor")}
    # 24/12/2026 (R45): leitura é a execução que chegou ao fim de ao menos uma fonte. Cada local é lido uma vez por dia (R49), em hora que varia: 30 h.
    # Fora da conta, dito no texto: o que o robô não lê por regra (R70: do Claude ou em pausa; R56: só pelo computador local)
    leu = dict(cer.execute("SELECT motor, MAX(inicio) FROM execucao_motor WHERE COALESCE(fontes_lidas, 0) > 0 GROUP BY motor").fetchall())
    h30 = (agora - timedelta(hours=30)).isoformat()
    ativos = [m for m in reg if _papel(m) != "claude" and _sin[m]["luz"] != "cinza"]
    fora_da_conta = f" · fora da conta: {len(reg) - len(ativos)} (do Claude, em pausa ou só pelo computador local)" if len(ativos) < len(reg) else ""
    lidos = [m for m in ativos if (leu.get(m) or "") >= h30]
    ok = [m for m in lidos if not ult[m][1]]
    com_erro = [m for m in ativos if m in ult and (ult[m][1] or (m not in lidos and ult[m][0] >= h24))]
    sem_fim = [m for m in com_erro if not ult[m][1] and ult[m][2]]     # leu páginas, e até entregou, sem chegar ao fim de nenhuma fonte
    ultima_leitura = max((v for v in leu.values() if v), default=None)
    agenda = {r[0] for r in cer.execute("SELECT DISTINCT modulo FROM agenda")}
    # R46 (06/11/2026, parecer de teste do site): a régua única — a Sala contava as abertas também no arquivo (230 contra
    # 209 do Início) e as validadas pela estrela; agora tudo vem de eldorado/base/cartorio/regua.py
    from ..cartorio.regua import regua as _regua
    RG = _regua(bib)
    from ..cartorio.regua import clausula_aberta as _clausula  # N-06 (25/11/2026): a mesma condição da régua (sem o mecanismo)
    AB = ("FROM livro l JOIN livro_dados d ON d.livro_id = l.id JOIN passaporte p_ab ON p_ab.livro_id = l.id "
          f"WHERE {_clausula(bib, 'p_ab')}")
    abertas = RG["abertas"]
    estrelas = Counter(RG["estrelas"])
    validadas = RG["validadas"]
    com_estrela = estrelas.get("prata", 0) + estrelas.get("ouro", 0)        # a Finalidade: as abertas com prazo e link original
    # uma única contagem no site inteiro (25/10/2026): só os livros vivos (a sala contava também os unidos e os excluídos)
    fases = Counter(
        dict(
            bib.execute(
                "SELECT p.fase, COUNT(*) FROM passaporte p JOIN livro l ON l.id = p.livro_id "
                "WHERE l.situacao NOT IN ('excluido', 'unido') GROUP BY p.fase"
            ).fetchall()
        )
    )
    # ---- 01 Regência
    n = len(ativos) or 1
    cobertura = round(100 * len(lidos) / n)
    I(
        "ma_cobertura",
        "Cobertura do dia (motores que leram no dia — a perda está em «Motores com sinal de perda»)",
        cobertura,
        _faixa(cobertura, 90, 60),
        f"{len(lidos)} de {len(ativos)} motores leram ao menos uma fonte até o fim em 30 h{fora_da_conta}",
        ultima_leitura,
        [0, 100],
        {"normal": [90, None], "alarme": [60, None]},
        cadencia_h=24,
    )
    esgot = [m for m in ativos if (leu.get(m) or "") < h48 or ult[m][1]]
    I(
        "ma_esgotados",
        "Motores sem leitura completa em 48 h",
        len(esgot),
        _faixa(len(esgot), 0, 5, False),
        ("sem leitura completa: " + ", ".join(esgot[:8]) + ("…" if len(esgot) > 8 else ""))
        if esgot
        else "todos os motores com leitura completa em 48 h",
        ultima_leitura,
      faixa={"normal": [None, 0], "alarme": [None, 5]},

    )
    fin = round(100 * com_estrela / abertas) if abertas else None
    I(
        "dg_finalidade",
        "Finalidade do sistema (abertas com prazo e link original)",
        fin,
        _faixa(fin, 60, 30),
        f"{com_estrela} de {abertas} oportunidades abertas com o prazo e o link original (estrela prata ou ouro)",
        iso,
        [0, 100],
        {"normal": [60, None], "alarme": [30, None]},
    )
    # ---- 02 Coleta
    I(
        "mo_saude",
        "Motores funcionando (leram no dia, sem erro)",
        len(ok),
        _faixa(len(ok) / n, 0.9, 0.6),
        f"{len(ok)} de {len(ativos)} motores leram ao menos uma fonte até o fim em 30 h, sem erro na última execução{fora_da_conta}",
        ultima_leitura,
        [0, len(ativos)],
        {"normal": [round(0.9 * n), None], "alarme": [round(0.6 * n), None]},
        cadencia_h=24,
    )
    # 05/11/2026 (titular): os SINAIS de perda de cada motor, além de «leu sem erro»
    _com_sinal = []
    for _m in reg:
        _s = _sin[_m]
        # 10/11/2026 (parecer, passo 6): o motor só EM CARÊNCIA (novo, sem outro sinal) não é perda; aparece na estrela dele
        if _s["luz"] in ("amarelo", "vermelho") and not all(x.startswith("em carência") for x in _s["sinais"]):
            _com_sinal.append(f"{_m}: {'; '.join(_s['sinais'])[:140]}")
    I("mo_sinais", "Motores com sinal de perda (fonte abandonada ou falhando, sem novidade há 7 dias, nunca entregou)", len(_com_sinal),
      "verde" if not _com_sinal else ("vermelho" if len(_com_sinal) > len(reg) // 2 else "amarelo"),
      (f"{len(_com_sinal)} de {len(reg)} motores: " + " | ".join(_com_sinal))[:900] if _com_sinal else "nenhum motor com sinal de perda",
      ultima_leitura, [0, len(reg)], {"normal": [None, 0], "alarme": [None, len(reg) // 2]})
    # R20: a Regência aciona em TODA passagem quem esta lista mostra: só quem não rodou no dia. O que roda e não termina já tem as novas tentativas do dia
    fora_cad = [m for m in reg if (ult.get(m) or ("",))[0] < h24]
    I(
        "mo_cadencia",
        "Motores fora da cadência (sem rodar em 24 h)",
        len(fora_cad),
        _faixa(len(fora_cad), 0, 5, False),
        ("fora da cadência: " + ", ".join(fora_cad[:8])) if fora_cad else "todos rodaram dentro da cadência",
        ultima_leitura,
      faixa={"normal": [None, 0], "alarme": [None, 5]},

    )
    I(
        "mo_retentativa",
        "Motores aguardando nova tentativa (última leitura com erro)",
        len(com_erro),
        _faixa(len(com_erro), 0, 3, False),
        " · ".join(f"{que}: {', '.join(quais[:8])}" for que, quais in (
            ("com erro ou sem ler nada na última leitura", [m for m in com_erro if m not in sem_fim]),
            ("leu sem chegar ao fim de nenhuma fonte", sem_fim)) if quais) or "nenhum motor com erro na última leitura",
        ultima_leitura,
      faixa={"normal": [None, 0], "alarme": [None, 3]},

    )
    fora_fila = [m for m in reg if m not in agenda]
    I(
        "mo_fora_da_fila",
        "Motores registrados fora da agenda",
        len(fora_fila),
        _faixa(len(fora_fila), 0, 3, False),
        ("fora da agenda: " + ", ".join(fora_fila[:8])) if fora_fila else "todo motor registrado está na agenda",
        iso,
      faixa={"normal": [None, 0], "alarme": [None, 3]},

    )
    col = q(bib, "SELECT COUNT(*) FROM achado WHERE encontrado_em >= ?", (agora - timedelta(days=1)).date().isoformat())
    ultimo_achado = q(bib, "SELECT MAX(encontrado_em) FROM achado")
    I(
        "es_coleta",
        "Achados coletados (hoje e ontem)",
        col,
        "verde" if col else "amarelo",
        f"{col} achados entregues pelos motores desde ontem",
        # C-22: o campo é data sem hora — a idade era contada da meia-noite (22,5 h); hoje: a medição; outro dia: o fim dele
        (iso if ultimo_achado and str(ultimo_achado)[:10] == agora.date().isoformat()
         else f"{ultimo_achado}T23:59:59+00:00" if ultimo_achado and len(str(ultimo_achado)) == 10 else ultimo_achado),
      faixa={"regra": "verde quando há valor; atenção quando zero"},

    )
    # ---- 03 Certificação
    comp = q(
        bib,
        f"SELECT COUNT(DISTINCT c.livro_id || '|' || c.item) FROM certidao c WHERE c.situacao = 'comprovado' AND c.livro_id IN (SELECT l.id {AB})",
    )
    pct = round(100 * comp / (abertas * 12)) if abertas else None
    ultima_cert = q(bib, "SELECT MAX(em) FROM certidao")
    I(
        "ca_12",
        "Itens certificados nas abertas (dos 12)",
        pct,
        _faixa(pct, 70, 40),
        f"{comp} de {abertas * 12} itens das abertas comprovados no documento",
        ultima_cert,
        [0, 100],
        {"normal": [70, None], "alarme": [40, None]},
    )
    # os documentos sem texto lido (01/11/2026, titular: o alerta "8.704 documentos sem texto lido"). Antes contava os
    # documentos SEM PÁGINA no banco; desde a R35 a leitura sai do banco de propósito depois de certificada, e todo documento
    # lido passava a contar (o alerta media a regra funcionando). Agora conta a LEITURA que não extraiu texto (zero páginas,
    # o registro que fica no documento): a leitura atual (o sistema novo) e os herdados do sistema anterior, separados
    lidos = "d.leitor IS NOT NULL AND d.leitor <> ''"
    herd = "d.leitor LIKE 'Eldorado0%'"
    zero = "COALESCE(d.paginas, 0) = 0"
    novos = q(bib, f"SELECT COUNT(*) FROM documento d WHERE {lidos} AND NOT ({herd})")
    novos_sem = q(bib, f"SELECT COUNT(*) FROM documento d WHERE {lidos} AND NOT ({herd}) AND {zero}")
    herd_sem = q(bib, f"SELECT COUNT(*) FROM documento d WHERE {herd} AND {zero}")
    herd_livro = q(bib, f"SELECT COUNT(DISTINCT d.id) FROM documento d JOIN certidao c ON c.documento_id = d.id JOIN livro l ON l.id = c.livro_id "
                        f"WHERE {herd} AND {zero} AND l.situacao NOT IN ('excluido', 'unido')")
    nunca = q(bib, f"SELECT COUNT(*) FROM documento d WHERE NOT ({lidos})")
    expurgados = q(bib, f"SELECT COUNT(*) FROM documento d WHERE {lidos} AND NOT {zero} AND NOT EXISTS (SELECT 1 FROM pagina p WHERE p.documento_id = d.id)")
    if novos and novos_sem / novos > 0.05:
        est_p = "vermelho"   # a leitura atual falhando
    elif novos_sem or nunca:
        est_p = "amarelo"
    else:
        est_p = "verde"
    I(
        "es_parcial",
        "Documentos sem texto lido",
        novos_sem + nunca,
        est_p,
        f"a leitura atual: {novos_sem} de {novos} documentos lidos sem texto extraído; {nunca} ainda sem leitura · "
        f"{expurgados} lidos e certificados, com a leitura já fora do banco (R35, o esperado) · os herdados do sistema anterior "
        f"vieram sem o texto: {herd_sem} (usados por {herd_livro} livro(s) ativo(s), com a certidão herdada)",
        iso,
        faixa={"regra": "falha acima de 5% dos documentos novos sem texto; atenção com algum sem texto; verde sem nenhum"},
    )
    # o último expurgo (01/11/2026, titular): o expurgo é do Claude, nunca do sistema; a Sala mostra o último e o que está
    # indicado para avaliação (os documentos sem uso, os achados sem livro e os migrados aguardando o Chrome). Nunca vermelho
    try:
        from ..cartorio.expurgo_claude import candidatos as _cand
        from ..cartorio.expurgo_claude import ultimo as _ult
        from ..cartorio.manutencao_expurgo import fila_de_documentos as _docs

        cd, ul, fd = _cand(bib), _ult(), _docs(raiz / "verificacao" / "expurgo")
        # 14/11/2026 (R56, S14): a importação dos vereditos do Chrome com descartes também é expurgo (a de 14/11 descartou 1.558)
        ul_chrome = _ultima_importacao_com_descarte()
        if ul_chrome and (not ul or ul_chrome["em"] > str(ul.get("em") or "")):
            ul = ul_chrome
        I(
            "es_expurgo",
            "Último expurgo (feito pelo Claude)",
            cd["total"],
            _alerta_claude(cd["total"], _idade_h((ul or {}).get("em"), agora) if ul else None),
            (f"o último: {ul['em'][:10]} ({ul.get('motivo', '')[:80]}) · " if ul else "nenhum expurgo registrado · ")
            + f"para o Claude no Chrome validar o expurgo (R39): {cd['livros_para_expurgo']} livro(s) sem estrela na verificação externa"
            f" e {cd['migrados_no_chrome']} migrados · sem alerta: {cd.get('na_preparacao', 0)} na preparação (coordenação do Comandante), "
            f"{cd['documentos_sem_uso']} documentos e {cd['achados_sem_livro']} achados sem livro (manutenção do sistema, R36)"
            + (f", {fd['lotes']} lote(s) com {fd['grupos']} leituras à espera do Claude desde {fd['desde'][:10]}" if fd["lotes"] else "") + " · "
            f"alerta acima de {LIMITE_CLAUDE_ITENS} itens ou com o último expurgo há mais de {LIMITE_CLAUDE_HORAS} h",
            (ul or {}).get("em") or iso,
      faixa={"regra": "atenção acima de 50 itens ou com o mais antigo há mais de 168 h"},

        )
    except Exception:  # noqa: BLE001
        pass
    # ---- 04 Investigação
    # 24/12/2026 (R20, R43): a fila é a do Comandante, a mesma que o Interceptador voa. Contar só as abertas deixava fora o livro sem prazo
    # confirmado, o que ele mais busca (de 0 a 5, em verde, com centenas na fila)
    _formato = bib.row_factory
    try:
        from ...motores.pilotos.interceptador import fila as _fila_do_comandante
        _fila = _fila_do_comandante(bib, hoje)
    except Exception:  # noqa: BLE001 — sem a fila, o mostrador fica sem leitura (R45) e a Sala segue
        _fila = None
    finally:
        bib.row_factory = _formato                              # a função troca o formato das linhas da conexão
    fila_i = len(_fila) if _fila is not None else None
    a_voar = sum(1 for x in _fila or [] if not x.recente)        # R26: o que voou há menos de 30 minutos espera
    abertas_i = q(bib, f"SELECT COUNT(*) {AB} AND COALESCE(l.estrela, '') <> 'ouro' AND p_ab.fase = 'preparacao'")
    I(
        "pi_interceptador",
        "Na fila do Interceptador (com link e item faltando, até 2 voos)",
        fila_i,
        _faixa(fila_i, 50, 200, False),
        "a fila do Comandante não pôde ser lida" if fila_i is None else
        f"{fila_i} livro(s) na fila do Comandante, de {fases.get('preparacao', 0)} na preparação; {abertas_i} aberta(s) sem ouro na preparação",
        iso,
        faixa={"normal": [None, 50], "alarme": [None, 200]},
    )
    try:
        miss = q(cer, "SELECT COUNT(*) FROM espiao_missao WHERE em >= ?", h24)
        ult_m = q(cer, "SELECT MAX(em) FROM espiao_missao")
        # 14/11/2026 (R55, C10): o resultado, não as missões — os achados do Espião aceitos na Biblioteca em 7 dias (o mostrador
        # ficava verde com 561 missões e 3 achados)
        d7 = (datetime.now(timezone.utc) - timedelta(days=7)).date().isoformat()
        aceitos = q(bib, "SELECT COUNT(*) FROM achado WHERE motor = 'espiao' AND decisao = 'aceito' AND encontrado_em >= ?", d7)
        I(
            "pi_espiao",
            "Achados do Espião aceitos em 7 dias",
            aceitos,
            "verde" if aceitos else ("amarelo" if miss else "vermelho"),
            (f"{aceitos} achado(s) aceito(s) na Biblioteca em 7 dias; {miss} missões em 24 h" if aceitos
             else (f"nenhum achado aceito em 7 dias, com {miss} missões em 24 h" if miss else "nenhuma missão em 24 h")),
            ult_m,
            cadencia_h=6,
            faixa={"regra": "verde com achado aceito; amarelo com missões sem aceito; vermelho sem missão em 24 h"},
        )
    except sqlite3.Error:
        I("pi_espiao", "Missões do Espião em 24 h", None, "cinza", "o aprendizado do Espião ainda não está no Cérebro", None,
      faixa=SEM_MEDIDA)
    voos = q(bib, "SELECT COUNT(*) FROM tentativa WHERE em >= ? AND ferramenta LIKE 'abordagem%'", h24)
    I(
        "pi_piloto",
        "Tentativas do Interceptador em 24 h",
        voos,
        "verde" if voos else "amarelo",
        f"{voos} abordagens do Interceptador nas últimas 24 h",
        q(bib, "SELECT MAX(em) FROM tentativa"),
      faixa={"regra": "verde quando há valor; atenção quando zero"},

    )
    # 24/12/2026 (R70): os de governo de outro estado ficam guardados, fora do lote: não esperam o Claude
    from ..cartorio.analise_externa import guardados_de_fora
    _guardados = guardados_de_fora(bib)
    ext = max(0, fases.get("analise externa", 0) - len(_guardados))
    _mais_antigo = min((r[0] for r in bib.execute("SELECT p.entrou_em, p.livro_id FROM passaporte p JOIN livro l ON l.id = p.livro_id "
                                                  "WHERE p.fase = 'analise externa' AND l.situacao NOT IN ('excluido', 'unido')")
                        if r[0] and r[1] not in _guardados), default=None)
    _idade_ext = _idade_h(_mais_antigo, agora) if _mais_antigo else None
    I("de_decisoes", "Livros aguardando o Claude no Chrome", ext, _alerta_claude(ext, _idade_ext),
      f"{ext} livros na análise externa" + (f"; o mais antigo há {round(_idade_ext)} h" if _idade_ext is not None else "")
      + f" — alerta acima de {LIMITE_CLAUDE_ITENS} livros ou com algum há mais de {LIMITE_CLAUDE_HORAS} h", iso,
      faixa={"regra": "atenção acima de 50 itens ou com o mais antigo há mais de 168 h"})
    # ---- 05 Verificação externa
    # 29/10/2026 (titular): o total na fila e as partes do lote do dia; verde até 50, amarelo até 200, vermelho acima
    _hoje_lote = agora.date().isoformat()
    _pasta_lotes = raiz / "verificacao" / "lotes"
    partes_dia = len(list(_pasta_lotes.glob(f"lote-{_hoje_lote}-parte-*.json"))) if _pasta_lotes.exists() else 0
    tem_dia = (_pasta_lotes / f"lote-{_hoje_lote}.json").exists() if _pasta_lotes.exists() else False
    I(
        "ve_para_o_chrome",
        "Livros na fila do Chrome (e as partes do lote do dia)",
        ext,
        _alerta_claude(ext, _idade_ext),   # 04/11/2026: a regra da titular (50 itens ou 168 h), como «aguardando o Chrome»
        f"{ext} livros na fila do Claude no Chrome" + (f" (mais {len(_guardados)} de outros estados, guardados)" if _guardados else "") + " · lote do dia: "
        + (f"{partes_dia} parte(s) de até 50" if partes_dia else ("1 arquivo" if tem_dia else "ainda não gerado")),
        iso,
      faixa={"normal": [None, 50], "alarme": [None, 500], "regra": "atenção acima de 50 itens ou com o mais antigo há mais de 168 h"},

    )
    lotes = sorted((raiz / "verificacao" / "lotes").glob("*.json")) if (raiz / "verificacao" / "lotes").exists() else []
    importados = (
        {p.stem for p in (raiz / "verificacao" / "vereditos" / "importados").glob("*.json")}
        if (raiz / "verificacao" / "vereditos" / "importados").exists()
        else set()
    )
    sem_retorno = [p.stem for p in lotes if not any(p.stem.split("lote-")[-1] in x for x in importados)]
    # 26/10/2026: o lote só fica pendente se tiver livro que ainda espera o Chrome e que não está num lote mais novo
    # (os lotes se sobrepõem: o de cada dia repete os pendentes do anterior)
    try:
        esperam = {
            r[0]
            for r in bib.execute(
                "SELECT p.livro_id FROM passaporte p JOIN livro l ON l.id = p.livro_id "
                "WHERE p.fase = 'analise externa' AND l.situacao NOT IN ('excluido', 'unido')"
            )
        }
        conteudo = {p.stem: {x.get("livro_id") for x in json.loads(p.read_text(encoding="utf-8")).get("livros", [])} for p in lotes}
        # 29/10/2026: pelos DADOS, não pelo nome do arquivo: o livro com veredito do Chrome já teve retorno (o arquivo dos
        # remanescentes de 23 a 28/10 não tem as datas no nome, e os lotes seguiam "sem retorno" depois de importados)
        # 25/12/2026: o veredito da edição passada não é o retorno do livro que abriu outra
        from ..cartorio.edicao import aberturas
        _abertas = aberturas(bib)
        vereditados = {r[0] for r in bib.execute("SELECT livro_id, MAX(em) FROM veredito WHERE origem LIKE '%chrome%' OR origem LIKE '%externa%' "
                                                 "GROUP BY livro_id") if (r[1] or "") >= _abertas.get(r[0], "")}
        esperam -= vereditados | _guardados          # R70: o guardado de outro estado não vai ao lote: não espera o Claude
        mais_novos: set = set()
        pendentes = []
        for st in reversed([p.stem for p in lotes]):
            if (conteudo.get(st, set()) & esperam) - mais_novos:
                pendentes.append(st)
            mais_novos |= conteudo.get(st, set())
        sem_retorno = sorted(pendentes)
    except (ValueError, OSError, sqlite3.Error):
        pass
    I(
        "ve_bloqueadas",
        "Lotes sem retorno do Chrome",
        len(sem_retorno),
        _faixa(len(sem_retorno), 1, 3, False),
        ("sem retorno: " + ", ".join(sem_retorno[-5:])) if sem_retorno else "todo lote teve retorno",
        iso,
      faixa={"normal": [None, 1], "alarme": [None, 3]},

    )
    ult_v = q(bib, "SELECT MAX(em) FROM veredito WHERE origem LIKE '%chrome%' OR origem LIKE '%externa%'")
    idade_v = _idade_h(ult_v, agora)
    I(
        "ve_importado",
        "Último veredito importado (horas)",
        idade_v,
        _faixa(idade_v, 72, 168, False) if idade_v is not None else "cinza",
        "nenhum veredito importado ainda" if idade_v is None else f"último veredito há {idade_v:.0f} h",
        ult_v,
      faixa={"normal": [None, 72], "alarme": [None, 168]},

    )
    # ---- 29/10/2026 (titular): as missões do Interceptador e as vagas (a regra dos 85% do processador total)
    try:
        ms = cer.execute("SELECT valor FROM medicao WHERE marcador = 'missao:interceptador' AND em >= ?", (h24,)).fetchall()
    except sqlite3.Error:
        ms = []
    nm, it = len(ms), int(sum((r[0] or 0) for r in ms))
    vazias = sum(1 for r in ms if not r[0])
    # 01/11/2026 (titular): a causa, não só a média — o que aconteceu com cada tentativa das últimas 24 h
    causa = {"sem material": 0, "sem a vez da IA": 0, "IA com tempo estourado": 0, "IA rodou": 0, "itens pelos extratores": 0}
    try:
        # 24/12/2026: a que esgotou o tempo da IA fica «ia pendente · abordagem N»: sem ela, a Sala contava 6 das 52 do dia
        for (res,) in bib.execute("SELECT resultado FROM tentativa WHERE (ferramenta LIKE 'abordagem %' OR ferramenta LIKE 'ia pendente%') "
                                  "AND em >= ?", (h24,)):
            try:
                r = json.loads(res or "{}")
            except ValueError:
                continue
            ia_ = r.get("ia") or {}
            if r.get("sem material"):
                causa["sem material"] += 1
            elif "adiada" in ia_:
                causa["sem a vez da IA"] += 1
            elif "indisponivel" in ia_:
                causa["IA com tempo estourado"] += 1
            elif "propostas" in ia_:
                causa["IA rodou"] += 1
            causa["itens pelos extratores"] += len(ia_.get("extratores") or [])
    except sqlite3.Error:
        pass
    causas_txt = "; as tentativas: " + ", ".join(f"{k} {v}" for k, v in causa.items())
    I(
        "pi_missoes",
        "Missões do Interceptador (24 h): itens do checklist obtidos por missão",
        round(it / nm, 1) if nm else None,          # C-22: a média, a mesma grandeza da faixa (mostrava o total, 316)
        "cinza" if not nm else _faixa(it / nm, 1.5, 0.5),
        "ainda sem missão registrada"
        if not nm
        else f"{nm} missões, {it} itens do checklist obtidos (média {it / nm:.1f} por missão); {vazias} voltaram sem item{causas_txt}",
        iso,
      faixa={"normal": [1.5, None], "alarme": [0.5, None]},

    )
    try:
        vq = cer.execute("SELECT valor, motivo, em FROM medicao WHERE marcador = 'pilotos:vagas' ORDER BY em DESC LIMIT 1").fetchone()
    except sqlite3.Error:
        vq = None
    # 25/12/2026 (R45): o quadro se renova a cada 15 min; o de mais de 1 h não diz quantos voam agora. Em dois meses ficou velho 76 vezes com o
    # sistema vivo, e a Sala seguiu dizendo «em voo», em verde. Com livro pronto para voar, o piloto calado é sinal de perda
    idade_q = _idade_h(vq[2], agora) if vq else None
    velha = idade_q is not None and idade_q > 1
    I(
        "pi_vagas",
        "Interceptadores agora (em voo / vagas liberadas)",
        # 31/12/2026 (R20): sem valor, só em cinza. Amarelo e vazio, o portão das regras recusava a partida depois de qualquer parada de mais de 1 h
        vq[0] if vq and (not velha or a_voar) else None,
        "cinza" if not vq or velha and not a_voar else "amarelo" if a_voar and (velha or not vq[0]) else "verde",
        "ainda sem o quadro das vagas" if not vq else str(vq[1]) if not velha else
        f"última medida há {idade_q:.0f} h: {vq[1]}" + (f"; {a_voar} livro(s) pronto(s) para voar" if a_voar else ""),
        vq[2] if vq else iso,
      faixa={"regra": "atenção quando há livro pronto para voar e nenhum em voo, ou nenhuma medida há mais de 1 h; cinza sem medida"},

    )
    # ---- 29/10/2026: os ALARMES DE TENDÊNCIA (a degradação lenta aparece antes de virar problema)
    orfaos = q(bib, "SELECT COUNT(*) FROM achado WHERE decisao = 'pendente' AND encontrado_em < ?", hoje)
    I(
        "es_orfaos",
        "Achados sem decisão de dias anteriores",
        orfaos,
        _faixa(orfaos, 0, 49, False),
        "nenhum achado órfão" if not orfaos else f"{orfaos} achado(s) sem decisão desde antes de hoje (a informação ainda não chegou ao livro)",
        iso,
      faixa={"normal": [None, 0], "alarme": [None, 49]},

    )
    ontem = (agora - timedelta(days=1)).date()
    pasta_ontem = raiz / "eventos" / f"{ontem:%Y}" / f"{ontem:%m}" / f"{ontem:%d}"
    mb_ontem = mb_paginas = None
    if pasta_ontem.exists():
        total = paginas = 0
        for f in pasta_ontem.glob("*.jsonl"):
            with open(f, "rb") as h:
                for linha in h:
                    total += len(linha)
                    if b'"tipo":"pagina.gravada"' in linha[:200]:
                        paginas += len(linha)
        mb_ontem, mb_paginas = round((total - paginas) / 1048576, 1), round(paginas / 1048576, 1)
    I(
        "hi_crescimento",
        "Crescimento da operação no histórico (MB no dia anterior, sem o texto das páginas)",
        mb_ontem,
        _faixa(mb_ontem, 40, 80, False),   # 01/11/2026 (titular): o limite maior; a telemetria foi para o Cérebro
        "sem a pasta do dia anterior"
        if mb_ontem is None
        else f"{mb_ontem} MB de operação em {ontem:%d/%m} (mais {mb_paginas} MB de texto das páginas dos livros, o dado que deve crescer)",
        iso,
      faixa={"normal": [None, 40], "alarme": [None, 80]},

    )
    try:
        mem_e = cer.execute("SELECT marcador, MAX(valor) FROM medicao WHERE marcador LIKE 'memoria:%' AND em >= ?", (h24,)).fetchone()
    except sqlite3.Error:
        mem_e = None
    mem_v = mem_e[1] if mem_e and mem_e[1] is not None else None
    I(
        "ma_memoria_etapa",
        "Memória do processo por etapa (pico em 24 h, MB)",
        mem_v,
        _faixa(mem_v, 4500, 6000, False),
        "o medidor por etapa ainda não registrou" if mem_v is None else f"pico de {mem_v:.0f} MB depois da etapa {str(mem_e[0])[8:]}",
        iso,
      faixa={"normal": [None, 4500], "alarme": [None, 6000]},

    )
    ult_lote = lotes[-1].stem if lotes else None
    # 24/12/2026: a idade é a da geração; a data do arquivo é a da cópia do repositório, sempre nova no ciclo que começa
    try:
        gerado_l = json.loads(lotes[-1].read_text(encoding="utf-8")).get("gerado_em") if lotes else None
    except (OSError, ValueError):
        gerado_l = None
    idade_l = _idade_h(gerado_l, agora)
    I(
        "al_externa",
        "Alimentação externa (o último lote)",
        idade_l,
        "cinza" if idade_l is None else _faixa(idade_l, 48, 120, False) if ext else "verde",
        (f"último lote: {ult_lote}" if ult_lote else "nenhum lote gerado") + ("" if ext else "; a fila do Chrome está vazia, sem lote a gerar"),
        gerado_l,
      faixa={"normal": [None, 48], "alarme": [None, 120]},

    )
    # ---- 06 Repositório
    paralelos = sorted(p.relative_to(raiz).as_posix() for p in (raiz / "dados").rglob("*.db") if p.name not in ("biblioteca.db", "cerebro.db"))
    I(
        "es_banco_unico",
        "Bancos fora dos livros (paralelos)",
        len(paralelos),
        "verde" if not paralelos else "vermelho",
        ("bancos paralelos: " + ", ".join(paralelos[:6]) + ("…" if len(paralelos) > 6 else "")) if paralelos else "só a Biblioteca e o Cérebro",
        iso,
      faixa={"regra": "verde quando não há nenhum; falha quando há algum"},

    )
    # ---- 07 Biblioteca
    livros = q(bib, "SELECT COUNT(*) FROM livro WHERE situacao NOT IN ('excluido', 'unido')")
    try:
        from ..cerebro.mapa_arquivos import AGUARDAM_DECISAO
        from ..cerebro.mapa_arquivos import montar as mapa

        parados = [x["id"] for x in mapa()["nos"] if not x["alcancado"] and x["id"] in AGUARDAM_DECISAO]  # os por desenho já estão decididos
        I(
            "hi_uso",
            "Arquivos fora do funcionamento",
            len(parados),
            "verde" if not parados else "amarelo",
            "ficam por decisão da titular, com a função aguardando a migração: " + ", ".join(parados)
            if parados
            else "nenhum arquivo fora do funcionamento",
            iso,
      faixa={"regra": "verde quando não há nenhum; atenção quando há algum"},

        )
    except Exception as e:  # noqa: BLE001
        I("hi_uso", "Arquivos fora do funcionamento", None, "cinza", f"o mapa dos arquivos não foi lido: {type(e).__name__}", None,
      faixa=SEM_MEDIDA)
    # ---- 08 Pertinência e aprendizado
    m = cer.execute(
        "SELECT treinado_em, discernimento, precisao, revocacao FROM modelo WHERE arquivo = 'rede:oportunidade' ORDER BY treinado_em DESC LIMIT 1"
    ).fetchone()
    if m:
        t, auc, pre, rev = m
        # R48 (titular, 08/11/2026): os mostradores medem a JANELA DE 7 DIAS (o desempenho de agora; a acumulada desde o
        # primeiro caso fica no texto) e a régua é a de uma rede sem vazamento, com base de ~24% de positivos: exigir
        # precisão E revocação ≥ 0,85 ao mesmo tempo era inalcançável sem maquiar o limiar
        try:
            j7 = cer.execute("SELECT discernimento, precisao, revocacao FROM modelo WHERE arquivo = 'rede:oportunidade:7d' "
                             "ORDER BY treinado_em DESC LIMIT 1").fetchone()
        except sqlite3.Error:
            j7 = None
        acum = f" (acumulada desde o início: AUC {auc}, precisão {pre}, revocação {rev})"
        jan = "7 dias"
        if j7 and j7[0] is not None:
            auc, pre, rev = j7
        # 10/11/2026 (parecer da Sala, passo 9): a janela dos ÚLTIMOS 500 RÓTULOS, quando há (os rótulos chegam em lotes e a
        # janela de 7 dias saltava quando um lote grande saía dela); a de 7 dias fica como reserva
        try:
            j5 = cer.execute("SELECT discernimento, precisao, revocacao FROM modelo WHERE arquivo = 'rede:oportunidade:500' "
                             "ORDER BY treinado_em DESC LIMIT 1").fetchone()
        except sqlite3.Error:
            j5 = None
        if j5 and j5[0] is not None:
            auc, pre, rev = j5
            jan = "últimos 500 rótulos"
        I(
            "rn_auc",
            f"Discernimento da rede (oportunidade, {jan})",
            auc,
            _faixa(auc, 0.8, 0.7) if auc is not None else "cinza",
            f"área sob a curva ROC ({jan}): {auc} — prequencial sobre LIVROS, com os atributos que existem antes do "
            f"veredito (sem o link oficial){acum}",
            t,
            [0, 1],
            {"normal": [0.8, None], "alarme": [0.7, None]},
        )
        I(
            "rn_precisao",
            f"Precisão da rede ({jan})",
            pre,
            _faixa(pre, 0.65, 0.5),
            f"precisão ({jan}): {pre}{acum}",
            t,
            [0, 1],
            {"normal": [0.65, None], "alarme": [0.5, None]},
        )
        I(
            "rn_revocacao",
            f"Revocação da rede ({jan})",
            rev,
            _faixa(rev, 0.5, 0.35),
            f"revocação ({jan}): {rev}{acum}",
            t,
            [0, 1],
            {"normal": [0.5, None], "alarme": [0.35, None]},
        )
        idade_t = _idade_h(t, agora)
        I("rn_treino", "Idade do modelo (horas)", idade_t, _faixa(idade_t, 24, 72, False), f"treinado há {idade_t:.0f} h", t,
      faixa={"normal": [None, 24], "alarme": [None, 72]})
    else:
        for k, nome in (
            ("rn_auc", "Discernimento da rede"),
            ("rn_precisao", "Precisão da rede"),
            ("rn_revocacao", "Revocação da rede"),
            ("rn_treino", "Idade do modelo"),
        ):
            I(k, nome, None, "cinza", "a rede ainda não registrou um modelo treinado", None,
      faixa=SEM_MEDIDA)
    try:
        b_ = cer.execute(
            "SELECT treinado_em, brier FROM modelo WHERE arquivo = 'rede:oportunidade' AND brier IS NOT NULL ORDER BY treinado_em DESC LIMIT 1"
        ).fetchone()
    except sqlite3.Error:
        b_ = None
    if b_:
        I(
            "rn_brier",
            "Erro de calibração da rede",
            b_[1],
            _faixa(b_[1], 0.15, 0.25, False),
            f"erro de Brier {b_[1]:.3f} (0 = probabilidades perfeitas; até 0,15 bem calibrada)",
            b_[0],
            [0, 0.5],
            {"normal": [None, 0.15], "alarme": [None, 0.25]},
        )
    else:
        I(
            "rn_brier",
            "Erro de calibração da rede",
            None,
            "cinza",
            "aguardando o primeiro treino com a calibração (o nó da rede, a cada passagem)",
            None,
      faixa=SEM_MEDIDA,

        )
    # ---- 10/11/2026 (parecer da Sala, passo 9): o que a fila usa — o acerto nos 50 livros de maior nota — e os RÓTULOS
    # NOVOS em 24 h (sem rótulo novo, nenhuma métrica da rede se mexe: a queda da etapa 8 vinha dos lotes do Chrome parados)
    try:
        a50 = cer.execute("SELECT valor, em, motivo FROM medicao WHERE marcador = 'rede:oportunidade:acerto_50' ORDER BY em DESC LIMIT 1").fetchone()
    except sqlite3.Error:
        a50 = None
    if a50 and a50[0] is not None:
        I("rn_acerto_50", "Acerto nos 50 livros de maior nota (a fila)", round(a50[0], 3), _faixa(a50[0], 0.8, 0.6),
          f"{a50[0]:.0%} {a50[2] or ''} — a ordem que o Interceptador e o Chrome recebem", a50[1], [0, 1],
          {"normal": [0.8, None], "alarme": [0.6, None]})
    else:
        I("rn_acerto_50", "Acerto nos 50 livros de maior nota (a fila)", None, "cinza",
          "aguardando 300 rótulos para medir (a rede mede os últimos 500)", None, faixa=SEM_MEDIDA)
    try:
        _rot = q(bib, "SELECT COUNT(DISTINCT livro_id) FROM veredito WHERE decisao <> 'pendente' AND em >= ? "
                      "AND COALESCE(motivo, '') NOT LIKE '[triagem aprendida%'", h24)
        _rot += q(bib, "SELECT COUNT(DISTINCT livro_id) FROM passagem WHERE para = 'farol' AND em >= ?", h24)
    except sqlite3.Error:
        _rot = None
    I("rn_rotulos", "Rótulos novos para a rede em 24 h", _rot, "cinza" if _rot is None else ("verde" if _rot else "amarelo"),
      f"{_rot} livro(s) com resposta nova em 24 h (veredito do Chrome ou da titular, ou chegada ao Farol); sem rótulo novo a rede "
      "não aprende nada e os mostradores dela não se mexem" if _rot is not None else "sem leitura dos vereditos", iso,
      faixa={"normal": [1, None], "alarme": [0, None]})
    # ---- o Comandante (a fase 2, 25/10/2026): as decisões dele, em paralelo, e o rendimento contra a ordem fixa
    try:
        from ..aprendizado.avaliar import comparacao

        cmp_ = comparacao(bib, cer)
        n24 = cer.execute("SELECT COUNT(*) FROM comandante_decisao WHERE em >= ?", (h24,)).fetchone()[0]
    except (sqlite3.Error, ImportError):
        cmp_, n24 = {"comandante": None, "ordem_fixa": None, "decisoes": 0}, None
    I(
        "cm_decisoes",
        "Decisões do Comandante em 24 h",
        n24,
        "cinza" if n24 is None else ("verde" if n24 else "amarelo"),
        "cada decisão com o motivo e a nota, registrada no Arquivo do Cérebro (em paralelo com a ordem fixa)"
        if n24 is not None
        else "o Cérebro ainda não está na versão 10",
        iso,
        None,
        {"normal": [1, None], "alarme": [0, None]},
    )
    if cmp_["comandante"] is not None and cmp_["ordem_fixa"] is not None:
        dif = round(100 * (cmp_["comandante"] - cmp_["ordem_fixa"]), 1)
        I(
            "cm_comparacao",
            "O Comandante contra a ordem fixa",
            dif,
            _faixa(dif, 0, -5),
            f"política em vigor (Thompson), por motor-dia: o Comandante rende {cmp_['comandante']:.0%} (valor esperado em "
            f"{cmp_.get('dias_valor_esperado', 0)} de {cmp_.get('dias', 0)} dia(s); as escolhas sorteadas renderam "
            f"{(cmp_.get('comandante_realizado') or 0):.0%}), a ordem fixa {cmp_['ordem_fixa']:.0%}, um sorteio "
            f"{(cmp_.get('sorteio') or 0):.0%} e a regra simples (os 8 de maior taxa) {(cmp_.get('regra_simples') or 0):.0%} "
            f"({cmp_['decisoes']} motor-dias escolhidos em 14 dias)",
            iso,
            [-50, 50],
            {"normal": [0, None], "alarme": [-5, None]},
        )
    else:
        I(
            "cm_comparacao",
            "O Comandante contra a ordem fixa",
            None,
            "cinza",
            "aguardando as primeiras decisões avaliadas (o Aprendizado avalia no dia seguinte)",
            None,
      faixa=SEM_MEDIDA,

        )
    # ---- 09 Farol
    # ---- 06/11/2026 (titular: "remova os mostradores verdes por padrão; quero mostradores vivos, com medição real e alerta")
    _ult = q(cer, "SELECT MAX(fim) FROM execucao WHERE estado = 'concluida'")
    _min = round(_idade_h(_ult, agora) * 60) if _ult and _idade_h(_ult, agora) is not None else None
    I("pa_passagem", "Última passagem concluída (minutos)", _min, _faixa(_min, 90, 240, False),
      f"a última passagem concluiu há {_min} min" if _min is not None else "nenhuma passagem concluída registrada", _ult,
      faixa={"normal": [None, 90], "alarme": [None, 240]}, cadencia_h=0.25)
    _tot24 = q(cer, "SELECT COUNT(*) FROM execucao WHERE inicio >= ? AND estado IN ('concluida', 'falhou')", h24)
    _fal24 = q(cer, "SELECT COUNT(*) FROM execucao WHERE inicio >= ? AND estado = 'falhou'", h24)
    _pf = round(100 * _fal24 / _tot24) if _tot24 else None
    I("pa_falhas", "Passagens que falharam em 24 h (%)", _pf, _faixa(_pf, 10, 30, False),
      f"{_fal24} de {_tot24} passagens falharam nas últimas 24 h" if _tot24 else "nenhuma passagem nas últimas 24 h", iso,
      faixa={"normal": [None, 10], "alarme": [None, 30]}, cadencia_h=0.25)
    # 10/11/2026 (parecer da Sala, passo 4): conta as CAUSAS abertas (o mesmo módulo e a mesma mensagem uma vez só); a mesma
    # recusa repetida a cada passagem eram 85 linhas iguais contadas como 85 alarmes. Os registros ficam no texto.
    # 11/11/2026 (reanálise): a causa é a mensagem SEM OS NÚMEROS que variam («carga 46%», «carga 57%»: o mesmo adiamento
    # do mesmo motor aparecia como 10 causas) — o mesmo módulo com a mesma mensagem, trocados os números, é uma causa só
    _linhas_al = cer.execute("SELECT modulo, mensagem FROM alarme WHERE fechado_em IS NULL").fetchall()
    _al = len({_causa(msg_ or m_) for m_, msg_ in _linhas_al})   # a mesma chave dos anunciadores do painel de alarmes
    _al_reg = len(_linhas_al)
    I("al_abertos", "Alarmes abertos sem solução", _al, _faixa(_al, 0, 10, False),
      f"{_al} causa(s) de alarme aberta(s), sem solução ({_al_reg} registro(s), contadas as repetições)", iso,
      faixa={"normal": [None, 0], "alarme": [None, 10]}, cadencia_h=0.25)
    # 14/11/2026 (R56, S2 — a titular): as fontes paradas no computador local não são alerta da Sala; ficam só no motor
    # 24/12/2026 (R59): só as etapas do sistema; a fila do Claude no Chrome tem o mostrador dela (de_decisoes)
    _parada = q(bib, "SELECT COUNT(*) FROM passaporte p JOIN livro l ON l.id = p.livro_id WHERE l.situacao NOT IN ('excluido', 'unido') "
                     "AND p.fase IN ('recepcao', 'certificacao', 'preparacao', 'validacao') AND p.entrou_em < ?",
                (agora - timedelta(hours=72)).isoformat())
    I("es_esteira_parada", "Livros parados na esteira há mais de 72 h", _parada, _faixa(_parada, 10, 50, False),
      f"{_parada} livro(s) na mesma etapa da esteira há mais de 72 h, fora os que esperam o Claude no Chrome", iso,
      faixa={"normal": [None, 10], "alarme": [None, 50]}, cadencia_h=0.25)
    _conf = q(bib, f"SELECT COUNT(*) {AB} AND d.origem = 'confirmado'")
    _pl = round(100 * _conf / abertas) if abertas else None
    I("ab_link_oficial", "Abertas com o link oficial confirmado (%)", _pl, _faixa(_pl, 80, 50),
      f"{_conf} de {abertas} abertas com a origem confirmada no site oficial", iso, faixa={"normal": [80, None], "alarme": [50, None]}, cadencia_h=0.25)
    # ---- 09 Farol (R140, titular, 01/01/2027): só erros e falhas da entrega. A conferência é a do site publicado (farol/entrega.py), que a
    # produção lê e passa aqui; sem ela, «sem leitura» (R45). O aviso de prazo perto saiu: é agenda, e o Farol já a mostra
    E_ = entrega if (entrega or {}).get("ferramentas") else None
    sem_ = (entrega or {}).get("motivo") or "aguardando a conferência do Farol publicado"
    no_farol = bib.execute(f"SELECT l.id, l.titulo, p_ab.entrou_em {AB} AND p_ab.fase = 'farol'").fetchall()
    faltam_, idade_e, esperam_ = [], None, 0
    if E_:
        la = set(E_.get("ids") or [])
        try:                                                                       # os livros do site podem ser de uma hora anterior (C-03): vale a mais antiga
            base_ = min((datetime.fromisoformat(str(x).replace("Z", "+00:00")).astimezone(timezone.utc)
                         for x in (E_.get("livros_de"), E_["gerado_em"]) if x)).isoformat()
        except ValueError:                                                         # a guarda não diz de quando são os livros
            base_ = str(E_["gerado_em"])
            idade_e = None
        else:
            idade_e = _idade_h(base_, agora)
        limite_ = (datetime.fromisoformat(base_.replace("Z", "+00:00")) - timedelta(hours=TOLERA_ENTREGA_H)).isoformat()
        faltam_ = [{"id": x[0], "titulo": str(x[1] or x[0])[:160]} for x in no_farol if x[0] not in la and str(x[2] or "") < limite_]
        esperam_ = sum(x[0] not in la for x in no_farol) - len(faltam_)
    nomes_ = lambda L: "; ".join(x["titulo"][:60] for x in L[:3]) + ("…" if len(L) > 3 else "")  # noqa: E731
    n_ = len(faltam_) if E_ else None
    I("fa_entrega", "Validadas que não chegaram ao Farol", n_, _faixa(n_, 0, 3, False),
      sem_ if not E_ else f"{'não chegou' if n_ == 1 else 'não chegaram'}: {nomes_(faltam_)}" if faltam_
      else f"{len(no_farol) - esperam_} validada(s) aberta(s) no Farol publicado"
      + (f" e {esperam_} nova(s) à espera da próxima publicação" if esperam_ else ""), iso,
      faixa={"normal": [None, 0], "alarme": [None, 3]}, efeito="o que foi validado aparece no Farol para decidir", cadencia_h=0.25)
    inc_ = (E_ or {}).get("incompletos") or []
    n_ = len(inc_) if E_ else None
    I("fa_incompletas", "Entregues no Farol com dado faltando", n_, _faixa(n_, 0, 10, False),
      sem_ if not E_ else "; ".join(f"{x['titulo'][:50]}: falta {', '.join(x['falta'])}" for x in inc_[:3]) + ("…" if len(inc_) > 3 else "") if inc_
      else f"{E_.get('entregues')} oportunidades entregues com título, órgão, endereço, objeto e ficha", iso,
      faixa={"normal": [None, 0], "alarme": [None, 10]}, efeito="o projeto começa com os dados do edital já preenchidos", cadencia_h=0.25)
    fer_ = [dict(x) for x in (E_ or {}).get("ferramentas") or []]
    if E_ and (idade_e is None or idade_e > VELHO_H[0]):                            # o site parou de ser refeito: o que o Farol mostra está velho
        fer_.append({"id": "publicacao", "nome": "Publicação do Farol", "estado": "vermelho" if idade_e is None or idade_e > VELHO_H[1] else "amarelo",
                     "motivo": f"o Farol no ar é de {idade_e} h atrás" if idade_e is not None else "o Farol no ar não diz de quando é"})
    ruins_ = [x for x in fer_ if x.get("estado") != "verde"]
    I("fa_ferramentas", "Ferramentas do Farol com erro", len(ruins_) if E_ else None,
      "cinza" if not E_ else "vermelho" if any(x.get("estado") == "vermelho" for x in ruins_) else "amarelo" if ruins_ else "verde",
      sem_ if not E_ else "; ".join(f"{x['nome']}: {x['motivo']}" for x in ruins_[:3]) if ruins_
      else f"as {len(fer_)} ferramentas abrem com os dados delas", iso,
      faixa={"regra": f"verde sem nenhuma; alarme com qualquer ferramenta que não abre; atenção com o Farol no ar há mais de {VELHO_H[0]} h"},
      efeito="cada parte do Farol abre com os dados dela", cadencia_h=0.25)
    farol_ = {"lido_em": (E_ or {}).get("lido_em") or (iso if E_ else None), "motivo": None if E_ else sem_, "entregues": (E_ or {}).get("entregues"),
              "ferramentas": fer_, "faltam": faltam_[:30], "incompletos": inc_[:30]}

    # ---- os bancos de dados (R140): a integridade, a cópia dos livros e o que o banco recusou
    bancos_ = _bancos(bib, cer)
    defeitos_ = [x for x in bancos_ if x["estado"] == "vermelho"]
    I("bd_integridade", "Defeitos nos bancos de dados", len(defeitos_),
      "vermelho" if defeitos_ else "cinza" if any(x["estado"] == "cinza" for x in bancos_) else "verde",
      "; ".join(f"{x['nome']}: {x['motivo']}" for x in bancos_), iso,
      faixa={"regra": "verde com a Biblioteca e o Cérebro íntegros; alarme com qualquer defeito"},
      efeito="nenhum livro nem aprendizado se perde", cadencia_h=CADA_INTEGRIDADE_H)
    try:
        copia_ = max((str(x["em"]) for x in json.loads((raiz / "backups/livros/indice.json").read_text(encoding="utf-8"))["copias"]), default=None)
    except (OSError, ValueError, KeyError, TypeError):
        copia_ = None
    dias_ = round((_idade_h(copia_, agora) or 0) / 24, 1) if copia_ else None
    I("bd_copia", "Dias desde a última cópia dos livros", dias_, _faixa(dias_, 4, 7, False),
      f"última cópia em {copia_[:16].replace('T', ' ')}; é feita a cada 3 dias" if copia_ else "nenhuma cópia dos livros encontrada", copia_,
      faixa={"normal": [None, 4], "alarme": [None, 7]}, efeito="se o banco se perder, os livros voltam da cópia", cadencia_h=72)
    rec_ = q(cer, "SELECT COUNT(*) FROM alarme WHERE fechado_em IS NULL AND mensagem LIKE 'evento recusado%'")
    I("bd_recusados", "Dados que o banco recusou gravar", rec_, _faixa(rec_, 0, 5, False),
      f"{rec_} em aberto; o motivo de cada um está no painel de alarmes" if rec_ else "nenhum dado recusado em aberto", iso,
      faixa={"normal": [None, 0], "alarme": [None, 5]}, efeito="tudo o que os motores acham entra nos livros", cadencia_h=0.25)

    # ---- R59: a classe de cada instrumento (operação ou falha)
    for i_, x_ in inst.items():
        x_["classe"] = "operacao" if i_ in OPERACAO else "falha"
    # ---- os compartimentos e a Regência
    comp_ = []
    for et, ids in ETAPAS.items():
        if et == "regencia":
            continue
        est = min((efetivo(inst[i]) for i in ids if i in inst), key=lambda k: ORDEM[k], default="cinza")   # R59: só a falha pinta
        # 30/10/2026: a etapa em alerta diz o MOTIVO (os indicadores que o causam)
        mot = "; ".join(f"{inst[i]['nome']}: {inst[i]['motivo']}" for i in ids if i in inst and efetivo(inst[i]) in ("amarelo", "vermelho"))
        oper = [inst[i]["nome"] for i in ids if i in inst and inst[i]["classe"] == "operacao" and inst[i]["estado"] in ("amarelo", "vermelho")]
        comp_.append({"id": et, "estado": est, "motivo": mot, "operacao": oper})
    cumpridos = [c["id"] for c in comp_ if c["estado"] == "verde"]
    em_falha = [c["id"] for c in comp_ if c["estado"] == "vermelho"]
    I(
        "rg_regencia",
        "Compartimentos cumpridos",
        len(cumpridos),
        _faixa(len(cumpridos), 7, 4),
        f"{len(cumpridos)} de {len(comp_)} etapas no verde" + (f"; em falha: {', '.join(em_falha)}" if em_falha else ""),
        iso,
        [0, len(comp_)],
        {"normal": [7, None], "alarme": [4, None]},
    )
    inst["rg_regencia"]["classe"] = "falha"
    est_reg = min((efetivo(inst[i]) for i in ETAPAS["regencia"]), key=lambda k: ORDEM[k])
    comp_.insert(
        0,
        {
            "id": "regencia",
            "estado": est_reg,
            "motivo": "; ".join(
                f"{inst[i]['nome']}: {inst[i]['motivo']}" for i in ETAPAS["regencia"] if efetivo(inst[i]) in ("amarelo", "vermelho")
            ),
        },
    )
    luz = {"verde": "verde", "vermelho": "vermelho", "amarelo": "amarelo"}
    for c in comp_:
        if c["id"] == "coleta":
            c["estrelas"] = [_estrela(x, luz, cer, agora) for x in motores]
    contagem = Counter(efetivo(i) for i in inst.values())                      # R59: a operação não desconta da saúde
    contagem_operacao = sum(1 for i in inst.values() if i.get("classe") == "operacao" and i["estado"] in ("amarelo", "vermelho"))
    medidos = sum(contagem[k] for k in ("verde", "amarelo", "vermelho"))
    indice = round(100 * (contagem["verde"] + 0.5 * contagem["amarelo"]) / medidos) if medidos else 0
    # ---- o caminho do dado
    criados = q(bib, "SELECT COUNT(*) FROM livro WHERE criado_em >= ?", h24)
    # 06/11/2026 (parecer): cada caixa diz a sua janela — a coleta e os livros novos são das últimas 24 h; o resto é o
    # estoque de agora, pela régua única (antes «Distintas» de 24 h ficava ao lado do estoque, e «Cartório» era só a preparação)
    mimico = [
        {"etapa": "Coleta (24 h)", "valor": col, "janela": "24 h"},
        {"etapa": "Livros novos (24 h)", "valor": criados, "janela": "24 h"},
        {"etapa": "Abertas (agora)", "valor": abertas, "janela": "agora"},
        {"etapa": "Livros vivos (agora)", "valor": livros, "janela": "agora"},
        {"etapa": "Esteira do Cartório (agora)", "valor": RG["esteira"], "janela": "agora"},
        {"etapa": "Fila do Interceptador (agora)", "valor": fila_i, "janela": "agora"},
        {"etapa": "Verificação externa (agora)", "valor": ext, "janela": "agora"},
        {"etapa": "Validadas no Farol (agora)", "valor": validadas, "janela": "agora"},
    ]
    # ---- os alarmes abertos, a linha do tempo e o histórico
    niv = {"alta": "vermelho", "critica": "vermelho", "crítica": "vermelho", "media": "amarelo", "média": "amarelo"}
    # os alarmes abertos: agrupados pelo que falhou (a mensagem), com a contagem; o de um nó que voltou a concluir depois da
    # falha aparece resolvido (não aceso)
    import re as _re

    volta = dict(cer.execute("SELECT no, MAX(em) FROM execucao_passo WHERE estado = 'concluido' GROUP BY no").fetchall())
    grupos: dict[str, dict[str, Any]] = {}
    # R48 (titular, 08/11/2026): TODOS os alarmes abertos, de qualquer idade (antes só os das últimas 24 h: o mostrador
    # contava 35 e o painel mostrava 1 — os demais ficavam acesos sem que se visse o motivo); cada grupo leva a idade
    for id_, grav, mod, msg, quando, _rep in cer.execute(
        "SELECT id, gravidade, modulo, mensagem, aberto_em, repeticoes FROM alarme WHERE fechado_em IS NULL ORDER BY aberto_em",
    ):
        m_no = _re.search(r"o nó ([a-z_]+) falhou", msg or "")
        resolvido = bool(m_no and volta.get(m_no.group(1), "") > (quando or ""))
        chave = _causa(msg or mod)
        g = grupos.setdefault(
            chave,
            {
                "id": f"al-{id_}",
                "nome": (msg or mod or "")[:70],
                "nivel": niv.get(grav, "amarelo"),
                "motivo": (msg or "")[:240],
                "repeticoes": 0,
                "abertos": 0,
                "modulo": mod,
            },
        )
        g["repeticoes"] += 1
        g["abertos"] += int(not resolvido)
        g.setdefault("desde", quando)
        g["quando"] = quando
    anunc = []
    for g in grupos.values():                                     # R48: a idade do grupo (o alarme mais antigo dele)
        if g.get("desde") and g["desde"] < h24:
            g["motivo"] = f"aberto desde {str(g['desde'])[:16].replace('T', ' ')} · " + g["motivo"]
    for g in grupos.values():
        if g["repeticoes"] > 1:
            g["nome"] = f"{g['nome']} (×{g['repeticoes']})"
        if not g["abertos"]:
            g["nivel"], g["motivo"] = "verde", "resolvido: o nó voltou a concluir depois da falha · " + g["motivo"]
        anunc.append(g)
    # 27/10/2026: a linha do tempo com o que o sistema de fato fez (a tabela das execuções de workflow quase não é preenchida
    # pela passagem permanente): as etapas e as passagens, as decisões do Comandante, os voos dos pilotos
    linha = [
        {"em": r[1], "evento": f"{r[0]}: {r[2]}"} for r in cer.execute("SELECT workflow, inicio, estado FROM execucao ORDER BY inicio DESC LIMIT 30")
    ]
    try:
        for mk, em, mo in cer.execute(
            "SELECT marcador, em, motivo FROM medicao WHERE marcador IN ('passagem', 'piloto:espiao', 'piloto:interceptador') "
            "AND (marcador = 'passagem' OR motivo LIKE 'em voo%' OR motivo LIKE 'pousou%') ORDER BY em DESC LIMIT 80"
        ):
            quem = {"passagem": "Passagem", "piloto:espiao": "Espião", "piloto:interceptador": "Interceptador"}[mk]
            linha.append({"em": em, "evento": f"{quem}: {mo}"})
        tabs = {r[0] for r in cer.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        if "comandante_decisao" in tabs:
            cols = {r[1] for r in cer.execute("PRAGMA table_info(comandante_decisao)")}
            alvo = "alvo" if "alvo" in cols else "NULL"
            for em, etapa, acao, a_ in cer.execute(f"SELECT em, etapa, acao, {alvo} FROM comandante_decisao ORDER BY em DESC LIMIT 40"):
                linha.append({"em": em, "evento": f"Comandante · {etapa}: {acao}{(' — ' + str(a_)[:60]) if a_ else ''}"})
    except sqlite3.Error:
        pass
    linha = sorted(linha, key=lambda x: str(x["em"] or ""), reverse=True)[:60]
    hist: dict[str, Counter] = defaultdict(Counter)
    for d, e in cer.execute("SELECT substr(inicio, 1, 10), estado FROM execucao WHERE inicio >= ?", ((agora - timedelta(days=14)).isoformat(),)):
        hist[d]["concluidas" if e == "concluida" else "falhas" if e == "falhou" else "outras"] += 1
    detalhes = {
        "fora_da_cadencia": fora_cad,
        "farol": farol_, "bancos": bancos_,                     # R140
        "com_erro": com_erro,
        "maestro": _maestro(cer, reg, {m for m in reg if (leu.get(m) or "") >= h30}, agora),
        "interceptador_missoes": _missoes_interceptador(cer),
        "espiao_familias": _familias_espiao(cer),
        "reprocessar": _reprocessar(bib, cer, hoje),
        "estantes": {k: estrelas.get(k, 0) for k in ("ouro", "prata", "bronze", "sem")},
        "por_etapa": dict(fases),
        "por_origem": dict(bib.execute(f"SELECT COALESCE(d.origem, 'sem'), COUNT(*) {AB} GROUP BY 1").fetchall()),
        "interceptador_fila": {"na fila (com link e item faltando)": fila_i, "abertas sem ouro na preparação": abertas_i},
        "cartorio_itens": _eficiencia_itens(bib, AB),
        "proximo_passo": _proximo_passo(bib, AB),
        "rede_entregou": _rede_entregou(bib, cer, AB),
        "comparacao_r01": _comparacao_r01(cer, agora),
        "escada": _escada_em_uso(cer, h48),
    }
    # ---- a máquina (o servidor do GitHub onde o sistema roda): a última leitura e as últimas 3 horas
    maq: dict[str, Any] = {"alvo": 0.85}
    try:
        cols = [r[1] for r in cer.execute("PRAGMA table_info(maquina)")]
        ult_m = cer.execute("SELECT * FROM maquina ORDER BY em DESC LIMIT 1").fetchone()
        if ult_m:
            maq.update(
                {
                    c: ult_m[i]
                    for i, c in enumerate(cols)
                    if c in ("em", "processador", "memoria", "disco", "paralelismo", "nucleos", "memoria_total_mb", "disco_total_gb", "gpu")
                }
            )
            try:   # 04/11/2026: os processos que mais ocupam a memória (a última leitura que os trouxe)
                pr = cer.execute("SELECT processos FROM maquina WHERE processos IS NOT NULL ORDER BY em DESC LIMIT 1").fetchone()
                maq["processos"] = json.loads(pr[0]) if pr and pr[0] else []
            except (sqlite3.Error, ValueError):
                maq["processos"] = []
            maq["idade_h"] = _idade_h(maq.get("em"), agora)
            maq["serie"] = [
                {"em": e, "p": p_, "m": m_}
                for e, p_, m_ in cer.execute(
                    "SELECT em, processador, memoria FROM maquina WHERE em >= ? ORDER BY em", ((agora - timedelta(hours=3)).isoformat(),)
                )
            ]
            serie_h = [max(x["p"] or 0, x["m"] or 0) for x in maq["serie"] if x["em"] >= (agora - timedelta(hours=1)).isoformat()]
            maq["uso_medio_1h"] = round(sum(serie_h) / len(serie_h), 3) if serie_h else None

        def ins(id_, nome, frac, normal, alarme, motivo):
            v = None if frac is None else round(100 * frac, 1)
            if v is None:
                est = "cinza"
            elif (alarme[0] is not None and v < alarme[0]) or (alarme[1] is not None and v > alarme[1]):
                est = "vermelho"
            elif (normal[0] is not None and v < normal[0]) or (normal[1] is not None and v > normal[1]):
                est = "amarelo"
            else:
                est = "verde"
            return {
                "id": id_,
                "nome": nome,
                "valor": v,
                "escala": [0, 100],
                "unidade": "%",
                "faixa": {"normal": normal, "alarme": alarme},
                "estado": est,
                "motivo": motivo,
                "quando": maq.get("em"),
            }

        # a rede do servidor (titular, 25/10/2026): a taxa pela diferença entre as duas últimas leituras (os bytes recebidos e
        # enviados são acumulados); o relógio mostra o uso em relação a 1 Gbit/s (125 MB/s)
        rede_frac, rede_motivo = None, "sem duas leituras da rede ainda"
        try:
            duas = cer.execute("SELECT em, rede_entrada, rede_saida FROM maquina WHERE rede_entrada IS NOT NULL ORDER BY em DESC LIMIT 2").fetchall()
            if len(duas) == 2:
                dt = (datetime.fromisoformat(duas[0][0]) - datetime.fromisoformat(duas[1][0])).total_seconds()
                if dt > 0 and duas[0][1] >= duas[1][1]:
                    ent, sai = (duas[0][1] - duas[1][1]) / dt, (duas[0][2] - duas[1][2]) / dt
                    rede_frac = min(1.0, (ent + sai) / 125e6)
                    rede_motivo = f"↓ {ent / 1e6:.2f} MB/s · ↑ {sai / 1e6:.2f} MB/s (média dos últimos {dt / 60:.0f} min; capacidade 1 Gbit/s)"
                    maq["rede"] = {"entrada_mb_s": round(ent / 1e6, 3), "saida_mb_s": round(sai / 1e6, 3)}
        except (sqlite3.Error, ValueError, TypeError):
            pass
        maq["instrumentos"] = [
            ins(
                "sv_processador",
                "Processador",
                maq.get("processador"),
                [None, 85],  # a titular (25/10/2026): verde até 85%, laranja de 86% a 90%,
                [None, 90],  # vermelho de 91% a 100%
                f"{maq.get('nucleos') or '?'} núcleos · verde até 85% · laranja de 86% a 90% · vermelho acima de 90%",
            ),
            ins(
                "sv_memoria", "Memória", maq.get("memoria"), [None, 85], [None, 95], f"{(maq.get('memoria_total_mb') or 0) / 1024:.1f} GB no servidor"
            ),
            ins("sv_disco", "Disco", maq.get("disco"), [None, 85], [None, 95], f"{maq.get('disco_total_gb') or '?'} GB no servidor"),
            ins("sv_gpu", "GPU", None, [None, None], [None, None], maq.get("gpu") or "o servidor do GitHub não tem placa de vídeo"),
            ins("sv_rede", "Rede", rede_frac, [None, 70], [None, 90], rede_motivo),
        ]
    except sqlite3.Error:
        pass
    return {
        "em": iso,
        "maquina": maq,
        "regra": "cada mostrador ligado ao dado medido pelo sistema (titular, 24/10/2026)",
        "indice_saude": indice,
        "instrumentos": (_relogios(inst), _licoes(inst, cer))[0] or list(inst.values()),
        "compartimentos": comp_,
        "regencia": {"cumpridos": len(cumpridos), "em_falha": len(em_falha)},
        "contagem": {**{k: contagem.get(k, 0) for k in ("verde", "amarelo", "vermelho", "cinza")},
                     "operacao": contagem_operacao},     # R59: os indicadores de operação acesos (pedem o ciente)
        "anunciadores": anunc,
        "mimico": mimico,
        "linha_do_tempo": linha,
        "fluxos": _github(agora),
        "historico": [{"dia": d, **dict(v)} for d, v in sorted(hist.items())],
        "detalhes": detalhes,
        "hoje": hoje,
    }


def _estrela(x: dict[str, Any], luz: dict[str, str], cer: sqlite3.Connection, agora: datetime) -> dict[str, Any]:
    """30/10/2026 (titular, pedida 5 vezes): a estrela do PILOTO pela atividade dele (o sinal 'em voo' nas últimas 2 h), não
    pelo registro de execução dos motores, onde os pilotos nunca escrevem ('construído; ainda sem execução registrada')."""
    nome = str(x.get("nome") or "")
    if nome.lower().startswith("piloto"):
        marc = "piloto:espiao" if "espi" in nome.lower() else "piloto:interceptador"
        try:
            r = cer.execute("SELECT em, motivo FROM medicao WHERE marcador = ? ORDER BY em DESC LIMIT 1", (marc,)).fetchone()
        except sqlite3.Error:
            r = None
        idade = _idade_h(r[0], agora) if r else None
        if r and idade is not None and idade <= 2:
            return {"nome": nome, "estado": "verde", "resultado": f"em atividade: {str(r[1])[:120]} (há {idade * 60:.0f} min)"}
        return {
            "nome": nome,
            "estado": "amarelo" if r else "cinza",
            "resultado": f"último sinal há {idade:.0f} h" if r and idade is not None else "sem sinal de voo",
        }
    return {"nome": nome, "estado": luz.get(x.get("luz"), "cinza"), "resultado": x.get("resultado")}


def _maestro(cer: sqlite3.Connection, reg, lidos, agora: datetime) -> list[dict[str, Any]]:
    """30/10/2026: o plano do maestro com os campos que a página lê (o motor, a cobertura e as tentativas do dia)."""
    try:
        tent = dict(cer.execute("SELECT motor, COUNT(*) FROM execucao_motor WHERE inicio >= ? GROUP BY 1", (agora.date().isoformat(),)).fetchall())
    except sqlite3.Error:
        tent = {}
    return [{"id": m_, "motor": m_, "cobertura": "completa" if m_ in lidos else "pendente", "tentativas": tent.get(m_, 0)} for m_ in reg]


def _missoes_interceptador(cer: sqlite3.Connection, n: int = 30) -> list[dict[str, Any]]:
    """30/10/2026: as últimas missões do Interceptador, com os itens do checklist obtidos (a métrica de cada missão)."""
    import re as _re

    out = []
    try:
        for em, valor, mot in cer.execute(
            "SELECT em, valor, motivo FROM medicao WHERE marcador = 'missao:interceptador' ORDER BY em DESC LIMIT ?", (n,)
        ):
            partes = str(mot).split(" · ")
            m = _re.match(r"\d+ de \d+", str(mot))
            out.append(
                {
                    "em": em,
                    "alvo": partes[-1] if len(partes) > 2 else str(mot)[:80],
                    "modo": (m.group(0) + " itens") if m else "",
                    "resultado": str(mot)[:200],
                    "itens": valor,
                }
            )
    except sqlite3.Error:
        pass
    return out


def _familias_espiao(cer: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    """30/10/2026: as famílias de busca do Espião (os voos e os achados de cada uma)."""
    try:
        return {n: {"usos": u or 0, "achados": a or 0, "empresas": 0} for n, u, a in cer.execute("SELECT nome, usos, achados FROM espiao_familia")}
    except sqlite3.Error:
        return {}


def _reprocessar(bib: sqlite3.Connection, cer: sqlite3.Connection, hoje: str) -> dict[str, int]:
    """30/10/2026: a fila de reprocessamento (o que volta a ser trabalhado)."""
    out: dict[str, int] = {}
    consultas = [
        (
            "livros de volta à análise externa (já com veredito, faltam itens)",
            bib,
            "SELECT COUNT(DISTINCT p.livro_id) FROM passaporte p JOIN veredito v ON v.livro_id = p.livro_id JOIN livro l ON l.id = p.livro_id "
            "WHERE p.fase = 'analise externa' AND l.situacao NOT IN ('excluido', 'unido')",
            (),
        ),
        ("achados sem decisão de dias anteriores", bib, "SELECT COUNT(*) FROM achado WHERE decisao = 'pendente' AND encontrado_em < ?", (hoje,)),
        (
            "livros esperando o Chrome",
            bib,
            "SELECT COUNT(*) FROM passaporte p JOIN livro l ON l.id = p.livro_id WHERE p.fase = 'analise externa' AND l.situacao NOT IN ('excluido', 'unido')",
            (),
        ),
        ("documentos herdados ainda para reler", cer, "SELECT COUNT(*) FROM releitura WHERE COALESCE(resultado, '') NOT LIKE 'relido%' AND tentativas < 3", ()),
    ]
    for nome, con, sql, par in consultas:
        try:
            out[nome] = int(con.execute(sql, par).fetchone()[0] or 0)
        except sqlite3.Error:
            continue
    return out


def _comparacao_r01(cer: sqlite3.Connection, agora: datetime, caminho: str = "config/comparacao.toml") -> dict[str, Any]:
    """29/10/2026 (a regra R01, config/comparacao.toml): cada motor novo contra os de origem no Eldorado0, pela média de
    achados por execução (o novo desde o início da comparação; a origem, o histórico migrado antes dele). Antes nenhum
    código lia o arquivo: a comparação nunca acontecia."""
    import tomllib

    try:
        cfg = tomllib.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"erro": "sem o arquivo da comparação"}
    inicio, dias = str(cfg.get("inicio", "2026-10-23")), int(cfg.get("dias", 14))
    minimo = int(cfg.get("minimo_dias_origem", 3))
    dia = max(0, (agora.date() - datetime.fromisoformat(inicio).date()).days)

    def media(motores: list[str], depois: bool) -> tuple[float | None, int]:
        """02/11/2026: achados por DIA com execução (o novo roda várias vezes ao dia; o Eldorado0 rodava uma) e os dias."""
        if not motores:
            return None, 0
        ph = ",".join("?" * len(motores))
        cond = "inicio >= ?" if depois else "inicio < ?"
        rows = cer.execute(
            f"SELECT substr(inicio, 1, 10), COALESCE(SUM(achados), 0) FROM execucao_motor WHERE motor IN ({ph}) AND {cond} "
            "GROUP BY substr(inicio, 1, 10)", [*motores, inicio]).fetchall()
        return (round(sum(r[1] for r in rows) / len(rows), 2) if rows else None), len(rows)

    try:  # os nomes antigos (no histórico migrado) de cada motor novo: os apelidos do sistema
        from ..cerebro.pontuacao_motores import apelidos_leves  # 09/11: sem importar o motor genérico (a publicação não o tem)

        antigos: dict[str, set[str]] = {}
        for velho, atual in apelidos_leves().items():
            antigos.setdefault(atual, set()).add(velho)
    except Exception:  # noqa: BLE001 — sem os apelidos, só os nomes do arquivo
        antigos = {}
    out = {}
    for novo, origem in (cfg.get("motores") or {}).items():
        mn, nn = media([novo], True)
        nomes = set(origem) | {v for o in [novo, *origem] for v in antigos.get(o, set())} if origem else set()
        mo, no = media(sorted(nomes), False)
        if mn is None or mo is None:
            sit = "sem dados" if origem else "sem comparação (a origem não existe)"
        elif no < minimo:
            sit = f"sem base de comparação (a origem migrada tem {no} dia(s); mínimo {minimo})"
        else:
            sit = "igual ou melhor" if mn >= mo else "pior"
        out[novo] = {"novo_por_dia": mn, "dias_novo": nn, "origem_por_dia": mo, "dias_origem": no, "situacao": sit}
    piores = [k for k, v in out.items() if v["situacao"] == "pior"]
    return {
        "dia": min(dia, dias),
        "dias": dias,
        "termina": (datetime.fromisoformat(inicio) + timedelta(days=dias)).date().isoformat(),
        "motores": out,
        "piores": piores,
    }


def _escada_em_uso(cer: sqlite3.Connection, desde: str) -> dict[str, int]:
    """29/10/2026: os degraus da escada de acesso em uso: quantos sites precisam de cada um (o que a escada aprendeu) e o
    degrau mais alto de cada execução de motor nas últimas 48 h (a resposta a "o Camoufox está sendo usado?")."""
    # os nomes locais (a publicação do painel instala só o básico: importar a escada puxaria o tenacity e quebrava o site)
    NOMES_CANONICOS = {
        1: "API",
        2: "requisição leve",
        10: "ponte BR",
        3: "Lightpanda",
        4: "Patchright",
        5: "Camoufox",
        6: "Wayback",
        7: "Tor",
        8: "leitor público",
        9: "computador da titular",
    }
    out: dict[str, int] = {}
    try:
        for cod, n in cer.execute("SELECT degrau_que_funciona, COUNT(*) FROM dominio GROUP BY 1"):
            out["sites que exigem o computador da titular" if cod is None else f"sites que abrem no {NOMES_CANONICOS.get(cod, cod)}"] = n
        for cod, n in cer.execute(
            "SELECT degrau_maximo, COUNT(*) FROM execucao_motor WHERE inicio >= ? AND degrau_maximo IS NOT NULL GROUP BY 1", (desde,)
        ):
            out[f"execuções que subiram até o {NOMES_CANONICOS.get(cod, cod)}"] = n
        sem = cer.execute("SELECT COUNT(*) FROM execucao_motor WHERE inicio >= ? AND degrau_maximo IS NULL", (desde,)).fetchone()[0]
        if sem:
            out["execuções sem o registro do degrau"] = sem
    except sqlite3.Error:
        pass
    return out


def _eficiencia_itens(bib: sqlite3.Connection, AB: str) -> dict[str, dict[str, Any]]:
    """29/10/2026: a eficiência de cada um dos 12 itens nas abertas (a página lê eficiência, obtidos, dispensados e
    faltavam; antes ia só a contagem e a Sala mostrava 0%)."""
    total = bib.execute(f"SELECT COUNT(*) {AB}").fetchone()[0] or 0
    con = Counter()
    dis = Counter()
    for item, sit, n in bib.execute(
        f"SELECT c.item, c.situacao, COUNT(DISTINCT c.livro_id) FROM certidao c WHERE c.situacao IN ('comprovado', 'dispensado') "
        f"AND c.livro_id IN (SELECT l.id {AB}) GROUP BY 1, 2"
    ):
        (con if sit == "comprovado" else dis)[item] += n
    out = {}
    for item in sorted(set(con) | set(dis)):
        ob, di = con[item], dis[item]
        out[item] = {
            "obtidos": ob,
            "dispensados": di,
            "faltavam": max(0, total - ob - di),
            "total": total,
            "eficiencia": round((ob + di) / total, 4) if total else 0,
        }
    return out


def _proximo_passo(bib: sqlite3.Connection, AB: str) -> dict[str, int]:
    """29/10/2026: o próximo passo de cada inscrição aberta, contado pelos dados (antes vinha de um molde, todo em zero)."""
    de = "FROM livro l JOIN livro_dados d ON d.livro_id = l.id"
    junta = AB.replace(de, de + " JOIN passaporte p ON p.livro_id = l.id")
    cols = {r[1] for r in bib.execute("PRAGMA table_info(livro_dados)")}
    buscar = "d.base_buscar" if "base_buscar" in cols else "''"
    base = f"SELECT l.id, l.estrela, l.link_oficial, d.validacao, {buscar} AS base_buscar, p.fase {junta}"

    def n(cond: str) -> int:
        try:
            return bib.execute(f"SELECT COUNT(*) FROM ({base}) x WHERE {cond}").fetchone()[0]
        except sqlite3.Error:
            return 0

    return {
        "Interceptador: completar os itens": n("x.fase IN ('recepcao', 'preparacao') AND COALESCE(x.estrela, 'sem') <> 'ouro'"),
        "Interceptador: achar o site oficial": n("COALESCE(x.link_oficial, '') = '' OR x.base_buscar LIKE '%site oficial%'"),
        "Chrome: análise externa": n("x.fase = 'analise externa'"),
        "Validação manual pela titular": n("x.validacao = 'revisar'"),
        "Farol: enquadrar": n("x.fase = 'farol'"),
        "Acompanhar o prazo (completas)": n("COALESCE(x.estrela, 'sem') = 'ouro' AND x.fase <> 'farol'"),
    }


def _rede_entregou(bib: sqlite3.Connection, cer: sqlite3.Connection, AB: str) -> dict[str, Any]:
    """29/10/2026: o que a rede de pertinência entregou: as notas dadas aos pendentes (a análise da rede) e as decisões
    usadas no último treino."""
    try:
        m = cer.execute("SELECT versao, treinado_em FROM modelo WHERE arquivo = 'rede:oportunidade' ORDER BY treinado_em DESC LIMIT 1").fetchone()
    except sqlite3.Error:
        m = None
    decisoes = None
    if m:
        partes = str(m[0]).split("-")
        decisoes = int(partes[1]) if len(partes) > 1 and partes[1].isdigit() else None
    try:
        notas = bib.execute(
            "SELECT COUNT(DISTINCT livro_id), SUM(nota >= 0.5) FROM (SELECT livro_id, nota FROM analise_rede "
            "WHERE id IN (SELECT MAX(id) FROM analise_rede GROUP BY livro_id))"
        ).fetchone()
    except sqlite3.Error:
        notas = (0, 0)
    return {
        "pendentes_avaliados": notas[0] or 0,
        "pendentes_provaveis_reais": notas[1] or 0,
        "decisoes_no_treino": decisoes,
        "treinado_em": m[1] if m else None,
        "aviso": "a rede julga os livros pendentes (retreinada só com livros em 02/11/2026); a nota informa, não decide",
    }


def _motores_com_luz(mods: list[dict[str, Any]], cer: sqlite3.Connection, agora: datetime) -> list[dict[str, Any]]:
    """29/10/2026: as estrelas da Coleta na medição da produção: o nome do motor e a luz pela última leitura registrada
    (verde: leu nas últimas 26 h sem erro; amarelo: leu com erro ou faz mais de 26 h; vermelho: falhou; cinza: nunca leu).
    Antes iam com o nome e o estado vazios, e a Regência via todas as estrelas cinzentas."""
    out = []
    for m in mods:
        cfg = (m.get("parametros") or {}).get("configuracao")
        if not cfg:
            continue
        mid = Path(cfg).stem
        try:
            r = cer.execute("SELECT ponto, motivo, em FROM medicao WHERE marcador = ? ORDER BY em DESC LIMIT 1", (mid,)).fetchone()
        except sqlite3.Error:
            r = None
        if not r:
            luz, res = "cinza", "sem leitura registrada"
        else:
            idade = _idade_h(r[2], agora)
            motivo = str(r[1] or "")
            luz = {"r": "vermelho", "a": "amarelo"}.get(str(r[0]), "amarelo" if (idade or 99) > 26 else "verde")
            res = motivo[:160]
        out.append({"id": mid, "nome": m.get("nome") or mid, "luz": luz, "resultado": res})
    return out


def no_medir_sala(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem (o início): a sala de controle medida (no máximo a cada 15 min) e gravada no aprendizado do Cérebro;
    a Regência e a releitura agem pelo que ela mostra (titular, 24/10/2026: a sala é o parâmetro do funcionamento)."""
    import tomllib

    dados = Path(parametros.get("dados", "dados"))
    if not ((dados / "biblioteca.db").exists() and (dados / "cerebro.db").exists()):
        return [{"sala": "sem os bancos nesta pasta"}]
    agora = datetime.now(timezone.utc)
    cer = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True)
    bib = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    try:
        tem = cer.execute("SELECT 1 FROM sqlite_master WHERE name = 'sala_medicao'").fetchone()
        ultima = cer.execute("SELECT em FROM sala_medicao WHERE chave = 'atual'").fetchone() if tem else None
        if ultima and datetime.fromisoformat(ultima[0]) > agora - timedelta(minutes=int(parametros.get("intervalo_min", 15))):
            return [{"sala": "em dia"}]
        mods = tomllib.loads(Path(parametros.get("modulos", "config/modulos.toml")).read_text(encoding="utf-8")).get("modulo", [])
        motores = _motores_com_luz(mods, cer, agora)
        r = montar(bib, cer, Path(parametros.get("raiz", ".")), motores, agora)
    finally:
        cer.close()
        bib.close()
    texto = json.dumps(
        {k: r[k] for k in ("em", "indice_saude", "contagem", "instrumentos", "compartimentos", "detalhes", "maquina")},
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )
    for chave in ("atual", "dia-" + r["em"][:10]):
        contexto.diario.emitir("sala.medida", "sala", {"chave": chave, "em": r["em"], "dados": texto})
    return [{"indice_saude": r["indice_saude"], "contagem": r["contagem"], "fora_da_cadencia": len(r["detalhes"]["fora_da_cadencia"])}]


def ler_sala(dados: Path) -> dict[str, Any] | None:
    """A última medição da sala gravada no Cérebro (ou None)."""
    try:
        cer = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True)
        try:
            r = cer.execute("SELECT dados FROM sala_medicao WHERE chave = 'atual'").fetchone()
        finally:
            cer.close()
        return json.loads(r[0]) if r else None
    except (sqlite3.Error, ValueError):
        return None
