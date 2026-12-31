"""Portais de transparência das prefeituras (sistema NucleoGov): convênios e transferências concedidas, parcerias e termos, com a página de cada um e os anexos. Só o que a página pública mostra, com pausa."""
import hashlib, json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
S, T = Path(sys.argv[1]), Path(sys.argv[2]); S.mkdir(parents=True, exist_ok=True); D = T / "docs"; D.mkdir(parents=True, exist_ok=True); L = []
N = "aguaslindasdegoias caldasnovas itumbiara inhumas rioverde jatai anapolis trindade senadorcanedo formosa novogama jaragua valparaisodegoias aparecida belavista goianesia porangatu niquelandia planaltina cristalina morrinhos quirinopolis pirenopolis santoantoniododescoberto ipora piracanjuba uruacu minacu posse silvania bomjesus pontalina ceres itaberai palmeirasdegoias hidrolandia neropolis goianira acreuna guapo alexania abadiania cidadeocidental padrebernardo catalao luziania mineiros cocalzinho goias".split()
LENTO = len(sys.argv) > 3
TODAS = LENTO and sys.argv[3].startswith("todas")
if LENTO: N = sys.argv[3].split("+")
if TODAS: a, b = map(int, sys.argv[3].split("/")[1:]); N = sorted(json.load(open(Path(__file__).parent / "ng_cidades.json")))[a::b]
def log(*a): t = " ".join(map(str, a)); L.append(t[:900]); print(t[:250], flush=True); (S / "registro.txt").write_text("\n".join(L), encoding="utf-8")
def um(n):
    B = f"https://acessoainformacao.{n}.go.gov.br/"; s = requests.Session(); s.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36", "X-Requested-With": "XMLHttpRequest"}); R = []
    if TODAS:                                                              # nem toda prefeitura usa o sistema: olha a página inicial uma vez
        try: r = s.get(B, timeout=25); eh = "nucleogov" in r.text; log(n, "inicial", r.status_code, eh)
        except Exception as e: log(n, "não existe", type(e).__name__); return n, R
        if not eh and r.status_code != 202: return n, R
    for pag, acao, det in (("convenios_tc", "listarConveniosTransferenciasConcedidas", "convenio_tc"), ("parcerias_acordos", "listarParceriasAcordosOutrosTermos", "parceria_acordo")):
        try: s.get(B + "cidadao/informacao/" + pag, timeout=40)
        except Exception as e: log(n, pag, repr(e)[:80]); break
        ini, tot, falha = 0, None, 0
        while True:
            q = {"0-abcdefg": {"limit": f"{ini}, 100", "search": "", "modulo": pag, "acao": "convenios/" + acao}}
            try: r = s.post(B + "api", data={"multi_request": "true", "params": json.dumps(q)}, timeout=60, headers={"Referer": B + "cidadao/informacao/" + pag}); j = r.json()
            except Exception as e:
                falha += 1
                if LENTO and falha < 4: time.sleep(25 * falha); continue
                log(n, pag, ini, "erro", repr(e)[:90], (r.status_code, r.text[:160]) if "r" in dir() else ""); break
            x = next(iter(j.values())) if isinstance(j, dict) and j else j; v = x.get("dados") if isinstance(x, dict) else x
            if ini == 0: log(n, pag, {k: (str(z)[:40]) for k, z in x.items() if k != "dados"} if isinstance(x, dict) else "", len(v or []), json.dumps((v or [None])[0], ensure_ascii=False)[:500])
            if not v: break
            novos = [z for z in v if (pag, z.get("id") or z.get("convenio_id")) not in {(y["_pag"], y.get("id") or y.get("convenio_id")) for y in R}]
            for z in novos: z["_pag"] = pag
            R += novos; ini += len(v)
            if not novos or ini > 6000: break
            time.sleep(.4)
    Q = [] if LENTO else [z for z in R if OSC(z)]; log(n, "a abrir", len(Q), "de", len(R))
    def abre(z):
        for k in range(2):
            try:
                u = B + ("informacao/convenio_tc/id=" if z["_pag"] == "convenios_tc" else "informacao/parceria_acordo/id=") + str(z.get("id")); r = s.get(u, timeout=40); b = BeautifulSoup(r.text, "lxml"); m = b.find("main") or b
                c = {re.sub(r"\s+", " ", l.get_text(" ", strip=True)): re.sub(r"\s+", " ", (l.find_next(["p", "textarea"]) or l).get_text(" ", strip=True)) for l in m.find_all("label")}
                a = sorted({urljoin(B, x) for x in re.findall(r"""["']([^"'<>\s]*(?:\.pdf|/arquivos?/|download|/anexos?/|/upload)[^"'<>\s]*)["']""", str(m))}); z["_url"], z["_campos"], z["_anexos"] = u, c, a; z["_st"] = r.status_code
                if not a and "não possui anexo" not in str(m): z["_main"] = str(m)[:6000]
                time.sleep(.25); return
            except Exception as e: z["_erro"] = repr(e)[:80]
    with ThreadPoolExecutor(3) as ex: list(ex.map(abre, Q))
    log(n, "abertos", sum("_campos" in z for z in Q), "com anexo", sum(bool(z.get("_anexos")) for z in Q), "sem saber", sum("_main" in z for z in Q)); return n, R
PUB = re.compile(r"^\s*(munic[ií]pio|prefeitura|estado de|secretaria|fundo (municipal|estadual|nacional)|uni[aã]o federal|minist[eé]rio|governo|c[aâ]mara|tribunal|pol[ií]cia|universidade (federal|estadual)|caixa econ|banco do)", re.I)
def OSC(z):
    t = json.dumps(z, ensure_ascii=False); b = str(z.get("conveniado") or z.get("beneficiario") or ""); ano = re.search(r"20\d\d", str(z.get("ano") or "") + " " + str(z.get("inicio_vigencia") or "")); return bool(z.get("id")) and not PUB.search(b) and (not ano or int(ano[0]) >= 2020)
if __name__ == "__main__":
    with ThreadPoolExecutor(1 if LENTO else 8) as ex: X = dict(ex.map(um, N))
    (S / "listas.json").write_text(json.dumps({k: len(v) for k, v in X.items()}))
    (T / "listas.json").write_text(json.dumps(X, ensure_ascii=False))
    subprocess.run(["tar", "cf", "t.tar", "listas.json"], cwd=T, check=True)
    subprocess.run(["openssl", "smime", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-in", str(T / "t.tar"), "-out", str(S / "listas.p7"), str(Path(__file__).parent / "publica.pem")], check=True)
