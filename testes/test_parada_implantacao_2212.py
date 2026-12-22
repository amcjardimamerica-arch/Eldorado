"""22/12/2026 (R09): a implantação esperava 43 a 46 minutos em quatro de quatro vezes, três delas com a parada à força, porque
o laço parado no 1º bloco recomeçava no 2º, no 3º, no 4º e no 5º. A parada vale para a execução inteira."""
from pathlib import Path

import pytest
import yaml

from eldorado.base.nucleo import comandos


def test_o_bloco_seguinte_nao_comeca_depois_da_parada(monkeypatch, capsys):
    monkeypatch.setenv("ELDORADO_PARAR", "implantacao")
    monkeypatch.delenv("ELDORADO_SAIDA_DIRETA", raising=False)
    monkeypatch.setattr(comandos, "_cfg", lambda *_: pytest.fail("o bloco começou"))
    comandos.permanente()
    assert "este bloco não começa" in capsys.readouterr().out


def test_o_aviso_vai_para_o_ambiente_do_trabalho_so_nos_blocos(monkeypatch, tmp_path):
    env = tmp_path / "env"
    monkeypatch.setenv("GITHUB_ENV", str(env))
    monkeypatch.delenv("ELDORADO_SAIDA_DIRETA", raising=False)
    comandos._avisar_os_blocos_seguintes()
    assert not env.exists()
    monkeypatch.setenv("ELDORADO_SAIDA_DIRETA", "1")
    comandos._avisar_os_blocos_seguintes()
    assert env.read_text(encoding="utf-8") == "ELDORADO_PARAR=implantacao\n"


def test_os_cinco_blocos_do_laco_gravam_antes_de_avisar():
    passos = yaml.safe_load(Path(".github/workflows/eldorado.yml").read_text(encoding="utf-8"))["jobs"]["passagem"]["steps"]
    blocos = [p for p in passos if "eldorado permanente" in p.get("run", "")]
    assert len(blocos) == 5 and all(p["env"]["ELDORADO_SAIDA_DIRETA"] == "1" for p in blocos)
    fonte = Path("eldorado/base/nucleo/comandos.py").read_text(encoding="utf-8")
    assert fonte.index("gravar_agora(esperar=True)") < fonte.index("        _avisar_os_blocos_seguintes()")


def test_a_implantacao_so_tira_da_fila_o_que_nao_comecou():
    texto = Path(".github/workflows/implantar.yml").read_text(encoding="utf-8")
    pedido = texto[texto.index("- name: 1."):texto.index("- name: 2.")]
    assert 'select(.status=="pending")' in pedido and "in_progress" not in pedido
