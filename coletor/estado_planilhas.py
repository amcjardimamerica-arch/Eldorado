"""As planilhas que as secretarias de Goiás põem nas páginas de convênios e parcerias (o arquivo original que a página oferece)."""
import json, re, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
from bs4 import BeautifulSoup
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (Eldorado; dados abertos)"; G = "https://goias.gov.br/"; LOG = []
SEC = "social saude cultura esporte educacao retomada agricultura meioambiente inovacao infraestrutura governo administracao seguranca casacivil turismo goiasturismo emater fapeg agehab economia juventude comunicacao goiassocial idtech agrodefesa detran industriaecomercio sic secti seel seduc secult serint sgg".split()
def g(u, **k):
    for i in range(3):
        try:
            r = s.get(u, timeout=40, **k)
            if r.status_code != 429: return r
        except Exception: pass
        time.sleep(3 * (i + 1))
QUER = re.compile(r"(?i)conv[eê]nio|parceri|fomento|colabora|emenda|repasse|transfer[eê]ncia|chamamento|terceiro.setor|entidade")
def paginas(sec):
    achou = {}
    for q in ("convenio", "parceria", "fomento", "emenda", "chamamento", "entidades"):
        r = g(f"{G}{sec}/wp-json/wp/v2/pages", params={"search": q, "per_page": 50, "_fields": "link,title,modified"})
        if r is None or r.status_code != 200: break
        try:
            for x in r.json():
                achou[x["link"]] = (re.sub("<.*?>", "", x["title"]["rendered"]), x.get("modified", "")[:10])
        except Exception: break
    return sec, achou
P = {}
with ThreadPoolExecutor(5) as ex:
    for sec, a in ex.map(paginas, SEC): LOG.append(f"# {sec} {len(a)}"); P.update(a)
def le(u):
    r = g(u)
    if r is None or r.status_code != 200: return u, None
    b = BeautifulSoup(r.text, "html.parser"); d = {"url": u, "titulo": P[u][0], "mod": P[u][1], "planilhas": [c.get("data-original-url") for c in b.select(".planilhaview-container")], "tabelas": sum(len(t.select("tr")) for t in b.select("table")),
         "links": [[a.get_text(" ", strip=True)[:200], urllib.parse.urljoin(u, a["href"])] for a in b.select("a[href]") if re.search(r"(?i)\.(pdf|xlsx?|csv|ods|docx?)($|\?)", a["href"])]}
    if d["tabelas"] > 3: d["linhas"] = [[re.sub(r"\s+", " ", c.get_text(" ", strip=True)) + "".join(" <" + urllib.parse.urljoin(u, a["href"]) + ">" for a in c.select("a[href]")) for c in tr.select("th,td")] for tr in b.select("table tr")]
    return u, d
with ThreadPoolExecutor(6) as ex: D = [d for _, d in ex.map(le, sorted(P)) if d]
vis = set()
for d in D:
    for p in d["planilhas"]:
        if p and p not in vis:
            vis.add(p); r = g(p)
            if r is not None and r.status_code == 200: n = re.sub(r"[^\w.-]+", "_", "_".join(urllib.parse.urlsplit(p).path.split("/")[-1:]))[-90:]; (S / n).write_bytes(r.content); LOG.append(f"planilha {len(r.content)} {n} | {d['titulo']} | {d['url']}")
            else: LOG.append(f"falhou {p}")
import gzip
(S / "paginas.json.gz").write_bytes(gzip.compress(json.dumps(D, ensure_ascii=False).encode()))
for d in D: LOG.append(f"{d['url']} | {d['titulo'][:80]} | {d['mod']} | planilhas {len(d['planilhas'])} | linhas {d['tabelas']} | documentos {len(d['links'])}")
(S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
