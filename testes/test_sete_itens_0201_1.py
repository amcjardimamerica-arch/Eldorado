"""02/01/2027 (parecer dos motores, seção 6, item 1): a virada do ano nas listas que levam o ano depois do «?».

Em 01/01/2027 sete fontes pediram só a lista de 2027, ainda vazia, e a edição de 31/12 do Diário Oficial de Goiânia não foi lida. Em janeiro
a leitura pede a lista do ano novo E a do ano anterior, mesmo quando a nova responde (vazia ou com poucos itens); nos outros meses, só a do ano."""
import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

import eldorado.motores.canal.motor as mm
from eldorado.motores.acesso.escada import Indisponivel

CONFIG = Path("eldorado/motores/canal/config")
DO_ANO = {("do-goiania", "Diário Oficial de Goiânia — lista oficial"): 1, ("alego-pl", "ALEGO — proposições do ano"): 1,
          ("camara-goiania-pl", "SUAP da Câmara"): 1, ("congresso-nacional", "Senado — matérias do ano"): 4}
LISTA = "https://www.goiania.go.gov.br/shtml//portal/casacivil/lista_diarios.asp?ano="
PDF = "https://www.goiania.go.gov.br/Download/legislacao/diariooficial/{a}/do_{a}{d}.pdf"
ENCHE = "\nTexto do ato, com o objeto, as condições de participação, os documentos pedidos e o endereço da secretaria responsável.\n"


def _motor(mid, tmp_path, monkeypatch, hoje, respostas):
    """O motor com a configuração de verdade e um site de mentira: endereço → o texto da resposta (ou o erro)."""
    monkeypatch.setattr(mm, "hoje_local", lambda: hoje)
    m = mm.MotorCanal(CONFIG / f"{mid}.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    pedidos = []

    def buscar(url, *_a, **_k):
        pedidos.append(url)
        r = respostas(url)
        if isinstance(r, Exception):
            raise r
        return SimpleNamespace(conteudo=r.encode(), url=url)
    monkeypatch.setattr(m.escada, "buscar", buscar)
    # as edições de mentira são HTML com nome de PDF: o que se testa é quais endereços a leitura pede
    from eldorado.motores.leitura import leitores
    monkeypatch.setattr(leitores, "padrao", lambda *_a, **_k: SimpleNamespace(
        ler=lambda conteudo, _url: SimpleNamespace(texto=conteudo.decode().replace("<p>", "\n").replace("</p>", "\n"))))
    return m, pedidos


def _lista(*datas):
    return "<html><body>" + "".join(f'<a href="{PDF.format(a=x[:4], d=x[4:])}">Edição {x}</a>' for x in datas) + "</body></html>"


def _goiania(novo):
    """A lista de 2027 (novo), a de 2026 com a edição de 31/12 e, em cada edição, um ato."""
    def respostas(url):
        if url == LISTA + "2027":
            return novo
        if url == LISTA + "2026":
            return _lista("20261231", "20261230", "20261229", "20261223")
        return f"<html><body><p>EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2026</p><p>{ENCHE} {url}</p></body></html>"
    return respostas


def _ler(m, comeco):
    return m._descobrir(next(f for f in m.cfg.fonte if f.nome.startswith(comeco)))


# ---------------------------------------------------------------- o endereço
def test_em_janeiro_o_ano_depois_do_interrogacao_pede_os_dois_anos():
    e = mm.modelos_da_virada
    for modelo in ("https://x.br/l.asp?ano={hoje:%Y}", "https://x.br/l?a=1&ano={hoje:%Y}&b={pagina}"):
        antigo = modelo.replace("{hoje:%Y}", "2026")
        for dia in (date(2027, 1, 1), date(2027, 1, 31)):
            assert e(modelo, dia) == [modelo, antigo], dia
        for dia in (date(2026, 12, 31), date(2027, 2, 1), date(2027, 7, 1)):
            assert e(modelo, dia) == [modelo], dia
    # com o mês ou o dia no endereço, a troca só do ano pediria outra época; sem ano na consulta, nada muda
    for modelo in ("https://x.br/l?mes={hoje:%m}&ano={hoje:%Y}", "https://x.br/l?de={hoje-1:%Y-%m-%d}", "https://x.br/editais/{hoje:%Y}", "https://x.br/l"):
        assert e(modelo, date(2027, 1, 1)) == [modelo]


@pytest.mark.parametrize(("mid", "comeco"), list(DO_ANO))
def test_as_sete_fontes_pedem_os_dois_anos_em_janeiro(mid, comeco, tmp_path, monkeypatch):
    vazio = "[]" if mid == "congresso-nacional" else "<html><body></body></html>"
    for hoje, anos in ((date(2027, 1, 2), {"2027", "2026"}), (date(2027, 2, 1), {"2027"}), (date(2026, 12, 31), {"2026"})):
        with monkeypatch.context() as troca:
            m, pedidos = _motor(mid, tmp_path, troca, hoje, lambda _u: vazio)
            fontes = [f for f in m.cfg.fonte if f.nome.startswith(comeco)]
            assert len(fontes) == DO_ANO[(mid, comeco)]
            for f in fontes:
                pedidos.clear()
                m._descobrir(f)
                assert sorted(pedidos) == sorted(f.url.replace("{hoje:%Y}", a) for a in anos), (f.nome, hoje)


def test_toda_fonte_com_o_ano_na_consulta_e_de_um_tipo_que_le_os_dois_anos():
    """A fonte nova com «?ano=» de outro tipo cairia no mesmo buraco da virada."""
    import tomllib
    achadas = 0
    for arq in CONFIG.glob("*.toml"):
        for f in tomllib.loads(arq.read_text(encoding="utf-8")).get("fonte", []):
            if len(mm.modelos_da_virada(f["url"], date(2027, 1, 1))) > 1:
                achadas += 1
                assert f.get("tipo") in ("cadeia", "api"), (arq.name, f["nome"])
    assert achadas >= 7


# ---------------------------------------------------------------- a leitura
@pytest.mark.parametrize("novo", ["<html><body></body></html>", _lista("20270104"), Indisponivel("status 404: a página não existe")])
def test_a_edicao_de_31_de_dezembro_de_goiania_e_lida_em_janeiro(novo, tmp_path, monkeypatch):
    """Com a lista de 2027 vazia, com uma edição só ou ainda inexistente."""
    m, pedidos = _motor("do-goiania", tmp_path, monkeypatch, date(2027, 1, 5), _goiania(novo))
    links = [p.link.split("#")[0] for p in _ler(m, "Diário Oficial de Goiânia — lista")]
    assert PDF.format(a="2026", d="1231") in links
    assert (PDF.format(a="2027", d="0104") in links) == ("20270104" in str(novo))
    assert PDF.format(a="2026", d="1223") not in pedidos                                   # o limite de três edições vale por lista


def test_fora_de_janeiro_a_lista_do_ano_anterior_nao_e_pedida(tmp_path, monkeypatch):
    m, pedidos = _motor("do-goiania", tmp_path, monkeypatch, date(2027, 2, 1), _goiania(_lista("20270129")))
    assert _ler(m, "Diário Oficial de Goiânia — lista")
    assert pedidos == [LISTA + "2027", PDF.format(a="2027", d="0129")]


def test_o_edital_novo_de_janeiro_aparece_mesmo_com_a_lista_antiga_parada(tmp_path, monkeypatch):
    """A lista do ano anterior não muda mais: ela não pode fazer a fonte parecer «sem mudança» quando a do ano novo ganha um item."""
    atual = {"novo": "<html><body></body></html>"}
    m, _ = _motor("do-goiania", tmp_path, monkeypatch, date(2027, 1, 4), lambda u: _goiania(atual["novo"])(u))
    assert _ler(m, "Diário Oficial de Goiânia — lista")
    assert _ler(m, "Diário Oficial de Goiânia — lista") is None                            # nada mudou
    atual["novo"] = _lista("20270104")
    assert any("do_20270104" in p.link for p in _ler(m, "Diário Oficial de Goiânia — lista"))


def test_a_consulta_em_api_paginada_tambem_le_os_dois_anos(tmp_path, monkeypatch):
    (tmp_path / "m-api.toml").write_text(
        '[motor]\nid = "m-api"\nnome = "Motor"\ncategoria = "Portais"\nfinalidade = "teste"\n[[fonte]]\nnome = "Consulta"\ntipo = "api"\n'
        'url = "https://x.org/api?ano={hoje:%Y}&pagina={pagina}"\ncaminhos = { itens = "itens", titulo = "t", link = "l" }\npaginacao = { maximo = 5 }\n',
        encoding="utf-8")
    monkeypatch.setattr(mm, "hoje_local", lambda: date(2027, 1, 2))
    m = mm.MotorCanal(tmp_path / "m-api.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    pedidos = []

    def buscar(url, *_a, **_k):
        pedidos.append(url.split("?")[1])
        itens = [{"t": "Edital 9/2026", "l": "https://x.org/9"}] if url.endswith("ano=2026&pagina=1") else []
        return SimpleNamespace(conteudo=json.dumps({"itens": itens}).encode(), url=url)
    monkeypatch.setattr(m.escada, "buscar", buscar)
    assert [p.link for p in m._descobrir(m.cfg.fonte[0])] == ["https://x.org/9"]
    assert pedidos == ["ano=2027&pagina=1", "ano=2026&pagina=1", "ano=2026&pagina=2"]
