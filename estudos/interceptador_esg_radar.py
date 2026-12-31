"""O radar de patrocínio do novo Interceptador (R66; titular, 23/12/2026).

Nas palavras da titular: «A missão do interceptador deve ser encontrar empresas que tenham potencial de destinar recursos,
seja porque ja patrocina e quer midia ou exposição ou para atuação em parceria de algum evento sendo realizado pela
associação. Noticias e midia devem ser o foco». O caminho é o INVERSO do voo por empresa: parte da notícia, da página do
evento ou da lista oficial de incentivadores e chega a quem patrocinou.

Só fontes que aceitam leitura automática (feeds RSS, APIs abertas e dados abertos). O radar não contorna CAPTCHA, bloqueio,
paywall ou recusa de site, nem disfarça o robô: a fonte que recusa fica registrada em radar_medidas.json («recusas»).

Fontes:
  - GDELT DOC 2.0 (API aberta de notícias): as notícias em português sobre patrocínio e apoio em Goiás, com o endereço
    do próprio jornal; o texto é lido na página do jornal quando ela responde;
  - Google Notícias por RSS (o feed público de busca): o título e o veículo de cada notícia;
  - os feeds RSS dos jornais e portais de Goiás e a busca por RSS dos sites em WordPress («?s=patrocínio&feed=rss2»);
  - SALIC (API aberta da Lei Rouanet, Ministério da Cultura): os incentivadores pessoa jurídica com sede em Goiás.

O texto inteiro (titular, 24/12/2026: «Instalar»): a newspaper4k separa o corpo da notícia do menu, das «leia também» e da
propaganda, na página que o próprio Leitor já baixou (a newspaper4k nunca baixa nada sozinha). Antes de abrir a página da
notícia, o radar lê o robots.txt do jornal: página que o jornal não libera a robôs fica de fora e vai para as recusas.

Cada achado liga a empresa do universo (sede em Goiás, lucro real) à prova: o endereço da notícia e o trecho literal
curto (R35). Nome sem correspondência no universo fica em «a conferir» (pode estar fora do lucro real ou de Goiás).
Grava só em estudos/interceptador_esg_sombra/ (radar.jsonl e radar_medidas.json); não grava banco nem toca o ciclo.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import html
import json
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path

try:   # titular, 24/12/2026: «Instalar» (a newspaper4k só extrai o texto; sem ela, o radar segue com a limpeza simples)
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # o aviso da nltk (os recursos de resumo não são usados)
        import newspaper as _newspaper
except Exception:   # noqa: BLE001
    _newspaper = None

AQUI = Path(__file__).resolve().parent
PASTA = AQUI / "interceptador_esg_sombra"
UNIVERSO = AQUI / "interceptador_esg_resultado" / "universo_go_lucro_real.csv.gz"
UA = {"User-Agent": "Mozilla/5.0 (compatible; Eldorado-pesquisa-social/1.0)", "Accept-Language": "pt-BR,pt;q=0.9"}

# a leitura de patrocínio: o trecho em volta destas expressões é onde a notícia nomeia quem patrocinou ou apoiou
PATROCINIO = re.compile(r"(?i)patrocinadores|apoiadores|patroc[ií]n\w*|patrocinad[oa]s? por|cotas? de patroc|apoio (?:cultural|institucional|de|da|do|das|dos)|"
                        r"com (?:o )?apoio d[aeo]s?|apoiad[oa]s? por|parceria (?:com|d[aeo]s?)|realiza[çc][ãa]o(?: d[aeo]s?|\s?:)|apoio\s?:|"
                        r"lei (?:rouanet|de incentivo|goyazes)|incentivo fiscal|investimento social|doa[çc][ãa]o d[aeo]s?")
GOIAS = re.compile(r"(?i)goi[áa]s|goi[âa]nia|an[áa]polis|aparecida de goi|rio verde|catal[ãa]o|itumbiara|jata[ií]|luzi[âa]nia|"
                   r"formosa|trindade|senador canedo|caldas novas|valpara[ií]so de goi|inhumas|goian[ée]sia|mineiros|quirin[óo]polis"
                   r"|min[aá][çc]u|niquel[âa]ndia|urua[çc]u|porangatu|ceres|ipor[áa]|morrinhos|piracanjuba|"
                   r"pires do rio|cristalina|planaltina|[áa]guas lindas|novo gama"
                   r"|cidade ocidental|goiatuba|acre[úu]na|campos belos|silv[âa]nia|goian[áa]polis|ner[óo]polis|piren[óo]polis|"
                   # 31/12/2026: a cidade de Posse, e não a «posse» de um cargo; o gentílico, e não a cidade de Goiana (PE)
                   r"(?:cidade|munic[ií]pio|comarca|regi[ãa]o|(?:prefeitura|c[âa]mara)(?: municipal)?|associa[çc][ãa]o(?: \w+)?|apae) de posse\b|"
                   r"(?:moradores|habitantes|popula[çc][ãa]o|hospital(?: \w+)?|escola(?: \w+)?|col[ée]gio(?: \w+)?|feira) de (?-i:Posse)\b|"
                   r"em posse\b(?! (?:d(?:[aeo]s?|el[ae]s?|es[st][ae]s?|aquel[ae]s?|uma?)|"
                   r"ilegal|irregular)\b)|posse\s?[-/(]\s?go\b|goian[oa]s\b|goiano\b|"
                   # «goiana» só como adjetivo («empresa goiana», «Federação Goiana»): sozinha, com maiúscula, é a cidade de Pernambuco
                   r"(?-i:(?<=\w[ -])(?<!\b[Ee]m )(?<!\b[Dd]e )goiana|\b[A-ZÀ-Ý]\w{4,} (?:Goiana|GOIANA))\b(?!\s?[-/(,]\s?pe)")
# o trecho que fala de política (o «apoio» de lideranças a um candidato) ou de quem RECEBE (o extrato de patrocínio concedido
# a cooperativas) não é patrocínio de empresa
NAO_PATROCINIO = re.compile(r"(?i)deputad|vereador|candidat|elei[çc]|prefeit[oa] eleit|bolsonaro|\blula\b|apoiadores d[eo] |"
                            r"extrato:|patroc[ií]nio \d{3}\.\d{4}|benefici[áa]ri|contemplad|participantes:")
GOVERNO_DEPOIS = re.compile(r"(?i)^\s*(?:o|a|os|as)?\s*(?:governo|minist[ée]rio|prefeitura|secretaria|programa|munic[ií]pio|estado|uni[ãa]o|"
                            r"c[âa]mara|assembleia|pol[ií]cia|prf|corpo de bombeiros|bombeiros)\b")
# 31/12/2026: a «doação de órgãos» (Unimed Rio Verde) e o «apoio do que precisávamos» (Engecred) faziam patrocinador ativo. O leite só
# é de fora quando é o materno: a doação de leite do laticínio é doação de empresa
NAO_E_APOIO = re.compile(r"(?i)^\s*(?:[óo]rg[ãa]os?\b|sangue\b|medula\b|plasma\b|leite (?:materno|humano)\b)")
LEITE_MATERNO = re.compile(r"(?i)materno|leite humano|banco de leite|lactante|amament|\bUTI neo|rec[ée]m-nascid")
FIM_DE_FRASE = re.compile(r"[.!?]\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ“\"])")
# o ponto que não fecha a frase: a abreviação. Depois de «Ltda.» e «S.A.» com maiúscula em seguida, a frase acabou (salvo a lista de rótulos)
ABREVIACAO = re.compile(r"(?:\b(?:Cia|Dra?|Sra?|Prof[ªa]?|Eng|Av|Gov|Dep|Ver|Pe|Sto|Sta|n|n[ºo]|\d{1,2}[ªº])|\b[A-Z])$")
FORMA_JURIDICA = re.compile(r"(?i)(?:\bLtda|\bS\.\s?A|\bS/A)$")
# o crédito em lista: «Patrocínio: X. Apoio: Y. Realização: Z.»
ROTULO = re.compile(r"(?i)(?:\w+\s)?(?:patroc[ií]nio|patrocinador\w*|apoio|apoiador\w*|(?:cor)?realiza[çc][ãa]o|promo[çc][ãa]o|organiza[çc][ãa]o|"
                    r"produ[çc][ãa]o|parceria|parceiros)(?:\s[\w-]+){0,2}\s?:")
# «…conta com patrocinadores. X e Y estão entre eles.»: a frase seguinte diz quem são, com todas as letras ou só com a lista dos nomes;
# «X e Y discutem multa» é outra notícia, e «não tem patrocinadores» não anuncia ninguém
ANUNCIA = re.compile(r"(?i)(?:patrocinador[ea]s|apoiador[ea]s|patroc[ií]nios?)$")
_NOME = r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\w&.\-/]*(?:\s+(?:&\s+|d[aeo]s?\s+)?[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9][\w&\-/]*)*"
ENUMERA = re.compile(rf"(?:[AO]s?\s+)?{_NOME}(?:,\s+(?:[ao]s?\s+)?{_NOME})*\s+e\s+(?:[ao]s?\s+)?{_NOME}")
SO_A_LISTA = re.compile(r"(?i)\s*(?:[.!?;]|$|,? (?:entre outr|al[ée]m d)|(?:tamb[ée]m )?(?:apoiam|patrocinam)\b|s[ãa]o (?:os|as) (?:patrocin|apoiador|principais)|s[ãa]o parceir|(?:j[áa] )?confirmaram (?:o )?(?:apoio|patroc[íi]nio))")
NEGA = re.compile(r"(?i)\b(?:(?:n[ãa]o|nunca) (?:t[eê]m|teve|ter[áa]|h[áa]|houve|conta(?:r[áa])? com|contou com|conseguiu|possui)|sem|nenhum)\b"
                  r"(?:(?! e )[^.!?,;]){0,30}$")          # a negação tem de ser do patrocínio: «sem fins lucrativos, e conta com patrocinadores» não nega
QUEM_SAO = re.compile(r"(?i)\bentre (?:eles|elas)\b|^s[ãa]o (?:eles|elas)\b|^(?:eles|elas) s[ãa]o\b|^entre os (?:patrocinador|apoiador)")


def _mesma_leitura(antes: str, depois: str) -> bool:
    """O ponto entre «antes» e «depois» NÃO separa quem patrocina da expressão de patrocínio (31/12/2026)."""
    if ABREVIACAO.search(antes) and not FORMA_JURIDICA.search(antes):
        return True
    if ROTULO.match(depois):                         # «Patrocínio: X. Apoio: Y»: os dois lados são rótulos da mesma lista
        frase = list(FIM_DE_FRASE.finditer(antes))
        return any(ROTULO.match(antes, i) for i in ([0] + [f.end() for f in frase])[-3:])
    if FORMA_JURIDICA.search(antes):                 # «Patrocinadores: X S.A. Y Alimentos S.A. Z.»: a lista do rótulo continua enquanto só há nomes
        rotulos = [r for r in ROTULO.finditer(antes)]
        resto = antes[rotulos[-1].end():] if rotulos else ""
        fim = FIM_DE_FRASE.search(depois)
        frase = FORMA_JURIDICA.sub("", (depois[: fim.start()] if fim else depois).rstrip(" .")).rstrip()
        so_nome = re.compile(rf"{_NOME}(?:(?:\s+e\s+|,\s+){_NOME})*")
        antes_so_nomes = all(so_nome.fullmatch(FORMA_JURIDICA.sub("", x.strip(" .")).rstrip()) for x in FIM_DE_FRASE.split(resto) if x.strip(" ."))
        return bool(rotulos and len(frase) < 80 and antes_so_nomes and so_nome.fullmatch(frase))
    if ANUNCIA.search(antes) and not NEGA.search(antes):
        fim = FIM_DE_FRASE.search(depois)
        frase = depois[: fim.start()] if fim else depois
        lista = ENUMERA.match(frase)
        return bool(QUEM_SAO.search(frase) or (lista and SO_A_LISTA.match(frase, lista.end())))
    return False


def na_mesma_frase(txt: str, m: re.Match, antes: int, depois: int) -> str:
    """31/12/2026: quem patrocina está na MESMA frase da expressão. «…e 32 patrocinadores. O lançamento… da Federação» dava a
    notícia de um evento a quem só foi citado na frase seguinte. A abreviação, a lista de rótulos e a frase que diz quem são os
    patrocinadores não cortam."""
    ini, fim = max(0, m.start() - antes), min(len(txt), m.end() + depois)
    comeco = max(0, ini - 200)
    for f in FIM_DE_FRASE.finditer(txt, ini, m.start() + 1):          # o +1: a frase que começa na própria expressão
        if not _mesma_leitura(txt[comeco: f.start()], txt[f.end(): f.end() + 400]):
            ini = f.end()
    for f in FIM_DE_FRASE.finditer(txt, m.end(), fim):
        if not _mesma_leitura(txt[comeco: f.start()], txt[f.end(): f.end() + 400]):
            fim = f.start()
            break
    return txt[ini:fim]


def gatilho_valido(txt: str, m: re.Match) -> bool:
    """23/12/2026: a «realização de ações» não nomeia ninguém (a realização vale só seguida de nome próprio) e a «parceria com
    o Governo, o Ministério, a Prefeitura…» é de quem RECEBE o apoio público, não de empresa que patrocina."""
    g, depois = m.group(0).lower(), txt[m.end(): m.end() + 40]
    if g.startswith("realiza"):
        return bool(re.match(r"\s*[A-ZÁÉÍÓÚÂÊÔÃÕÇ]", depois)) and not (g.endswith(":") and GOVERNO_DEPOIS.match(depois))
    # o «apoio do que precisávamos» não nomeia ninguém; o «patrocínio que a empresa concede», sim
    if NAO_E_APOIO.match(depois) or (re.match(r"\s*que\b", depois) and not g.startswith("patroc")):
        return False
    if re.match(r"(?i)\s*leite\b", depois) and LEITE_MATERNO.search(txt[max(0, m.start() - 200): m.end() + 200]):
        return False
    if g.startswith(("parceria", "com o apoio", "com apoio", "apoio d", "apoio:", "apoio :", "doa")):
        return not GOVERNO_DEPOIS.match(depois)
    return True


_PUBLICO = (r"(?:governo|minist[ée]rio|prefeitura|secretaria|programa|munic[ií]pio|estado|uni[ãa]o|c[âa]mara|assembleia|pol[ií]cia|prf|"
            r"corpo de bombeiros|bombeiros)\b(?:\s+(?!e\b)[\w./\-]+){0,8}?")
_ITEM = rf"(?:(?i:{_PUBLICO})|{_NOME})(?:\s*\([^)]{{1,40}}\))?"
_COM_PREPOSICAO = r"(?:,?\s+e\s+|,\s+|,?\s+(?:al[ée]m|assim como|bem como)\s+)(?:com\s+(?:[ao]s?\s+)?|d[aeo]s?\s+)"


def depois_do_orgao(txt: str, m: re.Match) -> str:
    """31/12/2026: a empresa que vem na MESMA lista do órgão público («com apoio da Polícia Militar e da Equatorial») apoia também.
    Quem está fora da lista continua sendo quem recebe: «com apoio do Governo de Goiás, a Jaepel inaugura…»."""
    g = m.group(0).lower()
    p = re.compile(rf"\s*(?:(?i:[ao]s?)\s+)?{_PUBLICO}(?:\s*\([^)]{{1,40}}\))?(?={_COM_PREPOSICAO}|,?\s+e\s|,|[.;:)]|$)", re.I).match(txt, m.end())
    if not p or not GOVERNO_DEPOIS.match(txt[m.end(): m.end() + 40]):
        return ""
    # no começo da frase, depois da vírgula vem o assunto da frase («Com apoio da Prefeitura, Jaepel e Unimed inauguram…»)
    abre = not re.search(r"[^\s“\"'–—|.!?:-]\s*$", txt[: m.start()]) or bool(re.search(r"[.!?:–—|-]\s*[“\"]?$", txt[: m.start()]))
    artigo = r"(?:[ao]s?\s+)?" if g.endswith("com") else ""
    separa = [_COM_PREPOSICAO, rf"\s+e\s+{artigo}"]
    if g.endswith(":"):                              # «Apoio: Prefeitura, X, Y»: no rótulo, a vírgula é sempre da lista
        separa.append(r",\s+")
    elif not abre:                                   # no texto, a lista por vírgulas só vale quando um « e » a fecha
        separa.append(rf",\s+{artigo}(?={_ITEM}(?:,\s+{artigo}{_ITEM})*\s+e\s)")
    prox = re.compile(rf"(?:{'|'.join(separa)})(?P<item>{_ITEM})(?=\W|$)")
    nomes, pos = [], p.end()
    while (n := prox.match(txt, pos)):
        nomes.append(n.group("item"))
        pos = n.end()
    return " ; ".join(nomes)[:400]


def onde_ler(txt: str, m: re.Match, antes: int, depois: int) -> tuple[str, str] | None:
    """O trecho em que o nome da empresa vale como patrocinadora e a parte bem perto da expressão; None quando a expressão não
    nomeia empresa nenhuma."""
    if gatilho_valido(txt, m):
        return na_mesma_frase(txt, m, antes, depois), na_mesma_frase(txt, m, 60, 100)
    lista = depois_do_orgao(txt, m)
    return (lista, lista) if lista else None


def empresas_no_trecho(U: "Universo", trecho: str, df: dict[str, int] | None = None, n_docs: int = 0) -> set[str]:
    """As empresas do universo que um trecho guardado nomeia junto de uma expressão de patrocínio válida (a sombra reconfere
    com esta mesma leitura a cada rodada)."""
    if NAO_PATROCINIO.search(trecho):
        return set()
    achou: set[str] = set()
    for m in PATROCINIO.finditer(trecho):
        if (partes := onde_ler(trecho, m, 300, 400)):
            achou |= {c for c, _ in U.achar(partes[0], df or {}, n_docs, perto=partes[1])}
    return achou


RECUSA = re.compile(r"(?i)captcha|cf-chl|challenge-platform|access denied|acesso negado|are you a robot|verify you are human|"
                    r"request blocked|too many requests")

CONSULTAS_NOTICIA = [
    'patrocínio Goiânia evento', 'patrocinado por Goiânia', 'patrocínio Goiás projeto social', 'patrocina Goiás cultura',
    'patrocínio Goiás esporte', 'apoio cultural Goiás empresa', 'Lei Rouanet Goiás patrocínio', 'Lei Goyazes patrocínio',
    'ProEsporte Goiás patrocínio', 'responsabilidade social Goiás empresa doa', 'investimento social Goiás empresa',
    'patrocínio Anápolis evento', 'patrocínio Rio Verde evento', 'patrocinadores festival Goiânia', 'cota de patrocínio Goiânia',
    'empresa goiana patrocina', 'apoio institucional Goiânia evento', 'ESG Goiás empresa projeto social',
    'evento beneficente Goiânia patrocínio', 'ONG Goiânia patrocinadores', 'instituto Goiânia apoio empresa projeto social',
    'festival Goiânia patrocinadores', 'corrida Goiânia patrocínio', 'associação Goiânia evento apoio empresa',
    'campanha solidária Goiás empresa doa', 'Natal solidário Goiânia empresa',
]
GDELT_CONSULTAS = [
    '(patrocínio OR patrocinado OR patrocinadores OR patrocina) (Goiânia OR Goiás) sourcelang:portuguese sourcecountry:brazil',
    '("apoio cultural" OR "Lei Rouanet" OR "Lei Goyazes" OR "incentivo fiscal") (Goiânia OR Goiás) sourcelang:portuguese sourcecountry:brazil',
    '("responsabilidade social" OR "investimento social" OR ESG) (Goiânia OR Goiás) empresa sourcelang:portuguese sourcecountry:brazil',
    '(patrocínio OR patrocinadores) (Anápolis OR "Rio Verde" OR "Aparecida de Goiânia" OR Catalão OR Itumbiara) sourcelang:portuguese sourcecountry:brazil',
]
# os jornais e portais de Goiás (feed RSS público; os em WordPress aceitam a busca por RSS)
# 31/12/2026: O Hoje (ohoje.com), o Goiás Agora (hoje goias.gov.br) e a FIEG (fieg.com.br) mudaram de endereço; os antigos não
# respondiam. Os endereços novos aparecem na busca; o feed de cada um fica por conferir na próxima rodada
FEEDS_GO = {
    "Jornal Opção": "https://www.jornalopcao.com.br/feed/",
    "Mais Goiás": "https://www.maisgoias.com.br/feed/",
    "A Redação": "https://www.aredacao.com.br/feed",
    "Diário da Manhã": "https://www.dm.com.br/feed",
    "O Hoje": "https://ohoje.com/feed/",
    "Curta Mais": "https://www.curtamais.com.br/feed/",
    "Portal 6": "https://portal6.com.br/feed/",
    "Goiás Agora": "https://goias.gov.br/feed/",
    "Diário de Goiás": "https://diariodegoias.com.br/feed/",
    "O Popular": "https://opopular.com.br/rss",
    "Folha Z": "https://www.folhaz.com.br/feed/",
    "Jornal Diário do Estado": "https://www.diariodoestadogo.com.br/feed/",
}
# 23/12/2026 (titular: «leitura de eventos e patrocinios de OSC»): as agendas e notícias de prefeituras, do Governo de Goiás,
# de federações, entidades de classe e organizações sociais, que costumam listar patrocinadores e apoiadores dos eventos.
# Só pelo feed público (e a busca por RSS dos sites em WordPress); quem não tem feed ou recusa fica registrado
SITES_EVENTOS = {
    "Prefeitura de Goiânia": "https://www.goiania.go.gov.br/feed/",
    "Prefeitura de Anápolis": "https://www.anapolis.go.gov.br/feed/",
    "Prefeitura de Aparecida de Goiânia": "https://www.aparecida.go.gov.br/feed/",
    "Prefeitura de Rio Verde": "https://www.rioverde.go.gov.br/feed/",
    "Prefeitura de Catalão": "https://www.catalao.go.gov.br/feed/",
    "Secretaria de Cultura de Goiás": "https://goias.gov.br/cultura/feed/",
    "Secretaria de Esporte de Goiás": "https://goias.gov.br/esporte/feed/",
    "OVG": "https://www.ovg.org.br/feed/",
    "Sistema OCB/GO": "https://www.goiascooperativo.coop.br/feed/",
    "Sistema FAEG": "https://sistemafaeg.com.br/feed/",
    "Fecomércio GO": "https://www.fecomerciogo.com.br/feed/",
    "Sistema FIEG": "https://fieg.com.br/feed/",
    "ACIEG": "https://acieg.com.br/feed/",
    "Federação Goiana de Futebol": "https://www.fgf.esp.br/feed/",
    "Sebrae Goiás": "https://sebraego.com.br/feed/",
    "Vila Nova FC": "https://www.vilanovafc.com.br/feed/",
    "Goiás EC": "https://goiasec.com.br/feed/",
    "Atlético Goianiense": "https://www.atleticogoianiense.com.br/feed/",
    "Anapolina": "https://anapolina.com.br/feed/",
}
BUSCA_WP = ("patrocínio", "patrocinadores", "patrocina", "apoio cultural", "responsabilidade social", "investimento social", "Lei Rouanet",
            "Lei Goyazes", "ESG", "apoiadores", "evento beneficente")
SUFIXOS = re.compile(r"\b(S\.?\s?/?A\.?|LTDA\.?|EIRELI|ME|EPP|SA|CIA|COMPANHIA|COOPERATIVA|COOP|DE|DA|DO|DOS|DAS|E)\b", re.I)
# palavras comuns que também são o primeiro nome de alguma empresa: sozinhas, não identificam a empresa na notícia
COMUNS = {"caixa", "saneamento", "contrata", "bolachas", "refrescos", "active", "pilar", "central", "aurora", "cerradinho", "brasil",
          "nacional", "goiania", "goias", "cerrado", "energia", "global", "grupo", "planalto", "primavera", "ideal", "uniao", "vitoria",
          "progresso", "futuro", "alianca", "liberdade", "esperanca", "horizonte", "imperial", "premium", "master", "super", "total",
          "prime", "royal", "estrela", "capital", "centro", "oeste", "norte", "sul", "leste", "agua", "terra", "campo", "fazenda",
          "usina", "mineracao", "transportes", "construtora", "incorporadora", "comercial", "industria", "industrial", "distribuidora",
          "hospital", "colegio", "escola", "faculdade", "clinica", "banco", "frigorifico", "supermercado", "atacadista", "atacado",
          "major", "opera", "artesanal", "pinheiros", "varella", "coronel", "sargento", "capitao", "general", "doutor", "arena",
          "juntos", "casas", "rizzo", "todos", "parceria", "apoio", "evento", "festival"}
# lugares e expressões que coincidem com o começo do nome de alguma empresa (a notícia fala do lugar, não da empresa)
LUGARES = {"sao paulo", "aguas lindas", "caldas novas", "santa cruz", "rio preto", "planalto central", "monte cristo", "nossa senhora",
           "america latina", "sul americana", "rio verde", "rio grande", "minas gerais", "mato grosso", "distrito federal", "porto seguro",
           "campo grande", "belo horizonte", "rio janeiro", "santa helena", "santa maria", "sao joao", "sao jose", "sao luis",
           "bom jesus", "alto paraiso", "pirenopolis", "goias velho", "aparecida goiania", "senador canedo", "nova geracao",
           "uniao brasil", "banco nacional", "caixa economica", "industria farmaceutica", "desenvolvimento economico", "elite rede",
           "brasil goias", "centro oeste", "grande goiania", "vila nova", "jardim america", "setor bueno", "setor oeste",
           "transportes coletivos", "casa brasil", "serra dourada", "rio quente", "lago azul", "boa vista", "bela vista",
           "rio vermelho", "jardim ceu", "jardim goias", "setor sul", "setor marista", "parque vaca", "vaca brava", "credito sicoob"}
# os primeiros nomes de pessoa: a empresa com nome de pessoa só é achada pelo nome completo (3 palavras)
NOMES_PROPRIOS = set("""ana maria jose joao antonio francisco carlos paulo pedro lucas luiz luis marcos gabriel rafael daniel marcelo bruno
eduardo felipe raimundo rodrigo manoel mateus andre fernando fabio leonardo gustavo guilherme leandro tiago thiago anderson ricardo marcio
jorge alexandre roberto edson diego vitor victor sergio claudio adriano diogo ronaldo julio alcides armando silvio teresa daniela edmar
cristiano valdir mauro christina marcela alvaro alfredo wander rogerio wellington luciana amanda janio professor doutor dra doutora
adriana juliana patricia aline sandra camila jessica fernanda leticia julia beatriz mariana vanessa renata simone cristina elaine
gabriela debora larissa priscila carla monica angela regina sonia lucia rosa vera tania marta helena celia joana luana bianca natalia
osvaldo geraldo sebastiao benedito vicente milton nelson walter wilson waldir valter otavio augusto cesar renato reinaldo rubens
samuel sidney welington weber willian william wesley jonas josue moises elias abraao isaac jacob davi david""".split())
LOG: list[str] = []


def log(m: str) -> None:
    LOG.append(f"{datetime.now(timezone.utc):%H:%M:%S} {m}")
    print(LOG[-1], flush=True)


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()).strip()


def data_iso(d: str) -> str:
    """A data do item (RSS, Atom ou GDELT) em AAAA-MM-DD; vazio quando não dá para ler."""
    from email.utils import parsedate_to_datetime
    d = (d or "").strip()
    try:
        return parsedate_to_datetime(d).date().isoformat()
    except (TypeError, ValueError, IndexError):
        pass
    m = re.match(r"(\d{4})-?(\d{2})-?(\d{2})", d)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""


def texto_de(h: str) -> str:
    h = re.sub(r"(?is)<(script|style|noscript|nav|footer|header)[^>]*>.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", h))).strip()


class Leitor:
    """A leitura só de quem aceita: o código de cada resposta fica na conta de cada site (a recusa é registrada, nunca
    contornada)."""

    def __init__(self) -> None:
        self.por_host: dict[str, dict[str, int]] = {}
        self.proximo: dict[str, float] = {}
        self.trava = threading.Lock()

    def _conta(self, url: str, chave: str) -> None:
        h = urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")
        self.por_host.setdefault(h, {})
        self.por_host[h][chave] = self.por_host[h].get(chave, 0) + 1

    def _vez(self, url: str) -> None:
        """Um pedido por segundo para cada site (o ritmo de quem lê, sem sobrecarregar o jornal)."""
        h = urllib.parse.urlsplit(url).netloc.lower()
        with self.trava:
            espera = self.proximo.get(h, 0.0) - time.monotonic()
            self.proximo[h] = max(time.monotonic(), self.proximo.get(h, 0.0)) + 1.0
        if espera > 0:
            time.sleep(espera)

    def ler(self, url: str, tempo: int = 25, limite: int = 3_000_000) -> tuple[int, str, str]:
        """(código, endereço final, conteúdo). 0 = sem resposta; 999 = página de bloqueio de robô (não contornada)."""
        self._vez(url)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=tempo) as r:
                corpo = r.read(limite).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
                if r.status == 200 and len(corpo) < 20000 and RECUSA.search(corpo[:20000]):
                    self._conta(url, "999")
                    return 999, r.geturl(), ""
                self._conta(url, str(r.status))
                return r.status, r.geturl(), corpo
        except urllib.error.HTTPError as e:
            self._conta(url, str(e.code))
            return e.code, url, ""
        except Exception:   # noqa: BLE001 — o site que não responde é só uma fonte a menos
            self._conta(url, "0")
            return 0, url, ""

    def recusas(self) -> dict[str, dict[str, int]]:
        return {h: c for h, c in self.por_host.items() if any(k in c for k in ("401", "403", "429", "451", "503", "999", "robots"))}


def itens_rss(xml: str) -> list[dict]:
    """Os itens de um feed RSS ou Atom (título, endereço, data, descrição e o conteúdo completo quando o feed traz)."""
    # 31/12/2026: a linha em branco antes do «<?xml» e o caractere de controle derrubavam a leitura do feed inteiro (o jornal
    # respondia 200 e contava zero); a codificação declarada não vale mais, porque o texto já foi decodificado
    xml = re.sub(r"^[^<]*(?:<\?xml[^>]*\?>)?", "", re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", xml), count=1)
    try:
        raiz = ET.fromstring(xml.encode("utf-8", errors="replace"))
    except ET.ParseError:                    # o «&» solto no título («Arte & Vida», «&nbsp;»): só na segunda tentativa
        try:
            raiz = ET.fromstring(re.sub(r"&(?!#\d+;|#x[0-9a-fA-F]+;|(?:amp|lt|gt|quot|apos);)", "&amp;", xml).encode("utf-8", errors="replace"))
        except ET.ParseError:
            return []
    saida = []
    for it in raiz.iter():
        tag = it.tag.rsplit("}", 1)[-1]
        if tag not in ("item", "entry"):
            continue
        d: dict[str, str] = {}
        for f in it:
            ft = f.tag.rsplit("}", 1)[-1]
            if ft == "link":
                d["link"] = (f.text or f.get("href") or "").strip()
            elif ft in ("title", "description", "summary", "encoded", "content", "pubDate", "published", "updated", "source"):
                d[ft] = (f.text or "").strip()
        saida.append({"titulo": texto_de(d.get("title", "")), "url": d.get("link", ""), "data": d.get("pubDate") or d.get("published") or d.get("updated", ""),
                      "texto": texto_de(" ".join(d.get(k, "") for k in ("description", "summary", "encoded", "content"))), "veiculo": d.get("source", "")})
    return saida


# ----------------------------------------------------------------------------------------------- o índice do universo
class Universo:
    """Os nomes das empresas do universo (fantasia e razão sem os sufixos), para achar a empresa no trecho da notícia."""

    def __init__(self, linhas: list[dict]) -> None:
        self.linhas = {x["cnpj_basico"]: x for x in linhas}
        self.frases: dict[str, set[str]] = {}       # o nome núcleo normalizado → as empresas
        self.inteiros: dict[str, set[str]] = {}     # o nome INTEIRO (sem os sufixos) → as empresas (31/12/2026)
        self.freq: dict[str, int] = {}
        for x in linhas:
            for nome in {x.get("fantasia") or "", x.get("razao") or ""}:
                for t in set(norm(nome).split()):
                    self.freq[t] = self.freq.get(t, 0) + 1
        self.pares: dict[str, int] = {}
        for x in linhas:
            for k in {" ".join(self._palavras(n)[:2]) for n in (x.get("fantasia") or "", x.get("razao") or "")}:
                self.pares[k] = self.pares.get(k, 0) + 1
        for x in linhas:
            # 23/12/2026: a cooperativa da agricultura familiar aparece nas notícias como quem RECEBE (biofábricas, tendas de feira)
            if re.search(r"(?i)em liquida|falid[oa]|agricultura familiar", x.get("razao") or ""):
                continue
            cap = float(x.get("capital_social") or 0)
            coop = (x.get("natureza") or "").startswith("214")        # a cooperativa não tem capital social que diga o tamanho
            for nome, grande, fant in ((x.get("razao") or "", cap >= 5_000_000 or coop, False),
                                       (x.get("fantasia") or "", cap >= 1_000_000 or coop, True)):
                for nucleo in self.nucleos(nome, grande, fant):
                    self.frases.setdefault(nucleo, set()).add(x["cnpj_basico"])
                self.inteiros.setdefault(" ".join(self._todas(nome)), set()).add(x["cnpj_basico"])
        self.primeira: dict[str, list[str]] = {}
        for f in self.frases:
            self.primeira.setdefault(f.split()[0], []).append(f)

    def _todas(self, nome: str) -> list[str]:
        return [w for w in re.sub(r"[^a-z0-9 ]", " ", norm(SUFIXOS.sub(" ", nome or ""))).split() if len(w) >= 2]

    def _palavras(self, nome: str) -> list[str]:
        return self._todas(nome)[:3]

    def nucleos(self, nome: str, grande: bool = True, fantasia: bool = False) -> list[str]:
        """Os nomes que a notícia usaria: as 3 primeiras palavras sem os sufixos, as 2 primeiras quando só uma ou duas
        empresas começam assim, e a primeira sozinha quando é rara, longa e não é palavra comum («Jaepel», «Goiasa»)."""
        p = self._palavras(nome)
        saida = []
        if len(p) == 3 and " ".join(p[:2]) not in LUGARES:
            saida.append(" ".join(p))
        par = " ".join(p[:2])
        if p and p[0] not in NOMES_PROPRIOS and len(p) >= 2 and par not in LUGARES and (
                (grande and self.pares.get(par, 0) <= 2) or (fantasia and self.pares.get(par, 0) <= 1)):
            saida.append(par)                 # a marca de duas palavras só desta empresa («Tropical Urbanismo») vale sem o porte
        if grande and p and p[0] not in NOMES_PROPRIOS:
            if len(p[0]) >= 5 and self.freq.get(p[0], 0) <= 2 and p[0] not in COMUNS:
                saida.append(p[0])
        return saida

    def achar(self, trecho: str, df: dict[str, int], n_docs: int, perto: str | None = None) -> list[tuple[str, str]]:
        """As empresas cujo nome núcleo aparece inteiro no trecho. A palavra comum nos textos (mais de 3% das notícias)
        não vale sozinha: «cerradinho», «aurora» ou «central» aparecem sem ser a empresa; a palavra sozinha só vale bem
        perto da expressão de patrocínio («perto») e escrita como nome próprio."""
        t = " " + re.sub(r"[^a-z0-9 ]", " ", norm(trecho)) + " "
        # a palavra sozinha só vale escrita como nome próprio no texto (com a inicial maiúscula)
        maiusculas = {norm(w): w for w in re.findall(r"\b\w+\b", perto if perto is not None else trecho) if w[:1].isupper()}
        saida = []
        presentes = [f for w in set(t.split()) for f in self.primeira.get(w, []) if f" {f} " in t]

        def vezes(f: str) -> int:
            return len(re.findall(f"(?= {re.escape(f)} )", t))

        for f in presentes:
            # 31/12/2026: o nome mais comprido manda: em «Sicoob Centro-Sul», o começo «Sicoob Centro» creditava também a Sicoob
            # Centro-Oeste, e «Sicoob UniCentro Br» creditava a UniCentro Norte, de outro município
            maiores = [g for g in presentes if g.startswith(f + " ")]
            if maiores and vezes(f) <= sum(vezes(g) for g in maiores if not any(g.startswith(h + " ") for h in maiores)):
                continue
            if " " not in f and ((n_docs >= 30 and df.get(f, 0) / n_docs > 0.03) or f not in maiusculas):
                continue
            # quem se chama exatamente assim vem antes de quem só começa assim («Sicoob Uni» não é a «Sicoob Uni Corretora»)
            for c in (self.frases[f] & self.inteiros.get(f, set())) or self.frases[f]:
                saida.append((c, f))
        return saida


# ----------------------------------------------------------------------------------------------- as fontes
def fonte_gdelt(L: Leitor, maximo: int) -> list[dict]:
    saida = []
    for q in GDELT_CONSULTAS:
        url = "https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(
            {"query": q, "mode": "artlist", "format": "json", "maxrecords": 250, "timespan": "3m", "sort": "datedesc"})
        for espera in (0, 30, 60, 90):                     # o GDELT devolve 429 quando muitos pedem ao mesmo tempo: espera e tenta de novo
            time.sleep(espera)
            cod, _, corpo = L.ler(url, tempo=40)
            if cod != 429:
                break
        try:
            arts = json.loads(corpo).get("articles", []) if cod == 200 and corpo.strip().startswith("{") else []
        except json.JSONDecodeError:
            arts = []
        # 31/12/2026: o GDELT responde 200 com um aviso em texto quando recusa a consulta; sem o aviso, parecia «sem notícia»
        aviso = "" if arts or cod != 200 else " · resposta: " + re.sub(r"\s+", " ", texto_de(corpo))[:120]
        log(f"GDELT {cod}: {len(arts)} notícias · {q[:60]}{aviso}")
        for a in arts:
            saida.append({"fonte": "gdelt", "url": a.get("url", ""), "titulo": a.get("title", ""), "data": a.get("seendate", ""),
                          "veiculo": a.get("domain", ""), "texto": ""})
        time.sleep(6)                                  # o GDELT pede uma consulta a cada 5 segundos
    vistos, unicos = set(), []
    for s in saida:
        if s["url"] and s["url"] not in vistos:
            vistos.add(s["url"])
            unicos.append(s)
    return unicos[:maximo]


def fonte_google_noticias(L: Leitor) -> list[dict]:
    saida = []
    for q in CONSULTAS_NOTICIA:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": f"{q} when:1y", "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
        cod, _, corpo = L.ler(url)
        its = itens_rss(corpo) if cod == 200 else []
        log(f"Google Notícias {cod}: {len(its)} itens · {q}")
        for it in its:
            # o endereço do Google Notícias leva ao jornal por um passo do próprio Google; o radar usa o título e o veículo
            saida.append({**it, "fonte": "google_noticias", "texto": f"{it['titulo']} {it['texto']}"})
        time.sleep(1)
    return saida


def _um_site(L: Leitor, nome: str, url: str, prefixo: str) -> list[dict]:
    """O feed de um site e, nos sites em WordPress, a busca por RSS no arquivo (os termos de patrocínio e apoio)."""
    saida = []
    cod, _, corpo = L.ler(url)
    its = itens_rss(corpo) if cod == 200 else []
    saida += [{**it, "fonte": f"{prefixo}:{nome}", "veiculo": nome} for it in its]
    if cod == 200 and its and url.rstrip("/").endswith("feed"):
        base = url.rstrip("/").rsplit("/feed", 1)[0]
        for termo in BUSCA_WP:
            for pg in (1, 2, 3):
                u = f"{base}/?" + urllib.parse.urlencode({"s": termo, "feed": "rss2", "paged": pg})
                c2, _, b2 = L.ler(u)
                i2 = itens_rss(b2) if c2 == 200 else []
                saida += [{**it, "fonte": f"busca:{nome}", "veiculo": nome} for it in i2]
                if len(i2) < 10:
                    break
    # 31/12/2026: o site que responde 200 sem nenhum item (página comum no lugar do feed) diz o começo do que respondeu
    aviso = "" if its or cod != 200 else " · resposta: " + re.sub(r"\s+", " ", corpo[:100])
    log(f"{prefixo} {nome} {cod}: {len(its)} no feed, {len(saida) - len(its)} na busca{aviso}")
    return saida


def fonte_feeds_go(L: Leitor) -> list[dict]:
    """Os jornais de Goiás e as agendas de eventos (prefeituras, Governo, federações, entidades e clubes), um site por fio."""
    saida: list[dict] = []
    tarefas = [(n, u, "feed") for n, u in FEEDS_GO.items()] + [(n, u, "evento") for n, u in SITES_EVENTOS.items()]
    with ThreadPoolExecutor(8) as ex:
        for f in as_completed([ex.submit(_um_site, L, n, u, p) for n, u, p in tarefas]):
            try:
                saida += f.result()
            except Exception as e:   # noqa: BLE001
                log(f"site falhou: {type(e).__name__}")
    vistos, unicos = set(), []
    for x in saida:
        k = x.get("url") or x.get("titulo")
        if k and k not in vistos:
            vistos.add(k)
            unicos.append(x)
    return unicos


SALIC_BASE = ["https://api.salic.cultura.gov.br/v1/incentivadores/"]


def fonte_salic(L: Leitor) -> tuple[list[dict], int]:
    """Os incentivadores pessoa jurídica com sede em Goiás na Lei Rouanet (API aberta do SALIC)."""
    saida, cod0 = [], 0
    for off in range(0, 20000, 100):
        q = urllib.parse.urlencode({"UF": "GO", "tipo_pessoa": "juridica", "limit": 100, "offset": off, "format": "json"})
        for base in (["https://api.salic.cultura.gov.br/v1/incentivadores/", "https://api.salic.cultura.gov.br/v1/incentivadores",
                      "http://api.salic.cultura.gov.br/v1/incentivadores/", "https://api.salic.cultura.gov.br/api/v1/incentivadores/"]
                     if off == 0 else [SALIC_BASE[0]]):
            url = f"{base}?{q}"
            cod, _, corpo = L.ler(url, tempo=60)
            if cod == 200:
                SALIC_BASE[:] = [base]
                break
        cod0 = cod0 or cod
        try:
            d = json.loads(corpo) if cod == 200 else {}
        except json.JSONDecodeError:
            d = {}
        lst = (d.get("_embedded") or {}).get("incentivadores") or d.get("incentivadores") or []
        for x in lst:
            doc = re.sub(r"\D", "", str(x.get("cgccpf") or ""))
            if len(doc) == 14:
                saida.append({"cnpj": doc, "nome": x.get("nome") or "", "municipio": x.get("municipio") or "",
                              "total_doado": float(x.get("total_doado") or 0), "url": url})
        if len(lst) < 100:
            break
        time.sleep(0.5)
    if not saida:                                      # o registro do que a API respondeu na raiz (para achar o endereço novo)
        for u in ("https://api.salic.cultura.gov.br/", "https://api.salic.cultura.gov.br/v1/", "https://api.salic.cultura.gov.br/doc/"):
            c, fim, b = L.ler(u, tempo=30)
            log(f"SALIC raiz {c} {fim[:80]} {re.sub(r'\s+', ' ', b[:160])}")
    log(f"SALIC {cod0}: {len(saida)} incentivadores PJ em Goiás")
    return saida, cod0


ROBOS: dict[str, urllib.robotparser.RobotFileParser | None] = {}
_ROBOS_TRAVA = threading.Lock()


def robots_libera(L: Leitor, url: str) -> bool:
    """O robots.txt do site libera esta página ao nosso robô? Sem robots.txt (ou sem resposta), vale a leitura; o robots.txt
    que proíbe tudo (401/403) é recusa."""
    sp = urllib.parse.urlsplit(url)
    raiz = f"{sp.scheme}://{sp.netloc}"
    with _ROBOS_TRAVA:
        conhecido = raiz in ROBOS
        rp = ROBOS.get(raiz)
    if not conhecido:
        cod, _, corpo = L.ler(raiz + "/robots.txt", 15, 500_000)
        rp = urllib.robotparser.RobotFileParser()
        if cod in (401, 403):
            rp.parse(["User-agent: *", "Disallow: /"])
        elif cod == 200 and corpo:
            rp.parse(corpo.splitlines())
        else:
            rp = None
        with _ROBOS_TRAVA:
            ROBOS[raiz] = rp
    return rp is None or rp.can_fetch(UA["User-Agent"], url)


def texto_da_noticia(url: str, corpo: str) -> tuple[str, str, bool]:
    """(texto, data, se veio da newspaper4k) do corpo da notícia: a newspaper4k separa o texto do menu e das «leia também»; a página já foi baixada
    pelo Leitor (download com input_html não faz pedido). Sem a newspaper4k, ou se ela não achar o corpo, a limpeza simples."""
    if _newspaper is not None:
        try:
            a = _newspaper.Article(url, language="pt", fetch_images=False, follow_meta_refresh=False)
            a.download(input_html=corpo, ignore_read_more=True)
            a.parse()
            t = re.sub(r"\s+", " ", f"{a.title or ''}. {a.text or ''}").strip()
            if len(a.text or "") >= 200:
                return t, a.publish_date.isoformat() if a.publish_date else "", True
        except Exception:   # noqa: BLE001 — página que a newspaper4k não entende fica com a limpeza simples
            pass
    return texto_de(corpo), "", False


def precisa_do_texto(i: dict) -> bool:
    """O feed trouxe pouco texto, ou trouxe só o começo de uma notícia que fala de patrocínio (a lista de patrocinadores
    costuma estar no fim da matéria)."""
    if not i["url"].startswith("http") or "news.google.com" in i["url"]:
        return False
    t = i.get("texto") or ""
    return len(t) < 400 or (len(t) < 3000 and bool(PATROCINIO.search(f"{i['titulo']} {t}")))


def ler_textos(L: Leitor, itens: list[dict], simultaneos: int, minutos: float) -> dict[str, int]:
    """O texto da notícia no próprio jornal (só quando o feed não trouxe tudo, o robots.txt libera e o jornal responde)."""
    faltam = [i for i in itens if precisa_do_texto(i)]
    conta = {"a_ler": len(faltam), "lidas": 0, "pela_newspaper4k": 0, "robots_nao_libera": 0}
    limite = time.time() + minutos * 60

    def um(i: dict) -> tuple[int, str, str]:
        if not robots_libera(L, i["url"]):
            L._conta(i["url"], "robots")
            return -1, i["url"], ""
        return L.ler(i["url"], 20)

    with ThreadPoolExecutor(simultaneos) as ex:
        fut = {ex.submit(um, i): i for i in faltam}
        for f in as_completed(fut):
            cod, fim, corpo = f.result()
            it = fut[f]
            if cod == -1:
                conta["robots_nao_libera"] += 1
            elif cod == 200 and corpo:
                texto, data, pela_n4k = texto_da_noticia(fim, corpo)
                if len(texto) > len(it.get("texto") or ""):
                    it["texto"] = texto[:60000]
                    conta["lidas"] += 1
                    conta["pela_newspaper4k"] += int(pela_n4k)
                if data and not it.get("data"):
                    it["data"] = data
            if time.time() > limite:
                for g in fut:
                    g.cancel()
                break
    return conta


# ----------------------------------------------------------------------------------------------- a leitura
def achados_de(itens: list[dict], U: Universo) -> tuple[list[dict], list[dict]]:
    """Os patrocínios nas notícias: a empresa do universo no trecho em volta de «patrocínio», «apoio», «realização»…;
    o nome que não está no universo vai para «a conferir» (fora do lucro real ou de Goiás, ou nome diferente)."""
    df: dict[str, int] = {}
    for it in itens:
        for w in set(re.sub(r"[^a-z0-9 ]", " ", norm(f"{it['titulo']} {it.get('texto') or ''}")).split()):
            df[w] = df.get(w, 0) + 1
    achados, conferir = [], []
    for it in itens:
        txt = f"{it['titulo']}. {it.get('texto') or ''}"
        if not GOIAS.search(txt) and not it["fonte"].startswith(("feed:", "busca:", "evento:")):
            continue
        for m in PATROCINIO.finditer(txt):
            # quem patrocina vem logo antes ou logo depois da expressão; a lista («patrocinadores e apoiadores: …») vai mais longe
            depois = 400 if re.match(r"(?i)patrocinadores|apoiadores|parceiros|cotas", m.group(0)) else 150
            tr = txt[max(0, m.start() - 70): m.end() + depois]
            if NAO_PATROCINIO.search(tr) or not (partes := onde_ler(txt, m, 70, depois)):
                continue
            hits = U.achar(partes[0], df, len(itens), perto=partes[1])
            # 23/12/2026: o patrocínio tem de ser em Goiás (o lugar no título ou perto do trecho); a notícia de fora do estado
            # (a arena do Corinthians num jornal goiano) não prova patrocínio aqui
            em_goias = bool(GOIAS.search(it["titulo"]) or GOIAS.search(txt[max(0, m.start() - 400): m.end() + 500]))
            for c, frase in hits:
                achados.append({"em_goias": em_goias, "data_iso": data_iso(it.get("data") or ""),
                                "cnpj_basico": c, "razao": U.linhas[c]["razao"], "nome_na_noticia": frase, "fonte": it["fonte"],
                                "veiculo": it.get("veiculo") or "", "url": it["url"], "titulo": it["titulo"][:200], "data": it.get("data") or "",
                                "trecho": re.sub(r"\s+", " ", tr).strip()[:300], "tipo": "noticia"})
            if not hits:
                nomes = re.findall(r"(?:patrocin\w+|apoio|parceria)\s+(?:d[aeo]s?|com|por)?\s*((?:[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\w&\-]+\s?){1,4})", tr)
                for n in nomes[:3]:
                    if len(n.strip()) > 3 and not re.match(r"(?i)governo|prefeitura|secretaria|minist|estado|munic|lei\b", n):
                        conferir.append({"nome": n.strip(), "url": it["url"], "titulo": it["titulo"][:160], "fonte": it["fonte"]})
    vistos, unicos = set(), []
    for a in achados:
        k = (a["cnpj_basico"], a["url"])
        if k not in vistos:
            vistos.add(k)
            unicos.append(a)
    return unicos, conferir


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gdelt-max", type=int, default=600)
    ap.add_argument("--minutos-leitura", type=float, default=20)
    ap.add_argument("--simultaneos", type=int, default=12)
    a = ap.parse_args()
    PASTA.mkdir(parents=True, exist_ok=True)
    linhas = list(csv.DictReader(gzip.open(UNIVERSO, "rt", encoding="utf-8"), delimiter=";"))
    linhas = [x for x in linhas if (x.get("natureza") or "2").startswith("2")]
    U = Universo(linhas)
    log(f"universo {len(linhas)} empresas, {len(U.frases)} nomes núcleo")
    L = Leitor()
    medidas: dict = {"dia": date.today().isoformat(), "fontes": {}}
    t0 = time.time()
    gd = fonte_gdelt(L, a.gdelt_max)
    gn = fonte_google_noticias(L)
    fg = fonte_feeds_go(L)
    sal, cod_sal = fonte_salic(L)
    medidas["leitura_do_texto"] = ler_textos(L, gd + fg, a.simultaneos, a.minutos_leitura)
    medidas["leitura_do_texto"]["newspaper4k"] = getattr(_newspaper, "__version__", "instalada") if _newspaper is not None else "ausente"
    itens = gd + gn + fg
    achados, conferir = achados_de(itens, U)
    # SALIC: o incentivador da Lei Rouanet com sede em Goiás, pela raiz do CNPJ
    for s in sal:
        c = s["cnpj"][:8]
        if c in U.linhas:
            achados.append({"cnpj_basico": c, "razao": U.linhas[c]["razao"], "nome_na_noticia": s["nome"], "fonte": "salic",
                            "veiculo": "SALIC (Ministério da Cultura)", "url": "https://api.salic.cultura.gov.br/v1/incentivadores/?UF=GO",
                            "titulo": f"incentivador da Lei Rouanet: R$ {s['total_doado']:,.2f} doados".replace(",", "X").replace(".", ",").replace("X", "."),
                            "data": "", "trecho": f"{s['nome']} · {s['municipio']} · total doado R$ {s['total_doado']:.2f}", "tipo": "salic",
                            "total_doado": s["total_doado"]})
    # o acumulado: o radar de cada dia soma ao dos dias anteriores (uma linha por empresa e endereço)
    arq = PASTA / "radar.jsonl"
    antigos = [json.loads(x) for x in arq.read_text(encoding="utf-8").splitlines() if x.strip()] if arq.exists() else []
    chaves = {(x["cnpj_basico"], x["url"]) for x in antigos}
    novos = [x for x in achados if (x["cnpj_basico"], x["url"]) not in chaves]
    for x in novos:
        x["achado_em"] = date.today().isoformat()
    todos = antigos + novos
    with open(arq, "w", encoding="utf-8") as f:
        for x in todos:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    for nome, lista in (("gdelt", gd), ("google_noticias", gn), ("feeds_go", fg)):
        cs = {x["cnpj_basico"] for x in achados if (x["fonte"] == nome or (nome == "feeds_go" and x["fonte"].startswith(("feed:", "busca:", "evento:"))))}
        medidas["fontes"][nome] = {"itens": len(lista), "com_texto": sum(1 for i in lista if len(i.get("texto") or "") >= 400),
                                   "empresas_do_universo": len(cs)}
    medidas["fontes"]["salic"] = {"codigo": cod_sal, "incentivadores_pj_go": len(sal),
                                  "empresas_do_universo": len({x["cnpj_basico"] for x in achados if x["fonte"] == "salic"})}
    medidas["feeds_go"] = {n: sum(1 for i in fg if i.get("veiculo") == n) for n in FEEDS_GO}
    medidas["sites_de_eventos"] = {n: sum(1 for i in fg if i.get("veiculo") == n) for n in SITES_EVENTOS}   # 31/12/2026: não eram contados
    medidas["empresas_com_prova"] = len({x["cnpj_basico"] for x in todos})
    medidas["empresas_novas_hoje"] = len({x["cnpj_basico"] for x in novos} - {x["cnpj_basico"] for x in antigos})
    medidas["a_conferir"] = conferir[:300]
    medidas["recusas"] = L.recusas()
    medidas["respostas_por_host"] = dict(sorted(L.por_host.items(), key=lambda kv: -sum(kv[1].values()))[:80])
    medidas["minutos"] = round((time.time() - t0) / 60, 1)
    medidas["registro"] = LOG[-80:]
    (PASTA / "radar_medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"fim: {len(achados)} achados hoje ({len(novos)} novos), {medidas['empresas_com_prova']} empresas com prova no acumulado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
