"""O texto da própria página do financiador (02/01/2027, item 7 do parecer dos motores): a página que É o edital.

O motor abria a página do instituto e recolhia só os links. Quando a própria página diz «inscrições abertas até 15 de março», nenhum link leva a ela,
e o edital nunca entrava. Aqui a pergunta é uma só: esta página é a chamada de um edital? Precisa dizer as três coisas — a chamada, o público de
entidades e o prazo aberto — e ser de um edital só. A lista de editais não é: cada um tem o seu endereço, e o motor já segue os links.
A página permanente traz o cronograma inteiro: o prazo dado é o da frase que fala da inscrição, e as datas divergentes sem dono não dão prazo.

Só lê; quem decide o prazo, os vetos e a entrega é o motor (canal/motor.py). Peça comum: liga-se com texto_da_pagina, na leitura do motor ou na fonte.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from urllib.parse import urljoin

from ..leitura.prazo_vigente import _LIGA, _PARA_CONCORRER, DATA, _da_inscricao, _data, _e_rotulo, _juntar, sem_acento
from .estrutura_site import TEXTO_GENERICO, _item_da_lista

# a chamada: a página convida a se inscrever, em português, inglês, espanhol, francês, alemão ou italiano (sem acento)
CHAMADA = re.compile(
    r"\binscric\w+ (?:\w+ ){0,3}?abert\w+|\b(?:estao |esta )?abert\w+ (?:\w+ ){0,3}?(?:inscric\w+|selecao|chamada)"
    r"|\binscric\w+[\s:(|–—-]{1,4}(?:\w+ ){0,4}?(?:ate|de|vao|(?:encerr|termin)(?:a|am|ara|arao)|fech(?:a|am|ara|arao)|vencem?|encerradas (?:em|as|no))\b"
    r"|\binscric\w+ (?:\w+ ){0,3}?(?:inici|abrem|abrir)\w*"
    r"|\b(?:prazo|periodo) (?:de|das|para) inscric|\binscric\w+:? \d"
    r"|\bcandidatur\w+[\s:(|–—-]{1,4}(?:\w+ ){0,3}?(?:ate|abert\w+|de \d+|vao|\d+|encerr\w+|termin\w+)\b|\bcandidat(?:e|em|ar)-se\b"
    r"|\b(?:entrega|envio|apresentacao|recepcao) d\w+ (?:propostas?|projetos?|inscric\w+|candidaturas?)\b"
    r"|\b(?:prazo|data limite|deadline)(?: final| maximo)?[\s:(–—-]{1,4}(?:ate |o dia |dia ){0,2}\d{1,2}[/ .]|\binscrev\w+|\bsubmet\w+ |\bsubmissao"
    r"|\benvi\w+ (?:\w+ ){0,3}?(?:propostas?|projetos?|inscric\w+)|\bpropostas? (?:\w+ ){0,4}?(?:envi|receb|entreg|apresent|encaminh)ad[ao]s?"
    r"|\b(?:recebe\w*|recebimento de) (?:\w+ )?(?:propostas|projetos|inscric\w+)"
    r"|\bchamada (?:publica|aberta|de|para)\b|\bchamamento publico|\bedital (?:\w+ )?(?:aberto|seleciona|vai selecionar|esta aberto)"
    r"|\bapplications? (?:\w+ ){0,3}?(?:open|due|deadline|accepted|close)\b|\b(?:accepting|submit\w*) (?:\w+ ){0,3}?(?:applications?|proposals?|letters?)"
    r"|\bapply (?:now|by|online|here|before)\b|\bcall for (?:\w+ )?(?:proposals|applications|projects)|\bopen call\b|\bletters? of (?:inquiry|intent)\b"
    r"|\brequest for (?:proposals|applications)|\bconvocatoria (?:\w+ )?abierta|\binscripci\w+ (?:\w+ )?(?:abiert\w+|cierran?)|\bpostul(?:a|e|ar|aciones)\b"
    r"|\bappel a (?:projets|candidatures)|\bausschreibung|\bantrage? (?:\w+ ){0,3}?(?:einreichen|stellen)|\bbando\b"
    r"|\bpresentare (?:\w+ )?(?:domanda|progett\w+)")
NOME_DE_EDITAL = re.compile(r"\b(?:edital|premio|chamada|chamamento|selecao|convocatoria|calls?|grants?|awards?|prize|bando|appel|ausschreibung)\b")
# com entidade e prazo no texto, mas é outra coisa: o curso, o encontro, a vaga, a bolsa da pessoa
OUTRA_COISA = re.compile(r"\b(?:cursos?|oficinas?|capacitac\w+|formac\w+|congressos?|seminarios?|encontros?|forum|eventos?|palestras?"
                         r"|campanhas?|doador\w*|fornecedor\w*|donors?|suppliers?|vendors?"
                         r"|webinars?|workshops?|conference|training|vagas?|trabalhe|carreiras?|careers?|jobs?|estagios?|voluntari\w+|volunteers?"
                         r"|fellowships?|bolsas?|scholarships?|internships?|newsletter)\b")
# nem o edital é de entidade: o aluno e quem vende para a casa. O cursinho pré-vestibular comunitário é projeto que se apoia
NUNCA = re.compile(r"(?<!pre-)(?<!pre )\b(?:vestibular(?:es)?\b|mestrados?\b|doutorados?\b|pos-graduacao\b|residencia (?:medica|multiprofissional))"
                   r"|\b(?:cadastr|credenc|homologac|cotac|contratac|selec|qualificac)\w* (?:\w+ ){0,3}?(?:fornecedor|prestador)\w*"
                   r"|\bmba\b|\bespecializacao (?:em|lato)\b|\btomadas? de precos?\b|\bpropostas?\W+(?:\w+ ){0,3}?(?:auditoria|consultoria)\b"
                   r"|\bprocesso seletivo\b.{0,40}\b(?:analist|assistent|coordenador|auxiliar|tecnic[oa]\b|estagi|gerent|educador|professor|assessor"
                   r"|docent|alun|bolsist|vagas?\b|empreg|profissiona|motorist|psicolog|consultor)"
                   r"|^\W*(?:fornecedor|suppliers?\b|vendors?\b)|\bsej[ao] (?:\w+ )?fornecedor|\b(?:cotacao de precos|pregao|licitac\w+|procurement)\b")
# a campanha que recebe projeto ou inscreve a entidade é edital, com outro nome
RECEBE_PROJETO = re.compile(r"\b(?:envi|inscrev|inscric|submet|selecion|apresent|receb|cadastr)\w* (?:(?:[ao]s?|su[ao]s?|seus?|de|d[ao]s?|novos?"
                            r"|novas?|uma?) ){0,2}(?:propostas?|projetos?|iniciativas|organizac\w+|entidades?|associac\w+|instituic\w+|coletivos?)\b")
# a chamada é para outro: o doador, o voluntário, o fornecedor, o aluno
OUTRO_CONVITE = re.compile(r"\b(?:inscrev\w+|inscric\w+|cadastr\w+|particip\w+)(?:-se)? (?:como|para|de|a|dos?) (?:\w+ )?"
                           r"(?:doador|voluntari|fornecedor|padrinh|madrinh|alun|estudant|vestibul)\w*")
# a inscrição fechada: o que diz que fechou e, logo antes, de quem se fala
_FECHOU = re.compile(r"(?<!envelope )(?<!envelopes )(?<!sistema )(?<!ambiente )\b(?:encerrad|suspens|fechad|revogad|cancelad|anulad)[ao]s?\b")
# … mas quem fechou é outro: a seleção da equipe, o sistema, a lei revogada
_OUTRO_FECHOU = re.compile(r"^ (?:d[aeo]s?|para) (?:\w+ )?(?:parecerist|avaliador|jurad|bolsist|estagi|voluntari|funcionari|consultor"
                           r"|fornecedor|colaborador|curador|alun|profission|professor|equipe)|\b(?:sistema|ambiente|envelopes?)\b|\b(?:lei|decreto|portaria|resolucao)\b")
_DE_QUEM = re.compile(r"\b(?:inscric\w+|edital|chamadas?|selecao)\b")
FECHADA = re.compile(
    r"\bnao (?:ha|existem|temos) "
    r"(?!n[ao]s? (?:presente |proprio )?(?:edital|chamada|regulamento|selecao))(?:\w+ ){0,3}?(?:editais|edital|chamadas?|inscric\w+)"
    r"|\bnao (?:esta\w*|estamos) (?:\w+ )?(?:receb\w+|aceit\w+|abert\w+)"
    r"|\b(?:applications?|call|grants?|program(?:me)?)\b[^.;\n¦]{0,60}?\b(?:currently|now|are|is) closed\b"
    r"|\bno (?:\w+ )?open (?:calls?|grants?|opportunit\w+)|\bnot (?:\w+ )?(?:accepting|considering|open)\b|\bconvocatoria (?:\w+ )?cerrada"
    r"|(?<!full )\bapplications? (?:are )?by invitation|\b(?:apenas|somente|so) (?:\w+ ){0,2}?convidad\w+")
# … e o que parece fechada e não é: o futuro, a condição, a edição anterior, uma fase só, o meio ou o tipo de pedido que não se aceita
_AINDA_NAO = re.compile(r"\b(?:ser(?:ao|a|em)|sejam?|forem|podem?|poder\w+|podera|dev\w+|estar(?:ao|a|em)|estiver\w*|estejam?|ficar(?:ao|a|em)|vao"
                        r"|vai|nao)\b|\b(?:for|ser) (?:encerrad|fechad|suspens)")
_CONDICAO = re.compile(r"\b(?:caso|quando|se|apos|depois (?:d[aeo]s?|que)|assim que|ate que|uma vez|enquanto|once|if|when|after|until|unless)\b[^,:]*$"
                       r"|(?:^|¦|,)\s*com (?:as |o |a )?$")                # «com as inscrições encerradas, o sistema fecha»
# «inscrições encerradas: nada entra após essa data»
_E_O_AVISO = re.compile(r"\s*[:,(–—-].{0,70}\b(?:apos|depois d)(?: |e)?(?:ess?[ae]|est[ae]|a|o)? ?(?:data|prazo|horario)\b")
_DE_CONVIDADO = re.compile(r"\b(?:evento|premiacao|cerimonia|encontro|festa|jantar|coquetel|solenidade|lancamento|ceremony|event)\b")
_OUTRA_EDICAO = re.compile(r"\b(?:edic\w+|edital|editais|chamadas?|ciclos?|inscric\w+|selec\w+|programas?) (?:\w+ )?(?:anterior|passad)\w*"
                           r"|\b(?:ultim[ao]|antig[ao]|ano) (?:edicao|edital|chamada|passad[ao]|anterior)|\b(?:previous|last year|past|prior)\b"
                           r"|\b(?:primeir[ao]|segund[ao]|terceir[ao]|\d{1,2}[ao]?) (?:ciclo|etapa|fase|janela|rodada|turma|lote)\b|\b(?:ciclo|etapa"
                           r"|fase|turma|lote) \d")
_SO_ESSE_MEIO = re.compile(
    r"^(?!.*\bonline\b)(?:.{0,70}?\b(?:(?:by|via|through) (?:\w+ )?(?:e-?mail|mail|post|fax|phone)|in person|(?:por|via|pel[ao]s?) (?:e-?mail"
    r"|correi\w+|fax|telefone|whatsapp|carta)|presencia\w+|em papel|impress[ao]s?|fora do prazo|incomplet[ao]s?)\b"
    r"|(?: \w+){0,3} (?:after|apos|(?:from|to|de|d[ao]s|para|a) (?:individuals|for-profit|government\w*|pessoas? fisicas?|empresas"
    r"|pessoas juridicas com))\b| (?:late|incomplete|paper|hard cop\w+|mailed|faxed|e-?mailed|handwritten)\b"
    # o tipo de projeto que não se aceita: «projetos de eventos», «projects outside Brazil»
    r"| (?:\w+ ){0,2}?(?:projetos?|propostas?|pedidos?|projects?|proposals?|applications?) "
    r"(?:de|da|do|para|que|com|sem|fora|voltad\w+|outside|for|that|from|involving|related)\b"
    r"(?! (?:(?:novos?|novas?) )?(?:momento|agora|organiza\w+|oscs?|ongs?|associac\w+|entidades|es[ts][ae]|grants?|funding"
    r"|(?:financiamento|apoio|patrocinio)(?! (?!n?es[ts][ae]\b|agora|momento)\w{4,})"
    r"|o (?:momento|ano)|n\w*profits?"
    r"|now|the time|this|20\d\d)\b))")
_NAO_HA_OUTRA_COISA = re.compile(r"\b(?:taxas?|custos?|cobrancas?|limites?|valor|necessidade|restric\w+|previsao|exigencia|requisitos?"
                                 r"|contrapartida|vedac\w+|impedimento|prazo|outr[ao]s?)\b")
_ATE_A_DATA = re.compile(r"[\s,(]*(?:(?:em|no|na|dia|as|a|ao|ate|do|de|proxim[ao]|feira|segunda|terca|quarta|quinta|sexta|sabado|domingo|horas?"
                         r"|\d{1,2}(?:h|:)?\d{0,2}(?:min|hs?)?)[\s,(-]+)*$")
ANTERIORES = re.compile(r"^\W*(?:outr[ao]s (?:editais|chamadas|programas|selecoes|oportunidades)|(?:other|past) (?:calls|grants|programs)"
                        r"|(?:editais|edic\w+|chamadas?|programas?|projetos) (?:\w+ )?(?:anterior\w*|passad\w+|encerrad\w+|fechad\w+)"
                        r"|encerrad[ao]s|historico|(?:past|previous|closed) (?:calls?|grants?|editions?|opportunit\w+))")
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
# o dono do site falando de si: «somos uma associação», «a Fundação é uma entidade sem fins lucrativos». Não é quem pode pedir
_FALA_DE_SI = re.compile(r"\b(?:somos|(?:we are|we're|is)(?! (?:(?:now|currently|also|still) )*\w+ing\b)|eh|sao|foi|constituid[ao]|atua como|trata-se de)\b")
_A_CASA = re.compile(r"\b(?:institut[oe]|fundacao|foundation|funds?|associacao|entidade|ong|organizacao|organi[sz]ation|nos|our|we|casa|rede|federac\w+"
                     r"|centro|universidade|faculdade|hospital|grupo|trust|somos|nossa|cnpj)\b")
# «O Instituto Exemplo, associação sem fins lucrativos, abre…»; «fundação privada, associação ou cooperativa» é a lista de quem pode
_APOSTO = re.compile(r"\W*(?:[ao] |the )?(?:instituto|fundacao|foundation|associacao|ong|organizacao|centro|casa|rede)\b"
                     r"(?! (?:privad|public|sem |de direito|social|civil|da soc)) [^,]{2,70}, (?:uma? |an? )?(?:\w+ ){0,2}$")
_A_CASA_FAZ = re.compile(r"((?: [\w-]+){1,6}?) (?:eh uma?|foi|atua|convida|abre|lanca|promove|realiza|seleciona|oferece|publica|recebe)\b")
_QUEM_PEDE = re.compile(r"\b(?:para|apoi\w+|aos?|as|com|que|selec\w+|chamad\w+|edita\w+|premi\w+|destin\w+|fortalec\w+|convid\w+|contempl\w+"
                        r"|benefici\w+|ajud\w+"
                        r"|financi\w+|doa\w*|for|to|supports?|supporting|serv\w+|that|which|funds|funding|helps?|se|cada|podem?|poder\w+|particip\w+"
                        r"|inscrev\w+|inscric\w+"
                        r"|proponentes?|candidat\w+|interessad\w+|sua|your|if|applicants?|eligible|publico|entre|receb\w+|projetos|propostas"
                        r"|parceir\w+|aliad\w+|partner\w*|from|seek\w*|accept\w*|invit\w+|open)\b")
_UM_EDITAL = re.compile(r"^\W*(?:edital|premio|chamada|chamamento|programa|fundo)\b")
SOBRE_A_CASA = re.compile(r"^\W*(?:(?:quem somos|sobre (?:nos|[ao] (?:fundacao|instituto|associacao|casa|organizacao))|nossa historia|about us"
                          r"|who we are)\b|a (?:fundacao|associacao)\W*$|o instituto\W*$)")
# de que é a data: a frase da inscrição, o rótulo sem dono («Prazo: …») e a etapa de quem já foi escolhido
DA_INSCRICAO = re.compile(
    r"\b(?:inscric\w+|inscrev\w+|inscripci\w+|candidatur\w+|candidat(?:ar|e|em)\b|submiss\w+|submit\w*|submet\w+|appl(?:y|ications?|ying)\b|postul\w+"
    r"|bewerb\w+"
    r"|(?:\w*antrag|antrage)\w*|domand[ae]\b|solicitud\w*|prorrog\w+|extended|credenciamento|letters? of (?:inquiry|intent|interest)|(?:ciclo|rodada"
    r"|janela)\b|(?:envi|receb|entreg|apresent|encaminh|protocol|cadastr)\w* (?:\w+ ){0,3}?(?:propost\w+|projetos?|envelopes?)"
    r"|(?:propostas?|projetos?) (?:\w+ ){0,5}?(?:envi|receb|entreg|encaminh|protocol|cadastr|apresent|inscr)(?:ad|id|it)[ao]s?"
    r"|(?:propostas?|proposals?|propuestas?)\W+(?:ate|due|by|until|are due|hasta)\b"
    r"|(?:edital|chamada|selecao|convocatoria|call|bando)\b(?:,? \w+){0,4}? (?:abert\w+|aberto|open|vai|ate|encerr\w+|until|closes?|abierta|scade))")
# o começo da inscrição não é o prazo dela; na mesma frase, o «até» que vem depois é («iniciam em 02/01 e seguem até 15/03»)
_COMECA = re.compile(r"\b(?:inici\w+|comec\w+|abr(?:e|em|ira|irao|iram|iu)|abertura|a partir|desde|opens?|opening|starts?|starting|abren?)\b")
_ACABA = re.compile(r"\b(?:ate|until|by|due|encerr\w+|termin\w+|prazo final|hasta)\b[^.;]{0,40}$")
_SEGUE_ATE = re.compile(r"(?!.*(?:,|\be|\band)\s+(?:os?|as?|uma?|the)\s+(?!partir|\d)[a-z])"
                        r".{0,110}\b(?:ate|a|ao|encerr\w+|termin\w+|to|until|through|hasta)\b.{0,50}", re.S)
_DA_LEI = re.compile(r"\b(?:lei|decreto|portaria|resolucao|instrucao normativa)\b(?:(?!\b(?:ate|prazo|inscri))[^.;:]|\.(?=\d)){0,40}$")
_FIM_DA_FRASE = re.compile(r"(?<!\.\.)[.!?;](?=\s)")
_SO_O_ROTULO = re.compile(r"\W*(?:(?:o |a )?(?:novo )?(?:prazos?|data)(?: (?:final|limite|maxim[ao]))?|deadline|due date|closing date|ultimo dia"
                          r"|fecha limite|plazo|date limite|scadenza|frist)(?: (?:e|vai|is|final))?\W*(?:(?:ate|dia|de|o|em|a|no|on|by)\W*){0,3}")
_DIZ_PRAZO = re.compile(r"\b(?:prazo|data limite|ultimo dia|deadline|due|plazo)\b(?! (?:para|de|d[ao]s?|for|to)\b)")
_JA_ESCOLHIDAS = re.compile(
    r"\b(?:envi|entreg|apresent|encaminh|receb)\w*[^.;]{0,60}?\b(?:(?:pel|d)?[ao]s (?:\w+ ){0,2}(?:pre-?)?(?:selecionad|aprovad|contemplad"
    r"|classificad|habilitad|convidad|premiad)[ao]s"
    r"|finalistas|vencedor[ae]s)|\b(?:(?:pre-?)?(?:selecionad|aprovad|contemplad|classificad|habilitad|convidad|premiad)[ao]s|finalistas"
    r"|vencedor[ae]s)\b[^.;]{0,40}?"
    r"\b(?:dev|ter|tem|pod|envi|entreg|apresent)\w*|\b(?:shortlisted|selected|invited) (?:applicants?|organi[sz]ations?|projects?|finalists?)")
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


# o contador de dias muda a cada leitura e não é nome de edital: «Faltam 12 dias para o fim do Programa Semear» é «Programa Semear»
_QTD = r"(?:\d+|uma?|dois|duas|tr[eê]s|quatro|cinco|seis|sete|oito|nove|dez|one|two|three|four|five|six|seven|eight|nine|ten)"
# cada unidade uma vez só: «dias» escrito em duas alternativas fazia a lista de durações custar 2^n
_TEMPO = rf"{_QTD}\s*(?:d[ií]as?|semanas?|m[eê]s(?:es)?|horas?|hs?|minutos?|min|segundos?|days?|weeks?|hours?|minutes?)\b"
_TEMPO = rf"(?:{_TEMPO}|\d+d\b)(?:(?:\s*,|\s+e|\s+and)?\s*{_TEMPO}){{0,5}}(?:\s+(?:[uú]teis|corridos))?"
_PARA_O_FIM = (r"\s+(?:para|pra|to|until|before|at[eé]|d[eo]|das)\s+(?:(?:o|a|se|as|the)\s+)?(?:fim|final|t[eé]rmino|encerramento|fechamento|prazo"
               r"|inscri[cç][aã]o|inscri[cç][oõ]es"
               r"|inscrever(?:-se)?|participar|(?:enviar|inscrever)\s+(?:a\s+|o\s+)?(?:sua\s+|seu\s+)?(?:propostas?|projetos?)|apply|end|close"
               r"|deadline|(?:acab|encerr|termin)ar(?:em)?)\b"
               r"(?:\s+(?:d[aeo]s?|as|o|of|for)\s+(?:the\s+)?(?:inscri[cç][aã]o|inscri[cç][oõ]es|prazo|applications?)\b)*(?:\s+(?:d[aeo]s?|n[ao]s?"
               r"|para|of|for|to)\b(?:\s+(?:o|a|the)\b)?)?")
_CONTADOR = re.compile(
    rf"(?i)\b(?:(?:ainda\s+|s[oó]\s+|apenas\s+)?(?:faltam?|restam?|quedan?)\s+(?:(?:apenas|s[oó]|somente|ainda|menos\s+de"
    rf"|mais)\s+)?{_TEMPO}(?:\s+restantes)?(?:{_PARA_O_FIM})?"
    rf"|(?:(?:only|just|h[aá]|ainda\s+h[aá])\s+)?{_TEMPO}\s+(?:restantes|left|to\s+go|remaining)\b(?:{_PARA_O_FIM})?"
    rf"|(?:h[aá]\s+)?{_TEMPO}{_PARA_O_FIM}"
    rf"|(?:[uú]ltim[oa]s?|last|final)\s+(?:{_QTD}\s+)?(?:dias?|horas?|semanas?|days?|hours?|week)\b(?:{_PARA_O_FIM}|(?!\s+d[aeo]s?\b))"
    rf"|(?:se\s+)?(?:(?:encerr|termin|acab|fech)(?:am?|a-se|am-se|ar[aã]o|ar[aá])|ends?|closes?|closing|deadline)\s+(?:(?:em|daqui\s+a|in)\s+{_TEMPO}|hoje"
    rf"|amanh[aã]|today|tomorrow)"
    rf"|em\s+{_TEMPO},?\s+(?:se\s+)?(?:encerr|termin|acab|fech)(?:am?|ar[aã]o|ar[aá])(?:-se)?\b(?:\s+as\s+inscri[cç][oõ]es\s+(?:d[aeo]s?|n[ao]s?|para)\b)?"
    rf"|por\s+(?:mais|apenas)\s+{_TEMPO}|(?:voc[eê]\s+)?ainda\s+tem\s+{_TEMPO}(?:{_PARA_O_FIM})?|\bD-\d{{1,3}}\b)")


@dataclass(frozen=True)
class Chamada:
    titulo: str
    prazo: date | None                    # None: a inscrição contínua, só quando o motor a aceita, ou as datas divergentes sem dono
    texto: str
    ultima: date | None = None            # a última data da página, quando ela não diz qual é o prazo


@dataclass
class _Trecho:
    nivel: int                            # 0: o começo da página, antes do primeiro título
    titulo: str
    ligado: bool                          # o título é um link: o edital tem página própria
    linhas: list[str]
    blocos: list[int]                     # o parágrafo, a célula ou o item de cada linha: o negrito não parte a frase

    @property
    def texto(self) -> str:
        return "\n".join([self.titulo, *self.linhas])


def _outra_pagina(a, url: str) -> bool:
    href = (a.attributes.get("href") or "").strip()
    return bool(href) and not href.lower().startswith(("#", "javascript:", "mailto:", "tel:")) and \
        urljoin(url, href).split("#")[0].rstrip("/") != url.split("#")[0].rstrip("/")


_NUMERO = re.compile(r"(\b(?:n|no|nr|numero|edital|chamada|chamamento|public[oa])\b[\W_]{0,3})?(?<![\w/])\d+(?:[.,]\d+)*(?![/\d])[a-z]*")


def nome_na_chave(titulo: str) -> str:
    """O nome da chamada para a chave do que já foi entregue. O número que não é ano nem número do edital («300 inscritos», «D-12») pode mudar a
    cada leitura: vale só que há um número."""
    fixo = _NUMERO.sub(lambda m: m[0] if m[1] or re.fullmatch(r"20\d\d", m[0]) else "x", sem_acento(titulo))
    return " ".join(re.findall(r"[a-z0-9]+", fixo))


_E_NOME = re.compile(r"(?i)^\W*(?:edital|pr[eêé]mio|chamada|concurso|programa|festival|projeto|fundo)\b(?:.*\w)?\s$")
_DURACAO_NO_NOME = re.compile(r"(?i)^(?:\d+\s+\w+\s+(?:para|at[eé])\s+o\s+\w+\s+d[aeo]s?|[uú]ltim[oa]s?\s+\w+|D-\d+)$")
_SEGUE_O_CONTADOR = re.compile(r"(?i)^\s*(?:$|(?:as?\s+|os?\s+)?(?:inscri|prazo|edital|chamada|candidat|submiss))")


def _tira_o_contador(m: re.Match[str]) -> str:
    """«Edital 30 dias para o fim do racismo», «Edital Últimos dias», «Edital D-10»: a duração colada ao nome, sem pontuação, é parte dele."""
    antes = m.string[:m.start()]
    nome = _E_NOME.match(antes) and _DURACAO_NO_NOME.match(m[0]) and \
        (len(antes.split()) == 1 or not re.match(r"(?i)D-|[uú]ltim", m[0]))      # «Edital Semear D-12» e «Edital Semear Últimos dias» contam
    return m[0] if nome and not (re.search(r"(?i)\sd[aeo]s?$", m[0]) and _SEGUE_O_CONTADOR.match(m.string[m.end():])) else " "


def sem_contador(titulo: str) -> str:
    limpo = _CONTADOR.sub(_tira_o_contador, titulo)
    if limpo == titulo:
        return titulo
    limpo = re.sub(r"\(\s*\)|\[\s*\]", " ", limpo)
    limpo = re.sub(r"\s+", " ", re.sub(r"^(?:[\s:;,.!|–—-]|(?:e|and|mas|para|d[aeo]s?|n[ao]s?)\s)+|[\s:;,|–—-]+$", "", limpo))
    limpo = re.sub(r"\s+([!.,:;])", r"\1", limpo).strip(" !") if re.search(r"\w", limpo) else ""
    return limpo[:1].upper() + limpo[1:]


_NA_FRASE = frozenset("a abbr b em font i mark small span strong sub sup time u".split())


def _bloco(no) -> int:
    no = no.parent
    while no is not None and no.tag in _NA_FRASE:
        no = no.parent
    return no.mem_id if no is not None else 0


def _trechos(arvore, url: str) -> list[_Trecho]:
    """O texto da página partido pelos títulos dela."""
    saida, aberto = [_Trecho(0, "", False, [], [])], None
    for no in arvore.body.traverse(include_text=True):
        if no.tag in _NIVEL:
            titulo = re.sub(r"\s+", " ", no.text(separator=" ")).strip()
            if titulo and not (nome := sem_contador(titulo)):          # «Faltam 3 dias!»: não é título de nada, mas é texto
                saida[-1].linhas.append(titulo)
                saida[-1].blocos.append(no.mem_id)
            elif titulo:
                link = no.css_first("a[href]") or (no.parent if no.parent is not None and no.parent.tag == "a" else None)
                saida.append(_Trecho(_NIVEL[no.tag], nome, link is not None and _outra_pagina(link, url), [], []))
                if nome != titulo and DATA.search(sem_acento(titulo)):  # o contador levou a data junto: a frase inteira continua no texto
                    saida[-1].linhas.append(titulo)
                    saida[-1].blocos.append(no.mem_id)
            continue
        if no.tag != "-text" or not (t := re.sub(r"\s+", " ", no.text(deep=False)).strip()):
            continue
        aberto = no.parent
        while aberto is not None and aberto.tag not in _NIVEL:
            aberto = aberto.parent
        if aberto is None:                                            # o texto do próprio título já entrou
            saida[-1].linhas.append(t)
            saida[-1].blocos.append(_bloco(no))
    return saida


def _corrido(trechos: list[_Trecho], fora: re.Pattern[str]) -> str:
    """O texto sem acento numa linha só, com «¦» entre os blocos, sem as seções cujo título casa com `fora`. O verbo «é» fica «eh»: sem o acento
    seria o «e» que junta («organizações e coletivos»)."""
    partes, dentro = [], 0
    for t in trechos:
        if dentro and t.nivel > dentro:                               # a subseção da seção que ficou de fora
            continue
        dentro = t.nivel if t.nivel and fora.search(sem_acento(t.titulo)) else 0
        if dentro:
            continue
        partes.append(f"¦ {t.titulo} ¦")
        for n, linha in enumerate(t.linhas):
            partes.append(linha if n and t.blocos[n] == t.blocos[n - 1] else f"¦ {linha}")
    return re.sub(r"\s+", " ", sem_acento(re.sub(r"(?i)\bé\b", "eh", " ".join(partes))))


def _sem_os_outros(trechos: list[_Trecho], nome: str, ano: int | None, aberto: Callable[[str], object]) -> list[_Trecho]:
    """As seções deste edital: sai a da edição de um ano anterior ao do prazo («Semear 2025») e a que leva o nome de outro edital («Edital Água
    Viva»). A que tem o prazo aberto, ou o próprio nome, fica sempre."""
    palavras = lambda t: set(re.findall(r"[a-z]{4,}", sem_acento(t)))  # noqa: E731
    saida, n = [], 0
    while n < len(trechos):
        t = trechos[n]
        fim = next((i for i in range(n + 1, len(trechos)) if trechos[i].nivel <= t.nivel), len(trechos))
        titulo = sem_acento(t.titulo)
        anos = re.findall(r"\b20\d\d\b", titulo)
        velha = ano and anos and max(map(int, anos)) < ano and not any(a in nome for a in anos)
        outro = _UM_EDITAL.search(titulo) and not _generico(t.titulo) and palavras(t.titulo) - palavras(nome)
        if t.nivel and t.titulo != nome and (velha or outro) and not _FECHOU.search(titulo) and not any(aberto(x.texto) for x in trechos[n:fim]):
            n = fim
            continue
        saida.append(t)
        n += 1
    return saida


def _frase_em_volta(corrido: str, ini: int, fim: int) -> tuple[str, str]:
    """O que a frase diz antes e depois do trecho."""
    antes = re.split(r"[.;!?](?=\s)|¦", corrido[max(0, ini - 300):ini])[-1]
    return antes, re.split(r"[.;!?](?=\s|$)|¦", corrido[fim:fim + 200])[0]


def _fechada(corrido: str, nome: str, ano: int | None, vigente: Callable[[date], bool]) -> bool:
    """A página diz que a inscrição de agora está fechada? O futuro, a condição, a edição anterior e o meio que não se aceita não dizem isso."""
    def de_outra_edicao(frase: str) -> bool:
        anos = {int(a) for a in re.findall(r"\b20\d\d\b", frase)}
        return bool(_OUTRA_EDICAO.search(frase) or (ano and anos and max(anos) < ano and not any(str(a) in nome for a in anos)))

    for m in _FECHOU.finditer(corrido):
        antes = re.split(r"[.;!?](?=\s)", corrido[max(0, m.start() - 110):m.start()])[-1]
        sujeitos = list(_DE_QUEM.finditer(antes))
        if not sujeitos or len(antes) - sujeitos[-1].end() > 82:
            continue
        meio, (cima, depois) = antes[sujeitos[-1].end():], _frase_em_volta(corrido, m.start(), m.end())
        if "¦" in meio and re.search(r"\babert|\bate\b", meio):          # «Inscrições abertas até 15/03» num bloco, outra coisa fechada no seguinte
            continue
        if re.match(r"revog|cancel|anul", m[0]) and sujeitos[-1][0].startswith("inscric") and not re.search(r"\b(?:foram|estao)\b", meio):
            continue                                                 # «projetos com inscrição cancelada»: a de um inscrito
        if _OUTRO_FECHOU.search(meio) or _E_O_AVISO.match(depois):
            continue
        if _AINDA_NAO.search(meio + m[0]) or _CONDICAO.search(antes[:sujeitos[-1].start()]) and not re.search(r"\b(?:foram|foi|estao|esta)\b", meio):
            continue
        d = DATA.search(depois)
        if d and _ATE_A_DATA.match(depois[:d.start()]) and (quando := _data(d, None)) and vigente(quando):      # «encerradas em <data que não chegou>»
            continue
        if not de_outra_edicao(cima + m[0] + depois if "¦" not in meio else antes + m[0] + depois):
            return True
    for m in FECHADA.finditer(corrido):
        antes, depois = _frase_em_volta(corrido, m.start(), m.end())
        if "convidad" in m[0] and _DE_CONVIDADO.search(antes):
            continue
        if not (de_outra_edicao(antes + m[0] + depois) or _CONDICAO.search(antes) or _SO_ESSE_MEIO.match(depois) or _NAO_HA_OUTRA_COISA.search(m[0])):
            return True
    return False


def _tem_publico(corrido: str, site: str) -> bool:
    """Alguma frase cita a entidade como quem pode pedir? A frase em que o dono do site fala de si não conta. `site`: o nome que a página declara."""
    da_casa = {p for p in re.findall(r"\w{4,}", sem_acento(site))}
    for m in ENTIDADE.finditer(corrido):
        antes, depois = _frase_em_volta(corrido, m.start(), m.end())
        if re.search(r"\bcnpj\W{1,4}(?:n\S* )?\d{2}\.?\d{3}", antes + depois):
            continue
        if re.match(r"(?:para|por|com) ", m[0]):                    # «somos um fundo para organizações…»
            return True
        # «A ONG Exemplo é…», «A Associação Exemplo abre inscrições…»: é o nome da casa
        if re.fullmatch(r"ong|oscip?|associacao|organizacao da sociedade civil", m[0]) and \
                (da_casa_diz := _A_CASA_FAZ.match(depois)) and not _QUEM_PEDE.search(da_casa_diz[1]):
            continue
        verbos = list(_FALA_DE_SI.finditer(antes))
        aposto = not re.search(r"oes\b|^(?:com|para) ", m[0]) and _APOSTO.match(antes)
        quem, entre = (antes[:verbos[-1].end()], antes[verbos[-1].end():]) if verbos else (antes, "")
        if (verbos or aposto) and (_A_CASA.search(quem) or da_casa & set(re.findall(r"\w{4,}", quem))) and not _QUEM_PEDE.search(f"{quem} ¦ {entre}"):
            continue
        return True
    return False


# «Período de seleção: …» é outra etapa; «Período de participação» e «Período: …», não
_DE_OUTRA_ETAPA = re.compile(r"\bperiodo (?:de|d[ao]s?|para) (?!(?:\w+ ){0,2}?(?:inscri|reabert|particip|envi|submiss|submet|candidat|receb|entreg|apresent"
                             r"|ciclo|rodada|chamada|adesao|propost))(?!as \d)[a-z]{3,}")


def _datas(trecho: _Trecho, base: date | None) -> list[tuple[date, str, date | None]]:
    """As datas que o leitor comum aceita no trecho, cada uma com a sua força: «inscrição», «rótulo» («Prazo: …»), «período»
    («de 02/10 a 30/10», sem dizer de quê) ou «solta». Por último, o dia em que o período começa."""
    saida: list[tuple[date, str, date | None]] = []
    da_secao = bool(DA_INSCRICAO.search(sem_acento(trecho.titulo)))
    for linha in _juntar(sem_acento(trecho.texto[:200000])):
        antes: list[tuple[int, int, bool | None]] = []
        d: date | None = None
        comeco, forca, abriu = 0, "", False                           # abriu: a data anterior é a primeira de um período
        for m in DATA.finditer(linha):
            vale, inicio = _da_inscricao(linha, m.start(), m.end(), antes), d
            ligada = bool(antes and _LIGA.fullmatch(linha[antes[-1][1]:m.start()]))
            if antes and not ligada:
                comeco = antes[-1][1]
            antes.append((m.start(), m.end(), vale))
            if not vale or not (d := _data(m, base)):
                forca = forca if ligada else ""
                continue
            frase = _FIM_DA_FRASE.split(linha[comeco:m.start()])[-1]
            if _JA_ESCOLHIDAS.search(frase) or OUTRO_CONVITE.search(frase) or _DA_LEI.search(frase):
                forca = ""
                continue
            if forca == "inscrição" and abriu and not _FIM_DA_FRASE.search(linha[antes[-2][1]:m.start()]) and _SEGUE_ATE.fullmatch(frase):
                ligada = True
            depois = linha[m.end():m.end() + 90]
            if not (ligada and forca in ("inscrição", "rótulo")):
                if DA_INSCRICAO.search(frase) or _PARA_CONCORRER.match(depois) or (da_secao and _DIZ_PRAZO.search(frase)) or \
                        re.match(r"\s*[:–—-]\s*(?:\w+ ){0,3}?(?:inscri|submiss|envio de pro|applic)", depois):
                    forca = "inscrição"
                else:
                    forca = "rótulo" if _SO_O_ROTULO.fullmatch(frase) else "período" if ligada and not _DE_OUTRA_ETAPA.search(frase) else "solta"
            if ligada and abriu and saida and saida[-1][0] <= d:      # as duas datas de um período são um prazo só: o fim dele
                saida.pop()
            if ligada or not (_COMECA.search(frase) and not _ACABA.search(frase)):
                saida.append((d, forca, inicio if ligada else None))
            abriu = not ligada and not _ACABA.search(frase)
    return saida


def _o_prazo(trechos: list[_Trecho], ultima: date, base: date | None, vigente: Callable[[date], bool]) -> tuple[bool, date | None]:
    """(a inscrição está aberta, o prazo dela). Manda a data da frase da inscrição; sem ela, o rótulo «Prazo»; sem os dois, a data só vale se for
    uma. `ultima`: a última data que a régua do motor aceita na página (o que passa dela é do bloco de notícias)."""
    lidas = [x for t in trechos for x in _datas(t, base) if x[0] <= ultima]
    todas = [(d, forca) for d, forca, _ in lidas]
    da_inscricao = {d for d, forca in todas if forca == "inscrição"}
    if abertas := [d for d in da_inscricao if vigente(d)]:
        return True, max(abertas)
    rotulos, periodos, soltas = ({d for d, forca in todas if forca == x} for x in ("rótulo", "período", "solta"))
    if da_inscricao:                                                  # passou; o «Prazo» de outro ano pode ser a edição nova, e o período sem nome
        # que já começou, a 2ª rodada. O que ainda vai começar é outra etapa, ou entra no dia em que abrir
        correndo = any(forca == "período" and vigente(d) and not (ini and vigente(ini)) for d, forca, ini in lidas)
        return any(vigente(d) and d.year > max(da_inscricao).year for d in rotulos) or correndo, None
    certas: set[date] = rotulos if any(vigente(d) for d in rotulos) else rotulos | periodos | soltas
    return True, next(iter(certas)) if len(certas) == 1 else None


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
    partes = [p for p in map(sem_contador, partes) if p]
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
            corte = sem_contador(corte)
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
                      continuo: Callable[[str], bool] = lambda _t: False, publicado: str | None = None) -> Chamada | None:
    """A chamada que a própria página faz, ou None. `prazo` e `continuo` são as perguntas do motor sobre o texto (a mesma régua do exige_prazo);
    `publicado` é a data que a página declara."""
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
        deste, bloco = trechos, inteiro
    else:
        depois = next((i for i in range(dono + 1, len(trechos)) if trechos[i].nivel <= trechos[dono].nivel), len(trechos))
        deste = trechos[dono:depois]
        bloco = "\n".join(t.texto for t in deste)
    nome, site = trechos[dono].titulo if dono is not None else "", _nome_da_pagina(arvore)
    vigente = lambda d: prazo(f"Inscrições até {d:%d/%m/%Y}") is not None  # noqa: E731
    ultima, quando = aberto(bloco) if fim else None, None
    if ultima:
        aberta, quando = _o_prazo(deste, ultima, date.fromisoformat(publicado) if publicado else None, vigente)
        if not aberta:
            return None
    ano = (quando or ultima or date.min).year if fim else None
    if _fechada(_corrido(_sem_os_outros(deste, nome, ano, aberto), ANTERIORES), nome, ano, vigente) or \
            not _tem_publico(_corrido(deste, SOBRE_A_CASA), site):
        return None
    corrido = re.sub(r"\s+", " ", sem_acento(bloco))
    if not (CHAMADA.search(OUTRO_CONVITE.sub(" ", corrido)) or NOME_DE_EDITAL.search(sem_acento(nome))):
        return None
    if not nome and (frase := _frase_da_chamada(arvore, [x for t in trechos for x in t.linhas])):
        nome = ": ".join(x for x in (site, frase) if x)
    comeco = sem_acento(nome)
    outra = OUTRA_COISA.search(comeco)
    if outra and outra[0].startswith("campanha") and RECEBE_PROJETO.search(OUTRO_CONVITE.sub(" ", corrido)):
        outra = None
    if len(nome.split()) < 2 or NUNCA.search(comeco) or (outra and not NOME_DE_EDITAL.search(comeco)):
        return None
    return Chamada(nome[:300], quando, bloco, ultima if ultima and not quando else None)
