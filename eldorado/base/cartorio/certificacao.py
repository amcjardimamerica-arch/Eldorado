"""A certificação: cada item no texto oficial, com o valor, o trecho e a página.

Primeira versão, por padrões de texto; a leitura avançada (Fase 5) e o Interceptador (Fase 8) a completam.
Regras: só o texto literal das páginas é prova; o trecho é guardado com a página; um item já comprovado não é
recertificado; dispensa só com justificativa válida (nunca para o núcleo); nada é sobrescrito.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..missao import itens as I
from ..missao.territorio import lugar_inteiro
from ..missao.valor import VALOR
from ..nucleo.eventos import Diario, agora
from . import datas_da_inscricao, janela, leitura_corrida

MES = r"(?:janeiro|fevereiro|março|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)"
DATA = (r"(\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{4}-\d{2}-\d{2}|\d{1,2}º?\s+de\s+" + MES + r"(?:\s+de\s+\d{4})?)")
HORA = r"(?:(?:às?|as|das?)\s*\d{1,2}\s*h\s*\d{0,2}(?:min)?\s*(?:do dia\s*)?)?"
DATA2 = DATA + r"\s*(?:,|e|a|até|ate|à|-|–|\s)\s*" + HORA + DATA
F = re.I | re.S
PADROES: dict[str, list[re.Pattern]] = {
    "Objeto": [re.compile(r"(?:tem (?:por|como) (?:objeto|objetivo|finalidade)(?: central| geral| principal)?|(?:do |o )?objeto(?: d[oa] (?:presente )?(?:edital|chamamento|chamada))?\s*[:–-]|"
                          r"objetivo(?: geral| central)?\s*[:–-]|(?:visa|visando|destina-se|destinado) (?:a |à )?)\s*(.{15,300}?)(?:[.;]\s|$)", F),
               re.compile(r"\b((?:selecionar|sele[çc][ãa]o de|apoiar|premiar|fomentar|financiar) (?:projetos|propostas|organiza[çc][õo]es|iniciativas|redes|"
                          r"entidades|a[çc][õo]es|osc|pont[õo]es|grupos|coletivos).{10,250}?)(?:[.;]\s|$)", F),
               re.compile(r"\b((?:concurso|pr[êe]mio|edital|chamada|chamamento)[^.;\n]{0,40}?(?:cultural|de projetos|de apoio|de fomento|p[úu]blic[oa])[^.;\n]{15,200})", F)],
    "Prazo de inscrição": [re.compile(r"(?:inscri[çc]|propostas?|prazo)[^\n]{0,80}?(?:encerrad[ao]s?|se encerr(?:ou|a)|encerrou-se|encerra-se|termina) em\s*" + DATA, F),
                           re.compile(r"(?:inscri[çc]|propostas?|candidaturas?|recebimento|submiss)[^\n]{0,200}?" + HORA + r"do dia\s*" + DATA + r"[^\n]{0,30}?até\s*" + HORA + r"(?:o dia\s*)?" + DATA, F),
                           re.compile(DATA + r"\s*(?:,\s*)?" + HORA + r"até o dia\s*" + HORA + DATA, F),re.compile(r"(?:inscri[çc]|propostas?|candidaturas?|cadastro|submiss[ãa]o|envio)[^\n]{0,200}?do dia\s*" + DATA + r"[^\n]{0,20}?até o dia\s*" + DATA, F),
                           re.compile(r"data(?: e hora)? (?:final|limite|de encerramento)[^\n]{0,40}?(?:das |de )?(?:propostas|inscri[çc][õo]es|envio)[^\n]{0,60}?" + DATA, F),
                           re.compile(r"(?:abertura|encerramento)\w*propostas?[^\n]{0,60}?" + DATA + r"[^\n]{0,40}?" + DATA, F),re.compile(r"(?:inscri[çc]|propostas?|candidaturas?|cadastro|solicita[çc][õo]es)[^\n]{0,120}?(?:de |entre |per[íi]odo:?\s*)?" + DATA2, F),
                           re.compile(r"(?:inscri[çc]|propostas?|candidaturas?|cadastro|solicita[çc][õo]es|recebimento)[^\n]{0,120}?(?:até|ate|a partir de|prazo[^\n]{0,30}?)\s*(?:às? \d{1,2}h\d{0,2}\s*(?:do dia )?)?" + DATA, F),
                           re.compile(r"(?:apresentar|enviar|encaminhar)[^\n]{0,80}?até\s*(?:às? \d{1,2}h\d{0,2}\s*(?:do dia )?)?" + DATA, F)],
    "Resultado": [re.compile(r"resultado(?:s)? (?:final|preliminar|provis[óo]rio|definitivo|da sele[çc][ãa]o)?[^\n]{0,80}?" + DATA, F)],
    "Prazo de recurso": [re.compile(r"recursos?[^\n]{0,100}?(\d{1,2} ?(?:\([a-zç ]+\))? ?dias? (?:[úu]teis|corridos)?)", F),
                         re.compile(r"(?:interposi[çc][ãa]o|apresenta[çc][ãa]o)(?: d[eo]s?)? recursos?[^\n]{0,80}?(?:até\s*)?" + DATA, F)],
    # 24/12/2026 (R69): «R$ 30 milhões» virava «R$ 30 mil» (o «mil» vinha antes do «milhões») e «R$ 3,2 milhões», «R$ 3»: 881 certidões
    # 27/12/2026: a mesma leitura em todo o sistema (missao/valor.py), com as abreviações da notícia («R$ 14,9 mi» virava «R$ 14,9»)
    "Valor": [re.compile(f"({VALOR.pattern})", re.I)],
    "Órgão / financiador": [re.compile(r"((?:Secretaria|Prefeitura|Funda[çc][ãa]o|Minist[ée]rio|Instituto|Fundo|Governo|Ag[êe]ncia|Banco)"
                                       r"(?: (?:de|do|da|dos|das|Municipal|Estadual|Nacional|[A-ZÀ-Ú][\wÀ-ú-]+)){1,8})")],
    "Território": [re.compile(r"(\b(?:Estado|Munic[íi]pio) d[eoa]s?\s|todo (?:o )?territ[óo]rio (?:nacional|brasileiro)|"      # o nome: `lugar_inteiro`
                              r"em todo o (?:pa[íi]s|Brasil)|\bGoi[áa]s\b|\bGoiânia\b)", re.I)],
    "Esfera": [re.compile(r"\b(municipal|estadual|federal|nacional|internacional|privada)\b", re.I)],
    "Requisitos": [re.compile(r"(?:poder[ãa]o participar|quem pode participar\??|requisitos?(?: para| de)? (?:participa|inscri|habilita)[^:]{0,30}|s[ãa]o eleg[íi]veis|"
                              r"condi[çc][õo]es de participa[çc][ãa]o|poder[áa] (?:se inscrever|participar|concorrer))\s*[:–-]?\s*(.{15,300}?)(?:[.;]\s|$)", F),
                   re.compile(r"\b((?:n[ãa]o possuam|possuam|possuir|estar habilitad[ao]|estejam? (?:regularmente )?(?:constitu[íi]d|cadastrad|habilitad)|constitu[íi]das? h[áa]|"
                              r"no m[íi]nimo \d+ \(?[a-z]*\)? anos? de (?:exist[êe]ncia|atua[çc][ãa]o|funcionamento)).{10,250}?)(?:[.;]\s|$)", F)],
    "Anexos": [re.compile(r"(anexo\s+[IVXL\d]+\b[^.;\n]{0,80})", re.I)],
    "Modalidade": [re.compile(r"\b(termo de fomento|termo de colabora[çc][ãa]o|termo de execu[çc][ãa]o cultural|termo de parceria|termo de compromisso(?: cultural)?|"
                              r"acordo de coopera[çc][ãa]o|conv[êe]nios?|pr[êe]mios?|premia[çc][ãa]o|bolsas?|patroc[íi]nio|emenda parlamentar|subven[çc][ãa]o|"
                              r"chamada de projetos|fomento à execu[çc][ãa]o de a[çc][õo]es culturais|apoio financeiro|doa[çc][ãa]o|credenciamento)\b", re.I)],
    "Área de atuação": [re.compile(r"\b(cultura|esporte|sa[úu]de|educa[çc][ãa]o|assist[êe]ncia social|meio ambiente|direitos humanos|"
                                   r"inclus[ãa]o|crian[çc]as? e adolescentes|idosos?|seguran[çc]a alimentar|habita[çc][ãa]o|ci[êe]ncia|"
                                   r"socioambiental|clima|bioeconomia|agroecol[óo]gic\w*|audiovisual|patrim[ôo]nio|juventude|mulheres|igualdade)\b", re.I)],
}
# 25/12/2026: o domínio «.gov.br» só é federal sem a sigla do estado: o e-mail da Secult de Mato Grosso, o site da Semad de Goiás e o de Rondonópolis
# davam «federal». E a «Fundação Cultural de Itajaí» é da prefeitura, não uma entidade privada
_DOMINIO_FEDERAL = (r"(?<![\w-])(?!(?:a[clpm]|ba|ce|df|es|go|m[agst]|p[abeir]|r[jnors]|s[cep]|to|goias|ceara)\.gov)[\w-]+\.gov\.br\b(?!/)")
ESFERA_POR_ORGAO = [
    (re.compile(rf"minist[ée]rio|governo federal|\buni[ãa]o\b|\bfnde\b|\bcnpq\b|\bcapes\b|\bfinep\b|\bbndes\b|{_DOMINIO_FEDERAL}|\bfederal\b", re.I), "federal"),
    (re.compile(r"secretaria de estado|governo d[eo] estado|\bestadual\b|assembleia legislativa|(?<![\w.-])(?:www\.)?(?:goias|ceara)\.gov\.br\b", re.I), "estadual"),
    (re.compile(r"prefeitura|munic[íi]pio|\bmunicipal\b|c[âa]mara municipal|funda[çc][ãa]o cultural de ", re.I), "municipal"),
    (re.compile(r"funda[çc][ãa]o|instituto|\bltda\b|\bs\.?a\.?\b|empresa|associa[çc][ãa]o|banco do brasil|\bong\b", re.I), "privada"),
]


def esfera_pelo_orgao(texto: str) -> tuple[str, str] | None:
    """A esfera quase nunca está escrita: é deduzida do órgão (com o trecho que a sustenta)."""
    for rx, esfera in ESFERA_POR_ORGAO:
        m = rx.search(texto)
        if m:
            return esfera, texto[max(0, m.start() - 60):m.end() + 60]
    return None


@dataclass
class Pagina:
    documento_id: int | str          # a assinatura do documento (N-02, 25/11/2026: sempre que houver); o número só nos testes antigos
    numero: int
    texto: str


def ref_documento(documento_id: int | str) -> dict:
    """N-02 (25/11/2026): a certidão aponta para o documento pela assinatura (vale em qualquer banco); o número do banco só
    quando não há assinatura (compatibilidade)."""
    return {"documento_sha256": documento_id} if isinstance(documento_id, str) else {"documento_id": documento_id}


def endereco_da_pagina(enderecos: list[str], pagina: int | None) -> dict:
    """24/12/2026: o endereço da página, no documento que junta as páginas de vários endereços (o do Interceptador). O espaço do nome do arquivo
    vai como %20, como na certidão do Chrome: a ficha do livro lê o endereço até o primeiro espaço."""
    if not isinstance(pagina, int) or not 0 < pagina <= len(enderecos):
        return {}
    return {"justificativa": ("lido em " + enderecos[pagina - 1].strip().replace(" ", "%20"))[:500]}


def _a_data_da_inscricao_vale(a: tuple[str, str, int], r: dict | None) -> bool:
    """25/12/2026: a leitura data por data no lugar da que pega a primeira data depois de uma palavra. Vale quando a outra não achou nada, só
    achou o começo ou trouxe uma data diferente (a do resultado, a da portaria, a de antes da prorrogação). O contínuo continua contínuo,
    salvo o que diz até quando («fluxo contínuo até 30/06/2028», R70); e, com o mesmo fim nas duas, fica a que diz mais."""
    if r is None:
        return True
    datas, novas = datas_da_inscricao.escritas(r["valor"]), datas_da_inscricao.escritas(a[0])
    if _CONTINUO_PERTO.search(r["valor"]) or not datas:
        return bool(_CONTINUO_ATE.search(a[1]))
    fim, novo = datas[-1], novas[-1]
    if fim[1:] != novo[1:] or (fim[0] and novo[0] and fim[0] != novo[0]):
        return True
    return bool(novo[0]) >= bool(fim[0]) and (bool(novo[0]), len(novas)) > (bool(fim[0]), len(datas))


def _hoje():
    from datetime import datetime, timedelta, timezone
    return datetime.now(timezone(timedelta(hours=-3))).date()


def fecha_a_que_esta_aberta(nova: str, velha: str | None) -> bool:
    """25/12/2026: a leitura data por data encerraria a que a outra leitura, com a data escrita por inteiro, diz aberta. Na dúvida, nenhuma das
    duas vira certidão: o prazo fica por achar, e quem lê é o Claude (R70)."""
    from .auditoria import ler_prazo
    if not velha or not any(ano for ano, _, _ in datas_da_inscricao.escritas(velha)[-1:]):
        return False
    hoje = _hoje()
    a, b = (ler_prazo(v, False, None, hoje)[2] for v in (nova, velha))
    return bool(a and b and a < hoje <= b)


def ja_passou(valor: str | None) -> bool:
    from .auditoria import ler_prazo
    fim = ler_prazo(valor or "", False, None, _hoje())[2]
    return bool(fim and fim < _hoje())


def localizar(item: str, paginas: list[Pagina]) -> dict | None:
    """O primeiro trecho, na ordem das páginas, que comprova o item."""
    from .auditoria import conferir_certidao
    r = _localizar(item, paginas)
    if item == "Prazo de inscrição":
        textos = [(p.numero, para_busca(p.texto)) for p in paginas]

        def certidao(a: tuple[str, str, int]) -> dict:
            return {"valor": a[0], "trecho": a[1], "pagina": a[2], **ref_documento(next(p for p in paginas if p.numero == a[2]).documento_id)}
        if r is None:                                            # 24/12/2026: a tabela do cronograma, com a etapa numa linha e a data na outra
            a = leitura_corrida.prazo(textos)
            r = certidao(a) if a and conferir_certidao(item, a[0]) is None else None
        a = datas_da_inscricao.prazo(textos)                     # 25/12/2026: data por data, cada uma com a etapa de que ela é
        if a is None and r and ja_passou(r["valor"]) and datas_da_inscricao.prorrogacao_em_duvida(textos, r["valor"]):
            return None                                          # 31/12/2026: a data de antes de uma prorrogação que não se sabe se é a dele
        if a and conferir_certidao(item, a[0]) is None and fecha_a_que_esta_aberta(a[0], r and r["valor"]) \
                and not datas_da_inscricao.de_outra_etapa(r["valor"], "\n".join(t for _, t in textos)):
            return None
        if a and conferir_certidao(item, a[0]) is None and _a_data_da_inscricao_vale(a, r):
            return certidao((a[0], " ".join(a[1].split()), a[2]))
    if item in ("Requisitos", "Anexos"):                  # 24/12/2026: o que elimina e os documentos pedidos ficam longe da primeira frase
        ler = leitura_corrida.condicoes if item == "Requisitos" else leitura_corrida.documentos
        mais = ler([(p.numero, para_busca(p.texto)) for p in paginas], r["valor"] if r else "")
        if r and mais:
            r["valor"] = "; ".join([r["valor"], *mais])
        elif mais:
            de = next((p for p in paginas if mais[0] in re.sub(r"\s+", " ", para_busca(p.texto))), paginas[0])
            return {"valor": "; ".join(mais), "trecho": mais[0], "pagina": de.numero, **ref_documento(de.documento_id)}
    if r is None and item == "Esfera":
        for p in paginas:
            e = esfera_pelo_orgao(p.texto)
            if e:
                return {"valor": e[0], "trecho": re.sub(r"\s+", " ", e[1]).strip()[:500], "pagina": p.numero, **ref_documento(p.documento_id)}
    return r


_SO_O_TIPO = re.compile(r"\w+(?: (?:Municipal|Estadual|Nacional|de|do|da|dos|das))*|Secretaria (?:Especial )?da Receita.*|Instituto Brasileiro de Geografia.*")


def para_busca(texto: str) -> str:
    """Junta números que a extração do PDF quebrou ("09 / 10 /202 6" → "09/10/2026"). Só para a busca: o trecho guardado é o original."""
    t = re.sub(r"(\d)\s*/\s*(\d)", r"\1/\2", texto)
    t = re.sub(r"\b(\d{3})\s(\d)\b", r"\1\2", t)
    return re.sub(r"[ \t]+", " ", t)


_CONTINUO_PERTO = re.compile(r"(?i)fluxo cont[íi]nuo|prazo indeterminado|a qualquer tempo|cadastro permanente")
_CONTINUO_ATE = re.compile(r"(?i)cont[íi]nu\w*[^.;!?]{0,80}\bat[ée]\b")               # «fluxo contínuo até 30/06/2028», na mesma frase


def _so_o_comeco(m: re.Match, busca: str) -> bool:
    """24/12/2026 (parecer dos motores): a data que o texto anuncia como publicação ou começo («a partir de 22/04/2026») não é o
    fim do prazo. Vale só para a data sozinha: no período («de X a Y») o fim é a outra ponta."""
    datas = [g for g in m.groups() if g]
    antes = busca[max(0, m.start(1) - 48):m.start(1)] if m.group(1) else ""
    return len(datas) == 1 and bool(janela.COMECO.search(antes)) and not janela.FIM.search(antes)


def _localizar(item: str, paginas: list[Pagina]) -> dict | None:
    from .auditoria import conferir_certidao  # a auditoria usa este módulo: a régua é a mesma, na leitura e na conferência
    comeco: dict | None = None                             # só a data do começo: guardada com as palavras, se nada melhor aparecer
    for p in paginas:
        busca = para_busca(p.texto)
        if item == "Órgão / financiador":                  # 24/12/2026: o nome quebrado na linha saía «Ministério do», «Fundo Municipal do»
            busca = re.sub(r"(\b[Dd][aeo]s?|[Mm]unicipal|[Ee]stadual|[Nn]acional) ?\n\s*(?=[A-ZÀ-Úd])", r"\1 ", busca)
        for rx in PADROES[item]:
            for m in rx.finditer(busca):
                if item == "Órgão / financiador" and _SO_O_TIPO.fullmatch(re.sub(r"\s+", " ", m.group(1)).strip()):
                    continue                               # «Ministério do», «Fundo Municipal do»: falta o nome
                if item == "Prazo de inscrição" and _so_o_comeco(m, busca):
                    if comeco is None:
                        continuo = "fluxo contínuo " if _CONTINUO_PERTO.search(busca[max(0, m.start() - 120):m.end() + 120]) else ""
                        comeco = {"valor": f"{continuo}a partir de {re.sub(r'\s+', ' ', m.group(1)).strip()}", "pagina": p.numero,
                                  "trecho": re.sub(r"\s+", " ", busca[max(0, m.start() - 60):m.end() + 60]).strip()[:500],
                                  **ref_documento(p.documento_id)}
                    continue
                valor = re.sub(r"\s+", " ", m.group(m.lastindex or 0)).strip(" .;:–-")
                if item == "Órgão / financiador":
                    valor = re.sub(r"(?: (?:de|do|da|dos|das))+$", "", valor)
                if item == "Território" and valor[0] in "eEmM" and not valor.lower().startswith("em "):
                    valor = lugar_inteiro(busca[m.start():m.start() + 120]) or ""
                # 24/12/2026: o que a régua da certidão recusa («01/20», cortado de «01/2026»; «R$ 1», de «cada R$ 1 investido»; a
                # propaganda do agregador) não fica com o lugar do item: vale a ocorrência seguinte
                if conferir_certidao(item, valor):
                    continue
                ini, fim = max(0, m.start() - 60), min(len(busca), m.end() + 60)
                trecho = re.sub(r"\s+", " ", busca[ini:fim]).strip()
                return {"valor": valor[:300], "trecho": trecho[:500], "pagina": p.numero, **ref_documento(p.documento_id)}
    return comeco


class Certificacao:
    def __init__(self, diario: Diario):
        self.diario = diario

    def certificar(self, livro: str, paginas: list[Pagina], ja_resolvidos: set[str] = frozenset(), enderecos: list[str] = ()) -> dict[str, dict]:
        novas: dict[str, dict] = {}
        for item in I.DOZE:
            if item in ja_resolvidos:
                continue
            achado = localizar(item, paginas)
            if achado:
                c = {"livro_id": livro, "item": item, "fase": "certificacao", "situacao": "comprovado", "em": agora(), **achado,
                     **endereco_da_pagina(enderecos, achado["pagina"])}
                self.diario.emitir("certidao.gravada", "certificacao", c)
                novas[item] = c
        return novas

    def dispensar(self, livro: str, item: str, justificativa: str) -> dict | None:
        """A dispensa é só do Claude no Chrome (titular, 24/10/2026): a certificação registra o INDÍCIO (pendente, com a
        justificativa), e o item vai ao lote da análise externa para o Chrome decidir."""
        if not I.dispensa_valida(item, justificativa):
            return None
        c = {"livro_id": livro, "item": item, "fase": "certificacao", "situacao": "pendente",
             "justificativa": f"indício de dispensa (aguarda o Claude no Chrome): {justificativa}"[:500], "em": agora()}
        self.diario.emitir("certidao.gravada", "certificacao", c)
        return c
