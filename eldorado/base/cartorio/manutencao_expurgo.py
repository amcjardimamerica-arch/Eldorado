"""A MANUTENÇÃO DO EXPURGO a cada passagem (titular, 02/11/2026 — R36): a informação coletada que NÃO virou livro e foi
investigada sem êxito é liberada pelo próprio sistema; ao menor sinal de oportunidade, vai ao Claude no Chrome.

  - o livro nunca é apagado (a trava continua); o que sai é só a leitura sem livro;
  - ACHADO sem livro barrado pelo portão (o sistema já decidiu que não é oportunidade) de dias anteriores → descartado,
    com o registro no Cérebro (achado_descartado); os motores legislativos ficam (R35);
  - DOCUMENTO sem uso há mais de 2 h (sem certidão, sem achado, não é o endereço de livro ativo):
      vincular  — mesma oportunidade de UM livro ativo (mesmo número, processo, arquivo ou pasta do edital) → achado do livro;
      chrome    — sinal de oportunidade no endereço sem ano passado, ou do ano corrente → lote do Claude no Chrome
                  (verificacao/expurgo/lote-chrome-documentos-<dia>-<ordem e assinatura>-auto.json); nada sai sem o veredito;
      descartar — lixo comprovado (link já descartado, listagem, ato encerrado de ano passado) ou sem nenhum sinal → sai;
  - 24/12/2026: o que o Claude já decidiu sobre o MESMO endereço depois da leitura (num lote de documentos ou no veredito do livro dele)
    é o veredito do documento; o que esperou 3 dias sem resposta é reenviado (R34), num lote só com o que segue devido;
  - o veredito do Chrome sobre os documentos (verificacao/expurgo/vereditos/*.json) é importado aqui e vai a importados/;
  - cada passagem que liberar algo grava o registro em expurgos/ (por: sistema).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .identidade import _link_normal, quem_ficou
from .leitura_efemera import MOTORES_LEGISLATIVOS

MOTOR = "analise-externa"
# 24/12/2026 (R34: "em partes de até 100", "o que não voltou em 3 dias é reenviado"): um lote por passagem, com o que houvesse, dava de 14 a
# 44 lotes por dia, de poucos grupos cada um, e o lote sem resposta nunca mais saía da fila (269 à espera, com o mesmo grupo em vários)
GRUPOS_POR_LOTE, ESPERA_DO_LOTE, PRAZO_DO_LOTE = 100, timedelta(hours=6), timedelta(days=3)
SUBSTITUIDOS = "substituidos"
GENERICO = re.compile(r"/(wp-content|sites/default/files|uploads|files|arquivos|documentos|downloads|media|storage|apifront|"
                      r"portal|edicoes|jsp|visualiza|publicacoes[_-]ver[_-]conteudo|wps|wcm|noticias|news|blog|tag|categoria|"
                      r"20\d\d|acesso-a-informacao|licitacoes-e-contratos)(/|$)", re.I)
SINAL = re.compile(r"edital|editais|chamada|chamamento|oportunidade|opportunity|sele[cç][aã]o|selecao|inscri|premio|pr[eê]mio|"
                   r"fellowship|grant|bolsa|convocat|fomento|financiamento|patroc|apoio|incentivo|lei-rouanet|pnab|aldir", re.I)
PASSADO = re.compile(r"(?<!\d)(19\d\d|20(0\d|1\d|2[0-5]))(?!\d)")
CORRENTE = re.compile(r"(?<!\d)202[67](?!\d)")
LISTAGEM = re.compile(r"/(tags?|categor(y|ia)s?|busca|search|page/\d+|arquivo|archive|noticias/?$|editais/?$)(/|\?|$)|[?&](s|q|page)=", re.I)
ENCERRADO = re.compile(r"resultado|homologa|extrato|ratifica|dispensa|inexigibil|aditivo|termo-de-(fomento|colabora)|"
                       r"prorroga|errata|convoca[cç][aã]o-para-assinatura|habilitad", re.I)
# Goiás pelo endereço: os órgãos do estado e dos municípios, o Querido Diário (o código do IBGE começa por 52) e o diário dos municípios goianos
GOIAS = re.compile(r"[./]go\.(gov|leg|jus|mp|def)\.br|goias|goiania|mpgo\.|queridodiario[^/]*/52\d{5}/|voxtecnologia", re.I)
ATIVOS = "situacao NOT IN ('excluido', 'unido')"


def chave(url: str | None) -> str | None:
    """A identidade da oportunidade no endereço (None quando o endereço não identifica uma só)."""
    if not url:
        return None
    u = urlsplit(url)
    host, p = u.netloc.lower().removeprefix("www."), u.path
    m = re.search(r"/(opportunity|oportunidade|projeto|editais|edital)/((?!(?:19|20)\d\d(?:/|$))\d{3,})", p, re.I)
    if m:
        return f"{host}/{m.group(1).lower()}/{m.group(2)}"
    m = re.search(r"(\d{14}-\d-\d{6}/\d{4})", url)
    if m:
        return "pncp/" + m.group(1)
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=)([\w-]{20,})", url)
    if m:
        return "drive/" + m.group(1)
    d = p.rsplit("/", 1)[0].rstrip("/")
    ult = d.rsplit("/", 1)[-1]
    if GENERICO.search(d + "/") or d.count("/") < 2 or ult.count("-") < 2 or re.fullmatch(r"\d{4}-\d\d-\d\d", ult):
        return None
    return host + d.lower()


def tem_sinal(url: str) -> bool:
    return bool(SINAL.search(url)) and not PASSADO.search(url)


def lixo_comprovado(url: str, descartados: set[str]) -> bool:
    return url in descartados or bool(LISTAGEM.search(url)) or bool(ENCERRADO.search(url) and PASSADO.search(url))


def destino(url: str, leitor: str | None, descartados: set[str], livros_da_chave: set[str]) -> str:
    """Para onde vai um documento sem uso: vincular, chrome ou descartar (a regra R36)."""
    if len(livros_da_chave) == 1:
        return "vincular"
    if lixo_comprovado(url, descartados):
        return "descartar"
    if "interceptador" in (leitor or "") or tem_sinal(url) or CORRENTE.search(url):
        return "chrome"
    return "descartar"


def lotes_de_documentos(pasta: Path) -> list[dict[str, Any]]:
    """Os lotes de documentos do Claude, com os endereços de cada grupo e a resposta (None = à espera; os substituídos também, para o veredito
    que chega depois). 24/12/2026: pelo ENDEREÇO, porque o número do documento só vale num banco (N-02): pelo número, o endereço lido de novo
    voltava à fila, e o documento novo com o número de outro, de um lote antigo, nunca chegava a ela."""
    from .analise_externa import entrou, lote_do_veredito
    respostas: dict[str, list[dict]] = {}
    for f in sorted((pasta / "vereditos" / "importados").glob("veredito-*.json")):
        try:
            d = ler_veredito(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if entrou(f):
            respostas.setdefault(Path(str(d.get("lote") or lote_do_veredito(f))).stem, []).extend(d["vereditos"])
    lotes = []
    for f in sorted([*pasta.glob("lote-chrome-documentos-*.json"), *(pasta / SUBSTITUIDOS).glob("lote-chrome-documentos-*.json")]):
        try:
            lote = json.loads(f.read_text(encoding="utf-8"))
            lotes.append({"arquivo": f, "criado_em": str(lote.get("criado_em") or lote.get("atualizado_em") or f.stem[23:33]),
                          "grupos": {g["grupo"]: {_link_normal(d["url"]) for d in g["documentos"]} for g in lote["grupos"]},
                          "resposta": respostas.get(f.stem), "na_fila": f.parent == pasta and f.stem not in respostas})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return lotes


def fila_de_documentos(pasta: Path) -> dict[str, Any]:
    """O que espera o Claude: quantos lotes e grupos de documentos, e desde quando (para a Sala)."""
    espera = [x for x in lotes_de_documentos(pasta) if x["na_fila"]]
    return {"lotes": len(espera), "grupos": len({g for x in espera for g in x["grupos"]}), "desde": min((x["criado_em"] for x in espera), default=None)}


def _unioes(bib: sqlite3.Connection) -> dict[str, str]:
    """O livro unido → o que ficou com ele. 25/12/2026: unido mais de uma vez, vale a última união. Sem a ordem, o banco devolve os pares pelo código do que
    ficou: em 84 dos 178 livros unidos mais de uma vez valia uma antiga, e 26 livros levavam a um morto em vez do vivo (o documento saía ou era recusado)."""
    try:
        return dict(bib.execute("SELECT livro_unido, livro_que_fica FROM uniao ORDER BY em, rowid").fetchall())
    except sqlite3.OperationalError as e:
        if "no such" not in str(e):
            raise
        return {}                                                                          # o banco dos ensaios não tem todas as tabelas


def _por_endereco(bib: sqlite3.Connection, lotes: list[dict[str, Any]]) -> tuple[set[str], dict[str, tuple[str, str, str]]]:
    """24/12/2026: os endereços dos livros ativos (com os dos livros unidos a eles) e, dos outros, a última decisão sobre cada um: a hora, a
    decisão e o livro a vincular. Vale a do lote de documentos e a do livro que tinha esse endereço, do Claude ou da titular."""
    situacao = dict(bib.execute("SELECT id, situacao FROM livro"))
    vivos = {i for i, s in situacao.items() if s not in ("excluido", "unido")}
    uniao = _unioes(bib)
    vereditos: dict[str, tuple[str, str]] = {}
    try:
        vereditos = {i: (em, dec) for i, dec, em in bib.execute("SELECT livro_id, decisao, em FROM veredito WHERE origem IN ('chrome', 'titular') ORDER BY em")}
    except sqlite3.OperationalError:                                                       # banco sem essas tabelas
        pass
    ativos: set[str] = set()
    decisoes: dict[str, tuple[str, str, str]] = {}

    def decide(u: str, quando: str, dec: str, livro: str = "") -> None:
        decisoes[u] = max(decisoes.get(u, ("", "", "")), (quando, dec, livro))
    for i, *links in bib.execute("SELECT id, link_oficial, link_divulgacao FROM livro"):
        fim = quem_ficou(i, uniao, vivos)
        for u in {_link_normal(x) for x in links if x}:
            if fim in vivos:
                ativos.add(u)
            for quando, dec in (vereditos[x] for x in {i, fim} if x in vereditos):
                decide(u, quando, dec)
    for x in lotes:
        for v in x["resposta"] or []:
            dec, livro = str(v.get("decisao") or "").lower(), quem_ficou(v.get("livro_id") or "", uniao, vivos)
            if dec == "oportunidade" and not (v.get("link_oficial") and v.get("trecho")) or dec == "vincular" and situacao.get(livro) == "excluido":
                dec = "descartar"                                                          # as mesmas contas da importação
            if dec != "vincular" or livro in vivos:
                for u in x["grupos"].get(v.get("grupo"), ()):
                    decide(u, x["criado_em"], dec, livro if dec == "vincular" else "")
    return ativos, decisoes


def avaliar(bib: sqlite3.Connection, cer: sqlite3.Connection | None, pasta: Path, horas: float = 2, importados: tuple[str, ...] = ()) -> dict[str, list]:
    """`importados`: os lotes que a importação desta passagem já tratou (o banco só mostra o efeito na aplicação seguinte)."""
    agora = datetime.now(timezone.utc)
    corte = (agora - timedelta(hours=horas)).isoformat()
    leg = ",".join("?" * len(MOTORES_LEGISLATIVOS))
    achados = bib.execute(
        "SELECT id, motor, encontrado_em, decisao, motivo, COALESCE(link_oficial, link_divulgacao) FROM achado "
        f"WHERE livro_id IS NULL AND decisao = 'barrado' AND COALESCE(encontrado_em, '') < ? AND motor NOT IN ({leg})",
        (corte[:10], *MOTORES_LEGISLATIVOS)).fetchall()
    descartados: set[str] = set()
    if cer is not None:
        try:
            descartados = {r[0] for r in cer.execute("SELECT link FROM achado_descartado WHERE link IS NOT NULL")}
        except sqlite3.Error:
            pass
    descartados |= {a[5] for a in achados if a[5]}
    livros: dict[str, set[str]] = defaultdict(set)
    for i, o, d in bib.execute(f"SELECT id, link_oficial, link_divulgacao FROM livro WHERE {ATIVOS}"):
        for u in (o, d):
            if (k := chave(u)):
                livros[k].add(i)
    for i, u in bib.execute(f"SELECT a.livro_id, d.url FROM achado a JOIN documento d ON d.id = a.documento_id "
                            f"JOIN livro l ON l.id = a.livro_id WHERE l.{ATIVOS}"):
        if (k := chave(u)):
            livros[k].add(i)
    usados = {r[0] for r in bib.execute("SELECT documento_id FROM certidao WHERE documento_id IS NOT NULL UNION "
                                        "SELECT documento_id FROM achado WHERE documento_id IS NOT NULL")}
    lotes = lotes_de_documentos(pasta)
    ativos, decisoes = _por_endereco(bib, lotes)
    try:                                                                                   # o começo do ato do diário, que o Chrome não abre (só baixa)
        textos = {u: (tit or "", ini) for u, tit, ini in bib.execute(
            "SELECT link_divulgacao, titulo, json_extract(dados, '$.inicio') FROM achado WHERE link_divulgacao LIKE '%#ato-%'") if ini}
    except sqlite3.OperationalError as e:
        if "no such" not in str(e):
            raise
        textos = {}                                                                        # o banco dos ensaios não tem todas as colunas
    prazo = (agora - PRAZO_DO_LOTE).isoformat()
    tratados = {u for x in lotes if x["arquivo"].stem in importados for us in x["grupos"].values() for u in us}
    esperam = {u for x in lotes if x["na_fila"] and x["criado_em"] >= prazo for us in x["grupos"].values() for u in us}
    pedidos: dict[str, str] = {}                                                           # sem resposta: a hora do último pedido de cada endereço
    for x in lotes:
        for u in {u for us in x["grupos"].values() for u in us} if x["resposta"] is None else ():
            pedidos[u] = max(pedidos.get(u, ""), x["criado_em"])
    devidos: set[str] = set()
    out: dict[str, list] = {"achados": list(achados), "vincular": [], "chrome": [], "descartar": [], "decididos": []}
    for i, url, leitor, sha, lido in bib.execute("SELECT id, url, leitor, sha256, COALESCE(obtido_em, '') FROM documento WHERE COALESCE(obtido_em, '') < ?",
                                                 (corte,)):
        u = _link_normal(url)
        if i in usados or u in ativos or u in tratados:
            continue
        k = chave(url)                                                                     # o ato de um diário é uma oportunidade própria: o seu grupo
        doc = {"id": i, "url": url, "leitor": leitor, "sha256": sha, "lido_em": lido, "grupo": k or re.sub(r"#(?!ato-).*", "", url or "")}
        if url in textos:
            doc |= dict(zip(("titulo", "texto"), textos[url], strict=True))
        # 24/12/2026: a decisão sobre este endereço dada DEPOIS desta leitura é o veredito dela: 69% do que ia ao Claude repetia o que ele já
        # tinha decidido. A página lida de novo depois da decisão é uma leitura nova. O «valido» de um livro que saiu não libera nada
        quando, dec, livro = decisoes.get(u, ("", "", ""))
        if dec in ("descartar", "encerrada", "arquivar", "vincular", "oportunidade") and quando >= lido:
            if dec == "vincular":
                out["vincular"].append({**doc, "livro_id": livro})
            elif dec != "oportunidade":                                                    # a oportunidade já foi entregue como achado
                out["decididos"].append(doc)
            continue
        dest = destino(url, leitor, descartados, livros.get(k, set()) if k else set())
        if dest == "vincular":
            doc["livro_id"] = next(iter(livros[k]))
        elif pedidos.get(u, "") >= lido and u in pedidos:                                  # R36: o que já foi ao Claude só sai com o veredito
            dest = "chrome"
        if dest == "chrome" and u in esperam:
            devidos.add(u)
        else:
            out[dest].append(doc)
    out["lotes_a_sair"] = [x["arquivo"] for x in lotes if x["na_fila"] and (x["criado_em"] < prazo or not any(us & devidos for us in x["grupos"].values()))]
    return out


def _vinculo(diario, doc: dict, livro: str, como: str) -> None:
    hoje = datetime.now(timezone.utc).date().isoformat()
    diario.emitir("achado.entregue", "expurgo-sistema", {
        "id": f"vinculo-documento-{doc['id']}", "motor": MOTOR, "encontrado_em": hoje, "link_divulgacao": doc["url"],
        "link_oficial": doc["url"], "livro_id": livro, "decisao": "aceito", "motivo": como[:300], "documento_sha256": doc["sha256"],
        "dados": {"livro_id": livro, "abordagem": "anexos completos"}})


def _lote_chrome(pasta: Path, docs: list[dict]) -> Path:
    # 08/11/2026: o lote é IMUTÁVEL depois de criado — o documento novo vai para a parte seguinte do dia (-2, -3…). Antes, o
    # lote do dia recebia grupos novos depois de o Chrome já o ter lido: o veredito de 05/11 cobriu os 158 grupos que leu,
    # o lote passou a ter 172, e a R41 (nada parcial) o recusou para sempre (o alarme ×5; as 158 decisões perdidas)
    # 24/12/2026: e o nome leva a assinatura do que ele pede (dois ciclos ao mesmo tempo davam o mesmo nome a lotes diferentes, e o veredito de
    # um era conferido contra o outro: 13/12), depois da ordem no dia: a lista do Claude é por nome, e Goiás vem primeiro
    grupos: dict[str, dict] = {}
    for d in docs:
        gid = "G-" + hashlib.sha1(d["grupo"].encode()).hexdigest()[:12]
        g = grupos.setdefault(gid, {"grupo": gid, "chave": d["grupo"], "documentos": []})
        if all(x["documento_id"] != d["id"] for x in g["documentos"]):
            g["documentos"].append({"documento_id": d["id"], "url": d["url"], **{x: d[x] for x in ("titulo", "texto") if d.get(x)}})
    agora = datetime.now(timezone.utc)
    dia, assinatura = agora.strftime("%Y-%m-%d"), hashlib.sha1("".join(sorted(grupos)).encode()).hexdigest()[:6]
    n = 1 + sum(len(list(x.glob(f"lote-chrome-documentos-{dia}-*.json"))) for x in (pasta, pasta / SUBSTITUIDOS))
    arq = pasta / f"lote-chrome-documentos-{dia}-{n:02d}{assinatura}-auto{f'-{n}' if n > 1 else ''}.json"
    pasta.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps({"lote": arq.stem, "instrucoes": INSTRUCOES, "formato_do_veredito": FORMATO, "grupos": list(grupos.values()),
                               "criado_em": agora.isoformat()}, ensure_ascii=False, indent=1), encoding="utf-8")
    return arq


def _lotes_do_chrome(pasta: Path, docs: list[dict]) -> list[Path]:
    """24/12/2026: um lote só quando há o que encher (100 grupos) ou o mais antigo espera há 6 horas. Goiás primeiro (R38) e, dentro, o sinal no
    endereço antes do ano corrente e do que só o Interceptador leu (em dezembro, 24 de 456 com sinal eram oportunidade; sem sinal, 2 de 320)."""
    fila = sorted(docs, key=lambda d: d["lido_em"], reverse=True)
    fila.sort(key=lambda d: (not GOIAS.search(d["url"]), not tem_sinal(d["url"]), not CORRENTE.search(d["url"])))
    grupos = list(dict.fromkeys(d["grupo"] for d in fila))
    if not fila or len(grupos) < GRUPOS_POR_LOTE and min(d["lido_em"] for d in fila) > (datetime.now(timezone.utc) - ESPERA_DO_LOTE).isoformat():
        return []
    partes = [set(grupos[i:i + GRUPOS_POR_LOTE]) for i in range(0, len(grupos), GRUPOS_POR_LOTE)]
    return [_lote_chrome(pasta, [d for d in fila if d["grupo"] in parte]) for parte in partes]


INSTRUCOES = (
    "ENTREGA COMPLETA E TOTAL (R41): entregue um veredito decisivo para CADA grupo deste lote, num único arquivo, com o 'lote' "
    "copiado deste arquivo; não entregue parcial — o sistema recusa por inteiro o veredito que não cobre todos os grupos. "
    "Para cada GRUPO (uma oportunidade e os seus documentos), abra os endereços e decida pela FONTE OFICIAL: "
    "'oportunidade' só se for edital/chamada/prêmio/bolsa/fomento REAL, com inscrição aberta ou prevista (não encerrada); "
    "informe titulo, orgao, link_oficial, prazo_inscricao (AAAA-MM-DD) e o trecho literal que comprova o prazo. "
    "'vincular' se a oportunidade já for um livro do Eldorado (informe livro_id). 'descartar' em todo o resto, com o motivo. "
    "O endereço com '#ato-N' é UM ato dentro do PDF do diário, que o Chrome só baixa: use o 'titulo' e o 'texto' (o começo do ato) que vêm no documento; "
    "o mesmo PDF em outro ato não faz deste o mesmo. Se o começo mostra um chamamento e não basta para decidir, procure o edital no site do órgão. "
    "Nunca invente: sem comprovação na fonte, 'descartar'.")
FORMATO = {"lote": "<o nome deste arquivo>", "vereditos": [{"grupo": "G-…", "decisao": "oportunidade | vincular | descartar", "motivo": "…", "titulo": "…",
                          "orgao": "…", "link_oficial": "…", "prazo_inscricao": "AAAA-MM-DD", "trecho": "…", "livro_id": "…"}]}


def _sai(d: dict) -> dict:
    """O documento que sai, com a assinatura quando houver (N-02: o número só vale num banco)."""
    return {"documento_id": d["id"], **({"documento_sha256": d["sha256"]} if d.get("sha256") else {})}


def ler_veredito(texto: str) -> dict:
    """24/12/2026: o veredito de documentos lido e conferido no formato antes de qualquer decisão valer: o defeito achado no meio da importação
    deixaria metade dela feita (R41)."""
    d = json.loads(texto)
    if not isinstance(d, dict) or not isinstance(d.get("vereditos"), list) or not all(isinstance(v, dict) for v in d["vereditos"]):
        raise ValueError("esperava {'lote': …, 'vereditos': [{'grupo': …, 'decisao': …}]}")
    for v in d["vereditos"]:
        for k, x in v.items():
            if x is not None and not isinstance(x, str):
                v[k] = str(x)
    return d


def importar_veredito(ret: dict, bib: sqlite3.Connection, pasta: Path, diario, exigir_completo: bool = True) -> dict[str, int]:
    """O veredito do Chrome sobre os grupos de documentos: oportunidade → achado novo; vincular → achado do livro; descartar → sai."""
    # R41 (titular, 03/11/2026): o veredito cobre TODOS os grupos do lote que diz ser, ou nada entra
    nome = str(ret.get("lote") or "")
    # 24/12/2026: o lote substituído por falta de resposta ainda aceita a dele, que chega depois (R42)
    arq_lote = next((p for p in (pasta / f"{Path(nome).stem}.json", pasta / SUBSTITUIDOS / f"{Path(nome).stem}.json") if nome and p.exists()), None)
    if not arq_lote:
        diario.emitir("alarme.aberto", "expurgo-sistema", {"gravidade": "media", "modulo": "expurgo", "aberto_em": datetime.now(timezone.utc).isoformat(),
                                                          "mensagem": "veredito de documentos recusado (R41): sem o 'lote' do arquivo de origem"})
        return {"recusado (R41)": 1}
    do_lote = {g["grupo"] for g in json.loads(arq_lote.read_text(encoding="utf-8")).get("grupos", [])}
    feitos = {v.get("grupo") for v in ret.get("vereditos", []) if str(v.get("decisao") or "").lower() in ("oportunidade", "vincular", "descartar")}
    if exigir_completo and do_lote - feitos:
        diario.emitir("alarme.aberto", "expurgo-sistema", {"gravidade": "media", "modulo": "expurgo", "aberto_em": datetime.now(timezone.utc).isoformat(),
                                                          "mensagem": f"veredito de documentos recusado (R41, nada parcial): {len(feitos & do_lote)} de "
                                                                      f"{len(do_lote)} grupos do {nome}"})
        return {"recusado (R41): grupos sem veredito": len(do_lote - feitos)}
    # 08/11/2026: os grupos do PRÓPRIO lote do veredito (o mesmo grupo pode voltar numa parte seguinte, com outro documento;
    # ler todos os lotes deixava a parte mais nova sobrescrever os documentos da parte que o Chrome decidiu)
    grupos: dict[str, dict] = {}
    for p in [arq_lote] + [x for x in sorted(pasta.glob("lote-chrome-documentos-*.json")) if x != arq_lote]:
        try:
            for g in json.loads(p.read_text(encoding="utf-8")).get("grupos", []):
                grupos.setdefault(g["grupo"], g)
        except (OSError, ValueError, KeyError):
            continue
    # 11/12/2026 (N-02): o número do documento só vale num banco; o lote guarda o número e o endereço de quando foi criado.
    # Só sai (ou vira achado) o documento cujo número ainda aponta para o MESMO endereço; o evento leva a assinatura
    sha, url_do = {}, {}
    for i, s, u in bib.execute("SELECT id, sha256, url FROM documento"):
        sha[i], url_do[i] = s, u
    livros = {r[0] for r in bib.execute(f"SELECT id FROM livro WHERE {ATIVOS}")}
    # 05/11/2026: o livro que o Chrome indicou pode ter sido unido ou expurgado entre a leitura e a importação — o vínculo
    # segue a união até o livro que ficou; o documento de um livro expurgado sai junto (antes: 583 vereditos recusados)
    uniao = _unioes(bib)
    expurgados = {r[0] for r in bib.execute("SELECT id FROM livro WHERE situacao = 'excluido'")}

    def _destino(lid):
        return quem_ficou(lid, uniao, livros)
    conta: dict[str, int] = defaultdict(int)
    hoje = datetime.now(timezone.utc).date().isoformat()
    for v in ret.get("vereditos", []):
        g = grupos.get(v.get("grupo"))
        if g is None:
            conta["grupo desconhecido"] += 1
            continue
        docs = [{"id": d["documento_id"], "url": d["url"], "sha256": sha[d["documento_id"]]} for d in g["documentos"]
                if d["documento_id"] in sha and url_do.get(d["documento_id"]) == d["url"]]
        dec = str(v.get("decisao") or "").strip().lower()       # 31/12/2026: «Descartar» contava como respondida e não era aplicada
        if dec == "descartar" or (dec == "oportunidade" and not (v.get("link_oficial") and v.get("trecho"))):
            for d in docs:
                diario.emitir("documento.descartado", "expurgo-sistema", _sai(d))
            conta["descartar"] += 1
        elif dec == "vincular" and _destino(v.get("livro_id")) in livros:
            for d in docs:
                _vinculo(diario, d, _destino(v["livro_id"]), f"Chrome: {v.get('motivo') or 'documento do livro'}")
            conta["vincular"] += 1
        elif dec == "vincular" and _destino(v.get("livro_id")) in expurgados:
            for d in docs:
                diario.emitir("documento.descartado", "expurgo-sistema", _sai(d))
            conta["descartar (o livro foi expurgado)"] += 1
        elif dec == "oportunidade":
            d0 = docs[0] if docs else None
            diario.emitir("achado.entregue", MOTOR, {
                "id": f"chrome-{v['grupo']}", "motor": MOTOR, "encontrado_em": hoje,
                "link_divulgacao": d0["url"] if d0 else v["link_oficial"], "link_oficial": v["link_oficial"],
                "titulo": (v.get("titulo") or "")[:300] or None,
                "dados": {"orgao": v.get("orgao"), "origem": "documento sem uso conferido pelo Claude no Chrome",
                          "itens": {"Prazo de inscrição": {"valor": v.get("prazo_inscricao"), "trecho": v.get("trecho"), "fonte": v["link_oficial"]}}},
                **({"documento_sha256": d0["sha256"]} if d0 else {})})
            conta["oportunidade"] += 1
        else:
            conta["recusado"] += 1
    return dict(conta)


def executar(bib: sqlite3.Connection, cer: sqlite3.Connection | None, diario, pasta: Path = Path("verificacao/expurgo"),
             importar: bool = True) -> dict[str, Any]:
    """Uma passagem da manutenção: importa os vereditos, libera o invalidado, vincula e manda o sinal ao Chrome."""
    res: dict[str, Any] = {}
    importados: list[str] = []
    entrada = pasta / "vereditos"
    if importar and entrada.exists():
        (entrada / "importados").mkdir(exist_ok=True)
        for arq in sorted(entrada.glob("*.json")):
            from .analise_externa import assinar_se_repetido, guardar_recusado
            try:
                ret = ler_veredito(arq.read_text(encoding="utf-8"))
            except OSError as e:
                res[arq.name] = {"erro": str(e)[:200]}
                continue
            except ValueError as e:
                # 24/12/2026: o arquivo que não dá para ler ficava na caixa sem aviso nenhum (ou, com outra estrutura, derrubava a etapa)
                motivo = f"fora do formato: {str(e)[:200]}"
                diario.emitir("alarme.aberto", "expurgo-sistema", {"gravidade": "media", "modulo": "expurgo", "mensagem": f"veredito {arq.name} {motivo}",
                                                                   "aberto_em": datetime.now(timezone.utc).isoformat()})
                res[arq.name] = {"recusado": motivo}
                guardar_recusado(arq, entrada / "importados", motivo)
                continue
            try:
                conta = res[arq.name] = importar_veredito(ret, bib, pasta, diario)
            except (OSError, ValueError) as e:
                res[arq.name] = {"erro": str(e)[:200]}
                continue
            if recusa := next((k for k in conta if k.startswith("recusado (R41)")), None):   # nada dele entrou: a marca ao lado, e o lote segue pendente
                guardar_recusado(arq, entrada / "importados", f"{recusa} · {conta[recusa]}")
                continue
            importados.append(Path(ret["lote"]).stem)
            arq = assinar_se_repetido(entrada / "importados", arq)   # 12/12/2026: o nome repetido não apaga o registro
            arq.rename(entrada / "importados" / arq.name)
            # 11/12/2026: o arquivo movido ganha a hora da importação (a gravação só leva o que mudou desde o início do
            # ciclo; com a data antiga, o registro em importados/ não chegava ao repositório), como na análise externa
            os.utime(entrada / "importados" / arq.name)
    a = avaliar(bib, cer, pasta, importados=tuple(importados))
    agora = datetime.now(timezone.utc).isoformat()
    for i, m, enc, dec, mot, link in a["achados"]:
        diario.emitir("achado.descartado", "expurgo-sistema", {"id": i, "motor": m, "encontrado_em": enc, "decisao": dec,
                                                               "motivo": (mot or "")[:300], "link": link, "descartado_em": agora})
    for d in a["descartar"] + a["decididos"]:
        diario.emitir("documento.descartado", "expurgo-sistema", _sai(d))
    for d in a["vincular"]:
        _vinculo(diario, d, d["livro_id"], "manutenção (R36): documento da mesma oportunidade do livro")
    lotes = _lotes_do_chrome(pasta, a["chrome"])
    if importar:                                          # só com a caixa de entrada deste banco: nas travas, a pasta de verdade não é tocada
        for velho in a["lotes_a_sair"]:
            (pasta / SUBSTITUIDOS).mkdir(exist_ok=True)
            os.utime(velho.rename(pasta / SUBSTITUIDOS / velho.name))                      # a hora de agora: a gravação leva o que mudou no ciclo
    ao_chrome = len(a["chrome"]) if lotes else 0
    res.update(achados_descartados=len(a["achados"]), documentos_descartados=len(a["descartar"]), documentos_ja_decididos=len(a["decididos"]),
               documentos_vinculados=len(a["vincular"]), documentos_ao_chrome=ao_chrome, esperam_lote=len(a["chrome"]) - ao_chrome,
               lotes=[x.name for x in lotes], lotes_substituidos=len(a["lotes_a_sair"]) if importar else 0)
    if a["achados"] or a["descartar"] or a["decididos"]:
        from .expurgo_claude import registrar
        registrar({"achados_sem_livro": len(a["achados"]), "documentos_sem_uso": len(a["descartar"]),
                   "documentos_que_o_claude_ja_decidiu": len(a["decididos"]),
                   "documentos_vinculados_a_livro": len(a["vincular"]), "documentos_para_o_chrome": ao_chrome},
                  "manutenção do sistema (R36): leituras sem livro investigadas sem êxito liberadas; o sinal de oportunidade vai ao Chrome",
                  por="sistema")
    return res


def no_manutencao_expurgo(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem (R36): a manutenção do expurgo a cada passagem."""
    dados = Path(parametros.get("dados", "dados"))
    if not (dados / "biblioteca.db").exists():
        return []
    bib = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    cer = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True) if (dados / "cerebro.db").exists() else None
    pasta = Path(parametros.get("pasta", "verificacao/expurgo"))
    # 12/12/2026: a caixa de entrada dos vereditos é do banco ao lado dela (a mesma raiz: <raiz>/dados e
    # <raiz>/verificacao/expurgo). As travas rodam a passagem com um banco de teste e a pasta de verdade: importavam os
    # vereditos num banco descartável e os moviam para importados/, e o ciclo, logo depois, achava a caixa vazia
    importar = dados.resolve().parent == pasta.resolve().parent.parent
    # 11/12/2026: o ciclo em andamento não via os vereditos do expurgo enviados depois que ele partiu (só os importava ao ser
    # religado, numa execução nova): a cada passagem, os vereditos novos do repositório vêm para a pasta local, como os dos
    # livros (análise externa); os já importados ficam de fora. Só no ciclo de verdade (o trabalho do Eldorado marca
    # ELDORADO_INICIO_JOB): nas travas, a busca no repositório estourava o tempo da passagem de teste
    if importar and os.environ.get("ELDORADO_INICIO_JOB"):
        from .analise_externa import trazer_vereditos_novos
        (pasta / "vereditos" / "importados").mkdir(parents=True, exist_ok=True)
        trazer_vereditos_novos(pasta)
    try:
        res = executar(bib, cer, contexto.diario, pasta, importar=importar)
    finally:
        bib.close()
        if cer is not None:
            cer.close()
    return [{"manutencao_expurgo": res}]
