"""Fontes abertas de plano de trabalho que ainda não foram lidas (titular, 31/12/2026, 17h14). Só páginas e serviços públicos."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); L = []
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
def log(*a): t = " ".join(str(x) for x in a); L.append(t[:3500]); print(t[:200], flush=True)
def g(u, n=700, **k):
    try:
        r = s.get(u, timeout=40, **k); t = re.sub(r"\s+", " ", r.text[:200000]) if "pdf" not in (r.headers.get("content-type") or "") else ""
        lk = sorted(set(re.findall(r'href="([^"]*(?:osc|parceri|fomento|colabora|13\.?019|terceiro-setor|convenio|emenda)[^"]*)"', r.text, re.I)))[:40] if t else []
        log(r.status_code, len(r.content), r.headers.get("content-type"), u, "|", t[:n] if "json" in (r.headers.get("content-type") or "") else "", "|", json.dumps(lk, ensure_ascii=False)); return r
    except Exception as e: log("ERRO", u, repr(e)[:150]); return None
U = []
for h in ("https://api-publica.transferegov.gestao.gov.br", "https://api.transferegov.gestao.gov.br"):
    for p in ("ted", "parcerias", "obrasgov", "fundoafundo"): U += [f"{h}/{p}/", f"{h}/{p}/openapi.json"]
    U += [f"{h}/ted/plano_acao?limit=2", f"{h}/ted/termo_execucao?limit=2", f"{h}/parcerias/programa?limit=2", f"{h}/parcerias/proposta?limit=2", f"{h}/parcerias/plano_trabalho?limit=2", f"{h}/parcerias/parceria?limit=2"]
C = "02600740000194"
U += [f"https://consultafns.saude.gov.br/recursos/proposta/consultar?ano=2025&sgUf=GO&nuCpfCnpj={C}", f"https://consultafns.saude.gov.br/recursos/proposta/consultar?ano=2025&sgUf=GO&cpfCnpj={C}", "https://consultafns.saude.gov.br/recursos/proposta/consultar?ano=2025&sgUf=GO&count=3&page=2",
      f"https://consultafns.saude.gov.br/recursos/proposta/consultar?ano=2024&cnpj={C}"]
for x in ("aparecida.go.gov.br", "www.aparecida.go.gov.br", "belavistadegoias.go.gov.br", "jaragua.go.gov.br", "senadorcanedo.go.gov.br", "anapolis.go.gov.br", "www.anapolis.go.gov.br", "trindade.go.gov.br", "rioverde.go.gov.br", "itumbiara.go.gov.br", "luziania.go.gov.br", "valparaisodegoias.go.gov.br", "catalao.go.gov.br", "jatai.go.gov.br", "caldasnovas.go.gov.br", "formosa.go.gov.br", "aguaslindasdegoias.go.gov.br", "novogama.go.gov.br", "inhumas.go.gov.br", "mineiros.go.gov.br", "transparencia.aparecida.go.gov.br", "transparencia.anapolis.go.gov.br", "www.goiania.go.gov.br/transparencia", "www.goiania.go.gov.br/sing_servicos/termo-de-parcerias", "transparencia.go.gov.br", "transparencia.go.gov.br/convenios-e-parcerias", "goias.gov.br/transparencia", "goias.gov.br/controladoria", "goias.gov.br/social/parcerias", "goias.gov.br/educacao/parcerias", "goias.gov.br/relacoesinstitucionais", "sei.go.gov.br", "sei.go.gov.br/sei/modulos/pesquisa/md_pesq_processo_pesquisar.php?acao_externa=protocolo_pesquisar&acao_origem_externa=protocolo_pesquisar&id_orgao_acesso_externo=0",
          "funape.org.br", "www.funape.org.br/site/transparencia", "fundahc.com.br", "rtve.org.br", "funtec.org.br", "institutocasadavila.org.br", "programandoofuturo.org.br"):
    U.append("https://" + x)
with ThreadPoolExecutor(12) as ex: list(ex.map(g, U))
(S / "registro.txt").write_text("\n".join(L), encoding="utf-8")
