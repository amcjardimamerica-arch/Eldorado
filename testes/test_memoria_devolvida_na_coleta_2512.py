"""25/12/2026 (validação diária): a memória da coleta longa volta ao sistema no fim da etapa «acionar», e não só no fim da passagem."""
from types import SimpleNamespace

from eldorado.base.cerebro import governador, regencia


def test_a_etapa_acionar_devolve_a_memoria_e_mantem_os_achados(monkeypatch, tmp_path):
    chamadas = []
    monkeypatch.setattr(governador, "liberar_memoria", lambda: chamadas.append(1) or 0.0)
    monkeypatch.setattr(regencia, "carregar_registro", lambda caminho: SimpleNamespace(ids=lambda: []))
    monkeypatch.setattr(regencia.Regencia, "acionar", lambda self, plano, execucao=None: ([{"id": "a1"}], []))
    contexto = SimpleNamespace(diario=SimpleNamespace(emitir=lambda *a, **k: None), execucao="e1")
    saida = regencia.no_acionar([{"plano": {"motores": []}}], {"dados": str(tmp_path), "carga_fixa": 0.1}, contexto)
    assert saida == [{"id": "a1"}]
    assert chamadas == [1]
