"""R91 (titular, 26/12/2026: «todos os dados devem estar contemplados em um só dashboard com um gráfico tipo radar da experiência da Associação»):
o painel único da associação. O que aqui se prende: só a prova guardada pontua, todas as áreas estão no radar e nada do que existia se perdeu."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.farol import gestao

PAGINA = Path("eldorado/base/painel/pagina")


def _radar(eventos):
    if not shutil.which("node"):
        pytest.skip("sem o Node nesta máquina")
    js = """const M=require("./eldorado/base/painel/pagina/farol-motor.js"),{G,E}=JSON.parse(require("fs").readFileSync(0,"utf8"));
      process.stdout.write(JSON.stringify(M.radar({perfil:{experiencias:E}},G,"2026-12-26")));"""
    r = subprocess.run(["node", "-e", js], input=json.dumps({"G": gestao.para_a_pagina(), "E": eventos}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:900]
    d = json.loads(r.stdout)
    return d, {x["id"]: x for x in d["eixos"]}


def _evento(n, area, *provas, **mais):
    return {"id": f"e{n}", "titulo": f"Evento {n}", "ano": "2025", "area": area, "provas": [{"id": f"p{n}{k}", "tipo": k} for k in provas], **mais}


BOA = ("relatorio", "fotos", "presenca")


def test_so_a_prova_guardada_acende_o_radar():
    d, x = _radar([_evento(1, "cultura"), _evento(2, "cultura"), _evento(3, "cultura"), _evento(4, "esporte", "fotos"), _evento(5, "saude", *BOA), _evento(6, "saude", *BOA), _evento(7, "saude", *BOA),
                   _evento(8, "educacao", *BOA, "nota", "declaracao"), _evento(9, "", *BOA)])
    assert x["cultura"]["v"] == 0 and x["cultura"]["pode"] == 100 and x["cultura"]["com"] == 0      # três eventos só contados não provam nada
    assert x["saude"]["v"] == 100 and x["educacao"]["v"] == 33                                      # um evento, por mais provado, enche só a sua parte
    assert 0 < x["esporte"]["v"] < 33
    assert d["top"] == ["saude", "educacao", "esporte"] and d["provadas"] == 3 and len(d["sem_area"]) == 1
    vazio, _ = _radar([])
    assert vazio["top"] == [] and vazio["provadas"] == 0 and all(e["v"] == 0 for e in vazio["eixos"])


def test_o_radar_tem_todas_as_areas_dos_editais_e_as_mais_finas():
    G = gestao.para_a_pagina()
    R, areas = G["questionario"]["areas_radar"], {a for a in G["areas"] if a != "qualquer"}
    assert areas <= {r["id"] for r in R} and len(R) == len({r["id"] for r in R}) == 18
    assert all(r["area"] in areas and r["nome"] and r["inclui"] for r in R)                         # toda área fina conta nos editais dentro de uma área deles
    assert all(r["area"] == r["id"] for r in R if r["id"] in areas)
    # a área fina só vale dentro da mesma área; trocada a área, o evento volta para a maior
    _, x = _radar([_evento(1, "assistencia_social", "fotos", tema="seguranca_alimentar"), _evento(2, "cultura", "fotos", tema="seguranca_alimentar")])
    assert x["seguranca_alimentar"]["n"] == 1 and x["assistencia_social"]["n"] == 0 and x["cultura"]["n"] == 1


def test_a_associacao_e_um_painel_so_com_as_acoes_raras_nas_ferramentas():
    js, css = ((PAGINA / n).read_text(encoding="utf-8") for n in ("farol-gestao.js", "farol-gestao.css"))
    t = js[js.index("function tAssociacao("):js.index("function janProva(")]
    fe = js[js.index("function ferramentas("):js.index("function areasDo(")]
    # os seis indicadores e as cinco partes; a parte aberta fica embaixo dos indicadores, no lugar do radar
    assert re.findall(r'\$\{ind\("\w*","([^"]+)"', t)[:5] == ["Preparo para editais", "Experiência", "Documentos", "Projetos", "Dinheiro"] and '"Próxima data"' in t
    assert t.index('class="pa-i"') < t.index('${parte("questionario"') and '${ab?"":resumo()}' in t
    # quatro botões de todo dia, e nenhum deles é raro
    alto = t[t.index('<div class="fg-bts">${bt("evento","+ Evento"'):t.index("${ferramentas(id)}</div></header>")]
    assert re.findall(r'bt\("([\w-]+)"', alto) == ["evento", "prova-nova", "doc-novo", "ficha"]
    # o que é raro está nas ferramentas, com nome para o leitor de tela
    assert 'aria-label="Ferramentas"' in fe
    for acao in ("relatorio", "plano-acao", "copiar", "as-link", "assoc-nova", "excluidas", "assoc-apaga"):
        assert f'bt("{acao}"' in fe, acao
    assert 'data-m="copia"' in fe and 'href="#associacao/guardado"' in fe
    # cada associação tem o seu cartão, e o desenho grande também se lê por escrito
    assert 'T.length>1?cartoes(T,id):""' in t and 'data-a="assoc-usa"' in js and 'role="img" aria-label="Radar da experiência comprovada' in js and "Ver as ${R.eixos.length} áreas" in js
    # o destaque das três áreas é a medalha na ponta, com o mesmo número na lista: nenhum feixe pintado para fora da forma
    assert "ra-c" not in js and "ra-c{" not in css and js.count("${lugar(R,") == 2 and 'class="ra-k"' in js and 'class="pa-k"' in js
    assert "repeat(2,minmax(0,1fr));" not in css[css.index(".pa-m{"):css.index("/* o radar */")]     # quadros lado a lado, nunca duas metades
