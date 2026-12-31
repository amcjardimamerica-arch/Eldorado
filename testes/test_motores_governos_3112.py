"""31/12/2026 — os motores de governo (prefeituras, Goiânia, Estado, Alego, Câmara, Congresso, Governo Federal, Transferegov e Mapas
Culturais) corrigidos pelo parecer de cada um e pelos vereditos do Claude no Chrome. Nada aqui usa a rede."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from eldorado.motores.acesso.escada import Escada, Resposta
from eldorado.motores.canal import motor as M
from eldorado.motores.canal.motor import MotorCanal
from eldorado.motores.descoberta.pistas import Pista

CONFIG = Path(M.__file__).parent / "config"
BASE = '''
[motor]
id = "prova"
nome = "Prova"
categoria = "Prova"
finalidade = "prova"
%s
[acesso]
intervalo_s = 0
tentativas = 1
[lexico]
termos = ["edital"]
[canivete]
ligado = false
subpaginas = false
%s
'''


class Degrau:
    nome, pesado = "api", False

    def __init__(self, paginas):
        self.paginas, self.pedidos = paginas, []

    def buscar(self, url: str, _tempo: float = 0):
        self.pedidos.append(url)
        corpo, tipo = next((v for k, v in self.paginas.items() if k in url), (b"", "text/html"))
        return Resposta(url, 200 if corpo else 404, corpo, tipo)


def motor(tmp_path, fontes: str, paginas: dict, topo: str = "") -> tuple[MotorCanal, Degrau]:
    (tmp_path / "m.toml").write_text(BASE % (topo, fontes), encoding="utf-8")
    m = MotorCanal(tmp_path / "m.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    d = Degrau(paginas)
    m.escada = Escada([d], intervalo_padrao=0, tentativas=1)
    return m, d


def producao(tmp_path, nome: str) -> MotorCanal:
    return MotorCanal(CONFIG / f"{nome}.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")


def fonte(m: MotorCanal, comeco: str):
    return next(f for f in m.cfg.fonte if f.nome.startswith(comeco))


def pagina(titulo: str = "", link: str = "/x") -> tuple[bytes, str]:
    a = f'<a href="{link}">{titulo}</a>' if titulo else ""
    return f"<!doctype html><html><body><main><h1>Página</h1><p>{'Texto comum da página. ' * 40}</p>{a}</main></body></html>".encode(), "text/html"


@pytest.fixture
def relogio(monkeypatch):
    class R:
        dia = date(2026, 12, 30)
    monkeypatch.setattr(M, "hoje_local", lambda: R.dia)
    monkeypatch.setattr(M, "_agora", lambda: f"{R.dia.isoformat()}T12:00:00+00:00")
    return R


# ---------------------------------------------------------------- a ordem das fontes
def ordem_de(tmp_path, leituras: dict[str, list[dict]]) -> list[str]:
    m, _ = motor(tmp_path, "".join(f'[[fonte]]\nnome = "{n}"\nurl = "https://{n}.exemplo.gov.br/"\n' for n in leituras), {})
    for nome, lidas in leituras.items():
        for x in lidas:
            m.estado.leitura(nome, **x)
    ordem = []
    m._descobrir = lambda f: ordem.append(f.nome) or None
    list(m.buscar(None))
    return ordem


ONTEM, HOJE = "2026-12-29T12:00:00+00:00", "2026-12-30T09:00:00+00:00"


def test_a_fonte_que_ja_rendeu_abre_o_dia(tmp_path, relogio):
    # a que rendeu foi a última lida ontem: pela ordem antiga, seria a última hoje
    assert ordem_de(tmp_path, {"a": [{"em": "2026-12-29T10:00:00+00:00"}], "b": [{"em": "2026-12-29T11:00:00+00:00"}],
                               "rende": [{"em": ONTEM, "achados": 2}]}) == ["rende", "a", "b"]


def test_a_atrasada_passa_na_frente_da_que_rendeu(tmp_path, relogio):
    assert ordem_de(tmp_path, {"rende": [{"em": ONTEM, "achados": 2}], "atrasada": [{"em": "2026-12-28T12:00:00+00:00"}], "nova": []}) == \
        ["nova", "atrasada", "rende"]                                    # nenhuma deixa de ser lida (R49)


def test_a_que_rendeu_e_falhou_hoje_volta_a_ordem_comum(tmp_path, relogio):
    assert ordem_de(tmp_path, {"a": [{"em": ONTEM}], "rende": [{"em": ONTEM, "achados": 2}, {"em": HOJE, "erro": "não abriu"}]}) == ["a", "rende"]


# ---------------------------------------------------------------- a resposta vazia não é defeito
WP = '[[fonte]]\nnome = "wp"\nurl = "https://cidade.go.gov.br/wp-json/wp/v2/posts?x=1"\ntipo = "wordpress"\ntermos = "chamamento"\n'


def test_a_busca_do_wordpress_vazia_nao_e_suspeita(tmp_path, relogio):
    m, _ = motor(tmp_path, WP, {"wp-json": (b"[]", "application/json")})
    list(m.buscar(None))
    assert m.estado._fonte("wp")["situacao"].startswith("vazia: a consulta respondeu")


def test_a_api_de_lista_vazia_nao_e_suspeita_e_a_de_caminho_errado_continua_a_vista(tmp_path, relogio):
    api = '[[fonte]]\nnome = "%s"\nurl = "https://%s.leg.br/v2"\ntipo = "api"\ncaminhos = { itens = "%s", titulo = "t", link = "l" }\n'
    m, _ = motor(tmp_path, api % ("errada", "errada", "itens") + api % ("vazia", "vazia", "dados"), {"/v2": (b'{"dados": []}', "application/json")})
    list(m.buscar(None))
    assert m.estado._fonte("errada")["situacao"].startswith("suspeita")     # a resposta não trouxe a lista: o caminho dos itens está errado
    assert m.estado._fonte("vazia")["situacao"].startswith("vazia: a consulta respondeu")


def test_o_que_o_filtro_da_fonte_tirou_nao_e_pagina_vazia(tmp_path, relogio):
    api = ('[[fonte]]\nnome = "mapa"\nurl = "https://mapa.gov.br/v2"\ntipo = "api"\nfiltro = { orgao = "prefeitura" }\n'
           'caminhos = { itens = "@", titulo = "t", link = "l", orgao = "o" }\n')
    m, _ = motor(tmp_path, api, {"/v2": (json.dumps([{"t": "Edital", "l": "https://mapa.gov.br/1", "o": "Pessoa física"}]).encode(), "application/json")})
    list(m.buscar(None))
    assert m.estado._fonte("mapa")["situacao"] == "lida, sem item novo do tema"


# ---------------------------------------------------------------- o motor que acompanha abre livro só para o edital
def test_o_alvo_do_legislativo_abre_livro_so_para_o_titulo_de_edital(tmp_path, relogio):
    m = producao(tmp_path, "camara-goiania-pl")
    assert all(a.cria_livro_se for a in m.cfg.alvo)
    m.cfg.fonte, m.cfg.alvo, m.cfg.canivete.ligado, m.cfg.canivete.subpaginas = [], m.cfg.alvo[:1], False, False
    m.cfg.leitura.paginas_dos_achados = m.cfg.leitura.seguir_oficial = False
    casa = (b"<html><body><main>" + b"<p>texto</p>" * 60
            + '<a href="/noticias/edital">Vereadora abre 4º edital participativo de emendas parlamentares para projetos em Goiânia</a>'
              '<a href="/noticias/lei">Câmara aprova utilidade pública de associação de moradores do setor</a></main></body></html>'.encode(), "text/html")
    m.escada = Escada([Degrau({"goiania.go.leg.br": casa})], intervalo_padrao=0, tentativas=1)
    achados = {a.titulo.split()[0]: a for a in m.buscar(None)}
    assert "sem_livro" not in achados["Vereadora"].dados                 # o edital participativo de emendas é oportunidade
    assert achados["Câmara"].dados["sem_livro"].startswith("só acompanhamento")   # o projeto de lei continua sem livro (R70)


# ---------------------------------------------------------------- o SUAP da Câmara
@pytest.mark.parametrize("texto", [
    "Processo 00000.001234.2026-11\nAssunto: Projeto de Lei nº 574/2026 - Declara de utilidade pública a associação\nTipo: PL\nData de criação: 05/11/2026",
    "Processo: 00000.001234.2026-11\nInteressado: Gabinete\nSetor atual: Protocolo Geral da Câmara Municipal, sala das comissões permanentes\n"
    "Assunto: Projeto de Lei n.º 574/2026 - Declara de utilidade pública a associação\nInteressados: Gabinete\nData de criação: 05/11/2026"])
def test_o_projeto_de_utilidade_publica_e_lido_nas_duas_formas(tmp_path, texto):
    import re
    elo = fonte(producao(tmp_path, "camara-goiania-pl"), "SUAP da Câmara").cadeia[0]
    outro = "\nProcesso 00000.009999.2026-22\nAssunto: Requerimento de informação\nData de criação: 06/11/2026"
    achou = [x.groupdict() for x in re.finditer(elo.itens, texto + outro)]
    assert [(x["processo"], x["data"]) for x in achou] == [("00000.001234.2026-11", "05/11/2026")]
    assert achou[0]["titulo"].startswith("Projeto de Lei n") and "utilidade pública" in achou[0]["titulo"]


# ---------------------------------------------------------------- os endereços e os formatos das fontes
def test_a_fonte_de_rio_verde_le_a_pagina_das_parcerias(tmp_path):
    m = producao(tmp_path, "prefeituras-50-go")
    urls = [f.url for f in m.cfg.fonte]
    assert "https://www.rioverde.go.gov.br/parcerias-com-oscs/" in urls
    assert "https://www.rioverde.go.gov.br/wp-content/uploads/" not in urls      # a pasta dos arquivos não é página


def test_o_cultbr_e_lido_como_api_com_prazo_e_dono(tmp_path, relogio):
    m = producao(tmp_path, "plataforma-mapas-culturais")
    f = fonte(m, "CultBR Editais")
    lista = [{"name": "Edital de fomento a pontos de cultura", "singleUrl": "https://culteditais.cultura.gov.br/oportunidade/1", "shortDescription": "",
              "registrationFrom": {"date": "2026-12-01"}, "registrationTo": {"date": "2027-02-01"}, "owner": {"name": "Ministério da Cultura"}},
             {"name": "Teste de edital", "singleUrl": "https://culteditais.cultura.gov.br/oportunidade/2", "shortDescription": "",
              "registrationFrom": {"date": "2026-12-01"}, "registrationTo": {"date": "2027-02-01"}, "owner": {"name": "Pessoa de teste"}}]
    d = Degrau({"culteditais": (json.dumps(lista).encode(), "application/json")})
    m.escada = Escada([d], intervalo_padrao=0, tentativas=1)
    pistas = m._descobrir(f)
    assert [p.link[-1] for p in pistas] == ["1"] and pistas[0].extra["fim"] == "2027-02-01"
    assert "GTE(2026-12-30)" in d.pedidos[0]


# ---------------------------------------------------------------- os vetos aprendidos com os vereditos, e o que não pode sair
PASSA, BARRA = True, False
CASOS = [
    ("prefeituras-50-go", None, BARRA, "edital de chamamento para aquisicao de lotes no distrito industrial"),
    ("prefeituras-50-go", None, BARRA, "secretaria de educacao lanca edital para eleicao de diretores ao cacs fundeb"),
    ("prefeituras-50-go", None, BARRA, "prefeitura publica edital para selecao de expositores da praca de alimentacao do natal"),
    ("prefeituras-50-go", None, BARRA, "Edital de chamamento público nº 001/2026 – (BOLSA TRANSPORTE)"),
    ("prefeituras-50-go", None, BARRA, "prefeitura divulga edital de leilao publico no 002 2026"),
    ("prefeituras-50-go", None, PASSA, "TERMO DE FOMENTO Nº 002/2026 - Prefeitura de Catalão"),
    ("prefeituras-50-go", None, PASSA, "edital de chamamento publico 06 2026"),
    ("prefeituras-50-go", None, PASSA, "Chamamento público para oferta do serviço de convivência por organização da sociedade civil"),
    ("prefeituras-50-go", None, PASSA, "cmdca publica edital de chamamento publico para custeio de projetos voltados a criancas"),
    ("prefeitura-goiania", None, BARRA, "Prefeitura publica Chamamento Público para seleção de influenciadores digitais"),
    ("prefeitura-goiania", "busca aberta", BARRA, "TERMO DE FOMENTO Nº 019/20"),
    ("prefeitura-goiania", "busca aberta", PASSA, "Edital de chamamento público para termo de fomento 2026"),
    ("estaduais-go-gov", None, BARRA, "Economia conquista três selos Diamante e um Ouro em premiação de compliance público"),
    ("estaduais-go-gov", None, BARRA, "Áudio do Edital de Música"),
    ("estaduais-go-gov", None, BARRA, "EDITAL NATAL DO BEM 2026 – CATEGORIA Categoria B.2 – Apresentações DANÇA"),
    ("estaduais-go-gov", None, BARRA, "Goiás prorroga benefícios fiscais por mais dois anos"),
    ("estaduais-go-gov", None, PASSA, "EDITAL DE CHAMADA PÚBLICA Nº 003/2026 ATER PARA MULHERES QUE TRANSFORMAM E CONQUISTAM AUTONOMIAS"),
    ("estaduais-go-gov", None, PASSA, "Prêmio Goiás Sustentável tem inscrições prorrogadas"),
    ("estaduais-go-gov", None, PASSA, "Secult prorroga inscrições da Goiânia Mostra Curtas"),
    ("estaduais-go-gov", None, PASSA, "Edital de Artes Visuais: ocupação de espaços e exposições"),
    ("governo-federal", None, BARRA, "Retificação do Edital nº 1/2026 (Eleição do Conanda)"),
    ("governo-federal", "Anater — chamadas públicas\"", BARRA, "Prorrogação de Prazo Recursal"),
    ("governo-federal", None, PASSA, "Aviso de prorrogação do edital"),
    ("governo-federal", None, PASSA, "Edital de Chamamento Público CONANDA/SNDCA nº 01/2026"),
    ("alego-pl", None, BARRA, "historico do cargo superintendente de gestao de emendas parlamentares"),
    ("alego-pl", None, PASSA, "serint abre ultima janela para alteracoes nas emendas parlamentares impositivas de 2026"),
    ("camara-goiania-pl", None, BARRA, "sms lanca chamamento publico para contratacao de medicos"),
    ("camara-goiania-pl", None, PASSA, "Vereadora abre 4º edital participativo de emendas parlamentares para projetos em Goiânia"),
    ("congresso-nacional", None, PASSA, "Matérias Novas/Relatórios Entregues e prazo de emendas"),
    ("plataforma-mapas-culturais", None, BARRA, "Cadastro Nacional de Pontos e Pontões de Cultura"),
    ("plataforma-mapas-culturais", None, PASSA, "Edital Cultura Viva: fomento a pontos de cultura"),
]


@pytest.fixture(scope="module")
def motores(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("cfg")
    return {n: producao(pasta, n) for n in {*(c[0] for c in CASOS), "site-transferegov"}}


@pytest.mark.parametrize("nome,da_fonte,passa,titulo", CASOS)
def test_os_descartes_repetidos_nao_entram_e_os_bons_continuam(motores, nome, da_fonte, passa, titulo):
    m = motores[nome]
    m._lexico_fonte = fonte(m, da_fonte.rstrip('"')).lexico if da_fonte else None
    assert m._passa_lexico(titulo, "", "https://www.exemplo.go.gov.br/pagina/") is passa


@pytest.mark.parametrize("nome,da_fonte,passa,titulo", [
    ("congresso-nacional", "Senado — notícias (RSS)", BARRA, "Vai à sanção prazo maior de proteção a novas variedades de plantas"),
    ("congresso-nacional", "Senado — notícias (RSS)", BARRA, "PEC do Fundo Constitucional do DF está na pauta do Plenário"),
    ("congresso-nacional", "Senado — notícias (RSS)", PASSA, "Eduardo apresenta regras para emendas à LDO"),
    ("congresso-nacional", "Senado — notícias (RSS)", PASSA, "Projeto muda parcerias com organizações da sociedade civil"),
    ("site-transferegov", "Transferegov — download", BARRA, "Mandatária da União"),
    ("site-transferegov", "Transferegov — download", PASSA, "Edital de chamamento público para organizações da sociedade civil"),
])
def test_o_filtro_da_fonte_separa_a_noticia_do_dia_e_o_menu(motores, nome, da_fonte, passa, titulo):
    m = motores[nome]
    m._descobrir_bruto = lambda f: [Pista(titulo, "https://www.exemplo.gov.br/1", "prova")]
    assert bool(m._descobrir(fonte(m, da_fonte))) is passa


def test_o_botao_de_filtro_do_mapa_nao_e_edital(motores):
    m = motores["plataforma-mapas-culturais"]
    m._lexico_fonte = None
    assert not m._passa_lexico("Edital", "", "https://mapassaas.cultura.gov.br/busca/##(opportunity:(types:!(9)))")
    assert m._passa_lexico("Edital", "", "https://mapassaas.cultura.gov.br/oportunidade/9")


def test_a_noticia_do_gabinete_nao_e_ato_da_alego(motores):
    m = motores["alego-pl"]
    m._lexico_fonte = None
    titulo = "Deputado entrega título a associações de bairro"
    assert m._motivo_entrada(Pista(titulo, "https://portal.al.go.leg.br/noticias-dos-gabinetes/1", "prova")) == "léxico"
    assert m._motivo_entrada(Pista(titulo, "https://portal.al.go.leg.br/noticias/1", "prova")) is None
