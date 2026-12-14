"""R26 (parecer de certificação P2, 14/12/2026): no máximo 2 tentativas do Interceptador por livro, com pelo menos 30 minutos
entre elas; depois, o livro sai da fila e o Comandante o leva ao Claude no Chrome com a lista do que buscar."""
import sqlite3

from eldorado.base.comandante import cartorio as C
from eldorado.base.missao import itens as I
from eldorado.motores.pilotos import interceptador as IN


def _base():
    b = sqlite3.connect(":memory:")
    b.executescript("""
    CREATE TABLE livro(id TEXT, situacao TEXT, link_oficial TEXT); CREATE TABLE livro_dados(livro_id TEXT, inscricao_fim TEXT, validacao TEXT);
    CREATE TABLE passaporte(livro_id TEXT, fase TEXT); CREATE TABLE uniao(livro_que_fica TEXT, livro_unido TEXT);
    CREATE TABLE certidao(livro_id TEXT, item TEXT, situacao TEXT);
    CREATE TABLE passagem(livro_id TEXT, de TEXT, para TEXT, em TEXT);
    CREATE TABLE tentativa(livro_id TEXT, fase TEXT, ferramenta TEXT, numero INTEGER, em TEXT);
    INSERT INTO livro VALUES ('L-dois','em trabalho','https://o'),('L-um','em trabalho','https://o'),('L-voltou','em trabalho','https://o');
    INSERT INTO livro_dados VALUES ('L-dois',NULL,'aprovado'),('L-um',NULL,'aprovado'),('L-voltou',NULL,'aprovado');
    INSERT INTO passaporte SELECT id,'preparacao' FROM livro;
    INSERT INTO certidao VALUES ('L-dois','Objeto','comprovado');
    -- L-dois: dois voos (a 2ª abordagem 10 minutos depois da 1ª é o MESMO voo; o voo seguinte vem horas depois)
    INSERT INTO tentativa VALUES ('L-dois','preparacao','abordagem 1',1,'2026-12-13T10:00:00+00:00'),
                                 ('L-dois','preparacao','abordagem 2',1,'2026-12-13T10:10:00+00:00'),
                                 ('L-dois','preparacao','abordagem 3',1,'2026-12-13T14:00:00+00:00'),
    -- L-um: um voo só
                                 ('L-um','preparacao','abordagem 1',1,'2026-12-13T10:00:00+00:00'),
    -- L-voltou: dois voos ANTES de o Chrome devolvê-lo; o veredito reabre a contagem
                                 ('L-voltou','preparacao','abordagem 1',1,'2026-12-10T10:00:00+00:00'),
                                 ('L-voltou','preparacao','abordagem 2',1,'2026-12-10T14:00:00+00:00'),
                                 ('L-voltou','preparacao','abordagem 3',1,'2026-12-13T10:00:00+00:00');
    INSERT INTO passagem VALUES ('L-voltou','analise externa','preparacao','2026-12-12T09:00:00+00:00');
    """)
    return b


def test_o_interceptador_tem_o_teto_de_duas_tentativas():
    b = _base()
    v = IN.voos_por_livro(b)
    assert v["L-dois"][0] == 2 and v["L-um"][0] == 1 and v["L-voltou"][0] == 1
    assert IN.no_teto(b) == {"L-dois"}
    assert (IN.TETO_VOOS, IN.INTERVALO_VOOS_MIN) == (2, 30)
    sem = sqlite3.connect(":memory:")                 # sem as tabelas: nenhum livro no teto (nunca quebra a fila)
    assert IN.no_teto(sem) == set()


def test_o_livro_no_teto_vai_ao_chrome_com_o_que_falta(monkeypatch):
    b = _base()

    class F:
        id = "L-um"
    monkeypatch.setattr("eldorado.motores.pilotos.interceptador.fila", lambda con, hoje: [F()])
    c = C.candidatos(b, "2026-12-14")
    assert c["ao_chrome_duas_tentativas"] == ["L-dois"]        # o livro no teto sai da preparação para o Chrome
    assert "L-dois" not in c["sem_o_que_buscar"]
    falta = C.o_que_falta(b, "L-dois")
    assert "Objeto" not in falta and len(falta) == len(I.DOZE) - 1


def test_a_fila_tira_o_livro_no_teto_e_espera_30_minutos():
    t = open("eldorado/motores/pilotos/interceptador.py", encoding="utf-8").read()
    corpo = t.split("def fila(")[1].split("\ndef ")[0]
    assert "if lv.id in teto:" in corpo and "continue" in corpo
    assert "key=lambda x: (x.recente," in corpo          # o tentado há menos de 30 minutos vai ao fim da fila
