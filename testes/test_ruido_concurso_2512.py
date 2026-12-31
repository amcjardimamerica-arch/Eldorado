"""25/12/2026 (validação diária): 12 dos 28 livros novos da fila do Chrome eram atos de concurso para servidor e juiz do TJ-GO."""
from eldorado.base.missao.regras_portao import nao_e_oportunidade as motivo

TJ = "https://www.tjgo.jus.br/files/concursos/"


def test_o_ato_de_concurso_do_tribunal_nao_vira_livro():
    for titulo, url in (("12 - Edital Preliminar PCD Indeferido TJGO", TJ + "servidoresserventuario/editaisPublicados/12.pdf"),
                        ("18 - Edital Definitivo PNE Indeferido TJGO", ""),
                        ("42 - Edital de reprocessamento das notas conforme decisão da Presidência", TJ + "juizsubstituto/concurso57/x.pdf"),
                        ("Prefeito Sandro Mabel anunciachamamentode 102 concursados da Educação", ""),
                        ("Concurso EAGS 2027: edital foi publicado! Saiba as informações!", ""),
                        ("Prefeito anuncia chamamento de 102 concursados da Educação", "")):
        if "anunciachamamentode" in titulo:       # o título colado pelo buscador não prova nada: fica para o Chrome
            assert motivo({"titulo": titulo, "url": url}) is None
        else:
            assert "concurso para servidor" in str(motivo({"titulo": titulo, "url": url})), titulo


def test_a_pasta_de_concurso_vale_tambem_no_endereco_da_divulgacao():
    assert motivo({"titulo": "Edital 14", "url": None, "link_divulgacao": TJ + "servidoresserventuario/14.pdf"})


def test_o_concurso_de_projetos_e_o_cultural_continuam_entrando():
    for titulo, url in (("Concurso de projetos para organizações da sociedade civil — Edital 03/2026", "https://www.exemplo.go.gov.br/concursos/projetos/3.pdf"),
                        ("Concurso Cultural de Quadrilhas Juninas 2027 — edital", "https://cultura.go.gov.br/concursos/cultural/edital.pdf"),
                        ("Edital de prestação pecuniária: cadastro de entidades sociais", "https://www.tjgo.jus.br/index.php/editais-publicados"),
                        ("Chamamento público de 10 organizações da sociedade civil", "https://goiania.go.gov.br/edital.pdf"),
                        ("Edital preliminar de fomento a projetos para pessoas com deficiência (PCD)", "https://goias.gov.br/edital.pdf")):
        assert motivo({"titulo": titulo, "url": url}) is None, titulo
