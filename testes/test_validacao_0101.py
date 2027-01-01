"""Validação das 5h de 01/01/2027: as correções do dia, cada uma com o caso real que a motivou."""
from datetime import date

from eldorado.base.cartorio import resgate
from eldorado.base.cerebro.regras import Regra, Regras, no_regras
from eldorado.base.nucleo.eventos import ler

HOJE = date(2027, 1, 1)
PAGINA_DO_GOVERNO = "validação de 22/10/2026: não é oportunidade da missão: página institucional do governo (menu, tema, notícia ou transparência) — não é edital"


def test_o_edital_do_pncp_de_goias_que_saiu_como_pagina_do_governo_volta_enquanto_a_fonte_o_diz_aberto(bancos):
    """Trindade (acolhimento de idosos, aberto até 07/08/2027) saiu em 28/12; a regra foi corrigida em 31/12 e o livro continuou fora."""
    con = bancos["biblioteca"]
    url = "https://pncp.gov.br/app/editais/01217538000115/2026/{}"
    casos = {  # livro: (UF, endereço, o fim que a fonte informa, a justificativa)
        "TRINDADE": ("GO", url.format(115), "2027-08-07T17:00:00", PAGINA_DO_GOVERNO),
        "VENCIDO": ("GO", url.format(116), "2026-12-20T17:00:00", PAGINA_DO_GOVERNO),
        "DE_FORA": ("PR", url.format(117), "2035-06-15T17:00:00", PAGINA_DO_GOVERNO),                 # decisão da titular: segue fora
        "MENU": ("GO", "https://pncp.gov.br/pncp/pt-br/pncp/portais-integrados", "2027-08-07T17:00:00", PAGINA_DO_GOVERNO),
        "OUTRO_MOTIVO": ("GO", url.format(118), "2027-08-07T17:00:00", "validação de 22/10/2026: não é oportunidade da missão: compra pública"),
        "DESCARTADO": ("GO", url.format(119), "2027-08-07T17:00:00", PAGINA_DO_GOVERNO)}
    for n, (lid, (uf, link, fim, porque)) in enumerate(casos.items()):
        titulo = f"MUNICIPIO DE TRINDADE — CREDENCIAMENTO DE INSTITUIÇÕES DE ASSISTÊNCIA SOCIAL PARA ACOLHIMENTO DE IDOSOS, LOTE {n}"
        con.execute("INSERT INTO livro(id, missao, chave, titulo, orgao, uf, link_divulgacao, situacao, estrela, selo_livro, justificativa_exclusao, criado_em, "
                    "atualizado_em) VALUES (?, 'oportunidades', ?, ?, 'MUNICIPIO DE TRINDADE', ?, ?, 'excluido', 'sem', 'sem', ?, '2026-12-28', '2026-12-28')",
                    (lid, lid, titulo, uf, link, porque))
        con.execute("INSERT INTO livro_dados(livro_id, abrangencia, uf, situacao_prazo, validacao, validado_em) VALUES (?, ?, ?, 'sem prazo', 'expurgado', "
                    "'2026-12-28')", (lid, "municipal_go" if uf == "GO" else "estadual_outro_estado", uf))
        con.execute("INSERT INTO passaporte(livro_id, fase, entrou_em) VALUES (?, 'preparacao', '2026-12-28')", (lid,))
        con.execute("INSERT INTO achado(id, motor, encontrado_em, link_divulgacao, titulo, dados, decisao, motivo, livro_id) "
                    "VALUES (?, 'governo-federal', '2026-12-28', ?, ?, ?, 'aceito', 'oportunidade', ?)", (f"a-{lid}", link, titulo, f'{{"fim":"{fim}"}}', lid))
    con.execute("INSERT INTO veredito(livro_id, origem, decisao, motivo, em) VALUES ('DESCARTADO', 'chrome', 'descartar', 'x', '2026-12-29')")
    con.commit()
    voltam = resgate.a_voltar(con, HOJE)
    assert set(voltam) == {"TRINDADE"}
    assert voltam["TRINDADE"]["para"] == "preparacao" and "aberta" in voltam["TRINDADE"]["porque"]      # segue a fila; nunca direto ao Farol


def test_a_contradicao_entre_regras_que_acabou_fecha_o_seu_alarme(bancos, gravador, diario, tmp_path):
    """O alarme de 31/12 («a barra de valor…») ficou aberto na Sala depois de o texto das duas regras ser acertado."""
    from types import SimpleNamespace
    Regras([Regra("tema que não existe mais", "a", "2026-12-31", True), Regra("tema que não existe mais", "b", "2026-12-31", True)]).registrar(diario)
    diario.emitir("alarme.aberto", "outro", {"gravidade": "alta", "modulo": "outro", "aberto_em": "2026-12-31", "mensagem": "contradição em outro módulo"})
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    abertos = "SELECT modulo FROM alarme WHERE fechado_em IS NULL ORDER BY modulo"
    assert [r[0] for r in bancos["cerebro"].execute(abertos)] == ["outro", "regras"]
    no_regras([], {"dados": str(tmp_path), "raiz": "."}, SimpleNamespace(diario=diario))
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert [r[0] for r in bancos["cerebro"].execute(abertos)] == ["outro"]


def test_a_contradicao_que_continua_mantem_o_alarme_aberto(bancos, gravador, diario, tmp_path):
    r = Regras([Regra("t", "a", "2026-12-31", True), Regra("t", "b", "2026-12-31", True)])
    r.registrar(diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert r.resolvidas({"contradição no tema 't': 2 regras com o mesmo peso e textos diferentes", "outra mensagem"}) == {"outra mensagem"}

