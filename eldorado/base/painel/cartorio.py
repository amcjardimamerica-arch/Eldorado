"""O Cartório no site, ligado aos dados (titular, 25/10/2026: a página estava estática).

O arquivo principal (dados/cartorio.json): os dois mostradores da primeira linha (os livros em cada uma das 5 etapas do
Cartório e os degraus da escada em que cada livro foi obtido), os cartões, a linha de produção, as abordagens do
Interceptador, a eficiência por item, os balcões, as safras e a lista dos livros. A ficha de cada livro
(dados/cartorio/<id>.json): os 12 itens com o trecho, os dois mostradores do livro, o relatório de cada etapa, o parecer
do Cérebro, o repasse para a próxima etapa e a orientação do que fazer para obter a oportunidade.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

ETAPAS = [
    ("recepcao", "Recepção"),
    ("certificacao", "Certificação"),
    ("preparacao", "Preparação"),
    ("validacao", "Validação"),
    ("analise externa", "Análise externa"),
]
SAIDAS = [("farol", "Farol"), ("arquivo", "Arquivo")]
DEGRAUS = [
    ("1", "API oficial"),
    ("2", "pedido leve"),
    ("P", "ponte BR (HostGator)"),
    ("3", "navegador leve"),
    ("4", "navegador (Patchright)"),
    ("5", "navegador (Camoufox)"),
    ("6", "cópia arquivada"),
    ("7", "computador local"),
]
DOZE = [
    "Objeto",
    "Prazo de inscrição",
    "Resultado",
    "Prazo de recurso",
    "Valor",
    "Órgão / financiador",
    "Território",
    "Esfera",
    "Requisitos",
    "Anexos",
    "Modalidade",
    "Área de atuação",
]
ESTAGIO = {"sem": "sem_estrela", None: "sem_estrela", "bronze": "bronze", "prata": "prata", "ouro": "ouro"}
REPASSE = {
    "recepcao": "Certificação: o Cartório lê o achado e certifica os 12 itens no documento",
    "certificacao": "Preparação (se faltam itens) ou Validação (se o essencial está certificado)",
    "preparacao": "Validação, depois que o Interceptador trouxer o que falta (pelo plano de voo)",
    "validacao": "Farol (ouro e prazo aberto), Preparação (se ainda faltam itens) ou Análise externa (esgotado)",
    "analise externa": "Farol ou Arquivo, depois do veredito do Claude no Chrome",
    "farol": "a decisão no Farol de Alexandria (preparar a proposta)",
    "arquivo": "nenhum: encerrada (o livro fica no arquivo)",
}


def _horas_atras(agora: str, horas: int) -> str:
    from datetime import timedelta
    return (datetime.fromisoformat(agora) - timedelta(hours=horas)).astimezone().isoformat(timespec="seconds")


def _degrau(escada: str | None) -> str | None:
    m = re.search(r"degrau (\d|P)", escada or "")
    return m.group(1) if m else None


def _dias(fim: str | None, hoje: str) -> int | None:
    try:
        return (date.fromisoformat(fim[:10]) - date.fromisoformat(hoje)).days if fim else None
    except ValueError:
        return None


def _familias(bib: sqlite3.Connection) -> dict[str, str]:
    """R69 (24/12/2026): o livro → a família dele (os livros do mesmo programa, em qualquer edição); só quando há mais de um."""
    from ..analise import programas
    try:
        return {lv["id"]: min(x["id"] for x in g) for g in programas.agrupar(programas._livros(bib)) for lv in g}
    except sqlite3.Error:
        return {}


def montar(bib: sqlite3.Connection, cer: sqlite3.Connection | None, rede=None, agora: str | None = None) -> tuple[dict[str, Any], dict[str, dict]]:
    agora = agora or datetime.now().astimezone().isoformat(timespec="seconds")
    hoje = agora[:10]
    formato_anterior = bib.row_factory                       # a conexão é compartilhada com o gerador: o formato volta ao fim
    bib.row_factory = sqlite3.Row
    from ..cartorio.regua import clausula_aberta, estado, orgaos_lidos
    ha = {r[1] for r in bib.execute("PRAGMA table_info(livro_dados)")}
    livros = bib.execute(
        "SELECT l.id, l.titulo, l.orgao, l.uf, l.estrela, l.selo_livro, l.link_oficial, l.link_divulgacao, l.criado_em, p.fase, d.inscricao_fim, "
        # 25/12/2026 (R46, R60): a aberta é a da régua única. Só pela situação do prazo, a tela somava 32 programas de lei e um livro do arquivo
        f"d.situacao_prazo, d.escada, d.origem, d.validacao, ({clausula_aberta(bib)}) AS aberta, "
        + ", ".join(f"d.{x}" if x in ha else f"NULL AS {x}" for x in ("codigo", "indice", "abrangencia"))
        + " FROM livro l JOIN passaporte p ON p.livro_id = l.id LEFT JOIN livro_dados d ON d.livro_id = l.id "
        "WHERE l.situacao NOT IN ('excluido', 'unido')"
    ).fetchall()
    certs: dict[str, list[dict]] = defaultdict(list)
    for c in bib.execute("SELECT livro_id, item, valor, situacao, fase, justificativa, trecho, pagina, documento_id, id, em FROM certidao"):
        certs[c["livro_id"]].append(dict(c))
    passagens: dict[str, list[dict]] = defaultdict(list)
    for p in bib.execute("SELECT livro_id, de, para, em, autorizado_por, motivo FROM passagem ORDER BY id"):
        passagens[p["livro_id"]].append(dict(p))
    tentativas: dict[str, list[dict]] = defaultdict(list)
    for t in bib.execute("SELECT livro_id, ferramenta, em, resultado FROM tentativa ORDER BY em"):
        tentativas[t["livro_id"]].append(dict(t))
    motor_do_livro = dict(bib.execute("SELECT livro_id, MIN(motor) FROM achado WHERE livro_id IS NOT NULL GROUP BY livro_id").fetchall())
    docs = {r["id"]: dict(r) for r in bib.execute("SELECT id, url, tipo, paginas, oficial FROM documento")}
    bib.row_factory = formato_anterior
    from ..cartorio.localizador import lugar
    from ..missao import itens as I

    categoria = _categorias()
    familias = _familias(bib)
    etapas = Counter(lv["fase"] for lv in livros)
    from ..cartorio.regua import regua as _regua_unica
    _farol_regua = _regua_unica(bib)["validadas"]
    orgaos = orgaos_lidos(bib)
    escada = Counter(_degrau(lv["escada"]) or "sem registro" for lv in livros)
    por_item = {k: {"faltavam": 0, "obtidos": 0, "dispensados": 0} for k in DOZE}
    abord: dict[str, dict] = {}
    for _lid, ts in tentativas.items():
        for t in ts:
            if not str(t["ferramenta"]).startswith("abordagem"):
                continue
            n = t["ferramenta"].split()[-1]
            try:
                r = json.loads(t["resultado"] or "{}")
            except ValueError:
                r = {}
            a = abord.setdefault(n, {"nome": r.get("abordagem") or f"abordagem {n}", "vezes": 0, "renderam": 0, "itens": 0, "links_oficiais": 0,
                                     "livros": set(), "por_item": Counter()})
            a["vezes"] += 1
            a["renderam"] += int(not r.get("sem material"))
            a["livros"].add(_lid)
            # o que de fato virou certidão (26/10/2026): os itens certificados no mesmo livro nas 3 horas depois da tentativa
            if not r.get("sem material") and t["em"]:
                ate = (datetime.fromisoformat(t["em"]) + timedelta(hours=3)).isoformat()
                novos = {c["item"] for c in certs.get(_lid, []) if c["situacao"] == "comprovado" and t["em"] <= (c["em"] or "") <= ate}
                a["itens"] += len(novos)
                a["por_item"].update(novos)
    for a in abord.values():
        a["taxa_de_acerto"] = round(a["renderam"] / a["vezes"], 3) if a["vezes"] else None
        a["livros_ids"] = sorted(a["livros"])[:500]
        a["livros"] = len(a["livros"])
        a["itens_por_tentativa"] = round(a["itens"] / a["vezes"], 2) if a["vezes"] else None
        a["por_item"] = dict(a["por_item"].most_common())
    lista, fichas = [], {}
    balcoes: dict[str, dict] = defaultdict(lambda: {"certidoes": 0, "com_link": 0, "resolvidos": 0, "faltavam": 0})
    safras: dict[str, dict] = defaultdict(lambda: {"certidoes": 0, "com_link": 0, "resolvidos": 0, "faltavam": 0})
    tipos = {k: d["tipo"] for k, d in docs.items()}
    for lv in livros:
        # 25/12/2026 (R31, R46): a do edital primeiro, como na página do livro e na estrela. Sem a marca, 99 itens de 37 livros eram outros aqui
        I.do_edital(certs.get(lv["id"], []), tipos)
        m = I.melhor(certs.get(lv["id"], []))
        validas = {k: v for k, v in m.items() if I.resolvido(v)}
        itens = {k: v.get("valor") for k, v in validas.items() if v.get("situacao") == "comprovado"}
        disp = {k: v.get("justificativa") or "dispensado" for k, v in validas.items() if v.get("situacao") == "dispensado"}
        faltam = [k for k in DOZE if k not in validas]
        for k in DOZE:
            if k in itens:
                por_item[k]["obtidos"] += 1
            elif k in disp:
                por_item[k]["dispensados"] += 1
            por_item[k]["faltavam"] += 1
        bal = categoria.get(motor_do_livro.get(lv["id"]) or "", "outros")
        for agg in (balcoes[bal], safras[(lv["criado_em"] or "")[:7] or "?"]):
            agg["certidoes"] += 1
            agg["com_link"] += int(bool(lv["link_oficial"]))
            agg["resolvidos"] += len(validas)
            agg["faltavam"] += 12
        deg = _degrau(lv["escada"])
        lista.append(
            {
                "id": lv["id"],
                "titulo": lv["titulo"],
                "orgao": orgaos.get(lv["id"]) or lv["orgao"],
                "uf": estado(lv["uf"], lv["abrangencia"]),
                "codigo": lv["codigo"],
                "indice": lv["indice"],                      # R69: prazo · local · objeto · valor
                "lugar": lugar(lv["indice"]),
                "familia": familias.get(lv["id"]),           # R69: os livros do mesmo programa (as outras edições), agregados
                "etapa": lv["fase"],
                "estrela": lv["estrela"],
                "selo": lv["selo_livro"],                    # o selo do livro (o histórico): o classificador do Cartório (26/10/2026)
                "desde": (passagens.get(lv["id"]) or [{}])[-1].get("em"),   # desde quando está na etapa (a esteira, 26/10/2026)
                "estagio": ESTAGIO.get(lv["estrela"], "sem_estrela"),
                "tipo": "estrela" if lv["estrela"] not in (None, "sem") else "livro",
                "balcao": bal,
                "prazo": lv["inscricao_fim"],
                "aberta": bool(lv["aberta"]),
                "link_oficial": lv["link_oficial"],
                "degrau": deg,
                "itens": {k: 1 for k in itens},
                "dispensas": {k: 1 for k in disp},
                "faltavam": faltam,
                "encaminhado": {"preparacao": "interceptador", "analise externa": "chrome"}.get(lv["fase"], ""),
            }
        )
        fichas[lv["id"]] = _ficha(
            lv, validas, itens, disp, faltam, passagens.get(lv["id"], []), tentativas.get(lv["id"], []), certs.get(lv["id"], []), docs, rede, hoje
        )
    for agg in (*balcoes.values(), *safras.values()):
        agg["taxa_link_oficial"] = round(agg["com_link"] / agg["certidoes"], 3) if agg["certidoes"] else None
        agg["eficiencia"] = round(agg["resolvidos"] / agg["faltavam"], 3) if agg["faltavam"] else None
    estrelas = Counter(lv["estrela"] or "sem" for lv in livros)
    comprovados_24h = sum(1 for cs in certs.values() for c in cs if c["situacao"] == "comprovado" and (c["em"] or "") >= hoje)
    principal = {
        "em": agora,
        "regra": "o Cartório ligado à Biblioteca e ao Cérebro (titular, 25/10/2026)",
        "mostradores": {
            "etapas": [{"id": k, "nome": n, "livros": etapas.get(k, 0)} for k, n in ETAPAS],
            # N-06 (25/11/2026): o Farol pela régua única (a aberta no Farol, sem o mecanismo); os que estão na etapa, à parte
            "saidas": [{"id": k, "nome": n, "livros": (_farol_regua if k == "farol" else etapas.get(k, 0)), "na_etapa": etapas.get(k, 0)}
                       for k, n in SAIDAS],
            "escada": [{"degrau": k, "nome": n, "livros": escada.get(k, 0)} for k, n in DEGRAUS]
            + [{"degrau": "sem registro", "nome": "sem registro do degrau (achados anteriores a 24/10)", "livros": escada.get("sem registro", 0)}],
        },
        "fluxos": _fluxos(passagens, agora),
        "resumo": {
            # 03/11/2026 (titular, a validação do Cartório): «certidões» era o número de LIVROS; agora as certidões de verdade
            # (comprovadas ou dispensadas) dos livros ativos, as das últimas 24 h e os livros, cada um com o seu nome
            "livros": len(lista),
            "certidoes": sum(1 for lv in livros for c in certs.get(lv["id"], []) if c["situacao"] in ("comprovado", "dispensado")),
            "certidoes_24h": sum(1 for lv in livros for c in certs.get(lv["id"], [])
                                 if c["situacao"] in ("comprovado", "dispensado") and str(c.get("em") or "") >= _horas_atras(agora, 24)),
            "nesta_execucao": comprovados_24h,
            "com_link_oficial": sum(1 for x in lista if x["link_oficial"]),
            "taxa_link_oficial": round(sum(1 for x in lista if x["link_oficial"]) / len(lista), 3) if lista else None,
            "para_o_interceptador": etapas.get("preparacao", 0),
            "para_o_chrome": etapas.get("analise externa", 0),
        },
        "linha_de_producao": {
            "na_linha_por_tipo": {"estrela": {k: estrelas.get(k, 0) for k in ("bronze", "prata")} | {"sem_estrela": estrelas.get("sem", 0)}},
            "fila_oportunidades": sum(1 for x in lista if x["aberta"]),
            "fila_livros": len(lista),
            "balcoes": {
                "sem_estrela": {"foco": ["Prazo de inscrição", "Objeto", "Órgão / financiador"]},
                "bronze": {"foco": ["Valor", "Requisitos"]},
                "prata": {"foco": ["Resultado", "Prazo de recurso", "Anexos"]},
            },
        },
        "por_balcao_selo": {"ouro": {"certidoes": estrelas.get("ouro", 0)}},
        "por_abordagem": dict(sorted(abord.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 99)),
        "por_item": por_item,
        "por_balcao": dict(balcoes),
        "por_safra": dict(sorted(safras.items(), reverse=True)[:8]),
        # 03/11/2026: «por versão» (sempre vazio) e «cinza conferidos» (dois números fixos em zero) eram decorativos: saíram;
        # no lugar, as certidões CONTESTADAS dos livros ativos (o valor achado contradiz o edital), medidas no banco
        "contestadas": {"certidoes": sum(1 for lv in livros for c in certs.get(lv["id"], []) if c["situacao"] == "contestado"),
                        "livros": sum(1 for lv in livros if any(c["situacao"] == "contestado" for c in certs.get(lv["id"], [])))},
        "gabarito": {
            "orgaos_com_gabarito": len({lv["orgao"] for lv in livros if lv["orgao"] and lv["origem"] == "confirmado"}),

        },
        "certidoes": sorted(lista, key=lambda x: (not x["aberta"], x["prazo"] or "9999")),
    }
    return principal, fichas


def _fluxos(passagens: dict[str, list[dict]], agora: str | None) -> list[dict[str, Any]]:
    """As passagens entre as etapas nos últimos 7 dias e nas últimas 24 horas (a esteira do Cartório, 26/10/2026)."""
    from datetime import datetime, timedelta, timezone

    base = datetime.fromisoformat(agora) if agora else datetime.now(timezone.utc)
    d7, d1 = (base - timedelta(days=7)).isoformat(), (base - timedelta(hours=24)).isoformat()
    c7: Counter = Counter()
    c1: Counter = Counter()
    for ps in passagens.values():
        for p in ps:
            em = p.get("em") or ""
            if em >= d7:
                c7[(p.get("de") or "chegada", p.get("para"))] += 1
                if em >= d1:
                    c1[(p.get("de") or "chegada", p.get("para"))] += 1
    return [{"de": de, "para": para, "sete_dias": n, "um_dia": c1.get((de, para), 0)} for (de, para), n in c7.most_common()]


def leitura_dupla(bib, pasta, fora: dict[str, str] | None = None, agora: str = "", de_divulgacao: Callable[[str], bool] | None = None) -> dict[str, Any]:
    """A leitura dupla em observação (titular, 24/12/2026: «Ligar em observação»): o que o código do sistema e a IA local
    entenderam de cada edital que aguarda o Claude (estudos/leitura_dupla/, gravado pelo fluxo leitura-dupla.yml), onde os dois
    discordam e, quando o Claude confirma o edital, quem acertou. SÓ MOSTRA: nenhuma classe, etapa ou decisão lê este arquivo."""
    from pathlib import Path

    campos = ("id", "titulo", "orgao", "inscricao_fim", "situacao_prazo", "fase", "situacao")
    livros = {r[0]: dict(zip(campos, r, strict=True)) for r in bib.execute(
        "SELECT l.id, l.titulo, l.orgao, d.inscricao_fim, d.situacao_prazo, p.fase, l.situacao FROM livro l LEFT JOIN livro_dados d ON d.livro_id = l.id "
        "LEFT JOIN passaporte p ON p.livro_id = l.id")}
    ditos = {r[0]: (r[1], r[2]) for r in bib.execute("SELECT livro_id, decisao, em FROM veredito WHERE origem = 'chrome' ORDER BY rowid")}
    fora = fora or {}
    conta: Counter[str] = Counter()
    acertos: Counter[str] = Counter()
    itens: list[dict[str, Any]] = []
    vistos: set[str] = set()
    for f in sorted(Path(pasta).glob("*.json")) if Path(pasta).exists() else []:
        try:
            x = json.loads(f.read_text(encoding="utf-8"))
            lid, em = x["livro_id"], str(x["em"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        lv = livros.get(lid)
        if lv is None or lv["situacao"] == "unido":
            continue
        vistos.add(lid)
        if x.get("erro"):
            conta["nao_abriram"] += 1
            continue
        conta["lidos"] += 1
        conta[str(x["resultado"])] += 1
        s, i = x["sistema"], x["ia"]
        ficha = {"id": lid, "titulo": lv["titulo"] or x.get("titulo"), "orgao": lv["orgao"], "lido_em": em, "documento": x.get("documento"),
                 # os dois leram a página de um divulgador, não o edital: concordar ali prova menos
                 "na_divulgacao": bool(de_divulgacao and de_divulgacao(str(x.get("documento") or ""))),
                 "resultado": x["resultado"], "divergencias": x.get("divergencias") or [], "aguarda_claude": lv["fase"] == "analise externa",
                 "sistema": {k: s.get(k) for k in ("decisao", "motivo", "prazo", "anos", "encerrado")},
                 "ia": {k: i.get(k) for k in ("decisao", "motivo", "prazo", "anos", "encerrado", "registros")}, "provas": i.get("provas") or {}, "claude": None}
        decisao, quando = ditos.get(lid, ("", ""))
        # o Claude leu depois e confirmou um edital aberto (só os abertos passam pelo Enquadramento): quem tinha entendido
        if decisao == "valido" and str(quando) >= em and lv["situacao_prazo"] == "aberta":
            c = {"decisao": "fora" if lid in fora else "pode", "prazo": lv["inscricao_fim"] or "", "em": quando}
            for quem, r in (("sistema", s), ("ia", i)):
                certo = r["decisao"] == c["decisao"] and (c["decisao"] == "fora" or not c["prazo"] or r["prazo"] == c["prazo"])
                c[quem + "_acertou"] = certo
                acertos[quem] += certo
            acertos["conferidos"] += 1
            if x["resultado"] == "concordam":
                acertos["acordos"] += 1
                acertos["acordos_certos"] += c["ia_acertou"]
            ficha["claude"] = c
        itens.append(ficha)
    ordem = {"discordam": 0, "sem prazo": 1, "concordam": 2}
    itens.sort(key=lambda y: (ordem.get(y["resultado"], 3), not y["aguarda_claude"], y["ia"]["prazo"] or y["sistema"]["prazo"] or "9999"))
    na_fila = sum(1 for r in livros.values() if r["fase"] == "analise externa" and r["situacao"] not in ("excluido", "unido") and r["id"] not in vistos)
    return {"gerado_em": agora, "em_observacao": True,
            "regra": "só observação: nada é liberado, dispensado nem arquivado por esta leitura; o Claude continua lendo todos",
            "totais": {"lidos": conta["lidos"], "concordam": conta["concordam"], "discordam": conta["discordam"], "sem_prazo": conta["sem prazo"],
                       "nao_abriram": conta["nao_abriram"], "aguardam_a_leitura_dupla": na_fila,
                       "na_divulgacao": sum(y["na_divulgacao"] for y in itens)},
            "conferidos_pelo_claude": {k: acertos[k] for k in ("conferidos", "sistema", "ia", "acordos", "acordos_certos")},
            "itens": itens}


def _categorias() -> dict[str, str]:
    import tomllib
    from pathlib import Path

    saida = {}
    for p in Path("eldorado/motores/canal/config").glob("*.toml"):
        try:
            saida[p.stem] = tomllib.loads(p.read_text(encoding="utf-8")).get("motor", {}).get("categoria", "outros")
        except tomllib.TOMLDecodeError:
            pass
    saida.update({"interceptador": "Pilotos", "espiao": "Pilotos"})
    return saida


def _ficha(lv, validas, itens, disp, faltam, passagens, tentativas, certs, docs, rede, hoje) -> dict[str, Any]:
    dias = _dias(lv["inscricao_fim"], hoje)
    fase = lv["fase"]
    # o relatório de cada etapa: as passagens do livro, agrupadas pela etapa de onde ele saiu
    relatorio = [{"de": p["de"], "para": p["para"], "em": p["em"], "por": p["autorizado_por"], "motivo": p["motivo"]} for p in passagens]
    # o parecer do Cérebro
    nota = None
    if rede is not None:
        try:
            nota = round(rede.nota_oportunidade({"titulo": lv["titulo"], "orgao": lv["orgao"], "link_oficial": lv["link_oficial"]}), 3)
        except Exception:  # noqa: BLE001
            nota = None
    leitura = []
    if lv["situacao_prazo"] == "aberta":
        leitura.append(f"oportunidade aberta{f', faltam {dias} dias para o fim da inscrição' if dias is not None else ''}")
    elif lv["situacao_prazo"] == "encerrada":
        leitura.append("prazo encerrado: o livro fica como histórico do programa (a próxima edição é vigiada)")
    if faltam:
        leitura.append(f"faltam {len(faltam)} dos 12 itens: {', '.join(faltam[:6])}{'…' if len(faltam) > 6 else ''}")
    leitura.append("o site oficial está confirmado" if lv["origem"] == "confirmado" else "o site oficial ainda não está confirmado")
    parecer = {
        "nota_oportunidade": nota,
        "leitura": leitura,
        "decisao": {
            "recepcao": "certificar",
            "certificacao": "classificar e certificar",
            "preparacao": "investigar o que falta (o Interceptador)",
            "validacao": "validar as certidões",
            "analise externa": "aguardar o veredito do Claude no Chrome",
            "farol": "transferido ao Farol",
            "arquivo": "arquivado",
        }.get(fase, fase),
    }
    # a orientação do que fazer para obter a oportunidade
    orient = []
    if lv["situacao_prazo"] == "aberta":
        if dias is not None:
            orient.append(f"Inscrever-se até {lv['inscricao_fim'][8:10]}/{lv['inscricao_fim'][5:7]}/{lv['inscricao_fim'][:4]} ({dias} dias).")
        if lv["link_oficial"]:
            orient.append(f"Ler o edital no site oficial: {lv['link_oficial']}")
        if itens.get("Requisitos"):
            orient.append(f"Conferir os requisitos: {str(itens['Requisitos'])[:220]}")
        if itens.get("Valor"):
            orient.append(f"Valor previsto: {str(itens['Valor'])[:120]}")
        if itens.get("Anexos"):
            orient.append(f"Preparar os anexos: {str(itens['Anexos'])[:180]}")
        if faltam:
            orient.append(f"Antes de decidir, confirmar no edital: {', '.join(faltam[:5])}.")
        if lv["estrela"] == "ouro":
            orient.append("Livro completo (ouro): pronto para a decisão no Farol e a preparação da proposta.")
    else:
        orient.append("Sem inscrição aberta agora: acompanhar a próxima edição (a previsão do sistema avisa 30 dias antes).")
    tent = []
    for t in tentativas:
        try:
            r = json.loads(t["resultado"] or "{}")
        except ValueError:
            r = {}
        tent.append(
            {
                "ferramenta": t["ferramenta"],
                "em": t["em"],
                "nome": r.get("ferramenta") or r.get("abordagem"),
                "para": r.get("para"),
                "material": not r.get("sem material"),
                "erro": r.get("erro"),
            }
        )
    dids = {c["documento_id"] for c in certs if c.get("documento_id")}
    return {
        "id": lv["id"],
        "titulo": lv["titulo"],
        "codigo": lv["codigo"],
        "indice": lv["indice"],
        "etapa": fase,
        "degrau": _degrau(lv["escada"]),
        "escada": lv["escada"],
        "estrela": lv["estrela"],
        "prazo": lv["inscricao_fim"],
        "situacao_prazo": lv["situacao_prazo"],
        "link_oficial": lv["link_oficial"],
        "link_divulgacao": lv["link_divulgacao"],
        "itens": {
            k: {
                "valor": v.get("valor"),
                "trecho": (v.get("trecho") or "")[:300],
                "pagina": v.get("pagina"),
                "fase": v.get("fase"),
                "situacao": v.get("situacao"),
                "justificativa": v.get("justificativa"),
            }
            for k, v in validas.items()
        },
        "faltam": faltam,
        "relatorio": relatorio,
        "parecer": parecer,
        "repasse": REPASSE.get(fase, ""),
        "orientacao": orient,
        "tentativas": tent[-30:],
        "documentos": [docs[d] for d in sorted(dids) if d in docs][:20],
    }
