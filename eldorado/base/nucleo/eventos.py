"""Os eventos: a única forma de escrita do Eldorado.

Cada módulo trabalha e grava eventos; só o gravador aplica os eventos aos bancos. O catálogo diz, para cada tipo,
em qual banco e tabela ele é aplicado e com qual operação. Um tipo fora do catálogo é recusado na criação.

O diário guarda os eventos de cada execução num arquivo que só recebe acréscimos (eventos/AAAA/MM/DD/<execução>.jsonl).
"""

from __future__ import annotations

import fcntl
import gzip
import heapq
import json
import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterator

import msgspec

from .contratos import Linhagem

VERSAO_CATALOGO = 1


class Evento(msgspec.Struct, kw_only=True, omit_defaults=True):
    id: str
    tipo: str
    modulo: str
    em: str
    dados: dict[str, Any]
    linhagem: Linhagem = Linhagem()
    versao: int = VERSAO_CATALOGO


# os níveis que o banco aceita em cerebro.medicao — o mesmo CHECK do esquema (a trava test_contrato_eventos confere os dois)
NIVEIS_MEDICAO = frozenset({"arquivo", "componente", "parte", "sistema", "motor"})


@dataclass(frozen=True)
class Alvo:
    banco: str  # 'biblioteca', 'especial', 'cerebro'
    tabela: str
    operacao: str  # 'inserir', 'inserir_se_novo', 'atualizar', 'inserir_ou_atualizar', 'pagina', 'expandir', 'vencer'…
    chave: tuple[str, ...] = ()  # colunas que identificam a linha (atualizar e inserir_ou_atualizar)
    mapa: Callable[[dict[str, Any]], dict[str, Any]] | None = field(default=None, compare=False)


def _rotulo(d: dict[str, Any]) -> dict[str, Any]:
    return {"referencia": d["livro_id"], "origem": d["origem"], "decisao": d["decisao"], "em": d["em"]}


def _decisao_no_achado(d: dict[str, Any]) -> dict[str, Any]:
    return {"id": d["referencia"], "decisao": d["decisao"], "motivo": d.get("motivo")}


def _passaporte(d: dict[str, Any]) -> dict[str, Any]:
    return {"livro_id": d["livro_id"], "fase": d["para"], "entrou_em": d["em"]}


def _resumo(x: Any) -> Any:
    """O resumo de uma entrada ou saída de passo: quantos itens e os identificadores; nunca o conteúdo (titular, 24/10/2026:
    o Cérebro jamais guarda livros; o conteúdo fica só no diário da execução, que é o que a retomada lê)."""
    if not isinstance(x, list):
        return None
    ids = [str(i.get("id") or i.get("livro") or i.get("livro_id") or "")[:60] for i in x if isinstance(i, dict)]
    r = {"itens": len(x), "ids": [i for i in ids if i][:20]}
    falhas = [i for i in x if isinstance(i, dict) and i.get("erro")]  # da falha: só a mensagem e os arquivos do erro (o monitoramento)
    if falhas:
        r["erro"] = str(falhas[0]["erro"])[:300]
        r["arquivos_do_erro"] = [str(a) for a in (falhas[0].get("arquivos_do_erro") or [])][:12]
    return r


def _passo(d: dict[str, Any]) -> dict[str, Any]:
    # 30/10/2026: a entrada já vem resumida no evento ({"itens": n}); os eventos antigos trazem a lista inteira
    ent = d.get("entrada")
    return {**d, "entrada": ent if isinstance(ent, dict) else _resumo(ent), "saida": _resumo(d.get("saida"))}


def _so(*colunas: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    return lambda d: {c: d[c] for c in colunas if c in d}


B, C = "biblioteca", "cerebro"
E = B  # as empresas vivem na Biblioteca (titular, 24/10/2026)


def _so_pessoa_fisica(d: dict[str, Any]) -> dict[str, Any]:
    """R61 (titular, 18/11 e 25/11/2026): a saída da pessoa física é a EXCLUSÃO LÓGICA (a linha fica, R35) e só vale para o
    identificador interno «E0:» — qualquer outra chave é recusada."""
    if not str(d.get("cnpj") or "").startswith("E0:"):
        raise ValueError(f"só a pessoa física (E0:) sai do cadastro de empresas: {d.get('cnpj')}")
    return {"cnpj": d["cnpj"], "excluida_em": d["em"], "motivo_exclusao": d.get("motivo")}
CATALOGO: dict[str, tuple[Alvo, ...]] = {
    # Regência, fluxo e medição (cerebro.db)
    "plano.criado": (Alvo(C, "plano", "inserir"),),
    "acionamento.feito": (Alvo(C, "acionamento", "inserir"),),
    "execucao.iniciada": (Alvo(C, "execucao", "inserir"),),
    "execucao.concluida": (Alvo(C, "execucao", "atualizar", ("id",), _so("id", "fim", "estado")),),
    "execucao.retomada": (Alvo(C, "execucao", "atualizar", ("id",), _so("id", "estado")),),
    "execucao.passo": (Alvo(C, "execucao_passo", "inserir", mapa=_passo),),  # só o resumo: o Cérebro não guarda livros
    "chamada.recibo": (Alvo(C, "recibo", "inserir"),),
    "motor.execucao": (Alvo(C, "execucao_motor", "inserir"),),
    # o aprendizado dos motores, entregue ao Cérebro (nenhum motor tem banco; titular, 24/10/2026)
    "motor.entregue": (Alvo(C, "motor_entregue", "inserir_se_novo"),),
    "motor.fonte": (Alvo(C, "motor_fonte", "inserir_ou_atualizar", ("motor", "nome")),),
    "motor.assinatura": (Alvo(C, "motor_assinatura", "inserir_ou_atualizar", ("motor", "fonte")),),
    "motor.mapa": (Alvo(C, "motor_mapa_dominio", "somar_vistas", ("motor", "dominio")),),   # 24/12/2026: só os endereços novos
    "motor.alvo": (Alvo(C, "motor_alvo_mudanca", "inserir_se_novo"),),
    "motor.retorno": (Alvo(C, "motor_retorno", "inserir_se_novo"),),
    "documento.relido": (Alvo(C, "releitura", "inserir_ou_atualizar", ("documento_id",)),),  # a tentativa da releitura (aprendizado)
    # o aprendizado do Espião, pelos eventos (24/10/2026: a sala não via as missões gravadas direto no arquivo)
    "espiao.familia": (Alvo(C, "espiao_familia", "inserir_ou_atualizar", ("nome",)),),
    "espiao.consulta": (Alvo(C, "espiao_consulta", "inserir_ou_atualizar", ("texto",)),),
    "espiao.missao": (Alvo(C, "espiao_missao", "inserir"),),
    "espiao.objetivo": (Alvo(C, "espiao_objetivo", "inserir_ou_atualizar", ("id",)),),   # C-07: a fila de objetivos
    "espiao.rota": (Alvo(C, "espiao_rota", "inserir_ou_atualizar", ("nome",)),),
    "sala.medida": (Alvo(C, "sala_medicao", "inserir_ou_atualizar", ("chave",)),),  # a sala como parâmetro do funcionamento
    "arquivos.medidos": (Alvo(C, "medicao_arquivos", "inserir_ou_atualizar", ("chave",)),),  # o monitoramento de cada arquivo
    # 29/10/2026: o nível "etapa" (o medidor de memória por etapa, implantado às 08:57) vira "componente": o banco só aceita
    # arquivo, componente, parte, sistema e motor; sem isso os eventos já gravados seriam recusados para sempre.
    # 07/11/2026: o mesmo erro voltou com "aprendizado" (o ciclo dos pilotos, 390 eventos recusados desde 06/11 23:00).
    # Os eventos JÁ GRAVADOS com um nível fora da lista entram como "componente" (o Cérebro é remontado com a telemetria e
    # os alarmes se fecham sozinhos); os NOVOS são barrados onde nascem pelo contrato dos eventos (contrato_eventos.py).
    "medicao.registrada": (
        Alvo(
            C,
            "medicao",
            "inserir_ou_atualizar",
            ("marcador", "nivel", "em"),
            lambda d: d if d.get("nivel") in NIVEIS_MEDICAO else {**d, "nivel": "componente"},
        ),
    ),
    "maquina.leitura": (Alvo(C, "maquina", "inserir_se_novo"),),
    "cobertura.dia": (Alvo(C, "cobertura_dia", "inserir_ou_atualizar", ("dia",)),),
    "agenda.definida": (Alvo(C, "agenda", "inserir_ou_atualizar", ("modulo", "janela_inicio")),),
    "dominio.aprendido": (Alvo(C, "dominio", "inserir_ou_atualizar", ("dominio",)),),
    "modulo.registrado": (Alvo(C, "modulo", "inserir_ou_atualizar", ("id",)),),
    "workflow.versao": (Alvo(C, "workflow", "inserir_ou_atualizar", ("id", "versao")),),
    "alarme.aberto": (Alvo(C, "alarme", "inserir"),),
    "alarme.fechado": (Alvo(C, "alarme", "fechar", ("id",)),),         # R62: pela assinatura do alarme
    # o Comandante e o Aprendizado (25/10/2026): a execução e o aprendizado no Arquivo do Cérebro
    "comandante.decidiu": (Alvo(C, "comandante_decisao", "inserir"),),
    "comandante.avaliada": (Alvo(C, "comandante_decisao", "avaliar", ("em", "etapa", "alvo")),),   # R62: pela assinatura da decisão
    "parametro.definido": (Alvo(C, "parametro", "inserir_se_novo"),),
    "conferencia.agendada": (Alvo(C, "conferencia", "inserir"),),
    "conferencia.feita": (Alvo(C, "conferencia", "atualizar", ("id",), _so("id", "estado", "conferida_em")),),
    "skill.registrada": (Alvo(C, "skill", "inserir_se_novo"),),
    "skill.atualizada": (Alvo(C, "skill", "atualizar", ("nome",), _so("nome", "descricao", "caminho", "versao", "atualizada_em")),),
    "skill.usada": (Alvo(C, "skill", "atualizar", ("nome",), _so("nome", "usos", "sucessos", "falhas", "ultimo_uso")),),
    "skill.estado": (Alvo(C, "skill", "atualizar", ("nome",), _so("nome", "estado", "atualizada_em")),),
    "grafo.ligado": (Alvo(C, "grafo_aresta", "inserir_ou_atualizar", ("origem", "destino", "tipo")),),
    "memoria.registrada": (Alvo(C, "memoria", "inserir"),),
    "memoria.expirada": (Alvo(C, "memoria", "apagar", ("tabela", "ref")),),   # o histórico até 24/12/2026 (uma linha por evento)
    "memoria.vencida": (Alvo(C, "memoria", "vencer", ("em",)),),   # 24/12/2026: tudo o que é anterior à data, num evento só
    "memoria.ponteiro": (Alvo(C, "memoria_ponteiro", "inserir_ou_atualizar", ("tabela",)),),
    "regra.registrada": (Alvo(C, "regra", "inserir_se_novo"),),  # idempotente: a regra já registrada não se repete (25/10/2026)
    "regra.substituida": (Alvo(C, "regra", "atualizar", ("id",), _so("id", "vigente", "substituida_por")),),
    # 09/11/2026: a mesma versão é o mesmo modelo (medido duas vezes no mesmo minuto) — entra sem recusa nem alarme
    "modelo.treinado": (Alvo(C, "modelo", "inserir_se_novo"),),
    "aprendizado.registrado": (Alvo(C, "aprendizado_temporario", "inserir"),),
    "aprendizado.promovido": (Alvo(C, "aprendizado_permanente", "inserir"),),
    "aprendizado.arquivado": (Alvo(C, "aprendizado_permanente", "atualizar", ("id",), _so("id", "arquivado")),),
    "aprendizado.usado": (Alvo(C, "aprendizado_temporario", "atualizar", ("id",), _so("id", "usos", "resultado")),),
    "aprendizado.expirado": (Alvo(C, "aprendizado_temporario", "apagar", ("id",)),),
    # Pertinência: a decisão fica no Cérebro e no próprio achado
    # 09/11/2026: o achado sem livro pode já ter saído no expurgo (R35) quando a decisão chega — a decisão fica registrada e
    # a atualização do achado ausente não vira alarme (eram recusas repetidas a cada aplicação)
    "pertinencia.decidida": (Alvo(C, "decisao_pertinencia", "inserir"), Alvo(B, "achado", "atualizar_se_existe", ("id",), _decisao_no_achado)),
    # Coleta e Cartório (biblioteca.db)
    "achado.entregue": (Alvo(B, "achado", "inserir_se_novo"),),
    "documento.registrado": (Alvo(B, "documento", "inserir_ou_atualizar", ("sha256",)),),
    "pagina.gravada": (Alvo(B, "pagina", "pagina"),),
    "leitura.expurgada": (Alvo(B, "pagina", "expurgar_leitura"),),
    # R35: o que não virou livro sai da Biblioteca; o registro do descarte (sem conteúdo) fica no Cérebro
    "achado.descartado": (Alvo(C, "achado_descartado", "inserir_ou_atualizar", ("id",)), Alvo(B, "achado", "descartar_achado")),
    "documento.descartado": (Alvo(B, "documento", "descartar_documento"),),   # R35: a leitura sai do banco; o endereço do documento fica
    "livro.criado": (Alvo(B, "livro", "inserir"),),
    "livro.vinculado": (Alvo(B, "achado", "atualizar", ("id",), lambda d: {"id": d["achado_id"], "livro_id": d["livro_id"]}),),
    "livro.unido": (Alvo(B, "uniao", "inserir_se_novo"),),  # idempotente: o mesmo par unido de novo não é erro (25/10/2026)
    "livro.situacao": (Alvo(B, "livro", "atualizar", ("id",), _so("id", "situacao", "atualizado_em")),),
    "livro.links": (Alvo(B, "livro", "atualizar", ("id",), _so("id", "link_divulgacao", "link_oficial", "atualizado_em")),),
    "livro.titulo": (Alvo(B, "livro", "atualizar", ("id",), _so("id", "titulo", "atualizado_em")),),   # 25/12/2026: a edição nova no nome do programa
    "livro.passagem": (Alvo(B, "passagem", "inserir"), Alvo(B, "passaporte", "inserir_ou_atualizar", ("livro_id",), _passaporte)),
    "livro.excluido_logicamente": (
        Alvo(
            B,
            "livro",
            "atualizar",
            ("id",),
            lambda d: {
                "id": d["id"],
                "situacao": "excluido",
                "justificativa_exclusao": d.get("justificativa_exclusao"),
                "atualizado_em": d["atualizado_em"],
            },
        ),
    ),
    # 07/11/2026: a tentativa com a mesma chave (livro, etapa, ferramenta, número) já registrada não é recusada — é a mesma
    # tentativa (os 17 eventos antigos numerados sempre como 1 abriam alarme); os emissores numeram pelas anteriores
    "tentativa.registrada": (Alvo(B, "tentativa", "inserir_se_novo"),),
    "certidao.gravada": (Alvo(B, "certidao", "inserir"),),
    # 24/12/2026 (R62): a contestação leva o livro e a prova da certidão; o número da linha só vale no banco que o deu. As de 25 a 31/12 levam o
    # livro, o item e o valor (gravador._certidao_pela_identidade), e as mais antigas, só o número
    "certidao.contestada": (Alvo(B, "certidao", "contestar", ("id",), _so("id", "situacao", "livro_id", "prova", "item", "valor")),),
    "livro.legislacao": (Alvo(B, "livro_lei", "inserir_ou_atualizar", ("livro_id", "lei_id")),),
    "livro.decupado": (Alvo(B, "livro_dados", "inserir_ou_atualizar", ("livro_id",)),),
    "livro.origem": (Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "origem", "origem_motivo")),),
    "livro.escada": (Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "escada")),),
    "livro.esfera": (Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "esfera")),),
    # 01/11/2026: a UF e o município corrigidos pelas provas do livro (a certidão de Território, o site, o órgão)
    "livro.localizado": (Alvo(B, "livro", "atualizar", ("id",), lambda d: {"id": d["livro_id"], "uf": d.get("uf")}),
                         Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "uf", "municipio"))),
    "livro.base": (
        Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "base_classe", "base_buscar", "base_tentativas", "base_ultima")),
    ),
    "livro.codigo": (Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "codigo")),),  # o código da oportunidade
    "livro.indice": (Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "indice")),),  # R69: prazo · local · objeto · valor
    # 16/11/2026: o livro de ouro — o código novo, o número e o ano do edital, a classificação (o código antigo dá lugar ao novo)
    "livro.tipo": (Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "tipo_livro")),),   # R60: edital ou mecanismo
    "livro.ouro": (Alvo(B, "livro_dados", "atualizar", ("livro_id",),
                        _so("livro_id", "codigo_ouro", "codigo", "edital_numero", "edital_ano", "catalogo_ouro")),),
    "livro.prazo": (Alvo(B, "livro_dados", "atualizar", ("livro_id",), _so("livro_id", "situacao_prazo")),),
    # 01/11/2026: as datas de inscrição validadas fora do Cartório (os migrados do Eldorado0 avaliados pelo Chrome)
    "livro.datas": (Alvo(B, "livro_dados", "atualizar", ("livro_id",),
                         _so("livro_id", "inscricao_inicio", "inscricao_fim", "situacao_prazo")),),  # o prazo pela passagem do tempo
    "selo.calculado": (Alvo(B, "livro", "atualizar", ("id",), _so("id", "estrela", "selo_livro", "informacoes_validadas", "atualizado_em")),),
    "relatorio.etapa": (Alvo(B, "relatorio_etapa", "inserir"),),
    "analise.rede": (Alvo(B, "analise_rede", "inserir"),),
    "veredito.gravado": (Alvo(B, "veredito", "inserir"), Alvo(C, "rotulo", "inserir_ou_atualizar", ("referencia", "origem", "em"), _rotulo)),
    "previsao.calculada": (Alvo(B, "previsao", "inserir_ou_atualizar", ("livro_id",)),),
    "alerta.preditivo": (Alvo(B, "previsao", "atualizar", ("livro_id",), _so("livro_id", "alerta_em")),),
    "transferencia.feita": (Alvo(B, "transferencia", "inserir"),),
    "lei.registrada": (Alvo(B, "lei", "inserir_ou_atualizar", ("id",)),),
    # as empresas e os incentivos (na Biblioteca, biblioteca.db)
    "empresa.registrada": (Alvo(E, "empresa", "inserir_ou_atualizar", ("cnpj",)),),
    "incentivo.registrado": (Alvo(E, "incentivo", "inserir"),),
    "ranking.calculado": (Alvo(E, "ranking", "inserir"),),
    "oportunidade_empresa.registrada": (Alvo(E, "oportunidade_empresa", "inserir_ou_atualizar", ("id",)),),
    "vinculo_livro.registrado": (Alvo(E, "vinculo_livro", "inserir_ou_atualizar", ("cnpj", "livro_id", "papel")),),
    "aprofundamento.registrado": (Alvo(E, "aprofundamento", "inserir"),),
    # 18/11/2026 (titular): a pesquisa das empresas — o perfil completo e as correções do cadastro (site, razão social, UF)
    "empresa.perfil": (Alvo(E, "empresa_perfil", "inserir_ou_atualizar", ("cnpj",)),),
    "empresa.corrigida": (Alvo(E, "empresa", "atualizar", ("cnpj",), _so("cnpj", "razao_social", "uf", "site", "tipo", "atualizada_em")),),
    # 25/11/2026 (R61, decisões da titular de 18/11): a pessoa física sai do cadastro (só o identificador interno «E0:»); o
    # registro sem CNPJ fica na lista «a identificar»
    "empresa.retirada": (Alvo(E, "empresa", "atualizar", ("cnpj",), _so_pessoa_fisica),),
    "empresa.a_identificar": (Alvo(E, "empresa_a_identificar", "inserir_ou_atualizar", ("nome",)),),
    # Migração do Eldorado0 (temporária): um lote de eventos dentro de um evento
    "importacao.lote": (Alvo("*", "*", "expandir"),),
}


class EventoInvalido(Exception):
    pass


_contador = 0
_trava = threading.Lock()


def novo_id() -> str:
    """Identificador que preserva a ordem de criação (nanossegundos + contador + sufixo aleatório)."""
    global _contador
    with _trava:
        _contador = (_contador + 1) % 1_000_000
        n = _contador
    return f"{time.time_ns():020d}-{n:06d}-{uuid.uuid4().hex[:8]}"


def agora() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def criar(tipo: str, modulo: str, dados: dict[str, Any], linhagem: Linhagem | None = None) -> Evento:
    if tipo not in CATALOGO:
        raise EventoInvalido(f"tipo de evento fora do catálogo: {tipo}")
    if not modulo:
        raise EventoInvalido("todo evento precisa do módulo que o emitiu")
    if not isinstance(dados, dict):
        raise EventoInvalido("os dados do evento devem ser um dicionário")
    return Evento(id=novo_id(), tipo=tipo, modulo=modulo, em=agora(), dados=dados, linhagem=linhagem or Linhagem())


def _converter(obj: Any) -> Any:
    """Números de bibliotecas numéricas (NumPy e afins) viram números comuns; o resto é erro (nunca descartado)."""
    item = getattr(obj, "item", None)
    if callable(item):
        return item()
    raise NotImplementedError(f"tipo não serializável no evento: {type(obj).__name__}")


_enc = msgspec.json.Encoder(enc_hook=_converter)
_dec = msgspec.json.Decoder(Evento)


RELEEM = {"importacao-eldorado0"}  # os diários de nome fixo que relêem o próprio histórico (ficam num arquivo só)
PARTE_MAX = 60 * 1024 * 1024  # 29/10/2026: acima disso, o diário abre a parte seguinte (<execução>-2.jsonl…): o GitHub
# recusa arquivo acima de 100 MB, e a gravação inteira caía (o Espião de 25/10 chegou a 99,9 MB)


def _acrescentar(arquivo: Path, linha: bytes) -> None:
    """24/12/2026: o processo que morre no meio de uma escrita deixa meia linha no fim do diário do dia, e o evento seguinte era emendado nela:
    com uma linha corrompida no meio do arquivo, nenhum ciclo aplica mais nenhum evento. A metade sai (nunca foi confirmada a quem a emitiu); o
    evento inteiro, só sem a quebra no fim, fica. A vez (flock) é porque dois fios podem ter o mesmo arquivo aberto: sem ela, a linha que o outro
    ainda está escrevendo pareceria uma metade abandonada."""
    with open(arquivo, "a+b") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        if fim := f.seek(0, os.SEEK_END):
            f.seek(fim - 1)
            if f.read(1) != b"\n":
                f.seek(0)
                ultima = f.read().rpartition(b"\n")[2]
                try:
                    _dec.decode(ultima)
                    linha = b"\n" + linha
                except msgspec.DecodeError:
                    f.truncate(fim - len(ultima))
        f.write(linha)
        f.flush()
        os.fsync(f.fileno())


class Diario:
    """Os eventos de uma execução, num arquivo que só recebe acréscimos (dividido em partes de até 60 MB)."""

    def __init__(self, pasta: str | Path, execucao: str | None = None):
        """Abre o diário de uma execução. Se a execução já tem diário (retomada), continua no mesmo arquivo."""
        self.pasta = Path(pasta)
        self.execucao = execucao or novo_id()
        # 29/10/2026: o diário de NOME FIXO (o Espião, o Interceptador, o Comandante, a máquina…) só escreve: vai para o
        # arquivo do dia (antes ficava no do primeiro dia em que foi criado: o do Espião de 25/10 chegou a 99,9 MB) e troca
        # de arquivo na virada do dia. O de execução (a passagem, que relê para retomar) e a importação seguem como antes.
        self.por_dia = bool(execucao) and not execucao[:1].isdigit() and execucao not in RELEEM
        self._dia = datetime.now(timezone.utc).date()
        existente = None
        if self.por_dia:
            hoje = self.pasta / f"{self._dia:%Y}" / f"{self._dia:%m}" / f"{self._dia:%d}" / f"{self.execucao}.jsonl"
            existente = hoje if hoje.exists() else None
        elif execucao and self.pasta.exists():
            existente = next(self.pasta.rglob(f"{self.execucao}.jsonl"), None)
        if existente:
            partes = sorted(existente.parent.glob(f"{self.execucao}-[0-9]*.jsonl"), key=lambda a: int(a.stem.rsplit("-", 1)[1]))
            self.arquivo = partes[-1] if partes else existente
        else:
            d = datetime.now(timezone.utc)
            self.arquivo = self.pasta / f"{d:%Y}" / f"{d:%m}" / f"{d:%d}" / f"{self.execucao}.jsonl"
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        self._trava = threading.Lock()

    def _partes(self) -> list[Path]:
        base = self.arquivo.parent / f"{self.execucao}.jsonl"
        extras = sorted(self.arquivo.parent.glob(f"{self.execucao}-[0-9]*.jsonl"), key=lambda a: int(a.stem.rsplit("-", 1)[1]))
        return [a for a in [base, *extras] if a.exists()]

    def eventos(self) -> list[Evento]:
        """Os eventos já gravados nesta execução (todas as partes), na ordem."""
        partes = self._partes()
        op = pasta_operacao(self.pasta)   # 01/11/2026: os passos e os recibos desta execução (a retomada e a medição os leem)
        if op.exists():   # 02/11/2026: também as partes e os dias anteriores já compactados (.jsonl.gz) pela retenção
            partes += sorted(a for a in op.rglob(f"{self.execucao}*.jsonl*")
                             if re.fullmatch(re.escape(self.execucao) + r"(-\d+)?\.jsonl(\.gz)?", a.name))
        evs = [_dec.decode(linha) for a in partes for linha in _linhas(a) if linha.strip()]
        return sorted(evs, key=lambda e: e.id)

    def gravar(self, evento: Evento) -> Evento:
        linha = _enc.encode(evento) + b"\n"
        if evento.tipo in TIPOS_EFEMEROS:   # R35: a leitura do site nunca entra no histórico (o diário efêmero, apagado depois)
            return self._gravar_efemero(evento, linha)
        if evento.tipo in TIPOS_OPERACAO:   # 01/11/2026: a telemetria vai ao Cérebro (completa), fora do histórico permanente
            return self._gravar_efemero(evento, linha, pasta_operacao(self.pasta))
        with self._trava:
            if self.por_dia and datetime.now(timezone.utc).date() != self._dia:  # a virada do dia: o arquivo do novo dia
                self._dia = datetime.now(timezone.utc).date()
                self.arquivo = self.pasta / f"{self._dia:%Y}" / f"{self._dia:%m}" / f"{self._dia:%d}" / f"{self.execucao}.jsonl"
                self.arquivo.parent.mkdir(parents=True, exist_ok=True)
            if self.arquivo.exists() and self.arquivo.stat().st_size + len(linha) > PARTE_MAX:
                n = len(self._partes()) + 1
                self.arquivo = self.arquivo.parent / f"{self.execucao}-{n}.jsonl"
        with self._trava:
            _acrescentar(self.arquivo, linha)
        return evento

    def _gravar_efemero(self, evento: Evento, linha: bytes, pasta: Path | None = None) -> Evento:
        d = datetime.now(timezone.utc).date()
        arq = (pasta or pasta_efemera(self.pasta)) / f"{d:%Y}" / f"{d:%m}" / f"{d:%d}" / f"{self.execucao}.jsonl"
        arq.parent.mkdir(parents=True, exist_ok=True)
        with self._trava:
            _acrescentar(arq, linha)
        return evento

    def emitir(self, tipo: str, modulo: str, dados: dict[str, Any], linhagem: Linhagem | None = None) -> Evento:
        # 07/11/2026: o contrato dos eventos — o valor que o banco recusaria é barrado onde nasce (estrito nos testes)
        from .contrato_eventos import conferir

        conferir(tipo, modulo, dados)
        return self.gravar(criar(tipo, modulo, dados, linhagem))


# R35 (titular, 30/10/2026 — a trava absoluta dos dados): o sistema não é repositório de sites nem de arquivos. O texto lido
# de um site (a página) é EFÊMERO: vai para dados/leitura_efemera/ (nunca para o histórico, nunca para o repositório), serve
# ao Cartório para certificar e é expurgado do banco em seguida. Ficam o texto da oportunidade (os dados do livro e as
# certidões, com o trecho literal do edital) e os endereços (o site oficial e o de divulgação).
TIPOS_EFEMEROS = frozenset({"pagina.gravada"})
EFEMERO = "leitura_efemera"
# 01/11/2026 (titular): "o Comandante precisa ter dados para implementar as melhorias; armazenar no Cérebro com a regra
# de 30 dias". A telemetria da operação (as medições, as decisões do Comandante, os passos, as fotografias da Sala e dos
# arquivos, a memória e os recibos) fica na pasta operacao/, GUARDADA no repositório e separada do histórico (o alerta da
# Sala mede só o histórico): o Cérebro é remontado com ela a cada execução. Os dias passados são compactados (.jsonl.gz)
# e os de mais de 30 dias saem. (Na primeira versão a pasta ficava fora do repositório e as decisões se perdiam a cada
# execução: as avaliações delas, que ficaram no histórico, eram recusadas — os alertas "evento recusado
# (comandante.avaliada…)" da Sala.)
TIPOS_OPERACAO = frozenset({"medicao.registrada", "comandante.decidiu", "execucao.passo", "arquivos.medidos", "sala.medida",
                            "memoria.registrada", "memoria.vencida", "chamada.recibo"})
OPERACAO = "operacao"


def pasta_operacao(pasta_eventos: str | Path) -> Path:
    """A telemetria: ao lado do histórico (eventos/), guardada no repositório, 30 dias."""
    return Path(pasta_eventos).parent / OPERACAO


def pasta_efemera(pasta_eventos: str | Path) -> Path:
    """O diário efêmero das leituras: dentro da pasta de dados, ao lado do histórico (fora do repositório)."""
    return Path(pasta_eventos).parent / "dados" / EFEMERO


class OrigemPorArquivo:
    """24/12/2026: de que arquivo veio cada evento, sem guardar um registro por evento (com 8,9 milhões de eventos, mais de
    1 GB de memória; e só os recusados — um, hoje — são consultados). Guarda a faixa de identificadores de cada arquivo e, na
    consulta, confere no próprio arquivo (cada um lido uma vez, por mais eventos que se procurem)."""

    def __init__(self) -> None:
        self._faixas: dict[str, list[str]] = {}

    def __setitem__(self, evento: str, arquivo: str) -> None:
        f = self._faixas.get(arquivo)
        if f is None:
            self._faixas[arquivo] = [evento, evento]
        elif evento < f[0]:
            f[0] = evento
        elif evento > f[1]:
            f[1] = evento

    def arquivos_de(self, eventos: set[str]) -> set[str]:
        """Os arquivos em que algum destes eventos aparece."""
        achados: set[str] = set()
        for arquivo, (menor, maior) in self._faixas.items() if eventos else ():
            na_faixa = [e for e in eventos if menor <= e <= maior]
            try:
                conteudo = b"" if not na_faixa else gzip.decompress(Path(arquivo).read_bytes()) if arquivo.endswith(".gz") else Path(arquivo).read_bytes()
            except OSError:
                continue
            if any(e.encode() in conteudo for e in na_faixa):
                achados.add(arquivo)
        return achados


class MarcaAplicados:
    """11/11/2026 (reanálise da Sala): a marca dos arquivos de eventos JÁ APLICADOS por inteiro (dados/aplicados.json):
    o caminho e o tamanho de cada um. A reaplicação pula o arquivo com o mesmo tamanho e relê o que cresceu (o gravador
    ignora o evento já aplicado, então reler nunca duplica). A marca só vale junto dos bancos em que foi feita: ela guarda
    quantos eventos cada banco tinha aplicado; se o banco de agora tem menos (outro banco, ou um banco reposto), a marca é
    ignorada e tudo é reaplicado. O arquivo com evento recusado não é marcado (é relido na próxima vez)."""

    NOME = "aplicados.json"

    def __init__(self, dados: str | Path, bancos: dict):
        self.caminho, self.bancos = Path(dados) / self.NOME, bancos
        self.ja: dict[str, int] = {}
        self.origem = OrigemPorArquivo()
        self.lidos: dict[str, int] = {}
        try:
            m = json.loads(self.caminho.read_text(encoding="utf-8"))
            if all(self._aplicados(n) >= int(q) for n, q in (m.get("bancos") or {"?": 1}).items()):
                self.ja = {str(k): int(v) for k, v in (m.get("arquivos") or {}).items()}
        except (OSError, ValueError, TypeError, KeyError):
            self.ja = {}

    def _aplicados(self, nome: str) -> int:
        try:
            return int(self.bancos[nome].execute("SELECT COUNT(*) FROM evento_aplicado").fetchone()[0])
        except Exception:  # noqa: BLE001 — sem o banco ou sem a tabela, a marca não vale
            return -1

    @property
    def pulados(self) -> int:
        return len([a for a in self.ja if a not in self.lidos])

    def gravar(self, recusados: list | None = None) -> None:
        ruins = self.origem.arquivos_de({str(r[0]).split("/")[0] for r in (recusados or [])})
        arquivos = {**self.ja, **{a: t for a, t in self.lidos.items() if a not in ruins}}
        for a in ruins:
            arquivos.pop(a, None)
        nomes = {id(c): n for n, c in self.bancos.items()}                      # (a Biblioteca aparece com dois nomes)
        m = {"em": agora(), "bancos": {n: self._aplicados(n) for n in nomes.values()}, "arquivos": arquivos}
        tmp = self.caminho.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.caminho)
        except OSError:
            pass


def _linhas(a: Path) -> list[bytes]:
    """As linhas de um arquivo de eventos. 24/12/2026: a última, sem a quebra no fim e ilegível, ainda está sendo escrita (ou foi cortada
    junto do processo que a escrevia): não é um evento ainda, e o arquivo é relido quando crescer. A linha que terminou e está
    corrompida continua a ser erro."""
    bruto = gzip.decompress(a.read_bytes()) if a.name.endswith(".gz") else a.read_bytes()
    linhas = bruto.splitlines()
    if linhas and not bruto.endswith(b"\n"):
        try:
            _dec.decode(linhas[-1])
        except msgspec.DecodeError:
            linhas.pop()
    return linhas


def ler(pasta: str | Path, desde: float | None = None, pular: dict[str, int] | None = None, origem: Any = None,
        lidos: dict[str, int] | None = None) -> Iterator[Evento]:
    """Lê os eventos da pasta, na ordem de criação. Linha corrompida levanta EventoInvalido (nunca é ignorada).
    desde (29/10/2026): só os arquivos modificados a partir desse instante (a aplicação dentro da passagem lia o histórico
    inteiro — ~600 mil eventos — em cada etapa de aplicar: a memória ia de 1,1 GB a 2,9 GB numa etapa)."""
    arquivos = sorted(a for a in Path(pasta).rglob("*.jsonl") if desde is None or a.stat().st_mtime >= desde)
    ef = pasta_efemera(pasta)   # R35: as leituras efêmeras DEPOIS do histórico (o documento é registrado antes da leitura)
    if ef.exists() and ef != Path(pasta):
        arquivos += sorted(a for a in ef.rglob("*.jsonl") if desde is None or a.stat().st_mtime >= desde)
    op = pasta_operacao(pasta)   # 01/11/2026: a telemetria (aplicada ao Cérebro, fora do histórico; os dias passados em .gz)
    if op.exists() and op != Path(pasta):
        # 05/11/2026: o .jsonl que já tem a cópia .gz ao lado não é lido de novo (o mesmo conteúdo; só repetia eventos)
        arquivos += sorted(a for a in op.rglob("*.jsonl*") if a.name.endswith((".jsonl", ".jsonl.gz"))
                           and not (a.name.endswith(".jsonl") and a.with_name(a.name + ".gz").exists()) and (desde is None or a.stat().st_mtime >= desde))
    eventos: list[Evento] = []
    for a in arquivos:
        if pular is not None or lidos is not None:              # 11/11/2026: só os arquivos novos ou que cresceram
            try:
                tam = a.stat().st_size                           # o tamanho ANTES da leitura (o que for escrito depois é relido)
            except OSError:
                continue
            if pular and pular.get(str(a)) == tam:
                continue
            if lidos is not None:
                lidos[str(a)] = tam
        for n, linha in enumerate(_linhas(a), 1):
            if not linha.strip():
                continue
            try:
                ev = _dec.decode(linha)
            except msgspec.DecodeError as e:
                raise EventoInvalido(f"{a.name}, linha {n}: {e}") from e
            if ev.tipo not in CATALOGO:
                raise EventoInvalido(f"{a.name}, linha {n}: tipo fora do catálogo: {ev.tipo}")
            if origem is not None:
                origem[ev.id] = str(a)
            eventos.append(ev)
    eventos.sort(key=lambda e: e.id)
    return iter(eventos)


# 24/12/2026: acima disto a leitura inteira não cabe na máquina (2,9 GB de eventos ocupavam mais de 13 GB de memória e a
# remontagem dos bancos era encerrada pelo sistema); a partir daqui os arquivos são lidos aos poucos, na mesma ordem
LIMITE_LEITURA_INTEIRA = 300 * 2**20


def _arquivos_de_eventos(pasta: str | Path) -> list[Path]:
    """Os arquivos do histórico, das leituras efêmeras e da telemetria (o .jsonl que já tem a cópia .gz ao lado fica de fora)."""
    arquivos = list(Path(pasta).rglob("*.jsonl"))
    ef, op = pasta_efemera(pasta), pasta_operacao(pasta)
    if ef.exists() and ef != Path(pasta):
        arquivos += ef.rglob("*.jsonl")
    if op.exists() and op != Path(pasta):
        arquivos += [a for a in op.rglob("*.jsonl*") if a.name.endswith((".jsonl", ".jsonl.gz"))
                     and not (a.name.endswith(".jsonl") and a.with_name(a.name + ".gz").exists())]
    return sorted(arquivos)


def _primeiro_id(a: Path) -> str:
    abrir = gzip.open if a.name.endswith(".gz") else open
    with abrir(a, "rb") as f:
        for linha in f:
            if linha.strip():
                try:
                    return _dec.decode(linha).id
                except msgspec.DecodeError as e:
                    if not linha.endswith(b"\n"):               # só a linha que ainda está sendo escrita
                        return ""
                    raise EventoInvalido(f"{a.name}, linha 1: {e}") from e
    return ""


def ler_para_aplicar(pasta: str | Path, pular: dict[str, int] | None = None, origem: Any = None,
                     lidos: dict[str, int] | None = None, limite: int = LIMITE_LEITURA_INTEIRA) -> Iterator[Evento]:
    """Os eventos a aplicar, na ordem de criação. Poucos: a leitura de sempre (`ler`). Muitos (a remontagem dos bancos pela
    fotografia): cada arquivo só é aberto quando chega a vez do seu primeiro evento e sai da memória quando acaba."""
    novos = [(a, a.stat().st_size) for a in _arquivos_de_eventos(pasta)]
    novos = [(a, t) for a, t in novos if not (pular and pular.get(str(a)) == t)]
    if sum(t * (12 if a.name.endswith(".gz") else 1) for a, t in novos) <= limite:
        yield from ler(pasta, pular=pular, origem=origem, lidos=lidos)
        return
    fila = sorted(((_primeiro_id(a), str(a), t) for a, t in novos), reverse=True)      # o próximo arquivo fica no fim da lista
    abertos: list[tuple[str, int, Evento, Iterator[Evento]]] = []
    n = 0
    while fila or abertos:
        while fila and (not abertos or fila[-1][0] <= abertos[0][0]):
            _, caminho, tam = fila.pop()
            if lidos is not None:
                lidos[caminho] = tam
            a, evs = Path(caminho), []
            for i, linha in enumerate(_linhas(a), 1):
                if not linha.strip():
                    continue
                try:
                    ev = _dec.decode(linha)
                except msgspec.DecodeError as e:
                    raise EventoInvalido(f"{a.name}, linha {i}: {e}") from e
                if ev.tipo not in CATALOGO:
                    raise EventoInvalido(f"{a.name}, linha {i}: tipo fora do catálogo: {ev.tipo}")
                if origem is not None:
                    origem[ev.id] = caminho
                evs.append(ev)
            evs.sort(key=lambda e: e.id)
            resto = iter(evs)
            ev = next(resto, None)
            if ev is not None:
                n += 1
                heapq.heappush(abertos, (ev.id, n, ev, resto))
        if not abertos:
            continue
        _, m, ev, resto = abertos[0]
        yield ev
        ev = next(resto, None)
        if ev is None:
            heapq.heappop(abertos)
        else:
            heapq.heapreplace(abertos, (ev.id, m, ev, resto))


_JA_EMITIDOS: dict[tuple[str, str], tuple[str, float]] = {}
_TRAVA_EMITIDOS = threading.Lock()


def emitir_se_mudou(
    diario: "Diario",
    tipo: str,
    modulo: str,
    chave: str,
    dados: dict[str, Any],
    renovar_s: float = 6 * 3600,
    ignorar: tuple[str, ...] = ("em", "criado_em"),
    chave_extra: str = "",
    banco: "str | Path | None" = None,
) -> bool:
    """29/10/2026 (titular: o banco não foi feito para regravar): grava o evento só quando o conteúdo mudou (ou a cada 6 h,
    como confirmação). O histórico crescia 35 MB por dia, ~80% de telemetria repetida a cada passagem (os mesmos 45 módulos
    recadastrados, as mesmas ~200 medições, as mesmas regras, a mesma memória); o dado dos livros é menos de 2 MB/dia.
    24/12/2026: a lembrança é do processo, e cada passagem é um processo novo; com o `banco`, o que ele já tem igual também não se grava."""
    import hashlib
    import time as _t

    conteudo = {k: v for k, v in dados.items() if k not in ignorar} | {"_faixa": chave_extra}
    h = hashlib.sha1(_enc.encode(conteudo)).hexdigest()
    k = (tipo, str(chave))
    agora_m = _t.monotonic()
    with _TRAVA_EMITIDOS:
        antes = _JA_EMITIDOS.get(k)
        if antes and antes[0] == h and agora_m - antes[1] < renovar_s:
            return False
        _JA_EMITIDOS[k] = (h, agora_m)
    # só na primeira vez no processo: o que ele já emitiu pode estar no diário, ainda fora do banco
    if antes is None and banco is not None and _ja_no_banco(banco, tipo, {c: v for c, v in dados.items() if c not in ignorar}):
        return False
    diario.emitir(tipo, modulo, dados)
    return True


def _ja_no_banco(banco: "str | Path", tipo: str, dados: dict[str, Any]) -> bool:
    """O banco já tem a linha com estes mesmos valores."""
    import sqlite3

    alvo = CATALOGO[tipo][0]
    chave = alvo.chave or ("id",)
    try:
        con = sqlite3.connect(f"file:{banco}?mode=ro", uri=True)
    except sqlite3.Error:                                              # o banco ainda não existe: grava-se como sempre
        return False
    try:
        linha = con.execute(f"SELECT {', '.join(dados)} FROM {alvo.tabela} WHERE {' AND '.join(f'{c} = ?' for c in chave)}",
                            [dados[c] for c in chave]).fetchone()
    except sqlite3.Error:
        return False
    finally:
        con.close()
    return linha is not None and list(linha) == list(dados.values())
