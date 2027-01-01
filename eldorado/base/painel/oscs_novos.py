"""O recurso novo das entidades de Goiás entra sozinho no histórico (R98, titular, 27/12/2026: «Ao entrar emendas do novo ano inclua no
histórico»; «Esse cadastro é do eldorado e não do onisciente»).

    python -m eldorado.base.painel.oscs_novos --raiz . [--so goiania,uniao,transferencias,estado,rouanet]

O levantamento de verificacao/oscs/oscs-go-AAAA-MM-DD.json.gz não muda. As leituras daqui vão para recursos-novos.json.gz e se juntam a ele na
publicação (somar). Só entra o que a fonte mostra do ano do levantamento em diante. Cada recurso tem uma chave (o empenho de Goiânia, o código da
emenda federal, o número da emenda estadual, a ação federal, o projeto e o doador da Rouanet): a mesma chave, no mesmo ano, é o mesmo dinheiro, e a
leitura mais nova só completa o valor. A entidade que ainda não está na lista entra se a Receita disser que é organização da sociedade civil, ativa e
com sede em Goiás. Telefone, e-mail e dirigente não são lidos aqui: o repositório é público.

A leitura que falha deixa a anterior como estava e o programa termina com erro. As despesas de Goiânia são lidas do que o Onisciente já publica; nada
é escrito lá."""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import zipfile
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .oscs import PASTA, SEM_RECURSO, _ler, fora_do_recorte, historico, recebido
from .oscs_guarda import limpar

ARQUIVO = "recursos-novos.json.gz"
FUSO = timezone(timedelta(hours=-3))
AGENTE = {"User-Agent": "Mozilla/5.0 (Eldorado; dados abertos)"}
CGU = "https://portaldatransparencia.gov.br/download-de-dados/"
ESTADO = "https://dadosabertos.go.gov.br/"
SALIC = "https://api.salic.cultura.gov.br/api/v1/projetos/"
ONIS = "https://raw.githubusercontent.com/amcjardimamerica-arch/onisciente/main/dados/onisciente/"
DESPESAS = "https://www10.goiania.go.gov.br/transweb/Portal_Despesas.aspx"
RECEITA = ("https://brasilapi.com.br/api/cnpj/v1/", "https://minhareceita.org/")
# de que linha de «O que foi lido em cada fonte» cada leitura cuida, e de quanto em quanto tempo
FREQUENCIA = {"goiania": "todo dia", "uniao": "toda segunda", "transferencias": "toda segunda", "estado": "toda segunda", "rouanet": "toda segunda"}
COBRE = {
    "goiania": "Prefeitura de Goiânia",
    "uniao": "Emendas federais",
    "transferencias": "Transferências federais",
    "estado": "Emendas estaduais",
    "rouanet": "Lei Rouanet",
}
OSC = {
    "2143": "cooperativa",
    "3069": "fundação privada",
    "3077": "serviço social autônomo",
    "3204": "associação privada",
    "3220": "organização religiosa",
    "3301": "organização social",
    "3999": "associação privada",
}
AREAS = (  # a primeira que casar; a mesma ordem do levantamento de 25/12/2026
    ("pessoa com deficiência", r"\bAPAE\b|EXCEPCIONA|PESTALOZZI|DEFICIEN|\bAUTIS|\bCEGOS?\b|\bSURDO|DOWN\b|PARALIMP|PARADESP"),
    ("proteção animal", r"\bANIMA(L|IS)\b|PROTETORA|\bPATINHA|\bPETS?\b|\bPATAS\b"),
    ("associação de moradores", r"\bMORADORES|AMIGOS DO (BAIRRO|SETOR|JARDIM|PARQUE)|MELHORAMENTO"),
    ("meio ambiente", r"AMBIENT|ECOLOG|CERRADO|RECICLA|CATADOR|SUSTENTAB|\bNASCENTES"),
    ("desenvolvimento rural e comunitário", r"PRODUTOR|AGRICULT|\bRURA(L|IS)\b|ASSENTA|APICULT|QUILOMB|INDIGENA|AGROPEC"),
    ("esporte", r"FUTEBOL|ESPORT|DESPORT|ATLET|KARATE|\bJUDO|CAPOEIRA|TAEKW|JIU|VOLEI|BASQUETE|CICLIS|FUTSAL|SKATE"),
    ("cultura", r"CULTUR|TEATR|\bMUSIC|ORQUESTRA|\bCORAL\b|DANCA|FOLIA|CATIRA|\bARTES?\b|ARTIST|ARTESA|CINEMA|\bMUSEU|CARNAVAL"),
    ("saúde", r"HOSPITAL|SANTA CASA|SAUDE|CANCER|ONCOLOG|TERAPEUTIC|DEPENDEN"),
    (
        "assistência social",
        r"ASILO|\bIDOSO|LAR D|ABRIGO|CRECHE|CRIANCA|ADOLESC|FAMIL|SOLIDAR|BENEFICEN|FILANTROP|ASSISTENC|CARIDADE|VICENT|ACAO SOCIAL|AMPARO|OBRAS",
    ),
    ("educação", r"EDUCA|ESCOLA|ENSINO|COLEGIO|FACULDADE|UNIVERSI|APRENDIZ|CAPACITA"),
    ("pesquisa e tecnologia", r"PESQUISA|TECNOLOG|INOVACAO|CIENTIF"),
    ("profissional e empresarial", r"POLICIA|MILITAR|SERVIDOR|EMPREGADOS|EMPRESARI|COMERCIA|INDUSTRI|LOJISTA|MOTORISTA|ADVOGAD|APOSENTAD|FEIRANTE"),
    ("religião", r"IGREJA|MINISTERIO|EVANGEL|MISSAO|PAROQUIA|DIOCESE|ESPIRITA|TEMPLO|CRISTA|\bJESUS|CATOLIC"),
    ("direitos e cidadania", r"DIREIT|CIDADAN|MULHER|\bNEGR|LGBT|CONSUMIDOR|DEFESA|JUSTICA"),
    ("desenvolvimento rural e comunitário", r"COMUNIT|COMUNIDADE|DESENVOLV"),
)


NAO_E_OSC = re.compile(
    r"\b(LTDA|EIRELI|S/?A|ME|EPP|MEI|SLU|SPE)\b\.?$|\bLTDA\b|^(PREFEITURA|MUNICIPIO|FUNDO|ESTADO|SECRETARIA|GOVERNO"
    r"|MINISTERIO D[AO] (SAUDE|FAZENDA)|UNIAO$|UNIVERSIDADE|INSTITUTO FEDERAL"
    r"|CAIXA ECONOMICA|BANCO|AGENCIA|DEPARTAMENTO|COMPANHIA)|^\d\d\.\d{3}\.\d{3}|\bMUNICIP\w+ DE SAUDE"
)


class Leitura(RuntimeError):
    """A fonte respondeu diferente do que se espera: vale a leitura anterior."""


def chato(t: Any) -> str:
    s = unicodedata.normalize("NFKD", str(t or "").replace("º", " ").replace("°", " ").replace("ª", " ")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", s).strip()


def digitos(t: Any) -> str:
    return re.sub(r"\D", "", str(t or ""))


def numero(t: Any) -> float:
    s = str(t or "").strip()
    return float(s.replace(".", "").replace(",", ".") if "," in s else s or 0)


def titulo(t: str) -> str:
    """A razão social em maiúsculas, escrita como nome."""
    s = re.sub(r"\s+", " ", str(t or "")).strip().title()
    return re.sub(r"(?<=\s)(D[aeo]s?|E|Em|Para|A|O|Ao?s?|Na|No)(?=\s)", lambda m: m[0].lower(), s)


def baixar(url: str, tempo: int = 300, vezes: int = 4) -> bytes:
    """Recusa (401, 403, 404) não se repete; o resto tenta de novo."""
    for n in range(1, vezes + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=tempo) as r:
                return r.read()
        except (OSError, urllib.error.URLError) as e:
            if getattr(e, "code", 0) in (401, 403, 404) or n == vezes:
                raise
            time.sleep(6 * n)
    raise OSError(url)


Baixar = Callable[[str], bytes]


def _tabelas(b: bytes) -> Iterator[tuple[str, dict[str, int], Iterator[list[str]]]]:
    """Cada planilha de um zip da CGU: nome, coluna sem acento -> posição, linhas."""
    z = zipfile.ZipFile(io.BytesIO(b))
    for nome in z.namelist():
        linhas = csv.reader(io.TextIOWrapper(z.open(nome), "cp1252", errors="replace", newline=""), delimiter=";")
        yield nome, {chato(c): i for i, c in enumerate(next(linhas))}, linhas


def _coluna(c: dict[str, int], *nomes: str) -> int:
    for n in nomes:
        if n in c:
            return c[n]
    raise Leitura(f"a coluna {nomes[0]} não está no arquivo: {sorted(c)}")


class Autores:
    """O nome do parlamentar dentro do texto do empenho: primeiro os que o levantamento já conhece, depois o que vier depois do cargo."""

    CARGO = re.compile(
        r"(?:\bVER(?:EADOR)?A?\b\.?|\bDEP(?:UTAD[OA])?\b\.?|\bSENADORA?\b(?! CANEDO)|\bPARLAMENTAR(?=\s*:))"
        r"(?:\s*\([AO]\))?(?:\s+(?:ESTADUAL|FEDERAL))?\s*[:.\-]?\s*"
    )
    TRATO = re.compile(r"^((DEP|DEPUTAD[OA]|VER|VEREADORA?|SEN|SENADORA?|DEL|DELEGAD[OA]|DR|DRA|PROF|PROFESSORA?|CORONEL|CEL|MAJOR|PASTOR)\b\.?\s*)+")
    PARA = re.compile(
        r"\b(NA|NO|EM|PARA|QUE|REF|VALOR|TERMO|CNPJ|PROCESSO|CONFORME|MUNICIPIO|EMENDA|MODALIDADE|CUJ[OA]|DEPUTAD[OA])\b|\b(DESTIN|BENEFIC|OBJET|ASSOC|INSTIT|FUND|PROJET|FOMENT)"
        r"|[(\-,;:/.]|\d"
    )

    def __init__(self, nomes: Iterable[str]) -> None:
        self.nomes = sorted({(chato(n), n) for n in nomes if len(chato(n).split()) > 1}, key=lambda x: -len(x[0]))

    # o Estado escreve às vezes o nome civil do deputado (conferido pelo número da emenda, 27/12/2026)
    CIVIL = {
        "ADAILTON FLORENTINO DO NASCIMENTO": "CORONEL ADAILTON",
        "ADAILTON FLORENTINO DO NASCIMENTOS": "CORONEL ADAILTON",
        "AMILTON BATISTA DE FARIA": "AMILTON FILHO",
        "LINCOLN GRAZIANI PEREIRA DA": "LINCOLN TEJOTA",
        "LINCOLN GRAZIANI PEREIRA DA ROCHA": "LINCOLN TEJOTA",
        "JUNIO ALVES ARAUJO": "MAJOR ARAUJO",
        "MARIA EUZEBIA DE LIMA": "BIA DE LIMA",
        "VIVIAN CRISTINA ALBERNAZ TANUS": "VIVIAN NAVES",
        "WILDE LOPES RORIZ": "WILDE CAMBAO",
    }

    def certo(self, nome: str) -> str:
        """O nome como o levantamento já escreve o mesmo parlamentar: igual, ou com todas as palavras dentro do nome civil."""
        k = chato(nome)
        k = self.CIVIL.get(k, k)
        tira = lambda x: self.TRATO.sub("", x) if len(self.TRATO.sub("", x).split()) > 1 else re.sub(r"^(DEP|VER|SEN)\.\s*", "", x)  # noqa: E731
        k = tira(k)
        iguais = [n for c, n in self.nomes if tira(c) == k]
        if not iguais and k.split():
            iguais = [n for c, n in self.nomes if len(tira(c).split()) > 1 and tira(c).split()[0] == k.split()[0] and set(tira(c).split()) <= set(k.split())]
        return max(iguais, key=len) if iguais else titulo(nome)

    def no_texto(self, texto: str) -> str:
        t = chato(texto)
        for k, nome in self.nomes:
            if re.search(rf"\b{re.escape(k)}\b", t):
                return nome
        for m in self.CARGO.finditer(t):
            resto = t[m.end() : m.end() + 60]
            fim = self.PARA.search(resto)
            nome = " ".join(resto[: fim.start() if fim else None].split()[:4])
            if len(nome) > 4 and " " in nome:
                return self.certo(nome)
        return "autor não informado na fonte"


def recurso(cnpj: str, nome: str, chave: str, ano: int, esfera: str, especie: str, fonte: str, **x: Any) -> dict[str, Any]:
    """Um recurso no mesmo formato do levantamento, com a chave que diz de que dinheiro se trata."""
    pago, emp, dest = (round(float(x.pop(k, 0) or 0), 2) for k in ("pago", "empenhado", "destinado"))
    emenda = especie == "emenda parlamentar"
    r = {
        "cnpj": cnpj,
        "credor": nome,
        "chave": chave,
        "ano": ano,
        "esfera": {"m": "municipal", "e": "estadual", "f": "federal"}[esfera],
        "especie": especie,
        "tipo": "emenda" if emenda else {"m": "prefeitura", "e": "governo estadual", "f": "governo federal"}[esfera],
        "fonte": fonte,
        "valor": pago or emp or dest,
        "situacao": "pago" if pago else "empenhado" if emp else "indicado",
        **({"pago": pago, "empenhado": emp, "destinado": dest or emp} if emenda else {}),
        **x,
    }
    if r.get("objeto"):                                                # R122: a conta escrita no empenho não entra nem no arquivo
        r["objeto"] = limpar(r["objeto"])
    return {k: v for k, v in r.items() if v or k in ("ano",)}


# --- as leituras: cada uma devolve os recursos de `desde` em diante ---------------------------------------------------------------------------


def ler_uniao(desde: int, ate: int, autores: Autores, guardado: dict[str, Any], pega: Baixar = baixar) -> list[dict[str, Any]]:
    """O arquivo único de emendas (quem recebeu, por mês) e o de documentos de cada ano (o que está empenhado e ainda não foi pago)."""
    pagos: dict[tuple[Any, ...], float] = defaultdict(float)
    acao: dict[str, str] = {}
    lidas = 0
    for nome, c, linhas in _tabelas(pega(CGU + "emendas-parlamentares/UNICO")):
        if nome.endswith("PorFavorecido.csv"):
            i = [
                _coluna(c, k)
                for k in ("CODIGO DA EMENDA", "NOME DO AUTOR DA EMENDA", "ANO/MES", "CODIGO DO FAVORECIDO", "FAVORECIDO", "UF FAVORECIDO", "VALOR RECEBIDO")
            ]
            for li in linhas:
                lidas += 1
                if len(li) >= len(c) and li[i[2]][:4].isdigit() and int(li[i[2]][:4]) >= desde and li[i[5]].strip() == "GO" and len(digitos(li[i[3]])) == 14:
                    pagos[(digitos(li[i[3]]), li[i[4]].strip(), li[i[0]].strip(), li[i[1]].strip(), int(li[i[2]][:4]))] += numero(li[i[6]])
        elif nome.endswith("EmendasParlamentares.csv"):
            a, b = _coluna(c, "CODIGO DA EMENDA"), _coluna(c, "NOME ACAO")
            for li in linhas:
                if len(li) >= len(c):
                    acao.setdefault(li[a].strip(), li[b].strip().capitalize())
    if lidas < 100_000:
        raise Leitura(f"arquivo de emendas da União curto demais: {lidas} linhas")
    F = CGU + "emendas-parlamentares"
    # o código que a fonte não traz (parte das emendas antigas) não vira chave sozinho: leva junto o autor
    saida = [
        recurso(
            cn,
            nm,
            f"f:{cod if cod.isdigit() else chato(au)}",
            ano,
            "f",
            "emenda parlamentar",
            F,
            pago=v,
            origem=autores.certo(au),
            autor=autores.certo(au),
            mecanismo=f"emenda federal {cod if cod.isdigit() else ''}".strip(),
            objeto=acao.get(cod, ""),
        )
        for (cn, nm, cod, au, ano), v in pagos.items()
        if round(v, 2)
    ]
    for ano in range(desde, ate + 1):
        try:
            b = pega(CGU + f"emendas-parlamentares-documentos/{ano}")
        except urllib.error.HTTPError as e:
            if e.code == 404 and ano == ate:  # em janeiro o arquivo do ano ainda não existe
                continue
            raise
        soma: dict[tuple[Any, ...], float] = defaultdict(float)
        for _, c, linhas in _tabelas(b):
            i = [
                _coluna(c, k)
                for k in (
                    "CODIGO DA EMENDA",
                    "NOME DO AUTOR DA EMENDA",
                    "FASE DA DESPESA",
                    "CODIGO FAVORECIDO",
                    "FAVORECIDO",
                    "UF FAVORECIDO",
                    "VALOR EMPENHADO",
                    "ORGAO SUPERIOR",
                    "ACAO",
                )
            ]
            for li in linhas:
                if len(li) >= len(c) and li[i[2]] == "Empenho" and li[i[5]].strip() in ("GO", "GOIAS", "GOIÁS") and len(digitos(li[i[3]])) == 14:
                    soma[(digitos(li[i[3]]), li[i[4]].strip(), li[i[0]].strip(), li[i[1]].strip(), li[i[7]].strip(), li[i[8]].strip())] += numero(li[i[6]])
        saida += [
            recurso(
                cn,
                nm,
                f"f:{cod}",
                ano,
                "f",
                "emenda parlamentar",
                F,
                empenhado=v,
                origem=autores.certo(au),
                autor=autores.certo(au),
                orgao=org,
                mecanismo=f"emenda federal {cod}",
                objeto=ac.capitalize(),
            )
            for (cn, nm, cod, au, org, ac), v in soma.items()
            if v > 1 and cod.isdigit()
        ]
    return saida


def ler_transferencias(desde: int, ate: int, autores: Autores, guardado: dict[str, Any], pega: Baixar = baixar) -> list[dict[str, Any]]:
    """O que a União transfere a entidade de Goiás, mês a mês. O arquivo traz a emenda junto: ela é descontada em sem_as_emendas()."""
    pagina = pega(CGU + "transferencias").decode("utf-8", "replace")
    meses = sorted({a + m for a, m in re.findall(r'"ano"\s*:\s*"(\d{4})"\s*,\s*"mes"\s*:\s*"(\d\d)"', pagina) if desde <= int(a) <= ate})
    if not meses and ate > desde:
        raise Leitura("a página das transferências não lista mês nenhum")
    for mes in meses:
        if mes in guardado and mes not in meses[-3:]:  # o mês velho não muda mais; os três últimos são relidos
            continue
        soma: dict[str, float] = defaultdict(float)
        for _, c, linhas in _tabelas(pega(CGU + f"transferencias/{mes}")):
            i = [
                _coluna(c, *k)
                for k in (
                    ("CODIGO FAVORECIDO", "CODIGO DO FAVORECIDO"),
                    ("FAVORECIDO", "NOME FAVORECIDO", "NOME DO FAVORECIDO"),
                    ("UF",),
                    ("CODIGO ACAO", "ACAO"),
                    ("NOME ACAO", "LINGUAGEM CIDADA", "ACAO"),
                    ("NOME ORGAO", "NOME ORGAO SUPERIOR"),
                    ("VALOR TRANSFERIDO", "VALOR"),
                )
            ]
            for li in linhas:
                cn = digitos(li[i[0]]) if len(li) >= len(c) else ""
                if len(cn) == 14 and li[i[2]].strip() == "GO" and not NAO_E_OSC.search(chato(li[i[1]])):
                    soma["|".join(re.sub(r"\|", " ", x.strip()) for x in (cn, li[i[1]], li[i[3]], li[i[4]], li[i[5]]))] += numero(li[i[6]])
        guardado[mes] = {k: round(v, 2) for k, v in soma.items() if round(v, 2)}
    total: dict[tuple[str, ...], float] = defaultdict(float)
    for mes, itens in guardado.items():
        for k, v in itens.items():
            total[(mes[:4], *k.split("|"))] += v
    return [
        recurso(
            cn,
            nm,
            f"t:{ac}",
            int(a),
            "f",
            "transferência federal",
            CGU + "transferencias",
            valor_pago=round(v, 2),
            origem=org,
            mecanismo=f"ação {ac}",
            orgao=org,
            objeto=ds.capitalize(),
        )
        for (a, cn, nm, ac, ds, org), v in total.items()
        if round(v, 2) > 0
    ]


def sem_as_emendas(transf: list[dict[str, Any]], emendas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """O que sobra da transferência depois de tirar a emenda paga à mesma entidade no mesmo ano: primeiro na ação da emenda, depois no resto."""
    por: dict[tuple[str, int], dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in emendas:
        if r.get("pago"):
            por[(r["cnpj"], r["ano"])][chato(r.get("objeto"))] += r["pago"]
    grupo: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for r in transf:
        grupo[(r["cnpj"], r["ano"])].append(dict(r))
    saida = []
    for k, rs in grupo.items():
        falta = 0.0
        for obj, v in por[k].items():
            for r in rs:
                if chato(r.get("objeto")) == obj:
                    d = min(v, r["valor_pago"])
                    r["valor_pago"], v = r["valor_pago"] - d, v - d
            falta += v
        for r in sorted(rs, key=lambda r: (abs(r["valor_pago"] - falta) > 1, -r["valor_pago"])):  # o que bate com a emenda sai primeiro
            d = min(falta, r["valor_pago"])
            r["valor_pago"], falta = round(r["valor_pago"] - d, 2), falta - d
            if r["valor_pago"] > 100:
                saida.append({**{a: b for a, b in r.items() if a != "valor_pago"}, "valor": r["valor_pago"], "situacao": "pago"})
    return saida


NUMERO = re.compile(
    r"(?:EMENDAS?(?: PARLAMENTAR(?:ES)?)?(?: ESTADUAL| MUNICIPAL)?(?: IMPOSITIVAS?)?(?: MUNICIPAL| ESTADUAL)?|\bEPI)"
    r"\s*[:\-.]*\s*(?:N[RO]?\b|NUMERO)?\s*[.:\-]*\s*"
    r"(\d{1,4}(?:\s?[.\-]\s?\d{1,3})?)(?!\d)(?!\s+TERMO)(?:\s?/\s?(20)?(\d\d)\b)?"
)


def numero_da_emenda(texto: str) -> str:
    """'EPI 951-12', 'emenda parlamentar impositiva número 591.13' e 'EMENDA NR.3.05' -> '951.12', '591.13' e '3.05'."""
    m = NUMERO.search(chato(texto))
    return re.sub(r"\s", "", m[1]).replace("-", ".").lstrip("0") if m else ""


def ler_estado(desde: int, ate: int, autores: Autores, guardado: dict[str, Any], pega: Baixar = baixar) -> list[dict[str, Any]]:
    """Os empenhos e os pagamentos que o Estado publica por mês; só os que o texto diz que são de emenda."""
    dia = lambda t: re.sub(r"^(\d\d)/(\d\d)/(20\d\d).*", r"\3-\2-\1", str(t or "").strip())[:10]  # noqa: E731

    def do_ano(conjunto: str) -> list[tuple[str, str, str]]:
        html = pega(f"{ESTADO}dataset/{conjunto}").decode("utf-8", "replace")
        achou = {
            m: (i, u) for u, i, m in re.findall(r'(https?://[^"]+/resource/([0-9a-f-]{36})/download/[^"]*_(20\d{4})\.csv)', html) if desde <= int(m[:4]) <= ate
        }
        return [(m, *v) for m, v in sorted(achou.items())]

    def tabela(ident: str, arquivo: str, coluna: str) -> list[dict[str, str]]:
        for url, sep in ((f"{ESTADO}datastore/dump/{ident}", ","), (arquivo, ";")):
            try:
                linhas = list(csv.DictReader(io.StringIO(pega(url).decode("utf-8-sig", "replace")), delimiter=sep))
            except OSError:
                continue
            if linhas and coluna in linhas[0]:
                return linhas
        return []

    emp: dict[str, dict[str, Any]] = guardado.setdefault("empenhos", {})

    def registra(num: str, texto: str, credor: str, doc: str) -> dict[str, Any] | None:
        n = numero_da_emenda(texto)
        if not n or "*" in doc or len(digitos(doc)) != 14:
            return None
        return {"n": n, "cnpj": digitos(doc), "credor": credor.strip(), "autor": autores.no_texto(texto), "texto": " ".join(texto.split())[:180], "valor": 0.0}

    for _m, i, u in do_ano("empenhos"):
        for li in tabela(i, u, "DATA_EMPENHO"):  # em 2026 parte dos meses trouxe a tabela de pagamentos no lugar: fica o que já foi lido
            num = digitos(li["NUMR_EMPENHO"])
            if r := registra(num, li["DESCRICAO_EMPENHO"], li["RAZAO_SOCIAL_CREDOR"], li["CPF_CNPJ"]):
                emp[num] = {**r, "valor": numero(li["SALDO_EMPENHADO"]), "data": dia(li["DATA_EMPENHO"])}
    pagos: dict[tuple[str, int], float] = defaultdict(float)
    meses = do_ano("pagamentos")
    for m, i, u in meses:
        linhas = tabela(i, u, "VALR_OP")
        if not linhas:
            raise Leitura(f"pagamentos do Estado, {m}: não abriu ou mudou de colunas")
        for li in linhas:
            num = digitos(li["NUMR_EMPENHO"])
            r = emp.get(num) or registra(num, li["DESCRICAO"], li["NOME_CREDOR"], li["CPF_CNPJ_CREDOR"])
            if r:
                emp.setdefault(num, r)
                pagos[(num, int(dia(li["DATA_COMPLETA"])[:4]))] += numero(li["VALR_OP"])
    if not meses and ate == desde:
        raise Leitura("a página dos dados abertos do Estado não lista os pagamentos do ano")
    soma: dict[tuple[Any, ...], list[Any]] = {}
    for num, r in emp.items():
        anos = {a: v for (x, a), v in pagos.items() if x == num and a >= desde}
        if sum(anos.values()) <= 0 and int(num[:4]) >= desde:
            anos = {int(num[:4]): 0.0}
        for a, v in anos.items():
            s = soma.setdefault((r["cnpj"], num[:4], r["n"], a), [r, 0.0, 0.0])
            s[1], s[2] = s[1] + v, s[2] + (r["valor"] or v)
    return [
        recurso(
            cn,
            r["credor"],
            f"e:{ex}:{n.split('.')[0]}",
            a,
            "e",
            "emenda parlamentar",
            ESTADO + "dataset/pagamentos",
            pago=pg,
            empenhado=max(em, pg),
            origem=r["autor"],
            autor=r["autor"],
            orgao="Governo do Estado de Goiás",
            mecanismo=f"emenda estadual {n}",
            objeto=r["texto"],
        )
        for (cn, ex, n, a), (r, pg, em) in soma.items()
        if pg > 0 or em > 0
    ]


def classe_goiania(texto: str, elemento: str, funcao: str, fonte: str) -> tuple[str, str] | None:
    """(esfera, espécie) do empenho de Goiânia; None é contrato de serviço, que não entra no total."""
    t = chato(texto)
    if re.search(r"\bEMENDA(?! CONSTITUCIONAL)|\bEPI\b[\s\-:.]*(NR?O?\b)?[\s.\-]*\d|\bVEREADORA?\b", t):
        if re.search(r"\bEPI\b|VEREADOR|EMENDA (PARLAMENTAR )?(IMPOSITIVA )?MUNICIPAL", t):
            return "m", "emenda parlamentar"
        if re.search(r"ESTADUAL|DEPUTAD[OA] ESTADUAL", t) or fonte in ("137", "237"):
            return "e", "emenda parlamentar"
        if re.search(r"FEDERAL|FEDE RAL|BANCADA|SENADOR|\bGM ?/? ?MS\b|\b20\d{10}\b", t) or fonte in ("181", "182", "281"):
            return "f", "emenda parlamentar"
        return "m", "emenda parlamentar"
    if elemento[:4] not in ("3350", "4450", "3360", "3380") or re.search(r"\bANUN?IDADE|\bFILIACAO\b", t):  # a anuidade paga a uma entidade não é apoio
        return None
    if re.search(r"FMDCA|CMDCA|DIREITOS? DA CRIANCA", t):
        return "m", "FIA"
    if re.search(r"ALDIR BLANC|\bPNAB\b", t):
        return "f", "Política Nacional Aldir Blanc"
    return "m", {
        "12": "educação, vagas em creche e escola",
        "13": "fomento à cultura",
        "27": "fomento ao esporte",
        "08": "assistência social",
        "23": "turismo e eventos",
    }.get(funcao, "convênio ou parceria")


def ler_goiania(desde: int, ate: int, autores: Autores, guardado: dict[str, Any], pega: Baixar = baixar) -> list[dict[str, Any]]:
    """As despesas da Prefeitura que o Onisciente publica todo dia, e o painel das emendas (o que foi indicado e ainda não tem empenho)."""
    emp: dict[str, dict[str, Any]] = {}
    lidas = 0
    for ano in range(desde - 2, ate + 1):  # o empenho de dois anos antes ainda é pago agora
        try:
            texto = gzip.decompress(pega(f"{ONIS}despesa/despesa_eventos_{ano}.jsonl.gz")).decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code == 404 and ano == ate and ate > desde:
                continue
            raise
        linhas = iter(texto.splitlines())
        ix = {c: i for i, c in enumerate(json.loads(next(linhas))["colunas"])}
        for li in linhas:
            e = json.loads(li)
            lidas += 1
            doc = digitos(e[ix["documento"]])
            if len(doc) != 14 or e[ix["tipo"]] not in ("empenho", "anulacao", "pagamento"):
                continue
            x = emp.setdefault(
                e[ix["empenho"]], {"cnpj": doc, "credor": e[ix["credor"]], "t": "", "emp": 0.0, "pg": Counter(), "el": "", "fu": "", "fo": "", "org": ""}
            )
            v = float(e[ix["valor"]] or 0)
            if e[ix["tipo"]] == "empenho":
                x.update(t=e[ix["historico"]] or x["t"], emp=x["emp"] + v, el=e[ix["elemento"]], fu=e[ix["funcao"]], fo=e[ix["fonte"]], org=e[ix["orgao"]])
            elif e[ix["tipo"]] == "anulacao":
                x["emp"] -= v
            else:
                x["pg"][int(e[ix["data"]][:4])] += v
    if lidas < 50_000:
        raise Leitura(f"despesas de Goiânia curtas demais: {lidas} linhas")
    painel = json.loads(pega(ONIS + "emendas/painel_goiania.json"))
    ex = int(painel.get("exercicio") or 0)
    dono = {li["emenda"]: li["parlamentar"] for li in painel.get("linhas") or []}
    saida, com_empenho = [], set()
    for num, x in emp.items():
        k = classe_goiania(x["t"], x["el"], x["fu"], x["fo"])
        if not k:
            continue
        n = numero_da_emenda(x["t"]) if k[1] == "emenda parlamentar" else ""
        au = (dono.get(n) if k[0] == "m" and num[:4] == str(ex) and "." in n else None) or (autores.no_texto(x["t"]) if k[1] == "emenda parlamentar" else "")
        if n:
            com_empenho.add((x["cnpj"], num[:4], n))
        termo = re.search(r"TERMO DE (?:COLABORACAO|FOMENTO|COMPROMISSO)|CONVENIO", chato(x["t"]))
        base = {
            "origem": au or titulo(x["org"]),
            "autor": au,
            "orgao": x["org"],
            "objeto": " ".join(x["t"].split())[:180],
            "mecanismo": f"emenda {dict(m='municipal', e='estadual', f='federal')[k[0]]} {n}".strip()
            if k[1] == "emenda parlamentar"
            else titulo(termo[0])
            if termo
            else k[1],
        }
        anos = {a: v for a, v in x["pg"].items() if a >= desde and round(v, 2)}
        if not anos and sum(x["pg"].values()) <= 0 and x["emp"] > 1 and int(num[:4]) >= desde:
            anos = {int(num[:4]): 0.0}
        for a, v in anos.items():
            r = recurso(x["cnpj"], x["credor"], f"m:{num}", a, k[0], k[1], DESPESAS, pago=v, empenhado=max(x["emp"], v), **base)
            saida.append(r)
    for li in painel.get("linhas") or []:
        c = digitos(li.get("cnpj"))
        n = str(li.get("emenda") or "").lstrip("0")
        if ex > desde and len(c) == 14 and li.get("situacao") != "Não acatada" and (c, str(ex), n) not in com_empenho and numero(li.get("valor")):
            saida.append(
                recurso(
                    c,
                    li["instituicao"],
                    f"p:{ex}:{n}",
                    ex,
                    "m",
                    "emenda parlamentar",
                    painel.get("pagina") or DESPESAS,
                    destinado=numero(li["valor"]),
                    origem=li["parlamentar"],
                    autor=li["parlamentar"],
                    mecanismo=f"emenda municipal {n}",
                    andamento=li.get("situacao"),
                    processo=li.get("processo"),
                    objeto=str(li.get("objeto") or "")[:180],
                )
            )
    return saida


def ler_rouanet(desde: int, ate: int, autores: Autores, guardado: dict[str, Any], pega: Baixar = baixar) -> list[dict[str, Any]]:
    """As captações dos projetos de pessoa jurídica de Goiás na Lei Rouanet, pela data do recibo. Só relê o projeto cujo total captado mudou."""
    projetos: dict[str, dict[str, Any]] = {}
    for off in range(0, 20_000, 100):
        lote = (json.loads(pega(f"{SALIC}?UF=GO&limit=100&offset={off}&format=json")).get("_embedded") or {}).get("projetos") or []
        projetos.update({str(p["PRONAC"]): p for p in lote})
        if len(lote) < 100:
            break
    if len(projetos) < 500:
        raise Leitura(f"poucos projetos de Goiás no Salic: {len(projetos)}")
    mudos = 0
    for k, p in projetos.items():
        total = str(p.get("valor_captado") or "0")
        if len(digitos(p.get("cgccpf"))) != 14 or float(total) <= 0 or (guardado.get(k) or {}).get("total") == total:
            continue
        if str(p.get("data_termino") or "9999")[:4] < str(desde):  # o projeto encerrado antes não capta mais
            continue
        try:
            capt = (json.loads(pega(f"{SALIC}{k}?format=json")).get("_embedded") or {}).get("captacoes") or []
        except (OSError, ValueError):  # o que não respondeu fica para a próxima segunda; muitos seguidos, a fonte caiu
            mudos += 1
            if mudos > 5:
                raise
            continue
        guardado[k] = {
            "total": total,
            "cnpj": digitos(p["cgccpf"]),
            "credor": p.get("proponente"),
            "nome": p.get("nome"),
            "capt": [
                [c.get("nome_doador"), str(c.get("data_recibo") or "")[:4], float(c.get("valor") or 0)]
                for c in capt
                if len(digitos(c.get("cgccpf"))) == 14 and str(c.get("data_recibo") or "")[:4] >= str(desde)
            ],
        }
    soma: dict[tuple[Any, ...], float] = defaultdict(float)
    for k, g in guardado.items():
        for doador, ano, v in g["capt"]:
            soma[(k, str(doador or "").strip(), int(ano))] += v
    return [
        {
            **recurso(
                guardado[k]["cnpj"],
                guardado[k]["credor"],
                f"s:{k}:{chato(d)}",
                a,
                "f",
                "Lei Rouanet",
                f"https://versalic.cultura.gov.br/#/projetos/{k}",
                origem=titulo(d),
                mecanismo="Lei Rouanet",
                objeto=guardado[k]["nome"],
            ),
            "tipo": "empresa",
            "valor": round(v, 2),
            "situacao": "pago",
        }
        for (k, d, a), v in soma.items()
        if v > 0
    ]


LEITURAS = {"goiania": ler_goiania, "uniao": ler_uniao, "transferencias": ler_transferencias, "estado": ler_estado, "rouanet": ler_rouanet}


# --- a entidade que ainda não está na lista --------------------------------------------------------------------------------------------------


def na_receita(cnpj: str, pega: Baixar = baixar) -> dict[str, Any] | None:
    """O que a Receita diz do CNPJ, sem telefone, e-mail nem sócio; None quando nenhuma consulta respondeu."""
    for base in RECEITA:
        try:
            x = json.loads(baixar(base + cnpj, 30, 1) if pega is baixar else pega(base + cnpj))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"motivo": "CNPJ não achado"}
            continue
        except (OSError, ValueError):
            continue
        return {
            "razao": x.get("razao_social") or "",
            "natureza": digitos(x.get("codigo_natureza_juridica")),
            "situacao": chato(x.get("descricao_situacao_cadastral")),
            "uf": x.get("uf"),
            "municipio": x.get("municipio") or "",
            "cnae": x.get("cnae_fiscal_descricao") or "",
            "bairro": x.get("bairro") or "",
            "abertura": str(x.get("data_inicio_atividade") or "")[:10],
        }
    return None


def por_que_fica_fora(x: dict[str, Any], cnpj: str = "") -> str:
    """'' quando a entidade entra na lista (R100: a associação de escola entra; o órgão público e o que não é OSC, não).
    A inapta que recebeu entra, com a situação na ficha; a baixada já não existe."""
    if x.get("motivo"):
        return str(x["motivo"])
    if x["natureza"] not in OSC:
        return "não é organização da sociedade civil"
    if x["uf"] != "GO":
        return "sede fora de Goiás"
    if x["situacao"] in ("BAIXADA", "NULA"):
        return "baixada na Receita: já não existe"
    if fora_do_recorte({"razao": x["razao"]}):
        return "órgão público, sindicato ou o que não é organização da sociedade civil"
    if cnpj and cnpj[8:12] != "0001":
        return "filial: sede a conferir"
    return ""


def entidade(cnpj: str, x: dict[str, Any], municipios: dict[str, str]) -> dict[str, Any]:
    nome = chato(x["razao"])
    return {
        "cnpj": cnpj,
        "nome": titulo(x["razao"])[:140],
        "razao": titulo(x["razao"])[:140],
        "municipio": municipios.get(chato(x["municipio"]), titulo(x["municipio"])),
        "area": next((a for a, rx in AREAS if re.search(rx, nome)), "outra"),
        "natureza": OSC[x["natureza"]],
        "ano": x["abertura"][:4],
        "fontes": ["Receita Federal"],
        "cadastro": {"abertura": x["abertura"], "situacao": x["situacao"].lower() or "ativa", "cnae": x["cnae"], "bairro": titulo(x["bairro"])},
    }


# --- a soma ao levantamento ------------------------------------------------------------------------------------------------------------------


def _resumo(rec: list[dict[str, Any]], ano: int) -> dict[str, Any]:
    """O ano em uma linha: emenda destinada, empenhada e paga, e o total recebido."""
    do = [r for r in rec if r.get("ano") == ano and not r.get("dup") and r["situacao"] not in SEM_RECURSO]
    if not do:
        return {}
    x: dict[str, Any] = {"pago": round(sum(recebido(r) for r in do)), "n": len(do)}
    if em := [r for r in do if r["tipo"] == "emenda"]:
        v = {
            k: round(sum(max(r.get(c) or 0 for c in cs) for r in em))
            for k, cs in (("destinado", ("destinado", "empenhado", "pago")), ("empenhado", ("empenhado", "pago")), ("pago", ("pago",)))
        }
        peso = Counter[str]()
        for r in em:
            peso[r["autor"]] += (r.get("pago") or 0) * 1000 + (r.get("empenhado") or 0) * 10 + (r.get("destinado") or 0) + 1
        x["emenda"] = {**v, "autores": [a for a, _ in peso.most_common()], "n": len(em), "esferas": "".join(sorted({r["esfera"][:1] for r in em}))}
    return x


def _juntar(antes: list[dict[str, Any]], novos: list[dict[str, Any]], ano_base: int) -> tuple[list[dict[str, Any]], bool]:
    """Os recursos da entidade com os novos. A mesma chave no mesmo ano é o mesmo dinheiro; o que estava só empenhado e foi pago vira o pagamento."""
    rec = [dict(r) for r in antes]
    dono: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rec:
        for k in r.get("chaves") or []:
            dono[k].append(r)
    por: dict[tuple[str, int], float] = defaultdict(float)
    for x in novos:
        por[(x["chave"], x["ano"])] += recebido(x)
    paga = {k for (k, _), v in por.items() if v > 0}
    mudou, visto = False, set()
    for r in rec:  # o que já estava: a leitura nova só completa o valor
        ks, ano = set(r.get("chaves") or []), r.get("ano") or 0
        if not ks or id(r) in visto:
            continue
        juntos = list({id(q): q for k in ks for q in dono[k] if (q.get("ano") or 0) == ano}.values())
        visto |= {id(q) for q in juntos}
        ks |= {k for q in juntos for k in q["chaves"]}
        falta = round(sum(por.get((k, ano), 0) for k in ks) - sum(recebido(q) for q in juntos), 2)
        if falta > 1:
            v = round(recebido(r) + falta, 2)
            r.update({"valor": v, "situacao": "pago", **({"pago": v, "empenhado": max(v, r.get("empenhado") or 0)} if r["tipo"] == "emenda" else {})})
            r.pop("andamento", None)
            r.pop("dup", None)
            mudou = True
        for q in juntos:
            if not recebido(q) and not q.get("dup") and paga & set(q["chaves"]):
                q["dup"] = mudou = True
    federal_antigo = any(r["tipo"] == "governo federal" and recebido(r) and (r.get("ano") or 0) >= 2022 and not r.get("chaves") for r in rec)
    for x in sorted(novos, key=lambda x: not x["chave"].startswith("p:")):  # a indicação entra antes do empenho dela
        k, v = x["chave"], recebido(x)
        if any((r.get("ano") or 0) == x["ano"] for r in dono[k]) or (not v and (dono[k] or k in paga)):
            continue
        if k.startswith("t:") and x["ano"] <= ano_base and federal_antigo:  # o convênio do Transferegov já conta esse dinheiro
            continue
        if k.startswith("m:") and x["tipo"] == "emenda" and (r := _da_indicacao(x, rec)):  # R111: o empenho da emenda que o painel já trazia
            r.update({c: x[c] for c in ("empenhado", "pago", "situacao", "valor") if x.get(c)}, chaves=[*r["chaves"], k])
            dono[k].append(r)
            if v:
                r.pop("andamento", None)
            mudou = True
            continue
        mesmos = [
            r
            for r in rec
            if not r.get("chaves")
            and not recebido(r)
            and r["tipo"] == x["tipo"] == "emenda"
            and r.get("esfera") == x["esfera"]
            and r.get("ano") in (x["ano"], ano_base)
            and x["ano"] <= ano_base + 1
        ]
        if not v and x["ano"] <= ano_base and mesmos:  # a indicação que a lista do levantamento já traz
            continue
        if v and k.startswith("e:"):  # a indicação do ano da emenda, no mesmo valor, é a que agora foi paga
            mesmos += [
                r
                for r in rec
                if r["tipo"] == "emenda"
                and r.get("esfera") == "estadual"
                and not r.get("chaves")
                and not recebido(r)
                and str(r.get("ano")) == k.split(":")[1]
                and abs((r.get("valor") or 0) - v) < 1
            ]
        for r in mesmos:
            if v and chato(r.get("autor")) == chato(x.get("autor")):
                r["dup"] = True
        rec.append({**{a: b for a, b in x.items() if a not in ("cnpj", "credor", "chave")}, "chaves": [k]})
        mudou = True
    return rec, mudou


def _da_indicacao(x: dict[str, Any], rec: list[dict[str, Any]]) -> dict[str, Any] | None:
    """A indicação do painel de Goiânia que este empenho cumpre: o número da emenda, ou o mesmo vereador e o mesmo valor (o empenho corta e troca números)."""
    n, v, melhor = numero_da_emenda(x.get("mecanismo") or ""), x.get("empenhado") or x.get("valor") or 0, (0, None)
    for r in rec:
        ks = r.get("chaves") or []
        if not ks or r.get("dup") or recebido(r) or not all(k.startswith(f"p:{x['chave'][2:6]}:") for k in ks):
            continue
        nums, igual = {k.split(":")[2] for k in ks}, abs((r.get("destinado") or r.get("valor") or 0) - v) < 1
        autor = bool(x.get("autor")) and chato(r.get("autor")) == chato(x["autor"])
        pontos = (4 if n in nums else 0) + (2 if igual else 0) + (1 if autor or (n and any(k.startswith(n + ".") for k in nums)) else 0)
        if pontos > max(2, melhor[0]):
            melhor = (pontos, r)
    return melhor[1]


def recursos_de(novos: dict[str, Any]) -> list[dict[str, Any]]:
    """Os recursos de todas as leituras; da transferência federal, só o que não é emenda."""
    f = novos.get("por_fonte") or {}
    return [r for k in LEITURAS for r in (sem_as_emendas(f.get(k) or [], f.get("uniao") or []) if k == "transferencias" else f.get(k) or [])]


def somar(d: dict[str, Any], novos: dict[str, Any]) -> dict[str, Any]:
    """O levantamento com as leituras novas. Não altera o que recebe."""
    if not d.get("entidades") or not novos.get("por_fonte"):
        return d
    base_ano = int(d.get("ano_ref") or str(d.get("levantado_em") or "0")[:4])
    contrato = set(d.get("empenhos_de_contrato") or [])
    ents = {e["cnpj"]: dict(e) for e in d["entidades"]}
    raiz: dict[str, str] = {}
    for c in ents:
        raiz[c[:8]] = c if c[8:12] == "0001" else raiz.get(c[:8], c)
    municipios = {chato(e["municipio"]): e["municipio"] for e in d["entidades"]}
    por: dict[str, list[dict[str, Any]]] = defaultdict(list)
    nome = {
        r["mecanismo"]: r["especie"]
        for e in d["entidades"]
        for r in e.get("recursos") or []
        if str(r.get("mecanismo")).startswith("ação ") and r.get("especie")
    }
    nome["ação 0515"] = "Dinheiro Direto na Escola (PDDE)"
    for r in recursos_de(novos):
        if r["chave"].startswith("t:"):  # a transferência leva o nome que o levantamento já dá à mesma ação
            r = {**r, "especie": nome.get(r.get("mecanismo") or "", r["especie"])}
        c = r["cnpj"] if r["cnpj"] in ents else raiz.get(r["cnpj"][:8], r["cnpj"])
        if r["chave"].removeprefix("m:") not in contrato:
            por[c].append(r)
    receita = novos.get("receita") or {}
    for c, rs in por.items():
        if c not in ents:
            if c not in receita or por_que_fica_fora(receita[c], c):
                continue
            ents[c] = entidade(c, receita[c], municipios)
        e = ents[c]
        e["recursos"], mudou = _juntar(e.get("recursos") or [], rs, base_ano)
        if mudou:
            e["n_recursos"] = len(e["recursos"])
            e["fontes"] = sorted({*(e.get("fontes") or []), "Leitura automática do Eldorado"})
            if h := sum(x[3] for x in historico(e)):
                e["pago"] = h
    # o resumo do ano passa ao ano novo quando ele já diz alguma coisa: cinquenta entidades com emenda
    novo = Counter(
        a for e in ents.values() for a in {r.get("ano") for r in e.get("recursos") or [] if r["tipo"] == "emenda" and (r.get("ano") or 0) > base_ano}
    )
    ano = max([base_ano, *(a for a, n in novo.items() if n >= 50)])
    for c, e in ents.items():
        if ano != base_ano or c in por:
            if x := _resumo(e.get("recursos") or [], ano):
                e["no_ano"] = x
            else:
                e.pop("no_ano", None)
    cob = []
    lei = novos.get("leituras") or {}
    for x in d.get("cobertura") or []:
        k = next((k for k, t in COBRE.items() if x["fonte"].startswith(t)), None)
        cob.append({**x, "sozinho": FREQUENCIA[k], "desde": base_ano, "em": lei[k]["em"]} if k and k in lei else x)
    return {
        **d,
        "ano_ref": ano,
        "cobertura": cob,
        "entidades": sorted(ents.values(), key=lambda e: (-(e.get("pago") or 0), -(e.get("n_recursos") or 0), -(e.get("n_projetos") or 0), e["nome"])),
    }


def refazer(d: dict[str, Any], cnpjs: list[str]) -> None:
    """Refaz os totais e o resumo do ano das entidades que ganharam recurso (R101)."""
    por, ano = {e["cnpj"]: e for e in d.get("entidades") or []}, int(d.get("ano_ref") or str(d.get("levantado_em") or "0")[:4])
    for e in (por[c] for c in cnpjs):
        e["n_recursos"] = len(e["recursos"])
        if h := sum(x[3] for x in historico(e)):
            e["pago"] = h
        if x := _resumo(e["recursos"], ano):
            e["no_ano"] = x


def ler_novos(raiz: Path = Path(".")) -> dict[str, Any]:
    f = raiz / PASTA / ARQUIVO
    return json.loads(gzip.decompress(f.read_bytes())) if f.exists() else {}


# --- o programa ------------------------------------------------------------------------------------------------------------------------------


PARA_OUTROS = ("cnpj", "credor", "chave", "ano", "esfera", "tipo", "mecanismo", "autor", "pago", "situacao", "valor", "data")


def atualizar(
    d: dict[str, Any], antes: dict[str, Any], quais: list[str], hoje: datetime, pega: Baixar = baixar, consultas: int = 400
) -> tuple[dict[str, Any], list[str]]:
    """As leituras pedidas por cima das anteriores, e o que falhou."""
    desde = int(d.get("ano_ref") or str(d["levantado_em"])[:4])
    nomes = {r["autor"] for e in d["entidades"] for r in e.get("recursos") or [] if r.get("autor") and "não informado" not in r["autor"]}
    autores, guard = Autores(nomes), {k: dict(v) for k, v in (antes.get("guardado") or {}).items()}
    lidos: dict[str, list[dict[str, Any]]] = {k: list(v) for k, v in (antes.get("por_fonte") or {}).items()}
    leituras, falhas = dict(antes.get("leituras") or {}), []
    for q in quais:
        g = guard.get(q, {})
        try:
            rs = LEITURAS[q](desde, hoje.year, autores, g, pega)
        except Exception as e:  # noqa: BLE001  uma fonte fora do ar não impede as outras
            falhas.append(f"{q}: {type(e).__name__}: {str(e)[:300]}")
            print(f"{time.strftime('%H:%M:%S')} {falhas[-1]}", flush=True)
            if q == "rouanet" and g:  # os projetos já lidos ficam guardados, e a próxima leitura continua daí
                guard[q] = g
            continue
        guard[q], lidos[q] = g, rs
        print(f"{time.strftime('%H:%M:%S')} {q}: {len(rs)} recursos", flush=True)
        leituras[q] = {"em": hoje.date().isoformat(), "recursos": len(rs), "ano_mais_novo": max((r["ano"] for r in rs), default=0)}
    tem = {e["cnpj"] for e in d["entidades"]} | {e["cnpj"][:8] for e in d["entidades"]}
    receita = dict(antes.get("receita") or {})
    todos = recursos_de({"por_fonte": lidos})
    da_lista = lambda r: r["cnpj"] in tem or r["cnpj"][:8] in tem  # noqa: E731
    peso = Counter[str]()
    for r in todos:
        if not da_lista(r) and r["cnpj"] not in receita and not NAO_E_OSC.search(chato(r.get("credor"))) and not fora_do_recorte({"razao": r.get("credor")}):
            peso[r["cnpj"]] += int(recebido(r)) + 1
    mudas = 0
    for c, _ in peso.most_common(consultas):
        if (x := na_receita(c, pega)) is not None:
            receita[c] = x
        mudas = 0 if x is not None else mudas + 1
        if mudas == 8:  # a consulta fora do ar fica para a próxima leitura
            break
        time.sleep(0.5 if pega is baixar else 0)
    fica = {c for c, x in receita.items() if not por_que_fica_fora(x)} | (set(peso) - set(receita))
    saida = {
        "regra": "R98: o recurso novo que entra sozinho; só o que é público, sem contato nem dirigente",
        "leituras": leituras,
        "a_conferir": len(set(peso) - set(receita)),
        "receita": receita,
        "guardado": guard,
        # R105: a emenda paga a prefeitura, fundo e a outros fora da lista, só com o que a visão das emendas usa
        "para_outros": [
            {k: r[k] for k in PARA_OUTROS if r.get(k)}
            for r in sorted(todos, key=lambda r: (r["cnpj"], r["chave"], r["ano"]))
            if r["tipo"] == "emenda" and recebido(r) and not da_lista(r) and r["cnpj"] not in fica
        ],
        # o que não é de entidade da lista não se guarda: o arquivo fica pequeno
        "por_fonte": {k: sorted((r for r in v if da_lista(r) or r["cnpj"] in fica), key=lambda r: (r["cnpj"], r["chave"], r["ano"])) for k, v in lidos.items()},
    }
    return saida, falhas


def principal(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Recursos novos das entidades de Goiás")
    p.add_argument("--raiz", type=Path, default=Path("."))
    p.add_argument("--so", default="", help="fontes separadas por vírgula; vazio lê todas")
    a = p.parse_args(argv)
    d, antes = _ler(a.raiz / PASTA, "oscs-go"), ler_novos(a.raiz)
    quais = [x for x in a.so.split(",") if x] or list(LEITURAS)
    novo, falhas = atualizar(d, antes, quais, datetime.now(FUSO))
    if novo != antes:
        bruto = json.dumps(novo, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        (a.raiz / PASTA / ARQUIVO).write_bytes(gzip.compress(bruto, 9, mtime=0))
    antes_, depois = somar(d, antes), somar(d, novo)
    soma = [round(sum(e.get("pago") or 0 for e in x["entidades"])) for x in (d, antes_, depois)]
    print(
        json.dumps(
            {
                "leituras": novo["leituras"],
                "entidades": [len(x["entidades"]) for x in (d, antes_, depois)],
                "recebido": soma,
                "novas na Receita": Counter(por_que_fica_fora(x) or "entra na lista" for x in novo["receita"].values()),
                "a conferir": novo["a_conferir"],
            },
            ensure_ascii=False,
            indent=1,
        )
    )
    for f in falhas:
        print(f"::warning::{f}", file=sys.stderr)
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(principal())
