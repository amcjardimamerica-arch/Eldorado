"""21/12/2026: o aprendizado dos 17 livros que chegaram de madrugada e foram verificados no Claude no Chrome (9 encerrados,
8 descartados). Casos reais: o ruído é barrado e o que o Chrome validou continua passando."""
from eldorado.base.cartorio import origem as O
from eldorado.base.missao import regras_portao as P
from eldorado.motores.pilotos import espiao as E


def test_espiao_barra_noticia_portuguesa_etiqueta_e_webinario():
    for h in ("marketeer.sapo.pt", "sapo.pt", "recuperarportugal.gov.pt"):
        assert E.RUIDO_DOMINIO.search(h), h
    for c in ("/t/edital/", "/webinar/educacao", "/webinarios/2026"):
        assert E.RUIDO_CAMINHO.search(c), c


def test_espiao_mantem_o_que_o_chrome_validou():
    assert not E.RUIDO_DOMINIO.search("www.fundobrasil.org.br")
    assert not E.RUIDO_CAMINHO.search("/edital/geral-2027-fortalecendo-as-bases-da-democracia/")
    assert not E.RUIDO_CAMINHO.search("/regulamento")


def test_portao_barra_webinario_aniversario_e_orientacao_tecnica():
    for t in ("Educação Alimentar e Nutricional nas Américas | webinar", "Instituto Bancorbrás celebra 18 anos de trabalho",
              "ORIENTAÇÃO TÉCNICA N.º 20/2026", "Métodos de lucha contra la tortura. Descargue la publicación"):
        assert P.nao_e_oportunidade({"titulo": t, "url": "https://exemplo.org/x"}), t


def test_portao_mantem_os_validos():
    for t in ("Edital Geral 2027 do Fundo Brasil", "Chamada de Projetos de Pesquisa sobre Aferição Etária",
              "Programa Conexão Sanofi 2027"):
        assert P.nao_e_oportunidade({"titulo": t, "url": "https://exemplo.org/edital"}) is None, t


def test_divulgadores_novos_sao_indicio():
    for u in ("https://cps.proex.ufg.br/n/195816-anater-abre-chamada-publica",
              "https://www.geledes.org.br/enfrentando-o-racismo-a-partir-da-base"):
        assert O.eh_republicador(u), u
