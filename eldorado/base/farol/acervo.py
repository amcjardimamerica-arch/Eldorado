"""O acervo de leis do Farol (titular, 31/12/2026, R120): o texto de cada norma que o Farol usa, como a fonte oficial publica.

O catálogo é config/farol_gestao/leis.json: a norma, o endereço oficial, o assunto, os artigos que importam e para quê. Aqui a página oficial é
lida e o texto fica em verificacao/farol_leis/<id>.json, em blocos: o artigo, o parágrafo da fonte e a marca do que a própria fonte mostra
riscado (a redação antiga ou revogada). A cada leitura, os artigos são comparados com os da leitura anterior: mudou um, a Biblioteca diz qual
e quando, e a ficha que se apoia nele avisa. Lei é texto público e é a exceção prevista na R35; nenhuma página de edital, notícia ou
terceiro é guardada. O site que recusa a leitura fica recusado: vale o texto da última leitura, com a data dela.

    python -m eldorado.base.farol.acervo --raiz . --minutos 40
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

CATALOGO, PASTA = Path("config/farol_gestao/leis.json"), Path("verificacao/farol_leis")
RELER = 6                                                           # dias: a rotina é semanal
_BLOCO = {"p", "div", "br", "tr", "li", "ul", "ol", "table", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "center", "hr", "section", "article", "td", "th", "pre"}
_FORA = {"script", "style", "head", "noscript", "svg", "nav", "button", "select"}      # «form» não: a página da Prefeitura abre e não fecha
_RISCO = {"strike", "s", "del"}
_VAZIAS = {"br", "hr", "img", "input", "meta", "link", "col", "base", "area", "wbr"}
_ART = re.compile(r"^[\"“”'‘’«\s]*Art(?:igo)?s?\s*\.?\s*(\d{1,3}(?:\.\d{3})*|\d+)\s*(?:[º°ªo]\b\.?|[º°ª])?\s*(?:[-–]\s*([A-Z]{1,2})\b(?![a-zà-ú]))?", re.I)
_UNICO = re.compile(r"^[\"“”'\s]*Artigo\s+[úu]nico", re.I)
_TROCA = str.maketrans({"Ɵ": "ti", "ơ": "tí", "Ʃ": "tt", "ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi"})   # as letras juntas que alguns arquivos da Câmara trocam
_COMECO = re.compile(r"^(?:Art(?:igo)?\.?\s*\d|§+\s*\d|Par[áa]grafo [úu]nico|[IVXLCDM]{1,8}\s*[-–—]\s|[a-z]{1,2}\)\s|\d{1,2}(?:\.\d+)*\s*[-.)]\s|CAP[ÍI]TULO\b|T[ÍI]TULO\b|Se[çc][ãa]o\b|SE[ÇC][ÃA]O\b|ANEXO\b|LIVRO\b)")


class _Leis(HTMLParser):
    """Os parágrafos da página, com o risco da própria fonte. O risco aberto e não fechado atravessa os parágrafos, como no navegador."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocos: list[tuple[str, bool]] = []
        self._t: list[tuple[str, bool]] = []
        self._risco: list[str] = []
        self._pilha: list[tuple[str, bool]] = []
        self._fora = 0
        self._sup = False

    def _fecha(self) -> None:
        t = re.sub(r"\s+", " ", "".join(x for x, _ in self._t)).strip()
        if t:
            riscadas = sum(len(x.strip()) for x, r in self._t if r)
            self.blocos.append((t, riscadas * 2 > sum(len(x.strip()) for x, _ in self._t)))
        self._t = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _FORA:
            self._fora += 1
            return
        if tag in _BLOCO:
            self._fecha()
        if tag == "sup":
            self._sup = True
        if tag in _RISCO:
            self._risco.append(tag)
        elif tag not in _VAZIAS:
            estilo = " ".join(v or "" for k, v in attrs if k == "style")
            r = bool(re.search(r"line-through", estilo, re.I))
            self._pilha.append((tag, r))

    def handle_endtag(self, tag: str) -> None:
        if tag in _FORA:
            self._fora = max(0, self._fora - 1)
            return
        if tag == "sup":
            self._sup = False
        if tag in _RISCO:
            if tag in self._risco:
                self._risco.reverse()
                self._risco.remove(tag)
                self._risco.reverse()
            return
        for i in range(len(self._pilha) - 1, -1, -1):
            if self._pilha[i][0] == tag:
                del self._pilha[i:]
                break
        if tag in _BLOCO:
            self._fecha()

    def handle_data(self, d: str) -> None:
        if self._fora:
            return
        if self._sup and d.strip().lower() in ("o", "a"):
            d = {"o": "º", "a": "ª"}[d.strip().lower()]
        self._t.append((d, bool(self._risco) or any(r for _, r in self._pilha)))


def do_html(pagina: str) -> list[tuple[str, bool]]:
    p = _Leis()
    p.feed(re.sub(r"(?s)<!--.*?-->", " ", pagina))
    p.close()
    p._fecha()
    saida: list[tuple[str, bool]] = []
    for t, r in p.blocos:                                           # «Art. 5º» sozinho numa linha: o texto vem no parágrafo seguinte
        if saida and saida[-1][1] == r and re.fullmatch(r"(?:Art\.?\s*[\d.]+\s*[º°o]?(?:-[A-Z])?\.?|§\s*\d+\s*[º°o]?|[IVXLC]+\s*[-–]|[a-z]\))", saida[-1][0]):
            saida[-1] = (f"{saida[-1][0]} {t}", r)
        else:
            saida.append((t, r))
    return saida


def do_pdf(paginas: list[str]) -> list[tuple[str, bool]]:
    """As linhas do arquivo viram parágrafos: um artigo, um parágrafo, um inciso ou um título começa outro. O cabeçalho repetido sai."""
    linhas = [[re.sub(r"\s+", " ", ln).strip() for ln in p.translate(_TROCA).splitlines()] for p in paginas]
    chave = lambda ln: re.sub(r"\d+", "#", ln)                       # noqa: E731
    conta = Counter(k for p in linhas for k in {chave(ln) for ln in p if ln})
    repete = {k for k, n in conta.items() if len(paginas) >= 3 and n > len(paginas) * .6 and not _COMECO.match(k)}
    saida: list[str] = []
    novo = True
    for p in linhas:
        for ln in p:
            if not ln:
                novo = novo or bool(saida) and saida[-1].endswith((".", ";", ":"))
                continue
            if chave(ln) in repete:
                continue
            if novo or not saida or _COMECO.match(ln) or saida[-1].isupper() != ln.isupper() and (ln.isupper() or saida[-1].isupper()):
                saida.append(ln)
            elif saida[-1].endswith("-") and ln[:1].islower():
                saida[-1] = saida[-1][:-1] + ln
            else:
                saida[-1] += " " + ln
            novo = False
    return [(t, False) for t in saida]


def artigo(texto: str) -> str | None:
    """«Art. 26-A.» vira «26-A»; o que não começa por artigo devolve None."""
    if _UNICO.match(texto):
        return "único"
    m = _ART.match(texto)
    if not m or re.match(r"^\s*(?:,|e\s+\d|a\s+\d)", texto[m.end():]):
        return None
    return m[1].replace(".", "") + (f"-{m[2].upper()}" if m[2] else "")


def montar(blocos: list[tuple[str, bool]], recorte: list[str] | None = None) -> list[list[Any]]:
    """[artigo, texto] ou [artigo, texto, 1], quando a fonte mostra riscado. Com recorte, só os artigos pedidos («44», «46-61»)."""
    atual, saida, citada = "", [], False
    maior = 0
    for t, r in blocos:
        a = artigo(t)
        # a lei que altera outra traz os artigos dela entre aspas: continuam no artigo da lei que os altera
        if a and re.match(r"^[\s]*[\"“”]", t):
            citada, a = True, None
        elif a and citada and a.split("-")[0].isdigit() and not maior < int(a.split("-")[0]) <= maior + 3:
            a = None
        if a:
            atual, citada = a, False
            if a.split("-")[0].isdigit():
                maior = int(a.split("-")[0])
        saida.append([atual, t, 1] if r else [atual, t])
    if recorte:
        quer: set[str] = set()
        for x in recorte:
            m = re.fullmatch(r"(\d+)-(\d+)", x)
            quer |= {str(n) for n in range(int(m[1]), int(m[2]) + 1)} if m else {x}
        saida = [b for b in saida if b[0] in quer or b[0].split("-")[0] in quer]
    return saida


def por_artigo(blocos: list[list[Any]]) -> dict[str, str]:
    """A impressão da redação em vigor de cada artigo: só letras e números, sem o que está riscado."""
    t: dict[str, str] = {}
    for b in blocos:
        if len(b) == 2 and b[0]:
            t[b[0]] = t.get(b[0], "") + re.sub(r"[\W_]+", "", b[1]).lower()
    return {a: hashlib.sha256(x.encode()).hexdigest()[:12] for a, x in t.items()}


def mudancas(antes: list[list[Any]], agora: list[list[Any]]) -> list[str]:
    a, b = por_artigo(antes), por_artigo(agora)
    ordem = lambda x: (int(re.match(r"\d+", x)[0]) if x[:1].isdigit() else 0, x)      # noqa: E731
    return sorted((k for k in a.keys() | b.keys() if a.get(k) != b.get(k)), key=ordem)


def ler_pagina(conteudo: bytes, url: str) -> list[tuple[str, bool]]:
    from ...motores.leitura import leitores
    if conteudo[:5] == b"%PDF-" or conteudo[:2] == b"PK" or conteudo[:4] == b"\xd0\xcf\x11\xe0":
        lido = leitores.padrao().ler(conteudo, url)
        return do_pdf([p.texto or "" for p in lido.paginas])
    return do_html(leitores.decodificar(conteudo))


def catalogo(raiz: Path | str = ".") -> list[dict[str, Any]]:
    return json.loads((Path(raiz) / CATALOGO).read_text(encoding="utf-8"))["itens"]


def ler(raiz: Path | str, lei: str) -> dict[str, Any]:
    try:
        d = json.loads((Path(raiz) / PASTA / f"{lei}.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def bastante(x: dict[str, Any], blocos: list[list[Any]]) -> bool:
    """A leitura vale quando traz os artigos que a ficha da lei diz que importam (ou, sem eles, texto de verdade)."""
    tem = {b[0] for b in blocos}
    chaves = [c["art"] for c in x.get("chaves") or [] if c.get("art")]
    return sum(len(b[1]) for b in blocos) >= 400 and all(c in tem for c in chaves)


def coletar(raiz: Path, buscar: Callable[[str], bytes], agora: datetime, minutos: float = 40, so: set[str] | None = None) -> dict[str, list[str]]:
    fim, conta = time.monotonic() + minutos * 60, {"lidas": [], "mudaram": [], "falhas": []}
    (raiz / PASTA).mkdir(parents=True, exist_ok=True)
    fila = [x for x in catalogo(raiz) if x.get("url") and (not so or x["id"] in so)]
    for x in sorted(fila, key=lambda y: ler(raiz, y["id"]).get("lida_em", "")):
        velho = ler(raiz, x["id"])
        if time.monotonic() > fim:
            break
        if not so and velho.get("url") == x["url"] and velho.get("lida_em", "") > (agora - timedelta(days=RELER)).date().isoformat():
            continue
        try:
            blocos = montar(ler_pagina(buscar(x["url"]), x["url"]), x.get("recorte"))
        except Exception as e:  # noqa: BLE001 — a lei que não abriu fica com o texto da última leitura
            conta["falhas"].append(f"{x['id']}: {type(e).__name__} {str(e)[:120]}")
            continue
        if not bastante(x, blocos):
            conta["falhas"].append(f"{x['id']}: a página abriu sem os artigos esperados ({len(blocos)} parágrafos)")
            continue
        novo = {"id": x["id"], "url": x["url"], "lida_em": agora.date().isoformat(), "blocos": blocos}
        if velho.get("blocos") and velho.get("url") == x["url"]:
            m = mudancas(velho["blocos"], blocos)
            novo.update({"mudou_em": novo["lida_em"], "mudou": m[:40]} if m else {k: velho[k] for k in ("mudou_em", "mudou") if velho.get(k)})
            if m:
                conta["mudaram"].append(f"{x['id']}: {', '.join(m[:8])}")
        (raiz / PASTA / f"{x['id']}.json").write_text(json.dumps(novo, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        conta["lidas"].append(x["id"])
    return conta


def para_a_pagina(raiz: Path | str = ".") -> list[dict[str, Any]]:
    """O índice do acervo, sem o texto: a página baixa o texto de uma lei só quando ela é aberta (dados/leis/<id>.json)."""
    saida = []
    for x in catalogo(raiz):
        t = ler(raiz, x["id"])
        arts = list(dict.fromkeys(b[0] for b in t.get("blocos") or [] if b[0]))
        saida.append({**x, **{k: t[k] for k in ("lida_em", "mudou_em", "mudou") if t.get(k)}, "tem_texto": bool(t.get("blocos")), "artigos": len(arts)})
    return saida


def textos(raiz: Path | str = ".") -> dict[str, dict[str, Any]]:
    return {x["id"]: t for x in catalogo(raiz) if (t := ler(raiz, x["id"])).get("blocos")}


def principal(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="O texto oficial das leis que o Farol usa")
    p.add_argument("--raiz", default=".")
    p.add_argument("--minutos", type=float, default=40)
    p.add_argument("--so", default="", help="só estas leis, separadas por vírgula")
    a = p.parse_args(argv)
    from .preparo import abridor
    c = coletar(Path(a.raiz), abridor(), datetime.now(timezone(timedelta(hours=-3))), a.minutos, {s for s in a.so.split(",") if s} or None)
    print(json.dumps(c, ensure_ascii=False, indent=1))
    for f in c["falhas"]:
        print(f"::warning::{f}")
    for m in c["mudaram"]:
        print(f"::notice::a redação mudou: {m}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
