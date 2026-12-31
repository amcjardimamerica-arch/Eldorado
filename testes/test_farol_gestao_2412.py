"""R73 (titular, 24/12/2026: «O Farol deverá ser um direcionador de planos de trabalho para vencer editais […] Crie uma Linha do
tempo para cada associação […] Crie um calendário diferente e otimizado para servir de agenda»): a gestão da captação. O que
aqui se prende: nenhuma experiência inventada, nenhuma porcentagem sem base, nada da associação fora do navegador dela."""
import base64
import io
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from eldorado.base.farol import casos as F
from eldorado.base.farol import gestao

PAGINA = Path("eldorado/base/painel/pagina")
HOJE = "2026-12-24"
EDITAL = {"id": "X1", "titulo": "Edital de apoio a projetos culturais", "orgao": "Instituto Exemplo", "fim": "2027-03-01", "valor": "até R$ 40 mil por projeto", "objeto": "oficinas", "url": "https://exemplo.org.br",
          "classe": "apta"}
EVENTO = {"id": "e1", "titulo": "Festival da Praça", "texto": "Festival de música na praça", "area": "cultura", "ano": "2025", "data": "2025-09-10", "publico": "300"}
PERFIL = {"razao_social": "Associação de Teste", "cnpj": "00.000.000/0000-00", "fundada_em": "2015-01-10", "municipio": "Goiânia", "uf": "GO", "representante": "Fulano", "cargo": "Presidente",
          "endereco": "Rua A", "areas": ["cultura"], "experiencias": [], "registros": {}}


def _fatos(**muda):
    return {"emenda": False, "esfera": "privada", "publica": False, "areas": ["cultura"], "territorio": "todo o Brasil", "aceita": "aceita associações", "lido": True, "condicoes": [], "anos": 1,
            "documentos": [], "leis": [], "contas": None, "historico": {"livros": 3, "edicoes": []}, **muda}


def _roda(*faz):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina: o motor é conferido onde ele existe")
    r = subprocess.run(["node", "testes/farol_gestao.cjs"], input=json.dumps({"G": gestao.para_a_pagina(), "prm": F.para_a_pagina(), "hoje": HOJE, "faz": faz}), capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def _node(js):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)


def test_dez_ideias_de_plano_para_cada_area_e_para_cada_edital_lido():
    areas = [a for a in gestao.para_a_pagina()["areas"] if a != "qualquer"]
    lidos = list(gestao.para_a_pagina()["leituras"]["leituras"])
    s = _roda(*[[f"a:{a}", "planos", {"e": EDITAL, "f": _fatos(areas=[a]), "est": {"perfil": PERFIL}}] for a in areas],
              *[[f"l:{i}", "planos", {"e": {**EDITAL, "id": i}, "f": _fatos(areas=[areas[k % len(areas)]]), "est": {}}] for k, i in enumerate(lidos)])
    for nome, ideias in s.items():
        assert len(ideias) == 10 and len({p["id"] for p in ideias}) == 10, nome
        assert all(p["porque"] or p["encaixe"] < 50 for p in ideias), nome


def test_o_plano_nunca_inventa_experiencia():
    s = _roda(["sem", "planos", {"e": EDITAL, "f": _fatos(), "est": {"perfil": PERFIL}}], ["com", "planos", {"e": EDITAL, "f": _fatos(), "est": {"perfil": {**PERFIL, "experiencias": [EVENTO]}}}])
    for p in s["sem"]:
        texto = json.dumps(p["projeto"], ensure_ascii=False)
        assert p["modo"] == "estreia" and p["usa"] == [] and "É a primeira edição deste projeto pela associação" in texto
        assert "já fez" not in texto and "já atua" not in texto and "[completar:" in texto        # o que depende de levantamento sai marcado
    usa = [p for p in s["com"] if p["modo"] == "com experiência"]
    assert usa and all(p["usa"] == ["Festival da Praça"] for p in usa)                           # só o que foi cadastrado
    assert all(p["valor"] == 40000 for p in s["com"])                                            # o teto lido no edital, nunca um número da casa


def test_a_porcentagem_so_aparece_com_os_pesos_e_o_numero_de_inscritos():
    e, est = EDITAL, {"perfil": {**PERFIL, "experiencias": [EVENTO]}}
    s = _roda(["nada", "chance", {"e": e, "f": _fatos(), "est": est}], ["pesos", "chance", {"e": e, "f": _fatos(), "est": est, "c": {"criterios": "Experiência | 40\nOrçamento | 60"}}],
              ["tudo", "chance", {"e": e, "f": _fatos(), "est": est, "c": {"criterios": "Experiência | 40\nOrçamento | 60", "vagas": "10", "inscritos": "100"}}],
              ["sistema", "chance", {"e": e, "f": _fatos(criterios_lidos={"criterios": [{"nome": "Experiência", "peso": 100, "trecho": "Experiência: 100 pontos", "pagina": 3}]}), "est": est}],
              ["fora", "chance", {"e": {**e, "fim": "2026-12-01"}, "f": _fatos(), "est": est, "c": {"criterios": "Experiência | 100"}}])
    assert s["nada"]["nivel"] == "sem_base" and s["nada"]["estimativa"] is None and "não leu os critérios" in s["nada"]["porque"]
    assert s["pesos"]["estimativa"] is None and s["pesos"]["maximo"] == 100 and "número de inscritos não é conhecido" in s["pesos"]["porque"]
    assert 0 < s["tudo"]["estimativa"]["min"] <= s["tudo"]["estimativa"]["max"] <= 90
    assert s["sistema"]["origem"] == "sistema" and "confira" in s["sistema"]["rotulo"] and s["sistema"]["criterios"][0]["trecho"]
    assert s["fora"]["nivel"] == "fora" and s["fora"]["estimativa"] is None                     # o que elimina vem antes da nota


def test_a_linha_do_tempo_vale_pela_prova():
    s = _roda(["nada", "forca", {"x": EVENTO}], ["foto", "forca", {"x": {**EVENTO, "provas": [{"tipo": "fotos"}]}}], ["tres", "forca", {"x": {**EVENTO, "provas": [{"tipo": "fotos"}, {"tipo": "presenca"}, {"tipo": "relatorio"}]}}],
              ["q", "questionario", {"est": {"perfil": PERFIL}}])
    assert s["nada"]["pontos"] == 0 < s["foto"]["pontos"] < s["tres"]["pontos"] and s["tres"]["nivel"] == "prova forte"
    assert s["q"]["total"] == 49 and 0 < s["q"]["respondidas"] < 49 and s["q"]["proximas"][0]["peso"] >= s["q"]["proximas"][-1]["peso"]


def test_os_prazos_contam_dias_uteis_e_seguem_a_lei_da_fase():
    c = {"estado": "submetida", "datas": {"resultado": "2026-12-23"}, "regime": "parceria_federal"}
    ex = {"estado": "em_execucao", "regime": "parceria_federal", "execucao": {"inicio": "2027-01-10", "fim": "2028-07-10"}}
    s = _roda(["natal", "uteis", {"de": "2026-12-23", "n": 5}], ["carnaval", "uteis", {"de": "2027-03-25", "n": 1}], ["rec", "obrigacoes", {"e": EDITAL, "f": _fatos(), "c": c}], ["edital", "obrigacoes", {"e": EDITAL, "f": _fatos(recurso="recurso em até 3 dias úteis"), "c": c}],
              ["contas", "obrigacoes", {"e": EDITAL, "f": _fatos(), "c": ex}])
    assert s["natal"] == "2026-12-31"                                                             # pula o Natal e o fim de semana
    assert s["carnaval"] == "2027-03-29"                                                          # 26/03/2027 é a Sexta-feira da Paixão
    r = next(o for o in s["rec"] if o["id"] == "recurso")
    assert r["fatal"] and r["estimado"] and "regra geral" in r["base"] and r["em"] > "2026-12-23"
    assert next(o for o in s["edital"] if o["id"] == "recurso")["em"] == "2026-12-29"             # o prazo do edital vale mais que o geral
    datas = {o["em"] for o in s["contas"]}
    assert "2028-08-09" in datas and all(o["base"] for o in s["contas"])                          # relatório final: 30 dias depois do fim (Decreto 8.726, artigo 65)


def test_a_agenda_junta_tudo_e_vai_para_o_celular():
    foto = {"e": EDITAL, "f": _fatos()}
    est = {"perfil": {**PERFIL, "mandato_fim": "2027-06-30"}, "docs": {"certidao_federal": {"tem": True, "vence_em": "2027-01-20"}}, "casos": {"X1": {"estado": "em_preparacao", "foto": foto}},
           "agenda": [{"id": "a1", "tipo": "visita", "data": "2027-01-12", "hora": "14:30", "titulo": "Visita: Empresa, com o diretor"}], "inscricoes": {"cmas": {"estado": "ativa"}}}
    s = _roda(["ag", "agenda", {"est": est}], ["ics", "ics", {"est": est}])
    tipos = {e["tipo"] for e in s["ag"]}
    assert {"prazo", "preparo", "certidao", "visita", "inscricao"} <= tipos and [e["data"] for e in s["ag"]] == sorted(e["data"] for e in s["ag"])
    assert any(e["fatal"] for e in s["ag"] if e["tipo"] == "prazo") and any(e["data"].endswith("-04-30") for e in s["ag"])
    assert s["ics"].startswith("BEGIN:VCALENDAR\r\n") and "DTSTART:20270112T143000" in s["ics"] and "Empresa\\, com o diretor" in s["ics"]
    assert "TRIGGER:-P7D" in s["ics"] and all(len(x.encode()) <= 75 for x in s["ics"].split("\r\n"))


def test_o_resultado_publicado_nunca_vira_aprovacao_sozinho():
    res = {"resultados": {"X1": {"titulo": "t", "achados": [{"url": "https://a", "titulo": "Resultado", "visto_em": "2026-12-24", "linhas": ["12 Associação de Teste do Bairro: inabilitada"]}]},
                          "X2": {"titulo": "t", "achados": [{"url": "https://b", "titulo": "Lista", "visto_em": "2026-12-24", "linhas": ["Instituto Outro: aprovado"]}]}}}
    s = _roda(["a", "avisos", {"casos": {"X1": {"estado": "submetida"}, "X2": {"estado": "submetida"}, "X3": {"estado": "em_preparacao"}}, "res": res, "perfil": {"razao_social": "Associação de Teste do Bairro"}}])
    por = {x["id"]: x for x in s["a"]}
    assert por["X1"]["nome"]["situacao"] == "nao" and por["X2"]["nome"] is None and "X3" not in por
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    assert "Confira no documento oficial" in js and "Isso não quer dizer que ela ficou de fora" in js


def test_os_papeis_marcam_o_que_falta_e_a_assinatura_e_do_representante():
    s = _roda(["rec", "papel", {"tipo": "recurso", "est": {}, "x": {"e": EDITAL, "c": {}}}], ["rel", "papel", {"tipo": "relatorio", "est": {"perfil": {**PERFIL, "experiencias": [{**EVENTO, "titulo": "Festival da Praça (completar: fotos)"}]}}, "x": {"ano": "2025"}}])
    assert s["rec"]["nome"].startswith("RASCUNHO") and len(s["rec"]["pendencias"]) >= 4
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(s["rel"]["docx"]))) as z:
        doc = z.read("word/document.xml").decode()
    assert "completar" not in doc and "fotos" in s["rel"]["pendencias"]                        # o recado para a associação não vai no papel: vira pendência
    assert "Festival da Praça" in doc and "____" in doc and "nenhuma" in doc                    # sem prova, o relatório diz


def test_a_copia_de_seguranca_vai_e_volta():
    est = {"respostas": {"mede": "sim"}, "inscricoes": {"cmas": {"estado": "ativa"}}, "empresas": {"1": {"estagio": "visita"}}, "cotacoes": {"c1": {"item": "Som"}}, "agenda": [{"id": "a1", "data": HOJE}]}
    s = _roda(["zip", "zip", {"arquivos": [["farol.json", "{\"é\":1}"], ["arquivos/f1__foto.png", "conteúdo"]]}], ["volta", "trazer", {"est": est}])
    assert s["zip"] == {"farol.json": "{\"é\":1}", "arquivos/f1__foto.png": "conteúdo"}
    assert all(s["volta"][k] == v for k, v in est.items())


def test_cada_regra_publica_tem_fonte_e_o_que_nao_foi_confirmado_aparece():
    g, prm = gestao.para_a_pagina(), F.para_a_pagina()
    assert len({f["id"] for f in g["inscricoes"]}) == len(g["inscricoes"]) >= 40 and {"utilidade_municipal", "utilidade_estadual", "cebas", "cmas", "cnas", "transferegov", "baru", "sei_goias", "salic_rouanet", "goyazes", "receita_cnpj", "mpf_goias", "mpgo_compor"} <= {f["id"] for f in g["inscricoes"]}
    for f in g["inscricoes"]:
        assert f["conferencia"] in ("confirmado", "parcial", "nao_confirmado") and f["fontes"] and all(x["conferido_em"] and x["url"].startswith("http") for x in f["fontes"]), f["id"]
        assert f["conferencia"] == "confirmado" or f["nao_confirmado"], f["id"]
    for r in g["fases"]["regimes"]:
        assert list(r["fases"]) == ["inscricao", "resultado", "recurso", "celebracao", "execucao", "contas", "encerramento"], r["id"]
        assert all(i["base"] and i["conferencia"] for v in r["fases"].values() for i in v), r["id"]
    acervo = set(prm["documentos"]) | {a["id"] for a in g["questionario"]["acervo"]}
    for q in g["questionario"]["perguntas"]:
        assert re.fullmatch(r"linha|(?:perfil|registros|docs|resp)\.\w+", q["onde"]) and q["porque"] and set(q.get("docs", [])) <= acervo, q["id"]
    for i, lida in g["leituras"]["leituras"].items():
        assert all(c.get("trecho") and c.get("url", "").startswith("http") for c in lida["criterios"]), i   # critério sem o trecho do edital não entra
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    assert "Não foi possível confirmar:" in js and "não confirmado" in js


def test_nada_da_gestao_sai_do_navegador():
    js, motor, html = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol-motor.js", "farol.html"))
    # um só pedido, sempre no mesmo site: os dados do painel e, por ordem do titular (24/12), o arquivo público de emendas do Onisciente
    # o segundo é a lista pública de organizações, inteira e sempre a mesma: o CNPJ é procurado aqui dentro (R92)
    assert js.count("fetch(") == 2 and 'fetch(`${de||"dados/"}${f}.json?t=${Date.now()}`' in js and "fetch(`dados/${n}.json`)" in js
    assert re.findall(r'pegar\("(\w+)"(?:,("[^"]*"))?\)', js) == [("farol_empresas", ""), ("abas", ""), ("emendas", '"../onisciente/"')] + [(n, "") for n in ("farol", "farol_gestao", "farol_resultados")]
    assert "fetch(" not in motor
    for proibido in ("XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "importScripts", ".action="):
        assert proibido not in js + motor + html, proibido
    # R117: as telas de Empresas e Entidades rodam na mesma página: também não carregam programa, letra nem estilo de fora
    for n in ("farol-empresas.js", "farol-empresas.css", "pergaminho.js", "pergaminho.css"):
        t = (PAGINA / n).read_text(encoding="utf-8")
        assert not re.search(r"googleapis|jsdelivr|unpkg|cdnjs|url\([\"']?https?:", t), n
    # e nenhum programa que a parte carrega manda nada para fora: só lê os arquivos públicos de dados/
    telas = re.findall(r'"([\w-]+\.js)"', re.search(r"FAROL_EMP=(.+?);</script>", html).group(1)) + ["biblioteca-historico.js"]
    assert len(telas) >= 9
    for n in telas:
        t = (PAGINA / n).read_text(encoding="utf-8")
        assert not re.search(r"XMLHttpRequest|sendBeacon|WebSocket|EventSource|importScripts|method:|\.action=|googleapis|jsdelivr|unpkg|cdnjs", t), n
        assert all(re.match(r'["`]dados/', x) for x in re.findall(r"fetch\((.{8})", t)), n
    assert not re.search(r'(?:src|href)="https?:', html)                                          # nenhum programa nem estilo de fora
    assert "Não escreva CPF, identidade, conta bancária nem senha" in js and "fica só neste navegador" in js and "Cópia de segurança" in js
    # a busca pública acompanha todas as oportunidades: não conhece os processos da associação
    robo = Path("eldorado/base/farol/resultados.py").read_text(encoding="utf-8")
    assert "amc_farol" not in robo and "submetida" not in robo
    assert "todos" in js and "ninguém descobre, pelo site, em que edital a associação se inscreveu" in js


def test_a_gestao_tem_pagina_propria_e_esta_no_menu():
    p, menu, html = ((PAGINA / n).read_text(encoding="utf-8") for n in ("dashboard.html", "amc-menu.js", "farol.html"))
    # R75 (titular, 24/12/2026, 14h34): os sub-botões do Farol são as telas da gestão, os mesmos no painel e na página do Farol
    assert p.count("farol.html") >= 4 and '"opcoes": ["Projetos e editais", "Agenda", "Associação", "Empresas e Entidades", "Biblioteca"]' in menu and "location.href='farol.html'" in menu
    assert all(f'<script src="{n}"></script>' in html for n in ("amc-menu.js", "farol.js", "farol-motor.js", "farol-cena.js", "farol-drive.js", "farol-gestao.js")) and 'href="farol-gestao.css"' in html
    js, css = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol-gestao.css"))
    assert all(f"function {t}(" in js for t in ("mesa", "tAgenda", "tEditais", "tEdital", "tAssociacao", "tInscricoes", "tCaptacao", "pGuardado", "horizonte"))
    painel = re.search(r"/Android\|[^/]+/i\.test", p).group(0)
    assert painel in js and "O Farol abre só no computador, como o painel." in js                # a decisão de 24/09 vale para a página nova
    assert "#fg-mar" in css and ".ag-fita" in css and "@media(max-width:760px)" in css and "@container (max-width:600px)" in css                               # a agenda tem desenho próprio e serve em janela estreita
    from eldorado.base.painel import dados
    assert {"farol-motor.js", "farol-gestao.css", "farol-gestao.js", "farol-cena.js", "farol-drive.js"} <= set(dados.VERSIONADOS)


def test_o_farol_tem_um_menu_so_e_cada_parte_ocupa_a_tela_inteira():
    """R79 (titular, 24/12, 23h12): «O farol tem diversas telas divididas ao meio […] os icones do topo do farol está se repetindo abaixo».
    Muda a trava da R75 (24/12, 17h59) só na gaveta e no segundo botão central; a linha do tempo e as cinco fases continuam na tela inicial."""
    p, menu, html, js, css = ((PAGINA / n).read_text(encoding="utf-8") for n in ("dashboard.html", "amc-menu.js", "farol.html", "farol-gestao.js", "farol-gestao.css"))
    assert all(f'id="{i}"' in html and f'id="{i}"' in p for i in ("amc-topo", "amc-stage", "pv-titulo"))                     # o botão central é o mesmo do painel
    nomes = re.findall(r'\["(\w+)","([^"]+)"\]', re.search(r'const AREAS=\[(.+?)\];', js).group(1))
    assert [n for _, n in nomes] == ["Projetos e editais", "Agenda", "Associação", "Empresas e Entidades", "Biblioteca"]     # R117: a quinta parte; R82: quatro partes; R88: o que cada uma reúne
    assert all(f'"{n}":"{k}"' in menu for k, n in nomes)                                       # o sub-botão leva à parte de mesmo nome
    # R80 (24/12, 23h52): «os botões replicam ainda os mesmos botões do botão central no topo padrão». O menu é só o do topo; nenhuma faixa repete os nomes
    assert "fg-console" not in html + js + css and "<nav" not in html + js and "amc-sub-1{display:none" not in css and "birdSVG" not in js
    assert 'querySelectorAll("#amc-sub-1 .amc-opt")' in js                                      # a parte em uso fica marcada no próprio topo
    # a mesa e a parte em uso ficam no mesmo lugar, uma de cada vez
    ordem = [html.index(f'id="{i}"') for i in ("fg-corpo", "pv-titulo", "fg-mesa", "fg-parte", "fg-pagina", "farol-caso")]
    assert ordem == sorted(ordem) and ordem[-1] < html.index("</main>") and "<aside" not in html
    assert 'B.hidden=abre;$("fg-parte").hidden=!abre;' in js
    fases = re.findall(r'\["([^"]+)",\[((?:"\w+",?)+)\],"', re.search(r"const FASES5=\[(.+?)\];\n", js).group(1))
    assert [n for n, _ in fases] == ["Inscrição", "Resultado", "Aprovado", "Execução", "Contas"]
    estados = {e for _, nomes_ in fases for e in re.findall(r"\w+", nomes_)} | {"encerrada"}
    assert {f[0] for f in gestao.para_a_pagina()["questionario"]["fases"]} - {"dispensada"} <= estados   # nenhum projeto fica sem fase na tela
    assert "TD=T.map(daAssoc)" in js and "function linhaDoTempo(A)" in js and "sem prova" in js           # todas as associações, com o histórico e a prova de cada evento
    assert "Próximo passo" in js and 'class="fg-volta"' in html and "Voltar<em> para" in html and "tela.todas=true" in js
    assert "amcPeloEndereco" in p and "amcPeloEndereco" in menu                                 # quem volta ao painel cai na página que escolheu
    for fonte in re.findall(r"url\((arte/[^)]+)\)", css):
        assert (PAGINA / fonte).exists(), fonte


def test_o_topo_do_farol_e_so_o_botao_central():
    """R82 (titular, 25/12): «Remova este topo da imagem e deixe so o botão central». Muda a trava da R80 só na imagem; o menu continua um só."""
    css, menu, html = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.css", "amc-menu.js", "farol.html"))
    assert "cabecalho" not in css + html and ".fg-arte{" not in css and 'id="amc-stage"' in html
    assert not re.search(r"\.fg #amc-topo\{position", css)                                         # o botão central fica onde fica no painel
    # o menu abre também pelo teclado e pelo toque; tocar fora fecha
    assert "if(!pg.classList.contains('is-open')) AMCMenu.toggle(true)" in menu and "AMCMenu.toggle(false)" in menu


def test_sete_partes_viraram_quatro_sem_perder_ferramenta():
    """R82 (titular, 25/12): «Veja quais abas podem ser reunidas […] sem perder nenhuma ferramenta […] Projetos e editais podem ser unificados.
    Agenda e inscrições podem ser unificados»."""
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    assert 'const MORA={edital:"hoje",editais:"hoje",caso:"hoje",inscricoes:"hoje",captacao:"hoje",conta:"associacao"}' in js
    telas = re.search(r"const TELAS=\{(.+?)\};", js).group(1)
    assert set(re.findall(r"(\w+):", telas)) == {"hoje", "agenda", "editais", "edital", "caso", "associacao", "inscricoes", "captacao", "empresas", "biblioteca", "conta"}   # os endereços antigos continuam abrindo
    assert "${faixa(fa,todos)}" in js
    assert "<h3>Cópia de segurança</h3>" in js and all(f'F.biblioteca("{x}")' in js for x in ("leis", "oportunidades", "prazos"))
    assert all(f'["{k}","{n}"]' in js for k, n in (("semana", "Semana"), ("mes", "Mês"), ("farol", "Tudo"), ("lista", "Lista")))
    painel = Path("eldorado/base/painel/dados.py").read_text(encoding="utf-8")
    assert '"aberturas": [' in painel and '"situacao": x.get("situacao")' in painel                # a Biblioteca chega ao Farol com a situação de cada lei


def test_a_agenda_e_o_farol_a_noite_e_as_datas_tem_botao_de_verdade():
    """R82 (titular, 25/12): «desenhe melhor o farol e faça um estilo com movimento e mais detalhado […] Use perfil de noite»."""
    cena, js, html, css = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-cena.js", "farol-gestao.js", "farol.html", "farol-gestao.css"))
    assert '<body class="fg noite">' in html and "body.noite{" in css and "color-scheme:dark" in css
    assert "requestAnimationFrame" in cena and "prefers-reduced-motion:reduce" in cena and "IntersectionObserver" in cena and "document.hidden" in cena    # anda só à vista e respeita quem pede menos movimento
    for proibido in ("fetch(", "XMLHttpRequest", "import(", "http://", "https://", "THREE"):
        assert proibido not in cena, proibido                                                     # nada de fora
    assert 'data-b="${esc(chaveB(e))}"' in js and "cena.aponta(" in js and 'aria-hidden="true" hidden></div>' in html   # o desenho é enfeite; a data é botão
    assert 'if(!CENA_)t.v="lista"' in js                                            # sem o desenho, a agenda abre em lista


def test_nenhuma_tela_do_farol_se_divide_ao_meio():
    """R79: nada abre ao lado, e dentro de cada parte uma coisa fica embaixo da outra."""
    js, css, farol, base = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol-gestao.css", "farol.js", "farol.css"))
    assert not re.search(r'class="[^"]*\bc[3-8]\b', js) and "<aside" not in js + farol
    assert "gaveta" not in js + css and "position:fixed;right:0" not in css
    assert not re.search(r"\.fx-duas\{[^}]*grid-template-columns", base) and not re.search(r"\.qz\{[^}]*grid-template-columns", css)
    assert re.findall(r'\["(\w+)","(O que juntar|Passo a passo|Andamento|Regras e base legal)"', js) == [("juntar", "O que juntar"), ("passos", "Passo a passo"), ("andamento", "Andamento"), ("regras", "Regras e base legal")]
    assert "function poeSelos(" in js                                                           # os pontos em aberto aparecem nas etapas


def test_as_emendas_se_ligam_ao_farol_sem_mandar_nada_da_associacao():
    """Titular, 24/12: o painel de emendas, com os pagamentos, integrado ao Farol. O cruzamento é feito no navegador."""
    js, motor = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol-motor.js"))
    assert '"captacao/emendas","Emendas parlamentares"' in js and "function umParlamentar" in js
    assert 'e.cnpj===doc?"cnpj":""' in motor and "Achada pelo nome" in js            # sem CNPJ, a tela manda conferir
    assert "As emendas não carregaram agora." in js                                  # sem o arquivo, a tela diz e não inventa
    assert "A situação da emenda no painel da Prefeitura é a de" in js               # a data da leitura aparece


def test_o_cronograma_do_plano_nao_sai_invertido():
    """A etapa curta no fim do plano saía de outubro a setembro: o começo era arredondado para cima (24/12)."""
    motor = (PAGINA / "farol-motor.js").read_text(encoding="utf-8")
    assert "Math.min(meses-1,Math.floor(q*meses+1e-9))" in motor
    planos = json.loads(Path("config/farol_gestao/planos.json").read_text(encoding="utf-8"))
    for nome, f in planos["formatos"].items():
        for etapa, i0, i1, _ in f["etapas"]:
            assert 0 <= i0 < i1 <= 1, (nome, etapa)


def test_o_painel_nao_trava_quando_a_lista_de_empresas_nao_vem():
    """Sem o arquivo da lista, desenhaApoiadores chamava carregaEmpresas de novo, sem fim (achado em 24/12)."""
    painel = (PAGINA / "farol-empresas.js").read_text(encoding="utf-8")                       # R117
    assert "return window.EMP=window.EMP||{empresas:[],erro:true}; };" in painel


def test_do_farol_se_chega_a_pagina_escolhida_do_painel():
    """O painel abre antes de amc-menu.js: sem o pedido no fim do arquivo, «Biblioteca» caía no início (24/12)."""
    menu = (PAGINA / "amc-menu.js").read_text(encoding="utf-8")
    assert "if(!NO_FAROL()) window.amcPeloEndereco(); };" in menu and "document.addEventListener('DOMContentLoaded',abre); else abre();" in menu


def test_conferencia_e_rascunho_da_ia_aparecem_na_tela():
    """R78 na tela: o que impede o envio fica no alto do projeto, o Word do órgão entra em Papéis e o rascunho da IA é dito onde aparece."""
    js, farol, html, doc = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol.js", "farol.html", "farol-documentos.js"))
    assert html.index('id="fg-fase"') < html.index('id="fg-conf"') < html.index('id="fg-tela"')      # antes das partes do projeto
    assert "Ainda não envie" in js and "arquivos:pPapeis" in js and "Trazer o Word do órgão" in js and "M.preencherDoOrgao(" in js
    assert js.count("rascunho da IA") >= 1 and "rascunho da IA, leia antes de enviar" in farol and 'case "li-ia"' in farol
    assert "_passa?" in js and "_precos?" in js and "_levantar?" in js
    assert "na parte Decisão" not in doc and "na parte Decisão" not in farol                          # a tela se chama «Posso participar?»


def test_o_farol_usa_o_vidro_o_titulo_e_as_abas_do_eldorado():
    """R84 (titular, 25/12, 9h10): «Os dashboards estão no eldorado com fundo estilo vidro. Copie este design nos dashboards do Farol […] Abaixo do
    botão central do eldorado tem o nome da pagina com uma linha colorida. Faça este estilo no Farol também. Use como exemplo para os botões a aba de
    oportunidades abertas»."""
    css, menu, painel, html, js = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.css", "amc-menu.css", "dashboard.html", "farol.html", "farol-gestao.js"))
    # o vidro dos quadros é o mesmo de Arquivados e do Legislativo, com as mesmas medidas
    vidro = "linear-gradient(90deg,rgba(255,255,255,.2),rgba(255,255,255,.03) 25%,rgba(255,255,255,0) 60%,rgba(255,255,255,.1)),color-mix(in srgb,#85C1EA 14%,rgba(14,24,48,.62))"
    assert vidro in painel and f"--vd:{vidro}" in css
    for quadro in (".as{background:var(--vd)", "#fg-fase{", ".fg-cx,.fg .cartao{background:var(--vd)", ".fi{border:0;box-shadow:var(--vc-s)"):
        assert quadro in css, quadro
    # o nome da página fica embaixo do botão central, com o fio colorido do painel
    assert html.index('id="fg-topo"') < html.index('id="pv-titulo"') < html.index('id="fg-mesa"')
    assert re.search(r'<div id="pv-titulo"><h1 id="fg-tit"[^>]*>[^<]+</h1><span class="pv-fio" aria-hidden="true"></span></div>', html) and ".pv-fio{" in menu
    # as abas têm ícone, nome e conta, e a escolhida tem o fio azul e amarelo
    for medida in ("rgba(255,255,255,.045)", "rgba(255,255,255,.12)", "rgba(255,255,255,.15)", "linear-gradient(90deg,#85C1EA,#F6EA07)"):
        assert medida in menu and medida in css, medida
    assert '<span class="pv-ic"><svg viewBox="0 0 48 48"' in js and 'class="pv-tx"' in js
    abas = set(re.findall(r'\["((?:captacao|associacao)/\w+|agenda|todas|prazo|permanente|fechadas|posso|chance|ideias|juntar|passos|andamento|regras)","', js))
    icones = re.search(r"const IC=\{(.+?)\n?const icone=", js, re.S).group(1)       # R114: a lista única trouxe as abas todas, prazo, permanente e fechadas
    assert len(abas) >= 13                                                                      # as cinco da Associação viraram uma ficha só (R90)
    for k in abas:
        assert re.search(rf"(?<![\w-]){k.split('/')[-1]}[:=]", icones), k


def test_a_empresa_vem_do_ranking_e_o_pedido_abre_o_processo():
    """R84 (titular, 25/12, 9h10): «Apenas o eldorado faz monitoramento de empresas e tendo a possibilidade de criar um pedido de destinação de recursos,
    apenas a partir dai gera um processo o Farol em que a empresa terá um pedido em andamento».
    R117 (titular, 31/12): o Ranking, com as empresas de Goiás e o pedido, passou para o Farol, na parte Empresas e Entidades; o pedido continua o mesmo."""
    js, painel, pedido, menu = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol-empresas.js", "empresas-pedido.js", "amc-menu.js"))
    assert "function tEmpresas" not in js and "function umaEmpresa" not in js and "Buscar empresa" not in js          # a lista é uma só: a do Ranking
    assert '"empresas-pedido.js"' in (PAGINA / "farol.html").read_text(encoding="utf-8") and "AMCPedidos.tela(el,window.EMPV.lista)" in painel   # e está no Ranking de empresas
    assert painel.count("AMCPedidos.botao(e)") == 1 and "AMCPedidos.bloco(e)" in painel and "AMCPedidos.pedirDoRanking(x)" in painel   # na linha, na ficha e no pergaminho
    assert all(x in pedido for x in ("Por que combina", "O que levar para a conversa", "Aproveite a ida: empresas perto", "Ver no mapa", "todas as cidades"))   # nenhuma ferramenta se perdeu
    assert all(x in js for x in ("Roteiro de 20 minutos", "Pedido de visita em Word", "Proposta em Word", "Acompanhamento", "async function migraEmpresas()"))
    # o pedido passa só pelo navegador: nada vai para fora
    assert 'FILA="amc_farol_pedidos"' in pedido and 'kPedidos="amc_farol_pedidos"' in js and "function recebePedidos()" in js
    for proibido in ("XMLHttpRequest", "sendBeacon", "method:", "api.github"):
        assert proibido not in pedido, proibido
    assert re.findall(r"fetch\(`([^`]+)`", pedido) == ["dados/${n}.json?t=${Date.now()}"] and "Nada é enviado à empresa" in pedido
    assert "^empresas" in menu and 'AS_EMPRESAS="#empresas/goias"' in js
    from eldorado.base.painel import dados
    assert "empresas-pedido.js" in dados.VERSIONADOS


def test_o_passaro_do_farol_olha_para_o_cursor():
    """R84 (titular, 25/12, 9h10): «O passaro no topo do farol na parte Agenda deve ter o mesmo movimento do ícone superior central, sem o icone e letras.
    Ao mover o mouse ele vai virar para onde está o cursor»."""
    cena, js, menu = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-cena.js", "farol-gestao.js", "amc-menu.js"))
    assert "V.Bird = class" in menu and "new V.Bird(cx,60)" in cena and "window.FarolAve(X)" in js      # é o mesmo pássaro, não uma cópia
    assert 'G.addEventListener("pointermove"' in cena and "b.face=f" in cena
    assert all(x in cena for x in ("b.chirp()", "b.ruffle()", 'b.anim("hop"', "b.path(")) and "A.reduced()" in cena


def test_a_cena_do_farol_e_aberta_sem_casas_e_o_passaro_fica_reto():
    """R85 (titular, 25/12, 14h11 e 14h13): «remova as casas do farol», «Diminua os icones de opções entre a lua e o farol», «Diminua os icones dos
    barcos», o pássaro «está torto e fora do design original de angulo» e «deixe na perspectiva que tinha antes a imagem»."""
    cena, js, css = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-cena.js", "farol-gestao.js", "farol-gestao.css"))
    assert "CASA" not in cena and "a cidade" not in cena                                # nem as casas da ilha nem as da costa
    ave = cena[cena.index("G.FarolAve="):cena.index("const R=Math.random")]
    assert "b.ob" not in ave and "atan2" not in ave and "b.face=f" in ave                # parado, só vira de lado: nunca inclina
    assert "X=x-w*PE" in ave and ".fg-ave .face{transform-origin:64.7% 50%" in css       # os pés ficam na ponta da cúpula, dos dois lados
    assert "alto=W_>900?206:" in js and "/8.95,w*.05)" in cena                           # o enquadramento aberto, com céu acima do farol
    assert float(re.search(r"const BARCO=([.\d]+);", cena)[1]) <= .5
    assert ".mar .ag .ag-barra .pv-ic{width:26px" in css and ".fg-abas .pv-ic{display:grid;place-items:center;width:46px" in css


def test_excluir_a_associacao_tem_arquivo_e_volta_e_nao_ha_exemplo_inventado():
    """R86 (titular, 25/12, 14h15): «Remova exemplo da associação da vila nova», «Não encontrei opção de excluir ela» e «Ao excluir deve ter opção de
    recuperar caso seja excluido pro acidente, criando uma arquivo»."""
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    assert "function exemplo(" not in js and 'bt("exemplo"' not in js and "Órgão inventado" not in js
    assert js.index("tiraExemplo();registra()") > 0                                       # quem abriu a Vila Nova não a vê mais
    assert 'bt("assoc-apaga","Excluir",{id:a.id}' in js and 'bt("assoc-apaga","Excluir",{id:x.id}' in js      # ao lado do nome e na cópia
    x = js[js.index("async function excluir(id){"):js.index("function lugarPara(")]
    assert x.index("pergunta(") < x.index("farol-excluida-") < x.index("guardaNoLixo(") < x.index("saiDaLista(")   # confirma, baixa, guarda e só então tira
    assert "if(!k)return avisa(SEM_ESPACO)" in x and '"Desfazer"' in x
    assert "cofre.tira" not in x                                                          # as provas só saem no Apagar de vez
    assert js.count('doArquivo("Recuperar de um arquivo"') == 3 and 'd.m==="volta"' in js
    t = js[js.index("async function trazerCopia(f){"):js.index("const kLixo=")]
    assert t.index("guardaNoLixo(") < t.index("F.trazer(")                                # a cópia por cima guarda antes o que havia


def test_os_dois_feixes_brilham_na_agua_e_a_base_e_a_ilha_sao_detalhadas():
    """R87 (titular, 25/12, 19h02): «Um dos feixes do farol está sem apresentar brilho na agua» e «Corrija a base do farol e a ilha dele»."""
    js = (PAGINA / "farol-cena.js").read_text(encoding="utf-8")
    m = js[js.index("function mar(t){"):js.index("const TOPO=")]
    assert "luz(sx,sy,X,Z)" in m and "a=Math.abs(at)" in js                               # o rastro vale para a frente e para as costas da luz (R94)
    assert "raio(sg,sg>0?1:1-.3*mira)" in js                                              # e o segundo feixe tem a mesma força (R89)
    assert "m(B[k],B[i],t0)].reverse()" not in js                                         # as paredes não ficam mais do avesso
    for peca in ("torreao(FRENTE,0)", "BEIRA=[]", "function raso(t)", "function espuma(t)", "k.fora([a,b,c],C,w)"):
        assert peca in js, peca
    q = js[js.index("function quadro(t){"):]
    assert q.index("raso(t);") < q.index("pinta(M.ILHA);espuma(t);") < q.index("pinta(M.TORRE)") < q.index("pinta(M.FRENTE)")


def test_projetos_e_editais_reune_a_captacao_e_o_ultimo_botao_e_so_a_biblioteca():
    """R88 (titular, 25/12, 19h05): «Roteiro do Ministerio Publico deve estar dentro do botão abertas o ano todo», «O botão abertas o ano todo deve estar dentro de
    projetos e editais», emendas, pedidos e leis «devem estar na parte Projetos e editais» e «O último botão deve ser somente Biblioteca»."""
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    p = js[js.index("const grupoPr=at=>"):js.index("const grupoEd=at=>")]
    # R114 (titular, 31/12/2026): «junte os editais abertos com abertos o ano todo»: a aba das abertas entrou em Editais abertos
    assert re.findall(r'\["([\w/]+)","([^"]+)"', p) == [("hoje", "Projetos"), ("editais", "Editais abertos"),
        ("captacao/emendas", "Emendas parlamentares"), ("captacao/pedidos", "Pedidos a empresas"), ("captacao/leis", "Leis de incentivo")]
    b = js[js.index("const grupoEd=at=>"):js.index("function verEvento(")]
    assert 'grupoPr("editais")' in b and '["inscricoes/roteiro-mp","Roteiro do Ministério Público"]' in b and '"editais/prontos"' in b
    assert all(f'${{{x}}}' in js for x in ('grupoPr("hoje")', 'grupoPr("editais")', 'grupoEd("editais")', 'grupoEd("inscricoes/roteiro-mp")', 'grupoEd("editais/prontos")'))
    assert "grupoAg" not in js and "Partes da agenda" not in js and "Partes da captação" not in js
    # a Biblioteca: as leis, os parâmetros e o passo a passo saem dos arquivos que o Farol usa, e a busca olha todas as partes
    t = js[js.index("function bPassos("):js.index("function tBiblioteca(")]
    assert all(x in t for x in ("G.inscricoes", "G.roteiro_mp", "DOCS()", "PRM.marcos", "G.incentivos", "G.fases", "PRM.pesos", "PRM.cores", "G.feriados", "G.ferramentas"))
    assert '(a==="biblioteca"||a==="ajuda")' in js                                                 # os endereços antigos levam à Biblioteca
    g = gestao.para_a_pagina()
    assert all(f.get("passos") for f in g["inscricoes"]) and len(g["incentivos"]) >= 18            # todo procedimento mapeado tem o seu passo a passo


def test_os_feixes_formam_uma_linha_so_e_o_periodo_muda_so_os_barcos():
    """R89 (titular, 25/12, 19h52): «entenda o angulo deles para corrigir», «Remova o efeito paralaxe» e «Os icones de semana e mês devem apenas mudar os barcos»."""
    cena, js, css = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-cena.js", "farol-gestao.js", "farol-gestao.css"))
    assert "dx=v.x*sg,dy=v.y*sg" in cena and "tau" not in cena                                      # os dois feixes usam a mesma direção, um em cada sentido
    assert "mxA" not in cena and "X0=(cxs-Lx)/u;" in cena                                           # a câmera não anda com o mouse
    prova = _node("""
      const c=new Proxy({createLinearGradient:()=>({addColorStop(){}}),createRadialGradient:()=>({addColorStop(){}}),measureText:t=>({width:7*String(t).length})},{get:(o,k)=>k in o?o[k]:()=>{},set:(o,k,v)=>(o[k]=v,true)});
      globalThis.document={hidden:false};const tela=()=>({getContext:()=>c,isConnected:true,width:0,height:0});
      new Function(require("fs").readFileSync("eldorado/base/painel/pagina/farol-cena.js","utf8")).call(globalThis);
      const F=globalThis.FarolCena(tela(),{dpr:1,tela});F.mede(1440,868,160,206);const l=(n,v)=>Array.from({length:n},(_,i)=>({id:"b"+(i+v),d:(i+1)/(n+1),cor:"#FF6B5A",data:"01/01",titulo:"x"}));
      F.barcos(l(5,0),[]);let pior=0;for(let k=0;k<200;k++){F.gira(.05);const v=F.estado().linha;pior=Math.max(pior,Math.abs(v.y*v.ate)/1440);}
      F.aponta("b3");for(let k=0;k<200;k++)F.gira(.05);const e=F.estado(),b=e.B.find(x=>x.id==="b3");
      const antes=e.B.map(x=>[x.id,x.x]);F.barcos(l(5,2),[]);const j=F.estado().B.find(x=>x.id==="b3"),sai=j.x;for(let k=0;k<60;k++)F.gira(.05);
      process.stdout.write(JSON.stringify({pior,mira:e.mira,foco:Math.hypot(e.foco[0]-b.x,e.foco[1]-b.z),sai:Math.abs(sai-antes.find(x=>x[0]==="b3")[1]),chega:Math.abs(F.estado().B.find(x=>x.id==="b3").x-sai)}));""")
    assert prova["pior"] < .12 and prova["mira"] > .98 and prova["foco"] < .05                       # varrendo, a ponta da luz quase não sobe nem desce; com data escolhida, vai ao barco
    assert prova["sai"] < .01 and prova["chega"] > .5                                               # o barco parte de onde estava e navega até o lugar novo
    assert "semana:[7," in js and "mes:[30," in js and 'if(t.v!=="lista")return `<div class="ag">' in js
    assert 'class="sem"' not in js and 'class="mes"' not in js and ".mes{" not in css                # a semana e o mês não têm mais janela própria
    assert "a.data.localeCompare(b.data)" in js and "Inscrições e visitas" in js


def test_o_brilho_na_agua_anda_junto_com_o_feixe_na_volta_inteira():
    """R94 (titular, 26/12, 21h20): «Observe que não estão sincronizados o brilho e a luz, devendo ser corrigido»."""
    cena = (PAGINA / "farol-cena.js").read_text(encoding="utf-8")
    assert "facho" not in cena and "luzR" not in cena                                               # não há segunda conta para o ângulo da água
    prova = _node("""
      const c=new Proxy({createLinearGradient:()=>({addColorStop(){}}),createRadialGradient:()=>({addColorStop(){}}),measureText:t=>({width:7*String(t).length})},{get:(o,k)=>k in o?o[k]:()=>{},set:(o,k,v)=>(o[k]=v,true)});
      globalThis.document={hidden:false};const tela=()=>({getContext:()=>c,isConnected:true,width:0,height:0});
      new Function(require("fs").readFileSync("eldorado/base/painel/pagina/farol-cena.js","utf8")).call(globalThis);const sai=[];
      for(const [w,h,pe,alto] of [[1680,900,160,206],[1024,820,160,206],[390,844,230,300]]){const F=globalThis.FarolCena(tela(),{dpr:1,tela});F.mede(w,h,pe,alto);
        F.barcos(Array.from({length:9},(_,i)=>({id:"b"+i,d:(i+1)/10,cor:"#FF6B5A",data:"01/01",titulo:"x"})),[]);let lado=0,troca=0;
        for(let g=0;g<360;g+=3){const a=g*Math.PI/180;F.quadro(1,a>Math.PI?a-2*Math.PI:a,0);const {linha:v,mar:m}=F.estado();lado=Math.max(lado,Math.abs(v.x*v.ate-m.x*m.ate)/w);if(v.y*m.y>1e-9)troca++;}
        let barco=0;for(let i=0;i<9;i++){F.aponta("b"+i);for(let k=0;k<240;k++)F.gira(.04);F.quadro(1);const {linha:v,mar:m,B}=F.estado(),b=B.find(x=>x.id==="b"+i);barco=Math.max(barco,Math.abs(v.A[0]+v.x*v.ate-b.s[0]),Math.abs(m.bx+m.x*m.ate-b.s[0]));}
        sai.push({lado,troca,barco});}
      process.stdout.write(JSON.stringify(sai));""")
    for p in prova:
        assert p["lado"] < .001 and p["troca"] == 0, p                                              # a ponta da mancha fica na vertical da ponta da luz, na volta inteira
        assert p["barco"] < 3, p                                                                    # com data escolhida, a luz e a mancha chegam ao mesmo barco


def test_a_associacao_e_uma_ficha_so_e_o_drive_guarda_sem_expor_nada():
    """R90 (titular, 25/12, 19h52): «Organize as informaçoes da associação para aparecer em um único local» e «envie para o Google Drive»."""
    js, drive, html = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol-drive.js", "farol.html"))
    t = js[js.index("function tAssociacao("):js.index("/* ---------- onde os dados ficam")]
    assert re.findall(r'\$\{parte\("(\w+)"', t) == ["questionario", "linha", "documentos", "projetos", "guardado"] and "abas(" not in t
    # o repositório é público: nenhum endereço do Drive, chave ou página do cadastro no código
    for texto in (js, drive, html):
        assert not re.search(r"macros/s/[\w-]{20,}/exec|AKfyc|AMC1\.[\w-]{20,}|advogadogoiano", texto)
    assert "api.github.com" not in js + drive and 'credentials:"omit"' in drive
    prova = _node("""
      const m=new Map();globalThis.localStorage={getItem:k=>m.has(k)?m.get(k):null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)};const pedidos=[];
      globalThis.fetch=async(u,o)=>{const d=JSON.parse(o.body);pedidos.push(d.acao);return {json:async()=>d.acao==="guarda"?{ok:true,url:"https://drive.google.com/x",tem:["f1"]}:{ok:true,pagina:"https://exemplo.test/c/"}};};
      new Function(require("fs").readFileSync("eldorado/base/painel/pagina/farol-drive.js","utf8")).call(globalThis);const D=globalThis.FarolDrive,M=require("./eldorado/base/painel/pagina/farol-motor.js");
      const cod=o=>"AMC1."+Buffer.from(JSON.stringify(o)).toString("base64url"),k="k".repeat(40),bom="https://script.google.com/macros/s/"+"a".repeat(30)+"/exec",nega=x=>{try{D.abreCodigo(x);return false;}catch(e){return true;}};
      (async()=>{await D.liga(cod({u:bom,k}));const A=[{id:"f1",nome:"a",tamanho:3,dados:new ArrayBuffer(3)},{id:"f2",nome:"b",tamanho:3,dados:new ArrayBuffer(3)}],E={perfil:{razao_social:"X"}};pedidos.length=0;await D.guarda("a",E,A);const um=pedidos.slice();await D.guarda("a",E,A);
      const P=[{id:"representante",tipo:"texto",onde:"perfil.representante"},{id:"cnpj",tipo:"texto",onde:"perfil.cnpj"},{id:"contador",tipo:"sim",onde:"resp.contador"}],Y={perfil:{representante:"Ana"}};
      D.junta(Y,{respostas:{representante:"Outra",cnpj:"1",contador:"<b>"},eventos:[{titulo:"Festa",ano:"2024"}]},P,M.responder,(e,q)=>M.resposta(e,q,{},"2026-12-25"),p=>p+"1","2026-12-25");
      process.stdout.write(JSON.stringify({um,total:pedidos.length,ruins:[nega("oi"),nega(cod({u:"https://outro.com/exec",k})),nega(cod({u:bom,k:"curta"}))],Y}));})();""")
    assert prova["um"] == ["guarda", "arquivo"] and prova["total"] == 2                             # só o arquivo que falta sobe, e o que não mudou não vai de novo
    assert prova["ruins"] == [True, True, True]
    assert prova["Y"]["perfil"]["representante"] == "Ana" and prova["Y"]["perfil"]["cnpj"] == "1"   # o cadastro completa e não troca o que já estava escrito
    assert "contador" not in prova["Y"].get("respostas", {}) and prova["Y"]["perfil"]["experiencias"][0]["titulo"] == "Festa"
