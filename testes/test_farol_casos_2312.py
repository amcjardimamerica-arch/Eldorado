"""R68 (titular, 23/12/2026: «O eldorado tem uma segunda parte que é o farol de alexandria […] finalize ele no sistema atual»):
o Farol decide, prepara e acompanha cada caso; os dados da associação ficam só no navegador dela."""
import base64
import io
import json
import re
import shutil
import sqlite3
import subprocess
import tomllib
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from eldorado.base.cartorio.leis import acompanhar
from eldorado.base.farol import casos as F
from eldorado.base.farol import normas as N

PAGINA = Path("eldorado/base/painel/pagina")
HOJE = "2026-12-23"
EDITAL = {"id": "L1", "titulo": "Edital de cultura <do bairro> & região", "orgao": "Instituto Exemplo", "fim": "2027-02-01", "valor": "R$ 50 mil", "url": "https://exemplo.org.br/edital",
          "classe": "apta"}


def _caso(**muda):
    base = {"emenda": False, "esfera": "privada", "publica": False, "areas": ["cultura"], "territorio": "todo o Brasil", "aceita": "aceita associações", "lido": True, "condicoes": [],
            "anos": 2, "documentos": F.exigidos("estatuto e CNPJ; projeto detalhado; orçamento", "certidão federal", False), "leis": [], "contas": None, "historico": {"livros": 3, "edicoes": []}}
    return {**base, **muda}


PERFIL = {"razao_social": "Associação de Teste", "cnpj": "00.000.000/0000-00", "fundada_em": "1990-01-10", "endereco": "Rua A", "municipio": "Goiânia", "uf": "GO", "representante": "Fulano",
          "cargo": "Presidente", "email": "a@b.c", "telefone": "1", "areas": ["cultura"], "equipe": "3 pessoas", "estrutura": "sede", "registros": {},
          "experiencias": [{"ano": "2025", "texto": "Festival", "area": "cultura", "financiador": "Instituto Exemplo"}] * 3}
PROJETO = {"id": "p1", "nome": "Praça viva", **{k: "texto" for k in ("diagnostico", "publico", "objetivo", "especificos", "metas", "cronograma", "equipe", "monitoramento", "sustentabilidade")},
           "orcamento": "Som | 2 | 1.500,00"}


def _roda(caso=None, est=None, c=None, e=None):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina: a decisão é conferida onde ele existe")
    est = {"perfil": {"areas": [], "experiencias": [], "registros": {}}, "docs": {}, "projetos": [], **(est or {})}
    pedido = {"e": e or EDITAL, "caso": caso or _caso(), "prm": F.para_a_pagina(), "est": est, "c": c or {}, "hoje": HOJE}
    r = subprocess.run(["node", "testes/farol_logica.cjs"], input=json.dumps(pedido), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:800]
    return json.loads(r.stdout)


def _pronto():
    docs = {i: {"tem": True} for i in ("estatuto", "ata_eleicao", "cnpj")} | {"certidao_federal": {"tem": True, "vence_em": "2027-03-01"}}
    return {"perfil": PERFIL, "docs": docs, "projetos": [PROJETO]}


def test_os_documentos_dizem_de_onde_vem_a_exigencia():
    lidos = {d["id"]: d for d in F.exigidos("Entidade sem fins lucrativos com estatuto registrado e CNPJ ativo há 2 anos", "Certidões negativas de débitos federais", False)}
    assert lidos["estatuto"]["origem"] == "edital" and "estatuto registrado" in lidos["estatuto"]["base"] and lidos["certidao_federal"]["origem"] == "edital"
    publica = {d["id"]: d for d in F.exigidos("", "", True)}
    assert publica["ata_eleicao"] == {"id": "ata_eleicao", "origem": "lei", "base": "Lei 13.019/2014, artigo 34, inciso V"} and "decl_impedimentos" in publica
    assert next(d for d in F.exigidos("coletivos sem CNPJ, com estatuto", "", False) if d["id"] == "cnpj")["origem"] == "costume"      # «sem CNPJ» não é exigir
    longa = "Podem concorrer empreendedores individuais, empresas, organizações da sociedade civil, coletivos e grupos informais que tenham CNPJ"
    assert F.exigidos(longa, "", False)[2]["base"].split()[0] in longa.split()                    # o trecho começa em palavra inteira
    assert {d["origem"] for d in F.exigidos("proposta em inglês", "", False)} == {"costume"}      # nada citado: o conjunto usual, dito como tal


def test_a_exigencia_que_elimina_prevalece_e_o_que_falta_conferir_nao_vira_sim():
    r = _roda(_caso(anos=2), {**_pronto(), "perfil": {**PERFIL, "fundada_em": "2026-01-01"}})
    assert r["av"]["portao"]["eliminado"] and r["av"]["cor"] == "vermelho" and r["cs"]["decisao"] == "descartar"
    r = _roda(_caso(territorio="", condicoes=[{"id": "cmdca", "nome": "registro no Conselho da Criança (CMDCA)"}]), _pronto(), {"projeto": "p1"})
    assert len(r["av"]["portao"]["conferir"]) == 2 and r["cs"]["decisao"] == "regularizar antes"
    r = _roda(_caso(lido=False), _pronto(), {"projeto": "p1"})                                     # sem a leitura na página oficial, não se decide
    assert [x["id"] for x in r["av"]["portao"]["conferir"]] == ["leitura"] and r["cs"]["decisao"] == "regularizar antes"
    marca = {"projeto": "p1", "conferidos": {"territorio": True, "cond_cmdca_0": True}}            # só a marca dela resolve
    assert _roda(_caso(territorio="", condicoes=[{"id": "cmdca", "nome": "x"}]), _pronto(), marca)["cs"]["decisao"] == "concorrer"


def test_a_nota_e_explicada_e_sobe_com_o_que_depende_da_associacao():
    cheio = _roda(None, _pronto(), {"projeto": "p1"})
    assert cheio["av"]["nota"] == 100 and cheio["av"]["cor"] == "verde" and not cheio["av"]["faltam"] and cheio["etapas"]["pronto"]
    vazio = _roda()
    assert vazio["av"]["cor"] == "cinza" and vazio["av"]["possivel"] > vazio["av"]["nota"] and vazio["av"]["sobe"]      # sem perfil não há cor
    assert sum(d["pontos"] for d in cheio["av"]["dims"]) == pytest.approx(100) and all(d["porque"] for d in cheio["av"]["dims"])
    assert sum(F.parametros()["pesos"].values()) == 100


def test_a_certidao_vale_no_dia_do_envio_nao_no_da_emissao():
    est = _pronto()
    est["docs"]["certidao_federal"] = {"tem": True, "vence_em": "2027-01-15"}                    # vale hoje, mas vence antes do prazo
    falta = _roda(None, est, {"projeto": "p1"})["av"]["faltam"]
    assert [d["id"] for d in falta] == ["certidao_federal"] and "antes do prazo" in falta[0]["porque"]
    est["perfil"], est["docs"]["ata_eleicao"] = {**PERFIL, "mandato_fim": "2027-01-10"}, {"tem": True}
    r = _roda(_caso(documentos=F.exigidos("ata de eleição", "", False)), est, {"projeto": "p1"})
    assert any(d["id"] == "ata_eleicao" and "mandato" in d["porque"] for d in r["av"]["faltam"])


def test_o_conselho_tem_sete_posicoes_e_a_neutra_decide():
    a, b = _roda(None, _pronto()), _roda(None, _pronto())
    nomes = [p["nome"] for p in a["cs"]["posicoes"]]
    assert nomes == ["Extremamente pessimista", "Pessimista", "Levemente pessimista", "Neutro (ponderador)", "Levemente otimista", "Otimista", "Extremamente otimista"]
    assert all(p["pontos"] for p in a["cs"]["posicoes"]) and a["cs"]["decisao"] in a["cs"]["posicoes"][3]["pontos"][0] and a["cs"] == b["cs"]
    assert len({p["cadeira"] for p in a["cs"]["posicoes"]}) == 7 and a["cs"]["parametros"] and a["cs"]["mitigacao"]


def test_os_documentos_saem_em_word_e_o_que_falta_fica_marcado():
    from xml.dom import minidom
    r = _roda(_caso(publica=True, esfera="municipal", documentos=F.exigidos("", "", True)), {"perfil": {**PERFIL, "cnpj": ""}, "projetos": [PROJETO]}, {"projeto": "p1"})
    pecas = {p["nome"]: p for p in r["pecas"]}
    assert "RASCUNHO - Plano de trabalho" in pecas and pecas["RASCUNHO - Plano de trabalho"]["pendencias"] == ["CNPJ"]
    assert [p["pasta"][:2] for p in r["pecas"]] == ["00", "01", "02", "03", "04", "04", "04", "05", "06", "07"]
    for p in r["pecas"]:
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(p["docx"])))
        assert z.testzip() is None and {"word/document.xml", "word/styles.xml", "[Content_Types].xml"} <= set(z.namelist())
        for n in z.namelist():
            minidom.parseString(z.read(n))                                                       # o título com < e & não quebra o arquivo
        texto = z.read("word/document.xml").decode()
        assert not re.search(r"\bIA\b|inteligência artificial|undefined|NaN|\[object", texto), p["nome"]
    assert "Plano de trabalho" in {p["nome"] for p in _roda(None, _pronto(), {"projeto": "p1"})["pecas"]}      # completo: sem a marca de rascunho


def test_os_prazos_do_preparo_e_das_contas():
    r = _roda(None, _pronto())
    assert not r["cron"]["curto"] and r["cron"]["marcos"][-1]["em"] == "2027-01-31" and r["cron"]["marcos"][0]["em"] == "2027-01-11"
    curto = _roda(None, _pronto(), None, {**EDITAL, "fim": "2026-12-30"})["cron"]
    datas = [m["em"] for m in curto["marcos"]]
    assert curto["curto"] and datas == sorted(datas) and HOJE <= datas[0] and datas[-1] <= "2026-12-30"
    assert _roda(None, _pronto(), None, {**EDITAL, "fim": None})["cron"] is None                  # sem data, ela escolhe o dia
    ct = _roda(_caso(publica=True, esfera="federal"), _pronto(), {"execucao": {"inicio": "2027-01-01", "fim": "2028-06-30"}})["contas"]
    assert {x["nome"]: x["em"] for x in ct}["Prestação de contas final"] == "2028-09-28" and any(x["em"] == "2028-01-31" for x in ct)
    assert r["orc"]["total"] == 4250 and r["orc"]["incompletas"] == 1 and r["recusou"]


def test_o_caso_nasce_dos_livros_abertos_e_emenda_so_informa(tmp_path):
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript("CREATE TABLE t(id, titulo, uf, abrangencia, inscricao_fim, link_oficial, orgao, area_d, esfera);CREATE TABLE veredito(livro_id, decisao, motivo, origem);"
                      "CREATE TABLE livro(id, titulo, link_oficial, link_divulgacao, situacao);CREATE TABLE livro_dados(livro_id, inscricao_fim);"
                      "CREATE TABLE certidao(livro_id, item, valor, situacao);")
    con.executemany("INSERT INTO t VALUES (?, ?, 'GO', 'estadual', '2027-02-01', ?, ?, ?, ?)", [
        ("A", "Chamamento público para termo de fomento em cultura", "https://a.go.gov.br/1", "Secretaria", "Cultura", "municipal"),
        ("B", "Emenda parlamentar federal para esporte", "https://b.gov.br/2", "Câmara", "Esporte", "federal"),
        ("C", "Destinação de penas pecuniárias a entidades", "https://c.jus.br/3", "Tribunal de Justiça", "", "estadual")])
    linhas = con.execute("SELECT * FROM t").fetchall()
    ed = [{"id": r["id"], "titulo": r["titulo"], "orgao": r["orgao"], "url": r["link_oficial"], "motivos": ["vale para Goiás"], "condicoes": [], "iguais": []} for r in linhas]
    leis = [{"id": "lei-13019-2014", "tema": "parcerias_e_fomento", "situacao": "monitorar"}, {"id": "decreto-8726-2016", "tema": "parcerias_e_fomento", "situacao": "monitorar"}]
    c = F.montar(con, [{"editais": ed}], linhas, {"A": {"Requisitos": "estatuto"}}, leis, HOJE)
    assert c["A"]["publica"] and c["A"]["anos"] == 1 and c["A"]["areas"] == ["cultura"] and c["A"]["leis"] == ["lei-13019-2014"] and not c["A"]["emenda"]
    assert c["B"]["emenda"] and not c["C"]["publica"] and "Juízo" in c["C"]["contas"]["onde"]
    assert F.areas("agricultura e carta de crédito") == []                                        # «agricultura» não é cultura
    h = F.historico_da_biblioteca(con, HOJE)
    assert h["editais_lidos"] == 0 and set(h["regimes"]) == {"data_marcada", "sem_data", "encerrada"}


def test_a_lei_que_muda_de_redacao_avisa_e_o_texto_nao_e_guardado(tmp_path):
    b = sqlite3.connect(":memory:")
    b.execute("CREATE TABLE lei(id TEXT, esfera TEXT, numero TEXT, ementa TEXT, situacao TEXT, link_oficial TEXT, atualizada_em TEXT)")
    b.execute("INSERT INTO lei VALUES ('L1', 'federal', 'Lei 1', 'x', 'monitorar', 'https://p/1', '2026-10-22')")
    corpo = "<html><head><title>{t}</title></head><body><p>Art. 1º " + "A organização presta contas. " * 40 + "{m}</p></body></html>"
    emitir = type("D", (), {"emitir": lambda *a: None})()
    pag = {"v": corpo.format(t="a", m="")}
    for dia, v, esperado in ((1, corpo.format(t="a", m=""), []), (9, corpo.format(t="outro desenho", m=""), []), (17, corpo.format(t="a", m="Prazo de 60 dias."), ["Lei 1: a redação mudou"])):
        pag["v"] = v
        assert acompanhar(b, emitir, lambda u: pag["v"], datetime(2027, 1, dia, tzinfo=timezone.utc), normas=str(tmp_path))["mudaram"] == esperado
    guardado = (tmp_path / N.ARQUIVO).read_text(encoding="utf-8")
    assert json.loads(guardado)["L1"]["mudou_em"] == "2027-01-17" and "presta contas" not in guardado and len(guardado) < 300      # R35
    assert N.impressao("<p>uma lista de links</p>") is None


def test_nada_da_associacao_vai_ao_site_nem_sai_do_navegador():
    js = (PAGINA / "farol.js").read_text(encoding="utf-8")
    assert re.findall(r"fetch\((.{20})", js) == ['"dados/farol.json?t=', '"dados/farol_preparo'] and "XMLHttpRequest" not in js and "sendBeacon" not in js
    publicado = json.dumps(F.para_a_pagina(), ensure_ascii=False) + Path("config/farol.toml").read_text(encoding="utf-8")
    assert not re.search(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}", publicado + js)
    assert "Fica só neste navegador" in js and "Não digite CPF" in js
    prm = tomllib.loads(Path("config/farol.toml").read_text(encoding="utf-8"))
    assert all(d["emitir"].startswith("https://") for d in prm["documento"] if "emitir" in d) and "perfil" not in prm


def test_as_telas_do_farol_estao_ligadas_e_nao_esperam_credencial():
    from eldorado.base.painel.dados import VERSIONADOS
    h = (PAGINA / "dashboard.html").read_text(encoding="utf-8")
    assert "FAROL_AI_API_KEY" not in h and '<script src="farol.js">' in h and 'href="farol.css"' in h and {"farol.js", "farol.css"} <= set(VERSIONADOS)
    for f in ("Farol.resumo()", "Farol.fila()", "Farol.selo(e.id)", "Farol.documentos()", "Farol.biblioteca(", "Farol.iniciar("):
        assert f in h, f
    js = (PAGINA / "farol.js").read_text(encoding="utf-8")
    assert "Eldorado0" not in js and "FAROL_AI" not in js


# ---- 24/12/2026: os defeitos que a simulação com editais reais mostrou («Veja alguns testes se roda de forma satisfatória»)
def test_o_registro_que_falta_elimina_e_o_nao_informado_so_pede_conferencia():
    cond = [{"id": "cmas", "nome": "inscrição no Conselho de Assistência Social (CMAS)"}]
    com = lambda r: _roda(_caso(condicoes=cond), {**_pronto(), "perfil": {**PERFIL, "registros": r}}, {"projeto": "p1"})  # noqa: E731
    assert com({"cmas": "nao"})["cs"]["decisao"] == "descartar" and com({"cmas": "nao"})["av"]["cor"] == "vermelho"
    assert com({})["cs"]["decisao"] == com({"cmas": False})["cs"]["decisao"] == "regularizar antes"
    assert com({"cmas": "tem"})["cs"]["decisao"] == com({"cmas": True})["cs"]["decisao"] == "concorrer"       # a marca antiga continua valendo


def test_a_condicao_de_registro_pede_o_comprovante_e_o_cneas_entra():
    cond = F._com_o_cneas([{"id": "cmas", "nome": "inscrição no CMAS"}], "regularidade fiscal, inscrição no CMAS e no CNEAS")
    assert [c["id"] for c in cond] == ["cmas", "cneas"] and len(F._com_o_cneas(cond, "CNEAS")) == 2
    assert F._com_o_cneas([], "inscrição no CNEAS, se houver") == []
    assert {"conselho", "cneas"} <= {d["id"] for d in F.exigidos("OSC conforme Lei 13.019", "", True, condicoes=cond)}


def test_o_cadastro_do_ministerio_publico_pede_a_declaracao_dele_e_nao_a_do_artigo_39():
    mpt = "CNPJ ativo, atos constitutivos, certidões FGTS/tributárias/trabalhistas, declaração de não parentesco, termo de adesão"
    ids = {d["id"] for d in F.exigidos(mpt, "", False, judicial=True)}
    assert {"certidao_federal", "certidao_estadual", "certidao_municipal", "cndt", "crf_fgts", "ata_eleicao", "decl_parentesco"} <= ids and "decl_impedimentos" not in ids
    assert {"certidao_federal", "cndt"} <= {d["id"] for d in F.exigidos("inexistência de débitos previdenciários e trabalhistas", "", False)}
    r = _roda(_caso(judicial=True, documentos=F.exigidos(mpt, "", False, judicial=True)), _pronto(), {"projeto": "p1"})
    d = [p for p in r["pecas"] if p["pasta"].startswith("04")]                                     # a manchete não vale como nome do edital
    assert [p["nome"] for p in d] == ["RASCUNHO - Declaração de não parentesco"] and d[0]["pendencias"] == ["nome e número do edital"]


def test_a_parceria_publica_sai_com_as_tres_declaracoes_e_o_papel_da_associacao():
    r = _roda(_caso(publica=True, esfera="municipal", documentos=F.exigidos("", "", True)), _pronto(), {"projeto": "p1", "nome_edital": "Edital de Chamamento Público nº 6/2026"})
    d = {p["nome"]: zipfile.ZipFile(io.BytesIO(base64.b64decode(p["docx"]))) for p in r["pecas"]}
    texto = lambda n, parte="document": d[n].read(f"word/{parte}.xml").decode()  # noqa: E731
    assert sum(p["pasta"].startswith("04") for p in r["pecas"]) == 3
    assert "servidor ou empregado público" in texto("Declaração sobre dirigentes e relação nominal") and "Identidade, órgão emissor e CPF" in texto("Declaração sobre dirigentes e relação nominal")
    assert "Recurso pedido neste edital" in texto("Plano de trabalho") and "R$ 3.000,00" in texto("Plano de trabalho")
    assert "ou que as contratará" not in texto("Declaração sobre instalações e condições materiais")       # a declaração afirma uma situação só
    assert "nº 6/2026" in texto("Declaração de ausência de impedimentos") and "Assina" in texto("Plano de trabalho")
    for n in d:                                                                                             # timbre e folha numerada em todos
        assert "Associação de Teste" in texto(n, "header1") and "NUMPAGES" in texto(n, "footer1") and "PAGE" in texto(n, "footer1")
        assert 'r:id="rId3"' in texto(n) and "header1.xml" in d[n].read("word/_rels/document.xml.rels").decode()


def test_o_endereco_oficial_diz_de_quem_e_o_edital():
    from eldorado.base.painel.enquadramento import orgao_do_endereco as o
    assert o("https://www.mpf.mp.br/go/x", "Tribunal de Justiça do Estado de Goiás (Corregedoria-Geral)") == "Ministério Público Federal"
    assert o("https://www.prt18.mpt.mp.br/y", "Ministério Público Federal — chamamentos") == "Ministério Público do Trabalho"
    assert o("https://mpt.mp.br/y", "Ministério Público do Trabalho em Goiás (PRT 18ª Região)").endswith("(PRT 18ª Região)")
    assert o("https://exemplo.org.br/?u=mpf.mp.br", "Instituto") == "Instituto" and o(None, "") == ""


def test_a_pagina_que_so_tem_o_timbre_em_letras_vai_ao_ocr():
    pdf = pytest.importorskip("eldorado.motores.leitura.pdf")
    timbre = "Prefeitura de Exemplo\nSecretaria Municipal de Assistência Social e Cidadania\nPágina: {} de 6"
    textos = [timbre.format(i) for i in (1, 2, 3, 4)] + [timbre.format(5) + "\nDos requisitos: um ano de existência e certidões.", timbre.format(6)]
    assert pdf._so_timbre(textos, {1, 2, 3, 4, 5}) == [1, 2, 3, 4]                                  # a 5 tem corpo; a 6 não tem imagem
    assert pdf._so_timbre(textos[:2], {1, 2}) == []                                                 # documento curto: o repetido pode ser o conteúdo


def test_o_verde_e_so_sem_pendencia():
    """24/12/2026: o edital que o sistema leu sozinho saía verde com pontos por conferir (a sede, o registro no conselho)."""
    r = _roda(_caso(lido=False), _pronto())
    assert r["av"]["nota"] >= 70 and r["av"]["cor"] == "amarelo"
