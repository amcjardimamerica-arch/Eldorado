"""O aprendizado de cada motor, entregue ao Cérebro (titular, 24/10/2026): NENHUM motor tem banco de dados. O motor só
LÊ o que o Cérebro já aprendeu (cerebro.db, tabelas motor_*, só leitura) e ENTREGA o que aprende como eventos
(motor.entregue, motor.fonte, motor.assinatura, motor.mapa, motor.alvo, motor.retorno), que o gravador registra no banco de
aprendizado do Cérebro, como os achados. Dentro da mesma execução, o que já foi entregue fica em memória (os eventos só são
aplicados no passo seguinte). Nada de livro: as entregas guardam a chave e o id do achado, nunca o achado.

Na cadeia, a Regência dá ao motor o diário da execução. Fora dela (experimentos, testes), a entrega passa pelo mesmo
gravador, na hora, sobre o Cérebro da pasta indicada.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

NAO_ABRIU_DIAS, NAO_ABRIU_MAXIMO = 45, 60        # por quanto tempo a página que não abriu é pedida de novo, e quantas por fonte
OLHADAS_DIAS = 30                                # por quanto tempo se lembra a vez de cada página da busca por cidades
EDITAL_ESPERA_DIAS = 7                           # a página que abriu, com o edital citado fora do ar: a espera dobra (1, 2, 4) até este teto
SEM_RELEITURA = ("subpáginas · ", "alvo · ")     # os lugares que não têm lista para reler: a página que sai da fila deles não volta


def caminho_do_cerebro(dados: str | Path) -> Path:
    """dados/motores (o parâmetro antigo) → dados/cerebro.db; outra pasta → <pasta>/cerebro.db."""
    p = Path(dados)
    if p.suffix == ".db":
        return p
    return (p.parent if p.name == "motores" else p) / "cerebro.db"


SQL_FONTES = """SELECT f.nome, f.leituras, f.sem_mudanca, f.achados,
  (SELECT COUNT(*) FROM motor_retorno r WHERE r.motor = f.motor AND r.fonte = f.nome AND r.decisao = 'aceito') AS aceitos,
  (SELECT COUNT(*) FROM motor_retorno r WHERE r.motor = f.motor AND r.fonte = f.nome AND r.decisao <> 'aceito') AS barrados,
  f.falhas, f.ultimo_erro, f.ultima, f.situacao FROM motor_fonte f WHERE f.motor = ? ORDER BY f.nome"""


class EstadoMotor:
    def __init__(self, cerebro: str | Path, motor: str = "motor", diario=None, especial: bool = False,
                 anteriores: tuple[str, ...] | list[str] = ()):
        # 24/12/2026 (R70): o motor que reúne outros herda a memória deles (o que já foi entregue, as assinaturas, os mapas e as
        # leituras de cada fonte): sem isso, a junção traria de novo tudo o que as fontes já tinham entregue
        self.anteriores = tuple(x for x in dict.fromkeys(anteriores) if x != motor)
        self.caminho, self.motor, self.diario = caminho_do_cerebro(cerebro), motor, diario
        # "já entregue" só vale se o achado EXISTE na Biblioteca (24/10/2026: 199 entregas "fantasmas" de experimentos e
        # ciclos antigos travavam 9 motores; o Mapa da Cultura nunca mais entregava). O destino especial (empresas) não vira achado.
        bib = self.caminho.parent / "biblioteca.db"
        self._bib = sqlite3.connect(f"file:{bib}?mode=ro", uri=True, check_same_thread=False) if (bib.exists() and not especial) else None
        from ...banco.cerebro_db.esquema import abrir  # o esquema existe (as tabelas motor_*); o motor não escreve nele
        abrir(self.caminho).close()
        self.con = sqlite3.connect(f"file:{self.caminho}?mode=ro", uri=True, check_same_thread=False, timeout=60)
        self._entregues: set[str] = set()
        self._assinaturas: dict[str, str] = {}
        self._fontes: dict[str, dict[str, Any]] = {}
        self._mapa: dict[str, set[str]] = {}
        self._retornos: set[str] = set()
        self._entregue_fonte: dict[str, str] = {}
        self._por_ler: dict[str, dict[str, dict[str, Any]]] = {}
        self._paginas: dict[str, dict[str, dict[str, Any]]] = {}
        self._cadernos: dict[str, dict[str, Any]] = {}
        self._de_fora: dict[str, set[str]] = {}
        self._olhadas: dict[str, dict[str, str]] = {}

    # ---- a entrega ao Cérebro ----
    def _entregar(self, tipo: str, dados: dict[str, Any]) -> None:
        dados = {"motor": self.motor, **dados}
        if self.diario is not None:
            self.diario.emitir(tipo, self.motor, dados)
            return
        from ...banco.cerebro_db.esquema import abrir
        from ...base.nucleo.eventos import criar  # fora da cadeia: o mesmo gravador, na hora
        from ...base.nucleo.gravador import Gravador
        con = abrir(self.caminho)
        try:
            vazio = sqlite3.connect(":memory:")
            Gravador({"cerebro": con, "biblioteca": vazio, "especial": vazio}).aplicar([criar(tipo, self.motor, dados)])
        finally:
            con.close()

    def _um(self, sql: str, args: tuple = ()) -> Any:
        r = self.con.execute(sql, (self.motor, *args)).fetchone()
        return r

    def _herdado(self, sql: str, args: tuple = ()) -> Any:
        """A linha do próprio motor ou, sem ela, a do motor que ele reuniu (o parâmetro do motor é o primeiro)."""
        for m in (self.motor, *self.anteriores):
            r = self.con.execute(sql, (m, *args)).fetchone()
            if r is not None:
                return r
        return None

    # ---- assinaturas (vigilância) ----
    def assinatura(self, fonte: str) -> str | None:
        if fonte in self._assinaturas:
            return self._assinaturas[fonte]
        r = self._herdado("SELECT valor FROM motor_assinatura WHERE motor=? AND fonte=?", (fonte,))
        return r[0] if r else None

    def gravar_assinatura(self, fonte: str, valor: str, em: str) -> None:
        self._assinaturas[fonte] = valor
        self._entregar("motor.assinatura", {"fonte": fonte, "valor": valor, "em": em})

    # ---- a rodada de uma fonte grande (24/12/2026): as páginas já lidas e recusadas, até a fonte terminar ----
    @staticmethod
    def _marca_da_pagina(link: str) -> str:
        return hashlib.sha256(link.encode()).hexdigest()[:12]

    def rodada(self, fonte: str) -> set[str]:
        """As páginas (pela marca do endereço) que a rodada aberta desta fonte já leu e recusou; vazia se a fonte terminou."""
        return {x for x in (self.assinatura(f"rodada · {fonte}") or "").split(" ") if x}

    def guardar_rodada(self, fonte: str, marcas: set[str], em: str) -> None:
        self.gravar_assinatura(f"rodada · {fonte}", " ".join(sorted(marcas)), em)

    # ---- o que não abriu (24/12/2026): o endereço que falhou é pedido de novo nos dias seguintes, até abrir ----
    def abrir_fila(self, fonte: str, novos: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """A fila desta leitura (endereço → de que dia é): o que esta leitura vai pedir (novos) e o que ficou das anteriores. O motor
        tira o que abre, e a leitura terminada (leitura()) a grava, se mudou. A cortada pelo tempo não grava: o que abriu sem chegar a
        ser entregue continua na fila."""
        self._por_ler[fonte] = {**novos, **json.loads(self.assinatura(f"por ler · {fonte}") or "{}")}
        return self._por_ler[fonte]

    def abrir_caderno(self, fonte: str) -> dict[str, Any]:
        """02/01/2027: o caderno de edições de um diário numerado (descoberta/edicoes.py): a última vista e as que faltam ler. Como a fila, só é
        gravado com a leitura terminada: a cortada pelo tempo não entregou os atos."""
        self._cadernos[fonte] = json.loads(self.assinatura(f"edições · {fonte}") or "{}")
        return self._cadernos[fonte]

    # ---- a página do achado que não abriu (02/01/2027): não foi lida, logo não foi recusada; é pedida de novo no dia seguinte ----
    def _nao_abriu(self, fonte: str) -> dict[str, dict[str, Any]]:
        if fonte not in self._paginas:
            self._paginas[fonte] = json.loads(self.assinatura(f"não abriu · {fonte}") or "{}")
        return self._paginas[fonte]

    def guardar_nao_abriu(self, fonte: str, pista: Any, motivo: str, hoje: date, edital: str | None = None) -> None:
        """A página entra na fila da fonte, com o que é preciso para pedi-la de novo; sai quando abre ou depois de NAO_ABRIU_DIAS. edital: o
        site do edital citado, quando a página abriu e foi ele que não abriu."""
        fila = self._nao_abriu(fonte)
        antes = fila.pop(pista.link, None)
        if antes is None and len(fila) >= NAO_ABRIU_MAXIMO:
            # a fila cheia (o site inteiro fora do ar): a lista traz a mais nova primeiro, então quem chega depois não tira quem já está. A
            # página que não abriu passa na frente da que abriu e só espera o edital. O que fica de fora volta pela lista, relida (de_fora)
            sai = next((u for u in reversed(fila) if fila[u].get("edital")), None) if not edital else None
            if sai is None and fonte.startswith(SEM_RELEITURA) and (velha := min(x["em"] for x in fila.values())) < hoje.isoformat():
                sai = next(u for u in reversed(fila) if fila[u]["em"] == velha)
            self._de_fora.setdefault(fonte, set()).add(sai or pista.link)
            if sai is None:
                return
            del fila[sai]
        extra = {k: v for k, v in (pista.extra or {}).items() if k not in ("documento_texto", "_item")}
        fila[pista.link] = {"em": (antes or {}).get("em") or hoje.isoformat(), "ultima": hoje.isoformat(), "titulo": (pista.titulo or "")[:300],
                            "motivo": motivo[:160], **{k: v for k, v in (("edital", edital), ("origem", pista.origem), ("data", pista.data),
                                                                       ("resumo", (pista.resumo or "")[:300]), ("extra", extra)) if v}}

    # ---- a vez de cada página na busca por cidades (02/01/2027): a marca do endereço e o dia em que foi aberta. É só a ordem: nenhuma é recusada ----
    def olhadas(self, fonte: str) -> dict[str, str]:
        if fonte not in self._olhadas:
            self._olhadas[fonte] = json.loads(self.assinatura(f"olhadas · {fonte}") or "{}")
        return self._olhadas[fonte]

    def olhou(self, fonte: str, marca: str, hoje: date) -> None:
        desde = (hoje - timedelta(days=OLHADAS_DIAS)).isoformat()
        self._olhadas[fonte] = {k: d for k, d in self.olhadas(fonte).items() if d >= desde} | {marca: hoje.isoformat()}

    def tirar_nao_abriu(self, fonte: str, link: str) -> None:
        self._nao_abriu(fonte).pop(link, None)

    def de_fora(self, fonte: str) -> set[str]:
        """As páginas que não abriram nesta leitura e não couberam na fila: a fonte não pode ser dada como «sem mudança»."""
        return self._de_fora.get(fonte, set())

    def transbordo(self, fonte: str) -> tuple[date | None, str]:
        """Desde que dia a fila desta fonte não cabe (None: cabe), e a assinatura da lista nesse tempo: a gravada passa a ser a de «reler»."""
        dia, _, assinatura = (self.assinatura(f"transbordou · {fonte}") or "").partition(" ")
        return (date.fromisoformat(dia) if dia else None), assinatura

    def guardar_transbordo(self, fonte: str, desde: date | None, em: str, manter: bool = False) -> None:
        """manter: só o dia muda; a assinatura da lista continua a guardada."""
        lista = self.transbordo(fonte)[1] if manter else self.assinatura(fonte) or ""
        valor = f"{desde.isoformat()} {lista}" if desde else ""
        if valor != (self.assinatura(f"transbordou · {fonte}") or ""):
            self.gravar_assinatura(f"transbordou · {fonte}", valor, em)

    def na_fila(self, fonte: str, link: str) -> dict[str, Any] | None:
        return self._nao_abriu(fonte).get(link)

    @staticmethod
    def e_a_vez(x: dict[str, Any], hoje: date) -> bool:
        """A página que não abriu é pedida todo dia; a que abriu e espera o edital citado, em intervalos que dobram."""
        ultima = date.fromisoformat(x["ultima"])
        espera = min(max((ultima - date.fromisoformat(x["em"])).days, 1), EDITAL_ESPERA_DIAS) if x.get("edital") else 1
        return (hoje - ultima).days >= espera

    def tentada_hoje(self, fonte: str, link: str, hoje: date) -> bool:
        return self._nao_abriu(fonte).get(link, {}).get("ultima") == hoje.isoformat()

    def tentadas_hoje(self, fonte: str, hoje: date) -> int:
        return sum(x["ultima"] == hoje.isoformat() for x in self._nao_abriu(fonte).values())

    def nao_abertas(self, hoje: date) -> dict[str, dict[str, dict[str, Any]]]:
        """As filas que têm página esperando, por fonte (também as dos motores que este reuniu); as velhas demais já saem."""
        prefixo = "não abriu · "
        nomes = {r[0][len(prefixo):] for m in (self.motor, *self.anteriores)
                 for r in self.con.execute("SELECT fonte FROM motor_assinatura WHERE motor=? AND substr(fonte, 1, ?)=? AND valor<>'{}'",
                                           (m, len(prefixo), prefixo))}
        for nome in nomes:
            fila = self._nao_abriu(nome)
            for link in [u for u, x in fila.items() if (hoje - date.fromisoformat(x["em"])).days > NAO_ABRIU_DIAS]:
                del fila[link]
        return {n: self._nao_abriu(n) for n in sorted(nomes)}

    def gravar_nao_abriu(self, fonte: str, em: str) -> None:
        vez = self._olhadas.get(fonte)
        if vez is not None and (valor := json.dumps(vez)) != (self.assinatura(f"olhadas · {fonte}") or "{}"):
            self.gravar_assinatura(f"olhadas · {fonte}", valor, em)
        fila = self._paginas.get(fonte)
        if fila is not None and (valor := json.dumps(fila, ensure_ascii=False, default=str)) != (self.assinatura(f"não abriu · {fonte}") or "{}"):
            self.gravar_assinatura(f"não abriu · {fonte}", valor, em)

    # ---- o mapa do site original (domínios e URLs, nunca livros) ----
    def mapa_visto(self, dominio: str) -> set[str]:
        vistas: set[str] = set()
        for m in (self.motor, *self.anteriores):
            vistas |= {r[0] for r in self.con.execute("SELECT url FROM motor_mapa_url WHERE motor=? AND dominio=?", (m, dominio))}
            r = self.con.execute("SELECT vistas FROM motor_mapa_dominio WHERE motor=? AND dominio=?", (m, dominio)).fetchone()
            if r and r[0]:
                vistas |= set(json.loads(r[0]))
        return vistas | self._mapa.get(dominio, set())

    def mapa_verificado_em(self, dominio: str) -> str | None:
        r = self._herdado("SELECT verificado_em FROM motor_mapa_dominio WHERE motor=? AND dominio=?", (dominio,))
        return r[0] if r else None

    def marcar_mapa(self, dominio: str, urls: list[str], em: str) -> None:
        # 24/12/2026: o evento leva só os endereços novos, e o gravador soma (a lista inteira, até 1,4 MB por site, voltava a cada visita)
        vistas = self.mapa_visto(dominio)
        self._mapa[dominio] = vistas | set(urls)
        self._entregar("motor.mapa", {"dominio": dominio, "verificado_em": em, "urls": len(urls), "vistas": json.dumps(sorted(set(urls) - vistas))})

    # ---- os alvos (a previsão de edição se aprende pelos meses em que mudaram) ----
    def mudanca_do_alvo(self, alvo: str, em: str) -> None:
        self._entregar("motor.alvo", {"alvo": alvo, "em": em, "mes": int(em[5:7])})

    def meses_do_alvo(self, alvo: str) -> list[int]:
        return [r[0] for r in self.con.execute("SELECT DISTINCT mes FROM motor_alvo_mudanca WHERE motor=? AND alvo=? ORDER BY mes", (self.motor, alvo))]

    # ---- o que já foi entregue (a chave e o id do achado) ----
    def ja_entregue(self, chave: str) -> bool:
        if chave in self._entregues:
            return True
        r = self._herdado("SELECT achado FROM motor_entregue WHERE motor=? AND chave=?", (chave,))
        if r is None:
            return False
        if self._bib is not None and r[0]:
            try:
                if self._bib.execute("SELECT 1 FROM achado WHERE id = ?", (r[0],)).fetchone() is None:
                    # R35: o achado descartado (não virou livro) saiu da Biblioteca, mas foi entregue e decidido: o registro
                    # dele no Cérebro conta como entregue (sem isso, o motor o traria de novo a cada coleta)
                    try:
                        if self.con.execute("SELECT 1 FROM achado_descartado WHERE id = ?", (r[0],)).fetchone():
                            return True
                    except sqlite3.Error:
                        pass
                    return False                                   # a entrega fantasma: o achado não está na Biblioteca
            except sqlite3.Error:
                pass
        return True

    def marcar_entregue(self, chave: str, em: str, achado: str | None = None, fonte: str | None = None) -> None:
        if chave in self._entregues:
            return
        self._entregues.add(chave)
        if achado and fonte:
            self._entregue_fonte[achado] = fonte
        self._entregar("motor.entregue", {"chave": chave, "em": em, "achado": achado, "fonte": fonte})

    # ---- o rendimento de cada fonte ----
    def _fonte(self, nome: str) -> dict[str, Any]:
        if nome not in self._fontes:
            self.con.row_factory = sqlite3.Row
            r = self._herdado("SELECT * FROM motor_fonte WHERE motor=? AND nome=?", (nome,))
            self.con.row_factory = None
            self._fontes[nome] = ({**{k: r[k] for k in r.keys()}, "motor": self.motor} if r else
                                  {"motor": self.motor, "nome": nome, "leituras": 0, "sem_mudanca": 0, "achados": 0, "aceitos": 0, "barrados": 0,
                                   "falhas": 0, "ultimo_erro": None, "ultima": None, "situacao": None})
        return self._fontes[nome]

    def leitura(self, fonte: str, em: str, achados: int = 0, sem_mudanca: bool = False, erro: str | None = None,
                detalhe: str | None = None) -> None:
        f = self._fonte(fonte)
        if erro and f["ultima"] and f["situacao"] != "erro":        # 02/01/2027: a falha de hoje não apaga a leitura boa (a relação dos municípios)
            self.gravar_assinatura(f"última boa · {fonte}", f["ultima"], em)
        f.update(leituras=f["leituras"] + 1, sem_mudanca=f["sem_mudanca"] + int(sem_mudanca), achados=f["achados"] + achados,
                 falhas=f["falhas"] + int(bool(erro)), ultimo_erro=erro or f["ultimo_erro"], ultima=em,
                 situacao="erro" if erro else ("sem mudança" if sem_mudanca else (detalhe or "lida")))   # R70: a fonte muda com o motivo
        self._entregar("motor.fonte", {k: v for k, v in f.items() if k != "motor"})
        fila = self._por_ler.pop(fonte, None)
        if fila is not None and (valor := json.dumps(fila, ensure_ascii=False)) != (self.assinatura(f"por ler · {fonte}") or "{}"):
            self.gravar_assinatura(f"por ler · {fonte}", valor, em)
        caderno = self._cadernos.pop(fonte, None)
        if caderno is not None and (valor := json.dumps(caderno, ensure_ascii=False)) != (self.assinatura(f"edições · {fonte}") or "{}"):
            self.gravar_assinatura(f"edições · {fonte}", valor, em)
        self.gravar_nao_abriu(fonte, em)

    def retorno(self, achado: str, fonte: str | None, decisao: str, motivo: str | None, em: str) -> None:
        if achado in self._retornos or self._um("SELECT 1 FROM motor_retorno WHERE motor=? AND achado=?", (achado,)):
            return
        self._retornos.add(achado)
        if fonte is None:
            fonte = self._entregue_fonte.get(achado)
            if fonte is None:
                r = self._um("SELECT fonte FROM motor_entregue WHERE motor=? AND achado=?", (achado,))
                fonte = r[0] if r else None
        # aceitos e barrados de cada fonte se contam pelos próprios retornos (sem contador duplicado na linha da fonte)
        self._entregar("motor.retorno", {"achado": achado, "fonte": fonte, "decisao": decisao, "motivo": motivo, "em": em})

    def painel(self) -> dict:
        self.con.row_factory = sqlite3.Row
        fontes = [{k: r[k] for k in r.keys() if k != "motor"} for r in self.con.execute(SQL_FONTES, (self.motor,))]
        self.con.row_factory = None
        n = self._um("SELECT COUNT(*) FROM motor_entregue WHERE motor=?")[0]
        return {"fontes": fontes, "entregues": n}
