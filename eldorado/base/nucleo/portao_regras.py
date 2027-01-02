"""O portão das regras da titular: confere todas as travas do registro (config/regras_titular.json) antes de o ciclo começar.

24/12/2026: o portão rodava as travas num processo só e parava aos 8 minutos com menos de 40% delas conferidas, sem falhar e sem
avisar a Sala (assim em 45 dos 57 dias examinados, de 25/10 a 23/12). Agora, em 4 a 5 minutos, confere todas:
  - as travas rodam em partes, uma por núcleo da máquina, e cada resultado vale assim que sai: se o tempo acabar, o portão diz o
    que ficou sem conferir, em vez de dar tudo por conferido;
  - a regra é dita quebrada pela trava DELA (antes, por qualquer falha no mesmo arquivo de teste);
  - o resultado vai à Sala pelo ciclo (avisar_na_sala): regra quebrada ou não conferida acende um alarme, que se apaga sozinho
    quando o portão volta a conferir tudo.

Este arquivo também roda dentro do pytest (-p): as funções pytest_* anotam o resultado de cada trava."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from . import alarmes
from .eventos import Diario, agora

REGISTRO = Path("config/regras_titular.json")
MESTRE = "testes/test_regras_titular.py"        # o teste-mestre: nenhuma regra sem trava, nenhuma trava inexistente
RESULTADO = "portao_regras.json"                # em dados/: o portão grava, o ciclo lê e avisa a Sala
LIMITE_S = 1500                                 # o passo do fluxo tem 30 minutos: o portão para antes, dizendo o que faltou (eram 12 de 15 até 02/01/2027)
PARTES = 4
PESADA = re.compile(r"dados/(?:\{|biblioteca\.db|cerebro\.db)")   # a trava que lê os bancos vivos (2,9 GB): começa primeiro
_LOTE = "ELDORADO_PORTAO_LOTE"                    # o lote deste processo do pytest: <pasta>/<n>.json (as travas) e .jsonl (os casos e os resultados)
ESPERADO = "esperado"                             # o caso que vai rodar: sem um resultado depois, a trava não foi conferida


# ------------------------------------------------------------------ dentro do pytest: cada resultado anotado na hora
def pytest_collection_modifyitems(items: list[Any]) -> None:
    """Só as travas do lote. O pytest recebe os arquivos, e não cada trava: com uma trava pedida pelo nome num arquivo que não
    abre, ele não roda nenhuma das outras. 25/12/2026: os casos de cada trava são anotados antes de rodar, para o portão saber qual ficou sem resultado."""
    if lote := os.environ.get(_LOTE):
        travas = set(json.loads(Path(f"{lote}.json").read_text(encoding="utf-8")))
        items[:] = [i for i in items if {i.nodeid.split("[")[0], i.nodeid.split("::")[0]} & travas]
        for i in items:
            _anotar(i.nodeid, ESPERADO)


def _anotar(caso: str, estado: str, segundos: float = 0.0, motivo: str = "") -> None:
    if lote := os.environ.get(_LOTE):
        with open(f"{lote}.jsonl", "a", encoding="utf-8") as f:
            r = {"trava": caso.split("[")[0], "caso": caso, "estado": estado, "s": round(segundos, 2), "motivo": motivo}
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _motivo(rel: Any) -> str:
    resumo = getattr(getattr(rel.longrepr, "reprcrash", None), "message", None)
    if resumo is None and isinstance(rel.longrepr, tuple):      # a trava pulada: (arquivo, linha, motivo)
        resumo = rel.longrepr[-1]
    if resumo is None:                                          # o arquivo que não abriu: a última linha do erro diz a causa
        erros = [x[1:].strip() for x in str(rel.longrepr or "").splitlines() if x.startswith("E ")]
        resumo = erros[-1] if erros else rel.longrepr
    return " ".join(str(resumo or "").split())[:300]


def pytest_runtest_logreport(report: Any) -> None:
    if report.when == "call" or report.outcome != "passed":      # a preparação e a limpeza só contam quando falham (ou pulam)
        _anotar(report.nodeid, report.outcome, report.duration, "" if report.outcome == "passed" else _motivo(report))


def pytest_collectreport(report: Any) -> None:
    if report.outcome == "failed":                               # o arquivo de teste não abriu: vale para todas as travas dele
        _anotar(report.nodeid, "failed", motivo=f"o arquivo de teste não abriu: {_motivo(report)}")


# ------------------------------------------------------------------ o portão
def _existe(trava: str, raiz: Path) -> bool:
    arquivo, _, funcao = trava.partition("::")
    p = raiz / arquivo
    return p.exists() and (not funcao or re.search(rf"^def {re.escape(funcao)}\(", p.read_text(encoding="utf-8"), re.M) is not None)


def repartir(travas: list[str], partes: int, raiz: Path) -> list[list[str]]:
    """Os lotes, na ordem em que começam: cada arquivo que lê os bancos vivos é um lote (os mais demorados saem na frente); os
    demais se repartem em um lote por parte. O arquivo de teste nunca se divide (a preparação dele é uma só)."""
    por_arquivo: dict[str, list[str]] = {}
    for t in travas:
        por_arquivo.setdefault(t.split("::")[0], []).append(t)
    pesados = [ts for a, ts in por_arquivo.items() if PESADA.search((raiz / a).read_text(encoding="utf-8"))]
    leves: list[list[str]] = [[] for _ in range(partes)]
    for ts in sorted((ts for ts in por_arquivo.values() if ts not in pesados), key=len, reverse=True):
        min(leves, key=len).extend(ts)
    return pesados + [lote for lote in leves if lote]


def _rodar(lotes: list[list[str]], partes: int, limite_s: float, raiz: Path) -> tuple[dict[str, list[dict[str, Any]]], dict[str, str]]:
    """Os resultados anotados por trava, e o porquê das que ficaram sem resultado (o tempo acabou, ou o processo caiu)."""
    pacote = str(Path(__file__).resolve().parents[3])
    ambiente = {**os.environ, "PYTHONPATH": os.pathsep.join(x for x in (pacote, os.environ.get("PYTHONPATH")) if x)}
    fim = time.monotonic() + limite_s
    anotados: dict[str, list[dict[str, Any]]] = {}
    porques: dict[str, str] = {}
    with tempfile.TemporaryDirectory(prefix="portao_", ignore_cleanup_errors=True) as tmp:
        fila, ativos = list(enumerate(lotes)), {}

        def recolher(n: int, porque: str) -> None:
            anotacoes = Path(tmp, f"{n}.jsonl")
            for linha in anotacoes.read_text(encoding="utf-8").splitlines() if anotacoes.exists() else []:
                try:
                    r = json.loads(linha)
                except ValueError:                               # a última linha, cortada junto com o processo
                    continue
                anotados.setdefault(r["trava"], []).append(r)
            porques.update({t: porque for t in lotes[n]})

        while fila or ativos:
            while fila and len(ativos) < partes and time.monotonic() < fim:
                n, lote = fila.pop(0)
                Path(tmp, f"{n}.json").write_text(json.dumps(lote), encoding="utf-8")
                comando = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", __name__, "-W", "ignore", "--rootdir", ".",
                           "--continue-on-collection-errors", "--basetemp", f"{tmp}/t{n}", "-o", "tmp_path_retention_policy=failed",
                           *dict.fromkeys(t.split("::")[0] for t in lote)]
                with open(f"{tmp}/{n}.txt", "w", encoding="utf-8") as saida:
                    ativos[n] = subprocess.Popen(comando, cwd=raiz, stdout=saida, stderr=subprocess.STDOUT, start_new_session=True,
                                                 env={**ambiente, _LOTE: f"{tmp}/{n}"})
            for n, processo in list(ativos.items()):
                if processo.poll() is not None:
                    del ativos[n]
                    final = " | ".join(x for x in Path(tmp, f"{n}.txt").read_text(encoding="utf-8", errors="replace").splitlines()[-6:] if x.strip())
                    recolher(n, f"o processo das travas terminou antes delas (código {processo.returncode}): {final[-300:]}")
            if time.monotonic() >= fim:
                for n, processo in ativos.items():
                    try:
                        os.killpg(processo.pid, signal.SIGKILL)  # o processo e o que ele abriu (os servidores de ensaio)
                    except ProcessLookupError:
                        pass
                    processo.wait()
                    recolher(n, f"o tempo do portão ({limite_s / 60:.0f} min) acabou")
                porques.update({t: f"o tempo do portão ({limite_s / 60:.0f} min) acabou" for _, lote in fila for t in lote})
                break
            time.sleep(0.1)
    return anotados, porques


def _conferir_de_novo(travas: list[str], anotados: dict[str, list[dict[str, Any]]], resta_s: float, raiz: Path) -> list[str]:
    """02/01/2027: a trava que falhou com a máquina cheia (quatro partes ao mesmo tempo) é conferida mais uma vez, sozinha, antes de a regra ser
    dita quebrada. A da R24 mede 0,95 s no relógio, levou 0,98 s e acendeu o alarme vermelho sem nada quebrado. A regra quebrada de verdade
    falha nas duas vezes; a que só passou na segunda fica dita no resultado (instaveis). Sem tempo para a segunda vez, vale a primeira."""
    dela = lambda nome, t: nome == t or nome.startswith(f"{t}::")  # noqa: E731
    falhou = [t for t in travas if any(r["estado"] == "failed" for nome, rs in anotados.items() if dela(nome, t) for r in rs)]
    if not falhou or len(falhou) > 5 or resta_s < 20:            # muitas falhas juntas não são o relógio: é regra quebrada
        return []
    de_novo, _ = _rodar([falhou], 1, resta_s, raiz)
    passaram = []
    for t in falhou:
        casos = {r["caso"] for nome, rs in anotados.items() if dela(nome, t) for r in rs}
        segunda = [r for nome, rs in de_novo.items() if dela(nome, t) for r in rs]
        if casos <= {r["caso"] for r in segunda if r["estado"] == "passed"} and all(r["estado"] in (ESPERADO, "passed") for r in segunda):
            for nome in [n for n in anotados if dela(n, t)]:
                del anotados[nome]
            anotados[t] = segunda
            passaram.append(t)
    return passaram


def conferir(raiz: Path = Path("."), partes: int = 0, limite_s: float = LIMITE_S) -> dict[str, Any]:
    """Todas as travas do registro e o teste-mestre: as quebradas e as não conferidas, cada uma com as regras que defende."""
    comeco = time.monotonic()
    registro = json.loads((raiz / REGISTRO).read_text(encoding="utf-8"))["regras"]
    regras: dict[str, list[str]] = {}                            # a trava → as regras que ela defende
    for r in registro:
        for t in r.get("travas", []):
            regras.setdefault(t, []).append(r["id"])
    if (raiz / MESTRE).exists():
        regras[MESTRE] = ["o registro das regras"]
    quebradas, sem, lentas = [], [], []
    existentes = [t for t in sorted(regras) if _existe(t, raiz)]
    quebradas += [{"trava": t, "regras": regras[t], "motivo": "a trava não existe mais"} for t in sorted(set(regras) - set(existentes))]
    instaveis: list[str] = []
    if importlib.util.find_spec("pytest") is None:
        anotados, porques = {}, {t: "o pytest não está instalado (o grupo 'testes')" for t in existentes}
    else:
        partes = partes or min(PARTES, os.cpu_count() or 1)
        anotados, porques = _rodar(repartir(existentes, partes, raiz), partes, limite_s, raiz)
        instaveis = _conferir_de_novo(existentes, anotados, comeco + limite_s - time.monotonic(), raiz)
    for t in existentes:
        anotacoes = [r for nome, rs in anotados.items() if nome == t or nome.startswith(f"{t}::") for r in rs]
        da_trava = [r for r in anotacoes if r["estado"] != ESPERADO]
        casos, com_resultado = {r["caso"] for r in anotacoes}, {r["caso"] for r in da_trava}
        do_arquivo = anotados.get(t.split("::")[0], [])          # o arquivo de teste que não abriu
        falhas = [r for r in da_trava + do_arquivo if r["estado"] == "failed"]
        if falhas:
            quebradas.append({"trava": t, "regras": regras[t], "motivo": falhas[0]["motivo"]})
        elif com_resultado != casos:
            # 25/12/2026: o processo que morre ou é cortado no meio da trava de vários casos (40 das 648): bastava um ter passado, e ela saía conferida
            sem.append({"trava": t, "regras": regras[t], "motivo": f"{len(com_resultado)} de {len(casos)} casos com resultado: {porques.get(t, '')}"})
        elif not any(r["estado"] == "passed" for r in da_trava):
            sem.append({"trava": t, "regras": regras[t], "motivo": f"pulada: {da_trava[0]['motivo']}" if da_trava else porques.get(t, "sem resultado")})
        lentas += [(r["s"], r["trava"]) for r in da_trava]
    return {"em": agora(), "duracao_s": round(time.monotonic() - comeco, 1), "regras": len(registro), "travas": len(regras),
            "conferidas": len(regras) - len(sem), "quebradas": quebradas, "nao_conferidas": sem, "instaveis": instaveis,
            "lentas": [f"{s:.0f} s {t}" for s, t in sorted(lentas, reverse=True)[:6]]}


def guardar(resultado: dict[str, Any], dados: Path) -> None:
    dados.mkdir(parents=True, exist_ok=True)
    (dados / RESULTADO).write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")


def em_andamento(dados: Path) -> None:
    """O resultado provisório: se o portão cair no meio, é isto que o ciclo encontra (e a Sala mostra), nunca o silêncio."""
    guardar({"em": agora(), "travas": 0, "conferidas": 0, "quebradas": [], "nao_conferidas": [
        {"trava": "todas", "regras": ["todas as regras"], "motivo": "o portão começou e não terminou"}]}, dados)


def _das_regras(itens: list[dict[str, Any]]) -> str:
    nomes = sorted({r for x in itens for r in x["regras"]})
    return ", ".join(nomes[:12]) + (f" e mais {len(nomes) - 12}" if len(nomes) > 12 else "")


def aviso(r: dict[str, Any]) -> tuple[str, str] | None:
    """A gravidade e o texto do alarme da Sala; nada quando todas as regras foram conferidas e estão de pé."""
    if r["quebradas"]:
        q = r["quebradas"][0]
        return "alta", (f"regra da titular quebrada: {_das_regras(r['quebradas'])} · {len(r['quebradas'])} trava(s), a primeira "
                        f"{q['trava'].split('::')[-1]}: {q['motivo']}")[:900]
    if r["nao_conferidas"]:
        n = r["nao_conferidas"][0]
        return "media", (f"o portão não conferiu todas as regras da titular: {_das_regras(r['nao_conferidas'])} · {len(r['nao_conferidas'])} trava(s), "
                         f"a primeira {n['trava'].split('::')[-1]}: {n['motivo']}")[:900]
    return None


def avisar_na_sala(dados: Path, eventos: Path) -> str:
    """O ciclo, ao começar, leva o resultado do portão à Sala: abre o alarme (um só, sem repetir o que já está aceso) e fecha os
    que não valem mais. Cada resultado é avisado uma vez (os blocos seguintes da mesma execução não repetem)."""
    arquivo = dados / RESULTADO
    if not arquivo.exists():
        return "sem resultado do portão nesta máquina"
    r = json.loads(arquivo.read_text(encoding="utf-8"))
    if r.get("avisado"):
        return "o resultado do portão já foi à Sala"
    novo = aviso(r)
    con = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True)
    diario = Diario(eventos, "portao")
    try:
        abertos = con.execute("SELECT id, mensagem FROM alarme WHERE fechado_em IS NULL AND modulo = 'portao'").fetchall()
        alarmes.fechar(diario, "portao", con, [aid for aid, mensagem in abertos if novo is None or mensagem != novo[1]])
    finally:
        con.close()
    if novo is not None and novo[1] not in {m for _, m in abertos}:
        diario.emitir("alarme.aberto", "portao", {"gravidade": novo[0], "modulo": "portao", "mensagem": novo[1], "aberto_em": agora()})
    guardar({**r, "avisado": True}, dados)
    return novo[1] if novo else f"todas as regras da titular conferidas e de pé ({r['travas']} travas)"
