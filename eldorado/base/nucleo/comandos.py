"""Os comandos da plataforma: os mesmos no GitHub, no computador da titular e (depois) no painel.

Códigos de saída: 0 deu certo · 1 falhou · 75 adiado (sistema pausado ou sem folga na máquina).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer

from ..cerebro.governador import Governador, medidor_psutil, tamanho
from ..fluxo import agenda as agenda_mod
from ..fluxo import definicao
from ..fluxo.executor import Executor
from ..fluxo.fila import Fila
from ..fluxo.nos import abrir_bancos
from .config import carregar as carregar_config
from .eventos import ler_para_aplicar as ler
from .gravador import Gravador

app = typer.Typer(help="Eldorado: comandos da plataforma.", no_args_is_help=True, add_completion=False)
ADIADO = 75


def _cfg(config: Path):
    c = carregar_config(config)
    raiz = config.parent.parent if config.parent.name == "config" else Path(".")
    return c, (raiz / c.caminhos.dados), (raiz / c.caminhos.eventos)


CONFIG = typer.Option(Path("config/eldorado.toml"), "--config", help="Arquivo de configuração")
AGENDA = typer.Option(Path("config/agenda.toml"), help="Agenda dos módulos")
AGORA = typer.Option(None, help="Data e hora ISO com fuso (padrão: agora)")
APRENDIZADO = typer.Option(None, help="APRENDIZADO-ELDORADO.json (o aprendizado dos motores)")


@app.command("memoria")
def memoria_buscar(consulta: str, config: Path = CONFIG, limite: int = 10):
    """Busca na memória do Aprendizado (o FTS5 do Arquivo do Cérebro), por relevância (25/10/2026)."""
    from ..aprendizado.memoria import buscar

    _c, dados, _e = _cfg(config)
    con = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True)
    linhas, ms = buscar(con, consulta, limite)
    typer.echo(f"{len(linhas)} registro(s) em {ms} ms")
    for x in linhas:
        typer.echo(f"  {x['em'][:16]} · {x['tabela']} {x['ref']} · {x['trecho']}")


@app.command()
def municipios(config: Path = CONFIG):
    """A cobertura dos 246 municípios goianos: a fonte ou a busca de cada um, se respondeu nos últimos 7 dias, e o motivo (02/01/2027)."""
    from ...motores.canal.cobertura_municipios import relacao, resumo

    _c, dados, _e = _cfg(config)
    con = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True) if (dados / "cerebro.db").exists() else None
    itens = relacao(cerebro=con)
    for x in itens:
        typer.echo(f"{x['municipio']} · {x['situacao']} · {x['fontes'][0]['url'] or x['fontes'][0]['nome'] if x['fontes'] else '-'} · "
                   f"{x.get('ultima') or 'sem leitura'}{' · ' + x['motivo'] if x['motivo'] else ''}")
    typer.echo(json.dumps(resumo(itens), ensure_ascii=False))


@app.command("ponte-br")
def ponte_br_teste(url: str = "https://cese.org.br/wp-json/wp/v2/edital"):
    """Testa a ponte da HostGator (o IP brasileiro) com uma página da lista (25/10/2026)."""
    from ...motores.acesso import ponte_br

    r = ponte_br.diagnostico(url)
    typer.echo(f"ponte BR: {r}")
    if r.get("configurada") and not r.get("ok"):
        typer.echo(f"::warning::a ponte BR não abriu {url}: {r.get('erro')}")


@app.command()
def iniciar(config: Path = CONFIG):
    """Cria (ou confere) os dois bancos: a Biblioteca (os livros e as empresas) e o Cérebro (o aprendizado)."""
    _, dados, eventos = _cfg(config)
    eventos.mkdir(parents=True, exist_ok=True)
    bancos = abrir_bancos(dados)
    for nome, con in ((n, c) for n, c in bancos.items() if n != "especial"):  # 'especial' é a própria Biblioteca
        v = con.execute("PRAGMA user_version").fetchone()[0]
        ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        typer.echo(f"{nome}: versão {v}, integridade {ok}")
        con.close()


@app.command()
def aplicar(config: Path = CONFIG):
    """Aplica aos bancos os eventos pendentes (idempotente)."""
    _, dados, eventos = _cfg(config)
    bancos = abrir_bancos(dados)
    try:
        # 11/11/2026 (reanálise da Sala): só os arquivos de eventos NOVOS ou que cresceram. A reaplicação lia o histórico
        # inteiro a cada vez (2,4 milhões de eventos: 10 min no Painel a cada publicação e mais 10 min no começo e no fim de
        # cada ciclo); a marca dados/aplicados.json guarda o tamanho de cada arquivo já aplicado por inteiro, junto dos bancos.
        from .eventos import MarcaAplicados
        marca = MarcaAplicados(dados, bancos)
        gravador = Gravador(bancos, remontagem=not marca.ja)              # sem a marca, os bancos estão sendo remontados pelos eventos
        r = gravador.aplicar(ler(eventos, pular=marca.ja, origem=marca.origem, lidos=marca.lidos))
        if not marca.ja and (n := gravador.concluir_remontagem(r)):
            typer.echo(f"remontagem: registros antigos que não cabem mais, encerrados (R62): {n}")
        marca.gravar(r.recusados)
    finally:
        for c in bancos.values():
            c.close()
    typer.echo(f"aplicados {r.aplicados} · repetidos {r.repetidos} · recusados {len(r.recusados)}"
               f" · arquivos já aplicados (pulados) {marca.pulados} de {marca.pulados + len(marca.lidos)}")
    for ev, tipo, motivo in r.recusados[:20]:
        typer.echo(f"  recusado {tipo} ({ev}): {motivo}")
    raise typer.Exit(1 if r.recusados else 0)


def _rodar(workflow: Path, config: Path, entrada: Optional[str], execucao: Optional[str], peso: str):
    _, dados, eventos = _cfg(config)
    if (dados / "PAUSADO").exists():
        typer.echo("sistema pausado: nada foi executado")
        raise typer.Exit(ADIADO)
    g = Governador(medidor_psutil(str(dados if dados.exists() else ".")))
    if not g.pode_iniciar(peso=peso):
        typer.echo(f"adiado: {g.motivo()}")
        raise typer.Exit(ADIADO)
    d = definicao.carregar(workflow)
    # 24/12/2026: sem o rastreador de memória do Python, que anotava cada alocação do processo inteiro (a passagem, os pilotos, a Sala e a
    # gravação) e fazia cada etapa gastar 2,7 vezes o processador; o número dele ninguém lia (a Sala mede a memória por etapa por fora)
    r = Executor(d, eventos, medir_memoria=False, cerebro=dados / "cerebro.db").executar(json.loads(entrada) if entrada else None, execucao)
    typer.echo(json.dumps({"execucao": r.execucao, "estado": r.estado, "erro": r.erro, "reagendar_em_s": r.reagendar_em_s}, ensure_ascii=False))
    if r.estado == "reagendada":
        typer.echo(f"retomar depois de {int(r.reagendar_em_s or 0)} s: eldorado retomar {workflow} {r.execucao}")
    raise typer.Exit(1 if r.estado == "falhou" else 0)


@app.command()
def executar(
    workflow: Path,
    entrada: Optional[str] = typer.Option(None, help="Itens de entrada, em JSON"),
    config: Path = CONFIG,
    peso: str = typer.Option("leve", help="leve ou pesado"),
):
    """Executa um workflow."""
    _rodar(workflow, config, entrada, None, peso)


@app.command()
def retomar(workflow: Path, execucao: str, config: Path = CONFIG):
    """Retoma uma execução interrompida ou reagendada, do passo em que parou."""
    _rodar(workflow, config, None, execucao, "leve")


@app.command()
def maquina(config: Path = CONFIG):
    """Mostra o uso da máquina, a folga até 85% e o tamanho de cada parte."""
    c, dados, eventos = _cfg(config)
    g = Governador(medidor_psutil(str(dados if dados.exists() else ".")), limite=c.limites.carga_maxima)
    leitura = g.ler()
    typer.echo(
        f"processador {leitura.processador:.0%} · memória {leitura.memoria:.0%} · disco {leitura.disco:.0%} · carga {leitura.carga:.0%} "
        f"(limite {g.limite:.0%}) · paralelismo permitido {g.paralelismo()}"
    )
    for parte, p in (("biblioteca", dados / "biblioteca.db"), ("cerebro", dados / "cerebro.db"), ("eventos", eventos)):
        typer.echo(f"  {parte}: {tamanho(p) / 1e6:.2f} MB")


@app.command()
def devidos(agora: Optional[str] = AGORA, arquivo: Path = AGENDA):
    """Lista os módulos devidos agora."""
    quando = datetime.fromisoformat(agora) if agora else datetime.now(timezone.utc)
    for d in agenda_mod.carregar(arquivo).devidos(quando):
        typer.echo(f"{d.modulo}: janela {d.janela_inicio} a {d.janela_fim} ({d.motivo})")


@app.command()
def fechar(config: Path = CONFIG):
    """Consolida os bancos (o arquivo auxiliar de escrita volta para o banco) antes de gravar no Git."""
    _, dados, _ = _cfg(config)
    for p in sorted(Path(dados).rglob("*.db")):
        con = sqlite3.connect(p)
        try:
            con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            con.execute("PRAGMA optimize")
            ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            con.close()
        if ok != "ok":
            typer.echo(f"{p}: integridade {ok}", err=True)
            raise typer.Exit(1)
        typer.echo(f"{p}: consolidado ({p.stat().st_size / 1e6:.1f} MB)")


@app.command()
def sondar(urls: list[str], anotar: bool = typer.Option(False, "--anotar", help="publica cada resultado como anotação do GitHub")):
    """ANÁLISE EXTERNA: acessa endereços pela escada (API e assinatura de navegador) e mostra o status e o começo da resposta."""
    from ...motores.acesso.api import DegrauAPI
    from ...motores.acesso.escada import Bloqueado, Escada
    from ...motores.acesso.leve import DegrauLeve

    escada = Escada([DegrauAPI(), DegrauLeve()], intervalo_padrao=0.5, tentativas=1, tempo_limite=25)
    for url in urls:
        try:
            r = escada.buscar(url)
            texto = r.conteudo[:400].decode("utf-8", errors="replace").replace("\n", " ")
            linha = f"{r.status} · {len(r.conteudo)} bytes · {r.tipo} · degrau {r.degrau[:1]} · {texto}"
        except Bloqueado as e:
            linha = f"FALHOU · {str(e)[:400]}"
        except Exception as e:  # noqa: BLE001 — a sondagem relata qualquer falha, sem parar as outras
            linha = f"ERRO · {type(e).__name__}: {str(e)[:300]}"
        typer.echo(f"{url}\n   {linha}")
        if anotar:
            typer.echo(f"::notice title={url[:120]}::{linha.replace(chr(37), ' por cento')[:900]}")


@app.command()
def pausar(config: Path = CONFIG):
    """Pausa o sistema: nada novo começa até despausar."""
    _, dados, _ = _cfg(config)
    dados.mkdir(parents=True, exist_ok=True)
    (dados / "PAUSADO").write_text(datetime.now(timezone.utc).isoformat())
    typer.echo("sistema pausado")


@app.command()
def despausar(config: Path = CONFIG):
    """Retira a pausa."""
    _, dados, _ = _cfg(config)
    (dados / "PAUSADO").unlink(missing_ok=True)
    typer.echo("sistema despausado")


@app.command()
def lote(config: Path = CONFIG, saida: Path = Path("verificacao/lotes")):
    """ETAPA 5: gera o lote da análise externa (os livros na etapa 5, para o Claude no Chrome)."""
    import json
    import sqlite3
    from datetime import date

    from ..cartorio.analise_externa import gerar_lote

    _, dados, _ = _cfg(config)
    con = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    from ..cartorio.analise_externa import config_analise_externa

    lt = gerar_lote(con, date.today(), config_analise_externa()["maximo_lote"])   # 29/10/2026: o limite da configuração
    con.close()
    saida.mkdir(parents=True, exist_ok=True)
    (saida / f"{lt['lote']}.json").write_text(json.dumps(lt, ensure_ascii=False, indent=1), encoding="utf-8")
    typer.echo(f"{saida / (lt['lote'] + '.json')}: {len(lt['livros'])} livro(s)")


@app.command()
def vereditos(arquivo: Path, config: Path = CONFIG):
    """ETAPA 5: importa o veredito do Claude no Chrome (o Cartório valida e armazena; o livro segue na linha)."""
    import sqlite3

    from ..cartorio.analise_externa import importar
    from .eventos import Diario

    c, dados, eventos = _cfg(config)
    diario = Diario(eventos, "analise-externa")
    con = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    r = importar(arquivo.read_bytes(), con, diario)
    con.close()
    for x in r:
        typer.echo(f"  {x}")
    typer.echo("aplique com: eldorado aplicar")


@app.command("resolver-fila")
def resolver_fila(config: Path = CONFIG, ensaio: bool = typer.Option(False, "--ensaio", help="só conta; não move nenhum livro")):
    """R65 (titular, 20/12/2026): a solução de cada livro da fila (preparação e análise externa) — ouro ou parcial ao Farol,
    encerrada e catálogo sem edital ao arquivo, sem estrela ao Claude no Chrome. Saída: as contagens em JSON."""
    import sqlite3

    from ..comandante.solucao import resolver_fila as resolver
    from .eventos import Diario

    _, dados, eventos = _cfg(config)
    con = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    try:
        res = resolver(con, Diario(eventos, "solucao-fila"), ensaio=ensaio)
    finally:
        con.close()
    typer.echo(json.dumps(res, ensure_ascii=False))
    if not ensaio:
        typer.echo("aplique com: eldorado aplicar")


@app.command()
def inventario(raiz: Path = Path(".")):
    """Gera o inventário do sistema: o catálogo da medição (config/arquivos.json) e o mapa legível (MAPA-DO-SISTEMA.md)."""
    import collections
    import json

    from ..cerebro.inventario import gerar, mapa

    cat = gerar(raiz)
    (raiz / "config/arquivos.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
    (raiz / "MAPA-DO-SISTEMA.md").write_text(mapa(cat), encoding="utf-8")
    typer.echo(f"{len(cat['arquivos'])} arquivos: {dict(collections.Counter(a['situacao'][:22] for a in cat['arquivos']))}")
    typer.echo(f"{len(cat['motores'])} motores: {dict(collections.Counter((m['tipo'], m['situacao']) for m in cat['motores']))}")


@app.command()
def missao(config: Path = CONFIG, quantas: int = 1, anotar: bool = typer.Option(False, "--anotar")):
    """PILOTOS: uma missão real do Espião (busca, descarte, leitura e filtro), sem gravar na Biblioteca."""
    import sqlite3
    import tempfile

    from ...motores.acesso.api import DegrauAPI
    from ...motores.acesso.escada import Escada
    from ...motores.acesso.leve import DegrauLeve
    from ..cerebro.pilotos import missoes

    _, dados, _ = _cfg(config)
    con = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True) if (dados / "biblioteca.db").exists() else sqlite3.connect(":memory:")
    escada = Escada([DegrauAPI(), DegrauLeve()], intervalo_padrao=1.0, tentativas=1, tempo_limite=25)
    with tempfile.TemporaryDirectory() as tmp:
        achados, rel = missoes(Path(tmp), con, escada, ociosidade=True, orcamento_s=600)
    for m in rel.get("missoes", [])[:quantas]:
        linha = f"família {m['familia']} · consulta «{m['consulta']}» · {m['resultados']} resultados · {m['achados']} achado(s) · descartes {m['motivos']}"
        typer.echo(linha)
        if anotar:
            typer.echo(f"::notice title=Missão do Espião::{linha[:900]}")
    for a in achados:
        typer.echo(f"  achado: {a.titulo[:90]} <{a.link_divulgacao}>")
        if anotar:
            typer.echo(f"::notice title=Achado do Espião::{a.titulo[:200]} <{a.link_divulgacao}>")


PASTA_GRAVAR = typer.Option(..., help="onde gravar (testes/paginas/<motor>)")


NAVEGADOR_GRAVAR = typer.Option(False, "--navegador", help="gravar a página como o navegador a vê (depois dos scripts)")


@app.command()
def gravar(urls: list[str], pasta: Path = PASTA_GRAVAR, navegador: bool = NAVEGADOR_GRAVAR):
    """Grava as respostas reais inteiras (para conhecer a fonte e para o teste nas páginas gravadas)."""
    import hashlib
    import json
    from datetime import datetime, timezone

    from ...motores.acesso.api import DegrauAPI
    from ...motores.acesso.escada import Escada
    from ...motores.acesso.leve import DegrauLeve
    from ...motores.canal.motor import hoje_local, preencher

    degraus = [DegrauAPI(), DegrauLeve()]
    if navegador:  # a página renderizada: o navegador que não denuncia robôs (degrau 4)
        from ...motores.acesso.navegador import DegrauNavegador

        degraus = [DegrauNavegador("patchright"), *degraus]
    escada = Escada(degraus, intervalo_padrao=1.0, tentativas=2, tempo_limite=60 if navegador else 40)
    pasta.mkdir(parents=True, exist_ok=True)
    idx_p = pasta / "indice.json"
    indice = json.loads(idx_p.read_text(encoding="utf-8")) if idx_p.exists() else {}
    for modelo in urls:
        url = preencher(modelo, hoje_local())
        nome = hashlib.sha1(url.encode()).hexdigest()[:12]
        try:
            r = escada.buscar(url)
            ext = "json" if "json" in (r.tipo or "") else "pdf" if "pdf" in (r.tipo or "") else "html"
            (pasta / f"{nome}.{ext}").write_bytes(r.conteudo)
            indice[url] = {
                "arquivo": f"{nome}.{ext}",
                "status": r.status,
                "tipo": r.tipo,
                "bytes": len(r.conteudo),
                "gravado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            typer.echo(f"gravado {nome}.{ext} · {len(r.conteudo)} bytes · {url}")
        except Exception as e:  # noqa: BLE001 — a recusa também é registrada (vira aprendizado do motor)
            indice[url] = {"erro": f"{type(e).__name__}: {str(e)[:300]}", "gravado_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            typer.echo(f"FALHOU {url}: {str(e)[:200]}")
    idx_p.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")


DIAS_OTIMIZAR = typer.Option(7, "--se-antigo-dias", help="só refaz se os exemplos tiverem mais que estes dias")


@app.command("otimizar-ia")
def otimizar_ia(se_antigo_dias: int = DIAS_OTIMIZAR):
    """A otimização das instruções dos pilotos (DSPy): os exemplos escolhidos das certidões validadas, pelo modelo local."""
    import sqlite3
    import time

    from ...motores.pilotos import otimizacao as O
    from ..nucleo.ia import IA

    marca = O.ARQUIVO.with_name("otimizacao_tentada.txt")  # a tentativa registrada: uma vez por semana, termine ou não
    for f in (O.ARQUIVO, marca):
        if f.exists() and time.time() - f.stat().st_mtime < se_antigo_dias * 86400:
            typer.echo("a otimização está em dia (feita ou tentada nesta semana)")
            return
    marca.parent.mkdir(parents=True, exist_ok=True)
    marca.write_text(time.strftime("%Y-%m-%d %H:%M"), encoding="utf-8")
    ia = IA()
    if not ia.disponivel():
        typer.echo(f"o modelo local não está disponível em {ia.url}: a otimização fica para a próxima")
        return
    import dspy

    exemplos = O.exemplos_validados(sqlite3.connect("dados/biblioteca.db"))
    escolhidos = O.compilar(exemplos, lm=dspy.LM("openai/local", api_base=f"{ia.url}/v1", api_key="local", temperature=0.1, max_tokens=400))
    typer.echo(f"{len(escolhidos)} exemplo(s) escolhido(s) de {len(exemplos)} certidões validadas")


PORTA_CONSULTA = typer.Option(8001, help="a porta da consulta")
DIAS_ANALISE = typer.Option(7, help="os últimos N dias")


@app.command()
def manutencao():
    """A manutenção dos bancos (sqlite-utils: analisar e otimizar)."""
    from ...banco.manutencao import otimizar

    typer.echo(f"otimizados: {otimizar()}")


@app.command("consolidar-bancos")
def consolidar_bancos():
    """Os bancos paralelos para dentro do Cérebro, uma vez (a regra: só o Cérebro tem banco paralelo, o de aprendizado)."""
    from ...banco.consolidar import consolidar

    typer.echo(consolidar())


@app.command("corrigir-certidoes")
def corrigir_certidoes(desde: str = typer.Option("2026-11-23", help="o primeiro dia dos eventos lidos (a guarda dos bancos, C-01)"),
                       banco: str = typer.Option("dados/biblioteca.db", help="a Biblioteca DA PRODUÇÃO (a numeração que vale)"),
                       eventos: str = typer.Option("eventos", help="a pasta do histórico de eventos")):
    """N-02 (25/11/2026; autorizado pela titular): a tradução única das certidões gravadas com o número do documento para a
    assinatura (correcoes/certidoes_sha256.json). Idempotente; conclui sozinha 24 h depois da última certidão com número.
    24/12/2026 (R62): o mesmo para as contestações gravadas só com o número da certidão (correcoes/contestacoes.json)."""
    from .correcoes import gerar, gerar_contestacoes

    if not Path(banco).exists():
        typer.echo(f"sem a Biblioteca ({banco}): nada a corrigir")
        raise typer.Exit(0)
    typer.echo(json.dumps({"certidoes": gerar(banco, eventos, desde), "contestacoes": gerar_contestacoes(banco, eventos, desde)}, ensure_ascii=False))


@app.command("versoes-a-tirar")
def versoes_a_tirar(pasta: str = typer.Option("verificacao/lotes", help="a pasta dos lotes")):
    """N-03 (25/11/2026): lê da entrada os caminhos das versões no repositório e escreve os que a máquina tirou (vencidas
    ou repetidas) — o gravar.sh os tira do repositório."""
    import sys
    from datetime import date as _date

    from ..cartorio.analise_externa import versoes_a_tirar_do_repositorio

    for c in versoes_a_tirar_do_repositorio(sys.stdin.read().split(), Path(pasta), _date.today()):
        typer.echo(c)


@app.command("copia-livros")
def copia_livros(forcar: bool = typer.Option(False, help="faz a cópia agora, mesmo antes dos 3 dias")):
    """A cópia de segurança dos livros: a cada 3 dias, só dos que mudaram desde a anterior (titular, 29/10/2026)."""
    from ...banco.copia_livros import copiar
    typer.echo(copiar(forcar=forcar))


@app.command("copia-drive")
def copia_drive():
    """A cópia dos bancos e dos eventos no Drive (aguarda a pasta: os segredos do Drive)."""
    from ...banco.drive import copiar

    typer.echo(copiar())


@app.command()
def travas(
    partes: int = typer.Option(0, help="quantas partes ao mesmo tempo (0: uma por núcleo da máquina, até 4)"),
    limite_min: float = typer.Option(0, help="para aqui e diz o que ficou sem conferir (0: o limite do portão, LIMITE_S)"),
    config: Path = CONFIG,
):
    """O portão das regras da titular: roda todas as travas do registro (config/regras_titular.json) e o teste-mestre.
    Falha se alguma regra estiver quebrada; a regra que não deu para conferir é dita, e as duas coisas vão à Sala."""
    from . import portao_regras

    _, dados, _ = _cfg(config)
    portao_regras.em_andamento(dados)
    r = portao_regras.conferir(partes=partes, limite_s=limite_min * 60 or portao_regras.LIMITE_S)
    portao_regras.guardar(r, dados)
    textos = {x["id"]: x["regra"][:90] for x in json.loads(portao_regras.REGISTRO.read_text(encoding="utf-8"))["regras"]}
    for q in r["quebradas"]:
        nomes = "; ".join(f"{i} — {textos[i]}" if i in textos else i for i in q["regras"])
        typer.echo(f"::error::regra da titular quebrada: {nomes} · {q['trava']}: {q['motivo']}")
    if r["nao_conferidas"]:   # a infraestrutura não para o sistema (R18), mas nunca passa por conferido
        typer.echo(f"::error::o portão conferiu {r['conferidas']} das {r['travas']} travas; ficaram sem conferir: "
                   + "; ".join(f"{x['trava'].split('::')[-1]} ({', '.join(x['regras'])}: {x['motivo'][:160]})" for x in r["nao_conferidas"][:8]))
    if r.get("instaveis"):
        typer.echo("::warning::travas que falharam com a máquina cheia e passaram sozinhas: " + "; ".join(t.split("::")[-1] for t in r["instaveis"]))
    typer.echo("::notice::as travas mais lentas: " + " | ".join(r["lentas"]))
    if r["quebradas"]:
        raise typer.Exit(1)
    if not r["nao_conferidas"]:
        typer.echo(f"as {r['regras']} regras da titular estão de pé ({r['travas']} travas em {r['duracao_s']:.0f} s)")


PORTA_API = typer.Option(8000, help="a porta da API")


PASTA_PAINEL = typer.Option(Path("_site"), help="onde gerar o site do painel")


@app.command()
def site(saida: Path = PASTA_PAINEL):
    """O site do painel: a página, com os dados gerados do sistema novo (nenhum dado do Eldorado0)."""
    from ..painel.dados import gerar

    typer.echo(gerar(saida))
    import json
    # 22/12/2026: cada oportunidade que a associação pode disputar, uma por linha, para conferir a comparação pelo registro
    for assoc in json.loads((saida / "dashboard-dados.json").read_text(encoding="utf-8")).get("enquadramento") or []:
        for x in assoc["editais"]:
            if x["classe"] in ("apta", "condicao"):
                typer.echo(f"  {x['classe']} · {x['id']} · {x['fim'] or 'sem data'} · {x['titulo'][:90]} · {' / '.join(x['motivos'])[:150]}"
                           f" · {' / '.join(x['condicoes'])[:120]}")


motor_app = typer.Typer(help="Criar motores pela orientação de design (eldorado/motores/skills/criar-motor/SKILL.md).")
app.add_typer(motor_app, name="motor")


@motor_app.command("ficha")
def motor_ficha(id: str):
    """O que o estudo definiu para o motor e o aprendizado do Eldorado0 (só para aprender)."""
    from ...motores.canal.fabrica import ficha

    typer.echo(ficha(id))


@motor_app.command("criar")
def motor_criar(id: str):
    """O esqueleto da configuração, com a identidade, os alvos, o aprendizado e a métrica preenchidos."""
    from ...motores.canal.fabrica import criar

    typer.echo(f"criado: {criar(id)} — decida as rotas pela sondagem e valide com: eldorado motor validar {id}")


@motor_app.command("validar")
def motor_validar(id: str):
    """O que a orientação exige: aceito pelo registro, conforme o estudo, duas rotas, os alvos do estudo e métrica."""
    from ...motores.canal.fabrica import validar

    r = validar(id)
    for nome, ok, det in r:
        typer.echo(f"  {'✓' if ok else '✗'} {nome}: {det}")
    raise typer.Exit(0 if all(ok for _, ok, _ in r) else 1)


SAIDA_EXPERIMENTO = typer.Option(None, help="onde gravar o resultado (JSON)")


@motor_app.command("experimentar")
def motor_experimentar(id: str, saida: Path = SAIDA_EXPERIMENTO):
    """Roda o motor inteiro com a internet de verdade e grava o que ele entregou (títulos, links) e o relatório."""
    import json
    import tempfile

    from ...motores.canal.motor import MotorCanal

    with tempfile.TemporaryDirectory() as tmp:
        m = MotorCanal(Path("eldorado/motores/canal/config") / f"{id}.toml", dados=Path(tmp) / "m", ponte=Path(tmp) / "p")
        achados = list(m.buscar(None))
        nomes = [d.nome for d in m.escada.degraus]
        r = {
            "motor": id,
            "achados": len(achados),
            "relatorio": m.relatorio,
            "degraus_que_serviram": {dom: nomes[i] if i < len(nomes) else i for dom, i in m.escada.aprendido.items()},
            "degraus_montados": nomes,
            "entregues": [{"titulo": a.titulo, "divulgacao": a.link_divulgacao, "documento": bool(a.documento)} for a in achados[:200]],
        }
    texto = json.dumps(r, ensure_ascii=False, indent=1)
    if saida:
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(texto, encoding="utf-8")
    typer.echo(texto[:6000])


@motor_app.command("sondar")
def motor_sondar(id: str, anotar: bool = typer.Option(False, "--anotar")):
    """Sonda todas as rotas do motor (fontes, alvos e documentos do programa); precisa de internet."""
    from ...motores.canal.fabrica import enderecos

    sondar(enderecos(id), anotar)


def _pedido_de_implantacao() -> str:
    """O pedido que está na main agora (vazio: não há, ou o repositório não respondeu)."""
    import subprocess

    try:
        subprocess.run(["bash", "scripts/gravar.sh", "buscar"], capture_output=True, timeout=130)   # 24/12/2026: só a ponta, sem a história
        r = subprocess.run(["git", "show", "origin/main:implantar/pedido.txt"], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def _pedido_mais_novo_que_o_codigo(pedido: str) -> bool:
    """O pedido foi escrito depois do código com que este ciclo partiu? 25/12/2026: é o que não estava lá. Pela hora (mais de 60 s depois do último
    commit), o pedido escrito logo depois da partida ficava sem resposta: a main da hora recebe um commit quase todo minuto."""
    import subprocess

    try:
        r = subprocess.run(["git", "show", "HEAD:implantar/pedido.txt"], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() != pedido
    except (OSError, subprocess.TimeoutExpired):
        return False


def _registrar_gravacao(ok: bool, resumo: str) -> None:
    """29/10/2026: o resultado da última gravação (a evidência da finalidade do gravar.sh e do ciclo, na Sala)."""
    import json as _json
    from datetime import datetime as _dt
    from datetime import timezone as _tz

    try:
        d = Path("dados")
        d.mkdir(exist_ok=True)
        (d / "ultima_gravacao.json").write_text(
            _json.dumps({"em": _dt.now(_tz.utc).isoformat(timespec="seconds"), "ok": ok, "resumo": resumo}, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def cabe_outra_passagem(agora_s: float, duracoes: list[float], resta_no_laco_s: float, limite_job_min: float = 345,
                        reserva_final_min: float = 25, inicio_job_s: float | None = None) -> bool:
    """11/11/2026 (reanálise da Sala): outra passagem cabe nesta execução? A previsão é a mais longa das 3 últimas passagens.
    Não cabe se ela passar do que resta no laço (o limite pedido) ou do que resta do TRABALHO inteiro no GitHub — contado
    desde ELDORADO_INICIO_JOB (a instalação e a reaplicação vêm antes do laço), menos a reserva do fim."""
    import os

    if not duracoes:
        return True
    previsao = max(duracoes[-3:])
    if previsao > resta_no_laco_s:
        return False
    if inicio_job_s is None:
        try:
            inicio_job_s = float(os.environ.get("ELDORADO_INICIO_JOB") or 0) or None
        except ValueError:
            inicio_job_s = None
    if inicio_job_s is None:
        return True
    return (agora_s - inicio_job_s) + previsao + reserva_final_min * 60 <= limite_job_min * 60


@app.command()
def permanente(
    workflow: Path = Path("workflows/passagem.toml"),
    config: Path = CONFIG,
    limite_min: float = typer.Option(320, help="duração desta execução; perto do limite, grava e passa a vez à continuação"),
    gravar_min: float = typer.Option(30, help="grava o trabalho no repositório a cada tantos minutos"),
    espera_max_min: float = typer.Option(15, help="sem fila, olha de novo no máximo a cada tantos minutos"),
    gravar: bool = typer.Option(True, help="gravar no repositório (desligue fora do GitHub)"),
    limite_job_min: float = typer.Option(345, help="o trabalho inteiro (desde ELDORADO_INICIO_JOB) nunca passa disto: o GitHub cancela aos 360"),
    reserva_final_min: float = typer.Option(25, help="o tempo guardado para o fim da execução (os pilotos, a manutenção e a gravação)"),
):
    """FUNCIONAMENTO PERMANENTE (titular, 22/10/2026): sem horário de trabalho e descanso. Uma passagem depois da outra
    enquanto houver fila; sem fila, espera só até a próxima ação prevista pelo Cérebro e volta."""
    import os
    import subprocess
    import time
    from datetime import datetime, timezone

    # 22/12/2026: a execução tem 5 blocos deste laço. Parado o 1º por uma implantação, os seguintes COMEÇAVAM de novo, cada um
    # com a sua passagem: a parada de 5 a 12 min virava 45, e no limite a passagem em andamento se perdia
    if os.environ.get("ELDORADO_PARAR") == "implantacao":
        typer.echo("  implantação: a execução já terminou o que fazia e gravou; este bloco não começa")
        return

    from ..cerebro.fila import fila_do_sistema

    _, dados, eventos = _cfg(config)
    inicio = ultimo = time.monotonic()
    ciclo = 0

    import threading

    trava_gravar = threading.Lock()
    marca = Path(".inicio_ciclo")  # a gravação copia o que o ciclo escreveu desde aqui
    if gravar and not marca.exists():
        marca.write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")
        os.utime(marca, (time.time() - 5, time.time() - 5))
    try:   # 24/12/2026: o que o portão das regras achou vai à Sala (a regra quebrada ou não conferida acende; resolvida, apaga)
        from .portao_regras import avisar_na_sala
        typer.echo(f"  portão das regras: {avisar_na_sala(dados, eventos)}")
    except Exception as e:  # noqa: BLE001 — o aviso nunca impede o sistema de trabalhar (R18)
        typer.echo(f"::warning::o aviso do portão das regras não foi à Sala: {type(e).__name__}: {str(e)[:200]}")

    ultima_gravacao = [0.0]

    def gravar_agora(esperar: bool = False) -> None:
        if gravar and trava_gravar.acquire(blocking=esperar):  # uma gravação de cada vez (a final espera a vez)
            ultima_gravacao[0] = time.monotonic()
            try:
                r = subprocess.run(["bash", "scripts/gravar.sh", "false"], capture_output=True, text=True, timeout=600)
                resumo = (r.stdout or r.stderr).strip()
                for ln in resumo.splitlines():          # 29/10/2026: o motivo de uma falha vira aviso visível na execução
                    if ln.startswith("::error::"):
                        typer.echo(ln)
                typer.echo(f"  gravação: {resumo[-200:] or 'ok'}")
                _registrar_gravacao(r.returncode == 0, resumo[-300:])
            except subprocess.TimeoutExpired:
                typer.echo("::error::gravação: passou de 10 minutos; a próxima tenta de novo")
                _registrar_gravacao(False, "passou de 10 minutos")
            finally:
                trava_gravar.release()

    # os dados a cada 15 minutos no máximo (titular, 24/10/2026): a gravação também em segundo plano, independente da duração
    # da passagem (os eventos são gravados linha a linha, com trava); cada gravação aciona o site
    parar = threading.Event()

    def ler_maquina_agora() -> None:
        """A leitura do servidor a cada 5 minutos, para o painel do servidor (não espera o fim da passagem)."""
        try:
            from ..cerebro.governador import Governador, medidor_psutil
            from ..nucleo.eventos import Diario as _Diario

            Governador(medidor_psutil("."), diario=_Diario(eventos, "maquina")).registrar(None, None)
        except Exception as e:  # noqa: BLE001 — a leitura da máquina nunca para o sistema
            typer.echo(f"  leitura da máquina: {type(e).__name__}: {str(e)[:120]}")

    def gravar_em_segundo_plano() -> None:
        ler_maquina_agora()
        passos = 0
        while not parar.wait(5 * 60):
            ler_maquina_agora()
            passos += 1
            if passos * 5 >= gravar_min:
                passos = 0
                if time.monotonic() - ultima_gravacao[0] > 180:   # 11/11/2026: a Sala acabou de gravar? esta rodada não repete
                    gravar_agora()

    threading.Thread(target=gravar_em_segundo_plano, daemon=True, name="gravacao").start()

    # R53 (titular, 10/11/2026): a SALA DE CONTROLE É A DA PRODUÇÃO. O próprio sistema em funcionamento mede a Sala nos
    # bancos que ele usa, num relógio próprio (a cada 5 min; o limite da titular é 15), independente da duração da passagem,
    # e grava em painel_vivo/; a gravação de 5 em 5 min envia e aciona o painel, que publica a medição como está.
    ciclo_atual = [0]

    def sala_viva() -> None:
        from ..painel.vivo import INTERVALO_MIN, MAPA_A_CADA, medir_e_gravar

        n = 0   # (o registro no Cérebro, sala.medida, continua no nó medir_sala da passagem: aqui não se repete o texto grande)
        while not parar.is_set():
            t0 = time.monotonic()
            try:
                r = medir_e_gravar(Path("."), ciclo=ciclo_atual[0], com_mapa=(n % MAPA_A_CADA == 0))
                typer.echo(f"  sala da produção: índice {r['indice_saude']} · {r['mudancas']} · medida em {r['duracao_s']} s")
                # 11/11/2026 (reanálise): a medição é enviada NA HORA (a gravação aciona o painel). Antes esperava a gravação
                # de segundo plano, até 5 min depois: a Sala chegava ao site com 15 a 25 min, acima do limite da titular
                gravar_agora()
            except Exception as e:  # noqa: BLE001 — a medição da Sala nunca para o sistema; tenta de novo no próximo relógio
                typer.echo(f"::warning::sala da produção: {type(e).__name__}: {str(e)[:200]}")
            n += 1
            parar.wait(max(60.0, INTERVALO_MIN * 60 - (time.monotonic() - t0)))

    if gravar:
        threading.Thread(target=sala_viva, daemon=True, name="sala").start()

    # o pedido de implantação (a regra R09): o fluxo Implantar grava implantar/pedido.txt no repositório; o sistema o confere a
    # cada 2 minutos e, ao vê-lo, TERMINA a passagem em andamento, grava e para (o ciclo se religa com o código novo). Assim
    # a mudança entra sem cortar a passagem no meio (25/10/2026: os pilotos nunca voavam, a passagem era cortada antes deles)
    from ..cerebro.regencia import IMPLANTACAO_PEDIDA as implantar  # 24/12/2026: a coleta também o vê (nenhum motor novo começa)

    implantar.clear()

    pedido_inicial = _pedido_de_implantacao() if gravar else ""
    # 29/10/2026: o pedido encontrado na partida só conta como "já atendido" se for mais antigo que o código deste ciclo;
    # o escrito enquanto o ciclo instalava (mais novo que o código) é atendido no fim da primeira passagem (antes era
    # ignorado e a implantação esperava os 45 min inteiros, parando o ciclo à força)
    if pedido_inicial and _pedido_mais_novo_que_o_codigo(pedido_inicial):
        pedido_inicial = ""

    def vigiar_pedido() -> None:
        while gravar and not parar.wait(120):
            p_ = _pedido_de_implantacao()
            if p_ and p_ != pedido_inicial:
                typer.echo(f"  pedido de implantação ({p_[:60]}): termina a passagem em andamento e para")
                implantar.set()
                return

    threading.Thread(target=vigiar_pedido, daemon=True, name="implantar").start()
    fios_pilotos: list = []
    if gravar:  # os pilotos de forma permanente (25/10/2026)
        from ..cerebro.pilotos_permanentes import ligar

        fios_pilotos = ligar(dados, eventos, parar)
        typer.echo("  os pilotos voam de forma permanente (o Interceptador, um livro por vez; o Espião, missão após missão)")

    # o trabalho de fundo (titular, 24/10/2026: operar perto de 85% da capacidade): enquanto os motores esperam a rede, o
    # processador fica ocioso (as leituras mostraram 1% a 5%); o governador libera a releitura dos documentos herdados
    # (PDF e OCR, trabalho pesado) sempre que a carga estiver abaixo de 70%, e a retém quando passa (os motores primeiro)
    def trabalho_de_fundo() -> None:
        from ..cartorio.releitura import reler
        from ..cerebro.governador import Governador, medidor_psutil
        from ..nucleo.eventos import Diario as _Diario

        g = Governador(medidor_psutil("."))
        d = _Diario(eventos, "fundo")
        while not parar.wait(30):
            try:
                if g.ler().carga < 0.70:
                    r = reler(Path(dados), d, limite=40, orcamento_s=300)  # 25/10/2026: 608 por dia levaria 7 dias
                    if r.get("escolhidos"):
                        typer.echo(f"  trabalho de fundo: releitura {r}")
            except Exception as e:  # noqa: BLE001 — o trabalho de fundo nunca para o sistema
                typer.echo(f"  trabalho de fundo: {type(e).__name__}: {str(e)[:150]}")

    threading.Thread(target=trabalho_de_fundo, daemon=True, name="fundo").start()

    from .eventos import Diario as _Diario

    _sd = _Diario(Path(_cfg(config)[2]), "passagem-sinal")  # 27/10/2026: o sinal de vida da passagem (gravado a cada 5 min)
    from ..fluxo import executor as _ex

    _ex._SINAL["diario"] = _sd  # 27/10/2026: o sinal de cada etapa da passagem, gravado a cada 5 minutos

    def _sinal_passagem(motivo: str) -> None:
        try:
            _sd.emitir(
                "medicao.registrada",
                "passagem",
                {
                    "marcador": "passagem",
                    "nivel": "sistema",
                    "ponto": "v",
                    "valor": 1,
                    "em": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()),
                    "motivo": motivo[:300],
                },
            )
        except Exception:  # noqa: BLE001
            pass

    def _depois_da_passagem() -> None:
        """01/11/2026: o que vem depois de cada passagem (o expurgo da R35 e o descarte, a retenção de 30 dias, a memória
        devolvida). Ficava no caminho do retorno normal de _rodar, que NUNCA retorna (termina sempre com typer.Exit):
        desde 29-30/10 nada disto rodava na produção. Agora roda em todo término real (sucesso ou falha), não na adiada."""
        # 01/11/2026 (titular): "somente o Claude apaga livros e faz expurgos, o sistema não faz". O sistema NÃO expurga nem
        # descarta: ele só indica os candidatos (a Sala, "o último expurgo"); o expurgo é feito pelo Claude, depois da avaliação
        # (eldorado.base.cartorio.expurgo_claude). A leitura dos sites não fica guardada mesmo assim: é efêmera (fora do
        # histórico) e o banco é remontado a cada execução.
        try:   # 01/11/2026: a telemetria fica 30 dias no Cérebro (o Comandante aprende com ela); o que passa disso sai
            from ..cerebro.retencao import reter as _reter

            _rt = _reter(Path(_cfg(config)[1]) / "cerebro.db", Path(_cfg(config)[2]))
            if sum(v for k, v in _rt.items()):
                typer.echo(f"  retenção de 30 dias no Cérebro: {_rt}")
        except Exception as _e:  # noqa: BLE001
            typer.echo(f"  a retenção do Cérebro falhou: {type(_e).__name__}: {str(_e)[:120]}")
        try:   # 29/10/2026: a memória que a passagem liberou volta ao sistema (para o Interceptador)
            from ..cerebro.governador import liberar_memoria

            _mb = liberar_memoria()
            if _mb >= 50:
                typer.echo(f"  memória devolvida ao sistema depois da passagem: {_mb:.0f} MB")
        except Exception:  # noqa: BLE001
            pass

    duracoes: list[float] = []
    while True:
        ciclo += 1
        ciclo_atual[0] = ciclo
        _t0 = time.monotonic()
        _sinal_passagem(f"ciclo {ciclo}: a passagem começou")
        try:
            _rodar(workflow, config, None, None, "leve")
            _sinal_passagem(f"ciclo {ciclo}: a passagem terminou em {(time.monotonic() - _t0) / 60:.1f} min")
            _depois_da_passagem()
            duracoes.append(time.monotonic() - _t0)
        except typer.Exit as e:
            _como = "adiada pelo governador" if e.exit_code == ADIADO else "terminou"
            _sinal_passagem(f"ciclo {ciclo}: código {e.exit_code} ({_como}) em {(time.monotonic() - _t0) / 60:.1f} min")
            if e.exit_code != ADIADO:   # 01/11/2026: a passagem terminou de verdade (com sucesso ou falha): a manutenção roda
                duracoes.append(time.monotonic() - _t0)
                _depois_da_passagem()
            if e.exit_code == 75:   # 30/10/2026: adiada pelo governador (a máquina carregada): os voos cedem a vez e a
                # passagem espera 60 s (antes recomeçava NA HORA: 13.746 vezes numa hora, 100 mil sinais por dia)
                try:
                    from ..comandante.pilotos import ceder_para_a_passagem

                    ceder_para_a_passagem()
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(60)
            if e.exit_code not in (0, None):
                typer.echo(f"ciclo {ciclo}: a passagem terminou com o código {e.exit_code}; o sistema segue")
        except Exception as e:  # noqa: BLE001 — o funcionamento é permanente: a falha de um ciclo vira registro e pausa curta
            typer.echo(f"ciclo {ciclo}: falha {type(e).__name__}: {str(e)[:300]}")
            time.sleep(60)
        os.environ.pop("ELDORADO_FORCAR", None)  # acionar todos vale só para o primeiro ciclo
        f = fila_do_sistema(dados, config.parent)
        decorrido = time.monotonic() - inicio
        typer.echo(
            f"ciclo {ciclo} · {datetime.now(timezone.utc):%H:%M} UTC · motores devidos {len(f['motores_devidos'])} · "
            f"livros em trabalho {f['livros_em_trabalho']} · próxima ação prevista {f['proxima_acao'][11:16]}"
        )
        if decorrido > limite_min * 60:
            break
        # 11/11/2026 (reanálise da Sala): a parada PREVISTA. O laço só conferia o limite depois de cada passagem: com as
        # passagens em 30 min, a execução #381 saiu do laço aos 345 min do trabalho e o GitHub a cancelou aos 361 (o limite
        # dele é de 6 h), no meio da gravação final — cancelada, a continuação não foi acionada e o sistema parou.
        if not cabe_outra_passagem(time.time(), duracoes, limite_min * 60 - decorrido, limite_job_min, reserva_final_min):
            typer.echo(f"  a próxima passagem (prevista em {max(duracoes[-3:]) / 60:.0f} min) não cabe no tempo desta execução: "
                       "o sistema grava e passa a vez à continuação")
            break
        from ..comandante.pilotos import REINICIAR

        if REINICIAR.is_set():  # o Comandante: a memória não cedeu em 15 minutos (26/10/2026)
            typer.echo("  o Comandante pede o reinício: a memória não cedeu; o sistema grava e se religa (a memória volta)")
            break
        if implantar.is_set():  # a passagem terminou (a regra R09: aguarda e grava)
            typer.echo("  implantação: a passagem terminou; os pilotos concluem o livro ou a missão atual, o sistema grava e para")
            break
        if time.monotonic() - ultimo > gravar_min * 60:  # (a de segundo plano também grava; esta cobre o fim do ciclo)
            gravar_agora()
            ultimo = time.monotonic()
        if not f["total"]:
            espera = min(f["proxima_s"], espera_max_min * 60, max(0.0, limite_min * 60 - decorrido))
            typer.echo(f"  sem fila: espera {espera / 60:.0f} min (até a próxima ação prevista)")
            implantar.wait(espera)  # o pedido de implantação acorda a espera
    parar.set()
    for f in fios_pilotos:  # os pilotos terminam o livro ou a missão atual (até 4 min)
        f.join(timeout=240)
    if gravar:   # 11/11/2026: a Sala diz que a produção está religando (a troca de ciclo leva ~20 min sem medição)
        try:
            from ..painel.vivo import marcar_religando

            marcar_religando(Path("."), "implantação" if implantar.is_set() else "troca de ciclo (o limite de tempo da execução)")
        except Exception as e:  # noqa: BLE001 — o aviso nunca impede a gravação final
            typer.echo(f"  aviso de religação na Sala: {type(e).__name__}: {str(e)[:120]}")
    try:   # 14/11/2026 (R55, C9): o relatório de turno do Espião, na reserva final, antes da gravação
        import sqlite3 as _sq

        from ..cerebro.relatorio_turno import gerar as _gerar_turno
        _c = _sq.connect(f"file:{Path('dados/cerebro.db')}?mode=ro", uri=True)
        _b = _sq.connect(f"file:{Path('dados/biblioteca.db')}?mode=ro", uri=True)
        _ini = datetime.fromtimestamp(float(os.environ.get("ELDORADO_INICIO_JOB") or time.time() - 6 * 3600), timezone.utc).isoformat()
        typer.echo(f"  relatório de turno do Espião: {_gerar_turno(_c, _b, Path('.'), _ini)}")
        _c.close()
        _b.close()
    except Exception as e:  # noqa: BLE001 — o relatório nunca impede a gravação final
        typer.echo(f"  relatório de turno: {type(e).__name__}: {str(e)[:160]}")
    gravar_agora(esperar=True)  # tudo o que terminou é gravado; nada fica pela metade
    if implantar.is_set():
        _avisar_os_blocos_seguintes()
    typer.echo(f"fim desta execução depois de {ciclo} ciclo(s); a continuação segue o trabalho")
    _sair_limpo()


def _avisar_os_blocos_seguintes() -> None:
    """22/12/2026 (R09): a parada pela implantação vale para a execução inteira — os blocos seguintes do laço veem o aviso
    no ambiente do trabalho e não começam. Só nos blocos do laço (ELDORADO_SAIDA_DIRETA), nunca nos testes."""
    import os
    destino = os.environ.get("GITHUB_ENV")
    if destino and os.environ.get("ELDORADO_SAIDA_DIRETA") == "1":
        with open(destino, "a", encoding="utf-8") as f:
            f.write("ELDORADO_PARAR=implantacao\n")


def _sair_limpo() -> None:
    """26/11/2026: o trabalho do laço está gravado — a saída é direta, sem esperar as linhas de execução em segundo plano (a
    leitura do OCR ou do Common Crawl que passou do tempo segue sozinha). Com elas vivas no encerramento do Python, a biblioteca
    em C++ abortava o processo («terminate called without an active exception», código 134) e o bloco do laço, já concluído,
    aparecia como falha. Só com ELDORADO_SAIDA_DIRETA=1 (os blocos do laço no eldorado.yml): nos testes — inclusive os da
    Qualidade, que também rodam no Actions —, o processo segue normal."""
    import os
    import sys
    if os.environ.get("ELDORADO_SAIDA_DIRETA") != "1":
        return
    for f in (sys.stdout, sys.stderr):
        try:
            f.flush()
        except Exception:  # noqa: BLE001
            pass
    os._exit(0)


@app.command()
def trabalhar(config: Path = CONFIG, trabalhadores: int = typer.Option(0, help="0 = o governador decide")):
    """Roda o consumidor da fila, sob o governador e a pausa."""
    c, dados, eventos = _cfg(config)
    g = Governador(medidor_psutil(str(dados if dados.exists() else ".")), limite=c.limites.carga_maxima)
    fila = Fila(dados / "cerebro.db", eventos, g, dados / "PAUSADO")  # a fila, dentro do Cérebro
    n = trabalhadores or max(1, g.paralelismo())
    typer.echo(f"consumidor da fila com {n} trabalhador(es)")
    fila.huey.create_consumer(workers=n, periodic=True).run()


if __name__ == "__main__":
    app()


@app.command("ciente")
def ciente(
    tipo: str = typer.Option(..., "--tipo", help="farol (o prazo próximo) ou aprendizado (a lição de um alerta)"),
    chave: str = typer.Option(..., "--chave", help="o instrumento (farol) ou a chave do alerta (aprendizado)"),
    ids: str = typer.Option("", "--ids", help="farol: os livros vistos, separados por vírgula"),
    texto: str = typer.Option("", "--texto", help="aprendizado: a lição validada"),
    eventos: str = typer.Option("operacao", "--eventos"),
):
    """09/11/2026 (titular): o «ciente» do painel, gravado no Cérebro. FAROL: a lista dos livros vistos; a Sala não a usa mais
    desde 01/01/2027 (R140). APRENDIZADO: a lição do alerta, validada pela titular, entra no
    aprendizado permanente; o «ciente» fica registrado pela chave do alerta."""
    import json as _json

    from .eventos import Diario
    from .eventos import agora as _agora

    em = _agora()
    d = Diario(Path(eventos), "titular-ciente")
    lista = [x for x in ids.split(",") if x.strip()]
    if tipo == "aprendizado" and texto.strip():
        d.emitir("aprendizado.promovido", "titular", {"modulo": "comandante", "o_que": texto.strip()[:1500], "promovido_em": em,
                                                      "origem_temporario": None, "medicao_que_provou": f"validado pela titular (ciente do alerta {chave})",
                                                      "arquivado": 0})
    d.emitir("medicao.registrada", "titular", {"marcador": f"ciente:{tipo}:{chave}", "nivel": "componente", "em": em,
                                               "valor": len(lista), "motivo": _json.dumps({"ids": lista, "texto": texto[:500]}, ensure_ascii=False)})
    typer.echo(f"ciente registrado: {tipo} · {chave} · {len(lista)} livro(s)")


@app.command("arquivar")
def arquivar(
    livro: str = typer.Option(..., "--livro"),
    motivo: str = typer.Option("arquivada pela titular no painel", "--motivo"),
    eventos: str = typer.Option("eventos", "--eventos"),
):
    """27/10/2026 (titular): arquivar uma oportunidade pelo painel grava na Biblioteca (a única fonte): a passagem do livro
    para o arquivo, autorizada pela titular. Ele sai das oportunidades abertas, do calendário da página inicial e da
    página Calendário; o Comandante não o traz de volta."""
    from .eventos import Diario
    from .eventos import agora as _agora

    d = Diario(Path(eventos), "titular-arquivar")
    em = _agora()
    d.emitir(
        "livro.passagem",
        "titular",
        {"livro_id": livro, "de": None, "para": "arquivo", "em": em, "autorizado_por": "regencia", "motivo": ("pela titular: " + motivo)[:300]},
    )  # a Regência executa a ordem da titular
    d.emitir("livro.situacao", "titular", {"id": livro, "situacao": "aguardando", "atualizado_em": em})
    typer.echo(f"o livro {livro} foi arquivado pela titular")
