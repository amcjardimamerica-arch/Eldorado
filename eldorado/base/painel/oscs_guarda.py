"""R122 (31/12/2026): conta bancária, agência, chave Pix, CPF, RG e endereço residencial nunca vão ao site. Duas barreiras, para tudo o que sai das
entidades de Goiás: `limpar` tira o trecho de qualquer texto livre, venha de que fonte vier; `conferir` lê o que vai ser publicado e, se ainda sobrar um
desses dados, para a publicação em vez de deixar passar."""

from __future__ import annotations

import re
from collections.abc import Iterator
from functools import lru_cache
from typing import Any

TIRADO = "[retirado]"
_N = r"(?:n(?:[º°o.]{1,2}|[uú]mero|r\.?)?)?"                     # nº, n., no, número
_S = r"[\s:.;,|–—-]{0,4}"
_ANO = r"(?!(?:19|20)\d\d(?![\d.-]))"
_NUM = _ANO + r"\d(?:[ .\-–]?\d){3,13}(?:[ ]?[-–][ ]?[\dxX])?"   # quatro dígitos ou mais: nem ano nem mês
_BANCO = (r"(?:banco (?:do brasil|cooperativo|bradesco|ita[uú]|santander|inter|sicoob|sicredi)|bradesco|ita[uú]|santander|sicoob|sicredi|nubank"
          r"|caixa econ[oô]mica(?: federal)?|cef)")
_CONTA = r"(?:conta(?:[ -](?:corrente|poupan[çc]a|banc[áa]ria|espec[íi]fica))?|c/[cp]|c\.\s?c\.?|poupan[çc]a|cta\b\.?)"
_UNIDADES = r"(?:zero|um|dois|tr[êe]s|quatro|cinco|seis|sete|oito|nove|meia)"
_CASA = r"(?:rua|r\.|av\.?|avenida|alameda|travessa|quadra|qd\.?|condom[íi]nio|apto?\.?|casa)"
_SEGUE = r"(?:[,;]\s*(?:casa|lote|lt|apto?|apartamento|quadra|qd|bloco|bl|n[º°]?)\b\.?\s*[\w-]+)*(?:[,;]\s*(?:setor|jardim|bairro|vila|parque)\s[^,;.]{2,30})?"
_BRUTAS: tuple[tuple[str, str], ...] = (
    ("conta bancária", rf"(?<![\w/.])(?:ag[êe]ncia|ag\b\.?|{_CONTA}){_S}{_N}{_S}(?<!\d){_NUM}"),
    ("conta bancária", rf"\b{_BANCO}\b(?:\s+s[./]?\s?a\.?)?[^\d\w(]{{0,6}}{_N}{_S}{_ANO}\d{{3,5}}(?:-[\dx])?[ /|,;]{{1,4}}\d[\d.]{{3,}}-?[\dx]?"),
    ("conta bancária", rf"\b\d{{3,5}}(?:-[\dx])?\s+\d[\d.]{{3,}}-[\dx]\s+(?:{_CONTA})"),
    ("conta bancária", rf"\b(?:ag[êe]ncia|{_CONTA}){_S}{_N}{_S}{_UNIDADES}(?:[ ,-]+{_UNIDADES}){{2,}}"),
    ("chave Pix", r"\b(?:chave\s+)?pix\b\s*(?:\((?:cnpj|cpf|e-?mail|telefone|celular)\))?\s*[:=–-]\s*[\w.+@()/-]{5,}|\bchave\s+pix\b[^.;]{0,20}\d{5,}"),
    ("CPF", r"\bc\.?\s?p\.?\s?f\b\.?(?:\s?/\s?mf)?[^\d\[.;]{0,20}\d[\d .\-–]{8,16}\d"),
    ("RG", r"\b(?:r\.\s?g\.?|rg|c[ée]dula de identidade|carteira de identidade|identidade n[º°o.]{1,2})(?![\w/])[^\d\[.;]{0,15}\d[\d .\-–]{4,14}\d"),
    ("endereço residencial", rf"\b(?:resid(?:ente|e|ência)|domiciliad[oa]|moradora?)\b[^.;\d]{{0,30}}?(?:\b(?:na|no|à|a|em)\s+)?\b{_CASA}[\s.]+[\w.ºª°-]+"
                             rf"[^.;]{{0,40}}?\d+{_SEGUE}"),
)
REGRAS = tuple((n, re.compile(r, re.I)) for n, r in _BRUTAS)
_CPF = re.compile(r"(?<![\d.,/\-–])\d{3}([ .]{0,2})\d{3}[ .]{0,2}\d{3}\s?([-–./ ]?)\s?\d{2}(?![\d/]|[.\-–]\d)")
# os campos que são endereço ou número público por natureza: não são texto livre
LIVRES = ("u", "url", "fonte", "site", "pagina", "cnpj", "cn", "processo", "processos", "chaves")


def cpf_valido(s: str) -> bool:
    d = re.sub(r"\D", "", s)
    if len(d) != 11 or len(set(d)) == 1:
        return False
    return all((sum(int(a) * (n + 1 - i) for i, a in enumerate(d[:n])) * 10 % 11) % 10 == int(d[n]) for n in (9, 10))


def _cpfs(t: str) -> Iterator[re.Match[str]]:
    """Só o número escrito como CPF, com ponto, espaço ou traço: onze dígitos corridos podem ser telefone, emenda ou processo."""
    return (m for m in _CPF.finditer(t) if (m[1] or m[2]) and cpf_valido(m[0]))


# a leitura barata antes da cara: sem uma destas palavras, só o CPF escrito por extenso interessa
_PISTAS = ("pix", "agênc", "agenc", "ag.", "ag ", "ag:", "conta", "c/c", "c/p", "c.c", "c. c", "c.p", "c. p", "poupan", "cta", "cpf", "rg", "r.g",
           "r. g", "identidade", "resid", "domicil", "morador", "banco", "brades", "itau", "itaú", "santander",
           "sico", "sicredi", "nubank", "caixa econ", "cef")


@lru_cache(maxsize=None)
def achar(t: str) -> tuple[tuple[str, int, int], ...]:
    """(o que é, começo, fim) de cada dado que não pode sair."""
    b = t.lower()
    regras = [(n, m.start(), m.end()) for n, rx in REGRAS for m in rx.finditer(t)] if any(p in b for p in _PISTAS) else []
    return (*regras, *(("CPF", m.start(), m.end()) for m in _cpfs(t)))


def limpar(t: Any) -> Any:
    if not isinstance(t, str):
        return t
    for _, a, b in sorted(achar(t), key=lambda x: -x[1]):
        t = t[:a] + TIRADO + t[b:]
    return t


def textos(x: Any, onde: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(x, str):
        if len(x) > 7:
            yield onde, x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in LIVRES:
                yield from textos(v, f"{onde}/{k}")
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from textos(v, onde)


def limpar_tudo(x: Any) -> Any:
    """O mesmo dado, com o trecho proibido fora de todo texto livre."""
    if isinstance(x, str):
        return limpar(x) if len(x) > 7 else x
    if isinstance(x, dict):
        return {k: v if k in LIVRES else limpar_tudo(v) for k, v in x.items()}
    return [limpar_tudo(v) for v in x] if isinstance(x, (list, tuple)) else x


class DadoProibido(ValueError):
    """Conta, Pix, CPF, RG ou moradia no que ia ser publicado. A mensagem diz onde e o que é, nunca o número."""


def conferir(saida: dict[str, Any]) -> None:
    faltas = [f"{arq}{onde[:80]}: {n}" for arq, x in saida.items() for onde, t in textos(x) for n, _, _ in achar(t)]
    if faltas:
        raise DadoProibido(f"publicação parada, {len(faltas)} dado(s) proibido(s): " + "; ".join(sorted(set(faltas))[:12]))
