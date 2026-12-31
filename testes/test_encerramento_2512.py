"""O encerramento e a volta dos livros, na ordem verdadeira da passagem (25/12/2026; R10, R13, R22, R27, R28, R44, R52).

Unir, organizar, expurgar e validar correm numa janela só: os quatro leem o mesmo banco, e nenhum vê o que o anterior acabou de decidir. Os ensaios de
antes aplicavam os eventos entre um nó e outro, e escondiam o que só aparece quando eles não chegam a tempo."""
import time
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import msgspec
import pytest
from conftest import AGORA, ev
from test_edicao_nova_2512 import NOVA, PASSADA, Linha, _certidao, _fonte, _nova, _programa
from test_linha_cartorio import livro
from test_selo_ao_encerrar_2512 import ABERTO, DEPOIS, FECHOU, PELO_PORTAO, _como, _expulsar, _publico, _veredito

from eldorado.base.cartorio import auditoria, resgate
from eldorado.base.cartorio.cartorio import no_cartorio
from eldorado.base.fluxo.definicao import carregar, resolver
from eldorado.base.missao import portao
from eldorado.base.nucleo.eventos import ler

HOJE = date.today()
FLUXO = carregar(Path(__file__).resolve().parents[1] / "workflows/passagem.toml")


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _janela(linha) -> list:
    """Os nós entre a aplicação do Cartório e a seguinte, pela ordem do fluxo, no mesmo diário: só no fim os eventos chegam ao banco."""
    ordem = FLUXO.ordem()
    nos = ordem[ordem.index("aplicar_cartorio") + 1:ordem.index("encaminhar")]
    assert nos == ["unir_repetidos", "organizar_livros", "atualizar_biblioteca", "auditar"]                 # mudou a ordem? estas travas mudam de sentido
    if auditoria.certificados_depois(linha.b):                              # na produção a passagem seguinte começa minutos depois; aqui, no mesmo segundo
        time.sleep(1.05)
    d = linha.diario()
    for n in nos:
        resolver(FLUXO.no(n).tipo)([], {"dados": str(linha.pasta)}, SimpleNamespace(diario=d))
    evs = list(ler(linha.pasta / f"no{linha.n}"))
    linha.gravar(evs)
    return evs


def _do_livro(evs, lid: str) -> list[str]:
    return [e.tipo for e in evs if lid in (e.dados.get("id"), e.dados.get("livro_id"), e.dados.get("livro_unido"))]


# ------------------------------------------------------------------------------- 1. o expurgo corre antes da validação que dá o selo
def test_o_livro_com_o_prazo_certificado_nao_sai_minutos_antes_de_ganhar_o_selo(linha):
    """Sai por «sem dados para o selo» o livro de que nada se sabe (R27). O encerrado com o prazo certificado tem o dado: a validação, que corre
    depois do expurgo na mesma janela, lhe dá o selo. Na chegada à produção sairiam 26 assim, seis deles para sempre (Acelen/AVSI, Prêmio FGV)."""
    for lid in ("prazo", "mudo", "recusado"):
        _publico(linha, lid, link=f"https://www.gov.br/cultura/edital-{lid}.pdf", prazo="encerrada")
    linha.gravar([_certidao("prazo", "Prazo de inscrição", f"até {FECHOU}"), _certidao("recusado", "Prazo de inscrição", "a definir"),
                  _certidao("mudo", "Objeto", "apoio a projetos comunitários")])
    for _ in range(3):
        evs = _janela(linha)
    assert {r[0] for r in linha.b.execute("SELECT id FROM livro WHERE situacao = 'excluido'")} == {"mudo", "recusado"}       # o prazo que não diz a data não conta
    assert _como(linha, "prazo")[1:] == ("arquivo", "sem", "prata") and _do_livro(evs, "prazo") == []


# ------------------------------------------------------------------------------- 2. duas informações do mesmo livro na mesma passagem
def test_a_segunda_informacao_da_passagem_ve_o_prazo_e_o_selo_da_primeira(linha):
    """A primeira certifica o prazo, que já encerrou: o livro vai ao arquivo com o selo. A segunda, sem prazo e pelo site de notícias, não via nada
    disso no banco: gravava por cima o selo de antes («sem») e devolvia o livro à preparação. 79 livros perderam o selo assim, em menos de um minuto,
    e depois saíram."""
    _publico(linha, "S", fase="preparacao")
    linha.gravar([_certidao("S", "Objeto", "seleção de projetos culturais")])
    titulo, link = "Edital de Cultura do Ministério S", "https://www.gov.br/cultura/edital-1.pdf"
    a = _fonte("1", HOJE - timedelta(days=40), "S", titulo=titulo, motor="interceptador", link=link)
    b = _fonte("2", None, "S", titulo=titulo, motor="interceptador", link="https://portaldenoticias.com.br/cultura/edital-do-ministerio-s",
               itens={"Requisitos": {"valor": "organizações da sociedade civil", "trecho": "podem participar organizações da sociedade civil", "pagina": 1}})
    linha.chegou(a, b)
    um, dois = linha.no(no_cartorio, [msgspec.to_builtins(x) for x in (a, b)])
    assert (um["prazo"], um["selo_livro"]) == (dois["prazo"], dois["selo_livro"]) == ("encerrada", "prata") and "Prazo de inscrição" not in dois["faltam"]
    assert _como(linha, "S")[1:] == ("arquivo", "sem", "prata")
    for _ in range(3):
        evs = _janela(linha)
    assert _como(linha, "S")[1:] == ("arquivo", "sem", "prata") and _do_livro(evs, "S") == []


# ------------------------------------------------------------------------------- 3. o reunido e o interrompido
def test_o_livro_reunido_nesta_passagem_nao_volta_ao_farol_no_mesmo_passo(linha):
    """O Prêmio Isabel Salgado foi reunido ao livro que estava no Farol e, na validação da mesma janela, voltou ele também ao Farol: o banco ainda
    não mostrava a união. Vale para a volta pelo prazo aberto e para a do que o Claude deu por válido."""
    for lid in ("FICA", "PRAZO", "VALIDO"):
        linha.gravar([*livro(lid, "analise externa" if lid == "FICA" else "arquivo", fim=ABERTO),
                      ev("livro.titulo", id=lid, titulo="Prêmio Alfa de Vôlei Comunitário 2026", atualizado_em=DEPOIS),
                      ev("livro.links", id=lid, link_divulgacao="https://fundoalfa.org.br/volei-2026", link_oficial="https://fundoalfa.org.br/volei-2026.pdf",
                         atualizado_em=DEPOIS)])
    linha.mover("FICA", "farol")
    linha.gravar([_veredito("VALIDO", "valido")])
    evs = _janela(linha)
    assert {e.dados["livro_unido"]: e.dados["livro_que_fica"] for e in evs if e.tipo == "livro.unido"} == {"PRAZO": "FICA", "VALIDO": "FICA"}
    assert [e.dados["livro_id"] for e in evs if e.tipo == "livro.passagem"] == []
    assert {lid: _como(linha, lid)[:2] for lid in ("FICA", "PRAZO", "VALIDO")} == {
        "FICA": ("transferido ao farol", "farol"), "PRAZO": ("unido", "arquivo"), "VALIDO": ("unido", "arquivo")}


def test_a_edicao_nova_interrompida_no_meio_abre_na_passagem_seguinte(linha):
    """A abertura são vários eventos; a queda entre a saída do arquivo e o prazo certificado trancava a edição para sempre, porque a saída já contava
    como «este prazo já abriu o livro». Completa, conta: o mesmo prazo não o abre duas vezes (R28)."""
    linha.gravar(_programa())
    linha.chegou(novo := _fonte())
    d = linha.diario()
    no_cartorio([msgspec.to_builtins(novo)], {"dados": str(linha.pasta)}, SimpleNamespace(diario=d))
    evs = list(ler(linha.pasta / f"no{linha.n}"))
    corte = next(i for i, e in enumerate(evs) if e.tipo == "livro.passagem" and e.dados["para"] == "recepcao")
    linha.gravar(evs[:corte + 1])
    linha.mover("P", "certificacao")
    linha.mover("P", "arquivo", auditoria.PRAZO_ENCERROU)                                                   # a passagem seguinte, sem o prazo novo, arquiva de novo
    linha.passagem(_fonte("2"))
    assert linha.ficha()[:3] == ("preparacao", "aberta", NOVA.isoformat())
    linha.mover("P", "arquivo", auditoria.PRAZO_ENCERROU)
    linha.gravar([ev("livro.datas", livro_id="P", inscricao_inicio=None, inscricao_fim=PASSADA.isoformat(), situacao_prazo="encerrada")])
    assert _nova(linha, _fonte("3")) is None


# ------------------------------------------------------------------------------- 4. o que sai por decisão sai uma vez, e fica fora
def test_a_prefeitura_de_outro_estado_que_o_claude_leu_sai_uma_vez_e_sem_vai_e_volta(linha):
    """O hospital de Icó/CE, «fora do perfil» para o Claude: pelo endereço o escopo o mandava sair, e a leitura o segurava, a cada passagem, para sempre.
    A R52 é posterior à tabela das quatro decisões: a prefeitura do interior de outro estado sai, e a volta das exclusões não a traz."""
    linha.gravar([*livro("ICO", "arquivo", fim=FECHOU, itens=[]), _veredito("ICO", "arquivar"),
                  _certidao("ICO", "Território", "todo o território nacional"), _certidao("ICO", "Esfera", "nacional"),        # da página do divulgador
                  ev("livro.titulo", id="ICO", titulo="Aviso de Chamada Pública nº 15.002/2026: gestão do Hospital Regional", atualizado_em=DEPOIS),
                  ev("livro.links", id="ICO", link_divulgacao=None, link_oficial="https://ico.ce.gov.br/chamamento.php", atualizado_em=DEPOIS)])
    linha.b.execute("UPDATE livro SET uf = 'BR'")
    linha.b.commit()
    _janela(linha)
    assert _como(linha, "ICO")[0] == "excluido"
    assert [_do_livro(_janela(linha), "ICO") for _ in range(4)][1:] == [[], [], []]


@pytest.mark.parametrize("motivo", [auditoria.PRAZO_ENCERROU, auditoria.SEM_PRAZO_ABERTO,
                                    "oportunidade arquivada: a estrela virou o selo do livro; aguarda nova oportunidade"])
def test_o_descartado_pelo_claude_que_o_arquivamento_trouxe_de_volta_volta_ao_descarte(linha, motivo):
    """Quatro livros descartados por ele estavam vivos no arquivo: a página «Ver chamadas abertas» do FUNBIO, um concurso de pessoal, um cadastro
    de pessoas físicas e um edital de Pernambuco. O descarte de um livro do catálogo vira arquivo (R44)."""
    ids = ("DESCARTADO", "captacao-903", "RELIDO", "DECIDIDO")
    for lid in ids:
        linha.gravar([*livro(lid, "analise externa", fim=FECHOU), _expulsar(lid, "descartado na análise externa: não é edital"), _veredito(lid, "descartar")])
        linha.mover(lid, "arquivo", "o Claude no Chrome decidiu na análise externa" if lid == "DECIDIDO" else motivo)
    linha.gravar([_veredito("RELIDO", "encerrada", em="2026-11-20T10:00:00+00:00")])
    d = linha.diario()
    assert auditoria.devolver_ao_descarte(linha.b, d) == 1
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert {lid for lid in ids if _como(linha, lid)[0] == "excluido"} == {"DESCARTADO"}


# ------------------------------------------------------------------------------- 5. o que é de casa e o que é o edital
def test_o_edital_no_site_de_um_orgao_de_goias_e_de_casa_com_qualquer_uf(linha):
    """«Ocupa Goiás», da Secult, acontece no Rio: a ficha dizia RJ, e o edital que o Claude leu não voltava. O do Rio, decide a titular."""
    for lid, link in (("GOIAS", "https://goias.gov.br/cultura/edital-ocupa-2027"), ("RIO", "https://www.rj.gov.br/cultura/edital-ocupa-2027")):
        linha.gravar([*livro(lid, "arquivo", fim=FECHOU), _veredito(lid, "encerrada"),
                      ev("livro.links", id=lid, link_divulgacao=None, link_oficial=link, atualizado_em=AGORA),
                      ev("livro.titulo", id=lid, titulo=f"Edital Ocupa {lid} de artes cênicas", atualizado_em=AGORA), _expulsar(lid, PELO_PORTAO)])
    linha.b.execute("UPDATE livro SET uf = 'RJ'")
    linha.b.commit()
    assert set(resgate.a_voltar(linha.b, HOJE)) == {"GOIAS"}


@pytest.mark.parametrize(("url", "barra"), [
    ("https://pncp.gov.br/pncp-api/v1/orgaos/09773169000159/compras/2026/77/arquivos/1", False),
    ("https://pncp.gov.br/api/consulta/v1/orgaos/09773169000159/compras/2026/77", False),
    ("https://www.gov.br/pt-br/orgaos/ministerio-da-cultura", True), ("https://www.gov.br/pt-br/orgaos-do-governo", True),
    ("https://pncp.gov.br/pncp-api/v1/orgaos/09773169000159", True)])
def test_o_documento_do_edital_no_pncp_nao_e_a_pagina_de_um_orgao(url, barra):
    """A FUNDAJ, ouro no Farol, saiu do sistema no dia seguinte ao fim do prazo: o endereço do edital passa por «/orgaos/<cnpj>/compras/…»."""
    m = portao.motivo({"titulo": "Apoio a projetos de memória e cultura popular", "orgao": "Fundação Alfa", "uf": "BR", "url": url}, HOJE.isoformat())
    assert bool(m and "página institucional" in m) == barra
