"""Destino das emendas na lei do orçamento, em cada portaria que muda o anexo, e o andamento da aprovação. Uso: lei.py <parte> <saida> <tmp>
Só páginas públicas. CPF que apareça no texto é coberto."""
import csv, gzip, io, json, re, subprocess, sys, time, unicodedata, zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urljoin
import requests

PARTE, S, T = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
S.mkdir(parents=True, exist_ok=True); T.mkdir(parents=True, exist_ok=True)
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (leitura de dados abertos)"
R = []
def p(*a):
    t = " ".join(map(str, a))[:600]; print(t, flush=True); R.append(t); (S / "registro.txt").write_text("\n".join(R), encoding="utf-8")
def chato(t): return " ".join(unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().upper().split())
CPF = re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")
def limpo(t): return CPF.sub("[CPF]", t)
def pega(u, n=4, pausa=5, tempo=300, **k):
    for i in range(n):
        try: r = s.get(u, timeout=tempo, **k)
        except Exception as e: p("rede", u[-90:], repr(e)[:80]); time.sleep(pausa * (i + 1)); continue
        if r.status_code in (200, 206): return r
        p("http", r.status_code, u[-140:], r.text[:120].replace("\n", " "))
        if r.status_code in (400, 401, 403, 404): return None
        time.sleep(pausa * (i + 1) * 3)
def grava(nome, obj): (S / f"{nome}.json.gz").write_bytes(gzip.compress(json.dumps(obj, ensure_ascii=False).encode(), 9)); p("gravado", nome, len(obj))

def _pagina(a):
    import pdfplumber
    arq, ns = a; out = []
    with pdfplumber.open(arq) as doc:
        for n in ns:
            pg = doc.pages[n]
            l = [(tb.bbox[1], ["linha"] + [re.sub(r"\s+", " ", c or "").strip() for c in r]) for tb in pg.find_tables() for r in tb.extract()]
            try: l += [(x["top"], ["texto", x["text"].strip()]) for x in pg.extract_text_lines() if re.search(r"^\d{4} - |VEREADOR|TOTAL|DEP\.|PORTARIA|Portaria|Goi[âa]nia,|Data|GOI[ÂA]NIA", x["text"].strip())]
            except Exception: pass
            out += [[n + 1] + [limpo(c) for c in x] for _y, x in sorted(l, key=lambda m: m[0])]; pg.close()
    return ns[0], out
def celulas(b, nome):
    import pdfplumber
    a = T / (nome + ".pdf"); a.write_bytes(b)
    with pdfplumber.open(a) as d: n = len(d.pages)
    lotes = [(str(a), list(range(i, min(n, i + 12)))) for i in range(0, n, 12)]
    with ProcessPoolExecutor(4) as ex: r = sorted(ex.map(_pagina, lotes), key=lambda x: x[0])
    return n, [x for _i, l in r for x in l]

def anexos(ano):
    """Todas as versões publicadas do anexo das emendas do Estado, célula por célula."""
    for l in json.loads((Path(__file__).parent / "portarias.json").read_text(encoding="utf-8")):
        if " -> " not in l[0]: continue
        tit, u = l[0].split(" -> "); m = re.search(r"(\d+)\s*/\s*(20\d\d)", tit)
        if m[2] != ano: continue
        nome = f"{ano}_{int(m[1]):03d}"; q = pega(u, n=5)
        if not q: p("SEM", nome, u); continue
        if u.endswith(".docx"):
            import docx
            d = docx.Document(io.BytesIO(q.content)); out = [[0, "texto", x.text] for x in d.paragraphs if x.text.strip()][:60]
            out += [[0, "linha"] + [re.sub(r"\s+", " ", c.text).strip() for c in r.cells] for t in d.tables for r in t.rows]
            grava(nome, {"portaria": tit, "ementa": l[1], "url": u, "linhas": out}); continue
        if q.content[:4] != b"%PDF": p("não é PDF", nome, q.content[:40]); continue
        try: n, out = celulas(q.content, nome)
        except Exception as e: p("ERRO", nome, repr(e)[:200]); continue
        x = T / (nome + ".txt"); subprocess.run(["pdftotext", "-layout", "-l", "2", str(T / (nome + ".pdf")), str(x)])
        grava(nome, {"portaria": tit, "ementa": l[1], "url": u, "paginas": n, "inicio": limpo(x.read_text(errors="replace"))[:3000] if x.exists() else "", "linhas": out}); p(nome, "páginas", n, "linhas", len(out))

def originais():
    """O anexo como saiu na lei, antes da primeira portaria, e o que houver de 2019 a 2021."""
    achados = {}
    for ano in range(2019, 2027):
        for u in (f"https://goias.gov.br/economia/orcamento-geral-do-estado-{ano}/", f"https://goias.gov.br/economia/lei-orcamentaria-anual-{ano}/", f"https://goias.gov.br/economia/loa-{ano}/"):
            q = pega(u, n=2)
            if not q: continue
            for x, t in re.findall(r'(?is)<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', q.text):
                t = re.sub(r"<[^>]+>|\s+", " ", t).strip(); x = urljoin(u, x)
                if re.search(r"\.(pdf|xlsx?|docx?|zip|ods)(\?|$)", x, re.I) and re.search(r"loa|anexo|emenda|lei|or[cç]ament", x + t, re.I): achados.setdefault(x, [ano, t[:120]])
        time.sleep(2)
    for lei, ano in ((20754, 2020), (20968, 2021), (21232, 2022), (21760, 2022), (22536, 2024), (23246, 2025), (24019, 2026)):
        q = pega(f"https://legisla.casacivil.go.gov.br/api/v2/pesquisa/legislacoes?numero={lei}", n=2)
        if q: p("legisla", lei, q.text[:500]); grava(f"legisla_{lei}", {"t": q.text[:200000]})
    grava("links", achados)
    for u, (ano, t) in achados.items(): p(ano, t, u[-120:])
    for i, (u, (ano, t)) in enumerate(achados.items()):
        if not re.search(r"\.pdf", u, re.I): continue
        q = pega(u, n=2)
        if not q or q.content[:4] != b"%PDF": continue
        nome = f"o{ano}_{i:03d}"; a = T / (nome + ".pdf"); a.write_bytes(q.content); x = T / (nome + ".txt"); subprocess.run(["pdftotext", "-layout", str(a), str(x)])
        tx = x.read_text(errors="replace") if x.exists() else ""; n = len(re.findall(r"DEP\.|DEPUTAD[OA]", tx)); p(nome, t[:60], u[-80:], len(q.content), "texto", len(tx), "deputados", n)
        if n < 60: continue
        try: k, out = celulas(q.content, nome); grava(nome, {"titulo": t, "url": u, "paginas": k, "linhas": out})
        except Exception as e: p("ERRO", nome, repr(e)[:150])

def goiania():
    B = "https://www.goiania.go.gov.br/html/gabinete_civil/sileg/dados/legis/"
    from bs4 import BeautifulSoup
    for ano, lei in ((2022, "lo_20220107_000010729"), (2023, "lo_20230105_000010892"), (2024, "lo_20240110_000011134"), (2025, "lo_20250107_000011315"), (2026, "lo_20260109_000011590")):
        q = pega(f"{B}{ano}/{lei}.html")
        if not q: continue
        b = q.content; h = b.decode("utf-8", "replace") if b.count(b"\xc3") > 20 else b.decode("cp1252", "replace")
        d = BeautifulSoup(h, "lxml"); out = [["linha"] + [re.sub(r"\s+", " ", c.get_text(" ")).strip() for c in r.find_all(["td", "th"])] for r in d.find_all("tr")]
        notas = [re.sub(r"\s+", " ", x.get_text(" ")).strip() for x in d.find_all(["p", "div", "span"]) if re.search(r"Reda[çc][ãa]o dada|Nota: ver|alterad", x.get_text(" ")) and len(x.get_text()) < 900]
        grava(f"lei_{ano}", {"url": q.url, "linhas": [[limpo(c) for c in x] for x in out], "notas": notas[:200], "links": sorted({urljoin(q.url, x["href"]) for x in d.find_all("a", href=True)})}); p(lei, len(h), "linhas", len(out))
    # o que veio depois: normas que citam emendas impositivas ou o anexo da lei do orçamento
    for termo in ("emendas impositivas", "emenda impositiva", "emendas parlamentares"):
        for u in (f"https://www.goiania.go.gov.br/html/gabinete_civil/sileg/busca.html?q={termo}",):
            q = pega(u, n=1)
            if q: p("busca", termo, len(q.text))
    for u in ("https://www.goiania.go.gov.br/sing_transparencia/emendas-parlamentares/", "https://www.goiania.go.gov.br/sing_transparencia/painel-emendas-parlamentares-2026/", "https://www.goiania.go.leg.br/transparencia/emendas-impositivas", "https://www.goiania.go.leg.br/processo-legislativo/emendas-impositivas", "https://www.goiania.go.leg.br/processo-legislativo"):
        q = pega(u, n=1)
        if q: k = re.sub(r"\W+", "_", u)[-60:]; grava(k, {"url": u, "html": limpo(q.text)}); p(u, sorted({x for x in re.findall(r'href=["\']([^"\']+)', q.text) if re.search("emenda|impositiv", x, re.I)})[:30])

def uniao(ano):
    base = "https://portaldatransparencia.gov.br/download-de-dados/"
    for nome, rota in (("documentos", "emendas-parlamentares-documentos"), ("apoio", "apoiamento-emendas-parlamentares-documentos")):
        r = pega(f"{base}{rota}/{ano}", tempo=600)
        if not r: p("SEM", nome, ano); continue
        z = zipfile.ZipFile(io.BytesIO(r.content)); linhas = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), "cp1252", newline=""), delimiter=";")
        cab = next(linhas); c = {x: i for i, x in enumerate(cab)}; p(nome, ano, len(r.content), cab)
        ibge = c.get("Código IBGE do município de aplicação do recurso"); tf = c.get("Tipo Favorecido"); ufs = [c[k] for k in ("UF Favorecido", "UF de aplicação do recurso") if k in c]
        fica = [l for l in linhas if len(l) >= len(cab) and ((ibge is not None and l[ibge].startswith("52")) or any(chato(l[k]) in ("GO", "GOIAS") for k in ufs)) and not (tf is not None and chato(l[tf]).startswith("PESSOA FISICA"))]
        grava(f"{nome}_{ano}", [cab] + fica)

def _tudo(url, filtro, lim=1000):
    out = []; o = 0
    while True:
        q = pega(f"{url}?{filtro}{'&' if filtro else ''}limit={lim}&offset={o}")
        if not q: return out if out else None
        j = q.json(); out += j
        if len(j) < lim: return out
        o += lim; time.sleep(0.3)
SENS = re.compile(r"cpf|agencia|conta|telefone|email|e_mail", re.I)
def api(qual):
    """transferenciasespeciais e fundoafundo: o plano de ação de cada ente de Goiás e o que está ligado a ele."""
    B = f"https://api.transferegov.gestao.gov.br/{qual}/"; q = pega(B, n=5)
    if not q: return
    d = q.json(); defs = d.get("definitions") or d.get("components", {}).get("schemas", {}); cols = {k: list(v.get("properties", {})) for k, v in defs.items()}; grava("colunas", cols)
    cols = {k: v for k, v in cols.items() if not k.startswith("gestao_financeira")}      # extrato com nome de quem recebe: não interessa e não fica aqui
    for k, v in cols.items(): p(k, v)
    feito = {}
    def guarda(k, l): feito[k] = l; grava(k, [{a: (limpo(b) if isinstance(b, str) else b) for a, b in x.items() if not SENS.search(a)} for x in l])
    ligado = set()
    for k, v in cols.items():
        uf = [c for c in v if re.search(r"(^|_)uf(_|$)", c) and re.search("benefici|receb|ente", c)]
        for c in uf[:3]:
            for val in ("GO", "Goi%C3%A1s"):
                l = _tudo(B + k, f"{c}=eq.{val}")
                if l: guarda(k, l); ligado.add(k); break
            if k in feito: break
    chaves = {}
    for _volta in range(4):
        for k, l in list(feito.items()):
            for c in cols[k]:
                if c.startswith("id_") and not c.startswith("id_programa") and l: chaves.setdefault(c, set()).update(x[c] for x in l if x.get(c) is not None)
        novo = False
        for k, v in cols.items():
            if k in feito: continue
            c = next((c for c in ("id_plano_acao", "id_executor", "id_plano_trabalho", "id_empenho", "id_dh", "id_op_ob", *[x for x in v if x.startswith("id_") and not x.startswith("id_programa")]) if c in v and chaves.get(c)), None)
            if not c: continue
            ids = sorted(chaves[c], key=str); lotes = [ids[i:i + 80] for i in range(0, len(ids), 80)]
            with ThreadPoolExecutor(4) as ex: r = [y for z in ex.map(lambda b: _tudo(B + k, f"{c}=in.({','.join(map(str, b))})") or [], lotes) for y in z]
            guarda(k, r); novo = True
        if not novo: break
    p("sem ligação", [k for k in cols if k not in feito])

def estado(ano):
    E = "https://dadosabertos.go.gov.br/"
    for conj in ("empenhos", "pagamentos"):
        r = pega(E + "dataset/" + conj, pausa=20)
        if not r: continue
        vis = sorted({(u, i) for u, i in re.findall(r'(https?://[^"]+/resource/([0-9a-f-]{36})/download/[^"]*\.csv)', r.text) if ano in u}); p(conj, len(vis))
        for u, i in vis:
            time.sleep(6); q = pega(u, n=4, pausa=20, tempo=600)
            if not q: p("SEM", u[-60:]); continue
            t = q.content.decode("utf-8-sig", "replace"); sep = ";" if t[:2000].count(";") > t[:2000].count(",") else ","; ls = csv.reader(io.StringIO(t), delimiter=sep); cab = next(ls)
            fica = [[limpo(x) for x in l] for l in ls if re.search(r"EMENDA|\bEPI\b", chato(" ".join(l)))]; p(u[-50:], "com emenda", len(fica), cab); grava(f"{conj}_{re.sub(r'[^0-9A-Za-z]+', '_', u.rsplit('/', 1)[-1])[:50]}", [cab] + fica)
def conjuntos():
    """Os conjuntos de dados abertos do Estado que podem trazer emenda, repasse, convênio ou parceria: lista e baixa o que é novo."""
    E = "https://dadosabertos.go.gov.br/"; vistos = {}
    for d in ("transferencias-voluntarias", "repasses", "emendas-parlamentares", "convenios", "empenhos", "pagamentos", "emendas-impositivas-via-transferencia-especial", "termos-de-fomento", "parcerias", "termos-de-parceria", "emendas-impositivas", "transferencias-especiais", "convenios-concedidos"):
        q = pega(E + "dataset/" + d, n=2, pausa=10)
        if not q: continue
        L = sorted(set(re.findall(r'https?://[^"\' ]+/download/[^"\' ]+', q.text))); vistos[d] = L; p(d, len(L), [x.rsplit("/", 1)[-1] for x in L][:60]); time.sleep(4)
    for t in ("emenda", "impositiva", "fomento", "parceria", "transferencia"):
        q = pega(f"{E}dataset?q={t}", n=2, pausa=10)
        if q: k = sorted(set(re.findall(r'href="/dataset/([a-z0-9_-]+)"', q.text))); vistos["busca " + t] = k; p("busca", t, k)
        time.sleep(4)
    grava("conjuntos", vistos)
    for d in ("transferencias-voluntarias", "emendas-parlamentares", "emendas-impositivas-via-transferencia-especial"):
        for u in vistos.get(d, []):
            q = pega(u, n=3, pausa=15, tempo=600); time.sleep(4)
            if q: n = re.sub(r"[^0-9A-Za-z.]+", "_", u.rsplit("/", 1)[-1])[:70]; b = q.content if u.endswith((".xlsx", ".pdf", ".ods")) else limpo(q.content.decode("latin1")).encode("latin1"); (S / (d[:14] + "__" + n + ".gz")).write_bytes(gzip.compress(b, 9)); p(n, len(q.content))
def estadozip(a):
    """Empenhos e pagamentos do Estado de um ano inteiro (zip): só o que cita emenda."""
    conj, ano = a.split("_"); q = pega(f"https://dadosabertos.go.gov.br/dataset/{conj}", pausa=10)
    u = [x for x in re.findall(r'https?://[^"\' ]+/download/[^"\' ]+', q.text) if f"ano_{ano}.zip" in x] if q else []
    if not u: p("não achei", conj, ano); return
    a = T / "z.zip"
    with s.get(u[0], stream=True, timeout=900) as r, open(a, "wb") as f:
        for b in r.iter_content(1 << 20): f.write(b)
    p(u[0][-60:], a.stat().st_size); z = zipfile.ZipFile(a)
    for n in z.namelist():
        if n.endswith("/"): continue
        with z.open(n) as f:
            b = f.read(4000); enc = "utf-8" if b.count(b"\xc3") > 1 or not any(c > 127 for c in b) else "cp1252"
        with z.open(n) as f:
            tx = io.TextIOWrapper(f, enc, errors="replace", newline=""); c1 = tx.readline(); sep = ";" if c1.count(";") > c1.count(",") else ","; cab = next(csv.reader([c1], delimiter=sep)); k = 0; fica = []
            for l in csv.reader(tx, delimiter=sep):
                k += 1
                if re.search(r"EMENDA|\bEPI\b", chato(" ".join(l))): fica.append([limpo(x) for x in l])
        p(n, enc, "linhas", k, "com emenda", len(fica), cab); grava(f"{conj}_{ano}_" + re.sub(r"\W+", "_", n)[-40:], [cab] + fica)
def receita():
    out = {}
    for c in json.loads((Path(__file__).parent / "receita_cnpjs.json").read_text()):
        for u in (f"https://minhareceita.org/{c}", f"https://brasilapi.com.br/api/cnpj/v1/{c}"):
            q = pega(u, n=2, tempo=60)
            if q: j = q.json(); out[c] = {k: j.get(k) for k in ("razao_social", "nome_fantasia", "descricao_situacao_cadastral", "data_situacao_cadastral", "natureza_juridica", "municipio", "uf", "bairro", "logradouro", "numero", "complemento", "descricao_tipo_de_logradouro", "cep", "cnae_fiscal", "cnae_fiscal_descricao", "data_inicio_atividade", "ddd_telefone_1", "identificador_matriz_filial")}; break
        time.sleep(1.2)
    grava("receita", out)

f, _, a = PARTE.partition("_")
try: {"anexos": anexos, "originais": originais, "goiania": goiania, "uniao": uniao, "api": api, "estado": estado, "estadozip": estadozip, "conjuntos": conjuntos, "receita": receita}[f](*([a] if a else []))
except Exception as e:
    import traceback; p("ERRO", traceback.format_exc()[-500:])
