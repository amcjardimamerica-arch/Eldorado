"""R67 (titular, 23/12/2026: «ficar apresentando apenas aquilo que é oportunidade»): o calendário e a lista de abertas apresentam
só o que serve à associação; o resto fica a um clique, com o motivo, e nenhuma conta muda."""
import json
import re
import shutil
import sqlite3
import subprocess

import pytest

from eldorado.base.painel.dados import _marcar_fora
from eldorado.base.painel.enquadramento import montar

PAGINA = "eldorado/base/painel/pagina/dashboard.html"


def _linhas():
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript("CREATE TABLE t(id, titulo, uf, abrangencia, inscricao_fim, link_oficial, orgao);"
                      "CREATE TABLE veredito(livro_id, decisao, motivo, origem);")
    con.executemany("INSERT INTO t VALUES (?, ?, ?, ?, ?, ?, ?)", [
        ("SC", "Edital de cultura de Santa Catarina", "SC", "estadual", "2027-02-01", "https://a.sc.gov.br/1", "Governo de SC"),
        ("GO", "Edital de apoio a associações de Goiás", "GO", "estadual", "2027-02-01", "https://b.go.gov.br/2", "Governo de Goiás"),
        ("NL", "Edital nacional para organizações da sociedade civil", None, "nacional", "2027-02-01", "https://c.org.br/3", "Instituto")])
    con.execute("INSERT INTO veredito VALUES ('GO', 'valido', 'aceita associação de Goiânia', 'chrome')")
    return con, con.execute("SELECT * FROM t").fetchall()


@pytest.fixture()
def enq():
    con, linhas = _linhas()
    certs = {"GO": {"Requisitos": "associações sem fins lucrativos", "Território": "Goiás"}}
    return montar(con, linhas, [], certs, "2026-12-23")


def test_o_que_nao_serve_leva_o_motivo_e_as_contas_nao_mudam(enq):
    itens = [{"id": i} for i in ("SC", "GO", "NL")]
    fluxo = {"calendario": itens, "itens_por_uf": {"SC": itens[:1], "GO": itens[1:]}, "parametro": {"abertas": 3}}
    assert _marcar_fora(fluxo, enq["fora"]) == 1
    assert "SC" in fluxo["itens_por_uf"]["SC"][0]["fora"]                      # o motivo diz de onde é
    assert "fora" not in itens[1]
    assert fluxo["parametro"]["abertas"] == 3 and len(fluxo["calendario"]) == 3   # R46: nada sai do dado nem da conta


def test_o_que_falta_conferir_continua_a_vista(enq):
    assert "NL" not in enq["fora"] and enq["conta"]["nao_apta"] == len(enq["fora"]) == 1
    fluxo = {"calendario": [{"id": "NL"}, {"id": "SC"}]}
    assert _marcar_fora(fluxo, {}) == 0 and not any("fora" in x for x in fluxo["calendario"])     # sem o Enquadramento, tudo aparece


def test_a_tela_esconde_so_o_que_nao_serve_e_mostra_no_botao():
    s = open(PAGINA, encoding="utf-8").read()
    assert len(re.findall(r"semFora\((?:DOMES|_noMes|\[\.\.\._L\])\)", s)) == 3         # o calendário, o da página inicial e a lista
    assert len(re.findall(r"botaoFora\((?:DOMES|_noMes|_L)\)", s)) == 3
    if not shutil.which("node"):
        return
    ini = s.index("window.verFora=(")
    js = ("const guarda={},window=globalThis;globalThis.localStorage={getItem:k=>guarda[k]??null,setItem:(k,v)=>{guarda[k]=v}};"
          "let avisos=0;globalThis.Event=class{};globalThis.document={dispatchEvent:()=>avisos++};\n" + s[ini:s.index("(function(){", ini)] +
          "\nconst L=[{id:1},{id:2,fora:'vale só para SC'}],r=[semFora(L).length,botaoFora(L)];trocaFora();"
          "r.push(semFora(L).length,botaoFora(L),avisos,botaoFora([{id:1}]));console.log(JSON.stringify(r))")
    antes, b1, depois, b2, avisos, nada = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert (antes, depois, avisos, nada) == (1, 2, 1, "") and "Ver também o que não serve à associação (1)" in b1 and "Esconder" in b2
