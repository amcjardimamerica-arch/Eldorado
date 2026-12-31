"""R93 (titular, 26/12/2026): a aba das entidades com a emenda do ano, o recurso declarado no ano, a ficha completa e a planilha só no navegador."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from eldorado.base.painel import oscs as O

PAGINA = Path("eldorado/base/painel/pagina")
JS = (PAGINA / "oscs.js").read_text(encoding="utf-8")
ARQ = (PAGINA / "oscs-arquivo.js").read_text(encoding="utf-8")


def _raiz(tmp: Path, **k) -> Path:
    p = tmp / "verificacao" / "oscs"
    p.mkdir(parents=True)
    e = {"cnpj": "11222333000181", "nome": "Casa Exemplo", "razao": "Associação Casa Exemplo", "municipio": "Goiânia", "area": "saúde", "fontes": ["Receita"], **k}
    (p / "oscs-go-2026-12-26.json").write_text(json.dumps({"levantado_em": "2026-12-26", "ano_ref": 2026, "entidades": [e]}), encoding="utf-8")
    return tmp


def test_a_emenda_leva_os_tres_valores_e_o_parlamentar(tmp_path):
    em = {"destinado": 300, "empenhado": 200, "pago": 0, "autores": ["Fulana", "Beltrano"], "n": 2, "esferas": "em"}
    d = O.montar(_raiz(tmp_path, no_ano={"pago": 0, "n": 2, "emenda": em}, cadastro={"abertura": "2001-02-03", "cnae": "Creche"}))
    lista = d["oscs_goias.json"]
    linha = lista["linhas"][0]
    assert linha[15] == [300, 200, 0, [0, 1], 2, "em"] and lista["autores"] == ["Fulana", "Beltrano"] and lista["ano"] == 2026
    assert lista["contagem"]["emenda_no_ano"] == 1 and lista["contagem"]["emenda_paga"] == 0, "a emenda sem pagamento não conta como recebida"
    c = d["oscs_cadastro.json"]
    assert dict(zip(c["campos"], c["itens"]["11222333000181"], strict=True))["cnae"] == "Creche"


def test_recebida_e_so_a_paga_com_fonte():
    """No levantamento real: o valor recebido no ano sempre vem de registro pago, com o endereço da fonte."""
    for e in O._ler(O.PASTA, "oscs-go")["entidades"]:
        em = (e.get("no_ano") or {}).get("emenda") or {}
        if not em:
            continue
        assert em["pago"] <= em["empenhado"] <= em["destinado"] and em["autores"], e["cnpj"]
        if em["pago"]:
            assert any(r.get("tipo") == "emenda" and r.get("ano") == 2026 and r["situacao"] == "pago" and r["fonte"].startswith("http") for r in e["recursos"]), e["cnpj"]
    assert 'v.some(function(h){return h[3]>0;})?"paga":"semPagar"' in JS   # R99: a mesma regra, nos anos marcados


def test_a_lista_tem_as_colunas_e_a_ficha_abre_o_cadastro_completo():
    """As colunas são as seis de R97 (test_oscs_historico_2712); daqui ficam o filtro das recebidas, a tabela das emendas e a ficha."""
    for t in ("parlamentar: todos", "com emenda recebida", "Destinado", "Empenhado", "Dados cadastrais completos", "<details class=\"os-dob\""):
        assert t in JS, t


def test_o_site_publico_nao_traz_anotacao_comercial_e_a_planilha_nao_sai_do_navegador():
    dados = json.dumps(O._ler(O.PASTA, "oscs-go"), ensure_ascii=False)
    assert not re.search(r'"(prioridade|destaque|motivo|dirigente|anotacao)"\s*:', dados)
    assert not re.search(r"cliente|prospec|captar para", JS + ARQ, re.I)
    assert not re.search(r"fetch\(|XMLHttpRequest|sendBeacon|WebSocket|localStorage", ARQ), "a planilha da pessoa não é enviada"


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_a_planilha_da_pessoa_e_lida_no_navegador(tmp_path):
    x = tmp_path / "minha.xlsx"
    with zipfile.ZipFile(x, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml", '<workbook><sheets><sheet name="Outra" sheetId="1" r:id="rId1"/><sheet name="Para o painel" sheetId="2" r:id="rId2"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Target="/xl/worksheets/sheet2.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", "<sst><si><t>CNPJ</t></si><si><t>Telefone</t></si><si><r><t>Ação </t></r><r><t>&amp; paz</t></r></si></sst>")
        z.writestr("xl/worksheets/sheet2.xml", '<worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
                   '<row r="2"><c r="A2" t="inlineStr"><is><t>11.222.333/0001-81</t></is></c><c r="B2" t="s"><v>2</v></c></row></sheetData></worksheet>')
    prova = tmp_path / "p.js"
    prova.write_text(f"eval(require('fs').readFileSync({str((PAGINA / 'oscs-arquivo.js').resolve())!r},'utf8'));const b=require('fs').readFileSync({str(x)!r});"
                     "OscsArquivo.ler(b.buffer.slice(b.byteOffset,b.byteOffset+b.length)).then(r=>console.log(JSON.stringify([r.colunas,r.itens])));", encoding="utf-8")
    r = subprocess.run(["node", str(prova)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and json.loads(r.stdout) == [["Telefone"], {"11222333000181": ["Ação & paz"]}], r.stderr[-500:]


def test_contato_de_outra_pagina_leva_a_origem_e_a_marca(tmp_path):
    """27/12/2026: o contato achado em outra página pública só entra com o endereço dela; o que não bateu por inteiro sai marcado."""
    c = {"telefones": ["(62) 3000-0000"], "fonte": "Guia de exemplo", "pagina": "https://exemplo.org/casa", "conferir": ["(62) 3000-0000"]}
    d = O.montar(_raiz(tmp_path / "a", contato=c))
    assert d["oscs_goias.json"]["linhas"][0][17] == 5 and d["oscs_fichas.json"]["11222333000181"]["contato"] == c
    d = O.montar(_raiz(tmp_path / "b", contato={**c, "telefones": ["(62) 3000-0001", "(62) 3000-0000"]}))
    assert d["oscs_goias.json"]["linhas"][0][17] == 1, "havendo um contato confirmado, a linha não leva a marca"
    e = {"cnpj": "11222333000181", "nome": "Casa", "contato": {k: v for k, v in c.items() if k != "pagina"}}
    assert any("contato" in f for f in O.so_publico({"entidades": [e]})) and not any("contato" in f for f in O.so_publico({"entidades": [{**e, "contato": c}]}))
    assert "(a conferir)" in JS


def test_a_lista_tem_so_organizacao_da_sociedade_civil():
    """R95, R96 e R100: órgão público, sindicato e o que não é OSC ficam fora; as cooperativas, o Sistema S e a associação de escola ficam dentro."""
    def fora(razao, natureza="associação privada"):
        return O.fora_do_recorte({"razao": razao, "natureza": natureza})
    for r in ("Sindicato Rural de Exemplo", "Secretaria Municipal de Educação", "Fundo Municipal de Turismo", "Condomínio Exemplo", "Comissão de Formatura Exemplo",
              "Conselho da Coordenação Regional de Educação de Exemplo"):
        assert fora(r), r
    assert fora("Federação Exemplo", "entidade sindical")
    assert not fora("Serviço Nacional de Aprendizagem Exemplo", "serviço social autônomo") and not fora("Cooperativa Mista Exemplo", "cooperativa")
    for r in ("Conselho Comunitário de Segurança de Exemplo", "Associação de Pais e Amigos dos Excepcionais", "Colégio Evangélico Exemplo", "Cooperativa Social Exemplo"):
        assert not fora(r), r
    ents = O._ler(O.PASTA, "oscs-go")["entidades"]
    for e in ents:
        assert not O.fora_do_recorte(e), e["cnpj"]
    assert {"cooperativa", "serviço social autônomo"} <= {e["natureza"] for e in ents}
