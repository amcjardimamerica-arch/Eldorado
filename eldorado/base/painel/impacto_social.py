"""A nota de impacto social da empresa (R74, titular, 24/12/2026: «Revise os critérios de nota para ser 100 apenas as que tem alto
impacto social»).

Antes, o grande contribuinte do ICMS com um patrocínio pequeno pela Rouanet chegava a 100: o ICMS valia 25, qualquer patrocínio
acima de R$ 3 mil valia 60, e o cadastro e a sede em Goiás completavam. Agora a nota mede só o que a empresa FEZ pela sociedade,
com prova, igual nas duas listas:

  valor         30  o dinheiro que já foi para projetos sociais, culturais, esportivos e de saúde
  continuidade  20  em quantos dos últimos dez anos destinou (quatro ou mais: o máximo)
  causas        15  quantas causas diferentes apoiou (cultura, esporte, saúde, criança, pessoa idosa)
  programa      20  o programa social próprio (instituto, fundação ou edital; a página ou o relatório valem menos)
  goias         15  projeto ou programa em Goiás (R61: a sede, a filial e o ICMS não contam)

Só chega a 100 quem tem o máximo nos cinco. O imposto que ela paga, o PAT (benefício dos empregados) e o cadastro completo não dão
ponto. O que ninguém pesquisou vale zero e a explicação diz que falta pesquisar (R20 e R45)."""
from __future__ import annotations

import re
from datetime import date
from typing import Any

CRITERIOS = (("valor", "Dinheiro em projetos sociais", 30, "o que já foi para cultura, esporte, saúde, criança e pessoa idosa; R$ 10 mi ou mais: o máximo"),
             ("continuidade", "Continuidade", 20, "os anos em que destinou, nos últimos dez; quatro ou mais: o máximo"),
             ("causas", "Causas diferentes", 15, "cultura, esporte, saúde, criança e pessoa idosa; três ou mais: o máximo"),
             ("programa", "Programa social próprio", 20, "instituto, fundação ou edital: o máximo; página ou relatório: 12; do grupo: 8"),
             ("goias", "Projeto em Goiás", 15, "projeto ou programa em Goiás; a sede, a filial e o ICMS não contam"))
FAIXAS_VALOR = ((10e6, 30), (3e6, 25), (1e6, 20), (300e3, 14), (100e3, 9), (20e3, 5), (1, 2))
PONTOS_ANOS = {1: 5, 2: 10, 3: 15}                                       # quatro anos ou mais: 20 (as bases públicas começam em 2022)
PONTOS_CAUSAS = {1: 5, 2: 10}
CAUSA = {"rouanet": "cultura", "goyazes": "cultura", "esporte": "esporte", "pronon": "saúde", "pronas": "saúde", "fia": "criança", "idoso": "pessoa idosa"}
_NEGA = re.compile(r"(?i)\bn[ãa]o\b|nenhum|\bsem\b|a confirmar|prov[áa]vel|mencionado no levantamento|^\W*$")
_ANO_VALOR = re.compile(r"\b(20\d\d): R\$ ([\d.]+(?:,\d\d)?)")
_REAIS = re.compile(r"(?i)(?<![a-z])R\$\s*(\d[\d.]*(?:,\d+)?)\s*(mil\b|mi\b|milh|bi\b|bilh)?")
_FUNDOS = re.compile(r"(?i)(fundo da crian[çc]a|fundo do idoso|rouanet|esporte|pronon|pronas) R\$ ([\d.]+)")
_CHAVE_FUNDO = {"fundo da criança": "fia", "fundo da crianca": "fia", "fundo do idoso": "idoso"}
_INSTITUTO = re.compile(r"(?i)institut|funda[çc]|foundation|fondation")
_DE_FORA = re.compile(r"(?i)controladora|global|mundial|matriz|fran[çc]a|internacional|foundation|fondation|do grupo")
_PARCERIA = re.compile(r"(?i)parceria com|pr[óo]pria entidade")
_EDITAL = re.compile(r"(?i)\bedita(l|is)\b|chamada|sele[çc][ãa]o p[úu]blica|fluxo cont[íi]nuo")


def _num(t: str) -> float:
    return float(t.rstrip(".").replace(".", "").replace(",", "."))


def _reais(t: str | None) -> float:
    """O maior valor em reais do texto («R$ 40 mi», «R$ 20.636.042,03»)."""
    mult = {"mil": 1e3, "mi": 1e6, "milh": 1e6, "bi": 1e9, "bilh": 1e9}
    return max((_num(n) * mult.get((m or "").lower(), 1) for n, m in _REAIS.findall(t or "")), default=0.0)


def _din(v: float) -> str:
    if v >= 1e9:
        return f"R$ {v / 1e9:.1f} bi".replace(".", ",")
    return f"R$ {v / 1e6:.1f} mi".replace(".", ",") if v >= 1e6 else f"R$ {round(v / 1e3)} mil" if v >= 1e3 else f"R$ {v:.0f}"


def _positivo(t: Any) -> str:
    """As frases afirmadas do campo; vazio quando a primeira já nega («não encontrado»). «Edital próprio: não encontrado» não conta."""
    frases = [f for f in re.split(r"[.;]\s+", str(t or "").strip()) if f]
    return "" if not frases or _NEGA.search(frases[0]) else "; ".join(f for f in frases if not _NEGA.search(f))


def provas(incentivos: list[dict], ficha: dict, perfil: dict | None) -> dict[str, Any]:
    """O que está provado sobre a empresa: por lei, o valor e os anos. A mesma soma do Salic lida em três varreduras conta uma vez."""
    p = perfil or {}
    e0 = ficha.get("eldorado0") or {}
    dest = (ficha.get("porte_fiscal") or {}).get("destinacao") or {}
    por_lei: dict[str, float] = {}
    anos: set[int] = set()

    def soma(lei: str, valor: float) -> None:
        por_lei[lei] = max(por_lei.get(lei, 0.0), valor)

    textos = [((x["lei"] or "").lower(), x["valor"], x["ano"], x["fonte"]) for x in incentivos if x["comprovado"]]
    textos += [((q.get("chave") or "").lower(), None, None, q.get("prova")) for q in e0.get("programas") or []
               if isinstance(q, dict) and (q.get("verificado") or q.get("historico"))]
    for lei, valor, ano, texto in textos:
        if lei not in CAUSA or "mencionado no levantamento" in str(texto or ""):
            continue
        registros = _ANO_VALOR.findall(texto or "")
        soma(lei, max(float(valor or 0), sum(_num(v) for _, v in registros), _reais(texto) if lei == "rouanet" else 0.0))
        anos |= {int(a) for a, _ in registros} | ({int(ano)} if ano else set())
        if lei in ("rouanet", "goyazes") and " em " in (texto or "") + " em " and "Salic —" not in str(texto):
            anos |= {int(a) for a in re.findall(r"\b(20\d\d)\b", re.sub(r"desde 20\d\d", "", texto or ""))}
    soma_salic = float((e0.get("salic") or {}).get("total") or 0)
    if soma_salic:
        soma("rouanet", soma_salic)
    for nome, v in _FUNDOS.findall(dest.get("deduzido_2023_por_lei") or ""):
        soma(_CHAVE_FUNDO.get(nome.lower(), nome.lower()), _num(v))
        anos.add(2023)
    if dest.get("goyazes_projetos"):
        soma("goyazes", float(dest.get("goyazes_valor_unica") or 0) if isinstance(dest.get("goyazes_valor_unica"), (int, float)) else 0.0)
    for t in (dest.get("anos"), dest.get("goyazes_edicoes"), _positivo(p.get("anos_destinou"))):
        anos |= {int(a) for a in re.findall(r"\b(20\d\d)\b", str(t or ""))}
    declarado = max(_reais(_positivo(p.get("valor_investimento_social"))), _reais(_positivo(p.get("patrocinio_direto"))))
    return {"por_lei": por_lei, "anos": anos, "declarado": declarado, "goyazes": "goyazes" in por_lei}


def juntar(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """As provas de dois estabelecimentos da mesma empresa (R61: a nota é da empresa, pela matriz)."""
    leis = {k: a["por_lei"].get(k, 0.0) + b["por_lei"].get(k, 0.0) for k in {*a["por_lei"], *b["por_lei"]}}
    return {"por_lei": leis, "anos": a["anos"] | b["anos"], "declarado": max(a["declarado"], b["declarado"]), "goyazes": a["goyazes"] or b["goyazes"]}


def programa(ficha: dict, perfil: dict | None, esg: dict | None) -> tuple[int, str]:
    """O programa social próprio: o instituto, a fundação ou o edital valem 20; a página ou o relatório, 12; o do grupo, 8."""
    p, g = perfil or {}, ficha.get("pesquisa_go") or {}
    inst = _positivo(p.get("instituto_ou_fundacao")) or _positivo(g.get("programa"))
    prog = _positivo(p.get("programas_proprios"))
    if inst and _INSTITUTO.search(inst) and not _DE_FORA.search(inst) and not _PARCERIA.search(inst):
        return 20, f"instituto ou fundação própria ({inst[:60]})"
    if prog and _EDITAL.search(prog):
        return 20, f"edital próprio ({prog[:60]})"
    if g.get("tipo") == "só ambiental":
        return 4, "programa só ambiental"
    if (esg or {}).get("opcao") == "ESG declarado":
        return (8, "programa do grupo, não da empresa") if "grupo" in str(esg.get("tipo") or "") else (12, "ESG declarado, sem instituto nem edital")
    if prog:
        return 12, f"programa social ({prog[:60]})"
    if inst and _INSTITUTO.search(inst) and not _PARCERIA.search(inst):
        return 8, f"instituto do grupo ({inst[:60]})"
    if (esg or {}).get("achado") == "ações sociais sem programa":
        return 6, "ações sociais, sem programa"
    return 0, ("programa social não encontrado" if (esg or {}).get("opcao") == "cabe criar ESG" else "programa social ainda não pesquisado")


def em_goias(perfil: dict | None) -> bool:
    """R61 (1): só o projeto ou programa declarado em Goiás."""
    return str((perfil or {}).get("atuacao_goias") or "").upper().startswith("COMPROVADA")


def nota(pv: dict[str, Any], prog: tuple[int, str], perfil: dict | None, hoje: int | None = None) -> dict[str, Any]:
    hoje = hoje or date.today().year
    oficial = sum(pv["por_lei"].values())
    valor = max(oficial, pv["declarado"])
    anos = sorted(a for a in pv["anos"] if hoje - 10 < a <= hoje)
    causas = sorted({CAUSA[k] for k in pv["por_lei"]})
    goias = pv["goyazes"] or em_goias(perfil)
    n_anos = len(anos) or (1 if oficial and not pv["anos"] else 0)          # o Salic sem o ano: ao menos um
    c = {"valor": next((p for piso, p in FAIXAS_VALOR if valor >= piso), 0),
         "continuidade": 0 if not n_anos else PONTOS_ANOS.get(n_anos, 20),
         "causas": 0 if not causas else PONTOS_CAUSAS.get(len(causas), 15),
         "programa": prog[0], "goias": 15 if goias else 0}
    dizeres = [f"{_din(valor)} em projetos" + (" (declarado por ela)" if valor > oficial else "") if valor else "sem valor destinado registrado",
               (f"{n_anos} ano{'s' * (n_anos > 1)} destinando" if anos else "ano não informado") if n_anos else "sem ano registrado",
               ", ".join(causas) or "nenhuma causa registrada", prog[1], "projeto em Goiás" if goias else "sem projeto comprovado em Goiás"]
    falta = [k for k, sim in (("programa", not prog[0] and "ainda não" in prog[1]), ("goias", not goias and not perfil)) if sim]
    return {"base": sum(c.values()), "bonus": 0, "componentes": c, "a_pesquisar": falta,
            "porque": " · ".join(f"{t.replace(' · ', ', ')}: {n}" for t, n in zip(dizeres, c.values(), strict=True))}
