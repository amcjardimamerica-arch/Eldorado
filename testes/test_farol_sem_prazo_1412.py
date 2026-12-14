"""14/12/2026 (R37 — o arquivo é só para as encerradas): o livro do Farol que fica SEM prazo (a data sem o ano e sem a data
do documento, depois do P1 do parecer) não espera a edição seguinte no arquivo: vai ao Claude no Chrome confirmar o prazo
no edital oficial. O encerrado continua no arquivo."""
from datetime import date

from conftest import AGORA, ev

from eldorado.base.cartorio import auditoria as A
from eldorado.base.nucleo.eventos import ler

HOJE = date(2026, 12, 14)


def _no_farol(i, prazo, sit="aberta", fim="2027-12-15"):
    evs = [ev("livro.criado", id=i, missao="oportunidades", chave=f"k{i}", titulo=f"Chamada de propostas regional {i}", orgao="Goiás Fomento",
              uf="GO", link_oficial=f"https://www.goiasfomento.com/chamada-{i}.pdf", estrela="sem", selo_livro="sem", informacoes_validadas=0,
              situacao="em trabalho", criado_em=AGORA, atualizado_em=AGORA),
           ev("livro.passagem", livro_id=i, de=None, para="recepcao", em=AGORA, autorizado_por="regencia"),
           ev("livro.passagem", livro_id=i, de="recepcao", para="certificacao", em=AGORA, autorizado_por="regencia"),
           ev("livro.passagem", livro_id=i, de="certificacao", para="farol", em=AGORA, autorizado_por="regencia"),
           ev("certidao.gravada", livro_id=i, item="Prazo de inscrição", valor=prazo, trecho=prazo, pagina=1, fase="certificacao",
              situacao="comprovado", em=AGORA),
           ev("livro.decupado", livro_id=i, validacao="aprovado", validado_em=AGORA, situacao_prazo=sit, inscricao_fim=fim,
              origem="confirmado", origem_motivo="teste")]
    return evs


def _fases(b):
    return dict(b.execute("SELECT livro_id, fase FROM passaporte").fetchall())


def test_o_farol_sem_prazo_vai_ao_chrome_e_o_encerrado_fica_no_arquivo(gravador, bancos, diario, tmp_path):
    assert gravador.aplicar(_no_farol("S", "até 15 de dezembro") + _no_farol("E", "25 de fevereiro a 25 de março de 2021")).ok
    b = bancos["biblioteca"]
    res = list(A.auditar(b, HOJE, {"S", "E"}))
    assert {r.livro: r.dados["situacao_prazo"] for r in res} == {"S": "sem prazo", "E": "encerrada"}
    A.aplicar(res, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    A.farol_so_com_prazo_aberto(b, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    fase = _fases(b)
    assert fase["S"] == "analise externa", "o livro sem prazo não fica no arquivo: vai ao Chrome confirmar o prazo"
    assert fase["E"] == "arquivo", "o encerrado fica no arquivo"
    motivo = b.execute("SELECT motivo FROM passagem WHERE livro_id = 'S' ORDER BY id DESC LIMIT 1").fetchone()[0]
    assert motivo == A.AO_CHROME_SEM_PRAZO


def test_o_que_ja_saiu_do_farol_sem_prazo_e_levado_ao_chrome(gravador, bancos, diario, tmp_path):
    """O reparo dos que saíram do Farol antes desta versão (28 livros em 14/12/2026): só os desse motivo e sem prazo."""
    evs = _no_farol("V", "até 15 de dezembro", sit="sem prazo", fim=None)
    evs.append(ev("livro.passagem", livro_id="V", de="farol", para="arquivo", em=AGORA, autorizado_por="regencia", motivo=A.SEM_PRAZO_ABERTO))
    evs += _no_farol("F", "até 10 de março de 2026", sit="encerrada", fim="2026-03-10")
    evs.append(ev("livro.passagem", livro_id="F", de="farol", para="arquivo", em=AGORA, autorizado_por="regencia", motivo=A.SEM_PRAZO_ABERTO))
    evs += _no_farol("O", "até 15 de dezembro", sit="sem prazo", fim=None)
    evs.append(ev("livro.passagem", livro_id="O", de="farol", para="arquivo", em=AGORA, autorizado_por="regencia",
                  motivo="o prazo encerrou: a oportunidade foi arquivada"))
    assert gravador.aplicar(evs).ok
    b = bancos["biblioteca"]
    assert A.farol_sem_prazo_ao_chrome(b, diario, HOJE.isoformat()) == 1
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    fase = _fases(b)
    assert fase == {**fase, "V": "analise externa", "F": "arquivo", "O": "arquivo"}
    assert A.farol_sem_prazo_ao_chrome(b, diario, HOJE.isoformat()) == 0      # sem vai e volta: uma vez só
