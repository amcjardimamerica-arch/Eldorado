"""O livro que o Claude leu no edital e deu por real não sai sozinho; o que saiu por engano volta (25/12/2026).

A titular decidiu em 04/11/2026 o destino de cada veredito do Claude no Chrome: «valido», «encerrada» e «arquivar» (real, fora do perfil) ficam no
banco; só «descartar» tira o livro. Duas regras automáticas, mais antigas, não olhavam o veredito:

  · «sem dados para o selo» (R27, de 26/10). O livro que encerrava perdia a estrela sem ganhar o selo, e o veredito importado na passagem ainda
    não estava no banco quando a regra corria. Dos 3.006 livros que ela tirou até 25/12/2026, o Claude tinha dado 389 por reais: a Margem Hub,
    contínua, a Comarca de Ipameri 02/2025, a Polícia Penal de Goiás 004/2026. Sem eles, a previsão da próxima edição não tinha de onde vir;
  · o portão da missão, quando barrava um livro já lido: a Lei Rouanet e as doações da Receita, do catálogo (R44), saíram do Farol no mesmo dia em
    que o Claude as deu por válidas.

`reais` diz quais livros essa leitura guarda; a validação e o expurgo perguntam a ela. `a_voltar` e `voltar` devolvem os que já tinham saído, a
cada passagem e uma vez cada: o que o Claude deu por real, para onde o veredito manda; o catálogo; o que tinha a estrela e o prazo certificado
quando encerrou, com o selo que faltou; e o que a própria fonte ainda diz aberto, para o Claude conferir (R39). O do catálogo volta também quando
sumiu dentro de outro livro, que depois foi descartado.
"""
from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from datetime import date
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

from ..missao import itens as I
from ..nucleo.eventos import Diario, agora
from .identidade import do_catalogo, quem_ficou

if TYPE_CHECKING:
    from ..nucleo.contratos import Achado

REAIS = ("valido", "encerrada", "arquivar")            # a tabela das quatro decisões (titular, 04/11/2026)
ENCERRAM = ("encerrada", "arquivar")
# as leituras de antes dessa tabela diziam o mesmo com outras palavras: contam junto com o prazo certificado
LIDAS_ANTES = frozenset({"aberta", "valida_aberta", "itens_do_edital", "ouro", "edicao_unica", "fluxo_continuo", "manter", "arquivada_encerrada"})
COM_OS_ITENS = LIDAS_ANTES - {"manter", "arquivada_encerrada"}        # destas, as que leram o edital: valem também contra o portão
SEM_DADOS = "sem dados para o selo"
PELO_PORTAO = "validação de 22/10/2026: não é oportunidade da missão"
PAGINA_DO_GOVERNO = f"{PELO_PORTAO}: página institucional do governo"
DE_CASA = ("", "GO", "BR", "IN")
SOBRE_A_LEITURA = "a exclusão automática não vale sobre a leitura do edital"
JA_ENCERRADA = f"a análise externa já tinha confirmado a oportunidade, encerrada ou fora do perfil: {SOBRE_A_LEITURA}"
JA_VALIDA = f"o Claude no Chrome já tinha dado o edital por válido: {SOBRE_A_LEITURA}"


def _sem_a_tabela(erro: sqlite3.OperationalError) -> dict[str, Any]:
    """O banco dos ensaios não tem todas as tabelas: ninguém a guardar. Qualquer outro erro continua subindo."""
    if "no such" in str(erro):
        return {}
    raise erro


def ultimos(con: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    """{livro: (a decisão, quando)} do último veredito do Claude no Chrome."""
    try:
        return {lid: (dec or "", em or "") for lid, dec, em in con.execute(
            "SELECT livro_id, lower(trim(decisao)), em FROM veredito WHERE id IN "
            "(SELECT MAX(id) FROM veredito WHERE origem LIKE '%chrome%' GROUP BY livro_id)")}
    except sqlite3.OperationalError as e:
        return _sem_a_tabela(e)


def reais(con: sqlite3.Connection) -> set[str]:
    """Os livros que a leitura do Claude guarda: o último veredito diz que a oportunidade existe e é do terceiro setor, aberta ou não. Menos quando
    o próprio veredito a dá como edital de prefeitura do interior de outro estado: esse sai do sistema (R52, de 10/11/2026, depois da tabela)."""
    from .auditoria import prefeitura_de_fora
    try:
        return {lid for lid, dec, motivo in con.execute(
            "SELECT livro_id, lower(trim(decisao)), motivo FROM veredito WHERE id IN "
            "(SELECT MAX(id) FROM veredito WHERE origem LIKE '%chrome%' GROUP BY livro_id)") if dec in REAIS and not prefeitura_de_fora(motivo)}
    except sqlite3.OperationalError as e:
        return set(_sem_a_tabela(e))


def encerrou_no_arquivo(con: sqlite3.Connection, livro: str, ultimo: tuple[str, str] | None) -> bool:
    """O veredito do Claude sobre um livro que JÁ estava no arquivo não gera passagem nova, e a decisão dele vale do mesmo jeito: o prazo fica
    encerrado até uma edição nova tirar o livro de lá. No catálogo, o descarte vira arquivo (R44)."""
    dec, em = ultimo or ("", "")
    if dec not in ENCERRAM and not (dec == "descartar" and do_catalogo(livro)):
        return False
    r = con.execute("SELECT p.fase, (SELECT MAX(x.em) FROM passagem x WHERE x.livro_id = p.livro_id AND x.para = 'arquivo') FROM passaporte p "
                    "WHERE p.livro_id = ?", (livro,)).fetchone()
    return bool(r and r[0] == "arquivo" and str(r[1] or "")[:19] <= em[:19])


def certidoes_em_pe(con: sqlite3.Connection, livro: str) -> dict[str, dict[str, Any]]:
    """As certidões do livro que a régua de hoje aceita: o selo nunca diminui, e uma que ela recusa daria um selo falso para sempre."""
    from .auditoria import recusa
    cur = con.execute("SELECT * FROM certidao WHERE livro_id = ? AND situacao IN ('comprovado', 'dispensado') ORDER BY id", (livro,))
    nomes = [c[0] for c in cur.description]
    todas = [dict(zip(nomes, r, strict=True)) for r in cur]
    return {k: c for k, c in I.melhor([c for c in todas if c["situacao"] == "dispensado" or not recusa(c)]).items() if I.resolvido(c)}


def _ja_tiveram_estrela(con: sqlite3.Connection, livros: set[str]) -> set[str]:
    """Os que um dia tiveram a estrela, pelos relatórios das etapas: ela viraria o selo quando o prazo encerrou."""
    return {r[0] for r in con.execute(
        f"SELECT livro_id FROM relatorio_etapa WHERE livro_id IN ({','.join('?' * len(livros))}) AND (gerou LIKE '%estrela bronze%' "
        "OR gerou LIKE '%estrela prata%' OR gerou LIKE '%estrela ouro%')", sorted(livros))}


def _portao(lv: dict[str, Any], hoje: date) -> str | None:
    from ..missao import portao
    return portao.motivo({"titulo": lv["titulo"], "orgao": lv["orgao"], "uf": lv["uf"], "url": lv["link_oficial"] or lv["link_divulgacao"]}, hoje.isoformat())


def _barrado(lv: dict[str, Any], hoje: date) -> bool:
    """O portão de hoje barraria este livro, que ninguém leu: a validação o tiraria de novo na passagem seguinte."""
    from .auditoria import HISTORICO
    m = _portao(lv, hoje)
    return bool(m) and m != "sem título" and not HISTORICO.search(m)


def vai_sair(con: sqlite3.Connection, livro: str, hoje: date) -> bool:
    """A validação tira este livro? O Claude o descartou (o do Farol espera a titular), ou o portão de hoje o barra e ninguém leu o edital. 25/12/2026:
    o do Movimento Bem Maior, com selo, foi reunido na mesma passagem ao livro da notícia do resultado, que o portão tirou logo depois."""
    if do_catalogo(livro):
        return False
    try:
        cur = con.execute("SELECT * FROM livro WHERE id = ?", (livro,))
        if (linha := cur.fetchone()) is None:
            return False
        lv = dict(zip([c[0] for c in cur.description], linha, strict=True))
        fase = con.execute("SELECT fase FROM passaporte WHERE livro_id = ?", (livro,)).fetchone()
        dec = con.execute("SELECT lower(trim(decisao)) FROM veredito WHERE livro_id = ? AND origem LIKE '%chrome%' ORDER BY id DESC LIMIT 1",
                          (livro,)).fetchone()
    except sqlite3.OperationalError as e:
        return bool(_sem_a_tabela(e))
    if dec and dec[0] == "descartar":
        return not fase or fase[0] != "farol"
    return not (dec and dec[0] in REAIS) and _barrado(lv, hoje)


def _porques(con: sqlite3.Connection, fora: dict[str, dict[str, Any]], decisao: dict[str, str], hoje: date) -> dict[str, str]:
    """{livro: por que ele volta}, só com a prova do próprio livro: a mesma que impede as duas regras de o tirarem de novo."""
    from ..missao.portao import DE_OUTRO_ESTADO
    from ..missao.regras_portao import _SITE_DE_GOIAS, PNCP_EDITAL
    from . import prazo_da_fonte
    saida: dict[str, str] = {}
    nao_lidos: list[str] = []
    so_pela_fonte: list[str] = []
    lidos = reais(con)
    for lid, lv in fora.items():
        sem_dados = (lv["justificativa_exclusao"] or "").startswith(SEM_DADOS)
        # o portão tirou também 17 credenciamentos de catadores de órgãos de outros estados: o defeito dele já foi corrigido, e trazê-los
        # de volta ao Farol é decisão da titular. O edital no site de um órgão de Goiás é de casa com qualquer UF gravada («Ocupa Goiás» tinha «RJ»)
        de_casa = ((lv["uf"] or "") in DE_CASA or bool(_SITE_DE_GOIAS.match(lv["link_oficial"] or ""))) \
            and (lv["abrangencia"] or "") not in ("estadual_outro_estado", "capital_outro_estado")
        if do_catalogo(lid):
            saida[lid] = "o catálogo das oportunidades conhecidas nunca sai do sistema (R44)"
        elif decisao[lid] in REAIS:
            if lid in lidos and (sem_dados or de_casa) and _portao(lv, hoje) != DE_OUTRO_ESTADO:
                saida[lid] = f"o Claude no Chrome leu o edital e deu a oportunidade por real («{decisao[lid]}»)"
        elif (sem_dados and decisao[lid] not in prazo_da_fonte.FORA_DO_PERFIL) or (de_casa and decisao[lid] in COM_OS_ITENS):
            nao_lidos.append(lid)
        elif de_casa and not decisao[lid] and (lv["justificativa_exclusao"] or "").startswith(PAGINA_DO_GOVERNO) \
                and PNCP_EDITAL.search(lv["link_oficial"] or lv["link_divulgacao"] or ""):
            # 01/01/2027: o edital do PNCP que a régua antiga tomou por menu do portal (Trindade, acolhimento de idosos, até 07/08/2027). A régua foi
            # corrigida em 31/12 e o livro seguiu fora; volta só enquanto a fonte o diz aberto, para o Claude conferir
            so_pela_fonte.append(lid)
    com_prazo = {r[0] for r in con.execute("SELECT DISTINCT c.livro_id FROM certidao c JOIN livro l ON l.id = c.livro_id WHERE l.situacao = 'excluido' "
                                           "AND c.item = 'Prazo de inscrição' AND c.situacao = 'comprovado'")}.intersection(nao_lidos)
    com_estrela, outros = _ja_tiveram_estrela(con, com_prazo), {}
    for lid in sorted(com_prazo):
        if (decisao[lid] in LIDAS_ANTES or lid in com_estrela) and "Prazo de inscrição" in certidoes_em_pe(con, lid):
            outros[lid] = "o prazo está certificado e o livro já teve a estrela: ao encerrar, faltou o selo" if lid in com_estrela else \
                f"o edital já tinha sido lido («{decisao[lid]}») e o prazo está certificado"
    for lid in prazo_da_fonte.abertos(con, hoje, [x for x in nao_lidos + so_pela_fonte if x not in outros]):
        outros[lid] = "a própria fonte ainda diz que a inscrição está aberta: o Claude confere (R39)"
    return saida | {lid: porque for lid, porque in outros.items() if not _barrado(fora[lid], hoje)}


def a_voltar(con: sqlite3.Connection, hoje: date) -> dict[str, dict[str, Any]]:
    """{livro: {"porque", "fase", "para", "motivo", "prazo", "selo", "confirmada", "certidoes"}}, dos que uma das duas regras tirou por engano; e
    {"unido": o livro vivo}, no que já tinha sido reunido a outro: a exclusão dele fazia recusar todo achado novo daquela oportunidade. O município
    de outro estado (R27) e o que saiu por decisão (o descarte do Claude, a titular) não entram aqui."""
    from . import auditoria, origem
    formato, con.row_factory = con.row_factory, sqlite3.Row
    try:
        fora = {r["id"]: dict(r) for r in con.execute(
            "SELECT l.*, p.fase, d.abrangencia, d.origem FROM livro l JOIN passaporte p ON p.livro_id = l.id JOIN livro_dados d ON d.livro_id = l.id "
            "WHERE (l.situacao = 'excluido' AND (l.justificativa_exclusao LIKE ? OR l.justificativa_exclusao LIKE ?) "
            "AND COALESCE(d.abrangencia, '') <> 'municipal_fora_go') OR (l.situacao = 'unido' AND l.id LIKE 'captacao-%') ORDER BY l.id",
            (f"{SEM_DADOS}%", f"{PELO_PORTAO}%"))}
        if not fora:
            return {}
        vereditos = ultimos(con)
        decisao = {lid: vereditos.get(lid, ("", ""))[0] for lid in fora}
        porques = _porques(con, fora, decisao, hoje)
        uniao = {r[0]: r[1] for r in con.execute("SELECT livro_unido, livro_que_fica FROM uniao ORDER BY em, rowid")}
        situacao = {r[0]: r[1] for r in con.execute("SELECT id, situacao FROM livro")}
        vivos = {lid for lid, s in situacao.items() if s not in ("excluido", "unido")}
        saida: dict[str, dict[str, Any]] = {}
        guardados = {lid: porques.pop(lid) for lid, lv in fora.items() if lv["situacao"] == "unido"}       # do catálogo, dentro de outro livro
        for lid in [x for x in fora if x in uniao and x not in guardados]:
            porque = porques.pop(lid, None)
            fica = quem_ficou(lid, uniao, vivos | porques.keys())
            if fica in vivos or fica in porques:
                saida[lid] = {"unido": fica}
            elif porque and (fica in fora or situacao.get(fica) == "unido"):
                # o livro a que foi reunido também saiu sozinho, e não tem prova sua; ou a união dá voltas (A em B, B em A) e não leva a livro nenhum
                porques[lid] = porque
        for lid, porque in guardados.items():
            fica = quem_ficou(lid, uniao, vivos | porques.keys())
            if situacao.get(fica) == "excluido" and fica not in porques:
                porques[lid] = f"{porque}, e o livro a que ele tinha sido reunido saiu"
        publicado = auditoria.publicacoes(con) if porques else {}
        for lid, porque in porques.items():
            lv, certas = fora[lid], certidoes_em_pe(con, lid)
            prazo = "encerrada" if decisao[lid] in ENCERRAM else auditoria.prazo(certas, {**lv, "publicado_em": publicado.get(lid)}, hoje)
            para = "arquivo" if prazo == "encerrada" else lv["fase"]
            if decisao[lid] == "valido" and lv["fase"] not in ("arquivo", "farol"):       # 04/11/2026: a aberta, ao Farol; a sem prazo aberto, ao arquivo
                para = "farol" if prazo == "aberta" else "arquivo"
            motivo = JA_ENCERRADA if decisao[lid] in ENCERRAM else auditoria.PRAZO_ENCERROU if prazo == "encerrada" else JA_VALIDA
            saida[lid] = {"porque": porque, "fase": lv["fase"], "para": para, "motivo": motivo, "prazo": prazo, "certidoes": certas,
                          "selo": lv["selo_livro"], "confirmada": lv["origem"] == origem.CONFIRMADO}
        return saida
    except sqlite3.OperationalError as e:
        return _sem_a_tabela(e)
    finally:
        con.row_factory = formato


def reabre(con: sqlite3.Connection | None, livro: str, a: Achado, hoje: date, paginas: Sequence[Any] = ()) -> bool:
    """O achado traz aberta a inscrição de um livro que saiu por «sem dados para o selo» e que ninguém leu? O livro volta com ele. A chave é do
    PROGRAMA, sem o número e o ano, e o banco não aceita duas iguais: a edição de 2027 de cada programa que saiu em 2026 por falta de dados seria
    recusada na entrada, todo ano."""
    from . import prazo_da_fonte
    if con is None or a.motor in prazo_da_fonte.NAO_SAO_A_FONTE:
        return False
    try:
        r = con.execute("SELECT l.titulo, l.orgao, l.uf, l.link_oficial, l.link_divulgacao FROM livro l LEFT JOIN livro_dados d ON d.livro_id = l.id "
                        "WHERE l.id = ? AND l.situacao = 'excluido' AND l.justificativa_exclusao LIKE ? "
                        "AND COALESCE(d.abrangencia, '') <> 'municipal_fora_go'", (livro, f"{SEM_DADOS}%")).fetchone()
    except sqlite3.OperationalError as e:
        return bool(_sem_a_tabela(e))
    if not r or ultimos(con).get(livro, ("", ""))[0] in prazo_da_fonte.FORA_DO_PERFIL:
        return False
    lv = dict(zip(("titulo", "orgao", "uf", "link_oficial", "link_divulgacao"), r, strict=True))
    return bool(prazo_da_fonte.do_achado(a.dados or {}, a.publicado_em, hoje, paginas)) and not _barrado(lv, hoje)


def voltar(con: sqlite3.Connection, diario: Diario, voltam: dict[str, dict[str, Any]], hoje: date) -> int:
    """Traz de volta os de `a_voltar`: a passagem para onde o veredito manda, ou só a situação da etapa em que o livro estava, com o relatório do
    porquê; e o selo (ou a estrela) pela régua de hoje, na mesma hora: a regra do expurgo corre logo depois, nesta mesma passagem."""
    from . import selos
    from .analise_externa import levar
    from .passaporte import SITUACAO, Passaporte
    cartorio, n = SimpleNamespace(passaporte=Passaporte(con, diario, maximo=10)), 0
    for lid, x in voltam.items():
        if x.get("unido"):
            diario.emitir("livro.situacao", "auditoria", {"id": lid, "situacao": "unido", "atualizado_em": agora()})
            continue
        gerou = f"o livro voltou ao sistema: {x['porque']}"
        if x["para"] == x["fase"] or not levar(cartorio, lid, x["para"], x["motivo"], gerou):
            diario.emitir("relatorio.etapa", "auditoria", {"livro_id": lid, "fase": x["fase"], "em": agora(), "analise": "interna", "gerou": gerou,
                                                           "aprendeu": None, "faltou": ", ".join(I.faltando(x["certidoes"])) or None})
            diario.emitir("livro.situacao", "auditoria", {"id": lid, "situacao": SITUACAO.get(x["fase"], "em trabalho"), "atualizado_em": agora()})
        selos.calcular(diario, lid, x["certidoes"], [], hoje.year, x["prazo"], x["selo"], x["confirmada"])
        n += 1
    return n
