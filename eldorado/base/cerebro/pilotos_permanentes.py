"""Os pilotos de forma permanente (titular, 25/10/2026: "execute eles de forma permanente, da forma que foram desenvolvidos
para funcionar").

Como foram desenvolvidos (o Eldorado0 e o plano): voos contínuos e independentes — o Interceptador consumindo a fila
livro após livro, sem parar; o Espião fazendo missões em sequência, com o descanso das rotas. Como rodavam: nós dentro da
passagem, depois da coleta e do Cartório, com 5 e 3 minutos de orçamento (poucos minutos por passagem, e nada quando a
passagem era interrompida antes deles).

Agora os dois voam em segundo plano durante todo o ciclo (o funcionamento permanente os liga). O que trazem fica na fila
de entrega; os nós deles, na passagem seguinte, entregam o que os voos trouxeram à Pertinência e ao Cartório. A carga
do servidor é respeitada (acima de 90% de memória, esperam). Falha de um voo vira registro; o voo seguinte segue (R18).
"""
from __future__ import annotations

import queue
import threading
import time
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ATIVO = threading.Event()                      # os voos permanentes estão ligados (os nós só entregam)
ENTREGAS: dict[str, queue.Queue] = {"interceptador": queue.Queue(), "espiao": queue.Queue()}
SITUACAO: dict[str, dict[str, Any]] = {"interceptador": {}, "espiao": {}}


PASTA_ENTREGAS = Path("dados/pilotos")   # 27/10/2026: os achados dos pilotos num arquivo; a passagem cortada não os perde
_TRAVA_ENTREGAS = threading.Lock()


def entregar(piloto: str, achado: Any) -> None:
    """O achado do voo: na fila e no arquivo do piloto (sobrevive à passagem cortada e ao reinício do processo)."""
    import json as _json
    ENTREGAS[piloto].put(achado)
    try:
        import msgspec
        linha = _json.dumps(msgspec.to_builtins(achado), ensure_ascii=False)
    except Exception:  # noqa: BLE001
        return
    with _TRAVA_ENTREGAS:
        PASTA_ENTREGAS.mkdir(parents=True, exist_ok=True)
        with open(PASTA_ENTREGAS / f"{piloto}.jsonl", "a", encoding="utf-8") as f:
            f.write(linha + "\n")


def _como_dicionario(x: Any) -> dict[str, Any] | None:
    """N-01 (25/11/2026): a entrega no formato que o executor exige (dicionário). O achado já passou por
    Encaminhamento._entregar no voo (os eventos já foram emitidos): aqui só muda a forma, nada é emitido de novo."""
    if isinstance(x, dict):
        return x
    try:
        import msgspec

        d = msgspec.to_builtins(x)
    except Exception:  # noqa: BLE001
        return None
    return d if isinstance(d, dict) else None


INVALIDAS: dict[str, int] = {"interceptador": 0, "espiao": 0}   # N-01: entregas que não viraram dicionário (separadas)
_EM_ENTREGA: dict[str, bool] = {"interceptador": False, "espiao": False}


def _ler_linhas(arq: Path, piloto: str) -> list[dict[str, Any]]:
    """As linhas do arquivo como dicionários; a linha ilegível vai para <piloto>.invalidas.jsonl (não derruba as outras)."""
    import json as _json
    saida, ruins = [], []
    for ln in arq.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        try:
            d = _como_dicionario(_json.loads(ln))
        except ValueError:
            d = None
        if d is None:
            ruins.append(ln)
        else:
            saida.append(d)
    if ruins:
        INVALIDAS[piloto] = INVALIDAS.get(piloto, 0) + len(ruins)
        with open(PASTA_ENTREGAS / f"{piloto}.invalidas.jsonl", "a", encoding="utf-8") as f:
            f.write("\n".join(ruins) + "\n")
    return saida


def entregas(piloto: str) -> list[dict[str, Any]]:
    """O que os voos trouxeram desde a última passagem aceita (o nó do piloto devolve isto), sempre como dicionários.

    A fila e, se a fila se perdeu (a passagem cortada, o processo reiniciado, os 5 blocos de 60 min da C-01), o arquivo.
    N-01 (25/11/2026): o arquivo NÃO é apagado aqui — vai para <piloto>.em-entrega.jsonl e só sai quando a passagem
    aceitou o retorno (confirmar_entregas, chamado pelo executor). Se a passagem falhar, a seguinte entrega de novo o que
    estava em entrega mais o que chegou (R35: nenhum dado se perde; R18: a entrega inválida é separada, não derruba)."""
    fila = []
    while True:
        try:
            fila.append(ENTREGAS[piloto].get_nowait())
        except queue.Empty:
            break
    da_fila = [d for d in (_como_dicionario(x) for x in fila) if d is not None]
    if len(da_fila) < len(fila):
        INVALIDAS[piloto] = INVALIDAS.get(piloto, 0) + len(fila) - len(da_fila)
    arq = PASTA_ENTREGAS / f"{piloto}.jsonl"
    pend = PASTA_ENTREGAS / f"{piloto}.em-entrega.jsonl"
    with _TRAVA_ENTREGAS:
        pendentes = _ler_linhas(pend, piloto) if pend.exists() else []
        novas = da_fila
        if arq.exists():
            import json as _json
            do_arquivo = _ler_linhas(arq, piloto)          # a linha ilegível já foi separada (não volta a cada passagem)
            if len(do_arquivo) > len(da_fila):             # a fila se perdeu: o arquivo tem tudo
                novas = do_arquivo
            if do_arquivo:
                with open(pend, "a", encoding="utf-8") as f:   # em entrega até a passagem aceitar
                    f.write("".join(_json.dumps(d, ensure_ascii=False) + "\n" for d in do_arquivo))
            arq.unlink()
        _EM_ENTREGA[piloto] = pend.exists()
    return pendentes + novas


def confirmar_entregas(piloto: str) -> None:
    """N-01: a passagem aceitou o retorno do nó — o que estava em entrega pode sair do disco."""
    with _TRAVA_ENTREGAS:
        if _EM_ENTREGA.get(piloto):
            (PASTA_ENTREGAS / f"{piloto}.em-entrega.jsonl").unlink(missing_ok=True)
            _EM_ENTREGA[piloto] = False


def alarmar_invalidas(contexto, piloto: str) -> None:
    """N-01: a entrega que não virou dicionário tem alarme próprio (as outras seguem)."""
    n = INVALIDAS.get(piloto, 0)
    if n and getattr(contexto, "alarmes", None) is not None:
        INVALIDAS[piloto] = 0
        contexto.alarmes.abrir("media", f"piloto:{piloto}",
                               f"{n} entrega(s) do {piloto} fora do formato foram separadas em dados/pilotos/{piloto}.invalidas.jsonl (as outras seguiram)")


def sinal(diario, piloto: str, motivo: str) -> None:
    """O sinal de vida do piloto (25/10/2026): os quadros do site leem o "ligado/agora" por ele, não pelo último resultado."""
    diario.emitir("medicao.registrada", f"piloto:{piloto}", {"marcador": f"piloto:{piloto}", "nivel": "componente",
                                                              "em": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()), "ponto": "v",
                                                              "valor": 1, "motivo": motivo[:300]})


def _contexto(dados: Path, diario):
    from .encaminhamento import _contexto_pilotos
    return _contexto_pilotos({"dados": str(dados), "modulos": "config/modulos.toml", "intervalo_s": 1.0}, SimpleNamespace(diario=diario))


PARALELOS_INTERCEPTADOR = 8   # 29/10/2026: o teto (eram 5); quem decide quantos voam é o controlador dos 85% do processador
EM_VOO = {"n": 0}             # quantos voos do Interceptador estão em andamento agora


class _Vaga:
    """Um dos 5 voos do Interceptador, com o SEU contexto reaproveitado de livro em livro (26/10/2026: criar o contexto
    inteiro a cada livro fazia a memória subir ~12% por hora até 96%, e a regra dos 85% parou o sistema por 3 horas);
    renovado a cada 20 livros."""
    RENOVAR = 20

    def __init__(self, dados: Path, eventos: Path, k: int):
        self.dados, self.eventos, self.k, self.feitos, self.ctx = dados, eventos, k, 0, None

    def contexto(self):
        if self.ctx is None or self.feitos >= self.RENOVAR:
            self.fechar()
            from ...motores.descoberta.metabusca import Metabusca
            from ...motores.pilotos.interceptador import Interceptador
            from ..nucleo.eventos import Diario
            from ..nucleo.ia import IA
            from .encaminhamento import Encaminhamento
            from .rede import rede_atual
            diario = Diario(self.eventos, f"interceptador-{self.k}")
            dados_, con, escada, registro = _contexto(self.dados, diario)
            ia = IA(cargo_nome="interceptador", vaga=self.k, tempo_limite=150.0)   # 29/10/2026: 150 s (eram 240: um voo passava de 20 min)
            mb = Metabusca(buscar=escada.buscar)

            def buscar_links(q: str, mb=mb) -> list[str]:
                try:
                    return [p.link for p in mb.consultar(q, limite=10)[0]]
                except Exception:  # noqa: BLE001
                    return []
            enc = Encaminhamento(con, diario, registro, Interceptador(con, diario, escada, metabusca=buscar_links,
                                                                     ia=ia if ia.disponivel() else None),
                                rede_atual(dados_, max_idade_s=86400))   # 29/10/2026: a rede guardada (o nó da rede a retreina; a vaga não)
            self.ctx, self.feitos = {"diario": diario, "dados": dados_, "con": con, "enc": enc}, 0
        return self.ctx

    def fechar(self) -> None:
        import gc
        if self.ctx:
            try:
                self.ctx["con"].close()
            except Exception:  # noqa: BLE001
                pass
        self.ctx = None
        gc.collect()
        from .governador import liberar_memoria  # 29/10/2026: a memória liberada volta ao sistema

        liberar_memoria()


# 23/12/2026 (correção automática, R26: pelo menos 30 minutos entre as tentativas): o livro que o voo esgotou e mandou ao
# Claude no Chrome continua na fila lida da Biblioteca até a passagem ser gravada (de 2 a 10 minutos); nesse meio-tempo as
# vagas voavam nele de novo, sem nada a tentar (29 das 30 últimas missões de 23/12 no mesmo livro, todas sem item). O livro
# enviado ao Chrome não volta a voar por 30 minutos; se a validação o devolver à preparação, ele volta depois desse prazo.
# 24/12/2026 (R26): todo livro voado entra aqui, não só o esgotado — em 7 dias, 1.006 dos 1.867 voos voltaram ao mesmo livro em
# menos de 30 minutos (até 79 voos num livro), e juntos contavam como uma tentativa só: o teto de 2 não chegava
ENVIADOS_AO_CHROME: dict[str, float] = {}
_ENVIADOS_LOCK = threading.Lock()


def _marcar_enviado(lv_id: str, agora_s: float | None = None) -> None:
    with _ENVIADOS_LOCK:
        ENVIADOS_AO_CHROME[lv_id] = time.monotonic() if agora_s is None else agora_s


def _aguardando_chrome(agora_s: float | None = None) -> set[str]:
    """Os livros voados há menos de 30 minutos, mandados ao Chrome ou não (não voltam à fila do Interceptador nesse prazo)."""
    from ...motores.pilotos.interceptador import INTERVALO_VOOS_MIN
    t = time.monotonic() if agora_s is None else agora_s
    with _ENVIADOS_LOCK:
        for k in [k for k, v in ENVIADOS_AO_CHROME.items() if t - v >= INTERVALO_VOOS_MIN * 60]:
            ENVIADOS_AO_CHROME.pop(k, None)
        return set(ENVIADOS_AO_CHROME)


def _voo_interceptador(vaga: _Vaga, parar: threading.Event, lv_id: str, base: dict | None, tempo_livro_s: float) -> None:
    """Um voo do Interceptador, no contexto da sua vaga."""
    from ...motores.pilotos.interceptador import carregar
    from ..comandante.biblioteca import registrar_tentativa
    from ..comandante.pilotos import autorizar, pousou
    c = vaga.contexto()
    livros = carregar(c["con"], [lv_id])
    if not livros or autorizar("interceptador", c["dados"], c["diario"], parar, alvo=lv_id, titulo=livros[0].titulo or "") is None:
        return
    SITUACAO[f"interceptador-{vaga.k}"] = {"livro": lv_id, "titulo": livros[0].titulo, "desde": time.time()}
    faltavam = list(livros[0].faltam)
    obtidos: set[str] = set()
    EM_VOO["n"] += 1
    sinal(c["diario"], "interceptador", f"em voo ({vaga.k + 1} de {PARALELOS_INTERCEPTADOR}): {livros[0].titulo}")
    try:
        if base:                                          # o pré-voo da base: o site oficial e a esfera, sem a IA (26/10/2026)
            from ..comandante.biblioteca import prevoo

            completado = prevoo(c["diario"], c["enc"].interceptador, livros[0], base)
            if completado and set(completado) >= set(base["buscar"]):
                return                                    # completou sem o plano de voo (a tentativa fica registrada)
        _quem, achados = c["enc"].encaminhar(livros[0], time.monotonic() + tempo_livro_s)
        if _quem == "analise externa":                    # esgotou: foi ao Chrome (não volta a voar por 30 minutos)
            _marcar_enviado(lv_id)
        for a in (achados if isinstance(achados, list) else [achados] if achados else []):
            entregar("interceptador", a)
            obtidos |= _itens_do_achado(a)
    finally:
        EM_VOO["n"] = max(0, EM_VOO["n"] - 1)
        _marcar_enviado(lv_id)
        _registrar_missao(c["diario"], lv_id, livros[0].titulo, faltavam, obtidos)
        vaga.feitos += 1
        if base:
            registrar_tentativa(c["diario"], base)       # a tentativa de completar a base (no máximo 2, com 30 minutos entre elas)
        pousou("interceptador")


def _vagas_max() -> int:
    """R55 (I6): o teto real das vagas — o do controlador do Comandante (o quadro dizia «de 8»; o controlador nunca passa de 3)."""
    from ..comandante.pilotos import VAGAS_MAX
    return VAGAS_MAX


def _quadro_das_vagas(diario) -> None:
    """29/10/2026: quantos Interceptadores voam agora e quantas vagas o controlador liberou (gravado quando muda)."""
    try:
        from ..comandante.pilotos import estado_vagas
        from ..nucleo.eventos import agora as _agora
        from ..nucleo.eventos import emitir_se_mudou

        e = estado_vagas()
        cpu, mem = e.get("cpu") or 0.0, e.get("mem") or 0.0
        emitir_se_mudou(diario, "medicao.registrada", "pilotos", "vagas", {
            "marcador": "pilotos:vagas", "nivel": "componente", "em": _agora(), "ponto": "v", "circulo": "v", "linhas": "v",
            "valor": float(EM_VOO["n"]),
            "motivo": f"{EM_VOO['n']} Interceptador(es) em voo · {e.get('vagas', 1)} vaga(s) liberada(s) de {_vagas_max()} · "
                      f"processador total {cpu:.0%} (alvo 85%) · memória {mem:.0%}"},
            renovar_s=900, ignorar=("em", "motivo"), chave_extra=f"{EM_VOO['n']}/{e.get('vagas', 1)}")
    except Exception:  # noqa: BLE001
        pass


def _itens_do_achado(a) -> set[str]:
    """Os itens do checklist que o achado traz (o dicionário 'itens': cada item com o valor e o trecho de prova)."""
    import ast

    d = a.get("dados") if isinstance(a, dict) else getattr(a, "dados", None)
    itens = (d or {}).get("itens") if isinstance(d, dict) else None
    if isinstance(itens, str):
        try:
            itens = ast.literal_eval(itens)
        except (ValueError, SyntaxError):
            itens = None
    return set(itens) if isinstance(itens, dict) else set()


def _registrar_missao(diario, lv_id: str, titulo: str, faltavam: list[str], obtidos: set[str]) -> None:
    """29/10/2026 (titular): a métrica de cada missão do Interceptador: quantos itens do checklist ela obteve, de quantos
    faltavam (a Sala soma as missões das últimas 24 h)."""
    try:
        from ..nucleo.eventos import agora as _agora

        n, m = len(obtidos), len(faltavam)
        diario.emitir("medicao.registrada", "pilotos", {
            "marcador": "missao:interceptador", "nivel": "componente", "em": _agora(), "ponto": "v" if n else "a", "circulo": "v" if n else "a",
            "linhas": "v", "valor": float(n),
            "motivo": f"{n} de {m} itens do checklist obtidos ({', '.join(sorted(obtidos)) or 'nenhum'}) · {lv_id} · {(titulo or '')[:80]}"})
        sinal(diario, "interceptador", f"pousou: {n} de {m} itens do checklist obtidos · {(titulo or '')[:60]}")
    except Exception:  # noqa: BLE001 — a métrica nunca derruba o voo
        pass


# 29/10/2026 (titular: a opção 2): com livros na fila do Interceptador (as abertas sem ouro são a prioridade da missão), o
# Espião espaça as missões, liberando o processador para as vagas do Interceptador subirem (o Espião emendava de 25 a 41
# missões a cada 10 minutos e a média do processador rondava o limite: as vagas levavam 23 minutos para subir)
INTERCEPTADOR_COM_FILA = threading.Event()
ESPACO_ESPIAO_S = 30


def paralelos_agora() -> int:
    """Quantos voos o Comandante libera agora: 5; com a memória acima de 85% há mais de 10 minutos, 2 (26/10/2026)."""
    # 29/10/2026: o controlador dos 85% do processador decide; a pressão (a MEMÓRIA acima de 85% por 10 min) segue como a
    # proteção que derruba para 1 voo
    from ..comandante.pilotos import pressao, vagas_por_ociosidade

    return 1 if pressao() >= 600 else min(PARALELOS_INTERCEPTADOR, vagas_por_ociosidade())

VOO_LONGO_S = 900   # 14/11/2026 (R55, I9): o voo acima de 15 min abre alarme e libera a vaga
TEMPO_LIVRO_S = 400  # 14/11/2026 (R55, I4): o tempo por livro cabe na espera pela IA + a leitura (eram 180 s: 59% com um passo)


def _tempo_livro(dados: Path, padrao: float) -> float:   # noqa: D401
    """15/11/2026 (S20): o tempo por livro que o Comandante ajustou pelo dado medido (parâmetro interceptador.tempo_livro_s);
    sem o parâmetro, o padrão (TEMPO_LIVRO_S)."""
    import sqlite3
    try:
        from ..comandante.parametros import valor
        c = sqlite3.connect(f"file:{Path(dados) / 'cerebro.db'}?mode=ro", uri=True)
        try:
            return float(valor(c, "interceptador", "tempo_livro_s", padrao) or padrao)
        finally:
            c.close()
    except (sqlite3.Error, ValueError, TypeError):
        return padrao


def voar_interceptador(dados: Path, diario, parar: threading.Event, tempo_livro_s: float = TEMPO_LIVRO_S) -> None:
    """O Interceptador: 5 livros em paralelo, pelo plano de voo, sem parar. A fila: primeiro a de completar a base (as
    abertas incompletas, as recuperáveis, as sem base; 2 tentativas, 30 minutos entre elas); depois a fila de sempre.
    26/10/2026: cada vaga tem o SEU fio, fixo (a conexão da vaga com a Biblioteca só pode ser usada no fio que a criou;
    num conjunto de fios a vaga mudava de fio e o voo quebrava em silêncio: só a vaga 1 voava); o erro de um voo vira alarme."""
    import queue

    from ...motores.pilotos.interceptador import fila
    from ..comandante.biblioteca import avaliar
    from ..comandante.biblioteca import fila as fila_base
    eventos = Path(getattr(diario, "pasta", "eventos"))
    pedidos: queue.Queue = queue.Queue()
    avisados: set[str] = set()

    inicio: dict[int, tuple[float, str]] = {}          # R55 (I9): a vaga → o início do voo atual e o livro
    geracao: dict[int, int] = {}

    def trabalhador(k: int, ger: int = 0) -> None:
        vaga = _Vaga(dados, eventos, k)
        while not parar.is_set() and geracao.get(k, 0) == ger:   # a vaga liberada pelo vigia: o fio antigo sai
            if k >= paralelos_agora():                       # sob pressão de memória, só as primeiras vagas voam
                # 29/10/2026: a vaga parada há mais de 2 min devolve o contexto (a conexão, a escada, o registro) e a memória
                vaga.parada_desde = getattr(vaga, "parada_desde", None) or time.monotonic()
                if vaga.ctx is not None and time.monotonic() - vaga.parada_desde > 120:
                    vaga.fechar()
                parar.wait(30)
                continue
            vaga.parada_desde = None
            try:
                lv_id, b = pedidos.get(timeout=5)
            except queue.Empty:
                continue
            try:
                inicio[k] = (time.monotonic(), lv_id)
                _voo_interceptador(vaga, parar, lv_id, b, _tempo_livro(dados, tempo_livro_s))
            except Exception as e:  # noqa: BLE001 — o voo que falha vira alarme (uma vez por tipo); a vaga se renova
                tipo = f"{type(e).__name__}: {str(e)[:120]}"
                if tipo not in avisados:
                    avisados.add(tipo)
                    diario.emitir("alarme.aberto", "piloto:interceptador", {"gravidade": "media", "modulo": "piloto:interceptador",
                                                                            "mensagem": f"o voo da vaga {k + 1} falhou: {tipo}",
                                                                            "rastro": __import__("traceback").format_exc()[-2000:],
                                                                            "aberto_em": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())})
                vaga.fechar()
            finally:
                if geracao.get(k, 0) == ger:
                    inicio.pop(k, None)
                pedidos.task_done()
        vaga.fechar()

    def vigiar() -> None:
        """R55 (I9): o voo acima de VOO_LONGO_S abre alarme e a vaga passa a um trabalhador novo."""
        for k, (t0, lv) in list(inicio.items()):
            if time.monotonic() - t0 > VOO_LONGO_S:
                inicio.pop(k, None)
                geracao[k] = geracao.get(k, 0) + 1
                diario.emitir("alarme.aberto", "piloto:interceptador", {
                    "gravidade": "media", "modulo": "piloto:interceptador",
                    "mensagem": f"voo longo: a vaga {k + 1} passou de {VOO_LONGO_S // 60} min no livro {lv}; a vaga foi liberada",
                    "aberto_em": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())})
                threading.Thread(target=trabalhador, args=(k, geracao[k]), name=f"interceptador-{k + 1}-g{geracao[k]}", daemon=True).start()

    fios = [threading.Thread(target=trabalhador, args=(k,), name=f"interceptador-{k + 1}", daemon=True) for k in range(PARALELOS_INTERCEPTADOR)]
    for f in fios:
        f.start()
    while not parar.is_set():
        vigiar()
        try:
            dados_, con, _escada, _registro = _contexto(dados, diario)
            try:
                tem_base = "base_classe" in {r[1] for r in con.execute("PRAGMA table_info(livro_dados)")}
                # 04/11/2026 (titular): o Interceptador só voa na missão que o Comandante direciona — a fila do Comandante
                # (R38: com link oficial e item faltando, na ordem Goiás → Brasil → internacional → outras); a fila de
                # completar a base só vale para os livros que estão nela
                # R26: fora os voados há menos de 30 min — os deste processo, que a Biblioteca só mostra depois da passagem, e os que
                # ela já mostra. A fila os mantém no fim: o Comandante leva ao Chrome o livro que sai dela
                fora, na_fila = _aguardando_chrome(), fila(con, date.today().isoformat())
                ordem = [lv.id for lv in na_fila if lv.id not in fora and not getattr(lv, "recente", False)]
                do_comandante = set(ordem)
                base = [x for x in fila_base(avaliar(con)) if x["id"] in do_comandante] if tem_base else []
                ids_base = {x["id"] for x in base}
                comuns = [i for i in ordem if i not in ids_base][:30]
            finally:
                con.close()
            voos = [(x["id"], x) for x in base] + [(i, None) for i in comuns]
            if not voos:
                INTERCEPTADOR_COM_FILA.clear()
                _quadro_das_vagas(diario)                 # 25/12/2026: a rodada acabava com «1 em voo» escrito na Sala (38 vezes, 19 h)
                sinal(diario, "interceptador", "aguardando: " + (f"{len(na_fila)} livro(s) na fila, todos voados há menos de 30 minutos" if na_fila
                                                                 else "a fila de livros está vazia"))
                parar.wait(300)
                continue
            for v in voos:
                pedidos.put(v)
            na_rodada = {v[0] for v in voos}
            INTERCEPTADOR_COM_FILA.set()                             # a vez do Interceptador: o Espião espaça as missões
            ultimo_reab = 0.0
            while pedidos.unfinished_tasks and not parar.is_set():   # a volta termina quando as vagas esvaziam a fila
                _quadro_das_vagas(diario)
                # 29/10/2026 (titular: o Interceptador resolve o gargalo da Preparação): o REABASTECIMENTO contínuo. Antes, a
                # rodada esperava o voo mais lento e as vagas que já tinham terminado ficavam paradas; agora, com vaga sem
                # trabalho, vêm os próximos livros da fila (as abertas primeiro), sem repetir os da rodada
                livres = paralelos_agora() - pedidos.unfinished_tasks
                if livres > 0 and time.monotonic() - ultimo_reab > 30:
                    ultimo_reab = time.monotonic()
                    import sqlite3 as _sq

                    c2 = _sq.connect(f"file:{Path(dados) / 'biblioteca.db'}?mode=ro", uri=True)   # só a leitura da fila
                    try:
                        fora = _aguardando_chrome()
                        mais = [lv.id for lv in fila(c2, date.today().isoformat())
                                if lv.id not in na_rodada and lv.id not in fora and not getattr(lv, "recente", False)][:livres]
                    finally:
                        c2.close()
                    for i in mais:
                        pedidos.put((i, None))
                        na_rodada.add(i)
                parar.wait(5)
            from .governador import liberar_memoria
            liberar_memoria()
            INTERCEPTADOR_COM_FILA.clear()
        except Exception as e:  # noqa: BLE001 — uma volta que falha vira registro; a seguinte segue
            diario.emitir("alarme.aberto", "piloto:interceptador", {"gravidade": "media", "modulo": "piloto:interceptador",
                                                                    "mensagem": f"a volta do Interceptador falhou: {type(e).__name__}: {str(e)[:200]}",
                                                                    "aberto_em": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())})
            parar.wait(60)


def voar_espiao(dados: Path, diario, parar: threading.Event, orcamento_s: float = 150) -> None:
    """O Espião: missão após missão (as rotas descansam sozinhas quando falham), com uma pausa entre os voos."""
    from ..comandante.pilotos import autorizar, pousou
    from .encaminhamento import Encaminhamento
    from .pilotos import missoes
    while not parar.is_set():
        try:
            aut = autorizar("espiao", dados, diario, parar)                 # as quatro regras do Comandante (25/10/2026)
            if aut is None:
                if not parar.is_set():
                    sinal(diario, "espiao", "aguardando: sem janela de busca (as rotas descansando)")
                    parar.wait(60)
                continue
            dados_, con, escada, registro = _contexto(dados, diario)
            try:
                SITUACAO["espiao"] = {"desde": time.time()}
                sinal(diario, "espiao", f"em voo: a família {aut['alvo']} (autorizada pelo Comandante)")
                achados, _ = missoes(dados_, con, escada, True, orcamento_s, diario=diario, familia=aut["alvo"])
                enc = Encaminhamento(con, diario, registro, None)
                for a in achados:
                    entregar("espiao", enc._entregar(a, "espiao"))
                sinal(diario, "espiao", f"pousou: {len(achados)} achado(s)")
                from ..comandante.pilotos import registrar_missao
                registrar_missao(aut["alvo"], len(achados))
            finally:
                con.close()
                pousou("espiao")
            if INTERCEPTADOR_COM_FILA.is_set():                  # a vez do Interceptador (a opção 2 da titular, 29/10/2026)
                parar.wait(ESPACO_ESPIAO_S)
        except Exception as e:  # noqa: BLE001
            diario.emitir("alarme.aberto", "piloto:espiao", {"gravidade": "media", "modulo": "piloto:espiao",
                                                             "mensagem": f"o voo permanente do Espião falhou: {type(e).__name__}: {str(e)[:300]}",
                                                             "aberto_em": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())})
            parar.wait(60)                                                # um voo que falhou: um minuto antes do próximo


def conferir_sempre(dados: Path, diario, parar: threading.Event) -> None:
    """O Comandante confere, a cada minuto, as mudanças feitas em funcionamento há 20 minutos (a regra da titular)."""
    import sqlite3

    from ..comandante.parametros import conferir
    from ..comandante.pilotos import carga
    while not parar.wait(60):
        carga()                                                   # a pressão de memória medida a cada minuto (26/10/2026)
        try:
            cer = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True)
            try:
                if cer.execute("SELECT 1 FROM sqlite_master WHERE name = 'conferencia'").fetchone():
                    conferir(cer, diario)
            finally:
                cer.close()
        except Exception:  # noqa: BLE001 — a conferência seguinte tenta de novo
            pass


def ligar(dados: Path, eventos: Path, parar: threading.Event) -> list[threading.Thread]:
    """Liga os dois voos permanentes (o funcionamento permanente chama no início do ciclo)."""
    from ..nucleo.eventos import Diario
    ATIVO.set()
    fios = [threading.Thread(target=voar_interceptador, args=(dados, Diario(eventos, "interceptador"), parar), daemon=True, name="interceptador"),
            threading.Thread(target=voar_espiao, args=(dados, Diario(eventos, "espiao"), parar), daemon=True, name="espiao"),
            threading.Thread(target=conferir_sempre, args=(dados, Diario(eventos, "comandante"), parar), daemon=True, name="comandante")]
    for f in fios:
        f.start()
    return fios
