"""A manutenção da coleta de 24/12/2026: o que a coleta deixava de ler sem ninguém ver.

1. A edição do diário que não abriu no dia volta a ser pedida nos dias seguintes, até abrir. O Diário Oficial da União ficou 26 dias
   sem leitura, e as 18 edições de 26/11 a 21/12 nunca mais seriam pedidas: a rota aprendida respondia sem os dados, nenhum outro
   degrau tinha a vez, e a fonte só pede ontem e hoje."""

import json
import re
import shutil
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import pytest

from eldorado.motores.acesso.escada import Bloqueado, Escada, Pendente, Resposta
from eldorado.motores.canal import motor as M
from eldorado.motores.canal.motor import MotorCanal

CONFIG = Path("eldorado/motores/canal/config")
BASE = '''
[motor]
id = "prova"
nome = "Prova"
categoria = "Portais"
finalidade = "provar"
uf = "GO"
%s
[acesso]
degraus = ["api"]
intervalo_s = 0
[leitura]
paginas_dos_achados = false
[canivete]
ligado = false
ponte_br = false
subpaginas = false
[lexico]
termos = ["re:edital|chamamento"]
'''


class Degrau:
    """Um degrau da escada que responde pelo cenário e anota o que lhe pediram."""
    pesado = False

    def __init__(self, nome, responde):
        self.nome, self.responde, self.pedidos = nome, responde, []

    def buscar(self, url, tempo):
        self.pedidos.append(url)
        return self.responde(url)


def escada(*degraus) -> Escada:
    return Escada(list(degraus), intervalo_padrao=0, tentativas=1)


def motor(tmp_path, fontes: str, *degraus) -> MotorCanal:
    """O motor de uma execução: a cada chamada, um processo novo, que só sabe o que o anterior gravou no Cérebro."""
    (tmp_path / "m.toml").write_text(BASE % fontes, encoding="utf-8")
    m = MotorCanal(tmp_path / "m.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.escada = escada(*degraus)
    return m


def links(m) -> list[str]:
    return sorted(a.link_divulgacao for a in m.buscar(None))


def situacao(m, fonte: str) -> str:
    return m.estado._fonte(fonte)["situacao"]


@pytest.fixture
def calendario(monkeypatch):
    """O dia em que o motor roda (o de Brasília e a hora gravada nos eventos andam juntos)."""
    class Calendario:
        dia = date(2026, 11, 25)
    c = Calendario()
    monkeypatch.setattr(M, "hoje_local", lambda: c.dia)
    monkeypatch.setattr(M, "_agora", lambda: f"{c.dia.isoformat()}T12:00:00+00:00")
    return c


# ------------------------------------------------------- 1. a edição que não abriu volta a ser pedida (o Diário Oficial da União)
DIARIO = '''
[[fonte]]
nome = "Leitura do Jornal"
url = "https://www.in.gov.br/leiturajornal?data={dia}&secao={secao}"
tipo = "api"
json_em = "script#params"
valores = { dia = ["{hoje:%d-%m-%Y}", "{hoje-1:%d-%m-%Y}"], secao = ["do1", "do3"] }
[fonte.caminhos]
itens = "jsonArray[*]"
titulo = "title"
link = "join('', ['https://www.in.gov.br/web/dou/-/', urlTitle])"
'''
INICIAL = ("<!doctype html><html><head><title>Imprensa Nacional</title></head><body>" + "<p>Portal da Imprensa Nacional: notícias.</p>" * 5
           + "</body></html>").encode()


def edicao(url: str, atos: int = 1) -> Resposta:
    """A página da Leitura do Jornal, com os chamamentos daquela seção e daquele dia no bloco de dados que a fonte lê."""
    dia, secao = re.search(r"data=([\d-]+)&secao=(\w+)", url).groups()
    itens = [{"title": f"Edital de chamamento público nº {n}, {secao}, edição de {dia}", "urlTitle": f"edital-{n}-{secao}-{dia}"} for n in range(atos)]
    return Resposta(url, 200, (f"<!doctype html><html><body><p>Leitura do Jornal, edição de {dia}</p><script id='params' type='application/json'>"
                               f"{json.dumps({'jsonArray': itens})}</script></body></html>").encode(), "text/html")


def pagina_inicial(url: str) -> Resposta:
    return Resposta(url, 200, INICIAL, "text/html")


def nao_existe(url: str) -> Resposta:
    return Resposta(url, 404, INICIAL, "text/html")


def dias_de(enderecos) -> set[date]:
    return {date(int(a), int(m), int(d)) for x in enderecos for d, m, a in re.findall(r"(\d{2})-(\d{2})-(\d{4})", x)}


def test_a_edicao_que_nao_abriu_volta_a_ser_pedida_ate_abrir(tmp_path, calendario):
    """O caso do Diário Oficial da União, com o tempo encurtado: 12 dias respondendo a página inicial do site no lugar da edição. Na
    volta, o motor lê a edição do dia e, a cada dia, mais algumas das que faltaram, sem pedir duas vezes a que já abriu."""
    fora, pedidos, trouxe = [False], Counter(), set()
    site = Degrau("1 · API", lambda u: pagina_inicial(u) if fora[0] else edicao(u))

    def um_dia() -> int:
        site.pedidos.clear()
        trouxe.update(links(motor(tmp_path, DIARIO, site)))
        return len(site.pedidos)
    um_dia()                                                            # 25/11: lidas as edições de 24 e 25
    fora[0] = True
    while calendario.dia < date(2026, 12, 7):
        calendario.dia += timedelta(days=1)
        assert um_dia() == 1                                            # uma tentativa por leitura, enquanto a página não vem
    fora[0] = False
    por_dia = []
    while calendario.dia < date(2026, 12, 20):
        calendario.dia += timedelta(days=1)
        por_dia.append(um_dia())
        pedidos.update(site.pedidos)
    perdidas = {date(2026, 11, 26) + timedelta(days=n) for n in range(12)}
    assert perdidas <= dias_de(trouxe) and len([x for x in trouxe if dias_de([x]) <= perdidas]) == 24     # as duas seções de cada dia
    assert max(por_dia) <= 4 + M.POR_LER_POR_VEZ and por_dia[-1] == 4    # aos poucos; em dia, só ontem e hoje
    assert max(n for u, n in pedidos.items() if dias_de([u]) <= perdidas) <= 2      # a de ontem entra de novo pela janela de hoje


def test_o_dia_sem_nenhuma_leitura_tambem_e_pedido_depois(tmp_path, calendario):
    """O sistema parado (18/11, 26/11 e 17/12): a edição dos dias em que o motor nem rodou é pedida na volta."""
    site = Degrau("1 · API", edicao)
    links(motor(tmp_path, DIARIO, site))
    calendario.dia += timedelta(days=5)
    trouxe = links(motor(tmp_path, DIARIO, site))
    calendario.dia += timedelta(days=1)
    trouxe += links(motor(tmp_path, DIARIO, site))
    assert dias_de(trouxe) == {date(2026, 11, 26) + timedelta(days=n) for n in range(6)}


def test_a_edicao_da_fila_que_falha_de_novo_espera_o_dia_seguinte_e_nao_prende_as_outras(tmp_path, calendario):
    """A edição do dia abriu (domingo: vazia) e a de 27/11 continua fora do ar: a fonte está lida, ninguém volta ao site no mesmo dia
    (R49), e a que falhou vai para o fim da fila, atrás das que abrem."""
    site = Degrau("1 · API", lambda u: pagina_inicial(u) if "27-11-2026" in u else edicao(u, atos=0))
    links(motor(tmp_path, DIARIO, site))
    calendario.dia = date(2026, 11, 29)                                 # domingo; ninguém leu de quinta (26) a sábado
    m = motor(tmp_path, DIARIO, site)
    assert links(m) == [] and situacao(m, "Leitura do Jornal") != "erro"
    assert sum("27-11-2026" in u for u in site.pedidos) == 1            # uma falha, e a fila espera o dia seguinte
    site.pedidos.clear()
    assert links(motor(tmp_path, DIARIO, site)) == [] and site.pedidos == []
    for _ in range(2):
        calendario.dia += timedelta(days=1)
        links(motor(tmp_path, DIARIO, site))
    assert sum("26-11-2026" in u for u in site.pedidos) == 2            # as duas seções do dia 26, com o 27 ainda fora do ar


def test_a_secao_que_falhou_na_leitura_do_dia_so_volta_no_dia_seguinte(tmp_path, calendario):
    """Uma seção de hoje abriu e a outra não: a que falhou fica na fila e não é pedida duas vezes na mesma leitura, que passa às perdidas."""
    perdida = "https://www.in.gov.br/leiturajornal?data=20-11-2026&secao=do1"
    site = Degrau("1 · API", lambda u: pagina_inicial(u) if "25-11-2026&secao=do3" in u else edicao(u))
    m = motor(tmp_path, DIARIO, site)
    m.estado.gravar_assinatura("por ler · Leitura do Jornal", json.dumps({perdida: {"em": "2026-11-20"}}), "2026-11-24T12:00:00+00:00")
    assert len(links(m)) == 4 and perdida in site.pedidos and max(Counter(site.pedidos).values()) == 1
    assert list(json.loads(m.estado.assinatura("por ler · Leitura do Jornal"))) == ["https://www.in.gov.br/leiturajornal?data=25-11-2026&secao=do3"]


def test_com_o_site_lento_a_edicao_do_dia_e_entregue_e_a_fila_espera(tmp_path, calendario, monkeypatch):
    """Em 23/11 duas consultas ao in.gov.br levaram 13 minutos. Com as edições perdidas na mesma leitura, os 20 minutos do motor iam só nas
    listas: nenhum ato entregue, e as mesmas listas pedidas de novo a cada passagem."""
    relogio, demora = [0.0], [200.0]
    monkeypatch.setattr("time.monotonic", lambda: relogio[0])

    def responde(u):
        relogio[0] += demora[0]
        return edicao(u)
    site, perdidas = Degrau("1 · API", responde), [date(2026, 11, 18), date(2026, 11, 19), date(2026, 11, 20)]
    m = motor(tmp_path, DIARIO, site)
    fila = {f"https://www.in.gov.br/leiturajornal?data={d:%d-%m-%Y}&secao={s}": {"em": d.isoformat()} for d in perdidas for s in ("do1", "do3")}
    m.estado.gravar_assinatura("por ler · Leitura do Jornal", json.dumps(fila), "2026-11-24T12:00:00+00:00")
    assert dias_de(links(m)) == {date(2026, 11, 24), date(2026, 11, 25)} and not m.incompleto and len(site.pedidos) == 4
    demora[0], calendario.dia = 5.0, calendario.dia + timedelta(days=1)                # o site voltou ao normal
    assert set(perdidas) <= dias_de(links(motor(tmp_path, DIARIO, site)))


def test_a_edicao_de_mais_de_45_dias_sai_da_fila(tmp_path, calendario):
    """O que passou de 45 dias já não tem inscrição a abrir: sai da fila sem ser pedido, e a fila não cresce sem fim."""
    site = Degrau("1 · API", edicao)
    m = motor(tmp_path, DIARIO, site)
    fila = {f"https://www.in.gov.br/leiturajornal?data={d:%d-%m-%Y}&secao=do3": {"em": d.isoformat()} for d in (date(2026, 10, 11), date(2026, 10, 10))}
    m.estado.gravar_assinatura("por ler · Leitura do Jornal", json.dumps(fila), "2026-11-24T12:00:00+00:00")
    links(m)
    assert dias_de(site.pedidos) == {date(2026, 10, 11), date(2026, 11, 24), date(2026, 11, 25)}
    assert m.estado.assinatura("por ler · Leitura do Jornal") == "{}"


def test_a_leitura_cortada_pelo_tempo_nao_da_por_lido_o_que_nao_entregou(tmp_path, calendario):
    """A lista das edições perdidas abriu, mas o tempo do motor acabou antes de os atos serem entregues: elas voltam no acionamento
    seguinte, e nenhum ato se perde."""
    fora = [False]
    site = Degrau("1 · API", lambda u: pagina_inicial(u) if fora[0] else edicao(u))
    links(motor(tmp_path, DIARIO, site))
    fora[0], calendario.dia = True, date(2026, 11, 28)
    links(motor(tmp_path, DIARIO, site))
    fora[0], calendario.dia = False, date(2026, 12, 1)
    m = motor(tmp_path, DIARIO, site)
    normal = m._achado

    def um_so(*a, **k):
        m.cfg.acesso.tempo_maximo_s = -1
        return normal(*a, **k)
    m._achado = um_so
    primeira = links(m)
    assert len(primeira) == 1 and m.incompleto
    segunda = links(motor(tmp_path, DIARIO, site))
    calendario.dia += timedelta(days=1)
    terceira = links(motor(tmp_path, DIARIO, site))
    assert not set(primeira) & set(segunda)
    assert dias_de(primeira + segunda + terceira) == {date(2026, 11, 26) + timedelta(days=n) for n in range(7)}


@pytest.mark.parametrize("ruim", [pagina_inicial, nao_existe], ids=["a página inicial no lugar da edição", "404 só naquela rota"])
def test_a_rota_aprendida_que_vem_sem_os_dados_da_a_vez_aos_outros_degraus(tmp_path, calendario, ruim):
    """A ponte, o degrau aprendido para o in.gov.br, respondia 404 ou a mesma página para qualquer endereço, e a escada terminava
    ali: nenhum outro degrau foi tentado em 26 dias."""
    direta, ponte, local = Degrau("1 · API", edicao), Degrau("P · ponte BR (HostGator)", ruim), Degrau("9 · computador da titular", edicao)
    m = motor(tmp_path, DIARIO, direta, ponte, local)
    m.escada.semear({"in.gov.br": 10})
    assert len(links(m)) == 4 and situacao(m, "Leitura do Jornal") == "lida"
    assert m.escada.aprendido["in.gov.br"] == 0 and not local.pedidos   # aprende o degrau que trouxe a edição


@pytest.mark.parametrize("ponte_diz", [nao_existe, pagina_inicial], ids=["um 404 e uma página inicial", "só a página inicial"])
def test_sem_a_edicao_em_nenhum_degrau_a_escada_sobe_uma_vez_e_a_fonte_fica_em_erro(tmp_path, calendario, ponte_diz):
    """O site abre, mas nenhum degrau traz a edição: é falha à vista, não coleta local (o computador da titular veria a mesma página),
    e a escada não sobe de novo para cada seção e cada dia."""
    direta, ponte = Degrau("1 · API", pagina_inicial), Degrau("P · ponte BR (HostGator)", ponte_diz)
    local = Degrau("9 · computador da titular", edicao)
    m = motor(tmp_path, DIARIO, direta, ponte, local)
    assert links(m) == [] and situacao(m, "Leitura do Jornal") == "erro"
    assert (len(direta.pedidos), len(ponte.pedidos), len(local.pedidos)) == (1, 1, 0)
    assert "sem os dados" in m.estado._fonte("Leitura do Jornal")["ultimo_erro"] and not m.escada.pendente_desde


def test_o_site_bloqueado_em_todos_os_degraus_continua_no_computador_local(tmp_path, calendario):
    """O bloqueio de verdade segue como era: a escada inteira e, por fim, o computador da titular; depois, só a ponte e ele, sem subir a
    escada de novo na mesma semana (R56)."""
    def bloqueia(_u):
        raise Bloqueado("status 403")

    def entregue(_u):
        raise Pendente("coleta local")
    direta, ponte = Degrau("1 · API", bloqueia), Degrau("P · ponte BR (HostGator)", bloqueia)
    m = motor(tmp_path, DIARIO, direta, ponte, Degrau("9 · computador da titular", entregue))
    m.escada.semear({"in.gov.br": 10})
    for _ in range(2):
        assert links(m) == [] and "computador local" in m.estado._fonte("Leitura do Jornal")["ultimo_erro"]
    assert "in.gov.br" in m.escada.pendente_desde and (len(direta.pedidos), len(ponte.pedidos)) == (1, 2)


def test_a_consulta_que_nao_existe_nao_derruba_as_outras(tmp_path, calendario):
    """O 404 de uma combinação de valores apagava o que as outras três tinham trazido."""
    fonte = '''
[[fonte]]
nome = "API com três consultas"
url = "https://api.exemplo.gov.br/{lista}"
tipo = "api"
valores = { lista = ["editais", "extinta", "chamadas"] }
caminhos = { itens = "itens[*]", titulo = "t", link = "l" }
'''
    def api(u):
        lista = u.rsplit("/", 1)[-1]
        return nao_existe(u) if lista == "extinta" else Resposta(u, 200, json.dumps({"itens": [{"t": f"Edital {lista}", "l": u}]}).encode(), "application/json")
    m = motor(tmp_path, fonte, Degrau("1 · API", api))
    assert links(m) == ["https://api.exemplo.gov.br/chamadas", "https://api.exemplo.gov.br/editais"]
    assert any("extinta" in x and "não existe" in x for x in m.relatorio)


def diario_da_uniao(tmp_path, site) -> MotorCanal:
    """O motor do Diário Oficial da União como está em produção (as duas fontes por edição), já com as edições perdidas na fila."""
    from eldorado.banco.cerebro_db import esquema as cer
    from eldorado.base.nucleo.eventos import ler
    from eldorado.base.nucleo.gravador import Gravador

    if not (tmp_path / "semente").exists():
        (tmp_path / "semente").mkdir()
        shutil.copy("eventos/2026/12/24/manutencao-edicoes-perdidas-20261224.jsonl", tmp_path / "semente")
        con = cer.abrir(tmp_path / "cerebro.db")
        Gravador({"cerebro": con, "biblioteca": con, "especial": con}).aplicar(list(ler(tmp_path / "semente")))
        con.close()
    m = MotorCanal(CONFIG / "dou.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.cfg.fonte, m.cfg.alvo, m.cfg.canivete.subpaginas, m.escada = m.cfg.fonte[:2], [], False, escada(site)
    return m


def busca_vazia(url: str) -> Resposta:
    return Resposta(url, 200, ("<!doctype html><html><body><p>Resultado da busca no Diário Oficial da União</p><script type='application/json' "
                               "id='_br_com_seatecnologia_in_buscadou_BuscaDouPortlet_params'>{\"jsonArray\": []}</script></body></html>").encode(), "text/html")


def test_as_18_edicoes_perdidas_sao_lidas_em_6_dias_e_uma_vez_cada(tmp_path, calendario):
    """A semente de 24/12/2026: três edições perdidas por dia (as mais novas primeiro) e a busca em quatro dias, cada endereço uma vez;
    depois, só a leitura de sempre."""
    perdidas = {date(2026, 11, 26), date(2026, 11, 27), date(2026, 11, 30), *(date(2026, 12, d) for d in
                (1, 2, 3, 4, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 21))}
    diario, pedidos, dias = Degrau("1 · API", lambda u: edicao(u) if "leiturajornal" in u else busca_vazia(u)), [], []
    for n in range(1, 9):
        calendario.dia = date(2026, 12, 24) + timedelta(days=n)
        m = diario_da_uniao(tmp_path, diario)
        m.cfg.leitura.paginas_dos_achados = False
        diario.pedidos.clear()
        list(m.buscar(None))
        antigos = [u for u in diario.pedidos if max(dias_de([u])) < date(2026, 12, 23)]
        dias.append((sum("leiturajornal" in u for u in antigos), sum("buscar/dou" in u for u in antigos)))
        pedidos += antigos
    jornal = [u for u in pedidos if "leiturajornal" in u]
    assert dias == [(6, 6), (6, 6), (6, 6), (6, 4), (6, 0), (6, 0), (0, 0), (0, 0)]
    assert Counter(jornal) == Counter(f"https://www.in.gov.br/leiturajornal?data={d:%d-%m-%Y}&secao={s}" for d in perdidas for s in ("do1", "do3"))
    assert max(dias_de(jornal[:6])) == date(2026, 12, 21) and len(set(pedidos)) == len(pedidos)
    assert perdidas <= dias_de(u for u in pedidos if "buscar/dou" in u)


def test_os_atos_das_edicoes_perdidas_vao_com_o_texto(tmp_path, calendario):
    """Um dia com três edições perdidas traz uns 100 atos (cerca de 25 por edição): todos vão à Pertinência com o texto da matéria."""
    calendario.dia = date(2026, 12, 25)
    materia = ("<!doctype html><html><body><div class='texto-dou'>" + "<p>Torna público o chamamento de organizações da sociedade civil.</p>" * 4
               + "</div></body></html>").encode()

    def site(u):
        if "leiturajornal" in u:
            return edicao(u, atos=0 if "25-12-2026" in u else 12)
        return busca_vazia(u) if "buscar/dou" in u else Resposta(u, 200, materia, "text/html")
    achados = list(diario_da_uniao(tmp_path, Degrau("1 · API", site)).buscar(None))
    assert len(achados) == 96 and all(a.documento and "torna público" in a.documento["paginas"][0].lower() for a in achados)


def test_so_a_fonte_que_pede_a_edicao_do_dia_guarda_o_que_nao_abriu(tmp_path, calendario):
    """Quais fontes têm a fila, com as configurações reais: as que pedem a edição de ontem. A lista de oportunidades abertas (que leva a
    data de hoje só para tirar as encerradas) e a janela aberta dos últimos dias já trazem tudo na leitura seguinte."""
    def fora_do_ar(_u):
        raise Bloqueado("status 403")
    com_fila = set()
    for arquivo in sorted(CONFIG.glob("*.toml")):
        m = MotorCanal(arquivo, dados=tmp_path / "motores", ponte=tmp_path / "p")
        m.cfg.fonte = [f for f in m.cfg.fonte if f.tipo == "api" and "{hoje" in f"{f.url} {f.valores}"]
        m.cfg.alvo, m.cfg.programa, m.cfg.canivete.subpaginas = [], None, False
        if m.cfg.fonte:
            m.escada = escada(Degrau("1 · API", fora_do_ar))
            assert links(m) == []
            com_fila |= {(m.cfg.motor.id, f.nome) for f in m.cfg.fonte if m.estado.assinatura(f"por ler · {f.nome}")}
    assert com_fila == {("dou", "DOU — Leitura do Jornal"), ("dou", "DOU — busca por termo (ontem e hoje, todas as seções e extras)")}
