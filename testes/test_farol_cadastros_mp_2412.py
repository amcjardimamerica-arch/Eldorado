"""R68 (titular, 24/12/2026: «Inclua nos cadastros das associações do farol»): os cadastros permanentes do Ministério Público
ficam no Farol para qualquer associação, com a regra oficial de cada exigência e sem nenhum dado de associação ou de dirigente."""
import json
import re
from pathlib import Path

from test_farol_casos_2312 import PAGINA, PERFIL, _pronto, _roda

from eldorado.base.farol import casos as F

ARQUIVO = Path("config/farol_cadastros_mp.json")
CAD = {c["id"]: c for c in F.cadastros_permanentes()}


def test_os_cadastros_do_mp_estao_no_farol_de_toda_associacao():
    assert {"mpf_goias", "mpgo_compor", "mpgo_destina"} == set(CAD) and F.para_a_pagina()["cadastros"] == list(CAD.values())
    js = (PAGINA / "farol.js").read_text(encoding="utf-8")
    assert '["mpf_goias","Cadastro no MPF em Goiás"]' in js and '["mpgo_compor","Cadastro no Ministério Público de Goiás"]' in js
    assert 'cx("cadastros","Cadastros no Ministério Público"' in js and "umCadastro(k,cadastroPermanente(" in js


def test_cada_exigencia_do_cadastro_diz_de_onde_vem_e_o_endereco_e_oficial():
    docs = F.para_a_pagina()["documentos"]
    for c in CAD.values():
        assert c["passos"] and c["envio"] and c["validade"] and c["prazo_orgao"] and all(r["base"] for r in c["requisitos"]), c["id"]
        assert c["conferencia"] == "confirmado" or c["nao_confirmado"], c["id"]                          # o que não foi confirmado é dito
        for f in [c["portal"], *c["fontes"], *c["base"]]:
            assert re.match(r"https://([a-z0-9-]+\.)*(mpgo\.mp|mpf\.mp|cnj\.jus)\.br/", f["url"]), f["url"]
        assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", f["conferido_em"]) for f in c["fontes"])
    ligados = {r["doc"] for c in CAD.values() for r in c["requisitos"]} & set(docs)
    assert {"estatuto", "ata_eleicao", "certidao_federal", "certidao_estadual", "certidao_municipal", "crf_fgts", "cndt"} <= ligados


def test_o_cadastro_mostra_o_que_falta_sem_supor_o_que_nao_sabe():
    def de(est=None):
        return {c["id"]: c for c in _roda(None, est)["cad"]}
    branco = de()
    assert all(c["prontos"] == 0 and c["itens"][0]["situacao"] == "conferir" for c in branco.values())      # perfil em branco: nada fica pronto
    com = de(_pronto())["mpgo_compor"]
    s = {i.get("doc") or i["texto"]: i["situacao"] for i in com["itens"]}
    assert s["3 anos de existência"] == s["estatuto"] == s["ata_eleicao"] == s["certidao_federal"] == "pronto"
    assert s["crf_fgts"] == s["certidao_municipal"] == "falta" and s["decl_parentesco"] == s["utilidade_publica"] == "conferir"
    # a declaração marcada para outro órgão não vira pronta neste, e a certidão vencida volta a faltar
    p = _pronto()
    p["docs"] |= {"decl_parentesco": {"tem": True}, "certidao_federal": {"tem": True, "vence_em": "2026-12-01"}}
    p["perfil"] = {**PERFIL, "fundada_em": "2025-01-10", "mandato_fim": "2026-11-30", "registros": {"mpgo_compor": "tem"}}
    com = de(p)["mpgo_compor"]
    s = {i.get("doc") or i["texto"]: i["situacao"] for i in com["itens"]}
    assert s["decl_parentesco"] == "conferir" and s["certidao_federal"] == s["3 anos de existência"] == s["ata_eleicao"] == "falta"
    assert com["registro"] == "tem"


def test_nenhum_dado_de_associacao_ou_de_pessoa_no_arquivo_dos_cadastros():
    t = ARQUIVO.read_text(encoding="utf-8")
    assert not re.search(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{3}\.\d{3}\.\d{3}-\d{2}|Jardim América", t)
    assert set(re.findall(r"[\w.-]+@[\w.-]+", t)) == {"cadastrocivel@mpgo.mp.br", "cadastrodaamp@mpgo.mp.br"} and json.loads(t)["conferido_em"]


def test_o_roteiro_do_ministerio_publico_tem_aba_no_farol():
    """titular, 24/12/2026: «Inclua este roteiro em alguma aba do farol de alexandria»: a aba fica em Inscrições e vale para qualquer associação."""
    from eldorado.base.farol.gestao import para_a_pagina
    g, docs = para_a_pagina(), F.para_a_pagina()["documentos"]
    r, fichas = g["roteiro_mp"], {f["id"] for f in g["inscricoes"]}
    assert [e["ficha"] for e in r["etapas"]] == ["mpf_goias", "mpgo_compor"] and r["tambem"]["ficha"] in fichas and all(e["passos"] for e in r["etapas"])
    for c in r["certidoes"]:
        assert set(c["fichas"]) <= fichas and c["de_quem"] and (not c["doc"] or c["doc"] in docs) and (not c["url"] or c["url"].startswith("https://")), c["id"]
    for ficha in ("mpf_goias", "mpgo_compor"):                                              # toda certidão que a ficha pede está no roteiro
        pede = {q["doc"] for q in CAD[ficha]["requisitos"] if q["doc"].startswith("certidao_") or q["doc"] in ("crf_fgts", "cndt")}
        assert pede <= {c["doc"] for c in r["certidoes"] if ficha in c["fichas"]}, ficha
    js = (PAGINA / "farol-gestao.js").read_text(encoding="utf-8")
    assert "function tRoteiroMP(" in js and '["inscricoes/roteiro-mp","Roteiro do Ministério Público"' in js and "Assinar, declarar e enviar é do representante" in js
