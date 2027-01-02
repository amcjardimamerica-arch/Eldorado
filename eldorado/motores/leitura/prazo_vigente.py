"""O prazo de inscrição vigente na página lida: a pergunta do exige_prazo, igual para todos os motores (02/01/2027).

A leitura de antes procurava «inscrição», «prazo» ou «até» e pegava qualquer data dos 160 caracteres seguintes, na mesma linha. A página que
põe «Prazo de inscrição» numa linha e a data na de baixo saía «sem prazo», e a data do resultado ou do recurso passava por inscrição.

Agora cada data responde por duas perguntas: o que a anuncia (o rótulo na linha de cima ou a frase dela) e de que etapa a frase é. A etapa é a
primeira que a frase cita («resultado das inscrições» é resultado; «inscrições para o evento» é inscrição), e a data de publicação, de resultado,
de recurso, de evento, de vigência, de execução, do relatório ou do fim do projeto nunca vale. Na dúvida, não há prazo: a data errada põe no Farol
um edital fechado. O OBJETO do edital não é etapa: «chamamento para celebração de termo de fomento: prazo até…» é o prazo do chamamento.

Só lê texto; não grava nada.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date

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
    r"(?<![\d/.])(?:"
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
# as outras etapas: a data delas nunca é o prazo de inscrição. «Recursos», no plural, é quase sempre o dinheiro
OUTRA = re.compile(
    rf"\b(?:{_FIM_DO_PROJETO}|"
    r"relatorios? (?:fina\w+|parcia\w+|anua\w+|tecnic\w+|d[aeo]s? (?:\w+ )?(?:execuc|prestac|atividade|cumpriment|conclus|resultad|monitor)\w*)|"
    r"(?:entreg|envi|apresent)\w* (?:d?[ao]s? |de |su?[ao]s? )?relatorios?|(?:final|progress|interim|grant) reports?\b|"
    r"submit (?:\w+ ){0,3}reports?\b|rapport final|informe final|"
    r"abschlussbericht|(?:vencedor[ae]?s?|contemplad[ao]s?|aprovad[ao]s?) (?:dev|ter[ao]|tem|pod|precis)\w*|"
    r"recursos (?:\w+ )?(?:dev|pod|ser)\w+ (?:ser )?(?:apresent|interpost|protocol|envi)\w+|resultad\w+|divulga\w+|publica(?:d[ao]s?|cao|coes|r)\b|publicou|"
    r"postad\w+|atualizad\w+|homologa\w+|recurso\b|recursa(?:l|is)\b|(?:interposic\w+|fase|p[rl]azos?|"
    r"periodo|apresentacao|julgamento|analise|resposta\w*) (?:d[eo]s?|para|aos) recursos|impugna\w+|contrarraz\w+|esclareciment\w+|julgament\w+|"
    r"reconsiderac\w+|questionament\w+|avaliac\w+|(?<!nviadas para )(?<!nviados para )analise\b|checagem|verificac\w+|classificac\w+|classificad\w+|"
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
_TEMA = re.compile(r"eventos?|events?|seminarios?|congressos?|conference|workshops?|webinar\w*|palestras?|oficinas?|premiacao|execuc\w+|celebrac\w+|"
                   r"assinatura\w*|repasse\w*|convocac\w+")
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
        if (re.search(r"\b\d{1,2}o?(?: de)?$", a) and re.match(rf"(?:de )?(?:{_MES})\b", b)) or \
                (re.search(r"\b20\d\d$", a) and re.match(r"(?:a|ate|e|to|until|bis|al|au|hasta) ", b) and _comeca_por_data(b)) or \
                (re.search(rf"\b\d{{1,2}}o? (?:de )?(?:{_MES})(?: de)?,?$", a) and re.match(r"(?:de )?20\d\d\b", b)):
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


def _da_inscricao(linha: str, ini: int, fim_da_data: int, antes: list[tuple[int, int, bool | None]]) -> bool | None:
    """A data que começa em `ini` é de um prazo de inscrição (True), de outra etapa (False), ou a frase não diz (None)? `antes`: as datas já
    vistas na linha (começo, fim, resposta)."""
    desde = 0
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
        if ANUNCIA.search(parte):                                               # «… O resultado sai depois. Até 10/02/2027»: o «até» não diz de quem é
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
    return None


def prazo_vigente(texto: str, hoje: date, horizonte_dias: int = 400, publicado: str | None = None) -> date | None:
    """O último prazo de inscrição do texto que ainda não passou, até `horizonte_dias` à frente (a vigência do projeto, anos à frente, não conta);
    None se não houver. «Até 31 de janeiro», sem o ano, só vale com a data da publicação (é a primeira depois dela)."""
    base = date.fromisoformat(publicado[:10]) if re.match(r"20\d\d-\d\d-\d\d", publicado or "") else None
    melhor = None
    for linha in _juntar(sem_acento((texto or "")[:200000])):
        antes: list[tuple[int, int, bool | None]] = []
        for m in DATA.finditer(linha):
            vale = _da_inscricao(linha, m.start(), m.end(), antes)
            d = _data(m, base) if vale else None
            # «Inhumas abre inscrições para editais culturais 02/01/2027»: a data de hoje (ou a da publicação) sem «até», «prazo» nem período é a da notícia
            if d and d in (hoje, base) and not _DIZ_O_FIM.search(linha[max(0, m.start() - _JANELA):m.start()]) and \
                    not (antes and _LIGA.fullmatch(linha[antes[-1][1]:m.start()])):
                d = None
            antes.append((m.start(), m.end(), vale))
            if d and 0 <= (d - hoje).days <= horizonte_dias and (melhor is None or d > melhor):
                melhor = d
    return melhor
