import sys, re, requests; from pathlib import Path; from bs4 import BeautifulSoup
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0"; L = []
for u in ["https://goias.gov.br/social/74806-2/", "https://goias.gov.br/social/entidades-que-recebem-auxilio-ou-tem-convenio-com-o-estado/", "https://goias.gov.br/social/emendas-parlamentares/", "https://goias.gov.br/esporte/emendas-parlamentares/", "https://goias.gov.br/cultura/emendas-parlamentares/", "https://goias.gov.br/saude/emendas-parlamentares/", "https://goias.gov.br/esporte/convenios-concedidos/", "https://goias.gov.br/cultura/convenios-concedidos/", "https://goias.gov.br/social/convenios-concedidos/"]:
    r = s.get(u, timeout=60); L.append(f"{r.status_code} {u} {r.url}")
    for c in BeautifulSoup(r.text, "html.parser").select(".planilhaview-container"):
        p = c["data-original-url"]; q = s.get(p, timeout=90); n = re.sub(r"[^\w.-]+", "_", p.rsplit("/", 1)[-1])[-90:]; L.append(f"   {q.status_code} {len(q.content)} {p}")
        if q.status_code == 200: (S / n).write_bytes(q.content)
(S / "registro.txt").write_text("\n".join(L), encoding="utf-8")
