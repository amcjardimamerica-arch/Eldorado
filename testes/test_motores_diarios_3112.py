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


# ---------------------------------------------------------------- 31/12/2026 (a segunda revisão): o edital da associação que os vetos dos diários barravam
@pytest.mark.parametrize(("mid", "fonte", "passa", "titulo", "comeco"), [
    ("dou", None, True, "Portaria — PORTARIA MINC Nº 10, DE 2 DE JANEIRO DE 2027 - CHAMAMENTO PÚBLICO",
     "Institui o Prêmio Cultura Viva e estabelece as regras do edital de seleção de projetos de pontos de cultura"),
    ("dou", None, True, "Portaria — PORTARIA Nº 5 - EDITAL DE CHAMAMENTO PÚBLICO",
     "Divulga o edital de chamamento público para seleção de OSC. As inscrições vão de 5 a 30 de janeiro"),
    ("dou", None, True, "Portaria — PORTARIA Nº 6, DE 4 DE JANEIRO DE 2027",
     "Art. 1º Fica aberto o edital de chamamento público para organizações da sociedade civil, com prazo de inscrição de 30 dias"),
    ("dou", None, True, "Resolução — RESOLUÇÃO CONANDA Nº 3 - EDITAL DE CHAMAMENTO PÚBLICO",
     "Aprova e publica o edital de chamamento público do Fundo Nacional para a Criança e o Adolescente"),
    ("dou", None, True, "Resolução — RESOLUÇÃO CONANDA Nº 3, DE 5 DE JANEIRO DE 2027",
     "Dispõe sobre o chamamento público do Fundo Nacional. O prazo para inscrição é de 30 dias"),
    ("dou", None, True, "Portaria — PORTARIA Nº 9 - EDITAL DE CHAMAMENTO PÚBLICO",
     "Dispõe sobre a seleção de projetos de organizações da sociedade civil"),
    ("dou", None, False, "Portaria — PORTARIA IBRAM Nº 4.393, DE 9 DE NOVEMBRO DE 2026 - CHAMAMENTO PÚBLICO",
     "Institui a Comissão de Seleção do Chamamento Público. Compete à Comissão avaliar as propostas do Edital"),
    ("dou", None, False, "Portaria — PORTARIA SE/MINC N° 335, DE 22 DE DEZEMBRO DE 2026",
     "Designar as servidoras para atuarem como Gestoras do Termo de Fomento do Edital de Chamamento Público nº 3"),
    ("dou", None, False, "Portaria — PORTARIA MCID Nº 1.812 DE 23 DE DEZEMBRO DE 2026",
     "Divulga o resultado do processo de seleção de propostas do edital de chamamento público"),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 2/2027",
     "Objeto: seleção de OSC. Propostas até 30/01/2027; resultado final em 03/03/2027"),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 2/2027",
     "Seleção de OSC. Resultado final da seleção: 03/03/2027"),
    ("dou", None, False, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 2/2026",
     "Torna público o resultado final do chamamento de organizações da sociedade civil"),
    ("dou", None, True, "Aviso — AVISO DE CHAMAMENTO PÚBLICO Nº 1/2027",
     "Objeto: chamamento de organizações da sociedade civil para cozinhas solidárias, com aquisição de gêneros alimentícios para as famílias. Inscrições até 30/01/2027"),
    ("dou", None, True, "Aviso — AVISO DE CHAMAMENTO PÚBLICO Nº 1/2027",
     "Objeto: apoio à agricultura familiar no PNAE, nos termos da Lei nº 11.947, com termo de fomento a associações"),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 4/2027",
     "Seleção de organizações da sociedade civil para programa de seleção de estudantes de baixa renda"),
    ("dou", None, False, "Aviso — AVISO DE CHAMADA PÚBLICA Nº 1/2026",
     "Objeto: aquisição de gêneros alimentícios da agricultura familiar e do empreendedor familiar rural por associações e cooperativas"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Anápolis · Secretaria de Cultura · seleção de projetos; cronograma: inscrições 5 a 30/01; resultado final da seleção em 10/02"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Anápolis · · seleção de organização da sociedade civil para termo de colaboração de acolhimento, com fornecimento de gêneros alimentícios às famílias"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Anápolis · · seleção de OSC para gestão do Centro, com permissão de uso do imóvel público e termo de colaboração"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Trindade · seleção de OSC. Conforme a cláusula quarta da minuta do termo de fomento"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 03/2027 PNAB",
     "Trindade · · feira de artesanato com expositores"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 04/2027",
     "Trindade · · seleção de OSC para trabalho social do programa moradia digna"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 05/2027",
     "Trindade · · doação com encargos de imóvel a entidades sem fins lucrativos"),
    ("novo-diarios-municipais-go", None, False, "EDITAL DE CHAMAMENTO PÚBLICO Nº 06/2026",
     "Nerópolis · · torna público o resultado final da seleção de organizações da sociedade civil"),
    ("do-goiania", "Mapa do site", True, "Edital de chamamento público vai destinar recursos do Fundo do Idoso",
     ""),
    ("do-goiania", "Mapa do site", True, "Campanha da Abrace uma Causa abre inscrições para ajudar organizações a captar recursos via Imposto de Renda",
     ""),
    ("do-goiania", "Mapa do site", True, "Edital abre solicitação de apoio para entidades sociais",
     ""),
    ("do-goiania", "Mapa do site", True, "chamamento publico para entidades oferecerem cursos a jovens",
     ""),
    ("do-goiania", "Mapa do site", False, "prefeitura abre inscricoes para curso de informatica",
     ""),
    ("do-goiania", "Mapa do site", False, "edital de licitacao da saude",
     ""),
    ("do-goias", "Mapa do site", True, "Prazo do edital de fomento para OSCs vence sexta-feira",
     ""),
    ("do-goias", "Mapa do site", True, "Inscrições para edital de projetos sociais: prazo vence dia 30",
     ""),
    ("do-goias", "Mapa do site", True, "Governo de Goiás abre edital de chamamento público para entidades sociais e recebe solicitações até janeiro",
     ""),
    ("do-goias", "Mapa do site", False, "Goiás vence prêmio nacional com edital inovador",
     ""),
    ("do-goias", "Mapa do site", False, "inscricoes para estagio no governo",
     ""),
    ("do-goias", None, True, "Chamamento público de OSC para projeto de estágio e inclusão de jovens",
     "PODER EXECUTIVO › Atos · edição 1"),
    ("do-goias", None, True, "CHAMAMENTO PÚBLICO 01/2027",
     "PODER EXECUTIVO › Atos › Termos de Convênios e Chamamentos · edição 24893"),
    ("do-goias", None, False, "Edital 5 Termo de Colaboração",
     "PODER EXECUTIVO › Atos › Termos de Convênios · edição 24893"),
    ("do-goias", None, False, "EDITAL DE ESTÁGIO",
     "PODER EXECUTIVO › Atos"),
    ("novo-diarios-municipais-go", None, False, "EDITAL DE CHAMADA PÚBLICA PARA CAPTAÇÃO DE",
     "Inhumas · · objeto: chamada pública para captação de apoio de pessoas jurídicas, com ou sem fins lucrativos, para a manutenção do Fundo"),
    ("do-goiania", "Mapa do site", True, "Secult lança edital de concurso para produção de audiovisual",
     ""),
    ("do-goiania", "Mapa do site", False, "edital do concurso para professores da rede",
     ""),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2027",
     "Seleção de OSC. Inscrição de 05 a 30/01/2027. Resultado preliminar: 10/02/2027. Resultado final (28/02/2027)"),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2027",
     "Recebimento de projetos de OSC de 05 a 30/01/2027. Resultado preliminar | 10/02/2027"),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2027",
     "Seleção de projetos de OSC. Resultado preliminar da seleção de propostas em 10/02/2027"),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2027",
     "A União torna público o chamamento de organizações da sociedade civil para celebração de termo de fomento. A comissão divulga o resultado final no sítio eletrônico"),
    ("dou", None, True, "Edital — EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2027",
     "Seleção de instituições de assistência social para cozinhas comunitárias, com aquisição de gêneros alimentícios. Inscrições até 30/01/2027"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Jataí · seleção de OSC. Divulgar o resultado preliminar da análise das propostas no dia 10/02/2027"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Jataí · cronograma: publica o resultado preliminar da seleção de projetos: 10/02/2027"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Formosa · seleção de OSC para parceria, conforme cláusula segunda do termo de colaboração (Anexo VI)"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Rio Verde · seleção de instituições de acolhimento de idosos, com fornecimento de gêneros alimentícios"),
    ("novo-diarios-municipais-go", None, True, "EDITAL DE CHAMAMENTO PÚBLICO Nº 01/2027",
     "Goiânia · chamamento de instituições de assistência social para gestão do abrigo, com permissão de uso do imóvel"),
    ("dou", None, False, "Edital — EDITAL Nº 1/2026",
     "Resultado final do chamamento público nº 12/2026, publicado em 10/02/2026"),
    ("dou", None, False, "Edital — EDITAL Nº 1/2026",
     "Divulga o resultado final do chamamento público de organizações da sociedade civil"),
    ("novo-diarios-municipais-go", None, False, "EDITAL Nº 5/2026",
     "Jataí · torna público o resultado final da seleção de projetos do edital nº 12/2026"),
    ("novo-diarios-municipais-go", None, False, "EDITAL Nº 5/2026",
     "Jataí · divulga o resultado preliminar da seleção publicada em 10/02/2026"),
    ("novo-diarios-municipais-go", None, False, "CONTRATO",
     "Jataí · cláusula segunda do termo de colaboração celebrado"),
])
def test_o_veto_do_diario_nao_derruba_o_edital_da_associacao_e_o_ruido_continua_barrado(tmp_path, mid, fonte, passa, titulo, comeco):
    assert motor(mid, tmp_path, fonte)._passa_lexico(titulo, comeco, DOU if mid == "dou" else "") is passa


@pytest.mark.parametrize(("titulo", "chama"), [
    ("BNDES abre chamada para apoiar projetos de organizações periféricas em todo o país", True),
    ("Campanha abre inscrições para ajudar organizações a captar recursos via Imposto de Renda", True),
    ("Edital seleciona entidade para operar postos do Cadastro Único", True), ("chamamento-publico-para-organizacoes-da-sociedade-civil", True),
    ("Associações e cooperativas podem captar até R$ 300 mil em edital", True), ("Inscrições abertas para capacitação de entidades sociais", True),
    ("edital para apaes de goias", True),
    ("edital seleciona santas casas", True),
    ("edital para hospitais filantropicos", True),
    ("chamamento de creches conveniadas", True),
    ("edital para instituicoes de assistencia social", True),
    ("Edital de crédito para instituições financeiras", False),
    # quem é chamado é outro, ou a entidade é só quem publica, quem já foi escolhido ou quem dá a aula
    ("MPGO abre credenciamento público para cadastro de bacharéis em psicologia para vistorias de entidades de acolhimento", False),
    ("Chamamento público para credenciamento de pareceristas para avaliação de projetos culturais", False),
    ("Edital de convocação de assembleia geral da associação de moradores", False), ("Divulgada a lista de ONGs com projetos aprovados no edital", False),
    ("Abertas as inscrições para o curso de finanças para organizações da sociedade civil", False),
    ("ONG News - Prêmio de Comunicação abre inscrições", False)])
def test_a_chamada_a_entidades_diz_quem_e_chamado(titulo, chama):
    from eldorado.motores.canal.motor import CHAMADA_A_ENTIDADES, _sem_acento
    assert bool(CHAMADA_A_ENTIDADES.search(_sem_acento(titulo))) is chama


@pytest.mark.parametrize(("titulo", "chama"), [
    ("Edital PNAB Pirenópolis 2027", True), ("Edital de patrocínio a eventos esportivos", True), ("Edital de subvenção social 2027", True),
    ("Edital FIA 2027", True), ("Chamada pública de projetos do Fundo do Idoso", True), ("Edital do Fundo de Meio Ambiente apoia projetos", True),
    # sem edital aberto, ou quem é chamado é a pessoa ou a empresa
    ("Prazo para prestação de contas da PNAB se encerra em 30 de janeiro", False), ("Fundo do Idoso recebe doações do imposto de renda", False),
    ("Edital de contratação de empresa para o evento de fomento cultural", False), ("Edital de credenciamento de pareceristas da PNAB", False),
    ("Chamada de projetos de mobilidade urbana", False), ("Edital de chamamento público para compra de alimentos", False)])
def test_a_chamada_de_fomento_dispensa_o_nome_da_entidade(titulo, chama):
    from eldorado.motores.canal.motor import CHAMADA_DE_FOMENTO, _sem_acento
    assert bool(CHAMADA_DE_FOMENTO.search(_sem_acento(titulo))) is chama
