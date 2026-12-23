"""O mapa do site ORIGINAL (titular, 23/10/2026): com o histórico do livro, ele tem um site de divulgação e um site
original (a origem confirmada). No original, o mapa do site mostra as URLs novas onde podem estar a próxima
oportunidade, os seus arquivos e os seus dados.

Os mapas do domínio vêm do robots.txt (linhas "Sitemap:"), de /sitemap.xml, /sitemap_index.xml e /wp-sitemap.xml
(WordPress). A relevância para o livro: o número do edital na URL é evidência forte; senão, ao menos duas palavras
próprias do título (palavras de setor não contam); um arquivo (PDF, planilha, documento) com uma palavra própria conta.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta
from typing import Callable
from urllib.parse import unquote, urlsplit

from .estrutura_site import FALHAS_SEGUIDAS, MAPAS_INTERNOS, ler_mapa, mapa_do_site
from .pistas import Pista

ARQUIVO = re.compile(r"(?i)\.(pdf|docx?|xlsx?|odt|ods|csv|zip|rar)(\?|$)")
CANDIDATOS = ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml")
COMUNS = {"edital", "editais", "chamada", "chamamento", "publico", "publica", "selecao", "projetos", "programa", "inscricoes", "abertas",
          "aberto", "oportunidade", "noticias", "noticia", "pagina", "arquivos", "uploads", "content", "sites", "default", "index", "portal",
          "governo", "secretaria", "municipal", "estadual", "federal", "brasil", "goias", "resultado", "termo", "fomento", "organizacoes",
          "sociedade", "civil", "fundo", "premio", "concurso", "cultura", "cultural", "social", "saude", "esporte", "educacao"}


def _sem(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(c))).strip()


def base(url: str) -> str:
    u = urlsplit(url)
    return f"{u.scheme}://{u.netloc}"


def mapas(buscar: Callable[[str], object], raiz: str) -> list[str]:
    achados: list[str] = []
    try:
        robots = buscar(f"{raiz}/robots.txt").conteudo.decode("utf-8", errors="replace")
        achados += [m.strip() for m in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots)]
    except Exception:  # noqa: BLE001 — sem robots.txt, os endereços de costume
        pass
    return list(dict.fromkeys(achados + [raiz + c for c in CANDIDATOS]))


def urls(buscar: Callable[[str], object], raiz: str, limite: int = 5000) -> list[Pista]:
    """Todas as URLs dos mapas do domínio: o leitor completo do plano (ultimate-sitemap-parser, pela escada) e, de reserva,
    o leitor próprio (os mapas que não abrem são pulados)."""
    vistas: dict[str, Pista] = {}
    try:
        from .estrutura_site import mapa_completo
        for p in mapa_completo(buscar, raiz, limite=limite):
            vistas.setdefault(p.link, p)
        if vistas:
            return list(vistas.values())[:limite]
    except Exception:  # noqa: BLE001 — sem a biblioteca, ou o leitor completo falhou: o próprio
        pass
    for m in mapas(buscar, raiz):
        try:
            for p in mapa_do_site(buscar, m, limite=limite):
                vistas.setdefault(p.link, p)
        except Exception:  # noqa: BLE001 — um mapa que não abre (404, XML inválido) não derruba os outros
            continue
        if len(vistas) >= limite:
            break
    return list(vistas.values())[:limite]


# os mapas internos que só repetem as páginas por assunto ou autor: nenhum edital está só ali
SEM_PAGINA = re.compile(r"(?i)(?:category|post_tag|tag|author|users|taxonomies|taxonomy|product_cat|format)[^/]*\.xml")
RESPONDEU = re.compile(r"não existe|bloqueado|status \d{3}|\b404\b")
_DA_PONTE = re.compile(r"P · [^;]*")                         # a recusa da ponte é da nossa lista, não uma resposta do site


class SiteForaDoAr(Exception):
    """O site não respondeu a nenhum degrau leve: a visita conta, e ele volta na semana seguinte."""


def _sem_resposta(e: Exception) -> bool:
    return not RESPONDEU.search(_DA_PONTE.sub("", str(e)))


OUTROS_NOMES = ("/sitemap-index.xml", "/sitemap.xml.gz")


def _o_mais_novo_primeiro(itens: list[tuple[str, str | None]]) -> list[str]:
    """Os mapas internos na ordem da novidade: a data de modificação; sem ela, o de número maior (o WordPress numera do mais
    velho para o mais novo)."""
    itens = [(loc, mod) for loc, mod in itens if not SEM_PAGINA.search(loc)]
    numero = lambda loc: int((re.findall(r"(\d+)\.xml", loc) or ["0"])[-1])                 # noqa: E731
    return [loc for loc, mod in sorted(itens, key=lambda x: (x[1] or "", numero(x[0])), reverse=True)]


def urls_recentes(buscar: Callable[[str], object], raiz: str, limite: int = 5000) -> tuple[list[Pista], bool]:
    """22/12/2026 (auditoria): a volta semanal ao site procura o que é NOVO, e a leitura completa abria os mapas do mais velho
    para o mais novo, depois de adivinhar 13 endereços que não existem (13 a 27 s): no primeiro ciclo só 2 sites couberam nos 120 s, e o
    tempo de cada um acabou antes das páginas novas. Aqui: os mapas que o próprio site declara; só sem eles, os endereços de
    costume, até o primeiro que abre; e em cada índice, o mais novo primeiro. Volta (as pistas, a leitura foi completa?)."""
    try:
        robots = buscar(f"{raiz}/robots.txt").conteudo.decode("utf-8", errors="replace")
        declarados = list(dict.fromkeys(m.strip() for m in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots)))
    except Exception as e:  # noqa: BLE001 — sem robots.txt, os endereços de costume
        if _sem_resposta(e):                                 # nenhum degrau teve resposta: insistir no mapa só gasta o tempo dos outros
            raise SiteForaDoAr(f"o site não respondeu ({str(e)[:160]})") from e
        declarados = []
    vistas: dict[str, Pista] = {}
    completa, abertos, falhas, lidos = True, 0, 0, set()
    for n, inicial in enumerate([*declarados, *(raiz + c for c in (*CANDIDATOS, *OUTROS_NOMES))]):
        if n >= len(declarados) and vistas:                  # os endereços de costume só valem para o site que não declara o mapa
            break
        fila = [(inicial, 0)]
        while fila:
            atual, nivel = fila.pop(0)
            if atual in lidos:
                continue
            if nivel and (abertos >= MAPAS_INTERNOS or falhas >= FALHAS_SEGUIDAS) or len(vistas) >= limite:
                completa = False
                break
            lidos.add(atual)
            abertos += int(nivel > 0)
            try:
                tipo, itens = ler_mapa(buscar(atual).conteudo)
                falhas = 0
            except Exception as e:  # noqa: BLE001 — um mapa que não abre não derruba os outros
                if nivel:
                    falhas, completa = falhas + 1, False
                elif not vistas and _sem_resposta(e):
                    raise SiteForaDoAr(f"o site parou de responder ({str(e)[:160]})") from e
                continue
            if tipo == "indice" and nivel < 2:
                fila = [(x, nivel + 1) for x in _o_mais_novo_primeiro(itens)] + fila
            for loc, mod in itens if tipo == "urlset" else []:
                vistas.setdefault(loc, Pista(titulo=loc.rstrip("/").rsplit("/", 1)[-1].replace("-", " "), link=loc, origem="mapa do site", data=mod))
    if len(vistas) >= limite:
        completa = False
    return list(vistas.values())[:limite], completa


def palavras_proprias(texto: str) -> set[str]:
    return {p for p in _sem(texto).split() if len(p) >= 5 and p not in COMUNS and not p.isdigit()}


# 22/12/2026 (auditoria): das 326 páginas que a volta aos sites já trouxe, 256 eram notícia sem edital nenhum («Petrobras anuncia R$ 33
# bilhões no refino»: duas palavras do livro bastavam). A página precisa dizer, no endereço, que é de edital, seleção ou apoio
DE_EDITAL = re.compile(r"\bedita(?:l|is)\b|chama(?:da|mento)|selecao|\bpremi(?:o|acao)|inscric|regulamento|patrocinio|fomento|convocatoria|credenciamento|"
                       r"concurso|\bcalls?\b|\bgrants?\b|\bapply\b|funding|proposta|\bbolsas?\b|\bfundo\b|resultado")


# 23/12/2026 (a primeira noite da volta aos sites: 82 páginas entregues, 73 de notícia, resultado ou edição velha — aviso de
# privacidade e parecer eleitoral do MPF, o «prêmio» de 2020 da casa): o arquivo com UMA palavra do livro também precisa dizer que é
# de edital; e, no livro arquivado (que só espera a próxima edição), o resultado e a edição passada não são oportunidade
RESULTADO = re.compile(r"resultado|vencedor|homologa|habilita|deferid|classificad|contemplad|selecionad[oa]s|premiad|ganhador|"
                       r"\b(?:encerra|celebra|celebram|recebe|vence|conquista|realiza|revela)\b")
DA_CASA_MINIMO, DA_CASA_PARTE = 100, 0.05


def palavras_da_casa(pistas: list[Pista], palavras: set[str]) -> set[str]:
    """As palavras do livro que estão em 5% ou mais das páginas do site: são o nome da casa, não o assunto do livro. O site
    pequeno (menos de 100 páginas) não dá medida."""
    if len(pistas) < DA_CASA_MINIMO:
        return set()
    caminhos = [_sem(unquote(urlsplit(p.link).path)) for p in pistas]
    return {w for w in palavras if sum(w in c for c in caminhos) >= DA_CASA_PARTE * len(caminhos)}


def passada(url: str, hoje: date | None = None) -> bool:
    """A página é de resultado já feito ou de edição passada (o ano mais novo do endereço já ficou para trás há 120 dias)?"""
    caminho = _sem(unquote(urlsplit(url).path))
    if RESULTADO.search(caminho):
        return True
    anos = [int(a) for a in re.findall(r"\b20\d\d\b", caminho)]
    return bool(anos) and max(anos) < ((hoje or date.today()) - timedelta(days=120)).year


def relevancia(url: str, palavras: set[str], numero: str | None) -> str | None:
    """O motivo de a URL ter a ver com o livro, ou None."""
    partes = urlsplit(url)
    caminho, casa = _sem(unquote(partes.path)), _sem(partes.netloc)
    if not (DE_EDITAL.search(caminho) or ARQUIVO.search(url)):
        return None
    palavras = {p for p in palavras if p not in casa}        # o nome do próprio site está em todas as páginas dele
    if numero:
        n, ano = (numero.split("/") + [""])[:2]
        if re.search(rf"\b0*{n}\b.*\b{ano}\b|\b{ano}\b.*\b0*{n}\b", caminho) if ano else re.search(rf"\b0*{n}\b", caminho):
            return f"o número do edital ({numero}) na URL"
    comuns = sorted(p for p in palavras if p in caminho)
    if len(comuns) >= 2:
        return f"palavras do livro na URL ({', '.join(comuns[:4])})"
    if comuns and ARQUIVO.search(url) and (DE_EDITAL.search(caminho) or "anexo" in caminho):
        return f"arquivo com palavra do livro ({comuns[0]})"
    return None


def recente(p: Pista, dias: int = 90, hoje: date | None = None) -> bool:
    if not p.data:
        return False
    try:
        return date.fromisoformat(str(p.data)[:10]) >= (hoje or date.today()) - timedelta(days=dias)
    except ValueError:
        return False
