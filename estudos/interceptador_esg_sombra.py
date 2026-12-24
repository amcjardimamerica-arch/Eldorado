"""Fase 1 do novo Interceptador (R66): a SOMBRA de 2 semanas (titular, 22/12/2026: «Montar o teste»).

O novo piloto voa pelas empresas do universo (sede em Goiás, lucro real), ao lado do Interceptador atual, e SÓ ANOTA as
candidatas: não grava na Biblioteca nem no Cérebro, não cria oportunidade e não troca nada no ciclo. Lê a Biblioteca só
para consulta (os incentivos já registrados) e grava apenas em estudos/interceptador_esg_sombra/.

Cada rodada (o fluxo sombra-interceptador-esg, uma vez por dia):
  1. a primeira rodada voa antes pelas empresas que o Claude no Chrome já pesquisou (o conjunto de calibração), depois
     segue o universo na ordem do capital social, do maior para o menor;
  2. o voo de cada empresa (até 12 páginas, só leitura): o site oficial (pelo domínio do e-mail do cadastro, ou pelo nome),
     o mapa do site e as páginas de ESG, sustentabilidade, instituto, projetos e patrocínio; os incentivos registrados
     (Anexo I e Biblioteca); as sanções (CEIS e CNEP); cada sinal guarda só o trecho literal curto e o endereço (R35);
  3. a nota e a classe (estudos/interceptador_esg_prospeccao.py); as candidatas vão a candidatas.jsonl;
  4. as medidas: a precisão da nota e do capital nas 25, 50 e 100 primeiras entre as empresas conferidas no Chrome, a
     precisão das candidatas, os dias seguidos com a nota à frente, a cobertura e uma amostra para o Chrome conferir.
Os critérios da troca (Fase 2) são medidos e relatados; a troca nunca acontece sozinha.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import html
import importlib.util
import io
import json
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("prospeccao_esg_sombra", AQUI / "interceptador_esg_prospeccao.py")
P = sys.modules.setdefault("prospeccao_esg_sombra", importlib.util.module_from_spec(_spec))
_spec.loader.exec_module(P)

PASTA = AQUI / "interceptador_esg_sombra"
UNIVERSO = AQUI / "interceptador_esg_resultado" / "universo_go_lucro_real.csv.gz"
ENTIDADES = AQUI / "interceptador_esg_resultado" / "entidades_ligadas.json"
BIBLIOTECA = Path("dados/biblioteca.db")
INICIO, FIM = date(2026, 12, 22), date(2027, 1, 5)          # as 2 semanas da sombra
UA = {"User-Agent": "Mozilla/5.0 (compatible; Eldorado-pesquisa-social/1.0)", "Accept-Language": "pt-BR,pt;q=0.9"}
GENERICOS = re.compile(r"(?i)gmail|hotmail|yahoo|outlook|live\.|uol\.|bol\.|terra\.|icloud|globo\.|\big\.|msn\.|contab|escritorio|assessoria|consult")
ESG = re.compile(r"(?i)esg|sustentab|responsabilidade[-_ ]?social|social|instituto|fundac|comunidade|projeto|relatorio|relato-integrado|gri|patrocin|"
                 r"investimento[-_ ]social|edital|incentivad")
SINAIS = {
    "relatorio_sustentabilidade": re.compile(r"(?i)relat[óo]rio (de |anual de )?sustentabilidade|relato integrado|\bGRI\b|relat[óo]rio esg"),
    "programa_proprio": re.compile(r"(?i)(edital|chamamento|inscri[çc][õo]es abertas|sele[çc][ãa]o de projetos)[^.]{0,120}(projeto|social|cultural|esport)"),
    "patrocinio_declarado": re.compile(r"(?i)patroc[ií]n\w+[^.]{0,120}(projeto|cultura|esporte|social|lei de incentivo|rouanet)"),
    "pacto_global": re.compile(r"(?i)pacto global|un global compact"),
    "pro_etica": re.compile(r"(?i)pr[óo]-?[ée]tica"),
}
PAGINA_ESG = re.compile(r"(?i)esg|sustentab|responsabilidade[-_ ]?social|investimento[-_ ]social|comunidade")   # pelo endereço da página
TEXTO_ESG = re.compile(r"(?i)\besg\b|ambiental,? social e governan|responsabilidade social|investimento social privado")
GOIAS = re.compile(r"(?i)goi[áa]s|goi[âa]nia|an[áa]polis|aparecida de goi|rio verde|catal[ãa]o|itumbiara|jata[ií]")
TEMAS = {"crianca": r"crian[çc]a", "adolescente": r"adolescen", "idoso": r"idos[oa]", "esporte": r"esport", "cultura": r"cultur",
         "educacao": r"educa[çc]", "assistencia social": r"assist[êe]ncia social|vulnerab"}
LOG: list[str] = []


def log(m: str) -> None:
    LOG.append(f"{datetime.now(timezone.utc):%H:%M:%S} {m}")
    print(LOG[-1], flush=True)


def _norm(t: str) -> str:
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def buscar(url: str, limite: int = 1_500_000, tempo: int = 20) -> tuple[str, str] | None:
    """(endereço final, texto) ou None. Só leitura; nada é guardado além do trecho (R35)."""
    if not url.startswith(("http://", "https://")):
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=tempo) as r:
            tipo = r.headers.get("Content-Type", "")
            if "html" not in tipo and "xml" not in tipo and "text" not in tipo:
                return None
            return r.geturl(), r.read(limite).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
    except Exception:   # noqa: BLE001 — o site que não responde é só um sinal a menos
        return None


def texto_de(h: str) -> str:
    h = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", h))).strip()


def links_de(base: str, h: str) -> list[tuple[str, str]]:
    host = urllib.parse.urlsplit(base).netloc.lower().removeprefix("www.")
    saida = []
    for href, rot in re.findall(r'(?is)<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h):
        u = urllib.parse.urljoin(base, href.strip())
        if urllib.parse.urlsplit(u).netloc.lower().removeprefix("www.").endswith(host):
            saida.append((u, texto_de(rot)[:120]))
    return saida


def trecho(texto: str, m: re.Match) -> str:
    return texto[max(0, m.start() - 80): m.end() + 120].strip()[:250]


FREQ: dict[str, int] = {}          # quantas empresas do universo têm cada termo no nome (23/12/2026: só termo raro vira endereço)


def achar_site(e: dict) -> tuple[str, str] | None:
    """O site oficial: o domínio do e-mail do cadastro, se não for genérico e trouxer um termo RARO do nome; senão, o termo raro
    .com.br. 23/12/2026: com termos comuns («energia», «usina», «investimentos»), 158 empresas caíram em sites alheios."""
    tokens = [t.lower() for t in (P._tokens(e["fantasia"]) or P._tokens(e["razao"])) if FREQ.get(t, 0) <= 3]
    dom = (e.get("dominio_email") or "").lower()
    candidatos = []
    if dom and not GENERICOS.search(dom) and any(t[:6] in dom.replace("-", "") for t in tokens if len(t) >= 4):
        candidatos += [f"https://{dom}", f"https://www.{dom}"]
    for t in tokens[:2]:
        if len(t) >= 5:
            candidatos += [f"https://www.{t}.com.br", f"https://{t}.com.br"]
    for u in candidatos:
        r = buscar(u)
        if r and any(t in _norm(texto_de(r[1]))[:200000] for t in tokens[:2] if len(t) >= 4):
            return r
    return None


def voo(e: dict, sancionados: set[str], entidades: dict[str, str], incentivos: dict[str, dict]) -> dict:
    """O voo de uma empresa: os sinais com o trecho e o endereço; nenhuma escrita fora da sombra."""
    t0 = time.time()
    sinais: dict = {}
    provas: dict = {}
    if e["cnpj_basico"] in sancionados:
        sinais["riscos"] = ["ceis"]
        provas["riscos"] = {"fonte": "CEIS/CNEP (Portal da Transparência)"}
    if e["cnpj_basico"] in entidades:
        sinais["instituto"] = True
        provas["instituto"] = {"fonte": f"entidade ligada pelo nome raro (CNPJ raiz {entidades[e['cnpj_basico']]}), a conferir no Chrome"}
    site = achar_site(e)
    paginas = 0
    temas: set[str] = set()
    if site:
        base, h = site
        provas["site"] = base
        fila = [(u, r) for u, r in links_de(base, h) if ESG.search(u) or ESG.search(r)]
        mapa = buscar(urllib.parse.urljoin(base, "/sitemap.xml"))
        if mapa:
            fila += [(u, "") for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", mapa[1]) if ESG.search(u)][:40]
        vistos = {base}
        textos = [(base, texto_de(h))]
        for u, rot in fila:
            if u in vistos or paginas >= 11:
                continue
            vistos.add(u)
            if u.lower().endswith(".pdf"):
                relatorio = re.search(r"(?i)sustentab|\bgri\b|esg|relato[-_ ]?integrado|relat[oó]rio[-_ ]anual", u + " " + rot)
                if relatorio and "relatorio_sustentabilidade" not in provas:
                    sinais["relatorio_sustentabilidade"] = True
                    provas["relatorio_sustentabilidade"] = {"url": u, "trecho": rot or Path(urllib.parse.urlsplit(u).path).name}
                continue
            r = buscar(u)
            paginas += 1
            if r:
                textos.append((r[0], texto_de(r[1])))
        marcas = [t for t in P._tokens(e["fantasia"]) + P._tokens(e["razao"]) if len(t) >= 4][:3]
        proprio = re.compile(r"(?i)\b(instituto|funda[çc][ãa]o)\s+(\w+\s+){0,2}(" + "|".join(map(re.escape, marcas)) + r")\b") if marcas else None
        for url, tx in textos:
            if "pagina_esg" not in provas and PAGINA_ESG.search(urllib.parse.urlsplit(url).path) and (m := TEXTO_ESG.search(tx)):
                sinais["pagina_esg"] = True
                provas["pagina_esg"] = {"url": url, "trecho": trecho(tx, m)}
            if proprio and "instituto" not in provas and (m := proprio.search(_norm(tx).upper())):
                sinais["instituto"] = True
                provas["instituto"] = {"url": url, "trecho": trecho(_norm(tx), m)}
            for k, rx in SINAIS.items():
                if k not in provas and (m := rx.search(tx)):
                    sinais[k] = True
                    provas[k] = {"url": url, "trecho": trecho(tx, m)}
            if "patrocinio_declarado" in provas and "projeto_go_declarado" not in provas and (m := GOIAS.search(tx)) and re.search(r"(?i)projeto|social", tx):
                sinais["projeto_go_declarado"] = True
                provas["projeto_go_declarado"] = {"url": url, "trecho": trecho(tx, m)}
            n = _norm(tx)
            temas |= {k for k, rx in TEMAS.items() if re.search(rx, n)}
    if temas:
        sinais["temas"] = sorted(temas)
    inc = incentivos.get(e["cnpj_basico"], {})
    return {"sinais": sinais, "provas": provas, "incentivos": inc, "paginas": paginas + bool(site), "segundos": round(time.time() - t0, 1)}


def sancionados() -> set[str]:
    """As raízes de CNPJ no CEIS e no CNEP (Portal da Transparência, arquivo do dia; tenta os últimos 5 dias)."""
    saida: set[str] = set()
    for cadastro in ("ceis", "cnep"):
        for d in range(0, 6):
            dia = (date.today() - timedelta(days=d)).strftime("%Y%m%d")
            try:
                req = urllib.request.Request(f"https://portaldatransparencia.gov.br/download-de-dados/{cadastro}/{dia}", headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r:
                    dados = r.read()
                with zipfile.ZipFile(io.BytesIO(dados)) as z:
                    for nome in z.namelist():
                        leitor = csv.reader(io.TextIOWrapper(z.open(nome), "latin-1", errors="replace"), delimiter=";")
                        cab = [c.upper() for c in next(leitor, [])]
                        col = next((i for i, c in enumerate(cab) if "SANCIONADO" in c and ("CNPJ" in c or "CPF" in c)), None)
                        for row in leitor:
                            if col is not None and len(row) > col and len(d_ := re.sub(r"\D", "", row[col])) == 14:
                                saida.add(d_[:8])
                log(f"  {cadastro} de {dia}: lido")
                break
            except Exception as ex:   # noqa: BLE001
                if d == 5:
                    log(f"  {cadastro}: não lido ({ex})")
    return saida


def incentivos_da_biblioteca() -> dict[str, dict]:
    """Os incentivos já registrados na Biblioteca (só leitura)."""
    if not BIBLIOTECA.exists():
        return {}
    con = sqlite3.connect(f"file:{BIBLIOTECA}?mode=ro", uri=True)
    saida: dict[str, dict] = {}
    try:
        for cnpj, lei, ano, valor in con.execute("SELECT cnpj, lei, ano, valor FROM incentivo"):
            saida.setdefault(str(cnpj)[:8], {}).setdefault(lei, {})[int(ano or 0)] = float(valor or 0)
    finally:
        con.close()
    return saida


def _radar():
    spec = importlib.util.spec_from_file_location("radar_esg_sombra", AQUI / "interceptador_esg_radar.py")
    R = sys.modules.setdefault("radar_esg_sombra", importlib.util.module_from_spec(spec))
    spec.loader.exec_module(R)
    return R


def radar_por_empresa(universo: list[dict] | None = None) -> dict[str, list[dict]]:
    """23/12/2026 (titular: «Noticias e midia devem ser o foco»): as provas do radar de patrocínio (a notícia em Goiás que
    nomeia a empresa como patrocinadora ou apoiadora, ou a lista oficial de incentivadores da Lei Rouanet), por empresa."""
    arq = PASTA / "radar.jsonl"
    saida: dict[str, list[dict]] = {}
    if arq.exists():
        for linha in arq.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                x = json.loads(linha)
                saida.setdefault(x["cnpj_basico"], []).append(x)
    if universo and saida:
        # cada rodada reconfere a notícia guardada com a leitura de hoje (o filtro dos nomes, da política e de quem recebe
        # melhora com o tempo; a prova que não passa mais sai da conta, sem apagar o registro)
        R = _radar()
        U = R.Universo(universo)
        for c, provas in list(saida.items()):
            boas = []
            for x in provas:
                if x.get("tipo") != "noticia":
                    boas.append(x)
                    continue
                if c in R.empresas_no_trecho(U, x.get("trecho") or ""):
                    boas.append(x)
            saida[c] = boas
    return saida


def rotulos() -> dict[str, bool]:
    """As empresas já pesquisadas no Claude no Chrome (verificacao/empresas): atuação social ou canal de projeto."""
    neg = re.compile(r"(?i)^\s*(n[ãa]o\b|nenhum|sem\b|n/?d\b|—|-\s*$)")
    campos = ("pagina_esg", "instituto_ou_fundacao", "programas_proprios", "patrocinio_direto", "relatorio_sustentabilidade",
              "canal_para_projeto", "politica_investimento_social")
    rot: dict[str, bool] = {}
    for arq in sorted(Path("verificacao/empresas").glob("pesquisa-empresas-*.json")):
        if arq.name.endswith("-relatorio.json"):
            continue
        for emp in json.loads(arq.read_text(encoding="utf-8")).get("empresas", []):
            pos = any((v := (emp.get("campos") or {}).get(k)) and not neg.search(str(v)) for k in campos)
            for c in emp.get("cnpjs") or []:
                d = re.sub(r"\D", "", c)
                if len(d) == 14:
                    rot[d[:8]] = rot.get(d[:8], False) or pos
    return rot


def rotulos_nuvem() -> dict[str, bool]:
    """A conferência na nuvem (páginas públicas, sem o Chrome): fica à parte; a R66 mede a troca pela do Chrome."""
    arq = PASTA / "rotulos_nuvem.json"
    if not arq.exists():
        return {}
    return {e["cnpj_basico"]: bool(e["rotulo"]) for d in json.loads(arq.read_text(encoding="utf-8")).get("dias", []) for e in d.get("empresas", [])}


def precisao(ordem: list[str], rot: dict[str, bool], k: int) -> float | None:
    r = [c for c in ordem if c in rot][:k]
    return round(sum(rot[c] for c in r) / len(r), 3) if r else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--empresas", type=int, default=400)
    ap.add_argument("--minutos", type=int, default=95)
    ap.add_argument("--simultaneos", type=int, default=10)
    a = ap.parse_args()
    PASTA.mkdir(parents=True, exist_ok=True)
    hoje = date.today()
    estado_arq, medidas_arq = PASTA / "estado.json", PASTA / "medidas.json"
    estado = json.loads(estado_arq.read_text(encoding="utf-8")) if estado_arq.exists() else {"voadas": {}}
    medidas = json.loads(medidas_arq.read_text(encoding="utf-8")) if medidas_arq.exists() else {"rodadas": []}
    if hoje > FIM:
        log(f"a sombra terminou em {FIM:%d/%m/%Y}: nada a voar; a decisão da troca está nas medidas")
        return 0
    prm = P.parametros()
    linhas = list(csv.DictReader(gzip.open(UNIVERSO, "rt", encoding="utf-8"), delimiter=";"))
    universo = [x for x in linhas if (x.get("natureza") or "2").startswith("2")]
    pos = {x["cnpj_basico"]: i for i, x in enumerate(universo)}
    for x in universo:
        for t in set(P._tokens(x["razao"])) | set(P._tokens(x["fantasia"])):
            FREQ[t] = FREQ.get(t, 0) + 1
    # o voo que caiu num site usado por outra empresa volta para a fila (é voado de novo com a regra do termo raro)
    hosts: dict[str, list[str]] = {}
    for c, v in estado["voadas"].items():
        if (site := (v.get("provas") or {}).get("site")):
            hosts.setdefault(urllib.parse.urlsplit(site).netloc.lower().removeprefix("www."), []).append(c)
    refazer = [c for cs in hosts.values() if len(cs) > 1 for c in cs]
    for c in refazer:
        estado["voadas"].pop(c, None)
    if refazer:
        log(f"{len(refazer)} voos com site compartilhado voltam para a fila")
    rot = rotulos()
    rot_nuvem = rotulos_nuvem()
    ent = {}
    if ENTIDADES.exists():
        for par in json.loads(ENTIDADES.read_text(encoding="utf-8")):
            ent.setdefault(par["mantenedora"], par["entidade"])
    inc = incentivos_da_biblioteca()
    sanc = sancionados()
    radar = radar_por_empresa(universo)
    n_rot = sum(1 for x in universo if x["cnpj_basico"] in rot)
    log(f"universo {len(universo)}, rotuladas {n_rot}, já voadas {len(estado['voadas'])}, sancionadas {len(sanc)}")
    calib = [x for x in universo if x["cnpj_basico"] in rot and x["cnpj_basico"] not in estado["voadas"]]
    resto = [x for x in universo if x["cnpj_basico"] not in rot and x["cnpj_basico"] not in estado["voadas"]]
    lote = (calib + resto)[: max(a.empresas, len(calib))]
    limite = time.time() + a.minutos * 60
    feitos = 0
    with ThreadPoolExecutor(a.simultaneos) as ex:
        futuros = {ex.submit(voo, x, sanc, ent, inc): x for x in lote}
        for f in as_completed(futuros):
            x = futuros[f]
            try:
                r = f.result()
            except Exception as er:   # noqa: BLE001
                r = {"sinais": {}, "provas": {"erro": str(er)[:200]}, "incentivos": {}, "paginas": 0, "segundos": 0}
            estado["voadas"][x["cnpj_basico"]] = {"em": hoje.isoformat(), **r}
            feitos += 1
            if time.time() > limite:
                log("tempo da rodada esgotado: o resto fica para a próxima")
                for g in futuros:
                    g.cancel()
                break
    log(f"voadas nesta rodada: {feitos}")

    # a nota de todas as voadas, com os sinais do voo
    caps = [float(x["capital_social"] or 0) for x in universo]
    cortes = P.cortes_de_decil(caps)
    notas, classes, candidatas = {}, {}, []
    classes_antigas: dict[str, str] = {}
    prm_antiga = {**prm, "classes": {**prm["classes"], "patrocinador_ativo": {**prm["classes"]["patrocinador_ativo"], "sinal_proprio_exigido": False}}}
    # 23/12/2026: o mesmo site para várias empresas (as cooperativas do Sicoob caíam todas em sicoob.com.br) repetia a mesma
    # prova em todas; o site compartilhado só conta para a de maior capital, e as outras ficam sem os sinais do site
    do_site: dict[str, str] = {}
    for x in universo:                       # o universo está na ordem do capital: a primeira de cada site é a maior
        v = estado["voadas"].get(x["cnpj_basico"])
        site = ((v or {}).get("provas") or {}).get("site")
        if site:
            do_site.setdefault(urllib.parse.urlsplit(site).netloc.lower().removeprefix("www."), x["cnpj_basico"])
    DO_SITE = {"pagina_esg", "relatorio_sustentabilidade", "programa_proprio", "patrocinio_declarado", "projeto_go_declarado", "pacto_global",
               "pro_etica", "temas"}
    compartilhadas = 0
    for x in universo:
        v = estado["voadas"].get(x["cnpj_basico"])
        provas_radar = radar.get(x["cnpj_basico"], [])
        if not v and not provas_radar:
            continue
        v = dict(v or {"sinais": {}, "provas": {}, "em": hoje.isoformat()})
        ded = {k: {int(a_): float(b) for a_, b in anos.items()} for k, anos in json.loads(x["deducoes_sociais"] or "{}").items()}
        for lei, anos in (v.get("incentivos") or {}).items():
            if lei == "Rouanet":
                ded.setdefault("salic_rouanet", {}).update({int(a_): float(b) for a_, b in anos.items()})
        sinais = dict(v.get("sinais") or {})
        site = (v.get("provas") or {}).get("site")
        if site and do_site.get(urllib.parse.urlsplit(site).netloc.lower().removeprefix("www.")) != x["cnpj_basico"]:
            sinais = {k: val for k, val in sinais.items() if k not in DO_SITE}
            if (v.get("provas") or {}).get("instituto", {}).get("url"):
                sinais.pop("instituto", None)
            compartilhadas += 1
        noticias = [r for r in provas_radar if P.prova_de_noticia_valida(r, hoje, prm)]   # recente e em Goiás (23/12/2026)
        salic = [r for r in provas_radar if r.get("tipo") == "salic"]
        if noticias or salic:
            v["provas"] = dict(v.get("provas") or {})
        if noticias:
            sinais["patrocinio_noticia"] = True
            v["provas"]["patrocinio_noticia"] = [{"url": r["url"], "veiculo": r.get("veiculo"), "titulo": r.get("titulo"), "trecho": r.get("trecho")}
                                                 for r in noticias[:3]]
        if salic:
            sinais["incentivador_rouanet"] = True
            v["provas"]["incentivador_rouanet"] = {"fonte": "SALIC (Ministério da Cultura)", "trecho": salic[0].get("trecho")}
        emp = P.Empresa(cnpj_basico=x["cnpj_basico"], razao=x["razao"], fantasia=x["fantasia"], uf="GO", natureza=x["natureza"],
                        capital=float(x["capital_social"] or 0), cnae=x["cnae"], estabelecimentos_go=int(x["estabelecimentos_go"] or 1),
                        inicio=x["inicio"], deducoes=ded, sinais=sinais)
        n = P.nota(emp, cortes, 2023, prm)            # o «recente»: o último ano publicado no Anexo I (2022) mais um
        notas[x["cnpj_basico"]], classes[x["cnpj_basico"]] = n, P.classe(n, prm)
        classes_antigas[x["cnpj_basico"]] = P.classe(n, prm_antiga)     # a conta sem o sinal próprio, guardada até 05/01/2027
        if x["natureza"] in prm["universo"]["naturezas_estatais"]:     # estatal: os motores e o Espião já buscam os editais dela (proposta, 4.5)
            classes[x["cnpj_basico"]] = classes_antigas[x["cnpj_basico"]] = "fora"
        if classes[x["cnpj_basico"]] in ("patrocinador_ativo", "esg_a_construir"):
            candidatas.append({"cnpj_basico": x["cnpj_basico"], "razao": x["razao"], "capital": emp.capital, "classe": classes[x["cnpj_basico"]],
                               "nota": n, "provas": v.get("provas", {}), "em": v.get("em")})
    voadas = [c for c in notas]
    por_nota = sorted(voadas, key=lambda c: -(notas[c]["total"] if notas[c] else -1))
    por_capital = sorted(voadas, key=lambda c: pos[c])
    faixas = {f"@{k}": {"nota": precisao(por_nota, rot, k), "capital": precisao(por_capital, rot, k)} for k in (25, 50, 100)}
    cand_rot = [c["cnpj_basico"] for c in candidatas if c["cnpj_basico"] in rot]
    prec_cand = round(sum(rot[c] for c in cand_rot) / len(cand_rot), 3) if cand_rot else None
    a_frente = bool(faixas["@50"]["nota"] is not None and faixas["@50"]["capital"] is not None and faixas["@50"]["nota"] > faixas["@50"]["capital"])
    seguidos = 0
    anteriores = [r for r in medidas["rodadas"] if r["dia"] != hoje.isoformat()]   # uma conta por dia, mesmo com 2 rodadas no dia
    for r in [*anteriores, {"a_frente_@50": a_frente}][::-1]:
        if not r.get("a_frente_@50"):
            break
        seguidos += 1
    campos = [len([k for k in (estado["voadas"].get(c, {}).get("sinais") or {}) if k != "temas"]) for c in voadas]
    decis = {}
    for c in voadas:
        d = 1 + sum(float(universo[pos[c]]["capital_social"] or 0) >= q for q in cortes)
        decis[d] = decis.get(d, 0) + 1
    todos = {**rot_nuvem, **rot}
    # a precisão por classe: o «ESG a construir» é, por desenho, quem ainda NÃO tem atuação social; a regra da troca soma as duas classes
    por_classe = {}
    for k in ("patrocinador_ativo", "esg_a_construir"):
        for nome, rr in (("chrome", rot), ("nuvem", rot_nuvem)):
            cs = [c["cnpj_basico"] for c in candidatas if c["classe"] == k and c["cnpj_basico"] in rr]
            por_classe[f"{k}:{nome}"] = {"conferidas": len(cs), "com_atuacao_social": sum(rr[c] for c in cs)}
    cand_n = [c["cnpj_basico"] for c in candidatas if c["cnpj_basico"] in rot_nuvem and c["cnpj_basico"] not in rot]
    nuvem = {"rotuladas": len(rot_nuvem), "positivas": sum(rot_nuvem.values()),
             "candidatas_rotuladas": len(cand_n), "precisao_das_candidatas": round(sum(rot_nuvem[c] for c in cand_n) / len(cand_n), 3) if cand_n else None,
             "faixas_com_chrome_e_nuvem": {f"@{k}": {"nota": precisao(por_nota, todos, k), "capital": precisao(por_capital, todos, k)} for k in (25, 50, 100)},
             "aviso": "não conta para o critério da troca (a R66 mede pela conferência do Chrome)"}
    rodada = {
        "dia": hoje.isoformat(), "voadas_na_rodada": feitos, "voadas_no_total": len(voadas), "universo": len(universo),
        "cobertura": round(len(voadas) / len(universo), 3), "voadas_por_decil_de_capital": dict(sorted(decis.items())),
        "com_site": sum(1 for c in voadas if (estado["voadas"].get(c, {}).get("provas") or {}).get("site")),
        "com_prova_do_radar": sum(1 for c in voadas if c in radar),
        "so_pelo_radar": sum(1 for c in voadas if c in radar and c not in estado["voadas"]),
        "sinais_por_voo": round(sum(campos) / len(campos), 2) if campos else 0,
        "classes": {k: sum(1 for v in classes.values() if v == k) for k in ("patrocinador_ativo", "esg_a_construir", "cadastro", "fora")},
        "precisao_nas_faixas": faixas, "rotuladas_voadas": sum(1 for c in voadas if c in rot),
        "precisao_das_candidatas": prec_cand, "candidatas_rotuladas": len(cand_rot), "a_frente_@50": a_frente, "dias_seguidos_a_frente": seguidos,
        "sancionadas_no_universo": sum(1 for x in universo if x["cnpj_basico"] in sanc),
        "conferencia_na_nuvem": nuvem,
        "site_compartilhado_sem_sinais": compartilhadas,
        "candidatas_por_classe": por_classe,
    }
    medidas["rodadas"] = [r for r in medidas["rodadas"] if r["dia"] != hoje.isoformat()] + [rodada]
    # 23/12/2026 (titular: «Mude a regra dos 60% e faça todos ajustes necessários»): cada classe pela sua régua, só pelo Chrome
    acertos = {"patrocinador_ativo": [rot[c["cnpj_basico"]] for c in candidatas if c["classe"] == "patrocinador_ativo" and c["cnpj_basico"] in rot],
               "esg_a_construir": [not rot[c["cnpj_basico"]] for c in candidatas if c["classe"] == "esg_a_construir" and c["cnpj_basico"] in rot]}
    medidas["criterios_da_troca"] = {**P.criterios_da_troca(acertos, seguidos, prm), "fim_da_sombra": FIM.isoformat(),
                                     "precisao_das_duas_classes_somadas": prec_cand,
                                     "regra": "a troca (Fase 2) só depois do fim da sombra, com os critérios cumpridos, e com aviso à titular (R66; "
                                              "regra dos 60% por classe desde 23/12/2026)"}
    # 24/12/2026 (titular: «Aplicar no Interceptor»): a conta antiga (sem exigir o sinal próprio) fica ao lado até o relatório final
    mudaram = sorted(c for c in voadas if classes_antigas.get(c) == "patrocinador_ativo" and classes.get(c) != "patrocinador_ativo")
    ac_ant = {"patrocinador_ativo": [rot[c] for c in voadas if classes_antigas.get(c) == "patrocinador_ativo" and c in rot],
              "esg_a_construir": [not rot[c] for c in voadas if classes_antigas.get(c) == "esg_a_construir" and c in rot]}
    medidas["criterios_da_troca_sem_sinal_proprio"] = {
        **P.criterios_da_troca(ac_ant, seguidos, prm),
        "regra_anterior": "até 24/12/2026: a afinidade (com a lista da Lei Rouanet) bastava, sem sinal da própria empresa",
        "sairam_do_patrocinador_ativo": [{"cnpj_basico": c, "classe_hoje": classes.get(c), "chrome": rot.get(c)} for c in mudaram]}
    medidas["criterios_da_troca_ate_22_12"] = {
        "regra_revogada": "60% das duas classes somadas (substituída em 23/12/2026 pela régua de cada classe)",
        "precisao_das_duas_classes_somadas": prec_cand, "cumpriria": bool(prec_cand is not None and prec_cand >= 0.6 and seguidos >= 7)}
    medidas["registro"] = LOG[-60:]
    # a amostra do dia é sorteada SEM olhar a nota (o sha256 do CNPJ com o dia), entre as voadas ainda sem conferência
    sem_rotulo = [c for c in voadas if c not in rot and c not in rot_nuvem and classes.get(c) != "fora"]
    sorteio = sorted(sem_rotulo, key=lambda c: hashlib.sha256((c + hoje.isoformat()).encode()).hexdigest())[:20]
    (PASTA / "amostra_chrome.json").write_text(json.dumps({
        "o_que_e": "A amostra do dia para o Claude no Chrome conferir (R66, sombra): para cada empresa, se tem atuação social, ESG, instituto ou "
                   "canal de projeto. O resultado entra como pesquisa de empresas (verificacao/empresas/pesquisa-empresas-*.json) e vira rótulo.",
        "dia": hoje.isoformat(), "sorteio": "os 20 primeiros das voadas sem conferência, pela ordem do sha256(cnpj+dia), sem olhar a nota",
        "empresas": [{"cnpj_basico": c, "razao": universo[pos[c]]["razao"], "fantasia": universo[pos[c]]["fantasia"],
                      "municipio_rfb": universo[pos[c]]["municipio"], "cnae": universo[pos[c]]["cnae"]} for c in sorteio]},
        ensure_ascii=False, indent=1), encoding="utf-8")
    with open(PASTA / "candidatas.jsonl", "w", encoding="utf-8") as f:
        for c in sorted(candidatas, key=lambda c: -c["nota"]["total"]):
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    estado_arq.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    medidas_arq.write_text(json.dumps(medidas, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"fim: {len(voadas)} voadas, {len(candidatas)} candidatas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
