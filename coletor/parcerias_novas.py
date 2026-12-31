"""Transferegov, módulo novo de Gestão de Parcerias e Termos de Execução Descentralizada (dados abertos): proposta, metas, itens, cronograma, análises e parceria das entidades de Goiás. O resultado vai cifrado."""
import gzip, json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
S, T = Path(sys.argv[1]), Path(sys.argv[2]); S.mkdir(parents=True, exist_ok=True); T.mkdir(parents=True, exist_ok=True); L = []
B = "https://api-publica.transferegov.gestao.gov.br/"; s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) Chrome/131"
s.mount("https://", requests.adapters.HTTPAdapter(pool_connections=16, pool_maxsize=16))
def log(*a): t = " ".join(map(str, a)); L.append(t[:600]); print(t[:300], flush=True); (S / "registro.txt").write_text("\n".join(L), encoding="utf-8")
def tudo(p, **q):
    out, n = [], 1
    while True:
        for k in range(5):
            try:
                r = s.get(B + p, params={**q, "pagina": n, "tamanho_da_pagina": 200}, timeout=120)
                if r.status_code == 200: break
                if r.status_code in (404, 422): log(p, q, r.status_code, r.text[:200]); return out
            except Exception as e: r = None
            time.sleep(3 * (k + 1))
        else: log("FALHOU", p, q, n); return out
        j = r.json(); out += j["data"]
        if n >= j.get("total_pages", 1): return out
        n += 1
P = tudo("parcerias/proposta", sg_uf_recebedor="GO"); PUB = re.compile(r"públic|municip|estad(o|ual)|federal|autarq|órgão|prefeitura|poder", re.I)
log("propostas GO", len(P)); Q = [p for p in P if not PUB.search(p.get("nm_natureza_juridica") or "")]; log("de entidades", len(Q))
def det(p):
    i = p["id_proposta"]; o = {"p": p}
    for k, e in (("metas", "meta-proposta"), ("crono", "cronograma-desembolso"), ("analise", "analise-proposta"), ("indic", "proposta-resultado-indicador"), ("dist", "distribuicao-recurso-proposta"), ("parceria", "parceria"), ("hist", "historico-proposta")): o[k] = tudo("parcerias/" + e, id_proposta=i)
    et = {e.get("id_etapa_proposta") for m in o["metas"] for e in (m.get("etapas") or m.get("etapa") or []) if isinstance(e, dict)} - {None}
    o["itens"] = [x for e in sorted(et) for x in tudo("parcerias/item-proposta", id_etapa_proposta=e)]
    for q in o["parceria"]:
        for k, e in (("empenho", "empenho-parceria"), ("dh", "documento-habil"), ("hist", "historico-parceria")): q["_" + k] = tudo("parcerias/" + e, id_parceria=q["id_parceria"])
    return o
with ThreadPoolExecutor(10) as ex: R = list(ex.map(det, Q))
M = [{k: p.get(k) for k in ("id_proposta", "cnpj_ente_recebedor", "nm_ente_recebedor", "nm_natureza_juridica", "ds_objeto", "ano_proposta", "cnpj_executor", "nm_executor", "cnpj_terceiro_signatario", "nm_terceiro_signatario")} for p in P]
D = {"propostas": R, "todas": M}; log("detalhes", len(R), "com metas", sum(bool(r["metas"]) for r in R), "itens", sum(len(r["itens"]) for r in R), "com parceria", sum(bool(r["parceria"]) for r in R))
A = tudo("ted/planos-acao"); GO = re.compile(r"goi[aá]s|goiano|jata[ií]|catal[aã]o|\bUFG\b|\bIFG\b", re.I); A = [a for a in A if GO.search(json.dumps(a, ensure_ascii=False))]; log("ted de GO", len(A), json.dumps(A[:1], ensure_ascii=False)[:500])
def ted(a):
    i = a["id_plano_acao"]; o = {"p": a, "termo": tudo("ted/termos-execucao", id_plano_acao=i), "metas": tudo("ted/planos-acao-metas", id_plano_acao=i), "pareceres": tudo("ted/planos-acao-pareceres", id_plano_acao=i), "crono": tudo("ted/planos-trabalho-cronogramas", id_plano_acao=i), "nc": tudo("ted/notas-credito", id_plano_acao=i)}
    for m in o["metas"]: m["_etapas"] = tudo("ted/planos-acao-metas-etapas", id_meta=m["id_meta"])
    return o
with ThreadPoolExecutor(10) as ex: D["ted"] = list(ex.map(ted, A))
f = T / "p.json.gz"; f.write_bytes(gzip.compress(json.dumps(D, ensure_ascii=False).encode()))
subprocess.run(["tar", "cf", "t.tar", "p.json.gz"], cwd=T, check=True)
subprocess.run(["openssl", "smime", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-in", str(T / "t.tar"), "-out", str(S / "dados.p7"), str(Path(__file__).parent / "publica.pem")], check=True); log("fim", f.stat().st_size)
