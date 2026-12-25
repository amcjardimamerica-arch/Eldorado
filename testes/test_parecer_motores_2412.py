"""R70 (titular, 24/12/2026, «Aplicar assim», o parecer dos motores): o prazo lido direito e o edital válido fora do arquivo, a
busca aberta que diz quem não respondeu, os filtros pelo texto lido, os 5 motores reunidos e o papel de cada um dos 16."""
import json
import tomllib
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from test_linha_cartorio import AGORA, livro

from eldorado.base.cartorio import analise_externa as X
from eldorado.base.cartorio import auditoria
from eldorado.base.nucleo.eventos import criar, ler

PASTA = Path("eldorado/motores/canal/config")
HOJE = date(2026, 12, 24)
VIGIAM = {"tcm-go", "tce-go", "tcu", "site-idis", "site-editais-culturais", "site-editalong", "site-rit"}
ACOMPANHAM = {"camara-goiania-pl", "alego-pl", "congresso-nacional", "empresas-editais-incentivados"}
DO_CLAUDE = {"site-agente-cultural", "site-fundingcalls", "site-licitario", "site-editaisculturais-com", "site-radar-editais", "site-utarget",
             "site-exitos", "site-i3s", "site-capta", "site-conjunta"}   # os dois últimos: R76 (titular, 24/12/2026, «Passar os dois»)


def _cfg(mid):
    return tomllib.loads((PASTA / f"{mid}.toml").read_text(encoding="utf-8"))


def _motor(mid, tmp_path):
    from eldorado.motores.canal.motor import MotorCanal
    return MotorCanal(PASTA / f"{mid}.toml", dados=tmp_path / "motores", ponte=tmp_path / "p")


# ---------------------------------------------------------------- 1: o prazo
def test_a_data_do_comeco_e_a_da_publicacao_nunca_sao_o_fim():
    le = lambda t: auditoria.ler_prazo(t, False, date(2026, 9, 1), HOJE)  # noqa: E731
    assert le("Fluxo contínuo desde 22/04/2026") == ("aberta", date(2026, 4, 22), None)                       # Semad 13/2026
    sit, ini, fim = le("Durante 12 meses a partir da publicação (27/08/2026)")                                # SEDS-GO 001/2026
    assert (sit, ini, fim) == ("aberta", date(2026, 8, 27), date(2027, 8, 27))
    assert le("Inscrições de 05/03/2026 a 22/04/2026")[0] == "encerrada"                                      # o fim de verdade encerra
    assert le("Publicado em 01/12/2026")[0] == "sem prazo"                                                    # sem fim: não se inventa


def test_o_valido_aberto_sai_do_arquivo_e_o_encerrado_fica(gravador, bancos, diario, tmp_path):
    from eldorado.base.cartorio.passaporte import Passaporte
    b = bancos["biblioteca"]
    evs = []
    for i, valido in (("A1", True), ("A2", True), ("A3", False)):
        evs += livro(i, "arquivo", fim="30/11/2099")
        if valido:
            evs.append(criar("veredito.gravado", "chrome", {"livro_id": i, "origem": "chrome", "decisao": "valido", "em": AGORA}, AGORA))
    assert gravador.aplicar(evs).ok
    lidos = {"A1": ("aberta", "2099-11-30"), "A2": ("encerrada", "2026-01-01"), "A3": ("aberta", "2099-11-30")}
    assert auditoria.resgatar_validos_do_arquivo(b, Passaporte(b, diario), lidos, HOJE.isoformat()) == 1
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert dict(b.execute("SELECT livro_id, fase FROM passaporte").fetchall()) == {"A1": "farol", "A2": "arquivo", "A3": "arquivo"}


def test_o_prazo_continuo_que_a_regua_antiga_contestou_volta_a_valer(gravador, bancos, diario, tmp_path):
    """O COMPOR do MP-GO: o Claude leu «Contínuo: a qualquer tempo», a régua antiga contestou («não tem data») e o livro ficou sem prazo."""
    b = bancos["biblioteca"]
    evs = []
    for i, dec in (("C1", "valido"), ("C2", "descartar")):
        evs += [e for e in livro(i, "arquivo") if "Prazo de inscrição" not in str(e.dados.get("item"))]
        evs.append(criar("certidao.gravada", "chrome", {"livro_id": i, "item": "Prazo de inscrição", "valor": "Contínuo: a qualquer tempo, até novo ato",
                                                        "trecho": "a qualquer tempo", "pagina": 1, "fase": "verificacao externa",
                                                        "situacao": "contestado", "em": AGORA}, AGORA))
        evs.append(criar("veredito.gravado", "chrome", {"livro_id": i, "origem": "chrome", "decisao": dec, "em": AGORA}, AGORA))
    assert gravador.aplicar(evs).ok
    assert set(auditoria.prazos_a_reabrir(b)) == {"C1"} and "C1" in auditoria.pendentes(b)
    res = {r.livro: r for r in auditoria.auditar(b, HOJE, {"C1", "C2"})}
    assert res["C1"].dados["situacao_prazo"] == "aberta" and res["C2"].dados["situacao_prazo"] != "aberta"
    auditoria.aplicar(list(res.values()), diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert dict(b.execute("SELECT livro_id, situacao FROM certidao WHERE item = 'Prazo de inscrição'").fetchall()) == {"C1": "comprovado", "C2": "contestado"}
    assert auditoria.prazos_a_reabrir(b) == {}                                                            # uma vez só


# ---------------------------------------------------------------- 2: a busca aberta
def test_a_busca_diz_quem_nao_respondeu_e_nao_pede_buscador_desativado():
    from eldorado.motores.descoberta.metabusca import Metabusca
    corpo = json.dumps({"results": [], "unresponsive_engines": [["google", "CAPTCHA"]]}).encode()
    m = Metabusca(buscar=lambda _u: SimpleNamespace(conteudo=corpo), searxng="http://s")
    assert m._searxng("edital", 5) == [] and "google" in m._sem_resposta
    assert not {"bing", "google", "mojeek"} & set(Metabusca.MOTORES_DDGS)


# ---------------------------------------------------------------- 3: os filtros e a leitura das páginas
def test_o_cartao_traz_o_prazo_e_o_bloco_sem_link_vira_pista():
    from eldorado.motores.descoberta import estrutura_site as E

    def card(n, titulo, faixa):
        return (f'<div class="c"><a href="/editais/{n}"><img></a><div><a href="/editais/{n}"><h5>{titulo}</h5></a></div><div>{faixa}'
                f'<a href="/editais/{n}"><button>ACESSAR</button></a></div></div>')
    pagina = ("<html><body><div>" + card(1, "Edital A de cultura", "<span>Inscrições abertas até</span><p>28/12/26</p><p>21:00</p>")
              + card(2, "Edital B de esporte", "<p>10/09/26</p><span>Inscrições prorrogadas até:</span><p>31/12/26</p>") + "</div></body></html>").encode()
    fins = {p.link.rsplit("/", 1)[-1]: (p.extra or {}).get("fim") for p in E.links(lambda _u: SimpleNamespace(conteudo=pagina), "https://prosas.com.br/lista")}
    assert fins == {"1": "2026-12-28", "2": "2026-12-31"}
    bloco = ("<body><main><h1>Editais</h1><div><div>LBV abre inscrições para o Programa Corrente da Boa Vontade, gratuito para OSCs</div><div><p>"
             + "A Legião lançou o Edital de Fomento. " * 10 + "Inscrições até 31/12/2026.</p></div></div></main></body>")
    achados = E.blocos_sem_link(bloco, "https://mapaosc.ipea.gov.br/editais")
    assert len(achados) == 1 and achados[0].titulo.startswith("LBV abre inscrições")


def test_a_inscricao_vencida_e_lida_antes_de_criar_o_livro():
    from eldorado.motores.canal.periodo import inscricao_vencida as v
    assert v("Inscrições de 05/03/2026 a 22/04/2026", None, HOJE) == date(2026, 4, 22)
    for aberto in ("Inscrições: até 10/01/2027", "Período de inscrição: 01/10 a 30/10/2026. Prorrogado: inscrições até 15/01/2027",
                   "Credenciamento em fluxo contínuo. Inscrições a partir de 27/08/2026", "Edital sem data"):
        assert v(aberto, None, HOJE) is None, aberto


def test_o_texto_que_nao_abre_chamamento_nao_vira_achado(tmp_path):
    from eldorado.motores.descoberta.pistas import Pista
    m = _motor("do-goiania", tmp_path)
    m._lexico_fonte = None
    p = Pista(titulo="Extrato de termo de colaboração", link="https://x.go.gov.br/1", origem="pagina")
    assert m._motivo_da_leitura(p, {"paginas": ["Extrato do termo de colaboração firmado com a entidade, vigência de 12 meses."]})
    assert m._motivo_da_leitura(p, {"paginas": ["Edital de chamamento público para seleção de organizações da sociedade civil."]}) is None
    assert m._motivo_da_leitura(p, {"paginas": []}) is None                                                 # sem texto lido, segue


def test_o_edital_de_governo_de_fora_fica_guardado_sem_ocupar_a_leitura():
    from eldorado.base.missao.fora_de_goias import publica_de_outro_estado, so_guardado
    ma = "Edital PNAB Secretaria de Estado da Cultura do Maranhão https://cultura.ma.gov.br/x"
    assert so_guardado("L1", "estadual_outro_estado", "Estadual", ma)
    assert not so_guardado("captacao-9", "estadual_outro_estado", "Estadual", ma)                            # o catálogo (R44)
    assert not so_guardado("L1", "estadual_outro_estado", "Privada", "Fundação Boticário https://fundacaogrupoboticario.org.br")
    assert not so_guardado("L1", "nacional", "Federal", "CNPq https://www.gov.br/cnpq")
    # a esfera lida na página errava: o endereço oficial do estado ou da cidade e a fundação de amparo dizem quem publica
    fora = "estadual_outro_estado"
    assert so_guardado("L1", fora, "federal", "MA - Edital de Chamamento Público nº 14/2026 https://www.saoluis.ma.gov.br/portal/editais/0/5/4239/")
    assert so_guardado("L1", fora, "internacional", "Edital FAPEMIG 007/2026 https://fapemig.br/oportunidades/")
    assert not so_guardado("L1", fora, "federal", "Chamada CNPq e FAPESP 38/2026 https://alteditais.com.br/1")   # na dúvida, vai ao lote
    assert not so_guardado("L1", fora, "municipal", "Aviso de Chamamento Público do CAU/PR https://www.in.gov.br/web/dou/-/aviso-1")
    assert not so_guardado("L1", "nacional", "federal", "Chamada aberta a todo o país https://www.fappr.pr.gov.br/chamada")
    assert not so_guardado("L1", fora, "estadual", "Edital da FAPEG https://www.fapeg.go.gov.br/edital-1")
    assert publica_de_outro_estado({"titulo": "Edital PNAB", "orgao": "Secretaria de Estado da Cultura do Maranhão", "url": "https://prosas.com.br/1"})
    assert not publica_de_outro_estado({"titulo": "Edital 5", "orgao": "Secretaria de Estado da Cultura de Goiás", "url": "https://goias.gov.br/x", "uf": "GO"})


# ---------------------------------------------------------------- 4: o papel de cada motor
def test_nenhum_dos_16_saiu_e_cada_um_tem_o_seu_papel():
    papel = {p.stem: _cfg(p.stem)["motor"].get("papel", "busca") for p in PASTA.glob("*.toml")}
    assert {m for m, p in papel.items() if p == "vigia"} == VIGIAM
    assert {m for m, p in papel.items() if p == "acompanha"} == ACOMPANHAM
    assert {m for m, p in papel.items() if p == "claude"} == DO_CLAUDE
    assert {m for m, p in papel.items() if p == "pausa"} == {"site-editais-de-cultura"}
    for m, p in papel.items():
        c = _cfg(m)
        assert p == "busca" or (c["motor"]["papel_motivo"] and c["metrica"]["esporadica"]), m
    previstos = {m["id"]: m.get("papel", "busca") for m in json.loads(Path("config/motores_previstos.json").read_text(encoding="utf-8"))["motores"]}
    assert all(previstos[m] == p for m, p in papel.items())


def test_o_motor_em_pausa_nao_le_e_nao_acende(tmp_path, bancos):
    from eldorado.base.cerebro.sinais_motores import papel, sinais
    m = _motor("site-editais-de-cultura", tmp_path)
    assert list(m.buscar(None)) == [] and m.relatorio[0].startswith("em pausa")
    assert papel("site-editais-de-cultura") == "pausa" and papel("site-prosas") == "busca"
    assert sinais(bancos["cerebro"], "site-editais-de-cultura")["luz"] == "cinza"


def test_o_que_so_acompanha_ou_vigia_nao_cria_livro_e_a_fonte_que_abre_edital_cria(diario, tmp_path):
    from eldorado.base.cerebro.pertinencia import Pertinencia
    from eldorado.base.missao.oportunidades import MissaoOportunidades
    from eldorado.base.nucleo.contratos import Achado
    motivo = _motor("alego-pl", tmp_path)._sem_livro()
    assert motivo.startswith("só acompanhamento") and _motor("site-prosas", tmp_path)._sem_livro() is None
    k = dict(motor="alego-pl", encontrado_em="2026-12-24", link_divulgacao="https://alego.go.leg.br/1",
             titulo="Chamamento público para organizações da sociedade civil de Goiás")
    p = Pertinencia(MissaoOportunidades(), diario)
    r = p.decidir(Achado(id="a1", dados={"uf": "GO", "sem_livro": motivo}, **k))
    assert (r.decisao, r.motivo) == ("barrado", motivo)
    assert not str(p.decidir(Achado(id="a2", dados={"uf": "GO"}, **k)).motivo).startswith("só acompanhamento")
    abrem = {m: [f["nome"] for f in _cfg(m)["fonte"] if f.get("cria_livro")] for m in ACOMPANHAM}
    assert abrem["camara-goiania-pl"] and abrem["congresso-nacional"] and abrem["empresas-editais-incentivados"]


# ---------------------------------------------------------------- 5: as páginas lidas pelo Claude, na verificação de todo dia
def test_as_paginas_do_claude_vao_no_lote_e_o_que_ele_acha_passa_pelo_portao(gravador, bancos, diario, tmp_path):
    b = bancos["biblioteca"]
    paginas = X.paginas_do_claude()
    assert {p["motor"] for p in paginas} == {"site-agente-cultural", "site-fundingcalls", "site-licitario", "site-editaisculturais-com",
                                             "site-capta", "site-conjunta"}   # R76: os dois últimos
    assert {p["motor"] for p in X.paginas_do_claude(prontas=False)} == DO_CLAUDE - {p["motor"] for p in paginas}
    assert all(p["depende"] for p in X.paginas_do_claude(prontas=False))
    # a fila vazia: o lote do dia sai só com as páginas; sem páginas, não há lote
    assert X.atualizar_lote_do_dia(b, tmp_path / "lotes", HOJE)["lote"] is None
    X.atualizar_lote_do_dia(b, tmp_path / "lotes", HOJE, paginas=paginas)
    lote = json.loads((tmp_path / "lotes/lote-2026-12-24.json").read_text(encoding="utf-8"))
    assert lote["livros"] == [] and len(lote["paginas_para_ler"]) == len(paginas) and "não crie conta" in lote["instrucoes_das_paginas"]
    lida = X.PaginaLida(motor="site-licitario", url=paginas[0]["url"], oportunidades=[
        X.OportunidadeDaPagina(titulo="Chamamento público 9/2026 de Goiás", link="https://licitario.com.br/9", uf="GO", inscricao_fim="2099-01-10"),
        X.OportunidadeDaPagina(titulo="Chamamento já encerrado", link="https://licitario.com.br/8", inscricao_fim="2020-01-10")])
    assert X.receber_paginas([lida], b, diario) == 1
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert [tuple(r) for r in b.execute("SELECT motor, decisao, titulo FROM achado")] == [("site-licitario", "pendente", "Chamamento público 9/2026 de Goiás")]
    assert X.receber_paginas([lida], b, diario) == 0                                                         # o que já entrou não se repete


def test_o_capta_e_a_conjunta_sao_lidos_pelo_claude(tmp_path):
    """R76 (titular, 24/12/2026, «Passar os dois»): a lista de cada um vai no lote, e as fontes seguem ligadas para a coleta local."""
    prontas = {p["motor"]: p for p in X.paginas_do_claude()}
    assert prontas["site-capta"]["url"] == "https://capta.org.br/fontes-de-financiamento/oportunidades/"
    assert prontas["site-conjunta"]["url"] == "https://conjunta.org/recurso-financeiro/"
    for m in ("site-capta", "site-conjunta"):
        c = _cfg(m)
        assert prontas[m]["criterio"] and "Goiás" in prontas[m]["criterio"]
        assert len(c["fonte"]) == 3 and "local" in c["acesso"]["degraus"]
        assert _motor(m, tmp_path)._sem_livro() is None                                                      # o que a coleta local acha cria livro


def test_o_lote_guarda_os_de_fora_e_diz_quantos(gravador, bancos):
    b = bancos["biblioteca"]
    assert gravador.aplicar(livro("G1", "analise externa") + livro("G2", "analise externa")).ok
    b.execute("UPDATE livro_dados SET abrangencia='estadual_outro_estado', esfera='estadual' WHERE livro_id='G2'")
    b.execute("UPDATE livro SET uf='MA', orgao='Secretaria de Estado da Cultura do Maranhão', link_oficial='https://cultura.ma.gov.br/2' WHERE id='G2'")
    b.commit()
    lote = X.gerar_lote(b, HOJE)
    assert [x["livro_id"] for x in lote["livros"]] == ["G1"] and lote["guardados_de_outros_estados"] == 1 and X.guardados_de_fora(b) == {"G2"}


# ---------------------------------------------------------------- 6: as fontes novas
def test_as_fontes_que_faltavam_estao_ligadas():
    urls = {m: " ".join(f["url"] for f in _cfg(m)["fonte"]) for m in ("site-prosas", "governo-federal", "site-mapa-osc", "mpgo-destinacao")}
    assert "listagem-editais" in urls["site-prosas"] and "finep" in urls["governo-federal"].lower()
    assert any(f.get("blocos_sem_link") for f in _cfg("site-mapa-osc")["fonte"])
    assert "mpgo.mp.br" in urls["mpgo-destinacao"]


def test_o_motor_que_reune_herda_a_memoria_dos_reunidos(tmp_path):
    from eldorado.motores.canal.estado import EstadoMotor
    velho = EstadoMotor(tmp_path, "sistema-s")
    velho.marcar_entregue("https://sescgo.com.br/edital-1", "2026-12-20T10:00:00+00:00")
    velho.gravar_assinatura("Sesc", "abc", "2026-12-20T10:00:00+00:00")
    velho.leitura("Sesc", "2026-12-20T10:00:00+00:00", achados=1)
    novo = EstadoMotor(tmp_path, "novo-bancos-publicos", anteriores=["sistema-s"])
    assert novo.ja_entregue("https://sescgo.com.br/edital-1") and novo.assinatura("Sesc") == "abc" and novo._fonte("Sesc")["leituras"] == 1
    assert not EstadoMotor(tmp_path, "outro").ja_entregue("https://sescgo.com.br/edital-1")
    assert "sistema-s" in _motor("novo-bancos-publicos", tmp_path).estado.anteriores
