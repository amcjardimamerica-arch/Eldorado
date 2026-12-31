"""Os critérios de julgamento lidos do edital sem IA (titular, 24/12/2026: a chance de ganhar no Farol): a tabela só vale
quando se confere, e o que não se confere volta vazio. Os textos daqui são inventados, no jeito em que o PDF devolve as tabelas."""
import sqlite3
import sys
import types

from eldorado.base.farol import criterios as K

TABELA_100 = """8.2. As propostas serão avaliadas conforme os critérios abaixo:
Critério
Descrição
Pontuação
Máxima
A
Qualidade do projeto - Coerência entre
o objetivo, as metas e o cronograma
30
B
Experiência da associação: atividades já
realizadas no bairro
Grau pleno (25 pontos)
Grau parcial (10 pontos)
25
C
Alcance social e acessibilidade
25
D
Orçamento compatível com os preços do mercado
20
PONTUAÇÃO TOTAL
100
8.3. Serão desclassificadas as propostas com pontuação inferior a 60 (sessenta) pontos.
8.4. Em caso de empate, vence a maior nota no critério A."""


def _pares(r):
    return [(c["nome"], c["peso"]) for c in r["criterios"]]


def test_a_tabela_que_fecha_com_o_total_escrito():
    r = K.ler([(7, TABELA_100)])
    assert _pares(r) == [("Qualidade do projeto", 30), ("Experiência da associação", 25), ("Alcance social e acessibilidade", 25),
                         ("Orçamento compatível com os preços do mercado", 20)]
    assert r["total"] == 100 and r["corte"] == 60 and "pontuação inferior a 60" in r["corte_trecho"]
    assert all(c["pagina"] == 7 and len(c["trecho"]) <= 200 for c in r["criterios"])
    assert r["criterios"][0]["trecho"].startswith("A Qualidade do projeto - Coerência entre o objetivo")          # literal


def test_a_tabela_sem_rotulo_e_a_que_nao_fecha():
    linhas = ["Critérios de avaliação", "Pontuação máxima", "Clareza da proposta", "10", "Impacto na comunidade", "15", "Equipe", "5", "Total", "30"]
    assert _pares(K.ler([(1, "\n".join(linhas))])) == [("Clareza da proposta", 10), ("Impacto na comunidade", 15), ("Equipe", 5)]
    torta = [*linhas[:-1], "45"]                                  # a soma não bate com o total escrito: na dúvida, vazio
    r = K.ler([(1, "\n".join(torta))])
    assert r["criterios"] == [] and r["total"] is None


def test_o_peso_que_multiplica_a_nota():
    texto = "\n".join(["Os critérios para o julgamento das propostas são:", "Critérios de análise e julgamento", "Peso", "Nota",
                       "A", "Relevância do tema", "3", "0 a 10",
                       "B", "Metodologia de trabalho", "2", "0 a 10", "C", "Capacidade da equipe", "4", "0 a 10", "10.2 A nota final será a média ponderada."])
    r = K.ler([(3, texto)])
    assert _pares(r) == [("Relevância do tema", 3), ("Metodologia de trabalho", 2), ("Capacidade da equipe", 4)] and r["total"] is None


def test_os_blocos_que_so_juntos_fecham_em_cem():
    a = ["CRITÉRIOS DE JULGAMENTO", "PONTUAÇÃO", "1. Plano de trabalho", "40", "2. Metas e indicadores", "20", "Pontuação máxima total (A)", "60"]
    b = ["B - Capacidade da entidade", "PONTUAÇÃO", "1. Tempo de atuação", "25", "2. Equipe técnica", "15", "Pontuação máxima total (B)", "40"]
    r = K.ler([(1, "\n".join(a + b))])
    assert [c["peso"] for c in r["criterios"]] == [40, 20, 25, 15] and r["total"] == 100
    assert K.ler([(1, "\n".join(a))])["criterios"] == []           # um bloco só enganaria o peso de cada critério


def test_os_criterios_sem_peso():
    texto = """5.1. As propostas serão avaliadas pela comissão com base nos seguintes critérios:
a) coerência entre os objetivos, as atividades e o orçamento;
b) participação da comunidade na construção do projeto;
c) histórico de atuação no território.
5.2. O resultado sairá no site."""
    r = K.ler([(2, texto)])
    assert [c["nome"] for c in r["criterios"]] == ["coerência entre os objetivos, as atividades e o orçamento",
                                                   "participação da comunidade na construção do projeto", "histórico de atuação no território"]
    assert {c["peso"] for c in r["criterios"]} == {None} and r["total"] is None


def test_a_lei_que_fala_de_criterios_sem_listar():
    lei = """Art. 24. § 1º O edital do chamamento público especificará, no mínimo:
I - a programação orçamentária que autoriza e viabiliza a celebração da parceria;
III - o objeto da parceria;
IV - as datas, os prazos, as condições, o local e a forma de apresentação das propostas;
V - as datas e os critérios de seleção e julgamento das propostas, inclusive no que se refere à metodologia de
pontuação e ao peso atribuído a cada um dos critérios estabelecidos;
VI - o valor previsto para a realização do objeto;
VIII - as condições para interposição de recurso administrativo;"""
    assert K.ler([(1, lei)]) == {"criterios": [], "total": None, "corte": None, "corte_trecho": "", "vagas": None,
                                 "valor_projeto": {"min": None, "max": None, "trecho": ""}, "recurso_dias": None, "recurso_uteis": None, "recurso_trecho": ""}


def test_o_que_soma_cem_sem_ser_criterio():
    pagamento = """Os critérios de avaliação constam do anexo; a pontuação será publicada. O pagamento será feito assim:
a) 10% (dez por cento) a título de adiantamento;
b) 60% (sessenta por cento) na entrega do relatório parcial;
c) 30% (trinta por cento) na aprovação do relatório final."""
    assert K.ler([(1, pagamento)])["criterios"] == []
    desempate = ("Em caso de empate, serão usados os seguintes critérios de desempate:\na) maior tempo de existência;\n"
                 "b) maior nota no item 1;\nc) sorteio público.")
    assert K.ler([(1, desempate)])["criterios"] == []


def test_o_valor_por_projeto_nao_e_o_total_do_edital():
    r = K.ler([(1, "O valor total deste edital é de R$ 2.000.000,00 (dois milhões de reais). "
                   "O valor máximo por projeto é de R$ 50.000,00 (cinquenta mil reais).")])
    assert r["valor_projeto"]["max"] == 50000 and r["valor_projeto"]["min"] is None and "50.000,00" in r["valor_projeto"]["trecho"]
    faixa = K.ler([(1, "Cada proposta deverá ter valor entre R$ 20 mil e R$ 80 mil, conforme o plano de trabalho.")])["valor_projeto"]
    assert (faixa["min"], faixa["max"]) == (20000, 80000)
    assert K.ler([(1, "A dotação orçamentária é de R$ 900.000,00 (novecentos mil reais) para o exercício de 2027.")])["valor_projeto"]["max"] is None


def test_o_corte_e_as_vagas():
    assert K.ler([(1, "A nota mínima para aprovação será de 7,0 (sete) pontos.")])["corte"] == 7
    r = K.ler([(1, "Será eliminada a proposta com pontuação inferior a 50% (cinquenta por cento) da pontuação máxima.")])
    assert r["corte"] is None and "50%" in r["corte_trecho"]       # sem o total, a porcentagem não vira pontos
    assert K.ler([(1, "Serão desclassificadas as propostas com nota inferior a 5 (cinco) em qualquer critério.")])["corte"] is None
    assert K.ler([(1, "Serão selecionados até 12 (doze) projetos em todo o Estado.")])["vagas"] == 12
    assert K.ler([(1, "Categoria música: serão selecionados 5 projetos.\nCategoria dança: serão selecionados 8 projetos.")])["vagas"] is None


def test_o_prazo_do_recurso():
    r = K.ler([(9, "Do resultado preliminar caberá recurso administrativo, no prazo de 5 (cinco) dias úteis, contado da publicação.")])
    assert (r["recurso_dias"], r["recurso_uteis"]) == (5, True) and "5 (cinco) dias úteis" in r["recurso_trecho"]
    assert K.ler([(1, "O prazo para interposição de recurso será de até 10 (dez) dias corridos.")])["recurso_uteis"] is False
    assert K.ler([(1, "Interposto o recurso, a comissão analisará o pedido no prazo de 5 (cinco) dias úteis.")])["recurso_dias"] is None
    assert K.ler([(1, "Os recursos financeiros serão repassados no prazo de 30 (trinta) dias após a assinatura.")])["recurso_dias"] is None


def test_o_painel_fica_com_o_melhor_documento_do_livro(monkeypatch):
    bib = sqlite3.connect(":memory:")
    bib.executescript("CREATE TABLE certidao (livro_id TEXT, documento_id INTEGER); "
                      "CREATE TABLE pagina (documento_id INTEGER, numero INTEGER, texto_zstd BLOB);")
    bib.executemany("INSERT INTO certidao VALUES (?, ?)", [("L1", 1), ("L1", 2), ("L1", 2), ("L2", 3), ("L3", None)])
    bib.executemany("INSERT INTO pagina VALUES (?, ?, ?)", [(1, 1, "Caberá recurso no prazo de 3 (três) dias úteis contra o resultado.".encode()),
                                                            (2, 1, TABELA_100.encode()), (3, 1, "Notícia sem nada disso.".encode())])
    monkeypatch.setitem(sys.modules, "zstandard", None)
    assert K.dos_livros(bib, ["L1"]) == {}                          # sem o leitor de zstd, o painel segue sem a pontuação
    falso = types.SimpleNamespace(ZstdDecompressor=lambda: types.SimpleNamespace(decompress=lambda b: b))
    monkeypatch.setitem(sys.modules, "zstandard", falso)
    r = K.dos_livros(bib, ["L1", "L2", "L3"])
    assert list(r) == ["L1"] and r["L1"]["total"] == 100 and r["L1"]["corte"] == 60 and r["L1"]["recurso_dias"] == 3


def test_a_tabela_de_medidas_nao_vira_criterio_e_o_cabecalho_grudado_sai():
    from eldorado.base.farol.criterios import _so_criterio
    assert _so_criterio([{"nome": "Veículo blindado 2.100 3.200", "peso": None}, {"nome": "Utilitário 2.050 3.150", "peso": None}]) == []
    assert _so_criterio([{"nome": "Pergunta Pontos Elaboração de projetos", "peso": 5}])[0]["nome"] == "Elaboração de projetos"
