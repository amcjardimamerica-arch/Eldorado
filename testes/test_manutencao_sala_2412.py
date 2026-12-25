"""A manutenção de 24/12/2026 na Sala de controle: o mostrador acende pela falha que mede, e só por ela.

1. A espera pelo Claude no Chrome é operação, nunca falha (R59): o último veredito, os lotes sem retorno e a fila dele tiravam a etapa do
   verde e entravam na conta dos «livros parados». O livro guardado de outro estado (R70) não vai ao lote e não deixa o lote sem retorno.
2. A tela mostra o que o sistema publica: a etapa era pintada pela cor crua do instrumento, e a operação aparecia como alarme.
3. O motor que roda e não lê nenhuma fonte não conta como leitura (R45), e nem por isso a Regência o aciona em toda passagem.
4. «Na fila do Interceptador» é a fila do Comandante, a que ele voa (R43): a conta antiga só via as abertas.
5. O alarme da entrega parcial do Chrome (R41) fecha quando os livros que faltavam tiveram resposta, e só então.
6. Os fluxos do GitHub são lidos um a um: o Painel, que roda a cada mudança, escondia o Vigia. E a idade do lote é a da geração dele."""

import io
import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from itertools import product
from pathlib import Path
from types import SimpleNamespace

import pytest

from eldorado.base.cartorio import analise_externa
from eldorado.base.cerebro import medicao, sinais_motores
from eldorado.base.cerebro.revisao_alarmes import no_revisar_alarmes, revisar
from eldorado.base.nucleo.eventos import ler
from eldorado.base.painel import sala

T = datetime.now(timezone.utc).replace(microsecond=0)
PAGINA = Path("eldorado/base/painel/pagina/dashboard.html")


def _ha(horas: float) -> str:
    return (T - timedelta(hours=horas)).isoformat()


def _livro(b, i: str, fase: str, ha_h: float = 5, situacao: str = "em trabalho", titulo: str = "Edital de fomento", orgao: str | None = None,
           oficial: str = "https://goias.gov.br/edital", **ficha):
    b.execute("INSERT INTO livro (id, missao, chave, titulo, orgao, situacao, link_oficial, criado_em, atualizado_em, justificativa_exclusao) "
              "VALUES (?, 'oportunidades', ?, ?, ?, ?, ?, ?, ?, ?)",
              (i, i, titulo, orgao, situacao, oficial, _ha(ha_h), _ha(ha_h), "descartado" if situacao == "excluido" else None))
    b.execute("INSERT INTO passaporte (livro_id, fase, entrou_em) VALUES (?, ?, ?)", (i, fase, _ha(ha_h)))
    campos = {"validacao": "revisar", "validado_em": _ha(ha_h), **ficha}
    b.execute(f"INSERT INTO livro_dados (livro_id, {', '.join(campos)}) VALUES (?{', ?' * len(campos)})", (i, *campos.values()))


def _veredito(b, i: str, ha_h: float, decisao: str = "valido"):
    b.execute("INSERT INTO veredito (livro_id, origem, decisao, em) VALUES (?, 'chrome', ?, ?)", (i, decisao, _ha(ha_h)))


def _lote(raiz, nome: str, *livros: str, ha_h: float = 5):
    pasta = raiz / "verificacao" / "lotes"
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / f"{nome}.json").write_text(json.dumps({"lote": nome, "gerado_em": _ha(ha_h), "livros": [{"livro_id": x} for x in livros]}), encoding="utf-8")


def _medir(bancos, raiz, motores=()):
    """Os instrumentos e as etapas da Sala, medidos pela função da produção."""
    d = sala.montar(bancos["biblioteca"], bancos["cerebro"], raiz, list(motores), agora=T)
    return {x["id"]: x for x in d["instrumentos"]}, {c["id"]: c for c in d["compartimentos"]}


# --------------------------------------------------------------------------------- 1. a espera pelo Claude no Chrome (R59)
def test_a_espera_pelo_chrome_nao_tira_a_etapa_do_verde(bancos, tmp_path):
    """«O sistema está em funcionamento adequado quando o Claude no Chrome está sem realizar»: 200 h sem veredito e 4 lotes à espera
    seguem à vista, com a medida, e não pintam a etapa nem descontam do índice. De 17/11 a 24/12 pintaram 22 dias."""
    b = bancos["biblioteca"]
    _livro(b, "L-farol", "farol", 300)
    _veredito(b, "L-farol", 200)
    for n in range(4):                                                              # cada lote com um livro só dele
        _livro(b, f"L-{n}", "analise externa", 10)
        _lote(tmp_path, f"lote-2026-12-2{n}", f"L-{n}")
    i, etapa = _medir(bancos, tmp_path)
    assert (i["ve_importado"]["valor"], i["ve_importado"]["estado"]) == (200, "vermelho")
    assert (i["ve_bloqueadas"]["valor"], i["ve_bloqueadas"]["estado"]) == (4, "vermelho")
    assert sala.efetivo(i["ve_importado"]) == sala.efetivo(i["ve_bloqueadas"]) == "verde"          # a cor que vai ao índice e à Regência
    assert etapa["externa"]["estado"] == "verde" and etapa["externa"]["motivo"] == ""
    assert {i["ve_importado"]["nome"], i["ve_bloqueadas"]["nome"]} <= set(etapa["externa"]["operacao"])


def test_a_fila_do_chrome_nao_e_livro_parado_por_falha_do_sistema(bancos, tmp_path):
    """Em 18/12, 116 dos 117 livros «parados na esteira» esperavam o Claude; o que parou na preparação é do sistema e segue contando."""
    b = bancos["biblioteca"]
    for n in range(60):
        _livro(b, f"L-chrome-{n}", "analise externa", 100)
    for n in range(12):
        _livro(b, f"L-preparo-{n}", "preparacao", 100)
    i, etapa = _medir(bancos, tmp_path)
    assert (i["es_esteira_parada"]["valor"], i["es_esteira_parada"]["estado"]) == (12, "amarelo")
    assert i["de_decisoes"]["valor"] == 60 and "Livros parados" in etapa["certificacao"]["motivo"]


def test_o_livro_guardado_de_outro_estado_nao_deixa_o_lote_sem_retorno(bancos, tmp_path):
    """O lote de ontem ainda levava o edital de fora que a R70 mandou guardar: sem prazo de volta, ele ficaria «sem retorno» até maio."""
    from eldorado.base.cartorio.analise_externa import guardados_de_fora

    b = bancos["biblioteca"]
    _livro(b, "L-goias", "analise externa", 10)
    _livro(b, "L-guardado", "analise externa", 40, titulo="Edital de chamamento do Governo do Estado do Maranhão", orgao="Governo do Estado do Maranhão",
           oficial="https://www.ma.gov.br/edital-de-chamamento", abrangencia="estadual_outro_estado", esfera="estadual")
    assert guardados_de_fora(b) == {"L-guardado"}
    _lote(tmp_path, "lote-2026-12-23", "L-guardado", "L-goias")
    _lote(tmp_path, "lote-2026-12-24", "L-goias")
    i, _ = _medir(bancos, tmp_path)
    assert (i["ve_bloqueadas"]["valor"], i["ve_bloqueadas"]["motivo"]) == (1, "sem retorno: lote-2026-12-24")


# --------------------------------------------------------------------------------- 2. a tela mostra o que o sistema publica (R59, R20)
# o script da Sala inteiro, fora do navegador: os elementos da página são caixas que guardam o que o script escreve nelas
NAVEGADOR = r"""
const {pagina, medida} = JSON.parse(require("fs").readFileSync(0, "utf8")), nada = () => {}, caixa = {};
const codigo = [...pagina.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).find(c => c.includes("window.desenhaNeural="));
const el = i => caixa[i] ||= new Proxy({innerHTML: "", textContent: "", style: {setProperty: nada}, classList: {add: nada, remove: nada}}, {get: (o, k) => k in o ? o[k] : nada});
const tela = {window: {}, localStorage: {getItem: nada}, matchMedia: () => ({}), addEventListener: nada, requestAnimationFrame: nada, setInterval: nada, innerWidth: 0,
  IntersectionObserver: class { observe() {} }, ResizeObserver: class { observe() {} }, fetch: async () => ({ok: true, json: async () => medida}),
  document: {getElementById: el, createElement: () => el("_"), querySelector: nada, querySelectorAll: () => [], addEventListener: nada, head: el("_"), body: el("_"), documentElement: el("_")}};
new Function(...Object.keys(tela), codigo)(...Object.values(tela));
tela.window.desenhaNeural().then(() => { try { tela.window.nvVisao(null); } catch (e) { /* a animação da janela pede o navegador; o texto já está escrito */ }
  console.log(JSON.stringify(Object.fromEntries(Object.entries(caixa).map(([k, v]) => [k, v.innerHTML || v.textContent])))); });
"""


def _node(js: str, entrada: str = "") -> str:
    if not shutil.which("node"):
        pytest.skip("sem o node nesta máquina")
    r = subprocess.run(["node", "-e", js], input=entrada, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return r.stdout


def test_a_cor_da_etapa_na_tela_e_a_que_o_sistema_calcula():
    """Todas as duplas de instrumentos (classe e estado): a etapa da tela e a do sistema nunca divergem. Em 24/12 divergiam em todas as
    medições do dia: o Repositório aparecia em alarme com a etapa publicada em atenção."""
    um = [{"classe": c, "estado": e} for c, e in product(("operacao", "falha"), sala.ORDEM)]
    casos = [list(x) for x in product(um, um)] + [[]]
    pagina = PAGINA.read_text(encoding="utf-8")
    funcoes = "\n".join(re.findall(r"^  const (?:corDe|efetivo|pior)=.*$", pagina, re.M))
    tela = json.loads(_node(f"{funcoes}\nconsole.log(JSON.stringify({json.dumps(casos)}.map(pior)))"))
    sistema = [min(map(sala.efetivo, c), key=sala.ORDEM.get, default="cinza") for c in casos]
    assert [(c, t, s) for c, t, s in zip(casos, tela, sistema, strict=True) if t != s] == []
    filtro = re.search(r"\.filter\((x=>[^;]+?)\)\.forEach\(x=>erros\.push", pagina).group(1)          # as estrelas de erro: a operação não vira erro
    estrelas = json.loads(_node(f"{funcoes}\nconsole.log(JSON.stringify({json.dumps(um)}.filter({filtro})))"))
    assert estrelas == [x for x in um if sala.efetivo(x) in ("amarelo", "vermelho")]


def test_o_que_mudou_nao_diz_que_a_operacao_piorou():
    """R59: a fila do Chrome que passava do limite aparecia em «O que mudou» com a seta vermelha, «normal → alarme», ao lado das falhas."""
    from eldorado.base.painel.vivo import mudancas
    medida = lambda fila, falhas: {"em": "t", "indice_saude": 90, "instrumentos": [  # noqa: E731
        {"id": "ve_para_o_chrome", "nome": "Fila do Chrome", "classe": "operacao", "estado": fila},
        {"id": "pa_falhas", "nome": "Nós com falha", "classe": "falha", "estado": falhas}]}
    antes, depois = medida("verde", "verde"), medida("vermelho", "amarelo")
    m, volta = mudancas(antes, depois), mudancas(depois, antes)
    assert [x["id"] for x in m["pioraram"]] == ["pa_falhas"] == [x["id"] for x in volta["melhoraram"]] and m["resumo"] == "1 pioraram"
    assert mudancas(antes, medida("vermelho", "verde"))["resumo"].startswith("sem mudança")


def test_a_operacao_tem_cor_propria_e_nao_e_contada_como_alarme(bancos, tmp_path):
    """A página inteira com uma medição da produção: as 9 etapas como publicadas, a operação na cor dela, e o título com a mesma conta da
    legenda (em 24/12, «11 de 43 fora do verde» no título e 6 na legenda)."""
    b = bancos["biblioteca"]
    _livro(b, "L-farol", "farol", 5, situacao_prazo="aberta", inscricao_fim=(T + timedelta(days=30)).date().isoformat(), origem="candidato")
    d = sala.montar(bancos["biblioteca"], bancos["cerebro"], tmp_path, [], agora=T)
    tela = json.loads(_node(NAVEGADOR, json.dumps({"pagina": PAGINA.read_text(encoding="utf-8"), "medida": d}, default=str)))

    nome = {"verde": "normal", "amarelo": "atenção", "vermelho": "alarme", "cinza": "sem leitura"}
    etapas = dict(re.findall(r'data-et="(\w+)".*?<span class="est"[^>]*>([^<]+)</span>', tela["nv-faixas"], re.S))
    assert etapas == {c["id"]: nome[c["estado"]] for c in d["compartimentos"]}

    operacao = {x["nome"] for x in d["instrumentos"] if x["classe"] == "operacao" and x["estado"] in ("amarelo", "vermelho")}
    janelas = re.findall(r'<button class="jan (\w+)".*?</span>([^<]+)</button>', tela["nv-janelas"], re.S)
    assert "Abertas com o link oficial confirmado (%)" in operacao and {n for c, n in janelas if c == "operacao"} == operacao
    fora = sum(d["contagem"][k] for k in ("vermelho", "amarelo", "cinza"))
    assert f"{fora} de {len(d['instrumentos'])} instrumentos fora do verde · {len(operacao)} de operação" in tela["nv-alarmes-tit"]
    assert "100 quando normal, 50 em atenção e 0 em alarme" in tela["nv-holo"] and f"operação · pede o ciente · {len(operacao)}</h4>" in tela["nv-holo"]
    for rotulo in ("achados do Espião aceitos", "tentativas do Interceptador", "documentos sem texto"):   # o rótulo curto diz o que o número mede
        assert f"<small>{rotulo}</small>" in tela["nv-faixas"]


# --------------------------------------------------------------------------------- 3. leitura é a de uma fonte de verdade (R45, R20)
def _rodou(c, motor: str, ha_h: float, lidas: int, erro: str | None = None, bloqueios: int = 0, achados: int = 0, barrados: int = 0):
    c.execute("INSERT INTO execucao_motor (motor, inicio, fim, fontes_lidas, bloqueios, achados, barrados, erro) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
              (motor, _ha(ha_h), _ha(ha_h - 0.1), lidas, bloqueios, achados, barrados, erro))


def test_o_motor_que_le_sem_chegar_ao_fim_da_fonte_acende_e_a_sala_diz_isso(bancos, tmp_path):
    """O AltEditais rodou 43 vezes (14,5 h) de 15 a 24/12, e o tempo acabou sempre no meio de uma fonte: entregou 15 achados e não terminou
    nenhuma, com cinco mostradores verdes. A Sala acende, e não diz que ele não leu nada (R45)."""
    c = bancos["cerebro"]
    _rodou(c, "terminou", 3, 2, achados=1, barrados=5)
    _rodou(c, "no-meio", 40, 1, barrados=9)
    for h in (26, 9, 2):
        _rodou(c, "no-meio", h, 0, achados=1, barrados=200)
    d = sala.montar(bancos["biblioteca"], c, tmp_path, [{"id": m, "nome": m} for m in ("terminou", "no-meio")], agora=T)
    i = {x["id"]: x for x in d["instrumentos"]}
    assert (i["mo_retentativa"]["valor"], i["mo_retentativa"]["motivo"]) == (1, "leu sem chegar ao fim de nenhuma fonte: no-meio")
    assert "1 de 2 motores leram ao menos uma fonte até o fim" in i["ma_cobertura"]["motivo"]
    _rodou(c, "terminou", 1, 0, erro="ConnectionError", barrados=50)                # o que quebrou no meio diz o erro
    i, _ = _medir(bancos, tmp_path, [{"id": m, "nome": m} for m in ("terminou", "no-meio")])
    assert i["mo_retentativa"]["motivo"] == "com erro ou sem ler nada na última leitura: terminou · leu sem chegar ao fim de nenhuma fonte: no-meio"


def test_o_motor_que_roda_sem_ler_nenhuma_fonte_nao_conta_como_leitura(bancos, tmp_path, monkeypatch):
    """Leitura é a execução que chegou ao fim de ao menos uma fonte. O que o robô não lê por regra (do Claude, em pausa, só pelo computador
    local) fica fora da conta, dito no texto."""
    c = bancos["cerebro"]
    monkeypatch.setattr(sinais_motores, "papel", lambda m: {"do-claude": "claude", "em-pausa": "pausa"}.get(m, "busca"))
    _rodou(c, "leu-ontem", 27, 4)                                                   # uma leitura por dia: a volta de hoje acha tudo já lido
    _rodou(c, "leu-ontem", 1, 0)
    _rodou(c, "so-roda", 60, 3)
    _rodou(c, "so-roda", 2, 0, bloqueios=3)
    _rodou(c, "quebrou", 5, 2)
    _rodou(c, "quebrou", 1, 0, erro="ConnectionError")                              # a que quebra não lê nada: é ela que diz o erro
    _rodou(c, "parou", 72, 5)
    for m in ("do-claude", "em-pausa", "so-local"):
        _rodou(c, m, 3, 0)
    c.execute("INSERT INTO motor_fonte (motor, nome, leituras, falhas, ultimo_erro, ultima, situacao) "
              "VALUES ('so-local', 'a única', 0, 1, 'só pelo computador local', ?, 'erro')", (_ha(3),))
    motores = [{"id": m, "nome": m} for m in ("leu-ontem", "so-roda", "quebrou", "parou", "do-claude", "em-pausa", "so-local")]
    d = sala.montar(bancos["biblioteca"], c, tmp_path, motores, agora=T)
    i = {x["id"]: x for x in d["instrumentos"]}
    assert i["ma_cobertura"]["valor"] == 50 and "2 de 4 motores" in i["ma_cobertura"]["motivo"] and "fora da conta: 3" in i["ma_cobertura"]["motivo"]
    assert i["mo_saude"]["valor"] == 1
    assert (i["mo_cadencia"]["valor"], i["mo_cadencia"]["motivo"]) == (1, "fora da cadência: parou")       # R20: a mesma lista que a Regência aciona
    assert (i["ma_esgotados"]["valor"], i["ma_esgotados"]["motivo"]) == (3, "sem leitura completa: so-roda, quebrou, parou")
    assert (i["mo_retentativa"]["valor"], i["mo_retentativa"]["motivo"]) == (2, "com erro ou sem ler nada na última leitura: so-roda, quebrou")
    assert {m["motor"]: m["cobertura"] for m in d["detalhes"]["maestro"]}["so-roda"] == "pendente"
    assert d["detalhes"]["fora_da_cadencia"] == ["parou"]      # a Regência aciona esta lista em toda passagem: só quem não rodou no dia


# --------------------------------------------------------------------------------- 4. a fila do Interceptador é a do Comandante (R43, R20)
def _voou(b, i: str, *ha_h: float):
    for n, h in enumerate(ha_h, 1):
        b.execute("INSERT INTO tentativa (livro_id, fase, ferramenta, numero, em, resultado) VALUES (?, 'preparacao', 'abordagem 3', ?, ?, 'sem material')", (i, n, _ha(h)))


def _vagas(c, em_voo: int):
    c.execute("INSERT INTO medicao (marcador, nivel, em, ponto, circulo, linhas, valor, motivo) VALUES ('pilotos:vagas', 'componente', ?, 'v', 'v', 'v', ?, ?)",
              (_ha(0.1), em_voo, f"{em_voo} Interceptador(es) em voo"))


def test_a_fila_do_interceptador_na_sala_e_a_que_o_comandante_voa(bancos, tmp_path):
    """Em 06/12 a Sala mostrava 4, em verde, com 466 livros na preparação: o sem prazo confirmado, que é o que o Interceptador mais busca,
    ficava fora da conta. O livro que já teve os 2 voos (R26) vai ao Chrome: não está na fila."""
    from eldorado.motores.pilotos.interceptador import fila

    b, c = bancos["biblioteca"], bancos["cerebro"]
    _livro(b, "L-aberta", "preparacao", situacao_prazo="aberta", inscricao_fim=(T + timedelta(days=20)).date().isoformat())
    for n in range(60):
        _livro(b, f"L-sem-prazo-{n}", "preparacao")
    _livro(b, "L-no-teto", "preparacao")
    _voou(b, "L-no-teto", 5, 3)
    _vagas(c, 0)
    b.row_factory = None
    d = sala.montar(b, c, tmp_path, [], agora=T)
    i = {x["id"]: x for x in d["instrumentos"]}
    assert b.row_factory is None                               # a função da fila troca o formato das linhas: a Sala devolve o que recebeu
    assert (i["pi_interceptador"]["valor"], i["pi_interceptador"]["estado"]) == (61, "amarelo")
    assert "de 62 na preparação" in i["pi_interceptador"]["motivo"] and "1 aberta(s)" in i["pi_interceptador"]["motivo"]
    assert next(m["valor"] for m in d["mimico"] if m["etapa"].startswith("Fila do Interceptador")) == 61
    assert 61 in d["detalhes"]["interceptador_fila"].values() and "abertos com itens em falta" not in d["detalhes"]["interceptador_fila"]
    assert i["pi_vagas"]["estado"] == "amarelo"                                      # há livro para voar e nenhum em voo
    assert len(fila(b, T.date().isoformat())) == 61


def test_a_espera_de_30_minutos_entre_os_voos_nao_acende_as_vagas(bancos, tmp_path):
    """R26: o livro que acabou de voar espera 30 minutos. Só com ele na fila, nenhum em voo é o esperado, não uma parada."""
    b, c = bancos["biblioteca"], bancos["cerebro"]
    _livro(b, "L-recente", "preparacao")
    _voou(b, "L-recente", 0.1)
    _vagas(c, 0)
    i, _ = _medir(bancos, tmp_path)
    assert (i["pi_interceptador"]["valor"], i["pi_vagas"]["estado"]) == (1, "verde")


def test_sem_a_fila_do_comandante_o_mostrador_fica_sem_leitura(bancos, tmp_path, monkeypatch):
    """R20: «nunca um zero por falta de ligação». Se a fila não puder ser lida, o mostrador diz isso em cinza e a Sala segue medindo."""
    from eldorado.motores.pilotos import interceptador

    monkeypatch.setattr(interceptador, "fila", lambda *_: 1 / 0)
    i, _ = _medir(bancos, tmp_path)
    assert (i["pi_interceptador"]["valor"], i["pi_interceptador"]["estado"]) == (None, "cinza") and "não pôde ser lida" in i["pi_interceptador"]["motivo"]


# --------------------------------------------------------------------------------- 5. o alarme da entrega parcial (R41)
def _revisa(raiz, diario) -> int:
    """O nó da passagem, sobre os dois bancos da pasta: quantos alarmes ele fecha."""
    return no_revisar_alarmes([], {"dados": str(raiz)}, SimpleNamespace(diario=diario))[0]["fechados"]


def test_o_alarme_da_entrega_parcial_fecha_quando_os_livros_tiveram_resposta(bancos, gravador, diario, tmp_path, monkeypatch):
    """A entrega recusada em 12/12 foi refeita inteira 26 minutos depois, e o alarme seguiu 12 dias aceso, cobrando os 26 livros. Fecha quando
    nenhum livro dela é mais devido, pela mesma conta que o abriu; sem a Biblioteca para conferir, segue aceso."""
    monkeypatch.chdir(tmp_path)
    b, c = bancos["biblioteca"], bancos["cerebro"]
    faltam = ["captacao-7", "op-bdda6f400ec9", *(f"L-{n:016x}" for n in range(11))]             # 13: a mensagem lista os 12 primeiros e «…»
    for x in ["L-entregue", *faltam]:
        _livro(b, x, "analise externa", 30)
    b.commit()
    _lote(tmp_path, "lote-x", "L-entregue", *faltam)

    def entrega(*livros):
        r = {"lote": "lote-x", "vereditos": [{"livro_id": x, "decisao": "descartar", "motivo": "não é edital"} for x in livros]}
        saida = analise_externa.importar(json.dumps(r), b, diario)
        assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
        return saida

    aceso = lambda: [m for (m,) in c.execute("SELECT mensagem FROM alarme WHERE fechado_em IS NULL")]  # noqa: E731
    assert "R41" in entrega("L-entregue")[0]["recusado"] and len(aceso()) == 1 and aceso()[0].endswith(f"{faltam[11]}…")
    assert _revisa(tmp_path, diario) == 0
    b.executemany("UPDATE livro SET situacao = 'excluido', justificativa_exclusao = 'fora' WHERE id = ?", [(x,) for x in faltam[:6]])
    b.executemany("UPDATE passaporte SET fase = 'arquivo' WHERE livro_id = ?", [(x,) for x in faltam[6:11]])
    b.commit()
    assert _revisa(tmp_path, diario) == 0                                                    # o último da lista ainda é devido
    entrega("L-entregue", *faltam[11:])                                                      # completa: os outros onze já saíram, sem veredito
    assert revisar(c) == [] and len(aceso()) == 1
    assert _revisa(tmp_path, diario) == 1
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok and aceso() == []


def test_a_parte_que_faltava_nao_apaga_a_recusa_da_entrega(bancos, gravador, diario, tmp_path, monkeypatch):
    """Recusada a entrega, nada dela entrou. O Claude também entrega por partes: se só a parte que faltava entra, os livros que vieram na
    recusada seguem sem resposta, e o alarme segue aceso até eles serem respondidos."""
    monkeypatch.chdir(tmp_path)
    b = bancos["biblioteca"]
    vieram, faltavam = ["L-1", "L-2", "L-3"], ["L-8", "L-9"]
    for x in vieram + faltavam:
        _livro(b, x, "analise externa", 30)
    b.commit()
    for nome, livros in {"lote-x": vieram + faltavam, "lote-x-parte-1": vieram, "lote-x-parte-2": faltavam}.items():
        _lote(tmp_path, nome, *livros)
    fecha = []
    for lote, livros in (("lote-x", vieram), ("lote-x-parte-2", faltavam), ("lote-x-parte-1", vieram)):
        r = {"lote": lote, "vereditos": [{"livro_id": x, "decisao": "descartar", "motivo": "não é edital"} for x in livros]}
        analise_externa.importar(json.dumps(r), b, diario)
        assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
        fecha.append(_revisa(tmp_path, diario))
    assert fecha == [0, 0, 1]


@pytest.mark.parametrize("fase", analise_externa.PENDENTES)
def test_o_livro_cobrado_segue_devido_em_qualquer_etapa_ate_a_resposta(bancos, diario, tmp_path, fase):
    """A conta da R41: o livro vivo em qualquer etapa sem decisão. «Pendente» não é resposta, nem a que veio antes da cobrança. O alarme de
    antes de 24/12/2026 só tem a mensagem, com os 12 primeiros livros."""
    b, c = bancos["biblioteca"], bancos["cerebro"]
    _livro(b, "L-1", fase, 30)
    c.execute("INSERT INTO alarme (gravidade, modulo, mensagem, aberto_em) VALUES ('media', 'analise-externa', 'veredito recusado (R41, nada parcial): "
              "entrega parcial do lote-2026-12-21: 7 veredito(s), faltam 13 livro(s): L-fora-do-banco, L-1…', ?)", (_ha(2),))
    _veredito(b, "L-1", 3)
    _veredito(b, "L-1", 1, "pendente")
    b.commit()
    c.commit()
    assert _revisa(tmp_path, diario) == 0
    _veredito(b, "L-1", 1)
    b.commit()
    assert _revisa(tmp_path, diario) == 1


# --------------------------------------------------------------------------------- 6. os fluxos do GitHub, um a um, e a idade do lote (R20, R33)
SISTEMA = {"arquivar", "ciente", "eldorado", "farol-resultados", "implantar", "painel", "qualidade", "vigia"}
OBSERVACAO = ("estudo-", "experimentar-", "leitura-dupla", "ponte-teste", "sombra-")


def _execucao(resultado: str | None, ha_h: float, minutos: int = 7, nome: str = "Painel") -> dict:
    return {"name": nome, "status": "completed" if resultado else "in_progress", "conclusion": resultado, "event": "schedule", "html_url": "u",
            "run_started_at": (T - timedelta(hours=ha_h, minutes=minutos)).isoformat(), "updated_at": _ha(ha_h)}


@pytest.fixture
def api(monkeypatch):
    """A API do GitHub de mentira: as respostas por fluxo (o resto, um sucesso) e os endereços pedidos."""
    pedidos, respostas = [], {}

    def responde(req, timeout=0):
        pedidos.append(req.full_url)
        fluxo = re.search(r"/actions/workflows/([\w-]+)\.yml/runs", req.full_url)
        runs = respostas.get(fluxo.group(1), [_execucao("success", 3)]) if fluxo else [_execucao("success", 0.1)] * 60
        if runs is None:
            raise OSError("a API não respondeu")
        return io.BytesIO(json.dumps({"workflow_runs": runs}).encode())

    monkeypatch.setenv("GITHUB_TOKEN", "chave-de-teste")
    monkeypatch.setenv("GITHUB_REPOSITORY", "dona/repositorio")
    monkeypatch.setattr("urllib.request.urlopen", responde)
    return SimpleNamespace(pedidos=pedidos, respostas=respostas)


def _nome(fluxo: str) -> str:
    return re.search(r"^name: (.+)$", Path(f".github/workflows/{fluxo}.yml").read_text(encoding="utf-8"), re.M).group(1)


def test_cada_fluxo_do_sistema_aparece_na_sala_com_o_resultado_dele(api):
    """Nas 60 últimas execuções de todos juntos o Vigia faltou em 86 das 114 medições de 24/12: parado ou em falha, nada acenderia. O estudo e
    a sombra ficam no mapa dos arquivos: a falha de um estudo pôs o Farol da página em atenção em 30 medições (R59)."""
    api.respostas.update({"vigia": [_execucao("failure", 2, 9, "nome antigo")], "arquivar": [], "ciente": None,
                          "eldorado": [_execucao(None, 0.1), _execucao("success", 4), *[_execucao("failure", h) for h in (5, 6, 7)]]})
    f = {x["nome"]: x for x in sala._github(T)}
    assert {_nome(x) for x in SISTEMA - {"arquivar", "ciente"}} <= set(f)                    # o nunca executado e o que não respondeu não a derrubam
    assert not {_nome(p.stem) for p in Path(".github/workflows").glob("*.yml") if p.name.startswith(OBSERVACAO)} & set(f)
    assert len(api.pedidos) == len(set(api.pedidos)) and all("/actions/workflows/" in u for u in api.pedidos)
    vigia, ciclo = f["Vigia"], f["Eldorado"]
    assert (vigia["conclusao"], vigia["ultima_conclusao"], vigia["idade_h"], vigia["duracao_min"]) == ("failure", "failure", 2.0, 9)
    assert (ciclo["situacao"], ciclo["conclusao"], ciclo["ultima_conclusao"], ciclo["duracao_min"]) == ("in_progress", None, "success", None)
    assert [x["conclusao"] for x in ciclo["ultimas"]] == [None, "success", "failure", "failure", "failure"]
    assert set(ciclo["ultimas"][0]) == {"situacao", "conclusao", "quando"}                   # o que a janela do fluxo mostra na página


def test_a_medicao_da_passagem_ve_a_falha_do_vigia_e_le_os_fluxos_uma_vez(api):
    """Em dezembro o Vigia saiu como «fluxo manual, sem execução recente» em 459 de 693 linhas da medição."""
    api.respostas["vigia"] = [_execucao("failure", 2)]
    ev = medicao.evidencias(T)
    assert ev[".github/workflows/vigia.yml"] == (False, "última execução: failure") and ev[".github/workflows/qualidade.yml"][0] is True
    assert len(api.pedidos) == len(set(api.pedidos))


def test_a_idade_do_lote_e_a_da_geracao(bancos, tmp_path):
    """A data do arquivo é a da cópia do repositório, sempre nova: em 61 dias o mostrador nunca passou de 3,5 h. Com a fila do Chrome vazia não
    há lote a gerar, e a idade do último não é falha (R59)."""
    _livro(bancos["biblioteca"], "L-1", "analise externa")
    estado = lambda: (lambda x: (x["valor"], x["estado"]))(_medir(bancos, tmp_path)[0]["al_externa"])  # noqa: E731
    for horas, cor in ((30, "verde"), (60, "amarelo"), (130, "vermelho")):
        _lote(tmp_path, "lote-2026-12-19", "L-1", ha_h=horas)
        assert estado() == (horas, cor)
    bancos["biblioteca"].execute("UPDATE passaporte SET fase = 'farol'")
    assert estado() == (130, "verde")
    (tmp_path / "verificacao/lotes/lote-2026-12-20.json").write_text('{"livros": []}', encoding="utf-8")       # sem a hora da geração: sem leitura
    assert estado() == (None, "cinza")
