"""Anexos dos termos com entidades nos portais NucleoGov das prefeituras. Uso: nucleogov_docs.py saida tmp portal[/parte/de][+portal]. O PDF sai cifrado, e a lista também."""
import hashlib, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, quote
import requests
_a = sys.argv[1:]; sys.argv = ["x", _a[0], _a[1], "1", "amostra"]
from docs import T, S, log, LOG, empacota
from compacta import compacta, texto, paginas
import pretobranco
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"; A = json.load(open(Path(__file__).parent / "ng_alvos.json")); fim = time.time() + 130 * 60
NAO = re.compile(r"(?i)empenho|nota.?fiscal|certid|\bcnd\b|\brg\b|\bcpf\b|identidade|comprovante|liquida[cç]|ordem de pag|extrato do forn|fotos?\b|balancete|declara[cç][aã]o|alvar[aá]|cart[aã]o cnpj"); pasta = T / "sai"; pasta.mkdir(parents=True, exist_ok=True); R = []; J = []
fila = _a[2].split("+") if not _a[2].startswith("grupo") else json.load(open(Path(__file__).parent / "ng_grupos.json"))[int(_a[2][5:])]; voltas = {}
while fila:
    parte = fila.pop(0); n, *q = parte.split("/"); ids = A[n]; ids = ids[int(q[0])::int(q[1])] if q else ids
    B = f"https://acessoainformacao.{n}.go.gov.br/"; s = requests.Session(); s.headers["User-Agent"] = UA; ruim = 0; v = 0
    try: s.get(B + "cidadao/informacao/convenios_tc", timeout=60)
    except requests.RequestException as e:                               # fora do ar agora: volta no fim da fila, com calma
        voltas[n] = voltas.get(n, 0) + 1; log(n, "não abre", voltas[n], repr(e)[:60])
        if voltas[n] < 4: fila.append(parte); time.sleep(20)
        continue
    for i in range(0, len(ids), 10):
        lote = ids[i:i + 10]; p = {f"{k}-{x}": {"id": str(x), "modulo": "convenio_tc", "acao": "convenios/pegar_anexos"} for k, x in enumerate(lote)}
        for t in range(4):
            try:
                r = s.post(B + "api", data={"multi_request": "true", "params": json.dumps(p)}, headers={"X-Requested-With": "XMLHttpRequest", "Referer": B + f"informacao/convenio_tc/id={lote[0]}"}, timeout=90); j = r.json(); break
            except (requests.RequestException, ValueError): j = None; time.sleep(30 * (t + 1))
        if j is None: ruim += 1; log(n, "sem resposta no lote", i, r.status_code if "r" in dir() else ""); continue
        if i == 0: log(n, "exemplo", type(j).__name__, list(j)[:2] if isinstance(j, dict) else "", re.sub(r'"[^"]{60,}"', '""', json.dumps(j, ensure_ascii=False))[:700])
        for k, x in enumerate(lote):
            y = j.get(f"{k}-{x}") if isinstance(j, dict) else j[k] if k < len(j) else None; y = y.get("dados", y) if isinstance(y, dict) else y; y = list(y.values()) if isinstance(y, dict) else y or []
            for z in y:
                if isinstance(z, dict): R.append({"portal": n, "termo": x, **{c: z.get(c) for c in ("midia_id", "midia", "tipo", "titulo", "descricao", "download_url", "data_publicacao", "data", "aditivo", "aditivo_id", "tamanho")}}); v += 1
        time.sleep(.8)
    log(n, "termos", len(ids), "anexos", v); time.sleep(3)
def pega(z):
    n = z["portal"]; B = f"https://acessoainformacao.{n}.go.gov.br/"; u = z.get("download_url") or (f"https://{n}.nucleogov.com.br/{z['tipo']}/{z['midia']}"); return urljoin(B, u)
def um(z):
    nm = f"{z.get('descricao') or ''} {z.get('titulo') or ''}"
    if z.get("aditivo") or not (z.get("midia") or z.get("download_url")): return {**z, "pulado": "aditivo sem arquivo"}
    if NAO.search(nm) and not re.search(r"(?i)plano|projeto|termo|fomento", nm): return {**z, "pulado": "documento de apoio"}
    if time.time() > fim: return {**z, "erro": "sem tempo"}
    u = pega(z); h = hashlib.sha1(f"{z['portal']}{z.get('midia_id')}{z.get('midia')}".encode()).hexdigest()[:10]; o = T / f"o-{h}.pdf"
    for t in range(3):
        try:
            r = requests.get(u, headers={"User-Agent": UA}, timeout=150)
            if r.status_code == 200: break
        except requests.RequestException as e: r = None
        time.sleep(12 * (t + 1))
    if r is None or r.status_code != 200: return {**z, "erro": r is not None and r.status_code, "url": u}
    if b"%PDF-" not in r.content[:1024]: return {**z, "erro": "não é PDF", "url": u, "bytes": len(r.content)}
    if len(r.content) > 80_000_000: return {**z, "erro": "grande demais", "bytes": len(r.content), "url": u}
    o.write_bytes(r.content[r.content.index(b"%PDF-"):]); k = paginas(o)
    if k > 250: o.unlink(); return {**z, "erro": "mais de 250 páginas", "paginas": k, "url": u}
    try:
        q = T / f"q-{h}.pdf"; pb = pretobranco.roda(o, q)
        if pb and paginas(q) == k and q.stat().st_size < o.stat().st_size: q.replace(o)
        q.unlink(missing_ok=True)
    except Exception as e: log("preto e branco", h, repr(e)[:90])
    try: y = compacta(o, pasta / f"{h}.pdf")
    except Exception as e: y = {"erro": repr(e)[:150]}
    o.unlink(missing_ok=True)
    if not isinstance(y, tuple): return {**z, **y, "url": u}
    (pasta / f"{h}.txt").write_text(y[1], encoding="utf-8"); return {**z, **y[0], "bytes": len(r.content), "arquivo": h, "url": u}
with ThreadPoolExecutor(4) as ex: R = list(ex.map(um, sorted(R, key=lambda z: not re.search(r"(?i)plano|projeto|termo|fomento|colabora|conv[eê]nio", f"{z.get('descricao')} {z.get('titulo')}"))))
from collections import Counter
log("guardados", sum("arquivo" in r for r in R), "de", len(R), "bytes", sum(r.get("final") or 0 for r in R), Counter(str(r.get("erro") or r.get("pulado")) for r in R).most_common(12))
(pasta / "ng.json").write_text(json.dumps(R, ensure_ascii=False)); empacota("ng", [{"n": len(R)}]); (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
