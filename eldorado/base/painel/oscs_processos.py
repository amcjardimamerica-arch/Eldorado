"""R110 (titular, 31/12/2026): «Quero um repositório completo com todo o processo de aprovação dos recursos, sendo cada processo compactado para
armazenamento no drive e servir como banco de dados / O que ainda falta de todos os recursos levantados nos últimos 3 anos?».

Cada recurso é um processo de aprovação com seis peças: de onde veio o dinheiro, plano de trabalho, parecer, termo assinado, pagamento e contas. Aqui se
diz, recurso por recurso, qual peça já se tem, qual está fechada no SEI, qual a fonte não publica e qual ainda não chegou a hora; e a conta do que falta,
por ano e por quem paga. As peças achadas à mão ou nos diários oficiais ficam em `verificacao/oscs/pecas-*.json.gz` (a leitura mais nova vale); o resto
sai do que o Eldorado já lê sozinho, e por isso a conta muda sozinha quando entra plano, parecer ou pagamento novo."""

from __future__ import annotations

import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from . import oscs_sei

PASTA = Path("verificacao/oscs")
DESDE = 2020
PECAS = (("origem", "De onde veio o dinheiro"), ("plano", "Plano de trabalho"), ("parecer", "Parecer"), ("termo", "Termo assinado"),
         ("pagamento", "Pagamento"), ("contas", "Prestação de contas"))
ESTADOS = {"a": "temos", "p": "temos em parte", "f": "está no SEI", "n": "a fonte não publica", "c": "ainda não chegou a esta fase",
           "s": "não se aplica"}
# o recurso que sai por edital, patrocínio ou lista, sem termo com plano de trabalho próprio
SEM_TERMO = re.compile(r"aldir|rouanet|goyazes|arte e cultura|incentivo|paa,|cooperativa|doa[cç]|funda[cç][aã]o ou|^parceria$|^outro$|prêmio", re.I)
SEM_PECAS = ("PAA, alimentos", "fundo social de cooperativa de crédito", "doação", "outro", "parceria", "fundação ou instituto")
AUTOMATICO = "PDDE"
ASSINOU = {"pago", "empenhado", "termo publicado", "assinado"}
ABERTO = ASSINOU | {"aprovado", "publicado", "selecionado", "captado", "recebe alimentos"}


def digitos(t: Any) -> str:
    return re.sub(r"\D", "", str(t or ""))


def numeros(t: Any) -> set[str]:
    return {n for z in re.split(r"[,; ]+", str(t or "")) if len(n := digitos(z)) >= 10}


def ler(raiz: Path = Path(".")) -> dict[str, Any]:
    fs = sorted((raiz / PASTA).glob("pecas-*.json.gz"))
    d = json.loads(gzip.decompress(fs[-1].read_bytes())) if fs else {}
    for f in sorted((raiz / PASTA).glob("planos-ufg-*.json"))[-1:] if d else []:   # R135: o plano da emenda do Estado que o SEI da UFG abre
        u = json.loads(f.read_text(encoding="utf-8"))
        for k, v in u["pecas"].items():
            d["pecas"][k] = [*v, *(d["pecas"].get(k) or [])]
        d["motivos"] = [*(d.get("motivos") or []), [u["motivo"][0], u["motivo"][1].format(n=u["documentos"])]]
    return d


def _chave(cnpj: str, r: dict[str, Any]) -> tuple[Any, ...]:
    esp, esf = r.get("especie") or "", r.get("esfera") or "outra"
    if r.get("inst"):
        return ("instrumento", r["inst"])
    if r.get("em"):
        return ("emenda", r["em"], cnpj)
    if esp == "Lei Rouanet":
        return ("rouanet", r.get("fonte"), cnpj)
    if r.get("tipo") == "emenda":
        return (esf, r.get("mecanismo"), cnpj, r["ano"])
    if esp.startswith("educação"):                                     # as parcelas do ano são do mesmo convênio
        return (esf, esp, cnpj, r["ano"])
    return (esf, esp, r.get("origem") if esf != "municipal" else "", cnpj, r["ano"], (r.get("objeto") or "")[:80], r.get("processo"))


def agrupar(fichas: dict[str, Any], termos: dict[str, Any], emendas: dict[str, Any]) -> tuple[list[dict[str, Any]], list[Any]]:
    """Um processo por instrumento, por emenda e entidade ou por número de processo: o mesmo número na mesma entidade é um processo só, ainda que
    junte duas emendas ou um aditivo. O repasse automático às escolas (PDDE) não tem processo de aprovação e sai à parte."""
    juntos: dict[tuple[Any, ...], dict[str, Any]] = {}
    automaticos = []
    irmaos: list[tuple[str, dict[str, Any]]] = []
    for cnpj, f in fichas.items():
        for r in f.get("recursos") or []:
            if (r.get("ano") or 0) < DESDE:
                continue
            if r.get("dup"):                                            # a soma já conta esse dinheiro; o instrumento, com o plano, não se perde
                if r.get("inst"):
                    irmaos.append((cnpj, r))
                continue
            if AUTOMATICO in (r.get("especie") or ""):
                automaticos.append((cnpj, r))
                continue
            juntos.setdefault(_chave(cnpj, r), {"cn": cnpj, "esf": r.get("esfera") or "outra", "rec": []})["rec"].append(r)
    dono: dict[tuple[str, str], dict[str, Any]] = {}
    saem = []
    for p in juntos.values():
        cnpj = p["cn"]
        p["inst"] = next((r["inst"] for r in p["rec"] if r.get("inst")), None)
        p["pr"] = numeros((termos.get(p["inst"]) or {}).get("k")).union(*(numeros(r.get("processo")) for r in p["rec"]))
        for r in p["rec"]:                                              # o número que só está na folha da emenda
            e = emendas.get(r.get("em") or "") or {}
            meus = {n for g in e.get("pg") or [] if g[2] == cnpj and len(g) > 7 for n in numeros(g[7])}
            p["pr"] |= meus or (numeros(e["pr"][0]) if len(e.get("pr") or []) == 1 else set())
        alvo = next((q for n in sorted(p["pr"]) if (q := dono.get((cnpj, n))) and (not q["inst"] or not p["inst"] or q["inst"] == p["inst"])), None)
        if alvo is None:
            saem.append(alvo := p)
        else:
            alvo["rec"] += p["rec"]
            alvo["pr"] |= p["pr"]
            alvo["inst"] = alvo["inst"] or p["inst"]
        for n in p["pr"]:
            dono.setdefault((cnpj, n), alvo)
    _instrumentos(saem, irmaos, termos, emendas)
    for p in saem:
        rs = p["rec"]
        p["ano"], p["ems"] = min(r["ano"] for r in rs), sorted({r["em"] for r in rs if r.get("em") in emendas})
        p["sit"] = {r.get("situacao") for r in rs}
        p["pago"] = sum(r.get("pago") or (r.get("valor") or 0 if r.get("situacao") == "pago" else 0) or 0 for r in rs if not r.get("dup"))
        p["tipo"] = "emenda" if any(r["tipo"] == "emenda" for r in rs) else rs[0].get("especie") or rs[0]["tipo"]
        p["aberto"] = bool(p["inst"] or p["pr"] or p["pago"] > 0 or p["sit"] & ABERTO)
    return saem, automaticos


def _instrumentos(ps: list[dict[str, Any]], irmaos: list[tuple[str, dict[str, Any]]], termos: dict[str, Any], emendas: dict[str, Any]) -> None:
    """R112: o convênio cujo dinheiro já está contado por outra lista (a da emenda, a do pagamento) entra no processo dela, com o plano que tem; se
    não há com quem juntar, é um processo próprio. O valor segue contado uma vez só."""
    tem = {p["inst"] for p in ps}
    por: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in ps:
        por[p["cn"]].append(p)
    for cnpj, r in irmaos:
        if r["inst"] in tem:
            continue
        tem.add(r["inst"])
        livres = [p for p in por[cnpj] if not p["inst"] and p["esf"] == (r.get("esfera") or "outra")]
        da_emenda = [p for p in livres if any(str(z.get("cv")) == r["inst"] for x in p["rec"] for z in (emendas.get(x.get("em") or "") or {}).get("pl") or [])]
        valores = {r.get(k) for k in ("valor", "pago", "destinado")} - {None, 0}
        do_valor = [p for p in livres if any(abs(x["ano"] - r["ano"]) <= 1 and valores & {x.get(k) for k in ("valor", "pago", "destinado", "empenhado")}
                                             for x in p["rec"])]
        alvo = da_emenda[0] if da_emenda else do_valor[0] if len(do_valor) == 1 else None
        numero = numeros((termos.get(r["inst"]) or {}).get("k")) | numeros(r.get("processo"))
        if alvo is None:
            ps.append(alvo := {"cn": cnpj, "esf": r.get("esfera") or "outra", "rec": [r], "pr": set()})
            por[cnpj].append(alvo)
        else:
            alvo.setdefault("mesmo", []).append(r)
        alvo["inst"] = r["inst"]
        alvo["pr"] |= numero


def achadas(pecas: dict[str, Any], p: dict[str, Any]) -> list[Any]:
    """O que se achou fora das bases: [tipo, data, onde, endereço], pelo instrumento, pela emenda ou pelo número do processo."""
    ks = [f"i:{p['inst']}"] if p["inst"] else []
    ks += [f"e:{e}:{p['cn']}" for e in p["ems"]] + [f"p:{p['cn']}:{n}" for n in sorted(p["pr"])]
    ks += [] if p["ems"] else [f"v:{p['cn']}:{r['ano']}:{r.get('mecanismo')}:{int(r.get('valor') or 0)}" for r in p["rec"]]   # a emenda que a fonte não numera
    ks += [f"r:{m[1]}" for r in p["rec"] if r.get("especie") == "Lei Rouanet" and (m := re.search(r"projetos/(\w+)", r.get("fonte") or ""))]
    ks += [] if p["inst"] or p["ems"] or p["pr"] else [f"x:{p['cn']}:{p['ano']}:{p['tipo']}"]
    vis: dict[str, Any] = {}
    for k in ks:
        for x in pecas.get(k) or []:
            vis.setdefault(json.dumps(x), x)
    return sorted(vis.values(), key=lambda x: x[1])


def situar(p: dict[str, Any], termo: dict[str, Any] | None, plano: dict[str, Any] | None, citadas: bool, extra: list[Any]) -> str:
    """Seis letras, na ordem de PECAS. Nada é suposto: sem prova, a peça falta."""
    t, pl, tem, sit = termo or {}, plano or {}, {x[0] for x in extra}, p["sit"]
    fechado = "f" if p["esf"] in ("estadual", "municipal") and (p["pr"] or p["tipo"] == "emenda") else "n"
    pago = p["pago"] > 0 or "pago" in sit
    origem = "a" if p["ems"] or (t.get("sel") or ["nv"])[0] != "nv" or any((r.get("sel") or ["nv"])[0] != "nv" for r in p["rec"]) else "p"
    x = {"plano": "a" if pl or tem & {"plano", "projeto"} else "p" if t.get("m") or t.get("i") or "planoparte" in tem else fechado,
         "parecer": "a" if pl.get("pa") or "parecer" in tem else "p" if pl.get("h") or citadas or tem & {"projeto", "extrato", "autoriza"} else fechado,
         "termo": "a" if t.get("u") or tem & {"termo", "extrato"} else "p" if p["inst"] or "gestor" in tem else
                  "c" if not pago and not sit & ASSINOU and pl else fechado,
         "pagamento": "a" if pago else "p" if "empenhado" in sit else "c"}
    s = str((pl.get("ct") or {}).get("s") or t.get("s") or "")
    julgadas = any("contas" in str(z[1]) for z in pl.get("pa") or [])
    x["contas"] = ("c" if not pago or re.search(r"aguardando presta|em execu|assinad", s, re.I) else "a" if julgadas or "contas" in tem else
                   "p" if re.search(r"presta|inadimpl|conclu", s, re.I) else fechado)
    if SEM_TERMO.search(p["tipo"]) and not p["inst"]:
        falta = "s" if p["tipo"] in SEM_PECAS else "n"
        x = {k: falta if v in "fnc" else v for k, v in x.items()}
        if p["tipo"] == "Lei Rouanet":                              # quem aprova é a portaria do ministério: não há termo
            x["termo"] = "s"
    return "".join([origem, *(x[k] for k, _ in PECAS[1:])])


def resumo(codigo: str) -> str:
    """completo: plano, parecer, termo e pagamento; andamento: ainda não pago; parte: falta alguma; falta: só a origem e o pagamento."""
    plano, parecer, termo, pagamento, contas = codigo[1:]
    if (plano + parecer + termo).strip("s") == "":
        return "simples"
    if all(z in "as" for z in (plano, parecer, termo, pagamento)) and contas in "apcs":
        return "completo"
    tem = any(z in "ap" for z in (plano, parecer, termo))
    if pagamento != "a" and (plano == "a" or not tem):
        return "andamento"
    return "parte" if tem else "falta"


def bases(saida: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    planos = {p["nr"]: p for k, v in saida.items() if k.startswith("oscs_plano_") for p in v.values() if p.get("nr")}
    emendas = {f"{k[-10:-5]}/{e.get('c') or e['n']}": e for k, v in saida.items() if re.match(r"oscs_emendas_[efm]\d{4}", k) for e in v["emendas"]}
    return saida.get("oscs_termos.json") or {}, planos, emendas


def processos(saida: dict[str, Any], pecas: dict[str, Any], sei: dict[str, Any] | None = None) -> tuple[list[dict[str, Any]], list[Any]]:
    """Cada processo com as seis letras em `pz` e o que se achou em `pd`."""
    termos, planos, emendas = bases(saida)
    ps, automaticos = agrupar(saida["oscs_fichas.json"], termos, emendas)
    do_sei = oscs_sei.ligar(ps, sei or {})
    for i, p in enumerate(ps):
        citadas = any(len(g) > 12 and g[12] and g[2] == p["cn"] for e in p["ems"] for g in emendas[e].get("pg") or [])
        p["pd"] = achadas(pecas, p)
        if v := do_sei.get(i):                                         # R120: o plano entregue no SEI de Goiânia
            p["pd"] = [oscs_sei.peca(v), *p["pd"]]
        p["pz"] = situar(p, termos.get(p["inst"]), planos.get(p["inst"]), citadas, p["pd"])
        p["g"] = resumo(p["pz"])
    return ps, automaticos


def completar(saida: dict[str, Any], raiz: Path = Path(".")) -> dict[str, Any]:
    """Põe `pz` em cada recurso e publica a conta do que se tem e do que falta."""
    lido, sei = ler(raiz), oscs_sei.ler(raiz)
    ps, automaticos = processos(saida, lido.get("pecas") or {}, sei)
    conta: dict[tuple[int, str], Counter[str]] = defaultdict(Counter)
    valor: dict[tuple[int, str], Counter[str]] = defaultdict(Counter)
    for p in ps:
        k = (p["ano"], p["esf"])
        if not p["aberto"]:
            conta[k]["sem_processo"] += 1
            continue
        for r in p["rec"] + p.get("mesmo", []):
            r["pz"] = p["pz"]
            if p["pd"]:
                r["pd"] = p["pd"][:12]
        conta[k].update([p["g"], "total", *(f"{i}{c}" for i, c in enumerate(p["pz"]))])
        valor[k][p["g"]] += round(max(p["pago"], 0))
    return {"oscs_processos.json": {
        "lido_em": lido.get("lido_em"), "pecas": [n for _, n in PECAS], "estados": ESTADOS, "motivos": [*(lido.get("motivos") or []), *oscs_sei.motivo(sei)],
        "linhas": [[a, e, dict(c), dict(valor[a, e])] for (a, e), c in sorted(conta.items())],
        "automaticos": dict(sorted(Counter(r["ano"] for _, r in automaticos).items()))}}
