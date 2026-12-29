"""O que as abas públicas do «Acesso Livre» do Transferegov mostram em cada proposta: pareceres, ajustes, relatórios e prestação de contas. Só lê o que o menu
público oferece ao visitante; o texto fica cifrado."""
import sys, json, re, io, csv, gzip
from pathlib import Path
sys.path.insert(0, "coletor")
sys.argv = ["x", sys.argv[1], sys.argv[2], "1"]
from docs import *
P = list(csv.DictReader(io.StringIO(gzip.decompress((S.parent / "trilha" / "convenios_go.csv.gz").read_bytes()).decode())))
esc = []; vis = set()
for r in sorted(P, key=lambda r: r["ANO"], reverse=True):
    if r["SIT_CONVENIO"] in ("Prestação de Contas Rejeitada", "Prestação de Contas Aprovada com Ressalvas", "Prestação de Contas Concluída", "Em execução", "Inadimplente") and r["SIT_CONVENIO"] not in vis: vis.add(r["SIT_CONVENIO"]); esc.append(r)
OBJ = ["DetalharParecerProposta", "ListarAjustePlanoTrabalho", "DetalharCronoFisico"]; CON = ["ListarRelatoriosExecucao", "ConsultarTCE", "ListarTermosAditivos"]
def le(v, u, d=None):
    q, c = v.pagina(u, d); tx = re.sub(r"[ \t]+", " ", c.get_text("\n", strip=True)) if c else ""
    return q, c, {"url": u, "fim": q.url if q is not None else "", "st": q.status_code if q is not None else None, "texto": tx[:20000], "html": str(c)[-30000:] if c else ""}
R = []
for r0 in esc:
    v = Visita(); r, b = abre(v, r0["ID_PROPOSTA"]); reg = {"nr": r0["NR_CONVENIO"], "sit": r0["SIT_CONVENIO"], "abas": []}
    for tipo, ds in (("SelecionarObjeto", OBJ), ("SelecionarConvenio", CON)):
        for d in ds:
            q, c, x = le(v, f"{D}/voluntarias/proposta/{tipo}/{tipo}.do?destino={d}"); x["aba"] = d; reg["abas"].append(x); log(r0["NR_CONVENIO"], d, x["st"], len(x["texto"]))
            if d == "DetalharParecerProposta" and c:
                for n, a in enumerate(c.select("a[href*=arecer], a[onclick*=arecer], input[onclick*=arecer]")[:6]): log("   lig", (a.get("href") or "")[:150], (a.get("onclick") or "")[:200], a.get_text(strip=True)[:40] or a.get("value"))
    q, c, x = le(v, f"{D}/voluntarias/prestacao/prestacaocontas/ManterPrestacaoConta/manterPrestacaoContas.jsf"); x["aba"] = "contas"; reg["abas"].append(x); log("contas", x["st"], len(x["texto"]))
    R.append(reg)
a = T / "abas.json"; a.write_text(json.dumps(R, ensure_ascii=False), encoding="utf-8"); cifra(a, S / "abas.json.p7")
(S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
