"""O PILOTO ESPIÃO (do Eldorado0, titular, 09 e 16/10/2026): caça só o que nenhum motor alcança.

Avaliação que motivou o foco (Eldorado0, 08 e 09/10): 792 missões, 2 com resultado; as buscas eram de editais
públicos, território dos motores. Por isso o Espião busca só:
  editais e chamadas de institutos, fundações e empresas privadas; patrocínio, doação, investimento social,
  voluntariado, matching e cessão (mesmo sem edital); e o internacional (fundos, embaixadas, cooperação), em várias línguas.
Descarta: domínio de governo (é dos motores), buscadores, agregadores, redes sociais, o que um motor já vigia e o que
já está na Biblioteca. Fica só a página com sinal de oportunidade E sinal de OSC.

A família de busca é escolhida por amostragem de Thompson (aprende sozinha qual rende); consulta usada 3 vezes sem
resultado é aposentada. O achado vai à Pertinência e entra no Cartório pela recepção (etapa 1). Estado próprio em
o Cérebro (cerebro.db, tabelas espiao_*; só o Espião escreve nelas); o descanso das rotas de busca vale entre as execuções.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sqlite3
import threading
import tomllib
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qsl, urlsplit

from ...base.nucleo.contratos import Achado
from . import pagina_passada

SETORES = [
    "mineradora",
    "agronegócio",
    "cooperativa agroindustrial",
    "energia elétrica",
    "saneamento",
    "rede de supermercados",
    "atacarejo",
    "banco",
    "cooperativa de crédito",
    "operadora de telefonia",
    "indústria farmacêutica",
    "frigorífico",
    "construtora",
    "empresa de tecnologia",
    "seguradora",
    "montadora",
    "indústria de alimentos",
    "indústria de bebidas",
    "shopping center",
    "rede de farmácias",
    "transportadora",
    "usina de etanol",
    "indústria de fertilizantes",
    "hospital privado",
]
APOIOS = [
    "edital de patrocínio",
    "chamada de projetos sociais",
    "programa de investimento social",
    "seleção de projetos",
    "fundo de doação para ONGs",
    "doação de equipamentos para entidades",
    "voluntariado corporativo",
    "doação casada (matching)",
    "prêmio de iniciativas sociais",
    "patrocínio a projetos culturais",
    "patrocínio a projetos esportivos",
    "apoio a projetos comunitários",
    "doação de alimentos para instituições",
    "edital do instituto",
    "chamada pública de parceiros sociais",
]
PUBLICOS = [
    "crianças e adolescentes",
    "pessoa idosa",
    "mulheres",
    "juventude",
    "pessoas com deficiência",
    "comunidades periféricas",
    "catadores de recicláveis",
    "agricultura familiar",
    "cultura popular",
    "esporte de base",
    "educação",
    "meio ambiente",
    "segurança alimentar",
    "população em situação de rua",
]
REGIOES = ["Goiás", "Goiânia", "Anápolis", "Aparecida de Goiânia", "Rio Verde", "Goiás", "todo o Brasil", "nacional"]
INTERNACIONAIS = [
    "Fundo Canadá para Iniciativas Locais",
    "Embaixada da Alemanha microprojetos",
    "Embaixada do Japão Assistência a Projetos Comunitários",
    "Embaixada da França fundo de apoio",
    "Embaixada dos Países Baixos",
    "União Europeia sociedade civil Brasil",
    "Fundação Interamericana IAF",
    "GEF Small Grants Programme Brasil",
    "Global Fund for Children",
    "Fundação Avina",
    "Open Society Foundations",
    "Ford Foundation Brasil",
    "W.K. Kellogg Foundation",
    "Porticus",
    "Laudes Foundation",
    "Oak Foundation",
    "ONU Mulheres fundo",
    "UNESCO Fundo Internacional para a Diversidade Cultural",
    "Ibercultura Viva",
]
OPERADORES = ['"regulamento" "inscrições"', 'filetype:pdf "edital"', "intitle:edital", '"inscrições abertas"', '"chamada de projetos"']
LINGUAS = {
    "internacional_ingles": [
        "call for proposals Brazil civil society {ano}",
        "grants for NGOs in Brazil {ano}",
        "small grants Brazil community organizations {ano}",
        "funding opportunity nonprofits Latin America {ano} Brazil eligible",
        "request for proposals Brazil social projects {ano}",
    ],
    "internacional_espanhol": [
        "convocatoria organizaciones de la sociedad civil Brasil {ano}",
        "fondos para ONG América Latina Brasil {ano}",
        "convocatoria proyectos comunitarios Brasil elegible {ano}",
    ],
    "internacional_frances": [
        "appel à projets ONG Brésil {ano}",
        "subventions associations Brésil {ano}",
        "fonds pour la société civile Amérique latine Brésil {ano}",
    ],
    "internacional_alemao": [
        "Förderung Zivilgesellschaft Brasilien {ano}",
        "Ausschreibung NGO Brasilien Projekte {ano}",
        "Kleinprojekte Botschaft Brasilien {ano}",
    ],
    "internacional_italiano": ["bando ONG Brasile {ano}", "finanziamenti società civile Brasile {ano}"],
}
# 17/11/2026 (C-04): os temas que se combinam com as frases de cada língua (o sorteio fica diferente a cada missão)
TEMAS_LINGUA = {
    "internacional_ingles": ["culture", "education", "environment", "youth", "women", "community development", "human rights", "health",
                             "sport", "indigenous", "Central-West Brazil", "small grants"],
    "internacional_espanhol": ["cultura", "educación", "medio ambiente", "juventud", "mujeres", "comunidades", "derechos humanos", "salud"],
    "internacional_frances": ["culture", "éducation", "environnement", "jeunesse", "femmes", "communautés", "droits humains"],
    "internacional_alemao": ["Kultur", "Bildung", "Umwelt", "Jugend", "Frauen", "Gemeinden", "Menschenrechte", "Kleinprojekte"],
    "internacional_italiano": ["cultura", "educazione", "ambiente", "giovani", "donne", "comunità"],
}
OPERADORES_LINGUA = ['filetype:pdf', 'intitle:call', '"deadline"', '"apply"']

OPORT = re.compile(
    r"(?i)edital|regulamento|inscri[çc][õo]es|chamada|call for proposals|apply now|grant|convocatoria|patroc[ií]nio|doa[çc][ãa]o|"
    r"sele[çc][ãa]o de projetos|programa de apoio|investimento social|fondos?|appel à projets|ausschreibung|bando"
)
OSC = re.compile(
    r"(?i)\bosc\b|\bongs?\b|organiza[çc][õo]es? (da sociedade civil|sociais|sem fins)|associa[çc][õo]es|sociedade civil|nonprofit|non-profit|"
    r"\bngos?\b|sin fines de lucro|terceiro setor|projetos sociais|entidades|associations|zivilgesellschaft"
)
GOVERNO = re.compile(r"(?i)(\.gov\.br|\.leg\.br|\.jus\.br|\.mp\.br|\.def\.br|\.mil\.br|\.gov)$")
FORA = re.compile(
    r"(?i)(^|\.)(duckduckgo\.com|bing\.com|google\.[a-z.]+|wikipedia\.org|youtube\.com|facebook\.com|instagram\.com|linkedin\.com|"
    r"twitter\.com|x\.com|tiktok\.com|prosas\.com\.br|editaiscult\w*\.com\.br|catarse\.me|vakinha\.com\.br|"
    r"[\w-]+\.blogspot\.com(\.br)?|[\w-]+\.wordpress\.com|medium\.com|[\w-]+\.substack\.com|jusbrasil\.com\.br)$"
)
# (o blog e a plataforma de publicação divulgam editais de terceiros: não são a fonte; teste real de 22/10/2026)
# 10/12/2026 (verificação externa da fila inteira: 536 livros do Espião lidos no Chrome, 332 descartados, 12 válidos): o
# ruído que se repetiu — notícia e clipping como «link oficial» (R8), vaga de emprego, diretório de ONGs e produto financeiro.
# A página desses domínios divulga; a fonte é o site do financiador. Barrados ANTES da leitura (poupam a leitura e a vaga).
RUIDO_DOMINIO = re.compile(
    r"(?i)(^|\.)(uol\.com\.br|estadao\.com\.br|globo\.com|r7\.com|terra\.com\.br|abril\.com\.br|metropoles\.com|"
    r"correiobraziliense\.com\.br|atarde\.com\.br|conjur\.com\.br|migalhas\.com\.br|exame\.com|infomoney\.com\.br|cnnbrasil\.com\.br|"
    r"dw\.com|prnewswire\.com|gupy\.io|vagas\.com\.br|catho\.com\.br|indeed\.com|devnetjobs\.org|jovemaprendiz\.org|"
    r"kindora\.co|ongsbrasil\.com\.br|hellodarwin\.com|charityjournal\.\w+|ongnews\.\w+|notasocial\.\w+|ngoportal\.\w+|"
    r"cnpja\.com|licitado\.com\.br|labec\.group|enalimentos\.lat|"
    # 13/12/2026 (verificação externa no Chrome): dicionário, agregador de editais estrangeiros, revista e jornal como «link oficial»
    r"significados\.com\.br|subventia\.ai|lex\.com\.br|forbes\.com(?:\.br)?|bbc\.com|bbc\.co\.uk|brasildefato\.com\.br|"
    r"federalgrantsinfo\.\w+|developmentaid\.org|triple-funds\.\w+|"
    # 17/12/2026 (vereditos de 14/12 e expurgo de 14/12 no Chrome; replay: nenhum válido, encerrado ou arquivado barrado):
    # enciclopédia e dicionário, vaga de emprego e o portal de financiamento pago como «link oficial»
    r"grokipedia\.com|humanidades\.com|infopedia\.pt|vagas\.solides\.com\.br|solides\.jobs|usafundingapplications\.\w+|"
    # 20/12/2026 (verificação externa da fila inteira no Chrome, listas 1 a 8): arquivo de relação com investidores, banca de
    # concurso público, aceleradora, diário oficial espanhol, agenda de blog, subsídio habitacional chileno, relatório
    # anual e observatório de norma como «link oficial»
    r"mziq\.com|acheconcursos\.com\.br|pciconcursos\.com\.br|aprovaconcursos\.com\.br|qconcursos\.com|legalleconcursos\.com\.br|"
    r"folhadirigida\.com\.br|babele\.co|boe\.es|blogdoamarildo\.com\.br|asistentesocialvivienda\.cl|"
    r"bp-arquivos-fundos\.brasilprev\.com\.br|alimentacaoescolar\.org\.br|"
    # 20/12/2026 (listas 9 a 17 no Chrome): blog de turismo, curso preparatório e banca de concurso, oferta pública de valores,
    # editora de e-books, portal de conteúdo de saúde, fato relevante na bolsa, revista do petróleo, agregador e portal de
    # licitações, vitrine de patrocínio paga, credenciamento de imprensa de feira, treinamento de varejo e site comercial
    r"guiaviajarmelhor\.com\.br|estrategia\.com|grancursosonline\.com\.br|institutoaocp\.org\.br|ofertaspublicas\.xpi\.com\.br|"
    r"oikoseditora\.com\.br|oncoguia\.org\.br|siteempresas\.bovespa\.com\.br|tnpetroleo\.com\.br|querolicitacao\.com\.br|"
    r"portaldecompraspublicas\.com\.br|patrociniofacil\.com\.br|ibram-eventos\.com\.br|igainstitute\.com|lusabrasil\.com|"
    r"comunidades\.net|"
    # 21/12/2026 (17 livros da madrugada no Chrome): notícia portuguesa e orientação do plano de recuperação de Portugal
    r"sapo\.pt|recuperarportugal\.gov\.pt|"
    # 23/12/2026 (os livros novos de 22 e 23/12): consultoria que vende listas de editais, ingressos, vagas, jornal, evento já
    # feito, cópia de documentos e revista do setor automotivo
    r"impactfundingsolutions\.com|sympla\.com\.br|idealist\.org|poder360\.com\.br|emribeirao\.com|congressogife\.org\.br|"
    r"livrozilla\.com|autodata\.com\.br)$"
)
# o caminho de página que não é edital: blog, categoria, notícia, institucional, carreiras, investidores
RUIDO_CAMINHO = re.compile(
    r"(?i)^/(?:[^?#]*/)?(?:blog|category|categoria|tag|tags|author|autor|noticias?|news|imprensa|sala-de-imprensa|sobre|sobre-nos|"
    r"quem-somos|institucional|about|about-us|trabalhe-conosco|carreiras|careers|jobs|vagas|investidores|relacao-com-investidores|"
    r"funders|aprender|equipe|equipe-e-conselho|conheca(?:-[a-z0-9]+)*|arena|nossa-historia|governanca|"
    r"guide|guia|conteudos|juridico|listas|"  # 13/12/2026 (Chrome): guia, conteúdo, jurídico e lista não são edital
    r"openings|who-we-are|how-we-fund|relatorio[_-]anual|campanhas|clientes|"  # 17/12/2026 (Chrome): vaga, institucional,
    # relatório anual, campanha de doação e carteira de clientes não são edital
    r"banner|programme|lineup|page|"  # 20/12/2026 (Chrome): banner, programação de festival e página N da listagem
    r"grantees?|institutional-partners|ebooks|"  # 20/12/2026 (listas 9 a 17): perfil de donatário, parceiro e e-book
    r"contato|fale-conosco|como-ajudar|comunicacao|conselho-transparencia|legislacao-consolidada|"  # 23/12/2026: contato, doação, lei
    r"t|webinars?|webinarios?)(?:/|$)"  # 21/12/2026 (Chrome): página de etiqueta (/t/edital/) e de webinário
)
# 10/12/2026 (256 livros da fila): o arquivo antigo do WordPress (manual de 2022, edital de 2019) não é oportunidade de agora
ARQUIVO_ANTIGO = re.compile(r"(?i)/wp-content/uploads/(?:19\d\d|20[01]\d|202[0-4])/")
# o sinal de edital no próprio endereço, que mantém a notícia como pista (10/12/2026)
SINAL_NO_ENDERECO = re.compile(r"(?i)(inscri|edita|chamad|chamament|premi|selec|bolsa|fomento|patrocin|financiament|apoio-a-projet)")
DDL = """
CREATE TABLE IF NOT EXISTS espiao_familia (nome TEXT PRIMARY KEY, a REAL NOT NULL DEFAULT 1, b REAL NOT NULL DEFAULT 1, usos INTEGER NOT NULL DEFAULT 0,
  achados INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS espiao_consulta (texto TEXT PRIMARY KEY, familia TEXT, usos INTEGER NOT NULL DEFAULT 0,
    achados INTEGER NOT NULL DEFAULT 0, ultima TEXT);
CREATE TABLE IF NOT EXISTS espiao_missao (id INTEGER PRIMARY KEY, em TEXT NOT NULL, familia TEXT, consulta TEXT, resultados INTEGER, candidatos INTEGER,
  achados INTEGER, motivos TEXT, rotas TEXT, bloqueada INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS espiao_rota (nome TEXT PRIMARY KEY, descansa_ate TEXT);
"""


def familias(empresas: list[str]) -> dict[str, Callable[[random.Random, int], str | None]]:
    regiao = lambda r: r.choice(REGIOES)  # noqa: E731
    f: dict[str, Callable[[random.Random, int], str | None]] = {
        "setor_apoio_regiao": lambda r, a: f"{r.choice(SETORES)} {r.choice(APOIOS)} {regiao(r)} {a}",
        "publico_apoio_empresa": lambda r, a: f"empresa {r.choice(APOIOS)} {r.choice(PUBLICOS)} {regiao(r)} {a}",
        "operador_avancado": lambda r, a: (
            f"{r.choice(OPERADORES)} {r.choice(['instituto', 'fundação empresarial', 'empresa'])} {r.choice(PUBLICOS)} {regiao(r)} {a}"
        ),
        "rastro_de_patrocinio": lambda r, a: f'"patrocínio" "{r.choice(PUBLICOS)}" projeto {regiao(r)} "apoio" {a}',
        "nao_financeiro": lambda r, a: (
            f"{r.choice(['doação de computadores', 'doação de alimentos', 'cessão de espaço', 'voluntariado de funcionários', 'doação de móveis'])} "
            f"para ONGs empresa {regiao(r)} {a}"
        ),
        "internacional_financiador": lambda r, a: (
            f'"{r.choice(INTERNACIONAIS)}" {r.choice(["edital", "chamada", "call for proposals", "inscrições"])} {a}'
        ),
        "associacoes_goias_eventos": lambda r, a: (
            f"{r.choice(['festival', 'corrida beneficente', 'evento beneficente', 'projeto social'])} "
            f"{r.choice(['Goiânia', 'Goiás', 'Anápolis'])} patrocinadores {a}"
        ),
    }
    for nome, consultas in LINGUAS.items():
        # 17/11/2026 (C-04): por combinação — a frase-base com um tema e, às vezes, um operador (a mesma frase rodava 343 vezes)
        f[nome] = lambda r, a, c=consultas, n=nome: " ".join(x for x in (
            r.choice(c).format(ano=a), r.choice(TEMAS_LINGUA.get(n, [""]) + [""]), r.choice(OPERADORES_LINGUA + [""] * 3)) if x)
    if empresas:
        f["empresa_semente"] = lambda r, a: (
            f'"{r.choice(empresas)}" {r.choice(["instituto", "fundação", "patrocínio", "edital"])} projetos sociais {a}'
        )
    return f


from ...base.comandante.cartorio import peso_espiao  # noqa: E402


def _fator_real(con, familia: str) -> float:
    """06/11/2026: o fator real da família pelo último ciclo dos pilotos (1 sem ciclo)."""
    try:
        from ...base.cerebro.ciclo_pilotos import fator_familia
        return fator_familia(con, familia)
    except Exception:  # noqa: BLE001 — sem o Cérebro do ciclo, o sorteio segue como antes
        return 1.0


# 14/11/2026 (R55, C19): o título de uma listagem (o mesmo critério do portão de entrada)
LISTAGEM = re.compile(r"(?i)^\s*(?:convocat[óo]rias|editais|oportunidades|chamadas|programas|portal de (?:projetos|editais|oportunidades))\b")

FORA_DO_AR_MIN = 360   # 17/11/2026 (C-05): a rota fora do ar é tentada uma vez por turno (6 h)


# 17/11/2026 (C-07): o tipo do objetivo → a família do Espião (o aprendizado do Comandante continua por família)
TIPO_FAMILIA = {"empresa do cadastro": "empresa_semente", "financiador conhecido": "rastro_de_patrocinio",
                "institutos e fundações do Brasil": "publico_apoio_empresa", "estatais e bancos públicos": "publico_apoio_empresa",
                "financiadores internacionais": "internacional_financiador", "município de Goiás": "setor_apoio_regiao",
                "outros estados": "setor_apoio_regiao", "prêmios": "operador_avancado", "edital nomeado": "operador_avancado"}
TIPO_NA_EPOCA = "edição na época"       # 23/12/2026: o objetivo que a previsão cria (eldorado/base/analise/programas.py)
TIPO_FAMILIA[TIPO_NA_EPOCA] = "operador_avancado"
# 31/12/2026 (parecer do Espião): três tipos da fila não tinham família e só voavam por acaso (38 das 40 distribuidoras de energia
# nunca foram buscadas; as cooperativas e as embaixadas, uma vez cada uma, com 3 achados em 10 missões contra 1 em 10 na média)
TIPO_FAMILIA |= {"distribuidoras de energia": "publico_apoio_empresa", "cooperativas, conselhos e entidades de classe": "publico_apoio_empresa",
                 "embaixadas e cooperação": "internacional_financiador"}

# 17/11/2026 (C-20, parte 3): os objetivos de empresa — o achado leva a empresa como financiador e o vínculo empresa–livro a liga
TIPOS_EMPRESARIAIS = ("empresa do cadastro", "institutos e fundações do Brasil", "estatais e bancos públicos")

# 31/12/2026 (validação das 5h): a empresa do objetivo é a que se PROCUROU, não a que a página traz. A busca por «Mare Cimento»
# achou as Redes da Maré, a por «Ceará Diesel» a Casa do Zezinho, e a empresa entrava como financiadora do livro, com o vínculo
# e a posição no ranking. A empresa só é o financiador se a página a nomeia; senão o órgão fica em branco, para o Cartório achar.
_FIM_DO_NOME = re.compile(r"\b(s\s?/\s?a|s\.\s?a\b\.?|sa|ltda|eireli|epp|me|cia|companhia|com[ée]rcio|com\.|ind[úu]stria|importa[çc][ãa]o|"
                          r"exporta[çc][ãa]o|opera[çc][õo]es|sociedade)(?=\W|$)|\s[-–—|]\s", re.I)
_VAZIAS_DO_NOME = {"do", "da", "de", "dos", "das", "e", "o", "a", "os", "as", "grupo"}


def _plano(t: str | None) -> str:
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def pagina_nomeia(empresa: str | None, titulo: str | None, url: str | None, texto: str | None) -> bool:
    """A página nomeia a empresa: o nome próprio inteiro (sem o tipo societário), no título, no endereço ou no texto. O nome de
    uma palavra só («Rios», «Vetor») é também palavra comum: no texto, só conta escrito com maiúscula e repetido."""
    nomes = [n for n in re.split(r"[()]", str(empresa or "")) if n.strip()]
    casa = {p.replace("-", "") for p in (urlsplit(str(url or "")).hostname or "").lower().split(".")}
    for nome in nomes:
        corte = _FIM_DO_NOME.search(nome.strip(), 1)
        palavras = [p for p in _plano(nome.strip()[: corte.start()] if corte else nome).split() if p not in _VAZIAS_DO_NOME]
        if len(palavras) > 1 and palavras[-1] == "brasil" and palavras[-2] != "banco":     # «Voltalia Energia do Brasil»
            palavras.pop()
        if not palavras:
            continue
        frase = r"\b" + r"(?: (?:do|da|de|dos|das|e))? ".join(map(re.escape, palavras)) + r"\b"
        if re.search(frase, _plano(titulo)) or len("".join(palavras)) >= 5 and "".join(palavras) in casa:
            return True
        if len(palavras) > 1 and re.search(frase, _plano(texto)):
            return True
        if len(palavras) == 1:
            proprio = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
            p = re.escape(palavras[0])
            if len(re.findall(rf"\b(?:{p.capitalize()}|{p.upper()})\b", proprio)) >= 3:
                return True
    return False

# C-05 de 23/11 (25/11/2026, P-02): a memória do voo. O Espião é recriado a cada missão e o uso do objetivo e da consulta
# só chega ao Cérebro quando a passagem aplica os eventos — enquanto isso o «menos usado» era sempre o mesmo (a mesma
# consulta 40 vezes em 2 h 30; «Fundação Walmart» 19 vezes; 56% de consultas diferentes). A memória é do processo (não é
# banco: a gravação continua só por evento, R35) e vale junto com os 3 dias do Cérebro.
_VOO_TRAVA = threading.Lock()
VOO: dict[str, dict[str, set[str]]] = {}   # o Cérebro (o arquivo) → os objetivos e as consultas usados neste voo


def _voo(chave: str) -> dict[str, set[str]]:
    return VOO.setdefault(chave, {"objetivos": set(), "consultas": set()})


def lembrar_no_voo(chave: str, objetivo: str | None, consulta: str | None) -> None:
    with _VOO_TRAVA:
        if objetivo:
            _voo(chave)["objetivos"].add(str(objetivo))
        if consulta:
            _voo(chave)["consultas"].add(_normal(consulta))


def _normal(q: str) -> str:
    return re.sub(r"\s+", " ", str(q or "")).strip().lower()


# 31/12/2026 (parecer do Espião): a memória dos endereços ABERTOS e recusados (66.624 páginas em dezembro, 37.431 delas em missões
# de consulta repetida). Fica no Cérebro por evento, uma linha por missão com os resumos dos links (o mesmo «espiao-…» do achado),
# e sai sozinha com a retenção de 30 dias. O endereço que pode abrir edital a qualquer hora (a página inicial, a listagem, o que
# fala de edital no próprio endereço) volta a ser aberto depois de 7 dias; a página que não abriu não entra (a falha é do momento),
# e a que abriu sem conteúdo (casca de JavaScript, verificação de robô, só o aviso de cookies) é como a que não abriu.
MARCA_RECUSADOS = "espiao:recusados"
RECUSA_DIAS, RECUSA_CURTA_DIAS = 30, 7
MOTIVO_RECUSADO = "já aberta e recusada nos últimos dias"
MOTIVO_FRIO = "deixada para o fim da fila (domínio que o Claude só descartou)"
MOTIVO_PORTUGAL = "página de Portugal que não fala do Brasil"
EVIDENCIA_MAXIMA, CHANCE_IGUAL = 100.0, 0.05   # o sorteio da família: o teto do peso da evidência e o mínimo de cada uma
CHANCE_FRIO = 0.10                      # o jeito de perguntar que rende pouco ainda é tentado 1 vez em 10, para continuar medido
# 31/12/2026 (lição do Claude, R3): o apoio português (Santa Casa de Lisboa, Gulbenkian, BPI) exige sede em Portugal, e a língua engana
# os outros filtros. A página .pt que fala do Brasil ou dos países de língua portuguesa segue («Brasileiros podem concorrer»)
FALA_DO_BRASIL = re.compile(r"(?i)\bbra[sz]il|luso-brasileir|\bcplp\b|\bpalop\b|pa[íi]ses de (?:l[íi]ngua|express[ãa]o) portuguesa|ibero-?america|"
                            r"am[ée]rica latina|qualquer (?:pa[íi]s|nacionalidade)|latin america|worldwide")


def ident(url: str) -> str:
    return f"espiao-{hashlib.sha1(url.encode()).hexdigest()[:12]}"


# 31/12/2026 (a revisão dos filtros): a página permanente em que o edital abre sem mudar de endereço. Dos 74 achados que o Claude deu como
# válidos ou abertos, 32 ficariam 30 dias sem ser reabertos («/envie-seu-projeto», «/doacoes», «/troco-solidario», «selecao.simbi.social»)
PAGINA_PERMANENTE = re.compile(
    r"(?i)(program|projet|doa[cr]|donat|investimento|responsabilidade|sustentabilidade|solidari|social|apoi|parceri|incentiv|institut|assistencia|"
    r"recurso|desenvolvimento|curadoria|oportunidad|regulament|mecenat|convocat|subven|particip(?:ar|e\b)|grant|funding|sponsor|opportunit|"
    r"\b(?:apply|funds?|calls?|aid|esg|home|inicio|index|pt|en|es|pt-br)\b)")
HOST_DE_EDITAL = re.compile(r"(?i)(edita(?:l|is)|patrocin|selecao|premio|fomento|chamada|grant|funds?\b|fundinn|embassy|embaixada)")
# a notícia e o artigo com a data no endereço (/2026/02/…) não mudam: a espera longa é deles
ARTIGO = re.compile(r"(?i)(?:^|/)(?:(?:19|20)\d\d/\d{1,2}/|(?:noticias?|materias?|news|blog|artigos?)(?:/|\.\w+\?))")
JA_GANHOU = re.compile(r"(?i)\b(?:ganh|venc|conquist)\w+-(?:\w+-){0,3}premi")            # «projeto-social-ganha-premio»: a notícia de quem já recebeu


def recusa_curta(url: str, titulo: str = "") -> bool:
    partes = urlsplit(url)
    caminho = partes.path.strip("/")
    if not caminho or LISTAGEM.search(titulo or ""):
        return True
    # a página pedida pelo parâmetro («conteudo.php?id=programa-amigo»); a marca de campanha (utm_…) não diz qual é a página
    if pedido := " ".join(v for k, v in parse_qsl(partes.query) if not k.startswith("utm_")):
        caminho += f"?{pedido}"
    artigo = ARTIGO.search(caminho)
    if SINAL_NO_ENDERECO.search(caminho):
        return not (artigo and JA_GANHOU.search(caminho))
    return not artigo and bool(PAGINA_PERMANENTE.search(caminho) or HOST_DE_EDITAL.search(partes.hostname or ""))


# 31/12/2026: o que a página tem de texto para valer como lida (sem as frases do aviso de cookies ou de privacidade, nem o «Carregando...»).
# A palavra «captcha» no rodapé de uma página comprida é comum: a marca de bloqueio só vale na página curta (a mesma medida da escada de acesso)
TEXTO_UTIL = 400
AVISO = re.compile(r"(?i)cookie|privacidade|continuar navegando|dados pessoais|\blgpd\b|^\W*(?:(?:carregando|loading|aguarde)\W*)+$")
CASCA = re.compile(r"(?i)(?:enable|requires?|activate|turn on|without|habilit\w+|ativ[ae]\w*|necess\w+|precisa\w*|sem)\W+(?:\w+\W+){0,4}?java ?script|"
                   r"java ?script (?:is |est[áa] )?(?:disabled|required|desabilitado|desativado)|n[ãa]o (?:sou|[ée]) um rob[ôo]|verifica[çc][ãa]o humana|"
                   r"request rejected")


def sem_conteudo(titulo: str | None, texto: str | None) -> bool:
    """A página que abriu sem trazer o que ler: a recusa dela não ensina nada, e o edital pode estar atrás da casca."""
    from ..acesso.escada import LETRAS_DE_PAGINA, SINAIS_BLOQUEIO
    frases = [f for f in re.split(r"[.!?\n]", texto or "") if not AVISO.search(f)]
    util = " ".join(" ".join(frases).split())
    if len(util) < TEXTO_UTIL:
        return True
    tudo = f"{titulo or ''} {util}"
    return len(util) < LETRAS_DE_PAGINA and bool(CASCA.search(tudo) or SINAIS_BLOQUEIO.search(tudo.encode()))


def de_portugal(url: str, texto: str) -> bool:
    return (urlsplit(url).hostname or "").lower().endswith(".pt") and not FALA_DO_BRASIL.search(texto or "")


def _fonte_propria(url: str) -> bool:
    """31/12/2026: o documento lido no jornal ou no agregador conhecido não é o «documento oficial» (440 achados saíam com o selo)."""
    from ...base.cartorio.origem import eh_republicador
    return not eh_republicador(url)


class Espiao:
    def __init__(
        self,
        estado: str | Path,
        consultar: Callable[[str], tuple[list, list[str]]],
        ler: Callable[[str], tuple[str, str] | None],
        vigiados: set[str] | None = None,
        conhecidos: set[str] | None = None,
        empresas: list[str] | None = None,
        rnd: random.Random | None = None,
        descanso_h: float = 2.0,
        diario=None,
        abrir_listagem: Callable[[str], list[str]] | None = None,
    ):
        from ...banco.cerebro_db.esquema import abrir  # dentro do Cérebro (as tabelas espiao_* são da versão 2)
        self.con = abrir(estado)
        self._chave_voo = str(Path(estado).resolve()) if not str(estado).startswith(":") else f"mem-{id(self)}"
        self.con.row_factory = None
        self.con.isolation_level = ""                         # as transações explícitas do Espião (commit) seguem valendo
        self.consultar, self.ler = consultar, self._protegida(ler)
        self.vigiados, self.conhecidos = vigiados or set(), conhecidos or set()
        self.fams = familias(empresas or [])
        self.rnd = rnd or random.Random()
        self.descanso_h = descanso_h
        self.abrir_listagem = abrir_listagem   # R55 (C19): os editais de uma listagem (os links dos documentos e das plataformas)
        # o aprendizado do Espião vai ao Cérebro PELOS EVENTOS (24/10/2026: ele gravava direto no arquivo, e a sala, que lê o
        # repositório e os eventos, nunca via as missões: o alarme "Missões do Espião em 24 h" ficava aceso); sem diário
        # (os testes), grava direto
        self.diario = diario
        # 14/11/2026 (R55, C6): a memória das entregas — o achado do Espião tem identificador fixo por endereço («espiao-» +
        # o resumo do link); o endereço que a Pertinência barrou nos últimos 30 dias não volta (10.740 entregas de 660 páginas)
        try:
            desde = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            self.barrados = {r for (r,) in self.con.execute(
                "SELECT referencia FROM decisao_pertinencia WHERE referencia LIKE 'espiao-%' AND em >= ? "
                "AND lower(decisao) NOT IN ('aceito', 'aceita', 'aceitar', 'pertinente', 'manter')", (desde,))}
        except sqlite3.Error:
            self.barrados = set()
        self.recusados = self._memoria_dos_recusados()
        self._novas_recusas: dict[str, list[str]] = {"l": [], "c": []}
        # 31/12/2026: o que o último ciclo mediu pelo destino dos livros (R57) e os domínios que o Claude só descartou
        from ...base.cerebro.aprendizado import dominios_frios
        from ...base.cerebro.ciclo_pilotos import ultimo
        orient = ultimo(self.con, "espiao")[1]
        self.destino_familia, self.moldes_frios = orient.get("destino") or {}, orient.get("moldes_frios") or {}
        self.frios = dominios_frios(self.con)
        from ...base.comandante.descartes import ruido as _ruido
        self.ruido = _ruido(self.con)                             # K3 (R57): a lista de ruído do crivo
        existentes = {r[0] for r in self.con.execute("SELECT nome FROM espiao_familia")}
        for f in self.fams:
            if f not in existentes:
                self._gravar("espiao.familia", {"nome": f, "a": 1.0, "b": 1.0, "usos": 0, "achados": 0},
                             "INSERT OR IGNORE INTO espiao_familia(nome) VALUES (?)", (f,))
        self.con.commit()

    def _gravar(self, tipo: str, dados: dict, sql: str, args: tuple) -> None:
        if self.diario is not None:
            self.diario.emitir(tipo, "espiao", dados)
        else:
            self.con.execute(sql, args)

    # ------------------------------------------------------------------ a memória dos endereços recusados (31/12/2026)
    def _memoria_dos_recusados(self) -> set[str]:
        agora_ = datetime.now(timezone.utc)
        curta = (agora_ - timedelta(days=RECUSA_CURTA_DIAS)).isoformat()
        saida: set[str] = set()
        try:
            for em, motivo in self.con.execute("SELECT em, motivo FROM medicao WHERE marcador = ? AND nivel = 'componente' AND em >= ?",
                                               (MARCA_RECUSADOS, (agora_ - timedelta(days=RECUSA_DIAS)).isoformat())):
                d = json.loads(motivo or "{}")
                saida.update(d.get("l") or [])
                if em >= curta:
                    saida.update(d.get("c") or [])
        except (sqlite3.Error, ValueError, AttributeError):
            pass
        with _VOO_TRAVA:                                # mais as deste voo, que ainda não foram aplicadas ao Cérebro
            return saida | _voo(self._chave_voo).setdefault("recusados", set())

    def _recusar(self, url: str, titulo: str, texto: str) -> None:
        if sem_conteudo(titulo, texto):
            return
        i = ident(url).removeprefix("espiao-")
        if i in self.recusados:
            return
        self.recusados.add(i)
        self._novas_recusas["c" if recusa_curta(url, titulo) else "l"].append(i)

    def _gravar_recusas(self, em: str) -> None:
        novas, self._novas_recusas = self._novas_recusas, {"l": [], "c": []}
        if not (novas["l"] or novas["c"]):
            return
        with _VOO_TRAVA:
            _voo(self._chave_voo).setdefault("recusados", set()).update(novas["l"] + novas["c"])
        dados = {"marcador": MARCA_RECUSADOS, "nivel": "componente", "em": em, "valor": len(novas["l"]) + len(novas["c"]),
                 "motivo": json.dumps({k: v for k, v in novas.items() if v}, separators=(",", ":"))}
        self._gravar("medicao.registrada", dados, "INSERT OR REPLACE INTO medicao(marcador, nivel, em, valor, motivo) VALUES (?,?,?,?,?)",
                     tuple(dados.values()))

    def _frio(self, url: str) -> bool:
        return (urlsplit(url).hostname or "").lower().removeprefix("www.") in self.frios

    def consultas_uteis(self, obj: dict, novas: list[str], opcoes: list[str]) -> list[str]:
        """31/12/2026: de um objetivo, as consultas que valem a missão. Sai a busca dentro de um site que o próprio Espião recusa
        (governo ou já vigiado: 819 missões em dezembro, tudo recusado sem ler) e, quando há outro jeito de perguntar, sai o que rende
        menos da metade dos outros pelo destino dos livros («edições anteriores vencedores»: 1.403 missões, nenhum livro no Farol)."""
        def recusada(q: str) -> bool:
            m = re.match(r"site:([\w.-]+)", q)
            return bool(m) and not self.fora_dos_motores(f"https://{m.group(1)}/edital")[0]
        if not all(recusada(q) for q in opcoes):          # o objetivo que só tem essa pergunta continua com ela
            novas = [q for q in novas if not recusada(q)]
        frios = set(self.moldes_frios.get(obj["tipo"]) or [])
        if not frios or not novas:
            return novas
        from ...base.cerebro.ciclo_pilotos import molde
        if self.rnd.random() < CHANCE_FRIO or all(molde(q) in frios for q in opcoes):
            return novas
        return [q for q in novas if molde(q) not in frios]

    # ------------------------------------------------------------------ a escolha (Thompson) e o bloqueio
    def bloqueado(self) -> bool:
        """Todas as rotas de busca GERAL descansando (R55, C5): não há missão de busca possível agora."""
        from ..descoberta.metabusca import ROTAS_GERAIS
        agora_ = datetime.now(timezone.utc).isoformat()
        rotas = dict(self.con.execute("SELECT nome, descansa_ate FROM espiao_rota"))
        return not any((rotas.get(r) or "") <= agora_ for r in ROTAS_GERAIS)

    RECENTE_DIAS = 3

    def _protegida(self, ler):
        """23/11/2026 (C-07): o erro de um leitor nunca encerra o voo — a pista vira «página não lida», o voo segue e o erro
        é contado na missão, com o tipo (o leitor de áudio derrubou o voo três vezes em seis minutos em 22/11)."""
        self.erros_leitura: dict[str, int] = {}

        def ler_protegido(url):
            try:
                return ler(url)
            except Exception as e:  # noqa: BLE001
                k = f"erro do leitor ({type(e).__name__}: {str(e)[:60]})"
                self.erros_leitura[k] = self.erros_leitura.get(k, 0) + 1
                return None
        return ler_protegido

    def fora_do_ar(self, rota: str) -> bool:
        """17/11/2026 (C-05): a rota que não respondeu nenhuma vez em 24 h, com 5 falhas ou mais, está fora do ar — a metabusca é
        recriada a cada missão e o descanso crescente nunca crescia (as rotas mortas eram tentadas a cada 2 minutos)."""
        desde = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
        resp = falhas = 0
        try:
            for (rotas,) in self.con.execute("SELECT rotas FROM espiao_missao WHERE em >= ?", (desde,)):
                for linha in json.loads(rotas or "[]"):
                    if linha.split(":")[0] != rota:
                        continue
                    # 31/12/2026: «0 pista(s)» não é resposta que sirva — o Marginalia (953 falhas em 4 dias, nenhuma pista) e o
                    # DuckDuckGo (336 esperas até o limite de tempo, nenhuma pista) eram tentados a cada missão por causa dela
                    resp += bool(re.search(r": [1-9]\d* pista", linha))
                    falhas += "falhou" in linha
        except (sqlite3.Error, ValueError):
            return False
        return resp == 0 and falhas >= 5

    def _recentes(self) -> set[str]:
        """17/11/2026 (C-04, R55 «a busca é diferente a cada tentativa»): as consultas usadas nos últimos RECENTE_DIAS dias."""
        desde = (datetime.now(timezone.utc) - timedelta(days=self.RECENTE_DIAS)).isoformat()
        try:
            banco = {q for (q,) in self.con.execute("SELECT texto FROM espiao_consulta WHERE ultima >= ?", (desde,))}
        except sqlite3.Error:
            banco = set()
        with _VOO_TRAVA:                               # C-05 (25/11/2026): mais as consultas deste voo, ainda sem aplicar
            voo = set(_voo(self._chave_voo)["consultas"])
        return banco | voo | {_normal(q) for q in banco}

    def _crenca(self, familia: str, a: float, b: float) -> tuple[float, float]:
        """31/12/2026 (R57): a crença da família é o destino final dos livros dela (a mesma conta do Comandante), medida no último ciclo;
        sem ciclo, a da missão que achou página (era só esta: as cinco famílias mais usadas ficavam iguais, de 10% a 12%)."""
        d = self.destino_familia.get(familia)
        if d:
            # 31/12/2026 (a revisão dos filtros): a proporção fica, o peso da evidência não passa de 100 missões. Com as contagens inteiras
            # (6.653 erros), o sorteio virava quase fixo: em 5.000, o rastro de patrocínio levava 4.992 e as associações de Goiás, nenhuma
            certo, errado = float(d[0]), float(d[1])
            escala = min(1.0, EVIDENCIA_MAXIMA / max(certo + errado, 1.0))
            a, b = 1.0 + certo * escala, 1.0 + errado * escala
        return max(0.1, a), max(0.1, b)

    def escolher(self) -> tuple[str, str]:
        if getattr(self, "preferida", None) in self.fams:                        # a família escolhida pelo Comandante (25/10/2026)
            ano = date.today().year
            ruins = {q for (q,) in self.con.execute("SELECT texto FROM espiao_consulta WHERE usos >= 3 AND achados = 0")} | self._recentes()
            for _ in range(6):
                q = self.fams[self.preferida](self.rnd, ano)
                if q and q not in ruins and _normal(q) not in ruins:
                    return self.preferida, re.sub(r"\s+", " ", q).strip()
        ruins = {q for (q,) in self.con.execute("SELECT texto FROM espiao_consulta WHERE usos >= 3 AND achados = 0")} | self._recentes()
        sorteio = sorted(
            (
                (self.rnd.betavariate(*self._crenca(f, a, b)) * peso_espiao(f) * _fator_real(self.con, f), f)   # 06/11: o fator real
                for f, a, b in self.con.execute("SELECT nome, a, b FROM espiao_familia")
                if f in self.fams
            ),
            reverse=True,
        )
        # 31/12/2026: o mínimo de cada família — 1 sorteio em 20 é igual para todas, sem olhar a crença (a que rende pouco continua medida)
        if sorteio and self.rnd.random() < CHANCE_IGUAL:
            sorteio.insert(0, self.rnd.choice(sorted(sorteio)))
        ano = date.today().year
        for _p, f in sorteio:
            for _ in range(6):
                q = self.fams[f](self.rnd, ano)
                if q and q not in ruins:
                    return f, re.sub(r"\s+", " ", q).strip()
        return "setor_apoio_regiao", self.fams["setor_apoio_regiao"](self.rnd, ano) or ""

    def fora_dos_motores(self, url: str) -> tuple[bool, str]:
        h = (urlsplit(url).hostname or "").lower().removeprefix("www.")
        if not h or not url.startswith("http"):
            return False, "sem endereço"
        if GOVERNO.search(h):
            return False, "domínio de governo (território dos motores)"
        if FORA.search(h):
            return False, "buscador, agregador ou rede social"
        caminho = urlsplit(url).path or "/"
        # 10/12/2026 (Chrome): a notícia que ANUNCIA um edital aberto ainda é pista (Isabel Salgado, L'Oréal, Brasil Sustentável
        # vieram de jornais); só a notícia, a vaga e o diretório sem sinal de edital no endereço saem
        sinal = SINAL_NO_ENDERECO.search(caminho)
        if (RUIDO_DOMINIO.search(h) or h.startswith(("ri.", "investidores."))) and not sinal:
            return False, "notícia, vaga ou diretório (ruído medido no Chrome)"
        if ARQUIVO_ANTIGO.search(caminho):
            return False, "arquivo antigo do site, de ano anterior (ruído medido no Chrome)"
        if RUIDO_CAMINHO.search(caminho) and not sinal:
            return False, "página de blog, notícia, institucional ou carreiras (ruído medido no Chrome)"
        if h in self.vigiados:
            return False, "já vigiado por um motor"
        if h in self.ruido:                                    # K3 (R57): o domínio de ruído (20+ descartes, menos de 5% úteis)
            return False, "domínio de ruído (os descartes do Comandante)"
        if url.rstrip("/") in self.conhecidos:
            return False, "já está na Biblioteca"
        return True, ""

    # ------------------------------------------------------------------ uma missão
    def proximo_objetivo(self, familia: str | None = None) -> dict | None:
        """17/11/2026 (C-07, R57 «toda missão tem um objetivo com nome»): o próximo objetivo da fila — o MENOS USADO e, entre
        eles, a maior prioridade e o tentado há mais tempo (o rodízio percorre os 10.300 sem repetir a mesma busca, C-04); da
        família que o Comandante escolheu, quando houver. 23/12/2026: antes do rodízio, o programa que está na época de abrir
        (previsao.py), uma vez por semana cada um — o rodízio só voltava a ele por acaso."""
        try:
            with _VOO_TRAVA:
                do_voo = _voo(self._chave_voo)["objetivos"]
                epoca = next((r for r in self.con.execute("SELECT id, tipo, alvo, consultas, usos, achados FROM espiao_objetivo WHERE tipo = ? "
                                                          "AND usos = 0 ORDER BY id DESC LIMIT 400", (TIPO_NA_EPOCA,)) if r[0] not in do_voo), None)
            if epoca is not None:
                return {"id": epoca[0], "tipo": epoca[1], "alvo": epoca[2], "consultas": json.loads(epoca[3] or "[]"), "usos": 0, "achados": epoca[5] or 0}
            tipos = [t for t, f in TIPO_FAMILIA.items() if f == familia] if familia else []
            with _VOO_TRAVA:
                usados = sorted(_voo(self._chave_voo)["objetivos"])
            conds, args = ["tipo <> ?"], [TIPO_NA_EPOCA, *tipos]              # a busca da época vale na semana dela, fora do rodízio
            if tipos:
                conds.append(f"tipo IN ({','.join('?' * len(tipos))})")
            if usados:                                # C-05 (25/11/2026): nunca o objetivo já usado neste voo
                conds.append(f"id NOT IN ({','.join('?' * len(usados))})")
                args += usados
            filtro = (" WHERE " + " AND ".join(conds)) if conds else ""
            r = self.con.execute(f"SELECT id, tipo, alvo, consultas, usos, achados FROM espiao_objetivo{filtro} "
                                 "ORDER BY usos, prioridade, COALESCE(ultima, '') LIMIT 1", args).fetchone()   # rodízio: o menos usado
            if r is None and tipos:
                return self.proximo_objetivo(None)    # a família sem objetivo novo: troca de família, não repete
        except sqlite3.Error:                         # o Cérebro antes da versão 13: sem fila
            return None
        if r is None:
            return None
        return {"id": r[0], "tipo": r[1], "alvo": r[2], "consultas": json.loads(r[3] or "[]"), "usos": r[4] or 0, "achados": r[5] or 0}

    def missao(self) -> dict[str, Any]:
        # C-05 de 23/11 (25/11/2026): o objetivo e a consulta deste voo não se repetem — o objetivo sem consulta nova é
        # deixado e vem o seguinte (até 20); sem nenhum, a escolha pela família (que também exclui as do voo)
        recentes = self._recentes()
        fam = q = None
        obj = None
        for _ in range(20):
            obj = self.proximo_objetivo(getattr(self, "preferida", None))
            if not obj or not obj["consultas"]:
                obj = None
                break
            lembrar_no_voo(self._chave_voo, obj["id"], None)
            # 23/12/2026: de outubro em diante, também o ano que vem (o edital «2027» abre em novembro e dezembro de 2026)
            anos = [date.today().year] + ([date.today().year + 1] if date.today().month >= 10 else [])
            opcoes = [re.sub(r"\s+", " ", c.replace("{ano}", str(a))).strip() for c in obj["consultas"] for a in (anos if "{ano}" in c else anos[:1])]
            novas = self.consultas_uteis(obj, [c for c in opcoes if c not in recentes and _normal(c) not in recentes], opcoes)
            if novas:
                fam, q = TIPO_FAMILIA.get(obj["tipo"], "setor_apoio_regiao"), self.rnd.choice(novas)
                break
            obj = None
        if q is None:
            fam, q = self.escolher()
        lembrar_no_voo(self._chave_voo, None, q)
        pistas, relato = self.consultar(q)
        for linha in relato:  # o descanso das rotas vale entre as execuções
            # 14/11/2026 (R55, C1): só a linha «falhou» grava o descanso, com os minutos que a metabusca calculou (2 a 60; o
            # SearXNG, 1) — a linha «descansando» regravava 2 h a cada missão e a rota nunca voltava (79.054 eventos)
            m_falha = re.match(r"([^:]+): falhou .*?descansa (\d+) min", linha)
            if m_falha:
                minutos = max(1, int(m_falha.group(2)))
                if self.fora_do_ar(m_falha.group(1)):            # C-05: sem resposta em 24 h — uma tentativa por turno
                    minutos = max(minutos, FORA_DO_AR_MIN)
                ate = (datetime.now(timezone.utc) + timedelta(minutes=minutos)).isoformat()
                self._gravar("espiao.rota", {"nome": m_falha.group(1), "descansa_ate": ate}, "INSERT OR REPLACE INTO espiao_rota VALUES (?, ?)",
                             (m_falha.group(1), ate))
        motivos: dict[str, int] = {}
        achados: list[Achado] = []
        candidatos = lidas = 0
        # 31/12/2026 (as lições do Claude em uso): a pista do domínio que ele só descartou é aberta por último — nunca barrada
        if any(self._frio(p.link) for p in pistas):
            pistas = sorted(pistas, key=lambda p: self._frio(p.link))
            motivos[MOTIVO_FRIO] = sum(self._frio(p.link) for p in pistas)
        for p in pistas:
            if lidas >= 8:                              # 24/12/2026: a vaga é da página aberta; a pista recusada sem ler não a gasta
                break
            ok, porque = self.fora_dos_motores(p.link)
            if not ok:
                motivos[porque] = motivos.get(porque, 0) + 1
                continue
            if ident(p.link) in self.barrados:   # C6
                motivos["barrada pela Pertinência nos últimos 30 dias"] = motivos.get("barrada pela Pertinência nos últimos 30 dias", 0) + 1
                continue
            if ident(p.link).removeprefix("espiao-") in self.recusados:     # 31/12/2026: não abre de novo, e a vaga fica para outra
                motivos[MOTIVO_RECUSADO] = motivos.get(MOTIVO_RECUSADO, 0) + 1
                continue
            lidas += 1
            lido = self.ler(p.link)
            if not lido:
                motivos["página não lida"] = motivos.get("página não lida", 0) + 1
                continue
            titulo, texto = lido
            # 14/11/2026 (R55, C19): a listagem é aberta — cada edital entra separado (a Pertinência barrava 7.958 listagens)
            if self.abrir_listagem and LISTAGEM.search(titulo or p.titulo or ""):
                try:
                    filhos = [u for u in self.abrir_listagem(p.link) if u.rstrip("/") != p.link.rstrip("/")][:5]
                except Exception:  # noqa: BLE001 — a listagem que não abre segue como página comum (registrado)
                    filhos = []
                motivos["listagem aberta"] = motivos.get("listagem aberta", 0) + 1
                for u in filhos:
                    ok2, porque2 = self.fora_dos_motores(u)
                    aid = ident(u)
                    if not ok2 or aid in self.barrados:
                        chave = porque2 or "barrada pela Pertinência nos últimos 30 dias"
                        motivos[chave] = motivos.get(chave, 0) + 1
                        continue
                    if aid.removeprefix("espiao-") in self.recusados:
                        motivos[MOTIVO_RECUSADO] = motivos.get(MOTIVO_RECUSADO, 0) + 1
                        continue
                    lido2 = self.ler(u)
                    if lido2 and de_portugal(u, f"{lido2[0]} {lido2[1]}"):
                        motivos[MOTIVO_PORTUGAL] = motivos.get(MOTIVO_PORTUGAL, 0) + 1
                        self._recusar(u, *lido2)
                        continue
                    if not lido2 or not (OPORT.search(f"{lido2[0]} {lido2[1][:6000]}") and OSC.search(f"{lido2[0]} {lido2[1][:6000]}")):
                        if lido2:
                            self._recusar(u, *lido2)
                        continue
                    velha = pagina_passada.conferir(lido2[0], u, lido2[1])          # 22/12/2026: a página velha ou de resultado não vira livro
                    if velha:
                        motivos[velha] = motivos.get(velha, 0) + 1
                        self._recusar(u, *lido2)
                        continue
                    candidatos += 1
                    h2 = urlsplit(u).hostname or ""
                    achados.append(Achado(id=aid, motor="espiao", encontrado_em=date.today().isoformat(), link_divulgacao=p.link, link_oficial=u,
                                          titulo=(lido2[0] or h2)[:200], dados={"familia": fam, "consulta": q, "dominio": h2,
                                                                                "origem": "missão do piloto Espião (edital de uma listagem)"},
                                          documento={"url": u, "sha256": __import__("hashlib").sha256(lido2[1].encode()).hexdigest(), "tipo": "html",
                                                     "leitor": "espiao", "oficial": _fonte_propria(u), "paginas": [lido2[1]]}))
                    self.conhecidos.add(u.rstrip("/"))
                continue
            base = f"{p.titulo} {titulo} {texto[:6000]}"
            if not (OPORT.search(base) and OSC.search(base)):
                motivos["sem sinal de oportunidade para OSC"] = motivos.get("sem sinal de oportunidade para OSC", 0) + 1
                self._recusar(p.link, titulo, texto)
                continue
            velha = pagina_passada.conferir(titulo or p.titulo or "", p.link, texto)     # 22/12/2026 (auditoria)
            if not velha and de_portugal(p.link, f"{titulo} {texto}"):
                velha = MOTIVO_PORTUGAL
            if velha:
                motivos[velha] = motivos.get(velha, 0) + 1
                self._recusar(p.link, titulo, texto)
                continue
            candidatos += 1
            h = urlsplit(p.link).hostname or ""
            achados.append(
                Achado(
                    id=ident(p.link),
                    motor="espiao",
                    encontrado_em=date.today().isoformat(),
                    link_divulgacao=p.link,
                    link_oficial=p.link,
                    titulo=(titulo or p.titulo or h)[:200],
                    dados={"familia": fam, "consulta": q, "dominio": h, "origem": "missão do piloto Espião"},
                    documento={
                        "url": p.link,
                        "sha256": __import__("hashlib").sha256(texto.encode()).hexdigest(),
                        "tipo": "html",
                        "leitor": "espiao",
                        "oficial": _fonte_propria(p.link),
                        "paginas": [texto],
                    },
                )
            )
            self.conhecidos.add(p.link.rstrip("/"))
        bloqueada = not pistas and all(("descans" in r or "falhou" in r or "deslig" in r.lower()) for r in relato)
        em = datetime.now(timezone.utc).isoformat()
        for k, n in getattr(self, "erros_leitura", {}).items():    # C-07: o erro do leitor vira registro da missão
            motivos[k] = motivos.get(k, 0) + n
        if getattr(self, "erros_leitura", None):
            self.erros_leitura.clear()
        linha_m = {"em": em, "familia": fam, "consulta": q, "resultados": len(pistas), "candidatos": candidatos, "achados": len(achados),
                   "motivos": json.dumps(motivos, ensure_ascii=False), "rotas": json.dumps(relato, ensure_ascii=False), "bloqueada": int(bloqueada)}
        if obj:                                     # C-20 (3): o achado leva o objetivo e, se é de empresa, a empresa como financiador
            for a in achados:
                a.dados["objetivo"] = obj["id"]
                if obj["tipo"] in TIPOS_EMPRESARIAIS and obj.get("alvo") and pagina_nomeia(
                        obj["alvo"], a.titulo, a.link_divulgacao, " ".join((a.documento or {}).get("paginas") or [])):
                    a.dados.setdefault("orgao", obj["alvo"])
        linha_m["objetivo"] = obj["id"] if obj else None            # C-07: o objetivo da missão
        self._gravar("espiao.missao", linha_m, "INSERT INTO espiao_missao(em, familia, consulta, resultados, candidatos, achados, motivos, rotas, "
                     "bloqueada, objetivo) VALUES (?,?,?,?,?,?,?,?,?,?)", tuple(linha_m.values()))
        self._gravar_recusas(em)
        if obj:                                                   # o objetivo: mais um uso, a data e os achados
            dados_o = {"id": obj["id"], "usos": obj["usos"] + 1, "achados": obj["achados"] + len(achados), "ultima": em}
            self._gravar("espiao.objetivo", dados_o, "UPDATE espiao_objetivo SET usos = ?, achados = ?, ultima = ? WHERE id = ?",
                         (dados_o["usos"], dados_o["achados"], em, obj["id"]))
        if not bloqueada:  # aprende: reforça a família que rendeu (os valores completos: nenhum incremento se perde)
            f0 = self.con.execute("SELECT a, b, usos, achados FROM espiao_familia WHERE nome = ?", (fam,)).fetchone() or (1.0, 1.0, 0, 0)
            # R48 (titular, 08/11/2026): a crença da família é simétrica (+1 no acerto, +1 no erro); com +0,3 no erro, a
            # família de muito volume e pouco valor subia sempre
            fam_nova = {"nome": fam, "a": f0[0] + (1.0 if achados else 0.0), "b": f0[1] + (0.0 if achados else 1.0), "usos": f0[2] + 1,
                        "achados": f0[3] + len(achados)}
            self._gravar("espiao.familia", fam_nova, "UPDATE espiao_familia SET a = ?, b = ?, usos = ?, achados = ? WHERE nome = ?",
                         (fam_nova["a"], fam_nova["b"], fam_nova["usos"], fam_nova["achados"], fam))
            c0 = self.con.execute("SELECT usos, achados FROM espiao_consulta WHERE texto = ?", (q,)).fetchone() or (0, 0)
            cons = {"texto": q, "familia": fam, "usos": c0[0] + 1, "achados": c0[1] + len(achados), "ultima": em}
            self._gravar("espiao.consulta", cons, "INSERT OR REPLACE INTO espiao_consulta(texto, familia, usos, achados, ultima) VALUES (?,?,?,?,?)",
                         tuple(cons.values()))
        self.con.commit()
        return {"familia": fam, "consulta": q, "resultados": len(pistas), "achados": achados, "motivos": motivos, "bloqueada": bloqueada}

    CAMINHOS_VARREDURA = ("", "/editais", "/edital", "/patrocinio", "/patrocinios", "/responsabilidade-social", "/investimento-social",
                          "/sustentabilidade", "/chamadas", "/instituto")

    def varredura(self, sites: list[str], n: int = 6) -> dict[str, Any]:
        """14/11/2026 (R55, C11 — a camada 1): a varredura direta das empresas e entidades do cadastro com site, sem buscador
        (o freio das 5 missões sem pista e a janela fechada trazem o Espião para cá). Lê a página inicial e os caminhos comuns de
        editais e de investimento social; vira achado a página com sinal de oportunidade para OSC, pelos mesmos filtros."""
        fam, motivos, achados, lidas = "camada1_cadastro", {}, [], 0
        escolhidos = self.rnd.sample(sites, min(n, len(sites))) if sites else []
        for site in escolhidos:
            base = site if site.startswith("http") else f"https://{site}"
            for cam in self.CAMINHOS_VARREDURA:
                url = base.rstrip("/") + cam
                ok, porque = self.fora_dos_motores(url)
                if not ok or f"espiao-{__import__('hashlib').sha1(url.encode()).hexdigest()[:12]}" in self.barrados:
                    motivos[porque or "barrada"] = motivos.get(porque or "barrada", 0) + 1
                    break
                if ident(url).removeprefix("espiao-") in self.recusados:         # 31/12/2026: segue para o caminho seguinte do site
                    motivos[MOTIVO_RECUSADO] = motivos.get(MOTIVO_RECUSADO, 0) + 1
                    continue
                lido = self.ler(url)
                lidas += 1
                if not lido:
                    continue
                titulo, texto = lido
                if not (OPORT.search(f"{titulo} {texto[:8000]}") and OSC.search(f"{titulo} {texto[:8000]}")):
                    self._recusar(url, titulo, texto)
                    continue
                velha = pagina_passada.conferir(titulo or "", url, texto)      # 22/12/2026 (auditoria)
                if velha:
                    motivos[velha] = motivos.get(velha, 0) + 1
                    self._recusar(url, titulo, texto)
                    continue
                h = urlsplit(url).hostname or ""
                achados.append(Achado(id=f"espiao-{__import__('hashlib').sha1(url.encode()).hexdigest()[:12]}", motor="espiao",
                                      encontrado_em=date.today().isoformat(), link_divulgacao=url, link_oficial=url, titulo=(titulo or h)[:200],
                                      dados={"familia": fam, "consulta": site, "dominio": h, "origem": "varredura do cadastro (camada 1)"},
                                      documento={"url": url, "sha256": __import__("hashlib").sha256(texto.encode()).hexdigest(), "tipo": "html",
                                                 "leitor": "espiao", "oficial": True, "paginas": [texto]}))
                self.conhecidos.add(url.rstrip("/"))
                break
        em = datetime.now(timezone.utc).isoformat()
        linha_m = {"em": em, "familia": fam, "consulta": ", ".join(escolhidos)[:500], "resultados": lidas, "candidatos": len(achados),
                   "achados": len(achados), "motivos": json.dumps(motivos, ensure_ascii=False), "rotas": json.dumps(["varredura direta"]), "bloqueada": 0}
        self._gravar("espiao.missao", linha_m, "INSERT INTO espiao_missao(em, familia, consulta, resultados, candidatos, achados, motivos, rotas, "
                     "bloqueada) VALUES (?,?,?,?,?,?,?,?,?)", tuple(linha_m.values()))
        self._gravar_recusas(em)
        self.con.commit()
        return {"familia": fam, "consulta": linha_m["consulta"], "resultados": lidas, "achados": achados, "motivos": motivos, "bloqueada": False}

    def recorrencia(self, horas: int = 72) -> dict[str, Any]:
        """O que o Cérebro mede: as missões recentes, quantas tiveram resultado, e o rendimento de cada família."""
        desde = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat()
        n, com, bloq = self.con.execute(
            "SELECT COUNT(*), COALESCE(SUM(achados > 0), 0), COALESCE(SUM(bloqueada), 0) FROM espiao_missao WHERE em >= ?", (desde,)
        ).fetchone()
        fams = [
            {"familia": f, "usos": u, "achados": a}
            for f, u, a in self.con.execute("SELECT nome, usos, achados FROM espiao_familia ORDER BY achados DESC, usos")
        ]
        return {"missoes": n, "com_resultado": com, "bloqueadas": bloq, "taxa": round(com / n, 3) if n else None, "familias": fams[:6]}


def vigiados_pelos_motores(pasta_config: str | Path = "eldorado/motores/canal/config") -> set[str]:
    hosts = set()
    for p in Path(pasta_config).glob("*.toml"):
        for f in tomllib.loads(p.read_text(encoding="utf-8")).get("fonte", []):
            h = urlsplit(f.get("url", "")).hostname
            if h:
                hosts.add(h.lower().removeprefix("www."))
    return hosts
