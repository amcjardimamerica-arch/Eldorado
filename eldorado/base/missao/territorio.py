"""O território, sem biblioteca extra: os estados, os municípios e o texto sem acento. O painel é gerado só com as dependências
básicas (22/12/2026: a comparação com a associação importava o leitor de documentos e a aba saiu vazia na produção)."""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

UF_DE = {"acre": "AC", "alagoas": "AL", "amapa": "AP", "amazonas": "AM", "bahia": "BA", "ceara": "CE", "distrito federal": "DF",
         "espirito santo": "ES", "goias": "GO", "maranhao": "MA", "mato grosso": "MT", "mato grosso do sul": "MS", "minas gerais": "MG",
         "para": "PA", "paraiba": "PB", "parana": "PR", "pernambuco": "PE", "piaui": "PI", "rio de janeiro": "RJ", "rio grande do norte": "RN",
         "rio grande do sul": "RS", "rondonia": "RO", "roraima": "RR", "santa catarina": "SC", "sao paulo": "SP", "sergipe": "SE", "tocantins": "TO"}


def _norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c)).strip()


def _municipios() -> dict[str, list[str]]:
    if not hasattr(_municipios, "m"):
        raiz = Path(__file__).resolve().parents[3] / "config/missao"
        _municipios.m = json.loads((raiz / "municipios_brasil.json").read_text(encoding="utf-8"))["municipios"]
        t = json.loads((raiz / "territorio_goias.json").read_text(encoding="utf-8"))
        _municipios.capitais = {_norm(v["capital"]): uf for uf, v in t["outros_estados"].items() if v.get("capital")} | {"goiania": "GO"}
    return _municipios.m
