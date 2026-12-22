"""20/12/2026 (R65): cada livro da fila tem uma solução — ouro ou dispensa; prata e bronze só com a informação parcial
depois dos meios do sistema. A dispensa continua só pelo Claude no Chrome (R11): o livro sem estrela fica para o Chrome."""
from datetime import date

from conftest import AGORA, ev

from eldorado.base.cartorio import auditoria as A
from eldorado.base.comandante import solucao as S
from eldorado.base.nucleo.eventos import ler

HOJE = date(2026, 12, 20)
DOZE = {"Objeto": "apoio a projetos comunitários", "Prazo de inscrição": "até 30 de dezembro de 2026",
        "Resultado": "até 30 de janeiro de 2027", "Prazo de recurso": "5 dias úteis", "Valor": "R$ 50.000,00",
        "Órgão / financiador": "Instituto Exemplo", "Território": "Brasil", "Esfera": "federal", "Requisitos": "OSC com CNPJ ativo",
        "Anexos": "formulário de inscrição", "Modalidade": "chamamento", "Área de atuação": "assistência social"}


def _livro(i, fase, certs, origem="candidato", fase_cert="certificacao", situacao_cert="comprovado"):
    caminho = {"preparacao": ["recepcao", "certificacao", "preparacao"],
               "analise externa": ["recepcao", "certificacao", "preparacao", "analise externa"],
               "farol": ["recepcao", "certificacao", "farol"]}[fase]
    evs = [ev("livro.criado", id=i, missao="oportunidades", chave=f"k{i}", titulo=f"Chamada pública de projetos sociais {i}",
              orgao="Instituto Exemplo", uf="GO", link_oficial=f"https://www.institutoexemplo.org.br/chamada-{i}", estrela="sem",
              selo_livro="sem", informacoes_validadas=0, situacao="em trabalho", criado_em=AGORA, atualizado_em=AGORA)]
    de = None
    for para in caminho:
        evs.append(ev("livro.passagem", livro_id=i, de=de, para=para, em=AGORA, autorizado_por="regencia"))
        de = para
    for item, valor in certs.items():
        evs.append(ev("certidao.gravada", livro_id=i, item=item, valor=valor, trecho=valor, pagina=1, fase=fase_cert,
                      situacao=situacao_cert if item == "Prazo de inscrição" else "comprovado", em=AGORA))
    evs.append(ev("livro.decupado", livro_id=i, validacao="aprovado", validado_em=AGORA, situacao_prazo="sem prazo", inscricao_fim=None,
                  origem=origem, origem_motivo="teste"))
    return evs


def _fases(b):
    return dict(b.execute("SELECT livro_id, fase FROM passaporte").fetchall())


def test_a_decisao_de_cada_caso():
    assert S.decidir("analise externa", "sem", "encerrada", False, True) == "encerrada"
    assert S.decidir("analise externa", "ouro", "aberta", False, True) == "ouro"
    assert S.decidir("analise externa", "prata", "aberta", False, True) == "parcial prata"
    # titular, 22/12/2026 («Só depois do Chrome»): o bronze só vai ao Farol depois que o Claude no Chrome o lê
    assert S.decidir("analise externa", "bronze", "aberta", False, True, lido=True) == "parcial bronze"
    assert S.decidir("analise externa", "bronze", "aberta", False, True) == "chrome"
    assert S.decidir("preparacao", "bronze", "aberta", False, True) == "chrome"         # o teto da R26 leva o bronze ao Chrome
    assert S.decidir("preparacao", "bronze", "aberta", False, False) == "em busca"      # o Interceptador ainda tem tentativas
    assert S.decidir("preparacao", "prata", "aberta", False, True) == "parcial prata"   # o teto da R26
    assert S.decidir("analise externa", "sem", "sem prazo", True, True) == "catalogo"
    assert S.decidir("analise externa", "sem", "sem prazo", False, True) == "chrome"    # R11 e R39: só o Chrome dispensa
    assert S.decidir("preparacao", "sem", "sem prazo", False, False) == "em busca"


def test_a_fila_tem_solucao_e_o_sem_estrela_fica_para_o_chrome(gravador, bancos, diario, tmp_path):
    prazo = {"Prazo de inscrição": "até 30 de dezembro de 2026", "Objeto": "apoio a projetos comunitários"}
    evs = (_livro("O", "analise externa", DOZE, origem="confirmado") + _livro("P", "analise externa", prazo, origem="confirmado")
           + _livro("B", "analise externa", prazo) + _livro("L", "analise externa", prazo, fase_cert="verificacao externa")
           + _livro("N", "analise externa", {"Objeto": "apoio"})
           + _livro("E", "analise externa", {"Prazo de inscrição": "25 de fevereiro a 25 de março de 2021"})
           + _livro("Q", "preparacao", prazo))
    assert gravador.aplicar(evs).ok
    b = bancos["biblioteca"]
    ensaio = S.resolver_fila(b, diario, HOJE, ensaio=True)
    assert {k: ensaio[k] for k in ("ouro", "parcial prata", "parcial bronze", "encerrada", "chrome", "em busca")} == \
        {"ouro": 1, "parcial prata": 1, "parcial bronze": 1, "encerrada": 1, "chrome": 2, "em busca": 1}
    assert not list(ler(tmp_path / "eventos")), "o ensaio não move nada"
    res = S.resolver_fila(b, diario, HOJE)
    assert res["movidos"] == 4
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    fase = _fases(b)
    assert (fase["O"], fase["P"], fase["L"], fase["E"]) == ("farol", "farol", "farol", "arquivo")
    assert fase["B"] == "analise externa", "o bronze que o Chrome não leu fica para o Chrome (titular, 22/12/2026)"
    assert fase["N"] == "analise externa", "o sem estrela não sai sem o Claude no Chrome (R11, R39)"
    assert fase["Q"] == "preparacao", "na preparação com tentativas, o livro segue em busca"
    faltou = b.execute("SELECT faltou FROM relatorio_etapa WHERE livro_id = 'P' ORDER BY rowid DESC LIMIT 1").fetchone()[0]
    assert "Valor" in faltou, "a solução parcial registra o que faltou"


def test_o_parcial_no_farol_nao_volta(gravador, bancos, diario, tmp_path):
    """A certidão "contínuo" do Chrome que a régua antiga contestou volta a valer; o livro vai ao Farol e não volta (sem laço)."""
    assert gravador.aplicar(_livro("M", "analise externa", {"Prazo de inscrição": "contínuo", "Objeto": "financiamento de projetos"},
                                   fase_cert="verificacao externa", situacao_cert="contestado")).ok
    b = bancos["biblioteca"]
    res = S.resolver_fila(b, diario, HOJE)
    assert res["parcial bronze"] == 1 and res["certidoes_reabilitadas"] == 1
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _fases(b)["M"] == "farol"
    for _ in range(2):
        A.farol_so_com_prazo_aberto(b, diario)
        A.farol_sem_prazo_ao_chrome(b, diario, HOJE.isoformat())
        assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _fases(b)["M"] == "farol", "o livro parcial no Farol não volta ao Chrome"


def test_o_catalogo_sem_edital_espera_no_arquivo_e_nao_volta_ao_chrome(gravador, bancos, diario, tmp_path):
    assert gravador.aplicar(_livro("captacao-900", "analise externa", {"Objeto": "fundo estadual"})).ok
    b = bancos["biblioteca"]
    assert S.resolver_fila(b, diario, HOJE)["catalogo"] == 1
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _fases(b)["captacao-900"] == "arquivo"
    A.farol_sem_prazo_ao_chrome(b, diario, HOJE.isoformat())
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _fases(b)["captacao-900"] == "arquivo", "o catálogo sem edital não volta ao Chrome a cada passagem (R44)"


def test_o_catalogo_que_sai_do_farol_sem_prazo_nao_vai_ao_chrome(gravador, bancos, diario, tmp_path):
    assert gravador.aplicar(_livro("captacao-901", "farol", {"Objeto": "fundo estadual"})).ok
    b = bancos["biblioteca"]
    A.farol_so_com_prazo_aberto(b, diario)
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert _fases(b)["captacao-901"] == "arquivo"
