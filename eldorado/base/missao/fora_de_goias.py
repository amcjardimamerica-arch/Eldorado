"""O edital de GOVERNO de outro estado (ou da capital dele): guardado, sem ocupar a leitura do Claude (R70, titular, 24/12/2026).

A R52 mantém essas oportunidades no sistema, e continua valendo. O que muda é a fila: em 30 dias foram 728 livros desse tipo e
280 leituras do Chrome, para 7 válidos. O edital de fundação, empresa ou órgão nacional com sede em outro estado NÃO é deste
grupo: segue o caminho normal, e o que o texto do edital diz aberto a todo o país já vem com a abrangência «nacional».
"""
from __future__ import annotations

import re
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
