"""12/12/2026: 150 dos 256 vereditos de 10/12 nunca entraram. As partes 2, 3 e 5 do lote regravado tinham o NOME das partes
já importadas de manhã (outro conteúdo, outros livros); a busca no repositório pulava o arquivo cujo nome já estava em
importados/, e a gravação tirava a caixa de entrada do repositório como se fosse o mesmo arquivo. Agora o que decide é o
conteúdo: o arquivo novo com nome repetido entra com a assinatura no nome, e só o mesmo conteúdo conta como já importado."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from eldorado.base.cartorio.analise_externa import assinar_se_repetido, blob_git, nome_na_caixa

RAIZ = Path(__file__).resolve().parents[1]


def test_o_nome_repetido_com_outro_conteudo_entra_com_a_assinatura(tmp_path):
    imp = tmp_path / "importados"
    imp.mkdir()
    (imp / "veredito-lote-x-parte-2.json").write_bytes(b'{"v": "manha"}')
    assert nome_na_caixa(imp, "veredito-lote-x-parte-2.json", b'{"v": "manha"}') is None      # o mesmo: já importado
    novo = nome_na_caixa(imp, "veredito-lote-x-parte-2.json", b'{"v": "noite"}')
    noite = b'{"v": "noite"}'
    assert novo == f"veredito-lote-x-parte-2--{blob_git(noite)[:8]}.json"
    (imp / novo).write_bytes(b'{"v": "noite"}')
    assert nome_na_caixa(imp, "veredito-lote-x-parte-2.json", b'{"v": "noite"}') is None      # e não volta duas vezes
    assert nome_na_caixa(imp, "veredito-lote-x-parte-3.json", b"{}") == "veredito-lote-x-parte-3.json"


def test_a_importacao_nao_apaga_o_registro_do_primeiro(tmp_path):
    imp = tmp_path / "importados"
    imp.mkdir()
    (imp / "v.json").write_bytes(b"1")
    arq = tmp_path / "v.json"
    arq.write_bytes(b"2")
    novo = assinar_se_repetido(imp, arq)
    assert novo.name.startswith("v--") and novo.parent == tmp_path and novo.read_bytes() == b"2" and not arq.exists()
    outro = tmp_path / "w.json"
    outro.write_bytes(b"3")
    assert assinar_se_repetido(imp, outro) == outro


def _git(pasta: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(pasta), *args], check=True, capture_output=True, text=True).stdout


@pytest.mark.skipif(shutil.which("git") is None, reason="sem git")
def test_a_gravacao_so_tira_da_caixa_o_que_foi_importado_com_o_mesmo_conteudo(tmp_path):
    origem = tmp_path / "origem.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origem)], check=True)
    semente = tmp_path / "semente"
    subprocess.run(["git", "clone", "-q", str(origem), str(semente)], check=True)
    for p in (semente,):
        _git(p, "config", "user.name", "teste")
        _git(p, "config", "user.email", "teste@exemplo")
    cx = semente / "verificacao" / "vereditos"
    (cx / "importados").mkdir(parents=True)
    (cx / "importados" / "a.json").write_text('{"v": "manha"}')
    (cx / "importados" / "b.json").write_text('{"v": "b"}')
    (cx / "a.json").write_text('{"v": "noite"}')      # nome repetido, conteúdo novo, ainda não lido
    (cx / "b.json").write_text('{"v": "b"}')          # o mesmo conteúdo do importado
    _git(semente, "add", "-A")
    _git(semente, "commit", "-q", "-m", "semente")
    _git(semente, "push", "-q", "origin", "HEAD:main")
    ciclo = tmp_path / "ciclo"
    subprocess.run(["git", "clone", "-q", str(origem), str(ciclo)], check=True)
    _git(ciclo, "config", "user.name", "teste")
    _git(ciclo, "config", "user.email", "teste@exemplo")
    (ciclo / "scripts").mkdir(exist_ok=True)
    shutil.copy(RAIZ / "scripts" / "gravar.sh", ciclo / "scripts" / "gravar.sh")
    (ciclo / "verificacao" / "vereditos" / "a.json").unlink()      # o ciclo não trouxe (ou ainda não leu) o arquivo novo
    (ciclo / "verificacao" / "vereditos" / "b.json").unlink()      # este, o ciclo importou
    amb = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GITHUB_REPOSITORY")}
    s = subprocess.run(["bash", "scripts/gravar.sh"], cwd=ciclo, env=amb, capture_output=True, text=True, timeout=120)
    assert s.returncode == 0, s.stdout + s.stderr
    _git(ciclo, "fetch", "-q", "origin", "main")
    arvore = _git(ciclo, "ls-tree", "-r", "--name-only", "FETCH_HEAD")
    assert "verificacao/vereditos/a.json" in arvore          # o novo com nome repetido fica na caixa
    assert "verificacao/vereditos/b.json" not in arvore      # o já importado sai
