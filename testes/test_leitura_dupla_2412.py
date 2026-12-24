"""24/12/2026 (titular: «Ligar em observação»): a leitura dupla (o código e a IA local) dos editais que aguardam o Claude. As
travas: ela só anota, nenhuma decisão do sistema a lê, e a comparação segue as regras medidas nos 39 editais."""
import importlib.util
import json
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

_spec = importlib.util.spec_from_file_location("leitura_dupla_teste", Path("estudos/leitura_dupla.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

AGORA = datetime(2026, 12, 24, 16, 0, tzinfo=timezone.utc)
PG = ["EDITAL DE CHAMAMENTO PÚBLICO Nº 10/2026. A Secretaria de Estado da Cultura de Goiás torna público o edital. "
      "Poderão participar organizações da sociedade civil, sem fins lucrativos, sediadas no Estado de Goiás, com no mínimo 2 (dois) anos de existência. "
      "As inscrições estarão abertas de 05/01/2027 até o dia 29/01/2027, pela internet. Contato: fulano@exemplo.gov.br"]


def _ia(prazo="29/01/2027", **k):
    base = {"trecho_quem": "Poderão participar organizações da sociedade civil, sem fins lucrativos", "associacao_pode": "sim", "trecho_lugar": "sediadas no Estado de Goiás",
            "alcance": "estados", "lugares": ["Goiás"], "trecho_anos": "", "anos_minimos": 2, "registros": []}
    return {"prazo": {"trecho": "As inscrições estarão abertas de 05/01/2027 até o dia 29/01/2027", "ultimo_dia": prazo}, "participacao": {**base, **k}}


def test_a_comparacao_so_chama_de_acordo_o_que_a_medida_chamou():
    s = {"decisao": "pode", "prazo": "2027-01-29", "anos": 2}
    assert L.comparar(s, dict(s)) == {"resultado": "concordam", "divergencias": []}
    assert L.comparar(s, {**s, "prazo": "2027-01-30"})["divergencias"] == ["prazo"]
    assert L.comparar(s, {**s, "anos": 0})["divergencias"] == ["tempo mínimo"]
    assert L.comparar(s, {**s, "decisao": "fora"})["resultado"] == "discordam"
    assert L.comparar({**s, "prazo": ""}, {**s, "prazo": ""})["resultado"] == "sem prazo"          # ninguém achou: não é acordo
    v = {**s, "encerrado": True}
    assert L.comparar(v, {**v, "prazo": "2026-12-01"})["resultado"] == "concordam"                  # as duas datas já passaram
    assert L.comparar(v, {**s, "prazo": "2027-02-01"})["divergencias"] == ["prazo"]
    fora = {"decisao": "fora", "prazo": "", "anos": 0}
    assert L.comparar(fora, {**fora, "prazo": "2027-01-29"})["resultado"] == "concordam"


def test_a_resposta_da_ia_vira_decisao():
    x = _ia()
    assert L.resposta_da_ia(x["prazo"], x["participacao"])["decisao"] == "pode"
    y = _ia(alcance="municípios", lugares=["Catalão"])["participacao"]
    assert L.resposta_da_ia(x["prazo"], y) | {"registros": []} == {"decisao": "fora", "motivo": "outro lugar: Catalão", "prazo": "2027-01-29", "anos": 2, "registros": []}
    assert L.resposta_da_ia({"ultimo_dia": "fluxo contínuo"}, _ia(associacao_pode="não")["participacao"])["motivo"] == "não aceita associação"
    mundo = _ia(alcance="estados", lugares=["Brasil", "Bolívia"])["participacao"]
    assert L.resposta_da_ia(x["prazo"], mundo)["decisao"] == "pode"                                 # a lista de países com o Brasil não é «outro lugar»
    assert L.dia("31/02/2027") == "" and L.dia("não informa") == "" and L.dia("fluxo contínuo") == "continuo"


def test_a_leitura_guarda_a_prova_e_nao_o_texto_nem_dado_pessoal():
    ditos = _ia(trecho_anos="frase que o edital não tem de jeito nenhum")
    x = L.ler_um({"livro_id": "L-1", "titulo": "Edital", "enderecos": ["https://x.go.gov.br/e.pdf"]}, lambda tema, texto: ditos[tema], AGORA,
                 abrir=lambda lv: ("https://x.go.gov.br/e.pdf", PG, "abc"))
    assert x["sistema"]["prazo"] == x["ia"]["prazo"] == "2027-01-29" and x["sistema"]["decisao"] == "pode", x
    p = x["ia"]["provas"]
    assert p["prazo.trecho"]["existe"] and not p["participacao.trecho_anos"]["existe"]
    texto = json.dumps(x, ensure_ascii=False)
    assert "torna público" not in texto and "fulano@" not in texto                                 # R35: o texto do site não fica
    assert L.sem_dado_pessoal("CPF 111.222.333-44, tel. (62) 99999-1234, a@b.com") == "CPF [CPF], tel. [telefone], [e-mail]"
    sem = L.ler_um({"livro_id": "L-2", "titulo": "E", "enderecos": []}, lambda *a: {}, AGORA, abrir=lambda lv: None)
    assert "não abriu" in sem["erro"]


def test_a_fila_e_a_do_claude_e_o_lido_nao_volta(tmp_path):
    lotes, pasta = tmp_path / "lotes", tmp_path / "saida"
    lotes.mkdir()
    lv = {"titulo": "t", "link_oficial": "https://a.gov.br/e.pdf", "link_divulgacao": None, "prazo": "aberta"}
    (lotes / "lote-2026-12-24.json").write_text(json.dumps({"livros": [{**lv, "livro_id": "L-1", "prazo": "sem prazo"}, {**lv, "livro_id": "L-2"},
                                                                        {**lv, "livro_id": "L-3", "link_oficial": None}, {**lv, "livro_id": "../fora"}]}))
    (lotes / "lote-2026-12-24-parte-1.json").write_text('{"livros": []}')
    assert [x["livro_id"] for x in L.montar_fila(lotes, None, AGORA, pasta)] == ["L-2", "L-1"]      # as abertas primeiro; sem endereço, não há o que ler
    L.gravar({"livro_id": "L-2", "em": AGORA.isoformat(), "resultado": "concordam"}, pasta)
    L.gravar({"livro_id": "L-1", "em": AGORA.isoformat(), "erro": "o documento não abriu"}, pasta)
    assert L.montar_fila(lotes, None, AGORA, pasta) == []
    assert [x["livro_id"] for x in L.montar_fila(lotes, None, AGORA + timedelta(days=4), pasta)] == ["L-1"]
    for _ in range(2):
        L.gravar({"livro_id": "L-1", "em": AGORA.isoformat(), "erro": "o documento não abriu"}, pasta)
    assert L.montar_fila(lotes, None, AGORA + timedelta(days=9), pasta) == []                       # três vezes e não insiste


def _bib():
    b = sqlite3.connect(":memory:")
    b.row_factory = sqlite3.Row
    b.executescript("""CREATE TABLE livro(id, titulo, orgao, situacao); CREATE TABLE livro_dados(livro_id, inscricao_fim, situacao_prazo);
        CREATE TABLE passaporte(livro_id, fase); CREATE TABLE veredito(livro_id, origem, decisao, em);
        INSERT INTO livro VALUES ('L-1','Um','A','ativo'),('L-2','Dois','B','ativo'),('L-3','Três','C','ativo'),('L-4','Quatro','D','ativo');
        INSERT INTO livro_dados VALUES ('L-1','2027-01-29','aberta'),('L-2','2027-02-10','aberta'),('L-3',NULL,'sem prazo'),('L-4',NULL,'sem prazo');
        INSERT INTO passaporte VALUES ('L-1','analise externa'),('L-2','farol'),('L-3','analise externa'),('L-4','analise externa');
        INSERT INTO veredito VALUES ('L-2','chrome','valido','2026-12-25T10:00:00+00:00');""")
    return b


def test_o_painel_mostra_a_divergencia_e_quem_acertou_sem_mudar_a_biblioteca(tmp_path):
    from eldorado.base.painel.cartorio import leitura_dupla
    s, i = {"decisao": "pode", "motivo": "", "prazo": "2027-02-10", "anos": 0}, {"decisao": "pode", "motivo": "", "prazo": "2027-02-01", "anos": 0, "registros": [], "provas": {}}
    for n, x in (("L-1", {"resultado": "concordam", "sistema": s, "ia": i}), ("L-2", {"resultado": "discordam", "divergencias": ["prazo"], "sistema": s, "ia": i}),
                 ("L-4", {"erro": "o documento não abriu"})):
        L.gravar({"livro_id": n, "titulo": n, "em": AGORA.isoformat(), **x}, tmp_path)
    b = _bib()
    antes = list(b.iterdump())
    d = leitura_dupla(b, tmp_path, {}, "agora")
    assert list(b.iterdump()) == antes
    assert d["totais"] == {"lidos": 2, "concordam": 1, "discordam": 1, "sem_prazo": 0, "nao_abriram": 1, "aguardam_a_leitura_dupla": 1, "na_divulgacao": 0}
    assert d["itens"][0]["id"] == "L-2" and d["itens"][0]["claude"]["sistema_acertou"] and not d["itens"][0]["claude"]["ia_acertou"]
    assert d["conferidos_pelo_claude"] == {"conferidos": 1, "sistema": 1, "ia": 0, "acordos": 0, "acordos_certos": 0} and d["itens"][1]["claude"] is None
    assert leitura_dupla(b, tmp_path, {}, "agora", lambda u: True)["totais"]["na_divulgacao"] == 2
    assert leitura_dupla(b, tmp_path / "nada", {}, "agora")["totais"]["lidos"] == 0


def test_trava_a_leitura_dupla_nao_decide_nada():
    """Só o painel a lê, e só para mostrar; ela não grava banco, evento nem veredito, e não entra no ciclo permanente."""
    quem = [p.as_posix() for p in Path("eldorado").rglob("*.py") if "leitura_dupla" in p.read_text(encoding="utf-8")]
    assert sorted(quem) == ["eldorado/base/painel/cartorio.py", "eldorado/base/painel/dados.py"], quem
    dados = Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")
    assert re.findall(r'.*leitura_dupla\.json.*', dados) and dados.index("leitura_dupla(sis.bib") > dados.index("_enquadrar(sis.bib")   # depois das decisões
    assert all("leitura_dupla" not in p.read_text(encoding="utf-8") for p in Path("workflows").glob("*.toml"))
    assert "leitura_dupla" not in Path("eldorado/base/painel/pagina/farol.js").read_text(encoding="utf-8")
    fonte = Path("estudos/leitura_dupla.py").read_text(encoding="utf-8")
    assert "mode=ro" in fonte and "emitir(" not in fonte and "INSERT" not in fonte and "vereditos" not in fonte
    fluxo = Path(".github/workflows/leitura-dupla.yml").read_text(encoding="utf-8")
    assert "cache/save" not in fluxo and "git add estudos/leitura_dupla\n" in fluxo and fluxo.count("git add") == 1
    pagina = Path("eldorado/base/painel/pagina/dashboard.html").read_text(encoding="utf-8")
    assert "Nada é liberado nem descartado por esta leitura" in pagina and 'fetch("dados/leitura_dupla.json' in pagina


def test_o_enquadramento_e_o_mesmo_com_e_sem_a_leitura_dupla(tmp_path):
    from eldorado.base.painel import enquadramento as E
    from eldorado.base.painel.cartorio import leitura_dupla
    b = _bib()
    b.executescript("ALTER TABLE veredito ADD COLUMN motivo TEXT; ALTER TABLE livro ADD COLUMN link_oficial;")
    r = [{"id": x, "titulo": "Edital de cultura", "link_oficial": "https://goias.gov.br/" + x, "link_divulgacao": None, "orgao": "SECULT", "inscricao_fim": "2027-02-10",
          "uf": "GO", "abrangencia": None, "esfera": "Estadual", "area_d": None, "estrela": "", "fase": "", "tipo_livro": ""} for x in ("L-1", "L-2")]
    c = {x: {"Requisitos": "organizações da sociedade civil sem fins lucrativos", "Território": "Estado de Goiás"} for x in ("L-1", "L-2")}
    antes = E.montar(b, r, [], c, "2026-12-24")
    x = {"decisao": "fora", "motivo": "outro lugar", "prazo": "", "anos": 0}
    L.gravar({"livro_id": "L-1", "em": AGORA.isoformat(), "resultado": "concordam", "sistema": x, "ia": x}, tmp_path)
    leitura_dupla(b, tmp_path, antes["fora"], "agora")
    assert E.montar(b, r, [], c, "2026-12-24") == antes
    assert next(e for e in antes["enquadramento"][0]["editais"] if e["id"] == "L-1")["classe"] == "conferir"       # sem o Claude, nunca «apta»


def test_a_leitura_do_sistema_e_so_do_sistema():
    x = L.leitura_do_sistema(PG, {"titulo": "Edital", "documento": "https://x.go.gov.br/e.pdf"}, date(2026, 12, 24))
    assert x["prazo"] == "2027-01-29" and x["anos"] == 2 and not x["encerrado"]
    y = L.leitura_do_sistema(PG, {"titulo": "Edital", "documento": "https://x.go.gov.br/e.pdf"}, date(2027, 2, 20))
    assert y["encerrado"] and y["decisao"] == "pode", y                                             # vencido não é «não é para a associação»
