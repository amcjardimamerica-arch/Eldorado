"""Os termos, planos de trabalho e extratos que as secretarias de Goiás publicam em goias.gov.br e que citam uma entidade ou um processo da lista.
Uso: goias_docs.py saida tmp site[,site]   O PDF nunca fica aberto aqui: sai cifrado."""
import hashlib, html, json, os, re, subprocess, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
_a = sys.argv[1:]; sys.argv = ["x", _a[0], _a[1], "1", "amostra"]
from docs import T, S, log, LOG, empacota
from compacta import compacta, texto, paginas
G = "https://goias.gov.br/"; s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (Eldorado; dados abertos)"
A = json.load(open(Path(__file__).parent / "alvos.json")); CN = set(A["cnpjs"]); PR = set(A["processos"])
NOME = re.compile(r"(?i)foment|colabora|conv[eê]ni|parceri|plano.{0,4}(?:de.?)?trabalho|emenda|(?:^|[^a-z])termo|sei[_ -]?\d|extrat|repasse|osc|entidade|\d{15}|aditiv|chamamento|dispensa|inexigib|presta[cç]")
NAO = re.compile(r"(?i)licita|preg[aã]o|edital-?pregao|folha|di[aá]ria|passagen|remunera|balan[cç]o|ata-de-registro|concurso|resultado-?de-?exame")
def pega(u, **k):
    for i in range(4):
        try:
            r = s.get(u, timeout=120, **k)
            if r.status_code < 500: return r
        except requests.RequestException as e: log("  rede", u[-80:], repr(e)[:80])
        time.sleep(5 * (i + 1))
    return None
def tudo(site, tipo, campos, **q):
    sai = []; p = 1
    while p < 400:
        r = pega(f"{G}{site}/wp-json/wp/v2/{tipo}", params={"per_page": 100, "page": p, "after": "2020-01-01T00:00:00", "_fields": campos, **q})
        if r is None or r.status_code != 200: break
        j = r.json(); sai += j; n = int(r.headers.get("X-WP-TotalPages") or 1)
        if p >= n or not j: break
        p += 1
    return sai
def acha(t):
    d = re.sub(r"(?<=\d)[.\-/ ](?=\d)", "", t); n = set(re.findall(r"\d{14,15}", d)); return sorted({x for x in n if x in CN}), sorted({x for x in n if x in PR})
pasta = T / "sai"; pasta.mkdir(parents=True, exist_ok=True); alvo = {}; R = []
for site in _a[2].split(","):
    m = tudo(site, "media", "id,date,source_url,title,mime_type"); k = 0
    for x in m:
        u = x.get("source_url") or ""; n = urllib.parse.unquote(u.rsplit("/", 1)[-1]) + " " + html.unescape((x.get("title") or {}).get("rendered") or "")
        if u.lower().endswith(".pdf") and NOME.search(n) and not NAO.search(n): alvo.setdefault(u, {"site": site, "url": u, "data": x["date"][:10], "nome": n[:200]}); k += 1
    log(site, "arquivos", len(m), "candidatos", k)
    for q in ("termo", "extrato", "convênio", "emenda", "fomento"):
        for x in tudo(site, "posts", "id,date,link,title,content", search=q):
            t = re.sub(r"<[^>]+>", " ", html.unescape((x.get("content") or {}).get("rendered") or "")); c, p = acha(t)
            for u in re.findall(r'href="([^"]+\.pdf)"', (x.get("content") or {}).get("rendered") or ""): alvo.setdefault(html.unescape(u), {"site": site, "url": html.unescape(u), "data": x["date"][:10], "nome": html.unescape(x["title"]["rendered"])[:200]})
            if (c or p) and not any(z.get("post") == x["id"] and z["site"] == site for z in R): R.append({"site": site, "post": x["id"], "url": x["link"], "data": x["date"][:10], "nome": html.unescape(x["title"]["rendered"])[:200], "cnpjs": c, "processos": p}); (pasta / f"post-{site}-{x['id']}.txt").write_text(re.sub(r"[ \t]+", " ", t)[:20000], encoding="utf-8")
for q in S.parent.glob("estadodocs_*/estado.json"):
    for z in json.loads(q.read_text()): alvo.pop(z["url"], None) if z.get("arquivo") else None
log("candidatos", len(alvo), "publicações", len(R))
def espia(o, n):
    t = ""
    for a in sorted({1, 2, 3, n}):
        if a > n: continue
        b = o.with_suffix(f".{a}"); subprocess.run(["pdftoppm", "-r", "170", "-gray", "-f", str(a), "-l", str(a), "-singlefile", str(o), str(b)], capture_output=True, timeout=90)
        g = Path(str(b) + ".pgm")
        if g.exists():
            try: t += subprocess.run(["tesseract", str(g), "-", "-l", "por", "--psm", "6"], capture_output=True, timeout=90, env={**os.environ, "OMP_THREAD_LIMIT": "1"}).stdout.decode("utf-8", "replace")
            except subprocess.TimeoutExpired: pass
            g.unlink()
    return t
def um(x):
    h = hashlib.sha1(x["url"].encode()).hexdigest()[:10]; o = T / f"o-{h}.pdf"; r = pega(x["url"])
    if r is None or r.status_code != 200: return {**x, "erro": r is not None and r.status_code}
    if b"%PDF-" not in r.content[:1024]: return {**x, "erro": "não é PDF"}
    if len(r.content) > 60_000_000: return {**x, "erro": "grande demais", "bytes": len(r.content)}
    o.write_bytes(r.content[r.content.index(b"%PDF-"):]); n = paginas(o); t = texto(o); c, p = acha(t + " " + x["nome"]); magro = len(re.sub(r"\s", "", t)) < 80 * max(n, 1)
    if len(c) > 6 or n > 400: o.unlink(); return {**x, "cnpjs": c[:400], "processos": p[:400], "paginas": n, "lista": True}
    if magro and not (c or p) and n <= 60:                    # digitalizado: lê só o começo e o fim para saber se é de alguém da lista
        c, p = acha(espia(o, n) + " " + x["nome"])
    if not (c or p): o.unlink(); return {**x, "fora": True, "paginas": n}
    try: y = compacta(o, pasta / f"{h}.pdf")
    except Exception as e: o.unlink(); return {**x, "erro": repr(e)[:200], "cnpjs": c, "processos": p}
    o.unlink()
    if not isinstance(y, tuple): return {**x, **y}
    if magro: c, p = acha(y[1] + " " + x["nome"])
    if not (c or p): (pasta / f"{h}.pdf").unlink(); return {**x, "fora": True, "paginas": n, "lido_da_imagem": True}
    (pasta / f"{h}.txt").write_text(y[1], encoding="utf-8"); return {**x, **y[0], "bytes": len(r.content), "arquivo": h, "cnpjs": c, "processos": p}
fim = time.time() + 50 * 60
def seguro(x): return um(x) if time.time() < fim else {**x, "erro": "sem tempo"}
with ThreadPoolExecutor(5) as ex: R += list(ex.map(seguro, sorted(alvo.values(), key=lambda x: (bool(re.search(r"(?i)foment|colabora|conv[eê]ni|parceri|trabalho|emenda|termo|20\d{13}", x["nome"])), x["data"]), reverse=True)))
log("guardados", sum("arquivo" in r for r in R), "listas", sum(bool(r.get("lista")) for r in R), "fora", sum(bool(r.get("fora")) for r in R), "erro", sum("erro" in r for r in R), "bytes", sum(r.get("final", 0) for r in R))
empacota("goias", R); (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
