"""A escada de acesso: do degrau mais leve ao mais forte, aprendendo por domínio qual degrau funciona.

- Bloqueio reconhecido: 401, 403, 407, 429, 451, 503 com desafio, página de captcha ou de desafio do provedor, e
  página HTML quase vazia. Bloqueio sobe de degrau; erro passageiro (rede, 5xx) repete no mesmo degrau, com espera.
- Sem travas para robôs (titular, 22/10): o robots é só informação; a espera que ele pede vira o intervalo do domínio.
- O intervalo mínimo entre pedidos ao mesmo domínio é respeitado.
- Os degraus pesados (navegadores) só começam com a permissão do governador de carga.
- Cada domínio aprende o degrau que funciona; o próximo pedido começa por ele (evento dominio.aprendido).
"""
from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol
from urllib.parse import urlsplit

from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from ...base.nucleo.eventos import Diario, agora

# 26/12/2026: a página de espera do site («One moment, please...», «Checking your browser...») chega com status 200 e passava por leitura
# boa: o título dela virou o título de 3 livros. Vale só o título da aba, para o texto de uma página comum nunca casar
TITULO_DE_ESPERA = re.compile(rb"(?i)<title[^>]*>\s*(?:one moment, please|checking your browser|just a moment)\b")
STATUS_BLOQUEIO = {401, 403, 407, 429, 451}
SINAIS_BLOQUEIO = re.compile(rb"(?i)captcha|cf-chl|challenge-platform(?!/scripts/jsd)|just a moment\.\.\.|access denied|acesso negado|attention required|"
                             rb"are you a robot|verify you are human|ddos-guard|incapsula|perimeterx|datadome|checking your browser|"
                             rb"request could not be satisfied|requested url was rejected|you have been blocked|pardon our interruption|unusual traffic")
# 25/12/2026: a palavra só não basta. O formulário com «reCAPTCHA», o aviso de cookies e o programa que o Cloudflare põe nas páginas boas faziam a
# página inteira passar por desafio em todos os degraus, até no do computador da titular (duas prefeituras, com 7 e 8 mil letras de texto). A página
# de desafio não tem o que ler: a mais longa das conhecidas não chega a 900 letras
LETRAS_DE_PAGINA = 1500


@dataclass
class Resposta:
    url: str
    status: int
    conteudo: bytes
    tipo: str = ""
    degrau: str = ""
    copia_arquivada: bool = False
    alertas: list[str] = field(default_factory=list)


class Bloqueado(Exception):
    """O site recusou este degrau (subir de degrau)."""


class Passageiro(Exception):
    """Erro passageiro (rede, 5xx, tempo esgotado): repetir no mesmo degrau, com espera."""


class Indisponivel(Exception):
    """O degrau não está instalado ou ligado nesta máquina (pular)."""


class Pendente(Exception):
    """O pedido foi entregue a outro executor (o computador da titular) e a resposta virá depois."""


class Degrau(Protocol):
    nome: str
    pesado: bool

    def buscar(self, url: str, tempo_limite: float) -> Resposta: ...


def dominio(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def _letras_visiveis(html: bytes, dados: bool) -> int:
    """Quanto a página tem para ler (em bytes), sem o código e sem o título da aba; com `dados`, os blocos de JSON também contam."""
    from selectolax.lexbor import LexborHTMLParser
    arvore = LexborHTMLParser(html.decode("utf-8", errors="replace"))
    texto = " ".join(no.text() or "" for no in arvore.css('script[type="application/json"], script[type="application/ld+json"]')) if dados else ""
    for no in arvore.css("script, style, noscript"):
        no.decompose()
    return len("".join(f"{texto} {arvore.body.text(separator=' ') if arvore.body else ''}".split()).encode())


def avaliar(r: Resposta, dados: bool = True) -> None:
    """Levanta Bloqueado ou Passageiro conforme a resposta; nada, se a resposta serve. dados=False: quem pede lê o texto e os links, e os
    blocos de JSON da página não contam como conteúdo."""
    if r.status in STATUS_BLOQUEIO:
        raise Bloqueado(f"status {r.status}")
    if r.status == 503 and SINAIS_BLOQUEIO.search(r.conteudo[:20000]):
        raise Bloqueado("503 com desafio")
    if r.status >= 500:
        raise Passageiro(f"status {r.status}")
    if r.status in (404, 410):                  # a página não existe: nenhum degrau muda isso (lição do Diário de Goiás, 23/10)
        raise Indisponivel(f"status {r.status}: a página não existe")
    if r.status >= 400:
        raise Bloqueado(f"status {r.status}")
    if TITULO_DE_ESPERA.search(r.conteudo[:20000]):
        raise Bloqueado("página de espera do site (o desafio do navegador)")
    amostra = r.conteudo[:20000]
    # 14/11/2026 (R55, C2): a resposta JSON (a busca do SearXNG próprio, as APIs) é dado — a palavra «captcha» no texto de um
    # resultado não é página de desafio (o «Bloqueado» falso cegava o Espião); a página de desafio é HTML
    eh_json = "json" in (r.tipo or "").lower() or amostra.lstrip()[:1] in (b"{", b"[")
    if not eh_json and SINAIS_BLOQUEIO.search(amostra) and len(r.conteudo) < 200_000 and _letras_visiveis(r.conteudo, dados) < LETRAS_DE_PAGINA:
        raise Bloqueado("página de desafio ou captcha")
    # o código executável não conta como conteúdo; os blocos de DADOS (JSON, JSON-LD) contam (lição do DOU, 22/10). 24/12/2026: o título
    # da aba e o miolo dos atributos também não: a casca do site em JavaScript passava por página, e a fonte ficava «sem mudança»
    eh_html = "html" in r.tipo or amostra.lstrip()[:15].lower().startswith((b"<!doctype", b"<html"))
    if eh_html and _letras_visiveis(r.conteudo, dados) < 40:
        raise Bloqueado("página HTML quase vazia (provável bloqueio ou conteúdo só com JavaScript)")


# 29/10/2026: a identidade canônica dos degraus (o código no início do nome): 1 API, 2 leve, P ponte BR (10), 3 Lightpanda,
# 4 Patchright, 5 Camoufox, 6 Wayback, 7 Tor, 8 leitor público, 9 computador da titular; a ordem é a da escada completa
NOMES_CANONICOS = {1: "API", 2: "requisição leve", 10: "ponte BR", 3: "Lightpanda", 4: "Patchright", 5: "Camoufox", 6: "Wayback",
                   7: "Tor", 8: "leitor público", 9: "computador da titular"}
ORDEM_CANONICA = [1, 2, 10, 3, 4, 5, 6, 7, 8, 9]


TEMPO_LEVE_S = 12.0     # a espera de cada degrau na leitura leve (o mapa de um site é um arquivo pequeno)


def servico_local(url: str) -> bool:
    """O serviço da própria máquina (o SearXNG do fluxo: ELDORADO_SEARXNG, ou o padrão 127.0.0.1:8888): só os degraus
    diretos. Pelo ENDEREÇO com a porta (um servidor local qualquer, como o dos testes, sobe a escada normalmente)."""
    import os

    alvo = {urlsplit(os.environ.get("ELDORADO_SEARXNG") or "").netloc, "127.0.0.1:8888", "localhost:8888"} - {""}
    return urlsplit(url).netloc.lower() in alvo


def codigo(degrau) -> int | None:
    prefixo = str(getattr(degrau, "nome", "")).split("·")[0].strip()
    return 10 if prefixo == "P" else (int(prefixo) if prefixo.isdigit() else None)


def ler_aprendido(dados) -> dict[str, int]:
    """O que a escada já aprendeu (o Cérebro: a tabela dominio), domínio → código canônico do degrau."""
    import sqlite3
    from pathlib import Path

    arq = Path(dados) / "cerebro.db"
    if not arq.exists():
        return {}
    try:
        c = sqlite3.connect(f"file:{arq}?mode=ro", uri=True)
        try:
            return {d: int(g) for d, g in c.execute("SELECT dominio, degrau_que_funciona FROM dominio WHERE degrau_que_funciona IS NOT NULL")}
        finally:
            c.close()
    except sqlite3.Error:
        return {}


# 11/11/2026 (reanálise da Sala): o domínio que terminou a escada inteira «pendente no computador local» era subido de novo,
# degrau por degrau, a cada fonte e a cada acionamento. No site que só abre no Brasil cada degrau esgota o tempo (2 tentativas
# de 30 s): ~7 min por fonte. O motor das prefeituras gastava os 20 min do acionamento em 3 fontes de Luziânia, parava sem ler
# nenhuma, e a Regência o acionava de novo na passagem seguinte («continua o trabalho do dia»): 26 de 30 acionamentos em
# 10/11 (9,2 h do dia), e a passagem em mais de 20 min. Agora a escada lembra a hora em que o domínio terminou pendente:
# por RESUBIR_PENDENTE_H horas, o pedido vai direto ao degrau do computador da titular (a resposta chegou? é lida; não chegou?
# pendente, em milissegundos). Passado o prazo, a escada inteira é tentada de novo (o site pode ter voltado a abrir) — o
# computador da titular continua sem ser o ponto de partida permanente (29/10/2026). O acionamento à mão sobe sempre.
RESUBIR_PENDENTE_H = 168.0   # 14/11/2026 (R56, S5): a escada inteira, para o site de coleta local, uma vez por semana (eram 6 h)
# 24/12/2026 (COL-6): o site conhecido (um degrau já o leu) não é de coleta local por falhar um dia: 26 vezes em 40 dias ele ficou uma
# semana sem leitura e abriu na primeira nova tentativa. É uma falha, a escada inteira volta no dia seguinte, e só a segunda o põe na espera
# de uma semana; até lá ele guarda o degrau aprendido. O da lista da ponte já tem uma tentativa por leitura, pela ponte: fica como estava
RESUBIR_NO_DIA_SEGUINTE_H = 20.0



def na_lista_da_ponte(url: str) -> bool:
    """17/11/2026 (C-09): o domínio está na lista da ponte BR (config/ponte_dominios.txt e config/ponte_base.txt)."""
    from urllib.parse import urlsplit

    from .ponte_br import dominios_da_ponte
    h = (urlsplit(url).hostname or "").lower()
    return any(h == d or h.endswith("." + d) for d in dominios_da_ponte())

def ler_pendentes(dados) -> dict[str, float]:
    """Os domínios que terminaram a escada pendentes no computador da titular (o Cérebro: a tabela dominio), domínio → a
    hora da última subida inteira (segundos desde a época)."""
    import sqlite3
    from datetime import datetime
    from pathlib import Path

    arq = Path(dados) / "cerebro.db"
    if not arq.exists():
        return {}
    saida: dict[str, float] = {}
    try:
        c = sqlite3.connect(f"file:{arq}?mode=ro", uri=True)
        try:
            for d, quando in c.execute("SELECT dominio, ultimo_bloqueio FROM dominio WHERE exige_local = 1 AND ultimo_bloqueio IS NOT NULL"):
                try:
                    saida[d] = datetime.fromisoformat(str(quando)).timestamp()
                except ValueError:
                    continue
        finally:
            c.close()
    except sqlite3.Error:
        return {}
    return saida


class Escada:
    def __init__(self, degraus: list[Degrau], diario: Diario | None = None, governador=None, intervalo_padrao: float = 1.0,
                 tentativas: int = 2, aprendido: dict[str, int] | None = None, tempo_limite: float = 30.0, dormir=time.sleep):
        self.degraus, self.diario, self.governador = degraus, diario, governador
        self.intervalo_padrao, self.tentativas, self.tempo_limite, self.dormir = intervalo_padrao, tentativas, tempo_limite, dormir
        self.aprendido: dict[str, int] = dict(aprendido or {})       # domínio → índice do degrau que funcionou
        self.ultimo_degrau: str | None = None
        self.intervalos: dict[str, float] = {}
        self._ultimo: dict[str, float] = {}
        self._trava = threading.Lock()
        self.bloqueios: dict[str, int] = {}
        self.pendente_desde: dict[str, float] = {}                  # 11/11/2026: domínio → a hora da última subida que terminou pendente
        self.relogio = time.time

    def definir_intervalo(self, dom: str, segundos: float) -> None:
        self.intervalos[dom] = max(self.intervalos.get(dom, 0.0), segundos)

    def _esperar(self, dom: str) -> None:
        with self._trava:
            falta = self._ultimo.get(dom, 0.0) + self.intervalos.get(dom, self.intervalo_padrao) - time.monotonic()
            if falta > 0:
                self.dormir(falta)
            self._ultimo[dom] = time.monotonic()

    def buscar(self, url: str, corpo: dict[str, str] | None = None, leves: bool = False,
               serve: Callable[[Resposta], bool] | None = None, sessao: bool = False, mapa: bool = False) -> Resposta:
        """corpo: os campos de um formulário (POST); sessao: a página que abre a sessão dele. Os dois vão só pela API, a única que envia
        formulário e guarda a sessão entre um pedido e outro (24/12/2026: o MPT-GO aprendeu a ponte, e a lista passou a vir vazia).
        serve (24/12/2026, o Diário Oficial da União): diz se a resposta traz os dados que a fonte lê. Por 26 dias a ponte, o degrau
        aprendido, respondeu 404 ou a página inicial do site, e nenhum outro degrau teve a vez. A resposta que não serve passa ao
        degrau seguinte, inclusive aos que o aprendizado pulou; se algum deles abriu o site, o computador da titular não é pedido.
        mapa (24/12/2026, a segunda etapa de cada local): o robots, o mapa do site ou o feed, pedidos depois da página. Vão pelo degrau
        que já abre o site e pelos simples, sem subir aos outros e sem pedir ao computador da titular: o arquivo que falta não diz que o
        site não abre, e marcava o domínio como coleta local (as fontes dele ficavam uma semana sem leitura).
        leves (22/12/2026, a volta aos sites oficiais): só a API, a requisição leve e a ponte BR — ou o degrau que o domínio já
        aprendeu —, uma tentativa de TEMPO_LEVE_S cada, sem pedir ao computador da titular. Um site fora do ar subia a escada
        inteira por um único mapa e gastava sozinho os 120 s da volta."""
        dom = dominio(url)
        if not dom:                                             # 24/12/2026 (COL-8): o link pela metade («/go/v1/…») que a busca devolve
            raise Indisponivel(f"endereço sem o site: {url[:80]}")
        inicio = self.aprendido.get(dom, 0)
        motivos: list[str] = []
        # 29/10/2026: o serviço da própria máquina (o SearXNG em 127.0.0.1) não sobe a escada: só os degraus diretos (a
        # escada levava o SearXNG ao computador da titular, que responde "pendente", e o Espião voltava vazio)
        limite = len(self.degraus)
        if servico_local(url):
            inicio, limite = 0, sum(1 for d in self.degraus if codigo(d) in (1, 2)) or 1
        ordem = list(range(inicio, limite))
        # 05/11/2026 (titular: a ponte BR no canivete de todo motor): o domínio que aprendeu um degrau depois da ponte (os
        # navegadores, a cópia arquivada) começava por ele e nunca tentava a ponte — ela é tentada antes
        ponte = next((j for j, d in enumerate(self.degraus[:limite]) if str(getattr(d, "nome", "")).startswith("P ·")), None)
        if ponte is not None and ponte < inicio:
            ordem.insert(0, ponte)
        # 11/11/2026: o domínio que terminou pendente há pouco vai direto ao degrau do computador da titular (ver RESUBIR_PENDENTE_H)
        import os
        local = next((j for j, d in enumerate(self.degraus[:limite]) if codigo(d) == 9), None)
        desde = self.pendente_desde.get(dom)
        conhecido = local is not None and self.aprendido.get(dom, local) != local and not na_lista_da_ponte(url)
        espera_h = RESUBIR_NO_DIA_SEGUINTE_H if conhecido else RESUBIR_PENDENTE_H
        atalho = (local is not None and desde is not None and corpo is None and 0 <= self.relogio() - desde < espera_h * 3600
                  and os.environ.get("ELDORADO_FORCAR") != "1" and not servico_local(url))
        if atalho:
            # 17/11/2026 (C-09): o domínio pendente que está na lista da ponte tenta a ponte antes do degrau local (o atalho
            # reduzia a escada ao computador da titular e a ponte nunca era tentada: 64 domínios da lista entre os 187 pendentes)
            ordem = [ponte, local] if ponte is not None and na_lista_da_ponte(url) else [local]
        if leves:
            simples = [i for i in range(limite) if codigo(self.degraus[i]) in (1, 2, 10)]
            ordem = simples if inicio in simples or inicio >= limite or codigo(self.degraus[inicio]) == 9 else [inicio]
            atalho = False
        if mapa:
            ordem = [i for i in ordem if i != local and (i == inicio or codigo(self.degraus[i]) in (1, 2, 10))]
        if corpo is not None or sessao:
            ordem = [i for i in range(limite) if codigo(self.degraus[i]) == 1]
        if serve is not None and not atalho and inicio in ordem:
            k = ordem.index(inicio) + 1
            ordem = ordem[:k] + [i for i in range(inicio) if i not in ordem] + ordem[k:]
        if conhecido and not atalho and local in ordem:
            # 24/12/2026 (COL-6): os degraus que o aprendizado pulou têm a vez antes da cópia arquivada e do computador da titular. Quem
            # tinha aprendido a cópia num dia ruim ia dela ao computador da titular sem que nada fosse pedido ao próprio site
            k = next(n for n, i in enumerate(ordem) if i == local or (codigo(self.degraus[i]) == 6 and i != inicio))
            ordem = ordem[:k] + [i for i in range(inicio) if i not in ordem] + ordem[k:]
        # 25/12/2026: a cópia arquivada não é o site, é o que ele era. Quem a aprendeu num dia ruim passava a lê-la todo dia, sem que nada fosse
        # pedido ao site, que já tinha voltado (a Fundação Grupo Volkswagen, a Avina, o CJRF). Os degraus simples pedem o site antes dela
        antes_da_copia: list[int] = []
        if corpo is None and not sessao and not atalho and inicio in ordem and codigo(self.degraus[inicio]) == 6:
            antes_da_copia = [i for i in range(inicio) if codigo(self.degraus[i]) in (1, 2, 10)]
            ordem = antes_da_copia + [i for i in ordem if i not in antes_da_copia]
        abriu = False
        for i in ordem:
            rapido = leves or i in antes_da_copia
            tentativas, tempo_limite = (1, min(self.tempo_limite, TEMPO_LEVE_S)) if rapido else (self.tentativas, self.tempo_limite)
            if abriu and i == local:
                break
            d = self.degraus[i]
            if d.pesado and self.governador is not None and not self.governador.pode_iniciar(f"degrau:{d.nome}", "pesado"):
                motivos.append(f"{d.nome}: adiado pelo governador")
                continue
            try:
                for tentativa in Retrying(stop=stop_after_attempt(tentativas), retry=retry_if_exception_type(Passageiro),
                                          wait=wait_exponential(multiplier=0.5, max=8), sleep=self.dormir, reraise=True):
                    with tentativa:
                        self._esperar(dom)
                        r = d.buscar(url, tempo_limite, corpo=corpo) if corpo is not None else d.buscar(url, tempo_limite)
                        avaliar(r, dados=serve is not None)
                if serve is not None and not serve(r):
                    abriu = True
                    raise Bloqueado("respondeu sem os dados que a fonte lê")
            except Bloqueado as e:
                self.bloqueios[dom] = self.bloqueios.get(dom, 0) + 1
                motivos.append(f"{d.nome}: bloqueado ({e})")
                continue
            except Indisponivel as e:
                if "não existe" in str(e):              # sem subir degraus e sem aprender nada sobre o domínio
                    if serve is None:
                        raise Indisponivel(f"{dom}: {e}") from e
                    abriu = True
                motivos.append(f"{d.nome}: indisponivel ({e})")
                continue
            except Passageiro as e:
                motivos.append(f"{d.nome}: passageiro ({e})")
                continue
            except TypeError as e:                                  # o degrau não faz POST
                if corpo is None:
                    raise
                motivos.append(f"{d.nome}: não faz POST ({str(e)[:60]})")
                continue
            except Pendente as e:
                # 29/10/2026: "pendente" não é sucesso: registra que o domínio exigiu o computador da titular, mas NÃO como o
                # degrau por onde começar (antes, uma única falha mandava o domínio para sempre ao "pendente")
                if atalho:                                          # 11/11/2026: sem subir a escada de novo (e sem renovar a hora)
                    from datetime import datetime, timezone
                    quando = datetime.fromtimestamp(desde, timezone.utc).strftime("%d/%m %H:%M UTC")
                    if conhecido:
                        raise Bloqueado(f"{dom}: nenhum degrau conseguiu em {quando}; a escada volta a ser tentada {espera_h:.0f} h depois") from e
                    raise Pendente(f"{e} — pedido já entregue: a escada inteira terminou pendente em {quando} e volta a ser "
                                   f"tentada {espera_h:.0f} h depois") from e
                primeira = conhecido and (desde is None or self.relogio() - desde < espera_h * 3600)
                if not primeira:
                    self.aprendido.pop(dom, None)
                self.pendente_desde[dom] = self.relogio()
                self._registrar_exige_local(dom)
                if primeira:
                    break
                # 05/11/2026 (R45): a pendência leva o motivo de cada degrau que falhou antes (antes só «pendente»)
                raise Pendente(f"{e} — antes: {'; '.join(motivos)}" if motivos else str(e)) from e   # 14/11: sem o corte (os últimos degraus somiam)
            r.degrau = d.nome
            self.ultimo_degrau = d.nome                         # o degrau que serviu a última leitura (vai para o livro)
            r.alertas = motivos + r.alertas
            # 11/11/2026: o domínio respondeu: deixa de ser pendente (24/12/2026: também no Cérebro, quando volta pelo mesmo degrau)
            if self.pendente_desde.pop(dom, None) is not None or self.aprendido.get(dom) != i:
                self._aprender(dom, i)
            return r
        raise Bloqueado(f"{dom}: nenhum degrau conseguiu ({'; '.join(motivos)})")

    def semear(self, memoria: dict[str, int]) -> int:
        """29/10/2026: a memória do que já foi aprendido (domínio → código canônico do degrau), convertida para a posição
        nesta escada; o próximo pedido ao domínio começa pelo degrau que funcionou (antes recomeçava do primeiro)."""
        pos = {codigo(d): j for j, d in enumerate(self.degraus)}
        n = 0
        for dom, cod in memoria.items():
            if cod == 9:                             # 29/10/2026: o computador da titular nunca é o ponto de partida
                continue
            if cod in pos and dom not in self.aprendido:
                self.aprendido[dom] = pos[cod]
                n += 1
        return n

    def semear_pendentes(self, memoria: dict[str, float]) -> int:
        """11/11/2026: a memória dos domínios que terminaram pendentes no computador da titular (domínio → a hora da última
        subida inteira); vale a mais recente."""
        n = 0
        for dom, quando in memoria.items():
            if quando > self.pendente_desde.get(dom, 0.0):
                self.pendente_desde[dom] = float(quando)
                n += 1
        return n

    def degrau_maximo(self) -> int | None:
        """O código canônico do degrau mais alto que esta escada precisou usar (para a Sala: o Camoufox está em uso?)."""
        # 17/11/2026 (C-12): só os degraus usados nesta execução — o aprendido traz os domínios semeados da memória (5.656 de
        # 5.816 execuções marcavam «Wayback» sem o ter usado)
        usados = [codigo(self.degraus[i]) for i in getattr(self, "_usados", set()) if 0 <= i < len(self.degraus)]
        usados = [u for u in usados if u is not None]
        return max(usados, key=ORDEM_CANONICA.index) if usados else None

    def _registrar_exige_local(self, dom: str) -> None:
        if self.diario:
            i = self.aprendido.get(dom)
            self.diario.emitir("dominio.aprendido", "escada", {"dominio": dom, "degrau_que_funciona": None if i is None else codigo(self.degraus[i]),
                                                                 "bloqueios": self.bloqueios.get(dom, 0), "exige_local": 1, "ultimo_bloqueio": agora()})

    def _aprender(self, dom: str, i: int, exige_local: bool = False) -> None:
        self.aprendido[dom] = i
        if not hasattr(self, "_usados"):
            self._usados: set[int] = set()
        self._usados.add(i)                       # C-12: os degraus usados NESTA execução
        if self.diario:
            # 29/10/2026: grava o CÓDIGO canônico do degrau (cada escada tem a sua lista; a posição não serve a outra)
            dados = {"dominio": dom, "degrau_que_funciona": codigo(self.degraus[i]) if 0 <= i < len(self.degraus) else i,
                     "bloqueios": self.bloqueios.get(dom, 0), "exige_local": int(exige_local),
                     "ultimo_bloqueio": agora() if self.bloqueios.get(dom) else None}
            self.diario.emitir("dominio.aprendido", "escada", dados)


def ler_robots(escada: Escada, url: str, buscar_texto) -> dict[str, Any]:
    """Lê o robots.txt como informação: a espera pedida vira o intervalo do domínio; nada é bloqueado."""
    from protego import Protego
    base = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
    try:
        texto = buscar_texto(f"{base}/robots.txt")
    except Exception:  # noqa: BLE001 — sem robots, segue com o intervalo padrão (é só informação)
        return {"lido": False}
    rp = Protego.parse(texto)
    espera = rp.crawl_delay("Eldorado") or rp.crawl_delay("*")
    if espera:
        escada.definir_intervalo(dominio(url), float(espera))
    return {"lido": True, "espera": espera, "robots_proibiria": not rp.can_fetch(url, "Eldorado")}
