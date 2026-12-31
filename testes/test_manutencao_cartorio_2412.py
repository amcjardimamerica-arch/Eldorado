"""A manutenção de 24/12/2026 no Cartório: o que fazia o livro certo perder o prazo, a estrela ou a vida.

1. A data sem ano é data em qualquer dia do ano (R46): «27 de fevereiro» era contestado como «não tem data», e a oportunidade aberta de
   2027 perdia o prazo e a estrela. As que foram contestadas por isso voltam a valer, uma vez.
2. O livro que o Claude no Chrome descartou não volta à vida quando o prazo passa (R11, R39).
3. Unir nunca apaga a oportunidade (R22): dois passos da mesma passagem uniam o par nos dois sentidos, e nenhum dos livros ficava vivo.
4. A preposição «para» não é o estado do Pará: o chamamento de Goiânia saía do lote do Chrome como de outro estado.
5. O resultado não sai antes de a inscrição acabar (R31): a data era do ato vizinho do Diário, ou de outra edição.
6. O título genérico só se liga pelo link (R22): o «Edital de Chamamento Público nº 001/2026» de Alto Horizonte e o de Cristalina entravam no
   livro de outra cidade, e ninguém os via. A página que o Claude descartou não renasce com outro órgão ou estado.
7. A edição do Diário não é o documento do edital (R25): o livro da UPA Guanabara tinha engolido a Central de Libras e as vagas para idosos.
8. A certidão sem o dado («Resultado» = «Resultado», «Não informado», «R$ 1» de «cada R$ 1 investido») não entra como prova (R31): uma em cada
   cinco das que vinham dos motores e da IA era gravada, contestada e gravada de novo.
9. Quem leu o edital responde com palavras (R10, R11): «Dedução de até 6% do IR» é o valor que o edital dá. A régua de formato jogava fora a
   resposta do Claude no Chrome, e 65 livros do Farol estavam em prata com o checklist completo.
10. O endereço oficial que o Claude no Chrome achou não se perde (R02, R10): a certidão guarda onde o item foi lido, a divulgação não fica
   como link oficial quando o edital está nos itens, e o livro encerrado guarda o site do financiador (163 o perdiam).
11. A leitura do edital pelo Claude vale mais que a certidão antiga (R31): sem o número do documento, ela perdia para a do sistema anterior.
   O credenciamento da SEMAD-GO, aberto por tempo indeterminado, estava no arquivo; e a tela mostra o órgão que o edital diz (R40).
12. A oportunidade aparece onde o edital diz que ela vale (R31, R40): dez abertas para todo o país estavam no mapa como de São Paulo, do Acre
   ou do Pará, o estado da página em que o motor as achou."""

import json
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import msgspec
from test_linha_cartorio import AGORA, importar, livro

from eldorado.base.cartorio import auditoria, identidade
from eldorado.base.cartorio.analise_externa import Veredito, endereco_oficial
from eldorado.base.cartorio.indice import FORA, Indice
from eldorado.base.cerebro.pertinencia import no_decidir
from eldorado.base.cerebro.regencia import achado_para_evento
from eldorado.base.missao import itens
from eldorado.base.missao.chave import chave
from eldorado.base.missao.oportunidades import MissaoOportunidades
from eldorado.base.nucleo.contratos import Achado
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


# --------------------------------------------------------------------------------- 6. o título genérico, só pelo link
EDICAO = "https://www-storage.voxtecnologia.com.br/?m=sigpub.publicacao&f=3392&i=publicado_{}_v1p1.pdf#ato-{}"
CHAMAMENTO = "EDITAL DE CHAMAMENTO PÚBLICO Nº 001/2026"


def _achado(n, link: str, titulo: str = CHAMAMENTO, em: str = "2026-12-23", **dados) -> Achado:
    return Achado(id=f"a{n}", motor="novo-diarios-municipais-go", encontrado_em=em, link_divulgacao=link, titulo=titulo, dados={"uf": "GO", **dados})


def _livro(lid: str, titulo: str, link: str, uf: str | None = "GO", orgao: str | None = None, uf_da_fonte: str | None = None):
    """O livro como era criado até 24/12/2026: a chave sem o link."""
    return criar("livro.criado", "t", {"id": lid, "missao": "oportunidades", "chave": chave(titulo, orgao, uf_da_fonte or uf), "titulo": titulo, "uf": uf,
                                       "orgao": orgao, "link_divulgacao": link, "situacao": "em trabalho", "criado_em": AGORA, "atualizado_em": AGORA}, AGORA)


def test_o_chamamento_de_cada_cidade_tem_o_seu_livro(gravador, bancos, diario):
    """Os vários atos do mesmo edital na edição (o envelope A, o envelope B, o aviso) são um livro só; a outra cidade, na mesma edição, é outro."""
    outra = "AVISO DE CHAMAMENTO PÚBLICO Nº 1/2026"
    assert gravador.aplicar([_livro("VELHO", outra, EDICAO.format("114600_2026-08-10", 7))]).ok
    idx = Indice(bancos["biblioteca"], MissaoOportunidades(), diario)
    dez = "114696_2026-12-22"
    lidos = {n: idx.resolver(a)[0] for n, a in {
        "alto horizonte A": _achado(1, EDICAO.format(dez, 390), localidade="Alto Horizonte"),
        "alto horizonte B": _achado(2, EDICAO.format(dez, 391), localidade="Alto Horizonte"),
        "cristalina": _achado(3, EDICAO.format(dez, 89), localidade="Cristalina"),
        "formosa": _achado(4, EDICAO.format("114697_2026-12-23", 41), titulo="EDITAL DE CREDENCIAMENTO", localidade="Formosa"),
        "formosa, outro ato sem número": _achado(5, EDICAO.format("114697_2026-12-23", 42), titulo="EDITAL DE CREDENCIAMENTO", localidade="Formosa"),
        "goiânia, idosos": _achado(6, "https://www.goiania.go.gov.br/diario/do_20261209.pdf#ato-74", orgao="Prefeitura de Goiânia"),
        "goiânia, libras": _achado(7, "https://www.goiania.go.gov.br/diario/do_20261209.pdf#ato-76", orgao="Prefeitura de Goiânia",
                                   titulo="EDITAL DE CHAMAMENTO PÚBLICO Nº 002/2026")}.items()}
    assert lidos["alto horizonte A"] == lidos["alto horizonte B"]
    assert len(set(lidos.values())) == 6 and "VELHO" not in lidos.values()


def test_o_mesmo_titulo_e_o_mesmo_link_sao_o_mesmo_livro(gravador, bancos, diario):
    """Também o livro criado com a chave antiga, cuja UF a auditoria corrigiu depois (a fonte continua a dizer BR)."""
    pagina = "https://www.saoluis.ma.gov.br/portal/editais/0/5/4239/"
    assert gravador.aplicar([_livro("MA", "MA - EDITAL DE CHAMAMENTO PÚBLICO Nº 14/2026", pagina, uf="MA", uf_da_fonte="BR")]).ok
    idx = Indice(bancos["biblioteca"], MissaoOportunidades(), diario)
    assert idx.resolver(_achado(1, pagina, titulo="MA - EDITAL DE CHAMAMENTO PÚBLICO Nº 14/2026", uf="BR"))[0] == "MA"
    novo, criado, _ = idx.resolver(_achado(2, "https://prefeitura.go.gov.br/edital-1/"))
    assert criado and idx.resolver(_achado(3, "http://www.prefeitura.go.gov.br/edital-1", orgao="Prefeitura", uf=None))[0] == novo   # outra fonte
    assert idx.resolver(_achado(4, "https://prefeitura.go.gov.br/edital-2/"))[0] != novo


def test_a_pagina_descartada_nao_renasce_com_outro_orgao(gravador, bancos, diario):
    """O que o Claude leu e descartou não volta à fila dele; o que a migração tirou por falta de dados pode voltar; o unido vai ao que ficou."""
    sicoob, direto, nexus = "https://sicoob.com.br/projetos-sociais", "https://embassy.gov.au/dap.html", "https://nexus.org/central"
    evs = [_livro("DESCARTADO", "Edital Projetos Sociais | Comunidade Sicoob", sicoob, uf="ES", orgao="Sicoob"),
           _livro("SEMDADOS", "Direct Aid Program Embassy", direto, uf="BR", orgao="Embaixada"),
           _livro("GENERICO", CHAMAMENTO, "https://cidade.go.gov.br/edital"), _livro("FICA", "Central de Editais para OSCs", "https://nexus.org/editais"),
           _livro("UNIDO", "Central de Editais para OSCs Nexus Social", nexus, orgao="Nexus")]
    evs += [criar("livro.excluido_logicamente", "t", {"id": i, "justificativa_exclusao": m, "atualizado_em": AGORA}, AGORA) for i, m in (
        ("DESCARTADO", "descartado na análise externa: não é oportunidade"), ("GENERICO", "sem dados para o selo"),
        ("SEMDADOS", "sem dados para o selo (nenhuma edição conhecida), sem estrela e sem prazo aberto"))]
    evs += [criar("livro.unido", "t", {"livro_que_fica": "FICA", "livro_unido": "UNIDO", "em": AGORA, "motivo": "a mesma"}, AGORA),
            criar("livro.situacao", "t", {"id": "UNIDO", "situacao": "unido", "atualizado_em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok
    idx = Indice(bancos["biblioteca"], MissaoOportunidades(), diario)

    def vai(n, titulo, link, **d):
        lid, novo, como = idx.resolver(_achado(n, link, titulo=titulo, **d))
        return "fora" if como.startswith(FORA) else ("novo" if novo else lid)
    assert vai(1, "Edital Projetos Sociais | Comunidade Sicoob", sicoob) == "fora"
    assert vai(2, "Direct Aid Program Embassy", direto) == "novo"
    assert vai(3, CHAMAMENTO, "https://cidade.go.gov.br/edital/", orgao="Prefeitura") == "fora"          # o genérico excluído segura o seu próprio link
    assert vai(4, CHAMAMENTO, "https://outra.go.gov.br/edital") == "novo"                                 # e só ele
    assert vai(5, "Central de Editais para OSCs Nexus Social", nexus) == "FICA"
    assert vai(6, "Central de Editais para OSCs Nexus Social", nexus, uf="SP") == "novo"                  # UFs diferentes nunca se unem


def test_o_ato_preso_no_livro_de_outro_volta_uma_vez_a_decisao(gravador, bancos, diario, tmp_path):
    """O que já tinha entrado no livro errado ganha o livro dele, e só uma vez: quem abriu o livro, quem é do livro e quem venceu ficam onde estão;
    o que o Claude já tinha descartado continua descartado, e não volta a cada passagem."""
    b, dia = bancos["biblioteca"], "114600_2026-08-10"
    antes, ontem = ((date.today() - timedelta(days=n)).isoformat() for n in (49, 1))            # as janelas são de 30 e de 60 dias, contadas de hoje
    aceitos = [_achado("fundador", EDICAO.format(dia, 7)),
               _achado("preso", EDICAO.format("114696_2026-12-22", 89), localidade="Cristalina"),
               _achado("compra", EDICAO.format("114696_2026-12-22", 90), titulo="EXTRATO DE CONTRATO Nº 141/2026", localidade="Cristalina"),
               _achado("pedido", EDICAO.format("114696_2026-12-22", 91), livro_id="VELHO"),
               _achado("antigo", EDICAO.format("114650_2026-11-04", 5), em=antes),
               _achado("antigo aberto", EDICAO.format("114650_2026-11-04", 6), em=antes, localidade="Itajá", fim="2099-01-20"),
               _achado("com nome", EDICAO.format("114696_2026-12-22", 92), titulo="Prêmio Goiás de Cultura Popular e Tradicional"),
               _achado("descartado", "https://cidade.go.gov.br/edital"),
               _achado("ultimo", EDICAO.format(dia, 8)),
               *(_achado(f"irmão {n}", EDICAO.format("114696_2026-12-22", n), localidade="Alto Horizonte") for n in (390, 391, 395))]
    aceitos = [a if a.encontrado_em == antes else msgspec.structs.replace(a, encontrado_em=ontem) for a in aceitos]
    evs = [_livro("VELHO", "AVISO DE CHAMAMENTO PÚBLICO Nº 1/2026", EDICAO.format(dia, 7)), _livro("FORA", CHAMAMENTO, "https://cidade.go.gov.br/edital", uf="BR"),
           criar("livro.excluido_logicamente", "t", {"id": "FORA", "justificativa_exclusao": "descartado na análise externa: compra", "atualizado_em": AGORA}, AGORA)]
    irmaos = _livro("IRMAOS", CHAMAMENTO, aceitos[-1].link_divulgacao)                                       # o livro já criado com a chave nova
    evs += [criar("livro.criado", "t", {**irmaos.dados, "chave": MissaoOportunidades().chave(aceitos[-1])}, AGORA)]
    for a in aceitos:
        evs += [criar("achado.entregue", "t", achado_para_evento(a), AGORA),
                criar("pertinencia.decidida", "t", {"etapa": "coleta", "referencia": a.id, "decisao": "aceito", "motivo": "oportunidade", "em": AGORA}, AGORA),
                criar("livro.vinculado", "t", {"achado_id": a.id, "livro_id": "IRMAOS" if "irmão" in a.id else "VELHO"}, AGORA)]
    evs += [criar("livro.links", "t", {"id": "VELHO", "link_divulgacao": EDICAO.format(dia, 8), "link_oficial": None, "atualizado_em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok

    def passagem():
        n = len(list(ler(tmp_path / "eventos")))
        par = {"missao": "eldorado.base.missao.oportunidades:MissaoOportunidades", "recuperar_pendentes": 150, "dados": str(tmp_path)}
        seguem = no_decidir([], par, SimpleNamespace(diario=diario))
        idx = Indice(b, MissaoOportunidades(), diario)
        for x in seguem:
            idx.resolver(Achado(**{k: v for k, v in x.items() if not k.startswith("_")}))
        assert gravador.aplicar(list(ler(tmp_path / "eventos"))[n:]).ok
        return {x["id"] for x in seguem}
    assert passagem() == {"apreso", "aantigo aberto", "adescartado"}
    onde = dict(b.execute("SELECT id, livro_id FROM achado").fetchall())
    assert onde["apreso"] != onde["aantigo aberto"] and "VELHO" not in (onde["apreso"], onde["aantigo aberto"])
    assert {k for k, v in onde.items() if v == "VELHO"} == {"afundador", "acompra", "apedido", "aantigo", "acom nome", "aultimo", "adescartado"}
    assert b.execute("SELECT decisao FROM achado WHERE id = 'acompra'").fetchone()[0] == "barrado"
    assert passagem() == set()                                                                             # uma vez só


def test_o_texto_do_botao_nao_e_o_titulo_do_edital():
    from eldorado.motores.descoberta.estrutura_site import links

    html = b"""<main><div class="card"><h3>Pr\xc3\xaamio de Cultura Popular de Porangatu</h3><a href="/e/1">p\xc3\xa1gina do edital \xe2\x86\x92</a></div></main>"""
    achou = links(lambda _u: SimpleNamespace(conteudo=html), "https://farolcultural.art/editais")
    assert [p.titulo for p in achou] == ["Prêmio de Cultura Popular de Porangatu"]


# --------------------------------------------------------------------------------- 7. a edição do Diário não é o documento do edital
DIARIO_DE_GOIANIA = "https://www.goiania.go.gov.br/Download/legislacao/diariooficial/2026/do_20261209_000008920.pdf"
UPA, LIBRAS, IDOSOS = ("CHAMAMENTO PÚBLICO Nº 002/2026 — UPA GUANABARA", "Edital de Chamamento Público nº 002/2026 – Central de Intérpretes de Libras",
                       "Goiânia amplia políticas de inclusão com vagas para idosos - O Hoje")


def _publicado(lid: str, titulo: str, link: str, fim: str, uf: str = "GO"):
    return [criar("livro.criado", "t", {"id": lid, "missao": "oportunidades", "chave": f"k{lid}", "titulo": titulo, "uf": uf, "link_oficial": link,
                                        "situacao": "em trabalho", "criado_em": AGORA, "atualizado_em": AGORA}, AGORA),
            criar("livro.decupado", "t", {"livro_id": lid, "validacao": "aprovado", "validado_em": AGORA, "inscricao_fim": fim, "situacao_prazo": "aberta"}, AGORA)]


def test_a_mesma_edicao_do_diario_nao_une_dois_editais(gravador, bancos):
    """O documento prova quando é o do edital: o arquivo dele, ou o ato na edição. O mesmo número, sem a cidade, só no mesmo site."""
    from eldorado.base.comandante.organizar import classificar, organizar

    b, evs = bancos["biblioteca"], []
    pnab, anater = "https://itaja.go.gov.br/uploads/001-Edital-Fomento-PNAB.pdf", "Quintais Produtivos para Mulheres – Edital 04/2026"
    for lid, titulo, link, fim, uf in (
            ("UPA", UPA, DIARIO_DE_GOIANIA + "#ato-58", "2027-01-15", "GO"), ("LIBRAS", LIBRAS, DIARIO_DE_GOIANIA, "2027-01-13", "GO"),
            ("IDOSOS", IDOSOS, DIARIO_DE_GOIANIA, "2027-01-15", "GO"),
            ("PNAB", "PNAB Itajá, Chamamento 001/2026, fomento a projetos culturais", pnab, "2026-12-18", "GO"),
            ("TJGO", "PDF EDITAL n. 01/2026 - tjgo.jus.br", "https://www.tjgo.jus.br/files/2026/Edital-01-2026.pdf", "2026-12-18", "GO"),
            ("ATO", "Seleção de projetos para o Natal no Parque", DIARIO_DE_GOIANIA + "#ato-90", "2027-01-20", "GO"),
            ("ATO2", "Goiás chama entidades para a festa de fim de ano", DIARIO_DE_GOIANIA + "#ato-90", "2027-01-20", "GO"),
            ("X", "Prefeitura municipal abre o chamamento 009/2026 de esporte", "https://xanadu.go.gov.br/esporte/chamamento", "2027-01-11", "GO"),
            ("Y", "Prefeitura municipal: edital 009/2026, apoio à cultura", "https://eldourado.go.gov.br/cultura/edital", "2027-01-11", "GO"),
            ("LEITE", "Goiás lança edital do PAA Leite 2026", "https://goias.gov.br/agricultura/Edital-no-001.2026.pdf", "2027-02-06", "GO"),
            ("LEITE2", "Estado destina R$ 5 milhões a famílias e produtores", "https://goias.gov.br/agricultura/Edital-no-001.2026.pdf", "2027-02-10", "GO"),
            ("ANATER", "Edital ANATER 4/2026: quem pode concorrer", "https://editalpre.anater.org/seleciona", "2027-01-19", "MG"),
            ("ANATER2", anater, "https://www.anater.org/lanca-edital-bacia-do-rio-doce/", "2027-01-19", "MG")):
        evs += _publicado(lid, titulo, link, fim, uf)
    assert gravador.aplicar(evs).ok
    unidos = {frozenset(par[:2]) for par in organizar(classificar(b))["unir"]}
    assert unidos == {frozenset(("ATO", "ATO2")), frozenset(("LEITE", "LEITE2")), frozenset(("ANATER", "ANATER2"))}


def test_o_edital_engolido_pela_edicao_do_diario_volta_a_ser_livro(gravador, bancos, tmp_path):
    """Volta uma vez, com os achados e as certidões dele: só o que a edição uniu e ainda tem a inscrição aberta."""
    from eldorado.base.cartorio.historia import familia

    b, evs, amanha = bancos["biblioteca"], [], (date.today() + timedelta(30)).isoformat()
    motivo = "o Comandante organizou o Cartório: o mesmo documento oficial (goiania.go.gov.br/download/legislacao/diariooficial/2026/do_20261209_0)"
    evs += _publicado("UPA", UPA, DIARIO_DE_GOIANIA + "#ato-58", amanha)
    casos = {"IDOSOS": (IDOSOS, DIARIO_DE_GOIANIA, amanha, motivo), "VENCIDO": (LIBRAS, DIARIO_DE_GOIANIA, "2026-11-01", motivo),
             "MESMO ATO": ("UPA Guanabara chama OSC", DIARIO_DE_GOIANIA + "#ato-58", amanha, motivo),
             "OUTRO MOTIVO": ("UPA Guanabara", DIARIO_DE_GOIANIA, amanha, "o mesmo prazo final e o mesmo nome próprio"),
             "DO EDITAL": ("Gestão da UPA", "https://goiania.go.gov.br/saude/edital-002.pdf", amanha, motivo.replace("diariooficial", "saude").replace("do_2026", "2026"))}
    for lid, (titulo, link, fim, porque) in casos.items():
        evs += [*_publicado(lid, titulo, link, fim), criar("livro.unido", "t", {"livro_que_fica": "UPA", "livro_unido": lid, "em": AGORA, "motivo": porque}, AGORA),
                criar("livro.situacao", "t", {"id": lid, "situacao": "unido", "atualizado_em": AGORA}, AGORA)]
        copia = _certidao("UPA", "Objeto", f"objeto de {lid}")
        evs += [criar("certidao.gravada", "t", {**copia.dados, "justificativa": f" (da união com o livro {lid})"}, AGORA)]
    evs += [_certidao("UPA", "Objeto", "gerir a UPA Guanabara")]
    do_interceptador = _achado("x", "https://ohoje.com/idosos", "Casa-Lar para idosos")                     # o título do livro mudou depois
    do_interceptador.id = "interceptador-IDOSOS-1"
    for a in (_achado("da upa", DIARIO_DE_GOIANIA + "#ato-58", UPA), _achado("do espião", "https://ohoje.com/idosos", IDOSOS), do_interceptador):
        evs += [criar("achado.entregue", "t", achado_para_evento(a), AGORA), criar("livro.vinculado", "t", {"achado_id": a.id, "livro_id": "UPA"}, AGORA)]
    assert gravador.aplicar(evs).ok

    def passagem(n):
        d = Diario(tmp_path / f"passagem{n}")
        r = identidade.no_unir_repetidos([], {"dados": str(tmp_path)}, SimpleNamespace(diario=d))[0]
        assert gravador.aplicar(list(ler(tmp_path / f"passagem{n}"))).ok
        return r["separados"]

    assert set(familia(b, "UPA")) == {"UPA", *casos}
    assert passagem(1) == 1 and _vivos(b) == {"UPA", "IDOSOS"}
    assert dict(b.execute("SELECT id, livro_id FROM achado").fetchall()) == {"ada upa": "UPA", "ado espião": "IDOSOS", "interceptador-IDOSOS-1": "IDOSOS"}
    contestadas = {v for (v,) in b.execute("SELECT valor FROM certidao WHERE livro_id = 'UPA' AND situacao = 'contestado'")}
    assert contestadas == {"objeto de IDOSOS"}
    assert set(familia(b, "UPA")) == {"UPA", *casos} - {"IDOSOS"}                                            # a história da UPA deixa de contar a dos idosos
    assert gravador.aplicar(_uniao("UPA", "IDOSOS")).ok                                                     # unido de novo, por outra prova: fica
    assert passagem(2) == 0


# --------------------------------------------------------------------------------- 8. a certidão sem o dado
def test_o_que_a_regua_chama_de_item_sem_o_dado():
    sem_dado = {"Resultado": "Resultado.", "Prazo de recurso": "Não informado", "Território": "território", "Requisitos": "—", "Anexos": "...",
                "Objeto": "Não informado Valor e origem - Faixa identificada", "Prazo de inscrição": "Prazo de  inscrição:"}
    for item, valor in sem_dado.items():
        assert auditoria.conferir_certidao(item, valor) in ("sem o dado", "valor vazio"), (item, valor)
        assert not itens.resolvido({"item": item, "valor": valor, "situacao": "comprovado"}), (item, valor)
    com_dado = {"Requisitos": "— Podem participar associações sem fins lucrativos", "Prazo de recurso": "cinco dias úteis",
                "Resultado": "resultado final em 15/03/2027", "Objeto": "- apoiar projetos de cultura"}
    for item, valor in com_dado.items():
        assert auditoria.conferir_certidao(item, valor) is None, (item, valor)
        assert itens.resolvido({"item": item, "valor": valor, "situacao": "comprovado"}), (item, valor)
    assert auditoria.conferir_certidao("Prazo de recurso", "não cabe recurso") == "não tem prazo"            # dispensar é do Claude no Chrome (R11)


def test_o_motor_e_a_ia_nao_gravam_o_item_sem_o_dado(gravador, bancos, diario, tmp_path, monkeypatch):
    from eldorado.base.cartorio.cartorio import Cartorio
    from eldorado.base.nucleo import ia
    lidos = {"Resultado": "Resultado Final", "Prazo de recurso": "Não informado", "Valor": "R$ 1", "Esfera": "Conservação ambiental",
             "Requisitos": "ter três anos de existência", "Prazo de inscrição": "de 02/01/2099 a 15/03/2099"}
    a = Achado(id="m1", motor="interceptador", encontrado_em="2026-12-24", link_divulgacao="https://goias.gov.br/edital", titulo="Edital de fomento à cultura",
               dados={"uf": "GO", "orgao": "Secult", "itens": {k: {"valor": v, "trecho": v, "pagina": 1} for k, v in lidos.items()}})
    assert gravador.aplicar([criar("achado.entregue", "t", achado_para_evento(a), AGORA)]).ok
    Cartorio(bancos["biblioteca"], MissaoOportunidades(), diario).processar([msgspec.to_builtins(a)])
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    gravadas = {tuple(r) for r in bancos["biblioteca"].execute("SELECT item, situacao FROM certidao")}
    assert gravadas == {("Requisitos", "comprovado"), ("Prazo de inscrição", "comprovado")}

    propostas = [{"item": k, "valor": v, "trecho": v, "pagina": 1} for k, v in lidos.items()]
    monkeypatch.setattr(ia, "_validado", lambda *_: (propostas, ia.Uso("comprovar")))
    monkeypatch.setitem(ia.DISJUNTOR, "desligado_ate", 0.0)
    fixa = SimpleNamespace(disponivel=lambda: True, url="http://teste")
    aceitos, uso = ia.comprovar(fixa, list(lidos), ["Edital. " + ". ".join(lidos.values())], "Edital", itens.DOZE)
    assert set(aceitos) == {"Requisitos", "Prazo de inscrição"} and uso.aceitas == 2
    assert {r.split(":")[0] for r in uso.recusas} == {"Resultado", "Prazo de recurso", "Valor", "Esfera"}


def test_o_que_a_regua_recusa_cede_a_vez_ao_seguinte():
    """A leitura para no primeiro trecho que é mesmo o dado: no documento do Cartório e na página do Interceptador."""
    from eldorado.base.cartorio.certificacao import Pagina, localizar
    from eldorado.motores.pilotos.extratores import extrair
    texto = ("Nos termos das leis 14.514/2016 e 16.597/2017, as inscrições vão de 09/07/2099 a 10/08/2099.\n"
             "Para cada R$ 1 investido, R$ 4,08 voltam em valor social. O valor total do edital é de R$ 500.000,00.\n"
             "Resultado da edição anterior: 01/2026.\nResultado final: 15/09/2099.")
    paginas = [Pagina("sha", 1, texto)]
    assert {i: localizar(i, paginas)["valor"] for i in ("Valor", "Resultado")} == {"Valor": "R$ 500.000,00", "Resultado": "15/09/2099"}
    assert localizar("Resultado", [Pagina("sha", 1, "Resultado da edição anterior: 01/2026.")]) is None
    lido = extrair([texto], ["Valor", "Prazo de inscrição"])
    assert {k: v["valor"] for k, v in lido.items()} == {"Valor": "R$ 500.000,00", "Prazo de inscrição": "09/07/2099 a 10/08/2099"}
    assert "Valor" not in extrair(["O valor é de R$ 1 por cota."], ["Valor"])                              # vai para a IA, em vez de «R$ 1»


def test_a_escala_abreviada_faz_parte_do_valor():
    from eldorado.base.cartorio import localizador
    from eldorado.base.cartorio.certificacao import PADROES
    from eldorado.motores.leitura import normalizar as N
    from eldorado.motores.pilotos.extratores import REAIS
    for escrito, vale in (("R$ 2,5 mi", 2.5e6), ("R$ 1,4 bi", 1.4e9), ("R$ 800k", 8e5), ("R$ 30 milhões", 3e7), ("R$ 90 mil", 9e4), ("R$ 1.500,00", 1500)):
        frase = f"o edital destina {escrito} a projetos"
        assert PADROES["Valor"][0].search(frase).group(1) == REAIS.search(frase).group(0) == escrito
        assert N.valores(frase) == [vale] and localizador.valores(frase) == {("", int(vale))}
    assert N.valor_inteiro("R$ 2", "capte até R$ 2 mi em software livre") == "R$ 2 mi"                     # a cortada se completa (R69)
    assert N.valores("R$ 500 minutos") == [500.0]


def test_a_certidao_em_pe_que_a_regua_recusa_volta_a_validacao(gravador, bancos, diario, tmp_path):
    """O Interceptador grava a certidão sem mexer na data do livro: a validação volta a ele uma vez, e só pela certidão automática."""
    b, evs = bancos["biblioteca"], []
    for lid in ("SEM DADO", "CHROME", "BOM", "FORA"):
        evs += [*_sem(livro(lid, "analise externa"), "Resultado"),
                criar("livro.decupado", "t", {"livro_id": lid, "validacao": "aprovado", "validado_em": "2099-01-01T00:00:00+00:00"}, AGORA)]
    evs += [_certidao("SEM DADO", "Resultado", "Resultado"), _certidao("CHROME", "Resultado", "janeiro de 2027", fase="verificacao externa"),
            _certidao("BOM", "Resultado", "15/12/2099"), _certidao("FORA", "Resultado", "Não informado"),
            criar("livro.excluido_logicamente", "t", {"id": "FORA", "justificativa_exclusao": "descartado", "atualizado_em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok
    assert auditoria.a_recusar(b) == auditoria.pendentes(b) == {"SEM DADO"}
    auditoria.aplicar(list(auditoria.auditar(b, HOJE, auditoria.pendentes(b))), diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    contestadas = [tuple(r) for r in b.execute("SELECT livro_id, item, valor FROM certidao WHERE situacao = 'contestado'")]
    assert contestadas == [("SEM DADO", "Resultado", "Resultado")] and auditoria.a_recusar(b) == set()


# --------------------------------------------------------------------------------- 9. quem leu o edital responde com palavras
RESPOSTAS = {"Valor": ("Dedução de até 6% do IR (PF) e 1% (PJ lucro real)", "Sem repasse financeiro: valor total estimado no PNCP R$ 0",
                       "R$ 2,50 por refeição (Auxílio Nutricional)"),
             "Resultado": ("publicado no site do MMA à medida que as entidades forem credenciadas", "janeiro de 2027"),
             "Prazo de recurso": ("não há recurso", "informado na notificação do lote")}


def test_quem_leu_o_edital_responde_com_palavras():
    for item, valores in RESPOSTAS.items():
        for v in valores:
            assert [auditoria.conferir_certidao(item, v, f) for f in ("verificacao externa", "analise externa", "titular")] == [None] * 3, v
            assert all(auditoria.conferir_certidao(item, v, f) for f in ("certificacao", "eldorado0", None)), v     # o recorte do motor, não
    for item, v in (("Valor", ""), ("Valor", "Não informado"), ("Resultado", "Resultado"), ("Prazo de recurso", "—"),
                    ("Prazo de inscrição", "Varia por país e por chamada"),                                  # é a data que abre e fecha o livro
                    ("Valor", "Os editais abertos estão na lista pública")):
        assert auditoria.conferir_certidao(item, v, "verificacao externa"), (item, v)


def test_a_resposta_que_a_regua_jogou_fora_volta_e_o_livro_e_ouro(gravador, bancos, diario, tmp_path):
    """Volta a leitura mais recente de cada item, uma vez; a substituída, a do motor, a copiada de outro livro, a sem o dado e a que caiu por
    outra razão ficam contestadas."""
    from eldorado.base.comandante import solucao
    b, evs, chrome = bancos["biblioteca"], [], {"fase": "verificacao externa", "situacao": "contestado"}
    valor, antigo = RESPOSTAS["Valor"][0], "PF até 6% (leitura anterior)"
    for lid in ("OURO", "SUBSTITUIDA", "DO MOTOR", "COPIADA", "SEM O DADO", "OUTRA RAZAO", "FORA", "EM PE"):
        evs += [*_sem(livro(lid, "analise externa"), "Valor"),
                criar("livro.decupado", "t", {"livro_id": lid, "validacao": "aprovado", "origem": "confirmado", "validado_em": "2099-01-01T00:00:00+00:00"}, AGORA)]
    evs += [_certidao("OURO", "Valor", antigo, **chrome), _certidao("OURO", "Valor", valor, **chrome),
            _certidao("SUBSTITUIDA", "Valor", valor, **chrome), _certidao("SUBSTITUIDA", "Valor", "R$ 10.000,00", fase="verificacao externa"),
            _certidao("DO MOTOR", "Valor", valor, "contestado"), _certidao("FORA", "Valor", valor, **chrome),
            _certidao("SEM O DADO", "Valor", "Não informado", **chrome), _certidao("OUTRA RAZAO", "Valor", "R$ 500.000,00", **chrome),
            _certidao("EM PE", "Valor", valor, fase="verificacao externa"),
            criar("certidao.gravada", "t", {**_certidao("COPIADA", "Valor", valor, **chrome).dados, "justificativa": " (da união com o livro X)"}, AGORA),
            criar("livro.excluido_logicamente", "t", {"id": "FORA", "justificativa_exclusao": "descartado", "atualizado_em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok
    assert {k: len(v) for k, v in auditoria.a_reabrir(b).items()} == {"OURO": 1} and auditoria.pendentes(b) == {"OURO"}
    fila = {x["id"]: (x["estrela"], x["solucao"]) for x in solucao.avaliar(b, HOJE)}                         # o Comandante lê pela mesma régua
    assert fila["OURO"] == fila["SUBSTITUIDA"] == fila["EM PE"] == ("ouro", "ouro") and fila["DO MOTOR"][0] == "prata"
    res = list(auditoria.auditar(b, HOJE, {"OURO", "DO MOTOR"}))
    assert {r.livro: r.estrela_depois for r in res} == {"OURO": "ouro", "DO MOTOR": "prata"}
    auditoria.aplicar(res, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    valem = {tuple(r) for r in b.execute("SELECT livro_id, valor FROM certidao WHERE item = 'Valor' AND situacao = 'comprovado'")}
    assert valem == {("OURO", valor), ("SUBSTITUIDA", "R$ 10.000,00"), ("EM PE", valor)}
    assert b.execute("SELECT estrela FROM livro WHERE id = 'OURO'").fetchone()[0] == "ouro"
    assert auditoria.a_reabrir(b) == {} and [r.contestadas for r in auditoria.auditar(b, HOJE, {"OURO", "EM PE"})] == [[], []]    # não caem mais


# --------------------------------------------------------------------------------- 10. o endereço oficial que o Claude no Chrome achou
SITE, JORNAL = "https://fundacaox.org.br/", "https://jornaldacidade.com.br/economia/edital-aberto-2026"
EDITAL, DUVIDAS = f"{SITE}arquivos/edital-2026.pdf", f"{SITE}ajuda/duvidas-frequentes"
DIVULGA, OUTRA_DIVULGA = "https://alteditais.com.br/oportunidades/premio-fundacao-x--0a1b2c3d", "https://captadores.org.br/editais/premio-fundacao-x/"
LEI = "https://www.planalto.gov.br/ccivil_03/leis/l8313cons.htm"


def _veredito(lid: str, decisao: str, link: str | None = None, *provas: str):
    itens = [{"item": i, "valor": "o do edital", "trecho": "o do edital", "pagina": 3, "url": u}
             for i, u in zip(("Objeto", "Requisitos", "Anexos", "Território"), provas, strict=False)]
    return {"livro_id": lid, "decisao": decisao, "motivo": "conferido", "link_original": link, "itens": itens}


def _origem(b, lid: str):
    return tuple(b.execute("SELECT l.link_oficial, l.link_divulgacao, d.origem FROM livro l JOIN livro_dados d ON d.livro_id = l.id WHERE l.id = ?",
                           (lid,)).fetchone())


def test_vale_o_documento_que_prova_os_itens_e_nao_a_divulgacao():
    def oficial(link, *provas):
        return endereco_oficial(msgspec.convert(_veredito("L", "valido", link, *provas), Veredito))
    assert oficial(DIVULGA, DUVIDAS, EDITAL, EDITAL) == oficial(None, DIVULGA, DIVULGA, EDITAL) == EDITAL       # o que prova mais itens
    assert oficial(SITE, JORNAL, JORNAL, EDITAL) == EDITAL and oficial(SITE, JORNAL) == SITE            # no lugar da inicial, só o do mesmo site
    assert oficial(DIVULGA, SITE, DIVULGA) == DIVULGA and oficial(EDITAL, DUVIDAS, DUVIDAS) == EDITAL   # sem prova melhor, o que o Claude informou
    assert oficial(DIVULGA, LEI, LEI, EDITAL) == EDITAL and oficial(LEI, EDITAL) == LEI                 # a lei só quando o Claude a deu por original
    assert oficial(f"{EDITAL} (arquivo Edital 01.pdf)") == oficial(f"{SITE} (CP-030/2026) – PDF: {EDITAL}") == EDITAL           # a nota não é endereço
    assert oficial(f"{SITE}Portaria N 164.pdf") == f"{SITE}Portaria%20N%20164.pdf" and oficial("no site da fundação") is None
    assert oficial(f"{SITE}arquivos/Edital (2).pdf") == f"{SITE}arquivos/Edital%20(2).pdf"               # o número da cópia é do nome do arquivo


def test_a_certidao_do_chrome_guarda_onde_o_item_foi_lido(gravador, bancos, diario, tmp_path):
    b = bancos["biblioteca"]
    assert gravador.aplicar(_sem(livro("V", "analise externa"), "Objeto", "Requisitos", "Anexos", "Território")).ok
    importar(json.dumps({"vereditos": [_veredito("V", "valido", DIVULGA, f"{EDITAL}?v=2", f"{EDITAL}?v=2#page=7", DUVIDAS, "p. 3 do edital")]}), b, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    lido = dict(b.execute("SELECT item, justificativa FROM certidao WHERE livro_id = 'V' AND fase = 'verificacao externa'").fetchall())
    assert lido == {"Objeto": f"lido em {EDITAL}?v=2#page=3", "Requisitos": f"lido em {EDITAL}?v=2#page=7", "Anexos": f"lido em {DUVIDAS}",
                    "Território": None}


def test_a_origem_confirmada_nunca_da_lugar_a_divulgacao(gravador, bancos, diario, tmp_path):
    """O link que já é o do edital fica (R02), e a lei de um programa também; o que é a divulgação dá lugar ao edital que prova os itens; e o da
    divulgação só entra na falta."""
    b, evs = bancos["biblioteca"], []
    for lid, link in (("CONFIRMADO", EDITAL), ("DIVULGA", DIVULGA), ("SEM", None), ("PROGRAMA", LEI), ("VIRA A LEI", EDITAL)):
        evs += [*livro(lid, "analise externa"), criar("livro.links", "t", {"id": lid, "link_divulgacao": DIVULGA, "link_oficial": link,
                                                                          "atualizado_em": AGORA}, AGORA)]
    assert gravador.aplicar(evs).ok
    importar(json.dumps({"vereditos": [_veredito("CONFIRMADO", "valido", DIVULGA, DIVULGA), _veredito("DIVULGA", "valido", DIVULGA, EDITAL),
                                       _veredito("SEM", "valido", DIVULGA), _veredito("PROGRAMA", "valido", DIVULGA),
                                       _veredito("VIRA A LEI", "valido", LEI)]}), b, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _origem(b, "CONFIRMADO") == _origem(b, "DIVULGA") == (EDITAL, DIVULGA, "confirmado")
    assert _origem(b, "SEM") == (DIVULGA, DIVULGA, "confirmado")
    assert _origem(b, "PROGRAMA") == _origem(b, "VIRA A LEI") == (LEI, DIVULGA, "confirmado")


def test_o_livro_encerrado_guarda_o_endereco_que_o_claude_achou(gravador, bancos, diario, tmp_path):
    """E o sistema passa a vigiar o site do financiador, à espera da próxima edição. O confirmado não se troca, a divulgação não serve, o
    endereço que já é de outro livro não se repete (os segmentos de um mesmo edital virariam um livro só), e o do mesmo site que o livro já
    trazia não prova nada: o Claude devolve o que recebeu quando não acha o oficial."""
    from eldorado.base.cerebro.originais import HOSPEDEIROS, dominio, livros_com_origem
    b, evs, outro, regulamento, setimo = bancos["biblioteca"], [], f"{SITE}arquivos/edital-2025.pdf", f"{SITE}chamadas/regulamento-do-premio", f"{SITE}edital-7"
    for lid, link, cls in (("ENCERRADO", None, "ausente"), ("DE FORA", JORNAL, "candidato"), ("CONFIRMADO", outro, "confirmado"),
                           ("SEGMENTO", None, "ausente"), ("SO DIVULGA", None, "ausente"), ("DESCARTADO", None, "ausente"),
                           ("JA TINHA", setimo, "candidato"), ("EXCLUIDO", regulamento, "confirmado"), ("SO A INICIAL", SITE, "ausente"),
                           ("DO MESMO SITE", None, "ausente"), ("DA LEI", None, "ausente"), ("REPETE", None, "ausente")):
        divulga = f"{SITE}noticias/edital-8" if lid == "DO MESMO SITE" else DIVULGA
        evs += [*livro(lid, "analise externa"), criar("livro.links", "t", {"id": lid, "link_divulgacao": divulga, "link_oficial": link,
                                                                          "atualizado_em": AGORA}, AGORA),
                criar("livro.origem", "t", {"livro_id": lid, "origem": cls, "origem_motivo": "t"}, AGORA)]
    evs.append(criar("livro.excluido_logicamente", "t", {"id": "EXCLUIDO", "justificativa_exclusao": "repetido", "atualizado_em": AGORA}, AGORA))
    assert gravador.aplicar(evs).ok
    assert {x["id"] for x in livros_com_origem(b)} == {"CONFIRMADO"}
    importar(json.dumps({"vereditos": [
        _veredito("ENCERRADO", "encerrada", EDITAL), _veredito("DE FORA", "arquivar", DIVULGA, regulamento),
        _veredito("CONFIRMADO", "encerrada", "https://parceira.org.br/edital-2025.pdf"), _veredito("DA LEI", "encerrada", LEI),
        _veredito("SEGMENTO", "encerrada", EDITAL), _veredito("SO DIVULGA", "encerrada", OUTRA_DIVULGA), _veredito("DESCARTADO", "descartar", DUVIDAS),
        _veredito("JA TINHA", "encerrada", f"{SITE}edital-7/regulamento"), _veredito("SO A INICIAL", "encerrada", f"{SITE}edital-9"),
        _veredito("DO MESMO SITE", "encerrada", f"{SITE}edital-8"), _veredito("REPETE", "encerrada", outro)]}), b, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _origem(b, "ENCERRADO") == (EDITAL, DIVULGA, "confirmado")
    assert _origem(b, "DE FORA") == (regulamento, DIVULGA, "confirmado") and _origem(b, "JA TINHA") == (setimo, DIVULGA, "candidato")
    assert _origem(b, "SO A INICIAL") == (f"{SITE}edital-9", DIVULGA, "confirmado")
    assert _origem(b, "DO MESMO SITE") == (None, f"{SITE}noticias/edital-8", "ausente") and _origem(b, "DA LEI") == (None, DIVULGA, "ausente")
    assert _origem(b, "CONFIRMADO") == (outro, DIVULGA, "confirmado")
    assert {_origem(b, x) for x in ("SEGMENTO", "REPETE", "SO DIVULGA", "DESCARTADO")} == {(None, DIVULGA, "ausente")}
    assert {x["id"] for x in livros_com_origem(b)} == {"ENCERRADO", "DE FORA", "CONFIRMADO", "SO A INICIAL"} and identidade.grupos(b) == []
    assert HOSPEDEIROS.search(dominio("https://res.cloudinary.com/fundacao-x/edital.pdf")) and not HOSPEDEIROS.search(dominio(EDITAL))   # o depósito


# --------------------------------------------------------------------------------- 11. a leitura do edital vale mais que a certidão antiga
def _lida(valor: str | None, n: int, fase: str = "verificacao externa", **mais) -> dict:
    return {"item": "Prazo de inscrição", "valor": valor, "fase": fase, "id": n, "situacao": "comprovado", "trecho": valor, "pagina": None} | mais


def test_a_leitura_do_edital_vale_mais_que_a_certidao_antiga():
    antiga, do_motor = _lida("até 1 de junho de 2026", 1, "eldorado0", pagina=2, _edital=True), _lida("até 18.08.2026", 9, "certificacao", pagina=1, _edital=True)

    def vale(*cs):
        ida, volta = itens.melhor(list(cs)), itens.melhor(list(reversed(cs)))
        assert ida == volta                                                                     # a ordem da consulta não decide
        return ida["Prazo de inscrição"]["id"]
    for fase in itens.LEU_O_EDITAL:
        assert vale(_lida("aberto por tempo indeterminado", 5, fase), antiga, do_motor) == 5
    assert vale(antiga, do_motor) == vale(antiga, _lida("até 02/03/2026", 7, "eldorado0", pagina=1)) == 1       # sem essa leitura, a régua de sempre
    dispensa = _lida(None, 8, situacao="dispensado", justificativa="não se aplica a este edital: é cadastro permanente")
    assert vale(dispensa, antiga) == vale(dispensa, {**antiga, "_edital": False}) == 1                          # a dispensa não apaga a prova que há
    do_unido = _lida("até 30/11/2026", 9, pagina=3, justificativa="lido em https://x.org.br/a.pdf#page=3 (da união com o livro X)")
    assert vale(_lida("até 15/01/2027", 6), do_unido) == 6 and vale(do_unido, antiga, do_motor) == 9            # a do próprio livro; depois, a do unido
    assert vale(_lida("até 15/01/2027", 6, pagina=3), _lida("até 10/01/2027", 7)) == 6                          # a que tem a página
    assert vale(_lida("até 15/01/2027", 6), _lida("até 20/01/2027", 7)) == 7                                    # a mais recente
    assert [auditoria.ler_prazo(v, False, HOJE, HOJE)[0] for v in ("Aberto por prazo indeterminado desde 06/08/2026", "inscrições abertas por tempo indeterminado",
                                                                   "Suspensão por tempo indeterminado")] == ["aberta", "aberta", "sem prazo"]


def test_o_edital_aberto_que_a_certidao_antiga_escondia_volta_ao_farol(gravador, bancos, diario, tmp_path):
    """E a contradição entre as certidões herdadas só pede a conferência da titular quando ninguém leu o edital."""
    b, sha = bancos["biblioteca"], {"documento_sha256": "pdf-antigo"}
    evs = [criar("documento.registrado", "t", {"url": "https://x/antigo.pdf", "sha256": "pdf-antigo", "tipo": "pdf", "obtido_em": AGORA, "oficial": 1}, AGORA)]
    prazos = {"CERRADO": ("até 1 de junho de 2026", "aberto por tempo indeterminado"), "PERIFERIAS": ("até 18.08.2026", "18/08/2026 a 04/12/2099")}
    for lid, (velho, lido) in prazos.items():
        evs += [*_sem(livro(lid, "arquivo"), "Prazo de inscrição"),
                criar("certidao.gravada", "t", _certidao(lid, "Prazo de inscrição", velho, fase="eldorado0").dados | sha, AGORA),
                criar("certidao.gravada", "t", _certidao(lid, "Prazo de inscrição", lido, fase="verificacao externa").dados | {"pagina": None}, AGORA),
                criar("veredito.gravado", "chrome", {"livro_id": lid, "origem": "chrome", "decisao": "valido", "em": AGORA}, AGORA)]
    for lid in ("SO AS ANTIGAS", "JA LIDO"):
        evs += [*_sem(livro(lid, "analise externa"), "Esfera"), _certidao(lid, "Esfera", "federal", fase="eldorado0"),
                _certidao(lid, "Esfera", "municipal", fase="eldorado0")]
    evs.append(_certidao("JA LIDO", "Esfera", "estadual", fase="verificacao externa"))
    assert gravador.aplicar(evs).ok
    res = {r.livro: r for r in auditoria.auditar(b, HOJE)}
    assert [(res[i].dados["situacao_prazo"], res[i].dados["inscricao_fim"]) for i in prazos] == [("aberta", None), ("aberta", "2099-12-04")]
    assert res["JA LIDO"].validacao == "aprovado" and res["JA LIDO"].dados["esfera"] == "estadual"
    assert res["SO AS ANTIGAS"].validacao == "revisar" and any("Esfera" in m for m in res["SO AS ANTIGAS"].motivos)
    auditoria.aplicar(list(res.values()), diario)
    assert auditoria.devolver_abertas_do_arquivo(b, diario, list(res.values())) == 2
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert dict(b.execute("SELECT livro_id, fase FROM passaporte WHERE livro_id IN ('CERRADO', 'PERIFERIAS')")) == {"CERRADO": "farol", "PERIFERIAS": "farol"}


def _raiz(tmp_path: Path) -> Path:
    """O repositório de mentira que o painel lê: os bancos do teste, com a configuração e o código de verdade."""
    raiz = tmp_path / "raiz"
    raiz.mkdir()
    for nome, alvo in (("dados", tmp_path), ("config", "config"), ("eldorado", "eldorado")):
        (raiz / nome).symlink_to(Path(alvo).resolve())
    return raiz


def test_a_tela_mostra_o_orgao_que_o_edital_diz(gravador, bancos, tmp_path):
    """O nome guardado no livro é o da página em que o motor o achou; o que as certidões antigas e as automáticas dizem erra em quatro de cada
    dez, e não troca o nome."""
    from eldorado.base.cartorio.regua import orgaos_lidos
    from eldorado.base.comandante.apresentar import reunir
    from eldorado.base.painel import cartorio as tela_do_cartorio
    from eldorado.base.painel.dados import Sistema
    from eldorado.base.painel.enquadramento import montar as enquadrar
    b, item, certo, evs = bancos["biblioteca"], "Órgão / financiador", "Conselho Municipal da Pessoa Idosa", []
    logo = (date.today() + timedelta(3)).isoformat()
    for lid, fase in (("LIDO", "analise externa"), ("PROGRAMA", "analise externa"), ("ENCERRADO", "arquivo"), ("SO O MOTOR", "analise externa"),
                      ("SEM NOME", "analise externa")):
        evs += [*_sem(livro(lid, fase), item), _certidao(lid, item, "Ministério Público Federal", fase="eldorado0"),
                criar("livro.decupado", "t", {"livro_id": lid, "validacao": "aprovado", "validado_em": AGORA, "inscricao_fim": logo,
                                              "situacao_prazo": "encerrada" if fase == "arquivo" else "aberta"}, AGORA)]
        if lid not in ("SO O MOTOR", "SEM NOME"):
            evs.append(_certidao(lid, item, certo, fase="verificacao externa"))
    evs += [criar("livro.tipo", "t", {"livro_id": "PROGRAMA", "tipo_livro": "mecanismo"}, AGORA),
            criar("livro.links", "t", {"id": "LIDO", "link_oficial": "https://www.goiania.go.gov.br/idoso/edital.pdf", "atualizado_em": AGORA}, AGORA),
            criar("certidao.gravada", "t", {**_certidao("LIDO", item, "Conanda", fase="verificacao externa").dados, "justificativa": " (da união com o livro X)"}, AGORA),
            _certidao("SEM NOME", item, "Não informado", fase="verificacao externa"),
            _certidao("SO O MOTOR", item, "Conanda", "contestado", fase="verificacao externa")]
    assert gravador.aplicar(evs).ok and orgaos_lidos(b) == dict.fromkeys(("LIDO", "PROGRAMA", "ENCERRADO"), certo)
    sis = Sistema(_raiz(tmp_path))
    abertos, programas = sis.livros_abertos(), sis.mecanismos()
    assert sis.certidoes({"LIDO"})["LIDO"][item] == sis.checklist(["LIDO"])["LIDO"][item]["v"] == certo
    assert {x["id"]: x["orgao"] for x in abertos} == {"LIDO": certo, "SO O MOTOR": "Secult", "SEM NOME": "Secult"}
    assert {x["id"]: x["orgao"] for x in (*programas, *sis.livros_arquivados())} == {"PROGRAMA": certo, "ENCERRADO": certo}
    fichas = enquadrar(sis.bib, abertos, programas, sis.certidoes({x["id"] for x in (*abertos, *programas)}), HOJE.isoformat())["enquadramento"][0]["editais"]
    assert {x["id"]: x["orgao"] for x in fichas if x["id"] in ("LIDO", "PROGRAMA")} == {"LIDO": certo, "PROGRAMA": certo}
    assert {x["livro"]: x["orgao"] for x in reunir(tmp_path, datetime.now(timezone.utc))["fecham_em_7_dias"]}["LIDO"] == certo
    b.row_factory = sqlite3.Row
    assert {x["id"]: x["orgao"] for x in tela_do_cartorio.montar(b, None)[0]["certidoes"]}["LIDO"] == certo


# --------------------------------------------------------------------------------- 12. onde a oportunidade vale
def test_o_territorio_lido_no_edital_vence_o_estado_da_pagina():
    def vale(uf, lido, fase="verificacao externa", titulo="Edital de apoio a projetos", **mais):
        return auditoria.territorio({"uf": uf, "titulo": titulo}, {"Território": {"valor": lido, "fase": fase, "situacao": "comprovado"} | mais})
    for fase in itens.LEU_O_EDITAL:
        assert vale("SP", "Nacional (leis federais) e estados listados", fase) == ("nacional", None)
    assert vale("AC", "sem restrição territorial (rede em 17 países; inclui Brasil); passagens") == vale("SC", "nacional (Brasil) — inclui Goiânia-GO") \
        == vale("SP", "nacional", titulo="Edital da Prefeitura de Campinas/SP") == ("nacional", None)
    assert vale("US", "África, Ásia, Caribe, América Latina (inclui Brasil) e Oriente Médio") == ("internacional", None)
    assert vale("RS", "GO, RS e SP (locais de atuação listados)") == vale("RJ", "Proponentes de Goiás; execução no Rio de Janeiro-RJ") \
        == vale("MT", "Cidades onde a empresa atua (SP, MG, MS, GO, MT)") == ("estadual_go", None)
    assert vale("PA", "Goiânia ou até 80 km rodoviários de Goiânia") == ("municipal_go", "Goiânia")
    # o edital que não diz o lugar na participação deixava em branco o que quem o leu respondeu
    assert vale("GO", "Senador Canedo-GO", _edital=True) == ("municipal_go", "Senador Canedo")
    # quem já chega a Goiás não perde a marca: a leitura só completa o município («Padre», «Santo»)
    assert vale("GO", "Nacional (OSC de Goiás indicada por parlamentar da bancada goiana)") == ("estadual_go", None)
    assert vale("IN", "26 países da América Latina e Caribe, Brasil incluído") == ("internacional", None)
    assert vale("GO", "Município de Padre Bernardo/GO", titulo="DOE - PADRE BERNARDO - AVISO 002") == ("municipal_go", "Padre Bernardo")
    # e continua de fora o que é de fora: a leitura de outro estado, a certidão automática e a dispensa não mudam nada
    fora = ("estadual_outro_estado", None)
    assert vale("SP", "Estado de São Paulo") == vale("SP", "Regiões Norte e Nordeste") == vale("SP", "Nacional", "certificacao") == fora
    assert vale("SP", "nacional", situacao="dispensado") == fora
    assert vale("SP", "São Paulo", titulo="Edital da Prefeitura de Campinas/SP") == ("municipal_fora_go", "Campinas")


def test_a_lista_de_estados_conta_o_primeiro():
    """«GO, RS e SP» saía como «Não é para a associação»: só o estado depois de um sinal era lido."""
    from eldorado.base.missao.aptidao import alcance
    assert [alcance(x)[0] for x in ("GO, RS e SP (locais de atuação listados)", "GO/DF", "SP, MG e RJ")] == ["aqui", "aqui", "fora"]
    assert alcance("MS lança edital para hospitais") == ("", "")                                   # o Ministério da Saúde não é o Mato Grosso do Sul


def test_toda_tela_mostra_o_estado_em_que_a_oportunidade_vale(gravador, bancos, tmp_path):
    from eldorado.base.cartorio.regua import estado
    from eldorado.base.comandante.apresentar import reunir
    from eldorado.base.painel import cartorio as tela_do_cartorio
    from eldorado.base.painel.dados import Sistema
    b, evs, logo = bancos["biblioteca"], [], (date.today() + timedelta(3)).isoformat()
    lidos = {"PAIS": ("SP", "nacional", "BR"), "GOIAS": ("RS", "estadual_go", "GO"), "GOIANIA": ("PA", "municipal_go", "GO"),
             "PAULISTA": ("SP", "estadual_outro_estado", "SP"), "MUNDO": ("IN", "internacional", "IN"), "NAO SE SABE": ("SP", None, "SP")}
    for lid, (uf, abrangencia, _) in lidos.items():
        for sufixo, fase in (("", "analise externa"), (" ENCERRADO", "arquivo")):
            evs += [*livro(lid + sufixo, fase), criar("livro.localizado", "t", {"livro_id": lid + sufixo, "uf": uf, "municipio": None, "motivo": "t"}, AGORA),
                    criar("livro.decupado", "t", {"livro_id": lid + sufixo, "validacao": "aprovado", "validado_em": AGORA, "inscricao_fim": logo,
                                                  "abrangencia": abrangencia, "situacao_prazo": "aberta" if fase != "arquivo" else "encerrada"}, AGORA)]
    assert gravador.aplicar(evs).ok
    certo = {lid: x[2] for lid, x in lidos.items()}
    sis = Sistema(_raiz(tmp_path))
    assert {lid: estado(uf, a) for lid, (uf, a, _) in lidos.items()} == {x["id"]: x["uf"] for x in sis.livros_abertos()} == certo
    assert {x["id"].removesuffix(" ENCERRADO"): x["uf"] for x in sis.livros_arquivados()} == certo
    assert {x["livro"]: x["uf"] for x in reunir(tmp_path, datetime.now(timezone.utc))["fecham_em_7_dias"]} == certo
    b.row_factory = sqlite3.Row
    assert {x["id"]: x["uf"] for x in tela_do_cartorio.montar(b, None)[0]["certidoes"] if x["id"] in certo} == certo


def test_o_codigo_do_livro_usa_a_mesma_certidao_das_telas(gravador, bancos):
    """O código (R25) escolhia a certidão por outra regra: a antiga, com o número do documento, vencia a do Claude."""
    from eldorado.base.comandante.organizar import classificar
    evs = [criar("documento.registrado", "t", {"url": "https://x/antigo.pdf", "sha256": "pdf-antigo", "tipo": "pdf", "obtido_em": AGORA, "oficial": 1}, AGORA),
           *_sem(livro("L'OREAL", "analise externa"), "Território", "Requisitos", "Área de atuação"),
           criar("livro.localizado", "t", {"livro_id": "L'OREAL", "uf": "SC", "municipio": None, "motivo": "t"}, AGORA)]
    for item, velho, lido in (("Território", "Santa Catarina", "nacional (Brasil) — inclui Goiânia-GO"), ("Área de atuação", "cultura", "saúde")):
        evs += [criar("certidao.gravada", "t", _certidao("L'OREAL", item, velho, fase="eldorado0").dados | {"documento_sha256": "pdf-antigo"}, AGORA),
                criar("certidao.gravada", "t", _certidao("L'OREAL", item, lido, fase="verificacao externa").dados | {"pagina": None}, AGORA)]
    assert gravador.aplicar(evs).ok
    [lv] = classificar(bancos["biblioteca"])
    assert (lv["local"], lv["area"], lv["abrangencia"]) == ("BR", "SAU", "nacional")


def test_o_edital_com_numero_proprio_nao_e_a_noticia_de_outro():
    """O livro do Edital de Circo (nº 9/2026) engoliu o de Artesanato (nº 12/2026): o mesmo prazo, a mesma secretaria e um título sem número."""
    from eldorado.base.comandante.organizar import _mesma_oportunidade, numero_no_arquivo

    def liv(i, nome, link, numero=None):
        return {"id": i, "titulo": nome, "nome": nome, "numero": numero, "ano": 2026, "prazo": "2026-04-13", "local": "GO", "codigo": "GO·CUL·PUB·PAR·?",
                "site": "goias.gov.br", "link": link, "fase": "arquivo", "itens": 5}
    s = "https://goias.gov.br/cultura/wp-content/uploads/sites/25/2026/08/"
    circo = liv("CIRCO", "circo goiano", s + "Edital-de-Circo-no-09-2026.pdf", "9")
    assert [numero_no_arquivo(s + x) for x in ("Edital-de-Danca-no-082026.pdf", "Edital%20n%C2%BA%20003-2026.pdf", "alteracao-01.2026-edital.pdf", "plano-2026.pdf")] \
        == ["8/2026", "3/2026", "", ""]
    for outro in ("Edital-de-Artesanato-no-12-2026.pdf", "Edital-de-Danca-no-082026.pdf"):
        assert _mesma_oportunidade([circo, liv("OUTRO", "", s + outro)]) == []
    for noticia in (s + "Aviso-do-edital-no-09-2026.pdf", s + "resumo.pdf", "https://goias.gov.br/cultura/noticia-sobre-o-edital/"):
        assert [x[:2] for x in _mesma_oportunidade([circo, liv("NOTICIA", "", noticia)])] == [("CIRCO", "NOTICIA")]


# 25/12/2026 · o título com o código da página («Edital nº 001/2026 &#8211; Inscrições abertas»): 185 livros vivos, 6 no Farol, 170 do Espião


def test_o_titulo_lido_na_pagina_vem_com_as_letras_dela():
    """O Espião tirava o título dos bytes da página: «&#8211;» ficava assim, e a página antiga (latin-1) perdia os acentos."""
    from eldorado.base.cerebro.pilotos import _ler
    from eldorado.motores.leitura import leitores
    pagina = "<html><head><title>Inscri\u00e7\u00f5es \u2013  Edital n\u00ba 1/2026 &#8211; A &amp; B</title></head><body><p>Edital aberto para OSC</p></body></html>"
    paginas = {"https://a.org.br/": pagina.encode("utf-8"), "https://b.org.br/": pagina.encode("cp1252"), "https://c.org.br/": b"<p>sem t\xc3\xadtulo</p>",
               "https://d.org.br/": "<title>Pr\u00c3\u00aamio &amp;#8211; ONG</title><p>Edital aberto</p>".encode()}
    ler = _ler(SimpleNamespace(buscar=lambda url: SimpleNamespace(conteudo=paginas[url])), leitores.padrao())
    certo = "Inscri\u00e7\u00f5es \u2013 Edital n\u00ba 1/2026 \u2013 A & B"
    assert [ler(u)[0] for u in paginas] == [certo, certo, "", "Pr\u00eamio \u2013 ONG"]


def test_o_codigo_da_pagina_no_titulo_nao_muda_o_livro(gravador, bancos, diario, tmp_path):
    """O mesmo título, com e sem o código, é o mesmo livro (R22); o excluído não renasce por causa dele; e o livro novo nasce com as letras."""
    velho, fora = "https://conorte.org.br/edital", "https://ongsbrasil.com.br/lista"
    sujo, limpo = "Edital de Seleção de Projetos Sociais &#8211; Arte &amp; Cultura", "Edital de Seleção de Projetos Sociais – Arte & Cultura"
    assert gravador.aplicar([_livro("VELHO", sujo, velho), _livro("FORA", sujo.replace("Edital", "Lista"), fora, uf="ES"),
                             criar("livro.excluido_logicamente", "t", {"id": "FORA", "justificativa_exclusao": "descartado na análise externa: é uma lista",
                                                                       "atualizado_em": AGORA}, AGORA)]).ok
    assert identidade.titulo_normal(sujo) == identidade.titulo_normal(limpo) == identidade.titulo_normal(sujo.replace("&", "&amp;"))
    idx = Indice(bancos["biblioteca"], MissaoOportunidades(), diario)
    assert idx.resolver(_achado(1, velho, titulo=limpo))[:2] == ("VELHO", False)
    assert idx.resolver(_achado(2, fora, titulo=limpo.replace("Edital", "Lista"), uf="ES"))[2].startswith(FORA)
    novo, criado, _ = idx.resolver(_achado(3, "https://saopiox.org.br/premio", titulo="PrÃªmio Dr. Pinotti &#8211; SaÃºde da Mulher"))
    [nasceu] = [e.dados for e in ler(tmp_path / "eventos") if e.tipo == "livro.criado"]
    assert criado and (nasceu["id"], nasceu["titulo"]) == (novo, "Prêmio Dr. Pinotti – Saúde da Mulher")
    assert idx.resolver(_achado(4, "https://saopiox.org.br/premio", titulo="PrÃªmio Dr. Pinotti &#8211; SaÃºde da Mulher"))[:2] == (novo, False)
    for certo in ("AÇÃO SOCIAL “IRM\u00c3\u201d – SÃO PAULO", "Ã", "A & B", "Edital «Cultura»"):            # o texto certo fica como está
        assert identidade.sem_codigo_de_pagina(certo) == certo


def test_a_tela_mostra_as_letras_e_nenhum_texto_de_fora_vira_codigo():
    """O que já está gravado aparece com as letras; «<», «>» e as aspas da página lida nunca abrem código no site."""
    from eldorado.base.painel.dados import _json
    lido = {"titulo": 'Edital &#8211; A &amp; B &amp;#8211; &ccedil;&#xE3;o&nbsp;1&#10;2 &quot;C&quot; D&#039;ouro', "link": "https://x.gov.br/?a=1&amp;b=2&copy=3",
            "de_fora": "&lt;img src=x onerror=&#92;&gt; &amp;lt;b&amp;gt; &naoexiste; &quotx; &ltb;", "limpo": 'Prêmio "Brasil" & Cia <b>'}
    assert json.loads(_json(lido)) == {
        "titulo": "Edital – A & B – ção 1 2 ”C” D’ouro", "link": "https://x.gov.br/?a=1&b=2&copy=3",
        "de_fora": "&lt;img src=x onerror=&#92;&gt; &lt;b&gt; &naoexiste; &quotx; &ltb;", "limpo": 'Prêmio "Brasil" & Cia <b>'}
