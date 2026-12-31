"""Especificação dos serviços novos do Transferegov e páginas de parcerias das prefeituras e secretarias (titular, 31/12/2026, 17h14)."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
from bs4 import BeautifulSoup
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
B = "https://api-publica.transferegov.gestao.gov.br/"; E = {}
for m in ("parcerias", "ted", "fundoafundo", "transferenciasespeciais"):
    try:
        o = s.get(B + m + "/openapi.json", timeout=60).json(); E[m] = {p: [[q["name"], q.get("required", False)] for q in v.get("get", {}).get("parameters", [])] for p, v in o["paths"].items()}
    except Exception as e: E[m] = repr(e)
(S / "spec.json").write_text(json.dumps(E, ensure_ascii=False))
A = {}
for u in ("parcerias/proposta?limit=2&sg_uf_recebedor=GO", "parcerias/proposta?tamanho_da_pagina=2&pagina=1&sg_uf_recebedor=GO", "parcerias/parceria?tamanho_da_pagina=1", "ted/plano-acao?tamanho_da_pagina=1"):
    try: r = s.get(B + u, timeout=90); A[u] = [r.status_code, r.text[:3000], r.text[-400:]]
    except Exception as e: A[u] = repr(e)
(S / "amostra.json").write_text(json.dumps(A, ensure_ascii=False))
N = "aguaslindasdegoias caldasnovas itumbiara inhumas rioverde jatai anapolis trindade senadorcanedo formosa novogama jaragua valparaisodegoias catalao luziania mineiros aparecida belavista belavistadegoias goianesia porangatu niquelandia planaltina planaltinago cristalina morrinhos quirinopolis pirenopolis goianira santoantoniododescoberto iporapiracanjuba ipora piracanjuba goias uruacu minacu posse silvania bomjesus pontalina ceres itaberai palmeirasdegoias acreuna hidrolandia neropolis guapo cocalzinho alexania abadiania cidadeocidental padrebernardo".split()
U = [f"https://acessoainformacao.{n}.go.gov.br/cidadao/informacao/{p}" for n in N for p in ("parcerias_acordos", "emendas_municipais")]
U += ["https://rioverde.go.gov.br/parcerias-com-oscs/", "https://www.jatai.go.gov.br/emendasimpositivas/", "https://catalao.go.gov.br/transparencia/convenios", "https://goias.gov.br/educacao/parcerias-com-oscs/", "https://goias.gov.br/social/parcerias-firmadas-entre-suas-pastas-com-entidades/", "https://goias.gov.br/social/acordos-convenios-parcerias-termos-e-transferencias/", "https://transparencia.go.gov.br/convenios-realizados-concedidos/", "https://transparencia.aparecida.go.gov.br", "https://www.anapolis.go.gov.br/portal/transparencia/", "https://sei.go.gov.br/sei/modulos/pesquisa/md_pesq_processo_pesquisar.php?acao_externa=protocolo_pesquisar&acao_origem_externa=protocolo_pesquisar&id_orgao_acesso_externo=0"]
def f(u):
    try:
        r = s.get(u, timeout=30); b = BeautifulSoup(r.text, "lxml"); [x.decompose() for x in b(["script", "style"])]
        return u, r.status_code, len(r.content), r.url, re.sub(r"\s+", " ", b.get_text(" "))[:1500], sorted({(re.sub(r"\s+", " ", a.get_text(" ", strip=True))[:80], a["href"]) for a in b.find_all("a", href=True) if re.search(r"parceri|fomento|colabora|osc|plano|emenda|termo|\.pdf|drive|anexo|download", a["href"] + a.get_text(), re.I)})[:150]
    except Exception as e: return u, type(e).__name__
with ThreadPoolExecutor(12) as ex: R = list(ex.map(f, U))
(S / "paginas.json").write_text(json.dumps(R, ensure_ascii=False, indent=0))
