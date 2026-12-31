"""31/12/2026: a auditoria da sombra do novo Interceptador (R66, Fase 1). Os defeitos provados no estudo: o site alheio, a
notícia creditada à empresa errada, o voo repetido todo dia e a conferência que contava o «fale conosco» como atuação social.
Nada aqui liga o estudo à produção."""
import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest


def _modulo(nome: str):
    spec = importlib.util.spec_from_file_location(f"{nome}_3112", Path(f"estudos/{nome}.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


R = _modulo("interceptador_esg_radar")
S = _modulo("interceptador_esg_sombra")


def _x(cnpj, razao, fantasia="", natureza="2062", capital="9000000", dominio=""):
    return {"cnpj_basico": cnpj, "razao": razao, "fantasia": fantasia, "natureza": natureza, "capital_social": capital, "dominio_email": dominio}


COOP = "COOPERATIVA DE CREDITO DE LIVRE ADMISSAO "
U = R.Universo([
    _x("10000001", COOP + "DO CENTRO-SUL", "SICOOB CENTRO-SUL", "2143", "0"),
    _x("10000002", COOP + "DO ESTADO", "SICOOB CENTRO-OESTE BR", "2143", "0"),
    _x("10000003", COOP + "CENTRO BRASILEIRA", "SICOOB UNICENTRO BR", "2143", "0"),
    _x("10000004", COOP + "DO NORTE", "SICOOB UNICENTRO NORTE BRASILEIRO", "2143", "0"),
    _x("10000005", "CENTRAL DAS COOPERATIVAS", "SICOOB UNI", "2143", "0"),
    _x("10000006", "UNI CORRETORA DE SEGUROS LTDA", "SICOOB UNI CORRETORA"),
    _x("10000007", "UNIMED RIO VERDE COOPERATIVA DE TRABALHO MEDICO", "UNIMED RIO VERDE", "2143", "0"),
    _x("10000008", "COOPERATIVA ENGECRED", "SICOOB ENGECRED", "2143", "0"),
    _x("10000009", "FEDERACAO REGIONAL DAS UNIMEDS", "FEDERACAO CENTRO BRASILEIRA", "2143", "0"),
    _x("10000010", "CRV INDUSTRIAL LTDA", "", capital="204130000"),
    _x("10000011", "JAEPEL PAPEIS E EMBALAGENS S.A", "", capital="458679131")])


@pytest.mark.parametrize("trecho, certas", [
    ("As premiações foram patrocinadas pelas cooperativas Sicoob Centro-Sul e Sicoob UniCentro Br.", {"10000001", "10000003"}),
    ("O evento tem patrocínio do Sicoob UniCentro Norte Brasileiro.", {"10000004"}),
    ("O lançamento conta com o patrocínio da Central Sicoob Uni, em Goiânia.", {"10000005"}),
    ("O festival tem patrocínio da Jaepel, em Senador Canedo.", {"10000011"}),
    ("Os patrocinadores são: Jaepel, Sicoob Uni e Sicoob Engecred.", {"10000011", "10000005", "10000008"})])
def test_a_noticia_credita_so_a_empresa_que_ela_nomeia(trecho, certas):
    """«Sicoob Centro-Sul» creditava também a Sicoob Centro-Oeste, e «Sicoob Uni» a corretora de seguros de nome parecido."""
    assert R.empresas_no_trecho(U, trecho) == certas


@pytest.mark.parametrize("trecho", [
    "ampliar o conhecimento da população sobre a doação de órgãos. Para a Unimed Rio Verde, é motivo de reconhecimento",
    "“Nós tivemos mais apoio do que precisávamos”, contou o atleta da Corrida Sicoob Engecred",
    "O simpósio contará com 32 patrocinadores. O lançamento foi destaque na reunião da Federação Centro Brasileira, em Goiânia",
    "CRV Industrial promove palestras do Maio Amarelo com apoio da PRF em Goiás"])
def test_nao_e_patrocinio_a_doacao_de_orgaos_a_frase_seguinte_nem_o_apoio_da_policia(trecho):
    assert R.empresas_no_trecho(U, trecho) == set()


def test_o_achado_novo_usa_a_mesma_frase():
    it = {"fonte": "feed:x", "url": "https://jornal/1", "titulo": "Simpósio em Goiânia", "data": "Mon, 21 Dec 2026 10:00:00 GMT",
          "texto": "O encontro terá 32 patrocinadores. A reunião da Federação Centro Brasileira foi na sexta. O jantar tem patrocínio da Jaepel."}
    assert [a["cnpj_basico"] for a in R.achados_de([it], U)[0]] == ["10000011"]


def test_o_feed_com_linha_em_branco_ou_e_comercial_solto_e_lido():
    """O jornal respondia 200 e o feed contava zero: uma linha antes do «<?xml» ou um «&» solto derrubava a leitura inteira."""
    item = "<rss><channel><item><title>Arte %s Vida</title><link>https://j/1</link></item></channel></rss>"
    assert [i["titulo"] for i in R.itens_rss('\n\n<?xml version="1.0" encoding="ISO-8859-1"?>' + item % "&amp;")] == ["Arte & Vida"]
    assert [i["titulo"] for i in R.itens_rss('<?xml version="1.0"?>' + item % "&")] == ["Arte & Vida"]
    dentro = '<rss><item><title><![CDATA[Festa&nbsp;em Goiânia]]></title><link>https://j/2</link></item></rss>'
    assert R.itens_rss(dentro)[0]["titulo"].split() == ["Festa", "em", "Goiânia"]      # o texto protegido segue igual
    assert R.itens_rss("<html><body>página comum<br></body>") == []


def test_os_enderecos_que_sairam_do_ar_foram_trocados():
    assert R.FEEDS_GO["O Hoje"] == "https://ohoje.com/feed/" and R.FEEDS_GO["Goiás Agora"] == "https://goias.gov.br/feed/"
    assert R.SITES_EVENTOS["Sistema FIEG"] == "https://fieg.com.br/feed/"


def test_tomar_posse_nao_e_a_cidade_de_posse():
    base = {"tipo": "noticia", "trecho": "com patrocínio da Jaepel", "data_iso": "2026-12-01"}
    assert not S.P.prova_de_noticia_valida({**base, "titulo": "Presidente toma posse no clube"}, date(2026, 12, 31))
    assert S.P.prova_de_noticia_valida({**base, "titulo": "Festival em Posse reúne famílias"}, date(2026, 12, 31))


# ------------------------------------------------------------------------------------------------------------------ o site
def _freq(*empresas):
    S.FREQ.clear()
    for e in empresas:
        for t in set(S.P._tokens(e["razao"])) | set(S.P._tokens(e["fantasia"])):
            S.FREQ[t] = S.FREQ.get(t, 0) + 1


def test_o_palpite_pelo_nome_so_vale_com_a_prova_na_pagina(monkeypatch):
    """Rio Claro Minerals ganhava o site da operadora Claro: a palavra do palpite está sempre na página do palpite."""
    e = _x("20000001", "RIO CLARO MINERALS PESQUISA LTDA", dominio="gmail.com")
    _freq(e)
    pagina = {"https://www.claro.com.br": "<html>Claro: planos de celular. Instituto Claro.</html>"}
    monkeypatch.setattr(S, "buscar", lambda u, *a: (u, pagina[u]) if u in pagina else None)
    assert S.achar_site(e) is None
    pagina["https://www.claro.com.br"] = "<html>Contato · CNPJ 20.000.001/0001-10</html>"
    assert S.achar_site(e)[0] == "https://www.claro.com.br"
    pagina["https://www.claro.com.br"] = "<html>A Rio Claro Minerals Pesquisa Ltda atua em Goiás</html>"
    assert S.achar_site(e) is not None


def test_o_dominio_do_email_do_cadastro_e_tentado_mesmo_sem_o_nome(monkeypatch):
    """Laticínios Bela Vista declara o e-mail em piracanjuba.com.br: o domínio nunca era tentado, por não trazer o nome."""
    e = _x("20000002", "LATICINIOS BELA VISTA S.A.", "LATICINIOS BELA VISTA", dominio="piracanjuba.com.br.")
    _freq(e, e, e, e)
    monkeypatch.setattr(S, "buscar", lambda u, *a: (u, "<p>© Laticínios Bela Vista</p>") if u == "https://piracanjuba.com.br" else None)
    assert S.achar_site(e)[0] == "https://piracanjuba.com.br"
    contador = {**e, "dominio_email": "contabilidadex.com.br"}
    assert S.dominio_do_cadastro(contador) == "" and S.dominio_do_cadastro({**e, "dominio_email": "gmail.com"}) == ""
    monkeypatch.setattr(S, "buscar", lambda u, *a: (u, "<p>Outra firma do grupo</p>"))      # o domínio sem prova também não vale
    assert S.achar_site(e) is None


def test_o_voo_antigo_volta_uma_vez_so_e_o_lote_cobre_o_que_falta():
    """148 voos com site compartilhado voltavam todo dia e tomavam 37% das 400 empresas da rodada."""
    univ = [_x("30000001", "ALFA LTDA", dominio="grupo.com.br"), _x("30000002", "BETA LTDA", dominio="grupo.com.br"),
            _x("30000003", "GAMA LTDA", dominio="gama.com.br"), _x("30000004", "DELTA LTDA", dominio="gmail.com"),
            _x("30000005", "CLARO MINERALS", dominio="gmail.com"), _x("30000006", "EPSILON LTDA", dominio="epsilon.com.br")]
    voadas = {"30000001": {"provas": {"site": "https://grupo.com.br/"}}, "30000002": {"provas": {"site": "https://www.grupo.com.br"}},
              "30000003": {"provas": {}}, "30000004": {"provas": {}}, "30000005": {"provas": {"site": "https://claro.com.br"}},
              "30000006": {"provas": {"site": "https://www.epsilon.com.br"}}}
    assert S.a_refazer(univ, voadas) == {"30000001", "30000002", "30000003", "30000005"}
    assert S.site_em_duvida(univ[4], voadas["30000005"]) and not S.site_em_duvida(univ[5], voadas["30000006"])
    for v in voadas.values():
        v["regra"] = S.REGRA_DO_VOO
    assert S.a_refazer(univ, voadas) == set() and not S.site_em_duvida(univ[4], voadas["30000005"])
    assert S.tamanho_do_lote(400, 5910, date(2027, 1, 1)) == 1182 and S.tamanho_do_lote(400, 100, date(2027, 1, 5)) == 400


# ------------------------------------------------------------------------------------------------------------------ a medida
def test_o_fale_conosco_generico_nao_e_canal_de_projeto(tmp_path, monkeypatch):
    """A régua da titular é o canal de PROJETO; 31 empresas contavam como atuação social só pela página de contato."""
    for t in ("página de contato do site (genérica)", "atendimento@empresa.com.br (geral; não há canal específico para projetos)",
              "https://empresa.com.br/contato (comercial; sem canal específico de patrocínio)", "https://empresa.com.br/contato/"):
        assert S.canal_e_so_contato(t), t
    for t in ("Chamada Pública de Projetos Incentivados (empresa.com)", "grupo.prosas.com.br (Prosas)", 'instituto.com.br ("Quero apoiar")',
              "site: menu Fundo Social e Fale Conosco https://empresa.com.br/fale-conosco/"):
        assert not S.canal_e_so_contato(t), t
    pasta = tmp_path / "verificacao/empresas"
    pasta.mkdir(parents=True)

    def ficha(c, **campos):
        return {"cnpjs": [c + "000100"], "campos": {"pagina_esg": "não encontrado", **campos}}

    (pasta / "pesquisa-empresas-grupo-1-2026-11-18.json").write_text(json.dumps({"empresas": [
        ficha("40000001", canal_para_projeto="página de contato (genérica)"), ficha("40000002", canal_para_projeto="edital anual de projetos"),
        ficha("40000003", canal_para_projeto="página de contato (genérica)", instituto_ou_fundacao="Instituto próprio")]}), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert S.rotulos() == {"40000001": False, "40000002": True, "40000003": True}
    assert S.conferidas_desde(S.INICIO) == 0                  # a pesquisa de novembro é de antes da sombra
    (pasta / "pesquisa-empresas-grupo-4-2026-12-30.json").write_text(json.dumps({"empresas": [ficha("40000004")]}), encoding="utf-8")
    assert S.conferidas_desde(S.INICIO) == 1


def test_a_rodada_inteira_sem_o_site_alheio_e_com_o_nome_da_candidata(tmp_path, monkeypatch):
    """A rodada de ponta a ponta, sem rede: o voo antigo de site alheio não vira prova; a empresa sem razão social leva o nome
    fantasia e o aviso; as medidas dizem quantas foram conferidas desde o começo; os ativos a conferir vão com a amostra."""
    import csv
    import gzip
    campos = ["cnpj_basico", "razao", "fantasia", "capital_social", "natureza", "cnae", "municipio", "estabelecimentos_go", "inicio",
              "deducoes_sociais", "dominio_email"]
    univ = tmp_path / "u.csv.gz"
    with gzip.open(univ, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, campos, delimiter=";")
        w.writeheader()
        for x in (_x("50000001", "RIO CLARO MINERALS LTDA", dominio="gmail.com"), _x("50000002", "", "ECOVIAS MODELO", "", "0")):
            w.writerow({**x, "cnae": "0710301", "municipio": "9373", "estabelecimentos_go": "1", "inicio": "20100101", "deducoes_sociais": "{}"})
    pasta = tmp_path / "sombra"
    pasta.mkdir()
    antigo = {"em": "2026-12-25", "sinais": {"relatorio_sustentabilidade": True, "patrocinio_declarado": True}, "incentivos": {},
              "provas": {"site": "https://www.claro.com.br", "relatorio_sustentabilidade": {"url": "https://www.claro.com.br/r"}}}
    (pasta / "estado.json").write_text(json.dumps({"voadas": {"50000001": antigo}}), encoding="utf-8")
    (pasta / "radar.jsonl").write_text(json.dumps({"cnpj_basico": "50000002", "tipo": "noticia", "titulo": "Expoana em Anápolis", "url": "https://j/1",
                                                   "trecho": "com patrocínio da Ecovias Modelo", "data_iso": "2026-07-31", "em_goias": True}) + "\n",
                                       encoding="utf-8")

    class Hoje(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 31)

    monkeypatch.setattr(S, "date", Hoje)
    monkeypatch.setattr(S, "PASTA", pasta)
    monkeypatch.setattr(S, "UNIVERSO", univ)
    monkeypatch.setattr(S, "sancionados", set)
    monkeypatch.setattr(S, "buscar", lambda *a, **k: None)
    monkeypatch.setattr(S, "a_refazer", lambda *a: set())          # o voo antigo ainda não foi refeito
    monkeypatch.setattr(S, "FREQ", {})
    monkeypatch.setattr("sys.argv", ["sombra"])
    monkeypatch.chdir(tmp_path)
    assert S.main() == 0
    cand = {c["cnpj_basico"]: c for c in map(json.loads, (pasta / "candidatas.jsonl").read_text(encoding="utf-8").splitlines())}
    assert cand["50000002"]["classe"] == "patrocinador_ativo" and cand["50000002"]["razao"] == "ECOVIAS MODELO" and cand["50000002"]["cadastro_incompleto"]
    assert "site" not in cand.get("50000001", {}).get("provas", {}) and not cand.get("50000001", {}).get("nota", {}).get("sinais_proprios")
    med = json.loads((pasta / "medidas.json").read_text(encoding="utf-8"))
    assert med["rodadas"][-1]["site_por_palpite_sem_sinais"] == 1 and med["rodadas"][-1]["sem_cadastro_no_universo"] == 1
    assert med["criterios_da_troca"]["conferidas_no_chrome_desde_o_inicio_da_sombra"] == 0 and "antes da sombra" in med["criterios_da_troca"]["aviso"]
    amostra = json.loads((pasta / "amostra_chrome.json").read_text(encoding="utf-8"))
    assert [e["fantasia"] for e in amostra["ativos_sem_conferencia"]] == ["ECOVIAS MODELO"]


# -------------------------------------------------------------------------------- o que a revisão de 31/12/2026 achou (defeitos 36 a 39)
U2 = R.Universo([
    _x("60000001", "EQUATORIAL GOIAS DISTRIBUIDORA DE ENERGIA S.A.", "EQUATORIAL ENERGIA GOIAS", "2054"),
    _x("60000002", "CARAMURU ALIMENTOS S/A.", "CARAMURU ALIMENTOS S/A", "2054"),
    _x("60000003", "LATICINIOS BELA VISTA S.A.", "LATICINIOS BELA VISTA", "2054"),
    _x("60000004", "JAEPEL PAPEIS E EMBALAGENS S.A", "", "2054"),
    _x("60000005", "UNIMED GOIANIA COOPERATIVA DE TRABALHO MEDICO", "UNIMED GOIANIA", "2143", "0")])
EQUATORIAL, CARAMURU, BELA_VISTA, JAEPEL = "60000001", "60000002", "60000003", "60000004"


@pytest.mark.parametrize("trecho, certas", [
    # 36: o crédito em lista com pontos, a frase seguinte que diz quem são e a abreviação
    ("O festival de Goiânia conta com patrocinadores. Equatorial Goiás e Caramuru Alimentos estão entre eles.", {EQUATORIAL, CARAMURU}),
    ("Festa do Divino em Pirenópolis. Patrocínio: Laboratório Teuto. Apoio: Caramuru Alimentos. Realização: Equatorial Goiás.",
     {EQUATORIAL, CARAMURU}),
    ("Evento da APAE em Goiânia teve apoio da Cia. Equatorial Goiás", {EQUATORIAL}),
    ("Festival em Goiânia. Realização: Caramuru Alimentos.", {CARAMURU}),
    ("A feira tem patrocínio da Jaepel S.A. e da Equatorial Goiás", {JAEPEL, EQUATORIAL}),
    ("A feira tem patrocínio da Jaepel S.A., Equatorial Goiás e Caramuru Alimentos", {JAEPEL, EQUATORIAL, CARAMURU}),
    ("Festa em Goiânia. Patrocínio: Jaepel S.A. Apoio: Caramuru Alimentos.", {JAEPEL, CARAMURU}),
    ("O festival de Goiânia conta com patrocinadores. Equatorial Goiás e Caramuru Alimentos.", {EQUATORIAL, CARAMURU}),
    ("O festival de Goiânia conta com patrocinadores. A Equatorial Goiás e a Caramuru Alimentos apoiam o evento.", {EQUATORIAL, CARAMURU}),
    # 37: a doação do laticínio, a empresa na mesma lista do órgão público e o patrocínio que ela concede
    ("Laticínios Bela Vista faz doação de leite para 20 entidades de Goiânia", {BELA_VISTA}),
    ("Corrida solidária em Anápolis com apoio da Polícia Militar e da Equatorial Goiás", {EQUATORIAL}),
    ("Campanha em Goiânia com o apoio da PRF, Caramuru Alimentos e Equatorial Goiás", {EQUATORIAL, CARAMURU}),
    ("Projeto em Goiânia: patrocínio que a Equatorial Goiás concede a associações", {EQUATORIAL}),
    ("O projeto tem parceria com a Secretaria de Estado de Cultura (Secult) e a Equatorial Goiás", {EQUATORIAL}),
    ("Apoio: Prefeitura de Goiânia, Caramuru Alimentos, Equatorial Goiás. Informações: Jaepel", {CARAMURU, EQUATORIAL})])
def test_o_credito_de_patrocinio_continua_entrando(trecho, certas):
    assert R.empresas_no_trecho(U2, trecho) == certas
    it = {"fonte": "feed:x", "url": "https://jornal/2", "titulo": "Notícia de Goiânia", "data": "2026-12-20", "texto": trecho}
    novos = R.achados_de([it], U2)[0]
    assert {a["cnpj_basico"] for a in novos} == certas
    for a in novos:                                          # a prova guardada passa na reconferência de cada rodada da sombra
        assert a["cnpj_basico"] in R.empresas_no_trecho(U2, a["trecho"])


@pytest.mark.parametrize("trecho, certas", [
    ("O simpósio terá 32 patrocinadores. O lançamento foi na reunião da Equatorial Goiás e da Caramuru Alimentos", set()),
    ("A Equatorial Goiás abriu a semana. Patrocínio: Jaepel.", {JAEPEL}),
    ("O jantar teve patrocínio da Jaepel S.A. O lançamento foi na sede da Equatorial Goiás", {JAEPEL}),
    ("O evento terá patrocinadores. Equatorial Goiás e Procon discutem multa em Goiânia.", set()),
    ("A festa não tem patrocinadores. Jaepel e Caramuru Alimentos negam participação.", set()),
    ("A festa segue sem patrocinadores. Jaepel e Caramuru Alimentos.", set()),
    ("Evento com patrocínio da Jaepel S.A. Caramuru Alimentos fecha fábrica em Goiânia", {JAEPEL}),
    ("Com apoio do Governo de Goiás, a Equatorial Goiás inaugura subestação e linha", set()),
    ("Com apoio da Prefeitura, Caramuru Alimentos e Equatorial Goiás inauguram fábrica", set()),
    ("A obra teve apoio da Prefeitura e a Equatorial Goiás recebeu incentivos", set()),
    ("A Equatorial Goiás inaugurou a obra em parceria com a Prefeitura de Goiânia", set()),
    ("Unimed Goiânia faz campanha de doação de leite materno", set()),
    ("Unimed Goiânia faz doação de leite ao banco de leite da maternidade", set()),
    ("O atleta teve mais apoio do que a Equatorial Goiás esperava", set())])
def test_o_ruido_do_radar_continua_barrado(trecho, certas):
    assert R.empresas_no_trecho(U2, trecho) == certas


@pytest.mark.parametrize("goias", [R.GOIAS, S.P._GOIAS])
def test_a_cidade_de_posse_e_o_gentilico_contam_como_goias(goias):
    for t in ("Prefeitura de Posse recebe patrocínio", "Festa em Posse durante a semana", "evento na cidade de Posse", "Posse, no nordeste goiano",
              "Feira de Posse-GO", "prefeitura municipal de posse publica edital",
              "utilidade pública para associação religiosa de Posse", "Campeonato Goiano", "empresa goiana patrocina corrida",
              "moradores de Posse", "Hospital Municipal de Posse", "Associação dos Moradores de Posse", "Federação Goiana de Futebol", "a cooperativa é goiana"):
        assert goias.search(t), t
    for t in ("Presidente toma posse no clube", "cerimônia de posse da diretoria", "Procedimentos de Nomeação, Posse e Exercício", "flagrado em posse de documentos", "jogou em posse da bola",
              "o carro estava em posse dele", "festival em Goiana, Pernambuco", "Prefeitura de Goiana (PE) patrocina festa",
              "Goiana recebe fábrica da Jeep", "A fábrica chega a Goiana em março", "termo de Posse do diretor", "moradores de posse de documentos"):
        assert not goias.search(t), t


def test_a_fase_0_avisa_o_arquivo_da_receita_que_faltou(tmp_path, monkeypatch):
    """O estudo inteiro, sem rede: um arquivo «Empresas» veio sem uma das empresas. O resumo e o registro dizem quantas e quais, e
    o vínculo da entidade leva o nome dela."""
    import zipfile
    F = _modulo("interceptador_esg_fase0")

    def estab(b, fantasia, cnae="1099699"):
        c = [""] * 28
        c[0], c[3], c[4], c[5], c[10], c[11], c[19], c[20], c[27] = b, "1", fantasia, "02", "20100101", cnae, "GO", "9373", "x@empresa.com.br"
        return ";".join(c)

    conteudo = {
        "lucro_real.zip": "cnpj;ano;forma\n70000001000100;2025;LUCRO REAL\n70000002000100;2025;LUCRO REAL\n",
        "Estabelecimentos0.zip": "\n".join([estab("70000001", "JAEPEL"), estab("70000002", "SEM NOME"), estab("70000003", "INSTITUTO JAEPEL", "9430800")]),
        "Simples.zip": "",
        "Empresas0.zip": "70000001;JAEPEL PAPEIS E EMBALAGENS S.A;2054;10;458679131,00;05\n70000003;INSTITUTO JAEPEL;3999;16;0,00;05",
        "Empresas1.zip": ""}

    def baixar(origem, destino, tentativas=4):
        if not isinstance(origem, tuple):
            raise RuntimeError("sem o Anexo I")
        with zipfile.ZipFile(destino, "w") as z:
            z.writestr("dados.csv", conteudo[origem[1].rsplit("/", 1)[1]].encode("latin-1"))
        return destino

    monkeypatch.setattr(F, "baixar", baixar)
    monkeypatch.setattr(F, "descobrir", lambda: {"compartilhamentos": {}, "regime": [{"token": "t", "caminho": "/lucro_real.zip", "tamanho": 1}],
                                                 "cnpj": {"token": "t", "pasta": "/m", "arquivos": [k for k in conteudo if k != "lucro_real.zip"]}})
    monkeypatch.setattr("sys.argv", ["fase0", "--saida", str(tmp_path / "s"), "--tmp", str(tmp_path / "t"), "--pesquisa", str(tmp_path)])
    assert F.main() == 0
    resumo = json.loads((tmp_path / "s/resumo.json").read_text(encoding="utf-8"))
    assert resumo["etapas"]["empresas"] == {"lidas": 2, "sem_cadastro": 1, "faixa_sem_cadastro": ["70000002", "70000002"]}
    assert any("ATENÇÃO: 1 empresas sem razão" in x for x in resumo["registro"])
    assert json.loads((tmp_path / "s/entidades_ligadas.json").read_text(encoding="utf-8")) == [
        {"entidade": "70000003", "nome": "INSTITUTO JAEPEL", "mantenedora": "70000001"}]
    assert F.conta_das_empresas({"1": {"inicio": "2010"}, "2": {}}, {"1": ()})["sem_cadastro"] == 0     # a que não tem prova não conta


def test_o_interceptador_guarda_quais_enderecos_visitou(bancos, diario, tmp_path, monkeypatch):
    """Antes só ficava a quantidade: não dava para saber por que o endereço oficial não veio (só o endereço, R35; três no máximo)."""
    from eldorado.base.nucleo.eventos import ler
    from eldorado.motores.pilotos import interceptador as I
    it = I.Interceptador(bancos["biblioteca"], diario, I.Escada([], intervalo_padrao=0))
    urls = [f"https://orgao.go.gov.br/{n}/" + "x" * 300 for n in range(5)]
    monkeypatch.setattr(it, "_a1", lambda lv: urls, raising=True)
    monkeypatch.setattr(it, "_achado", lambda *a, **k: None)
    lv = I.Livro("L9", "Edital nº 7/2026", None, None, urls[0], "sem", None, {}, set())
    it.investigar(lv, [1])
    [reg] = [e for e in ler(tmp_path / "eventos") if e.tipo == "tentativa.registrada"]
    dados = json.loads(reg.dados["resultado"])
    assert dados["visitados"] == [u[:200] for u in urls[:3]] and dados["enderecos"] == 5


@pytest.mark.parametrize("trecho,quantas", [
    ("O evento é gratuito, sem fins lucrativos, e conta com patrocinadores. Equatorial Goiás e Caramuru Alimentos.", 2),
    ("O evento não cobra ingresso e tem patrocinadores. Equatorial Goiás e Caramuru Alimentos.", 2),
    ("O festival de Goiânia conta com patrocinadores. Equatorial Goiás e Caramuru Alimentos são os principais.", 2),
    ("Patrocinadores: Jaepel S.A. Caramuru Alimentos S.A. Equatorial Goiás.", 3),
    ("O festival não tem patrocinadores. Equatorial Goiás e Caramuru Alimentos.", 0),
    ("Patrocínio: Jaepel S.A. Equatorial Goiás discute multa com a Aneel.", 1),
])
def test_a_negacao_de_outra_coisa_nao_tira_o_patrocinador(trecho, quantas):
    assert len(R.empresas_no_trecho(U2, trecho)) == quantas
