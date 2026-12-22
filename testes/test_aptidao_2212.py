"""A aptidão à associação (22/12/2026, auditoria): nada comparava o edital com quem se inscreve, e a aba Enquadramento estava
vazia. O gabarito são livros reais do Farol conferidos à mão; perder um edital que serve é a falha que não pode acontecer."""
import json
import sqlite3
from datetime import date
from pathlib import Path

import pytest

from eldorado.base.missao import aptidao as A
from eldorado.base.painel import enquadramento as Q

ASSOC = {"id": "x", "nome": "Associação do Jardim América", "municipio": "Goiânia", "uf": "GO"}
GABARITO = json.loads(Path("testes/dados/aptidao_gabarito.json").read_text(encoding="utf-8"))
HOJE = date.fromisoformat(GABARITO["dia"])


def _avalia(c):
    return A.avaliar(c, c["itens"], c["parecer"], c["lido"], HOJE, ASSOC)


def test_nenhum_edital_que_serve_e_descartado():
    perdidos = [(c["titulo"], r["motivos"]) for c in GABARITO["casos"] if c["serve"] and (r := _avalia(c))["classe"] == "nao_apta"]
    assert not perdidos, perdidos


def test_o_que_nao_serve_nunca_sai_como_apto_e_quase_todo_e_reconhecido():
    nao = [(c, _avalia(c)) for c in GABARITO["casos"] if not c["serve"]]
    assert not [(c["titulo"], r["motivos"]) for c, r in nao if r["classe"] in ("apta", "condicao")]
    assert sum(r["classe"] == "nao_apta" for _, r in nao) / len(nao) >= 0.88


def test_a_maioria_do_que_serve_sai_como_apta_ou_com_condicao():
    sim = [_avalia(c)["classe"] for c in GABARITO["casos"] if c["serve"]]
    assert sum(x in ("apta", "condicao", "mecanismo") for x in sim) / len(sim) >= 0.78


def test_sem_a_leitura_do_chrome_no_maximo_conferir():
    itens = {"Território": "Brasil", "Requisitos": "organizações da sociedade civil sem fins lucrativos", "Objeto": "apoio a projetos"}
    livro = {"titulo": "Edital de apoio", "uf": "BR", "abrangencia": "nacional"}
    assert A.avaliar(livro, itens, None, False, HOJE, ASSOC)["classe"] == "conferir"
    assert A.avaliar(livro, itens, "Oficial lido.", True, HOJE, ASSOC)["classe"] == "apta"


@pytest.mark.parametrize("texto,onde", [
    ("Goiânia", "aqui"), ("Estado de Goiás", "aqui"), ("Senador Canedo-GO", "vizinho"), ("Município de Belo Horizonte", "fora"),
    ("Estado do Pará", "fora"), ("projetos para jovens", ""), ("todo o território nacional", "pais"), ("estado de saúde", ""),
    ("Mato Grosso do Sul", "fora"), ("América Latina e Caribe", "pais"), ("Moçambique", "fora"), ("", ""),
])
def test_o_alcance_do_territorio(texto, onde):
    assert A.alcance(texto)[0] == onde


def test_a_condicao_aparece_e_a_frase_do_chrome_vale():
    livro = {"titulo": "Prêmio", "uf": "BR", "abrangencia": "nacional"}
    itens = {"Território": "Brasil", "Requisitos": "OSC sem fins lucrativos com 3 anos de existência e registro no CMDCA"}
    r = A.avaliar(livro, itens, "Oficial lido.", True, HOJE, ASSOC)
    assert r["classe"] == "condicao" and any("CMDCA" in c for c in r["condicoes"]) and any("3 anos" in c for c in r["condicoes"])
    r = A.avaliar(livro, itens, "Aberto. Uma associação de bairro não pode concorrer.", True, HOJE, ASSOC)
    assert r["classe"] == "nao_apta" and "não pode concorrer" in r["motivos"][-1]


def test_o_perfil_publico_nao_traz_documento_nem_situacao_interna():
    import re
    t = Path("config/associacao.toml").read_text(encoding="utf-8")
    assert not re.search(r"\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}|@", t)
    assert set(A.associacao()) == {"id", "nome", "natureza", "municipio", "uf"}


def test_o_enquadramento_junta_a_mesma_oportunidade_e_guarda_a_condicao():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE veredito (livro_id, origem, decisao, motivo)")
    base = {"orgao": None, "uf": "BR", "abrangencia": "nacional", "inscricao_fim": None, "estrela": "prata", "fase": "farol", "link_divulgacao": None}
    livros = [{**base, "id": "a", "titulo": "Edital do Instituto &amp; Parceiros", "link_oficial": "https://www.instituto.org.br/edital"},
              {**base, "id": "b", "titulo": "Instituto abre edital", "link_oficial": "https://instituto.org.br/"},
              {**base, "id": "c", "titulo": "Outro edital", "link_oficial": "https://prosas.com.br/editais/1", "uf": "MT", "abrangencia": "estadual_outro_estado"}]
    con.executemany("INSERT INTO veredito VALUES (?, 'chrome', 'valido', 'Oficial lido.')", [("a",), ("b",)])
    osc = {"Território": "Brasil", "Requisitos": "associação sem fins lucrativos"}
    r = Q.montar(con, livros, [], {"a": osc, "b": {**osc, "Requisitos": osc["Requisitos"] + " com 3 anos de existência"}}, "2026-12-22", ASSOC)
    e = r["enquadramento"][0]
    assert r["conta"] == {"apta": 1, "condicao": 1, "nao_apta": 1} and len(e["editais"]) == 1
    um = e["editais"][0]
    assert um["classe"] == "condicao" and len(um["iguais"]) == 1 and "&amp;" not in um["titulo"]
    assert e["fora_por_motivo"] == {"outro território": 1}


def test_o_painel_monta_o_enquadramento_e_a_tela_le_o_resultado():
    d = Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")
    h = Path("eldorado/base/painel/pagina/dashboard.html").read_text(encoding="utf-8")
    assert 'D["enquadramento"] = _enq["enquadramento"]' in d
    assert "oportunidades_por_classe" in h and "FAROL_AI_API_KEY" not in h.split("function desenhaEnquadramento(){")[1].split("function desenhaAssociacoes(){")[0]


def test_a_geracao_do_site_conta_o_enquadramento():
    """A execução do painel mostra a contagem e o tempo: a aba vazia, ou com erro, aparece no registro, não só na tela."""
    fonte = Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")
    assert '"enquadramento": resumo_enq' in fonte and '"::warning::" + D["enquadramento_erro"]' in fonte


def test_o_painel_compara_so_com_a_biblioteca_padrao():
    """22/12/2026: o site é gerado sem os extras de leitura; a comparação importava o leitor de documentos (price-parser) e a aba
    Enquadramento saiu vazia na produção. Aqui nenhuma biblioteca de fora pode ser importada pela comparação."""
    import subprocess
    import sys
    codigo = '''
import sys
class SoAPadrao:
    def find_spec(self, nome, path=None, target=None):
        raiz = nome.split(".")[0]
        if raiz != "eldorado" and raiz not in sys.stdlib_module_names:
            raise ModuleNotFoundError("fora da biblioteca padrao: " + nome)
sys.meta_path.insert(0, SoAPadrao())
import sqlite3
from eldorado.base.painel.enquadramento import montar
c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE veredito(id INTEGER PRIMARY KEY, livro_id, origem, decisao, motivo)")
livro = {"id": "a", "titulo": "Edital para associacoes de Goias", "orgao": "Fundo", "uf": "GO", "abrangencia": "estadual",
         "inscricao_fim": "2099-01-01", "link_oficial": "https://exemplo.org/edital", "link_divulgacao": None, "estrela": "ouro", "fase": "farol"}
r = montar(c, [livro, {**livro, "id": "b", "titulo": "Edital do municipio de Curitiba/PR", "uf": "PR"}], [], {}, "2026-12-22")
print(sum(r["conta"].values()))
'''
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.strip() == "2", r.stderr[-600:]


def test_a_ficha_do_catalogo_sem_prazo_e_caminho_e_nao_edital_aberto():
    import sqlite3

    from eldorado.base.painel.enquadramento import montar
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE veredito(id INTEGER PRIMARY KEY, livro_id, origem, decisao, motivo)")
    ids = ("captacao-065", "captacao-066", "L-1")
    c.executemany("INSERT INTO veredito(livro_id, origem, decisao, motivo) VALUES (?, 'chrome', 'validado', '')", [(i,) for i in ids])
    base = {"orgao": "Fundo", "uf": None, "abrangencia": "nacional", "link_divulgacao": None, "estrela": None, "fase": "farol", "tipo_livro": None}
    livros = [{**base, "id": i, "titulo": f"Edital de fomento para associações {i}", "link_oficial": f"https://exemplo{n}.org/edital",
               "inscricao_fim": None if i == "captacao-065" else "2099-01-01"} for n, i in enumerate(ids)]
    editais = {x["id"]: x["classe"] for x in montar(c, livros, [], {}, "2026-12-22")["enquadramento"][0]["editais"]}
    assert editais["captacao-065"] == "mecanismo" and editais["captacao-066"] != "mecanismo" and editais["L-1"] != "mecanismo"
