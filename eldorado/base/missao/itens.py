"""Os 12 itens do livro e o critério único da estrela (titular, 04/10/2026), aproveitado do Eldorado0.

bronze = Objeto + Prazo de inscrição + Território · prata = bronze + Valor + Requisitos · ouro = os 12 itens, cada um
VALIDADO (com valor) ou DISPENSADO com justificativa de que não se aplica. "Não informado", "não localizado" ou vazio
NÃO é dispensa: é falta.
"""
from __future__ import annotations

import re
import sqlite3
from functools import lru_cache

DOZE = ("Objeto", "Prazo de inscrição", "Resultado", "Prazo de recurso", "Valor", "Órgão / financiador",
        "Território", "Esfera", "Requisitos", "Anexos", "Modalidade", "Área de atuação")
BRONZE = ("Objeto", "Prazo de inscrição", "Território")
PRATA = BRONZE + ("Valor", "Requisitos")
NUCLEO = BRONZE                       # 11/10: o núcleo nunca é dispensado
# 24/12/2026: o traço ou a interrogação só dizem que falta quando estão sozinhos («— Podem participar as associações…» é o requisito)
# 25/12/2026: «Não especificado», «N/A», «Nenhum resultado encontrado» e «Consulte o edital» também só dizem que falta, quando são a resposta
# inteira («Sem valor fixo; definido a critério do EBANX» responde)
FALTA = re.compile(r"^\s*(?:n[ãa]o (?:informad|localizad|encontrad|consta)|sem informa|pendente|(?:[—–\-?.]+|n/?a|(?:nenhum|sem) resultados?(?: encontrados?)?|"
                   r"n[ãa]o (?:foi |foram )?(?:especificad|mencionad|definid)[oa]s?(?: n[oa] (?:documento|edital|texto|trecho|p[áa]gina))?|"
                   r"(?:ver|vide|consult(?:e|ar)) (?:o )?(?:edital|cronograma|regulamento))\s*[.!]?\s*$)", re.I)
JUSTIFICA = re.compile(r"n[ãa]o consta nos documentos oficiais lidos|dispensad[oa] pel[oa]|n[ãa]o se aplica|n[ãa]o aplic[aá]vel|inaplic[aá]vel|n[ãa]o h[aá] (prazo de )?recurso|sem sele[çc][ãa]o competitiva|fluxo cont[ií]nuo|cadastro permanente|regime", re.I)


# 31/12/2026 (R10, R11): as palavras do próprio edital («Não caberá recurso», «a decisão é irrecorrível») também dizem que o item não se aplica; a que
# confessa que não leu, não. Só para o recurso e os anexos: 31 dispensas do Claude eram recusadas só pela redação
DO_EDITAL = re.compile(r"n[ãa]o cab(?:e|em|er[áa]|er[ãa]o|endo) |irrecorr[ií]ve|sem previs[ãa]o de recurso|n[ãa]o prev[eê](?:em)? |n[ãa]o traz anexos|"
                       r"n[ãa]o (?:h[áa]|existe) (?:anexo|fase|etapa)", re.I)
NAO_LIDA = re.compile(r"n[ãa]o (?:foi )?lid|visualizador|leitor de pdf|n[ãa]o p[ôo]de ser|n[ãa]o (?:foi )?encontrad|n[ãa]o extra[ií]ve|n[ãa]o leg[ií]ve|\bidem\b|conferir n", re.I)


@lru_cache(maxsize=512)
def _so_as_letras(item: str) -> str:
    return re.sub(r"\W+", " ", item).strip().lower()


def sem_o_dado(item: str, valor: str | None) -> bool:
    """O valor que só diz que o item falta («Não informado») ou que só repete o nome dele («Resultado» = «Resultado»)."""
    v = str(valor or "")
    return bool(FALTA.search(v)) or re.sub(r"\W+", " ", v).strip().lower() == _so_as_letras(item)


# 24/12/2026: a IA copiava o prazo de INSCRIÇÃO como «Prazo de recurso» (506 dos 784 trechos dela desde outubro) e o item saía da lista do que buscar
FALA_DO_ITEM = {
    # também o prazo contado do resultado, da decisão ou da ciência («Prazo de 05 (cinco) dias úteis após a divulgação do resultado»)
    "Prazo de recurso": re.compile(r"recurs|recorrer|irrecorr|impugn|interpo|contesta|reconsidera|apela|appeal|\bprazo\b[^.;]{0,40}\bdias?\b[^.;]{0,40}\b"
                                   r"(?:ap[óo]s|contad[oa]s?|a contar|a partir)\b[^.;]{0,40}\b(?:resultados?|decis[ãa]o|ci[êe]ncia)\b", re.I),
    "Resultado": re.compile(r"result|homolog|julga|sele[çc]|vencedor|classific|aprovad|contemplad|divulga|publica|anunci|premi|ganhador|finalist|devolutiv|"
                            r"winner|award|select|notif|announc", re.I)}


# 25/12/2026 (R70): a data da publicação, a da atualização e a do resultado não são o prazo de inscrição, se o trecho não fala dela: por «Publicado
# em: 13/04/2026 10:00» encerrou o chamamento 01/2026 de um CMDCA, com inscrições até 05/11/2027
DATA_DA_PUBLICACAO = re.compile(r"\b(?:publicad|postad|atualizad|disponibilizad)[oa]s?\s*(?:em\b|[àa]s\b|:|n[oa]\b)|\bpublica[çc][ãa]o\s*(?::|em\b|d[oe]\s+resultado)|"
                                r"\b[úu]ltima\s+(?:atualiza|modifica)", re.I)
FALA_DA_INSCRICAO = re.compile(r"inscri|submiss|propost|candidat|envi[oa]|entrega|prazo|\bat[ée]\b|per[íi]odo|abert|cadastr|receb|protocol|habilita|encerr|"
                               r"limite|cont[íi]nu|permanente|\ba partir\b", re.I)


def fala_do_item(item: str, trecho: str | None) -> bool:
    """O trecho que comprova o item tem de falar dele (só para os itens de FALA_DO_ITEM e para a data que é a da publicação)."""
    if item == "Prazo de inscrição":
        return not DATA_DA_PUBLICACAO.search(trecho or "") or bool(FALA_DA_INSCRICAO.search(trecho or ""))
    return item not in FALA_DO_ITEM or bool(FALA_DO_ITEM[item].search(trecho or ""))


def dispensa_valida(item: str, justificativa: str | None) -> bool:
    """Dispensa só com a justificativa de que o item não se aplica, e nunca para o núcleo."""
    j = str(justificativa or "").strip()
    if item in ("Prazo de recurso", "Anexos") and DO_EDITAL.search(j) and not NAO_LIDA.search(j):
        return len(j) >= 20
    return item not in NUCLEO and bool(JUSTIFICA.search(j)) and len(j) >= 20


FASES_CHROME = ("verificacao externa", "analise externa")   # a análise externa: o Claude no Chrome
LEU_O_EDITAL = (*FASES_CHROME, "titular")                   # quem leu o próprio edital


def resolvido(certidao: dict | None) -> bool:
    """Item comprovado (valor real com prova) ou dispensado com justificativa válida."""
    if not certidao:
        return False
    if certidao.get("situacao") == "dispensado":               # a dispensa só vale pelo Claude no Chrome (titular, 24/10/2026)
        return certidao.get("fase") in FASES_CHROME and dispensa_valida(certidao.get("item", ""), certidao.get("justificativa"))
    v = str(certidao.get("valor") or "").strip()
    return certidao.get("situacao") == "comprovado" and len(v) >= 3 and not sem_o_dado(certidao.get("item", ""), v)




def nivel(certidoes: dict[str, dict], origem_confirmada: bool = False) -> str:
    """A estrela pela régua da titular (23/10/2026): bronze = o prazo de inscrição certificado; prata = o prazo e o link
    original da oportunidade (a origem confirmada do livro); ouro = prata e os 12 itens, cada um comprovado ou dispensado
    pelo Claude no Chrome (as dispensas automáticas não valem para o ouro); sem o prazo, sem estrela."""
    prazo = certidoes.get("Prazo de inscrição")
    if not (prazo and prazo.get("situacao") == "comprovado" and resolvido(prazo)):
        return "sem"
    if not origem_confirmada:
        return "bronze"

    return "ouro" if all(resolvido(certidoes.get(k)) for k in DOZE) else "prata"   # o checklist completo, ou dispensado pelo Chrome

def faltando(certidoes: dict[str, dict]) -> list[str]:
    return [k for k in DOZE if not resolvido(certidoes.get(k))]


def itens() -> list[dict[str, str]]:
    return [{"codigo": k, "nome": k, "nucleo": "sim" if k in NUCLEO else "não"} for k in DOZE]


FASES_VALIDADAS = ("eldorado0", "verificacao externa", "titular")   # validadas por pessoa ou por verificação externa


TIPOS_EDITAL = ("pdf", "docx", "doc", "odt", "ato")   # o edital: o documento ou o ato publicado no diário (não a página)


def do_edital(certidoes: list[dict], tipos: dict) -> None:
    """Marca em cada certidão se ela veio do edital (o tipo do documento de onde foi lida)."""
    for c in certidoes:
        c["_edital"] = tipos.get(c.get("documento_id")) in TIPOS_EDITAL


DA_UNIAO = "(da união com o livro"      # a certidão que veio de um livro unido a este


def copias_de_livro_vivo(con) -> set[int]:
    """31/12/2026 (R22): as certidões contestadas que uma união trouxe de um livro que voltou a ser livro: valem lá, e nenhuma régua as reabre aqui."""
    try:
        vivos = {r[0] for r in con.execute("SELECT id FROM livro WHERE situacao NOT IN ('excluido', 'unido')")}
        linhas = con.execute("SELECT id, justificativa FROM certidao WHERE situacao = 'contestado' AND justificativa LIKE ?", (f"%{DA_UNIAO}%",)).fetchall()
    except sqlite3.Error:                                    # o banco dos ensaios não tem todas as tabelas
        return set()
    return {r[0] for r in linhas if (m := re.findall(r"\(da união com o livro (\S+?)\)", r[1])) and m[-1] in vivos}


def _leu_o_edital(c: dict) -> int:
    """24/12/2026 (R31): 2 = o que o Claude ou a titular leu no edital deste livro; 1 = o que leu no de um livro unido a ele; 0 = as
    outras. Essa certidão não traz o número do documento, e perdia para a herdada do sistema antigo: o credenciamento da SEMAD-GO, lido
    como aberto «por tempo indeterminado», saiu do Farol pela data de uma notícia ao lado."""
    if c.get("fase") not in LEU_O_EDITAL or c.get("situacao") == "dispensado":
        return 0
    return 1 if DA_UNIAO in str(c.get("justificativa") or "") else 2


def melhor(certidoes: list[dict]) -> dict[str, dict]:
    """A certidão que vale para cada item: a de quem leu o edital; depois, a validada antes da automática; entre as do mesmo
    tipo, a que tem prova literal (o trecho e a página da fonte); depois, a mais recente. Uma automática nunca supera uma
    validada (22/10/2026). 25/12/2026: a contestada e a da edição passada só aparecem quando não há outra em pé; as telas passavam todas, e
    a contestada mais nova escondia a que vale (73 itens de 53 livros, 20 deles no Farol)."""
    out: dict[str, dict] = {}
    # 27/10/2026 (titular): cada oportunidade é certificada NO EDITAL; o anúncio ou o site só valem sem edital
    for c in sorted(certidoes, key=lambda c: (c.get("situacao") not in ("contestado", "pendente"), _leu_o_edital(c), bool(c.get("_edital")),
                                               c.get("fase") in FASES_VALIDADAS, bool(c.get("trecho")) and c.get("pagina") is not None, c.get("id") or 0)):
        out[c["item"]] = c
    return out


CRITICOS = ("Prazo de inscrição", "Valor", "Esfera", "Território")   # contradição nesses itens manda o livro para revisão
