"""R100 (titular, 27/12/2026, 10h26 a 10h28): nada sai sem ele pedir; as escolas entram e a ficha traz o que foi declarado em documento público."""
from __future__ import annotations

from pathlib import Path

from eldorado.base.painel import oscs as O
from eldorado.base.painel import oscs_novos as N

JS = Path("eldorado/base/painel/pagina/oscs.js").read_text(encoding="utf-8")
DECL = {"documento": "Espelho da emenda, Prefeitura de Goiânia", "processo": "26.4.0-1", "data": "2026-11-30", "telefones": ["(62) 99999-0000"], "emails": ["x@y.org"]}


def _ent(**k):
    return {"entidades": [{"cnpj": "11222333000181", "nome": "Casa", **k}]}


def test_a_escola_entra_e_o_orgao_publico_nao():
    for r in ("Conselho Escolar Exemplo", "Caixa Escolar Exemplo", "Associação de Pais e Mestres da Escola Municipal Exemplo", "Conselho Gestor Condomínio Rio Branco",
              "Associação dos Moradores do Condomínio Exemplo", "Prefeitura Comunitária dos Moradores", "Conselho Comunitário de Segurança"):
        assert not O.fora_do_recorte({"razao": r}), r
    for r in ("Conselho Municipal de Educação", "Coordenação Regional de Educação de Anápolis", "Partido do Exemplo", "Consórcio Intermunicipal", "Sind Trab Exemplo"):
        assert O.fora_do_recorte({"razao": r}), r
    ents = O._ler(O.PASTA, "oscs-go")["entidades"]
    assert len(ents) > 21000 and sum("escolar" in e["razao"].lower() for e in ents) > 2500


def test_o_que_o_documento_declara_vai_a_ficha_com_o_processo():
    assert "declarado" in O.DA_FICHA and "plano" in O.DA_FICHA and not O.so_publico(_ent(declarado=DECL))
    assert "Declarado no documento da emenda" in JS and "Plano de trabalho" in JS
    assert O.so_publico(_ent(declarado={"telefones": ["(62) 99999-0000"]})), "sem o documento de onde veio, não entra"
    d = [e["declarado"] for e in O._ler(O.PASTA, "oscs-go")["entidades"] if e.get("declarado")]
    assert len(d) > 250 and sum(bool(x.get("telefones")) for x in d) > 250 and all(x.get("processo") or x.get("data") for x in d)


def test_o_que_e_pessoal_nunca_vai_a_pagina_aberta():
    assert O.so_publico(_ent(declarado={**DECL, "endereco": "Rua 1, casa 3"}))
    assert O.so_publico(_ent(plano={**DECL, "cpf": "1"})) and O.so_publico(_ent(plano={"documento": "Plano", "data": "2026-01-01", "campos": [["Equipe", "123.456.789-00"]]}))
    assert O.so_publico(_ent(plano={"documento": "Plano", "data": "2026-01-01", "campos": [["Conta bancária", "1"]]}))
    assert O.so_publico(_ent(contato={"telefones": ["(62) 99999-0000"], "fonte": "Receita Federal"})), "o celular da Receita não diz de quem é"


def test_a_leitura_automatica_segue_o_mesmo_recorte():
    x = {"natureza": "3999", "uf": "GO", "situacao": "ATIVA"}
    assert not N.por_que_fica_fora({**x, "razao": "CAIXA ESCOLAR DE TESTE"}) and N.por_que_fica_fora({**x, "razao": "SINDICATO DE TESTE"})


def test_a_inapta_que_recebeu_entra_com_a_situacao():
    x = {"natureza": "3999", "uf": "GO", "situacao": "INAPTA", "razao": "CAIXA ESCOLAR DE TESTE", "municipio": "GOIANIA", "abertura": "", "cnae": "", "bairro": ""}
    assert not N.por_que_fica_fora(x, "11111111000191")
    assert N.entidade("11111111000191", x, {})["cadastro"]["situacao"] == "inapta"
