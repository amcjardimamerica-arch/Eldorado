"""03/12/2026 (manutenção da Sala): os 5 «evento recusado» vermelhos (livro.vinculado e certidao.gravada de um achado ou
documento que «não existia») tinham uma só causa: o diário de NOME FIXO dos pilotos (espiao.jsonl, interceptador-K.jsonl,
maquina.jsonl) recebe acréscimos de dois ciclos no mesmo dia — o bloco novo começa antes de o anterior terminar de gravar — e
a gravação subia a cópia de cada um, apagando as linhas do outro (5 quedas por dia em cada piloto; 46 mil eventos de 26/11 a
03/12, entre eles os achados que a passagem já tinha decidido). A gravação agora sobe a união das linhas."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
ARQ = "eventos/2026/12/03/espiao.jsonl"


def _git(pasta: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(pasta), *args], check=True, capture_output=True, text=True).stdout


def _clone(origem: Path, destino: Path) -> Path:
    subprocess.run(["git", "clone", "-q", str(origem), str(destino)], check=True)
    _git(destino, "config", "user.name", "teste")
    _git(destino, "config", "user.email", "teste@exemplo")
    (destino / "scripts").mkdir(exist_ok=True)
    shutil.copy(RAIZ / "scripts" / "gravar.sh", destino / "scripts" / "gravar.sh")
    return destino


def _acrescentar(pasta: Path, *linhas: str) -> None:
    p = pasta / ARQ
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write("".join(ln + "\n" for ln in linhas))


def _gravar(pasta: Path) -> subprocess.CompletedProcess:
    amb = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GITHUB_REPOSITORY")}
    return subprocess.run(["bash", "scripts/gravar.sh"], cwd=pasta, env=amb, capture_output=True, text=True, timeout=120)


@pytest.mark.skipif(shutil.which("git") is None or shutil.which("awk") is None, reason="sem git ou awk")
def test_dois_ciclos_no_mesmo_dia_nao_apagam_as_linhas_um_do_outro(tmp_path):
    origem = tmp_path / "origem.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origem)], check=True)
    semente = _clone(origem, tmp_path / "semente")
    _acrescentar(semente, '{"id":"01","tipo":"modulo.registrado"}')
    _git(semente, "add", ARQ)
    _git(semente, "commit", "-q", "-m", "semente")
    _git(semente, "push", "-q", "origin", "HEAD:main")

    velho = _clone(origem, tmp_path / "ciclo-velho")      # o bloco que está terminando
    novo = _clone(origem, tmp_path / "ciclo-novo")        # o bloco seguinte, que começou antes de o velho gravar
    _acrescentar(velho, '{"id":"02","tipo":"achado.entregue","dados":{"id":"interceptador-L-x-3"}}')
    assert _gravar(velho).returncode == 0
    _acrescentar(novo, '{"id":"03","tipo":"pertinencia.decidida"}')
    saida = _gravar(novo)
    assert saida.returncode == 0, saida.stdout + saida.stderr
    assert "união com o repositório" in saida.stdout

    _git(semente, "fetch", "-q", "origin", "main")
    linhas = _git(semente, "show", f"FETCH_HEAD:{ARQ}").splitlines()
    assert sorted(linhas) == sorted({'{"id":"01","tipo":"modulo.registrado"}',
                                     '{"id":"02","tipo":"achado.entregue","dados":{"id":"interceptador-L-x-3"}}',
                                     '{"id":"03","tipo":"pertinencia.decidida"}'}), linhas
    assert len(linhas) == len(set(linhas))                # a união nunca duplica uma linha

    # o ciclo velho grava de novo (sem as linhas do novo): a do novo continua lá
    _acrescentar(velho, '{"id":"04","tipo":"maquina.leitura"}')
    assert _gravar(velho).returncode == 0
    _git(semente, "fetch", "-q", "origin", "main")
    linhas = _git(semente, "show", f"FETCH_HEAD:{ARQ}").splitlines()
    assert {'{"id":"03","tipo":"pertinencia.decidida"}', '{"id":"04","tipo":"maquina.leitura"}'} <= set(linhas)
    assert len(linhas) == len(set(linhas)) == 4


def test_o_item_legislativo_nao_chega_a_pertinencia_como_achado():
    """al-8154 (7 repetições): o ato legislativo que não abre oportunidade vai à tabela de leis (lei.registrada) e o
    encaminhamento devolve só a marca {"lei", "motor"}; a Pertinência tentava convertê-la em achado (sem id) e abria
    alarme a cada passagem. A marca é reconhecida e não é decidida (a lei já foi registrada)."""
    from types import SimpleNamespace

    from eldorado.base.cerebro import pertinencia

    emitidos = []
    contexto = SimpleNamespace(diario=SimpleNamespace(emitir=lambda tipo, modulo, dados: emitidos.append((tipo, dados))))
    itens = [{"lei": "leg-congresso-nacional-pesquisa-L-79bfcc274c6b86e0-2026-11-26", "motor": "congresso-nacional"}]
    saida = pertinencia.no_decidir(itens, {"missao": "eldorado.base.missao.oportunidades:MissaoOportunidades"}, contexto)
    assert saida == [] or all("lei" not in (x or {}) for x in saida)
    assert not [d for t, d in emitidos if t == "alarme.aberto"], emitidos
