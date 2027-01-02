"""R159 (titular, 02/01/2027): os motores na Bússola — a lista «Nascente», os dias em quadrados, o rio do destino e quem achou primeiro."""
import json
import re
import shutil
import sqlite3
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from eldorado.base.painel import bussola_motores as B
from eldorado.base.painel import dados

PAGINA = Path("eldorado/base/painel/pagina")
HOJE, OFICIAL = "2027-01-02", "https://www.goias.gov.br/secult/editais/edital-03-2026.pdf"


def _banco(livros, achados, tentativas=(), unioes=()):
    """livros: (id, fase, situação, criado em, origem, link, fim). achados e tentativas: (motor ou ferramenta, livro, quando)."""
    b = sqlite3.connect(":memory:")
    b.row_factory = sqlite3.Row
    b.executescript("CREATE TABLE livro (id, titulo, situacao, criado_em, justificativa_exclusao, link_oficial, link_divulgacao, estrela);"
                    "CREATE TABLE livro_dados (livro_id, origem, situacao_prazo, inscricao_fim); CREATE TABLE passaporte (livro_id, fase);"
                    "CREATE TABLE achado (motor, livro_id, encontrado_em, decisao, titulo, link_oficial, link_divulgacao);"
                    "CREATE TABLE uniao (livro_unido, livro_que_fica, em); CREATE TABLE tentativa (livro_id, em, ferramenta);"
                    "CREATE TABLE certidao (livro_id, documento_id, situacao); CREATE TABLE documento (id, oficial);")
    for lid, fase, sit, criado, origem, link, fim in livros:
        b.execute("INSERT INTO livro VALUES (?,?,?,?,?,?,?,?)", (lid, f"Edital {lid}", sit, criado, "é notícia" if sit == "excluido" else None, link, None, "sem"))
        b.execute("INSERT INTO livro_dados VALUES (?,?,?,?)", (lid, origem, None, fim))
        b.execute("INSERT INTO passaporte VALUES (?,?)", (lid, fase))
    b.executemany("INSERT INTO achado (motor, livro_id, encontrado_em, decisao) VALUES (?,?,?,'aceito')", achados)
    b.executemany("INSERT INTO tentativa VALUES (?,?,?)", [(lid, em, f) for f, lid, em in tentativas])
    b.executemany("INSERT INTO uniao VALUES (?,?,?)", unioes)
    return b


def _montar(bib, motores, execucoes=()):
    """execucoes: (motor, início, fontes lidas, bloqueios, erro)."""
    cer = sqlite3.connect(":memory:")
    cer.row_factory = sqlite3.Row
    cer.execute("CREATE TABLE motor_retorno (motor, motivo, decisao, em)")
    cer.execute("CREATE TABLE execucao_motor (motor, inicio, fontes_lidas, bloqueios, erro)")
    cer.executemany("INSERT INTO execucao_motor VALUES (?,?,?,?,?)", execucoes)
    ex: dict = {}
    for r in cer.execute("SELECT * FROM execucao_motor ORDER BY inicio DESC"):
        ex.setdefault(r["motor"], []).append(r)
    sis = SimpleNamespace(bib=bib, cer=cer, hoje=HOJE, configs={}, agenda={}, estado=lambda _m: [], execucoes=lambda: ex,
                          estudo=[{"id": m, "nome": n, "tipo": "x"} for m, n in motores])
    lista, detalhes = B.montar(sis, dados._motores_de_busca(sis), [], {}, Path("."))
    return {m["id"]: m for m in lista["motores"]}, detalhes, {m["id"]: {x[0]: x for x in m["dias"]} for m in lista["motores"]}


MOTORES = [("do-goias", "Diário Oficial de Goiás"), ("dou", "Diário Oficial da União"), ("piloto-aberto", "Piloto - Espião — busca aberta"),
           ("piloto-interceptador", "Piloto - Interceptador — completa")]


@pytest.fixture(autouse=True)
def _sem_vereditos(monkeypatch):
    monkeypatch.setattr(B, "_vereditos", lambda _raiz: {})


def test_a_oportunidade_e_azul_no_primeiro_motor_e_ciano_no_segundo():
    bib = _banco([("L1", "farol", "aberta", "2026-12-28T10:00:05Z", "confirmado", OFICIAL, "2027-02-01")],
                 [("do-goias", "L1", "2026-12-28T10:00:00Z"), ("dou", "L1", "2026-12-30T10:00:00Z")])
    m, det, dia = _montar(bib, MOTORES)
    assert m["do-goias"]["f"] == {"uni": 1, "ap": 1, "ve": 0, "ja": 0, "de": 0, "ru": 0} and m["dou"]["f"] == {"uni": 1, "ap": 0, "ve": 0, "ja": 1, "de": 0, "ru": 0}
    assert det["do-goias"]["op"]["L1"]["q"] is None and det["dou"]["op"]["L1"]["q"] == ["Diário Oficial de Goiás", "2026-12-28"]
    # o dia é azul nos dois (o edital é conhecido); no segundo, o indicador traz o nome do primeiro
    assert dia["do-goias"]["2026-12-28"][1:5] == ["azul", 1, "", 0] and dia["dou"]["2026-12-30"][1:5] == ["azul", 1, "Diário Oficial de Goiás", 1]


def test_o_livro_que_ja_existia_e_ciano_em_todos_e_o_unido_conta_no_que_ficou():
    bib = _banco([("V", "farol", "aberta", "2026-10-01T10:00:00Z", "ausente", OFICIAL, None), ("F", "validacao", "aguardando", "2026-12-20T10:00:00Z", "ausente", OFICIAL, None),
                  ("U", "validacao", "unido", "2026-12-22T10:00:00Z", "ausente", OFICIAL, None)],
                 [("do-goias", "V", "2026-12-28T10:00:00Z"), ("dou", "F", "2026-12-20T10:00:00Z"), ("do-goias", "U", "2026-12-22T10:00:00Z")],
                 unioes=[("U", "F", "2026-12-23")])
    m, det, _ = _montar(bib, MOTORES)
    assert m["do-goias"]["f"]["ja"] == 2 and det["do-goias"]["op"]["V"]["q"] == ["a Biblioteca", "2026-10-01"]
    assert det["do-goias"]["op"]["F"]["q"][0] == "Diário Oficial da União" and m["dou"]["f"]["ve"] == 1


def test_o_interceptador_completa_e_nunca_e_o_primeiro():
    bib = _banco([("L1", "farol", "aberta", "2026-12-28T10:00:00Z", "confirmado", OFICIAL, None)],
                 [("interceptador", "L1", "2026-12-28T10:00:00Z"), ("dou", "L1", "2026-12-28T12:00:00Z")], [("abordagem 1", "L1", "2026-12-29T12:00:00Z")])
    m, _, dia = _montar(bib, MOTORES)
    assert m["dou"]["f"]["ap"] == 1 and m["dou"]["f"]["ja"] == 0
    assert m["piloto-interceptador"]["f"]["ap"] == 1 and dia["piloto-interceptador"]["2026-12-29"][1:5] == ["azul", 1, "Diário Oficial da União", 1]


def test_o_rio_tem_as_cinco_cores_da_titular_e_a_soma_fecha():
    dia28 = "2026-12-28T10:00:00Z"
    bib = _banco([("A", "farol", "aberta", dia28, "ausente", OFICIAL, None), ("B", "certificacao", "aguardando", dia28, "ausente", OFICIAL, None),
                  ("C", "arquivo", "aguardando", dia28, "ausente", OFICIAL, "2026-01-01"), ("D", "arquivo", "excluido", dia28, "ausente", OFICIAL, None)],
                 [("dou", x, dia28) for x in "ABCD"])
    m, det, dia = _montar(bib, MOTORES)
    assert m["dou"]["f"] == {"uni": 4, "ap": 1, "ve": 1, "ja": 0, "de": 1, "ru": 1}
    assert dia["dou"]["2026-12-28"][1:3] == ["verde", 3] and len(det["dou"]["dias"]["2026-12-28"]) == 4     # o ruído aparece na lista do dia, mas não conta
    assert {x: det["dou"]["op"][x]["s"] for x in "BC"} == {"B": "Em verificação (certificação), sem data de fim", "C": "No arquivo: encerrada em 01/01/2026"}


def test_a_data_aberta_nunca_aparece_como_encerrada():
    bib = _banco([("A", "arquivo", "aguardando", "2026-12-28T10:00:00Z", "ausente", OFICIAL, "2027-02-12")], [("dou", "A", "2026-12-28T10:00:00Z")])
    bib.execute("UPDATE livro_dados SET situacao_prazo = 'encerrada'")
    assert _montar(bib, MOTORES)[1]["dou"]["op"]["A"]["s"] == "No arquivo: inscrições até 12/02/2027"


def test_o_achado_so_com_a_data_fica_no_dia_dele():
    """O achado guarda só a data. Lida como meia-noite universal, ela virava o dia anterior em Brasília."""
    assert dados._data_br("2027-01-02") == "2027-01-02" and dados._data_br("2027-01-02T02:12:31+00:00") == "2027-01-01" == dados._data_br("2027-01-02T02:12:31")
    bib = _banco([("A", "farol", "aberta", "2026-12-28T10:00:00Z", "ausente", OFICIAL, None), ("B", "farol", "aberta", "2026-12-28T01:00:00Z", "ausente", OFICIAL, None)],
                 [("dou", "A", "2026-12-28"), ("dou", "B", "2026-12-28")])
    dia = _montar(bib, MOTORES)[2]["dou"]
    assert dia["2026-12-28"][2] == 1 and dia["2026-12-27"][2] == 1                                  # o B nasceu às 22h do dia 27 em Brasília


def test_a_uniao_desfeita_ou_invertida_nao_manda_no_livro_vivo():
    d = "2026-12-20T10:00:00Z"
    bib = _banco([("V", "farol", "aberta", d, "ausente", OFICIAL, None), ("M", "preparacao", "unido", d, "ausente", OFICIAL, None)], [("dou", "V", d)],
                 unioes=[("V", "M", "2026-12-21"), ("M", "V", "2026-12-22")])
    m, det, _ = _montar(bib, MOTORES)
    assert m["dou"]["f"]["ap"] == 1 and list(det["dou"]["op"]) == ["V"]


def test_a_conferencia_do_livro_unido_vale_para_o_que_ficou(monkeypatch):
    d = "2026-12-20T10:00:00Z"
    bib = _banco([("F", "arquivo", "aguardando", d, "ausente", OFICIAL, None), ("U", "arquivo", "unido", d, "ausente", OFICIAL, None)], [("dou", "F", d)],
                 unioes=[("U", "F", "2026-12-23")])
    assert _montar(bib, MOTORES)[0]["dou"]["f"]["de"] == 1
    monkeypatch.setattr(B, "_vereditos", lambda _raiz: {"U": ("valido", "")})
    assert _montar(bib, MOTORES)[0]["dou"]["f"]["ap"] == 1


def test_o_conferido_como_encerrado_nunca_aparece_com_inscricao_aberta(monkeypatch):
    d = "2026-12-20T10:00:00Z"
    monkeypatch.setattr(B, "_vereditos", lambda _raiz: {"A": ("encerrada", "o prazo foi em 2026"), "B": ("encerrada", "")})
    bib = _banco([("A", "arquivo", "aguardando", d, "ausente", OFICIAL, "2027-10-31"), ("B", "validacao", "aguardando", d, "ausente", OFICIAL, "2026-12-01")],
                 [("dou", "A", d), ("dou", "B", d)])
    op = _montar(bib, MOTORES)[1]["dou"]["op"]
    assert op["A"]["s"] == "Edital conferido, no arquivo: encerrada na conferência do edital" and op["A"]["p"] == ""
    assert op["B"]["s"] == "Edital conferido, de volta à validação: encerrada em 01/12/2026"


def test_com_varios_primeiros_cada_um_aparece_com_a_sua_contagem():
    d, e = "2026-12-20T10:00:00Z", "2026-12-28T10:00:00Z"
    bib = _banco([("A", "farol", "aberta", d, "ausente", OFICIAL, None), ("B", "farol", "aberta", d, "ausente", OFICIAL, None), ("C", "farol", "aberta", d, "confirmado", OFICIAL, None)],
                 [("do-goias", "A", d), ("do-goias", "B", d), ("espiao", "C", d), *(("dou", x, e) for x in "ABC")])
    # o dia é azul pelo edital do C: quem o achou vem primeiro, mesmo com menos oportunidades
    assert _montar(bib, MOTORES)[2]["dou"]["2026-12-28"][1:5] == ["azul", 3, "Piloto Espião — busca aberta (1), Diário Oficial de Goiás (2)", 3]


def test_se_a_montagem_falha_o_painel_segue_e_o_calendario_fica_inteiro(monkeypatch):
    of = [{"id": x, "nome": x, "dias": [{"d": "2026-12-28", "cor": "verde", "n": 1}]} for x in ("do-goias", "dou")]
    bib = _banco([("L1", "farol", "aberta", "2026-12-28T10:00:00Z", "confirmado", OFICIAL, None)], [("do-goias", "L1", "2026-12-28")])
    cer = sqlite3.connect(":memory:")
    cer.execute("CREATE TABLE motor_retorno (motor, motivo, decisao, em)")

    def estado(m):
        if m == "dou":
            raise ValueError("queda no segundo motor")
        return []
    sis = SimpleNamespace(bib=bib, cer=cer, hoje=HOJE, configs={}, agenda={}, estado=estado, estudo=[{"id": o["id"], "nome": o["id"], "tipo": "x"} for o in of])
    arq = {"motores.json": {"oficiais": of}, "pontuacao_motores.json": {"motores": {}}}
    assert dados._motores_na_bussola(sis, arq, [], Path("."), set(), "agora") == {}
    assert "queda no segundo motor" in arq["bussola_motores.json"]["erro"] and arq["bussola_motores.json"]["motores"] == []
    assert [o["dias"][0]["cor"] for o in of] == ["verde", "verde"]


def test_edital_conhecido_exige_endereco_proprio_e_prova():
    assert B.edital_conhecido("confirmado", OFICIAL, False) and B.edital_conhecido("ausente", OFICIAL, True)
    assert not B.edital_conhecido("ausente", OFICIAL, False) and not B.edital_conhecido("confirmado", None, True)
    assert not B.edital_conhecido("confirmado", "https://www.goias.gov.br/", True)                  # a página inicial do site não é o edital


def test_o_dia_diz_se_o_motor_leu_de_verdade():
    """R20, R45: sair e não ler nenhuma fonte não é «funcionou»: vermelho se o site recusou, cinza se nada foi lido."""
    bib = _banco([], [])
    ex = [("dou", "2026-12-10T12:00:00Z", 3, 0, None), ("dou", "2026-12-11T12:00:00Z", 0, 8, None), ("dou", "2026-12-12T12:00:00Z", 0, 0, None),
          ("dou", "2026-12-13T12:00:00Z", 0, 0, "queda"), ("dou", "2026-12-15T09:00:00Z", 2, 0, None), ("dou", "2026-12-15T12:00:00Z", 0, 0, None)]
    dia = _montar(bib, MOTORES, ex)[2]["dou"]
    assert [dia[f"2026-12-{d}"][1] for d in (10, 11, 12, 13, 14, 15)] == ["amarelo", "vermelho", "cinza", "vermelho", "cinza", "amarelo"]
    assert dia["2027-01-31"][1] == "futuro" and dia["2026-12-12"][6] == 1 and dia["2026-12-14"][6] == 0      # cinza que saiu não é «não executado»


# ------------------------------------------------------------------------------------------------------------------- a tela
OP = {"t": "Edital <b>X</b>", "c": "ap", "s": "No Farol, inscrições até 01/02/2027", "e": True, "l": OFICIAL, "p": "2027-02-01", "r": 0, "em": "2027-01-01", "q": None, "k": 2, "f": True}
DET = {"id": "do-goias", "desc": "x", "res": "", "obs": [], "diag": "", "uf": "GO", "url": "", "rend": {}, "reg": 1, "hora": [], "porque": "", "agr": [], "comp": {}, "prec": 0,
       "ac": [1, 1], "serie": [], "afazer": [], "m3": {}, "motivos": {}, "barrados": [], "lic": [], "fer": {"esc": [], "nf": 0}, "fal": [], "aposentados": [], "abates": {},
       "dias": {"2027-01-01": ["L1", "L2", "L3"]}, "recentes": ["L1"],
       "op": {"L1": OP, "L2": {**OP, "t": "Ruído já visto", "c": "ja", "r": 1, "s": "Ruído: notícia", "e": False, "q": ["Diário Oficial da União", "2026-12-30"]},
              "L3": {**OP, "t": "Outra", "c": "ja", "s": "Em verificação (validação), sem data de fim", "e": False, "q": ["Diário Oficial da União", "2026-12-30"]}}}


def _tela(depois="", mostra="els['mt-lista'].innerHTML"):
    """A tela de verdade, sem navegador: a lista desenhada e, com `depois`, as janelas."""
    dias = [[f"2027-01-{d:02d}", "azul" if d == 1 else "amarelo" if d == 2 else "futuro", 4 if d == 1 else 0, "Diário Oficial da União" if d == 1 else "", int(d == 1), 0, 1]
            for d in range(1, 32)]
    mot = {"id": "do-goias", "r": 3, "n": "Diário Oficial de Goiás — x", "g": "", "piloto": False, "fam": "Diários oficiais", "luz": "verde", "ult": "", "nota": 43, "fx": "bom",
           "f": {"uni": 10, "ap": 1, "ve": 2, "ja": 3, "de": 4, "ru": 0}, "dias": dias, "mel": 1, "fon": 2, "nfal": [0, 0, 0], "ab": 0}
    banco = {"hoje": HOJE, "gerado_em": "x", "pesos": {}, "motores": [mot, {**mot, "id": "dou", "r": 4, "dias": [["2027-01-01", "cinza", 0, "", 0, 0, 3]]}]}
    js = (PAGINA / "bussola-motores.js").read_text(encoding="utf-8")
    prog = f"""const els={{}}, no=()=>({{innerHTML:'',dataset:{{}},hidden:false,style:{{}},classList:{{contains:()=>false,add(){{}},remove(){{}},toggle(){{}}}},contains:()=>false,
  querySelectorAll:()=>[],querySelector(s){{return this['q'+s]=this['q'+s]||no();}},addEventListener(){{}},setAttribute(){{}},focus(){{}},append(v){{els[v.id]=v;}},scrollIntoView(){{}},matches:()=>false}});
els['mt-lista']=no(); els['v-bussola']=no(); const ouve={{}};
global.window=global;global.setInterval=()=>0;global.CSS={{escape:x=>x}};
global.fetch=async u=>({{ok:true,json:async()=>u.includes('bussola_motores')?{json.dumps(banco)}:{json.dumps(DET)}}});
global.document={{getElementById:i=>els[i]||null,querySelectorAll:()=>[],querySelector:()=>null,addEventListener(t,f){{(ouve[t]=ouve[t]||[]).push(f);}},activeElement:null,hidden:false,body:no(),
  documentElement:no(),createElement(){{const v=no();v.firstElementChild=no();return v;}}}};
{js}
const clica=(k,d,motor)=>{{const L={{dataset:{{id:motor}},matches:()=>true}},b={{dataset:{{bmo:k,...d}},closest:()=>null}};ouve.click.forEach(f=>f({{target:{{closest:s=>s==='[data-bmo]'?b:s.includes('bmo-li')?L:null}}}}));}};
let livro=null; const espera=()=>new Promise(r=>setTimeout(r,25));
BussolaMotores.desenha({{iconeMotor:()=>'[fogo]',iconesAcao:()=>'[fosforo]',mtAtivo:()=>true,statusMotor:()=>({{luz:'verde'}}),orgaosEstaduaisHtml:()=>'',fichaOportunidade:x=>{{livro=x;}}}});
(async()=>{{await espera();{depois};await espera();console.log({mostra});}})();"""
    return subprocess.run(["node", "-e", prog], capture_output=True, text=True, check=True, timeout=30).stdout


@pytest.mark.skipif(not shutil.which("node"), reason="sem node")
def test_clicar_no_dia_mostra_cada_oportunidade_com_a_situacao_e_separa_o_ruido():
    h = _tela("clica('dia',{d:'2027-01-01'},'do-goias')", "els['bmo-dia'].firstElementChild.innerHTML+els['bmo-dia']['q.bmo-rola'].innerHTML")
    assert "sex, 1 de janeiro" in h and "achou, com edital conhecido, 4 oportunidades" in h
    contam, ruido = h.split("Ruído do dia, que não conta (1)")
    assert contam.count('class="bmo-op"') == 2 and "No Farol, inscrições até 01/02/2027" in contam and "edital oficial" in contam and "&lt;b&gt;X" in contam
    assert "Em verificação (validação), sem data de fim · edital ainda não conhecido" in contam and "Achada primeiro por Diário Oficial da União, em 30/12/2026" in contam
    assert ruido.count('class="bmo-op"') == 1 and "Ruído: notícia" in ruido                       # ciano, mas é ruído: não conta no dia
    h = _tela("clica('dia',{d:'2027-01-01'},'dou')", "els['bmo-dia'].firstElementChild.innerHTML+els['bmo-dia']['q.bmo-rola'].innerHTML")
    assert "saiu 3 vezes e não leu nenhuma fonte" in h and "não foi executado" not in h
    assert _tela("clica('dia',{d:'2027-01-01'},'do-goias');await espera();clica('livro',{l:'L1'},'do-goias')", "livro.id+' '+livro.prazo_fim").strip() == "L1 2027-02-01"


@pytest.mark.skipif(not shutil.which("node"), reason="sem node")
def test_a_linha_tem_o_rio_a_nota_e_os_botoes_e_os_detalhes_trazem_os_dias_e_o_rio_em_cima():
    h = _tela()
    linha = h[h.index('data-id="do-goias"'):h.index('data-id="dou"')]
    assert re.findall(r'style="height:[\d.]+px"><b>(\d+)</b>([^<]+)</li>', linha) == [("1", "aproveitados"), ("2", "em verificação"), ("3", "já conhecidos"), ("4", "descarte"), ("0", "ruído")]
    assert re.findall(r'<path fill="(#\w+)"', linha) == ["#1F5FD0", "#1E9A55", "#14B8D4", "#EF8A17"]           # cada braço na cor da titular; o zerado não tem braço
    assert 'class="bmo-nota">43<' in linha and re.findall(r'class="bmo-ic" data-bmo="(\w+)"', linha) == ["mel", "fer", "fal"]
    d = _tela("clica('abre',{},'do-goias')", "els['bmo-det'].firstElementChild.innerHTML")
    capa, corpo = d.split('<div class="bmo-pan">')
    assert 'class="bmo-capa"' in capa and 'class="bmo-dias"' in capa and 'class="bmo-rio"' in capa and "[fogo][fosforo]" in capa
    assert re.findall(r"<h3>([^<]+)</h3>", corpo) == ["Resumo", "Destino dos achados", "Desempenho", "Calendário", "Oportunidades", "Melhorias", "Ferramentas", "Falhas"]


@pytest.mark.skipif(not shutil.which("node"), reason="sem node")
def test_a_lista_tem_os_dias_em_duas_fileiras_com_o_numero_e_o_indicador_do_primeiro():
    h = _tela()
    um, dois = re.search(r'class="bmo-dias".*?<div>(.*?)</div><div>(.*?)</div></div>', h, re.S).groups()
    assert [re.findall(r"<small>(\d+)</small>", x) for x in (um, dois)] == [[str(d) for d in range(1, 16)], [str(d) for d in range(16, 32)]]
    assert re.search(r'bq-azul" data-bmo="dia" data-d="2027-01-01"[^>]*primeiro: Diário Oficial da União[^>]*><small>1</small><b>4</b><em></em>', um)
    assert "disabled" in re.search(r"<button[^>]*2027-01-03[^>]*>", um).group(0) and "disabled" not in re.search(r"<button[^>]*2027-01-02[^>]*>", um).group(0)
    assert '<div class="bmo-fg">[fogo][fosforo]</div>' in h and 'class="mt-item bmo-li" data-id="do-goias"' in h       # o fósforo embaixo do fogo; o avião acha o motor


@pytest.mark.skipif(not shutil.which("node"), reason="sem node")
def test_as_cores_dos_dias_e_do_rio_sao_as_da_titular():
    h, js, css = _tela(), (PAGINA / "bussola-motores.js").read_text(encoding="utf-8"), (PAGINA / "bussola-motores.css").read_text(encoding="utf-8")
    for cor, texto in (("cinza", "não executado"), ("amarelo", "funcionou, sem oportunidade"), ("verde", "achou, sem edital conhecido"),
                       ("azul", "achou, com edital conhecido"), ("vermelho", "falha, inoperante")):
        assert f'<i class="bq-{cor}"></i>{texto}' in h
    def matiz(hexa):
        import colorsys
        r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
        return colorsys.rgb_to_hls(r, g, b)[0] * 360
    # o fundo de cada quadrado e as colunas dos dias no mostrador 3D
    painel = (PAGINA / "dashboard.html").read_text(encoding="utf-8")
    tres = dict(re.findall(r"(\w+):\[0x(\w{6}),", painel.split("sc.onload=()=>{ const C={")[1].split("};")[0]))
    for cor, (a, b) in {"amarelo": (40, 55), "verde": (120, 165), "azul": (205, 235), "vermelho": (0, 12)}.items():
        fundo = re.search(rf"\.bmo \.bq-{cor},\.bmo-j \.bq-{cor}\{{background:(?:var\(--ap,)?(#\w{{6}})", css).group(1)
        assert a <= matiz(fundo) <= b and a <= matiz("#" + tres[cor]) <= b
    assert "M3D.DIA[k]=C[k]; M3D.DIA_SALA[k]=C[k][0];" in painel
    faixa = {"aproveitados": (205, 235), "em verificação": (120, 165), "já conhecidos": (180, 200), "descarte": (20, 45), "ruído": (0, 12)}
    fluxo = re.findall(r'\["(\w\w)","(#\w{6})","([^"]+)"\]', js.split("FLUXO=")[1].split("\n")[0])
    assert len(fluxo) == 5
    for chave, hexa, nome in fluxo:
        assert faixa[nome][0] <= matiz(hexa) <= faixa[nome][1] and f"--{chave}:{hexa}" in css       # a mesma cor no rio e na lista


def test_o_fogo_se_move_e_os_detalhes_tem_as_oito_partes():
    css, js = (PAGINA / "bussola-motores.css").read_text(encoding="utf-8"), (PAGINA / "bussola-motores.js").read_text(encoding="utf-8")
    assert re.search(r"\.bmo \.mt-ico\.fogo \.chama[^{]*\{animation:bmo-fogo [\d.]+s[^}]*infinite", css) and "@keyframes bmo-fogo" in css
    assert "prefers-reduced-motion:reduce" in css
    partes = re.findall(r'\["(\w{3})","([^"]+)"\]', js.split("const AB=")[1].split("\n")[0])
    assert [p[1] for p in partes] == ["Resumo", "Destino dos achados", "Desempenho", "Calendário", "Oportunidades", "Melhorias", "Ferramentas", "Falhas"]
    assert "F.fichaOportunidade(" in js and {"bussola-motores.js", "bussola-motores.css"} <= set(dados.VERSIONADOS)
    h = (PAGINA / "dashboard.html").read_text(encoding="utf-8")
    assert '<script src="bussola-motores.js"></script>' in h and 'amarelo:"funcionou, sem oportunidade",verde:"achou, sem edital conhecido",azul:"achou, com edital conhecido"' in h
