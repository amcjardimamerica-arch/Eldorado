"""Onde estão, abertos a qualquer pessoa, os documentos dos processos que ainda faltam (titular, 31/12/2026). Só páginas públicas."""
import json, re, sys, time
from pathlib import Path
import requests
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); L = []
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
def log(*a): t = " ".join(str(x) for x in a); L.append(t[:2500]); print(t[:300], flush=True)
def g(u, **k):
    try:
        r = s.get(u, timeout=60, **k); log(r.status_code, len(r.content), r.headers.get("content-type"), u); return r
    except Exception as e: log("ERRO", u, repr(e)[:150]); return None
G = "https://goias.gov.br/"
sit = "saude social retomada inovacao cultura esporte educacao institucional agricultura administracao seguranca economia governadoria casacivil meioambiente turismo mulher juventude governo industria infraestrutura desenvolvimento controladoria policiamilitar bombeiros goiasturismo fapeg emater ueg ses seds seel secult seduc goiasfomento detran agehab ovg".split()
ok = {}
for x in sit:
    r = g(f"{G}{x}/wp-json/wp/v2/media?per_page=1&search=fomento&_fields=id,source_url,date,title")
    if r is not None and r.status_code == 200:
        ok[x] = {}
        for q in ("fomento", "colabora", "plano de trabalho", "emenda", "convenio", "parceria"):
            r = g(f"{G}{x}/wp-json/wp/v2/media?per_page=3&search={q}&after=2024-01-01T00:00:00&_fields=id,source_url,date,title")
            if r is not None and r.status_code == 200: ok[x][q] = [r.headers.get("X-WP-Total"), [z["source_url"] for z in r.json()]]
log(json.dumps(ok, ensure_ascii=False)); (S / "sites.json").write_text(json.dumps(ok, ensure_ascii=False, indent=1))
D = "https://diariooficial.abc.go.gov.br"
for u in ("/", "/apifront/portal/edicoes/ultimas_edicoes.json", "/apifront/portal/edicoes/edicoes_from_data/2025-12-18.json", "/apifront/portal/edicoes/edicoes_from_data/2025-12-18.json?subtheme=false", "/portal/visualizacoes/pdf/1", "/buscanova/", "/busca", "/apifront/portal/busca?q=fomento"):
    r = g(D + u)
    if r is not None: log("   ", re.sub(r"\s+", " ", r.text[:900]))
P = "https://www.goiania.go.gov.br/"
for u in ("Download/legislacao/diariooficial/2025/do_20250509_000008533.pdf", "Download/legislacao/diariooficial/2025/", "diario-oficial/", "shtml/portal/casacivil/diariooficial.asp", "html/gabinete_civil/sileg/dados/legis/diariooficial.html", "casacivil/diario-oficial/", "sistemas/sidom/asp/sidom00000f0.asp"):
    r = g(P + u)
    if r is not None and "html" in (r.headers.get("content-type") or ""): log("   ", re.sub(r"\s+", " ", r.text[:500]), re.findall(r'href="([^"]*(?:do_20|diario)[^"]*)"', r.text)[:15])
r = g("https://api.salic.cultura.gov.br/api/v1/projetos/232385?format=json")
if r is not None: log("   ", r.text[:2000])
for u in ("https://consultafns.saude.gov.br/", "https://consultafns.saude.gov.br/recursos/proposta/consultar?ano=2025&sgUf=GO", "https://consultafns.saude.gov.br/recursos/consulta-detalhada/entidades?ano=2025&estado=GO&count=10&page=1"):
    r = g(u)
    if r is not None: log("   ", re.sub(r"\s+", " ", r.text[:400]))
(S / "registro.txt").write_text("\n".join(L), encoding="utf-8")
