import pytest

from eldorado.base.nucleo.eventos import CATALOGO, Diario, EventoInvalido, criar, ler


def test_tipo_fora_do_catalogo_e_recusado():
    with pytest.raises(EventoInvalido):
        criar("livro.apagado", "teste", {})


def test_evento_exige_modulo_e_dados_em_dicionario():
    with pytest.raises(EventoInvalido):
        criar("livro.criado", "", {})
    with pytest.raises(EventoInvalido):
        criar("livro.criado", "teste", [1, 2])


def test_diario_preserva_a_ordem_de_criacao(tmp_path):
    d = Diario(tmp_path)
    ids = [d.emitir("maquina.leitura", "teste", {"em": str(i)}).id for i in range(200)]
    assert [e.id for e in ler(tmp_path)] == ids


def test_linha_corrompida_nao_e_ignorada(tmp_path):
    d = Diario(tmp_path)
    d.emitir("maquina.leitura", "teste", {"em": "1"})
    with open(d.arquivo, "ab") as f:
        f.write(b'{"quebrado": \n')
    with pytest.raises(EventoInvalido, match="linha 2"):
        list(ler(tmp_path))


def test_a_linha_que_ainda_esta_sendo_escrita_nao_derruba_a_leitura(tmp_path, monkeypatch):
    """24/12/2026: os pilotos escrevem enquanto a passagem lê. A última linha, sem a quebra no fim, ainda não é um evento; quando ela
    termina, o arquivo cresceu e é lido de novo. A linha terminada e corrompida continua a ser erro."""
    from eldorado.base.nucleo import eventos
    d = Diario(tmp_path)
    for i in range(3):
        d.emitir("maquina.leitura", "teste", {"em": str(i)})
    inteiro = d.arquivo.read_bytes()
    fim_da_segunda = inteiro.index(b"\n", inteiro.index(b"\n") + 1) + 1
    for limite in (eventos.LIMITE_LEITURA_INTEIRA, 0):                  # a leitura de uma vez e a leitura aos poucos
        monkeypatch.setattr(eventos, "LIMITE_LEITURA_INTEIRA", limite)
        lidos: dict = {}
        d.arquivo.write_bytes(inteiro[:fim_da_segunda + 30])
        assert [e.dados["em"] for e in ler(tmp_path, lidos=lidos)] == ["0", "1"]
        d.arquivo.write_bytes(inteiro)
        assert [e.dados["em"] for e in ler(tmp_path, pular=lidos)] == ["0", "1", "2"]
        d.arquivo.write_bytes(inteiro[:-1])                             # inteira, só sem a quebra no fim: é um evento
        assert len(list(ler(tmp_path))) == 3
        d.arquivo.write_bytes(inteiro[:fim_da_segunda + 30] + b"\n")
        with pytest.raises(EventoInvalido, match="linha 3"):
            list(ler(tmp_path))
        d.arquivo.write_bytes(inteiro[:30])                             # um arquivo que só tem a metade da primeira linha
        assert list(ler(tmp_path)) == []


def test_todo_alvo_do_catalogo_aponta_para_um_banco_conhecido():
    for tipo, alvos in CATALOGO.items():
        for a in alvos:
            assert a.banco in ("biblioteca", "especial", "cerebro", "*"), tipo


def test_numeros_do_numpy_sao_convertidos_e_objetos_estranhos_sao_erro(tmp_path):
    import numpy as np
    import pytest as _pytest
    d = Diario(tmp_path)
    d.emitir("maquina.leitura", "teste", {"em": "x", "processador": np.float64(0.5), "paralelismo": np.int64(3)})
    ev = next(ler(tmp_path))
    assert ev.dados["processador"] == 0.5 and ev.dados["paralelismo"] == 3
    with _pytest.raises(NotImplementedError):
        d.emitir("maquina.leitura", "teste", {"em": "x", "objeto": object()})
