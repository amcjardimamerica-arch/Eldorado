"""Os dados do painel, gerados do sistema novo (titular, 23/10/2026): o site é a imagem atual do sistema.

O painel é a mesma página do Eldorado0 (o HTML, os scripts e as imagens em painel/pagina/), mas NENHUM dado do Eldorado0:
cada seção que a página lê parte do molde (painel/molde/: só a estrutura, todos os valores vazios) e é preenchida com o
sistema novo quando ele tem o dado; a seção sem correspondente fica vazia, sem nada inventado.

De onde vem cada dado:
  - os motores: os 47 do estudo (config/motores_previstos.json), as configurações dos construídos
    (eldorado/motores/canal/config/), o registro (config/modulos.toml), a agenda de partida (config/agenda.toml), as
    execuções registradas no Cérebro (cerebro.db: execucao_motor) e o estado de cada motor (cerebro.db: motor_fonte);
  - os livros: a Biblioteca (biblioteca.db: livro, livro_dados, passaporte, certidao, achado, lei).
"""

from __future__ import annotations

import copy
import html
import json
import os
import re
import shutil
import sqlite3
import time
import tomllib
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from ..cartorio.regua import clausula_aberta, estado, orgaos_lidos
from ..cartorio.regua import regua as _regua

AQUI = Path(__file__).parent
MOLDE = AQUI / "molde"
RAIZ_CONFIG = AQUI.parents[2] / "config"
PAGINA = AQUI / "pagina"
BR = ZoneInfo("America/Sao_Paulo")
ITENS_DO_CARTORIO = (
    "Objeto",
    "Prazo de inscrição",
    "Resultado",
    "Prazo de recurso",
    "Valor",
    "Órgão / financiador",
    "Território",
    "Esfera",
    "Requisitos",
    "Anexos",
    "Modalidade",
)
CATEGORIAS = {
    "diario_oficial": ("Diários oficiais", "#7a5c2e"),
    "api_oficial": ("APIs oficiais", "#2e6b7a"),
    "site_oficial": ("Sites de órgãos e programas", "#3f7a2e"),
    "plataforma": ("Portais do terceiro setor", "#6b2e7a"),
    "busca": ("Pilotos (Espião e Interceptador)", "#7a2e3f"),
}
CANAL_CATEGORIA = {"diario": "diario_oficial", "api": "api_oficial", "portal": "plataforma"}
FASES = {
    "recepcao": "Recepção",
    "certificacao": "Certificação",
    "preparacao": "Preparação",
    "validacao": "Validação",
    "analise externa": "Análise externa",
    "farol": "Farol",
    "arquivo": "Arquivo",
}

# a contagem única dos livros no site inteiro (25/10/2026): só os vivos
VIVOS = "FROM passaporte p JOIN livro l ON l.id = p.livro_id WHERE l.situacao NOT IN ('excluido', 'unido')"


UFS_BR = frozenset("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())


# 25/12/2026: o que veio da página com o código dela aparecia assim na tela («Edital nº 001/2026 &#8211; Inscrições abertas»), em 3,2 mil textos.
# O livro guarda o título como foi lido (R17); a tela mostra as letras. Os sinais que abrem código («<», «>») ficam como estão, e as aspas viram as
# tipográficas, para nenhum texto de fora virar código da página
_CODIGO_DE_PAGINA = re.compile(r"&(?:#\d{1,6}|#[xX][0-9a-fA-F]{1,6}|[a-zA-Z]{2,8}\d{0,2});")
_ASPAS = {'"': "”", "'": "’"}


def _letra(m: re.Match) -> str:
    c = html.unescape(m[0])
    if len(c) != 1 or c in "<>\\":
        return m[0]
    return _ASPAS.get(c, c) if c.isprintable() else " "


def _json(v: Any) -> str:
    """Um arquivo de dados do site, com as letras no lugar do código da página."""
    t = json.dumps(v, ensure_ascii=False)
    return _CODIGO_DE_PAGINA.sub(_letra, _CODIGO_DE_PAGINA.sub(_letra, t)) if "&" in t else t      # duas vezes: «&amp;#8211;»


def _uf_publicada(uf: str | None, abrangencia: str | None) -> str:
    """06/11/2026 (parecer de teste do site): a MESMA regra de UF no mapa e no abertas.json — só os 27 estados são UF; o
    resto (BR, IN, US, vazio) e as oportunidades nacionais/internacionais vão ao grupo nacional ("__nac__")."""
    u = str(uf or "").strip().upper()
    return u if u in UFS_BR and (abrangencia or "") not in ("nacional", "internacional") else "__nac__"


def _area_publicada(area: str | None) -> str:
    """A área normalizada («cultura» e «Cultura», «Meio ambiente» e «Meio Ambiente» eram áreas diferentes)."""
    a = " ".join(str(area or "").split())
    return a[:1].upper() + a[1:].lower() if a else ""


def _replicadores() -> set[str]:
    try:
        d = json.loads((RAIZ_CONFIG / "missao" / "republicadores.json").read_text(encoding="utf-8"))
        return {x.lower() for k in ("agregador", "noticia", "rede_social") for x in d.get(k, [])}
    except (OSError, ValueError):
        return set()


def _de_replicador(url: str | None, rep: set[str]) -> bool:
    """O link de agregador (Prosas, Bússola Social, CapitaAI…) não é o site oficial."""
    from urllib.parse import urlsplit
    h = (urlsplit(str(url or "")).hostname or "").lower().removeprefix("www.")
    return bool(h) and any(h == r or h.endswith("." + r) for r in rep)


TEMAS_LEI = (   # 06/11/2026 (rastreio): a categoria de cada norma, pela ementa (a primeira que casa)
    ("crianca_adolescente", r"crian[çc]a|adolescente|\bECA\b|FIA\b|8\.?069"),
    ("pessoa_idosa", r"idos[ao]|pessoa idosa|10\.?741"),
    ("assistencia_social", r"assist[êe]ncia social|\bLOAS\b|CEBAS|\bSUAS\b|8\.?742|187/2021"),
    ("cultura", r"cultur|Rouanet|8\.?313|Aldir Blanc|\bPNAB\b|Goyazes|Paulo Gustavo"),
    ("esporte", r"esport|desport|11\.?438"),
    ("parcerias_e_fomento", r"13\.?019|parceria|\bMROSC\b|fomento|colabora[çc][ãa]o|organiza[çc][õo]es da sociedade civil|\bOSC"),
    ("gestao_e_controle", r"transpar[êe]ncia|acesso [àa] informa|12\.?527|licita|14\.?133|LGPD|13\.?709|controle|presta[çc][ãa]o de contas"),
)


def _leis(bib) -> list[dict[str, Any]]:
    import re as _re
    saida = []
    for r in bib.execute("SELECT id, esfera, numero, ementa, situacao, link_oficial, atualizada_em FROM lei ORDER BY ementa"):
        tema = next((t for t, rx in TEMAS_LEI if _re.search(rx, r[3] or "", _re.I)), "constituicao_e_direitos")
        saida.append({"id": r[0], "tema": tema, "tipo": (r[1] or "").capitalize(), "titulo": r[3] or r[0], "nome": r[3] or r[0],
                      "esfera": r[1] or "", "numero": r[2] or "", "situacao": r[4] or "", "link": r[5] or "",
                      "conferida_em": (r[6] or "")[:10]})
    return saida


def APELIDO(motor: str) -> str:   # noqa: N802
    """09/11/2026 (R50): o motor extinto → o motor que o reúne (os nomes anteriores); os demais, iguais."""
    global _AP
    if _AP is None:
        from ..cerebro.pontuacao_motores import apelidos_leves  # sem importar o motor genérico (as bibliotecas de acesso)
        _AP = apelidos_leves()
    return _AP.get(motor, motor)


_AP: dict[str, str] | None = None


def _molde(nome: str) -> Any:
    return json.loads((MOLDE / nome).read_text(encoding="utf-8"))


def _item(qual: str, /, **valores) -> dict[str, Any]:
    base = copy.deepcopy(_molde("itens.json")[qual])
    base.update({k: v for k, v in valores.items() if k in base or k.startswith("_")})
    return base


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _data_br(iso: str | None) -> str | None:
    if not iso:
        return None
    if len(iso) == 10:                                                        # só a data: já é o dia, não há hora para converter (02/01/2027)
        return iso
    try:
        quando = datetime.fromisoformat(iso)
        return (quando if quando.tzinfo else quando.replace(tzinfo=timezone.utc)).astimezone(BR).date().isoformat()
    except ValueError:
        return iso[:10]


class Sistema:
    """A leitura do sistema novo (somente leitura)."""

    def __init__(self, raiz: Path = Path(".")):
        self.raiz = raiz
        d = raiz / "dados"
        self.bib = sqlite3.connect(f"file:{d / 'biblioteca.db'}?mode=ro", uri=True)
        self.bib.row_factory = sqlite3.Row
        self.cer = sqlite3.connect(f"file:{d / 'cerebro.db'}?mode=ro", uri=True)
        self.cer.row_factory = sqlite3.Row
        self.estudo = json.loads((raiz / "config/motores_previstos.json").read_text(encoding="utf-8"))["motores"]
        self.configs = {p.stem: tomllib.loads(p.read_text(encoding="utf-8")) for p in (raiz / "eldorado/motores/canal/config").glob("*.toml")}
        mod = tomllib.loads((raiz / "config/modulos.toml").read_text(encoding="utf-8")).get("modulo", [])
        self.registrados = {Path(m["parametros"]["configuracao"]).stem for m in mod if "configuracao" in m.get("parametros", {})}
        self.registrados |= {m["parametros"].get("id") or m["classe"].split(":")[-1].lower() for m in mod if "configuracao" not in m.get("parametros", {})}
        ag = tomllib.loads((raiz / "config/agenda.toml").read_text(encoding="utf-8")).get("modulo", [])
        self.agenda = {a["id"]: a for a in ag}
        self.hoje = _agora().astimezone(BR).date().isoformat()
        cols = {r[1] for r in self.bib.execute("PRAGMA table_info(livro_dados)")}
        self._orgaos: dict[str, str] | None = None
        self._escada = "d.escada" if "escada" in cols else "NULL AS escada"   # um banco ainda não migrado (a produção migra antes)
        self._codigo = "d.codigo" if "codigo" in cols else "NULL AS codigo"
        esp = d / "biblioteca.db"                                   # as empresas, na Biblioteca
        self.esp = sqlite3.connect(f"file:{esp}?mode=ro", uri=True) if esp.exists() else None
        if self.esp is not None:
            self.esp.row_factory = sqlite3.Row
            if not self.esp.execute("SELECT 1 FROM sqlite_master WHERE name = 'empresa'").fetchone():
                self.esp = None                                       # a Biblioteca ainda sem as empresas (antes da migração 9)

    def execucoes(self) -> dict[str, list[sqlite3.Row]]:
        por = defaultdict(list)
        for r in self.cer.execute("SELECT * FROM execucao_motor ORDER BY inicio DESC"):
            por[r["motor"]].append(r)
        return por

    def estado(self, mid: str) -> list[sqlite3.Row]:
        """O estado das fontes do motor, dentro do Cérebro (motor_fonte)."""
        try:
            from ...motores.canal.estado import SQL_FONTES
            return list(self.cer.execute(SQL_FONTES, (mid,)))
        except sqlite3.Error:
            return []

    def _pelo_edital(self, linhas) -> list[dict[str, Any]]:
        """As linhas dos livros com o órgão e o estado que o edital diz (regua.orgaos_lidos e estado); sem isso, os que o motor trouxe."""
        if self._orgaos is None:
            self._orgaos = orgaos_lidos(self.bib)
        return [{**dict(r), "orgao": self._orgaos.get(r["id"]) or r["orgao"], "orgao_lido": r["id"] in self._orgaos,
                 "uf": estado(r["uf"], r["abrangencia"])} for r in linhas]

    def livros_abertos(self) -> list[dict[str, Any]]:
        return self._pelo_edital(
            self.bib.execute(
                "SELECT l.*, d.abrangencia, d.esfera, d.inscricao_inicio, d.inscricao_fim, d.resultado_em, d.area AS area_d, d.validacao, "
                f"d.situacao_prazo, d.municipio, d.origem, {self._escada}, {self._codigo}, p.fase "
                "FROM livro l JOIN livro_dados d ON d.livro_id = l.id JOIN passaporte p ON p.livro_id = l.id "
                f"WHERE {clausula_aberta(self.bib)} ORDER BY d.inscricao_fim"   # N-06 (25/11/2026): a régua única (R46, R60)
            )
        )

    def mecanismos(self) -> list[dict[str, Any]]:
        """R60: as fontes permanentes por lei (fora da conta de abertas), para a aba Enquadramento."""
        try:
            return self._pelo_edital(self.bib.execute(
                "SELECT l.*, d.abrangencia, d.municipio, d.inscricao_fim, d.tipo_livro, p.fase FROM livro l "
                "JOIN livro_dados d ON d.livro_id = l.id JOIN passaporte p ON p.livro_id = l.id "
                "WHERE d.tipo_livro = 'mecanismo' AND l.situacao NOT IN ('excluido', 'unido') AND p.fase <> 'arquivo'"))
        except sqlite3.Error:                                 # o banco anterior ao tipo do livro (os ensaios)
            return []

    def livros_arquivados(self) -> list[dict[str, Any]]:
        """31/10/2026 (titular: "Arquivados / encerrados deveria mostrar todas as oportunidades arquivadas e encerradas"):
        os livros com o prazo encerrado ou no arquivo (a tela lia a lista do sistema anterior, vazia)."""
        return self._pelo_edital(
            self.bib.execute(
                "SELECT l.id, l.titulo, l.orgao, l.uf, l.link_oficial, l.link_divulgacao, l.estrela, d.inscricao_inicio, d.inscricao_fim, "
                "d.area AS area_d, l.tema, d.situacao_prazo, d.abrangencia, p.fase FROM livro l JOIN livro_dados d ON d.livro_id = l.id "
                "JOIN passaporte p ON p.livro_id = l.id WHERE (d.situacao_prazo = 'encerrada' OR p.fase = 'arquivo') "
                "AND l.situacao NOT IN ('excluido', 'unido') ORDER BY d.inscricao_fim DESC"
            )
        )

    def _que_valem(self, ids: list[str] | set[str]) -> dict[str, dict[str, dict[str, Any]]]:
        """25/12/2026 (R31, R46): {livro: {item: a certidão que vale}}, pela régua da página do livro e da estrela: a do edital primeiro, e só a que
        prova ou dispensa o item. Sem a marca do edital, o mapa mostrava «15/10/2026» no recurso que o edital do captacao-109 dá em 90 dias."""
        from ..missao import itens as I
        alvo, por = set(ids), defaultdict(list)
        for r in self.bib.execute("SELECT livro_id, item, valor, situacao, fase, justificativa, trecho, pagina, documento_id, id FROM certidao"):
            if r["livro_id"] in alvo:
                por[r["livro_id"]].append(dict(r))
        tipos = {r["id"]: r["tipo"] for r in self.bib.execute("SELECT id, tipo FROM documento")}
        for cs in por.values():
            I.do_edital(cs, tipos)
        return {lid: {k: c for k, c in I.melhor(cs).items() if I.resolvido(c)} for lid, cs in por.items()}

    def certidoes(self, ids: list[str] | set[str]) -> dict[str, dict[str, str]]:
        """{livro: {item: o valor que vale}}. 25/12/2026 (R11, R40): o que o Claude dispensou vem vazio. Lidas só as comprovadas, a antiga voltava: em
        10 casos do Farol, num deles como prazo fatal de recurso, e em 5 valores."""
        return {lid: {k: c["valor"] if c["situacao"] == "comprovado" else "" for k, c in m.items()} for lid, m in self._que_valem(ids).items()}

    def checklist(self, ids: list[str]) -> dict[str, dict[str, dict[str, str]]]:
        """O checklist dos 12 itens de cada livro, exatamente como o livro tem: comprovado (o valor) ou dispensado pelo
        Chrome (a justificativa); o resto, vazio."""
        from ..missao import itens as I
        return {lid: {k: ({"s": m[k]["situacao"], "v": (m[k]["valor"] if m[k]["situacao"] == "comprovado" else m[k]["justificativa"]) or ""}
                          if k in m else {"s": "", "v": ""}) for k in I.DOZE} for lid, m in self._que_valem(ids).items()}

    def motor_do_livro(self) -> dict[str, str]:
        m = {}
        for r in self.bib.execute("SELECT livro_id, motor FROM achado WHERE livro_id IS NOT NULL ORDER BY encontrado_em"):
            m.setdefault(r["livro_id"], APELIDO(r["motor"]))
        return m


def _categoria(sis: Sistema, mid: str, tipo: str) -> str:
    if tipo == "piloto":
        return "busca"
    canal = (sis.configs.get(mid, {}).get("motor") or {}).get("canal")
    return CANAL_CATEGORIA.get(canal or "", "site_oficial")


def _diagnostico_motor(ultima, t: Counter) -> dict:
    if ultima and ultima["erro"]:
        return {"motivo_zero": f"a última execução falhou: {str(ultima['erro'])[:140]}"}
    if ultima and not t["aceitos"]:
        return {"motivo_zero": "leu as fontes e não trouxe oportunidade nova nos últimos 30 dias"}
    return {}


def _motores_na_bussola(sis: Sistema, arquivos: dict[str, Any], status: list[dict], raiz: Path, fichas: set[str], agora: str) -> dict[str, dict]:
    """R159: põe bussola_motores.json nos arquivos e devolve os detalhes de cada motor. A falha daqui não derruba o painel: o motivo
    aparece no lugar da lista, e o calendário de motores.json fica como estava (nunca metade numa régua e metade na outra)."""
    from . import bussola_motores as _bus
    try:
        pt = arquivos["pontuacao_motores.json"]
        lista, detalhes = _bus.montar(sis, arquivos["motores.json"]["oficiais"], status, pt["motores"], raiz, fichas,
                                      (arquivos.get("esquadrilha.json") or {}).get("abates"))
        arquivos["bussola_motores.json"] = {**lista, "gerado_em": agora, "pesos": pt.get("pesos", {})}
        return detalhes
    except Exception as e:  # noqa: BLE001 — a Bússola não derruba o painel; o motivo aparece no lugar da lista
        arquivos["bussola_motores.json"] = {"gerado_em": agora, "erro": f"{type(e).__name__}: {str(e)[:200]}", "motores": []}
        print(f"::warning::Bússola, motores: {type(e).__name__}: {str(e)[:200]}")
        return {}


def _motores_de_busca(sis: Sistema) -> list[dict]:
    """Os motores de busca no formato do Eldorado0 (a lista 'oficiais' do quadro): cada motor com o calendário do mês
    anterior ao fim do mês corrente (R159: cinza não executou · amarelo funcionou, sem oportunidade · verde achou, sem edital
    conhecido · azul achou, com edital conhecido · vermelho falhou; o azul e a contagem do dia saem de bussola_motores.montar),
    cada oportunidade contada só no dia da PRIMEIRA leitura que a
    achou; a última leitura, os achados, a situação, o diagnóstico e o rendimento dos últimos 30 dias."""
    import calendar as _cal
    from datetime import date as _date

    hoje = _date.fromisoformat(sis.hoje)
    ini = (hoje.replace(day=1) - timedelta(days=1)).replace(day=1)
    fim = hoje.replace(day=_cal.monthrange(hoje.year, hoje.month)[1])
    d30 = (hoje - timedelta(days=30)).isoformat()
    ex = sis.execucoes()
    vivos = {r[0]: (r[1], r[2]) for r in sis.bib.execute("SELECT id, estrela, situacao FROM livro")}
    primeira: dict[str, dict[str, tuple]] = defaultdict(dict)        # motor → livro → (o dia da primeira leitura, o título, o link)
    tot: dict[str, Counter] = defaultdict(Counter)
    nome_piloto = {"espiao": "piloto-aberto", "interceptador": "piloto-interceptador"}   # os pilotos gravam com o nome curto
    for r in sis.bib.execute("SELECT motor, livro_id, encontrado_em, decisao, titulo, link_oficial, link_divulgacao FROM achado ORDER BY encontrado_em"):
        r = {**dict(r), "motor": nome_piloto.get(r["motor"], APELIDO(r["motor"]))}
        t = tot[r["motor"]]
        if (r["encontrado_em"] or "") >= d30:
            t["achados"] += 1
            t["aceitos"] += r["decisao"] == "aceito"
        if r["livro_id"] and r["livro_id"] not in primeira[r["motor"]]:
            primeira[r["motor"]][r["livro_id"]] = (_data_br(r["encontrado_em"]), r["titulo"], r["link_oficial"] or r["link_divulgacao"])
    voos: dict[str, list] = defaultdict(list)                     # os voos dos pilotos, pelos sinais "em voo"
    try:
        for marcador, em, motivo in sis.cer.execute("SELECT marcador, em, motivo FROM medicao WHERE marcador IN ('piloto:espiao', 'piloto:interceptador') "
                                                    "AND motivo LIKE 'em voo%' ORDER BY em DESC"):
            quem = "piloto-aberto" if marcador.endswith("espiao") else "piloto-interceptador"
            voos[quem].append({"inicio": em, "erro": None, "achados": None, "motivo": motivo})
    except sqlite3.Error:
        pass
    saida = []
    for i, m in enumerate(sis.estudo, 1):
        mid, cfg = m["id"], sis.configs.get(m["id"], {})
        execs = ex.get(mid, []) or voos.get(mid, [])
        por_dia: dict[str, dict] = {}
        for e in execs:
            d = _data_br(e["inicio"])
            r = por_dia.setdefault(d, {"execucoes": 0, "falhas": 0, "lidas": 0, "bloqueios": 0})
            r["execucoes"] += 1
            r["falhas"] += bool(e["erro"])
            piloto = isinstance(e, dict)                           # o voo do piloto não conta fontes: voar já é ler
            r["lidas"] += 1 if piloto else e["fontes_lidas"] or 0
            r["bloqueios"] += 0 if piloto else e["bloqueios"] or 0
        novos: dict[str, list] = defaultdict(list)
        for lid, (d, tit, url) in primeira.get(mid, {}).items():
            novos[d].append((lid, tit, url))
        if mid == "piloto-interceptador":                 # 27/10/2026: ele não descobre, completa: o dia conta os livros investigados
            novos = defaultdict(list)
            for r in sis.bib.execute("SELECT t.livro_id, MIN(t.em) AS em, l.titulo, l.link_oficial FROM tentativa t JOIN livro l ON l.id = t.livro_id "
                                     "WHERE t.ferramenta LIKE 'abordagem %' GROUP BY t.livro_id, substr(t.em, 1, 10)"):
                novos[_data_br(r["em"])].append((r["livro_id"], r["titulo"], r["link_oficial"]))
        dias = []
        d0 = ini
        while d0 <= fim:
            d = d0.isoformat()
            d0 += timedelta(days=1)
            r, nv = por_dia.get(d), novos.get(d, [])
            if nv:
                cor = "verde"
            elif r and (r["falhas"] == r["execucoes"] or not r["lidas"] and r["bloqueios"]):
                cor = "vermelho"
            elif r and r["lidas"]:
                cor = "amarelo"                                     # R45: só diz que funcionou quem leu alguma fonte de verdade
            else:
                cor = "cinza" if d <= sis.hoje else "futuro"        # não saiu, ou saiu e não leu nenhuma fonte (R20, R56)
            dias.append({"d": d, "cor": cor, "n": len(nv), "f": (r or {}).get("falhas", 0), "x": (r or {}).get("execucoes", 0),
                         "t": nv[0][1] if nv else None, "u": nv[0][2] if nv else None})
        e30 = [e for e in execs if _data_br(e["inicio"]) >= d30]
        t = tot.get(mid, Counter())
        livros = primeira.get(mid, {})
        com_estrela = sum(1 for lid in livros if (vivos.get(lid) or ("sem",))[0] not in (None, "sem"))
        ultima = execs[0] if execs else None
        rend = (f"Rendimento em 30 dias: {len(e30)} execução(ões), {sum(1 for e in e30 if e['erro'])} com falha · {t['achados']} achado(s), "
                f"{t['aceitos']} aceito(s) ({round(100 * t['aceitos'] / t['achados']) if t['achados'] else 0}%) · {len(livros)} livro(s) trazido(s), "
                f"{com_estrela} com estrela")
        rotas = [f.get("url", "") for f in cfg.get("fonte", []) if f.get("url")] + [(a.get("enderecos") or [""])[0] for a in cfg.get("alvo", [])]
        situacao = ("sem leitura ainda" if not ultima else "bloqueado" if ultima["erro"] and not any(not e["erro"] for e in execs[:5])
                    else "ativo — captando" if t["aceitos"] or livros else "ativo, sem achados")
        finalidade = m.get("finalidade") or (cfg.get("motor") or {}).get("finalidade", "")
        saida.append({"id": mid, "nome": m["nome"], "tipo": m.get("categoria_nome") or m.get("tipo"), "grupo": m.get("tipo"), "rank": i,
                      "url": next((u for u in rotas if u), ""), "descricao": f"{finalidade.rstrip('. ')}. {rend}." if finalidade else f"{rend}.",
                      "agenda_dias": "todos", "dias": dias, "ultima_leitura": ultima["inicio"] if ultima else None, "achados": len(livros),
                      "diagnostico": _diagnostico_motor(ultima, t),
                      "rendimento": {"execucoes_30d": len(e30), "falhas_30d": sum(1 for e in e30 if e["erro"]), "achados_30d": t["achados"],
                                     "aceitos_30d": t["aceitos"], "livros": len(livros), "com_estrela": com_estrela},
                      "situacao": situacao})
    return saida


def _motores(sis: Sistema) -> tuple[list[dict], dict, dict]:
    """O estado de cada um dos 47 motores, a descrição e os números, pelo que o sistema registra."""
    ex = sis.execucoes()
    status, descricao, sala = [], {}, []
    for m in sis.estudo:
        mid, nome = m["id"], m["nome"]
        cfg = sis.configs.get(mid, {})
        construido = mid in sis.registrados or m["tipo"] == "piloto" and m["situacao"] == "conforme"
        execs = ex.get(mid, [])
        ultima = execs[0] if execs else None
        hoje = [e for e in execs if _data_br(e["inicio"]) == sis.hoje]
        fontes = sis.estado(mid)
        falhas = sum(1 for f in fontes if f["situacao"] == "erro") if fontes else 0
        if not construido:
            luz, res = "cinza", f"a construir ({m['situacao']})"
        elif not ultima:
            luz, res = "cinza", "construído; ainda sem execução registrada"
        elif ultima["erro"]:
            luz, res = "vermelho", f"a última execução falhou: {str(ultima['erro'])[:160]}"
        elif hoje:
            n = sum(e["achados"] or 0 for e in hoje)
            # 05/11/2026 (titular): os SINAIS, além do resultado — fonte pendente no computador local, abandonada, falhando,
            # dias sem novidade, nunca entregou (antes: verde só por ter rodado sem erro)
            from ..cerebro.sinais_motores import sinais as _sinais
            sg = _sinais(sis.cer, mid)
            nov = sg["ultima_novidade"]
            luz = sg["luz"] or ("vermelho" if fontes and falhas == len(fontes) else "verde")
            res = (f"leu hoje ({len(hoje)}x): {n} achado(s) · {sg['lidas']} fonte(s) lida(s), {sg['sem_mudanca']} sem mudança"
                   + (f" · última novidade em {nov[8:10]}/{nov[5:7]}" if nov else "") + "".join(f" · ⚠ {x}" for x in sg["sinais"])
                   # 14/11/2026 (R56, S4): a coleta local é informação do motor, sem o símbolo de alerta
                   + (f" · {len(sg['coleta_local'])} fonte(s) exigem coleta local: {', '.join(sg['coleta_local'])[:160]}" if sg.get("coleta_local") else "")
                   + (f" · {len(sg['aguardando_primeira_leitura'])} fonte(s) aguardando a primeira leitura" if sg.get("aguardando_primeira_leitura") else ""))
        else:
            luz, res = "cinza", f"não leu hoje (última leitura em {_data_br(ultima['inicio'])})"
        ag = sis.agenda.get(mid, {})
        status.append(
            _item(
                "status_motor",
                id=mid,
                nome=nome,
                luz=luz,
                resultado=res,
                leitura_do_dia={"estado": "leu" if hoje else "sem leitura", "texto": res},
                luz_do_dia=luz,
                resultado_do_dia=res,
                observacoes=[m["observacao"]] if m.get("observacao") else [],
                ultima_leitura=(ultima["inicio"] if ultima else ""),
                agenda=", ".join(ag.get("horarios", [])) and f"ponto de partida {', '.join(ag.get('horarios', []))} (o Cérebro decide)",
            )
        )
        sala.append(_item("sala_motor", id=mid, nome=nome, luz=luz, ultima_leitura=(ultima["inicio"] if ultima else ""), resultado=res))
        rotas = [{"nome": f.get("nome", ""), "url": f.get("url", ""), "tipo": f.get("tipo", "pagina")} for f in cfg.get("fonte", [])]
        rotas += [{"nome": f"alvo · {a.get('nome', '')}", "url": (a.get("enderecos") or [""])[0], "tipo": "alvo"} for a in cfg.get("alvo", [])]
        lex = cfg.get("lexico", {})
        descricao[mid] = _item(
            "descricao_motor",
            nome=nome,
            perfil=m["categoria_nome"],
            tipo=m["tipo"],
            finalidade=m["finalidade"] or (cfg.get("motor") or {}).get("finalidade", ""),
            coleta=("computador local" if any(f.get("exige_brasil") for f in cfg.get("fonte", [])) else "nuvem") if construido else "",
            objetivo=(cfg.get("motor") or {}).get("finalidade", ""),
            como_funciona=(
                f"{len(cfg.get('fonte', []))} rota(s) e {len(cfg.get('alvo', []))} alvo(s); canal {(cfg.get('motor') or {}).get('canal', '')}"
                if cfg
                else ("piloto" if m["tipo"] == "piloto" else "")
            ),
            agenda=", ".join(ag.get("horarios", [])),
            agenda_detalhe={
                "horarios_brt": ",".join(ag.get("horarios", [])),
                "dias": "todos" if ag else "",
                "cadencia_dias": 1 if ag else 0,
                "por_que_esta_hora": ag.get("motivo", ""),
            },
            para_afiar=list((cfg.get("aprendizado") or {}).get("licoes", []))[:5],
            rotas=rotas,
            dominios=sorted({urlsplit(r["url"]).hostname or "" for r in rotas} - {""}),
            lexico_1=list(lex.get("termos", [])),
            veto_motor=list(lex.get("vetos", [])),
            numeros={"execucoes": len(execs), "achados": sum(e["achados"] or 0 for e in execs), "fontes": len(fontes), "fontes_com_erro": falhas},
        )
    return status, descricao, {"motores": sala}


def _achados_por_motor(sis: Sistema) -> dict[str, dict]:
    prazo = {r[0]: r[1] for r in sis.bib.execute("SELECT livro_id, inscricao_fim FROM livro_dados")}
    out: dict[str, dict] = {}
    # 09/11/2026 (R50): o histórico dos motores extintos conta no motor que os reúne (os nomes anteriores)
    _grupo: dict[str, list[str]] = defaultdict(list)
    for (mot,) in sis.bib.execute("SELECT DISTINCT motor FROM achado"):
        _grupo[APELIDO(mot)].append(mot)
    _cont = []
    for mid, nomes in _grupo.items():
        marcas = ",".join("?" * len(nomes))
        t, u = sis.bib.execute(f"SELECT COUNT(*), COUNT(DISTINCT livro_id) FROM achado WHERE motor IN ({marcas})", nomes).fetchone()
        _cont.append((mid, t, u, nomes))
    for mid, total, unicas, nomes in _cont:
        ult = [
            _item(
                "achado_ultimo",
                id=r["id"],
                titulo=r["titulo"],
                site_oficial=r["link_oficial"] or "",
                livro_vinculado={"id": r["livro_id"], "ligado": bool(r["livro_id"]), "estado": "ligado ao livro" if r["livro_id"] else "sem livro"},
                decisao=r["decisao"] or "",
                url=r["link_divulgacao"] or "",
                publicado_em=r["publicado_em"],
                visto_em=r["encontrado_em"],
                prazo=prazo.get(r["livro_id"]),
                uf=(json.loads(r["dados"] or "{}") or {}).get("uf"),
            )
            for r in sis.bib.execute(f"SELECT * FROM achado WHERE motor IN ({','.join('?' * len(nomes))}) ORDER BY encontrado_em DESC LIMIT 5", nomes)
        ]
        out[mid] = {"total_registros": total, "total_unicas": unicas, "ultimas": ult}
        # 27/10/2026: os pilotos gravam com o nome curto; a linha do quadro procura pelo id do motor
        if mid in ("espiao", "interceptador"):
            out["piloto-aberto" if mid == "espiao" else "piloto-interceptador"] = out[mid]
    return out


def _editais(sis: Sistema) -> tuple[list[dict], list[dict], dict, list[dict]]:
    """As oportunidades abertas (os livros com prazo aberto), o calendário e a Bússola das fontes com editais."""
    livros = sis.livros_abertos()
    ids = [r["id"] for r in livros]
    certs, listas = sis.certidoes(ids), sis.checklist(ids)
    motor_de = sis.motor_do_livro()
    nomes = {m["id"]: m["nome"] for m in sis.estudo}
    editais, eventos, sem_data, por_motor = [], [], [], defaultdict(list)
    for r in livros:
        c = certs.get(r["id"], {})
        mid = motor_de.get(r["id"], "")
        editais.append(
            _item(
                "edital",
                id=r["id"],
                titulo=r["titulo"],
                url=r["link_oficial"] or r["link_divulgacao"] or "",
                fonte_id=mid,
                fonte_nome=nomes.get(mid, mid),
                territorio=r["abrangencia"] or "",
                uf=r["uf"],
                uf_exibicao=r["uf"] or "",
                abrangencia=r["abrangencia"] or "",
                nivel=r["esfera"] or "",
                status="aberto",
                area=r["area_d"] or r["tema"] or "",
                objeto=c.get("Objeto") or "",
                inicio=r["inscricao_inicio"] or "",
                fim=r["inscricao_fim"] or "",
                estado_export="aberto",
                valor_texto=c.get("Valor") or "",
                etapa=r["fase"],
                etapa_nome=FASES.get(r["fase"], r["fase"]),
                selo_validacao=r["estrela"] or "",
                validacao=r["validacao"] or "",
                situacao_inscricao="aberta",
            )
        )
        for tipo, data in (("abertura", r["inscricao_inicio"]), ("encerramento", r["inscricao_fim"]), ("resultado", r["resultado_em"])):
            if data:
                eventos.append(_item("evento", data=data, tipo=tipo, edital_id=r["id"], titulo=r["titulo"], area=r["area_d"] or r["tema"] or ""))
        if not r["resultado_em"]:
            sem_data.append({"edital_id": r["id"], "titulo": r["titulo"], "alerta": "sem data de resultado certificada"})
        # 25/12/2026 (R11, R40): o dispensado sai como dispensado, com o porquê. A página já o escrevia e o dado não vinha: 202 eram «não comprovado»
        tem = {i: x for i, x in listas.get(r["id"], {}).items() if x["s"]}
        analise = [{"item": i, "valor": tem[i]["v"] if i in tem else None, "comprovado": i in tem,
                    **({"dispensado": True} if i in tem and tem[i]["s"] == "dispensado" else {})} for i in ITENS_DO_CARTORIO]
        por_motor[mid].append(
            _item(
                "bussola_edital",
                id=r["id"],
                titulo=r["titulo"],
                url=r["link_oficial"] or r["link_divulgacao"] or "",
                uf=r["uf"],
                area=r["area_d"] or r["tema"] or "",
                nivel=r["esfera"] or "",
                fim=r["inscricao_fim"],
                estado_export="aberto",
                objeto=c.get("Objeto"),
                valor_texto=c.get("Valor"),
                analise_etapa2=analise,
                comprovados=sum(a["comprovado"] for a in analise),
                total_itens=len(ITENS_DO_CARTORIO),
                anexos_pendentes="Anexos" not in tem,
            )
        )
    fontes = [
        dict(
            _item("bussola_fonte", fonte_id=mid, fonte_nome=nomes.get(mid, mid) or "sem motor registrado", categoria=_categoria(sis, mid, "regular")),
            editais=eds,
        )
        for mid, eds in sorted(por_motor.items(), key=lambda x: -len(x[1]))
    ]
    proximos = [
        {"data": r["inscricao_fim"], "tipo": "encerramento", "edital_id": r["id"], "titulo": r["titulo"]}
        for r in livros
        if r["inscricao_fim"] and r["inscricao_fim"] <= (datetime.fromisoformat(sis.hoje) + timedelta(days=30)).date().isoformat()
    ]
    cal = {
        "marcos": [e for e in eventos if e["tipo"] == "resultado"],
        "proximos": proximos,
        "total": len(eventos),
        "sem_data": sem_data,
        "recursos_abertos": 0,
        "nota": "datas certificadas pelo Cartório; sem data, alerta (nunca estimativa)",
    }
    return editais, eventos, cal, fontes


def _bussola(sis: Sistema, molde: dict, fontes: list[dict], status: list[dict]) -> tuple[dict, dict]:
    ex = sis.execucoes()
    por_dia: dict[str, dict] = defaultdict(lambda: {"ok": 0, "falha": 0, "novas": 0, "cats": set()})
    tipo = {m["id"]: m["tipo"] for m in sis.estudo}
    for mid, lst in ex.items():
        for e in lst:
            d = por_dia[_data_br(e["inicio"])]
            d["falha" if e["erro"] else "ok"] += 1
            d["novas"] += e["achados"] or 0
            d["cats"].add(_categoria(sis, mid, tipo.get(mid, "regular")))
    dias = [
        _item(
            "bussola_dia",
            data=d,
            houve_busca=True,
            camadas=sorted(v["cats"]),
            categorias_ativas=sorted(v["cats"]),
            fontes_ok=v["ok"],
            fontes_falha=v["falha"],
            novas=v["novas"],
            encontrado=v["novas"] > 0,
            situacao="encontrado" if v["novas"] else "sem novidade",
            integridade="com_falhas" if v["falha"] else "ok",
        )
        for d, v in sorted(por_dia.items())
    ]
    construidos = [s for s in status if not s["resultado"].startswith("a construir")]
    cobertura = Counter(_categoria(sis, s["id"], tipo.get(s["id"], "regular")) for s in construidos)
    b = copy.deepcopy(molde)
    b.update(
        {
            "dias": dias,
            "categorias": {k: {"rotulo": r, "cor": c} for k, (r, c) in CATEGORIAS.items()},
            # 05/11/2026: os DIAS com captação em cada frente (a legenda diz «dias com captação»; antes, o número de motores)
            "frentes_cobertura": {k: sum(1 for v in por_dia.values() if k in v["cats"] and v["novas"]) for k in CATEGORIAS},
            "frentes_sem_cobertura": [k for k in CATEGORIAS if not cobertura.get(k)],
            "fontes_com_editais": fontes,
            "regra": "cada dia mostra as execuções dos motores registradas no Cérebro; as fontes com editais são os livros com prazo aberto",
        }
    )
    abertos = [e for f in fontes for e in f["editais"]]
    urgentes = [e for e in abertos if e["fim"] and e["fim"] <= (datetime.fromisoformat(sis.hoje) + timedelta(days=7)).date().isoformat()]
    nomes = {f["fonte_id"]: f["fonte_nome"] for f in fontes}
    farol = _regua(sis.bib)["validadas"]   # N-06 (25/11/2026): o Farol da régua única (a aberta no Farol, sem o mecanismo)
    dominios = {
        urlsplit(u).hostname
        for c in sis.configs.values()
        for u in [f.get("url", "") for f in c.get("fonte", [])] + [e for a in c.get("alvo", []) for e in a.get("enderecos", [])]
    } - {None, ""}
    painel = {
        "novas_ultima": dias[-1]["novas"] if dias else 0,
        "fontes_ativas": len(construidos),
        "sites": len(dominios),
        "verificados": farol,
        "verificados_semana": 0,
        "urgentes_7d": len(urgentes),
        "casos_farol": farol,
        "casos_nota": "",
        "atualizacoes": [
            _item(
                "atualizacao",
                data=e["fim"],
                tipo="prazo",
                titulo="Prazo se aproximando",
                sub=f"{next((nomes[f['fonte_id']] for f in fontes if e in f['editais']), '')} · encerra {e['fim'][8:10]}/{e['fim'][5:7]}",
                id=e["id"],
            )
            for e in sorted(urgentes, key=lambda x: x["fim"])
        ],
    }
    return b, painel


LEGISLATIVO = {"camara-goiania-pl": "Câmara Municipal de Goiânia", "alego-pl": "Assembleia Legislativa de Goiás (ALEGO)",
               "congresso-nacional": "Congresso Nacional"}


def _legislativo(sis, agora: str) -> dict[str, Any]:
    """31/10/2026 (titular: "a tela Legislativo não tem nenhuma informação"): o arquivo vinha de um molde vazio; agora, os
    atos dos motores legislativos (a exceção da R35: ficam na Biblioteca mesmo sem livro), por casa e por tipo."""
    import json as _json

    ph = ",".join("?" * len(LEGISLATIVO))
    itens = []
    for r in sis.bib.execute(f"SELECT id, motor, titulo, link_oficial, link_divulgacao, encontrado_em, dados, livro_id FROM achado "
                             f"WHERE motor IN ({ph}) ORDER BY encontrado_em DESC", tuple(LEGISLATIVO)):
        try:
            d = _json.loads(r["dados"] or "{}")
        except ValueError:
            d = {}
        t = str(r["titulo"] or "")
        tipo = ("Utilidade pública" if re.search(r"(?i)utilidade p[uú]blica", t + " " + str(d.get("fonte") or "")) else
                "Orçamento (LOA / emendas)" if re.search(r"(?i)emenda|or[cç]amento|\bloa\b", t) else
                "Projeto de lei" if re.search(r"(?i)projeto de lei|\bpl\b|\bplc\b|\bpls\b", t) else "Outro ato legislativo")
        num = re.search(r"(?i)n[ºo°.]?\s*(\d[\d.]*/\d{4})", t)
        data = str(d.get("data") or r["encontrado_em"] or "")
        itens.append({"id": r["id"], "casa": r["motor"], "casa_nome": LEGISLATIVO[r["motor"]], "tipo": tipo, "titulo": t,
                      "entidade": str(d.get("orgao") or ""), "autor": "", "numero": num.group(1) if num else "", "apresentado_em": data,
                      "url": r["link_oficial"] or r["link_divulgacao"] or "", "livro": r["livro_id"] or "",
                      "movimentacoes": [{"data": data, "descricao": str(d.get("fonte") or "registrado pelo motor")}]})
    por_casa, por_tipo = Counter(x["casa_nome"] for x in itens), Counter(x["tipo"] for x in itens)
    return {"atualizado_em": agora, "regra": "os atos dos motores legislativos (Câmara Municipal de Goiânia, ALEGO e Congresso Nacional)",
            "total": len(itens), "por_casa": dict(por_casa), "por_tipo": dict(por_tipo), "itens": itens}


ARQUIVADAS_NO_MAPA = 25


def arquivadas(itens: list[dict[str, Any]], agora: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """R156 (titular, 02/01/2027): a lista inteira das arquivadas sai num arquivo próprio, lido só a pedido, e o arquivo que toda página carrega
    leva as 25 encerradas mais recentes, a conta e os valores dos filtros. As 4.258 eram 1,75 dos 3,25 MB dele. Antes vêm as que já encerraram, da
    mais recente para a mais antiga; depois as arquivadas com o prazo adiante (um prazo de 2111 abria a lista) e, no fim, as sem data."""
    hoje = agora[:10]
    ordem = sorted(itens, key=lambda x: str(x.get("fim") or ""), reverse=True)
    ordem.sort(key=lambda x: 2 if not x.get("fim") else 0 if str(x["fim"])[:10] < hoje else 1)
    return ({"em": agora, "itens": ordem},
            {"arquivados": ordem[:ARQUIVADAS_NO_MAPA], "arquivados_total": len(ordem),
             "arquivados_ufs": sorted({x["uf"] for x in ordem if x.get("uf")}), "arquivados_areas": sorted({x["area"] for x in ordem if x.get("area")})})


def _marcar_fora(fluxo: dict[str, Any], fora: dict[str, str]) -> int:
    """R67 (titular, 23/12/2026: «ficar apresentando apenas aquilo que é oportunidade»): o livro aberto que o Enquadramento diz
    não servir à associação leva o motivo em «fora»; o calendário e a lista de abertas o tiram da vista principal, com um botão
    para vê-lo. Só a vista: nada sai da Biblioteca nem das contas (R46). Sem o Enquadramento, nada é marcado e tudo aparece."""
    n = 0
    for x in fluxo.get("calendario") or []:                          # o mesmo registro está em itens_por_uf
        if x["id"] in fora:
            x["fora"] = fora[x["id"]]
            n += 1
    return n


def _fluxo(sis: Sistema, agora: str) -> dict:
    """O mapa das oportunidades (fluxo_oportunidades.json), do banco: abertas são os livros com prazo aberto; confirmadas, as
    abertas com a origem confirmada e com o objeto e o prazo certificados; a validação aplicada é a do Cartório."""
    f = _molde("fluxo_oportunidades.json")
    livros = sis.livros_abertos()
    ids = [r["id"] for r in livros]
    certs = sis.certidoes(ids)
    listas = sis.checklist(ids)
    motor_de = sis.motor_do_livro()
    # 06/11/2026 (parecer): o mesmo universo do total — os livros vivos (antes contava os dados de todos os livros, inclusive
    # os excluídos, e «sem_decisao» saía −5.433)
    validados = sis.bib.execute("SELECT COUNT(*) FROM livro_dados d JOIN livro l ON l.id = d.livro_id "
                                "WHERE l.situacao NOT IN ('excluido', 'unido')").fetchone()[0]
    total = sis.bib.execute("SELECT COUNT(*) FROM livro WHERE situacao NOT IN ('excluido', 'unido')").fetchone()[0]
    itens, confirmadas, possiveis, por_uf, cal = [], [], [], defaultdict(lambda: {"confirmadas": 0, "possiveis": 0}), []
    REP = _replicadores()
    origem_ct, tipo_ct, val_ct = Counter(), Counter(), Counter()
    for r in livros:
        c = certs.get(r["id"], {})
        # R46 (titular, 05/11/2026: "220 abertas, 46 em verificação e 130/220 — dados contraditórios"): UMA régua, do banco —
        # VALIDADA é a aberta no Farol (passou pela verificação); EM VERIFICAÇÃO é a aberta numa etapa da esteira do Cartório.
        # Antes: a tela inicial usava a estrela (prata/ouro), a Bússola o campo «validacao» e o parâmetro a análise externa
        conf = r["fase"] == "farol"
        mid = motor_de.get(r["id"], "")
        origem = "Piloto - Espião" if mid == "espiao" else "Piloto - Interceptador" if mid == "interceptador" else "motor"
        tipo = "empresa/instituto" if (r["esfera"] or "").lower().startswith("priv") else "ente público"
        origem_ct[origem] += 1
        tipo_ct[tipo] += 1
        val_ct[r["validacao"] or "pendente"] += 1
        uf = _uf_publicada(r["uf"], r["abrangencia"])
        lo_rep = _de_replicador(r["link_oficial"], REP)
        por_uf[uf]["confirmadas" if conf else "possiveis"] += 1
        item = _item(
            "fluxo_item",
            id=r["id"],
            titulo=r["titulo"],
            orgao=r["orgao"],
            uf=r["uf"],
            inicio=r["inscricao_inicio"],
            fim=r["inscricao_fim"],
            link_oficial="" if lo_rep else (r["link_oficial"] or ""),
            origem=(f"motor {mid}" if mid else "livro migrado (sem motor registrado)") if origem == "motor" else origem,
            tipo=tipo,
            objeto=c.get("Objeto"),
            confirmada=conf,
            url=r["link_oficial"] or r["link_divulgacao"] or "",
            area=_area_publicada(r["area_d"] or r["tema"]),
            livro_vinculado={"id": r["id"], "ligado": True},
            validacao=r["validacao"] or "",
            estado="validada" if conf else "em verificação",
            selo_livro=r["selo_livro"] or "",
            selo=r["estrela"] or "",
            site_oficial_conhecido=r["origem"] == "confirmado" and not lo_rep,
            checklist=listas.get(r["id"]) or _item("fluxo_item")["checklist"],
            etapa=r["fase"] or "",
            escada=r["escada"] or "",
            codigo=r["codigo"] or "",
        )
        itens.append((uf, item))
        (confirmadas if conf else possiveis).append(item)
        cal.append(item)
    estrela = Counter(r["estrela"] or "sem" for r in livros)
    f["validacao"].update(
        {"aplicada": True, "decisoes": validados, "arquivos": ["biblioteca.db (livro_dados: a validação do Cartório)"], "sem_decisao": total - validados}
    )
    f["parametro"].update(
        {
            "regra": "R46: aberta = livro com prazo de inscrição aberto (ou fluxo contínuo) fora do arquivo; validada = a aberta no Farol; "
                     "em verificação = a aberta numa etapa da esteira do Cartório (validadas + em verificação = abertas)",
            "abertas": len(livros),
            "validadas": sum(1 for r in livros if r["fase"] == "farol"),                     # R46: a mesma régua da marca «confirmada»
            "em_verificacao": sum(1 for r in livros if r["fase"] != "farol"),
            "em": agora[:10],
            "estantes": {"ouro": estrela.get("ouro", 0), "prata": estrela.get("prata", 0), "bronze": estrela.get("bronze", 0), "sem_livro": 0},
            "fonte": "biblioteca.db",
        }
    )
    f["etapas"].update(
        {
            "possiveis_abertas": len(livros),
            "confirmadas_com_minimo": len(confirmadas),
            "por_origem": {
                "motor": origem_ct.get("motor", 0),
                "Piloto - Espião": origem_ct.get("Piloto - Espião", 0),
                "Piloto - Interceptador": origem_ct.get("Piloto - Interceptador", 0),
            },
            "por_tipo": {
                "ente público": tipo_ct.get("ente público", 0),
                "empresa/instituto": tipo_ct.get("empresa/instituto", 0),
                "menção em diário oficial": 0,
            },
            "por_validacao": {"valida_aberta": val_ct.get("aprovado", 0), "valida_fora_abrangencia": 0, "pendente": len(livros) - val_ct.get("aprovado", 0)},
        }
    )
    por_mes = defaultdict(lambda: {"criados": 0, "com_resultado": 0})
    for (mes,) in sis.bib.execute("SELECT substr(criado_em, 1, 7) FROM livro WHERE situacao NOT IN ('excluido', 'unido')"):
        por_mes[mes]["criados"] += 1
    ligados = sis.bib.execute("SELECT COUNT(DISTINCT livro_id) FROM achado WHERE livro_id IS NOT NULL").fetchone()[0]
    # 31/10/2026 (titular: "por que 3.355 fontes monitoradas de 3.983?"): o número contava os livros com algum achado (quase
    # todos, por definição), não o monitoramento. Agora: o ATIVO (prazo aberto), o PREDITIVO (encerrada, à espera da próxima
    # edição) e os SEM PRAZO (ainda em trabalho)
    mon = dict(sis.bib.execute(
        "SELECT CASE WHEN d.situacao_prazo = 'aberta' THEN 'ativo' WHEN d.situacao_prazo = 'encerrada' THEN 'preditivo' ELSE 'sem_prazo' END, "
        "COUNT(*) FROM livro l LEFT JOIN livro_dados d ON d.livro_id = l.id WHERE l.situacao NOT IN ('excluido', 'unido') GROUP BY 1").fetchall())
    agrupados = defaultdict(list)
    for uf, it in itens:
        agrupados[uf].append(it)
    f.update(
        {
            "em": agora,
            "regra": "o mapa das oportunidades abertas, da Biblioteca do sistema novo",
            "selos": {"ouro": estrela.get("ouro", 0), "prata": estrela.get("prata", 0), "bronze": estrela.get("bronze", 0)},
            "mapa": {"total": {"confirmadas": len(confirmadas), "possiveis": len(possiveis)}, "por_uf": dict(por_uf)},
            "calendario": sorted(cal, key=lambda x: x["fim"] or "9999"),
            "confirmadas": confirmadas,
            "possiveis_sem_minimo": possiveis,
            "itens_por_uf": dict(agrupados),
        }
    )
    com_edicoes = sis.bib.execute("SELECT COUNT(*) FROM livro WHERE situacao NOT IN ('excluido', 'unido') "
                                  "AND selo_livro IN ('bronze', 'prata', 'ouro')").fetchone()[0]
    f["livros_do_sistema"].update(
        {"por_mes": dict(por_mes), "catalogo": total, "ligados": ligados, "monitorados_abertos": len(livros), "com_historico_de_edicoes": com_edicoes,
         "monitorado_ativo": mon.get("ativo", 0), "monitorado_preditivo": mon.get("preditivo", 0), "sem_prazo": mon.get("sem_prazo", 0)}
    )
    return f


def _tabelas(sis: Sistema, status: list[dict], descricao: dict, agora: str) -> dict[str, dict]:
    """As tabelas compactas (campos + linhas): os motores (uma linha por motor do estudo), as abertas (uma por livro com prazo
    aberto) e as empresas (a base Especial)."""
    itens = _molde("itens.json")
    luz = {s["id"]: s for s in status}
    linhas_m = []
    for m in sis.estudo:
        cfg = sis.configs.get(m["id"], {})
        mot = cfg.get("motor") or {}
        d = descricao.get(m["id"], {})
        rotas = d.get("rotas") or []
        st = luz.get(m["id"], {})
        valores = {
            "id": m["id"],
            "nome_classificado": m["nome"],
            "programa": m["nome"],
            "objeto_area": m["categoria_nome"].split(" — ")[0].split(" (")[0],
            "geo": "GO" if mot.get("uf") == "GO" else "BR",
            "ativa": not st.get("resultado", "").startswith("a construir"),
            "achados": (d.get("numeros") or {}).get("achados", 0),
            "orgao": mot.get("orgao") or m["categoria_nome"],
            "pagina": rotas[0]["url"] if rotas else None,
            "tipo": m["categoria"],
            "familia": m["categoria_nome"],
            "uf": mot.get("uf"),
            "goias": mot.get("uf") == "GO",
            "ultima_leitura": st.get("ultima_leitura") or None,
            "motivo_status": st.get("resultado"),
            "validacao": m["situacao"],
            "papel": m["tipo"],
        }
        linhas_m.append([valores.get(c) for c in itens["campos_motores"]])
    mo = _molde("motores.json")
    mo.update({"campos": itens["campos_motores"], "dic": {}, "linhas": linhas_m})
    mo["oficiais"] = _motores_de_busca(sis)   # o quadro "Motores de Busca" (26/10/2026): os 47 motores, o calendário e o rendimento
    _c = dict(sis.bib.execute("SELECT livro_id, COUNT(DISTINCT item) FROM certidao WHERE situacao IN ('comprovado','dispensado') GROUP BY livro_id").fetchall())
    _v = [r[0] for r in sis.bib.execute("SELECT id FROM livro WHERE situacao NOT IN ('excluido', 'unido')")]
    _hoje = [e for es in sis.execucoes().values() for e in es if _data_br(e["inicio"]) == sis.hoje]
    _novos_hoje = sis.bib.execute("SELECT COUNT(*) FROM livro WHERE substr(criado_em, 1, 10) = ?", (sis.hoje,)).fetchone()[0]
    mo["resumo"] = {
        **(mo.get("resumo") or {}),
        "gerado_em": agora,
        "total": len(linhas_m),
        "dia_de_referencia": sis.hoje,
        "por_familia": dict(Counter(m["categoria_nome"] for m in sis.estudo)),
        "completos": sum(1 for i in _v if _c.get(i, 0) >= 12),                       # os livros com os 12 itens
        "media_camadas": round(sum(min(12, _c.get(i, 0)) for i in _v) / len(_v), 1) if _v else 0,
    }
    mo["relatorio_hoje"] = {"data": sis.hoje, "blocos": {}, "consolidado": {
        "blocos_executados": [f"{len({e['motor'] for e in _hoje})} motor(es) em {len(_hoje)} execução(ões)"] if _hoje else [],
        "sensores": len({e["motor"] for e in _hoje}),
        "achados": sum(e["achados"] or 0 for e in _hoje), "novos_na_base": _novos_hoje, "atualizado_em": agora}}
    livros = sis.livros_abertos()
    certs = sis.certidoes([r["id"] for r in livros])
    motor_de = sis.motor_do_livro()
    nomes = {m["id"]: m["nome"] for m in sis.estudo}
    linhas_a = []
    for r in livros:
        c = certs.get(r["id"], {})
        fim = r["inscricao_fim"]
        valores = {
            "id": r["id"],
            "titulo": r["titulo"],
            "url": r["link_oficial"] or r["link_divulgacao"],
            "fonte_nome": nomes.get(motor_de.get(r["id"], ""), motor_de.get(r["id"])),
            "orgao": r["orgao"],
            "uf": "" if _uf_publicada(r["uf"], r["abrangencia"]) == "__nac__" else r["uf"],
            "nivel": r["esfera"],
            "area": _area_publicada(r["area_d"] or r["tema"]),
            "fim": fim,
            "prazo_texto": f"até {fim[8:10]}/{fim[5:7]}/{fim[:4]}" if fim else None,
            "valor_texto": c.get("Valor"),
            "coletado_em": r["criado_em"],
            "situacao": "aberta",
            "objeto": c.get("Objeto"),
            "selo_validacao": r["estrela"],
            "validacao": r["validacao"],
        }
        linhas_a.append([valores.get(cc) for cc in itens["campos_abertas"]])
    ab = _molde("abertas.json")
    ab.update({"campos": itens["campos_abertas"], "dic": {}, "linhas": linhas_a, "total": len(linhas_a)})
    ab["contabilidade"] = {**(ab.get("contabilidade") or {}), "publicadas": len(linhas_a)}
    em = _molde("empresas.json")
    em["gerado_em"] = agora
    if sis.esp is not None:
        inc = defaultdict(list)
        for r in sis.esp.execute("SELECT cnpj, lei, ano, valor, fonte FROM incentivo"):
            inc[r["cnpj"]].append({"lei": r["lei"], "ano": r["ano"], "valor": r["valor"], "fonte": r["fonte"]})
        por_uf: dict[str, list] = defaultdict(list)                  # todas as empresas da Biblioteca, cada uma na aba do seu estado
        from ..especial.ativas import ativas
        for r in sis.esp.execute(f"SELECT * FROM empresa WHERE {ativas(sis.esp)} ORDER BY razao_social"):   # R61: sem as excluídas
            por_uf["GO" if r["uf"] in ("GO", "BR", None, "") else r["uf"]].append(_item(
                "empresa",
                id=r["cnpj"],
                nome=r["razao_social"],
                nome_fantasia=r["nome_fantasia"],
                cnpj=r["cnpj"],
                municipio=r["municipio_ibge"],
                cnae=r["atividade_principal"],
                porte=r["porte"],
                elegivel=bool(inc.get(r["cnpj"])),
                destinacoes=inc.get(r["cnpj"], []),
                fontes=sorted({i["fonte"] for i in inc.get(r["cnpj"], []) if i["fonte"]}),
            ))
        for uf, empresas in por_uf.items():
            aba = em["estados"].get(uf) or {"nome": uf}
            aba.update({"ativo": True, "gerado_em": agora, "total": len(empresas), "com_cadastro": len(empresas),
                        "elegiveis": sum(1 for e in empresas if e["elegivel"]), "empresas": empresas})
            if uf == "GO":
                aba["nome"] = "Goiás"
            em["estados"][uf] = aba
    return {"motores.json": mo, "abertas.json": ab, "empresas.json": em}


# 01/11/2026 (titular: "os botões do pedido anterior não foram implantados; continuam iguais"): o site foi publicado com o
# código novo, mas a página carregava amc-menu.css e amc-menu.js SEM marcador de versão, e o navegador (e o GitHub Pages,
# que guarda por 10 minutos) seguia servindo a cópia antiga. Agora cada arquivo leva a impressão digital do conteúdo:
# mudou o arquivo, mudou o endereço, e o navegador busca a versão nova.
VERSIONADOS = ("amc-menu.css", "amc-menu.js", "livro3d.css", "livro3d.js", "pergaminho.css", "pergaminho.js", "oscs.css", "oscs-arquivo.js", "oscs.js",
               "oscs-trilha.js", "oscs-parlamentares.js", "oscs-emendas.js", "oscs-processos.js", "biblioteca-historico.js", "biblioteca-historico.css",
               "farol.css", "farol.js",
               "giroscopio/giroscopio.html", "farol-documentos.js", "farol-plano.js", "farol-motor.js", "farol-gestao.css", "farol-gestao.js", "farol-cena.js",
               "farol-drive.js", "farol-acervo.js", "farol-agua.js", "ceu-estrelado.js", "fundo-serra.js",
               "bussola-motores.css", "bussola-motores.js", "eldorado-dia.css", "eldorado-dia.js",
               "empresas-pedido.js", "farol-empresas.js", "farol-empresas.css",
               "sala-controle.css", "sala-controle.js", "github-pedido.js")


def _versionar(saida: Path) -> dict[str, str]:
    import hashlib

    impressoes = {n: hashlib.sha1((saida / n).read_bytes()).hexdigest()[:10] for n in VERSIONADOS if (saida / n).exists()}
    for pag in (saida / "dashboard.html", saida / "farol.html"):
        if not pag.exists() or not impressoes:
            continue
        s = pag.read_text(encoding="utf-8")
        for n, h in impressoes.items():
            s = re.sub(r'(["(])' + re.escape(n) + r'(\?v=[0-9a-f]+)?(["\)])', lambda m, n=n, h=h: f"{m.group(1)}{n}?v={h}{m.group(3)}", s)
        pag.write_text(s, encoding="utf-8")
    return impressoes


def gerar(saida: Path, raiz: Path = Path(".")) -> dict[str, int]:
    sis = Sistema(raiz)
    agora = _agora().isoformat(timespec="seconds")
    D = _molde("dashboard-dados.json")
    status, descricao, _sala = _motores(sis)            # a Sala vem da produção (R53); aqui, os motores das outras abas
    editais, eventos, cal, fontes = _editais(sis)
    bussola, bussola_painel = _bussola(sis, D["bussola"], fontes, status)
    # 23/11/2026 (C-03): a aplicação dos eventos não terminou no tempo do Painel — os livros são os da guarda (a hora vem no
    # ELDORADO_LIVROS_DE) e a Sala é a medida pela produção; a tela avisa, em vez de não publicar nada
    D["livros_de"] = os.environ.get("ELDORADO_LIVROS_DE") or None
    D.update({"gerado_em": agora, "editais": editais, "eventos": eventos, "calendario_decisao": cal, "bussola": bussola, "bussola_painel": bussola_painel})
    total = sis.bib.execute("SELECT COUNT(*) FROM livro WHERE situacao NOT IN ('excluido', 'unido')").fetchone()[0]
    leis = sis.bib.execute("SELECT COUNT(*) FROM lei").fetchone()[0]
    D["biblioteca"].update(
        {"biblioteca": "Biblioteca do Eldorado (biblioteca.db)", "atualizado_em": agora, "acervos": {"leis": leis, "oportunidades": total, "associacoes": 0}}
    )
    # 06/11/2026 (rastreio): as normas por categoria, do banco (o molde trazia as 8 categorias vazias: «27 normas» no
    # cabeçalho e «0 norma(s)» em cada categoria)
    _L = _leis(sis.bib)
    _pt: dict[str, list] = {t: [] for t, _ in TEMAS_LEI} | {"constituicao_e_direitos": []}
    for x in _L:
        _pt[x["tema"]].append(x)
    D["biblioteca"].setdefault("detalhe", {})["leis"] = {"atualizado_em": agora, "total": len(_L),
                                                         "temas": {t: len(v) for t, v in _pt.items()}, "por_tema": _pt}
    fases = dict(sis.bib.execute("SELECT p.fase, COUNT(*) " + VIVOS + " GROUP BY p.fase").fetchall())
    D["fila_verificacao"].update({"gerado_em": agora, "total": fases.get("analise externa", 0)})
    D["farol_resumo"]["decisoes"].update({"elegiveis": _regua(sis.bib)["validadas"]})
    fora_da_associacao: dict[str, str] = {}
    # 22/12/2026 (auditoria): o Enquadramento estava vazio — nada comparava o edital com a associação que se inscreve
    try:
        from .enquadramento import montar as _enquadrar
        _t_enq = time.monotonic()
        _ab, _me = sis.livros_abertos(), sis.mecanismos()
        _enq = _enquadrar(sis.bib, _ab, _me, sis.certidoes({r["id"] for r in [*_ab, *_me]}), sis.hoje)
        D["enquadramento"] = _enq["enquadramento"]
        fora_da_associacao = _enq["fora"]
        D["biblioteca"]["acervos"]["associacoes"] = len(_enq["enquadramento"])
        D["farol_resumo"]["associacoes_publicas"] = [{"slug": x["associacao"], "nome": x["nome"]} for x in _enq["enquadramento"]]
        resumo_enq: Any = {**_enq["enquadramento"][0]["oportunidades_por_classe"], "nao_apta": _enq["conta"].get("nao_apta", 0),
                           "segundos": round(time.monotonic() - _t_enq, 1)}
    except Exception as e:  # noqa: BLE001 — o Enquadramento não derruba o painel; o motivo aparece na aba
        D["enquadramento"], D["enquadramento_erro"] = [], f"{type(e).__name__}: {str(e)[:200]}"
        resumo_enq = "::warning::" + D["enquadramento_erro"]
    # 23/12/2026 (R68): o Farol — os fatos de cada caso, os parâmetros e o que a Biblioteca ensinou (a decisão é na página, com o
    # perfil da associação, que fica só no navegador dela)
    farol: dict[str, Any] = {"gerado_em": agora, "casos": {}, "parametros": {}, "historico": {}, "normas": {}}
    try:
        from ..farol import casos as _farol
        from ..farol.normas import ler as _normas
        farol["parametros"] = _farol.para_a_pagina()
        farol["normas"] = _normas(raiz)
        farol["historico"] = _farol.historico_da_biblioteca(sis.bib, sis.hoje)
        farol["unidos"] = _farol.unidos(sis.bib)
        if D["enquadramento"]:
            _certs_enq = sis.certidoes({r["id"] for r in [*_ab, *_me]})
            farol["casos"] = _farol.montar(sis.bib, D["enquadramento"], [*_ab, *_me], _certs_enq, _L, sis.hoje)
        farol["enquadramento"] = D["enquadramento"]            # 24/12/2026 (R73): a página própria do Farol não carrega o painel inteiro
    except Exception as e:  # noqa: BLE001 — o Farol não derruba o painel; o motivo aparece na aba e no registro
        farol["erro"] = f"{type(e).__name__}: {str(e)[:200]}"
        print("::warning::Farol: " + farol["erro"])
    # 23/12/2026 (parecer da biblioteca): os editais que devem abrir — a previsão existia no banco e nenhuma tela a mostrava
    try:
        from ..analise.previsao import proximas as _proximas
        D["proximas_aberturas"] = _proximas(sis.bib, date.fromisoformat(sis.hoje))
    except Exception as e:  # noqa: BLE001 — a lista não derruba o painel; o motivo aparece na aba
        D["proximas_aberturas"], D["proximas_aberturas_erro"] = [], f"{type(e).__name__}: {str(e)[:200]}"
    arquivos: dict[str, Any] = {"farol.json": farol}
    erros_farol: dict[str, str] = {"editais": D["enquadramento_erro"]} if D.get("enquadramento_erro") else {}   # R140: o que falhou ao montar o Farol
    # 24/12/2026 (R73): a gestão da captação — as regras públicas, as empresas a visitar e os resultados achados
    try:
        from ..farol import gestao as _gestao
        arquivos["farol_gestao.json"] = {"gerado_em": agora, **_gestao.para_a_pagina(raiz),
                                        # 25/12/2026 (R82): a Biblioteca abre dentro do Farol — a situação e o tema de cada lei e as épocas que se repetem
                                        "leis": [{"id": x["id"], "titulo": x["titulo"], "link": x.get("link") or "", "tema": x.get("tema") or "",
                                                  "situacao": x.get("situacao") or "", "conferida_em": x.get("conferida_em") or ""} for x in _L],
                                        "aberturas": [{"data": x["data"], "titulo": x["titulo"], "base": x["base"]}
                                                      for x in D["proximas_aberturas"] if (x.get("base") or 0) > 1]}
        arquivos["farol_empresas.json"] = {"gerado_em": agora, "empresas": _gestao.empresas(raiz)}
        arquivos["farol_resultados.json"] = _gestao.resultados(raiz)
        for _id, _cr in _gestao.criterios(sis.bib, list(farol["casos"]), raiz).items():
            farol["casos"][_id]["criterios_lidos"] = _cr
        arquivos["farol_preparo.json"] = {"gerado_em": agora, **_gestao.preparo(farol["casos"], raiz)}      # R78: os modelos do órgão e o texto por edital
    except Exception as e:  # noqa: BLE001 — a gestão não derruba o painel; o motivo aparece na página do Farol
        arquivos.setdefault("farol_gestao.json", {"gerado_em": agora})["erro"] = f"{type(e).__name__}: {str(e)[:200]}"
        print(f"::warning::Farol, gestão: {type(e).__name__}: {str(e)[:200]}")
    sm = _molde("status_motores.json")
    cont = Counter(s["luz"] for s in status)
    sm.update(
        {
            "gerado_em": agora,
            "regra": "os 47 motores do estudo, com o que o sistema registra: verde leu hoje sem sinal de perda; amarelo leu, mas com "
                     "sinal (fonte pendente no computador local ou abandonada, sem novidade há 7 dias); vermelho falhou ou nunca "
                     "entregou; cinza não leu hoje ou a construir",
            "contagem": {
                "verde": cont.get("verde", 0),
                "amarelo": cont.get("amarelo", 0),
                "vermelho": cont.get("vermelho", 0),
                "cinza": cont.get("cinza", 0),
                "legenda": {
                    "verde": "leu hoje, sem sinal de perda",
                    "amarelo": "leu hoje, mas com sinal: fonte pendente ou abandonada, ou sem oportunidade nova há 7 dias",
                    "vermelho": "a última execução falhou (ou todas as fontes com erro)",
                    "cinza": "não leu hoje, ou a construir",
                },
            },
            "motores": status,
        }
    )
    arquivos["status_motores.json"] = sm
    arquivos["livros_leis.json"] = {"gerado_em": agora, "total": len(_L), "livros": _L}   # 06/11/2026: era o molde vazio
    # 05/11/2026 (titular): a pontuação de cada motor — os acertos parametrizados com os erros, e as indicações de melhoria
    try:
        from ..cerebro.pontuacao_motores import calcular as _pontuar
        from ..cerebro.pontuacao_motores import parametros as _prm_pont
        _prm = _prm_pont()
        arquivos["pontuacao_motores.json"] = {"gerado_em": agora, "pesos": _prm["pesos"], "faixas": _prm["faixas"],
                                              "motores": _pontuar(sis.bib, sis.cer)}
    except Exception as e:  # noqa: BLE001 — a pontuação não derruba o painel; o motivo aparece no arquivo
        arquivos["pontuacao_motores.json"] = {"gerado_em": agora, "erro": f"{type(e).__name__}: {str(e)[:200]}", "motores": {}}
    dm = _molde("descricao_motores.json")
    dm.update({"em": agora, "regra": "a descrição de cada motor, das configurações do sistema novo", "motores": descricao})
    arquivos["descricao_motores.json"] = dm
    am = _molde("achados_motores.json")
    am.update({"em": agora, "regra": "os achados registrados na Biblioteca, por motor", "motores": _achados_por_motor(sis)})
    arquivos["achados_motores.json"] = am
    # R53 (titular, 10/11/2026): a Sala de controle e o mapa dos arquivos publicados são os MEDIDOS PELA PRODUÇÃO (o próprio
    # sistema em funcionamento, a cada 15 minutos no máximo, em painel_vivo/), como estão — o site não mede nada na cópia
    # dos bancos que ele remonta. Sem a medição da produção, a Sala diz isso (cinza), sem trocar por outra fonte.
    from .vivo import publicar as sala_da_producao
    sc, mapa_vivo = sala_da_producao(raiz)
    # os pilotos ligados aos dados (titular, 25/10/2026: sem leitura na página inicial e na sala)
    from .pilotos import montar as pilotos_montar
    arq_pilotos, status_pilotos = pilotos_montar(sis.bib, sis.cer, _molde)
    arquivos.update(arq_pilotos)
    # o ranking de empresas (titular, 25/10/2026: a aba estava zerada; montado das empresas e incentivos da Biblioteca)
    from .ranking import montar as ranking_montar
    arquivos["ranking_apoiadores.json"] = ranking_montar(sis.bib, _molde)
    # R83 (titular, 24/12/2026): as OSCs de Goiás e os financiadores de projetos, do levantamento em verificacao/oscs/
    from .oscs import montar as oscs_montar
    arquivos.update(oscs_montar(raiz))
    for st in status_pilotos.values():                            # a hora no mesmo campo dos motores (os quadros leem ultima_leitura)
        st["ultima_leitura"] = st.get("ultima")
    # os arquivos herdados do painel que nunca eram preenchidos (25/10/2026): os dos motores e dos pilotos
    # a apresentação do Comandante à titular (25/10/2026). 06/11/2026 (parecer de teste do site): só os relatórios do ciclo
    # (AAAA-MM-DD-HHMM.json) e o mais recente pelo «em» do conteúdo — antes, o último em ordem alfabética, e o relatório
    # do lote do Chrome (na mesma pasta) era publicado no lugar: a janela «Para a sua decisão» mostrava «undefined»
    _OBRIG = ("em", "redigido_por", "redacao", "abertas", "ouro_abertas", "novidades", "falta")
    _rels = []
    for _f in (raiz / "verificacao" / "relatorios").glob("20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]-[0-9][0-9][0-9][0-9].json"):
        try:
            _d = json.loads(_f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(_d, dict) and all(k in _d for k in _OBRIG):
            _rels.append((str(_d["em"]), _d))
    if _rels:
        arquivos["relatorio_titular.json"] = max(_rels, key=lambda t: t[0])[1]
    from .legado import montar as legado_montar
    # as outras abas (não a Sala) seguem com a lista dos motores desta publicação, com os pilotos ligados
    motores_abas = [dict(m) for m in (_sala.get("motores") or [])]
    for m in motores_abas:
        if m.get("id") in status_pilotos:
            m.update(status_pilotos[m["id"]])
    arquivos.update(legado_montar(sis.bib, sis.cer, motores_abas, status_pilotos, _molde))
    arquivos["sala_controle.json"] = sc
    # o Cartório ligado aos dados (titular, 25/10/2026: a página estava estática): os mostradores, a lista e a ficha de cada livro
    from .cartorio import montar as cartorio_montar
    rede = None
    try:
        from ..cerebro.rede import rede_atual
        rede = rede_atual(raiz / "dados")
    except Exception:  # noqa: BLE001 — sem a rede, o parecer sai sem a nota
        rede = None
    ca, fichas_cartorio = cartorio_montar(sis.bib, sis.cer, rede, agora)
    # 02/11/2026 (titular): cada livro com a história completa, sem separação (ele e os livros unidos a ele, todas as tabelas)
    from ..cartorio.historia import historia_completa
    for _lid, _ficha in fichas_cartorio.items():
        try:
            _ficha["historia"] = historia_completa(sis.bib, _lid)
        except sqlite3.Error:
            pass
    arquivos["cartorio.json"] = ca
    # 24/12/2026 (titular: «Ligar em observação»): onde o código e a IA local discordam nos editais que aguardam o Claude; só mostra
    try:
        from .cartorio import leitura_dupla
        _rep = _replicadores()
        arquivos["leitura_dupla.json"] = leitura_dupla(sis.bib, raiz / "estudos" / "leitura_dupla", fora_da_associacao, agora,
                                                       lambda u: _de_replicador(u, _rep))
    except Exception as e:  # noqa: BLE001 — a observação não derruba o painel; o motivo aparece no quadro
        arquivos["leitura_dupla.json"] = {"gerado_em": agora, "erro": f"{type(e).__name__}: {str(e)[:200]}", "itens": []}
    arquivos["fluxo_oportunidades.json"] = _fluxo(sis, agora)
    _marcar_fora(arquivos["fluxo_oportunidades.json"], fora_da_associacao)
    arquivos["arquivados.json"], _resumo = arquivadas([
        {"id": r["id"], "titulo": r["titulo"], "orgao": r["orgao"] or "", "uf": r["uf"] or "", "inicio": r["inscricao_inicio"], "fim": r["inscricao_fim"],
         "area": r["area_d"] or r["tema"] or "", "url": r["link_oficial"] or r["link_divulgacao"] or "", "selo": r["estrela"] or "",
         "estado_export": "encerrado", "etapa": r["fase"] or ""} for r in sis.livros_arquivados()], agora)
    arquivos["fluxo_oportunidades.json"].update(_resumo)
    arquivos["legislativo.json"] = _legislativo(sis, agora)
    # 01/11/2026: os números das quatro abas das Oportunidades abertas (a página não baixa o ranking inteiro para contar)
    _f, _r = arquivos["fluxo_oportunidades.json"], arquivos.get("ranking_apoiadores.json") or {}
    arquivos["abas.json"] = {"em_andamento": sum(len(v) for v in (_f.get("itens_por_uf") or {}).values()), "encerrado": _f["arquivados_total"],
                             "ranking_empresas": sum((v or {}).get("total", 0) for v in (_r.get("listas") or {}).values()),
                             "legislativo": arquivos["legislativo.json"].get("total", 0),
                             "oscs": arquivos["oscs_goias.json"]["total"], "financiadores": arquivos["financiadores.json"]["total"]}
    arquivos["mapa_arquivos.json"] = mapa_vivo                        # R53: o mapa medido pela produção, como está
    arquivos.update(_tabelas(sis, status, descricao, agora))
    # R159 (titular, 02/01/2027): os motores na Bússola (a lista com os dias e o rio; os detalhes, num arquivo por motor)
    from . import bussola_motores as _bus
    detalhes_motores = _motores_na_bussola(sis, arquivos, status, raiz, set(fichas_cartorio), agora)
    for p in MOLDE.glob("*.json"):  # os demais arquivos: a estrutura, vazia (sem dado do Eldorado0)
        if p.name not in arquivos and p.name not in ("dashboard-dados.json", "itens.json"):
            arquivos[p.name] = _molde(p.name)
    if saida.exists():
        shutil.rmtree(saida)
    shutil.copytree(PAGINA, saida)
    (saida / "dados").mkdir(exist_ok=True)
    (saida / "dados" / "cartorio").mkdir(exist_ok=True)
    for lid, ficha in fichas_cartorio.items():                          # a ficha de cada livro (aberta ao clicar)
        (saida / "dados" / "cartorio" / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', lid)}.json").write_text(_json(ficha), encoding="utf-8")
    _bus.gravar(saida, detalhes_motores)                                # R159: os detalhes de cada motor (lidos ao abrir)
    try:                                                                # R121: o texto de cada lei da Biblioteca do Farol, aberto ao clicar
        from ..farol import acervo as _acervo
        _acervo.publicar(raiz, saida / "dados" / "leis")
    except Exception as e:  # noqa: BLE001 — sem o texto, a Biblioteca segue com a lista e o endereço oficial
        erros_farol["leis"] = f"o texto das leis não saiu: {type(e).__name__}: {str(e)[:120]}"
        print(f"::warning::Farol, acervo de leis: {type(e).__name__}: {str(e)[:200]}")
    for nome, v in arquivos.items():
        if isinstance(v, dict) and nome in ("motores.json", "status_motores.json"):
            for lista in (x for x in v.values() if isinstance(x, list)):
                for m in lista:
                    if isinstance(m, dict) and m.get("id") in status_pilotos:
                        m.update({k: status_pilotos[m["id"]][k] for k in ("luz", "ultima", "resultado") if k in m or k == "luz"})
        (saida / "dados" / nome).write_text(_json(v), encoding="utf-8")
    _versionar(saida)
    # R140 (titular, 01/01/2027): a entrega no Farol, conferida no site pronto; a produção lê e mostra na Sala de controle
    try:
        from ..farol.entrega import conferir as _conferir
        _conferir(saida, fora_da_associacao, {(r[0], r[1]) for r in sis.bib.execute(
            "SELECT livro_id, item FROM certidao WHERE situacao = 'dispensado' AND item IN ('Órgão / financiador', 'Objeto')")}, erros_farol, D["livros_de"])
    except Exception as e:  # noqa: BLE001 — a conferência não derruba o painel; sem ela, a Sala diz «sem leitura»
        print(f"::warning::Farol, conferência da entrega: {type(e).__name__}: {str(e)[:200]}")
    texto = _json(D)
    (saida / "dashboard-dados.json").write_text(texto, encoding="utf-8")
    (saida / "dashboard-dados.js").write_text(f"window.DADOS={texto};", encoding="utf-8")
    return {
        "motores": len(status),
        "verde": cont.get("verde", 0),
        "vermelho": cont.get("vermelho", 0),
        "cinza": cont.get("cinza", 0),
        "oportunidades_abertas": len(editais),
        "eventos": len(eventos),
        "livros": total,
        "arquivos": len(arquivos),
        "enquadramento": resumo_enq,
        "farol_casos": len(farol["casos"]),
    }
