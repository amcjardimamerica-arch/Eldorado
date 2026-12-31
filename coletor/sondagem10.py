"""Portais NucleoGov: como a página lista os anexos de um termo."""
import gzip, json, sys, time
from pathlib import Path
import requests
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); G = {}; s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
for c in ("cidadao/controller/convenio/convenio_anexo", "nucleo/request", "cidadao/controller/convenio/anexo", "nucleo/gerenciador_anexos", "nucleo/anexos"):
    try: r = s.get(f"https://static.nucleogov.com.br/res/js/{c}.js?v=5.4.203", timeout=40); G[c] = [r.status_code, r.text]
    except Exception as e: G[c] = repr(e)
B = "https://acessoainformacao.rioverde.go.gov.br/"; r = s.get(B + "informacao/convenio_tc/id=1100", timeout=40); G["st"] = [r.status_code, dict(r.headers), r.text[:300]]; time.sleep(1)
q = {f"{i}-abcdefg": {"id": str(n), "modulo": "convenio_tc", "acao": "convenios/pegar_anexos"} for i, n in enumerate((1100, 1165, 1166, 900))}
r = s.post(B + "api", data={"multi_request": "true", "params": json.dumps(q)}, headers={"X-Requested-With": "XMLHttpRequest", "Referer": B + "informacao/convenio_tc/id=1100"}, timeout=60); G["api"] = [r.status_code, r.text[:20000]]
for n in ("ipora", "ceres", "uruacu"): r = s.get(f"https://acessoainformacao.{n}.go.gov.br/cidadao/informacao/convenios_tc", timeout=40); G[n] = [r.status_code, dict(r.headers), r.text[:1500]]; time.sleep(1)
(S / "g.json.gz").write_bytes(gzip.compress(json.dumps(G).encode()))
