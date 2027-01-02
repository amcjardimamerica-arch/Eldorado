"""As palavras que chamam edital, numa lista só, para todos os motores de busca (02/01/2027, item 4 do parecer dos motores).

Cada motor tem os seus termos e os seus vetos, e cada lista esquecia uma forma: o «concurso de projetos para entidades» era recusado em
quase todos, e o «extrato do edital de chamamento» nos diários de Goiás. Esta lista se soma à de cada motor (canal/motor.py, _passa_lexico):
- chama_edital: o título que chama entidade ou projeto entra, mesmo quando o motor não tem a palavra entre os termos dele;
- sem_falsos_barrados: «extrato», «concurso» e «convocação» barram quando soltos; dentro de «extrato do edital», «concurso de projetos» e
  «convocação para seleção de OSC» são o próprio edital, e o veto lê o título sem elas. Os outros vetos do motor continuam valendo.

Tudo aqui lê o texto sem acento e em minúsculas. Palavra nova entra aqui, nunca num motor só, depois do ensaio nos livros bons e nos descartados.
"""
from __future__ import annotations

import re

# (a expressão foi medida contra os 427 títulos bons e os 9.039 descartados do banco de 31/12: o que chama e quem é chamado precisam estar na
# mesma frase, sem outro chamado no meio — o parecerista, a empresa, a assembleia —, e a inscrição para o curso da entidade não é chamada a ela)
_CHAMA = r"chamamentos?|editais|edital|chamadas?|selecao|credenciamento de (?:entidades|osc|organizac)"
_INSCREVE = r"seleciona\w*|inscric\w+|inscrev\w+|cadastr\w+"
_ENTIDADE = (r"oscs?|oscips?|ongs?(?! news)|organizac(?:ao|oes)[ -](?:da[ -]|de[ -])?(?:sociedade[ -]civil|sociais|nao[ -]governamenta\w+)"
             r"|organizacoes(?! criminosas)"
             r"|entidades|associacoes|(?:a|uma|de|da|por|com|para|seleciona\w*) (?:entidade|associacao)|cooperativas? de catador\w+"
             r"|sem[ -]fins[ -](?:lucrativos|economicos)|terceiro[ -]setor|termos? de (?:fomento|colaboracao)|acordos? de cooperacao"
             r"|(?:projetos?|iniciativas?) (?:soci\w+|cultura\w+|esportiv\w+|ambienta\w+|comunitari\w+)"
             r"|pontos? de cultura|grupos? de cultura|comunidades terapeuticas|coletivos"
             r"|instituicoes(?! (?:de (?:ensino|pesquisa|credito)|financeir|bancari|federa|publicas|cientific|de saude))"
             r"|institu\w+ (?:sociais|filantropic\w+|beneficentes|comunitari\w+|conveniad\w+|de (?:longa permanencia|assistencia|acolhimento))"
             r"|apaes?|santas? casas?|(?:creches?|escolas?|hospita\w+) (?:conveniad\w+|comunitari\w+|filantropic\w+)|clubes? (?:de servico|esportivos?)")
# quem está sendo chamado é outro: a pessoa, a empresa ou os sócios
_OUTRO = (r"(?:pareceristas?|bachare\w+|leiloeir\w+|peritos?|estagiari\w+|assembleia"
          r"|(?:contratacao|credenciamento|selecao|cadastro) de (?:empresas?|pessoa\w*|profissiona\w+|professor\w*|instrutor\w*|medic\w+))\b")
_AULA = r"(?:cursos?|oficinas?|palestras?|webinars?|seminarios?|encontros?)\b"
_JA_FOI = r"(?:selecionad\w+|aprovad\w+|vencedor\w+|apoiad\w+|contemplad\w+)\b"
CHAMADA_A_ENTIDADES = re.compile(
    rf"\b(?!{_OUTRO})(?:{_CHAMA})\b(?:(?!\b{_OUTRO}).){{0,400}}?\b(?:{_ENTIDADE})\b"
    rf"|\b(?:{_INSCREVE})\b(?:(?!\b(?:{_OUTRO}|{_AULA})).){{0,400}}?\b(?:{_ENTIDADE})\b"
    rf"|\b(?:{_ENTIDADE})\b(?:(?!\b(?:{_OUTRO}|{_AULA}|{_JA_FOI})).){{0,120}}?\b(?:{_CHAMA}|{_INSCREVE})\b", re.S)
# a chamada de projetos ou de fomento, sem citar entidade: o edital e o dinheiro (ou o verbo de quem apoia) na mesma frase
_EDITAL = r"editais|edital|chamamentos?|chamadas? publicas?|chamadas? de projetos|inscric\w+|selecao publica"
_FOMENTO = (r"pnab|aldir blanc|lei (?:\w+ )?de incentivo|patrocinios?|subvenc\w+|fomento (?:cultura\w*|a|ao|aos|as|para|de)"
            r"|edital de premiacao|premiacao (?:d[aeo]s? )?(?:cultura\w*|mestres|grupos|pontos|coletivos|iniciativas|projetos|pnab)"
            r"|fundos? (?:\w+ ){0,5}?(?:idos[oa]s?|infancia|crianca)|fia|tecnologias? socia\w+|edital de apoio|apoio a projetos"
            r"|(?:selecao|financiamento|chamada publica) de (?:projetos|propostas|iniciativas)"
            r"|(?:seleciona|financia|apoia)\w* (?:\w+ )?(?:projetos|iniciativas)")
CHAMADA_DE_FOMENTO = re.compile(rf"\b(?=(?:{_EDITAL})\b)(?:(?!\b(?:{_OUTRO}|{_AULA})).){{0,120}}?\b(?:{_FOMENTO})\b"
                                rf"|\b(?:{_FOMENTO})\b(?:(?!\b(?:{_OUTRO}|{_AULA}|{_JA_FOI})).){{0,80}}?\b(?:editais|edital|chamamentos?)\b", re.S)


def chama_entidades_ou_projetos(titulo: str) -> bool:
    return bool(CHAMADA_A_ENTIDADES.search(titulo) or CHAMADA_DE_FOMENTO.search(titulo))


# 02/01/2027: o que as duas expressões acima não pegam. O chamamento público, mesmo sem dizer a quem, menos o de compra, de imóvel e de prestador
_COMPRA = (r"(?:agricultura familiar|generos alimenticios|alimentacao escolar|pnae|aquisicao|compra|fornec\w+|locacao|imove\w+|permissao de uso|leilo\w+"
           r"|ambulantes|feirantes|expositores|quiosques|barracas|empresas?|medic\w+|clinicas?|laborator\w+|hospita\w+|profissiona\w+|professor\w*"
           r"|peritos?|estagiari\w+|pessoas? (?:fisicas?|juridicas?)|prestador\w*|servicos? (?:de|medic\w+)|concursad\w+|candidat\w+|aprovad\w+"
           r"|credenciamento|contratacao)\b")
_NAO_E_A_ENTIDADE = (r"(?:elei\w+|assembleia\w*|conselh\w+|conferencia\w*|reuni\w+|audiencia\w*|posse|cursos?|capacitac\w+|selecionad\w+|habilitad\w+"
                     r"|aprovad\w+|classificad\w+|vencedor\w+|contemplad\w+)\b")
_OSC = (r"(?:oscs?|ongs?|organizac(?:ao|oes)(?: da sociedade civil| sociais| sem fins\w*| nao governamenta\w+)?|entidades|associac(?:ao|oes)"
        r"|instituicoes sem fins\w*)\b")
# o fundo da cultura dito pelo nome, com uma palavra de quem chama na mesma frase
_CULTURA = r"(?:pnab|aldir blanc|cultura viva|pontos e pontoes)"
_ABRE = r"(?:edital|editais|chamamentos?|chamadas?|selecao|inscric\w+|premios?|premiacao|fomento|credenciamento)"
# o concurso de projeto de arquitetura ou de estudante é outra coisa
_PROJETOS = r"(?P<o>projetos|propostas|iniciativas)\b(?! (?:de |para )?(?:arquitet|engenhari|urban|paisag|decorac|academic|cientific|pesquisa|lei\b))"
CONCURSO_DE_PROJETOS = re.compile(rf"\bconcursos? (?:publicos? |nacional |estadual |municipal )?(?:de|para (?:a )?selecao de) {_PROJETOS}")
EXTRATO_DO_EDITAL = re.compile(r"\bextratos? (?:de |do |da )?(?:publicacao (?:de |do |da )?)?(?=(?:aviso d[eo] )?(?:edital|chamamento|chamada publica)\b)")
CONVOCA_A_SELECAO = re.compile(
    rf"\bconvocac(?:ao|oes) (?:publica )?(?:para |de |d[ao]s? )(?:a )?(?=(?:selecao|chamamento|apresentacao|apresentar|envio|{_OSC})"
    rf"(?:(?!\b{_NAO_E_A_ENTIDADE}).)*$)(?=.{{0,120}}\b(?:{_OSC}|projetos|propostas))", re.S)
CHAMA_EDITAL = re.compile(
    rf"\bchamamentos? publicos?\b(?!.*\b{_COMPRA})"
    rf"|\b(?:apoia|apoiam|apoiara|financia|financiam|financiara|seleciona|selecionam|selecionara) (?:ate \d+ )?(?:novas? )?"
    rf"(?:{_OSC}|projetos (?:sociais|comunitarios|socioambientais|de (?:organizac\w+|oscs?|ongs?|entidades|associac\w+)))"
    rf"|\b{_ABRE}\b(?:(?!\b(?:{_OUTRO}|{_AULA}|{_JA_FOI})).){{0,120}}?\b{_CULTURA}\b"
    rf"|\b{_CULTURA}\b(?:(?!\b(?:{_OUTRO}|{_AULA}|{_JA_FOI})).){{0,80}}?\b{_ABRE}\b", re.S)

# a lista inteira num texto só: quando ela muda, as páginas já lidas são lidas de novo uma vez (canal/motor.py, _regra_da_fonte)
EXPRESSOES = "|".join(x.pattern for x in (CHAMADA_A_ENTIDADES, CHAMADA_DE_FOMENTO, CHAMA_EDITAL, CONCURSO_DE_PROJETOS, CONVOCA_A_SELECAO, EXTRATO_DO_EDITAL))


def chama_edital(titulo: str) -> bool:
    """O título (sem acento) chama entidade, projeto de fomento ou chamamento público: entra em qualquer motor de busca."""
    return bool(chama_entidades_ou_projetos(titulo) or CHAMA_EDITAL.search(titulo) or CONCURSO_DE_PROJETOS.search(titulo)
                or CONVOCA_A_SELECAO.search(titulo))


def sem_falsos_barrados(titulo: str) -> str:
    """O título como os vetos o leem: sem a palavra que só barra quando está solta."""
    t = CONCURSO_DE_PROJETOS.sub(lambda m: f"selecao de {m['o']}", titulo)
    t = EXTRATO_DO_EDITAL.sub("", t)
    return CONVOCA_A_SELECAO.sub("", t)
