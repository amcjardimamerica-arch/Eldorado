"""O preparo de cada edital aberto (titular, 24/12/2026: «Construir nessa ordem»; R78): abre o documento oficial e os anexos que a página
dele aponta, tira o modelo que o órgão manda preencher (modelos.py) e guarda em verificacao/farol_preparo/<livro>.json. O Farol
preenche no navegador, com os dados da associação, que nunca passam por aqui.

R35: nenhum arquivo é guardado, só o texto do modelo, com o endereço e a página; quando o edital fecha, o registro dele sai.

    python -m eldorado.base.farol.preparo --site https://… --dados dados --minutos 60 --parte 0 --partes 4
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urldefrag, urljoin

from ..missao.territorio import _norm
from . import modelos as M

PASTA, PLANOS = Path("verificacao/farol_preparo"), Path("verificacao/farol_planos")   # quem lê os anexos e quem escreve os planos nunca mexem no mesmo arquivo
VERSAO = 3
RELER, TENTAR_DE_NOVO = 7, 2                                       # dias: o que foi lido pode ganhar retificação; o que não abriu, outra tentativa
DOCUMENTOS = 14                                                    # quantos arquivos um edital pode ter
_ANEXO = re.compile(r"\banexos?\b|\bmodelos?\b|formulario|plano de trabalho|plano de acao|declarac|ficha|planilha|roteiro|minuta de projeto|check.?list")
_EDITAL = re.compile(r"\bedital\b|chamamento|chamada publica|regulamento|retificac|prorrogac")
_REDE = re.compile(r"(?:facebook|instagram|twitter|linkedin|youtube|whatsapp|wa\.me|t\.me|x\.com|tiktok|mailto:|forms\.gle|docs\.google\.com/forms)", re.I)
_NAO = re.compile(r"resultado|homologac|classificac|habilitad|ata d[ae]|recurso|convocac|gabarito|extrato|\bnota de empenho\b|licitacao de")
# a página que não traz o arquivo, mas aponta quem traz: «acesse o edital», «regulamento completo», «site oficial»
_CAMINHO = re.compile(r"(?:acess|baix|confir|consult|leia|ve[jr]|clique|download|integra|complet|pagina|site) ?.{0,30}"
                      r"(?:edital|regulamento|chamada|chamamento|oficial)|"
                      r"^(?:o )?(?:edital|regulamento|chamada publica|site oficial|pagina oficial)\b.{0,60}$|"
                      r"edital (?:completo|na integra)|\binscric(?:ao|oes) (?:e|no) (?:edital|site)")
_ARQUIVO = re.compile(r"\.(?:pdf|docx?|odt|rtf|zip)(?:$|[?#/])|/download|/arquivos?/|/@@download|/files?/|drive\.google|/uploads?/", re.I)


def _tabelas_do_pdf(conteudo: bytes, paginas: set[int]) -> dict[int, list[list[list[str]]]]:
    """A estrutura das tabelas, só nas páginas dos anexos (cerca de 0,1 s por página)."""
    try:
        import pymupdf
        doc = pymupdf.open(stream=conteudo, filetype="pdf")
    except Exception:  # noqa: BLE001 — sem o PyMuPDF ou com o arquivo quebrado, segue o texto literal
        return {}
    saida: dict[int, list[list[list[str]]]] = {}
    for n in sorted(paginas):
        if not 1 <= n <= doc.page_count:
            continue
        try:
            achadas = [[[str(c or "").strip() for c in ln] for ln in t.extract()] for t in doc[n - 1].find_tables().tables]
        except Exception:  # noqa: BLE001
            continue
        uteis = []
        for tb in achadas:
            tb = [ln for ln in tb if any(ln)] or tb[:1]
            vivas = [j for j in range(max(map(len, tb), default=0)) if any(len(ln) > j and ln[j] for ln in tb)]
            vazia = any(not c for ln in tb for c in ln)
            if len(tb) >= 1 and (len(vivas) >= 2 or vazia and len(tb[0]) >= 2):
                uteis.append(tb)
        if uteis:
            saida[n] = uteis
    return saida


def ligacoes(html: bytes, url: str, caminhos: bool = False) -> list[dict[str, str]]:
    """Os arquivos que a página do edital aponta: o edital e os anexos, na ordem da página. Com «caminhos», também a página que
    leva ao edital, quando nenhum arquivo aparece."""
    from .resultados import _decodifica, _Pagina, _publico
    p = _Pagina()
    try:
        p.feed(_decodifica(html, ""))
        p.close()
        p._fecha_a()
    except Exception:  # noqa: BLE001
        return []
    saida, vistos = [], set()
    for a in p.ligacoes:
        try:
            alvo = urldefrag(urljoin(urljoin(url, p.base) if p.base else url, a["href"].strip()))[0]
        except ValueError:
            continue
        t = " ".join((a["texto"] or a["dica"] or a["antes"]).split())
        n = _norm(f"{t} {unquote(alvo).rsplit('/', 1)[-1]}")
        if alvo in vistos or not _publico(alvo) or a["menu"] or _NAO.search(n):
            continue
        anexo = bool(_ANEXO.search(n))
        if (anexo or _EDITAL.search(n)) and _ARQUIVO.search(alvo):
            vistos.add(alvo)
            saida.append({"url": alvo, "texto": t[:160], "anexo": "1" if anexo else ""})
    if caminhos and not saida:
        for a in p.ligacoes:
            t = _norm(" ".join(((a["antes"][-60:] + " " if len(a["texto"].strip()) < 14 else "") + (a["texto"] or a["dica"])).split()))
            try:
                alvo = urldefrag(urljoin(urljoin(url, p.base) if p.base else url, a["href"].strip()))[0]
            except ValueError:
                continue
            if alvo not in vistos and alvo != url and not a["menu"] and _publico(alvo) and _CAMINHO.search(t) and not _NAO.search(t) and not _REDE.search(alvo):
                vistos.add(alvo)
                saida.append({"url": alvo, "texto": t[:160], "anexo": ""})
        return saida[:3]
    return sorted(saida, key=lambda x: not x["anexo"])[:DOCUMENTOS]


def _baixa(url: str) -> str:
    """O arquivo do Google Drive e do Documentos Google, no endereço que entrega o conteúdo."""
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:.*&)?id=)([\w-]{20,})", url)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m[1]}"
    m = re.search(r"docs\.google\.com/document/d/([\w-]{20,})", url)
    return f"https://docs.google.com/document/d/{m[1]}/export?format=docx" if m else url


def ler_documento(conteudo: bytes, url: str, texto_do_link: str = "",
                  ler: Callable[[bytes, str], Any] | None = None, titulo: str = "") -> tuple[list[dict[str, Any]], int, list[str]]:
    """(os modelos, quantas páginas, os endereços que o documento aponta) de um arquivo."""
    nome = re.sub(r"\.\w{2,4}$", "", texto_do_link or unquote(url).rsplit("/", 1)[-1]).replace("_", " ").replace("-", " ").strip()
    if conteudo[:2] == b"PK":
        w = M.do_word(conteudo)
        if w:
            return M.do_documento(w[0], url, w[1], avulso=nome), len(w[0]), []
    if ler is None:
        from ...motores.leitura import leitores
        registro = leitores.padrao()
        ler = registro.ler
    lido = ler(conteudo, url)
    pgs = [(p.numero, p.texto) for p in lido.paginas if (p.texto or "").strip()]
    if lido.tipo == "html" or not pgs:
        return [], len(pgs), list(getattr(lido, "links", []) or [])
    if len(pgs) > 80:                                                # o diário oficial inteiro: só as páginas deste edital
        pgs = _trecho_do_edital(pgs, titulo)
        if not pgs:
            return [], len(lido.paginas), []
    alvo = {n for a in M.separar(pgs) for n in range(a["paginas"][0], min(a["paginas"][1], a["paginas"][0] + 14) + 1)} or {n for n, _ in pgs[:20]}
    tabelas = _tabelas_do_pdf(conteudo, alvo) if conteudo[:5] == b"%PDF-" else {}
    return M.do_documento(pgs, url, tabelas, avulso=nome if _ANEXO.search(_norm(nome)) else ""), len(pgs), list(getattr(lido, "links", []) or [])


def _trecho_do_edital(pgs: list[tuple[int, str]], titulo: str) -> list[tuple[int, str]]:
    """No diário com muitos atos, as páginas a partir da que traz o número do edital, até 45 adiante."""
    m = re.search(r"(\d{1,4})\s*/\s*(20\d\d)", titulo)
    if not m:
        return []
    rx = re.compile(rf"(?:edital|chamamento|chamada|credenciamento)[^\n]{{0,90}}\b0*{int(m[1])}\s*/\s*{m[2]}\b")
    i = next((n for n, t in pgs if rx.search(_norm(t))), None)
    return [p for p in pgs if i is not None and i <= p[0] <= i + 45]


def _pontos(m: dict[str, Any]) -> int:
    return sum(3 if b[0] in ("campo", "tab") else 1 for b in m["blocos"])


def juntar(listas: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """O mesmo anexo em dois arquivos (o edital e o anexo avulso): fica o mais completo; o Word vale mais, porque guarda as tabelas."""
    por: dict[str, dict[str, Any]] = {}
    for m in (x for ls in listas for x in ls):
        chave = re.sub(r"[^a-z]+", " ", _norm(m["titulo"])).strip()[:60]
        velho = por.get(chave)
        if velho is None or _pontos(m) > _pontos(velho):
            por[chave] = {**m, "rotulo": m["rotulo"] or (velho or {}).get("rotulo", "")}
    ordem = {"plano": 0, "orcamento": 1, "inscricao": 2, "declaracao": 3, "dirigentes": 4, "carta": 5, "curriculo": 6, "outro": 7}
    return sorted(por.values(), key=lambda m: (ordem.get(m["tipo"], 9), m["rotulo"]))[:M.MODELOS_POR_EDITAL]


def preparar(edital: dict[str, Any], buscar: Callable[[str], bytes], agora: datetime,
             ler: Callable[[bytes, str], Any] | None = None, prazo_s: float = 420) -> dict[str, Any]:
    """Abre os endereços do edital, segue os anexos que eles apontam e devolve o registro dele."""
    from .resultados import _publico
    base = {"versao": VERSAO, "livro": edital["id"], "titulo": str(edital.get("titulo") or "")[:200], "em": agora.isoformat(timespec="seconds")}
    fila = [{"url": u, "texto": "", "anexo": ""} for u in edital["enderecos"]]
    vistos: set[str] = set()
    documentos: list[dict[str, Any]] = []
    listas: list[list[dict[str, Any]]] = []
    erros: list[str] = []
    fim, abriu = time.monotonic() + prazo_s, 0
    while fila and len(vistos) < DOCUMENTOS + 5 and time.monotonic() < fim:
        x = fila.pop(0)
        u = _baixa(x["url"])
        if u in vistos or not _publico(u):
            continue
        vistos.add(u)
        try:
            c = buscar(u)
            if not c:
                raise OSError("vazio")
            pagina = c[:5] != b"%PDF-" and c[:2] != b"PK" and b"<" in c[:4000] and re.search(rb"<(?:!doctype html|html|head|body|div)", c[:20000].lower())
            if pagina:
                novos = ligacoes(c, u, caminhos=not x.get("passo")) if len(vistos) <= len(edital["enderecos"]) + 4 else []
                if not x.get("passo"):
                    novos = [{**y, "passo": "1"} for y in novos]
                fila = [y for y in novos if y["url"] not in vistos] + fila
                abriu += 1
                continue
            ms, n, links = ler_documento(c, x["url"], x["texto"], ler, edital.get("titulo") or "")
        except Exception as e:  # noqa: BLE001 — um arquivo que não abre não para os outros; o motivo fica anotado
            erros.append(f"{type(e).__name__}: {str(e)[:80]}")
            continue
        abriu += 1
        if n:
            documentos.append({"url": x["url"], "paginas": n, "modelos": len(ms)})
            listas.append(ms)
        if len(vistos) <= len(edital["enderecos"]) + 2:
            fila += [{"url": y, "texto": "", "anexo": "1"} for y in dict.fromkeys(links) if _ARQUIVO.search(y) and _ANEXO.search(_norm(unquote(y)))][:6]
    ms = juntar(listas)
    if not documentos and abriu and not erros:                       # a página abriu e nem ela nem as que ela aponta trazem arquivo
        return {**base, "situacao": "so_pagina", "modelos": [], "motivo": "o edital está só na página, sem arquivo nem anexo para baixar"}
    if not documentos:
        return {**base, "situacao": "nao_abriu", "modelos": [], "motivo":
                (erros or ["a página não aponta o arquivo do edital" if abriu else "nenhum endereço abriu"])[0]}
    return {**base, "situacao": "com_modelo" if ms else "sem_modelo", "documentos": documentos, "modelos": ms}


def _letras(html: bytes) -> int:
    t = re.sub(rb"(?is)<(script|style|noscript|svg)\b.*?</\1>|<[^>]+>", b" ", html[:3_000_000])
    return len(re.sub(rb"\s+", b" ", t))


def abridor() -> Callable[[str], bytes]:
    """A escada leve do sistema (com o robots e o intervalo entre pedidos) e, só para a página que vem vazia porque é montada por programa,
    o navegador que o sistema já usa. O site que recusa a leitura fica recusado: aqui não se tenta outro caminho."""
    from ...motores.acesso.api import DegrauAPI
    from ...motores.acesso.escada import Escada
    from ...motores.acesso.leve import DegrauLeve
    from ...motores.acesso.navegador import DegrauNavegador
    escada, navegador = Escada([DegrauAPI(), DegrauLeve()], intervalo_padrao=1.0, tentativas=2, tempo_limite=60), DegrauNavegador("patchright")

    def buscar(url: str) -> bytes:
        c = escada.buscar(url).conteudo
        if c[:5] == b"%PDF-" or c[:2] == b"PK" or b"<" not in c[:3000] or _letras(c) >= 900:
            return c
        try:
            d = navegador.buscar(url, 60).conteudo
        except Exception:  # noqa: BLE001 — sem o navegador, fica o que a requisição leve trouxe
            return c
        return d if len(d) > len(c) or d[:5] == b"%PDF-" else c
    return buscar


# ------------------------------------------------------------------ a fila: os editais abertos do Farol
def enderecos(con: sqlite3.Connection | None, livro: str, url: str) -> list[str]:
    us: list[str] = []
    if con is not None:
        try:
            us = [r[0] for r in con.execute(
                "SELECT d.url FROM certidao c JOIN documento d ON d.id = c.documento_id WHERE c.livro_id = ? AND d.url LIKE 'http%' "
                "GROUP BY d.url ORDER BY (LOWER(d.url) LIKE '%.pdf%') DESC, COUNT(*) DESC LIMIT 4", (livro,))]
            r = con.execute("SELECT link_oficial, link_divulgacao FROM livro WHERE id = ?", (livro,)).fetchone()
            us += list(r or ())
        except sqlite3.Error:
            pass
    return [u for u in dict.fromkeys([*us, url]) if str(u or "").startswith("http")][:6]


def na_vez(pasta: Path, livro: str, agora: datetime) -> bool:
    try:
        x = json.loads((pasta / f"{livro}.json").read_text(encoding="utf-8"))
        dias = TENTAR_DE_NOVO if x.get("situacao") == "nao_abriu" else RELER
        return x.get("versao") != VERSAO or datetime.fromisoformat(x["em"]) < agora - timedelta(days=dias)
    except (OSError, ValueError, KeyError):
        return True


def abertos(site: str, abrir: Callable[..., Any] | None = None) -> list[dict[str, Any]]:
    """Os editais que o Farol mostra e que ainda aceitam inscrição, do mais próximo do fim ao mais distante."""
    from .resultados import abrir_rede, casos_do_site
    casos, _ = casos_do_site(site, abrir or (lambda u: abrir_rede(u, 120, 200_000_000)))
    hoje = datetime.now(timezone(timedelta(hours=-3))).date().isoformat()
    return sorted((c for c in casos if re.fullmatch(r"[\w.-]+", str(c["id"])) and (not c.get("fim") or c["fim"] >= hoje)), key=lambda c: c.get("fim") or "9999")


def limpar(pasta: Path, vivos: set[str]) -> int:
    """O edital que fechou não deixa o texto do modelo para trás (R35)."""
    n = 0
    for f in pasta.glob("L-*.json"):
        if f.stem not in vivos:
            f.unlink()
            n += 1
    return n


def publicar(pasta: Path, ids: list[str], planos: Path | None = None) -> dict[str, Any]:
    """O que o painel publica: só os editais que ele mostra, com os modelos lidos e os textos escritos."""
    from .escrita import polir_plano
    casos = {}
    for i in ids:
        try:
            x = json.loads((pasta / f"{i}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            x = {}
        try:
            escritos = json.loads((planos / f"{i}.json").read_text(encoding="utf-8")).get("planos") if planos else None
        except (OSError, ValueError):
            escritos = None
        escritos = {k: q for k, v in (escritos or {}).items() if (q := polir_plano(v))}
        c = {**{k: x[k] for k in ("em", "situacao", "motivo", "documentos", "modelos") if x.get(k)}, **({"planos": escritos} if escritos else {})}
        if c:
            casos[i] = c
    return casos


def principal(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="O preparo dos editais do Farol: os modelos dos anexos")
    p.add_argument("--site", required=True)
    p.add_argument("--dados", default="dados")
    p.add_argument("--pasta", default=str(PASTA))
    p.add_argument("--minutos", type=float, default=60)
    p.add_argument("--parte", type=int, default=0)
    p.add_argument("--partes", type=int, default=1)
    p.add_argument("--so", default="", help="só estes livros, separados por vírgula")
    a = p.parse_args(argv)
    buscar = abridor()
    pasta, agora, fim = Path(a.pasta), datetime.now(timezone.utc), time.monotonic() + a.minutos * 60
    pasta.mkdir(parents=True, exist_ok=True)
    lista = abertos(a.site)
    if a.parte == 0 and not a.so and len(lista) > 20:
        print("fechados que saíram:", limpar(pasta, {c["id"] for c in lista}))
    banco = Path(a.dados) / "biblioteca.db"
    con = sqlite3.connect(f"file:{banco}?mode=ro", uri=True) if banco.exists() else None
    so = {x for x in a.so.split(",") if x}
    minha = [c for c in (lista if not so else [c for c in lista if c["id"] in so]) if so or na_vez(pasta, c["id"], agora)][a.parte::a.partes]
    conta: dict[str, int] = {}
    for c in minha:
        if time.monotonic() > fim:
            break
        x = preparar({**c, "enderecos": enderecos(con, c["id"], c.get("url") or "")}, buscar, datetime.now(timezone.utc))
        f = pasta / f"{c['id']}.json"
        try:
            velho = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            velho = {}
        if x["situacao"] == "nao_abriu" and velho.get("modelos"):         # hoje não abriu, mas já foi lido: vale a leitura guardada
            x = {**velho, "em": x["em"]}
        f.write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        conta[x["situacao"]] = conta.get(x["situacao"], 0) + 1
        print(c["id"], x["situacao"], len(x["modelos"]), x.get("motivo", "")[:90], c["titulo"][:60], flush=True)
    print("Preparo do Farol:", conta, "de", len(lista))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
