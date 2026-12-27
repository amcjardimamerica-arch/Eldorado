"""Segunda sondagem: conjuntos de dados abertos do Estado e páginas das secretarias que publicam termos com entidades."""
import json, re, sys
from pathlib import Path
import requests
from bs4 import BeautifulSoup
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (dados abertos)"; out = []
def p(*a): t = " ".join(map(str, a)); print(t[:400], flush=True); out.append(t); (S / "sondagem.txt").write_text("\n".join(out), encoding="utf-8")
def g(u):
    try: r = s.get(u, timeout=60); p("GET", u, r.status_code, (r.headers.get("content-type") or "")[:40], len(r.content), r.url if r.url != u else ""); return r
    except Exception as e: p("FALHA", u, repr(e)[:150])
B = "https://dadosabertos.go.gov.br/api/3/action/package_show?id="
nomes = [x for x in g("https://dadosabertos.go.gov.br/api/3/action/package_list").json()["result"]]; p("todos", " ".join(nomes))
for n in nomes:
    if not re.search("conv|acordo|parc|transfer|repass|emend|foment|chamam|edital|contrato-de-gestao|social|cultur|esport|doac|concurso-e|selec", n): continue
    try:
        x = json.loads(g(B + n).text)["result"]; p("  #", x["name"], "|", x["title"], "|", (x.get("organization") or {}).get("title"))
        for y in x["resources"]: p("     ", y["format"], y.get("last_modified"), y["name"], y["url"])
    except Exception as e: p("  !", n, repr(e)[:100])
fila = ["https://goias.gov.br/saude/convenios-concedidos/", "https://goias.gov.br/saude/convenios/", "https://goias.gov.br/social/parcerias-firmadas-entre-suas-pastas-com-entidades/", "https://goias.gov.br/social/acordos-convenios-parcerias-termos-e-transferencias/", "https://goias.gov.br/cultura/convenios-e-acordos/", "https://goias.gov.br/cultura/termos-de-fomento/",
        "https://goias.gov.br/retomada/convenios-e-parcerias/", "https://goias.gov.br/retomada/acordos-convenios-parcerias-termos-e-transferencias/", "https://goias.gov.br/esporte/convenios/", "https://goias.gov.br/esporte/termos-de-fomento/", "https://goias.gov.br/educacao/termos-de-colaboracao-termos-de-fomento-acordos-de-cooperacao/", "https://goias.gov.br/inovacao/parcerias/", "https://goias.gov.br/seapa/convenios/", "https://goias.gov.br/meioambiente/convenios/",
        "https://goias.gov.br/transparencia/convenios-e-transferencias/", "https://goias.gov.br/transparencia/parcerias-com-organizacoes-da-sociedade-civil/", "https://goias.gov.br/transparencia/", "https://www.transparencia.go.gov.br/", "https://goias.gov.br/transparencia/emendas-parlamentares/",
        "https://www.goiania.go.gov.br/sing_transparencia/convenios/", "https://www.goiania.go.gov.br/transparencia/", "https://www10.goiania.go.gov.br/transweb/", "https://www.goiania.go.gov.br/sme/parcerias/", "https://www.goiania.go.gov.br/shtml/seplam/anexos/"]
for u in fila:
    r = g(u)
    if r is None or r.status_code != 200 or "html" not in (r.headers.get("content-type") or ""): continue
    b = BeautifulSoup(r.text, "lxml"); m = b.find("main") or b.find("article") or b; L = []
    for a in m.select("a[href]"):
        if re.search(r"(?i)\.pdf|\.xls|\.ods|\.csv|\.zip|drive\.google|convenio|termo|parceria|fomento|emenda|osc", a["href"] + a.get_text()):
            tr = a.find_parent("tr"); L.append((re.sub(r"\s+", " ", (tr or a).get_text(" ", strip=True))[:200], a["href"]))
    p("  links", len(L), b.title.get_text(strip=True)[:80] if b.title else ""); [p("   ", *x) for x in L[:400]]
