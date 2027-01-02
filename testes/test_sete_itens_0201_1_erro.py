"""02/01/2027 (revisão do item 1 do parecer dos motores): a lista do ano novo fora do ar, com a do ano anterior respondendo.

O que a lista antiga traz é entregue, mas a fonte fica em erro e é tentada de novo no mesmo dia: antes, passava janeiro inteiro como «lida» ou
«sem mudança», sem ninguém saber que a lista que importa não abria."""
import json
from datetime import date
from types import SimpleNamespace

import pytest
from test_sete_itens_0201_1 import LISTA, PDF, _goiania, _lista, _motor

import eldorado.motores.canal.motor as mm
from eldorado.motores.acesso.escada import Bloqueado, Indisponivel

FORA = Bloqueado("nenhum degrau conseguiu (status 503)")
VAZIA = "<html><body></body></html>"


@pytest.fixture
def goiania(tmp_path, monkeypatch):
    """Um acionamento inteiro do motor de Goiânia, só com a lista oficial: os achados, os pedidos, a situação da fonte e o motor."""
    def rodar(dia, novo):
        with monkeypatch.context() as troca:
            troca.setattr(mm, "_agora", lambda: f"{dia.isoformat()}T12:00:00+00:00")
            m, pedidos = _motor("do-goiania", tmp_path, troca, dia, _goiania(novo))
            m.cfg.fonte[:] = [f for f in m.cfg.fonte if f.nome.startswith("Diário Oficial de Goiânia — lista")]
            m.cfg.alvo[:] = []
            m.cfg.canivete.subpaginas = False
            achados = [a.link_divulgacao for a in m.buscar(None)]
            return achados, list(pedidos), m.estado._fonte(m.cfg.fonte[0].nome), m
    return rodar


def test_a_lista_do_ano_novo_fora_do_ar_deixa_a_fonte_em_erro_todo_dia(goiania):
    for dia in (5, 6, 7):
        achados, _p, f, m = goiania(date(2027, 1, dia), FORA)
        assert bool(achados) == (dia == 5)                                                 # o que a lista de 2026 traz é entregue, uma vez só
        assert f["situacao"] == "erro" and "a lista do ano novo não abriu" in f["ultimo_erro"] and "503" in f["ultimo_erro"]
        assert "sem mudança" not in " ".join(m.relatorio)


def test_a_nova_tentativa_do_dia_pede_so_a_lista_do_ano_novo(goiania):
    goiania(date(2027, 1, 5), FORA)
    for _ in range(3):
        achados, pedidos, f, _m = goiania(date(2027, 1, 5), FORA)
        assert not achados and pedidos == [LISTA + "2027"] and f["situacao"] == "erro"
    achados, pedidos, f, _m = goiania(date(2027, 1, 5), _lista("20270104"))                 # voltou no mesmo dia: o edital novo é entregue
    assert [a.split("#")[0] for a in achados] == [PDF.format(a="2027", d="0104")] and f["situacao"] != "erro"
    assert goiania(date(2027, 1, 5), _lista("20270104"))[1] == []                           # e a fonte não é lida de novo hoje (R49)
    assert not goiania(date(2027, 1, 6), _lista("20270104"))[0]


@pytest.mark.parametrize("novo", [VAZIA, Indisponivel("status 404: a página não existe"), _lista("20270104")])
def test_a_lista_vazia_ou_que_ainda_nao_existe_nao_e_erro(novo, goiania):
    assert goiania(date(2027, 1, 5), novo)[2]["situacao"] != "erro"
    assert goiania(date(2027, 1, 6), novo)[2]["situacao"] == "sem mudança"


def test_as_recusadas_da_lista_antiga_nao_sao_relidas_enquanto_a_nova_nao_abre(goiania, monkeypatch):
    vezes = []
    monkeypatch.setattr(mm.MotorCanal, "_achado", lambda _s, _f, pista, _n: vezes.append(pista.link))
    for dia in (5, 6, 7):
        goiania(date(2027, 1, dia), FORA)
    assert vezes and len(vezes) == len(set(vezes))


def test_a_consulta_em_api_com_o_ano_novo_fora_do_ar_tambem_fica_em_erro(tmp_path, monkeypatch):
    (tmp_path / "m-api.toml").write_text(
        '[motor]\nid = "m-api"\nnome = "Motor"\ncategoria = "Portais"\nfinalidade = "teste"\n[canivete]\nligado = false\nsubpaginas = false\n'
        '[[fonte]]\nnome = "Consulta"\ntipo = "api"\nurl = "https://x.org/api?ano={hoje:%Y}&tema={tema}"\nvalores = { tema = ["a", "b"] }\n'
        'caminhos = { itens = "itens", titulo = "t", link = "l" }\n', encoding="utf-8")
    monkeypatch.setattr(mm, "hoje_local", lambda: date(2027, 1, 5))
    monkeypatch.setattr(mm, "_agora", lambda: "2027-01-05T12:00:00+00:00")

    def rodar(fora):
        m = mm.MotorCanal(tmp_path / "m-api.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
        pedidos = []

        def buscar(url, *_a, **_k):
            pedidos.append(url.split("?")[1])
            if pedidos[-1] in fora:
                raise FORA
            itens = [{"t": "Edital de projetos", "l": "https://x.org/" + pedidos[-1]}]
            return SimpleNamespace(conteudo=json.dumps({"itens": itens}).encode(), url=url, degrau="1", copia_arquivada=False)
        monkeypatch.setattr(m.escada, "buscar", buscar)
        return len(list(m.buscar(None))), pedidos, m.estado._fonte("Consulta")["situacao"]
    novas = ["ano=2027&tema=a", "ano=2027&tema=b"]
    assert rodar(novas) == (2, [*novas, "ano=2026&tema=a", "ano=2026&tema=b"], "erro")
    assert rodar(novas) == (0, novas, "erro")
    achados, pedidos, situacao = rodar(novas[1:])                                          # uma das consultas de 2027 abriu: como nos outros meses
    assert (achados, pedidos) == (1, novas) and situacao != "erro"
