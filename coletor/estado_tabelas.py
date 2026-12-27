"""As tabelas inteiras das páginas do Estado que listam termos, convênios e parcerias, com os endereços dos documentos."""
import gzip, json, re, sys, time, urllib.parse
from pathlib import Path
import requests
from bs4 import BeautifulSoup
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (Eldorado; dados abertos)"; G = "https://goias.gov.br/"
P = ["saude/convenios-concedidos/", "saude/convenios/", "social/entidades-que-recebem-auxilio-ou-tem-convenio-com-o-estado/", "social/74806-2/", "social/58130-2/", "social/parcerias-firmadas-entre-suas-pastas-com-entidades/",
     "social/acordos-convenios-parcerias-termos-e-transferencias/", "social/goias-social/", "cultura/termos-de-fomento/", "cultura/convenios-e-acordos/", "esporte/convenios/", "educacao/termos-de-colaboracao-termos-de-fomento-acordos-de-cooperacao/",
     "meioambiente/convenios/", "retomada/", "seapa/", "agricultura/convenios/", "seguranca/convenios/", "inovacao/convenios/", "infraestrutura/convenios/", "governo/convenios/", "administracao/convenios/"]
pdfs = ["social/wp-content/uploads/sites/24/2025/07/Goias-inclusivo.pdf", "social/wp-content/uploads/sites/24/2025/01/DIARIO-OFICIAL-RESULTADO-DEFINITIVO.pdf"]
sai = []; t_ = lambda x: re.sub(r"\s+", " ", x.get_text(" ", strip=True))
for p in P:
    try: r = s.get(G + p, timeout=90)
    except Exception as e: sai.append({"p": p, "erro": repr(e)[:100]}); continue
    b = BeautifulSoup(r.text, "html.parser"); d = {"p": p, "http": r.status_code, "url": r.url, "titulo": t_(b.title) if b.title else "", "tabelas": [], "links": []}
    c = b.select_one("main") or b.select_one(".entry-content") or b
    for t in b.select("table"):
        L = []
        for tr in t.select("tr"): L.append([[t_(x), [urllib.parse.urljoin(r.url, a["href"]) for a in x.select("a[href]")]] for x in tr.select("th,td")])
        d["tabelas"].append(L)
    for a in c.select("a[href]"):
        u = urllib.parse.urljoin(r.url, a["href"])
        if re.search(r"(?i)\.pdf|\.xlsx?|\.csv|\.ods|\.docx?|convenio|parceri|termo|fomento|colabora|emenda", u + t_(a)):
            q = a.find_parent(["li", "p", "tr"]); d["links"].append([t_(a)[:300], u, t_(q)[:900] if q else ""])
    print(p, r.status_code, len(d["tabelas"]), sum(map(len, d["tabelas"])), len(d["links"]), flush=True); sai.append(d); time.sleep(1)
(S / "tabelas.json.gz").write_bytes(gzip.compress(json.dumps(sai, ensure_ascii=False).encode()))
for u in pdfs:
    r = s.get(G + u, timeout=90)
    if r.status_code == 200: (S / u.rsplit("/", 1)[-1]).write_bytes(r.content)
(S / "resumo.txt").write_text("\n".join(f"{d['p']} {d.get('http')} {sum(map(len, d.get('tabelas', [])))} linhas {len(d.get('links', []))} links" for d in sai), encoding="utf-8")
