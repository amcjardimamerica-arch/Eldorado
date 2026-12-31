"""Validação das 5h de 31/12/2026: as correções do dia, cada uma com o caso real que a motivou."""


def test_a_empresa_procurada_so_e_financiadora_se_a_pagina_a_nomeia():
    """O Espião gravava como financiador a empresa que procurava, mesmo quando a página era de outra entidade."""
    from eldorado.motores.pilotos.espiao import pagina_nomeia as n
    erradas = [("Mare Cimento", "Redes da Maré :: Projetos", "https://www.redesdamare.org.br/br/projetos", "A Redes da Maré atua no conjunto da Maré. Maré, Maré."),
               ("Ceará Diesel", "Casa do Zezinho – Educação no Capão Redondo", "https://casadozezinho.org.br/", "projetos no Ceará e em São Paulo"),
               ("RIOS COMERCIO IMPORTACAO E EXPORTACAO", "Prémios Forbes 2026", "https://forbesprs.com/evento", "a limpeza dos rios e mais rios e rios"),
               ("Cometa Moto Center", "COMETA FRUTIFICAR", "https://cev.fgv.br/programas/cometa-frutificar", "O Supermercado Cometa"),
               ("Instituto Porto (Porto Seguro)", "Instituto Portonave", "https://institutoportonave.org.br/", "O Instituto Portonave em Navegantes"),
               ("ANDALI OPERACOES INDUSTRIAIS", "Fundação Hilti e projetos sociais", "https://www.hilti.pt/x", "A Fundação Hilti")]
    for empresa, titulo, url, texto in erradas:
        assert not n(empresa, titulo, url, texto), empresa
    certas = [("Instituto Heineken", "Instituto Heineken abre inscrições", "https://businessmoment.com.br/x", ""),
              ("DOHLER S.A COM. E INDÚSTRIA", "Döhler conquista reconhecimento", "https://scc10.com.br/x", ""),
              ("CARUANA S/A SOCIEDADE DE CREDITO", "Balanço | RendaFixa", "https://rendafixa.finance/x", "A Caruana. Caruana lucra. A CARUANA doa."),
              ("Banco do Brasil", "Edital de patrocínio", "https://www.bb.com.br/x", "O Banco do Brasil abriu a seleção"),
              ("Usina Santa Helena de Açúcar", "Edital", "https://x.com.br", "a Usina Santa Helena de Açucar lança edital"),
              ("Itaú", "Edital Itaú Social", "https://x.com.br", "")]
    for empresa, titulo, url, texto in certas:
        assert n(empresa, titulo, url, texto), empresa


def test_um_pico_da_maquina_nao_adia_a_fila_inteira_dos_motores():
    """Um pico de segundos adiava todos os motores da vez, e o alarme trazia a carga lida depois do pico."""
    from eldorado.base.cerebro.governador import Governador, Leitura
    from eldorado.base.cerebro.regencia import Regencia
    from eldorado.base.fluxo.agenda import Agenda

    class Diario:
        def emitir(self, *a, **k):
            pass

    class Motor:
        def buscar(self, plano):
            return []

    class Registro:
        def obter(self, m):
            return Motor()

        def ids(self):
            return {"a", "b", "c"}
    plano = {"passagem": "p", "motores": [{"modulo": m, "janela_inicio": "", "janela_fim": "", "motivo": "x"} for m in "abc"]}

    def regencia(cargas, espera):
        fila = list(cargas)
        r = Regencia(Agenda([]), Governador(lambda: Leitura(fila.pop(0) if len(fila) > 1 else fila[0], 0.3, 0.3)), Registro(), Diario())
        r.espera_folga_s = espera
        return r
    r = regencia([0.99, 0.10], 0.02)                            # o pico passa durante a espera: ninguém é adiado
    assert r.acionar(plano)[1] == []
    r = regencia([0.99, 0.99, 0.99, 0.10], 0)                   # sem espera (e a máquina cheia nas três leituras): adia
    assert r.acionar(plano)[1] == ["a", "b", "c"]
    assert "99%" in r.motivos_adiados["c"]                      # o motivo é o da hora do adiamento


def test_o_ruido_novo_do_dia_nao_vira_livro_e_o_edital_parecido_passa():
    """Entre os 83 livros de 30 e 31/12 havia estágio, contratação de analista, concurso de provas, balanço e podcast."""
    from eldorado.base.missao.regras_portao import nao_e_oportunidade as v
    for t in ("ESTÁGIO | Anglo American com inscrições abertas para Programa 2026", "TdR - Analista Administrativo de Projetos.docx - Conexsus",
              "CONSELHO FEDERAL DE PSICOLOGIA - CFP XIV CONCURSO DE PROVAS E ...", "Podcast PavoniCast: A História da Fundação Balbina",
              "CARUANA S.A. - SOCIEDADE DE CRÉDITO, FINANCIAMENTO: balanço | RendaFixa.finance",
              "DECLARAÇÃO DE INEXISTÊNCIA DE ORGANIZAÇÕES DA SOCIEDADE CIVIL APTAS À COMPOSIÇÃO DO CACS-FUNDEB"):
        assert "não é edital" in str(v({"titulo": t, "url": ""})), t
    for t in ("Edital de apoio a podcasts de cultura popular 2027", "Chamada pública: projetos de estágio social para jovens em OSCs",
              "Edital de chamamento público: seleção de OSC para balanço social do território", "TdR — chamada de projetos para associações"):
        assert v({"titulo": t, "url": ""}) is None, t


def test_o_edital_do_pncp_nao_sai_como_pagina_institucional_e_o_menu_continua_fora():
    """O credenciamento de Trindade para acolher idosos, aberto até 07/08/2027, saiu como «página institucional»."""
    from eldorado.base.missao.regras_portao import nao_e_oportunidade as v
    titulo = ("MUNICIPIO DE TRINDADE — CREDENCIAMENTO DE INSTITUIÇÕES DE ASSISTÊNCIA SOCIAL PARA ACOLHIMENTO INSTITUCIONAL DE IDOSOS (ILPI) E, "
              "EXCEPCIONALMENTE, PESSOAS COM DEFICIÊNCIA")
    for u in ("https://pncp.gov.br/app/editais/01217538000115/2026/115", "https://pncp.gov.br/api/consulta/v1/orgaos/01217538000115/compras/2026/115"):
        assert v({"titulo": titulo, "url": u}) is None, u
    for u in ("https://pncp.gov.br/app/editais?q=osc", "https://www.gov.br/pncp/pt-br/pncp", "https://pncp.gov.br/app/atas",
              "https://www.gov.br/saude/pt-br/composicao/saes"):
        assert "página institucional" in str(v({"titulo": "Portal", "url": u})), u
