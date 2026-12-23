"""23/12/2026 (a validação diária): o livro que fecha hoje girando entre o Farol e a fila das 21h à meia-noite; o veredito
recusado guardado como se fosse importação; a primeira noite da volta aos sites oficiais, que reabriu livros arquivados com aviso
de privacidade e parecer eleitoral; e o ruído novo do Espião."""
import json
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import msgspec
from conftest import AGORA, ev
from test_linha_cartorio import aplicar, etapa
from test_linha_cartorio import livro as livro_na_fase
from test_mapa_original import motor

from eldorado.base.cartorio import analise_externa as ae
from eldorado.base.cartorio.cartorio import Cartorio
from eldorado.base.cartorio.regua import PRAZO_ABERTO
from eldorado.base.cerebro.regencia import achado_para_evento
from eldorado.base.missao import regras_portao as P
from eldorado.base.missao.oportunidades import MissaoOportunidades
from eldorado.base.nucleo.contratos import Achado
from eldorado.motores.acesso.escada import Bloqueado
from eldorado.motores.descoberta import mapa_original as M
from eldorado.motores.descoberta.pistas import Pista
from eldorado.motores.pilotos import espiao as E

HOJE = date(2026, 12, 23)


# ---------------------------------------------------------------- a data de Brasília
def test_o_prazo_que_fecha_hoje_vale_ate_a_meia_noite_de_brasilia():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE d(situacao_prazo TEXT, inscricao_fim TEXT)")
    hoje = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
    con.executemany("INSERT INTO d VALUES ('aberta', ?)", [(hoje.isoformat(),), ((hoje - timedelta(days=1)).isoformat(),)])
    assert [f for (f,) in con.execute("SELECT inscricao_fim FROM d WHERE " + PRAZO_ABERTO)] == [hoje.isoformat()]
    fixo = PRAZO_ABERTO.replace("date('now',", "date('2026-12-23 00:31:25',")      # 21h31 de 22/12 em Brasília
    assert fixo != PRAZO_ABERTO
    con.execute("DELETE FROM d")
    con.execute("INSERT INTO d VALUES ('aberta', '2026-12-22')")
    assert con.execute("SELECT count(*) FROM d WHERE " + fixo).fetchone()[0] == 1


def test_nenhuma_regua_do_prazo_usa_a_data_de_londres():
    for f in ("eldorado/base/cartorio/regua.py", "eldorado/base/painel/sala.py"):
        codigo = "\n".join(x for x in Path(f).read_text(encoding="utf-8").splitlines() if not x.lstrip().startswith("#"))
        assert not re.search(r"date\('now'\)", codigo), f


# ---------------------------------------------------------------- o veredito recusado deixa a marca
def test_a_recusa_deixa_a_marca_ao_lado_do_arquivo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pasta = tmp_path / "verificacao"
    (pasta / "vereditos").mkdir(parents=True)
    (tmp_path / "dados").mkdir()
    sqlite3.connect(tmp_path / "dados/biblioteca.db").close()
    respostas = {"veredito-a.json": [{"recusado": "R41 — veredito recusado por inteiro, nada importado: faltam 8"}],
                 "veredito-b.json": [{"livro": "B", "arquivado": True}]}
    for n in respostas:
        (pasta / "vereditos" / n).write_text(json.dumps({"nome": n}))
    monkeypatch.setattr(ae, "trazer_vereditos_novos", lambda p: [])
    monkeypatch.setattr(ae, "importar", lambda corpo, *a, **k: respostas[json.loads(corpo)["nome"]])

    def parar(*a, **k):
        raise StopIteration            # o resto do nó não interessa a esta prova
    monkeypatch.setattr("eldorado.base.cartorio.importar_ouro.importar_pasta", parar)
    try:
        ae.no_analise_externa([], {"dados": str(tmp_path / "dados"), "pasta": str(pasta)}, SimpleNamespace(diario=None))
    except StopIteration:
        pass
    imp = pasta / "vereditos/importados"
    assert "faltam 8" in (imp / "veredito-a.RECUSADO.txt").read_text(encoding="utf-8")
    assert (imp / "veredito-b.json").exists() and not (imp / "veredito-b.RECUSADO.txt").exists()


# ---------------------------------------------------------------- a volta aos sites oficiais
def test_o_arquivo_com_uma_palavra_do_livro_precisa_ser_de_edital():
    pal = M.palavras_proprias("TAC ambiental via Ministério Público")
    casa = "https://www.mpf.mp.br/"
    assert M.relevancia(casa + "servicos/lgpd/aviso-de-privacidade-ministerio-publico.pdf", pal, None) is None
    assert M.relevancia(casa + "legislacao/notas-tecnicas/nt0820-licenciamentoambiental.pdf", pal, None) is None
    assert M.relevancia(casa + "destinacao/edital-de-projetos-ambiental-2027.pdf", pal, None)
    assert M.relevancia(casa + "destinacao/anexo-ii-plano-ambiental.pdf", pal, None)


def test_o_resultado_e_a_edicao_passada_nao_sao_a_proxima_edicao():
    for u in ("https://fbb.org.br/2025/03/11/premio-de-tecnologia-social/", "https://x.org/medium-grants/medium-grants-2021/",
              "https://x.go.gov.br/resultado-final-de-habilitacao-aldir-blanc-001-2026/", "https://fbb.org.br/2026/06/10/premio-revela-vencedores/",
              "https://fas.org/edital-da-fas-habilita-32-propostas-indigenas/"):
        assert M.passada(u, HOJE), u
    for u in ("https://fbb.org.br/2026/06/22/lanca-edital-reflorestar-2026/", "https://x.org/medium-grants/medium-grants-2026/",
              "https://x.org/editais/fundo-de-apoio/", "https://x.org/edital-2025-2026/", "https://x.org/edital-8-2027/"):
        assert not M.passada(u, HOJE), u
    assert not M.passada("https://x.org/wp-content/uploads/2026/12/edital.pdf", date(2027, 1, 10))      # a virada do ano não apaga dezembro


def test_o_nome_da_casa_nao_e_assunto_do_livro():
    pal = {"amazonas", "indigenas"}
    site = [Pista(titulo="", link=f"https://fas.org/fundacao-amazonas-noticia-{n}/", origem="") for n in range(150)]
    site += [Pista(titulo="", link="https://fas.org/edital-indigenas/", origem="")]
    assert M.palavras_da_casa(site, pal) == {"amazonas"}
    assert M.palavras_da_casa(site[:50], pal) == set()                                                    # o site pequeno não dá medida


def test_so_o_livro_arquivado_dispensa_o_resultado(monkeypatch, tmp_path):
    m = motor(tmp_path)
    url = "https://x.org/resultado-do-edital-fundo-anapolina-quilombola-2026/"
    monkeypatch.setattr(M, "urls_recentes", lambda b, r: ([Pista(titulo="", link=url, origem="", data=date.today().isoformat())], True))

    def fora(u, leves=False):
        raise Bloqueado("404")
    monkeypatch.setattr(m.escada, "buscar", fora)
    livro = {"id": "L", "titulo": "Fundo Anapolina Quilombola", "link_oficial": "https://x.org/fundo", "numero": None}
    assert m.vigiar_original({**livro, "fase": "arquivo"}) == []
    (tmp_path / "b").mkdir()
    m2 = motor(tmp_path / "b")
    monkeypatch.setattr(m2.escada, "buscar", fora)
    assert [a.link_divulgacao for a in m2.vigiar_original({**livro, "fase": "analise externa"})] == [url]


def _da_volta(gravador, bancos, diario, lid, origem):
    a = Achado(id=f"m-mapa-{lid}", motor="m", encontrado_em="2026-12-23", titulo="TAC", link_divulgacao="https://mpf.mp.br/parecer.pdf",
               link_oficial="https://mpf.mp.br/parecer.pdf", dados={"livro_id": lid, "origem": origem})
    assert gravador.aplicar([ev("achado.entregue", **achado_para_evento(a), decisao="aceito", motivo="informação pedida")]).ok
    return Cartorio(bancos["biblioteca"], MissaoOportunidades(), diario).processar([msgspec.to_builtins(a)])


def test_a_ficha_arquivada_nao_troca_o_link_pela_pagina_que_nao_e_edital(gravador, bancos, diario, tmp_path):
    b = bancos["biblioteca"]
    assert gravador.aplicar(livro_na_fase("E", "arquivo", fim="30/09/2026")).ok
    assert gravador.aplicar([ev("livro.links", id="E", link_divulgacao="https://mpf.mp.br/divulgacao", atualizado_em=AGORA)]).ok
    oficial = b.execute("SELECT link_oficial FROM livro WHERE id='E'").fetchone()[0]
    _da_volta(gravador, bancos, diario, "E", "mapa do site original")
    aplicar(gravador, tmp_path)
    assert etapa(b, "E") == "arquivo"
    assert tuple(b.execute("SELECT link_divulgacao, link_oficial FROM livro WHERE id='E'").fetchone()) == ("https://mpf.mp.br/divulgacao", oficial)


def test_a_proxima_edicao_continua_levando_o_link_novo(gravador, bancos, diario, tmp_path):
    b = bancos["biblioteca"]
    assert gravador.aplicar(livro_na_fase("N", "arquivo", fim="30/11/2099")).ok
    _da_volta(gravador, bancos, diario, "N", "mapa do site original")
    aplicar(gravador, tmp_path)
    assert etapa(b, "N") != "arquivo"
    assert b.execute("SELECT link_divulgacao FROM livro WHERE id='N'").fetchone()[0] == "https://mpf.mp.br/parecer.pdf"


# ---------------------------------------------------------------- o ruído do Espião
def test_o_portao_barra_o_ruido_das_madrugadas():
    for t in ("Vaga: Assistente Administrativo - PNUD. Brasília, DF", "MAB celebra conquistas da luta dos atingidos em todo o Brasil",
              "Deputado Gilson Marques divulga destino de R$ 40 milhões", "Acelen Acender Candeias completa 2 anos",
              "Educação de Jovens e Adultos: Como se inscrever na EJA durante todo o ano",
              "Com nova modalidade, Sicoob Saúde 2026 abre inscrições para corrida pelo Dia Mundial do Coração",
              "História da operação do sistema interligado nacional - ONS", "11º Congresso GIFE – Fronteiras da Ação Coletiva",
              "CRI-JHSF-Prospecto-Definitivo.pdf - Itau", "Prospecto Preliminar - Banco Daycoval", "Página não encontradaPostos de Combustíveis | Rede Buffon",
              "Instituto Assaí inicia campanha de arrecadação de alimentos no Alto Tietê",
              "Oito projetos sociais de São Bento do Sul receberão apoio financeiro em 2027",
              "EDITAL DE ABERTURA DE INSCRIÇÕES E DE PROCEDIMENTOS DOS CONCURSOS DE REMOÇÃO 2026"):
        assert P.nao_e_oportunidade({"titulo": t, "url": "https://exemplo.org/x"}), t


def test_o_portao_mantem_os_editais():
    for t in ("EDITAL MUSEU VALE APOIA 2026", "EDITAL DO PROGRAMA CEGÁS DE RESPONSABILIDADE SOCIAL 2026-2027", "Futuro Bem Maior - Movimento Bem Maior",
              "Edital AstraZeneca para Projetos de ONGs", "MMA lança edital para Seleção de Entidades Implementadoras do Fundo de Adaptação",
              "Sanofi recebe propostas de organizações sociais para apoiar projetos de saúde", "Prêmio Isabel Salgado"):
        assert P.nao_e_oportunidade({"titulo": t, "url": "https://exemplo.org/edital"}) is None, t


def test_o_espiao_barra_a_pagina_e_mantem_a_chamada():
    for h in ("impactfundingsolutions.com", "beta.sympla.com.br", "www.idealist.org", "poder360.com.br"):
        assert E.RUIDO_DOMINIO.search(h), h
    assert not E.RUIDO_DOMINIO.search("egrants.com.ua")            # publica edital real aberto a outros países (2 vereditos do Chrome)
    for c in ("/contato/", "/como-ajudar/mcdia-feliz/", "/comunicacao/acelen-completa-2-anos/", "/dr/legislacao-consolidada/portaria/2026"):
        assert E.RUIDO_CAMINHO.search(c), c
    for c in ("/futuro-bem-maior/", "/editais/edital-novos-distritos/", "/politica-de-patrocinio"):
        assert not E.RUIDO_CAMINHO.search(c), c
