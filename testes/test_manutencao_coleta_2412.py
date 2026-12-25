"""A manutenção da coleta de 24/12/2026: o que a coleta deixava de ler sem ninguém ver.

1. A edição do diário que não abriu no dia volta a ser pedida nos dias seguintes, até abrir. O Diário Oficial da União ficou 26 dias
   sem leitura, e as 18 edições de 26/11 a 21/12 nunca mais seriam pedidas: a rota aprendida respondia sem os dados, nenhum outro
   degrau tinha a vez, e a fonte só pede ontem e hoje.
2. A leitura em cadeia (a página, a edição, os atos) diz quando não abriu: eram 2.471 leituras e nenhuma falha registrada, com 235 listas
   vazias dadas como boas. A edição cujo documento não abriu é lida nos dias seguintes (a de 18/12 do diário dos municípios se perdeu).
3. A busca de texto completo do Diário Oficial de Goiás pede os seus quatro termos (pedia o texto literal «{termo}»: 45 leituras, nenhum
   achado), e as duas fontes com filtro próprio leem a edição da véspera (a do dia ainda não saiu quando o motor lê, à meia-noite).
4. A lista que só responde a um formulário (os editais do Ministério Público do Trabalho em Goiás) é pedida pelo degrau que envia o
   formulário, na sessão que a página abre. O site aprendeu a ponte em 21/12, e desde então a lista vinha vazia, sem falha acusada.
5. A página que abre sem nada para ler não passa por «sem mudança»: a casca do site em JavaScript, a página de erro do navegador leve e a
   região do conteúdo que sumiu (22 fontes e 3 alvos cegos em 24/12). A região aprendida vai ao Cérebro por evento (R17).
6. O motor olha o relógio também nos alvos e nas subpáginas, para no tempo e continua na passagem seguinte; e a Regência entrega o que o
   motor abandonado já tinha achado (o das 50 prefeituras era abandonado em 26 de 31 dias, com achados que ninguém recebia).
7. O site que abria e falhou um dia não é de coleta local: a escada inteira, com os degraus que o aprendizado pulava, volta no dia
   seguinte, e só a segunda falha o põe na espera de uma semana da R56 (26 vezes em 40 dias ele ficou uma semana sem leitura à toa).
8. O endereço sem o site, que a busca devolve pela metade, não é pedido a ninguém: o navegador respondia com a própria página de erro.
9. A busca por «chamamento» no site das prefeituras é pedida à API do WordPress: em 44 de 46 cidades a página «/?s=chamamento» não acompanha o
   que o site publica (2.159 leituras, nenhum achado). Ficam as duas que mudam a cada leitura, a de Aparecida de Goiânia e a de Jataí.
10. As plataformas de cultura de Goiás são lidas pela API, que traz o edital e o prazo: a página delas é uma casca com a palavra «Entrar», e
    os sete editais da PNAB de Aparecida de Goiânia chegaram por um agregador, de 8 a 23 dias depois de abertos. A resposta que o navegador
    leve mostra dentro de uma moldura volta como a plataforma a mandou, e a recusa aparece como falha."""

import concurrent.futures
import json
import re
import shutil
import threading
import time
import tomllib
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest

from eldorado.banco.cerebro_db import esquema as cer
from eldorado.base.cerebro import regencia
from eldorado.base.cerebro.governador import Governador, Leitura
from eldorado.base.nucleo.contratos import Achado
from eldorado.base.nucleo.eventos import Diario
from eldorado.base.nucleo.eventos import ler as ler_eventos
from eldorado.base.nucleo.gravador import Gravador
from eldorado.base.nucleo.registro import Registro
from eldorado.motores.acesso import escada as ESC
from eldorado.motores.acesso.escada import Bloqueado, Escada, Indisponivel, Pendente, Resposta
from eldorado.motores.canal import motor as M
from eldorado.motores.canal.motor import MotorCanal
from eldorado.motores.descoberta import estrutura_site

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


def fora_do_ar(_u):
    raise Bloqueado("status 403")


def escada(*degraus) -> Escada:
    return Escada(list(degraus), intervalo_padrao=0, tentativas=1)


def motor(tmp_path, fontes: str, *degraus) -> MotorCanal:
    """O motor de uma execução: a cada chamada, um processo novo, que só sabe o que o anterior gravou no Cérebro."""
    (tmp_path / "m.toml").write_text(BASE % fontes, encoding="utf-8")
    m = MotorCanal(tmp_path / "m.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.escada = escada(*degraus)
    return m


def em_producao(tmp_path, arquivo: str, fontes: list[str], *degraus) -> MotorCanal:
    """Um motor como está em produção, só com as fontes pedidas (pelo começo do nome)."""
    m = MotorCanal(CONFIG / f"{arquivo}.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.cfg.fonte = [f for f in m.cfg.fonte if f.nome.startswith(tuple(fontes))]
    m.cfg.alvo, m.cfg.programa, m.cfg.canivete.subpaginas, m.escada = [], None, False, escada(*degraus)
    assert len(m.cfg.fonte) == len(fontes)
    return m


def semear(tmp_path, arquivo: str) -> None:
    """Aplica no Cérebro da prova um arquivo de eventos da manutenção, pelo mesmo gravador da produção."""
    pasta = tmp_path / f"semente-{arquivo}"
    pasta.mkdir()
    shutil.copy(f"eventos/2026/12/24/{arquivo}", pasta)
    con = cer.abrir(tmp_path / "cerebro.db")
    Gravador({"cerebro": con, "biblioteca": con, "especial": con}).aplicar(list(ler_eventos(pasta)))
    con.close()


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
    if not (tmp_path / "cerebro.db").exists():
        semear(tmp_path, "manutencao-edicoes-perdidas-20261224.jsonl")
    return em_producao(tmp_path, "dou", ["DOU — Leitura do Jornal", "DOU — busca por termo"], site)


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
    com_fila = set()
    for arquivo in sorted(CONFIG.glob("*.toml")):
        m = MotorCanal(arquivo, dados=tmp_path / "motores", ponte=tmp_path / "p")
        m.cfg.fonte = [f for f in m.cfg.fonte if f.tipo in ("api", "cadeia") and "{hoje" in f"{f.url} {f.valores}"]
        m.cfg.alvo, m.cfg.programa, m.cfg.canivete.subpaginas = [], None, False
        if m.cfg.fonte:
            m.escada = escada(Degrau("1 · API", fora_do_ar))
            assert links(m) == []
            com_fila |= {(m.cfg.motor.id, re.split(" — |: ", f.nome)[1][:22]) for f in m.cfg.fonte if m.estado.assinatura(f"por ler · {f.nome}")}
    assert com_fila == {("dou", "Leitura do Jornal"), ("dou", "busca por termo (ontem"), ("congresso-nacional", "proposições do ano"),
                        ("do-goias", "edições de ontem (os s"), ("do-goias", "busca de texto complet"),
                        ("do-goias", "os atos legislativos d"), ("do-goias", "as matérias do Ministé")}


# ------------------------------------------------- 2. a cadeia que não abriu é falha, e a edição cujo documento não abriu é lida depois
AGM = "Diário Municipal de Goiás (AGM)"
BLOQUEIO, FORA = Bloqueado("status 403"), Pendente("coleta local: o site só abre pelo computador local")


def pdf_da_agm(numero: int, dia: date) -> str:
    return f"https://www-storage.voxtecnologia.com.br/?m=sigpub.publicacao&f=3392&i=publicado_{numero}_{dia.isoformat()}_v1p1.pdf"


def site_da_agm(calendario, fora: dict):
    """A página inicial aponta o documento da edição da véspera; `fora`: o que não abre (um pedaço do endereço e o motivo)."""
    def site(u):
        for pedaco, motivo in fora.items():
            if pedaco in u:
                raise motivo
        vespera = calendario.dia - timedelta(days=1)
        if "diariomunicipal" in u:
            corpo = f"<p>Diário Municipal de Goiás: a edição do dia, com os atos dos municípios</p><input type='hidden' id='urlPdf' value='{pdf_da_agm(100 + vespera.day, vespera)}'>"
        else:
            corpo = (f"<p>PREFEITURA MUNICIPAL DE BURITI DE GOIÁS</p><p>EDITAL DE CHAMAMENTO PÚBLICO, PUBLICADO EM {re.search('_(2026-..-..)_', u)[1]}</p>"
                     "<p>Torna público o chamamento de organizações da sociedade civil para o termo de fomento, com inscrições abertas.</p>")
        return Resposta(u, 200, f"<!doctype html><html><body>{corpo}</body></html>".encode(), "text/html")
    return site


@pytest.mark.parametrize(("onde", "motivo", "dito"), [("diariomunicipal", BLOQUEIO, "status 403"), ("voxtecnologia", FORA, "pendente no computador local")],
                         ids=["a página", "o documento da edição"])
def test_o_elo_que_nao_abre_e_falha_da_fonte_e_ela_tenta_de_novo_no_mesmo_dia(tmp_path, calendario, onde, motivo, dito):
    """Em 21/12, às 00:14, o documento da edição não abriu: a fonte ficou «lida», com zero atos, e às 06:58, com o site no ar, ninguém o
    pediu de novo."""
    fora = {onde: motivo}
    site = Degrau("1 · API", site_da_agm(calendario, fora))
    m = em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site)
    assert links(m) == [] and situacao(m, m.cfg.fonte[0].nome) == "erro" and dito in m.estado._fonte(m.cfg.fonte[0].nome)["ultimo_erro"]
    fora.clear()
    m = em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site)
    assert links(m) == [pdf_da_agm(124, date(2026, 11, 24)) + "#ato-1"] and situacao(m, m.cfg.fonte[0].nome) == "lida"


@pytest.mark.parametrize("motivo", [FORA, Indisponivel("status 404: a página não existe")], ids=["bloqueado", "ainda não publicado (404)"])
def test_a_edicao_cujo_documento_nao_abriu_e_lida_nos_dias_seguintes(tmp_path, calendario, motivo):
    """A página só aponta a edição do dia: a de 18/12, que não abriu, sumiu para sempre. Agora o documento fica na fila, com o que a
    página dizia dele, e é lido depois da edição do dia, uma vez."""
    fora = {"2026-11-24": motivo}
    site = Degrau("1 · API", site_da_agm(calendario, fora))

    def um_dia():
        site.pedidos.clear()
        return [(a.link_divulgacao, a.dados.get("localidade")) for a in em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site).buscar(None)]
    assert um_dia() == [] and um_dia() == []                            # tenta de novo no mesmo dia, e nada
    fora["2026-11-24"] = FORA
    calendario.dia += timedelta(days=1)                                 # o documento de ontem continua fora do ar
    assert um_dia() == [(pdf_da_agm(125, date(2026, 11, 25)) + "#ato-1", "Buriti De Goiás")]
    fora.clear()
    calendario.dia += timedelta(days=1)
    assert um_dia() == [(pdf_da_agm(126, date(2026, 11, 26)) + "#ato-1", "Buriti De Goiás"),
                        (pdf_da_agm(124, date(2026, 11, 24)) + "#ato-1", "Buriti De Goiás")]
    calendario.dia += timedelta(days=1)
    um_dia()
    assert not any("2026-11-24" in u for u in site.pedidos)


def test_o_documento_que_saiu_do_site_sai_da_fila(tmp_path, calendario):
    """O documento guardado que já não existe no site é pedido uma vez: não fica 45 dias na frente dos outros."""
    antigo = pdf_da_agm(120, date(2026, 11, 20))
    site = Degrau("1 · API", site_da_agm(calendario, {"2026-11-20": Indisponivel("status 404: a página não existe")}))
    m = em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site)
    m.estado.gravar_assinatura(f"por ler · {m.cfg.fonte[0].nome}", json.dumps({antigo: {"em": "2026-11-20", "elo": 1, "item": {"pdf": antigo}}}), "x")
    assert len(links(m)) == 1 and antigo in site.pedidos and m.estado.assinatura(f"por ler · {m.cfg.fonte[0].nome}") == "{}"


def test_o_formulario_que_falhou_nao_vai_para_a_fila(tmp_path, calendario):
    """A lista do Ministério Público do Trabalho vem de um formulário: o endereço dele não diz o que foi pedido, e o código é da sessão. A
    falha fica à vista, e a leitura seguinte começa pela página."""
    corpo = ('<!doctype html><html><body><p>Editais de destinação de recursos e de bens da PRT 18ª Região</p><script>dados.push('
             '{"name": "1eee8a72d63e4a39fbf3969c3da8a771", "value": "1"})</script></body></html>').encode()
    m = em_producao(tmp_path, "mptgo-destinacao", ["MPT-GO (PRT 18ª Região) — editais de destinação"], Degrau("1 · API", lambda u: Resposta(u, 200, corpo, "text/html")))
    assert links(m) == [] and situacao(m, m.cfg.fonte[0].nome) == "erro" and m.estado.assinatura(f"por ler · {m.cfg.fonte[0].nome}") is None


def test_a_edicao_atrasada_chega_mesmo_no_dia_sem_edicao_nova(tmp_path, calendario):
    """Na segunda-feira a página ainda mostra a edição de sexta, já lida («sem mudança»): a atrasada da fila é entregue assim mesmo."""
    site = Degrau("1 · API", site_da_agm(calendario, {}))
    m = em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site)
    assert len(links(m)) == 1
    antiga = pdf_da_agm(120, date(2026, 11, 20))
    m.estado.gravar_assinatura(f"por ler · {m.cfg.fonte[0].nome}", json.dumps({antiga: {"em": "2026-11-20", "elo": 1, "item": {"pdf": antiga}}}), "x")
    parado = calendario.dia
    calendario.dia += timedelta(days=1)
    m = em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], Degrau("1 · API", lambda u: site_da_agm(SimpleNamespace(dia=parado), {})(u)))
    assert links(m) == [antiga + "#ato-1"]


@pytest.mark.parametrize("resposta", [Resposta("u", 200, b'{"erro": false, "itens": []}', "application/json"), Resposta("u", 404, b"", "text/html")],
                         ids=["lista vazia", "404"])
@pytest.mark.parametrize("quando", ["ontem", "hoje"])
def test_o_dia_sem_edicao_nao_e_falha(tmp_path, calendario, quando, resposta):
    """O domingo do Diário Oficial de Goiás, e a edição de hoje à meia-noite, que ainda não saiu: a lista vem vazia, ou o dia nem existe no
    site. É leitura feita, sem nada na fila."""
    m = em_producao(tmp_path, "do-goias", [f"Diário Oficial de Goiás — edições de {quando}"], Degrau("1 · API", lambda u: resposta))
    assert links(m) == [] and situacao(m, m.cfg.fonte[0].nome) != "erro"
    assert m.estado.assinatura(f"por ler · {m.cfg.fonte[0].nome}") is None


@pytest.mark.parametrize(("arquivo", "fonte"), [("do-goias", "Diário Oficial de Goiás — busca de texto completo"),
                                                ("congresso-nacional", "Câmara dos Deputados — proposições do ano: terceiro setor"),
                                                ("novo-diarios-municipais-go", "Querido Diário — Aparecida de Goiânia")])
def test_a_busca_que_saiu_do_site_e_falha(tmp_path, calendario, arquivo, fonte):
    """O 404 só quer dizer «sem edição» na lista de um dia. Na busca num intervalo de dias é o endereço que acabou: a fonte acusa."""
    m = em_producao(tmp_path, arquivo, [fonte], Degrau("1 · API", nao_existe))
    assert links(m) == [] and situacao(m, m.cfg.fonte[0].nome) == "erro"


def test_a_edicao_que_abriu_nao_espera_a_que_falhou(tmp_path, calendario):
    """Duas edições no mesmo dia, uma fora do ar: a que abriu é entregue agora; a outra, no dia seguinte, sem insistir no mesmo dia."""
    fora = {"/102": BLOQUEIO}

    def site(u):
        if any(p in u and "view_html" in u for p in fora):
            raise BLOQUEIO
        if "edicoes_from_data" in u:
            itens = [{"id": 101, "numero": "1"}, {"id": 102, "numero": "2"}] if "2026-11-24" in u else []
            return Resposta(u, 200, json.dumps({"itens": itens}).encode(), "application/json")
        n = u.rsplit("/", 1)[-1]
        return Resposta(u, 200, (f"<html><body><p>Diário Oficial do Estado de Goiás, edição {n}</p><li><a class='linkMateria' data-materia-id='{n}'>"
                                 f"#{n} - Edital de chamamento público {n}</a></li></body></html>").encode(), "text/html")
    diario = Degrau("1 · API", site)

    def um_dia():
        m = em_producao(tmp_path, "do-goias", ["Diário Oficial de Goiás — edições de ontem"], diario)
        m.cfg.leitura.paginas_dos_achados, m.cfg.leitura.documentos = False, False
        return [x.rsplit("/", 1)[-1] for x in links(m)], situacao(m, m.cfg.fonte[0].nome)
    assert um_dia() == (["101"], "lida")
    diario.pedidos.clear()
    assert um_dia() == ([], "lida") and diario.pedidos == []
    fora.clear()
    calendario.dia += timedelta(days=1)
    assert um_dia()[0] == ["102"]


def test_a_lista_e_o_documento_da_mesma_edicao_na_fila_sao_lidos_uma_vez(tmp_path, calendario):
    """O documento não abriu e, na nova tentativa do mesmo dia, nem a lista: os dois estão na fila. A lista, ao abrir, já traz o documento."""
    fora = {"/102"}

    def site(u):
        if any(p in u for p in fora):
            raise BLOQUEIO
        if "edicoes_from_data" in u:
            return Resposta(u, 200, json.dumps({"itens": [{"id": 102, "numero": "2"}] if "2026-11-24" in u else []}).encode(), "application/json")
        return Resposta(u, 200, (b"<html><body><p>Di\xc3\xa1rio Oficial do Estado de Goi\xc3\xa1s</p><li><a class='linkMateria' data-materia-id='102'>"
                                 b"#102 - Edital de chamamento p\xc3\xbablico 102</a></li></body></html>"), "text/html")
    diario = Degrau("1 · API", site)

    def uma_leitura():
        diario.pedidos.clear()
        m = em_producao(tmp_path, "do-goias", ["Diário Oficial de Goiás — edições de ontem"], diario)
        m.cfg.leitura.paginas_dos_achados, m.cfg.leitura.documentos = False, False
        return [x.rsplit("/", 1)[-1] for x in links(m)], situacao(m, m.cfg.fonte[0].nome)
    assert uma_leitura() == ([], "erro")
    fora.add("edicoes_from_data")
    assert uma_leitura() == ([], "erro")
    fora.clear()
    calendario.dia += timedelta(days=1)
    assert uma_leitura() == (["102"], "lida") and sum("/102" in u for u in diario.pedidos) == 1
    calendario.dia += timedelta(days=1)
    assert uma_leitura()[0] == [] and len(diario.pedidos) == 1


TRES_ELOS = """
[[fonte]]
nome = "Diário"
url = "https://x.go.gov.br/dia/{hoje-1:%Y-%m-%d}"
tipo = "cadeia"
[[fonte.cadeia]]
formato = "json"
itens = "itens"
campos = { edicao = "n" }
[[fonte.cadeia]]
formato = "json"
url = "https://x.go.gov.br/edicao/{edicao}"
itens = "itens"
campos = { materia = "n" }
[[fonte.cadeia]]
formato = "json"
url = "https://x.go.gov.br/materia/{materia}"
itens = "itens"
campos = { titulo = "n" }
[fonte.pista]
titulo = "Edital de chamamento {titulo}, da edição {edicao}"
link = "https://x.go.gov.br/ver/{edicao}-{materia}"
"""


def test_cada_pedaco_da_edicao_volta_na_etapa_em_que_parou(tmp_path, calendario):
    """O dia, a edição e a matéria: o que falhou, em qualquer etapa, é retomado dela. A primeira falha encerra a vez da fila naquele dia, e
    quem falhou vai para o fim. O 404 só tira da fila o que já estava nela: a matéria que a edição acabou de anunciar ainda vai sair."""
    tem = {"dia/2026-11-24": [1, 2], "edicao/1": [11, 12], "edicao/2": [21]}
    fora = {"edicao/2": BLOQUEIO, "materia/12": Indisponivel("status 404: a página não existe")}

    def site(u):
        caminho = u.split(".br/")[1]
        if caminho in fora:
            raise fora[caminho]
        itens = [{"n": n} for n in tem.get(caminho, [caminho.split("/")[1]] if caminho.startswith("materia") else [])]
        return Resposta(u, 200, json.dumps({"itens": itens}).encode(), "application/json")
    diario = Degrau("1 · API", site)

    def um_dia():
        calendario.dia += timedelta(days=1)
        diario.pedidos.clear()
        trouxe = [x.rsplit("/", 1)[-1] for x in links(motor(tmp_path, TRES_ELOS, diario))]
        return trouxe, [u.split(".br/")[1] for u in diario.pedidos if "/dia/" not in u]
    calendario.dia -= timedelta(days=1)
    assert um_dia() == (["1-11"], ["edicao/1", "edicao/2", "materia/11", "materia/12"])
    del fora["materia/12"]
    assert um_dia() == ([], ["edicao/2"])
    assert um_dia() == (["1-12"], ["materia/12", "edicao/2"])
    fora = {"materia/21": Indisponivel("status 404: a página não existe")}
    assert um_dia() == ([], ["edicao/2", "materia/21"])
    fora.clear()
    assert um_dia() == (["2-21"], ["materia/21"]) and um_dia() == ([], [])


def test_com_o_site_lento_a_edicao_dos_municipios_e_entregue_e_a_atrasada_espera(tmp_path, calendario, monkeypatch):
    """Cada documento em 7 minutos: com as duas edições da fila na mesma leitura, os 20 minutos do motor acabavam sem entregar nem a do dia."""
    relogio, demora, pronto = [0.0], [410.0], site_da_agm(calendario, {})
    monkeypatch.setattr("time.monotonic", lambda: relogio[0])

    def responde(u):
        relogio[0] += demora[0] if "voxtecnologia" in u else 5
        return pronto(u)
    site, antigas = Degrau("1 · API", responde), [pdf_da_agm(n, date(2026, 11, n)) for n in (19, 20)]
    m = em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site)
    fila = {u: {"em": "2026-11-20", "elo": 1, "item": {"pdf": u}} for u in antigas}
    m.estado.gravar_assinatura(f"por ler · {m.cfg.fonte[0].nome}", json.dumps(fila), "2026-11-24T12:00:00+00:00")
    assert links(m) == [pdf_da_agm(124, date(2026, 11, 24)) + "#ato-1"] and not m.incompleto
    demora[0], calendario.dia = 5.0, calendario.dia + timedelta(days=1)
    assert len(links(em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site))) == 3


def test_as_edicoes_perdidas_dos_municipios_sao_lidas_uma_vez(tmp_path, calendario):
    """A semente de 24/12/2026: a edição 114694 (18/12), que não abriu, e a 114692 (16/12), do dia em que o motor não rodou."""
    semear(tmp_path, "manutencao-edicoes-agm-20261224.jsonl")
    calendario.dia = date(2026, 12, 25)
    site = Degrau("1 · API", site_da_agm(calendario, {}))
    assert links(em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site)) == [
        f"{pdf_da_agm(n, d)}#ato-1" for n, d in ((114692, date(2026, 12, 16)), (114694, date(2026, 12, 18)), (124, date(2026, 12, 24)))]
    site.pedidos.clear()
    calendario.dia += timedelta(days=1)
    links(em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], site))
    assert len(site.pedidos) == 2


# ------------------------------------------------- 3. o Diário Oficial de Goiás: os termos da busca e a edição que já saiu
AVISO = ("AVISO DE CHAMAMENTO PÚBLICO Nº 01/2026 O MUNICÍPIO DE SANTO ANTÔNIO DO DESCOBERTO convida as organizações da sociedade civil para o termo "
         "de fomento de quatro projetos de Ponto de Cultura, com recursos da Política Nacional Aldir Blanc, nas modalidades de audiovisual, música e "
         "teatro. Inscrições de 02/12/2026 a 30/01/2027. ")
PAGINAS_DO_DOE = {"7430_62": f"extrato do contrato 9 Protocolo 1 {AVISO}Protocolo 2 EDITAL DE LEILÃO DE VEÍCULOS, prazo até 05/12/2026 Protocolo 3",
                  "7431_44": "AVISO DE CHAMAMENTO PÚBLICO Nº 07/2026 DA SECRETARIA DE CULTURA. Inscrições até 15/01/2027. Protocolo 5"}
POR_TERMO = {"chamamento público": ["7430_62", "7431_44"], "termo de fomento": ["7430_62"], "termo de colaboração": [],
             "organização da sociedade civil": ["7430_62"]}


def busca_do_doe(u):
    from urllib.parse import unquote
    termo = re.fullmatch(r'.*/di:2026-11-24/df:2026-11-25/\?1=1&q="(.*)"', unquote(u))[1]
    achadas = [{"_id": i, "_source": {"conteudo": PAGINAS_DO_DOE[i]}} for i in POR_TERMO.get(termo, [])]
    return Resposta(u, 200, json.dumps({"hits": {"hits": achadas}}).encode(), "application/json")


def test_a_busca_do_diario_de_goias_pede_os_quatro_termos_e_traz_o_texto_do_aviso(tmp_path, calendario):
    """Um pedido por termo; o aviso que volta em mais de um termo é entregue uma vez, com o texto inteiro dele e sem o do vizinho de página.
    O link do aviso é a busca do próprio site, que não traz texto: ele não é pedido."""
    diario = Degrau("1 · API", busca_do_doe)
    m = em_producao(tmp_path, "do-goias", ["Diário Oficial de Goiás — busca de texto completo"], diario)
    vieram = {a.link_divulgacao.rsplit("=", 1)[-1]: a for a in m.buscar(None)}
    assert len(diario.pedidos) == 4 and not any("{" in u for u in diario.pedidos)
    assert set(vieram) == {"7430_62", "7431_44"}
    assert vieram["7430_62"].documento["paginas"][0].split() == AVISO.split()


def test_os_avisos_da_mesma_pagina_do_diario_chegam_todos_e_como_publicados(tmp_path, calendario, monkeypatch):
    """Os avisos das prefeituras saem juntos (em 08/12, um de Anicuns e dois de Cromínia na mesma edição): cada um é o do protocolo que o
    encerra, e não o da página; o que continua na página seguinte chega sem protocolo. O valor, a data e o número com ponto não se partem:
    «R$ 150.000,00» não vira «R$ 150»."""
    anicuns = ("AVISO DE CHAMAMENTO PÚBLICO N.º 08/2026 O Município de Anicuns destina R$ 150.000,00 a organizações da sociedade civil, pelo termo de "
               "fomento, e torna público o edital de chamamento público com inscrições de 02.12.2026 a 30.01.2027.")
    crominia = "Edital de Chamamento Público nº 01/2026 da PNAB de Cromínia. Inscrições até 15/01/2027."
    monkeypatch.setitem(PAGINAS_DO_DOE, "7430_62", f"extrato do contrato 9 Protocolo 668480 {anicuns} Protocolo 668685 {crominia} Protocolo 668688 leilão")
    monkeypatch.setitem(PAGINAS_DO_DOE, "7431_44", "Protocolo 5 AVISO DE CHAMAMENTO PÚBLICO Nº 07/2026 DA SECRETARIA DE CULTURA. Inscrições até 15/01/2027, na")
    vieram = {a.dados.get("protocolo"): a for a in em_producao(tmp_path, "do-goias", ["Diário Oficial de Goiás — busca de texto completo"],
                                                               Degrau("1 · API", busca_do_doe)).buscar(None)}
    assert set(vieram) == {"668685", "668688", None} and len({a.link_divulgacao for a in vieram.values()}) == 3
    assert vieram["668685"].documento["paginas"] == [anicuns] and vieram["668688"].documento["paginas"] == [crominia]
    assert "N.º 08/2026 O Município de Anicuns destina R$ 150.000,00" in vieram["668685"].titulo


def test_a_cadeia_le_todas_as_paginas_de_cada_termo(tmp_path, calendario):
    def site(u):
        termo, pagina = re.search(r"q=(\w+)&p=(\d)", u).groups()
        return Resposta(u, 200, json.dumps({"itens": [{"n": f"{termo}-{pagina}"}] if pagina < "3" else []}).encode(), "application/json")
    busca = '''
[[fonte]]
nome = "Busca"
url = "https://x.go.gov.br/busca?q={termo}&p={pagina}"
tipo = "cadeia"
valores = { termo = ["fomento", "cultura"] }
paginacao = { inicio = 1, maximo = 5 }
[[fonte.cadeia]]
formato = "json"
itens = "itens"
campos = { n = "n" }
[fonte.pista]
titulo = "Edital {n}"
link = "https://x.go.gov.br/{n}"
'''
    assert links(motor(tmp_path, busca, Degrau("1 · API", site))) == [f"https://x.go.gov.br/{n}" for n in ("cultura-1", "cultura-2", "fomento-1", "fomento-2")]
    calendario.dia += timedelta(days=1)                                 # no dia seguinte, a primeira página não abre: é falha
    m = motor(tmp_path, busca, Degrau("1 · API", nao_existe))
    assert links(m) == [] and situacao(m, "Busca") == "erro"


def test_as_fontes_com_filtro_proprio_leem_a_edicao_que_ja_saiu(tmp_path, calendario):
    """A primeira leitura do dia sai entre 0h e 3h, e a edição do dia só depois: pedindo a do dia, as duas fontes vieram vazias em 41 de 41
    leituras."""
    pedidos = []

    def diario(u):
        pedidos.append(u)
        return Resposta(u, 200, b'{"erro": false, "itens": []}', "application/json")
    links(em_producao(tmp_path, "do-goias", ["Diário Oficial do Estado — os atos legislativos", "Diário Oficial do Estado — as matérias do Ministério"],
                      Degrau("1 · API", diario)))
    assert len(pedidos) == 2 and all(u.endswith("edicoes_from_data/2026-11-24.json") for u in pedidos)


def test_nenhuma_fonte_pede_um_endereco_com_chave_por_preencher(tmp_path, calendario):
    """Toda fonte cujo endereço tem chave ({hoje}, {pagina}, {termo}...), pela leitura de verdade: nenhum pedido sai com a chave literal."""
    com_chave = 0
    for arquivo in sorted(CONFIG.glob("*.toml")):
        m = MotorCanal(arquivo, dados=tmp_path / "motores", ponte=tmp_path / "p")
        m.cfg.fonte, m.cfg.alvo = [f for f in m.cfg.fonte if "{" in f.url], [a for a in m.cfg.alvo if "{" in str(a.enderecos)]
        m.cfg.programa, m.cfg.canivete.subpaginas = None, False
        com_chave += len(m.cfg.fonte + m.cfg.alvo)
        site = Degrau("1 · API", lambda u: Resposta(u, 200, b"{}", "application/json"))
        m.escada = escada(site)
        links(m)
        assert not [u for u in site.pedidos if re.search(r"[{}]|%7[BD]", u)], arquivo.name
        assert bool(site.pedidos) == bool(m.cfg.fonte + m.cfg.alvo), arquivo.name
    assert com_chave > 50


# ------------------------------------------------- 4. o formulário e a página que abre a sessão dele, no mesmo degrau
MPT, CODIGO = "MPT-GO (PRT 18ª Região) — editais de destinação", "1eee8a72d63e4a39fbf3969c3da8a771"


class DegrauDaSessao(Degrau):
    """O degrau 1 no site do Ministério Público do Trabalho: a página abre a sessão, e o formulário só responde dentro dela, com o código."""
    aberta = False

    def buscar(self, url, tempo, corpo=None):
        if corpo is None:
            self.aberta = True
            return super().buscar(url, tempo)
        self.pedidos.append(url)
        if not self.aberta or corpo.get(CODIGO) != "1":
            raise Bloqueado("status 403")
        linha = ["Goiânia", "21/11/2026", "123/2026", "Procedimento 000456.2025.18.000/7", "edital123.pdf"]
        return Resposta(url, 200, json.dumps({"aaData": [linha]}).encode(), "application/json")


def pagina_do_mpt(u):
    return Resposta(u, 200, ('<!doctype html><html><body><p>Editais de destinação de recursos e de bens da PRT 18ª Região</p><script>dados.push('
                             f'{{"name": "{CODIGO}", "value": "1"}})</script></body></html>').encode(), "text/html")


@pytest.mark.parametrize("site_no_cerebro", ["aprendeu a ponte", "pendente no computador local"])
def test_o_formulario_nao_depende_do_que_o_site_aprendeu(tmp_path, calendario, site_no_cerebro):
    """Em 21/12, à 1h02, o site aprendeu a ponte; sete segundos depois a lista veio vazia, e assim ficou. A ponte não envia formulário
    nem guarda a sessão que a página abre (por isso o site também não pode entrar na lista dos que vão direto por ela)."""
    from eldorado.motores.acesso import ponte_br

    site, outros = DegrauDaSessao("1 · API", pagina_do_mpt), [Degrau("P · ponte BR (HostGator)", pagina_do_mpt), Degrau("9 · computador da titular", fora_do_ar)]
    m = em_producao(tmp_path, "mptgo-destinacao", [MPT], site, *outros)
    m.cfg.leitura.documentos, m.cfg.leitura.paginas_dos_achados = False, False
    if site_no_cerebro == "aprendeu a ponte":
        m.escada.semear({"prt18.mpt.mp.br": 10})
    else:
        m.escada.semear_pendentes({"prt18.mpt.mp.br": time.time()})
    assert [x.rsplit("=", 1)[-1] for x in links(m)] == ["edital123.pdf"] and [d.pedidos for d in outros] == [[], []]
    assert not ponte_br.precisa(m.cfg.fonte[0].url)
    m.escada.aprendido["prt18.mpt.mp.br"] = 1
    assert m.escada.buscar("https://www.prt18.mpt.mp.br/index.php", corpo={CODIGO: "1"}).status == 200


def test_o_formulario_recusado_e_falha_a_vista_e_nao_vira_coleta_local(tmp_path, calendario):
    """O computador da titular também não envia formulário: a recusa fica na fonte, com o motivo, e o site não muda de situação."""
    site, local = DegrauDaSessao("1 · API", fora_do_ar), Degrau("9 · computador da titular", fora_do_ar)
    m = em_producao(tmp_path, "mptgo-destinacao", [MPT], site, local)
    assert links(m) == [] and situacao(m, m.cfg.fonte[0].nome) == "erro"
    assert local.pedidos == [] and m.escada.pendente_desde == {}


def test_a_cadeia_sem_formulario_comeca_pelo_degrau_aprendido(tmp_path, calendario):
    api, ponte = (Degrau(nome, site_da_agm(calendario, {})) for nome in ("1 · API", "P · ponte BR (HostGator)"))
    m = em_producao(tmp_path, "novo-diarios-municipais-go", [AGM], api, ponte)
    m.escada.semear({"diariomunicipal.com.br": 10, "www-storage.voxtecnologia.com.br": 10})
    assert len(links(m)) == 1 and api.pedidos == [] and len(ponte.pedidos) == 2


# --------------------------------------------------- 5. a página que abre sem nada para ler não é página «sem mudança»
EDITAIS = '''
[[fonte]]
nome = "Editais"
url = "https://www.exemplo.go.gov.br/editais"
tipo = "pagina"
'''
NAVEGADOR = "4 · navegador não detectável (Patchright)"
TITULO = "<title>Diário Oficial Eletrônico do Município de Aparecida de Goiânia</title>"
CASCAS = {
    "o título da aba é comprido": f'<head>{TITULO}</head><body><div id="root"></div></body>',
    "só o botão de entrar": """<head><title>Mapa</title></head><body><a x="() => abrir('a sessão de quem já tem o cadastro no mapa')">Entrar</a></body>""",
    "os dados do programa": '<body><div id="__next"></div><script type="application/json">{"pagina": "/editais", "montagem": "a0b1c2d3e4f5a6b7"}</script></body>',
}


def pagina(corpo: str):
    return lambda u: Resposta(u, 200, f"<!doctype html><html>{corpo}</html>".encode(), "text/html")


def lista(*numeros: int, antes: str = "", regiao: str = '<div id="content-core">%s</div>', depois: str = "") -> str:
    """O corpo de uma página de editais: o menu (com um link que também fala de edital), a região do conteúdo e o que vem depois dela."""
    itens = "".join(f'<li><a href="/e{n}">Edital de chamamento público nº {n}</a></li>' for n in numeros)
    return f'<body><nav><a href="/menu">Edital de chamamento público de outro órgão</a></nav>{antes}{regiao % f"<ul>{itens}</ul>"}{depois}</body>'


def ao_computador_local(_u):
    raise Pendente("entregue ao computador local")


@pytest.mark.parametrize("casca", CASCAS.values(), ids=CASCAS)
def test_a_pagina_que_abre_sem_texto_sobe_para_o_navegador(tmp_path, calendario, casca):
    """O site montado em JavaScript entrega, fora do navegador, só a casca. Quem a fazia passar por página do site era o título da aba,
    o miolo de um atributo ou o bloco de dados do programa: nada que o motor leia."""
    api, navegador = Degrau("1 · API", pagina(casca)), Degrau(NAVEGADOR, pagina(lista(7)))
    m = motor(tmp_path, EDITAIS, api, navegador)
    assert "https://www.exemplo.go.gov.br/e7" in links(m) and m.escada.aprendido == {"exemplo.go.gov.br": 1}


def test_a_pagina_que_nenhum_degrau_abre_nao_passa_por_sem_mudanca(tmp_path, calendario):
    for _ in range(2):
        m = motor(tmp_path, EDITAIS, Degrau("1 · API", pagina(CASCAS["o título da aba é comprido"])), Degrau("9 · computador da titular", ao_computador_local))
        assert links(m) == [] and situacao(m, "Editais") == "erro" and m.estado.assinatura("Editais") is None
        calendario.dia += timedelta(days=1)


@pytest.mark.parametrize("quem_abre", ["P · ponte BR", NAVEGADOR])
def test_o_mapa_que_falta_no_site_nao_manda_a_pagina_ao_computador_da_titular(tmp_path, calendario, quem_abre):
    """A segunda etapa pede o robots, os mapas e o feed do domínio. No site que um só degrau abre eles não existem: ela subia a escada
    inteira e marcava o domínio como coleta local, e a página que tinha acabado de abrir ficava uma semana sem leitura (desde 14/11, 19
    sites). O site em JavaScript, que agora só o navegador abre, cairia nisso no primeiro dia."""
    def site(u: str) -> Resposta:
        return pagina(lista(calendario.dia.day) if u.endswith("/editais") else "<body>404</body>")(u)
    api, ponte, navegador = (Degrau(n, site if n == quem_abre else fora_do_ar) for n in ("1 · API", "P · ponte BR", NAVEGADOR))
    local, aprendido, pendente = Degrau("9 · computador da titular", ao_computador_local), {}, {}
    for _ in range(3):                                                   # três dias, com a memória que o Cérebro guarda entre eles
        m = motor(tmp_path, EDITAIS, api, ponte, navegador, local)
        m.cfg.canivete.subpaginas, m.escada.aprendido, m.escada.pendente_desde = True, aprendido, pendente
        assert f"https://www.exemplo.go.gov.br/e{calendario.dia.day}" in links(m)
        calendario.dia += timedelta(days=1)
    assert local.pedidos == [] and not pendente and len(api.pedidos) == 1        # nem o degrau que já falhou na página é pedido por eles
    assert any(u.endswith("/robots.txt") for u in (navegador if quem_abre == NAVEGADOR else ponte).pedidos)      # pelo degrau que abre o site
    assert quem_abre == NAVEGADOR or navegador.pedidos == []


def test_o_mapa_do_site_pode_vir_por_outro_degrau_simples(tmp_path, calendario):
    def mapa(u: str) -> Resposta:
        novo = f"<url><loc>https://www.exemplo.go.gov.br/edital-de-chamamento-novo</loc><lastmod>{calendario.dia}</lastmod></url>"
        return Resposta(u, 200, f"<urlset>{novo}</urlset>".encode(), "application/xml") if u.endswith("/sitemap.xml") else nao_existe(u)
    m = motor(tmp_path, EDITAIS, Degrau("1 · API", lambda u: pagina(lista(1))(u) if u.endswith("/editais") else fora_do_ar(u)), Degrau("P · ponte BR", mapa))
    m.cfg.canivete.subpaginas = True
    assert "https://www.exemplo.go.gov.br/edital-de-chamamento-novo" in links(m)


@pytest.mark.parametrize("saida", [0, 1])
def test_a_pagina_de_erro_do_navegador_leve_nao_e_a_pagina_do_site(tmp_path, saida):
    """O que o Lightpanda imprime quando não abre o endereço. SUAP, DOFEM e o CMDCA de Caldas Novas ficaram «sem mudança» com ela."""
    from eldorado.motores.acesso.navegador import DegrauLightpanda

    leve, site = tmp_path / "lightpanda", Degrau(NAVEGADOR, pagina(lista(7)))
    leve.write_text("#!/bin/sh\nprintf '%s' '<html><head><title>Navigation failed</title></head><body><h1>Navigation failed</h1>"
                    f"<p>Reason: CouldntResolveHost</p></body></html>'\nexit {saida}\n", encoding="utf-8")
    leve.chmod(0o755)
    e = escada(DegrauLightpanda(binario=str(leve)), site)
    e.dormir = lambda _s: None
    assert e.buscar("https://suap.exemplo.go.gov.br/").degrau == NAVEGADOR and e.aprendido == {"suap.exemplo.go.gov.br": 1}


@pytest.mark.parametrize("nova", ['<div id="content-core"></div><main>%s</main>', "<main>%s</main>"], ids=["a região ficou vazia", "a região sumiu"])
def test_a_lista_que_saiu_da_regiao_continua_a_ser_lida(tmp_path, calendario, nova):
    """O site muda de desenho e a lista sai da região que o motor lê: a página inteira passa a valer. Antes a assinatura era a do vazio,
    sempre igual, e a fonte ficava «sem mudança» para sempre (oito fontes, entre elas os editais do Ministério da Cultura)."""
    fonte = EDITAIS + 'seletor = "#content-core"\n'
    trouxe = links(motor(tmp_path, fonte, Degrau("1 · API", pagina(lista(1)))))
    assert trouxe == ["https://www.exemplo.go.gov.br/e1"]                # o menu fica de fora enquanto a região existe
    for n in (2, 3):
        calendario.dia += timedelta(days=1)
        assert f"https://www.exemplo.go.gov.br/e{n}" in links(motor(tmp_path, fonte, Degrau("1 · API", pagina(lista(*range(1, n + 1), regiao=nova)))))


def test_a_regiao_com_aviso_e_sem_link_continua_valendo(tmp_path, calendario):
    corpo = lista(regiao='<div id="content-core"><p>Não há edital de chamamento aberto neste momento.</p>%s</div>')
    m = motor(tmp_path, EDITAIS + 'seletor = "#content-core"\n', Degrau("1 · API", pagina(corpo)))
    assert links(m) == [] and situacao(m, "Editais") != "erro"


def test_a_regiao_aprendida_vai_ao_cerebro_por_evento_e_vale_no_processo_seguinte(tmp_path, calendario, monkeypatch):
    """O seletor adaptável guarda a impressão digital da região e a reencontra quando o site troca o nome dela. O Scrapling a escrevia
    direto no Cérebro (a tabela storage, sem evento, uma por domínio): agora quem escreve é o gravador (R17), e só quando ela muda."""
    pytest.importorskip("scrapling")
    vivo, fonte = tmp_path / "vivo", EDITAIS + 'seletor = "#content-core"\n'
    vivo.mkdir()
    monkeypatch.setenv("ELDORADO_DADOS", str(vivo))

    def um_dia(corpo: str) -> tuple[list[str], str]:
        monkeypatch.setattr(estrutura_site, "REGIOES", {}, raising=False)       # outro processo: só vale o que está no Cérebro
        m = motor(tmp_path, fonte, Degrau("1 · API", pagina(corpo)))
        trouxe = [x.rsplit("/", 1)[1] for x in links(m)]
        calendario.dia += timedelta(days=1)
        return trouxe, dict(m.estado.con.execute("SELECT fonte, substr(em, 1, 10) FROM motor_assinatura")).get("região · Editais", "nenhum evento")
    assert um_dia(lista(1)) == (["e1"], "2026-11-25") and list(vivo.iterdir()) == []
    assert um_dia(lista(1, 2)) == (["e2"], "2026-11-25")                 # a lista mudou, a região é a mesma: nenhum evento a mais
    assert um_dia(lista(1, 2, 3, regiao='<div id="conteudo">%s</div>')) == (["e3"], "2026-11-25")        # reencontrada, sem o menu
    assert list(vivo.iterdir()) == []


@pytest.mark.parametrize("arquivo,seletor,mudanca,vale", [
    ("site-funarte/1c23ee0c4cd5", "#content-core", "trocou de nome", "a região"),
    ("ministerios-publicos/9f28ac412f48", "#content", "trocou de nome", "a região"),
    ("site-funarte/1c23ee0c4cd5", "#content-core", "trocou de nome e perdeu os links", "a página inteira"),
    ("ministerios-publicos/9f28ac412f48", ".col-md-9", "sumiu", "a página inteira")])
def test_a_regiao_reencontrada_e_a_mesma_ou_vale_a_pagina_inteira(tmp_path, monkeypatch, arquivo, seletor, mudanca, vale):
    """Em páginas reais guardadas: a região que só trocou de nome fica a 85 a 92 de semelhança; quando ela some, a vizinha mais parecida
    chega a 84,7 (a coluna lateral do portal da Procuradoria), e ler a vizinha seria ficar cego de novo."""
    pytest.importorskip("scrapling")
    from selectolax.lexbor import LexborHTMLParser

    monkeypatch.setenv("ELDORADO_DADOS", str(tmp_path))
    monkeypatch.setattr(estrutura_site, "REGIOES", {}, raising=False)
    html, url = Path(f"testes/paginas/{arquivo}.html").read_text(encoding="utf-8", errors="replace"), "https://www.exemplo.gov.br/editais"

    def enderecos(h: str, s: str | None = seletor) -> list[str]:
        return [p.link for p in estrutura_site.links(lambda u: Resposta(u, 200, h.encode(), "text/html"), url, mesmo_dominio=False, seletor=s)]
    da_regiao, nova = enderecos(html), LexborHTMLParser(html)
    no = nova.css_first(seletor)
    if mudanca == "sumiu":
        no.decompose()
    else:
        no.attrs["id"] = "conteudo-novo"
        if "perdeu" in mudanca:
            no.inner_html = "<p>Compartilhe esta página</p>"
    assert 0 < len(da_regiao) < len(enderecos(html, None))
    assert enderecos(nova.html) == (da_regiao if vale == "a região" else enderecos(nova.html, None))


def test_o_seletor_em_xpath_le_a_sua_regiao(tmp_path, calendario):
    """O motor modelo oferece o seletor em XPath; a assinatura não o entendia, e a leitura terminava em erro."""
    m = motor(tmp_path, EDITAIS + '''seletor = "xpath://div[@id='content-core']"\n''', Degrau("1 · API", pagina(lista(1))))
    assert links(m) == ["https://www.exemplo.go.gov.br/e1"]


# ------------------------------------------------- 6. o tempo do acionamento vale até o fim, e o que o motor achou não se perde
def quatro_sites(etapa: str) -> str:
    """Quatro lugares a ler: as fontes, os alvos vigiados ou, na segunda etapa, os domínios das fontes."""
    if etapa == "alvos":
        return "\n".join(f'[[alvo]]\nid = "a{n}"\nnome = "Órgão {n}"\nenderecos = ["https://www.orgao{n}.go.gov.br/editais"]' for n in range(4))
    return "\n".join(f'[[fonte]]\nnome = "Órgão {n}"\nurl = "https://www.orgao{n}.go.gov.br/editais"\ntipo = "pagina"' for n in range(4))


LUGARES = {"fontes": 8, "alvos": 8, "subpáginas": 26}                    # o que se lê, e um tempo (s) que não dá para os quatro


@pytest.fixture
def acionamento(request, tmp_path, calendario, monkeypatch):
    """Um acionamento, com tempo para menos que os quatro lugares: o motor, e de quais deles ele trouxe um edital."""
    etapa, tempo, relogio = request.param, LUGARES[request.param], [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: relogio[0])

    def responde(url: str) -> Resposta:
        relogio[0] += 4
        orgao = "/".join(url.split("/", 3)[:3])
        if url.endswith("/robots.txt"):
            return Resposta(url, 200, f"Sitemap: {orgao}/mapa.xml".encode(), "text/plain")
        if url.endswith("/mapa.xml"):
            return Resposta(url, 200, f"<urlset><url><loc>{orgao}/edital-de-chamamento-novo</loc><lastmod>{calendario.dia}</lastmod></url></urlset>".encode(), "application/xml")
        return pagina(lista(1))(url)
    site = Degrau("1 · API", responde)

    def acionar() -> tuple[MotorCanal, set[str]]:
        inicio, m = relogio[0], motor(tmp_path, quatro_sites(etapa), site)
        m.cfg.canivete.subpaginas, m.cfg.acesso.tempo_maximo_s = etapa == "subpáginas", tempo
        trouxe = {x.split("/", 3)[2] for x in links(m) if etapa != "subpáginas" or "novo" in x}
        assert relogio[0] - inicio < tempo + 8                           # o tempo, mais o lugar que já tinha começado
        return m, trouxe
    acionar.site = site
    return acionar


@pytest.mark.parametrize("acionamento", ["alvos", "subpáginas"], indirect=True)
def test_o_motor_para_no_tempo_e_continua_no_acionamento_seguinte(acionamento):
    """O motor das 50 prefeituras lia as fontes e entrava nas subpáginas de 103 domínios (22 min) sem olhar o relógio: era abandonado
    em 26 dos últimos 31 dias. Agora para no tempo, volta numa passagem seguinte e segue de onde parou, sem ler nada duas vezes."""
    primeiro, antes = acionamento()
    assert primeiro.incompleto and 0 < len(antes) < 4
    segundo, depois = acionamento()                                      # no mesmo dia, na passagem seguinte
    assert not segundo.incompleto and len(antes | depois) == 4 and not antes & depois
    assert max(Counter(acionamento.site.pedidos).values()) == 1


@pytest.mark.parametrize("acionamento", LUGARES, indirect=True)
def test_o_que_nao_coube_num_dia_abre_o_seguinte(acionamento, calendario):
    """Com um só acionamento por dia, em ordem fixa, os últimos domínios da lista nunca seriam lidos."""
    trouxe = acionamento()[1]
    calendario.dia += timedelta(days=1)
    assert len(trouxe | acionamento()[1]) == 4


class MotorQuePrende:
    """Acha um edital e fica preso num site (ou cai); solto, ainda acha outro."""
    id = "prefeituras"

    def __init__(self, cai=False):
        self.cai, self.solto, self.terminou = cai, threading.Event(), threading.Event()

    def buscar(self, _plano):
        yield Achado(id="edital-1", motor=self.id, encontrado_em="2026-12-24", titulo="Edital 1", link_divulgacao="https://x.go.gov.br/1", dados={})
        if self.cai:
            raise ConnectionError("a rede caiu")
        self.solto.wait(20)
        yield Achado(id="edital-2", motor=self.id, encontrado_em="2026-12-24", titulo="Edital 2", link_divulgacao="https://x.go.gov.br/2", dados={})
        self.terminou.set()


@pytest.fixture
def passagem(diario, monkeypatch):
    """Uma passagem da Regência, com o prazo da coleta encurtado, e o que ela entregou."""
    espera = concurrent.futures.wait
    monkeypatch.setattr(concurrent.futures, "wait", lambda f, timeout, return_when: espera(f, timeout=0.05, return_when=return_when))
    monkeypatch.setattr(regencia, "ATRASADOS", [], raising=False)
    monkeypatch.setattr(regencia, "PENDENTES_DO_DIA", {})

    def rodar(*motores) -> tuple[list[str], list[str]]:
        reg = Registro()
        reg._modulos.update({m.id: m for m in motores})
        r = regencia.Regencia(None, Governador(lambda: Leitura(processador=.2, memoria=.3, disco=.4)), reg, diario)
        r.orcamento_coleta_s, r.folga_coleta_s, r.governador.paralelismo = 0.2, 0.1, lambda _m=None: 1
        plano = {"passagem": "p", "motores": [{"modulo": m.id, "janela_inicio": "", "janela_fim": "", "motivo": "prova"} for m in motores]}
        achados, adiados = r.acionar(plano)
        return [a["id"] for a in achados], adiados
    return rodar


def test_o_motor_abandonado_entrega_o_que_ja_tinha_achado(passagem):
    """Em um mês, 22 dos 84 achados do motor das prefeituras ficaram marcados como entregues sem ninguém os receber. O que ele achar
    depois de abandonado (ele continua até o fim do lugar em que estava) entra na passagem seguinte."""
    motor_ = MotorQuePrende()
    assert passagem(motor_) == (["edital-1"], ["prefeituras"])
    motor_.solto.set()
    assert motor_.terminou.wait(5) and passagem() == (["edital-2"], []) and passagem() == ([], [])


def test_o_que_o_motor_abandonado_acha_enquanto_os_outros_leem_entra_na_mesma_passagem(passagem, diario):
    """A coleta do dia costuma ser a última passagem do bloco (30 de 35 dias): o que esperasse a seguinte acabaria com o processo."""
    from eldorado.base.nucleo.eventos import ler

    preso = MotorQuePrende()

    class Outro:
        id = "diario"

        def buscar(self, _plano):
            preso.solto.set()
            assert preso.terminou.wait(5)
            yield Achado(id="ato-1", motor=self.id, encontrado_em="2026-12-24", titulo="Ato 1", link_divulgacao="https://y.go.gov.br/1", dados={})
    achados, adiados = passagem(preso, Outro())
    assert sorted(achados) == ["ato-1", "edital-1", "edital-2"] and adiados == ["prefeituras"]
    execucoes = [e.dados for e in ler(diario.pasta) if e.tipo == "motor.execucao"]                # o Cérebro aprende por elas as horas de cada motor
    assert [(e["motor"], e["achados"], e["aceitos"]) for e in execucoes] == [("diario", 1, 1)]


def test_o_motor_que_cai_no_meio_entrega_o_que_ja_tinha_achado(passagem):
    assert passagem(MotorQuePrende(cai=True)) == (["edital-1"], [])


# ------------------------------------------- 7. o site que falhou um dia não é de coleta local: a escada inteira, e de novo no dia seguinte
class Passagens:
    """As leituras de um site por muitos dias. Cada uma é um processo novo: a escada começa do que o Cérebro guarda, e o que ela aprende
    volta para ele pelos eventos."""

    def __init__(self, tmp_path, monkeypatch, *degraus):
        self.pasta, self.degraus, self.hora = tmp_path, degraus, datetime(2026, 12, 1, 7, tzinfo=timezone.utc)
        monkeypatch.setattr(ESC, "agora", lambda: self.hora.isoformat())
        cer.abrir(tmp_path / "cerebro.db").close()

    def ler(self, horas: float = 0, url: str = "https://www.fundacao.org.br/editais") -> str:
        """O degrau que leu o site, tantas horas depois da leitura anterior; ou «falhou»; ou «coleta local»."""
        self.hora += timedelta(hours=horas)
        eventos = self.pasta / f"eventos-{self.hora:%d-%H%M}"
        e = Escada(list(self.degraus), diario=Diario(eventos, "t"), intervalo_padrao=0, tentativas=1)
        e.relogio = self.hora.timestamp
        e.semear(ESC.ler_aprendido(self.pasta))
        e.semear_pendentes(ESC.ler_pendentes(self.pasta))
        try:
            return e.buscar(url).degrau
        except Bloqueado:
            return "falhou"
        except Pendente:
            return "coleta local"
        finally:
            con = cer.abrir(self.pasta / "cerebro.db")
            Gravador({"cerebro": con, "biblioteca": con, "especial": con}).aplicar(list(ler_eventos(eventos)))
            con.close()


def abre_quando(chave: list[bool]):
    return lambda u: pagina(lista(1))(u) if chave[0] else fora_do_ar(u)


def test_o_site_que_abria_e_falhou_um_dia_e_pedido_no_dia_seguinte(tmp_path, monkeypatch):
    """26 vezes em 40 dias um site ficou uma semana sem leitura por uma falha passageira, e abriu na primeira nova tentativa."""
    no_ar = [True]
    api = Degrau("1 · API", abre_quando(no_ar))
    p = Passagens(tmp_path, monkeypatch, api, Degrau("9 · computador da titular", ao_computador_local))
    for _ in range(2):                                                   # depois de voltar, uma falha nova é outra vez a primeira
        assert p.ler(24 * 9) == "1 · API"
        no_ar[0] = False
        assert p.ler(24) == "falhou"
        no_ar[0], pedidos = True, len(api.pedidos)
        assert p.ler(3) == p.ler(3) == "falhou" and len(api.pedidos) == pedidos                # no mesmo dia a escada não sobe de novo
        assert p.ler(17) == "1 · API"


def test_o_site_que_falha_em_dois_dias_e_de_coleta_local_e_espera_uma_semana(tmp_path, monkeypatch):
    no_ar = [True]
    api = Degrau("1 · API", abre_quando(no_ar))
    p = Passagens(tmp_path, monkeypatch, api, Degrau("9 · computador da titular", ao_computador_local))
    p.ler()
    no_ar[0], situacoes, subidas = False, [], []
    for dia in range(1, 18):
        antes = len(api.pedidos)
        situacoes.append(p.ler(24))
        subidas += [dia] * (len(api.pedidos) - antes)
    assert situacoes == ["falhou"] + ["coleta local"] * 16
    assert subidas == [1, 2, 9, 16]                                      # R56: a escada inteira uma vez por semana


def test_antes_do_computador_local_a_escada_pede_o_proprio_site(tmp_path, monkeypatch):
    """Em 20 das 36 condenações de fontes fora da lista da ponte, a escada começou pela cópia arquivada, aprendida num dia ruim, e entregou o
    site ao computador local sem pedir nada a ele. E a cópia, que é velha, só entra depois dos degraus que abrem o próprio site."""
    no_ar, navegador, copia = [False], [True], [True]
    degraus = [Degrau("1 · API", abre_quando(no_ar)), Degrau("4 · Patchright", abre_quando(navegador)), Degrau("6 · Wayback", abre_quando(copia)),
               Degrau("9 · computador da titular", ao_computador_local)]
    p = Passagens(tmp_path, monkeypatch, *degraus)
    assert p.ler() == "4 · Patchright"
    no_ar[0], navegador[0] = True, False
    assert p.ler(24) == "1 · API" and not degraus[2].pedidos
    no_ar[0] = False
    assert p.ler(24) == "6 · Wayback"
    no_ar[0], copia[0] = True, False
    assert p.ler(24) == "1 · API"


def test_o_site_da_lista_da_ponte_segue_com_uma_tentativa_pela_ponte_a_cada_leitura(tmp_path, monkeypatch):
    """O site que recusa a nuvem está na lista da ponte: ele não ganha subidas a mais, porque a ponte já o tenta em toda leitura."""
    no_ar = [True]
    api, ponte = Degrau("1 · API", fora_do_ar), Degrau("P · ponte BR (HostGator)", abre_quando(no_ar))
    p = Passagens(tmp_path, monkeypatch, api, ponte, Degrau("9 · computador da titular", ao_computador_local))
    tjgo = "https://www.tjgo.jus.br/editais"
    assert p.ler(url=tjgo) == "P · ponte BR (HostGator)" and len(api.pedidos) == 1
    no_ar[0] = False
    assert [p.ler(24, tjgo) for _ in range(3)] == ["coleta local"] * 3 and (len(api.pedidos), len(ponte.pedidos)) == (1, 4)


# ------------------------------------------------------------------- 8. o endereço sem site não é pedido a ninguém
def test_o_endereco_sem_site_nao_e_pedido_nem_ensina_um_degrau():
    """O link pela metade («/go/v1/…», 40 vezes em dezembro) subia a escada até o navegador, que mostrava a própria página de erro; ela
    virava documento do livro, e o Cérebro aprendia que o site sem nome abre no navegador."""
    navegador = Degrau("3 · Lightpanda", pagina(lista(1)))
    e = escada(Degrau("1 · API", fora_do_ar), navegador)
    for endereco in ("/go/v1/AcMSu33YCgIQ", "", "https:///edital"):
        with pytest.raises(Indisponivel, match="sem o site"):
            e.buscar(endereco)
    assert navegador.pedidos == [] and e.aprendido == {}


# ------------------------------------------ 9. a busca do site da prefeitura é pedida à API, que acompanha as publicações
def test_a_busca_por_chamamento_das_prefeituras_traz_o_que_o_site_publica(tmp_path):
    """Niquelândia publicou dois chamamentos em 17/11 e Minaçu um em 27/11; a página da busca dos dois é a mesma desde 10/11."""
    hoje = M.hoje_local()

    def site(u):
        if "/wp-json/wp/v2/posts" not in u:
            return pagina("<body><main><p>Você pesquisou por: chamamento. Estes são os resultados da busca no portal.</p></main></body>")(u)
        pedido = parse_qs(urlsplit(u).query)
        assert pedido["search"] == ["chamamento"] and 0 < (hoje - date.fromisoformat(pedido["after"][0][:10])).days <= 45
        novo = {"id": 7, "date": f"{hoje}T10:00:00", "title": {"rendered": "Edital de Chamamento Público nº 001/2026"}, "excerpt": {"rendered": ""},
                "link": f"https://{urlsplit(u).hostname}/edital-de-chamamento-publico-no-001-2026/"}
        return Resposta(u, 200, json.dumps([novo]).encode(), "application/json")
    fontes = tomllib.loads((CONFIG / "prefeituras-50-go.toml").read_text(encoding="utf-8"))["fonte"]
    nomes = [f["nome"] for f in fontes if "Busca do WordPress por" in f["nome"] and ESC.dominio(f["url"]) not in PAGINA_VIVA]
    sites = {urlsplit(x).hostname for x in links(em_producao(tmp_path, "prefeituras-50-go", nomes, Degrau("1 · API", site)))}
    assert len(nomes) == len(sites) == 25 and {"www.niquelandia.go.gov.br", "www.minacu.go.gov.br"} <= sites


PAGINA_VIVA = {"aparecida.go.gov.br", "jatai.go.gov.br"}       # as duas buscas que mudam a cada leitura (41 de 45 e 44 de 44); as outras, de 1 a 6


def test_a_busca_lida_como_pagina_so_fica_onde_a_api_recusa_ou_nao_mostra():
    """Em nenhum motor a página «/?s=» parada repete a API do mesmo site. Entre as prefeituras ficam três: a de Luziânia, porque lá a API recusa, e
    as duas que acompanham o site."""
    for arquivo in sorted(CONFIG.glob("*.toml")):
        cfg = tomllib.loads(arquivo.read_text(encoding="utf-8"))
        buscas, com_api = ({ESC.dominio(f["url"]) for f in cfg["fonte"] if trecho in f.get("url", "")} for trecho in ("/?s=", "/wp-json/"))
        assert not buscas & com_api - PAGINA_VIVA, arquivo.name
        if arquivo.name.startswith("prefeitura"):
            assert buscas == ({"luziania.go.gov.br", *PAGINA_VIVA} if arquivo.stem == "prefeituras-50-go" else set()), arquivo.name
            assert any("/?s=chamamento" in r for r in cfg["aprendizado"]["rotas_que_falharam"]), arquivo.name       # para ninguém recolocar (R54)


def test_a_busca_que_acompanha_o_site_continua_a_ser_lida(tmp_path):
    """12/11/2026: a página da busca de Aparecida trouxe, no dia seguinte, a abertura dos editais da Lei Aldir Blanc. A API do mesmo site, lida
    um minuto antes, não tinha nada: sem a página, o motor não teria visto."""
    abertura = "/aparecida-abre-inscricoes-para-editais-da-lei-aldir-blanc-nesta-quarta-feira-11"
    casa = f"<body><main><p>{'Notícias da prefeitura. ' * 5}</p><a href='{abertura}'>Aparecida abre inscrições para editais da Lei Aldir Blanc</a></main></body>"
    site = Degrau("1 · API", lambda u: Resposta(u, 200, b"[]", "application/json") if "/wp-json/" in u else pagina(casa)(u))
    m = em_producao(tmp_path, "prefeituras-50-go", ["Prefeitura de Aparecida de Goiânia — publicações com \"chamamento\"",
                                                    "Prefeitura de Aparecida de Goiânia — publicações com \"edital\"",
                                                    "Aparecida de Goiânia — Busca do WordPress por"], site)
    assert links(m) == [f"https://aparecida.go.gov.br{abertura}"]


# ------------------------------------------ 10. as plataformas de cultura de Goiás são lidas pela API, que traz o edital e o prazo
PLATAFORMAS = {"editaisgoias.com.br": "Secult", "mapa.culturagoias.com.br": "Secult", "portaldacultura.aparecida.go.gov.br": "Prefeitura de Aparecida de Goiânia"}


def oportunidades(u) -> str:
    """A resposta tem a forma da que foi gravada do Mapa Cultural do Ceará em 23/10/2026 (o mesmo programa, os «Mapas Culturais»)."""
    hoje, casa = M.hoje_local(), f"https://{urlsplit(u).hostname}"

    def quando(dias):
        return {"date": f"{hoje + timedelta(days=dias)} 23:59:00.000000", "timezone_type": 3, "timezone": "America/Sao_Paulo"}
    return json.dumps([{"id": n, "name": nome, "shortDescription": "PNAB, <b>ciclo 2</b>", "registrationFrom": quando(-20), "registrationTo": quando(15),
                        "singleUrl": f"{casa}/oportunidade/{n}/", "owner": {"id": 9, "name": "Secult"}} for n, nome in (
        (278, "Edital nº 06/2026 - Fomento a Pontos de Cultura & Memória"), (279, "Teste Recurso"),
        (280, "Recurso - Edital nº 06/2026 - Fomento a Pontos de Cultura"))])                                # como o MinC cadastra os recursos


def navegador_leve(tmp_path, corpo: str):
    """O Lightpanda diante de uma resposta que não é página, como o de verdade a imprime (medido em 25/12/2026)."""
    from eldorado.motores.acesso.navegador import DegrauLightpanda

    (tmp_path / "saida").write_text(corpo, encoding="utf-8")
    (tmp_path / "lightpanda").write_text(f"#!/bin/sh\ncat '{tmp_path / 'saida'}'\n", encoding="utf-8")
    (tmp_path / "lightpanda").chmod(0o755)
    return DegrauLightpanda(binario=str(tmp_path / "lightpanda"))


def moldura(corpo: str) -> str:
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"></head><body><pre>{escape(corpo, quote=False)}</pre></body></html>'


def test_as_plataformas_de_cultura_de_goias_sao_lidas_pela_api(tmp_path):
    hoje = M.hoje_local()

    def plataforma(u):
        if "/api/opportunity/find?@select=" in u and f"registrationTo=GTE({hoje})" in u:
            return Resposta(u, 200, oportunidades(u).encode(), "application/json")
        return pagina("<body><header><a href='/autenticacao/'>Entrar</a></header></body>")(u)
    m = em_producao(tmp_path, "plataforma-mapas-culturais", ["Aparecida — Plataforma", "Mapa Cultura Goiás", "Editais Goiás"], Degrau("1 · API", plataforma))
    assert {(a.link_divulgacao, a.dados["fim"][:10], a.dados["uf"], a.dados["orgao"]) for a in m.buscar(None)} == {
        (f"https://{casa}/oportunidade/278/", f"{hoje + timedelta(days=15)}", "GO", orgao) for casa, orgao in PLATAFORMAS.items()}


def test_a_consulta_lida_pelo_navegador_leve_volta_como_a_plataforma_mandou(tmp_path):
    """O Editais Goiás aprendeu o navegador leve em 08/11/2026: sem desfazer a moldura, a fonte seria «erro» todos os dias."""
    lista_dela = oportunidades("https://editaisgoias.com.br/")
    m = em_producao(tmp_path, "plataforma-mapas-culturais", ["Editais Goiás"], Degrau("1 · API", fora_do_ar), navegador_leve(tmp_path, moldura(lista_dela)))
    m.escada.aprendido = {"editaisgoias.com.br": 1}
    assert [a.titulo for a in m.buscar(None)] == ["Edital nº 06/2026 - Fomento a Pontos de Cultura & Memória"]
    escrita = '<!DOCTYPE html><html><head></head><body><pre>[1]</pre><p>a página que só mostra um exemplo</p></body></html>'
    for corpo in (escrita, moldura("um texto simples, que não é resposta de consulta")):
        assert navegador_leve(tmp_path, corpo).buscar("https://a.go.gov.br/", 9).conteudo.decode() == corpo


@pytest.mark.parametrize("resposta", ['{"error": true, "data": "Permission denied"}', "<html><body><p>" + "Portal em manutenção. " * 9 + "</p></body></html>"],
                         ids=["a recusa", "a página do portal"])
@pytest.mark.parametrize("pelo_navegador", [False, True])
def test_a_plataforma_que_nao_manda_a_lista_aparece_como_falha(tmp_path, resposta, pelo_navegador):
    impresso = moldura(resposta) if resposta.startswith("{") else resposta
    degrau = navegador_leve(tmp_path, impresso) if pelo_navegador else Degrau("1 · API", lambda u: Resposta(u, 200, resposta.encode(), "application/json"))
    m = em_producao(tmp_path, "plataforma-mapas-culturais", ["Editais Goiás"], degrau)
    assert list(m.buscar(None)) == [] and situacao(m, m.cfg.fonte[0].nome) == "erro"


def test_a_lista_de_oportunidades_que_a_api_traz_nao_e_lida_tambem_como_pagina():
    """O mesmo endereço de Aparecida era lido por dois motores, e o do Mapa Goiano, que já tem a API, também como página (R49)."""
    for nome, casa in (("plataforma-mapas-culturais", "mapagoiano.cultura.go.gov.br"), ("prefeituras-50-go", "portaldacultura.aparecida.go.gov.br")):
        cfg = tomllib.loads((CONFIG / f"{nome}.toml").read_text(encoding="utf-8"))
        lista_dela = f"https://{casa}/oportunidades/"
        assert lista_dela not in [f.get("url") for f in cfg["fonte"]]
        assert any(r.startswith(lista_dela) for r in cfg["aprendizado"]["rotas_que_falharam"])                    # para ninguém recolocar (R54)
