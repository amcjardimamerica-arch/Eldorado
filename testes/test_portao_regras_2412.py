"""O portão das regras da titular (24/12/2026): confere tudo ou diz o que ficou sem conferir.

Ele parava aos 8 minutos com menos de 40% das travas conferidas, sem falhar e sem avisar a Sala: assim em 45 dos 57 dias examinados,
de 25/10 a 23/12."""
import json
import textwrap
import time
from pathlib import Path

import pytest

from eldorado.base.nucleo import portao_regras as P
from eldorado.base.nucleo.eventos import Diario, ler
from eldorado.base.nucleo.gravador import Gravador


@pytest.fixture
def sistema(tmp_path):
    """Um repositório pequeno: as regras, as travas delas e o teste-mestre."""
    def montar(arquivos: dict[str, str], regras: dict[str, list[str]]) -> Path:
        raiz = tmp_path / "sistema"
        for nome, texto in arquivos.items():
            (raiz / "testes").mkdir(parents=True, exist_ok=True)
            (raiz / "testes" / nome).write_text(textwrap.dedent(texto), encoding="utf-8")
        (raiz / "config").mkdir(exist_ok=True)
        (raiz / P.REGISTRO).write_text(json.dumps({"regras": [{"id": i, "regra": f"a regra {i}", "travas": [f"testes/{t}" for t in ts]}
                                                              for i, ts in regras.items()]}), encoding="utf-8")
        return raiz
    return montar


def test_a_regra_quebrada_e_dita_pela_trava_dela(sistema):
    """Duas regras com a trava no mesmo arquivo: só a que falhou é dita quebrada, com o motivo. A trava que sumiu também quebra."""
    raiz = sistema({"test_a.py": """
        import pytest
        def test_da_r01(): assert 1 + 1 == 2
        @pytest.mark.parametrize("n", [1, 2])
        def test_da_r02(n): assert n == 1, "o arquivo voltou da fila"
        """, "test_regras_titular.py": "def test_o_registro(): pass"},
        {"R01": ["test_a.py::test_da_r01"], "R02": ["test_a.py::test_da_r02"], "R03": ["test_a.py::test_apagada"]})
    r = P.conferir(raiz, partes=2, limite_s=60)
    assert {q["trava"].split("::")[1]: q["regras"] for q in r["quebradas"]} == {"test_da_r02": ["R02"], "test_apagada": ["R03"]}
    assert "o arquivo voltou da fila" in next(q["motivo"] for q in r["quebradas"] if "r02" in q["trava"]) and not r["nao_conferidas"]
    gravidade, texto = P.aviso(r)
    assert gravidade == "alta" and "R02" in texto and "R03" in texto and "R01" not in texto


def test_o_tempo_que_acaba_nunca_passa_por_conferido(sistema):
    """O tempo acabou com uma trava rodando: o que já tinha resultado vale, e a regra sem resultado é dita (antes: «sucesso»)."""
    raiz = sistema({"test_a.py": "def test_rapida(): pass", "test_b.py": """
        import time
        def test_antes(): pass
        def test_lenta(): time.sleep(120)
        def test_depois(): pass
        """}, {"R01": ["test_a.py::test_rapida"], "R02": ["test_b.py::test_antes"], "R03": ["test_b.py::test_lenta"], "R04": ["test_b.py::test_depois"]})
    comeco = time.monotonic()
    r = P.conferir(raiz, partes=2, limite_s=12)
    assert time.monotonic() - comeco < 40                                   # o processo preso não segura o portão
    assert not r["quebradas"] and {x["regras"][0] for x in r["nao_conferidas"]} == {"R03", "R04"} and r["conferidas"] == 2
    gravidade, texto = P.aviso(r)
    assert gravidade == "media" and "não conferiu" in texto and "R03, R04" in texto and "tempo do portão" in texto


def test_a_trava_pulada_e_o_arquivo_que_nao_abre_nao_passam_por_conferidos(sistema):
    """O arquivo de teste que não abre (a biblioteca que faltou) derruba só as travas dele: as outras do lote são conferidas."""
    raiz = sistema({"test_a.py": """
        import pytest
        def test_pulada(): pytest.skip("falta a biblioteca")
        def test_certa(): pass
        def test_que_nao_e_trava(): assert False
        """, "test_b.py": "import biblioteca_que_nao_existe\ndef test_nao_abre(): pass\n"},
        {"R01": ["test_a.py::test_pulada"], "R02": ["test_b.py::test_nao_abre"], "R03": ["test_a.py::test_certa"]})
    r = P.conferir(raiz, partes=1, limite_s=60)
    assert [x["regras"] for x in r["nao_conferidas"]] == [["R01"]] and "falta a biblioteca" in r["nao_conferidas"][0]["motivo"]
    assert [q["regras"] for q in r["quebradas"]] == [["R02"]] and "biblioteca_que_nao_existe" in r["quebradas"][0]["motivo"]


def test_as_travas_dos_bancos_vivos_comecam_primeiro_e_o_arquivo_nunca_se_divide(sistema):
    raiz = sistema({"test_leve1.py": "def test_a(): pass\ndef test_b(): pass", "test_leve2.py": "def test_a(): pass",
                    "test_vivo.py": "BANCO = 'dados/biblioteca.db'\ndef test_a(): pass"}, {})
    travas = ["testes/test_leve1.py::test_a", "testes/test_leve1.py::test_b", "testes/test_leve2.py::test_a", "testes/test_vivo.py::test_a"]
    lotes = P.repartir(travas, 2, raiz)
    assert lotes[0] == ["testes/test_vivo.py::test_a"] and sorted(t for lote in lotes for t in lote) == travas
    assert travas[:2] in lotes


def test_o_alarme_do_portao_acende_uma_vez_e_se_apaga_sozinho(bancos, tmp_path):
    """O ciclo leva o resultado à Sala: a regra não conferida acende um alarme (um só, mesmo com o portão repetindo o resultado em
    cada ciclo e em cada bloco); quando tudo volta a ser conferido, ele se apaga."""
    dados, eventos, aplicados = tmp_path, tmp_path / "eventos", set()

    def ciclo(resultado) -> list[str]:
        P.guardar(resultado, dados)
        P.avisar_na_sala(dados, eventos)
        P.avisar_na_sala(dados, eventos)                                    # o segundo bloco da mesma execução não repete
        novos = [e for e in ler(eventos) if e.id not in aplicados]
        aplicados.update(e.id for e in novos)
        assert not Gravador(bancos, Diario(eventos, "gravador")).aplicar(novos).recusados
        return [r[0] for r in bancos["cerebro"].execute("SELECT mensagem FROM alarme WHERE fechado_em IS NULL AND modulo = 'portao'")]
    certo = {"travas": 3, "conferidas": 3, "quebradas": [], "nao_conferidas": []}
    falta = {**certo, "conferidas": 2, "nao_conferidas": [{"trava": "testes/test_x.py::test_y", "regras": ["R49"], "motivo": "o tempo acabou"}]}
    quebra = {**certo, "quebradas": [{"trava": "testes/test_x.py::test_z", "regras": ["R53"], "motivo": "a Sala parou"}]}
    assert ciclo(certo) == []
    aceso = ciclo(falta)
    assert len(aceso) == 1 and "R49" in aceso[0] and ciclo(falta) == aceso
    assert ["R53" in m for m in ciclo(quebra)] == [True]                     # o aviso antigo sai, o novo entra
    assert ciclo(certo) == []


def test_o_portao_que_cai_no_meio_aparece_na_sala(tmp_path):
    """O resultado provisório: o portão que começou e não terminou é dito, nunca vira silêncio. E o ciclo avisa ao começar."""
    P.em_andamento(tmp_path)
    gravidade, texto = P.aviso(json.loads((tmp_path / P.RESULTADO).read_text(encoding="utf-8")))
    assert gravidade == "media" and "começou e não terminou" in texto
    comandos = Path("eldorado/base/nucleo/comandos.py").read_text(encoding="utf-8")
    permanente = comandos[comandos.index("def permanente("):]
    assert "avisar_na_sala(dados, eventos)" in permanente[:permanente.index("def gravar_agora(")]   # antes da primeira passagem
    fluxo = Path(".github/workflows/eldorado.yml").read_text(encoding="utf-8")
    passo = fluxo[fluxo.index("O portão das regras da titular"):]
    assert P.LIMITE_S < 60 * int(passo.split("timeout-minutes: ")[1].split()[0])    # o portão termina (e diz) antes de o fluxo o cortar


def test_o_portao_tem_tempo_e_navegador_para_todas_as_travas():
    """02/01/2027: em 12 minutos ficavam até 706 travas sem conferir, e as de tela (R146 a R148) eram puladas por falta do navegador.
    O navegador fica em pasta própria: os motores não o enxergam, e a escada de acesso não muda."""
    assert P.LIMITE_S >= 1500
    fluxo = Path(".github/workflows/eldorado.yml").read_text(encoding="utf-8")
    passos = fluxo.split("      - name: ")
    navegador = [i for i, p in enumerate(passos) if "playwright install chromium" in p]
    portao = [i for i, p in enumerate(passos) if "run: eldorado travas" in p]
    assert len(navegador) == len(portao) == 1 and navegador[0] < portao[0]
    com_a_pasta = [i for i, p in enumerate(passos) if "PLAYWRIGHT_BROWSERS_PATH: /tmp/navegador-das-travas" in p]
    assert com_a_pasta == [navegador[0], portao[0]]                          # só estes dois passos
    assert "playwright install chromium" in Path(".github/workflows/qualidade.yml").read_text(encoding="utf-8")


def test_o_comando_do_fluxo_usa_o_limite_do_portao(tmp_path, monkeypatch):
    """02/01/2027: o comando «eldorado travas» trazia 12 minutos próprios, e o limite novo do portão não chegava à produção."""
    from typer.testing import CliRunner

    from eldorado.base.nucleo import comandos
    pedidos = []
    monkeypatch.setattr(comandos, "_cfg", lambda _: ({}, tmp_path, tmp_path))
    monkeypatch.setattr(P, "conferir", lambda **k: pedidos.append(k["limite_s"]) or
                        {"em": "", "duracao_s": 0, "regras": 0, "travas": 0, "conferidas": 0, "quebradas": [], "nao_conferidas": [], "lentas": []})
    for argumentos in (["travas"], ["travas", "--limite-min", "2"]):
        r = CliRunner().invoke(comandos.app, argumentos)
        assert r.exit_code == 0, r.output
    assert pedidos == [P.LIMITE_S, 120]
