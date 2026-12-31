"""O projeto inteiro de cada Lei Rouanet de entidade da lista (Salic, dados abertos): proposta, orçamento, captação e prestação de contas. Sai cifrado."""
import json, sys, time
from pathlib import Path
import requests
_a = sys.argv[1:]; sys.argv = ["x", _a[0], _a[1], "1", "amostra"]
from docs import T, S, log, LOG, empacota
p = T / "sai"; p.mkdir(parents=True, exist_ok=True); R = []; B = "https://api.salic.cultura.gov.br/api/v1/"
for n in json.load(open(Path(__file__).parent / "rouanet.json")):
    r = None
    for i in range(4):
        try: r = requests.get(f"{B}projetos/{n}?format=json", timeout=120); 
        except requests.RequestException as e: log("rede", n, repr(e)[:80])
        if r is not None and r.status_code == 200: break
        time.sleep(5 * (i + 1))
    ok = r is not None and r.status_code == 200; R.append({"n": n, "ok": ok, "bytes": len(r.content) if ok else 0})
    if ok: (p / f"{n}.json").write_bytes(r.content)
log("projetos", len(R), "lidos", sum(x["ok"] for x in R)); empacota("rouanet", R); (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
