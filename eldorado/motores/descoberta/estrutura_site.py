"""Forma 3: a estrutura do site: o mapa do site, os feeds (RSS e Atom), a API do WordPress e os links da página.

O mapa do site é lido por um leitor próprio (e não pelo ultimate-sitemap-parser), porque toda busca passa pela escada
de acesso; o feedparser continua, porque recebe os bytes já obtidos pela escada.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlsplit

import feedparser

from .pistas import Buscar, Pista

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


_BLOCO_INDICE = re.compile(r"<(?:\w+:)?sitemap\b[^>]*>(.*?)</(?:\w+:)?sitemap>", re.S | re.I)
_LOC_URL = re.compile(r"<(?:\w+:)?url\b[^>]*>(.*?)</(?:\w+:)?url>", re.S | re.I)
_LOC = re.compile(r"<(?:\w+:)?loc>\s*(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?\s*</(?:\w+:)?loc>", re.S | re.I)
_LASTMOD = re.compile(r"<(?:\w+:)?lastmod>\s*(.*?)\s*</(?:\w+:)?lastmod>", re.S | re.I)


_LOC_PAGINA = re.compile(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", re.I)   # 17/11/2026 (C-27): o <loc> da página, sem prefixo

def ler_mapa(conteudo: bytes | str) -> tuple[str | None, list[tuple[str, str | None]]]:
    """10/11/2026 (parecer da Sala, passo 5): a leitura TOLERANTE do mapa do site — ("indice" | "urlset" | None, [(loc, lastmod)]).
    Antes, o analisador XML estrito quebrava com espaço ou BOM antes da declaração, prefixo sem namespace (image:, news:)
    ou resposta em HTML, e a fonte «Mapa do site» virava ERRO (16 fontes, 15 motores acesos na Sala). Agora: o .gz é
    aberto; o BOM e os espaços saem; a página sem <urlset> nem <sitemapindex> é «site sem mapa» (None, sem erro); o XML
    defeituoso é lido pelos <loc> (o mesmo recurso do índice das subpáginas)."""
    import gzip
    if isinstance(conteudo, str):
        conteudo = conteudo.encode("utf-8", "replace")
    b = conteudo or b""
    if b[:2] == b"\x1f\x8b":
        try:
            b = gzip.decompress(b)
        except OSError:
            return None, []
    t = b.decode("utf-8", "replace").lstrip("\ufeff \t\r\n")
    baixo = t[:20000].lower()
    tipo = "indice" if "<sitemapindex" in baixo else "urlset" if "<urlset" in baixo else None
    if tipo is None:
        return None, []
    try:
        raiz = ET.fromstring(t.encode("utf-8"))
        nome = lambda el: el.tag.rsplit("}", 1)[-1]   # noqa: E731 — o nome sem o namespace
        if tipo == "indice":
            itens = [((s_.find("./{*}loc").text if s_.find("./{*}loc") is not None else "") or "",
                      (s_.find("./{*}lastmod").text if s_.find("./{*}lastmod") is not None else None))
                     for s_ in raiz if nome(s_) == "sitemap"]
        else:
            itens = []
            for u in raiz:
                if nome(u) != "url":
                    continue
                loc, mod = u.find("./{*}loc"), u.find("./{*}lastmod")
                itens.append(((loc.text if loc is not None else "") or "", (mod.text if mod is not None else None)))
    except ET.ParseError:
        if tipo == "indice":
            itens = []
            for m in _BLOCO_INDICE.finditer(t):
                loc, mod = _LOC.search(m.group(1)), _LASTMOD.search(m.group(1))
                if loc:
                    itens.append((loc.group(1), mod.group(1) if mod else None))
        else:
            itens = []
            for bloco in _LOC_URL.finditer(t):
                loc, mod = _LOC.search(bloco.group(1)), _LASTMOD.search(bloco.group(1))
                if loc:
                    itens.append((loc.group(1), mod.group(1) if mod else None))
            # 17/11/2026 (C-27): o endereço cujo bloco tem a marca mal fechada também é aproveitado (sem a data, que não se
            # lê com segurança) — antes ele se perdia («mismatched tag» em captadores.org.br)
            vistos = {i[0] for i in itens}
            itens += [(m.group(1), None) for m in _LOC_PAGINA.finditer(t) if m.group(1) not in vistos]   # só a página (não <image:loc>)
    return tipo, [(html.unescape(loc.strip()), (mod or "").strip() or None) for loc, mod in itens if loc and loc.strip()]


# 11/11/2026 (reanálise da Sala): o TETO da leitura do mapa do site. A leitura tolerante de 10/11 passou a abrir mapas que
# antes quebravam na primeira linha — e o índice de www.in.gov.br tem 370 mapas internos, cada um buscado pela escada de
# acesso: o motor do DOU ficou preso além do orçamento da coleta em todas as passagens (nenhuma leitura concluída desde a
# implantação), o nó «acionar» foi de 12 s para 28 min e a passagem de 6 para 32 min. Agora cada leitura abre no máximo
# MAPAS_INTERNOS mapas internos (os de modificação mais recente primeiro), dentro de ORCAMENTO_MAPA_S segundos, e para
# depois de duas falhas seguidas. O que ficou de fora é lido nas leituras seguintes (os mais recentes vêm sempre primeiro).
MAPAS_INTERNOS = 8
ORCAMENTO_MAPA_S = 60.0
FALHAS_SEGUIDAS = 2


# 02/01/2027 (parecer dos motores, item 3): os mapas internos que só repetem as páginas por assunto ou autor ficam para o fim
SEM_PAGINA = re.compile(r"(?i)(?:category|post_tag|tag|author|users|taxonomies|taxonomy|product_cat|format)[^/]*\.xml")
_DATA_ISO = re.compile(r"\d{4}-\d{2}")
# o nome de mapa que lembra edital tem sempre a sua vez; a família parada há mais de PARADA_DIAS que o resto do índice, não
_NOME_DE_EDITAL = re.compile(r"(?i)edita[il]|chama(?:da|mento)|convocat|sele[cç]|oportunidad|premio|concurso|grant|call|fund|bando|appel")
PARADA_DIAS = 90


def _numeros(url: str) -> tuple[int, ...]:
    """Os números do nome do mapa («…posts-post-4.xml» → (4,); «sitemap-2026-12.xml» → (2026, 12)), sem os do domínio."""
    return tuple(int(n) for n in re.findall(r"\d{1,9}", url.split("://", 1)[-1].rstrip("/").rsplit("/", 1)[-1]))


def _data_de_ordem(mod: str | None) -> str:
    return mod if mod and _DATA_ISO.match(mod) else ""


def _dia(mod: str | None) -> int:
    """O dia da data do índice («2026-12», «2026-12-22T10:00»), em número; sem data, o mais velho de todos."""
    a, m, d = [*(int(n) for n in re.findall(r"\d+", _data_de_ordem(mod)[:10])), 1, 1, 1][:3]
    return a * 365 + m * 30 + d


def _familia(url: str) -> str:
    """O nome do mapa sem os números: «post-sitemap7.xml» e «post-sitemap.xml» são da mesma família."""
    return re.sub(r"\d+", "", url)


def _nome_do_filtro(loc: str, prefere: str | None) -> bool:
    """O mapa interno é o da pasta que a fonte procura: «editais-sitemap.xml» e «posts-edital-1.xml» para o filtro «/editais/»."""
    if not prefere:
        return False
    if re.search(prefere, loc, re.I):
        return True
    raiz = lambda p: re.sub(r"(?:is|l|s)$", "", p)   # noqa: E731 — edital e editais, chamada e chamadas
    nome = re.findall(r"[a-zà-ú]+", loc.split("://", 1)[-1].rstrip("/").rsplit("/", 1)[-1].lower())
    pastas = re.findall(r"[a-zà-ú]{4,}", re.sub(r"\(\?<?![^)]*\)|\\\w", " ", prefere).lower())
    return any(n.startswith(raiz(p)) for n in nome for p in pastas)


def _mapas_do_mais_novo(itens: list[tuple[str, str | None]], prefere: str | None = None) -> list[tuple[str, str | None]]:
    """02/01/2027: os mapas internos na ordem da novidade. Com datas diferentes no índice, a data; sem elas (ou com a mesma em todos),
    o de número maior, porque os sites numeram do mais velho para o mais novo. O mais novo de cada família (publicações, páginas,
    editais) abre antes do segundo de qualquer uma: vinte mapas de notícias não tiram o lugar do mapa dos editais.
    Com datas, os dois mais novos do índice abrem antes do rodízio: na virada do mês, o mapa do mês que acabou ainda é o que importa. E a
    família parada há anos («galeria», «equipe») não passa na frente das notícias novas: fica no lugar que a data dela dá.
    prefere: o mapa com o nome da pasta que a fonte procura abre primeiro de todos."""
    com_datas = len({_data_de_ordem(m) for _l, m in itens}) > 1
    vez: dict[str, int] = {}
    ordem: list[tuple[bool, bool, int, str, str | None]] = []
    novo = max((_data_de_ordem(m) for _l, m in itens), default="")
    for loc, mod in sorted(itens, key=lambda x: _data_de_ordem(x[1]) if com_datas else _numeros(x[0]), reverse=True):
        familia, secundario = _familia(loc), bool(SEM_PAGINA.search(loc))
        vez[familia] = vez.get(familia, -1) + 1
        parada = com_datas and not vez[familia] and not _NOME_DE_EDITAL.search(loc.rsplit("/", 1)[-1]) and _dia(mod) < _dia(novo) - PARADA_DIAS
        if parada:
            vez[familia] = len(ordem)
        na_frente = com_datas and not secundario and sum(not o[1] for o in ordem) < 2
        ordem.append((secundario or not _nome_do_filtro(loc, prefere), secundario, -1 if na_frente else vez[familia], loc, mod))
    return [(loc, mod) for _p, _s, _v, loc, mod in sorted(ordem, key=lambda x: x[:3])]


def _as_mais_novas(paginas: list[tuple[str, str | None, str, bool, str]], limite: int) -> list[tuple[str, str | None, str, bool, str]]:
    """As `limite` páginas mais novas: pela data, a maior primeiro; depois as sem data, na ordem em que foram lidas; por fim as de
    assunto e autor. A página sem data pode ser a nova: no mapa misturado, um quarto do lugar é delas. Outro quarto se reparte entre as
    famílias de mapas: o edital do mapa pequeno não some atrás de milhares de notícias mais novas."""
    com = sorted((p for p in paginas if p[2] and not p[3]), key=lambda p: p[2], reverse=True)
    sem = [p for p in paginas if not p[2] and not p[3]]
    if len(com) + len(sem) > limite:
        familias = {p[4] for p in com + sem}
        cota, vez, garantidas = limite // (4 * len(familias)), dict.fromkeys(familias, 0), set()
        for p in com + sem:
            vez[p[4]] += 1
            if len(familias) > 1 and vez[p[4]] <= cota:
                garantidas.add(p[0])
        outras_com, outras_sem = ([p for p in lista if p[0] not in garantidas] for lista in (com, sem))
        vagas = limite - len(garantidas)
        outras_com = outras_com[:max(vagas - len(outras_sem), vagas - vagas // 4)]
        entram = garantidas | {p[0] for p in (outras_com + outras_sem)[:vagas]}
        com, sem = ([p for p in lista if p[0] in entram] for lista in (com, sem))
    return (com + sem + [p for p in paginas if p[3]])[:limite]


def mapa_do_site(buscar: Buscar, url: str, limite: int = 2000, profundidade: int = 2, mapas_internos: int = MAPAS_INTERNOS,
                 orcamento_s: float = ORCAMENTO_MAPA_S, relogio=None, prefere: str | None = None) -> list[Pista]:
    """As URLs do mapa do site (e dos mapas internos, até a profundidade), com a data de modificação. O site sem mapa
    devolve a lista vazia (não é erro). A leitura tem teto: no máximo `mapas_internos` mapas internos (os mais recentes
    primeiro), `orcamento_s` segundos e `limite` endereços; o mapa interno que falha não derruba os outros, mas duas
    falhas seguidas encerram a leitura.
    02/01/2027 (parecer dos motores, item 3): o corte no `limite` vem depois de juntar tudo, com as páginas mais novas primeiro; antes
    ele valia na ordem do site, e no site grande só as páginas velhas eram vistas. prefere: o filtro de endereço da fonte; o que
    casa com ele tem o lugar antes das outras páginas, e o mapa interno com o nome da pasta dele abre primeiro."""
    import time as _t
    relogio = relogio or _t.monotonic
    inicio = relogio()
    lidas: dict[str, tuple[str, str | None, str, bool, str]] = {}
    fila: list[tuple[str, int, str | None]] = [(url, 0, None)]
    abertos = falhas = 0
    while fila:
        atual, nivel, do_indice = fila.pop(0)
        if nivel > 0:
            if abertos >= mapas_internos or relogio() - inicio > orcamento_s or falhas >= FALHAS_SEGUIDAS:
                break
            abertos += 1
        try:
            tipo, itens = ler_mapa(buscar(atual).conteudo)
            falhas = 0
        except Exception:  # noqa: BLE001 — o primeiro mapa propaga o erro de acesso (a fonte falha); o interno, não
            if nivel == 0:
                raise
            falhas += 1
            continue
        if tipo == "indice":
            if nivel < profundidade:
                fila = [(loc, nivel + 1, mod or do_indice) for loc, mod in _mapas_do_mais_novo(itens, prefere)[:mapas_internos]] + fila
            continue
        if _numeros(atual):                                  # o mapa numerado escreve a página mais nova no fim
            itens = itens[::-1]
        secundario = nivel > 0 and bool(SEM_PAGINA.search(atual))
        for loc, mod in itens:
            # a página sem data entra na fila pela data que o índice dá ao mapa dela; a pista continua sem data
            antes, ordem = lidas.get(loc), _data_de_ordem(mod) or _data_de_ordem(do_indice)
            if antes is None or (not antes[1] and mod):
                lidas[loc] = (loc, mod, ordem, secundario and (antes is None or antes[3]), _familia(atual))
    paginas = list(lidas.values())
    if prefere:
        rx = re.compile(prefere, re.I)
        escolhidas = _as_mais_novas([p for p in paginas if rx.search(p[0])], limite)
        escolhidas += _as_mais_novas([p for p in paginas if not rx.search(p[0])], limite - len(escolhidas))
    else:
        escolhidas = _as_mais_novas(paginas, limite)
    return [Pista(titulo=loc.rstrip("/").rsplit("/", 1)[-1].replace("-", " "), link=loc, origem="mapa do site", data=mod)
            for loc, mod, _ordem, _sec, _fam in escolhidas]


def feed(buscar: Buscar, url: str) -> list[Pista]:
    f = feedparser.parse(buscar(url).conteudo)
    return [Pista(titulo=e.get("title", "").strip(), link=e.get("link", ""), origem="feed", data=e.get("published") or e.get("updated"),
                  resumo=(e.get("summary") or "")[:500]) for e in f.entries if e.get("link")]


def wordpress(buscar: Buscar, api: str, busca: str | None = None, por_pagina: int = 50) -> list[Pista]:
    """A API do WordPress (/wp-json/wp/v2/posts): título, link e data de cada publicação."""
    from urllib.parse import quote
    url = f"{api}{'&' if '?' in api else '?'}per_page={por_pagina}"
    if busca:
        url += f"&search={quote(busca)}"
    itens = json_tolerante(buscar(url).conteudo)
    if not isinstance(itens, list):        # 17/11/2026 (C-10): o objeto de erro da API ({"code": ...}) não é a lista de publicações
        raise ValueError(f"a API do WordPress respondeu sem a lista de publicações ({str(itens)[:80]})")
    pistas = [Pista(titulo=_texto(i.get("title")), link=i.get("link", ""), origem="API do WordPress", data=i.get("date"),
                    resumo=_texto(i.get("excerpt"))[:500]) for i in itens if isinstance(i, dict) and i.get("link")]
    if itens and not pistas:               # 31/12/2026: a lista cheia de itens sem link é formato novo, e não busca vazia
        raise ValueError("a API do WordPress mudou de formato: publicações sem o endereço")
    return pistas


# 24/12/2026 (R17): a impressão digital da região do conteúdo de cada página, em (endereço, seletor). A biblioteca a escrevia direto no
# Cérebro, sem evento, e uma por domínio (as páginas do gov.br dividiam a mesma); agora o motor a guarda por evento, como a assinatura.
# A semelhança mínima foi medida em 27 páginas guardadas: a região que só trocou de nome fica a 85 a 92; quando ela some, a vizinha mais
# parecida chega a 84,7. Sem a região, vale a página inteira.
REGIOES: dict[tuple[str, str], str] = {}
SEMELHANCA_DA_REGIAO = 85


def _regiao(html: str, url: str, seletor: str) -> str | None:
    """A região do conteúdo: CSS (selectolax), XPath ('xpath:...', lxml) ou, quando o seletor configurado sumiu (o site
    mudou), o seletor adaptável (Scrapling), que reencontra a região pela impressão digital guardada da última vez."""
    if seletor.startswith("xpath:"):
        from lxml import html as lhtml
        nos = lhtml.fromstring(html).xpath(seletor[6:])
        return lhtml.tostring(nos[0], encoding="unicode") if nos else None
    from selectolax.lexbor import LexborHTMLParser
    no = LexborHTMLParser(html).css_first(seletor)
    try:
        from scrapling import Selector
        from scrapling.core.utils import _StorageTools
        if no is None and (url, seletor) in REGIOES:
            achados = Selector(html, url=url).relocate(json.loads(REGIOES[(url, seletor)]), SEMELHANCA_DA_REGIAO, True)
            if achados and achados[0].css("a[href]"):
                return achados[0].html_content              # o site mudou: a região reencontrada
        elif no is not None and no.css_first("a[href]"):
            REGIOES[(url, seletor)] = json.dumps(_StorageTools.element_to_dict(Selector(html, url=url).css(seletor)[0]._root), ensure_ascii=False)
    except Exception:  # noqa: BLE001 — sem o Scrapling, só o CSS
        pass
    return no.html if no is not None else None


def json_tolerante(conteudo: bytes | str):
    """08/11/2026 (Cristalina): o WordPress com aviso do PHP ("<br />…") antes do JSON. Lê a partir do primeiro [ ou {."""
    t = conteudo.decode("utf-8", errors="replace") if isinstance(conteudo, bytes) else conteudo
    try:
        return json.loads(t)
    except ValueError:
        i = min((k for k in (t.find("["), t.find("{")) if k >= 0), default=-1)
        if i <= 0:
            raise
        return json.loads(t[i:])


def links(buscar: Buscar, url: str, mesmo_dominio: bool = True, seletor: str | None = None,
          tambem: list[str] | None = None) -> list[Pista]:
    """Os links da página (com o texto de cada um), pelo leitor de páginas; com seletor, só os da região do conteúdo
    (em portais grandes, como o gov.br, os menus trazem centenas de links que não são da fonte). tambem: os outros
    sites cujos links também são da lista (e os subdomínios deles)."""
    from selectolax.lexbor import LexborHTMLParser
    r = buscar(url)
    html = r.conteudo.decode("utf-8", errors="replace")
    arvore = LexborHTMLParser(html)
    if seletor:
        regiao = _regiao(html, url, seletor) or ""
        da_regiao = LexborHTMLParser(regiao)
        if da_regiao.css_first("a[href]") or texto_visivel(regiao):      # 24/12/2026: a região vazia vale como a que sumiu
            arvore = da_regiao
    dom = urlsplit(url).hostname
    saida: list[Pista] = []
    posicao: dict[str, int] = {}
    sem_texto: set[str] = set()
    for a in arvore.css("a[href]"):
        href = (a.attributes.get("href") or "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        u = urljoin(url, href)
        casa = urlsplit(u).hostname or ""
        if mesmo_dominio and casa != dom and not any(casa == d or casa.endswith("." + d) for d in tambem or []):
            continue
        texto = a.text(strip=True)
        if u in posicao:                    # o mesmo endereço de novo: o link com texto substitui o do ícone, sem texto (Plone)
            if texto and u in sem_texto:
                # 24/12/2026: a situação, o fim e a data do cartão ficam (o link do logotipo vem antes e guardava o que se leu)
                velha = saida[posicao[u]]
                nome = velha.titulo if TEXTO_GENERICO.search(texto) else texto      # o botão não apaga o título que o cartão já deu
                saida[posicao[u]] = Pista(titulo=nome, link=u, origem="links da página", data=velha.data, extra=velha.extra)
                sem_texto.discard(u)
            continue
        posicao[u] = len(saida)
        if not texto:
            sem_texto.add(u)
        titulo, extra = texto or u.rstrip("/").rsplit("/", 1)[-1], {}
        if not texto or TEXTO_GENERICO.search(texto):           # 08/11/2026 (passada no Chrome): "abrir/salvar", "Saiba mais"
            titulo = titulo_do_bloco(a) or titulo
            # 25/12/2026 (R22): o cartão de formato desconhecido dava a cada edital o nome do botão. Vale o do endereço, até se ler a página dele
            if re.fullmatch(r"(?i)\W*p[aá]gina do edital\W*", titulo):
                from .subpaginas import titulo_do_endereco
                if len(re.findall(r"[^\W\d]{3,}", nome := titulo_do_endereco(u))) > 1:
                    titulo, extra["titulo_do_endereco"] = nome, True
        situ = situacao_do_bloco(a)
        if situ:
            extra["situacao"] = situ
        fim = fim_do_bloco(a, u)
        if fim:
            extra["fim"] = fim
        saida.append(Pista(titulo=titulo, link=u, origem="links da página", data=data_do_bloco(a), extra=extra))
    return saida


# 08/11/2026 (passada completa no Chrome, Claude × motores): o que uma pessoa lê no item da lista e o motor não lia.
TEXTO_GENERICO = re.compile(r"(?i)^\s*(abrir|abrir/salvar|baixar|download|saiba mais|leia mais|acesse|acessar|clique aqui|"
                            r"veja mais|ver mais|mais informa[cç][oõ]es|confira|inscreva-se|visualizar|ver edital|p[aá]gina do edital)\W*$")
_ABERTA = re.compile(r"(?i)inscri[cç][oõ]es abertas|inscri[cç][oõ]es prorrogadas|recebendo propostas|\bem aberto\b|\baberto\b|em andamento")
_ENCERRADA = re.compile(r"(?i)\bencerrad[oa]s?\b|inscri[cç][oõ]es encerradas|resultado final|homologa[cç][aã]o|"
                        r"habilita[cç][aã]o para pagamento|avalia[cç][aã]o de m[eé]rito|\bconclu[ií]d[oa]\b")


def _item_da_lista(a):
    """O item da lista onde o link está (li, tr, article, dd, dt, p ou um cartão), subindo até 5 níveis."""
    no = a
    for _ in range(5):
        no = no.parent
        if no is None or no.tag in ("ul", "ol", "table", "tbody", "body", "main", "section", "nav"):
            return None
        classe = (no.attributes.get("class") or "") if hasattr(no, "attributes") else ""
        if no.tag in ("li", "tr", "article", "dd", "dt", "p") or re.search(r"(?i)card|item|post|entry|edital", classe or ""):
            return no
    return None


def titulo_do_bloco(a) -> str | None:
    """O título que a pessoa lê quando o link tem texto genérico: o cabeçalho do cartão (h1–h4/strong) ou, numa linha de
    tabela, as células juntas (ex.: MPT "GOIÂNIA 27/10/2026 094312.2026 … abrir/salvar")."""
    no = _item_da_lista(a)
    if no is None:
        return None
    for sel in ("h1", "h2", "h3", "h4", "h5", "strong", "b"):
        h = no.css_first(sel)
        if h is not None and len(h.text(strip=True)) >= 8:
            return h.text(separator=" ", strip=True)[:160]
    texto = re.sub(r"\s+", " ", no.text(separator=" ")).strip()
    texto = TEXTO_GENERICO.sub("", texto).replace("abrir/salvar", "").strip(" |-")
    return texto[:160] if len(texto) >= 8 else None


def situacao_do_bloco(a) -> str | None:
    """O rótulo de situação ao lado do link ("Inscrições abertas", "Encerrado", "Habilitação para Pagamento") — na página
    da PNAB Goiás, da Funarte e do Prosas é ele, e não a data, que diz se o edital está aberto."""
    no = _item_da_lista(a)
    if no is None:
        return None
    texto = no.text(separator=" ")[:600]
    if _ENCERRADA.search(texto):
        return "encerrada"
    if _ABERTA.search(texto):
        return "aberta"
    return None


_MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
_DATA = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b|\b(\d{1,2})º? de (" + "|".join(_MESES) + r") de (20\d\d)\b", re.I)


def _iso(m) -> str | None:
    from datetime import date
    try:
        if m.group(1):
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        return date(int(m.group(6)), _MESES.index(m.group(5).lower()) + 1, int(m.group(4))).isoformat()
    except ValueError:
        return None


def data_do_bloco(a) -> str | None:
    """08/11/2026 (estudo Claude × motores): a data que uma pessoa vê ao lado do link — no próprio item da lista (li, tr,
    article, dt/dd, p), quando ele traz UMA data só. Sem ela, a pista vinha sem data e a idade não se aplicava na entrada."""
    no = a
    for _ in range(4):
        no = no.parent
        if no is None or no.tag in ("ul", "ol", "table", "tbody", "body", "main", "section"):
            return None
        if no.tag in ("li", "tr", "article", "dd", "dt", "p"):
            texto = no.text(separator=" ")[:600]
            datas = {m.group(0) for m in _DATA.finditer(texto)}
            if len(datas) > 1 and re.search(r"(?i)\bfim\b|at[eé]|encerra|prazo|inscri[cç]", texto):
                # 08/11/2026: linha com início e fim (Valparaíso "06/11/2026 … 11/11/2026"): a data que vale é o prazo
                todas = sorted(_iso(m) for m in _DATA.finditer(texto) if _iso(m))
                return todas[-1] if todas else None
            if len(datas) != 1:
                return None
            m = _DATA.search(next(iter(datas)))
            try:
                from datetime import date
                if m.group(1):
                    return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
                return date(int(m.group(6)), _MESES.index(m.group(5).lower()) + 1, int(m.group(4))).isoformat()
            except ValueError:
                return None
    return None


_FIM_DO_CARTAO = re.compile(r"(?i)inscri[cç][oõ]es\s+(?:abertas|prorrogadas)\s+at[eé]\s*:?\s*(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b")


def fim_do_bloco(a, endereco: str) -> str | None:
    """24/12/2026 (Prosas, R70): o fim da inscrição escrito no cartão do edital («Inscrições abertas até 28/12/26»). A lista pública
    do Prosas mostrava 95 editais abertos e nenhum virava livro: o prazo está no cartão, com o ano de dois algarismos, e só se
    procurava na página do edital. Sobe pelo cartão enquanto ele for de um edital só (os links dele apontam ao mesmo endereço)."""
    from datetime import date
    alvo, no = endereco.split("#")[0], a
    for _ in range(8):
        no = no.parent
        if no is None or no.tag in ("body", "main", "ul", "ol", "table", "tbody"):
            return None
        if any(urljoin(endereco, h.attributes.get("href") or "").split("#")[0] != alvo for h in no.css("a[href]")):
            return None
        m = _FIM_DO_CARTAO.search(re.sub(r"\s+", " ", no.text(separator=" ")))
        if m:
            ano = int(m.group(3))
            try:
                return date(ano + 2000 if ano < 100 else ano, int(m.group(2)), int(m.group(1))).isoformat()
            except ValueError:
                return None
    return None


def texto_visivel(conteudo: bytes | str) -> str:
    from selectolax.lexbor import LexborHTMLParser
    arvore = LexborHTMLParser(conteudo.decode("utf-8", errors="replace") if isinstance(conteudo, bytes) else conteudo)
    for no in arvore.css("script, style, noscript"):
        no.decompose()
    return re.sub(r"\s+", " ", arvore.body.text(separator=" ") if arvore.body else "").strip()


_TITULO_DE_EDITAL = re.compile(r"(?i)abre (?:as )?inscri|inscri[cç][oõ]es abertas|\bedital\b|chamamento|chamada p[uú]blica|"
                    r"sele[cç][aã]o de (?:projetos|osc|organiza)")


def blocos_sem_link(conteudo: bytes | str, url: str, maximo: int = 30) -> list[Pista]:
    """24/12/2026 (Mapa das OSC, R70): o edital publicado num bloco que abre na própria página, sem link nenhum. O título (20 a 250
    letras, com cara de edital) seguido, no mesmo bloco, do texto que fala de inscrição: a pista é a própria página, com o texto
    do bloco como documento."""
    import unicodedata

    from selectolax.lexbor import LexborHTMLParser
    arvore = LexborHTMLParser(conteudo.decode("utf-8", errors="replace") if isinstance(conteudo, bytes) else conteudo)
    for no in arvore.css("script, style, noscript, nav, header, footer"):
        no.decompose()
    saida: list[Pista] = []
    vistos: set[str] = set()
    for no in arvore.css("button, summary, h2, h3, h4, h5, div, span"):
        titulo = re.sub(r"\s+", " ", no.text(separator=" ")).strip()
        if not 20 <= len(titulo) <= 250 or titulo in vistos or not _TITULO_DE_EDITAL.search(titulo) or no.css_first("a[href]") is not None:
            continue
        bloco, corpo = no, ""
        for _ in range(4):                       # o bloco: o primeiro ancestral com bem mais texto do que o título
            bloco = bloco.parent
            if bloco is None or bloco.tag in ("body", "main", "html"):
                break
            corpo = re.sub(r"[ \t]+", " ", bloco.text(separator="\n")).strip()
            if len(corpo) > len(titulo) + 200:
                break
        if not len(titulo) + 200 < len(corpo) < 20000 or not re.search(r"(?i)inscri", corpo) or not corpo.startswith(titulo[:15]):
            continue
        vistos.add(titulo)
        apelido = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode().lower()).strip("-")[:80]
        saida.append(Pista(titulo=titulo, link=f"{url}#{apelido}", origem="bloco da página", extra={"documento_texto": corpo}))
        if len(saida) >= maximo:
            break
    return saida


def _texto(v) -> str:
    """O texto sem as marcações e com os códigos de HTML decodificados (&#8211; → –)."""
    import html
    import re
    t = (v.get("rendered") or "") if isinstance(v, dict) else str(v or "")
    return html.unescape(re.sub(r"<[^>]+>", "", t)).strip()



def mapa_completo(buscar: Buscar, raiz: str, limite: int = 5000) -> list[Pista]:
    """Os mapas de site completos pelo leitor do plano (ultimate-sitemap-parser: robots, índices, compactados, notícias,
    texto), buscando PELA ESCADA (intervalo, degraus e bloqueios do sistema); sem a biblioteca, ImportError."""
    from usp.tree import sitemap_tree_for_homepage
    from usp.web_client.abstract_client import AbstractWebClient, AbstractWebClientSuccessResponse, WebClientErrorResponse

    class Resposta(AbstractWebClientSuccessResponse):
        def __init__(self, url, conteudo):
            self._url, self._conteudo = url, conteudo

        def status_code(self):
            return 200

        def status_message(self):
            return "OK"

        def header(self, nome):
            return None

        def raw_data(self):
            return self._conteudo

        def url(self):
            return self._url

    class PelaEscada(AbstractWebClient):
        def set_max_response_data_length(self, n):
            pass

        def get(self, url):
            try:
                return Resposta(url, buscar(url).conteudo)
            except Exception as e:  # noqa: BLE001 — o leitor de mapas trata o erro como mapa ausente
                return WebClientErrorResponse(message=str(e)[:200], retryable=False)
    arvore = sitemap_tree_for_homepage(raiz, web_client=PelaEscada())
    saida: list[Pista] = []
    for p in arvore.all_pages():
        saida.append(Pista(titulo=p.url.rstrip("/").rsplit("/", 1)[-1], link=p.url, data=p.last_modified.date().isoformat() if p.last_modified else None,
                           origem="mapa do site (ultimate-sitemap-parser)"))
        if len(saida) >= limite:
            break
    return saida


def tecnologia(buscar: Buscar, url: str) -> list[str]:
    """A tecnologia do site (webtech): WordPress, Joomla, Plone... indica a rota na criação do motor (a API do WordPress,
    o Plone com #content-core, o Joomla com tabela por POST)."""
    from webtech import WebTech
    r = buscar(url)
    troca = {"request": {"method": "GET", "url": url, "headers": {}},
             "response": {"status": 200, "headers": dict(getattr(r, "cabecalhos", {}) or {"Content-Type": r.tipo or "text/html"}),
                          "body": r.conteudo.decode("utf-8", errors="replace")}}
    rel = WebTech(options={"json": True}).start_from_exchange(troca)
    techs = rel.get("tech", []) if isinstance(rel, dict) else []
    return sorted({t.get("name") for t in techs if t.get("name")})
