"""A relação de cobertura dos 246 municípios goianos (02/01/2027, item 5 do parecer dos motores): cada um com a fonte que o lê, com a busca aberta
que pergunta por ele, ou com o motivo escrito. Sai da configuração dos motores do Executivo municipal; com o Cérebro (só leitura), diz quem
respondeu nos últimos 7 dias. Na tela: `eldorado municipios`.
"""
from __future__ import annotations

import sqlite3
import tomllib
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from ..descoberta.municipios import _plano, goianos, rotulo

PASTA = Path(__file__).parent / "config"
GRUPO = "Executivo municipal"
DIAS = 7
BOA = "última boa · "
SEM_ENDERECO = "sem site oficial conhecido: nenhum ato, livro ou evento do sistema traz o endereço (conferido em 02/01/2027)"
# o site da prefeitura que não leva o nome inteiro do município
APELIDOS = {"altoparaiso": "Alto Paraíso de Goiás", "aparecida": "Aparecida de Goiânia", "belavista": "Bela Vista de Goiás", "bomjesus": "Bom Jesus de Goiás",
            "campestre": "Campestre de Goiás", "cocalzinho": "Cocalzinho de Goiás", "petrolina": "Petrolina de Goiás",
            "santahelena": "Santa Helena de Goiás", "santarosa": "Santa Rosa de Goiás"}


def _fontes(pasta: Path) -> list[tuple[str, dict[str, Any], list[str]]]:
    """(motor, fonte, municípios) das fontes do Executivo municipal: os declarados ou, sem eles, o do endereço da prefeitura."""
    do_endereco = {_plano(m).replace(" ", ""): m for m in goianos()} | APELIDOS
    saida = []
    for p in sorted(pasta.glob("*.toml")):
        cfg = tomllib.loads(p.read_text(encoding="utf-8"))
        if cfg["motor"].get("grupo") != GRUPO or cfg["motor"].get("papel", "busca") != "busca":
            continue
        for f in cfg.get("fonte", []):
            dono = do_endereco.get(rotulo(f.get("url", "")))
            saida.append((cfg["motor"]["id"], f, f.get("municipios") or ([dono] if dono else [])))
    return saida


def relacao(pasta: Path = PASTA, cerebro: sqlite3.Connection | None = None, hoje: date | None = None) -> list[dict[str, Any]]:
    """Um item por município: situacao («fonte», «busca» ou «sem fonte»), as fontes, o motivo e, com o Cérebro, se respondeu em 7 dias."""
    lidas: dict[tuple[str, str], tuple] = {}
    boas: dict[tuple[str, str], str] = {}                            # a última leitura sem erro da fonte que hoje está em erro (estado.leitura)
    if cerebro is not None:
        lidas = {(m, n): (str(u or "")[:10], s, e) for m, n, u, s, e in cerebro.execute("SELECT motor, nome, ultima, situacao, ultimo_erro FROM motor_fonte")}
        try:
            boas = {(m, n.removeprefix(BOA)): str(v or "")[:10] for m, n, v in
                    cerebro.execute("SELECT motor, fonte, valor FROM motor_assinatura WHERE substr(fonte, 1, ?) = ?", (len(BOA), BOA))}
        except sqlite3.Error:                                        # o Cérebro de antes dessa memória
            pass
    desde = ((hoje or date.today()) - timedelta(days=DIAS)).isoformat()
    por: dict[str, list[tuple[str, dict[str, Any]]]] = {m: [] for m in goianos()}
    for motor, f, municipios in _fontes(Path(pasta)):
        for m in municipios:
            por[m].append((motor, f))
    saida = []
    for m, fs in por.items():
        proprias = [x for x in fs if x[1].get("tipo") != "metabusca"]
        x: dict[str, Any] = {"municipio": m, "situacao": "fonte" if proprias else "busca" if fs else "sem fonte",
                             "fontes": [{"motor": motor, "nome": f["nome"], "url": f.get("url", "")} for motor, f in proprias or fs],
                             "motivo": "" if proprias else SEM_ENDERECO}
        if cerebro is not None:
            leituras = [lidas.get((motor, f["nome"])) for motor, f in proprias or fs]
            x["ultima"] = max([u for u, s, _ in filter(None, leituras) if s != "erro"] +
                              [boas.get((motor, f["nome"]), "") for motor, f in proprias or fs], default="")
            x["respondeu"] = x["ultima"] >= desde
            erro = next((e for _, s, e in filter(None, leituras) if s == "erro" and e), None)
            if x["respondeu"] and erro and all(s == "erro" for _, s, _ in filter(None, leituras)):
                x["motivo"] = "; ".join(filter(None, [x["motivo"], f"respondeu, mas a última tentativa falhou: {erro}"]))
            if not x["respondeu"]:
                falta = f"não respondeu: {erro}" if erro else f"sem leitura nos últimos {DIAS} dias" if any(leituras) else "ainda não foi lida"
                x["motivo"] = "; ".join(filter(None, [x["motivo"], falta]))
        saida.append(x)
    return saida


def resumo(itens: list[dict[str, Any]]) -> dict[str, int]:
    r = {k: sum(x["situacao"] == k for x in itens) for k in ("fonte", "busca", "sem fonte")}
    return r | {"responderam em 7 dias": sum(x["respondeu"] for x in itens)} if itens and "respondeu" in itens[0] else r
