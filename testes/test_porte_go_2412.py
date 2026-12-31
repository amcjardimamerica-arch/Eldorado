"""R72 (titular, 24/12/2026: «envie para o Eldorado na parte de empresas e inclua no cadastro de contato de cada a opção do site»): a
receita, os impostos e o site entram só acrescentando; o publicado e a estimativa nossa ficam separados; a ficha sempre diz o
que há do site."""
from __future__ import annotations

import json
import re
from pathlib import Path

from conftest import AGORA, ev

from eldorado.base.especial import pesquisa_empresas as P
from eldorado.base.painel.dados import _molde
from eldorado.base.painel.porte_fiscal import potencial
from eldorado.base.painel.ranking import montar

PASTA = Path("verificacao/empresas")
PAGINA = Path("eldorado/base/painel/pagina/farol-empresas.js")   # R118 (31/12/2026): o Ranking mudou para o Farol, com o mesmo código


def _rec(cnpj="11222333", **k):
    return {"cnpj": cnpj, "empresa": "Empresa", "receita": {"tipo": "publicada", "valor": 500_000_000, "ano": 2025, "fonte": "https://fonte.com.br/b.pdf"},
            "impostos": {"irpj_csll": [34_000_000, 34_000_000], "total": [40_000_000, 90_000_000], "como": "IRPJ/CSLL: balanço de 2025"},
            "destinacao": {"caminho": "Rouanet 2027 (IRPJ); doação direta ou patrocínio já"},
            "site": {"endereco": "https://www.empresa.com.br", "situacao": "da empresa"}, **k}


def _arquivo(tmp_path, *recs):
    arq = tmp_path / "porte-x.json"
    arq.write_text(json.dumps({"pesquisa": "teste", "pesquisado_em": "2026-12-24", "empresas": list(recs)}), encoding="utf-8")
    return arq


def _empresa(cnpj, **k):
    return ev("empresa.registrada", cnpj=cnpj, razao_social="Já constava", uf="GO", descoberta_por="importacao", descoberta_em=AGORA, atualizada_em=AGORA, **k)


def _importar(tmp_path, bancos, diario, gravador, *recs):
    r = P.importar_porte(_arquivo(tmp_path, *recs), bancos["biblioteca"], diario, AGORA)
    rel = gravador.aplicar(diario.eventos())
    assert not rel.recusados, rel.recusados
    return r


def test_o_porte_so_acrescenta_e_a_empresa_que_nao_consta_nao_entra(tmp_path, bancos, diario, gravador):
    ficha = json.dumps({"cadastro": {"telefone": "6232750200"}, "pesquisa_go": {"programa": "Instituto X"}})
    gravador.aplicar([_empresa("11222333000181", site="https://ja.constava", ficha=ficha)])
    r = _importar(tmp_path, bancos, diario, gravador, _rec(), _rec("99888777"))
    assert (r["empresas"], r["nao_constavam"], r["sites"]) == (1, 1, 0)
    linhas = bancos["biblioteca"].execute("SELECT cnpj, razao_social, site, ficha FROM empresa").fetchall()
    assert [tuple(x)[:3] for x in linhas] == [("11222333000181", "Já constava", "https://ja.constava")]
    f = json.loads(linhas[0][3])
    assert f["cadastro"]["telefone"] == "6232750200" and f["pesquisa_go"]["programa"] == "Instituto X"      # nada se perde
    assert f["porte_fiscal"]["receita"]["valor"] == 500_000_000


def test_o_site_de_dono_nao_confirmado_nao_vira_o_site_da_empresa(tmp_path, bancos, diario, gravador):
    gravador.aplicar([_empresa("11222333000181"), _empresa("44555666000181")])
    r = _importar(tmp_path, bancos, diario, gravador, _rec(),
                  _rec("44555666", site={"endereco": "https://talvez.com.br", "situacao": "a confirmar se é da empresa"}))
    assert (r["sites"], r["sites_a_confirmar"]) == (1, 1)
    sites = dict(tuple(x) for x in bancos["biblioteca"].execute("SELECT cnpj, site FROM empresa"))
    assert sites == {"11222333000181": "https://www.empresa.com.br", "44555666000181": None}


def test_o_arquivo_e_importado_uma_vez_e_o_ranking_mostra(tmp_path, bancos, diario, gravador):
    gravador.aplicar([_empresa("11222333000181"), _empresa("11222333")])                 # a mesma empresa em duas linhas do cadastro
    _arquivo(tmp_path, _rec())
    assert len(P.importar_pasta(bancos["biblioteca"], diario, tmp_path)["importados"]) == 1
    gravador.aplicar(diario.eventos())
    _arquivo(tmp_path, _rec())
    assert P.importar_pasta(bancos["biblioteca"], diario, tmp_path)["importados"] == []
    r = montar(bancos["biblioteca"], _molde)
    assert r["com_site"] == 2
    for e in r["empresas"]:                                                              # o site e a receita valem para as duas linhas
        assert e["site"] == "https://www.empresa.com.br" and e["porte_fiscal"]["receita"]["tipo"] == "publicada" and e["pontuacao"]["porque"]
        assert e["potencial"]["apurou"] and e["potencial"]["irpj"]["por_lei"]["rouanet"]["max"] == 600_000


def test_a_estimativa_se_declara_e_quem_nao_paga_irpj_nao_tem_valor():
    p = _rec(receita={"tipo": "estimada", "valor": 300_000_000, "min": 150_000_000, "max": 600_000_000, "confianca": "baixa", "como": "posição no ICMS"})
    x = potencial(p)
    assert x["apurou"] and "estimada por nós" in x["base_do_calculo"] and "Estimativa nossa" in x["aviso"] and len(x["passos"]) == 4
    assert x["irpj"]["direcionavel_max"] == sum(y["max"] for y in x["irpj"]["por_lei"].values())
    for caminho in ("Fundo social, FATES ou patrocínio direto", "Estatal: só por edital", "Aguardar: prejuízo reduz ou zera o IRPJ"):
        y = potencial(_rec(destinacao={"caminho": caminho, "lucro": 1_000_000}))
        assert y["apurou"] is False and y["motivo"]
    assert potencial(_rec(impostos={"irpj_csll": [0, 0]}))["apurou"] is False


def test_o_arquivo_publico_separa_o_publicado_do_estimado_e_nao_traz_contato_de_pessoa():
    arqs = [*PASTA.glob("porte-*.json"), *(a for a in (PASTA / "importados").glob("porte-*.json") if not a.stem.endswith("-relatorio"))]
    assert arqs
    for arq in arqs:
        pac = json.loads(arq.read_text(encoding="utf-8"))
        assert pac["total"] == len(pac["empresas"]) == len({x["cnpj"] for x in pac["empresas"]})
        assert not re.search(r"@|\bCPF\b|\*{3}\d|\(\d{2}\) ?\d{4}", json.dumps(pac, ensure_ascii=False))       # sem e-mail, CPF nem telefone
        for x in pac["empresas"]:
            r = x["receita"]
            assert re.fullmatch(r"\d{8}", x["cnpj"]) and r["tipo"] in ("publicada", "estimada") and r["valor"] > 0, x["cnpj"]
            if r["tipo"] == "publicada":
                assert r["ano"] and str(r["fonte"]).startswith("http"), x["cnpj"]
            else:
                assert r["min"] <= r["valor"] <= r["max"] and r["como"] and r["confianca"], x["cnpj"]
            assert all(len(v) == 2 and 0 <= v[0] <= v[1] for k, v in x["impostos"].items() if k not in ("como", "publicado")), x["cnpj"]
            assert potencial(x)["apurou"] in (True, False)


def test_a_ficha_tem_sempre_a_opcao_do_site_e_diz_o_que_e_estimativa():
    h = PAGINA.read_text(encoding="utf-8")
    for trecho in ("${_siteHtml(e)}", "a levantar", "a confirmar se é da empresa", 'value="site">com site', "pg-site", "Abrir o site",
                   "${_porteHtml(e.porte_fiscal)}", "faixa estimada por nós", "estimativa nossa", "O que o balanço publicou"):
        assert trecho in h, trecho
