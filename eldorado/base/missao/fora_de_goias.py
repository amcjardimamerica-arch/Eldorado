"""O edital de GOVERNO de outro estado (ou da capital dele): guardado, sem ocupar a leitura do Claude (R70, titular, 24/12/2026).

A R52 mantém essas oportunidades no sistema, e continua valendo. O que muda é a fila: em 30 dias foram 728 livros desse tipo e
280 leituras do Chrome, para 7 válidos. O edital de fundação, empresa ou órgão nacional com sede em outro estado NÃO é deste
grupo: segue o caminho normal, e o que o texto do edital diz aberto a todo o país já vem com a abrangência «nacional».
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from . import regras_portao as R

ABRANGENCIAS = ("estadual_outro_estado", "capital_outro_estado")
_DE_CASA = {"GO", "BR", "IN", ""}
_ORGAO_ESTADUAL = re.compile(r"(?i)\bsecult\b|\bsecretaria\b|\bgoverno\b|\bfunda[çc][ãa]o (?:de cultura|cultural|estadual|\w+ de esporte)\b|"
                             r"\bestado\b|\bestadual\b")


def _estado_nomeado(texto: str) -> str | None:
    """A UF do estado que dá nome ao órgão («SECULT PARAÍBA», «Secretaria de Estado da Cultura do Maranhão»); None sem um só."""
    if not _ORGAO_ESTADUAL.search(texto or ""):
        return None
    ufs = {uf for nome, uf in R._ESTADOS if re.search(rf"(?i)(?<![\wÀ-ú]){nome}(?![\wÀ-ú])", texto)}
    return ufs.pop() if len(ufs) == 1 else None


def publica_de_outro_estado(item: dict[str, Any]) -> bool:
    """Na entrada do motor que pede só Goiás e nacional: o item é de governo de outro estado ou de capital de fora?"""
    from ..cartorio.auditoria import territorio
    from .portao import _publica
    orgao = str(item.get("orgao") or "")
    uf = str(item.get("uf") or "").upper() or _estado_nomeado(orgao) or ""
    if uf in {"BRASIL", "NACIONAL", "INTERNACIONAL"}:
        uf = "BR"
    link = item.get("url") or item.get("link_oficial")
    ab, _ = territorio({"titulo": item.get("titulo"), "orgao": orgao, "uf": uf, "link_oficial": link}, {})
    return ab in ABRANGENCIAS and _publica({**item, "link_oficial": link, "url": None})


# a prova de que quem publica é governo: o endereço oficial do estado ou da cidade, ou o órgão no nome. Só a etiqueta do livro não
# basta: dos 47 marcados de fora em 23/12, chamadas do CNPq, da Itaipu e de institutos nacionais estavam com o estado errado
_GOVERNO = re.compile(r"(?i)\bsecretaria\b|\bsec(?:ult|el|ti|ties|ma|et|ec)\b|\bsecult[- ]|\bgoverno d[oe]\b|\bprefeitura\b|\bmunicipal\b|\bfape\w{1,4}\b|"
                      r"\bfunda[çc][ãa]o (?:cultural|de cultura|estadual)\b|\bfuncap\b|\bmapa cultural\b|di[áa]rio oficial")
_HOST = re.compile(r"https?://[^/\s]*?\.([a-z]{2})\.(?:gov|leg)\.br", re.I)
# 24/12/2026 (manutenção): as fundações estaduais de amparo à pesquisa (menos a de Goiás). A esfera lida na página errava («FAPEMIG:
# internacional», «FACEPE: federal», «São Luís: federal»), e o edital ia ao lote; o endereço oficial e a fundação dizem quem publica
_AMPARO = re.compile(r"(?i)\b(?:fapac|fapeal|fapeam|fapeap|fapesb|funcap|fapdf|fapes|fapema|fapemat|fundect|fapemig|fapespa|fapesq|facepe|fapepi|faperj|"
                     r"fapern|fapergs|fapero|faperr|fapesc|fapesp|fapitec|fapt|funda[çc][ãa]o arauc[áa]ria)\b")
_NACIONAL = re.compile(r"(?i)\b(?:cnpq|capes|finep|mcti)\b")                   # a chamada conjunta com órgão nacional: na dúvida, vai ao lote


def so_guardado(livro_id: str, abrangencia: str | None, esfera: str | None, texto: str) -> bool:
    """Na fila do Claude: o livro de governo de outro estado, ou de capital de fora, fica guardado, sem ir ao lote. O catálogo das
    oportunidades conhecidas (R44) não entra. Na dúvida sobre quem publica, o livro vai ao lote."""
    if str(livro_id).startswith("captacao-") or (abrangencia or "") not in ABRANGENCIAS:
        return False
    ufs = {m.group(1).upper() for m in _HOST.finditer(texto or "")} - {"IN"}      # in.gov.br é a Imprensa Nacional, não um estado
    nome = re.sub(r"https?://\S+", " ", texto or "")
    if ufs or (_AMPARO.search(nome) and not _NACIONAL.search(nome)):
        return "GO" not in ufs
    return bool(re.search(r"(?i)estadual|municipal", esfera or "") and _GOVERNO.search(nome))


# 31/12/2026 (parecer dos motores, R27/R52): a cidade de fora pela própria ficha do site de divulgação. O achado nascia «BR» e sem órgão, e a
# prefeitura só aparecia no título da página, no resumo, na ficha ou no endereço cortado (Aracati, do Ceará, entrou como Brasil)
_COMO_APLICAR = re.compile(r"(?i)^como aplicar no edital (.{3,120})")
_PALAVRAS = r"(?:[A-ZÀ-Ý][\wÀ-ÿ'’]+|d[aeo]s?|e)"
_CIDADE_UF = re.compile(rf"({_PALAVRAS}(?:[ -]{_PALAVRAS}){{0,6}})\s*(?:/|\(|[-–—,] ?)\s*({'|'.join(sorted(R.UFS))})\b")
_ONDE = re.compile(rf"\bonde\b[\s:–-]*([^·|]{{3,50}}?)\s*·\s*({'|'.join(sorted(R.UFS))})\b")                      # Farol Cultural: «onde Itambé · PR»
_UF_MUNICIPAL = re.compile(rf"({'|'.join(sorted(R.UFS))}) \(Municipal\)")                                         # Licitário: «CE (Municipal)»
_ABRANGENCIA = re.compile(r"(?i)\babrang[êe]ncia\s*:?\s*nacional\b")          # Farol Cultural: «abrangência Nacional»
_NO_ENDERECO = re.compile(r"[-/](?:prefeitura-municipal|prefeitura|municipio)-(?:d[aeo]-)?([a-z][a-z-]{3,60})")
_ESTANCIA = re.compile(r"(?i)\best[âa]ncia (?:tur[íi]stica|hidromineral|balne[áa]ria|clim[áa]tica) (?:d[aeo]s? )?")      # é o título da cidade, não o nome
# o município no singular: «municípios de todo o Brasil» é a quem o edital serve, não quem publica;
# «municipal» só junto do órgão ou do edital: as «escolas municipais» são quem o projeto atende
_E_PUBLICO = re.compile(r"(?i)prefeitura(?!s)|\bmunic[íi]pio\b|\((?:municipal)\)|\b(?:secretarias?|sec\.?|governo|gest[ãa]o|edita(?:l|is)|funda[çc][ãa]o|"
                        r"conselhos?|fundos?|c[âa]mara|lei|decreto|programa|concurso|pr[êe]mio|chamada|chamamento|"
                        r"sele[çc][ãa]o)(?: p[úu]blic[oa]| cultura(?:l|is)){0,2} municipa(?:l|is)\b"
                        r"|chamamento p[úu]blico|\bpnab\b|aldir blanc|\bcmd|\bfmd")
_ETIQUETA_PUBLICO = re.compile(r"20\d\dP[úu]blico\b")            # AltEditais: «até 09/11/2026Público»; o «público jovem» do texto não prova nada
# quem publica é a prefeitura, dito com o nome: vale mesmo quando a ficha cita um instituto ou o ministério (não a mera parceria com ela)
_DA_PREFEITURA = re.compile(r"(?i)(?<!com a )\bprefeitura(?!s)\b|\bsec(?:retaria|\.)? municipal|\bgoverno municipal|\(Municipal\)"
                            r"|\bfunda[çc][ãa]o municipal|(?:^|[·|—:])\s*munic[íi]pio d[aeo]"
                            # «Edital de Chamamento Público nº 3/2026 do Município de X» e «Secretaria de Cultura de X/UF»
                            r"|\b(?:edital|chamamento p[úu]blico|aldir blanc|pnab)(?: de chamamento p[úu]blico| n[º°o.]*\s?[\d/.-]+| 20\d\d)*"
                            r"[ ,:–-]+(?:do )?munic[íi]pio d[aeo]\b"
                            rf"|(?<!com a )(?<!apoio da )\bsecretaria (?-i:(?:(?!Estad){_PALAVRAS},? ){{1,10}}?(?!Estad){_PALAVRAS})"
                            rf"\s?[/(–-]\s?(?-i:{'|'.join(sorted(R.UFS))})\b")
# aberto a todo o país: o lema do site («editais de todo o Brasil») e a Política Nacional Aldir Blanc não dizem isso do edital, nem o «estado
# civil» ou «todas as regiões do município»
_TODO_O_PAIS = re.compile(r"(?i)(?<!editais de )(?<!editais em )(?<!oportunidades de )\btodo (?:o )?(?:brasil|pa[íi]s|territ[óo]rio (?:nacional|brasileiro))\b"
                          r"|\babrang[êe]ncia\s*:?\s*(?:nacional|brasil)\b|\b[âa]mbito nacional\b(?! d[ae] (?:pnab|pol[íi]tica|lei|aldir))"
                          r"|(?<!editais de )(?<!editais em )(?<!oportunidades de )\b(?:todos os|qualquer|quaisquer) estados?\b"
                          r"(?! (?:civil|civis|de |d[ao]s? (?!brasil|pa[íi]s|federa)))"
                          r"|\b(?:todas as|qualquer) (?:cinco |5 )?(?:regi[õo]es|regi[ãa]o)(?: d[eo] (?:brasil|pa[íi]s)\b| brasileiras?\b)"
                          r"|\btodas as unidades da federa"
                          r"|\b(?:organiza[çc][õo]es|associa[çc][õo]es|entidades|institui[çc][õo]es|oscs?|ongs?) brasileiras\b"
                          r"|\b(?:edital|chamamento p[úu]blico|chamada p[úu]blica|chamada|"
                          r"sele[çc][ãa]o|pr[êe]mio|concurso) nacional\b")
_ORGAO_NACIONAL_OU_PRIVADO = re.compile(r"(?i)\binstituto (?!municipal|federal|estadual|de previd)"
                                        r"|\bfunda[çc][ãa]o (?!municipal|cultural|de cultura|estadual|\w+ de cultura)"
                                        r"|(?:^|[·|])\s*(?:minist[ée]rio\b"
                                        r"|(?-i:M(?:in[A-Z]\w*|EC|CTI|DS|DHC?|DA|MA|JSP|IR|PI|TE|INC|Esp)\b))|\bminist[ée]rio [^·|:]{3,40}:")
_DO_ESTADO = re.compile(r"(?i)governo (?:do estado|d[aeo] )|secretaria (?:de|do) estado|secretaria estadual|edital estadual|universidade|instituto federal"
                        r"|tribunal|minist[ée]rio p[úu]blico|\bse(?:sc|nac|brae|nai|si)\b")   # o do governo do estado entra
_E_PRIVADO = re.compile(r"(?:\b|20\d\d)Privado\b")                                                                  # AltEditais: «até 11/01/2027Privado»


def cabecalho_da_pagina(metadados: list[dict[str, Any]], texto: str = "") -> str:
    """O que a página diz de si: o órgão da ficha, o título e o resumo que ela publica para os buscadores, e o lugar marcado na ficha."""
    partes = []
    for m in metadados or []:
        if m.get("@type") == "HowTo" and (g := _COMO_APLICAR.match(str(m.get("name") or ""))):       # CapitaAI
            partes.insert(0, g.group(1))
        partes += [str(m[k]) for k in ("og:title", "headline", "og:description") if m.get(k)]
    t = " ".join((texto or "").split())
    if g := _ONDE.search(t):
        partes.append(f"Lugar: {g.group(1)}/{g.group(2)}")            # só o lugar: o edital de instituto ou de ministério também tem um
    if g := _ABRANGENCIA.search(t[:3000]):
        partes.append(g.group(0))
    if (g := _UF_MUNICIPAL.search(t[:1500])) and (cidade := _cidade_da_uf(" ".join(partes), g.group(1))):
        partes.append(f"Município de {cidade}/{g.group(1)} (Municipal)")
    return " · ".join([*dict.fromkeys(partes), t[:300]])


def _cidade_da_uf(texto: str, uf: str) -> str | None:
    """O nome de cidade daquele estado escrito no título («Natal da Família – Coreaú 2026»)."""
    from .territorio import nome_de_cidade
    palavras = re.findall(r"[\wÀ-ÿ'’]+", texto)
    for i, p in enumerate(palavras):
        c = nome_de_cidade(palavras[i:]) if p[0].isupper() else None
        if c and uf in c[1] and _sem_marca(c[0]) not in R._nomes_que_nao_provam():
            return c[0]
    return None


def _sem_marca(nome: str) -> str:
    return R._sem_acento(nome).replace("-", " ")


def cidade_de_fora(cabecalho: str, url: str = "", titulo: str = "") -> str | None:
    """«Aracati (CE)» quando a ficha é de prefeitura do interior de outro estado; None quando cita Goiás, uma capital, mais de uma cidade ou
    nenhuma, no edital privado, no de instituto, fundação ou ministério e no aberto a todo o país.
    Só com o nome da cidade ao lado de «prefeitura», «município» ou da sigla: sem cidade nomeada não se elimina."""
    from .territorio import cidade_citada, nome_de_cidade
    texto = _ESTANCIA.sub("", f"{titulo} · {cabecalho}")
    com_endereco = f"{texto} {(url or '').replace('-', ' ')}"
    if _E_PRIVADO.search(texto) or _DO_ESTADO.search(texto) or _TODO_O_PAIS.search(texto) \
            or not (_E_PUBLICO.search(com_endereco) or _ETIQUETA_PUBLICO.search(texto)):
        return None
    if _ORGAO_NACIONAL_OU_PRIVADO.search(texto) and not _DA_PREFEITURA.search(com_endereco):
        return None
    achadas: list[tuple[str, list[str]]] = []
    for m in _CIDADE_UF.finditer(texto):
        palavras = m.group(1).split()
        for i in range(len(palavras)):                               # «Cultura de Tangará da Serra/MT»: o nome que termina na sigla
            c = nome_de_cidade(palavras[i:])
            if c and len(c[0].split()) == len(palavras) - i and m.group(2) in c[1]:
                achadas.append((c[0], [m.group(2)]))
                break
    if c := cidade_citada(texto):
        achadas.append(c)
    elif not achadas and (m := _NO_ENDERECO.search(url or "")) and (c := nome_de_cidade(m.group(1).split("-"))):
        # o endereço vem cortado e sem as preposições: o começo do nome de uma cidade goiana não prova nada («itu…» pode ser Itumbiara)
        if any(g.startswith(_sem_marca(c[0])) for g in _goianas()):
            return None
        achadas.append(c)
    if not achadas or R._municipio_goiano(texto) or R.capital_citada(texto):
        return None
    for nome, ufs in achadas:
        if {"GO", "DF"} & set(ufs) or re.sub(r"[^a-z]", "", _sem_marca(nome)) in R._CAPITAIS_SEM_ESPACO \
                or _sem_marca(nome) in R._nomes_curtos_de_goias():
            return None
    if len({_sem_marca(n) for n, _ in achadas}) > 1:
        return None
    return f"{achadas[0][0]} ({'/'.join(achadas[0][1])})"


@lru_cache(maxsize=1)
def _goianas() -> tuple[str, ...]:
    from .territorio import _municipios
    return tuple(_sem_marca(n) for n, ufs in _municipios().items() if "GO" in ufs)
