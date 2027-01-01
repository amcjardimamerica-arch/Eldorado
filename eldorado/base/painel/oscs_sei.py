"""R120 (titular, 27 e 31/12/2026): «Quero nome completo do presidente e todos dados declarados no plano de trabalho / O Eldorado deve ser um sistema
completo» e «Quero um repositório completo com todo o processo de aprovação dos recursos».

Os planos de trabalho que as entidades entregaram no SEI da Prefeitura de Goiânia, lidos na pesquisa pública: telefone, e-mail, WhatsApp, quem dirige, objeto,
valor, emenda e processo. Cada plano é ligado ao processo do recurso pelo número do processo e o CNPJ, ou pela emenda e o CNPJ. O que o documento não diz fica
em branco: plano sem CNPJ não entra em ficha de ninguém e nada é completado por suposição. CPF, conta, moradia e contato de gabinete não vêm no arquivo."""

from __future__ import annotations

import gzip
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

PASTA = Path("verificacao/oscs")
FONTE = "SEI da Prefeitura de Goiânia"
MOTIVO = ("Goiânia", "{n} planos de trabalho lidos no SEI da Prefeitura, quase todos de 2026; {m} vieram da busca de 01/01/2027. Em outros {s} processos o SEI "
          "só abre o formulário em branco ou o pedido de prorrogação, e em {o} o plano é de outra entidade. Nos demais, o SEI mostra o processo e não abre o "
          "plano, ou a parceria não traz o número.")
SEM_CARGO = "Dirigente da entidade"


def ler(raiz: Path = Path(".")) -> dict[str, Any]:
    fs = sorted((raiz / PASTA).glob("sei-goiania-*.json.gz"))
    d = json.loads(gzip.decompress(fs[-1].read_bytes())) if fs else {}
    for f in sorted((raiz / PASTA).glob("planos-goiania-*.json"))[-1:] if d else []:   # R138: a segunda busca soma e não troca nada do que já havia
        u = json.loads(f.read_text(encoding="utf-8"))
        tem = {(p["p"], p["n"]): p for p in d["planos"]}
        novos = [p for p in u["planos"] if (p["p"], p["n"]) not in tem]
        for p in u["planos"]:                                          # o que a primeira leitura pôs no CNPJ do fundo ou de um parceiro volta a quem entregou
            tem.get((p["p"], p["n"]), p)["c"] = p["c"]
        d["planos"] += novos
        d["documentos"] += len(novos)
        d["segunda"] = {"m": u["documentos"], "s": u["sem_plano"], "o": u["de_outra"]}
        for k in ("contatos", "presidentes"):
            d[k] = {**u[k], **d[k]}
    return d


def motivo(d: dict[str, Any]) -> list[list[str]]:
    return [[MOTIVO[0], MOTIVO[1].format(n=f"{d['documentos']:,}".replace(",", "."), **(d.get("segunda") or {"m": 0, "s": 0, "o": 0}))]] if d else []


def _letras(s: Any) -> list[str]:
    t = unicodedata.normalize("NFD", str(s or "").lower()).encode("ascii", "ignore").decode()
    return [w for w in re.findall(r"[a-z]+", t) if w not in ("da", "de", "do", "das", "dos", "e")]


def mesma_pessoa(a: Any, b: Any) -> bool:
    """O nome abreviado ou sem um sobrenome é a mesma pessoa; primeiro nome diferente, não."""
    x, y = _letras(a), _letras(b)
    return bool(x and y) and x[0] == y[0] and (set(x) <= set(y) or set(y) <= set(x) or len(set(x) & set(y)) >= 3)


def presidente(velho: dict[str, Any] | None, novo: dict[str, Any]) -> dict[str, Any]:
    """Vale o documento mais novo. O nome da Receita que não bate continua ao lado, a conferir."""
    v = velho or {}
    if v and v.get("origem") != "Receita Federal" and str(v.get("data") or "") > novo["data"]:
        return v
    p = {**novo, "origem": "documento da emenda", "ano": int(novo["data"][:4])}
    if p.get("cargo") == SEM_CARGO and v.get("cargo") and mesma_pessoa(v["nome"], p["nome"]):   # a mesma pessoa, com o cargo que a outra fonte diz
        p["cargo"] = v["cargo"]
    receita = {k: v[k] for k in ("nome", "data") if v.get(k)} if v.get("origem") == "Receita Federal" else v.get("receita")
    if receita and not mesma_pessoa(receita["nome"], novo["nome"]):
        p["receita"] = receita
    return p


def completar_fichas(ents: list[dict[str, Any]], d: dict[str, Any]) -> None:
    """O contato e o dirigente do plano mais novo entram na ficha; o que já havia fica, e o que é novo soma."""
    por, raiz = defaultdict(list), defaultdict(list)
    for e in ents:
        raiz[e["cnpj"][:8]].append(e["cnpj"])
    for p in d.get("planos") or []:
        if c := p.get("c"):                                            # a filial que não está na lista é a mesma entidade da matriz
            por[c if c in raiz[c[:8]] or len(raiz[c[:8]]) != 1 else raiz[c[:8]][0]].append(p)
    for e in ents:
        c = e["cnpj"]
        if novo := (d.get("presidentes") or {}).get(c):
            e["presidente"] = presidente(e.get("presidente"), novo)
        if x := (d.get("contatos") or {}).get(c):
            v = e.get("declarado") or {}
            base, soma = (x, v) if str(v.get("data") or "") <= x["data"] else (v, x)
            e["declarado"] = {**{k: z for k, z in soma.items() if k == "endereco"}, **base,
                              **{k: u for k in ("telefones", "whatsapp", "emails") if (u := list(dict.fromkeys([*(base.get(k) or []), *(soma.get(k) or [])])))}}
        if por[c]:
            e["planos_sei"] = versoes(por[c])


def versoes(ps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Um por processo e emenda, com o plano mais novo; quantas versões foram entregues fica escrito."""
    g: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for p in ps:
        g[p["p"], p.get("em") or ""].append(p)
    saida = []
    for v in g.values():
        v.sort(key=lambda p: (p["d"], int(p["n"])))
        x: dict[str, Any] = {}
        for p in v:                                                    # a versão nova que não repete o valor ou o objeto não apaga o que a anterior disse
            x.update({k: z for k, z in p.items() if k != "c"})
        saida.append({**x, **({"vs": len(v)} if len(v) > 1 else {})})
    return sorted(saida, key=lambda p: p["d"], reverse=True)


def ligar(ps: list[dict[str, Any]], d: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    """Posição do processo -> os planos dele. Número do processo e CNPJ; sem CNPJ no documento, só quando o número é de uma entidade só; ou emenda e CNPJ."""
    numero, emenda = defaultdict(list), defaultdict(list)
    for i, p in enumerate(ps):
        for n in p["pr"]:
            numero[n].append(i)
        for e in p["ems"]:
            emenda[e, p["cn"][:8]].append(i)
    saida: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for x in d.get("planos") or []:
        c, q = (x.get("c") or "")[:8], numero.get(re.sub(r"\D", "", x["p"]), [])
        alvo = [i for i in q if ps[i]["cn"][:8] == c] if c else q if len({ps[i]["cn"] for i in q}) == 1 else []
        if not alvo and c and x.get("em") and "Municipal" in str(x.get("t")):
            alvo = emenda.get((f"m{x['p'][:2] and '20' + x['p'][:2]}/{x['em'].lstrip('0')}", c), [])
        for i in alvo:
            saida[i].append(x)
    return saida


def peca(v: list[dict[str, Any]]) -> list[str]:
    x = max(v, key=lambda p: (p["d"], int(p["n"])))
    return ["plano", x["d"], f"{FONTE}, documento nº {x['n']}, processo {x['p']}" + (f", a mais nova de {len(v)} versões" if len(v) > 1 else ""), ""]
