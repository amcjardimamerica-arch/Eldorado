"""Coleta das listas públicas das OSCs de Goiás. Uso: coletar.py <parte> --saida pasta --tmp pasta"""
import argparse, base64, csv, gzip, io, json, re, shutil, subprocess, sys, time, traceback, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree
csv.field_size_limit(10**8)
UA = {"User-Agent": "Mozilla/5.0 (dados abertos)"}
AQUI = Path(__file__).parent
ap = argparse.ArgumentParser(); ap.add_argument("parte"); ap.add_argument("--saida"); ap.add_argument("--tmp")
A = ap.parse_args(); S = Path(A.saida); T = Path(A.tmp); S.mkdir(parents=True, exist_ok=True); T.mkdir(parents=True, exist_ok=True)
REG = []
def log(*a):
    m = time.strftime("%H:%M:%S ") + " ".join(map(str, a)); REG.append(m); print(m, flush=True)
def baixar(url, nome, cab=None, n=4):
    d = T / nome
    for i in range(1, n + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(cab or {})}), timeout=300) as r, open(d, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            log("baixado", nome, d.stat().st_size); return d
        except Exception as e:
            log("falha", i, nome, e)
            if getattr(e, "code", 0) in (401, 403, 404): break
            time.sleep(8 * i)
    return None
def gravar(nome, cab, linhas, cifrar=False):
    b = io.StringIO(); w = csv.writer(b); w.writerow(cab); w.writerows(linhas)
    dados = gzip.compress(b.getvalue().encode("utf-8"), 9)
    if cifrar:
        p = T / nome; p.write_bytes(dados)
        subprocess.run(["openssl", "smime", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-in", str(p), "-out", str(S / (nome + ".csv.gz.p7")), str(AQUI / "publica.pem")], check=True)
    else:
        (S / (nome + ".csv.gz")).write_bytes(dados)
    log("gravado", nome, len(linhas), "linhas", len(dados), "bytes")
def abre_zip(arq, enc, sep=";"):
    with zipfile.ZipFile(arq) as z:
        for n in z.namelist():
            if n.lower().endswith("/"): continue
            with z.open(n) as f:
                yield n, csv.reader(io.TextIOWrapper(f, enc, errors="replace", newline=""), delimiter=sep)
SENS = re.compile(r"mail|fone|telef|contato|respons|represent", re.I)

def mosc():
    B = "https://mapaosc.ipea.gov.br/"
    arq = baixar(B + "download/20260806_MOSC_baseDivulgacao.csv", "mosc.csv")
    enc = "utf-8"
    try: open(arq, encoding="utf-8").read(5_000_000)
    except UnicodeDecodeError: enc = "latin-1"
    with open(arq, encoding=enc, errors="replace", newline="") as f:
        r = csv.reader(f, delimiter=";"); cab = next(r); log("colunas", cab)
        iu = [i for i, c in enumerate(cab) if re.search(r"(^|_)uf($|_)|municipio|estado", c, re.I)]
        am = []; go = []; tot = 0
        for l in r:
            tot += 1
            if len(am) < 3: am.append(l)
            if any(i < len(l) and (l[i].strip().upper() in ("GO", "GOIÁS", "GOIAS", "52") or re.fullmatch(r"52\d{4,5}(\.0)?", l[i].strip())) for i in iu): go.append(l)
        log("total Brasil", tot, "GO", len(go), "colunas usadas", [cab[i] for i in iu])
    fecha = [i for i, c in enumerate(cab) if SENS.search(c)]
    ic = 0
    aberto = [i for i in range(len(cab)) if i not in fecha]
    gravar("mosc_go", [cab[i] for i in aberto], [[l[i] if i < len(l) else "" for i in aberto] for l in go])
    if fecha: gravar("mosc_go_contatos", [cab[ic]] + [cab[i] for i in fecha], [[l[ic]] + [l[i] if i < len(l) else "" for i in fecha] for l in go], True)
    cn = {re.sub(r"\D", "", l[0]).zfill(14) for l in go}; json.dump({"colunas": cab}, open(S / "colunas.json", "w"))
    import openpyxl, xlrd
    def plan(a):
        try:
            wb = openpyxl.load_workbook(a, read_only=True)
            for ws in wb.worksheets: yield ws.title, ws.iter_rows(values_only=True)
        except Exception as e:
            log("  não é xlsx:", e)
            try:
                wb = xlrd.open_workbook(a)
                for ws in wb.sheets(): yield ws.name, (ws.row_values(i) for i in range(ws.nrows))
            except Exception as e2:
                t = open(a, "rb").read(3000); log("  cru:", t[:400])
                txt = open(a, encoding="utf-8", errors="replace", newline=""); s = max(";\t,|", key=t.decode("latin-1").count); yield "csv", csv.reader(txt, delimiter=s)
    for nome, u in [("dicionario", "arquivos/subitems/4038-dicionario-de-dados-mapa-oscs.xlsx"), ("projetos", "arquivos/subitems/4168-baseprojetososcantiga.xlsx"),
                    ("areas", "download/area_subarea.xlsx"), ("conselhos", "arquivos/subitems/4600-conselhoconferencia.xls"), ("cebas_educacao", "arquivos/subitems/8420-cebaseducacao.xlsx"),
                    ("cebas_saude", "arquivos/subitems/1434-cebassaude.xlsx"), ("cebas_assistencia", "arquivos/subitems/7684-cebassuas.xlsx"),
                    ("certificados_antigos", "arquivos/subitems/6793-certificadolistaantiga.xls"), ("recursos", "arquivos/subitems/4786-recursososc.xls")]:
        try:
            a = baixar(B + u, nome + "." + u.rsplit(".", 1)[1])
            if not a: continue
            for aba, linhas in plan(a):
                linhas = iter(linhas); c = [str(x or "") for x in next(linhas, [])]; log(nome, aba, "cab", c[:25])
                sai = []; tot = 0
                for l in linhas:
                    tot += 1; l = ["" if x is None else str(x) for x in l]
                    if tot <= 2: log("  amostra", l[:14])
                    if nome == "dicionario": sai.append(l); continue
                    def eh(x):
                        d = re.sub(r"\.0$", "", x); d = re.sub(r"\D", "", d)
                        return 11 <= len(d) <= 14 and d.zfill(14) in cn
                    if any(eh(x) for x in l[:12]) or any(x.strip().upper() in ("GO", "GOIÁS") for x in l): sai.append(l)
                log("  ", tot, "linhas;", len(sai), "de GO")
                if sai: gravar(re.sub(r"\W+", "_", f"{nome}_{aba}").lower(), c, sai, bool(SENS.search(" ".join(c))) and nome != "dicionario")
            a.unlink()
        except Exception: log(traceback.format_exc()[-600:])

NAT = {"3069", "3204", "3220", "3301", "3999", "3212", "3077", "3239"}
def receita():
    H = "https://arquivos.receitafederal.gov.br"
    def aut(tk): return {"Authorization": "Basic " + base64.b64encode(f"{tk}:".encode()).decode()}
    def listar(tk, cam):
        for base in (f"/public.php/webdav{urllib.parse.quote(cam)}", f"/public.php/dav/files/{tk}{urllib.parse.quote(cam)}"):
            for i in range(1, 4):
                try:
                    q = urllib.request.Request(H + base, method="PROPFIND", headers={**UA, **aut(tk), "Depth": "1"})
                    x = ElementTree.fromstring(urllib.request.urlopen(q, timeout=60).read()); out = []
                    for r in x.findall("{DAV:}response"):
                        h = urllib.parse.unquote(r.findtext("{DAV:}href")); out.append((h, r.find(".//{DAV:}collection") is not None))
                    return out
                except Exception as e:
                    log("lista", tk, cam, i, e)
                    if getattr(e, "code", 0) in (401, 404): break
                    time.sleep(10 * i)
        return []
    def rel(h): return re.sub(r"^.*?/public\.php/(webdav|dav/files/[^/]+)", "", h)
    pasta = tk = None
    for t in ["YggdBLfdninEJX9", "gn672Ad4CF8N6TK", "MPPfFit7g7zdA8C"]:
        fila = ["/"]; vis = 0
        while fila and vis < 12:
            c = fila.pop(0); vis += 1; its = listar(t, c)
            ds = [rel(h) for h, d in its if d and rel(h).rstrip("/") != c.rstrip("/")]; fs = [rel(h) for h, d in its if not d]
            log(t, c, "pastas", ds[-6:], "arquivos", len(fs))
            if any(f.endswith("Estabelecimentos0.zip") for f in fs): pasta, tk = c, t; break
            m = sorted(x for x in ds if re.search(r"/20\d\d-\d\d/?$", x)); fila += [m[-1]] if m else [x for x in ds if re.search("cnpj|dados", x, re.I)]
        if pasta: break
    if not pasta: log("sem pasta do CNPJ"); return
    pasta = pasta.rstrip("/"); log("usando", tk, pasta); json.dump({"pasta": pasta}, open(S / "origem.json", "w"))
    def pega(n): return n, baixar(f"{H}/public.php/webdav{urllib.parse.quote(pasta + '/' + n)}", n, aut(tk), 6)
    def cada(tipo):
        with ThreadPoolExecutor(3) as ex:
            for n, a in ex.map(pega, [f"{tipo}{i}.zip" for i in range(10)]):
                if not a: log("FALTOU", n); continue
                for _, r in abre_zip(a, "latin-1"): yield from r
                a.unlink()
    _, m = pega("Municipios.zip"); mun = {l[0]: l[1] for _, r in abre_zip(m, "latin-1") for l in r}
    _, m = pega("Cnaes.zip"); cnae = {l[0]: l[1] for _, r in abre_zip(m, "latin-1") for l in r}
    _, m = pega("Qualificacoes.zip"); qual = {l[0]: l[1] for _, r in abre_zip(m, "latin-1") for l in r}
    emp = {}
    for l in cada("Empresas"):
        if l[2] in NAT: emp[l[0]] = l
    log("entidades no Brasil", len(emp))
    go = {}; fil = {}
    for l in cada("Estabelecimentos"):
        if l[19] != "GO" or l[0] not in emp: continue
        if l[3] == "1": go[l[0]] = l
        else: fil.setdefault(l[0], []).append(l)
    log("matrizes GO", len(go), "com filial em GO", len(fil))
    ab, fe = [], []
    for b, l in go.items():
        e = emp[b]; c = l[0] + l[1] + l[2]
        ab.append([c, e[1], l[4], e[2], l[5], l[6], l[7], l[10], l[11], cnae.get(l[11], ""), l[12], l[13], l[14], l[15], l[16], l[17], l[18], l[20], mun.get(l[20], ""), e[4], len(fil.get(b, [])), l[29] if len(l) > 29 else ""])
        fe.append([c, (l[21] + l[22]).strip(), (l[23] + l[24]).strip(), l[27].strip().lower()])
    gravar("receita_go", "cnpj,razao,fantasia,natureza,situacao,data_situacao,motivo,inicio,cnae,cnae_nome,cnaes_sec,tipo_logr,logradouro,numero,complemento,bairro,cep,cod_municipio,municipio,capital,filiais_go,situacao_especial".split(","), ab)
    gravar("receita_go_contatos", ["cnpj", "telefone1", "telefone2", "email"], fe, True)
    foraf = [[b + x[1] + x[2], emp[b][1], x[4], x[5], x[11], mun.get(x[20], "")] for b, xs in fil.items() if b not in go for x in xs]
    gravar("filiais_de_fora", ["cnpj", "razao", "fantasia", "situacao", "cnae", "municipio"], foraf)
    so = [[l[0], l[2], qual.get(l[4], l[4]), l[5]] for l in cada("Socios") if l[0] in go]
    gravar("receita_go_dirigentes", ["cnpj_basico", "nome", "qualificacao", "entrada"], so, True)

def transferegov():
    VIVOS = []   # segura o leitor do zip aberto
    B = "https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/"
    def tab(n):
        a = None
        for u in (B + n + ".zip", B + n + ".csv.zip"):
            a = baixar(u, n + ".zip", n=3)
            if a: break
        if not a: return None, []
        g = abre_zip(a, "utf-8"); VIVOS.append(g); _, r = next(g); cab = [c.strip().strip("\ufeff").upper() for c in next(r)]; log(n, cab); return cab, r
    cab, r = tab("siconv_proponentes") ; prop = {}
    if cab:
        am = 0; sai = []
        iu = next((i for i, c in enumerate(cab) if c.startswith("UF")), None)
        for l in r:
            if am < 2: log(l); am += 1
            if iu is not None and len(l) > iu and l[iu] == "GO": sai.append(l)
        gravar("proponentes_go", cab, sai, True)
    cab, r = tab("siconv_proposta"); ids = set()
    if cab:
        ix = {c: i for i, c in enumerate(cab)}; sai = []; am = 0
        iu = ix.get("UF_PROPONENTE"); ina = ix.get("NATUREZA_JURIDICA")
        for l in r:
            if am < 2: log(l); am += 1
            if len(l) > max(iu, ina) and l[iu] == "GO" and re.search(r"sociedade civil|privad|associa|funda", l[ina], re.I): sai.append(l); ids.add(l[ix["ID_PROPOSTA"]])
        gravar("propostas_go", cab, sai)
    for n in ("siconv_convenio", "siconv_emenda"):
        cab, r = tab(n)
        if not cab: continue
        i = cab.index("ID_PROPOSTA"); gravar(n + "_go", cab, [l for l in r if len(l) > i and l[i] in ids])

def salic():
    B = "https://api.salic.cultura.gov.br/api/v1/projetos/"
    def js(u, n=5):
        for i in range(1, n + 1):
            try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={**UA, "Accept": "application/json"}), timeout=90).read())
            except Exception as e:
                if getattr(e, "code", 0) == 404: return None
                if i == n: log("falha", u, e)
                time.sleep(3 * i)
    prj = {}; off = 0
    while True:
        d = js(f"{B}?UF=GO&limit=100&offset={off}&format=json"); l = ((d or {}).get("_embedded") or {}).get("projetos") or []
        for p in l: prj[p["PRONAC"]] = p
        if off == 0 and l: log("campos", {k: str(v)[:60] for k, v in l[0].items()}); log("total", d.get("total"), d.get("count"))
        if len(l) < 100: break
        off += 100
        if off > 20000: break
    log("projetos GO", len(prj))
    cs = ["PRONAC", "ano_projeto", "nome", "cgccpf", "proponente", "segmento", "area", "municipio", "UF", "data_inicio", "data_termino", "situacao", "mecanismo", "valor_solicitado", "valor_aprovado", "valor_captado", "valor_projeto", "resumo"]
    soj = {k: p for k, p in prj.items() if len(re.sub(r"\D", "", str(p.get("cgccpf") or ""))) == 14}
    gravar("projetos_go", cs, [[str(p.get(c) if p.get(c) is not None else "")[:700] for c in cs] for p in soj.values()]); log("de pessoa jurídica", len(soj))
    alvo = [k for k, p in soj.items() if float(p.get("valor_captado") or 0) > 0]; log("com captação", len(alvo)); cap = []; prim = []
    def um(k):
        d = js(f"{B}{k}?format=json"); 
        if d and not prim: prim.append(1); log("detalhe", list(d)[:60], list((d.get("_embedded") or {})))
        return k, d
    with ThreadPoolExecutor(4) as ex:
        for k, d in ex.map(um, alvo):
            for c in ((d or {}).get("_embedded") or {}).get("captacoes") or []:
                doc = re.sub(r"\D", "", str(c.get("cgccpf") or ""))
                if len(doc) == 14: cap.append([k, soj[k]["cgccpf"], doc, c.get("nome_doador"), c.get("valor"), c.get("data_recibo")])
    gravar("captacoes_go", ["PRONAC", "proponente", "doador_cnpj", "doador", "valor", "data"], cap)

def cgu():
    P = "https://portaldatransparencia.gov.br/download-de-dados/"
    a = baixar(P + "emendas-parlamentares/UNICO", "emendas.zip")
    if a:
        for n, r in abre_zip(a, "latin-1"):
            cab = next(r); log(n, cab)
            iu = [i for i, c in enumerate(cab) if re.search(r"\buf\b", c, re.I)]; sai = []; am = 0
            for l in r:
                if am < 1: log(l); am += 1
                if re.search("favorecido", n, re.I) and any(i < len(l) and l[i].strip().upper() in ("GO", "GOIÁS", "GOIAS") for i in iu): sai.append(l)
            if sai: gravar("emendas_favorecido_go", cab, sai)
    try:
        h = urllib.request.urlopen(urllib.request.Request(P + "cepim", headers=UA), timeout=60).read().decode("utf-8", "replace")
        ar = re.findall(r'"ano"\s*:\s*"(\d{4})"\s*,\s*"mes"\s*:\s*"(\d\d)"\s*,\s*"dia"\s*:\s*"(\d\d)"', h); log("cepim datas", ar[-3:])
        if ar:
            a = baixar(P + "cepim/" + "".join(ar[-1]), "cepim.zip")
            for n, r in abre_zip(a, "latin-1"): cab = next(r); gravar("cepim_brasil", cab, list(r))
    except Exception: log(traceback.format_exc()[-500:])

# ---------- a trilha dos recursos (27/12/2026) ----------
BT = "https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/"
def tabela(n):
    a = None
    for u in (BT + n + ".zip", BT + n + ".csv.zip"):
        a = baixar(u, n + ".zip", n=3)
        if a: break
    if not a: return None, []
    g = abre_zip(a, "utf-8"); VIVOS.append(g); _, r = next(g); cab = [c.strip().strip("\ufeff").upper() for c in next(r)]; log(n, cab); return cab, r
VIVOS = []
OSC = re.compile(r"sociedade civil|privad|associa|funda", re.I)
def trilha():
    """Tudo o que o Transferegov publica das propostas de OSC de Goiás, e o quadro nacional de propostas de OSC por programa (quantas entraram, quantas viraram instrumento)."""
    from collections import Counter, defaultdict
    cab, r = tabela("siconv_proposta"); ix = {c: i for i, c in enumerate(cab)}; go = []; ids = set(); osc = {}
    for l in r:
        if len(l) < len(cab) - 2 or not OSC.search(l[ix["NATUREZA_JURIDICA"]]): continue
        i = l[ix["ID_PROPOSTA"]]; osc[i] = (l[ix["UF_PROPONENTE"]], l[ix["ANO_PROP"]], l[ix["DESC_ORGAO"]] or l[ix["DESC_ORGAO_SUP"]], l[ix["MODALIDADE"]], l[ix["SIT_PROPOSTA"]], l[ix["VL_REPASSE_PROP"]], l[ix["IDENTIF_PROPONENTE"]], l[ix["DIA_PROPOSTA"]])
        if l[ix["UF_PROPONENTE"]] == "GO": go.append(l); ids.add(i)
    fora = {j for j, c in enumerate(cab) if c in ("CD_AGENCIA", "CD_CONTA", "NM_BANCO", "SITUACAO_CONTA")}      # a conta da entidade não vai para cá
    gravar("propostas_go", [c for j, c in enumerate(cab) if j not in fora], [[x for j, x in enumerate(l) if j not in fora] for l in go]); log("propostas de OSC no país", len(osc))
    conv = {}; cab, r = tabela("siconv_convenio"); ix = {c: i for i, c in enumerate(cab)}; k = []
    for l in r:
        i = l[ix["ID_PROPOSTA"]]
        if i in osc: conv[i] = (l[ix["NR_CONVENIO"]], l[ix["SIT_CONVENIO"]], l[ix["VL_REPASSE_CONV"]], l[ix["VL_DESEMBOLSADO_CONV"]], l[ix["DIA_ASSIN_CONV"]])
        if i in ids: k.append(l)
    gravar("convenios_go", cab, k); nrs = {l[ix["NR_CONVENIO"]] for l in k}
    cab, r = tabela("siconv_programa_proposta"); ix = {c: i for i, c in enumerate(cab)}; pp = defaultdict(list); lig = []
    for l in r:
        if l[ix["ID_PROPOSTA"]] in osc: pp[l[ix["ID_PROPOSTA"]]].append(l[ix["ID_PROGRAMA"]])
        if l[ix["ID_PROPOSTA"]] in ids: lig.append(l)
    gravar("programa_proposta_go", cab, lig)
    emd = defaultdict(list); cab, r = tabela("siconv_emenda"); ix = {c: i for i, c in enumerate(cab)}; k = []
    for l in r:
        i = l[ix["ID_PROPOSTA"]]
        if i in osc: emd[i].append(l[ix["QUALIF_PROPONENTE"]])
        if i in ids: k.append(l)
    gravar("emendas_go", cab, k)
    usados = {p for v in pp.values() for p in v}; cab, r = tabela("siconv_programa"); ix = {c: i for i, c in enumerate(cab)}; prog = {}
    for l in r:
        if l[ix["ID_PROGRAMA"]] in usados or OSC.search(l[ix["NATUREZA_JURIDICA_PROGRAMA"]]):
            uf = l[ix["UF_PROGRAMA"]]; d = prog.setdefault(l[ix["ID_PROGRAMA"]], [list(l), set(), set()]); d[1].add(uf); d[2].add(l[ix["NATUREZA_JURIDICA_PROGRAMA"]])
    sai = []
    for d in prog.values(): l = d[0]; l[ix["UF_PROGRAMA"]] = "|".join(sorted(d[1])); l[ix["NATUREZA_JURIDICA_PROGRAMA"]] = "|".join(sorted(d[2])); sai.append(l)
    gravar("programas_osc", cab, sai)
    q = Counter()
    for i, v in osc.items():
        f = "emenda" if i in emd else "sem emenda"; c = conv.get(i)
        for p in pp.get(i) or [""]: q[(p, "GO" if v[0] == "GO" else "BR", v[1], v[2], v[3], f, v[4], "instrumento" if c else "sem instrumento", (c or ["", ""])[1])] += 1
    gravar("quadro_nacional_osc", ["ID_PROGRAMA", "ONDE", "ANO", "ORGAO", "MODALIDADE", "EMENDA", "SIT_PROPOSTA", "INSTRUMENTO", "SIT_CONVENIO", "N"], [[*k, n] for k, n in sorted(q.items())])
    for n, chave, alvo in (("siconv_justificativas_proposta", "ID_PROPOSTA", ids), ("siconv_plano_aplicacao_detalhado", "ID_PROPOSTA", ids), ("siconv_meta_crono_fisico", "ID_PROPOSTA|NR_CONVENIO", ids | nrs), ("siconv_etapa_crono_fisico", "ID_PROPOSTA|NR_CONVENIO", ids | nrs),
                           ("siconv_desembolso", "NR_CONVENIO", nrs), ("siconv_termo_aditivo", "NR_CONVENIO", nrs), ("siconv_prorroga_oficio", "NR_CONVENIO", nrs), ("siconv_historico_situacao", "ID_PROPOSTA", ids), ("siconv_cronograma_desembolso", "ID_PROPOSTA|NR_CONVENIO", ids | nrs), ("siconv_empenho", "NR_CONVENIO", nrs)):
        try:
            cab, r = tabela(n)
            if not cab: continue
            c = [cab.index(x) for x in chave.split("|") if x in cab]
            if not c: log("sem a chave", n); r = list(zip(r, range(3))); log(r); continue
            gravar(n.replace("siconv_", "") + "_go", cab, [l for l in r if any(len(l) > j and l[j] in alvo for j in c)])
        except Exception as e: log("falha", n, repr(e))
def etapas():
    """As etapas de cada meta do plano de trabalho das propostas de OSC de Goiás: a tabela só traz o número da meta."""
    import csv as _c, gzip as _g, io as _i
    b = Path("saida/trilha/meta_crono_fisico_go.csv.gz"); metas = {l["ID_META"] for l in _c.DictReader(_i.StringIO(_g.decompress(b.read_bytes()).decode()))}
    cab, r = tabela("siconv_etapa_crono_fisico"); i = cab.index("ID_META"); gravar("etapas_go", cab, [l for l in r if len(l) > i and l[i] in metas])
    nrs = {l["NR_CONVENIO"] for l in _c.DictReader(_i.StringIO(_g.decompress(Path("saida/trilha/convenios_go.csv.gz").read_bytes()).decode()))}
    for n in ("siconv_pagamento", "siconv_solicitacao_alteracao", "siconv_solicitacao_rendimento_aplicacao", "siconv_licitacao"):
        try:
            cab, r = tabela(n)
            if not cab: log("sem", n); continue
            c = next((j for j, x in enumerate(cab) if x == "NR_CONVENIO"), None); log(n, cab)
            if c is None: continue
            fora = {j for j, x in enumerate(cab) if re.search("FORNECEDOR|CPF|DESC_DL|NR_DL|CONTA|AGENCIA", x)}
            gravar(n.replace("siconv_", "") + "_go", [x for j, x in enumerate(cab) if j not in fora], [[x for j, x in enumerate(l) if j not in fora] for l in r if len(l) > c and l[c] in nrs])
        except Exception as e: log("falha", n, repr(e))
def propostas_mun():
    """Prefeituras, fundos e órgãos de Goiás: só as propostas ligadas a emenda, com o andamento."""
    cab, r = tabela("siconv_emenda"); ix = {c: i for i, c in enumerate(cab)}; em = list(r); com = {l[ix["ID_PROPOSTA"]] for l in em}; cabe = cab
    cab, r = tabela("siconv_proposta"); ix = {c: i for i, c in enumerate(cab)}; go = []; ids = set()
    fora = {j for j, c in enumerate(cab) if c in ("CD_AGENCIA", "CD_CONTA", "NM_BANCO", "SITUACAO_CONTA")}
    for l in r:
        if len(l) < len(cab) - 2 or l[ix["UF_PROPONENTE"]] != "GO" or l[ix["ID_PROPOSTA"]] not in com or l[ix["ANO_PROP"]] < "2018": continue
        go.append([x for j, x in enumerate(l) if j not in fora]); ids.add(l[ix["ID_PROPOSTA"]])
    gravar("propostas_mun", [c for j, c in enumerate(cab) if j not in fora], go); i = cabe.index("ID_PROPOSTA"); gravar("emendas_mun", cabe, [l for l in em if l[i] in ids])
    cab, r = tabela("siconv_convenio"); ix = {c: i for i, c in enumerate(cab)}; k = [l for l in r if l[ix["ID_PROPOSTA"]] in ids]; gravar("convenios_mun", cab, k); nrs = {l[ix["NR_CONVENIO"]] for l in k}
    for n, chave, alvo in (("siconv_historico_situacao", "ID_PROPOSTA", ids), ("siconv_termo_aditivo", "NR_CONVENIO", nrs), ("siconv_prorroga_oficio", "NR_CONVENIO", nrs), ("siconv_desembolso", "NR_CONVENIO", nrs)):
        cab, r = tabela(n); i = cab.index(chave); gravar(n.replace("siconv_", "") + "_mun", cab, [l for l in r if len(l) > i and l[i] in alvo])
def emendas_cgu():
    """O arquivo das emendas da CGU traz o objeto do convênio e a ação do orçamento de cada emenda."""
    a = baixar("https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO", "em.zip", n=4)
    if not a: return
    cod = set(json.loads((AQUI / "emendas_go.json").read_text()))
    for n, r in abre_zip(a, "latin-1"):
        cab = [c.strip().strip("\ufeff") for c in next(r)]; log(n, cab); i = next((j for j, c in enumerate(cab) if "digo da Emenda" in c), 0)
        k = next((j for j, c in enumerate(cab) if c in ("UF", "UF do Beneficiário", "UF Favorecido")), None) if "Parcerias" in n or "PorFav" in n else None
        gravar("cgu_" + re.sub(r"\W+", "_", n.rsplit(".", 1)[0]), cab, [l for l in r if len(l) > i and (l[k] == "GO" if k is not None else l[i] in cod)])
def emendas_cgu_todas():
    """Os mesmos arquivos, agora para toda emenda que teve empenho, liquidação ou pagamento em Goiás de 2020 a 2026."""
    a = baixar("https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO", "em.zip", n=4)
    if not a: return
    cod = set(json.loads((AQUI / "emendas_go_todas.json").read_text()))
    for n, r in abre_zip(a, "latin-1"):
        cab = [c.strip().strip("\ufeff") for c in next(r)]; log(n, cab); i = next((j for j, c in enumerate(cab) if "digo da Emenda" in c), 0)
        if "PorFav" in n: continue
        ge = [j for j, c in enumerate(cab) if re.search("UF|Munic|Localidade|Convenente|Benefici", c)]; go = lambda l: any(x == "GO" or x.endswith((" - GO", "/GO")) or "GOIÁS" in x.upper() or "GOIAS" in x.upper() for x in (l[j] for j in ge if j < len(l)))
        gravar("cgu_" + re.sub(r"\W+", "_", n.rsplit(".", 1)[0]), cab, [l for l in r if len(l) > i and (l[i] in cod if "EmendasParlamentares" in n or "Especiais" in n else l[i] in cod and (go(l) or not ge))])
def convenios_cgu():
    import datetime
    for d in range(0, 6):
        dia = (datetime.date(2026, 12, 27) - datetime.timedelta(days=d)).strftime("%Y%m%d")
        a = baixar(f"https://portaldatransparencia.gov.br/download-de-dados/convenios/{dia}", "cv.zip", n=1)
        if a: break
    if not a: return
    for n, r in abre_zip(a, "latin-1"):
        cab = [c.strip().strip("\ufeff") for c in next(r)]; log(n, cab); u = next(j for j, c in enumerate(cab) if c.upper().strip() == "UF")
        t = next((j for j, c in enumerate(cab) if "TIPO" in c.upper() and "CONVENENTE" in c.upper()), None)
        gravar("cgu_convenios_go", cab, [l for l in r if len(l) > u and l[u] == "GO" and (t is None or re.search("sem fins|associa|funda|privad", l[t], re.I))])

try: globals()[A.parte]()
except Exception: log("ERRO", traceback.format_exc()[-1500:])
finally: (S / "registro.txt").write_text("\n".join(REG), encoding="utf-8")
