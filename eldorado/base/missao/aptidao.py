"""A aptidão: este edital pode ser disputado pela associação? (22/12/2026, auditoria: o sistema achava, certificava e
validava o edital, e nenhuma parte dele comparava o edital com quem vai se inscrever.)

Régua determinística, sem IA e sem adivinhar: o território, quem pode participar e a natureza da oportunidade, lidos das
certidões e do parecer do Claude no Chrome. Toda resposta leva o motivo com o trecho lido. A classe só ORDENA a tela: nada
é arquivado nem dispensado por ela (R11, R39: a dispensa é só pelo Chrome).

  apta        pode participar pelo que o edital diz
  condicao    pode participar se cumprir a condição apontada (registro em conselho, projeto aprovado em lei, tempo mínimo…)
  conferir    faltam dados, ou o livro ainda não foi lido no Chrome: nunca sai como apta
  mecanismo   fonte permanente por lei (R60): não é edital, é caminho de captação
  nao_apta    o edital é de outro território, de outro tipo de proponente, ou não é apoio a entidade

O método (barreiras separadas da nota, motivos e cuidados à vista, gabarito conferido à mão) segue o projeto aberto
grant-matcher (RendellRich, MIT); nenhum código dele foi copiado.
"""
from __future__ import annotations

import re
import tomllib
from datetime import date
from pathlib import Path
from typing import Any

from .territorio import UF_DE, _municipios, _norm

CLASSES = ("apta", "condicao", "conferir", "mecanismo", "nao_apta")
ROTULO = {"apta": "Pode participar", "condicao": "Pode, com condição", "conferir": "Conferir", "mecanismo": "Fonte permanente",
          "nao_apta": "Não é para a associação"}
NOTA = {"apta": 90, "condicao": 75, "conferir": 55, "mecanismo": 60, "nao_apta": 10}

_ESTADOS = sorted(UF_DE, key=len, reverse=True)
_UF_NOME = {v: k for k, v in UF_DE.items()}
_NACIONAL = re.compile(r"\bnacional\b|\bbrasil\b|todo o pais|todo o territorio|todo o estado brasileiro|qualquer (?:regiao|lugar|estado)|"
                       r"todas as regioes|sem restricao territorial|\bfederal\b|plataforma permanente|\bleis federais\b")
_MUNDO = re.compile(r"\bglobal\b|america latina|internacional|paises elegiveis|qualquer pais|paises em desenvolvimento|"
                    r"\bmundo\b|elegiveis a (?:aod|oda|ajuda)")
_FORA_DO_PAIS = re.compile(r"\bmocambique\b|\bangola\b|\bportugal\b|\blisboa\b|\bcabo verde\b|\bargentina\b|\bmexico\b|\bcolombia\b|"
                           r"\bchile\b|\bperu\b|\bespanha\b|\btimor\b")
_REGIAO = re.compile(r"\bamazonia\b|\bnordeste\b|\bsudeste\b|\bregiao sul\b|^sul\b|^norte\b|\bsemiarido\b")
_CIDADE = re.compile(r"(?:munic[ií]pios?|prefeitura(?: municipal)?|cidade)\s+(?:de|do|da)\s+([A-Za-zÀ-ú][\wÀ-ú'’ ]{2,40})", re.I)
_CIDADE_BARRA = re.compile(r"([A-ZÀ-Ú][\wÀ-ú'’]+(?:\s+(?:d[aeo]s?\s+)?[A-ZÀ-Ú][\wÀ-ú'’]+){0,4})\s*(?:/|\s?[-–]\s?|\()\s*([A-Z]{2})\b")
_SEDE = re.compile(r"(?:resid\w+|reside\w*|domicili\w+|sediad\w+|\bsede\b|sede e cnpj|moram?|morador\w*|constituid\w+|cadastrad\w+|registrad\w+|"
                   r"registro|inscrit\w+)[^.;]{0,90}", re.I)

_OSC = re.compile(r"\boscs?\b|organizac\w+ da sociedade civil|organizac\w+ (?:sociais|sem fins|comunitari)|sem fins (?:lucrativos|economicos)|"
                  r"\bassociac(?:ao|oes)\b|\bongs?\b|\bentidades?\b|terceiro setor|nonprofit|non-profit|pessoas? juridicas?|\bpj\b|"
                  r"instituic\w+ (?:sociais|social|socioassistencia)|organizac\w+ (?:brasileira|filantropic|beneficente|legalmente)")
_OUTRO_PROPONENTE = [
    (re.compile(r"\bicts?\b|\bies\b|instituic\w+ de ensino superior|instituic\w+ de ensino|instituic\w+ de pesquisa|instituicao cientifica"),
     "só instituições de ensino ou pesquisa"),
    (re.compile(r"\bpesquisador\w*|titulo de doutor|\blattes\b|recem.doutor|bolsas?\b[^.]{0,30}pesquisa|\bfap(?:esp|erj|ergs|emig|esc|esq|es|eg|ect)\b|"
                r"\bfundect\b|\bfacepe\b"), "pesquisadores e instituições de pesquisa"),
    (re.compile(r"\bdocentes?\b|\bprofessor(?:es)?\b|\bservidor(?:es)?\b|estudantes? dos cursos|\bremocao\b"), "servidores, professores ou alunos"),
    (re.compile(r"arquitetos?|urbanistas?"), "arquitetos e urbanistas"),
    (re.compile(r"empresas? (?:desenvolvedor|especializad|de base)|fornecedores|startups|micro ?empres"), "empresas"),
    (re.compile(r"pessoas? fisicas?|agentes? culturais|artistas|pessoas com idade|pessoas candidatas|maiores? de 18|idade minima|18 anos"),
     "pessoas físicas ou artistas"),
    (re.compile(r"municipios interessados|consorcios publicos|orgaos? ou entidades? (?:locais )?da administracao"), "órgãos públicos"),
    (re.compile(r"povos indigenas|quilombolas|comunidades tradicionais|agricultor\w* familiar"), "povos e comunidades tradicionais"),
]
_ESPECIFICO = [                                          # vale mesmo quando o edital aceita entidade
    (re.compile(r"\bcatador\w*"), "associações e cooperativas de catadores"),
    (re.compile(r"associac\w+ de pacientes"), "associações de pacientes"),
    (re.compile(r"escolas? de samba"), "escolas de samba e entidades do carnaval da cidade"),
    (re.compile(r"\bso ict\b|apenas ict|exclusivamente ict|\bicts? via fundacao"), "só instituições de pesquisa"),
    (re.compile(r"entidade beneficente com cebas|\bcebas\b"), "entidades com CEBAS"),
]
_NAO_E_APOIO = re.compile(
    r"aquisicao de (?!conhec)|contratacao de empresa|registro de precos|menor preco|prestacao de servico|"
    r"concursos? (?:publico (?:para preencher|nacional unificado)|"
    r"de remocao)|eleicao d[oe]|eleicoes oficiais|\bbuffet\b|quadro de pessoal|networking|pre.?incubacao|programa de incubacao|"
    r"bolsas? estimulo|execucao de obra|servicos de comunicacao digital|atendimento complementar da rede municipal de saude")
_CONDICOES = [
    (re.compile(r"cmdca|conselho municipal dos direitos da crianca|registrada no conselho da crianca"), "registro no Conselho da Criança (CMDCA)"),
    (re.compile(r"\bcmas\b|conselho municipal de assistencia"), "inscrição no Conselho de Assistência Social (CMAS)"),
    (re.compile(r"cmdpi|conselho (?:municipal )?(?:do|da pessoa) idos"), "registro no Conselho da Pessoa Idosa"),
    (re.compile(r"projeto\w*[^.;]{0,25} (?:ja )?aprovado\w*|aprovado (?:e|na|em)[^.;]{0,30}(?:lei|captar|captacao)|projetos? incentivados?"),
     "projeto já aprovado em lei de incentivo"),
    (re.compile(r"candidatura em ingles|em ingles|\bconcept note\b|carta de consulta|\bloi\b|\bgrants?\b"), "proposta em inglês"),
    (re.compile(r"receita (?:media )?anual|acreditacao"), "porte ou acreditação mínima exigida"),
]
_ANOS = re.compile(r"(?:minimo de |minimo |mais de |ha )?(\d{1,2})\s*(?:\+|\([a-z]+\))?\s*(?:ou mais )?anos? (?:de |com )?(?:existencia|atuacao|atividades?|"
                   r"funcionamento|constitui\w+|cnpj|experiencia)|cnpj (?:ativo )?ha (?:mais de )?(\d{1,2}) ano")
_SEM_DINHEIRO = re.compile(r"sem repasse|sem valor (?:financeiro|em dinheiro)|nao e recurso financeiro|cessao (?:gratuita|de uso|de espaco)|pauta gratuita|"
                           r"ocupacao gratuita|apoio nao financeiro|software doado")
_CORTE = re.compile(r"\s+(?:viabiliza|ao|para|no|na|em|por|com|e|que|onde|programa)\b.*$", re.I)


def associacao(raiz: Path | None = None) -> dict[str, Any]:
    p = (raiz or Path(__file__).resolve().parents[3]) / "config/associacao.toml"
    return tomllib.loads(p.read_text(encoding="utf-8"))


def _ufs(original: str, siglas: bool = True) -> set[str]:
    """Os estados nomeados no texto. «Pará» só com o acento ou com «estado do» (a preposição «para» não é estado)."""
    t, achados = _norm(original), set()
    for nome in _ESTADOS:                                 # do nome mais longo ao mais curto: «mato grosso do sul» sai antes
        if nome == "para":
            if re.search(r"\bPará\b|\bPARÁ\b", original) or "estado do para" in t:
                achados.add("PA")
            continue
        if re.search(rf"\b{nome}\b", t):
            achados.add(UF_DE[nome])
            t = re.sub(rf"\b{nome}\b", " ", t)
    if siglas:
        # 24/12/2026: «GO, RS e SP» — a primeira da lista também conta («MS lança edital» não é lista: é o Ministério da Saúde)
        siglas_ = re.findall(r"(?:/|[-–(]\s?|\bem |\bdo |\bde |\be |inclusive |, )([A-Z]{2})\b|^\s*([A-Z]{2})(?=(?:, | e |/)[A-Z]{2}\b)", original)
        achados |= {s for par in siglas_ for s in par if s in _UF_NOME}
    return achados


def _cidade(texto: str) -> tuple[str, str | None] | None:
    """O primeiro município nomeado no texto, conferido na lista do IBGE: (o nome, a UF ou None se o nome existe em várias)."""
    m = _municipios()
    for nome, uf in _CIDADE_BARRA.findall(texto):
        partes = nome.split()
        for i in range(len(partes)):
            if uf in m.get(_norm(" ".join(partes[i:])), []):
                return " ".join(partes[i:]), uf
    for nome in _CIDADE.findall(texto):
        partes = _CORTE.sub("", nome).split()
        for j in range(len(partes), 0, -1):
            ufs = m.get(_norm(" ".join(partes[:j])), [])
            if ufs:
                return " ".join(partes[:j]), ufs[0] if len(ufs) == 1 else None
    return None


def alcance(texto: str, sede_uf: str = "GO", sede_municipio: str = "Goiânia") -> tuple[str, str]:
    """Onde o texto diz que vale: ('aqui' | 'pais' | 'vizinho' | 'fora' | '', o que foi lido)."""
    if not (texto or "").strip():
        return "", ""
    t = _norm(texto)
    if _norm(sede_municipio) in t:
        return "aqui", sede_municipio
    if _NACIONAL.search(re.sub(r"estado brasileiro", "", t)) and not re.search(r"\b(?:rj|sp|rs|pe) - brasil", t):
        return "pais", "todo o Brasil"
    if _MUNDO.search(t):
        return "pais", "internacional, com o Brasil"
    cid = _cidade(texto)
    ufs = _ufs(texto)
    if cid and (cid[1] or not ufs or sede_uf in ufs):
        nome, uf = cid
        if uf == sede_uf or (uf is None and sede_uf in ufs):
            return "vizinho", f"{nome}/{sede_uf}"
        return "fora", f"{nome}/{uf}" if uf else nome
    if sede_uf in ufs:
        return "aqui", _UF_NOME[sede_uf].capitalize().replace("Goias", "Goiás")
    if _FORA_DO_PAIS.search(t):
        return "fora", _FORA_DO_PAIS.search(t).group(0).capitalize()
    if ufs:
        return "fora", ", ".join(sorted(ufs))
    m = _REGIAO.search(t)
    return ("fora", m.group(0).capitalize()) if m else ("", "")


def avaliar(livro: dict[str, Any], itens: dict[str, str | None], motivo_chrome: str | None = None, lido: bool = False,
            hoje: date | None = None, assoc: dict[str, Any] | None = None) -> dict[str, Any]:
    """{classe, barreira, rotulo, nota, motivos[], condicoes[], sem_dinheiro}. `itens` = os valores certificados; `lido` = o Chrome leu
    e confirmou o livro. Sem a leitura do Chrome a classe é, no máximo, «conferir»."""
    a = assoc or associacao()
    uf, mun = a["uf"], a["municipio"]
    v = lambda k: str(itens.get(k) or "")  # noqa: E731
    titulo, terr, req, obj, val = str(livro.get("titulo") or ""), v("Território"), v("Requisitos"), v("Objeto"), v("Valor")
    parecer = str(motivo_chrome or "") if lido else ""
    motivos: list[str] = []

    def sai(classe: str, condicoes: list[str] | None = None, barreira: str = "") -> dict[str, Any]:
        return {"classe": classe, "barreira": barreira, "rotulo": ROTULO[classe], "nota": NOTA[classe], "motivos": motivos, "condicoes": condicoes or [],
                "sem_dinheiro": bool(_SEM_DINHEIRO.search(_norm(" ".join((obj, val, parecer)))))}

    fim = str(livro.get("inscricao_fim") or "")[:10]
    if hoje and fim and fim < hoje.isoformat():
        motivos.append(f"o prazo terminou em {fim[8:10]}/{fim[5:7]}/{fim[:4]}")
        return sai("nao_apta", barreira="prazo terminado")

    # 1. o território: a cláusula de quem participa (R30), o Território certificado (R31), o parecer do Chrome e o título
    onde, dito, contradiz = "", "", ""
    for trecho in _SEDE.findall(req):
        o, d = alcance(trecho, uf, mun)
        if o == "fora":
            onde, dito = o, d
            break
        if o in ("aqui", "pais"):
            onde, dito = o, d
    if onde != "fora":
        ot, dt = alcance(terr, uf, mun)
        op, dp = alcance(parecer, uf, mun)
        op, dp = (op, dp) if op in ("aqui", "pais") else ("", "")   # o parecer cita outros lugares de passagem (o consulado, a sede)
        oi, di = alcance(titulo, uf, mun)
        if ot in ("fora", "vizinho") and op and livro.get("abrangencia") == "nacional" and oi != "fora":
            ot, dt = op, dp                                 # o Chrome leu «nacional»: a cidade citada é só um exemplo do edital
        elif ot == "fora" and oi == "pais" and not lido:
            ot, dt, contradiz = "", "", f"o território lido ({dt}) não combina com o título"
        if ot in ("aqui", "") and oi in ("fora", "vizinho") and not op and onde != "pais" and (ot or livro.get("uf") != uf):
            ot, dt = oi, di                                 # o título nomeia outro lugar
        if ot:
            onde, dito = ot, dt
        elif not onde:
            onde, dito = (op, dp) if op else ("", "") if oi == "fora" and livro.get("uf") == uf else (oi, di)
    if not onde and not contradiz and livro.get("uf") in _UF_NOME and livro.get("uf") != uf and livro.get("abrangencia") not in ("nacional", "internacional"):
        onde, dito = "fora", str(livro["uf"])
    mecanismo = livro.get("tipo_livro") == "mecanismo" or bool(re.search(r"mecanismo permanente", _norm(parecer)))
    if onde == "fora":
        motivos.append(f"vale só para {dito}")
        return sai("nao_apta", barreira="outro território")
    if mecanismo:
        motivos.append("fonte permanente por lei ou programa: entra pelo projeto da associação, sem prazo de edital")
        return sai("mecanismo", _condicoes(req + " " + obj))

    # 2. a natureza e quem pode participar
    base = _norm(" ".join((titulo, req, obj)))
    ruim = _NAO_E_APOIO.search(_norm(" ".join((titulo, obj))))
    if ruim and not (lido and _OSC.search(_norm(req))):
        motivos.append(f"não é apoio a entidade: «{ruim.group(0)}»")
        return sai("nao_apta", barreira="não é apoio a entidade")
    for rx, quem in _ESPECIFICO:
        if rx.search(_norm(titulo + " " + req)):
            motivos.append(f"é para {quem}")
            return sai("nao_apta", barreira="outro tipo de proponente")
    aceita = _OSC.search(_norm(req))
    if not aceita:
        for rx, quem in _OUTRO_PROPONENTE:
            if rx.search(base):
                motivos.append(f"quem participa: {quem}")
                return sai("nao_apta", barreira="outro tipo de proponente")
    else:
        motivos.append(f"aceita «{aceita.group(0)}»")
    if onde:
        motivos.insert(0, f"vale para {dito}")
    cond = _condicoes(" ".join((titulo, req, obj, parecer)))
    frase = _sobre_a_associacao(parecer)                    # o Chrome já disse se serve à associação: a frase dele, inteira
    if frase:
        motivos.append("o Chrome escreveu: «" + frase + "»")
        if _NEGA.search(_norm(frase)):
            return sai("nao_apta", barreira="o Chrome disse que não serve")
        if re.search(r"\bse\b|desde que|precisa|exige|atencao|encaixe|fraco", _norm(frase)):
            cond.insert(0, "a ressalva do Chrome acima")
    if onde == "vizinho":
        cond.insert(0, f"conferir se aceita entidade com sede fora de {dito}")
    if not lido:
        motivos.append("ainda não foi lido no Chrome")
        return sai("conferir", cond)
    if not onde:
        motivos.append(contradiz or "o edital não diz o território")
        return sai("conferir", cond)
    if onde == "vizinho":
        return sai("conferir", cond)
    if not aceita and not frase and "projeto já aprovado em lei de incentivo" not in cond and not _OSC.search(_norm(parecer + " " + obj + " " + titulo)):
        motivos.append("falta ler quem pode participar")
        return sai("conferir", cond)
    return sai("condicao" if cond else "apta", cond)


_NEGA = re.compile(r"nao (?:serve|se enquadra|pode (?:concorrer|participar|se inscrever)|se aplica|atende|e elegivel)|nao pode propor|"
                   r"fora do territorio|entra como parceir")


def _sobre_a_associacao(parecer: str) -> str:
    """A frase do parecer do Chrome que fala da associação (do bairro, comunitária, de Goiânia), como ele escreveu."""
    for frase in re.split(r"(?<=[.;])\s+", parecer):
        if re.search(r"\bassociação\b", frase, re.I):
            return frase.strip()[:300]
    return ""


def _condicoes(texto: str) -> list[str]:
    t = _norm(texto)
    achadas = [nome for rx, nome in _CONDICOES if rx.search(t)]
    anos = [int(a or b) for a, b in _ANOS.findall(t) if (a or b) and int(a or b) < 30]
    if anos:
        achadas.append(f"{max(anos)} ano{'s' if max(anos) > 1 else ''} de existência ou atuação")
    return achadas
