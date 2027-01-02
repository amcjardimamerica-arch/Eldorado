"""O texto da própria página do financiador (02/01/2027, item 7 do parecer dos motores): a página que É o edital.

O motor abria a página do instituto e recolhia só os links. Quando a própria página diz «inscrições abertas até 15 de março», nenhum link leva a ela,
e o edital nunca entrava. Aqui a pergunta é uma só: esta página é a chamada de um edital? Precisa dizer as três coisas — a chamada, o público de
entidades e o prazo aberto — e ser de um edital só. A lista de editais não é: cada um tem o seu endereço, e o motor já segue os links.

Só lê; quem decide o prazo, os vetos e a entrega é o motor (canal/motor.py). Peça comum: liga-se com texto_da_pagina, na leitura do motor ou na fonte.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from urllib.parse import urljoin

from ..leitura.prazo_vigente import DATA, _e_rotulo, sem_acento
from .estrutura_site import TEXTO_GENERICO, _item_da_lista

# a chamada: a página convida a se inscrever, em português, inglês, espanhol, francês, alemão ou italiano (sem acento)
CHAMADA = re.compile(
    r"\binscric\w+ (?:\w+ ){0,3}?abert\w+|\b(?:estao |esta )?abert\w+ (?:\w+ ){0,3}?(?:inscric\w+|selecao|chamada)"
    r"|\binscric\w+ (?:\w+ ){0,4}?(?:ate|de|vao)\b|\binscric\w+:? \d|\binscrev\w+|\bsubmet\w+ |\bsubmissao"
    r"|\benvi\w+ (?:\w+ ){0,3}?(?:propostas?|projetos?|inscric\w+)|\b(?:recebe\w*|recebimento de) (?:\w+ )?(?:propostas|projetos|inscric\w+)"
    r"|\bchamada (?:publica|aberta|de|para)\b|\bchamamento publico|\bedital (?:\w+ )?(?:aberto|seleciona|vai selecionar|esta aberto)"
    r"|\bapplications? (?:\w+ ){0,3}?(?:open|due|deadline|accepted|close)\b|\b(?:accepting|submit\w*) (?:\w+ ){0,3}?(?:applications?|proposals?|letters?)"
    r"|\bapply (?:now|by|online|here|before)\b|\bcall for (?:\w+ )?(?:proposals|applications|projects)|\bopen call\b"
    r"|\brequest for (?:proposals|applications)|\bconvocatoria (?:\w+ )?abierta|\binscripci\w+ (?:\w+ )?abiert\w+|\bpostul(?:a|e|ar|aciones)\b"
    r"|\bappel a (?:projets|candidatures)|\bausschreibung|\bantrage? (?:\w+ ){0,3}?(?:einreichen|stellen)|\bbando\b"
    r"|\bpresentare (?:\w+ )?(?:domanda|progett\w+)")
NOME_DE_EDITAL = re.compile(r"\b(?:edital|premio|chamada|chamamento|selecao|convocatoria|calls?|grants?|awards?|prize|bando|appel|ausschreibung)\b")
# com entidade e prazo no texto, mas é outra coisa: o curso, o encontro, a vaga, a bolsa da pessoa
OUTRA_COISA = re.compile(r"\b(?:cursos?|oficinas?|capacitac\w+|formac\w+|congressos?|seminarios?|encontros?|forum|eventos?|palestras?"
                         r"|webinars?|workshops?|conference|training|vagas?|trabalhe|carreiras?|careers?|jobs?|estagios?|voluntari\w+|volunteers?|fellowships?|bolsas?|scholarships?|internships?|newsletter)\b")
FECHADA = re.compile(
    r"\b(?:inscric\w+|edital|chamadas?|selecao)\b[^.;\n]{0,80}?\b(?:encerrad[ao]s?|suspens[ao]s?|fechad[ao]s?)\b"
    r"|\bnao (?:ha|existem|temos) (?:\w+ ){0,3}?(?:editais|edital|chamadas?|inscric\w+)|\bnao (?:esta\w*|estamos) (?:\w+ )?(?:receb\w+|aceit\w+|abert\w+)"
    r"|\b(?:applications?|call|grants?|program(?:me)?)\b[^.;\n]{0,60}?\b(?:currently|now|are|is) closed\b"
    r"|\bno (?:\w+ )?open (?:calls?|grants?|opportunit\w+)|\bnot (?:\w+ )?(?:accepting|considering|open)\b|\bconvocatoria (?:\w+ )?cerrada"
    r"|\bapplications? (?:are )?by invitation|\b(?:apenas|somente|so) (?:\w+ ){0,2}?convidad\w+")
# quem pode pedir é a entidade
ENTIDADE = re.compile(
    r"\b(?:oscs?|oscips?|ongs?|ngos?|cbos?|csos?)\b"
    r"|\borganizac(?:ao|oes)[ -](?:da |de |sem |nao )?(?:sociedade civil|sociais|social|fins|governamenta\w+|comunitari\w+|base)"
    r"|\b(?:as|das|para|por|com) organizacoes\b"
    r"|\bentidades (?:\w+ )?(?:sociais|sem|beneficent\w+|filantropic\w+|privadas|civis|da sociedade|culturais|assistencia\w+)"
    r"|\bassociac(?:ao|oes)\b|\bsem fins (?:lucrativos|economicos)|\bterceiro setor\b|\bcoletivos\b|\bcooperativas\b|\bpontos de cultura\b"
    r"|\binstituicoes (?:sociais|filantropic\w+|beneficent\w+|comunitari\w+|sem fins)"
    r"|\b(?:non-?|not-for-)profits?\b|\bcivil society|\bcharit(?:y|ies|able)\b|\bgrassroots\b|\bcommunity(?:-based)? (?:groups|organi[sz]ations)"
    r"|\b(?:local|eligible|women's|youth|your|registered) organi[sz]ations?\b|\borgani[sz]ations (?:may|can|must|that|working|based|from|in)\b"
    r"|\borganizaciones\b|\bsin (?:fines|animo) de lucro|\bassociations\b|\bsans but lucratif|\bgemeinnutzig\w*|\bverein\w*"
    r"|\bnichtregierungsorganisation\w*|\bassociazioni\b|\benti (?:\w+ )?(?:terzo settore|non profit)|\borganizzazioni\b")
# o título que não dá nome a edital nenhum: o menu, a seção, a etapa e o ciclo
GENERICO = re.compile(
    r"^\W*(?:(?:nossos |os |ultimos |confira os )?editais(?: (?:abertos|e chamadas|e projetos|e selecoes|em curso|vigentes))?"
    r"|edital|(?:chamadas?|inscric\w+|selec\w+)(?: (?:publicas?|abertas?))?(?: de projetos)?|oportunidades|projetos|patrocinios?|noticias"
    r"|anuncios|comunicados|news|blog|inicio|home|pagina inicial|(?:seja )?bem[- ]vind\w+.*|welcome.*|quem (?:somos|pode\b.*)|sobre(?: .*)?"
    r"|como (?:participar|se inscrever|funciona|solicitar.*|apoiamos)|inscreva-se|participe|cronograma|calendario|etapas|objetivos?|regulamento"
    r"|documentos?(?: .*)?|contatos?|duvidas(?: .*)?|perguntas frequentes|faqs?\b.*|criterios?(?: .*)?"
    r"|requisitos|valor(?:es)?(?: .*)?|areas? (?:de|tematicas).*|publico.*"
    r"|(?:primeir|segund|terceir|quart|\d+)\S* (?:ciclo|fase|etapa|janela|periodo|round|cycle)|(?:ciclo|fase|etapa|round|cycle) \S+"
    r"|(?:our |the )?(?:grants?|grant[- ]?making|funding|programs?|programmes?)(?: (?:program(?:me)?s?|opportunities))?"
    r"|(?:how to )?apply(?: .*)?|open calls?|calls? for (?:proposals|applications)"
    r"|who (?:can|we|is)\b.*|what we\b.*|about.*|eligib\w+.*|timeline|key dates.*|important dates.*"
    r"|overview|contact.*|deadlines?|guidelines.*|convocatorias?|(?:fechas|datas|dates) (?:importantes?|cles))\W*$")
_SEM_TEXTO = "script, style, noscript, nav, footer, aside, [role=navigation], [role=banner], [role=contentinfo]"
_NIVEL = {"h1": 1, "h2": 2, "h3": 3, "h4": 4}
_FRASE = re.compile(r"(?<=[.!?;])\s+")
_RESTO_DA_DATA = re.compile(r"(?i)[\s,:;(–—-]*(?:\b(?:at[eé]|a|o|as|de|do|dia|em|entre|from|by|until|on|the|to|no|prazo|v[aã]o|ser[aã]o"
                            r"|hasta|el|jusqu'au|le|bis|zum|al|il)\b[\s,:;(–—-]*)*$")


@dataclass(frozen=True)
class Chamada:
    titulo: str
    prazo: date | None                    # None: a inscrição contínua, só quando o motor a aceita
    texto: str


@dataclass
class _Trecho:
    nivel: int                            # 0: o começo da página, antes do primeiro título
    titulo: str
    ligado: bool                          # o título é um link: o edital tem página própria
    linhas: list[str]

    @property
    def texto(self) -> str:
        return "\n".join([self.titulo, *self.linhas])


def _outra_pagina(a, url: str) -> bool:
    href = (a.attributes.get("href") or "").strip()
    return bool(href) and not href.lower().startswith(("#", "javascript:", "mailto:", "tel:")) and \
        urljoin(url, href).split("#")[0].rstrip("/") != url.split("#")[0].rstrip("/")


def _trechos(arvore, url: str) -> list[_Trecho]:
    """O texto da página partido pelos títulos dela."""
    saida, aberto = [_Trecho(0, "", False, [])], None
    for no in arvore.body.traverse(include_text=True):
        if no.tag in _NIVEL:
            titulo = re.sub(r"\s+", " ", no.text(separator=" ")).strip()
            if titulo:
                link = no.css_first("a[href]") or (no.parent if no.parent is not None and no.parent.tag == "a" else None)
                saida.append(_Trecho(_NIVEL[no.tag], titulo, link is not None and _outra_pagina(link, url), []))
            continue
        if no.tag != "-text" or not (t := re.sub(r"\s+", " ", no.text(deep=False)).strip()):
            continue
        aberto = no.parent
        while aberto is not None and aberto.tag not in _NIVEL:
            aberto = aberto.parent
        if aberto is None:                                            # o texto do próprio título já entrou
            saida[-1].linhas.append(t)
    return saida


def _generico(titulo: str) -> bool:
    t = sem_acento(titulo).strip()
    return len(t) < 6 or bool(GENERICO.search(t) or DATA.search(t)) or _e_rotulo(t)


def _dono(trechos: list[_Trecho], n: int) -> int | None:
    """O título que dá nome ao edital cujo prazo está no trecho n: o mais próximo que não seja etapa («Prazo de inscrição») nem menu («Editais»)."""
    nivel = 9
    for i in range(n, 0, -1):
        if trechos[i].nivel < nivel:                                  # só os títulos que contêm o trecho, de dentro para fora
            nivel = trechos[i].nivel
            if not _generico(trechos[i].titulo):
                return i
    return None


def _nome_da_pagina(arvore) -> str:
    """O nome que a página declara (<title>), sem a parte genérica: «Editais | Instituto Exemplo» → «Instituto Exemplo»."""
    no = arvore.css_first("head title, title")
    partes = [p.strip() for p in re.split(r"\s*[|»·]\s*|\s[-–—]\s", no.text() if no is not None else "") if p.strip()]
    return next((p for p in partes if not _generico(p)), "")[:120]


def _frase_da_chamada(arvore, linhas: list[str]) -> str:
    """A frase que abre a inscrição, como a página a escreveu, até a data: a data muda na prorrogação, e o edital é o mesmo."""
    dos_blocos = [no.text(separator=" ") for no in arvore.css("p, li, dd, td, h1, h2, h3, h4")]
    for frase in (x for t in [*dos_blocos, *linhas] for x in _FRASE.split(re.sub(r"\s+", " ", t).strip())):
        if CHAMADA.search(sem_acento(frase)):
            m = DATA.search(sem_acento(frase))
            # sem_acento pode mudar o tamanho da frase (ligaduras): o corte só vale com os dois iguais
            corte = frase[:m.start()] if m and len(sem_acento(frase)) == len(frase) else frase
            corte = _RESTO_DA_DATA.sub("", corte).strip(" .,:;–—-")
            if len(corte.split()) >= 4:
                return corte[:180].rsplit(" ", 1)[0] if len(corte) > 180 else corte
    return ""


def _tem_lista(arvore, url: str, aberto: Callable[[str], object]) -> bool:
    """Há um item (cartão, linha, notícia) com prazo próprio e link com nome para outra página? O edital é a outra página."""
    for a in arvore.css("a[href]"):
        texto = re.sub(r"\s+", " ", a.text(separator=" ")).strip()
        item = _item_da_lista(a) if _outra_pagina(a, url) else None
        if item is None or item.tag == "p" or re.search(r"(?i)\.(?:pdf|docx?|odt)(?:$|\?)|form", a.attributes.get("href") or ""):
            continue
        titulo = item.css_first("h1, h2, h3, h4, h5")                 # no cartão do botão «Saiba mais», o nome é o título dele
        nome = texto if not TEXTO_GENERICO.search(texto) else (titulo.text(separator=" ").strip() if titulo is not None else "")
        if len(nome.split()) >= 2 and not _generico(nome) and aberto(item.text(separator="\n")):
            return True
    return False


def chamada_da_pagina(conteudo: bytes | str, url: str, prazo: Callable[[str], date | None],
                      continuo: Callable[[str], bool] = lambda _t: False) -> Chamada | None:
    """A chamada que a própria página faz, ou None. `prazo` e `continuo` são as perguntas do motor sobre o texto (a mesma régua do exige_prazo)."""
    from selectolax.lexbor import LexborHTMLParser
    arvore = LexborHTMLParser(conteudo.decode("utf-8", errors="replace") if isinstance(conteudo, bytes) else conteudo)
    for no in arvore.css(_SEM_TEXTO):
        no.decompose()
    if arvore.body is None:
        return None
    inteiro = arvore.body.text(separator="\n", strip=True)
    if not (fim := prazo(inteiro)) and not continuo(inteiro):         # a maioria das páginas sai aqui
        return None
    aberto = prazo if fim else continuo
    if _tem_lista(arvore, url, aberto):
        return None
    trechos = _trechos(arvore, url)
    com_prazo = [n for n, t in enumerate(trechos) if aberto(t.texto)]
    donos = {_dono(trechos, n) for n in com_prazo}
    if len(donos) != 1:                                               # dois editais na página, ou um prazo que não é de trecho nenhum
        return None
    dono = donos.pop()
    if dono is not None and trechos[dono].ligado:
        return None
    if dono is None:
        bloco = inteiro
    else:
        depois = next((i for i in range(dono + 1, len(trechos)) if trechos[i].nivel <= trechos[dono].nivel), len(trechos))
        bloco = "\n".join(t.texto for t in trechos[dono:depois])
    corrido = re.sub(r"\s+", " ", sem_acento(bloco))
    nome = trechos[dono].titulo if dono is not None else ""
    if FECHADA.search(corrido) or not ENTIDADE.search(corrido) or not (CHAMADA.search(corrido) or NOME_DE_EDITAL.search(sem_acento(nome))):
        return None
    if not nome and (frase := _frase_da_chamada(arvore, [x for t in trechos for x in t.linhas])):
        nome = ": ".join(x for x in (_nome_da_pagina(arvore), frase) if x)
    comeco = sem_acento(nome)
    if len(nome.split()) < 2 or (OUTRA_COISA.search(comeco) and not NOME_DE_EDITAL.search(comeco)):
        return None
    return Chamada(nome[:300], aberto(bloco) if fim else None, bloco)
