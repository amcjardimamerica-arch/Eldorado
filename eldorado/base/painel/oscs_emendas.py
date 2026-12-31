"""R105 (titular, 28/12/2026): «O endereçamento das emendas na LOA ou remanejamento deve ser indicado no sistema […] indique 100% das emendas
parlamentares que foram para OSCs. Emendas estaduais e federais que foram para municípios devem indicar o município enviado […] Quero um banco de
dados completo dos processos de aprovação das emendas».

O banco por emenda: o destino que a lei do orçamento deu, cada mudança de destino com a portaria e a data, os planos de trabalho e as propostas
com as etapas, os números de processo e cada pagamento, com quem recebeu e o município. A leitura fica em `processos-emendas-<e|f|m>-*.json.gz`
(uma por esfera, a mais nova vale) e o que o Eldorado lê sozinho depois dela entra por cima, sem repetir pagamento. O que a fonte não diz sai
como «a fonte não informa»: nada é adivinhado."""

from __future__ import annotations

import copy
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from .oscs import FORA_DE_GOIAS, grafia_dos_municipios, recebido
from .oscs_parlamentares import chave, nomes

PASTA = Path("verificacao/oscs")
ESFERAS = {"e": "estadual", "f": "federal", "m": "municipal"}
# quem recebe: a letra e o nome que a tela mostra
TIPOS = {
    "o": "entidade da lista",
    "m": "prefeitura ou fundo municipal",
    "e": "órgão estadual",
    "u": "órgão federal",
    "p": "empresa contratada",
    "s": "sindicato",
    "d": "a definir",
    "l": "texto da lei",
    "x": "outro destino",
}
PESSOAL = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\bCPF\b|[\w.+-]+@[\w-]+\.\w|\(\d{2}\)\s?9?\d{4}-?\d{4}", re.I)
NUM = re.compile(r"emenda (?:estadual|municipal) ([\d.]+)")
Banco = dict[str, dict[str, Any]]


def ler(raiz: Path = Path(".")) -> Banco:
    v: Banco = {}
    for esf in ESFERAS:
        f = sorted((raiz / PASTA).glob(f"processos-emendas-{esf}-*.json.gz"))
        if f:
            v[esf] = json.loads(gzip.decompress(f[-1].read_bytes()))
    return v


def _autor(t: Any) -> str:
    return chave(nomes(str(t or ""))[0])


class Indice:
    """Acha a emenda pela chave do recurso: `e:ano:número`, `p:ano:número`, `f:código` ou o empenho da Prefeitura (`m:número`)."""

    def __init__(self, b: Banco) -> None:
        self.e = {(s, y, x["n"]): x for s, d in b.items() for y, v in d["anos"].items() for x in v}
        self.cod = {x["c"]: (("f", y, x["n"]), x) for y, v in b.get("f", {}).get("anos", {}).items() for x in v if x.get("c")}
        self.emp: dict[str, tuple[tuple[str, str, str], dict[str, Any]]] = {}
        for k, x in self.e.items():
            if k[0] == "m":
                for p in [*x.get("pg", []), *x.get("em", [])]:
                    for z in re.findall(r"\d{12,}", str(p[6] if len(p) > 6 else "")):
                        self.emp[z] = (k, x)

    def acha(self, r: dict[str, Any]) -> tuple[tuple[str, str, str], dict[str, Any]] | None:
        for c in r.get("chaves") or ([r["chave"]] if r.get("chave") else []):
            s, _, resto = c.partition(":")
            if s == "f" and resto in self.cod:
                return self.cod[resto]
            if s == "m" and resto in self.emp:
                return self.emp[resto]
            if s in "ep":
                y, _, n = resto.partition(":")
                # a leitura do dia sabe só o ano do empenho: a emenda pode ser de até dois anos antes, e o autor é que decide
                for a in range(int(y), int(y) - 3, -1) if s == "e" else (int(y),):
                    k = ("e" if s == "e" else "m", str(a), n)
                    if k in self.e and (
                        s == "p" or _autor(self.e[k].get("a")) == _autor(r.get("autor")) or a == int(y) and "não informado" in str(r.get("autor"))
                    ):
                        return k, self.e[k]
        return None


def completar(b: Banco, d: dict[str, Any], outros: list[dict[str, Any]] | None = None) -> tuple[Banco, dict[str, int]]:
    """Os pagamentos que a leitura diária trouxe depois do banco: entram na emenda, uma vez só. Não altera o que recebe."""
    b, conta = copy.deepcopy(b), {"pagamentos": 0, "emendas": 0}
    ix = Indice(b)
    ja: dict[tuple[Any, ...], float] = defaultdict(float)
    for k, x in ix.e.items():
        for p in x.get("pg", []):
            ja[k, str(p[2])[:8]] += p[5]
    tem: dict[tuple[Any, ...], list[Any]] = {}
    linhas = [(e["cnpj"], e["nome"], e["municipio"], "o", r) for e in d.get("entidades") or [] for r in e.get("recursos") or []]
    # quem já aparece no banco leva o nome, o tipo e o município de lá; o novo, o município que o próprio nome diz
    visto = {p[2]: (p[1], p[4], p[3]) for x in ix.e.values() for p in x.get("pg", []) if p[2]} if outros else {}
    muns = sorted(((chave(m), m) for m in grafia_dos_municipios().values()), key=lambda t: -len(t[0]))
    for r in outros or []:
        no_nome = next((m for k, m in muns if chave(r["credor"]).endswith(" " + k)), "")
        linhas.append((r["cnpj"], *visto.get(r["cnpj"], (r["credor"].title(), no_nome, tipo_de(r["credor"]))), r))
    for cnpj, nome, mun, t, r in linhas:
        if (
            r.get("tipo") != "emenda"
            or r.get("dup")
            or not recebido(r)
            or (t == "o" and "goiania.go.gov.br" in str(r.get("fonte")) and str(r.get("esfera")) != "municipal")
        ):
            continue
        achou = ix.acha(r)
        if not achou:
            m = NUM.match(str(r.get("mecanismo")))
            c = next((c for c in r.get("chaves") or [r.get("chave") or ""] if c[:2] in ("e:", "f:")), "")
            esf = str(r.get("esfera"))[:1]
            ano = str(c.split(":")[1] if c.startswith("e:") else c[2:6] if c.startswith("f:") else r.get("ano") or "")
            if esf not in b or not ano.isdigit() or int(ano) <= max(map(int, b[esf]["anos"])):  # emenda antiga sem número na fonte: fica só na ficha
                continue
            n = c[2:] if esf == "f" else m[1].split(".")[0] if m and esf == "e" else m[1] if m else ""
            if not n:
                continue
            x = {"n": n, "a": r.get("autor") or "", "fl": 1, "pg": [], **({"c": n} if esf == "f" else {})}
            b[esf]["anos"].setdefault(ano, []).append(x)
            achou = ((esf, ano, n), x)
            ix.e[achou[0]] = x
            if esf == "f":
                ix.cod[n] = achou
            conta["emendas"] += 1
        g = tem.setdefault((achou[0], cnpj[:8]), [achou[1], cnpj, nome, mun, t, 0.0, ""])
        g[5] += recebido(r)
        g[6] = max(g[6], str(r.get("data") or r.get("ano") or ""))
    for (k, c8), (x, cnpj, nome, mun, t, v, quando) in tem.items():
        falta = round(v - ja[k, c8], 2)
        if falta > 1:
            x.setdefault("pg", []).append([quando, nome, cnpj, t, "Goiânia" if k[0] == "m" else mun if mun != FORA_DE_GOIAS else "", falta])
            conta["pagamentos"] += 1
    return b, conta


def tipo_de(nome: str) -> str:
    k = chave(nome)
    if re.search(r"\b(prefeitura|municipio|fundo municipal|fundo de saude|fms|fmas)\b", k):
        return "m"
    if re.search(r"\b(secretaria de estado|fundo estadual|estado de goias|policia)\b", k):
        return "e"
    if re.search(r"\bsindicato\b", k):
        return "s"
    return "p" if re.search(r"\b(ltda|eireli|epp|me|s/a|s\.a)\b", k) else "x"


def situacao(x: dict[str, Any], ano: int, hoje: int) -> str:
    """Em uma palavra: paga, paga em parte, empenhada, em análise, indicada, a definir ou sem pagamento na fonte."""
    pago = sum(p[5] for p in x.get("pg", []))
    dest = x.get("de") or x.get("lei") or []
    lei = sum(z[4] or 0 for z in dest)
    if pago:
        return "paga em parte" if x.get("em") or lei - pago > max(1, lei * 0.01) and not x.get("c") else "paga"
    if x.get("em"):
        return "empenhada"
    if x.get("pl") and ano >= hoje - 1:
        return "em análise"
    if dest and all(z[2] == "d" for z in dest):
        return "destino a definir"
    return "indicada" if ano >= hoje else "sem pagamento na fonte"


def publicar(d: dict[str, Any], raiz: Path = Path("."), outros: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    b = ler(raiz)
    if not b:
        return {}
    b, _ = completar(b, d, outros)
    hoje = int(d.get("ano_ref") or str(d.get("levantado_em") or "0")[:4])
    saida: dict[str, Any] = {}
    indice: dict[str, Any] = {"tipos": TIPOS, "lido_em": {s: x["lido_em"] for s, x in b.items()}, "fontes": {s: x["fonte"] for s, x in b.items()}, "anos": {}}
    for s, x in b.items():
        for y, v in sorted(x["anos"].items()):
            atos, passos = x.get("atos") or [], x.get("passos") or []
            ia: dict[int, int] = {}
            ip: dict[int, int] = {}
            v = copy.deepcopy(v)
            for e in v:
                e["s1"] = situacao(e, int(y), hoje)
                if "at0" in e or atos:
                    e["at0"] = ia.setdefault(e.get("at0", 0), len(ia)) if atos and not e.get("fl") else -1
                for m in e.get("mu", []):
                    m[1] = ia.setdefault(m[1], len(ia))
                for p in e.get("pl", []):
                    for h in p.get("h", []):
                        h[1] = ip.setdefault(h[1], len(ip))
            saida[f"oscs_emendas_{s}{y}.json"] = {
                "atos": [atos[i] for i in ia],
                "passos": [passos[i] for i in ip],
                "lei": (x.get("leis") or {}).get(y) or [],
                "emendas": v,
            }
            indice["anos"].setdefault(s, {})[y] = [
                len(v),
                round(sum(p[5] for e in v for p in e.get("pg", []) if not (len(p) > 9 and p[9]))),
                sum(any(p[3] == "o" for p in [*e.get("pg", []), *e.get("em", [])]) or any(z[2] == "o" for z in e.get("de") or e.get("lei") or []) for e in v),
                sum(bool(e.get("mu")) for e in v),
            ]
    return {"oscs_emendas.json": indice, **saida}


def ligar(b: Banco) -> Any:
    """De um recurso da ficha à emenda: «e2024/1000», ou vazio."""
    ix = Indice(b)

    def f(r: dict[str, Any]) -> str:
        a = ix.acha(r) if r.get("tipo") == "emenda" else None
        return f"{a[0][0]}{a[0][1]}/{a[1].get('c') or a[0][2]}" if a else ""

    return f


def pessoal(b: Banco) -> list[str]:
    """O que nunca pode ir ao repositório: CPF, e-mail e telefone no meio do texto."""
    t = [f"{s}{y}/{x['n']}" for s, d in b.items() for y, v in d["anos"].items() for x in v if PESSOAL.search(json.dumps(x, ensure_ascii=False))]
    return t + [p for d in b.values() for p in d.get("passos") or [] if PESSOAL.search(p)]
