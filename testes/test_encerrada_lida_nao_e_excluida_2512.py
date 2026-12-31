"""25/12/2026 (validação diária): a regra do título excluiu, em 24/12, 3 livros que o Claude no Chrome leu no edital e deu por
«encerrada». A oportunidade real encerrada fica no arquivo (a base da previsão); do Chrome, só «descartar» tira o livro."""
from datetime import date

from conftest import AGORA, ev, livro

from eldorado.base.cartorio import auditoria
from eldorado.base.missao.regras_portao import nao_e_oportunidade as motivo

HOJE = date(2026, 12, 25)
RESULTADO = "Natal do Bem 2026 seleciona 58 projetos culturais para programação em Goiânia"


def _validacao(gravador, bancos, decisoes):
    evs = [livro(titulo=RESULTADO, uf="GO", link_oficial="https://goias.gov.br/edital.pdf")]
    evs += [ev("veredito.gravado", livro_id="L1", origem="chrome", decisao=d, em=AGORA) for d in decisoes]
    assert gravador.aplicar(evs).ok
    return next(iter(auditoria.auditar(bancos["biblioteca"], HOJE, {"L1"}))).validacao


def test_a_encerrada_lida_no_edital_nao_e_excluida_pelo_titulo(gravador, bancos):
    assert _validacao(gravador, bancos, ["encerrada"]) != "expurgado"


def test_sem_leitura_do_chrome_a_regra_do_titulo_continua_valendo(gravador, bancos):
    assert _validacao(gravador, bancos, []) == "expurgado"


def test_vale_o_ultimo_veredito_e_o_descarte_continua_tirando(gravador, bancos):
    assert _validacao(gravador, bancos, ["encerrada", "descartar"]) == "expurgado"


def test_o_edital_que_seleciona_projetos_e_a_chamada():
    assert motivo({"titulo": "Edital estadual da Secult Goiás (Ocupa Goiás 2027) que seleciona 7 projetos de ocupação", "url": ""}) is None
    assert motivo({"titulo": RESULTADO, "url": ""})
