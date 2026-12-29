"""Os documentos públicos de cada parceria (termo, convênio, plano de trabalho). Lê como visitante o que o próprio portal abre a qualquer pessoa.
Uso: docs.py saida tmp [quantos]   O PDF nunca fica aberto aqui: sai cifrado."""
import csv, gzip, hashlib, io, json, re, sys, time, threading, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
from bs4 import BeautifulSoup
D = "https://discricionarias.transferegov.sistema.gov.br"
S = Path(sys.argv[1]).resolve(); T = Path(sys.argv[2]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 10**6
S.mkdir(parents=True, exist_ok=True); T.mkdir(parents=True, exist_ok=True); LOG = []; TR = threading.Lock()
def log(*a):
    t = time.strftime("%H:%M:%S ") + " ".join(map(str, a))
    with TR: LOG.append(t[:3000]); print(t[:400], flush=True)
class Visita:
    """Uma visita de «Acesso Livre»: a página inicial passa por um formulário que o navegador envia sozinho."""
    def __init__(s): s.s = requests.Session(); s.s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
    def pede(s, u, dados=None, n=4, de=None):
        for i in range(n):
            try:
                h = {"Referer": de} if de else {}                  # como o navegador: diz de que página veio (o endereço público do «Acesso Livre»)
                r = s.s.post(u, data=dados, timeout=90, headers=h) if dados is not None else s.s.get(u, timeout=90, headers=h)
                if r.status_code < 500: return r
                log("  http", r.status_code, u[-90:])
            except requests.RequestException as e: log("  rede", repr(e)[:120])
            time.sleep(6 * (i + 1))
        return None
    def pagina(s, u, dados=None):
        r = s.pede(u, dados)
        for _ in range(8):
            if r is None: return None, None
            if "html" not in (r.headers.get("content-type") or ""): return r, None
            b = BeautifulSoup(r.text, "lxml"); f = b.find("form")
            if f and re.search("Post Binding|SAMLRe|onload=.{0,40}submit", r.text[:3000]) and len(r.text) < 60000:
                r = s.pede(urllib.parse.urljoin(r.url, f.get("action") or ""), {i.get("name"): i.get("value") or "" for i in f.select("input[name]")}, de=r.url); continue
            return r, b
        return r, None
def botoes(b, base):
    sai = []
    for x in b.select("a,input,button"):
        z = " ".join([x.get("href") or "", x.get("onclick") or ""]); t = (x.get_text(" ", strip=True) or x.get("value") or "")
        if not re.search(r"(?i)baixar|download", z + " " + t): continue
        m = re.search(r"""['"]((?:https?://|/)?[^'"\s]*(?:\.do|ownload)[^'"]*)['"]""", z) or re.search(r"((?:https?://|/)[^'\"\s]*(?:\.do|ownload)[^'\"\s]*)", z)
        tr = x.find_parent("tr"); nome = re.sub(r"\s+", " ", tr.get_text(" ", strip=True) if tr else t)
        sai.append((nome[:200], urllib.parse.urljoin(base, m.group(1).replace("&amp;", "&")) if m else "", z[:300]))
    return sai
def liga(b, base, rotulo):
    for x in b.select("a,input,button"):
        if re.search(rotulo, (x.get_text(" ", strip=True) or x.get("value") or "")):
            z = " ".join([x.get("href") or "", x.get("onclick") or ""]); m = re.search(r"""((?:https?://|/)[^'"\s;)]+\.do[^'"\s;)]*)""", z)
            f = x.find_parent("form")
            return urllib.parse.urljoin(base, m.group(1).replace("&amp;", "&")) if m else None, z[:300], (f.get("action"), {i.get("name"): i.get("value") or "" for i in f.select("input[type=hidden][name]")}) if f else None
    return None, "", None
def abre(v, idp):
    r, b = v.pagina(f"{D}/voluntarias/ConsultarProposta/ResultadoDaConsultaDePropostaDetalharProposta.do?idProposta={idp}&Usr=guest&Pwd=guest"); return r, b
QUER = re.compile(r"(?i)plano|trabalho|\bPT\b|termo|conv[eê]nio|foment|colabora|projeto|parceria|acordo|\bTF\b|\bTC\b|proposta|minuta|t[eé]cnico")
NAO = re.compile(r"(?i)declara|certid|cauc|cepim|publica|d\.?o\.?u|di[aá]rio|extrato|curr[ií]|portf|atestado|\bata\b|estatut|cnpj|\brg\b|\bcpf\b|identidade|comprov|cota[cç]|or[cç]amento|checklist|lista de verif|recibo|nota fiscal|banc[aá]ri|dilig|resid|procura|parecer|not?ta t[eé]cnica|of[ií]cio|e-?mail|foto|empenho|nomea|posse|ci[eê]ncia|concord|cndt|fgts|tribut")
def listar(v, r0):
    """Os documentos que a página pública do instrumento lista: os do termo e os anexos da proposta."""
    r, b = abre(v, r0["ID_PROPOSTA"]); L = []
    if not b or "Acesso Livre" not in b.get_text(): return None
    for n, u, _ in botoes(b, r.url): L.append((n, u, "termo" if "AnexoConvenio" in u else "proposta"))
    r2, b2 = v.pagina(f"{D}/voluntarias/proposta/SelecionarObjeto/SelecionarObjeto.do?destino=ListarAnexosGenericos")
    if b2:
        for rot in ("Listar Anexos Proposta",):
            u2, z2, f2 = liga(b2, r2.url, rot); r3, b3 = (v.pagina(u2) if u2 else v.pagina(f"{D}/voluntarias/ListarAnexosGenericos/AnexosExibirAnexosProposta.do"))
            if b3: L += [(n, u, "anexo") for n, u, _ in botoes(b3, r3.url)]
    vis = set(); sai = []
    for n, u, t in L:
        n = re.sub(r"\s*(\d{4}-\d\d-\d\d 00:00:00\.0|\d\d/\d\d/\d{4})?\s*Baixar.*$", "", n)
        if u and u not in vis: vis.add(u); sai.append((n, u, t))
    return sai
def serve(n, t): return bool(re.search(r"(?i)\.(pdf|docx?|odt|zip|rar|jpe?g|png|xlsx?)$", n)) and (bool(QUER.search(n)) or t == "termo") and not NAO.search(re.sub(r"(?i)termo", "", n) if t == "termo" and re.search("(?i)termo", n) else n)
def cifra(p, s):
    import subprocess; subprocess.run(["openssl", "smime", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-in", str(p), "-out", str(s), str(Path(__file__).parent / "publica.pem")], check=True)
def um(r0, medir=None):
    from compacta import compacta
    v = getattr(LOCAL, "v", None) or Visita(); LOCAL.v = v; nr = r0["NR_CONVENIO"].replace("/", "-"); L = None
    for _ in range(3):
        L = listar(v, r0)
        if L is not None: break
        LOCAL.v = v = Visita(); time.sleep(5)
    if L is None: log("não abriu", nr); return {"nr": nr, "id": r0["ID_PROPOSTA"], "erro": "não abriu"}
    reg = {"nr": nr, "id": r0["ID_PROPOSTA"], "lista": [(n, t) for n, _, t in L], "docs": []}; pasta = T / "sai"; pasta.mkdir(exist_ok=True); vistos = set()
    for k, (n, u, t) in enumerate(x for x in L if serve(x[0], x[2])):
        r = v.pede(u)
        if r is None or r.status_code != 200 or len(r.content) < 200: reg["docs"].append({"nome": n, "erro": r is not None and r.status_code}); continue
        h = hashlib.sha256(r.content).hexdigest()
        if h in vistos: continue
        vistos.add(h); d = {"nome": n, "tipo": t, "sha": h[:16], "bytes": len(r.content), "url": u}; o = T / f"{nr}-{k}.pdf"; o.write_bytes(r.content)
        if r.content[:5] != b"%PDF-" and b"%PDF-" in r.content[:1024]: o.write_bytes(r.content[r.content.index(b"%PDF-"):])
        if o.read_bytes()[:5] == b"%PDF-":
            try:
                x = compacta(o, pasta / f"{nr}__{k:02d}.pdf", medir=medir)
                if isinstance(x, tuple): d.update(x[0]); (pasta / f"{nr}__{k:02d}.txt").write_text(x[1], encoding="utf-8"); d["arquivo"] = f"{nr}__{k:02d}"
                else: d.update(x)
            except Exception as e: d["erro"] = repr(e)[:200]
        else:
            ext = n.rsplit(".", 1)[-1].lower()[:4]; (pasta / f"{nr}__{k:02d}.{ext}").write_bytes(r.content); d["arquivo"] = f"{nr}__{k:02d}.{ext}"; d["outro"] = ext
        o.unlink(); reg["docs"].append(d)
    log(nr, len(L), "listados", len(reg["docs"]), "guardados", sum(d.get("bytes", 0) for d in reg["docs"]), ">", sum(d.get("final", 0) or 0 for d in reg["docs"])); return reg
LOCAL = threading.local()
def empacota(nome, R, parte=40_000_000):
    import tarfile
    (S / (nome + ".json")).write_text(json.dumps(R, ensure_ascii=False, indent=0), encoding="utf-8"); k = 0; peso = 0; t = None
    for f in sorted((T / "sai").glob("*")):
        if t is None or peso > parte: t and t.close(); k += 1; peso = 0; t = tarfile.open(T / f"{nome}-{k:02d}.tar", "w")
        t.add(f, f.name); peso += f.stat().st_size
    t and t.close()
    for a in T.glob(nome + "-*.tar"): cifra(a, S / (a.name + ".p7")); log("pacote", a.name, a.stat().st_size)
if __name__ == "__main__":
    P = csv.DictReader(io.StringIO(gzip.decompress((S.parent / "trilha" / "convenios_go.csv.gz").read_bytes()).decode()))
    modo = sys.argv[4] if len(sys.argv) > 4 else ""; velhos = modo.startswith("v"); modo = modo.lstrip("v")
    L = sorted((r for r in P if (r["ANO"] in ("2020", "2021") if velhos else r["ANO"] >= "2022")), key=lambda r: r["ID_PROPOSTA"]); log("instrumentos", "de 2020 e 2021" if velhos else "de 2022 em diante", len(L))
    if modo == "amostra": L = L[:: max(1, len(L) // N)][:N]
    elif modo: k, de = map(int, modo.split("/")); L = L[k::de]
    med = [(200, .6), (150, .76), (130, .9), (110, 1.1), (96, 1.3)] if modo == "amostra" else None
    with ThreadPoolExecutor(4) as ex: R = list(ex.map(lambda r: um(r, med), L))
    empacota("docs", R); (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
