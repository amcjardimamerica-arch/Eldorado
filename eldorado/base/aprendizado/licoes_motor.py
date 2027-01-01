"""A lista de trabalho de cada motor, tirada das lições que o Claude deixa a cada livro lido (titular, 01/01/2027, R134).

A lição fica só 30 dias no Cérebro e depois some. Uma vez por dia, as que chegaram entram na conta do motor a que se referem: quantas são,
que ruído apontam, o que fazer em cada assunto e um exemplo. A conta passa de um dia para o outro, então nada se perde quando a lição vence.
Fica no Cérebro (medição «trabalho:<motor>») e em relatorios/aprendizado/LICOES-POR-MOTOR.md. O motor é o que a própria lição aponta; sem
ele, o que trouxe o livro. Sem dado pessoal: o repositório é público, então e-mail, telefone, CPF e nome depois de cargo saem do texto.
"""
from __future__ import annotations

import json
import re
import sqlite3
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..nucleo.eventos import Diario

MARCA, MARCA_DIA = "trabalho:", "trabalho-dos-motores:dia"
SEM_ORIGEM = ("interceptador", "analise-externa")
CONFIG = Path("eldorado/motores/canal/config")
EXEMPLOS = 3
TEMAS = [   # (o tema, o que fazer, o sinal na lição) — uma lição pode ter mais de um tema
    ("data e edição passada", "herdar o ano da publicação quando o prazo vem sem ano; não abrir livro de notícia antiga",
     r"\bano\b|\bdatas?\b|edi[çc][ãa]o (?:anterior|passada|antiga)|\bprazos?\b|encerrad"),
    ("território", "ler quem publica e onde se pode participar antes de criar o livro",
     r"territ[óo]ri|munic[íi]pi|\bUF\b|outro estado|estadual|fora de goi[áa]s|\.pt\b|portugal"),
    ("público que não é associação", "marcar pessoa física, pesquisador ou empresa pela palavra do texto (arquivar, sem barrar na porta)",
     r"pessoas? f[íi]sicas?|bolsa|estudant|pesquisador|atletas|microempres|\bMEI\b|\bempresas\b.{0,30}(?:p[úu]blico|apenas|s[óo])|fora do perfil"),
    ("link oficial", "seguir a notícia ou o agregador até o site de quem financia",
     r"link oficial|\boficial\b|agregador|republica|divulgador|dom[íi]nio d[oe] (?:financiador|[óo]rg[ãa]o)"),
    ("veto na porta", "transformar em regra de portão, com teste contra os livros bons",
     r"\bvet(?:ar|o)\b|\bbarrar\b|\brecusar\b|\bdescartar\b|port[ãa]o|lista de exclus"),
    ("ato certo da edição", "recortar um ato por vez no diário; não juntar dados do ato vizinho",
     r"ato vizinho|outro ato|recort|cabe[çc]alho|di[áa]rio oficial|\bDOU\b|certid[ãa]o"),
    ("órgão, valor e campos", "tirar órgão e valor da frase que os declara, não do primeiro nome ou número",
     r"[óo]rg[ãa]o|\bvalor\b|R\$|campo"),
    ("leitura da página ou do PDF", "abrir com o leitor certo (PDF, OCR, página montada por script, site que recusa robô)",
     r"\bPDF\b|\bOCR\b|script|javascript|leitor|recusa|403|navegador|digitalizad|bin[áa]ri"),
    ("página de lista", "abrir a lista e criar um livro por edital, com o endereço do item",
     r"listagem|p[áa]gina de lista|p[áa]gina inicial|homepage|home\b|vitrine|menu"),
    ("busca que funcionou", "guardar a consulta como modelo do motor", r"busca que funcionou|\"[^\"]+\" .*site:|site:[\w.]+"),
]
TEMAS_RX = [(n, f, re.compile(rx, re.I)) for n, f, rx in TEMAS]
RUIDO_NOME = {"P1": "fonte morta", "P2": "bloqueio de robô", "P4": "página mudou", "P5": "leitor sem texto", "P6": "sem material",
              "P7": "o portão barrou edital real", "R1": "resultado ou execução", "R2": "credenciamento, licitação ou compra",
              "R3": "fora do território", "R4": "edição de ano anterior", "R5": "página de lista ou institucional", "R6": "dado do ato vizinho",
              "R7": "órgão trocado pelo divulgador", "R8": "link oficial genérico", "R9": "notícia, relatório ou institucional",
              "R10": "vaga ou concurso"}
PESSOAL = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[e-mail]"),
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[CPF]"),
    (re.compile(r"(?:\+55\s*)?\(\d{2}\)\s*\d{4,5}[- ]?\d{4}\b|\b(?:whats?app|tel(?:efone)?|celular)\W{1,3}\d[\d ()-]{7,}\d", re.I), "[telefone]"),
    (re.compile(r"(?i:\b(prefeit[oa]|vereador[a]?|deputad[oa]|senador[a]?|secret[áa]ri[oa]|presidente|president[ae]|diretor[a]?|coordenador[a]?|"
                r"ju[íi]z[a]?|promotor[a]?|dra?\.|sra?\.))\s+(?:[A-ZÀ-Ú][a-zà-ú]+\s+(?:d[aeo]s?\s+)?){1,3}[A-ZÀ-Ú][a-zà-ú]+"), r"\1 [nome]"),
]


def limpo(texto: str) -> str:
    for rx, troca in PESSOAL:
        texto = rx.sub(troca, texto)
    return " ".join(texto.split())


def separar(o_que: str) -> tuple[str, dict[str, str]]:
    """O texto da lição e o bloco «Motor: {…}» que os lotes de dezembro trazem no fim."""
    m = re.search(r"\|\s*(?:aprimoramento do motor|motor)\s*:\s*(\{.*)", o_que, re.I | re.S)
    if not m:
        return o_que.strip(), {}
    texto, bruto = o_que[:m.start()].strip(), m.group(1).strip()
    try:
        d = json.loads(bruto)
    except ValueError:                      # a gravação corta em 2.000 caracteres: aproveita os campos inteiros
        d = dict(re.findall(r'"(\w+)":\s*"((?:[^"\\]|\\.)*)"', bruto))
    return texto, {k: str(v) for k, v in d.items() if v} if isinstance(d, dict) else {}


def _motores(config: Path = CONFIG) -> tuple[set[str], dict[str, str]]:
    """Os motores que existem e os nomes que já tiveram."""
    ids, apelidos = {"espiao", "interceptador"}, {}
    for p in sorted(config.glob("*.toml")):
        try:
            m = tomllib.loads(p.read_text(encoding="utf-8")).get("motor", {})
        except (OSError, tomllib.TOMLDecodeError):
            continue
        ids.add(m.get("id", p.stem))
        apelidos |= {a: m.get("id", p.stem) for a in m.get("nomes_anteriores", [])}
    return ids, apelidos


def _origens(bib: sqlite3.Connection) -> dict[str, str]:
    """livro → o primeiro motor que o trouxe (fora os que só completam o livro de outro)."""
    out: dict[str, str] = {}
    for livro, motor in bib.execute("SELECT livro_id, motor FROM achado WHERE livro_id IS NOT NULL ORDER BY encontrado_em"):
        if livro not in out or (out[livro] in SEM_ORIGEM and motor not in SEM_ORIGEM):
            out[livro] = motor
    return out


def motor_da_licao(d: dict[str, str], livro: str | None, origem: dict[str, str], ids: set[str], apelidos: dict[str, str]) -> str:
    dito = re.split(r"[\s,;/+(]", str(d.get("motor", "")).strip().lower())[0]
    dito = apelidos.get(dito, dito)
    achou = origem.get(livro or "", "")
    return dito if dito in ids and dito not in SEM_ORIGEM else apelidos.get(achou, achou) or "sem motor conhecido"


def somar(conta: dict[str, Any], texto: str, d: dict[str, str], livro: str | None) -> None:
    """Uma lição entra na conta do motor (os exemplos são os mais recentes, um por livro)."""
    fazer = d.get("parametro_novo", "")
    junto = f"{texto} {d.get('ponto_a_mudar', '')} {fazer}"
    conta["licoes"] = conta.get("licoes", 0) + 1
    ruido = conta.setdefault("ruido", {})
    for r in sorted(set(re.findall(r"\b[PR]\d{1,2}\b", d.get("perdeu_ou_ruido", "")))):
        ruido[r] = ruido.get(r, 0) + 1
    temas = conta.setdefault("temas", {})
    for nome in [n for n, _f, rx in TEMAS_RX if rx.search(junto)] or ["outros"]:
        t = temas.setdefault(nome, {"licoes": 0, "exemplos": []})
        t["licoes"] += 1
        ex = {"livro": livro, "fazer": limpo(fazer or texto)[:220]}
        t["exemplos"] = [ex, *(x for x in t["exemplos"] if x["livro"] != livro)][:EXEMPLOS]


def trabalho(cer: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    """motor → a conta mais recente dele (o que o motor tem a corrigir)."""
    saida: dict[str, dict[str, Any]] = {}
    for marcador, motivo in cer.execute("SELECT marcador, motivo FROM medicao WHERE marcador LIKE ? ORDER BY em", (MARCA + "%",)):
        try:
            saida[marcador.removeprefix(MARCA)] = json.loads(motivo or "{}")
        except ValueError:
            continue
    return saida


def atualizar(bib: sqlite3.Connection, cer: sqlite3.Connection, diario: Diario, pasta: Path | None = None,
              quando: datetime | None = None, config: Path = CONFIG, frios: dict[str, dict[str, int]] | None = None) -> dict[str, int] | None:
    """Uma vez por dia: soma as lições que chegaram desde a última conta e refaz a lista. None = já foi feita hoje."""
    q = quando or datetime.now(timezone.utc)
    r = cer.execute("SELECT em, motivo FROM medicao WHERE marcador = ? ORDER BY em DESC LIMIT 1", (MARCA_DIA,)).fetchone()
    ate = ""
    if r:
        ult = datetime.fromisoformat(r[0])
        if q - (ult if ult.tzinfo else ult.replace(tzinfo=timezone.utc)) < timedelta(hours=24):
            return None
        ate = json.loads(r[1] or "{}").get("ate", "")
    ids, apelidos = _motores(config)
    origem, contas, novas = _origens(bib), trabalho(cer), 0
    for o_que, evidencia, criado in cer.execute("SELECT o_que, evidencia, criado_em FROM aprendizado_temporario WHERE modulo = 'analise externa' "
                                                "AND criado_em > ? ORDER BY criado_em, id", (ate,)).fetchall():
        m = re.search(r"para (\S+)", evidencia or "")
        livro = m.group(1) if m else None
        texto, d = separar(o_que)
        somar(contas.setdefault(motor_da_licao(d, livro, origem, ids, apelidos), {}), texto, d, livro)
        ate, novas = max(ate, criado), novas + 1
    # a conta inteira é regravada todo dia: a medição de 30 dias atrás sai do Cérebro, e a de hoje já traz tudo
    for motor, conta in sorted(contas.items()):
        diario.emitir("medicao.registrada", "aprendizado", {"marcador": MARCA + motor, "nivel": "motor", "em": q.isoformat(),
                                                            "valor": conta.get("licoes", 0), "motivo": json.dumps(conta, ensure_ascii=False)})
    diario.emitir("medicao.registrada", "aprendizado", {"marcador": MARCA_DIA, "nivel": "componente", "em": q.isoformat(), "valor": novas,
                                                        "motivo": json.dumps({"ate": ate})})
    if pasta is not None and contas:
        from ..cerebro.aprendizado import enderecos_frios
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "LICOES-POR-MOTOR.md").write_text(em_texto(contas, frios or enderecos_frios(cer), q), encoding="utf-8")
    return {"novas": novas, "motores": len(contas)}


def em_texto(contas: dict[str, dict[str, Any]], frios: dict[str, dict[str, int]], q: datetime) -> str:
    fazer = {n: f for n, f, _rx in TEMAS}
    celula = lambda s: str(s).replace("|", "\\|")  # noqa: E731
    ordem = sorted(contas.items(), key=lambda kv: (-kv[1].get("licoes", 0), kv[0]))
    li = [f"# Lista de trabalho de cada motor ({q.date().isoformat()})", "",
          "Refeita todo dia com as lições que o Claude deixa a cada livro lido. «Endereços frios» são os pedaços de site de que o Claude leu oito "
          "livros ou mais e não aproveitou nenhum: o livro que vem deles vai para o fim da fila, e continua nela.", "",
          "| Motor | Lições | Ruídos mais comuns | Endereços frios |", "|---|---:|---|---|"]
    for m, c in ordem:
        ru = ", ".join(f"{RUIDO_NOME.get(k, k)} ({v})" for k, v in sorted(c.get("ruido", {}).items(), key=lambda kv: -kv[1])[:3])
        li.append(f"| {m} | {c.get('licoes', 0)} | {ru} | {celula(', '.join(sorted(frios.get(m) or {}))[:300])} |")
    for m, c in ordem:
        li += ["", f"## {m}", "", "| Assunto | Lições | O que fazer | Exemplo mais recente |", "|---|---:|---|---|"]
        for nome, t in sorted(c.get("temas", {}).items(), key=lambda kv: -kv[1]["licoes"])[:6]:
            ex = (t.get("exemplos") or [{}])[0]
            li.append(f"| {nome} | {t['licoes']} | {fazer.get(nome, 'ler caso a caso')} | {celula(ex.get('fazer', ''))} ({ex.get('livro')}) |")
    return "\n".join(li) + "\n"
