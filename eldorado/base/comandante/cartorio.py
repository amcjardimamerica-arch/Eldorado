"""O COMANDANTE DO CARTÓRIO (titular, 02/11/2026 — R37 e R38).

Nenhuma parte do Eldorado é linha de produção. O Cartório está sob o comando do Comandante, que analisa cada uma das 5
etapas, faz o Cartório certificar os itens e coordena cada livro entre elas — e entrega ao Farol ou ao arquivo tudo o que
os motores (inclusive o Espião) geram. O que é automático são só as escadas dos motores: dentro de cada etapa, buscam a
oportunidade de cada livro até os 12 itens.

O que o Comandante decide, a cada passagem:
  - O DESTINO de cada livro na preparação: prazo encerrado → arquivo; completo (12 itens comprovados ou dispensados) ou
    sem mais nada a buscar → validação (que decide Farol, arquivo ou Chrome); prazo aberto SEM link oficial → Claude no
    Chrome (que acha o edital oficial); sem prazo e sem link oficial (SEM DADOS) → verificação externa: o Chrome acha a
    oportunidade oficial ou valida o expurgo (R42, 03/11/2026).
  - O TRABALHO do Interceptador e do Chrome: só os livros com o link oficial e com item faltando (nada de buscar o que não
    tem link oficial nem o que já está completo).
  - A ORDEM: Goiás → Brasil (nacional) → internacional → outras capitais e estados; dentro de cada um, as abertas que
    fecham antes.
  - O DOCUMENTO OFICIAL perseguido: o edital, com todas as regras da oportunidade; no regime de incentivo fiscal por lei
    (Rouanet, Goyazes, fundos da criança e do idoso…) não há edital comum: a lei e o chamamento são o documento oficial.
  - As BUSCAS do Espião seguem a mesma ordem de território.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

from ..missao import itens as I
from ..nucleo.registro import instanciar

ORDEM_TERRITORIO = ("Goiás", "Brasil", "internacional", "outras capitais e estados")


def territorio(abrangencia: str | None, uf: str | None = None) -> int:
    """0 Goiás · 1 Brasil (nacional) · 2 internacional · 3 outras capitais, estados e municípios."""
    a, u = (abrangencia or "").lower(), (uf or "").upper()
    if a in ("estadual_go", "municipal_go") or u == "GO":
        return 0
    if a == "nacional" or u == "BR":
        return 1
    if a == "internacional":
        return 2
    return 3


def chave_de_busca(abrangencia: str | None, uf: str | None, fim: str | None, hoje: str, faltam: int = 0) -> tuple:
    aberta = bool(fim and fim >= hoje)
    return (territorio(abrangencia, uf), 0 if aberta else 1, fim or "9999", faltam)


def pode_buscar(link_oficial: str | None, completo: bool) -> tuple[bool, str]:
    if completo:
        return False, "completo: nada a buscar"
    if not link_oficial:
        return False, "sem link oficial: a escada não tem o que perseguir"
    return True, "com link oficial e item faltando"


def documento_oficial(regime: str | None) -> str:
    return "a lei e o chamamento" if regime == "incentivo_fiscal" else "o edital, com todas as regras da oportunidade"


def peso_espiao(familia: str) -> float:
    """A ordem de território nas buscas do Espião: Goiás primeiro, depois o Brasil, depois o internacional."""
    f = familia.lower()
    if "goias" in f:
        return 1.6
    if "internacional" in f or f.startswith(("en_", "es_", "fr_", "de_", "it_")) or len(f) == 2:
        return 0.8
    return 1.0


def candidatos(con: sqlite3.Connection, hoje: str) -> dict[str, list[str]]:
    from ...motores.pilotos.interceptador import fila, no_teto
    na_fila = {lv.id for lv in fila(con, hoje)}
    teto = no_teto(con)                   # R26 (14/12/2026): as 2 tentativas do Interceptador já feitas
    con.row_factory = None
    certs: dict[str, set[str]] = {}
    for lid, it in con.execute("SELECT livro_id, item FROM certidao WHERE situacao IN ('comprovado', 'dispensado')"):
        certs.setdefault(lid, set()).add(it)
    out: dict[str, list[str]] = {"encerrados": [], "completos": [], "sem_o_que_buscar": [], "ao_chrome_sem_link": [], "sem_dados": [],
                                 "ao_chrome_duas_tentativas": []}
    for lid, fim, oficial in con.execute(
            "SELECT l.id, d.inscricao_fim, l.link_oficial FROM passaporte p JOIN livro l ON l.id = p.livro_id "
            "JOIN livro_dados d ON d.livro_id = l.id WHERE p.fase = 'preparacao' AND l.situacao NOT IN ('excluido', 'unido') "
            "AND COALESCE(d.validacao, '') <> 'expurgado'"):
        if fim and fim < hoje:
            out["encerrados"].append(lid)
        elif set(I.DOZE) <= certs.get(lid, set()):
            out["completos"].append(lid)
        elif not oficial:
            # 14/11/2026 (R55, I8, que revoga a R42 neste ponto): antes do Chrome, uma rodada do Interceptador — o livro sem
            # link oficial que está na fila (a verificação prévia ainda não rodou) espera a sua vez na preparação
            if lid not in na_fila:
                out["ao_chrome_sem_link" if fim else "sem_dados"].append(lid)
        elif lid in teto:
            # 14/12/2026 (R26, parecer P2): depois da 2ª tentativa sem completar, o livro com link vai ao Claude no Chrome com a
            # lista do que buscar — antes ficava na fila sem teto e, sem prazo, parado na preparação (es_esteira_parada 133)
            out["ao_chrome_duas_tentativas"].append(lid)
        elif lid not in na_fila:
            out["sem_o_que_buscar"].append(lid)
    return out


def sem_origem_confirmada(con: sqlite3.Connection, livros: list[str]) -> set[str]:
    """Os livros cuja origem está registrada e NÃO é a confirmada no site oficial (R10: sem ela não há ouro). Sem o registro
    da origem no banco (o esquema antigo), nenhum."""
    if not livros:
        return set()
    try:
        origem = dict(con.execute(f"SELECT livro_id, origem FROM livro_dados WHERE livro_id IN ({','.join('?' * len(livros))})", livros).fetchall())
    except sqlite3.Error:
        return set()
    return {lid for lid in livros if lid in origem and origem[lid] != "confirmado"}


def o_que_falta(con: sqlite3.Connection, lid: str) -> list[str]:
    """R26: a lista do que buscar que acompanha o livro ao Chrome — os itens dos 12 ainda sem certidão comprovada ou dispensada."""
    feitos = {r[0] for r in con.execute("SELECT item FROM certidao WHERE livro_id = ? AND situacao IN ('comprovado', 'dispensado')", (lid,))}
    return [i for i in I.DOZE if i not in feitos]


def leituras_orfas(con: sqlite3.Connection, hoje: str) -> list[tuple]:
    """Os achados pendentes de dia anterior cujo livro pedido (dados.livro_id) já saiu da esteira: arquivo, excluído ou unido."""
    try:
        return con.execute(
            "SELECT a.id, a.motor, a.encontrado_em, COALESCE(a.link_oficial, a.link_divulgacao), l.id, "
            "CASE WHEN l.situacao IN ('excluido', 'unido') THEN l.situacao ELSE p.fase END "
            "FROM achado a JOIN livro l ON l.id = json_extract(a.dados, '$.livro_id') LEFT JOIN passaporte p ON p.livro_id = l.id "
            "WHERE a.livro_id IS NULL AND COALESCE(a.decisao, 'pendente') = 'pendente' AND COALESCE(a.encontrado_em, '') < ? "
            "AND (p.fase = 'arquivo' OR l.situacao IN ('excluido', 'unido'))", (hoje,)).fetchall()
    except sqlite3.Error:
        return []


def comandar(con: sqlite3.Connection, diario, missao, hoje: str | None = None, parados: dict[str, list[str]] | None = None) -> dict[str, Any]:
    """Uma passagem do Comandante sobre o Cartório: o destino de cada livro parado na preparação. `parados`: os `candidatos` já lidos deste banco."""
    from ..cartorio.cartorio import Cartorio
    from .solucao import ja_nesta_passagem
    hoje = hoje or date.today().isoformat()
    # 25/12/2026 (R26, R37): só o livro PARADO na preparação. O que a validação desta passagem moveu ainda não está no banco, e o Comandante decidia pelo de
    # antes dela: de 22 a 25/12, 61 dos 132 livros que ele levou ao Claude (6 que a validação tinha arquivado, 31 com o pedido de itens que a passagem
    # acabara de achar, 5 como «sem prazo» com o prazo achado). A passagem seguinte, com o banco em dia, decide sobre eles
    ja = ja_nesta_passagem(diario)
    c = {k: [lid for lid in v if lid not in ja] for k, v in (candidatos(con, hoje) if parados is None else parados).items()}
    cart = Cartorio(con, missao, diario)
    destino: dict[str, int] = {}
    conta = lambda k, ok: destino.__setitem__(k, destino.get(k, 0) + int(ok))  # noqa: E731
    for lid in c["encerrados"]:
        ok, _ = cart.passaporte.mover(lid, "arquivo", "o Comandante arquivou: o prazo encerrou na preparação",
                                      {"gerou": "prazo encerrado", "analise": "interna"})
        conta("arquivo", ok)
    for lid in c["ao_chrome_sem_link"]:
        ok, _ = cart.passaporte.mover(lid, "analise externa", "o Comandante enviou ao Claude no Chrome: prazo aberto sem link oficial (achar o edital oficial)",
                                      {"gerou": "sem link oficial: a escada não tem o que perseguir", "analise": "interna"})
        conta("analise externa", ok)
    for lid in c["ao_chrome_duas_tentativas"]:
        falta = o_que_falta(con, lid)
        ok, _ = cart.passaporte.mover(lid, "analise externa", "o Comandante enviou ao Claude no Chrome: as 2 tentativas do Interceptador "
                                      f"sem completar (R26) — buscar no edital oficial: {', '.join(falta) or 'conferir os 12 itens'}",
                                      {"gerou": "o teto de 2 tentativas do Interceptador: a lista do que buscar vai ao Chrome",
                                       "faltou": falta, "analise": "interna"})
        conta("analise externa (2 tentativas)", ok)
    # R42 (titular, 03/11/2026): o livro criado no sistema SEM DADOS (sem site oficial e sem prazo) não fica parado na
    # preparação: vai à verificação externa, onde o Claude no Chrome acha a oportunidade oficial ou valida o expurgo
    for lid in c["sem_dados"]:
        ok, _ = cart.passaporte.mover(lid, "analise externa", "o Comandante enviou ao Claude no Chrome: sem dados (sem site oficial e sem "
                                      "prazo) — achar a oportunidade oficial ou validar o expurgo (R42)",
                                      {"gerou": "sem dados: a escada não tem o que perseguir", "analise": "interna"})
        conta("analise externa (sem dados)", ok)
    # 21/12/2026 (R10): o completo sem a origem confirmada no site oficial não é ouro — vai ao Claude no Chrome confirmar o
    # edital (antes ia à validação e ao Farol com «ouro» lido em página de etiqueta, notícia e propaganda de agregador)
    sem_origem = sem_origem_confirmada(con, c["completos"])
    for lid in sem_origem:
        ok, _ = cart.passaporte.mover(lid, "analise externa", "o Comandante enviou ao Claude no Chrome: os 12 itens sem a origem confirmada "
                                      "no site oficial (sem ouro, R10) — confirmar o edital oficial",
                                      {"gerou": "completo sem origem confirmada: o Chrome confirma", "analise": "interna"})
        conta("analise externa (origem)", ok)
    c["completos"] = [lid for lid in c["completos"] if lid not in sem_origem]
    for chave, motivo in (("completos", "completo: os 12 itens resolvidos"), ("sem_o_que_buscar", "nada mais a buscar pela escada")):
        for lid in c[chave]:
            ok, _ = cart.passaporte.mover(lid, "validacao", f"o Comandante levou à validação: {motivo}", {"gerou": motivo, "analise": "interna"})
            if ok:
                r = cart.revalidar(lid, {}, f"{motivo}: validado por ordem do Comandante", analise="interna")
                conta(r["etapa"] or "?", True)
    # 02/11/2026: a leitura que chegou depois de o livro sair da esteira (o voo terminou com o livro já arquivado, excluído
    # ou unido) ficava pendente para sempre — o Comandante a registra como descartada, com o motivo (o registro fica no Cérebro)
    orfas = leituras_orfas(con, hoje)
    for i, motor, enc, link, lid, sit in orfas:
        diario.emitir("achado.descartado", "comandante", {"id": i, "motor": motor, "encontrado_em": enc, "decisao": "pendente", "link": link,
                                                          "motivo": f"a leitura chegou com o livro {lid} já em {sit}: sem livro na esteira",
                                                          "descartado_em": datetime.now().astimezone().isoformat()})
    destino["leituras órfãs descartadas"] = len(orfas)
    res = {k: len(v) for k, v in c.items()} | {"destino": destino}
    diario.emitir("medicao.registrada", "comandante", {"marcador": "comandante:cartorio", "nivel": "componente", "em": datetime.now().astimezone().isoformat(),
                                                       "valor": float(sum(len(v) for v in c.values())), "motivo": str(res)[:500]})
    return res


def no_comandar_cartorio(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem (o Comandante): o comando do Cartório — o destino de cada livro e o trabalho de cada etapa."""
    p = Path(parametros.get("dados", "dados")) / "biblioteca.db"
    if not p.exists():
        return []
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        missao = instanciar(parametros.get("missao", "eldorado.base.missao.oportunidades:MissaoOportunidades"), parametros.get("missao_parametros"))
        # 20/12/2026 (R65): depois do destino da preparação, a solução de cada livro da fila (ouro, parcial, arquivo ou Chrome)
        from .solucao import resolver_fila
        hoje = date.today().isoformat()
        parados = candidatos(con, hoje)                  # 31/12/2026 (o teste de carga): lidos uma vez, e não duas, do mesmo banco (nada se grava aqui)
        ja = {lid for ids in parados.values() for lid in ids}
        res = comandar(con, contexto.diario, missao, hoje, parados)
        return [{"comandante_cartorio": res, "solucao_fila": resolver_fila(con, contexto.diario, excluir=ja)}]
    finally:
        con.close()
