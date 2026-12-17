"""17/12/2026 (R46, R37): o edital de fluxo contínuo validado pelo Chrome não volta ao Chrome.

O lote de 16/12 trouxe de volta 15 livros que já tinham veredito, entre eles Misereor e Rainforest Trust: o Chrome
certificou o prazo como "contínuo", a régua do Cartório contestava a certidão ("não tem data"), o livro ficava sem
prazo, saía do Farol e voltava à análise externa."""
from datetime import date

from eldorado.base.cartorio import auditoria as A

HOJE = date(2026, 12, 17)


def test_certidao_continua_do_chrome_nao_e_contestada():
    for valor in ("contínuo", "Contínuo para Viabilidade e Criação abaixo de US$ 250.000",
                  "contínuo (formulário permanente)", "pedidos a qualquer tempo, por e-mail",
                  "Concept notes are accepted anytime", "applications on a rolling basis"):
        assert A.conferir_certidao("Prazo de inscrição", valor) is None, valor


def test_fluxo_continuo_com_ciclos_sem_ano_fica_aberto():
    texto = ("Contínuo para Viabilidade e Criação abaixo de US$ 250.000; 1º de março, 1º de julho e 1º de outubro "
             "para US$ 250.000 ou mais")
    assert A.ler_prazo(texto, False, date(2026, 1, 1), HOJE)[0] == "aberta"
    assert A.ler_prazo("contínuo", False, None, HOJE) == ("aberta", None, None)


def test_janela_continua_com_ano_que_passou_continua_encerrada():
    assert A.ler_prazo("fluxo contínuo de 01/03/2026 a 30/06/2026", False, None, HOJE)[0] == "encerrada"
    assert A.ler_prazo("fluxo contínuo; inscrições encerradas", False, None, HOJE)[0] == "encerrada"


def test_palavras_parecidas_nao_viram_fluxo_continuo():
    assert not A.CONTINUO.search("formação continuada até 10 de maio")
    assert A.ler_prazo("até 10 de maio", False, None, HOJE)[0] == "sem prazo"
