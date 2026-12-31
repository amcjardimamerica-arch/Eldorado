"""O prazo de inscrição, data por data: cada data do texto com a etapa de que ela é (25/12/2026).

Os leitores de antes procuram uma frase e pegam a data que vier depois. Medido nos trechos em que o Claude no Chrome provou o
prazo, eles achavam 64%: a hora no meio («até às 17h59 do dia 30/11/2026»), o verbo («se encerra às 18h do dia 16 de julho») e a
tabela partida bastavam para o edital sair «sem prazo», e sem o prazo não há estrela (R10). E às vezes a data vinha de outra etapa:
o resultado («será divulgado até 3 de fevereiro»), a portaria citada, o começo das inscrições.

Aqui a leitura parte da data. O texto perde a hora, o dia da semana e os apartes; cada data, ou período, é ligada à etapa que o
próprio texto dá: a da frase, ou a da linha da tabela, com a direção da tabela conferida (há cronograma com a data antes da etapa, e
ler ao contrário dá o prazo da etapa vizinha). Só vale a data da inscrição ou da entrega da proposta. O texto riscado pela errata
(«onde se lê») não conta, e a prorrogação vence o prazo antigo. Com prazos diferentes no mesmo texto, ou sem saber de quem é a data,
a resposta é nenhuma: a data errada fecha um edital aberto.

Só lê texto; não grava nada.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

MES = r"(?:janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)"
_DATA = (rf"(?:\d{{1,2}}[/.-]\d{{1,2}}[/.-]\d{{4}}\b|\d{{1,2}}/\d{{1,2}}/\d{{2}}\b|\d{{4}}-\d{{2}}-\d{{2}}(?!\d)|"
         rf"\d{{1,2}}\s*[º°ªo]?\s+(?:de\s+)?{MES}\b(?:(?:\s+de|\s*/)?\s*\d{{4}}\b)?|\d{{1,2}}/\d{{1,2}}(?![/\d%]|\.\d))")
_DIA = rf"(?:{_DATA}|\d{{1,2}}\s*[º°ªo]?(?=\s+(?:a|à|e|ao|at[ée])\s))"                     # o começo do período pode vir sem o mês ou o ano

# o que se tira do meio da data: a hora, o dia da semana, o fuso, o aparte sem data dentro, a marca da lista
_HORAS = r"(?:h(?:oras?|rs?|s)?\b\.?)"
_MIN = r"(?:min(?:utos?)?|m)\b"
_HORA = (rf"(?:\b(?:a\s+partir\s+)?(?:[àáa]s?|das)\s*)?(?<![\d/.,-])(?:[01]?\d|2[0-4])\s*"
         rf"(?:h\s*[0-5]\d(?:\s*{_MIN})?|[:;]\s*[0-5]\d(?::[0-5]\d)?|{_HORAS}(?:\s*(?:e\s+)?[0-5]?\d\s*{_MIN})?)(?:\s*{_HORAS})?")
_SEMANA = r"\b(?:segunda|ter[çc]a|quarta|quinta|sexta)(?:\s*-\s*feira\b\s*,?|\b\s*,?(?=\s*[(\d)]))|\b(?:s[áa]bado|domingo)\b\s*,?"
_FUSO = r",?\s*\b(?:no\s+)?hor[áa]rio(?:\s+oficial)?\s+d[eo]\s+(?:Bras[íi]lia|Distrito\s+Federal)\b(?:\s*[-/–]\s*DF)?|\bGMT\s*[-+]?\d+\b"
_APARTE = r"\((?![^()]{0,80}\d\s*(?:/|de\s+[a-z]))[^()]{0,70}\)"
_SOBRA = re.compile(rf"(?:{_HORA}|{_SEMANA}|{_FUSO}|{_APARTE}|\bmeia[- ]noite\b|[\s\u200b\"“”'‘’*_|·•●▪\[\]]+)", re.I)

# «das 8h de 11 de novembro às 17h59 de 25 de novembro»: sem a hora sobrava «11 de novembro de 25 de novembro», e o começo saía como fim
_HORA_DE = re.compile(rf"({_DATA}\s*,?\s*(?:at[ée]\s+)?(?=[àáa]s?\s*\d){_HORA}\s*(?:(?:{_FUSO}|{_APARTE})\s*)?)de(?=\s+{_DATA})", re.I)

_LIGA = r"(?:[\s,:;.–-]|\b(?:o|a|em|no|na|de|do|da|dia|dias|data|dos|os|este|esta|as|às?|pr[óo]xim[oa]|impreterivelmente|limite)\b)*"
_FECHA = r"(?:se\s+)?(?:encerr\w+|t[ée]rmin\w+|finaliz\w+|fecha\w*|estende\w*|segue\w*|vai|v[ãa]o|vigora\w*|fim|final)(?:-se)?"
_PERIODO = re.compile(
    rf"(?<![\d/.,-])(?P<ini>{_DIA})(?P<liga>\s*,?\s*(?:e\s+|com\s+|,\s*)?(?:data\s+)?(?:{_FECHA}(?:\s+(?:d[aeo]s?\s+)?"
    rf"(?:inscri[çc][õo]es|propostas|prazo|per[íi]odo))?{_LIGA}(?:at[ée]{_LIGA})?|(?:a|à|at[ée]|ao|e|–|-)\s+{_LIGA}(?:at[ée]{_LIGA})?|"
    rf"[–-]\s*|do\s+dia\s+))(?P<fim>{_DATA})", re.I)
_SO = re.compile(rf"(?<![\d/.,-])(?P<fim>{_DATA})", re.I)

# de quem é a data: a inscrição e a entrega da proposta; o resto é de outra etapa
_COISA = (r"(?:propostas?|projetos?|proposituras|candidaturas?|(?:cartas?[- ])?consultas?|solicita[çc][õo]es|pedidos?|envelopes?|"
          r"manifesta[çc][õo]es\s+de\s+interesse)(?:\s+(?:completas?|fina(?:l|is)|t[ée]cnicas?|preliminar(?:es)?|cultura(?:l|is)|socia(?:l|is)))?")
_ENTREGA = (r"(?:envi(?:o|ad[ao]s?|ar|em)|apresenta(?:[çc][ãa]o|r|d[ao]s?)|recebimento|recebid[ao]s?|recebe(?:r|r[áa]|m)?|entreg(?:a|ues?|ar)|"
            r"submiss(?:[ãa]o|[õo]es)|submet(?:er(?:em)?|id[ao]s?)|protocol(?:o|ad[ao]s?|ar)|encaminha(?:r|d[ao]s?|mento)|postagem|"
            r"cadastra(?:r|d[ao]s?|mento)|aceit[ao]s)")
_MODO = (r"(?:dever[ãa]o|dever[áa]|devem|deve|poder[ãa]o|poder[áa]|podem|pode|ser[ãa]o|ser[áa]|ser|n[ãa]o|s[ãa]o|obrigatoriamente|"
         r"necessariamente|exclusivamente|somente|apenas|que)")
_PODE_SER = r"(?:dever[ãa]o|dever[áa]|devem|deve|poder[ãa]o|poder[áa]|podem|pode)\s+ser"
_INSCRICAO = re.compile(
    rf"\b(?:ins?cri[çc](?:[ãa]o|[õo]es)|(?:ser|sejam)\s+(?:\w+\s+)?inscrit[ao]s?|inscrever(?:-se|em)?|inscreva-se|credenciamento|"
    rf"{_ENTREGA}\b(?:\s+[^\s\d.;:]+){{0,4}}?\s+{_COISA}|{_COISA}\s+(?:{_MODO}\s+){{0,4}}{_ENTREGA}|submiss(?:[ãa]o|[õo]es)|"
    rf"{_COISA}\b[^.;]{{0,90}}?\b{_PODE_SER}\s+(?:\w+\s+)?{_ENTREGA}|(?:final|limite|t[ée]rmino|encerramento)\s+(?:d[ao]s?|para)\s+(?:as?\s+)?propostas|"
    rf"(?:chamada|edital|sele[çc][ãa]o|chamamento|ciclo)\s+(?:[^\s\d.;:]+\s+){{0,4}}?abert[ao]s?)\b", re.I)
_OUTRA = re.compile(
    r"resultad|recurs[oa]s?\b|interposi|impugna|esclareciment|\ban[áa]lise|avalia|homologa|divulga|publica|presta[çc][ãa]o\s+de\s+contas|"
    r"vig[êe]ncia|vigor\b|execu[çc][ãa]o|executad|habilita|selecionad|sele[çc][ãa]o\s+d[aeo]s|aprovad|assinatura|sess[ãa]o|abertura\s+d[oe]s?\s+envelopes|"
    r"oficina|semin[áa]rio|congresso|simp[óo]sio|f[óo]rum|confer[êe]ncia|\bencontro\b|an[úu]ncio|\blives?\b|webin|evento|\bR\$|\bn[º°.]\s*\d|\b(?:decreto|portaria|resolu[çc][ãa]o|instru[çc][ãa]o\s+normativa|of[íi]cio)\b|"
    r"\b(?:lei|processo)\b(?=[^.;]{0,40}\d)|nascid|fundad|constitu[íi]d|criad[ao]|lan[çc]a|julgament|reuni[ãa]o|entrevista|pagament|repass|contrata|celebra|"
    r"capta[çc]|conclus|conclu[íi]|sorteio|premia[çc][ãa]o|cerim[ôo]nia|pitch|visita|complementa|dilig[êe]ncia|vencedor|contemplad|classifica|convoca|"
    r"comprova|confirma|elabora|estread|filmad|produzid|finalizad|exibid|valid(?:ade|a[çc])|posse|elei[çc]|vota[çc]|audi[êe]ncia|festival|exposi[çc]|contrarraz|emendas?\b|"
    r"ano-base|exerc[íi]cio|contrato|relat[óo]rio|deferi|lista\b|ouvinte|reconsidera|anteced|"
    r"(?<!\bser )(?<!ser[ãa]o )(?<!ser[áa] )(?<!\bforam )(?<!\bfoi )(?<!\bs[ãa]o )(?<![õo]es )(?<![ãa]o )(?<!gratuitas, )(?<!gratuitas e )realizad", re.I)
# «as propostas selecionadas devem ser enviadas», «apresentação e avaliação dos projetos»: não é a entrega da inscrição
_QUALIFICA = re.compile(r"selecionad|aprovad|habilitad|classificad|contemplad|vencedor|premiad|convocad|deferid|homologa|avalia|an[áa]lise|julga|divulga|"
                        r"\bemendas?\b", re.I)                             # «apresentação de emendas a projeto»: a lei em votação, não o edital
# «análise das propostas», «divulgação e homologação das inscrições»: quem manda é a primeira palavra. Os dois-pontos fecham o rótulo («Não
# divulgada Quando ocorre: Período de Inscrição: Até 05/01/2027»)
_DE_OUTRA = re.compile(r"\s*(?:[^\s\d:]+\s+){0,3}?(?:d[aeo]s?|e|para|sobre|contra|[àa]s?)\s*", re.I)
# a segunda etapa é de quem já foi escolhido: «as instituições habilitadas deverão apresentar o projeto detalhado», «54 pré-propostas, que serão
# convidadas a apresentar propostas finais». O convite geral («ficam convidadas») e o registro («habilitadas no CMDCA») continuam a ser a inscrição
_JA_ESCOLHIDOS = re.compile(
    r"\b(?:pr[ée]-?\s*)?(?:(?:selecionad|classificad|aprovad|contemplad|habilitad(?![ao]s\s+(?:n[ao]s?|junto|perante|para|pel[ao])\b))[ao]s|"
    r"(?:semi)?finalistas)\s*,?\s+(?:[^\s\d.;:]+\s+){0,6}?(?:dever[ãa]o|devem|ter[ãa]o|ser[ãa]o|poder[ãa]o|podem|precisam)\b[^.;:]{0,60}$|"
    r"\b(?:ser[ãa]o|sejam|forem)\s+(?:convidad|convocad)[ao]s\b[^.;:]{0,60}$", re.I)
# «as inscrições para o festival X foram prorrogadas até»: o verbo é das inscrições, qualquer que seja o nome da chamada
_NOME_DA_CHAMADA = re.compile(r"inscri[çc][õo]es\s+(?:para|d[aeo]s?|n[ao]s?|à|às|aos?)\s", re.I)
_VERBO = re.compile(r"\b(?:est[ãa]o|estar[ãa]o|ficam|ficar[ãa]o|seguem|permanecem|continuam|foram|s[ãa]o|ser[ãa]o|dever[ãa]o\s+ser|devem\s+ser|podem\s+ser|"
                    r"poder[ãa]o\s+ser)\s+(?:\w+\s+){0,2}?(?:abertas|prorrogadas|recebidas|aceitas|enviadas|realizadas|feitas|efetuadas)\b|"
                    r"\b(?:v[ãa]o|seguem|encerram(?:-se)?|terminam)(?=\s+(?:at[ée]|em|no|dia|de)\b)", re.I)
_COMECO = re.compile(r"(?:a\s+partir\s+d|\bdesde|in[íi]ci|abertura|\babrem?\b|abrir[ãa]o|abert[ao]s?\s+(?:em|n[oa]|dia|ap[óo]s)|come[çc]|reabr|publicad|"
                     r"dispon[íi]ve)", re.I)
_ATE = re.compile(r"(?:\bat[ée]|encerra(?:m|r[áa]|r[ãa]o|ndo|ram)?|encerrou|encerrad[ao]s?\s+(?:em|no|dia|[àa]s?)|encerramento|t[ée]rmin\w*|\bfim|\bfinal|"
                  r"\bfecha\w*|limite|\bprazo|m[áa]xim[oa]|prorrogad\w*(?:\s+(?:para|at[ée]))|alterad\w*\s+para|ap[óo]s|\b[ée]|ser[áa])(?:-se)?"
                  r"(?:\s+(?:d[aeo]s?|para|as?|os?|ser[áa]|[ée]|at[ée]|em|no|na|dia|data|esta?|pr[óo]xim[oa])\b|\s*[:,–-])*\s*$", re.I)
_ROTULO_FIM = re.compile(r"(?:encerramento|t[ée]rmino|\bfim|\bfinal|fechamento|limite|\bprazo)", re.I)
_PRORROGA = re.compile(r"prorrog\w*|\bnov[oa]\s+(?:prazo|data)|estendid[ao]|adiad[ao]|alterad[ao]\s+para", re.I)
_PRORROGADO_ATE = re.compile(r"(?:prorrogad[ao]s?|estendid[ao]s?|adiad[ao]s?|alterad[ao]s?)\s+(?:para|at[ée])\s+(?:o\s+)?(?:dia\s+)?$", re.I)
_SO_PRORROGA = re.compile(r"\W*(?:e\s+)?(?:foi\s+|foram\s+)?(?:prorrog\w+|estendid[ao]s?|adiad[ao]s?)\W*(?:(?:at[ée]|para|o|dia)\W*)*", re.I)
_ERRATA = re.compile(r"onde\s+se\s+l[êe]\b.{0,900}?(?=leia-?\s*se\b)", re.I | re.S)
_DA_PUBLICACAO = re.compile(r"\bd[ao]\s+(?:data\s+d[ae]\s+)?(?:sua\s+)?publica[çc][ãa]o(?:\s+d[eo](?:st[ea])?\s+\w+)?", re.I)      # o começo, por extenso
_AS_INSCRICOES = re.compile(r"\s*,?\s*(?:as\s+)?inscri[çc][õo]es\b", re.I)                         # «estão abertas, até 28 de agosto, as inscrições»
# «no período de 10 de janeiro de 2027 a 27 de março de 2027, estarão abertas as inscrições»: a fórmula de abertura dos editais
_ABREM_DEPOIS = re.compile(r"\s*,?\s*(?:est[ãa]o|estar[ãa]o|est[áa]|estar[áa]|ficam|ficar[ãa]o|ser[ãa]o)\s+(?:\w+\s+){0,2}?"
                           r"(?:(?:abert|recebid)\w*\s+(?:(?:as?|os?|d[aeo]s?|para|prazo|per[íi]odo|novas?)\s+){0,5}(?:inscri|credenciamento|propostas|projetos)|"
                           r"realizad\w*\s+(?:as?\s+|o\s+)?(?:inscri|credenciamento))", re.I)
_ABERTAS_ATE = re.compile(r"\b(?:abert[ao]s|prorrogad[ao]s)\s*,?\s*at[ée]\s+(?:o\s+)?(?:pr[óo]ximo\s+)?(?:dia\s+)?$", re.I)
_MAIS_UM = re.compile(r"\s*(?:,|;|\be\b|,\s*e\b)\s*(?:de|do\s+dia|entre(?:\s+os\s+dias)?)?\s*", re.I)    # «de 15 a 30 de abril, de 1º a 30 de junho»

# a data sozinha é o começo de um período que não se fechou quando o texto segue para outra data ou para o que a encerra («até o preenchimento das
# vagas»). A hora já saiu do texto («até as 17h») e a frase seguinte pode começar por «A»: isso não faz dela um começo. Colado nela, «até» diz o fim
_NAO_FECHOU = re.compile(rf"\s*,?\s*(?:(?:at[ée]|à|às|a)\b(?:\s+[^\s\d]+){{0,4}}\s+(?:{_DATA}|definir)|(?:at[ée]|enquanto)\s+(?:[^\s\d,.;:]+\s+){{0,4}}?"
                         r"(?:preench|esgot|complet|atingi|limite|final|fim\b|t[ée]rmin|encerra|houver|dur(?:ar|em)))", re.I)
_ATE_O_DIA = re.compile(r"\bat[ée]\s+(?:(?:o|do|de)\s+)?(?:dia\s+)?$", re.I)
_DO_DIA = re.compile(r"\b(?:de|desde|do\s+dia)\s+$", re.I)                                             # «de 16 de abril até as 23h do dia…»
_ATE_ALGO = re.compile(r"\s*,?\s*(?:at[ée]|às?|(?-i:a))\b", re.I)                                       # o «A» maiúsculo começa outra frase

# a direção da tabela: a data antes da etapa («DATA ETAPA») ou depois dela («ETAPA DATA»)
_NOME = r"(?:etapas?|fases?|atividades?|eventos?|a[çc][õo]es|a[çc][ãa]o|descri[çc][ãa]o|marcos?|procedimentos?|ocorr[êe]ncias?)"
_QUANDO = r"(?:datas?|prazos?|per[íi]odos?|dias?)(?:\s*/\s*\w+)?"
_CAB_ANTES = re.compile(rf"(?:\b{_QUANDO}\s+(?:e\s+hor[áa]rios?\s+)?(?:d[aeo]s?\s+)?{_NOME}|\b(?:datas|prazos))\W*(?:\d{{1,2}}\W+)?$", re.I)
_CAB_DEPOIS = re.compile(rf"\b{_NOME}(?:\s+d[aeo]s?\s+\w+)?\W+{_QUANDO}\b", re.I)
LINHAS = 60                                                                    # o cronograma mais comprido que se procura, em linhas
_PRIMEIRA = re.compile(r"\b(?:publica[çc][ãa]o|lan[çc]amento|divulga[çc][ãa]o)\s+(?:d[aeo]s?\s+)?(?:\w+\s+)?"
                       r"(?:edital|chamada|chamamento|aviso|regulamento)", re.I)


@dataclass(frozen=True)
class Prazo:
    inicio: str | None
    fim: str
    ini: int                       # onde está a prova, no texto recebido
    ate: int
    prorrogado: bool = False


@dataclass
class _Marco:
    ini: int
    fim: int
    de: str | None                 # o começo do período
    ate: str                       # o fim, ou a data sozinha


def enxuto(texto: str) -> tuple[str, Callable[[int], int], list[int]]:
    """O texto sem a hora, o dia da semana e os apartes; a função que leva a posição nele de volta ao texto recebido; e onde havia
    marca de lista (•)."""
    partes: list[str] = []
    marcas: list[int] = []
    novas, velhas, i, n = [0], [0], 0, 0
    for m in _SOBRA.finditer(texto):
        if m.start() > i:
            partes.append(texto[i:m.start()])
            novas.append(n)
            velhas.append(i)
            n += m.start() - i
        if partes and not partes[-1].endswith(" "):
            partes.append(" ")
            novas.append(n)
            velhas.append(m.start())
            n += 1
        if re.search("[•●▪]", m.group(0)):
            marcas.append(n)
        i = m.end()
    partes.append(texto[i:])
    novas.append(n)
    velhas.append(i)

    def onde(p: int) -> int:
        k = bisect_right(novas, p) - 1
        return min(len(texto), velhas[k] + p - novas[k])
    return "".join(partes), onde, marcas


def _chave(data: str) -> tuple[int, int, int]:
    """(ano, mês, dia) da data como está escrita; 0 no que ela não diz."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", data)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    m = re.match(r"(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?", data)
    if m:
        ano = int(m.group(3) or 0)
        return (ano + 2000 if 0 < ano < 100 else ano), int(m.group(2)), int(m.group(1))
    m = re.match(rf"(\d{{1,2}})\D+?({MES})\D*(\d{{4}})?", data, re.I)
    if m:
        nomes = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
        return int(m.group(3) or 0), nomes.index(m.group(2)[:3].lower()) + 1, int(m.group(1))
    return 0, 0, int(re.match(r"\d+", data).group(0))             # type: ignore[union-attr]


def _existe(data: str) -> bool:
    ano, mes, dia = _chave(data)
    return 0 < dia <= (29 if mes == 2 else 30 if mes in (4, 6, 9, 11) else 31) and mes <= 12 and (ano == 0 or 1990 < ano < 2100)


def _com_o_mes(de: str, ate: str) -> str:
    """O começo com o mês do fim, quando o texto só dá o dia: «15 a 30 de abril» → «15 de abril»."""
    if _chave(de)[1]:
        return de
    m = re.match(rf"\d{{1,2}}(/\d{{1,2}}(?:/\d{{2,4}})?)|\d{{1,2}}\D+?({MES})", ate, re.I)
    if not m:
        return de
    dia = re.match(r"\d+", de).group(0)                           # type: ignore[union-attr]
    return f"{dia}{m.group(1)}" if m.group(1) else f"{dia} de {m.group(2)}"


def _marcos(e: str) -> list[_Marco]:
    achados: list[_Marco] = []
    i = 0
    m, s = _PERIODO.search(e), _SO.search(e)
    while s or m:
        if m and (not s or m.start() <= s.start()):
            liga = m.group("liga").strip(" ,").lower()
            dois = bool(re.fullmatch(r"e(?:\s+(?:o|os|dias?))*", liga)) and not re.search(      # «12 e 13 de maio»: dois dias, não um período
                r"entre\s+(?:as?\s+datas?\s+de\s+|os?\s+dias?\s+|o\s+per[íi]odo\s+de\s+)?$", e[max(0, m.start() - 28):m.start()], re.I)
            achados.append(_Marco(m.start(), m.end(), None if dois else _com_o_mes(m.group("ini"), m.group("fim")), m.group("fim")))
            i = m.end()
        else:
            assert s is not None
            achados.append(_Marco(s.start(), s.end(), None, s.group("fim")))
            i = s.end()
        if m and m.start() < i:
            m = _PERIODO.search(e, i)
        if s and s.start() < i:
            s = _SO.search(e, i)
    juntos: list[_Marco] = []
    for x in (x for x in achados if _existe(x.ate) and (x.de is None or _existe(x.de))):
        y = juntos[-1] if juntos else None
        colados = y and y.de is None and x.de is None and not e[y.fim:x.ini].strip()
        if y and colados and _chave(y.ate)[0] and _chave(x.ate)[0]:
            juntos[-1] = _Marco(y.ini, x.fim, y.ate, x.ate)                    # as duas colunas: a do começo e a do fim
        else:
            juntos.append(x)
    return juntos


def _ultimo(rx: re.Pattern, t: str) -> re.Match | None:
    achados = list(rx.finditer(t))
    return achados[-1] if achados else None


_PONTO = re.compile(r"[.;!?]\s+(?=\S)|[.;]\s*$")


def _frase(t: str) -> str:
    """O que há antes da data, na mesma frase. A célula que termina em ponto («Encerramento das inscrições. 30/11») também conta."""
    m = _ultimo(_PONTO, t)
    if not m:
        return t
    resto = t[m.end():]
    if m.group(0)[0] in ".;" and re.fullmatch(r"[\s\W\d]*(?:(?:de|do|da|o|a|em|no|dia|at[ée]|entre)\s*)*", resto, re.I):
        q = _ultimo(_PONTO, t[:m.start()])
        celula = t[q.end() if q else 0:m.start()]
        return f"{celula} {resto}" if len(celula) <= 110 else resto
    return resto


def _direcao(e: str, ms: list[_Marco], i: int, marcas: list[int]) -> str | None:
    """Na tabela, a data vem «depois» da etapa ou «antes» dela; None quando o texto não deixa saber."""
    def marca(a: int, b: int) -> int | None:                                  # a última marca de lista entre as duas posições
        k = bisect_right(marcas, b) - 1
        return marcas[k] if k >= 0 and marcas[k] >= a else None

    def item_da_lista(j: int) -> bool:
        return 0 <= j < len(ms) and (p := marca(ms[j].ini - 3, ms[j].ini)) is not None and not e[p:ms[j].ini].strip(" –-")
    if item_da_lista(i) and (item_da_lista(i - 1) or item_da_lista(i + 1)):
        return "antes"                                                        # «• 9 de novembro de 2026 Data limite para submissão»
    k = i
    while not _CAB_ANTES.search(e[max(0, ms[k].ini - 60):ms[k].ini]):
        if k == 0 or ms[k].ini - ms[k - 1].fim > 220:
            break
        if i - k >= LINHAS:                    # o diário lista milhares de datas seguidas: isso não é o cronograma de um edital
            return None
        k -= 1
    else:
        return "antes"
    sem_etapa_antes = _etapa(_frase(e[max(0, ms[k].ini - 170):ms[k].ini])) is None
    # o que há entre uma data e outra; a primeira da tabela, sem a etapa antes dela, olha para a seguinte
    ultima = k + 1 if i == k and k + 1 < len(ms) and ms[k + 1].ini - ms[k].fim <= 220 and sem_etapa_antes else i
    entre = [e[ms[j - 1].fim:ms[j].ini] for j in range(k + 1, ultima + 1)]
    if entre and all(re.match(r"\W*\d{1,2}[.)º°ª]?\s+\D", x) for x in entre):
        return "depois"                                                       # «13/02/2026 2 Envio das propostas 15/03/2026»
    if entre and all(re.search(r"\D\s\d{1,2}[.)º°ª]?\W*$", x) for x in entre):
        return "antes"                                                        # «Publicação do edital 2 13/02/2026 Envio»
    if entre and all(re.search(r"[:–-]\s*(?:de|at[ée]|entre|o|dia|\s)*$", x, re.I) for x in entre):
        return "depois"                                                       # «Envio das propostas: 15/03/2026»
    cab = e[max(0 if k == 0 else ms[k - 1].fim, ms[k].ini - 200):ms[k].ini]
    if entre and marca(ms[k].ini - 200, ms[k].ini - 4) is not None and all(marca(ms[j].fim, ms[j].fim + 3) is not None for j in range(k, ultima)):
        return "depois"                                                       # «• Inscrições até 10/09 • Resultado em 10/10»
    if entre and sem_etapa_antes and all(re.match(r"\s*[–-]\s+\S", x) for x in (*entre, e[ms[i].fim:ms[i].fim + 6])) and not re.search(r"[–-]\s*$", cab):
        return "antes"                                                        # «30 de junho de 2026 – Encerramento das inscrições»
    # a primeira etapa do cronograma é a publicação do edital: de que lado da primeira data ela está
    depois, antes = _PRIMEIRA.search(cab[-150:]), _PRIMEIRA.match(e[ms[k].fim:ms[k].fim + 80].lstrip(" -–:"))
    if bool(depois) != bool(antes):
        return "depois" if depois else "antes"
    return "depois" if _CAB_DEPOIS.search(cab) else None


def _etapa(rotulo: str, primeira: bool = False) -> re.Match | None:
    """A inscrição, quando é dela a data: a etapa mais perto (a última antes da data; na tabela invertida, a primeira depois)."""
    ins = [m for m in _INSCRICAO.finditer(rotulo) if not _QUALIFICA.search(m.group(0))]
    if not ins:
        return None
    outras = [m for m in _OUTRA.finditer(rotulo) if not any(x.start() <= m.start() < x.end() for x in ins)]
    m = ins[0] if primeira else ins[-1]
    if not primeira and not re.match("ins?cri", m.group(0), re.I) and _JA_ESCOLHIDOS.search(rotulo[ins[-2].start() if len(ins) > 1 else 0:m.start()]):
        return None
    if any(o.start() < m.start() if primeira else o.start() > m.start() for o in outras):
        verbo = None if primeira or not _NOME_DA_CHAMADA.match(rotulo, m.start()) else _ultimo(_VERBO, rotulo)
        if verbo is None or any(o.start() >= verbo.end() for o in outras) or _QUALIFICA.search(rotulo[m.start():m.end() + 25]):
            return None
    return None if any(o.start() < m.start() and _DE_OUTRA.fullmatch(re.sub(r"^\S*", "", rotulo[o.start():m.start()])) for o in outras) else m


def _ler(e: str, marcas: list[int]) -> list[Prazo]:
    ms, saida, ultimo = _marcos(e), [], -1
    for i, x in enumerate(ms):
        if x.de and _chave(x.de)[0] and _chave(x.de) > _chave(x.ate) and _chave(x.ate)[0]:
            continue
        antes = ms[i - 1].fim if i else 0
        prox = ms[i + 1].ini if i + 1 < len(ms) else len(e)
        cru = e[max(antes, x.ini - 170):x.ini]
        em_tabela = (i > 0 and x.ini - antes <= 170) or prox - x.fim <= 170
        direcao = _direcao(e, ms, i, marcas) if em_tabela else None
        rot = _DA_PUBLICACAO.sub(lambda m: " " * len(m.group(0)), _frase(cru))
        etapa = _etapa(rot)
        if direcao == "antes":
            rot = re.split(r"[.;]\s", e[x.fim:min(prox, x.fim + 130)])[0]
            etapa = _etapa(rot, True)
            chefe = rot[:etapa.end()] if etapa else ""
            if etapa and not _COMECO.search(chefe) and (x.de or _ROTULO_FIM.search(chefe)):
                saida.append(Prazo(x.de, x.ate, x.ini, x.fim + etapa.end(), bool(_PRORROGA.search(rot))))
            continue
        if ultimo == i - 1 and saida and etapa is None:
            s = saida[-1]
            # «inscrições até 13/08 – Prorrogado até 03/09»: a prorrogação logo depois do prazo é dele
            if x.de is None and _SO_PRORROGA.fullmatch(cru):
                saida.append(Prazo(s.inicio, x.ate, s.ini, x.fim, True))
                ultimo = i
                continue
            # vários períodos da mesma inscrição, na lista ou com o mesmo começo («Cultura: 11/05 a 30/09 · Pronas: 11/05 a 15/12»)
            if x.de and s.inicio and (_MAIS_UM.fullmatch(cru) or (_chave(x.de) == _chave(s.inicio) and not _OUTRA.search(cru))):
                saida[-1] = replace(s, fim=max(s.fim, x.ate, key=_chave) if _chave(s.fim)[0] and _chave(x.ate)[0] else x.ate, ate=x.fim)
                ultimo = i
                continue
        if etapa is None:
            if (_ABERTAS_ATE.search(rot) and _AS_INSCRICOES.match(e, x.fim)) or (
                    (x.de or _ATE_O_DIA.search(rot)) and _ABREM_DEPOIS.match(e, x.fim) and not _OUTRA.search(rot[-60:])):
                saida.append(Prazo(x.de, x.ate, max(antes, x.ini - 40), x.fim + 25, bool(_PRORROGA.search(rot[-40:]))))
                ultimo = i
            continue
        comeca = x.ini - len(rot) + etapa.start()
        # a etapa colada na data anterior, sem saber a direção da tabela: na dúvida, nada
        if i > 0 and direcao is None and comeca - antes <= 16 and not re.search(r"[.;!?]\s", e[antes:comeca]) and not _PRORROGADO_ATE.search(rot):
            continue
        entre, prefixo = rot[etapa.end():], rot[max(0, etapa.start() - 45):etapa.start()]
        prorrogado = bool(_PRORROGA.search(prefixo + rot[etapa.start():]))
        if x.de:
            saida.append(Prazo(x.de, x.ate, comeca, x.fim, prorrogado))
            ultimo = i
            continue
        if not _ATE_O_DIA.search(rot) and (_NAO_FECHOU.match(e, x.fim) or (_DO_DIA.search(rot) and _ATE_ALGO.match(e, x.fim))):
            continue
        limite = _ATE.search(rot)
        if (_COMECO.search(entre) or re.search(r"(?:in[íi]cio|abertura|come[çc]o)\s+d", prefixo, re.I)) and not re.search(
                r"(?:\bat[ée]|encerra\w*|t[ée]rmin\w*)(?:\s+\S+){0,3}\s*$", rot[etapa.start():], re.I):
            continue
        rotulo = _ROTULO_FIM.search(prefixo + etapa.group(0)) and re.fullmatch(r"(?:\s*[^\s\d.;]+){0,5}[\s:,.–-]*", entre)
        if (limite and x.ini - comeca <= 170) or rotulo:
            saida.append(Prazo(None, x.ate, comeca, x.fim, prorrogado))
            ultimo = i
    return saida


def prazos(texto: str) -> list[Prazo]:
    """Todos os prazos de inscrição do texto, na ordem, com a posição da prova no texto recebido."""
    limpo = _ERRATA.sub(lambda m: re.sub(r"\S", " ", m.group(0)), texto)      # o que a errata riscou; as posições continuam as mesmas
    limpo = _HORA_DE.sub(lambda m: m.group(1) + "a ", limpo)
    e, onde, marcas = enxuto(limpo)
    return [Prazo(p.inicio, p.fim, onde(p.ini), onde(min(p.ate, len(e)) - 1) + 1, p.prorrogado) for p in _ler(e, marcas)]


def escritas(valor: str) -> list[tuple[int, int, int]]:
    """As datas de um valor, na ordem, como (ano, mês, dia); 0 no ano que ele não diz."""
    return [_chave(m.group("fim")) for m in _SO.finditer(valor)]


def _igual(a: str, b: str) -> bool:
    x, y = _chave(a), _chave(b)
    return x[1:] == y[1:] and (x[0] == y[0] or not x[0] or not y[0])


def escolher(achados: Iterable[Prazo]) -> Prazo | None:
    """O prazo do texto: o único, ou o prorrogado. Dois prazos diferentes não se resolvem aqui."""
    achados = list(achados)
    novos = [p for p in achados if p.prorrogado]
    if novos:
        melhor = max(novos, key=lambda p: _chave(p.fim))
        if not _chave(melhor.fim)[0] and (com_ano := [_chave(p.fim) for p in achados if _chave(p.fim)[0]]):
            # «prorrogadas até 27/07», de um prazo que era 15/07/2026: o ano é o do prazo antigo, ou o seguinte
            iguais = [k for k in com_ano if k[1:] == _chave(melhor.fim)[1:]]
            antigo = max(iguais or com_ano)
            _, mes, dia = _chave(melhor.fim)
            ano = antigo[0] + ((mes, dia) < antigo[1:])
            if (ano - antigo[0]) * 372 + (mes - antigo[1]) * 31 + dia - antigo[2] > 124:       # mais de quatro meses: é a prorrogação de outra chamada
                return None
            melhor = replace(melhor, fim=f"{melhor.fim}/{ano}" if "/" in melhor.fim else f"{melhor.fim} de {ano}")
        m = _chave(melhor.fim)
        if all(k <= m if k[0] and m[0] else k[1:] <= m[1:] for k in (_chave(p.fim) for p in achados)):
            return melhor
        return None
    if not achados or not all(_igual(p.fim, achados[0].fim) for p in achados):
        return None
    return max(achados, key=lambda p: (_chave(p.fim)[0] > 0, p.inicio is not None))      # o que diz o ano e o período


def prorrogacao_em_duvida(paginas: Iterable[tuple[int, str]], valor: str) -> bool:
    """31/12/2026: o texto fala de uma prorrogação sem ano, ou posterior ao `valor` lido, e não se sabe se é a deste edital: a data de antes dela não
    encerra o livro. A prorrogação de uma edição passada não põe em dúvida o prazo de agora."""
    achados, lida = prazos("\n".join(t for _, t in paginas)), escritas(valor)[-1:]
    return bool(lida) and escolher(achados) is None and any(p.prorrogado and (not _chave(p.fim)[0] or _chave(p.fim) > lida[0]) for p in achados)


def de_outra_etapa(valor: str, texto: str) -> bool:
    """31/12/2026: a data que o texto dá só a outra etapa (a análise, a execução, a vigência) não contradiz o prazo da inscrição."""
    e, _, _ = enxuto(texto)
    alvo, marcos = escritas(valor)[-1:], _marcos(e)
    rotulos = [e[max(marcos[i - 1].fim if i else 0, x.ini - 120):x.ini] for i, x in enumerate(marcos) if alvo and _chave(x.ate) == alvo[0]]
    return bool(rotulos) and all(_OUTRA.search(r) and not _INSCRICAO.search(r) for r in rotulos)


def _escrita(data: str) -> str:
    """A data na forma que a régua do prazo lê: «26 outubro de 2025» → «26 de outubro de 2025»; «09.11.2026» → «09/11/2026»."""
    data = re.sub(rf"^(\d{{1,2}})\s*[º°ªo]?\s+(?:de\s+)?({MES})(?:\s+de|\s*/)?\s*(\d{{4}})?$",
                  lambda m: f"{m.group(1)} de {m.group(2)}" + (f" de {m.group(3)}" if m.group(3) else ""), data.strip(), flags=re.I)
    return re.sub(r"^(\d{1,2})[.-](\d{1,2})[.-](\d{4})$", r"\1/\2/\3", re.sub(r"(?<=\d)\s*[º°ªo]$", "", data))


def prazo(paginas: Iterable[tuple[int, str]]) -> tuple[str, str, int] | None:
    """(o valor, o trecho como está no texto, a página) do prazo de inscrição, ou None na dúvida. As páginas chegam como (número, texto)."""
    paginas = list(paginas)
    texto, comecos = "", []
    for _, t in paginas:
        comecos.append(len(texto))
        texto += t + "\n"
    p = escolher(prazos(texto))
    if p is None:
        return None
    k = bisect_right(comecos, p.ate - 1) - 1                                # a página da data; o trecho não passa dela
    numero, pagina = paginas[k]
    a, b = max(0, p.ini - 40 - comecos[k]), min(len(pagina), p.ate + 60 - comecos[k])
    fim = _escrita(p.fim)
    return (f"{_escrita(p.inicio)} a {fim}" if p.inicio else f"até {fim}"), pagina[a:b].strip()[:500], numero
