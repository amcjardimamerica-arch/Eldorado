"""31/12/2026: o que a última conferência independente achou no código integrado, cada defeito com a sua trava."""
import gzip
import json
import os
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import AGORA, ev
from test_edicao_nova_2512 import Linha
from test_fila_revisada_2512 import _aberto, _janela, entrega  # noqa: F401 — a entrega é uma fixture
from test_linha_cartorio import VALORES, livro
from test_manutencao_cartorio_2412 import _certidao, _publicado, _vivos
from test_manutencao_fluxos_2412 import _clonar_a_ponta, _git, _gravar_e_enviar, _origem, _programas, maquina_limpa  # noqa: F401
from test_pagina_do_livro_2512 import PAGINA
from test_selo_ao_encerrar_2512 import DEPOIS
from test_separacao_3112 import FIM, _passagem, _une

from eldorado.base.cartorio import auditoria, certificacao, identidade
from eldorado.base.cartorio import datas_da_inscricao as D
from eldorado.base.comandante import apresentar
from eldorado.base.nucleo import ia as nucleo_ia
from eldorado.base.nucleo.eventos import criar
from eldorado.motores.pilotos.extratores import extrair
from eldorado.motores.pilotos.interceptador import Interceptador, Livro

ITEM = "Prazo de inscrição"
MPT = "Cadastro de entidades para destinação de bens e recursos do Ministério Público do Trabalho"
SEM_NODE = pytest.mark.skipif(not shutil.which("node"), reason="sem o node nesta máquina")


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def _le(texto: str) -> str | None:
    r = certificacao.localizar(ITEM, [certificacao.Pagina(None, 1, texto)])
    return r and r["valor"]


# ---------------------------------------------------------------------------------------------------------- os prazos
def _da_pagina_alheia(linha, ia=None):
    passou = f"{date.today() - timedelta(days=30):%d/%m/%Y}"
    pagina = SimpleNamespace(texto=f"Processo seletivo de estagiários. Inscrições até {passou}.")
    it = Interceptador(linha.b, linha.diario(), None, ia=ia)
    it._ler = lambda u, **k: (u, SimpleNamespace(paginas=[pagina], alertas=[], dados={}), None)
    lv = Livro("P", MPT, "MPT", "https://mpt.mp.br/x", "https://mpt.mp.br/x", "sem", None, {}, set())
    assert ITEM in lv.faltam
    return pagina.texto, it._achado(lv, 1, ["https://mpt.mp.br/estagio"])


def test_o_cartorio_tambem_nao_le_o_prazo_na_pagina_de_outra_chamada(linha):
    """R70: o Interceptador deixava de ler, e o Cartório certificava a data no documento inteiro: o livro ia ao arquivo pelo prazo do estágio."""
    evs = [e for e in livro("P", "preparacao", itens=tuple(VALORES)) if e.dados.get("item") != ITEM]
    evs[0].dados["titulo"] = MPT
    linha.gravar(evs)
    texto, achado = _da_pagina_alheia(linha)
    doc = achado.documento
    linha.gravar([criar("documento.registrado", "t", {"url": doc["url"], "sha256": doc["sha256"], "tipo": "investigacao", "paginas": 1, "obtido_em": AGORA, "oficial": 0}),
                  ev("pagina.gravada", documento_sha256=doc["sha256"], numero=1, texto=texto)])
    linha.passagem(achado)
    assert not linha.b.execute("SELECT valor FROM certidao WHERE livro_id = 'P' AND item = ?", (ITEM,)).fetchall()
    assert linha.fase() != "arquivo"


def test_a_ia_nao_recebe_a_pergunta_do_prazo_sobre_a_pagina_de_outra_chamada(linha, monkeypatch):
    pedidos = []
    monkeypatch.setattr(nucleo_ia, "comprovar", lambda ia, itens, *a: (pedidos.append(itens), ({}, nucleo_ia.Uso("comprovar")))[1])
    linha.gravar(livro("P", "preparacao"))
    _da_pagina_alheia(linha, ia=object())
    assert pedidos and ITEM not in pedidos[0]


def test_a_data_de_antes_da_prorrogacao_em_duvida_nao_encerra():
    ano = date.today().year
    passou, novo = date.today() - timedelta(days=150), date.today() + timedelta(days=20)
    mes = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
    texto = f"Inscrições: até {passou:%d/%m/%Y}. Inscrições prorrogadas até {novo.day} de {mes[novo.month - 1]}."
    assert D.prorrogacao_em_duvida([(1, texto)], f"até {passou:%d/%m/%Y}") and _le(texto) is None and ITEM not in extrair([texto], [ITEM])
    certo = f"As inscrições seguem até 20/01/{ano + 1}. Edital {ano - 1}: inscrições prorrogadas até 30/09/{ano - 1}."
    assert (_le(certo) or "").endswith(f"20/01/{ano + 1}")
    antiga = f"PRORROGADO 24/03/{ano - 1} 05/05/{ano - 1}. Inscrições até 16/03/{ano}. Inscrições prorrogadas até 05/05/{ano - 1}."
    assert not D.prorrogacao_em_duvida([(1, antiga)], f"até 16/03/{ano}")                          # a da edição passada não apaga o prazo de agora


def test_a_data_da_analise_nao_contradiz_o_encerramento_da_inscricao():
    h = date.today()
    d = [f"{h + timedelta(days=n):%d/%m/%Y}" for n in (-13, -12, 42)]
    texto = f"Encerramento das inscrições {d[0]} Análise de elegibilidade e mérito {d[1]} a {d[2]}"
    assert (_le(texto) or "").endswith(d[0])


def test_o_edital_municipal_de_fora_e_reconhecido_por_quem_o_publica(linha):
    """R52: o chamamento do CMDCA de Salgueiro/PE ia ao Farol como de lugar «indeterminado»; a certidão escolhida dizia só «Município»."""
    casos = {"SALGUEIRO": "O CONSELHO MUNICIPAL DOS DIREITOS DA CRIANÇA E DO ADOLESCENTE DE SALGUEIRO/PE", "CURITIBA": "O Município de Curitiba/PR torna público",
             "PETROLINA": "Representantes do município de Petrolina - PE visitaram a sede"}
    for i, trecho in casos.items():
        evs = livro(i, "arquivo", itens=tuple(VALORES))
        evs[0].dados |= {"titulo": f"Edital de chamamento público nº 01/2026 {i[:3]}", "orgao": None, "uf": None, "link_oficial": None}
        evs = [e for e in evs if e.dados.get("item") not in ("Território", "Esfera")]
        linha.gravar([*evs, _certidao(i, "Esfera", "Municipal"), ev("certidao.gravada", livro_id=i, item="Território", valor="de fora", trecho=trecho, pagina=1,
                                                                    fase="certificacao", situacao="comprovado", em=AGORA),
                      ev("certidao.gravada", livro_id=i, item="Território", valor="Município", trecho="Diário do Município Nº 3.685", pagina=1,
                         fase="certificacao", situacao="comprovado", em=DEPOIS)])
    linha.passagem()
    fora = {i for (i,) in linha.b.execute("SELECT id FROM livro WHERE situacao = 'excluido'")}
    assert fora == {"SALGUEIRO"}
    assert auditoria._municipio_que_publica("Municipal", [{"trecho": "O CONSELHO MUNICIPAL DOS DIREITOS DA CRIANÇA E DO ADOLESCENTE DE GOIÂNIA/GO"}]) is None
    assert auditoria._municipio_que_publica("privada", [{"trecho": "O Município de Salgueiro/PE recebeu a visita"}]) is None


# ---------------------------------------------------------------------------------------------------------- a fila do Claude
@pytest.mark.parametrize("ordem", [("FICA", "SAI"), ("SAI", "FICA")])
@pytest.mark.parametrize("decisao, fim", [("descartar", "excluido"), ("encerrada", "aguardando"), ("arquivar", "aguardando")])
def test_a_resposta_sobre_o_livro_que_ficou_vale_mais_que_a_do_reunido(linha, entrega, ordem, decisao, fim):  # noqa: F811
    for i in ("FICA", "SAI"):
        _aberto(linha, i, f"Prêmio Alfa de Vôlei {i}", fase="analise externa")
    linha.gravar([ev("livro.unido", livro_unido="SAI", livro_que_fica="FICA", motivo="a mesma chamada", em=DEPOIS),
                  ev("livro.situacao", id="SAI", situacao="unido", atualizado_em=DEPOIS)])
    respostas = {"FICA": {"decisao": decisao, "motivo": "lido no edital"}, "SAI": {"decisao": "valido"}}
    entrega({k: respostas[k] for k in ordem})
    for _ in range(2):
        assert linha.b.execute("SELECT situacao FROM livro WHERE id = 'FICA'").fetchone()[0] == fim
        _janela(linha)
    assert "valido" not in {d for (d,) in linha.b.execute("SELECT decisao FROM veredito")}


def test_a_proposta_de_descarte_aparece_mesmo_quando_a_ia_redige():
    r = {"em": AGORA, "fecham_em_7_dias": [], "descartes_propostos": [{"titulo": "Fundo Gama", "por_que": "só para empresas"}]}
    r |= {"novidades": _Vazio(), "sistema": _Vazio(), "falta": _Vazio()}                          # o resto do relatório pede os números da passagem
    t = apresentar.texto(r, {"resumo": "", "prioridades": [{"o_que": "outra coisa", "por_que": "x"}]}, "a IA")
    assert "a decisão é sua" in t and "Fundo Gama — só para empresas" in t


class _Vazio(dict):
    def __missing__(self, _):
        return 0


# ---------------------------------------------------------------------------------------------------------- as uniões
def test_o_separado_nao_e_reunido_na_mesma_passagem(gravador, bancos, tmp_path):
    """R28: o banco ainda mostra os dois juntos; o livro voltava à vida e era unido de novo, e a certidão alheia ficava com um terceiro."""
    b, u, titulo = bancos["biblioteca"], "https://secult.es.gov.br/edital-02-2026.pdf", "Edital 02/2026 SECULT-ES: produção de longa-metragem"
    evs = _publicado("DOIS", titulo, u, FIM, "ES") + _publicado("DOIS-B", titulo, u, FIM, "ES")
    evs += _publicado("CINCO", "Edital 05/2026 SECULT-ES: comercialização de longa-metragem", "https://secult.es.gov.br/edital-05-2026.pdf", FIM, "ES")
    evs += [_certidao("DOIS-B", i, v) for i, v in (("Objeto", "produzir longa-metragem"), ("Valor", "R$ 300 mil"), ("Esfera", "estadual"), ("Área de atuação", "cultura"))]
    evs += [_certidao("CINCO", "Objeto", "comercializar longa-metragem")] + _une("DOIS", "CINCO", ("Objeto", "comercializar longa-metragem", "verificacao externa"))
    assert gravador.aplicar(evs).ok
    vivos = []
    for n in (1, 2, 3):
        (saida,), novos = _passagem(gravador, tmp_path, n, identidade.no_unir_repetidos)
        unidos = {e.dados["livro_unido"] for e in novos if e.tipo == "livro.unido"}
        vivos.append(_vivos(b))
        assert not unidos & vivos[-1] and saida["separados"] == (n == 1)
    assert vivos[1] == vivos[2] and "CINCO" in vivos[2] and len(vivos[2]) == 2
    donos = {lid for (lid,) in b.execute("SELECT livro_id FROM certidao WHERE valor = 'comercializar longa-metragem' AND situacao = 'comprovado'")}
    assert donos == {"CINCO"}


# ---------------------------------------------------------------------------------------------------------- a gravação no repositório
@pytest.mark.skipif(not shutil.which("git"), reason="sem o git nesta máquina")
def test_o_disco_cheio_nao_deixa_a_gravacao_de_uma_pasta_apagar_o_repositorio(tmp_path, maquina_limpa):  # noqa: F811
    """R33: sem o índice do repositório, o commit levava só a pasta gravada e apagava todo o resto, dizendo «gravado»."""
    origem, outro = _origem(tmp_path)
    _gravar_e_enviar(outro, "a base", {f"eventos/arquivo_de_eventos_{n}.jsonl": f"{n}\n" for n in range(900)})
    _git(origem, "config", "uploadpack.allowFilter", "true")
    maquina = _clonar_a_ponta(origem, tmp_path / "maquina")
    (maquina / "verificacao").mkdir(exist_ok=True)
    (maquina / "verificacao/edição.json").write_text("{}")
    antes = set(_git(origem, "ls-tree", "-r", "--name-only", "main").split())
    roteiro = Path("scripts/gravar_pasta.sh").resolve()

    def gravar(falso: dict) -> subprocess.CompletedProcess:
        env = {**os.environ, "GITHUB_REF_NAME": "main", "ESPERA": "0", "PATH": _programas(tmp_path / f"falsos{len(falso)}", **{"sleep": "exit 0", **falso})}
        return subprocess.run(["bash", str(roteiro), "leitura", "verificacao"], cwd=maquina, capture_output=True, text=True, timeout=90, env=env)
    real = shutil.which("git")
    r = gravar({"git": f"[ \"$1\" != read-tree ] || {{ trap '' XFSZ; ulimit -f 8; }}\nexec {real} \"$@\""})
    assert r.returncode == 1 and "gravado:" not in r.stdout and set(_git(origem, "ls-tree", "-r", "--name-only", "main").split()) == antes, r.stdout + r.stderr
    r = gravar({})
    assert r.returncode == 0 and set(_git(origem, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "main").split()) == antes | {"verificacao/edição.json"}, r.stdout + r.stderr


@pytest.mark.skipif(not all(map(shutil.which, ("git", "jq", "awk"))), reason="sem o git, o jq ou o awk nesta máquina")
def test_o_segundo_ciente_do_dia_nao_sai_com_a_telemetria_compactada(tmp_path, maquina_limpa):  # noqa: F811
    """R33, R56: o ciclo compactava a cópia dele, com um clique só, e tirava do repositório o arquivo que tinha os dois."""
    ontem = datetime.now(timezone.utc) - timedelta(days=1)
    ciente = f"operacao/{ontem:%Y/%m/%d}/titular-ciente.jsonl"
    clique = lambda n: json.dumps({"id": f"{n:020d}-000000-aaaaaaaa", "tipo": "medicao.registrada", "modulo": "titular", "em": ontem.isoformat(), "dados": {}}) + "\n"   # noqa: E731
    origem, outro = _origem(tmp_path)
    _gravar_e_enviar(outro, "clique 1", {ciente: clique(1), "scripts/gravar.sh": Path("scripts/gravar.sh").read_text()})
    ciclo = _clonar_a_ponta(origem, tmp_path / "ciclo")
    (ciclo / ".inicio_ciclo").touch()
    _gravar_e_enviar(outro, "clique 2", {ciente: clique(1) + clique(2)})

    def compactar_e_gravar(linhas: str) -> set[str]:
        (ciclo / f"{ciente}.gz").write_bytes(gzip.compress(linhas.encode()))
        (ciclo / ciente).unlink(missing_ok=True)
        os.utime(ciclo / f"{ciente}.gz", (datetime.now().timestamp() + 2,) * 2)
        r = subprocess.run(["bash", "scripts/gravar.sh"], cwd=ciclo, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stdout + r.stderr
        return set(_git(origem, "ls-tree", "-r", "--name-only", "main").split())
    assert ciente in compactar_e_gravar(clique(1))
    assert _git(origem, "show", f"main:{ciente}").splitlines() == (clique(1) + clique(2)).splitlines()
    assert ciente not in compactar_e_gravar(clique(1) + clique(2))                                 # com todas as linhas no .gz, ele sai, como antes


# ---------------------------------------------------------------------------------------------------------- as telas
def _node(js: str):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


@SEM_NODE
def test_a_capa_mostra_a_mesma_quantia_da_ficha():
    """R40: R$ 1.500 saía «R$ 2 mil» na capa, com R$ 1.500,00 na ficha ao lado."""
    fonte = PAGINA.read_text(encoding="utf-8")
    inicio = fonte.index("const reais = ")
    reais = fonte[inicio:fonte.index("};", inicio) + 2]
    valores = {1500: "R$ 1.500", 2428.8: "R$ 2.428,80", 10500: "R$ 10.500", 5000: "R$ 5 mil", 334799: "R$ 335 mil", 4170000: "R$ 4,2 milhões", 500.5: "R$ 500,50"}
    assert _node(f"{reais} console.log(JSON.stringify({list(valores)}.map(reais)))") == list(valores.values())


@SEM_NODE
def test_o_teto_do_projeto_em_milhao_nao_fica_mil_vezes_menor():
    valores = {"Até R$ 1,5 milhão por projeto": 1500000, "R$ 2 milhões por projeto": 2000000, "R$ 200 mil por projeto": 200000, "R$ 90.000,00 por projeto": 90000}
    js = ('const M=require("./eldorado/base/painel/pagina/farol-motor.js");console.log(JSON.stringify('
          f'{json.dumps(list(valores), ensure_ascii=False)}.map(v=>M.teto({{id:"x",valor:v}},{{}},{{}},{{}}).valor)))')
    assert _node(js) == list(valores.values())


def test_a_data_do_sem_fim_nao_e_o_prazo():
    """R70: o Mapa da Cultura grava «2111-01-01» no que não tem fim; o livro entrava no Farol com esse prazo. O credenciamento de dez anos tem data."""
    hoje = date.today()
    ler = lambda texto: auditoria.ler_prazo(texto, False, None, hoje)  # noqa: E731
    assert ler("contínua (registrationTo 2111-01-01 na API)")[::2] == ler("até 01/01/2111")[::2] == ("aberta", None)
    assert ler(f"até 15/01/{hoje.year + 9}")[::2] == ("aberta", date(hoje.year + 9, 1, 15))
