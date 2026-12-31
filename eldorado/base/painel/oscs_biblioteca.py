"""R106 (titular, 29/12/2026): «O banco de dados está completo com todos planos de tabalho aprovados compactados? / Veja se a biblioteca tem material de
estudo completo para que nas proximas emendas e prestações de contas seja tido um histórico para tomada de deciões pelo sistema».

A biblioteca dos planos de trabalho: cada plano aprovado, inteiro (objeto, justificativa, metas, etapas, itens com preço, cronograma, pareceres, aditivos
e prestação de contas), e o que o conjunto ensina. O estudo é refeito a cada publicação, dos próprios planos: entrou plano ou decisão nova, a conta muda
sozinha. Os planos ficam em `verificacao/oscs/planos-<esfera>-*.json.gz` (a leitura mais nova de cada esfera vale) e o que o Eldorado lê depois entra por
`planos-novos.json.gz`. É o que aconteceu com outras entidades: nunca a chance de uma associação específica, e a amostra vem sempre junto."""

from __future__ import annotations

import gzip
import json
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from datetime import date
from itertools import product
from pathlib import Path
from statistics import median
from typing import Any

# o que nunca vai ao site, nem dentro de um parecer: número de CPF (inteiro ou pela metade), telefone, e-mail, RG e conta
PESSOAL = re.compile(
    r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\bCPF\b[^.;\n]{0,12}[\dX*]{3}[.\dX*]{3,}|[\w.+-]+@[\w-]+\.\w|\(\d{2}\)\s?9?\d{4}[- .]?\d{4}|"
    r"\b(?:RG|c[ée]dula|conta corrente|ag[êe]ncia)\b\W{0,3}(?:n\w?[º°.]*)?\W{0,3}\d[\d.-]{4,}", re.I)
PASTA = Path("verificacao/oscs")
NOVOS = "planos-novos.json.gz"
DESDE = 2016  # a Lei 13.019/2014 vale para a União desde 23/01/2016: os tempos e as idas e vindas de antes não ensinam o rito de hoje
MINIMO = 8  # menos do que isto não vira porcentagem de um grupo
POR_ARQUIVO = 60
FAIXAS = ((100_000, "até R$ 100 mil"), (300_000, "de R$ 100 mil a R$ 300 mil"), (1_000_000, "de R$ 300 mil a R$ 1 milhão"), (float("inf"), "acima de R$ 1 milhão"))
# o que os pareceres mais apontam. A ordem não importa: um parecer pode ter vários motivos
MOTIVOS: tuple[tuple[str, str, str, str], ...] = (
    ("preco", "Preço sem prova", r"cota[çc](?:ão|ões)|pesquisas? de pre[çc]o|or[çc]amentos?\b.{0,60}(?:fornecedor|tr[êe]s|03|3 )|(?:tr[êe]s|\b0?3)\b[^.]{0,20}or[çc]amentos|(?:acima|superior\w*|maior\w*|compat\w+)[^.]{0,30}(?:valor|pre[çc]o)\w*[^.]{0,12}(?:de|do) mercado|sobrepre[çc]o",
     "Junte três cotações por item, ou outra prova de preço aceita, já no primeiro envio."),
    ("item", "Item mal descrito ou sem memória de cálculo", r"mem[óo]ria de c[áa]lculo|detalh\w+.{0,60}(?:item|itens|despesa|custo|plano de aplica)|especifica[çc](?:ão|ões).{0,40}(?:item|itens|equipamento|t[ée]cnica)|descri[çc]ão.{0,30}(?:item|itens|gen[ée]rica)|desmembr",
     "Descreva cada item com unidade, quantidade, período e a conta que leva ao valor."),
    ("meta", "Meta sem indicador ou etapa mal montada", r"\bmetas?\b.{0,80}(?:indicador|quantific|mensur|aferi|detalh|adequ|ajust|corrig|reescrev|incluir)|indicador(?:es)?.{0,60}(?:meta|aferi|resultado)|cronograma f[íi]sico.{0,60}(?:ajust|adequ|corrig|detalh)",
     "Escreva a meta com número, unidade e a prova que vai mostrar que foi cumprida."),
    ("prazo", "Prazo ou cronograma incompatível", r"(?:cronograma|vig[êe]ncia|data de (?:in[íi]cio|t[ée]rmino)|prazo de execu[çc]ão).{0,80}(?:ajust|adequ|corrig|incompat|alter|atualiz|rever|exig[íi]v|insuficien)|cronograma de desembolso.{0,60}(?:ajust|adequ|corrig)",
     "Comece a contar a execução depois da data provável do repasse e deixe folga antes do fim da vigência."),
    ("documento", "Documento ou certidão que faltou", r"(?:certid(?:ão|ões)|estatuto|ata de elei|declara[çc](?:ão|ões)|documenta[çc]ão|documentos?).{0,80}(?:pend[êe]n|ausen|falt|vencid|n[ãa]o (?:foi|foram|consta|apresent)|anexar|encaminh|inserir|apresentar|enviar|regulariz)|(?:anexar|apresentar|inserir|encaminhar).{0,60}(?:certid|estatuto|ata\b|declara[çc]|documento)",
     "Confira certidões, estatuto, ata e declarações no dia do envio, e de novo na véspera da assinatura."),
    ("capacidade", "Capacidade técnica não provada", r"capacidade (?:t[ée]cnica|operacional|gerencial)[^.]{0,90}(?:comprov|demonstr|atest|insuficien|n[ãa]o)|(?:comprov|atest)\w*.{0,50}(?:capacidade|experi[êe]ncia pr[ée]via)|experi[êe]ncia pr[ée]via.{0,60}(?:comprov|demonstr|insuficien)",
     "Junte atestados, contratos e relatórios de projeto parecido, com data e tamanho do público."),
    ("justificativa", "Justificativa fraca ou fora do programa", r"justificativa.{0,80}(?:insuficien|complement|detalh|melhor|refor[çc]|gen[ée]rica|adequ|ajust|reformul)|(?:n[ãa]o (?:se )?(?:enquadr|alinh|aten)\w*|incompat[íi]v\w+|em desacordo|diverg\w+).{0,80}(?:programa|objetivo|a[çc]ão or[çc]ament|diretriz|finalidade)|\bnexo\b",
     "Ligue o problema do público ao objetivo do programa que paga, com dado e fonte."),
    ("objeto", "Objeto vago ou diferente entre as partes do plano", r"objeto.{0,80}(?:gen[ée]ric|vago|reformul|adequ|ajust|corrig|diverg|clar|reescrev|espec[íi]fic)",
     "Escreva o objeto em uma frase, igual em todos os campos e no termo."),
    ("vedada", "Despesa que não pode", r"vedad[ao]|n[ãa]o (?:[ée]|s[ãa]o|poder[ãa]o? ser) (?:permitid|eleg[íi]v|admitid|financi[áa]v)|despesas? (?:ineleg|indevid)|taxa de administra[çc]|inelegív",
     "Tire do plano o que a lei e o programa não pagam, antes de enviar."),
    ("contrapartida", "Contrapartida", r"contrapartida.{0,80}(?:comprov|ajust|adequ|corrig|incluir|exced|insuficien|recalcul|declara[çc])",
     "Só ofereça contrapartida exigida, e com declaração de onde ela vem."),
    ("equipe", "Equipe e salários", r"composi[çc]ão da equipe|(?:recursos humanos|sal[áa]rios?|remunera[çc]ão d|cargos? |encargos (?:sociais|trabalhist)).{0,80}(?:detalh|compat|justific|ajust|comprov|adequ|carga hor[áa]ria|incluir|discrimin)|carga hor[áa]ria",
     "Mostre cargo, carga horária, salário compatível com o da região e os encargos."),
    ("execucao", "Falta prova da execução nas contas", r"(?:comprova[çc]ão|comprovar|evid[êe]ncia|registros? fotogr[áa]fic|lista de presen[çc]a|fotos?).{0,80}(?:execu|cumpriment|meta|realiza|objeto|atividade)|n[ãa]o (?:foi|foram|restou|ficou) comprovad",
     "Guarde desde o primeiro dia fotos datadas, listas de presença e relatório por meta."),
    ("gasto", "Pagamento irregular ou sem nota nas contas", r"\bglosa|nota(?:s)? fisca(?:l|is).{0,80}(?:ausen|falt|n[ãa]o|diverg|ileg[íi]v)|extrato.{0,50}(?:ausen|falt|n[ãa]o|apresent)|pagamento.{0,60}(?:fora da vig|em desacordo|indevid|sem )|(?<!sem )dano ao er[áa]rio|impugna|d[ée]bito apurado|concilia[çc]ão banc",
     "Pague só dentro da vigência, por transferência, com nota que cite o termo, e confira o extrato todo mês."),
    ("saldo", "Saldo ou rendimento não devolvido", r"(?:devolver|restituir|recolher|ressarcir)\b.{0,80}(?:saldo|rendimento|recurso|valor)|(?:saldo|rendimento)s?.{0,80}(?:n[ãa]o (?:foi|foram)|a (?:devolver|restituir|recolher)|pendent)|devolu[çc]ão.{0,60}(?:pendent|n[ãa]o (?:foi|houve|ocorreu)|solicit)",
     "Devolva o saldo e os rendimentos em 30 dias do fim e guarde o comprovante."),
)
_MOTIVOS = tuple((k, re.compile(rx, re.I | re.S)) for k, _, rx, _ in MOTIVOS)
SEM = "[retirado]"
# em que natureza de despesa a tela resume a compra
RESULTADO = {
    "aprovada": "contas aprovadas",
    "ressalvas": "aprovadas com ressalvas",
    "rejeitada": "contas rejeitadas",
    "inadimplente": "inadimplente",
    "concluida": "encerradas, sem o resultado na fonte",
    "analise": "contas em análise",
    "aguarda": "falta prestar contas",
    "execucao": "em execução",
    "cancelado": "anulado, cancelado ou rescindido",
}
DECIDIDAS = ("aprovada", "ressalvas", "rejeitada", "inadimplente")


def ler(raiz: Path = Path("."), com_novos: bool = True) -> dict[str, Any]:
    """Os planos de todas as esferas numa lista só; o plano lido de novo depois substitui o antigo."""
    d: dict[str, Any] = {"planos": [], "situacoes": [], "naturezas": [], "fontes": [], "lido_em": None}
    por: dict[tuple[str, str], dict[str, Any]] = {}
    arqs = []
    for esf in "femgp":  # p: os projetos do Pronon, do Pronas e da Lei da Reciclagem, do módulo novo do Transferegov (R116)
        arqs += sorted((raiz / PASTA).glob(f"planos-{esf}-*.json.gz"))[-1:]
    if com_novos and (raiz / PASTA / NOVOS).is_file():
        arqs.append(raiz / PASTA / NOVOS)
    for f in arqs:
        x = json.loads(gzip.decompress(f.read_bytes()))
        si, na = (_indices(d[k], x.get(k) or []) for k in ("situacoes", "naturezas"))
        for p in x["planos"]:
            p["e"] = p.get("e") or x["esfera"]
            p["h"] = [[a, si[b]] for a, b in p.get("h") or []]
            for i in p.get("it") or []:
                i[1] = na[i[1]]
            if velho := por.get((p["e"], p["id"])):  # o parecer e o valor aprovado nas contas não vêm nas tabelas da semana
                p = {**{k: velho[k] for k in ("pa",) if k in velho}, **p}
                if p.get("ct"):
                    p["ct"] = {**{k: v for k, v in (velho.get("ct") or {}).items() if k in ("imp", "apr", "ob", "ex")}, **p["ct"]}
            por[(p["e"], p["id"])] = p
        if x.get("fonte") and x["fonte"] not in d["fontes"]:
            d["fontes"].append(x["fonte"])
        d["lido_em"] = max(str(d["lido_em"] or ""), str(x.get("lido_em") or "")) or None
    d["planos"] = list(por.values())
    return d


def _indices(soma: list[str], novos: list[str]) -> list[int]:
    for s in novos:
        if s not in soma:
            soma.append(s)
    return [soma.index(s) for s in novos]


def dias(a: str, b: str) -> int | None:
    try:
        n = (date.fromisoformat(b) - date.fromisoformat(a)).days
    except ValueError:
        return None
    return n if n >= 0 else None


PEDE = re.compile(
    r"solicit|ajust|corrig|corre[çc]|complement|pend[êe]nc|dilig[êe]nc|sanar|saneam|reprov|rejei|indefer|impediment|n[ãa]o atend|desfavor|adequ|esclare[çc]|insuficien|ausen|"
    r"falt(?:a|ou|am)|deve(?:r[áa])? |necess[áa]ri|inserir|anexar|apresentar|encaminhar|incluir|excluir|retirar|glos|impugn|devol|ressalva|irregular|n[ãa]o (?:foi|foram|consta|houve|h[áa]|[ée] poss)", re.I)
APROVA = re.compile(r"(?<!n[ãa]o )(?:favor[áa]vel|aprova[çc]ão|aprovad[ao]|n[ãa]o obje[çc]|de acordo|apt[ao] )", re.I)
NEGA = re.compile(r"reprov|rejei|indefer|desfavor|em dilig[êe]nc|em complementa|para (?:ajuste|corre[çc]|complementa)|solicit(?:a-se|amos|o )", re.I)
CONCLUI = re.compile(
    r"conclus[ãa]o\W{0,6}(?:n[ãa]o obje|favor|aprov)|(?:somos|manifest\w+|opin\w+|parecer)[^.]{0,60}\bfavor[áa]ve|"
    r"(?:proposta|plano de trabalho|pleito)[^.]{0,40}\b(?:est[áa]|foi|encontra-se|considerad\w)\W{1,3}aprovad", re.I)
COBRA = re.compile(r"solicit(?:a-se|amos|o\b)|ajustar|corrigir|complementar|pendent|sanar|falt(?:a|ou|am)\b|ressalva|glos|impugn|devolver|irregular", re.I)


DAS_CONTAS = ("execucao", "gasto", "saldo")


def motivos(texto: str, tipo: str = "", resultado: str = "") -> list[str]:
    """O que o parecer cobrou. O que pede ou nega é lido inteiro; o que aprova cita a lei e a lista de conferência, então só contam as frases que cobram algo.
    O pedido de ajuste do plano é escrito pela entidade: não é cobrança de ninguém."""
    t, contas = texto or "", "contas" in tipo
    if "ajuste" in tipo:
        return []
    frases = re.split(r"(?<=[.;:!?])\s+|\n", t)
    r = resultado.lower()
    if ("favor" in r and "desfavor" not in r) or CONCLUI.search(t):
        lido = "\n".join(f for f in frases if COBRA.search(f))
    elif NEGA.search(t) or not APROVA.search(t):
        lido = t if PEDE.search(t) else ""
    else:
        lido = "\n".join(f for f in frases if PEDE.search(f))
    return [k for k, rx in _MOTIVOS if (contas or k not in DAS_CONTAS) and rx.search(lido)]


def fatos(p: dict[str, Any], sit: list[str]) -> dict[str, Any]:
    """O que o estudo usa de cada plano: os tempos, as idas e vindas e como as contas terminaram."""
    h = [(a, sit[b]) for a, b in p.get("h") or []]
    nomes = [s for _, s in h]
    ct = p.get("ct") or {}
    primeiro: Callable[..., str] = lambda *q: next((a for a, s in h if s in q), "")  # noqa: E731
    aprov = primeiro("PLANO_TRABALHO_APROVADO")
    f: dict[str, Any] = {
        "aprovado": bool(p.get("ap")),
        "voltas": sum(s in ("PROPOSTA_EM_COMPLEMENTACAO", "PLANO_TRABALHO_EM_COMPLEMENTACAO") for s in nomes),
        "voltas_contas": nomes.count("PRESTACAO_CONTAS_EM_COMPLEMENTACAO"),
        "ate_aprovar": dias(p.get("d") or "", aprov) if aprov else None,
        "ate_pagar": dias(ct["as"], p["ds"][0][0]) if ct.get("as") and p.get("ds") else None,
        "aditivos": len(p.get("ta") or []) + int(ct.get("np") or 0),
        "prorrogou": bool(ct.get("np")) or any("ig" in t[1] and "ncia" in t[1] for t in p.get("ta") or []),
        "contas": contas(nomes, ct),
    }
    env, fim = primeiro("PRESTACAO_CONTAS_ENVIADA_ANALISE"), ""
    if f["contas"] in ("aprovada", "ressalvas", "rejeitada", "concluida"):
        fim = next((a for a, s in reversed(h) if s.startswith("PRESTACAO_CONTAS_") and s.split("CONTAS_")[1] in ("APROVADA", "APROVADA_COM_RESSALVAS", "REJEITADA", "CONCLUIDA")), "")
        f["ate_decidir"] = dias(env, fim) if env else None
    if env and ct.get("lc"):
        f["no_prazo"] = env <= ct["lc"]
    v = (ct.get("v") or p.get("v") or [0, 0])[1] or 0
    f["valor"] = v
    pago = (ct.get("v") or [0] * 5)[4]
    if ct.get("dv") and pago:
        f["devolvido"] = round(min(100.0, 100 * ct["dv"] / pago), 1)
    if p.get("ct") and p.get("vg") and ct.get("vg"):
        n = dias(ct["vg"][0], ct["vg"][2] or ct["vg"][1])
        f["meses"] = round(n / 30.4) if n else None
    return f


def contas(nomes: list[str], ct: dict[str, Any]) -> str:
    s = str(ct.get("s") or "")
    if not ct:
        return ""
    if "Rejeitada" in s or "PRESTACAO_CONTAS_REJEITADA" in nomes[-3:]:
        return "rejeitada"
    if ct.get("imp"):  # o órgão registrou valor impugnado na conclusão das contas
        return "rejeitada" if ct["imp"] >= 0.5 * (ct.get("apr") or 0) else "ressalvas"
    if s == "Inadimplente":
        return "inadimplente"
    if re.search("Anulad|Cancelad|Rescindid", s):
        return "cancelado"
    if "Conclu" in s or "Aprovada" in s:
        ult = next((n for n in reversed(nomes) if n in ("PRESTACAO_CONTAS_REJEITADA", "PRESTACAO_CONTAS_APROVADA_COM_RESSALVAS", "PRESTACAO_CONTAS_APROVADA")), "")
        if "Ressalvas" in s or ult.endswith("RESSALVAS"):
            return "ressalvas"
        if ult.endswith("REJEITADA"):
            return "rejeitada"
        return "aprovada" if ult or "Aprovada" in s or ct.get("apr") else "concluida"
    if "Aguardando" in s:
        return "aguarda"
    if "Contas" in s:
        return "analise"
    return "execucao" if s else ""


def _faixa(v: float) -> str:
    return next(n for lim, n in FAIXAS if v <= lim)


def _meio(v: Iterable[Any]) -> list[int] | None:
    """A mediana, o quarto mais rápido e o mais lento."""
    x = sorted(n for n in v if n is not None)
    if len(x) < MINIMO:
        return None
    return [round(median(x)), round(x[len(x) // 4]), round(x[(3 * len(x)) // 4]), len(x)]


def _parte(s: Iterable[Any]) -> list[int] | None:
    """[quantos, de quantos]: a tela mostra a porcentagem com a amostra ao lado."""
    x = [bool(b) for b in s if b is not None]
    return [sum(x), len(x)] if len(x) >= MINIMO else None


def resumo(ps: list[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, Any]:
    """O quadro de um grupo. Os tempos e as voltas só contam de 2016 em diante; as contas, de todos os anos, porque demoram anos para ser decididas."""
    novos = [(p, f) for p, f in ps if p["a"] >= DESDE]
    fim = [(p, f) for p, f in novos if f["aprovado"] or re.search("Rejeitad|Eliminada", p.get("sp") or "")]
    ap = [(p, f) for p, f in novos if f["aprovado"]]
    dec = [(p, f) for p, f in ps if f["contas"] in DECIDIDAS]
    r: dict[str, Any] = {
        "n": len(ps),
        "planos": sum(f["aprovado"] for _, f in ps),
        "valor": _meio(f["valor"] for _, f in ap if f["valor"]),
        "aprovacao": _parte(f["aprovado"] for _, f in fim),
        "ate_aprovar": _meio(f["ate_aprovar"] for _, f in ap),
        "voltou": _parte(f["voltas"] > 0 for _, f in ap),
        "voltas": _meio(f["voltas"] for _, f in ap if f["voltas"]),
        "ate_pagar": _meio(f["ate_pagar"] for _, f in ap),
        "meses": _meio(f.get("meses") for _, f in ap),
        "prorrogou": _parte(f["prorrogou"] for p, f in ap if p.get("ct")),
        "contas": dict(Counter(f["contas"] for _, f in ps if f["contas"])),
        "problema": _parte(f["contas"] in ("rejeitada", "inadimplente") for _, f in dec),
        "problema_novo": _parte(f["contas"] in ("rejeitada", "inadimplente") for p, f in dec if p["a"] >= DESDE),
        "contas_voltou": _parte(f["voltas_contas"] > 0 for _, f in dec if _["a"] >= DESDE),
        "ate_decidir": _meio(f.get("ate_decidir") for _, f in ps),
        "no_prazo": _parte(f.get("no_prazo") for _, f in novos),
        "devolveu": _parte(f.get("devolvido", 0) > 0 for _, f in dec if _["a"] >= DESDE),
        "metas": _meio(len(p["mt"]) for p, _ in ap if p.get("mt")),
        "itens": _meio(len(p["it"]) for p, _ in ap if p.get("it")),
    }
    r["motivos"], r["com_parecer"] = _cobrados(novos, contas=False)
    if r["com_parecer"] < MINIMO:
        del r["motivos"], r["com_parecer"]
    return {k: v for k, v in r.items() if v not in (None, {}, [])}


def _cobrados(ps: list[tuple[dict[str, Any], dict[str, Any]]], contas: bool) -> tuple[list[list[Any]], int]:
    """Em quantos planos cada motivo foi cobrado, e quantos têm parecer escrito: os do plano separados dos das contas."""
    mot: Counter[str] = Counter()
    com = 0
    for p, _ in ps:
        v = [x for x in p.get("pa") or [] if ("contas" in x[1]) == contas and "ajuste" not in x[1]]
        com += bool(v)
        mot.update({m for x in v for m in x[4]})
    return [[k, n] for k, n in mot.most_common()], com


def fatores(ps: list[tuple[dict[str, Any], dict[str, Any]]]) -> list[dict[str, Any]]:
    """O que separa as contas que deram problema das que passaram: a parte com problema em cada grupo, com a amostra. Só conta o que foi decidido."""
    dec = [(p, f, f["contas"] in ("rejeitada", "inadimplente")) for p, f in ps if f["contas"] in DECIDIDAS]
    primeira: dict[str, str] = {}
    for p, _, _ in sorted(dec, key=lambda x: (x[0].get("ct") or {}).get("as") or "9"):
        primeira.setdefault(p["c"], p["id"])
    quadros: list[tuple[str, Callable[[dict[str, Any], dict[str, Any]], str | None]]] = [
        ("Quando foi assinado", lambda p, f: "até 2015, regra antiga" if p["a"] < DESDE else "de 2016 em diante, lei atual"),
        ("Valor do repasse", lambda p, f: _faixa(f["valor"]) if f["valor"] else None),
        ("Prazo das contas", lambda p, f: None if f.get("no_prazo") is None else "enviou no prazo" if f["no_prazo"] else "enviou depois do prazo"),
        ("Experiência da entidade", lambda p, f: "primeira parceria com a União" if primeira[p["c"]] == p["id"] else "já teve outra"),
        ("O que o plano faz", lambda p, f: _tipo(p)),
    ]
    saida = []
    for nome, qual in quadros:
        g: dict[str, list[bool]] = defaultdict(list)
        for p, f, ruim in dec:
            k = qual(p, f)
            if k:
                g[k].append(ruim)
        linhas = [[k, sum(v), len(v)] for k, v in g.items() if len(v) >= MINIMO]
        if len(linhas) > 1:
            saida.append({"nome": nome, "linhas": sorted(linhas, key=lambda x: -x[1] / x[2])})
    return saida


EVENTO = re.compile(r"evento|festival|festa|show|congresso|semin[áa]rio|carnaval|feira|torneio|campeonato|encontro|romaria|exposi", re.I)
OBRA = re.compile(r"constru[çc]|reforma|amplia[çc]|obra\b|edifica", re.I)
COMPRA = re.compile(r"aquisi[çc]|equipa|compra de|ve[íi]culo", re.I)


TIPOS = ["serviço, curso ou atendimento", "compra de equipamento", "obra ou reforma", "evento"]
VIA = ("edital ou escolha do órgão", "emenda parlamentar")


def _tipo(p: dict[str, Any]) -> str:
    o = p.get("ob") or ""
    return "obra ou reforma" if OBRA.search(o) else "compra de equipamento" if COMPRA.search(o) else "evento" if EVENTO.search(o) else "serviço, curso ou atendimento"


def curto(orgao: str) -> str:
    """O ministério com o nome de gente; os que mudaram de nome ficam juntos no de hoje."""
    o = re.sub(r"\s+", " ", orgao or "").strip().lower()
    for rx, n in (("sa[úu]de", "Saúde"), ("cultura", "Cultura"), ("esporte", "Esporte"), ("turismo", "Turismo"), ("desenvolvimento.*social|cidadania.*assist|assist[êe]ncia social|minist[ée]rio da cidadania", "Desenvolvimento e Assistência Social"),
                  ("direitos humanos|mulher.*fam|igualdade", "Direitos Humanos"), ("mulher", "Mulheres"), ("trabalho", "Trabalho"), ("agr[áa]rio", "Desenvolvimento Agrário"), ("agricultura", "Agricultura"),
                  ("justi[çc]a", "Justiça"), ("ci[êe]ncia", "Ciência e Tecnologia"), ("meio ambiente", "Meio Ambiente"), ("educa", "Educação"), ("cidades|integra[çc]", "Cidades e Integração"), ("presid", "Presidência da República"),
                  ("comunica", "Comunicações"), ("ind[íi]gena", "Povos Indígenas"), ("ind[úu]stria", "Indústria e Comércio")):
        if re.search(rx, o):
            return n
    return re.sub(r"^minist[ée]rio d[aeo]s? ", "", o).capitalize() or "Outro"


def precos(ps: list[dict[str, Any]], nat: list[str]) -> list[list[Any]]:
    """Cada item aprovado de 2016 em diante: o que é, a natureza, a quantidade, o preço de cada um, o ano e o plano. A busca da tela trabalha sobre isto."""
    return [[i[0][:140], i[1], i[2], i[3], p["a"], p["id"]] for p in ps if p.get("ap") and p["a"] >= DESDE for i in p.get("it") or [] if i[3] and i[0]]


def emendas(b: dict[str, Any], hoje: int) -> dict[str, Any]:
    """Por esfera e ano: quantas emendas a entidades foram pagas, quanto demoraram e quantas mudaram de destino no caminho."""
    saida: dict[str, Any] = {}
    for esf, d in b.items():
        for ano, v in sorted(d["anos"].items()):
            q = [x for x in v if any(p[2] == "o" for p in x.get("lei") or []) or any(p[3] == "o" for k in ("em", "pg") for p in x.get(k) or [])]
            if not q:
                continue
            pg = [x for x in q if any(p[3] == "o" for p in x.get("pg") or [])]
            mes = Counter(int(p[0][5:7]) for x in pg for p in x["pg"] if p[3] == "o" and len(str(p[0])) == 10)
            tempo = [dias(f"{ano}-01-01", min(p[0] for p in x["pg"] if p[3] == "o")) for x in pg if all(len(str(p[0])) == 10 for p in x["pg"])]
            saida.setdefault(esf, {})[ano] = {
                "n": len(q), "pagas": len(pg), "mudou": sum(bool(x.get("mu")) for x in q),
                **({"mes": [mes.get(m, 0) for m in range(1, 13)]} if sum(mes.values()) >= MINIMO else {}),
                **({"dias": t} if (t := _meio(tempo)) else {}), "aberto": int(ano) >= hoje,
            }
    return saida


def estudar(d: dict[str, Any]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    sit = d["situacoes"]
    fs = {p["id"]: fatos(p, sit) for p in d["planos"]}
    todos = [(p, fs[p["id"]]) for p in d["planos"]]
    # um quadro para cada combinação de órgão, tipo, caminho e valor que tenha amostra: a tela procura o mais parecido e, sem amostra, abre o filtro
    por: dict[tuple[str, ...], list[Any]] = defaultdict(list)
    for p, f in todos:
        marcas = (curto(p.get("os") or p.get("og") or ""), _tipo(p), VIA[bool(p.get("em"))], _faixa(f["valor"]) if f["valor"] else "")
        for corte in product((True, False), repeat=4):
            k = tuple(m if c else "" for m, c in zip(marcas, corte, strict=True))
            if all(bool(m) or not c for m, c in zip(marcas, corte, strict=True)):
                por[k].append((p, f))
    al = [a for p, _ in todos if p["a"] >= DESDE for a in p.get("al") or []]
    est = {
        "todos": resumo(todos),
        "grupos": {"|".join(k): r for k, v in por.items() if any(k) and len(v) >= MINIMO and len(r := resumo(v)) > 2},
        "orgaos": [k[0] for k, v in sorted(por.items(), key=lambda x: -len(x[1])) if k[0] and not any(k[1:]) and len(v) >= MINIMO],
        "tipos": TIPOS,
        "vias": list(VIA),
        "faixas": [[None if lim == float("inf") else lim, n] for lim, n in FAIXAS],
        "fatores": fatores(todos),
        "contas_motivos": dict(zip(("v", "n"), _cobrados(todos, contas=True), strict=True)),
        "alteracoes": dict(Counter(a[1] for a in al)),
        "motivos": {k: [n, dica] for k, n, _, dica in MOTIVOS},
        "resultado": RESULTADO,
        "desde": DESDE,
    }
    return est, fs


def publicar(d: dict[str, Any], b: dict[str, Any] | None = None, areas: dict[str, str] | None = None, hoje: int | None = None) -> dict[str, Any]:
    """O índice com o estudo, os planos inteiros em arquivos pequenos (só baixa o que se abre) e os preços."""
    if not d["planos"]:
        return {}
    est, fs = estudar(d)
    aprov = sorted((p for p in d["planos"] if p.get("ap")), key=lambda p: (-p["a"], -int(re.sub(r"\D", "", p["id"]) or 0)))
    saida: dict[str, Any] = {}
    linhas = []
    for n, p in enumerate(aprov):
        parte = f"oscs_plano_{n // POR_ARQUIVO:02d}.json"
        f = fs[p["id"]]
        saida.setdefault(parte, {})[p["id"]] = p
        linhas.append([p["id"], n // POR_ARQUIVO, p["a"], p["c"], p.get("nm") or "", p.get("mu") or "", curto(p.get("os") or p.get("og") or ""), (p.get("ob") or "")[:220], round(f["valor"]), f["contas"],
                       f["voltas"], _tipo(p), int(bool(p.get("em"))), (areas or {}).get(p["c"], ""), p.get("nr") or "", len(p.get("pa") or [])])
    fora = [p for p in d["planos"] if not p.get("ap") and p.get("pa") and re.search("Rejeitad|Eliminada", p.get("sp") or "")]
    for n, p in enumerate(sorted(fora, key=lambda p: -p["a"])):
        saida.setdefault(f"oscs_recusada_{n // 150:02d}.json", {})[p["id"]] = p
    saida["oscs_precos.json"] = {"naturezas": d["naturezas"], "itens": precos(d["planos"], d["naturezas"])}
    saida["oscs_biblioteca.json"] = {
        "lido_em": d["lido_em"], "fontes": d["fontes"], "situacoes": d["situacoes"], "naturezas": d["naturezas"], "estudo": est, "linhas": linhas,
        "recusadas": [[p["id"], n // 150, p["a"], p.get("nm") or "", curto(p.get("os") or p.get("og") or ""), (p.get("ob") or "")[:160], sorted({m for x in p["pa"] for m in x[4]})]
                      for n, p in enumerate(sorted(fora, key=lambda p: -p["a"]))],
        "emendas": emendas(b, hoje or date.today().year) if b else {},
        "cobertura": cobertura(d["planos"]),
    }
    return saida


def cobertura(ps: list[dict[str, Any]]) -> list[list[Any]]:
    """Por ano, desde 2020: planos aprovados, quantos têm o conteúdo inteiro e quantos têm o texto dos pareceres."""
    g: dict[tuple[str, int], list[int]] = {}
    for p in ps:
        if p.get("ap"):
            x = g.setdefault((p["e"], p["a"]), [0, 0, 0])
            x[0] += 1
            x[1] += bool(p.get("mt") and p.get("it") and p.get("ju"))
            x[2] += bool(p.get("pa"))
    return [[*k, *v] for k, v in sorted(g.items())]


def pessoal(d: dict[str, Any]) -> list[str]:
    """O texto que não pode ir ao site: documento, conta, telefone ou e-mail de pessoa."""
    return [p["id"] for p in d["planos"] if PESSOAL.search(json.dumps(p, ensure_ascii=False))]
