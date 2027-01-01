"""23/12/2026 (correção automática, R26: pelo menos 30 minutos entre as tentativas): o Interceptador voava no mesmo livro
esgotado a cada 15 segundos (29 das 30 últimas missões de 23/12 no livro "Arquivo Documentos - FASE", todas sem item).
Duas causas: a fase guardada na memória da vaga envelhecia (o livro que a validação devolvia à preparação seguia «na análise
externa» para a vaga, e a passagem ao Chrome era recusada em silêncio), e a fila lida da Biblioteca só mostrava a saída do
livro minutos depois, enquanto as vagas o voavam de novo."""
import sqlite3
from types import SimpleNamespace

from eldorado.base.cerebro import pilotos_permanentes as PP
from eldorado.base.cerebro.encaminhamento import Encaminhamento


class _Diario:
    def __init__(self):
        self.eventos = []

    def emitir(self, tipo, modulo, dados):
        self.eventos.append((tipo, dados))


def _base():
    b = sqlite3.connect(":memory:")
    b.executescript("""
    CREATE TABLE passaporte(livro_id TEXT, fase TEXT); CREATE TABLE tentativa(livro_id TEXT, fase TEXT, ferramenta TEXT, numero INTEGER, em TEXT);
    CREATE TABLE achado(livro_id TEXT, motor TEXT);
    INSERT INTO passaporte VALUES ('L-fase','preparacao');
    """)
    return b


def test_o_livro_esgotado_vai_ao_chrome_mesmo_com_a_fase_velha_na_memoria_da_vaga():
    b, d = _base(), _Diario()
    voar = lambda lv, ate, preferencia=None: {"achados": [], "esgotado": True, "adiado": False, "plano": []}  # noqa: E731
    enc = Encaminhamento(b, d, SimpleNamespace(ids=lambda: []), SimpleNamespace(voar=voar))
    enc.passaporte._fase["L-fase"] = "analise externa"     # a vaga já o mandara ao Chrome; a validação o devolveu à preparação
    lv = SimpleNamespace(id="L-fase", titulo="Arquivo", link_oficial="https://o", link_divulgacao=None, estrela="sem",
                         faltam=["Resultado"], tentadas=set(range(1, 13)), balcao="sem estrela")
    quem, _ = enc.encaminhar(lv, None)
    assert quem == "analise externa"
    passagens = [x for t, x in d.eventos if t == "livro.passagem"]
    assert passagens and passagens[-1]["de"] == "preparacao" and passagens[-1]["para"] == "analise externa"


def test_o_livro_decidido_durante_o_voo_nao_volta_a_fila():
    """01/01/2027: a leitura do Claude arquivou o livro enquanto a vaga voava nele; ao esgotar, a vaga o tirava do arquivo e o punha de novo na fila."""
    b, d = _base(), _Diario()
    b.execute("UPDATE passaporte SET fase = 'arquivo' WHERE livro_id = 'L-fase'")
    voar = lambda lv, ate, preferencia=None: {"achados": [], "esgotado": True, "adiado": False, "plano": []}  # noqa: E731
    enc = Encaminhamento(b, d, SimpleNamespace(ids=lambda: []), SimpleNamespace(voar=voar))
    lv = SimpleNamespace(id="L-fase", titulo="Arquivo", link_oficial="https://o", link_divulgacao=None, estrela="sem",
                         faltam=["Resultado"], tentadas=set(range(1, 13)), balcao="sem estrela")
    quem, _ = enc.encaminhar(lv, None)
    assert quem == "decidido durante o voo (arquivo)"
    assert [t for t, _ in d.eventos if t == "livro.passagem"] == []


def test_o_livro_enviado_ao_chrome_nao_volta_a_voar_por_30_minutos():
    PP.ENVIADOS_AO_CHROME.clear()
    PP._marcar_enviado("L-fase", 1000.0)
    assert "L-fase" in PP._aguardando_chrome(1000.0 + 29 * 60)
    assert "L-fase" not in PP._aguardando_chrome(1000.0 + 30 * 60)
    corpo = open("eldorado/base/cerebro/pilotos_permanentes.py", encoding="utf-8").read().split("def voar_interceptador(")[1].split("\ndef ")[0]
    assert corpo.count("_aguardando_chrome()") == 2         # a volta e o reabastecimento deixam de fora os enviados ao Chrome
    voo = open("eldorado/base/cerebro/pilotos_permanentes.py", encoding="utf-8").read().split("def _voo_interceptador(")[1].split("\ndef ")[0]
    assert '_quem == "analise externa"' in voo and "_marcar_enviado(lv_id)" in voo
