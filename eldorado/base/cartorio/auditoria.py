"""A auditoria de cada livro: a validação individual e a decupagem dos dados em colunas (livro_dados).

Para cada livro: o portão da missão (é oportunidade?); o território (município de Goiás, estadual de Goiás, capital de
outro estado, estadual de outro estado, nacional, internacional; o município de outro estado fora das capitais sai);
a identidade; cada certidão pelo formato do seu item; e a situação do prazo. Expurgo é exclusão lógica (nada se apaga,
regra de 20/10): o livro sai de uso com a justificativa e continua guardado. Certidão inválida é contestada (não se
apaga) e a estrela é recalculada sem ela. Prazo encerrado não é expurgo: o livro é o programa, e o histórico serve à
previsão. Só grava eventos.
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterator

from ...motores.leitura import normalizar as N
from ..missao import itens as I
from ..missao import portao
from ..missao import regras_portao as R
from ..missao.aptidao import alcance
from ..missao.territorio import UF_DE, _municipios, _norm, cidade_citada, lugar_inteiro, nome_de_cidade
from ..nucleo.correcoes import identidade_da_certidao
from ..nucleo.eventos import Diario, agora
from . import janela, origem, resgate
from .certificacao import esfera_pelo_orgao
from .identidade import quem_ficou
from .selos import RANK

MUNICIPAL = re.compile(r"(?i)prefeitura|munic[íi]pio|\bmunicipal\b|c[âa]mara (?:municipal|de vereadores)|secretaria municipal")
NACIONAL = re.compile(r"(?i)\bnacional\b|todo o (?:brasil|pa[íi]s|territ[óo]rio nacional)|minist[ée]rio|governo federal|\bfederal\b")
INTERNACIONAL = re.compile(r"(?i)internacional|international|\bglobal\b|embaixada|\bonu\b|unesco|unicef|\bpnud\b|\bbid\b|banco mundial")
HISTORICO = re.compile(r"(?i)edital de ano anterior|fase de resultado")   # temporal: num LIVRO (o programa), é histórico, não expurgo
SEM_VALOR = re.compile(r"(?i)n[ãa]o h[áa] valor|sem valor|vari[áa]vel|conforme|a definir|n[ãa]o se aplica|isen|sem repasse|sem contrapartida|"
                       r"n[ãa]o onerosa|US\$|U\$|€|EUR\b|USD\b|libras?|ienes?|euros?|d[óo]lares")
# 17/12/2026 (R46, régua única com o Comandante): o fluxo contínuo também é o "contínuo" sozinho, "a qualquer tempo" e as
# formas em inglês ("anytime", "rolling basis"). O Chrome certificou Misereor ("contínuo") e Rainforest Trust ("Contínuo
# para Viabilidade…", "accepted anytime") como válidos; a régua antiga contestava a certidão ("não tem data"), o livro
# ficava sem prazo, saía do Farol e voltava ao Chrome (15 dos 185 livros do lote de 16/12 já tinham veredito).
CONTINUO = re.compile(r"(?i)fluxo cont[íi]nuo|\bcont[íi]nu[oa]s?\b|perman(?:ente|entemente)|sem prazo de encerramento|em aberto|"
                      r"o ano (?:todo|inteiro)|ao longo de todo|a qualquer (?:tempo|momento)|aberto o ano|any ?time|at any time|"
                      r"rolling(?: basis)?|year[- ]round|on an ongoing basis|"
                      r"\babert[oa]s? (?:[^.;,]{0,30} )?por (?:prazo|tempo) indeterminado|"    # 24/12/2026: a suspensão «por tempo indeterminado», não
                      # 25/12/2026: a leitura já trazia esta frase e a conferência a recusava («não tem data»); com data escrita, vale a data
                      r"^\D*\benquanto houver\b[^.;\d]{0,40}(?:disponibilidade|recursos?|verbas?|saldo|or[çc]amento)")
ENCERRADO = re.compile(r"(?i)sem reabertura de prazo|n[ãa]o implica reabertura|inscri[çc][õo]es encerradas|prazo encerrado|recursos? esgotad|limites? esgotad")
RELATIVO = re.compile(r"(?i)\d+\s*(?:\([a-zç ]+\))?\s*dias")
ESFERAS = [(re.compile(r"(?i)internac"), "internacional"), (re.compile(r"(?i)feder|uni[ãa]o|nacional"), "federal"),
           (re.compile(r"(?i)estad"), "estadual"), (re.compile(r"(?i)munic"), "municipal"),
           (re.compile(r"(?i)priv|ong|empresa|funda[çc]|institut|associa|terceiro setor|sociedade civil"), "privada")]


@dataclass
class Resultado:
    livro: str
    titulo: str
    validacao: str
    abrangencia: str
    motivos: list[str] = field(default_factory=list)
    contestadas: list[str] = field(default_factory=list)
    estrela_antes: str = ""
    estrela_depois: str = ""
    dados: dict[str, Any] = field(default_factory=dict)
    selo_antes: str = "sem"
    selo_depois: str = "sem"


def esfera(texto: str | None) -> str | None:
    for rx, nome in ESFERAS:
        if texto and rx.search(texto):
            return nome
    return None


NOME = r"[A-ZÀ-Ú][\wÀ-ú'’]+(?:\s+(?:d[aeo]s?\s+|d['’])?[A-ZÀ-Ú][\wÀ-ú'’]+){0,4}"
CIDADE_UF = re.compile(rf"({NOME})\s*[/(–-]\s*([A-Z]{{2}})\b")          # 25/12/2026: também «Senador Canedo-GO», com o traço colado
ORGAO_MUNICIPAL = re.compile(r"(?i)(?:funda[çc][ãa]o cultural|secretaria municipal de [\wÀ-ú ]{3,40}?|prefeitura(?: municipal)?|munic[íi]pio|"
                             r"c[âa]mara municipal|fundo municipal de [\wÀ-ú ]{3,40}?)"
                             r" (?:de |do |da )([A-ZÀ-Ú][\wÀ-ú'’]+(?:\s+(?:d[aeo]s?\s+)?[A-ZÀ-Ú][\wÀ-ú'’]+){0,4})")


FEDERAL = re.compile(r"(?i)\bibama\b|icmbio|minist[ée]rio|governo federal|fundo nacional|\bsesai\b|\bdsei\b|funai|universidade federal|"
                     r"instituto federal|\bbndes\b|caixa econ[ôo]mica|banco do brasil|petrobras|\bfiocruz\b|\bembrapa\b|\btrt\s?\d+|\btrf\s?\d|"
                     r"justi[çc]a federal|comando da aeron[áa]utica|\bex[ée]rcito\b|\bmarinha\b|for[çc]a a[ée]rea|\bdcta\b")


ORGAO_MUNICIPAL_FORTE = re.compile(r"(?i)prefeitura|secretaria municipal|c[âa]mara municipal|fundo municipal|funda[çc][ãa]o cultural de")
ESTADUAL = re.compile(r"(?i)secretaria de estado|governo do estado|assembleia legislativa|tribunal de justi[çc]a|\btj[a-z]{2}\b|"
                      r"minist[ée]rio p[úu]blico|\bmp[a-z]{2}\b|defensoria p[úu]blica")
SIGLA_ESTADUAL = re.compile(r"\b[A-Z]{3,7}-(?:AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RS|RO|RR|SC|SP|SE|TO)\b")
LOCAL_PUBLICO = re.compile(r"(?i)prefeitura|municipal|c[âa]mara|di[áa]rio|\bpnab\b|aldir blanc|paulo gustavo|chamamento|credenciamento|\bvara\b|comarca|"
                           r"funda[çc][ãa]o cultural")


# 27/10/2026 (titular, o caso de Mauriti/CE): a cláusula de QUEM PODE PARTICIPAR é prova do município, tão forte quanto o
# título: residir, ter sede, ser domiciliado, ser agente cultural ou organização DO município. A descrição solta do território
# continua não valendo (a regra de 17/10 protege os editais nacionais que citam cidades).
RESTRICAO = re.compile(
    r"(?:resid[aei]\w*|reside\w*|domiciliad\w*|sediad\w*|com\s+sede|tenha\s+sede|estabelecid\w*|atua\w*\s+comprovad\w*|"
    r"agentes?\s+culturais|artistas|organiza\w+|entidades|institui\w+|coletivos)"
    r"[^.;:]{0,60}?\b(?:no|na|do|da|em)\s+munic[ií]pio\s+de\s+([A-ZÀ-Úa-zà-ú][\wÀ-ú' -]{2,40}?)"
    r"(?:\s*(?:/|–|-|,\s*estado\s+d[oe]|\(|\s)\s*([A-Z]{2}|[A-ZÀ-Úa-zà-ú][\wÀ-ú ]{3,25}))?(?=[\s.,;:)/]|$)", re.I)
ESTADO_RESTRITO = re.compile(r"(?:resid[aei]\w*|reside\w*|domiciliad\w*|sediad\w*|com\s+sede|tenha\s+sede|estabelecid\w*|atua\w*)"
                             r"[^.;:]{0,60}?\b(?:no|na|em)\s+(?:estado|unidade\s+da\s+federa\w+)\s+d[eoa]s?\s+"
                             r"([A-ZÀ-Úa-zà-ú][\wÀ-ú ]{3,25}?)(?=[\s.,;:)]|$)", re.I)
NACIONAL_PARTICIPACAO = re.compile(r"todo\s+o\s+territ[oó]rio\s+nacional|todo\s+o\s+(?:brasil|pa[ií]s)|qualquer\s+(?:estado|unidade\s+da\s+federa\w+|"
                                   r"regi[aã]o|munic[ií]pio)\s+(?:do|da)\s+(?:brasil|pa[ií]s|federa\w+)|todas\s+as\s+regi[oõ]es\s+do\s+(?:brasil|pa[ií]s)|"
                                   r"em\s+territ[oó]rio\s+nacional|de\s+todos\s+os\s+estados", re.I)


def participacao(certidoes: dict[str, dict]) -> tuple[str, str | None] | None:
    """27/10/2026 (titular): o território pelas REGRAS DE PARTICIPAÇÃO do edital — (a abrangência, o município) — ou None
    se a cláusula não traz indicação territorial."""
    restrita = restricao_de_participacao(certidoes)
    if restrita:
        nome, uf_cidade = restrita
        _municipios()
        if uf_cidade == "GO":
            return "municipal_go", nome
        if _municipios.capitais.get(_norm(nome)) == uf_cidade:
            return "capital_outro_estado", nome
        return "municipal_fora_go", nome
    req = " ".join(str((certidoes.get(i) or {}).get("valor") or "") for i in ("Requisitos", "Objeto", "Território"))
    e = ESTADO_RESTRITO.search(req)
    if e:
        uf = UF_DE.get(_norm(e.group(1).strip()), "")
        if uf:
            return ("estadual_go" if uf == "GO" else "estadual_outro_estado"), None
    if NACIONAL_PARTICIPACAO.search(req):
        return "nacional", None
    return None


def restricao_de_participacao(certidoes: dict[str, dict]) -> tuple[str, str] | None:
    """O município a que o edital restringe a participação, pelos itens certificados no documento (os requisitos, o objeto e
    o território, com o trecho e a página): (o nome, a UF) conferidos na lista oficial; None se não houver restrição clara."""
    m = _municipios()
    for item in ("Requisitos", "Objeto", "Território"):
        valor = str((certidoes.get(item) or {}).get("valor") or "")
        for nome, resto in RESTRICAO.findall(valor):
            nome = nome.strip(" -")
            uf = resto.strip().upper() if resto.strip().upper() in UF_DE.values() else UF_DE.get(_norm(resto.strip()), "")
            partes = nome.split()
            for j in range(len(partes), 0, -1) if uf else ():       # "Mauriti de Artes/CE" → "Mauriti": a UF escrita confirma
                if uf in m.get(_norm(" ".join(partes[:j])), []):
                    return " ".join(partes[:j]), uf
            # sem a UF, o que vem depois é o resto do nome: «Pedra Branca» não é Pedra, e «São José dos Campos» não era lida
            if not uf and (cidade := _de_que_estado(nome_de_cidade(f"{nome} {resto}".split()), valor)):
                return cidade
    return None


def _de_que_estado(cidade: tuple[str, list[str]] | None, texto: str) -> tuple[str, str] | None:
    """(a cidade, a UF) do nome citado sem a sigla: a capital; a que só existe em Goiás; e a que é com certeza de fora, na UF que o texto diz.
    O nome que também é o de uma cidade goiana, inteiro ou no começo («Barro Alto», «Lagoa Santa», «Valparaíso»), sozinho não prova nada."""
    if not cidade:
        return None
    (nome, ufs), chave = cidade, _norm(cidade[0])
    if capital := _municipios.capitais.get(chave):
        return nome, capital
    if ufs == ["GO"]:
        return nome, "GO"
    if "GO" in ufs or chave in R._nomes_curtos_de_goias():
        return None
    ditas = [uf for estado, uf in UF_DE.items() if uf in ufs and (re.search(rf"\b{uf}\b", texto) or re.search(rf"\b{estado}\b", _norm(texto)))]
    return nome, (ditas or ufs)[0]


def cidade_e_uf(texto: str) -> tuple[str, str] | None:
    """O município nomeado no texto e a sua UF, conferidos na lista oficial: "Cidade/UF", "Cidade (UF)", "Cidade – UF", ou um
    órgão municipal nomeado ("Fundação Cultural de X") quando o nome existe numa só UF."""
    m = _municipios()
    texto = texto or ""
    externo = FEDERAL.search(texto) or ESTADUAL.search(texto) or SIGLA_ESTADUAL.search(texto)
    if externo and not ORGAO_MUNICIPAL_FORTE.search(texto):
        return None                                                 # órgão federal ou estadual: a cidade citada é só o local
    for nome, uf in CIDADE_UF.findall(texto) if LOCAL_PUBLICO.search(texto) else []:   # "Cidade/UF" só com sinal de ato público local
        partes = nome.split()
        for i in range(len(partes)):                                # o nome pode vir depois de outras palavras
            cand = _norm(" ".join(partes[i:]))
            if uf in m.get(cand, []):
                return " ".join(partes[i:]), uf
    return _de_que_estado(cidade_citada(texto), texto)


_DA_PREFEITURA = re.compile(r"(?i)\b(?:prefeitura|munic[íi]pio|municipal|secult\w*|segov|cmdca|comdica|fmdca|funda[çc][ãa]o cultural|"
                            r"secretaria d[eao]s? (?!estado))\b|\bpnab\s*$")
_SO_PARTICIPA = re.compile(r"(?i)\b(?:restrit\w+|organiza[çc][õo]es|entidades|oscs?|grupos|agentes|proponentes|sediad\w+|residentes?|sede|domiciliad\w+|"
                           r"execut\w+|atua\w*|para o)\b[^.;:]{0,40}$")


_TORNA_PUBLICO = re.compile(r"(?i)\s*o?\s*(?:conselho municipal|prefeitura(?: municipal)?|munic[íi]pio) d[^.;]{3,120}?/[a-z]{2}\b")


def _municipio_que_publica(esfera_dita: str | None, territorios: Iterable[dict]) -> tuple[str, str] | None:
    """31/12/2026 (R52): a cidade do interior de outro estado que o próprio edital, de esfera municipal, dá por autora na sua primeira linha: «O CONSELHO
    MUNICIPAL DOS DIREITOS DA CRIANÇA E DO ADOLESCENTE DE SALGUEIRO/PE». A cidade citada no meio de uma frase não prova quem publica. Olha todas as
    certidões de território em pé: a escolhida pode ser a que diz só «Município»."""
    if esfera(esfera_dita) != "municipal":
        return None
    ditos = (_TORNA_PUBLICO.match(str(c.get("trecho") or "")) for c in territorios)
    return next((onde for x in ditos if x and (onde := prefeitura_de_fora(x.group(0)))), None)


def prefeitura_de_fora(texto: str | None) -> tuple[str, str] | None:
    """(a cidade, a UF) da prefeitura do interior de outro estado que o texto dá por autora do edital: «Chamamento 01/SAS/2026 da Prefeitura de Mogi
    Guaçu/SP». A cidade a que a participação se restringe não conta: o edital de empresa, de fundação ou do estado também se restringe a um lugar."""
    m = _municipios()
    for x in CIDADE_UF.finditer(texto or ""):
        partes, uf = x.group(1).split(), x.group(2)
        i = next((i for i in range(len(partes)) if uf in m.get(_norm(" ".join(partes[i:])), [])), None)
        if i is None or uf in ("GO", "DF") or _municipios.capitais.get(_norm(" ".join(partes[i:]))) == uf:
            continue
        frase = max(texto.rfind(". ", 0, x.start()), texto.rfind("; ", 0, x.start()), x.start() - 110, 0)
        antes = texto[frase:x.start()] + " ".join(partes[:i])
        if not _SO_PARTICIPA.search(antes) and (_DA_PREFEITURA.search(antes) or re.match(
                r"(?i)\s*\(?[^.;]{0,60}?(?:secretaria|prefeitura|edital municipal|chamamento)", texto[x.end():x.end() + 70])):
            return " ".join(partes[i:]), uf
    return None


CHEGA_A_GOIAS = ("municipal_go", "estadual_go", "nacional", "internacional")


def territorio_lido(certidoes: dict[str, dict]) -> tuple[str, str | None] | None:
    """24/12/2026 (R31): onde a oportunidade vale, nas palavras de quem leu o edital, quando ela alcança Goiás. O estado gravado no livro é o
    da página em que o motor o achou, e dez oportunidades abertas para todo o país apareciam no mapa como de São Paulo, do Acre ou do Pará.
    O lugar de fora continua com as regras de sempre: a exclusão pede a prova do município."""
    c = certidoes.get("Território") or {}
    if c.get("fase") not in LEU_O_EDITAL or c.get("situacao") == "dispensado":
        return None
    valor = str(c.get("valor") or "")
    for texto in (re.split(r"[(;:—]", valor)[0], valor):                # o que vem primeiro decide: «nacional (Brasil), inclui Goiânia»
        onde, lugar = alcance(texto)
        if onde == "pais":
            return ("internacional" if lugar.startswith("internacional") else "nacional"), None
        if onde == "vizinho":
            return "municipal_go", lugar.split("/")[0]
        if onde == "aqui":
            return ("municipal_go", lugar) if lugar == "Goiânia" else ("estadual_go", None)
        if onde == "fora":
            return None
    return None


def territorio(livro: dict[str, Any], certidoes: dict[str, dict]) -> tuple[str, str | None]:
    """(abrangência, município). A leitura do edital vence quando as regras do livro dizem que ele não chega a Goiás (ou não sabem); de quem
    já chega, ela só completa o município."""
    onde, municipio = _territorio_do_livro(livro, certidoes)
    lido = territorio_lido(certidoes)
    return lido if lido and (onde not in CHEGA_A_GOIAS or lido[0] == onde) else (onde, municipio)


def _territorio_do_livro(livro: dict[str, Any], certidoes: dict[str, dict]) -> tuple[str, str | None]:
    """27/10/2026 (titular): pelas REGRAS DE PARTICIPAÇÃO do edital; com edital e sem indicação territorial na participação, em
    branco (None, nunca 'nacional' por suposição); só sem edital, pelas regras do portão (o título, o órgão e o site)."""
    pela_participacao = participacao(certidoes)
    if pela_participacao:
        return pela_participacao
    if any((c or {}).get("_edital") for c in certidoes.values()):
        return None, None                                              # o edital não restringe o território: em branco
    uf = (livro.get("uf") or "").upper()
    terr = (certidoes.get("Território") or {}).get("valor") or ""
    texto = f"{livro.get('titulo') or ''} {livro.get('orgao') or ''} {terr}"
    item = {"titulo": livro.get("titulo"), "orgao": livro.get("orgao"), "uf": uf if len(uf) == 2 and uf not in ("BR", "IN") else None,
            "url": livro.get("link_oficial"), "link_oficial": livro.get("link_oficial")}
    cidade = cidade_citada(texto)
    municipio = cidade[0] if cidade else None
    # a evidência do município vence a UF de origem, e vem de QUEM PUBLICA (título e órgão), nunca da descrição do território
    nomeada = cidade_e_uf(f"{livro.get('titulo') or ''} {livro.get('orgao') or ''}")
    if nomeada:
        nome, uf_cidade = nomeada
        _municipios()
        if uf_cidade == "GO":
            return "municipal_go", nome
        if _municipios.capitais.get(_norm(nome)) == uf_cidade:
            return "capital_outro_estado", nome
        return "municipal_fora_go", nome
    if uf == "IN" or (not uf and INTERNACIONAL.search(texto)):
        return "internacional", None
    if R.municipal_fora_de_goias(item):
        return "municipal_fora_go", municipio
    if uf == "GO" or (not uf and R._municipio_goiano(texto)):
        return ("municipal_go" if MUNICIPAL.search(texto) or R._municipio_goiano(texto) else "estadual_go"), municipio
    if uf == "BR":
        return "nacional", None
    if len(uf) == 2:
        if MUNICIPAL.search(texto) and (R.capital_citada(texto) or R.capital_citada(f"{texto} {livro.get('link_oficial') or ''}")):
            return "capital_outro_estado", municipio
        return "estadual_outro_estado", None                      # sem cidade verificada não se elimina: estadual (17/10)
    if NACIONAL.search(texto):
        return "nacional", None
    link = str(livro.get("link_oficial") or "")
    host = (re.match(r"https?://([^/]+)", link) or [None, ""])[1].lower()
    estado = re.search(r"\.([a-z]{2})\.(?:gov|leg|jus|mp|def)\.br$", host)
    if estado:                                                  # a UF pelo endereço do site oficial
        uf_end = estado.group(1).upper()
        if R.municipal_fora_de_goias({**item, "uf": uf_end}):
            return "municipal_fora_go", municipio
        municipal = R.municipio_pelo_endereco(link)
        if uf_end == "GO":
            return ("municipal_go" if municipal else "estadual_go"), municipio
        return ("capital_outro_estado" if municipal else "estadual_outro_estado"), municipio
    if host.endswith(".gov.br") or host == "gov.br":
        return "nacional", None
    return "indeterminado", municipio


# 21/12/2026 (Chrome): a página do CapitaAI passou a trazer a propaganda do próprio site, e o Objeto era certificado com
# ela ("antes do prazo. Os editais abertos estão na lista pública, sem cadastro") — 3 livros foram ao Farol assim
AVISO_DE_AGREGADOR = re.compile(r"(?i)editais abertos est[ãa]o na lista p[úu]blica|em centenas de [óo]rg[ãa]os e financiadores|"
                                r"te avisa antes do prazo|ver editais (?:abertos|ativos)")


# 24/12/2026: aqui só se pergunta se HÁ data; o ano quem decide é a leitura do prazo. Com a referência em outubro, a regra da virada do
# ano (`normalizar.VIRADA_DE_ANO_DIAS`) apagava as datas sem ano de 31/01 a 21/04, e 63 prazos certos de 2027 foram contestados numa só
# passagem. O meio de um ano bissexto não deixa nenhum dia do ano a mais de 100 dias da virada
MEIO_DO_ANO = date(2028, 7, 1)
DIAS_POR_EXTENSO = re.compile(r"(?i)\b(?:uma?|dois|duas|tr[êe]s|quatro|cinco|seis|sete|oito|nove|dez|quinze|vinte|trinta)\b[^.;\n]{0,25}\b(?:dias?|horas?)\b")
RESULTADO_DE_OUTRO_ATO = "anterior ao fim da inscrição (é de outro ato ou de outra edição)"
REGUA_ERRADA = date(2026, 10, 22)     # a referência de antes: diz quais datas a conferência recusou sem razão (`a_reabrir`)


# 24/12/2026 (R10, R11): quem leu o edital responde com palavras quando o edital não traz o número: «Dedução de até 6% do IR», «Sem repasse
# financeiro: cessão de recicláveis», «Resultado publicado no site do MMA». A régua de formato, feita para o que os motores recortam, jogava
# fora essas respostas: 63 livros do Farol caíram de ouro para prata. O prazo de inscrição continua a exigir a data (é ele que abre e fecha)
LEU_O_EDITAL = I.LEU_O_EDITAL
RESPONDE_COM_PALAVRAS = ("Valor", "Resultado", "Prazo de recurso")


def conferir_certidao(item: str, valor: str | None, fase: str | None = None) -> str | None:
    """O motivo de contestar a certidão pelo formato do seu item; None se ela serve. A `fase` diz quem respondeu."""
    v = (valor or "").strip()
    if len(v) < 3:
        return "valor vazio"
    if I.sem_o_dado(item, v):
        return "sem o dado"
    if AVISO_DE_AGREGADOR.search(v):
        return "texto de propaganda do agregador, não do edital"
    if fase in LEU_O_EDITAL and item in RESPONDE_COM_PALAVRAS:
        return None
    if item == "Prazo de inscrição" and not N.datas(v, MEIO_DO_ANO) and not CONTINUO.search(v) and not ENCERRADO.search(v):
        return "não tem data"
    if item == "Resultado" and not N.datas(v, MEIO_DO_ANO) and not RELATIVO.search(v):
        return "não tem data nem prazo"
    if item == "Valor":
        nums = N.valores(v)
        if not nums and not SEM_VALOR.search(v):
            return "não tem valor em reais"
        if nums and max(nums) < 100:
            return f"valor implausível ({max(nums):.0f} reais)"
    if item == "Prazo de recurso" and not re.search(r"\d", v) and not DIAS_POR_EXTENSO.search(v):
        return "não tem prazo"
    if item == "Esfera" and esfera(v) is None:
        return "esfera não reconhecida"
    if item == "Território" and fase not in (*LEU_O_EDITAL, *I.FASES_VALIDADAS) and re.match(r"(?i)(?:estado|munic[íi]pio) d[eoa]s? ", v) \
            and not lugar_inteiro(v):
        return "não é o nome de um estado nem de uma cidade"
    return None


def trecho_de_outro_assunto(item: str, valor: str | None, trecho: str | None, fase: str | None) -> str | None:
    """24/12/2026 (R31): o motivo de contestar a certidão automática cujo trecho não fala do item: a IA gravava o prazo de inscrição como
    «Prazo de recurso», e o item saía da lista do que buscar. Sem trecho, ou com o trecho igual ao valor, não há o que conferir; a de quem
    leu o edital e a validada valem sempre: contestada aqui, a resposta do Claude seria reaberta (`respostas_a_reabrir`) a cada passagem."""
    if fase in (*LEU_O_EDITAL, *I.FASES_VALIDADAS) or not trecho or I.fala_do_item(item, trecho) or _norm(trecho) == _norm(str(valor)):
        return None
    return "o trecho não fala do item"


def recusa(certidao: dict[str, Any]) -> str | None:
    """O motivo de a régua de hoje não aceitar esta certidão, pelo formato do item ou pelo trecho; None se ela serve."""
    c = certidao
    return conferir_certidao(c["item"], c["valor"], c.get("fase")) or trecho_de_outro_assunto(c["item"], c["valor"], c.get("trecho"), c.get("fase"))


def _situacao(historico: bool, continuo: bool, fim: date | None, hoje: date) -> str:
    if historico and (not fim or fim < hoje):
        return "encerrada"
    if not fim:
        return "aberta" if continuo else "sem prazo"
    return "aberta" if fim >= hoje else "encerrada"


def referencia_do_prazo(certidao: dict | None, publicado: str | None, hoje: date) -> date | None:
    """14/12/2026 (parecer de certificação, P1): a data do DOCUMENTO, para dar o ano à data sem ano do prazo — a data mais
    recente (até hoje) citada com o ano no próprio trecho da certidão ("Publicado em 13 de julho de 2026 ... até 17 de
    julho"); sem ela, a data de publicação do achado do livro; sem ela, o ano citado no trecho. Sem nenhuma: None (o ano não se inventa pela data de
    hoje — a notícia de 2025 com "até 27 de fevereiro", lida em dezembro de 2026, virava prazo aberto de 2027)."""
    lido_em = int(m.group(0)) if (m := re.match(r"20\d{2}", str((certidao or {}).get("em") or ""))) else hoje.year
    do_trecho = [d for d in N.datas((certidao or {}).get("trecho") or "", so_com_ano=True) if d <= hoje and d.year <= lido_em]
    if do_trecho:
        return max(do_trecho)
    try:
        d = date.fromisoformat(str(publicado)[:10]) if publicado else None
    except ValueError:
        d = None
    if d and d <= hoje:
        return d
    anos = [int(a) for a in re.findall(r"\b(20[0-9]{2})\b", (certidao or {}).get("trecho") or "") if int(a) <= min(hoje.year, lido_em)]
    return date(max(anos), 1, 1) if anos else None     # o ano citado no trecho ("a 23ª edição, em 2026"): o ano do documento


def ler_prazo(texto: str, historico: bool, referencia: date | None, hoje: date) -> tuple[str, date | None, date | None]:
    """14/12/2026 (R46, parecer P1 — uma régua só para o prazo): a leitura ÚNICA do prazo de inscrição, para a validação
    (a ficha do livro), o arquivamento e o Cartório: (situação, início, fim). O fim é a MAIOR data do texto (antes a
    validação usava a maior e o arquivamento a última: "25 de fevereiro a 25 de março de 2021" dava aberta numa e encerrada
    na outra, e o livro girava entre o arquivo e o Farol)."""
    historico = historico or bool(ENCERRADO.search(texto)) or bool(janela.SEM_CHAMADA.search(texto))   # a norma diz que não reabre
    continuo = bool(CONTINUO.search(texto)) or bool(janela.CICLO.search(texto))
    if continuo and not historico and not N.datas(texto, so_com_ano=True):
        # 17/12/2026: o fluxo contínuo cujas datas não têm o ano são ciclos que se repetem ("1º de março, 1º de julho e
        # 1º de outubro de cada ano"): aberto, sem data (regua: SEM DATA = fluxo contínuo); antes o ciclo já passado
        # encerrava o programa permanente
        return "aberta", None, None
    # 24/12/2026 (titular: «Aplicar assim», o parecer dos motores): a data da publicação e a do começo nunca são o fim; a duração
    # escrita dá o fim; o contínuo sem fim é aberto; o resto sem fim é «sem prazo», e não «encerrada» (janela.py)
    j = janela.ler(texto, referencia)
    fim, inicio = j["fim"], j["inicio"]
    if j["reabre"] and not historico and (fim is None or fim < hoje):   # o programa que fecha no fim do ano e reabre
        return "aberta", j["reabre"], None
    if fim and fim.year >= 2100:                      # 31/12/2026: «2111-01-01» é o «sem fim» do Mapa da Cultura, e não um prazo
        continuo, fim = True, None
    return _situacao(historico, continuo, fim, hoje), inicio, fim


def prazo(certidoes: dict[str, dict], livro: dict[str, Any], hoje: date, referencia: date | None = None) -> str:
    """A situação do prazo da oportunidade atual: aberta, encerrada ou sem prazo (a ferramenta de validação). A mesma
    leitura da validação (`ler_prazo`), com a data do documento (`referencia_do_prazo`)."""
    motivo = portao.motivo({"titulo": livro.get("titulo"), "orgao": livro.get("orgao"), "uf": livro.get("uf"), "url": livro.get("link_oficial")},
                           hoje.isoformat())
    cert = certidoes.get("Prazo de inscrição")
    if referencia is None:
        referencia = referencia_do_prazo(cert, livro.get("publicado_em"), hoje)
    return ler_prazo(_primeiro(certidoes, "Prazo de inscrição") or "", bool(motivo and HISTORICO.search(motivo)), referencia, hoje)[0]


def _primeiro(certidoes: dict[str, dict], item: str) -> str | None:
    c = certidoes.get(item)
    return c.get("valor") if c else None


def _provas_da_fila(con: sqlite3.Connection) -> dict[str, dict[str, str]]:
    """O texto certificado dos livros na preparação e na análise externa (sem o catálogo, R44), com o Território e a Esfera."""
    provas: dict[str, dict[str, str]] = {}
    try:
        for c in con.execute("SELECT c.livro_id, c.item, c.valor, c.trecho FROM certidao c JOIN passaporte p ON p.livro_id = c.livro_id "
                             "WHERE c.situacao = 'comprovado' AND p.fase IN ('preparacao', 'analise externa') "
                             "AND c.livro_id NOT LIKE 'captacao-%'"):
            pv = provas.setdefault(c["livro_id"], {"texto": "", "Território": "", "Esfera": ""})
            pv["texto"] += f" . {c['valor'] or ''} . {c['trecho'] or ''}"
            if c["item"] in ("Território", "Esfera"):
                pv[c["item"]] += f" . {c['valor'] or ''}"
    except sqlite3.Error:                              # o banco sem a tabela (o ensaio): só a regra do título, como antes
        return {}
    return provas


def _municipio_provado(lv: sqlite3.Row | dict[str, Any], pv: dict[str, str]) -> str | None:
    """24/12/2026 (R52): o livro da FILA com o município no meio do título. O agregador grava a UF «BR» e a ficha dizia
    «nacional» para o edital de prefeitura do interior (6 esperavam o Chrome). Três provas, todas do edital: a cidade no título;
    «Prefeitura/Município de X» no texto certificado; e o Território com a mesma cidade ou a Esfera municipal. Faltou uma,
    fica para o Chrome. O arquivo (as edições passadas) e o Farol não são revistos por esta prova."""
    if str(lv["abrangencia"] or "") in ("internacional", "municipal_go", "estadual_go"):
        return None
    quem = f"{lv['titulo'] or ''} {lv['orgao'] or ''}"
    cid = R.cidade_do_titulo_provada(lv["titulo"], pv["texto"])
    if not cid or cid[1] in ("GO", "DF") or re.sub(r"[^a-z]", "", cid[0]) in R._CAPITAIS_SEM_ESPACO or R.capital_citada(quem) \
            or R._municipio_goiano(quem):
        return None
    if cid[0] not in R._sem_acento(pv["Território"]) and "municipal" not in R._sem_acento(pv["Esfera"]):
        return None
    return f"município de outro estado ({cid[1]}, não capital) — {cid[0]} (no título e no texto do edital)"


def fora_do_escopo(con: sqlite3.Connection) -> dict[str, str]:
    """10/11/2026 (titular): a revisão do ESCOPO GEOGRÁFICO a cada passagem — a regra do portão aplicada aos livros vivos (os
    que entraram pela leitura dos mapas de site, com o endereço no lugar do título, passavam pela regra antiga e não eram
    reavaliados). Livro → o motivo. Ficam de fora o catálogo (R44) e os livros no Farol (validados: a decisão é da titular).
    Fica: Goiás, nacional, internacional, estadual de outro estado, a capital de outro estado e o ato de vários municípios
    com a capital incluída; sai: o município do interior de outro estado."""
    from ..missao import regras_portao as R
    con.row_factory = sqlite3.Row
    saida = {}
    provas = _provas_da_fila(con)
    for lv in con.execute("SELECT l.id, l.titulo, l.orgao, l.uf, l.link_oficial, l.link_divulgacao, d.abrangencia FROM livro l "
                          "JOIN passaporte p ON p.livro_id = l.id LEFT JOIN livro_dados d ON d.livro_id = l.id "
                          "WHERE l.situacao NOT IN ('excluido', 'unido') AND p.fase <> 'farol' AND l.id NOT LIKE 'captacao-%'"):
        m = R.municipal_fora_de_goias({"titulo": lv["titulo"], "orgao": lv["orgao"], "uf": lv["uf"], "abrangencia": lv["abrangencia"],
                                       "url": lv["link_oficial"] or lv["link_divulgacao"], "link_divulgacao": lv["link_divulgacao"]})
        if not m and lv["id"] in provas:
            m = _municipio_provado(lv, provas[lv["id"]])
        if m:
            saida[lv["id"]] = m
    return saida


# 14/12/2026 (parecer P1): a leitura do prazo mudou (o ano pela data do documento; uma régua só); todo livro vivo validado
# antes desta versão é validado de novo, uma vez, para a ficha deixar de trazer o ano inventado
# 24/12/2026 (parecer dos motores): de novo, uma vez, com o começo e a duração lidos (janela.py)
# 24/12/2026 (manutenção): e mais uma, com a leitura do edital à frente da certidão antiga (itens.melhor)
# 31/12/2026: e mais uma, com o prazo lido data por data, a virada do ano e a janela dos programas anuais
VERSAO_DO_PRAZO = "2026-12-31T11:49:00+00:00"


def pendentes(con: sqlite3.Connection) -> set[str]:
    """Os livros sem a validação, ou alterados depois dela, ou vivos e validados antes da versão atual do prazo; os que têm uma certidão a
    reabrir ou a recusar pela régua de hoje, ou gravada depois da validação; e os que a titular arquivou e a ficha ainda não dá por encerrados."""
    dela = da_titular(con)
    return {r[0] for r in con.execute("SELECT l.id FROM livro l LEFT JOIN livro_dados d ON d.livro_id = l.id "
                                      "WHERE d.livro_id IS NULL OR l.atualizado_em > d.validado_em "
                                      "OR (l.situacao NOT IN ('excluido', 'unido') AND d.validado_em < ?)", (VERSAO_DO_PRAZO,))} \
        | set(a_reabrir(con)) | a_recusar(con) | certificados_depois(con) \
        | (dela and {lid for lid, sit in con.execute("SELECT livro_id, situacao_prazo FROM livro_dados") if lid in dela and sit != "encerrada"})


def certificados_depois(con: sqlite3.Connection) -> set[str]:
    """25/12/2026 (R40, R46, R69): os livros vivos que ganharam certidão depois da validação. Gravá-la não muda a data do livro, e a ficha (a capa,
    o índice, o Farol) ficava com o dado velho: o valor que `completar_valores` conserta seguia mil vezes menor em 386 livros do ensaio. O `>=` é
    porque as duas gravações caem às vezes no mesmo segundo; validado de novo, o livro sai da lista. A data no futuro o prenderia nela."""
    try:
        return {r[0] for r in con.execute(
            "SELECT DISTINCT c.livro_id FROM certidao c JOIN livro l ON l.id = c.livro_id JOIN livro_dados d ON d.livro_id = l.id "
            "WHERE c.situacao IN ('comprovado', 'dispensado') AND c.em >= d.validado_em AND c.em <= ? AND l.situacao NOT IN ('excluido', 'unido')", (agora(),))}
    except sqlite3.Error:
        return set()


def a_recusar(con: sqlite3.Connection) -> set[str]:
    """24/12/2026: os livros vivos com uma certidão automática em pé que a régua recusa, ou cujo trecho não fala do item. O Interceptador
    grava a certidão sem mexer na data do livro, e a validação não voltava a ele: «Resultado» = «Resultado» ficava como prova em 32
    livros do Farol e em 149 da fila do Chrome. Contestada, a certidão deixa a lista."""
    try:
        return {lid for lid, item, valor, trecho in con.execute(
            "SELECT c.livro_id, c.item, c.valor, c.trecho FROM certidao c JOIN livro l ON l.id = c.livro_id JOIN livro_dados d ON d.livro_id = l.id "
            "WHERE c.situacao = 'comprovado' AND c.fase = 'certificacao' AND l.situacao NOT IN ('excluido', 'unido')")
            if conferir_certidao(item, valor) or trecho_de_outro_assunto(item, valor, trecho, "certificacao")}
    except sqlite3.Error:
        return set()


def prazos_a_reabrir(con: sqlite3.Connection) -> dict[str, int]:
    """24/12/2026 (R70): {livro: a certidão}. O prazo que o Claude leu («contínuo», «a qualquer tempo») e que a régua antiga contestou
    por «não tem data» volta a valer: o COMPOR do MP-GO estava aberto e ficava sem prazo. Só no livro que o último veredito do Claude
    dá por válido, só a leitura mais recente dele e só enquanto não houver outra leitura dele em pé."""
    validos = validos_pelo_chrome(con)
    if not validos:
        return {}
    marcas = ",".join("?" * len(I.FASES_CHROME))
    ultima: dict[str, tuple[int, str, str]] = {}
    for cid, lid, sit, valor in con.execute(
            f"SELECT c.id, c.livro_id, c.situacao, c.valor FROM certidao c JOIN livro l ON l.id = c.livro_id WHERE c.item = 'Prazo de inscrição' "
            f"AND c.fase IN ({marcas}) AND l.situacao NOT IN ('excluido', 'unido') ORDER BY c.id", I.FASES_CHROME):
        if lid in validos and (lid not in ultima or ultima[lid][1] not in ("comprovado", "dispensado")):
            ultima[lid] = (cid, sit, valor or "")
    return {lid: cid for lid, (cid, sit, valor) in ultima.items()
            if sit == "contestado" and CONTINUO.search(valor) and conferir_certidao("Prazo de inscrição", valor) is None}


def respostas_a_reabrir(con: sqlite3.Connection) -> dict[str, set[int]]:
    """24/12/2026 (R10): {livro: as respostas do Claude, ou da titular, que a régua de formato contestou}. Só a leitura mais recente do
    item e só enquanto não houver outra em pé; a cópia trazida numa união não conta (a do próprio livro é que responde por ele)."""
    fases, itens = ",".join("?" * len(LEU_O_EDITAL)), ",".join("?" * len(RESPONDE_COM_PALAVRAS))
    ultima: dict[tuple[str, str], tuple[int, str, str, str]] = {}
    for cid, lid, item, sit, valor, fase in con.execute(
            f"SELECT c.id, c.livro_id, c.item, c.situacao, c.valor, c.fase FROM certidao c JOIN livro l ON l.id = c.livro_id "
            f"WHERE c.fase IN ({fases}) AND c.item IN ({itens}) AND l.situacao NOT IN ('excluido', 'unido') "
            f"AND COALESCE(c.justificativa, '') NOT LIKE '%(da união com o livro%' ORDER BY c.id", (*LEU_O_EDITAL, *RESPONDE_COM_PALAVRAS)):
        if (lid, item) not in ultima or ultima[lid, item][1] not in ("comprovado", "dispensado"):
            ultima[lid, item] = (cid, sit, valor or "", fase)
    saida: dict[str, set[int]] = {}
    for (lid, item), (cid, sit, valor, fase) in ultima.items():
        if sit == "contestado" and conferir_certidao(item, valor) and conferir_certidao(item, valor, fase) is None:
            saida.setdefault(lid, set()).add(cid)
    return saida


# 02/01/2027 (titular: a validação de 02/01; «Qualquer ordem já está autorizado»): as certidões que a titular contestou por virem de outra
# edição ou de outro diário (os 6 avisos de Goiás: eventos/2027/01/02/titular-avisos-0201.jsonl), pela prova, a mesma em qualquer banco.
# A reabertura de `a_reabrir` é para o que uma RÉGUA errada contestou; a contestação da titular nunca volta sozinha. Sem isto, a primeira
# passagem reabriu o prazo alheio de Posse, Porangatu e Goiatuba e os arquivou de novo
CONTESTADAS_PELA_TITULAR = frozenset({
    "11e9d6715834072705e76387", "13ed13a64a714b72ca48034d", "15350a080eb03b4dc22e4e8a", "195f351c2b01c6136a29f539", "20de9ef50c80db3448c372f9",
    "2886e951a3c653a0fb6c1bb5", "2c7f854e7a418d916c33b0e4", "2ede7e65212d82fa2fbdfb19", "30d373ddc52d21858cc42d20", "367d8ac1e089c78fafdfa713",
    "39048615994c449d129b2d25", "4eabd6962db85a9e6bf5cdcc", "50e64781300f8e2f042a4a09", "516b102c8d95f01daecbfc9e", "5260b12bf1e008f1c92db36b",
    "547d1da0d70f90d56a2cbdca", "558951ac709f2e7107cd03c4", "58432591c0218d69441be34f", "58f7bcd4dd49f1a4e7e4fc49", "5af3bdd15d1e7b63960edd5a",
    "5f1e5f1f2a6b4234195d35e9", "609abb9c784983d20c1498ab", "6f29f3eaeb7c8d5bbe41ba31", "767d526cf4f384b99b125865", "781af82744907dfd8ed363aa",
    "7a193f6781e58909f23ac4a3", "7b7c18db2110e502faa4046d", "7e81ac38c1c1093e372f855a", "924a34e2ea8276690c86685f", "930cf581cb80f612b4a483fa",
    "a5d72a25049f685cbe338cb6", "a7461d36007aaed091444780", "ac6b35208657e35a972ea2d9", "af62c5f4564d4baa4aade4c7", "b13c95682164f239a8ffa288",
    "bd68a0e4394f1ecb2a49fbde", "c321b98bda5f555346f80bed", "d80367a4f3785b5cd50a8e8a", "e25b46226a51f7e87cb11a84", "e8ecca69bc49f7f0185e99ac",
    "f2254e190baa3ac6daf6e5cd", "f3c2bf1c33cb58b04153f93f",
})


def a_reabrir(con: sqlite3.Connection) -> dict[str, set[int]]:
    """{livro: as certidões que uma régua errada contestou e que voltam a valer}: o prazo contínuo que o Claude leu (`prazos_a_reabrir`) e,
    desde 24/12/2026, a data sem ano que a conferência deixou de ver como data («27 de fevereiro») e a resposta por extenso de quem leu o
    edital (`respostas_a_reabrir`). Só a do livro vivo e só a que a régua de hoje aceita; reaberta, não volta à lista. 25/12/2026: a da edição
    passada não volta para a atual."""
    todas: dict[str, set[int]] = {lid: {cid} for lid, cid in prazos_a_reabrir(con).items()}
    try:
        for lid, cids in respostas_a_reabrir(con).items():
            todas.setdefault(lid, set()).update(cids)
    except sqlite3.Error:
        pass
    try:
        linhas = con.execute("SELECT c.id, c.livro_id, c.item, c.valor, c.trecho, c.fase FROM certidao c JOIN livro l ON l.id = c.livro_id "
                             "WHERE c.situacao = 'contestado' AND c.item IN ('Prazo de inscrição', 'Resultado') "
                             "AND l.situacao NOT IN ('excluido', 'unido')").fetchall()
        for cid, lid, item, valor, trecho, fase in linhas:
            if conferir_certidao(item, valor) or trecho_de_outro_assunto(item, valor, trecho, fase):
                continue
            if N.datas(valor or "", REGUA_ERRADA) or not N.datas(valor or "", MEIO_DO_ANO):
                from . import datas_da_inscricao as _di
                lido = _di.prazo([(1, trecho or "")]) if item == "Prazo de inscrição" else None
                if not lido or _di.escritas(lido[0])[-1:] != _di.escritas(valor or "")[-1:] or con.execute(
                        "SELECT 1 FROM certidao WHERE livro_id = ? AND item = ? AND situacao IN ('comprovado', 'dispensado')", (lid, item)).fetchone():
                    continue
            validada = [r for r in con.execute("SELECT valor, fase FROM certidao WHERE livro_id = ? AND item = ? AND situacao IN ('comprovado', "
                                               "'dispensado')", (lid, item)) if r[1] in I.FASES_VALIDADAS]
            if all(_norm(str(v[0])) == _norm(str(valor)) for v in validada):
                todas.setdefault(lid, set()).add(cid)
    except sqlite3.Error:
        pass
    from .edicao import aberturas, da_passada
    alheias = I.copias_de_livro_vivo(con) if todas else set()
    todas = {lid: sem for lid, cids in todas.items() if (sem := cids - alheias)}
    abertas = aberturas(con) if todas else {}
    for lid in [x for x in todas if x in abertas]:
        todas[lid] = {cid for cid in todas[lid] if not da_passada(dict(zip(
            ("livro_id", "item", "em"), con.execute("SELECT livro_id, item, em FROM certidao WHERE id = ?", (cid,)).fetchone(), strict=True)), abertas)}
        if not todas[lid]:
            del todas[lid]
    for lid in list(todas):                                 # 02/01/2027: a contestação da titular fica (CONTESTADAS_PELA_TITULAR)
        todas[lid] = {cid for cid in todas[lid] if identidade_da_certidao(con, cid).get("prova") not in CONTESTADAS_PELA_TITULAR}
        if not todas[lid]:
            del todas[lid]
    return todas


VALORES_POR_PASSAGEM = 250


def completar_valores(con: sqlite3.Connection, diario: Diario, limite: int = VALORES_POR_PASSAGEM) -> int:
    """24/12/2026 (R69): o valor cortado na leitura antiga («R$ 30 milhões» guardado como «R$ 30 mil») dá lugar ao valor inteiro
    do MESMO trecho, no mesmo documento: a certidão cortada é contestada (não se apaga) e a inteira é gravada. Os livros vivos
    primeiro, um tanto por passagem; o livro corrigido não volta à lista. Nada mais do livro muda."""
    feitos = 0
    for cid, lid, valor, trecho, pagina, fase, justificativa, doc, sha in con.execute(
            "SELECT c.id, c.livro_id, c.valor, c.trecho, c.pagina, c.fase, c.justificativa, c.documento_id, o.sha256 FROM certidao c "
            "JOIN livro l ON l.id = c.livro_id LEFT JOIN passaporte p ON p.livro_id = l.id LEFT JOIN documento o ON o.id = c.documento_id "
            "WHERE c.item = 'Valor' AND c.situacao = 'comprovado' AND length(c.valor) < 25 AND l.situacao NOT IN ('excluido', 'unido') "
            "ORDER BY COALESCE(p.fase, '') = 'arquivo', c.id").fetchall():
        if feitos >= limite:
            break
        inteiro = N.valor_inteiro(valor, trecho)
        if inteiro == (valor or "").strip():
            continue
        diario.emitir("certidao.contestada", "auditoria", {**identidade_da_certidao(con, cid), "situacao": "contestado"})
        diario.emitir("certidao.gravada", "auditoria", {
            "livro_id": lid, "item": "Valor", "valor": inteiro, **({"documento_sha256": sha} if sha else {"documento_id": doc}), "pagina": pagina,
            "trecho": trecho, "fase": fase, "situacao": "comprovado", "justificativa": justificativa, "em": agora()})
        feitos += 1
    return feitos


def abrangencia_do_codigo(codigo: str | None) -> str | None:
    """17/11/2026 (C-16): a abrangência pelo código de ouro (R58: ABRANGÊNCIA-OBJETO-AÇÃO-NNNN, verificada no edital) —
    XXX.GO ou VAR.GO municipal de Goiás; XXX.UF (capital) de outro estado; GO estadual; UF de outro estado; BR; INT."""
    a = str(codigo or "").split("-")[0].upper()
    if not a:
        return None
    if a == "BR":
        return "nacional"
    if a == "INT":
        return "internacional"
    if "." in a:
        return "municipal_go" if a.endswith(".GO") else "capital_outro_estado"
    if a == "GO":
        return "estadual_go"
    return "estadual_outro_estado" if len(a) == 2 else None

DATA_NO_ENDERECO = re.compile(r"/(20[12]\d)[/-](0[1-9]|1[0-2])(?:[/-](0[1-9]|[12]\d|3[01]))?(?=[/-]|$)")


def data_no_endereco(url: str | None) -> str | None:
    """17/12/2026 (aprendizado do Chrome, 14/12): a data que o próprio endereço traz (/2026/03/, /2026-10-14/) é a data do
    documento, para dar o ano ao prazo sem ano ("26 de março" da notícia de /2026/03/ é março de 2026, já encerrado). Só o
    ano com o mês: o ano sozinho no caminho pode ser o do ciclo do edital, não o da publicação."""
    m = DATA_NO_ENDERECO.search(str(url or "").split("?")[0])
    if not m:
        return None
    return f"{m.group(1)}-{m.group(2)}-{m.group(3) or '01'}"


def _data_iso_valida(v: Any) -> str | None:
    """A data AAAA-MM-DD do texto, se for uma data de verdade; senão None."""
    try:
        return date.fromisoformat(str(v)[:10]).isoformat() if v else None
    except ValueError:
        return None


def publicacoes(con: sqlite3.Connection) -> dict[str, str]:
    """A data de publicação mais recente dos achados de cada livro (a data do documento, quando a fonte a informa). 17/12/2026:
    sem ela, a data que o endereço do achado traz (`data_no_endereco`), a mais recente até hoje."""
    try:
        pub = dict(con.execute("SELECT livro_id, MAX(publicado_em) FROM achado WHERE livro_id IS NOT NULL AND publicado_em IS NOT NULL "
                               "AND publicado_em <> '' GROUP BY livro_id").fetchall())
        hoje_iso, da_fonte = date.today().isoformat(), set(pub)
        sem_data = "WHERE livro_id IS NOT NULL AND (publicado_em IS NULL OR publicado_em = '')"
        try:   # 20/12/2026: a data de publicação que o canivete leu na própria página (htmldate), guardada no achado
            linhas = con.execute("SELECT livro_id, link_oficial, link_divulgacao, json_extract(dados, '$.canivete.publicacao') "
                                 f"FROM achado {sem_data}").fetchall()
        except sqlite3.Error:
            linhas = [(*r, None) for r in con.execute(f"SELECT livro_id, link_oficial, link_divulgacao FROM achado {sem_data}")]
        for lid, oficial, divulgacao, lida in linhas:
            if lid in da_fonte:            # a data informada pela fonte vale mais que a da página e a do endereço
                continue
            # 20/12/2026 (fila inteira no Chrome: o prazo sem ano tratado como aberto foi o ruído mais repetido nas 17 listas):
            # a data lida na página vale antes da data do endereço
            datas = [d for d in (_data_iso_valida(lida),) if d and d <= hoje_iso] or \
                [d for d in (data_no_endereco(u) for u in (oficial, divulgacao)) if d and d <= hoje_iso]
            if datas and max(datas) > pub.get(lid, ""):
                pub[lid] = max(datas)
        return pub
    except sqlite3.Error:
        return {}


def da_titular(con: sqlite3.Connection, livro: str | None = None) -> set[str]:
    """Os livros que a titular arquivou no painel (27/10 e 05/11/2026): só outra ordem dela os traz de volta. 25/12/2026: as regras procuravam quem
    autorizou («titular»), que o banco só aceita como «regencia», e 103 dos 152 abertos do Farol voltariam a ele na passagem seguinte ao clique.
    A ordem é reconhecida pelo motivo que o comando grava. Vale a última DELA, em qualquer etapa: o clique é escrito fora do ciclo, e o que a
    passagem em andamento ainda gravar vem depois dele. E segue a oportunidade: o livro a que o dela foi reunido fica arquivado também. Com
    `livro`, só a ordem dada a ele mesmo (barato, para quem pergunta um a um)."""
    try:
        ordens = con.execute(f"SELECT livro_id, para FROM passagem WHERE {'livro_id = ? AND' if livro else ''} motivo LIKE 'pela titular%' "
                             "ORDER BY em, id", (livro,) if livro else ()).fetchall()
        if ordens and not livro:
            uniao = dict(con.execute("SELECT livro_unido, livro_que_fica FROM uniao ORDER BY em, rowid").fetchall())
            vivos = {r[0] for r in con.execute("SELECT id FROM livro WHERE situacao NOT IN ('excluido', 'unido')")}
            ordens = [(x, para) for lid, para in ordens for x in (lid, quem_ficou(lid, uniao, vivos))]
    except sqlite3.Error:                                  # o banco sem as tabelas (os ensaios)
        return set()
    return {lid for lid, para in dict(ordens).items() if para == "arquivo"}


def validos_pelo_chrome(con: sqlite3.Connection) -> set[str]:
    """Os livros cujo ÚLTIMO veredito do Claude no Chrome os deu por válidos e que a titular não arquivou, antes ou depois dele."""
    try:
        return {lid for lid, dec in con.execute(
            "SELECT livro_id, lower(trim(decisao)) FROM veredito WHERE id IN "
            "(SELECT MAX(id) FROM veredito WHERE origem LIKE '%chrome%' GROUP BY livro_id)") if dec == "valido"} - da_titular(con)
    except sqlite3.Error:
        return set()


def _mesmo_fim(a: dict, b: dict) -> bool:
    """31/12/2026: «de 01/12/2026 a 05/02/2027» e «até 05/02/2027» não se contradizem: uma diz também o começo, que sumia com a contestação dela."""
    if a.get("item") != "Prazo de inscrição":
        return False
    x, y = (N.datas(str(c.get("valor") or ""), so_com_ano=True) for c in (a, b))
    return bool(x and y) and max(x) == max(y)


def auditar(con: sqlite3.Connection, hoje: date, somente: set[str] | None = None) -> Iterator[Resultado]:
    con.row_factory = sqlite3.Row
    livros = [dict(r) for r in con.execute("SELECT * FROM livro ORDER BY id") if somente is None or r["id"] in somente]
    try:   # 17/11/2026 (C-16, C-24): o código de ouro e o tipo do livro
        ouro = {r[0]: (r[1], r[2]) for r in con.execute("SELECT livro_id, codigo_ouro, tipo_livro FROM livro_dados")}
    except sqlite3.Error:
        ouro = {}
    todas: dict[str, list[dict]] = {}
    tipos_doc = dict(con.execute("SELECT id, tipo FROM documento").fetchall())   # o tipo do documento de cada certidão (o edital)
    publicado = publicacoes(con)                     # 14/12/2026 (P1): a data do documento, para o ano da data sem ano
    provas = _provas_da_fila(con)
    validos, vereditos, lidos, dela = validos_pelo_chrome(con), resgate.ultimos(con), resgate.reais(con), da_titular(con)
    reabrir = a_reabrir(con)
    for c in con.execute("SELECT * FROM certidao WHERE situacao IN ('comprovado','dispensado') OR (situacao = 'contestado' "
                         "AND item IN ('Prazo de inscrição', 'Resultado', 'Valor', 'Prazo de recurso')) ORDER BY id"):
        c = dict(c)
        if c["situacao"] == "contestado":
            if c["id"] not in reabrir.get(c["livro_id"], ()):
                continue
            c["situacao"] = "comprovado"
        todas.setdefault(c["livro_id"], []).append(c)
    for lv in livros:
        motivos: list[str] = []
        contestadas: list[str] = []
        validas: dict[str, dict] = {}
        validadas = {c["item"]: c for c in todas.get(lv["id"], []) if c.get("fase") in I.FASES_VALIDADAS}
        boas = []
        for c in todas.get(lv["id"], []):
            if c["situacao"] == "comprovado":
                m = recusa(c)
                v = validadas.get(c["item"])
                if not m and v is not None and c.get("fase") not in I.FASES_VALIDADAS and _norm(str(v.get("valor"))) != _norm(str(c.get("valor"))) \
                        and not _mesmo_fim(c, v):
                    m = "conflita com a certidão validada"                 # a automática nunca supera a validada
                if m:
                    contestadas.append(f"{c['item']}: {m} ({(c['valor'] or '')[:50]})")
                    c["_contestar"] = m
                    continue
            boas.append(c)
        I.do_edital(boas, tipos_doc)
        validas = I.melhor(boas)
        # 24/12/2026 (R31): o que o Claude ou a titular leu no edital resolve a contradição das herdadas; 45 livros do Farol pediam a
        # validação manual da titular com a resposta já lida
        conflitos = sorted({c["item"] for c in boas if c["item"] in I.CRITICOS and c.get("fase") in I.FASES_VALIDADAS
                            and validas[c["item"]].get("fase") not in LEU_O_EDITAL
                            and _norm(str(c.get("valor"))) != _norm(str(validas[c["item"]].get("valor")))})
        abr, municipio = territorio(lv, validas)
        if abr == "indeterminado" and (autora := _municipio_que_publica(_primeiro(validas, "Esfera"), (c for c in boas if c["item"] == "Território"))):
            abr, municipio = "municipal_fora_go", autora[0]
        cod_ouro, tipo_livro = ouro.get(lv["id"], (None, None))
        provado = None                           # 24/12/2026 (R52): a cidade do interior de outro estado provada no próprio edital
        if lv["id"] in provas and not cod_ouro:
            provado = _municipio_provado({"titulo": lv["titulo"], "orgao": lv["orgao"], "abrangencia": abr}, provas[lv["id"]])
        if provado:
            abr, municipio = "municipal_fora_go", (R.cidade_do_titulo_provada(lv["titulo"], provas[lv["id"]]["texto"]) or (municipio,))[0]
        if tipo_livro == "mecanismo":            # C-24 (R60): o valor depende do projeto ou do bem — não é conflito do mecanismo
            conflitos = [c for c in conflitos if c != "Valor"]
        if cod_ouro:
            conflitos = []                       # C-16: o livro validado de novo no edital (ouro) substitui as certidões herdadas
            if abr == "indeterminado":
                abr = abrangencia_do_codigo(cod_ouro) or abr   # C-16: a abrangência verificada no edital
        motivo_portao = portao.motivo({"titulo": lv["titulo"], "orgao": lv["orgao"], "uf": lv["uf"],
                                       "url": lv["link_oficial"] or lv.get("link_divulgacao")}, hoje.isoformat())
        sem_titulo = not lv["titulo"] or lv["titulo"] == lv["id"]
        certa = esfera(_primeiro(validas, "Esfera")) or esfera((esfera_pelo_orgao(lv["orgao"] or "") or (None,))[0])
        # 25/12/2026 (R27, «as privadas ficam»): a validação expulsava também a empresa. Só com a esfera certificada, e quem se diz prefeitura,
        # município ou fundação cultural de uma cidade é público
        privada = certa == "privada" and not any(rx.search(f"{lv['titulo'] or ''} {lv['orgao'] or ''}") for rx in (MUNICIPAL, ORGAO_MUNICIPAL))
        # 25/12/2026 (R31, R39, R44): o portão conhece a oportunidade pelo título e pelo endereço; quem leu o edital sabe mais do que ele
        # do edital, menos do lugar: a prefeitura do interior de outro estado sai mesmo lida, e mesmo do Farol (R30, R52); do catálogo, nunca
        catalogo = resgate.do_catalogo(lv["id"])
        guardado = catalogo or (lv["id"] in lidos and motivo_portao != portao.DE_OUTRO_ESTADO)
        if lv["situacao"] == "excluido":
            validacao = "expurgado"
            motivos.append(f"já excluído na migração: {lv['justificativa_exclusao']}")
        elif str(lv["id"]).startswith("captacao-"):
            # 31/12/2026 (R44): o catálogo da titular nunca sai do sistema. Em 05/11 esta régua excluiu 12 dele por «página
            # institucional do governo», minutos depois de a R44 os trazer de volta; a titular mandou devolvê-los
            validacao = "revisar" if sem_titulo or conflitos else "aprovado"
            if motivo_portao and motivo_portao != "sem título":
                motivos.append(f"catálogo da titular (R44), mantido: {motivo_portao}")
        elif motivo_portao and motivo_portao != "sem título" and not HISTORICO.search(motivo_portao) and not guardado:
            validacao = "expurgado"
            motivos.append(f"não é oportunidade da missão: {motivo_portao}")
        elif abr == "municipal_fora_go" and not privada and not catalogo:
            validacao = "expurgado"
            motivos.append(provado or "município de outro estado, fora das capitais")
        else:
            validacao = "aprovado"
            if sem_titulo:
                motivos.append("sem título real (o título é o identificador)")
            if abr == "indeterminado":
                motivos.append("território indeterminado (sem cidade verificada não se elimina)")
            if conflitos:
                motivos.append(f"certidões validadas que se contradizem em: {', '.join(conflitos)} (herdadas do Eldorado0)")
            if any(not m.startswith("edição anterior") for m in motivos):
                validacao = "revisar"
        historico = bool(motivo_portao and HISTORICO.search(motivo_portao)) and validacao != "expurgado"
        if historico:
            motivos.append(f"edição anterior, mantida como histórico do programa ({motivo_portao})")
        elif motivo_portao and guardado and validacao != "expurgado":
            motivos.append(f"o portão o barraria ({motivo_portao}); vale a leitura do edital, ou o catálogo")
        ref = referencia_do_prazo(validas.get("Prazo de inscrição"), publicado.get(lv["id"]), hoje)
        situacao_prazo, inicio, fim = ler_prazo(_primeiro(validas, "Prazo de inscrição") or "", historico, ref, hoje)   # R46: a leitura única
        if fim and not inicio:                   # 31/12/2026: o começo está noutra certidão do MESMO fim («de 01/12 a 05/02», e vale a que só diz «até 05/02»)
            outras = (ler_prazo(str(c["valor"]), False, referencia_do_prazo(c, publicado.get(lv["id"]), hoje), hoje) for c in boas
                      if c["item"] == "Prazo de inscrição" and c["situacao"] == "comprovado")
            inicio = min((x[1] for x in outras if x[2] == fim and x[1]), default=None)
        res = N.datas(_primeiro(validas, "Resultado") or "", referencia_do_prazo(validas.get("Resultado"), publicado.get(lv["id"]), hoje) or ref)
        # 24/12/2026 (R31): o resultado não sai antes de a inscrição acabar: a data automática anterior ao fim é do ato vizinho do Diário ou de
        # outra edição (24 dos 51 livros da fila do Chrome com as duas datas). Contestada, o item volta à lista do que falta e vale a próxima
        # certidão. A data sem ano só não vai para a ficha; a leitura do Claude no Chrome vale sempre (há edital por rodadas)
        while res and fim and max(res) < fim and validas["Resultado"].get("fase") not in I.FASES_VALIDADAS:
            c = validas.pop("Resultado")
            if not N.datas(c["valor"], so_com_ano=True):
                validas["Resultado"], res = c, []
                break
            c["_contestar"] = RESULTADO_DE_OUTRO_ATO
            contestadas.append(f"Resultado: {RESULTADO_DE_OUTRO_ATO} ({c['valor'][:50]})")
            validas |= I.melhor([x for x in boas if x["item"] == "Resultado" and not x.get("_contestar")])
            res = N.datas(_primeiro(validas, "Resultado") or "", referencia_do_prazo(validas.get("Resultado"), publicado.get(lv["id"]), hoje) or ref)
        vals = N.valores(_primeiro(validas, "Valor") or "")
        rec = re.search(r"(\d+)\s*(?:\([a-zç ]+\))?\s*dias", _primeiro(validas, "Prazo de recurso") or "")
        link = lv["link_oficial"]
        antes = con.execute("SELECT origem FROM livro_dados WHERE livro_id = ?", (lv["id"],)).fetchone()
        org_cert = _primeiro(validas, "Órgão / financiador") or lv["orgao"]
        cls_origem, motivo_origem = origem.classificar(link, org_cert, municipio, confirmado_antes=bool(antes and antes[0] == origem.CONFIRMADO))
        dados = {"livro_id": lv["id"], "abrangencia": abr, "municipio": municipio, "uf": lv["uf"],
                 "esfera": certa,
                 "inscricao_inicio": inicio.isoformat() if inicio else None, "inscricao_fim": fim.isoformat() if fim else None,
                 "resultado_em": max(res).isoformat() if res else None, "recurso_dias": int(rec.group(1)) if rec else None,
                 "valor_min": min(vals) if vals else None, "valor_max": max(vals) if vals else None,
                 "modalidade": (_primeiro(validas, "Modalidade") or "")[:120] or None,
                 "area": (_primeiro(validas, "Área de atuação") or lv["tema"] or "")[:120] or None,
                 "situacao_prazo": situacao_prazo,
                 "link_oficial_tipo": "ausente" if not link else ("republicador" if origem.eh_republicador(link) else "fonte"),   # indício, não decide
                 "origem": cls_origem, "origem_motivo": motivo_origem[:300], "escada": escada_do_livro(con, lv["id"]),
                 "validacao": validacao, "motivos": json.dumps(motivos + [f"certidão contestada — {x}" for x in contestadas], ensure_ascii=False),
                 "validado_em": agora()}
        # 06/11/2026 (rastreio dos indicadores): o livro ARQUIVADO POR DECISÃO (o veredito do Claude no Chrome, a titular) tem
        # o prazo encerrado — a auditoria o reabria pela data antiga, e 21 livros arquivados contavam como abertos na Sala
        _dec = lv["id"] in dela or con.execute(
            "SELECT 1 FROM passaporte p WHERE p.livro_id = ? AND p.fase = 'arquivo' AND EXISTS (SELECT 1 FROM passagem x "
            "WHERE x.livro_id = p.livro_id AND x.para = 'arquivo' AND (x.motivo LIKE '%análise externa%' OR x.motivo LIKE '%Chrome%') "
            "AND x.em = (SELECT MAX(y.em) FROM passagem y WHERE y.livro_id = p.livro_id AND y.para = 'arquivo'))", (lv["id"],)).fetchone()
        # 24/12/2026 (parecer dos motores): o último veredito do Chrome que dá o livro por VÁLIDO não é decisão de encerrar — a
        # SEDS 001/2026 e o COMPOR do MP-GO, contínuos, ficavam «encerrada» para sempre por terem passado pelo arquivo antes
        # 25/12/2026: a decisão dada quando o livro já estava no arquivo também vale (ela não gera passagem)
        if (_dec or resgate.encerrou_no_arquivo(con, lv["id"], vereditos.get(lv["id"]))) and lv["id"] not in validos:
            dados["situacao_prazo"] = "encerrada"
            motivos.append("arquivado por decisão (o veredito externo ou a titular): o prazo fica encerrado")
        resolvidas = {k: v for k, v in validas.items() if I.resolvido(v)}
        nivel, encerrada = I.nivel(resolvidas, cls_origem == origem.CONFIRMADO), dados["situacao_prazo"] == "encerrada"
        # 25/12/2026 (R10): a estrela da oportunidade que encerrou vira o selo do livro, como em `selos.calcular`. Aqui ela só se apagava, e o
        # livro que saía do Farol por outro caminho ficava sem estrela e sem selo: 490 foram excluídos por «sem dados», com o prazo certificado
        selo = lv.get("selo_livro") or "sem"
        r = Resultado(lv["id"], lv["titulo"], validacao, abr, motivos, contestadas, lv["estrela"], "sem" if encerrada else nivel, dados, selo,
                      max((selo, nivel), key=RANK.get) if encerrada and lv["situacao"] not in ("excluido", "unido") else selo)
        r.dados["_contestar"] = [identidade_da_certidao(con, c["id"]) for c in todas.get(lv["id"], []) if c.get("_contestar")]
        r.dados["_reabrir"] = [identidade_da_certidao(con, cid) for cid in sorted(reabrir.get(lv["id"], ()))]
        r.dados["_ja_excluido"] = lv["situacao"] in ("excluido", "unido")   # 25/12/2026: o reunido a outro continua reunido
        yield r


def aplicar(resultados: list[Resultado], diario: Diario) -> None:
    for r in resultados:
        contestar = r.dados.pop("_contestar")
        ja_excluido = r.dados.pop("_ja_excluido")
        # 24/12/2026 (R62): a contestação e a reabertura vão com o livro e a prova, não só com o número da linha
        for certidao in r.dados.pop("_reabrir", ()):                # a que a régua errada contestou (`a_reabrir`)
            diario.emitir("certidao.contestada", "auditoria", {**certidao, "situacao": "comprovado"})
        for certidao in contestar:
            diario.emitir("certidao.contestada", "auditoria", {**certidao, "situacao": "contestado"})
        # a mesma hora na validação e nas mudanças que ela causa: senão o livro parece alterado depois de validado e é
        # auditado de novo a cada ciclo (o defeito intermitente de 23/10/2026)
        t = r.dados.get("validado_em") or agora()
        r.dados["validado_em"] = t
        if (r.estrela_depois, r.selo_depois) != (r.estrela_antes, r.selo_antes):
            diario.emitir("selo.calculado", "auditoria", {"id": r.livro, "estrela": r.estrela_depois, "selo_livro": r.selo_depois, "atualizado_em": t})
        if r.validacao == "expurgado" and not ja_excluido:
            justificativa = f"validação de 22/10/2026: {'; '.join(r.motivos)}"
            diario.emitir("livro.excluido_logicamente", "auditoria", {"id": r.livro, "justificativa_exclusao": justificativa, "atualizado_em": t})
        diario.emitir("livro.decupado", "auditoria", r.dados)
        diario.emitir("relatorio.etapa", "auditoria", {"livro_id": r.livro, "fase": "validacao", "analise": "interna", "em": agora(),
                                                       "gerou": f"{r.validacao}; território {r.abrangencia}; estrela {r.estrela_antes} → {r.estrela_depois}; "
                                                                f"{len(contestar)} certidão(ões) contestada(s)",
                                                       "aprendeu": None, "faltou": "; ".join(r.motivos) or None})


LINHA = ("recepcao", "certificacao", "preparacao", "validacao", "analise externa", "farol")   # 06/11/2026: com a recepção
PRAZO_ENCERROU = "o prazo encerrou: a oportunidade foi arquivada"
A_TITULAR_ARQUIVOU = "a titular arquivou esta oportunidade: só ela a traz de volta"
O_CLAUDE_DECIDIU = "o Claude leu o edital oficial e decidiu: a mesma página, lida de novo por um motor, não traz o livro de volta"


def fichas_do_prazo(con: sqlite3.Connection, frescos: list[Resultado] | None = None) -> dict[str, tuple[str | None, str | None]]:
    """14/12/2026 (R46, parecer P1 — uma régua só): a situação e o fim do prazo de cada livro como a validação os leu
    (`ler_prazo`): a ficha gravada, e por cima o resultado desta mesma passagem (ainda não gravado). O arquivamento e a
    devolução decidem pelo MESMO dado — antes um lia o texto da certidão e o outro a ficha, e 1.593 livros deram 42.004
    voltas entre o arquivo e o Farol em dezembro."""
    fichas = {lid: (sit, fim) for lid, sit, fim in con.execute("SELECT livro_id, situacao_prazo, inscricao_fim FROM livro_dados")}
    for r in frescos or []:
        fichas[r.livro] = (r.dados.get("situacao_prazo"), r.dados.get("inscricao_fim"))
    return fichas


def encerrado_pela_ficha(ficha: tuple[str | None, str | None] | None, hoje_iso: str) -> bool | None:
    """Pela ficha: encerrado (a situação encerrada ou o fim já passou); aberto/sem prazo → False; sem a ficha do prazo
    (o livro ainda não validado, ou a ficha sem a situação do prazo) → None."""
    if ficha is None or ficha[0] is None:
        return None
    sit, fim = ficha
    return sit == "encerrada" or bool(fim and fim < hoje_iso)


def arquivar_encerrados(con: sqlite3.Connection, diario: Diario, hoje: date, frescos: list[Resultado] | None = None) -> int:
    """A validação pelo tempo: o livro na linha cuja oportunidade encerrou vai ao arquivo, com o relatório da etapa; a
    estrela vira o selo do livro (estrela de ouro → livro de ouro) e a estrela volta a "sem", aguardando a próxima.
    14/12/2026 (R46): decide pela ficha do prazo (`fichas_do_prazo`), a mesma da devolução; só o livro sem ficha é lido
    pela certidão, com a mesma leitura (`prazo` → `ler_prazo`)."""
    from .passaporte import Passaporte
    con.row_factory = sqlite3.Row
    certs: dict[str, list[dict]] = {}
    for c in con.execute("SELECT * FROM certidao WHERE situacao IN ('comprovado','dispensado')"):
        certs.setdefault(c["livro_id"], []).append(dict(c))
    passaporte, n = Passaporte(con, diario, maximo=10), 0
    hoje_iso = hoje.isoformat()
    for lid in [r[0] for r in con.execute("SELECT livro_id FROM livro_dados WHERE situacao_prazo = 'aberta' AND inscricao_fim < ?", (hoje_iso,))]:
        diario.emitir("livro.prazo", "auditoria", {"livro_id": lid, "situacao_prazo": "encerrada"})   # o prazo pela passagem do tempo
    fim = dict(con.execute("SELECT livro_id, inscricao_fim FROM livro_dados").fetchall())
    fichas, dela = fichas_do_prazo(con, frescos), da_titular(con)
    do_dia = {r.livro: r.selo_depois for r in frescos or []}     # 25/12/2026 (R46): o selo que a validação desta passagem acabou de calcular
    publicado = publicacoes(con)
    # 24/12/2026 (R11, R39): o livro descartado pelo Claude no Chrome (ou reunido a outro) fica na etapa em que estava; levado ao arquivo
    # quando o prazo passava, ele voltava à vida (133 livros), e o motor que o trouxe parecia bom ao Comandante
    for lv in con.execute(f"SELECT l.*, p.fase FROM livro l JOIN passaporte p ON p.livro_id = l.id WHERE p.fase IN ({','.join('?' * len(LINHA))}) "
                          "AND l.situacao NOT IN ('excluido', 'unido')", LINHA):
        validas = {k: v for k, v in I.melhor(certs.get(lv["id"], [])).items() if I.resolvido(v)}
        encerrado = encerrado_pela_ficha(fichas.get(lv["id"]), hoje_iso)
        if encerrado is None:              # o livro ainda sem ficha: a mesma leitura da validação, pela certidão
            encerrado = prazo(validas, {**dict(lv), "publicado_em": publicado.get(lv["id"])}, hoje) == "encerrada"
        if not encerrado:
            continue
        selo = do_dia.get(lv["id"]) or max((lv["selo_livro"] or "sem", lv["estrela"] or "sem"), key=RANK.get)
        if lv["fase"] == "recepcao":   # da recepção só se passa à certificação (o caminho autorizado)
            passaporte.mover(lv["id"], "certificacao", "o prazo encerrou: a caminho do arquivo (caminho autorizado)", {"gerou": "a caminho do arquivo"})
        ok, _ = passaporte.mover(lv["id"], "arquivo", A_TITULAR_ARQUIVOU if lv["id"] in dela else PRAZO_ENCERROU,
                                 {"gerou": f"oportunidade arquivada; a estrela {lv['estrela']} virou o selo do livro ({selo}); aguarda nova oportunidade",
                                  "faltou": ", ".join(I.faltando(validas)) or None})
        if ok:
            # 10/11/2026 (parecer, passo 3): o prazo vai à ficha só se ela já existe; o livro recém-criado ainda não tem a
            # ficha (livro_dados nasce no livro.decupado, logo depois, que já registra o prazo encerrado) — antes o evento
            # era recusado e virava alarme (3 livros em 09/11)
            if lv["id"] in fim:
                diario.emitir("livro.prazo", "auditoria", {"livro_id": lv["id"], "situacao_prazo": "encerrada"})
            diario.emitir("selo.calculado", "auditoria", {"id": lv["id"], "estrela": "sem", "selo_livro": selo, "informacoes_validadas": len(validas),
                                                          "atualizado_em": agora()})
            n += 1
    return n


def devolver_ao_descarte(con: sqlite3.Connection, diario: Diario) -> int:
    """24/12/2026 (R11, R39): o livro que o Claude no Chrome descartou, ou que a titular mandou retirar, e que o arquivamento pelo prazo
    trouxe de volta à vida, volta a ser o que a decisão disse. O catálogo (R44) e o que teve outra decisão depois não mudam. 25/12/2026: por
    qualquer dos três arquivamentos automáticos (o pedido novo do livro já arquivado e a saída do Farol sem o prazo traziam mais quatro)."""
    from .passaporte import SITUACAO
    n = 0
    for (lid,) in con.execute(
            "SELECT l.id FROM livro l JOIN passaporte p ON p.livro_id = l.id WHERE p.fase = 'arquivo' AND l.situacao = ? "
            "AND l.justificativa_exclusao IS NOT NULL AND l.id NOT LIKE 'captacao-%' "
            "AND ((SELECT lower(trim(v.decisao)) FROM veredito v WHERE v.livro_id = l.id ORDER BY v.id DESC LIMIT 1) = 'descartar' "
            "OR l.justificativa_exclusao LIKE '%autorização da titular%') "
            "AND (SELECT x.motivo IN (?, ?) OR x.motivo LIKE 'oportunidade arquivada:%' FROM passagem x WHERE x.livro_id = l.id AND x.para = 'arquivo' "
            "ORDER BY x.em DESC LIMIT 1)", (SITUACAO["arquivo"], PRAZO_ENCERROU, SEM_PRAZO_ABERTO)).fetchall():
        diario.emitir("livro.situacao", "auditoria", {"id": lid, "situacao": "excluido", "atualizado_em": agora()})
        n += 1
    return n


def farol_so_com_prazo_aberto(con: sqlite3.Connection, diario: Diario, frescos: list[Resultado] | None = None) -> int:
    """06/11/2026 (rastreio dos indicadores): o Farol é para as oportunidades abertas — o livro no Farol sem o prazo aberto
    («sem prazo» ou encerrado) vai ao arquivo (12 do catálogo, sem prazo e sem estrela, estavam no Farol: a validação tratou
    «sem prazo» como «aberto»). O catálogo segue no banco (R44), no arquivo, à espera da edição."""
    from .passaporte import Passaporte
    passaporte, n = Passaporte(con, diario, maximo=10), 0
    hoje_iso = date.today().isoformat()
    lidos_agora = {r.livro: (r.dados.get("situacao_prazo"), r.dados.get("inscricao_fim")) for r in frescos or []}
    for lid, sit, fim in con.execute("SELECT p.livro_id, d.situacao_prazo, d.inscricao_fim FROM passaporte p JOIN livro l ON l.id = p.livro_id "
                                     "LEFT JOIN livro_dados d ON d.livro_id = p.livro_id "
                                     "WHERE p.fase = 'farol' AND l.situacao NOT IN ('excluido', 'unido') "
                                     "AND NOT (" + PRAZO_ABERTO + ")").fetchall():   # C-02: a mesma régua da devolução
        ficha = lidos_agora.get(lid, (sit, fim))
        if lid in lidos_agora and not encerrado_pela_ficha(ficha, hoje_iso) and ficha[0] == "aberta":
            continue                       # R46: a leitura desta passagem acabou de ver o prazo aberto (a ficha ainda é a velha)
        ok, _ = passaporte.mover(lid, "arquivo", SEM_PRAZO_ABERTO,
                                 {"gerou": "o livro sem prazo aberto saiu do Farol para o arquivo (à espera da edição)"})
        n += int(bool(ok))
        if ok and not encerrado_pela_ficha(ficha, hoje_iso) and not lid.startswith("captacao-"):
            _ao_chrome_sem_prazo(passaporte, lid)   # 20/12/2026 (R65, R44): o catálogo sem edital aberto espera a edição no arquivo
    n += farol_sem_prazo_ao_chrome(con, diario, hoje_iso)
    return n


SEM_PRAZO_ABERTO = "sem o prazo aberto: o Farol é para as oportunidades abertas"
AO_CHROME_SEM_PRAZO = ("saiu do Farol sem o prazo confirmado (a data ou o ano não estão no documento lido): confirmar o prazo "
                       "de inscrição no edital oficial (R37)")


def _ao_chrome_sem_prazo(passaporte, lid: str) -> bool:
    ok, _ = passaporte.mover(lid, "analise externa", AO_CHROME_SEM_PRAZO,
                             {"gerou": "ao Claude no Chrome: o arquivo é só para as encerradas", "faltou": "Prazo de inscrição"})
    return bool(ok)


def farol_sem_prazo_ao_chrome(con: sqlite3.Connection, diario: Diario, hoje_iso: str | None = None) -> int:
    """14/12/2026 (R37; o arquivo é só para as encerradas): o livro que saiu do Farol para o arquivo por ficar SEM prazo (não
    encerrado) não espera a edição seguinte no arquivo — vai ao Claude no Chrome confirmar o prazo no edital oficial. Com o
    ano do prazo pela data do documento (P1, R46), 28 livros do Farol perderam o prazo de 14/12 (o «15 de dezembro» sem o
    ano e sem a data do documento) e iam ficar no arquivo, alguns com o edital aberto (Amabio 002/2026 até 18/12/2026).
    Só os que a última passagem trouxe do Farol por esse motivo; o encerrado fica no arquivo."""
    from .passaporte import Passaporte
    hoje_iso = hoje_iso or date.today().isoformat()
    passaporte, n = Passaporte(con, diario, maximo=10), 0
    try:
        linhas = con.execute(
            "SELECT p.livro_id, d.situacao_prazo, d.inscricao_fim FROM passaporte p JOIN livro l ON l.id = p.livro_id "
            "LEFT JOIN livro_dados d ON d.livro_id = p.livro_id "
            "JOIN passagem g ON g.livro_id = p.livro_id AND g.id = (SELECT MAX(id) FROM passagem q WHERE q.livro_id = p.livro_id) "
            "WHERE p.fase = 'arquivo' AND l.situacao NOT IN ('excluido', 'unido') AND g.de = 'farol' AND g.motivo = ?",
            (SEM_PRAZO_ABERTO,)).fetchall()
    except sqlite3.Error:
        return 0
    for lid, sit, fim in linhas:
        if encerrado_pela_ficha((sit, fim), hoje_iso) or lid.startswith("captacao-"):   # 20/12/2026 (R65, R44): o catálogo fica
            continue
        n += int(_ao_chrome_sem_prazo(passaporte, lid))
    return n


def _aprender_escopo(con: sqlite3.Connection, diario: Diario, fora: dict[str, str], res: list) -> None:
    """O aprendizado do expurgo geográfico: quantos livros de cada motor saíram (municípios de outros estados), para o
    Comandante e para a correção do motor — uma lição por passagem com expurgo."""
    expurgados = {r.livro for r in res if r.validacao == "expurgado" and r.livro in fora}
    if not expurgados:
        return
    from collections import Counter
    marcas = ",".join("?" * len(expurgados))
    origem: dict[str, str] = {}
    for lid, mot in con.execute(f"SELECT livro_id, motor FROM achado WHERE livro_id IN ({marcas}) ORDER BY encontrado_em", sorted(expurgados)):
        origem.setdefault(lid, mot)
    por_motor = Counter(origem.values())
    from ..cerebro.aprendizado import Aprendizado
    Aprendizado(diario).registrar("comandante", f"Expurgo geográfico (titular, 10/11/2026): {len(expurgados)} livro(s) de municípios do interior de "
                                  f"outros estados saíram — por motor: " + ", ".join(f"{m} {n}" for m, n in por_motor.most_common(12)),
                                  "a regra barra também na entrada; o motor que mais trouxe deve limitar a leitura do mapa do site a Goiás, "
                                  "às capitais e às oportunidades estaduais, nacionais e internacionais")


def escada_do_livro(con: sqlite3.Connection, lid: str) -> str:
    """A escada no livro (titular, 24/10/2026): o motor e o degrau de acesso que obtiveram a oportunidade (o achado mais
    recente que os registra); os livros de antes do registro dizem isso, e os migrados do Eldorado0 também."""
    achados = list(con.execute("SELECT motor, dados FROM achado WHERE livro_id = ? ORDER BY encontrado_em DESC", (lid,)))
    for motor, dados in achados:
        e = (json.loads(dados or "{}") or {}).get("escada")
        if isinstance(e, dict) and e.get("degrau"):
            return f"{e.get('motor') or motor} · degrau {e['degrau']}"
    if achados:
        return f"{achados[0][0]} · degrau não registrado (achado anterior a 24/10/2026)"
    return "livro migrado do Eldorado0 · sem registro da escada"


from .regua import PRAZO_ABERTO  # noqa: E402 — C-02: a régua única do prazo aberto


def devolver_abertas_do_arquivo(con: sqlite3.Connection, diario: Diario, frescos: list[Resultado] | None = None) -> int:
    """Regra da titular (24/10/2026): o arquivo é só para as oportunidades encerradas. O livro no arquivo com o prazo
    aberto volta à linha do Cartório, pela recepção (a passagem permitida do arquivo), a cada passagem.
    14/12/2026 (R46): a validação desta passagem (`frescos`) vale por cima da ficha gravada — o livro que ela acabou de ler
    como encerrado não volta (antes voltava pela ficha velha e era arquivado de novo na passagem seguinte)."""
    from .passaporte import Passaporte
    passaporte, n = Passaporte(con, diario, maximo=10), 0
    hoje_iso = date.today().isoformat()
    lidos_agora = {r.livro: (r.dados.get("situacao_prazo"), r.dados.get("inscricao_fim")) for r in frescos or []}
    try:
        fora = {r[0] for r in con.execute("SELECT id FROM livro WHERE situacao IN ('excluido', 'unido')")}
    except sqlite3.Error:
        fora = set()
    fora |= set(getattr(diario, "__dict__", {}).get("unioes_da_passagem", {}))     # 25/12/2026: o reunido nesta passagem o banco ainda não mostra
    fora |= da_titular(con)
    # 05/11/2026 (titular: "essas 46 não deveriam estar para confirmar; já corrigi este erro pelo menos 4 vezes"): só volta
    # o livro arquivado AUTOMATICAMENTE (o prazo encerrou) cujo prazo reabriu com data vigente. O arquivado por DECISÃO (o
    # veredito do Claude no Chrome, a titular) fica no arquivo — antes, todo livro com «situacao_prazo = aberta» voltava,
    # inclusive o «encerrada» e o «arquivar» do Chrome e os sem data, e a esteira enchia de livros já verificados
    for (lid,) in con.execute(
            "SELECT p.livro_id FROM passaporte p JOIN livro_dados d ON d.livro_id = p.livro_id "
            "WHERE p.fase = 'arquivo' AND d.inscricao_fim IS NOT NULL AND " + PRAZO_ABERTO + " "
            "AND COALESCE((SELECT x.motivo FROM passagem x WHERE x.livro_id = p.livro_id AND x.para = 'arquivo' "
            "ORDER BY x.em DESC LIMIT 1), '') NOT LIKE '%análise externa%' "
            "AND COALESCE((SELECT x.motivo FROM passagem x WHERE x.livro_id = p.livro_id AND x.para = 'arquivo' "
            "ORDER BY x.em DESC LIMIT 1), '') NOT LIKE '%Chrome%'").fetchall():
        if lid in fora:
            continue                       # 24/12/2026: o descartado e o reunido a outro não voltam pelo prazo; nem o que a titular arquivou
        agora_lido = lidos_agora.get(lid)
        if agora_lido is not None and (agora_lido[0] != "aberta" or not agora_lido[1] or agora_lido[1] < hoje_iso):
            continue                       # R46: a leitura desta passagem não confirma o prazo aberto com data
        ok, _ = passaporte.mover(lid, "recepcao", "o prazo está aberto: o arquivo é só para encerradas (regra da titular)",
                                 {"gerou": "o livro com o prazo aberto saiu do arquivo e voltou à linha do Cartório"})
        if ok:   # 16/11/2026 (C-02): na mesma passagem, até o Farol (antes ficava preso na recepção, que só sai com achado novo)
            chegou = all(passaporte.mover(lid, passo, "o prazo aberto revalidado na devolução do arquivo",
                                          {"gerou": "o livro devolvido do arquivo seguiu ao Farol na mesma passagem"})[0]
                         for passo in ("certificacao", "farol"))
            if not chegou:
                passaporte.mover(lid, "preparacao", "a devolução do arquivo: o livro segue à preparação (o Comandante o processa)",
                                 {"gerou": "o livro devolvido do arquivo não ficou parado na recepção"})
        n += int(bool(ok))
    return n + resgatar_validos_do_arquivo(con, passaporte, lidos_agora, hoje_iso, fora)


RESGATE = "o Claude no Chrome deu o edital por válido e a inscrição está aberta: volta ao Farol (o arquivo é só para encerradas)"


SO_A_LEI = re.compile(r"(?i)permanente por lei|ciclo anual da loa")


def resgatar_validos_do_arquivo(con: sqlite3.Connection, passaporte, lidos_agora: dict[str, tuple[str | None, str | None]],
                                hoje_iso: str, fora: set[str] = frozenset()) -> int:
    """24/12/2026 (titular: «Aplicar assim», o parecer dos motores): o livro que o Chrome deu por VÁLIDO, com a inscrição aberta
    ou contínua, não fica no arquivo. Vai direto ao Farol, sem voltar à fila de conferência — a regra de 05/11/2026 («essas 46
    não deveriam estar para confirmar») continua: o arquivado por «encerrada», «arquivar» ou pela titular não volta. O programa
    que é só a lei (R60: «permanente por lei», o ciclo da LOA) fica onde está; o cadastro permanente com edital próprio volta."""
    validos, n = validos_pelo_chrome(con), 0
    if not validos:
        return 0
    for lid, sit, fim, valor in con.execute(
            "SELECT p.livro_id, d.situacao_prazo, d.inscricao_fim, (SELECT c.valor FROM certidao c WHERE c.livro_id = p.livro_id "
            "AND c.item = 'Prazo de inscrição' AND c.situacao = 'comprovado' ORDER BY c.id DESC LIMIT 1) FROM passaporte p "
            "JOIN livro l ON l.id = p.livro_id JOIN livro_dados d ON d.livro_id = p.livro_id "
            "WHERE p.fase = 'arquivo' AND l.situacao NOT IN ('excluido', 'unido')").fetchall():
        sit, fim = lidos_agora.get(lid, (sit, fim))
        if lid not in validos or lid in fora or sit != "aberta" or (fim and fim < hoje_iso) or SO_A_LEI.search(valor or ""):
            continue
        ok = all(passaporte.mover(lid, passo, RESGATE if passo == "farol" else f"{RESGATE} (caminho autorizado)",
                                  {"gerou": "o edital aberto saiu do arquivo e seguiu ao Farol na mesma passagem"})[0]
                 for passo in ("recepcao", "certificacao", "farol"))
        n += int(ok)
    return n


HORAS_NA_RECEPCAO = 24


def liberar_recepcao_parada(con: sqlite3.Connection, diario: Diario, agora_: datetime | None = None) -> list[str]:
    """C-10 de 23/11 (25/11/2026, P-04): a recepção é a etapa de entrada — o livro segue à certificação na mesma passagem
    (Cartorio.processar, devolver_abertas_do_arquivo). Ainda assim havia 8 livros parados nela, o mais antigo desde 05/11.
    O livro na recepção há mais de 24 h segue o caminho autorizado (certificação → preparação, onde o Comandante o
    processa) e a causa fica visível: um alarme com cada livro e o motivo de ter entrado na recepção."""
    from .passaporte import Passaporte
    momento = agora_ or datetime.now(timezone.utc)
    corte = (momento - timedelta(hours=HORAS_NA_RECEPCAO)).isoformat()
    parados = con.execute(
        "SELECT p.livro_id, p.entrou_em, COALESCE((SELECT x.motivo FROM passagem x WHERE x.livro_id = p.livro_id AND x.para = 'recepcao' "
        "ORDER BY x.em DESC LIMIT 1), '') FROM passaporte p JOIN livro l ON l.id = p.livro_id "
        "WHERE p.fase = 'recepcao' AND p.entrou_em < ? AND l.situacao NOT IN ('excluido', 'unido') ORDER BY p.entrou_em", (corte,)).fetchall()
    if not parados:
        return []
    passaporte, liberados = Passaporte(con, diario, maximo=10), []
    for lid, _entrou, _motivo in parados:
        ok = all(passaporte.mover(lid, passo, f"parado na recepção há mais de {HORAS_NA_RECEPCAO} h: segue o caminho autorizado",
                                  {"gerou": "o livro parado na recepção seguiu à preparação (o Comandante o processa)"})[0]
                 for passo in ("certificacao", "preparacao"))
        if ok:
            liberados.append(lid)
    lista = "; ".join(f"{lid} (desde {str(e)[:16]}, entrou por: {m[:80] or 'sem motivo'})" for lid, e, m in parados)
    diario.emitir("alarme.aberto", "cartorio", {"gravidade": "baixa", "modulo": "cartorio", "aberto_em": agora(),
                                                "mensagem": f"{len(parados)} livro(s) parado(s) na recepção há mais de {HORAS_NA_RECEPCAO} h "
                                                            f"({len(liberados)} seguiram à preparação): {lista}"[:2000]})
    return liberados


def no_auditar(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem: valida e decupa os livros novos ou alterados (a automação só exclui logicamente)."""
    from pathlib import Path
    p = Path(parametros.get("dados", "dados")) / "biblioteca.db"
    if not p.exists():
        return []
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    try:
        fora = fora_do_escopo(con)                     # 10/11/2026: a revisão do escopo geográfico a cada passagem
        voltam = resgate.a_voltar(con, date.today())   # 25/12/2026: os que saíram por engano; a passagem seguinte os valida, já de volta
        alvo = (pendentes(con) | set(fora)) - voltam.keys() - vars(contexto.diario).get("separados_da_passagem", set())
        res = list(auditar(con, date.today(), alvo)) if alvo else []
        _aprender_escopo(con, contexto.diario, fora, res)
        ao_descarte = devolver_ao_descarte(con, contexto.diario)
        de_volta = resgate.voltar(con, contexto.diario, voltam, date.today())
        arquivados = arquivar_encerrados(con, contexto.diario, date.today(), res)   # R46: a mesma ficha para os dois lados
        devolvidos = devolver_abertas_do_arquivo(con, contexto.diario, res)
        arquivados += farol_so_com_prazo_aberto(con, contexto.diario, res)
        liberados = liberar_recepcao_parada(con, contexto.diario)   # C-10 de 23/11 (25/11/2026)
        inteiros = completar_valores(con, contexto.diario)          # R69 (24/12/2026)
    finally:
        con.close()
    aplicar(res, contexto.diario)
    return [{"auditados": len(res), "expurgados": sum(r.validacao == "expurgado" for r in res), "revisar": sum(r.validacao == "revisar" for r in res),
             "arquivados": arquivados, "devolvidos_do_arquivo": devolvidos, "liberados_da_recepcao": len(liberados),
             "valores_completados": inteiros, "devolvidos_ao_descarte": ao_descarte, "de_volta_da_exclusao": de_volta}]
