"""22/12/2026 (R65, decisão da titular): «Só depois do Chrome» — o livro bronze só vai ao Farol depois que o Claude no
Chrome o lê. O bronze que a régua de 20/12 levou ao Farol sem essa leitura volta ao Chrome; o lido fica no Farol."""
from conftest import AGORA, ev
from test_solucao_fila_2012 import HOJE, _fases, _livro

from eldorado.base.comandante import solucao as S
from eldorado.base.nucleo.eventos import ler

PRAZO = {"Prazo de inscrição": "até 30 de dezembro de 2026", "Objeto": "apoio a projetos comunitários"}


def _veredito_do_chrome(i):
    return [ev("veredito.gravado", livro_id=i, origem="chrome", decisao="valido", motivo="edital oficial lido", como_encontrou="busca", em=AGORA)]


def test_o_bronze_vai_ao_farol_so_com_a_leitura_do_chrome(gravador, bancos, diario, tmp_path):
    assert gravador.aplicar(_livro("SEM", "analise externa", PRAZO) + _livro("VER", "analise externa", PRAZO) + _veredito_do_chrome("VER")
                            + _livro("TETO", "preparacao", PRAZO)).ok
    b = bancos["biblioteca"]
    sol = {x["id"]: x["solucao"] for x in S.avaliar(b, HOJE)}
    assert sol["VER"] == "parcial bronze", "o veredito do Chrome libera o bronze ao Farol"
    assert sol["SEM"] == "chrome", "o bronze sem a leitura do Chrome fica para o Chrome"
    assert sol["TETO"] == "em busca", "na preparação com tentativas o bronze segue em busca"
    S.resolver_fila(b, diario, HOJE)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    fase = _fases(b)
    assert (fase["VER"], fase["SEM"]) == ("farol", "analise externa")


def test_o_bronze_que_foi_ao_farol_sem_o_chrome_volta_ao_chrome(gravador, bancos, diario, tmp_path):
    antigo = "solução da fila (R65): estrela de bronze, informação parcial depois dos meios do sistema — ao Farol"
    evs = []
    for i in ("FB", "FL"):
        evs += _livro(i, "analise externa", PRAZO)
        evs.append(ev("livro.passagem", livro_id=i, de="analise externa", para="farol", em=AGORA, autorizado_por="regencia", motivo=antigo))
    evs += _veredito_do_chrome("FL")
    assert gravador.aplicar(evs).ok
    b = bancos["biblioteca"]
    assert S.bronze_sem_leitura_no_farol(b) == ["FB"]
    assert S.resolver_fila(b, diario, HOJE, ensaio=True)["bronze_ao_chrome"] == 1
    assert not list(ler(tmp_path / "eventos")), "o ensaio não move nada"
    S.resolver_fila(b, diario, HOJE)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    fase = _fases(b)
    assert fase["FB"] == "analise externa", "o bronze sem a leitura do Chrome sai do Farol e volta ao Chrome"
    assert fase["FL"] == "farol", "o bronze que o Chrome leu fica no Farol"
    S.resolver_fila(b, diario, HOJE)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _fases(b)["FB"] == "analise externa", "sem laço: o bronze não volta ao Farol sem o Chrome"


def test_o_veredito_que_arquiva_nao_libera_o_bronze_e_a_passagem_nao_move_de_novo(gravador, bancos, diario, tmp_path):
    """22/12/2026: o veredito do Chrome que arquiva não é a leitura que libera o bronze; e o livro que esta mesma passagem
    já moveu (a importação dos vereditos roda antes do Comandante) não é movido de novo pela solução da fila."""
    evs = _livro("ARQ", "analise externa", PRAZO, fase_cert="verificacao externa")
    evs.append(ev("veredito.gravado", livro_id="ARQ", origem="chrome", decisao="arquivar", motivo="não é edital", como_encontrou="busca", em=AGORA))
    antigo = "solução da fila (R65): estrela de bronze, informação parcial depois dos meios do sistema — ao Farol"
    evs += _livro("FAR", "analise externa", PRAZO)
    evs.append(ev("livro.passagem", livro_id="FAR", de="analise externa", para="farol", em=AGORA, autorizado_por="regencia", motivo=antigo))
    assert gravador.aplicar(evs).ok
    b = bancos["biblioteca"]
    assert {x["id"]: x["solucao"] for x in S.avaliar(b, HOJE)}["ARQ"] == "chrome", "o arquivado pelo Chrome não vai ao Farol"
    diario.emitir("veredito.gravado", "chrome", {"livro_id": "FAR", "origem": "chrome", "decisao": "arquivar", "motivo": "não é edital",
                                                 "como_encontrou": "busca", "em": AGORA})
    diario.emitir("livro.passagem", "chrome", {"livro_id": "FAR", "de": "farol", "para": "arquivo", "em": AGORA, "autorizado_por": "regencia"})
    res = S.resolver_fila(b, diario, HOJE)
    assert res["bronze_ao_chrome"] == 0, "o livro que a importação desta passagem arquivou não volta ao Chrome"
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _fases(b)["FAR"] == "arquivo" and _fases(b)["ARQ"] == "analise externa"


def test_o_bronze_antigo_do_farol_sem_leitura_tambem_volta(gravador, bancos, diario, tmp_path):
    """22/12/2026 (auditoria): 82 bronzes entraram no Farol antes da R65, com outro motivo, e a volta ao Chrome não os via."""
    velho = "estrela de ouro com prazo em aberto: ao Farol (a segunda metade do sistema)"
    evs = []
    for i, estrela in (("VB", "bronze"), ("VL", "bronze"), ("VP", "prata"), ("captacao-902", "bronze")):
        evs += _livro(i, "analise externa", PRAZO)
        evs.append(ev("selo.calculado", id=i, estrela=estrela, atualizado_em=AGORA))
        evs.append(ev("livro.passagem", livro_id=i, de="analise externa", para="farol", em=AGORA, autorizado_por="regencia", motivo=velho))
    evs += _veredito_do_chrome("VL")
    assert gravador.aplicar(evs).ok
    b = bancos["biblioteca"]
    assert S.bronze_sem_leitura_no_farol(b) == ["VB"], "só o bronze que ninguém leu; o lido, a prata e o catálogo ficam"
    for _ in range(2):
        S.resolver_fila(b, diario, HOJE)
        assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    fase = _fases(b)
    assert fase["VB"] == "analise externa" and {fase["VL"], fase["VP"]} == {"farol"}
