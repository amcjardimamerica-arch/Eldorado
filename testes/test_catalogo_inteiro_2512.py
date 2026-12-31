"""O catálogo das oportunidades conhecidas fica inteiro, e cada comarca tem o seu livro (25/12/2026; R22, R44, R69).

1. A titular listou as oportunidades do catálogo uma a uma: duas nunca se reúnem sozinhas, nem por um terceiro livro. 89 das 256 estavam dentro de
   outros livros, várias só por um endereço geral em comum: a página do Conanda era o link oficial de seis delas.
2. O livro do catálogo é o que fica quando a mesma oportunidade chega por outro caminho; só o do Farol, e o vivo diante do arquivado, vêm antes dele.
3. O que tinha sumido dentro de um livro que depois foi descartado volta (eram 11: a Fundação Itaú, a Fundação Vale, o Grupo Boticário).
4. Cada comarca faz o seu edital das penas pecuniárias: o de Vazante (MG) tinha entrado no livro do de Caldas Novas."""
import sqlite3
from datetime import date, timedelta

import pytest
from conftest import AGORA, ev
from test_comandante_expurgo import _l
from test_edicao_nova_2512 import Linha
from test_indice_localizacao_2412 import OUTROS_NO_BANCO, _banco

from eldorado.base.cartorio import auditoria, localizador, resgate
from eldorado.base.cartorio import identidade as D
from eldorado.base.comandante.biblioteca import expurgar
from eldorado.base.comandante.organizar import classificar, organizar
from eldorado.base.nucleo.eventos import ler

HOJE = date.today()
PRAZO = (HOJE + timedelta(days=45)).isoformat()
CONANDA = "https://www.gov.br/mdh/pt-br/participacao-social/conselho-nacional-dos-direitos-da-crianca-e-do-adolescente-conanda"
FUNDO, PCD, LIXO = "Fundo Estadual da Criança e do Adolescente", "Projeto de apoio a familiares de pessoas com deficiência", "Projeto de resíduos eletrônicos"


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _livro(linha, lid: str, titulo: str, link: str = CONANDA, fase: str = "arquivo", fim: str | None = None, dentro: str | None = None, estrela: str = "sem"):
    """O livro; com `dentro`, o do catálogo que ele já guarda."""
    _l(linha.b, lid, titulo, "Ministério", link, fase=fase, estrela=estrela, prazo="aberta" if fim else "sem prazo")
    linha.b.execute("UPDATE livro_dados SET inscricao_fim = ?, abrangencia = 'nacional' WHERE livro_id = ?", (fim, lid))
    linha.b.commit()
    if dentro:
        _livro(linha, dentro, f"Item {dentro} da lista")
        _reunir(linha, dentro, lid)


def _reunir(linha, unido: str, fica: str) -> None:
    linha.gravar([ev("livro.unido", livro_que_fica=fica, livro_unido=unido, em=AGORA, motivo="t"), ev("livro.situacao", id=unido, situacao="unido", atualizado_em=AGORA)])


def _juntos(linha) -> list[set[str]]:
    return [{fica, *(u for u, _ in us)} for fica, us in D.grupos(linha.b)]


def _situacao(linha, *ids) -> list[str]:
    s = dict(linha.b.execute("SELECT id, situacao FROM livro").fetchall())
    return [s[i] for i in ids]


# ------------------------------------------------------------------------------- 1. dois do catálogo nunca se reúnem
def test_dois_do_catalogo_nunca_se_reunem_pelo_endereco_geral(linha):
    _livro(linha, "captacao-901", FUNDO)
    _livro(linha, "captacao-902", PCD)
    _livro(linha, "noticia", "Abertas as propostas para a infância")
    _livro(linha, "com-um-dentro", LIXO, dentro="captacao-903")
    [grupo] = _juntos(linha)                                              # a notícia tem de quem ser; os outros três continuam separados
    assert "noticia" in grupo and len(grupo) == 2


def test_nem_quando_o_grupo_comeca_por_um_livro_de_fora(linha):
    _livro(linha, "a-noticia", "Abertas as propostas para a infância")    # é o primeiro do grupo, e não é do catálogo
    _livro(linha, "captacao-901", FUNDO)
    _livro(linha, "captacao-902", PCD)
    assert _juntos(linha) == [{"a-noticia", "captacao-901"}]


@pytest.mark.parametrize("com_o_catalogo, unidos", [(False, 1), (True, 0)])
def test_nem_pelo_nome_proprio_nem_pelo_indice(linha, com_o_catalogo, unidos):
    """O mesmo prazo e o mesmo nome próprio juntariam as categorias de um prêmio que a titular separou; o mesmo índice, os livros que as guardam."""
    _banco(linha.gravador, [("A", "Prêmio Isabel Salgado destina recursos a iniciativas esportivas", "R$ 90 mil"),
                            ("B", "Atletas podem concorrer no Prêmio Isabel Salgado", "R$ 90 mil"), *OUTROS_NO_BANCO])
    if com_o_catalogo:
        for lid, fica in (("captacao-911", "A"), ("captacao-912", "B")):
            _livro(linha, lid, f"Item {lid} da lista")
            _reunir(linha, lid, fica)
    fichas = localizador.carregar(linha.b)
    assert {a[:2] for a in localizador.repetidos(fichas)} == {("A", "B")} and len(D.pelo_nome_proprio(D._livros(linha.b), {}, {})) == 1     # os dois os reuniriam
    assert _juntos(linha) == [{"A", "B"}] * unidos
    assert linha.no(D.no_unir_repetidos)[0]["unidos"] == unidos


def test_o_comandante_tambem_nao_os_reune(linha):
    """Pelo mesmo nome (as faixas de valor do Programa Goyazes) e pelo mesmo documento (a mesma lei, em trinta itens da lista)."""
    faixas, lei = "Programa Alfa de Fomento Comunitário", "https://goias.gov.br/leis/lei-21000.pdf"
    for lid, valor in (("captacao-931", "20"), ("captacao-932", "250"), ("L-3", "20")):
        _livro(linha, lid, f"{faixas} - projetos até R$ {valor} mil", f"https://alfa.org.br/{lid}")
    for lid, titulo in (("L-1", "Lei de fomento às organizações"), ("captacao-941", FUNDO), ("captacao-942", PCD), ("L-4", LIXO)):
        _livro(linha, lid, titulo, lei)
    r = organizar(classificar(linha.b))
    reunidos = {u: f for f, u, _ in r["unir"]}
    assert set(reunidos) == {"L-1", "L-3", "L-4"} and reunidos["L-3"].startswith("captacao-93") and reunidos["L-1"] == reunidos["L-4"] == "captacao-941"
    assert {x["id"] for x in r["restantes"]} == {"captacao-931", "captacao-932", "captacao-941", "captacao-942"}


def test_so_um_do_catalogo_entra_no_livro_de_fora(linha):
    """O livro do Farol recebe o primeiro; o segundo continua sozinho, na lista do Comandante e na mesma passagem."""
    _livro(linha, "L-5", "Programa Beta de Fomento Comunitário", "https://beta.org.br/1", "farol")
    for lid in ("captacao-951", "captacao-952"):
        _livro(linha, lid, "Programa Beta de Fomento Comunitário", "https://beta.org.br/2", "analise externa")
    r = organizar(classificar(linha.b))
    assert [f for f, _u, _m in r["unir"]] == ["L-5"] and len(r["restantes"]) == 2
    d = linha.diario()
    assert D.unir(linha.b, d, "L-5", "captacao-951", "t") and not D.unir(linha.b, d, "L-5", "captacao-952", "t")
    assert not D.unir(linha.b, d, "captacao-952", "L-5", "t")
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert not D.unir(linha.b, linha.diario(), "L-5", "captacao-952", "t")                      # e na passagem seguinte, pelo banco


def test_o_expurgo_por_codigo_e_nome_nao_os_reune(linha):
    for lid in ("captacao-961", "captacao-962", "L-6"):                   # o de fora está mais adiantado, e mesmo assim fica o do catálogo
        _livro(linha, lid, "Programa Gama de Fomento Comunitário", "https://www.gov.br/gama/programa", estrela="bronze" if lid == "L-6" else "sem")
    r = expurgar(linha.b, linha.diario())
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert _situacao(linha, "captacao-961", "captacao-962", "L-6") == ["em trabalho", "em trabalho", "unido"] and r["unidos"] == 1


# ------------------------------------------------------------------------------- 2. o do catálogo é o que fica
@pytest.mark.parametrize("fase_do_outro, fase_do_catalogo, fica", [
    ("arquivo", "arquivo", "captacao-971"), ("preparacao", "analise externa", "captacao-971"), ("farol", "analise externa", "L-7"),
    ("preparacao", "arquivo", "L-7")])
def test_o_do_catalogo_fica(linha, fase_do_outro, fase_do_catalogo, fica):
    _livro(linha, "L-7", "Instituto Delta: parcerias com organizações", fase=fase_do_outro, estrela="prata")
    _livro(linha, "captacao-971", "Instituto Delta: parcerias com organizações", fase=fase_do_catalogo)
    [(quem, [(unido, _motivo)])] = D.grupos(linha.b)
    assert quem == fica and {quem, unido} == {"L-7", "captacao-971"}


def test_o_do_catalogo_nao_entra_no_livro_de_fora_nem_no_do_farol(linha):
    """27/12/2026 (R44): quando o que ficaria é o de fora, o passo não os reúne: o do catálogo segue vivo, e o repetido comum entra no do Farol."""
    _livro(linha, "L-7", "Instituto Delta: parcerias com organizações", fase="farol", estrela="prata")
    for lid in ("captacao-971", "L-8"):
        _livro(linha, lid, "Instituto Delta: parcerias com organizações", fase="analise externa")
    assert linha.no(D.no_unir_repetidos)[0]["unidos"] == 1
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert _situacao(linha, "L-7", "captacao-971", "L-8") == ["em trabalho", "em trabalho", "unido"]


def test_na_mesma_edicao_o_comandante_tambem_deixa_o_do_catalogo(linha):
    linha.gravar([])
    for lid, ano in (("L-8", ""), ("captacao-981", ""), ("L-9", " 2026"), ("captacao-991", " 2025")):
        nome = "Programa Zeta de Fomento Comunitário" if lid[-1] in "81" and "99" not in lid else "Prêmio Sigma de Leitura Comunitária"
        _livro(linha, lid, f"{nome}{ano}", f"https://casa.org.br/{nome[:9].lower().replace(' ', '')}")
    fica = {u: f for f, u, _ in organizar(classificar(linha.b))["unir"]}
    assert fica == {"L-8": "captacao-981", "captacao-991": "L-9"}                               # a edição mais recente vem antes (R25)


# ------------------------------------------------------------------------------- 3. o que sumiu dentro de outro livro volta
def test_o_do_catalogo_que_sumiu_com_o_livro_descartado_volta(linha):
    """O livro novo da Fundação Itaú engoliu o da lista em outubro; em novembro o Claude o descartou (era a página inicial), e a oportunidade sumiu.
    O reunido a um livro vivo, ou a um que também volta, continua reunido. Se o livro que o guarda sair amanhã, ele volta na passagem seguinte."""
    guardam = {"captacao-801": "descartado", "captacao-802": "vivo", "captacao-803": "volta", "captacao-804": "meio", "captacao-805": "sem-dados"}
    for lid in guardam:
        _livro(linha, lid, f"Fundação {lid} — Brasil", f"https://{lid}.org.br/", "preparacao" if lid == "captacao-801" else "arquivo")
    for lid in ("descartado", "vivo", "volta", "meio", "sem-dados"):
        _livro(linha, lid, f"Edital de Cultura do Ministério {lid}", f"https://www.gov.br/cultura/{lid}.pdf")
    for unido, fica in (*guardam.items(), ("meio", "descartado")):
        _reunir(linha, unido, fica)
    linha.gravar([ev("selo.calculado", id="vivo", estrela="sem", selo_livro="prata", atualizado_em=AGORA),
                  ev("veredito.gravado", livro_id="volta", origem="chrome", decisao="encerrada", motivo="t", em=AGORA),
                  ev("livro.excluido_logicamente", id="volta", justificativa_exclusao=f"{resgate.SEM_DADOS} (nenhuma edição conhecida)", atualizado_em=AGORA),
                  ev("livro.excluido_logicamente", id="descartado", justificativa_exclusao="descartado na análise externa: página inicial", atualizado_em=AGORA)])
    assert set(resgate.a_voltar(linha.b, HOJE)) == {"captacao-801", "captacao-804", "volta"}
    for voltam, do_805 in ((3, "unido"), (1, "aguardando"), (0, "aguardando")):
        r, = linha.no(auditoria.no_auditar)
        expurgar(linha.b, d := linha.diario())
        linha.gravar(list(ler(d.pasta)))
        assert r["de_volta_da_exclusao"] == voltam
        assert _situacao(linha, *guardam, "descartado", "volta", "sem-dados") == \
            ["em trabalho", "unido", "unido", "aguardando", do_805, "excluido", "aguardando", "excluido"]
    [porque] = [r[0] for r in linha.b.execute("SELECT gerou FROM relatorio_etapa WHERE livro_id = 'captacao-801'") if "voltou ao sistema" in r[0]]
    assert "nunca sai do sistema (R44), e o livro a que ele tinha sido reunido saiu" in porque


# ------------------------------------------------------------------------------- 4. cada comarca, o seu edital
CALDAS = "Comarca de Caldas Novas divulga edital para destinação de recursos de penas pecuniárias para projetos sociais"


@pytest.mark.parametrize("titulo, juntos", [
    ("edital no 06 2026 comarca de vazante tjmg chamamento de entidades para destinacao de valores de penas pecuniarias", False),
    ("Destinação de recursos: as penas pecuniárias da Comarca de Caldas Novas de Goiás", True)])
def test_comarcas_diferentes_sao_editais_diferentes(linha, titulo, juntos):
    _livro(linha, "caldas", CALDAS, "https://caldasnoticias.com.br/comarca-divulga-edital", fim=PRAZO)
    _livro(linha, "outro", titulo, "https://alteditais.com.br/oportunidades/edital-06-2026", fim=PRAZO)
    assert _juntos(linha) == [{"caldas", "outro"}] * juntos
    a, b = ({"titulo": t} for t in (CALDAS, titulo))
    assert D.conflito(a, b) is D.conflito_firme(a, b) is not juntos
    fichas = {lv["id"]: lv for lv in localizador.carregar(linha.b)}
    assert localizador.separa(fichas["caldas"], fichas["outro"]) == (None if juntos else "a comarca")


@pytest.mark.parametrize("um, outro, diferentes", [
    ("Comarca de São Simão abre edital", "Comarca de São Domingos tem edital", True),
    ("Comarca de Santa Helena de Goiás", "Edital da Comarca de Santa Helena", False),
    ("Comarca de Santo Antônio do Descoberto", "Edital da Comarca de Santo Antônio de Goiás", True),
    ("Comarca de Goiânia", "penas pecuniárias em comarcas do interior", False),
    ("Comarca de Goiânia abre edital", "Comarca de Goiânia vai receber projetos", False), (None, "Comarca de Goiânia", False)])
def test_o_nome_da_comarca(um, outro, diferentes):
    assert D.outra_comarca(um, outro) is diferentes and D.outra_comarca(outro, um) is diferentes


def test_o_banco_dos_ensaios_e_o_erro_de_verdade():
    con = sqlite3.connect(":memory:")
    con.executescript("CREATE TABLE livro(id, situacao); INSERT INTO livro VALUES ('captacao-1', 'em trabalho'), ('captacao-2', 'excluido'), ('L', 'em trabalho');")
    assert D.com_o_catalogo(con) == {"captacao-1"}

    class Quebrado:
        def execute(self, sql):
            if "uniao" in sql:
                raise sqlite3.OperationalError("disk I/O error")
            return con.execute(sql)
    with pytest.raises(sqlite3.OperationalError):
        D.com_o_catalogo(Quebrado())
