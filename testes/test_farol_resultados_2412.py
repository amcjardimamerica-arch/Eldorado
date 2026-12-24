"""24/12/2026 (titular: «vindo ainda buscar ativamente quando os resultados sairem e indicar em um alerta quais foram aprovados e qual
precisa fazer um recurso», R68): a busca ativa dos resultados. As páginas, as entidades, as pessoas e os números são inventados."""
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from eldorado.base.farol import resultados as R

HOJE, ONTEM = "2027-02-10", "2027-02-09"
URL = "https://exemplo.gov.br/editais/edital-05-2026-praca-viva"
CASO = {"id": "L1", "titulo": "Edital nº 05/2026 - Praça Viva de Cultura Popular", "orgao": "Secretaria de Cultura de Exemplo", "url": URL, "fim": "2027-01-20"}
ENCHE = "<p>Este edital apoia ações culturais em praças públicas do município, com inscrições pela internet e avaliação por uma comissão. </p>" * 3
CABECA = "<html><head><title>Edital 05/2026 - Praça Viva</title></head><body>"
MENU = "<nav><a href='/resultados'>Resultados</a><a href='/resultado-edital-05-2026-menu'>Resultado final 05/2026</a></nav>"
ABERTA = CABECA + MENU + "<h1>Edital 05/2026 - Praça Viva</h1>" + ENCHE + "<a href='edital.pdf'>Edital</a> <a href='/anexo.pdf'>Anexo VI - Formulário de recurso 05/2026</a></body>"


class Rede:
    def __init__(self, **paginas):
        self.paginas, self.pedidos = {}, []

    def por(self, url, corpo, status=200, tipo="text/html; charset=utf-8"):
        self.paginas[url] = (status, tipo, corpo if isinstance(corpo, bytes) else corpo.encode())
        return self

    def __call__(self, url):
        self.pedidos.append(url)
        return self.paginas.get(url, (404, "text/html", b""))


def _registro(*casos, hoje=ONTEM):
    return R.acompanhar({"casos": {}}, casos or [CASO], hoje)


def _com(extra):
    return ABERTA.replace("</body>", extra + "</body>")


def _depois(extra, caso=CASO, antes=ABERTA):
    """O caso lido ontem (a linha de base) e de novo hoje, com o que apareceu na página."""
    reg = _registro(caso)
    R.ler_caso(reg["casos"][caso["id"]], Rede().por(caso["url"], antes), ONTEM)
    assert not reg["casos"][caso["id"]].get("achados")
    R.ler_caso(reg["casos"][caso["id"]], Rede().por(caso["url"], extra if extra.startswith("<html") else _com(extra)), HOJE)
    return reg["casos"][caso["id"]].get("achados") or []


def test_a_ligacao_nova_vale_e_a_da_linha_de_base_nao_se_repete():
    reg = _registro()
    x = reg["casos"]["L1"]
    R.ler_caso(x, Rede().por(URL, ABERTA), ONTEM)
    assert not x.get("achados") and x["base"] and x["estado"] == "lida"        # o formulário de recurso e o menu não são resultado
    nova = Rede().por(URL, _com("<p><a href='/arq/lista.pdf'>Resultado preliminar da seleção - 10/02/2027</a></p>"))
    assert R.ler_caso(x, nova, HOJE) == 1
    (a,) = x["achados"]
    assert (a["tipo"], a["url"], a["visto_em"], a["data"]) == ("resultado_preliminar", "https://exemplo.gov.br/arq/lista.pdf", HOJE, HOJE)
    assert a["leitura"] == "nao_lido" and a["linhas"] == []                    # o documento deu 404: diz que não leu
    assert R.ler_caso(x, nova, "2027-02-11") == 0 and len(x["achados"]) == 1


def test_na_primeira_leitura_so_vale_quem_cita_o_edital_na_pagina_propria_dele():
    x = _registro()["casos"]["L1"]
    pag = _com("<a href='/a.pdf'>Resultado final do Edital 05/2026</a> <a href='/b.pdf'>Lista final dos selecionados</a>")
    assert R.ler_caso(x, Rede().por(URL, pag), HOJE) == 1 and x["achados"][0]["url"].endswith("/a.pdf")
    y = _registro()["casos"]["L1"]
    R.ler_caso(y, Rede().por(URL, _com("<a href='/b.pdf'>Lista final dos selecionados</a>")), HOJE)
    p = R.publicar({"casos": {"L1": y}})["resultados"]["L1"]                   # já estava lá e não cita o edital: fica para conferir, sem afirmar
    assert p["estado"] == "aguardando" and [c["url"] for c in p["conferir"]] == ["https://exemplo.gov.br/b.pdf"]


@pytest.mark.parametrize("extra", [
    "<a href='/resultados'>Resultados</a>", "<a href='/r2'>Resultados dos editais anteriores</a>", "<nav><a href='/r3'>Resultado final</a></nav>",
    "<a href='/r4'>Editais e resultados</a>", "<a href='/r5'>Recursos humanos</a>", "<a href='/r6'>Resultado do pregão eletrônico 05/2026</a>",
    "<a href='https://www.facebook.com/sharer?u=resultado-final'>Resultado final</a>", "<a href='/r7'>Critérios de julgamento</a>",
    "<a href='javascript:void(0)'>Resultado final</a>", "<a href='http://10.0.0.8/r'>Resultado final</a>"])
def test_a_ligacao_generica_nao_vale(extra):
    assert _depois(extra) == []


@pytest.mark.parametrize("extra", [
    "<a href='/a.pdf'>Resultado final do Edital 05/2025</a>", "<a href='/b.pdf'>Resultado final - Praça Viva 2025</a>", "<a href='/c.pdf'>Resultado final do Edital 04/2026</a>",
    "<a href='/uploads/2024/12/resultado-final.pdf'>Resultado final</a>", "<a href='/d'>Resultado do Prêmio Jovem Cientista</a>"])
def test_a_edicao_anterior_e_o_edital_vizinho_nao_valem(extra):
    assert _depois(extra) == []


def test_na_lista_de_editais_so_vale_a_ligacao_que_nomeia_o_edital():
    lista = {**CASO, "url": "https://exemplo.gov.br/editais"}
    antes = "<html><title>Editais</title><body>" + ENCHE + "</body>"
    achados = _depois(antes.replace("</body>", "<a href='/x.pdf'>Resultado final</a><a href='/y.pdf'>Resultado final do Edital 05/2026</a></body>"), lista, antes)
    assert [a["url"] for a in achados] == ["https://exemplo.gov.br/y.pdf"]


@pytest.mark.parametrize("texto,tipo", [
    ("Resultado preliminar", "resultado_preliminar"), ("Resultado Final após recursos", "resultado_final"), ("Homologação do resultado", "resultado_final"),
    ("Propostas habilitadas e inabilitadas", "habilitacao"), ("Homologação das inscrições", "habilitacao"), ("Resposta aos recursos", "recurso"),
    ("Prazo para recurso", "recurso"), ("Convocação para assinatura do termo", "convocacao"), ("Retificação do edital", "retificacao"), ("Resultado", "resultado"),
    ("Anexo III - Modelo de recurso", ""), ("Edital completo", ""), ("Resultado do processo seletivo de estagiários", "")])
def test_o_tipo_do_que_a_ligacao_anuncia(texto, tipo):
    assert R.tipo_da_ligacao(texto) == tipo


@pytest.mark.parametrize("texto,numeros", [
    ("Edital nº 05/2026", {(5, 2026)}), ("edital-05-2026.pdf", {(5, 2026)}), ("/editais/012_2026.pdf", {(12, 2026)}), ("10/02/2027", set()), ("/uploads/05/2026/x.pdf", set()),
    ("Lei 14.133/2021", set()), ("Portaria nº 12/2026 homologa o Edital 5/2026", {(5, 2026)}), ("Edital 7", {(7, 0)}), ("Edital nº 3, de 2026", {(3, 2026)})])
def test_o_numero_do_edital_nao_se_confunde_com_a_data_a_lei_e_a_pasta(texto, numeros):
    assert R._numeros(texto) == numeros


def test_o_clique_aqui_vale_pelo_que_vem_antes_dele():
    (a,) = _depois("<p>Resultado final da seleção: <a href='/z.pdf'>clique aqui</a></p>")
    assert a["tipo"] == "resultado_final" and a["titulo"] == "Resultado final da seleção"


DOC = """<html><body><h2>Propostas habilitadas</h2><table>
<tr><td>1</td><td>Associação dos Moradores do Bairro Inventado</td><td>12.345.678/0001-99</td><td>CPF 123.456.789-09</td><td>91,5</td></tr>
<tr><td>2</td><td>Instituto Lagoa Imaginária - Representante: Fulana de Tal Fictícia</td><td>80,0</td></tr></table>
<h2>Propostas inabilitadas</h2><table>
<tr><td>Centro Cultural Vento Sul</td><td>***.456.789-**</td><td>contato@ventosul.example</td></tr>
<tr><td>Beltrano da Silva Fictício</td><td>987.654.321-00</td></tr>
<tr><td>SICRANA INVENTADA 98765432100</td><td>98.765.432/0001-10</td></tr></table>
<p>As associações deverão conferir a lista. Sicrano de Tal, Rua 5, Centro de Exemplo.</p>
<p>Caberá recurso em cinco dias.</p></body></html>"""


def test_as_linhas_tem_a_entidade_e_nunca_a_pessoa_nem_o_cpf():
    reg = _registro()
    x = reg["casos"]["L1"]
    rede = Rede().por(URL, _com("<a href='/doc'>Resultado do Edital 05/2026</a>")).por("https://exemplo.gov.br/doc", DOC)
    R.ler_caso(x, rede, HOJE)
    (a,) = x["achados"]
    assert a["leitura"] == "lido" and a["tipo"] == "resultado_preliminar" and not a.get("a_conferir")     # o documento disse que cabe recurso
    t = "\n".join(a["linhas"])
    assert "Associação dos Moradores do Bairro Inventado" in t and "12.345.678/0001-99" in t and "(na lista: Propostas habilitadas)" in a["linhas"][0]
    assert "Instituto Lagoa Imaginária" in t and re.search(r"Centro Cultural Vento Sul.*na lista: Propostas inabilitadas", t)
    assert "CNPJ 98.765.432/0001-10" in t
    for fora in ("123.456.789", "456.789", "987.654", "98765432100", "Fulana", "Beltrano", "SICRANA", "Sicrano", "@", "deverão"):
        assert fora not in t, fora
    assert len(a["linhas"]) == 4 and all(len(li) <= 180 for li in a["linhas"])


def test_as_linhas_do_pdf_juntam_o_nome_partido_e_a_situacao_da_celula_de_baixo():
    t = "Associação Comunitária do\nVale Fictício\n12.345.678/0001-99\nInabilitada\nMaria Inventada\nHabilitada\nLIGA ESPORTIVA DO MORRO\n77,5\nCOMERCIAL FICTÍCIA LTDA"
    assert R.linhas_com_entidade(t) == ["Associação Comunitária do Vale Fictício | 12.345.678/0001-99 | Inabilitada", "LIGA ESPORTIVA DO MORRO | 77,5", "COMERCIAL FICTÍCIA LTDA"]
    assert R.linhas_com_entidade("INSTITUTO SONHO INVENTADO, CNPJ 11.222.333/0001-44, representado por sua presidente Fulana Fictícia, CPF 111.222.333-44") == [
        "INSTITUTO SONHO INVENTADO, CNPJ 11.222.333/0001-44"]
    muitas = R.linhas_com_entidade("\n".join(f"Associação Exemplo {i} " + "muito longa " * 30 + "inabilitada" for i in range(400)))
    assert len(muitas) == 300 and all(len(x) <= 180 and x.endswith("inabilitada") for x in muitas)


def test_o_pdf_e_lido_quando_ha_leitor_e_sem_texto_diz_que_nao_leu():
    pytest.importorskip("pypdfium2")
    corpo = _pdf("Resultado final homologado", "Associacao Vale Ficticio - Habilitada", "Fulano Inventado 111.222.333-44")
    x = _registro()["casos"]["L1"]
    pag = _com("<a href='/r.pdf'>Resultado do Edital 05/2026</a><a href='/s.pdf'>Convocação do Edital 05/2026</a>")
    rede = Rede().por(URL, pag).por("https://exemplo.gov.br/r.pdf", corpo, tipo="application/pdf").por("https://exemplo.gov.br/s.pdf", b"%PDF-1.4 vazio", tipo="application/pdf")
    R.ler_caso(x, rede, HOJE)
    por = {a["url"][-5:]: a for a in x["achados"]}
    assert por["r.pdf"]["tipo"] == "resultado_final" and por["r.pdf"]["linhas"] == ["Associacao Vale Ficticio - Habilitada"]
    assert por["s.pdf"]["leitura"] == "sem_texto" and por["s.pdf"]["linhas"] == []


def _pdf(*linhas):
    fluxo = ("BT /F1 12 Tf 50 750 Td 16 TL " + " ".join(f"({x}) Tj T*" for x in linhas) + " ET").encode("latin-1")
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            b"<</Length %d>>stream\n%s\nendstream" % (len(fluxo), fluxo), b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    saida, pos = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        pos.append(len(saida))
        saida += b"%d 0 obj%s\nendobj\n" % (i, o)
    x = len(saida)
    return saida + b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % p for p in pos) + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % x


def test_o_resultado_escrito_na_propria_pagina_vale_com_os_nomes():
    (a,) = _depois("<h3>Resultado final</h3><p>Associação Flor Imaginária</p><p>Fulano Inventado</p>")
    assert a["tipo"] == "resultado_final" and a["linhas"] == ["Associação Flor Imaginária"] and a["url"].startswith(URL + "#")
    assert _depois("<h3>Resultado final</h3><p>Será publicado em março.</p>") == []


def test_a_recusa_e_respeitada_e_nao_se_insiste_no_dia():
    irmao = {**CASO, "id": "L2", "titulo": "Edital nº 06/2026 - Horta Viva", "url": "https://exemplo.gov.br/editais/06"}
    verifica = {**CASO, "id": "L3", "url": "https://outro.example.org/edital"}
    morta = {**CASO, "id": "L4", "url": "https://morta.example.org/edital"}
    reg = _registro(CASO, irmao, verifica, morta)
    rede = Rede().por(URL, "proibido", 403).por(irmao["url"], "proibido", 403).por(verifica["url"], "<title>Just a moment...</title>Verify you are human")
    conta = R.rodar(reg, HOJE, 10, 1, rede, espera=0)
    assert conta["recusaram"] == 3 and conta["sem_pagina"] == 1
    assert sum("exemplo.gov.br" in u and "robots" not in u for u in rede.pedidos) == 1            # a segunda página do mesmo site nem foi pedida
    assert R.escolher(reg, HOJE, 10) == [] and len(R.escolher(reg, "2027-02-11", 10)) == 4
    p = R.publicar(reg)["resultados"]
    assert {i: x["estado"] for i, x in p.items()} == {"L1": "recusou", "L2": "recusou", "L3": "recusou", "L4": "sem_pagina"}
    assert all(x["lido_em"] is None and x["motivo"] for x in p.values())


def test_sem_leitura_o_estado_diz_que_nao_leu():
    p = R.publicar(_registro())["resultados"]["L1"]
    assert p["estado"] == "aguardando" and p["lido_em"] is None and p["motivo"] == "a página ainda não foi lida"

    def cai(url):
        raise TimeoutError
    for abrir, motivo in ((cai, "não abriu"), (Rede().por(URL, b"%PDF-1.4", tipo="application/pdf"), "arquivo do edital"), (Rede().por(URL, "<div id=app></div>"), "navegador")):
        x = _registro()["casos"]["L1"]
        R.ler_caso(x, abrir, HOJE)
        assert x["estado"] == "sem_pagina" and motivo in x["motivo"] and "lido_em" not in x and "base" not in x


def test_a_ordem_da_leitura_e_o_intervalo_de_cada_caso():
    aberto, sem_fim = {**CASO, "id": "A", "fim": "2027-06-01", "url": "https://a.example.org/x"}, {**CASO, "id": "S", "fim": None, "url": "https://s.example.org/x"}
    reg = _registro(CASO, aberto, sem_fim)
    for x in reg["casos"].values():
        x["tentado_em"] = "2027-02-05"
    assert R.escolher(reg, "2027-02-05", 9) == [] and R.escolher(reg, "2027-02-06", 9) == ["L1"]
    assert R.escolher(reg, "2027-02-12", 9) == ["L1", "A", "S"] and R.escolher(reg, "2027-02-12", 1) == ["L1"]


def test_sai_do_acompanhamento_em_240_dias_e_o_achado_fica():
    outro, sem_fim = {**CASO, "id": "L2", "url": URL + "2"}, {**CASO, "id": "L3", "fim": None, "url": URL + "3"}
    reg = _registro(CASO, outro, sem_fim)
    reg["casos"]["L1"]["achados"] = [{"tipo": "resultado_final", "titulo": "Resultado final", "url": "https://exemplo.gov.br/a.pdf", "visto_em": HOJE, "data": None, "linhas": ["Associação X"]}]
    R.acompanhar(reg, [CASO], "2027-02-10")                                       # o L2 e o L3 saíram da lista do site
    assert R.publicar(R.acompanhar(reg, [CASO], "2027-09-17"))["acompanhados"] == 3                # 240 dias depois do fim: ainda
    R.acompanhar(reg, [CASO], "2027-09-18")
    assert set(reg["casos"]) == {"L1", "L3"} and reg["casos"]["L1"]["fora_em"] == "2027-09-18"
    assert "L1" not in R.escolher(reg, "2027-09-18", 9)
    p = R.publicar(R.acompanhar(reg, [CASO], "2027-10-20"))                        # o L3, sem prazo, conta da saída da lista
    assert p["acompanhados"] == 0 and set(p["resultados"]) == {"L1"} and p["resultados"]["L1"]["achados"][0]["linhas"] == ["Associação X"]


def test_a_lista_vazia_do_site_nao_faz_ninguem_sumir_e_o_livro_reunido_leva_o_achado():
    reg = _registro()
    assert "sumiu_em" not in R.acompanhar(reg, [], HOJE)["casos"]["L1"]
    reg["casos"]["L1"]["achados"] = [{"tipo": "recurso", "titulo": "t", "url": "https://e.org/a"}]
    R.juntar(reg, {"L1": "L9"})
    assert list(reg["casos"]) == ["L9"] and reg["casos"]["L9"]["achados"]


def _site(rede, casos):
    editais = [{**c, "objeto": "não interessa"} for c in casos]
    rede.por("https://site.example.org/dashboard-dados.json", json.dumps({"enquadramento": [{"associacao": "associacao-secreta", "nome": "Associação Secreta", "editais": editais}]}))
    return rede.por("https://site.example.org/dados/farol.json", json.dumps({"casos": {c["id"]: {"resultado": "março", "recurso": "5 dias"} for c in casos}, "unidos": {}}))


def test_a_rotina_inteira_nao_diz_quem_se_inscreveu_e_grava_uma_vez_por_dia(tmp_path, capsys):
    fim = (date.today() - timedelta(days=20)).isoformat()
    outro = {**CASO, "id": "L2", "titulo": "Edital nº 06/2026 - Horta Viva", "url": "https://b.example.org/editais/06-2026", "fim": fim}
    um = {**CASO, "fim": fim}
    rede = _site(Rede().por(URL, ABERTA), [um, outro])
    saida = tmp_path / "v/farol_resultados.json"
    args = ["--site", "https://site.example.org/", "--saida", str(saida), "--minutos", "1"]
    assert R.principal(args, rede, 0) == 0
    texto = saida.read_text(encoding="utf-8")
    reg = json.loads(texto)
    assert set(reg["casos"]) == {"L1", "L2"}                                       # todas as oportunidades entram, sem distinção
    assert set(reg["casos"]["L1"]) <= {"id", "titulo", "orgao", "url", "fim", "desde", "base", "tentado_em", "lido_em", "estado", "motivo", "falhas", "achados", "pistas"}
    pub = R.publicar(reg)
    assert set(pub) == {"gerado_em", "acompanhados", "resultados"}
    assert set(pub["resultados"]["L1"]) == {"titulo", "fim", "lido_em", "estado", "motivo", "achados", "conferir"}
    for t in (texto, json.dumps(pub, ensure_ascii=False), capsys.readouterr().out):
        assert "ecreta" not in t.replace("Secretaria", "") and "inscri" not in t.lower()
    assert R.principal(args, rede, 0) == 0 and saida.read_text(encoding="utf-8") == texto            # nada novo hoje: não regrava
    reg["atualizado_em"] = "2026-01-01T00:00:00-03:00"
    reg["casos"]["L1"]["tentado_em"] = reg["casos"]["L1"]["lido_em"] = "2026-01-01"
    saida.write_text(json.dumps(reg), encoding="utf-8")
    R.principal(args, rede, 0)
    assert json.loads(saida.read_text(encoding="utf-8"))["atualizado_em"] > "2026-01-02"               # no outro dia, grava a data da leitura


def test_a_rotina_nunca_cai_e_nao_apaga_o_registro(tmp_path):
    saida = tmp_path / "r.json"
    args = ["--site", "https://site.example.org", "--saida", str(saida)]
    assert R.principal(args, Rede(), 0) == 0                                       # o site fora do ar
    saida.write_text("{quebrado", encoding="utf-8")
    assert R.principal(args, _site(Rede(), [CASO]), 0) == 0 and saida.read_text(encoding="utf-8") == "{quebrado"


def test_a_espera_por_dominio_e_a_do_robots(monkeypatch):
    esperas = []
    monkeypatch.setattr(R.time, "sleep", esperas.append)
    rede = Rede().por("https://a.example.org/robots.txt", "User-agent: *\nDisallow: /\nCrawl-delay: 7").por("https://a.example.org/x", "ok").por("https://b.example.org/x", "ok")
    ac = R.Acesso(rede, 3)
    assert ac("https://a.example.org/x")[0] == 200 and ac("https://b.example.org/x")[0] == 200         # R03: o robots alonga a espera, não impede
    assert 6 < esperas[0] <= 7 and 2 < esperas[1] <= 3


def test_o_fluxo_roda_tres_vezes_por_dia_fora_da_hora_cheia_e_grava_so_o_registro():
    yaml = pytest.importorskip("yaml")
    y = yaml.safe_load(Path(".github/workflows/farol-resultados.yml").read_text(encoding="utf-8"))
    gatilho = y.get("on") or y.get(True)
    minutos = [c["cron"].split()[0] for c in gatilho["schedule"]]
    assert len(minutos) == 3 and "0" not in minutos and "workflow_dispatch" in gatilho
    roda = "\n".join(p.get("run", "") for p in y["jobs"]["resultados"]["steps"])
    assert "python -m eldorado.base.farol.resultados --site" in roda and "git pull --rebase" in roda
    assert re.findall(r"git add (\S+)", roda) == [R.ARQUIVO]
