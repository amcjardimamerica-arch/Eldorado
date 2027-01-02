"""Item 5 do parecer dos motores, depois da revisão (02/01/2027): as seis vagas do dia da busca por cidades não ficam presas nas mesmas páginas, a
busca que nenhum buscador geral respondeu não conta como lida, e a falha de hoje não apaga da relação a leitura boa de ontem."""
from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta

import pytest

from eldorado.motores.acesso.escada import Indisponivel
from eldorado.motores.canal import motor as M
from eldorado.motores.canal.cobertura_municipios import relacao
from eldorado.motores.canal.estado import EstadoMotor
from eldorado.motores.descoberta.pistas import Pista

INICIO = date(2027, 3, 10)
ENCERRADA, ABERTA = "Inscrições encerradas em 10/02/2026", "Inscrições até 30/04/2027"


class Resposta:
    degrau, status, tipo = "x", 200, "text/html"

    def __init__(self, url, conteudo):
        self.url, self.conteudo = url, conteudo


class Mundo:
    """A busca e os sites sem rede; cada dia é um processo novo, que só sabe o que o anterior entregou ao Cérebro."""

    def __init__(self, tmp_path, monkeypatch):
        self.tmp, self.mp = tmp_path, monkeypatch
        self.relato, self.textos, self.fora, self.abertas = ["searxng: 20 pista(s), 20 nova(s)"], {}, {}, []
        self.pistas = self.pagina(range(10))
        self.cfg = ('[motor]\nid = "m"\nnome = "m"\ncategoria = "c"\nfinalidade = "f"\n[[fonte]]\nnome = "grupo 0"\nurl = ""\ntipo = "metabusca"\n'
                    'municipios = ["Guaraíta"]\ntermos_do_dia = ["chamamento ({municipios})", "cultura ({municipios})"]\nexige_prazo = true\n'
                    '[leitura]\npaginas_dos_achados = true\n[canivete]\nsubpaginas = false\n'
                    '[lexico]\ntermos = ["edital", "chamamento"]\ntermos_em = "titulo"\n')

    @staticmethod
    def pagina(numeros, resumo="Goiás"):
        return [Pista(titulo=f"Edital {i} de chamamento de Guaraíta", link=f"https://site{i}.exemplo/p", origem="x", resumo=resumo) for i in numeros]

    def dia(self, n):
        mundo = self

        class Busca:
            def __init__(self, *a, **k):
                pass

            def consultar(self, termos, limite=20):
                return list(mundo.pistas), list(mundo.relato)
        hoje = INICIO + timedelta(days=n)
        self.mp.setattr(M, "Metabusca", Busca)
        self.mp.setattr(M, "hoje_local", lambda: hoje)
        self.mp.setattr(M, "_agora", lambda: f"{hoje}T12:00:00+00:00")
        (self.tmp / "m.toml").write_text(self.cfg, encoding="utf-8")
        m = M.MotorCanal(self.tmp / "m.toml", dados=self.tmp / "d", ponte=self.tmp / "p")
        self.abertas = []

        def buscar(u, *a, **k):
            i = int(u.split("site")[1].split(".")[0])
            self.abertas.append(i)
            if i in self.fora:
                raise Indisponivel(self.fora[i])
            return Resposta(u, (f"<html><body><h1>Edital de chamamento de Guaraíta, Goiás</h1><p>Organizações da sociedade civil. "
                                f"{self.textos.get(i, ENCERRADA)}. {'texto ' * 60}</p></body></html>").encode())
        m.escada.buscar = buscar
        achados = [int(a.link_divulgacao.split("site")[1].split(".")[0]) for a in m.buscar(None)]
        return achados, m


@pytest.fixture()
def mundo(tmp_path, monkeypatch):
    return Mundo(tmp_path, monkeypatch)


# ------------------------------------------ 1. as vagas do dia
def test_as_paginas_recusadas_do_topo_nao_ocupam_as_vagas_para_sempre(mundo):
    mundo.textos[7] = ABERTA
    assert mundo.dia(0)[0] == [] and mundo.abertas == [0, 1, 2, 3, 4, 5]
    assert mundo.dia(1)[0] == [7] and mundo.abertas[:4] == [6, 7, 8, 9] and len(mundo.abertas) == M.PAGINAS_POR_GRUPO


def test_a_pagina_recusada_volta_na_vez_dela_e_a_edicao_nova_e_lida(mundo):
    """A lembrança é só a ordem: a mesma página pode abrir outra edição, e nenhuma fica recusada."""
    mundo.dia(0), mundo.dia(1)
    mundo.textos[3] = ABERTA
    assert 3 in mundo.dia(2)[0] + mundo.dia(3)[0]


def test_com_poucas_paginas_todas_sao_lidas_todo_dia(mundo):
    mundo.pistas = mundo.pagina(range(4))
    for n in range(3):
        mundo.dia(n)
        assert sorted(mundo.abertas) == [0, 1, 2, 3]


def test_a_pagina_lida_que_passa_a_mostrar_prazo_aberto_na_busca_vem_primeiro(mundo):
    mundo.pistas = mundo.pagina(range(20))
    mundo.dia(0)
    mundo.textos[2] = ABERTA
    mundo.pistas = mundo.pagina([2], f"Goiás. {ABERTA}") + mundo.pagina([0, 1, *range(3, 20)])
    assert mundo.dia(1)[0] == [2] and mundo.abertas[0] == 2


@pytest.mark.parametrize("motivo", ["status 404: a página não existe", "status 503"])
def test_a_pagina_que_nao_abriu_nao_prende_a_vaga_e_nao_fica_recusada(mundo, motivo):
    mundo.fora = {i: motivo for i in range(6)}
    mundo.textos[7] = mundo.textos[2] = ABERTA
    mundo.dia(0)
    assert 7 in mundo.dia(1)[0]
    mundo.fora = {}
    assert 2 in mundo.dia(2)[0] + mundo.dia(3)[0]


def test_em_vinte_paginas_por_pergunta_nenhuma_fica_sem_ser_aberta(mundo):
    vistas = set()
    for n in range(12):                                             # as perguntas em rodízio trazem páginas diferentes
        mundo.pistas = mundo.pagina(range(20) if n % 2 else range(20, 40))
        mundo.dia(n)
        assert len(mundo.abertas) <= M.PAGINAS_POR_GRUPO
        vistas |= set(mundo.abertas)
    assert vistas == set(range(40))


def test_a_lembranca_da_vez_caduca_e_nao_guarda_conteudo(mundo):
    _, m = mundo.dia(0)
    guardado = m.estado.assinatura("olhadas · grupo 0")
    assert len(json.loads(guardado)) == 6 and "exemplo" not in guardado and "Guara" not in guardado
    mundo.pistas = mundo.pagina([30])
    _, m = mundo.dia(40)
    assert len(json.loads(m.estado.assinatura("olhadas · grupo 0"))) == 1


# ------------------------------------------ 2. quem respondeu
@pytest.mark.parametrize("relato", [
    ["searxng: falhou (X: y); descansa 1 min", "ddgs-yahoo: falhou (x)", "ddgs-auto: descansando", "marginalia: 0 pista(s), 0 nova(s)"],
    ["searxng: 0 pista(s), 0 nova(s); sem resposta de google too many requests, duckduckgo CAPTCHA", "ddgs-yahoo: falhou (x)", "marginalia: falhou (x)"],
    ["searxng: serviço próprio não configurado", "ddgs-auto: descansando", "marginalia: 12 pista(s), 12 nova(s)"],
    ["searxng: falhou (x)", "ddgs-brave: 0 pista(s), 0 nova(s); 9 sem endereço (ex.: /a)"],
    ["searxng: pendente, tenta na próxima", "ddgs-yahoo: falhou (Erro: 3 pistas 0 pista(s))"]])
def test_a_busca_que_nenhum_buscador_geral_respondeu_fica_em_erro(mundo, relato):
    mundo.pistas, mundo.relato = [], relato
    _, m = mundo.dia(0)
    assert m.estado._fonte("grupo 0")["situacao"] == "erro" and not m._lida_hoje("grupo 0")


@pytest.mark.parametrize("relato", [
    ["searxng: 0 pista(s), 0 nova(s)"], ["searxng: falhou (x)", "ddgs-yahoo: 0 pista(s), 0 nova(s)"],
    ["searxng: 7 pista(s), 7 nova(s); sem resposta de brave too many requests"],
    ["searxng: 0 pista(s), 0 nova(s); sem resposta de brave timeout", "ddgs-duckduckgo: 4 pista(s), 0 nova(s)"]])
def test_o_zero_de_um_buscador_geral_sem_ressalva_conta_como_lida(mundo, relato):
    mundo.pistas, mundo.relato = [], relato
    _, m = mundo.dia(0)
    assert m.estado._fonte("grupo 0")["situacao"].startswith("vazia")


def test_a_pagina_boa_que_so_o_marginalia_trouxe_nao_se_perde(mundo):
    mundo.pistas, mundo.relato = mundo.pagina([7]), ["searxng: falhou (x)", "marginalia: 1 pista(s), 1 nova(s)"]
    mundo.textos[7] = ABERTA
    assert mundo.dia(0)[0] == [7]


# ------------------------------------------ 3. a relação dos 246
def test_a_falha_de_hoje_nao_apaga_a_leitura_boa_de_ontem(tmp_path):
    f = next(x for x in relacao() if x["municipio"] == "Maurilândia")["fontes"]
    estado, hoje = EstadoMotor(tmp_path / "cerebro.db", f[0]["motor"]), date(2027, 3, 10)

    def maurilandia(dia):
        with sqlite3.connect(tmp_path / "cerebro.db") as con:
            return next(x for x in relacao(cerebro=con, hoje=dia) if x["municipio"] == "Maurilândia")
    for x in f:
        estado.leitura(x["nome"], "2027-03-09T12:00:00+00:00")
        for dia in (10, 11):                                        # a segunda falha seguida também não apaga
            estado.leitura(x["nome"], f"2027-03-{dia}T12:00:00+00:00", erro="tempo esgotado")
    x = maurilandia(hoje)
    assert x["respondeu"] is True and x["ultima"] == "2027-03-09" and "a última tentativa falhou: tempo esgotado" in x["motivo"]
    x = maurilandia(hoje + timedelta(days=10))
    assert x["respondeu"] is False and "não respondeu: tempo esgotado" in x["motivo"]
    for y in f:
        estado.leitura(y["nome"], "2027-03-20T12:00:00+00:00")
    x = maurilandia(hoje + timedelta(days=10))
    assert x["ultima"] == "2027-03-20" and not x["motivo"]


def test_a_pagina_que_a_fila_leu_hoje_nao_e_pedida_de_novo_pela_busca(mundo):
    """R49: a página fora do ar ontem era pedida duas vezes no dia em que voltava: pela fila das que não abriram e pela busca."""
    mundo.pistas = mundo.pagina(range(4))
    mundo.fora = {1: "status 503"}
    mundo.dia(0)
    mundo.fora = {}
    for n in (1, 2):
        mundo.dia(n)
        assert mundo.abertas.count(1) == 1, n
