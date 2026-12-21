"""21/12/2026 (R10): o ouro é a prata (prazo e origem confirmada no site oficial) com os 12 itens. O livro com os 12 itens
lidos em página que não é o edital (etiqueta, notícia portuguesa, propaganda de agregador) e sem a origem confirmada não vai
ao Farol como ouro: vai ao Claude no Chrome confirmar o edital oficial."""
from eldorado.base.cartorio import auditoria as A
from eldorado.base.cartorio import cartorio as C
from eldorado.base.comandante import cartorio as CC
from eldorado.base.missao import itens as I


def test_ouro_exige_a_origem_confirmada():
    certs = {k: {"situacao": "comprovado", "valor": "x" * 10, "trecho": "x" * 10} for k in I.DOZE}
    certs["Prazo de inscrição"] = {"situacao": "comprovado", "valor": "até 30 de janeiro de 2027", "trecho": "até 30 de janeiro de 2027"}
    assert I.nivel(certs, origem_confirmada=False) == "bronze"
    assert I.nivel(certs, origem_confirmada=True) == "ouro"


def test_o_cartorio_so_leva_ao_farol_o_ouro():
    import inspect
    fonte = inspect.getsource(C.Cartorio)
    assert 'not faltam and estrela == "ouro"' in fonte
    assert C.SEM_ORIGEM in fonte or "SEM_ORIGEM" in fonte
    import sqlite3
    b = sqlite3.connect(":memory:")
    b.executescript("CREATE TABLE livro_dados(livro_id TEXT, origem TEXT); INSERT INTO livro_dados VALUES ('A','confirmado'),('B','candidato'),('C',NULL);")
    assert CC.sem_origem_confirmada(b, ["A", "B", "C", "D"]) == {"B", "C"}


def test_propaganda_do_agregador_nao_vira_certidao():
    for v in ("antes do prazo. Os editais abertos estão na lista pública, sem cadastro",
              "o este do Finep em centenas de órgãos e financiadores e te avisa antes do prazo"):
        assert A.conferir_certidao("Objeto", v)
    assert A.conferir_certidao("Objeto", "apoio a projetos de organizações da sociedade civil") is None
