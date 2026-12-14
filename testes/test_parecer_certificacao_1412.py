"""14/12/2026 — as correções do parecer de certificação (13/12/2026), com as travas.

P1a (o ano inventado): a data sem ano ganha o ano pelo próprio texto ou pela data do documento, nunca pela de hoje.
P1b (R46, uma régua só): a validação, o arquivamento e a devolução do arquivo leem o prazo do mesmo jeito; o livro não é
arquivado e devolvido pela mesma informação (1.593 livros deram 42.004 voltas entre o arquivo e o Farol em dezembro).
"""
import inspect
from datetime import date

from conftest import AGORA, ev

from eldorado.base.cartorio import auditoria as A
from eldorado.base.nucleo.eventos import ler
from eldorado.motores.leitura import normalizar as N

HOJE = date(2026, 12, 13)


def test_a_data_sem_ano_nunca_ganha_o_ano_de_hoje():
    """A notícia de 2025 com "até 27 de fevereiro", lida em dezembro de 2026, não vira prazo de 2027."""
    assert N.datas("até 27 de fevereiro") == []                                     # sem âncora e sem documento: não se inventa
    assert N.datas("até 27 de fevereiro", date(2025, 1, 10)) == [date(2025, 2, 27)]  # pela data do documento
    assert N.datas("25 de fevereiro a 25 de março de 2021", HOJE) == [date(2021, 2, 25), date(2021, 3, 25)]   # a âncora no texto
    assert N.datas("5 de março a 5 de maio de 2026", HOJE) == [date(2026, 3, 5), date(2026, 5, 5)]
    assert N.datas("15 de dezembro a 15 de janeiro de 2027") == [date(2026, 12, 15), date(2027, 1, 15)]
    assert N.datas("de 10/12/2026 até 15 de janeiro") == [date(2026, 12, 10), date(2027, 1, 15)]
    assert N.datas("de 27/04 a 29/05 de 2026") == [date(2026, 4, 27), date(2026, 5, 29)]


def test_a_referencia_e_a_data_do_documento():
    cert = {"trecho": "Publicado em 10 de janeiro de 2025. As inscrições vão até 27 de fevereiro."}
    ref = A.referencia_do_prazo(cert, None, HOJE)
    assert ref == date(2025, 1, 10)
    assert A.ler_prazo("até 27 de fevereiro", False, ref, HOJE) == ("encerrada", None, date(2025, 2, 27))
    assert A.referencia_do_prazo({"trecho": "sem data"}, "2026-07-13T10:00:00", HOJE) == date(2026, 7, 13)   # a publicação do achado
    assert A.referencia_do_prazo({"trecho": "a 23ª edição, em 2026"}, None, HOJE) == date(2026, 1, 1)       # o ano citado
    assert A.referencia_do_prazo({"trecho": "nada"}, None, HOJE) is None
    assert A.ler_prazo("até 27 de fevereiro", False, None, HOJE)[0] == "sem prazo"     # sem o ano: nem aberta, nem 2027


def test_a_leitura_do_prazo_e_uma_so():
    """R46: a validação (a ficha), o Cartório e o arquivamento usam a mesma leitura; o arquivamento e a devolução decidem
    pela mesma ficha (antes um lia o texto da certidão, o outro a ficha, e discordavam)."""
    assert "ler_prazo(" in inspect.getsource(A.auditar) and "ler_prazo(" in inspect.getsource(A.prazo)
    assert "fichas_do_prazo(" in inspect.getsource(A.arquivar_encerrados)
    assert "res)" in inspect.getsource(A.no_auditar).split("devolver_abertas_do_arquivo(")[1].split("\n")[0]
    assert A.ler_prazo("25 de fevereiro a 25 de março de 2021", False, None, HOJE)[0] == "encerrada"


def _livro(i, fase, prazo, ficha_fim):
    caminho = {"arquivo": ["certificacao", "arquivo"], "farol": ["certificacao", "farol"]}[fase]
    evs = [ev("livro.criado", id=i, missao="oportunidades", chave=f"k{i}", titulo=f"Programa de compliance público {i}", orgao="Goiás Fomento",
              uf="GO", link_oficial=f"https://www.goiasfomento.com/portaria-{i}.pdf", estrela="sem", selo_livro="sem", informacoes_validadas=0,
              situacao="em trabalho", criado_em=AGORA, atualizado_em=AGORA),
           ev("livro.passagem", livro_id=i, de=None, para="recepcao", em=AGORA, autorizado_por="regencia")]
    de = "recepcao"
    for f in caminho:
        evs.append(ev("livro.passagem", livro_id=i, de=de, para=f, em=AGORA, autorizado_por="regencia"))
        de = f
    evs.append(ev("certidao.gravada", livro_id=i, item="Prazo de inscrição", valor=prazo, trecho=prazo, pagina=1, fase="certificacao",
                  situacao="comprovado", em=AGORA))
    # a ficha velha, do ano inventado (a validação de antes desta versão): aberta até 2027
    evs.append(ev("livro.decupado", livro_id=i, validacao="aprovado", validado_em=AGORA, situacao_prazo="aberta", inscricao_fim=ficha_fim,
                  origem="confirmado", origem_motivo="teste"))
    return evs


def test_o_livro_nao_e_arquivado_e_devolvido_pela_mesma_informacao(gravador, bancos, diario, tmp_path):
    """O caso real (L-878b012644667cbf e L-ba2e11dc6e96a80f, mais de 500 voltas): "25 de fevereiro a 25 de março de 2021"
    gravado como aberta até 25/02/2027. Revalidado pela versão nova, ele fica no arquivo e o do Farol vai ao arquivo — e
    nenhum volta na mesma passagem."""
    texto = "25 de fevereiro a 25 de março de 2021"
    assert gravador.aplicar(_livro("Z", "arquivo", texto, "2027-02-25") + _livro("Y", "farol", texto, "2027-02-25")).ok
    b = bancos["biblioteca"]
    assert {"Z", "Y"} <= A.pendentes(b)                     # validados antes da versão do prazo: validados de novo
    res = list(A.auditar(b, HOJE, {"Z", "Y"}))
    assert {r.livro: r.dados["situacao_prazo"] for r in res} == {"Z": "encerrada", "Y": "encerrada"}
    assert A.devolver_abertas_do_arquivo(b, diario, res) == 0    # a leitura desta passagem vale por cima da ficha velha
    assert A.arquivar_encerrados(b, diario, HOJE, res) >= 1       # e o do Farol vai ao arquivo pela mesma leitura
    A.aplicar(res, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    fase = dict(b.execute("SELECT livro_id, fase FROM passaporte").fetchall())
    assert fase["Z"] == "arquivo" and fase["Y"] == "arquivo"
    assert A.devolver_abertas_do_arquivo(b, diario) == 0          # a ficha nova: nenhum volta na passagem seguinte
    assert b.execute("SELECT inscricao_fim FROM livro_dados WHERE livro_id = 'Z'").fetchone()[0] == "2021-03-25"
