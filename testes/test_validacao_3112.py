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
