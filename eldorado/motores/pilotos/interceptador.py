"""O PILOTO INTERCEPTADOR (do Eldorado0, titular, 26/09/2026): "o Espião descobre; o Interceptador comprova".

Acionado pela REDE NEURAL para os livros na fase 3 do Cartório (preparação), quando falta informação. Ele não certifica
nada: busca, na fonte oficial, os documentos que podem trazer o que falta e ENTREGA a informação nova ao livro; o Cartório
a valida na fase 4. A cada acionamento, uma abordagem diferente (da ordem do balcão do livro), no máximo 10 por livro;
abordagem sem material é pulada. Esgotadas as abordagens, a rede passa o livro à análise externa (fase 5).

As 10 abordagens (da linha de produção do Cartório do Eldorado0):
   1 documento na mão          o link oficial e os documentos ligados direto a ele
   2 anexos completos          todos os arquivos do processo (PNCP) e todos os documentos da página oficial
   3 página oficial e citados  o site do órgão mais fundo (até 8 páginas ou documentos a mais)
   4 biblioteca de sites       os sites oficiais já conhecidos do mesmo órgão (de outros livros)
   5 mídia do WordPress        o número do edital na biblioteca de mídia do site oficial
   6 mapa do site              o sitemap do domínio oficial, filtrado por edital e número
   7 cópia arquivada           a última cópia do link oficial na Wayback (o site mudou ou saiu do ar)
   8 ponte do titular          refaz pelo computador da titular o que o site recusou à nuvem
   9 leitura profunda          os documentos inteiros, com as tabelas (cronogramas)
  10 busca no domínio          a metabusca restrita ao domínio oficial, pelo número e pelo título
A IA (a comprovação item a item com o trecho literal) entra sobre estes mesmos documentos.
"""
from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator
from urllib.parse import quote, urlsplit

import zstandard

from ...base.cartorio import origem
from ...base.cartorio.auditoria import conferir_certidao
from ...base.especial.ativas import ativas as _ativas
from ...base.missao import itens as I
from ...base.nucleo.contratos import Achado
from ...base.nucleo.eventos import Diario, agora
from ..acesso.escada import Bloqueado, Escada, Indisponivel, Passageiro, Pendente
from ..descoberta import fonte_oficial
from ..leitura import leitores
from ..leitura.pdf import LeitorPDF

ABORDAGENS = {1: "documento na mão", 2: "anexos completos", 3: "página oficial e citados", 4: "biblioteca de sites",
              5: "mídia do WordPress", 6: "mapa do site", 7: "cópia arquivada", 8: "ponte do titular", 9: "leitura profunda", 10: "busca no domínio",
              11: "secretaria do município", 12: "verificação prévia"}
# 01/11/2026 (titular): o MOTOR DE VERIFICAÇÃO PRÉVIA (12) vem sempre antes: especializado em achar o site oficial e o
# edital (a busca na internet pelos navegadores da escada, o mapa do site), DUAS rodadas por livro, com 30 minutos ou mais
# entre elas. Nenhuma abordagem fica aposentada (a secretaria do município, do estado e o ministério são onde os editais
# públicos aparecem): as que renderam pouco só vão para o fim da ordem.
# 14/11/2026 (R55, I6): a abordagem 8 («ponte do titular») refaz pelo computador da titular — nada sai por ele; nunca voou
APOSENTADAS: frozenset[int] = frozenset({8})


def aplica(n: int, lv: "Livro") -> bool:
    """14/11/2026 (R55, I3): a pré-condição de cada abordagem — a que não se aplica ao livro é pulada SEM contar como tentativa
    (1.298 passos vazios: a 9 sem PDF ou DOC, a 2 sem PNCP, a 5 sem número de edital, a 11 sem município, a 4 sem órgão)."""
    links = f"{lv.link_oficial or ''} {lv.link_divulgacao or ''}".lower()
    if n == 9:
        return bool(re.search(r"\.(pdf|docx?|odt)(\b|$)", links))
    if n == 2:
        return "pncp.gov.br" in links
    if n == 5:
        return bool(re.search(r"\b\d{1,4}\s*/\s*20\d\d\b|n[º°o.]\s*\d", lv.titulo or "", re.I))
    if n == 11:
        return bool(lv.municipio)
    if n == 4:
        return bool(lv.orgao)
    return True
VERIFICACAO_PREVIA, RODADAS_VP, INTERVALO_VP_MIN = 12, 2, 30
ORDEM = {"sem estrela": [12, 1, 11, 3, 10, 6, 8, 2, 9, 7, 4, 5], "bronze": [12, 1, 11, 2, 3, 9, 7, 10, 6, 8, 4, 5],
         "prata": [12, 1, 11, 2, 9, 7, 3, 10, 6, 8, 4, 5]}
FOCO = {"sem estrela": I.BRONZE, "bronze": ("Valor", "Requisitos"), "prata": tuple(i for i in I.DOZE if i not in I.PRATA)}
MAXIMO = 10
# o plano de voo (titular, 25/10/2026): para cada item que falta, as abordagens mais certeiras do canivete, em ordem
PLANO_POR_ITEM = {
    "Prazo de inscrição": (1, 9, 3, 6, 7, 10, 11), "Resultado": (1, 9, 3, 6, 10, 7), "Prazo de recurso": (9, 1, 3, 6, 10),
    "Valor": (9, 1, 2, 5, 3, 10), "Requisitos": (9, 2, 1, 5, 3), "Anexos": (2, 1, 5, 3, 6), "Modalidade": (9, 1, 2, 3),
    "Objeto": (1, 9, 3, 10, 11, 4), "Órgão / financiador": (1, 3, 4, 11, 10), "Território": (1, 11, 3, 10, 4),
    "Esfera": (1, 3, 4, 11), "Área de atuação": (1, 3, 10, 9)}
PLANO_POR_ITEM = {k: (12, *v) for k, v in PLANO_POR_ITEM.items()}
# 01/11/2026 (titular): a fila é perseguida até os 12 itens serem encontrados ou dispensados (a dispensa é do Chrome); o
# edital (o cronograma e as regras completas) é o que valida tudo — inclusive o resultado e o prazo de recurso
FERRAMENTAS = {1: "a página oficial e os documentos dela", 2: "os arquivos do edital (PNCP)", 3: "as páginas do mesmo site",
               4: "os sites conhecidos do órgão", 5: "as mídias do WordPress", 6: "o mapa do site", 7: "a cópia arquivada (Wayback)",
               8: "a ponte do titular", 9: "a leitura completa dos documentos (PDF, tabelas e OCR das imagens)", 10: "a busca no domínio",
               11: "a secretaria do município", 12: "o site original, o edital oficial e os anexos (verificação prévia)"}
NUMERO = re.compile(r"n[º°o.]*\s*0*(\d{1,4})\s*[/_-]\s*(20\d\d)", re.I)
PNCP = re.compile(r"pncp\.gov\.br/app/editais/(\d{14})/(\d{4})/(\d+)")
# 02/11/2026: no incentivo fiscal, a lei e o chamamento são o documento oficial
CHAVE = re.compile(r"(?i)edital|chamamento|chamada|sele[çc][ãa]o|regulamento|anexo|credenciamento|pr[êe]mio|\blei\b|portaria|instru[çc][ãa]o normativa")
_dz = zstandard.ZstdDecompressor()
SQL_GUARDADOS = ("SELECT p.documento_id, p.numero, p.texto_zstd FROM pagina p JOIN certidao c ON c.documento_id = p.documento_id "
                 "WHERE c.livro_id=? GROUP BY p.documento_id, p.numero")


_MATRIZ: dict | None = None
REGIMES = (   # 29/10/2026: o regime pelo título e pela modalidade (a ordem importa: o mais específico primeiro)
    ("emenda_parlamentar", re.compile(r"emenda", re.I)),
    ("destinacao_judicial", re.compile(r"presta[cç][aã]o pecuni[aá]ria|destina[cç][aã]o|\bTAC\b|termo de ajustamento|multa", re.I)),
    ("doacao_de_bens", re.compile(r"doa[cç][aã]o de bens|mercadorias apreendidas|bens apreendidos", re.I)),
    ("incentivo_fiscal", re.compile(r"rouanet|goyazes|incentivo fiscal|pronon|pronas|fundo (da|dos direitos da) crian|fundo do idoso|lei de incentivo", re.I)),
    ("fluxo_continuo", re.compile(r"fluxo cont[ií]nuo|credenciamento", re.I)),
    ("patrocinio_privado", re.compile(r"patroc[ií]nio|grant|instituto|funda[cç][aã]o (?!de amparo)", re.I)),
)


def regime_de(titulo: str | None, modalidade: str | None) -> str:
    texto = f"{titulo or ''} {modalidade or ''}"
    return next((k for k, r in REGIMES if r.search(texto)), "chamamento_publico")


def _dispensaveis(regime: str | None) -> set[str]:
    """Os itens que o regime não tem ou costuma não ter (config/missao/dispensas_por_regime.json)."""
    global _MATRIZ
    if _MATRIZ is None:
        try:
            _MATRIZ = json.loads(Path("config/missao/dispensas_por_regime.json").read_text(encoding="utf-8")).get("regimes", {})
        except (OSError, ValueError):
            _MATRIZ = {}
    itens = (_MATRIZ.get(regime or "") or {}).get("itens", {})
    return {i for i, x in itens.items() if x.get("situacao") in ("nao_se_aplica", "dispensa_provavel")}


@dataclass
class Livro:
    id: str
    titulo: str
    orgao: str | None
    link_oficial: str | None
    link_divulgacao: str | None
    estrela: str
    fim: str | None
    certidoes: dict[str, dict]
    tentadas: set[int]
    municipio: str | None = None          # o município do livro (a secretaria do município é onde o diário costuma apontar)
    uf: str | None = None
    recente: bool = False                 # R26 (14/12/2026): tentado há menos de 30 minutos (vai ao fim da fila)

    @property
    def balcao(self) -> str:
        return {"ouro": "prata"}.get(self.estrela, self.estrela if self.estrela in ("bronze", "prata") else "sem estrela")

    @property
    def orgao_certificado(self) -> str | None:
        """31/12/2026: o órgão que o Cartório já comprovou, para o livro que chegou sem ele (os divulgadores não o informam): sem órgão, só
        1 de 363 livros ganhava o endereço oficial; com órgão, 17 de 124."""
        c = self.certidoes.get("Órgão / financiador") or {}
        return None if self.orgao or c.get("situacao") != "comprovado" else c.get("valor")

    regime: str | None = None             # 29/10/2026: o regime do recurso (a matriz de dispensas por regime)

    @property
    def faltam(self) -> list[str]:
        """Os itens a buscar: os que faltam, sem os que o regime não tem (a matriz de dispensas: o Interceptador não gasta
        voo procurando prazo de recurso num patrocínio; o item continua sem certidão até o edital declarar). O prazo de inscrição é
        buscado sempre (R26), salvo no mecanismo (R60: é a vigência da lei): 29 dos 79 livros de credenciamento e fluxo contínuo de
        dezembro tinham um (24/12/2026)."""
        f = I.faltando({k: v for k, v in self.certidoes.items() if I.resolvido(v)})
        fora = _dispensaveis(self.regime) - (set() if self.regime == "mecanismo" else {"Prazo de inscrição"})
        return [i for i in f if i not in fora]

    vp_rodadas: int = 0                   # 01/11/2026: as rodadas da verificação prévia já feitas (no máximo 2)
    vp_ultima: str | None = None          # e quando foi a última (a próxima, 30 minutos depois ou mais)

    @property
    def vp_devida(self) -> bool:
        """A verificação prévia cabe agora: menos de 2 rodadas, e a última há 30 minutos ou mais."""
        if self.vp_rodadas >= RODADAS_VP:
            return False
        if not self.vp_ultima:
            return True
        from datetime import datetime, timedelta, timezone
        try:
            ult = datetime.fromisoformat(self.vp_ultima.replace("Z", "+00:00"))
        except ValueError:
            return True
        return datetime.now(timezone.utc) - ult >= timedelta(minutes=INTERVALO_VP_MIN)

    @property
    def base(self) -> str | None:
        """A página de partida das abordagens: o link oficial ou, na falta dele, o de divulgação (24/10/2026: 1.975 livros
        da fila sem link oficial ficavam fora do Interceptador)."""
        return self.link_oficial or self.link_divulgacao

    @property
    def numero(self) -> str | None:
        m = NUMERO.search(self.titulo or "")
        return f"{int(m.group(1))}/{m.group(2)}" if m else None



from eldorado.base.cartorio.migrados import sql_migrado  # noqa: E402


def _col_tipo(con) -> str:
    """R60: o tipo do livro, quando a Biblioteca já o tem (versão 16); senão NULL."""
    try:
        return "d.tipo_livro" if "tipo_livro" in {r[1] for r in con.execute("PRAGMA table_info(livro_dados)")} else "NULL"
    except Exception:  # noqa: BLE001
        return "NULL"


def _regime(r: sqlite3.Row) -> str:
    """R60: o regime do livro, que diz os itens que a lei ou o costume dispensa."""
    return "mecanismo" if r["tipo_livro"] == "mecanismo" else regime_de(r["titulo"], r["modalidade"])


# 14/12/2026 (R26, parecer de certificação P2): no máximo 2 TENTATIVAS (voos) do Interceptador por livro, com pelo menos 30
# minutos entre elas; depois da 2ª sem completar, o livro sai da fila e o Comandante o leva ao Claude no Chrome com a lista do
# que buscar. O teto só existia na fila «completar a base» (comandante/biblioteca.py): na fila principal 998 livros passaram
# de 2 tentativas em dezembro (até 16), e os sem prazo ficavam parados na preparação sem destino (es_esteira_parada 133).
TETO_VOOS, INTERVALO_VOOS_MIN = 2, 30


def voos_por_livro(con: sqlite3.Connection) -> dict[str, tuple[int, str | None]]:
    """Os voos de cada livro na preparação desde a última volta do Claude no Chrome (o veredito reabre a busca), ou desde que a edição nova
    abriu (25/12/2026: os da edição passada não gastam o teto): as tentativas registradas, agrupadas — um voo novo começa depois de 30 minutos
    sem tentativa. Livro → (voos, a última)."""
    from datetime import datetime, timedelta

    from ...base.cartorio import edicao
    try:
        volta = dict(con.execute("SELECT livro_id, MAX(em) FROM passagem WHERE de = 'analise externa' GROUP BY livro_id").fetchall())
        linhas = con.execute("SELECT livro_id, em FROM tentativa WHERE fase = 'preparacao' AND em IS NOT NULL ORDER BY livro_id, em").fetchall()
    except sqlite3.Error:
        return {}
    for lid, em in edicao.aberturas(con).items():
        volta[lid] = max(volta.get(lid) or "", em)
    saida: dict[str, tuple[int, str | None]] = {}
    ultimo: dict[str, datetime] = {}
    for lid, em in linhas:
        if em < (volta.get(lid) or ""):
            continue
        try:
            t = datetime.fromisoformat(em.replace("Z", "+00:00"))
        except ValueError:
            continue
        n, _ = saida.get(lid, (0, None))
        if lid not in ultimo or t - ultimo[lid] > timedelta(minutes=INTERVALO_VOOS_MIN):
            n += 1
        ultimo[lid] = t
        saida[lid] = (n, em)
    return saida


GENERICAS = frozenset("""edital editais projeto projetos social sociais inscricao inscricoes abertas aberto abre abrem apoio apoia apoiar
    programa programas selecao seleciona selecionar organizacao organizacoes sociedade civil entidade entidades publico publica
    chamamento chamada premio instituto fundacao associacao associacoes brasil nacional terceiro setor recursos financiamento
    busca recebe estao sobre entre financeira financeiro situacao iniciativas captacao parceria parcerias acoes noticia
    noticias lanca lancado para pela pelo como mais seus suas esta este prazo final convoca destina oferece milhao milhoes""".split())


_REGIONAL = re.compile(r"([a-z]{2,}-?)(\d{1,2})")      # a unidade regional no nome do site: prt18, trt18, crefito11


def de_outra_regional(do_livro: str | None, url: str | None) -> bool:
    """02/01/2027: a unidade regional do mesmo órgão que não é a do livro (só o número do site muda: prt18.mpt.mp.br e prt9.mpt.mp.br). Os
    editais de destinação do MPT em Goiás têm o mesmo título em todas as regionais, e a página do Paraná virou o valor, o território (Minas
    Gerais) e o objeto de livros de Goiás."""
    partes = [(urlsplit(u or "").hostname or "").lower().removeprefix("www.").split(".") for u in (do_livro, url)]
    if len(partes[0]) < 2 or len(partes[0]) != len(partes[1]):
        return False
    diferentes = [(a, b) for a, b in zip(*partes, strict=True) if a != b]
    if len(diferentes) != 1:
        return False
    a, b = (_REGIONAL.fullmatch(x) for x in diferentes[0])
    return bool(a and b and a[1] == b[1] and int(a[2]) != int(b[2]))


def documento_e_do_livro(texto: str, titulo: str | None, orgao: str | None = None, numero: str | None = None) -> bool:
    """31/12/2026: o documento que veio da BUSCA só entra no livro se falar da mesma oportunidade. Sem esta conferência, o
    edital de fomento da LBV (prazo de 31/12/2026) virou o prazo e o valor de livros sem relação com ele (BrazilFoundation, Light, Sabin…).
    Basta uma prova: a maioria das palavras próprias do título; o número com o órgão; ou, no título sem palavra própria, o órgão."""
    import unicodedata
    limpo = lambda s: unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()  # noqa: E731
    corpo = limpo(texto)
    presentes = set(re.findall(r"[a-z0-9]+", corpo))
    do_orgao = [w for w in re.findall(r"[a-z]{3,}", limpo(orgao)) if w not in ("dos", "das", "para")]
    tem_orgao = bool(do_orgao) and all(w in presentes for w in do_orgao)
    if tem_orgao and numero and re.search(rf"(?<!\d)0*{re.escape(numero.lstrip('0'))}(?!\d)", corpo):
        return True
    proprias = {w for w in re.findall(r"[a-z]{4,}", limpo(titulo)) if w not in GENERICAS}
    if not proprias:
        return tem_orgao
    return len(proprias & presentes) / len(proprias) >= 0.6


def no_teto(con: sqlite3.Connection) -> set[str]:
    """R26: os livros que já tiveram as 2 tentativas do Interceptador (saem da fila; o Comandante os leva ao Chrome)."""
    return {lid for lid, (n, _) in voos_por_livro(con).items() if n >= TETO_VOOS}


def fila(con: sqlite3.Connection, hoje: str) -> list[Livro]:
    """Os livros na fase 3 (preparação), na ordem do Cartório: as abertas que fecham antes; depois os mais perto do ouro."""
    con.row_factory = sqlite3.Row
    from ...base.cartorio import edicao
    tentadas: dict[str, set[int]] = {}
    vp: dict[str, list[str]] = {}
    abertas = edicao.aberturas(con)
    for r in con.execute("SELECT livro_id, ferramenta, em FROM tentativa WHERE fase='preparacao' AND ferramenta LIKE 'abordagem %'"):
        if (r["em"] or "") < abertas.get(r["livro_id"], ""):      # 25/12/2026: a tentativa foi da edição passada
            continue
        n = int(r["ferramenta"].split()[1])
        if n == VERIFICACAO_PREVIA:                      # a verificação prévia repete (2 rodadas): conta as rodadas e a última
            vp.setdefault(r["livro_id"], []).append(r["em"] or "")
        else:
            tentadas.setdefault(r["livro_id"], set()).add(n)
    certs: dict[str, list[dict]] = {}
    for c in con.execute("SELECT * FROM certidao WHERE situacao IN ('comprovado','dispensado')"):
        certs.setdefault(c["livro_id"], []).append(dict(c))
    saida = []
    from datetime import datetime, timedelta, timezone
    voos = voos_por_livro(con)
    teto = {lid for lid, (n, _) in voos.items() if n >= TETO_VOOS}
    recente = (datetime.now(timezone.utc) - timedelta(minutes=INTERVALO_VOOS_MIN)).isoformat()
    for r in con.execute("SELECT l.id, l.titulo, l.orgao, l.link_oficial, l.link_divulgacao, l.estrela, d.inscricao_fim, d.municipio, l.uf, "
                         "d.modalidade, d.abrangencia, " + _col_tipo(con) + " AS tipo_livro FROM livro l "
                         "JOIN livro_dados d ON d.livro_id = l.id JOIN passaporte p ON p.livro_id = l.id WHERE p.fase = 'preparacao' "
                         "AND l.situacao NOT IN ('excluido', 'unido') AND d.validacao <> 'expurgado' "
                         # 01/11/2026 (titular): os migrados do Eldorado0 são histórico, sem nova avaliação (salvo os abertos)
                         f"AND NOT ({sql_migrado()} AND COALESCE(d.inscricao_fim, '') < ?)", (hoje,)):
        lv = Livro(r["id"], r["titulo"] or "", r["orgao"], r["link_oficial"], r["link_divulgacao"], r["estrela"] or "sem", r["inscricao_fim"],
                   I.melhor(certs.get(r["id"], [])), tentadas.get(r["id"], set()), r["municipio"], r["uf"], regime=_regime(r))
        rodadas = vp.get(r["id"], [])
        lv.vp_rodadas, lv.vp_ultima = len(rodadas), (max(rodadas) if rodadas else None)
        # 02/11/2026 (titular, R38): o Comandante ordena — completo, a escada não busca. 14/11/2026 (R55, I8, que revoga a R38
        # neste ponto): o livro SEM link oficial entra para UMA rodada da verificação prévia (a abordagem 12, feita para achar o
        # oficial pela divulgação: 731 de 734 passos acharam documento) antes de ir ao Chrome
        if lv.id in teto:                  # R26: as 2 tentativas já feitas — o livro vai ao Chrome (o Comandante o leva)
            continue
        if lv.faltam and (lv.link_oficial or (lv.link_divulgacao and lv.vp_rodadas == 0)):
            lv.abrangencia = r["abrangencia"]
            # R26: 30 minutos entre as tentativas; a hora adiante do relógio (o da máquina que a gravou estava errado) não segura o livro
            lv.recente = recente < (voos.get(lv.id, (0, None))[1] or "") <= datetime.now(timezone.utc).isoformat()
            saida.append(lv)
    # a ordem do Comandante: Goiás → Brasil → internacional → outras capitais e estados; dentro de cada um, as abertas que
    # fecham antes; depois as que ainda não passaram pela verificação prévia
    from ...base.cerebro.aprendizado import livros_de_endereco_frio
    from ...base.comandante.cartorio import chave_de_busca
    # 08/11/2026 (parecer dos motores): o livro que não é oportunidade pelo próprio título (resultado, estudo, pesquisa,
    # relatório) ou que só cita anos vencidos ("edital selecao publica 2023012…") vai para o FIM da fila — continua nela (a
    # fila é do Comandante, R43), mas não toma o voo das abertas; o Interceptador voava neles todos os dias
    # 01/01/2027 (R134): o livro de endereço que o Claude só descartou, a lição do motor que o trouxe, também vai para o fim
    frios = livros_de_endereco_frio(con)
    return sorted(saida, key=lambda x: (x.recente, _fim_da_fila(x.titulo, x.fim, hoje) or x.id in frios,
                                        *chave_de_busca(x.abrangencia, x.uf, x.fim, hoje, len(x.faltam))[:3], x.vp_rodadas, len(x.faltam)))


NAO_OPORTUNIDADE = re.compile(r"(?i)\bresultados? (?:definitivo|final|preliminar|parcial)|homologa[çc][ãa]o d[oa] resultado|"
                              r"^\W*(?:estudo|pesquisa|relat[óo]rio|balan[çc]o|ranking|anu[áa]rio)\b|\bbisc\b")


def _fim_da_fila(titulo: str | None, fim: str | None, hoje: str) -> bool:
    """O livro vai para o fim da fila: não é oportunidade pelo título, ou não tem prazo e só cita anos já passados."""
    t = titulo or ""
    if NAO_OPORTUNIDADE.search(t):
        return True
    if not fim:
        anos = {int(a) for a in re.findall(r"(?<!\d)(20[12]\d)", t)}
        return bool(anos) and max(anos) < int(hoje[:4]) - 1
    return False


def carregar(con: sqlite3.Connection, ids: list[str]) -> list[Livro]:
    """Os livros pelo identificador, em qualquer fase (a validação das oportunidades antigas, 25/10/2026)."""
    if not ids:
        return []
    con.row_factory = sqlite3.Row
    from ...base.cartorio.edicao import aberturas
    abertas, marc = aberturas(con), ",".join("?" * len(ids))
    tentadas: dict[str, set[int]] = {}
    for r in con.execute(f"SELECT livro_id, ferramenta, em FROM tentativa WHERE ferramenta LIKE 'abordagem %' AND livro_id IN ({marc})", ids):
        if (r["em"] or "") >= abertas.get(r["livro_id"], ""):     # 25/12/2026: a tentativa da edição passada não conta para a atual
            tentadas.setdefault(r["livro_id"], set()).add(int(r["ferramenta"].split()[1]))
    certs: dict[str, list[dict]] = {}
    for c in con.execute(f"SELECT * FROM certidao WHERE situacao IN ('comprovado','dispensado') AND livro_id IN ({marc})", ids):
        certs.setdefault(c["livro_id"], []).append(dict(c))
    por_id = {}
    for r in con.execute(f"SELECT l.id, l.titulo, l.orgao, l.link_oficial, l.link_divulgacao, l.estrela, d.inscricao_fim, d.municipio, l.uf, "
                         f"d.modalidade, {_col_tipo(con)} AS tipo_livro FROM livro l JOIN livro_dados d ON d.livro_id = l.id WHERE l.id IN ({marc})", ids):
        por_id[r["id"]] = Livro(r["id"], r["titulo"] or "", r["orgao"], r["link_oficial"], r["link_divulgacao"], r["estrela"] or "sem", r["inscricao_fim"],
                                I.melhor(certs.get(r["id"], [])), tentadas.get(r["id"], set()), r["municipio"], r["uf"], regime=_regime(r))
    return [por_id[i] for i in ids if i in por_id]


class _VezDaIA:
    """Quantos voos usam a IA ao mesmo tempo: 1 no uso normal; com a máquina ociosa, acompanha as vagas liberadas (27/10/2026)."""

    def __init__(self):
        import threading
        self._c, self._em_uso = threading.Condition(), 0

    def _limite(self) -> int:
        try:
            from ...base.cerebro.pilotos_permanentes import paralelos_agora
            # 30/10/2026: UM pedido à IA de cada vez. A IA roda no processador (3 núcleos, 4 pedidos simultâneos no servidor):
            # pedidos simultâneos dividem a mesma capacidade, cada um leva o múltiplo do tempo e estoura o prazo de 150 s
            # ('ReadTimeout') — com 2 de cada vez, a IA atendia o Interceptador no máximo 5 vezes por hora
            return 1 if paralelos_agora() >= 1 else 1
        except Exception:  # noqa: BLE001
            return 1

    def acquire(self, timeout: float | None = None) -> bool:
        import time
        fim = time.monotonic() + (timeout or 0)
        with self._c:
            while self._em_uso >= self._limite():
                resto = fim - time.monotonic()
                if resto <= 0 or not self._c.wait(min(resto, 5)) and time.monotonic() >= fim:
                    return False
            self._em_uso += 1
            return True

    def release(self) -> None:
        with self._c:
            self._em_uso = max(0, self._em_uso - 1)
            self._c.notify_all()


VEZ_DA_IA = _VezDaIA()



COMMON_CRAWL_S = 20.0   # 17/11/2026: o tempo limite da cópia do Common Crawl (abordagem 7)

class Interceptador:
    def __init__(self, biblioteca: sqlite3.Connection, diario: Diario, escada: Escada, ponte: Escada | None = None,
                 metabusca: Callable[[str], list[str]] | None = None, arquivo: str = "https://web.archive.org", ia=None):
        self.con, self.diario, self.escada, self.ponte, self.metabusca, self.arquivo = biblioteca, diario, escada, ponte, metabusca, arquivo
        self.ia = ia                                                # o modelo local (nucleo/ia.py); sem ele, as abordagens seguem sem IA
        self.leitura = leitores.padrao()
        self.profunda = leitores.padrao()
        self.profunda.registrar(LeitorPDF(tabelas="todas"))
        self._conhecidos: dict[str, set[str]] | None = None

    # ------------------------------------------------------------------ leitura dos documentos
    def _ler(self, url: str, profunda: bool = False, escada: Escada | None = None) -> tuple[str, leitores.Leitura, bytes] | None:
        try:
            r = (escada or self.escada).buscar(url)
        except (Bloqueado, Indisponivel, Pendente):
            return None
        try:
            return url, (self.profunda if profunda else self.leitura).ler(r.conteudo, url), r.conteudo
        except Exception:  # noqa: BLE001 — 02/11/2026: o arquivo que nenhum leitor entende (ex.: «planilha» que não é) é pulado
            return None

    def _documentos_da_pagina(self, url: str, titulo: str, limite: int) -> Iterator[str]:
        lido = self._ler(url)
        if lido is None or lido[1].tipo != "html":
            return
        for c in fonte_oficial.candidatos(lido[2], url, titulo, limite=limite):
            yield c["url"]

    # ------------------------------------------------------------------ as 10 abordagens (cada uma devolve os endereços a ler)
    def _a1(self, lv: Livro) -> list[str]:
        base = [u for u in (lv.base,) if u]
        return base + (list(self._documentos_da_pagina(lv.base, lv.titulo, 2)) if lv.base else [])

    def _a2(self, lv: Livro) -> list[str]:
        m = PNCP.search(lv.base or "")
        if m:
            try:
                url = f"https://pncp.gov.br/pncp-api/v1/orgaos/{m.group(1)}/compras/{m.group(2)}/{m.group(3)}/arquivos"
                arquivos = json.loads(self.escada.buscar(url).conteudo)
                return [a.get("url") or a.get("uri") for a in arquivos if isinstance(a, dict) and (a.get("url") or a.get("uri"))][:8]
            except (Bloqueado, Indisponivel, Pendente, ValueError):
                return []
        return list(self._documentos_da_pagina(lv.base, lv.titulo, 8)) if lv.base else []

    def _a3(self, lv: Livro) -> list[str]:
        if not lv.base:
            return []
        lido = self._ler(lv.base)
        if lido is None or lido[1].tipo != "html":
            return []
        dom = urlsplit(lv.base).hostname
        paginas = [u for u in lido[1].links if urlsplit(u).hostname == dom and CHAVE.search(u) and u != lv.base][:4]
        docs: list[str] = []
        for p in paginas:
            docs += list(self._documentos_da_pagina(p, lv.titulo, 2))
        return (paginas + docs)[:8]

    def _a4(self, lv: Livro) -> list[str]:
        if not lv.orgao:
            return []
        if self._conhecidos is None:
            self._conhecidos = {}
            for o, link in self.con.execute("SELECT orgao, link_oficial FROM livro WHERE link_oficial IS NOT NULL AND orgao IS NOT NULL"):
                self._conhecidos.setdefault(o.lower(), set()).add(f"{urlsplit(link).scheme}://{urlsplit(link).netloc}")
        sites = sorted(self._conhecidos.get(lv.orgao.lower(), set()) - {f"{urlsplit(lv.base or '').scheme}://{urlsplit(lv.base or '').netloc}"})
        out: list[str] = []
        for s in sites[:3]:
            out += list(self._documentos_da_pagina(s, lv.titulo, 3))
        return out[:6]

    def _a5(self, lv: Livro) -> list[str]:
        if not (lv.base and lv.numero):
            return []
        u = urlsplit(lv.base)
        base = f"{u.scheme}://{u.netloc}" + ("/" + u.path.strip("/").split("/")[0] if u.path.strip("/") and "goias.gov.br" in u.netloc else "")
        try:
            itens = json.loads(self.escada.buscar(f"{base}/wp-json/wp/v2/media?search={quote(lv.numero.split('/')[0])}&per_page=10").conteudo)
        except (Bloqueado, Indisponivel, Pendente, ValueError):
            return []
        return [i["source_url"] for i in itens if isinstance(i, dict) and str(i.get("mime_type") or "").endswith("pdf") and i.get("source_url")][:3]

    def _a6(self, lv: Livro) -> list[str]:
        if not lv.base:
            return []
        from ...motores.descoberta import estrutura_site
        u = urlsplit(lv.base)
        try:
            pistas = estrutura_site.mapa_do_site(self.escada.buscar, f"{u.scheme}://{u.netloc}/sitemap.xml", limite=3000)
        except Exception:  # noqa: BLE001 — sem mapa do site, a abordagem não tem material (é pulada)
            return []
        num = (lv.numero or "").split("/")[0]
        return [p.link for p in pistas if CHAVE.search(p.link) and (not num or num in p.link)][:4]

    def _a7(self, lv: Livro) -> list[str]:
        if not lv.base:
            return []
        from ..acesso.arquivo_web import DegrauArquivo
        try:
            r = DegrauArquivo(self.arquivo).buscar(lv.base, 25)
        except (Bloqueado, Indisponivel, Pendente, Passageiro):           # a falha de rede no Wayback (24/10/2026: derrubava o nó)
            try:                                            # a segunda cópia arquivada: o Common Crawl (cdx_toolkit)
                import threading

                import cdx_toolkit
                # 17/11/2026: com tempo limite — a biblioteca tenta de novo, com espera crescente, sem respeitar o tempo do
                # voo (prendia o voo e travou a Qualidade); passado o limite, o voo segue sem a cópia
                saida: dict = {}

                def _cc():
                    try:
                        saida["obj"] = next(iter(cdx_toolkit.CDXFetcher(source="cc").iter(lv.base, limit=1, filter=["status:200"])), None)
                    except Exception as e:  # noqa: BLE001
                        saida["erro"] = e
                t = threading.Thread(target=_cc, daemon=True)
                t.start()
                t.join(COMMON_CRAWL_S)
                obj = saida.get("obj")
                if t.is_alive() or obj is None:
                    return []
                r = type("Copia", (), {"conteudo": obj.content, "status": 200, "tipo": obj.data.get("mime") or "text/html"})()
            except Exception:  # noqa: BLE001 — sem a biblioteca ou sem cópia
                return []
        self._copias = {**getattr(self, "_copias", {}), lv.base: r}
        return [lv.base] if r.status == 200 else []

    def _a11(self, lv: Livro) -> list[str]:
        """A secretaria do município (titular, 23/10/2026): o diário divulga; a oportunidade original costuma estar no site
        da prefeitura. Do município do livro (ou do órgão do ato) ao site <município>.<uf>.gov.br, e a busca da oportunidade
        lá, pelo número do edital ou pelas palavras do título, na API do WordPress."""
        import unicodedata
        nome = lv.municipio
        if not nome:
            m = re.search(r"(?:munic[ií]pio|municipal|prefeitura)(?: municipal)? (?:de |do |da )([A-ZÀ-Úa-zà-ú' ]{3,40})", f"{lv.orgao or ''} {lv.titulo}")
            nome = m.group(1).strip() if m else None
        if not nome:
            return []
        slug = re.sub(r"[^a-z]", "", "".join(c for c in unicodedata.normalize("NFKD", nome.lower()) if not unicodedata.combining(c)))
        uf = (lv.uf or "go").lower() if (lv.uf or "GO").upper() != "BR" else "go"
        termo = lv.numero.split("/")[0] if lv.numero else " ".join(w for w in re.findall(r"[A-Za-zÀ-ú]{5,}", lv.titulo)[:3])
        for base in (f"https://www.{slug}.{uf}.gov.br", f"https://{slug}.{uf}.gov.br"):
            try:
                itens = json.loads(self.escada.buscar(f"{base}/wp-json/wp/v2/posts?search={quote(termo)}&per_page=5&_fields=link,title").conteudo)
            except (Bloqueado, Indisponivel, Pendente, ValueError):
                continue
            links = [i["link"] for i in itens if isinstance(i, dict) and i.get("link")]
            if links:
                return links[:3]
        return []

    # 14/11/2026 (R55, I7): os agregadores de onde vêm os livros sem link oficial (AltEditais, Farol Cultural, Licitário, Capta,
    # Editais do Brasil, Conjunta e os demais sites de divulgação da R51)
    AGREGADORES = re.compile(r"capitaai|gife\.org|captadores|prosas|queridodiario|liderafest|editaisoportunidades|apoia\.se|benfeitoria|"
                             r"alteditais|farolcultural|licitario|capta\.org|editaisdobrasil|conjunta\.org|editalong|escolaaberta3setor|"
                             r"terceirosetor\.net|i3s\.org|rit\.org|radareditais|utarget|plataformaexitos|agentecultural|editaisdecultura|"
                             r"editaisculturais|fundingcalls|bussolasocial|observatorio3setor|redefilantropia|idis\.org", re.I)

    def _mapa_oficial(self, lv: Livro) -> list[str]:
        """14/11/2026 (R55, I10): o mapa do órgão ou do município para o site oficial, antes da busca na internet — o
        município de Goiás pelo domínio das prefeituras goianas (<município>.go.gov.br, só o que está na lista do IBGE) e o
        órgão ou a entidade do cadastro pelo site cadastrado (o nome do órgão do livro igual ao do cadastro)."""
        import unicodedata
        saida: list[str] = []
        sa = lambda s: unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()  # noqa: E731
        mun = sa(lv.municipio).strip()
        if mun and (str(lv.uf or "").upper() in ("GO", "")):
            try:
                from ...base.missao.regras_portao import ROOT as _R
                from ...base.missao.regras_portao import _j
                lista = (_j(_R / "config/missao/municipios_brasil.json", {}) or {}).get("municipios") or {}
            except Exception:  # noqa: BLE001
                lista = {}
            if "GO" in (lista.get(mun) or []):
                saida.append(f"https://www.{re.sub(r'[^a-z0-9]', '', mun)}.go.gov.br/")
        org = " ".join(sa(lv.orgao).split())
        if org and len(org) >= 6:
            if getattr(self, "_cadastro_sites", None) is None:      # o cadastro, sem acento, carregado uma vez
                self._cadastro_sites = {}
                try:
                    for nf, rs, site in self.con.execute("SELECT nome_fantasia, razao_social, site FROM empresa "
                                                       "WHERE site IS NOT NULL AND site <> '' AND " + _ativas(self.con)):
                        for nome in (nf, rs):
                            if nome:
                                self._cadastro_sites.setdefault(" ".join(sa(nome).split()), site)
                except Exception:  # noqa: BLE001 — sem o cadastro, só o município
                    pass
            site = self._cadastro_sites.get(org)
            if site:
                saida.append(site if site.startswith("http") else f"https://{site}")
        return list(dict.fromkeys(saida))

    def _a12(self, lv: Livro) -> list[str]:
        """O MOTOR DE VERIFICAÇÃO PRÉVIA (titular, 01/11/2026): especializado em achar o site oficial e o edital da
        oportunidade, para o Interceptador atuar com o edital já aberto. Em quatro passos:
          1. o site de divulgação (a página do livro; no agregador, o link de saída para o site de origem);
          2. a busca na internet (os navegadores da escada) pelo título, o número e o órgão, preferindo o site oficial;
          3. o mapa do site oficial: as páginas atualizadas do edital (pelo número ou pelas palavras do título);
          4. o edital e os anexos (PDF) dessas páginas.
        Os extratores leem tudo de uma vez; o achado leva o link de divulgação e o oficial. Duas rodadas por livro."""
        enderecos: list[str] = []
        da_busca: set[str] = set()                           # 31/12/2026: o que veio da busca é conferido antes de entrar no livro
        if not hasattr(self, "_da_busca"):
            self._da_busca: dict[str, set[str]] = {}
        self._da_busca[lv.id] = da_busca                     # por livro: há voos em paralelo
        oficiais: list[str] = list(self._mapa_oficial(lv))           # R55 (I10): o órgão ou o município → o site oficial
        if lv.base:
            lido = self._ler(lv.base)
            if lido is not None:
                enderecos.append(lv.base)
                dom = urlsplit(lv.base).hostname or ""
                if lido[1].tipo == "html" and self.AGREGADORES.search(dom):
                    oficiais += [u for u in lido[1].links if (urlsplit(u).hostname or "") not in ("", dom) and not self.AGREGADORES.search(u)
                                 and (CHAVE.search(u) or re.search(r"(?i)\.gov\.br|\.org\.br|\.pdf($|\?)", u))][:2]
                elif lido[1].tipo != "html":
                    return enderecos
        if lv.link_oficial and lv.link_oficial not in enderecos:
            oficiais.insert(0, lv.link_oficial)
        if self.metabusca:                                   # 2. a busca na internet, pelos navegadores da escada
            termos = [f"{lv.titulo[:90]} edital", f"{lv.orgao or ''} {lv.numero or ''} edital".strip()]
            for termo in dict.fromkeys(x for x in termos if len(x) > 12):
                try:
                    achados = self.metabusca(termo) or []
                except Exception:  # noqa: BLE001 — a busca que falha não derruba o motor
                    achados = []
                bons = [u for u in achados if not self.AGREGADORES.search(u) and not de_outra_regional(lv.base, u)]
                bons.sort(key=lambda u: 0 if re.search(r"(?i)\.gov\.br|\.leg\.br|\.jus\.br", u) else 1 if re.search(r"(?i)\.org\.br", u) else 2)
                da_busca.update(u for u in bons[:3] if u not in oficiais and u not in enderecos)
                oficiais += bons[:3]
        oficiais = list(dict.fromkeys(oficiais))[:4]
        enderecos += oficiais
        if oficiais:                                         # 3. o mapa do site oficial (as URLs atualizadas)
            from ...motores.descoberta import estrutura_site
            u = urlsplit(oficiais[0])
            num = (lv.numero or "").split("/")[0]
            palavras = [w.lower() for w in re.findall(r"[A-Za-zÀ-ú]{6,}", lv.titulo)[:3]]
            try:
                pistas = estrutura_site.mapa_do_site(self.escada.buscar, f"{u.scheme}://{u.netloc}/sitemap.xml", limite=3000)
                casa = [p.link for p in pistas if CHAVE.search(p.link)
                        and ((num and num in p.link) or sum(w in p.link.lower() for w in palavras) >= 2)]
                enderecos += casa[:3]
                if oficiais[0] in da_busca:
                    da_busca.update(casa[:3])
            except Exception:  # noqa: BLE001 — sem mapa do site, segue sem ele
                pass
        for pag in [x for x in enderecos if not re.search(r"(?i)\.pdf($|\?)", x)][:4]:      # 4. o edital e os anexos
            docs = list(self._documentos_da_pagina(pag, lv.titulo, 3))
            if pag in da_busca:
                da_busca.update(u for u in docs if u not in enderecos)
            enderecos += docs
        return list(dict.fromkeys(enderecos))[:10]

    def _a8(self, lv: Livro) -> list[str]:
        return [lv.base] if (self.ponte and lv.base) else []

    def _a9(self, lv: Livro) -> list[str]:
        return [u for u in (lv.base,) if u and re.search(r"(?i)\.(pdf|docx?|xlsx?)($|\?)", u)]

    def _a10(self, lv: Livro) -> list[str]:
        if not (self.metabusca and lv.base):
            return []
        dom = urlsplit(lv.base).hostname or ""
        # 02/01/2027: o ato de um diário de municípios fica num servidor que guarda os diários de vários estados: a busca no domínio trazia a
        # edição inteira de outro estado, e o prazo e o município dela entravam no livro (o credenciamento de São Simão/GO saiu como «Caicó»)
        if re.search(r"#ato-\d+$", lv.base) and not dom.endswith(".gov.br"):
            return []
        return [u for u in self.metabusca(f"site:{dom} {lv.numero or ''} {lv.titulo[:80]}") if urlsplit(u).hostname == dom][:4]

    # ------------------------------------------------------------------ uma investigação
    def _numero(self, livro: str, ferramenta: str) -> int:
        """07/11/2026: a tentativa numerada pelas anteriores do mesmo livro e ferramenta (antes sempre 1: a segunda rodada da
        mesma abordagem repetia a chave e o banco recusava o evento — 17 alarmes)."""
        try:
            return 1 + (self.con.execute("SELECT COUNT(*) FROM tentativa WHERE livro_id = ? AND fase = 'preparacao' AND ferramenta = ?",
                                         (livro, ferramenta)).fetchone()[0] or 0)
        except Exception:  # noqa: BLE001
            return 1

    def plano_de_voo(self, lv: Livro, preferencia: list[int] | None = None) -> list[tuple[int, list[str]]]:
        """O plano de voo do livro: as abordagens pelos itens que faltam (cada uma com os itens que ela busca), as mais
        certeiras primeiro; as já tentadas ficam de fora."""
        pontos: dict[int, float] = {}
        para: dict[int, list[str]] = {}
        for item in lv.faltam:
            for pos, n in enumerate(PLANO_POR_ITEM.get(item, ORDEM[lv.balcao])):
                vp_fora = n == VERIFICACAO_PREVIA and (not lv.vp_devida or n in lv.tentadas)
                if vp_fora or (n != VERIFICACAO_PREVIA and n in lv.tentadas) or n in APOSENTADAS or (n == 8 and not self.ponte) \
                        or not aplica(n, lv):
                    continue
                pontos[n] = pontos.get(n, 0) + 1 / (1 + pos)
                para.setdefault(n, []).append(item)
        for pos, n in enumerate(preferencia or []):                  # a preferência aprendida pela rede (o Cérebro orienta)
            if n in pontos:
                pontos[n] += 0.3 / (1 + pos)
        return [(n, para[n]) for n in sorted(pontos, key=lambda k: -pontos[k])]

    def voar(self, lv: Livro, ate: float | None = None, tempo_livro_s: float = 400, maximo_achados: int = 4,
             preferencia: list[int] | None = None) -> dict[str, Any]:
        """Um livro por vez, pelo plano de voo, até achar o que falta ou esgotar o plano (com tempo máximo por livro):
        cada passo registrado com os itens que buscou; o material de cada passo vira um achado para o livro."""
        import time as _t
        limite = _t.monotonic() + tempo_livro_s if ate is None else min(ate, _t.monotonic() + tempo_livro_s)
        plano, achados = self.plano_de_voo(lv, preferencia), []
        for n, itens in plano:
            if _t.monotonic() > limite:
                return {"livro": lv.id, "achados": achados, "esgotado": False, "adiado": True, "plano": plano}
            itens = [i for i in itens if i in lv.faltam]
            if not itens:
                continue
            r = self.investigar(lv, [n], limite, para=itens)
            if r.get("achado") is not None:
                achados.append(r["achado"])
                # 24/12/2026: o que o passo trouxe sai do que falta (a IA local relia o mesmo item a cada passo e 26% dos pedidos esgotavam o
                # tempo); o valor que a auditoria vai recusar continua a ser buscado
                for i, x in (r["achado"].dados.get("itens") or {}).items():
                    if i in lv.faltam and not conferir_certidao(i, x.get("valor")):
                        lv.certidoes[i] = {"item": i, "valor": x["valor"], "situacao": "comprovado"}
                if len(achados) >= maximo_achados:
                    break
        restante = [n for n, _ in self.plano_de_voo(lv)]
        return {"livro": lv.id, "achados": achados, "esgotado": not restante and not achados, "adiado": False, "plano": plano}

    def investigar(self, lv: Livro, ordem: list[int] | None = None, ate: float | None = None, para: list[str] | None = None) -> dict[str, Any]:
        """Uma investigação: a primeira abordagem da ordem do balcão ainda não tentada e com material. Entrega um achado
        para o livro (o Cartório valida na fase 4); sem nenhuma abordagem restante, avisa que esgotou. Toda abordagem
        tentada fica registrada, inclusive a sem material (24/10/2026: invisível, o mesmo livro recomeçava a cada passagem);
        'ate' é o prazo (o orçamento da passagem), conferido entre uma abordagem e outra: o livro interrompido continua
        na passagem seguinte."""
        import time as _t
        for n in ordem or ORDEM[lv.balcao]:
            vp_fora = n == VERIFICACAO_PREVIA and (not lv.vp_devida or n in lv.tentadas)
            if vp_fora or (n != VERIFICACAO_PREVIA and n in lv.tentadas) or n in APOSENTADAS:
                continue
            if ate is not None and _t.monotonic() > ate:
                return {"livro": lv.id, "abordagem": None, "achado": None, "esgotado": False, "adiado": True}
            erro = None
            try:
                urls = getattr(self, f"_a{n}")(lv)
            except Exception as e:  # noqa: BLE001 — uma abordagem que falha é pulada: nunca derruba a investigação nem o nó (R18)
                urls, erro = [], f"{type(e).__name__}: {str(e)[:120]}"
            if not urls:
                if self._numero(lv.id, f"abordagem {n}") > 3:   # C-04: o banco aceita de 1 a 3
                    lv.tentadas.add(n)
                    continue
                self.diario.emitir("tentativa.registrada", "interceptador", {
                    "livro_id": lv.id, "fase": "preparacao", "ferramenta": f"abordagem {n}", "numero": self._numero(lv.id, f"abordagem {n}"), "em": agora(),
                    "resultado": json.dumps({"abordagem": ABORDAGENS[n], "ferramenta": FERRAMENTAS.get(n), "para": para, "balcao": lv.balcao,
                                             "sem material": True, "erro": erro, "faltam": lv.faltam}, ensure_ascii=False), "proxima_em": None})
                lv.tentadas.add(n)
                continue
            achado = self._achado(lv, n, urls)
            # 14/11/2026 (R55, I2): o material que a IA não leu (ocupada ou estourou) não se perde — a tentativa é registrada
            # como «ia pendente · abordagem N», que NÃO conta como tentada: no próximo voo o material volta e a IA o lê
            ia_d = ((achado.dados or {}).get("ia") or {}) if achado else {}
            # 17/11/2026 (C-17): o tempo esgotado da IA («indisponível») também é pendência — 47 de 367 abordagens em 24 h
            # contavam como tentadas e o material se perdia
            ferr = f"ia pendente · abordagem {n}" if ("adiada" in ia_d or "estourou" in ia_d or "indisponivel" in ia_d) else f"abordagem {n}"
            nota = None
            # 23/11/2026 (C-04): a pendência da IA vale até a TERCEIRA vez — depois a abordagem conta como tentada, com o motivo
            # (a pendência repetia sem teto, a quarta tentativa era recusada pelo banco e abria alarme: 48 dos 51 alarmes)
            if ferr.startswith("ia pendente") and self._numero(lv.id, ferr) >= 3:
                ferr, nota = f"abordagem {n}", "IA não leu em 3 tentativas"
            numero = self._numero(lv.id, ferr)
            if numero > 3:                                # o banco aceita de 1 a 3: a quarta não é emitida
                lv.tentadas.add(n)
                continue
            self.diario.emitir("tentativa.registrada", "interceptador", {
                "livro_id": lv.id, "fase": "preparacao", "ferramenta": ferr, "numero": numero, "em": agora(),
                "resultado": json.dumps({"abordagem": ABORDAGENS[n], "ferramenta": FERRAMENTAS.get(n), "para": para, "balcao": lv.balcao,
                                         "enderecos": len(urls),
                                         # 31/12/2026: quais endereços visitou (três, só o endereço), para se saber por que o oficial não veio
                                         "visitados": [u[:200] for u in urls if isinstance(u, str)][:3], "faltam": lv.faltam,
                                         "documentos": len((achado.documento or {}).get("paginas") or []) if achado else 0,
                                         "ia": (achado.dados or {}).get("ia") if achado else None, "nota": nota}, ensure_ascii=False),
                "proxima_em": None})
            lv.tentadas.add(n)
            return {"livro": lv.id, "abordagem": n, "achado": achado, "esgotado": False}
        return {"livro": lv.id, "abordagem": None, "achado": None, "esgotado": True}

    @staticmethod
    def _de_outro_assunto(titulo: str | None, leitura) -> bool:
        """31/12/2026 (R70): o endereço cujo texto inteiro não tem nem duas das palavras próprias do título (de três ou mais) é de outra chamada, e o
        prazo dela não é o do livro: o cadastro contínuo do MPT ia ao arquivo pela data do processo seletivo de estagiários."""
        from ...base.cartorio.identidade import _sem_acento, palavras_raras
        fortes = palavras_raras(titulo)
        if len(fortes) < 3:
            return False
        texto = set(re.findall(r"\w+", _sem_acento(" ".join(p.texto for p in leitura.paginas))))
        return len(fortes & texto) < 2

    def _degrau_usado(self, n: int) -> str:
        """O degrau da escada que serviu a leitura desta abordagem (a página 2 do livro)."""
        if n == 7:
            return "7 · cópia arquivada"
        ponte = getattr(self, "ponte", None)
        escada = ponte if n == 8 and ponte is not None else getattr(self, "escada", None)
        return getattr(escada, "ultimo_degrau", None) or "não registrado"

    def _achado(self, lv: Livro, n: int, urls: list[str]) -> Achado | None:
        paginas, enderecos, oficial, alertas, injecao = [], [], None, [], None
        alheias: list[bool] = []
        for u in urls:
            if n == 7 and u in getattr(self, "_copias", {}):
                r = self._copias[u]
                try:
                    leitura = self.leitura.ler(r.conteudo, u)
                except Exception:  # noqa: BLE001 — o arquivo que nenhum leitor entende é pulado
                    continue
            else:
                lido = self._ler(u, profunda=(n == 9), escada=self.ponte if n == 8 else None)
                if lido is None:
                    continue
                u, leitura, _ = lido
            if re.search(r"#ato-\d+$", u):                            # 31/12/2026: só o ato do livro, nunca a edição inteira do Diário
                from ..leitura.atos import ato_do_endereco
                so_o_ato = ato_do_endereco(leitura.texto, u, lv.titulo)
                if not so_o_ato:
                    continue
                leitura = leitores.Leitura(leitura.tipo, leitura.leitor, leitura.sha256, [leitores.Pagina(1, so_o_ato)], dados=leitura.dados,
                                           alertas=leitura.alertas)
            alheia = self._de_outro_assunto(lv.titulo, leitura)
            alheias += [alheia] * len(leitura.paginas)
            if n == VERIFICACAO_PREVIA and u in getattr(self, "_da_busca", {}).get(lv.id, ()) and not documento_e_do_livro(
                    "\n".join(p.texto for p in leitura.paginas), lv.titulo, lv.orgao, lv.numero):
                continue
            paginas += [p.texto for p in leitura.paginas]
            enderecos += [f"{u}#page={k}" if k > 1 else u for k, _ in enumerate(leitura.paginas, 1)]
            alertas += leitura.alertas
            injecao = injecao or leitura.dados.get("injecao")
            oficial = oficial or (u if origem.evidencia(u, lv.orgao) else None)      # a origem pela evidência do livro, não pelo domínio
            if not oficial and not alheia and origem.evidencia(u, lv.orgao_certificado) and not origem.eh_republicador(u) \
                    and not origem.link_generico(u):                  # o órgão da certidão pode ser o do divulgador: aqui a exigência é maior
                oficial = u
        if not paginas:
            return None
        itens_ia, ia_rel = {}, None
        # 01/11/2026 (titular): os extratores primeiro (datas, valor, anexos, órgão, local: forma fixa, sem IA); a IA só recebe o
        # que eles não acharam (e nem é chamada quando acharam tudo)
        # 24/12/2026: a área, a esfera e a modalidade são perguntadas à IA: o extrator aceitava a palavra do menu, errava 3 em cada 4 e fechava o
        # item. O que ela não responde, o Cartório lê no mesmo documento (o código da esfera e da modalidade continua no extrator só porque
        # uma trava de 01/11 o confere por elas)
        from .extratores import extrair
        pelo_extrator = [i for i in lv.faltam if i not in ("Esfera", "Modalidade")]
        det = {} if injecao else extrair(paginas, pelo_extrator, lv.orgao, lv.municipio, lv.uf, alheias)
        # 31/12/2026 (R70): da página de outra chamada, nem a IA nem o Cartório leem o prazo (ele certificava no documento inteiro)
        restantes = [i for i in lv.faltam if i not in det and not (i == "Prazo de inscrição" and any(alheias))]
        if self.ia is not None and not injecao and restantes:       # a IA propõe; o sistema valida (o trecho tem de existir no texto)
            from ...base.nucleo.ia import SemIA, comprovar
            # 26/10/2026: no máximo 2 voos usam a IA ao mesmo tempo (com as 5 vagas pedindo juntas, cada pedido levava os 4
            # minutos inteiros e os voos ficavam presos); sem a vez em 90 s, a abordagem segue sem a IA (o Cartório certifica
            # pelo próprio documento) e o livro volta à fila
            # 30/10/2026: espera a vez por até 5 min (um pedido leva ~130 s; com 90 s, 68 de 149 abordagens com material
            # ficavam sem a IA e voltavam vazias); com no máximo 4 voos para 2 vagas, a vez chega
            if VEZ_DA_IA.acquire(timeout=300):
                try:
                    itens_ia, uso = comprovar(self.ia, restantes, paginas, lv.titulo, I.DOZE)
                    ia_rel = {"segundos": uso.segundos, "propostas": uso.propostas, "aceitas": uso.aceitas, "recusas": uso.recusas[:6]}
                except SemIA as e:
                    ia_rel = {"indisponivel": str(e)[:200]}
                except Exception as e:  # noqa: BLE001 — R55 (I2): a IA que estoura não derruba o passo; o material fica pendente
                    ia_rel = {"estourou": f"{type(e).__name__}: {str(e)[:160]}"}
                finally:
                    VEZ_DA_IA.release()
            else:
                ia_rel = {"adiada": "a IA ocupada por outros voos; a abordagem seguiu sem a IA"}
        if det:
            itens_ia = {**det, **itens_ia}
            ia_rel = {**(ia_rel or {}), "extratores": sorted(det)}
        sha = __import__("hashlib").sha256("\n".join(paginas).encode()).hexdigest()
        return Achado(id=f"interceptador-{lv.id}-{n}", motor="interceptador", encontrado_em=agora()[:10],
                      link_divulgacao=lv.link_divulgacao or lv.link_oficial or urls[0], link_oficial=oficial or lv.link_oficial, titulo=lv.titulo,
                      dados={"livro_id": lv.id, "orgao": lv.orgao, "abordagem": ABORDAGENS[n], **({"itens": itens_ia} if itens_ia else {}),
                             **({"nao_certificar": ["Prazo de inscrição"]} if any(alheias) else {}),
                             # 02/11/2026 (titular): o degrau da escada que serviu a leitura vai ao achado (a página 2 do livro)
                             "escada": {"motor": "interceptador", "fonte": ABORDAGENS[n],
                                        "degrau": self._degrau_usado(n)},
                             **({"ia": ia_rel} if ia_rel else {})},
                      documento={"url": oficial or enderecos[0], "sha256": sha, "tipo": "investigacao", "leitor": f"interceptador · {ABORDAGENS[n]}",
                                 "oficial": bool(oficial), "paginas": paginas, "alertas": alertas[:10], "injecao": injecao,
                                 # 24/12/2026: o documento junta as páginas de até 8 endereços; o Cartório grava na certidão de qual delas o item saiu
                                 **({"enderecos": enderecos} if len({e.partition("#page=")[0] for e in enderecos}) > 1 else {})})
