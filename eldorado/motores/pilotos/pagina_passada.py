"""O Espião não traz página velha nem notícia do que já aconteceu (22/12/2026, auditoria).

Em dezembro, 1.690 dos 2.213 livros novos vieram do Espião e 18 eram válidos: qualquer página com «edital» e «ONG» entrava,
e o Claude no Chrome gastava a leitura para dizer «notícia de 2013» ou «resultado já divulgado». Este filtro age ANTES de a
página virar livro (nenhum livro é dispensado por ele: R11 e R39 seguem só com o Chrome) e só em três casos:

  passada   a última data escrita na página tem mais de um ano, ou o endereço/título é de um ano anterior (passados 120 dias da
            virada), sem nenhuma data futura
  depois    o título é de resultado, homologação, prestação de contas, carreira, estatuto, artigo de «como fazer»
  outra     (24/12/2026) nem o título nem o endereço nomeiam uma chamada, e a página não mostra prazo de inscrição: o título é de
            curso, evento, artigo, página institucional ou notícia do que alguém fez, ou o endereço é de matéria ou arquivo que fala
            de valores e datas de outra coisa; e o concurso público, a vaga e o relatório do mês, qualquer que seja o prazo

A página com sinal de fluxo contínuo ou de programa de doação passa sempre. Medido nos 1.506 livros do Espião com o parecer do
Chrome: barra 260 dos 1.449 que não serviam (18%) e nenhum edital válido (o único «válido» barrado é um artigo jurídico de
2010); o terceiro caso barra mais 91 dos 619 descartes que ainda passavam (15%; em dezembro, 47 de 208), nenhum dos 51 livros
bons que o Espião trouxe até hoje e, pelo título, nenhum dos 650 livros bons dos outros motores. O gabarito está em
testes/dados/espiao_vereditos.json; mudar a regra sem passar por ele não passa no teste."""
from __future__ import annotations

import re
from datetime import date, timedelta
from urllib.parse import unquote, urlsplit

DIAS = 365
VIRADA_DIAS = 120   # 24/12/2026: o ano só «passou» 120 dias depois da virada (a mesma folga de descoberta/mapa_original.passada): em
# 1º de janeiro, toda página com «2026» no endereço ficaria de fora — o edital de dezembro com a inscrição aberta em janeiro
CONTINUO = re.compile(r"(?i)fluxo cont[íi]nuo|\bcont[íi]nu[oa]s?\b|perman(?:ente|entemente)|sem prazo de encerramento|em aberto|a qualquer (?:tempo|momento)|"
                      r"any ?time|rolling|year[- ]round|on an ongoing basis|todo o ano|ano todo|programa de doa|donor.program")
# no corpo da página só a frase inteira conta («melhoria contínua» e «quadro permanente» aparecem em qualquer notícia)
CONTINUO_NO_TEXTO = re.compile(r"(?i)fluxo cont[íi]nuo|(?:inscri[çc][õo]es|edital|chamada|cadastro|recebimento)[^.]{0,40}(?:permanente|cont[íi]nu)|"
                               r"permanentemente abert|sem prazo (?:de|para) (?:encerramento|inscri)|(?:enviad|inscri|submet|apresentad)[^.]{0,60}a qualquer "
                               r"(?:tempo|momento)|at any ?time|rolling basis|year[- ]round|on an ongoing basis|(?:durante|ao longo de) todo o ano|"
                               r"programa de doa|envie (?:o )?seu projeto")
DEPOIS = re.compile(
    r"(?i)resultado (?:final|preliminar|parcial|d[aeo])|lista d[aeo]s? (?:entidades |projetos |propostas )?(?:selecionad|contemplad|classificad|aprovad)|"
    r"homologa[çc]|projetos? (?:contemplad|selecionad)|(?:conhe[çc]a|veja) os (?:primeiros |projetos |vencedores|selecionad|contemplad)|\bfinalistas?\b|"
    r"\bvencedor(?:es|as?)?\b|\bvence\b|presta[çc][ãa]o de contas|relat[óo]rio (?:anual|de)|demonstra[çc][õo]es|rela[çc][õo]es com investidores|"
    r"governan[çc]a corporativa|^\s*(?:estatuto|carreiras?)\b|trabalhe conosco|\be-?book\b|\bcomo (?:doar|captar|fazer|multiplicar)|"
    r"o que (?:[ée]|s[ãa]o)\b|oportunidade de est[áa]gio|processo seletivo|sele[çc][ãa]o simplificada")
ANO = re.compile(r"(?<!\d)(20[12]\d)(?!\d)")
# 24/12/2026 (manutenção): «edital» e «entidades» no corpo não fazem da página uma chamada. Mesmo com os filtros de 22 e 23/12, metade do
# que o Claude no Chrome descartou em dezembro ainda passaria: «Quem somos», «Viacredi investe R$ 1 milhão», «Concurso BNB 2026: vagas»
CHAMADA = re.compile(
    r"(?i)edita(?:l|is)|chamad[ao]|chamament|sele[çc][ãa]o|selecion|pr[êe]mi|concurso|inscri|inscrev|convocat|(?<![a-z])calls?(?![a-z])|grant|award|"
    r"(?<![a-z])fund(?:s|ing|o|os)?(?![a-z])|(?<![a-z])fondos?(?![a-z])|program|patroc[ií]n|financ|fomento|doa[çc]|doar|bolsa|incentiv|"
    r"(?<![a-z])bandi?o?(?![a-z])|ausschreib|(?<![a-z])appel|f[öo]rder|subven|ayuda|regulament|(?<![a-z])appl(?:y|ication)|proposal|prize|"
    r"fellowship|apoi|projetos?|proje[ct]t?s?(?![a-z])|proyecto|credenciament|parceir|parceri|recurso|oportunidad|opportunit|capta[çc]|mentoria|"
    r"acelera|cadastr|diretriz|guidelines|(?<![a-z])faqs?(?![a-z])|perguntas (?:frequentes|e respostas)|preguntas|frequently asked")
CONCURSO = re.compile(
    r"(?i)\bconcursos?\b.{0,60}\b(?:vagas?|banca|fgv|prefeitura|minist[ée]rio|c[âa]mara|tribunal|sal[áa]rios?|bacen|bnb|p[úu]blico)\b|"
    r"\b\d+ vagas\b.{0,60}\b(?:sal[áa]rio|cargo|n[íi]vel|concurso)|\bvagas? (?:de|para) (?:emprego|n[íi]vel|cargo|trabalho)|\bconcursos$|"
    r"exame de sufici[êe]ncia")
DE_PROJETO = re.compile(r"(?i)projet|\bongs?\b|\boscs?\b|sociedade civil|entidades|organiza[çc][õo]es|institui[çc][õo]es|pr[êe]mi|"
                        r"edital d[eo] (?:fomento|chamamento)")
RELATORIO_DO_MES = re.compile(
    r"(?i)^\W*(?:janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro) (?:de )?20\d\d\W*(?:[-|–].*)?$")
# a página que diz como pedir pode ser a de um programa sem prazo: ela passa, mesmo com valores e datas de outra coisa
COMO_PEDIR = re.compile(
    r"(?i)inscreva-se|como (?:participar|solicitar|se inscrever|pedir|submeter|apresentar)|envi(?:e|ar) (?:o |a |seu |sua |uma? )?(?:proposta|projeto|"
    r"pedido|solicita[çc][ãa]o)|formul[áa]rio de (?:inscri|solicita|proposta)|quem pode (?:participar|solicitar|se inscrever|receber)|"
    r"podem (?:participar|se inscrever|solicitar|concorrer)|crit[ée]rios de (?:sele[çc][ãa]o|elegibilidade)|how to apply|eligib|who can apply|"
    r"submit (?:a|an|your)|solicitud|presentar (?:una |la |su )?propuesta")
# o endereço de matéria (a data ou a seção de notícias no caminho, a manchete inteira na última parte) ou de arquivo. A página de programa de
# uma empresa tem endereço curto («/troco-solidario», «/solidaria», «/curadoria») e nunca sai por aqui
DE_MATERIA = re.compile(
    r"(?i)/20[12]\d/(?:0?[1-9]|1[0-2])(?:/|$)|/20[12]\d-\d\d-\d\d|/(?:not[íi]cias?|news|blog|artigos?|materias?|post|geral|pol[íi]tica|cultura|economia|"
    r"cidades?)/[^/]+|\.(?:pdf|docx?|xlsx?|pptx?)$|/wp-content/uploads/|/(?:[^\W_]{2,}[-_](?:[^\W_][-_])*){5,}[^\W_]{2,}(?:\.\w{2,5})?/?$")
OUTRA_COISA = (
    ("curso ou evento", re.compile(
        r"(?i)\bcurso (?:gratuito|gr[áa]tis|online|de )|\bf[óo]rum\b|\bsummit\b|\bcongresso\b|\bsemin[áa]rio\b|"
        r"\bencontro (?:nacional|de|das|dos)|\bpalestra\b|\bworkshop\b|\bwebin[áa]r")),
    ("artigo", re.compile(r"(?i)\b(?:o que muda|como funciona|entenda|saiba (?:como|mais)|veja detalhes|exemplos? de|dicas? (?:de|para)|"
                          r"guia (?:completo|de|para)|comparison|perguntas para|qu[ée] es|tudo sobre)\b")),
    ("página institucional", re.compile(
        r"(?i)^\W*(?:sobre(?: n[óo]s)?|quem somos|about(?: us)?|contato|entre em contato|institucional|compliance|(?:portal da )?transpar[êe]ncia|"
        r"governan[çc]a|how (?:it|we) works?|como trabalhamos|o instituto|como ajudar|conselho consultivo|equipe|not[íi]cias|novidades|impacto|"
        r"conte[úu]do|sustentabilidade|responsabilidade social)\b\W*(?:$|[|–\-&])")),
    ("notícia do que alguém fez", re.compile(
        r"(?i)\b(?:celebra|completa|inaugura|invest(?:e|iu|ir[áa])|contempl(?:a|ou)|destina(?:m|ram|ou)?|recebe[mu]? (?:doa[çc]|pr[êe]mio)|arrecada|"
        r"participa d|refor[çc]a|fecha parceria|entrega(?:m|ram)?|conquista|ganha(?:r[áa])?|promove|re[úu]ne|chega a|firma parceria)\b")),
)


def motivo(titulo: str, url: str, datas: list[str], hoje: date, texto: str = "") -> str | None:
    """O motivo de a página ficar de fora, ou None. `datas` = as datas (ISO) escritas na página."""
    titulo = titulo or ""
    if DEPOIS.search(titulo):
        return "o título é do que já aconteceu (resultado, contas, artigo)"
    if CONTINUO.search(f"{titulo} {url}") or CONTINUO_NO_TEXTO.search(texto):
        return None
    ultima = max(datas, default="")
    if ultima >= hoje.isoformat():
        return None
    if ultima and ultima < (hoje - timedelta(days=DIAS)).isoformat():
        return "página parada: a última data tem mais de um ano"
    ano = max((int(a) for a in ANO.findall(f"{url} {titulo}")), default=0)
    if ano and ano < (hoje - timedelta(days=VIRADA_DIAS)).year:
        return "página de um ano anterior, sem data futura"
    return None


def outra_coisa(titulo: str, url: str, datas: list[str], hoje: date, prazo: bool, valor: bool, texto: str = "") -> str | None:
    """A página de outra coisa (`prazo` = ela mostra um prazo de inscrição; `valor` = fala de dinheiro). None quando pode ser uma chamada."""
    titulo = titulo or ""
    if CONCURSO.search(titulo) and not DE_PROJETO.search(titulo):
        return "concurso público ou vaga de trabalho"
    if RELATORIO_DO_MES.search(titulo):
        return "relatório do mês"
    endereco = urlsplit(url or "")
    caminho = re.sub(r"[-_/.+]+", " ", unquote(f"{endereco.path} {endereco.query}")).strip()
    if prazo or CHAMADA.search(titulo) or CHAMADA.search(caminho) or CONTINUO.search(f"{titulo} {url}") or CONTINUO_NO_TEXTO.search(texto):
        return None
    for nome, rx in OUTRA_COISA:
        if rx.search(titulo):
            return f"{nome}, sem chamada nem prazo"
    if DE_MATERIA.search(unquote(endereco.path)) and datas and (valor or max(datas) >= hoje.isoformat()) and not COMO_PEDIR.search(texto):
        return "valores e datas de outra coisa, sem chamada nem prazo"
    return None


def conferir(titulo: str, url: str, texto: str, hoje: date | None = None) -> str | None:
    """O filtro sobre a página lida. Sem a biblioteca das datas, só o título e o endereço decidem."""
    hoje, texto = hoje or date.today(), texto or ""
    try:
        from ..leitura.enriquecer import datas
        lidas = datas(texto, limite=200)
    except Exception:  # noqa: BLE001 — sem as datas a página não é julgada pela idade
        return motivo(titulo, "", [], hoje, texto)
    ds = [x["data"] for x in lidas]
    m = motivo(titulo, url, ds, hoje, texto)
    if m:
        return m
    from ...base.cartorio.certificacao import Pagina, localizar
    from ..leitura.normalizar import valores
    prazo = any(x.get("prazo") and x["data"] >= hoje.isoformat() for x in lidas) or localizar("Prazo de inscrição", [Pagina("", 1, texto)]) is not None
    return outra_coisa(titulo, url, ds, hoje, prazo, bool(valores(texto)), texto)
