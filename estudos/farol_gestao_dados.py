"""Estudo da gestão da captação no Farol (titular, 24/12/2026): os dados públicos de agora, para desenhar e testar fora do ar.
Só lê os bancos restaurados da guarda; grava num ramo de estudo o que o site já publica e as medidas."""
import json
import sqlite3
import sys
from pathlib import Path

from eldorado.base.painel.dados import gerar

saida = Path(sys.argv[1])
saida.mkdir(parents=True, exist_ok=True)
print(gerar(Path("/tmp/site")))
for n in ("farol.json", "empresas.json", "ranking_apoiadores.json"):
    p = Path("/tmp/site/dados") / n
    if p.exists():
        (saida / n).write_bytes(p.read_bytes())
D = json.loads(Path("/tmp/site/dashboard-dados.json").read_text(encoding="utf-8"))
(saida / "painel.json").write_text(json.dumps({k: D.get(k) for k in ("gerado_em", "enquadramento", "calendario_decisao", "eventos", "proximas_aberturas",
                                                                    "tipos_evento", "editais")}, ensure_ascii=False), encoding="utf-8")
casos = json.loads((saida / "farol.json").read_text(encoding="utf-8"))["casos"]
con = sqlite3.connect("file:dados/biblioteca.db?mode=ro", uri=True)
docs = {}
for lid in casos:
    docs[lid] = [{"doc": d, "url": u, "paginas": n, "letras": k} for d, u, n, k in con.execute(
        "SELECT d.id, d.url, COUNT(p.numero), SUM(p.caracteres) FROM documento d JOIN pagina p ON p.documento_id = d.id "
        "WHERE d.id IN (SELECT documento_id FROM certidao WHERE livro_id = ?) GROUP BY d.id", (lid,))]
(saida / "documentos.json").write_text(json.dumps(docs, ensure_ascii=False, indent=0), encoding="utf-8")
print({"casos": len(casos), "com_documento": sum(1 for v in docs.values() if v)})
