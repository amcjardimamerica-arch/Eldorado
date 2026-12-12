"""R36 (titular, 02/11/2026): a leitura sem livro investigada sem êxito é liberada pelo sistema; o sinal vai ao Chrome."""
import sqlite3
from pathlib import Path

from eldorado.base.cartorio import manutencao_expurgo as m


def test_o_sinal_vai_ao_chrome_e_o_invalidado_sai():
    assert m.destino("https://captadores.org.br/editais/zurich-abre-edital-nacional", None, set(), set()) == "chrome"
    assert m.destino("https://x.org/pagina-qualquer-2026", None, set(), set()) == "chrome"
    assert m.destino("https://y.org/doc", "interceptador · documento na mão", set(), set()) == "chrome"
    assert m.destino("https://senadorcanedo.go.gov.br/sistema-de-escrita-fiscal", None, set(), set()) == "descartar"
    assert m.destino("https://www.fundobrasil.org.br/edital/edital-anual-2017", None, set(), set()) == "descartar"
    assert m.destino("https://gazeta.com.br/tag/edital", None, set(), set()) == "descartar"
    assert m.destino("https://mapa.cultura.gov.br/oportunidade/11685/#info", None, set(), {"L-1"}) == "vincular"
    assert m.destino("https://a.org/edital-x", None, set(), {"L-1", "L-2"}) == "chrome"   # ambíguo: não vincula


def test_a_manutencao_esta_na_passagem():
    t = Path("workflows/passagem.toml").read_text(encoding="utf-8")
    assert 'tipo = "eldorado.base.cartorio.manutencao_expurgo:no_manutencao_expurgo"' in t


class _Diario:
    def __init__(self):
        self.ev = []

    def emitir(self, tipo, modulo, dados):
        self.ev.append((tipo, dados))


def test_nenhum_livro_e_tocado(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    b = sqlite3.connect(":memory:")
    b.executescript("""
    CREATE TABLE livro(id TEXT, link_oficial TEXT, link_divulgacao TEXT, situacao TEXT);
    CREATE TABLE achado(id TEXT, motor TEXT, encontrado_em TEXT, decisao TEXT, motivo TEXT, link_oficial TEXT,
                        link_divulgacao TEXT, livro_id TEXT, documento_id INTEGER);
    CREATE TABLE certidao(documento_id INTEGER);
    CREATE TABLE documento(id INTEGER, url TEXT, leitor TEXT, sha256 TEXT, obtido_em TEXT);
    INSERT INTO livro VALUES ('L-1','https://o.gov.br/edital-um-dois.pdf',NULL,'em trabalho');
    INSERT INTO achado VALUES ('a1','dou','2026-01-01','barrado','extrato',NULL,'https://dou/x',NULL,NULL);
    INSERT INTO achado VALUES ('a2','dou','2026-01-01','barrado','x',NULL,'https://dou/y','L-1',NULL);
    INSERT INTO achado VALUES ('a3','dou','2026-01-01','aceito','x',NULL,'https://dou/z',NULL,NULL);
    INSERT INTO documento VALUES (1,'https://o.gov.br/edital-um-dois.pdf','pdf','s1','2026-01-01');
    INSERT INTO documento VALUES (2,'https://p.go.gov.br/sistema-fiscal-atualizado','html','s2','2026-01-01');
    INSERT INTO documento VALUES (3,'https://q.org/chamada-publica-cultura','html','s3','2026-01-01');
    """)
    d = _Diario()
    r = m.executar(b, None, d, tmp_path / "expurgo")
    saiu_achado = [x["id"] for t, x in d.ev if t == "achado.descartado"]
    saiu_doc = [x["documento_id"] for t, x in d.ev if t == "documento.descartado"]
    assert saiu_achado == ["a1"] and saiu_doc == [2] and r["documentos_ao_chrome"] == 1
    assert not any(t.startswith("livro.") for t, _ in d.ev)


def test_o_lote_de_documentos_nao_muda_depois_de_criado(tmp_path):
    """08/11/2026: o veredito de 05/11 cobriu os 158 grupos que o Chrome leu; o mesmo arquivo recebeu mais 14 grupos depois
    e a R41 o recusou para sempre. O lote é imutável: o documento novo vai para a parte seguinte do dia."""
    import json as _json

    from eldorado.base.cartorio.manutencao_expurgo import _lote_chrome
    a = _lote_chrome(tmp_path, [{"id": 1, "url": "https://a.gov.br/edital.pdf", "grupo": "a.gov.br/edital"}])
    antes = a.read_text(encoding="utf-8")
    b = _lote_chrome(tmp_path, [{"id": 2, "url": "https://b.gov.br/edital.pdf", "grupo": "b.gov.br/edital"}])
    assert a != b and a.read_text(encoding="utf-8") == antes
    assert b.stem.endswith("-auto-2") and [g["chave"] for g in _json.loads(b.read_text(encoding="utf-8"))["grupos"]] == ["b.gov.br/edital"]


def test_o_ciclo_em_andamento_traz_e_registra_os_vereditos_do_expurgo(tmp_path, monkeypatch):
    """11/12/2026: o veredito do expurgo enviado depois da partida do ciclo entra na passagem seguinte (não só no religamento),
    e o importado ganha a hora da importação (para a gravação levá-lo a importados/ no repositório)."""

    from eldorado.base.cartorio import analise_externa as ae

    pasta = tmp_path / "verificacao" / "expurgo"
    chamadas = []
    monkeypatch.setattr(ae, "trazer_vereditos_novos", lambda p: chamadas.append(Path(p)) or [])
    dados = tmp_path / "dados"
    dados.mkdir()
    sqlite3.connect(dados / "biblioteca.db").close()
    monkeypatch.setattr(m, "executar", lambda bib, cer, diario, p, **kw: {"pasta": str(p), **kw})
    monkeypatch.setenv("ELDORADO_INICIO_JOB", "1")

    class _Ctx:
        diario = _Diario()

    m.no_manutencao_expurgo([], {"dados": str(dados), "pasta": str(pasta)}, _Ctx())
    assert chamadas == [pasta]
    monkeypatch.delenv("ELDORADO_INICIO_JOB")
    m.no_manutencao_expurgo([], {"dados": str(dados), "pasta": str(pasta)}, _Ctx())
    assert chamadas == [pasta]          # fora do ciclo (as travas), não busca no repositório
    t = Path("eldorado/base/cartorio/manutencao_expurgo.py").read_text(encoding="utf-8")
    assert 'os.utime(entrada / "importados" / arq.name)' in t and 'assinar_se_repetido(entrada / "importados", arq)' in t
    g = Path("scripts/gravar.sh").read_text(encoding="utf-8")
    assert 'git ls-files "verificacao/expurgo/vereditos/*.json"' in g


def test_o_veredito_so_tira_o_documento_que_ainda_tem_o_mesmo_endereco(tmp_path):
    """11/12/2026 (N-02): o número do documento só vale num banco. O lote guarda o número e o endereço; se o número passou a
    apontar para outro endereço, o veredito não toca nele. O evento leva a assinatura, para o banco achar o documento certo."""
    import json as _json
    pasta = tmp_path / "expurgo"
    pasta.mkdir()
    (pasta / "lote-chrome-documentos-2026-12-11-auto.json").write_text(_json.dumps({"grupos": [
        {"grupo": "G-1", "documentos": [{"documento_id": 1, "url": "https://a.org/edital-velho.pdf"}]},
        {"grupo": "G-2", "documentos": [{"documento_id": 2, "url": "https://b.org/chamada-encerrada"}]}]}), encoding="utf-8")
    b = sqlite3.connect(":memory:")
    b.executescript("""
    CREATE TABLE livro(id TEXT, situacao TEXT);
    CREATE TABLE uniao(livro_que_fica TEXT, livro_unido TEXT);
    CREATE TABLE documento(id INTEGER, url TEXT, sha256 TEXT);
    INSERT INTO documento VALUES (1,'https://a.org/edital-velho.pdf','s1');
    INSERT INTO documento VALUES (2,'https://outro.gov.br/documento-de-hoje','s2');
    """)
    d = _Diario()
    m.importar_veredito({"lote": "lote-chrome-documentos-2026-12-11-auto", "vereditos": [
        {"grupo": "G-1", "decisao": "descartar", "motivo": "encerrado"},
        {"grupo": "G-2", "decisao": "descartar", "motivo": "encerrado"}]}, b, pasta, d)
    saiu = [x for t, x in d.ev if t == "documento.descartado"]
    assert saiu == [{"documento_id": 1, "documento_sha256": "s1"}]


def test_a_passagem_de_teste_nao_consome_os_vereditos_de_verdade(tmp_path, monkeypatch):
    """12/12/2026: as travas rodam a passagem com um banco de teste e a pasta verificacao/expurgo de verdade; a importação
    acontecia no banco descartável e os vereditos iam para importados/ antes de o ciclo começar (661 lotes nunca aplicados).
    A caixa de entrada só é importada pelo banco da mesma raiz."""
    import json as _json
    raiz = tmp_path / "repo"
    entrada = raiz / "verificacao" / "expurgo" / "vereditos"
    entrada.mkdir(parents=True)
    (entrada / "veredito-x.json").write_text(_json.dumps({"lote": "x", "vereditos": []}), encoding="utf-8")
    for d in (raiz / "dados", tmp_path / "teste" / "dados"):
        d.mkdir(parents=True)
        sqlite3.connect(d / "biblioteca.db").close()
    feitos = []
    monkeypatch.setattr(m, "executar", lambda bib, cer, diario, p, importar=True: feitos.append(importar) or {})

    class _Ctx:
        diario = _Diario()

    pasta = str(raiz / "verificacao" / "expurgo")
    m.no_manutencao_expurgo([], {"dados": str(tmp_path / "teste" / "dados"), "pasta": pasta}, _Ctx())
    m.no_manutencao_expurgo([], {"dados": str(raiz / "dados"), "pasta": pasta}, _Ctx())
    assert feitos == [False, True]
    b = sqlite3.connect(":memory:")
    b.executescript("CREATE TABLE livro(id TEXT, link_oficial TEXT, link_divulgacao TEXT, situacao TEXT);"
                    "CREATE TABLE achado(id TEXT, motor TEXT, encontrado_em TEXT, decisao TEXT, motivo TEXT, link_oficial TEXT,"
                    " link_divulgacao TEXT, livro_id TEXT, documento_id INTEGER); CREATE TABLE certidao(documento_id INTEGER);"
                    "CREATE TABLE documento(id INTEGER, url TEXT, leitor TEXT, sha256 TEXT, obtido_em TEXT);")
    monkeypatch.undo()
    m.executar(b, None, _Diario(), Path(pasta), importar=False)
    assert (entrada / "veredito-x.json").exists()
