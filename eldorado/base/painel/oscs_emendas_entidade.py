"""R135 (titular, 01/01/2027): «Ao ser diagnosticado uma emena e tendo esta associação vinculo no sistema ela deve ser maepada e vinculado o
acompanhamento da emenda».

O Farol só procurava a emenda da associação no arquivo do Onisciente, que traz o exercício corrente. As fichas das entidades de Goiás (R93, R98 e R105)
já tinham as de 2020 em diante, com o pagamento provado, e ninguém as consultava. Aqui sai um arquivo só com as emendas de cada entidade, igual para todo
mundo: a página o lê inteiro e procura a associação dentro do navegador. O CNPJ da associação nunca vai num pedido (R68 e R92)."""

from __future__ import annotations

import re
from typing import Any

CAMPOS = ("chave", "numero", "ano", "esfera", "parlamentar", "valor", "empenhado", "pago", "situacao", "andamento", "termo", "data", "processo", "orgao",
          "finalidade", "fonte")
FASE = {"indicado": 0, "sem pagamento na fonte": 0, "empenhado": 1, "termo publicado": 1, "assinado": 1, "pago": 2}
TERMO = re.compile(r"(?:Termo|Conv[êe]nio|Contrato)[^,;]{0,40}?\b(\d+/\d{4})")
NUMERO = re.compile(r"emenda (?:estadual|municipal|federal) ([\d.]+)")
DESDE = 2020
CORTE = 179              # a ficha guarda só o começo do objeto: a tela diz que o texto foi cortado


def _uma(partes: list[dict[str, Any]]) -> list[Any]:
    """A emenda paga em partes é uma só: o pago e o empenhado se somam, e vale o que a parte mais nova diz."""
    r = max(partes, key=lambda x: (FASE.get(x.get("situacao") or "", 0), str(x.get("data") or ""), x.get("ano") or 0))
    numero = next((m.group(1) for x in partes if (m := NUMERO.search(x.get("mecanismo") or ""))), "")
    chave = str(r.get("em") or "")
    numero = numero or chave.partition("/")[2]
    ano = int(chave[1:5]) if re.match(r"[efm]\d{4}/", chave) else r.get("ano")
    pago = sum(x.get("pago") or (x.get("valor") or 0 if x.get("situacao") == "pago" else 0) for x in partes)
    empenhado = max(sum(x.get("empenhado") or 0 for x in partes), pago)
    destinado = max((x.get("destinado") or 0 for x in partes), default=0)
    and_ = str(r.get("andamento") or "")
    termo = next((m.group(1) for x in partes if (m := TERMO.search(str(x.get("andamento") or "")))), "")
    objeto = next((x["objeto"] for x in partes if x.get("objeto")), "")
    linha = {"chave": chave, "numero": numero, "ano": ano, "esfera": r.get("esfera") or "", "parlamentar": r.get("autor") or r.get("origem") or "",
             "valor": round(destinado or pago or sum(x.get("valor") or 0 for x in partes), 2), "empenhado": round(empenhado, 2), "pago": round(pago, 2),
             "situacao": r.get("situacao") or "", "andamento": and_, "termo": termo, "data": r.get("data") or "",
             "processo": next((x["processo"] for x in partes if x.get("processo")), ""), "orgao": r.get("orgao") or "",
             "finalidade": objeto + "…" * (len(objeto) >= CORTE), "fonte": r.get("fonte") or ""}
    return [linha[k] for k in CAMPOS]


def por_entidade(fichas: dict[str, Any], nomes: dict[str, str], lido_em: Any) -> dict[str, Any]:
    """{CNPJ: [nome, [emenda, …]]}. Fica fora a linha que repete outra (`dup`), a achada só pelo nome (`conf`, R102) e a anterior a 2020."""
    itens: dict[str, Any] = {}
    for cnpj, f in fichas.items():
        grupos: dict[str, list[dict[str, Any]]] = {}
        for i, r in enumerate(f.get("recursos") or []):
            if r.get("tipo") == "emenda" and not r.get("dup") and not r.get("conf") and (r.get("ano") or 0) >= DESDE and r.get("esfera"):
                grupos.setdefault(r.get("em") or f"#{i}", []).append(r)
        if grupos:
            linhas = [_uma(g) for g in grupos.values()]
            itens[cnpj] = [nomes.get(cnpj, ""), sorted(linhas, key=lambda x: (-(x[2] or 0), -(x[5] or 0), x[1]))]
    return {"lido_em": lido_em, "campos": list(CAMPOS), "itens": itens}
