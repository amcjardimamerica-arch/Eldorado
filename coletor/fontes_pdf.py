"""O texto das listas em PDF que são a fonte de recursos já no cadastro (resultados de editais): para achar o projeto de cada entidade. Sai cifrado."""
import json, re, subprocess, sys, hashlib, tarfile
from pathlib import Path
import requests
S = Path(sys.argv[1]); T = Path(sys.argv[2]); S.mkdir(parents=True, exist_ok=True); (T / "f").mkdir(parents=True, exist_ok=True); s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0"; ind = {}
for u in json.loads((Path(__file__).parent / "fontes_pdf.json").read_text()):
    h = hashlib.sha1(u.encode()).hexdigest()[:10]
    try: r = s.get(u, timeout=90)
    except Exception as e: ind[u] = repr(e)[:80]; continue
    if r.status_code != 200: ind[u] = r.status_code; continue
    p = T / f"{h}.pdf"; p.write_bytes(r.content); subprocess.run(["pdftotext", "-layout", str(p), str(T / "f" / f"{h}.txt")]); ind[u] = [h, len(r.content), (T / "f" / f"{h}.txt").stat().st_size if (T / "f" / f"{h}.txt").exists() else 0]
(S / "indice.json").write_text(json.dumps(ind, ensure_ascii=False, indent=0), encoding="utf-8")
with tarfile.open(T / "f.tar.gz", "w:gz") as t: t.add(T / "f", "f")
subprocess.run(["openssl", "smime", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-in", str(T / "f.tar.gz"), "-out", str(S / "textos.tar.gz.p7"), str(Path(__file__).parent / "publica.pem")], check=True)
