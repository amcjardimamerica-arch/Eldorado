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


API = '[[fonte]]\nnome = "dou"\nurl = "https://dou.exemplo.gov.br/v2?s={s}"\ntipo = "api"\nvalores = { s = ["um", "dois"] }\n' \
      'caminhos = { itens = "jsonArray[*]", titulo = "t", link = "l" }\n'


@pytest.mark.parametrize("um,dois,situacao", [
    (b'{"jsonArray": []}', b'{"jsonArray": []}', "vazia: a consulta respondeu"),
    (b'{"erro": "formato novo"}', b'{"erro": "formato novo"}', "suspeita: nenhum item"),
    (b'{"erro": "formato novo"}', b'{"jsonArray": []}', "suspeita: nenhum item"),      # a vazia não esconde a que mudou, em qualquer ordem
    (b'{"jsonArray": []}', b'{"erro": "formato novo"}', "suspeita: nenhum item"),
    (b'{"jsonArray": [{"t": "Edital", "endereco": "x"}]}', b'{"jsonArray": []}', "suspeita: nenhum item")])   # o campo do link mudou de nome
def test_a_api_que_mudou_de_formato_aparece_mesmo_depois_de_render(tmp_path, relogio, um, dois, situacao):
    m, _ = motor(tmp_path, API, {"s=um": (um, "application/json"), "s=dois": (dois, "application/json")})
    m.estado.leitura("dou", "2026-12-28T12:00:00+00:00", achados=12)          # já rendeu: não é prova de que hoje está boa
    list(m.buscar(None))
    assert m.estado._fonte("dou")["situacao"].startswith(situacao)


@pytest.mark.parametrize("corpo", [b'{"code": "erro"}', b'[{"titulo": "Edital", "endereco": "x"}]', b"<html>erro</html>"])
def test_o_wordpress_que_mudou_de_formato_nao_e_busca_vazia(tmp_path, relogio, corpo):
    m, _ = motor(tmp_path, WP, {"wp-json": (corpo, "application/json"), "cidade.go.gov.br/": (b"<html><body></body></html>", "text/html")})
    list(m.buscar(None))
    assert not str(m.estado._fonte("wp").get("situacao")).startswith("vazia")
    assert m.relatorio and not any("· vazia" in x for x in m.relatorio)            # e o motivo fica no relatório do motor


@pytest.mark.parametrize("corpo,situacao", [(b'{"atos": []}', "lida, sem publicação"), (b'{"publicacoes": []}', "suspeita: nenhum item")])
def test_a_cadeia_vazia_e_a_que_mudou_de_formato(tmp_path, relogio, corpo, situacao):
    cadeia = ('[[fonte]]\nnome = "diario"\nurl = "https://diario.exemplo.gov.br/v2"\ntipo = "cadeia"\npista = { titulo = "{t}", link = "{l}" }\n'
              '[[fonte.cadeia]]\nformato = "json"\nitens = "atos[*]"\ncampos = { t = "t", l = "l" }\n')
    m, _ = motor(tmp_path, cadeia, {"/v2": (corpo, "application/json")})
    m.estado.leitura("diario", "2026-12-28T12:00:00+00:00", achados=3)
    list(m.buscar(None))
    assert m.estado._fonte("diario")["situacao"].startswith(situacao)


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


@pytest.mark.parametrize("abre,titulo", [
    (True, "Vereadora abre 4º edital participativo de emendas parlamentares para projetos em Goiânia"),
    (True, "Câmara lança edital de chamamento público para organizações da sociedade civil"),
    (True, "Abertas as inscrições para o edital de emendas de 2027"),
    (True, "Edital de Chamamento Público nº 001/2027"), (True, "Aviso de Chamamento Público"),
    (True, "Câmara abre inscrições para entidades apresentarem projetos às emendas impositivas"),
    (True, "Vereadora abre inscrições para entidades sociais receberem emendas"),
    (True, "Edital participativo: entidades sociais podem inscrever projeto de cursos e oficinas"),
    (True, "Edital participativo para entidades: emendas impositivas financiam cursos e oficinas"),
    (True, "Vereador lança edital participativo para projeto de entidades sem fins lucrativos"),
    (False, "Vereador abre inscrições para o curso de emendas para entidades"),
    (False, "Projeto de lei abre edital participativo para entidades"),
    (False, "Câmara abre inscrições para oficina de emendas"),
    (False, "Vereadores aprovam projeto que exige chamamento público para uso de quiosques por entidades"),
    (False, "Projeto altera lei do chamamento público de organizações da sociedade civil"),
    (False, "Escola do Legislativo abre inscrições para curso de emendas e terceiro setor"),
    (False, "Audiência pública debate edital de chamamento público"),
    (False, "Agetul confirma inexigibilidade de chamamento público")])
def test_so_o_titulo_que_abre_edital_cria_livro_no_alvo_da_camara(tmp_path, abre, titulo):
    m = producao(tmp_path, "camara-goiania-pl")
    for a in m.cfg.alvo:
        f = M.CfgFonte(nome=a.nome, url=a.enderecos[0], cria_livro_se=a.cria_livro_se)
        assert m._abre_livro(f, titulo) is abre                          # R70: projeto de lei e curso só são acompanhados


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
    # a revisão dos filtros (a tarde de 31/12): o edital bom que cita o objeto continua entrando, e o ruído que motivou o veto não volta
    ("prefeituras-50-go", None, PASSA, "Chamamento Público nº 02/2027 – seleção de OSC para execução de oficinas do Serviço de Convivência e Fortalecimento de Vínculos"),
    ("prefeituras-50-go", None, PASSA, "Chamamento Público 03/2027: seleção de OSC para formação de conselheiros tutelares de Anápolis"),
    ("prefeituras-50-go", None, PASSA, "Edital FMDCA 2027: seleção de projetos e regras de prestação de contas"),
    ("prefeituras-50-go", None, PASSA, "Chamamento público para doação de áreas a entidades sem fins lucrativos"),
    ("prefeituras-50-go", None, PASSA, "Edital de fomento à cultura: Mascarados de Pirenópolis"),
    ("prefeituras-50-go", None, PASSA, "Chamamento Público nº 5/2027 para OSC que atue em programa de compra de alimentos e cozinha solidária"),
    ("prefeituras-50-go", None, PASSA, "Chamamento público de OSC para organizar a corrida de rua do aniversário da cidade"),
    ("prefeituras-50-go", None, PASSA, "Edital de chamamento de entidades: representação dos segmentos no conselho municipal"),
    ("prefeituras-50-go", None, PASSA, "Chamamento público seleciona entidade para concluir obras de creche comunitária"),
    ("prefeituras-50-go", None, BARRA, "chamamento publico para doacao de areas"),
    ("prefeituras-50-go", None, BARRA, "inscricoes abertas para as oficinas do servico de convivencia e fortalecimento de vinculo"),
    ("prefeituras-50-go", None, BARRA, "prazo para prestacao de contas da pnab se encerra em 30 de janeiro"),
    ("prefeituras-50-go", None, BARRA, "inscricoes abertas para mascarados nas cavalhadinhas e cavalhadas"),
    ("prefeituras-50-go", None, BARRA, "Prefeitura de Jataí abre chamada pública para compra de alimentos da agricultura familiar pelo PAA"),
    ("prefeituras-50-go", None, BARRA, "probem publica edital com 5 mil bolsas universitarias"),
    ("prefeituras-50-go", None, BARRA, "Abrir edital > EDITAL DE PRESTAÇÃO DE CONTAS DOS CANDIDATOS A CONSELHEIROS TUTELARES PARA QUADRIÊNIO 2024/2028"),
    ("prefeituras-50-go", None, BARRA, "edital de abertura para inscricao de representacao dos segmentos que compoe o conselho municipal de educacao"),
    ("prefeituras-50-go", None, BARRA, "inscricoes abertas para a 53a edicao dos jogos da primavera em anapolis"),
    ("prefeitura-goiania", None, PASSA, "Chamamento Público nº 02/2027 – seleção de OSC para execução de oficinas do Serviço de Convivência e Fortalecimento de Vínculos"),
    ("prefeitura-goiania", None, PASSA, "Chamamento Público 03/2027: seleção de OSC para formação de conselheiros tutelares de Anápolis"),
    ("prefeitura-goiania", None, PASSA, "Edital FMDCA 2027: seleção de projetos e regras de prestação de contas"),
    ("prefeitura-goiania", None, PASSA, "Chamamento público para doação de áreas a entidades sem fins lucrativos"),
    ("prefeitura-goiania", None, PASSA, "Edital de fomento à cultura: Mascarados de Pirenópolis"),
    ("prefeitura-goiania", None, PASSA, "Chamamento Público nº 5/2027 para OSC que atue em programa de compra de alimentos e cozinha solidária"),
    ("prefeitura-goiania", None, PASSA, "Chamamento público de OSC para organizar a corrida de rua do aniversário da cidade"),
    ("prefeitura-goiania", None, PASSA, "Edital de chamamento de entidades: representação dos segmentos no conselho municipal"),
    ("prefeitura-goiania", None, PASSA, "Chamamento público seleciona entidade para concluir obras de creche comunitária"),
    ("prefeitura-goiania", None, BARRA, "chamamento publico para doacao de areas"),
    ("prefeitura-goiania", None, BARRA, "inscricoes abertas para as oficinas do servico de convivencia e fortalecimento de vinculo"),
    ("prefeitura-goiania", None, BARRA, "prazo para prestacao de contas da pnab se encerra em 30 de janeiro"),
    ("prefeitura-goiania", None, BARRA, "inscricoes abertas para mascarados nas cavalhadinhas e cavalhadas"),
    ("prefeitura-goiania", None, BARRA, "Prefeitura de Jataí abre chamada pública para compra de alimentos da agricultura familiar pelo PAA"),
    ("prefeitura-goiania", None, BARRA, "probem publica edital com 5 mil bolsas universitarias"),
    ("prefeitura-goiania", None, BARRA, "Abrir edital > EDITAL DE PRESTAÇÃO DE CONTAS DOS CANDIDATOS A CONSELHEIROS TUTELARES PARA QUADRIÊNIO 2024/2028"),
    ("prefeitura-goiania", None, BARRA, "edital de abertura para inscricao de representacao dos segmentos que compoe o conselho municipal de educacao"),
    ("prefeitura-goiania", None, BARRA, "inscricoes abertas para a 53a edicao dos jogos da primavera em anapolis"),
    ("prefeitura-goiania", "busca aberta", PASSA, "Edital de Chamamento Público 01/2027 para celebração de termo de fomento no município de Goiânia"),
    ("prefeitura-goiania", "busca aberta", PASSA, "Chamamento público Goiânia: termo de fomento com OSCs no valor de R$ 500 mil"),
    ("prefeitura-goiania", "busca aberta", PASSA, "Termo de Fomento: edital de chamamento público Goiânia abre inscrições"),
    ("prefeitura-goiania", "busca aberta", PASSA, "Edital de concurso de projetos para OSCs de Goiânia – termo de fomento"),
    ("prefeitura-goiania", "busca aberta", PASSA, "secult lanca edital de concurso para producao de audiovisual"),
    ("prefeitura-goiania", "busca aberta", PASSA, "TERMO DE FOMENTO Nº 002/2026 - Prefeitura de Catalão"),
    ("prefeitura-goiania", "busca aberta", PASSA, "Edital CAU/PR 2026: Captação e Regras da Chamada Pública"),
    ("prefeitura-goiania", "busca aberta", BARRA, "TERMO DE ADESÃO E COMPROMISSO TERMO DE FOMENTO No 01/2026"),
    ("prefeitura-goiania", "busca aberta", BARRA, "PDF TERMO DE FOMENTO Nº - ascudeg.esp.br"),
    ("prefeitura-goiania", "busca aberta", BARRA, "Termo de Fomento - Instituto Esportivo Social"),
    ("prefeitura-goiania", "busca aberta", BARRA, "Termos de Fomento – Secretaria de Estado da Cultura"),
    ("prefeitura-goiania", "busca aberta", BARRA, "CHECKLIST-TERMO-DE-FOMENTO-2026.pdf"),
    ("prefeitura-goiania", "busca aberta", BARRA, "Instituto Federal de Goiás - IFG publica edital de concurso ..."),
    ("prefeitura-goiania", "busca aberta", BARRA, "Edital de Refomento nº 01/2026 – FGF - Federação Goiana de Futebol"),
    ("estaduais-go-gov", None, PASSA, "Edital de ocupação do Centro Cultural Octo Marques 2027 recebe inscrições"),
    ("estaduais-go-gov", None, PASSA, "Edital de chamamento público Semad: OSCs para projetos de serviços ambientais no Cerrado"),
    ("estaduais-go-gov", None, PASSA, "Chamamento público seleciona OSC para curso de qualificação profissional"),
    ("estaduais-go-gov", None, PASSA, "Programa Goyazes abre inscrições de projetos com benefícios fiscais"),
    ("estaduais-go-gov", None, PASSA, "Goiás prorroga inscrições do edital de exposições do MAC"),
    ("estaduais-go-gov", None, PASSA, "Edital Pontos de Cultura já tem mais de 300 inscrições e prazo vai até 20 de janeiro"),
    ("estaduais-go-gov", None, PASSA, "Edital Mais Impacto Social da Goiás Social para entidades e startups"),
    ("estaduais-go-gov", None, PASSA, "Programa Goiás Digital abre edital para projetos de inclusão"),
    ("estaduais-go-gov", None, PASSA, "Secult recebe inscrições para o prêmio de culturas populares"),
    ("estaduais-go-gov", None, PASSA, "Vila Cultural Cora Coralina prorroga inscrições do edital de ocupação"),
    ("estaduais-go-gov", None, PASSA, "Nota Fiscal Goiana abre cadastro de entidades sociais e inscrições para 2027"),
    ("estaduais-go-gov", None, BARRA, "prorrogada mostra de rosa berardo no centro cultural octo marques"),
    ("estaduais-go-gov", None, BARRA, "secult goias prorroga exposicoes no centro cultural octo marques"),
    ("estaduais-go-gov", None, BARRA, "Semad abre inscrições para o PSA; saiba como participar"),
    ("estaduais-go-gov", None, BARRA, "Semad vai pagar brigadas comunitárias para prestar serviços ambientais e combater incêndios"),
    ("estaduais-go-gov", None, BARRA, "escola de artes visuais abre inscricoes para curso de aquarela arterapia"),
    ("estaduais-go-gov", None, BARRA, "governo prorroga adesao ao goias digital ate 05 de junho"),
    ("estaduais-go-gov", None, BARRA, "mostra competitiva do fica recebe mais de 500 inscricoes de filmes"),
    ("estaduais-go-gov", None, BARRA, "Governo de Goiás lança edital de R$ 2 milhões para incubação de startups de inteligência artificial"),
    ("estaduais-go-gov", None, BARRA, "secult goias recebe selo ouro na 2 edicao do premio goias transparente"),
    ("estaduais-go-gov", None, BARRA, "martim cerere sera reaberto nesta quarta feira"),
    ("estaduais-go-gov", None, BARRA, "Nota Fiscal Goiana sorteia R$ 200 mil em prêmios na próxima quinta-feira"),
    ("estaduais-go-gov", None, BARRA, "Exposição Art Déco no Museu Goiano Zoroastro Artiaga é prorrogada até 30 de novembro"),
    ("governo-federal", None, PASSA, "Edital de seleção de projetos da Comissão Nacional de Incentivo à Cultura"),
    ("governo-federal", None, BARRA, "Edital das Inscrições para a Comissão Nacional de Segurança Química (CONASQ) no biênio 2026-2028"),
    ("governo-federal", None, BARRA, "Edital de escolha de representantes da sociedade civil na Comissão Nacional de Agroecologia"),
    ("camara-goiania-pl", None, PASSA, "Chamamento público para entidades: banco de medicamentos comunitário"),
    ("camara-goiania-pl", None, BARRA, "Goiás Social aumenta repasse do Auxílio Nutricional às entidades filantrópicas"),
    # a segunda revisão: o edital de projetos ou de fomento que não cita entidade, e quem é chamado pelo nome (a APAE, a creche conveniada)
    ("prefeituras-50-go", None, PASSA, "Edital PNAB Pirenópolis 2027 – Mascarados"),
    ("prefeituras-50-go", None, PASSA, "Edital de apoio às festas de Mascarados de Pirenópolis"),
    ("prefeituras-50-go", None, PASSA, "Edital de fomento cultural Mascarados e Cavalhadas"),
    ("prefeituras-50-go", None, PASSA, "Edital CMDCA 2027 financia projetos: prestação de contas pelo sistema"),
    ("prefeituras-50-go", None, PASSA, "Chamada pública de projetos do Fundo do Idoso – compra de alimentos"),
    ("prefeituras-50-go", None, PASSA, "Edital FIA 2027: projetos de apoio aos conselheiros tutelares"),
    ("prefeituras-50-go", None, PASSA, "Edital de patrocínio a eventos esportivos: corrida de rua"),
    ("prefeituras-50-go", None, PASSA, "Edital de subvenção social 2027: inscrição e prestação de contas"),
    ("prefeituras-50-go", None, PASSA, "Chamamento público: APAE e prestação de contas do Fundo da Infância"),
    ("prefeituras-50-go", None, PASSA, "Edital de chamamento de instituições para oficinas do Serviço de Convivência"),
    ("prefeituras-50-go", None, PASSA, "Chamamento público de OSC de educação infantil com recursos do Fundeb"),
    ("prefeituras-50-go", None, PASSA, "Chamamento público de instituições comunitárias e filantrópicas conveniadas – Fundeb 2027"),
    ("prefeituras-50-go", None, PASSA, "Chamamento Público nº 1/2027 – OSC – apoio à eleição do Conselho Tutelar"),
    ("prefeituras-50-go", None, PASSA, "Chamamento Público Nº 01/2027 - OSC feira com expositores artesãos"),
    ("prefeituras-50-go", None, PASSA, "Edital de seleção de entidades: construtoras sociais do MCMV Entidades"),
    ("prefeituras-50-go", None, PASSA, "Edital para santas casas: prestação de contas"),
    ("prefeituras-50-go", None, BARRA, "Edital de credenciamento de expositores para a feira de natal"),
    ("prefeituras-50-go", None, BARRA, "Edital para eleição de diretores das escolas"),
    ("prefeituras-50-go", None, BARRA, "Edital de eleição dos representantes de entidades do CMDCA"),
    ("prefeituras-50-go", None, BARRA, "Conselho do Fundeb: edital de eleição de entidades"),
    ("prefeituras-50-go", None, BARRA, "Prazo para prestação de contas do edital PNAB termina sexta"),
    ("prefeituras-50-go", None, BARRA, "Edital credencia construtoras para moradia"),
    ("prefeitura-goiania", None, PASSA, "Edital PNAB Pirenópolis 2027 – Mascarados"),
    ("prefeitura-goiania", None, PASSA, "Edital de apoio às festas de Mascarados de Pirenópolis"),
    ("prefeitura-goiania", None, PASSA, "Edital de fomento cultural Mascarados e Cavalhadas"),
    ("prefeitura-goiania", None, PASSA, "Edital CMDCA 2027 financia projetos: prestação de contas pelo sistema"),
    ("prefeitura-goiania", None, PASSA, "Chamada pública de projetos do Fundo do Idoso – compra de alimentos"),
    ("prefeitura-goiania", None, PASSA, "Edital FIA 2027: projetos de apoio aos conselheiros tutelares"),
    ("prefeitura-goiania", None, PASSA, "Edital de patrocínio a eventos esportivos: corrida de rua"),
    ("prefeitura-goiania", None, PASSA, "Edital de subvenção social 2027: inscrição e prestação de contas"),
    ("prefeitura-goiania", None, PASSA, "Chamamento público: APAE e prestação de contas do Fundo da Infância"),
    ("prefeitura-goiania", None, PASSA, "Edital de chamamento de instituições para oficinas do Serviço de Convivência"),
    ("prefeitura-goiania", None, PASSA, "Chamamento público de OSC de educação infantil com recursos do Fundeb"),
    ("prefeitura-goiania", None, PASSA, "Chamamento público de instituições comunitárias e filantrópicas conveniadas – Fundeb 2027"),
    ("prefeitura-goiania", None, PASSA, "Chamamento Público nº 1/2027 – OSC – apoio à eleição do Conselho Tutelar"),
    ("prefeitura-goiania", None, PASSA, "Chamamento Público Nº 01/2027 - OSC feira com expositores artesãos"),
    ("prefeitura-goiania", None, PASSA, "Edital de seleção de entidades: construtoras sociais do MCMV Entidades"),
    ("prefeitura-goiania", None, PASSA, "Edital para santas casas: prestação de contas"),
    ("prefeitura-goiania", None, BARRA, "Edital de credenciamento de expositores para a feira de natal"),
    ("prefeitura-goiania", None, BARRA, "Edital para eleição de diretores das escolas"),
    ("prefeitura-goiania", None, BARRA, "Edital de eleição dos representantes de entidades do CMDCA"),
    ("prefeitura-goiania", None, BARRA, "Conselho do Fundeb: edital de eleição de entidades"),
    ("prefeitura-goiania", None, BARRA, "Prazo para prestação de contas do edital PNAB termina sexta"),
    ("prefeitura-goiania", None, BARRA, "Edital credencia construtoras para moradia"),
    ("estaduais-go-gov", None, PASSA, "Edital de premiação PNAB: cada ponto de cultura recebe prêmio de R$ 30 mil"),
    ("estaduais-go-gov", None, PASSA, "Secult lança edital: grupo de cultura popular recebe R$ 20 mil em prêmio"),
    ("estaduais-go-gov", None, PASSA, "Inscrições do Prêmio Goyazes: entidade recebe prêmio de até R$ 100 mil"),
    ("estaduais-go-gov", None, PASSA, "Edital Semad de serviços ambientais seleciona projetos"),
    ("estaduais-go-gov", None, PASSA, "Edital de Apoio à Conferência Estadual de Cultura"),
    ("estaduais-go-gov", None, PASSA, "Edital do Fundo de Meio Ambiente apoia projetos de ecopontos"),
    ("estaduais-go-gov", None, PASSA, "Fapeg lança edital de startups e tecnologia social"),
    ("estaduais-go-gov", None, BARRA, "Secretaria recebe prêmio nacional de gestão"),
    ("estaduais-go-gov", None, BARRA, "Governo de Goiás recebe Prêmio por atuação de entidade"),
    ("estaduais-go-gov", None, BARRA, "Edital de outorga de uso da água"),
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
    ("congresso-nacional", "Senado — notícias (RSS)", PASSA, "Orçamento: prazo para emendas é prorrogado"),
    ("congresso-nacional", "Senado — notícias (RSS)", PASSA, "Comissão de Orçamento abre prazo para emendas"),
    ("congresso-nacional", "Senado — notícias (RSS)", PASSA, "Senadores têm até sexta para apresentar emendas ao PLOA"),
    ("congresso-nacional", "Senado — notícias (RSS)", PASSA, "Governo libera emendas Pix"),
    ("congresso-nacional", "Senado — notícias (RSS)", BARRA, "Prazo para emendas à MP dos combustíveis termina hoje"),
    ("congresso-nacional", "Senado — notícias (RSS)", BARRA, "Senado promulga emenda constitucional que amplia prazo de precatórios"),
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


@pytest.mark.parametrize("motor", ["prefeituras-50-go", "prefeitura-goiania"])
@pytest.mark.parametrize("titulo,entra", [
    ("Chamamento Público nº 01/2027 – Fundo Municipal dos Direitos da Criança e do Adolescente – prestação de contas", True),
    ("Edital do Fundo Municipal dos Direitos da Pessoa Idosa – oficinas e prestação de contas", True),
    ("Edital de premiação de mestres da cultura popular recebe inscrições", True),
    ("Edital da corrida de rua 2027: premiação e percurso", False),
])
def test_o_nome_inteiro_do_fundo_conta_e_a_premiacao_da_corrida_nao(tmp_path, motor, titulo, entra):
    assert bool(producao(tmp_path, motor)._passa_lexico(titulo, "", "https://www.exemplo.go.gov.br/pagina/")) is entra


@pytest.mark.parametrize("texto,fora", [
    ("Chamamento Municipal de projetos – Itajaí/SC", True), ("Seleção pública municipal de projetos – Itajaí/SC", True),
    ("Edital Público Municipal – Itajaí/SC", True), ("Editais culturais municipais – Itajaí/SC", True),
    ("Edital Rede Cerrado: associações de todas as regiões do país. Lei Aldir Blanc. onde Diamantina · MG", False),
])
def test_o_edital_da_prefeitura_de_fora_dito_de_outro_jeito(texto, fora):
    from eldorado.base.missao.fora_de_goias import cidade_de_fora
    assert bool(cidade_de_fora(texto)) is fora
