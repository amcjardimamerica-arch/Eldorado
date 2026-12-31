import re, sys, gzip, json
from pathlib import Path
from urllib.parse import urljoin
import requests
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
B = "https://acessoainformacao.rioverde.go.gov.br/"; G = {}
def g(u):
    if u in G or len(G) > 60: return
    try: G[u] = s.get(u, timeout=40).text
    except Exception as e: G[u] = repr(e)
for u in ("cidadao/informacao/convenios_tc", "informacao/convenio_tc/id=1165", "informacao/convenio_tc/id=1100", "robots.txt"): g(B + u)
for t in list(G.values()):
    for j in re.findall(r'(?:src|data-main|href)="([^"]+?\.js[^"]*|[^"]*res/js[^"]*)"', t): g(urljoin(B, j))
for u, t in list(G.items()):
    if "nucleogov" in u:
        for j in re.findall(r'["\']((?:https?:)?//[^"\']*nucleogov[^"\']*\.js[^"\']*)["\']', t)[:10]: g(urljoin(B, j))
(S / "g.json.gz").write_bytes(gzip.compress(json.dumps(G).encode()))
