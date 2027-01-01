"""A rede neural na fase 3 do Cartório (titular, 22/10/2026): quem age é a rede, não o Cartório.

Para cada livro na preparação (fase 3), na ordem do Cartório (as abertas que fecham antes primeiro), a rede decide:
  1. o MOTOR DA OPORTUNIDADE (o que trouxe o livro), uma pesquisa focada, uma vez por livro;
  2. o INTERCEPTADOR, uma abordagem por batimento (até as 10);
  3. esgotados os dois, a ANÁLISE EXTERNA (fase 5, o Claude no Chrome).
A informação nova volta ao livro como achado e passa pela Pertinência e pelo Cartório (fase 4, validação). O trabalho
anda pelo orçamento de tempo do batimento e continua no seguinte, até esgotar.
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from datetime import date
from pathlib import Path
from typing import Any

import msgspec

from ..cartorio.passaporte import Passaporte
from ..nucleo.eventos import agora
from ..nucleo.registro import carregar as carregar_registro
from .livros_motores import ja_pesquisado, motores_do_livro  # noqa: E402,F401 — comuns (sem a importação circular)
from .regencia import _sem_paginas, achado_para_evento


def _canivete(a):
    """O canivete de cada achado (o mesmo dos motores: o idioma, a publicação, as datas de prazo com o trecho, os valores
    em reais e os metadados), aplicado aos achados dos pilotos. Nunca impede a entrega."""
    try:
        from ...motores.leitura.enriquecer import enriquecer
        doc = a.documento or {}
        texto = "\n".join(doc.get("paginas") or []) or (a.dados or {}).get("resumo") or ""
        if not texto or (a.dados or {}).get("canivete"):
            return a
        r = enriquecer(texto, None, a.link_oficial or a.link_divulgacao)
        r.pop("texto_principal", None)
        return msgspec.structs.replace(a, dados={**(a.dados or {}), "canivete": r}) if r else a
    except Exception:  # noqa: BLE001
        return a




def _numero_tentativa(con, livro: str, ferramenta: str) -> int:
    """07/11/2026: a tentativa numerada pelas anteriores do mesmo livro e ferramenta (antes sempre 1)."""
    return 1 + (con.execute("SELECT COUNT(*) FROM tentativa WHERE livro_id = ? AND fase = 'preparacao' AND ferramenta = ?",
                            (livro, ferramenta)).fetchone()[0] or 0)

def _preferencia_do_ciclo(abordagens: list[int]) -> list[int] | None:
    """06/11/2026: a ordem das abordagens pelo rendimento real do último ciclo do Interceptador (a cada 100 erros)."""
    import sqlite3 as _sq
    from pathlib import Path as _P
    p = _P("dados") / "cerebro.db"
    if not p.exists():
        return None
    try:
        con = _sq.connect(f"file:{p}?mode=ro", uri=True)
        try:
            from .ciclo_pilotos import preferencia_interceptador
            ordem = preferencia_interceptador(con)
        finally:
            con.close()
    except _sq.Error:
        return None
    if not ordem:
        return None
    pos = {n: i for i, n in enumerate(ordem)}
    return sorted(abordagens, key=lambda n: pos.get(n, len(pos)))


# 17/11/2026 (C-29, R14): os motores do Legislativo ACOMPANHAM os atos do terceiro setor — o projeto de lei, a utilidade
# pública, a moção viravam livro de oportunidade e eram descartados (congresso 0 úteis em 82 livros; alego 2 em 35; câmara
# 3 em 30). O ato vai à tabela de leis (a aba Legislativo); só vira livro o que ABRE oportunidade.
LEGISLATIVO = {"congresso-nacional": "federal", "alego-pl": "estadual", "camara-goiania-pl": "municipal"}
ABRE_OPORTUNIDADE = re.compile(r"(?i)chamamento|edital|inscri[çc][õo]es|sele[çc][ãa]o p[úu]blica|pr[êe]mio|fundo .{0,40}(?:recebe|abre|destina)|"
                               r"emendas? (?:parlamentar(?:es)?|impositivas?) .{0,60}(?:inscri|cadastr|indica[çc][ãa]o de entidades)|"
                               r"subven[çc][ãa]o .{0,40}(?:entidades|organiza)")


def ato_legislativo(a) -> dict[str, Any] | None:
    """O ato legislativo que NÃO abre oportunidade, no formato da tabela de leis; None quando o achado segue como livro."""
    esfera = LEGISLATIVO.get(getattr(a, "motor", "") or "")
    if not esfera:
        return None
    texto = f"{a.titulo or ''} {((a.dados or {}).get('resumo') or '')}"
    if ABRE_OPORTUNIDADE.search(texto):
        return None
    num = re.search(r"(?i)\b(PL|PLP|PEC|PDL|PLO|PR|projeto de lei|lei)\s*(?:complementar\s*)?n?[º°o.]?\s*([\d.]+\s*/\s*\d{2,4})", texto)
    return {"id": f"leg-{a.id}", "esfera": esfera, "numero": (f"{num.group(1).upper()} {num.group(2).replace(' ', '')}" if num else None),
            "ementa": (a.titulo or "")[:1000], "situacao": "em tramitação", "link_oficial": a.link_oficial or a.link_divulgacao,
            "atualizada_em": agora()}

class Encaminhamento:
    def __init__(self, biblioteca: sqlite3.Connection, diario, registro, interceptador, rede=None):
        self.con, self.diario, self.registro, self.interceptador, self.rede = biblioteca, diario, registro, interceptador, rede
        self.passaporte = Passaporte(biblioteca, diario, maximo=10)

    def _entregar(self, a, quem: str) -> dict[str, Any]:
        lei = ato_legislativo(a)                                    # C-29: o ato que não abre oportunidade vai à tabela de leis
        if lei:
            self.diario.emitir("lei.registrada", quem, lei)
            return {"lei": lei["id"], "motor": a.motor}
        a = _canivete(a)                                            # o canivete suíço dos motores, também nos pilotos (25/10/2026)
        doc = a.documento or {}
        # 16/11/2026 (C-01): o achado sem documento (a página do mapa do site que não abriu) é entregue sem o documento — antes,
        # doc["url"] derrubava a passagem (KeyError em 04, 10 e 16/11) e a novidade se perdia
        if doc.get("url") and doc.get("sha256"):
            self.diario.emitir("documento.registrado", quem, {"url": doc["url"], "sha256": doc["sha256"], "tipo": doc.get("tipo"),
                 "paginas": len(doc.get("paginas") or []), "obtido_em": agora(), "oficial": int(bool(doc.get("oficial"))), "leitor": doc.get("leitor")})
            for i, texto in enumerate(doc.get("paginas") or [], 1):
                self.diario.emitir("pagina.gravada", quem, {"documento_sha256": doc["sha256"], "numero": i, "texto": texto})
        self.diario.emitir("achado.entregue", quem, achado_para_evento(a))
        return _sem_paginas(msgspec.to_builtins(a)) | {"documento": _sem_paginas(doc)}

    def encaminhar(self, lv, ate: float | None = None) -> tuple[str, dict[str, Any] | None]:
        """Uma decisão da rede para um livro: quem age agora, e a informação nova (se veio)."""
        from ...motores.pilotos.interceptador import ORDEM
        vivo = {"link_oficial": lv.link_oficial, "estrela": lv.estrela, "faltam": lv.faltam, "tentativas_n": len(lv.tentadas),
                "titulo": getattr(lv, "titulo", None), "modalidade": getattr(lv, "modalidade", None), "fim": getattr(lv, "fim", None),
                "abrangencia": getattr(lv, "abrangencia", None)}
        motores = [m for m in motores_do_livro(self.con, lv.id) if m in self.registro.ids() and not ja_pesquisado(self.con, lv.id, m)]
        abordagens = [n for n in ORDEM[lv.balcao] if n not in lv.tentadas]
        if self.rede is not None:                                   # a rede escolhe a ação de maior nota; a ordem do balcão desempata
            pos = {n: i for i, n in enumerate(ORDEM[lv.balcao])}
            abordagens.sort(key=lambda n: (-round(self.rede.nota_acao(f"abordagem {n}", vivo), 2), pos[n]))
            if motores and abordagens and self.rede.nota_acao("motor", vivo) < self.rede.nota_acao(f"abordagem {abordagens[0]}", vivo) - 0.1:
                motores = []                                        # a rede prefere o Interceptador agora (o motor fica para depois)
        for motor in motores[:1]:
            m = self.registro.obter(motor)
            a = m.pesquisar({"id": lv.id, "titulo": lv.titulo, "link_oficial": lv.link_oficial, "link_divulgacao": lv.link_divulgacao}) \
                if hasattr(m, "pesquisar") else None
            numero = _numero_tentativa(self.con, lv.id, f"motor {motor}")
            if numero <= 3:                                             # C-04: o banco aceita de 1 a 3 (a quarta seria recusada)
                self.diario.emitir("tentativa.registrada", "rede", {"livro_id": lv.id, "fase": "preparacao", "ferramenta": f"motor {motor}", "numero": numero,
                                                                    "em": agora(), "resultado": json.dumps({"trouxe": bool(a), "faltam": lv.faltam}),
                                                                    "proxima_em": None})
            return f"motor {motor}", (self._entregar(a, motor) if a else None)
        pref = abordagens if self.rede is not None else _preferencia_do_ciclo(abordagens)   # 06/11: sem a rede, a ordem do ciclo dos 100
        r = self.interceptador.voar(lv, ate, preferencia=pref)   # o plano de voo
        entregues = [self._entregar(a, "interceptador") for a in r["achados"]]
        if r.get("adiado"):
            return "interceptador · adiado (o orçamento da passagem)", entregues or None
        if r["esgotado"]:
            # 23/12/2026 (correção automática, R26): a fase guardada na memória da vaga envelhecia — o livro que voltava da
            # validação à preparação continuava «na análise externa» para a vaga, a passagem era recusada em silêncio e as
            # vagas voavam no mesmo livro esgotado a cada 15 segundos (43 de 160 missões em 23/12, 40 sem nada). A fase vem da
            # Biblioteca na hora de mover.
            self.passaporte._fase.pop(lv.id, None)
            self.passaporte._tentativas[(lv.id, "preparacao", "rede")] = 0
            if (fase := self.passaporte.fase(lv.id)) in ("arquivo", "farol"):   # 01/01/2027: a decisão chegou durante o voo; o arquivo não volta à fila
                return f"decidido durante o voo ({fase})", None
            self.passaporte.mover(lv.id, "analise externa", "fase 5: a rede esgotou o motor da oportunidade e as abordagens do Interceptador")
            return "analise externa", None
        return f"interceptador · plano de voo ({len(r['plano'])} passos, {len(entregues)} achados)", entregues or None

    def andar(self, orcamento_s: float, hoje: str | None = None, livros: list | None = None) -> tuple[list[dict[str, Any]], dict[str, int]]:
        from ...motores.pilotos.interceptador import fila
        inicio, achados, contagem = time.monotonic(), [], {}
        if livros is None:
            livros = self.ordenar(fila(self.con, hoje or date.today().isoformat()), hoje)
        for lv in livros:
            if time.monotonic() - inicio > orcamento_s:
                break
            quem, a = self.encaminhar(lv, inicio + orcamento_s)
            contagem[quem.split(" ·")[0].split(" ")[0]] = contagem.get(quem.split(" ·")[0].split(" ")[0], 0) + 1
            if isinstance(a, list):
                achados += a
            elif a:
                achados.append(a)
        return achados, contagem

    def ordenar(self, livros: list, hoje: str | None = None) -> list:
        if self.rede is not None:                                   # dentro da mesma urgência, os mais promissores primeiro
            hj = hoje or date.today().isoformat()
            livros.sort(key=lambda x: (0 if (x.fim and x.fim >= hj) else 1, x.fim or "9999",
                                       -round(_nota_fila(self.rede, {"titulo": x.titulo, "orgao": x.orgao}), 2)))
        return livros


def _nota_fila(rede, livro: dict) -> float:
    """R48 (titular, 08/11/2026): a fila usa a pergunta «está aberta?» (a «oportunidade» conta a encerrada como acerto)."""
    f = getattr(rede, "nota_aberta", None)
    return f(livro) if f is not None and "aberta" in getattr(rede, "p", {}) else rede.nota_oportunidade(livro)


def _contexto_pilotos(parametros: dict[str, Any], contexto):
    """O que os três nós dos pilotos usam: a Biblioteca (só leitura), a escada COMPLETA, o registro dos motores e a rede."""
    from ...motores.acesso.completa import escada_completa
    dados = Path(parametros.get("dados", "dados"))
    con = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    escada = escada_completa(float(parametros.get("intervalo_s", 1.0)), tentativas=1, tempo_limite=25, diario=contexto.diario, dados=dados)
    registro = carregar_registro(parametros.get("modulos", "config/modulos.toml"), contexto.diario, dados / "cerebro.db")
    return dados, con, escada, registro


def no_encaminhar(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem: o Interceptador — a rede neural encaminha os livros da fase 3 e devolve a informação nova (para a
    Pertinência). O parecer do conselho (24/10/2026): o Espião e os sites originais em nós próprios (no_espiao, no_originais);
    a rede treinada é a mesma do nó da rede (guardada por 15 min), sem treino duplicado."""
    if not (Path(parametros.get("dados", "dados")) / "biblioteca.db").exists():
        return []
    from .pilotos_permanentes import ATIVO, alarmar_invalidas, entregas
    if ATIVO.is_set():                                            # os voos permanentes: o nó entrega o que eles trouxeram
        saida = entregas("interceptador")                              # N-01 (25/11/2026): sempre dicionários
        alarmar_invalidas(contexto, "interceptador")
        return saida
    from ...motores.pilotos.interceptador import Interceptador
    from ..nucleo.ia import IA
    from .rede import rede_atual
    dados, con, escada, registro = _contexto_pilotos(parametros, contexto)
    try:
        ia = IA(cargo_nome="interceptador", tempo_limite=150.0)
        rede = rede_atual(dados)
        from ...motores.acesso.completa import escada_completa
        from ...motores.descoberta.metabusca import Metabusca
        from ...motores.pilotos.interceptador import fila
        livros = Encaminhamento(con, contexto.diario, registro, None, rede).ordenar(fila(con, date.today().isoformat()))
        # um livro por vez, com o plano de voo (a titular, 25/10/2026): o Interceptador fica com o livro até achar o que falta
        n = 1                                                     # um livro por vez (a titular, 25/10/2026: a assertividade)
        orcamento = float(parametros.get("orcamento_s", 300))

        def trabalhador(parte: list) -> list:
            c_w = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
            try:
                esc = escada_completa(float(parametros.get("intervalo_s", 1.0)), tentativas=1, tempo_limite=25, diario=contexto.diario, dados=dados)
                mb = Metabusca(buscar=esc.buscar)

                def buscar_links(q: str) -> list[str]:
                    try:
                        return [p.link for p in mb.consultar(q, limite=10)[0]]
                    except Exception:  # noqa: BLE001
                        return []
                enc = Encaminhamento(c_w, contexto.diario, registro, Interceptador(c_w, contexto.diario, esc, metabusca=buscar_links,
                                                                                  ia=ia if ia.disponivel() else None), rede)
                return enc.andar(orcamento, livros=parte)[0]
            finally:
                c_w.close()
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=n) as pool:
            partes = [livros[i::n] for i in range(n)]
            return [a for r in pool.map(trabalhador, partes) for a in r]
    finally:
        con.close()


def no_espiao(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem: o Espião — o Cérebro decide as missões (na ociosidade e o mínimo garantido) e ele age."""
    if not (Path(parametros.get("dados", "dados")) / "biblioteca.db").exists():
        return []
    from .pilotos_permanentes import ATIVO, alarmar_invalidas, entregas
    if ATIVO.is_set():                                            # os voos permanentes: o nó entrega o que eles trouxeram
        saida = entregas("espiao")                              # N-01 (25/11/2026): sempre dicionários
        alarmar_invalidas(contexto, "espiao")
        return saida
    from .fila import fila_do_sistema
    from .pilotos import missoes
    dados, con, escada, registro = _contexto_pilotos(parametros, contexto)
    try:
        ociosidade = not fila_do_sistema(dados, Path(parametros.get("config", "config")))["motores_devidos"]
        do_espiao, _ = missoes(dados, con, escada, ociosidade, float(parametros.get("orcamento_pilotos_s", 180)), diario=contexto.diario)
        enc = Encaminhamento(con, contexto.diario, registro, None)
        return [enc._entregar(a, "espiao") for a in do_espiao]
    finally:
        con.close()


def no_originais(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem: a vigilância dos sites originais dos livros (o mapa do site, pelo motor de cada livro)."""
    if not (Path(parametros.get("dados", "dados")) / "biblioteca.db").exists():
        return []
    from .originais import vigiar
    dados, con, escada, registro = _contexto_pilotos(parametros, contexto)
    import time
    t0 = time.monotonic()
    teto = float(parametros.get("teto_originais_s", 300))      # 23/11/2026 (C-06): o nó inteiro com teto (uma passagem ficou 2 h 55 aqui)
    tempos: dict[str, float] = {}
    try:
        dos_originais, conta = vigiar(con, registro, float(parametros.get("orcamento_originais_s", 120)), contexto.diario)
        tempos["vigilia_s"] = round(time.monotonic() - t0, 1)
        print(f"  originais — os sites: {conta}", flush=True)       # 22/12/2026: quantos sites, quantos em dia e quantos faltam
        enc = Encaminhamento(con, contexto.diario, registro, None)
        saida = []
        from ..cartorio.leis import acompanhar  # C-21: o andamento das leis, pela mesma escada

        def _ler_lei(u: str) -> str | None:
            r = escada.buscar(u)
            return r.conteudo.decode("utf-8", errors="replace") if r is not None else None
        t_leis = time.monotonic()
        try:
            resta = teto - (t_leis - t0)
            leis = acompanhar(con, contexto.diario, _ler_lei, orcamento_s=min(120.0, resta), so_na_hora=True, normas=".") if resta > 5 else {"conferidas": 0}
            # 23/11/2026 (C-09): o resultado das leis vai ao registro da execução, NÃO à saída do nó — a saída vai à
            # Pertinência, que só recebe achados (o item {"leis": …}, sem id, derrubou o decidir_rede em 21/11)
            if leis.get("conferidas") or leis.get("adiadas"):
                print(f"  originais — as leis: {leis}", flush=True)
        except Exception as e:  # noqa: BLE001 — o acompanhamento das leis nunca derruba a vigília dos originais
            print(f"  originais — as leis: {type(e).__name__}: {str(e)[:120]}", flush=True)
        tempos["leis_s"] = round(time.monotonic() - t_leis, 1)
        for a in dos_originais:                       # C-01: cada entrega isolada — uma com defeito não derruba as outras
            try:
                saida.append(enc._entregar(a, a.motor))
            except Exception as e:  # noqa: BLE001
                msg = f"entrega do original {a.link_divulgacao}: {type(e).__name__}: {str(e)[:160]}"
                contexto.diario.emitir("alarme.aberto", "originais", {"gravidade": "media", "modulo": "originais", "aberto_em": agora(), "mensagem": msg})
        tempos["entregas_s"] = round(time.monotonic() - t0 - tempos["vigilia_s"] - tempos["leis_s"], 1)
        tempos["total_s"] = round(time.monotonic() - t0, 1)
        print(f"  originais — o tempo de cada parte: {tempos}" + (" (passou do teto)" if tempos["total_s"] > teto else ""), flush=True)   # C-06
        return saida
    finally:
        con.close()


def _confirmar(piloto: str):
    def confirmar() -> None:
        from .pilotos_permanentes import confirmar_entregas
        confirmar_entregas(piloto)
    return confirmar


# N-01 (25/11/2026): o executor chama isto depois de gravar o passo como concluído — só então a entrega sai do disco
no_encaminhar.confirmar = _confirmar("interceptador")   # type: ignore[attr-defined]
no_espiao.confirmar = _confirmar("espiao")              # type: ignore[attr-defined]
