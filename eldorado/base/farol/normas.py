"""A revisão das normas do Farol (premissa: as leis são relidas todo mês e a mudança avisa; titular, 23/12/2026, R68).

O acompanhamento das leis (cartorio/leis.py) já relê cada lei a cada 7 dias e diz se foi revogada. Aqui a mesma leitura deixa
a IMPRESSÃO DIGITAL do texto: mudou a redação, a data da mudança aparece na Biblioteca do Farol. Só a impressão e as datas
ficam guardadas aqui (R35); o texto das leis que o Farol usa fica no acervo da Biblioteca (acervo.py, R120).
A página sem artigo (uma lista de links) não tem impressão: só a situação é conferida.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path
from typing import Any

ARQUIVO = "verificacao/normas.json"
_INVISIVEL = re.compile(r"(?is)<(script|style|head)\b.*?</\1>|<!--.*?-->")
_ARTIGO1 = re.compile(r"(?i)\bart(?:\.|igo)\s*1[ºo°.]?\b")


def impressao(pagina: str) -> str | None:
    """A impressão do texto da norma, do artigo 1º em diante, só letras e números (o desenho da página não conta)."""
    t = html.unescape(re.sub(r"(?s)<[^>]+>", " ", _INVISIVEL.sub(" ", pagina or "")))
    m = _ARTIGO1.search(t)
    if not m:
        return None
    limpo = re.sub(r"[\W_]+", "", t[m.start():]).lower()
    return hashlib.sha256(limpo.encode()).hexdigest()[:16] if len(limpo) >= 500 else None


def ler(raiz: Path | str = ".") -> dict[str, dict[str, Any]]:
    p = Path(raiz) / ARQUIVO
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def registrar(raiz: Path | str, lidas: dict[str, str], em: str) -> list[str]:
    """Guarda a impressão de cada lei lida agora ({id: a página}). Devolve as que mudaram desde a última leitura."""
    atual, mudaram = ler(raiz), []
    for lei, pagina in lidas.items():
        nova = impressao(pagina)
        antes = atual.get(lei) or {}
        reg = {"conferida_em": em, "impressao": nova or antes.get("impressao"), "mudou_em": antes.get("mudou_em")}
        if nova and antes.get("impressao") and nova != antes["impressao"]:
            reg["mudou_em"] = em
            mudaram.append(lei)
        atual[lei] = reg
    if lidas:
        p = Path(raiz) / ARQUIVO
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(atual, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    return mudaram
