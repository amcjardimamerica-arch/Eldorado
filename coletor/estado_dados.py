"""As listas de convênios e repasses que o Estado publica em dados abertos, uma por vez e sem pressa (o portal limita os pedidos)."""
import json, sys, time, re
from pathlib import Path
import requests
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (dados abertos)"; R = []
def p(*a): t = " ".join(map(str, a)); print(t[:300], flush=True); R.append(t); (S / "registro.txt").write_text("\n".join(R), encoding="utf-8")
def g(u):
    for i in range(4):
        time.sleep(20)
        try: r = s.get(u, timeout=90)
        except Exception as e: p("rede", u[-60:], repr(e)[:80]); continue
        if r.status_code == 200 and "text/html" not in r.headers.get("content-type", ""): return r
        p("espera", r.status_code, r.headers.get("content-type"), u[-70:]); time.sleep(60 * (i + 1))
for n in ["convenios_concedidos", "convenios-concedidos20212024", "convenios-e-transferencias-realizadas", "relacao-de-convenios-concedidos", "convenios", "convenios-recebidos-e-concedidos", "transferencias-voluntarias", "repasses", "emendas-parlamentares", "escolas-conveniadas"]:
    r = g("https://dadosabertos.go.gov.br/api/3/action/package_show?id=" + n)
    if not r: p("sem resposta", n); continue
    x = json.loads(r.text)["result"]; p("#", n, "|", x["title"], "|", (x.get("organization") or {}).get("title"))
    for y in x["resources"]:
        p("   ", y["format"], y.get("last_modified"), y["name"], y["url"])
        if y["format"].upper() in ("CSV", "XLSX", "XLS", "ODS", "JSON"):
            q = g(y["url"]);
            if q: (S / (n + "__" + re.sub(r"[^\w.-]+", "_", y["url"].rsplit("/", 1)[-1])[-80:])).write_bytes(q.content); p("      baixado", len(q.content))
