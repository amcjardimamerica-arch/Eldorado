"""A leitura em cadeia (canivete suíço): a lista → cada item → o detalhe → o texto, sem código por fonte.

Serve a diários oficiais, tribunais e portais cuja listagem é em etapas (as edições do dia → o sumário de cada edição →
cada matéria). Cada elo lê JSON (com jmespath) ou HTML (com seletor CSS) e tira os campos de cada item; os campos
passam ao elo seguinte (que monta o seu endereço com eles) e às pistas do último elo.

Campos de HTML: "texto" (o texto do elemento), "attr:<nome>" (um atributo), "ancestrais:<seletor>" (o texto do seletor
em cada ancestral, do mais externo ao mais interno, juntos por " › "), "re:<regex>" (o grupo 1 aplicado ao HTML do
elemento). Campos de JSON: uma expressão jmespath relativa ao item.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser


@dataclass
class Elo:
    formato: str                          # "json", "html", "atos" (o documento recortado em atos) ou "linhas" (registros por regex)
    itens: str                            # jmespath (json) ou seletor CSS (html)
    campos: dict[str, str] = field(default_factory=dict)
    url: str | None = None                # o endereço deste elo, montado com os campos do item anterior (o primeiro usa o da fonte)
    filtro: dict[str, str] = field(default_factory=dict)   # campo → regex: só seguem os itens que casam
    limite: int = 300
    corpo: dict[str, str] = field(default_factory=dict)   # POST de formulário; chaves e valores aceitam {campo} do elo anterior


class _Formato(dict):
    def __missing__(self, chave: str) -> str:
        return ""


def formatar(modelo: str, campos: dict[str, Any]) -> str:
    return modelo.format_map(_Formato({k: ("" if v is None else v) for k, v in campos.items()}))


def _ancestrais(no, seletor: str) -> str:
    nomes = []
    pai = no.parent
    while pai is not None and pai.tag not in ("html", "-undef"):
        alvo = pai.css_first(seletor) if hasattr(pai, "css_first") else None
        if alvo is not None and alvo is not no and pai.tag in ("li", "details", "tr"):
            t = alvo.text(strip=True)
            if t and (not nomes or nomes[-1] != t):
                nomes.append(t)
        pai = pai.parent
    return " › ".join(reversed(nomes))


def _itens_html(conteudo: bytes, base: str, elo: Elo) -> list[dict[str, Any]]:
    arvore = LexborHTMLParser(conteudo.decode("utf-8", errors="replace"))
    saida = []
    for no in arvore.css(elo.itens)[:elo.limite]:
        item: dict[str, Any] = {}
        for nome, spec in elo.campos.items():
            if spec == "texto":
                item[nome] = re.sub(r"\s+", " ", no.text(strip=True))
            elif spec.startswith("attr:"):
                v = no.attributes.get(spec[5:])
                item[nome] = urljoin(base, v) if (v and spec[5:] in ("href", "src")) else v
            elif spec.startswith("ancestrais:"):
                item[nome] = _ancestrais(no, spec[len("ancestrais:"):])
            elif spec.startswith("re:"):
                m = re.search(spec[3:], no.html or "", re.I | re.S)
                item[nome] = m.group(1) if m and m.groups() else (m.group(0) if m else None)
        saida.append(item)
    return saida


def _itens_json(conteudo: bytes, elo: Elo) -> list[dict[str, Any]]:
    import jmespath

    from .estrutura_site import json_tolerante
    doc = json_tolerante(conteudo)
    lista = jmespath.search(elo.itens, doc) or []
    saida = []
    for x in lista[:elo.limite]:
        saida.append({nome: jmespath.search(expr, x) for nome, expr in elo.campos.items()} if elo.campos else (x if isinstance(x, dict) else {"valor": x}))
    return saida


def _lista_vazia(conteudo: bytes, elo: Elo) -> bool:
    """A lista veio, e vazia ([]): é diferente da resposta sem a lista (o formato que mudou), que continua suspeita."""
    import jmespath

    from .estrutura_site import json_tolerante
    return jmespath.search(elo.itens, json_tolerante(conteudo)) == []


class Falha(str):
    """A linha do relatório do elo que não abriu, com o que se precisa para ler aquele item depois (24/12/2026)."""
    endereco: str
    elo: int
    item: dict[str, Any]
    motivo: Exception


class Vazia(str):
    """31/12/2026: a linha do relatório da consulta que respondeu no formato certo e não tinha publicação no período, ou nenhuma do assunto."""


def percorrer(buscar: Callable[[str], Any], url: str, elos: list[Elo], relatorio: list[str] | None = None,
              campos: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Percorre a cadeia; um item cujo elo falha não derruba os outros (a falha vai ao relatório). campos: os do item cuja leitura é
    retomada no elo que tinha falhado (elos começa nele)."""
    relatorio = relatorio if relatorio is not None else []
    atuais: list[dict[str, Any]] = [{**(campos or {}), "_url": url}]
    for n, elo in enumerate(elos):
        proximos: list[dict[str, Any]] = []
        reconhecidos = 0
        for pai in atuais:
            endereco = pai["_url"] if n == 0 else formatar(elo.url or "", pai)
            corpo = {formatar(k, pai): formatar(v, pai) for k, v in elo.corpo.items()} if elo.corpo else None
            try:
                if elo.formato == "linhas" and elo.campos.get("de"):
                    # 08/11/2026 (DOE-GO): os registros dentro de um campo já lido (o texto de cada resultado da busca),
                    # sem baixar de novo — ex.: os avisos de chamamento no "conteudo" de cada página do diário
                    texto = str(pai.get(elo.campos["de"]) or "")
                    filhos = [{k: re.sub(r"\s+", " ", v or "").strip() for k, v in m.groupdict().items()}
                              for m in re.finditer(elo.itens, texto)][:elo.limite]
                    reconhecidos += len(filhos)
                    for f in filhos:
                        item = {**{k: v for k, v in pai.items() if k not in ("_url", elo.campos["de"])}, **f, "_url": pai["_url"]}
                        if all(re.search(rx, str(item.get(campo) or ""), re.I) for campo, rx in elo.filtro.items()):
                            proximos.append(item)
                    continue
                r = buscar(endereco, corpo) if corpo is not None else buscar(endereco)
                if elo.formato == "linhas":                         # registros de uma tabela: um padrão com grupos nomeados
                    from ..leitura import leitores
                    texto = leitores.padrao().ler(r.conteudo, endereco).texto
                    filhos = [{k: (v or "").strip() for k, v in m.groupdict().items()} for m in re.finditer(elo.itens, texto)][:elo.limite]
                elif elo.formato == "atos":
                    from ..leitura import leitores
                    from ..leitura.atos import recortar
                    texto = leitores.padrao().ler(r.conteudo, endereco).texto
                    loc = elo.campos.get("localidade")              # o padrão do nome que abre cada bloco (o município)
                    filhos = recortar(texto, elo.itens, localidade=loc) if elo.itens else recortar(texto, localidade=loc)
                    filhos = filhos[:elo.limite]
                    if not loc:                                     # 31/12/2026: o vazio apagava o município que a lista já trazia
                        filhos = [{k: v for k, v in x.items() if k != "localidade"} for x in filhos]
                else:
                    filhos = _itens_json(r.conteudo, elo) if elo.formato == "json" else _itens_html(r.conteudo, endereco, elo)
            except Exception as e:  # noqa: BLE001 — a cadeia segue com os outros itens; a falha fica registrada
                falha = Falha(f"elo {n + 1} ({endereco[:90]}): {type(e).__name__}: {str(e)[:150]}")
                falha.endereco, falha.elo, falha.item, falha.motivo = endereco, n, {k: v for k, v in pai.items() if k != "_url"}, e
                relatorio.append(falha)
                continue
            antes = len(proximos)
            for f in filhos:
                item = {**{k: v for k, v in pai.items() if k != "_url"}, **f, "_url": endereco}
                if all(re.search(rx, str(item.get(campo) or ""), re.I) for campo, rx in elo.filtro.items()):
                    proximos.append(item)
            if filhos and len(proximos) == antes:
                relatorio.append(Vazia(f"elo {n + 1}: {len(filhos)} publicação(ões) lida(s), nenhuma do assunto"))
            elif not filhos and elo.formato == "json" and _lista_vazia(r.conteudo, elo):
                relatorio.append(Vazia(f"elo {n + 1}: a consulta respondeu, sem publicação no período"))
        if atuais and not reconhecidos and elo.formato == "linhas" and elo.campos.get("de"):   # 02/01/2027: não é o mesmo que a consulta vazia
            relatorio.append(f"elo {n + 1}: {len(atuais)} texto(s) lido(s), nenhum registro reconhecido")
        atuais = proximos
    return atuais
