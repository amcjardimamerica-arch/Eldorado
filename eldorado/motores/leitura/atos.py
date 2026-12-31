"""O recorte dos atos (canivete suíço): a edição inteira de um diário em PDF ou texto → um ato por cabeçalho.

Cada ato traz o cabeçalho (o título), o órgão (as linhas logo acima do cabeçalho), o começo do texto (para os vetos
que precisam olhar além do título: um "EDITAL Nº" de licença ambiental tem o mesmo título de um edital de verdade) e o
texto integral até o próximo cabeçalho.
"""
from __future__ import annotations

import re

CABECALHO = (r"(?m)^[ \t]*((?:EDITAL|AVISO|PORTARIA|DECRETO|LEI|EXTRATO|RESOLU[ÇC][ÃA]O|INSTRU[ÇC][ÃA]O NORMATIVA|TERMO|CHAMAMENTO|CHAMADA|"
             r"ATO|DESPACHO|COMUNICADO|RETIFICA[ÇC][ÃA]O|ERRATA|CONVOCA[ÇC][ÃA]O|SELE[ÇC][ÃA]O|PR[ÊE]MIO|HOMOLOGA[ÇC][ÃA]O|"
             # 16/11/2026 (C-03): os atos de licitação também são cabeçalho — sem eles, a dispensa vizinha entrava no edital
             r"DISPENSA|INEXIGIBILIDADE|CONTRATO|PREG[ÃA]O|LICITA[ÇC][ÃA]O|ADJUDICA[ÇC][ÃA]O|RATIFICA[ÇC][ÃA]O)\b[^\n]{0,140})$")
ORGAO = re.compile(r"(?i)secretaria|fundo|funda[çc][ãa]o|instituto|procuradoria|gabinete|ag[êe]ncia|companhia|conselho|controladoria|prefeitura|"
                   r"c[âa]mara|tribunal|minist[ée]rio|superintend|diretoria|coordena")


def recortar(texto: str, cabecalho: str = CABECALHO, inicio: int = 400, localidade: str | None = None) -> list[dict[str, str | int]]:
    """localidade: o padrão do nome que aparece uma vez no começo de cada bloco (o município, num diário de vários) e vale
    para os atos seguintes até o próximo bloco; o grupo 1 é o nome."""
    marcas = list(re.finditer(cabecalho, texto))
    blocos = [(m.start(), re.sub(r"\s+", " ", m.group(1)).strip().title()) for m in re.finditer(localidade, texto)] if localidade else []
    atos = []
    for n, m in enumerate(marcas):
        fim = marcas[n + 1].start() if n + 1 < len(marcas) else len(texto)
        corpo = texto[m.start():fim].strip()
        if len(corpo) < 60:                                          # cabeçalho solto, sem ato
            continue
        acima = [x.strip() for x in texto[max(0, m.start() - 400):m.start()].splitlines() if x.strip()][-4:]
        orgao = " › ".join(x for x in acima if ORGAO.search(x) and len(x) < 140)
        depois = re.sub(r"\s+", " ", corpo[len(m.group(1)):])[:inicio].strip()
        lugar = next((nome for pos, nome in reversed(blocos) if pos < m.start()), "") if blocos else ""
        atos.append({"ordem": len(atos) + 1, "titulo": re.sub(r"\s+", " ", m.group(1)).strip(), "orgao": orgao, "inicio": depois,
                     "texto": corpo, "localidade": lugar})
    return atos


def ato_do_endereco(texto: str, url: str, titulo: str | None) -> str | None:
    """31/12/2026: o texto só do ato que o endereço aponta (`…pdf#ato-390`). A releitura abria a edição inteira e trazia o prazo do edital
    vizinho (67 dos 128 livros nascidos de atos tinham dado de página distante). None quando o recorte não confere com o título: sem a
    certeza de que é o mesmo ato, nada se lê."""
    m = re.search(r"#ato-(\d+)$", url or "")
    if not m:
        return None
    ato = next((a for a in recortar(texto) if a["ordem"] == int(m.group(1))), None)
    if ato is None:
        return None
    palavras = lambda t: set(re.findall(r"\d+|[^\W\d_]{4,}", (t or "").lower()))  # noqa: E731
    proprias = palavras(titulo)
    comuns = proprias & palavras(f"{ato['titulo']} {ato['orgao']} {ato['texto'][:1500]}")
    return str(ato["texto"]) if proprias and len(comuns) * 2 >= len(proprias) else None
