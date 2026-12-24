"""A manutenção de 24/12/2026 no Cartório: o que fazia o livro certo perder o prazo, a estrela ou a vida.

1. A data sem ano é data em qualquer dia do ano (R46): «27 de fevereiro» era contestado como «não tem data», e a oportunidade aberta de
   2027 perdia o prazo e a estrela. As que foram contestadas por isso voltam a valer, uma vez.
2. O livro que o Claude no Chrome descartou não volta à vida quando o prazo passa (R11, R39).
3. Unir nunca apaga a oportunidade (R22): dois passos da mesma passagem uniam o par nos dois sentidos, e nenhum dos livros ficava vivo.
4. A preposição «para» não é o estado do Pará: o chamamento de Goiânia saía do lote do Chrome como de outro estado.
5. O resultado não sai antes de a inscrição acabar (R31): a data era do ato vizinho do Diário, ou de outra edição."""

from datetime import date, timedelta
from types import SimpleNamespace

from test_linha_cartorio import AGORA, livro

from eldorado.base.cartorio import auditoria, identidade
from eldorado.base.nucleo.eventos import Diario, criar, ler

HOJE = date(2026, 12, 24)
NOTICIA = "publicado em 18/12/2026: inscrições até 27 de fevereiro"            # a data do documento dá o ano: fevereiro de 2027
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()


def _certidao(lid: str, item: str, valor: str, situacao: str = "comprovado", fase: str = "certificacao", trecho: str | None = None):
    return criar("certidao.gravada", "t", {"livro_id": lid, "item": item, "valor": valor, "trecho": trecho or valor, "pagina": 1, "fase": fase,
                                           "situacao": situacao, "em": AGORA}, AGORA)


def _sem(eventos, *itens):
    return [e for e in eventos if e.dados.get("item") not in itens]


# --------------------------------------------------------------------------------- 1. a data sem ano
def test_a_data_sem_ano_e_data_em_qualquer_dia_do_ano():
    d, recusadas = date(2028, 1, 1), []
    while d.year == 2028:
        for v in (f"até {d.day} de {MESES[d.month - 1]}", f"até {d.day:02d}/{d.month:02d}"):
            recusadas += [v] if any(auditoria.conferir_certidao(i, v) for i in ("Prazo de inscrição", "Resultado")) else []
        d += timedelta(1)
    assert recusadas == []
    assert auditoria.conferir_certidao("Prazo de inscrição", "conforme o edital") == "não tem data"
    assert auditoria.conferir_certidao("Resultado", "será divulgado no site") == "não tem data nem prazo"


def test_a_certidao_que_a_regua_errada_contestou_volta_a_valer(gravador, bancos, diario, tmp_path):
    """Volta a que só caiu por «não tem data»; a que a certidão validada desmente e a do livro excluído ficam como estão."""
    b, evs = bancos["biblioteca"], []
    for lid in ("VOLTA", "DESMENTIDA", "FORA", "OUTRA"):
        evs += _sem(livro(lid, "analise externa"), "Prazo de inscrição", "Resultado")
    evs += [_certidao("VOLTA", "Prazo de inscrição", "até 27 de fevereiro", "contestado", trecho=NOTICIA),
            _certidao("VOLTA", "Resultado", "12 de março", "contestado"),
            _certidao("DESMENTIDA", "Prazo de inscrição", "até 27 de fevereiro", "contestado"),
            _certidao("DESMENTIDA", "Prazo de inscrição", "até 15/01/2027", fase="verificacao externa"),
            _certidao("FORA", "Prazo de inscrição", "até 27 de fevereiro", "contestado"),
            _certidao("OUTRA", "Prazo de inscrição", "até 20 de novembro", "contestado"),                  # essa caiu por outra razão
            criar("livro.excluido_logicamente", "t", {"id": "FORA", "justificativa_exclusao": "descartado", "atualizado_em": AGORA}, AGORA)]
    evs += [criar("livro.decupado", "t", {"livro_id": i, "validacao": "aprovado", "validado_em": "2099-01-01T00:00:00+00:00"}, AGORA)
            for i in ("VOLTA", "DESMENTIDA", "FORA", "OUTRA")]                                              # todos já conferidos hoje
    assert gravador.aplicar(evs).ok
    assert {k: len(v) for k, v in auditoria.a_reabrir(b).items()} == {"VOLTA": 2}
    assert auditoria.pendentes(b) == {"VOLTA"}                                                             # só ele é conferido de novo
    res = list(auditoria.auditar(b, HOJE, {"VOLTA", "DESMENTIDA", "OUTRA"}))
    assert {r.livro: r.dados["situacao_prazo"] for r in res} == {"VOLTA": "aberta", "DESMENTIDA": "aberta", "OUTRA": "sem prazo"}
    auditoria.aplicar(res, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    valem = {tuple(r) for r in b.execute("SELECT livro_id, valor FROM certidao WHERE item IN ('Prazo de inscrição', 'Resultado') AND situacao = 'comprovado'")}
    assert valem == {("VOLTA", "até 27 de fevereiro"), ("VOLTA", "12 de março"), ("DESMENTIDA", "até 15/01/2027")}
    assert auditoria.a_reabrir(b) == {}                                                                    # uma vez só


# --------------------------------------------------------------------------------- 2. o descartado continua descartado
def _fora(lid: str, motivo: str = "descartado na análise externa: é notícia de evento", decisao: str | None = "descartar"):
    evs = [criar("livro.excluido_logicamente", "t", {"id": lid, "justificativa_exclusao": motivo, "atualizado_em": AGORA}, AGORA)]
    return evs + ([criar("veredito.gravado", "t", {"livro_id": lid, "origem": "chrome", "decisao": decisao, "em": AGORA}, AGORA)] if decisao else [])


def _ficha(lid: str, fim: str, situacao: str = "aberta"):
    return criar("livro.datas", "t", {"livro_id": lid, "inscricao_inicio": None, "inscricao_fim": fim, "situacao_prazo": situacao}, AGORA)


def test_o_descartado_nao_volta_quando_o_prazo_passa(gravador, bancos, diario, tmp_path):
    b, evs = bancos["biblioteca"], []
    for lid in ("VIVO", "DESCARTADO"):
        evs += [*livro(lid, "analise externa"), _ficha(lid, "2026-12-20")]
    evs += [*_fora("DESCARTADO"), *livro("NO_ARQUIVO", "arquivo"), _ficha("NO_ARQUIVO", "2099-11-30"), *_fora("NO_ARQUIVO")]
    assert gravador.aplicar(evs).ok
    assert auditoria.arquivar_encerrados(b, diario, HOJE) == 1
    assert auditoria.devolver_abertas_do_arquivo(b, diario) == 0                                            # nem com o prazo ainda aberto
    b.row_factory = None
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert dict(b.execute("SELECT id, situacao FROM livro").fetchall()) == {"VIVO": "aguardando", "DESCARTADO": "excluido", "NO_ARQUIVO": "excluido"}
    assert dict(b.execute("SELECT livro_id, fase FROM passaporte").fetchall()) == {"VIVO": "arquivo", "DESCARTADO": "analise externa", "NO_ARQUIVO": "arquivo"}


def test_o_descartado_que_ja_tinha_voltado_volta_a_decisao(gravador, bancos, diario, tmp_path):
    """Volta o que o Chrome descartou por último e o que a titular mandou retirar; o que o Chrome deu por encerrado depois, o que chegou
    ao arquivo por outro caminho e o do catálogo (R44) ficam."""
    b, evs = bancos["biblioteca"], []
    casos = {"CHROME": ("descartar", auditoria.PRAZO_ENCERROU), "TITULAR": (None, auditoria.PRAZO_ENCERROU),
             "ENCERRADO": ("encerrada", auditoria.PRAZO_ENCERROU), "OUTRO_CAMINHO": ("descartar", "nova edição"),
             "captacao-9": ("descartar", auditoria.PRAZO_ENCERROU)}
    for lid, (decisao, motivo) in casos.items():
        evs += [*livro(lid, "preparacao"), *_fora(lid, "aviso de licitação — retirado do Farol com a autorização da titular" if lid == "TITULAR" else "x", decisao),
                criar("livro.passagem", "t", {"livro_id": lid, "de": "preparacao", "para": "arquivo", "em": "2026-12-21T00:00:00+00:00",
                                              "autorizado_por": "regencia", "motivo": motivo}, AGORA),
                criar("livro.situacao", "t", {"id": lid, "situacao": "aguardando", "atualizado_em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok
    assert auditoria.devolver_ao_descarte(b, diario) == 2
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert {r[0] for r in b.execute("SELECT id FROM livro WHERE situacao = 'excluido'")} == {"CHROME", "TITULAR"}
    assert auditoria.devolver_ao_descarte(b, diario) == 0                                                   # uma vez só


# --------------------------------------------------------------------------------- 3. a oportunidade nunca fica sem livro vivo
def _vivos(b):
    return {r[0] for r in b.execute("SELECT id FROM livro WHERE situacao NOT IN ('excluido', 'unido')")}


def _uniao(fica: str, unido: str, em: str = "2026-12-13T20:42:11+00:00"):
    return [criar("livro.unido", "t", {"livro_que_fica": fica, "livro_unido": unido, "em": em, "motivo": "o mesmo edital"}, AGORA),
            criar("livro.situacao", "t", {"id": unido, "situacao": "unido", "atualizado_em": AGORA}, AGORA)]


def test_dois_passos_da_passagem_nao_unem_o_par_nos_dois_sentidos(gravador, bancos, diario, tmp_path):
    b = bancos["biblioteca"]
    assert gravador.aplicar([e for i in "ABCD" for e in livro(i, "analise externa")]).ok
    assert identidade.unir(b, diario, "A", "B", "a identidade") is True
    assert identidade.unir(b, diario, "B", "A", "o Comandante, 16 segundos depois") is False                 # B já é A nesta passagem
    assert identidade.unir(b, diario, "B", "C", "outro passo") is True                                      # vai a quem ficou: A
    assert identidade.unir(b, diario, "D", "C", "outro destino") is False                                   # C já tem destino
    assert identidade.unir(b, Diario(tmp_path / "outra"), "D", "C", "outra passagem") is True               # a guarda é da passagem
    evs = list(ler(tmp_path / "eventos"))
    assert [(e.dados["livro_que_fica"], e.dados["livro_unido"]) for e in evs if e.tipo == "livro.unido"] == [("A", "B"), ("A", "C")]
    assert gravador.aplicar(evs).ok
    assert _vivos(b) == {"A", "D"}
    assert identidade.quem_ficou("X", {"X": "Y", "Y": "Z"}, {"Y"}) == "Y"                                    # para no primeiro livro vivo
    assert identidade.quem_ficou("X", {"X": "Y", "Y": "X"}, set()) == "Y"                                    # e nunca dá voltas


def test_a_oportunidade_que_ficou_sem_livro_volta_com_o_melhor(gravador, bancos, tmp_path):
    """O prêmio aberto até 29/01/2027 sumiu assim. Volta um livro por grupo, visto pela busca e pelo índice; o grupo descartado pelo
    Chrome e o que tem um livro excluído já tiveram a sua decisão."""
    from eldorado.base.cartorio.indice import Indice
    from eldorado.base.missao.oportunidades import MissaoOportunidades
    from eldorado.base.nucleo.contratos import Achado
    from eldorado.motores.pilotos.interceptador import fila

    b, evs = bancos["biblioteca"], []
    for i, fase in (("A", "arquivo"), ("B", "preparacao"), ("C", "arquivo"), ("D", "arquivo"), ("E", "arquivo"), ("F", "arquivo"), ("G", "arquivo"), ("H", "arquivo")):
        evs += livro(i, fase, itens=["Objeto"])
    for x, y in ("AB", "CD", "EF"):                                                                         # unidos nos dois sentidos
        evs += [*_uniao(x, y), *_uniao(y, x, "2026-12-13T20:42:27+00:00")]
    evs += [*_uniao("G", "H"), criar("livro.excluido_logicamente", "t", {"id": "G", "justificativa_exclusao": "x", "atualizado_em": AGORA}, AGORA),
            criar("veredito.gravado", "t", {"livro_id": "D", "origem": "chrome", "decisao": "valido", "em": AGORA}, AGORA),
            criar("veredito.gravado", "t", {"livro_id": "F", "origem": "chrome", "decisao": "descartar", "em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok and _vivos(b) == set()
    d = Diario(tmp_path / "passagem")
    r = identidade.no_unir_repetidos([], {"dados": str(tmp_path)}, SimpleNamespace(diario=d))
    assert r[0]["voltaram_a_vida"] == 2
    assert gravador.aplicar(list(ler(tmp_path / "passagem"))).ok
    assert _vivos(b) == {"B", "D"}                                                                          # o da esteira; o dado por válido
    assert dict(b.execute("SELECT id, situacao FROM livro WHERE id IN ('B', 'D')").fetchall()) == {"B": "em trabalho", "D": "aguardando"}
    assert identidade.sem_livro_vivo(b) == []
    assert [lv.id for lv in fila(b, "2026-12-24")] == ["B"]
    a = Achado(id="x", motor="m", encontrado_em="2026-12-24", titulo="outro título", link_divulgacao="https://ex.org/1", dados={})
    m = SimpleNamespace(chave=lambda _a: b.execute("SELECT chave FROM livro WHERE id = 'A'").fetchone()[0], portao=MissaoOportunidades().portao)
    assert Indice(b, m, d).resolver(a)[:2] == ("B", False)                                                  # o achado do unido vai ao vivo


# --------------------------------------------------------------------------------- 4. «para» não é o Pará
def test_a_preposicao_para_nao_e_o_estado_do_para():
    from eldorado.base.cartorio.localizacao import _uf_de, provas
    for t in ("Goiânia ou até 80 km da sede; vagas exclusivas para idosos", "Fundo Baobá para Equidade Racial", "estado de conservação próprio para uso"):
        assert _uf_de(t) is None, t
    for t in ("Pará", "PARÁ", "Estado do Pará", "ESTADO DO PARA", "município de Belém do Pará", "Belém/PA", "PA", "Barcarena (PA)"):
        assert _uf_de(t) == "PA", t
    assert _uf_de("Goiás") == "GO" and _uf_de("projetos para o estado de Goiás") == "GO"
    assert provas({"territorio": "vagas exclusivas para idosos", "oficial": "https://www.goiania.go.gov.br/x.pdf"})["uf"] == "GO"
    assert provas({"orgao": "Secretaria de Estado de Políticas para as Mulheres"}).get("uf") is None
    for ter in ("municípios do Pará", "Belém, Pará", "Belém — Pará"):                                      # com o acento, o nome vale em qualquer lugar
        assert provas({"territorio": ter})["uf"] == "PA", ter
    assert provas({"orgao": "Secretaria de Estado de Cultura — Pará"})["uf"] == "PA"


def test_o_livro_que_virou_para_pela_preposicao_e_corrigido(gravador, bancos):
    """O chamamento de Goiânia volta a GO e o programa de fora do país deixa de ser PA; o que é mesmo do Pará fica."""
    from eldorado.base.cartorio.localizacao import correcoes
    b, evs = bancos["biblioteca"], []
    casos = {"GOIANIA": ("Prefeitura de Goiânia", "vagas exclusivas para idosos", "https://www.goiania.go.gov.br/do.pdf"),
             "MUNDO": ("Rainforest Trust", "Brasil e outros países, para proteção de áreas", "https://www.rainforesttrust.org/apply"),
             "BELEM": ("Instituto da Amazônia", "todo o Brasil, com sede em Belém do Pará", "https://instituto.org.br/e.pdf")}
    for lid, (orgao, territorio, link) in casos.items():
        evs += [e for e in livro(lid, "analise externa") if e.tipo != "livro.criado" and e.dados.get("item") != "Território"]
        evs.insert(0, criar("livro.criado", "t", {"id": lid, "missao": "oportunidades", "chave": f"k{lid}", "titulo": f"Edital {lid}", "orgao": orgao, "uf": "PA",
                                                  "link_oficial": link, "estrela": "sem", "selo_livro": "sem", "informacoes_validadas": 0,
                                                  "situacao": "em trabalho", "criado_em": AGORA, "atualizado_em": AGORA}, AGORA))
        evs.append(_certidao(lid, "Território", territorio))
    assert gravador.aplicar(evs).ok
    assert {c["livro_id"]: c["uf"] for c in correcoes(b) if "uf" in c} == {"GOIANIA": "GO", "MUNDO": "BR"}


# --------------------------------------------------------------------------------- 5. o resultado de outro ato
def test_o_resultado_anterior_ao_fim_da_inscricao_nao_e_do_edital(gravador, bancos, diario, tmp_path):
    b, evs = bancos["biblioteca"], []
    for lid in ("VIZINHO", "DEPOIS", "CHROME", "SEMANO"):
        evs += _sem(livro(lid, "analise externa"), "Prazo de inscrição", "Resultado")
        evs += [_certidao(lid, "Prazo de inscrição", "até 06/01/2027", trecho="Publicado em 01/12/2026: inscrições até 06/01/2027")]
    evs += [_certidao("VIZINHO", "Resultado", "15/03/2027"),                                               # a boa, lida antes
            _certidao("VIZINHO", "Resultado", "05/04/2023"),                                               # a do ato vizinho, mais recente
            _certidao("DEPOIS", "Resultado", "15/03/2027"),
            _certidao("CHROME", "Resultado", "resultado preliminar em 10/12/2026", fase="verificacao externa"),    # o edital por rodadas
            _certidao("SEMANO", "Resultado", "4 de dezembro", trecho="publicado em 01/12/2026: resultado em 4 de dezembro")]
    assert gravador.aplicar(evs).ok
    res = {r.livro: r for r in auditoria.auditar(b, HOJE)}
    assert {k: r.dados["resultado_em"] for k, r in res.items()} == {"VIZINHO": "2027-03-15", "DEPOIS": "2027-03-15", "CHROME": "2026-12-10", "SEMANO": None}
    assert {k for k, r in res.items() if r.contestadas} == {"VIZINHO"}
    auditoria.aplicar(list(res.values()), diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    valem = [tuple(r) for r in b.execute("SELECT livro_id, valor FROM certidao WHERE item = 'Resultado' AND situacao = 'comprovado' ORDER BY id")]
    assert valem == [("VIZINHO", "15/03/2027"), ("DEPOIS", "15/03/2027"), ("CHROME", "resultado preliminar em 10/12/2026"), ("SEMANO", "4 de dezembro")]
    assert auditoria.a_reabrir(b) == {}                                                                    # contestada uma vez, não volta


def test_o_item_do_resultado_de_outro_ato_volta_a_faltar(gravador, bancos):
    b = bancos["biblioteca"]
    evs = _sem(livro("SO", "analise externa"), "Prazo de inscrição", "Resultado") + [_certidao("SO", "Prazo de inscrição", "até 06/01/2027"),
                                                                                    _certidao("SO", "Resultado", "31 de dezembro de 2010")]
    assert gravador.aplicar(evs).ok
    r = next(iter(auditoria.auditar(b, HOJE)))
    assert r.dados["resultado_em"] is None and len(r.dados["_contestar"]) == 1 and "de outro ato" in r.contestadas[0]
