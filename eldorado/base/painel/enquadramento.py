"""O Enquadramento: quais oportunidades abertas servem à associação (22/12/2026, auditoria). A aba existia desde o painel
anterior e estava vazia: nada no sistema comparava o edital com quem se inscreve. Aqui a aptidão (eldorado/base/missao/
aptidao.py) é aplicada a cada livro aberto pela régua única (R46) e aos mecanismos permanentes (R60), e a mesma
oportunidade repetida em vários livros aparece uma vez só, com a conta das repetidas. Só leitura: nada muda na Biblioteca."""
from __future__ import annotations

import html
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date
from typing import Any
from urllib.parse import urlsplit

from ..cartorio.edicao import aberturas
from ..missao import aptidao as A
from ..missao.territorio import _norm

ORDEM = {c: i for i, c in enumerate(("apta", "condicao", "conferir", "mecanismo", "nao_apta"))}
# as decisões do Chrome que confirmam o livro (as três últimas são da herança, antes de «valido»)
LIDAS = ("valido", "aberta", "itens_do_edital", "valida_aberta", "ouro")
# sites que hospedam editais de muitos financiadores: o domínio não identifica a oportunidade, só o endereço inteiro
COMPARTILHADOS = re.compile(r"(?:^|\.)(?:prosas|gov|leg|jus|mp|simbi|alteditais|capitaai|terceirosetor|captadores|observatorio3setor|conjunta|capta|"
                            r"filantropia|escolaaberta3setor|archdaily|google|grantsmanagement|blogspot|wordpress)\b")


# 24/12/2026: o edital achado na página de outro órgão herdava o nome dela (o do MPF saía como Tribunal de Justiça).
# O endereço oficial diz de quem é: (o endereço, o que o nome precisa ter, o nome certo)
_DONO = (("mpf.mp.br", "federal", "Ministério Público Federal"), ("mpt.mp.br", "trabalho", "Ministério Público do Trabalho"),
         ("goiania.go.gov.br", "goiania", "Prefeitura de Goiânia"))


def orgao_do_endereco(link: str | None, orgao: str) -> str:
    host = re.sub(r"^https?://([^/:?#]+).*$", r"\1", str(link or "").lower())
    for dominio, marca, nome in _DONO:
        if (host == dominio or host.endswith("." + dominio)) and marca not in _norm(orgao):
            return nome
    return orgao


def leituras_do_chrome(bib: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    """{livro: (a decisão, o parecer)} da última leitura do Chrome de cada livro."""
    try:
        cols = {r[1] for r in bib.execute("PRAGMA table_info(veredito)")}
        campo, hora = "motivo" if "motivo" in cols else "NULL", "em" if "em" in cols else "NULL"
        abertas = aberturas(bib)                       # 25/12/2026: o que o Claude leu da edição passada não descreve a que abriu depois
        return {r[0]: (r[1], r[2] or "") for r in
                bib.execute(f"SELECT livro_id, decisao, {campo}, {hora} FROM veredito WHERE origem LIKE '%chrome%' ORDER BY rowid")
                if (r[3] or "") >= abertas.get(r[0], "")}
    except sqlite3.Error:
        return {}


def chave(link: str | None, titulo: str) -> str:
    """A mesma oportunidade: o mesmo financiador (o nome do site oficial próprio) ou, nos sites compartilhados, o mesmo endereço."""
    u = urlsplit(link or "")
    host = u.netloc.lower().removeprefix("www.")
    if not host:
        return "t:" + " ".join(titulo.lower().split())[:120]
    if COMPARTILHADOS.search(host):
        return f"{host}{u.path.rstrip('/').lower()}?{u.query}"
    return re.split(r"\.", host)[-3 if re.search(r"\.(?:com|org|net|edu)\.[a-z]{2}$", host) and host.count(".") > 1 else -2]


def montar(bib: sqlite3.Connection, abertos: list[Any], mecanismos: list[Any], certs: dict[str, dict[str, str]], hoje: str,
           assoc: dict[str, Any] | None = None) -> dict[str, Any]:
    """{'enquadramento': [um registro da associação], 'conta': {classe: n}, 'fora': {livro: o motivo de não servir}}. `abertos` e `mecanismos` são as linhas da
    Biblioteca; `certs` = {livro: {item: valor}}."""
    a = assoc or A.associacao()
    ditos = leituras_do_chrome(bib)
    hj = date.fromisoformat(hoje)
    grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
    conta: Counter[str] = Counter()
    fora: Counter[str] = Counter()
    motivo_fora: dict[str, str] = {}
    for r, tipo in [(x, "") for x in abertos] + [(x, "mecanismo") for x in mecanismos]:
        d = {k: r[k] for k in r.keys()}
        decisao, parecer = ditos.get(d["id"], ("", ""))
        c = certs.get(d["id"], {})
        # a ficha do catálogo da titular (R44) sem prazo é o caminho até o dinheiro, não um edital aberto: na produção, 8 delas
        # apareciam entre as oportunidades a disputar
        if d["id"].startswith("captacao-") and not d.get("inscricao_fim"):
            tipo = "mecanismo"
        livro = {**d, "tipo_livro": tipo or d.get("tipo_livro")}
        r_ = A.avaliar(livro, c, parecer, decisao in LIDAS, hj, a)
        conta[r_["classe"]] += 1
        if r_["classe"] == "nao_apta":
            fora[r_["barreira"]] += 1
            motivo_fora[d["id"]] = str((r_["motivos"] or [r_["barreira"]])[-1])[:200]
            continue
        link = d.get("link_oficial") or d.get("link_divulgacao")
        fim = d.get("inscricao_fim")
        ficha = {"id": d["id"], "titulo": html.unescape(d["titulo"] or "").strip(),
                 # o edital diz antes do endereço; sem nome no livro, vale o certificado pelo Cartório (R140)
                 "orgao": d["orgao"] if d.get("orgao_lido") else orgao_do_endereco(link, d.get("orgao") or c.get("Órgão / financiador") or ""),
                 "classe": r_["classe"], "rotulo": r_["rotulo"],
                 "nota": r_["nota"] - (15 if r_["sem_dinheiro"] else 0), "sem_dinheiro": r_["sem_dinheiro"], "motivos": r_["motivos"],
                 "condicoes": r_["condicoes"], "fim": fim, "valor": c.get("Valor") or "", "objeto": c.get("Objeto") or "",
                 "estrela": d.get("estrela") or "", "url": link, "etapa": d.get("fase") or "", "iguais": []}
        # o mecanismo se junta pela fonte do dinheiro (o órgão e o link), não pelo tema do projeto: 60 fichas são ~12 caminhos
        grupos[("m:" if r_["classe"] == "mecanismo" else "") + chave(link, d["titulo"] or "")].append(ficha)
    saida = []
    for g in grupos.values():
        g.sort(key=lambda x: (ORDEM[x["classe"]], -x["nota"], x["fim"] or "9999", -len(x["valor"])))
        primeiro, *resto = g
        com = [x for x in g if x["classe"] == "condicao"]     # a leitura mais cuidadosa vale para o grupo: a condição que um livro
        if primeiro["classe"] == "apta" and com:              # aponta não some porque outro livro da mesma oportunidade não a leu
            dela = max(com, key=lambda x: sum(map(len, x["motivos"])))
            primeiro.update({k: dela[k] for k in ("classe", "rotulo", "nota", "motivos")},
                            condicoes=list(dict.fromkeys(c for x in com for c in x["condicoes"])))
        primeiro["iguais"] = [{"id": x["id"], "titulo": x["titulo"]} for x in resto]
        saida.append(primeiro)
    saida.sort(key=lambda x: (ORDEM[x["classe"]], -x["nota"], x["fim"] or "9999"))
    por = Counter(x["classe"] for x in saida)
    return {"conta": dict(conta), "fora": motivo_fora, "enquadramento": [{
        "associacao": a["id"], "nome": a["nome"], "areas": [], "territorios": [f"{a['municipio']}/{a['uf']}", "Goiás", "nacional", "internacional"],
        "avaliadas": sum(conta.values()), "livros_por_classe": dict(conta), "oportunidades_por_classe": dict(por),
        "fora_por_motivo": dict(fora.most_common()), "editais": saida}]}
