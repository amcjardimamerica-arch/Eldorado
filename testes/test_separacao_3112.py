"""31/12/2026 (R22, R25): o edital de outro número, unido por engano e ainda aberto, volta a ser livro; e o que ele emprestou ao outro não volta para lá."""
from datetime import date, timedelta
from types import SimpleNamespace

from conftest import AGORA
from test_manutencao_cartorio_2412 import _certidao, _publicado, _vivos

from eldorado.base.cartorio import auditoria, identidade
from eldorado.base.comandante import solucao
from eldorado.base.missao import itens
from eldorado.base.nucleo.eventos import Diario, criar, ler

FIM = (date.today() + timedelta(45)).isoformat()
MOTIVO = f"o mesmo prazo final ({FIM}) e o mesmo nome próprio (longa, metragem)"


def _une(fica, unido, *copias):
    evs = [criar("livro.unido", "t", {"livro_que_fica": fica, "livro_unido": unido, "em": AGORA, "motivo": MOTIVO}, AGORA),
           criar("livro.situacao", "t", {"id": unido, "situacao": "unido", "atualizado_em": AGORA}, AGORA)]
    for item, valor, fase in copias:
        evs.append(criar("certidao.gravada", "t", {**_certidao(fica, item, valor).dados, "fase": fase, "justificativa": f" (da união com o livro {unido})"}, AGORA))
    return evs


def _passagem(gravador, pasta, n, *nos):
    d = Diario(pasta / f"p{n}")
    contexto = SimpleNamespace(diario=d)
    saida = [no([], {"dados": str(pasta)}, contexto)[0] for no in nos]
    evs = list(ler(pasta / f"p{n}"))
    assert gravador.aplicar(evs).ok
    return saida, evs


def test_o_edital_aberto_de_outro_numero_volta_a_ser_livro(gravador, bancos, tmp_path):
    b = bancos["biblioteca"]
    evs = _publicado("DOIS", "Edital 02/2026 SECULT-ES: produção de longa-metragem", "https://secult.es.gov.br/edital-02-2026.pdf", FIM, "ES")
    evs += _publicado("CINCO", "Edital 05/2026 SECULT-ES: comercialização de longa-metragem", "https://secult.es.gov.br/edital-05-2026.pdf", FIM, "ES")
    evs += _publicado("SEM NUMERO", "Longa-metragem no Espírito Santo", "https://secult.es.gov.br/noticias/longa", FIM, "ES")
    evs += [_certidao("DOIS", "Objeto", "produzir longa-metragem"), _certidao("CINCO", "Objeto", "comercializar longa-metragem")]
    evs += _une("DOIS", "CINCO", ("Objeto", "comercializar longa-metragem", "verificacao externa")) + _une("DOIS", "SEM NUMERO", ("Resultado", "10/03/2030", "certificacao"))
    assert gravador.aplicar(evs).ok
    (saida, auditados), evs = _passagem(gravador, tmp_path, 1, identidade.no_unir_repetidos, auditoria.no_auditar)
    assert saida["separados"] == 1 and _vivos(b) == {"DOIS", "CINCO"}                    # o que não tem número segue com quem ficou
    # a validação desta passagem ainda lê os dois juntos: não os toca, e a seguinte os valida
    assert not {e.dados.get("livro_id") for e in evs if e.tipo == "livro.decupado"} & {"DOIS", "CINCO"}
    assert {"DOIS", "CINCO"} <= auditoria.pendentes(b)
    em_pe = [v for (v,) in b.execute("SELECT valor FROM certidao WHERE livro_id = 'DOIS' AND item = 'Objeto' AND situacao = 'comprovado'")]
    assert em_pe == ["produzir longa-metragem"]
    # nem o Comandante nem a régua devolvem ao livro que ficou o que é do que voltou
    copia = b.execute("SELECT id FROM certidao WHERE livro_id = 'DOIS' AND situacao = 'contestado'").fetchone()[0]
    assert itens.copias_de_livro_vivo(b) == {copia}
    todas, reabilitar = solucao._certidoes(b, {"DOIS"})
    assert copia not in reabilitar and copia not in {c["id"] for c in todas["DOIS"]}
    (saida,), _ = _passagem(gravador, tmp_path, 2, identidade.no_unir_repetidos)
    assert saida["separados"] == 0 and _vivos(b) == {"DOIS", "CINCO"}                    # uma vez só, e não se unem de novo


def test_a_copia_do_livro_que_segue_unido_continua_a_ser_deste(gravador, bancos):
    b = bancos["biblioteca"]
    evs = _publicado("FICA", "Edital 02/2026 de cultura", "https://a.go.gov.br/02.pdf", FIM) + _publicado("FOI", "Edital de cultura", "https://b.com/x", FIM)
    evs += _une("FICA", "FOI", ("Objeto", "apoiar projetos de cultura", "verificacao externa"))
    assert gravador.aplicar(evs).ok
    cid = b.execute("SELECT id FROM certidao WHERE livro_id = 'FICA'").fetchone()[0]
    b.execute("UPDATE certidao SET situacao = 'contestado' WHERE id = ?", (cid,))
    b.commit()
    assert itens.copias_de_livro_vivo(b) == set()
    assert solucao._certidoes(b, {"FICA"})[1] == [cid]
