"""02/01/2027 (parecer dos motores, seção 6, item 2): o leitor de prazo.

A página com «Prazo de inscrição» numa linha e a data na de baixo saía «sem prazo», e a data escrita em 2027-01-31 ou em outra língua também.
A data de publicação, de resultado, de recurso ou de evento nunca é prazo de inscrição. E a página que NÃO ABRIU não foi lida: não pode ser
recusada como «sem prazo»; é pedida de novo no dia seguinte."""
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

import eldorado.motores.canal.motor as mm
from eldorado.motores.acesso.escada import Bloqueado, Indisponivel

HOJE, FIM = date(2027, 1, 2), date(2027, 1, 31)
ENCHE = "<p>O edital apoia projetos de organizações da sociedade civil, com as regras de participação e os documentos pedidos.</p>" * 6


@pytest.fixture(autouse=True)
def hoje(monkeypatch):
    dia = [HOJE]
    monkeypatch.setattr(mm, "hoje_local", lambda: dia[0])
    monkeypatch.setattr(mm, "_agora", lambda: f"{dia[0].isoformat()}T12:00:00+00:00")
    return dia


def prazo(t, **k):
    return mm._prazo_vigente_no_texto(t, **k)


@pytest.mark.parametrize("texto", [
    "Prazo de inscrição\n31/01/2027", "Inscrições até\n31 de janeiro de 2027", "Inscrições\n10/12/2026 a 31/01/2027", "Prazo\n:\n31/01/2027",
    "Data limite:\n\n  domingo, 31/01/2027", "As propostas são recebidas até o dia\n31 de\njaneiro de 2027, às 18h", "Application deadline\nJanuary 31, 2027",
    "Inscrições de 10 de dezembro de 2026\na 31 de janeiro de 2027", "Publicação do edital\n10/12/2026\nInscrições\n31/01/2027\nResultado\n10/02/2027"])
def test_a_data_na_linha_de_baixo_do_rotulo(texto):
    assert prazo(texto) == FIM


@pytest.mark.parametrize("texto", [
    "Inscrições até 2027-01-31", "encerramento_das_inscricoes: 2027-01-31T17:59", "Inscrições de 10/12/2026-31/01/2027", "Inscrições até 31-01-2027",
    "Deadline: Jan 31, 2027", "Applications close on 31 January 2027", "Apply by Jan. 31, 2027", "Proposals are due by January 31st, 2027",
    "Date limite de dépôt des candidatures : 31 janvier 2027", "Candidatures jusqu'au 31 janv. 2027", "Date de clôture\n31 janvier 2027",
    "Bewerbungsfrist: 31. Januar 2027", "Einreichungen sind bis zum 31.01.2027 möglich", "Antragsfrist\n31. Jänner 2027",
    "Scadenza: 31 gennaio 2027", "Le domande vanno inviate entro il 31 gennaio 2027", "Fecha límite: 31 de enero de 2027",
    "Inscrições até 31 jan. 2027"])
def test_as_formas_de_escrever_a_data_em_seis_linguas(texto):
    assert prazo(texto) == FIM


@pytest.mark.parametrize("texto", [
    "Inscrições abertas das 8h do dia 10/12/2026 às 17h59 do dia 31/01/2027",
    "De 10/12/2026 até 31/01/2027", "As propostas são recebidas entre os dias 10 de dezembro de 2026 e 31 de janeiro de 2027",
    "Inscrições abertas a partir da data de publicação no Diário Oficial até 31/01/2027", "As inscrições para o evento vão até 31/01/2027",
    "25/01/2027: resultado parcial 31/01/2027: fim das inscrições", "Inscrições para receber recursos financeiros até 31/01/2027"])
def test_a_inscricao_escrita_de_outros_jeitos(texto):
    assert prazo(texto) == FIM


@pytest.mark.parametrize("texto", [
    "Publicado em\n02/01/2027", "Publicado em 02/01/2027", "Posted\nJan 31, 2027", "Inscrições abertas para o Edital Vida Nova\n02/01/2027",
    "Cidade abre inscrições para editais culturais 02/01/2027", "Inscrições\n02/01/2027", "Plazo para recursos hasta el 31 de enero de 2027",
    "Resultado\n31/01/2027", "O resultado será divulgado até 31/01/2027", "Divulgação do resultado das inscrições: até 31/01/2027",
    "Inscrições até 20/12/2026 Resultado 31 de janeiro de 2027", "Inscrições até 20/12/2026, com resultado até 31/01/2027",
    "Results will be announced by January 31, 2027", "Résultats : au plus tard le 31 janvier 2027", "Bekanntgabe der Ergebnisse bis zum 31. Januar 2027",
    "Graduatoria entro il 31 gennaio 2027", "Prazo de recurso\n31/01/2027", "Recurso\nPrazo\n31/01/2027", "Prazo para interposição de recursos até 31/01/2027",
    "Prazo para recursos contra o indeferimento da inscrição: 31/01/2027", "Evento\n31/01/2027", "O evento vai até 31/01/2027",
    "Inscrições para expositores da feira, evento a ser realizado de 10/12/2026 a 31/01/2027", "Vigência: até 31/01/2027", "Prazo de execução: 31/01/2027",
    "Prazo para impugnação do edital: até 31/01/2027", "Prazo para esclarecimentos até 31/01/2027",
    # o cronograma com a data antes da etapa: a de baixo é da etapa seguinte
    "10/12/2026\nInscrições\n31/01/2027\nResultado", "Cronograma\n10/12/2026\nInscrições\n31/01/2027\nResultado",
    "Período\n10/01/2027\nResultado\n31/01/2027\nRecurso", "10/12/2026: inscrições 31/01/2027: resultado"])
def test_a_data_de_outra_etapa_nunca_e_prazo_de_inscricao(texto):
    assert prazo(texto) is None


def test_sem_o_ano_so_com_a_data_da_publicacao_tambem_na_linha_de_baixo():
    assert prazo("Inscrições até\n31 de janeiro") is None
    assert prazo("Inscrições até\n31 de janeiro", publicado="2026-12-28") == FIM


def test_o_prazo_que_acaba_hoje_ainda_vale():
    for t in ("Inscrições até 02/01/2027", "Prazo de inscrição\n02/01/2027", "Inscrições: 10/12/2026 a 02/01/2027"):
        assert prazo(t) == HOJE, t


def test_a_linha_enorme_nao_trava_a_leitura():
    import time
    for t in ("31/01/2027 a " * 9000, "prazo\n31/01/2027\n" * 9000, "a" * 200000):
        inicio = time.process_time()
        prazo(t)
        assert time.process_time() - inicio < 15


# ------------------------------------------------------------------ «não consegui abrir» não é «li e não tem prazo»
TOML = """[motor]
id = "teste-prazo"
nome = "Teste"
categoria = "x"
finalidade = "x"
[lexico]
termos = ["edital"]
exige_prazo = true
[leitura]
paginas_dos_achados = true
seguir_oficial = true
[canivete]
ligado = false
subpaginas = false
ponte_br = false
[[fonte]]
nome = "Lista"
url = "https://fundo.exemplo.org.br/editais"
tipo = "pagina"
"""
LISTA, PAG = "https://fundo.exemplo.org.br/editais", "https://fundo.exemplo.org.br/e/vida-nova"


def _pagina(corpo):
    return f"<html><head><title>Edital Vida Nova</title></head><body><article><h1>Edital Vida Nova</h1>{ENCHE}{corpo}</article></body></html>"


ABERTA = _pagina("<h3>Prazo de inscrição</h3><p>31/01/2027</p>")
SEM_PRAZO = _pagina("<p>As inscrições já acabaram.</p>")


@pytest.fixture
def acionar(tmp_path, monkeypatch, hoje):
    """Um acionamento do motor num dia, com um site de mentira (endereço → texto ou erro). Devolve os achados, o que foi pedido e o motor."""
    (tmp_path / "m.toml").write_text(TOML, encoding="utf-8")

    def rodar(dia, site):
        hoje[0] = dia
        m = mm.MotorCanal(tmp_path / "m.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
        pedidos = []

        def buscar(url, *_a, **_k):
            pedidos.append(url)
            r = site.get(url, Indisponivel("status 404: a página não existe"))
            if isinstance(r, Exception):
                raise r
            return SimpleNamespace(conteudo=r.encode(), url=url, degrau="1", copia_arquivada=False)
        monkeypatch.setattr(m.escada, "buscar", buscar)
        return [a.link_divulgacao for a in m.buscar(None)], pedidos, m
    return rodar


def _site(pagina, **outros):
    return {LISTA: f'<html><body><a href="{PAG}">Edital Vida Nova para organizações</a></body></html>', PAG: pagina, **outros}


FORA = Bloqueado("nenhum degrau conseguiu (status 503)")


def test_a_pagina_que_nao_abriu_volta_no_dia_seguinte_mesmo_sem_mudanca_na_lista(acionar):
    achados, _, m = acionar(HOJE, _site(FORA))
    relato = " ".join(m.relatorio)
    assert not achados and "não abriu: volta no dia seguinte" in relato and "sem prazo de inscrição vigente" not in relato
    assert "não abriram" in m.estado._fonte("Lista")["situacao"]
    achados, _, m = acionar(HOJE + timedelta(days=1), _site(ABERTA))             # a lista é a mesma: antes, «sem mudança», e o edital se perdia
    assert achados == [PAG] and "Lista: sem mudança desde a última leitura" in m.relatorio
    assert not acionar(HOJE + timedelta(days=2), _site(ABERTA))[0]               # entregue uma vez só


def test_no_mesmo_dia_a_pagina_que_nao_abriu_nao_e_pedida_de_novo(acionar):
    acionar(HOJE, _site(FORA))
    assert PAG not in acionar(HOJE, _site(ABERTA))[1]                            # R49: uma leitura por dia em cada local


def test_a_pagina_lida_e_sem_prazo_e_recusada_como_antes(acionar):
    achados, _, m = acionar(HOJE, _site(SEM_PRAZO))
    assert not achados and "sem prazo de inscrição vigente na página lida" in " ".join(m.relatorio)
    assert PAG not in acionar(HOJE + timedelta(days=1), _site(ABERTA))[1]


def test_a_que_abre_depois_e_nao_tem_prazo_sai_da_fila(acionar):
    acionar(HOJE, _site(FORA))
    assert not acionar(HOJE + timedelta(days=1), _site(SEM_PRAZO))[0]
    assert PAG not in acionar(HOJE + timedelta(days=2), _site(ABERTA))[1]


def test_a_que_nao_existe_nao_entra_na_fila_e_a_fila_tem_fim(acionar):
    acionar(HOJE, _site(Indisponivel("status 404: a página não existe")))
    assert PAG not in acionar(HOJE + timedelta(days=1), _site(ABERTA))[1]


def test_a_fila_tenta_todo_dia_e_desiste_depois_do_prazo_dela(acionar):
    from eldorado.motores.canal.estado import NAO_ABRIU_DIAS
    acionar(HOJE, _site(FORA))
    for n in (1, 2, NAO_ABRIU_DIAS):
        assert PAG in acionar(HOJE + timedelta(days=n), _site(FORA))[1]
    assert PAG not in acionar(HOJE + timedelta(days=NAO_ABRIU_DIAS + 1), _site(FORA))[1]


def test_o_edital_que_nao_abriu_tambem_volta(acionar):
    """A divulgação abriu e não diz o prazo; o edital dela, onde ele está, não abriu."""
    pdf = "https://fundo.exemplo.org.br/arquivos/edital-vida-nova.html"
    divulga = _pagina(f'<p><a href="{pdf}">Edital completo Vida Nova</a></p>')
    achados, pedidos, m = acionar(HOJE, _site(divulga, **{pdf: FORA}))
    assert pdf in pedidos and not achados and "não abriu: volta no dia seguinte" in " ".join(m.relatorio)
    assert acionar(HOJE + timedelta(days=1), _site(divulga, **{pdf: ABERTA}))[0] == [PAG]


def test_o_motor_modelo_explica_a_regra():
    from pathlib import Path
    assert "prazo_vigente.py" in Path("eldorado/base/motor_modelo/modelo.toml").read_text(encoding="utf-8")
