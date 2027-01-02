"""As regras do portão da missão das oportunidades — aproveitadas do Eldorado0, com fidelidade.

Lógica validada pela titular ao longo de semanas (decisões datadas nos comentários), reunida de três módulos do
Eldorado0 (repositorio_unico.py, regra_abrangencia.py, pncp_osc.py): só as 36 definições que o portão usa, extraídas
pela árvore de sintaxe, na mesma forma. Duas mudanças de princípio:
  1. nenhum erro engolido: a leitura dos dados do território não devolve vazio em silêncio, e a UF do PNCP não ignora falha;
  2. nenhum arquivo do Eldorado0 é lido: os dados do território vivem em config/missao/.
Régua: os casos reais validados pela titular (testes/test_missao.py) devem dar 100%.
"""
# ruff: noqa: E501, E741, E731, B008, C901   (código aproveitado do Eldorado0, preservado na forma original)
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

from .territorio import nome_de_cidade

# — repositorio_unico.py · ROOT
ROOT = Path(__file__).resolve().parents[3]          # a raiz do repositório

# — repositorio_unico.py · _MUN
_MUN = re.compile(r"(?i)\bmunic[íi]pio d[eoa]s? |prefeitura (municipal )?d[eoa]s? |c[âa]mara municipal|secretaria municipal|"
                  r"fundo municipal|funda[çc][ãa]o cultural de|conselho municipal|\bmunicipal de ")

# — repositorio_unico.py · _DOM_UF
_DOM_UF = re.compile(r"https?://(?:www\.)?[\w.-]*?\.([a-z]{2})\.(?:gov|leg)\.br")

# — repositorio_unico.py · _ESTADOS
_ESTADOS = [("acre", "AC"), ("alagoas", "AL"), ("amap[aá]", "AP"), ("amazonas", "AM"), ("bahia", "BA"), ("cear[aá]", "CE"), ("esp[ií]rito santo", "ES"),
            ("maranh[aã]o", "MA"), ("mato grosso do sul", "MS"), ("minas gerais", "MG"), ("par[aá]", "PA"), ("para[ií]ba", "PB"), ("paran[aá]", "PR"),
            ("pernambuco", "PE"), ("piau[ií]", "PI"), ("rio de janeiro", "RJ"), ("rio grande do norte", "RN"), ("rio grande do sul", "RS"),
            ("rond[oô]nia", "RO"), ("roraima", "RR"), ("santa catarina", "SC"), ("s[aã]o paulo", "SP"), ("sergipe", "SE"), ("tocantins", "TO"),
            ("goi[aá]s", "GO"), ("distrito federal", "DF")]

# — repositorio_unico.py · UFS
UFS = {"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"}

# — repositorio_unico.py · _MUN_GO
_MUN_GO: list = []

# — repositorio_unico.py · NAO_OPORTUNIDADE
NAO_OPORTUNIDADE = [
    (re.compile(r"(?i)\bvagas? de (?:est[áa]gio|emprego|trabalho)|abre vaga|processo seletivo (?:simplificado )?para (?:contrata|vaga)"), "vaga de emprego ou estágio — não é recurso para a associação"),
    (re.compile(r"(?i)credenciamento de (?:pessoas? jur[íi]dicas?|prestadores?|profissionais|cl[íi]nicas|laborat|m[ée]dic|empresas|farm[áa]cias)"), "credenciamento de prestadores — não é fomento a OSC"),
    (re.compile(r"(?i)\banuncia \d+ (?:novos?|selecionad|aprovad|vencedor)|\bresultado (?:final|definitivo) d[oa]s? (?:selecionad|aprovad)|\bconhe[çc]a os (?:selecionad|vencedor)"), "notícia de resultado — a seleção já aconteceu"),
    (re.compile(r"(?i)^\s*\d+ (?:editais|oportunidades|chamadas|programas)\b|\b\d+ editais (?:ambientais|culturais|abertos|com inscri)"), "lista de vários editais — cada edital precisa entrar separado"),
    (re.compile(r"(?i)\bminuta (?:de |do )?edital|\bconsulta p[úu]blica\b|\baudi[êe]ncia p[úu]blica\b"), "minuta ou consulta pública — o edital ainda não foi aberto"),
    # 15/10 (ciclo 4, validação de 20 pelo Claude)
    (re.compile(r"(?i)^\s*(?:convocatorias|editais|oportunidades|chamadas|programas|portal de (?:projetos|editais|oportunidades))\b(?!\s*n[ºo°])"), "página de listagem — cada oportunidade precisa entrar separada"),
    (re.compile(r"(?i)(?:\bpara|[-–])\s*escolas (?:municipais|p[úu]blicas|estaduais)"), "público que não é associação (escolas públicas)"),
    (re.compile(r"(?i)\bvoluntariado\b(?!.*\b(?:apoio|fomento|recurso|financ))|seja ?um ?volunt|cadastro de volunt|credenciamento de volunt"), "voluntariado — não é recurso para a associação"),
    (re.compile(r"(?i)notifica[çc][ãa]o de lan[çc]amento|\bIPTU\b|d[íi]vida ativa|lan[çc]amento tribut"), "ato tributário — não é oportunidade"),
    # 15/10 (ciclo 5, validação de 20 pelo Claude)
    (re.compile(r"(?i)vagas? (?:para|da|de) (?:a )?sociedade civil (?:em|no|na) (?:comit|conselho|f[óo]rum|c[âa]mara)|elei[çc][ãa]o (?:de|dos) conselheiros|composi[çc][ãa]o do conselho"), "vaga de representação em comitê ou conselho — não é recurso"),
    (re.compile(r"(?i)\b(?:firma|assina|celebra|renova)m? (?:parceria|conv[êe]nio|acordo|termo|contrato)"), "notícia de parceria já firmada — não é seleção aberta"),
    (re.compile(r"(?i)^\s*comit[êe] gestor\b"), "página institucional de comitê — não é edital"),
    (re.compile(r"(?i)subven[çc][ãa]o econ[ôo]mica|\btecnova\b"), "subvenção econômica — público são empresas, não associações"),
    # 15/10 (ciclo 6, validação de 20 pelo Claude)
    (re.compile(r"(?i)banco de talentos|cadastro de curr[íi]culos?|\bquiz\b|\benquete\b|pesquisa de satisfa[çc][ãa]o"), "cadastro de pessoas, quiz ou enquete — não é edital"),
    (re.compile(r"(?i)profissionais aut[ôo]nomos|credenciamento de pessoas? f[íi]sicas?\b(?!\s+e\s+(?:pessoas?\s+)?jur[íi]dicas?)|aluguel social|benef[íi]cio (?:às|as|para|a) fam[íi]lias|aux[íi]lio (?:às|as|para) fam[íi]lias"), "público são pessoas físicas ou famílias — não associações"),
    (re.compile(r"(?i)divulga[çc][ãa]o (?:do resultado )?prorrogada|prorroga[çc][ãa]o d[ao] (?:divulga[çc][ãa]o|resultado)|apresenta[çc][ãa]o final|cerim[ôo]nia de (?:premia|entrega)|"
                r"\bs[ãa]o indicad[oa]s\b|\bforam selecionad|premia[çc][ãa]o dos vencedores"), "fase de resultado — a inscrição já terminou"),
    # 15/10 (ciclo 7)
    (re.compile(r"(?i)\bgobierno (?:estatal|municipal)\b|\bayuntamiento\b|\bmunicipalidad de\b"), "governo local estrangeiro — não se aplica a associação brasileira"),
]

# 10/12/2026 (verificação externa da fila inteira: 990 livros lidos no Chrome, 443 descartes): os padrões de ruído no
# TÍTULO que se repetiram nos descartes (R1 resultado, R4 edição passada, R5 página institucional, R8 notícia ou artigo)
RUIDO_TITULO_1012 = [
    (re.compile(r"(?i)\[\s*encerrad[oa]\s*\]|^\s*encerrad[oa]\s*[-–:|]|\bstatus:?\s*edital encerrado\b"),
     "o próprio anúncio diz que o edital está encerrado — vai ao arquivo, não à fila"),
    (re.compile(r"(?i)\btrabalhe conosco\b|\bprograma de (?:est[áa]gio|trainee)\b|\best[áa]gio (?:remunerado|de f[ée]rias)\b|\btrainee\b|\bjovem aprendiz\b"),
     "vaga de emprego, estágio ou trainee — não é recurso para a associação"),
    (re.compile(r"(?i)^\s*(?:o que [ée]|como funciona|como fazer|saiba como|entenda|guia (?:completo|pr[áa]tico)|\d+ dicas)\b"),
     "artigo explicativo — não é edital"),
    (re.compile(r"(?i)\b(?:conhe[çc]a os |s[ãa]o os |anuncia os )?(?:vencedores|ganhadores|premiados|contemplados|finalistas)\b(?! (?:receber[ãa]o|ser[ãa]o))|"
                r"\blista final de (?:inscritos|habilitad|selecionad)|\bentregan\b.*\bpremio\b|\bganador(?:es)?\b"),
     "resultado ou premiação já feita — a inscrição terminou"),
    (re.compile(r"(?i)\baviso ao mercado\b|\bnotas comerciais\b|\bresolu[çc][ãa]o cvm\b|\bdeb[êe]ntures?\b|\bcertificados? de receb[íi]veis\b"),
     "produto do mercado financeiro — não é fomento"),
    (re.compile(r"(?i)\b(?:recebe|recebem) (?:incentivo|patroc[íi]nio|apoio)\b|\banuncia (?:o )?patroc[íi]nio\b|\byear in review\b|\bretrospectiva\b"),
     "notícia de apoio já concedido ou retrospectiva — não é seleção aberta"),
    (re.compile(r"(?i)^\s*lista de (?:ongs|organiza[çc][õo]es|entidades|institui[çc][õo]es)\b|\bdiret[óo]rio de (?:ongs|organiza)"),
     "diretório de organizações — não é edital"),    # 20/12/2026 (fila inteira no Chrome, 326 livros: 147 descartados) — o ruído que se repetiu nas 17 listas; replay nos vereditos
    # importados: nenhum válido barrado
    (re.compile(r"(?i)\bconcurso p[úu]blico\b|\bvestibular\b|\bprova nacional docente\b|\bconvoca[çc][ãa]o\b.{0,30}\bconcurso\b|"
                r"\bnomea[çc][ãa]o e posse\b"),
     "concurso público ou vestibular — não é recurso para a associação"),
    (re.compile(r"(?i)\bdemonstra[çc][õo]es financeiras\b|\bbalan[çc]o patrimonial\b|\brelat[óo]rio (?:anual|de sustentabilidade|de atividades|"
                r"de impacto|dos auditores)\b|\bannual report\b|\bfato relevante\b"),
     "relatório, balanço ou fato relevante — não é edital"),
    (re.compile(r"(?i)\b(?:oficializa|divulga|homologa|publica)(?: o)? resultado\b|\bresultado final\b|\bdivulga \d+ projetos\b|"
                r"\bforam selecionad[oa]s\b|(?<!\bque )\bseleciona \d+ projetos\b"),   # 25/12/2026: «edital que seleciona 7 projetos» é a chamada
     "resultado de seleção já feita — a inscrição terminou"),
    (re.compile(r"(?i)\bcadastro de fornecedores\b|\bcredenciamento (?:de )?imprensa\b|^\s*cartilha\b(?!.*\b(?:pr[êe]mio|edital)\b)|\be-?book\b"),
     "cadastro de fornecedor, credenciamento de imprensa, cartilha ou e-book — não é edital"),
    # 21/12/2026 (17 livros da madrugada no Chrome): webinário, aniversário e marca da instituição, orientação técnica e
    # publicação para baixar — nenhum é chamada; replay: nenhum título de veredito válido, encerrado ou arquivado pego
    (re.compile(r"(?i)\bwebin[aá]rios?\b|\bwebinars?\b|\bcelebra \d+ anos\b|\bnova identidade visual\b|\borienta[çc][ãa]o t[ée]cnica n|\bdescargue la publicaci"),
     "webinário, aniversário, orientação técnica ou publicação — não é chamada"),
    # 23/12/2026 (as madrugadas de 22 e 23/12: 149 livros novos, a maioria do Espião): vaga, ato de parlamentar, matrícula, corrida
    # paga, história, anuário, prospecto de oferta, página que não existe e campanha de arrecadação — replay nos livros já decididos
    # no Chrome: nenhum válido pego
    (re.compile(r"(?i)^\s*vagas?\s*:|\bvaga (?:de|para) (?:assistente|analista|coordenador|auxiliar|consultor)"),
     "vaga de emprego — não é recurso para a associação"),
    (re.compile(r"(?i)\b(?:deputad[oa]|senador[a]?|veread[oa]r?a?)\b.{0,60}\b(?:divulga|destina|anuncia|entrega)\b|\bcelebram? (?:as )?conquistas\b|"
                r"\b(?:completa|comemora) \d+ anos\b|\binaugura(?:m|[çc][ãa]o)?\b"),
     "notícia de parlamentar, aniversário ou inauguração — não é chamada"),
    (re.compile(r"(?i)\bfies\b|\beja\b|\bprouni\b|\bsisu\b|\bconcurso (?:trf|tj|trt|inss|ibge|pm|pc)\b|\bconcursos? de remo[çc][ãa]o\b|"
                r"\binscri[çc][õo]es\b.{0,60}\bcorrida\b"),
     "matrícula, concurso ou inscrição em corrida — é para pessoas, não para a associação"),
    (re.compile(r"(?i)^\s*hist[óo]ria d[aoe]\b|\banu[áa]rio\b|^\s*decreto-lei\b|^\s*\d+[ºo°]? congresso\b|\bplano de desenvolvimento institucional\b|"
                r"\bsele[çc][ãa]o conclu[íi]da\b|\bconsultoria para elabora"),
     "publicação, congresso, lei ou seleção já concluída — não é edital aberto"),
    (re.compile(r"(?i)\bprospecto[- ](?:preliminar|definitivo)\b|\bp[áa]gina n[ãa]o encontrada|\bcampanha de arrecada[çc][ãa]o\b|"
                r"\breceber[ãa]o (?:apoio|recursos?|patroc[íi]nio)\b"),
     "prospecto de oferta, página que não existe, campanha de arrecadação ou apoio já decidido — não é seleção aberta"),
    # 25/12/2026: os atos de concurso para servidor e juiz que a página «editais publicados» do TJ-GO traz («12 - Edital Preliminar
    # PCD Indeferido», «reprocessamento das notas») e a chamada de concursados. O concurso de projetos ou cultural não casa aqui
    (re.compile(r"(?i)\bedital (?:preliminar|definitivo)\b.{0,20}\b(?:pcd|pne)\b.{0,20}\b(?:in)?deferid|\breprocessamento d[ae]s? notas?\b|"
                r"\bchamamento\s*de \d+ (?:concursad|aprovad|servidor|professor)|\bconcurso (?:eags|eear|esa|espcex|afa)\b"),
     "ato de concurso para servidor — não é recurso para a associação"),
    # 26/12/2026: a notícia de concurso para emprego («Concurso Receita Federal 2026 tem salários de até R$ 22,9 mil», «edital de concurso
    # com salário de quase R$ 23 mil», «Edital de Escriturário») e a lista de concursos: 6 livros da fila de hoje. O salário, o cargo ou a
    # banca é a prova; o concurso cultural, de projetos ou de jogos não casa
    (re.compile(r"(?i)\bconcursos?\b.{0,80}\b(?:sal[áa]rios?|escritur[áa]ri[oa]|auditor[- ]fiscal|t[ée]cnico[- ](?:judici[áa]rio|banc[áa]rio))\b|"
                r"^\W*cebraspe\b|\bconcursos abertos\b.{0,30}\bbrasil\b"),
     "notícia ou edital de concurso para emprego — não é recurso para a associação"),
    # 27/12/2026 (a madrugada: 72 livros novos): vaga de emprego em inglês, corrida paga, balanço de financeira e guia contábil
    (re.compile(r"(?i)\b(?:remote (?:job|career)|job (?:opening|opportunit|vacanc)|career opportunit)|\bjobs 20\d\d\b|"
                r"\b(?:meia[- ])?maratona de\b.{0,40}\binscri[çc][õo]es\b|\bbalan[çc]o individual\b|^\s*tributa[çc][ãa]o d[oa]\b.{0,40}\bguia\b"),
     "vaga de emprego, corrida, balanço ou guia contábil — não é edital"),
    # 31/12/2026 (os 83 livros novos do dia): estágio no começo do título, termo de referência para contratar pessoa, concurso de
    # provas, balanço publicado, podcast e a declaração de que não há entidade apta
    (re.compile(r"(?i)^\W*est[áa]gio\s*[|:–—-]|^\W*tdr\b.{0,20}\b(?:analista|assistente|auxiliar|coordenador|consultor|gerente)|"
                r"\bconcurso de provas e\b|:\s*balan[çc]o\s*(?:\||$)|^\W*podcast\b|^\W*declara[çc][ãa]o de inexist[êe]ncia\b"),
     "vaga, concurso de provas, balanço, podcast ou declaração — não é edital"),
    (re.compile(r"(?i)^\W*(?:one moment, please|checking your browser|just a moment)\W*$"),
     "página de espera do site, não o edital — a fonte precisa ser lida de novo"),
    # 31/12/2026 (a fila inteira: 474 livros lidos no edital oficial, 151 não eram oportunidade): os padrões que voltaram. Replay no
    # banco (título, achados e endereço): nenhum livro válido, encerrado, arquivado ou do Farol pego
    # o nome do órgão e a palavra de concurso para emprego; o concurso cultural, de projetos ou de fotografia não casa
    (re.compile(r"(?i)^\W*concurso (?:anpd|receita federal|banco do (?:brasil|nordeste)|bnb|cgu|inss|ibge|ibama)\b"
                r"(?!.*\b(?:cultur|fotogr|reda[çc]|liter|projetos?\b|desenho|pr[êe]mio|m[úu]sica|v[íi]deo|artes?\b))"
                r".{0,80}\b(?:edital|vagas?|inscri|sal[áa]ri|apostila)|"
                r"\bconcurso\b.{0,60}\bvagas (?:efetivas|tempor[áa]rias)\b|\bconcurso com \d+ vagas\b"),
     "concurso para emprego — não é recurso para a associação"),
    (re.compile(r"(?i)\bprocessos? seletivos? (?:para|de) (?:a )?(?:vagas?|assessor(?:ia|es|a)?|coordenador(?:es|a)?|analistas?|assistentes?|"
                r"t[ée]cnicos?|estagi[áa]ri[oa]s?|est[áa]gio|educador(?:es|a)?|consultor(?:es|a)?|professor(?:es|a)?)\b"
                r"(?!.{0,80}\b(?:oscs?\b|ongs?\b|organiza[çc]|associa[çc]|entidades?\b))"),
     "seleção de pessoal — não é recurso para a associação"),
    (re.compile(r"(?i)^\W*est[áa]gios?\b.{0,60}(?:\b20\d\d\b|\binscri[çc][õo]es\b|\bvagas\b)|"
                r"^\W*empregos?\b.{0,40}\bvagas\b|\bvagas em todo o brasil\b"),
     "estágio ou site de vagas — não é recurso para a associação"),
    (re.compile(r"(?i)\bfuvest\b|\binscri[çc][õo]es\b.{0,30}\bsimulado\b|\bingresso no ensino superior com \d+ vagas\b"),
     "vestibular, simulado ou vaga em universidade — é para estudante, não para a associação"),
    (re.compile(r"(?i)\bcalend[áa]rio de editais\b|\bmapa de (?:doadores|financiadores)\b|\beditais para (?:ongs|oscs)(?:,| e) (?:ongs|oscs)\b|"
                r"\bnot[íi]cias do terceiro setor\b"),
     "página que lista editais ou notícias de terceiros — cada edital precisa entrar separado"),
    (re.compile(r"(?i)\bchamada p[úu]blica\b\W*(?:n\W{0,3})?[\d./]*\W*(?:da |para )?agricultura familiar\b|"
                r"\b(?:compra|aquisi[çc][ãa]o) de alimentos da agricultura familiar\b"),
     "compra de alimentos da agricultura familiar — compra pública, não é fomento"),
    (re.compile(r"(?i)\bedital de elei[çc][ãa]o\b"),
     "eleição de conselho — não é recurso"),
    (re.compile(r"(?i)\b(?:formaliza|oficializa) (?:o )?patroc[íi]nio\b"),
     "notícia de patrocínio já contratado — não é seleção aberta"),
    (re.compile(r"(?i)\bedital\b.{0,25}\b(?:camdp|progep)\b"),
     "ato da área de pessoal de universidade ou instituto (concurso ou professor substituto) — não é edital de fomento"),
]
# o arquivo guardado na pasta de concurso de servidor ou de juiz: vale mesmo quando o título diz «edital»
CONCURSO_DE_SERVIDOR = re.compile(r"(?i)/concursos/(?:servidor|serventuari|juiz|magistrad|estagi|cartorio|notari)")
# 31/12/2026: o endereço que já diz o que é, mesmo quando o título diz «edital»: site de cursinho ou banca, documento de pregão, organograma
RUIDO_ENDERECO_3112 = [
    (re.compile(r"(?i)^https?://(?:[\w-]+\.)*(?:qconcursos|grancursosonline|estrategia|estrategiaconcursos|certou|pciconcursos|acheconcursos|"
                r"novaconcursos|direcaoconcursos|jcconcursos|concursosnobrasil)\.com(?:\.br)?(?:[:/?#]|$)|"
                r"^https?://conhecimento\.fgv\.br/(?:concursos|sites/default/files/concursos)(?:/|$)"),
     "site de curso ou banca de concurso — não é edital para a associação"),
    (re.compile(r"(?i)/[^/?#]*(?:aviso[_-]de[_-]julgamento|preg[ãa]o[_-]eletr[ôo]nico)[^/?#]*\.pdf(?:[?#]|$)"),
     "documento de pregão — compra pública, não é fomento"),
    (re.compile(r"(?i)/organograma[^/?#]*(?:[?#]|/?$)"),
     "organograma do órgão — não é edital"),
]


# 02/01/2027: as barreiras novas do dia valem SÓ na entrada (o achado novo, sem livro). A auditoria reaplica o portão aos livros que já estão no
# sistema, e o titular não quer nada retirado do Eldorado sem ele pedir: os livros já na fila ficam até a decisão dele (portao.motivo_na_entrada)
RUIDO_ENDERECO_0201 = [
    (re.compile(r"(?i)^https?://(?:[\w-]+\.)*(?:sosconcursos|aprovaconcursos|legalleconcursos)\.com(?:\.br)?(?:[:/?#]|$)"),
     "site de curso ou banca de concurso — não é edital para a associação"),
    # 02/01/2027: o menu do Transferegov («Consulta», «Programa», «Sub-rogação», «Termo de Uso») virou 13 livros na madrugada; em 12/2026 outros
    # 22 do mesmo portal tinham sido descartados um a um. O programa de verdade traz o número no endereço (/programa/69000) e continua entrando
    (re.compile(r"(?i)^https?://(?:cadastro|fundos|portal)\.transferegov\.sistema\.gov\.br(?:/[a-z-]+)*/?$"),
     "menu do portal Transferegov — não é edital nem programa"),
]


def ruido_novo_na_entrada(r: dict) -> str | None:
    """O motivo das barreiras de 02/01/2027 (RUIDO_ENDERECO_0201), pelo endereço do achado novo."""
    for rx, motivo in RUIDO_ENDERECO_0201:
        if any(rx.search(str(r.get(k) or "")) for k in ("url", "endereco", "link_oficial", "link_divulgacao")):
            return motivo
    return None


# o ENDEREÇO de página que não é edital (vale só quando o título não diz edital, chamada, prêmio ou PDF)
RUIDO_ENDERECO_1012 = [
    (re.compile(r"(?i)https?://[^/]+/(?:[^?#]*/)?(?:trabalhe-conosco|carreiras|careers|jobs|vagas)(?:/|$|[?#])"), "página de carreiras — não é edital"),
    (re.compile(r"(?i)https?://(?:ri\.|investidores\.)|/(?:relacao-com-investidores|investidores|investor-relations)(?:/|$)"),
     "relação com investidores — não é edital"),
    (re.compile(r"(?i)https?://[^/]+/(?:[^?#]*/)?(?:category|categoria|tag|tags|author|autor)/"), "listagem do blog (categoria, tag ou autor) — não é edital"),
    (re.compile(r"(?i)https?://[^/]+/(?:sobre|sobre-nos|quem-somos|institucional|about|about-us|nossa-historia)/?(?:[?#]|$)"),
     "página institucional (quem somos) — não é edital"),
    (re.compile(r"(?i)https?://(?:www\.)?kindora\.co/|/funders/"), "perfil de financiador em diretório — não é edital"),    # 20/12/2026 (listas 9 a 17 no Chrome): perfil de donatário, parceiro institucional e e-book não são edital
    (re.compile(r"(?i)/(?:grantees?|institutional-partners|storage/ebooks)/"), "perfil de donatário, parceiro ou e-book — não é edital"),
]

# — repositorio_unico.py · AGREGADOR_HOST
AGREGADOR_HOST =re.compile(r"(?i)https?://(?:www\.)?(?:capitaai|captadores)\.[a-z.]+(/[^?#]*)?")

# — repositorio_unico.py · PAGINA_DE_AGREGADOR
PAGINA_DE_AGREGADOR = re.compile(r"(?i)https?://(?:www\.)?(?:capitaai|captadores|editaisdobrasil|farolcultural|observatorio3setor|prosas)\.[a-z.]+/(?:planos|precos|preços|sobre|assin|login|cadastro|contato|quem-somos)?/?(?:\?|$)")

# — repositorio_unico.py · OS_CONTRATO_DE_GESTAO
OS_CONTRATO_DE_GESTAO = re.compile(r"Organiza[çc](?:[ãa]o|[õo]es) Sociais?\b|"     # maiúsculas: a figura jurídica OS
                                   r"(?i:contrato de gest[ãa]o)|qualifica[çc][ãa]o como (?:os\b|organiza)|"
                                   r"organiza[çc](?:[ãa]o|[õo]es) sociais?\b(?! civil)[^.]{0,80}\b(?:gest[ãa]o|gerenciamento|administra[çc][ãa]o) d[eoa]s? "
                                   r"(?:unidade|hospital|museu|equipamento|policl[íi]nica|upa|caps)")

# — repositorio_unico.py · ANO_ANTERIOR
ANO_ANTERIOR = re.compile(r"\b(20(?:1\d|2[0-4]))\b")

# — repositorio_unico.py · PERMITE_CREDENCIAMENTO
PERMITE_CREDENCIAMENTO = re.compile(r"(?i)organiza[çc](?:[ãa]o|[õo]es) da sociedade civil|\boscs?\b|sem fins lucrativos|entidades? (?:socioassist|filantr)|associa[çc]")

# — repositorio_unico.py · SAUDE_SERVICO
SAUDE_SERVICO = re.compile(r"(?i)fundo municipal de sa[úu]de|secretaria (?:municipal |estadual )?de sa[úu]de|\bSUS\b|servi[çc]os (?:de sa[úu]de|m[ée]dic|hospitalar|ambulatori)|complementa[çc][ãa]o (?:da rede|dos servi)")

# — repositorio_unico.py · LEGISLATIVO_ABERTAS
# 26/12/2026: o título que abre pela sigla e o número da proposição («PL 6900/2026: Política Nacional…», «PEC 6/2026») também é ato
# legislativo: os 7 que chegaram ao Chrome foram descartados
LEGISLATIVO_ABERTAS = re.compile(r"(?i)lei or[çc]ament[áa]ria|\bLOA\b|projeto de lei|utilidade p[úu]blica|"
                                 r"^\W*(?:PL|PLP|PEC|PLS|PLC)\s*(?:n[ºo°.]*\s*)?\d[\d.]*/(?:20)?\d\d\b")

# — repositorio_unico.py · _ROTULO_ESTADUAL
_ROTULO_ESTADUAL = re.compile(r"^(?:www|portal|cultura|saude|educacao|esporte|fazenda|governo|casacivil|planejamento|transparencia|diariooficial|doe|"
                              r"imprensaoficial|procultura|sistemas|editais|servicos|agencia\w*|detran|al|tce|tj|mp|defensoria|fap\w*|se\w{1,6}|"
                              r"social|turismo|meioambiente|ambiente|agricultura|ciencia|ct|inovacao|desenvolvimento|economia|seguranca|justica|"
                              r"mulher|direitoshumanos|assistencia|trabalho|juventude|idoso|esportes|lazer|infraestrutura|obras|comunicacao|ses|sema|semad|dpe)$")

# — repositorio_unico.py · _MUN_POR_UF
_MUN_POR_UF: dict = {}

# — repositorio_unico.py · _CAPITAIS_SEM_ESPACO
_CAPITAIS_SEM_ESPACO = {"riobranco", "maceio", "macapa", "manaus", "salvador", "fortaleza", "brasilia", "vitoria", "goiania", "saoluis",
                        "cuiaba", "campogrande", "belohorizonte", "belem", "joaopessoa", "curitiba", "recife", "teresina", "riodejaneiro",
                        "natal", "portoalegre", "portovelho", "boavista", "florianopolis", "saopaulo", "aracaju", "palmas", "rio", "bh", "poa"}

# — repositorio_unico.py · _MUN_BR
_MUN_BR: dict = {}

# — repositorio_unico.py · _CIDADE_NOMEADA
_CIDADE_NOMEADA = re.compile(r"(?i)\b(?:munic[íi]pio|prefeitura(?:\s+municipal)?|c[âa]mara\s+municipal|fundo\s+municipal[\wÀ-ú ]{0,40}?|"
                             r"secretaria\s+municipal[\wÀ-ú ]{0,40}?|di[áa]rio\s+oficial)\s+d[eoa]s?\s+([A-ZÀ-Úa-zà-ú][\wÀ-ú'\- ]{2,40})")

# — repositorio_unico.py · _MUN_POR_ROTULO
_MUN_POR_ROTULO: dict = {}

# — regra_abrangencia.py · ROOT
ROOT = Path(__file__).resolve().parents[3]          # a raiz do repositório

# — pncp_osc.py · CAPITAIS_N
CAPITAIS_N = {"RIO BRANCO", "MACEIO", "MACAPA", "MANAUS", "SALVADOR", "FORTALEZA", "BRASILIA", "VITORIA", "GOIANIA", "SAO LUIS",
              "CUIABA", "CAMPO GRANDE", "BELO HORIZONTE", "BELEM", "JOAO PESSOA", "CURITIBA", "RECIFE", "TERESINA", "RIO DE JANEIRO",
              "NATAL", "PORTO ALEGRE", "PORTO VELHO", "BOA VISTA", "FLORIANOPOLIS", "SAO PAULO", "ARACAJU", "PALMAS"}

# — pncp_osc.py · COMPRA
COMPRA = re.compile(r"\bPREGAO\b|\bCONCORRENCIA\b|\bLEILAO\b|REGISTRO DE PRECOS?|\bAQUISICAO DE\b|\bFORNECIMENTO DE\b|"
                    r"CONTRATACAO DE EMPRESA|EMPRESAS? ESPECIALIZADAS?|MENOR PRECO|\bME/EPP\b|MICROEMPRESAS?|"
                    r"EVENTUAIS E FUTURAS CONTRATACOES|CONTRATAC(?:AO|OES) DE SERVICOS?")

# — pncp_osc.py · PNAE
PNAE = re.compile(r"GENEROS ALIMENTICIOS|AGRICULTURA FAMILIAR|AGRICULTORES? FAMILIAR|\bPNAE\b|ALIMENTACAO ESCOLAR")


# — repositorio_unico.py · _j
def _sem_marcas(s: str) -> str:
    """Em minúsculas e sem as marcas de acento (as demais letras ficam como são)."""
    s = s.lower()
    return s if s.isascii() else "".join(c for c in unicodedata.normalize("NFKD", s) if c < "\x80" or not unicodedata.combining(c))


def _j(p, padrao=None):
    """Lê um arquivo de dados da missão. Sem o arquivo, o portão não funciona: o erro sobe (nunca devolve vazio em silêncio)."""
    return json.loads(Path(p).read_text(encoding="utf-8"))


# — repositorio_unico.py · _municipio_goiano
_PISTA_GO = re.compile(r"\b(?:municipio|prefeitura|camara)(?: municipal)? de |[-/(]\s*go\b")


def _municipio_goiano(texto: str) -> bool:
    """Cita, como 'município/prefeitura de X' ou 'X/GO', um dos 246 municípios de Goiás (config/territorio_goias.json)?"""
    if not _MUN_GO:
        T = _j(ROOT / "config/missao/territorio_goias.json", {}) or {}
        nomes = "|".join(re.escape(m) for m in sorted({_sem_marcas(m) for m in (T.get("municipios") or []) if len(m) > 3}, key=len, reverse=True))
        _MUN_GO.append(re.compile(rf"\b(?:municipio|prefeitura|camara)(?: municipal)? de (?:{nomes})\b|\b(?:{nomes})\s*[-/(]\s*go\b" if nomes else r"(?!)"))
    t = _sem_marcas(texto)
    # 24/12/2026: uma busca só, e só no texto que tem «prefeitura de …» ou «…/GO» (eram 246 buscas por texto, 340 mil por passagem)
    return _PISTA_GO.search(t) is not None and _MUN_GO[0].search(t) is not None


# — repositorio_unico.py · nao_e_oportunidade
# 05/11/2026 (verificação externa, grupos 2 e 3: ~250 livros eram páginas institucionais do gov.br, menus do PNCP e do
# BNDES; dezenas eram chamadas para pesquisador): barrados na entrada, salvo quando o título traz o edital
INSTITUCIONAL_GOV = re.compile(r"(?i)https?://[^/]*(?:\.gov\.br|bndes\.gov\.br|pncp\.gov\.br)/(?:[^?#]*/)?(?:navegue-por-temas|assuntos|"
                               r"acoes-e-programas|composicao|acesso-a-informacao|noticias?|orgaos(?!/\d{14}/compras/)(?:-do-governo)?|comunicacao|servicos|"
                               r"temas|canais_atendimento|por-dentro-do-govbr|transparencia|pncp/pt-br|app(?!/editais/\d))(?:/|$|\?)")
# 24/12: no PNCP, /app/editais/… é o edital; 25/12: e /orgaos/<cnpj>/compras/… é o documento dele (o da FUNDAJ, ouro no Farol, saiu por «página institucional»)
# 31/12/2026 (validação das 5h): o endereço de UMA contratação no PNCP (o CNPJ, o ano e o número) não é menu do portal; o «/app/» e o
# «/orgaos/» tiravam o edital 2 minutos depois de criado (Trindade, acolhimento de idosos, aberto até 07/08/2027)
PNCP_EDITAL = re.compile(r"(?i)^https?://(?:www\.)?pncp\.gov\.br/(?:app/editais/\d{14}/\d{4}/\d+|[\w\-/]*orgaos/\d{14}/compras/\d{4}/\d+)")
TITULO_DE_EDITAL = re.compile(r"(?i)\bedital\b|chamamento|chamada p[úu]blica|sele[çc][ãa]o p[úu]blica|\bpr[êe]mio\b|\.pdf\b")
# 25/12/2026 (R31): a página do governo que ANUNCIA a abertura não é menu, tema nem notícia comum («BNDES, BNB e MMA abrem 2º ciclo de apoio a
# projetos», «Funarte lança editais»). O verbo vale no título ou no último pedaço do endereço; o plural, só no título (a lista «…/editais»
# continua fora); vale também o edital dentro da pasta das inscrições abertas, e o programa de patrocínio (o do BNDES recebe o ano todo)
ANUNCIA = re.compile(r"(?i)\babr(?:e|em|iu|iram)\b.{0,80}(?:inscri|sele[çc]|ciclo|cadastr|chamad|edita)|\babertas?\b.{0,20}(?:inscri|chamad|sele[çc])|"
                     r"inscri[çc][õo]es (?:abertas|prorrogadas|seguem|v[ãa]o)|(?:prazo|prorrog).{0,60}(?:inscri|propostas?|projetos)|"
                     r"recebem? (?:inscri|propostas|projetos)")
SO_NO_TITULO = re.compile(r"(?i)^(?=(?:\W*\b\w+\b){3}).*(?:\beditais\b|chamadas p[úu]blicas|sele[çc][õo]es p[úu]blicas|\bpr[êe]mios\b)|"
                          r"\bprograma\b.{0,40}\bpatroc[íi]nios?\b")
PASTA_DE_ABERTOS = re.compile(r"(?i)/(?:editais|chamadas?-publicas?)[^/]*/[^/]*(?:abert|andamento)[^/]*/[^/]")


def _anuncia_abertura(titulo: str, url: str) -> bool:
    fim = re.sub(r"[-_+]+", " ", unquote(unquote(re.sub(r"[?#].*", "", url).rstrip("/").rsplit("/", 1)[-1])))
    return bool(ANUNCIA.search(titulo) or SO_NO_TITULO.search(titulo) or ANUNCIA.search(fim) or PASTA_DE_ABERTOS.search(url))


PESQUISADOR = re.compile(r"(?i)\bbolsas? (?:de|para)\b|\bbolsistas?\b|\bpesquisador(?:a|es)?\b|\bdoutorad|p[óo]s-?doutorad|\bICTs?\b|"
                         r"inicia[çc][ãa]o cient[íi]fica|\bmestrad")


def nao_e_oportunidade(r: dict) -> str | None:
    t = f"{r.get('titulo') or ''} {r.get('objeto') or ''} {re.sub(r'[-_/.]', ' ', str(r.get('url') or ''))}"
    _u = str(r.get("url") or r.get("endereco") or "")     # `endereco`: o do achado (24/12/2026), fora do texto `t`, que é do edital
    # o serviço ao cidadão («Requerer…», «Solicitar…») tem o seu próprio motivo, no portão: as duas regras cedem a ele
    _servico = re.match(r"(?i)^\s*(?:obter|solicitar|emitir|consultar|agendar|renovar|requerer|acessar|pagar|cadastrar|atualizar|imprimir|"
                        r"verificar|declarar)\b", str(r.get("titulo") or ""))
    if _servico:
        pass
    elif INSTITUCIONAL_GOV.search(_u) and not PNCP_EDITAL.search(_u) and not TITULO_DE_EDITAL.search(f"{r.get('titulo') or ''} {_u}") \
            and not _anuncia_abertura(str(r.get("titulo") or ""), _u):
        return "página institucional do governo (menu, tema, notícia ou transparência) — não é edital"
    if not _servico and PESQUISADOR.search(t) and not re.search(r"(?i)sociedade civil|\boscs?\b|\bongs?\b|associa[çc][õo]es|entidades? sem fins|terceiro setor|"
                                                                r"coletivos|movimentos sociais|iniciativas (?:do sul global|comunit|sociais|locais|culturais)", t):
        return "chamada para pesquisador, bolsista ou ICT — não é para associação"
    if LEGISLATIVO_ABERTAS.search(t) and not re.search(r"(?i)emenda parlamentar.{0,60}capta[çc][ãa]o", t):   # 16/10: emenda em captação é oportunidade
        return "ato legislativo — vai ao acompanhamento legislativo (Oportunidades Abertas › Legislativo)"
    tit = str(r.get("titulo") or "")
    _ag = AGREGADOR_HOST.match(_u)
    if PAGINA_DE_AGREGADOR.search(_u) or (_ag and not re.search(r"(?i)capta|edita|oportunidad|chamad|premi|fomento|noticia|/20\d\d/", _ag.group(1) or "")):
        return "página institucional ou comercial do agregador — não é oportunidade"   # 15/10 (ciclo 7): só captação/edital vale
    # 17/10/2026 (titular, portão com casos reais): ruído que a migração mostrou passando pelo portão
    if not re.search(r"(?i)sociedade civil|\bosc\b|organiza[çc][õo]es? da sociedade|associa[çc][õo]es|cooperativas? de catadores|entidades? sem fins", t):
        if re.search(r"(?i)prospec[çc][ãa]o (do mercado )?imobili|im[óo]vel para loca[çc][ãa]o|loca[çc][ãa]o de im[óo]vel", t):
            return "prospecção/locação de imóvel — compra pública, não é fomento"
        if re.search(r"(?i)credenciamento de (pessoa jur[íi]dica|empresas?)|cadastrar empresas|empresas? (especializadas?|sediadas)", t):
            return "credenciamento/cadastro de empresas — não é fomento a OSC"
        if re.search(r"(?i)aquisi[çc][ãa]o de g[êe]neros|g[êe]neros aliment[íi]cios", t):
            return "aquisição de gêneros — compra pública"
        if re.search(r"(?i)m[ãa]o de obra|torneiro|soldador|presta[çc][ãa]o de servi[çc]os de (administra|gerenciamento|limpeza|vigil)", t):
            return "contratação de serviço/mão de obra — não é fomento"
        if re.search(r"(?i)concess[ãa]o de incentivos? (fiscais? )?(a|para) empresas|empresas para concess[ãa]o de incentivo", t):
            return "incentivo a empresas — não é para associação"
    if re.search(r"(?i)^\s*presta[çc][ãa]o de contas\b", tit):
        return "prestação de contas — não é oportunidade"
    # 17/10/2026 (amostra dos 744 achados fora dos livros): EXTRATO de parceria já firmada e ato de execução não são
    # oportunidade — o DOU publicava centenas como "achado"
    if re.search(r"(?i)\bextrato (?:de |do |da )?(?:\d+\s*[ºo°ª]\s*)?(?:termo|contrato|conv[eê]nio|compromisso|doa[çc][ãa]o|distrato|prorroga|"
                 r"apostilamento|rescis|aditiv|acordo|parceria|autoriza)|\bextrato_aditivo|\bdistrato\b|prorroga[çc][ãa]o de of[íi]cio|"
                 r"^\W*termo aditivo\b|apostilamento", tit):
        return "extrato/ato de execução de parceria já firmada — não é oportunidade"
    if re.search(r"(?i)\bextratos? (?:de |do |da |dos |das )?(?:fomento|colabora[çc][ãa]o|termos?\b)|parceria celebrada|"
                 r"dispensa de chamamento|inexigibilidade|resultado de julgamento|^\W*(?:\S+ — )?(?:aviso de )?retifica[çc][ãa]o\W*$|"
                 r"aviso de prorroga[çc][ãa]o\W*$", tit):
        return "extrato/resultado/dispensa de parceria — ato de execução, não é oportunidade"
    if re.search(r"(?i)convoca[çc][ãa]o (?:de|para) assembl|assembleia geral (?:ordin|extraordin)|edital de convoca[çc][ãa]o de assembl|"
                 r"\bbazar\b", tit):
        return "assembleia/bazar — não é oportunidade"
    if OS_CONTRATO_DE_GESTAO.search(t) and not re.search(r"(?i)sociedade civil|\bosc", tit):   # 16/10: só OS de verdade
        return "Organização Social (contrato de gestão) — acompanhar, não é oportunidade da associação"
    if "credenciamento" in t.lower() and SAUDE_SERVICO.search(f"{t} {r.get('orgao') or ''}") and not re.search(r"(?i)sociedade civil|\bosc", tit):
        return "credenciamento de prestadores — não é fomento a OSC"
    if not r.get("fim") and ANO_ANTERIOR.search(tit) and not re.search(r"\b202[6-9]\b", tit):
        return "edital de ano anterior, sem prazo vigente"
    # 10/12/2026 (verificação externa da fila inteira, 990 livros no Chrome): os padrões de ruído que voltaram descartados
    for rx, motivo in RUIDO_TITULO_1012:
        if rx.search(tit):
            return motivo
    if any(CONCURSO_DE_SERVIDOR.search(str(r.get(k) or "")) for k in ("url", "link_oficial", "link_divulgacao")):
        return "ato de concurso para servidor — não é recurso para a associação"
    for rx, motivo in RUIDO_ENDERECO_3112:
        if any(rx.search(str(r.get(k) or "")) for k in ("url", "link_oficial", "link_divulgacao")):
            return motivo
    for rx, motivo in RUIDO_ENDERECO_1012:
        if rx.search(_u) and not TITULO_DE_EDITAL.search(tit):
            return motivo
    for rx, motivo in NAO_OPORTUNIDADE:
        if rx.search(tit if "listagem" in motivo else t):
            if "credenciamento" in motivo and PERMITE_CREDENCIAMENTO.search(t) and not SAUDE_SERVICO.search(t):
                continue                                   # credenciamento de OSC para parceria vale; serviço de saúde, não
            return motivo
    return None


# — repositorio_unico.py · municipio_pelo_endereco
def municipio_pelo_endereco(url: str) -> bool:
    """16/10/2026: o rótulo do endereço só indica município quando É um município daquele estado (lista do IBGE) —
    'mapacultural.pe.gov.br' é a plataforma ESTADUAL de Pernambuco, não um município."""
    m = re.search(r"https?://(?:[\w-]+\.)*?([\w-]+)\.([a-z]{2})\.(?:gov|leg)\.br", str(url or ""))
    if not (m and m.group(2).upper() in UFS) or _ROTULO_ESTADUAL.match(m.group(1)):
        return False
    if not _MUN_POR_UF:
        for nome, ufs in ((_j(ROOT / "config/missao/municipios_brasil.json", {}) or {}).get("municipios") or {}).items():
            for u in ufs:
                _MUN_POR_UF.setdefault(u, set()).add(re.sub(r"[^a-z]", "", nome))
        _MUN_POR_UF.setdefault("-", set())
    return re.sub(r"[^a-z]", "", m.group(1).lower()) in _MUN_POR_UF.get(m.group(2).upper(), set())


# — repositorio_unico.py · uf_por_municipio
def uf_por_municipio(texto: str) -> str | None:
    """15/10 (ciclo 4): UF pelo NOME do município (lista do IBGE) quando o texto diz 'Prefeitura/Município/Câmara/Diário
    Oficial de X' ou 'X (UF)'; homônimos em mais de um estado não decidem (fica sem UF)."""
    return _municipio_citado(texto)[0]


def _municipio_citado(texto: str) -> tuple[str | None, str]:
    """A UF e o nome do município que o texto cita (o nome fica vazio quando a prova é a sigla entre parênteses)."""
    import unicodedata
    sem = lambda s: "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn")
    t = sem(texto)
    m = re.search(r"\(([a-z]{2})\)", t)
    if m and m.group(1).upper() in UFS and re.search(r"(?i)prefeitura|munic[íi]pio|di[áa]rio oficial de|c[âa]mara", texto):
        return m.group(1).upper(), ""
    if not _MUN_BR:
        _MUN_BR.update((_j(ROOT / "config/missao/municipios_brasil.json", {}) or {}).get("municipios") or {"-": []})
    _ed = re.match(r"\s*edital (?:de |do |da )?([a-z' -]{3,40}?) 20\d\d\b", t)          # 15/10 (ciclo 7): "Edital Itagibá 2026"
    if _ed:
        if not _MUN_BR:
            _MUN_BR.update((_j(ROOT / "config/missao/municipios_brasil.json", {}) or {}).get("municipios") or {"-": []})
        _u = _MUN_BR.get(_ed.group(1).strip())
        if _u and len(_u) == 1:
            return _u[0], _ed.group(1).strip()
    for mm in re.finditer(r"(?:prefeitura(?: municipal)?|municipio|camara municipal|diario oficial|fundo municipal de [a-z ]{3,30}?) de ([a-z' -]{3,40})", t):
        nome = mm.group(1).strip()
        if mm.group(0).startswith("fundo"):                 # 25/12/2026: «O Fundo Municipal de | Fundo Municipal de Saúde de Posse», o título
            nome = re.sub(r"^saude(?: de |$)", "", nome)    # cortado: Saúde é o assunto do fundo, e não a cidade da Bahia
        for k in range(len(nome.split()), 0, -1):          # o nome mais longo que existir na lista
            cand = " ".join(nome.split()[:k])
            ufs = _MUN_BR.get(cand)
            if ufs:
                return (ufs[0] if len(ufs) == 1 else None), cand
    return None, ""


# 10/11/2026 (titular): o município nos TÍTULOS E ENDEREÇOS dos mapas de site — «tupaciguara mg edital 01 2026…»,
# «ribeirao pires pnab 006 2026…», «…/editais/jequie-ba-premiacao…» (os livros que entraram pela leitura dos mapas de site
# chegavam sem «Prefeitura de X» e passavam pela regra). O título que começa pelo nome de um ESTADO é estadual (fica).
_ESTADOS_NOMES = ("acre", "alagoas", "amapa", "amazonas", "bahia", "ceara", "distrito federal", "espirito santo", "goias", "maranhao",
                  "mato grosso do sul", "mato grosso", "minas gerais", "para", "paraiba", "parana", "pernambuco", "piaui", "rio de janeiro",
                  "rio grande do norte", "rio grande do sul", "rondonia", "roraima", "santa catarina", "sao paulo", "sergipe", "tocantins")


def _sem_acento(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()


# 25/12/2026 (R52): o nome que abre o título só prova a cidade quando não pode ser outra coisa. «Saúde abre credenciamento» (Anápolis),
# «Patrocínio de projetos» (Instituto Unimed) e «Valparaíso lança editais da PNAB» (a de Goiás) saíam como cidades da Bahia, de Minas e de São Paulo
_SITE_DE_GOIAS = re.compile(r"(?i)https?://(?:[\w-]+\.)*(?:goias\.gov|go\.(?:gov|leg|jus|mp|def|tc)|mpgo\.mp|tjgo\.jus)\.br(?![\w.-])")


@lru_cache(maxsize=1)
def _nomes_que_nao_provam() -> frozenset[str]:
    """As palavras comuns, as pessoas e as empresas com nome de cidade (config/missao/municipios_brasil.json)."""
    listas = _j(ROOT / "config/missao/municipios_brasil.json")["nomes_que_nao_provam"]
    return frozenset(n.strip() for k, v in listas.items() if k != "o_que_e" for n in v.split(","))


@lru_cache(maxsize=1)
def _nomes_curtos_de_goias() -> frozenset[str]:
    """O começo do nome dos municípios goianos: «Valparaíso», «Corumbá» e «Divinópolis» são também o nome inteiro de uma cidade de outro estado."""
    goianos = [n.split() for n, ufs in _j(ROOT / "config/missao/municipios_brasil.json")["municipios"].items() if "GO" in ufs]
    return frozenset(" ".join(g[:k]) for g in goianos for k in range(1, len(g)))


def cidade_no_slug(titulo: str, url: str | None = None) -> tuple[str, str] | None:
    """O município (e a UF) num título de endereço ou no caminho do endereço: «cidade uf …» ou, no título todo em minúsculas
    (o endereço feito título), o nome que abre o título — só quando o nome existe numa única UF e não é palavra comum, nome de
    pessoa ou empresa, nem o nome curto de um município goiano. None se não houver."""
    if not _MUN_BR:
        _MUN_BR.update((_j(ROOT / "config/missao/municipios_brasil.json", {}) or {}).get("municipios") or {"-": []})
    ufs_min = {u.lower() for u in UFS}
    candidatos = []
    tit = str(titulo or "")
    if tit and tit == tit.lower():                                   # o título que é o endereço (todo em minúsculas)
        candidatos.append(tit)
    caminho = re.sub(r"https?://[^/]+", "", str(url or ""))
    if caminho:
        candidatos.append(caminho.rstrip("/").rsplit("/", 1)[-1])
    for bruto in candidatos:
        t = re.sub(r"[^a-z0-9 ]", " ", _sem_acento(bruto).replace("-", " ").replace("_", " "))
        t = " ".join(t.split())
        if not t or any(t.startswith(e + " ") or t == e for e in _ESTADOS_NOMES):
            continue
        tok = t.split()
        for i in range(1, len(tok)):                                  # «cidade uf»: a sigla logo depois do nome (em qualquer ponto)
            if tok[i] in ufs_min:
                for k in range(min(i, 5), 0, -1):
                    nome = " ".join(tok[i - k:i])
                    if len(nome) >= 4 and tok[i].upper() in (_MUN_BR.get(nome) or []):
                        return nome, tok[i].upper()
        for k in range(min(len(tok), 5), 0, -1):                      # o nome que abre o título (numa só UF)
            nome = " ".join(tok[:k])
            ufs = _MUN_BR.get(nome) or []
            if len(nome) >= 5 and len(ufs) == 1:
                if nome in _nomes_que_nao_provam() or nome in _nomes_curtos_de_goias():
                    break
                return nome, ufs[0]
    return None


# — repositorio_unico.py · municipal_fora_de_goias
def municipal_fora_de_goias(r: dict, uf_agregador: str | None = None) -> str | None:
    """Identifica oportunidade MUNICIPAL de fora de Goiás (UF determinada e diferente de GO). 14/10/2026 (titular): roda a
    CADA rodada — só Goiás tem oportunidades municipais; de outros estados, só estaduais (e nacionais/internacionais).
    A municipal de outro estado é DESCARTADA do sistema (estado fechada: sai das abertas, da tela, das filas e não ganha
    livro). Sem UF determinada, fica (há municípios homônimos)."""
    t = f"{r.get('titulo') or ''} {r.get('orgao') or ''}"
    _do = re.search(r"(?i)di[áa]rio oficial d[eoa] ([\wÀ-ú' -]{3,40}?) \(([A-Z]{2})\)", t)   # 17/10: "Diário Oficial de X (UF)"
    if _do and _do.group(2).upper() not in ("GO", "DF") and \
            re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", _do.group(1)).encode("ascii", "ignore").decode().lower()) not in _CAPITAIS_SEM_ESPACO:
        return f"município de outro estado ({_do.group(2).upper()}, não capital)"
    # 31/12/2026: o órgão do Diário da União diz o estado e a cidade («Prefeituras/Estado de São Paulo/Prefeitura Municipal de Jales»); o nome
    # do estado passava por capital (São Paulo, Rio de Janeiro), e 47 avisos dessas cidades entraram
    _pr = re.search(r"(?i)prefeituras/estado d[eoa]s? ([^/]+)/prefeitura municipal\s+(?:d[eoa]s? )?([^/]+)", str(r.get("orgao") or ""))
    _est = next((sig for nome, sig in _ESTADOS if _pr and re.fullmatch(nome, _pr.group(1).strip().lower())), "")
    if _pr and _est not in ("", "GO", "DF") and \
            re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", _pr.group(2)).encode("ascii", "ignore").decode().lower()) not in _CAPITAIS_SEM_ESPACO:
        return f"município de outro estado ({_est}, não capital)"
    # 16/10/2026: órgão ESTADUAL nunca é municipal (a menos que o texto traga a prefeitura); o DF inteiro é a capital
    if re.search(r"(?i)secretaria (?:de|da) estado|governo d[eo] estado|governo de (?!munic)|do estado d[eo]|\bestadual\b|"
                 r"\bsecult[- ](?:[a-z]{2})\b|assembleia legislativa|tribunal de justi[çc]a|minist[ée]rio p[úu]blico", t) \
            and not re.search(r"(?i)prefeitura|munic[íi]pio d[eoa]|c[âa]mara municipal|secretaria municipal|fundo municipal", t):
        return None
    if str(r.get("uf") or "").upper() == "DF" or re.search(r"(?i)\bdistrito federal\b|\bbras[íi]lia\b", t):
        return None
    if str(r.get("nivel") or r.get("abrangencia") or "").lower() not in ("estadual", "federal", "nacional", "internacional"):
        _sl = cidade_no_slug(str(r.get("titulo") or ""), r.get("url") or r.get("link_divulgacao"))
        if _sl and not any(_SITE_DE_GOIAS.match(str(r.get(k) or "")) for k in ("url", "link_oficial", "link_divulgacao")):
            _nome, _uf = _sl
            _texto = f"{r.get('orgao') or ''} {r.get('titulo') or ''} {r.get('url') or ''}"
            # fica: Goiás, o DF, a capital de outro estado e o ato de vários municípios com a capital incluída
            if _uf not in ("GO", "DF") and re.sub(r"[^a-z]", "", _nome) not in _CAPITAIS_SEM_ESPACO and not capital_citada(_texto) \
                    and not _municipio_goiano(_texto):
                return f"município de outro estado ({_uf}, não capital) — {_nome}"
    municipal = str(r.get("nivel") or "").lower() == "municipal" or bool(_MUN.search(t)) or \
        any(municipio_pelo_endereco(u) for u in (r.get("url"), r.get("link_oficial")))   # 15/10: pelo endereço
    if not municipal or str(r.get("nivel") or "").lower() in ("estadual", "federal", "internacional"):
        return None
    if _municipio_goiano(f"{r.get('orgao') or ''} {r.get('titulo') or ''}"):
        return None                                    # 14/10: cita um dos 246 municípios de Goiás → é de Goiás (fica)# 14/10 (titular): municipais das CAPITAIS de outros estados ficam
    if capital_citada(f"{r.get('orgao') or ''} {r.get('titulo') or ''} {r.get('url') or ''}"):
        return None
    for _u in (r.get("url"), r.get("link_oficial")):     # 16/10: a capital também pelo ENDEREÇO (palmas.to.gov.br)
        _m = re.search(r"https?://(?:[\w-]+\.)*?([\w-]+)\.([a-z]{2})\.(?:gov|leg)\.br", str(_u or ""))
        if _m and re.sub(r"[^a-z]", "", _m.group(1)) in _CAPITAIS_SEM_ESPACO:
            return None
    uf = str(r.get("uf") or uf_agregador or "").upper()
    if uf == "BR":                                     # 17/10: "BR" é nacional, não é estado
        uf = ""
    _citada, _nome = _municipio_citado(f"{r.get('titulo') or ''} {r.get('orgao') or ''}")
    if _nome in _nomes_curtos_de_goias():              # 25/12/2026: «Prefeitura de Valparaíso», sem outra prova, pode ser a de Goiás
        _citada = None
    if uf == "GO":
        # 10/11/2026 (titular): a UF «GO» que vem do replicador não vale contra o município nomeado — «Município de Gouveia»
        # (MG), «Município de São Caitano» (PE): o texto nomeia uma cidade de outro estado (e nenhuma de Goiás, já conferido)
        if _citada and _citada != "GO":
            uf = _citada
    if uf not in UFS:
        uf = _citada or uf
    if uf not in UFS:
        m = _DOM_UF.search(f"{r.get('link_oficial') or ''} {r.get('url') or ''}")
        uf = m.group(1).upper() if m and m.group(1).upper() in UFS else ""
    if uf not in UFS:                                  # nome do estado por extenso no endereço ou no título (um só)
        txt = re.sub(r"[-_/]", " ", f"{r.get('url') or ''} {r.get('link_oficial') or ''} {r.get('titulo') or ''}".lower())
        achados = {sig for nome, sig in _ESTADOS if nome not in ("para", "pará", "acre") and re.search(rf"\b{nome}\b", txt)}   # 14/10: "para" é preposição
        if len(achados) == 1:
            uf = achados.pop()
    if uf and uf != "GO":
        # 17/10/2026 (titular): SEM CIDADE VERIFICADA NÃO SE ELIMINA — deve ser estadual. Só sai quando o município é
        # NOMEADO (no texto ou no endereço do site oficial); "Chamamento Público nº 005/2026 (BA)" sem cidade fica.
        _cid = cidade_verificada(r)
        if not _cid:
            return None
        if _cid not in ("nomeado no texto",) and _municipio_goiano(f"município de {_cid}"):
            return None                                # a cidade nomeada é de Goiás: fica
        return f"arquivada: municipal fora de Goiás ({uf}) — o livro fica guardado na Biblioteca"
    return None


_PREFEITURA_DE = re.compile(r"\b(?:prefeitura(?: municipal)?|municipio|camara municipal|secretaria municipal de [a-z ]{3,30}?|"
                            r"fundo municipal de [a-z ]{3,30}?) (?:de |do |da )?([a-z][a-z ]{3,60})")


def cidade_do_titulo_provada(titulo: str, prova: str) -> tuple[str, str] | None:
    """24/12/2026 (R52): o município citado no MEIO do título («edital ciclo carnavalesco de garanhuns 2027», «Guia de Captação
    em Araçariguamaaté 05 de fev.») só vale com a segunda prova: o texto certificado do próprio edital diz «Prefeitura de X» ou
    «Município de X» com o mesmo nome. Nome numa única UF; sem as duas provas não se elimina (17/10/2026)."""
    if not _MUN_BR:
        _MUN_BR.update((_j(ROOT / "config/missao/municipios_brasil.json", {}) or {}).get("municipios") or {"-": []})
    if not TITULO_DE_EDITAL.search(str(titulo or "")):                 # a notícia que só cita a cidade não é o ato da prefeitura
        return None
    limpo = lambda s: " ".join(re.sub(r"[^a-z0-9 ]", " ", _sem_acento(s).replace("-", " ")).split())  # noqa: E731
    # o agregador cola o prazo no nome da cidade («Araçariguamaaté 05 de fev. de 2027»)
    tit = f" {limpo(re.sub(r'at[ée] (?=[0-9]{1,2} de [a-zç]{3})', ' ', str(titulo or '')))} "
    for m in _PREFEITURA_DE.finditer(limpo(prova)):
        tok = m.group(1).split()
        for k in range(min(len(tok), 6), 0, -1):                       # o nome mais longo que existir na lista
            nome = " ".join(tok[:k])
            ufs = _MUN_BR.get(nome)
            if ufs:
                onde = tit.find(f" {nome} ")
                if onde < 0 or len(nome) < 4:
                    break
                resto = tit[onde:].split()                             # «São Miguel das Matas» no título vale mais que «São Miguel»
                for j in range(min(len(resto), 6), len(nome.split()), -1):
                    if _MUN_BR.get(" ".join(resto[:j])):
                        nome = " ".join(resto[:j])
                        ufs = _MUN_BR[nome]
                        break
                if len(ufs) == 1:
                    return nome, ufs[0]
                break
    return None


# — repositorio_unico.py · cidade_verificada
def cidade_verificada(r: dict) -> str | None:
    """O nome do município, quando o texto ou o endereço do site oficial o NOMEIA; senão None (não se elimina)."""
    t = f"{r.get('titulo') or ''} {r.get('orgao') or ''}"
    for m in _CIDADE_NOMEADA.finditer(t):
        nome = re.split(r"\s+[-—–(|:,]|\s+-\s+|\s{2,}", m.group(1).strip())[0].strip()
        if nome_de_cidade(nome.split()):                # 25/12/2026: «Fundo Municipal dos Direitos da Criança» não nomeia cidade nenhuma
            return nome
    if uf_por_municipio(t):                            # cita pelo nome um município conhecido
        return "nomeado no texto"
    # PELO ENDEREÇO DO SITE OFICIAL: a parte do domínio é o NOME de um município daquela UF (lista do IBGE) — juatuba.mg.gov.br
    # é a Prefeitura de Juatuba; fapesc.sc.gov.br não (FAPESC não é município). Não vale para fonte/entidade nacional
    # (ABCR, Querido Diário, associação, instituto, fundação): a página guardada no livro dela é só exemplo.
    if re.search(r"(?i)querido di[áa]rio|\babcr\b|associa[çc][ãa]o|instituto|funda[çc][ãa]o|— oportunidades", t) and not _MUN.search(t):
        return None
    if not _MUN_BR:
        _MUN_BR.update((_j(ROOT / "config/missao/municipios_brasil.json", {}) or {}).get("municipios") or {"-": []})
    import unicodedata as _ud
    _sem = lambda x: re.sub(r"[^a-z]", "", _ud.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower())  # noqa: E731
    for u in (r.get("url"), r.get("link_oficial")):
        _m = re.search(r"https?://(?:[\w-]+\.)*?([a-z-]{3,})\.([a-z]{2})\.(?:gov|leg)\.br", str(u or ""))
        if not _m or _m.group(2) == "go":
            continue
        rot, ufd = _sem(_m.group(1)), _m.group(2).upper()
        if not _MUN_POR_ROTULO:
            for nome, ufs in _MUN_BR.items():
                _MUN_POR_ROTULO.setdefault(_sem(nome), []).append((nome, set(ufs if isinstance(ufs, list) else [ufs])))
        for nome, ufs in _MUN_POR_ROTULO.get(rot, []):
            if ufd in ufs:
                return nome
    return None


# — regra_abrangencia.py · _sem
def _sem(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "").lower()) if not unicodedata.combining(c))


# — regra_abrangencia.py · _capitais
@lru_cache(maxsize=1)
def _capitais() -> dict:
    T = json.loads((ROOT / "config/missao/territorio_goias.json").read_text(encoding="utf-8"))
    return {_sem(v["capital"]): uf for uf, v in (T.get("outros_estados") or {}).items() if v.get("capital")}


# — regra_abrangencia.py · capital_citada
def capital_citada(texto: str) -> str | None:
    """UF da capital de outro estado citada como município ('prefeitura/município/câmara/diário oficial de X' ou
    'X/UF', 'X (UF)', 'X - UF'); None se não houver."""
    t = _sem(texto)
    for cap, uf in _capitais().items():
        c = re.escape(cap)
        if re.search(rf"\b(?:prefeitura|municipio|camara|diario oficial|secretaria municipal [a-z ]{{0,40}})(?: municipal)? (?:de |do |da )?{c}\b", t) \
                or re.search(rf"\b{c}\s*(?:[-/(—–]\s*){uf.lower()}\b", t) \
                or re.search(rf"\b(?:secretaria|fundacao|fundo|instituto|agencia) municipal\b.{{0,80}}\b{c}\b|\b{c}\b.{{0,40}}\bmunicipal\b", t):
            return uf                                  # 16/10: "Secretaria Municipal de Cultura — São Paulo", "MUNICIPIO DE CURITIBA"
    return None


# — atos_diario.py · sem_acento
def sem_acento(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "")
    return "".join(c for c in t if not unicodedata.combining(c))


# — pncp_osc.py · _N
def _N(t) -> str:
    return sem_acento(str(t or "")).upper()


# — pncp_osc.py · portao_associacao
def portao_associacao(m: dict, T: str) -> str | None:
    """15/10/2026 (titular): o motivo de RUÍDO quando a publicação não é captação de recursos para associação."""
    T = T.replace("CREDECIAMENTO", "CREDENCIAMENTO")
    # 16/11/2026 (C-03): o aviso de licitação não é oportunidade (3 chegaram ao Farol pelo diário municipal)
    if re.search(r"AVISO DE (?:CONTRATACAO DIRETA|ANULACAO|DISPENSA|INEXIGIBILIDADE|REVOGACAO DE LICITACAO)", T):
        return "aviso de licitação (contratação direta, dispensa, inexigibilidade ou anulação) — não é captação de recursos para associação"
    if re.search(r"CONTRATACAO DE VAGAS|CONTRATAC(?:AO|OES) ONEROSA(?! DE ASSOCIAC)", T) and \
            not re.search(r"ACOLHIMENTO|LONGA PERMANENCIA|\bILPIS?\b|COMUNIDADES? TERAPEUTIC", T):   # ILPI: a regra própria decide
        return "contratação de vagas ou serviço (contrato) — não é captação de recursos para associação"
    if re.search(r"\bESTUDANTES?\b|\bALUNOS?\b|ENSAIOS? FOTOGRAFIC|FOTOGRAFOS?|PARLAMENTO JOVEM|PARLAMENTO EM ACAO", T) \
            and not re.search(r"ORGANIZAC(?:AO|OES) DA SOCIEDADE CIVIL|\bOSCS?\b|ASSOCIAC(?:AO|OES)|ENTIDADES?|GREMIOS?", T):
        return "seleção para pessoas físicas (estudantes, fotógrafos) — não é captação para associação"
    mod = _N(m.get("modalidade"))
    # 15/10 (expurgo): parceria com OSC também é publicada no PNCP como dispensa/inexigibilidade e cita "serviços" —
    # com sinal FORTE de MROSC, os vetos de modalidade, compra e PNAE não se aplicam (território e pessoa física, sim)
    osc_forte = bool(re.search(r"13\.?019|TERMO DE (?:FOMENTO|COLABORACAO)|ORGANIZAC(?:AO|OES) DA SOCIEDADE CIVIL|\bOSCS?\b|MROSC|"
                               r"TERMO DE EXECUCAO CULTURAL", T))
    if not osc_forte and re.search(r"PREGAO|CONCORRENCIA|LEILAO|DIALOGO COMPETITIVO|\bDISPENSA\b", mod):
        return f"modalidade de compra ({m.get('modalidade')}) — licitação, não captação de recursos para associação"
    if not osc_forte and COMPRA.search(T) and not re.search(r"DOACAO|TERMO DE (?:FOMENTO|COLABORACAO)|PREMIO|PREMIACAO", T):
        return "compra, fornecimento ou contratação de empresa — licitação, não captação de recursos para associação"
    if re.search(r"JORNALIS|PREMIO DE COMUNICACAO|PREMIO DE REPORTAGEM|TRABALHOS ACADEMICOS|MONOGRAFIAS?|SERVIDORES PUBLICOS", T) \
            and not re.search(r"ORGANIZAC(?:AO|OES) DA SOCIEDADE CIVIL|\bOSCS?\b|ASSOCIAC(?:AO|OES)|ENTIDADES?", T):
        return "prêmio ou seleção para pessoas físicas (jornalistas, pesquisadores, servidores) — não é captação para associação"
    if PNAE.search(T) and not osc_forte and not re.search(r"(?:AUTORIZACAO|CESSAO|PERMISSAO|CONCESSAO) DE USO", T):
        return "compra da agricultura familiar (PNAE) — não é captação de recursos para associação"
    uf_ = str(m.get("uf") or "").upper()
    mun_ = _N(m.get("municipio")) or (lambda mo: mo.group(1).strip() if mo else "")(
        re.search(r"(?:MUNICIPIO|PREFEITURA MUNICIPAL|CAMARA MUNICIPAL|FUNDO MUNICIPAL DE [A-Z ]{3,40}?) DE ([A-Z ]{3,40})", _N(m.get("orgao"))))
    goias_ou_capital = uf_ == "GO" or mun_ in CAPITAIS_N
    if re.search(r"CREDENCIAMENTO|CONTRATACAO DE VAGAS", T) and re.search(r"ACOLHIMENTO|LONGA PERMANENCIA|\bILPIS?\b|COMUNIDADES? TERAPEUTIC", T) \
            and not re.search(r"EMPRESAS? ESPECIALIZADA|PESSOAS? FISICA|PROFISSIONA(?:L|IS) D", T):
        # 15/10/2026 (titular): ILPI, acolhimento e comunidade terapêutica FICAM — só em Goiás e nas capitais
        return None if goias_ou_capital else "credenciamento de ILPI/acolhimento/comunidade terapêutica fora de Goiás e das capitais"
    if "CREDENCIAMENTO" in T and re.search(r"PRESTACAO DE SERVICOS?|ATENDIMENTO (?:A|DE|AOS?)|VAGAS?|SERVICOS? DE SAUDE|SERVICOS? MEDIC|RESIDENCIA", T) \
            and not re.search(r"TERMO DE (?:FOMENTO|COLABORACAO)|13\.019|DOACAO|PREMIO|PREMIACAO|RECICLA|CATADOR", T):
        return "credenciamento de entidade para prestar serviço remunerado (contrato, Lei 14.133) — não é captação de recursos"
    uf, mun = str(m.get("uf") or "").upper(), _N(m.get("municipio"))
    if not mun:                                          # "MUNICIPIO DE NAZARENO" no nome do órgão
        mo = re.search(r"(?:MUNICIPIO|PREFEITURA MUNICIPAL|CAMARA MUNICIPAL|FUNDO MUNICIPAL DE [A-Z ]{3,40}?) DE ([A-Z ]{3,40})", _N(m.get("orgao")))
        mun = mo.group(1).strip() if mo else ""
    municipal = m.get("esfera") == "M" or bool(re.search(r"MUNICIPIO|PREFEITURA|FUNDO MUNICIPAL|CAMARA MUNICIPAL|SECRETARIA MUNICIPAL|"
                                                          r"CONSORCIO (?:INTER)?MUNICIPAL|CONSORCIO MULTIFINALITARIO|CONSORCIO PUBLICO", _N(m.get("orgao"))))
    if municipal and uf and uf != "GO" and mun not in CAPITAIS_N:
        return f"município de outro estado ({mun.title() or '?'}/{uf}) — municipais só de Goiás e das capitais"
    return None


# — pncp_osc.py · veredito_por_titulo
def veredito_por_titulo(titulo: str, url: str = "", uf: str | None = None, fim: str | None = None) -> str | None:
    """15/10/2026: o MESMO portão para registros antigos do PNCP (só título, órgão e UF): devolve o motivo de ruído."""
    orgao, _, obj = str(titulo or "").partition(" — ")
    uf = uf or uf_por_municipio(orgao)
    mo = re.search(r"(?:MUNICIPIO|PREFEITURA MUNICIPAL|CAMARA MUNICIPAL|FUNDO MUNICIPAL DE [A-Z ]{3,40}?) DE ([A-Z ]{3,40})", _N(orgao))
    m = {"titulo": titulo, "objeto": obj or titulo, "orgao": orgao, "uf": uf, "municipio": mo.group(1).title() if mo else None,
         "esfera": "M" if re.search(r"MUNICIP|PREFEIT|CAMARA MUNICIPAL|CONSORCIO", _N(orgao)) else None, "encerramento": fim}
    return portao_associacao(m, _N(f"{titulo}"))
