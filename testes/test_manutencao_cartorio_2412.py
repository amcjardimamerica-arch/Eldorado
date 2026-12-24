"""A manutenção de 24/12/2026 no Cartório: o que fazia o livro certo perder o prazo, a estrela ou a vida.

1. A data sem ano é data em qualquer dia do ano (R46): «27 de fevereiro» era contestado como «não tem data», e a oportunidade aberta de
   2027 perdia o prazo e a estrela. As que foram contestadas por isso voltam a valer, uma vez.
2. O livro que o Claude no Chrome descartou não volta à vida quando o prazo passa (R11, R39)."""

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


# --------------------------------------------------------------------------------- 2. o descartado continua descartado
def _fora(lid: str, motivo: str = "descartado na análise externa: é notícia de evento", decisao: str | None = "descartar"):
    evs = [criar("livro.excluido_logicamente", "t", {"id": lid, "justificativa_exclusao": motivo, "atualizado_em": AGORA}, AGORA)]
    return evs + ([criar("veredito.gravado", "t", {"livro_id": lid, "origem": "chrome", "decisao": decisao, "em": AGORA}, AGORA)] if decisao else [])


def _ficha(lid: str, fim: str, situacao: str = "aberta"):
    return criar("livro.datas", "t", {"livro_id": lid, "inscricao_inicio": None, "inscricao_fim": fim, "situacao_prazo": situacao}, AGORA)


def test_o_descartado_nao_volta_quando_o_prazo_passa(gravador, bancos, diario, tmp_path):
    b, evs = bancos["biblioteca"], []
    for lid in ("VIVO", "DESCARTADO"):
        evs += [*livro(lid, "analise externa"), _ficha(lid, "2026-12-20")]
    evs += [*_fora("DESCARTADO"), *livro("NO_ARQUIVO", "arquivo"), _ficha("NO_ARQUIVO", "2099-11-30"), *_fora("NO_ARQUIVO")]
    assert gravador.aplicar(evs).ok
    assert auditoria.arquivar_encerrados(b, diario, HOJE) == 1
    assert auditoria.devolver_abertas_do_arquivo(b, diario) == 0                                            # nem com o prazo ainda aberto
    b.row_factory = None
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert dict(b.execute("SELECT id, situacao FROM livro").fetchall()) == {"VIVO": "aguardando", "DESCARTADO": "excluido", "NO_ARQUIVO": "excluido"}
    assert dict(b.execute("SELECT livro_id, fase FROM passaporte").fetchall()) == {"VIVO": "arquivo", "DESCARTADO": "analise externa", "NO_ARQUIVO": "arquivo"}


def test_o_descartado_que_ja_tinha_voltado_volta_a_decisao(gravador, bancos, diario, tmp_path):
    """Volta o que o Chrome descartou por último e o que a titular mandou retirar; o que o Chrome deu por encerrado depois, o que chegou
    ao arquivo por outro caminho e o do catálogo (R44) ficam."""
    b, evs = bancos["biblioteca"], []
    casos = {"CHROME": ("descartar", auditoria.PRAZO_ENCERROU), "TITULAR": (None, auditoria.PRAZO_ENCERROU),
             "ENCERRADO": ("encerrada", auditoria.PRAZO_ENCERROU), "OUTRO_CAMINHO": ("descartar", "nova edição"),
             "captacao-9": ("descartar", auditoria.PRAZO_ENCERROU)}
    for lid, (decisao, motivo) in casos.items():
        evs += [*livro(lid, "preparacao"), *_fora(lid, "aviso de licitação — retirado do Farol com a autorização da titular" if lid == "TITULAR" else "x", decisao),
                criar("livro.passagem", "t", {"livro_id": lid, "de": "preparacao", "para": "arquivo", "em": "2026-12-21T00:00:00+00:00",
                                              "autorizado_por": "regencia", "motivo": motivo}, AGORA),
                criar("livro.situacao", "t", {"id": lid, "situacao": "aguardando", "atualizado_em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok
    assert auditoria.devolver_ao_descarte(b, diario) == 2
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert {r[0] for r in b.execute("SELECT id FROM livro WHERE situacao = 'excluido'")} == {"CHROME", "TITULAR"}
    assert auditoria.devolver_ao_descarte(b, diario) == 0                                                   # uma vez só
