"""A manutenção de 24/12/2026 na Sala de controle: o mostrador acende pela falha que mede, e só por ela.

1. A espera pelo Claude no Chrome é operação, nunca falha (R59): o último veredito, os lotes sem retorno e a fila dele tiravam a etapa do
   verde e entravam na conta dos «livros parados». O livro guardado de outro estado (R70) não vai ao lote e não deixa o lote sem retorno."""

import json
from datetime import datetime, timedelta, timezone

from eldorado.base.painel import sala

T = datetime.now(timezone.utc).replace(microsecond=0)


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
