"""17/12/2026: o aprendizado dos vereditos de 14/12 e do expurgo de 14/12 no Claude no Chrome.

Casos reais: o ruído medido no Chrome é barrado ou marcado como divulgação; o que o Chrome validou continua passando."""
import json
import sqlite3
from datetime import date
from pathlib import Path

from eldorado.base.cartorio import auditoria as A
from eldorado.base.cartorio import origem as O
from eldorado.motores.pilotos import espiao as E

HOJE = date(2026, 12, 17)


def test_espiao_barra_enciclopedia_vaga_e_portal_pago():
    for h in ("grokipedia.com", "humanidades.com", "www.infopedia.pt", "vagas.solides.com.br", "usafundingapplications.org"):
        assert E.RUIDO_DOMINIO.search(h), h
    for c in ("/openings/analista", "/who-we-are/", "/relatorio_anual/2024", "/campanhas/natal", "/clientes"):
        assert E.RUIDO_CAMINHO.search(c), c


def test_espiao_mantem_o_que_o_chrome_validou():
    assert not E.RUIDO_DOMINIO.search("www.rainforesttrust.org")
    assert not E.RUIDO_DOMINIO.search("www.misereor.org")
    assert not E.RUIDO_CAMINHO.search("/get-involved/apply-for-funding/")
    assert not E.RUIDO_CAMINHO.search("/envie-seu-projeto/")


def test_republicador_estrangeiro_e_indicio_de_divulgacao():
    lista = json.loads(Path("config/missao/republicadores.json").read_text(encoding="utf-8"))["agregador"]
    for h in ("instrumentl.com", "leveragehub.net", "grantmeridian.com", "opportunitiesforyouth.org"):
        assert h in lista
    assert O.eh_republicador("https://leveragehub.net/gef-small-grants-programme-2026/")


def test_data_no_endereco_da_o_ano_ao_prazo_sem_ano():
    assert A.data_no_endereco("https://afinamenina.com.br/2026/02/18/programa-de-mentorias") == "2026-02-18"
    assert A.data_no_endereco("https://nossacausa.com/2026/01/edital-apoia-projetos") == "2026-01-01"
    assert A.data_no_endereco("https://www.ica-ip.pt/pt/concursos/apoio-ao-cinema/2025/coproducao") is None   # só o ano: o ciclo
    ref = date.fromisoformat(A.data_no_endereco("https://afinamenina.com.br/2026/02/18/x"))
    assert A.ler_prazo("27 de fevereiro", False, ref, HOJE)[0] == "encerrada"


def test_publicacoes_usa_o_endereco_so_sem_a_data_da_fonte():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE achado (livro_id TEXT, publicado_em TEXT, link_oficial TEXT, link_divulgacao TEXT)")
    con.executemany("INSERT INTO achado VALUES (?,?,?,?)", [
        ("L1", None, None, "https://x.com.br/2026/03/10/edital"),
        ("L2", "2026-05-01", None, "https://y.org/2025/01/02/edital"),
        ("L2", None, None, "https://y.org/2025/01/02/edital"),
        ("L3", None, None, "https://z.org/2099/01/edital")])
    pub = A.publicacoes(con)
    assert pub["L1"] == "2026-03-10"
    assert pub["L2"] == "2026-05-01"
    assert "L3" not in pub
