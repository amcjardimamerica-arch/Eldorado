import sys, re
sys.argv = [sys.argv[0], sys.argv[1], "/tmp/x"]
from docs import *
v = Visita(); u = f"{D}/voluntarias/ConsultarProposta/ResultadoDaConsultaDePropostaDetalharProposta.do?idProposta=1505155&Usr=guest&Pwd=guest"
r = v.s.get(u, timeout=60); txt = [str([(x.status_code, x.url[:150]) for x in r.history]), r.text]
b = BeautifulSoup(r.text, "lxml"); f = b.find("form")
if f:
    r = v.s.post(urllib.parse.urljoin(r.url, f.get("action")), data={i.get("name"): i.get("value") or "" for i in f.select("input[name]")}, timeout=60); txt += ["=====", str(r.status_code), r.url, r.text]
for x in ("https://discricionarias.transferegov.sistema.gov.br/voluntarias/Principal/Principal.do", "https://portal.transferegov.sistema.gov.br/portal/home"):
    try: r2 = requests.get(x, timeout=60); txt += ["=====", x, str(r2.status_code), r2.url, r2.text[:6000]]
    except Exception as e: txt.append(repr(e))
(S / "p.txt").write_text(re.sub(r'(SAML\w+" value=")[^"]{80,}', r'\1…', "\n".join(txt)), encoding="utf-8")
