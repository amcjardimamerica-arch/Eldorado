"""O prazo que a própria fonte informa (25/12/2026).

A página da oportunidade diz «inscrições até 19 de março de 2027». O Interceptador, procurando em outro documento o que faltava, grava «16/04 a
25/05/2026», e o livro encerra: a última certidão automática decidia sozinha, e o prazo da fonte não contava para nada. Em 25/12/2026 eram 24
livros no arquivo e 8 excluídos por «sem dados» com a inscrição aberta na própria fonte, nenhum lido pelo Claude no Chrome. Em Goiás, os editais
PNAB 01 e 07/2026 de Aparecida e o 01/2026 de Brazabrantes fecharam assim, antes da hora.

O prazo da fonte é INDÍCIO, não certidão (em 2 de 7 conferidos a data era de outra coisa): não dá estrela e não leva ao Farol. Ele só impede que
o sistema feche a porta sozinho:

  · o livro cuja fonte diz que a inscrição está aberta não sai por «sem dados para o selo» (`comandante/biblioteca.py`);
  · o que encerrou só por certidão automática, contra a fonte ou contra outra certidão automática, vai à lista do dia do Claude no Chrome, que
    confere a data no edital (`em_duvida`).
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Iterable, Sequence
from datetime import date
from typing import Any

from ..missao import itens as I

ITEM = "Prazo de inscrição"
# trazem o que falta a um livro, lido em OUTRO documento: a data deles não é a palavra da fonte da oportunidade
NAO_SAO_A_FONTE = ("interceptador", "analise-externa")
POR_LOTE = 10
# a decisão de quem leu o edital que não é sobre o prazo: outra data não muda o que o programa é
FORA_DO_PERFIL = frozenset({"arquivar", "descartar", "descartada", "inaplicavel", "valida_fora_abrangencia"})
PRORROGA = re.compile(r"(?i)prorrog|retific|novo prazo|prazo (?:estendido|ampliado)")
_COM_PRAZO = re.compile(r'"Prazo de inscri|"prazo": ?true|"fim": ?["{]')
_FALA = re.compile(r"(?i)inscri|submiss|propostas?|candidat|envio|recebimento|prazo")
_DE_OUTRA_COISA = re.compile(r"(?i)vincula[çc][ãa]o\s+de\s+contrato|execu[çc][ãa]o|vig[êe]ncia|entrevista|recurso|resultado")


def _ate_a_data(x: dict[str, Any]) -> str:
    """31/12/2026: o trecho até a data do prazo. «…até 25 de março de 2027. O resultado final…» era recusado pela palavra da frase seguinte."""
    from . import datas_da_inscricao as D
    alvo = D.escritas(str(x["valor"]))[-1:]
    m = next((m for m in D._SO.finditer(x["trecho"]) if alvo and D._chave(m.group("fim"))[1:] == alvo[0][1:]), None)
    return x["trecho"][:m.end()] if m else x["trecho"]


def tem_prazo(bruto: str | None) -> bool:
    """O achado traz algum prazo? (o texto dos dados, antes de abri-lo: a maioria não traz)"""
    return bool(_COM_PRAZO.search(bruto or ""))


def dia(v: Any) -> date | None:
    """A data de um campo da fonte: o texto («2026-10-30 23:59:00») ou o registro ({"date": …}) que os portais entregam."""
    v = v.get("date") if isinstance(v, dict) else v
    try:
        return date.fromisoformat(str(v)[:10]) if v else None
    except ValueError:
        return None


def e_do_livro(titulo: str | None, links: Iterable[str | None], do_livro: Iterable[str | None]) -> bool:
    """O achado fala mesmo deste livro? O título genérico («Chamamento Público nº 1/2026») só prova pelo endereço (R22): até 24/12/2026 ele entrava
    no livro de outro ato."""
    from .identidade import _link, generico, titulo_normal
    return not generico(titulo_normal(titulo)) or bool({_link(u) for u in links} & {_link(u) for u in do_livro} - {""})


def do_achado(dados: dict[str, Any], publicado: str | None, hoje: date, paginas: Sequence[Any] = ()) -> dict[str, Any] | None:
    """O prazo ABERTO, com data, que o achado mostra: {"fim", "como", "valor", "trecho", "pagina"}; None quando não há. `como`: o «item» que o
    motor extraiu com as suas regras; o «texto» do documento, enquanto as páginas estão no banco; o «campo» de fim que o portal entrega (sem
    trecho, não serve de prova); ou o «trecho» das datas que o motor guardou, só o que fala da inscrição."""
    from . import auditoria, certificacao

    def lido(x: dict[str, Any] | None, como: str) -> dict[str, Any] | None:
        if not x or not x.get("valor"):
            return None
        situacao, _, fim = auditoria.ler_prazo(str(x["valor"]), False, auditoria.referencia_do_prazo(x, publicado, hoje), hoje)
        if situacao != "aberta" or not fim or fim < hoje:
            return None
        return {"fim": fim, "como": como, "valor": str(x["valor"])[:300], "trecho": str(x.get("trecho") or "")[:500], "pagina": x.get("pagina")}

    item = (dados.get("itens") or {}).get(ITEM)
    if isinstance(item, dict) and item.get("valor") and not auditoria.conferir_certidao(ITEM, str(item["valor"])):
        return lido(item, "item")                          # a regra do próprio motor leu o prazo: fechado ou aberto, é a palavra da fonte
    if paginas and (x := lido(certificacao.localizar(ITEM, list(paginas)), "texto")):
        return x
    fim = dia(dados.get("fim"))
    if fim and fim >= hoje:
        return {"fim": fim, "como": "campo", "valor": None, "trecho": "", "pagina": None}
    datas = [t.get("trecho") or "" for t in ((dados.get("canivete") or {}).get("datas") or [])
             if isinstance(t, dict) and t.get("prazo") and str(t.get("data") or "") >= hoje.isoformat()]

    def serve(y: dict[str, Any] | None) -> bool:
        return bool(y and _FALA.search(y["trecho"]) and not _DE_OUTRA_COISA.search(_ate_a_data(y)))

    x = certificacao.localizar(ITEM, [certificacao.Pagina("", n + 1, t) for n, t in enumerate(datas)]) if datas else None
    if not serve(x):                                       # os trechos são soltos: juntos, um atrapalha o outro
        x = next((y for t in datas if serve(y := certificacao.localizar(ITEM, [certificacao.Pagina("", 1, t)]))), None)
    if not x:
        return None
    return lido({**x, "pagina": None}, "trecho")           # o trecho da data não diz a página


def abertos(con: sqlite3.Connection, hoje: date, livros: Iterable[str] | None = None) -> dict[str, dict[str, Any]]:
    """{livro: o prazo aberto que a fonte informa}, pelo achado mais recente que o traz; `visto` é a primeira vez que esse mesmo fim apareceu no
    livro. Sem `livros`, os do arquivo."""
    if livros is None:
        quais, onde = [], "l.situacao NOT IN ('excluido', 'unido') AND p.fase = 'arquivo'"
    else:
        quais = sorted(set(livros))
        onde = f"a.livro_id IN ({','.join('?' * len(quais))})"
        if not quais:
            return {}
    saida: dict[str, dict[str, Any]] = {}
    visto: dict[tuple[str, date], str] = {}
    try:
        linhas = con.execute(
            "SELECT a.id, a.livro_id, a.motor, a.titulo, a.link_oficial, a.link_divulgacao, a.publicado_em, a.encontrado_em, a.dados, l.link_oficial, "
            "l.link_divulgacao "
            f"FROM achado a JOIN livro l ON l.id = a.livro_id JOIN passaporte p ON p.livro_id = l.id WHERE a.decisao = 'aceito' AND {onde} "
            f"AND a.motor NOT IN ({','.join('?' * len(NAO_SAO_A_FONTE))}) ORDER BY a.encontrado_em, a.rowid", (*quais, *NAO_SAO_A_FONTE))
        for aid, lid, motor, titulo, oficial, divulga, publicado, em, bruto, *do_livro in linhas:
            if not tem_prazo(bruto) or not e_do_livro(titulo, (oficial, divulga), do_livro):
                continue
            x = do_achado(json.loads(bruto), publicado, hoje)
            if x:
                saida[lid] = x | {"achado": aid, "motor": motor, "titulo": titulo or "", "link": oficial or divulga or "", "encontrado_em": em or "",
                                  "visto": visto.setdefault((lid, x["fim"]), em or "")}
    except (sqlite3.Error, ValueError):                    # o banco sem as tabelas (os ensaios), ou um achado ilegível: vale o que já foi lido
        pass
    return saida


def contraditas(con: sqlite3.Connection, hoje: date) -> dict[str, dict[str, Any]]:
    """{livro: o prazo aberto que uma certidão automática diz}, no livro do arquivo que outra automática encerrou. Vinha de duas páginas lidas no
    mesmo minuto, e valia a última gravada: o chamamento 01/2026 de um CMDCA, com inscrições até 05/11/2027, encerrou pela data da publicação."""
    from . import auditoria
    por: dict[str, list[dict[str, Any]]] = {}
    formato, con.row_factory = con.row_factory, sqlite3.Row
    try:
        for c in con.execute("SELECT c.* FROM certidao c JOIN passaporte p ON p.livro_id = c.livro_id JOIN livro l ON l.id = c.livro_id "
                             "WHERE c.item = ? AND c.situacao = 'comprovado' AND p.fase = 'arquivo' AND l.situacao NOT IN ('excluido', 'unido') "
                             "ORDER BY c.id", (ITEM,)):
            por.setdefault(c["livro_id"], []).append(dict(c))
        publicado = auditoria.publicacoes(con) if por else {}
    except sqlite3.Error:
        return {}
    finally:
        con.row_factory = formato
    saida: dict[str, dict[str, Any]] = {}
    for lid, cs in por.items():
        if len(cs) < 2 or any(c.get("fase") in (*I.LEU_O_EDITAL, *I.FASES_VALIDADAS) for c in cs):
            continue
        for c in cs:
            situacao, _, fim = auditoria.ler_prazo(str(c["valor"] or ""), False, auditoria.referencia_do_prazo(c, publicado.get(lid), hoje), hoje)
            if situacao == "aberta" and fim and fim >= hoje:
                saida[lid] = {"fim": fim, "como": "certidão", "valor": c["valor"], "trecho": str(c["trecho"] or "")[:500], "motor": "certidão automática",
                              "titulo": "", "link": "", "encontrado_em": c["em"] or "", "visto": c["em"] or ""}
    return saida


def fechado_por_decisao(con: sqlite3.Connection, livro: str, desde: str | None) -> bool:
    """O livro não espera outra data: a titular o arquivou, o Claude disse que o programa está fora do perfil, ou quem leu o edital decidiu depois
    de `desde`. O catálogo (R44) espera sempre: o descarte dele vira arquivo, «à espera da próxima edição» (R65)."""
    from .auditoria import da_titular
    if da_titular(con, livro):
        return True
    v = con.execute("SELECT lower(trim(decisao)), em FROM veredito WHERE livro_id = ? ORDER BY em DESC, id DESC LIMIT 1", (livro,)).fetchone()
    if not v:
        return False
    return (v[0] in FORA_DO_PERFIL and not livro.startswith("captacao-")) or str(desde or "")[:19] <= str(v[1] or "")[:19]


def em_duvida(con: sqlite3.Connection, hoje: date, limite: int = POR_LOTE) -> dict[str, dict[str, str]]:
    """Os livros do arquivo que o Claude no Chrome confere no edital: {livro: {"ate", "motor", "link", "trecho"}}. A fonte, ou outra certidão, diz
    que a inscrição ainda está aberta. Uma vez por data: o livro sai da lista quando o Claude decide depois de ela aparecer. O prazo que alguém já
    leu no edital só é conferido de novo se a fonte fala em prorrogação. Na ordem do Comandante (R38), e sem o que fica guardado (R70)."""
    from ..comandante.cartorio import chave_de_busca
    from ..missao.fora_de_goias import so_guardado
    from .auditoria import da_titular
    achados = contraditas(con, hoje) | abertos(con, hoje)
    for lid in da_titular(con) & achados.keys():           # 25/12/2026: o que ela arquivou, ou o livro a que foi reunido, não se pergunta de novo
        achados.pop(lid)
    fila = []
    try:
        for lid, x in achados.items():
            r = con.execute("SELECT l.titulo, l.orgao, l.uf, l.link_oficial, l.link_divulgacao, d.inscricao_fim, d.abrangencia, d.esfera, "
                            "EXISTS (SELECT 1 FROM certidao c WHERE c.livro_id = l.id AND c.item = ? AND c.situacao = 'comprovado' "
                            f"AND c.fase IN ({','.join('?' * len(I.LEU_O_EDITAL))})) FROM livro l JOIN livro_dados d ON d.livro_id = l.id "
                            "WHERE l.id = ?", (ITEM, *I.LEU_O_EDITAL, lid)).fetchone()
            if not r or (r[5] and x["fim"] <= (dia(r[5]) or x["fim"])) or r[6] == "municipal_fora_go":
                continue
            if so_guardado(lid, r[6], r[7], " ".join(str(t or "") for t in (r[0], r[1], r[3], r[4]))):
                continue
            if (r[8] and not PRORROGA.search(f"{x['titulo']} {x['trecho']}")) or fechado_por_decisao(con, lid, x["visto"]):
                continue
            fila.append((chave_de_busca(r[6], r[2], x["fim"].isoformat(), hoje.isoformat()), lid, x, r[3] or r[4] or ""))
    except sqlite3.Error:                                  # o banco sem as tabelas (os ensaios): nada a conferir
        return {}
    return {lid: {"ate": x["fim"].isoformat(), "motor": x["motor"], "link": x["link"] or do_livro, "trecho": x["trecho"][:300]}
            for _, lid, x, do_livro in sorted(fila, key=lambda t: t[:2])[:limite]}
