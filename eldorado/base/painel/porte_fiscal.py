"""24/12/2026 (titular: «envie para o Eldorado na parte de empresas e inclua no cadastro de contato de cada a opção do site»):
a receita, os impostos e o que cabe em cada lei, das grandes empresas com matriz em Goiás, na ficha da empresa.

O que foi PUBLICADO (a receita com a fonte, o imposto do balanço) e o que é ESTIMATIVA NOSSA (a faixa e o método) ficam
separados do arquivo até a tela: o imposto pago por empresa é sigiloso, e a faixa não é dado declarado por ela.
O CNPJ de oito dígitos identifica a empresa: a ficha da matriz vale para as linhas da mesma empresa que não têm o dado."""
from __future__ import annotations

import re
from typing import Any

# o que cabe a uma associação em 2027, sobre o IRPJ de 15% (LC 242/2026; LC 224/2025, artigo 4º; LC 222/2025)
LEIS_2027 = (("rouanet", "Lei Rouanet", 4.0, "cultura, com projeto aprovado no Salic"),
             ("esporte", "Lei de Incentivo ao Esporte", 2.0, "esporte, com projeto aprovado no Ministério do Esporte"),
             ("fia", "Fundo da Criança e do Adolescente", 0.8, "projeto chancelado pelo conselho"),
             ("idoso", "Fundo da Pessoa Idosa", 0.8, "projeto chancelado pelo conselho"))
AVISO = ("Estimativa nossa, em ordem de grandeza: serve para escolher a quem procurar, não para escrever em ofício. Confirmar com a "
         "contabilidade da empresa.")
ICMS = "o Goyazes abate o ICMS do patrocinador, com projeto aprovado e autorização da Economia. Não há percentual por empresa, só um total por ano."


def _din(v: float) -> str:
    n, s = (v / 1e9, " bi") if v >= 1e9 else (v / 1e6, " mi") if v >= 1e6 else (v / 1e3, " mil") if v >= 1e3 else (v, "")
    return f"R$ {n:.0f}{s}" if s in ("", " mil") else f"R$ {n:.1f}{s}".replace(".", ",")


def _faixa(a: float, b: float) -> str:
    return _din(a) if round(a) == round(b) else f"{_din(a)} a {_din(b)}"


def potencial(p: dict[str, Any]) -> dict[str, Any]:
    """Quanto a empresa pode direcionar por ano, no formato que a tela já lê; sem base, o motivo."""
    rec, imp, des = p.get("receita") or {}, p.get("impostos") or {}, p.get("destinacao") or {}
    caminho = str(des.get("caminho") or "")
    if caminho.startswith("Fundo social"):
        return {"apurou": False,
                "motivo": "cooperativa, sem IRPJ a destinar — o resultado com o cooperado não paga IRPJ; o caminho é o fundo social ou o patrocínio"}
    if caminho.startswith("Estatal"):
        return {"apurou": False, "motivo": "estatal, só por edital — o apoio sai por edital ou chamamento público"}
    if "prejuízo" in caminho:
        return {"apurou": False, "motivo": "prejuízo, sem IRPJ a destinar — o último balanço fechou no prejuízo"}
    lucros = [x / 0.34 for x in imp.get("irpj_csll") or []] + ([des["lucro"]] if des.get("lucro") else [])
    if not lucros or max(lucros) <= 0 or not rec.get("valor"):
        return {"apurou": False, "motivo": "sem lucro apurado para estimar"}
    lo, hi = min(lucros), max(lucros)
    publicada = rec.get("tipo") == "publicada"
    fmin, fmax = (rec["valor"], rec["valor"]) if publicada else (rec["min"], rec["max"])
    base = (f"receita publicada{' de ' + str(rec['ano']) if rec.get('ano') else ''}: {_din(rec['valor'])}" if publicada else
            f"receita estimada por nós, entre {_din(fmin)} e {_din(fmax)}")
    leis = {k: {"nome": n, "serve_para": s, "limite_pct": t, "min": round(lo * .15 * t / 100), "max": round(hi * .15 * t / 100)}
            for k, n, t, s in LEIS_2027}
    teto = round(sum(x["limite_pct"] for x in leis.values()), 1)
    como = "; ".join(x for x in (f"IRPJ e CSLL de {_faixa(*imp['irpj_csll'])} por ano" if imp.get("irpj_csll") else "",
                                 f"{des['lucro_de']}: {_din(des['lucro'])}" if des.get("lucro") else "") if x)
    return {"apurou": True, "origem": "porte_fiscal", "confianca": "alta" if publicada else rec.get("confianca"), "base_do_calculo": base,
            "faturamento": {"min": fmin, "max": fmax}, "lucro_estimado": {"min": round(lo), "max": round(hi)},
            "irpj": {"devido_min": round(lo * .15), "devido_max": round(hi * .15), "teto_pct": teto, "por_lei": leis,
                     "direcionavel_min": sum(x["min"] for x in leis.values()), "direcionavel_max": sum(x["max"] for x in leis.values()),
                     "regra": "dedução sobre o IRPJ de 15%, só para empresa no lucro real"},
            "icms": {"direcionavel_min": None, "direcionavel_max": None, "estado": "GO", "situacao": "a confirmar", "porque": ICMS},
            "passos": [base, f"lucro tributável de {_faixa(lo, hi)} ({como})", f"IRPJ de 15% sobre esse lucro: {_faixa(lo * .15, hi * .15)}",
                       f"até {str(teto).replace('.', ',')}% disso pode ir para as quatro leis que cabem a uma associação em 2027"],
            "aviso": AVISO}


def _raiz(e: dict) -> str:
    c = re.sub(r"\D", "", str((e.get("cadastro") or {}).get("cnpj") or ""))
    return c[:8] if len(c) in (8, 14) else ""


def aplicar(empresas: list[dict[str, Any]]) -> None:
    """O site e a receita na ficha de todas as linhas da mesma empresa (o CNPJ de oito dígitos); o potencial pela receita e
    pelos impostos, onde ele não existia ou onde a receita é publicada (o antigo vinha só do capital social)."""
    grupos: dict[str, list[dict]] = {}
    for e in empresas:
        if _raiz(e):
            grupos.setdefault(_raiz(e), []).append(e)
    for linhas in grupos.values():
        site = next((e["site"] for e in linhas if e.get("site")), None)
        porte = next((e["porte_fiscal"] for e in linhas if e.get("porte_fiscal")), None)
        for e in linhas:
            if site and not e.get("site"):
                e["site"], e["site_da_matriz"] = site, True
            if not porte:
                continue
            e["porte_fiscal"] = porte
            if (porte.get("receita") or {}).get("tipo") == "publicada" or not (e.get("potencial") or {}).get("apurou"):
                e["potencial"] = potencial(porte)
