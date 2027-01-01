"""A gestão da captação no Farol: as regras públicas que a página usa (titular, 24/12/2026, R73).

O questionário, as ideias de plano, as inscrições permanentes, a lei de cada fase, os incentivos, os feriados e a leitura dos
critérios de cada edital ficam em config/farol_gestao/, um arquivo por assunto, com a fonte e a data da conferência. Aqui eles
são reunidos em dados/farol_gestao.json, e as empresas de Goiás já pesquisadas (R66) em dados/farol_empresas.json, só com o
que serve à visita de captação e sem o quadro de sócios. Nada da associação passa por aqui: as respostas, as provas, os
processos e as visitas ficam no navegador dela (R68).
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from . import acervo
from .casos import cadastros_permanentes, parametros, roteiro_do_mp

ARQUIVOS = {"questionario": "config/farol_gestao/questionario.json",
            "planos": "config/farol_gestao/planos.json",
            "inscricoes": "config/farol_gestao/inscricoes.json",
            "fases": "config/farol_gestao/fases.json",
            "incentivos": "config/farol_gestao/incentivos.json",
            "ferramentas": "config/farol_gestao/ferramentas.json",
            "feriados": "config/farol_gestao/feriados.json",
            "leituras": "config/farol_gestao/leituras.json",
            "continuos": "config/farol_gestao/continuos.json",
            "historico": "config/farol_gestao/historico.json",
            "prontos": "config/farol_gestao/prontos.json",
            "feitos": "config/farol_gestao/feitos.json",
            "feitos_casos": "config/farol_gestao/feitos_casos.json",
            "tributos": "config/farol_gestao/tributos.json",
            "recursos": "config/farol_gestao/recursos.json"}
_EMPRESA = ("nome_fantasia", "municipio", "endereco", "telefone", "email", "regime", "site", "grupo")


def _ler(raiz: Path | str, nome: str) -> Any:
    d = json.loads((Path(raiz) / ARQUIVOS[nome]).read_text(encoding="utf-8"))
    return d["itens"] if "itens" in d else {k: v for k, v in d.items() if k != "o_que_e"}


def para_a_pagina(raiz: Path | str = ".") -> dict[str, Any]:
    """Tudo o que a gestão usa e que é público, num arquivo só."""
    saida: dict[str, Any] = {n: _ler(raiz, n) for n in ARQUIVOS}
    saida["feitos"] = {"formatos": saida["feitos"]["formatos"],               # as palavras de busca ficam só no repositório (farol/feitos.py)
                       "modelos": [{k: v for k, v in m.items() if k not in ("busca", "fora")} for m in saida["feitos"]["modelos"]]}
    saida["inscricoes"] = [*saida["inscricoes"], *cadastros_permanentes()]     # os do Ministério Público têm registro próprio
    saida["roteiro_mp"] = roteiro_do_mp()
    prm = parametros()
    saida["areas"] = {a["id"]: a["nome"] for a in prm["area"]}
    saida["areas_padrao"] = {a["id"]: a["padrao"] for a in prm["area"] if a["id"] != "qualquer"}
    citam = {k: v for k, v in saida.items() if k not in ("leituras", "feitos_casos")}
    saida["acervo"] = {**acervo.para_a_pagina(raiz), "ligas": acervo.ligas(citam, raiz)}   # R120
    return saida


def empresas(raiz: Path | str = ".") -> list[dict[str, Any]]:
    """As empresas com matriz em Goiás pesquisadas para o Interceptador: o contato público e o que apoiam."""
    por: dict[str, dict[str, Any]] = {}
    base = Path(raiz) / "verificacao/empresas"
    for p in sorted([*base.glob("cadastro-*.json"), *(base / "importados").glob("cadastro-*.json")]):
        try:
            lista = json.loads(p.read_text(encoding="utf-8")).get("empresas") or []
        except (OSError, ValueError, AttributeError):
            continue
        for x in lista if isinstance(lista, list) else []:
            if not isinstance(x, dict) or not x.get("cnpj"):
                continue
            esg = x.get("esg") or {}
            por[x["cnpj"]] = {"id": x["cnpj"], "nome": x.get("nome_fantasia") or x.get("razao_social"), "razao_social": x.get("razao_social"),
                              "cnae": x.get("cnae_principal"), **{k: x[k] for k in _EMPRESA if x.get(k)},
                              "esg": {k: esg[k] for k in ("classe", "resumo", "prova", "instituto", "apoios", "canal") if esg.get(k)},
                              "porta": x.get("porta") or {}, "conferido_em": x.get("pesquisado_em") or x.get("lido_em")}
    return sorted(por.values(), key=lambda x: str(x["nome"]))


def criterios(bib: sqlite3.Connection, ids: list[str], raiz: Path | str = ".") -> dict[str, dict[str, Any]]:
    """A leitura do sistema, só para o edital que o Claude ainda não leu (a leitura dele, com o trecho, vale mais)."""
    from .criterios import dos_livros
    lidas = _ler(raiz, "leituras")["leituras"]
    return dos_livros(bib, [i for i in ids if not (lidas.get(i) or {}).get("criterios")])


def resultados(raiz: Path | str = ".") -> dict[str, Any]:
    """O que a busca de resultados achou (farol/resultados.py): vale para todas as oportunidades, não diz quem se inscreveu."""
    from .resultados import publicar
    p = Path(raiz) / "verificacao/farol_resultados.json"
    try:
        registro = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        registro = {"casos": {}}
    return publicar(registro)


def preparo(casos: dict[str, dict[str, Any]], raiz: Path | str = ".") -> dict[str, Any]:
    """O preparo público de cada caso (R78): os modelos do órgão, o texto escrito para o edital, o que a leitura dele diz sobre valor, prazo e
    critérios (para a conferência final), os números dos bairros e os preços de compras públicas. Nada da associação passa por aqui."""
    from .preparo import PASTA, PLANOS, publicar
    lidas = _ler(raiz, "leituras")["leituras"]
    prontos = publicar(Path(raiz) / PASTA, list(casos), Path(raiz) / PLANOS)
    for i, f in casos.items():
        lt, ls = lidas.get(i) or {}, f.get("criterios_lidos") or {}
        cr = lt.get("criterios") or ls.get("criterios") or []
        leitura = {"criterios": [{"nome": c["nome"], "peso": c.get("peso")} for c in cr], "valor_projeto": lt.get("valor_projeto") or ls.get("valor_projeto"),
                   "duracao_max_meses": lt.get("duracao_max_meses")}
        leitura = {k: v for k, v in leitura.items() if v}
        if leitura:
            prontos.setdefault(i, {})["leitura"] = leitura
    saida: dict[str, Any] = {"casos": prontos}
    for nome in ("bairros", "precos"):
        try:
            saida[nome] = json.loads((Path(raiz) / f"verificacao/farol_{nome}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saida[nome] = None
    return saida
