"""A origem da oportunidade, decidida POR LIVRO, com evidência (titular, 23/10/2026).

Nenhum motor é, por regra, a fonte original: diários oficiais, portais e sites de divulgação divulgam; um portal (como o
Prosas) tanto replica oportunidades de outros quanto tem as suas. O livro, em geral, tem o link onde foi encontrado (a
divulgação) e outro com a oportunidade original (nos diários, quase sempre a secretaria do município).

Um link é CONFIRMADO como a oportunidade original quando há evidência no próprio livro:
  - o domínio é o do órgão ou do financiador do livro (pelo nome, pelos financiadores conhecidos, ou, num órgão
    municipal, pelo domínio do município: "Secretaria Municipal de Saúde de Buriti de Goiás" ↔ buritidegoias.go.gov.br);
  - a análise externa (o Claude no Chrome) ou a titular o confirmou;
  - o Interceptador o comprovou (o documento com o edital no domínio do órgão).
Fora disso, o link é CANDIDATO: a primeira busca é cega, e a rede neural vincula e aprofunda depois. A lista de
republicadores é só um indício (pesa contra, mas não decide).
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parents[3]
CONFIRMADO, CANDIDATO, AUSENTE = "confirmado", "candidato", "ausente"
SIGLAS_GOVBR = {"saude": "saúde", "esporte": "esporte", "cultura": "cultura", "mdh": "direitos humanos", "mds": "desenvolvimento social",
                "mec": "educação", "mma": "meio ambiente", "cnpq": "cnpq", "funarte": "funarte", "conanda": "conanda", "mulheres": "mulheres",
                "turismo": "turismo", "mcti": "ciência"}


# palavras de tipo de órgão e de SETOR não são o nome de um órgão: "cultura" no domínio não liga um edital a qualquer
# Secretaria de Cultura (o defeito da primeira classificação, 23/10/2026)
GENERICAS = {"secretaria", "municipal", "estadual", "estado", "fundacao", "instituto", "ministerio", "nacional", "prefeitura", "goias", "brasil",
             "publico", "publica", "governo", "cultura", "cultural", "culturais", "social", "sociais", "saude", "esporte", "esportes", "lazer",
             "educacao", "assistencia", "desenvolvimento", "ambiente", "turismo", "direitos", "humanos", "ciencia", "tecnologia", "inovacao",
             "artes", "fomento", "apoio", "projetos", "juventude", "mulher", "mulheres", "crianca", "adolescente", "idoso", "pessoa", "fundo",
             "programa", "conselho", "agencia", "coordenacao", "superintendencia", "diretoria", "gerencia", "camara", "assembleia", "tribunal",
             "justica", "administracao", "planejamento", "economia", "fazenda", "infraestrutura", "habitacao", "cidades", "comunicacao",
             "seguranca", "agricultura", "pecuaria", "trabalho", "renda", "empreendedorismo", "igualdade", "racial", "familia", "cidadania"}


def _sem(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(c)))


def dominio(url: str | None) -> str:
    return (urlsplit(str(url or "")).hostname or "").lower().removeprefix("www.")


@lru_cache(maxsize=1)
def _referencias() -> dict:
    return json.loads((RAIZ / "config/missao/republicadores.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _divulgadores() -> frozenset[str]:
    ref = _referencias()
    return frozenset(h.lower() for g in ("noticia", "agregador", "rede_social", "encurtador", "buscador") for h in ref.get(g, []))


def eh_republicador(url: str | None) -> bool:
    """Um INDÍCIO de divulgação (notícia, agregador, rede social, encurtador, buscador); nunca decide sozinho."""
    d, lista = dominio(url), _divulgadores()                      # 31/12/2026 (o teste de carga): a lista era montada de novo a cada endereço
    return bool(d) and (d in lista or any(d[i + 1:] in lista for i, c in enumerate(d) if c == "."))


def _municipio_do_orgao(orgao: str) -> str | None:
    m = re.search(r"(?:munic[ií]pio|municipal|prefeitura)(?: municipal)? (?:de |do |da )?(.+?)(?:$| - | – |/| › )", orgao or "", re.I)
    return m.group(1).strip() if m else None


def evidencia(url: str | None, orgao: str | None, localidade: str | None = None) -> str | None:
    """A evidência de que o link é do órgão ou do financiador do livro; None se não houver."""
    d = dominio(url)
    if not d or not orgao and not localidade:
        return None
    o = _sem(orgao or "")
    for nome, dom in (_referencias().get("financiadores_conhecidos") or {}).items():
        if _sem(nome) in o and (d == dom or d.endswith("." + dom)) and dom != "gov.br":
            return f"domínio do financiador conhecido ({nome})"
    if d == "gov.br" or d.endswith(".gov.br") and d.count(".") == 1:
        caminho = urlsplit(str(url)).path.strip("/").split("/")[0].lower()
        if caminho in SIGLAS_GOVBR and _sem(SIGLAS_GOVBR[caminho]) in o:
            return f"página do órgão no gov.br (/{caminho})"
    raiz = d.split(".")[0]
    palavras = [p for p in o.split() if len(p) > 4 and p not in GENERICAS]                  # só nome próprio é evidência
    for p in palavras:
        if p in raiz:
            return f"o domínio traz o nome do órgão ({p})"
    municipio = _municipio_do_orgao(orgao or "") or localidade
    if municipio:
        slug = _sem(municipio).replace(" ", "")
        if slug and slug in d.replace("-", "") and re.search(r"\.(go|[a-z]{2})\.gov\.br$|\.gov\.br$", d):
            return f"domínio do município ({municipio})"
    return None


_PORTAL = {"pt-br", "pt", "br", "en", "es", "home", "inicio", "index", "portal", "site", "editais", "oportunidades", "chamadas", "chamamentos",
           "programas", "projetos", "servicos", "noticias", "transparencia", "acesso-a-informacao", "institucional", "sobre", "cultura", "saude",
           "educacao", "esporte", "assistencia-social", "meio-ambiente", "secretarias", "governo", "orgaos", "assuntos", "composicao"}
_DOC = re.compile(r"(?i)\.(pdf|docx?|odt|xlsx?|zip)(\?|$)")
_LEI = re.compile(r"(?i)planalto\.gov\.br/ccivil|/legisla[çc][ãa]o/|legisweb|leisestaduais|leismunicipais|/lei-\d|normas\.leg\.br")


def link_generico(url: str | None) -> bool:
    """17/11/2026 (C-15): a página inicial ou o portal — até 2 segmentos de caminho, sem documento e sem identificador (91 livros
    vivos tinham o «oficial» genérico, 11 no Farol). Conta como ausente."""
    if not url:
        return False
    from urllib.parse import urlsplit
    u = urlsplit(url)
    segs = [s.lower() for s in u.path.split("/") if s]
    # a página inicial ou o portal: sem caminho, ou só com palavras de portal (até 2) — «/edital-x» e «/edital» são de uma
    # oportunidade (titular, 23/10: nenhum site é original por regra)
    return len(segs) <= 2 and not u.query and not _DOC.search(u.path) and all(re.sub(r"\.(html?|php|aspx?)$", "", s) in _PORTAL for s in segs)


def link_especifico(url: str | None) -> bool:
    """17/11/2026 (C-14): o link oficial que identifica UMA oportunidade (o documento, o endereço com identificador, o caminho
    fundo) — nem genérico, nem página de lei. É chave para unir os repetidos."""
    return bool(url) and not link_generico(url) and not _LEI.search(url or "")


def classificar(url: str | None, orgao: str | None, localidade: str | None = None, confirmado_antes: bool = False) -> tuple[str, str]:
    """confirmado, candidato ou ausente, com o motivo."""
    if not url:
        return AUSENTE, "sem link da oportunidade original"
    if link_generico(url) and not confirmado_antes:         # C-15: a página inicial ou o portal não é a origem (nunca rebaixa)
        return AUSENTE, "link genérico (página inicial ou portal): conta como ausente — falta o endereço da oportunidade"
    if confirmado_antes:
        return CONFIRMADO, "confirmado antes (análise externa, titular ou Interceptador)"
    ev = evidencia(url, orgao, localidade)
    if ev:
        return CONFIRMADO, ev
    return CANDIDATO, ("indício de divulgação (site que republica)" if eh_republicador(url) else "sem evidência do órgão no link: a rede aprofunda")
