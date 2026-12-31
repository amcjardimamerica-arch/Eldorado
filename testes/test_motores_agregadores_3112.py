"""31/12/2026 (parecer dos motores): os sites de divulgação — a cidade de fora pela ficha ou pelo endereço, os avisos que não são edital, o
contínuo, a consulta vazia e o documento oficial. Sem rede: as páginas são ensaios com a forma das fichas lidas em dezembro."""
from __future__ import annotations

import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from eldorado.base.missao.fora_de_goias import cabecalho_da_pagina, cidade_de_fora
from eldorado.motores.canal.motor import MotorCanal, Pista, _sem_acento
from eldorado.motores.descoberta.fonte_oficial import candidatos

CONFIG = Path("eldorado/motores/canal/config")
FUTURO = "Inscrições até 30/01/2027."


def motor(nome: str, tmp_path, pagina: str = "", seguir: bool = False) -> MotorCanal:
    """O motor de verdade, com a configuração de verdade; só a leitura da página é trocada pelo ensaio."""
    m = MotorCanal(CONFIG / f"{nome}.toml", dados=tmp_path / "d", ponte=tmp_path / "p")
    m.cfg.leitura.seguir_oficial = seguir
    m.pedidos = []

    def buscar(url, **_):
        m.pedidos.append(url)
        corpo = "Regulamento da chamada pública, com o objeto e as condições. " * 20 if url.endswith(".txt") else pagina
        return SimpleNamespace(conteudo=corpo.encode(), degrau="leve", url=url, copia_arquivada=False, tipo="text/html")
    m.escada = SimpleNamespace(buscar=buscar, ultimo_degrau="leve")
    m._velha_pela_pagina = lambda *a: False
    return m


def achar(m: MotorCanal, titulo: str, link: str, origem: str = "", **extra):
    return m._achado(m.cfg.fonte[0], Pista(titulo=titulo, link=link, origem=origem, extra=extra), 0)


def ficha(titulo: str, resumo: str = "", corpo: str = "", guia: str = "") -> str:
    ld = f'<script type="application/ld+json">{{"@context":"https://schema.org","@type":"HowTo","name":"Como aplicar no edital {guia}"}}</script>' if guia else ""
    return (f'<html><head><title>x</title><meta property="og:title" content="{titulo}"><meta property="og:description" content="{resumo}">{ld}</head>'
            f"<body><main><h1>{titulo}</h1><p>{resumo} {FUTURO}</p><p>{corpo}</p></main></body></html>")


@pytest.mark.parametrize("titulo,resumo,guia,cidade", [
    ("Guia para captar", "ONGs podem captar recursos", "Prefeitura Municipal de Aracati", "Aracati (CE)"),
    ("Edital Projetos culturais PNAB 2026 – Riversul/SP", "", "", "Riversul (SP)"),
    ("Propostas de OSCs registradas no CMDCA – Tangará da Serra/MT", "", "", "Tangará da Serra (MT)"),
    ("Fomento a eventos", "Órgão: Prefeitura de Aquiraz", "", "Aquiraz (CE)")])
def test_a_ficha_diz_a_cidade_de_fora(titulo, resumo, guia, cidade):
    metas = [{"og:title": titulo, "og:description": resumo}] + ([{"@type": "HowTo", "name": f"Como aplicar no edital {guia}"}] if guia else [])
    assert cidade_de_fora(cabecalho_da_pagina(metas)) == cidade


def test_o_lugar_marcado_na_ficha_do_farol_cultural_e_do_licitario():
    assert cidade_de_fora(cabecalho_da_pagina([{"og:title": "Edital de chamamento público"}], "quando 10/01 · onde Itambé · PR · valor"))
    assert cidade_de_fora(cabecalho_da_pagina([{"og:title": "Chamamento Público – Natal da Família – Coreaú 2026"}], "CE (Municipal) edital")) == "Coreaú (CE)"


@pytest.mark.parametrize("cabecalho,url", [
    ("Prefeitura Municipal de Anápolis", ""), ("Chamamento Público de Aparecida de Goiânia-GO", ""),                # Goiás entra sempre
    ("Prefeitura de Fortaleza", ""), ("Prefeitura Municipal de Belém", ""),                                            # a capital também
    ("Governo do Estado de Mato Grosso: chamamento público em Sinop/MT", ""),                                      # o do governo do estado
    ("Edital Fundo Social da empresa, projetos em Betim/MG", ""),                                                  # o privado
    ("Projetos sociais em Betim/MG, com registro no CMDCA. Inscrições até 11/01/2027Privado", ""),
    ("Prefeitura Municipal", "https://capitaai.com.br/captacao/edital-1-prefeitura-municipal-itu-j5rc9r"),          # pode ser Itumbiara
    ("Chamamento Público do Ministério da Cultura", "")])
def test_o_de_goias_o_nacional_a_capital_o_estadual_e_o_privado_ficam(cabecalho, url):
    assert cidade_de_fora(cabecalho, url) is None


def test_aracati_nao_entra_mais_como_brasil_e_o_edital_de_goias_e_o_nacional_entram(tmp_path):
    link = "https://capitaai.com.br/captacao/edital-pnab-2026-abc123"
    m = motor("site-capitaai", tmp_path, ficha("Edital PNAB 2026: guia", guia="Prefeitura Municipal de Aracati"))
    assert achar(m, "Edital PNAB 2026", link, uf="BR") is None
    assert any("lugar_da_pagina" in k for k in m._barradas_na_entrada)
    for guia in ("Prefeitura Municipal de Anápolis", "Ministério da Cultura"):
        assert achar(motor("site-capitaai", tmp_path, ficha("Edital 2026: guia", guia=guia)), "Edital PNAB 2026", link, uf="BR")


def test_o_endereco_que_ja_diz_a_prefeitura_nem_gasta_a_leitura(tmp_path):
    m = motor("site-capitaai", tmp_path, ficha("Edital"))
    assert achar(m, "Edital Chamamento Público 2026", "https://capitaai.com.br/captacao/edital-1-prefeitura-municipal-nova-independencia-prefe-ns3ai8") is None
    assert m.pedidos == []


def test_o_edital_de_conselho_municipal_do_capitaai_espera_a_decisao_da_titular(tmp_path):
    m = motor("site-capitaai", tmp_path, ficha("Edital de financiamento", guia="Prefeitura de Joinville / Conselho Municipal dos Direitos do Idoso (COMDI)"))
    assert achar(m, "Edital Chamamento 2026", "https://capitaai.com.br/captacao/edital-financiamento-direto-kxs1rr")


def test_a_ficha_vale_mesmo_quando_o_motor_seguiu_ate_o_documento_oficial(tmp_path):
    corpo = '<a href="https://exemplo.org.br/arquivos/edital-regulamento-2026.txt">Edital completo</a>'
    link = "https://alteditais.com.br/oportunidades/projetos-culturais-2026--1"
    m = motor("site-alteditais", tmp_path, ficha("Edital Projetos culturais PNAB 2026 – Riversul/SP", corpo=corpo), seguir=True)
    assert achar(m, "Edital Projetos culturais 2026", link) is None and len(m.pedidos) == 2
    m = motor("site-alteditais", tmp_path, ficha("Edital Projetos culturais 2026", corpo=corpo + " Território elegível: SC"), seguir=True)
    assert achar(m, "Edital Projetos culturais 2026", link) is None                      # o veto da página também lê a ficha
    assert any("vetos_pagina" in k for k in m._barradas_na_entrada)
    m = motor("site-alteditais", tmp_path, ficha("Edital Projetos culturais 2026", corpo=corpo + " Território elegível: Nacional"), seguir=True)
    assert achar(m, "Edital Projetos culturais 2026", link).link_oficial.endswith("regulamento-2026.txt")


@pytest.mark.parametrize("nome", ["site-capta", "site-conjunta"])
def test_o_continuo_sem_data_entra_e_o_que_nao_diz_prazo_continua_fora(nome, tmp_path):
    link = "https://exemplo.org.br/oportunidades/edital-de-apoio/"
    def pagina(t):
        return f"<html><body><main><h1>Edital de apoio</h1><p>{t}</p></main></body></html>"
    assert achar(motor(nome, tmp_path, pagina("As inscrições são recebidas em fluxo contínuo.")), "Edital de apoio a projetos", link)
    assert achar(motor(nome, tmp_path, pagina("Serviço de caráter contínuo e permanente.")), "Edital de apoio a projetos", link) is None
    assert achar(motor(nome, tmp_path, pagina("Apoio a projetos.")), "Edital de apoio a projetos", link) is None


def barra(nome: str, titulo: str = "", link: str = "", pagina: str = "") -> bool:
    lx = tomllib.loads((CONFIG / f"{nome}.toml").read_text(encoding="utf-8"))["lexico"]
    return any(MotorCanal._casa(_sem_acento(t), lx.get(c, []), _sem_acento(titulo)) for t, c in ((titulo, "vetos"), (link, "vetos_endereco"), (pagina, "vetos_pagina")) if t)


@pytest.mark.parametrize("nome,titulo,link", [
    ("site-alteditais", "pernambuco fomento soluções inovadoras e startups 2026", ""),
    ("site-alteditais", "Edital 07/2026 TJMG 1ª PTI comarca PTI adm fórum", ""),
    ("site-alteditais", "minas gerais chamamento organização de eventos técnico científicos 2026", ""),
    ("site-farol-cultural", "transartists dutchculture open call for artists 2027", ""),
    ("site-farol-cultural", "macdowell fellowship primavera verao 2027", ""),
    ("editais-do-brasil", "Fapes fomento à pesquisa no Espírito Santo", ""),
    ("editais-do-brasil", "elaboração de propostas de fomento", "https://editaisdobrasil.com/estudos/elaboracao-de-propostas-de-fomento"),
    ("editais-do-brasil", "patrocínio", "https://editaisdobrasil.com/editais/mg/patrocinio"),
    ("site-radar-editais-culturais", "Boom Festival 2027, seleção musical para os palcos", ""),
    ("site-licitario", "Fomento", "https://licitario.com.br/fomento"),
    ("site-fundingcalls", "AmplifyChange: funding page changed, check for new calls", ""),
    ("site-fundingcalls", "Grants", "https://fundingcalls.org/fr/embassy-grants"),
    ("site-capta", "Chamada de Projeto 2026", "https://capta.org.br/estrutura-do-projeto/anexos/")])
def test_o_que_a_verificacao_externa_sempre_descarta_nao_entra(nome, titulo, link):
    assert barra(nome, titulo, link)


@pytest.mark.parametrize("nome,titulo,link", [
    ("site-alteditais", "Edital de Fomento 2026 – Apoio a Eventos Científicos (3º período) – Funape", ""),           # é de Goiás
    ("editais-do-brasil", "Edital Facepe nº 36/2026 – Museus", "https://editaisdobrasil.com/oportunidade/edital-facepe-36-2026"),
    ("editais-do-brasil", "Chamamento público", "https://editaisdobrasil.com/diario-oficial/123"),
    ("site-licitario", "Edital Floresta Viva", "https://licitario.com.br/fomento/edital/floresta-viva-abc123"),
    ("site-fundingcalls", "Call for proposals: civil society in Brazil", "https://fundingcalls.org/calls/2500"),
    ("site-radar-editais-culturais", "PNAB Cristalina, Chamamento 01/2026, seleção de projetos", "")])
def test_o_edital_de_verdade_continua_entrando(nome, titulo, link):
    assert not barra(nome, titulo, link)


def test_o_edital_de_concurso_sai_pela_ficha_e_nao_pela_palavra_do_rodape():
    assert barra("editais-do-brasil", pagina="Prefeitura · Edital de Concurso Público Seção 3 · Edição 215 Cargos")
    assert not barra("editais-do-brasil", pagina="Chamamento público de projetos. Veja também: licitações, concursos e bolsas")
    assert barra("site-agente-cultural", pagina="Oportunidade: inscrições encerradas")
    assert not barra("site-agente-cultural", pagina="As inscrições serão encerradas em 30/01/2027")


def test_a_consulta_que_responde_vazia_nao_e_suspeita(tmp_path):
    m = motor("site-agente-cultural", tmp_path, "[]")
    f = next(x for x in m.cfg.fonte if x.tipo == "api")
    assert m._api(f) == [] and m._por_que_muda(f, []).startswith("vazia")
    m = motor("site-agente-cultural", tmp_path, '{"error": true, "data": "consulta recusada"}')
    try:
        m._api(f)
    except Exception:  # noqa: BLE001 — a resposta de erro é recusada antes: também não é «vazia»
        return
    assert m._por_que_muda(f, []).startswith("suspeita")


def test_a_outra_pagina_do_divulgador_nao_e_documento_oficial():
    def achados(link):
        return candidatos(f'<a href="{link}">Anexos do edital de apoio a projetos</a>', "https://capta.org.br/oportunidades/edital-x/", "Edital de apoio a projetos")
    assert achados("https://capta.org.br/estrutura-do-projeto/anexos/") == []
    assert achados("https://editaisdobrasil.com/download/edital") == []
    assert achados("https://capta.org.br/wp-content/uploads/2026/12/edital.pdf") and achados("https://fundacao.org.br/download/edital")


# 31/12/2026 (conferência dos filtros): o que os vetos novos barravam por engano
@pytest.mark.parametrize("metas,texto,titulo", [
    ([{"og:title": "Edital Instituto CPFL 2027: projetos culturais de todo o Brasil"}], "quando 30/01/2027 · onde Campinas · SP abrangência Nacional", ""),
    ([{"og:title": "Prêmio Brasil Criativo 2027", "og:description": "Aberto a associações de todo o Brasil"}], "onde Paraty · RJ", ""),
    ([{"og:title": "Prêmio Brasil Criativo 2027"}], "projetos para o público jovem · onde Paraty · RJ", ""),                       # só o lugar: nada diz prefeitura
    ([{"og:title": "Chamada Instituto Embraer 2027 - São José dos Campos/SP", "og:description": "Para organizações de todo o país que atendem público vulnerável"}], "", ""),
    ([{"og:title": "Edital Instituto Consulado da Mulher: municípios de todo o Brasil", "og:description": "Sede em Joinville/SC"}], "", ""),
    ([{"og:title": "Ministério da Cultura: chamamento público nacional para municípios e OSC", "og:description": "Evento em Ouro Preto/MG"}], "", ""),
    ([{"og:title": "Edital Fundação Empresa Viva 2027, em parceria com a Prefeitura de Betim/MG"}], "", ""),
    ([], "", "Edital do Instituto Viva: chamamento público de projetos no município de Joinville/SC"),
    ([{"og:title": "Chamamento público Itaipu Binacional: projetos de organizações de qualquer estado"}], "onde Foz do Iguaçu · PR", ""),
    ([], "", "MinC - chamamento público Cultura Viva. Teia em Aracruz/ES"),
    ([{"og:title": "Edital Rede Cerrado: associações de todas as regiões do país. Lei Aldir Blanc"}], "onde Diamantina · MG", ""),
    ([{"og:title": "Edital Rede Viva, para todas as unidades da federação: chamamento público"}], "onde Betim · MG", ""),
    ([{"og:title": "Chamamento público para organizações brasileiras"}], "onde Betim · MG", ""),
    ([{"og:title": "Edital Weg 2027. Atende escolas municipais"}], "onde Jaraguá do Sul · SC", ""),
    ([{"og:title": "Prefeitura de Itajaí/SC: chamamento público para OSC de todos os estados"}], "", "")])
def test_o_edital_privado_ou_nacional_com_sede_no_interior_de_outro_estado_entra(metas, texto, titulo):
    assert cidade_de_fora(cabecalho_da_pagina(metas, texto), "", titulo) is None


@pytest.mark.parametrize("metas,texto,cidade", [
    ([{"og:title": "Projetos culturais — MUNICIPIO DE ITAOCARA — FAROL"}], "onde Itaocara · RJ", "Itaocara (RJ)"),
    ([{"og:title": "Serviços de Proteção Social 2026 – Indaiatuba/SP"}], "Pular para o conteúdo inscrições até 10/12/2026Público Edital", "Indaiatuba (SP)"),
    ([{"og:title": "Edital PNAB 2026 – Riversul/SP", "og:description": "Recursos da Política Nacional Aldir Blanc, do Ministério da Cultura"}], "", "Riversul (SP)"),
    ([{"og:title": "Edital de projetos – Prefeitura de Tubarão/SC", "og:description": "Com apoio do Instituto Viva. Veja editais de todo o Brasil"}], "", "Tubarão (SC)"),
    ([{"og:title": "Secretaria de Cultura de Tangará da Serra/MT", "og:description": "Ministério da Cultura · PNAB · chamamento público"}], "", "Tangará da Serra (MT)"),
    ([{"og:title": "Lei Aldir Blanc Município de Itajaí/SC Ministério da Cultura: edital"}], "", "Itajaí (SC)"),
    ([{"og:title": "Edital de Chamamento Público nº 3/2026 do Município de Joinville/SC, gerido pelo Instituto Y"}], "", "Joinville (SC)"),
    ([{"og:title": "Edital Municipal de Cultura de Itajaí/SC, no âmbito nacional da PNAB"}], "", "Itajaí (SC)"),
    ([{"og:title": "Prefeitura de Itajaí/SC: projetos em todas as regiões do município"}], "", "Itajaí (SC)"),
    ([{"og:title": "Prefeitura de Itajaí/SC: pessoas de qualquer estado civil"}], "", "Itajaí (SC)")])
def test_a_prefeitura_do_interior_de_outro_estado_continua_fora(metas, texto, cidade):
    assert cidade_de_fora(cabecalho_da_pagina(metas, texto)) == cidade


def test_o_edital_de_instituto_entra_pelo_motor_de_verdade(tmp_path):
    f = "<html><head><title>x</title><meta property='og:title' content='Edital Instituto CPFL 2027: projetos culturais'></head><body><main>" \
        "<p>quando 30/01/2027 · onde Campinas · SP abrangência Nacional</p><p>Inscrições até 30/01/2027.</p></main></body></html>"
    assert achar(motor("site-farol-cultural", tmp_path, f), "Edital Instituto CPFL 2027: projetos culturais", "https://farolcultural.com.br/editais/instituto-cpfl-2027")


@pytest.mark.parametrize("nome,titulo,link", [
    ("editais-do-brasil", "Chamamento SEDS", "https://editaisdobrasil.com/editais/go/chamamento-seds-001-2027"),
    ("editais-do-brasil", "Edital SEDS 2027", "https://editaisdobrasil.com/editais/go/edital-seds-2027"),
    ("editais-do-brasil", "Edital do Instituto Viva", "https://editaisdobrasil.com/editais/sp/edital-instituto-viva"),
    ("site-alteditais", "Fundo de Cultura de Goiás: edital de residência artística", ""),
    ("site-alteditais", "Edital de apoio a longa metragem de produção de entidades culturais – Secult Goiás", ""),
    ("site-alteditais", "Chamada CNPq/MDS apoio a eventos técnicos de organizações sociais", ""),
    ("site-alteditais", "Chamada 007/2026 – Eventos Técnico-Científicos FAPEMIG", ""),
    ("site-farol-cultural", "Open Call Nacional: Prêmio de projetos culturais de associações", ""),
    ("site-alteditais", "Edital Funarte de residência artística 2027", ""),
    ("site-alteditais", "Edital Instituto Moreira Salles: residência artística para coletivos", ""),
    ("site-farol-cultural", "Open call for artists collectives and organizations in Brazil", ""),
    ("site-farol-cultural", "Edital de credenciamento de artistas e entidades culturais", "")])
def test_o_edital_bom_que_o_veto_novo_barrava_continua_entrando(nome, titulo, link):
    assert not barra(nome, titulo, link)


@pytest.mark.parametrize("nome,titulo", [
    ("site-alteditais", "sao paulo sp chamamento publico producao de longas metragens e obras seriadas 2026"),
    ("site-alteditais", "brasil fomento eventos cientificos e tecnologicos 2026"), ("site-alteditais", "goias chamamento publico residencia em saude 2026"),
    ("site-farol-cultural", "transartists dutchculture open call for palestinian artists in helsinki finland 2026"),
    ("site-farol-cultural", "dgartes ultima chamada para a open call contextile 2026"),
    ("site-farol-cultural", "Edital de Credenciamento de Artistas Culturais — FUNDACAO MUNICIPAL DE CULTURA- FUNDAC"),
    ("site-alteditais", "Edital de residência artística em Lisboa 2027"), ("site-farol-cultural", "Open call for visual artists in Berlin"),
    ("editais-do-brasil", "finep chamadas publicas de inovacao"), ("editais-do-brasil", "premio l oreal unesco abc para mulheres na ciencia")])
def test_o_ruido_que_motivou_o_veto_continua_barrado(nome, titulo):
    assert barra(nome, titulo)
