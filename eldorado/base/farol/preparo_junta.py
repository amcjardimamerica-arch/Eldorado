"""Junta o que as máquinas do preparo leram (farol-preparo.yml): de cada edital fica o registro mais novo; o que fechou sai. Só a biblioteca padrão."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path


def juntar(origem: Path, destino: Path) -> dict[str, int]:
    """origem/preparo-0, origem/preparo-1…: cada pasta tem o que já estava no repositório mais o que aquela máquina leu; a 0 fez a limpeza."""
    destino.mkdir(parents=True, exist_ok=True)
    pastas = sorted(p for p in origem.glob("preparo-*") if p.is_dir())
    novos: dict[str, tuple[str, Path]] = {}
    for p in pastas:
        for f in p.glob("L-*.json"):
            try:
                em = str(json.loads(f.read_text(encoding="utf-8")).get("em") or "")
            except (OSError, ValueError):
                continue
            if em > novos.get(f.name, ("", f))[0]:
                novos[f.name] = (em, f)
    conta = {"gravados": 0, "saíram": 0}
    antes = {f.name for f in destino.glob("L-*.json")}
    limpa = next((p for p in pastas if p.name == "preparo-0"), None)
    if limpa is not None:                                            # só sai o que já estava aqui e a máquina 0 tirou
        for nome in antes - {f.name for f in limpa.glob("L-*.json")}:
            if novos.get(nome, ("",))[0] <= json.loads((destino / nome).read_text(encoding="utf-8")).get("em", ""):
                (destino / nome).unlink()
                novos.pop(nome, None)
                conta["saíram"] += 1
    for nome, (em, f) in novos.items():
        atual = destino / nome
        if atual.exists() and str(json.loads(atual.read_text(encoding="utf-8")).get("em") or "") >= em:
            continue
        shutil.copyfile(f, atual)
        conta["gravados"] += 1
    return conta


def limpar_planos(planos: Path, preparo: Path) -> int:
    """O texto escrito para o edital que já saiu também sai (R35)."""
    velhos = [f for f in planos.glob("L-*.json") if not (preparo / f.name).exists()] if any(preparo.glob("L-*.json")) else []
    for f in velhos:
        f.unlink()
    return len(velhos)


if __name__ == "__main__":
    print(juntar(Path(sys.argv[1]), Path(sys.argv[2])))
    if len(sys.argv) > 3:
        print("planos que saíram:", limpar_planos(Path(sys.argv[3]), Path(sys.argv[2])))
