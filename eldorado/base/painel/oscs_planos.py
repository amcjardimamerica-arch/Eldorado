"""Os planos de trabalho federais das entidades de Goiás, inteiros, das tabelas abertas do Transferegov (R106, titular, 29/12/2026: «para que nas proximas
emendas e prestações de contas seja tido um histórico para tomada de deciões pelo sistema»).

    python -m eldorado.base.painel.oscs_planos --raiz .

O levantamento de verificacao/oscs/planos-f-AAAA-MM-DD.json.gz não muda. Toda segunda-feira as tabelas são lidas de novo e o plano que é novo, ou que
mudou (aprovou, recebeu, prorrogou, prestou contas), vai para planos-novos.json.gz e entra no lugar do antigo na publicação seguinte. CPF, RG, conta,
telefone e e-mail citados no texto não são gravados: o repositório é público. Os pareceres não estão nas tabelas; os já lidos continuam no plano."""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from .oscs_biblioteca import NOVOS, PASTA, ler, pessoal
from .oscs_novos import FUSO, baixar

ORIGEM = "https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/"
FONTE = {
    "nome": "Dados abertos do Transferegov: propostas, justificativas, metas, etapas, itens, cronograma, aditivos e histórico",
    "url": "https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos",
}
OSC = re.compile(r"sociedade civil|privad|associa|funda", re.I)
DOC = re.compile(
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|\(?\b\d{2}\)?[ .-]?9?\d{4}[ .-]\d{4}(?!\d)|\(\d{2}\)\s?9?\d{8}(?!\d)|\b\d{3}\.?\d{3}\.?\d{3}-\d{2}\b|"
    r"\bCPF\b[^.;\n]{0,12}[\dX*][\dX*.\-/ ]{8,}|\b(?:RG|C\.?I\.?|carteira de identidade|c[ée]dula)\b[^.;\n]{0,14}\d[\d.\-/ ]{4,}"
    r"(?:\s*[-/]?\s*(?:SSP|DGPC|PC|SPTC)[^,.;\n]{0,8})?|\b(?:conta(?: corrente)?|ag[êe]ncia|c/c|ag\.)\s*(?:n[ºo°.]*)?\s*:?\s*\d[\d.\-/xX]{2,}",
    re.I,
)
TEXTOS = (
    ("car", "CARACTERIZACAO_INTERESSES_RECI"),
    ("pub", "PUBLICO_ALVO"),
    ("pro", "PROBLEMA_A_SER_RESOLVIDO"),
    ("res", "RESULTADOS_ESPERADOS"),
    ("rel", "RELACAO_PROPOSTA_OBJETIVOS_PRO"),
    ("cap", "CAPACIDADE_TECNICA"),
    ("jus", "JUSTIFICATIVA"),
)
VALORES = ("VL_GLOBAL_CONV", "VL_REPASSE_CONV", "VL_CONTRAPARTIDA_CONV", "VL_EMPENHADO_CONV", "VL_DESEMBOLSADO_CONV")
LIDO_A_PARTE = ("imp", "apr", "ob", "ex")  # vêm da página da prestação de contas, não das tabelas
Linha = dict[str, str]


def limpo(t: Any) -> str:
    """O texto sem espaço à toa e sem documento, conta, telefone ou e-mail de pessoa."""
    s = re.sub(r"[ \t\r\xa0]+", " ", str(t or "")).replace("\x00", "")
    return DOC.sub("[retirado]", re.sub(r"\n\s*\n+", "\n", s).strip())


def valor(v: Any) -> float:
    s = str(v or "").strip()
    x = float(s.replace(".", "").replace(",", ".") if "," in s else s or 0)
    return int(x) if x == int(x) else round(x, 2)


def dia(v: Any) -> str:
    s = str(v or "")
    if m := re.match(r"(\d\d)/(\d\d)/(\d{4})", s):
        return f"{m[3]}-{m[2]}-{m[1]}"
    return s[:10] if re.match(r"\d{4}-\d\d-\d\d", s) else ""


def tabela(nome: str, pega: Callable[[str], bytes]) -> Iterator[Linha]:
    csv.field_size_limit(10**8)
    with zipfile.ZipFile(io.BytesIO(pega(f"{ORIGEM}siconv_{nome}.zip"))) as z, z.open(z.namelist()[0]) as f:
        r = csv.reader(io.TextIOWrapper(f, "utf-8", errors="replace", newline=""), delimiter=";")
        cab = [c.strip().strip("\ufeff").upper() for c in next(r)]
        for li in r:
            if len(li) >= len(cab) - 2:
                yield dict(zip(cab, li, strict=False))


def montar(t: Callable[[str], Iterator[Linha]]) -> dict[str, Any]:
    """Todos os planos das entidades de Goiás que as tabelas trazem. `t` entrega as linhas de uma tabela pelo nome."""
    props = [x for x in t("proposta") if x["UF_PROPONENTE"] == "GO" and OSC.search(x["NATUREZA_JURIDICA"])]
    if not props:
        raise ValueError("a tabela de propostas não trouxe nenhuma entidade de Goiás")
    ids = {x["ID_PROPOSTA"] for x in props}

    def por(nome: str, chave: str, quais: set[str]) -> dict[str, list[Linha]]:
        g: dict[str, list[Linha]] = defaultdict(list)
        for x in t(nome):
            if x[chave] in quais:
                g[x[chave]].append(x)
        return g

    conv = {k: v[-1] for k, v in por("convenio", "ID_PROPOSTA", ids).items()}
    nrs = {c["NR_CONVENIO"] for c in conv.values()}
    just = {k: v[-1] for k, v in por("justificativas_proposta", "ID_PROPOSTA", ids).items()}
    hist, itens, metas, emen, prog, cron = (
        por(n, "ID_PROPOSTA", ids)
        for n in ("historico_situacao", "plano_aplicacao_detalhado", "meta_crono_fisico", "emenda", "programa_proposta", "cronograma_desembolso")
    )
    adit, alte, pror, dese = (por(n, "NR_CONVENIO", nrs) for n in ("termo_aditivo", "solicitacao_alteracao", "prorroga_oficio", "desembolso"))
    etap = por("etapa_crono_fisico", "ID_META", {m["ID_META"] for v in metas.values() for m in v})
    usados = {v[0]["ID_PROGRAMA"] for v in prog.values()}
    nomes = {x["ID_PROGRAMA"]: x["NOME_PROGRAMA"] for x in t("programa") if x["ID_PROGRAMA"] in usados}
    sit = sorted({x["HISTORICO_SIT"] for v in hist.values() for x in v})
    nat = [k for k, _ in Counter(x["NATUREZA_DESPESA"] for v in itens.values() for x in v).most_common()]
    planos = []
    for p in props:
        i = p["ID_PROPOSTA"]
        c, h, j = conv.get(i, {}), _historico(hist.get(i, []), sit), just.get(i, {})
        nr = c.get("NR_CONVENIO", "")
        ap = any(sit[b] == "PLANO_TRABALHO_APROVADO" for _, b in h) or p["SIT_PROPOSTA"] == "Proposta/Plano de Trabalho Aprovados"
        x: dict[str, Any] = {
            "id": i, "np": p["NR_PROPOSTA"], "nr": nr, "c": p["IDENTIF_PROPONENTE"], "nm": p["NM_PROPONENTE"],
            "mu": p["MUNIC_PROPONENTE"], "a": int(p["ANO_PROP"]), "d": dia(p["DIA_PROPOSTA"]),
            "og": p["DESC_ORGAO"] or p["DESC_ORGAO_SUP"], "os": p["DESC_ORGAO_SUP"], "md": p["MODALIDADE"],
            "ob": limpo(p["OBJETO_PROPOSTA"]),
            "v": [valor(p[k]) for k in ("VL_GLOBAL_PROP", "VL_REPASSE_PROP", "VL_CONTRAPARTIDA_PROP")],
            "vg": [dia(p["DIA_INIC_VIGENCIA_PROPOSTA"]), dia(p["DIA_FIM_VIGENCIA_PROPOSTA"])], "sp": p["SIT_PROPOSTA"], "ap": int(ap), "h": h,
        }  # fmt: skip
        if nr:
            x["ct"] = {
                "s": c["SIT_CONVENIO"], "pr": c["NR_PROCESSO"], "as": dia(c["DIA_ASSIN_CONV"]),
                "vg": [dia(c[k]) for k in ("DIA_INIC_VIGENC_CONV", "DIA_FIM_VIGENC_CONV", "DIA_FIM_VIGENC_ORIGINAL_CONV")],
                "lc": dia(c["DIA_LIMITE_PREST_CONTAS"]), "dp": valor(c["DIAS_PREST_CONTAS"]), "v": [valor(c[k]) for k in VALORES],
                "dv": valor(c["VL_SALDO_REMAN_TESOURO"]), "np": len(pror.get(nr, [])), "sub": c["SUBSITUACAO_CONV"],
            }  # fmt: skip
        x["ds"] = sorted([dia(z["DATA_DESEMBOLSO"]), valor(z["VL_DESEMBOLSADO"])] for z in dese.get(nr, []))
        x["em"] = [[z["NOME_PARLAMENTAR"], z["NR_EMENDA"], valor(z["VALOR_REPASSE_PROPOSTA_EMENDA"])] for z in emen.get(i, [])]
        x["pg"] = nomes.get(prog[i][0]["ID_PROGRAMA"], "") if prog.get(i) else ""
        ju = {a: limpo(j.get(b)) for a, b in TEXTOS}
        x["ju"] = {a: s if ap else s[:700] for a, s in ju.items() if len(s) > 3 and (ap or a in ("pub", "pro", "res", "jus"))}
        x["ta"] = [
            [z["NUMERO_TA"], z["TIPO_TA"], dia(z["DT_ASSINATURA_TA"]), dia(z["DT_FIM_TA"]), limpo(z["JUSTIFICATIVA_TA"])[:600]] for z in adit.get(nr, [])
        ]
        x["al"] = [[dia(z["DATA_SOLICITACAO"]), z["SITUACAO_SOLICITACAO"], limpo(z["OBJETO_SOLICITACAO"])[:500]] for z in alte.get(nr, [])]
        if ap:
            x |= _conteudo(metas.get(i, []), etap, itens.get(i, []), nat, cron.get(i, []))
        planos.append({k: v for k, v in x.items() if v not in ("", [], {}, None)})
    planos.sort(key=lambda z: (z["a"], int(z["id"])))
    return {"esfera": "f", "fonte": FONTE, "situacoes": sit, "naturezas": nat, "planos": planos}


def _historico(v: list[Linha], sit: list[str]) -> list[list[Any]]:
    h: list[list[Any]] = []
    for quando, s in sorted((datetime.strptime(x["DIA_HISTORICO_SIT"], "%d/%m/%Y %H:%M:%S"), sit.index(x["HISTORICO_SIT"])) for x in v):
        if not h or h[-1][1] != s:
            h.append([quando.strftime("%Y-%m-%d"), s])
    return h


def _conteudo(metas: list[Linha], etapas: dict[str, list[Linha]], itens: list[Linha], nat: list[str], cron: list[Linha]) -> dict[str, Any]:
    """O miolo do plano aprovado: metas com as etapas, itens com preço e o cronograma do dinheiro."""

    def bloco(z: Linha, s: str) -> list[Any]:
        quanto = [valor(z[f"QTD_{s}"]), valor(z[f"VL_{s}"])]
        return [limpo(z[f"DESC_{s}"]), z[f"UND_FORNECIMENTO_{s}"], *quanto, dia(z[f"DATA_INICIO_{s}"]), dia(z[f"DATA_FIM_{s}"])]

    return {
        "mt": [
            [*bloco(m, "META"), [bloco(e, "ETAPA") for e in sorted(etapas.get(m["ID_META"], []), key=lambda e: valor(e["NR_ETAPA"]))]]
            for m in sorted(metas, key=lambda m: valor(m["NR_META"]))
        ],
        "it": [
            [
                limpo(z["DESCRICAO_ITEM"]), nat.index(z["NATUREZA_DESPESA"]), valor(z["QTD_ITEM"]), valor(z["VALOR_UNITARIO_ITEM"]),
                valor(z["VALOR_TOTAL_ITEM"]), {"APROVADO": 1, "EM_COMPLEMENTACAO": 2}.get(z["SIT_ITEM"], 0),
            ]
            for z in itens
        ],  # fmt: skip
        "cr": [
            [
                f"{z['ANO_CRONO_DESEMBOLSO']}-{int(z['MES_CRONO_DESEMBOLSO'] or 0):02d}",
                "c" if z["TIPO_RESP_CRONO_DESEMBOLSO"].startswith("Conc") else "e",
                valor(z["VALOR_PARCELA_CRONO_DESEMBOLSO"]),
            ]
            for z in cron
        ],
    }


def _comparavel(p: dict[str, Any], sit: list[str], nat: list[str]) -> dict[str, Any]:
    """O plano sem a posição das listas de nomes, que muda de uma leitura para a outra, e sem o que não vem das tabelas."""
    x = {k: v for k, v in p.items() if k not in ("pa", "e", "h", "it", "mt", "ds", "ct")}
    x["ct"] = {k: v for k, v in (p.get("ct") or {}).items() if k not in LIDO_A_PARTE}
    x["h"] = [[a, sit[b]] for a, b in p.get("h") or []]
    # a mesma tabela troca a ordem das linhas de um dia para o outro: trocar de ordem não é mudar
    x["it"] = sorted(json.dumps([i[0], nat[i[1]], *i[2:]]) for i in p.get("it") or [])
    x["mt"] = sorted(json.dumps([*m[:6], sorted(map(json.dumps, m[6]))]) for m in p.get("mt") or [])
    x["ds"] = sorted(map(json.dumps, p.get("ds") or []))
    for k in ("em", "ta", "al", "cr"):
        if k in x:
            x[k] = sorted(map(json.dumps, x[k]))
    return x


def novidades(antes: dict[str, Any], agora: dict[str, Any]) -> dict[str, Any]:
    """Só o plano novo ou mudado em relação ao levantamento. O plano que sumiu da fonte continua guardado."""
    tem = {p["id"]: _comparavel(p, antes["situacoes"], antes["naturezas"]) for p in antes["planos"] if p.get("e") == "f"}
    mudou = [p for p in agora["planos"] if tem.get(p["id"]) != _comparavel(p, agora["situacoes"], agora["naturezas"])]
    # só as situações e naturezas que estes planos usam: o arquivo fica pequeno
    sit = sorted({agora["situacoes"][b] for p in mudou for _, b in p.get("h") or []})
    nat = sorted({agora["naturezas"][i[1]] for p in mudou for i in p.get("it") or []})
    for p in mudou:
        p["h"] = [[a, sit.index(agora["situacoes"][b])] for a, b in p.get("h") or []]
        for i in p.get("it") or []:
            i[1] = nat.index(agora["naturezas"][i[1]])
    return {**agora, "situacoes": sit, "naturezas": nat, "planos": mudou}


def principal(argv: list[str] | None = None, pega: Callable[[str], bytes] = baixar) -> int:
    a = argparse.ArgumentParser(description="Planos de trabalho novos das entidades de Goiás")
    a.add_argument("--raiz", type=Path, default=Path("."))
    raiz = a.parse_args(argv).raiz
    antes = ler(raiz, com_novos=False)
    agora = montar(lambda n: tabela(n, pega))
    if len(agora["planos"]) < 0.9 * len(antes["planos"]):  # a tabela veio cortada: a leitura anterior continua valendo
        raise ValueError(f"a fonte trouxe {len(agora['planos'])} propostas e já havia {len(antes['planos'])}")
    novo = novidades(antes, agora)
    novo["lido_em"] = datetime.now(FUSO).date().isoformat()
    if p := pessoal(novo):
        raise ValueError(f"há dado pessoal no texto das propostas {p[:5]}: nada foi gravado")
    f = raiz / PASTA / NOVOS
    velho = json.loads(gzip.decompress(f.read_bytes())) if f.is_file() else {}
    if velho.get("planos") != novo["planos"]:
        f.write_bytes(gzip.compress(json.dumps(novo, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
    print(f"{len(agora['planos'])} propostas na fonte, {len(novo['planos'])} novas ou mudadas desde o levantamento")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
