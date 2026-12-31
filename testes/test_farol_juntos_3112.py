"""R114 e R115 (titular, 31/12/2026): «junte os editais abertos com abertos o ano todo como se fosse editais no momento, indicando o ícone de prazo ou inscrição
permanente em cada oportunidade» e «Veja no banco de dados os projetos ja feitos e comuns […] e coloque pelo menos 50 opções»."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import feitos, gestao

G = gestao.para_a_pagina()
JS = Path("eldorado/base/painel/pagina/farol-gestao.js").read_text(encoding="utf-8")
CRU = json.loads(Path("config/farol_gestao/feitos.json").read_text(encoding="utf-8"))
CASOS = json.loads(Path("config/farol_gestao/feitos_casos.json").read_text(encoding="utf-8"))
FICHAS = {f["id"] for f in G["inscricoes"]}


def _lista(hoje="2026-12-31", casos=None, extra=None):
    """A lista única, com a lógica da própria tela (o trecho do farol-gestao.js), sem o navegador."""
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    ini, fim = JS.index("const CONTINUO="), JS.index("const TIPO_OP=")
    livro = next(x for c in G["continuos"]["fontes"] for x in c["livros"])
    ed = [{"id": "A", "titulo": "Edital com prazo", "orgao": "o", "fim": "2027-01-10", "classe": "condicao"}, {"id": "B", "titulo": "Edital vencido", "orgao": "o", "fim": "2026-12-01", "classe": "condicao"},
          {"id": "C", "titulo": "Edital a conferir", "orgao": "o", "fim": "", "classe": "conferir"}, {"id": livro, "titulo": "Edital de uma fonte com ficha", "orgao": "o", "fim": "", "classe": "condicao"}, *(extra or [])]
    js = """const {G,ed,casos,hoje:H}=JSON.parse(require("fs").readFileSync(0,"utf8")),L=require("./eldorado/base/painel/pagina/farol.js"),M=require("./eldorado/base/painel/pagina/farol-motor.js");
      const E={perfil:{},docs:{},projetos:[],inscricoes:{},casos},est=()=>E,hoje=()=>H,esc=String,F={candidatos:()=>ed.filter(e=>(casos[e.id]||{}).estado!=="dispensada"),edital:i=>ed.find(e=>e.id===i),fatos:()=>({areas:["cultura"]})};
      const servem=()=>F.candidatos().filter(e=>["apta","condicao"].includes(e.classe)&&(!e.fim||e.fim>=H));
      """ + JS[ini:fim] + """
      const l=oportunidades();process.stdout.write(JSON.stringify({l:l.map(o=>({id:o.id,k:o.k,fim:o.fim,modo:o.modo,volta:o.volta||"",ficha:o.ficha||"",disp:!!o.dispensada,publicado:o.publicado,em:Object.keys(DO_MODO).filter(k=>DO_MODO[k](o))}))}));"""
    r = subprocess.run(["node", "-e", js], input=json.dumps({"G": G, "ed": ed, "casos": casos or {}, "hoje": hoje}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    return json.loads(r.stdout)["l"], livro


def test_nenhuma_oportunidade_some_nem_se_repete_na_lista_unica():
    lista, livro = _lista()
    ids = [o["id"] for o in lista] + [o["ficha"] for o in lista if o["ficha"]]
    assert len(ids) == len(set(ids)) and FICHAS <= set(ids)                      # toda ficha está na lista, uma vez só; a que tem edital aberto divide a linha com ele
    assert {"A", "C", livro} <= set(ids) and "B" not in ids                      # o edital vencido não entra
    # todas = com prazo + permanentes; o resto está em fechadas
    por = {k: {o["id"] for o in lista if k in o["em"]} for k in ("todas", "prazo", "permanente", "fechadas")}
    assert por["prazo"] | por["permanente"] == por["todas"] and not por["prazo"] & por["permanente"] and not por["todas"] & por["fechadas"]
    assert por["todas"] | por["fechadas"] == {o["id"] for o in lista} and "A" in por["prazo"]
    d, _ = _lista(casos={"A": {"estado": "dispensada"}})
    assert [o["em"] for o in d if o["id"] == "A"] == [[]]                         # o dispensado continua achável no filtro da situação, fora das contas
    assert 'dispensados:["editais dispensados"' in JS


def test_o_que_nao_recebe_pedido_hoje_nao_aparece_como_aberto():
    lista, _ = _lista()
    x = {o["id"]: o for o in lista}
    assert all(x[k]["em"] == ["fechadas"] for k in ("cnas", "utilidade_federal", "fac_goias", "pnab", "goyazes", "pronon_pronas", "tjgo_pecuniarias", "idoso_captacao"))
    assert x["salic_rouanet"]["volta"] == "2027-02-01" and x["pollination_project"]["volta"] == "2027-01-01"      # em pausa: a tela diz quando reabre
    m = {o["id"]: o for o in _lista("2027-03-10")[0]}
    assert not m["salic_rouanet"]["volta"] and not m["pollination_project"]["volta"]
    assert {o["volta"] for o in _lista("2027-11-20")[0] if o["id"] == "salic_rouanet"} == {"2028-02-01"}
    K = G["continuos"]
    assert {c["ficha"] for c in K["fontes"]} | {c["ficha"] for c in K["outras"]} == FICHAS                       # ficha nova precisa dizer se recebe pedido e quando
    assert not {c["ficha"] for c in K["fontes"]} & {c["ficha"] for c in K["outras"]} and set(K["pausas"]) | set(K["areas"]) <= FICHAS


def test_cada_linha_tem_o_icone_de_prazo_ou_de_inscricao_permanente():
    c = JS[JS.index("const caixaDia="):JS.index("const pontos=")]
    assert all(f'caixa("{k}"' in c for k in ("prazo", "permanente", "pausa", "fechadas")) and "${sinal(k)}" in JS
    assert JS.count("${caixaDia(o)}") == 3 and "caixaDia(e)" not in JS             # o edital, a inscrição e o roteiro (R117) usam a mesma caixa
    assert "prazo:IC.agenda" in JS and "IC.permanente=IC.continuos" in JS
    assert '["prazo","Com prazo"' in JS and '["permanente","Inscrição permanente"' in JS and '["fechadas","Fechadas agora"' in JS
    # nada do que havia nas duas telas de antes saiu: o começo sugerido, os dados para o portal, imprimir e os filtros
    t = JS[JS.index("function tEditais(){"):JS.index("const quantosProntos=")]
    assert all(x in t for x in ("Comece por estas", "Copiar os dados para um portal", '"imprime"', "ed-area", "ed-s", "ed-t", "ed-o")) and "Abertas o ano todo" not in JS


def test_o_roteiro_do_ministerio_publico_e_uma_linha_da_lista_sem_botao():
    """R117 (titular, 31/12/2026, 19h13): «Roteiro do ministério público deve ser feito junto com as oportunidades aberta e excluído o botão. ele fica junto
    com utilidades publicas e cadastros em portais e conselhos e demais sites de captação»."""
    lista, _ = _lista()
    r = [o for o in lista if o["k"] == "roteiro"]
    assert [(o["id"], o["em"]) for o in r] == [("roteiro-mp", ["todas", "permanente"])]
    assert {"mpf_goias", "mpgo_compor"} <= {o["id"] for o in lista} | {o["ficha"] for o in lista}                      # os dois cadastros seguem na lista
    b = JS[JS.index("const grupoEd=at=>"):JS.index("function verEvento(")]
    assert "roteiro" not in b.lower() and 'data-h="inscricoes/roteiro-mp"' not in JS                                  # não há mais botão
    assert 'tipo:"cadastro",areas:[],s:{' in JS and 'if(o.k==="roteiro")return VALE.certificacao+110' in JS              # logo antes de utilidade pública, conselhos e portais
    assert 'o.k!=="roteiro"&&DO_MODO[k](o)' in JS and JS.count('quantasOp("todas")') == 2                             # orienta dois cadastros já contados: não entra na conta


def test_ha_ao_menos_50_projetos_novos_completos_e_de_todas_as_areas():
    ms, fmt = CRU["modelos"], {**G["planos"]["formatos"], **CRU["formatos"]}
    assert len(ms) >= 50 and len({m["id"] for m in ms}) == len(ms) and not {m["id"] for m in ms} & {m["id"] for m in G["planos"]["modelos"]}
    for m in ms:
        assert all(m[k] for k in ("nome", "resumo", "problema", "publico", "objetivo", "especificos", "metas", "palavras", "parceiros", "continua", "levantar", "para")), m["id"]
        assert m["formato"] in fmt and set(m["areas"]) <= set(G["areas"]) and set(m["fontes"]) <= FICHAS, m["id"]
    fechadas = {c["ficha"] for c in [*G["continuos"]["fontes"], *G["continuos"]["outras"]] if c["situacao"] in ("por_edital", "extinta", "nao_confirmada")}
    assert not fechadas & {f for m in ms for f in m["fontes"]}                      # só aponta para quem recebe pedido em 2027 (R81)
    assert {m["areas"][0] for m in ms} >= set(G["areas"]) - {"qualquer", "tecnologia"}
    assert not {"busca", "fora"} & set(G["feitos"]["modelos"][0])


def test_os_numeros_dos_casos_saem_do_banco_e_so_do_que_foi_pago_ou_aprovado():
    ids = {m["id"] for m in [*CRU["modelos"], *G["planos"]["modelos"]]}
    assert set(CASOS["casos"]) <= ids and sum(m["id"] in CASOS["casos"] for m in CRU["modelos"]) >= 50
    for k, c in CASOS["casos"].items():
        assert c["entidades"] >= feitos.MINIMO and c["recursos"] >= c["entidades"] and c["menor"] <= c["faixa"][0] <= c["faixa"][1] <= c["faixa"][2] <= c["maior"], k
        assert sum(c["pagou"].values()) == c["recursos"] and 1 <= len(c["exemplos"]) <= 3 and all(x["quem"] and x["ano"] and x["valor"] and x["url"].startswith("https://") for x in c["exemplos"]), k
    t = json.dumps([CRU, CASOS], ensure_ascii=False)
    assert not re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|[\w.]+@[\w.]+\.\w|\bCEP\b|ag[êe]ncia \d|—", t)       # nada pessoal, bancário nem endereço


def test_a_tela_diz_que_sao_modelos_e_nao_editais():
    t = JS[JS.index("function tProntos(){"):JS.index("function edLinha(")]
    assert "São modelos de projeto, não editais." in t and "Aqui não há inscrição aberta" in t and "Modelo de projeto · " in t
    assert "é uma estimativa, não uma chance de receber" in t and "O texto e o orçamento de cada modelo são do Farol." in t and "Quem já fez" in t and "Onde pedir em 2027" in t
