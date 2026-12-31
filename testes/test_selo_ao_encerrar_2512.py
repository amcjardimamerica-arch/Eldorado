"""O livro que o Claude leu no edital e deu por real não sai sozinho, e o que saiu por engano volta (25/12/2026; R10, R13, R27, R39, R44, R57).

1. A estrela da oportunidade que encerra vira o selo do livro por qualquer caminho. Na validação ela só se apagava: o livro ficava sem estrela e
   sem selo, e o expurgo o tirava por «sem dados» (490 com o prazo certificado, 120 deles já tinham estado no Farol).
2. O que o Claude lê na edição encerrada fica no livro: 2.526 itens de 597 livros eram jogados fora, e a previsão ficava sem data.
3. O expurgo e o portão não passam por cima da leitura do edital (titular, 04/11/2026: válido, encerrada e fora do perfil ficam no banco), nem
   pelo catálogo (R44): a Lei Rouanet e as doações da Receita saíram do Farol no dia em que o Claude as deu por válidas.
4. Os que já tinham saído voltam, uma vez cada: para onde o veredito manda, com o selo que faltou. O que saiu por decisão continua fora.
5. O lote diz ao Claude o que cada decisão faz, e o que ele já tinha lido em novembro volta ao livro."""
import json
from datetime import date, timedelta

import msgspec
import pytest
from conftest import AGORA, ev
from test_comandante_expurgo import _l
from test_edicao_nova_2512 import Linha, _br, _certidao
from test_linha_cartorio import importar, livro

from eldorado.base.cartorio import analise_externa, auditoria, resgate
from eldorado.base.comandante.biblioteca import expurgar
from eldorado.base.missao import itens as I
from eldorado.base.missao import portao
from eldorado.base.nucleo.eventos import Diario, Evento, ler

HOJE = date.today()
FECHOU, ABERTO = _br(HOJE - timedelta(days=40)), _br(HOJE + timedelta(days=60))
DEPOIS = "2026-12-20T10:00:00+00:00"                        # depois da última validação do livro: a passagem seguinte o valida de novo
SEM_DADOS = "sem dados para o selo (nenhuma edição conhecida), sem estrela e sem prazo aberto (regra da titular, 26/10/2026)"
PELO_PORTAO = "validação de 22/10/2026: não é oportunidade da missão: página institucional do governo (menu, tema, notícia ou transparência) — não é edital"
INSTITUCIONAL = "https://www.gov.br/cultura/pt-br/assuntos/lei-rouanet"


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _veredito(lid: str, decisao: str, em: str = "2026-11-14T10:00:00+00:00", origem: str = "chrome"):
    return ev("veredito.gravado", livro_id=lid, origem=origem, decisao=decisao, motivo="t", em=em)


def _expulsar(lid: str, justificativa: str = SEM_DADOS):
    return ev("livro.excluido_logicamente", id=lid, justificativa_exclusao=justificativa, atualizado_em=DEPOIS)


def _reunir(lid: str, fica: str) -> list:
    return [ev("livro.unido", livro_que_fica=fica, livro_unido=lid, em=AGORA, motivo="t"), ev("livro.situacao", id=lid, situacao="unido", atualizado_em=DEPOIS)]


def _como(linha, lid: str) -> tuple:
    """(a situação, a etapa, a estrela, o selo) do livro."""
    return tuple(linha.b.execute("SELECT l.situacao, p.fase, l.estrela, l.selo_livro FROM livro l JOIN passaporte p ON p.livro_id = l.id WHERE l.id = ?",
                                 (lid,)).fetchone())


def _expurgo(linha) -> None:
    d = linha.diario()
    expurgar(linha.b, d)
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))


def _publico(linha, lid: str, fase: str = "arquivo", titulo: str = "Edital de Cultura do Ministério", link: str = "https://www.gov.br/cultura/edital-1.pdf", **ficha):
    """O livro público de que nada se sabe: sem estrela, sem selo e sem prazo."""
    _l(linha.b, lid, f"{titulo} {lid}", "Ministério da Cultura", link, fase=fase, **ficha)
    linha.b.commit()


# ------------------------------------------------------------------------------- 1. a estrela que encerra vira o selo
def test_a_estrela_que_a_validacao_apaga_vira_o_selo(linha):
    """O livro foi do Farol ao arquivo por outro caminho, com a estrela e sem o selo: a validação apagava a estrela, e o expurgo o tirava. O que já
    tinha perdido a estrela assim (V) ganha o selo do mesmo jeito. Com o selo dado, a validação seguinte não tem mais nada a gravar."""
    linha.gravar([*livro("E", "arquivo", fim=FECHOU), *livro("V", "arquivo", fim=FECHOU),
                  ev("selo.calculado", id="E", estrela="ouro", selo_livro="sem", atualizado_em=AGORA)])
    linha.no(auditoria.no_auditar)
    assert _como(linha, "E")[2:] == _como(linha, "V")[2:] == ("sem", "ouro")
    _expurgo(linha)
    de_novo, d = list(auditoria.auditar(linha.b, HOJE, {"E", "V"})), linha.diario()
    assert {r.livro: (r.selo_antes, r.selo_depois) for r in de_novo} == {"E": ("ouro", "ouro"), "V": ("ouro", "ouro")}
    auditoria.aplicar(de_novo, d)
    assert "selo.calculado" not in {e.tipo for e in ler(d.pasta)}
    linha.no(auditoria.no_auditar)
    assert _como(linha, "E") == _como(linha, "V") == ("em trabalho", "arquivo", "sem", "ouro")


def test_o_selo_nao_diminui_nem_muda_no_livro_que_saiu(linha):
    linha.gravar([*livro("A", "arquivo", fim=FECHOU, itens=[]), *livro("B", "arquivo", fim=FECHOU), *livro("C", "arquivo", fim=FECHOU),
                  ev("selo.calculado", id="A", estrela="sem", selo_livro="ouro", atualizado_em=AGORA),
                  _expulsar("B", "descartado na análise externa: t"), *_reunir("C", "A")])
    linha.no(auditoria.no_auditar)
    assert [_como(linha, x)[3] for x in "ABC"] == ["ouro", "sem", "sem"]


def test_o_selo_de_quem_encerra_hoje_e_o_da_regua_de_hoje(linha):
    """R46: o arquivamento e a validação da mesma passagem dizem o mesmo selo. O livro com a estrela de ouro no banco e uma certidão que a régua de
    hoje recusa encerra com o selo que as outras certidões dão."""
    linha.gravar([e for e in livro("H", "analise externa", fim=FECHOU) if e.dados.get("item") != "Valor"]
                 + [_certidao("H", "Valor", "consulte o edital"), ev("selo.calculado", id="H", estrela="ouro", selo_livro="sem", atualizado_em=AGORA)])
    for _ in range(2):
        linha.no(auditoria.no_auditar)
        assert _como(linha, "H") == ("aguardando", "arquivo", "sem", "prata")
    [relatorio] = [r[0] for r in linha.b.execute("SELECT gerou FROM relatorio_etapa WHERE livro_id = 'H'") if "oportunidade arquivada" in r[0]]
    assert "o selo do livro (prata)" in relatorio


# ------------------------------------------------------------------------------- 2. o que o Claude leu na edição encerrada fica no livro
LIDO = [{"item": "Prazo de inscrição", "valor": f"de 01/03/2026 a {FECHOU}", "trecho": f"inscrições de 01/03/2026 a {FECHOU}", "pagina": 2,
         "url": "https://fundoalfa.org.br/edital.pdf"},
        {"item": "Valor", "valor": "R$ 80.000,00", "trecho": "cada projeto recebe R$ 80.000,00", "pagina": 3},
        {"item": "Objeto", "valor": "apoio a projetos", "trecho": " "}]


@pytest.mark.parametrize("fase, decisao", [("analise externa", "encerrada"), ("arquivo", "arquivar")])
def test_o_encerrado_que_o_claude_leu_guarda_os_itens_e_o_selo(linha, fase, decisao):
    _publico(linha, "R", fase)
    d = linha.diario()
    [r] = importar(json.dumps({"vereditos": [{"livro_id": "R", "decisao": decisao, "motivo": "fechou", "itens": LIDO, "dispensas": [
        {"item": "Prazo de recurso", "justificativa": "não há recurso previsto neste edital de apoio direto"}]}]}), linha.b, d)
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert r == {"livro": "R", "arquivado": True, "recusas": ["Objeto: fora dos 12 itens ou sem trecho"]}
    certidoes = linha.b.execute("SELECT item, situacao, fase FROM certidao WHERE livro_id = 'R' ORDER BY item").fetchall()
    assert [tuple(c) for c in certidoes] == [("Prazo de inscrição", "comprovado", "verificacao externa"),
                                             ("Prazo de recurso", "dispensado", "verificacao externa"), ("Valor", "comprovado", "verificacao externa")]
    esperado = ("aguardando" if fase != "arquivo" else "em trabalho", "arquivo", "sem", "prata")       # o prazo e o endereço do edital que ele leu
    assert _como(linha, "R") == esperado
    linha.no(auditoria.no_auditar)                          # e a ficha ganha as datas de que a previsão precisa
    ficha = linha.b.execute("SELECT situacao_prazo, inscricao_inicio, inscricao_fim FROM livro_dados WHERE livro_id = 'R'").fetchone()
    assert _como(linha, "R") == esperado and tuple(ficha) == ("encerrada", "2026-03-01", (HOJE - timedelta(days=40)).isoformat())


@pytest.mark.parametrize("no_banco, no_veredito, selo_antes, selo", [
    ("consulte o edital", "não informado", "sem", "sem"), (None, "consulte o edital", "sem", "sem"),
    (f"até {FECHOU}", None, "sem", "bronze"), (f"até {FECHOU}", None, "ouro", "ouro")])
def test_o_selo_de_quem_o_claude_encerrou_sai_do_que_a_regua_aceita(linha, no_banco, no_veredito, selo_antes, selo):
    """O selo não diminui, e por isso um prazo sem data, do banco ou do veredito, daria um selo falso para sempre. O prazo que o livro já tinha
    provado conta, mesmo que o veredito não o repita."""
    _publico(linha, "S", "analise externa")
    linha.gravar([ev("selo.calculado", id="S", estrela="sem", selo_livro=selo_antes, atualizado_em=AGORA)]
                 + ([_certidao("S", "Prazo de inscrição", no_banco)] if no_banco else []))
    itens = [LIDO[0] | {"valor": no_veredito}] if no_veredito else []
    importar(json.dumps({"vereditos": [{"livro_id": "S", "decisao": "encerrada", "itens": itens}]}), linha.b, linha.diario())
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert _como(linha, "S")[3] == selo


def test_a_decisao_dada_quando_o_livro_ja_estava_no_arquivo_vale(linha):
    """O prazo lido diz aberto, e o Claude disse que a inscrição encerrou (ou que é fora do perfil). O livro já estava no arquivo, e a validação
    reabria o prazo pela data. A edição nova, que tira o livro de lá e um dia encerra, não fica presa à decisão antiga."""
    for i, (lid, decisao) in enumerate((("D", "encerrada"), ("captacao-900", "descartar"), ("X", "descartar"))):
        linha.gravar(livro(lid, "arquivo", fim=ABERTO)[:-1] + [_veredito(lid, decisao), ev(
            "livro.decupado", livro_id=lid, validacao="aprovado", validado_em=f"2026-10-2{i}T00:00:00+00:00", origem="confirmado", origem_motivo="t")])
    linha.no(auditoria.no_auditar)
    prazos = dict(linha.b.execute("SELECT livro_id, situacao_prazo FROM livro_dados").fetchall())
    assert prazos == {"D": "encerrada", "captacao-900": "encerrada", "X": "aberta"}
    v = resgate.ultimos(linha.b)
    assert resgate.encerrou_no_arquivo(linha.b, "D", v["D"]) and not resgate.encerrou_no_arquivo(linha.b, "X", v["X"])
    linha.mover("D", "recepcao")
    assert not resgate.encerrou_no_arquivo(linha.b, "D", v["D"])                # fora do arquivo
    linha.mover("D", "certificacao")
    linha.mover("D", "arquivo", auditoria.PRAZO_ENCERROU)
    assert not resgate.encerrou_no_arquivo(linha.b, "D", v["D"])                # de volta a ele, pela edição que veio depois do veredito


# ------------------------------------------------------------------------------- 3. o expurgo e o portão respeitam a leitura do edital
def test_o_expurgo_nao_tira_o_que_o_claude_deu_por_real(linha):
    for lid in ("valido", "encerrada", "arquivar", "descartar", "pendente", "nunca"):
        _publico(linha, lid)
    linha.gravar([_veredito(x, x.upper() + " ") for x in ("valido", "encerrada", "arquivar", "descartar", "pendente")]
                 + [_veredito("nunca", "valido", origem="titular")])
    _expurgo(linha)
    assert {r[0] for r in linha.b.execute("SELECT id FROM livro WHERE situacao = 'excluido'")} == {"descartar", "pendente", "nunca"}


def test_a_prefeitura_do_interior_de_outro_estado_sai_mesmo_lida_pelo_claude(linha):
    """R119 (titular, 31/12/2026, a decisão nº 10): a leitura do Claude guarda o livro de que nada se sabia, não o do interior de outro estado.
    A capital de outro estado e a cidade goiana ficam."""
    for lid, cidade, uf in (("campinas", "Campinas", "SP"), ("curitiba", "Curitiba", "PR"), ("anapolis", "Anápolis", "GO")):
        _publico(linha, lid, titulo=f"Prefeitura Municipal de {cidade}/{uf} — Chamamento cultural", link=f"https://{lid}.{uf.lower()}.gov.br/x", uf=uf, selo="bronze")
    linha.gravar([_veredito(x, "valido") for x in ("campinas", "curitiba", "anapolis")])
    _expurgo(linha)
    assert {r[0] for r in linha.b.execute("SELECT id FROM livro WHERE situacao = 'excluido'")} == {"campinas"}


def test_vale_o_ultimo_veredito_e_o_desta_passagem(linha):
    """O expurgo corre na mesma passagem que importa o veredito, antes de ele chegar ao banco: 137 livros saíram menos de três horas depois de o
    Claude os ler. E o descartado por ele fica com o motivo dele."""
    for lid in ("mudou", "agora", "descartado"):
        _publico(linha, lid, "analise externa")
    linha.gravar([_veredito("mudou", "encerrada"), _veredito("mudou", "descartar", em="2026-11-20T10:00:00+00:00")])
    d = linha.diario()
    importar(json.dumps({"vereditos": [{"livro_id": "agora", "decisao": "encerrada"}, {"livro_id": "descartado", "decisao": "descartar", "motivo": "é notícia"}]}),
             linha.b, d)
    expurgar(linha.b, d)
    linha.gravar(list(ler(linha.pasta / f"no{linha.n}")))
    assert _como(linha, "agora")[:2] == ("aguardando", "arquivo") and _como(linha, "mudou")[0] == "excluido"
    assert linha.b.execute("SELECT justificativa_exclusao FROM livro WHERE id = 'descartado'").fetchone()[0] == "descartado na análise externa: é notícia"


def test_o_portao_nao_tira_o_que_o_claude_leu_nem_o_catalogo(linha):
    """O portão conhece a oportunidade pelo título e pelo endereço. Quem leu o edital sabe mais do que ele, e o catálogo nunca sai (R44)."""
    lei = "Lei Rouanet - patrocínio de pessoa jurídica"
    assert "institucional" in portao.motivo({"titulo": f"{lei} lido", "orgao": "Ministério da Cultura", "uf": "BR", "url": INSTITUCIONAL}, HOJE.isoformat())
    for lid in ("lido", "captacao-901", "nunca", "reunido"):
        _publico(linha, lid, titulo=lei, link=INSTITUCIONAL)
    _publico(linha, "fica")
    linha.gravar([_veredito("lido", "encerrada"), *_reunir("reunido", "fica")])
    linha.no(auditoria.no_auditar)
    ficha = {r[0]: tuple(r[1:]) for r in linha.b.execute("SELECT l.id, l.situacao, d.validacao, d.motivos FROM livro l JOIN livro_dados d ON d.livro_id = l.id")}
    assert {k: v[0] for k, v in ficha.items()} == {"lido": "em trabalho", "captacao-901": "em trabalho", "nunca": "excluido", "reunido": "unido", "fica": "em trabalho"}
    assert ficha["lido"][1] == ficha["captacao-901"][1] == "aprovado" and "vale a leitura do edital" in ficha["lido"][2]     # sem pedir a validação manual


# ------------------------------------------------------------------------------- 4. os que saíram por engano voltam
def test_o_que_saiu_por_engano_volta_uma_vez_e_o_que_saiu_por_decisao_fica_fora(linha):
    leu = "a análise externa já tinha confirmado"
    casos = [   # (o livro, a etapa, o fim do prazo, os vereditos, a exclusão, como volta)
        ("encerrada", "analise externa", FECHOU, ["encerrada"], SEM_DADOS, ("aguardando", "arquivo", "sem", "ouro")),
        ("perfil", "arquivo", ABERTO, ["arquivar"], SEM_DADOS, ("aguardando", "arquivo", "sem", "ouro")),
        ("valido-aberto", "preparacao", ABERTO, ["valido"], SEM_DADOS, ("transferido ao farol", "farol", "ouro", "sem")),
        ("valido-fechou", "arquivo", FECHOU, ["valido"], SEM_DADOS, ("aguardando", "arquivo", "sem", "ouro")),
        ("captacao-902", "analise externa", FECHOU, [], PELO_PORTAO, ("aguardando", "arquivo", "sem", "ouro")),
        ("pelo-portao", "arquivo", FECHOU, ["valido"], PELO_PORTAO, ("aguardando", "arquivo", "sem", "ouro")),
        ("lido-antes", "arquivo", FECHOU, ["manter"], SEM_DADOS, ("aguardando", "arquivo", "sem", "ouro")),
        ("com-estrela", "preparacao", FECHOU, [], SEM_DADOS, ("aguardando", "arquivo", "sem", "ouro")),
        ("descartado", "arquivo", FECHOU, ["valido", "descartar"], SEM_DADOS, None),
        ("da-titular", "arquivo", FECHOU, ["valido"], "Excluído (titular, 01/11/2026): sem dados suficientes", None),
        ("de-ninguem", "arquivo", FECHOU, [], SEM_DADOS, None),
        ("pelo-portao-sem-leitura", "arquivo", FECHOU, ["manter"], PELO_PORTAO, None)]
    for lid, fase, fim, vereditos, motivo, _ in casos:
        linha.gravar(livro(lid, fase, fim=fim) + [_veredito(lid, v, em=f"2026-11-1{n}T10:00:00+00:00") for n, v in enumerate(vereditos)] + [_expulsar(lid, motivo)])
    linha.gravar([ev("relatorio.etapa", livro_id="com-estrela", fase="analise externa", analise="interna", em=AGORA, gerou="solução da fila (R65): estrela de prata"),
                  *(ev("relatorio.etapa", livro_id=x, fase="validacao", analise="interna", em=AGORA, gerou="aprovado; estrela bronze → sem")
                    for x in ("com-estrela", "descartado"))])
    r, = linha.no(auditoria.no_auditar)
    esperado = {c[0]: c[5] for c in casos if c[5]}
    assert {lid: _como(linha, lid) for lid in esperado} == esperado and r["de_volta_da_exclusao"] == len(esperado)
    assert {c[0] for c in casos if not c[5]} == {x[0] for x in linha.b.execute("SELECT id FROM livro WHERE situacao = 'excluido'")}
    motivos = dict(linha.b.execute("SELECT livro_id, motivo FROM passagem WHERE motivo <> '' AND para IN ('arquivo', 'farol')").fetchall())
    assert motivos["encerrada"].startswith(leu) and motivos["com-estrela"] == auditoria.PRAZO_ENCERROU and "por válido" in motivos["valido-aberto"]
    porque = linha.b.execute("SELECT gerou FROM relatorio_etapa WHERE livro_id = 'perfil' ORDER BY id DESC LIMIT 1").fetchone()[0]
    assert porque == "o livro voltou ao sistema: o Claude no Chrome leu o edital e deu a oportunidade por real («arquivar»)"
    _expurgo(linha)                                       # corre na mesma passagem, logo depois
    for _ in range(2):
        r, = linha.no(auditoria.no_auditar)
        _expurgo(linha)
        assert r["de_volta_da_exclusao"] == 0 and {lid: _como(linha, lid) for lid in esperado} == esperado
    expurgados = {x[0] for x in linha.b.execute("SELECT livro_id FROM livro_dados WHERE validacao = 'expurgado'")}
    assert not expurgados & set(esperado)                 # a validação da passagem da volta ainda os via excluídos


def test_o_que_nao_volta(linha):
    """O município de outro estado (R27), a seleção do governo de outro estado que o portão tirou (decide a titular), o que o portão de hoje também
    barraria sem ninguém ter lido, e o que teve a estrela por um prazo que a régua de hoje recusa."""
    linha.gravar([e for lid in ("cidade", "estado", "noticia", "sem-data") for e in livro(lid, "arquivo", fim=FECHOU)])
    linha.gravar([ev("livro.decupado", livro_id="cidade", validacao="expurgado", validado_em=AGORA, abrangencia="municipal_fora_go"),
                  ev("livro.decupado", livro_id="estado", validacao="expurgado", validado_em=AGORA, abrangencia="estadual_outro_estado"),
                  ev("livro.titulo", id="noticia", titulo="Pontos de cultura: resultado final do edital", atualizado_em=AGORA),
                  *(ev("certidao.contestada", id=c[0], situacao="contestado") for c in linha.b.execute(
                      "SELECT id FROM certidao WHERE livro_id = 'sem-data' AND item = 'Prazo de inscrição'")),
                  _certidao("sem-data", "Prazo de inscrição", "consulte o edital"),
                  *(ev("relatorio.etapa", livro_id=x, fase="farol", analise="interna", em=AGORA, gerou="estrela ouro → sem") for x in ("noticia", "sem-data")),
                  _veredito("cidade", "valido"), _veredito("estado", "valido"), _expulsar("cidade"), _expulsar("estado", PELO_PORTAO),
                  _expulsar("noticia"), _expulsar("sem-data")])
    assert resgate.a_voltar(linha.b, HOJE) == {}


def test_o_que_a_fonte_diz_aberto_volta_para_o_claude_conferir(linha):
    _publico(linha, "F", "analise externa", titulo="Prêmio Alfa de Projetos Comunitários", link="https://fundoalfa.org.br/novo.pdf")
    linha.gravar([ev("achado.entregue", id="a1", motor="site-do-fundo", encontrado_em=HOJE.isoformat(), titulo="Prêmio Alfa de Projetos Comunitários F",
                     link_divulgacao="https://fonte.org/1", link_oficial="https://fundoalfa.org.br/novo.pdf", decisao="aceito",
                     dados={"itens": {"Prazo de inscrição": {"valor": f"até {ABERTO}", "trecho": f"Inscrições até {ABERTO}", "pagina": 1}}}),
                  ev("livro.vinculado", achado_id="a1", livro_id="F"), _expulsar("F")])
    linha.no(auditoria.no_auditar)
    _expurgo(linha)
    assert _como(linha, "F") == ("verificacao externa", "analise externa", "sem", "sem") and resgate.a_voltar(linha.b, HOJE) == {}


def test_o_reunido_que_o_expurgo_tirou_volta_a_ser_reunido(linha):
    """Excluído, ele fazia recusar todo achado novo da oportunidade que continua viva no outro livro. Sem um livro vivo do outro lado, volta quem
    tem a prova; com o outro lado descartado pelo Claude, ninguém volta."""
    for lid in ("vivo", "u1", "u2", "f2", "u3", "f3", "u4", "f4"):
        _publico(linha, lid)
    linha.gravar([e for u, f in (("u1", "vivo"), ("u2", "f2"), ("u3", "f3"), ("u4", "f4")) for e in _reunir(u, f)]
                 + [_veredito("vivo", "encerrada"), _veredito("f2", "encerrada"), _veredito("u3", "encerrada"), _veredito("u4", "valido"), _veredito("f4", "descartar")]
                 + [_expulsar(x) for x in ("u1", "u2", "f2", "u3", "f3", "u4")] + [_expulsar("f4", "descartado na análise externa: t")])
    linha.no(auditoria.no_auditar)
    situacao = dict(linha.b.execute("SELECT id, situacao FROM livro").fetchall())
    assert situacao == {"vivo": "em trabalho", "u1": "unido", "u2": "unido", "f2": "aguardando", "u3": "aguardando", "f3": "excluido", "u4": "excluido", "f4": "excluido"}


def test_o_banco_sem_as_tabelas_nao_guarda_ninguem_e_o_erro_de_verdade_sobe():
    import sqlite3
    vazio = sqlite3.connect(":memory:")
    assert resgate.ultimos(vazio) == resgate.a_voltar(vazio, HOJE) == {} and resgate.reais(vazio) == set()
    with pytest.raises(sqlite3.OperationalError):
        resgate._sem_a_tabela(sqlite3.OperationalError("disk I/O error"))


# ------------------------------------------------------------------------------- 5. o lote diz ao Claude o que cada decisão faz
def test_o_lote_explica_as_quatro_decisoes(linha):
    """Em dezembro nenhum veredito de encerrada trouxe itens: o lote só falava em válido e descartar, e não pedia as datas do que encerrou."""
    linha.gravar(livro("Q", "analise externa", itens=[]))
    lote = analise_externa.gerar_lote(linha.b, HOJE)
    modelo = lote["formato_do_veredito"]["vereditos"][0]
    assert modelo["decisao"].split(" | ") == [*resgate.REAIS, "descartar"] and {"link_original", "edicoes_anteriores", "itens", "dispensas"} <= modelo.keys()
    assert all(f"'{d}' = " in lote["instrucoes"] for d in (*resgate.REAIS, "descartar")) and "ao menos o Prazo de inscrição" in lote["instrucoes"]
    assert modelo.keys() <= set(analise_externa.Veredito.__struct_fields__)


def test_cada_diario_tem_os_seus_julgados(tmp_path):
    """O ciclo permanente roda as passagens no mesmo processo: o que uma julgou não vale na outra, que já o lê no banco."""
    a, b = Diario(tmp_path / "a"), Diario(tmp_path / "b")
    vars(a).setdefault("julgados_da_passagem", set()).add("x")
    assert "julgados_da_passagem" not in vars(b)


# ------------------------------------------------------------------------------- 6. o que já tinha sido lido, e jogado fora, volta uma vez
LEITURA = "eventos/2026/12/31/manutencao-leitura-dos-encerrados-20261231.jsonl"


def test_a_leitura_dos_encerrados_que_se_perdeu_volta_e_da_o_selo(linha, bancos):
    """Os 1.923 itens e as 627 dispensas que o Claude leu em 444 editais encerrados de novembro, o endereço oficial de quem volta, e os quatro livros
    do mesmo edital de outro. O arquivo entra inteiro, uma vez só, e a validação seguinte dá o selo a todo livro que ganhou o prazo e encerrou."""
    with open(LEITURA, "rb") as f:
        eventos = [msgspec.json.decode(x, type=Evento) for x in f]
    certidoes = [e.dados for e in eventos if e.tipo == "certidao.gravada"]
    assert all(c["fase"] in I.LEU_O_EDITAL and c["em"] < "2026-12-24" and c["item"] in I.DOZE for c in certidoes if "da união com" not in (c.get("justificativa") or ""))
    assert all(auditoria.recusa(c) is None if c["situacao"] == "comprovado" else I.dispensa_valida(c["item"], c["justificativa"])
               for c in certidoes if "da união com" not in (c.get("justificativa") or ""))
    uniao = {e.dados["livro_unido"]: e.dados["livro_que_fica"] for e in eventos if e.tipo == "livro.unido"}
    ids = {e.dados.get("livro_id") or e.dados.get("id") for e in eventos if e.tipo != "livro.unido"} | set(uniao) | set(uniao.values())
    linha.gravar([x for i in sorted(ids) for x in livro(i, "arquivo", fim=FECHOU, itens=[]) if x.tipo != "certidao.gravada"]
                 + [ev("achado.entregue", id=e.dados["achado_id"], motor="t", encontrado_em=AGORA, titulo="t", link_divulgacao="https://t.org/1", dados={}, decisao="aceito")
                    for e in eventos if e.tipo == "livro.vinculado"]
                 + [ev("documento.registrado", sha256=s, url=f"https://t.org/{s}.pdf", obtido_em=AGORA) for s in {c.get("documento_sha256") for c in certidoes} - {None}])
    linha.gravar(eventos)
    total = linha.b.execute("SELECT COUNT(*) FROM certidao").fetchone()[0]
    linha.gravar(eventos)
    assert linha.b.execute("SELECT COUNT(*) FROM certidao").fetchone()[0] == total == len(certidoes)
    linha.no(auditoria.no_auditar)
    com_prazo = {c["livro_id"] for c in certidoes if c["item"] == "Prazo de inscrição" and auditoria.ler_prazo(c["valor"], False, HOJE, HOJE)[2]}
    sem_nada = {r[0] for r in linha.b.execute("SELECT id FROM livro WHERE estrela = 'sem' AND selo_livro = 'sem'")}         # a data futura dá a estrela
    com_selo = {r[0] for r in linha.b.execute("SELECT id FROM livro WHERE estrela = 'sem' AND selo_livro <> 'sem'")}
    assert not com_prazo & sem_nada and len(com_prazo & com_selo) > 300
    assert len(uniao) == 4 and {_como(linha, x)[0] for x in uniao} == {"unido"} and "unido" not in {_como(linha, x)[0] for x in uniao.values()}
