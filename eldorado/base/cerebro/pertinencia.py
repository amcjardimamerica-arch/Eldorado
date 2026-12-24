"""A Pertinência: decide se cada achado é oportunidade (pelo portão da missão) e mede a saída de cada etapa.

O motor não decide pertinência: ele entrega; a decisão é da base, com o motivo de toda recusa, e volta ao motor
como retorno (para ele aprender).
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import msgspec

from ..nucleo.contratos import Achado, Missao, Retorno
from ..nucleo.eventos import Diario, agora
from ..nucleo.registro import instanciar

VOLTOU = " (voltou à decisão: estava no livro de outro ato, R22)"


class Pertinencia:
    def __init__(self, missao: Missao, diario: Diario):
        self.missao = missao
        self.diario = diario

    def decidir(self, achado: Achado, volta: str = "") -> Retorno:
        injecao = (achado.documento or {}).get("injecao")
        try:
            if injecao:                                              # reprovação automática, antes do portão
                aceito, motivo = False, f"reprovação automática: padrão de injeção de instruções no documento: “{str(injecao)[:200]}”"
            elif (achado.dados or {}).get("sem_livro") and not (achado.dados or {}).get("livro_id"):
                aceito, motivo = False, str(achado.dados["sem_livro"])   # 24/12/2026 (R70): o motor que só acompanha ou só vigia
            else:
                aceito, motivo = self.missao.portao(achado)
        except Exception as e:  # noqa: BLE001 — o portão com erro não aceita nem descarta: barra com o motivo e alarma
            aceito, motivo = False, f"erro no portão: {type(e).__name__}: {e}"
            self.diario.emitir("alarme.aberto", "pertinencia", {"gravidade": "alta", "modulo": "pertinencia", "mensagem": motivo, "aberto_em": agora()})
        decisao, motivo = "aceito" if aceito else "barrado", f"{motivo}{volta}"
        self.diario.emitir("pertinencia.decidida", "pertinencia", {"etapa": "coleta", "referencia": achado.id, "decisao": decisao,
                                                                   "motivo": motivo, "regra": None, "em": agora()})
        return Retorno(achado=achado.id, decisao=decisao, motivo=motivo)

    def medir_etapa(self, etapa: str, entrada: int, saida: int, devolvidos: int = 0) -> dict[str, Any]:
        """A saída de uma etapa: quanto do que entrou seguiu adiante (e quanto foi devolvido)."""
        valor = (saida / entrada) if entrada else None
        dados = {"marcador": f"etapa:{etapa}", "nivel": "componente", "em": agora(), "valor": valor,
                 "ponto": "v" if entrada else "c", "circulo": "c" if valor is None else ("v" if valor > 0 else "a"),
                 "linhas": "c", "motivo": f"entraram {entrada}, seguiram {saida}, devolvidos {devolvidos}"}
        self.diario.emitir("medicao.registrada", "pertinencia", dados)
        return dados


def no_decidir(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó do workflow: decide cada achado recebido; segue adiante só o que foi aceito."""
    p = Pertinencia(instanciar(parametros["missao"], parametros.get("missao_parametros")), contexto.diario)
    aceitos = []
    retornos: dict[str, list[Retorno]] = {}
    if parametros.get("recuperar_pendentes"):                  # 29/10/2026: os achados órfãos voltam à decisão
        ja = {i.get("id") for i in itens}
        dados, limite = Path(parametros.get("dados", "dados")), int(parametros["recuperar_pendentes"])
        itens = list(itens) + [x for x in [*pendentes_sem_decisao(dados, limite), *presos_no_livro_de_outro(dados, p.missao, limite)] if x["id"] not in ja]
    # 03/12/2026 (al-8154, 7 repetições): o ato legislativo que não abre oportunidade já foi à tabela de leis (lei.registrada,
    # em Encaminhamento._entregar), que devolve só a marca {"lei", "motor"}; ela não é achado e não se decide (antes, cada
    # uma virava «item inválido separado» com alarme). Qualquer outro item sem id continua separado com alarme (C-09).
    itens = [i for i in itens if not (isinstance(i, dict) and i.get("lei") and "id" not in i)]
    for item in itens:
        try:
            achado = msgspec.convert({k: v for k, v in item.items() if not k.startswith("_")}, Achado)
        except (msgspec.ValidationError, AttributeError, TypeError) as e:
            # 23/11/2026 (C-09): o item inválido é separado e registrado, com o conteúdo e a origem; os demais seguem (um item
            # sem id derrubava o nó inteiro)
            contexto.diario.emitir("alarme.aberto", "pertinencia", {
                "gravidade": "media", "modulo": "pertinencia", "aberto_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "mensagem": f"item inválido separado na Pertinência ({type(e).__name__}: {str(e)[:120]}); origem: "
                            f"{(item or {}).get('motor') if isinstance(item, dict) else type(item).__name__}; conteúdo: {str(item)[:300]}"})
            continue
        r = p.decidir(achado, item.get("_volta", ""))
        r.fonte = (achado.dados or {}).get("fonte")
        retornos.setdefault(achado.motor, []).append(r)
        if r.decisao == "aceito":
            aceitos.append(item)
    p.medir_etapa("coleta", len(itens), len(aceitos))
    if parametros.get("modulos"):                               # o retorno volta a cada motor, para ele aprender
        from ..nucleo.registro import carregar as carregar_registro
        registro = carregar_registro(parametros["modulos"])
        for motor, lista in retornos.items():
            if motor in registro.ids():
                m = registro.obter(motor)
                if hasattr(m, "estado"):                      # o aprendizado vai ao Cérebro pelo diário da execução
                    m.estado.diario = contexto.diario
                m.aprender(lista)
    return aceitos


def pendentes_sem_decisao(dados: Path, limite: int = 150) -> list[dict[str, Any]]:
    """29/10/2026 (titular: "todos os dados de livros devem ser gravados nos livros"): os achados gravados que ficaram sem
    decisão. O piloto grava o achado no próprio diário e o entrega à passagem; se a passagem é interrompida antes de
    terminar (uma implantação, o apagão da gravação), a regra R09 descarta a passagem inteira — a decisão junto — e o
    achado, já fora da fila de entregas, ficava órfão para sempre ("pendente": 334, desde 24/10), com a informação fora do
    livro. A cada passagem, até `limite` deles voltam à Pertinência (os mais antigos primeiro)."""
    arq = Path(dados) / "biblioteca.db"
    if not arq.exists():
        return []
    con = sqlite3.connect(f"file:{arq}?mode=ro", uri=True)
    try:
        return [_item(r) for r in con.execute(f"SELECT {COLUNAS} FROM achado a WHERE decisao = 'pendente' ORDER BY encontrado_em, rowid LIMIT ?",
                                              (limite,))]
    except sqlite3.Error:
        return []
    finally:
        con.close()


COLUNAS = ("a.id, a.motor, a.encontrado_em, a.link_divulgacao, a.link_oficial, a.titulo, a.publicado_em, a.dados, a.veio_de_copia_arquivada, a.pista")


def _item(linha: tuple) -> dict[str, Any]:
    """A linha do achado gravado, na forma em que a passagem o recebe."""
    i, m, enc, div, ofi, tit, pub, dad, copia, pista = linha[:10]
    try:
        d = json.loads(dad or "{}")
    except ValueError:
        d = {}
    return {"id": i, "motor": m, "encontrado_em": enc or "", "link_divulgacao": div or ofi or "", "link_oficial": ofi, "titulo": tit,
            "publicado_em": pub, "dados": d if isinstance(d, dict) else {}, "veio_de_copia_arquivada": bool(copia), "pista": bool(pista)}


def presos_no_livro_de_outro(dados: Path, missao: Missao, limite: int = 150, hoje: date | None = None) -> list[dict[str, Any]]:
    """24/12/2026 (R22: «os títulos genéricos só pelo link»): até aqui a chave do «Edital de Chamamento Público nº 001/2026» não tinha nada de seu, e
    o ato de uma cidade entrava no livro de outra, sem ninguém o ver (o chamamento de Alto Horizonte para o centro de acolhimento animal, o de
    Cristalina para os catadores). Cada um volta UMA vez à decisão (o motivo guarda a volta) e ganha o livro dele: o que foi achado nos últimos 30
    dias, que a Lei 13.019 manda ficar aberto pelo menos esse tempo, e o de até 60 dias que mostra prazo por vencer."""
    from ..cartorio.identidade import _link, generico, titulo_normal
    from ..missao.portao import aberta
    arq = Path(dados) / "biblioteca.db"
    if not arq.exists():
        return []
    hoje = hoje or date.today()
    con = sqlite3.connect(f"file:{arq}?mode=ro", uri=True)
    out: list[dict[str, Any]] = []
    try:
        for r in con.execute(f"SELECT {COLUNAS}, l.chave, l.link_divulgacao, l.link_oficial, a.rowid, a.livro_id "
                             "FROM achado a JOIN livro l ON l.id = a.livro_id WHERE a.encontrado_em >= ? AND a.decisao = 'aceito' "
                             "AND a.motivo = 'oportunidade' AND a.link_divulgacao NOT IN (ifnull(l.link_divulgacao, ''), ifnull(l.link_oficial, '')) "
                             "ORDER BY a.rowid", ((hoje - timedelta(days=60)).isoformat(),)):
            if not generico(titulo_normal(r[5])) or {_link(u) for u in r[3:5] if u} & {_link(u) for u in r[11:13] if u}:
                continue
            x = _item(r)
            if x["dados"].get("livro_id") or missao.chave(msgspec.convert(x, Achado)) == r[10]:   # a informação pedida para o livro; o ato irmão
                continue
            if con.execute("SELECT MIN(rowid) FROM achado WHERE livro_id = ?", (r[14],)).fetchone()[0] == r[13]:   # foi ele que abriu o livro
                continue
            if x["encontrado_em"][:10] >= (hoje - timedelta(days=30)).isoformat() or aberta({**x["dados"], **x}, hoje.isoformat()):
                out.append({**x, "_volta": VOLTOU})
                if len(out) >= limite:
                    break
    except sqlite3.Error:
        return []
    finally:
        con.close()
    return out

