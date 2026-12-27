"""Sondagem das fontes da trilha: o que cada uma abre, sem código."""
import json, re, sys, time, urllib.parse
import requests
from bs4 import BeautifulSoup
from pathlib import Path
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); out = []
def p(*a):
    t = " ".join(map(str, a)); print(t[:3000], flush=True); out.append(t[:6000]); (S / "sondagem.txt").write_text("\n".join(out), encoding="utf-8")
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (dados abertos)"
def g(u, **k):
    try:
        r = s.get(u, timeout=60, **k); p("GET", u[:180], r.status_code, r.headers.get("content-type"), len(r.content), r.url[:200]); return r
    except Exception as e: p("FALHA", u[:180], repr(e)[:200])
D = "https://discricionarias.transferegov.sistema.gov.br/voluntarias"
r = g(D + "/ConsultarProposta/ResultadoDaConsultaDePropostaDetalharProposta.do?idProposta=1505155&Usr=guest&Pwd=guest")
if r is not None and r.ok:
    b = BeautifulSoup(r.text, "lxml"); p(b.title and b.title.text)
    for a in b.select("a"): p("  a", a.get("id"), a.get_text(" ", strip=True)[:50], (a.get("href") or "")[:260], (a.get("onclick") or "")[:200])
    for sc in b.select("script"):
        for m in re.findall(r"[^\n]*(?:nexo|crono|baixar|document\.location)[^\n]*", sc.text)[:20]: p("  js", m.strip()[:300])
    for i in b.select("input[type=button],input[type=submit],button"): p("  bt", i.get("value"), i.get("onclick"))
    menus = [a for a in b.select("a") if re.search("Crono|Aplica|Anexos|Pareceres|Programas|Requisitos", a.get_text())]
    for a in menus:
        h = a.get("href") or ""; m = re.search(r"['\"]?(/[^'\"\s]+\.do[^'\"\s]*)", h + " " + (a.get("onclick") or ""))
        if m:
            u = m.group(1).replace("&amp;", "&"); u = ("https://discricionarias.transferegov.sistema.gov.br" + u) if u.startswith("/voluntarias") else D + u
            r2 = g(u)
            if r2 is not None and r2.ok:
                b2 = BeautifulSoup(r2.text, "lxml"); [x.decompose() for x in b2.select("script,style")]
                p("== ", a.get_text(strip=True), re.sub(r"\s+", " ", b2.get_text(" "))[:1800])
                for x in b2.select("a,input[type=button]"):
                    z = (x.get("href") or "") + (x.get("onclick") or "")
                    if re.search("(?i)baix|download|anexo|imprim|pdf", z + x.get_text()): p("   >", x.get_text(strip=True)[:60], z[:260])
for u in ["https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/", "https://repositorio.dados.gov.br/seges/detru/", "https://dadosabertos.go.gov.br/api/3/action/package_list"]:
    r = g(u)
    if r is not None: p(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", r.text))[:5500])
for q in ["convenio", "parceria", "fomento", "emenda", "goyazes", "transferencia voluntaria", "organizacao social"]:
    r = g("https://dadosabertos.go.gov.br/api/3/action/package_search?rows=30&q=" + urllib.parse.quote(q))
    try:
        for x in r.json()["result"]["results"]:
            p("  pacote", x["name"], "|", x["title"], "|", [(y["format"], y["url"]) for y in x["resources"]][:6])
    except Exception as e: p("  sem json", repr(e)[:100])
for u in ["https://goias.gov.br/social/acordos-convenios-parcerias-termos-e-transferencias/", "https://goias.gov.br/social/convenios-e-transferencias-realizadas2/", "https://goias.gov.br/cultura/termo-de-colaboracao-termos-de-fomento-termos-de-parceria-e-acordos-de-cooperacao-2024/", "https://goias.gov.br/cultura/convenios-concedidos-2/", "https://goias.gov.br/educacao/termos-de-colaboracao-termos-de-fomento-acordos-de-cooperacao/", "https://goias.gov.br/saude/convenios-concedidos/", "https://sei.go.gov.br/sei/modulos/pesquisa/md_pesq_processo_pesquisar.php?acao_externa=protocolo_pesquisar&acao_origem_externa=protocolo_pesquisar&id_orgao_acesso_externo=0", "https://api.salic.cultura.gov.br/api/v1/projetos/?UF=GO&limit=1"]:
    r = g(u)
    if r is None or not r.ok: continue
    b = BeautifulSoup(r.text, "lxml"); L = [(a.get_text(" ", strip=True)[:90], a["href"]) for a in b.select("a[href]") if re.search(r"(?i)\.pdf|\.xls|\.ods|\.csv|drive\.google|convenio|termo|parceria|fomento", a["href"])]
    p("  links", len(L)); [p("   ", *x) for x in L[:45]]
