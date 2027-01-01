"""O núcleo do novo Interceptador (R66, titular, 21 e 22/12/2026): o prospector de patrocínio privado (ESG).

Fase 0 (estudo, ramo separado): nada aqui é chamado pelo sistema em produção. Na Fase 2 este módulo vai para
eldorado/motores/pilotos/ e substitui o plano de voo dos livros.

Funções puras (sem rede e sem banco), para as travas da R66:
  - no_universo: sede em Goiás, matriz, ativa, lucro real provado (ECF ou Anexo I da Portaria RFB 319/2023) ou por lei,
    e fora do Simples e do MEI hoje;
  - ordenar: capital social do maior para o menor;
  - vincular_entidades: o instituto ou a fundação só entra ligado a uma mantenedora do universo;
  - novas_para_o_cadastro: o filtro vale só para o que o Interceptador traz (as empresas já cadastradas ficam);
  - nota e classe: a pontuação de 0 a 100 e as duas oportunidades (patrocinador ativo, ESG a construir);
  - ja_coberta: não repete o que o Espião já achou.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

PARAMETROS = Path(__file__).with_name("interceptador_esg_parametros.json")


def parametros() -> dict:
    return json.loads(PARAMETROS.read_text(encoding="utf-8"))


@dataclass
class Empresa:
    cnpj_basico: str
    razao: str = ""
    fantasia: str = ""
    uf: str = ""
    matriz: bool = True
    situacao: str = "02"
    natureza: str = ""
    capital: float = 0.0
    cnae: str = ""
    estabelecimentos_go: int = 1
    inicio: str = ""
    ano_ecf: int | None = None          # o ano da ECF que provou o lucro real (None: sem prova na ECF)
    anexo_i: bool = False               # aparece no Anexo I da Portaria 319/2023 como lucro real
    simples_hoje: bool = False          # opção pelo Simples ou pelo MEI no cadastro mensal
    deducoes: dict[str, dict[int, float]] = field(default_factory=dict)   # lei -> ano -> valor deduzido do IRPJ
    sinais: dict = field(default_factory=dict)   # o que o voo achou: instituto, programa_proprio, relatorio_sustentabilidade, riscos, temas...


def no_universo(e: Empresa, ano_corrente: int, p: dict | None = None) -> tuple[bool, str]:
    """Se a empresa entra no universo do prospector, e o motivo."""
    u = (p or parametros())["universo"]
    if e.uf != u["sede_uf"]:
        return False, "sede fora de Goiás"
    if u["so_matriz"] and not e.matriz:
        return False, "filial"
    if e.situacao not in u["situacao_cadastral"]:
        return False, "não está ativa"
    if e.natureza and not e.natureza.startswith(tuple(u["naturezas_empresa"])):
        return False, "não é empresa (natureza jurídica)"     # 22/12/2026 (Fase 0): associações, condomínios e órgãos públicos saem
    if u["sai_se_hoje_no_simples_ou_mei"] and e.simples_hoje:
        return False, "no Simples ou no MEI hoje"
    if e.ano_ecf is not None and e.ano_ecf >= ano_corrente - u["anos_de_atraso_aceitos"]:
        return True, f"lucro real na ECF de {e.ano_ecf}"
    if e.anexo_i:
        return True, "lucro real no Anexo I da Portaria 319/2023"
    if any(e.cnae.startswith(c) for c in u["lucro_real_por_lei_cnae"]):
        return True, "lucro real por lei (atividade financeira)"
    return False, "sem prova de lucro real"


def ordenar(empresas: list[Empresa]) -> list[Empresa]:
    """O capital social do maior para o menor; desempate: mais estabelecimentos em Goiás, depois a mais antiga."""
    return sorted(empresas, key=lambda e: (-e.capital, -e.estabelecimentos_go, e.inicio or "9999"))


def novas_para_o_cadastro(universo: list[Empresa], cadastrados: set[str]) -> list[Empresa]:
    """Decisão 2 (22/12/2026): o filtro do lucro real vale para o que o Interceptador traz. Nunca tira quem já está."""
    raizes = {c[:8] for c in cadastrados}
    return [e for e in universo if e.cnpj_basico not in raizes]


_PARAR = {"LTDA", "S/A", "SA", "S.A", "EIRELI", "INDUSTRIA", "COMERCIO", "SERVICOS", "PARTICIPACOES", "GRUPO", "BRASIL", "GOIAS", "GOIANIA",
          "EMPRESA", "EMPRESAS", "HOLDING", "AGROPECUARIA", "AGRO", "ALIMENTOS", "DISTRIBUIDORA", "TRANSPORTES", "CONSTRUTORA", "INDUSTRIAL",
          "COMERCIAL", "NACIONAL", "CENTRO", "OESTE", "CENTRO-OESTE", "INSTITUTO", "FUNDACAO", "ASSOCIACAO", "SOCIAL", "CULTURAL",
          "EDUCACIONAL", "PARA", "COM", "DOS", "DAS"}


def _tokens(nome: str) -> list[str]:
    t = unicodedata.normalize("NFKD", nome or "").encode("ascii", "ignore").decode().upper()
    return [w for w in re.findall(r"[A-Z0-9]+", t) if len(w) >= 4 and w not in _PARAR]


def vincular_entidades(entidades: list[Empresa], mantenedoras: list[Empresa], p: dict | None = None) -> list[tuple[str, str]]:
    """Decisão 1 (22/12/2026): o instituto ou a fundação só entra ligado a uma mantenedora do universo (lucro real, sede em Goiás).

    O vínculo é pelo nome distintivo da mantenedora (o primeiro termo do nome fantasia, ou da razão social, que seja RARO:
    aparece em poucos nomes) dentro do nome da entidade; é indício, conferido depois no Chrome. Entidade sem mantenedora fica
    de fora. 22/12/2026 (Fase 0): com o primeiro termo sem a raridade, 5.052 entidades se ligaram a 664 mantenedoras (um só
    termo comum, como «PRODUTORES», ligava 470); a raridade corta o vínculo por palavra comum."""
    ent = (p or parametros())["entidades"]
    freq: dict[str, int] = {}
    for x in list(mantenedoras) + list(entidades):
        for t in set(_tokens(x.razao)) | set(_tokens(x.fantasia)):
            freq[t] = freq.get(t, 0) + 1
    marcas: dict[str, str] = {}
    for m in mantenedoras:
        if m.natureza and not m.natureza.startswith("2"):
            continue
        tk = [t for t in (_tokens(m.fantasia) or _tokens(m.razao)) if len(t) >= 5 and freq.get(t, 0) <= ent["raridade_max"]]
        if tk:
            marcas.setdefault(tk[0], m.cnpj_basico)
    pares = []
    for e in entidades:
        nome = unicodedata.normalize("NFKD", e.razao or "").encode("ascii", "ignore").decode().upper()
        if e.natureza not in ent["naturezas"] or not any(w in nome for w in ent["palavras_de_entidade"]):
            continue
        achou = next((cnpj for t in _tokens(e.razao) if (cnpj := marcas.get(t))), None)
        if achou and achou != e.cnpj_basico:
            pares.append((e.cnpj_basico, achou))
    return pares


def _decil(capital: float, cortes: list[float]) -> int:
    """De 1 a 10 (10 = o maior capital), pelos cortes do próprio universo."""
    return 1 + sum(capital >= c for c in cortes)


def cortes_de_decil(capitais: list[float]) -> list[float]:
    v = sorted(capitais)
    if not v:
        return []
    return [v[min(len(v) - 1, int(len(v) * k / 10))] for k in range(1, 10)]


# 24/12/2026 (titular: «Aplicar no Interceptor»): os sinais da PRÓPRIA empresa; a lista da Lei Rouanet e o site sozinhos não
# fazem o patrocinador ativo (a regra de 23/12: «a lista sozinha não basta»)
SINAIS_PROPRIOS = ("instituto", "programa_proprio", "pagina_esg", "relatorio_sustentabilidade", "patrocinio_declarado", "projeto_go_declarado",
                   "patrocinio_noticia", "pacto_global", "cvm_asg", "pro_etica", "destinacao_tributaria")


def nota(e: Empresa, cortes: list[float], ano_corrente: int, p: dict | None = None) -> dict | None:
    """A nota de 0 a 100 com o motivo de cada bloco. None: risco que corta (fica fora da prospecção)."""
    pp = (p or parametros())["pontuacao"]
    s = e.sinais
    riscos = set(s.get("riscos", []))
    if riscos & set(pp["risco_corta"]):
        return None
    a, m, c, po = pp["afinidade"], pp["maturidade"], pp["capacidade"], pp["potencial"]
    total_ded = sum(v for anos in e.deducoes.values() for v in anos.values())
    recente = any(ano >= ano_corrente - a["recente_anos"] and v > 0 for anos in e.deducoes.values() for ano, v in anos.items())
    afin = min(a["deducao_teto"], a["deducao_fator"] * math.log10(1 + total_ded / 1000)) if total_ded > 0 else 0.0
    afin += a["recente_bonus"] * recente + a["instituto"] * bool(s.get("instituto")) + a["programa_proprio"] * bool(s.get("programa_proprio"))
    afin += a["projeto_go_declarado"] * bool(s.get("projeto_go_declarado")) + a.get("patrocinio_declarado", 0) * bool(s.get("patrocinio_declarado"))
    afin += a.get("destinacao_tributaria", 0) * bool(s.get("destinacao_tributaria"))       # R136: a empresa diz que destina o imposto
    # 23/12/2026 (titular: «Noticias e midia devem ser o foco»): o patrocínio provado pela notícia em Goiás e o incentivador
    # da Lei Rouanet na lista oficial (SALIC) são a prova direta de quem já destina recursos
    # (a lista do SALIC soma pontos mas não basta sozinha: traz doadores de qualquer ano, e na conferência do Chrome só 32% dos
    # 207 incentivadores conferidos mostravam atuação social hoje; a notícia é recente e nomeia o patrocínio)
    prova = bool(s.get("patrocinio_noticia"))
    afin += a.get("patrocinio_noticia", 0) * bool(s.get("patrocinio_noticia")) + a.get("incentivador_rouanet", 0) * bool(s.get("incentivador_rouanet"))
    afin = min(a["teto"], afin)
    mat = min(m["teto"], sum(m[k] for k in ("relatorio_sustentabilidade", "pagina_esg", "cvm_asg", "pacto_global", "pro_etica") if s.get(k)))
    cap = min(c["teto"], c["por_decil"] * _decil(e.capital, cortes) + min(c["estabelecimentos_teto"], max(0, e.estabelecimentos_go)))
    setor = any(e.cnae.startswith(x) for x in pp["setores_pressao_cnae"])
    pot = po["setor_pressao"] * setor + po["aberta_sem_relatorio"] * bool(s.get("companhia_aberta") and not s.get("relatorio_sustentabilidade"))
    pot = min(po["teto"], pot + po["sem_esg_ainda"] * (mat == 0))
    temas = {t.lower() for t in s.get("temas", [])}
    aa = pp["afinidade_associacao"]
    if not temas:
        fator = aa["sem_informacao"]
    else:
        n = len(temas & set(aa["areas"]))
        fator = aa["nenhuma"] if n == 0 else aa["uma"] if n == 1 else aa["duas_ou_mais"]
    total = round(min(100.0, (afin + mat + cap + pot) * fator), 1)
    return {"total": total, "afinidade": round(afin, 1), "maturidade": mat, "capacidade": round(cap, 1), "potencial": pot, "fator_associacao": fator,
            "cuidado": sorted(riscos & set(pp["risco_cuidado"])), "prova_de_patrocinio": prova,
            "sinais_proprios": [k for k in SINAIS_PROPRIOS if s.get(k)]}


def classe(n: dict | None, p: dict | None = None) -> str:
    """patrocinador_ativo, esg_a_construir, cadastro (sem oportunidade) ou fora (risco que corta)."""
    if n is None:
        return "fora"
    k = (p or parametros())["classes"]
    if n.get("prova_de_patrocinio") and k["patrocinador_ativo"].get("prova_de_patrocinio_basta"):
        return "patrocinador_ativo"
    # 24/12/2026 (titular: «Aplicar no Interceptor»): pela afinidade, só com pelo menos um sinal da própria empresa
    proprio = bool(n.get("sinais_proprios")) or not k["patrocinador_ativo"].get("sinal_proprio_exigido")
    if proprio and n["afinidade"] >= k["patrocinador_ativo"]["afinidade_min"] and n["total"] >= k["patrocinador_ativo"]["total_min"]:
        return "patrocinador_ativo"
    if n["total"] >= k["esg_a_construir"]["total_min"] and n["capacidade"] + n["potencial"] >= k["esg_a_construir"]["capacidade_mais_potencial_min"]:
        return "esg_a_construir"
    return "cadastro"


def ja_coberta(cnpj: str, oportunidades: list[dict], vinculos: list[dict]) -> str | None:
    """Não repete o Espião: se já há oportunidade aberta ou livro ligado à mesma empresa (pela raiz do CNPJ), devolve o
    que já cobre; o Interceptador só liga o perfil, sem criar outra oportunidade."""
    raiz = cnpj[:8]
    for o in oportunidades:
        if (o.get("cnpj") or "")[:8] == raiz:
            return f"oportunidade {o.get('id')}"
    for v in vinculos:
        if (v.get("cnpj") or "")[:8] == raiz:
            return f"livro {v.get('livro_id')}"
    return None


def criterios_da_troca(por_classe: dict[str, list[bool]], dias_seguidos: int, p: dict | None = None) -> dict:
    """A troca (Fase 2) pela regra de 23/12/2026 (titular: «Mude a regra dos 60%»): cada classe medida pela SUA régua, só
    pela conferência do Chrome. por_classe: a classe → os acertos de cada candidata conferida (True = acerto pela régua da
    classe: no patrocinador ativo, ter atuação social; no ESG a construir, ainda NÃO ter programa social). A troca exige as
    duas classes com pelo menos 60% em 20 conferidas cada e a nota à frente da ordem pelo capital 7 dias seguidos."""
    t = (p or parametros())["troca_fase_2"]
    saida: dict = {"classes": {}, "dias_seguidos_a_frente": dias_seguidos, "dias_seguidos_a_frente_min": t["dias_a_frente_da_ordem_por_capital"]}
    ok = dias_seguidos >= t["dias_a_frente_da_ordem_por_capital"]
    for k in ("patrocinador_ativo", "esg_a_construir"):
        acertos = por_classe.get(k, [])
        prec = round(sum(acertos) / len(acertos), 3) if acertos else None
        cumpre = prec is not None and len(acertos) >= t[k]["conferidas_min"] and prec >= t[k]["precisao_min"]
        saida["classes"][k] = {"conferidas": len(acertos), "acertos": sum(acertos), "precisao": prec, "precisao_min": t[k]["precisao_min"],
                               "conferidas_min": t[k]["conferidas_min"], "regua": t[k]["regua"], "cumpre": cumpre}
        ok = ok and cumpre
    saida["cumpridos"] = ok
    return saida


_GOIAS = re.compile(r"(?i)goi[áa]s|goi[âa]nia|an[áa]polis|aparecida de goi|rio verde|catal[ãa]o|itumbiara|jata[ií]|luzi[âa]nia|formosa|"
                    r"trindade|senador canedo|caldas novas|valpara[ií]so de goi|inhumas|goian[ée]sia|mineiros|quirin[óo]polis|silv[âa]nia"
                   r"|min[aá][çc]u|niquel[âa]ndia|urua[çc]u|porangatu|ceres|ipor[áa]|morrinhos|piracanjuba|"
                   r"pires do rio|cristalina|planaltina|[áa]guas lindas|novo gama"
                   r"|cidade ocidental|goiatuba|acre[úu]na|campos belos|goian[áa]polis|ner[óo]polis|piren[óo]polis|"
                   # 31/12/2026: a cidade de Posse, e não a «posse» de um cargo; o gentílico, e não a cidade de Goiana (PE)
                   r"(?:cidade|munic[ií]pio|comarca|regi[ãa]o|(?:prefeitura|c[âa]mara)(?: municipal)?|associa[çc][ãa]o(?: \w+)?|apae) de posse\b|"
                   r"(?:moradores|habitantes|popula[çc][ãa]o|hospital(?: \w+)?|escola(?: \w+)?|col[ée]gio(?: \w+)?|feira) de (?-i:Posse)\b|"
                   r"em posse\b(?! (?:d(?:[aeo]s?|el[ae]s?|es[st][ae]s?|aquel[ae]s?|uma?)|"
                   r"ilegal|irregular)\b)|posse\s?[-/(]\s?go\b|goian[oa]s\b|goiano\b|"
                   # «goiana» só como adjetivo («empresa goiana», «Federação Goiana»): sozinha, com maiúscula, é a cidade de Pernambuco
                   r"(?-i:(?<=\w[ -])(?<!\b[Ee]m )(?<!\b[Dd]e )goiana|\b[A-ZÀ-Ý]\w{4,} (?:Goiana|GOIANA))\b(?!\s?[-/(,]\s?pe)")


def _data_do_item(d: str) -> str:
    from email.utils import parsedate_to_datetime
    try:
        return parsedate_to_datetime((d or "").strip()).date().isoformat()
    except (TypeError, ValueError, IndexError):
        m = re.match(r"(\d{4})-?(\d{2})-?(\d{2})", (d or "").strip())
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""


def prova_de_noticia_valida(r: dict, hoje, p: dict | None = None) -> bool:
    """23/12/2026: a notícia só prova patrocínio se for recente (até 2 anos) e com o patrocínio em Goiás. A notícia de 2017
    (Consciente) e a da arena do Corinthians (Neo Química) não provam; a notícia sem data também não."""
    from datetime import date as _date
    if r.get("tipo") != "noticia":
        return False
    dias = (p or parametros()).get("radar", {}).get("noticia_validade_dias", 730)
    iso = r.get("data_iso") or _data_do_item(r.get("data") or "")
    if not iso:
        return False
    try:
        idade = (hoje - _date.fromisoformat(iso)).days
    except ValueError:
        return False
    em_goias = r["em_goias"] if "em_goias" in r else bool(_GOIAS.search(f"{r.get('titulo') or ''} {r.get('trecho') or ''}"))
    return 0 <= idade <= dias and em_goias
