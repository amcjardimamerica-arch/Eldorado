"""Temporário: lê os endereços da lista e guarda o texto (e a página, compactada) para a conferência das fichas."""
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

from eldorado.base.farol.acervo import ler_pagina
from eldorado.base.farol.preparo import abridor

parte, partes, saida = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
saida.mkdir(parents=True, exist_ok=True)
buscar, fim = abridor(), time.monotonic() + 38 * 60
for n, x in enumerate(json.loads(Path("estudos/explora/lista.json").read_text(encoding="utf-8"))):
    if int(hashlib.md5(x["url"].split("/")[2].encode() + str(n % 2).encode()).hexdigest(), 16) % partes != parte or time.monotonic() > fim:
        continue
    r = {**x}
    try:
        c = buscar(x["url"])
        r["tamanho"] = len(c)
        r["tipo"] = "pdf" if c[:5] == b"%PDF-" else "html" if b"<" in c[:2000] else "outro"
        if r["tipo"] == "html" and len(c) < 9_000_000:
            (saida / f"{x['id']}.html.gz").write_bytes(gzip.compress(c, 9))
        elif r["tipo"] == "outro":
            (saida / f"{x['id']}.bin.gz").write_bytes(gzip.compress(c[:400_000], 9))
        r["blocos"] = ler_pagina(c, x["url"])
    except Exception as e:  # noqa: BLE001
        r["erro"] = f"{type(e).__name__}: {str(e)[:200]}"
    (saida / f"{x['id']}.json.gz").write_bytes(gzip.compress(json.dumps(r, ensure_ascii=False).encode(), 9))
    print(x["id"], r.get("tipo"), r.get("tamanho"), len(r.get("blocos") or []), r.get("erro", ""), x["url"][:110], flush=True)
