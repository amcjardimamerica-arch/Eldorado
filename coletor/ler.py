"""Leitura única das listas públicas de emendas de 2020 a 2025: União, Estado de Goiás e Prefeitura de Goiânia. CPF que apareça no texto é coberto."""
import csv, gzip, io, json, re, subprocess, sys, time, unicodedata, zipfile
from pathlib import Path
from urllib.parse import urljoin, quote, unquote
import requests

PARTE, S, T = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
S.mkdir(parents=True, exist_ok=True); T.mkdir(parents=True, exist_ok=True)
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (leitura de dados abertos)"
R = []
def p(*a):
    t = " ".join(map(str, a))[:400]; print(t, flush=True); R.append(t); (S / "registro.txt").write_text("\n".join(R), encoding="utf-8")
def chato(t): return " ".join(unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().upper().split())
CPF = re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")
def limpo(t): return CPF.sub("[CPF]", t)
def pega(u, n=3, pausa=5, tempo=300):
    for i in range(n):
        try: r = s.get(u, timeout=tempo)
        except Exception as e: p("rede", u[-90:], repr(e)[:80]); time.sleep(pausa * (i + 1)); continue
        if r.status_code == 200: return r
        p("http", r.status_code, u[-110:])
        if r.status_code in (403, 404): return None      # recusa não se repete
        time.sleep(pausa * (i + 1) * 4)
def grava(nome, cab, linhas):
    with gzip.open(S / f"{nome}.csv.gz", "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(cab); w.writerows(linhas)
    p("gravado", nome, len(linhas))
def texto(b, nome):
    a = T / (re.sub(r"\W+", "_", nome)[-80:] + ".pdf"); a.write_bytes(b); x = a.with_suffix(".txt")
    subprocess.run(["pdftotext", "-layout", str(a), str(x)]); return x.read_text(encoding="utf-8", errors="replace") if x.exists() else "", a

def uniao(ano):
    base = "https://portaldatransparencia.gov.br/download-de-dados/"
    for nome, rota in (("documentos", "emendas-parlamentares-documentos"), ("apoio", "apoiamento-emendas-parlamentares-documentos")):
        r = pega(f"{base}{rota}/{ano}", tempo=600)
        if not r: p("SEM", nome, ano); continue
        z = zipfile.ZipFile(io.BytesIO(r.content)); linhas = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), "cp1252", newline=""), delimiter=";")
        cab = next(linhas); c = {x: i for i, x in enumerate(cab)}; p(nome, ano, len(r.content), cab)
        ibge = c.get("Código IBGE do município de aplicação do recurso"); tf = c.get("Tipo Favorecido"); ufs = [c[k] for k in ("UF Favorecido", "UF de aplicação do recurso") if k in c]
        fica = [l for l in linhas if len(l) >= len(cab) and ((ibge is not None and l[ibge].startswith("52")) or any(chato(l[k]) in ("GO", "GOIAS") for k in ufs))
                and not (tf is not None and chato(l[tf]).startswith("PESSOA FISICA"))]
        grava(f"{nome}_{ano}", cab, fica)

def estado(ano):
    E = "https://dadosabertos.go.gov.br/"
    for conj in ("empenhos", "pagamentos"):
        r = pega(E + "dataset/" + conj, pausa=20)
        if not r: p("SEM pagina", conj); continue
        achados = {}
        for u, i, mes in re.findall(rf'(https?://[^"]+/resource/([0-9a-f-]{{36}})/download/[^"]*?_?{ano}_?-?(\d\d)?[^"/]*\.csv)', r.text): achados.setdefault((mes, u), i)
        p(conj, ano, "arquivos", len(achados), [u.rsplit("/", 1)[-1] for _m, u in achados][:14])
        if not achados: p("nomes na pagina:", sorted({x.rsplit("/", 1)[-1] for x in re.findall(r'https?://[^"]+\.csv', r.text)})[:40]); continue
        for (mes, u), i in sorted(achados.items()):
            time.sleep(8); q = pega(u, n=4, pausa=20, tempo=600)
            if not q: p("SEM", u[-60:]); continue
            t = q.content.decode("utf-8-sig", "replace"); sep = ";" if t[:2000].count(";") > t[:2000].count(",") else ","
            ls = csv.reader(io.StringIO(t), delimiter=sep); cab = next(ls); n = 0; fica = []
            for l in ls:
                n += 1
                if re.search(r"EMENDA|\bEPI\b", chato(" ".join(l))): fica.append([limpo(x) for x in l])
            p(u[-50:], "linhas", n, "com emenda", len(fica), cab[:30]); grava(f"{conj}_{re.sub(r'[^0-9A-Za-z]+', '_', u.rsplit('/', 1)[-1])[:60]}", cab, fica)

def anexos():
    import openpyxl
    r = pega("https://goias.gov.br/economia/wp-content/uploads/sites/45/2026/12/PortariasLOA.xlsx"); links = set()
    if r:
        (T / "a.xlsx").write_bytes(r.content); L = []
        for ws in openpyxl.load_workbook(T / "a.xlsx"):
            for row in ws.iter_rows():
                L.append([str(c.value or "") + (f" -> {c.hyperlink.target}" if c.hyperlink else "") for c in row])
        (S / "portarias.json").write_text(json.dumps(L, ensure_ascii=False, indent=0), encoding="utf-8"); links |= set(re.findall(r'https?://[^\s"\]>]+?\.pdf', json.dumps(L, ensure_ascii=False)))
    links |= {"https://goias.gov.br/economia/wp-content/uploads/sites/45/2025/12/ANEXO-UNICO-Quinta-Atualizacao-do-Anexo-V-da-Lei-no-23.246-2025.pdf", "https://goias.gov.br/economia/wp-content/uploads/sites/45/2024/11/Port_399_2024.pdf"}
    ind = {}
    for u in sorted(links):
        if re.search(r"/2026/0[2-9]|2026\.pdf", u): continue
        q = pega(u)
        if not q or q.content[:4] != b"%PDF": ind[u] = "não abriu"; continue
        t, a = texto(q.content, unquote(u)); nome = a.stem
        with gzip.open(S / f"{nome}.txt.gz", "wt", encoding="utf-8") as f: f.write(limpo(t))
        ind[u] = [nome, len(q.content), len(t)]; p(u[-90:], len(q.content), len(t))
    (S / "indice.json").write_text(json.dumps(ind, ensure_ascii=False, indent=0), encoding="utf-8")

def goiania():
    B = "https://www.goiania.go.gov.br/html/gabinete_civil/sileg/dados/legis/"; ind = {}
    def baixa(u):
        q = pega(u)
        if not q: ind[u] = "não abriu"; return
        if q.content[:4] == b"%PDF":
            t, a = texto(q.content, u); ind[u] = [a.stem, len(q.content), len(t), len(re.findall("EMENDA", t))]
            with gzip.open(S / f"{a.stem}.txt.gz", "wt", encoding="utf-8") as f: f.write(limpo(t))
        else:
            h = q.text; n = re.sub(r"\W+", "_", u)[-70:]; ind[u] = ["html", len(h)]
            (S / f"{n}.html").write_text(limpo(h[:400000]), encoding="utf-8"); return h
        p(u[-80:], ind[u])
    for ano, lei in ((2022, "lo_20220107_000010729"), (2023, "lo_20230105_000010892"), (2024, "lo_20240110_000011134"), (2025, "lo_20250107_000011315"), (2026, "lo_20260109_000011590")):
        h = baixa(f"{B}{ano}/{lei}.html") or ""; links = {urljoin(f"{B}{ano}/", x) for x in re.findall(r'href=["\']?([^"\'>\s]+)', h)}
        p(lei, "links", len(links), [x.rsplit("/", 1)[-1] for x in links][:30])
        alvo = {x for x in links if lei in x and x.lower().endswith(".pdf")} | {f"{B}{ano}/{lei}_EMENDAS.pdf"}
        for u in sorted(alvo): baixa(u)
    for ano in (2019, 2020, 2021): baixa(f"{B}{ano}/")
    for ano in (2023, 2024, 2025, 2026):
        h = baixa(f"https://www.goiania.go.gov.br/sing_transparencia/painel-emendas-parlamentares-{ano}/") or ""
        p("painel", ano, re.findall(r'https://app\.powerbi\.com/view\?r=[^"\'\s<>]+', h)[:3])
    baixa("https://www.goiania.go.gov.br/sing_transparencia/emendas-parlamentares/")
    (S / "indice.json").write_text(json.dumps(ind, ensure_ascii=False, indent=0), encoding="utf-8")

def paginas():
    """Páginas públicas da Câmara, da Prefeitura e do Estado: guarda o texto e os endereços que elas trazem."""
    import html as H
    for u in json.loads((Path(__file__).parent / "paginas.json").read_text(encoding="utf-8")):
        q = pega(u, n=2, pausa=8, tempo=90); time.sleep(4)
        if not q: continue
        if q.content[:4] == b"%PDF":
            t, a = texto(q.content, u); (S / f"{a.stem}.txt.gz").write_bytes(gzip.compress(limpo(t).encode())); p(u[-100:], "pdf", len(t)); continue
        b = q.content; h = b.decode("utf-8", "replace") if b.count(b"\xc3") > 5 else b.decode("cp1252", "replace")
        links = sorted({urljoin(u, x) for x in re.findall(r'(?:href|src)=["\']([^"\'#]+)', h) if not re.search(r"\.(css|js|png|jpg|svg|ico|woff2?)(\?|$)", x)})
        h = re.sub(r"(?is)<(script|style).*?</\1>", " ", h); t = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h)))
        n = re.sub(r"\W+", "_", u)[-90:]; (S / f"{n}.json.gz").write_bytes(gzip.compress(json.dumps({"url": u, "final": q.url, "texto": limpo(t), "links": links}, ensure_ascii=False).encode())); p(u[-100:], len(t), len(links))

def tabelas(qual):
    """As tabelas dos anexos, célula por célula: página, unidade em que a linha está e as células."""
    import pdfplumber
    u = json.loads((Path(__file__).parent / "tabelas.json").read_text(encoding="utf-8"))[str(qual)]; q = pega(u, n=5); a = T / "t.pdf"; a.write_bytes(q.content); out = []
    with pdfplumber.open(a) as doc:
        p(u[-90:], "páginas", len(doc.pages)); marca = "EMENDAS APRESENTADAS" if "goiania" in u else ""; dentro = not marca
        for n, pg in enumerate(doc.pages, 1):
            if marca and not dentro:
                dentro = marca in (pg.extract_text() or "")
                if not dentro: pg.close(); continue
            l = [(tb.bbox[1], ["linha"] + [re.sub(r"\s+", " ", c or "").strip() for c in r]) for tb in pg.find_tables() for r in tb.extract(**({"x_tolerance": 1} if qual == 3023 else {}))]
            l += [(x["top"], ["texto", x["text"].strip()]) for x in pg.extract_text_lines() if re.search(r"^\d{4} - |VEREADOR|TOTAL|DEP\.", x["text"].strip())]
            out += [[n] + [limpo(c) for c in x] for _y, x in sorted(l, key=lambda m: m[0])]; pg.close()
    (S / "celulas.json.gz").write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False).encode())); p("linhas", len(out))

def despesa(ano):
    """Despesas da Prefeitura de Goiânia, a planilha de cada mês: ficam só os empenhos que citam emenda, impositiva ou vereador."""
    import subprocess
    O = T / "oni"; subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", "https://github.com/amcjardimamerica-arch/onisciente.git", str(O)], check=True)
    subprocess.run(["git", "-C", str(O), "sparse-checkout", "set", "onisciente", "alvos"], check=True); sys.path.insert(0, str(O))
    from onisciente.coletores import base as B, goiania_transweb as G
    portal = G.carregar_portal("alvos/portais/goiania.toml"); c = [x for x in portal.despesas if x.exportar.get("confirmado")][0]
    ler = lambda url, formulario=None, cabecalhos=None: B.ler(url, tempo=180, formulario=formulario, cabecalhos=cabecalhos)
    out = []
    with G.sessao_de_cookies():
        for m in range(1, 13):
            exp = None
            for k in range(3):
                exp, url, erro = G.exportar_mes(ler, portal, c, f"{ano}-{m:02d}")
                if exp is not None: break
                p(ano, m, "erro", erro[:200]); time.sleep(20)
                if "403" in erro: return
            time.sleep(6)
            if exp is None: continue
            f = [e for e in exp.eventos if re.search(r"EMENDA|IMPOSITIV|VEREADOR|\bEPI\b", G.norm(e.get("historico"))) and len(re.sub(r"\D", "", e.get("documento") or "")) == 14 and not re.sub(r"\D", "", e.get("documento") or "").startswith("000")]
            emp = {e["empenho"] for e in f}; f = [e for e in exp.eventos if e["empenho"] in emp]
            p(ano, m, "linhas", exp.linhas, "empenhos", exp.empenhos, "ficaram", len(f), dict(exp.por_mes)); out += [{k: (limpo(v) if isinstance(v, str) else v) for k, v in e.items()} for e in f]
            (S / f"despesa_{ano}.json.gz").write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))

def politicos():
    """Cargo e partido dos parlamentares: Câmara dos Deputados, Senado e, para deputados estaduais e vereadores de Goiânia, o TSE. Sem documento de ninguém."""
    out = []
    for l in (55, 56, 57):
        try:
            d = s.get("https://dadosabertos.camara.leg.br/api/v2/deputados", params={"idLegislatura": l, "ordem": "ASC", "ordenarPor": "nome"}, headers={"Accept": "application/json"}, timeout=90).json()["dados"]
            out += [{"cargo": "deputado federal", "leg": l, "nome": x["nome"], "partido": x["siglaPartido"], "uf": x["siglaUf"]} for x in d]; p("camara", l, len(d))
        except Exception as e: p("camara", l, repr(e)[:150])
        try:
            d = s.get(f"https://legis.senado.leg.br/dadosabertos/senador/lista/legislatura/{l}", headers={"Accept": "application/json"}, timeout=90).json(); n = 0; f = [d]
            while f:
                x = f.pop()
                if isinstance(x, list): f += x
                elif isinstance(x, dict):
                    if "NomeParlamentar" in x: n += 1; out.append({"cargo": "senador", "leg": l, "nome": x["NomeParlamentar"], "partido": x.get("SiglaPartidoParlamentar", ""), "uf": x.get("UfParlamentar", "")})
                    f += list(x.values())
            p("senado", l, n)
        except Exception as e: p("senado", l, repr(e)[:150])
    for a in (2018, 2020, 2022, 2024):
        u = f"https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_{a}.zip"; q = pega(u)
        if not q: continue
        z = zipfile.ZipFile(io.BytesIO(q.content)); n = [x for x in z.namelist() if x.endswith("_GO.csv")][0]; k = 0
        for r in csv.DictReader(io.TextIOWrapper(z.open(n), encoding="latin1"), delimiter=";"):
            if r["DS_CARGO"].upper() not in ("DEPUTADO ESTADUAL", "VEREADOR"): continue
            if r["DS_CARGO"].upper() == "VEREADOR" and chato(r["NM_UE"]) != "GOIANIA": continue
            if not re.search("ELEITO|SUPLENTE|MEDIA|QP", r["DS_SIT_TOT_TURNO"].upper()) or "NAO ELEITO" in chato(r["DS_SIT_TOT_TURNO"]): continue
            out.append({"cargo": r["DS_CARGO"].lower(), "leg": a, "nome": r["NM_URNA_CANDIDATO"], "completo": r["NM_CANDIDATO"], "partido": r["SG_PARTIDO"], "uf": "GO", "sit": r["DS_SIT_TOT_TURNO"]}); k += 1
        p("tse", a, k)
    (S / "politicos.json.gz").write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))

m = re.match(r"([a-z]+)_?(\d{4})?$", PARTE); f = globals()[m[1]]; f(int(m[2])) if m[2] else f()
