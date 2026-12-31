"""O gravador único: o único que escreve nos bancos.

Aplica cada evento aos bancos e tabelas indicados no catálogo:
- de forma atômica em cada banco (uma transação por evento e por banco);
- idempotente: cada aplicação fica registrada em `evento_aplicado`; reaplicar não duplica nada, e um evento
  aplicado só em parte (queda entre dois bancos) é completado na reaplicação;
- sem esconder recusas: se as regras do banco recusarem um evento, ele é registrado como recusado e um alarme
  é aberto; o gravador segue com os demais eventos;
- sem descartar dados em silêncio: coluna desconhecida é recusa, não é ignorada.
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable

import msgspec
import zstandard

from ...banco._sqlite import colunas
from .contratos import Linhagem
from .correcoes import alarmes_da_prova, certidoes_da_prova, corrigir, identidade_do_alarme
from .eventos import CATALOGO, Alvo, Diario, Evento, agora

APAGAVEIS = {"aprendizado_temporario", "memoria"}   # só o temporário do Cérebro se apaga: vence em 30 dias (o aprendizado e a memória)


@dataclass
class Relatorio:
    aplicados: int = 0
    repetidos: int = 0
    recusados: list[tuple[str, str, str]] = field(default_factory=list)   # (evento, tipo, motivo)
    dispensados: int = 0             # os dados recalculados sem a ficha do livro (27/10/2026)
    alarmes_fechados: int = 0        # os alarmes de recusa resolvidos, fechados ao fim da aplicação

    @property
    def ok(self) -> bool:
        return not self.recusados


# 10/11/2026 (parecer da Sala, passo 4): os livros cuja criação foi recusada por chave repetida (a chave já era de um livro
# excluído ou unido) e os eventos dependentes deles dispensados nesta execução (o alarme aberto deles é fechado)
LIVROS_RECUSADOS: set[str] = set()
DEPENDENTES_DISPENSADOS: set[str] = set()


def _livro_do_evento(ev: Evento) -> str | None:
    d = ev.dados or {}
    if d.get("livro_id"):
        return str(d["livro_id"])
    if ev.tipo.startswith(("livro.", "selo.")) and d.get("id"):
        return str(d["id"])
    return None


# os dados recalculados a cada passagem: sem a ficha do livro (a linha), o evento é dispensado, não recusado (27/10/2026)
DISPENSAVEIS = {"livro.codigo", "livro.indice", "livro.base", "livro.esfera", "livro.localizado", "alarme.fechado",
                "comandante.avaliada",   # avaliar a decisão que saiu pela regra dos 30 dias não é erro (01/11/2026)
                # 10/11/2026 (parecer da Sala, passo 3): o prazo é recalculado pela auditoria e vai junto no livro.decupado, que
                # cria a ficha; o prazo que chega antes da ficha é dispensado (3 alarmes vermelhos de 09/11 ficavam acesos)
                "livro.prazo",
                # 25/12/2026 (R62): a origem também vai junto no livro.decupado que cria a ficha. Recusada, ela só cabia no fim da remontagem, ou na
                # partida seguinte, por cima da mais nova: 9 registros de 7 livros, e num deles sumia a origem que o Claude tinha confirmado
                "livro.origem",
                # 26/11/2026 (manutenção da Sala): expirar a memória que já saiu (duas passagens leem a mesma fotografia e as
                # duas pedem a expiração) não é erro — o que se queria, a linha fora da memória, já aconteceu
                "memoria.expirada"}

# 26/11/2026 (manutenção da Sala): a correção C-04 chegou à produção em 25/11/2026 às 23:46 (UTC). As recusas da tentativa
# fora de 1 a 3 abertas ANTES disso são a marca do defeito «ia pendente · abordagem N» (as 76 da Sala, de 23 a 25/11; todas
# as tentativas fora da faixa nos eventos são «ia pendente»): o evento nunca volta a ser aplicado (o arquivo já foi marcado
# como aplicado), então o alarme fecha por esta data. Depois dela, qualquer tentativa fora de 1 a 3 segue recusada com alarme.
C04_EM_PRODUCAO = "2026-11-25T23:46:00+00:00"


RECUSA_DEFINITIVA_H = 6   # um ciclo: o tempo em que o alarme da criação recusada por chave repetida fica à vista
# o motivo de quem nunca vai caber num banco refeito: aponta para uma linha que não existe, ou repete uma que já está lá. Qualquer
# outro (coluna, formato, faixa) é defeito do programa e segue recusado, com o seu alarme
SEM_LUGAR = re.compile(r"LinhaAusente|documento não registrado|FOREIGN KEY constraint|UNIQUE constraint")


class LinhaAusente(ValueError):
    """A atualização não achou a linha."""


class Gravador:
    def __init__(self, bancos: dict[str, sqlite3.Connection], diario: Diario | None = None, remontagem: bool = False):
        faltando = {"biblioteca", "especial", "cerebro"} - set(bancos)
        if faltando:
            raise ValueError(f"bancos ausentes: {', '.join(sorted(faltando))}")
        self.bancos = bancos
        self.diario = diario
        self._colunas: dict[tuple[str, str], set[str]] = {}
        self._zstd = zstandard.ZstdCompressor(level=3)
        self._memoria: dict[tuple[Any, Any], list[int]] | None = None   # (tabela, ref) → as linhas da memória
        self._fechado_pelo_numero = ""                         # a hora do último alarme fechado só com o número da linha
        self._guardadas: list[tuple[Evento, str]] | None = [] if remontagem else None   # as recusas de uma remontagem, para o fim dela

    # ------------------------------------------------------------ aplicação

    def aplicar(self, eventos: Iterable[Evento]) -> Relatorio:
        r = Relatorio()
        self._memoria = None                                   # o índice da memória vale só durante esta aplicação
        for ev in eventos:
            self._aplicar_evento(ev, r)
        self._fechar_recusas_resolvidas(r)
        return r

    def fechar_da_remontagem(self) -> int:
        """24/12/2026 (R62): numa remontagem, os fechamentos antigos (só com o número da linha) caem em outro alarme, e cerca de 2 mil
        alarmes já resolvidos ficavam acesos na Sala. Os abertos até o último fechamento desse tipo são fechados; a causa que
        continua viva abre o seu alarme de novo na passagem seguinte."""
        cer, r = self.bancos["cerebro"], Relatorio()
        for (aid,) in cer.execute("SELECT id FROM alarme WHERE fechado_em IS NULL AND aberto_em <= ?", (self._fechado_pelo_numero,)).fetchall():
            dados = {**identidade_do_alarme(cer, aid), "fechado_em": agora()}
            ev = (self.diario.emitir("alarme.fechado", "remontagem", dados) if self.diario
                  else Evento(id=f"alarme-{aid}!remontagem", tipo="alarme.fechado", modulo="remontagem", em=agora(), dados=dados))
            self._aplicar_evento(ev, r)
        return r.aplicados

    def concluir_remontagem(self, r: Relatorio) -> dict[str, int]:
        """24/12/2026 (R62): o evento que não coube na remontagem é tentado de novo com tudo já aplicado (o que ele esperava podia
        estar num arquivo lido depois). O antigo que ainda assim não cabe não caberá nunca — a certidão contestada só pelo número
        da linha, o achado que não chegou ao histórico —: é encerrado, e a Sala recebe um aviso só, com as contagens. Eram 5.701
        recusas: 2.564 alarmes na Sala e os arquivos delas relidos em toda partida. O recente, e o que o programa não sabe gravar,
        seguem recusados, com o seu alarme."""
        voltar, self._guardadas = self._guardadas or [], []
        for ev, _motivo in voltar:
            self._aplicar_evento(ev, r)
        ficaram, self._guardadas = self._guardadas, None
        encerrados: Counter[str] = Counter()
        for ev, motivo in ficaram:
            if not SEM_LUGAR.search(motivo) or self._idade_h(ev) <= RECUSA_DEFINITIVA_H:
                self._recusar(ev, r, motivo)
                continue
            for i, alvo in enumerate(CATALOGO[ev.tipo]):
                self.bancos[alvo.banco].execute("INSERT OR IGNORE INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?,?,?)",
                                                (f"{ev.id}#{i}", ev.tipo, agora()))
                self.bancos[alvo.banco].commit()
            encerrados[ev.tipo] += 1
        r.dispensados += encerrados.total()
        self.fechar_da_remontagem()
        if encerrados:
            quais = ", ".join(f"{n} {tipo}" for tipo, n in encerrados.most_common())
            self._abrir_alarme("remontagem", f"os bancos foram refeitos a partir do histórico; {encerrados.total()} registro(s) antigo(s) "
                               f"apontam para algo que o histórico não guardou e foram encerrados ({quais}). Nada a fazer: o aviso se "
                               "fecha em um dia", "baixa", f"remontagem-{agora()}")
        return dict(encerrados)

    def _fechar_recusas_resolvidas(self, r: Relatorio) -> None:
        """27/10/2026: ao fim de cada aplicação (inclusive a da partida do ciclo, que não depende da passagem), fecha os
        alarmes de 'evento recusado' cujo evento já foi aplicado depois ou é de um tipo dispensável (o dado recalculado).
        O fechamento é um evento, gravado como os demais."""
        cer = self.bancos.get("cerebro")
        if cer is None:
            return
        try:
            abertos = cer.execute("SELECT id, mensagem, aberto_em FROM alarme WHERE fechado_em IS NULL AND modulo = 'gravador' "
                                  "AND mensagem LIKE 'evento recusado (%'").fetchall()
        except sqlite3.Error:
            return
        for aid, msg, aberto in abertos:
            m = re.match(r"evento recusado \(([a-z_.]+), ([^)]+)\)", msg or "")
            if not m:
                continue
            tipo, eid = m.group(1), m.group(2)
            resolvido = tipo in DISPENSAVEIS or eid in DEPENDENTES_DISPENSADOS or \
                (tipo == "tentativa.registrada" and "numero BETWEEN 1 AND 3" in msg and (aberto or "9") < C04_EM_PRODUCAO)
            if not resolvido:
                for nome in {a.banco for a in CATALOGO.get(tipo, ())}:
                    try:
                        # 24/12/2026: a faixa «eid#…» pelo índice; o LIKE lia os 3 milhões de eventos a cada alarme aberto
                        if self.bancos[nome].execute("SELECT 1 FROM evento_aplicado WHERE id >= ? AND id < ?", (f"{eid}#", f"{eid}$")).fetchone():
                            resolvido = True
                    except (sqlite3.Error, KeyError):
                        pass
            if not resolvido:
                continue
            dados = {**identidade_do_alarme(cer, aid), "fechado_em": agora()}
            ev = (self.diario.emitir("alarme.fechado", "gravador", dados) if self.diario
                  else Evento(id=f"alarme-{aid}!fechado", tipo="alarme.fechado", modulo="gravador", em=agora(), dados=dados))
            self._aplicar_evento(ev, r)
            r.alarmes_fechados += 1

    def _aplicar_evento(self, ev: Evento, r: Relatorio) -> None:
        alvos = CATALOGO.get(ev.tipo)
        if alvos is None:
            self._recusar(ev, r, "tipo fora do catálogo")
            return
        for i, alvo in enumerate(alvos):
            if alvo.operacao == "expandir":
                self._expandir(ev, r)
                continue
            con = self.bancos[alvo.banco]
            chave = f"{ev.id}#{i}"
            try:
                con.execute("BEGIN IMMEDIATE")
                if con.execute("SELECT 1 FROM evento_aplicado WHERE id=?", (chave,)).fetchone():
                    con.execute("ROLLBACK")
                    r.repetidos += 1
                    continue
                dados = alvo.mapa(ev.dados) if alvo.mapa else dict(ev.dados)
                dados = corrigir(ev.tipo, ev.id, dados)          # N-02 (25/11/2026): a certidão com número, pela assinatura
                self._executar(con, alvo, dados)
                con.execute("INSERT INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?,?,?)", (chave, ev.tipo, agora()))
                con.execute("COMMIT")
                r.aplicados += 1
            except (sqlite3.Error, KeyError, ValueError, TypeError) as e:
                if con.in_transaction:
                    con.execute("ROLLBACK")
                    if alvo.tabela == "memoria" and not isinstance(e, LinhaAusente):
                        self._memoria = None                   # o que foi desfeito no banco não fica no índice
                if ev.tipo == "tentativa.registrada" and "numero BETWEEN 1 AND 3" in str(e) \
                        and str(ev.dados.get("ferramenta") or "").startswith("ia pendente"):
                    # 23/11/2026 (C-04): SÓ a marca do defeito — a pendência «ia pendente · abordagem N» acima de 3, emitida de 19
                    # a 25/11 (o código corrigido não a emite mais). Nada se perde: a abordagem conta como tentada; o evento é
                    # dispensado, sem alarme (eram 48 dos 51). Qualquer outra tentativa fora de 1 a 3 segue recusada com alarme.
                    con.execute("INSERT OR IGNORE INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?,?,?)", (chave, ev.tipo, agora()))
                    con.commit()
                    r.dispensados += 1
                    continue
                if isinstance(e, LinhaAusente) and ev.tipo in DISPENSAVEIS:   # 27/10/2026: o dado recalculado sem a ficha
                    con.execute("INSERT OR IGNORE INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?,?,?)", (chave, ev.tipo, agora()))
                    con.commit()
                    r.dispensados += 1
                    continue
                if self._mesmo_livro_ja_criado(con, ev, e):        # a mesma criação feita por outra parte do sistema na mesma passagem
                    con.execute("INSERT OR IGNORE INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?,?,?)", (chave, ev.tipo, agora()))
                    con.commit()
                    r.repetidos += 1
                    continue
                if ev.tipo == "livro.criado" and isinstance(e, sqlite3.IntegrityError) and "UNIQUE" in str(e) and ev.dados.get("id"):
                    LIVROS_RECUSADOS.add(str(ev.dados["id"]))      # 10/11/2026 (parecer, passo 4): a criação recusada por chave repetida
                    if "livro.chave" in str(e) and self._idade_h(ev) > RECUSA_DEFINITIVA_H:
                        # 24/12/2026: a chave é de outro livro e não muda de dono (um livro por oportunidade, R22): a recusa é
                        # definitiva. Passado um ciclo com o alarme à vista, o evento é encerrado. Antes, o arquivo dele (que só é
                        # dado por aplicado sem nenhuma recusa) era relido em toda partida, e o alarme reabria: de 09/11 a 24/12
                        con.execute("INSERT OR IGNORE INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?,?,?)", (chave, ev.tipo, agora()))
                        con.commit()
                        r.dispensados += 1
                        continue
                lid = _livro_do_evento(ev)
                if lid in LIVROS_RECUSADOS and ev.tipo != "livro.criado" and isinstance(e, (LinhaAusente, sqlite3.IntegrityError)) \
                        and ("FOREIGN KEY" in str(e) or isinstance(e, LinhaAusente)):
                    # 10/11/2026 (parecer, passo 4): o evento que depende de um livro que nunca existiu (a criação foi recusada
                    # por chave repetida) é dispensado — antes, cada um virava um alarme vermelho (11 de um único livro, em 09/11)
                    con.execute("INSERT OR IGNORE INTO evento_aplicado(id, tipo, aplicado_em) VALUES (?,?,?)", (chave, ev.tipo, agora()))
                    con.commit()
                    r.dispensados += 1
                    DEPENDENTES_DISPENSADOS.add(ev.id)
                    continue
                self._recusar(ev, r, f"{alvo.banco}.{alvo.tabela}: {type(e).__name__}: {e}")

    @staticmethod
    def _idade_h(ev: Evento) -> float:
        em = datetime.fromisoformat(ev.em)
        return (datetime.now(timezone.utc) - (em if em.tzinfo else em.replace(tzinfo=timezone.utc))).total_seconds() / 3600

    @staticmethod
    def _mesmo_livro_ja_criado(con: sqlite3.Connection, ev: Evento, e: Exception) -> bool:
        """O livro é identificado pela chave (o id é derivado dela): a segunda criação do mesmo livro, feita pelo Cartório e pela
        rede na mesma passagem antes de a primeira ser aplicada, é uma repetição, não um erro de dado (23/10/2026)."""
        if ev.tipo != "livro.criado" or not isinstance(e, sqlite3.IntegrityError) or "UNIQUE" not in str(e):
            return False
        d = ev.dados
        sql = "SELECT 1 FROM livro WHERE id = ? AND missao = ? AND chave = ?"           # a criação idêntica: o mesmo id e a mesma chave
        return con.execute(sql, (d.get("id"), d.get("missao"), d.get("chave"))).fetchone() is not None

    @staticmethod
    def _documento_pela_assinatura(con: sqlite3.Connection, dados: dict[str, Any]) -> bool:
        """N-02 (25/11/2026): a assinatura vale mais que o número (o número só vale num banco). Devolve False quando a
        assinatura veio e o documento não está neste banco."""
        sha = dados.get("documento_sha256")
        if not sha:
            return True
        linha = con.execute("SELECT id FROM documento WHERE sha256=?", (sha,)).fetchone()
        if linha is None:
            return False
        dados["documento_id"] = linha[0]
        return True

    @staticmethod
    def _certidao_pela_identidade(con: sqlite3.Connection, dados: dict[str, Any]) -> int:
        """25/12/2026 (o mesmo defeito do N-02): a contestação apontava a certidão pelo número do banco. Numa remontagem os números
        divergem: 4.313 contestações não achavam a certidão, e as outras podiam mudar a certidão de outro livro. Com o livro, o item
        e o valor no evento, o número só vale se for dessa certidão; senão vale a mais recente igual. O evento antigo segue pelo número."""
        cid = dados["id"]
        if "livro_id" not in dados or "item" not in dados:
            return cid
        quem = (dados["livro_id"], dados["item"], dados.get("valor"))
        if con.execute("SELECT 1 FROM certidao WHERE id=? AND livro_id=? AND item=? AND valor IS ?", (cid, *quem)).fetchone():
            return cid
        linha = con.execute("SELECT id FROM certidao WHERE livro_id=? AND item=? AND valor IS ? ORDER BY situacao = ?, id DESC LIMIT 1",
                            (*quem, dados["situacao"])).fetchone()
        if linha is None:
            raise LinhaAusente(f"linha não encontrada em certidao para {quem}")
        return linha[0]

    def _executar(self, con: sqlite3.Connection, alvo: Alvo, dados: dict[str, Any]) -> None:
        if alvo.operacao in ("expurgar_leitura", "descartar_documento") and not self._documento_pela_assinatura(con, dados):
            return                                  # N-02: o documento dessa assinatura não está neste banco — nada a tirar
        if alvo.operacao == "pagina":
            self._pagina(con, dados)
            return
        if alvo.operacao == "expurgar_leitura":
            self._expurgar_leitura(con, dados)
            return
        if alvo.operacao == "descartar_achado":   # R35: só o achado sem livro (o gatilho protege o achado de livro)
            con.execute("DELETE FROM achado WHERE id=? AND livro_id IS NULL", (dados["id"],))
            return
        if alvo.operacao == "descartar_documento":   # R35: só o documento que nenhum livro usa
            doc = dados["documento_id"]
            if not con.execute("SELECT 1 FROM certidao WHERE documento_id=? UNION SELECT 1 FROM achado WHERE documento_id=?", (doc, doc)).fetchone():
                self._expurgar_leitura(con, {"documento_id": doc})
                con.execute("DELETE FROM documento WHERE id=?", (doc,))
            return
        if alvo.operacao == "contestar":             # 24/12/2026 (R62): a certidão pela prova, a mesma em qualquer banco
            if "prova" in dados:                     # sem a certidão neste banco, não há o que contestar (e nenhuma outra é tocada)
                for cid in certidoes_da_prova(con, dados["livro_id"], dados["prova"], dados.get("id")):
                    con.execute("UPDATE certidao SET situacao = ? WHERE id = ?", (dados["situacao"], cid))
                return
            cid = self._certidao_pela_identidade(con, dados)
            if con.execute("UPDATE certidao SET situacao = ? WHERE id = ?", (dados["situacao"], cid)).rowcount == 0:
                raise LinhaAusente(f"linha não encontrada em certidao para {{'id': {cid!r}}}")
            return
        if alvo.operacao == "fechar":                # 24/12/2026 (R62): o alarme pela assinatura, o mesmo em qualquer banco
            numeros = alarmes_da_prova(con, dados)
            if "prova" not in dados:
                self._fechado_pelo_numero = max(self._fechado_pelo_numero, str(dados["fechado_em"]))
            if not numeros:
                raise LinhaAusente("o alarme já está fechado ou não está neste banco")
            con.executemany("UPDATE alarme SET fechado_em = ? WHERE id = ?", [(dados["fechado_em"], n) for n in numeros])
            return
        if alvo.operacao == "avaliar":
            # 24/12/2026 (R62): a decisão pela assinatura (a hora, a etapa e o alvo), a mesma em qualquer banco. A avaliação antiga só
            # traz o número da linha: na produção já foi aplicada; numa remontagem o número é de outra decisão (dois terços das de
            # dezembro caíam na etapa errada ou em nenhuma), e a decisão fica por avaliar, para a próxima passagem avaliar pela prova
            if not all(dados.get(c) for c in alvo.chave):
                raise LinhaAusente("avaliação só com o número da linha: a decisão é avaliada de novo na próxima passagem")
            cur = con.execute("UPDATE comandante_decisao SET resultado = ?, recompensa = ?, avaliada_em = ? WHERE em = ? AND etapa = ? AND alvo = ?",
                              (dados.get("resultado"), dados.get("recompensa"), dados["avaliada_em"], *(dados[c] for c in alvo.chave)))
            if cur.rowcount == 0:
                raise LinhaAusente("a decisão avaliada já saiu do Cérebro (retenção de 30 dias)")
            return
        cols = self._cols(alvo.banco, alvo.tabela)
        if "documento_sha256" in dados and "documento_id" in cols:      # ligação ao documento pela assinatura
            sha = dados.pop("documento_sha256")
            if sha:
                linha = con.execute("SELECT id FROM documento WHERE sha256=?", (sha,)).fetchone()
                if linha is None:
                    raise ValueError(f"documento não registrado: {sha}")
                dados["documento_id"] = linha[0]
        desconhecidas = set(dados) - cols
        if desconhecidas:
            raise ValueError(f"colunas desconhecidas: {', '.join(sorted(desconhecidas))}")
        dados = {k: (msgspec.json.encode(v).decode() if isinstance(v, (dict, list)) else v) for k, v in dados.items()}
        nomes = list(dados)
        if alvo.operacao == "somar_vistas":          # 24/12/2026: os endereços do site se somam aos já vistos (o evento antigo traz todos)
            antes = con.execute(f"SELECT vistas FROM {alvo.tabela} WHERE {' AND '.join(f'{c}=?' for c in alvo.chave)}",
                                [dados[c] for c in alvo.chave]).fetchone()
            if antes and antes[0]:
                dados["vistas"] = json.dumps(sorted({*json.loads(antes[0]), *json.loads(dados.get("vistas") or "[]")}))
                nomes = list(dados)
        if alvo.operacao == "inserir":
            cur = con.execute(f"INSERT INTO {alvo.tabela} ({', '.join(nomes)}) VALUES ({', '.join('?' * len(nomes))})", list(dados.values()))
            if alvo.tabela == "memoria" and self._memoria is not None:
                self._memoria.setdefault((dados.get("tabela"), dados.get("ref")), []).append(cur.lastrowid)
        elif alvo.operacao in ("atualizar", "atualizar_se_existe"):
            falta = [c for c in alvo.chave if c not in dados]
            if falta:
                raise ValueError(f"chave ausente: {', '.join(falta)}")
            muda = [c for c in nomes if c not in alvo.chave]
            if not muda:
                raise ValueError("nada a atualizar")
            cur = con.execute(f"UPDATE {alvo.tabela} SET {', '.join(f'{c}=?' for c in muda)} WHERE {' AND '.join(f'{c}=?' for c in alvo.chave)}",
                              [dados[c] for c in muda] + [dados[c] for c in alvo.chave])
            if cur.rowcount == 0 and alvo.operacao == "atualizar":   # 09/11: «atualizar_se_existe» aceita a linha que já saiu
                raise LinhaAusente(f"linha não encontrada em {alvo.tabela} para {dict((c, dados[c]) for c in alvo.chave)}")
        elif alvo.operacao == "inserir_se_novo":                       # o mesmo registro encontrado de novo não é erro
            con.execute(f"INSERT INTO {alvo.tabela} ({', '.join(nomes)}) VALUES ({', '.join('?' * len(nomes))}) ON CONFLICT DO NOTHING", list(dados.values()))
        elif alvo.operacao in ("inserir_ou_atualizar", "somar_vistas"):
            muda = [c for c in nomes if c not in alvo.chave]
            conflito = f"ON CONFLICT ({', '.join(alvo.chave)}) DO " + (f"UPDATE SET {', '.join(f'{c}=excluded.{c}' for c in muda)}" if muda else "NOTHING")
            con.execute(f"INSERT INTO {alvo.tabela} ({', '.join(nomes)}) VALUES ({', '.join('?' * len(nomes))}) {conflito}", list(dados.values()))
        elif alvo.operacao == "apagar":
            if alvo.tabela not in APAGAVEIS:
                raise ValueError(f"nada se apaga em {alvo.tabela}")
            if alvo.tabela == "memoria":
                self._apagar_memoria(con, dados)
                return
            cur = con.execute(f"DELETE FROM {alvo.tabela} WHERE {' AND '.join(f'{c}=?' for c in alvo.chave)}", [dados[c] for c in alvo.chave])
            if cur.rowcount == 0:
                raise LinhaAusente(f"linha não encontrada em {alvo.tabela}")   # 26/11/2026: a linha que já saiu (dispensável por tipo)
        elif alvo.operacao == "vencer":      # 24/12/2026: o que passou do prazo sai de uma vez (nada a tirar não é erro)
            if alvo.tabela not in APAGAVEIS:
                raise ValueError(f"nada se apaga em {alvo.tabela}")
            self._memoria = None                               # o número da linha que saiu pode ser reaproveitado: o índice é refeito
            con.execute(f"DELETE FROM {alvo.tabela} WHERE {alvo.chave[0]} < ?", (dados[alvo.chave[0]],))
        else:
            raise ValueError(f"operação desconhecida: {alvo.operacao}")

    def _apagar_memoria(self, con: sqlite3.Connection, d: dict[str, Any]) -> None:
        """24/12/2026: a memória é uma tabela de busca (FTS5) e não tem índice pela referência: cada linha que vencia lia as
        423 mil linhas inteiras (0,12 s; de 2 a 22 mil vencem por dia). Uma leitura só monta o índice; cada linha sai pelo número."""
        if self._memoria is None:
            self._memoria = {}
            for rid, tabela, ref in con.execute("SELECT rowid, tabela, ref FROM memoria"):
                self._memoria.setdefault((tabela, ref), []).append(rid)
        linhas = self._memoria.pop((d["tabela"], d["ref"]), [])
        if not linhas:
            raise LinhaAusente("linha não encontrada em memoria")
        con.executemany("DELETE FROM memoria WHERE rowid = ?", [(rid,) for rid in linhas])

    def _pagina(self, con: sqlite3.Connection, d: dict[str, Any]) -> None:
        """O texto literal da página: comprimido com zstd e indexado na busca, sem uma segunda cópia do texto."""
        texto = d["texto"]
        doc = d.get("documento_id") if not d.get("documento_sha256") else None   # N-02: a assinatura primeiro (vale em qualquer banco)
        if doc is None:                                         # ligada pela assinatura do documento
            linha = con.execute("SELECT id FROM documento WHERE sha256=?", (d["documento_sha256"],)).fetchone()
            if linha is None:
                raise ValueError(f"documento não registrado: {d['documento_sha256']}")
            doc = linha[0]
        if con.execute("SELECT 1 FROM pagina WHERE documento_id=? AND numero=?", (doc, d["numero"])).fetchone():
            return                                              # já gravada: o texto de uma página nunca muda (idempotência)
        con.execute("INSERT INTO pagina(documento_id, numero, texto_zstd, caracteres, expurgado) VALUES (?,?,?,?,?)",
                    (doc, d["numero"], self._zstd.compress(texto.encode("utf-8")), len(texto), int(d.get("expurgado", 0))))
        rowid = con.execute("INSERT INTO busca_mapa(documento_id, numero) VALUES (?,?)", (doc, d["numero"])).lastrowid
        con.execute("INSERT INTO busca(rowid, texto) VALUES (?,?)", (rowid, texto))

    def _expurgar_leitura(self, con: sqlite3.Connection, d: dict[str, Any]) -> None:
        """R35: a leitura do site sai do banco (as páginas e o índice de busca); o documento (o endereço) e as certidões ficam."""
        doc = d["documento_id"]
        for (rowid,) in con.execute("SELECT rowid FROM busca_mapa WHERE documento_id=?", (doc,)).fetchall():
            con.execute("DELETE FROM busca WHERE rowid=?", (rowid,))
        con.execute("DELETE FROM busca_mapa WHERE documento_id=?", (doc,))
        con.execute("DELETE FROM pagina WHERE documento_id=?", (doc,))

    def _expandir(self, ev: Evento, r: Relatorio) -> None:
        """Um lote (migração): cada evento interno recebe um identificador derivado e estável, para a reaplicação."""
        for n, item in enumerate(ev.dados.get("eventos", [])):
            interno = Evento(id=f"{ev.id}/{n:06d}", tipo=item["tipo"], modulo=item.get("modulo", ev.modulo), em=ev.em,
                             dados=item["dados"], linhagem=Linhagem(**item.get("linhagem", {})))
            self._aplicar_evento(interno, r)

    # ------------------------------------------------------------ recusas e alarmes

    def _recusar(self, ev: Evento, r: Relatorio, motivo: str) -> None:
        if self._guardadas is not None:             # numa remontagem, a recusa só é decidida no fim (`concluir_remontagem`)
            self._guardadas.append((ev, motivo))
            return
        r.recusados.append((ev.id, ev.tipo, motivo))
        if ev.tipo == "alarme.aberto":
            return                                  # nunca entra em laço de alarmes
        if ev.tipo == "execucao.passo" and "FOREIGN KEY" in motivo:
            return   # 02/11/2026: o passo de uma execução que ainda não chegou (em andamento): a cópia seguinte o aplica, sem alarme
        cer = self.bancos.get("cerebro")
        try:                                        # 27/10/2026: um evento recusado tem no máximo um alarme aberto (antes: ×4)
            if cer is not None and cer.execute("SELECT 1 FROM alarme WHERE fechado_em IS NULL AND modulo = 'gravador' AND instr(mensagem, ?) > 0",
                                               (f", {ev.id})",)).fetchone():
                return
            # 23/11/2026 (C-04): a mesma causa (o mesmo tipo de evento e o mesmo motivo) tem um alarme só — 48 recusas iguais
            # abriam 48 alarmes, um por código de evento
            if cer is not None and cer.execute("SELECT 1 FROM alarme WHERE fechado_em IS NULL AND modulo = 'gravador' "
                                               "AND mensagem LIKE ? AND substr(mensagem, instr(mensagem, '): ') + 3) = ?",
                                               (f"evento recusado ({ev.tipo}, %", str(motivo)[:2000])).fetchone():
                return
        except sqlite3.Error:
            pass
        self._abrir_alarme("gravador", f"evento recusado ({ev.tipo}, {ev.id}): {motivo}", "alta", ev.id)

    def _abrir_alarme(self, modulo: str, mensagem: str, gravidade: str, origem: str) -> None:
        dados = {"gravidade": gravidade, "modulo": modulo, "mensagem": mensagem[:2000], "aberto_em": agora()}
        alarme = (self.diario.emitir("alarme.aberto", modulo, dados) if self.diario
                  else Evento(id=f"{origem}!alarme", tipo="alarme.aberto", modulo=modulo, em=agora(), dados=dados))
        self._aplicar_evento(alarme, Relatorio())

    def _cols(self, banco: str, tabela: str) -> set[str]:
        k = (banco, tabela)
        if k not in self._colunas:
            self._colunas[k] = colunas(self.bancos[banco], tabela)
            if not self._colunas[k]:
                raise ValueError(f"tabela inexistente: {banco}.{tabela}")
        return self._colunas[k]
