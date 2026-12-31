"""Seguir até a fonte oficial: na página de DIVULGAÇÃO (notícia, post, agregador), o documento OFICIAL do edital.

Lógica aproveitada do Eldorado0 (fonte_oficial.achar_pdfs): só links de documento (PDF, download, anexo, arquivo);
pontos para PDF, para as palavras de edital no texto do link, para as palavras em comum com o título e, sobretudo, para
o mesmo número do edital. Redes sociais, encurtadores e republicadores nunca contam; as plataformas oficiais de
inscrição (Prosas, Mapas Culturais, Transferegov...) contam como fonte.
"""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import urljoin, urlsplit

from selectolax.lexbor import LexborHTMLParser

from ..acesso.escada import dominio

CHAVE = re.compile(r"(?i)edital|regulamento|chamada|chamamento|anexo|termo de refer|retifica|cronograma|instru[çc][ãa]o normativa|portaria")
DOCUMENTO = re.compile(r"(?i)\.(pdf|docx?|odt|xlsx?|zip)($|\?)|download|/arquivos?/|anexo|/uploads?/|/files?/|documento")
NAO_FONTE = ("facebook.com", "instagram.com", "twitter.com", "x.com", "linkedin.com", "youtube.com", "whatsapp", "t.me", "google.com",
             "goo.gl", "bit.ly", "wa.me", "tiktok.com")
PLATAFORMA_OFICIAL = ("prosas.com.br", "prosas.org", "mapacultural", "mapas.cultura", "mapa.cultura.gov.br", "editais.cultura.gov.br",
                      "editais.funarte.gov.br", "transferegov", "plataformamaisbrasil", "salic.cultura.gov.br")
# 31/12/2026: a figura do anúncio («edital.png») passava por documento oficial e tomava o lugar da página que tinha o prazo (48 achados)
FIGURA = re.compile(r"(?i)\.(png|jpe?g|gif|webp|svg|bmp|ico|avif)($|[?#])")
# o que o próprio divulgador chama de oficial: AltEditais e CapitaAI mostravam o endereço, e ele era descartado por não ser PDF (14% com link)
ROTULO_OFICIAL = re.compile(r"\b(?:link|pagina|site|fonte|publicacao) oficial\b|\bedital (?:oficial|completo|na integra)\b")
VAZIAS = {"para", "com", "edital", "editais", "abre", "aberta", "abertas", "inscricoes", "inscricao", "sobre", "pela", "pelo", "como", "mais", "sera", "serao"}


def _sem(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(c))


def tokens(*textos: str) -> set[str]:
    return {p for t in textos for p in re.findall(r"[a-z0-9]{4,}", _sem(t)) if p not in VAZIAS}


def numero(texto: str) -> str | None:
    m = re.search(r"n[º°o.]*\s*(\d{1,4})\s*[/_-]\s*(20\d\d)", _sem(texto))
    return f"{int(m.group(1))}/{m.group(2)}" if m else None


def _rotulado(texto: str, dica: str | None, href: str, pagina: str) -> bool:
    """O link que o divulgador rotula como oficial, em outro site, que não seja outro divulgador nem uma página inicial."""
    from ...base.cartorio.origem import eh_republicador, link_generico
    return bool(ROTULO_OFICIAL.search(_sem(f"{texto} {dica or ''}"))) and not mesmo_site(href, pagina) and not eh_republicador(href) \
        and not link_generico(href)


def candidatos(html: bytes | str, url: str, titulo: str = "", limite: int = 3) -> list[dict]:
    """Os documentos oficiais prováveis da página, do mais forte ao mais fraco (só os com 3 pontos ou mais)."""
    texto = html.decode("utf-8", errors="replace") if isinstance(html, bytes) else html
    tk, num, achados, vistos = tokens(titulo), numero(titulo), [], set()
    for a in LexborHTMLParser(texto).css("a[href]"):
        href = urljoin(url, (a.attributes.get("href") or "").strip())
        txt = a.text(strip=True)
        h = href.lower()
        if href in vistos or not h.startswith("http") or any(n in h for n in NAO_FONTE):
            continue
        vistos.add(href)
        plataforma = any(p in h for p in PLATAFORMA_OFICIAL)
        rotulado = _rotulado(txt, a.attributes.get("title"), href, url)
        if FIGURA.search(h) or not (DOCUMENTO.search(h) or plataforma or rotulado):
            continue
        p = 4.0 if rotulado else 0.0
        if re.search(r"\.pdf($|\?)", h):
            p += 2
        if CHAVE.search(txt) or CHAVE.search(h):
            p += 2
        if plataforma:
            p += 1.5
        comuns = len(tk & tokens(txt, href))
        p += min(3, comuns)
        if num and numero(f"{txt} {href}") == num:
            p += 5
        elif comuns < 2 and not (CHAVE.search(txt) or CHAVE.search(h) or plataforma or rotulado):
            continue            # 31/12/2026: o PDF do menu («presidentes-da-camara.pdf») só tem em comum o nome da casa
        if p >= 3:
            achados.append({"url": href, "texto": txt, "pontos": round(p, 1), "dominio": dominio(href)})
    return sorted(achados, key=lambda x: -x["pontos"])[:limite]


def mesmo_site(a: str, b: str) -> bool:
    return (urlsplit(a).hostname or "").removeprefix("www.") == (urlsplit(b).hostname or "").removeprefix("www.")


def normas_recentes(html: bytes | str, url: str, padrao: str, maximo: int = 3, excluir: str | None = None) -> list[dict]:
    """Na página de legislação de um programa, as normas mais recentes (resoluções, instruções normativas, portarias):
    pelo ano no título do link; no mesmo ano, pelo número e, por fim, pela ordem na página (a mais abaixo é a mais nova)."""
    texto = html.decode("utf-8", errors="replace") if isinstance(html, bytes) else html
    rx = re.compile(padrao, re.I)
    fora = re.compile(excluir, re.I) if excluir else None
    normas = []
    for ordem, a in enumerate(LexborHTMLParser(texto).css("a[href]")):
        txt = a.text(strip=True)
        href = urljoin(url, (a.attributes.get("href") or "").strip())
        if not txt or not rx.search(_sem(txt)) or not href.startswith("http") or any(n in href.lower() for n in NAO_FONTE):
            continue
        if fora and (fora.search(_sem(txt)) or fora.search(_sem(href.rsplit("/", 1)[-1]))):
            continue
        anos = [int(x) for x in re.findall(r"\b(20\d\d|19\d\d)\b", txt)]
        num = re.search(r"n[º°o.]*\s*(\d{1,4})", _sem(txt))
        normas.append({"url": href, "texto": txt, "ano": max(anos) if anos else 0, "numero": int(num.group(1)) if num else 0, "ordem": ordem})
    unicas = {n["url"]: n for n in normas}.values()
    return sorted(unicas, key=lambda n: (n["ano"], n["numero"], n["ordem"]), reverse=True)[:maximo]
