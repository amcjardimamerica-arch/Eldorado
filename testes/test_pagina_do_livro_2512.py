"""25/12/2026 (R31, R40, R46): as páginas do livro mostram o que vale, pela mesma régua da estrela.

A página escolhia sozinha qual certidão mostrar e ficava com a mais antiga, a herdada do Eldorado0: 2.858 valores errados, 591 deles em livros do
Farol; o órgão era o da página em que o motor achou a oportunidade (132 livros do Farol); e a página «Oportunidade anterior» do livro reunido
contava só os itens que o outro livro não tinha (650 de 929)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import AGORA, ev, livro

from eldorado.base.cartorio.historia import historia_completa
from eldorado.base.cartorio.identidade import unir
from eldorado.base.missao import itens as I
from eldorado.base.nucleo.eventos import Diario, ler

PAGINA = Path("eldorado/base/painel/pagina/livro-paginas.js")


def _paginas(h: dict) -> list[str]:
    """As cinco faces do livro como o navegador as monta: a capa e as páginas 1 a 4."""
    if not shutil.which("node"):
        pytest.skip("sem o node nesta máquina")
    js = ("global.window = {};" + PAGINA.read_text(encoding="utf-8")
          + ";let t = ''; process.stdin.on('data', d => t += d);"
            "process.stdin.on('end', () => console.log(JSON.stringify(window.LivroPaginas._paginas(JSON.parse(t)))));")
    r = subprocess.run(["node", "-e", js], input=json.dumps(h), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


def _c(lid, item, valor, fase, em=AGORA, situacao="comprovado", **extra):
    return ev("certidao.gravada", livro_id=lid, item=item, valor=valor, trecho=valor, pagina=1, fase=fase, situacao=situacao, em=em, **extra)


def test_a_pagina_mostra_o_que_o_claude_leu_no_edital(gravador, bancos):
    b = bancos["biblioteca"]
    antigo, novo = "2026-09-01T00:00:00+00:00", "2026-11-20T00:00:00+00:00"
    assert gravador.aplicar([
        livro("P", "kP", titulo="Edital Clima 2027", orgao="Motor de Recorrência — revisita as oportunidades identificadas", uf="SP"),
        ev("livro.decupado", livro_id="P", validacao="aprovado", validado_em=AGORA, abrangencia="nacional", uf="SP", situacao_prazo="aberta"),
        _c("P", "Órgão / financiador", "Motor de Recorrência", "eldorado0", antigo), _c("P", "Órgão / financiador", "Instituto Clima e Sociedade", "verificacao externa", novo),
        _c("P", "Valor", "R$ 5.000,00", "eldorado0", antigo), _c("P", "Valor", "R$ 7.000,00", "certificacao"),
        _c("P", "Valor", "R$ 20.000,00", "verificacao externa", novo),
        _c("P", "Resultado", "não informado", "certificacao"), _c("P", "Anexos", "Anexo I", "certificacao", situacao="contestado"),
        ev("certidao.gravada", livro_id="P", item="Prazo de recurso", valor=None, fase="verificacao externa", situacao="dispensado",
           justificativa="não se aplica a este edital porque a seleção é direta, sem recurso", em=novo)]).ok
    h = historia_completa(b, "P")
    b.row_factory = None
    colunas = [r[1] for r in b.execute("PRAGMA table_info(certidao)")]
    regua = I.melhor([dict(zip(colunas, r, strict=True)) for r in b.execute("SELECT * FROM certidao WHERE livro_id = 'P'")])
    assert {k: (v["situacao"] != "contestado", v["valor"]) for k, v in h["itens"].items()} == {k: (I.resolvido(c), c["valor"]) for k, c in regua.items()}
    assert not any("id" in c for c in h["certidoes"])                                 # o número da linha não vai ao site

    _capa, dados, etapas, _diario, _anterior = _paginas(h)
    assert "R$ 20.000,00" in dados and "R$ 5.000,00" not in dados and "R$ 7.000,00" not in dados
    assert "Instituto Clima e Sociedade" in dados and "Motor de Recorrência" not in dados and "Nacional (BR)" in dados
    assert "3 de 12" in dados and "3/12" in etapas                                      # o órgão, o valor e a dispensa; «não informado» não é dado


def test_a_oportunidade_anterior_conta_todos_os_itens_do_livro_reunido(gravador, bancos, tmp_path):
    b = bancos["biblioteca"]
    comuns = [("Objeto", "apoio a projetos culturais"), ("Valor", "R$ 20.000,00"), ("Esfera", "privada")]
    assert gravador.aplicar([livro("FICA", "k1", titulo="Edital Alfa 2027"), livro("UNIDO", "k2", titulo="Edital Alfa"),
                             *(_c(lid, item, valor, "verificacao externa") for lid in ("FICA", "UNIDO") for item, valor in comuns),
                             _c("UNIDO", "Modalidade", "edital de seleção", "verificacao externa")]).ok
    d = Diario(tmp_path / "uniao")
    unir(b, d, "FICA", "UNIDO", "o mesmo edital")
    assert gravador.aplicar(list(ler(tmp_path / "uniao"))).ok
    h = historia_completa(b, "FICA")
    [antes] = h["anteriores"]
    assert set(antes["itens"]) == {"Objeto", "Valor", "Esfera", "Modalidade"}
    assert "4 de 12 itens resolvidos" in _paginas(h)[4]
