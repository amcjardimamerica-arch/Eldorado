"""Os modelos em lote do Cérebro: medidos em ordem cronológica e usados só onde discernem melhor que o contínuo."""

import random

import pytest

from eldorado.base.cerebro import lote


def casos(n, sinal=True):
    r = random.Random(3)
    saida = []
    for i in range(n):
        v = r.random() < 0.5
        x = {"motor=a": 1.0 if (v if sinal else r.random() < 0.5) else 0.0, "ruido": r.random()}
        saida.append((f"2026-{i:05d}", "acao", x, v))
    return saida


def test_lote_aprende_o_sinal_e_recusa_poucos_casos():
    pytest.importorskip("sklearn")
    c = casos(200)
    m = lote.treinar([x for *_, x, _ in c], [v for *_, v in c])
    assert m is not None and m.discernimento > 0.9 and m.nota({"motor=a": 1.0, "ruido": 0.5}) > 0.5
    assert lote.treinar([x for *_, x, _ in c[:10]], [v for *_, v in c[:10]]) is None  # poucos casos: fica o contínuo


def test_o_lote_que_perde_so_e_medido_de_novo_depois_de_6_horas(monkeypatch):
    """24/12/2026: eram 24 treinos em cada passagem (55 s com a máquina ocupada) para um modelo que não era usado em nenhuma pergunta.
    Onde o contínuo vence, a medida (com a hora dela) vale por 6 horas; onde o lote vence, ele aprende em todas as passagens."""
    from datetime import datetime, timedelta, timezone

    from eldorado.base.cerebro.rede import RedeNeural
    c, treinos, forca = casos(200), [], [0.6]
    monkeypatch.setattr(lote, "treinar", lambda xs, ys: treinos.append(len(xs)) or (lote.Lote(None, forca[0], len(xs)) if xs else None))

    def passagem(anterior=None):
        rede = RedeNeural()
        for _, p, x, v in c:
            rede.p[p].aprender_de(x, v)
        treinos.clear()
        rede.lote = lote.comparar_e_ligar(rede, c, anterior)
        return rede, treinos.count(200)
    primeira, n = passagem()
    assert n == 1 and primeira.lote["acao"]["usa"] == "contínuo"
    segunda, n = passagem(primeira)
    assert n == 0 and segunda.lote["acao"] == primeira.lote["acao"] and segunda.p["acao"].lote is None
    segunda.lote["acao"] = {**segunda.lote["acao"], "medido_em": (datetime.now(timezone.utc) - timedelta(hours=lote.REVER_H, minutes=1)).isoformat()}
    forca[0] = 0.9999                                                       # seis horas depois, o lote passou a discernir melhor
    terceira, n = passagem(segunda)
    assert n == 1 and terceira.lote["acao"]["usa"] == "lote" and terceira.p["acao"].lote is not None
    assert passagem(terceira)[1] == 1                                       # o que está em uso aprende sempre


def test_o_treino_do_lote_usa_um_fio_de_algebra(monkeypatch):
    """24/12/2026: com 4 fios, cada conta pequena esperava os 4 (43 s de processador em vez de 8), e mais ainda com a máquina ocupada."""
    pytest.importorskip("sklearn")
    import sklearn.metrics
    from threadpoolctl import threadpool_info

    def fios():
        return {x["num_threads"] for x in threadpool_info() if x["user_api"] == "blas"}
    antes, durante, medir = fios(), [], sklearn.metrics.roc_auc_score
    monkeypatch.setattr(sklearn.metrics, "roc_auc_score", lambda *a: durante.append(fios()) or medir(*a))
    c = casos(200)
    assert lote.treinar([x for *_, x, _ in c], [v for *_, v in c]) and durante == [{1}] and fios() == (antes or fios())


def test_compara_e_liga_so_onde_discerne_melhor():
    pytest.importorskip("sklearn")
    from eldorado.base.cerebro.rede import RedeNeural

    rede = RedeNeural()
    c = casos(200)
    for _, p, x, v in c:
        rede.p[p].aprender_de(x, v)
    relato = lote.comparar_e_ligar(rede, c)
    assert relato["acao"]["usa"] in ("lote", "contínuo") and relato["oportunidade"]["lote"] == "poucos casos"
    assert (rede.p["acao"].lote is not None) == (relato["acao"]["usa"] == "lote")


# ---- 29/10/2026 (titular): a etapa 5 do Cartório leva TODA a fila ao Chrome (o lote de 40 por dia deixava 146 parados)
def _fila(gravador, n, prefixo="A"):
    from test_linha_cartorio import livro

    eventos = []
    for i in range(n):
        eventos += livro(f"{prefixo}{i:03d}", "analise externa")
    assert gravador.aplicar(eventos).ok


def test_a_gerar_lote_sem_limite_leva_todos(gravador, bancos):
    from datetime import date

    from eldorado.base.cartorio.analise_externa import gerar_lote

    _fila(gravador, 60)
    assert len(gerar_lote(bancos["biblioteca"], date(2026, 10, 29))["livros"]) == 60


def test_b_o_limite_vem_da_configuracao(gravador, bancos, tmp_path):
    from datetime import date

    from eldorado.base.cartorio.analise_externa import atualizar_lote_do_dia, config_analise_externa, gerar_lote

    _fila(gravador, 60)
    (tmp_path / "cartorio.toml").write_text("[analise_externa]\nmaximo_lote = 40\ntamanho_parte = 50\n", encoding="utf-8")
    cfg = config_analise_externa(tmp_path / "cartorio.toml")
    assert cfg["maximo_lote"] == 40 and len(gerar_lote(bancos["biblioteca"], date(2026, 10, 29), cfg["maximo_lote"])["livros"]) == 40
    assert atualizar_lote_do_dia(bancos["biblioteca"], tmp_path / "lotes", date(2026, 10, 29), cfg=cfg)["livros"] == 40
    (tmp_path / "zero.toml").write_text("[analise_externa]\nmaximo_lote = 0\n", encoding="utf-8")
    assert config_analise_externa(tmp_path / "zero.toml")["maximo_lote"] is None  # 0 = todos
    assert config_analise_externa(tmp_path / "nao-existe.toml")["maximo_lote"] is None  # ausente = todos


def test_c_o_lote_e_regerado_quando_a_fila_muda(gravador, bancos, diario, tmp_path):
    import json
    from datetime import date
    from functools import partial

    from test_linha_cartorio import aplicar

    from eldorado.base.cartorio.analise_externa import atualizar_lote_do_dia
    from eldorado.base.cartorio.analise_externa import importar as _imp
    importar = partial(_imp, exigir_completo=False)  # R41: a conferência do lote completo tem trava própria (test_entrega_completa)

    _fila(gravador, 5)
    b, pasta, dia, cfg = bancos["biblioteca"], tmp_path / "lotes", date(2026, 10, 29), {"maximo_lote": None, "tamanho_parte": 50}
    r = atualizar_lote_do_dia(b, pasta, dia, cfg=cfg)
    assert r["mudou"] and r["livros"] == 5
    assert not atualizar_lote_do_dia(b, pasta, dia, cfg=cfg)["mudou"]  # nada mudou: não regrava
    r = atualizar_lote_do_dia(b, pasta, dia, saiu={"A001"}, cfg=cfg)  # um livro saiu da etapa
    ids = [x["livro_id"] for x in json.loads((pasta / "lote-2026-10-29.json").read_text())["livros"]]
    assert r["mudou"] and "A001" not in ids and len(ids) == 4
    # o livro com veredito que continua na etapa (faltam itens) vai ao fim, marcado como retorno
    from test_linha_cartorio import VALORES, livro

    assert gravador.aplicar(livro("R000", "analise externa", itens=[k for k in VALORES if k not in ("Anexos", "Prazo de recurso")])).ok
    importar(json.dumps({"lote": "lote-2026-10-29", "vereditos": [{"livro_id": "R000", "decisao": "valido"}]}), b, diario)
    aplicar(gravador, tmp_path)
    atualizar_lote_do_dia(b, pasta, dia, cfg=cfg)
    livros = json.loads((pasta / "lote-2026-10-29.json").read_text())["livros"]
    # 04/11/2026 (titular: depois da verificação não fica pendência): o livro validado pelo Chrome com itens faltando não
    # volta ao lote como retorno — sai da fila (ao Farol com prazo aberto; ao arquivo sem prazo)
    assert "R000" not in {x["livro_id"] for x in livros} and not any(x.get("retorno") for x in livros)
    todos = {x["livro_id"] for x in json.loads((pasta / "lote-2026-10-29.json").read_text())["livros"]}
    r = atualizar_lote_do_dia(b, pasta, dia, saiu=todos, cfg=cfg)  # a etapa vazia
    assert r["lote"] is None and not (pasta / "lote-2026-10-29.json").exists()


def test_d_as_partes_somam_o_total_sem_repetir(gravador, bancos, tmp_path):
    import json
    from datetime import date

    from eldorado.base.cartorio.analise_externa import atualizar_lote_do_dia

    _fila(gravador, 120)
    pasta = tmp_path / "lotes"
    r = atualizar_lote_do_dia(bancos["biblioteca"], pasta, date(2026, 10, 29), cfg={"maximo_lote": None, "tamanho_parte": 50})
    assert r["partes"] == ["lote-2026-10-29-parte-1", "lote-2026-10-29-parte-2", "lote-2026-10-29-parte-3"]
    completo = [x["livro_id"] for x in json.loads((pasta / "lote-2026-10-29.json").read_text())["livros"]]
    partes = [[x["livro_id"] for x in json.loads((pasta / f"{n}.json").read_text())["livros"]] for n in r["partes"]]
    assert [len(p) for p in partes] == [50, 50, 20] and sum(partes, []) == completo and len(set(completo)) == 120
    # a fila encolhe para 40: as partes somem (o arquivo completo fica)
    r = atualizar_lote_do_dia(
        bancos["biblioteca"], pasta, date(2026, 10, 29), saiu=set(completo[40:]), cfg={"maximo_lote": None, "tamanho_parte": 50}
    )
    assert r["partes"] == [] and not list(pasta.glob("*-parte-*.json")) and (pasta / "lote-2026-10-29.json").exists()


def test_e_importar_aceita_o_veredito_de_uma_parte(gravador, bancos, diario):
    import json
    from functools import partial

    from eldorado.base.cartorio.analise_externa import importar as _imp
    importar = partial(_imp, exigir_completo=False)  # R41: a conferência do lote completo tem trava própria (test_entrega_completa)

    _fila(gravador, 2)
    r = importar(
        json.dumps({"lote": "lote-2026-10-29-parte-2", "vereditos": [{"livro_id": "A001", "decisao": "descartar", "motivo": "não é edital"}]}),
        bancos["biblioteca"],
        diario,
    )
    assert r == [{"livro": "A001", "descartado": True}]


# ---- 30/10/2026 (titular: a verificação definitiva): a triagem aprendida do Chrome e os lotes que acompanham a fila
def _vazios(gravador, n, prefixo):
    from test_linha_cartorio import livro

    ev = []
    for i in range(n):
        lid = f"{prefixo}{i:03d}"
        e = livro(lid, "analise externa")
        for x in e:
            if x.tipo == "livro.criado":
                x.dados.update(titulo=lid, link_oficial=None, link_divulgacao=None)
        ev += e
    assert gravador.aplicar(ev).ok


def test_f_g_h_a_triagem_aprendida(gravador, bancos, diario, tmp_path):
    import json
    from functools import partial

    from test_linha_cartorio import aplicar

    from eldorado.base.cartorio.analise_externa import PREFIXO_TRIAGEM, aplicar_triagem, triagem_aprendida
    from eldorado.base.cartorio.analise_externa import importar as _imp
    importar = partial(_imp, exigir_completo=False)  # R41: a conferência do lote completo tem trava própria (test_entrega_completa)

    b, cfg = bancos["biblioteca"], {"triagem_precisao_minima": 0.95, "triagem_minimo_vereditos": 20}
    _vazios(gravador, 20, "V")
    importar(
        json.dumps({"lote": "x", "vereditos": [{"livro_id": f"V{i:03d}", "decisao": "descartar", "motivo": "vazio"} for i in range(20)]}), b, diario
    )
    aplicar(gravador, tmp_path)
    tri = triagem_aprendida(b, cfg)
    assert tri["vazio (só o identificador, sem link)"]["ativo"] and tri["vazio (só o identificador, sem link)"]["vereditos"] == 20
    _vazios(gravador, 3, "N")  # (f) os novos não vão ao Chrome
    assert sorted(aplicar_triagem(b, diario, cfg)) == ["N000", "N001", "N002"]
    aplicar(gravador, tmp_path)
    assert all(r[0].startswith(PREFIXO_TRIAGEM) for r in b.execute("SELECT motivo FROM veredito WHERE livro_id LIKE 'N%'"))
    assert triagem_aprendida(b, cfg)["vazio (só o identificador, sem link)"]["vereditos"] == 20  # (g) não se reforça
    assert not triagem_aprendida(b, {**cfg, "triagem_precisao_minima": 1.01})["vazio (só o identificador, sem link)"]["ativo"]  # (h)


def test_i_os_lotes_de_dias_anteriores_saem(gravador, bancos, tmp_path):
    from datetime import date

    from eldorado.base.cartorio.analise_externa import atualizar_lote_do_dia

    _fila(gravador, 3)
    pasta = tmp_path / "lotes"
    pasta.mkdir()
    # 03/11/2026 (R42, para a R41): os lotes ficam 7 dias — o veredito que o Chrome devolve depois precisa do lote que recebeu
    for n in ("lote-2026-10-20.json", "lote-2026-10-22-parte-1.json", "lote-2026-10-28.json", "lote-2026-10-29-parte-1.json"):
        (pasta / n).write_text('{"livros": []}')
    atualizar_lote_do_dia(bancos["biblioteca"], pasta, date(2026, 10, 30), cfg={"maximo_lote": None, "tamanho_parte": 50})
    assert sorted(f.name for f in pasta.glob("*.json")) == ["lote-2026-10-28.json", "lote-2026-10-29-parte-1.json", "lote-2026-10-30.json"]
