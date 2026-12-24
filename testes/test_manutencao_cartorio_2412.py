"""A manutenção de 24/12/2026 no Cartório: o que fazia o livro certo perder o prazo, a estrela ou a vida.

1. A data sem ano é data em qualquer dia do ano (R46): «27 de fevereiro» era contestado como «não tem data», e a oportunidade aberta de
   2027 perdia o prazo e a estrela. As que foram contestadas por isso voltam a valer, uma vez."""

from datetime import date, timedelta

from test_linha_cartorio import AGORA, livro

from eldorado.base.cartorio import auditoria
from eldorado.base.nucleo.eventos import criar, ler

HOJE = date(2026, 12, 24)
NOTICIA = "publicado em 18/12/2026: inscrições até 27 de fevereiro"            # a data do documento dá o ano: fevereiro de 2027
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()


def _certidao(lid: str, item: str, valor: str, situacao: str = "comprovado", fase: str = "certificacao", trecho: str | None = None):
    return criar("certidao.gravada", "t", {"livro_id": lid, "item": item, "valor": valor, "trecho": trecho or valor, "pagina": 1, "fase": fase,
                                           "situacao": situacao, "em": AGORA}, AGORA)


def _sem(eventos, *itens):
    return [e for e in eventos if e.dados.get("item") not in itens]


# --------------------------------------------------------------------------------- 1. a data sem ano
def test_a_data_sem_ano_e_data_em_qualquer_dia_do_ano():
    d, recusadas = date(2028, 1, 1), []
    while d.year == 2028:
        for v in (f"até {d.day} de {MESES[d.month - 1]}", f"até {d.day:02d}/{d.month:02d}"):
            recusadas += [v] if any(auditoria.conferir_certidao(i, v) for i in ("Prazo de inscrição", "Resultado")) else []
        d += timedelta(1)
    assert recusadas == []
    assert auditoria.conferir_certidao("Prazo de inscrição", "conforme o edital") == "não tem data"
    assert auditoria.conferir_certidao("Resultado", "será divulgado no site") == "não tem data nem prazo"


def test_a_certidao_que_a_regua_errada_contestou_volta_a_valer(gravador, bancos, diario, tmp_path):
    """Volta a que só caiu por «não tem data»; a que a certidão validada desmente e a do livro excluído ficam como estão."""
    b, evs = bancos["biblioteca"], []
    for lid in ("VOLTA", "DESMENTIDA", "FORA", "OUTRA"):
        evs += _sem(livro(lid, "analise externa"), "Prazo de inscrição", "Resultado")
    evs += [_certidao("VOLTA", "Prazo de inscrição", "até 27 de fevereiro", "contestado", trecho=NOTICIA),
            _certidao("VOLTA", "Resultado", "12 de março", "contestado"),
            _certidao("DESMENTIDA", "Prazo de inscrição", "até 27 de fevereiro", "contestado"),
            _certidao("DESMENTIDA", "Prazo de inscrição", "até 15/01/2027", fase="verificacao externa"),
            _certidao("FORA", "Prazo de inscrição", "até 27 de fevereiro", "contestado"),
            _certidao("OUTRA", "Prazo de inscrição", "até 20 de novembro", "contestado"),                  # essa caiu por outra razão
            criar("livro.excluido_logicamente", "t", {"id": "FORA", "justificativa_exclusao": "descartado", "atualizado_em": AGORA}, AGORA)]
    evs += [criar("livro.decupado", "t", {"livro_id": i, "validacao": "aprovado", "validado_em": "2099-01-01T00:00:00+00:00"}, AGORA)
            for i in ("VOLTA", "DESMENTIDA", "FORA", "OUTRA")]                                              # todos já conferidos hoje
    assert gravador.aplicar(evs).ok
    assert {k: len(v) for k, v in auditoria.a_reabrir(b).items()} == {"VOLTA": 2}
    assert auditoria.pendentes(b) == {"VOLTA"}                                                             # só ele é conferido de novo
    res = list(auditoria.auditar(b, HOJE, {"VOLTA", "DESMENTIDA", "OUTRA"}))
    assert {r.livro: r.dados["situacao_prazo"] for r in res} == {"VOLTA": "aberta", "DESMENTIDA": "aberta", "OUTRA": "sem prazo"}
    auditoria.aplicar(res, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    valem = {tuple(r) for r in b.execute("SELECT livro_id, valor FROM certidao WHERE item IN ('Prazo de inscrição', 'Resultado') AND situacao = 'comprovado'")}
    assert valem == {("VOLTA", "até 27 de fevereiro"), ("VOLTA", "12 de março"), ("DESMENTIDA", "até 15/01/2027")}
    assert auditoria.a_reabrir(b) == {}                                                                    # uma vez só
