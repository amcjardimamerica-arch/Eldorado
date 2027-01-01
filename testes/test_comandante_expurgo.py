"""A regra do expurgo (titular, 26/10/2026): o livro público sem selo, sem estrela e sem prazo aberto é excluído; o
município de outro estado fora das capitais também; os de mesmo código e nome se unem; as empresas ficam todas; o
recém-criado tem 3 dias; o Farol nunca é tocado."""

from datetime import datetime, timedelta, timezone

from eldorado.base.comandante.biblioteca import expurgar
from eldorado.base.nucleo.eventos import Diario, ler


def _l(b, i, titulo, orgao, link, selo="sem", estrela="sem", prazo="sem prazo", dias=10, fase="preparacao", uf="BR"):
    c = (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat()
    b.execute(
        "INSERT INTO livro(id, missao, chave, titulo, orgao, uf, link_oficial, estrela, selo_livro, informacoes_validadas, situacao, criado_em, "
        "atualizado_em) VALUES (?, 'oportunidades', ?, ?, ?, ?, ?, ?, ?, 0, 'em trabalho', ?, ?)",
        (i, i, titulo, orgao, uf, link, estrela, selo, c, c),
    )
    b.execute("INSERT INTO passaporte(livro_id, fase, entrou_em) VALUES (?, ?, ?)", (i, fase, c))
    # 31/12/2026: a última validação é anterior às certidões do cenário (que têm data fixa); contada do dia de hoje, em dez dias elas pareceriam velhas
    b.execute("INSERT INTO livro_dados(livro_id, validacao, validado_em, situacao_prazo) VALUES (?, 'aprovado', ?, ?)", (i, min(c, "2026-10-01"), prazo))


def test_a_regra_do_expurgo(bancos, gravador, tmp_path):
    b = bancos["biblioteca"]
    _l(b, "P", "Edital de Cultura do Ministério", "Ministério da Cultura", "https://www.gov.br/cultura/e")  # público sem dados: sai
    _l(b, "E", "Programa Social da Empresa Alfa", "Instituto Empresa Alfa", "https://institutoalfa.org.br/p")  # empresa: fica
    _l(b, "A", "Chamada da Secretaria de Cultura", "Secretaria de Cultura", "https://www.gov.br/x", prazo="aberta")  # aberta: fica
    _l(b, "B", "Edital do Fundo Estadual", "Secretaria Estadual", "https://www.go.gov.br/b", selo="bronze")  # com selo: fica
    _l(b, "N", "Edital Novo da Secretaria", "Secretaria", "https://www.gov.br/n", dias=1)  # recém-criado: fica
    _l(b, "F", "Edital no Farol", "Ministério", "https://www.gov.br/f", fase="farol")  # Farol: fica
    _l(
        b,
        "M",
        "Prefeitura Municipal de Campinas/SP — Chamamento cultural",
        "Prefeitura de Campinas",
        "https://campinas.sp.gov.br/x",
        uf="SP",
        selo="bronze",
    )
    _l(b, "MP", "Itajaí em Traços: concurso cultural livre", "Associação Cultural Itajaí", "https://itajaiemtracos.org.br/x", uf="SC", selo="bronze")
    _l(b, "U1", "Chamada Pública CNPq nº 29/2026 Inteligência Artificial", "CNPq", "https://www.gov.br/cnpq/a", selo="bronze")
    _l(b, "U2", "Chamada Pública CNPq nº 29/2026 Inteligência Artificial", "CNPq", "https://www.gov.br/cnpq/b")
    b.commit()
    r = expurgar(b, Diario(tmp_path / "ev", "c"))
    assert gravador.aplicar(list(ler(tmp_path / "ev"))).ok
    situ = dict(b.execute("SELECT id, situacao FROM livro").fetchall())
    assert situ["P"] == "excluido" and situ["M"] == "excluido"
    assert all(situ[i] != "excluido" for i in ("E", "A", "B", "N", "F", "U1", "MP"))  # a privada de outra cidade fica
    assert situ["U2"] == "unido" and r["unidos"] == 1  # fica o de melhor selo (U1)


def test_o_livro_ja_lido_no_edital_fica_guardado(bancos, gravador, tmp_path):
    """R119 (titular, 31/12/2026: «Guardar os lidos»): a regra do expurgo poupa o livro que o Claude leu no edital oficial e
    reconheceu como oportunidade. Sem a leitura, com a leitura que descartou ou de outro município, a regra segue igual."""
    b = bancos["biblioteca"]
    for i in ("LA", "LE", "SEM", "DES", "MUN"):
        _l(b, i, f"Edital {i} do Ministério", "Ministério da Cultura", f"https://www.gov.br/cultura/{i}", fase="arquivo", prazo="encerrada")
    b.execute("UPDATE livro SET titulo = 'Prefeitura Municipal de Campinas/SP — Chamamento cultural', orgao = 'Prefeitura de Campinas', uf = 'SP', "
              "link_oficial = 'https://campinas.sp.gov.br/x' WHERE id = 'MUN'")
    for i, dec in (("LA", "arquivar"), ("LE", "encerrada"), ("DES", "descartar"), ("MUN", "encerrada")):
        b.execute("INSERT INTO veredito(livro_id, decisao, motivo, origem, em) VALUES (?, ?, 'lido no edital', 'chrome', '2026-12-31T18:00:00+00:00')", (i, dec))
    b.commit()
    expurgar(b, Diario(tmp_path / "ev", "c"))
    assert gravador.aplicar(list(ler(tmp_path / "ev"))).ok
    situ = dict(b.execute("SELECT id, situacao FROM livro").fetchall())
    assert situ["LA"] != "excluido" and situ["LE"] != "excluido"
    assert situ["SEM"] == situ["DES"] == situ["MUN"] == "excluido"


def test_a_regra_territorial_no_portao_vale_so_para_as_publicas():
    from eldorado.base.missao.portao import motivo

    publica = {
        "titulo": "Prefeitura Municipal de Campinas/SP — Chamamento de projetos culturais",
        "orgao": "Prefeitura de Campinas",
        "url": "https://campinas.sp.gov.br/x",
        "uf": "SP",
    }
    privada = {
        "titulo": "Concurso cultural da Associação Cultural de Campinas/SP",
        "orgao": "Associação Cultural de Campinas",
        "url": "https://acultural.org.br/x",
        "uf": "SP",
        "nivel": "municipal",
    }
    assert "município de outro estado" in (motivo(publica) or "")
    assert "município de outro estado" not in (motivo(privada) or "")


def test_a_clausula_de_quem_pode_participar_decide_o_territorio():
    """27/10/2026 (titular, o caso de Mauriti/CE): a cláusula do edital ('resida no Município de Mauriti/CE') é prova do
    município, tão forte quanto o título; a descrição solta do território não vale (os editais nacionais que citam cidades)."""
    from eldorado.base.cartorio.auditoria import restricao_de_participacao as r
    from eldorado.base.cartorio.auditoria import territorio

    c = {
        "Requisitos": {
            "valor": "Pode se inscrever no Edital qualquer agente cultural que resida no Município de Mauriti/CE há pelo menos 02 (dois) anos"
        }
    }
    livro = {
        "titulo": "EDITAL DE CHAMAMENTO PÚBLICO Nº 03/2026 - MOSTRA CULTURAL MAURITI DE ARTES E CULTURAS",
        "uf": "BR",
        "link_oficial": "https://mapacultural.secult.ce.gov.br/files/opportunity/8448/edital-mostra-cultural-mauriti-2.pdf",
    }
    assert territorio(livro, c) == ("municipal_fora_go", "Mauriti")
    assert r({"Objeto": {"valor": "apoiar projetos dos agentes culturais do Município de Mauriti, Estado do Ceará"}}) == ("Mauriti", "CE")
    assert r({"Requisitos": {"valor": "organizações da sociedade civil com sede no Município de Goiânia há 1 ano"}}) == ("Goiânia", "GO")
    assert r({"Requisitos": {"valor": "organizações de todo o Brasil, inclusive de Goiânia e Anápolis"}}) is None
    from pathlib import Path

    src = Path("eldorado/base/comandante/biblioteca.py").read_text(encoding="utf-8")
    assert 'x["fase"] == "farol" and x["abrangencia"] != "municipal_fora_go"' in src  # a regra territorial vale no Farol
    assert "QUEM_PODE" in src  # a cláusula é dado obrigatório


def test_a_certidao_do_edital_vence_e_o_territorio_em_branco_sem_indicacao():
    """27/10/2026 (titular): cada oportunidade é certificada no edital (o anúncio ou o site só sem edital); o território pelas
    regras de participação; com edital e sem indicação territorial, em branco (nunca 'nacional' por suposição)."""
    from eldorado.base.cartorio.auditoria import territorio
    from eldorado.base.missao.itens import melhor

    do_site = {"item": "Valor", "valor": "R$ 10.000", "trecho": "x", "pagina": 1, "id": 9, "_edital": False}
    do_edital = {"item": "Valor", "valor": "R$ 65.000,00", "trecho": "y", "pagina": 2, "id": 1, "_edital": True}
    assert melhor([do_site, do_edital])["Valor"]["valor"] == "R$ 65.000,00"  # o edital vence o site
    livro = {"titulo": "Prefeitura de Campinas/SP — Chamamento de projetos culturais", "uf": "SP", "link_oficial": "https://campinas.sp.gov.br/x"}
    sem_indicacao = {"Requisitos": {"valor": "Podem participar pessoas físicas maiores de 18 anos", "_edital": True}}
    assert territorio(livro, sem_indicacao) == (None, None)  # com edital, sem indicação: em branco
    nacional = {"Requisitos": {"valor": "Podem participar organizações de todo o território nacional", "_edital": True}}
    assert territorio(livro, nacional) == ("nacional", None)
    estadual = {"Requisitos": {"valor": "Podem participar agentes culturais residentes no Estado de Goiás", "_edital": True}}
    assert territorio(livro, estadual) == ("estadual_go", None)
    assert territorio(livro, {})[0] == "municipal_fora_go"  # sem edital: o título e o site
