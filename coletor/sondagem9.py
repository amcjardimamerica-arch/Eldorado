import sys, gzip, json
from pathlib import Path
import requests
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"; G = {}
for c in ("convenio/convenios_tc", "convenio/parcerias_acordos", "convenio/convenio", "convenio/convenio_tc", "convenio/emendas_municipais", "emenda/emendas_municipais", "index"):
    try: r = s.get(f"https://static.nucleogov.com.br/res/js/cidadao/controller/{c}.js?v=5.4.203", timeout=40); G[c] = [r.status_code, r.text]
    except Exception as e: G[c] = repr(e)
for u in ("https://acessoainformacao.rioverde.go.gov.br/cidadao/informacao/parcerias_acordos", "https://acessoainformacao.rioverde.go.gov.br/cidadao/informacao/emendas_municipais"): G[u] = s.get(u, timeout=40).text
(S / "g.json.gz").write_bytes(gzip.compress(json.dumps(G).encode()))
