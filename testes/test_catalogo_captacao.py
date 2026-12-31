"""R44 (titular, 05/11/2026): o catálogo das oportunidades conhecidas (captacao-*) nunca sai do sistema."""
from pathlib import Path


def test_o_catalogo_nao_e_expurgado():
    b = Path("eldorado/base/comandante/biblioteca.py").read_text(encoding="utf-8")
    assert 'str(x["id"]).startswith("captacao-")' in b
    a = Path("eldorado/base/cartorio/analise_externa.py").read_text(encoding="utf-8")
    assert 'if v.decisao == "descartar" and str(v.livro_id).startswith("captacao-"):' in a and 'decisao="arquivar"' in a


def test_as_edicoes_anteriores_viram_previsao():
    from eldorado.base.cartorio.analise_externa import Veredito, _prever_pelas_edicoes
    ev = []

    class D:
        def emitir(self, t, m, d):
            ev.append((t, d))
    _prever_pelas_edicoes(Veredito(livro_id="captacao-001", decisao="valido",
                                   edicoes_anteriores=["2024-03-10", "2025-03-15", "2026-03-12"]), D())
    assert ev and ev[0][0] == "previsao.calculada" and ev[0][1]["proxima_abertura_prevista"][5:7] == "03" and ev[0][1]["confianca"] >= 0.75


def test_a_auditoria_nunca_exclui_o_catalogo(gravador, bancos, diario, tmp_path):
    """31/12/2026: a auditoria tirou 12 fichas do catálogo como «página institucional do governo» (R44: nunca saem)."""
    from datetime import date

    from conftest import AGORA, ev

    from eldorado.base.cartorio.auditoria import aplicar, auditar
    from eldorado.base.nucleo.eventos import ler
    link = "https://www.gov.br/mdh/pt-br/acesso-a-informacao/participacao-social/conselho-nacional-dos-direitos-da-crianca-e-do-adolescente-conanda"
    assert gravador.aplicar([ev("livro.criado", id=i, missao="oportunidades", chave=f"k-{i}", titulo="FDD - meio ambiente — Brasil", uf="BR", orgao="Conanda",
                                link_oficial=link, estrela="sem", selo_livro="sem", informacoes_validadas=0, situacao="em trabalho", criado_em=AGORA,
                                atualizado_em=AGORA) for i in ("captacao-165", "L-comum")]).ok
    res = {r.livro: r for r in auditar(bancos["biblioteca"], date(2026, 12, 31))}
    assert res["L-comum"].validacao == "expurgado"                     # a mesma página, fora do catálogo, continua saindo
    assert res["captacao-165"].validacao != "expurgado" and any("R44" in m for m in res["captacao-165"].motivos)
    aplicar(list(res.values()), diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert [r[0] for r in bancos["biblioteca"].execute("SELECT id FROM livro WHERE situacao = 'excluido'")] == ["L-comum"]
