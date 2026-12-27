"""Os documentos (termos de fomento, colaboração e convênios) que o Estado publica com as listas da SEDS e da SES: baixa, compacta e cifra."""
import gzip, hashlib, json, re, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
_a = sys.argv[1:]; sys.argv = ["x", _a[0], _a[1], "1", "amostra"]
from docs import T, S, log, LOG, empacota
from compacta import compacta
k, n = map(int, _a[2].split("/")); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (Eldorado; dados abertos)"
tab = {p["p"]: p for p in json.loads(gzip.decompress((S.parent / "estado_tabelas" / "tabelas.json.gz").read_bytes()))}; L = {}
for p, cn, nr, nome, ob in (("social/58130-2/", 2, 5, 1, 4), ("saude/convenios-concedidos/", 2, 3, 1, 5), ("social/parcerias-firmadas-entre-suas-pastas-com-entidades/", 1, 4, 0, 6)):
    for l in tab[p]["tabelas"][0][1:]:
        for c in l:
            for u in c[1]:
                if re.search(r"(?i)\.pdf", u) and "mailto" not in u: L.setdefault(u, {"pagina": p, "cnpj": re.sub(r"\D", "", l[cn][0]).zfill(14), "nr": l[nr][0], "nome": l[nome][0], "objeto": l[ob][0], "url": u})
I = [L[u] for u in sorted(L)][k::n]; log("documentos", len(L), "nesta parte", len(I)); pasta = T / "sai"; pasta.mkdir(parents=True, exist_ok=True)
def um(x):
    h = hashlib.sha1(x["url"].encode()).hexdigest()[:10]; o = T / f"o-{h}.pdf"
    for i in range(3):
        try:
            r = s.get(x["url"], timeout=120)
            if r.status_code == 200: break
        except Exception as e: r = None
        time.sleep(4)
    if r is None or r.status_code != 200: return {**x, "erro": r is not None and r.status_code}
    if b"%PDF-" not in r.content[:1024]: return {**x, "erro": "não é PDF"}
    o.write_bytes(r.content[r.content.index(b"%PDF-"):])
    try: y = compacta(o, pasta / f"{h}.pdf")
    except Exception as e: return {**x, "erro": repr(e)[:200]}
    o.unlink()
    if not isinstance(y, tuple): return {**x, **y}
    (pasta / f"{h}.txt").write_text(y[1], encoding="utf-8"); return {**x, **y[0], "bytes": len(r.content), "arquivo": h}
with ThreadPoolExecutor(3) as ex: R = list(ex.map(um, I))
log("ok", sum("arquivo" in r for r in R), "erro", sum("erro" in r for r in R), "bytes", sum(r.get("bytes", 0) for r in R), ">", sum(r.get("final", 0) for r in R)); empacota("estado", R); (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
