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
if __name__ == "__main__":
    P = csv.DictReader(io.StringIO(gzip.decompress((S.parent / "trilha" / "convenios_go.csv.gz").read_bytes()).decode()))
    L = [r for r in P if r["ANO"] >= "2022"]; log("instrumentos de 2022 em diante", len(L))
    v = Visita()
    for r0 in L[:: max(1, len(L) // N)][:N]:
        r, b = abre(v, r0["ID_PROPOSTA"]); log("==", r0["NR_CONVENIO"], r0["ID_PROPOSTA"], r is not None and (r.status_code, len(r.text), r.url[:120]), b.title.text if b and b.title else None)
        if not b: continue
        for x in botoes(b, r.url): log("  doc", x)
        for rot in ("^Anexos$", "^Pareceres$", "^Programas$"):
            u, z, f = liga(b, r.url, rot); log("  aba", rot, u, z)
            if u and rot == "^Anexos$":
                r2, b2 = v.pagina(u); log("   ", r2 is not None and (r2.status_code, len(r2.text)))
                for rot2 in ("Listar Anexos Proposta", "Listar Anexos Execu"):
                    u2, z2, f2 = liga(b2, r2.url, rot2); log("    ", rot2, u2, z2, str(f2)[:300])
                    if u2 or f2:
                        r3, b3 = v.pagina(u2) if u2 else v.pagina(urllib.parse.urljoin(r2.url, f2[0]), f2[1])
                        if b3: [log("      anexo", x) for x in botoes(b3, r3.url)]; log("      ", re.sub(r"\s+", " ", b3.get_text(" "))[-500:])
    (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
