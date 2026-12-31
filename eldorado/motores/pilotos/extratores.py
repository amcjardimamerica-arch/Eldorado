"""Os extratores determinísticos do Interceptador (titular, 01/11/2026: a melhoria 1 do diagnóstico).

70% do material que o Interceptador encontrava nunca era lido pela IA (o modelo local roda no processador: ~117 s por
leitura, uma de cada vez). Muitos itens do checklist têm forma fixa e não precisam de IA: as datas da inscrição, o valor em
reais, os anexos citados, o órgão do livro, a cidade. Estes extratores leem o texto antes da IA e devolvem, para
cada item que acham, o valor e o TRECHO copiado literalmente do documento (o mesmo formato da IA: o Cartório certifica pelo
trecho). A IA fica só com o que exige leitura de verdade (24/12/2026: a área, a esfera e a modalidade entre eles).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Callable, Sequence

from ...base.cartorio import certificacao, datas_da_inscricao
from ...base.cartorio.auditoria import conferir_certidao
from ...base.missao.valor import VALOR as REAIS  # 27/12/2026: a mesma leitura do valor em todo o sistema

DATA = r"\d{1,2}\s*(?:/|\.|-|de\s+[a-zç]+\s+de)\s*(?:\d{1,2}\s*(?:/|\.|-)\s*)?\d{2,4}"
INTERVALO = re.compile(rf"({DATA})\s*(?:a|até|ate|à|ao|e|-|–)\s*({DATA})", re.I)
DATA_SOLTA = re.compile(rf"(?:até|ate)\s+(?:o\s+dia\s+)?({DATA})", re.I)
ANEXO = re.compile(r"\bANEXO\s+(?:[IVXL]{1,6}|\d{1,2})\b(?:\s*[-–—:]\s*[^\n]{3,80})?", re.I)
OBJETO = re.compile(r"(?:do\s+objeto|objeto)\s*[:.\-–]?\s*(?:\d+(?:\.\d+)*\s*)?(?:o\s+presente\s+edital\s+tem\s+(?:como\s+objeto|por\s+objetivo)\s+)?"
                    r"([A-ZÀ-Úa-zà-ú][^\n]{40,320}?[.;])", re.I)
FINALIDADE = re.compile(r"(?:tem\s+(?:por|como)\s+(?:finalidade|objetivo|objeto))\s+([^\n]{40,320}?[.;])", re.I)
REQUISITOS = re.compile(r"((?:poder[ãa]o|podem|est[ãa]o\s+aptas?\s+a)\s+(?:participar|se\s+inscrever|concorrer)[^\n]{20,320}?[.;])", re.I)
ESFERAS = (("municipal", re.compile(r"prefeitura\s+municipal|munic[íi]pio\s+de\s+[A-ZÀ-Ú]|secretaria\s+municipal|c[âa]mara\s+municipal", re.I)),
           ("estadual", re.compile(r"governo\s+do\s+estado|secretaria\s+de\s+estado|secretaria\s+estadual|assembleia\s+legislativa", re.I)),
           ("federal", re.compile(r"minist[ée]rio\s+d[aeo]s?\s|governo\s+federal|uni[ãa]o\s+federal", re.I)))
MODALIDADES = (("prêmio", r"pr[êe]mio"), ("chamamento público", r"chamamento\s+p[úu]blico"), ("credenciamento", r"credenciamento"),
               ("fomento", r"termo\s+de\s+fomento|\bfomento\b"), ("colaboração", r"termo\s+de\s+colabora[çc][ãa]o"),
               ("patrocínio", r"patroc[íi]nio"), ("bolsa", r"\bbolsas?\b"), ("seleção de projetos", r"sele[çc][ãa]o\s+de\s+projetos"))
UFS = {"AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
       "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
       "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro",
       "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina",
       "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins"}


def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)).lower()


def _frase(texto: str, ini: int, fim: int, margem: int = 140) -> str:
    """O trecho literal em volta do achado (cortado nas bordas da frase, sem sair do texto)."""
    a = max(0, ini - margem)
    b = min(len(texto), fim + margem)
    corte_a = max(texto.rfind(".", a, ini), texto.rfind("\n", a, ini))
    corte_b = [p for p in (texto.find(".", fim, b), texto.find("\n", fim, b)) if p != -1]
    a = corte_a + 1 if corte_a != -1 else a
    b = (min(corte_b) + 1) if corte_b else b
    return texto[a:b].strip()[:500]


def _primeiro(paginas: list[str], rx: re.Pattern, perto: re.Pattern | None = None, janela: int = 160,
              serve: Callable[[re.Match], bool] | None = None):
    """A primeira ocorrência, perto da palavra pedida, que serve; a que a régua da certidão recusa cede a vez à seguinte."""
    for n, texto in enumerate(paginas, 1):
        for m in rx.finditer(texto):
            if (perto is None or perto.search(texto[max(0, m.start() - janela): m.end() + janela])) and (serve is None or serve(m)):
                return n, texto, m
    return None


def _periodo(m: re.Match) -> str:
    return f"{m.group(1)} a {m.group(2)}" if m.re is INTERVALO else f"até {m.group(1)}"


def extrair(paginas: list[str], faltam: list[str], orgao: str | None = None, municipio: str | None = None,
            uf: str | None = None, alheias: Sequence[bool] = ()) -> dict[str, dict[str, Any]]:
    """Para os itens que faltam, o que o texto traz em forma fixa: {item: {valor, trecho, pagina, origem}}. `alheias`: as páginas de outra chamada,
    em que o prazo não é lido (31/12/2026)."""
    saida: dict[str, dict[str, Any]] = {}
    paginas = [p or "" for p in paginas]                     # a página em branco conta: sem ela, o número das seguintes saía errado
    if not any(paginas):
        return saida

    def poe(item: str, valor: str, n: int, trecho: str) -> None:
        trecho = trecho.strip()
        if item in faltam and item not in saida and trecho and trecho in paginas[n - 1]:
            saida[item] = {"valor": valor.strip()[:300], "trecho": trecho[:500], "pagina": n, "origem": "extrator"}

    if "Prazo de inscrição" in faltam:
        inscr = re.compile(r"inscri[çc]", re.I)
        # 24/12/2026: a régua da certidão vale já na procura: a data que não existe («14/2016 a 16.597», o número de duas leis) e o
        # valor que não é o do edital («para cada R$ 1 solicitado») ficavam com o lugar do prazo e do valor que vinham logo depois
        com_data = lambda m: conferir_certidao("Prazo de inscrição", _periodo(m)) is None  # noqa: E731
        # 25/12/2026: primeiro data por data, cada uma com a etapa de que ela é; na dúvida, a primeira data perto de «inscrição», como antes
        do_livro = ["" if n < len(alheias) and alheias[n] else p for n, p in enumerate(paginas)]
        a = datas_da_inscricao.prazo(list(enumerate(do_livro, 1)))
        a = a if a and conferir_certidao("Prazo de inscrição", a[0]) is None else None
        r = _primeiro(do_livro, INTERVALO, inscr, serve=com_data) or _primeiro(do_livro, DATA_SOLTA, inscr, serve=com_data)
        if a and r and certificacao.fecha_a_que_esta_aberta(a[0], _periodo(r[2])) \
                and not datas_da_inscricao.de_outra_etapa(_periodo(r[2]), "\n".join(do_livro)):
            a = r = None
        if a is None and r and certificacao.ja_passou(_periodo(r[2])) \
                and datas_da_inscricao.prorrogacao_em_duvida(list(enumerate(do_livro, 1)), _periodo(r[2])):
            r = None
        if a:
            poe("Prazo de inscrição", a[0], a[2], a[1])
        if r:
            n, t, m = r
            poe("Prazo de inscrição", _periodo(m), n, _frase(t, m.start(), m.end()))
    if "Valor" in faltam:
        r = _primeiro(paginas, REAIS, re.compile(r"valor|total|recurso|pr[êe]mio|apoio|montante|or[çc]amento|financ", re.I), 120,
                      lambda m: conferir_certidao("Valor", m.group(0)) is None)
        if r:
            n, t, m = r
            poe("Valor", m.group(0), n, _frase(t, m.start(), m.end()))
    if "Anexos" in faltam:
        for n, t in enumerate(paginas, 1):
            achados = list(ANEXO.finditer(t))
            nomes = list(dict.fromkeys(re.sub(r"\s+", " ", a.group(0)).strip() for a in achados))
            if len(nomes) >= 1:
                poe("Anexos", "; ".join(nomes[:8]), n, _frase(t, achados[0].start(), achados[0].end(), 60))
                break
    if "Objeto" in faltam:
        r = _primeiro(paginas, OBJETO) or _primeiro(paginas, FINALIDADE)
        if r:
            n, t, m = r
            poe("Objeto", m.group(1), n, m.group(0))
    if "Requisitos" in faltam:
        r = _primeiro(paginas, REQUISITOS)
        if r:
            n, t, m = r
            poe("Requisitos", m.group(1), n, m.group(1))
    if "Órgão / financiador" in faltam and orgao and len(orgao) >= 6:
        rx = re.compile(re.escape(orgao.strip()), re.I)
        r = _primeiro(paginas, rx)
        if r:
            n, t, m = r
            poe("Órgão / financiador", m.group(0), n, _frase(t, m.start(), m.end(), 60))
    if "Território" in faltam:
        nomes = [x for x in (municipio, UFS.get((uf or "").upper())) if x and len(x) >= 4]
        for nome in nomes:
            r = _primeiro(paginas, re.compile(r"\b" + re.escape(nome) + r"\b", re.I))
            if r:
                n, t, m = r
                poe("Território", m.group(0) + ("" if nome == municipio else ""), n, _frase(t, m.start(), m.end(), 60))
                break
    if "Esfera" in faltam:
        for nome, rx in ESFERAS:
            r = _primeiro(paginas, rx)
            if r:
                n, t, m = r
                poe("Esfera", nome, n, _frase(t, m.start(), m.end(), 50))
                break
    if "Modalidade" in faltam:
        for nome, padrao in MODALIDADES:
            r = _primeiro(paginas, re.compile(padrao, re.I))
            if r:
                n, t, m = r
                poe("Modalidade", nome, n, _frase(t, m.start(), m.end(), 60))
                break
    return saida
