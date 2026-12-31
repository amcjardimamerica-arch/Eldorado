"""O que a revisão independente achou no núcleo e nos fluxos do GitHub (25/12/2026), cada defeito com a sua trava.

1. O ciclo parte da main da hora em que COMEÇA, e não do commit da hora em que foi pedido: 106 dos 167 ciclos de dezembro esperaram mais de 3 horas na
   fila e partiam sem o que o anterior gravou nesse tempo. E a implantação conta como «já com o código» o ciclo que começou depois da mudança (R09, R42,
   R62).
2. O disco cheio, ou o diário ainda sem nenhuma linha inteira, não tira do repositório as linhas dos outros ciclos, e a gravação não diz «gravado» do
   que não gravou (R33).
3. O Comandante decide só sobre o livro parado na preparação: o que a validação da mesma passagem moveu, ele decide na seguinte, com o banco em dia (R26,
   R37).
4. O portão das regras só dá por conferida a trava de que todos os casos têm resultado (R18, R33).
5. O vigia mede o tempo do trabalho em andamento, e não o da espera na fila (R18).
6. A origem que chega antes da ficha do livro não volta, no fim da remontagem, por cima da mais nova (R62).
7. O documento que o Claude manda vincular vai ao livro da última união, e o endereço dele conta como de livro vivo (R22, R36)."""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import msgspec
import pytest
import typer
from test_edicao_nova_2512 import Linha, _fonte
from test_linha_cartorio import livro
from test_manutencao_chrome_2412 import _doc, _entrega, _executar, _grupos, _ha, _livro, _na_fila
from test_manutencao_fluxos_2412 import (  # noqa: F401 — a máquina limpa é um cenário do pytest
    ESTE,
    GIT,
    _clonar_a_ponta,
    _fluxo,
    _git,
    _gravar_e_enviar,
    _origem,
    _passo,
    _programas,
    _rodar,
    _vigiar,
    maquina_limpa,
)
from test_portao_regras_2412 import sistema  # noqa: F401 — um cenário do pytest

from eldorado.base.cartorio import analise_externa, auditoria, expurgo_claude
from eldorado.base.cartorio.cartorio import no_cartorio
from eldorado.base.cerebro.retencao import reter
from eldorado.base.comandante.cartorio import no_comandar_cartorio
from eldorado.base.fluxo.definicao import carregar
from eldorado.base.nucleo import comandos, portao_regras
from eldorado.base.nucleo.eventos import _enc, criar, ler

SEM_FERRAMENTAS = pytest.mark.skipif(not all(map(shutil.which, ("git", "jq", "awk"))), reason="sem o git, o jq ou o awk nesta máquina")


# --------------------------------------------------------------------------------- 1. o ciclo parte do estado atual do repositório
def _checkout_do_ciclo(origem: Path, pasta: Path, pedido: str) -> Path:
    """O actions/checkout do trabalho da passagem, com as opções dele e as buscas que ele faz (como no registro das execuções de 12 e 25/12): sem o
    «ref», o commit da hora do pedido; com ele, a ponta do ramo."""
    [passo] = [p for p in _fluxo("eldorado")["jobs"]["passagem"]["steps"] if p.get("uses", "").startswith("actions/checkout@")]
    ramo = (passo.get("with") or {}).get("ref")
    subprocess.run(["git", "init", "-q", "-b", "main", str(pasta)], check=True)
    _git(pasta, "remote", "add", "origin", f"file://{origem}")
    _git(pasta, "fetch", "-q", "--no-tags", "--depth=1", "origin", f"+refs/heads/{ramo}*:refs/remotes/origin/{ramo}*" if ramo else f"+{pedido}:refs/remotes/origin/main")
    _git(pasta, "checkout", "-q", "--force", "-B", "main", "refs/remotes/origin/main")
    return pasta


@SEM_FERRAMENTAS
def test_o_ciclo_que_esperou_na_fila_parte_de_tudo_o_que_o_anterior_gravou(tmp_path, maquina_limpa, monkeypatch):   # noqa: F811
    """Em dezembro, com a cópia da hora do pedido: 49 arquivos de lote do Claude tirados do repositório em 16 ciclos, 9.520 linhas de telemetria perdidas
    para sempre, e, nas 3 vezes em que o anterior caiu, 1.182, 3.319 e 1.282 eventos dele aplicados só no ciclo seguinte, por cima dos mais novos."""
    hoje = datetime.now(timezone.utc)
    telemetria = f"operacao/{hoje - timedelta(days=1):%Y/%m/%d}/passagem-sinal.jsonl"
    diario, lote = f"eventos/{hoje:%Y/%m/%d}/interceptador.jsonl", f"verificacao/lotes/lote-{hoje:%Y-%m-%d}"
    linhas = lambda n: "".join(f'{{"id":"{i:020d}-000000-aaaaaaaa","tipo":"maquina.leitura","modulo":"t","em":"{hoje.isoformat()}","dados":{{}}}}\n' for i in range(n))   # noqa: E731
    origem, anterior = _origem(tmp_path)
    _git(origem, "config", "uploadpack.allowAnySHA1InWant", "true")
    pedido = _gravar_e_enviar(anterior, "a hora do pedido do ciclo novo", {telemetria: linhas(20), diario: linhas(3), "scripts/gravar.sh": Path("scripts/gravar.sh").read_text()})
    guarda = {diario: len(linhas(5))}                                                        # a guarda dos bancos da última hora: 5 eventos aplicados
    _gravar_e_enviar(anterior, "o que o anterior gravou na espera", {telemetria: linhas(34), diario: linhas(9), f"{lote}.json": "{}", f"{lote}-parte-01.json": "{}"})
    ciclo = _checkout_do_ciclo(origem, tmp_path / "ciclo", pedido)
    monkeypatch.chdir(ciclo)
    assert len([e for e in ler("eventos", pular=guarda) if e.tipo == "maquina.leitura"]) >= 9     # o anterior caiu: o novo aplica o que ele gravou antes de trabalhar

    def gravar() -> list[str]:
        r = subprocess.run(["bash", "scripts/gravar.sh"], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stdout + r.stderr
        return _git(origem, "ls-tree", "-r", "--name-only", "main").split()
    (ciclo / ".inicio_ciclo").touch()
    assert {f"{lote}.json", f"{lote}-parte-01.json"} <= set(gravar())                             # a primeira gravação não toma o lote novo por apagado
    os.utime(ciclo / telemetria, (time.time() - 3 * 3600,) * 2)                                   # a retenção compacta o dia que passou…
    (ciclo / "dados").mkdir()
    sqlite3.connect(ciclo / "dados/cerebro.db").close()
    assert reter(ciclo / "dados/cerebro.db", ciclo / "eventos")["arquivos_compactados"] == 1
    assert telemetria not in gravar()                                                             # …e o .gz dele fica no lugar do arquivo completo
    no_repositorio = subprocess.run(f"git -C {origem} show main:{telemetria}.gz | gzip -d", shell=True, capture_output=True, check=True).stdout
    assert no_repositorio.decode() == linhas(34)


# as respostas do GitHub vêm de um arquivo só, com o filtro de verdade (jq); `FALHA`: o que ele recusa
GH = r"""echo "gh $*" >> "$REGISTRO"
[ -n "$FALHA" ] && [[ "$*" == $FALHA ]] && { echo "HTTP 500" >&2; exit 1; }
filtro=.; for ((i = 1; i <= $#; i++)); do [ "${!i}" = "-q" ] && { j=$((i + 1)); filtro="${!j}"; }; done
execucao="${2%/jobs}"; execucao="${execucao##*/}"
case "$*" in
  "run list"*eldorado.yml*) q='.ciclos' ;;
  "run view "*) q=".ciclos[] | select(.databaseId == $3)" ;;
  "api "*"/compare/$GITHUB_SHA..."*) q="{status: .compara[\"${2##*...}\"]}" ;;
  "api "*"/contents/.github/workflows/eldorado.yml?ref="*) q="{sha: .roteiro[\"${2##*ref=}\"]}" ;;
  "api "*"/jobs "*) q="{jobs: [.ciclos[] | select(.databaseId == $execucao) | .trabalhos[]]}" ;;
  "api "*"/actions/runs/$GITHUB_RUN_ID "*) q='{created_at: .mudanca}' ;;
  *) exit 0 ;;
esac
jq "$q" "$ESTADO" | jq -r "$filtro" """
MUDANCA = "2026-12-24T16:43:01Z"                                                                  # a implantação 51627276786 e o ciclo 51626556602


def _um_ciclo(numero: int, status: str, comecou: str | None, commit: str = "velho") -> dict:
    return {"databaseId": numero, "status": status, "headSha": commit, "createdAt": "2026-12-24T16:38:33Z",
            "trabalhos": [{"name": _fluxo("eldorado")["jobs"]["passagem"].get("name", "passagem"), "started_at": comecou}] if comecou else []}


VELHO, NA_FILA = _um_ciclo(777, "in_progress", "2026-12-24T12:00:00Z"), _um_ciclo(778, "pending", None)
COMECOU_DEPOIS = _um_ciclo(778, "in_progress", "2026-12-24T16:44:37Z")


def _implantar(tmp_path: Path, ciclos: list[dict], depois: dict | None = None, falha: str = "", mudou_os_passos: bool = False) -> tuple[dict, str, str]:
    """O trabalho do implantar.yml, passo a passo, como o GitHub o roda (o «if» de cada um e o ambiente que um deixa ao outro). `depois`: os ciclos a
    partir do passo dado. Devolve o ambiente, o que foi pedido ao GitHub e o pedido de implantação que ficou na main."""
    origem, outro = _origem(tmp_path)
    minha = _gravar_e_enviar(outro, "a mudança", {"implantar/pedido.txt": "0000000 2026-12-20T10:00:00Z\n", ".github/workflows/eldorado.yml": "os passos de hoje\n"})
    maquina = tmp_path / "maquina"
    _git(tmp_path, "clone", "-q", "--depth=1", f"file://{origem}", str(maquina))
    passos_de_hoje = _git(maquina, "rev-parse", "HEAD:.github/workflows/eldorado.yml")
    registro, estado, ambiente = tmp_path / "registro.txt", tmp_path / "estado.json", tmp_path / "ambiente.txt"
    registro.write_text("")
    env: dict[str, str] = {}
    for p in _fluxo("implantar")["jobs"]["implantar"]["steps"]:
        if not p.get("run"):
            continue
        ciclos = (depois or {}).get(p["name"][:2], ciclos)
        estado.write_text(json.dumps({"ciclos": ciclos, "mudanca": MUDANCA, "compara": {"velho": "behind", "novo": "ahead", minha: "identical"},
                                      "roteiro": {"velho": "outro" if mudou_os_passos else passos_de_hoje}}))
        if p.get("if") and not eval(re.sub(r"env\.(\w+)", lambda m: repr(env.get(m[1], "")), p["if"]).replace("&&", "and")):
            continue
        ambiente.write_text("")
        r = _rodar(p["run"], maquina, PATH=_programas(tmp_path / "programas", gh=GH), REGISTRO=str(registro), ESTADO=str(estado), FALHA=falha,
                   GITHUB_ENV=str(ambiente), GITHUB_SHA=minha, GITHUB_REPOSITORY="x/y", GITHUB_RUN_ID="9", **GIT, **env)
        assert r.returncode == 0, (p["name"], r.stdout + r.stderr)
        env.update(x.split("=", 1) for x in ambiente.read_text().splitlines())
    return env, registro.read_text(), _git(origem, "show", "main:implantar/pedido.txt").replace(minha[:7], "ESTA")


@SEM_FERRAMENTAS
def test_a_implantacao_nao_para_o_ciclo_que_comecou_depois_da_mudanca(tmp_path):
    """Em 6 das 70 implantações de dezembro, o único ciclo vivo tinha sido pedido antes da mudança e começou de 96 a 471 s depois dela, ou ainda esperava na
    fila: com a main da hora ele tem o código, e pelo commit do pedido seria parado (em três foi à força, com a passagem perdida)."""
    for caso, ciclos in {"começou": [COMECOU_DEPOIS], "ainda na fila": [NA_FILA], "os dois": [COMECOU_DEPOIS, {**NA_FILA, "databaseId": 779}]}.items():
        env, pedidos, na_main = _implantar(tmp_path / caso, ciclos)
        assert env["JA_TEM"] == "sim" and na_main.startswith("0000000") and "gh workflow run painel.yml" in pedidos, caso
        assert "gh run cancel" not in pedidos and "gh workflow run eldorado.yml" not in pedidos, caso


@SEM_FERRAMENTAS
@pytest.mark.parametrize("caso, ciclos, opcoes, aguarda", [
    ("começou antes da mudança", [VELHO], {}, "777"),
    ("começou na hora da mudança", [_um_ciclo(777, "in_progress", MUDANCA)], {}, "777"),            # o checkout dele pode ter sido antes
    ("os passos do ciclo mudaram", [COMECOU_DEPOIS], {"mudou_os_passos": True}, "778"),              # os passos são os do commit do pedido
    ("o GitHub não disse quando ele começou", [COMECOU_DEPOIS], {"falha": "api */jobs *"}, "778"),   # na dúvida, para e religa, como sempre
    ("o GitHub não disse quando ela entrou", [COMECOU_DEPOIS], {"falha": "api */actions/runs/9 *"}, "778"),
    ("um com ela e outro sem", [{**COMECOU_DEPOIS, "databaseId": 779, "headSha": "novo"}, VELHO], {}, "777"),
])
def test_a_implantacao_para_e_religa_o_ciclo_sem_o_codigo(tmp_path, caso, ciclos, opcoes, aguarda):
    fim = [{**c, "status": "completed"} for c in ciclos]
    env, pedidos, na_main = _implantar(tmp_path, ciclos, {"2.": fim}, **opcoes)
    assert env["JA_TEM"] == "nao" and env["PARADOS"].split() == [aguarda] and na_main.startswith("ESTA"), caso
    assert env["FORCADA"] == "nao" and "gh run cancel" not in pedidos and "gh workflow run eldorado.yml" in pedidos


@SEM_FERRAMENTAS
def test_a_implantacao_aguarda_e_corta_so_quem_comecou_antes_dela(tmp_path):
    """O ciclo que esperava na fila começa quando o anterior acaba, já com o código novo. Aguardado como os outros, ele não veria o pedido (que já tinha ao
    partir) e seria cortado aos 45 minutos, em pleno trabalho."""
    acabou = {**VELHO, "status": "completed"}
    env, pedidos, na_main = _implantar(tmp_path / "comecou", [VELHO, NA_FILA], {"1.": [acabou, COMECOU_DEPOIS]})
    assert env["PARADOS"].split() == ["777"] and env["FORCADA"] == "nao" and "gh run cancel" not in pedidos and na_main.startswith("ESTA")
    env, pedidos, _ = _implantar(tmp_path / "na-fila", [VELHO, NA_FILA], {"2.": [acabou]})                  # o que ainda esperava sai da fila, e o ciclo volta
    assert env["FORCADA"] == "nao" and "gh run cancel 778" in pedidos and "gh workflow run eldorado.yml" in pedidos
    env, pedidos, _ = _implantar(tmp_path / "forcada", [VELHO, NA_FILA], {"1.": [VELHO, COMECOU_DEPOIS]})   # passados os 45 min, só o que começou antes é cortado
    assert env["FORCADA"] == "sim" and "gh run cancel 777" in pedidos and "gh run cancel 778" not in pedidos
    for caso, ciclos, saem in (("nenhum", [], 0), ("a fila com os passos antigos", [NA_FILA], 1)):
        env, pedidos, _ = _implantar(tmp_path / caso, ciclos, mudou_os_passos=True)
        assert env["JA_TEM"] == "nao" and not env["PARADOS"].split() and pedidos.count("gh run cancel 778") == saem and "gh workflow run eldorado.yml" in pedidos


@SEM_FERRAMENTAS
def test_o_pedido_de_implantacao_que_o_ciclo_ja_tinha_ao_partir_e_o_unico_que_ele_ignora(tmp_path, maquina_limpa, monkeypatch):   # noqa: F811
    """O pedido «atendido» era o escrito até 60 s depois do commit de partida. Com a main da hora, que recebe um commit quase todo minuto, o pedido escrito
    logo depois da partida ficaria sem resposta, e a implantação cortaria a passagem aos 45 minutos (o defeito de 29/10)."""
    origem, outro = _origem(tmp_path)
    pedir = lambda quem, s: _gravar_e_enviar(outro, f"o pedido de {quem}", {"implantar/pedido.txt": f"{quem} {agora + timedelta(seconds=s):%Y-%m-%dT%H:%M:%SZ}\n"})   # noqa: E731
    agora = datetime.now(timezone.utc)
    pedir("aaaaaaa", 0)
    _gravar_e_enviar(outro, "um robô gravou", {"verificacao/farol.json": "{}"})
    monkeypatch.chdir(_clonar_a_ponta(origem, tmp_path / "ciclo"))
    assert not comandos._pedido_mais_novo_que_o_codigo(comandos._pedido_de_implantacao())         # o ciclo foi religado por este pedido
    pedir("bbbbbbb", 20)
    assert comandos._pedido_mais_novo_que_o_codigo(comandos._pedido_de_implantacao())
    pedir("ccccccc", -600)                                                                        # o relógio de quem pediu atrasado não esconde o pedido
    assert comandos._pedido_mais_novo_que_o_codigo(comandos._pedido_de_implantacao())


# --------------------------------------------------------------------------------- 2. o disco cheio e o diário sem linha inteira
DO_DIA = "eventos/2026/12/25/espiao.jsonl"
DO_OUTRO = [f'{{"id":"{n:04d}","tipo":"achado.entregue","modulo":"espiao","dados":{{"motor":"o outro ciclo","titulo":"Edital de cultura"}}}}' for n in range(500)]
DAQUI = [f'{{"id":"{n:04d}","tipo":"espiao.missao","modulo":"espiao","dados":{{"motor":"este ciclo","titulo":"Edital"}}}}' for n in range(500, 800)]


def _o_outro_gravou(tmp_path: Path) -> tuple[Path, Path]:
    """A origem e a máquina deste ciclo, que partiu antes de o outro gravar as 500 linhas dele no diário do dia."""
    origem, outro = _origem(tmp_path)
    _gravar_e_enviar(outro, "o começo", {"eventos/2026/12/24/espiao.jsonl": DO_OUTRO[0] + "\n"})
    maquina = _clonar_a_ponta(origem, tmp_path / "ciclo")
    (maquina / DO_DIA).parent.mkdir(parents=True)
    _gravar_e_enviar(outro, "o outro ciclo gravou", {DO_DIA: "\n".join([*DO_OUTRO, ""])})
    return origem, maquina


def _gravar_com_limite(maquina: Path, kb: int | str = "unlimited") -> subprocess.CompletedProcess:
    """A gravação em que nenhum arquivo passa de `kb`: como no disco cheio, a escrita para no meio e o comando falha."""
    return subprocess.run(["bash", "-c", f"ulimit -c 0 -f {kb}; exec bash scripts/gravar.sh"], cwd=maquina, capture_output=True, text=True, timeout=60)


@SEM_FERRAMENTAS
@pytest.mark.parametrize("onde, limite, falso", [
    ("a cópia", 20, {}), ("a comparação com o repositório", 48, {}), ("a união", 80, {}),             # daqui, 31 KB; do outro, 57 KB
    ("o corte da linha pela metade", "unlimited", {"sed": "exit 4"}),
    ("a leitura do repositório", "unlimited", {"git": f'[ "$1 $2" != "cat-file blob" ] || exit 137\nexec {shutil.which("git")} "$@"'}),
])
def test_o_disco_cheio_na_uniao_nao_tira_do_repositorio_as_linhas_dos_outros(tmp_path, maquina_limpa, monkeypatch, onde, limite, falso):   # noqa: F811
    """O diário que o outro ciclo também mudou subia vazio ou cortado, com «gravado: 1 arquivo(s)» e saída 0: em 10 de 24 pontos de um disco de 24 MB."""
    origem, maquina = _o_outro_gravou(tmp_path)
    (maquina / DO_DIA).write_text("\n".join([*DAQUI, '{"id":"0800","tipo":"espi']))
    with monkeypatch.context() as m:
        m.setenv("PATH", _programas(tmp_path / "falsos", **falso))
        r = _gravar_com_limite(maquina, limite)
    assert _git(origem, "show", f"main:{DO_DIA}").splitlines() == DO_OUTRO, onde
    assert r.returncode == 1 and "::error::" in r.stdout and "1 arquivo(s) não entraram na gravação" in r.stdout and "nada a gravar" not in r.stdout, r.stdout
    r = _gravar_com_limite(maquina)                                                               # com espaço, a próxima leva tudo
    assert r.returncode == 0 and _git(origem, "show", f"main:{DO_DIA}").splitlines() == DO_OUTRO + DAQUI, r.stdout + r.stderr


@SEM_FERRAMENTAS
@pytest.mark.parametrize("ainda", ["", '{"id":"0900","tipo":"espi'])
def test_o_diario_ainda_sem_linha_inteira_nao_apaga_o_do_repositorio(tmp_path, maquina_limpa, ainda):   # noqa: F811
    """O ciclo acabou de abrir o diário do dia: o arquivo sem linha nenhuma subia por cima das que o ciclo anterior tinha gravado."""
    origem, maquina = _o_outro_gravou(tmp_path)
    (maquina / DO_DIA).write_text(ainda)
    r = _gravar_com_limite(maquina)
    assert r.returncode == 0 and "::error::" not in r.stdout and _git(origem, "show", f"main:{DO_DIA}").splitlines() == DO_OUTRO, r.stdout + r.stderr
    (maquina / DO_DIA).write_text(DAQUI[0] + "\n")
    assert _gravar_com_limite(maquina).returncode == 0
    assert _git(origem, "show", f"main:{DO_DIA}").splitlines() == [*DO_OUTRO, DAQUI[0]]


# --------------------------------------------------------------------------------- 3. o Comandante decide sobre o que está parado
@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _no_teto(lid: str, *faltam: str) -> list:
    """O livro na preparação, com a origem confirmada, as 2 tentativas do Interceptador feitas (R26) e estes itens por achar."""
    return [e for e in livro(lid, "preparacao") if e.dados.get("item") not in faltam] + [
        criar("tentativa.registrada", "t", {"livro_id": lid, "fase": "preparacao", "ferramenta": f"abordagem {n}", "numero": 1, "resultado": "{}",
                                            "em": f"2026-12-20T1{n * 4}:00:00+00:00", "proxima_em": None}) for n in (1, 2)]


def _passagem(linha, *achados) -> dict[str, list[str]]:
    """Os nós «validar» e «comandante_cartorio» no mesmo diário, e só depois «aplicar_validacao», como no workflows/passagem.toml: os passos de cada livro."""
    linha.chegou(*achados)
    diario = linha.diario()
    for no, itens in ((no_cartorio, [msgspec.to_builtins(a) for a in achados]), (no_comandar_cartorio, [])):
        no(itens, {"dados": str(linha.pasta)}, SimpleNamespace(diario=diario))
    eventos = list(ler(diario.pasta))
    linha.gravar(eventos)
    passos: dict[str, list[str]] = {}
    for e in eventos:
        if e.tipo == "livro.passagem":
            passos.setdefault(e.dados["livro_id"], []).append(f"{e.dados['para']}: {e.dados['motivo']}")
    return passos


def test_o_comandante_nao_desfaz_a_validacao_da_mesma_passagem(linha):
    """Os casos de 22 a 24/12: 6 livros que a validação tinha arquivado voltaram à fila do Claude na mesma passagem (e, de 15/11 a 21/12, 40 saíram do Farol);
    31 foram com o pedido de itens que a passagem acabara de achar. O banco só recebe a validação depois do Comandante."""
    nos = ["validar", "comandante_cartorio", "aplicar_validacao"]
    assert [n for n in carregar("workflows/passagem.toml").ordem() if n in nos] == nos
    linha.gravar([*_no_teto("ENCERROU", "Prazo de inscrição", "Resultado"), *_no_teto("COMPLETOU", "Valor"), *_no_teto("AINDA FALTA", "Valor", "Resultado"),
                  *_no_teto("PARADO", "Resultado")])
    valor = {"Valor": {"valor": "R$ 50.000,00", "trecho": "cada projeto recebe R$ 50.000,00", "pagina": 3}}
    passos = _passagem(linha, _fonte("1", date.today() - timedelta(days=9), "ENCERROU", motor="interceptador"),
                       _fonte("2", lid="COMPLETOU", motor="interceptador", itens=valor), _fonte("3", lid="AINDA FALTA", motor="interceptador", itens=valor))
    assert {lid: linha.fase(lid) for lid in passos} == {"ENCERROU": "arquivo", "COMPLETOU": "farol", "AINDA FALTA": "preparacao", "PARADO": "analise externa"}, passos
    assert not [p for lid in ("ENCERROU", "COMPLETOU", "AINDA FALTA") for p in passos[lid] if "o Comandante" in p]
    seguinte = _passagem(linha)                                                                    # com o banco em dia, ele decide, e pede só o que falta
    assert linha.fase("AINDA FALTA") == "analise externa" and [p.split("buscar no edital oficial: ")[1] for p in seguinte["AINDA FALTA"]] == ["Resultado"]
    assert not {"ENCERROU", "COMPLETOU"} & set(seguinte)


# --------------------------------------------------------------------------------- 4. o portão das regras e a trava de vários casos
def test_a_trava_so_e_conferida_com_o_resultado_de_todos_os_casos(sistema):   # noqa: F811
    """O processo que morre (sem memória) ou é cortado pelo tempo no meio de uma trava de vários casos (40 das 648): bastava um caso ter passado, e os que não
    rodaram, e que quebrariam a regra, não apareciam. O portão diz, sem parar o sistema; o que já falhou continua quebrado, e o completo, conferido."""
    casos = "import os, time, pytest\nvarios = pytest.mark.parametrize('n', range(4))\n"
    raiz = sistema({"test_a.py": casos + """
@varios
def test_inteira(n): pass
@varios
def test_morre(n):
    if n == 1: os._exit(137)
    assert n < 1
""", "test_b.py": casos + """
@varios
def test_cortada(n): time.sleep(120 * n)
""", "test_c.py": casos + """
@varios
def test_quebra(n):
    if n == 3: os._exit(137)
    assert n != 1, "o segundo caso"
""", "test_regras_titular.py": casos + """
def test_o_registro(): pass
def test_que_nao_chega_ao_fim(): os._exit(137)
"""}, {"R01": ["test_a.py::test_inteira"], "R02": ["test_c.py::test_quebra"], "R03": ["test_a.py::test_morre"], "R04": ["test_b.py::test_cortada"]})
    r = portao_regras.conferir(raiz, partes=4, limite_s=10)
    falta = {x["regras"][0]: x["motivo"] for x in r["nao_conferidas"]}
    assert [(q["regras"], "o segundo caso" in q["motivo"]) for q in r["quebradas"]] == [(["R02"], True)], r
    assert set(falta) == {"R03", "R04", "o registro das regras"} and r["conferidas"] == 2, r
    assert falta["R03"].startswith("1 de 4 casos") and "código 137" in falta["R03"] and "tempo do portão" in falta["R04"]
    gravidade, texto = portao_regras.aviso({**r, "quebradas": []})
    assert gravidade == "media" and "não conferiu" in texto and "R03, R04" in texto                 # vai à Sala, e o ciclo trabalha (R18)


# --------------------------------------------------------------------------------- 5. o vigia e a espera na fila
def test_o_vigia_nao_conta_a_espera_na_fila_como_execucao(tmp_path):
    """O tempo vinha da execução, que para o GitHub começa na hora do pedido. Depois de 160 min na fila (106 dos 167 ciclos de dezembro esperaram mais
    de 180), a remontagem sadia aos 95 min, ou o ciclo que acabava de começar depois de uma queda, seria cancelado e recomeçaria do zero."""
    REMONTA, acabou = "Reaplicar os eventos pendentes", {"name": "passagem", "status": "completed", "started_at": "2026-12-24T08:00:00Z", "steps": []}

    def cancela(passo: str, gravacao_ha: int, pedido_ha: int, trabalho_ha: int | None, antes: tuple = ()) -> bool:
        comecou = f"{pedido_ha if trabalho_ha is None else trabalho_ha} minutes ago"
        comecou = subprocess.check_output(["date", "-u", "-d", comecou, "+%Y-%m-%dT%H:%M:%SZ"], text=True).strip()          # o relógio do passo
        trabalho = {"name": "passagem", "status": "in_progress", "started_at": comecou, "steps": [{"name": passo, "status": "in_progress"}]}
        trabalhos = [*antes, {**trabalho, "started_at": None} if trabalho_ha is None else trabalho]
        return "gh run cancel 777" in _vigiar(tmp_path, [ESTE], evento="schedule", parado_ha=gravacao_ha, ciclo_ha=pedido_ha, trabalhos=trabalhos)[1]
    for caso in ((REMONTA, 96, 255, 95), (REMONTA, 246, 405, 245), ("Instalar", 120, 168, 8), ("Chamar o vigia", 120, 300, 1, (acabou,))):
        assert not cancela(*caso), caso
    for caso in (("Laço permanente", 96, 95, 95), (REMONTA, 256, 255, 255)):                         # o travado de verdade continua a ser visto
        assert cancela(*caso), caso
    assert cancela("Laço permanente", 120, 180, None) and not cancela("Laço permanente", 120, 30, None)   # sem a hora do trabalho, vale a do pedido


# --------------------------------------------------------------------------------- 6. a origem que chega antes da ficha do livro
def test_os_bancos_refeitos_de_uma_vez_ou_aos_poucos_dao_a_mesma_origem(tmp_path, monkeypatch):
    """A ficha de 7 livros nasceu em passagens que a implantação cortou (20 a 22/12) e não chegou ao histórico. Os 9 registros da origem deles, anteriores à
    ficha seguinte, não cabiam: abriam alarme e eram aplicados no fim da remontagem, ou na partida seguinte, por cima da origem que o Claude confirmou."""
    recusa = "evento recusado (livro.origem, 01797856713298917414-002836-15d1ee33): biblioteca.livro_dados: LinhaAusente: linha não encontrada"
    historico = [[e for e in livro("L", "preparacao") if e.tipo != "livro.decupado"]
                 + [criar("alarme.aberto", "gravador", {"gravidade": "alta", "modulo": "gravador", "mensagem": recusa, "aberto_em": "2026-12-24T09:19:58+00:00"})],
                 [criar("livro.origem", "cartorio", {"livro_id": "L", "origem": "candidato", "origem_motivo": "sem evidência do órgão no link"})],
                 [criar("livro.decupado", "auditoria", {"livro_id": "L", "validacao": "aprovado", "validado_em": "2026-12-21T12:46:26+00:00",
                                                        "origem": "confirmado", "origem_motivo": "confirmado antes (análise externa)"})]]

    def partida(pasta: Path, arquivos: int) -> tuple[int, tuple, list]:
        """O «eldorado aplicar» da partida do ciclo, com o histórico até ali: o código de saída, a ficha do livro e os alarmes acesos."""
        (pasta / "eventos").mkdir(parents=True, exist_ok=True)
        for n, evs in enumerate(historico[:arquivos]):
            (pasta / f"eventos/{n}.jsonl").write_bytes(b"".join(_enc.encode(e) + b"\n" for e in evs))
        monkeypatch.setattr(comandos, "_cfg", lambda _config: (None, pasta / "dados", pasta / "eventos"))
        with pytest.raises(typer.Exit) as fim:
            comandos.aplicar(None)
        ler_banco = lambda nome, sql: sqlite3.connect(f"file:{pasta}/dados/{nome}.db?mode=ro", uri=True).execute(sql).fetchall()   # noqa: E731
        return fim.value.exit_code, ler_banco("biblioteca", "SELECT * FROM livro_dados"), ler_banco("cerebro", "SELECT mensagem FROM alarme WHERE fechado_em IS NULL")
    aos_poucos = [partida(tmp_path / "aos poucos", n) for n in (1, 2, 3, 3)]                         # o arquivo de um recusado é relido na partida seguinte
    de_uma_vez = partida(tmp_path / "de uma vez", 3)
    assert de_uma_vez == aos_poucos[-1] and "confirmado" in de_uma_vez[1][0]
    assert [(codigo, alarmes) for codigo, _, alarmes in (*aos_poucos, de_uma_vez)] == [(0, [])] * 5


def test_o_livro_ainda_sem_ficha_nao_fica_sem_a_origem(linha):
    """A origem que chega antes da ficha pode ser dispensada: a validação, que cria a ficha, a decide de novo pelo endereço do livro. E a confirmação do Claude,
    que ninguém mais sabe, vem sempre depois da validação, na mesma passagem (nenhuma das 1.233 do histórico chegou antes da ficha)."""
    nos = ["validar", "analise_externa", "aplicar_validacao"]
    assert [n for n in carregar("workflows/passagem.toml").ordem() if n in nos] == nos
    origens = lambda: dict(linha.b.execute("SELECT livro_id, origem FROM livro_dados").fetchall())   # noqa: E731
    linha.gravar([e for lid in ("PROVADO", "LIDO") for e in livro(lid, "preparacao") if e.tipo != "livro.decupado"])
    linha.gravar([criar("livro.links", "t", {"id": "PROVADO", "link_oficial": "https://www.gov.br/cultura/edital.pdf", "atualizado_em": "2026-12-21T12:00:00+00:00"}),
                  *(criar("livro.origem", "cartorio", {"livro_id": lid, "origem": "candidato", "origem_motivo": "t"}) for lid in ("PROVADO", "LIDO"))])
    assert origens() == {}
    diario = linha.diario()
    auditoria.no_auditar([], {"dados": str(linha.pasta)}, SimpleNamespace(diario=diario))
    assert analise_externa.gravar_origem("LIDO", "https://fundoalfa.org.br/edital-2026.pdf", linha.b, diario)
    linha.gravar(list(ler(diario.pasta)))
    assert origens() == {"PROVADO": "confirmado", "LIDO": "confirmado"}
    linha.gravar([criar("livro.situacao", "t", {"id": "LIDO", "situacao": "em trabalho", "atualizado_em": "2099-01-01T00:00:00+00:00"})])
    assert linha.no(auditoria.no_auditar)[0]["auditados"] and origens()["LIDO"] == "confirmado"      # e a validação seguinte a mantém


# --------------------------------------------------------------------------------- 7. o livro unido mais de uma vez
@pytest.mark.parametrize("antes, situacao, vale", [("Z", "excluido", "A"), ("Z", "unido", "A"), ("Z", "em trabalho", "A"), ("A", "excluido", "Z")])
def test_o_documento_vai_ao_livro_da_ultima_uniao(antes, situacao, vale, bancos, tmp_path, monkeypatch):
    """178 livros foram unidos mais de uma vez. Sem a ordem, o banco devolve as uniões pelo código do que ficou, e em 84 valia uma antiga: 26 livros levavam a
    um expurgado ou a outro unido em vez do vivo. O documento que o Claude mandou vincular saía ou era recusado, e o endereço dele voltava ao Claude como
    se não fosse de ninguém."""
    monkeypatch.setattr(expurgo_claude, "PASTA", tmp_path / "expurgos")
    b, pasta, lote = bancos["biblioteca"], tmp_path / "expurgo", "lote-chrome-documentos-2026-12-14-auto"
    (pasta / "vereditos").mkdir(parents=True)
    for lid, url, sit in ((antes, "https://x.org/antes", situacao), (vale, "https://x.org/vale", "em trabalho"), ("UNIDO", "https://x.org/edital-9", "unido")):
        _livro(b, lid, url, sit)
    b.executemany("INSERT INTO uniao (livro_que_fica, livro_unido, em, motivo) VALUES (?, 'UNIDO', ?, 't')",
                  sorted([(antes, "2026-11-02T10:00:00+00:00"), (vale, "2026-12-02T10:00:00+00:00")]))   # numa remontagem, a antiga pode entrar por último
    _grupos(pasta, lote, 1, criado=_ha(days=1))
    _entrega(pasta, lote, corpo=json.dumps({"lote": lote, "vereditos": [{"grupo": "G-1", "decisao": "vincular", "livro_id": "UNIDO"}]}).encode())
    _doc(b, 1)
    _doc(b, 9)
    r, saiu, vinculos = _executar(bancos, pasta)                                                    # a passagem que importa o veredito
    assert r[f"veredito-{lote}.json"] == {"vincular": 1} and vinculos == {"s1": vale} and not saiu
    _, saiu, vinculos = _executar(bancos, pasta)                                                    # e as seguintes, pelo endereço que ele já decidiu
    assert vinculos == {"s1": vale} and not saiu and "https://x.org/edital-9" not in _na_fila(pasta)
