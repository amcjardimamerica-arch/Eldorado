"""R77 (titular, 24/12/2026: «Coloque esta inscrição no farol como editais continuos, junto com receita federal, varas de
execuções penais e demais fontes de captação contínuas […] veja quais outras fonte de captação e certificações entram em período
contínuo e faça os critérios e regras de todas»): a lista dos contínuos, com o critério e a regra de cada fonte."""
import json
import re
from pathlib import Path

from eldorado.base.farol import gestao

ARQUIVO = Path("config/farol_gestao/continuos.json")
JS = Path("eldorado/base/painel/pagina/farol-gestao.js").read_text(encoding="utf-8")
G = gestao.para_a_pagina()
FICHAS = {f["id"]: f for f in G["inscricoes"]}
FONTES = {c["ficha"]: c for c in G["continuos"]["fontes"]}


def test_as_fontes_que_o_titular_pediu_estao_nos_continuos():
    assert {"mpf_goias", "mpgo_compor", "mpgo_destina", "receita_mercadorias", "tjgo_pecuniarias", "tjgo_banco_projetos_sociais", "mpt_goias"} <= set(FONTES)
    assert len(FONTES) == len(G["continuos"]["fontes"]) and set(FONTES) <= set(FICHAS)                    # cada fonte tem a sua ficha, uma vez só
    tipos = {t["id"] for t in G["continuos"]["tipos"]}
    assert tipos == {c["tipo"] for c in FONTES.values()} == {"dinheiro", "bens", "certificacao", "cadastro"}


def test_toda_fonte_continua_tem_criterio_e_regra_com_a_origem():
    for i, c in FONTES.items():
        assert c["quando"] and c["criterios"] and c["regras"] and all(x["texto"] and x["base"] for x in [*c["criterios"], *c["regras"]]), i
        assert c["situacao"] in ("sempre", "com_pausa", "por_edital") and FICHAS[i]["requisitos"] and FICHAS[i]["fontes"], i
        assert c.get("publicado", True) or FICHAS[i]["conferencia"] != "nao_confirmado", i


def test_o_que_so_abre_por_edital_ou_para_no_ano_eleitoral_nao_passa_por_continuo():
    assert FONTES["tjgo_pecuniarias"]["situacao"] == FONTES["caixa_bens_moveis"]["situacao"] == "por_edital"          # a vara recebe só no prazo do edital
    assert FONTES["receita_mercadorias"]["situacao"] == "com_pausa" and "eleição" in FONTES["receita_mercadorias"]["quando"]
    assert not {"fac_goias", "pnab", "goyazes", "pronon_pronas", "utilidade_federal", "cnas"} & set(FONTES)
    # R114 (31/12/2026): a lista é uma só; o que só abre por edital fica em «Fechadas agora» e não entra na conta das abertas
    assert '["por_edital","extinta","nao_confirmada"].includes(o.modo)' in JS and '"sem prazo publicado"' in JS and "Estas não recebem pedido hoje." in JS


def test_a_lista_tem_aba_em_editais_e_a_ficha_mostra_os_criterios():
    # R114 (31/12/2026): os contínuos ficam na mesma lista dos editais abertos; o endereço antigo abre a lista já nas permanentes
    assert 'rota.a==="continuos"?"permanente":t.f' in JS and '["permanente","Inscrição permanente"' in JS and 'new Set(["roteiro-mp","continuos"' in JS
    assert "<h2>Critérios e regras</h2>" in JS and "Como escolhem" in JS and "O que juntar" in JS
    livros = [x for c in FONTES.values() for x in c["livros"]]
    assert len(livros) == len(set(livros)) and "L-339b1ac4add060f9" in livros and "juntas.has(f.id)" in JS     # a mesma fonte não aparece duas vezes


def test_nenhum_dado_de_associacao_ou_de_pessoa_nos_continuos():
    t = ARQUIVO.read_text(encoding="utf-8")
    assert not re.search(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}|Jardim América|—|–", t) and json.loads(t)["conferido_em"]


def test_fonte_nova_so_entra_com_a_prova_de_que_vale_em_2027():
    """R81 (titular, 25/12/2026: «Tenho diversas associações. Coloque apenas programas que posso usar em 2027»)."""
    novas = {i: c for i, c in FONTES.items() if c.get("incluida_em", "") >= "2026-12-25"}
    assert "goiania_compensacao_obras" in novas and all(c["vale_2027"]["texto"] and c["vale_2027"]["base"] for c in novas.values())
    assert "lir_reciclagem" not in FONTES or "lir_reciclagem" in novas                                     # a da reciclagem só entra com a lei sancionada
    obras = FICHAS["goiania_compensacao_obras"]
    assert "não é dinheiro" in obras["nome"] and novas["goiania_compensacao_obras"]["valor"].startswith("Não é dinheiro")
    assert obras["quem_pode"].startswith("Qualquer associação") and "Não serve para" in obras["quem_pode"]
