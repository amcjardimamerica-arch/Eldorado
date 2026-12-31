"""O que os Diários Oficiais do Estado e de Goiânia publicaram sobre parceria, emenda ou repasse que cita uma entidade ou um processo da lista.
Uso: diarios.py saida tmp estado|goiania k/n [desde]   O trecho sai cifrado: o texto oficial pode trazer CPF de dirigente."""
import datetime as dt, gzip, json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
_a = sys.argv[1:]; sys.argv = ["x", _a[0], _a[1], "1", "amostra"]
from docs import T, S, log, LOG, empacota
esfera = _a[2]; k, n = map(int, _a[3].split("/")); desde = int(_a[4]) if len(_a) > 4 else 2020
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (Eldorado; dados abertos)"
A = json.load(open(Path(__file__).parent / "alvos.json")); CN = set(A["cnpjs"]); PR = set(A["processos"]); fim = time.time() + 4.5 * 3600
TEMA = re.compile(r"(?i)foment|colabora[cç]|conv[eê]nio|parceri|emenda|plano de trabalho|repasse|subven|chamamento|inexigib|dispensa de|presta[cç][aã]o de contas|aux[ií]lio|contribui[cç]")
ATO = re.compile(r"(?i)(?:extrato|termo)\s+d[eo]s?\s+(?:[^\n]{0,40}\s)?(?:fomento|colabora[cç][aã]o|compromisso|conv[eê]nio)|organiza[cç](?:[aã]o|[oõ]es)\s+d[ae]\s+sociedade\s+civil|dispensa\s+de\s+chamamento|inexigibilidade\s+de\s+chamamento|emendas?\s+(?:parlamentar|impositiva)|presta[cç][aã]o\s+de\s+contas\s+(?:d[aoe]|referente|final|parcial)")
def pega(u, t=180, **q):
    for i in range(4):
        try:
            r = s.get(u, timeout=t, **q)
            if r.status_code < 500 and r.status_code not in (403, 429): return r
            log("espera", r.status_code, u[-40:])
        except requests.RequestException as e: log("rede", u[-70:], repr(e)[:70])
        time.sleep((25 if esfera == "estado" else 6) * (i + 1))
    return None
def edicoes():
    if esfera == "estado":                                     # as edições são numeradas em sequência; a data vem da própria capa
        for i in list(range(7515, 4040, -1))[k::n]: yield "", f"https://diariooficial.abc.go.gov.br/portal/edicoes/download/{i}", ""
    else:
        V = {}
        for a in range(desde, dt.date.today().year + 1):
            r = pega(f"https://www.goiania.go.gov.br/shtml//portal/casacivil/lista_diarios.asp?ano={a}"); h = r.text if r is not None else ""; m = re.findall(r"(?i)(?:href|open)\s*[=(]\s*[\"']([^\"']*?do_(\d{8})_(\d+)\.pdf)", h); log(a, r is not None and r.status_code, len(h), "edições", len(m))
            if not m: (S / f"lista-{a}.txt").write_text(h[:20000], encoding="utf-8")
            for u, d, z in m: V[f"https://www.goiania.go.gov.br/Download/legislacao/diariooficial/{d[:4]}/do_{d}_{z}.pdf"] = (f"{d[:4]}-{d[4:6]}-{d[6:]}", "nº " + z.lstrip("0"))
        for u in sorted(V)[k::n]: yield V[u][0], u, V[u][1]
NUM = re.compile(r"\d(?:[.\-/]?\s?[.\-/]?\d){12,16}")
def chaves(t):
    sai = []
    for q in (t, re.sub(r"[ \t]*\n[ \t]*", "", t)):
        for m in re.finditer(r"(?<!\d)\d[\d.\-/ ]{11,24}\d(?!\d)", q):
            z = re.sub(r"\D", "", m[0])
            if z in CN or z in PR: sai.append((z, m.start() if q is t else None))
    return sai
def um(e):
    d, u, nome = e
    if time.time() > fim: return {"d": d, "u": u, "erro": "sem tempo"}
    r = pega(u)
    if r is None or r.status_code != 200 or b"%PDF-" not in r.content[:1024]: return {"d": d, "u": u, "erro": r is not None and r.status_code}
    f = T / (re.sub(r"\W", "", u)[-40:] + ".pdf"); f.write_bytes(r.content)
    try: t = subprocess.run(["pdftotext", str(f), "-"], capture_output=True, timeout=400).stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired: t = ""
    f.unlink(); ps = t.split("\f"); sai = []
    if esfera == "estado":
        m = re.search(r"(\d{1,2})[ºo°]?\s+DE\s+([A-ZÇ]+)\s+DE\s+(20\d\d)", t[:6000].upper()); q = re.search(r"DI[ÁA]RIO OFICIAL/GO\s*N[°º]\s*([\d.]+)", t[:9000].upper()); MES = "JANEIRO FEVEREIRO MARÇO ABRIL MAIO JUNHO JULHO AGOSTO SETEMBRO OUTUBRO NOVEMBRO DEZEMBRO".split()
        d = f"{m[3]}-{MES.index(m[2]) + 1:02d}-{int(m[1]):02d}" if m and m[2] in MES else ""; nome = ("nº " + q[1].replace(".", "") if q else "") + (", suplemento" if "SUPLEMENTO" in t[:3000].upper() else "")
        if d and d < "2020": return {"d": d, "u": u, "fora": True}
    pula = -1
    if esfera == "estado" and (M := list(re.finditer(r"<#ABC#(\d+)#(\d+)#\d+(/?)>", t))):      # o Diário do Estado marca onde cada ato começa e termina
        ab = []; txt = {}; pag = {}; fimt = 0
        for m in M + [None]:
            z = t[fimt: m.start() if m else len(t)]
            if ab: txt[ab[-1]] = txt.get(ab[-1], "") + z
            if m is None: break
            fimt = m.end(); q = m[1]
            if m[3]: ab = [a for a in ab if a != q]
            else: ab.append(q); pag.setdefault(q, int(m[2])); txt.setdefault(q, "")
        for q, z in txt.items():
            z = z.strip(); K = sorted({c for c, _ in chaves(z) if c})
            if len(z) > 120 and TEMA.search(z) and (K or ATO.search(z)): sai.append({"p": pag[q], "id": q, "k": K, "t": z[:60000]})
        return {"d": d, "u": u, "n": nome, "pg": len(ps), "mb": round(len(r.content) / 1e6, 1), "txt": len(t), "x": sai}
    for i, p in enumerate(ps):
        if i <= pula: continue
        C = chaves(p) + [("", m.start()) for m in ATO.finditer(p)]
        if not C: continue
        if esfera == "goiania" and len(p) < 9000:          # em Goiânia cada ato tem a sua página: vai inteira
            if not TEMA.search(p): continue
            j = i                                            # o ato segue até a página em que outro começa
            while j + 1 < len(ps) and j - i < 45 and not re.search(r"Prefeitura de Goi|SECRETARIA MUNICIPAL|C[aâ]mara Municipal", ps[j + 1][:330]): j += 1
            v = "\n".join(ps[i:j + 1]); sai.append({"p": i + 1, "ate": j + 1, "k": sorted({z for z, _ in chaves(v) if z}), "t": v}); pula = j; continue
        pos = sorted({(z, o if o is not None else p.find(z[:3])) for z, o in C}, key=lambda x: x[1]); jan = []
        for z, o in pos:
            o = max(o, 0)
            if jan and o - jan[-1][1] < 900: jan[-1][1] = o; jan[-1][2].add(z)
            else: jan.append([o, o, {z}])
        for a, b, zs in jan:
            x = p[max(0, a - 1500): b + 1900]
            if TEMA.search(x): sai.append({"p": i + 1, "k": sorted(z for z in zs if z), "t": x + (("\n[página seguinte]\n" + ps[i + 1][:1200]) if b + 1900 > len(p) and i + 1 < len(ps) else "")})
    return {"d": d, "u": u, "n": nome, "pg": len(ps), "mb": round(len(r.content) / 1e6, 1), "txt": len(t), "x": sai}
with ThreadPoolExecutor(2 if esfera == "estado" else 4) as ex: R = list(ex.map(um, edicoes()))
achou = {z for r in R for x in r.get("x", []) for z in x["k"]}; p = T / "sai"; p.mkdir(parents=True, exist_ok=True)
(p / "diario.json").write_text(json.dumps([r for r in R if r.get("x")], ensure_ascii=False), encoding="utf-8")
log(esfera, "edições", len(R), "com texto", sum(r.get("txt", 0) > 5000 for r in R), "erro", sum("erro" in r for r in R), "GB", round(sum(r.get("mb", 0) for r in R) / 1e3, 1), "trechos", sum(len(r.get("x", [])) for r in R), "processos", len(achou & PR), "entidades", len(achou & CN))
empacota("diario", [{q: r[q] for q in ("d", "u", "n", "pg", "txt", "erro") if q in r} for r in R]); (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
