"""Item 6 do parecer dos motores (autorizado pela titular em 02/01/2027): o caderno de edições dos diários.

O diário numera as edições em sequência. O Cérebro passa a guardar o número da última edição vista, e cada número pulado é cobrado até ser
lido: na lista do ano (Goiânia), pelo endereço que a própria lista traz; no diário pedido por dia (Goiás), pelos dias entre as duas edições
lidas. Onde o site só mostra a edição do dia (a AGM), o número que falta fica à vista no relatório, e nenhum endereço é inventado."""
import json
import re
import tomllib
from datetime import date, timedelta
from pathlib import Path

import pytest

from eldorado.motores.acesso.escada import Bloqueado, Escada, Indisponivel, Resposta
from eldorado.motores.canal import motor as M
from eldorado.motores.canal.motor import MotorCanal
from eldorado.motores.descoberta.cadeia import Elo
from eldorado.motores.descoberta.edicoes import da_lista

CONFIG = Path("eldorado/motores/canal/config")
GOIANIA = "Diário Oficial de Goiânia — lista oficial do ano"
GOIAS = "Diário Oficial de Goiás — edições de ontem"
AGM = "Diário Municipal de Goiás (AGM)"
ATO = ("<p>SECRETARIA MUNICIPAL DE CULTURA</p><p>EDITAL DE CHAMAMENTO PÚBLICO Nº {n}/2026</p><p>Torna público o chamamento de organizações da "
       "sociedade civil para o termo de fomento, com inscrições abertas.</p>")


class Site:
    pesado = False
    nome = "1 · API"

    def __init__(self, responde):
        self.responde, self.pedidos = responde, []

    def buscar(self, url, tempo):
        self.pedidos.append(url)
        return self.responde(url)


@pytest.fixture
def relogio(monkeypatch):
    class Relogio:
        dia = date(2026, 12, 10)
    r = Relogio()
    monkeypatch.setattr(M, "hoje_local", lambda: r.dia)
    monkeypatch.setattr(M, "_agora", lambda: f"{r.dia.isoformat()}T12:00:00+00:00")
    return r


def ler(tmp_path, arquivo, fonte, site):
    """Uma leitura, num processo novo que só sabe o que o anterior entregou ao Cérebro: os endereços dos atos entregues, e o motor."""
    m = MotorCanal(CONFIG / f"{arquivo}.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.cfg.fonte = [f for f in m.cfg.fonte if f.nome.startswith(fonte)]
    assert len(m.cfg.fonte) == 1
    m.cfg.alvo, m.cfg.programa, m.cfg.canivete.subpaginas = [], None, False
    m.cfg.leitura.paginas_dos_achados, m.cfg.leitura.documentos = False, False
    m.escada = Escada([site], intervalo_padrao=0, tentativas=1)
    site.pedidos.clear()
    return sorted(a.link_divulgacao for a in m.buscar(None)), m


def caderno(m):
    return json.loads(m.estado.assinatura(f"edições · {m.cfg.fonte[0].nome}") or "{}")


def cobranca(m):
    return [x for x in m.relatorio if "edições" in x and "falta" in x]


# ------------------------------------------------------------------ 1. a lista do ano: o endereço do número pulado está na própria lista
def de_goiania(n: int, extra: str = "") -> str:
    return f"/Download/legislacao/diariooficial/2026/do_{date(2026, 12, 1) + timedelta(days=n - 8900):%Y%m%d}_{n:09d}{extra}.pdf"


def site_de_goiania(estado):
    def responde(u):
        if "lista_diarios" in u:
            itens = "".join(f"<a href='{x}'>Edição do diário</a>" for x in estado["lista"])
            return Resposta(u, 200, f"<!doctype html><html><body><h1>Diário Oficial</h1><p>As edições publicadas neste ano, da mais nova à mais antiga, em documento assinado</p>{itens}</body></html>".encode(), "text/html")
        n = re.search(r"_0*(\d+(?:_edi)?)\.pdf", u)[1]
        if n in estado.get("fora", {}):
            raise estado["fora"][n]
        return Resposta(u, 200, f"<!doctype html><html><body>{ATO.format(n=n)}</body></html>".encode(), "text/html")
    return Site(responde)


def numeros(links) -> list[str]:
    return [re.search(r"_0*(\d+(?:_edi)?)\.pdf", x)[1] for x in links]


def test_a_edicao_que_saiu_da_lista_das_tres_mais_novas_e_lida_pelo_numero(tmp_path, relogio):
    """O motor lê as três mais novas. Parado uns dias, as do meio não voltavam nunca: agora o número pulado é pedido, na mesma leitura."""
    estado = {"lista": [de_goiania(n) for n in (8903, 8902, 8901, 8900)]}
    site = site_de_goiania(estado)
    vieram, m = ler(tmp_path, "do-goiania", GOIANIA, site)
    assert numeros(vieram) == ["8901", "8902", "8903"] and caderno(m)["ultima"] == 8903
    estado["lista"] = [de_goiania(n) for n in range(8909, 8899, -1)]
    relogio.dia += timedelta(days=6)
    vieram, m = ler(tmp_path, "do-goiania", GOIANIA, site)
    assert numeros(vieram) == ["8904", "8905", "8906", "8907", "8908", "8909"]                  # a 8900, de antes do caderno, não é cobrada
    assert caderno(m)["ultima"] == 8909 and caderno(m)["faltam"] == {} and not cobranca(m)
    relogio.dia += timedelta(days=1)
    vieram, m = ler(tmp_path, "do-goiania", GOIANIA, site)
    assert vieram == [] and len(site.pedidos) == 4                                            # lida uma vez só: nada é pedido de novo


def test_o_numero_pulado_fica_cobrado_ate_abrir(tmp_path, relogio):
    estado = {"lista": [de_goiania(8903)]}
    site = site_de_goiania(estado)
    ler(tmp_path, "do-goiania", GOIANIA, site)
    estado.update(lista=[de_goiania(n) for n in range(8908, 8902, -1)], fora={"8904": Bloqueado("status 403")})
    relogio.dia += timedelta(days=5)
    vieram, m = ler(tmp_path, "do-goiania", GOIANIA, site)
    assert numeros(vieram) == ["8906", "8907", "8908"] and "8904 e 8905" in cobranca(m)[0]      # a fila para na primeira que falha, até o dia seguinte
    for _ in range(4):                                                                        # bloqueada não é inexistente: segue cobrada
        relogio.dia += timedelta(days=1)
        vieram, m = ler(tmp_path, "do-goiania", GOIANIA, site)
        assert list(caderno(m)["faltam"]) == ["8904"]
    estado["fora"].clear()
    relogio.dia += timedelta(days=1)
    vieram, m = ler(tmp_path, "do-goiania", GOIANIA, site)
    assert numeros(vieram) == ["8904"] and caderno(m)["faltam"] == {}


def test_a_edicao_extra_do_mesmo_numero_tambem_e_lida(tmp_path, relogio):
    """A edição extra leva o número da comum («…8903_edi.pdf»): não há número pulado, e ela se perdia se saíssem outras três depois."""
    estado = {"lista": [de_goiania(8903)]}
    site = site_de_goiania(estado)
    ler(tmp_path, "do-goiania", GOIANIA, site)
    estado["lista"] = [de_goiania(n) for n in (8906, 8905, 8904)] + [de_goiania(8903, "_edi"), de_goiania(8903)]
    relogio.dia += timedelta(days=3)
    assert numeros(ler(tmp_path, "do-goiania", GOIANIA, site)[0]) == ["8903_edi", "8904", "8905", "8906"]


@pytest.mark.parametrize("fora", [None, Indisponivel("status 404: a página não existe")], ids=["fora da lista", "o documento dá 404"])
def test_o_numero_que_nao_existe_sai_da_cobranca_depois_de_tres_dias(tmp_path, relogio, fora):
    estado = {"lista": [de_goiania(8903)], "fora": {"8904": fora} if fora else {}}
    site = site_de_goiania(estado)
    ler(tmp_path, "do-goiania", GOIANIA, site)
    estado["lista"] = [de_goiania(n) for n in range(8908, 8902, -1) if fora or n != 8904]
    faltam = []
    for _ in range(4):
        relogio.dia += timedelta(days=1)
        _, m = ler(tmp_path, "do-goiania", GOIANIA, site)
        faltam.append("8904" in caderno(m)["faltam"])
    assert faltam == [True, True, False, False]


def test_a_numeracao_que_recomeca_ou_da_um_salto_nao_vira_cobranca(tmp_path, relogio):
    estado = {"lista": [de_goiania(8903)]}
    site = site_de_goiania(estado)
    ler(tmp_path, "do-goiania", GOIANIA, site)
    relogio.dia += timedelta(days=40)
    for n in (1, 5000):
        estado["lista"] = [f"/Download/legislacao/diariooficial/2027/do_2027011{2 + n % 2}_{n:09d}.pdf"] if n == 1 else \
            [f"/Download/legislacao/diariooficial/2027/do_20270118_{n:09d}.pdf"]
        vieram, m = ler(tmp_path, "do-goiania", GOIANIA, site)
        assert numeros(vieram) == [str(n)] and caderno(m)["ultima"] == n and caderno(m)["faltam"] == {}
        relogio.dia += timedelta(days=1)


# ------------------------------------------------------------------ 2. o diário pedido por dia: a lista que veio vazia e a edição que saiu depois
def site_de_goias(edicoes):
    """edicoes: o dia → os números que a lista daquele dia mostra agora."""
    def responde(u):
        if "edicoes_from_data" in u:
            dia = re.search(r"data/(.*)\.json", u)[1]
            itens = [{"id": n - 20000, "numero": n, "suplemento": 0, "data": "{2}/{1}/{0}".format(*dia.split("-"))} for n in edicoes.get(dia, [])]
            return Resposta(u, 200, json.dumps({"erro": False, "itens": itens}).encode(), "application/json")
        n = u.rsplit("/", 1)[-1]
        return Resposta(u, 200, (f"<html><body><p>Diário Oficial do Estado de Goiás</p><li><a class='linkMateria' data-materia-id='{n}'>#{n} - Edital de "
                                 f"chamamento público {n}</a></li></body></html>").encode(), "text/html")
    return Site(responde)


def test_a_edicao_que_saiu_depois_da_leitura_do_dia_e_cobrada_pelo_numero(tmp_path, relogio):
    """A lista do dia 10 respondeu vazia (a edição saiu tarde): era «lida», e ninguém voltava. O número pulado faz pedir os dias entre as duas."""
    edicoes = {"2026-12-09": [24901]}
    site = site_de_goias(edicoes)
    assert len(ler(tmp_path, "do-goias", GOIAS, site)[0]) == 1
    relogio.dia += timedelta(days=1)
    assert ler(tmp_path, "do-goias", GOIAS, site)[0] == []                                      # o dia 10, ainda vazio
    edicoes.update({"2026-12-10": [24902], "2026-12-11": [24903]})
    relogio.dia += timedelta(days=1)
    vieram, m = ler(tmp_path, "do-goias", GOIAS, site)
    assert [x.rsplit("/", 1)[-1] for x in vieram] == ["4902", "4903"] and caderno(m)["faltam"] == {}
    relogio.dia += timedelta(days=1)
    ler(tmp_path, "do-goias", GOIAS, site)
    assert len(site.pedidos) == 1


def test_o_numero_que_o_diario_de_goias_nao_usou_e_pedido_tres_dias(tmp_path, relogio):
    edicoes = {"2026-12-09": [24901], "2026-12-10": [24903]}
    site = site_de_goias(edicoes)
    pedidos = []
    for _ in range(6):
        _, m = ler(tmp_path, "do-goias", GOIAS, site)
        pedidos.append(sum("2026-12-09.json" in u for u in site.pedidos))
        relogio.dia += timedelta(days=1)
    assert pedidos == [1, 1, 1, 1, 0, 0] and caderno(m)["faltam"] == {}


# ------------------------------------------------------------------ 3. o site que só mostra a edição do dia
def test_a_edicao_da_agm_que_falta_fica_a_vista_e_nenhum_endereco_e_inventado(tmp_path, relogio):
    dia = {"n": 114697, "em": "2026-12-23"}

    def responde(u):
        if "diariomunicipal" in u:
            pdf = f"https://www-storage.voxtecnologia.com.br/?m=sigpub.publicacao&f=3392&i=publicado_{dia['n']}_{dia['em']}_v1p1.pdf"
            return Resposta(u, 200, f"<!doctype html><html><body><p>Diário Municipal de Goiás: a edição do dia, com os atos dos municípios</p><input type='hidden' id='urlPdf' value='{pdf}'></body></html>".encode(), "text/html")
        return Resposta(u, 200, f"<!doctype html><html><body><p>PREFEITURA MUNICIPAL DE BURITI DE GOIÁS</p>{ATO.format(n=1)}</body></html>".encode(), "text/html")
    site = Site(responde)
    relogio.dia = date(2026, 12, 24)
    ler(tmp_path, "novo-diarios-municipais-go", AGM, site)
    dia.update(n=114700, em="2026-12-29")
    relogio.dia = date(2026, 12, 30)
    _, m = ler(tmp_path, "novo-diarios-municipais-go", AGM, site)
    assert list(caderno(m)["faltam"]) == ["114698", "114699"] and len(site.pedidos) == 2
    assert "114698 e 114699" in cobranca(m)[0] and "23/12 a 29/12" in cobranca(m)[0]
    for _ in range(5):                                                                        # o site não mostra as antigas: isso não prova que não existem
        relogio.dia += timedelta(days=1)
        _, m = ler(tmp_path, "novo-diarios-municipais-go", AGM, site)
    assert len(caderno(m)["faltam"]) == 2
    relogio.dia += timedelta(days=45)
    _, m = ler(tmp_path, "novo-diarios-municipais-go", AGM, site)
    assert caderno(m)["faltam"] == {}


# ------------------------------------------------------------------ 4. a memória é do Cérebro, e a peça é de todos os motores
def test_o_caderno_so_e_guardado_com_a_leitura_terminada(tmp_path, relogio):
    """A leitura cortada pelo tempo não entregou os atos: o número não pode constar como visto."""
    estado = {"lista": [de_goiania(8903)]}
    m = MotorCanal(CONFIG / "do-goiania.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m.cfg.fonte = [f for f in m.cfg.fonte if f.nome.startswith(GOIANIA)]
    m.cfg.alvo, m.cfg.canivete.subpaginas = [], False
    m.escada = Escada([site_de_goiania(estado)], intervalo_padrao=0, tentativas=1)
    m._descobrir(m.cfg.fonte[0])
    assert caderno(m) == {}
    m.estado.leitura(m.cfg.fonte[0].nome, "2026-12-10T12:00:00+00:00")
    assert caderno(m)["ultima"] == 8903


def test_os_diarios_numerados_tem_o_caderno_ligado():
    com = {(a.stem, f["nome"]) for a in CONFIG.glob("*.toml") for f in tomllib.loads(a.read_text(encoding="utf-8")).get("fonte", []) if f.get("edicoes")}
    assert {x for x, _ in com} == {"do-goiania", "do-goias", "novo-diarios-municipais-go"} and len(com) == 5
    assert "edicoes" in Path("eldorado/base/motor_modelo/modelo.toml").read_text(encoding="utf-8")


def test_o_caderno_le_as_paginas_de_verdade_gravadas_dos_tres_diarios():
    """Nas páginas gravadas em 23/10/2026: o número e a data de cada edição, como cada site os escreve."""
    for arquivo, fonte, pagina, ultima, dia, quantas in (
            ("do-goiania", GOIANIA, "230a763c75f2.html", 8889, date(2026, 10, 22), 202), ("do-goias", GOIAS, "76b108b94191.json", 24891, date(2026, 10, 22), 1),
            ("novo-diarios-municipais-go", AGM, "3c1b0e5b10e5.html", 114654, date(2026, 10, 22), 1)):
        cfg = next(f for f in tomllib.loads((CONFIG / f"{arquivo}.toml").read_text(encoding="utf-8"))["fonte"] if f["nome"].startswith(fonte))
        vistas = da_lista(Path(f"testes/paginas/{arquivo}/{pagina}").read_bytes(), "https://x.go.gov.br/", Elo(**cfg["cadeia"][0]), cfg["edicoes"])
        maior = max(vistas, key=lambda e: e.numero)
        assert (maior.numero, maior.data, len(vistas)) == (ultima, dia, quantas), arquivo


def test_a_busca_que_trouxe_texto_sem_aviso_diz_isso_no_relatorio(tmp_path, relogio):
    """A busca do Diário de Goiás nunca trouxe um achado, e não se sabia se a resposta vinha vazia ou se o aviso não era reconhecido no texto:
    eram a mesma «suspeita». Agora a leitura diz qual das duas."""
    def responde(u):
        return Resposta(u, 200, json.dumps({"hits": {"hits": [{"_id": "1_1", "_source": {"conteudo": "extrato de contrato de limpeza"}}]}}).encode(), "application/json")
    _, m = ler(tmp_path, "do-goias", "Diário Oficial de Goiás — busca de texto completo", Site(responde))
    assert any("1 texto(s) lido(s), nenhum registro reconhecido" in x for x in m.relatorio)
