"""O que as próprias entidades publicam (Lei 13.019/2014, artigo 11): planos de trabalho, termos, relatórios. Só páginas abertas, até 25 páginas por site, com pausa. O texto vai cifrado."""
import hashlib, json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlparse, urldefrag, unquote
from urllib.robotparser import RobotFileParser
import requests
sys.path.insert(0, str(Path(__file__).parent))
from bs4 import BeautifulSoup
S, T = Path(sys.argv[1]), Path(sys.argv[2]); S.mkdir(parents=True, exist_ok=True); T.mkdir(parents=True, exist_ok=True); D = T / "docs"; D.mkdir(exist_ok=True)
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
CH = re.compile(r"transpar|parceri|fomento|colabora|presta\w*.{0,4}(de.)?contas|plano.{0,4}de.{0,4}trabalho|conv[eê]nio|emenda|termo|document|publica|projeto|13\.?019|lei-de-acesso|institucional", re.I)
DOC = re.compile(r"plano.{0,6}(de.{0,4})?trabalho|termo.{0,6}(de.{0,4})?(fomento|colabora|parceria|coopera)|conv[eê]nio|presta\w*.{0,6}contas|emenda|parecer|relat[oó]rio.{0,12}(objeto|execu|cumpr)|plano.{0,6}aplica", re.I)
def um(a):
    try: return um_(a)
    except Exception as e: return {"cnpj": a[0], "url": a[1], "paginas": 0, "docs": [], "erro": repr(e)[:80]}
def um_(a):
    s = requests.Session(); s.headers["User-Agent"] = UA; cn, url = a[:2]; cs = a[2] if len(a) > 2 else [cn]; ok = len(a) == 2; h = urlparse(url).netloc.replace("www.", ""); rb = RobotFileParser(); r = {"cnpj": cn, "url": url, "paginas": 0, "docs": [], "erro": ""}
    try: rb.parse(s.get(urljoin(url, "/robots.txt"), timeout=15).text.splitlines())
    except Exception: rb.parse([])
    fila, vis, dv, fim = [(0, url)], set(), {}, time.time() + 240
    while fila and r["paginas"] < 25 and time.time() < fim:
        fila.sort(key=lambda z: z[0]); _, u = fila.pop(0); u = urldefrag(u)[0]
        if u in vis or not rb.can_fetch("*", u): continue
        vis.add(u)
        try:
            q = s.get(u, timeout=20)
            if q.status_code != 200 or "html" not in q.headers.get("content-type", ""): r["erro"] = r["erro"] or (str(q.status_code) if q.status_code != 200 else ""); continue
        except Exception as e: r["erro"] = r["erro"] or type(e).__name__; continue
        r["paginas"] += 1; b = BeautifulSoup(q.text, "lxml")
        if not ok:
            t_ = re.sub(r"\W", "", b.get_text(" ")).lower(); ok = any(c in t_ for c in cs) or any(len(n) > 9 and re.sub(r"\W", "", n).lower() in t_ for n in a[3])
            if not ok and r["paginas"] >= 3: r["erro"] = "não confere"; break
        r["cn2"] = next((c for c in cs if c in re.sub(r"\D", "", q.text)), r.get("cn2") or cn)
        for l in b.find_all("a", href=True):
            try: v = urljoin(q.url, l["href"].strip()); urlparse(v).netloc
            except ValueError: continue
            n = re.sub(r"\s+", " ", l.get_text(" ", strip=True))[:160]; p = urlparse(v); alvo = unquote(v) + " " + n
            if p.scheme not in ("http", "https"): continue
            if re.search(r"\.(pdf|docx?|odt|xlsx?|zip)(\?|$)", v, re.I) or "drive.google.com/file" in v or "drive.google.com/open" in v:
                if v not in dv: dv[v] = [n, u, bool(DOC.search(alvo))]
            elif "drive.google.com/drive" in v: dv.setdefault(v, [n, u, True])
            elif p.netloc.replace("www.", "") == h and v not in vis and not re.search(r"\.(jpe?g|png|gif|mp4|webp|svg)$|/(tag|author|feed|wp-json)/|[?&](replytocom|share)=", v, re.I):
                fila.append((0 if DOC.search(alvo) else 1 if CH.search(alvo) else 6, v))
        time.sleep(.5)
    n = 0; r["ok"] = ok
    for v, (t, de, bom) in (dv.items() if ok else ()):
        x = {"u": v, "n": t, "de": de, "bom": bom}
        if bom and n < 60 and time.time() < fim + 200:
            w = v; m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=)([\w-]{20,})", v)
            if m: w = "https://drive.google.com/uc?export=download&id=" + m[1]
            try:
                q = s.get(w, timeout=40); c = q.content; n += 1
                if c[:4] == b"%PDF" and len(c) < 40_000_000:
                    k = hashlib.sha256(c).hexdigest()[:20]; f = D / (k + ".pdf"); f.write_bytes(c); x["arquivo"] = k; x["b"] = len(c)
                    x["texto"] = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")[:400000]
                    i = subprocess.run(["pdfinfo", str(f)], capture_output=True, timeout=30).stdout.decode("utf-8", "replace"); m = re.search(r"Pages:\s+(\d+)", i); x["pg"] = int(m[1]) if m else 0
                else: x["tipo"] = q.headers.get("content-type", "")[:40] + " " + str(q.status_code)
            except Exception as e: x["tipo"] = type(e).__name__
            time.sleep(.3)
        r["docs"].append(x)
    return r
A = json.load(open(Path(__file__).parent / (sys.argv[3] if len(sys.argv) > 3 else "sites.json"))); R = []
with ThreadPoolExecutor(16) as ex:
    for r in ex.map(um, A): R.append(r); print(r["cnpj"], r["paginas"], len(r["docs"]), sum("arquivo" in d for d in r["docs"]), r["erro"], flush=True)
(T / "sites_oscs.json").write_text(json.dumps(R, ensure_ascii=False)); (S / "resumo.json").write_text(json.dumps([[r["cnpj"], r["paginas"], len(r["docs"]), sum("arquivo" in d for d in r["docs"]), r["erro"]] for r in R]))
sys.argv = [sys.argv[0], str(S), str(T)]
subprocess.run(["tar", "cf", "t.tar", "sites_oscs.json", "docs"], cwd=T, check=True); subprocess.run(["split", "-b", "40m", "t.tar", "parte."], cwd=T, check=True)
for p in sorted(T.glob("parte.*")):
    subprocess.run(["openssl", "smime", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-in", str(p), "-out", str(S / (p.name + ".p7")), str(Path(__file__).parent / "publica.pem")], check=True)
