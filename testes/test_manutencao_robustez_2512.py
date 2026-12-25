"""25/12/2026 (a manutenção preditiva): os defeitos pequenos que a revisão achou pelo caminho, cada um com a sua trava."""
import gzip
import os
import shutil
import sqlite3
import subprocess
import time
import tomllib
from datetime import date, timedelta
from pathlib import Path

import pytest
from test_gravacao_uniao_0312 import _acrescentar, _clone, _git

from eldorado.base.cerebro.retencao import reter

RAIZ = Path(__file__).resolve().parents[1]
GIT = shutil.which("git")


# ------------------------------------------------------------------------------- a gravação e o histórico
@pytest.fixture
def ciclo(tmp_path):
    """O repositório, com a main que se deixaria apagar, e o ciclo com um evento novo por gravar."""
    origem = tmp_path / "origem.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origem)], check=True)
    _git(origem, "config", "receive.denyDeleteCurrent", "ignore")
    semente = _clone(origem, tmp_path / "semente")
    _acrescentar(semente, '{"id":"01","tipo":"modulo.registrado"}')
    _git(semente, "add", "eventos")
    _git(semente, "commit", "-q", "-m", "semente")
    _git(semente, "push", "-q", "origin", "HEAD:main")
    maquina = _clone(origem, tmp_path / "ciclo")
    _acrescentar(maquina, '{"id":"02","tipo":"achado.entregue"}')
    return origem, maquina


def _gravar_com(maquina: Path, falha: str) -> subprocess.CompletedProcess:
    """A gravação numa máquina em que um comando do Git não consegue escrever (o disco cheio)."""
    falso = maquina.parent / "bin"
    falso.mkdir(exist_ok=True)
    (falso / "git").write_text(f'#!/usr/bin/env bash\ncase "$1 ${{2:-}}" in {falha}) exit 128;; esac\nexec {GIT} "$@"\n', encoding="utf-8")
    (falso / "sleep").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    for f in falso.iterdir():
        f.chmod(0o755)
    amb = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GITHUB_REPOSITORY")} | {"PATH": f"{falso}:{os.environ['PATH']}"}
    return subprocess.run(["bash", "scripts/gravar.sh"], cwd=maquina, env=amb, capture_output=True, text=True, timeout=60)


@pytest.mark.skipif(GIT is None or shutil.which("awk") is None, reason="sem git ou awk")
@pytest.mark.parametrize("falha, dito", [('"write-tree "*', "a árvore"), ('"commit-tree "*', "o commit")])
def test_sem_o_commit_a_gravacao_nao_pede_para_apagar_a_main(ciclo, falha, dito):
    """Sem o commit, o envio era «:refs/heads/main», que o Git entende como «apague a main»."""
    origem, maquina = ciclo
    antes = _git(origem, "rev-parse", "main")
    r = _gravar_com(maquina, falha)
    assert _git(origem, "rev-parse", "main") == antes
    assert r.returncode == 1 and f"::error::gravação: não montou {dito}" in r.stdout, r.stdout + r.stderr


@pytest.mark.skipif(GIT is None or shutil.which("awk") is None, reason="sem git ou awk")
def test_o_arquivo_que_nao_entrou_na_gravacao_e_dito(ciclo):
    """R33: com o disco cheio, a gravação respondia «nada a gravar», em verde. A próxima grava o que esta não conseguiu."""
    origem, maquina = ciclo
    r = _gravar_com(maquina, '"hash-object -w"')
    assert r.returncode == 1 and "1 arquivo(s) não entraram na gravação" in r.stdout and "nada a gravar" not in r.stdout, r.stdout + r.stderr
    r = _gravar_com(maquina, '"nenhum comando"')
    assert r.returncode == 0 and "gravado: 1 arquivo(s)" in r.stdout and '"id":"02"' in _git(origem, "show", "main:eventos/2026/12/03/espiao.jsonl")


def test_o_historico_compactado_so_existe_inteiro(tmp_path, monkeypatch):
    """A morte no meio da escrita deixava o .gz pela metade ao lado do original: a leitura prefere o .gz, e ele não abria."""
    ontem = tmp_path / "operacao" / f"{date.today() - timedelta(days=1):%Y/%m/%d}"
    ontem.mkdir(parents=True)
    linhas = "".join(f'{{"id":"{n:04d}","tipo":"passo.concluido"}}\n' for n in range(200)).encode()
    (ontem / "exec-1.jsonl").write_bytes(linhas)
    os.utime(ontem / "exec-1.jsonl", (time.time() - 5 * 3600,) * 2)
    sqlite3.connect(tmp_path / "cerebro.db").close()

    escrever = Path.write_bytes

    def morrer_no_meio(self, dados):
        escrever(self, dados[:len(dados) // 2])
        raise KeyboardInterrupt
    monkeypatch.setattr(Path, "write_bytes", morrer_no_meio)
    with pytest.raises(KeyboardInterrupt):
        reter(tmp_path / "cerebro.db", tmp_path / "eventos")
    monkeypatch.undo()
    assert [a.name for a in (tmp_path / "operacao").rglob("*") if a.is_file()] == ["exec-1.jsonl"]     # nada pela metade na pasta que vai ao repositório
    assert reter(tmp_path / "cerebro.db", tmp_path / "eventos")["arquivos_compactados"] == 1
    assert [a.name for a in ontem.iterdir()] == ["exec-1.jsonl.gz"] and gzip.decompress((ontem / "exec-1.jsonl.gz").read_bytes()) == linhas
    assert not [a for a in tmp_path.iterdir() if "parcial" in a.name]


# ------------------------------------------------------------------------------- o mapa do sistema
def test_o_mapa_ve_o_teste_que_importa_o_modulo_pelo_pacote():
    """R19: 27 arquivos com teste apareciam no mapa como «sem teste», porque o teste os importa com «from pacote import módulo»."""
    from eldorado.base.cerebro.inventario import _importados, analisar
    fonte = ("from eldorado.base.missao import itens as I\n    from eldorado.base.cartorio import edicao, resgate  # os dois\n"
             "from eldorado.motores.leitura import (\n    audio,\n    pagina as P,\n)\nfrom outro import coisa\n")
    assert _importados(fonte) == {"eldorado.base.missao.itens", "eldorado.base.cartorio.edicao", "eldorado.base.cartorio.resgate",
                                  "eldorado.motores.leitura.audio", "eldorado.motores.leitura.pagina"}
    info = analisar(RAIZ)
    for modulo in ("edicao", "resgate", "prazo_da_fonte"):
        assert info[f"eldorado/base/cartorio/{modulo}.py"]["testes"], modulo


# ------------------------------------------------------------------------------- os motores
CONFIGS = sorted((RAIZ / "eldorado/motores/canal/config").glob("*.toml"))


def test_nenhum_motor_repete_o_nome_de_uma_fonte():
    """R49: a leitura do dia é guardada pelo nome da fonte: a segunda com o mesmo nome contava como já lida e nunca era aberta."""
    for arq in CONFIGS:
        nomes = [f["nome"] for f in tomllib.loads(arq.read_text(encoding="utf-8")).get("fonte", [])]
        assert sorted(set(nomes)) == sorted(nomes), (arq.name, [n for n in set(nomes) if nomes.count(n) > 1])


@pytest.mark.parametrize("status, volta", [(200, 200), (404, 404), (403, 403)])
def test_o_navegador_leve_diz_a_situacao_da_pagina_de_erro(tmp_path, status, volta):
    """O Lightpanda mostra a página de erro do site e sai com 22: ela voltava como 200, e a escada aprendia o degrau com ela."""
    from eldorado.motores.acesso.navegador import DegrauLightpanda
    leve = tmp_path / "lightpanda"
    leve.write_text(f"""#!/bin/sh
printf '%s' '<html><body><h1>Página</h1><p>{"texto " * 60}</p></body></html>'
case " $* " in *" --fail-on-http-error "*) ;; *) exit 0;; esac
[ {status} = 200 ] && exit 0
echo '$level=error $msg="page http error" url=https://exemplo.org/status=999 status={status}' >&2
exit 22
""", encoding="utf-8")
    leve.chmod(0o755)
    r = DegrauLightpanda(binario=str(leve)).buscar("https://exemplo.org/", 10)
    assert r.status == volta and b"<h1>P" in r.conteudo


@pytest.mark.parametrize("robots", ["User-agent: *\nSitemap: /cultura/mapa.xml", "sitemap:/cultura/mapa.xml\nSitemap: https://www.x.gov.br/cultura/mapa.xml"])
def test_o_mapa_declarado_sem_o_site_no_endereco_e_lido(robots):
    """O robots.txt do gov.br diz «Sitemap: /sitemap.xml»: o pedido saía sem o site, e o mapa nunca era lido, na segunda etapa e na volta ao original."""
    from types import SimpleNamespace

    from eldorado.motores.descoberta import mapa_original, subpaginas
    mapa = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.x.gov.br/edital-9</loc><lastmod>2026-12-20</lastmod></url></urlset>'
    site = {"https://www.x.gov.br/robots.txt": robots, "https://www.x.gov.br/cultura/mapa.xml": mapa}

    def buscar(url):
        if url not in site:
            raise ValueError(f"status 404: {url}")
        return SimpleNamespace(conteudo=site[url].encode())
    assert subpaginas.mapa_do_dominio(lambda u: site.get(u, "").encode() or None, "www.x.gov.br") == (
        "https://www.x.gov.br/cultura/mapa.xml", [("https://www.x.gov.br/edital-9", "2026-12-20")])
    assert mapa_original.mapas(buscar, "https://www.x.gov.br")[:2] == ["https://www.x.gov.br/cultura/mapa.xml", "https://www.x.gov.br/sitemap.xml"]
    pistas, completa = mapa_original.urls_recentes(buscar, "https://www.x.gov.br")
    assert [p.link for p in pistas] == ["https://www.x.gov.br/edital-9"] and completa


def test_o_edital_aberto_ha_meses_nao_e_velho_enquanto_a_inscricao_esta_aberta(tmp_path):
    """A plataforma dá como data a da abertura: o edital de fluxo longo saía como «publicado há mais de 120 dias» com a inscrição aberta."""
    from eldorado.motores.canal.motor import MotorCanal
    from eldorado.motores.descoberta.pistas import Pista
    m = MotorCanal(RAIZ / "eldorado/motores/canal/config/site-agente-cultural.toml", dados=tmp_path / "m", ponte=tmp_path / "p")
    aberto_ha = (date.today() - timedelta(days=200)).isoformat()

    def motivo(fim):
        return m._motivo_entrada(Pista(titulo="Edital de Chamamento Público nº 1/2026", link="https://agentecultural.com.br/oportunidade/9/", origem="api",
                                       data=aberto_ha, extra={"fim": fim} if fim else {}))
    assert motivo((date.today() + timedelta(days=30)).isoformat()) is None
    assert motivo((date.today() - timedelta(days=30)).isoformat()) == motivo(None) == "publicada há mais de 120 dias"


def test_a_empresa_que_publica_na_plataforma_nao_e_o_orgao_do_edital():
    """R31: três chamamentos de cidades de Goiás ficaram com a empresa dona do Agente Cultural como órgão."""
    cfg = tomllib.loads((RAIZ / "eldorado/motores/canal/config/site-agente-cultural.toml").read_text(encoding="utf-8"))
    assert not any("orgao" in f.get("caminhos", {}) for f in cfg["fonte"])


# ------------------------------------------------------------------------------- a leitura do edital
@pytest.mark.parametrize("titulo, cidade", [
    ("Senador Canedo-GO: Edital Chamamento Público Nº 005/2026 Premiação de Pontos e Pontões de Cultura", ("Senador Canedo", "GO")),
    ("São João d'Aliança-GO - Edital de Chamamento Público 002/2026", ("São João d'Aliança", "GO")),
    ("Chamamento Público nº 8/2026 (Silvânia-GO)", ("Silvânia", "GO")), ("Chamamento Público de Anápolis – GO", ("Anápolis", "GO")),
    ("Chamamento Público do SEBRAE-GO", None), ("Chamamento Público 12-SP", None)])
def test_a_cidade_com_o_estado_colado_e_reconhecida(titulo, cidade):
    """R31, R52: «Senador Canedo-GO» e «São João d'Aliança-GO» passavam por editais nacionais."""
    from eldorado.base.cartorio.auditoria import cidade_e_uf
    assert cidade_e_uf(titulo) == cidade


@pytest.mark.parametrize("texto, esfera", [
    ("Contato: chamamento.pnab@edu.rondonopolis.mt.gov.br", None), ("https://portal.meioambiente.go.gov.br, observando os prazos", None),
    ("pelo e-mail paa.goias@goias.gov.br", "estadual"), ("pelo e-mail editais@mma.gov.br", "federal"), ("no site www.gov.br, na página", "federal"),
    ("Fundação Cultural de Itajaí", "municipal"), ("Fundação Cultural Palmares", "privada"), ("Instituto Unibanco", "privada"),
    ("Ministério da Cultura, com a Secult de semas@pa.gov.br", "federal")])
def test_a_esfera_pelo_endereco_de_governo_nao_troca_o_estado_pela_uniao(texto, esfera):
    """R31: o e-mail da prefeitura de Rondonópolis e o site do governo de Goiás davam «federal», por terminarem em .gov.br."""
    from eldorado.base.cartorio.certificacao import esfera_pelo_orgao
    lida = esfera_pelo_orgao(texto)
    assert (lida[0] if lida else None) == esfera


@pytest.mark.parametrize("valor", ["Não especificado", "não especificada.", "Não mencionado", "não foi especificado", "Não especificado no documento", "N/A",
                                   "Nenhum resultado encontrado.", "Sem resultados", "Consulte o edital", "Ver cronograma", "Consultar Regulamento"])
def test_a_resposta_que_so_diz_que_falta_nao_completa_o_item(valor):
    """R10: 46 certidões automáticas de 31 livros davam por completo o item que o próprio texto diz que falta."""
    from eldorado.base.missao import itens
    for item in ("Território", "Requisitos", "Anexos"):
        assert not itens.resolvido({"item": item, "valor": valor, "situacao": "comprovado"}), (item, valor)


@pytest.mark.parametrize("valor", ["Sem valor fixo; definido a critério do EBANX", "Não reembolsável", "Não especificado por "
                                   "projeto; total de R$ 2 milhões", "Consulte o edital e envie os documentos até 10/01/2027", "Sem resultados parciais: lista final em 10/02/2027"])
def test_a_resposta_que_diz_mais_do_que_a_falta_continua_valendo(valor):
    from eldorado.base.missao import itens
    assert itens.resolvido({"item": "Requisitos", "valor": valor, "situacao": "comprovado"}), valor
