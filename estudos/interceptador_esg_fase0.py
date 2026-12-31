"""Fase 0 do novo Interceptador (R66): o estudo do universo de Goiás no lucro real. Roda no GitHub (o fluxo
estudo-interceptador-esg), no ramo separado; não toca a produção, os bancos nem o Interceptador atual.

O que faz, por fluxo e sem guardar a base do CNPJ:
  1. descobre, no compartilhamento público da Receita (WebDAV), o mês mais recente do CNPJ e os arquivos do regime
     tributário (a relação da ECF por forma de tributação);
  2. lê a lista do lucro real (CNPJ e ano) e o Anexo I da Portaria RFB 319/2023 (as deduções sociais do IRPJ);
  3. Estabelecimentos: as matrizes ativas com sede em Goiás (e, das que estão no lucro real, os estabelecimentos em Goiás);
  4. Simples: quem está hoje no Simples ou no MEI;
  5. Empresas: o capital social, a natureza jurídica e o porte;
  6. monta o universo (prospeccao.no_universo), ordena pelo capital, liga os institutos às mantenedoras, dá a nota
     inicial (só com sinais oficiais, sem o voo) e mede:
       - o erro do sinal indireto: o capital social como previsão do lucro real (precisão e cobertura por faixa);
       - a calibração nas 825 empresas pesquisadas no Chrome em 18/11/2026: a ordem pela nota contra a ordem só pelo capital.
Saída (em estudos/interceptador_esg_resultado/): resumo.json, descoberta.json e universo_go_lucro_real.csv.gz (abaixo de 95 MB, R33).
"""
from __future__ import annotations

import argparse
import base64
import csv
import gzip
import importlib.util
import io
import json
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("prospeccao_esg", AQUI / "interceptador_esg_prospeccao.py")
P = sys.modules.setdefault("prospeccao_esg", importlib.util.module_from_spec(_spec))
_spec.loader.exec_module(P)

HOST = "https://arquivos.receitafederal.gov.br"
COMPARTILHAMENTOS = ["gn672Ad4CF8N6TK", "MPPfFit7g7zdA8C", "YggdBLfdninEJX9"]   # os tokens públicos citados pelos projetos do GitHub
ANEXO_I = ["https://www.gov.br/receitafederal/dados/Anexo_I_Portaria_RFB_319_2023/@@download/file",
           "https://www.gov.br/receitafederal/dados/Anexo_I-A_Portaria_319_2023/@@download/file"]
csv.field_size_limit(10**8)
UA = {"User-Agent": "Mozilla/5.0 (estudo de dados abertos)"}
LOG: list[str] = []


def log(msg: str) -> None:
    linha = f"{datetime.now(timezone.utc):%H:%M:%S} {msg}"
    LOG.append(linha)
    print(linha, flush=True)


# ---------------------------------------------------------------- a descoberta no WebDAV público da Receita
def _auth(token: str) -> dict:
    return {**UA, "Authorization": "Basic " + base64.b64encode(f"{token}:".encode()).decode()}


def listar(token: str, caminho: str = "/") -> list[tuple[str, bool, int]]:
    """PROPFIND Depth 1: (caminho, é pasta, tamanho)."""
    url = f"{HOST}/public.php/webdav{urllib.parse.quote(caminho)}"
    req = urllib.request.Request(url, method="PROPFIND", headers={**_auth(token), "Depth": "1"})
    for n in range(1, 5):                     # 22/12/2026: num executor a Receita não respondeu; tenta de novo com espera
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                xml = r.read()
            break
        except Exception:   # noqa: BLE001
            if n == 4:
                raise
            time.sleep(30 * n)
    ns = {"d": "DAV:"}
    itens = []
    for resp in ElementTree.fromstring(xml).findall("d:response", ns):
        href = urllib.parse.unquote(resp.findtext("d:href", "", ns))
        rel = href.split("/public.php/webdav", 1)[-1] or "/"
        if rel.rstrip("/") == caminho.rstrip("/"):
            continue
        pasta = resp.find(".//d:resourcetype/d:collection", ns) is not None
        tam = int(resp.findtext(".//d:getcontentlength", "0", ns) or 0)
        itens.append((rel, pasta, tam))
    return itens


def varrer(token: str, profundidade: int = 4) -> list[tuple[str, bool, int]]:
    """A árvore do compartilhamento, até a profundidade dada, sem descer nas pastas mensais antigas."""
    vistos, fila = [], [("/", 0)]
    while fila:
        cam, nivel = fila.pop(0)
        try:
            itens = listar(token, cam)
        except Exception as e:   # noqa: BLE001 — a descoberta registra e segue
            log(f"  {token} {cam}: {e}")
            continue
        vistos += itens
        pastas = [i for i in itens if i[1]]
        mensais = sorted([i for i in pastas if re.search(r"/20\d\d-\d\d/?$", i[0])])
        outras = [i for i in pastas if i not in mensais]
        for c, _, _ in outras + mensais[-1:]:
            if nivel + 1 < profundidade:
                fila.append((c, nivel + 1))
    return vistos


def descobrir() -> dict:
    achados: dict = {"compartilhamentos": {}, "cnpj": None, "regime": []}
    for tk in COMPARTILHAMENTOS:
        try:
            arvore = varrer(tk)
        except Exception as e:   # noqa: BLE001
            log(f"compartilhamento {tk}: {e}")
            continue
        achados["compartilhamentos"][tk] = [f"{'D' if d else 'F'} {c} {t}" for c, d, t in arvore][:400]
        arquivos = [(c, t) for c, d, t in arvore if not d]
        est = sorted(c for c, _ in arquivos if re.search(r"/Estabelecimentos\d\.zip$", c))
        if est and not achados["cnpj"]:
            pasta = est[-1].rsplit("/", 1)[0]
            nomes = {c.rsplit("/", 1)[1]: c for c, _ in arquivos if c.startswith(pasta + "/")}
            achados["cnpj"] = {"token": tk, "pasta": pasta, "arquivos": sorted(nomes)}
        for c, t in arquivos:
            baixo = c.lower()
            if re.search(r"regime|tributa|lucro|ecf", baixo) and re.search(r"real", baixo) and baixo.endswith((".zip", ".csv")):
                achados["regime"].append({"token": tk, "caminho": c, "tamanho": t})
    return achados


def baixar(url_ou_par, destino: Path, tentativas: int = 4) -> Path:
    """Baixa para o disco (o zip precisa do índice no fim). url_ou_par: URL, ou (token, caminho) do WebDAV."""
    for n in range(1, tentativas + 1):
        try:
            if isinstance(url_ou_par, tuple):
                tk, cam = url_ou_par
                req = urllib.request.Request(f"{HOST}/public.php/webdav{urllib.parse.quote(cam)}", headers=_auth(tk))
            else:
                req = urllib.request.Request(url_ou_par, headers=UA)
            with urllib.request.urlopen(req, timeout=600) as r, open(destino, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            log(f"  baixado {destino.name}: {destino.stat().st_size / 1e6:.1f} MB")
            return destino
        except Exception as e:   # noqa: BLE001
            log(f"  falha {n} em {destino.name}: {e}")
            time.sleep(20 * n)
    raise RuntimeError(f"não baixou {destino.name}")


def em_paralelo(tk: str, pasta: str, nomes: list[str], tmp: Path, simultaneos: int = 4):
    """Baixa vários arquivos ao mesmo tempo (a Receita limita a velocidade por conexão) e os entrega na ordem, um a um;
    quem usa apaga cada arquivo depois de ler."""
    with ThreadPoolExecutor(simultaneos) as ex:
        futuros = [(n, ex.submit(baixar, (tk, f"{pasta}/{n}"), tmp / n)) for n in nomes]
        for n, f in futuros:
            yield n, f.result()


def _separador(amostra: str) -> str:
    return max((";", ",", "\t", "|"), key=amostra.count)


def linhas_csv(arquivo: Path, encoding: str = "latin-1", separador: str | None = None):
    """As linhas do CSV (dentro do zip ou solto). O separador é detectado pela amostra, salvo quando dado (o CNPJ usa ';')."""
    def ler(f):
        txt = io.TextIOWrapper(f, encoding, errors="replace", newline="")
        sep = separador
        if sep is None:
            sep = _separador(txt.read(65536))
            txt.seek(0)
        yield from csv.reader(txt, delimiter=sep, quotechar='"')
    if zipfile.is_zipfile(arquivo):
        with zipfile.ZipFile(arquivo) as z:
            for nome in z.namelist():
                with z.open(nome) as bruto:
                    yield from ler(io.BufferedReader(bruto) if separador else io.BytesIO(bruto.read()))
    else:
        with open(arquivo, "rb") as f:
            yield from ler(f)


def amostra_texto(arquivo: Path, n: int = 6) -> list[str]:
    """As primeiras linhas, cruas, para o registro (o leiaute da Receita não está no metadado)."""
    try:
        if zipfile.is_zipfile(arquivo):
            with zipfile.ZipFile(arquivo) as z, z.open(z.namelist()[0]) as f:
                bruto = f.read(4000)
        else:
            bruto = arquivo.read_bytes()[:4000]
        return bruto.decode("utf-8", errors="replace").splitlines()[:n]
    except Exception as e:   # noqa: BLE001
        return [f"sem amostra: {e}"]


def _num(v: str) -> float:
    v = (v or "").strip()
    if not v:
        return 0.0
    if "," in v:
        v = v.replace(".", "").replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- a leitura das fontes
def _raiz(valor: str) -> str | None:
    d = re.sub(r"\D", "", valor or "")
    if len(d) == 14:
        return d[:8]
    if len(d) in (7, 8) and (valor or "").strip().replace(".", "").isdigit():
        return d.zfill(8)
    return None


def ler_lucro_real(arquivo: Path) -> dict[str, int]:
    """cnpj_basico -> o ano mais recente no lucro real. Leitura tolerante: pelo cabeçalho (a coluna com «cnpj», a do ano e a
    da forma), ou, sem cabeçalho, o primeiro campo com 14 dígitos e o primeiro 20xx; se a linha diz a forma, só a que tem REAL."""
    anos: dict[str, int] = {}
    linhas = linhas_csv(arquivo)
    cab = [c.strip().lower() for c in next(linhas, [])]
    ic = next((i for i, c in enumerate(cab) if "cnpj" in c and "scp" not in c), None)
    ia = next((i for i, c in enumerate(cab) if "ano" in c), None)
    iforma = next((i for i, c in enumerate(cab) if "forma" in c or "tribut" in c), None)
    log(f"  regime, cabeçalho: {cab[:8]} (cnpj={ic}, ano={ia}, forma={iforma})")
    if ic is None:
        linhas = linhas_csv(arquivo)
    for row in linhas:
        if ic is not None and len(row) > ic:
            b = _raiz(row[ic])
            ano = int(re.sub(r"\D", "", row[ia])[:4] or 0) if ia is not None and len(row) > ia else 0
            forma = row[iforma].upper() if iforma is not None and len(row) > iforma else ""
        else:
            b = next((r for c in row if (r := _raiz(c)) and len(re.sub(r"\D", "", c)) == 14), None)
            ano = next((int(c) for c in row if re.fullmatch(r"\s*20\d\d\s*", c)), 0)
            forma = " ".join(c for c in row if re.search(r"(?i)lucro|presumido|arbitrado", c)).upper()
        if not b or (forma and re.search(r"PRESUMIDO|ARBITRADO|IMUNE|ISENT", forma) and "REAL" not in forma):
            continue
        anos[b] = max(anos.get(b, 0), ano)
    return anos


def ler_anexo_i(arquivo: Path, chaves: list[str]) -> tuple[dict[str, dict[str, dict[int, float]]], set[str], dict]:
    """O Anexo I: as deduções sociais por CNPJ (só lucro real) e o conjunto dos CNPJs no lucro real."""
    ded: dict[str, dict[str, dict[int, float]]] = defaultdict(lambda: defaultdict(dict))
    real: set[str] = set()
    info = Counter()
    linhas = linhas_csv(arquivo, "utf-8")
    cab = [c.strip().lower() for c in next(linhas)]
    ix = {c: i for i, c in enumerate(cab)}
    if "cnpj" not in ix:
        linhas = linhas_csv(arquivo, "latin-1")
        cab = [c.strip().lower() for c in next(linhas)]
        ix = {c: i for i, c in enumerate(cab)}
    info["colunas"] = len(cab)
    for row in linhas:
        if len(row) < len(cab):
            continue
        raiz = _raiz(row[ix.get("cnpj", 0)])
        if not raiz:
            continue
        cnpj = raiz + "000000"
        forma = row[ix["forma_trib"]].upper() if "forma_trib" in ix else ""
        ano = int(_num(row[ix["f0000_ano"]])) if "f0000_ano" in ix else 0
        info[f"forma:{forma[:30]}"] += 1
        info[f"ano:{ano}"] += 1
        if "REAL" in forma or forma.strip() in {"1", "2"}:   # o código 1/2 (real anual/trimestral) se a coluna vier codificada
            real.add(cnpj[:8])
        for k in chaves:
            if k in ix and (v := _num(row[ix[k]])) > 0:
                ded[cnpj[:8]][k][ano] = ded[cnpj[:8]][k].get(ano, 0) + v
    return {k: dict(v) for k, v in ded.items()}, real, dict(info.most_common(40))


# ---------------------------------------------------------------- a calibração com a pesquisa das 825 empresas
CAMPOS_POSITIVOS = ("pagina_esg", "instituto_ou_fundacao", "programas_proprios", "patrocinio_direto", "relatorio_sustentabilidade",
                    "canal_para_projeto", "politica_investimento_social")
NEGA = re.compile(r"(?i)^\s*(n[ãa]o\b|nenhum|sem\b|n/?d\b|—|-\s*$)")


def rotulos_chrome(pasta: Path) -> dict[str, bool]:
    """raiz do CNPJ -> a pesquisa no Chrome achou atuação social ou canal de projeto (True) ou não (False)."""
    rot: dict[str, bool] = {}
    for arq in sorted(pasta.glob("pesquisa-empresas-grupo-*-2026-11-18.json")):
        for e in json.loads(arq.read_text(encoding="utf-8")).get("empresas", []):
            campos = e.get("campos") or {}
            pos = any((v := campos.get(k)) and not NEGA.search(str(v)) for k in CAMPOS_POSITIVOS)
            for c in e.get("cnpjs") or []:
                d = re.sub(r"\D", "", c)
                if len(d) == 14:
                    rot[d[:8]] = rot.get(d[:8], False) or pos
    return rot


def precisao_em(ordem: list[str], rot: dict[str, bool], k: int) -> float | None:
    rotulados = [c for c in ordem if c in rot][:k]
    return round(sum(rot[c] for c in rotulados) / len(rotulados), 3) if rotulados else None


# ---------------------------------------------------------------- o estudo
def conta_das_empresas(go: dict[str, dict], emp: dict[str, tuple]) -> dict:
    """31/12/2026: no universo de 22/12, 744 empresas (6,4%, todas numa mesma faixa de CNPJ) ficaram sem razão, natureza e capital
    porque um dos dez arquivos não foi lido, e nada avisou: iam ao fim da fila com capital zero. A conta fica no resumo e no registro."""
    faltam = sorted(b for b, g in go.items() if "inicio" in g and b not in emp)
    if faltam:
        log(f"  ATENÇÃO: {len(faltam)} empresas sem razão, natureza e capital (de {faltam[0]} a {faltam[-1]}): falta ler um arquivo")
    return {"lidas": len(emp), "sem_cadastro": len(faltam), "faixa_sem_cadastro": faltam[:1] + faltam[-1:]}


def pares_com_nome(pares: list[tuple[str, str]], entidades: list) -> list[dict]:
    """O vínculo da entidade com a mantenedora leva o nome da entidade (31/12/2026: sem o nome, ninguém confere o vínculo)."""
    nome_da = {e.cnpj_basico: e.razao for e in entidades}
    return [{"entidade": a, "nome": nome_da.get(a, ""), "mantenedora": m} for a, m in pares]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default=str(AQUI / "interceptador_esg_resultado"))
    ap.add_argument("--tmp", default="/tmp/fase0_esg")
    ap.add_argument("--pesquisa", default="verificacao/empresas")
    a = ap.parse_args()
    saida, tmp = Path(a.saida), Path(a.tmp)
    saida.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    prm = P.parametros()
    hoje = date.today()
    resumo: dict = {"gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "regra": "R66 (Fase 0)", "etapas": {}}

    def gravar():
        resumo["registro"] = LOG[-300:]
        (saida / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")

    log("1. descoberta")
    desc = descobrir()
    (saida / "descoberta.json").write_text(json.dumps(desc, ensure_ascii=False, indent=1), encoding="utf-8")
    resumo["etapas"]["descoberta"] = {"cnpj": desc["cnpj"], "regime": desc["regime"]}
    gravar()

    log("2. lucro real (ECF) e Anexo I")
    anos_real: dict[str, int] = {}
    vistos_regime: set[str] = set()
    for r in desc["regime"]:
        if Path(r["caminho"]).name in vistos_regime:
            continue
        if not r["caminho"].lower().endswith(".zip"):          # o dicionário: só o conteúdo, para o registro
            vistos_regime.add(Path(r["caminho"]).name)
            d = baixar((r["token"], r["caminho"]), tmp / Path(r["caminho"]).name)
            resumo.setdefault("amostras", {})[Path(r["caminho"]).name] = amostra_texto(d, 40)
            continue
        vistos_regime.add(Path(r["caminho"]).name)
        arq = baixar((r["token"], r["caminho"]), tmp / Path(r["caminho"]).name.replace(" ", "_"))
        resumo.setdefault("amostras", {})[Path(r["caminho"]).name] = amostra_texto(arq)
        for b, ano in ler_lucro_real(arq).items():
            anos_real[b] = max(anos_real.get(b, 0), ano)
        arq.unlink()
    resumo["etapas"]["ecf"] = {"arquivos": len(desc["regime"]), "empresas_lucro_real_brasil": len(anos_real),
                               "anos": dict(Counter(anos_real.values()).most_common())}
    deducoes, real_anexo, info_anexo = {}, set(), {}
    for url in ANEXO_I:
        try:
            arq = baixar(url, tmp / "anexo_i.csv", tentativas=2)
            resumo.setdefault("amostras", {})[url] = amostra_texto(arq, 3)
            d, r, info = ler_anexo_i(arq, prm["deducoes_sociais"])
            for b, leis in d.items():
                for lei, anos in leis.items():
                    deducoes.setdefault(b, {}).setdefault(lei, {}).update(anos)
            real_anexo |= r
            info_anexo[url] = info
        except Exception as e:   # noqa: BLE001
            log(f"  Anexo I {url}: {e}")
    resumo["etapas"]["anexo_i"] = {"empresas_lucro_real": len(real_anexo), "com_deducao_social": len(deducoes), "leitura": info_anexo}
    gravar()
    if not desc["cnpj"]:
        log("sem a pasta do CNPJ: o estudo para aqui (ver descoberta.json)")
        gravar()
        return 1
    tk, pasta = desc["cnpj"]["token"], desc["cnpj"]["pasta"]
    prova = set(anos_real) | real_anexo

    log("3. Estabelecimentos (matrizes ativas em Goiás)")
    go: dict[str, dict] = {}                 # as matrizes ativas em Goiás (dados completos só para as que têm prova)
    est_go: Counter = Counter()              # estabelecimentos ativos em Goiás por raiz (das que têm prova)
    cnae_fin = tuple(prm["universo"]["lucro_real_por_lei_cnae"])
    nomes_est = [n for n in desc["cnpj"]["arquivos"] if re.match(r"Estabelecimentos\d\.zip$", n)]
    for nome, arq in em_paralelo(tk, pasta, nomes_est, tmp):
        for row in linhas_csv(arq, separador=";"):
            if len(row) < 28 or row[19] != "GO" or row[5] != "02":
                continue
            b = row[0]
            if b in prova or row[11].startswith(cnae_fin):
                est_go[b] += 1
            if row[3] == "1":
                if b in prova or row[11].startswith(cnae_fin):
                    email = row[27].lower()
                    dom = email.split("@", 1)[1] if "@" in email else ""
                    go[b] = {"fantasia": row[4], "inicio": row[10], "cnae": row[11], "municipio": row[20], "dominio_email": dom}
                else:
                    go[b] = {"cnae": row[11]}
        arq.unlink()
        log(f"  {nome}: {len(go)} matrizes ativas em GO até agora")
    resumo["etapas"]["estabelecimentos"] = {"matrizes_ativas_go": len(go), "com_prova_ou_financeira": sum(1 for v in go.values() if "inicio" in v)}
    gravar()

    log("4. Simples e MEI hoje")
    simples: set[str] = set()
    for _nome, arq in em_paralelo(tk, pasta, [n for n in desc["cnpj"]["arquivos"] if re.match(r"Simples.*\.zip$", n)], tmp):
        for row in linhas_csv(arq, separador=";"):
            if len(row) >= 5 and row[0] in go and ("S" in (row[1], row[4])):
                simples.add(row[0])
        arq.unlink()
    resumo["etapas"]["simples"] = {"matrizes_go_no_simples_ou_mei": len(simples)}
    gravar()

    log("5. Empresas (capital social e natureza)")
    emp: dict[str, tuple] = {}
    for _nome, arq in em_paralelo(tk, pasta, [n for n in desc["cnpj"]["arquivos"] if re.match(r"Empresas\d\.zip$", n)], tmp):
        for row in linhas_csv(arq, separador=";"):
            if len(row) >= 6 and row[0] in go:
                emp[row[0]] = (row[1], row[2], _num(row[4]), row[5])
        arq.unlink()
    resumo["etapas"]["empresas"] = conta_das_empresas(go, emp)
    gravar()

    log("6. universo, ordem, entidades, nota e medidas")
    resumo["etapas"]["ano_de_referencia_da_nota"] = None
    univ: list = []
    entidades: list = []
    for b, g in go.items():
        razao, nat, cap, porte = emp.get(b, ("", "", 0.0, ""))
        e = P.Empresa(cnpj_basico=b, razao=razao, fantasia=g.get("fantasia", ""), uf="GO", natureza=nat, capital=cap, cnae=g.get("cnae", ""),
                      estabelecimentos_go=est_go.get(b, 1), inicio=g.get("inicio", ""), ano_ecf=anos_real.get(b) or None,
                      anexo_i=b in real_anexo, simples_hoje=b in simples, deducoes=deducoes.get(b, {}))
        entra, motivo = P.no_universo(e, hoje.year, prm)
        if entra:
            e.sinais["porte"] = porte
            e.sinais["dominio_email"] = g.get("dominio_email", "")
            univ.append((e, motivo))
        elif nat in prm["entidades"]["naturezas"]:
            entidades.append(e)
    ordem = [e for e, _ in sorted(univ, key=lambda t: (-t[0].capital, -t[0].estabelecimentos_go, t[0].inicio or "9999"))]
    motivos = Counter(m.split(" de ")[0] if m.startswith("lucro real na ECF") else m for _, m in univ)
    cortes = P.cortes_de_decil([e.capital for e in ordem])
    ano_ref = 1 + max((a_ for e in ordem for anos in e.deducoes.values() for a_ in anos), default=hoje.year - 1)   # o «recente» pelo último ano publicado
    notas = {e.cnpj_basico: P.nota(e, cortes, ano_ref, prm) for e in ordem}
    classes = Counter(P.classe(n, prm) for n in notas.values())
    resumo["etapas"]["ano_de_referencia_da_nota"] = ano_ref
    pares = P.vincular_entidades(entidades, ordem, prm)

    # o erro do sinal indireto: o capital social prevê o lucro real? (matrizes ativas em GO fora do Simples e do MEI)
    base = [(emp.get(b, ("", "", 0.0, ""))[2], b in prova) for b in go if b not in simples]
    total_real = sum(r for _, r in base)
    faixas = {}
    for corte in (1e5, 1e6, 5e6, 1e7, 5e7, 1e8, 5e8):
        sel = [r for c, r in base if c >= corte]
        faixas[f"capital >= R$ {corte:,.0f}".replace(",", ".")] = {
            "empresas": len(sel), "no_lucro_real": sum(sel),
            "precisao": round(sum(sel) / len(sel), 3) if sel else None,
            "cobertura": round(sum(sel) / total_real, 3) if total_real else None}

    # a calibração: a ordem pela nota (só sinais oficiais) contra a ordem só pelo capital, nas 825 empresas do Chrome
    rot = rotulos_chrome(Path(a.pesquisa))
    por_nota = [c for c, _ in sorted(((b, n["total"]) for b, n in notas.items() if n), key=lambda t: -t[1])]
    por_capital = [e.cnpj_basico for e in ordem]
    calib = {"rotuladas_no_universo": sum(1 for b in por_capital if b in rot), "positivas": sum(1 for b in por_capital if rot.get(b))}
    for k in (25, 50, 100):
        calib[f"precisao@{k}"] = {"nota": precisao_em(por_nota, rot, k), "capital": precisao_em(por_capital, rot, k)}

    resumo["etapas"]["universo"] = {
        "empresas": len(ordem), "por_prova": dict(motivos), "classes_iniciais": dict(classes),
        "com_deducao_social": sum(1 for e in ordem if e.deducoes),
        "entidades_ligadas_a_mantenedora": len(pares), "entidades_sem_mantenedora_fora": len(entidades) - len(pares),
        "capital_decis": cortes,
        "primeiras_50": [{"cnpj_basico": e.cnpj_basico, "razao": e.razao, "capital": e.capital, "cnae": e.cnae, "municipio": go[e.cnpj_basico].get("municipio"),
                          "prova": m, "nota": notas[e.cnpj_basico]} for e, m in sorted(univ, key=lambda t: -t[0].capital)[:50]],
    }
    resumo["etapas"]["sinal_indireto_capital"] = {"matrizes_go_fora_do_simples": len(base), "no_lucro_real": total_real, "faixas": faixas}
    resumo["etapas"]["calibracao_825"] = calib

    with gzip.open(saida / "universo_go_lucro_real.csv.gz", "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["posicao", "cnpj_basico", "razao", "fantasia", "capital_social", "natureza", "cnae", "municipio", "estabelecimentos_go",
                    "inicio", "prova_lucro_real", "ano_ecf", "deducoes_sociais", "nota", "classe", "dominio_email"])
        prova_de = {e.cnpj_basico: m for e, m in univ}
        for i, e in enumerate(ordem, 1):
            n = notas[e.cnpj_basico]
            w.writerow([i, e.cnpj_basico, e.razao, e.fantasia, f"{e.capital:.2f}", e.natureza, e.cnae, go[e.cnpj_basico].get("municipio"),
                        e.estabelecimentos_go, e.inicio, prova_de[e.cnpj_basico], e.ano_ecf or "", json.dumps(e.deducoes, ensure_ascii=False),
                        n["total"] if n else "", P.classe(n, prm), e.sinais.get("dominio_email", "")])
    with open(saida / "entidades_ligadas.json", "w", encoding="utf-8") as f:
        json.dump(pares_com_nome(pares, entidades), f, ensure_ascii=False, indent=1)
    log(f"fim: {len(ordem)} empresas no universo")
    gravar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
