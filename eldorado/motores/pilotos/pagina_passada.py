"""O Espião não traz página velha nem notícia do que já aconteceu (22/12/2026, auditoria).

Em dezembro, 1.690 dos 2.213 livros novos vieram do Espião e 18 eram válidos: qualquer página com «edital» e «ONG» entrava,
e o Claude no Chrome gastava a leitura para dizer «notícia de 2013» ou «resultado já divulgado». Este filtro age ANTES de a
página virar livro (nenhum livro é dispensado por ele: R11 e R39 seguem só com o Chrome) e só em dois casos:

  passada   a última data escrita na página tem mais de um ano, ou o endereço/título é de um ano anterior (passados 120 dias da
            virada), sem nenhuma data futura
  depois    o título é de resultado, homologação, prestação de contas, carreira, estatuto, artigo de «como fazer»

A página com sinal de fluxo contínuo ou de programa de doação passa sempre. Medido nos 1.506 livros do Espião com o parecer do
Chrome: barra 260 dos 1.449 que não serviam (18%) e nenhum edital válido (o único «válido» barrado é um artigo jurídico de
2010). O gabarito está em testes/dados/espiao_vereditos.json; mudar a regra sem passar por ele não passa no teste."""
from __future__ import annotations

import re
from datetime import date, timedelta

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


def conferir(titulo: str, url: str, texto: str, hoje: date | None = None) -> str | None:
    """O filtro sobre a página lida. Sem a biblioteca das datas, só o título e o endereço decidem."""
    hoje = hoje or date.today()
    try:
        from ..leitura.enriquecer import datas
        ds = [x["data"] for x in datas(texto or "", limite=200)]
    except Exception:  # noqa: BLE001 — sem as datas a página não é julgada pela idade
        return motivo(titulo, "", [], hoje, texto or "")
    return motivo(titulo, url, ds, hoje, texto or "")
