"""A manutenção de 24/12/2026 nos fluxos do GitHub, na gravação e no núcleo.

1. O ciclo que cai é religado em minutos: o GitHub não avisa o vigia do fim de uma execução iniciada pelo robô (0 vezes em 722 ciclos), e
   agora é o próprio ciclo que o chama, de outra máquina. E a falha de um passo (a continuação, o pedido de implantação, o motor da IA, a
   fila da leitura dupla) aparece como falha.
2. A entrada de um ramo na main não faz o ciclo baixar a história inteira do repositório: as três buscas (a gravação, o pedido de implantação
   e os vereditos) trazem só a ponta, uma de cada vez.
3. A telemetria com mais de 30 dias sai do repositório quando sai da máquina; a que guarda uma marca que não vence (R56) fica nos dois.
4. O processo que morre no meio de uma escrita deixa meia linha no diário do dia: o evento seguinte não é emendado nela (uma linha
   corrompida no meio do arquivo impede a aplicação de todos os eventos).
5. O relatório à titular sai na hora, pela regra; a passagem não espera a IA, que o completa em segundo plano quando responde.
6. A manutenção dos bancos junta os pedaços do índice de busca (o da memória do Cérebro ocupava 402 MB e cabe em 163) sem perder nada.
7. O Painel não guarda uma cópia dos bancos (1,1 GB) a cada publicação quando a guarda do ciclo está lá: a dele é só a reserva.
8. O Painel baixa só o que a guarda dos bancos não tem (18 s em vez de 2 min, medido daqui) e aplica os mesmos eventos; sem ela, baixa tudo."""

import fcntl
import gzip
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from eldorado.banco.manutencao import otimizar
from eldorado.base.cartorio.analise_externa import trazer_vereditos_novos
from eldorado.base.cerebro.retencao import reter
from eldorado.base.comandante import apresentar
from eldorado.base.nucleo import comandos, ia
from eldorado.base.nucleo.eventos import Diario, ler


# --------------------------------------------------------------------------------- 1. o vigia chamado pelo próprio ciclo
def _fluxo(nome: str) -> dict:
    return yaml.safe_load(Path(f".github/workflows/{nome}.yml").read_text(encoding="utf-8"))


def _passo(nome: str, trabalho: str, comeco: str) -> dict:
    return next(p for p in _fluxo(nome)["jobs"][trabalho]["steps"] if (p.get("name") or p.get("id") or "").startswith(comeco))


def _programas(pasta: Path, **textos: str) -> str:
    """Os programas de ensaio (gh, curl, sleep…) na frente dos da máquina; devolve o PATH."""
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, texto in {"sleep": 'echo "sleep $*" >> "${REGISTRO:-/dev/null}"', **textos}.items():
        (pasta / nome).write_text(f"#!/usr/bin/env bash\n{texto}\n", encoding="utf-8")
        (pasta / nome).chmod(0o755)
    return f"{pasta}:{Path(sys.executable).parent}:{os.environ['PATH']}"


def _rodar(comando: str, pasta: Path, **amb: str) -> subprocess.CompletedProcess:
    """Um passo do fluxo como o GitHub o roda: bash -e, com o comando num arquivo."""
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "passo.sh").write_text(comando, encoding="utf-8")
    limpo = {k: v for k, v in os.environ.items() if not k.startswith(("GITHUB_", "GH_"))}
    return subprocess.run(["bash", "-e", str(pasta / "passo.sh")], cwd=pasta, env={**limpo, **amb}, capture_output=True, text=True, timeout=60)


# as listas do GitHub vêm de arquivos, com o filtro de verdade (jq); `falha`: o que o GitHub recusa
GH = """echo "gh $*" >> "$REGISTRO"
[ -n "$FALHA" ] && [[ "$*" == $FALHA ]] && { echo "HTTP 500" >&2; exit 1; }
filtro=.; for ((i = 1; i <= $#; i++)); do [ "${!i}" = "-q" ] && { j=$((i + 1)); filtro="${!j}"; }; done
case "$*" in
  *"/commits?"*) t="$*"; autor=; [[ "$t" != *author=* ]] || { autor="${t#*author=}"; autor="${autor%%[& ]*}"; }; n="${t#*per_page=}"; n="${n%%[!0-9]*}"
    jq --arg a "$autor" --argjson n "$n" '[.[] | select($a == "" or .commit.author.email == $a)][:$n]' "$DADOS/commits.json" | jq -r "$filtro // empty"; exit ;;
  "run list"*eldorado.yml*) f=ciclos ;;
  "run list"*implantar.yml*) f=implantacoes ;;
  *"/jobs"*) f=trabalhos ;;
  "api "*"/actions/runs/"*) f=execucao ;;
  *) exit 0 ;;
esac
jq -r "$filtro" "$DADOS/$f.json" """


def _vigiar(tmp_path: Path, ciclos: list, implantacoes: list = (), evento: str = "workflow_dispatch", falha: str = "", entradas: dict | None = None,
            trabalhos: list = (), parado_ha: int = 5, ciclo_ha: int | None = None, outros: int = 0) -> tuple[int, str]:
    """O passo do vigia com as listas dadas: o código de saída e, em ordem, o que ele pediu ao GitHub (as esperas também)."""
    if not shutil.which("jq"):
        pytest.skip("sem o jq nesta máquina")
    ha = lambda n: subprocess.check_output(["date", "-u", "-d", f"{n} minutes ago", "+%Y-%m-%dT%H:%M:%SZ"], text=True).strip()   # noqa: E731 — o relógio do passo
    commit = lambda texto, quando, email: {"commit": {"message": texto, "committer": {"date": quando}, "author": {"email": email}}}      # noqa: E731
    do_ciclo = re.search(r'user\.email "([^"]+)"', Path("scripts/gravar.sh").read_text(encoding="utf-8"))[1]
    registro = tmp_path / "registro.txt"
    registro.write_text("")
    for nome, dado in {"ciclos": ciclos, "implantacoes": list(implantacoes), "trabalhos": {"jobs": list(trabalhos)},
                       "execucao": {"run_started_at": ha(parado_ha if ciclo_ha is None else ciclo_ha)},
                       "commits": [commit("Farol: planos escritos", ha(1), "eldorado-farol@users.noreply.github.com")] * outros
                       + [commit("Eldorado: trabalho até 17:00", ha(parado_ha), do_ciclo)]}.items():
        (tmp_path / f"{nome}.json").write_text(json.dumps(dado))
    passo = _passo("vigia", "vigiar", "Conferir")
    amb = {"R": "x/y", "GITHUB_SERVER_URL": "https://github.com", "GITHUB_RUN_ID": "9"}
    for nome, valor in passo["env"].items():                                      # o que chega pela entrada do fluxo
        entrada = re.fullmatch(r"\$\{\{ inputs\.(\w+) \}\}", valor)
        if entrada:
            amb[nome] = (entradas or {}).get(entrada[1], "")
    r = _rodar(passo["run"], tmp_path / "vigia", PATH=_programas(tmp_path / "programas", gh=GH), REGISTRO=str(registro), DADOS=str(tmp_path), FALHA=falha,
               GITHUB_EVENT_NAME=evento, **amb)
    return r.returncode, registro.read_text() + r.stderr


def _chamar_o_vigia(tmp_path: Path, falha: str = "") -> tuple[subprocess.CompletedProcess, dict, dict]:
    """O trabalho do eldorado.yml que vem depois da passagem, com o que ele manda ao vigia."""
    trabalhos = _fluxo("eldorado")["jobs"]
    assert next(iter(trabalhos)) == "passagem"
    chama = next(t for n, t in trabalhos.items() if n != "passagem" and "vigia.yml" in str(t["steps"]))
    registro = tmp_path / "chamada.txt"
    registro.write_text("")
    r = _rodar(chama["steps"][0]["run"], tmp_path / "chama", PATH=_programas(tmp_path / "programas", gh=GH), REGISTRO=str(registro), FALHA=falha,
               DADOS=str(tmp_path), GITHUB_REPOSITORY="x/y", GITHUB_RUN_ID="777")
    pedido = next(x for x in registro.read_text().splitlines() if x.startswith("gh workflow run"))
    assert pedido.startswith("gh workflow run vigia.yml -R x/y --ref main ")
    return r, chama, dict(re.findall(r"-f (\w+)=(\S+)", pedido))


ESTE, CONTINUACAO = {"databaseId": 777, "status": "in_progress"}, {"databaseId": 778, "status": "pending"}


def test_o_ciclo_chama_o_vigia_quando_acaba_mesmo_se_a_maquina_dele_caiu(tmp_path):
    """24/12: o evento «o ciclo terminou» nunca chegou ao vigia nos 722 ciclos iniciados pelo robô (o GitHub não o gera); o ciclo que caiu em
    14/12 antes de deixar a continuação na fila ficou 71 min parado. Um segundo trabalho, em outra máquina, chama o vigia sempre."""
    r, chama, entradas = _chamar_o_vigia(tmp_path)
    assert r.returncode == 0 and chama["needs"] == "passagem" and chama["if"] == "always()" and chama["steps"][0]["env"]["GH_TOKEN"]
    assert _fluxo("eldorado")["permissions"]["actions"] == "write"                 # sem ela, nem a continuação nem o vigia são chamados
    assert _fluxo("eldorado")["concurrency"]["cancel-in-progress"] is False        # o ciclo pedido espera o que está em andamento, não o corta
    declaradas = _fluxo("vigia")[True]["workflow_dispatch"]["inputs"]
    assert entradas and set(entradas) <= set(declaradas)                          # o GitHub recusa a entrada que o fluxo não declara
    r, _, _ = _chamar_o_vigia(tmp_path, falha="workflow run*")
    assert r.returncode != 0 and "::error::" in r.stdout


def test_o_vigia_chamado_pelo_ciclo_religa_na_hora_e_so_se_ninguem_estiver_na_fila(tmp_path):
    """O ciclo que chamou ainda aparece como «em andamento» por alguns segundos e não conta; com a continuação na fila, ou uma implantação
    em andamento, o vigia não faz nada."""
    entradas = _chamar_o_vigia(tmp_path)[2]
    codigo, pedidos = _vigiar(tmp_path, [ESTE], entradas=entradas)
    assert codigo == 1 and "gh workflow run eldorado.yml" in pedidos and "gh run cancel" not in pedidos
    assert pedidos.index("sleep 60") < pedidos.index("gh run list")                 # a lista do GitHub demora a mostrar o que mudou
    codigo, pedidos = _vigiar(tmp_path, [ESTE], entradas=entradas, parado_ha=180)       # ficou parado até o limite de 6 h: já acabou, não se cancela
    assert codigo == 1 and "gh workflow run eldorado.yml" in pedidos and "gh run cancel" not in pedidos
    codigo, pedidos = _vigiar(tmp_path, [CONTINUACAO, ESTE], entradas=entradas)
    assert codigo == 0 and "workflow run" not in pedidos and "issue" not in pedidos
    codigo, pedidos = _vigiar(tmp_path, [ESTE], [{"status": "in_progress", "createdAt": "2026-12-24T17:00:00Z"}], entradas=entradas)
    assert codigo == 0 and "workflow run" not in pedidos
    codigo, pedidos = _vigiar(tmp_path, [ESTE], evento="schedule")                    # na agenda, o ciclo em andamento conta como sempre
    assert codigo == 0 and "workflow run" not in pedidos


def test_o_vigia_diz_quando_nao_conseguiu_religar(tmp_path):
    """O GitHub recusou religar e a última gravação ainda era recente: o vigia terminava verde e fechava o aviso, sem ciclo nenhum."""
    codigo, pedidos = _vigiar(tmp_path, [], evento="schedule", falha="workflow run*")
    assert codigo == 1 and pedidos.count("gh workflow run eldorado.yml") > 1            # tenta de novo antes de desistir
    assert "gh issue create" in pedidos and "não conseguiu religar" in pedidos


def test_um_vigia_nao_corta_o_outro_e_o_ciclo_travado_e_achado_entre_dois_trabalhos(tmp_path):
    """O vigia que cancela o ciclo travado provoca o fim dele, que chama outro vigia: o segundo espera o primeiro religar e avisar. E o passo
    em curso é procurado em todos os trabalhos da execução (agora são dois)."""
    assert _fluxo("vigia")["concurrency"]["cancel-in-progress"] is False
    na_fila, no_passo = {"steps": None}, lambda nome: {"steps": [{"name": nome, "status": "in_progress"}]}
    codigo, pedidos = _vigiar(tmp_path, [ESTE], evento="schedule", parado_ha=180, trabalhos=[na_fila, no_passo("Laço permanente")])
    assert codigo == 1 and pedidos.index("gh run cancel 777") < pedidos.index("gh workflow run eldorado.yml") and "Laço permanente" in pedidos
    codigo, pedidos = _vigiar(tmp_path, [ESTE], evento="schedule", parado_ha=180, trabalhos=[na_fila, no_passo("Reaplicar os eventos pendentes")])
    assert codigo == 1 and "run cancel" not in pedidos                                  # a remontagem dos bancos não é travamento


def test_o_vigia_acha_a_gravacao_do_ciclo_entre_as_dos_outros_robos(tmp_path):
    """25/12: o Farol e a leitura dupla passaram a gravar quase todo minuto, e os 60 últimos commits cobriam 52 minutos. Com a gravação do ciclo fora
    da lista, a idade dela era contada desde 1970, e o ciclo com mais de 90 minutos de execução seria cancelado em pleno trabalho."""
    codigo, pedidos = _vigiar(tmp_path, [ESTE], evento="schedule", parado_ha=5, ciclo_ha=180, outros=100)
    assert codigo == 0 and "run cancel" not in pedidos and "issue create" not in pedidos
    codigo, pedidos = _vigiar(tmp_path, [ESTE], evento="schedule", parado_ha=180, ciclo_ha=180, outros=100)      # o ciclo travado continua a ser visto
    assert codigo == 1 and "gh run cancel 777" in pedidos


def test_a_continuacao_que_o_github_recusou_aparece_como_falha(tmp_path):
    """24/12: o passo só imprimia o código da resposta e terminava verde."""
    passo = _passo("eldorado", "passagem", "Continuar")["run"].replace("${{ job.status }}", "success").replace("${{ github.repository }}", "x/y")
    recusa = """echo "curl $*" >> "$REGISTRO"; [[ " $* " == *" -f "* || " $* " == *" --fail "* ]] && exit 22 || exit 0"""
    registro = tmp_path / "registro.txt"
    r = _rodar(passo, tmp_path, PATH=_programas(tmp_path / "programas", curl=recusa), REGISTRO=str(registro), GH_TOKEN="t")
    assert r.returncode != 0 and "::error::" in r.stdout and "--retry" in registro.read_text()
    r = _rodar(passo, tmp_path, PATH=_programas(tmp_path / "programas", curl="exit 0"), REGISTRO=str(registro), GH_TOKEN="t")
    assert r.returncode == 0 and "::error::" not in r.stdout


def test_o_motor_da_ia_que_nao_baixou_aparece_como_falha(tmp_path):
    """24/12: com o arquivo fora do ar, o passo salvava a página de erro, não abria e terminava verde. (O ciclo segue sem a IA, como antes.)"""
    p = _passo("eldorado", "passagem", "IA local — o motor")
    assert p["continue-on-error"] is True
    comando = p["run"].replace("/tmp", f"{tmp_path}/tmp")
    for pasta in ("config", "tmp", "x/llama-b1"):
        (tmp_path / pasta).mkdir(parents=True)
    shutil.copy("config/ia_local.toml", tmp_path / "config")
    (tmp_path / "x/llama-b1/llama-server").write_text("motor")
    subprocess.run(["tar", "czf", tmp_path / "certo.tgz", "-C", tmp_path / "x", "llama-b1"], check=True)
    baixa = """for ((i = 1; i <= $#; i++)); do [ "${!i}" = "-o" ] && { j=$((i + 1)); d="${!j}"; }; done
if [ -n "$FORA" ]; then [[ " $* " == *" --fail "* ]] && exit 22; echo "<html>404" > "$d"; else cp "$CERTO" "$d"; fi"""
    amb = {"PATH": _programas(tmp_path / "programas", curl=baixa), "CERTO": str(tmp_path / "certo.tgz")}
    r = _rodar(comando, tmp_path, FORA="1", **amb)
    assert r.returncode != 0 and "::error::" in r.stdout
    r = _rodar(comando, tmp_path, FORA="", **amb)
    assert r.returncode == 0 and (tmp_path / "ia_local/motor/llama-server").exists()


def test_a_fila_da_leitura_dupla_que_falhou_nao_vira_fila_vazia(tmp_path):
    """24/12: com o programa em erro, o passo dizia «na fila: 0 editais» e terminava verde."""
    comando = _passo("leitura-dupla", "fila", "fila")["run"].replace("/tmp/", f"{tmp_path}/")
    (tmp_path / "estudos").mkdir()
    saida = tmp_path / "saida.txt"
    for programa, certo in (("raise SystemExit('sem o banco')", False), ("print('lendo'); print(25)", True)):
        (tmp_path / "estudos/leitura_dupla.py").write_text(programa)
        saida.write_text("")
        r = _rodar(comando, tmp_path, PATH=_programas(tmp_path / "programas"), GITHUB_OUTPUT=str(saida))
        assert (r.returncode == 0) is certo and saida.read_text() == ("maquinas=[0, 1, 2]\n" if certo else "")


# o git sem a configuração desta máquina
GIT = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@e"}


def _git(pasta: Path, *a: str) -> str:
    return subprocess.run(["git", *a], cwd=pasta, env={**os.environ, **GIT}, capture_output=True, text=True, check=True).stdout.strip()


def _gravar_e_enviar(pasta: Path, texto: str, arquivos: dict[str, str | bytes], para: str = "main") -> str:
    for nome, conteudo in arquivos.items():
        a = pasta / nome
        a.parent.mkdir(parents=True, exist_ok=True)
        a.write_bytes(conteudo if isinstance(conteudo, bytes) else conteudo.encode())
    _git(pasta, "add", "-A")
    _git(pasta, "commit", "-q", "-m", texto)
    _git(pasta, "push", "-q", "origin", f"HEAD:refs/heads/{para}")
    return _git(pasta, "rev-parse", "HEAD")


def _origem(tmp_path: Path) -> tuple[Path, Path]:
    """Um repositório de ensaio, com a origem no próprio disco."""
    origem, outro = tmp_path / "origem.git", tmp_path / "outro"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origem)], check=True)
    _git(tmp_path, "clone", "-q", str(origem), str(outro))
    return origem, outro


@pytest.mark.parametrize("caso", ["nova", "repetida", "sem o servidor"])
def test_o_pedido_de_implantacao_chega_ou_a_falha_aparece(tmp_path, caso):
    """24/12: as 5 tentativas não eram conferidas, e a implantação repetida (o botão «executar de novo») dava conflito com o pedido mais novo nas
    5: sem o pedido, o ciclo não para, a implantação espera 45 min e corta a passagem. O pedido que não chega aparece como erro, e a implantação
    segue (R09: «ou AGUARDA, ou PARA»): se ela desistisse, o ciclo continuaria com o código antigo, e nada a repetiria."""
    origem, outro = _origem(tmp_path)
    minha = _gravar_e_enviar(outro, "a minha mudança", {"implantar/pedido.txt": "0000000 2026-12-24T10:00:00Z\n"})
    maquina = tmp_path / "maquina"
    _git(tmp_path, "clone", "-q", "--depth=1", f"file://{origem}", str(maquina))
    if caso == "repetida":
        _gravar_e_enviar(outro, "o pedido de outra", {"implantar/pedido.txt": "1111111 2026-12-24T12:00:00Z\n", "codigo.py": "novo"})
    git = """[ "$1" = push ] && [ -n "$SEM_SERVIDOR" ] && exit 1; exec "$GIT_DE_VERDADE" "$@" """
    registro, ambiente = tmp_path / "registro.txt", tmp_path / "ambiente.txt"
    (tmp_path / "ciclos.json").write_text(json.dumps([CONTINUACAO, ESTE]))
    r = _rodar(_passo("implantar", "implantar", "1.")["run"], maquina, PATH=_programas(tmp_path / "programas", gh=GH, git=git), REGISTRO=str(registro),
               DADOS=str(tmp_path), FALHA="", GITHUB_ENV=str(ambiente), GITHUB_SHA=minha, GITHUB_REPOSITORY="x/y", SEM_SERVIDOR="1" if "sem" in caso else "",
               GIT_DE_VERDADE=shutil.which("git"), **GIT)
    pedido = _git(origem, "show", "main:implantar/pedido.txt")
    assert _git(maquina, "rev-list", "--count", "HEAD") == "2"                   # só a ponta da main: a entrada de um ramo não traz a história inteira
    if "sem" in caso:
        assert r.returncode == 0 and "::error::" in r.stdout and pedido.startswith("0000000") and "gh run cancel 778" in registro.read_text()
        return
    assert r.returncode == 0 and pedido.startswith(minha[:7]) and "gh run cancel 778" in registro.read_text()
    assert ("codigo.py" in _git(origem, "ls-tree", "--name-only", "main")) is (caso == "repetida")       # o que entrou depois continua lá
    assert _git(origem, "log", "--format=%s", "main").count("Pedido de implantação") == 1 and "sleep" not in registro.read_text()


# --------------------------------------------------------------------------------- 2. a busca da main sem a história
DIARIO = "eventos/2026/12/24/espiao.jsonl"


def _commits(pasta: Path) -> int:
    return int(_git(pasta, "rev-list", "--count", "origin/main"))


@pytest.fixture
def maquina_limpa(tmp_path, monkeypatch):
    """O ambiente do gravar.sh: sem a configuração do git desta máquina, sem o GitHub e com as esperas de ensaio."""
    for nome, valor in {**GIT, "PATH": _programas(tmp_path / "programas", eldorado="cat > /dev/null")}.items():
        monkeypatch.setenv(nome, valor)
    for nome in ("GITHUB_TOKEN", "GITHUB_REPOSITORY"):
        monkeypatch.delenv(nome, raising=False)


def _clonar_a_ponta(origem: Path, destino: Path) -> Path:
    """O clone de um commit só, como o da produção, com o gravar.sh."""
    _git(destino.parent, "clone", "-q", "--depth=1", f"file://{origem}", str(destino))
    (destino / "scripts").mkdir(exist_ok=True)
    shutil.copy("scripts/gravar.sh", destino / "scripts")
    return destino


@pytest.fixture
def ciclo(tmp_path, maquina_limpa):
    """O ciclo já em andamento quando um ramo antigo entra na main (o código novo, um veredito e o pedido de implantação): a origem, o clone de
    trabalho (com a história) e o do ciclo."""
    origem, outro = _origem(tmp_path)
    _gravar_e_enviar(outro, "o começo", {DIARIO: '{"id":"000","tipo":"espiao.missao"}\n'})
    subprocess.run(["bash", "-e", "-c", """c=$(git rev-parse HEAD); a=$(git rev-parse 'HEAD^{tree}')
        for n in $(seq 40); do c=$(git commit-tree "$a" -p "$c" -m "$n"); [ "$n" != 10 ] || git branch ramo "$c"; done; git reset -q --hard "$c" """], cwd=outro, check=True)
    _git(outro, "push", "-q", "origin", "HEAD:main")
    maquina = _clonar_a_ponta(origem, tmp_path / "ciclo")
    _git(outro, "checkout", "-q", "ramo")
    _gravar_e_enviar(outro, "o ramo", {"codigo.py": "x = 1\n", "verificacao/vereditos/v1.json": '{"v": 1}', "implantar/pedido.txt": "abc1234 2026-12-24T12:00:00Z\n"},
                     "ramo")
    _git(outro, "merge", "-q", "--no-edit", "origin/main")
    _git(outro, "push", "-q", "origin", "HEAD:main")
    assert _commits(outro) == 43 and _commits(maquina) == 1
    return origem, outro, maquina


def _acrescentar_e_gravar(maquina: Path, linha: str) -> subprocess.CompletedProcess:
    with open(maquina / DIARIO, "a", encoding="utf-8") as f:
        f.write(f'{{"id":"{linha}","tipo":"espiao.missao"}}\n')
    return subprocess.run(["bash", "scripts/gravar.sh"], cwd=maquina, capture_output=True, text=True, timeout=120)


def test_a_entrada_de_um_ramo_na_main_nao_traz_a_historia_ao_ciclo(ciclo, monkeypatch):
    """24/12: em 10 das 25 implantações de 22 a 24/12, um ramo entrou na main durante o ciclo e cada busca baixava 26 mil commits; as de 60 s eram
    cortadas e recomeçavam do zero, e o pedido de implantação era visto 9 a 17 min depois (nas outras 15, em 2 min)."""
    origem, outro, maquina = ciclo
    monkeypatch.chdir(maquina)
    (maquina / "verificacao/vereditos").mkdir(parents=True)
    assert trazer_vereditos_novos(Path("verificacao")) == ["v1.json"] and _commits(maquina) == 1
    (maquina / DIARIO).write_text((maquina / DIARIO).read_text() + '{"id":"100","tipo":"espiao.missao"}\n')
    assert comandos._pedido_de_implantacao() == "abc1234 2026-12-24T12:00:00Z" and _commits(maquina) == 1
    _gravar_e_enviar(outro, "outro pedido", {"implantar/pedido.txt": "def5678 2026-12-24T13:00:00Z\n"})
    assert comandos._pedido_de_implantacao() == "def5678 2026-12-24T13:00:00Z" and _commits(maquina) == 1      # olha a main do momento, e só a ponta
    assert _git(origem, "rev-list", "--count", "main") == "44"          # a busca não grava nada
    for n in (1, 2, 3):                                                 # a gravação sobre a ponta: o envio não depende da história
        r = _acrescentar_e_gravar(maquina, f"10{n}")
        assert r.returncode == 0 and _commits(maquina) == 2, r.stdout + r.stderr          # a ponta da main e o que o ciclo gravou nela
        _git(outro, "fetch", "-q", "origin", "main")
        assert _git(outro, "show", f"origin/main:{DIARIO}").count("\n") == n + 1 and _commits(outro) == 44 + 2 * n - 1   # nada se perdeu
        _git(outro, "reset", "-q", "--hard", "origin/main")
        _gravar_e_enviar(outro, "outra máquina", {"painel.txt": str(n)})
    assert {"codigo.py", "painel.txt"} <= set(_git(origem, "ls-tree", "--name-only", "main").split())


def test_so_o_clone_do_ciclo_busca_a_ponta(ciclo, tmp_path):
    """No repositório de trabalho, com a história (inteira, ou uma parte dela), a busca rasa a cortaria."""
    origem, outro, _ = ciclo
    parte = tmp_path / "parte"
    _git(tmp_path, "clone", "-q", "--depth=5", f"file://{origem}", str(parte))
    antes = _commits(parte)
    _git(outro, "commit", "-q", "--allow-empty", "-m", "mais um")
    _git(outro, "push", "-q", "origin", "HEAD:main")
    copia = tmp_path / "trabalho"
    _git(tmp_path, "clone", "-q", str(tmp_path / "origem.git"), str(copia))
    _git(copia, "update-ref", "refs/remotes/origin/main", "origin/main~1")
    assert subprocess.run(["bash", str(Path("scripts/gravar.sh").resolve()), "buscar"], cwd=copia).returncode == 0
    assert _commits(copia) == 44 and not (copia / ".git/shallow").exists()
    assert subprocess.run(["bash", str(Path("scripts/gravar.sh").resolve()), "buscar"], cwd=parte).returncode == 0
    assert _commits(parte) == antes + 1 > 5


def test_as_buscas_ao_mesmo_tempo_nao_se_atrapalham(ciclo):
    """Duas buscas rasas ao mesmo tempo disputam a lista dos commits cortados (69 falhas em 120, sem a vez); e a que foi morta no meio deixa as
    travas dela (a dessa lista ou a da referência da main), com que toda busca seguinte falharia."""
    origem, outro, maquina = ciclo
    for trava in ("shallow.lock", "refs/remotes/origin/main.lock"):
        (maquina / ".git" / trava).write_text("")

    def buscar(_: int) -> str:
        r = subprocess.run(["bash", "scripts/gravar.sh", "buscar"], cwd=maquina, capture_output=True, text=True, timeout=120)
        return r.stderr.strip() or str(r.returncode)

    def gravar(n: int) -> str:
        r = _acrescentar_e_gravar(maquina, f"20{n}")
        return "0" if r.returncode == 0 else r.stdout + r.stderr

    def outra_maquina(n: int) -> str:
        _git(outro, "commit", "-q", "--allow-empty", "-m", f"x{n}")
        for _ in range(20):                                            # a gravação do ciclo pode ter entrado antes
            if not subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=outro, capture_output=True).returncode:
                return "0"
            _git(outro, "pull", "-q", "--rebase", "origin", "main")
        return "não enviou"

    with ThreadPoolExecutor(4) as fios:
        feitos = [fios.map(buscar, range(20)), fios.map(buscar, range(20))]
        for n in range(5):
            feitos.append(fios.map(outra_maquina, [n]))
            feitos.append(fios.map(gravar, [n]))
            feitos[-1] = list(feitos[-1])
    resultados = [x for f in feitos for x in f]
    assert set(resultados) == {"0"}, [x for x in resultados if x != "0"][:3]
    linhas = _git(origem, "show", f"main:{DIARIO}").splitlines()
    assert len(linhas) == len(set(linhas)) == 6 and _git(origem, "log", "--format=%s", "main").count("x") >= 5


def test_a_busca_de_outro_processo_nao_tira_a_versao_de_que_a_gravacao_parte(ciclo, tmp_path):
    """Toda busca começa esvaziando o FETCH_HEAD, de onde a gravação lia a versão."""
    _programas(tmp_path / "programas", git=f"""{shutil.which("git")} "$@" || exit; [ "$1" != fetch ] || : > .git/FETCH_HEAD""")
    r = _acrescentar_e_gravar(ciclo[2], "300")
    assert r.returncode == 0 and "::error::" not in r.stdout, r.stdout + r.stderr


def test_a_arrumacao_que_o_git_deixa_em_segundo_plano_nao_prende_a_vez(ciclo, tmp_path):
    """No fim de uma busca, o git pode deixar a arrumação dele (gc) rodando por minutos: a busca seguinte não espera por ela."""
    _programas(tmp_path / "programas", git=f"""if [ "$1" = fetch ]; then /bin/sleep 25 > /dev/null 2>&1 & fi
exec {shutil.which("git")} "$@" """)
    inicio = time.monotonic()
    for _ in range(2):
        assert subprocess.run(["bash", "scripts/gravar.sh", "buscar"], cwd=ciclo[2], timeout=120).returncode == 0
    assert time.monotonic() - inicio < 20


def test_a_busca_sem_resposta_devolve_a_vez(ciclo, tmp_path):
    """A busca pendurada na rede é cortada em 60 s (aqui, 1) e diz que falhou; a seguinte não espera por ela."""
    _programas(tmp_path / "programas", timeout=f"""[ "$1" = 60 ] || exit 125; shift; exec {shutil.which("timeout")} 1 "$@" """,
               git=f"""[ "$1" = fetch ] && [ -e pendurada ] && exec /bin/sleep 90; exec {shutil.which("git")} "$@" """)
    (ciclo[2] / "pendurada").write_text("")
    inicio = time.monotonic()
    assert subprocess.run(["bash", "scripts/gravar.sh", "buscar"], cwd=ciclo[2], timeout=60).returncode != 0
    (ciclo[2] / "pendurada").unlink()
    assert subprocess.run(["bash", "scripts/gravar.sh", "buscar"], cwd=ciclo[2], timeout=60).returncode == 0
    assert time.monotonic() - inicio < 20


def test_so_o_gravar_sh_busca_a_main():
    """Uma busca comum em qualquer outro ponto do ciclo traria a história inteira de volta."""
    assert not [str(a) for a in Path("eldorado").rglob("*.py") if re.search(r"""["']git["'],\s*["'](fetch|pull)["']""", a.read_text(encoding="utf-8"))]
    script = "".join(x for x in Path("scripts/gravar.sh").read_text(encoding="utf-8").splitlines() if not x.strip().startswith("#"))
    assert script.count("git fetch") == 1


# --------------------------------------------------------------------------------- 3. a telemetria vencida
def test_a_telemetria_vencida_sai_do_repositorio_e_a_marca_que_nao_vence_fica(tmp_path, maquina_limpa):
    """24/12: a retenção de 30 dias apagava só na máquina, e os mesmos 4.988 arquivos (123 MB) voltavam em cada partida e em cada publicação do
    site. O arquivo que guarda um «ciente» da titular ou a marca de um ciclo dos pilotos não vence (R56): a remontagem dos bancos o lê."""
    dia = lambda n: subprocess.check_output(["date", "-u", "-d", f"{n} days ago", "+%Y/%m/%d"], text=True).strip()   # noqa: E731 — o relógio do script
    medida = lambda marca: gzip.compress(f'{{"id":"1","tipo":"medicao.registrada","dados":{{"marcador":"{marca}"}}}}\n'.encode())   # noqa: E731
    vencidos = [f"operacao/{dia(n)}/passagem.jsonl.gz" for n in (75, 31)]
    ficam = [f"operacao/{dia(n)}/passagem.jsonl.gz" for n in (29, 1)] + [f"operacao/{dia(75)}/titular-ciente.jsonl.gz", f"operacao/{dia(40)}/ciclos.jsonl.gz"]
    marcas = {"titular-ciente": "ciente:farol:fa_fecham_7d", "ciclos": "ciclo:reset"}
    origem, outro = _origem(tmp_path)
    _gravar_e_enviar(outro, "um mês de operação", {n: medida(marcas.get(Path(n).name.split(".")[0], "passagem")) for n in vencidos + ficam})
    maquina = _clonar_a_ponta(origem, tmp_path / "maquina")
    (maquina / ".inicio_ciclo").touch()
    do_outro = [f"operacao/{dia(n)}/outro.jsonl" for n in (29, 0)]
    _gravar_e_enviar(outro, "outro ciclo", dict.fromkeys([*do_outro, f"operacao/{dia(0)}/ação.jsonl"], "{}\n"))     # ausentes aqui, mas não vencidos
    do_outro.append(f'"operacao/{dia(0)}/a\\303\\247\\303\\243o.jsonl"')                         # como o git escreve o nome com acento
    parcial = _clonar_a_ponta(origem, tmp_path / "parcial")                                    # num clone parcial, o ausente só não foi baixado
    _git(parcial, "sparse-checkout", "set", "--no-cone", "/*", "!/operacao/")
    (parcial / ".inicio_ciclo").touch()
    r = subprocess.run(["bash", "scripts/gravar.sh"], cwd=parcial, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and set(vencidos) <= set(_git(origem, "ls-tree", "-r", "--name-only", "main").split()), r.stdout + r.stderr
    sqlite3.connect(tmp_path / "cerebro.db").close()
    assert reter(tmp_path / "cerebro.db", maquina / "eventos")["arquivos_apagados"] >= 2
    r = subprocess.run(["bash", "scripts/gravar.sh"], cwd=maquina, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert sorted(_git(origem, "ls-tree", "-r", "--name-only", "main").split()) == sorted(ficam + do_outro)


# --------------------------------------------------------------------------------- 4. a meia linha no fim do diário
@pytest.mark.parametrize("tipo", ["maquina.leitura", "medicao.registrada", "pagina.gravada"])     # o histórico, a telemetria e a leitura efêmera
def test_o_evento_depois_de_uma_escrita_cortada_nao_e_emendado_nela(tmp_path, tipo):
    """24/12: os diários do dia (os pilotos, a máquina, o portão) são reabertos por cada bloco e cada comando. A metade da última linha, de um
    processo morto, é tolerada na leitura; com o evento seguinte emendado nela, nenhum ciclo aplicava mais nenhum evento."""
    pasta = tmp_path / "eventos"

    def emitir(n: int) -> None:
        extra = {"documento_id": n, "numero": 1, "texto": f"{n}"} if tipo == "pagina.gravada" else {"em": f"{n}"}
        Diario(pasta, "interceptador-0").emitir(tipo, "teste", {**extra, **({"marcador": "x", "nivel": "sistema", "ponto": "v", "valor": n} if "medicao" in tipo else {})})

    def lidos() -> list[str]:
        return [e.dados.get("texto") or e.dados["em"] for e in ler(pasta)]
    emitir(1)
    emitir(2)
    arquivo = next(tmp_path.rglob("interceptador-0.jsonl"))
    primeira, segunda = arquivo.read_bytes().splitlines(keepends=True)
    for deixou, ficam in ((primeira + segunda[:60], ["1", "3"]),            # a metade nunca foi confirmada a quem a emitiu: sai
                          (primeira + segunda[:-1], ["1", "2", "3"]),       # o evento inteiro, só sem a quebra: fica
                          (primeira[:60], ["3"]), (b"", ["3"])):
        arquivo.write_bytes(deixou)
        emitir(3)
        assert lidos() == ficam and arquivo.read_bytes().endswith(b"\n")


def test_a_linha_que_outro_ainda_esta_escrevendo_nao_e_cortada(tmp_path):
    """Dois fios podem ter o mesmo arquivo do dia aberto: a linha que o outro ainda escreve não é uma metade abandonada, e quem chega espera."""
    Diario(tmp_path / "eventos", "espiao").emitir("maquina.leitura", "teste", {"em": "1"})
    arquivo = next(tmp_path.rglob("espiao.jsonl"))
    linha = arquivo.read_bytes().replace(b'"em":"1"', b'"em":"2"')
    with ThreadPoolExecutor(1) as fio, open(arquivo, "ab", buffering=0) as outro:
        fcntl.flock(outro, fcntl.LOCK_EX)
        outro.write(linha[:60])
        depois = fio.submit(Diario(tmp_path / "eventos", "espiao").emitir, "maquina.leitura", "teste", {"em": "3"})
        with pytest.raises(TimeoutError):
            depois.result(timeout=0.5)
        outro.write(linha[60:])
        fcntl.flock(outro, fcntl.LOCK_UN)
        depois.result(timeout=30)
    assert [e.dados["em"] for e in ler(tmp_path / "eventos")] == ["1", "2", "3"]


# --------------------------------------------------------------------------------- 5. o relatório à titular não espera a IA
@pytest.mark.parametrize("prioridades", [[{"o_que": "Inscrever no Edital 1", "por_que": "é ouro"}], ["Inscrever no Edital 1"], None])
def test_o_relatorio_a_titular_sai_na_hora_e_a_ia_o_completa_depois(tmp_path, monkeypatch, prioridades):
    """24/12: a passagem parava os 240 s do prazo da IA, de 4 a 6 vezes por dia (34,9 horas desde 25/10), e 503 de 504 relatórios saíram pela
    regra mesmo assim. O pedido vai sem os endereços: a busca na memória do Cérebro usa as palavras mais compridas, e eram todas endereços."""
    prazo, pedidos = threading.Event(), []

    def pedir(self, tarefa, pedido, *_):
        pedidos.append((self.cargo_nome, pedido))
        prazo.wait(8)
        if prioridades is None:
            raise ia.SemIA("a chamada à IA falhou: ReadTimeout: timed out")
        return {"resumo": "Decida já o Edital 1.", "prioridades": prioridades}, None
    monkeypatch.setattr(ia.IA, "disponivel", lambda self: True)
    monkeypatch.setattr(ia.IA, "pedir", pedir)
    livro = {"livro": "L-ab12", "titulo": "Edital 1", "orgao": "Secretaria", "uf": "GO", "link": "https://exemplo.gov.br/edital-1", "selo": "ouro",
             "fecha_em": "2026-12-26", "dias": 2, "fase": "preparacao"}
    monkeypatch.setattr(apresentar, "reunir", lambda dados, agora: {
        "em": agora.isoformat(), "abertas": 9, "ouro_abertas": 1, "fecham_em_7_dias": [livro], "fecham_em_7_dias_total": 1, "falta": {"aguardam_o_chrome": 0},
        "novidades": {"achados_aceitos": 1, "livros_novos": 1, "dos_pilotos": 0}, "sistema": {}})
    inicio = time.monotonic()
    r = apresentar.apresentar(tmp_path, tmp_path / "relatorios", datetime(2026, 12, 24, 18, tzinfo=timezone.utc))
    na_hora = json.loads((tmp_path / "relatorios" / "2026-12-24-1800.json").read_text(encoding="utf-8"))
    assert time.monotonic() - inicio < 4 and r["redigido_por"] == na_hora["redigido_por"] and na_hora["redigido_por"].startswith("a regra")
    [fio] = [f for f in threading.enumerate() if f.name == "relatorio"]
    assert fio.daemon                                                       # nem o fim do processo espera a IA
    prazo.set()
    fio.join(20)
    depois = json.loads((tmp_path / "relatorios" / "2026-12-24-1800.json").read_text(encoding="utf-8"))
    texto = (tmp_path / "relatorios" / "2026-12-24-1800.md").read_text(encoding="utf-8")
    assert depois["abertas"] == 9 and livro["link"] in texto
    if prioridades and isinstance(prioridades[0], dict):
        assert depois["redigido_por"].startswith("a IA do Comandante") and "Inscrever no Edital 1" in texto
    elif prioridades:                                                       # a resposta noutro formato não estraga o relatório
        assert depois["redigido_por"].startswith("a regra") and "AttributeError" in depois["sem_a_ia"] and "Decidir a inscrição em «Edital 1»" in texto
    else:                                                                   # a falha não some: o motivo fica no arquivo
        assert depois["redigido_por"].startswith("a regra") and "ReadTimeout" in depois["sem_a_ia"] and "Decidir a inscrição em «Edital 1»" in texto
    [(cargo, pedido)] = pedidos
    assert cargo == "comandante" and "Edital 1" in pedido and "://" not in pedido and "L-ab12" not in pedido


# --------------------------------------------------------------------------------- 6. o índice de busca dos bancos
def test_a_manutencao_junta_os_pedacos_do_indice_de_busca(tmp_path, bancos):
    """24/12: cada evento é uma gravação, e o índice da busca (FTS5) guarda um pedaço por gravação, com o que já foi apagado junto; o VACUUM
    não os junta (na produção tirava 4 MB de 1.864). O «optimize» deixa um pedaço só, com as mesmas linhas e as mesmas respostas."""
    linhas = {"memoria": ("cerebro", "INSERT INTO memoria(tabela, ref, texto, em) VALUES ('achado', ?, ?, '2026-12-24')"),
              "busca": ("biblioteca", "INSERT INTO busca(rowid, texto) VALUES (?, ?)")}
    for tabela, (banco, sql) in linhas.items():
        for n in range(1, 901):
            with bancos[banco] as con:
                con.execute(sql, (n, f"Edital de chamamento público número {n} da Secretaria de Cultura, valor de R$ {n * 7919 % 100003} para projetos"))
        with bancos[banco] as con:
            con.execute(f"DELETE FROM {tabela} WHERE rowid <= 500")

    def estado(tabela: str) -> tuple[list[int], list[int], int, int]:
        con = bancos[linhas[tabela][0]]
        achar = lambda termo: [r[0] for r in con.execute(f"SELECT rowid FROM {tabela} WHERE {tabela} MATCH ? ORDER BY rowid", (termo,))]   # noqa: E731
        return (achar("secretaria"), achar("777"), con.execute(f"SELECT COUNT(DISTINCT segid) FROM {tabela}_idx").fetchone()[0],
                con.execute(f"SELECT SUM(LENGTH(block)) FROM {tabela}_data").fetchone()[0])
    antes = {t: estado(t) for t in linhas}
    otimizar(tmp_path)
    for tabela, (todos, um, pedacos, tamanho) in antes.items():
        agora = estado(tabela)
        assert agora[:2] == (todos, um) and todos == list(range(501, 901)) and 777 in um
        assert pedacos > 1 and agora[2] == 1 and agora[3] < tamanho, f"{tabela}: {pedacos} pedaços e {tamanho} bytes → {agora[2:]}"
    assert estado("memoria")[3] < antes["memoria"][3] / 2


# --------------------------------------------------------------------------------- 7. a cópia dos bancos no Painel
def test_o_painel_so_guarda_a_reserva_de_seis_em_seis_horas_quando_ha_a_guarda_do_ciclo(tmp_path):
    """24/12: 45 de 60 publicações salvavam os bancos (cerca de 159 cópias de 1,1 GB por dia num espaço de 10 GB), e a restaurada era sempre a do
    ciclo. A do Painel serve se a do ciclo sumir: com ela presente, basta uma no começo de cada 6 horas. Sem ela, a cada 30 min, como era."""
    passo = _passo("painel", "publicar", "A guarda é renovada?")
    (tmp_path / "dados").mkdir()
    (tmp_path / "verificacao" / "vereditos").mkdir(parents=True)
    (tmp_path / "datetime.py").write_text(                                                             # o relógio do passo, na hora do ensaio
        "import os\nfrom _datetime import *\nimport _datetime\nclass datetime(_datetime.datetime):\n"
        "    @classmethod\n    def now(cls, tz=None):\n        return cls.fromisoformat(os.environ['AGORA'])\n", encoding="utf-8")

    def renovar(hora: str, guarda: str, idade_min: int = 45) -> bool:
        agora = datetime.fromisoformat(f"2026-12-24T{hora}:00+00:00")
        (tmp_path / "dados" / "aplicados.json").write_text(json.dumps({"em": (agora - timedelta(minutes=idade_min)).isoformat()}), encoding="utf-8")
        (tmp_path / "saida").write_text("", encoding="utf-8")
        _rodar(passo["run"], tmp_path, GITHUB_OUTPUT=str(tmp_path / "saida"), AGORA=agora.isoformat(), GUARDA=guarda)
        return {"renovar=true": True, "renovar=false": False}[(tmp_path / "saida").read_text(encoding="utf-8").strip()]
    do_ciclo = "eldorado-bancos-51504251474-h2"
    assert [h for h in range(24) if renovar(f"{h:02d}:05", do_ciclo)] == [0, 6, 12, 18]
    assert not renovar("09:40", do_ciclo) and not renovar("06:12", do_ciclo) and renovar("06:05", do_ciclo, idade_min=3)
    for outra in ("", "painel-bancos-51555194193"):
        assert renovar("09:40", outra) and not renovar("09:40", outra, idade_min=5), outra
    (tmp_path / "verificacao" / "vereditos" / "novo.json").write_text("{}", encoding="utf-8")
    assert not renovar("06:05", do_ciclo) and not renovar("09:40", "")                                    # o veredito só desta publicação não entra
    de_qual = "${{ steps.guarda_restaurada.outputs.cache-matched-key || steps.guarda_de_novo.outputs.cache-matched-key }}"   # R144: a segunda tentativa
    assert passo["id"] == "guarda" and passo["env"] == {"GUARDA": de_qual}


# --------------------------------------------------------------------------------- 8. o Painel baixa só o que a guarda não tem
def _baixar_como_a_acao(origem: Path, pasta: Path) -> None:
    """O actions/checkout do Painel, com as opções dele: os padrões, e o conteúdo dos arquivos só quando faz falta."""
    opcoes = next(p for p in _fluxo("painel")["jobs"]["publicar"]["steps"] if p.get("uses", "").startswith("actions/checkout@")).get("with") or {}
    padroes = opcoes.get("sparse-checkout", "")
    subprocess.run(["git", "init", "-q", "-b", "main", str(pasta)], check=True)
    _git(pasta, "remote", "add", "origin", f"file://{origem}")
    _git(pasta, "fetch", "-q", "--depth=1", *(["--filter=blob:none"] if padroes else []), "origin", "+refs/heads/main:refs/remotes/origin/main")
    if padroes:
        assert opcoes["sparse-checkout-cone-mode"] is False
        _git(pasta, "config", "core.sparseCheckout", "true")
        (pasta / ".git" / "info" / "sparse-checkout").write_text(padroes, encoding="utf-8")
    _git(pasta, "checkout", "-q", "-B", "main", "refs/remotes/origin/main")


@pytest.mark.parametrize("guarda", ["inteira", "inteira, de 6 dias antes", "sem a marca", "sem os bancos", "nenhuma"])
def test_o_painel_baixa_so_o_que_a_guarda_nao_tem_e_aplica_os_mesmos_eventos(tmp_path, maquina_limpa, monkeypatch, guarda):
    """24/12: cada publicação baixava 636 MB em 95 s, e com a guarda dos bancos só abria os arquivos de eventos que ela não conhece. O site gerado
    das duas formas com os bancos da produção saiu igual (3.977 arquivos). Sem a guarda, a remontagem precisa de tudo, da fotografia inclusive. Com
    o ciclo parado há dias, a guarda é velha, e o que ele gravou depois dela tem de vir (em 10/12, 416 kB na hora seguinte a uma guarda)."""
    guarda, _, velha = guarda.partition(", ")
    dia = lambda n: subprocess.check_output(["date", "-u", "-d", f"{n} days ago", "+%Y/%m/%d"], text=True).strip()   # noqa: E731 — o relógio do script
    linhas = lambda n: b"\n" * n   # noqa: E731
    conhecidos = {f"eventos/{dia(40)}/passagem.jsonl": 3, f"operacao/{dia(20)}/passagem.jsonl.gz": 5, f"eventos/{dia(5)}/espiao.jsonl": 2}
    crescem, novos = {f"eventos/{dia(1)}/espiao.jsonl": 9, f"operacao/{dia(3)}/ciclo.jsonl": 4}, {f"eventos/{dia(0)}/ciclo.jsonl": 6}
    recusado = {f"eventos/{dia(45)}/evento-recusado.jsonl": 7}                                       # o arquivo com evento recusado não entra na marca
    if velha:
        conhecidos.popitem()
        crescem[f"eventos/{dia(6)}/espiao.jsonl"] = 8                                                 # o dia em que o ciclo parou
    historico = {**conhecidos, **crescem, **novos, **recusado}
    resto = {"codigo.py": "x = 1\n", "dados/ia/exemplos.json": "{}", "backups/livros.json": "[]", "dados/biblioteca.db": "a fotografia", "dados/cerebro.db": "a fotografia",
             "scripts/guarda_bancos.py": Path("scripts/guarda_bancos.py").read_text(encoding="utf-8")}
    origem, inteira = _origem(tmp_path)
    _git(origem, "config", "uploadpack.allowFilter", "true")
    _git(origem, "config", "uploadpack.allowAnySHA1InWant", "true")
    _gravar_e_enviar(inteira, "o histórico", {**{a: gzip.compress(linhas(n)) if a.endswith(".gz") else linhas(n) for a, n in historico.items()}, **resto})
    pasta = tmp_path / "publicacao"
    _baixar_como_a_acao(origem, pasta)
    arquivos = lambda: {a.relative_to(pasta).as_posix() for a in pasta.rglob("*") if a.is_file() and ".git/" not in a.as_posix()}   # noqa: E731
    assert arquivos() == {"codigo.py", "dados/ia/exemplos.json", "scripts/guarda_bancos.py"}          # os 600 MB ficam de fora
    passos = _fluxo("painel")["jobs"]["publicar"]["steps"]
    trazer = next(i for i, p in enumerate(passos) if p.get("name", "").startswith("O histórico que a guarda não tem"))
    assert "cache/restore" in passos[trazer - 1]["uses"] and passos[trazer + 1]["run"] == "eldorado iniciar"
    marca = {**{a: (inteira / a).stat().st_size for a in conhecidos}, **dict.fromkeys(crescem, 1)}
    em = f"{dia(6 if velha else 0).replace('/', '-')}T12:00:00+00:00"                                 # a data da guarda, também pelo relógio do script
    if guarda in ("inteira", "sem a marca"):
        for banco in ("biblioteca", "cerebro"):
            (pasta / "dados" / f"{banco}.db").write_text("os bancos da guarda", encoding="utf-8")
    if guarda in ("inteira", "sem os bancos"):
        (pasta / "dados" / "aplicados.json").write_text(json.dumps({"em": em, "arquivos": marca}), encoding="utf-8")
    git = """[ "$1" = sparse-checkout ] && ! [ -e "$CAIU" ] && { touch "$CAIU"; echo "a rede caiu" >&2; exit 128; }; exec "$GIT_DE_VERDADE" "$@" """
    r = _rodar(passos[trazer]["run"], pasta, PATH=_programas(tmp_path / "caiu", git=git), CAIU=str(tmp_path / "caiu.txt"), GIT_DE_VERDADE=shutil.which("git"))
    assert r.returncode == 0 and (tmp_path / "caiu.txt").exists(), r.stdout + r.stderr                 # a rede que cai uma vez não perde a publicação
    (pasta / "passo.sh").unlink()

    def a_aplicar(onde: Path) -> dict:
        monkeypatch.chdir(onde)
        lidos: dict = {}
        assert list(ler("eventos", pular=marca if guarda == "inteira" else {}, lidos=lidos)) == []
        return lidos
    if guarda == "inteira":
        assert a_aplicar(pasta) == a_aplicar(inteira) and set(a_aplicar(pasta)) == {*crescem, *novos, *recusado}
        faltam = _git(pasta, "rev-list", "--objects", "--missing=print", "HEAD")                       # o que o git não tem (e não foi baixado)
        assert all("?" + _git(inteira, "rev-parse", f"HEAD:{a}") in faltam for a in (*conhecidos, "backups/livros.json", "dados/biblioteca.db"))
    else:
        assert a_aplicar(pasta) == a_aplicar(inteira) and arquivos() - {"dados/aplicados.json"} == {*historico, *resto}
    assert (pasta / "dados/biblioteca.db").read_text(encoding="utf-8") == ("os bancos da guarda" if guarda in ("inteira", "sem a marca") else "a fotografia")
