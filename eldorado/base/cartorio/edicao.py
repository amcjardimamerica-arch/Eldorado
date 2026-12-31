"""A edição nova do programa que o livro já guarda (25/12/2026).

O livro é o PROGRAMA (`missao/chave.py`); a estrela é da oportunidade aberta. Quando a oportunidade encerra, a estrela vira o selo do livro e ele
espera no arquivo «a próxima oportunidade» (titular, 22/10/2026; R10, R13). A próxima chegava e o livro não abria: o prazo da edição passada
continuava certificado, o Cartório pulava o prazo novo e devolvia o livro ao arquivo, como encerrado, na mesma passagem. Em 25/12/2026 o Labora
2027 do Fundo Brasil (R$ 1,5 milhão, até 05/02/2027) e o Prêmio Consciência Ambiental 2027 (até 31/03/2027) estavam assim: abertos e fora de
todas as telas.

O livro arquivado abre sozinho quando a FONTE da oportunidade (`prazo_da_fonte.py`) mostra, com o trecho, um prazo aberto de outra edição: 200 dias
ou mais depois do certificado, ou o título com um ano maior. As certidões do que muda a cada edição (ITENS) deixam de valer para a atual sem serem
contestadas: eram verdade, e ficam no livro como as da edição anterior. As do programa (o objeto, o órgão, o território…) continuam. O que não
passa por esta régua vai à lista do Claude no Chrome (`prazo_da_fonte.em_duvida`).

Só a biblioteca padrão no carregamento: a tela pública usa `aberturas` e `anteriores` sem as bibliotecas de leitura.
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote, urlsplit

from . import prazo_da_fonte as F

if TYPE_CHECKING:
    from ..nucleo.contratos import Achado

# o que muda a cada edição; o resto (o objeto, o órgão, o território, a esfera, a modalidade e a área) é do programa
ITENS = (F.ITEM, "Resultado", "Prazo de recurso", "Valor", "Requisitos", "Anexos")
PASSADA = "pendente"       # a situação da certidão da edição anterior: não vale para a atual e não foi contestada
INTERVALO_MIN = 200        # dias entre duas edições: menos que isso é a mesma edição (a abertura, a notícia e a prorrogação)
GUARDADA_HA = 60           # a edição anunciada há mais dias que isso, com o livro ainda aberto, não o abre depois sem outra notícia
MARCA = "nova oportunidade para o livro arquivado: edição nova"

_ANTERIOR = re.compile(r"a anterior foi até (\d\d)/(\d\d)/(\d{4})")
# o relatório da etapa do arquivo guarda o título e o endereço da edição que encerrou (a página «Oportunidade anterior» do livro)
FICHA = re.compile(r"; a edição anterior: (.*) — (https?://\S+|sem o endereço oficial)$")
_MES = (r"(?:janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)\.?")
# as datas que o título cita («até 31/01/2027», «31 de ago. de 2027»): o ano delas é o do prazo, não o da edição
_DATAS_DO_TITULO = re.compile(rf"(?i)\b\d{{1,2}}[/.-]\d{{1,2}}[/.-](?:20)?\d\d\b|\b20\d\d-\d\d-\d\d\b|\b{_MES}(?:\s+de\s+|\s*/\s*)20\d\d\b"
                              rf"|\bat[ée]\s+[^|]{{0,30}}?\b20\d\d\b")


def _br(d: date) -> str:
    return d.strftime("%d/%m/%Y")


# ---------------------------------------------------------------- a marca da abertura, na passagem do livro
def motivo(nova: Mapping[str, Any]) -> str:
    """O motivo da passagem do arquivo à recepção: é por ele que se sabe quando a edição atual abriu e até quando foi a anterior."""
    return f"{MARCA}, com inscrições até {_br(nova['fim'])} (a anterior foi até {_br(nova['anterior'])})"


def ficha_da_anterior(nova: Mapping[str, Any], livro: str) -> str:
    """O que o relatório da etapa guarda da edição que encerrou (lido por FICHA)."""
    return f"; a edição anterior: {nova['titulo_anterior'] or livro} — {nova['link_anterior'] or 'sem o endereço oficial'}"


def fim_da_anterior(motivo_da_passagem: str | None) -> date | None:
    """Até quando foi a edição anterior, pelo motivo da passagem que abriu a atual."""
    x = _ANTERIOR.search(motivo_da_passagem or "")
    try:
        return date(int(x.group(3)), int(x.group(2)), int(x.group(1))) if x else None
    except ValueError:
        return None


def passada(con: sqlite3.Connection, livro: str, abriu: str) -> dict[str, str | None]:
    """A edição que o livro guardava quando a atual abriu, para quem vai ler a atual: {"titulo", "link", "ate"}."""
    try:
        r = con.execute("SELECT gerou FROM relatorio_etapa WHERE livro_id = ? AND fase = 'arquivo' AND em <= ? ORDER BY em DESC, rowid DESC LIMIT 1",
                        (livro, abriu)).fetchone()
        m = con.execute("SELECT motivo FROM passagem WHERE livro_id = ? AND em = ? AND para = 'recepcao' AND motivo LIKE ?",
                        (livro, abriu, MARCA + "%")).fetchone()
    except sqlite3.Error:
        return {}
    x, fim = FICHA.search((r and r[0]) or ""), fim_da_anterior(m and m[0])
    return {"titulo": x and x.group(1), "link": x.group(2) if x and x.group(2).startswith("http") else None, "ate": fim and fim.isoformat()}


def aberturas(con: sqlite3.Connection) -> dict[str, str]:
    """{livro: a hora em que a edição atual abriu}. O veredito, a tentativa e a certidão de antes disso são da edição passada."""
    try:
        return {r[0]: r[1] for r in con.execute("SELECT livro_id, MAX(em) FROM passagem WHERE para = 'recepcao' AND motivo LIKE ? GROUP BY livro_id",
                                                (MARCA + "%",))}
    except sqlite3.Error:                                  # o banco sem a tabela (os ensaios): nenhuma edição aberta
        return {}


def abertura(con: sqlite3.Connection, livro: str) -> str:
    """A hora em que a edição atual deste livro abriu ("" quando é a primeira)."""
    try:
        return con.execute("SELECT MAX(em) FROM passagem WHERE livro_id = ? AND para = 'recepcao' AND motivo LIKE ?", (livro, MARCA + "%")).fetchone()[0] or ""
    except sqlite3.Error:
        return ""


def anteriores(con: sqlite3.Connection) -> dict[str, list[date]]:
    """{livro: até quando foram as edições anteriores}, para a previsão da próxima (R57: só com as datas das edições)."""
    saida: dict[str, list[date]] = {}
    try:
        for lid, m in con.execute("SELECT livro_id, motivo FROM passagem WHERE para = 'recepcao' AND motivo LIKE ? ORDER BY em, id", (MARCA + "%",)):
            if fim := fim_da_anterior(m):
                saida.setdefault(lid, []).append(fim)
    except sqlite3.Error:
        pass
    return saida


def da_passada(certidao: Mapping[str, Any] | sqlite3.Row, abertas: Mapping[str, str]) -> bool:
    """A certidão é da edição passada do livro? A régua de hoje não a traz de volta para a atual."""
    return certidao["item"] in ITENS and (certidao["em"] or "") < abertas.get(certidao["livro_id"], "")


# ---------------------------------------------------------------- a edição nova
def ano_do_titulo(titulo: str | None) -> int:
    """O ano da edição no título («… 2027», «nº 3/2027»), sem as datas que ele cita («até 31/01/2027», «31 de ago. de 2027»); 0 sem ano."""
    return max((int(a) for a in re.findall(r"(?<!\d)(20[1-4]\d)(?!\d)", _DATAS_DO_TITULO.sub(" ", titulo or ""))), default=0)


def outra_edicao(fim: date, anterior: date, titulo: str | None, do_livro: str | None, trecho: str | None = None) -> bool:
    """O prazo lido é de outra edição do programa? O livro que já traz no título o ano desse prazo guarda a própria edição: ele encerrou por uma
    data errada, e quem decide é o Claude."""
    if fim <= anterior or ano_do_titulo(do_livro) >= fim.year:
        return False
    if (fim - anterior).days >= INTERVALO_MIN:
        return True
    return ano_do_titulo(titulo) > max(ano_do_titulo(do_livro), anterior.year) and not F.PRORROGA.search(f"{titulo or ''} {trecho or ''}")


def titulo_da_edicao(do_livro: str | None, do_achado: str | None) -> str | None:
    """O título do livro com a edição nova, ou None para ficar como está. Troca-se só o ano («… 2024 — Brasil» → «… 2027 — Brasil»); se o título
    tem o número do edital, que também muda, vale o título do achado (o genérico não chega aqui: ele se identifica pelo link)."""
    from .identidade import NUMERO_DO_ATO, generico, sem_codigo_de_pagina, titulo_normal
    velho, novo = ano_do_titulo(do_livro), ano_do_titulo(do_achado)
    if not velho or novo <= velho:
        return None
    if not NUMERO_DO_ATO.search(do_livro or ""):
        return re.sub(rf"(?<!\d){velho}(?!\d)", str(novo), do_livro or "")
    limpo = (sem_codigo_de_pagina(do_achado) or "").strip()
    return None if not limpo or generico(titulo_normal(limpo)) else limpo[:300]


def _de_outro_programa(titulo: str | None, link: str | None) -> bool:
    """O endereço, escrito por extenso, fala de outro programa que o título: o motor deu ao endereço o título da página vizinha («…/labora-lanca-
    quinto-edital-para-fortalecer-trabalhadores-informais…» veio com o título do edital dos defensores de direitos humanos)."""
    from .identidade import palavras_raras
    nome = palavras_raras(titulo)
    dele = palavras_raras(re.sub(r"[^\w]+|_", " ", unquote(urlsplit(link or "").path.rstrip("/").rsplit("/", 1)[-1])))
    return len(dele) >= 4 and len(nome & dele) * 2 < len(nome)


def nova(con: sqlite3.Connection | None, livro: str, a: Achado, hoje: date, paginas: Sequence[Any] = ()) -> dict[str, Any] | None:
    """A edição nova que o achado abre no livro ARQUIVADO; None quando a informação é da edição que o livro já tem, quando o livro não espera a
    próxima, ou quando este mesmo prazo já o abriu uma vez (R28: sem vai e volta). {"fim", "anterior", "titulo", "titulo_anterior",
    "link_anterior", "certidoes": os números das que ficam como da passada, "prazo": o prazo lido, com o trecho}."""
    if con is None or a.motor in F.NAO_SAO_A_FONTE or _de_outro_programa(a.titulo, a.link_oficial or a.link_divulgacao):
        return None
    try:
        r = con.execute("SELECT l.titulo, l.link_oficial, d.inscricao_fim, l.link_divulgacao FROM livro l JOIN livro_dados d ON d.livro_id = l.id "
                        "WHERE l.id = ?", (livro,)).fetchone()
        anterior = F.dia(r[2]) if r else None
        if anterior is None or anterior >= hoje or not F.e_do_livro(a.titulo, (a.link_oficial, a.link_divulgacao), (r[1], r[3])) \
                or F.fechado_por_decisao(con, livro, a.encontrado_em):
            return None
        x = F.do_achado(a.dados or {}, a.publicado_em, hoje, paginas)
        if not x or x["como"] == "campo" or not outra_edicao(x["fim"], anterior, a.titulo, r[0], x["trecho"]):
            return None
        # a abertura só conta como feita com o prazo que ela certifica logo depois: interrompida entre os dois, recomeça
        if con.execute("SELECT 1 FROM passagem p JOIN certidao c ON c.livro_id = p.livro_id AND c.item = 'Prazo de inscrição' AND c.em >= p.em "
                       "WHERE p.livro_id = ? AND p.para = 'recepcao' AND p.motivo LIKE ?",
                       (livro, f"{MARCA}, com inscrições até {_br(x['fim'])}%")).fetchone():
            return None
        numeros = [n for n, in con.execute(f"SELECT id FROM certidao WHERE livro_id = ? AND situacao IN ('comprovado', 'dispensado') "
                                           f"AND item IN ({','.join('?' * len(ITENS))}) ORDER BY id", (livro, *ITENS))]
    except sqlite3.Error:                                  # o banco sem as tabelas (os ensaios)
        return None
    return {"fim": x["fim"], "anterior": anterior, "titulo_anterior": r[0], "link_anterior": r[1], "certidoes": numeros, "prazo": x,
            "titulo": None if livro.startswith("captacao-") else titulo_da_edicao(r[0], a.titulo)}


def guardadas(con: sqlite3.Connection, hoje: date) -> list[dict[str, Any]]:
    """Os achados, na forma em que a passagem os recebe, que anunciaram a edição nova antes de o livro esperar por ela: chegaram com a anterior
    ainda aberta, ou foram engolidos até 25/12/2026. Um por livro, o mais recente. O primeiro achado do livro não conta: foi dele que o livro
    nasceu, e o prazo dele é o da própria edição."""
    from ..cerebro.pertinencia import COLUNAS, _item
    from ..nucleo.contratos import Achado
    from .auditoria import da_titular
    saida: dict[str, dict[str, Any]] = {}
    dela = da_titular(con)
    try:
        linhas = con.execute(
            f"SELECT {COLUNAS}, a.livro_id FROM achado a JOIN passaporte p ON p.livro_id = a.livro_id JOIN livro l ON l.id = a.livro_id "
            "JOIN livro_dados d ON d.livro_id = a.livro_id WHERE p.fase = 'arquivo' AND l.situacao NOT IN ('excluido', 'unido') AND d.inscricao_fim < ? "
            "AND a.decisao = 'aceito' AND a.encontrado_em >= ? "
            "AND EXISTS (SELECT 1 FROM achado z WHERE z.livro_id = a.livro_id AND substr(z.encontrado_em, 1, 10) < substr(a.encontrado_em, 1, 10)) "
            "ORDER BY a.encontrado_em DESC, a.rowid DESC", (hoje.isoformat(), (hoje - timedelta(days=GUARDADA_HA)).isoformat())).fetchall()
        for linha in linhas:
            lid, x = linha[-1], _item(tuple(linha))
            if lid in saida or lid in dela or not F.tem_prazo(json.dumps(x["dados"], ensure_ascii=False)):
                continue
            if nova(con, lid, Achado(**x), hoje):
                saida[lid] = x | {"dados": x["dados"] | {"livro_id": lid}, "_como": "a edição nova que o livro já guardava"}
    except (sqlite3.Error, TypeError, ValueError):         # o banco sem as tabelas (os ensaios), ou um achado ilegível: vale o que já foi lido
        pass
    return list(saida.values())
