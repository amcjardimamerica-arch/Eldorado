"""O que os revisores independentes acharam nas uniões e nas voltas dos livros (25/12/2026; R10, R13, R17, R22, R25, R27, R69).

1. A regra automática dos «sem dados para o selo» não é leitura da página: o anúncio novo dela era recusado e apagado.
2. A chave do livro é do programa, sem o ano: a edição de 2027 do que saiu em 2026 por falta de dados abre o livro dele.
3. A união que dá voltas (A em B, B em A) não segura fora o livro que tem a prova; e o livro unido mais de uma vez segue a última união."""
import json
from datetime import date, timedelta

import msgspec
import pytest
from conftest import AGORA, ev
from test_edicao_nova_2512 import Linha, _br, _fonte
from test_linha_cartorio import livro
from test_manutencao_cartorio_2412 import CHAMAMENTO, _achado, _livro
from test_selo_ao_encerrar_2512 import DEPOIS, FECHOU, SEM_DADOS, _como, _expulsar, _expurgo, _publico, _reunir, _veredito

from eldorado.base.cartorio import auditoria, resgate
from eldorado.base.cartorio.cartorio import no_cartorio
from eldorado.base.cartorio.indice import FORA, Indice
from eldorado.base.missao.oportunidades import MissaoOportunidades

HOJE = date.today()
INSTITUCIONAL = "Lei Alfa de Cultura Comunitária", "https://www.gov.br/cultura/pt-br/assuntos/lei-rouanet"       # o portão barra: página do governo
ABERTO = HOJE + timedelta(days=60)


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _indice(linha) -> Indice:
    return Indice(linha.b, MissaoOportunidades(), linha.diario())


def _vai(idx: Indice, a) -> str:
    """Para onde o índice manda o achado: «novo», «fora» ou o livro."""
    lid, novo, como = idx.resolver(a)
    return "fora" if como.startswith(FORA) else ("novo" if novo else lid)


# ------------------------------------------------------------------------------- 1. a exclusão automática não leu a página
def test_a_pagina_que_so_a_regra_automatica_tirou_nao_e_recusada(linha):
    """Com o texto que o próprio expurgo grava («… (regra da titular, 26/10/2026)»): a palavra «titular» passava por leitura do edital."""
    canedo, sesc = "https://senadorcanedo.go.gov.br/cultura/edital-aldir-blanc", "https://sesc.org.br/compras/1"
    linha.gravar([_livro("CANEDO", "Prefeitura de Senador Canedo lança Edital Aldir Blanc", canedo),
                  _livro("LIDO", "Edital de compras do Sesc para alimentos", sesc), _livro("DELA", "Página geral de editais do portal", sesc + "2")])
    linha.no(auditoria.no_auditar)
    _expurgo(linha)
    [porque] = [r[0] for r in linha.b.execute("SELECT justificativa_exclusao FROM livro WHERE id = 'CANEDO'")]
    assert porque.startswith(resgate.SEM_DADOS) and "titular" in porque
    linha.gravar([_expulsar("LIDO", "descartado na análise externa: compra"), _expulsar("DELA", "Excluído (titular, 01/11/2026): página genérica")])
    idx = _indice(linha)
    assert _vai(idx, _achado(1, canedo, titulo="Prefeitura de Senador Canedo lança Edital Aldir Blanc", orgao="Secretaria de Cultura")) == "novo"
    assert _vai(idx, _achado(2, sesc, titulo="Edital de compras do Sesc para alimentos", orgao="Sesc")) == "fora"
    assert _vai(idx, _achado(3, sesc + "2", titulo="Página geral de editais do portal", orgao="Portal")) == "fora"


# ------------------------------------------------------------------------------- 2. a edição seguinte do que saiu por falta de dados
def _saiu(linha, lid: str = "P", porque: str = SEM_DADOS, titulo: str = "Prêmio Alfa de Projetos Comunitários 2026", fase: str = "analise externa", **ficha):
    """O livro que o expurgo tirou, com a chave que a missão dá ao programa («Fundo Alfa», GO)."""
    chave = MissaoOportunidades().chave(_fonte(titulo=titulo))
    criado, *resto = [e for e in livro(lid, fase, itens=["Objeto"]) if e.dados.get("item") != "Prazo de inscrição"]
    linha.gravar([msgspec.structs.replace(criado, dados=criado.dados | {"titulo": titulo, "orgao": "Fundo Alfa", "chave": chave, "situacao": "aguardando"} | ficha),
                  *resto, _expulsar(lid, porque)])


@pytest.mark.parametrize("fase", ["preparacao", "analise externa", "arquivo"])
def test_a_edicao_seguinte_abre_o_livro_que_saiu_por_falta_de_dados(linha, fase):
    """A chave não tem o ano: sem isto, o Prêmio Alfa 2027 seria recusado na entrada, todo ano. O livro volta com o prazo certificado e a estrela."""
    _saiu(linha, fase=fase)
    linha.chegou(_fonte())
    [r] = linha.no(no_cartorio, [msgspec.to_builtins(_fonte())])
    assert (r["livro"], r["novo"], r["prazo"], r["estrela"]) == ("P", False, "aberta", "prata")
    assert _como(linha, "P")[0] != "excluido" and linha.fase() == "preparacao"
    assert [tuple(x) for x in linha.b.execute("SELECT livro_id, decisao FROM achado")] == [("P", "aceito")]
    [volta] = [g for g, in linha.b.execute("SELECT gerou FROM relatorio_etapa WHERE livro_id = 'P'") if "voltou ao sistema" in g]
    assert volta == "o livro voltou ao sistema: site-do-fundo trouxe a inscrição aberta"
    for _ in range(2):
        linha.no(auditoria.no_auditar)
        _expurgo(linha)
        assert _como(linha, "P")[0] != "excluido" and _como(linha, "P")[2] == "prata"            # R28: sem vai e volta


def test_os_outros_achados_da_mesma_passagem_acham_o_livro_de_volta(linha):
    """Dois canais trazem a edição; o segundo só repete a notícia, sem o prazo: fica no livro, e o relatório da volta é um só."""
    _saiu(linha)
    dois = (_fonte("1"), _fonte("2", ate=None))
    linha.chegou(*dois)
    r = linha.no(no_cartorio, [msgspec.to_builtins(a) for a in dois])
    assert [x["livro"] for x in r] == ["P", "P"]
    assert linha.b.execute("SELECT COUNT(*) FROM relatorio_etapa WHERE gerou LIKE '%voltou ao sistema%'").fetchone()[0] == 1


@pytest.mark.parametrize("caso", ["sem prazo", "vencido", "lido e descartado", "titular", "municipio", "interceptador", "barrado hoje"])
def test_o_que_continua_fora(linha, caso):
    """A notícia sem prazo aberto, o que saiu por decisão ou pelo território, e o prazo lido em outro documento não reabrem nada."""
    achado = _fonte(ate=None) if caso == "sem prazo" else _fonte(ate=HOJE - timedelta(days=3)) if caso == "vencido" else \
        _fonte(motor="interceptador") if caso == "interceptador" else _fonte(titulo=INSTITUCIONAL[0]) if caso == "barrado hoje" else _fonte()
    porque = {"lido e descartado": "descartado na análise externa: compra", "titular": "Excluído (titular, 01/11/2026): página genérica"}.get(caso, SEM_DADOS)
    ficha = dict(zip(("titulo", "link_oficial"), INSTITUCIONAL, strict=True)) if caso == "barrado hoje" else {}
    _saiu(linha, porque=porque, **ficha)
    if caso == "municipio":
        linha.gravar([ev("livro.decupado", livro_id="P", validacao="aprovado", validado_em=AGORA, abrangencia="municipal_fora_go")])
    linha.chegou(achado)
    [r] = linha.no(no_cartorio, [msgspec.to_builtins(achado)])
    assert r == {"achado": achado.id, "livro_excluido": "P", "descartado": "chave de livro excluído"} and _como(linha, "P")[0] == "excluido"
    assert linha.b.execute("SELECT COUNT(*) FROM achado").fetchone()[0] == 0


@pytest.mark.parametrize("decisao, volta", [("descartar", False), ("arquivar", False), ("manter", True)])
def test_o_que_o_claude_disse_do_programa_vale_para_a_edicao_seguinte(linha, decisao, volta):
    _saiu(linha)
    linha.gravar([_veredito("P", decisao)])
    assert resgate.reabre(linha.b, "P", _fonte(), HOJE) is volta


def test_o_reunido_a_um_livro_que_saiu_reabre_o_que_ficou(linha):
    """O achado traz a chave do livro reunido (U); quem ficou com a oportunidade (P) saiu por falta de dados: é ele que volta."""
    _saiu(linha)
    linha.gravar([ev("livro.criado", id="U", missao="oportunidades", chave=MissaoOportunidades().chave(_fonte(titulo="Edital Alfa Comunidades")),
                     titulo="Edital Alfa Comunidades", situacao="em trabalho", criado_em=AGORA, atualizado_em=AGORA), *_reunir("U", "P")])
    a = _fonte(titulo="Edital Alfa Comunidades")
    linha.chegou(a)
    [r] = linha.no(no_cartorio, [msgspec.to_builtins(a)])
    assert (r["livro"], r["prazo"]) == ("P", "aberta") and _como(linha, "P")[0] != "excluido"


def test_o_banco_sem_as_tabelas_nao_reabre_nada():
    import sqlite3
    assert resgate.reabre(None, "P", _fonte(), HOJE) is False
    assert resgate.reabre(sqlite3.connect(":memory:"), "P", _fonte(), HOJE) is False


# ------------------------------------------------------------------------------- 3. as uniões que dão voltas, e a que vale
def test_a_uniao_que_da_voltas_nao_segura_fora_o_livro_com_a_prova(linha):
    """REAL foi reunido a B, e B a REAL: nenhum dos dois é o que ficou. O Claude leu REAL e o deu por real: ele volta, e B vai a ele. Quando o que
    ficou saiu por decisão, a prova do outro não o traz de volta."""
    for lid in ("REAL", "B", "COM DECISAO", "DECIDIDO"):
        _publico(linha, lid)
    linha.gravar([ev("livro.unido", livro_que_fica=f, livro_unido=u, em=AGORA, motivo="t") for f, u in (("B", "REAL"), ("REAL", "B"), ("DECIDIDO", "COM DECISAO"))]
                 + [ev("livro.situacao", id="B", situacao="unido", atualizado_em=DEPOIS), _expulsar("REAL"), _expulsar("COM DECISAO"),
                    _expulsar("DECIDIDO", "descartado na análise externa: não é oportunidade"),
                    _veredito("REAL", "encerrada"), _veredito("COM DECISAO", "encerrada")])
    voltam = resgate.a_voltar(linha.b, HOJE)
    assert set(voltam) == {"REAL"} and voltam["REAL"]["para"] == "arquivo"
    linha.no(auditoria.no_auditar)
    assert _como(linha, "REAL")[0] == "aguardando" and _como(linha, "COM DECISAO")[0] == "excluido"
    assert _vai(_indice(linha), _achado(1, "https://x.org/1", titulo="Edital de Cultura do Ministério B", uf=None)) in ("REAL", "novo")


def test_o_livro_unido_mais_de_uma_vez_segue_a_ultima_uniao(linha):
    """178 livros foram reunidos mais de uma vez; sem a ordem das datas, o achado de 9 deles saía do livro vivo e ia a um livro que não existe mais."""
    velho, novo = "2026-10-26T10:00:00+00:00", "2026-11-19T10:00:00+00:00"
    titulo, link = "Central de Editais para OSCs Nexus Social", "https://nexus.org/central"
    linha.gravar([_livro("VIVO", "Outro título que ficou no lugar", "https://nexus.org/editais"), _livro("SAIU", "Mais um título da central", "https://nexus.org/3"),
                  _livro("U", titulo, link), _expulsar("SAIU", "descartado na análise externa: t"),
                  ev("livro.unido", livro_que_fica="VIVO", livro_unido="U", em=novo, motivo="t"),          # gravada antes no banco, mas é a mais nova
                  ev("livro.unido", livro_que_fica="SAIU", livro_unido="U", em=velho, motivo="t"), ev("livro.situacao", id="U", situacao="unido", atualizado_em=DEPOIS)])
    assert _vai(_indice(linha), _achado(1, link, titulo=titulo)) == "VIVO"


def test_a_ficha_usada_nos_testes_tem_o_prazo_que_ela_diz():
    assert _fonte(ate=ABERTO).dados["itens"]["Prazo de inscrição"]["valor"] == f"até {_br(ABERTO)}" and json.dumps(FECHOU) and CHAMAMENTO
