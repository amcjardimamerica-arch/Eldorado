"""A localização de cada livro pelas provas que ele próprio tem (titular, 01/11/2026): a UF, o município e a esfera.

A importação do sistema anterior gravou dados errados (um edital da prefeitura de Colinas do Sul com UF "BR" e esfera
"federal"), e o dado errado separava duas fichas da mesma oportunidade (índices diferentes) ou deixava de separar duas
diferentes. Aqui, cada livro é conferido contra as próprias provas, na ordem de força: a certidão de Território, o site
oficial (o domínio de prefeitura ou de estado) e o órgão. Só corrige o que a prova sustenta; o resto fica como está.
"""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from typing import Any

from ..missao.territorio import cidade_citada, nome_de_cidade

UFS = {"ac": "acre", "al": "alagoas", "ap": "amapa", "am": "amazonas", "ba": "bahia", "ce": "ceara", "df": "distrito federal",
       "es": "espirito santo", "go": "goias", "ma": "maranhao", "mt": "mato grosso", "ms": "mato grosso do sul", "mg": "minas gerais",
       "pa": "para", "pb": "paraiba", "pr": "parana", "pe": "pernambuco", "pi": "piaui", "rj": "rio de janeiro", "rn": "rio grande do norte",
       "rs": "rio grande do sul", "ro": "rondonia", "rr": "roraima", "sc": "santa catarina", "sp": "sao paulo", "se": "sergipe",
       "to": "tocantins"}
NOME_UF = {v: k for k, v in UFS.items()}
# os órgãos estaduais com domínio <sigla>.<uf>.gov.br (não são municípios)
ORGAOS_ESTADUAIS = {"secult", "seduc", "saude", "seds", "segov", "sedi", "casacivil", "fapeg", "fapesc", "fapesp", "fapemig", "faperj",
                    "cultura", "educacao", "esporte", "social", "governo", "diariooficial", "doe", "sefaz", "economia", "sead", "seplan",
                    "agricultura", "meioambiente", "semad", "detran", "pc", "pm", "tj", "mp", "tce", "alego", "al", "assembleia", "sejus",
                    "sigrp", "portal", "www", "sic", "transparencia", "ouvidoria", "fomento", "goiasfomento", "emater", "seinfra", "sedh"}


def _n(t: str | None) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c)).strip()


# 24/12/2026: sem o acento, a preposição «para» é o nome do estado: «Fundo Baobá para Equidade Racial» e «vagas exclusivas para idosos» viravam
# PA, e o livro de Goiânia saía do lote do Claude no Chrome como de outro estado (R70). O estado se escreve «Pará» ou «do Para»
PARA_ESTADO = re.compile(r"(?i)(?<!-)\bpará\b(?! de minas)|\bdo para\b|^\s*para\s*$")       # Grão-Pará é de Santa Catarina


def _uf_de(texto: str | None) -> str | None:
    t = _n(texto)
    m = re.search(r"(?:/|\s-\s|,\s*|\()\s*([a-z]{2})\s*\)?\s*$", t)
    if m and m.group(1) in UFS:
        return m.group(1).upper()
    if t in UFS:
        return t.upper()
    # «Região da AMUREL/SC (Armazém, … Grão-Pará, …)»; «Bacia do Rio Doce (MG/ES)» são dois, e não provam nenhum
    escritas = {s for par in re.findall(r"(?:\b([a-z]{2})\s?)?/\s?([a-z]{2})\b", t) for s in par if s in UFS}
    if len(escritas) == 1:
        return escritas.pop().upper()
    for nome, sigla in sorted(NOME_UF.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{nome}\b", t) and (nome != "para" or PARA_ESTADO.search(unicodedata.normalize("NFC", texto or ""))):
            return sigla.upper()
    return None


def _fala_do_para(lv: dict[str, Any]) -> bool:
    """O livro diz mesmo que é do Pará: no título, no órgão, no território ou no endereço."""
    return any(_uf_de(lv.get(k)) == "PA" for k in ("titulo", "orgao", "territorio")) or any(
        re.search(r"(?i)[./-]pa\.(?:gov|leg|jus|mp|def)\.br|\bpar[aá]\.gov\.br", str(lv.get(k) or "")) for k in ("oficial", "divulgacao"))


def _host(u: str | None) -> str:
    m = re.match(r"https?://(www\.)?([^/]+)", (u or "").strip().lower())
    return m.group(2) if m else ""


def _escrito(cidade: str) -> str:
    """O nome da cidade como se escreve: «MUNICÍPIO DE PADRE BERNARDO» → «Padre Bernardo»."""
    nome = re.sub(r"(?i)^\s*(?:munic[ií]pio|cidade) d[aeo]s? ", "", cidade).split()
    return " ".join(w if not w.isupper() else w.lower() if w in ("DE", "DO", "DA", "DOS", "DAS") else w.capitalize() for w in nome)


def provas(lv: dict[str, Any]) -> dict[str, Any]:
    """O que as provas do livro dizem: {uf, municipio, esfera, motivo} (só o que é sustentado)."""
    out: dict[str, Any] = {}
    ter = _n(lv.get("territorio"))
    if ter:
        if re.search(r"\b(nacional|todo o (territorio|pais|brasil)|brasil)\b", ter) and "/" not in ter:
            out.update(uf="BR", motivo="a certidão de Território (nacional)")
        else:
            m = re.match(r"^(?:municipio de |cidade de )?([a-z' -]{3,60}?)\s*(?:/|\s-\s|,)\s*([a-z]{2})\b", ter)
            # «Nordeste, PE» (o AltEditais) é a região: 45 livros de outros estados tinham a região no lugar da cidade, e a esfera municipal
            cidade = nome_de_cidade(m.group(1).split()) if m and m.group(2) in UFS else None
            if cidade and cidade[0] == m.group(1).strip() and m.group(2).upper() in cidade[1]:
                out.update(uf=m.group(2).upper(), municipio=_escrito(re.split(r"/|\s-\s|,", lv["territorio"])[0]),
                           esfera_mun=True, motivo=f"a certidão de Território ({lv.get('territorio')})")
            elif uf := _uf_de(lv.get("territorio")):
                out.update(uf=uf, motivo=f"a certidão de Território ({lv.get('territorio')})")
    for u in (lv.get("oficial"), lv.get("divulgacao")):
        h = _host(u)
        m = re.match(r"^(?:diariooficial\.)?([a-z0-9-]+)\.([a-z]{2})\.gov\.br$", h)
        if m and m.group(2) in UFS and "uf" not in out:
            out["uf"] = m.group(2).upper()                              # o domínio prova a UF; a esfera municipal exige a
            out.setdefault("motivo", f"o site oficial ({h})")          # certidão com o município ou um órgão municipal
        m2 = re.match(r"^([a-z]+)\.gov\.br$", h)
        if m2 and m2.group(1) in NOME_UF and "uf" not in out:
            out.update(uf=NOME_UF[m2.group(1)].upper(), esfera_est=True, motivo=f"o portal do estado ({h})")
    org = _n(lv.get("orgao"))
    if re.search(r"\b(?:prefeitura(?: municipal)?|fundo municipal[a-z ]*?|camara municipal|secretaria municipal[a-z ]*?) de [a-z' ]{3,40}", org):
        out["esfera_mun"] = True
        if cidade := cidade_citada(lv.get("orgao")):
            out.setdefault("municipio", _escrito(cidade[0]))
        out.setdefault("motivo", f"o órgão ({lv.get('orgao')})")
    elif re.search(r"\b(governo (do estado )?de|secretaria de estado|estado de)\b", org):
        out["esfera_est"] = True
        if "uf" not in out and (uf := _uf_de(lv.get("orgao"))):
            out.update(uf=uf, motivo=f"o órgão ({lv.get('orgao')})")
    if out.get("esfera_mun"):
        out["esfera"] = "municipal"
    elif out.get("esfera_est"):
        out["esfera"] = "estadual"
    return out


def correcoes(con: sqlite3.Connection) -> list[dict[str, Any]]:
    """As correções de localização sustentadas pelas provas: [{livro_id, uf?, municipio?, esfera?, motivo}]."""
    con.row_factory = sqlite3.Row
    linhas = con.execute(
        "SELECT l.id, l.titulo, l.orgao, l.uf AS uf_l, l.link_oficial AS oficial, l.link_divulgacao AS divulgacao, "
        "d.uf AS uf_d, d.municipio, d.esfera, "
        "(SELECT c.valor FROM certidao c WHERE c.livro_id = l.id AND c.item = 'Território' AND c.situacao = 'comprovado' "
        "ORDER BY c.id DESC LIMIT 1) AS territorio "
        "FROM livro l JOIN livro_dados d ON d.livro_id = l.id WHERE l.situacao NOT IN ('excluido', 'unido')").fetchall()
    con.row_factory = None
    saida = []
    for r in linhas:
        lv = dict(r)
        p = provas(lv)
        c: dict[str, Any] = {}
        uf_atual = (lv["uf_l"] or lv["uf_d"] or "").upper()
        if p.get("uf") and p["uf"] != uf_atual and not (p["uf"] == "BR" and p.get("esfera") == "municipal"):
            if p["uf"] != "BR" or uf_atual in ("", "NONE") or (uf_atual == "PA" and not _fala_do_para(lv)):   # o PA que veio da preposição
                c["uf"] = p["uf"]
        if p.get("municipio") and not (lv["municipio"] or "").strip():
            c["municipio"] = p["municipio"]
        if p.get("esfera") and p["esfera"] != (lv["esfera"] or "") and (lv["esfera"] or "") != "privada":   # o financiador privado fica
            c["esfera"] = p["esfera"]
        if c:
            saida.append({"livro_id": lv["id"], **c, "motivo": p.get("motivo") or "as provas do livro"})
    return saida
