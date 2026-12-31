"""R98 (titular, 27/12/2026: «Ao entrar emendas do novo ano inclua no histórico»): o recurso novo entra sozinho, uma vez só. O ano de 2027 aqui é
SIMULADO e só existe na pasta temporária do teste."""
from __future__ import annotations

import gzip
import json
import re
import urllib.error
from datetime import datetime
from pathlib import Path

import yaml

from eldorado.base.painel import oscs as O
from eldorado.base.painel import oscs_novos as N

COL = ["tipo", "empenho", "ordem", "data", "orgao", "credor", "documento", "valor", "elemento", "fonte", "funcao", "historico"]
CASA, NOVA, SIND = "11111111000111", "22222222000122", "33333333000133"


def _ev(tipo, emp, data, doc, valor, texto="", el="33504100", fu="04", fonte="100", credor="CASA DE TESTE"):
    return [tipo, emp, "", data, "SECRETARIA MUNICIPAL DE GOVERNO", credor, doc, valor, el, fonte, fu, texto]


def _base():
    rec = [{"origem": "Aava Santiago", "autor": "Aava Santiago", "tipo": "emenda", "especie": "emenda parlamentar", "esfera": "municipal", "ano": 2026, "situacao": "pago",
            "valor": 100, "pago": 100, "empenhado": 100, "mecanismo": "emenda municipal 1.01", "fonte": "https://x.gov.br", "chaves": ["m:20260000000000001", "p:2026:1.01"]},
           {"origem": "Aava Santiago", "autor": "Aava Santiago", "tipo": "emenda", "especie": "emenda parlamentar", "esfera": "municipal", "ano": 2026, "situacao": "empenhado",
            "valor": 50, "empenhado": 50, "mecanismo": "emenda municipal 1.02", "fonte": "https://x.gov.br", "chaves": ["m:20260000000000002"]},
           {"origem": "Antigo", "autor": "Antigo Nome", "tipo": "emenda", "especie": "emenda parlamentar", "esfera": "federal", "ano": 2022, "situacao": "pago", "valor": 7, "pago": 7,
            "mecanismo": "emenda parlamentar federal", "fonte": "https://x.gov.br"}]
    casa = {"cnpj": CASA, "nome": "Casa de Teste", "razao": "Casa de Teste", "municipio": "Goiânia", "area": "saúde", "natureza": "associação privada", "fontes": ["Receita Federal"],
            "recursos": rec, "n_recursos": 3, "pago": 107}
    return {"levantado_em": "2026-12-27", "ano_ref": 2026, "entidades": [casa], "empenhos_de_contrato": ["20260000000000009"],
            "cobertura": [{"esfera": "m", "fonte": "Prefeitura de Goiânia: emendas", "lido": "2024 a 2026."}, {"esfera": "e", "fonte": "Goyazes", "lido": "2022 a 2026."}]}


def _fonte(eventos):
    """A Prefeitura simulada: o ano novo com o que o teste mandar, e a Receita com três CNPJs."""
    enche = [json.dumps(_ev("liquidacao", "x", "2026-01-01", CASA, 1))] * 50_000
    receita = {NOVA: ("ASSOCIACAO ESPORTIVA NOVA DE TESTE", "3999", "GO", "ATIVA"), SIND: ("SINDICATO DE TESTE", "3131", "GO", "ATIVA")}

    def pega(url, *_):
        if m := re.search(r"despesa_eventos_(\d{4})", url):
            if m[1] not in eventos and m[1] not in ("2024", "2025", "2026"):
                raise urllib.error.HTTPError(url, 404, "não há", {}, None)  # type: ignore[arg-type]
            linhas = [json.dumps(e) for e in eventos.get(m[1], [])] + (enche if m[1] == "2026" else [])
            return gzip.compress("\n".join([json.dumps({"colunas": COL}), *linhas]).encode())
        if url.endswith("painel_goiania.json"):
            return json.dumps({"exercicio": 2026, "linhas": []}).encode()
        r = receita.get(url[-14:])
        if not r:
            raise urllib.error.HTTPError(url, 404, "não há", {}, None)  # type: ignore[arg-type]
        return json.dumps({"razao_social": r[0], "codigo_natureza_juridica": r[1], "uf": r[2], "descricao_situacao_cadastral": r[3], "municipio": "ANAPOLIS",
                           "data_inicio_atividade": "2020-01-02", "ddd_telefone_1": "62999999999", "email": "fulano@exemplo.com", "qsa": [{"nome_socio": "FULANO"}]}).encode()
    return pega


EMP = {"2026": [_ev("empenho", "20260000000000001", "2026-05-01", CASA, 100, "EPI 1.01 DO VEREADOR(A) AAVA SANTIAGO DESTINADO A(AO) CASA"),
                _ev("pagamento", "20260000000000001", "2026-06-01", CASA, 100),
                _ev("empenho", "20260000000000002", "2026-12-01", CASA, 50, "EPI 1.02 DO VEREADOR(A) AAVA SANTIAGO DESTINADO A(AO) CASA"),
                _ev("empenho", "20260000000000009", "2026-12-01", CASA, 900, "TERMO DE COLABORACAO DO HOSPITAL, VEREADOR X"), _ev("pagamento", "20260000000000009", "2026-12-02", CASA, 900)],
       "2027": [_ev("pagamento", "20260000000000002", "2027-02-10", CASA, 50),
                _ev("empenho", "20270000000000001", "2027-03-01", CASA, 80, "EMENDA MUNICIPAL N. 3.07 VEREADORA NOVATA DA SILVA PARA CUSTEIO"),
                _ev("pagamento", "20270000000000001", "2027-03-05", CASA, 30), _ev("pagamento", "20270000000000001", "2027-04-05", CASA, 50),
                _ev("empenho", "20270000000000002", "2027-03-01", CASA, 400, "SERVICOS MEDICOS AMBULATORIAIS SUS", el="33903900", fu="10"), _ev("pagamento", "20270000000000002", "2027-03-02", CASA, 400),
                _ev("empenho", "20270000000000003", "2027-03-01", NOVA, 60, "TERMO DE FOMENTO COM O FMDCA", el="33504300", fu="08", credor="ASSOCIACAO ESPORTIVA NOVA"),
                _ev("pagamento", "20270000000000003", "2027-03-09", NOVA, 60),
                _ev("empenho", "20270000000000004", "2027-03-01", SIND, 60, "EMENDA MUNICIPAL N. 3.08", credor="ENTIDADE DE CLASSE"), _ev("pagamento", "20270000000000004", "2027-03-09", SIND, 60)]}


def _ler(eventos=EMP, antes=None, quando=datetime(2027, 5, 3)):
    return N.atualizar(_base(), antes or {}, ["goiania"], quando, _fonte(eventos))


def test_2027_entra_sozinho_e_o_mesmo_dinheiro_conta_uma_vez():
    novo, falhas = _ler()
    assert not falhas
    e = {x["cnpj"]: x for x in N.somar(_base(), novo)["entidades"]}
    h = O.historico(e[CASA])
    assert [x for x in h if x[0] == 2027] == [[2027, "m", 1, 130, 0]], "os 50 empenhados em 2026 e pagos em 2027 mais os 80 de 2027; o contrato de serviço fica fora"
    assert [x for x in h if x[0] == 2026] == [[2026, "m", 1, 100, 0]], "o empenho pago no ano seguinte sai de 2026, e o já contado não se repete"
    assert e[CASA]["pago"] == 100 + 7 + 130 and h[-1][:1] == [2022], "o ano antigo continua no total"
    assert {r["autor"] for r in e[CASA]["recursos"] if r["ano"] == 2027} == {"Aava Santiago", "Novata da Silva"}


def test_a_segunda_leitura_nao_soma_de_novo():
    novo, _ = _ler()
    de_novo, _ = _ler(antes=json.loads(json.dumps(novo)))
    assert N.somar(_base(), de_novo) == N.somar(_base(), novo)


def test_a_entidade_nova_entra_so_se_for_osc_e_sem_contato():
    novo, _ = _ler()
    e = {x["cnpj"]: x for x in N.somar(_base(), novo)["entidades"]}
    assert set(e) == {CASA, NOVA}, "o sindicato fica fora"
    assert e[NOVA]["area"] == "esporte" and e[NOVA]["recursos"][0]["especie"] == "FIA" and e[NOVA]["pago"] == 60
    texto = json.dumps(novo, ensure_ascii=False)
    assert "999999999" not in texto and "@" not in texto and "FULANO" not in texto.upper(), "o repositório é público"
    assert not O.so_publico({"entidades": [{k: v for k, v in e[NOVA].items()}]})


def test_2027_vira_botao_e_2022_sai_dos_cinco(tmp_path):
    pasta = tmp_path / O.PASTA
    pasta.mkdir(parents=True)
    (pasta / "oscs-go-2026-12-27.json.gz").write_bytes(gzip.compress(json.dumps(_base()).encode()))
    antes = O.montar(tmp_path)["oscs_goias.json"]
    assert antes["anos"] == [2022, 2023, 2024, 2025, 2026]
    (pasta / N.ARQUIVO).write_bytes(gzip.compress(json.dumps(_ler()[0]).encode()))
    saida = O.montar(tmp_path)
    d = saida["oscs_goias.json"]
    assert d["anos"] == [2023, 2024, 2025, 2026, 2027] and d["levantado_em"] == "2027-05-03" and d["ano"] == 2026
    assert next(x for x in d["linhas"] if x[0] == CASA)[7] == 237 and '"chaves"' not in json.dumps(saida)
    assert d["cobertura"][0]["sozinho"] == "todo dia" and "sozinho" not in d["cobertura"][1]


def test_a_fonte_que_falha_deixa_a_leitura_anterior():
    novo, _ = _ler()

    def cai(url, *_):
        raise OSError("fora do ar")
    depois, falhas = N.atualizar(_base(), novo, ["goiania"], datetime(2027, 5, 4), cai)
    assert falhas and depois["por_fonte"] == novo["por_fonte"] and depois["leituras"] == novo["leituras"]


def test_a_transferencia_federal_nao_conta_a_emenda_de_novo():
    t = [{"cnpj": CASA, "ano": 2027, "chave": "t:8535", "objeto": "Estruturacao de unidades", "valor_pago": 300.0}, {"cnpj": CASA, "ano": 2027, "chave": "t:20ZF", "objeto": "Cultura", "valor_pago": 500.0}]
    em = [{"cnpj": CASA, "ano": 2027, "objeto": "Estruturação de unidades", "pago": 300.0}, {"cnpj": CASA, "ano": 2027, "objeto": "Outra", "pago": 100.0}]
    assert [(r["chave"], r["valor"]) for r in N.sem_as_emendas(t, em)] == [("t:20ZF", 400.0)]


def test_a_parte_da_emenda_estadual_e_a_mesma_emenda():
    """A lista do Estado divide a emenda (1094.11 e 1094.43) e o pagamento escreve só 1094: é o mesmo dinheiro."""
    antes = [{"tipo": "emenda", "ano": 2026, "situacao": "pago", "pago": v, "valor": v, "esfera": "estadual", "autor": "X Y", "chaves": ["e:2026:1094"]} for v in (200, 100)]
    novo = {"cnpj": CASA, "chave": "e:2026:1094", "ano": 2026, "tipo": "emenda", "esfera": "estadual", "situacao": "pago", "autor": "X Y"}
    assert N._juntar(antes, [{**novo, "pago": 300, "valor": 300}], 2026) == (antes, False)
    depois, mudou = N._juntar(antes, [{**novo, "pago": 350, "valor": 350}], 2026)
    assert mudou and len(depois) == 2 and sum(r["pago"] for r in depois) == 350


def test_o_empenho_diz_de_quem_e_o_dinheiro():
    c = N.classe_goiania
    assert c("EPI NR. 496 VEREADOR LEO JOSE", "33504100", "04", "100") == ("m", "emenda parlamentar")
    assert c("EMENDA PARLAMENTAR FEDE RAL DO SENADOR JORGE KAJURU PORTARIA GM/MS", "33903900", "10", "107")[0] == "f"
    assert c("EMENDA IMPOSITIVA ESTADUAL NR. 3015, DO DEPUTADO ESTADUAL LUCAS", "33504100", "04", "237")[0] == "e"
    assert c("EXAMES DO SUS", "33903900", "10", "107") is None and c("ANUIDADE DE 2027", "33504100", "12", "101") is None
    assert [N.numero_da_emenda(x) for x in ("EPI 951-12", "emenda parlamentar impositiva número 591.13 do", "EMENDA NR.3.05/ PARLAMENTAR")] == ["951.12", "591.13", "3.05"]


def test_o_recorte_vale_para_quem_entra_sozinho():
    x = {"natureza": "3999", "uf": "GO", "situacao": "ATIVA", "razao": "ASSOCIACAO BENEFICENTE"}
    assert N.por_que_fica_fora(x) == ""
    for muda in ({"uf": "DF"}, {"situacao": "BAIXADA"}, {"natureza": "1244"}, {"razao": "SINDICATO RURAL DE X"}, {"razao": "SECRETARIA MUNICIPAL DE Y"}):
        assert N.por_que_fica_fora({**x, **muda}), muda


def test_a_escola_entra_sozinha_e_a_filial_espera():
    x = {"razao": "CONSELHO ESCOLAR DE TESTE", "natureza": "3999", "uf": "GO", "situacao": "ATIVA"}
    assert not N.por_que_fica_fora(x, "11111111000191")
    assert "filial" in N.por_que_fica_fora(x, "11111111000272")


def test_a_emenda_sai_da_acao_em_que_o_valor_bate():
    t = [{"cnpj": "1", "ano": 2027, "chave": f"t:{a}", "objeto": o, "valor_pago": v} for a, o, v in (("8585", "Atencao", 9000.0), ("8535", "Estrutura", 2000.0))]
    assert [(r["chave"], r["valor"]) for r in N.sem_as_emendas(t, [{"cnpj": "1", "ano": 2027, "pago": 2000.0, "objeto": "Múltiplo"}])] == [("t:8585", 9000.0)]


def test_o_levantamento_diz_de_que_dinheiro_se_trata():
    """Sem a chave, a leitura automática contaria duas vezes o que o levantamento já tem de 2026."""
    d = O._ler(O.PASTA, "oscs-go")
    pagos = [r for e in d["entidades"] for r in e.get("recursos") or [] if r.get("ano") == 2026 and O.recebido(r) and re.search("goiania.go.gov.br|portaldatransparencia|dadosabertos.go|versalic", r["fonte"])]
    assert len(pagos) > 500 and all(r.get("chaves") for r in pagos)
    assert len(d["empenhos_de_contrato"]) > 1000


def test_o_que_esta_gravado_soma_sem_estragar():
    d, novos = O._ler(O.PASTA, "oscs-go"), N.ler_novos()
    s = N.somar(d, novos)
    assert not O.so_publico(s) and len(s["entidades"]) >= len(d["entidades"])
    assert "telefone" not in json.dumps(novos).lower() and not re.search(r"\w@\w", json.dumps(novos))


def test_o_fluxo_le_todo_dia_e_nao_toca_no_onisciente():
    y = Path(".github/workflows/entidades-recursos.yml").read_text(encoding="utf-8")
    assert yaml.safe_load(y)["jobs"]["ler"] and 'cron: "35 9 * * *"' in y and "verificacao/oscs/recursos-novos.json.gz" in y
    assert "onisciente" not in y.lower().replace("onisciente publica", "")
    assert set(N.FREQUENCIA) == set(N.LEITURAS) == set(N.COBRE)


def test_o_empenho_de_goiania_cumpre_a_indicacao_que_o_painel_ja_trazia():
    """R111: a emenda indicada que depois foi empenhada é o mesmo dinheiro, mesmo quando o texto do empenho corta ou troca o número."""

    def indica(n, v, autor):
        return {"tipo": "emenda", "esfera": "municipal", "ano": 2026, "valor": v, "destinado": v, "situacao": "indicado", "autor": autor, "chaves": [f"p:2026:{n}"]}

    def empenha(num, n, v, autor, pago=0):
        x = {"tipo": "emenda", "esfera": "municipal", "ano": 2026, "chave": f"m:2026{num}", "autor": autor, "mecanismo": f"emenda municipal {n}", "destinado": v}
        return {**x, "empenhado": v, "pago": pago, "valor": pago or v, "situacao": "pago" if pago else "empenhado"}

    antes = [indica("14.01.03", 550000, "Heyler Leão"), indica("36.05", 50000, "Willian Veloso"), indica("12.02", 900, "Geverson Abel"), indica("9.09", 70, "Outro")]
    novos = [
        empenha("1", "14.01", 550000, "Heyler Luiz Leao"),  # número cortado, mesmo valor
        empenha("2", "36.40", 50000, "Willian Veloso", 50000),  # número trocado, mesmo vereador e valor
        empenha("3", "12.02", 1000, "Geverson Abel"),  # mesmo número, valor acertado depois
        empenha("4", "3.01", 70, "Fulano"),  # só o valor coincide: é outra emenda
    ]
    depois, mudou = N._juntar(antes, novos, 2026)
    assert mudou and len(depois) == 5
    assert [r["situacao"] for r in depois] == ["empenhado", "pago", "empenhado", "indicado", "empenhado"]
    assert depois[1]["chaves"] == ["p:2026:36.05", "m:20262"] and depois[1]["pago"] == 50000
    assert N._juntar(depois, novos, 2026)[0] == depois  # ler de novo no dia seguinte não soma outra vez
