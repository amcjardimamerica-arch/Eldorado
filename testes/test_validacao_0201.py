"""Validação de 02/01/2027: a página da regional do Paraná não comprova o edital de Goiás, e a trava que só falha com a máquina cheia não acende
o alarme de regra quebrada."""
from __future__ import annotations

import json
from types import SimpleNamespace as N

from eldorado.base.nucleo import portao_regras as P
from eldorado.motores.pilotos.interceptador import Interceptador, Livro, de_outra_regional

GO = "https://www.prt18.mpt.mp.br/servicos/editais-de-destinacao-de-recursos-bens?task=baixa&format=raw&arq=x"


def test_a_regional_de_outro_estado_nao_comprova_o_edital_de_goias():
    for outra in ("https://prt9.mpt.mp.br/servicos/editais", "https://www.prt2.mpt.mp.br/servicos/editais"):
        assert de_outra_regional(GO, outra), outra
    assert de_outra_regional("https://www.trt18.jus.br/a", "https://trt3.jus.br/a")
    # a mesma regional, o órgão nacional, o site de outro órgão e o servidor de arquivos do mesmo site seguem valendo
    for mesma in ("https://prt18.mpt.mp.br/x", "https://mpt.mp.br/x", "https://destinacoes.mpt.mp.br/", "https://www.trt18.jus.br/x", "", None):
        assert not de_outra_regional(GO, mesma), mesma
    assert not de_outra_regional(None, GO) and not de_outra_regional("https://www2.camara.leg.br/a", "https://www.camara.leg.br/a")


def test_a_verificacao_previa_nao_le_a_pagina_da_outra_regional():
    class Voo(Interceptador):
        def __init__(self):
            self.ia = self.ponte = None
            self.metabusca = lambda termo: ["https://prt9.mpt.mp.br/servicos/editais", "https://www.prt18.mpt.mp.br/servicos/editais", "https://mpt.mp.br/editais"]
            self.escada = N(buscar=lambda u: 1 / 0)

        def _mapa_oficial(self, lv):
            return []

        def _ler(self, url, profunda=False, escada=None):
            return None

    lv = Livro(id="L-1", titulo="Edital de destinação de recursos ou bens nº 009591.2026 — 000601.2023.18.003-6",
               orgao="Ministério Público do Trabalho em Goiás (PRT 18ª Região)", link_divulgacao=GO, link_oficial=None, estrela="sem", fim=None,
               certidoes={}, tentadas=set())
    lidos = Voo()._a12(lv)
    assert "https://www.prt18.mpt.mp.br/servicos/editais" in lidos and "https://mpt.mp.br/editais" in lidos
    assert not any("prt9" in u for u in lidos)


def _sistema(tmp_path, codigo: str):
    (tmp_path / "config").mkdir()
    (tmp_path / "testes").mkdir()
    (tmp_path / "testes/test_a.py").write_text(codigo, encoding="utf-8")
    regras = [{"id": "R24", "regra": "x", "travas": ["testes/test_a.py::test_do_relogio"]}, {"id": "R01", "regra": "y", "travas": ["testes/test_a.py::test_firme"]}]
    (tmp_path / "config/regras_titular.json").write_text(json.dumps({"regras": regras}), encoding="utf-8")
    return tmp_path


def test_a_trava_que_so_falha_com_a_maquina_cheia_e_conferida_de_novo(tmp_path):
    """Em 02/01, às 1h20, a trava da R24 (0,95 s no relógio) levou 0,98 s e deixou a Sala com o alarme de regra quebrada a madrugada toda."""
    raiz = _sistema(tmp_path, """
from pathlib import Path
def test_do_relogio():
    marca = Path("ja_rodou")
    primeira = not marca.exists()
    marca.write_text("1")
    assert not primeira
def test_firme(): pass
""")
    r = P.conferir(raiz, partes=1, limite_s=90)
    assert r["quebradas"] == [] and r["nao_conferidas"] == [] and r["instaveis"] == ["testes/test_a.py::test_do_relogio"]
    assert P.aviso(r) is None


def test_a_regra_quebrada_de_verdade_continua_quebrada(tmp_path):
    raiz = _sistema(tmp_path, "def test_do_relogio(): assert False\ndef test_firme(): pass\n")
    r = P.conferir(raiz, partes=1, limite_s=90)
    assert [q["regras"] for q in r["quebradas"]] == [["R24"]] and r["instaveis"] == [] and P.aviso(r)[0] == "alta"


def _na_entrada(titulo: str, url: str) -> str | None:
    """O achado novo (sem livro), como a Pertinência o entrega ao portão: o endereço vem em link_divulgacao."""
    from eldorado.base.missao import portao
    return portao.motivo({"titulo": titulo, "link_divulgacao": url, "endereco": url}) or portao.motivo_na_entrada({"titulo": titulo,
                                                                                                           "link_divulgacao": url, "endereco": url})


def _no_sistema(titulo: str, url: str) -> str | None:
    """O livro que já está no sistema, como a auditoria o confere a cada passagem (portao.motivo com o link do livro)."""
    from eldorado.base.missao import portao
    return portao.motivo({"titulo": titulo, "url": url})


def test_a_vaga_do_site_de_concurso_nao_vira_oportunidade():
    """«Técnico em Secretariado em Corumbá de Goiás», do SOS Concursos, chegou ao Farol em estrela de prata em 01/01, com o prazo de outro concurso."""
    vagas = (("Técnico em Secretariado em Corumbá de Goiás, GO", "https://sosconcursos.com.br/goias/corumba-de-goias/tecnico-em-secretariado/"),
             ("Edital de abertura", "https://portal.editais.legalleconcursos.com.br/edital/ver/2573"),
             ("Inscrições abertas para a Prefeitura", "https://www.aprovaconcursos.com.br/noticias/inscricoes-prefeitura-curitiba-pr-2026/"))
    for t, u in vagas:
        assert "banca de concurso" in str(_na_entrada(t, u)), u
        # 02/01/2027 (titular: nada sai do Eldorado sem ele pedir): o livro que já está no sistema não é tirado pela regra nova
        assert "banca de concurso" not in str(_no_sistema(t, u)), u
    # os sites de nome parecido que já trouxeram edital de verdade seguem entrando
    for t, u in (("Coca-Cola vai financiar projetos com até R$ 300 mil", "https://editalconcursosbrasil.com.br/noticias/coca-cola-vai-financiar-projetos/"),
                 ("Fundação Banco do Brasil - Edital nº 2026/006", "https://buscaconcurso.com.br/concursos/aviso-de-selecao-publica-n-2026-006-5759"),
                 ("Prêmio dá US$ 225 mil a OSCs lideradas por jovens", "https://vagas.terceirosetor.net/premio")):
        assert "banca de concurso" not in str(_na_entrada(t, u)), u


def test_o_menu_do_transferegov_nao_vira_livro_e_o_programa_continua():
    """13 livros de 02/01/2027 eram itens do menu: «Consulta», «Programa», «Sub-rogação», «Alteração de Vigência», «Termo de Uso»."""
    fundos, cadastro = "https://fundos.transferegov.sistema.gov.br/transferencia", "https://cadastro.transferegov.sistema.gov.br/ep-atos-prep-web"
    for t, u in (("Consulta", f"{fundos}/programa/consulta"), ("Gestão Ágil BB", f"{fundos}/programa-agil"), ("Transferências Fundo a Fundo", f"{fundos}/"),
                 ("Programa", f"{cadastro}/atos-prep/programa"), ("Termo de UsoTermo de Uso", f"{cadastro}/termo"), ("Transferegov.br", f"{cadastro}/")):
        assert "menu do portal" in str(_na_entrada(t, u)), u
        assert "menu do portal" not in str(_no_sistema(t, u)), u          # os 13 já na fila esperam a decisão do titular
    for t, u in (("Negócio em Movimento (programa 69000)", "https://discricionarias.transferegov.sistema.gov.br/voluntarias/programa/69000"),
                 ("Programa de apoio a OSC", f"{fundos}/programa/123/detalhe"), ("Edital de chamamento público", f"{cadastro}/atos-prep/programa/consulta?id=45")):
        assert "menu do portal" not in str(_na_entrada(t, u)), u


def test_a_informacao_pedida_para_um_livro_nao_passa_pela_barreira_nova():
    from eldorado.base.missao import portao
    assert portao.motivo_na_entrada({"titulo": "Consulta", "livro_id": "L-1",
                                     "link_divulgacao": "https://fundos.transferegov.sistema.gov.br/transferencia/programa/consulta"}) is None


def test_o_ato_do_diario_nao_recebe_a_edicao_de_outro_estado():
    """O credenciamento de São Simão (GO) recebeu o município de Caicó e o prazo de 21 a 23/12/2026 de um diário de 1.222 páginas de outro estado,
    e saiu como «município de outro estado»."""
    class Voo(Interceptador):
        def __init__(self):
            self.ia = self.ponte = None
            self.metabusca = lambda termo: ["https://www-storage.voxtecnologia.com.br/?m=sigpub.publicacao&f=764&i=outro.pdf", "https://www.goiania.go.gov.br/edital.pdf"]

    livro = lambda base: Livro(id="L-1", titulo="AVISO DE CREDENCIAMENTO 001/2026 DO FUNDO", orgao=None, link_divulgacao=base, link_oficial=None,  # noqa: E731
                               estrela="sem", fim=None, certidoes={}, tentadas=set())
    assert Voo()._a10(livro("https://www-storage.voxtecnologia.com.br/?m=sigpub.publicacao&f=3392&i=publicado_114694.pdf#ato-309")) == []
    # o site da própria prefeitura continua sendo procurado
    assert Voo()._a10(livro("https://www.goiania.go.gov.br/diario/do.pdf#ato-12")) == ["https://www.goiania.go.gov.br/edital.pdf"]


def test_a_contestacao_da_titular_nao_e_reaberta_pela_regua(gravador, bancos, tmp_path, monkeypatch):
    """A primeira passagem depois do reparo reabriu o prazo alheio de Posse («19 de dezembro de 2026»), de Porangatu e de Goiatuba (a mesma
    conferência que devolve o prazo contestado por uma régua errada) e os arquivou de novo. A contestação da titular fica."""
    from datetime import date, timedelta

    from conftest import ev
    from test_edicao_nova_2512 import Linha
    from test_linha_cartorio import VALORES, livro
    from test_selo_ao_encerrar_2512 import DEPOIS

    from eldorado.base.cartorio import auditoria
    from eldorado.base.nucleo.correcoes import identidade_da_certidao

    item, fim = "Prazo de inscrição", f"{date.today() + timedelta(days=60):%d/%m/%Y}"
    linha = Linha(gravador, bancos, tmp_path)
    linha.gravar([e for e in livro("P", "preparacao", itens=tuple(VALORES)) if e.dados.get("item") != item])
    linha.gravar([ev("certidao.gravada", livro_id="P", item=item, valor=f"até {fim}", trecho=f"As inscrições vão até {fim}.", pagina=1,
                     fase="certificacao", situacao="contestado", em=DEPOIS)])
    cid = linha.b.execute("SELECT id FROM certidao WHERE item = ?", (item,)).fetchone()[0]
    assert auditoria.a_reabrir(linha.b).get("P") == {cid}                            # a que a régua contestou volta
    monkeypatch.setattr(auditoria, "CONTESTADAS_PELA_TITULAR", frozenset({identidade_da_certidao(linha.b, cid)["prova"]}))
    assert "P" not in auditoria.a_reabrir(linha.b)                                    # a que a titular contestou fica


def test_a_lista_da_titular_e_a_do_reparo_dos_seis_avisos():
    import json
    from pathlib import Path

    from eldorado.base.cartorio.auditoria import CONTESTADAS_PELA_TITULAR
    reparo = Path(__file__).parent.parent / "eventos/2027/01/02/titular-avisos-0201.jsonl"
    provas = {json.loads(x)["dados"]["prova"] for x in reparo.read_text(encoding="utf-8").splitlines() if '"certidao.contestada"' in x}
    assert provas and provas <= CONTESTADAS_PELA_TITULAR
