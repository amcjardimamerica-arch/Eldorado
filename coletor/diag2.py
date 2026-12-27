import sys; from pathlib import Path; sys.path.insert(0,"coletor")
import io, csv, gzip
sys.argv = ["x", sys.argv[1], sys.argv[2], "2", "amostra"]
from docs import *
import compacta as C
P = list(csv.DictReader(io.StringIO(gzip.decompress((S.parent / "trilha" / "convenios_go.csv.gz").read_bytes()).decode())))
v = Visita(); r0 = next(r for r in P if r["NR_CONVENIO"] == "941788"); L = [x for x in listar(v, r0) if serve(x[0], x[2])]
o = T / "941788-0"; o.write_bytes(v.pede(L[0][1]).content)
for f in (o, str(o), Path(str(o)+".pdf")):
    if not Path(f).exists(): Path(f).write_bytes(o.read_bytes())
    q = C.roda("qpdf","--show-npages",f); log(str(f), q.returncode, q.stdout[:200], q.stderr[:300], C.paginas(f), len(C.texto(f)))
b = C.gs(o, T/"g.pdf", 130, .9); q = C.roda("gs","-q","-dNOPAUSE","-dBATCH","-dSAFER","-sDEVICE=pdfwrite",f"-sOutputFile={T/'h.pdf'}",o); log("gs", q.returncode, q.stdout[:500], q.stderr[:300], (T/'h.pdf').stat().st_size, b.exists() and b.stat().st_size)
log(C.compacta(o, T/"z.pdf")[0])
(S / "registro2.txt").write_text("\n".join(LOG), encoding="utf-8")
