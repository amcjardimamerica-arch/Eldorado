"""R78 (titular, 24/12/2026: «Construir nessa ordem»): o Farol preenche o modelo do próprio órgão, escreve o plano para os critérios de cada
edital, usa os números do bairro e os preços públicos com a fonte e confere a pasta antes do envio. O que aqui se prende: nada da associação
sai do navegador, nada se inventa, o dado pessoal nunca é escrito e o arquivo do órgão nunca é guardado."""
import io
import json
import re
import shutil
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from eldorado.base.farol import casos as F
from eldorado.base.farol import escrita as W
from eldorado.base.farol import gestao
from eldorado.base.farol import modelos as M
from eldorado.base.farol import preparo as P
from eldorado.base.farol.preparo_junta import juntar

PAGINA = Path("eldorado/base/painel/pagina")
HOJE = "2026-12-24"
CORPO = """EDITAL DE CHAMAMENTO PÚBLICO Nº 1/2026
11.9. Constituem anexos do presente Edital:
Anexo I - Declaração de Ciência e Concordância;
Anexo II - Modelo de Plano de Trabalho; e
Anexo III - Minuta de Termo de Colaboração.
"""
ANEXOS = """ANEXO I
DECLARAÇÃO DE CIÊNCIA E CONCORDÂNCIA

Declaro que a [identificação da organização da sociedade civil – OSC], inscrita no CNPJ sob o nº ____________, está ciente e concorda com as
disposições previstas no Edital de Chamamento Público nº 1/2026 e em seus anexos, por seu representante, portador do CPF nº ___________.

Local-UF, ____ de ______________ de 20___.

...........................................................................................
(Nome e Cargo do Representante Legal da OSC)

ANEXO II
MODELO DE PLANO DE TRABALHO
1. DADOS CADASTRAIS
Nome da Entidade: ____________________
CNPJ: ____________ Banco: __________
Cidade: UF: CEP: Telefone:
2. JUSTIFICATIVA (Descrever a realidade que será objeto da parceria, em no máximo 200 caracteres)
3. PÚBLICO-ALVO
4. CRONOGRAMA DE EXECUÇÃO
( ) Organização da sociedade civil sem fins lucrativos
( ) Cooperativa

ANEXO III
MINUTA DE TERMO DE COLABORAÇÃO

TERMO DE COLABORAÇÃO QUE ENTRE SI CELEBRAM A PREFEITURA E A OSC. CLÁUSULA PRIMEIRA - DO OBJETO. O presente termo tem por objeto a execução do serviço."""
PERFIL = {"razao_social": "Associação de Teste", "cnpj": "00.000.000/0000-00", "fundada_em": "2015-01-10", "municipio": "Goiânia", "uf": "GO", "representante": "Fulano de Tal", "cargo": "Presidente",
          "endereco": "Rua A, Jardim América", "telefone": "(62) 3000-0000", "email": "a@exemplo.org.br", "areas": ["cultura"], "experiencias": [], "registros": {}}
PROJETO = {"id": "p1", "nome": "Praça Viva", "area": "cultura", "diagnostico": "A praça é pouco usada e os artistas do bairro não têm onde se apresentar. " * 5, "publico": "Famílias do bairro. Meta de 80 pessoas.",
           "objetivo": "Devolver o uso da praça", "especificos": "Apresentar artistas", "metas": "4 eventos | fotos | outubro de 2027", "cronograma": "Planejar | mar/2027 a abr/2027 | coordenação\nEventos | mai/2027 a out/2027 | produção",
           "equipe": "Coordenação", "orcamento": "Contador (serviço) | 1 | 3.000,00\nLanche (pessoa) | 80 | 10,00", "monitoramento": "Lista de presença.", "sustentabilidade": "Uma edição por ano."}
EDITAL = {"id": "X1", "titulo": "Edital de Chamamento Público nº 1/2026", "orgao": "Órgão", "fim": "2027-01-30", "valor": "", "objeto": "", "url": "https://exemplo.org.br", "classe": "apta"}


def _modelos():
    return M.do_documento([(1, CORPO), (2, ANEXOS)], "https://exemplo.gov.br/edital.pdf")


def _node(codigo: str, dado) -> dict:
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina: a página é conferida onde ele existe")
    r = subprocess.run(["node", "-e", 'let t="";process.stdin.on("data",x=>t+=x).on("end",()=>{const d=JSON.parse(t),L=require("./eldorado/base/painel/pagina/farol.js"),D=require("./eldorado/base/painel/pagina/farol-documentos.js"),'
                       'N=require("./eldorado/base/painel/pagina/farol-plano.js"),M=require("./eldorado/base/painel/pagina/farol-motor.js");' + codigo + "});"], input=json.dumps(dado), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def _fatos(**muda):
    return {"emenda": False, "esfera": "privada", "publica": False, "areas": ["cultura"], "territorio": "todo o Brasil", "aceita": "aceita associações", "lido": True, "condicoes": [], "anos": 1,
            "documentos": [], "leis": [], "contas": None, "historico": {"livros": 3, "edicoes": []}, **muda}


def _pasta(preparo, perfil=PERFIL, projeto=PROJETO, e=EDITAL, **fatos):
    return _node('const est=L.trazer(d.est),av=L.avaliar(d.e,d.f,d.prm,est,d.c,d.hoje),R=L.pecas(d.e,d.f,av,L.conselho(d.e,d.f,av,est,d.hoje),est,d.c,d.prm,d.hoje);'
                 'process.stdout.write(JSON.stringify(R.map(x=>({...x,docx:Buffer.from(L.docx(x.titulo,x.blocos,x.papel)).toString("base64")}))));',
                 {"e": e, "f": _fatos(preparo=preparo, **fatos), "prm": F.para_a_pagina(), "hoje": HOJE, "c": {"projeto": "p1"}, "est": {"perfil": perfil, "docs": {}, "projetos": [projeto], "casos": {}}})


# ------------------------------------------------------------------ 1. o modelo do órgão
def test_o_leitor_acha_os_anexos_e_deixa_de_fora_a_minuta_e_a_lista():
    ms = _modelos()
    assert [(m["rotulo"], m["tipo"]) for m in ms] == [("ANEXO I", "declaracao"), ("ANEXO II", "plano")]
    b = ms[1]["blocos"]
    assert ["campo", "Nome da Entidade"] in b and ["campo", "Cidade"] in b and ["campo", "Telefone"] in b
    just = next(x for x in b if "Descrever a realidade" in x[1])
    assert just[0] == "i" and just[2] == {"n": 200, "de": "caracteres"}


def test_o_word_do_orgao_e_lido_com_as_tabelas_na_ordem():
    docx = pytest.importorskip("docx")
    d = docx.Document()
    for t in ("ANEXO II", "PLANO DE TRABALHO", "1. IDENTIFICAÇÃO"):
        d.add_paragraph(t)
    tb = d.add_table(2, 2)
    tb.cell(0, 0).text, tb.cell(1, 0).text = "Nome da OSC", "CNPJ"
    d.add_paragraph("2. ORÇAMENTO")
    tb = d.add_table(2, 4)
    for i, x in enumerate(("Descrição da despesa", "Quantidade", "Valor unitário", "Valor total")):
        tb.cell(0, i).text = x
    c = io.BytesIO()
    d.save(c)
    ms, _, _ = P.ler_documento(c.getvalue(), "https://exemplo.gov.br/anexo.docx", "Anexo II")
    assert [b[0] for b in ms[0]["blocos"]] == ["h", "tab", "h", "tab"]
    r = _node('const X=D.contexto(d.e,{},d.est,{projeto:"p1"}),r=D.preencher(d.m,X);process.stdout.write(JSON.stringify(r));', {"e": EDITAL, "m": ms[0], "est": {"perfil": PERFIL, "projetos": [PROJETO]}})
    tabelas = [b[1] for b in r["blocos"] if b[0] == "tabela"]
    assert tabelas[0] == [["Nome da OSC", "Associação de Teste"], ["CNPJ", "00.000.000/0000-00"]]
    assert tabelas[1][0][0] == "Descrição da despesa" and tabelas[1][2] == ["Lanche (pessoa)", "80", "R$ 10,00", "R$ 800,00"] and tabelas[1][-1][3] == "R$ 3.800,00"


def test_o_arquivo_do_orgao_volta_preenchido_no_lugar():
    docx = pytest.importorskip("docx")
    import base64
    d = docx.Document()
    d.add_paragraph("Nome da Entidade: ____________")
    d.add_paragraph("CPF do representante: ____________")
    tb = d.add_table(2, 2)
    tb.cell(0, 0).text, tb.cell(1, 0).text = "Município", "Título do projeto"
    c = io.BytesIO()
    d.save(c)
    r = _node('const b=Buffer.from(d.arq,"base64");M.preencherDoOrgao(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),d.e,{},d.est,{projeto:"p1"}).then(r=>process.stdout.write(JSON.stringify({...r,arquivo:Buffer.from(r.arquivo).toString("base64")})));',
              {"arq": base64.b64encode(c.getvalue()).decode(), "e": EDITAL, "est": {"perfil": PERFIL, "projetos": [PROJETO]}})
    volta = docx.Document(io.BytesIO(base64.b64decode(r["arquivo"])))
    assert [p.text for p in volta.paragraphs][:2] == ["Nome da Entidade:  Associação de Teste", "CPF do representante: ____________"]
    assert volta.tables[0].cell(0, 1).text == "Goiânia" and volta.tables[0].cell(1, 1).text == "Praça Viva"
    assert r["postos"] == 3 and any("CPF" in x for x in r["faltas"])


def test_a_pasta_traz_o_modelo_do_orgao_preenchido_e_nunca_o_dado_pessoal():
    r = _pasta({"situacao": "com_modelo", "modelos": _modelos()}, publica=True, esfera="municipal")
    plano = next(p for p in r if "ANEXO II" in p["nome"])
    texto = json.dumps(plano["blocos"], ensure_ascii=False)
    assert "Associação de Teste" in texto and "Goiânia" in texto and "Planejar" in texto and "(X) Organização da sociedade civil sem fins lucrativos" in texto and "(  ) Cooperativa" in texto
    assert any("dado bancário" in x for x in plano["pendencias"])
    decl = json.dumps(next(p for p in r if "ANEXO I " in p["nome"] + " ")["blocos"], ensure_ascii=False)
    assert "Declaro que a Associação de Teste, inscrita no CNPJ sob o nº 00.000.000/0000-00" in decl and "CPF nº ______" in decl and "Goiânia/GO, ____ de" in decl and "Fulano de Tal" in decl
    assert any("de apoio" in p["nome"] for p in r)                                          # o plano geral vira apoio quando o órgão tem o dele
    for p in r:
        import base64
        from xml.dom import minidom
        minidom.parseString(zipfile.ZipFile(io.BytesIO(base64.b64decode(p["docx"]))).read("word/document.xml"))


def test_sem_o_cadastro_o_modelo_sai_marcado_e_nada_e_inventado():
    r = _node('const X=D.contexto(d.e,{},d.est,{}),r=d.m.map(m=>D.preencher(m,X));process.stdout.write(JSON.stringify(r));', {"e": EDITAL, "m": _modelos(), "est": {"perfil": {}, "projetos": []}})
    t = json.dumps(r, ensure_ascii=False)
    assert "[preencher: nome da associação]" in t and "[preencher: CNPJ]" in t and "undefined" not in t and "null" not in t.replace('"limites"', "")


def test_o_arquivo_do_orgao_nunca_e_guardado_e_o_edital_fechado_sai(tmp_path):
    fonte = {"https://x.gov.br/pagina": b'<html><body><a href="/uploads/edital.pdf">Edital</a> <a href="/uploads/resultado.pdf">Resultado final do edital</a></body></html>', "https://x.gov.br/uploads/edital.pdf": b"%PDF-1.4"}

    class Lido:
        tipo, links = "pdf", []
        paginas = [type("p", (), {"numero": n, "texto": t})() for n, t in ((1, CORPO), (2, ANEXOS))]
    pedidos = []

    def buscar(u):
        pedidos.append(u)
        return fonte[u]
    x = P.preparar({"id": "L-1", "titulo": "t", "enderecos": ["https://x.gov.br/pagina", "http://127.0.0.1/interno"]}, buscar, datetime.now(timezone.utc), ler=lambda c, u: Lido)
    assert x["situacao"] == "com_modelo" and len(x["modelos"]) == 2 and x["documentos"][0]["url"].endswith("edital.pdf")
    assert pedidos == ["https://x.gov.br/pagina", "https://x.gov.br/uploads/edital.pdf"]      # nem o endereço interno, nem o resultado
    assert "%PDF" not in json.dumps(x)
    for i in ("L-1", "L-2"):
        (tmp_path / f"{i}.json").write_text(json.dumps({**x, "livro": i}), encoding="utf-8")
    assert P.limpar(tmp_path, {"L-1"}) == 1 and not (tmp_path / "L-2.json").exists()


def test_as_maquinas_do_preparo_juntam_sem_apagar_o_mais_novo(tmp_path):
    d = tmp_path / "destino"
    d.mkdir()
    for nome, em in (("L-a", "2026-12-20"), ("L-b", "2026-12-20")):
        (d / f"{nome}.json").write_text(json.dumps({"em": em}))
    for p, fs in (("preparo-0", {"L-a": "2026-12-24"}), ("preparo-1", {"L-a": "2026-12-20", "L-b": "2026-12-20", "L-c": "2026-12-24"})):
        (tmp_path / p).mkdir()
        for nome, em in fs.items():
            (tmp_path / p / f"{nome}.json").write_text(json.dumps({"em": em}))
    juntar(tmp_path, d)
    assert {f.stem: json.loads(f.read_text())["em"] for f in d.glob("*.json")} == {"L-a": "2026-12-24", "L-c": "2026-12-24"}      # a máquina 0 tirou o L-b, que fechou


# ------------------------------------------------------------------ 2. o plano escrito para o edital
def test_a_trava_da_escrita_tira_numero_nome_e_experiencia_que_nao_estao_no_edital():
    base = "O edital apoia cultura em praças. Critério: alcance social, 20 pontos. A praça é pouco usada."
    assert W.limpar("A [ASSOCIACAO] já realizou festas no bairro com sucesso.", base) == ""
    assert W.limpar("O projeto vai atender 500 pessoas em atividades gratuitas.", base) == ""
    assert W.limpar("A Fundação Exemplo vai apoiar as atividades do projeto no bairro.", base).count("Exemplo") == 0
    assert W.limpar("O projeto garante a transformação completa de todos os moradores.", base) == ""
    bom = "O projeto vai reunir moradores de [BAIRRO] em atividades gratuitas na praça."
    assert W.limpar(bom + " A associação possui ampla experiência na área.", base) == bom
    assert W.limpar("O orçamento do projeto é adequado e coerente com o que o edital pede. " + bom, base) == bom       # elogio ao próprio plano não responde critério
    assert W.limpar("A [ASSOCIACAO] possui presença digital com divulgação das atividades. " + bom, base) == bom               # sobre a associação, só o cadastro fala
    assert W.DO_CADASTRO.search("local de realizacao do projeto") and not W.DO_CADASTRO.search("impacto social")


def test_o_texto_escrito_entra_no_plano_com_o_bairro_da_associacao_e_a_resposta_a_cada_criterio():
    G = gestao.para_a_pagina()
    crit = {"criterios": [{"nome": "Alcance social", "peso": 60, "trecho": "x"}, {"nome": "Experiência da proponente", "peso": 40, "trecho": "y"}]}
    m = "praca_viva"
    ia = {m: {"justificativa": "O projeto vai reunir moradores de [BAIRRO] na praça.", "metodologia": "As etapas seguem em ordem.", "respostas": [{"criterio": "Alcance social", "texto": "A [ASSOCIACAO] abre as atividades a todos."}]}}
    r = _node('const est=L.trazer(d.est),av=L.avaliar(d.e,d.f,d.prm,est,{},d.hoje);process.stdout.write(JSON.stringify(M.planos(d.e,d.f,av,est,{},d.G,d.hoje,56)));',
              {"e": {**EDITAL, "objeto": "cultura popular na praça"}, "f": _fatos(criterios_lidos=crit, preparo={"planos": ia}), "G": G, "prm": F.para_a_pagina(), "hoje": HOJE,
               "est": {"perfil": PERFIL, "respostas": {"territorio_txt": "Jardim América"}}})
    p = next(x for x in r if x["id"] == m)["projeto"]
    assert "moradores de Jardim América na praça" in p["diagnostico"] and p["metodologia"] == "As etapas seguem em ordem."
    linhas = p["respostas"].split("\n")
    assert linhas[0] == "Alcance social (60 pontos): A Associação de Teste abre as atividades a todos."
    assert linhas[1].startswith("Experiência da proponente (40 pontos): É a primeira edição") and "já realizou" not in p["respostas"]
    assert all(len(x["projeto"]["respostas"].split("\n")) == 2 for x in r)                    # a ideia sem texto da IA também responde a todos


def test_o_pedido_a_ia_so_leva_dado_publico():
    fonte = Path("eldorado/base/farol/escrita.py").read_text(encoding="utf-8")
    assert "razao_social" not in fonte and "cnpj" not in fonte.lower() and "[BAIRRO]" in W.SISTEMA and "[ASSOCIACAO]" in W.SISTEMA


# ------------------------------------------------------------------ 3 e 4. o bairro e os preços
BAIRROS = {"fonte": "IBGE, Censo 2022", "url": "https://ibge.gov.br", "municipio": "Goiânia", "lista": {"jardim america": {"nome": "Jardim América", "pop": 40000, "dom": 18000, "i60": 9000, "c14": 5000}, "setor bueno": {"nome": "Setor Bueno", "pop": 50000}}}
PRECOS = {"fonte": "Compras.gov.br", "url": "https://x", "em": "2026-12-24", "itens": {"lanche": {"mediana": 12.0, "q1": 9.0, "q3": 15.0, "n": 30, "de": "01/2026", "ate": "11/2026"}}}


def test_os_numeros_do_bairro_entram_com_a_fonte_e_so_do_municipio_certo():
    chama = 'process.stdout.write(JSON.stringify([N.numerosDoBairro(d.a,d.B,d.m),N.numerosDoBairro(d.b,d.B,d.m),N.numerosDoBairro(d.c,d.B,d.m)]));'
    a, b, c = _node(chama, {"B": BAIRROS, "m": {"publico": "pessoas idosas"}, "a": {"perfil": PERFIL}, "b": {"perfil": {**PERFIL, "municipio": "Anápolis"}}, "c": {"perfil": {"municipio": "Goiânia"}}})
    assert a["texto"] == "Jardim América tem 40.000 moradores em 18.000 domicílios, entre eles 9.000 pessoas com 60 anos ou mais (23%). Fonte: IBGE, Censo 2022."
    assert b is None and c is None


def test_o_orcamento_usa_o_preco_publico_e_nao_passa_do_teto():
    r = _node('const it=[["Lanche","pessoa","g",10],["Hora de oficina","hora",160,60],["Contador","serviço",1,30]];process.stdout.write(JSON.stringify([N.orcar(it,q=>q==="g"?80:q,30000,d.P),N.orcar(it,q=>q==="g"?80:q,30000,null)]));', {"P": PRECOS})
    assert r[0]["linhas"][0]["u"] == 12 and r[0]["comPreco"] == 1 and r[0]["total"] <= 30000 and r[1]["comPreco"] == 0 and r[1]["total"] <= 30000
    p = _pasta({"comum": {"precos": PRECOS}})
    folha = next(x for x in p if x["nome"] == "Fontes dos preços do orçamento")
    assert "Compras.gov.br" in json.dumps(folha["blocos"], ensure_ascii=False) and "Contador" in json.dumps(folha["blocos"], ensure_ascii=False)


# ------------------------------------------------------------------ 5. a conferência final
def test_a_conferencia_barra_o_que_contraria_o_edital():
    leitura = {"criterios": [{"nome": "Alcance social"}], "valor_projeto": {"max": 3000, "min": 1000, "moeda": "BRL"}, "duracao_max_meses": 6}
    r = _pasta({"situacao": "com_modelo", "modelos": _modelos(), "leitura": leitura})
    assert r[0]["pasta"] == "00 Conferência final" and r[0]["nome"].startswith("NÃO ENVIAR AINDA")
    barra = {x["nome"] for x in r[0]["conferencia"]["barra"]}
    assert {"Valor acima do limite", "Duração acima do permitido", "Texto maior que o permitido"} <= barra
    assert "Critério sem resposta própria" in {x["nome"] for x in r[0]["conferencia"]["avisos"]}
    s = _pasta({"situacao": "sem_modelo"}, projeto={**PROJETO, "nome": "Exemplo de simulação"})
    assert "Projeto de verdade" in {x["nome"] for x in s[0]["conferencia"]["barra"]}


def test_a_conferencia_libera_a_pasta_sem_pendencia_e_a_assinatura_segue_com_a_pessoa():
    r = _pasta({"situacao": "sem_modelo", "leitura": {"valor_projeto": {"max": 5000, "moeda": "BRL"}}})
    c = r[0]["conferencia"]
    assert c["pronta"] and not c["barra"], c["barra"]
    assert "a assinatura e o envio são do representante" in json.dumps(r[0]["blocos"], ensure_ascii=False)


def test_nada_da_associacao_sai_do_navegador():
    for n in ("farol-documentos.js", "farol-plano.js"):
        js = (PAGINA / n).read_text(encoding="utf-8")
        assert not re.search(r"fetch\(|XMLHttpRequest|sendBeacon|localStorage|WebSocket", js), n
    for pag in ("farol.html", "dashboard.html"):
        h = (PAGINA / pag).read_text(encoding="utf-8")
        assert h.index("farol-documentos.js") < h.index("farol-plano.js") < h.index('src="farol.js"')
    for y, onde in (("farol-preparo.yml", "farol_preparo"), ("farol-planos.yml", "farol_planos")):
        t = Path(".github/workflows", y).read_text(encoding="utf-8")
        assert f"verificacao/{onde}" in t and "secrets." not in t


def _preencher(blocos: list, tipo: str = "inscricao", titulo: str = "FICHA DE INSCRIÇÃO") -> dict:
    est = {"perfil": {"razao_social": "Associação Exemplo", "representante": "Pessoa Exemplo", "cargo": "Presidente", "email": "a@exemplo.org", "telefone": "(62) 0000-0000",
                      "municipio": "Goiânia", "uf": "GO"}, "respostas": {}, "docs": {}, "casos": {},
           "projetos": [{"id": "p", "nome": "Projeto Exemplo", "objetivo": "Reunir o bairro", "diagnostico": "Faltam encontros", "publico": "120 pessoas do Jardim Exemplo",
                         "metas": "Fazer 4 rodas | lista de presença | junho de 2027", "cronograma": "Preparo | março de 2027 | coordenação\nRodas | abril a junho de 2027 | equipe",
                         "orcamento": "Hora de oficina (hora) | 10 | 50,00\nLanche (pessoa) | 40 | 10,00"}]}
    return _node('const X=D.contexto({titulo:"T",orgao:"O"},{},d.est,{projeto:"p"});process.stdout.write(JSON.stringify(D.preencher(d.m,X)));',
                 {"est": est, "m": {"rotulo": "", "titulo": titulo, "tipo": tipo, "blocos": blocos}})


def test_a_testemunha_e_a_assinatura_nao_recebem_o_nome_do_presidente():
    r = _preencher([["tab", [["Nome do representante legal", ""], ["Telefone", ""], ["Nome da testemunha", ""], ["Telefone", ""], ["Assinatura", ""]]]])
    t = r["blocos"][0][1]
    assert t[0][1] == "Pessoa Exemplo" and t[1][1] == "(62) 0000-0000"
    assert "0000" not in t[3][1] and "Exemplo" not in t[4][1]
    assert any("testemunha" in f for f in r["faltas"])


def test_o_formulario_de_uma_coluna_so_recebe_a_resposta_no_lugar():
    r = _preencher([["tab", [["Título do Projeto"], ["Clique ou toque aqui para inserir o texto."], ["Público-Alvo – Quem o projeto atende? (até 1500 caracteres)"], ["Clique ou toque aqui para inserir o texto."],
                             ["Orçamento anual da organização (ano anterior)"], ["Até 70 mil reais"]]]])
    t = json.dumps(r["blocos"], ensure_ascii=False)
    assert "Projeto Exemplo" in t and "120 pessoas do Jardim Exemplo" in t and "Hora de oficina" not in t
    assert r["limites"] and r["limites"][0]["n"] == 1500


def test_a_despesa_vai_para_a_tabela_da_sua_natureza():
    cab = [["Descrição", "Quantidade", "Valor Unitário", "Valor Unitário 2 (opcional)", "Valor Total"], ["", "", "", "", ""]]
    r = _preencher([["h", "9.1. SERVIÇOS DE TERCEIROS - PESSOA JURÍDICA"], ["tab", cab], ["h", "9.2. MATERIAL DE CONSUMO"], ["tab", cab], ["h", "9.3. DIÁRIAS"], ["tab", cab]], "plano", "PLANO DE TRABALHO")
    a, b, c = (x[1] for x in r["blocos"] if x[0] == "tabela")
    assert a[1][0].startswith("Hora de oficina") and a[-1][-1] == "R$ 500,00" and a[1][3] == ""
    assert b[1][0].startswith("Lanche") and b[-1][-1] == "R$ 400,00"
    assert not any("".join(x) for x in c[1:])


def test_os_numeros_do_ibge_viram_o_bairro_com_a_unidade_dita():
    from eldorado.base.farol import bairros as B
    demo = {f"v{n:05d}": "10" for n in range(1006, 1042)} | {"v01040": "300", "v01041": "X"}
    alfa = {f"v{n:05d}": "100" for n in range(644, 657)} | {f"v{n:05d}": "97" for n in range(748, 761)}
    tab = {"basico": {"1": {"nm_subdist": "U.T.P. Nova Suiça", "v0001": "7672", "v0007": "3071"}, "2": {"nm_subdist": "U.T.P. Zona Rural", "v0001": "900", "v0007": "9"}},
           "demografia": {"1": demo}, "cor_ou_raca": {}, "alfabetizacao": {"1": alfa}}
    x = B.montar(tab, datetime(2026, 12, 24, tzinfo=timezone.utc))
    n = x["lista"]["nova suica"]
    assert list(x["lista"]) == ["nova suica"] and n["nome"] == "Nova Suíça" and n["pop"] == 7672 and n["nao_alfab"] == 39
    assert "i60" not in n and "negros" not in n                      # o IBGE escondeu uma parcela, ou não respondeu: sem número, e não zero
    assert "Censo 2022" in x["fonte"] and x["unidade"] == "unidade de planejamento"


def test_o_preco_publico_so_vale_com_a_mesma_coisa_e_compras_bastantes():
    from eldorado.base.farol import precos as V
    ref = {"procura": "kits? lanches?", "fora": "almoco", "faixa": [5, 45]}
    bom = [{"idCompra": str(i), "precoUnitario": 10 + i, "descricaoDetalhadaItem": "Buffet Kit lanche com suco", "descricaoItem": "Buffet", "dataCompra": f"2026-0{i % 9 + 1}-10"} for i in range(12)]
    ruim = [{"idCompra": "a", "precoUnitario": 3000, "descricaoDetalhadaItem": "kit lanche para 250 pessoas"}, {"idCompra": "b", "precoUnitario": 20, "descricaoDetalhadaItem": "almoço"}, bom[0]]
    u = V.escolher(bom + ruim, ref)
    assert len(u) == 12
    r = V.resumir(u, 12)
    assert r and r["q1"] < r["mediana"] < r["q3"] and r["de"] == "01/2026" and r["ate"] == "09/2026"
    assert V.resumir(u[:5], 12) is None and V.resumir([{"precoUnitario": x} for x in (1, 1, 1, 90, 90, 90)], 3) is None
    agora = datetime(2026, 12, 25, tzinfo=timezone.utc)                    # a compra velha que a fonte devolve não entra; com poucas, até 24 meses
    velha = [{"precoUnitario": 9, "dataResultado": "2021-12-10"}]
    ano = [{"precoUnitario": 9, "dataResultado": "2025-06-10"}] * 6
    assert V.recentes(velha + u, agora, 12) == u and len(V.recentes(velha + ano + u[:8], agora, 12)) == 14
    c = V.compor({"lanche": r}, {"lanche": "lanche individual"}, {"Lanche": [["lanche", 12]], "Van": [["van", 1]]})
    assert list(c) == ["lanche"] and c["lanche"]["mediana"] == round(r["mediana"] * 12, 2) and "12 × lanche individual" in c["lanche"]["descricao"]
    cfg = json.loads(Path("config/farol_gestao/precos.json").read_text(encoding="utf-8"))
    assert all(a in cfg["referencias"] for v in cfg["composicao"].values() for a, _ in v)
    itens = {i[0] for x in json.loads(Path("config/farol_gestao/planos.json").read_text(encoding="utf-8"))["formatos"].values() for i in x["itens"]}
    assert set(cfg["composicao"]) <= itens | {i[0] for m in json.loads(Path("config/farol_gestao/planos.json").read_text(encoding="utf-8"))["modelos"] for i in m.get("itens") or []}


def test_o_texto_escrito_fica_em_arquivo_proprio_e_sai_com_o_edital(tmp_path):
    from eldorado.base.farol import escrita as W
    from eldorado.base.farol import preparo as P
    from eldorado.base.farol import preparo_junta as J
    pr, pl = tmp_path / "preparo", tmp_path / "planos"
    pr.mkdir()
    (pr / "L-1.json").write_text(json.dumps({"livro": "L-1", "situacao": "so_pagina", "em": "x"}), encoding="utf-8")
    frase = "No [BAIRRO], muitas famílias passam a semana sem lugar de encontro. A ideia abre a praça a todos aos sábados."
    for i in ("L-1", "L-2"):
        W.gravar(pl, i, "ideia", {"justificativa": frase + " O edital apoia projetos como este no bairro."}, datetime(2026, 12, 24, tzinfo=timezone.utc))
    x = P.publicar(pr, ["L-1", "L-2", "L-3"], pl)
    assert x["L-1"]["situacao"] == "so_pagina" and x["L-1"]["planos"]["ideia"]["justificativa"] == frase.replace("A ideia", "O projeto") and "L-3" not in x
    assert J.limpar_planos(pl, pr) == 1 and [f.stem for f in pl.glob("*.json")] == ["L-1"]


def test_a_estrutura_de_cada_evento_tem_o_seu_preco_e_a_ideia_cara_diminui_em_vez_de_passar_do_teto():
    P2 = {"fonte": "Compras.gov.br", "itens": {"estrutura palco som": {"mediana": 3000, "q1": 2000, "q3": 4000, "n": 20, "de": "", "ate": ""},
                                               "estrutura tendas mesas": {"mediana": 700, "q1": 500, "q3": 900, "n": 20, "de": "", "ate": ""}}}
    r = _node('const it=[["Estrutura (palco, som)","edição",6,50],["Estrutura (tendas, mesas)","serviço",1,10],["Contador","serviço",1,10]];'
              'process.stdout.write(JSON.stringify([N.orcar(it,q=>q,12000,d),N.preco(d,"Estrutura (palco, som) (edição)")]));', P2)
    a, b, c = r[0]["linhas"]
    assert a["u"] == 3000 and b["u"] == 700 and a["n"] < 6 and r[0]["total"] <= 12000 and not r[0]["passa"] and c["livre"]
    assert r[1]["mediana"] == 3000
