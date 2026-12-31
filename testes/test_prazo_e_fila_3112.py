"""31/12/2026: o resto da revisão do leitor de prazos (R10, R13, R70) e da fila do Claude (R11, R22, R34, R41).

Uma data de outra chamada, de outro ano ou de outro relógio não fecha o edital aberto; e a resposta do Claude não se perde: a proposta de descarte
do Farol chega à titular, o veredito do livro reunido vai ao que ficou, e o «valido» sem o prazo pedido não tira o livro da lista."""
import json
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from conftest import ev
from test_edicao_nova_2512 import Linha, _certidao, _fonte, _programa
from test_fila_revisada_2512 import CONTINUO, _aberto, entrega  # noqa: F401 — a entrega é uma fixture
from test_linha_cartorio import VALORES, livro
from test_selo_ao_encerrar_2512 import DEPOIS

from eldorado.base.cartorio import analise_externa as ae
from eldorado.base.cartorio import auditoria, cartorio, certificacao, janela, manutencao_expurgo, prazo_da_fonte
from eldorado.base.cartorio import datas_da_inscricao as D
from eldorado.base.comandante import apresentar
from eldorado.base.missao.itens import dispensa_valida
from eldorado.motores.pilotos.extratores import extrair
from eldorado.motores.pilotos.interceptador import Interceptador

ITEM = "Prazo de inscrição"
HOJE = date.today()


def _br(d: date) -> str:
    return f"{d:%d/%m/%Y}"


def _le(texto: str) -> str | None:
    return (D.prazo([(1, texto)]) or (None,))[0]


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


# ------------------------------------------------------------------------------- P2. a virada do ano
def test_a_virada_do_ano_nao_reabre_a_edicao_lida_no_ano_passado():
    """«2ª edição, 2027. Inscrições até 10 de novembro», lido em dezembro de 2026, valia 2026; em 2 de janeiro passava a valer 2027, e o edital
    encerrado reabria sozinho."""
    c = {"trecho": "Prêmio Alfa 2027. Inscrições até 10 de novembro.", "em": "2026-12-20T10:00:00+00:00"}
    for hoje in (date(2026, 12, 31), date(2027, 1, 2), date(2027, 6, 1)):
        assert auditoria.referencia_do_prazo(c, None, hoje) is None
    lida = {**c, "em": "2027-01-05T10:00:00+00:00"}
    assert auditoria.referencia_do_prazo(lida, None, date(2027, 1, 6)) == date(2027, 1, 1)
    assert auditoria.referencia_do_prazo({**c, "trecho": "Publicado em 13 de julho de 2026. Até 17 de julho"}, None, date(2027, 1, 2)) == date(2026, 7, 13)


# ------------------------------------------------------------------------------- P5 e o ano da prorrogação
def test_a_prorrogacao_sem_ano_toma_o_ano_da_mesma_data():
    assert _le("Inscrições prorrogadas até 15/09. As inscrições vão até 15/09/2026. Relatório final: inscrições da turma até 20/11/2026.") in (None, "até 15/09/2026")


def test_a_prorrogacao_de_outra_edicao_nao_ganha_do_prazo_de_agora():
    """O fim era comparado sem o ano: a prorrogação de 30/09/2025 passava na frente das inscrições até 15/09/2026."""
    assert _le("Edital 2025: inscrições prorrogadas até 30/09/2025. Edital 2026: as inscrições vão até 15/09/2026.") != "até 30/09/2025"
    assert _le("Inscrições até 30/09/2026. Inscrições prorrogadas até 15/10/2026.") == "até 15/10/2026"


def test_a_prorrogacao_meses_depois_e_de_outra_chamada():
    """Sem o ano, a prorrogação empurrava o prazo quase um ano: na dúvida, ninguém decide."""
    assert _le("Inscrições até 15/07/2026. Inscrições prorrogadas até 27/07.") == "até 27/07/2026"
    assert _le("Inscrições até 15/07/2026. Inscrições prorrogadas até 10/06.") is None


# ------------------------------------------------------------------------------- novo 4. na dúvida, não se encerra
def test_duas_leituras_que_se_contradizem_nao_fecham_o_edital():
    """A leitura data por data dizia encerrado e a outra, com a data por inteiro, aberto: nenhuma vira certidão, e quem lê é o Claude."""
    passada, futura = _br(HOJE - timedelta(days=40)), _br(HOJE + timedelta(days=40))
    assert certificacao.fecha_a_que_esta_aberta(f"até {passada}", f"até {futura}")
    assert not certificacao.fecha_a_que_esta_aberta(f"até {futura}", f"até {passada}")
    assert not certificacao.fecha_a_que_esta_aberta(f"até {passada}", None)
    assert not certificacao.fecha_a_que_esta_aberta(f"até {passada}", f"até {passada[:5]}")


# ------------------------------------------------------------------------------- P3. a página de outra chamada
def test_a_data_da_pagina_de_outra_chamada_nao_e_o_prazo_do_livro():
    """O cadastro contínuo de entidades do MPT ia ao arquivo pela data do processo seletivo de estagiários, lido no mesmo voo."""
    titulo = "Cadastro de entidades para destinação de bens e recursos do Ministério Público do Trabalho"
    pagina = lambda *t: SimpleNamespace(paginas=[SimpleNamespace(texto=x) for x in t])  # noqa: E731
    estagio = f"Processo seletivo de estagiários. Inscrições até {_br(HOJE - timedelta(days=30))}."
    assert Interceptador._de_outro_assunto(titulo, pagina(estagio)) is True
    assert Interceptador._de_outro_assunto(titulo, pagina("Cadastro de ENTIDADES", "a destinacao de bens")) is False          # o endereço inteiro conta, sem acento
    assert Interceptador._de_outro_assunto("Edital 01/2026", pagina(estagio)) is False                                       # título sem palavras próprias não julga
    certo = f"Inscrições até {_br(HOJE + timedelta(days=30))}."
    assert extrair([estagio], [ITEM], alheias=[True]) == {}
    achado = extrair([estagio, certo], [ITEM], alheias=[True, False])[ITEM]
    assert (achado["pagina"], achado["valor"]) == (2, f"até {_br(HOJE + timedelta(days=30))}")
    assert extrair([estagio], [ITEM])[ITEM]["pagina"] == 1


# ------------------------------------------------------------------------------- P4. o prazo que a fonte mostra
def test_a_palavra_da_frase_seguinte_nao_recusa_o_prazo_da_fonte():
    fim, res = HOJE + timedelta(days=60), HOJE + timedelta(days=120)
    dados = lambda *t: {"canivete": {"datas": [{"prazo": True, "data": fim.isoformat(), "trecho": x} for x in t]}}  # noqa: E731
    bom = f"Inscrições abertas até {_br(fim)}. O resultado final será divulgado no site."
    assert (prazo_da_fonte.do_achado(dados(bom), None, HOJE) or {}).get("fim") == fim
    assert (prazo_da_fonte.do_achado(dados(f"O resultado da seleção sai até {_br(res)}", bom), None, HOJE) or {}).get("fim") == fim    # trechos soltos
    assert prazo_da_fonte.do_achado(dados(f"O resultado final será divulgado até {_br(res)}"), None, HOJE) is None


# ------------------------------------------------------------------------------- P6. o mesmo relógio
def test_o_cartorio_e_a_auditoria_usam_o_mesmo_dia(linha, monkeypatch):
    """Depois das 21h de Brasília o Cartório já estava no dia seguinte: o edital no último dia ia ao arquivo e a auditoria o devolvia (R28)."""
    amanha = datetime.combine(HOJE + timedelta(days=1), datetime.min.time(), timezone.utc) + timedelta(hours=1, minutes=30)
    monkeypatch.setattr(cartorio, "agora", lambda: amanha.isoformat(timespec="seconds"))
    linha.gravar([e for e in livro("P", "preparacao", itens=tuple(VALORES)) if e.dados.get("item") != ITEM])
    linha.gravar([_certidao("P", ITEM, f"até {_br(HOJE)}")])
    linha.passagem(_fonte("1", HOJE, "P"))
    assert linha.fase() != "arquivo"


# ------------------------------------------------------------------------------- P7. o prazo contestado que o próprio trecho confirma
def test_o_prazo_contestado_por_engano_volta_quando_o_trecho_o_confirma(linha):
    fim = _br(HOJE + timedelta(days=60))
    linha.gravar([e for e in livro("P", "preparacao", itens=tuple(VALORES)) if e.dados.get("item") != ITEM])
    linha.gravar([ev("certidao.gravada", livro_id="P", item=ITEM, valor=f"até {fim}", trecho=t, pagina=1, fase="certificacao", situacao="contestado", em=DEPOIS)
                  for t in (f"O resultado sai em {fim}", f"As inscrições vão até {fim}.")])
    ids = [r[0] for r in linha.b.execute("SELECT id FROM certidao WHERE item = ? ORDER BY id", (ITEM,))]
    assert auditoria.a_reabrir(linha.b).get("P") == {ids[1]}
    linha.gravar([_certidao("P", ITEM, f"até {_br(HOJE + timedelta(days=90))}")])
    assert "P" not in auditoria.a_reabrir(linha.b)                                                  # com outra em vigor, ela não volta


# ------------------------------------------------------------------------------- a Lei Rouanet e o começo da inscrição
def test_a_proxima_janela_do_programa_anual_nao_e_o_ultimo_dia():
    valor = "Anual 01/02 a 31/10 (2026 encerrado; próxima 01/02/2027)"
    for hoje in (date(2026, 12, 31), date(2027, 2, 2)):
        assert auditoria.ler_prazo(valor, False, date(2026, 11, 5), hoje) == ("aberta", date(2027, 2, 1), None)
    assert janela.ler("Encerrado; próxima edição: 01/02/2027", date(2026, 11, 5))["reabre"] is None    # a chamada encerrada não se reabre


def test_o_comeco_vem_da_outra_certidao_do_mesmo_fim(linha):
    ini, fim = HOJE - timedelta(days=20), HOJE + timedelta(days=40)
    linha.gravar([e for e in livro("P", "preparacao", itens=tuple(VALORES)) if e.dados.get("item") != ITEM])
    linha.gravar([_certidao("P", ITEM, f"de {_br(ini)} a {_br(fim)}"),
                  ev("certidao.gravada", livro_id="P", item=ITEM, valor=f"até {_br(fim)}", trecho=f"inscrições até {_br(fim)}", pagina=1,
                     fase="verificacao externa", situacao="comprovado", em=DEPOIS)])
    linha.no(auditoria.no_auditar)
    assert linha.b.execute("SELECT inscricao_inicio, inscricao_fim FROM livro_dados WHERE livro_id = 'P'").fetchone()[:] == (ini.isoformat(), fim.isoformat())


# ------------------------------------------------------------------------------- FILA-2. a proposta de descarte do Farol
def test_a_proposta_de_descarte_do_farol_chega_a_titular_e_nao_volta_todo_dia(linha, entrega):  # noqa: F811
    _aberto(linha, "CONTINUO", "Fundo Gama de Pequenos Projetos", prazo=CONTINUO)
    linha.no(auditoria.no_auditar)
    assert ae.continuos_a_reconferir(linha.b, HOJE) == ["CONTINUO"]
    entrega({"CONTINUO": {"decisao": "descartar", "motivo": "o fundo só aceita empresas"}})
    assert linha.fase("CONTINUO") == "farol" and linha.b.execute("SELECT COUNT(*) FROM veredito").fetchone()[0] == 0      # R34: a titular decide
    assert ae.continuos_a_reconferir(linha.b, HOJE) == [] and ae.continuos_a_reconferir(linha.b, HOJE + timedelta(days=40)) == ["CONTINUO"]
    r = {"fecham_em_7_dias": [], "falta": {"aguardam_o_chrome": 0}, "sistema": {}, "descartes_propostos": apresentar._descartes_propostos(linha.b)}
    p, = apresentar.prioridades_pela_regra(r)
    assert "Fundo Gama" in p["o_que"] and "só aceita empresas" in p["por_que"]
    linha.gravar([ev("veredito.gravado", livro_id="CONTINUO", origem="chrome", decisao="valido", motivo=None, como_encontrou=None,
                     em=(datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat())])
    assert apresentar._descartes_propostos(linha.b) == []


# ------------------------------------------------------------------------------- FILA-4. o «valido» sem o prazo pedido
def test_o_valido_sem_o_prazo_nao_tira_o_livro_da_duvida(linha, entrega):  # noqa: F811
    linha.gravar(_programa("DUVIDA"))
    linha.chegou(_fonte("1", None, dias=40), livro_id="DUVIDA")
    linha.chegou(_fonte("2"), livro_id="DUVIDA")
    valor = {"item": "Valor", "valor": "R$ 90.000,00", "trecho": "cada projeto recebe R$ 90.000,00", "pagina": 1}
    assert list(prazo_da_fonte.em_duvida(linha.b, HOJE)) == ["DUVIDA"]
    r, _ = entrega({"DUVIDA": {"decisao": "valido", "itens": [valor]}})
    assert "sem o prazo de inscrição" in r[0]["recusado"] and list(prazo_da_fonte.em_duvida(linha.b, HOJE)) == ["DUVIDA"]
    assert linha.b.execute("SELECT COUNT(*) FROM certidao WHERE livro_id = 'DUVIDA' AND valor = 'R$ 90.000,00'").fetchone()[0] == 1     # o que ele leu fica


# ------------------------------------------------------------------------------- FILA-5. o livro reunido depois de o lote sair
def test_o_veredito_do_livro_reunido_vale_para_o_que_ficou(linha, entrega):  # noqa: F811
    """O livro unido revivia com o veredito, em dobro com o que ficou (R22)."""
    for i in ("FICA", "SAI"):
        linha.gravar(livro(i, "analise externa"))
    linha.gravar([ev("livro.unido", livro_unido="SAI", livro_que_fica="FICA", motivo="a mesma chamada", em=DEPOIS),
                  ev("livro.situacao", id="SAI", situacao="unido", atualizado_em=DEPOIS)])
    r, evs = entrega({"SAI": {"decisao": "descartar", "motivo": "página fora do ar"}})
    assert "reunido a FICA" in r[0]["recusado"] and [(e.tipo, e.dados["livro_id"]) for e in evs] == [("relatorio.etapa", "FICA")]
    entrega({"SAI": "Válido"})
    assert linha.b.execute("SELECT livro_id, decisao FROM veredito").fetchall()[0][:] == ("FICA", "valido")
    assert linha.b.execute("SELECT situacao FROM livro WHERE id = 'SAI'").fetchone()[0] == "unido"


# ------------------------------------------------------------------------------- FILA-6. a dispensa com as palavras do edital
def test_a_dispensa_com_as_palavras_do_edital_vale_e_a_que_nao_leu_nao():
    for item, j in (("Prazo de recurso", "Item 9.4: não caberá recurso da decisão da comissão"), ("Prazo de recurso", "A decisão do júri é irrecorrível (cl. 12)"),
                    ("Anexos", "O regulamento não traz anexos, só o formulário eletrônico")):
        assert dispensa_valida(item, j), j
        assert not dispensa_valida("Prazo de inscrição", j) and not dispensa_valida("Valor", j)
    for j in ("Não há anexos: o PDF não pôde ser aberto no visualizador", "não prevê recurso; o edital não foi lido por inteiro", "não prevê"):
        assert not dispensa_valida("Prazo de recurso", j), j


# ------------------------------------------------------------------------------- FILA-8 e a maiúscula do lote de documentos
def test_o_ato_do_diario_vai_ao_claude_com_o_seu_texto(tmp_path):
    arq = manutencao_expurgo._lote_chrome(tmp_path, [{"id": 7, "url": "https://diario.go.gov.br/1.pdf#ato-3", "grupo": "g", "titulo": "Chamamento 02",
                                                      "texto": "Torna público o chamamento"}, {"id": 8, "url": "https://x.org/a", "grupo": "h"}])
    docs = {d["documento_id"]: d for g in json.loads(arq.read_text())["grupos"] for d in g["documentos"]}
    assert (docs[7]["titulo"], docs[7]["texto"]) == ("Chamamento 02", "Torna público o chamamento") and "texto" not in docs[8]
    assert "#ato-N" in arq.read_text()
