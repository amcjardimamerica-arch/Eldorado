import sys; sys.argv = ["x", sys.argv[1], sys.argv[2], "2", "amostra"]
from docs import *
from compacta import *
P = list(csv.DictReader(io.StringIO(gzip.decompress((S.parent / "trilha" / "convenios_go.csv.gz").read_bytes()).decode())))
v = Visita(); r0 = next(r for r in P if r["NR_CONVENIO"] == "941788"); L = listar(v, r0); (T / "sai").mkdir(exist_ok=True)
for k, (n, u, t) in enumerate([x for x in L if serve(x[0], x[2])] + [x for x in L if not serve(x[0], x[2])][:2]):
    r = v.pede(u); f = T / f"o{k}.pdf"; f.write_bytes(r.content); log(n, len(r.content), r.content[:12], r.headers.get("content-type"))
    for c in (["qpdf", "--show-npages", f], ["qpdf", "--version"], ["qpdf", "--check", f], ["gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pdfwrite", f"-sOutputFile={T/'r.pdf'}", f], ["pdfinfo", f], ["ls", "-la", T]):
        q = roda(*c); log("  ", " ".join(map(str, c))[:80], q.returncode, q.stdout[:900], q.stderr[:500])
    (T / "sai" / f"o{k}.pdf").write_bytes(r.content)
empacota("diag", L); (S / "registro.txt").write_text("\n".join(LOG), encoding="utf-8")
