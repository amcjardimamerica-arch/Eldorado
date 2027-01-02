"""O que o revisor independente achou nas telas e na publicação do painel (25/12/2026; R10, R11, R20, R31, R40, R45, R46, R53, R60, R69).

1. O item que o Claude dispensou aparece dispensado: o Farol mostrava a certidão antiga em 16 campos e calculava um prazo fatal de recurso que não há.
2. A publicação do painel importa o veredito que acabou de chegar: faltavam-lhe duas bibliotecas, e 32 de 33 publicações saíram sem ele.
3. A ficha acompanha a certidão gravada depois da validação: a capa dizia «R$ 4 mil» e o checklist da mesma página, «R$ 4,17 milhões».
4. O Cartório conta as abertas pela régua única: somava 32 programas de lei e um livro do arquivo, e apontava o item fraco errado.
5. A Sala não fica verde com leitura velha: «3 em voo» medido na véspera, e o Vigia, que roda de 30 em 30 minutos, parado há uma semana.
6. A ficha do Cartório e o mapa mostram a certidão do edital, como a página do livro: ali valia outra em 99 itens de 37 livros.
7. Em janeiro, o calendário de cada motor volta a dezembro: o mês anterior era «2027-00», e os 56 botões nasciam desligados.
8. O relatório «Para a sua decisão» conta o ouro do livro que reabriu: a coluna nova no meio da consulta empurrou a do selo."""
import io
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import threading
import tomllib
from datetime import date, datetime, timedelta, timezone
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from conftest import AGORA, ev, livro
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from test_edicao_nova_2512 import NOVA, Linha, _fonte, _programa
from test_farol_gestao_2412 import _roda
from test_manutencao_cartorio_2412 import _raiz
from test_manutencao_sala_2412 import T, _ha, _medir
from test_manutencao_sala_2412 import _livro as _na_etapa
from test_pagina_do_livro_2512 import _paginas

from eldorado.base.cartorio import auditoria
from eldorado.base.cartorio.historia import historia_completa
from eldorado.base.cartorio.regua import regua
from eldorado.base.cerebro import pilotos_permanentes
from eldorado.base.comandante import apresentar
from eldorado.base.farol import casos
from eldorado.base.nucleo.eventos import criar, ler
from eldorado.base.painel import cartorio as tela_do_cartorio
from eldorado.base.painel import sala
from eldorado.base.painel.dados import Sistema, _editais
from eldorado.base.painel.enquadramento import montar as enquadrar

PAINEL = Path("eldorado/base/painel/pagina/dashboard.html")


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _aberto(lid: str, fase: str = "farol", estrela: str = "sem", selo: str = "sem", **dados) -> list:
    """Um livro de prazo aberto numa etapa, com a estrela e o selo."""
    return [livro(lid, f"k-{lid}", link_oficial=f"https://orgao.gov.br/{lid}.pdf"),
            ev("livro.passagem", livro_id=lid, de=None, para=fase, em=AGORA, autorizado_por="regencia", motivo="t"),
            ev("livro.decupado", livro_id=lid, situacao_prazo="aberta", inscricao_fim=NOVA.isoformat(), validacao="aprovado", validado_em=AGORA, **dados),
            ev("selo.calculado", id=lid, estrela=estrela, selo_livro=selo, atualizado_em=AGORA)]


def _item(lid: str, item: str, valor: str | None, fase: str = "certificacao", situacao: str = "comprovado", **dados):
    """A certidão de um item, com o trecho e a página da prova."""
    return ev("certidao.gravada", **{"livro_id": lid, "item": item, "valor": valor, "fase": fase, "situacao": situacao, "trecho": valor, "pagina": 1, "em": AGORA, **dados})


# ------------------------------------------------------------------------------- 1. o que o Claude dispensou
def _node(js: str) -> str:
    if not shutil.which("node"):
        pytest.skip("sem o node nesta máquina")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return r.stdout


def test_o_item_que_o_claude_dispensou_nao_volta_pela_certidao_antiga(gravador, bancos, tmp_path):
    """R11, R31, R40. No L-71793fd77976440f, do Farol, a leitura automática dizia recurso em «30 (trinta) dias», o Claude leu no edital que não há
    recurso, e o caso marcava 21/07/2027 como prazo fatal. O livro igual também não põe de volta o que foi dispensado neste."""
    porque = "não se aplica a este edital porque a seleção é direta e não há essa fase"
    sai = {i: _item("P", i, None, "verificacao externa", "dispensado", pagina=None, justificativa=porque) for i in ("Prazo de recurso", "Valor", "Anexos")}
    assert gravador.aplicar([*_aberto("P"), *_aberto("IGUAL"), *(ev("livro.links", id=x, link_oficial=f"https://fundacao-x.org.br/{x}", atualizado_em=AGORA) for x in ("P", "IGUAL")),
                             _item("P", "Objeto", "apoio a projetos culturais"), _item("P", "Requisitos", "associações sem fins lucrativos"),
                             _item("P", "Prazo de recurso", "30 (trinta) dias"), _item("P", "Valor", "R$ 37,5 milhões"), _item("P", "Resultado", "não informado"), *sai.values(),
                             ev("veredito.gravado", livro_id="P", origem="chrome", decisao="valido", em=AGORA),
                             *(_item("IGUAL", i, v) for i, v in {"Prazo de recurso": "30 (trinta) dias", "Anexos": "certidão negativa federal", "Modalidade": "chamada pública"}.items())]).ok
    sis = Sistema(_raiz(tmp_path))
    abertos, ids = sis.livros_abertos(), {"P", "IGUAL"}
    certs = sis.certidoes(ids)
    assert certs["P"] == {"Objeto": "apoio a projetos culturais", "Requisitos": "associações sem fins lucrativos", **dict.fromkeys(sai, "")}
    fichas = enquadrar(sis.bib, abertos, [], certs, sis.hoje)["enquadramento"]
    ficha = fichas[0]["editais"][0]
    assert (ficha["id"], ficha["valor"], [x["id"] for x in ficha["iguais"]]) == ("P", "", ["IGUAL"])
    caso = casos.montar(sis.bib, fichas, abertos, certs, [], sis.hoje)["P"]
    assert {k: caso[k] for k in ("recurso", "anexos", "resultado", "modalidade")} == {"recurso": "", "anexos": "", "resultado": "", "modalidade": "chamada pública"}
    assert {"certidao_federal": "edital"}.items() <= {x["id"]: x["origem"] for x in caso["documentos"]}.items()       # reunir um papel a mais não faz perder
    c = {"estado": "submetida", "datas": {"envio": "2027-01-10", "resultado": "2027-06-21"}}
    datas = _roda(["agora", "obrigacoes", {"e": {"id": "P"}, "f": caso, "c": c}], ["antes", "obrigacoes", {"e": {"id": "P"}, "f": {**caso, "recurso": "30 (trinta) dias"}, "c": c}])
    assert not [x for x in datas["agora"] if x["id"] == "recurso"] and [x["em"] for x in datas["antes"] if x["id"] == "recurso"] == ["2027-07-21"]

    # e os cartões dos editais abertos dizem que foi dispensado, e por quê (davam 202 itens dispensados por «não comprovado»)
    ed = next(e for f in _editais(sis)[3] for e in f["editais"] if e["id"] == "P")
    pagina = PAINEL.read_text(encoding="utf-8")
    grade = pagina[pagina.index("function gradeDoze(e,b){"):pagina.index("async function garanteAbertas(){")]
    itens = {x["item"]: x for x in json.loads(_node(f"const br=x=>x,AREA=x=>({{rotulo:x}});{re.search('^const DOZE=.*$', pagina, re.M).group(0)}{grade}"
                                                    f"console.log(JSON.stringify(gradeDoze({{}},{json.dumps(ed)})))"))}
    assert {i for i, x in itens.items() if x["comprovado"]} == {"Objeto", "Requisitos", *sai} and ed["comprovados"] == 5
    assert all(itens[i]["valor"] == f"dispensa: {porque}" and itens[i]["dispensado"] for i in sai) and not itens["Objeto"]["dispensado"]


# ------------------------------------------------------------------------------- 2. o veredito entra na publicação
SO_O_INSTALADO = """
import sys
livres = set(sys.argv.pop(1).split(","))
class SoOInstalado:
    def find_spec(self, nome, path=None, target=None):
        if path is None and nome not in livres and nome not in sys.stdlib_module_names and nome[0] != "_":
            raise ModuleNotFoundError(f"No module named {nome!r}", name=nome)
sys.meta_path.insert(0, SoOInstalado())
from eldorado.base.nucleo.comandos import app
app()
"""


def _instalados(pedido: str) -> set[str]:
    """Os módulos que o `pip install` de um fluxo traz: as bibliotecas pedidas, na versão que o pyproject fixa, e as de que elas precisam."""
    projeto = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]
    extras, fila, trazidas = projeto["optional-dependencies"], [], set()
    for p in shlex.split(pedido)[2:]:
        if p.startswith("."):
            fila += projeto["dependencies"] + [d for extra in re.findall(r"[\w-]+", p) for d in extras[extra]]
        elif not p.startswith("-"):
            assert p in {d for ds in extras.values() for d in ds}, f"{p}: não é a versão que o pyproject fixa"
            fila.append(p)
    while fila:
        r = Requirement(fila.pop())
        if canonicalize_name(r.name) not in trazidas and (r.marker is None or r.marker.evaluate({"extra": ""})):
            trazidas.add(canonicalize_name(r.name))
            fila += metadata.requires(r.name) or []
    return {"eldorado"} | {m for m, ds in metadata.packages_distributions().items() if any(canonicalize_name(d) in trazidas for d in ds)}


def test_a_publicacao_importa_o_veredito_so_com_o_que_ela_instala(linha, tmp_path):
    """R40: «importa os vereditos pendentes e aplica os eventos antes de gerar». O passo falhava em toda publicação com veredito à espera (a
    `price_parser` não estava lá) e seguia com um aviso. Aqui roda o próprio trecho do fluxo, e só existem as bibliotecas que o fluxo instala."""
    passos = [p.get("run", "") for p in yaml.safe_load(Path(".github/workflows/painel.yml").read_text(encoding="utf-8"))["jobs"]["publicar"]["steps"]]
    instalar, importar = (next(p for p in passos if x in p) for x in ("pip install", "eldorado vereditos"))
    linha.gravar(_aberto("P", "analise externa"))
    raiz, lote, trecho = _raiz(tmp_path), "lote-2026-12-24-externa", "o edital destina R$ 2,5 milhões a projetos de entidades sem fins lucrativos"
    item = {"item": "Valor", "valor": "R$ 2,5 milhões", "trecho": trecho, "pagina": 3, "url": "https://orgao.gov.br/P.pdf"}
    for arq, dado in ((f"lotes/{lote}", {"lote": lote, "livros": [{"livro_id": "P"}]}),
                      (f"vereditos/veredito-{lote}", {"lote": lote, "vereditos": [{"livro_id": "P", "decisao": "valido", "itens": [item]}]})):
        (raiz / "verificacao" / arq).parent.mkdir(parents=True, exist_ok=True)
        (raiz / "verificacao" / f"{arq}.json").write_text(json.dumps(dado, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/publica.py").write_text(SO_O_INSTALADO, encoding="utf-8")
    comando = tmp_path / "bin/eldorado"
    comando.write_text(f'#!/bin/sh\nexec "{sys.executable}" -W ignore "{tmp_path}/bin/publica.py" "{",".join(_instalados(instalar))}" "$@"\n')
    comando.chmod(0o755)
    r = subprocess.run(["bash", "-e", "-c", importar], cwd=raiz, capture_output=True, text=True, timeout=120,
                       env={**os.environ, "PATH": f"{tmp_path}/bin:{os.environ['PATH']}", "PYTHONPATH": str(Path.cwd())})
    assert r.returncode == 0 and "::warning::" not in r.stdout and "recusado" not in r.stdout, r.stdout[-300:] + r.stderr[-900:]
    linha.gravar(list(ler(raiz / "eventos")))
    assert [tuple(c) for c in linha.b.execute("SELECT valor, fase, situacao FROM certidao WHERE livro_id = 'P' AND item = 'Valor'")] == [
        ("R$ 2,5 milhões", "verificacao externa", "comprovado")]


# ------------------------------------------------------------------------------- 3. a ficha acompanha a certidão
def test_a_ficha_acompanha_a_certidao_gravada_depois_da_validacao(linha, monkeypatch):
    """R40, R46, R69: o valor completado depois da validação ficava só na certidão, em 386 livros do ensaio, 5 deles no Farol. A validação volta ao livro
    na passagem seguinte, também quando as duas gravações caem no mesmo segundo, e uma vez só."""
    dia = (date.fromisoformat(auditoria.VERSAO_DO_PRAZO[:10]) + timedelta(days=1)).isoformat()      # depois da versão, que manda validar tudo uma vez
    relogio = {"agora": f"{dia}T10:00:00+00:00"}
    monkeypatch.setattr(auditoria, "agora", lambda: relogio["agora"])                # a passagem inteira num segundo só: o pior caso

    def passagem():
        relogio["agora"] = f"{dia}T1{(n := int(relogio['agora'][12]) + 1)}:00:00+00:00"
        return n, linha.no(auditoria.no_auditar)[0]["auditados"], *linha.b.execute("SELECT valor_max, recurso_dias FROM livro_dados WHERE livro_id = 'P'").fetchone()
    trecho = "o edital destina R$ 4,17 milhões a projetos"
    linha.gravar([*_aberto("P"), *_aberto("UNIDO"), *_aberto("DESCARTADO"), *(_item(x, i, v) for x in ("P", "UNIDO", "DESCARTADO") for i, v in
                  (("Objeto", "apoio a projetos"), ("Prazo de inscrição", NOVA.strftime("até %d/%m/%Y")), ("Prazo de recurso", "30 (trinta) dias"))),
                  _item("P", "Valor", "R$ 4,17 mil", trecho=trecho)])
    assert passagem() == (1, 3, 4170.0, 30)                                             # esta mesma passagem completa o valor cortado
    linha.gravar([ev("livro.situacao", id="UNIDO", situacao="unido", atualizado_em=AGORA), *(_item(x, "Valor", "R$ 9 mil", em=relogio["agora"]) for x in ("UNIDO", "DESCARTADO")),
                  ev("livro.excluido_logicamente", id="DESCARTADO", justificativa_exclusao="t", atualizado_em=AGORA)])
    assert passagem() == (2, 1, 4_170_000.0, 30) and passagem()[:2] == (3, 0)           # o reunido a outro e o descartado não voltam
    h = historia_completa(linha.b, "P")
    capa, pagina = _paginas(h)[:2]
    linha.b.row_factory = None
    assert "R$ 4,17 milhões" == h["itens"]["Valor"]["valor"] and "R$ 4,17 milhões" in pagina and "R$ 4,2 milhões" in _paginas({**h, "livro": {**h["livro"], "estrela": "ouro"}})[0]
    linha.gravar([_item("P", "Prazo de recurso", None, "verificacao externa", "dispensado", pagina=None, em=relogio["agora"],
                        justificativa="não se aplica a este edital porque a seleção é direta, sem recurso")])
    assert passagem() == (4, 1, 4_170_000.0, None)                                      # a dispensa do Claude também muda a ficha
    linha.gravar([_item("P", "Anexos", "Anexo I", em="2099-01-01T00:00:00+00:00"), _item("P", "Resultado", "15/12/2099", situacao="contestado", em=relogio["agora"])])
    assert passagem()[:2] == (5, 0) and passagem()[:2] == (6, 0)                        # a data no futuro não prende o livro na fila; a contestada não é dado


def test_a_capa_mostra_a_quantia_certificada_que_a_ficha_nao_le_em_reais():
    """R40, R69: «US$ 7.000 a 20.000» estava no checklist e a capa dizia «—», em 17 das 255 abertas. O «R$ 8» que a régua recusa segue fora dela."""
    def capa(valor, situacao="comprovado", **ficha):
        h = {"livro": {"id": "P", "titulo": "Edital", "estrela": "ouro"}, "dados": ficha, "itens": {"Valor": {"situacao": situacao, "valor": valor}}}
        return re.search(r'class="lab">Valor</div><div class="num"(.*?)>(.*?)</div>', _paginas(h)[0]).groups()
    menor = ' style="font-size:32px"'
    assert capa("US$ 7.000 a 20.000") == (menor, "US$ 7.000 a 20.000")
    assert capa("sem mínimo/máximo; maioria entre US$ 25.000 e US$ 50.000 por ano, por 1 ou 2 anos") == (menor, "sem mínimo/máximo; maioria entre US$ 25.000 e US$ 50.000…")
    assert capa("4,17 milhões de reais, em 10 cotas", valor_max=4_170_000) == ("", "R$ 4,2 milhões")              # o número da ficha, na letra de sempre
    assert {capa(v) for v in ("R$ 8", "R$0,54", "a definir pela comissão", None)} | {capa("US$ 5.000", "dispensado")} == {("", "—")}


# ------------------------------------------------------------------------------- 4. as abertas do Cartório
def test_o_cartorio_conta_as_abertas_pela_regua_unica(gravador, bancos):
    """R46, R60: o programa de lei é contado à parte e o livro do arquivo não está aberto. Eram 288 abertas aqui e 255 em todas as outras telas."""
    assert gravador.aplicar([*_aberto("NO FAROL"), *_aberto("NA LINHA", "preparacao"), *_aberto("LEI", tipo_livro="mecanismo"), *_aberto("ARQUIVADO", "arquivo"),
                             *_aberto("DESCARTADO", "analise externa"), ev("livro.excluido_logicamente", id="DESCARTADO", justificativa_exclusao="t", atualizado_em=AGORA)]).ok
    b = bancos["biblioteca"]
    tela, _fichas = tela_do_cartorio.montar(b, None)
    marcas = {x["id"]: x["aberta"] for x in tela["certidoes"]}
    assert marcas == {"NO FAROL": True, "NA LINHA": True, "LEI": False, "ARQUIVADO": False}
    assert tela["linha_de_producao"]["fila_oportunidades"] == regua(b)["abertas"] == 2


# ------------------------------------------------------------------------------- 5. a leitura velha não é verde
def test_a_medida_velha_das_vagas_do_interceptador_nao_fica_verde(bancos, tmp_path):
    """R20, R45, R59: o quadro se renova a cada 15 minutos. Em dois meses, com o sistema vivo, 76 vezes ele passou de uma hora sem medir (a maior,
    12,8 h) e a Sala seguiu dizendo «em voo», em verde. Com livro pronto para voar, o piloto calado é sinal de perda; sem livro, só falta a leitura."""
    def quadro(ha_h: float):
        bancos["cerebro"].execute("DELETE FROM medicao")
        bancos["cerebro"].execute("INSERT INTO medicao (marcador, nivel, em, ponto, circulo, linhas, valor, motivo) VALUES "
                                  "('pilotos:vagas', 'componente', ?, 'v', 'v', 'v', 3, '3 Interceptador(es) em voo')", (_ha(ha_h),))
        i, etapa = _medir(bancos, tmp_path)
        return (*(i["pi_vagas"][k] for k in ("valor", "estado", "motivo")), "Interceptadores agora" in etapa["investigacao"]["motivo"])
    agora, velha = (3, "verde", "3 Interceptador(es) em voo", False), "última medida há 4 h: 3 Interceptador(es) em voo"
    assert quadro(0.9) == agora and quadro(4) == (None, "cinza", velha, False)
    _na_etapa(bancos["biblioteca"], "L-espera", "preparacao")
    assert quadro(0.9) == agora and quadro(4) == (3, "amarelo", f"{velha}; 1 livro(s) pronto(s) para voar", True)     # R20: vazio, só em cinza


def test_o_interceptador_sem_livro_para_voar_segue_medindo_as_vagas(monkeypatch, tmp_path):
    """A fila acabava com «1 em voo» escrito (38 vezes, 19 horas), porque só se media durante a rodada: a espera, que é operação (R59), ficaria sem leitura."""
    medidas = []

    class UmaVolta(threading.Event):
        def wait(self, _segundos=None):
            self.set()

    monkeypatch.setattr(pilotos_permanentes, "PARALELOS_INTERCEPTADOR", 0)
    monkeypatch.setattr(pilotos_permanentes, "_contexto", lambda dados, diario: (dados, sqlite3.connect(":memory:"), None, None))
    monkeypatch.setattr("eldorado.motores.pilotos.interceptador.fila", lambda con, hoje: [])
    monkeypatch.setattr("eldorado.base.nucleo.eventos._JA_EMITIDOS", {})                          # o que outro teste mediu há menos de 15 minutos
    diario = SimpleNamespace(pasta=tmp_path, emitir=lambda tipo, modulo, dados: medidas.append((tipo, dados["marcador"], dados["motivo"].split(" · ")[0])))
    pilotos_permanentes.voar_interceptador(tmp_path, diario, UmaVolta())
    assert ("medicao.registrada", "pilotos:vagas", "0 Interceptador(es) em voo") in medidas
    assert ("medicao.registrada", "piloto:interceptador", "aguardando: a fila de livros está vazia") in medidas


def test_o_fluxo_que_nao_roda_na_agenda_dele_sai_do_verde(monkeypatch):
    """R20, R45: o Vigia ficou mais de 12 h sem rodar 18 vezes em 35 dias, em verde. O limite sai da agenda de cada fluxo, para a semanal e a de três
    horários não acenderem à toa; o que falhou segue vermelho, e o que não tem agenda não atrasa."""
    execucao = {"status": "completed", "conclusion": "success", "event": "schedule", "html_url": "u", "run_started_at": _ha(20), "updated_at": _ha(20)}
    monkeypatch.setenv("GITHUB_TOKEN", "chave-de-teste")
    monkeypatch.setenv("GITHUB_REPOSITORY", "dona/repositorio")
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=0: io.BytesIO(json.dumps({"workflow_runs": [execucao]}).encode()))
    fluxos = {f["nome"]: f for f in sala._github(T)}
    vigia, farol, qualidade, ciclo = (fluxos[n] for n in ("Vigia", "Resultados dos editais (Farol)", "Qualidade", "Eldorado"))
    sala_js = (PAINEL.parent / "sala-controle.js").read_text(encoding="utf-8")            # R140: a Sala mora no Farol; a parte da página é a dos fluxos
    pagina = next(x for x in sala_js.split("\n(function(){") if "const luzFluxo=" in x)
    quadro = pagina[pagina.index('    $("nv-fluxos").innerHTML='):pagina.index('    $("nv-tempo").innerHTML=')]
    consts = "\n".join([*re.findall(r"^  const (?:e|n|idade|PT|atrasoFluxo)=.*$", pagina, re.M), re.search(r"  const luzFluxo=[\s\S]*?\};\n", pagina).group(0)])

    def tela(*casos):
        html = json.loads(_node(f"const X={{}},$=k=>X[k]??={{}},d={{fluxos:{json.dumps(casos)}}};{consts}{quadro}console.log(JSON.stringify(X['nv-fluxos'].innerHTML))"))
        return [(re.search('class="luz (\\w+)"', x).group(1), "atrasado" in x) for x in html.split("</button>")[:-1]]
    em = lambda f, h, **k: {**f, "idade_h": h, **k}  # noqa: E731
    assert tela(em(vigia, 11), em(vigia, 13), em(vigia, 168), em(vigia, 13, situacao="queued", conclusao=None)) == [("verde", False), *[("amarelo", True)] * 3]
    assert tela(em(farol, 20), em(farol, 30), em(qualidade, 150), em(qualidade, 200)) == [("verde", False), ("amarelo", True)] * 2
    assert tela(em(ciclo, 200), em(vigia, 1, conclusao="failure"), em(vigia, 200, conclusao="failure"), em(vigia, 1, conclusao="cancelled")) == [
        ("verde", False), ("vermelho", False), ("vermelho", True), ("cinza", False)]


# ------------------------------------------------------------------------------- 6. a mesma certidão em todas as telas
def test_a_certidao_do_edital_vale_em_todas_as_telas(gravador, bancos, tmp_path):
    """R31, R46: a do anúncio lida depois não troca o que o edital diz. No captacao-109, do Farol, o recurso era «15/10/2026» no Cartório e no mapa e
    «90 (noventa) dias» na página do livro."""
    b, recurso, anexos = bancos["biblioteca"], "Prazo de recurso", "Anexos"
    assert gravador.aplicar([*_aberto("P"), *(criar("documento.registrado", "t", {"url": f"https://x.org.br/{sha}", "sha256": sha, "tipo": tipo, "obtido_em": AGORA})
                                              for sha, tipo in (("anuncio", "html"), ("edital", "pdf"))),
                             _item("P", recurso, "90 (noventa) dias", documento_sha256="edital"), _item("P", recurso, "15/10/2026", documento_sha256="anuncio"),
                             _item("P", anexos, "Anexo I", documento_sha256="anuncio")]).ok
    tela, fichas = tela_do_cartorio.montar(b, None)
    mapa = Sistema(_raiz(tmp_path)).checklist(["P"])["P"]
    for item, certo in ((recurso, "90 (noventa) dias"), (anexos, "Anexo I")):                    # sem o edital, o anúncio vale
        assert historia_completa(b, "P")["itens"][item]["valor"] == fichas["P"]["itens"][item]["valor"] == mapa[item]["v"] == certo
    assert tela["certidoes"][0]["itens"] == {recurso: 1, anexos: 1}


# ------------------------------------------------------------------------------- 7. o calendário do motor na virada do ano
def test_o_calendario_do_motor_volta_ao_mes_anterior_tambem_em_janeiro():
    """R40: o botão liga quando há registro do mês anterior ao que está na tela, em qualquer mês do ano."""
    # R159 (titular, 02/01/2027): o calendário do motor são os quadrados da lista (bussola-motores.js); a regra do botão é a mesma
    js = (PAINEL.parent / "bussola-motores.js").read_text(encoding="utf-8")
    funcao = js[js.index("const mesDe="):js.index("const oMes=")]
    meses = js[js.index("const MES="):].split(", SE=")[0]
    assert '${temAntes(B.motores,B.hoje,mes)?"":"disabled"} aria-label="Mês anterior"' in js

    def tela(hoje, dias, recuo=0):
        saida = _node(f"{meses};{funcao}const q=mesDe('{hoje}',{recuo});"
                      f"console.log(MES[q.m]+' '+q.a+'|'+temAntes([{{dias:{json.dumps([[d, 'azul', 1] for d in dias])}}}],'{hoje}',{recuo}))")
        rotulo, volta = saida.strip().split("|")
        return rotulo, volta == "true"
    dezembro, novembro = "2026-12-24", "2026-11-30"
    assert tela("2027-01-05", [dezembro]) == ("janeiro 2027", True)
    assert tela("2027-01-05", [dezembro], -1) == ("dezembro 2026", False) and tela("2027-01-05", [novembro, dezembro], -1) == ("dezembro 2026", True)
    assert tela("2027-01-05", []) == ("janeiro 2027", False)                                      # o motor sem registro não tem para onde voltar
    assert tela(dezembro, [dezembro]) == ("dezembro 2026", False) and tela(dezembro, [novembro]) == ("dezembro 2026", True)


# ------------------------------------------------------------------------------- 8. o relatório «Para a sua decisão»
def test_o_livro_de_ouro_que_reabre_conta_como_ouro_no_relatorio(linha, tmp_path):
    """R10: o selo nunca diminui. O livro real L-d3dd16d1ab6a3b18 reabriu com a estrela de bronze e o selo de ouro, e saía da conta."""
    linha.gravar(_programa())
    linha.passagem(_fonte())                                                           # a edição nova abre o livro que esperava no arquivo
    assert linha.ficha()[1] == "aberta" and linha.ficha()[4:] == ("bronze", "ouro")
    linha.gravar([*_aberto("ESTRELA", estrela="ouro"), *_aberto("BRONZE", estrela="bronze", selo="prata")])
    r = apresentar.reunir(tmp_path, datetime.now(timezone.utc))
    assert (r["abertas"], r["ouro_abertas"]) == (3, 2)
    assert "3 oportunidades abertas (2 com ouro)" in apresentar.redigir(r)[0]["resumo"]
