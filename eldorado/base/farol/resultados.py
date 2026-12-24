"""A busca ativa dos resultados do Farol (titular, 24/12/2026: «vindo ainda buscar ativamente quando os resultados sairem e
indicar em um alerta quais foram aprovados e qual precisa fazer um recurso»; R68).

O repositório e o site são públicos, e em quais editais a associação se inscreveu fica só no navegador dela. Por isso o sistema
vigia o resultado de TODAS as oportunidades que serviram a uma associação, sem saber (nem poder dizer) quem se inscreveu: o
cruzamento com o nome ou o CNPJ dela é feito na página.

Precisão antes de cobertura: um falso «saiu o resultado» custa mais que um dia de atraso. Só vale a ligação nova em relação à
linha de base da página, ou a que cita o edital na página própria dele; o menu genérico, a edição anterior e o edital vizinho não
valem. Do documento ficam só linhas curtas com pessoa jurídica ou CNPJ (R35: nenhuma cópia; nunca CPF nem pessoa física sozinha).
Sem leitura, o estado diz que não leu (R45). O robots.txt só alonga a espera (R03). Só a biblioteca padrão; o PDF é opcional.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import ipaddress
import json
import re
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urldefrag, urljoin, urlsplit

from ..missao.territorio import _norm

ARQUIVO = "verificacao/farol_resultados.json"
AGENTE = "Eldorado/1.0 (leitura de editais publicos)"
DIAS_DE_ACOMPANHAMENTO = 240
PRAZO, ESPERA, PARALELAS = 25, 3.0, 4
MAX_LINHAS, MAX_LETRAS, MAX_ACHADOS, MAX_BASE, DOCS_POR_LEITURA = 300, 180, 12, 400, 3
MAX_BYTES, MAX_PAGINAS_PDF = 20_000_000, 80
BRASILIA = timezone(timedelta(hours=-3))
SAIU = ("resultado_preliminar", "resultado_final", "habilitacao", "recurso", "convocacao")      # a retificação não é resultado
Abrir = Callable[[str], tuple[Any, ...]]                         # (status, tipo, bytes) e, se houver, o endereço final

# ---------------------------------------------------------------- o que a ligação diz
_RESULTADO = re.compile(r"\bresultados?\b|\b(?:des)?classifica(?:cao|dos|das)\b|\b(?:pre)?selecionad[ao]s\b|\bcontemplad[ao]s\b|\baprovad[ao]s\b|"
                        r"\bvencedor(?:es|as)\b|\bpremiad[ao]s\b|\bjulgamento\b|\bhomologa(?:cao|d[ao]s?)\b")
_FINAL = re.compile(r"\b(?:resultado|classificacao|lista|relacao)\b.{0,40}\b(?:fina(?:l|is)|definitiv[ao])\b|"
                    r"\bhomologa(?:cao|d[ao]s?)\b|\bresultado\b.{0,20}\bapos\b")
_PRELIMINAR = re.compile(r"\b(?:preliminar(?:es)?|provisori[ao]|parcia(?:l|is))\b")
_HABILITA = re.compile(r"\b(?:in)?habilita(?:cao|d[ao]s?)\b|\binscric(?:ao|oes)\b.{0,20}\b(?:in)?(?:deferid|homologad|validad)|"
                       r"\bhomologacao\b.{0,12}\binscric|\bdeferimento\b")
_RECURSO = re.compile(r"\brecurs(?:o|os)\b.{0,12}\b(?:contra|administrativ|interpost|indeferid|deferid|apresentad|julgad)|"
                      r"\b(?:fase|prazo|periodo|interposicao|julgamento|resultado|analise|resposta|decisao|respostas)\b.{0,16}\brecurs(?:os?|al)\b|\bcontrarraz")
_CONVOCA = re.compile(r"\bconvoca(?:cao|coes|d[ao]s)\b")
_RETIFICA = re.compile(r"\bretifica(?:cao|coes|d[ao])\b|\berrata\b")
# o papel que o edital já traz (não é o resultado dele) e o processo que não é de projeto
_ANEXO = re.compile(r"\b(?:anexos?|modelos?|formularios?|minuta|cronograma|calendario|criterios?|declaracao|ficha|documentos? (?:de|para)|comissao|"
                    r"edital de convocacao|recursos? (?:humanos|financeiros|proprios|publicos|naturais|hidricos))\b")
_FORTE = re.compile(r"\bresultados?\b|\blista\b|\brelacao\b|\bhomologa|\bselecionad|\bcontemplad")
_OUTRA_COISA = re.compile(r"\bpregao\b|\blicitac|\bprocesso seletivo\b|\bconcurso publico\b|\bestagi|\bvestibular|\btomada de precos\b|\bleilao\b|"
                          r"\bvagas?\b|\bbolsistas?\b|\beleic|\bpesquisas?\b|\bimpacto|\bfinanceir[ao]s?\b|\btrimestr|\bsorteio\b|"
                          r"\brelatorios? de (?:resultado|gestao|atividade)|\bmapa de\b|\bindicativa\b")
_GENERICA = re.compile(r"(?:(?:ver|veja|confira|acesse|consulte|todos|os|as|o|a|nossos|editais|e|dos?|das?|de|edital|anteriores|encerrados|projetos|"
                       r"propostas)\s+)*"
                       r"(?:resultados?|selecionad[ao]s|classificacao|julgamento|recursos?|habilitacao|convocac(?:ao|oes)|aprovad[ao]s|contemplad[ao]s|"
                       r"premiad[ao]s|vencedores|homologac(?:ao|oes)|erratas?|retificac(?:ao|oes))"
                       r"(?:\s+(?:dos?|das?|de|editais|edital|anteriores|projetos|propostas|e|selecoes))*")
_SO_BOTAO = re.compile(r"(?:clique|aqui|acesse|baixar|baixe|download|veja|confira|link|pdf|abrir|visualizar|ver|leia|saiba|mais|documento|arquivo|"
                       r"o|a|e|para|no|\W)*")
_REDES = re.compile(r"(?:^|\.)(?:facebook|twitter|x|whatsapp|linkedin|t|telegram|instagram|youtube|youtu|pinterest|threads)\.(?:com|me|be|net)$")
_DOCUMENTO = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods)\b", re.I)
_VERIFICACAO = re.compile(r"just a moment|attention required|verify(?:ing)? (?:that )?you are (?:a )?human|captcha|verificacao humana|checking your browser|"
                          r"nao (?:e|sou) um robo|access denied|acesso negado|request rejected")
_VAZIAS = set("""
a as o os um uma de do da dos das e em no na nos nas por para com ao aos sobre que edital editais chamada chamadas chamamento publico publica publicas
publicos programa projeto projetos selecao concurso premio aviso processo resultado resultados final preliminar provisorio parcial definitivo
classificacao classificados habilitacao habilitados habilitadas inabilitados homologacao homologado selecionados selecionadas contemplados aprovados
aprovadas vencedores premiados julgamento recurso recursos convocacao convocados retificacao errata etapa fase analise avaliacao tecnica documental
documentos documentacao propostas proposta inscricoes inscricao inscritos lista relacao divulgacao divulgado publicacao publicado publicada diario
oficial apos contra interpostos prazo segunda primeira segundo primeiro terceira terceiro ata comissao organizacoes organizacao sociedade civil
entidades entidade osc oscs pdf docx xlsx html http https www uploads content files download arquivo arquivos janeiro fevereiro marco abril maio junho
julho agosto setembro outubro novembro dezembro nova novo versao assinado termo fomento colaboracao confira veja acesse aqui clique saiba mais ver
""".split())


def _limpo(t: str) -> str:
    """O texto normalizado, com os separadores de nome de arquivo virando espaço."""
    return re.sub(r"[\s_+\-–—.:,;|«»\"'()\[\]]+", " ", _norm(unquote(t or ""))).strip()


def _termos(t: str) -> set[str]:
    return {p for p in re.findall(r"[a-z]{4,}", _limpo(t)) if p not in _VAZIAS}


def _anos(t: str) -> set[int]:
    return {int(a) for a in re.findall(r"(?<!\d)(20[12]\d)(?!\d)", t or "")}


_OUTRO_ATO = re.compile(r"\b(?:portaria|ata|resolucao|processo|decreto|lei|oficio|diario|termo|deliberacao|instrucao normativa|sei)\b[^\w]*"
                        r"(?:n[ºo°.]*\s*)?[\d./-]+")


def _numeros(t: str) -> set[tuple[int, int]]:
    """Os números de edital citados: {(número, ano)}, ano 0 quando não vem. A data, a lei, a portaria e o processo não contam."""
    n = _norm(unquote(t or ""))
    n = _OUTRO_ATO.sub(" ", n)
    saida = {(int(a), int(b)) for a, b in re.findall(r"(?<!\d)(?<!\d[/_.-])(?:(?<!/)|(?=\d+[_.-]))(\d{1,4})\s?[/_.-]\s?(20[12]\d)(?!\d|[/_.-]\d)", n)}
    saida |= {(int(a), int(b)) for a, b in re.findall(r"\bn[ºo°]?\.?\s*(\d{1,4}),?\s+de\s+(20[12]\d)\b", n)}
    if not saida:
        saida = {(int(a), 0) for a in re.findall(r"\b(?:edital|chamada publica|chamamento publico)[\s_-]+(?:n[ºo°]?[\s._-]*)?(\d{1,3})(?![\d/]|[._-]\d)", n)}
    return saida


def _mesmo_numero(a: set[tuple[int, int]], b: set[tuple[int, int]]) -> bool:
    return any(n == m and (not x or not y or x == y) for n, x in a for m, y in b)


def tipo_da_ligacao(texto: str) -> str:
    """O tipo do que a ligação anuncia, ou vazio. O «resultado» sem adjetivo sai como «resultado»: o documento é que diz se é o final."""
    t = _limpo(texto)
    if _ANEXO.search(t) and not _FORTE.search(t) or _OUTRA_COISA.search(t):
        return ""
    if _HABILITA.search(t):
        return "habilitacao"
    if _FINAL.search(t):
        return "resultado_final"
    if _PRELIMINAR.search(t) and _RESULTADO.search(t):
        return "resultado_preliminar"
    if _RECURSO.search(t):
        return "recurso"
    if _CONVOCA.search(t):
        return "convocacao"
    if _RESULTADO.search(t):
        return "resultado"
    if _RETIFICA.search(t):
        return "retificacao"
    return "recurso" if re.fullmatch(r"recursos?", t) else ""


# ---------------------------------------------------------------- a página
class _Pagina(HTMLParser):
    """As ligações (com o texto, o que vem antes no mesmo bloco e se é do menu), os títulos e o texto visível, uma linha por bloco."""
    BLOCOS = {"p", "li", "tr", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol", "section", "article", "dd", "dt", "option"}
    MUDOS, MENU = {"script", "style", "noscript", "template", "svg"}, {"nav", "footer", "aside"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []
        self.ligacoes: list[dict[str, Any]] = []
        self.titulos: list[tuple[str, int]] = []                 # (o texto, a posição em `partes`): o título do meio da página
        self.titulo, self.base, self.bloco = "", "", ""
        self._mudo = self._menu = 0
        self._no_titulo = False
        self._a: dict[str, Any] | None = None
        self._h: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = {k: v or "" for k, v in attrs}
        if tag in self.MUDOS:
            self._mudo += 1
        elif tag in self.MENU:
            self._menu += 1
        elif tag == "title":
            self._no_titulo = True
        elif tag == "base" and d.get("href"):
            self.base = d["href"]
        elif tag == "a" and d.get("href"):
            self._fecha_a()
            self._a = {"href": d["href"], "texto": "", "antes": self.bloco[-120:], "menu": self._menu > 0, "dica": d.get("title") or d.get("aria-label") or ""}
        if tag in self.BLOCOS:
            self.bloco = ""
            if not self._menu:
                self.partes.append("\n")
        if tag in ("td", "th") and not self._menu:
            self.partes.append(" | ")
        if re.fullmatch(r"h[1-6]", tag) and not self._menu:
            self._h = []

    def handle_endtag(self, tag: str) -> None:
        if tag in self.MUDOS:
            self._mudo = max(0, self._mudo - 1)
        elif tag in self.MENU:
            self._menu = max(0, self._menu - 1)
        elif tag == "title":
            self._no_titulo = False
        elif tag == "a":
            self._fecha_a()
        elif re.fullmatch(r"h[1-6]", tag) and self._h is not None:
            self.titulos.append((" ".join("".join(self._h).split()), len(self.partes)))
            self._h = None
        if tag in ("tr", "p", "li", "h1", "h2", "h3", "h4", "h5", "h6") and not self._menu:
            self.partes.append("\n")

    def handle_data(self, data: str) -> None:
        if self._mudo:
            return
        if self._no_titulo:
            self.titulo += data
            return
        if self._a is not None:
            self._a["texto"] += data
        if self._h is not None:
            self._h.append(data)
        self.bloco = (self.bloco + data)[-240:]
        if not self._menu:
            self.partes.append(re.sub(r"\s+", " ", data))

    def _fecha_a(self) -> None:
        if self._a is not None:
            self.ligacoes.append(self._a)
            self._a = None


def _linhas_do_texto(t: str) -> list[str]:
    return [x for x in (re.sub(r"\s+", " ", li).strip(" |") for li in t.splitlines()) if x]


def _decodifica(corpo: bytes, tipo: str) -> str:
    m = re.search(r"charset=[\"']?([\w-]+)", f"{tipo} {corpo[:2048].decode('ascii', 'ignore')}", re.I)
    for c in ((m.group(1) if m else "utf-8"), "utf-8"):
        try:
            return corpo.decode(c)
        except (LookupError, UnicodeDecodeError):
            continue
    return corpo.decode("latin-1")


def _publico(url: str) -> bool:
    """Só http(s) para um domínio público: a ligação vem de página de terceiro e nunca leva a um endereço interno."""
    try:
        p = urlsplit(url)
        host = p.hostname or ""
    except ValueError:
        return False
    if p.scheme not in ("http", "https") or "." not in host or host.endswith((".local", ".internal", ".localhost")):
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return True


def _impressao(url: str) -> str:
    """O hash do endereço: sem o protocolo, o «www», a barra do fim, a âncora e os parâmetros de divulgação."""
    p = urlsplit(urldefrag(url)[0])
    q = "&".join(x for x in p.query.split("&") if x and not re.match(r"(?:utm_|fbclid|gclid)", x))
    return hashlib.sha256(f"{(p.netloc or '').lower().removeprefix('www.')}{unquote(p.path).rstrip('/')}?{q}".encode()).hexdigest()[:12]


def _recusa(status: int, texto: str) -> bool:
    """A recusa do site: o código, ou a tela de verificação no lugar da página (o captcha do formulário de contato não é recusa)."""
    return status in (401, 403, 429, 451) or (len(texto) < 1500 and bool(_VERIFICACAO.search(_norm(texto))))


def ler_pagina(url: str, abrir: Abrir) -> dict[str, Any]:
    """{"estado": "lida"|"recusou"|"sem_pagina", "motivo", "titulo", "titulos", "ligacoes": [{texto, url, menu}], "texto"}.
    Nunca levanta erro; o que não foi lido diz por quê (R45). Nada daqui é guardado (R35)."""
    nada: dict[str, Any] = {"estado": "sem_pagina", "motivo": "", "titulo": "", "titulos": [], "ligacoes": [], "texto": "", "url": url}
    if not _publico(url):
        return {**nada, "motivo": "o endereço não é de um site público"}
    try:
        status, tipo, corpo, *resto = abrir(url)
    except Exception as e:  # noqa: BLE001 — a falha de uma página não derruba a rotina; o motivo fica escrito
        return {**nada, "motivo": f"a página não abriu ({type(e).__name__})"}
    final = resto[0] if resto and resto[0] else url
    pdf = "pdf" in (tipo or "").lower() or corpo[:5] == b"%PDF-"
    p = _Pagina()
    if not pdf:
        try:
            p.feed(_decodifica(corpo, tipo or ""))
            p.close()
            p._fecha_a()
        except Exception as e:  # noqa: BLE001
            return {**nada, "motivo": f"a página não pôde ser lida ({type(e).__name__})"}
    texto = "\n".join(_linhas_do_texto("".join(p.partes)))
    if _recusa(status, f"{p.titulo} {texto}"):
        return {**nada, "estado": "recusou", "motivo": f"o site recusou a leitura (HTTP {status})" if status != 200 else "o site pediu verificação humana"}
    if status >= 400 or status < 200:
        return {**nada, "motivo": f"a página não existe mais (HTTP {status})" if status in (404, 410) else f"a página não respondeu (HTTP {status})"}
    if pdf:
        return {**nada, "motivo": "o endereço é o arquivo do edital, não uma página onde o resultado possa aparecer"}
    base = urljoin(final, p.base) if p.base else final
    ligs = []
    for a in p.ligacoes:
        try:
            alvo = urldefrag(urljoin(base, a["href"].strip()))[0]
            host = urlsplit(alvo).hostname or ""
        except ValueError:
            continue
        if not _publico(alvo) or _REDES.search(host) or _impressao(alvo) in (_impressao(final), _impressao(url)):
            continue
        t = " ".join((a["texto"] or a["dica"]).split())
        if _SO_BOTAO.fullmatch(_norm(t)):                        # «clique aqui»: quem diz o que é vem antes, no mesmo bloco
            t = " ".join(f"{a['antes']} {a['dica']}".split())
        ligs.append({"texto": t, "url": alvo, "menu": a["menu"]})
    if len(texto) < 200 and len(ligs) < 3:
        return {**nada, "motivo": "a página só aparece com o navegador (sem texto no HTML)"}
    partes = p.partes
    titulos = [{"texto": h, "depois": "".join(partes[i:p.titulos[k + 1][1] if k + 1 < len(p.titulos) else None])} for k, (h, i) in enumerate(p.titulos)]
    return {**nada, "estado": "lida", "titulo": " ".join(p.titulo.split()), "titulos": titulos, "ligacoes": ligs, "texto": texto, "url": final}


# ---------------------------------------------------------------- o documento do resultado
_CNPJ = re.compile(r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}\s?/\s?\d{4}\s?-?\s?\d{2}(?!\d)|(?<!\d)\d{14}(?!\d)")
_CPF = re.compile(r"(?i)(?:\bCPF\b\W{0,4}(?:n[ºo°.]*\s*)?)?(?<![\d*./])"
                  r"(?:[\d*x•]{3}[.\s]{0,2}[\d*x•]{3}[.\s]{0,2}[\d*x•]{3}\s?[-–/.]?\s?[\d*x•]{2})(?![\d*])|\bCPF\b\W{0,4}")
_CONTATO = re.compile(r"\S+@\S+|\(\d{2}\)\s?9?\d{4}[-\s]?\d{4}")
_PESSOA = re.compile(r"(?i)[|,;:–—(-]*\s*\b(?:representante(?: legal)?|respons[aá]vel(?: legal| t[eé]cnic[oa])?|presidente|dirigente|"
                     r"coordenadora?|procuradora?)\b\s*[:|–—-]\s*[^|;)]*\)?|"
                     r"[,(]?\s*\brepresentad[ao]\b[^|;)]*\)?")
_LIGA = r"(?:(?i:de|do|da|dos|das|d[eo]s?|e|para|em|a|o|pr[oó])[\s-]+){0,2}[\"“«'(]?"
_ENTIDADE = re.compile(
    r"\b(?i:associa[cç][aã]o|instituto|funda[cç][aã]o|federa[cç][aã]o|confedera[cç][aã]o|cooperativa|organiza[cç][aã]o|sociedade|irmandade|congrega[cç][aã]o|"
    r"sindicato|igreja|par[oó]quia|liga|uni[aã]o d[aeo]s?|obras? socia(?:l|is)|santa casa|casa d[aeo]s?|lar (?:d[aeo]s?|s[aã]o|santa|santo)|clube|gr[eê]mio|"
    r"academia|companhia|c[aá]ritas|ONG|OSC|OSCIP|APAE|"
    r"centro (?:d[aeo]s?|cultural|social|comunit[aá]rio|educacional|esp[ií]rita|esportivo|recreativo|assistencial|popular|art[ií]stico|"
    r"integrado))\b[\s:-]+" + _LIGA + r"[A-ZÀ-Ý0-9]\w+")
_ENTIDADE_FIM = re.compile(r"\b[A-ZÀ-Ý][\wÀ-ÿ&'.]+\s+(?:Clube|CLUBE|LTDA|Ltda|EIRELI|Eireli|S/A|S\.A\.?|APAE)(?!\w)|\bAPAE\b")
_NAO_E_NOME = re.compile(r"(?i)^\S+(?:\s+d[aeo]s?)?[\s:-]+(?:dever|deve\b|poder|pode\b|ser[aá]|proponente|selecionada|habilitada|interessada|"
                         r"participante|civil|parceir|vencedor|n[aã]o\b|que\b|cuj|com\b|sem\b|social civil|administra)")
_ENDERECO = re.compile(r"(?i)\b(?:rua|r\.|av\.?|avenida|pra[cç]a|quadra|qd\.?|setor|bairro|cep|travessa|rodovia|endere[cç]o|local)\b")
_NEGATIVA = r"inabilitad|desclassificad|reprovad|eliminad|indeferid|nao (?:habilitad|classificad|selecionad|aprovad|contemplad)|desabilitad"
_SINAL = rf"\b(?:{_NEGATIVA}|(?:pre)?selecionad|habilitad|classificad|aprovad|deferid|contemplad|premiad|vencedor|suplente|homologad|convocad)"
_SITUACAO = re.compile(_SINAL + r"\w*")
_LISTA = re.compile(_SINAL + r"(?:[ao]s|es|s)\b")


def _entidade(linha: str) -> re.Match[str] | None:
    for rx in (_ENTIDADE, _ENTIDADE_FIM):
        for m in rx.finditer(linha):
            if m.group(0)[0].isupper() and not _NAO_E_NOME.match(m.group(0)) and not _ENDERECO.search(linha[:m.start()].rsplit("|", 1)[-1]):
                return m
    return None


def _completa(linha: str) -> bool:
    """A célula que o PDF pôs na linha de baixo: só o CNPJ, só a nota ou só a situação (no singular: no plural é o título de uma lista)."""
    n = _norm(linha)
    return bool(_CNPJ.fullmatch(re.sub(r"(?i)^cnpj\W*", "", linha)) or re.fullmatch(r"\d{1,3}[.,]\d{1,3}", linha)
                or len(linha) < 40 and _SITUACAO.match(n) and not _LISTA.search(n) and not _entidade(linha))


def sem_dado_pessoal(t: str) -> str:
    """Sem CPF (inteiro ou mascarado), sem contato e sem o nome depois de «representante», «responsável» e iguais."""
    guardados: list[str] = []

    def guarda(m: re.Match[str]) -> str:
        guardados.append(m.group(0))
        return f"\x00{chr(0xE000 + len(guardados) - 1)}\x00"
    t = _CNPJ.sub(guarda, t)
    t = _PESSOA.sub(lambda m: m.group(0) if _entidade(m.group(0)) else " ", _CONTATO.sub(" ", _CPF.sub(" ", t)))
    t = re.sub(r"\x00(.)\x00", lambda m: guardados[ord(m.group(1)) - 0xE000], t)
    return re.sub(r"\s+", " ", re.sub(r"(?:\|\s*){2,}", "| ", t)).strip(" |,;:-–—()")


def linhas_com_entidade(texto: str, orgao: str = "") -> list[str]:
    """As linhas curtas em que a associação pode achar o próprio nome ou CNPJ. A situação que vem na linha seguinte (a célula do PDF) é
    juntada, e a lista em que o nome estava («inabilitadas») é dita. A linha só com CNPJ guarda só o CNPJ (o microempreendedor tem o
    nome da pessoa)."""
    linhas = [s.strip() for li in _linhas_do_texto(texto) for s in (li.split(";") if len(li) > MAX_LETRAS else [li]) if s.strip()]
    saida: dict[str, None] = {}
    lista, dono, i = "", _limpo(orgao), 0
    while i < len(linhas) and len(saida) < MAX_LINHAS:
        li = linhas[i]
        i += 1
        m, cnpj = _entidade(li), _CNPJ.search(li)
        if not m and not cnpj:
            n = _norm(li)
            if len(li) <= 90 and _LISTA.search(n):               # «Habilitadas e inabilitadas» não diz de que lado a linha está
                sinais = {bool(re.match(_NEGATIVA, x.group(0))) for x in _LISTA.finditer(n)}
                lista = re.sub(r"\s+", " ", sem_dado_pessoal(li))[:60] if len(sinais) == 1 else ""
            continue
        if m and i < len(linhas) and re.search(r"(?i)\s(?:d[aeo]s?|e|para|em)$", li) and not _entidade(linhas[i]):
            li, i = f"{li} {linhas[i]}", i + 1                   # o nome partido no meio («Associação dos Moradores do»)
        for _ in range(3):
            if i >= len(linhas) or not _completa(linhas[i]):
                break
            li, i = f"{li} | {linhas[i]}", i + 1
        s = _SITUACAO.search(_norm(li))
        if not m:
            li = " | ".join(x for x in (f"CNPJ {_CNPJ.search(li).group(0)}", s.group(0) if s else "") if x)  # type: ignore[union-attr]
        limpa = sem_dado_pessoal(li)
        if not (_entidade(limpa) or _CNPJ.search(limpa)) or "©" in limpa or _limpo(limpa) == dono:
            continue
        sufixo = f" (na lista: {lista})" if lista and not s else ""
        espaco = MAX_LETRAS - len(sufixo)
        if len(limpa) > espaco:                                  # a linha longa: do nome em diante, com a situação que vier depois do corte
            a = _entidade(limpa) or _CNPJ.search(limpa)
            corte = limpa[a.start() if a else 0:]
            s2 = _SITUACAO.search(_norm(corte[espaco - 30:])) if len(corte) > espaco else None
            limpa = corte[:espaco - 30].rstrip() + f" … {s2.group(0)}"[:30] if s2 else corte[:espaco].rstrip()
        saida[limpa + sufixo] = None
    return list(saida)


def _texto_do_pdf(corpo: bytes) -> str | None:
    """O texto do PDF pelo leitor que houver (extra «leitura»); sem leitor, ou sem texto (digitalizado), None."""
    paginas: list[str] = []
    try:
        import pymupdf
        with pymupdf.open(stream=corpo, filetype="pdf") as d:
            paginas = [d[i].get_text() for i in range(min(len(d), MAX_PAGINAS_PDF))]
    except Exception:  # noqa: BLE001 — sem o pymupdf (ou com o arquivo que ele não abre), o outro leitor tenta
        try:
            import pypdfium2
            with _PDFIUM:                                        # o pdfium não aceita duas linhas de execução ao mesmo tempo
                doc = pypdfium2.PdfDocument(corpo)
                try:
                    paginas = [doc[i].get_textpage().get_text_range() for i in range(min(len(doc), MAX_PAGINAS_PDF))]
                finally:
                    doc.close()
        except Exception:  # noqa: BLE001
            return None
    t = "\n".join(paginas)
    return t if len(t.strip()) >= 40 else None


_PDFIUM = threading.Lock()


def _ajusta_tipo(tipo: str, texto: str | None) -> tuple[str, bool]:
    """(o tipo, a conferir). O «resultado» sem adjetivo: o documento diz. Sem ele dizer, fica preliminar e a conferir: perder o prazo
    do recurso custa mais que conferir um resultado que já era o final."""
    if tipo != "resultado":
        return tipo, False
    n = _norm((texto or "")[:20000])
    if re.search(r"resultado (?:\w+ ){0,3}(?:preliminar|provisorio|parcial)|(?:cabera|interpor|interposicao de|prazo (?:de|para)) recurso", n):
        return "resultado_preliminar", False
    if re.search(r"resultado (?:\w+ ){0,3}(?:final|definitivo)|homolog", n):
        return "resultado_final", False
    return "resultado_preliminar", True


def ler_documento(achado: dict[str, Any], abrir: Abrir, orgao: str = "") -> None:
    """Lê o documento do achado e deixa nele só as linhas curtas, com `leitura` dizendo se leu (R45)."""
    achado["tentativas"] = achado.get("tentativas", 0) + 1
    try:
        status, tipo, corpo, *_ = abrir(achado["url"])
    except Exception:  # noqa: BLE001
        achado["leitura"] = "nao_lido"
        return
    if corpo[:5] == b"%PDF-":
        texto = _texto_do_pdf(corpo) if 200 <= status < 300 else None
    elif re.search(r"html|text/plain", (tipo or "").lower()):
        p = _Pagina()
        p.feed(_decodifica(corpo, tipo or ""))
        p.close()
        texto = "".join(p.partes)
    else:
        texto = None
    if not 200 <= status < 300 or (texto is not None and _recusa(status, texto)):
        achado["leitura"] = "nao_lido"
        return
    if texto is None:
        achado["leitura"], achado["tentativas"] = "sem_texto", 9  # digitalizado ou de outro formato: tentar de novo não muda
    else:
        achado["leitura"], achado["linhas"] = "lido", linhas_com_entidade(texto, orgao)
    if achado["tipo"] == "resultado" or achado.get("a_conferir"):
        achado["tipo"], conferir = _ajusta_tipo("resultado", texto)
        achado.pop("a_conferir", None)
        if conferir:
            achado["a_conferir"] = True


# ---------------------------------------------------------------- o que vale como achado
def _data(t: str, hoje: str) -> str | None:
    for d, m, a in re.findall(r"(?<!\d)(\d{2})[/.-](\d{2})[/.-](20\d\d)(?!\d)", t or ""):
        try:
            x = date(int(a), int(m), int(d)).isoformat()
        except ValueError:
            continue
        if x <= hoje:
            return x
    return None


def _edicao(caso: dict[str, Any]) -> set[int]:
    """Os anos da edição: os do título; sem eles, o do encerramento e o do começo do acompanhamento."""
    return _anos(caso.get("titulo") or "") or {int(str(caso[k])[:4]) for k in ("fim", "desde") if caso.get(k)}


def _pagina_propria(caso: dict[str, Any], leitura: dict[str, Any]) -> bool:
    """A página é do edital (o número ou o nome dele está no título ou no endereço), não a capa nem a lista de editais."""
    p = urlsplit(caso["url"])
    if not p.path.strip("/") and not p.query:
        return False
    rotulo = " ".join((leitura["titulo"], *(h["texto"] for h in leitura["titulos"][:2]), unquote(f"{p.path} {p.query}")))
    meus, dela = _numeros(caso.get("titulo") or ""), _numeros(rotulo)
    if meus and dela:
        return _mesmo_numero(meus, dela)
    t = _termos(caso.get("titulo") or "")
    return bool(t) and len(t & _termos(rotulo)) >= max(min(2, len(t)), 0.6 * len(t))


def _vale(caso: dict[str, Any], leitura: dict[str, Any], texto: str, endereco: str, propria: bool, nova: bool) -> bool:
    """A regra da precisão. `texto` é o da ligação; `endereco`, o dela (o nome do arquivo também cita o edital)."""
    tudo, arquivo = f"{texto} {endereco}", endereco.rsplit("/", 1)[-1]
    if _GENERICA.fullmatch(_limpo(texto)) and not (propria and _DOCUMENTO.search(endereco)):
        return False                                             # o «Resultados» do menu
    meus, dela = _numeros(caso.get("titulo") or ""), _numeros(f"{texto} {arquivo}")
    if meus and dela and not _mesmo_numero(meus, dela):
        return False                                             # o número de outro edital
    anos, edicao = _anos(texto) or _anos(arquivo) or _anos(endereco), _edicao(caso)
    if anos and edicao and max(anos) < min(edicao):
        return False                                             # a edição anterior
    cita_numero = bool(meus and _mesmo_numero(meus, dela))
    do_caso = _termos(caso.get("titulo") or "")
    proprios = _termos(texto)
    if not cita_numero and len(proprios) >= 2:                   # nomeia outra coisa que não este edital
        conhecidos = do_caso | _termos(caso.get("orgao") or "") | (_termos(leitura["titulo"]) if propria else set())
        if len(proprios & conhecidos) <= len(proprios) / 2:
            return False
    if propria:
        return nova or cita_numero or bool(_anos(tudo) & edicao)
    cita_nome = len(do_caso) >= 2 and len(do_caso & _termos(tudo)) >= max(2, 0.6 * len(do_caso))
    return nova and (cita_numero or cita_nome)


def achar(caso: dict[str, Any], leitura: dict[str, Any], hoje: str) -> list[dict[str, Any]]:
    """Os achados novos da página, e a linha de base atualizada no caso (só o hash das ligações que falam de resultado).
    O resultado escrito na própria página (um título seguido dos nomes) também vale, com as linhas dele."""
    primeira = "base" not in caso
    base, ja = set(caso.get("base") or []), {_impressao(a["url"]) if "#" not in a["url"] else a["url"].rsplit("#", 1)[1] for a in caso.get("achados") or []}
    propria = _pagina_propria(caso, leitura)
    novos: list[dict[str, Any]] = []
    vistas: list[str] = []
    pistas: list[dict[str, str]] = []                            # já estava lá na primeira leitura do encerrado: não é achado, é para conferir
    for lig in leitura["ligacoes"]:
        texto, arquivo = lig["texto"], unquote(urlsplit(lig["url"]).path.rsplit("/", 1)[-1])
        tipo = tipo_da_ligacao(texto) or ("" if texto and not _SO_BOTAO.fullmatch(_norm(texto)) else tipo_da_ligacao(re.sub(r"\.\w{2,5}$", "", arquivo)))
        h = _impressao(lig["url"])
        if not tipo or h in vistas:
            continue
        vistas.append(h)
        if h in ja or lig["menu"]:
            continue
        nome = sem_dado_pessoal(texto)[:MAX_LETRAS] or _limpo(arquivo)[:MAX_LETRAS]
        if not _vale(caso, leitura, texto, lig["url"], propria, not primeira and h not in base):
            if primeira and propria and tipo != "retificacao" and str(caso.get("fim") or "9999") < hoje and _vale(caso, leitura, texto, lig["url"], True, True):
                pistas.append({"titulo": nome, "url": lig["url"]})
            continue
        ja.add(h)
        novos.append({"tipo": tipo, "titulo": nome, "url": lig["url"], "visto_em": hoje, "data": _data(texto, hoje), "linhas": []})
    com_ligacao = {_limpo(x["texto"]) for x in leitura["ligacoes"]}
    for t in leitura["titulos"]:
        tipo = tipo_da_ligacao(t["texto"])
        h = hashlib.sha256(_limpo(t["texto"]).encode()).hexdigest()[:12]
        if not tipo or tipo == "retificacao" or _limpo(t["texto"]) in com_ligacao or h in vistas:
            continue
        linhas = linhas_com_entidade(t["depois"], caso.get("orgao") or "")
        if not linhas:                                           # o título sem nomes embaixo é só o aviso de que haverá resultado
            continue
        vistas.append(h)
        if h in ja or not propria or not _vale(caso, leitura, t["texto"], "", propria, not primeira and h not in base):
            continue
        ja.add(h)
        tipo, conferir = _ajusta_tipo(tipo, t["depois"])
        novos.append({"tipo": tipo, "titulo": sem_dado_pessoal(t["texto"])[:MAX_LETRAS], "url": f"{urldefrag(caso['url'])[0]}#{h}", "visto_em": hoje,
                      "data": _data(t["texto"], hoje), "linhas": linhas, "leitura": "lido", **({"a_conferir": True} if conferir else {})})
    if pistas:
        caso["pistas"] = pistas[:3]
    caso["base"] = [*(caso.get("base") or []), *(h for h in vistas if h not in base)][-MAX_BASE:]
    return novos


# ---------------------------------------------------------------- o registro
def _dias(a: str, b: str) -> int:
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days


def _data_valida(v: Any) -> str | None:
    try:
        return date.fromisoformat(str(v)[:10]).isoformat() if v else None
    except ValueError:
        return None


def juntar(registro: dict[str, Any], unidos: dict[str, str]) -> None:
    """R69: o livro que se juntou a outro leva o que foi achado para o livro que ficou (a página troca a chave do mesmo jeito)."""
    casos = registro.setdefault("casos", {})
    for velho, fica in unidos.items():
        r = casos.pop(velho, None)
        if r is None:
            continue
        if fica not in casos:
            casos[fica] = {**r, "id": fica}
            continue
        tem = {a["url"] for a in casos[fica].get("achados") or []}
        extra = [a for a in r.get("achados") or [] if a["url"] not in tem]
        if extra:
            casos[fica]["achados"] = [*(casos[fica].get("achados") or []), *extra][-MAX_ACHADOS:]


def acompanhar(registro: dict[str, Any], casos: Iterable[dict[str, Any]], hoje: str) -> dict[str, Any]:
    """Põe no registro toda oportunidade com endereço e tira a que passou do tempo. Nada diz quem se inscreveu: entram todas.
    A lista vazia (o site não respondeu) não faz ninguém sumir."""
    r = registro.setdefault("casos", {})
    vistos = set()
    for c in casos:
        url, fim = str(c.get("url") or "").strip(), _data_valida(c.get("fim"))
        if not c.get("id") or not url:
            continue
        vistos.add(c["id"])
        if c["id"] not in r and fim and _dias(fim, hoje) > DIAS_DE_ACOMPANHAMENTO:
            continue
        antes = r.setdefault(c["id"], {"id": c["id"], "desde": hoje})
        if antes.get("url") not in (None, url):                  # outra página: a linha de base da antiga não serve
            for k in ("base", "tentado_em", "lido_em", "estado", "motivo", "falhas", "pistas"):
                antes.pop(k, None)
        antes.update(titulo=str(c.get("titulo") or "")[:300], orgao=str(c.get("orgao") or "")[:200], url=url, fim=fim)
        antes.pop("sumiu_em", None)
        if not fim or _dias(fim, hoje) <= DIAS_DE_ACOMPANHAMENTO:
            antes.pop("fora_em", None)                           # o prazo prorrogado volta ao acompanhamento
    for i, x in list(r.items()):
        if vistos and i not in vistos:
            x.setdefault("sumiu_em", hoje)
        ate = x.get("fim") or x.get("sumiu_em")
        if x.get("fora_em") or not ate or _dias(ate, hoje) <= DIAS_DE_ACOMPANHAMENTO:
            continue
        if x.get("achados"):
            r[i] = {**{k: v for k, v in x.items() if k not in ("base", "falhas", "tentado_em")}, "fora_em": hoje}
        else:
            del r[i]
    return registro


def _intervalo(x: dict[str, Any], hoje: str) -> int:
    """O encerrado, todo dia; o aberto e o sem prazo, a cada 7 dias. A página que falhou três vezes e a que já deu o final, também 7."""
    if not x.get("fim") or x["fim"] >= hoje or x.get("falhas", 0) >= 3 or any(a["tipo"] == "resultado_final" for a in x.get("achados") or []):
        return 7
    return 1


def _dominio(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")


def escolher(registro: dict[str, Any], hoje: str, limite: int) -> list[str]:
    """Os casos a ler agora, os mais atrasados primeiro. O site que recusou hoje não é tentado de novo hoje, por nenhum caso dele."""
    casos = {i: x for i, x in registro.get("casos", {}).items() if not x.get("fora_em")}
    recusaram = {_dominio(x["url"]) for x in casos.values() if x.get("estado") == "recusou" and x.get("tentado_em") == hoje}
    fila = []
    for i, x in casos.items():
        passou = _dias(x["tentado_em"], hoje) if x.get("tentado_em") else 40
        atraso = passou - _intervalo(x, hoje)
        if passou > 0 and atraso >= 0 and _dominio(x["url"]) not in recusaram:
            fila.append((-atraso, 0 if x.get("fim") and x["fim"] < hoje else 1, x.get("fim") or "9999", i))
    return [i for *_, i in sorted(fila)[:max(0, limite)]]


def ler_caso(caso: dict[str, Any], abrir: Abrir, hoje: str) -> int:
    """Lê a página do caso e os documentos novos. Devolve quantos achados novos."""
    leitura = ler_pagina(caso["url"], abrir)
    caso["tentado_em"] = hoje
    if leitura["estado"] != "lida":
        caso.update(estado=leitura["estado"], motivo=leitura["motivo"])
        if leitura["estado"] == "sem_pagina":
            caso["falhas"] = caso.get("falhas", 0) + 1
        return 0
    novos = achar(caso, leitura, hoje)
    caso.update(estado="lida", lido_em=hoje)
    caso.pop("motivo", None)
    caso.pop("falhas", None)
    guardados = [*(caso.get("achados") or []), *novos][-MAX_ACHADOS:]
    pendentes = [a for a in guardados if a["tipo"] != "retificacao" and a.get("leitura") not in ("lido", "sem_texto") and a.get("tentativas", 0) < 3]
    for a in pendentes[-DOCS_POR_LEITURA:]:
        try:
            ler_documento(a, abrir, caso.get("orgao") or "")
        except Exception:  # noqa: BLE001 — o documento estragado não apaga o achado
            a["leitura"] = "nao_lido"
    for a in guardados:
        if a["tipo"] == "resultado":                             # o documento não foi lido: a conferir, do lado que não perde o recurso
            a.update(tipo="resultado_preliminar", a_conferir=True)
    if guardados:
        caso["achados"] = guardados
    return len(novos)


def publicar(registro: dict[str, Any]) -> dict[str, Any]:
    """O que vai ao site (dados/farol_resultados.json), igual para todos: a página da associação é que procura o nome dela aqui.
    Sem leitura, `lido_em` é nulo e o `motivo` diz que não leu (R45); «aguardando» só é afirmação quando há `lido_em`.
    `conferir` são as ligações de resultado que já estavam na página do encerrado na primeira leitura, sem citar o número nem o ano."""
    saida: dict[str, Any] = {}
    casos = registro.get("casos") or {}
    for i, x in sorted(casos.items()):
        achados = [{**{k: a.get(k) for k in ("tipo", "titulo", "url", "visto_em", "data")}, "linhas": list(a.get("linhas") or []),
                    "lido": a.get("leitura") == "lido", "a_conferir": bool(a.get("a_conferir"))} for a in reversed(x.get("achados") or [])]
        estado, motivo = "aguardando", ""
        if any(a["tipo"] in SAIU for a in achados):
            estado = "saiu"
        elif x.get("estado") in ("recusou", "sem_pagina"):
            estado = x["estado"]
        if x.get("motivo"):
            motivo = x["motivo"]
        elif not x.get("lido_em"):
            motivo = "a página ainda não foi lida"
        saida[i] = {"titulo": x.get("titulo") or "", "fim": x.get("fim"), "lido_em": x.get("lido_em"), "estado": estado, "motivo": motivo, "achados": achados,
                    "conferir": [] if estado == "saiu" else list(x.get("pistas") or [])}
    return {"gerado_em": registro.get("atualizado_em"), "acompanhados": sum(1 for x in casos.values() if not x.get("fora_em")), "resultados": saida}


# ---------------------------------------------------------------- a rotina
class _SoPublico(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        if not _publico(newurl):
            raise urllib.error.URLError("o endereço levou a um lugar que não é público")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_ABRIDOR = urllib.request.build_opener(_SoPublico())


def abrir_rede(url: str, prazo: float = PRAZO, maximo: int = MAX_BYTES) -> tuple[int, str, bytes, str]:
    """Uma leitura só, com o agente honesto e o prazo valendo para a página inteira."""
    fim = time.monotonic() + prazo
    pedido = urllib.request.Request(quote(url, safe="%/:=&?~#+!$,;'@()*[]"), headers={"User-Agent": AGENTE, "Accept": "text/html,application/pdf,*/*;q=0.8"})
    try:
        r = _ABRIDOR.open(pedido, timeout=prazo)
    except urllib.error.HTTPError as e:
        with e:
            return e.code, e.headers.get("Content-Type") or "", e.read(200_000), url
    with r:
        partes, n = [], 0
        while pedaco := r.read1(65536):
            partes.append(pedaco)
            n += len(pedaco)
            if n > maximo:
                raise ValueError("arquivo grande demais")
            if time.monotonic() > fim:
                raise TimeoutError("a página demorou demais")
        return r.status, r.headers.get("Content-Type") or "", b"".join(partes), r.geturl()


class Acesso:
    """O acesso educado: uma leitura por vez em cada domínio, com a espera entre elas (a do robots.txt, se for maior: R03), e nenhum
    novo pedido ao domínio que recusou nesta rodada. O mesmo endereço é lido uma vez só."""

    def __init__(self, abrir: Abrir, espera: float = ESPERA) -> None:
        self.abrir, self.espera = abrir, espera
        self.travas: dict[str, threading.Lock] = defaultdict(threading.Lock)
        self.ultimo: dict[str, float] = {}
        self.intervalo: dict[str, float] = {}
        self.recusou: set[str] = set()
        self._geral = threading.Lock()

    def _pede(self, d: str, url: str) -> tuple[Any, ...]:
        falta = self.ultimo.get(d, -1e9) + self.intervalo.get(d, self.espera) - time.monotonic()
        if falta > 0:
            time.sleep(falta)
        try:
            return self.abrir(url)
        finally:
            self.ultimo[d] = time.monotonic()

    def __call__(self, url: str) -> tuple[Any, ...]:
        d = _dominio(url)
        with self._geral:
            trava = self.travas[d]
        with trava:
            if d in self.recusou:
                raise PermissionError("o site recusou a leitura nesta rodada")
            if d not in self.intervalo:
                self.intervalo[d] = self.espera
                p = urlsplit(url)
                try:
                    status, _, corpo, *_r = self._pede(d, f"{p.scheme}://{p.netloc}/robots.txt")
                    pedidas = re.findall(rb"(?im)^\s*crawl-delay\s*:\s*(\d+(?:\.\d+)?)", corpo[:100_000]) if status == 200 else []
                    self.intervalo[d] = min(30.0, max([self.espera, *map(float, pedidas)])) if self.espera else 0.0
                except Exception:  # noqa: BLE001 — sem robots.txt, a espera de costume
                    pass
            r = self._pede(d, url)
            if r[0] in (401, 403, 429, 451):
                self.recusou.add(d)
            return r


def rodar(registro: dict[str, Any], hoje: str, limite: int, minutos: float, abrir: Abrir = abrir_rede, espera: float = ESPERA) -> dict[str, int]:
    """Lê os escolhidos, no máximo quatro ao mesmo tempo e um por domínio. O que não couber no tempo fica para a próxima rodada."""
    fim, acesso = time.monotonic() + minutos * 60, Acesso(abrir, espera)
    grupos: dict[str, list[str]] = defaultdict(list)
    escolhidos = escolher(registro, hoje, limite)
    for i in escolhidos:
        grupos[_dominio(registro["casos"][i]["url"])].append(i)
    conta = {"escolhidos": len(escolhidos), "lidos": 0, "recusaram": 0, "sem_pagina": 0, "sem_tempo": 0, "achados": 0}
    trava = threading.Lock()

    def grupo(dominio: str, ids: list[str]) -> None:
        recusado = False
        for i in ids:
            caso = registro["casos"][i]
            if time.monotonic() > fim:
                with trava:
                    conta["sem_tempo"] += 1
                continue
            try:
                if recusado or dominio in acesso.recusou:
                    caso.update(tentado_em=hoje, estado="recusou", motivo="o site recusou a leitura")
                    n = 0
                else:
                    n = ler_caso(caso, acesso, hoje)
                    recusado = caso["estado"] == "recusou"
            except Exception as e:  # noqa: BLE001 — um caso não derruba a rotina
                caso.update(tentado_em=hoje, estado="sem_pagina", motivo=f"a leitura falhou ({type(e).__name__})", falhas=caso.get("falhas", 0) + 1)
                n = 0
            with trava:
                conta["achados"] += n
                conta[{"lida": "lidos", "recusou": "recusaram"}.get(caso["estado"], "sem_pagina")] += 1

    with ThreadPoolExecutor(max_workers=PARALELAS) as ex:
        for f in [ex.submit(grupo, d, ids) for d, ids in grupos.items()]:
            f.result()
    return conta


def _essencial(registro: dict[str, Any]) -> dict[str, Any]:
    return {i: {k: v for k, v in x.items() if k not in ("tentado_em", "lido_em", "falhas")} for i, x in (registro.get("casos") or {}).items()}


def precisa_gravar(antes: dict[str, Any], depois: dict[str, Any], hoje: str) -> bool:
    """Houve novidade (caso, linha de base, estado ou achado)? Grava. Só mudou a data da leitura? No máximo uma vez por dia."""
    return _essencial(antes) != _essencial(depois) or (antes != depois and str(antes.get("atualizado_em") or "")[:10] != hoje)


def casos_do_site(site: str, abrir: Abrir) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """As oportunidades de todas as associações do Enquadramento, com os fatos do Farol, do que o site já publica."""
    def baixa(nome: str) -> dict[str, Any]:
        status, _, corpo, *_r = abrir(f"{site.rstrip('/')}/{nome}")
        if status != 200:
            raise OSError(f"{nome}: HTTP {status}")
        return json.loads(corpo)
    painel, farol = baixa("dashboard-dados.json"), baixa("dados/farol.json")
    fatos, casos = farol.get("casos") or {}, {}
    for a in painel.get("enquadramento") or []:
        for e in a.get("editais") or []:
            f = fatos.get(e.get("id")) or {}
            casos[e["id"]] = {**{k: e.get(k) for k in ("id", "titulo", "orgao", "url", "fim")},
                              "resultado": f.get("resultado") or "", "recurso": f.get("recurso") or ""}
    return list(casos.values()), farol.get("unidos") or {}


def principal(argv: list[str] | None = None, abrir: Abrir | None = None, espera: float = ESPERA) -> int:
    p = argparse.ArgumentParser(description="A busca ativa dos resultados do Farol")
    p.add_argument("--site", required=True)
    p.add_argument("--saida", default=ARQUIVO)
    p.add_argument("--limite", type=int, default=60)
    p.add_argument("--minutos", type=float, default=12)
    a = p.parse_args(argv)
    agora = datetime.now(BRASILIA)
    hoje, saida = agora.date().isoformat(), Path(a.saida)
    registro: dict[str, Any] = {"casos": {}}
    if saida.exists():
        try:
            registro = json.loads(saida.read_text(encoding="utf-8"))
            registro["casos"].items()
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            print(f"::warning::Resultados do Farol: o registro não pôde ser lido ({type(e).__name__}); nada foi gravado por cima dele")
            return 0
    antes = copy.deepcopy(registro)
    try:
        casos, unidos = casos_do_site(a.site, abrir or (lambda u: abrir_rede(u, 120, 200_000_000)))
        juntar(registro, unidos)
        acompanhar(registro, casos, hoje)
    except Exception as e:  # noqa: BLE001 — sem o site, segue com os que já acompanha
        print(f"::warning::Resultados do Farol: a lista do site não veio ({type(e).__name__}: {str(e)[:120]}); seguem os já acompanhados")
        acompanhar(registro, [], hoje)
    try:
        conta = rodar(registro, hoje, a.limite, a.minutos, abrir or abrir_rede, espera)
        print("Resultados do Farol: " + ", ".join(f"{k} {v}" for k, v in conta.items()) + f"; acompanhados {publicar(registro)['acompanhados']}")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::Resultados do Farol: a rodada parou ({type(e).__name__}: {str(e)[:120]})")
    if precisa_gravar(antes, registro, hoje):
        registro["atualizado_em"] = agora.isoformat(timespec="seconds")
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(json.dumps(registro, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"gravado: {saida}")
    else:
        print("nada novo desde a última gravação de hoje")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
