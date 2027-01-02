"""Item 7 do parecer dos motores (autorizado pela titular em 02/01/2027): o motor lê o texto da própria página do financiador, e não só os links.

Quando a página É o edital («inscrições abertas até 15 de março»), nenhum link dela leva a ele, e o motor passava reto. Agora ela vira achado se o
texto tiver a chamada, o público de entidades e o prazo aberto. A mesma página só volta quando a chamada ou o prazo mudar.
"""
from __future__ import annotations

import tomllib
from datetime import date
from pathlib import Path

import pytest
from servidor_local import criar_servidor

from eldorado.base.missao.oportunidades import MissaoOportunidades
from eldorado.base.nucleo.contratos import Plano
from eldorado.motores.canal import motor as M

CONFIG = Path(__file__).resolve().parents[1] / "eldorado/motores/canal/config"
OS_TRES = ("novo-fundacoes-institutos", "fundacoes-nacionais", "novo-internacional")
HOJE = date(2027, 1, 2)
MENU = '<nav><a href="/">Início</a><a href="/quem">Quem somos</a><a href="/chamada">Editais</a></nav>'
RODAPE = "<footer>Instituto Exemplo apoia organizações da sociedade civil. Inscrições até 30/06/2027.</footer>"


def pagina(corpo: str, titulo: str = "Instituto Exemplo", cabeca: str = "") -> str:
    return f'<html><head><meta charset="utf-8"><title>{titulo}</title>{cabeca}</head><body>{MENU}<main>{corpo}</main>{RODAPE}</body></html>'


SEMEAR = pagina("""<h1>Programa Semear 2027</h1><p>O instituto apoia projetos de organizações da sociedade civil sem fins lucrativos.</p>
<h2>Quem pode participar</h2><p>Associações com dois anos de atividade.</p>
<h2>Prazo de inscrição</h2><p>As inscrições estão abertas até <strong>15 de março de 2027</strong>.</p><p><a href="/formulario">Inscreva-se</a></p>""")
GRANT = pagina("""<h1>Community Grants 2027</h1><p>We support nonprofit organizations in Latin America.</p>
<h3>Application deadline</h3><p>March 31, 2027</p><p>Applications are open now.</p>""", "Example Foundation")
INSTITUCIONAL = pagina("""<h1>Investimento social</h1><p>Desde 2010 o instituto publica editais e recebe propostas de organizações da sociedade civil.</p>
<p>Acompanhe esta página para saber das próximas chamadas.</p>""")
VENCIDA = SEMEAR.replace("março de 2027", "março de 2026").replace("2027", "2026")
SEM_ENTIDADE = pagina("""<h1>Prêmio Jovem Cientista da Casa</h1><p>Estudantes de graduação podem concorrer. Inscrições abertas até 15/03/2027.</p>""")
SEM_CHAMADA = pagina("""<h1>Relatório de atividades</h1><p>Conheça as organizações da sociedade civil parceiras. Prazo da campanha de agasalhos: até 15/03/2027.</p>""")
CONTINUA = pagina("""<h1>Apoio a projetos comunitários</h1><p>Recebemos propostas de organizações da sociedade civil. Inscrições em fluxo contínuo.</p>""")
FECHADA = pagina("""<h1>Programa Semear</h1><p>As inscrições para organizações da sociedade civil estão encerradas no momento.</p>
<p>A próxima chamada recebe propostas até 30/09/2027.</p>""")
LISTA = pagina("""<h1>Editais</h1><h2>Edital Água Limpa</h2><p>Para associações. Inscrições até 10/02/2027.</p>
<h2>Edital Escola Viva</h2><p>Para organizações sociais. Inscrições até 20/03/2027.</p>""")
CONVITE = pagina("""<h1>Apoio anual a projetos</h1><p>Recebemos propostas apenas de organizações convidadas, até 15/03/2027.</p>""")
CURSO = pagina("""<h1>Curso de captação para ONGs</h1><p>Inscrições abertas até 15/03/2027.</p>""")
SEM_ANO = SEMEAR.replace("Semear 2027", "Semear").replace("março de 2027", "março")
CARTAO = pagina("""<h1>Editais abertos</h1><p>O instituto apoia organizações da sociedade civil.</p>
<div class="card"><h3><a href="/editais/agua-limpa">Edital Água Limpa 2027</a></h3><p>Inscrições abertas até 10/02/2027.</p></div>""")


def chamada(html: str, url: str = "https://exemplo.org.br/chamada"):
    from eldorado.motores.descoberta.texto_do_financiador import chamada_da_pagina
    return chamada_da_pagina(html.encode(), url, lambda t: M._prazo_vigente_no_texto(t))


@pytest.fixture(autouse=True)
def _o_dia(monkeypatch):
    monkeypatch.setattr(M, "hoje_local", lambda: HOJE)


@pytest.fixture
def site():
    rotas = {"/robots.txt": (200, b"User-agent: *\n", "text/plain")}
    srv, estado = criar_servidor(rotas)
    estado.rotas = rotas
    estado.base = f"http://127.0.0.1:{estado.porta}"
    yield estado
    srv.shutdown()


def montar(pasta, site, continuo=False, ligado=True, lexico='termos = ["re:edital|chamada"]\ntermos_em = "titulo"'):
    pasta.mkdir(exist_ok=True)
    (pasta / "m.toml").write_text(f'''
[motor]
id = "financiador-teste"
nome = "Financiadores (teste)"
categoria = "Portais"
finalidade = "conferir a leitura do texto da página"
uf = "BR"
[[fonte]]
nome = "Instituto Exemplo"
url = "{site.base}/chamada"
tipo = "pagina"
[acesso]
degraus = ["api", "leve"]
intervalo_s = 0
[leitura]
documentos = true
paginas_dos_achados = true
seguir_oficial = true
{"texto_da_pagina = true" if ligado else ""}
[canivete]
arquivar = false
ponte_br = false
subpaginas = false
[lexico]
{lexico}
exige_prazo = true
{"aceita_continuo = true" if continuo else ""}
''', encoding="utf-8")
    m = M.MotorCanal(pasta / "m.toml", dados=pasta / "motores", ponte=pasta / "ponte")
    m.escada.intervalo_padrao = 0
    return m


def publicar(site, html, caminho="/chamada"):
    site.rotas[caminho] = (200, html.encode(), "text/html; charset=utf-8")


def ler(pasta, site, **k):
    """Uma leitura do motor, com a memória da anterior. O dia forçado: a fonte lida hoje pode ser lida de novo no teste."""
    import os
    os.environ["ELDORADO_FORCAR"] = "1"
    try:
        return list(montar(pasta, site, **k).buscar(Plano(passagem="t", janela_inicio="", janela_fim="")))
    finally:
        os.environ.pop("ELDORADO_FORCAR", None)


# ------------------------------------------------------------------ o que é chamada

def test_a_pagina_que_e_o_edital_diz_o_nome_e_o_prazo():
    c = chamada(SEMEAR)
    assert (c.titulo, c.prazo) == ("Programa Semear 2027", date(2027, 3, 15))
    c = chamada(GRANT)
    assert (c.titulo, c.prazo) == ("Community Grants 2027", date(2027, 3, 31))


@pytest.mark.parametrize("html", [INSTITUCIONAL, VENCIDA, SEM_ENTIDADE, SEM_CHAMADA, CONTINUA, FECHADA, CONVITE, CURSO],
                         ids=["institucional", "vencida", "só pessoa", "sem chamada", "contínua", "encerrada agora", "só convidadas", "curso"])
def test_sem_chamada_sem_entidade_ou_sem_prazo_aberto_nao_ha_achado(html):
    assert chamada(html) is None


def test_a_pagina_de_lista_nao_e_o_edital():
    """Cada edital da lista tem o seu endereço, e o motor já segue os links."""
    assert chamada(LISTA) is None
    assert chamada(CARTAO) is None


def test_o_titulo_generico_da_lugar_a_frase_da_chamada_sem_a_data():
    html = pagina("<h1>Editais</h1><p>Estão abertas as inscrições para o fundo de apoio a associações comunitárias até 15/03/2027.</p>")
    t = chamada(html).titulo
    assert t == "Instituto Exemplo: Estão abertas as inscrições para o fundo de apoio a associações comunitárias"


def test_o_mesmo_edital_em_dois_ciclos_e_um_so():
    c = chamada(pagina("""<h1>Fundo Social da Casa</h1><p>Associações podem se inscrever.</p><h2>1º ciclo</h2><p>Inscrições até 15/02/2027</p>
<h2>2º ciclo</h2><p>Inscrições até 15/08/2027</p>"""))
    assert (c.titulo, c.prazo) == ("Fundo Social da Casa", date(2027, 8, 15))


# ------------------------------------------------------------------ o motor

def test_o_dia_sem_o_ano_so_vale_com_a_publicacao_que_a_pagina_declara(tmp_path, site):
    """A página permanente com «até 15 de março», sem dizer de que ano, não reabre todo ano."""
    publicar(site, SEM_ANO)
    assert ler(tmp_path, site) == []
    declara = '<meta property="article:published_time" content="{}T10:00:00">'
    publicar(site, SEM_ANO.replace("</head>", declara.format("2024-01-10") + "</head>"))
    assert ler(tmp_path, site) == []
    publicar(site, SEM_ANO.replace("</head>", declara.format("2026-12-10") + "</head>"))
    assert [a.dados["fim"] for a in ler(tmp_path, site)] == ["2027-03-15"]


def test_o_motor_entrega_a_propria_pagina(tmp_path, site):
    """O defeito: o motor lia só os links, e esta página nunca virava achado."""
    publicar(site, SEMEAR)
    assert ler(tmp_path / "antes", site, ligado=False) == []
    [a] = ler(tmp_path / "m", site)
    assert a.titulo == "Programa Semear 2027" and a.link_divulgacao == f"{site.base}/chamada"
    assert a.dados["fim"] == "2027-03-15"
    assert MissaoOportunidades(hoje=HOJE.isoformat()).portao(a)[0]


def test_a_mesma_pagina_so_volta_quando_a_chamada_ou_o_prazo_muda(tmp_path, site):
    publicar(site, SEMEAR)
    primeiro = ler(tmp_path, site)
    assert len(primeiro) == 1 and ler(tmp_path, site) == []
    publicar(site, SEMEAR.replace("dois anos de atividade", "três anos de atividade. Visitas: 9182"))      # o texto muda, a chamada não
    assert ler(tmp_path, site) == []
    publicar(site, SEMEAR.replace("15 de março de 2027", "30/04/2027"))
    prorrogado = ler(tmp_path, site)
    assert [a.dados["fim"] for a in prorrogado] == ["2027-04-30"] and prorrogado[0].id != primeiro[0].id
    publicar(site, SEMEAR.replace("15 de março de 2027", "31/05/2027"))                                    # só a data: a assinatura sozinha não vê
    assert [a.dados["fim"] for a in ler(tmp_path, site)] == ["2027-05-31"]
    publicar(site, SEMEAR.replace("Programa Semear 2027", "Programa Colher 2027").replace("15 de março de 2027", "31/05/2027"))
    assert [a.titulo for a in ler(tmp_path, site)] == ["Programa Colher 2027"]
    assert ler(tmp_path, site) == []


@pytest.mark.parametrize("html", [INSTITUCIONAL, VENCIDA, SEM_ENTIDADE, LISTA], ids=["institucional", "vencida", "só pessoa", "lista"])
def test_a_pagina_permanente_nunca_vira_achado(tmp_path, site, html):
    publicar(site, html)
    assert ler(tmp_path, site) == []


def test_o_continuo_so_onde_o_motor_ja_aceita(tmp_path, site):
    """Aceitar contínuo nos outros motores depende de decisão da titular, que não foi dada."""
    publicar(site, CONTINUA)
    assert ler(tmp_path / "nao", site) == []
    assert len(ler(tmp_path / "sim", site, continuo=True)) == 1 and ler(tmp_path / "sim", site, continuo=True) == []


def test_o_veto_do_motor_vale_para_o_titulo_da_pagina(tmp_path, site):
    publicar(site, SEMEAR)
    assert ler(tmp_path, site, lexico='termos = ["edital"]\nvetos = ["semear"]\ntermos_em = "titulo"') == []


def test_o_edital_ligado_na_pagina_nao_vira_um_segundo_achado(tmp_path, site):
    """A página e a do edital que ela liga são o mesmo: entra a do edital, uma vez só."""
    publicar(site, SEMEAR.replace("Inscreva-se</a>", "Inscreva-se</a> <a href='/edital-programa-semear-2027'>Edital do Programa Semear 2027</a>"))
    publicar(site, pagina("<h1>Edital do Programa Semear 2027</h1><p>Organizações da sociedade civil. Inscrições até 15/03/2027.</p>"),
             "/edital-programa-semear-2027")
    achados = ler(tmp_path, site)
    assert [a.link_divulgacao for a in achados] == [f"{site.base}/edital-programa-semear-2027"] and ler(tmp_path, site) == []


def test_o_menu_que_aponta_para_a_propria_pagina_nao_e_outro_edital(tmp_path, site):
    publicar(site, SEMEAR.replace("<main>", '<div class="menu"><a href="/chamada">Edital do Programa Semear</a></div><main>'))
    assert [a.titulo for a in ler(tmp_path, site)] == ["Programa Semear 2027"]


# ------------------------------------------------------------------ a configuração de verdade

@pytest.mark.parametrize("motor", OS_TRES)
def test_os_tres_motores_leem_o_texto_e_nao_mudam_a_regua_do_prazo(motor):
    c = tomllib.loads((CONFIG / f"{motor}.toml").read_text(encoding="utf-8"))
    assert c["leitura"]["texto_da_pagina"] is True
    assert c["lexico"]["exige_prazo"] is True and not c["lexico"].get("aceita_continuo")
    assert not any((f.get("lexico") or {}).get("aceita_continuo") for f in c["fonte"])


def test_so_os_tres_leem_o_texto_e_o_divulgador_fica_fora():
    ligados = {p.stem for p in CONFIG.glob("*.toml") if (tomllib.loads(p.read_text(encoding="utf-8")).get("leitura") or {}).get("texto_da_pagina")}
    assert ligados == set(OS_TRES)
    fontes = tomllib.loads((CONFIG / "fundacoes-nacionais.toml").read_text(encoding="utf-8"))["fonte"]
    assert all(f.get("texto_da_pagina") is False for f in fontes if f["tipo"] == "pagina" and "institutoinad" in f["url"])


@pytest.mark.parametrize("motor", OS_TRES)
def test_ligar_a_leitura_nao_manda_reler_os_enderecos_fixos(motor, tmp_path):
    """Os alvos já entregam a própria página quando ela muda: reler todos no dia da implantação traria de volta dezenas de livros já julgados."""
    m = M.MotorCanal(CONFIG / f"{motor}.toml", dados=tmp_path)
    alvo = M.CfgFonte(nome="alvo · x", url="https://exemplo.org.br/", tipo="pagina", texto_da_pagina=False)
    antes = m._regra_da_fonte(alvo)
    fonte = next(f for f in m.cfg.fonte if f.tipo == "pagina")
    da_fonte = m._regra_da_fonte(fonte)
    m.cfg.leitura.texto_da_pagina = False
    assert m._regra_da_fonte(alvo) == antes and m._regra_da_fonte(fonte) != da_fonte
