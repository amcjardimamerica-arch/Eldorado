"""Que abas públicas o «Acesso Livre» do Transferegov mostra em cada proposta: pareceres, plano de trabalho e prestação de contas. Só lê; guarda o texto cifrado."""
import sys, json, re, io, csv, gzip
from pathlib import Path
sys.path.insert(0, "coletor")
sys.argv = ["x", sys.argv[1], sys.argv[2], "1"]
from docs import *
P = list(csv.DictReader(io.StringIO(gzip.decompress((S.parent / "trilha" / "convenios_go.csv.gz").read_bytes()).decode())))
alvo = [r for r in P if r["SIT_CONVENIO"] in ("Prestação de Contas Rejeitada", "Prestação de Contas Aprovada com Ressalvas", "Prestação de Contas Concluída", "Em execução") and r["ANO"] >= "2018"]
esc = []; vis = set()
for r in alvo:
    if r["SIT_CONVENIO"] not in vis: vis.add(r["SIT_CONVENIO"]); esc.append(r)
R = []
for r0 in esc:
    v = Visita(); r, b = abre(v, r0["ID_PROPOSTA"]); L = []
    if not b: log("não abriu", r0["NR_CONVENIO"]); continue
    for x in b.select("a,input[type=button],input[type=submit],button,div[id*=menu],td[onclick],div[onclick],span[onclick]"):
        t = re.sub(r"\s+", " ", (x.get_text(" ", strip=True) or x.get("value") or ""))[:80]; z = " ".join([x.get("href") or "", x.get("onclick") or ""])
        if t and z.strip(): L.append((t, z[:260]))
    log(r0["NR_CONVENIO"], r0["SIT_CONVENIO"], "ligações", len(L))
    reg = {"nr": r0["NR_CONVENIO"], "id": r0["ID_PROPOSTA"], "url": r.url, "texto": b.get_text(" ", strip=True)[:6000], "ligacoes": L, "abas": []}
    for t, z in L:
        if not re.search(r"(?i)parecer|plano|presta|execu|requisi|esclarec|notifica|ajuste|TA|cronograma|crono|hist[oó]rico|meta|programa", t): continue
        m = re.search(r"""((?:https?://|/)[^'"\s;)]+\.do[^'"\s;)]*)""", z)
        if not m: continue
        u = urllib.parse.urljoin(r.url, m.group(1).replace("&amp;", "&")); q, c = v.pagina(u); tx = c.get_text(" ", strip=True) if c else ""
        lig = [(re.sub(r"\s+", " ", (y.get_text(" ", strip=True) or y.get("value") or ""))[:80], " ".join([y.get("href") or "", y.get("onclick") or ""])[:260]) for y in c.select("a,input[type=button],input[type=submit]")] if c else []
        reg["abas"].append({"aba": t, "url": u, "st": q.status_code if q is not None else None, "texto": re.sub(r"\s+", " ", tx)[:15000], "ligacoes": [k for k in lig if k[0] and k[1].strip()][:120]}); log("  aba", t, len(tx))
    R.append(reg)
a = T / "abas.json"; a.write_text(json.dumps(R, ensure_ascii=False), encoding="utf-8"); cifra(a, S / "abas.json.p7")
(S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
