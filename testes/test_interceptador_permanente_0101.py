"""R136 (titular, 01/01/2027): «interceptador continua trabalhando buscando sites de empresas e ESG e patrocinios ou destinações tributárias»."""
import csv
import gzip
import json
import re
from datetime import date
from pathlib import Path

from test_motores_interceptador_novo_3112 import S

P = S.P
PRM = P.parametros()


def _rodada(tmp_path, monkeypatch, dia, voadas, empresas, voo=None):
    campos = ["cnpj_basico", "razao", "fantasia", "capital_social", "natureza", "cnae", "municipio", "estabelecimentos_go", "inicio", "deducoes_sociais", "dominio_email"]
    univ, pasta = tmp_path / "u.csv.gz", tmp_path / "sombra"
    with gzip.open(univ, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, campos, delimiter=";")
        w.writeheader()
        for c, ded in empresas:
            w.writerow({"cnpj_basico": c, "razao": f"EMPRESA {c} SA", "fantasia": "", "capital_social": "900000000", "natureza": "2054", "cnae": "0710301",
                        "municipio": "9373", "estabelecimentos_go": "3", "inicio": "20100101", "deducoes_sociais": json.dumps(ded), "dominio_email": ""})
    pasta.mkdir(exist_ok=True)
    (pasta / "estado.json").write_text(json.dumps({"voadas": voadas}), encoding="utf-8")

    class Hoje(date):
        @classmethod
        def today(cls):
            return cls(*dia)

    lidas = []
    monkeypatch.setattr(S, "date", Hoje)
    monkeypatch.setattr(S, "PASTA", pasta)
    monkeypatch.setattr(S, "UNIVERSO", univ)
    monkeypatch.setattr(S, "sancionados", set)
    monkeypatch.setattr(S, "FREQ", {})
    monkeypatch.setattr(S, "voo", lambda x, *a: lidas.append(x["cnpj_basico"]) or (voo or {"regra": 2, "tributos": True, "sinais": {}, "provas": {}, "incentivos": {}}))
    monkeypatch.setattr("sys.argv", ["sombra"])
    monkeypatch.chdir(tmp_path)
    assert S.main() == 0
    cand = [json.loads(x) for x in (pasta / "candidatas.jsonl").read_text(encoding="utf-8").splitlines()]
    return lidas, json.loads((pasta / "estado.json").read_text(encoding="utf-8"))["voadas"], cand, json.loads((pasta / "medidas.json").read_text(encoding="utf-8"))


def test_a_rodada_nao_para_depois_de_05_de_janeiro(tmp_path, monkeypatch):
    lidas, v, cand, med = _rodada(tmp_path, monkeypatch, (2027, 3, 1), {}, [("60000001", {"fundos_idoso": {"2022": 5000.0, "2021": 1.0}}), ("60000002", {})])
    assert sorted(lidas) == ["60000001", "60000002"] and v["60000001"]["em"] == "2027-03-01" and med["rodadas"][-1]["voadas_na_rodada"] == 2
    assert next(c for c in cand if c["cnpj_basico"] == "60000001")["destinacoes"] == {"fundos_idoso": 2022}
    assert S.tamanho_do_lote(400, 30000, date(2027, 2, 1)) == 1000, "depois da medida, o que falta se divide por um mês"


def test_a_revisita_segue_o_prazo_de_cada_classe(tmp_path, monkeypatch):
    univ = [{"cnpj_basico": c} for c in ("1", "2", "3", "4", "5", "6")]
    v = {c: {"em": "2027-01-01", "tributos": True, "provas": {}} for c in "12345"}
    v["5"] = {"em": "2026-12-28", "provas": {"site": "https://x.com.br"}}
    cl = {"1": "patrocinador_ativo", "2": "esg_a_construir"}

    def quem(dia):
        return [e["cnpj_basico"] for e in S.a_revisitar(univ, v, cl, dia, PRM)]
    assert quem(date(2027, 1, 10)) == ["5"], "a que tem site e ainda não foi lida à procura da destinação volta já"
    assert quem(date(2027, 4, 1)) == ["5", "1"] and quem(date(2027, 6, 30)) == ["5", "1", "2"] and quem(date(2028, 1, 1)) == ["5", "1", "2", "3", "4"]
    velho = {"60000001": {"em": "2026-12-23", "regra": 2, "tributos": True, "sinais": {}, "provas": {}, "incentivos": {}}}
    assert _rodada(tmp_path, monkeypatch, (2027, 1, 8), velho, [("60000001", {})])[0] == []
    assert _rodada(tmp_path, monkeypatch, (2028, 1, 8), velho, [("60000001", {})])[0] == ["60000001"]


def test_o_site_fora_do_ar_nao_apaga_o_que_estava_provado(tmp_path, monkeypatch):
    antes = {"em": "2026-12-23", "regra": 2, "sinais": {"pagina_esg": True}, "provas": {"site": "https://empresa.com.br", "pagina_esg": {"url": "https://empresa.com.br/esg"}}, "incentivos": {}}
    _, v, _, _ = _rodada(tmp_path, monkeypatch, (2027, 1, 8), {"60000001": antes}, [("60000001", {})])
    x = v["60000001"]
    assert x["sinais"] == {"pagina_esg": True} and x["em"] == "2027-01-08" and x["tributos"] and x["fora_do_ar_em"]
    novo = {"regra": 2, "sinais": {}, "provas": {"site": "https://empresa.com.br"}}
    assert S.na_revisita(antes, novo) is novo and S.na_revisita({**antes, "regra": 1}, {"provas": {}}) == {"provas": {}}


def test_a_destinacao_tributaria_pede_a_frase_da_empresa():
    rx = S.SINAIS["destinacao_tributaria"]
    for t in ("Patrocinamos projetos pela Lei Rouanet e pela Lei do Esporte", "A empresa realiza a destinação de parte do imposto de renda a projetos sociais",
              "projetos incentivados pela Lei Goyazes", "Apoiamos entidades por meio do Fundo da Infância", "destinação ao Fundo da Pessoa Idosa"):
        assert rx.search(t), t
    for t in ("Lei Rouanet", "Calculamos o imposto de renda da sua empresa", "Nossos projetos são financiados. Consultoria em incentivos fiscais", "fundo de investimento"):
        assert not rx.search(t), t
    assert "destinacao_tributaria" in P.SINAIS_PROPRIOS and PRM["pontuacao"]["afinidade"]["destinacao_tributaria"] == 5


def test_ate_o_fim_da_medida_a_nota_nao_muda(tmp_path, monkeypatch):
    voo = {"regra": 2, "tributos": True, "sinais": {"destinacao_tributaria": True}, "provas": {"site": "https://e.com.br", "destinacao_tributaria": {"url": "u"}}, "incentivos": {}}
    a = _rodada(tmp_path, monkeypatch, (2027, 1, 5), {}, [("60000001", {})], voo)[2][0]["nota"]
    b = _rodada(tmp_path, monkeypatch, (2027, 1, 6), {}, [("60000001", {})], voo)[2][0]["nota"]
    assert a["afinidade"] == 0 and b["afinidade"] == 5 and b["sinais_proprios"] == ["destinacao_tributaria"] and not a["sinais_proprios"]


def test_o_fluxo_continua_marcado_todo_dia():
    f = Path(".github/workflows/sombra-interceptador-esg.yml").read_text(encoding="utf-8")
    assert re.search(r'cron: "47 6 \* \* \*"', f) and "NÃO para em 05/01/2027" in f and "interceptador_esg_radar.py" in f and "interceptador_esg_sombra.py" in f
    fonte = Path("estudos/interceptador_esg_sombra.py").read_text(encoding="utf-8")
    assert "if hoje > FIM:" not in fonte and "a troca nunca acontece sozinha" in fonte
