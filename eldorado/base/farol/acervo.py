"""O acervo de leis do Farol (titular, 31/12/2026, R121): o texto de cada norma que o Farol usa, como a fonte oficial publica.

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
import unicodedata
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

CATALOGO, PASTA = Path("config/farol_gestao/leis.json"), Path("verificacao/farol_leis")
RELER = 6                                                           # dias: a rotina é semanal
_BLOCO = {"p", "div", "br", "tr", "li", "ul", "ol", "table", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "center", "hr", "section", "article", "td", "th",
          "pre"}
_FORA = {"script", "style", "head", "noscript", "svg", "nav", "button", "select"}      # «form» não: a página da Prefeitura abre e não fecha
_RISCO = {"strike", "s", "del"}
_VAZIAS = {"br", "hr", "img", "input", "meta", "link", "col", "base", "area", "wbr"}
_ART = re.compile(r"^[\"“”'‘’«\s]*Art(?:igo)?s?\s*\.?\s*(\d{1,3}(?:\.\d{3})*|\d+)\s*(?:[º°ªo]\b\.?|[º°ª])?(?:\s?[-–]([A-Z]{1,2})\b(?![a-zà-ú]))?", re.I)
_UNICO = re.compile(r"^[\"“”'\s]*Artigo\s+[úu]nico", re.I)
# as letras juntas que alguns arquivos da Câmara trocam
_TROCA = str.maketrans({"\ue060": "fi", "Ɵ": "ti", "ơ": "tí", "Ʃ": "tt", "ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi"})
_COMECO = re.compile(r"^(?:Art(?:igo)?\.?\s*\d|§+\s*\d|Par[áa]grafo [úu]nico|[IVXLCDM]{1,8}\s*[-–—]\s|[a-z]{1,2}\)\s|"
                     r"\d{1,2}(?:\.\d+)*\s*[-.)]\s|CAP[ÍI]TULO\b|T[ÍI]TULO\b|Se[çc][ãa]o\b|SE[ÇC][ÃA]O\b|ANEXO\b|LIVRO\b)")


_TITULO = re.compile(r"^\W*(?:LEI|DECRETO|INSTRU[ÇC][ÃA]O|PORTARIA|RESOLU[ÇC][ÃA]O|CONSTITUI[ÇC][ÃA]O|EMENDA|"
                     r"SOLU[ÇC][ÃA]O|MEDIDA|ATO|CIRCULAR|C[ÓO]DIGO|REGIMENTO)\b[^a-zà-ú]{0,60}(?:\d|[A-ZÀ-Ú]{4})|"
                     r"^(?:Instrução Normativa|Solução de Consulta|Portaria|Resolução|Ato Declaratório)\b.{0,40}\bn[º°o]\s*\d")
_RODAPE = re.compile(r"^(?:Este (?:conte[úu]do|texto) n[ãa]o substitui|Voltar ao topo|REPORTAR ERRO|A visualiza[çc][ãa]o deste sistema|date_range$)", re.I)
_VIGIA = re.compile(r"vig[êe]ncia(?: de)?:?\s*\d\d\.\d\d\.\d\d(?:\d\d)?\s*a\s*(\d\d\.\d\d\.\d\d(?:\d\d)?)", re.I)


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
        t = re.sub(r"[\s\ufeff]+", " ", "".join(x for x, _ in self._t)).strip()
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


# os botões do site entre o título e o artigo 1º: compartilhar, imprimir, versão certificada
_BOTAO = re.compile(r"^(?:https?://\S+|Voltar|Compartilhe ?:|WhatsApp|Facebook|Twitter|Linkedin|Imagem não disponível|Ícone .{5,30}|Texto para impressão|"
                    r"Redações Anteriores|import_export|date_range|DIÁRIO OFICIAL DA UNIÃO)$", re.I)


def enxugar(blocos: list[tuple[str, bool]], desde: str | None = None) -> list[tuple[str, bool]]:
    """Sai a moldura do site: o menu antes do título da norma e o rodapé depois dela. Com «desde», o que a página traz antes desse trecho."""
    if desde:
        i = next((i for i, (t, _) in enumerate(blocos) if t.startswith(desde)), 0)
        return blocos[i:]
    um = next((i for i, (t, _) in enumerate(blocos) if artigo(t)), len(blocos))
    titulos = [i for i, (t, _) in enumerate(blocos[:um]) if _TITULO.match(t)]
    fim = next((i for i, (t, _) in enumerate(blocos) if i > max(um, len(blocos) - 60, len(blocos) * .5) and _RODAPE.match(t)), len(blocos))
    return [x for x in blocos[titulos[0] if titulos else 0:fim] if not _BOTAO.match(x[0])]


def _passou(data: str, hoje: str) -> bool:
    d, m, a = data.split(".")
    ano = int(a) if len(a) == 4 else 2000 + int(a) if int(a) < 60 else 1900 + int(a)
    return f"{ano}-{m}-{d}" < hoje


def antigas(blocos: list[tuple[str, bool]], hoje: str) -> list[tuple[str, bool]]:
    """A redação antiga que a fonte não risca, mas declara: «Redação Anterior» (Goiânia) e «vigência de 01.01.01 a 02.08.13» (Goiás)."""
    saida = list(blocos)
    for i, (t, r) in enumerate(blocos):
        if r:
            continue
        if re.match(r"\W*Reda[çc][ãa]o Anterior", t, re.I):
            saida[i] = (t, True)
        m = _VIGIA.search(t)
        if m and _passou(m[1], hoje):
            saida[i] = (t, True)
            if re.match(r"\W*Nota\b", t, re.I) and i:                 # a nota fala do parágrafo de cima
                saida[i - 1] = (saida[i - 1][0], True)
    return saida


def montar(blocos: list[tuple[str, bool]], recorte: list[str] | None = None, desde: str | None = None) -> list[list[Any]]:
    """[artigo, texto] ou [artigo, texto, 1], quando a redação é antiga. Com recorte, só os artigos pedidos («44», «46-61»)."""
    blocos = antigas(enxugar(blocos, desde), time.strftime("%Y-%m-%d"))
    atual, saida, citada = "", [], False
    maior = 0
    for t, r in blocos:
        a = artigo(t)
        # a lei que altera outra traz os artigos dela entre aspas: continuam no artigo da lei que os altera
        if a and re.match(r"^[\s]*[\"“”]", t):
            citada, a = True, None
        elif a and citada and a.split("-")[0].isdigit() and not (maior < int(a.split("-")[0]) <= maior + 3 or "-" in a and int(a.split("-")[0]) == maior):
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


def _tudo(raiz: Path | str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """As leis do acervo e as que ainda esperam o texto (R131): a norma de «a_ler» entra na lista quando a leitura semanal traz o texto dela."""
    d = json.loads((Path(raiz) / CATALOGO).read_text(encoding="utf-8"))
    espera = d.get("a_ler") or []
    lidas = {x["id"] for x in espera if ler(raiz, x["id"]).get("blocos")}
    return d["itens"] + [x for x in espera if x["id"] in lidas], [x for x in espera if x["id"] not in lidas]


def catalogo(raiz: Path | str = ".") -> list[dict[str, Any]]:
    return _tudo(raiz)[0]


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
    fila = [x for lista in _tudo(raiz) for x in lista if x.get("url") and (not so or x["id"] in so)]
    for x in sorted(fila, key=lambda y: ler(raiz, y["id"]).get("lida_em", "")):
        velho = ler(raiz, x["id"])
        if time.monotonic() > fim:
            break
        if not so and velho.get("url") == x["url"] and velho.get("lida_em", "") > (agora - timedelta(days=RELER)).date().isoformat():
            continue
        try:
            blocos = montar(ler_pagina(buscar(x["url"]), x["url"]), x.get("recorte"), x.get("desde"))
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


def para_a_pagina(raiz: Path | str = ".") -> dict[str, Any]:
    """O índice do acervo, sem o texto: a página baixa o texto de uma lei só quando ela é aberta (dados/leis/<id>.json)."""
    d = json.loads((Path(raiz) / CATALOGO).read_text(encoding="utf-8"))
    itens, (lidas, espera) = [], _tudo(raiz)
    for x in lidas:
        t = ler(raiz, x["id"])
        arts = dict.fromkeys(b[0] for b in t.get("blocos") or [] if b[0])
        itens.append({**{k: v for k, v in x.items() if k not in ("recorte", "desde", "refs")}, "parte": bool(x.get("recorte")),
                      **{k: t[k] for k in ("lida_em", "mudou_em", "mudou") if t.get(k)}, "tem_texto": bool(t.get("blocos")), "artigos": len(arts)})
    return {"temas": d["temas"], "itens": itens, "a_ler": [{k: x[k] for k in ("norma", "nome", "para_que", "url", "onde") if x.get(k)} for x in espera]}


_TIPO = (r"Lei Complementar|Decreto-Lei|Lei|Decreto|Instru[çc][ãa]o Normativa(?: [A-Z][\w/-]*)?|Resolu[çc][ãa]o(?: Normativa| Conjunta)?(?: [A-Z][\w/-]*)*|"
         r"Portaria(?: Conjunta)?(?: [A-Z][\w/-]*)*|Medida Provis[óo]ria|Emenda Constitucional|Solu[çc][ãa]o de Consulta(?: [A-Z][\w/-]*)?")
_ESFERA = r"(?: (?:federal|estadual|municipal|distrital))"
_CITA = re.compile(rf"\b({_TIPO})({_ESFERA}?)((?: [A-Z][\w/-]*)?) (?:n[ºo°]\.? ?)?(\d{{1,3}}(?:\.\d{{3}})*(?:-\d+)?|\d+)(?:/(\d{{4}}))?")
_ARTIGO = r"(?:artigos?|arts?\.)\s*(\d+(?:\.\d{3})?)\s*[º°o]?(?:-([A-Z]{1,2})\b)?"
_DEPOIS, _ANTES = re.compile(rf"^(?:\)|,|\s)*{_ARTIGO}", re.I), re.compile(rf"{_ARTIGO}[^;]{{0,60}}?\bd[ao]\s*$", re.I)


def _chave(tipo: str, numero: str) -> tuple[str, str]:
    t = unicodedata.normalize("NFD", tipo.lower()).encode("ascii", "ignore").decode()
    return ("lei complementar" if t.startswith("lei c") else "decreto-lei" if t.startswith("decreto-l") else t.split()[0]), numero.replace(".", "")


class Ligador:
    """Acha no texto de uma base legal («Lei 13.019/2014, artigo 33, V») a lei do acervo e o artigo, para a tela abrir o texto no lugar certo."""

    def __init__(self, raiz: Path | str = ".") -> None:
        self.por: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self.nomes: list[tuple[str, str]] = []
        self.artigos: dict[str, set[str]] = {}
        for x in catalogo(raiz):
            self.artigos[x["id"]] = {b[0] for b in ler(raiz, x["id"]).get("blocos") or [] if b[0]}
            for nome in dict.fromkeys([x["norma"], *(x.get("refs") or [])]):
                m = _CITA.search(nome)
                if m:
                    lista = self.por.setdefault(_chave(m[1], m[4]), [])
                    if not any(y["id"] == x["id"] for y in lista):
                        lista.append({"id": x["id"], "ano": m[5] or "", "esfera": x["esfera"], "orgao": m[1] + m[3]})
                else:
                    self.nomes.append((nome, x["id"]))
        self.nomes.sort(key=lambda n: -len(n[0]))

    def _qual(self, m: re.Match[str]) -> str | None:
        serve = [y for y in self.por.get(_chave(m[1], m[4]), []) if not m[5] or not y["ano"] or y["ano"] == m[5]]
        esfera = m[2].strip()
        if esfera:
            serve = [y for y in serve if y["esfera"] == esfera]
        elif not m[5]:                                               # sem o ano e sem a esfera, número curto não prova qual é
            serve = [y for y in serve if len(m[4].replace(".", "")) >= 4 or y["orgao"] == m[1] + m[3]]
        return serve[0]["id"] if len(serve) == 1 else None

    def achar(self, texto: str) -> list[list[Any]]:
        """[início, fim, lei, artigo] de cada norma citada que está no acervo."""
        achados = [(m.start(), m.end(), i) for m in _CITA.finditer(texto) if (i := self._qual(m))]
        for nome, lei in self.nomes:
            for m in re.finditer(re.escape(nome), texto):
                if not any(a < m.end() and m.start() < b for a, b, _ in achados):
                    achados.append((m.start(), m.end(), lei))
        saida = []
        for a, b, lei in sorted(achados):
            d, antes = _DEPOIS.match(texto[b:b + 40]), None
            if d:
                art, fim, ini = d, b + d.end(), a
            else:
                antes = _ANTES.search(texto[max(0, a - 90):a])
                art, fim, ini = antes, b, a
            n = f"{art[1].replace('.', '')}{'-' + art[2].upper() if art[2] else ''}" if art else ""
            saida.append([ini, fim, lei, n if n in self.artigos.get(lei, set()) else ""])
        return saida


def ligas(dados: Any, raiz: Path | str = ".") -> dict[str, list[list[Any]]]:
    """Cada base legal escrita nos arquivos do Farol («base» e «norma») com a lei do acervo que ela cita."""
    lig, saida = Ligador(raiz), {}

    def anda(o: Any) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("base", "norma", "norma_principal") and isinstance(v, str):
                    if v not in saida and (x := lig.achar(v)):
                        saida[v] = x
                else:
                    anda(v)
        elif isinstance(o, list):
            for v in o:
                anda(v)
    anda(dados)
    return saida


def publicar(raiz: Path | str, pasta: Path) -> int:
    """O texto de cada lei, num arquivo por lei, para a página baixar só a que for aberta."""
    pasta.mkdir(parents=True, exist_ok=True)
    n = 0
    for x in catalogo(raiz):
        if (t := ler(raiz, x["id"])).get("blocos"):
            texto = json.dumps({"id": x["id"], "blocos": t["blocos"]}, ensure_ascii=False, separators=(",", ":"))
            (pasta / f"{x['id']}.json").write_text(texto, encoding="utf-8")
            n += 1
    return n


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
