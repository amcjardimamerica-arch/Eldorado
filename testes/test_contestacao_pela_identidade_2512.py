"""25/12/2026 (validação diária): a contestação apontava a certidão pelo número do banco. Na remontagem de 25/12, 4.313 contestações não
acharam a certidão e as outras podiam mudar a certidão de outro livro (o mesmo defeito do N-02, de 25/11, agora na contestação)."""
from conftest import AGORA, ev, livro


def _certidao(lid, item, valor):
    return ev("certidao.gravada", livro_id=lid, item=item, valor=valor, trecho=valor, pagina=1, fase="certificacao", situacao="comprovado", em=AGORA)


def _base():
    return [livro(), livro(id="L2", chave="k2"), _certidao("L1", "Valor", "R$ 10"), _certidao("L2", "Valor", "R$ 20"), _certidao("L2", "Valor", "R$ 30")]


def _situacoes(b):
    return {(r[0], r[1]): r[2] for r in b.execute("SELECT livro_id, valor, situacao FROM certidao")}


def test_com_o_numero_de_outro_banco_muda_a_certidao_certa(gravador, bancos):
    gravador.aplicar(_base())
    r = gravador.aplicar([ev("certidao.contestada", id=1, situacao="contestado", livro_id="L2", item="Valor", valor="R$ 20"),
                          ev("certidao.contestada", id=98650, situacao="contestado", livro_id="L2", item="Valor", valor="R$ 30")])
    assert r.ok, r.recusados
    assert _situacoes(bancos["biblioteca"]) == {("L1", "R$ 10"): "comprovado", ("L2", "R$ 20"): "contestado", ("L2", "R$ 30"): "contestado"}


def test_o_evento_antigo_segue_pelo_numero_e_a_certidao_que_nao_existe_e_recusada(gravador, bancos):
    gravador.aplicar(_base())
    assert gravador.aplicar([ev("certidao.contestada", id=1, situacao="contestado")]).ok
    assert _situacoes(bancos["biblioteca"])[("L1", "R$ 10")] == "contestado"
    r = gravador.aplicar([ev("certidao.contestada", id=999, situacao="contestado"),
                          ev("certidao.contestada", id=2, situacao="contestado", livro_id="L1", item="Valor", valor="R$ 99")])
    assert len(r.recusados) == 2
    assert _situacoes(bancos["biblioteca"])[("L2", "R$ 20")] == "comprovado"       # o número 2 é de outro livro: não é tocado


def test_todo_emissor_diz_de_quem_e_a_certidao():
    import re
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1] / "eldorado"
    chamadas = [(p.name, m) for p in raiz.rglob("*.py") for m in re.findall(r'emitir\("certidao\.contestada",[^\n]*', p.read_text(encoding="utf-8"))]
    assert len(chamadas) >= 4
    assert all('"livro_id"' in m or "**" in m for _, m in chamadas), chamadas
