"""Forma 1: a metabusca, o canivete de busca: SearXNG (serviço próprio), o DDGS (Yahoo, Brave, DuckDuckGo e, por último, todos
os buscadores dele de uma vez), o Marginalia, o Querido Diário e o PNCP; os resultados se somam.

24/12/2026 (parecer dos motores, 16.508 buscas de dezembro): na versão usada do ddgs o Bing está desativado, e pedir o Bing era
pedir todos de uma vez com o nome errado; o Google e o Mojeek não trouxeram uma pista. A busca que volta vazia («No results
found») conta como vazia, sem descanso; o descanso é só da rota que falhou. O SearXNG diz, a cada busca, quais buscadores não
responderam.

Rota que falha ou bate no limite DESCANSA (o "descanso dos buscadores" do Espião do Eldorado0) e a próxima assume.
O SearXNG e o Marginalia passam pela escada de acesso; o ddgs é uma biblioteca de metabusca com o seu próprio cliente
(extra 'metabusca'), por isso é a rota do meio, não a principal.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

from .pistas import Buscar, Pista


@dataclass
class Metabusca:
    buscar: Buscar
    searxng: str | None = None                     # o serviço próprio (ex.: http://localhost:8888)

    def __post_init__(self):
        import os
        self.searxng = self.searxng or os.environ.get("ELDORADO_SEARXNG")   # o SearXNG do próprio fluxo (scripts/instalar.sh)
    marginalia: str | None = "https://api.marginalia.nu/public"
    usar_ddgs: bool = True
    # 14/11/2026 (R55, C4): as rotas temáticas (PNCP, Querido Diário) são dos motores e do Interceptador; o Espião busca na
    # internet o que os motores não alcançam — com tematicas=False ele não as chama (a rota do PNCP era a mais usada)
    tematicas: bool = True
    descanso_s: int = 3600
    _descansando: dict[str, float] = field(default_factory=dict)
    _falhas: dict[str, int] = field(default_factory=dict)
    _sem_resposta: str = ""                        # os buscadores que o SearXNG disse não terem respondido na última busca
    relogio: callable = time.monotonic

    def _livre(self, rota: str) -> bool:
        return self.relogio() >= self._descansando.get(rota, 0)

    def _descansar(self, rota: str) -> None:
        # 28/10/2026: o descanso curto e crescente (2, 4, 8… até 60 min); antes, uma falha passageira tirava a rota do ar
        # por 1 hora e, ao fim do dia, só o SearXNG respondia. O SearXNG (o serviço próprio) descansa no máximo 1 minuto.
        n = self._falhas.get(rota, 0) + 1
        self._falhas[rota] = n
        espera = 60 if rota == "searxng" else min(self.descanso_s, 120 * 2 ** (n - 1))
        self._descansando[rota] = self.relogio() + espera

    # o canivete de busca (titular, 25/10/2026: o Espião e o Interceptador dependiam do DuckDuckGo): rotas independentes,
    # cada uma descansa sozinha quando falha; os resultados de várias rotas se SOMAM (sem repetir links) até o limite
    MOTORES_DDGS = ("yahoo", "brave", "duckduckgo", "auto")

    def rotas(self, termos: str) -> list[tuple[str, Any]]:
        r = [("searxng", self._searxng)]
        r += [(f"ddgs-{b}", (lambda t, lim, b=b: self._ddgs(t, lim, b))) for b in self.MOTORES_DDGS]
        r.append(("marginalia", self._marginalia))
        if self.tematicas and "site:" not in termos:    # as rotas temáticas de editais (não aceitam a restrição a um site)
            r += [("querido-diario", self._querido_diario), ("pncp", self._pncp)]
        return r

    def consultar(self, termos: str, limite: int = 20) -> tuple[list[Pista], list[str]]:
        """As pistas (somadas de várias rotas, sem repetir links) e o relatório de cada rota tentada."""
        relato: list[str] = []
        vistas: dict[str, Pista] = {}
        for rota, fn in self.rotas(termos):
            if len(vistas) >= limite:
                break
            if not self._livre(rota):
                relato.append(f"{rota}: descansando")
                continue
            try:
                pistas = fn(termos, limite)
            except _Desligada as e:
                relato.append(f"{rota}: {e}")
                continue
            except Exception as e:  # noqa: BLE001 — falha ou limite: a rota descansa e a próxima assume (registrado)
                if type(e).__name__ == "Pendente":           # a resposta "tente de novo" não é falha: não descansa
                    relato.append(f"{rota}: pendente, tenta na próxima")
                    continue
                self._descansar(rota)
                # 17/11/2026 (C-05): a mensagem do erro também (só o tipo não deixava confirmar a causa)
                msg = re.sub(r"[\s;]+", " ", str(e))[:90]
                relato.append(f"{rota}: falhou ({type(e).__name__}: {msg}); descansa {int(self._descansando[rota] - self.relogio()) // 60} min")
                continue
            self._falhas.pop(rota, None)                         # respondeu: o descanso volta ao começo
            # 24/12/2026: o Brave, desde 07/12, devolve endereço relativo («/…»), que não abre: a pista sem endereço não conta,
            # senão enche o limite e a rota seguinte nem é consultada; o relato guarda um exemplo, para a manutenção
            soltas = [p.link for p in pistas if not p.link.startswith("http")]
            pistas = [p for p in pistas if p.link.startswith("http")]
            novas = 0
            for p in pistas:
                k = p.link.split("#")[0].rstrip("/")
                if k not in vistas:
                    vistas[k] = p
                    novas += 1
            mudos = self._sem_resposta if rota == "searxng" else ""
            relato.append(f"{rota}: {len(pistas)} pista(s), {novas} nova(s)" + (f"; {len(soltas)} sem endereço (ex.: {soltas[0][:60]})" if soltas else "")
                          + (f"; sem resposta de {mudos}" if mudos else ""))
        return list(vistas.values())[:limite], relato

    def _searxng(self, termos: str, limite: int) -> list[Pista]:
        if not self.searxng:
            raise _Desligada("serviço próprio não configurado")
        d = json.loads(self.buscar(f"{self.searxng.rstrip('/')}/search?q={quote(termos)}&format=json&language=pt-BR").conteudo)
        self._sem_resposta = ", ".join(" ".join(str(x) for x in (m if isinstance(m, list) else [m]))[:60] for m in d.get("unresponsive_engines") or [])
        return [Pista(titulo=r.get("title", ""), link=r["url"], origem="metabusca (SearXNG)", resumo=r.get("content"), data=r.get("publishedDate"))
                for r in d.get("results", []) if r.get("url")]

    def _ddgs(self, termos: str, limite: int, motor: str = "auto") -> list[Pista]:
        if not self.usar_ddgs:
            raise _Desligada("desligado")
        try:
            from ddgs import DDGS
        except ImportError as e:
            raise _Desligada("não instalado (extra 'metabusca')") from e
        try:
            achados = DDGS().text(termos, region="br-pt", max_results=limite, backend=motor)
        except Exception as e:  # noqa: BLE001 — o ddgs avisa a busca vazia com a mesma exceção das falhas: só ela vira zero pistas
            if "no results" in str(e).lower():
                return []
            raise
        return [Pista(titulo=r.get("title", ""), link=r["href"], origem=f"metabusca ({motor})", resumo=r.get("body"))
                for r in achados or [] if r.get("href")]

    def _querido_diario(self, termos: str, limite: int) -> list[Pista]:
        """O texto integral dos diários oficiais municipais (a API do Querido Diário)."""
        d = json.loads(self.buscar(f"https://queridodiario.ok.org.br/api/gazettes?querystring={quote(termos)}&size={min(limite, 10)}"
                                   "&excerpt_size=400&number_of_excerpts=1&sort_by=descending_date").conteudo)
        return [Pista(titulo=f"Diário oficial de {g.get('territory_name', '')} ({g.get('date', '')})", link=g.get("url") or g.get("txt_url"),
                      origem="metabusca (Querido Diário)", data=g.get("date"), resumo=" ".join(g.get("excerpts") or [])[:600])
                for g in d.get("gazettes", []) if g.get("url") or g.get("txt_url")]

    def _pncp(self, termos: str, limite: int) -> list[Pista]:
        """Os editais públicos com proposta aberta (a busca do PNCP)."""
        d = json.loads(self.buscar(f"https://pncp.gov.br/api/search/?q={quote(termos)}&tipos_documento=edital&ordenacao=-data"
                                   f"&pagina=1&tam_pagina={min(limite, 10)}&status=recebendo_proposta").conteudo)
        return [Pista(titulo=i.get("title") or i.get("description", "")[:120], link="https://pncp.gov.br/app/" + str(i.get("item_url", "")).lstrip("/"),
                      origem="metabusca (PNCP)", data=(i.get("data_publicacao_pncp") or "")[:10] or None, resumo=i.get("description"))
                for i in d.get("items", []) if i.get("item_url")]

    def _marginalia(self, termos: str, limite: int) -> list[Pista]:
        if not self.marginalia:
            raise _Desligada("desligado")
        d = json.loads(self.buscar(f"{self.marginalia.rstrip('/')}/search/{quote(termos)}?count={limite}").conteudo)
        return [Pista(titulo=r.get("title", ""), link=r["url"], origem="metabusca (Marginalia)", resumo=r.get("description"))
                for r in d.get("results", []) if r.get("url")]


# as rotas de busca GERAL (as que contam para a janela do Espião — R55, C5)
ROTAS_GERAIS = ("searxng", "marginalia", *(f"ddgs-{b}" for b in Metabusca.MOTORES_DDGS))


class _Desligada(Exception):
    pass
