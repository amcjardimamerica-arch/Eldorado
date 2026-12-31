"""R106 (titular, 29/12/2026): os planos de trabalho aprovados, inteiros, e o histórico que orienta a próxima emenda e a próxima prestação de contas."""

import csv
import gzip
import io
import json
import shutil
import subprocess
import zipfile
from functools import cache
from pathlib import Path

import pytest
import yaml

from eldorado.base.painel import oscs_biblioteca as B
from eldorado.base.painel import oscs_emendas as X
from eldorado.base.painel import oscs_planos as P

PAG = Path("eldorado/base/painel/pagina")


@cache
def planos():
    return B.ler()


@cache
def saida():
    return B.publicar(planos(), X.ler(), {}, 2026)


def test_todo_plano_aprovado_desde_2020_esta_inteiro_e_com_os_pareceres():
    v = [p for p in planos()["planos"] if p.get("ap") and p["a"] >= 2020]
    assert len(v) >= 509
    for p in v:
        assert p.get("ob") and p.get("ju") and p.get("mt") and p.get("it") and p.get("h"), p["id"]
        assert all(m[6] for m in p["mt"][:1]), p["id"]  # a meta com as etapas
    assert sum(not p.get("cr") for p in v) <= 3  # sem o cronograma do dinheiro na própria fonte
    base = [p for p in v if p["a"] < 2027 and p.get("pa")]
    assert len(base) >= 509


def test_nada_pessoal_nos_planos_nem_nos_pareceres():
    assert B.pessoal(planos()) == []
    t = "Contato: joao@x.org, (62) 3201 9484E-mail, CPF nº 123.456.789-00, RG 1234567 SSP/GO, conta corrente 12345-6 e CPF nº XXX.578.586-XX."
    assert not B.PESSOAL.search(P.limpo(t)) and "[retirado]" in P.limpo(t)


def test_a_lista_leva_ao_plano_inteiro_e_ninguem_fica_de_fora():
    s = saida()
    d = s["oscs_biblioteca.json"]
    assert len(d["linhas"]) == sum(bool(p.get("ap")) for p in planos()["planos"])
    for li in d["linhas"]:
        assert li[0] in s[f"oscs_plano_{li[1]:02d}.json"]
    for r in d["recusadas"]:
        assert r[0] in s[f"oscs_recusada_{r[1]:02d}.json"]
    ids = {li[0] for li in d["linhas"]}
    assert len(s["oscs_precos.json"]["itens"]) > 10000 and {i[5] for i in s["oscs_precos.json"]["itens"]} <= ids


def test_o_estudo_diz_a_amostra_e_nao_tira_porcentagem_de_grupo_pequeno():
    e = saida()["oscs_biblioteca.json"]["estudo"]
    t = e["todos"]
    assert t["planos"] >= 1225 and {"aprovacao", "ate_aprovar", "ate_pagar", "voltou", "prorrogou", "problema", "motivos"} <= set(t)
    for k, g in {"": t, **e["grupos"]}.items():
        for c in ("aprovacao", "voltou", "prorrogou", "problema", "contas_voltou", "no_prazo"):
            assert c not in g or (0 <= g[c][0] <= g[c][1] and g[c][1] >= B.MINIMO), (k, c)
        for c in ("ate_aprovar", "ate_pagar", "valor", "voltas"):
            assert c not in g or (g[c][1] <= g[c][0] <= g[c][2] and g[c][3] >= B.MINIMO), (k, c)
    assert all(n >= B.MINIMO for f in e["fatores"] for _, _, n in f["linhas"])
    assert e["contas_motivos"]["n"] > 300 and {k for k, _ in e["contas_motivos"]["v"]} <= set(e["motivos"])


def test_o_parecer_que_aprova_nao_vira_cobranca():
    m = B.motivos
    assert m("Prezados, solicitamos três orçamentos para cada item e a memória de cálculo.") == ["preco", "item"]
    assert m("Conclusão: FAVORÁVEL. Os preços estão compatíveis com o valor de mercado e a justificativa é adequada.") == []
    assert m("Segue em anexo a lista. Aprovado.") == []
    assert m("Solicitamos glosa e devolver o saldo do convênio.", "Parecer das contas", "financeiro, em diligência") == ["gasto", "saldo"]
    assert m("Solicitamos ajustar o objeto e as certidões vencidas.", "Parecer do ajuste do plano") == []  # quem escreve é a entidade


def test_o_resultado_das_contas_segue_a_decisao_do_orgao():
    assert B.contas([], {"s": "Prestação de Contas Rejeitada", "imp": 1.0, "apr": 99.0}) == "rejeitada"
    assert B.contas(["PRESTACAO_CONTAS_APROVADA"], {"s": "Prestação de Contas Aprovada"}) == "aprovada"
    assert B.contas([], {"s": "Prestação de Contas Concluída", "imp": 10.0, "apr": 90.0}) == "ressalvas"
    assert B.contas([], {"s": "Prestação de Contas Concluída"}) == "concluida"  # sem o resultado na fonte, não se inventa aprovação
    assert B.contas([], {}) == ""


def _zip(cab, linhas):
    t = io.StringIO()
    csv.writer(t, delimiter=";").writerows([cab, *linhas])
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", "\ufeff" + t.getvalue())
    return b.getvalue()


CAB = {
    "proposta": "ID_PROPOSTA UF_PROPONENTE NATUREZA_JURIDICA NR_PROPOSTA IDENTIF_PROPONENTE NM_PROPONENTE MUNIC_PROPONENTE ANO_PROP DIA_PROPOSTA DESC_ORGAO DESC_ORGAO_SUP "
    "MODALIDADE OBJETO_PROPOSTA VL_GLOBAL_PROP VL_REPASSE_PROP VL_CONTRAPARTIDA_PROP DIA_INIC_VIGENCIA_PROPOSTA DIA_FIM_VIGENCIA_PROPOSTA SIT_PROPOSTA",
    "convenio": "ID_PROPOSTA NR_CONVENIO SIT_CONVENIO NR_PROCESSO DIA_ASSIN_CONV DIA_INIC_VIGENC_CONV DIA_FIM_VIGENC_CONV DIA_FIM_VIGENC_ORIGINAL_CONV DIA_LIMITE_PREST_CONTAS "
    "DIAS_PREST_CONTAS VL_GLOBAL_CONV VL_REPASSE_CONV VL_CONTRAPARTIDA_CONV VL_EMPENHADO_CONV VL_DESEMBOLSADO_CONV VL_SALDO_REMAN_TESOURO SUBSITUACAO_CONV",
    "historico_situacao": "ID_PROPOSTA DIA_HISTORICO_SIT HISTORICO_SIT",
    "justificativas_proposta": "ID_PROPOSTA " + " ".join(b for _, b in P.TEXTOS),
    "plano_aplicacao_detalhado": "ID_PROPOSTA NATUREZA_DESPESA DESCRICAO_ITEM QTD_ITEM VALOR_UNITARIO_ITEM VALOR_TOTAL_ITEM SIT_ITEM",
    "meta_crono_fisico": "ID_PROPOSTA ID_META NR_META DESC_META UND_FORNECIMENTO_META QTD_META VL_META DATA_INICIO_META DATA_FIM_META",
    "etapa_crono_fisico": "ID_META NR_ETAPA DESC_ETAPA UND_FORNECIMENTO_ETAPA QTD_ETAPA VL_ETAPA DATA_INICIO_ETAPA DATA_FIM_ETAPA",
}


def test_a_leitura_da_semana_traz_o_plano_novo_e_guarda_o_que_ja_se_leu(tmp_path):
    prop = "1 GO Organização#da#Sociedade#Civil 001/2027 111 ASSOCIACAO#X Goiânia 2027 05/01/2027 MIN MIN Fomento Curso#(62)#3201-9484 1000,50 1000,50 0 01/02/2027 01/02/2028"
    sit = {"v": "Proposta/Plano de Trabalho Aprovados"}

    def pega(url):
        n = url.split("siconv_")[1][:-4]
        li = {
            "proposta": [[x.replace("#", " ") for x in prop.split()] + [sit["v"]], ["2", "SP", "Associação Privada", *["x"] * 16]],
            "historico_situacao": [["1", "06/01/2027 10:00:00", "PLANO_TRABALHO_APROVADO"]],
            "justificativas_proposta": [["1", *["texto do plano"] * 7]],
            "plano_aplicacao_detalhado": [["1", "Serviço", "Instrutor", "2", "50,25", "100,50", "APROVADO"]],
            "meta_crono_fisico": [["1", "9", "1", "Dar o curso", "UN", "1", "1000,50", "01/02/2027", "01/02/2028"]],
            "etapa_crono_fisico": [["9", "1", "Turma", "UN", "1", "1000,50", "01/02/2027", "01/02/2028"]],
        }.get(n, [])
        resto = "ID_PROPOSTA NR_CONVENIO ID_PROGRAMA NOME_PROGRAMA"
        return _zip(CAB.get(n, resto).split(), li)

    pasta = tmp_path / B.PASTA
    pasta.mkdir(parents=True)
    velho = {"esfera": "f", "situacoes": ["PROPOSTA_CADASTRADA"], "naturezas": [], "planos": [
        {"id": "1", "a": 2027, "h": [["2027-01-05", 0]], "pa": [["2027-01-05", "Parecer da proposta", "", "Falta a ata.", ["documento"]]]}]}  # fmt: skip
    (pasta / "planos-f-2027-01-05.json.gz").write_bytes(gzip.compress(json.dumps(velho).encode()))
    assert P.principal(["--raiz", str(tmp_path)], pega) == 0
    d = B.ler(tmp_path)
    p = d["planos"][0]
    assert len(d["planos"]) == 1 and p["ap"] and p["v"][1] == 1000.5 and p["mt"][0][6][0][0] == "Turma" and "3201" not in p["ob"]
    assert d["naturezas"][p["it"][0][1]] == "Serviço" and d["situacoes"][p["h"][0][1]] == "PLANO_TRABALHO_APROVADO"
    assert p["pa"][0][3] == "Falta a ata."  # o parecer já lido continua no plano
    antes = (pasta / B.NOVOS).read_bytes()
    assert P.principal(["--raiz", str(tmp_path)], pega) == 0 and (pasta / B.NOVOS).read_bytes() == antes  # sem novidade, nada muda


def test_o_fluxo_da_semana_le_os_planos():
    y = Path(".github/workflows/entidades-recursos.yml").read_text(encoding="utf-8")
    passos = yaml.safe_load(y)["jobs"]["ler"]["steps"]
    assert any("oscs_planos" in str(p.get("run")) for p in passos) and "verificacao/oscs/planos-novos.json.gz" in passos[-1]["run"]


def test_a_tela_esta_no_eldorado_e_no_farol():
    dash, farol, gestao, oscs = ((PAG / n).read_text(encoding="utf-8") for n in ("dashboard.html", "farol.html", "farol-gestao.js", "oscs.js"))
    for h in (dash, farol):
        assert "biblioteca-historico.js" in h and "biblioteca-historico.css" in h
    # quem usa a biblioteca liga a tela ao carregar: ela precisa vir antes, senão fica «Carregando» para sempre
    assert dash.index('src="biblioteca-historico.js') < dash.index('src="oscs.js') and farol.index('src="biblioteca-historico.js') < farol.index('src="farol-gestao.js')
    assert 'data-cad="bib"' in oscs and "BibliotecaHistorico" in oscs
    assert "historico:bHistorico" in gestao and "BH().noEdital(" in gestao and "BH().naFase(fase)" in gestao


@pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")
def test_a_tela_responde_com_o_caso_mais_parecido(tmp_path):
    f = tmp_path / "b.json"
    f.write_text(json.dumps(saida()["oscs_biblioteca.json"], ensure_ascii=False), encoding="utf-8")
    js = """const fs=require('fs');global.window={};global.document={addEventListener(){}};
global.fetch=async()=>({ok:true,json:async()=>JSON.parse(fs.readFileSync(process.argv[1],'utf8'))});
eval(fs.readFileSync(process.argv[2],'utf8'));const H=window.BibliotecaHistorico;
(async()=>{await H.sobe();const r={};for(const p of ['consulta','contas','planos','precos','caminho']){H.estado.parte=p;r[p]=H.tela();}
r.raro=H.conselho({orgao:'Mulheres',tipo:'evento',via:'emenda parlamentar',valor:123456});r.fase=H.naFase('contas')+H.naFase('inscricao');console.log(JSON.stringify(r));})();"""
    r = json.loads(subprocess.run(["node", "-e", js, str(f), str(PAG / "biblioteca-historico.js")], capture_output=True, text=True, check=True).stdout)
    assert "Chance de o plano passar" in r["consulta"] and "Quando o dinheiro chega" in r["consulta"] and "Não é a chance de uma associação específica" in r["consulta"]
    assert "Como terminaram as parcerias" in r["contas"] and "planos aprovados, cada um inteiro" in r["planos"] and "União" in r["caminho"]
    assert "Sem amostra igual ao seu caso" in r["raro"]  # o quadro mais aberto vem dito
    assert "pareceres das contas" in r["fase"] and "pareceres do plano" in r["fase"]
    assert not any(x in t for t in r.values() for x in ("undefined", "NaN", ">null<"))
