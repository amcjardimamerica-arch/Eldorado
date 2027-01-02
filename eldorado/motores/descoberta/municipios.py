"""Os 246 municípios goianos: o nome de cada um no texto, no endereço e na busca aberta por grupo de cidades (02/01/2027, item 5 do parecer)."""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

LISTA = Path(__file__).resolve().parents[3] / "config/missao/territorio_goias.json"
DE_GOIAS = re.compile(r"(?i:goi[áa]s\b)|\bGO\b|\.go\.(?:gov|leg)\.br")


@lru_cache(maxsize=1)
def goianos() -> tuple[str, ...]:
    return tuple(json.loads(LISTA.read_text(encoding="utf-8"))["municipios"])


def _plano(t: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()).split())


def rotulo(url: str) -> str:
    """O nome do município no endereço da prefeitura: «acessoainformacao.guapo.go.gov.br» → «guapo»; vazio fora do .go.gov.br."""
    partes = (urlsplit(url or "").hostname or "").split(".")
    return partes[-4] if len(partes) >= 4 and partes[-3:] == ["go", "gov", "br"] else ""


def citados(texto: str, municipios: list[str], url: str = "") -> list[str]:
    """Quais destes municípios a página cita: pelo endereço da prefeitura ou pelo nome inteiro, com Goiás dito em algum lugar (há uma Santa Isabel
    em São Paulo, e Panamá também é país)."""
    dono = rotulo(url)
    plano = f" {_plano(texto)} " if DE_GOIAS.search(f"{texto} {url}") else ""
    return [m for m in municipios if (dono and dono == _plano(m).replace(" ", "")) or f" {_plano(m)} " in plano]


def na_pergunta(municipios: list[str]) -> str:
    return " OR ".join(f'"{m}"' for m in municipios)
