"""O prazo de inscrição vigente na página lida: a pergunta do exige_prazo, igual para todos os motores (02/01/2027).

A leitura de antes procurava «inscrição», «prazo» ou «até» e pegava qualquer data dos 160 caracteres seguintes, na mesma linha. A página que
põe «Prazo de inscrição» numa linha e a data na de baixo saía «sem prazo», e a data do resultado ou do recurso passava por inscrição.

Agora cada data responde por duas perguntas: o que a anuncia (o rótulo na linha de cima ou a frase dela) e de que etapa a frase é. A etapa é a
primeira que a frase cita («resultado das inscrições» é resultado; «inscrições para o evento» é inscrição), e a data de publicação, de resultado,
de recurso, de evento, de vigência, de execução, do relatório ou do fim do projeto nunca vale. Na dúvida, não há prazo: a data errada põe no Farol
um edital fechado. O OBJETO do edital não é etapa: «chamamento para celebração de termo de fomento: prazo até…» é o prazo do chamamento.

A rede de segurança: a pergunta do exige_prazo tem três respostas. O prazo lido (prazo_vigente); o PRAZO DUVIDOSO (prazo_duvidoso), quando este leitor
não acha nada, mas a leitura larga de antes acha uma data vigente cuja frase não é claramente de outra etapa; e nenhum. A página duvidosa não é
recusada: o edital perdido é pior do que o edital a conferir.

Só lê texto; não grava nada.
"""
from __future__ import annotations

import re
import unicodedata
from bisect import bisect_left, bisect_right
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cached_property
from itertools import accumulate

# os meses nas seis línguas em que as fontes escrevem (português, inglês, espanhol, francês, alemão e italiano), já sem acento
_POR_MES = (
    "janeiro january enero janvier januar janner gennaio", "fevereiro february febrero fevrier februar febbraio", "marco march marzo mars marz maerz",
    "abril april avril aprile", "maio may mayo mai maggio", "junho june junio juin juni giugno", "julho july julio juillet juli luglio",
    "agosto august aout", "setembro september septiembre setiembre septembre settembre", "outubro october octubre octobre oktober ottobre",
    "novembro november noviembre novembre", "dezembro december diciembre decembre dezember dicembre")
_CURTOS = ("jan janv ene gen", "fev feb fevr", "mar", "abr apr avr", "mai may mag", "jun giu", "jul juil lug", "ago aug", "set sep sept", "out oct okt ott",
           "nov", "dez dec dic")
MESES = {nome: n for lista in (_POR_MES, _CURTOS) for n, nomes in enumerate(lista, 1) for nome in nomes.split()}
_alternativas = lambda nomes: "|".join(sorted(nomes, key=len, reverse=True))  # noqa: E731
_MES = _alternativas({x for nomes in _POR_MES for x in nomes.split()})
_QUALQUER_MES = _alternativas(MESES)                                            # o mês abreviado só vale com o ano («31 mar» pode ser outra coisa)
_ORD = r"(?:o|a|st|nd|rd|th|er)?\.?"
DATA = re.compile(
    r"(?<![\d/])(?<!\d\.)(?:"                                                         # «inscrição.....31/01/2027»: o pontilhado não esconde a data
    r"(?P<a4>20\d\d)(?P<s4>[-/.])(?P<m4>\d{1,2})(?P=s4)(?P<d4>\d{1,2})(?![\d/-])|"                                      # 2027-01-31
    r"(?P<d1>\d{1,2})(?P<s1>[/.])(?P<m1>\d{1,2})(?P=s1)(?P<a1>20\d\d|\d\d)\b(?![/.]\d)|"                               # 31/01/2027, 31.01.2027, 31/01/27
    r"(?P<d5>\d{1,2})-(?P<m5>\d{1,2})-(?P<a5>20\d\d)\b(?![-/]\d)|"                                                     # 31-01-2027
    # 31 de janeiro de 2027, 31 Jan. 2027, 31-Jan-2027
    rf"(?P<d2>\d{{1,2}}){_ORD}[ /-]?(?:de |of |di )?(?P<m2>{_QUALQUER_MES})\b\.?(?:,? ?|/|-)(?:de |del |of )?(?P<a2>20\d\d)\b|"
    rf"(?P<d3>\d{{1,2}}){_ORD} (?:de |of |di )?(?P<m3>{_MES})\b)"                                          # 31 de janeiro (o ano vem da publicação)
    rf"|\b(?P<m6>{_QUALQUER_MES})\b\.? (?P<d6>\d{{1,2}})(?:st|nd|rd|th)?(?:,? )(?P<a6>20\d\d)\b")                        # January 31, 2027; Jan. 31, 2027

# o que anuncia um prazo: a inscrição e a entrega da proposta…
# a entrega do que a entidade manda para concorrer (os envelopes, a documentação, a proposta, o formulário)
_ENTREGA = (r"(?:entreg|receb|envi|encaminh|protocol|apresent)\w* (?:(?:d?[ao]s?|de|su[ao]s?|seus?|toda|inicial|novos?|novas?) ){0,3}"
            r"(?:envelopes?|documentac\w+|documentos|formularios?|propostas?|projetos?|planos? de trabalho)\b(?! (?:de|para) habilitac)|"
            r"\b(?:documentos|propostas?|projetos?|pedidos|solicitacoes) (?:\w+ ){0,5}(?:receb|envi|entreg|encaminh|protocol|cadastr)(?:ad|id|u)[ao]s?\b")
# a proposta que vai «para análise» está sendo entregue: a análise, aí, não é etapa
_VAI_PARA_ANALISE = re.compile(r"\b((?:enviad|encaminhad|recebid|submetid|cadastrad|protocolad)[ao]s?|envi[ea]\w*|encaminh[ea]\w*|submet[ae]\w*)\b"
                               r"([^.;:\d]{0,60}?) para (?:a )?(?:analise|avaliacao)\b")
_INSCRICAO = (rf"{_ENTREGA}|inscric\w+|inscrev\w+|inscripc\w+|submiss\w+|submit\w*|submet\w+(?! a[os]? )|soumi\w+|candidatur\w+|candidat(?:ar|e|er)\b|"
              r"postulac\w+|bewerb\w+|einreich\w+|"
              r"antragst\w+|"
              r"appl(?:y|ication|ications|ying)\b|credenciamento|propostas?\b|propuestas?\b|proposals?\b|solicitud\w*|depots?\b|domand[ae]\b|"
              r"presentazione|registration\w*|(?:ser|sejam) inscrit[ao]s?|envio d\w+ (?:propost|projet)\w+")
# … e as palavras de fim de prazo, que sozinhas não dizem a etapa
_FIM = (r"prazo\w*|data (?:final|limite)|ultimo dia|\b(?:termin|finaliz|acab)(?:a|am|ara|arao|ando)\b|\bate\b|encerr\w+|limite|periodo|prorrog\w+|deadline|"
        r"closing (?:date|on)|\bcloses\b|\bclosed? on\b|\bdue (?:date|by|on|in)\b|\b(?:is|are) due\b|open until|\buntil\b|"
        r"\bplazo|\bhasta\b|\bcierr\w+|\bfecham? em\b|date limite|\bcloture|\bjusqu|\bavant le\b|\b\w{0,30}frist\b|\b\w{0,30}schluss\b|\bbis (?:zum|"
        r"spatestens|einschliesslich|\d)|"
        r"\bscaden\w+|\bentro (?:il|e non oltre|le)|\bfino al|\btermine\b")
_DIZ_O_FIM = re.compile(_FIM)
ANUNCIA = re.compile(rf"\b(?:{_INSCRICAO})|{_FIM}")
_E_INSCRICAO = re.compile(rf"\b(?:{_INSCRICAO})")
# «as propostas selecionadas irão à entrevista em 14/05»: a proposta, sozinha, não faz da data da outra etapa um prazo de inscrição
_SO_PROPOSTA = re.compile(rf"{_ENTREGA}|propost|propuest|proposal|domand|presentaz|depot|solicitud")
# o fim do projeto apoiado, que não é o da inscrição: «término dos projetos», «os projetos devem ser concluídos até»
_OBRA = r"(?:projetos?|atividades?|acoes|parcerias?|obras?|iniciativas?|aulas?|cursos?)"
_FIM_DO_PROJETO = (
    rf"(?:termino|encerramento|conclusao|finalizacao|fim) d[aeo]s? (?:{_OBRA}|execuc\w+|servicos?|contratos?|convenios?|termos?)\b|"
    rf"(?:(?<=^)|(?<=^ )|(?<=[,:(] )|(?<= e )|(?<= que ))(?:(?:os?|as?|todos os|todas as|cada) )?{_OBRA}"
    r"(?: (?!inscri|envi|receb|propost|submet|apresent|entreg|prazo|cadastr)\w+){0,4} (?:termin|encerr|conclu|finaliz|acab|realizad)\w*(?!(?: as)? inscric)")
_E_DO_PROJETO = re.compile(_FIM_DO_PROJETO)
# «inscrições de projetos, atividades e ações terminam em»: quem termina é a inscrição
_LISTA_DA_INSCRICAO = re.compile(r"\binscric\w+ (?:abertas )?(?:de|para|d[ao]s) (?!.*\b(?:acab|encerr|dev|ser|ja)\w*)[^.;:\d]{0,80}$")
# o evento que acaba, e a proposta que é aberta ou julgada, não são o fim da inscrição
_EVENTO = (r"(?:eventos?|festiva(?:l|is)|feiras?|exposic(?:ao|oes)|mostras?|shows?|congressos?|seminarios?|encontros?|oficinas?|cursos?|aulas?|cerimonias?|"
           r"campanhas?|mandatos?)")
_EVENTO_ACABA = (rf"{_EVENTO}\b(?: (?!inscri|prazo|ate\b)\w+){{0,4}} (?:(?:termin|acab|finaliz|comec|acontec|ocorr)\w*|vai (?=ate |de )|fica em cartaz)|"
                 r"(?:propostas|candidaturas|projetos)(?: (?!envi|receb|submet)\w+){0,2} (?:sera|serao|foram) (?:\w+ )?"
                 r"(?:abert|julgad|apreciad|conhecid|aprovad|lid)[ao]s\b(?! (?:ate|para)\b)|"
                 r"(?:proposals|applications)(?: \w+)? (?:will be|are) (?:opened|judged|evaluated)")
_ACABA = re.compile(_EVENTO_ACABA)
_DONO_DO_EVENTO = re.compile(r"\b(?:prazo|periodo|inscric\w+|chamada|edital|selecao)(?: \w+)? (?:d[aeo]s?|para) (?:[oa]s? )?$")
# o que se faz com a proposta já entregue, e o que só o escolhido entrega. A seleção também é o tema do edital: só é etapa quando rotula a data
_ESCOLHA = r"selecao(?: \w+)? d[ao]s (?:propostas|candidaturas|projetos)\b"
_JA_ENTREGUE = (
    rf"{_ESCOLHA}|(?:triagem|habilitacao|ajustes?|leitura|defesa|arguicao|correcao|validacao)(?: \w+)? (?:d[ao]s|n[ao]s) "
    r"(?:propostas|candidaturas|projetos|inscricoes)\b|"
    r"(?:pel[ao]s?|d[ao]s?) (?:oscs?|ongs?|entidades?|organizac\w+|associac\w+|instituic\w+|proponentes?|projetos?|propostas?) (?:\w+ )?"
    r"(?:vencedor|selecionad|habilitad|classificad|aprovad|contemplad|convocad)\w*|"
    r"planos? de trabalho e (?:(?:d?[ao]s?|de) )?document\w+ (?:de|para) habilitac\w+|"
    r"convocac\w+ e (?:a )?(?:entreg|apresent|envi)\w+ d[aeo]s? (?:plano|docum)\w+|"
    r"apresentac\w+ d[aeo]s? (?:projetos?|propostas?|trabalhos?)(?: \w+)? (?:a[os]?|n[ao]) (?:publico|comunidade|camara|banca|juri)\b|"
    r"credenciamento (?:d[aeo]s? (?:participantes|imprensa|publico|jornalistas|convidados|visitantes)\b|(?:para|n[ao]|d[ao]) (?:[ao] )?"
    rf"{_EVENTO}\b)|"
    r"applications? (?:results?|reviews?|decisions?|evaluations?)\b|decisions? on (?:\w+ )?applications?\b|reports? (?:is |are )?due\b")
# as outras etapas: a data delas nunca é o prazo de inscrição. «Recursos», no plural, é quase sempre o dinheiro
OUTRA = re.compile(
    rf"\b(?:{_FIM_DO_PROJETO}|{_EVENTO_ACABA}|{_JA_ENTREGUE}|"
    r"relatorios? (?:fina\w+|parcia\w+|anua\w+|tecnic\w+|d[aeo]s? (?:\w+ )?(?:execuc|prestac|atividade|cumpriment|conclus|resultad|monitor)\w*)|"
    r"(?:entreg|envi|apresent)\w* (?:d?[ao]s? |de |su?[ao]s? )?relatorios?|(?:final|progress|interim|grant) reports?\b|"
    r"submit (?:\w+ ){0,3}reports?\b|rapport final|informe final|"
    r"abschlussbericht|(?:vencedor[ae]?s?|contemplad[ao]s?|aprovad[ao]s?) (?:dev|ter[ao]|tem|pod|precis)\w*|"
    r"recursos (?:\w+ )?(?:dev|pod|ser)\w+ (?:ser )?(?:apresent|interpost|protocol|envi)\w+|resultad\w+|divulga\w+|publica(?:d[ao]s?|cao|coes|r)\b|publicou|"
    r"postad\w+|atualizad\w+|homologa\w+|recurso\b|recursa(?:l|is)\b|(?:interposic\w+|fase|p[rl]azos?|"
    r"periodo|apresentacao|julgamento|analise|resposta\w*) (?:d[eo]s?|para|aos) recursos|impugna\w+|contrarraz\w+|esclareciment\w+|julgament\w+|"
    r"reconsiderac\w+|questionament\w+|avaliac\w+|analise\b|checagem|verificac\w+|classificac\w+|classificad\w+|"
    r"abertura d[aeo]s? (?:propostas|envelopes)|sess(?:ao|oes)|(?:escolhid|selecionad|realizad|comunicad)[ao]s?|eventos?|seminarios?|congressos?|"
    r"webinar\w*|palestras?|oficinas?|reuniao|audiencias?|entrevistas?|cerimonia\w*|premiacao|solenidade|sorteio|"
    r"vigencia\w*|vigora\w*|execuc\w+(?! cultural)|executad\w+|prestacao de contas|assinatura\w*|celebrac\w+|pagamento\w*|desembolso\w*|repasse\w*|"
    r"convocac\w+|"
    r"results?\b|announce\w*|review\w*|confirm(?:ed|ation)\b|confirmacao d[aeo]s? (?:selec|result|aprov)\w+|"
    r"notifi\w+|published|publication|posted|updated|events?\b|conference|workshops?|appeals?\b|"
    r"interviews?|winners?\b|ceremony|"
    r"awarded|awards? (?:will|are|date|notif)\w*|project (?:start|end|period|duration)|"
    r"publie\w*|mise a jour|annonce\w*|evenement\w*|colloque|recours|laureats?|entretiens?|"
    r"ergebnis\w*|veroffentlich\w*|veranstaltung\w*|beschwerde\w*|widerspruch\w*|preisverleihung|bekanntgabe|aktualisiert|"
    r"risultat\w*|pubblicat\w*|pubblicazione|aggiornat\w*|ricors[oi]\b|graduatori\w*|"
    r"publicad\w+|publicacion|actualizad\w+|ganador\w+|ceremonia)")

# o que também é objeto de edital («para execução de serviço», «edital de premiação», «quem quer dar oficinas»): só é etapa quando rotula a data
_SO_TERMINA = re.compile(r"(?:termin|finaliz|acab)(?:a|am|ara|arao|ando)")            # «a feira acaba em»: o verbo sozinho não diz que é a inscrição
_DONO_DO_FIM = re.compile(r"\b(?:prazo|chamad|edita|chamament|selec|convocatori|periodo|ciclo|rodada|adesao)\w*")
_TEMA = re.compile(rf"{_ESCOLHA}|" r"eventos?|events?|seminarios?|congressos?|conference|workshops?|webinar\w*|palestras?|oficinas?|premiacao|"
                   r"execuc\w+|celebrac\w+|assinatura\w*|repasse\w*|convocac\w+")
_ROTULA = re.compile(r"\b(?:prazos?|periodo|tempo|datas?|inicio|termino|fase|etapa|conclusao|cronograma|previs\w+)(?: (?:previst|estimad|maxim|final)\w*)? "
                     r"(?:d[aeo]s?|para) (?:a |o )?$")
_DO_EDITAL = re.compile(r"\b(?:edital|editais|chamamentos?|chamadas?|selecao|concurso|objeto|interessad[ao]s?)\b.{0,90}$")
_PARA = re.compile(r"\b(?:para|visando|em assumir|objetivando) (?:a |o |as |os )?$")
_OBJETO = re.compile(r" de (?:termos?|acordos?|parcerias?|convenios?|servic\w+|projetos?|acoes|atividades|recursos)\b")
# «Serão selecionados 20 projetos. Prazo: …»: a etapa citada de passagem na frase anterior não toma a data da frase que tem a sua própria palavra de
# fim. Toma quando a frase anterior é só o nome da etapa («Recurso», «Avaliação técnica»), quando fala do recurso, da impugnação ou do resultado
# que já saiu, e quando manda o escolhido fazer alguma coisa («os vencedores devem enviar os documentos»)
_SO_ATE = re.compile(r"\W*(?:(?:e|o|a|as|os|no|de|periodo|dia)\W+)*ate\b(?:\W+(?:o|as|dia))*\W*|.*\bperiodo\b(?! (?:de|para) (?:envi|receb|particip)).*")
_NOME_DE_ETAPA = re.compile(r"\W*(?:[oa]s? )?(?:(?:(?:entrega|envio|apresentacao) d[aeo]s? )?(?:relatorio|prestacao de conta)|"
                            r"resultado\b|divulgac|publicac|homologac|julgament|avaliac|analise|verificac|checagem|classificac|"
                            r"abertura|sessao|vigencia|execuc|assinatura|celebrac|pagamento|desembolso|repasse|convocac|premiac|termino|encerramento|"
                            r"conclusao|finalizac|fim|entrevista|reuniao|audiencia|cerimonia|solenidade|sorteio|esclareciment|confirmac)\w*(?: [a-z]+){0,5}\W*")
_TEM_VERBO = re.compile(r"\b(?:sao|eh|sera|serao|pode|podem|deve|devem|recebe|recebem|tem|terao|apoia\w*|fica|ficam|pelo|pela|com|cabe|compete|ocorre|acontece|"
                        r"comeca|inicia|dura|segue|considera|vai|e (?:obrigatori|feit|gratuit)[ao])\b")
_TOMA_A_DATA = re.compile(
    r"\brecurso\b(?! (?:financeir|public|d[ao] |de ))|\brecursos (?:contra|dev|pod|ser)|(?:interpo|apresent)\w+ (?:d[eo]s? |os )?recursos\b|\bimpugna|"
    r"\bcontrarraz|\breconsiderac|\b(?:pedidos?|solicitac\w+) de esclareciment|\besclareciment\w+ (?:dev|pod)|\bappeals?\b|"
    r"\bresultado (?:preliminar|parcial|provisorio|foi|ja|esta)\b|\b(?:saiu|publicou|divulgou|publicado|divulgado) o resultado|"
    r"\b(?:selecionad|aprovad|contemplad|classificad|habilitad|premiad|escolhid)[ao]s\b.{0,30}\b(?:dev|precisa|ter[ao] (?:de|que)\b|tem (?:de|que)\b).{0,60}"
    r"(?:envi|entreg|apresent|assin|comprov|prest|execut|compar|conclu|confirm)|"
    r"\bvencedor[ae]s\b.{0,30}\b(?:dev|precisa|ter[ao] (?:de|que)\b|tem (?:de|que)\b)|"
    r"\b(?:winners|selected \w+|finalists) (?:must|should|will (?:submit|send|sign))")
# depois da data: «as entidades têm até 31/01/2027 para apresentar recurso»
_PARA_OUTRA = re.compile(r"[\s,]*(?:as \d\S* )?para (?:\w+ ){0,3}?(?:recorrer|recursos?\b(?! financeir)|"
                         r"impugn|contrarraz|assina|prestar contas|comprovar|conclu|executar)")
# depois da data: «têm até 31/01/2027 para participar»
_PARA_CONCORRER = re.compile(r"[\s,]*(?:as \d\S* )?para (?:participa|(?:se )?(?:inscrev|inscric|candidat)|concorrer|"
                             r"(?:a |o )?(?:submet|(?:envi|apresent|entreg)\w* "
                             r"(?:d?[ao]s? |de |su[ao]s? |seus? ){0,2}(?:propost|projet|inscric|candidat)))")

# onde uma frase acaba e a etapa pode mudar: o ponto, o ponto e vírgula e a inscrição que começa depois de vírgula, «e», hífen ou dois-pontos
_QUEBRA = re.compile(
    r"[;|•]|[.!?](?=\s|$)(?<!\b\w\.)|"
    r"(?<!\bdas)(?<!\bde)\s(?=as inscricoes (?:ser|fic|est|pod|dev|sao|vao|segu|termin|encerr|foram)|inscricoes(?: abertas|(?: de projetos)?:)|"
    r"as propostas (?:dev|pod)\w+ ser (?:envi|encaminh|submet|apresent|entreg|protocol)|recebe\w* (?:as |novas )?inscricoes)|"
    r"(?<!\bd[aeo])(?<!\bao)(?<!\bcontra)(?<!\bcontra o)\s(?=(?:prazo|periodo) (?:d[ae]s?|para) inscric)|"
    r"(?:,|:|\s[-–—]|\be\b|\band\b|\bet\b|\bund\b|\by\b)(?=\s*(?:com |cujo |cujas? |o |a |as |os |the |le |les |die |novo |prazo |periodo |final |para |das? |"
    r"de |do |abertura ){0,6}(?:inscric|inscrip|candidatur|applicat|bewerbung|submiss|prorrog))")
# entre duas datas do mesmo período: «de 10/12/2026 a 31/01/2027», «das 8h de … às 17h do dia …», «from … to …», «vom … bis zum …»
_HORA = r"(?:as |das |at )?\d{1,2}(?:(?:h|hs| ?horas|:)\d{0,2}(?:h|min|hs)?| ?am\b| ?pm\b| uhr\b)"
_SEMANA = r"(?:segunda|terca|quarta|quinta|sexta)(?:[- ]feira)?|sabado|domingo|\((?:seg|ter|qua|qui|sex|sab|dom)\)|(?:mon|tues|wednes|thurs|fri|satur|sun)day"
# o que se escreve ao lado da data, sem mudar de assunto: a hora, o horário de atendimento, o dia da semana, «(horário de Brasília)»
_AO_LADO = rf"(?:[\s,()]*(?:(?:de |das )?\d{{1,2}}h? as {_HORA}|{_HORA}|{_SEMANA}|(?:no )?horario (?:oficial )?d[eo] (?:brasilia|df)))"
_LIGA = re.compile(rf"{_AO_LADO}{{0,3}}[\s,()]*(?:(?:e |and |y |et |und )?(?:a|ao|ate|to|until|till|through|hasta|al|au|jusqu'au|bis|"
                   rf"fino al|-|–|—|(?:ate )?(?=as \d))|(?:e )?(?:se )?(?:termin|finaliz|encerr|acab|fech)(?:a|am|ara|arao|ando)(?:-se)?(?: ate)?|"
                   rf"(?:e )?de \d{{1,2}}o? (?:a|ate)|(?:e|com) (?:termino|encerramento|fim)|-? ?(?:data )?final|"
                   rf"e das {_HORA} as {_HORA} e|e|and|y|et|und|)[\s:]*(?:(?:o|do|dia|el|il|le|as|de|em|no|zum|the|\(?(?:{_SEMANA})\)?,?|"
                   rf"{_HORA}(?: \(horario de brasilia\))?),?\s+){{0,5}}")
# «a partir da data de publicação no Diário Oficial» diz desde quando vale, e «o edital tem vigência até» é o próprio prazo: não são outra etapa
_NAO_E_ETAPA = re.compile(r"\b(?:d[aeo] |n[ao] )?data d[aeo] (?:sua |seu )?(?:publicacao|divulgacao)\b|"
                          r"\b(?:apos|desde|a partir d[aeo])(?: a| o)? (?:sua |seu )?(?:publicacao|divulgacao)\b|"
                          r"\bpassa(?:ndo|ra)? a vigorar\b|\bvigencia (?=d[aeo]s? inscric)|"
                          r"\bcomunicado (?=no |que |\d)|\brealizad[ao]s? (?=em parceria|pel[ao]s? |por |com (?:o )?apoio)|"
                          r"\brecurso (?=financeir|public|total|de (?:ate )?r\$|d[ao] (?:fundo|lei|emenda))|"                 # o dinheiro, no singular
                          r"\b(?:edital|chamamento|chamada)(?: public[oa])? (?:tera |tem |com )(?:prazo de )?(?:vigencia|validade)\b")
# «a Secretaria publicou o edital», «edital publicado no Diário»: conta que o edital saiu. «Publicado em 02/01» e «será publicado até» continuam etapa
_EDITAL_SAIU = re.compile(r"\b(?:publicou|publica|publicaram|divulgou|divulga|divulgaram|(?:foi |foram )?(?:publicad|divulgad)[ao]s?) (?:hoje )?"
                          r"(?=(?:o |a |os |as |um |uma |seu |novo |nova )?(?:edital|editais|chamamento|chamada|abertura|prazo|prorrogacao|inscricoes)\b)|"
                          r"\b(?:edital|editais|extratos?|chamamento|chamada|aviso)(?: d[eo] \w+)?(?: public[ao])?(?: (?:foi|ja|esta|foram))* "
                          r"(?:publicad|divulgad)[ao]s?\b(?! (?:ate|em|dia|no dia)\b)")

# o rótulo na linha de cima. A linha é só o rótulo («Prazo de inscrição», «Application deadline»), ou a frase que ficou aberta («… vão até», «… em:»)
_PALAVRAS_DO_ROTULO = re.compile(r"[^\W\d]+(?:['’][^\W\d]+)?")
_MIUDAS = frozenset("""de da do das dos e o a os as para por no na em ao aos final finais data datas dia ultimo nova novo the of for on to by and date dates
    last final full grant call le la les des du l d et pour der die das fur zur zum und am di il per del delle dei della y el los las fecha envio entrega
    online geral fim edital chamamento publico projeto projetos proposta propostas candidatos candidatas
    projects project projets projekte progetti proyectos recebimento termino""".split())
_ABERTA = re.compile(r"(?:\b(?:ate|ate o|dia|de|a|em|no dia|on|by|is|until|le|au|jusqu'au|am|bis|bis zum|il|al|entro il|el|hasta|hasta el)|:|[–—-])$")
_COMECO = re.compile(r"\b(?:inicio|abertura|a partir|desde|abrem|opens?|opening|start\w*|ouverture|beginn|apertura|inizio)\b")
_OUTRO_ASSUNTO = re.compile(rf"{OUTRA.pattern}|{_COMECO.pattern}|\b{_EVENTO}\b")
_ANTES_DA_DATA = re.compile(
    r"^[\s:,()–—-]*(?:(?:ate|de|do|dia|o|as|das|ao|entre|until|by|from|the|no later than|bis|zum|vom|am|a|e|entro|il|dal|le|au|du|jusqu'au|hasta|el|del|"
    r"segunda|terca|quarta|quinta|sexta|sabado|domingo|feira|monday|tuesday|wednesday|thursday|friday|saturday|sunday|lundi|mardi|mercredi|jeudi|vendredi|"
    r"samedi|dimanche|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|lunes|martes|"
    r"miercoles|jueves|viernes|\d{1,2}o?(?: de [a-z]+)?|\d{1,2}(?:h|:)\d{0,2}(?:min|h)?)[\s:,()-]+){0,6}$")
_DA_MESMA_FRASE = re.compile(r"\s*(?:que|podendo|devendo|sendo|a ser\w*(?! realizados?\b)|serao|realizadas?)\b")  # «as inscrições, que serão realizadas até…»
_DATA_ANTES = re.compile(r"\s*:\s*([^\d;|]{4,90})")                              # o rótulo escrito depois da data
# quem é realizado: outro sujeito depois da inscrição («…, e a feira será realizada até») ou a própria inscrição («…, e devem ser realizadas até»)
_OUTRO_SUJEITO = re.compile(r"(?:^|[,(]|\be\b|\bcuj[ao]s?\b|\bquando\b)\s*"
                            r"(?:(?:os?|as?|uma?|ess[ae]s?|est[ae]s?)\s+(?!todos|todas|partir|propria))|\bcom (?:\w+ ){1,2}$")
# a célula da etapa que ainda não tem dia: «a definir», «Fevereiro de 2027», «a partir de março», «até 30 dias após o resultado»
_A_DEFINIR = re.compile(rf"(?:a (?:definir|confirmar|divulgar)|em breve|[-–—]+|(?:(?:previs\w+|em|ate|mes de|inicio de|final de|a partir de)[: ]+)*"
                        rf"(?:{_MES})(?:(?: de |/| )(?:20)?\d\d)?|(?:em )?(?:ate )?\d+ (?:\([a-z ]+\) )?dias\b.{{0,60}}|"
                        rf"(?:a partir d|apos |conforme ).{{0,60}})$")
_CURTA = 200                                                                    # a linha já juntada tem fim: mil datas seguidas não viram uma linha só
_QUEBRA_CLARA = re.compile(r"[;|•]|[.!?](?=\s|$)(?<!\b\w\.)")
_PONTILHADO = re.compile(r"\.{4,}|…{2,}|(?:\.{2,}|…)\s*(?=\d)|(?<=\dh)\.(?=\d)")                          # «inscrição.....31/01/2027», «às 18h.31/01/2027»
_NOTA_COLADA = re.compile(r"(?<!\d)(\d{1,2}/\d{1,2}/20\d\d)\d(?=\s|$)")           # «03/07/20261»: o número da nota de rodapé colado à data
_O_VALOR = re.compile(r"[\s,;]*(?:e )?(?:r\$|us\$|€) ?[\d.,]+(?: [a-z]+){0,5} (?:de|ate|a partir de|entre)\s*")
_NOME_E_DATA = re.compile(r"\s*[^.;:|\d]{2,40}:\s*")
_SEM_ANO = re.compile(rf"(?:\bate (?:(?:as )?\d{{1,2}}h\d{{0,2}}(?:min)? (?:de |do ))?(?:o )?(?:dia )?|\b\d{{1,2}}(?: de [a-z]+|/\d{{1,2}})? a )"
                      rf"(?P<dia>\d{{1,2}})(?:/(?P<mes>\d{{1,2}})|o? de (?P<nome>{_MES}))\b(?![/.-]?\d|(?:,|/| de)? ?(?:de )?20\d\d)")
_SO_ABRE = re.compile(r"\b(?:re)?opens?(?: again)?(?: on| in)? $")                   # «applications open January 31»: a data em que a inscrição começa
# a vizinha que diz o ano da inscrição: a do resultado e a da publicação, ou a data solta da notícia («São Paulo, 16 de julho de 2026»), que frase
# nenhuma rege. A da vigência, da execução e do evento não diz
_DIZ_O_ANO = re.compile(r"resultad|homolog|divulg|public|atualiz|postad|posted|updated|results?\b|announce|\bpost\b")
_DA_PUBLICACAO = re.compile(r"\bpost\b|public|atualiz|postad|posted|updated")
_NAO_DIZ_O_ANO = re.compile(rf"\b(?:vigencia|vigora|execuc|executad|realizad|relatorio|prestacao|{_EVENTO}\b)")
_REGIDA = re.compile(r"\b(?:em|ate|dia|de|d[ao]|n[ao]|a|as|ao|e|entre|desde|on|by|until|from|to|in|sera|inicio|fim)\W*$|[:(]\s*$")
_SOLTA = re.compile(r"\W*(?:data\W*)?")
_JANELA = 160                                                                   # até onde a data ainda é do que a anunciou


def sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))


def _comeca_por_data(linha: str) -> bool:
    m = DATA.search(linha)
    return bool(m and _ANTES_DA_DATA.match(linha[:m.start()]))


def _e_rotulo(linha: str) -> bool:
    """A linha é só o nome de uma etapa ou de um prazo, sem frase em volta: «Inscrições abertas para o edital X» é título de notícia."""
    if len(linha) > 70 or not (ANUNCIA.search(linha) or OUTRA.search(linha)) or re.search(r"\d", linha):
        return False
    resto = OUTRA.sub(" ", ANUNCIA.sub(" ", linha))
    return all(p in _MIUDAS for p in _PALAVRAS_DO_ROTULO.findall(resto))


def _juntar(s: str) -> list[str]:
    """As linhas do texto, com a data de baixo posta ao lado do rótulo (ou da frase aberta) de cima."""
    linhas = [x for x in (re.sub(r"[ \t\xa0]+", " ", x).strip() for x in s.splitlines()) if x]
    # a data partida pela marcação da página: «31 de / janeiro de 2027», «31 de janeiro / de 2027», «… de 2026 / a 31/01/2027»
    i = 0
    while i + 1 < len(linhas):
        a, b = linhas[i], linhas[i + 1]
        fim = a[-40:]
        if len(a) < _CURTA and (
                re.search(r"\b\d{1,2}o?(?: de)?$", fim) and re.match(rf"(?:de )?(?:{_MES})\b", b) or
                re.search(r"\b20\d\d$", fim) and re.match(r"(?:a|ate|e|to|until|bis|al|au|hasta) ", b) and _comeca_por_data(b) or
                re.search(rf"\b\d{{1,2}}o? (?:de )?(?:{_MES})(?: de)?,?$", fim) and re.match(r"(?:de )?20\d\d\b", b)):
            linhas[i:i + 2] = [f"{a} {b}"]
        else:
            i += 1
    saida, n = [], 0
    while n < len(linhas):
        linha = linhas[n]
        k = n + 1
        if k < len(linhas) and linhas[k] in (":", "-", "–", "—"):                # «Prazo» / «:» / «31/01/2027»
            k += 1
        if k < len(linhas) and not DATA.search(linha) and _comeca_por_data(linhas[k]):
            rotulo, aberta = _e_rotulo(linha), bool(_ABERTA.search(linha))
            if rotulo or aberta:
                de_outra = ""
                if rotulo and not OUTRA.search(linha) and not _E_INSCRICAO.search(linha) and n and _e_rotulo(linhas[n - 1]) and OUTRA.search(linhas[n - 1]):
                    de_outra = linhas[n - 1] + " "                              # «Recurso» / «Prazo» / data: o prazo é do recurso
                if aberta or OUTRA.search(linha) or not (_data_antes(linhas, n) or _COMECO.search(linha)):
                    saida.append(f"{de_outra}{linha.rstrip(':')}: {linhas[k]}")
                    n = k + 1
                    continue
        elif DATA.search(linha) and n and _comeca_por_data(linha) and _e_rotulo(linhas[n - 1]) and OUTRA.search(linhas[n - 1]):
            linha = f"{linhas[n - 1]}: {linha}"
        saida.append(linha)
        n += 1
    return saida


def _data_antes(linhas: list[str], n: int) -> bool:
    """O cronograma com a data ANTES da etapa («31/01/2027» / «Inscrições» / «10/02/2027» / «Resultado»): a data de baixo é da etapa seguinte.
    Quem diz é a tabela inteira: a que começa por data ou acaba numa etapa sem data tem a data antes. No empate também: sem certeza, não há prazo."""
    de_etapa = lambda i: 0 <= i < len(linhas) and _e_rotulo(linhas[i]) and bool(_E_INSCRICAO.search(linhas[i]) or OUTRA.search(linhas[i]))  # noqa: E731
    if not de_etapa(n):                                                         # «Período» no alto da coluna: a data é da etapa que vem depois dela
        return de_etapa(n + 2) and n + 3 < len(linhas) and _comeca_por_data(linhas[n + 3])
    de_data = lambda i: 0 <= i < len(linhas) and bool(_comeca_por_data(linhas[i]) or _A_DEFINIR.match(linhas[i]))  # noqa: E731
    if not de_data(n - 1):
        return False
    alto, baixo = n - 1, n + 1
    while alto > 0 and n - alto < 60 and (de_etapa if de_data(alto) else de_data)(alto - 1):
        alto -= 1
    while baixo + 1 < len(linhas) and baixo - n < 60 and (de_etapa if de_data(baixo) else de_data)(baixo + 1):
        baixo += 1
    return not (de_etapa(alto) and de_data(baixo))


def _data(m: re.Match[str], base: date | None) -> date | None:
    for n in "412536":
        if m[f"d{n}"]:
            break
    dia, mes, ano = int(m[f"d{n}"]), m[f"m{n}"], None if n == "3" else m[f"a{n}"]
    mes = int(mes) if mes.isdigit() else MESES[mes]
    try:
        if ano:
            return date(int(ano) + (2000 if len(ano) == 2 else 0), mes, dia)
        if base:
            d = date(base.year, mes, dia)
            return d if d >= base else date(base.year + 1, mes, dia)
    except ValueError:
        pass
    return None


def _outra(parte: str, depois: str = "", cima: str = "") -> re.Match[str] | None:
    """A primeira outra etapa que a frase cita. Não é etapa: o que o edital tem por objeto e a inscrição que «é realizada». `depois`: a frase da
    data, quando `parte` é a anterior a ela. `cima`: o começo da mesma frase, quando `parte` é só o pedaço depois da vírgula."""
    for m in OUTRA.finditer(parte):
        antes, resto = parte[:m.start()], parte[m.end():] + " " + depois
        do_projeto = _E_DO_PROJETO.match(m[0])
        if _ACABA.match(m[0]) and _DONO_DO_EVENTO.search(antes):                 # «o prazo da feira acaba em»
            continue
        if do_projeto or re.match(r"selecionad|escolhid", m[0]) and re.search(r"\bser(?:ao|a) $", antes):
            # «… concluídos em 12 meses, e as propostas enviadas até», «serão selecionados 20 projetos, que devem ser inscritos até»: a mais perto
            if any(not _SO_PROPOSTA.match(x[0]) or re.match(_ENTREGA, x[0]) for x in _E_INSCRICAO.finditer(parte[m.end():])):
                continue
            if do_projeto and not re.match(r"\W*(?:os|as|todos|todas|cada) |termino|encerramento|conclusao|finalizacao|fim ", m[0]) and \
                    _LISTA_DA_INSCRICAO.search(cima + antes):
                continue
        if m[0].startswith("realizad"):
            antes = cima + antes
            dela = list(_E_INSCRICAO.finditer(antes))
            concorda = dela and (re.match(r"credenc|envi|receb", dela[-1][0]) or not re.search(r"dos?$", m[0]))      # «o evento, a ser realizado até»
            if concorda and not _OUTRO_SUJEITO.search(antes[dela[-1].end():]) or re.fullmatch(r"\W*(?:e )?(?:pod|dev)\w+ ser ", antes):
                continue
        elif _TEMA.fullmatch(m[0]) and not _ROTULA.search(antes):
            no_meio = [x for x in _E_INSCRICAO.finditer(resto) if not _SO_PROPOSTA.match(x[0]) or re.match(_ENTREGA, x[0])]
            if no_meio:
                continue
            do_edital = _DO_EDITAL.search(antes) or _PARA.search(antes) or _OBJETO.match(resto)
            if do_edital and re.search(r"\bprazo\b|\bdata limite\b|\bultimo dia\b|\binteressad|\bparticipar\b", resto):
                continue
            # «propostas para execução em 2027 podem ser cadastradas até…»; «propostas para execução até…» continua a ser a da execução
            if _PARA.search(antes) and _E_INSCRICAO.search(antes) and not _ANTES_DA_DATA.match(resto):
                continue
        return m
    return None


def _segue_a_lista(linha: str, ini: int, antes: list[tuple[int, int, bool | None]]) -> bool:
    """A segunda data da mesma lista de prazos («• 15/01 para…  • 31/01 para…», «R$ 90 até 15/01 e R$ 100 de 16/01 a…», «Cultura: … Saúde: …») responde
    como a primeira. Só quando o que está entre elas não cita outra etapa nem evento."""
    do_item = lambda onde: bool(re.search(r"•\s*$", linha[max(0, onde - 9):onde]))  # noqa: E731
    if do_item(ini):                                                            # «• 9 July for films completed in October. • 24 September for…»
        item = next((f for a, f, v in reversed(antes[-6:]) if v and do_item(a)), None)
        meio = linha[item:ini] if item else ""
        return bool(re.fullmatch(r"[^•]*•\s*", meio)) and len(meio) <= _JANELA and not _OUTRO_ASSUNTO.search(meio)
    if not antes or not antes[-1][2]:
        return False
    comeco, fim, _ = antes[-1]
    if len(antes) > 1 and _LIGA.fullmatch(linha[antes[-2][1]:comeco]):
        comeco = antes[-2][0]
    meio = linha[fim:ini]
    if len(meio) > _JANELA or _OUTRO_ASSUNTO.search(meio):
        return False
    nome = re.search(r":(\s*[^.;:|\d]{2,40}:\s*)$", linha[max(0, comeco - 60):comeco])
    return bool(_O_VALOR.fullmatch(meio) or _NOME_E_DATA.fullmatch(meio) and nome and not ANUNCIA.search(nome[1]))


def _da_inscricao(linha: str, ini: int, fim_da_data: int, antes: list[tuple[int, int, bool | None]]) -> bool | None:
    """A data que começa em `ini` é de um prazo de inscrição (True), de outra etapa (False), ou a frase não diz (None)? `antes`: as datas já
    vistas na linha (começo, fim, resposta)."""
    desde, da_data = 0, ini
    if depois := _DATA_ANTES.match(linha[fim_da_data:fim_da_data + 120]):                         # «25/01/2027: período de inscrições · 04/02/2027: resultado»
        inscricao, outra = _E_INSCRICAO.search(depois[1]), _outra(depois[1])
        if inscricao or outra:
            return bool(inscricao and not (outra and outra.start() < inscricao.start()))
    for a, fim, valeu in reversed(antes[-6:]):
        # na linha da tabela, «Inscrições | 10.01.2027 | 31.01.2027»: o começo e o fim em duas células
        celulas = linha[fim:ini].strip() == "|" and linha[max(0, a - 9):a].rstrip()[-1:] == "|" and \
            linha[fim_da_data:fim_da_data + 9].strip()[:1] in ("", "|")
        if not (celulas or _LIGA.fullmatch(linha[fim:ini])):
            desde = max(desde, fim)
            break
        if valeu is not None:                                                   # o outro lado do mesmo período
            return valeu
        # «de 02/12/2026 até 12/03/2027»: só o «até» do meio anuncia
        if ANUNCIA.search(linha[fim:ini]):
            return True
        ini = a
    partes = _QUEBRA.split(_NAO_E_ETAPA.sub(" ", _EDITAL_SAIU.sub(" edital ", linha[max(desde, ini - _JANELA - 40):ini])))
    for n, parte in enumerate(reversed(partes)):                                # a frase da data manda; a que não diz etapa nenhuma segue a anterior
        inscricao, outra = _E_INSCRICAO.search(parte), _outra(parte)
        if outra and not (inscricao and inscricao.start() < outra.start() and not _SO_PROPOSTA.match(inscricao[0])):
            return False
        aparte = parte.rsplit(",", 1)[-1] if "," in parte else ""                # «inscrições para expositores, evento a ser realizado de 02/12 a 03/01»
        if (outra := _outra(aparte, cima=parte[:len(parte) - len(aparte)])) and not _E_INSCRICAO.search(aparte) and not _DA_MESMA_FRASE.match(aparte):
            return False
        if inscricao:
            return True
        anuncios = [x[0] for x in ANUNCIA.finditer(parte)]
        if anuncios and all(map(_SO_TERMINA.fullmatch, anuncios)) and not _DONO_DO_FIM.search(parte):
            if re.search(r"\w", parte[:_SO_TERMINA.search(parte).start()]):      # «a festa termina em»; «Inscrições abertas. Termina em» segue a anterior
                return None
            continue
        if anuncios:                                                            # «… O resultado sai depois. Até 10/02/2027»: o «até» não diz de quem é
            anterior = partes[len(partes) - n - 2] if n + 2 <= len(partes) else ""
            if (fica := _PARA_CONCORRER.match(linha[fim_da_data:fim_da_data + 90])) and not OUTRA.search(linha[fim_da_data:fim_da_data + fica.end() + 30]):
                return True
            if _PARA_OUTRA.match(linha[fim_da_data:fim_da_data + 90]):
                return False
            outra = _outra(anterior, parte)
            if outra and not _SO_ATE.fullmatch(parte) and not (_TOMA_A_DATA.search(anterior) or _e_rotulo(anterior.strip()) or
                                                               _NOME_DE_ETAPA.fullmatch(anterior) and not _TEM_VERBO.search(anterior)):
                return True
            return not (outra and not any(x.start() < outra.start() or not _SO_PROPOSTA.match(x[0]) for x in _E_INSCRICAO.finditer(anterior)))
    return _segue_a_lista(linha, da_data, antes) or None


def _com_o_ano(linha: str, base: date | None) -> str:
    """«As inscrições vão até 31 de janeiro. O resultado sai até 20/03/2027»: a inscrição sem ano toma o da data do resultado ou da publicação que
    vem logo depois dela na linha. É a última ocorrência antes dessa data, com a folga da notícia datada («até 23 de novembro 03/11/2026»,
    «publicado em 08/10/2026»). O ano menor escrito antes («Edital 2026») deixa a data sem ano. Com a data da publicação conhecida, é
    ela que diz."""
    def por(m: re.Match[str]) -> str:
        dia, mes = int(m["dia"]), int(m["mes"]) if m["mes"] else MESES[m["nome"]]
        try:
            if base:
                if m["nome"]:                                                   # a leitura da data já põe o ano da publicação
                    return m[0]
                ano = base.year + (date(base.year, mes, dia) < base)
            else:
                # só a vizinha de perto: a linha com mil datas não é varrida a cada uma
                d = next((x for x in DATA.finditer(linha, m.end(), m.end() + _JANELA + 40) if x["d3"] is None), None)
                if d is None or d.start() - m.end() > _JANELA or not (vizinha := _data(d, None)):
                    return m[0]
                meio = linha[m.end():d.start()]
                if _REGIDA.search(meio) and not (_SOLTA.fullmatch(meio) or _DIZ_O_ANO.search(meio)) or _NAO_DIZ_O_ANO.search(meio):
                    return m[0]
                folga = 180 if _DA_PUBLICACAO.search(meio) else 60
                ano = next(a for a in (vizinha.year + 1, vizinha.year, vizinha.year - 1) if date(a, mes, dia) <= vizinha + timedelta(days=folga))
                antes = re.findall(r"(?<![\d/.-])20\d\d\b", DATA.sub(" ", linha[max(0, m.start() - _JANELA):m.start()]))
                if antes and int(antes[-1]) < ano:                              # «Doar de Coração 2027» pode ser lançado em 2026
                    return m[0]
            date(ano, mes, dia)
        except ValueError:
            return m[0]
        return f"{m[0]}/{ano}" if m["mes"] else f"{m[0]} de {ano}"
    return _SEM_ANO.sub(por, linha)


def _linhas(s: str, base: date | None, ano_da_vizinha: bool = True) -> list[str]:
    """As linhas do texto sem acento, prontas para a leitura das datas."""
    limpas = (_VAI_PARA_ANALISE.sub(r"\1\2", _NOTA_COLADA.sub(r"\1", _PONTILHADO.sub(" ", x))) for x in _juntar(s))
    return [_com_o_ano(x, base) if base or ano_da_vizinha else x for x in limpas]


def _datas_de_inscricao(linhas: list[str], hoje: date, base: date | None) -> Iterator[tuple[int, int, date]]:
    """Cada data que é prazo de inscrição: o número da linha, onde a data começa nela e o dia."""
    for n, linha in enumerate(linhas):
        antes: list[tuple[int, int, bool | None]] = []
        for m in DATA.finditer(linha):
            vale = _da_inscricao(linha, m.start(), m.end(), antes)
            d = _data(m, base) if vale else None
            ligada = bool(antes and _LIGA.fullmatch(linha[antes[-1][1]:m.start()]))
            # «Inhumas abre inscrições para editais culturais 02/01/2027»: a data de hoje (ou a da publicação) sem «até», «prazo» nem período é a da notícia
            if d and not ligada and (_SO_ABRE.search(linha[max(0, m.start() - 20):m.start()]) or
                                     d in (hoje, base) and not _DIZ_O_FIM.search(linha[max(0, m.start() - _JANELA):m.start()])):
                d = None
            antes.append((m.start(), m.end(), vale))
            if d:
                yield n, m.start(), d


def _publicacao(publicado: str | None) -> date | None:
    return date.fromisoformat(publicado[:10]) if re.match(r"20\d\d-\d\d-\d\d", publicado or "") else None


def _leitura(texto: str, hoje: date, horizonte_dias: int, base: date | None, ano_da_vizinha: bool = True) -> tuple[_Pagina, list[date], list[date]]:
    """A página lida, os prazos de inscrição vigentes dela e os que não são certos: a página diz que a inscrição venceu ou está encerrada, e a frase
    da data só fala da proposta ou dos documentos («Inscrições até 10/12. … Encaminhamento dos projetos: 31/01»)."""
    linhas = _linhas(sem_acento((texto or "")[:200000]), base, ano_da_vizinha)
    pagina = _Pagina(linhas, list(_datas_de_inscricao(linhas, hoje, base)), hoje)
    certas, incertas = [], []
    for n, ini, d in pagina.datas:
        if 0 <= (d - hoje).days <= horizonte_dias:
            incerta = not _da_propria_inscricao(linhas[n], ini) and _inscricao_fechada(pagina, pagina.onde(n, ini))
            (incertas if incerta else certas).append(d)
    return pagina, certas, incertas


def prazo_vigente(texto: str, hoje: date, horizonte_dias: int = 400, publicado: str | None = None, ano_da_vizinha: bool = True) -> date | None:
    """O último prazo de inscrição do texto que ainda não passou, até `horizonte_dias` à frente (a vigência do projeto, anos à frente, não conta);
    None se não houver. «Até 31 de janeiro», sem o ano, só vale com a data da publicação (é a primeira depois dela) ou, com `ano_da_vizinha`, com a
    do resultado ou da publicação logo depois, na mesma linha."""
    return max(_leitura(texto, hoje, horizonte_dias, _publicacao(publicado), ano_da_vizinha)[1], default=None)


# ------------------------------------------------------------------ a rede de segurança: o prazo duvidoso
@dataclass(frozen=True)
class Duvida:
    dia: date
    frase: str                                                                  # o pedaço da página em que a data está, para quem confere


_ANUNCIO_AMPLO = re.compile(r"(inscri|prazo|\bate\b|encerr|limite|periodo|deadline|closing date|\bcloses\b|apply by|\bplazo|\bhasta\b)(.{0,160})")
# português, inglês e espanhol
_MES_AMPLO = "|".join(sorted({m for linha in _POR_MES for m in linha.split()[:3] if m not in ("avril", "aout")}, key=len, reverse=True))
_DATA_AMPLA = re.compile(
    r"\b(?P<d1>\d{1,2})(?P<sep>[/.])(?P<m1>\d{1,2})(?P=sep)(?P<a1>20\d\d|\d\d)\b(?![/.]\d)|"
    rf"\b(?P<d2>\d{{1,2}})(?:o|st|nd|rd|th)?\.? (?:de |of )?(?P<m2>{_MES_AMPLO})\b(?:,? (?:de |del )?(?P<a2>20\d\d)\b)?|"
    rf"\b(?P<m3>{_MES_AMPLO}) (?P<d3>\d{{1,2}})(?:st|nd|rd|th)?,? (?P<a3>20\d\d)\b")

# as outras etapas, na régua estreita: só quando o nome dela rotula ou rege a data
_ETAPA_CLARA = re.compile(
    r"\b(?:(?P<estrita>(?:publicad|atualizad|postad|divulgad)[ao]s?|"
    r"publicacao(?! de (?:livros?|obras?|originais|artigos|trabalhos))|atualizacao|published|posted|updated)|"
    r"(?<!\bpor )resultados?\b(?! (?:soci|esper|positiv|ambient|concret|d[ao] (?:projet|trabalh)))|results?(?!-based| based)|"
    r"recursos?\b(?! (?:financeir|public|disponiv|de (?:ate )?r\$|d[ao] (?:fundo|lei|emenda)))|"
    r"recursa(?:l|is)|homologac\w+|impugnac\w+|contrarraz\w+|"
    r"vigencia(?! d[ao]s? (?:chamad|edita|credenciamento|inscric|chamament|selec|programa|convocatori|concurso|premio))|"
    r"(?:periodo|prazo|fase|etapa) (?:de|da|para) (?:a )?execuc\w+|execucao(?=(?: d\w+ \w+){0,3}\s*:)|pagamentos?(?! (?:por|d[eo]s?) (?:servic|resultad))|"
    r"desembolsos?|"
    r"relatorios? (?:fin|parc|anu|tecn|d)\w*|"
    r"divulgacao d[aeo]s? (?:\w+ )?(?:aprovad|selecionad|vencedor|contemplad|resultad)\w*|"
    r"(?:periodo|prazo|fase|etapa) (?:de|da|para) (?:a )?(?:analise|avaliac\w+)|"
    r"(?:selecionad|aprovad|vencedor|contemplad|finalista)\w* (?:\w+ ){0,3}(?:anunciad|divulgad|comunicad|notificad|conhecid)\w*|"
    r"(?:final|progress) reports?|prestacao de contas|julgamentos?|abertura d[aeo]s? (?:propostas|envelopes)|assinatura d[aeo]s? \w+|"
    r"(?:propostas|candidaturas|proposals) (?:\w+ ){0,2}(?:sera|serao|foram|will be) (?:abert|julgad|apreciad|conhecid|opened|judged|reviewed)\w*|"
    r"(?:os|as|projetos|atividades|acoes) (?:\w+ ){0,3}(?:devem|deverao|serao|terao de) ser (?:concluid|finalizad|executad)[ao]s"
    r"(?! (?:n[ao]|pel[ao]) (?:sistema|portal|plataforma|site|formulario))|"
    rf"(?P<evento>{_EVENTO})(?= (?:\w+ ){{0,4}}(?:acontec|ocorr|vai|segue|dura|realizad|fica em cartaz|termin|acab|comec|finaliz)|\s*:))\b")
# o que a entidade faz para concorrer: entre a etapa e a data, desfaz a certeza
_PARA_ENTRAR = re.compile(r"\b(?:envi|encaminh|entreg|submet|submiss|submit|protocol|cadastr|inscrev|inscrit|particip|ader[ei]|adir|adesao|candidat|concorr|"
                          r"solicit|receb|aceit|apresent|manifest|manda|mande|apply|applicat|abert[ao]s?\b|propor)\w*")
_DEPOIS_DA_INSCRICAO = re.compile(r"(?:inscric|propost|envelopes|receb|entreg|envi|submiss)\w*(?: d[aeo]s? \w+)?(?:, \w+){0,2} (?:e|ou) (?:a |o |as |os )?$")
_DO_EVENTO = re.compile(r"\b(?:inscric|propost|projet|solicit|pedid|chamad|patrocin|apoi|edita|ades|ader)[^.;,]*$")
# «edital para pagamento de bolsas»: o nome da etapa é o tema. O edital que a publica («edital de homologação») continua sendo ela
_TEMA_DO_EDITAL = re.compile(r"\b(?:edital|chamada|chamamento|concurso|premio|programa|convocatoria)(?: public[oa])? (?:de|para|sobre) (?:[ao]s? )?$")
_SEMPRE_ETAPA = re.compile(r"homologa|impugna|recurs|contrarraz|divulga|resultado\b")
# «a prestação de contas é simplificada, e o edital vai até»: a data já tem outro dono. «A campanha de apoio a entidades vai até»: é a própria chamada
_OUTRO_DONO = re.compile(r"(?:,|\be|\bmas) (?:o|a|os|as|este|esta) (?:edita(?:l|is)|chamadas?|chamamentos?|convocatoria|prazo)\b|"
                          r"[:–—-] (?:edital|chamada|chamamento)\b")
_APOIA = re.compile(r"\b(?:apoi|patrocin|doac|financ|projet|entidad|oscs?\b|ongs?\b|organizac)")
_OUTRO_MES = re.compile(rf"\b(?:{_MES})\b")
# a inscrição que a própria página dá por fechada. «Com as inscrições encerradas», «não», e a edição anterior não fecham esta
_FECHADA = re.compile(r"\binscric\w+ (?:(?:ja|agora|estao|esta|foram|foi|online) ){0,3}(?:encerrad|finalizad|fechad|terminad)[ao]s?\b|"
                      r"\binscric\w+ (?:ja )?(?:se )?(?:terminaram|encerraram|acabaram|fecharam)\b|\bencerradas as inscric|"
                      r"\b(?:edital|chamada|chamamento|selecao|status|situacao)(?: publica?o?)?:? (?:(?:ja|esta|foi) ){0,2}encerrad[ao]\b(?! em)|"
                      r"\b(?:applications?|submissions?|registration|call)(?: \w+){0,2} (?:is|are|has|have)(?: now| already| been)* closed\b|"
                      r"\b(?:inscripcion\w*|convocatoria) (?:ya )?(?:esta |estan )?cerrad[ao]s?\b")
_NAO_FECHA = re.compile(r"\b(?:nao|nem|com|apos|quando|depois|uma vez|se|ate|anterior\w*|passad[ao]|ultima edicao|not|once|after|if|when)\b[^.;\n]*$")

# entre a inscrição fechada e a data, começa outro edital: o que fechou foi o de cima
_OUTRO_EDITAL = re.compile(r"(?:^|[\n.;|•–—]|\s-\s)\W*(?:\d[\d/.]*\W+){0,3}(?:nov[oa] )?(?:edita(?:l|is)|chamadas?|chamamentos?|premio|concurso|convocatoria|"
                           r"selecao|programa|fundo)\b(?!(?: \w+)? (?:encerrad|fechad|anterior|passad))|"
                           r"\b(?:status|situacao)\W{1,3}(?:abert|vigente|em andamento|inscricoes abertas)|"
                           r"\b(?:edital|chamada|chamamento|convocatoria) (?:vai |segue |abert[oa] )?ate\b")
# a inscrição da oficina preparatória não é a do edital
_DA_OFICINA = re.compile(r"\binscric\w*(?: \w+)? (?:n[ao]s?|para|d[aeo]s?) (?:[ao]s? |uma? )?(?:\w+ )?"
                         r"(?:oficinas?|webinar\w*|lives?|cursos?|palestras?|seminarios?|aulas?|reunia\w+|encontros?)\b")
# entre o começo e o fim do período, com folga: «de 00:01 horas do dia 03/09 até às 23:59 horas do dia 11/09», «começa em 21/01, com prazo final em 20/02»
_MESMO_PERIODO = re.compile(r"[\W\d]*(?:(?:ate|as?|ao|o|dia|d[aoe]s?|h|hs|horas?|min|s|t|e|to|until|com|prazo|data|limite|final|em|termino|horario|"
                            rf"brasilia|{_SEMANA})(?![a-z])[\W\d]*){0,14}")
# a frase da data que fala da própria inscrição ou do edital; a proposta, os documentos e o credenciamento sozinhos podem ser de uma etapa depois dela
_DO_PROPRIO_EDITAL = re.compile(r"\bprorrog|\b(?:edital|chamada|chamamento|convocatoria)\b")

# o que diz que a inscrição pode ter voltado, o fim e o começo dela
PODE_TER_VOLTADO = re.compile(r"(?i)prorrog|reabert|reabr|retificac|novo prazo|nova data|novas inscric|extended|serao abert|dias[^.]{0,40} contad"
                              r"|ampliad|ampliac\w+ d[eo] prazo|estendid|dilatad|dilac\w+ d[eo] prazo|adiad|postergad|errata|aditivo|prazo (?:\w+ ){0,3}alterad"
                              # o outro lote, ciclo ou edição, que pode estar aberto
                              r"|\b(?:nov|proxim|segund|terceir|quart)[ao] (?:edital|edicao|chamad|chamament|ciclo|lote|etapa|fase|turma|rodada|selecao)"
                              r"|\b[2-9][ao]?\.? (?:edicao|chamada|ciclo|lote|etapa|fase|turma|rodada)|\b(?:edicao|chamada|ciclo|lote|etapa|fase|turma|rodada)"
                              r" (?:n\S* )?(?:0?[2-9]|ii+|iv)\b")
DIZ_O_FIM = re.compile(r"(?i)\bate\b|prazo|encerr|termin|limite|ultimo dia|deadline|\bdue\b|clos(?:e|ing)|\bby\b")
DO_COMECO_AO_FIM = re.compile(r"(?i)[\w/.]{0,10}(?: de \d{4})?\s*(?:a|ao|e|to|-|–)\s*(?:o )?(?:dia )?")      # «…/2026 a », entre as duas datas
DIZ_O_COMECO = re.compile(r"(?i)\binici|\bcomec|\babert(?:ura|[oa]s? (?:em|desde))|\babr(?:em|iu|iram|e)\b|a partir|\bdesde\b|\bopen|\bstart")

def leitura_ampla(texto: str, hoje: date, horizonte_dias: int = 400, publicado: str | None = None) -> Iterator[tuple[str, int, int, date]]:
    """A leitura de antes de 02/01/2027, sem mudança: toda data vigente até 160 caracteres depois de «inscrição», «prazo», «até»…, na mesma linha.
    Devolve a linha, onde a data começa e acaba, e o dia."""
    base = _publicacao(publicado)
    for linha in re.sub(r"[ \t\xa0]+", " ", sem_acento(texto or "")[:200000]).split("\n"):
        for g in _ANUNCIO_AMPLO.finditer(linha):
            for m in _DATA_AMPLA.finditer(g[2]):
                dia, mes, ano = m["d1"] or m["d2"] or m["d3"], m["m1"] or m["m2"] or m["m3"], m["a1"] or m["a2"] or m["a3"]
                mes = int(mes) if mes.isdigit() else MESES[mes]
                try:
                    if ano:
                        d = date(int(ano) + (2000 if len(ano) == 2 else 0), mes, int(dia))
                    elif base:
                        d = date(base.year, mes, int(dia))
                        d = d if d >= base else date(base.year + 1, mes, int(dia))
                    else:
                        continue
                except ValueError:
                    continue
                if 0 <= (d - hoje).days <= horizonte_dias:
                    yield linha, g.start(2) + m.start(), g.start(2) + m.end(), d


def _comeco_da_frase(linha: str, ini: int) -> int:
    """De onde a data que começa em `ini` é anunciada: a data anterior fecha a frase, salvo no mesmo período («de 05/01 até 31/01»)."""
    desde = max(0, ini - _JANELA)
    for m in reversed(list(DATA.finditer(linha, desde, ini))):
        if not _LIGA.fullmatch(linha[m.end():ini]):
            return m.end()
        ini = m.start()
    return desde


def _claramente_de_outra_etapa(linha: str, ini: int, fim: int, de_cima: str = "") -> bool:
    """O nome da outra etapa rotula ou rege a data, sem nada de envio, inscrição, participação ou adesão entre os dois? `de_cima`: a linha anterior."""
    desde = _comeco_da_frase(linha, ini)
    partes = _QUEBRA_CLARA.split(linha[desde:ini])
    frase = partes[-1]
    anterior = partes[-2] if len(partes) > 1 else de_cima if desde == 0 else ""
    if not OUTRA.search(frase) and not _E_INSCRICAO.search(frase) and len(frase.split()) < 7 and OUTRA.search(anterior) and \
            not _OUTRO_MES.search(anterior) and (_e_rotulo(anterior.strip()) or _NOME_DE_ETAPA.fullmatch(anterior) and not _TEM_VERBO.search(anterior)):
        return True                                                             # «Recurso. Prazo: até…»: a anterior é só o nome da etapa
    depois = linha[fim:fim + 120]
    if _PARA_OUTRA.match(depois) and not _PARA_CONCORRER.match(depois):
        return True
    etapas = list(_ETAPA_CLARA.finditer(frase))
    if not etapas:
        return False
    m = etapas[-1]
    meio, antes = frase[m.end():], frase[:m.start()]
    if m["estrita"]:                                                            # «publicado em 31/01»; «publicado hoje, recebe projetos até» não
        return bool(re.fullmatch(r"[\s:|(–—-]*(?:(?:em|no dia|dia|on|ate|a|as|o|:|d[aeo]s? \w+)[\s:]+)*", meio))
    if _PARA_ENTRAR.search(meio) or _E_INSCRICAO.search(re.sub(r"\b(?:d[aeo]s?|n[ao]s?|contra)(?: \w+){0,3} (?:inscric|propost|candidatur)\w*", " ", meio)):
        return False
    if len(meio.split()) > 12 or _OUTRO_MES.search(DATA.sub(" ", meio)) or _DEPOIS_DA_INSCRICAO.search(antes):
        return False
    if _OUTRO_DONO.search(meio) or _TEMA_DO_EDITAL.search(antes) and not _SEMPRE_ETAPA.match(m[0]):
        return False
    return not (m["evento"] and (_DO_EVENTO.search(antes) or _APOIA.search(meio)))


@dataclass(frozen=True)
class _Pagina:
    linhas: list[str]
    datas: list[tuple[int, int, date]]                                          # os prazos de inscrição lidos: a linha, onde começa e o dia
    hoje: date

    @cached_property
    def texto(self) -> str:
        return "\n".join(self.linhas)

    @cached_property
    def _comecos(self) -> list[int]:
        return list(accumulate((len(x) + 1 for x in self.linhas), initial=0))

    def onde(self, n: int, ini: int) -> int:
        return self._comecos[n] + ini

    @cached_property
    def fechadas(self) -> list[int]:
        """Onde a página diz que a inscrição está encerrada, sem a condição nem a edição anterior."""
        saida = []
        for m in _FECHADA.finditer(self.texto):
            comeco = self.texto.rfind("\n", 0, m.start()) + 1
            antes = self.texto[max(comeco, m.start() - 90):m.start()]
            if not _NAO_FECHA.search(antes) and not any(int(a) < self.hoje.year for a in re.findall(r"\b20\d\d\b", antes)):
                saida.append(m.end())
        return saida

    @cached_property
    def outros(self) -> list[int]:
        """Onde começa cada edital (ou a situação aberta) que a página cita."""
        return [m.end() for m in _OUTRO_EDITAL.finditer(self.texto)]

    @cached_property
    def fins(self) -> list[tuple[int, date, int, int]]:
        """As datas da inscrição que dizem se ela acabou: as que já passaram há menos de um ano, sem o começo do período, e as que valem com certeza."""
        saida = []
        for (n, i, d), (n2, i2, _d2) in zip(self.datas, [*self.datas[1:], (-1, 0, self.hoje)], strict=False):
            linha = self.linhas[n]
            if (self.hoje - d).days > 366 or n == n2 and _MESMO_PERIODO.fullmatch(linha[DATA.match(linha, i).end():i2]):
                continue
            if _da_propria_inscricao(linha, i) if d >= self.hoje else not _DA_OFICINA.search(linha[_comeco_da_frase(linha, i):i]):
                saida.append((self.onde(n, i), d, n, i))
        return saida

    @cached_property
    def pode_ter_voltado(self) -> bool:
        return bool(PODE_TER_VOLTADO.search(self.texto))


def _da_propria_inscricao(linha: str, ini: int) -> bool:
    """A frase da data não é só a da proposta, dos documentos ou do credenciamento?"""
    desde = max(0, ini - _JANELA)
    for m in reversed(list(DATA.finditer(linha, desde, ini))):
        if not (_MESMO_PERIODO.fullmatch(linha[m.end():ini]) or _O_VALOR.fullmatch(linha[m.end():ini])):
            desde = m.end()
            break
        ini = m.start()
    frase = _QUEBRA_CLARA.split(linha[desde:ini])[-1]
    citadas = [x[0] for x in _E_INSCRICAO.finditer(frase)]
    return not citadas or bool(_DO_PROPRIO_EDITAL.search(frase)) or not all(_SO_PROPOSTA.match(x) or x == "credenciamento" for x in citadas)


def _inscricao_fechada(pagina: _Pagina, onde: int, propria: str = "") -> bool:
    """A página diz que a inscrição a que a data em `onde` pertence já venceu (a última data dela passou) ou está encerrada? Só fecha o que vem antes
    da data e é do mesmo edital. Na página que fala em prorrogação ou em outro lote, e quando a própria frase da data fala de inscrição (`propria`),
    só vale o «encerradas»."""
    k = bisect_right(pagina.outros, onde)
    desde = pagina.outros[k - 1] if k else 0                                    # o edital da data começa aqui
    f = bisect_right(pagina.fechadas, onde)
    if f and pagina.fechadas[f - 1] > desde:
        return True
    if pagina.pode_ter_voltado or re.search(r"abert[ao]s?\b|inscri", propria):
        return False
    fins = pagina.fins[bisect_right(pagina.fins, (desde,)):bisect_left(pagina.fins, (onde,))]
    if not fins:
        return False
    _onde, ultima, n, ini = max(fins, key=lambda x: x[1])
    anuncio = pagina.linhas[n][max(0, ini - 90):ini]
    anterior = list(DATA.finditer(anuncio))
    if anterior:
        anuncio = anuncio[anterior[-1].end():]
    return ultima < pagina.hoje and not DIZ_O_COMECO.search(anuncio) and bool(DIZ_O_FIM.search(anuncio) or anterior and _LIGA.fullmatch(anuncio))


def prazo_duvidoso(texto: str, hoje: date, horizonte_dias: int = 400, publicado: str | None = None) -> Duvida | None:
    """A segunda resposta do exige_prazo, para quando prazo_vigente não achou nada: a leitura larga acha data vigente cuja frase não é claramente de
    outra etapa, e a página não diz que a inscrição já venceu nem que está encerrada. Não é prazo: é motivo para conferir em vez de recusar."""
    base, achada, linhas, propria = _publicacao(publicado), None, None, ""
    vistas: set[tuple[int, str]] = set()
    for linha, ini, fim, d in leitura_ampla(texto, hoje, horizonte_dias, publicado):
        if achada and d <= achada[0].dia or (ini, linha) in vistas:
            continue
        vistas.add((ini, linha))
        trecho = linha[max(0, ini - _JANELA):ini]
        if d in (hoje, base) and not _DIZ_O_FIM.search(_QUEBRA_CLARA.split(trecho)[-1]):        # a data da própria notícia
            continue
        de_cima = ""
        if ini < 40:                                                            # «Prazo de recurso» na linha de cima
            if linhas is None:
                limpas = [x.strip() for x in re.sub(r"[ \t\xa0]+", " ", sem_acento(texto or "")[:200000]).split("\n") if x.strip()]
                linhas = dict(zip(limpas[1:], limpas[:-1], strict=True))
            de_cima = linhas.get(linha.strip(), "")
        if not _claramente_de_outra_etapa(linha, ini, fim, de_cima):
            achada = Duvida(d, linha[max(0, ini - 120):fim + 40].strip()), linha[max(0, ini - 60):fim].strip(), linha[ini:fim]
            propria = _QUEBRA_CLARA.split(linha[_comeco_da_frase(linha, ini):ini])[-1]
    if not achada:
        return None
    duvida, frase, data = achada
    pagina, _certas, incertas = _leitura(texto, hoje, horizonte_dias, base)
    if duvida.dia in incertas:                                                  # o leitor leu como entrega da proposta: o edital pode ter duas fases
        return duvida
    onde = next((i + len(x) - len(data) for x in (frase, data) if (i := pagina.texto.find(x)) >= 0), len(pagina.texto))
    return None if _inscricao_fechada(pagina, onde, propria) else duvida
