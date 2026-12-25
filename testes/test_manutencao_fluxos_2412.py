"""A manutenção de 24/12/2026 nos fluxos do GitHub, na gravação e no núcleo.

1. O ciclo que cai é religado em minutos: o GitHub não avisa o vigia do fim de uma execução iniciada pelo robô (0 vezes em 722 ciclos), e
   agora é o próprio ciclo que o chama, de outra máquina. E a falha de um passo (a continuação, o pedido de implantação, o motor da IA, a
   fila da leitura dupla) aparece como falha."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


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
  *"/commits?"*) f=commits ;;
  "run list"*eldorado.yml*) f=ciclos ;;
  "run list"*implantar.yml*) f=implantacoes ;;
  *"/jobs"*) f=trabalhos ;;
  "api "*"/actions/runs/"*) f=execucao ;;
  *) exit 0 ;;
esac
jq -r "$filtro" "$DADOS/$f.json" """


def _vigiar(tmp_path: Path, ciclos: list, implantacoes: list = (), evento: str = "workflow_dispatch", falha: str = "", entradas: dict | None = None,
            trabalhos: list = (), parado_ha: int = 5) -> tuple[int, str]:
    """O passo do vigia com as listas dadas: o código de saída e, em ordem, o que ele pediu ao GitHub (as esperas também)."""
    if not shutil.which("jq"):
        pytest.skip("sem o jq nesta máquina")
    desde = subprocess.check_output(["date", "-u", "-d", f"{parado_ha} minutes ago", "+%Y-%m-%dT%H:%M:%SZ"], text=True).strip()   # o relógio do passo
    registro = tmp_path / "registro.txt"
    registro.write_text("")
    for nome, dado in {"ciclos": ciclos, "implantacoes": list(implantacoes), "trabalhos": {"jobs": list(trabalhos)}, "execucao": {"run_started_at": desde},
                       "commits": [{"commit": {"message": "Eldorado: trabalho até 17:00", "committer": {"date": desde}}}]}.items():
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


def _gravar_e_enviar(pasta: Path, texto: str, arquivos: dict[str, str]) -> str:
    for nome, conteudo in arquivos.items():
        a = pasta / nome
        a.parent.mkdir(parents=True, exist_ok=True)
        a.write_text(conteudo)
    _git(pasta, "add", "-A")
    _git(pasta, "commit", "-q", "-m", texto)
    _git(pasta, "push", "-q", "origin", "HEAD:main")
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
