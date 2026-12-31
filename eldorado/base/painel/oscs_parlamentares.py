"""R102 (titular, 28/12/2026): «Quero que o Eldorado tenha informações suficientes para mapear onde cada parlamentar enviou emendas e para quais
entidades». A visão por parlamentar: para quais lugares e entidades mandou, quanto e em que ano.

As entidades saem dos recursos já publicados na ficha, sem contar duas vezes o mesmo dinheiro (`dup`). O que foi para prefeitura, fundo ou órgão
público entra só aqui, com o tipo de quem recebeu: nunca vira linha da lista de entidades (R100). Pago e só indicado nunca se somam (R45)."""

from __future__ import annotations

import gzip
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

PASTA = Path("verificacao/oscs")
DESDE = 2020  # os anos que o titular pediu para mapear; os anteriores ficam em «antes de 2020»
SEM_NOME = "Autor não informado na fonte"
PREFIXO = re.compile(r"^(emenda d[ao] vereador[a]? |deputad[oa] |dep\.? |estadual |federal |vereador[a]? )", re.I)
COLETIVO = re.compile(r"^(bancada|comiss|relator|secretaria|c[âa]mara municipal|com\.? )", re.I)
SEM = re.compile(r"n[ãa]o informad|^emendas parlamentares|^sem informa", re.I)
MINUSCULAS = {"de", "da", "do", "das", "dos", "e"}
# a mesma pessoa escrita de outro jeito na fonte: só grafia que não deixa dúvida
IGUAIS = {
    "daniel agrobon": "Daniel Agrobom",
    "francisco junior": "Francisco Jr.",
    "francisco jr": "Francisco Jr.",
    "gustavo gayer instituicao": "Gustavo Gayer",
    "zacharias callil": "Dr. Zacharias Calil",
    "zacharias kalill": "Dr. Zacharias Calil",
    "vanderlan cardoos": "Vanderlan Cardoso",
    "pedro pinheiro chaves": "Pedro Chaves",
    "thales barreto": "Talles Barreto",
    "paulo cezar": "Paulo Cezar Martins",
    "veter martins morais": "Veter Martins",
    "willian velosso": "Willian Veloso",
    "wilian veloso nota de": "Willian Veloso",
    "thialu raphael guiotti": "Thialu Guiotti",
    "heyler luiz leao": "Heyler Leão",
    "kleibe de morais": "Kleybe Morais",
    "wellingtn bessa": "Wellington Bessa",
    "wellington de bessa oliveira": "Wellington Bessa",
    "bessa": "Wellington Bessa",
    "alvaro": "Álvaro Guimarães",
    "sandes junior": "Sandes Júnior",
    "comissao de assuntos economicos - cae": "Comissão de Assuntos Econômicos",
    "comissao de des economico, ind. e comercio": "Comissão de Desenvolvimento Econômico, Indústria e Comércio",
    "comissao de desenvolvimento economico, industria e": "Comissão de Desenvolvimento Econômico, Indústria e Comércio",
    "comissao de mista de comb. a violencia contra a mulher": "Comissão Mista de Combate à Violência contra a Mulher",
    "comissao mista de combate a violencia contra a mul": "Comissão Mista de Combate à Violência contra a Mulher",
    "comissao de defesa dos direitos da mulher - cmulhe": "Comissão de Defesa dos Direitos da Mulher",
    "comissao de defesa dos direitos da mulher": "Comissão de Defesa dos Direitos da Mulher",
    "comissao de cultura - ccult": "Comissão de Cultura",
    "comissao de educacao - ce": "Comissão de Educação",
    "com. esporte": "Comissão de Esporte",
    "com. turismo": "Comissão de Turismo",
    "com. da saude": "Comissão de Saúde",
    "com. assuntos sociais": "Comissão de Assuntos Sociais",
    "comissao de assuntos sociais": "Comissão de Assuntos Sociais",
    "com. agricultura e reforma agraria": "Comissão de Agricultura e Reforma Agrária",
    "comissao de agricultura e reforma agraria - cra": "Comissão de Agricultura e Reforma Agrária",
    "com. agricultura pec abast d. rural": "Comissão de Agricultura, Pecuária, Abastecimento e Desenvolvimento Rural",
    "com. desenv regional e turismo": "Comissão de Desenvolvimento Regional e Turismo",
    "com. desenv. urbano": "Comissão de Desenvolvimento Urbano",
    "com. educacao, cultura e esporte": "Comissão de Educação, Cultura e Esporte",
    "com. integ nac des regional e da amazonia - cindra": "Comissão de Integração Nacional e Desenvolvimento Regional",
    "com. de integracao nacional e des. regional": "Comissão de Integração Nacional e Desenvolvimento Regional",
    "com. mista, plan.orc.e fiscalizacao": "Comissão Mista de Orçamento",
    "com. de previ., assis. soci, infan., adol. e famil": "Comissão de Previdência, Assistência Social, Infância, Adolescência e Família",
    "bancada do espirito santo": "Bancada do Espírito Santo",
    "bancada do parana": "Bancada do Paraná",
    "glaustin fokus": "Glaustin da Fokus",
    "ismael alexandrino": "Dr. Ismael Alexandrino",
    "vitor hugo": "Major Vitor Hugo",
    "luiz do carmo": "Luiz Carlos do Carmo",
    "antonio roberto otoni gomid": "Antônio Gomide",
    "emenda de relatoria": "Relator Geral",
}
SEM_MUNICIPIO = "Município não informado"
TIPO_DO_DIA = {"m": "prefeitura ou fundo municipal", "e": "órgão estadual", "s": "sindicato", "p": "empresa contratada", "x": "outro destino"}
CARGO_DA_FONTE = {
    "vereador": "vereador ou vereadora de Goiânia",
    "deputado estadual": "deputado ou deputada estadual",
    "deputado federal": "deputado ou deputada federal",
    "senador": "senador ou senadora",
}
CARGO = {"m": "vereador ou vereadora de Goiânia", "e": "deputado ou deputada estadual", "f": "deputado, deputada, senador ou senadora"}


def chave(t: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()).strip(" .")


def nome(autor: str) -> str:
    """O nome de quem mandou, sem o cargo na frente e com uma grafia só."""
    t = re.sub(r"\s+", " ", str(autor or "")).strip()
    if not t or SEM.search(t):
        return SEM_NOME
    while (n := PREFIXO.sub("", t)) != t:
        t = n
    if (k := chave(t)) in IGUAIS:
        return IGUAIS[k]
    if t.isupper():
        t = " ".join(p.lower() if i and p.lower() in MINUSCULAS else p.capitalize() for i, p in enumerate(t.split()))
    return t


def nomes(autor: str) -> list[str]:
    """Emenda de mais de um autor: um nome para cada um. A comissão e a bancada têm vírgula no nome e não se partem."""
    t = re.sub(r"\s*\(ex-.*$", "", str(autor or ""), flags=re.I)  # «Fulano (ex-parlamentar Beltrano, nos termos do art. …)»
    partes = [t] if COLETIVO.search(t) else re.split(r"\s*[;,]\s*", t)
    return list(dict.fromkeys(nome(p) for p in partes if p.strip())) or [SEM_NOME]


def ler(raiz: Path = Path(".")) -> list[dict[str, Any]]:
    """Os arquivos do que foi a órgão público, um por leitura. O mais novo de cada esfera e ano vale sozinho: nunca se soma um ano lido duas vezes."""
    v: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for f in sorted((raiz / PASTA).glob("destinos-emendas-*.json.gz")):
        d = json.loads(gzip.decompress(f.read_bytes()))
        g: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
        for x in d["linhas"]:
            r = dict(zip(d["campos"], x, strict=True))
            g[r["esfera"], r["ano"]].append(r)
        v.update(g)
    return [r for x in v.values() for r in x]


def ler_partidos(raiz: Path = Path(".")) -> dict[str, list[str]]:
    """O cargo e o partido mais recente na fonte (Câmara, Senado e TSE), pelo nome."""
    v: dict[str, list[str]] = {}
    for f in sorted((raiz / PASTA).glob("destinos-emendas-*.json.gz")):
        v.update({chave(nome(k)): x for k, x in (json.loads(gzip.decompress(f.read_bytes())).get("partidos") or {}).items()})
    return v


def novos_destinos(destinos: list[dict[str, Any]], outros: list[dict[str, Any]], raiz: Path) -> list[dict[str, Any]]:
    """R105: o que a leitura do dia pagou a prefeituras e a outros depois do levantamento: só o que passa do que já estava, por emenda e por quem recebeu."""
    if not outros:
        return destinos
    from .oscs_emendas import completar
    from .oscs_emendas import ler as bancos

    antes = bancos(raiz)
    depois, _ = completar(antes, {}, outros)
    mais = []
    for s, x in depois.items():
        for y, v in x["anos"].items():
            tinha = [len(e.get("pg", [])) for e in antes[s]["anos"].get(y, [])]  # a emenda nova vem no fim da lista
            for i, e in enumerate(v):
                for p in e.get("pg", [])[tinha[i] if i < len(tinha) else 0 :]:
                    mais.append(
                        {
                            "autor": e.get("a") or "",
                            "esfera": s,
                            "ano": int(str(p[0])[:4]),
                            "municipio": p[4],
                            "tipo": TIPO_DO_DIA[p[3]],
                            "quem": p[1],
                            "pago": p[5],
                            "falta": 0,
                        }
                    )
    return destinos + mais


def publicar(d: dict[str, Any], raiz: Path = Path("."), outros: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"oscs_parlamentares.json": montar(d, novos_destinos(ler(raiz), outros or [], raiz), ler_partidos(raiz))}


def montar(d: dict[str, Any], destinos: list[dict[str, Any]], partidos: dict[str, list[str]] | None = None) -> dict[str, Any]:
    from .oscs import FORA_DE_GOIAS, _letras, grafia_dos_municipios

    muns: dict[str, int] = {}
    ibge = grafia_dos_municipios()
    grafia = {chave(e["municipio"]): e["municipio"] for e in d.get("entidades") or []}
    pess: dict[str, dict[str, Any]] = {}
    quem: dict[str, int] = {}

    def lugar(m: str) -> int:
        return muns.setdefault(SEM_MUNICIPIO, len(muns)) if not m else muns.setdefault(ibge.get(_letras(m)) or grafia.get(chave(m), m), len(muns))

    def dono(n: str) -> dict[str, Any]:
        k = chave(n)
        tipo = "sem" if n == SEM_NOME else "grupo" if COLETIVO.search(n) else "pessoa"
        p = pess.setdefault(k, {"nome": n, "tipo": tipo, "osc": [], "pub": defaultdict(lambda: [0, 0])})
        if n != chave(n) and sum(ord(c) > 127 for c in n) > sum(ord(c) > 127 for c in p["nome"]):
            p["nome"] = n  # entre «Lucas Vergilio» e «Lucas Vergílio», fica a grafia com acento
        return p

    for e in d.get("entidades") or []:
        g: dict[tuple[str, int, str, int, str], list[float]] = {}
        for r in e.get("recursos") or []:
            if r.get("tipo") != "emenda" or r.get("dup") or r["situacao"] in ("não acatada", "não contemplada", "suplente"):
                continue
            ns, esf = nomes(r.get("autor") or r.get("origem") or ""), str(r.get("esfera") or "")[:1]
            pago = float(r.get("pago") or 0)
            falta = 0.0 if pago else float(r.get("empenhado") or r.get("destinado") or r.get("valor") or 0)
            # o Estado ou a União mandou à Prefeitura, que repassou: na conta do parlamentar, esse dinheiro já está no que foi à Prefeitura
            repasse = esf in "ef" and "goiania.go.gov.br" in str(r.get("fonte"))
            onde = r.get("mun") or (e["municipio"] if e["municipio"] != FORA_DE_GOIAS else "")
            for n in ns:
                if r.get("conf"):  # nunca aparece como certa
                    q = quem.setdefault(e["nome"] + " (a conferir)", len(quem))
                    k = (r.get("ano") or 0, esf, lugar(onde), "entidade achada só pelo nome, a conferir", q)
                    dono(n)["pub"][k][1] += falta
                    continue
                x = g.setdefault((n, r.get("ano") or 0, esf, 2 if repasse else int(len(ns) > 1), onde), [0, 0, 0])
                x[0] += pago
                x[1] += falta
                x[2] += 1
        for (n, ano, esf, junto, onde), v in g.items():
            dono(n)["osc"].append([ano, esf, e["cnpj"], lugar(onde), round(v[0]), round(v[1]), int(v[2]), junto])
    for r in destinos:
        for n in nomes(r["autor"]):
            x = dono(n)["pub"][r["ano"], r["esfera"], lugar(r["municipio"]), r["tipo"], quem.setdefault(r["quem"], len(quem))]
            x[0] += r["pago"]
            x[1] += r.get("falta") or 0
    tipos = sorted({k[3] for p in pess.values() for k in p["pub"]})
    linhas = [
        [
            p["nome"],
            p["tipo"],
            sorted(p["osc"], key=lambda x: (-x[0], -x[4], -x[5])),
            sorted(([a, s, m, tipos.index(t), q, round(v[0]), round(v[1])] for (a, s, m, t, q), v in p["pub"].items()), key=lambda x: (-x[0], -x[5], -x[6])),
            [CARGO_DA_FONTE.get(c[0], ""), c[1]] if p["tipo"] == "pessoa" and (c := (partidos or {}).get(chave(p["nome"]))) else [],
        ]
        for p in pess.values()
    ]
    linhas.sort(key=lambda p: (p[1] == "sem", -sum(x[4] for x in p[2] if not x[7]), p[0]))
    anos = sorted({x[0] for p in linhas for x in [*p[2], *p[3]] if x[0] >= DESDE})
    return {
        "anos": list(range(DESDE, max(anos, default=DESDE) + 1)),
        "cargos": CARGO,
        "municipios": list(muns),
        "sem_municipio": SEM_MUNICIPIO,
        "tipos": tipos,
        "quem": list(quem),
        "publico": {s: sorted({r["ano"] for r in destinos if r["esfera"] == s}) for s in sorted({r["esfera"] for r in destinos})},
        "linhas": linhas,
    }
