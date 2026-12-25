"""25/12/2026 (validação diária): o playwright fixado cabe no que o camoufox pede. Com 1.63.0 o grupo «motores» inteiro falhava a cada
partida e era instalado pacote por pacote, e o camoufox (o degrau 5 da escada) ficava com um navegador fora da faixa dele."""
import tomllib
from importlib import metadata
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


def test_o_playwright_fixado_cabe_no_camoufox():
    requisitos = pytest.importorskip("packaging.requirements")
    grupo = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]["motores"]
    fixado = next(p.split("==")[1] for p in grupo if p.startswith("playwright=="))
    try:
        pedidos = [requisitos.Requirement(r) for r in metadata.requires("camoufox") or []]
    except metadata.PackageNotFoundError:
        pytest.skip("o camoufox não está instalado aqui")
    assert all(r.specifier.contains(fixado) for r in pedidos if r.name == "playwright")
