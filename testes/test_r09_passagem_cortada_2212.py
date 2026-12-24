"""22/12/2026 (R09: «PARA e PERDE tudo o que estava em andamento; ao religar, RECOMEÇA DO ZERO, sem dados de um processo
pela metade»). Na parada à força da implantação, a passagem cortada importou o veredito de 5 livros do Farol: o arquivo foi
para importados/ no repositório, mas os eventos dela (o veredito gravado e a passagem ao arquivo) não; e o banco guardado
no fim do trabalho cancelado levou a passagem cortada ao ciclo seguinte. Agora: (1) o veredito importado por uma passagem
ainda em andamento fica na caixa do repositório até ela terminar; (2) cancelado o trabalho, os bancos não são guardados."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]


def _git(pasta: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(pasta), *args], check=True, capture_output=True, text=True).stdout


def _gravar(ciclo: Path) -> str:
    amb = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GITHUB_REPOSITORY")}
    s = subprocess.run(["bash", "scripts/gravar.sh"], cwd=ciclo, env=amb, capture_output=True, text=True, timeout=120)
    assert s.returncode == 0, s.stdout + s.stderr
    _git(ciclo, "fetch", "-q", "origin", "main")
    return _git(ciclo, "ls-tree", "-r", "--name-only", "FETCH_HEAD")


@pytest.mark.skipif(shutil.which("git") is None, reason="sem git")
def test_o_veredito_da_passagem_em_andamento_fica_na_caixa_ate_ela_terminar(tmp_path):
    origem = tmp_path / "origem.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origem)], check=True)
    semente = tmp_path / "semente"
    subprocess.run(["git", "clone", "-q", str(origem), str(semente)], check=True)
    _git(semente, "config", "user.name", "teste")
    _git(semente, "config", "user.email", "teste@exemplo")
    cx = semente / "verificacao" / "vereditos"
    cx.mkdir(parents=True)
    (cx / "v.json").write_text('{"v": 1}')
    _git(semente, "add", "-A")
    _git(semente, "commit", "-q", "-m", "semente")
    _git(semente, "push", "-q", "origin", "HEAD:main")
    ciclo = tmp_path / "ciclo"
    subprocess.run(["git", "clone", "-q", str(origem), str(ciclo)], check=True)
    _git(ciclo, "config", "user.name", "teste")
    _git(ciclo, "config", "user.email", "teste@exemplo")
    (ciclo / "scripts").mkdir(exist_ok=True)
    shutil.copy(RAIZ / "scripts" / "gravar.sh", ciclo / "scripts" / "gravar.sh")
    # a passagem começou há um minuto (o id da execução: nanossegundos desde 1970) e importou o veredito
    # (pelo relógio que o script lê, o do computador: no ensaio da semana o calendário do Python anda à frente)
    inicio_ns = int(subprocess.check_output(["date", "+%s%N"])) - 60 * 10**9
    evs = ciclo / "eventos" / "2026" / "12" / "22" / f"{inicio_ns:020d}-000004-abcd1234.jsonl"
    evs.parent.mkdir(parents=True)
    evs.write_text('{"id":"1","tipo":"execucao.iniciada","modulo":"x","em":"2026-12-22T00:00:00+00:00","dados":{}}\n')
    imp = ciclo / "verificacao" / "vereditos" / "importados"
    imp.mkdir()
    (ciclo / "verificacao" / "vereditos" / "v.json").rename(imp / "v.json")
    os.utime(imp / "v.json")
    arvore = _gravar(ciclo)
    assert "verificacao/vereditos/v.json" in arvore, "a passagem em andamento: o veredito fica na caixa do repositório"
    assert "verificacao/vereditos/importados/v.json" not in arvore
    assert evs.relative_to(ciclo).as_posix() not in arvore, "a passagem em andamento não é gravada"
    with evs.open("a") as f:      # a passagem terminou: tudo vai ao repositório
        f.write('{"id":"2","tipo":"execucao.concluida","modulo":"x","em":"2026-12-22T00:01:00+00:00","dados":{}}\n')
    arvore = _gravar(ciclo)
    assert "verificacao/vereditos/importados/v.json" in arvore and "verificacao/vereditos/v.json" not in arvore
    assert evs.relative_to(ciclo).as_posix() in arvore


def test_cancelado_o_trabalho_os_bancos_nao_sao_guardados():
    passos = yaml.safe_load((RAIZ / ".github/workflows/eldorado.yml").read_text(encoding="utf-8"))["jobs"]["passagem"]["steps"]
    prep = next(p for p in passos if p.get("name", "").startswith("Guarda do fim — preparar"))
    assert prep["env"]["SITUACAO_DO_TRABALHO"] == "${{ job.status }}"
    assert '"$SITUACAO_DO_TRABALHO" = "cancelled"' in prep["run"] and "mv dados/biblioteca.db dados/cerebro.db dados/aplicados.json" in prep["run"]
    salvar = next(p for p in passos if p.get("name", "").startswith("Guarda do fim — salvar"))
    assert set(salvar["with"]["path"].split()) == {"dados/biblioteca.db", "dados/cerebro.db", "dados/aplicados.json"}, \
        "os bancos movidos não são guardados (sem eles, a guarda do fim não é salva e a limpeza não apaga as de hora)"
    limpar = Path(RAIZ / "scripts" / "guarda_bancos.py").read_text(encoding="utf-8")
    assert "nada é apagado" in limpar, "sem a guarda do fim, as guardas de hora ficam"
