"""O território, sem biblioteca extra: os estados, os municípios e o texto sem acento. O painel é gerado só com as dependências
básicas (22/12/2026: a comparação com a associação importava o leitor de documentos e a aba saiu vazia na produção)."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

UF_DE = {"acre": "AC", "alagoas": "AL", "amapa": "AP", "amazonas": "AM", "bahia": "BA", "ceara": "CE", "distrito federal": "DF",
         "espirito santo": "ES", "goias": "GO", "maranhao": "MA", "mato grosso": "MT", "mato grosso do sul": "MS", "minas gerais": "MG",
         "para": "PA", "paraiba": "PB", "parana": "PR", "pernambuco": "PE", "piaui": "PI", "rio de janeiro": "RJ", "rio grande do norte": "RN",
         "rio grande do sul": "RS", "rondonia": "RO", "roraima": "RR", "santa catarina": "SC", "sao paulo": "SP", "sergipe": "SE", "tocantins": "TO"}


def _norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c)).strip()


def _municipios() -> dict[str, list[str]]:
    if not hasattr(_municipios, "m"):
        raiz = Path(__file__).resolve().parents[3] / "config/missao"
        _municipios.m = json.loads((raiz / "municipios_brasil.json").read_text(encoding="utf-8"))["municipios"]
        t = json.loads((raiz / "territorio_goias.json").read_text(encoding="utf-8"))
        _municipios.capitais = {_norm(v["capital"]): uf for uf, v in t["outros_estados"].items() if v.get("capital")} | {"goiania": "GO"}
    return _municipios.m


_CIDADE_E_ESTADO = ("sao paulo", "rio de janeiro", "goias")        # as outras com o nome do estado são raras: «município do Espírito Santo» é o estado


def _liso(nome: str) -> str:
    """O nome como os diários o escrevem: «SAO JOAO DALIANCA», «Guajará Mirim»."""
    return re.sub(r"['’´`]", "", _norm(nome)).replace("-", " ")


def nome_de_cidade(palavras: list[str]) -> tuple[str, list[str]] | None:
    """(o nome, as UFs em que ele existe) do município de nome mais longo que abre as palavras. O pedaço não vale pelo inteiro: «Barro Alto» existe
    na Bahia e em Goiás, e não é Barro, do Ceará."""
    if not hasattr(nome_de_cidade, "ufs"):
        nome_de_cidade.ufs = {_liso(nome): ufs for nome, ufs in _municipios().items()}
    for j in range(min(len(palavras), 8), 0, -1):
        nome = " ".join(palavras[:j])
        if _norm(nome) in UF_DE and _norm(nome) not in _CIDADE_E_ESTADO:
            return None
        if ufs := nome_de_cidade.ufs.get(_liso(nome)):
            return nome, ufs
    return None


def lugar_inteiro(texto: str) -> str | None:
    """«Estado de X» ou «Município de X», como está escrito e com o nome inteiro; None quando X não é estado nem cidade. 25/12/2026: «estado de
    conservação», «Secretaria de Estado da Educação» e «município de nascimento» eram o Território certificado de 228 livros vivos."""
    t = " ".join(texto.split())
    m = re.match(r"(?i)(estado|munic[íi]pio) d[eoa]s? ", t)
    palavras = re.split(r"[,.;:()/›|]", t[m.end():])[0].split() if m else []
    if not palavras:
        return None
    if m[1][0] in "mM":
        cidade = nome_de_cidade(palavras)
        return t[:m.end()] + cidade[0] if cidade else None
    for j in range(min(len(palavras), 5), 0, -1):
        if _norm(" ".join(palavras[:j])) in UF_DE or (j == 1 and palavras[0] in UF_DE.values()):
            return t[:m.end()] + " ".join(palavras[:j])
    return None


_ORGAO_DA_CIDADE = re.compile(r"(?i)\b(prefeitura|munic[íi]pio|c[âa]mara municipal|(?:fundo|secretaria|funda[çc][ãa]o) (?:municipal|cultural))\b"
                              r"([^\n,.;:()/›|]{3,90})")
_SIGLA_NO_FIM = re.compile(rf"\s*[–—-]\s*(?:{'|'.join(UF_DE.values())})\b.*$")


def cidade_citada(texto: str | None) -> tuple[str, list[str]] | None:
    """(a cidade, as UFs em que ela existe) de «Prefeitura (Município, Câmara Municipal, Secretaria ou Fundo Municipal de …) de X», com o nome
    inteiro e só se X está na lista oficial. 25/12/2026: a ficha guardava a primeira palavra («São», «Senador», «Santo») ou o que vinha no lugar da
    cidade («atuação», «Assistência Social»): 140 dos 312 livros vivos com município, e cidades iguais pareciam diferentes."""
    for orgao, resto in _ORGAO_DA_CIDADE.findall(texto or ""):
        palavras, achou, i = _SIGLA_NO_FIM.sub("", resto).split(), None, 0
        do_assunto = not re.match(r"(?i)prefeitura|munic|c[âa]mara", orgao)
        while i < len(palavras) - 1:
            cidade = nome_de_cidade(palavras[i + 1:]) if palavras[i].lower() in ("de", "da", "do") else None
            # «Secretaria Municipal de Saúde de Posse»: Saúde é uma cidade da Bahia, e aqui é o assunto da secretaria
            if cidade and not (do_assunto and _norm(cidade[0]) == "saude"):
                achou = cidade
                if not do_assunto:
                    break
                i += len(cidade[0].split())
            i += 1
        if achou:
            return achou
    return None
