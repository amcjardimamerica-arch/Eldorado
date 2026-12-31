"""R101 (titular, 27/12/2026): a trilha de cada recurso das organizações da sociedade civil de Goiás.

Cada recurso diz para que serve (o objeto), por qual caminho veio (a modalidade), se houve concorrência ou não, com que frequência o
dinheiro sai e como se presta contas. O que a fonte declara fica separado do que vem da regra geral da modalidade, e o que ninguém
declara aparece como não informado: nada é adivinhado.

O cruzamento roda na publicação, sobre os arquivos de verificacao/oscs/: `trilha-*` (os instrumentos do Transferegov e do Estado, as
emendas, os projetos dos editais, os empenhos e a Rouanet) e `modalidades-*` (como cada caminho funciona, com a base legal, as janelas
e as fontes lidas). Assim o recurso novo, que entra sozinho pela R98, já nasce com a trilha."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from .oscs import SEM_RECURSO, _ler, recebido

# como a entidade foi escolhida: o código e o nome que a tela mostra
SELECAO = {
    "emenda": "Sem concorrência: indicação de parlamentar",
    "concorrencia": "Com concorrência: chamamento ou edital",
    "especifico": "Sem concorrência: o órgão escolheu a entidade",
    "dispensa": "Sem concorrência: dispensa de chamamento",
    "inexigibilidade": "Sem concorrência: chamamento inexigível",
    "automatica": "Automática: recebe quem cumpre o critério",
    "credenciamento": "Credenciamento: entra quem cumpre o edital",
    "patrocinio": "Projeto aprovado, dinheiro captado com patrocinador",
    "escolha": "Escolha de quem doa",
    "nv": "A fonte não diz como a entidade foi escolhida",
}
# de onde veio o objeto
ORIGEM = {
    "fonte": "",
    "instrumento": "do termo assinado",
    "projeto": "da lista do edital",
    "empenho": "do empenho da Prefeitura",
    "regra": "da regra do programa; a fonte não detalha por entidade",
    "acao": "a fonte traz só a ação do orçamento",
}
REGRA = {
    "fed_pdde": "Manutenção da escola, pequenos reparos, material e apoio ao ensino, conforme a regra do Dinheiro Direto na Escola",
    "go_paa": "Alimentos comprados da agricultura familiar para as refeições de quem a entidade atende",
    "gyn_creche": "Vagas de educação infantil em creche ou escola da entidade",
    "go_auxilio": "Auxílio para alimentação e para as tarifas de energia, água e esgoto da entidade",
}
REGRA_DO_EDITAL = (
    ("CULTURA VIVA", "Prêmio ao ponto de cultura pela trajetória, para manter as atividades"),
    ("PONTOS DE CULTURA", "Atividades do ponto de cultura, pela rede Cultura Viva"),
    ("COFINANCIAMENTO ESTADUAL DA ASSISTENCIA", "Cofinanciamento dos serviços de assistência social da entidade"),
)
NUM_FEDERAL = re.compile(r"\b(\d{6}|7A[A-Z]{4})\b")
NUM_TERMO = re.compile(r"\b0*(\d{1,4}/\d{4})\b")
PRONAC = re.compile(r"(?:projetos/|^s:)(\d{5,7})")


def chato(t: Any) -> str:
    s = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().upper()
    return " ".join(re.sub(r"[^A-Z0-9]", " ", s).split())


def ler(raiz: Path = Path(".")) -> dict[str, Any]:
    pasta = raiz / "verificacao" / "oscs"
    t, novos = _ler(pasta, "trilha"), _ler(pasta, "termos-lidos")   # R116: os termos das prefeituras e os projetos de incentivo da União
    mods = (_ler(pasta, "modalidades").get("modalidades") or []) + (novos.get("modalidades") or [])
    if novos.get("instrumentos"):
        t["instrumentos"] = {**(t.get("instrumentos") or {}), **novos["instrumentos"]}
        t["unidades"] = (t.get("unidades") or []) + (novos.get("unidades") or [])
    return {**t, "modalidades": mods, "historico": _ler(pasta, "historico-editais")}


def via(r: dict[str, Any], inst: dict[str, Any] | None = None) -> str:
    """O caminho do dinheiro: o id de uma modalidade do catálogo."""
    if inst and inst.get("via"):
        return str(inst["via"])
    esf, esp, tipo, fonte = r.get("esfera") or "", chato(r.get("especie")), r.get("tipo") or "", str(r.get("fonte") or "")
    quem = chato(f"{(inst or {}).get('g') or ''} {r.get('orgao') or ''} {r.get('origem') or ''} {r.get('mecanismo') or ''}")
    emenda = tipo == "emenda" or "EMENDA" in esp
    for palavra, m in (
        ("DINHEIRO DIRETO", "fed_pdde"),
        ("ROUANET", "fed_rouanet"),
        ("INCENTIVO AO ESPORTE", "fed_lie"),
        ("PROGRAMA GOYAZES", "go_goyazes"),
        ("FUNDO DE ARTE E CULTURA", "go_fac"),
        ("LEI MUNICIPAL DE INCENTIVO", "gyn_cultura"),
        ("PAA", "go_paa"),
        ("FUNDO SOCIAL", "coop_fundo_social"),
        ("JUSTICA", "justica_destinacao"),
        ("CRECHE", "gyn_creche" if esf == "municipal" else ""),
    ):
        if m and palavra in esp:
            return m
    if "ALDIR BLANC" in esp:
        return "gyn_cultura" if "goiania.go.gov.br" in fonte or "GOIANIA" in quem else "go_pnab"
    if esf == "federal":
        if (
            re.search(r"DESENVOLVIMENTO CIENTIFICO|FNDCT|CAPES|APERFEICOAMENTO DE PESSOAL|UNIVERSIDADE|INSTITUTO FEDERAL|PESQUISA E INOVACAO", quem + " " + esp)
            and not emenda
        ):
            return "fed_pesquisa"
        for palavra, m in (("ESPORTE", "fed_esporte"), ("SAUDE", "fed_saude_convenio")):
            if palavra in quem or palavra in esp:
                return m
        if emenda:
            return "fed_suas" if re.search(r"ASSISTENCIA SOCIAL|DESENVOLVIMENTO E ASSISTENCIA|CIDADANIA", quem) and not inst else "fed_emenda_mrosc"
        if "CULTURA" in quem and "AGRICULTURA" not in quem or "CULTURA" in esp:
            return "fed_cultura"
        if re.search(r"DIREITOS HUMANOS|MULHERES|IGUALDADE RACIAL|MEIO AMBIENTE|POVOS INDIGENAS|JUSTICA", quem):
            return "fed_direitos"
        return "fed_chamamento_mrosc"
    if esf == "estadual":
        if emenda:
            return "go_emenda"
        if "goias.gov.br/social" in fonte and "CHAMAMENTO" not in quem or "SEDS" in quem and "TERMO DE FOMENTO" in quem:
            return "go_auxilio"
        for palavra, m in (
            ("SAUDE", "go_saude_convenio"),
            ("CONVENIO EDUCACIONAL", "go_educacional"),
            ("SECRETARIA DE ESTADO DA EDUCACAO", "go_educacional"),
            ("FUNDO ESTADUAL", "go_fundos"),
        ):
            if palavra in quem or f"goias.gov.br/{palavra.lower()}" in fonte:
                return m
        return "go_auxilio" if "goias.gov.br/social" in fonte else "go_parceria"
    if esf == "municipal":
        goiania = "goiania.go.gov.br" in fonte or "GOIANIA" in quem
        if emenda:
            return "gyn_emenda" if goiania or not re.search("ANAPOLIS", quem + chato(fonte)) else "mun_emenda"
        for palavra, m in (("FIA", "gyn_fia"), ("ASSISTENCIA", "gyn_fmas"), ("CULTURA", "gyn_cultura")):
            if goiania and palavra in esp.split() + esp.split("A "):
                return m
        return "mun_parceria"
    return "mun_emenda" if emenda else "priv_edital" if tipo in ("fundação ou instituto", "internacional") or "EDITAL" in quem else "priv_apoio"


def _projeto(r: dict[str, Any], lista: list[list[Any]]) -> list[Any] | None:
    """O projeto do edital que é deste recurso: o mesmo valor, ou o único da entidade na lista."""
    v = r.get("valor") or 0
    iguais = [x for x in lista if x[1] and v and abs(x[1] - v) < 1]
    return iguais[0] if iguais else lista[0] if len(lista) == 1 and (not v or not lista[0][1]) else None


def _emenda(r: dict[str, Any], lista: list[list[Any]]) -> list[Any] | None:
    """A emenda federal pela chave do código, ou por autor e ano quando só uma serve."""
    codigos = {c[2:] for c in r.get("chaves") or [] if c.startswith("f:")} | set(re.findall(r"\b\d{12}\b", str(r.get("mecanismo") or "")))
    if codigos:
        return next((e for e in lista if e[0] in codigos), None)
    au, ano = chato(r.get("autor") or r.get("origem")), str(r.get("ano") or "")
    serve = [e for e in lista if au and (au in e[1] or e[1] and e[1] in au) and ano in e[2]]
    v = r.get("pago") or r.get("valor") or 0
    certo = [e for e in serve if v and abs(e[2][ano] - v) < 1] or serve
    if len(certo) < 2:
        return certo[0] if certo else None
    certo.sort(key=lambda e: -e[2][ano])  # várias emendas do mesmo parlamentar no ano, que a lista somou: os objetos das maiores
    ob, ac = ("; ".join(dict.fromkeys(e[i] for e in certo if e[i]))[:420] for i in (3, 4))
    return ["", au, {}, ob, ac, "", "", ""]


FONTE = {
    "fed": "https://www.gov.br/transferegov/pt-br/sistemas/acesso-livre",
    "ses": "https://goias.gov.br/saude/convenios-concedidos/",
    "seds": "https://goias.gov.br/social/74806-2/",
    "ret": "https://goias.gov.br/retomada/convenios-concedidos-2-recriado-como-post/",
    "esp": "https://goias.gov.br/esporte/convenios-concedidos/",
}


def _seds(t: dict[str, Any]) -> None:
    t["_seds"] = {}
    for k, x in (t.get("instrumentos") or {}).items():
        if k.startswith("seds:"):
            t["_seds"].setdefault(x["cn"], []).append(k)


def _numero(e: dict[str, Any], r: dict[str, Any], t: dict[str, Any]) -> str:
    """O número do termo, convênio ou parceria a que o recurso pertence, quando a fonte o diz."""
    if r.get("inst"):
        return str(r["inst"])
    ins, mec, fonte = t.get("instrumentos") or {}, str(r.get("mecanismo") or ""), str(r.get("fonte") or "")
    esf = r.get("esfera")
    if esf == "federal" and (m := NUM_FEDERAL.search(mec)) and m[1] in ins:
        return m[1]
    if esf != "estadual":
        return ""
    n = NUM_TERMO.search(mec)
    for sec, rx in (("ses", "goias.gov.br/saude"), ("seds", "goias.gov.br/social"), ("ret", "goias.gov.br/retomada"), ("esp", "goias.gov.br/esporte")):
        if rx in fonte and n and f"{sec}:{e['cnpj']}:{n[1]}" in ins:
            return f"{sec}:{e['cnpj']}:{n[1]}"
    if "goias.gov.br/educacao" in fonte and n and "edu:" + n[1] in ins:
        return "edu:" + n[1]
    if "goias.gov.br/social" in fonte:
        dela = [k for k in t.get("_seds", {}).get(e["cnpj"], []) if not n and (not r.get("ano") or (ins[k].get("v") or [""])[0][:4] == str(r["ano"]))]
        return dela[0] if len(dela) == 1 else ""
    return ""


def incluir(d: dict[str, Any], t: dict[str, Any]) -> list[str]:
    """Os termos assinados desde 2022 (e os federais de qualquer ano) que nenhum recurso da entidade traz ainda. Devolve quem mudou."""
    ja = {e["cnpj"] for e in d.get("entidades") or []}
    d.setdefault("entidades", []).extend({**u, "recursos": []} for u in t.get("unidades") or [] if u["cnpj"] not in ja)  # a unidade em Goiás que recebeu
    ins, por = t.get("instrumentos") or {}, {e["cnpj"]: e for e in d["entidades"]}
    _seds(t)
    tem: dict[str, set[str]] = {c: {k for r in e.get("recursos") or [] if (k := _numero(e, r, t))} for c, e in por.items()}
    mudou = []
    for k, x in ins.items():
        e, sec = por.get(str(x.get("cn"))), k.split(":")[0] if ":" in k else "fed"
        quando = str(x.get("a") or (x.get("v") or [""])[0])
        velho = sec != "fed" and not x.get("rec") and quando < "2022"
        if not e or k in tem[e["cnpj"]] or k.endswith(":a") or ":a:" in k or velho or "nulado" in str(x.get("s")):
            continue
        rec = e.setdefault("recursos", [])
        if x.get("rec"):                                                # R116: a leitura já diz o que o recurso é
            valores = {r.get(c) for r in rec if r.get("esfera") == x["rec"]["esfera"] and abs((r.get("ano") or 0) - x["rec"]["ano"]) <= 1 and not r.get("inst")
                       for c in ("valor", "pago", "destinado")} - {None, 0}
            rec.append({**x["rec"], "inst": k, **({"dup": True} if x["rec"].get("valor") in valores else {})})
            mudou.append(e["cnpj"])
            continue
        soltos = [
            r
            for r in rec
            if sec == "seds" and "goias.gov.br/social" in str(r.get("fonte")) and not NUM_TERMO.search(str(r.get("mecanismo") or "")) and not r.get("inst")
        ]
        if soltos:  # a lista da SEDS sem o número do termo é este mesmo termo
            soltos[0]["inst"] = k
            continue
        pago = x.get("d") or (x.get("r") if sec == "ret" and "PARCELA" in str(x.get("ur")).upper() else 0) if sec in ("fed", "ret", "esp") else 0
        valor, ano, em = pago or x.get("r") or 0, int(quando[:4]) if quando[:4].isdigit() else None, x["sel"][0] == "emenda"
        esf = "federal" if sec == "fed" else "estadual"
        igual = pago and any(
            r.get("esfera") == esf and abs((r.get("pago") or r.get("valor") or 0) - valor) < 2 and (r.get("ano") or ano or 0) - (ano or 0) in (0, 1)
            for r in rec
        )
        autor = ", ".join(x.get("e") or []) or ("autor não informado na fonte" if em else "")
        r = {
            "origem": autor or x["g"],
            "tipo": "emenda" if em else f"governo {esf}",
            "mecanismo": f"{x['t'].lower()} {k.split(':')[-1] if sec == 'fed' else k.split(':')[2]}",
            "ano": ano,
            "valor": valor,
            "situacao": "pago" if pago else "assinado" if sec in ("fed", "ret") else "termo publicado",
            "fonte": FONTE[sec],
            "orgao": x["g"],
            "especie": "emenda parlamentar" if em else "convênio ou parceria",
            "esfera": esf,
            "inst": k,
        }
        if em:
            r.update({"autor": autor, "destinado": x.get("r") or 0, **({"pago": pago, "empenhado": pago} if pago else {})})
        if igual:
            r["dup"] = True
        rec.append(r)
        mudou.append(e["cnpj"])
    return sorted({*mudou, *(c for c, e in por.items() if _termo_da_emenda(e))})


def _termo_da_emenda(e: dict[str, Any]) -> bool:
    """R102: o termo da Saúde do Estado feito com emenda é a mesma emenda que o orçamento já lista com o parlamentar. Mesmo valor, no ano do termo ou
    no vizinho, um para um: o termo passa à emenda e não conta de novo."""
    todos = [r for r in e.get("recursos") or [] if r.get("tipo") == "emenda" and r.get("esfera") == "estadual"]
    rs = [r for r in todos if not r.get("dup") and r["situacao"] not in SEM_RECURSO]
    termos = [r for r in rs if "goias.gov.br/saude" in str(r.get("fonte")) and not recebido(r)]
    com_nome = [r for r in rs if "goias.gov.br/saude" not in str(r.get("fonte"))]
    mudou = False
    for x in termos:
        v, ano = x.get("valor") or 0, x.get("ano") or 0
        igual = next((r for r in com_nome if v and ano - (r.get("ano") or 0) in (-1, 0, 1) and abs((r.get("destinado") or r.get("valor") or 0) - v) < 1), None)
        if igual:
            com_nome.remove(igual)
            x["dup"] = mudou = True
            if x.get("inst") and not igual.get("inst"):
                igual["inst"] = x["inst"]
    return mudou


def trilhar(d: dict[str, Any], t: dict[str, Any]) -> Counter[str]:
    """Põe em cada recurso o objeto, de onde ele veio, o caminho, a seleção e o número do instrumento. Devolve a contagem da origem do objeto."""
    ins, conta = t.get("instrumentos") or {}, Counter[str]()
    mods = {m["id"]: m for m in t.get("modalidades") or []}
    _seds(t)
    for e in d.get("entidades") or []:
        for r in e.get("recursos") or []:
            ob, de, sel = " ".join(str(r.get("objeto") or "").split()), "fonte", None
            k = _numero(e, r, t)
            em = _emenda(r, (t.get("emendas") or {}).get(e["cnpj"], [])) if r.get("esfera") == "federal" and r.get("tipo") == "emenda" else None
            k = k or (em[6] if em and em[6] in ins else "")
            x = ins.get(k)
            m = via(r, x)
            if x:
                sel = x.get("sel")
                if (not ob or len(ob) < 12) and x.get("o"):
                    ob, de = x["o"], "instrumento"
                p = x.get("pl")
                if p and p[0] and (r.get("valor") or 0) > p[0] * 1.5 and abs(r["valor"] - p[1]) < 1:  # a planilha da SEDS multiplica o valor do ano pelos meses
                    r["valor"], r["por_ano"] = p[0], 1
            pj = _projeto(r, ((t.get("projetos") or {}).get(str(r.get("fonte"))) or {}).get(e["cnpj"], []))
            if pj:
                if not ob and pj[0]:
                    ob, de = pj[0], "projeto"
                s = chato(pj[4])
                if r["situacao"] in ("aprovado", "publicado", "selecionado") and re.search(r"INABILIT|DESCLASS|NAO CONTEMPL|SUPLENTE", s) and "FASE" not in s:
                    r["situacao"] = "suplente" if "SUPLENTE" in s else "não contemplada"
                if pj[3] is not None:
                    r["nota"] = pj[3]
            emp = next((t["empenhos"][c[2:]] for c in r.get("chaves") or [] if c.startswith("m:") and c[2:] in (t.get("empenhos") or {})), None)
            if emp:
                sel = sel or (emp[1] if len(emp) > 1 else None)
                if not ob:
                    ob, de = emp[0], "empenho"
            pr = next(
                (t["pronac"][z[1]] for c in [str(r.get("fonte")), *(r.get("chaves") or [])] if (z := PRONAC.search(c)) and z[1] in (t.get("pronac") or {})),
                None,
            )
            if pr and not ob:
                ob, de = pr[0] + (": " + pr[2] if pr[2] else ""), "projeto"
            if not ob and ": " in str(r.get("mecanismo") or ""):
                ob = str(r["mecanismo"]).split(": ", 1)[1].strip()
                ob = ob[:1].upper() + ob[1:]
            if not ob and em and (em[3] or em[4]):
                ob, de = (em[3], "instrumento") if em[3] else (f"{em[4][:1]}{em[4][1:].lower()}", "acao")
            if not ob and (rg := REGRA.get(m) or next((v for c, v in REGRA_DO_EDITAL if c in chato(r.get("mecanismo"))), "")):
                ob, de = rg, "regra"
            if ob:
                r["objeto"] = ob
            else:
                r.pop("objeto", None)
                de = ""
            r["obj_de"], r["via"] = de, m
            r["sel"] = [sel[0], sel[1]] if sel else ["emenda", 1] if r.get("tipo") == "emenda" else [(mods.get(m) or {}).get("codigo") or "nv", 0]
            if k:
                r["inst"] = k
            if not r.get("dup"):
                conta[de or "sem objeto"] += 1
    return conta


def publicar(d: dict[str, Any], t: dict[str, Any]) -> dict[str, Any]:
    """Os dois arquivos da página: os caminhos do dinheiro, com o que a lista mostra de cada um, e os termos, lidos só ao abrir um recurso."""
    por: dict[str, dict[str, Any]] = {}
    usados, sel = set(), {"m": Counter[str](), "e": Counter[str](), "f": Counter[str](), "": Counter[str]()}
    ini = int(d.get("ano_ref") or 0) - 4
    for e in d.get("entidades") or []:
        for r in e.get("recursos") or []:
            if r.get("inst"):
                usados.add(r["inst"])
            if not r.get("via") or r.get("dup") or r["situacao"] in SEM_RECURSO:
                continue
            x = por.setdefault(r["via"], {"n": 0, "ent": set(), "pago": 0.0, "anos": Counter[int]()})
            x["n"] += 1
            x["ent"].add(e["cnpj"])
            x["pago"] += recebido(r)
            if r.get("ano"):
                x["anos"][r["ano"]] += 1
            if (r.get("ano") or 0) >= ini and recebido(r) and r["via"] != "fed_pdde":
                sel[str(r.get("esfera") or "")[:1]][r["sel"][0]] += 1
    mods = [
        {
            **m,
            "uso": {"n": x["n"], "entidades": len(x["ent"]), "pago": round(x["pago"]), "anos": sorted(x["anos"].items())[-6:]}
            if (x := por.get(m["id"]))
            else None,
        }
        for m in t.get("modalidades") or []
    ]
    return {
        "oscs_caminhos.json": {
            "modalidades": mods,
            "selecao": SELECAO,
            "origem": ORIGEM,
            "desde": ini,
            "escolha": {k: dict(v) for k, v in sel.items()},
            "historico": t.get("historico") or {},
        },
        "oscs_termos.json": {
            k: {a: b for a, b in x.items() if a not in ("cn", "nm", "id", "an", "via", "pl", "rec")}
            for k, x in (t.get("instrumentos") or {}).items()
            if k in usados
        },
    }
