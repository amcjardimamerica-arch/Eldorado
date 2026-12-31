"""R83 (titular, 24/12/2026): as entidades de Goiás e os financiadores de projetos, na aba ao lado do Ranking de empresas."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.painel import oscs as O

PAGINA = Path("eldorado/base/painel/pagina")
JS = (PAGINA / "oscs.js").read_text(encoding="utf-8")
HTML = (PAGINA / "dashboard.html").read_text(encoding="utf-8")


def _raiz(tmp: Path, ents: list, fins: list) -> Path:
    p = tmp / "verificacao" / "oscs"
    p.mkdir(parents=True)
    (p / "oscs-go-2026-12-25.json").write_text(json.dumps({"levantado_em": "2026-12-25", "fontes": ["Receita"], "entidades": ents}), encoding="utf-8")
    (p / "financiadores-2026-12-25.json").write_text(json.dumps({"levantado_em": "2026-12-25", "financiadores": fins}), encoding="utf-8")
    return tmp


def _ent(**k):
    return {"cnpj": "11222333000181", "nome": "Casa Exemplo", "razao": "Associação Casa Exemplo", "municipio": "Goiânia", "area": "saúde", "natureza": "associação privada",
            "ano": "2001", "fontes": ["Receita Federal"], **k}


def test_a_lista_e_compacta_e_a_ficha_so_existe_com_conteudo(tmp_path):
    com = _ent(cnpj="1" * 14, pago=1000, n_recursos=1, recursos=[{"origem": "União", "tipo": "governo federal", "ano": 2024, "valor": 1000, "situacao": "pago"}])
    d = O.montar(_raiz(tmp_path, [_ent(), com], []))
    lista = d["oscs_goias.json"]
    assert lista["total"] == 2 and {k: lista["contagem"][k] for k in ("com_site", "com_recurso", "com_valor_pago", "com_projeto")} == {"com_site": 0, "com_recurso": 1, "com_valor_pago": 1, "com_projeto": 0}
    assert set(d["oscs_fichas.json"]) == {"1" * 14}
    linha = next(x for x in lista["linhas"] if x[0] == "1" * 14)
    assert lista["areas"][linha[4]] == "saúde" and lista["municipios"][linha[3]] == "Goiânia" and linha[7] == 1000 and linha[12] == 2024


def test_o_ultimo_ano_e_o_do_pagamento_e_nao_o_do_indicado(tmp_path):
    rec = [{"origem": "União", "tipo": "governo federal", "ano": 2022, "valor": 5, "situacao": "pago"}, {"origem": "Dep.", "tipo": "emenda", "ano": 2026, "valor": 5, "situacao": "indicado"}]
    assert O.montar(_raiz(tmp_path, [_ent(pago=5, n_recursos=2, recursos=rec)], []))["oscs_goias.json"]["linhas"][0][12] == 2022


def test_o_pago_nao_se_mistura_e_o_nao_lido_e_dito():
    ents = O._ler(O.PASTA, "oscs-go")["entidades"]
    assert len(ents) > 10_000 and len({e["cnpj"] for e in ents}) == len(ents)
    for e in ents:
        pagos = [r for r in e.get("recursos", []) if r["situacao"] in ("pago", "captado")]
        assert not e.get("pago") or pagos, f"{e['cnpj']}: valor pago sem registro de pagamento"
        assert all(r.get("fonte", "").startswith("http") for r in e.get("recursos", [])), f"{e['cnpj']}: recurso sem fonte"
    situacoes = {r["situacao"] for e in ents for r in e.get("recursos", [])}
    assert all(f"{s}:" in JS or f'"{s}":' in JS for s in situacoes), "situação sem explicação na tela"
    assert "pagamento não verificado" in JS and "não verificado" in JS


def test_o_repositorio_publico_so_tem_dado_da_entidade():
    dados = O._ler(O.PASTA, "oscs-go")
    assert O.so_publico(dados) == []
    assert O.so_publico({"entidades": [_ent(contato={"telefones": ["62 99999-0000"]})]}) and O.so_publico({"entidades": [_ent(prioridade="alta")]})


def test_o_motor_do_financiador_e_medido_na_configuracao(tmp_path):
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "a.toml").write_text('[motor]\nnome = "Motor A"\n[[fonte]]\nurl = "https://www.fundo.org/editais"\n[[fonte]]\nurl = "https://goias.gov.br/cultura/"\n', encoding="utf-8")
    fins = [{"nome": "Fundo", "site": "https://fundo.org/"}, {"nome": "Outro", "site": "https://outro.org/"}, {"nome": "Seds", "site": "https://goias.gov.br/social/"}]
    d = O.montar(_raiz(tmp_path, [], fins), cfg)["financiadores.json"]
    assert [x["motores"] for x in d["itens"]] == [["Motor A"], [], []] and d["com_motor"] == 1


def test_a_aba_fica_ao_lado_do_ranking_de_empresas():
    # R118 (titular, 31/12/2026): as duas abas foram juntas para o Farol, e continuam lado a lado
    farol, gestao, empresas = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol.html", "farol-gestao.js", "farol-empresas.js"))
    assert re.search(r'\["empresas","Ranking de empresas",.+?\],\["empresas/entidades","Entidades de Goiás",', gestao)
    assert 'id="oscs-caixa"' in farol and '"oscs.js"' in farol and "window.desenhaOscs()" in empresas and "window.desenhaOscs" in JS
    assert "window.abreModal=abreModal;" in empresas, "a janela da ficha é de dentro do painel: sem isto, o clique na entidade não abre nada"


@pytest.mark.skipif(not shutil.which("node"), reason="sem o node")
def test_a_tela_se_desenha_com_o_levantamento_real(tmp_path):
    for nome, v in O.montar().items():
        (tmp_path / nome).write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    prova = tmp_path / "prova.js"
    prova.write_text(PROVA.replace("ONDE", str(tmp_path)).replace("TELA", str((PAGINA / "oscs.js").resolve())), encoding="utf-8")
    r = subprocess.run(["node", str(prova)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]


PROVA = r"""
const fs=require("fs"); const ev={}; const caixa={dataset:{},innerHTML:"",addEventListener:(n,f)=>ev[n]=f,scrollIntoView(){}};
let modal=""; global.window=global; global.document={getElementById:i=>i==="oscs-caixa"?caixa:null}; window.abreModal=(a,b)=>{modal=a+b;};
global.fetch=u=>Promise.resolve({ok:true,json:()=>Promise.resolve(JSON.parse(fs.readFileSync("ONDE/"+u.replace("dados/","").split("?")[0],"utf8")))});
eval(fs.readFileSync("TELA","utf8"));
const espera=()=>new Promise(r=>setTimeout(r,250)), clica=d=>ev.click({target:{closest:()=>({dataset:d})}}), diz=(c,m)=>{if(!c){console.log(m);process.exit(1);}};
(async()=>{window.desenhaOscs(); await espera();
  diz((caixa.innerHTML.match(/data-ent=/g)||[]).length===60,"a lista não tem 60 linhas"); diz(!/undefined|NaN/.test(caixa.innerHTML),"undefined na lista");
  const n=caixa.innerHTML.match(/data-ent="(\d+)"/)[1]; clica({ent:n}); await espera(); diz(/Recursos de todas as fontes, em todos os anos/.test(modal)&&/Dados cadastrais completos/.test(modal)&&!/undefined|NaN/.test(modal),"ficha: "+modal.slice(0,300));
  ev.change({target:{dataset:{f:"com"},value:"empresa"}}); diz(/data-ent=/.test(caixa.innerHTML),"filtro vazio");
  clica({limpa:"1"}); clica({ano:"2026"}); ev.change({target:{dataset:{f:"em"},value:"paga"}}); diz(/data-ent=/.test(caixa.innerHTML)&&!/os-ano k[01]" data-hist="\d+" data-ano="2026"/.test(caixa.innerHTML),"o filtro de recebidas mistura situações");
  for(const m of [...new Set((caixa.innerHTML.match(/data-ent="(\d+)"/g)||[]))].slice(0,40)){modal="";clica({ent:m.match(/\d+/)[0]});diz(modal&&!/undefined|NaN|\[object/.test(modal),"ficha: "+modal.slice(0,300));}
  clica({limpa:"1"}); clica({cad:"fin"}); await espera(); diz(/data-fin=/.test(caixa.innerHTML)&&!/undefined|NaN/.test(caixa.innerHTML),"financiadores");
  for(let i=0;i<50;i++){modal="";clica({fin:String(i)});diz(modal&&!/undefined|NaN/.test(modal),"financiador "+i+": "+modal.slice(0,300));}
})();
"""
