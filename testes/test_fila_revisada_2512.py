"""A fila do Claude no Chrome e as decisões da titular (25/12/2026; R10, R11, R13, R28, R34, R37, R41, R59).

1. O que a titular arquiva no painel fica arquivado: nenhum passo do sistema o traz de volta, só outra ordem dela.
2. A parte de um lote é conferida contra a versão que o Claude recebeu: completa entra, com um livro a menos não.
3. A resposta que não é uma das quatro decisões não vale «valido»: não é gravada, e o livro devido continua devido."""
import json
from datetime import date, timedelta

import pytest
from conftest import AGORA, ev
from test_edicao_nova_2512 import NOVA, PASSADA, Linha, _br, _certidao, _fonte, _programa
from test_encerramento_2512 import _do_livro, _janela
from test_linha_cartorio import VALORES, importar, livro
from test_selo_ao_encerrar_2512 import DEPOIS, SEM_DADOS, _como, _expulsar, _veredito

from eldorado.base.cartorio import analise_externa as ae
from eldorado.base.cartorio import auditoria, edicao, prazo_da_fonte, resgate
from eldorado.base.cartorio.passaporte import Passaporte
from eldorado.base.cerebro.revisao_alarmes import _ainda_devido
from eldorado.base.comandante.biblioteca import atualizar
from eldorado.base.nucleo import comandos
from eldorado.base.nucleo.eventos import criar, ler

HOJE = date.today()
ABERTO = (HOJE + timedelta(days=90)).strftime("%d/%m/%Y")
PASSOU = _br(HOJE - timedelta(days=30))


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _aberto(linha, lid: str, titulo: str, fase: str = "farol", prazo: str = f"até {ABERTO}", link: str | None = None, **mais):
    """Uma oportunidade aberta e completa, com o nome e o endereço dela."""
    evs = [e for e in livro(lid, "analise externa" if fase == "farol" else fase, fim=ABERTO, **mais) if e.dados.get("item") != "Prazo de inscrição"]
    linha.gravar([*evs, _certidao(lid, "Prazo de inscrição", prazo), ev("livro.titulo", id=lid, titulo=titulo, atualizado_em=DEPOIS),
                  ev("livro.links", id=lid, link_divulgacao=None, link_oficial=link or f"https://fundoalfa.org.br/{lid.lower()}.pdf", atualizado_em=DEPOIS)])
    if fase == "farol":
        linha.mover(lid, "farol")


# ------------------------------------------------------------------------------- 1. o «Arquivar» da titular
def _clique(linha, *livros: str, gravar: bool = True) -> list:
    """O botão «Arquivar» do painel, pelo comando de verdade."""
    linha.n += 1
    for lid in livros:
        comandos.arquivar(livro=lid, motivo="não nos interessa", eventos=str(linha.pasta / f"no{linha.n}"))
    evs = list(ler(linha.pasta / f"no{linha.n}"))
    if gravar:
        linha.gravar(evs)
    return evs


def _fichas(linha, *livros: str) -> dict:
    """{livro: (a situação, a etapa, a estrela, o selo, o prazo)}."""
    return {lid: (*_como(linha, lid), linha.b.execute("SELECT situacao_prazo FROM livro_dados WHERE livro_id = ?", (lid,)).fetchone()[0]) for lid in livros}


ARQUIVADO = ("aguardando", "arquivo", "sem", "ouro", "encerrada")


def test_o_que_a_titular_arquiva_fica_arquivado_nas_passagens_seguintes(linha):
    """Dos 152 livros abertos do Farol, 103 voltavam a ele na passagem seguinte ao clique: 53 pela devolução do prazo aberto, 50 pelo «valido» do
    Claude. As duas regras perguntavam se quem autorizou foi «titular», e o banco só aceita «regencia». O botão aparece em toda aberta, também
    antes do Farol."""
    _aberto(linha, "PRAZO", "Prêmio Alfa de Vôlei Comunitário")
    _aberto(linha, "VALIDO", "Chamada Beta de Hortas Escolares")
    _aberto(linha, "CONTINUO", "Fundo Gama de Pequenos Projetos", prazo="fluxo contínuo, a qualquer tempo")
    _aberto(linha, "PREPARO", "Concurso Delta de Fotografia", fase="preparacao")
    _aberto(linha, "FILA", "Seleção Épsilon de Bandas Marciais", fase="analise externa")
    linha.gravar([_veredito("VALIDO", "valido"), _veredito("CONTINUO", "valido")])
    ids = ("PRAZO", "VALIDO", "CONTINUO", "PREPARO", "FILA")
    _janela(linha)
    assert {x[4] for x in _fichas(linha, *ids).values()} == {"aberta"}                                       # abertas, com a estrela, antes do clique
    _clique(linha, *ids)
    for _ in range(3):
        evs = _janela(linha)
        assert _fichas(linha, *ids) == dict.fromkeys(ids, ARQUIVADO)
    assert [_do_livro(evs, lid) for lid in ids] == [[]] * 5                                                  # e nada se repete


def test_a_informacao_nova_nao_tira_do_arquivo_o_que_a_titular_arquivou(linha):
    """Todo achado de um livro arquivado o levava à recepção, sem olhar quem o arquivou: dos 28 livros que receberam achado em 14 dias, os 28 saíam.
    O achado fica ligado ao livro, e a etapa não muda; nem a edição do ano seguinte o abre sozinha."""
    _aberto(linha, "PEDIDO", "Prêmio Alfa de Vôlei Comunitário")
    linha.gravar(_programa())
    _janela(linha)
    _clique(linha, "PEDIDO", "P")
    _janela(linha)
    antes = _fichas(linha, "PEDIDO", "P")
    assert {x[1] for x in antes.values()} == {"arquivo"}
    r = linha.passagem(_fonte("1", HOJE + timedelta(days=50), "PEDIDO", titulo="Prêmio Alfa de Vôlei Comunitário"), _fonte("2"))
    assert [(x["livro"], x["etapa"]) for x in r] == [("PEDIDO", "arquivo"), ("P", "arquivo")]
    assert dict(linha.b.execute("SELECT id, livro_id FROM achado").fetchall()) == {"f1": "PEDIDO", "f2": "P"}      # a informação não se perde
    linha.chegou(_fonte("3"), livro_id="P")
    assert edicao.guardadas(linha.b, HOJE) == []                                                             # nem é entregue de novo a cada passagem
    for _ in range(3):
        assert linha.passagem() == []
        evs = _janela(linha)
    assert _fichas(linha, "PEDIDO", "P") == antes and [_do_livro(evs, lid) for lid in ("PEDIDO", "P")] == [[], []]


def test_o_valido_que_chega_depois_do_clique_nao_desfaz_a_ordem(linha):
    """O lote do dia já estava com o Claude quando ela arquivou: a resposta «valido» levava o livro de volta ao Farol (10 de 10 contínuos). O que ele
    leu fica no livro, sem acender a estrela."""
    ids = ("ANTES", "NA_FILA")
    _aberto(linha, "ANTES", "Prêmio Alfa de Vôlei Comunitário")
    _aberto(linha, "NA_FILA", "Chamada Beta de Hortas Escolares", fase="preparacao")
    _janela(linha)
    _clique(linha, *ids)
    _janela(linha)
    linha.gravar([ev("livro.passagem", livro_id="NA_FILA", de="preparacao", para="analise externa", em=DEPOIS, autorizado_por="regencia", motivo="t")])
    d = linha.diario()
    lido = {"item": "Prazo de inscrição", "valor": f"até {ABERTO}", "trecho": f"inscrições até {ABERTO}", "pagina": 1}
    r = importar(json.dumps({"lote": "l", "vereditos": [{"livro_id": i, "decisao": "valido", "itens": [lido]} for i in ids]}), linha.b, d)
    linha.gravar(list(ler(d.pasta)))
    assert [(x["etapa"], x["prazo"], x["estrela"]) for x in r] == [("arquivo", "encerrada", "sem")] * 2
    assert {k: v[1:3] for k, v in _fichas(linha, *ids).items()} == dict.fromkeys(ids, ("arquivo", "sem"))
    assert linha.b.execute("SELECT COUNT(*) FROM certidao WHERE fase = 'verificacao externa'").fetchone()[0] == 2
    for _ in range(3):
        evs = _janela(linha)
        assert _fichas(linha, *ids) == dict.fromkeys(ids, ARQUIVADO)
    assert [_do_livro(evs, lid) for lid in ids] == [[], []]


def test_o_clique_no_meio_de_um_ciclo_vale_mais_que_a_passagem_que_estava_em_andamento(linha):
    """O clique é um evento escrito fora do ciclo, aplicado só quando o ciclo seguinte começa. O que a passagem em andamento gravou nesse meio-tempo
    vem depois dele na remontagem: o livro terminava no Farol, e a ordem dela sumia. Vale a última ordem DELA."""
    _aberto(linha, "L", "Prêmio Alfa de Vôlei Comunitário", fase="analise externa")
    _aberto(linha, "M", "Chamada Beta de Hortas Escolares")
    _janela(linha)
    evs = _clique(linha, "L", "M", gravar=False)
    linha.gravar([criar(e.tipo, e.modulo, e.dados | {k: AGORA for k in ("em", "atualizado_em") if k in e.dados}) for e in evs])
    linha.gravar([ev("livro.passagem", livro_id="L", de="analise externa", para="farol", em=DEPOIS, autorizado_por="regencia", motivo="t"),
                  ev("livro.passagem", livro_id="M", de="farol", para="arquivo", em=DEPOIS, autorizado_por="regencia", motivo=auditoria.SEM_PRAZO_ABERTO)])
    assert (linha.fase("L"), linha.fase("M")) == ("farol", "arquivo")
    for _ in range(3):
        evs = _janela(linha)
        assert _fichas(linha, "L", "M") == dict.fromkeys(("L", "M"), ARQUIVADO)
    assert [_do_livro(evs, lid) for lid in ("L", "M")] == [[], []]
    motivos = [r[0] for r in linha.b.execute("SELECT motivo FROM passagem WHERE livro_id = 'L' ORDER BY id DESC LIMIT 1")]
    assert motivos == [auditoria.A_TITULAR_ARQUIVOU]                                                         # a história diz por que voltou ao arquivo


def test_a_ordem_segue_a_oportunidade_quando_o_livro_e_reunido_a_outro(linha):
    """Na união fica o livro vivo, nunca o arquivado: arquivado um, o repetido que estava no Farol engolia a ordem dela, e a oportunidade continuava
    aberta com o nome do outro."""
    mesmo = {"titulo": "Prêmio Alfa de Vôlei Comunitário 2026", "link": "https://fundoalfa.org.br/volei-2026.pdf"}
    _aberto(linha, "DELA", **mesmo)
    _aberto(linha, "OUTRO", **mesmo)
    _aberto(linha, "LONGE", "Chamada Beta de Hortas Escolares")
    _clique(linha, "DELA")
    evs = _janela(linha)
    assert [(e.dados["livro_unido"], e.dados["livro_que_fica"]) for e in evs if e.tipo == "livro.unido"] == [("DELA", "OUTRO")]
    for _ in range(3):
        evs = _janela(linha)
        assert _fichas(linha, "OUTRO", "LONGE") == {"OUTRO": ARQUIVADO, "LONGE": ("transferido ao farol", "farol", "ouro", "sem", "aberta")}
    assert auditoria.da_titular(linha.b) == {"DELA", "OUTRO"} and [_do_livro(evs, lid) for lid in ("DELA", "OUTRO")] == [[], []]


def test_a_edicao_nova_do_que_ela_arquivou_nao_e_entregue_nem_perguntada_a_cada_passagem(linha):
    """O livro reunido ao dela está no arquivo pelo prazo, e a fonte dele anuncia a edição seguinte: a passagem a entregava de novo ao Cartório a cada
    vez, e a lista do dia a mandava ao Claude. Não vale para o livro que ninguém arquivou."""
    volei, hortas = "Prêmio Alfa de Vôlei Comunitário", "Chamada Beta de Hortas Escolares"
    for lid, nome, com, fim in (("DELA", volei, (), PASSADA), ("OUTRO", volei, tuple(VALORES), PASSADA), ("LIVRE", hortas, tuple(VALORES), PASSADA + timedelta(9))):
        linha.gravar([*_programa(lid, fim, f"{nome} 2026", com=com), ev("livro.links", id=lid, link_divulgacao=None, atualizado_em=DEPOIS,
                                                                        link_oficial=f"https://fundoalfa.org.br/{nome[-9:]}-2026.pdf")])
    _clique(linha, "DELA")
    assert [(e.dados["livro_unido"], e.dados["livro_que_fica"]) for e in _janela(linha) if e.tipo == "livro.unido"] == [("DELA", "OUTRO")]
    for n, lid, nome in (("1", "OUTRO", volei), ("2", "LIVRE", hortas)):
        linha.chegou(_fonte(n, None, dias=40, titulo=f"{nome} 2026"), _fonte(n + "b", titulo=f"{nome} {NOVA.year}"), livro_id=lid)
    assert [x["dados"]["livro_id"] for x in edicao.guardadas(linha.b, HOJE)] == ["LIVRE"] == list(prazo_da_fonte.em_duvida(linha.b, HOJE))


def test_as_regras_que_tiram_livros_do_arquivo_nem_tentam_o_da_titular(linha, monkeypatch):
    """A devolução do prazo aberto, a volta do «valido» e a ida do Comandante ao Chrome, logo depois do clique, com a ficha ainda aberta."""
    casos = {"PRAZO": "Prêmio Alfa de Vôlei Comunitário", "VALIDO": "Chamada Beta de Hortas Escolares", "ANEXO": "Anexo II: modelo de declaração"}
    for lid, titulo in casos.items():
        for de_quem in ("DELA", "AUTO"):
            _aberto(linha, f"{lid}_{de_quem}", f"{titulo} {de_quem}", prazo="fluxo contínuo, a qualquer tempo" if lid != "PRAZO" else f"até {ABERTO}")
    linha.gravar([_veredito(f"VALIDO_{x}", "valido") for x in ("DELA", "AUTO")])
    linha.no(auditoria.no_auditar)
    for lid in casos:
        linha.mover(f"{lid}_AUTO", "arquivo")
    _clique(linha, *(f"{lid}_DELA" for lid in casos))
    tentou = []
    monkeypatch.setattr(Passaporte, "mover", lambda self, lid, *a: (tentou.append(lid), (True, ""))[1])
    auditoria.devolver_abertas_do_arquivo(linha.b, linha.diario())
    assert set(tentou) == {"PRAZO_AUTO", "VALIDO_AUTO"}
    tentou.clear()
    atualizar(linha.b, d := linha.diario())
    assert set(tentou) == {"ANEXO_AUTO"} and not {e.dados["livro_id"] for e in ler(d.pasta)} & {f"{lid}_DELA" for lid in casos}


def test_nenhum_passo_do_sistema_tira_do_arquivo_o_livro_da_titular(linha):
    """Toda mudança de etapa passa por `Passaporte.mover`: a guarda ali vale para os caminhos de hoje e para os de amanhã. Só outra ordem dela muda."""
    for lid, titulo in (("DELA", "Prêmio Alfa de Vôlei Comunitário"), ("AUTO", "Chamada Beta de Hortas Escolares")):
        linha.gravar([*livro(lid, "arquivo", fim=PASSOU), ev("livro.titulo", id=lid, titulo=titulo, atualizado_em=DEPOIS)])
    _clique(linha, "DELA")
    for para in ("recepcao", "analise externa"):
        assert [Passaporte(linha.b, linha.diario()).mover(lid, para)[0] for lid in ("DELA", "AUTO")] == [False, True]
    assert auditoria.da_titular(linha.b) == auditoria.da_titular(linha.b, "DELA") == {"DELA"} and auditoria.da_titular(linha.b, "AUTO") == set()
    # o que saiu do sistema por engano volta (R27), mas não para as abertas
    linha.gravar([_veredito("DELA", "valido"), _certidao("DELA", "Prazo de inscrição", f"até {ABERTO}"), _expulsar("DELA", SEM_DADOS)])
    voltam = resgate.a_voltar(linha.b, HOJE)
    resgate.voltar(linha.b, d := linha.diario(), voltam, HOJE)
    linha.gravar(list(ler(d.pasta)))
    for _ in range(2):
        _janela(linha)
        assert _fichas(linha, "DELA")["DELA"][:3] == ("aguardando", "arquivo", "sem")
    linha.gravar([ev("livro.passagem", livro_id="DELA", de="arquivo", para="recepcao", em=criar("alarme.aberto", "t", {}).em, autorizado_por="regencia",
                     motivo="pela titular: quero ver de novo")])
    assert auditoria.da_titular(linha.b) == set()
    linha.mover("DELA", "certificacao")


# ------------------------------------------------------------------------------- 2. a entrega por parte
def _lote(linha, pasta, hora: str, monkeypatch, tam: int = 2) -> dict:
    """O lote do dia, gerado a essa hora, em partes de `tam`: {a parte: os livros dela}."""
    monkeypatch.setattr(ae, "agora", lambda: f"{HOJE}T{hora}:00+00:00")
    r = ae.atualizar_lote_do_dia(linha.b, pasta, HOJE, cfg={"maximo_lote": None, "tamanho_parte": tam})
    return {n: [x["livro_id"] for x in json.loads((pasta / f"{n}.json").read_text(encoding="utf-8"))["livros"]] for n in r["partes"]}


def _resposta(lote: str, hora: str, livros: list[str]) -> ae.Retorno:
    return ae.Retorno(lote=lote, lote_gerado_em=f"{HOJE}T{hora}:00+00:00", vereditos=[ae.Veredito(livro_id=x, decisao="valido") for x in livros])


def test_a_parte_completa_vale_mesmo_com_o_lote_regravado_depois(linha, tmp_path, monkeypatch):
    """Só o lote inteiro guarda a versão: a parte 2 que o Claude recebeu às 09h era conferida contra a parte 2 das 10h, com outros livros (43 das 78
    partes de 24/12 seriam recusadas). O tamanho vai no lote, porque a configuração pode mudar entre a entrega e a resposta. E a R41 fica inteira."""
    linha.gravar([e for i in range(1, 6) for e in livro(f"L{i}", "analise externa", fim=(HOJE + timedelta(days=i)).strftime("%d/%m/%Y"))])
    recebidas = _lote(linha, tmp_path, "09:00", monkeypatch)
    assert [len(x) for x in recebidas.values()] == [2, 2, 1]
    (um, primeira), (dois, segunda), (tres, terceira) = recebidas.items()
    linha.mover(primeira[0], "arquivo")                                             # respondido por outro caminho: a fila anda, e a parte 3 some
    agora = _lote(linha, tmp_path, "10:00", monkeypatch)
    assert list(agora) == [um, dois] and agora[dois] != segunda
    for nome, livros in recebidas.items():
        assert ae.conferir_completo(_resposta(nome, "09:00", livros), linha.b, tmp_path) == []
    assert ae.conferir_completo(_resposta(dois, "09:00", segunda[:1]), linha.b, tmp_path) == segunda[1:]                     # nada parcial
    assert ae.conferir_completo(_resposta(dois, "10:00", agora[dois]), linha.b, tmp_path) == []
    assert ae.conferir_completo(_resposta(dois, "10:00", segunda[:1]), linha.b, tmp_path) == [x for x in agora[dois] if x != segunda[0]]
    assert "não está em" in ae.conferir_completo(_resposta(tres, "10:00", terceira), linha.b, tmp_path)      # a parte que aquela versão não teve
    assert terceira and "não está em" in ae.conferir_completo(_resposta(tres.replace("-3", "-9"), "09:00", terceira), linha.b, tmp_path)


def test_a_versao_do_lote_espera_a_resposta_da_parte(tmp_path):
    """A versão de um lote sai depois de 7 dias, menos a que uma resposta ainda na caixa declara: a da parte declara a do lote inteiro."""
    pasta, caixa, dia = tmp_path / "lotes", tmp_path / "vereditos", HOJE - timedelta(days=20)
    caixa.mkdir()
    for nome in ("lote-a", "lote-b"):
        ae.guardar_versao(pasta, nome, {"lote": nome, "gerado_em": f"{dia}T09:00:00+00:00", "livros": [{"livro_id": nome}]})
    (caixa / "v.json").write_text(json.dumps({"lote": "lote-a-parte-1", "lote_gerado_em": f"{dia}T09:00:00+00:00", "vereditos": []}), encoding="utf-8")
    assert ae.limpar_versoes(pasta, HOJE, caixa)["vencidas"] == 1
    assert [ae.arquivo_da_versao(pasta, n, f"{dia}T09:00:00+00:00") is not None for n in ("lote-a", "lote-b")] == [True, False]


# ------------------------------------------------------------------------------- 3. a palavra que não é uma das quatro decisões
@pytest.fixture
def entrega(linha, tmp_path, monkeypatch):
    """O lote do dia com esses livros, e a resposta do Claude importada com a conferência da entrega completa (R41): (a saída, os eventos)."""
    def responder(respostas: dict[str, str | dict], livros=None, **mais):
        pasta = tmp_path / "entrega"
        (pasta / "verificacao/lotes").mkdir(parents=True, exist_ok=True)
        monkeypatch.chdir(pasta)
        gerado = criar("alarme.aberto", "t", {}).em
        (pasta / "verificacao/lotes/lote-x.json").write_text(json.dumps({"lote": "lote-x", "gerado_em": gerado,
                                                                         "livros": [{"livro_id": i} for i in livros or respostas]}), encoding="utf-8")
        vereditos = [{"livro_id": i, "motivo": "li o edital", **(r if isinstance(r, dict) else {"decisao": r})} for i, r in respostas.items()]
        r = ae.importar(json.dumps({"lote": "lote-x", "lote_gerado_em": gerado, "vereditos": vereditos, **mais}), linha.b, d := linha.diario())
        evs = list(ler(d.pasta))
        linha.gravar(evs)
        return r, evs
    return responder


CONTINUO = "fluxo contínuo, a qualquer tempo"


def test_a_decisao_e_uma_das_quatro_ou_nenhuma():
    """«Descartar» e «unir» levavam ao Farol o livro descartado."""
    escritas = {"Válido": "valido", " DESCARTAR ": "descartar", "Encerrada": "encerrada", "arquivar": "arquivar"}
    assert {k: ae.qual_decisao(k) for k in escritas} == escritas
    assert {ae.qual_decisao(x) for x in ("descartada", "encerrado", "unir", "mecanismo", "não verificado", "pendente", "manter", "", None)} == {""}


def test_a_resposta_sem_decisao_nao_e_gravada_e_o_livro_segue_na_lista(linha, entrega):
    """A entrega completa não cobra os contínuos do Farol nem os do arquivo com o prazo em dúvida: «não verificado» neles entrava como «valido», e o
    livro ficava 30 dias sem releitura, ou saía da lista de vez (20 de 20)."""
    _aberto(linha, "CONTINUO", "Fundo Gama de Pequenos Projetos", prazo=CONTINUO)
    linha.no(auditoria.no_auditar)
    linha.gravar(_programa("DUVIDA"))
    linha.chegou(_fonte("1", None, dias=40), livro_id="DUVIDA")
    linha.chegou(_fonte("2"), livro_id="DUVIDA")
    listas = (["CONTINUO"], ["DUVIDA"])
    assert (ae.continuos_a_reconferir(linha.b, HOJE), list(prazo_da_fonte.em_duvida(linha.b, HOJE))) == listas
    for resposta in ("não verificado", "Pendente", "unir"):
        r, evs = entrega({"CONTINUO": resposta, "DUVIDA": resposta})
        assert evs == [] and [x["recusado"] for x in r] == [f"«{resposta}» não é uma das quatro decisões: nada foi gravado"] * 2
        assert (ae.continuos_a_reconferir(linha.b, HOJE), list(prazo_da_fonte.em_duvida(linha.b, HOJE))) == listas


def test_o_livro_devido_com_outra_palavra_segue_devido_e_o_aviso_diz_qual(linha, entrega):
    """Com a palavra trocada, a entrega é recusada por inteiro (R41); com a maiúscula, ela vale o que diz. O aviso só fecha quando os livros têm
    resposta de verdade."""
    for i in ("A", "B"):
        linha.gravar(livro(i, "analise externa"))
    r, evs = entrega({"A": "Descartar", "B": "descartada"})
    assert [e.tipo for e in evs] == ["alarme.aberto"] and "faltam 1 livro(s): B (vieram com outra palavra no lugar da decisão: descartada)" in r[0]["recusado"]
    linha.gravar([ev("veredito.gravado", livro_id="B", origem="chrome", decisao="pendente", motivo=None, como_encontrou=None, em=criar("alarme.aberto", "t", {}).em)])
    ainda = [_ainda_devido(linha.b, i, evs[0].em) for i in ("A", "B")]                                  # o «pendente» dos vereditos antigos não responde
    r, _ = entrega({"A": "Descartar", "B": "Encerrada"})
    assert [(x["livro"], x.get("descartado"), x.get("arquivado")) for x in r] == [("A", True, None), ("B", None, True)]
    assert ainda == [True, True] and [_ainda_devido(linha.b, i, evs[0].em) for i in ("A", "B")] == [False, False]
    assert [x[0] for x in linha.b.execute("SELECT decisao FROM veredito ORDER BY id")] == ["pendente", "descartar", "encerrada"]


def test_o_que_o_claude_arquivou_nao_volta_a_linha_quando_o_motor_rele_a_mesma_pagina(linha):
    """01/01/2027: o Claude arquivava, e o motor que já pesquisava o livro entregava a página minutos depois: o livro voltava à recepção. As bolsas
    só para universidades de Sergipe (L-6ecf756b63a86df8) foram ao Farol com ouro 5 minutos depois do «arquivar»."""
    titulo = "Bolsas Alfa para Universidades"
    _aberto(linha, "FORA", titulo)
    linha.gravar([_veredito("FORA", "arquivar", em=AGORA)])
    linha.mover("FORA", "arquivo", "a análise externa confirmou: oportunidade encerrada")
    _aberto(linha, "JA LIDO", "Chamada Beta de Hortas Escolares")
    linha.gravar([_veredito("JA LIDO", "encerrada", em=AGORA)])
    linha.mover("JA LIDO", "arquivo", "a análise externa confirmou: oportunidade encerrada")
    r = linha.passagem(_fonte("1", HOJE + timedelta(days=90), "FORA", titulo=titulo),                     # lida depois da decisão, fora do perfil
                       _fonte("2", HOJE + timedelta(days=90), "JA LIDO", titulo="Chamada Beta de Hortas Escolares", dias=400))   # e lida antes dela
    assert [(x["livro"], x["etapa"], x["como"]) for x in r] == [(i, "arquivo", auditoria.O_CLAUDE_DECIDIU) for i in ("FORA", "JA LIDO")]
    assert dict(linha.b.execute("SELECT id, livro_id FROM achado").fetchall()) == {"f1": "FORA", "f2": "JA LIDO"}      # a informação não se perde
