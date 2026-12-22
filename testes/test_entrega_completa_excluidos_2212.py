"""22/12/2026 (R41): o livro excluído ou unido não é mais devido no lote. O veredito dos 7 livros do Farol de 21/12 foi
recusado por inteiro porque o lote ainda cobrava os 8 livros já descartados (a exclusão lógica não muda a fase)."""
import json
import sqlite3

from eldorado.base.cartorio import analise_externa as ae


def test_excluido_e_unido_nao_sao_devidos(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "verificacao/lotes").mkdir(parents=True)
    (tmp_path / "verificacao/lotes/lote-x.json").write_text(json.dumps(
        {"lote": "lote-x", "gerado_em": "2026-11-02T00:00:00", "livros": [{"livro_id": i} for i in "ABC"]}))
    b = sqlite3.connect(":memory:")
    b.executescript("CREATE TABLE passaporte(livro_id TEXT, fase TEXT, entrou_em TEXT); CREATE TABLE livro(id TEXT, situacao TEXT);"
                    "INSERT INTO passaporte VALUES ('A','analise externa','2026-11-01'),('B','analise externa','2026-11-01'),"
                    "('C','analise externa','2026-11-01');"
                    "INSERT INTO livro VALUES ('A','em trabalho'),('B','excluido'),('C','unido');")
    r = ae.Retorno(lote="lote-x", vereditos=[ae.Veredito(livro_id="A", decisao="arquivar")])
    assert ae.conferir_completo(r, b) == []
    r2 = ae.Retorno(lote="lote-x", vereditos=[])
    assert ae.conferir_completo(r2, b) == ["A"]
