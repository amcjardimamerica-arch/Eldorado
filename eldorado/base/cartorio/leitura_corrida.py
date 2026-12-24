"""A leitura do texto corrido: o prazo de inscrição e as condições que eliminam (24/12/2026, teste do Farol sem o Claude).

O cronograma dos editais é uma tabela, e o leitor de PDF põe cada célula numa linha: «Envio das propostas pelas OSCs» fica numa
e «13/02 a 15/03/2026», na seguinte. Os padrões da certificação não passam da linha, e o edital saía «sem prazo»: em 20 editais
lidos no teste, 9 tinham a data escrita e o sistema não a via. Aqui o texto é lido corrido, da página inteira, e só quando o
caminho de sempre não achou nada. A data só vale perto de quem ela é (a inscrição, o envio da proposta) e nunca quando no meio
há outra etapa (resultado, recurso, impugnação, análise): na dúvida, continua sem prazo, porque a data errada é pior do que a
falta dela.

As condições que eliminam (o registro no conselho, os anos de existência, a sede, o teto de orçamento, o projeto já aprovado em
lei) ficam espalhadas no edital, longe da frase «poderão participar», que era a única guardada: o Farol dizia que a associação
podia onde ela seria eliminada. Aqui elas entram nos Requisitos, com as palavras do edital. O mesmo com os documentos pedidos, que
ficavam de fora dos Anexos: só o primeiro «Anexo I» era guardado.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

_MES = r"(?:janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)"
_DT = rf"(?:\d{{1,2}}[/.]\d{{1,2}}[/.]\d{{4}}|\d{{1,2}}/\d{{1,2}}/\d{{2}}\b|\d{{1,2}}º?\s+de\s+{_MES}(?:\s+de\s+\d{{4}}|\s+\d{{4}})?)"
_DIA = rf"(?:{_DT}|\d{{1,2}}/\d{{1,2}}(?![/\d])|\d{{1,2}}º?(?=\s+(?:a|e|at[ée])\s))"     # o início do intervalo pode vir sem o mês ou o ano
_HORA = r"(?:\(?\s*(?:às?|as|das|a partir das)?\s*\d{1,2}\s*(?:h|:|horas)\s*\d{0,2}\s*(?:min|h|horas)?\s*(?:\([^)]{0,40}\))?\s*,?\s*(?:do\s+dia\s+)?)?"
_FAIXA = rf"{_DIA}\s*,?\s*(?:a\s+partir\s+)?{_HORA}\s*(?:a|à|até|ate|e\s+se\s+encerra(?:r[áa])?\s+(?:em|no)|e|ao|–|-)\s*(?:o\s+dia\s+)?{_HORA}\s*(?:o\s+|do\s+)?(?:dia\s+)?{_DT}"
_COLUNAS = r"\d{1,2}[/.]\d{1,2}[/.]\d{4}\s+\d{1,2}[/.]\d{1,2}[/.]\d{4}"          # a tabela com a coluna do início e a do fim
# de quem é a data: a inscrição ou o envio da proposta
_DONO = (r"(?:inscri[çc](?:[ãa]o|[õo]es)|inscritos|credenciamento\s+no\s+per[íi]odo|solicita[çc][ãa]o\s+de\s+habilita[çc][ãa]o|"
         r"(?:envio|apresenta[çc][ãa]o|recebimento|entrega|submiss(?:[ãa]o|[õo]es)|submeter|enviad[ao]s?|enviar|entregues|protocolo|protocolad[ao]s?|"
         r"encaminhad[ao]s?|postagem)\b(?:\s+\S+){0,4}?\s+(?:propostas?|projetos?|proposituras|candidaturas?|organiza[çc][õo]es|documentos)|"
         r"(?:propostas?|projetos?)\s+(?:devem|dever[ãa]o|podem|poder[ãa]o)\s+ser\s+(?:enviad|inscrit|submetid|encaminhad|apresentad|entregu)\w+|"
         r"submiss[õo]es\s+na\s+plataforma|formul[áa]rio\s+permanece\s+aberto)")
_OUTRA = re.compile(r"resultado|recurs[oa]s?\s+(?:contra|administrativ|d[aeo]s?\s+(?:fase|etapa|decis|inabilita))|interposi|impugna|esclareciment|an[áa]lise|"
                    r"avalia[çc][ãa]o|homologa|divulga[çc][ãa]o|publica[çc][ãa]o|presta[çc][ãa]o\s+de\s+contas|vig[êe]ncia|execu[çc][ãa]o|"
                    r"habilitad[oa]s|selecionad[oa]s|aprovad[oa]s|assinatura|sess[ãa]o|abertura\s+dos\s+envelopes|oficina|ser[áa]\s+realizad|\bR\$", re.I)
_SO_INICIO = re.compile(r"(?:a\s+partir\s+d|inici|abertura|in[íi]cio)\S*(?:\s+\S+){0,3}\s*$", re.I)
_PRORROGADO = re.compile(rf"prorrogad\w*\s+(?:para|at[ée])\s+(?:o\s+dia\s+)?({_DT})", re.I)
_INTERVALO = re.compile(rf"(?=({_DONO})(.{{0,130}}?)\b({_FAIXA}|{_COLUNAS}))", re.I)
_LIMITE = re.compile(rf"(?=({_DONO})(.{{0,110}}?)\b((?:at[ée]|encerram(?:-se)?|terminam?|encerramento|limite|prazo(?:\s+final)?|[ée]\s+a\s+data\s+de|\)).{{0,60}}?{_DT}))", re.I)
_ANTES = re.compile(rf"(?:at[ée]\s+(?:o\s+dia\s+)?({_DT})[^.;]{{0,30}}?,?\s*as\s+inscri[çc])|(?:encerramento\s+d\w+\s+(?:per[íi]odo\s+de\s+)?(?:inscri|submiss|recebimento)"
                    rf"[^.;]{{0,110}}?({_DT}))|(?:data\s+limite\s+para\s+\w+\s+d\w+\s+(?:propostas?|projetos?)\W{{1,4}}(?:at[ée]\s+(?:o\s+dia\s+)?)?({_DT}))|"
                    rf"(?:data(?:\s+e\s+hora)?\s+(?:final|limite)\s+(?:d\w+|para\s+(?:as|envio\s+d\w+))\s+propostas?\W{{0,3}}{_HORA}\s*({_DT}))", re.I)
_CONTINUO = re.compile(r"((?:inscri[çc]|edital|propostas?)[^.;]{0,90}?(?:fluxo\s+cont[íi]nuo|permanecem\s+abertas\s+enquanto)[^.;]{0,60})", re.I)


def _serve(texto: str, inicio: int, meio: str, data: str) -> bool:
    dono = re.search(r"(\S+(?:\s+d\w+)?)\s*$", texto[max(0, inicio - 34):inicio])       # «análise das», «resultado das» logo antes
    entre = re.sub(r"\([^)]*\)", " ", meio)                                          # o aparte do edital: (60 dias após a publicação)
    return not (dono and re.search(r"\sd\w+\s*$", " " + dono.group(1)) and _OUTRA.search(dono.group(1))
                or _OUTRA.search(entre) or re.search(_DT, entre, re.I) or _OUTRA.search(data))


def prazo(paginas: Iterable[tuple[int, str]]) -> tuple[str, str, int] | None:
    """(o valor, o trecho, a página) do prazo de inscrição, ou None. As páginas chegam como (número, texto)."""
    lidas = [(n, re.sub(r"\s+", " ", t.replace("\u200b", " "))) for n, t in paginas]

    def saida(t: str, n: int, ini: int, fim: int, valor: str) -> tuple[str, str, int]:
        return valor.strip(" ,.;:–-")[:300], t[max(0, ini - 40):fim + 60].strip()[:500], n

    for n, t in lidas:
        for m in _PRORROGADO.finditer(t):
            if re.search(r"inscri[çc]", t[max(0, m.start() - 320):m.start()], re.I):
                return saida(t, n, max(0, m.start() - 120), m.end(), m.group(0))
    for rx, grupo in ((_INTERVALO, 3), (_LIMITE, 3)):
        for n, t in lidas:
            for m in rx.finditer(t):
                if not _serve(t, m.start(), m.group(2), m.group(3)):
                    continue
                if rx is _LIMITE and _SO_INICIO.search(m.group(2)):
                    continue
                return saida(t, n, m.start(), m.end(grupo), m.group(grupo))
    for n, t in lidas:
        for m in _ANTES.finditer(t):
            if not _OUTRA.search(re.sub(r"\([^)]*\)", " ", m.group(0))):
                return saida(t, n, m.start(), m.end(), "até " + next(g for g in m.groups() if g))
    for n, t in lidas:
        m = _CONTINUO.search(t)
        if m:
            return saida(t, n, m.start(), m.end(), m.group(1))
    return None


_CONDICOES = (                                                    # (o que elimina, o que a frase não pode dizer)
    (re.compile(r"(?:inscrit|registrad|cadastrad|registro|inscri[çc][ãa]o|certifica)\w*(?:\s+[^\s.;]+){0,9}?\s+\W?(?:CMDCA|CMAS|CMDPI|"
                r"Conselho\s+Municipal\s+d\w+\s+(?:Direitos|Assist[êe]ncia|Pessoa|Idoso)[^.;,]{0,60})", re.I),
     re.compile(r"comiss[ãa]o|se\s+houver|caso\s+(?:a|possua)|dep[óo]sit|fundo\s+municipal|resolu[çc]|\?|reconhecimento", re.I)),
    (re.compile(r"(?:inscrit|registrad|cadastrad|cadastro|inscri[çc][ãa]o)\w*[^.;]{0,30}?(?:Cadastro\s+Nacional\s+de\s+Entidades?\s+de\s+Assist[êe]ncia\s+Social|CNEAS\b)", re.I),
     re.compile(r"se\s+houver|caso\s+(?:a|possua)|\?|dispensad", re.I)),
    (re.compile(r"(?:no\s+m[íi]nimo|m[íi]nim[oa]\s+de|h[áa]\s+(?:pelo\s+menos|mais\s+de)|pelo\s+menos|mais\s+de)\s*,?\s*\d{1,2}\s*(?:\([^)]{1,20}\)\s*)?"
                r"anos?\s*,?\s*(?:completos\s+)?(?:de\s+)?(?:exist|funda|atua[çc]|cadastro|constitu|CNPJ|funcionamento|inscri)\w*|"
                r"constitu[íi]d\w+\s+h[áa]\s*,?\s*(?:no\s+m[íi]nimo|pelo\s+menos|mais\s+de)?\s*,?\s*\d{1,2}\s*(?:\([^)]{1,20}\)\s*)?anos?", re.I),
     re.compile(r"\brede\b|executante|patrim[ôo]nio|dirigente|guarda", re.I)),
    (re.compile(r"(?:organiza[çc][õo]es|oscs?|entidades?|proponentes?|institui[çc][õo]es|associa[çc][õo]es)\b[^.;]{0,120}?\b(?:com\s+sede|sediad\w+|localizad\w+|"
                r"domiciliad\w+)\b[^.;]{0,30}?\b(?:no\s+(?:Munic[íi]pio|Estado)|na\s+cidade)\s+d\w+\s+[^.;,]{3,50}", re.I),
     re.compile(r"prior|pontu|prefer|crit[ée]rio|desempate|rua\b|avenida|pra[çc]a|sala\b|andar|\bCEP\b|site|p[áa]gina|endere[çc]o\s+eletr", re.I)),
    (re.compile(r"or[çc]amento\s+(?:institucional|anual)\b[^.;]{0,30}?(?:de\s+)?at[ée]\s+R\$\s?[\d.,]+\d", re.I), re.compile(r"projeto\s+de\s+at", re.I)),
    (re.compile(r"projetos?\s+(?:j[áa]\s+)?aprovad\w+\s+(?:em|n[oa]s?|pel[oa]s?)\s+[^.;]{0,60}?(?:incentivo|Pronac|Rouanet|lei\s+n?)[^.;,]{0,50}", re.I), re.compile(r"presta[çc][ãa]o", re.I)),
)


def condicoes(paginas: Iterable[tuple[int, str]], ja: str = "") -> list[str]:
    """As condições que eliminam, com as palavras do edital: a primeira de cada tipo, fora as que `ja` traz."""
    texto = " ".join(re.sub(r"\s+", " ", t.replace("\u200b", " ")) for _, t in paginas)
    saida: list[str] = []
    for rx, nao in _CONDICOES:
        if rx.search(ja):
            continue
        for m in rx.finditer(texto):
            frase = texto[max(0, texto.rfind(". ", 0, m.start()), texto.rfind("; ", 0, m.start()), m.start() - 90):m.end() + (260 if "anos?" in rx.pattern else 30)]
            if not nao.search(frase):
                saida.append(m.group(0).strip(" ,.;:–-")[:180])
                break
    return saida


_PEDIDOS = tuple(re.compile(x, re.I) for x in (                      # os documentos que o edital pede, um padrão por documento
    r"(?:contrato\s+social\s+ou\s+estatuto|estatuto\s+ou\s+contrato\s+social)(?:\s+social)?|estatuto\s+d[ao]\s+(?:organiza[çc][ãa]o|entidade|associa[çc][ãa]o|OSC)|estatuto(?:\s+social)?(?:\s+\S+){0,3}?\s+(?:registrad|atualizad|em\s+vigor|vigente|e\s+altera|devidamente)\w*|c[óo]pia\s+(?:simples\s+)?(?:do|dos)\s+(?:ato\s+constitutivo|estatuto)[^.;•(]{0,40}\b",
    r"atas?\s+de\s+elei[çc][ãa]o(?:\s+[^\s.;•]+){0,6}",
    r"(?:comprovante|cart[ãa]o|inscri[çc][ãa]o)[^.;•]{0,40}?(?:CNPJ|Cadastro\s+Nacional\s+d[ea]\s+Pessoas?\s+Jur[íi]dicas?)",
    r"rela[çc][ãa]o\s+nominal[^.;•]{0,40}?dirigentes",
    r"comprovante(?:\s+\S+){0,2}?\s+(?:de\s+)?(?:endere[çc]o|resid[êe]ncia|que\s+(?:a\s+\S+\s+)?funciona\s+no\s+endere[çc]o)(?:\s+d\w+\s+\w+)?",
    r"certid[^.;•]{0,90}?(?:tribut[áa]rios\s+federais|d[íi]vida\s+ativa\s+da\s+uni[ãa]o|fazenda\s+federal|receita\s+federal|d[ée]bitos\s+federa(?:l|is))",
    r"certid(?!\w+\s+(?:de\s+reconhecimento|negativa\s+criminal))[^.;•]{0,70}?(?:estadua(?:l|is)|fazenda\s+do\s+estado)",
    r"certid(?!\w+\s+(?:de\s+reconhecimento|negativa\s+criminal))[^.;•]{0,70}?(?:municipa(?:l|is)|fazenda\s+do\s+munic[íi]pio)",
    r"(?:certid|certificado|regularidade)[^.;•]{0,80}?(?:FGTS|Fundo\s+de\s+Garantia\s+do\s+Tempo\s+de\s+Servi[çc]o)",
    r"certid[^.;•]{0,60}?trabalhistas?",
    r"(?:comprovante\s+(?:de\s+)?conta\s+banc[áa]ria|extrato\s+banc[áa]rio|comprovante\s+banc[áa]rio)",
    r"declara[çc][ãa]o\s+de\s+n[ãa]o\s+parentesco",
    r"balan[çc]o\s+patrimonial|demonstra[çc][õo]es\s+cont[áa]beis",
    r"portf[óo]lio|relat[óo]rio\s+de\s+atividades",
))


def documentos(paginas: Iterable[tuple[int, str]], ja: str = "") -> list[str]:
    """Os documentos que o edital pede, com as palavras dele: o primeiro trecho de cada um, fora os que `ja` traz."""
    texto = " ".join(re.sub(r"\s+", " ", t.replace("\u200b", " ")) for _, t in paginas)
    achados = [m.group(0).strip(" ,.;:–-")[:110] for m in (rx.search(texto) for rx in _PEDIDOS if not rx.search(ja)) if m]
    return list(dict.fromkeys(achados))
