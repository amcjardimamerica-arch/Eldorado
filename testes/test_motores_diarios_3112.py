"""31/12/2026 (parecer dos motores, grupo dos diários e dos tribunais de contas): o ato cortado no meio da frase, o município do bloco, o
veto pelo começo do ato, o tipo do ato no Diário da União, a prefeitura de outro estado, as notícias dos mapas e as palavras de norma."""
import json
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from eldorado.motores.canal.motor import MotorCanal
from eldorado.motores.descoberta import cadeia
from eldorado.motores.leitura.atos import ato_do_endereco, recortar

CONFIG = Path("eldorado/motores/canal/config")
ENCHE = "\nTexto do ato, com o objeto, as condições de participação, os documentos pedidos e o endereço da secretaria responsável.\n"
FIM = "\nCódigo Identificador:42E4591D\n"


def motor(mid, tmp_path, fonte=None):
    m = MotorCanal(CONFIG / f"{mid}.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")
    m._lexico_fonte = next(f.lexico for f in m.cfg.fonte if f.nome.startswith(fonte)) if fonte else None
    return m


# ---------------------------------------------------------------- 1: o recorte dos atos
def test_o_cabecalho_que_e_o_meio_da_frase_volta_para_o_ato():
    edicao = ("ESTADO DE GOIÁS\nMUNICÍPIO DE ALEXÂNIA\nEDITAL DE CHAMAMENTO PÚBLICO Nº 12/2026\nALEXÂNIA/GO SELEÇÃO DE PROJETOS PARA FIRMAR\n"
              "TERMO DE EXECUÇÃO CULTURAL COM RECURSOS DA POLÍTICA NACIONAL ALDIR BLANC. TORNA PÚBLICO O PRESENTE\nEDITAL, COM RECURSOS DA PNAB, "
              "ELABORADO COM BASE NA LEI Nº 14.399/2022 E SUAS ALTERAÇÕES." + ENCHE + FIM + "PORTARIA Nº 10/2026" + ENCHE + FIM)
    atos = recortar(edicao)
    assert [a["titulo"] for a in atos] == ["EDITAL DE CHAMAMENTO PÚBLICO Nº 12/2026", "PORTARIA Nº 10/2026"]
    assert "EDITAL, COM RECURSOS DA PNAB" in atos[0]["texto"]
    # o número do ato, que está nos endereços guardados, não muda; o do pedaço leva ao ato inteiro
    assert atos[0]["ordens"][0] == 1 and atos[1]["ordem"] == atos[0]["ordens"][-1] + 1
    url = f"https://x.br/edicao.pdf#ato-{atos[0]['ordens'][-1]}"
    assert ato_do_endereco(edicao, url, "EDITAL, COM RECURSOS DA PNAB, ELABORADO") == atos[0]["texto"]


def test_o_titulo_partido_pela_quebra_de_linha_fica_inteiro():
    edicao = ("SECRETARIA DE ADMINISTRAÇÃO\nFUNDO MUNICIPAL DE CULTURA EDITAL DE\nCHAMAMENTO PÚBLICO N° 01/2026" + ENCHE + FIM
              + "PREFEITURA MUNICIPAL\nCHAMAMENTO PÚBLICO PARA SELEÇÃO DE\nORGANIZAÇÕES DA SOCIEDADE CIVIL" + ENCHE + FIM)
    assert [a["titulo"] for a in recortar(edicao)] == ["EDITAL DE CHAMAMENTO PÚBLICO N° 01/2026",
                                                       "CHAMAMENTO PÚBLICO PARA SELEÇÃO DE ORGANIZAÇÕES DA SOCIEDADE CIVIL"]


def test_o_pedaco_nao_atravessa_a_publicacao_e_o_edital_seguinte_nao_se_perde():
    """A publicação de cima termina no meio de uma frase: o edital seguinte, de outra publicação, continua um ato."""
    edicao = ("PORTARIA Nº 1/2026" + ENCHE + "Publicada por ordem de" + FIM + "EDITAL DE CHAMAMENTO PÚBLICO Nº 2/2026" + ENCHE + FIM)
    assert [a["titulo"] for a in recortar(edicao)] == ["PORTARIA Nº 1/2026", "EDITAL DE CHAMAMENTO PÚBLICO Nº 2/2026"]
    # sem marca de fim de publicação (os outros diários), dois editais seguidos continuam dois
    assert len(recortar("EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2026" + ENCHE + "EDITAL DE CHAMAMENTO PÚBLICO Nº 2/2026" + ENCHE)) == 2


def test_o_municipio_e_o_do_cabecalho_do_bloco():
    fonte = tomllib.loads((CONFIG / "novo-diarios-municipais-go.toml").read_text(encoding="utf-8"))["fonte"][0]
    loc = fonte["cadeia"][1]["campos"]["localidade"]
    edicao = ("ESTADO DE GOIÁS \nMUNICÍPIO DE NERÓPOLIS \nSECRETARIA DE GOVERNO\nEDITAL Nº 1/2026" + ENCHE + "FUNDO MUNICIPAL DE SAÚDE\nMUNICÍPIO DE CAÇU\n"
              "MUNICIPAL DE SAÚDE" + FIM + "CHAMAMENTO PÚBLICO Nº 2/2026" + ENCHE + FIM + "ESTADO DE GOIÁS\nMUNICÍPIO DE PIRANHAS - GOIÁS\nEDITAL Nº 3/2026" + ENCHE)
    assert [a["localidade"] for a in recortar(edicao, localidade=loc)] == ["Nerópolis", "Nerópolis", "Piranhas"]


def test_o_municipio_que_a_lista_traz_nao_se_apaga(monkeypatch):
    from eldorado.motores.leitura import leitores
    monkeypatch.setattr(leitores, "padrao", lambda: SimpleNamespace(ler=lambda c, u: SimpleNamespace(texto=c.decode())))
    paginas = {"lista": json.dumps({"gazettes": [{"url": "https://x/1.pdf", "territory_name": "Aparecida de Goiânia"}]}).encode(),
               "https://x/1.pdf": ("EDITAL Nº 1/2026" + ENCHE).encode()}
    elos = [cadeia.Elo(formato="json", itens="gazettes", campos={"pdf": "url", "localidade": "territory_name"}), cadeia.Elo(formato="atos", itens="", url="{pdf}")]
    itens = cadeia.percorrer(lambda u: SimpleNamespace(conteudo=paginas[u]), "lista", elos)
    assert [(i["localidade"], i["ordem"]) for i in itens] == [("Aparecida de Goiânia", 1)]


# ---------------------------------------------------------------- 2: o veto pelo começo do ato e pelo tipo dele
DOU = "https://www.in.gov.br/web/dou/-/x"


@pytest.mark.parametrize(("titulo", "comeco"), [
    ("Portaria — PORTARIA MEC Nº 786, DE 6 DE NOVEMBRO DE 2026", "dez representantes de entidade selecionada em chamamento público"),
    ("Resolução — RESOLUÇÃO Nº 70, DE 21 DE DEZEMBRO DE 2026", "sem prejuízo de chamamento em outra data"),
    ("Aviso de Chamamento Público — AVISO DE CHAMAMENTO PÚBLICO Nº 33/2026", "Objeto: Prospecção do mercado imobiliário em Santarém/PA, para futura locação"),
    ("Aviso de Chamamento Público — AVISO DE CHAMAMENTO PÚBLICO", "PROCESSO DE SELEÇÃO COM DISPUTA ABERTA PELO PROCEDIMENTO REMOTO N° 85/2026"),
    ("Aviso — AVISO DE CHAMADA PÚBLICA Nº 11/2026", "Objeto: Aquisição de gêneros alimentícios da Agricultura Familiar"),
    ("Edital — EDITAL DE CHAMAMENTO PÚBLICO", "RESULTADO DA ANÁLISE DA CANDIDATURA - EDITAL N° 02/2026"),
])
def test_dou_o_tipo_do_ato_e_a_primeira_frase(tmp_path, titulo, comeco):
    assert not motor("dou", tmp_path)._passa_lexico(titulo, comeco, DOU)


@pytest.mark.parametrize(("titulo", "comeco"), [
    ("Edital — EDITAL DE CHAMAMENTO PÚBLICO FUNARTE Nº 7, DE 29 DE OUTUBRO DE 2026", "torna público o lançamento do Edital de Chamamento Público"),
    ("Portaria — PORTARIA Nº 5, DE 1º DE DEZEMBRO DE 2026", "Torna público o edital de seleção de projetos de organizações da sociedade civil"),
    ("Aviso — AVISO DE PRORROGAÇÃO DE PRAZO", "CHAMAMENTO PÚBLICO PNAB 2026 comunica a prorrogação do prazo para inscrições no Chamamento Público"),
    ("Aviso de Chamamento Público — AVISO DE CHAMAMENTO PÚBLICO Nº 2/2026", "Seleção de organizações da sociedade civil. O resultado final sai em 20/02/2027"),
])
def test_dou_o_edital_continua_entrando(tmp_path, titulo, comeco):
    assert motor("dou", tmp_path)._passa_lexico(titulo, comeco, DOU)


def test_dou_a_prefeitura_de_outro_estado_sai_pelo_orgao_e_a_capital_e_goias_ficam():
    from eldorado.base.missao.regras_portao import municipal_fora_de_goias
    r = lambda orgao: municipal_fora_de_goias({"titulo": "Aviso — AVISO DE CHAMAMENTO PÚBLICO Nº 3/2026", "orgao": orgao, "url": DOU})  # noqa: E731
    assert r("Prefeituras/Estado de São Paulo/Prefeitura Municipal de Araraquara") and r("Prefeituras/Estado do Rio de Janeiro/PREFEITURA MUNICIPAL DE BARRA DO PIRAÍ")
    assert r("Prefeituras/Estado da Bahia/Prefeitura Municipal Riacho de Santana")
    for fica in ("Prefeituras/Estado de Goiás/Prefeitura Municipal de Jussara", "Prefeituras/Estado do Ceará/Prefeitura Municipal de Fortaleza",
                 "Prefeituras/Estado de São Paulo/Prefeitura Municipal de São Paulo", "Ministério da Cultura/Fundação Nacional de Artes"):
        assert not r(fica), fica


@pytest.mark.parametrize(("mid", "titulo", "comeco"), [
    ("novo-diarios-municipais-go", "CHAMAMENTO PÚBLICO Nº 004/2026", "Goiatuba · · CONTRATANTE: MUNICÍPIO. CONTRATADO: empresa. OBJETO: leiloeiro"),
    ("novo-diarios-municipais-go", "EDITAL DE CHAMAMENTO PÚBLICO Nº 003/2026", "Goiatuba · GABINETE · Programa Habitacional Moradia Digna"),
    ("novo-diarios-municipais-go", "SELEÇÃO DE EXPOSITORES GASTRONÔMICOS, BARES", "Trindade · · chamamento para a vila natalina"),
    ("do-goiania", "CHAMAMENTO PÚBLICO:", " · Celebração sem chamamento público, por se tratar de recursos decorrentes de emenda parlamentar"),
    ("do-goiania", "EDITAL DE CHAMAMENTO PÚBLICO Nº 034/2026", "Secretaria · PROGRAMA CLUBE DE BENEFÍCIOS DO SERVIDOR"),
    ("do-goias", "EDITAL Nº 005", "MUNICÍPIOS › PREFEITURAS › Montes Belos › Atos › Concursos · edição 24893"),
    ("do-goias", "EDITAL DE REGULARIZAÇÃO FUNDIÁRIA 009-2026", "MUNICÍPIOS › PREFEITURAS › Atos › Editais · edição 24898"),
])
def test_diarios_de_goias_o_comeco_do_ato_barra(tmp_path, mid, titulo, comeco):
    assert not motor(mid, tmp_path)._passa_lexico(titulo, comeco)


@pytest.mark.parametrize(("mid", "titulo", "comeco"), [
    ("novo-diarios-municipais-go", "EDITAL DE CREDENCIAMENTO", "Formosa · · Credenciamento de Organizações da Sociedade Civil na área da saúde para eventual mútua cooperação"),
    ("novo-diarios-municipais-go", "EDITAL DE CHAMAMENTO PÚBLICO Nº 001/2026 – PNAB", "Itajá · · torna pública a seleção de projetos culturais"),
    ("novo-diarios-municipais-go", "RETIFICAÇÃO DO CRONOGRAMA GERAL — EDITAIS 01, 02", "Águas Lindas · · PNAB: inscrições até 10/01; resultado preliminar em 20/01"),
    ("do-goiania", "CHAMAMENTO PÚBLICO Nº 002/2026 — UPA GUANABARA", "Prefeitura de Goiânia · torna pública a retificação e republicação do Edital de Chamamento Público"),
    ("do-goias", "DOE - CROMINIA - CHAMAMENTO 01 PNAB", "MUNICÍPIOS › PREFEITURAS › Cromínia › Licitações · edição 24920"),
])
def test_diarios_de_goias_o_edital_da_associacao_continua_entrando(tmp_path, mid, titulo, comeco):
    assert motor(mid, tmp_path)._passa_lexico(titulo, comeco)


def test_do_goias_o_texto_do_ato_barra_o_servico_de_saude_e_nao_a_entidade(tmp_path):
    m = motor("do-goias", tmp_path)
    veta = lambda t: m._casa(cadeia_sem_acento(t), m.cfg.lexico.vetos_pagina)  # noqa: E731
    assert veta("Chamamento 01: credenciamento de pessoas jurídicas para a prestação de\nserviços médicos no hospital municipal.")
    assert veta("Convocação do cadastro de reserva dos permissionários do mercado.")
    assert not veta("Chamamento 01: credenciamento de pessoas jurídicas para serviços de saúde, entidades privadas sem fins lucrativos.")
    assert not veta("Chamamento público para seleção de organizações da sociedade civil. Lei nº 13.019/2014.")


def cadeia_sem_acento(t):
    from eldorado.motores.canal.motor import _sem_acento
    return _sem_acento(t)


# ---------------------------------------------------------------- 3: os mapas dos sites e as fontes que falhavam
@pytest.mark.parametrize("mid", ["do-goias", "do-goiania"])
def test_o_mapa_do_site_entrega_o_edital_recente_e_nao_a_noticia(tmp_path, mid):
    from eldorado.motores.descoberta.pistas import Pista
    m = motor(mid, tmp_path, "Mapa do site")
    assert m._passa_lexico("chamamento publico para organizacoes da sociedade civil") and m._passa_lexico("inscricoes abertas para projetos sociais")
    for noticia in ("governo de goias conquista 2o lugar no 2o premio boas praticas", "prefeitura entrega premio em reconhecimento ao trabalho"):
        assert not m._passa_lexico(noticia)
    velha = Pista(titulo="edital de chamamento de projetos culturais", link="https://goias.gov.br/x", origem="mapa do site", data="2020-11-20")
    assert "publicada há mais de" in m._motivo_entrada(velha)


def test_o_querido_diario_por_termo_le_os_dados_dos_municipios_goianos():
    f = next(x for x in tomllib.loads((CONFIG / "novo-diarios-municipais-go.toml").read_text(encoding="utf-8"))["fonte"] if "busca por termo" in x["nome"])
    assert f["tipo"] == "cadeia" and not f.get("exige_brasil") and "territory_ids=5201405" in f["url"] and "territory_ids=5208707" in f["url"]


def test_a_consulta_sem_publicacao_no_periodo_nao_e_suspeita(tmp_path, monkeypatch):
    m = motor("do-goiania", tmp_path)
    fonte = next(f for f in m.cfg.fonte if f.nome.startswith("Querido Diário — Goiânia pelo código"))
    diz = {}

    def le(corpo):
        monkeypatch.setattr(m.escada, "buscar", lambda u, *a, **k: SimpleNamespace(conteudo=corpo, url=u))
        return m._por_que_muda(fonte, m._cadeia(fonte))
    diz["vazia"], diz["mudou"] = le(b'{"total_gazettes": 0, "gazettes": []}'), le(b'{"resultados": []}')
    assert diz["vazia"].startswith("lida, sem publica") and diz["mudou"] == "suspeita: nenhum item na resposta"


# ---------------------------------------------------------------- 4: os tribunais de contas
@pytest.mark.parametrize("mid", ["tce-go", "tcm-go", "tcu"])
def test_o_tribunal_vigia_norma_e_nao_selecao_de_instrutor(tmp_path, mid):
    m = motor(mid, tmp_path)
    for norma in ("Instrução Normativa nº 8/2026 dispõe sobre a prestação de contas dos termos de fomento", "Resolução Normativa RN TC 12/2026",
                  "Tribunal orienta entidades do terceiro setor sobre a Lei 13.019", "Emendas parlamentares: nova regra de transparência"):
        assert m._passa_lexico(norma), norma
    for ruido in ("Seleção de Instrutores – Formação em Controle Interno", "Edital – MENTORES PCM 2026", "Assinatura GratuitaFaça seu cadastro",
                  "Seleção Interna de Professor – Programa de Preparação para Aposentadoria"):
        assert not m._passa_lexico(ruido), ruido
    assert m.cfg.motor.papel == "vigia" and m._sem_livro()              # o papel não mudou


def test_o_motor_modelo_conhece_o_veto_pelo_comeco_do_ato():
    assert "vetos_inicio" in Path("eldorado/base/motor_modelo/modelo.toml").read_text(encoding="utf-8")


# ---------------------------------------------------------------- a salvaguarda do veto duvidoso (a revisão dos filtros)

@pytest.mark.parametrize("titulo, passa", [
    ("Chamamento Público 03/2027: seleção de OSC para formação de conselheiros tutelares", True),
    ("Edital de seleção de projetos sociais: compra de alimentos por entidades sem fins lucrativos", True),
    ("Curso de formação de servidores", False), ("Edital de compra de alimentos da merenda", False)])
def test_o_veto_duvidoso_nao_derruba_o_chamamento_a_entidades(titulo, passa):
    from eldorado.motores.canal.motor import MotorCanal, _sem_acento
    assert MotorCanal._casa(_sem_acento(titulo), ["duvidoso:re:formacao|compra de alimentos"]) is not passa
    assert MotorCanal._casa(_sem_acento(titulo), ["re:formacao|compra de alimentos"])        # sem a marca, o veto vale sempre
