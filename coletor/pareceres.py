"""Os pareceres que o Transferegov abre a qualquer visitante: da proposta, do plano de trabalho, do ajuste e da prestação de contas de cada OSC de Goiás.
Uso: pareceres.py saida tmp k/de|amostra   O texto sai cifrado; o nome do servidor não é guardado."""
import sys, json, re, io, csv, gzip, time
from pathlib import Path
sys.path.insert(0, "coletor")
ARG = sys.argv[3]; sys.argv = ["x", sys.argv[1], sys.argv[2], "1"]
from docs import *
V = D + "/voluntarias"
def lig(x): return " ".join([x.get("href") or "", x.get("onclick") or ""]).replace("&amp;", "&")
def miolo(b):
    """O texto da página sem o menu: do formulário principal em diante."""
    for z in b.select("script,style,noscript"): z.decompose()
    c = b.select_one("#ConteudoDiv, #conteudo, #main, .main") or b; t = re.sub(r"[ \t\xa0]+", " ", c.get_text("\n", strip=True)); return re.sub(r"\n{2,}", "\n", t)
def campos(b):
    """Os pares rótulo e valor do parecer, e o texto dele."""
    o = {}
    for tr in b.select("tr"):
        l = tr.select_one("td.label, th.label, td.lbl"); f = tr.select_one("td.field, td.campo, textarea")
        if l and f: o[re.sub(r"\s+", " ", l.get_text(" ", strip=True)).strip(" :")] = f.get_text("\n", strip=True)
    for x in b.select("textarea"): o.setdefault("texto:" + (x.get("name") or ""), x.get_text("\n", strip=True))
    return o
def tabelas(b):
    """Cada lista de pareceres da página: o título, e em cada linha a data, o tipo e o endereço."""
    sai = []; tit = ""
    for x in b.find_all(["h1", "h2", "h3", "legend", "caption", "div", "span", "table"]):
        if x.name != "table":
            t = x.get_text(" ", strip=True)
            if re.match(r"(?i)lista\s+pareceres", t) and len(t) < 90: tit = t
            continue
        cab = [re.sub(r"\s+", " ", z.get_text(" ", strip=True)) for z in x.select("thead th")]
        for tr in x.select("tbody tr"):
            a = next((z for z in tr.select("a") if "arecer" in lig(z) and "idParecer" in lig(z)), None)
            if not a: continue
            td = [re.sub(r"\s+", " ", z.get_text(" ", strip=True)) for z in tr.find_all("td", recursive=False)]; m = re.search(r"(/voluntarias/[^'\"\s;]+idParecer=\d+)", lig(a))
            if m: sai.append((tit, dict(zip(cab, td)), m.group(1)))
    return sai
def post_jsf(v, r, b, quer):
    """Clica numa aba interna da prestação de contas, como o navegador: envia o formulário da página com o nome da aba."""
    for a in b.select("a[onclick*=oamSubmitForm], a[onclick*=submitForm], td[onclick], input[type=submit]"):
        if not re.fullmatch(quer, re.sub(r"\s+", " ", (a.get_text(" ", strip=True) or a.get("value") or "")), re.I): continue
        f = a.find_parent("form")
        if not f: continue
        dd = {i.get("name"): i.get("value") or "" for i in f.select("input[name]") if i.get("type") not in ("submit", "button", "image", "checkbox", "radio")}
        if a.name == "input": dd[a.get("name")] = a.get("value") or ""
        m = re.search(r"oamSubmitForm\('([^']+)','([^']+)'", lig(a)); 
        if m: dd[m.group(1) + ":_idcl"] = m.group(2)
        for p in re.findall(r"\['([^']+)','([^']*)'\]", lig(a)): dd[p[0]] = p[1]
        return v.pagina(urllib.parse.urljoin(r.url, f.get("action") or ""), dd)
    return None, None
def um(p):
    v = getattr(LOCAL, "v", None) or Visita(); LOCAL.v = v; idp = p["ID_PROPOSTA"]; b = None
    for _ in range(3):
        r, b = abre(v, idp)
        if b and "Acesso Livre" in b.get_text(): break
        LOCAL.v = v = Visita(); time.sleep(4); b = None
    if not b: log("não abriu", idp); return {"id": idp, "erro": "não abriu"}
    reg = {"id": idp, "par": []}
    r, b = v.pagina(f"{V}/proposta/SelecionarObjeto/SelecionarObjeto.do?destino=DetalharParecerProposta"); vis = set(); pg = [b] if b else []
    if b:
        for a in b.select("a[href*=d-], a[href*=page]"):
            m = re.search(r"((?:https?://[^'\"\s]+)?/voluntarias/[^'\"\s]*d-\d+-p=\d+[^'\"\s]*)", lig(a))
            if m and m.group(1) not in vis: vis.add(m.group(1)); q, c = v.pagina(urllib.parse.urljoin(r.url, m.group(1))); c and pg.append(c)
    ja = set()
    for c in pg:
        for tit, li, u in tabelas(c):
            if u in ja: continue
            ja.add(u); q, d = v.pagina(D + u)
            li = {k: z for k, z in li.items() if not re.search("(?i)respons|visualiz", k) and z}
            reg["par"].append({"lista": tit, **li, "campos": {k: z for k, z in campos(d).items() if not re.search("(?i)respons", k)} if d else {}, "texto": miolo(d)[-14000:] if d and MOSTRA else ""})
            if d and not MOSTRA and not reg["par"][-1]["campos"]: reg["par"][-1]["texto"] = miolo(d)[-14000:]
    if p.get("nr"):
        r, b = v.pagina(f"{V}/prestacao/prestacaocontas/ManterPrestacaoConta/manterPrestacaoContas.jsf")
        if b and "Prestação de Contas" in b.get_text():
            t = miolo(BeautifulSoup(str(b), "lxml")); i = t.find("Órgão Concedente"); reg["contas"] = t[max(i, 0):][:5000]; reg["abas"] = {}
            for aba, pg_ in (("Pareceres", "manterPareceres"), ("Cumprimento do Objeto", "manterCumprimentoObjeto")):
                q = c = None
                for raiz in ("/prestacao/prestacaocontas", "/prestacaocontas"):
                    q, c = v.pagina(f"{V}{raiz}/ManterPrestacaoConta/{pg_}.jsf")
                    if c and re.search("Pareceres", c.get_text()): break
                if c is None: continue
                reg["abas"][aba] = miolo(BeautifulSoup(str(c), "lxml"))[-9000:]
                if MOSTRA: reg["html_" + aba[:4]] = str(c)[-120000:]
                if aba != "Pareceres": continue
                n = 0; f0 = None
                for a in c.select("a, input[type=submit], input[type=image]"):
                    tx = re.sub(r"\s+", " ", (a.get_text(" ", strip=True) or a.get("value") or a.get("title") or "")); f = a.find_parent("form")
                    if not f or n >= 12 or not re.search(r"(?i)visualiz|detalh", tx): continue
                    dd = {i.get("name"): i.get("value") or "" for i in f.select("input[name]") if i.get("type") not in ("submit", "button", "image", "checkbox", "radio")}
                    m = re.search(r"oamSubmitForm\(\s*'([^']+)'\s*,\s*'([^']+)'", lig(a))
                    if m: dd[m.group(1) + ":_idcl"] = m.group(2)
                    elif a.name == "input": dd[a.get("name")] = a.get("value") or ""
                    for z in re.findall(r"\['([^']+)'\s*,\s*'([^']*)'\]", lig(a)): dd[z[0]] = z[1]
                    n += 1; tr = a.find_parent("tr"); li = [re.sub(r"\s+", " ", z.get_text(" ", strip=True)) for z in tr.find_all("td", recursive=False)][:2] if tr else []; ac = f.get("action") or ""
                    for u in (q.url, urllib.parse.urljoin(q.url, ac), urllib.parse.urljoin(q.url, ac.replace("/voluntarias/", "/voluntarias/prestacao/", 1))):
                        q2, c2 = v.pagina(u, dd)
                        if c2 and "listaPareceres:0:" not in str(c2) and re.search("(?i)parecer", c2.get_text()): break
                        c2 = None
                    if MOSTRA: log("    detalhe", li, u[-60:], bool(c2))
                    if c2: ca = campos(BeautifulSoup(str(c2), "lxml")); reg.setdefault("pcp", []).append({"lista": li, "campos": {k: z for k, z in ca.items() if not re.search("(?i)respons", k)}, "texto": miolo(c2)[-9000:]}); q, c0 = v.pagina(q.url)
                    if MOSTRA and n == 1 and c2: reg["html_ver"] = str(c2)[-60000:]
    log(idp, p.get("nr"), "pareceres", len(reg["par"]), "contas", len(reg.get("contas", "")), list(reg.get("abas", {})), len(reg.get("pcp", []))); return reg
LOCAL = threading.local(); MOSTRA = ARG == "amostra"
le = lambda n: list(csv.DictReader(io.StringIO(gzip.decompress((S.parent / "trilha" / (n + "_go.csv.gz")).read_bytes()).decode())))
nr = {x["ID_PROPOSTA"]: x["NR_CONVENIO"] for x in le("convenios")}
P = [{**x, "nr": nr.get(x["ID_PROPOSTA"])} for x in sorted(le("propostas"), key=lambda x: int(x["ID_PROPOSTA"])) if x["SIT_PROPOSTA"] != "Proposta/Plano de Trabalho Cadastrados" or x["ID_PROPOSTA"] in nr]; log("propostas analisadas", len(P))
if MOSTRA:
    sit = {x["ID_PROPOSTA"]: x["SIT_CONVENIO"] for x in le("convenios")}; q = {}
    for p in reversed(P): q.setdefault(sit.get(p["ID_PROPOSTA"]) or p["SIT_PROPOSTA"], p)
    P = [q[k] for k in ("Prestação de Contas Rejeitada", "Prestação de Contas Aprovada com Ressalvas", "Prestação de Contas Concluída", "Proposta/Plano de Trabalho Rejeitados", "Proposta/Plano de Trabalho Rejeitados por Impedimento técnico", "Prestação de Contas em Complementação", "Inadimplente") if k in q]
else: k, de = map(int, ARG.split("/")); P = P[k::de]
FIM = time.time() + 250 * 60
def seguro(p):
    if time.time() > FIM: return {"id": p["ID_PROPOSTA"], "erro": "tempo"}
    try: return um(p)
    except Exception as e: log("falha", p["ID_PROPOSTA"], repr(e)[:200]); return {"id": p["ID_PROPOSTA"], "erro": repr(e)[:200]}
with ThreadPoolExecutor(3) as ex: R = list(ex.map(seguro, P))
a = T / "pareceres.json.gz"; a.write_bytes(gzip.compress(json.dumps(R, ensure_ascii=False).encode())); cifra(a, S / "pareceres.json.gz.p7"); log("fim", len(R), "com parecer", sum(1 for x in R if x.get("par")), a.stat().st_size)
(S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
