"""Como os portais de transparência das prefeituras entregam a lista de parcerias (titular, 31/12/2026, 17h14)."""
import json, re, sys
from pathlib import Path
from urllib.parse import urljoin
import requests
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"; L = []
for u in ("https://acessoainformacao.rioverde.go.gov.br/cidadao/informacao/parcerias_acordos", "https://parcerias.senadorcanedo.go.gov.br/", "https://rioverde.go.gov.br/parcerias-com-oscs/", "https://www.jatai.go.gov.br/emendasimpositivas/"):
    try:
        t = s.get(u, timeout=60).text; b = (re.search(r'<base[^>]*href="([^"]+)"', t) or [0, u])[1]; js = [urljoin(b, x) for x in re.findall(r'<script[^>]*src="([^"]+)"', t)]; L.append(f"### {u} {len(t)} {js}")
        for n, c in [("html", t)] + [(j, s.get(j, timeout=60).text) for j in js if re.search(r"gov\.br|nucleo", j)][:25]:
            for m in list(re.finditer(r"ajax|\$\.post|fetch\(|axios|DataTable|getJSON|/api/|\.php", c))[:14]: L.append(n[-60:] + " :: " + re.sub(r"\s+", " ", c[max(0, m.start() - 120):m.end() + 260]))
        if "acesso" not in u: L.append(re.sub(r"\s+", " ", t)[-9000:])
    except Exception as e: L.append(u + repr(e)[:200])
(S / "r.txt").write_text("\n".join(L), encoding="utf-8")
