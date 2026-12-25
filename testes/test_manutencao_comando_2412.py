"""A manutenção preditiva do Comandante, do Espião e do Interceptador (24/12/2026). Cada seção é um achado medido na produção.

1. O livro voado espera 30 minutos (R26). Em 7 dias, 54% dos 1.867 voos voltavam ao mesmo livro em menos de 30 minutos: só o livro esgotado era
   segurado, e a volta seguinte começava pelos que tinham acabado de pousar. A vaga fica para os outros livros da fila e, sem eles, o tempo é do
   Espião (R55).
2. O trecho tem de falar do item (R31). A IA copiava «as inscrições seguem até 31 de agosto» como «Prazo de recurso»: o item parecia cumprido e
   saía da lista do que o Claude no Chrome deve buscar. As já gravadas são contestadas, uma vez; a leitura do Claude vale sempre.
3. A certidão diz de onde saiu (R62): 39% das de dezembro não tinham documento, e o documento do Interceptador junta as páginas de até 8
   endereços com um endereço só. A certidão leva a assinatura do documento e o endereço da página.
4. A IA local só lê o que ainda falta. 26% dos pedidos dela (436 de 1.655 em 7 dias) esgotavam o tempo, mais quanto mais itens pediam, e 15% dos
   itens pedidos já tinham sido achados no mesmo voo ou são os que o regime do livro dispensa (R60). A Sala contava 6 dos 52 esgotados do dia.
5. A área, a esfera e a modalidade são perguntadas à IA. O extrator do Interceptador aceitava a primeira palavra da lista dele em qualquer parte da
   página, até no menu («Secretaria de Cultura»), e fechava o item: contra o Claude no Chrome, acertou 7 de 37 áreas, 7 de 17 esferas e 9 de 38
   modalidades. Sem a resposta da IA, o Cartório lê os três no mesmo documento. A área e a esfera estão entre os 5 dados que todo livro tem de ter (R26).
6. A vaga de leitura do Espião é da página aberta (R55). Em 7 dias, 53% das pistas das 8 vagas eram recusadas sem ler (governo, domínio já vigiado,
   livro que já existe), e o Brave, desde 07/12, devolve endereço que não abre («/…»): ele enchia a busca e a rota seguinte nem era consultada.
7. O aprendizado conta o que aconteceu. A rede dava por acerto o passo do Interceptador sem item nenhum, se qualquer certidão do livro viesse depois
   (44% dos acertos; R47); a autorização do voo valia 1 quando ele abria uma página, e não o destino do livro (R57); e o curador das skills só via
   sucesso na recompensa 1, e gravou 1.246 vezes em 30 dias a mesma proposta falsa, com o número mudado (R24)."""

import json
import random
import sqlite3
import sys
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import msgspec
import pytest
from conftest import AGORA, ev
from test_linha_cartorio import livro

from eldorado.base.aprendizado.avaliar import avaliar
from eldorado.base.aprendizado.curador import curar, evidencia
from eldorado.base.cartorio import auditoria
from eldorado.base.cartorio.analise_externa import gerar_lote
from eldorado.base.cartorio.cartorio import Cartorio
from eldorado.base.cerebro import pilotos_permanentes as PP
from eldorado.base.cerebro.encaminhamento import Encaminhamento
from eldorado.base.cerebro.rede import RedeNeural
from eldorado.base.missao import itens as I
from eldorado.base.missao.oportunidades import MissaoOportunidades
from eldorado.base.nucleo import ia
from eldorado.base.nucleo.contratos import Achado
from eldorado.base.nucleo.eventos import Diario, ler
from eldorado.base.painel import sala
from eldorado.motores.descoberta.metabusca import Metabusca
from eldorado.motores.descoberta.pistas import Pista
from eldorado.motores.pilotos import interceptador as M
from eldorado.motores.pilotos.espiao import Espiao


# --------------------------------------------------------------------------------- 1. o livro voado espera 30 minutos (R26)
class _Parar(threading.Event):
    """As esperas do laço encurtadas: o ensaio roda em milésimos."""

    def wait(self, timeout=None):
        return super().wait(min(timeout or 0.0, 0.01))


def _voo_de_ensaio(monkeypatch, tmp_path, encaminhar):
    """O voo de verdade, com o livro, a autorização do Comandante e o encaminhamento de ensaio."""
    monkeypatch.setattr(PP, "ENVIADOS_AO_CHROME", {})
    monkeypatch.setattr("eldorado.motores.pilotos.interceptador.carregar",
                        lambda con, ids: [SimpleNamespace(id=i, titulo=f"Edital {i}", faltam=["Valor"]) for i in ids])
    monkeypatch.setattr("eldorado.base.comandante.pilotos.autorizar", lambda *a, **k: {"alvo": k.get("alvo")})
    ctx = {"con": None, "dados": tmp_path, "diario": SimpleNamespace(emitir=lambda *a: None), "enc": SimpleNamespace(encaminhar=encaminhar, interceptador=None)}

    class Vaga:
        def __init__(self, dados=None, eventos=None, k=0):
            self.k, self.feitos, self.ctx = k, 0, None

        def contexto(self):
            return ctx

        def fechar(self):
            pass

    return Vaga


def _laco(monkeypatch, tmp_path, vagas, fila, encaminhar, ate):
    """O laço de verdade do Interceptador (a volta, as vagas e o reabastecimento) até a condição e mais meio segundo: se o Espião o espera, e o que
    ele disse."""
    dito = []
    monkeypatch.setattr(PP, "_Vaga", _voo_de_ensaio(monkeypatch, tmp_path, encaminhar))
    monkeypatch.setattr(PP, "paralelos_agora", lambda: vagas)
    monkeypatch.setattr(PP, "_contexto", lambda dados, diario: (dados, sqlite3.connect(":memory:"), None, None))
    monkeypatch.setattr("eldorado.motores.pilotos.interceptador.fila", fila)
    sqlite3.connect(tmp_path / "biblioteca.db").close()                        # o reabastecimento lê a fila por outra conexão
    parar = _Parar()
    diario = SimpleNamespace(pasta=tmp_path, emitir=lambda tipo, modulo, dados: dito.append(dados))
    fio = threading.Thread(target=PP.voar_interceptador, args=(tmp_path, diario, parar), daemon=True)
    fio.start()
    try:
        limite = time.monotonic() + 10
        while not ate() and time.monotonic() < limite:
            time.sleep(0.01)
        time.sleep(0.5)                                                          # as voltas seguintes: é nelas que o livro voltava
        return PP.INTERCEPTADOR_COM_FILA.is_set(), [d["motivo"] for d in dito if d.get("marcador") == "piloto:interceptador"]
    finally:
        parar.set()
        fio.join(5)


@pytest.mark.parametrize("fim", ["interceptador · plano de voo (3 passos, 1 achados)", "interceptador · adiado (o orçamento da passagem)",
                                 "motor sites-do-terceiro-setor", None])
def test_todo_livro_voado_espera_30_minutos(monkeypatch, tmp_path, fim):
    def encaminhar(lv, ate):
        if fim is None:
            raise RuntimeError("o site derrubou o voo")
        return fim, None

    vaga = _voo_de_ensaio(monkeypatch, tmp_path, encaminhar)()
    if fim is None:
        with pytest.raises(RuntimeError):
            PP._voo_interceptador(vaga, threading.Event(), "L-voado", None, 10)
    else:
        PP._voo_interceptador(vaga, threading.Event(), "L-voado", None, 10)
    pouso = PP.ENVIADOS_AO_CHROME["L-voado"]
    assert "L-voado" in PP._aguardando_chrome(pouso + 29 * 60) and "L-voado" not in PP._aguardando_chrome(pouso + 31 * 60)


def test_a_vaga_liberada_vai_para_o_outro_livro_da_fila_e_depois_para_o_espiao(monkeypatch, tmp_path):
    voados, na_fila = [], [("L-1", False), ("L-2", False), ("L-de-antes", True)]     # o de antes voou há 10 minutos, noutro processo: a Biblioteca o diz

    def encaminhar(lv, ate):
        voados.append(lv.id)
        if lv.id == "L-2":
            na_fila.insert(2, ("L-novo", False))                                 # chega à preparação enquanto os outros voam
        return "interceptador · plano de voo (3 passos, 1 achados)", None

    fila = lambda con, hoje: [SimpleNamespace(id=i, recente=r) for i, r in na_fila]  # noqa: E731
    com_fila, dito = _laco(monkeypatch, tmp_path, 1, fila, encaminhar, lambda: "L-novo" in voados and not PP.INTERCEPTADOR_COM_FILA.is_set())
    assert voados == ["L-1", "L-2", "L-novo"]                                    # cada um uma vez, e nunca o voado há menos de 30 minutos
    assert not com_fila                                                          # sem outro livro, o Espião não espera o Interceptador
    assert dito[-1] == "aguardando: 4 livro(s) na fila, todos voados há menos de 30 minutos"               # a Sala mostra o sinal: ele diz a verdade


def test_a_fila_vazia_continua_a_dizer_que_esta_vazia(monkeypatch, tmp_path):
    leituras = []
    _, dito = _laco(monkeypatch, tmp_path, 1, lambda con, hoje: leituras.append(1) or [], None, lambda: len(leituras) > 1)
    assert set(dito) == {"aguardando: a fila de livros está vazia"}


def test_a_hora_adiante_do_relogio_nao_segura_o_livro(gravador, bancos):
    """A tentativa gravada por uma máquina com o relógio adiantado: o livro ficaria sem voo até essa hora chegar."""
    from datetime import datetime, timedelta, timezone

    from eldorado.motores.pilotos.interceptador import fila
    agora, evs = datetime.now(timezone.utc), []
    for lid, minutos in (("L-agora-ha-pouco", -10), ("L-antes", -40), ("L-adiante", 90 * 24 * 60)):
        em = (agora + timedelta(minutes=minutos)).isoformat(timespec="seconds")
        evs += [*livro(lid, "preparacao", itens=["Objeto"]), ev("tentativa.registrada", livro_id=lid, fase="preparacao", ferramenta="abordagem 12",
                                                                 numero=1, em=em, resultado="{}", proxima_em=None)]
    assert gravador.aplicar(evs).ok
    na_fila = {lv.id: lv.recente for lv in fila(bancos["biblioteca"], agora.date().isoformat())}
    assert na_fila == {"L-agora-ha-pouco": True, "L-antes": False, "L-adiante": False}


def test_o_reabastecimento_nao_traz_o_livro_voado_ha_pouco(monkeypatch, tmp_path):
    voados, leituras, solta = [], [], threading.Event()

    def encaminhar(lv, ate):
        voados.append(lv.id)
        if lv.id == "L-longo":
            solta.wait(5)                                                        # o voo longo segura a volta aberta, com duas vagas livres
        return "interceptador · plano de voo (3 passos, 1 achados)", None

    def fila(con, hoje):
        leituras.append(1)
        PP._marcar_enviado("L-da-volta-anterior")                                # voou na volta anterior, e a Biblioteca ainda não o mostra
        livros = [("L-longo", False)] + ([("L-da-volta-anterior", False), ("L-novo", False), ("L-de-antes", True)] if len(leituras) > 1 else [])
        return [SimpleNamespace(id=i, recente=r) for i, r in livros]

    try:
        _laco(monkeypatch, tmp_path, 3, fila, encaminhar, lambda: "L-novo" in voados)
        assert sorted(voados) == ["L-longo", "L-novo"]                           # as duas vagas correm juntas: a ordem não importa
    finally:
        solta.set()


# --------------------------------------------------------------------------------- 2. o trecho tem de falar do item
HOJE = date(2026, 12, 24)
INSCRICAO = "As inscrições já estão abertas e seguem até 31 de agosto de 2027"
RECURSO = "O prazo para interposição de recurso é de 5 (cinco) dias úteis"
MOSTRA = "A mostra fica aberta ao público até 3 de março"


def test_a_ia_nao_certifica_o_prazo_de_inscricao_como_prazo_de_recurso():
    propostas = [("Prazo de recurso", "31 de agosto de 2027", INSCRICAO, False), ("Prazo de recurso", "5 dias úteis", RECURSO, True),
                 ("Prazo de recurso", "3 dias", "Os interessados poderão recorrer em até 3 dias", True),
                 ("Prazo de recurso", "5 dias úteis", "Prazo de 05 (cinco) dias úteis após a divulgação do resultado preliminar", True),
                 ("Prazo de recurso", "7 dias", "Os selecionados terão 7 dias após a divulgação dos resultados para assinar o termo", False),
                 ("Resultado", "30/11/2027", "A mostra termina em 30/11/2027", False),
                 ("Resultado", "30/09/2027", "Divulgação do resultado final: 30/09/2027", True),
                 ("Resultado", "20 de novembro", "O julgamento das propostas será nos dias 19 e 20 de novembro", True)]
    pagina = "Do resultado e dos recursos. " + ". ".join(p[2] for p in propostas)
    for item, valor, trecho, aceita in propostas:
        resposta = {"itens": [{"item": item, "valor": valor, "trecho": trecho, "pagina": 1}]}
        modelo = SimpleNamespace(url="", disponivel=lambda: True, pedir=lambda *a, r=resposta, **k: (r, ia.Uso("comprovar")))
        aceitos, uso = ia.comprovar(modelo, [item], [pagina], "Edital", I.DOZE)
        assert (list(aceitos), uso.recusas) == (([item], []) if aceita else ([], [f"{item}: o trecho não fala do item"])), trecho


def test_so_a_certidao_automatica_cai_pelo_trecho():
    caem = {f: auditoria.trecho_de_outro_assunto("Prazo de recurso", "31 de agosto de 2027", INSCRICAO, f) for f in ("certificacao", *I.LEU_O_EDITAL, *I.FASES_VALIDADAS)}
    assert [f for f, motivo in caem.items() if motivo] == ["certificacao"]


@pytest.mark.parametrize("fase", I.LEU_O_EDITAL)
def test_a_resposta_de_quem_leu_o_edital_e_reaberta_uma_vez_so(gravador, bancos, diario, tmp_path, fase):
    """A resposta por extenso que a régua de formato contestou volta a valer (CAR-11). Contestada em seguida pelo trecho, ela seria reaberta e
    contestada em toda passagem."""
    b, resposta = bancos["biblioteca"], "conforme o cronograma do edital"
    evs = [e for e in livro("L", "analise externa") if e.dados.get("item") != "Prazo de recurso"]
    evs += [ev("certidao.gravada", livro_id="L", item="Prazo de recurso", valor=resposta, trecho=INSCRICAO, pagina=1, fase=fase, situacao="contestado", em=AGORA),
            ev("livro.decupado", livro_id="L", validacao="aprovado", validado_em="2099-01-01T00:00:00+00:00")]
    assert gravador.aplicar(evs).ok
    emitidos = []
    for _ in range(2):
        auditoria.aplicar(list(auditoria.auditar(b, HOJE, auditoria.pendentes(b))), diario)
        lidos = [e for e in ler(tmp_path / "eventos") if e.tipo == "certidao.contestada"]
        emitidos.append(len(lidos) - sum(emitidos))
        assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
        assert b.execute("SELECT situacao FROM certidao WHERE valor = ?", (resposta,)).fetchone()[0] == "comprovado"
    assert emitidos == [1, 0]                                                                      # reaberta na primeira passagem, e pronto


def test_o_prazo_de_recurso_gravado_do_prazo_de_inscricao_volta_a_faltar(gravador, bancos, diario, tmp_path):
    b, evs = bancos["biblioteca"], []
    casos = {"IA": ("Prazo de recurso", "31 de agosto de 2027", INSCRICAO, "certificacao"),
             "MOSTRA": ("Resultado", "3 de março", MOSTRA, "certificacao"),                       # a data sem ano não é reaberta em seguida
             "CERTA": ("Prazo de recurso", "5 dias úteis", RECURSO, "certificacao"),
             "CHROME": ("Prazo de recurso", "31 de agosto de 2027", INSCRICAO, "verificacao externa")}
    for lid, (item, valor, trecho, fase) in casos.items():
        evs += [e for e in livro(lid, "analise externa") if e.dados.get("item") != item]
        evs += [ev("certidao.gravada", livro_id=lid, item=item, valor=valor, trecho=trecho, pagina=1, fase=fase, situacao="comprovado", em=AGORA),
                ev("livro.decupado", livro_id=lid, validacao="aprovado", validado_em="2099-01-01T00:00:00+00:00")]        # todos já conferidos
    assert gravador.aplicar(evs).ok
    assert auditoria.pendentes(b) == {"IA", "MOSTRA"}                                             # só eles são conferidos de novo
    res = list(auditoria.auditar(b, HOJE))
    assert {r.livro for r in res if r.contestadas} == {"IA", "MOSTRA"}
    auditoria.aplicar(res, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert {x["livro_id"]: x["faltam"] for x in gerar_lote(b, HOJE)["livros"]} == {
        "IA": ["Prazo de recurso"], "MOSTRA": ["Resultado"], "CERTA": [], "CHROME": []}            # o Claude volta a buscar o item
    assert auditoria.pendentes(b) == set()                                                        # uma vez só


# --------------------------------------------------------------------------------- 3. a certidão diz de que documento e de que página saiu
def _livro_do_voo(**dados):
    return M.Livro(**{"id": "L-1", "titulo": "Edital de fomento à cultura", "orgao": "Secult", "link_oficial": "https://goias.gov.br/edital",
                      "link_divulgacao": None, "estrela": "sem", "fim": None, "certidoes": {}, "tentadas": set(), **dados})


def _interceptador(lidos, ia_=None):
    """O Interceptador com a leitura de ensaio: o endereço → o texto de cada página dele."""
    it = M.Interceptador.__new__(M.Interceptador)
    it.ia = ia_
    it._ler = lambda u, **k: (u, SimpleNamespace(paginas=[SimpleNamespace(texto=t) for t in lidos[u]], alertas=[], dados={}), b"") if u in lidos else None
    return it


def _ao_cartorio(achado, gravador, bancos, diario, tmp_path):
    """O achado do voo entregue, gravado e certificado, como na passagem."""
    entrega = Encaminhamento.__new__(Encaminhamento)
    entrega.diario = diario
    item = entrega._entregar(achado, "interceptador")
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    Cartorio(bancos["biblioteca"], MissaoOportunidades(), diario).processar([item])
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok


def test_a_certidao_leva_o_documento_e_o_endereco_da_pagina(gravador, bancos, diario, tmp_path):
    assert gravador.aplicar(livro("L-1", "preparacao", itens=[])).ok
    lidos = {"https://goias.gov.br/noticia": ["A Secretaria de Cultura abriu o edital de fomento."],
             "https://goias.gov.br/edital.pdf": ["O resultado final será publicado em 15/12/2099.", "", "O valor total é de R$ 500.000,00."]}   # a 2 em branco
    achado = _interceptador(lidos)._achado(_livro_do_voo(), 1, ["https://goias.gov.br/fora-do-ar", *lidos])
    assert achado.documento["url"] == "https://goias.gov.br/noticia"                              # um endereço que foi lido
    _ao_cartorio(achado, gravador, bancos, diario, tmp_path)
    certidoes = {r[0]: tuple(r[1:]) for r in bancos["biblioteca"].execute(
        "SELECT c.item, d.sha256, c.justificativa FROM certidao c LEFT JOIN documento d ON d.id = c.documento_id WHERE c.item IN ('Valor', 'Resultado')")}
    assert "Valor" in achado.dados["itens"] and "Resultado" not in achado.dados["itens"]           # um do extrator, outro do Cartório
    assert certidoes == {"Valor": (achado.documento["sha256"], "lido em https://goias.gov.br/edital.pdf#page=3"),
                         "Resultado": (achado.documento["sha256"], "lido em https://goias.gov.br/edital.pdf")}
    assert Path("eldorado/base/painel/pagina/dashboard.html").read_text(encoding="utf-8").count("/^lido em (http") == 2       # a ficha abre a página
    from eldorado.base.cartorio.certificacao import endereco_da_pagina
    assert endereco_da_pagina(["https://x.org/Edital 2.pdf#page=3"], 1) == {"justificativa": "lido em https://x.org/Edital%202.pdf#page=3"}   # ela lê até o espaço


def test_o_documento_que_nao_esta_no_banco_nao_derruba_a_certidao(gravador, bancos, diario, tmp_path):
    assert gravador.aplicar(livro("L-1", "preparacao", itens=[])).ok
    achado = _interceptador({"https://goias.gov.br/edital": ["O valor total é de R$ 500.000,00."]})._achado(_livro_do_voo(), 1, ["https://goias.gov.br/edital"])
    Cartorio(bancos["biblioteca"], MissaoOportunidades(), diario).processar([msgspec.to_builtins(achado)])
    aplicado = gravador.aplicar([e for e in ler(tmp_path / "eventos") if e.tipo == "certidao.gravada"])
    assert not aplicado.recusados and bancos["biblioteca"].execute("SELECT COUNT(*) FROM certidao WHERE item = 'Valor'").fetchone()[0] == 1


# --------------------------------------------------------------------------------- 4. a IA só lê o que ainda falta
def test_o_item_ja_achado_no_voo_nao_e_pedido_de_novo():
    passos = {12: {"Valor": "R$ 10.000,00", "Resultado": "no site da secretaria"}, 1: {"Resultado": "15/12/2099"}, 9: {}, 6: {}}
    it, pedidos = M.Interceptador.__new__(M.Interceptador), []
    it.plano_de_voo = lambda lv, pref=None: [(12, ["Valor", "Resultado"]), (1, ["Valor", "Resultado"]), (9, ["Valor", "Resultado"]), (6, ["Anexos"])]

    def investigar(lv, ordem, ate=None, para=None):
        pedidos.append((ordem[0], para, {"Valor", "Resultado"} & set(lv.faltam)))
        itens = {i: {"valor": v, "trecho": v, "pagina": 1} for i, v in passos[ordem[0]].items()}
        return {"achado": Achado(id=f"a{ordem[0]}", motor="interceptador", encontrado_em="2026-12-24", link_divulgacao="https://x", titulo="t", dados={"itens": itens})}

    it.investigar = investigar
    it.voar(_livro_do_voo())
    assert pedidos == [(12, ["Valor", "Resultado"], {"Valor", "Resultado"}),
                       (1, ["Resultado"], {"Resultado"}),                                         # a auditoria recusa o resultado sem data: segue faltando
                       (6, ["Anexos"], set())]                                                    # o 9 só buscava o que o voo já trouxe


@pytest.mark.parametrize("titulo, tipo, regime, fora", [
    ("Patrocínio do Instituto Exemplo a projetos sociais", None, "patrocinio_privado", {"Prazo de recurso"}),
    ("Lei estadual de incentivo à cultura", "mecanismo", "mecanismo", {"Prazo de inscrição", "Resultado", "Prazo de recurso", "Valor"}),
    ("Edital de credenciamento de oficineiros", None, "fluxo_continuo", set())])                 # 29 dos 79 de dezembro tinham prazo: é buscado (R26)
def test_o_item_que_o_regime_dispensa_nao_e_buscado(gravador, bancos, titulo, tipo, regime, fora):
    evs = [ev("livro.criado", id="L-P", missao="oportunidades", chave="k-p", titulo=titulo, orgao="Instituto Exemplo", uf="GO",
              link_oficial="https://instituto.org.br/edital", estrela="sem", selo_livro="sem", informacoes_validadas=0, situacao="em trabalho",
              criado_em=AGORA, atualizado_em=AGORA),
           ev("livro.decupado", livro_id="L-P", inscricao_fim="2099-01-01", validacao="aprovado", origem="confirmado", validado_em=AGORA, tipo_livro=tipo),
           ev("livro.passagem", livro_id="L-P", de=None, para="preparacao", em=AGORA, autorizado_por="regencia", motivo="t")]
    assert gravador.aplicar(evs).ok
    na_fila, no_voo = M.fila(bancos["biblioteca"], "2026-12-24"), M.carregar(bancos["biblioteca"], ["L-P"])
    assert [(lv.id, lv.regime, lv.recente) for lv in (*na_fila, *no_voo)] == [("L-P", regime, False)] * 2
    assert all(set(I.DOZE) - set(lv.faltam) == fora for lv in (*na_fila, *no_voo))


def test_a_sala_conta_todo_o_tempo_esgotado_da_ia(gravador, bancos, tmp_path):
    em = datetime.now(timezone.utc).isoformat()
    esgotou = json.dumps({"ia": {"indisponivel": "ReadTimeout", "extratores": ["Valor"]}})
    assert gravador.aplicar([*livro("L-1", "preparacao"),
                             ev("tentativa.registrada", livro_id="L-1", fase="preparacao", ferramenta="ia pendente · abordagem 1", numero=1, em=em, resultado=esgotou),
                             ev("tentativa.registrada", livro_id="L-1", fase="preparacao", ferramenta="abordagem 1", numero=1, em=em, resultado=esgotou),
                             ev("medicao.registrada", marcador="missao:interceptador", nivel="componente", em=em, valor=1, motivo="{}")]).ok
    m = next(x for x in sala.montar(bancos["biblioteca"], bancos["cerebro"], tmp_path, [])["instrumentos"] if x["id"] == "pi_missoes")
    assert "IA com tempo estourado 2" in m["motivo"] and "itens pelos extratores 2" in m["motivo"], m["motivo"]


# --------------------------------------------------------------------------------- 5. a área, a esfera e a modalidade são perguntadas à IA
@pytest.mark.parametrize("a_ia_responde", [True, False])
def test_a_area_a_esfera_e_a_modalidade_sao_da_ia_e_na_falta_dela_do_cartorio(a_ia_responde, monkeypatch, gravador, bancos, diario, tmp_path):
    menu = "Menu: Prêmio 2019 | Secretaria de Cultura | Município de Belém"
    edital = "Edital de apoio a projetos de educação, com termo de fomento. O Instituto Exemplo é uma instituição privada. As inscrições vão até 10/03/2099."
    valem = {"Área de atuação": "educação", "Esfera": "privada", "Modalidade": "termo de fomento"}
    texto = f"{menu}\n{edital}" if a_ia_responde else f"{edital}\n{menu}"                   # o Cartório fica com a primeira menção, até a do menu
    lidos = {i: {"valor": v, "trecho": edital[:61], "pagina": 1} for i, v in valem.items()} if a_ia_responde else {}
    pedidos = []
    monkeypatch.setattr(ia, "comprovar", lambda modelo, faltam, *a: (pedidos.append(faltam), (lidos, SimpleNamespace(segundos=1, propostas=0, aceitas=0, recusas=[])))[1])
    assert gravador.aplicar(livro("L-1", "preparacao", itens=[])).ok
    achado = _interceptador({"https://instituto.org.br/edital": [texto]}, object())._achado(_livro_do_voo(), 1, ["https://instituto.org.br/edital"])
    assert "Prazo de inscrição" in achado.dados["itens"] and "Prazo de inscrição" not in pedidos[0]         # a data tem forma fixa: segue com o extrator
    assert set(valem) <= set(pedidos[0]) and set(valem) & set(achado.dados["itens"]) == set(lidos)          # a IA é perguntada pelos três, e só ela os dá no voo
    _ao_cartorio(achado, gravador, bancos, diario, tmp_path)
    assert dict(bancos["biblioteca"].execute("SELECT item, valor FROM certidao WHERE item IN ('Área de atuação', 'Esfera', 'Modalidade')")) == valem


# --------------------------------------------------------------------------------- 6. a vaga de leitura do Espião é da página aberta (R55)
def test_a_pista_sem_endereco_nao_toma_o_lugar_da_rota_seguinte(monkeypatch):
    por_rota = {"yahoo": [], "brave": [f"/url?q=edital&n={i}" for i in range(10)], "duckduckgo": ["https://instituto.org.br/edital"], "auto": []}
    buscador = SimpleNamespace(text=lambda termos, region, max_results, backend: [{"title": "Edital", "href": u} for u in por_rota[backend]])
    monkeypatch.setitem(sys.modules, "ddgs", SimpleNamespace(DDGS=lambda: buscador))
    pistas, relato = Metabusca(buscar=None, marginalia=None, tematicas=False).consultar("edital para associações", 10)
    assert [p.link for p in pistas] == ["https://instituto.org.br/edital"], relato
    assert "ddgs-brave: 0 pista(s), 0 nova(s); 10 sem endereço (ex.: /url?q=edital&n=0)" in relato        # o turno conta zero e mostra o que veio


def test_a_pista_recusada_sem_ler_nao_gasta_a_vaga_do_espiao(tmp_path):
    abertas = []

    def ler_pagina(url):
        abertas.append(url)
        if url == boas[2]:
            return None                                                                                   # a página que não abre gasta a vaga: foi pedida
        return "Edital de apoio", "Edital de seleção de projetos: inscrições abertas para organizações da sociedade civil sem fins lucrativos."
    recusadas = [f"https://www.cidade{i}.go.gov.br/edital" for i in range(8)]                            # governo: território dos motores
    boas = [f"https://instituto{i}.org.br/edital" for i in range(12)]
    pistas = [Pista(titulo="Edital", link=u, origem="busca") for u in recusadas + boas]
    m = Espiao(tmp_path / "cerebro.db", lambda q: (pistas, ["ddgs-yahoo: 20 pista(s), 20 nova(s)"]), ler_pagina, rnd=random.Random(1)).missao()
    assert abertas == boas[:8] and [a.link_oficial for a in m["achados"]] == [u for u in boas[:8] if u != boas[2]]   # o teto segue de 8 páginas por missão


# --------------------------------------------------------------------------------- 7. o aprendizado conta o que aconteceu (R47, R57 e R24)
def _passo(livro_id, abordagem, em, pendente="", **resultado):
    return ev("tentativa.registrada", livro_id=livro_id, fase="preparacao", ferramenta=f"{pendente}abordagem {abordagem}", numero=1, em=em,
              resultado=json.dumps({"faltam": ["Valor"], **resultado}))


def test_a_rede_aprende_a_acao_pelo_item_que_o_proprio_passo_trouxe(gravador, bancos):
    com_item = {12: {"documentos": 3, "ia": {"aceitas": 2}}, 1: {"documentos": 1, "ia": {"indisponivel": "ReadTimeout", "extratores": ["Valor"]}}}
    sem_item = {3: {"documentos": 2, "ia": {"aceitas": 0, "recusas": ["Valor: fora do texto"]}}, 6: {"documentos": 0, "ia": None}, 4: {"sem material": True}}
    evs = []
    for i in range(40):
        evs += livro(f"L-{i}", "preparacao", itens=[])
        evs += [_passo(f"L-{i}", n, "2026-10-15T10:00:00+00:00", **r) for n, r in (com_item | sem_item).items()]
        evs.append(ev("certidao.gravada", livro_id=f"L-{i}", item="Valor", valor="R$ 10.000,00", trecho="R$ 10.000,00", pagina=1, fase="certificacao",
                      situacao="comprovado", em="2026-10-20T12:00:00+00:00"))                          # veio depois, e não se sabe de quem
        evs.append(ev("veredito.gravado", livro_id=f"L-{i}", origem="chrome", decisao="valido", em=AGORA))
    assert gravador.aplicar(evs).ok
    rede = RedeNeural.treinar(bancos["biblioteca"], bancos["cerebro"])
    notas = {n: rede.nota_acao(f"abordagem {n}", {"link_oficial": "https://x.org/e", "estrela": "sem", "faltam": ["Valor"]}) for n in com_item | sem_item}
    assert min(notas[n] for n in com_item) > 0.6 and max(notas[n] for n in sem_item) < 0.4, notas


def test_a_autorizacao_do_voo_vale_o_destino_do_livro_e_so_se_ele_trouxe_item(gravador, bancos, tmp_path):
    agora, item, nada = datetime.now(timezone.utc), {"documentos": 1, "ia": {"aceitas": 1}}, {"documentos": 1, "ia": {"aceitas": 0}}
    do_extrator = {"pendente": "ia pendente · ", "documentos": 1, "ia": {"indisponivel": "ReadTimeout", "extratores": ["Valor"]}}
    voos = [("L-item", 5, 4.8, item), ("L-nada", 5, 4.8, nada), ("L-esteira", 30, 29.8, item), ("L-tarde", 30, 25, item),      # a decisão e o passo, em
            ("L-tres-voos", 5, 4.8, nada), ("L-tres-voos", 4.2, 4, do_extrator), ("L-tres-voos", 3.4, 3.2, nada)]              # horas atrás
    horas = {(agora - timedelta(hours=decidiu)).isoformat(): decidiu for _, decidiu, *_ in voos}
    evs = [e for lid in {v[0] for v in voos} for e in livro(lid, "preparacao" if lid == "L-esteira" else "arquivo")]
    for n, (lid, decidiu, passou, resultado) in enumerate(voos):
        evs += [_passo(lid, n + 1, (agora - timedelta(hours=passou)).isoformat(), **resultado),
                ev("comandante.decidiu", em=(agora - timedelta(hours=decidiu)).isoformat(), etapa="interceptador", acao="investigar o livro", alvo=lid, motivo="t")]
    assert gravador.aplicar(evs).ok

    def recompensas(volta):
        pasta = tmp_path / f"avaliar-{volta}"
        avaliar(tmp_path, Diario(pasta, "a"), agora)
        evs = [e for e in ler(pasta) if e.tipo == "comandante.avaliada"]
        assert gravador.aplicar(evs).ok
        return {(e.dados["alvo"], horas[e.dados["em"]]): e.dados["recompensa"] for e in evs}
    # o arquivo vale 0,5; o livro ainda na esteira espera o destino; o passo de outro voo não avalia a decisão, mesmo 48 minutos depois
    assert recompensas(1) == {("L-item", 5): 0.5, ("L-nada", 5): 0.0, ("L-tarde", 30): None,
                              ("L-tres-voos", 5): 0.0, ("L-tres-voos", 4.2): 0.5, ("L-tres-voos", 3.4): 0.0}
    assert recompensas(2) == {}
    assert gravador.aplicar([ev("livro.passagem", livro_id="L-item", de="arquivo", para="farol", em=AGORA, autorizado_por="regencia")]).ok
    assert recompensas(3) == {("L-item", 5): 1.0}                              # o destino mudou, a recompensa muda


def test_a_revisao_da_decisao_do_espiao_nao_esquece_a_missao_e_conta_o_dia_de_brasilia(gravador, bancos, tmp_path):
    """R48 e R57 (25/12/2026): a missão sem achado virava acerto na revisão do dia seguinte, pelos achados das outras missões da família (99,9%
    de acerto no mês, onde eram 11%); e a missão das 21h à meia-noite de Brasília procurava os achados no dia seguinte ao deles."""
    casos = {  # (família, decisão): (missão, achados dela, a nota)
        ("trouxe", "2026-12-10T01:00:00+00:00"): ("2026-12-10T01:20:00+00:00", 2, 1.0),                 # 22h do dia 9 em Brasília
        ("trouxe", "2026-12-10T05:00:00+00:00"): ("2026-12-10T05:10:00+00:00", 0, 0.0),                 # a missão não achou nada
        ("no dia 11", "2026-12-10T01:00:00+00:00"): ("2026-12-10T01:20:00+00:00", 1, 0.0),              # as 24 h acabam às 22h do dia 10
        ("não voou", "2026-12-10T05:00:00+00:00"): ("2026-12-10T08:00:00+00:00", 1, None)}
    b, c = bancos["biblioteca"], bancos["cerebro"]
    assert gravador.aplicar([*livro("L-farol", "analise externa"), ev("livro.passagem", livro_id="L-farol", de="analise externa", para="farol", em=AGORA,
                                                                      autorizado_por="regencia")]).ok
    b.executemany("INSERT INTO achado(id, motor, encontrado_em, link_divulgacao, titulo, dados, decisao, livro_id) VALUES (?, 'espiao', ?, 'https://x', 't', ?, "
                  "'aceito', 'L-farol')", [("a1", "2026-12-09", '{"familia": "trouxe"}'), ("a2", "2026-12-11", '{"familia": "no dia 11"}'),
                                           ("a3", "2026-12-10", '{"familia": "não voou"}')])
    c.executemany("INSERT INTO espiao_missao(em, familia, achados) VALUES (?, ?, ?)", [(em, familia, n) for (familia, _), (em, n, _) in casos.items()])
    b.commit()
    c.commit()
    assert gravador.aplicar([ev("comandante.decidiu", em=em, etapa="espiao", acao="voar", alvo=familia, motivo="t") for familia, em in casos]).ok

    def recompensas(volta):
        pasta = tmp_path / f"avaliar-{volta}"
        avaliar(tmp_path, Diario(pasta, "a"), datetime(2026, 12, 13, 12, tzinfo=timezone.utc))
        evs = [e for e in ler(pasta) if e.tipo == "comandante.avaliada"]
        assert gravador.aplicar(evs).ok
        return {(e.dados["alvo"], e.dados["em"]): e.dados["recompensa"] for e in evs}
    assert recompensas(1) == {k: nota for k, (*_, nota) in casos.items()}
    assert recompensas(2) == {}                                                # a revisão usa a mesma régua: nada muda
    b.execute("UPDATE passaporte SET fase = 'arquivo' WHERE livro_id = 'L-farol'")
    b.commit()
    assert recompensas(3) == {("trouxe", "2026-12-10T01:00:00+00:00"): 0.5}     # só a que trouxe acompanha o destino do livro


def test_o_curador_conta_a_recompensa_fracionada_e_propoe_uma_vez_por_skill(gravador, bancos, tmp_path):
    c, agora = bancos["cerebro"], datetime.now(timezone.utc)

    def decisoes(quais, etapa="coleta"):
        c.executemany("INSERT INTO comandante_decisao(em, etapa, acao, alvo, motivo, recompensa) VALUES (?, ?, 'decidir', ?, 't', ?)",
                      [(agora.isoformat(), etapa, alvo, rec) for alvo, rec in quais])
        c.commit()
    decisoes([(f"m{i}", (0.7, 0.5, 0.2, 0.0)[i % 4]) for i in range(100)])
    assert evidencia(c, bancos["biblioteca"], "decisoes:coleta")[:3] == (100, 50, 50)     # o arquivo é sucesso; o unido e o descartado, não
    c.execute("UPDATE comandante_decisao SET recompensa = 0")
    for volta in range(3):                                                     # agora rende pouco de verdade, e a contagem muda a cada passagem
        decisoes([(f"n{volta}", 0.0)])
        decisoes([(f"L-{volta}-{i}", 0.0) for i in range(30 * volta)], "interceptador")                                    # esta, só da segunda em diante
        curar(tmp_path, Diario(tmp_path / f"curar-{volta}", "a"), Path("skills"), agora=agora)
        assert gravador.aplicar(list(ler(tmp_path / f"curar-{volta}"))).ok
    propostas = [r[0] for r in c.execute("SELECT o_que FROM aprendizado_temporario WHERE modulo = 'curador'")]
    assert sorted(propostas) == ["a skill comandante-autorizar-interceptador rende pouco (0 sucessos em 30 usos avaliados): rever a rotina",
                                 "a skill comandante-decidir-coleta rende pouco (0 sucessos em 101 usos avaliados): rever a rotina"]
