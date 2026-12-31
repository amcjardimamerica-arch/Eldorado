"""R115 (titular, 31/12/2026: «Veja no banco de dados os projetos ja feitos e comuns que podem ser executados pela maioria de associações para captação e
coloque pelo menos 50 opções de editais prontos para captar»).

    python -m eldorado.base.farol.feitos --raiz .

Cada projeto pronto de config/farol_gestao/feitos.json diz que palavras o reconhecem no levantamento das entidades de Goiás (`busca` e `fora`). Aqui elas são
procuradas no objeto de cada recurso PAGO e de cada plano de trabalho APROVADO de verificacao/oscs, e o que se acha vai para feitos_casos.json: quantos
recursos, de quantas entidades, a faixa de valores, quem pagou e até três exemplos com a fonte. Indicação sem pagamento não conta. O texto da fonte só é
mostrado quando não cita parlamentar, processo nem documento. A contagem é por palavra: é o tamanho do que já foi feito, não uma chance."""
from __future__ import annotations

import argparse
import gzip
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

PASTA, MODELOS, CASOS = Path("verificacao/oscs"), Path("config/farol_gestao/feitos.json"), Path("config/farol_gestao/feitos_casos.json")
TRANSFEREGOV = "https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos"
# fundações de universidade, hospitais, serviços sociais autônomos e conselhos de escola fazem o que uma associação comum não consegue repetir
FORA = re.compile(r"colegio|escola estadual|escola municipal|\besc(?:ola)? m(?:un)?\b|conselho escolar|"
                  r"caixa escolar|cepi\b|cmei|cepmg|fundacao de apoio a pesquisa|universidade|\bpuc\b|"
                  r"\bsesc\b|senac|senai|sebrae|fapeg|hospital|santa casa|associacao de combate ao cancer|"
                  r"sociedade goiana de cultura|fundacao tiradentes|sistema ocb")
CITA = re.compile(r"vereador|parlamenta|deputad|senador|cnpj|\bcpf\b|\bscc\b|\bepi\b|autoria|solicitacao|processo|empenho|"
                  r"inscrit|\d{5,}|\ufffd|\?\?|a cargo da|\b(?:dr|dra)\b", re.I)
MINIMO = 4      # menos entidades do que isto não mostra que o projeto é comum
PISO = 5000     # abaixo disto é resto de empenho, não um projeto


def chato(t: Any) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def _novo(raiz: Path, nome: str) -> Any:
    return json.loads(gzip.decompress(sorted((raiz / PASTA).glob(nome))[-1].read_bytes()))


def _se_houver(raiz: Path, nome: str) -> Any:
    f = raiz / PASTA / nome
    return json.loads(gzip.decompress(f.read_bytes())) if f.exists() else {}


def recursos(raiz: Path = Path(".")) -> tuple[list[dict[str, Any]], str]:
    """O que foi pago ou aprovado, com o objeto escrito: uma linha por recurso."""
    d = _novo(raiz, "oscs-go-*.json.gz")
    ent = {e["cnpj"]: e for e in d["entidades"]}
    saida: list[dict[str, Any]] = []
    visto: set[tuple[Any, ...]] = set()

    def poe(e: dict[str, Any], r: dict[str, Any]) -> None:
        valor = r.get("pago") or r.get("valor") or 0
        if r.get("situacao") != "pago" or len(r.get("objeto") or "") < 12:
            return
        visto.add((e["cnpj"], r.get("ano"), round(valor)))
        saida.append({"c": e["cnpj"], "quem": e["nome"], "onde": e["municipio"], "ano": r.get("ano"),
                      "valor": valor, "objeto": r["objeto"], "url": r.get("fonte") or "",
                      "pagou": f"emenda parlamentar {r.get('esfera')}" if r.get("especie") == "emenda parlamentar"
                      else str(r.get("orgao") or r.get("origem") or "")})

    for e in d["entidades"]:
        for r in e.get("recursos") or []:
            poe(e, r)
    # as leituras de toda semana (oscs_novos e oscs_planos) se juntam ao levantamento; o que já estava nele não conta de novo
    for r in [r for ls in (_se_houver(raiz, "recursos-novos.json.gz").get("por_fonte") or {}).values() for r in ls]:
        if r.get("cnpj") in ent and (r["cnpj"], r.get("ano"), round(r.get("pago") or r.get("valor") or 0)) not in visto:
            poe(ent[r["cnpj"]], r)
    novos = {p["id"]: p for p in _se_houver(raiz, "planos-novos.json.gz").get("planos") or []}
    antigos = [p for p in _novo(raiz, "planos-f-*.json.gz")["planos"] if p.get("id") not in novos]
    for p in [*antigos, *novos.values()]:
        if p.get("ap"):
            e = ent.get(p["c"]) or {}
            saida.append({"c": p["c"], "quem": e.get("nome") or str(p["nm"]).title(), "onde": e.get("municipio") or str(p["mu"]).title(),
                          "ano": p["a"], "valor": (p.get("v") or [0])[0], "objeto": p["ob"],
                          "pagou": "plano aprovado no governo federal", "url": TRANSFEREGOV})
    for x in saida:
        x["t"] = chato(x["objeto"])
    return [x for x in saida if x["valor"] >= PISO and not FORA.search(chato(x["quem"]))], str(d.get("levantado_em") or "")


def do_projeto(R: list[dict[str, Any]], busca: str, fora: str = "") -> list[dict[str, Any]]:
    """Os recursos que são desse tipo de projeto. O mesmo dinheiro lido em duas fontes conta uma vez."""
    b, f = re.compile(busca), re.compile(fora) if fora else None
    saida: list[dict[str, Any]] = []
    for x in sorted((x for x in R if b.search(x["t"]) and not (f and f.search(x["t"]))), key=lambda x: (-(x["ano"] or 0), x["quem"], -x["valor"])):
        if not any(y["c"] == x["c"] and abs((y["ano"] or 0) - (x["ano"] or 0)) <= 2 and abs(y["valor"] - x["valor"]) <= 0.12 * max(y["valor"], x["valor"])
                   for y in saida):
            saida.append(x)
    return saida


COMECO = re.compile(r"^(?:constitui objeto do presente[^,]{0,60}?,? ?(?:a |o )|"
                    r"(?:a definir|investimento(?: entidade privada| - entidade privada)?|custeio - entidade privada|observacao|"
                    r"[a-z]{3,8}(?: ?\d+)?|geral(?: \d+)?)\s*[-–:.]\s*|- ?|\d+ mil (?:para |de )?|"
                    r"(?:a presente parceria tem com ?o objeto|objeto da emenda)\s*(?:a |o )?|"
                    r"(?:destinação|destina|destinar) (?:de )?(?:recursos?|valores)(?: financeiros)?\s*"
                    r"(?:para|a|ao|à)?\s*(?=[a-z])|"
                    r"emenda (?:destinada |com objetivo )?(?:para |ao |à |a )(?:o |a )?(?=(?:custeio|aquisi|realiza|promo|investimento|viabilizar|"
                    r"ser aplicado|ampliação|execução|reforma|projeto|obra)))", re.I)
FIM = re.compile(r",? ?(?:em conformidade com|conforme (?:previsto|estabelecido|plano|o plano)|termo de (?:fomento|colaboração)|\(observação|inscrit).*$", re.I)


def frase(t: str) -> str:
    """O objeto como a fonte escreveu, sem a abertura e o fecho de formulário."""
    t = re.sub(r"\s+", " ", t).strip(" .-\"")
    for _ in range(4):
        t = COMECO.sub("", t).strip(" .-:\"")
    curto = FIM.sub("", t).strip(" .,-:\"")
    t = curto if len(curto) >= 24 else t
    if re.match(r"(?:o|a|os|as) (?!presente)", t, re.I) and not re.match(r"a (?:aquisição|presente|construção|conclusão|emenda)|o projeto", t, re.I):
        t = "Recurso para " + t[:1].lower() + t[1:]
    if sum(c.isupper() for c in t) > 0.6 * max(1, sum(c.isalpha() for c in t)):
        t = t.lower()
    t = t[:1].upper() + t[1:]
    return t if len(t) <= 170 else t[:170].rsplit(" ", 1)[0].rstrip(" ,;.") + "…"


def resumo(L: list[dict[str, Any]]) -> dict[str, Any] | None:
    ents = {x["c"] for x in L}
    if len(ents) < MINIMO:
        return None
    v = sorted(x["valor"] for x in L)
    q = lambda p: round(v[min(len(v) - 1, int(len(v) * p))])  # noqa: E731
    meio, usados, ex = q(0.5), set(), []
    bons = [x for x in L if (x["ano"] or 0) >= 2020 and not CITA.search(x["objeto"]) and 25 <= len(x["objeto"]) and "conselho gestor" not in chato(x["quem"])]
    grita = lambda t: sum(c.isupper() for c in t) > 0.4 * max(1, sum(c.isalpha() for c in t))  # noqa: E731
    antigos = [x for x in L if x not in bons and not CITA.search(x["objeto"]) and len(x["objeto"]) >= 25]
    perto = [(4, x) for x in sorted(bons, key=lambda x: (grita(x["objeto"]), -(x["ano"] or 0) // 3, abs(x["valor"] - meio), x["quem"]))]
    for faixa, x in perto + [(12, x) for x in antigos]:
        if x["c"] not in usados and len(ex) < 3 and meio / faixa <= x["valor"] <= faixa * meio and len(frase(x["objeto"])) >= 20 \
                and not re.search(r"presente$| \w$", frase(x["objeto"])):
            usados.add(x["c"])
            ex.append({**{k: x[k] for k in ("quem", "onde", "ano", "pagou", "url")}, "valor": round(x["valor"]), "objeto": frase(x["objeto"])})
    pag = Counter("emenda parlamentar" if x["pagou"].startswith("emenda") else "convênio ou termo com órgão público" for x in L)
    return {"recursos": len(L), "entidades": len(ents), "de": min(x["ano"] for x in L if x["ano"]), "ate": max(x["ano"] for x in L if x["ano"]),
            "faixa": [q(0.25), meio, q(0.75)], "menor": round(v[0]),
            "maior": round(v[-1]), "pagou": dict(pag.most_common()), "exemplos": ex}


def levantar(raiz: Path = Path(".")) -> dict[str, Any]:
    cfg = json.loads((raiz / MODELOS).read_text(encoding="utf-8"))
    R, dia = recursos(raiz)
    buscas = {m["id"]: (m["busca"], m.get("fora", "")) for m in cfg["modelos"]}
    buscas |= {k: (v[0], v[1] if len(v) > 1 else "") for k, v in cfg["busca_dos_outros"].items()}
    return {"o_que_e": "Gerado por eldorado/base/farol/feitos.py (R115): o que o levantamento das "
                       "entidades de Goiás mostra de cada tipo de projeto pronto. Não editar à mão.",
            "levantado_em": dia, "lidos": len(R), "entidades": len({x["c"] for x in R}),
            "casos": {k: r for k, (b, f) in buscas.items() if (r := resumo(do_projeto(R, b, f)))}}


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--raiz", default=".")
    raiz = Path(a.parse_args().raiz)
    d = levantar(raiz)
    (raiz / CASOS).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(d["casos"]), "tipos de projeto com casos, em", d["lidos"], "recursos de", d["entidades"], "entidades")


if __name__ == "__main__":
    main()
