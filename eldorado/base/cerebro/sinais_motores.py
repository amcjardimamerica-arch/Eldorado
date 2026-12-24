"""Os SINAIS de cada motor (titular, 05/11/2026: «o sistema deve mostrar o que está ocorrendo além do resultado; sem os
sinais o motor aparece como funcionando e eu tenho perdas grandes de finalidade»).

«Leu hoje sem erro» não diz se o motor está servindo: a execução termina sem erro mesmo quando uma fonte só pode ser lida
no computador local, quando uma fonte deixou de ser lida, quando a página nunca rende nada ou quando o motor passa dias
sem nenhuma novidade. Daqui, pelo estado de cada fonte (motor_fonte) e pelas entregas (motor_entregue), no Cérebro:

  - pendente no computador local: a fonte só se lê no computador da titular e o pedido fica esperando;
  - abandonada: a fonte da configuração não é lida há mais de 7 dias;
  - falhando: a última leitura da fonte deu erro;
  - sem novidade: nenhuma oportunidade nova entregue há mais de 7 dias;
  - nunca entregou: lê há mais de 7 dias e nunca entregou nada.

Luz: vermelho se todas as fontes falham ou se nunca entregou; amarelo com qualquer outro sinal; verde sem sinal.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

DIAS = 7


def _dt(t: str | None) -> datetime | None:
    if not t:
        return None
    try:
        d = datetime.fromisoformat(str(t).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def da_config(motor: str) -> tuple[list[str], bool]:
    """As fontes e os alvos da configuração do motor (os nomes do registro de cada fonte) e se o destino é o especial."""
    import tomllib
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "motores" / "canal" / "config" / f"{motor}.toml"
    if not p.exists():
        return [], False
    try:
        cfg = tomllib.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], False
    nomes = [f.get("nome", "") for f in cfg.get("fonte", [])] + [f"alvo · {a.get('id') or a.get('nome', '')}" for a in cfg.get("alvo", [])]
    return [n for n in nomes if n], (cfg.get("motor") or {}).get("destino") == "especial"


def esporadica(motor: str) -> bool:
    """R48 (titular, 08/11/2026): a fonte que publica raramente (metrica.esporadica na configuração do motor)."""
    import tomllib
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "motores" / "canal" / "config" / f"{motor}.toml"
    try:
        return bool(tomllib.loads(p.read_text(encoding="utf-8")).get("metrica", {}).get("esporadica"))
    except (OSError, ValueError):
        return False


def papel(motor: str) -> str:
    """R70 (titular, 24/12/2026): o papel do motor — busca, acompanha, vigia, claude ou pausa (motor.papel na configuração)."""
    import tomllib
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "motores" / "canal" / "config" / f"{motor}.toml"
    try:
        return str(tomllib.loads(p.read_text(encoding="utf-8")).get("motor", {}).get("papel") or "busca")
    except (OSError, ValueError):
        return "busca"


def _estreia(cer: sqlite3.Connection, motor: str) -> datetime | None:
    """A primeira leitura registrada do motor (a sua estreia)."""
    try:
        r = cer.execute("SELECT MIN(inicio) FROM execucao_motor WHERE motor = ?", (motor,)).fetchone()
    except sqlite3.Error:
        return None
    return _dt(r[0]) if r else None


def sinais(cer: sqlite3.Connection, motor: str, fontes_config: list[str] | None = None, especial: bool | None = None,
           agora: datetime | None = None, rara: bool | None = None) -> dict[str, Any]:
    agora = agora or datetime.now(timezone.utc)
    if fontes_config is None or especial is None:
        cfg_nomes, cfg_esp = da_config(motor)
        fontes_config = cfg_nomes if fontes_config is None else fontes_config
        especial = cfg_esp if especial is None else especial
    limite = agora - timedelta(days=DIAS)
    try:
        linhas = cer.execute("SELECT nome, leituras, sem_mudanca, falhas, ultimo_erro, ultima, situacao FROM motor_fonte WHERE motor = ?",
                             (motor,)).fetchall()
        ult_ent = cer.execute("SELECT MAX(em), MIN(em) FROM motor_entregue WHERE motor = ?", (motor,)).fetchone()
    except sqlite3.Error:
        return {"luz": None, "sinais": [], "lidas": 0, "sem_mudanca": 0, "ultima_novidade": None}
    por = {r[0]: r for r in linhas}
    nomes = fontes_config if fontes_config else list(por)
    pend, aband, falha, aguard, lidas, sem_m = [], [], [], [], 0, 0
    for n in nomes:
        r = por.get(n)
        if r is None:
            # 14/11/2026 (R56, S7): a fonte da configuração sem nenhuma leitura registrada aguarda a primeira leitura — não é
            # «abandonada» (os motores corrigidos acendiam com as fontes novas antes da primeira passagem). A primeira
            # tentativa grava a linha; se falhar, a fonte passa a «falhando». (O sistema não registra quando a fonte entrou
            # na configuração; por isso não há o prazo de 48 h do parecer.)
            aguard.append(n)
            continue
        if _dt(r[5]) and _dt(r[5]) < limite:
            aband.append(n)
            continue
        erro = str(r[4] or "")
        # 08/11/2026: o «último erro» da fonte é histórico (fica gravado mesmo depois de a fonte voltar a ser lida); só a
        # SITUAÇÃO da leitura mais recente diz se ela está parada. Antes, 57 de 59 fontes lidas sem erro apareciam como
        # «pendentes no computador local», acendiam 35 motores e deixavam 5 vermelhos (cnpq, salic, cese, funarte)
        if r[6] == "erro" and "computador local" in erro:
            pend.append(n)
        elif r[6] == "erro":
            falha.append(n)
        else:
            lidas += 1
            sem_m += int(r[6] == "sem mudança")
    ultima_nov = (ult_ent[0] if ult_ent else None)
    primeira_leitura = min((_dt(r[5]) for r in linhas if _dt(r[5])), default=None)
    s = []
    # 14/11/2026 (R56, S3 — a titular: as fontes paradas no computador local não são alerta da Sala; ficam só no motor): a
    # fonte de coleta local não é sinal nem conta em «todas falham»; vai no campo coleta_local, como informação
    if aband:
        s.append(f"{len(aband)} fonte(s) sem leitura há mais de {DIAS} dias: {', '.join(aband)[:160]}")
    if falha:
        s.append(f"{len(falha)} fonte(s) falhando: {', '.join(falha)[:160]}")
    # R48 (titular, 08/11/2026): a fonte ESPORÁDICA (o Judiciário, os MPs, a BrazilFoundation, o CNPq-extensão) passa dias
    # sem novidade por natureza: «sem oportunidade nova há 7 dias» não acende; «nunca entregou» acende em atenção, não em
    # vermelho (a vigilância sem erro cumpre a finalidade — a mesma régua do mapa dos arquivos)
    rara = esporadica(motor) if rara is None else rara
    # 10/11/2026 (parecer da Sala, passo 6): «nunca entregou» só vale para o motor que LÊ HÁ MAIS DE 7 DIAS (o que o texto
    # deste arquivo sempre disse); o motor novo fica EM CARÊNCIA, em atenção, com os dias contados — antes os 7 motores
    # criados em 09/11 ficavam vermelhos com um dia de vida
    estreia = _estreia(cer, motor)
    em_carencia = estreia is not None and estreia > limite
    # R70: o motor que só acompanha, só vigia, é lido pelo Claude ou está em pausa não deve oportunidade; a falha de leitura acende
    do_papel = papel(motor)
    nunca = do_papel == "busca" and not especial and not ultima_nov and bool(linhas) and not em_carencia
    if nunca:
        s.append("nunca entregou nenhuma oportunidade" + (" (fonte esporádica)" if rara else ""))
    elif do_papel == "busca" and not especial and not ultima_nov and bool(linhas) and em_carencia:
        s.append(f"em carência: lê há {(agora - estreia).days} dia(s), sem oportunidade ainda (o motor novo tem {DIAS} dias)")
    elif not especial and not rara and ultima_nov and _dt(ultima_nov) < limite:
        s.append(f"sem oportunidade nova há {(agora - _dt(ultima_nov)).days} dias (a última em {str(ultima_nov)[8:10]}/{str(ultima_nov)[5:7]})")
    restantes = [n for n in nomes if n not in pend]
    todas_falham = bool(restantes) and len(falha) + len(aband) == len(restantes)
    if do_papel == "pausa":
        luz, s = "cinza", ["em pausa: o endereço saiu do ar; volta se o site voltar"]
    elif nomes and not restantes:                        # todas as fontes são de coleta local: sem cor de alerta (R56)
        luz = "cinza"
    else:
        luz = "vermelho" if (todas_falham or (nunca and not rara)) else ("amarelo" if s else "verde")
    return {"luz": luz, "sinais": s, "lidas": lidas, "sem_mudanca": sem_m, "ultima_novidade": ultima_nov,
            "coleta_local": pend, "pendentes_local": pend, "aguardando_primeira_leitura": aguard,
            "abandonadas": aband, "falhando": falha, "nunca_entregou": nunca,
            "primeira_leitura": primeira_leitura.isoformat() if primeira_leitura else None, "em_carencia": em_carencia}
