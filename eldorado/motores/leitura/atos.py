"""O recorte dos atos (canivete suíço): a edição inteira de um diário em PDF ou texto → um ato por cabeçalho.

Cada ato traz o cabeçalho (o título), o órgão (as linhas logo acima do cabeçalho), o começo do texto (para os vetos
que precisam olhar além do título: um "EDITAL Nº" de licença ambiental tem o mesmo título de um edital de verdade) e o
texto integral até o próximo cabeçalho.
"""
from __future__ import annotations

import re
from typing import Any

CABECALHO = (r"(?m)^[ \t]*((?:EDITAL|AVISO|PORTARIA|DECRETO|LEI|EXTRATO|RESOLU[ÇC][ÃA]O|INSTRU[ÇC][ÃA]O NORMATIVA|TERMO|CHAMAMENTO|CHAMADA|"
             r"ATO|DESPACHO|COMUNICADO|RETIFICA[ÇC][ÃA]O|ERRATA|CONVOCA[ÇC][ÃA]O|SELE[ÇC][ÃA]O|PR[ÊE]MIO|HOMOLOGA[ÇC][ÃA]O|"
             # 16/11/2026 (C-03): os atos de licitação também são cabeçalho — sem eles, a dispensa vizinha entrava no edital
             r"DISPENSA|INEXIGIBILIDADE|CONTRATO|PREG[ÃA]O|LICITA[ÇC][ÃA]O|ADJUDICA[ÇC][ÃA]O|RATIFICA[ÇC][ÃA]O)\b[^\n]{0,140})$")
ORGAO = re.compile(r"(?i)secretaria|fundo|funda[çc][ãa]o|instituto|procuradoria|gabinete|ag[êe]ncia|companhia|conselho|controladoria|prefeitura|"
                   r"c[âa]mara|tribunal|minist[ée]rio|superintend|diretoria|coordena")
# 31/12/2026: a publicação dentro da edição. O Diário da AGM fecha cada uma com «Código Identificador», e o de Goiânia com o número do SEI
FIM_DA_MATERIA = re.compile(r"(?m)^.*?(?:Código Identificador\s*:\s*\w+|SEI Nº \d+v\d+)[ \t]*$|^[ \t]*ESTADO DE GOIÁS[ \t]*$")
# a linha anterior ficou no meio da frase («… SELEÇÃO DE PROJETOS PARA FIRMAR / TERMO DE EXECUÇÃO…»): o que vem é continuação, não ato novo
MEIO_DA_FRASE = re.compile(r"(?i)(?:^|[\s(])(?:de|d[oa]s?|e|o|a|os|as|em|n[oa]s?|ao|à|aos|às|para|por|pel[oa]s?|com|que|ou|n[º°.]|\d+[º°]|primeiro|segundo|"
                           r"[nd]?est[ea]s?|presente|referid[oa]|firmar|conforme|sobre|mediante)$|,$")
# o próprio cabeçalho denuncia o pedaço: «EDITAL, COM RECURSOS…», «PRÊMIO CULTURA VIVA)», «PREMIO-00076, …», «CHAMAMENTO PÚBLICO Nº 1/2026, objetivando o»
PEDACO = re.compile(r"^[A-ZÀ-Ú]+\s*[,)]|^[^(]*\)|^PR[ÊE]MIO-\d|^[^,]*,\s*(?!de \d)[a-zà-ú]")
COMECO_ACIMA = re.compile(r"\b(?:EDITAL|AVISO|EXTRATO|RESULTADO|RETIFICA[ÇC][ÃA]O|HOMOLOGA[ÇC][ÃA]O)(?:\s+[A-ZÀ-Ú]+){0,6}\s*\Z")
# o campo do extrato («CHAMAMENTO PÚBLICO: Celebração sem…»)
ROTULO = re.compile(r"^(?:CHAMAMENTO|CHAMADA)(?:\s+P[ÚU]BLIC[OA])?\s*:|^(?:CHAMAMENTO|CHAMADA)\s+P[ÚU]BLIC[OA]\s*:")


def _titulo_inteiro(corpo: str, cabecalho: str) -> tuple[str, int]:
    """O cabeçalho partido pela quebra de linha, juntado às linhas seguintes («CHAMAMENTO PÚBLICO PARA SELEÇÃO DE / ORGANIZAÇÃO…»), e até onde vai."""
    t, pos = re.sub(r"\s+", " ", cabecalho).strip(), len(cabecalho)
    for _ in range(4):
        m = re.match(r"\s*([^\n]{1,140})", corpo[pos:])
        if not m or len(t) > 200:
            break
        so_uma = " " not in t and re.match(r"(?:DE|D[OA]|P[ÚU]BLIC[OA]|PARA|N[º°])\b", m.group(1))
        if not (so_uma or MEIO_DA_FRASE.search(t) or re.search(r"\s[-–—]$", t)):
            break
        t, pos = f"{t} {' '.join(m.group(1).split()).strip()}", pos + m.end()
    return t[:240], pos


def _titulo_da_materia(texto: str, de: int, ate: int) -> tuple[int, str] | None:
    """A primeira linha em maiúsculas da publicação que não é o nome do órgão («RESULTADO PRELIMINAR DO MÉRITO», «ATA DE JULGAMENTO…»)."""
    for m in re.finditer(r"[^\n]+", texto[de:min(ate, de + 1500)]):
        t = m.group(0).strip()
        letras = re.sub(r"[^A-Za-zÀ-ú]", "", t)
        if len(letras) >= 8 and " " in t and sum(c.isupper() for c in letras) > 0.7 * len(letras) and not ORGAO.search(t) \
                and not re.match(r"(?i)estado de|munic[íi]p|(setor|departamento|comiss[ãa]o|n[úu]cleo|ger[êe]ncia|escola|unidade) ", t):
            return de + m.start() + m.group(0).index(t), t
    return None


def recortar(texto: str, cabecalho: str = CABECALHO, inicio: int = 400, localidade: str | None = None) -> list[dict[str, Any]]:
    """localidade: o padrão do nome que aparece uma vez no começo de cada bloco (o município, num diário de vários) e vale
    para os atos seguintes até o próximo bloco; o grupo 1 é o nome.
    31/12/2026: o cabeçalho que é o meio de uma frase volta para o ato de onde saiu (em três edições reais, 505 atos: 66 tinham o título
    cortado e 22 eram pedaço do ato de cima, e o pedaço virava livro). `ordem` é o número de sempre, que está nos endereços já guardados, e `ordens`
    traz também os números dos pedaços juntados."""
    marcas = list(re.finditer(cabecalho, texto))
    blocos = [(m.start(), re.sub(r"\s+", " ", m.group(1)).strip().title()) for m in re.finditer(localidade, texto)] if localidade else []
    fins = [m.end() for m in FIM_DA_MATERIA.finditer(texto)]
    partes: list[dict[str, Any]] = []                                  # {de, ordens, pedacos}: cada ato, com os pedaços dele
    n_ato = 0
    for n, m in enumerate(marcas):
        fim = marcas[n + 1].start() if n + 1 < len(marcas) else len(texto)
        # o número vem da contagem de sempre: o cabeçalho solto, sem ato, não conta
        ordens = [n_ato := n_ato + 1] if len(texto[m.start():fim].strip()) >= 60 else []
        materia = max((f for f in fins if f <= m.start()), default=0)
        mesma = [p for p in partes[-1:] if p["de"] >= materia and (fins or m.start() - p["de"] < 1500)]
        antes = re.sub(r"\s+", " ", texto[max(materia, m.start() - 160):m.start()]).strip()
        titulo = re.sub(r"\s+", " ", m.group(1)).strip()
        corpo = re.sub(r"\s+", " ", texto[m.start():m.start() + 200])
        if antes and (MEIO_DA_FRASE.search(antes) or PEDACO.search(titulo) or ROTULO.search(corpo)):
            # o cabeçalho começou no fim da linha de cima («FUNDO MUNICIPAL DE CULTURA EDITAL DE / CHAMAMENTO PÚBLICO N° 1/2026»), e não
            # numa citação («… conforme EDITAL DE / CHAMAMENTO PÚBLICO N° 1/2026»)
            acima = COMECO_ACIMA.search(texto, materia, m.start())
            citado = acima and re.search(r"[a-zà-ú,]\s*$", texto[materia:acima.start()])
            if acima and not citado and not (mesma and acima.start() - mesma[0]["de"] < 60):
                partes.append({"de": acima.start(), "cab": acima.group(0).rstrip(), "ordens": ordens, "pedacos": []})
                continue
            if mesma:
                mesma[0]["ordens"] += ordens
                mesma[0]["pedacos"].append(titulo[:120])
                continue
            da_materia = _titulo_da_materia(texto, materia, m.start()) if fins else None
            if da_materia:
                partes.append({"de": da_materia[0], "cab": da_materia[1], "ordens": ordens, "pedacos": [titulo[:120]]})
                continue
        partes.append({"de": m.start(), "cab": m.group(1), "ordens": ordens, "pedacos": []})
    atos = []
    for n, p in enumerate(partes):
        fim = partes[n + 1]["de"] if n + 1 < len(partes) else len(texto)
        corpo = texto[p["de"]:fim].strip()
        if len(corpo) < 60 or not p["ordens"]:                       # cabeçalho solto, sem ato
            continue
        acima = [x.strip() for x in texto[max(0, p["de"] - 400):p["de"]].splitlines() if x.strip()][-4:]
        orgao = " › ".join(x for x in acima if ORGAO.search(x) and len(x) < 140)
        titulo, ate = _titulo_inteiro(corpo, p["cab"])
        depois = re.sub(r"\s+", " ", corpo[ate:])[:inicio].strip()
        if p["pedacos"]:
            depois = " … ".join([depois, *dict.fromkeys(p["pedacos"][:3])])
        lugar = next((nome for pos, nome in reversed(blocos) if pos < p["de"]), "") if blocos else ""
        atos.append({"ordem": p["ordens"][0], "ordens": p["ordens"], "titulo": titulo, "orgao": orgao, "inicio": depois, "texto": corpo, "localidade": lugar})
    return atos


def ato_do_endereco(texto: str, url: str, titulo: str | None) -> str | None:
    """31/12/2026: o texto só do ato que o endereço aponta (`…pdf#ato-390`). A releitura abria a edição inteira e trazia o prazo do edital
    vizinho (67 dos 128 livros nascidos de atos tinham dado de página distante). None quando o recorte não confere com o título: sem a
    certeza de que é o mesmo ato, nada se lê."""
    m = re.search(r"#ato-(\d+)$", url or "")
    if not m:
        return None
    ato = next((a for a in recortar(texto) if int(m.group(1)) in a["ordens"]), None)
    if ato is None:
        return None
    palavras = lambda t: set(re.findall(r"\d+|[^\W\d_]{4,}", (t or "").lower()))  # noqa: E731
    proprias = palavras(titulo)
    comuns = proprias & palavras(f"{ato['titulo']} {ato['orgao']} {ato['texto'][:1500 if ato['ordem'] == int(m.group(1)) else None]}")
    return str(ato["texto"]) if proprias and len(comuns) * 2 >= len(proprias) else None
