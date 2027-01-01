"""A ENTREGA NO FAROL, conferida no próprio site que acabou de ser gerado (R140, titular, 01/01/2027: «Os mostradores estão com indicadores apenas
do eldorado até a entrega no Farol. Faça do sistema completo. Ao chegar no farol o processo está concluído, mas deve ter a entrega adequada. Não é
para criar coisas por criar nem monitorar agendas ou processos, quero apenas conferencias de erros e falhas do sistema do farol e banco de dados»).

`conferir` roda no fim do Painel (dados.py, gerar) e grava dados/farol_entrega.json: cada ferramenta do Farol com os arquivos que ela lê (existem,
abrem e têm conteúdo), os livros entregues e os que chegaram com dado faltando. `ler_publicada` é como a produção (painel/vivo.py) lê essa conferência
no site, e com ela a Sala de controle sabe o que chegou de verdade. Só dado público de edital; nada de associação (R68).
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ARQUIVO = "farol_entrega.json"
SITE = "https://amcjardimamerica-arch.github.io/"
EMENDAS = "onisciente/emendas.json"          # a lista de emendas mora no site vizinho (farol-gestao.js, pegaEmendas)
VALE_MIN = 60                                # sem resposta do site, a última conferência lida vale por este tempo; depois, «sem leitura» (R45)

# cada ferramenta do Farol: o nome que a titular vê e, por arquivo que ela lê, as partes que não podem estar vazias
FERRAMENTAS: tuple[tuple[str, str, dict[str, tuple[str, ...]]], ...] = (
    ("editais", "Projetos e editais", {"farol.json": ("casos", "parametros", "normas", "enquadramento")}),
    ("resultados", "Resultados dos editais", {"farol_resultados.json": ("resultados",)}),
    ("modelos", "Modelos e planos prontos", {"farol_preparo.json": ("casos",), "farol_gestao.json": ("planos", "prontos")}),
    ("continuos", "Inscrições o ano todo", {"farol_gestao.json": ("inscricoes", "continuos")}),
    ("agenda", "Agenda", {"farol_gestao.json": ("feriados", "fases")}),
    ("associacao", "Cadastro da associação", {"farol_gestao.json": ("questionario", "areas")}),
    ("calculadora", "Calculadora tributária", {"farol_gestao.json": ("tributos", "incentivos")}),
    ("roteiro-mp", "Roteiro do Ministério Público", {"farol_gestao.json": ("roteiro_mp",)}),
    ("leis", "Biblioteca de leis", {"farol_gestao.json": ("leis", "acervo")}),
    ("ranking", "Ranking de empresas", {"ranking_apoiadores.json": ("empresas",), "farol_empresas.json": ("empresas",)}),
    ("entidades", "Entidades de Goiás", {"oscs_goias.json": ("linhas",), "oscs_fichas.json": (), "oscs_cadastro.json": ("itens",),
                                         "financiadores.json": ("itens",), "oscs_precos.json": ("itens",)}),
    ("emendas", "Emendas parlamentares", {"oscs_entidade_emendas.json": ("itens",), "oscs_emendas.json": ("anos",), "oscs_parlamentares.json": ("linhas",)}),
    ("parcerias", "Parcerias e processos", {"oscs_termos.json": (), "oscs_processos.json": ("linhas",), "oscs_caminhos.json": ("modalidades",)}),
)
# o que o edital entregue precisa trazer: (o campo na lista, o nome para a titular, o item do Cartório que pode dispensá-lo)
CAMPOS = (("titulo", "título", ""), ("orgao", "órgão", "Órgão / financiador"), ("url", "endereço do edital", ""), ("objeto", "objeto", "Objeto"))
_CITADO = re.compile(r'(?:src|href)="([\w./-]+\.(?:js|css|png|webp|woff2))(?:\?[^"]*)?"')
_LISTA = re.compile(r'"([\w./-]+\.(?:js|css))(?:\?[^"]*)?"')


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _abre(caminho: Path) -> tuple[Any, str]:
    try:
        return json.loads(caminho.read_text(encoding="utf-8")), ""
    except FileNotFoundError:
        return None, f"falta o arquivo {caminho.name}"
    except (OSError, ValueError):
        return None, f"o arquivo {caminho.name} não abre"


def conferir(saida: Path, fora: dict[str, str] | None = None, dispensados: set[tuple[str, str]] | None = None, erros: dict[str, str] | None = None,
             livros_de: str | None = None) -> dict[str, Any]:
    """Confere o site em `saida` e grava a conferência nele. `fora`: os livros que não servem à associação (chegaram, e o Farol diz por quê);
    `dispensados`: (livro, item) que o Cartório dispensou com justificativa; `erros`: {ferramenta: o que falhou ao montar}."""
    dados, lidos, erros = saida / "dados", {}, erros or {}

    def arquivo(nome: str) -> tuple[Any, str]:
        if nome not in lidos:
            lidos[nome] = _abre(dados / nome)
        return lidos[nome]

    ferramentas = []
    for id_, nome, arquivos in FERRAMENTAS:
        ruim = [erros[id_]] if erros.get(id_) else []
        for arq, partes in arquivos.items():
            v, mot = arquivo(arq)
            if mot:
                ruim.append(mot)
            elif isinstance(v, dict) and v.get("erro"):
                ruim.append(f"{arq}: {str(v['erro'])[:120]}")
            elif not v:
                ruim.append(f"{arq} está vazio")
            else:
                ruim += [f"{arq} sem «{p}»" for p in partes if not (isinstance(v, dict) and v.get(p))]
        if id_ == "leis" and not ruim:
            sem = [x["id"] for x in (lidos["farol_gestao.json"][0].get("acervo") or {}).get("itens") or []
                   if x.get("tem_texto") and not (dados / "leis" / f"{x['id']}.json").exists()]
            if sem:
                ruim.append(f"{len(sem)} lei(s) sem o texto: {', '.join(sem[:3])}")
        ferramentas.append({"id": id_, "nome": nome, "estado": "vermelho" if ruim else "verde",
                            "motivo": "; ".join(dict.fromkeys(ruim))[:300] or "abre com os dados dela"})
    # as telas: cada peça que a página do Farol pede existe no site
    pagina = saida / "farol.html"
    texto = pagina.read_text(encoding="utf-8") if pagina.exists() else ""
    sem = sorted(x for x in {*_CITADO.findall(texto), *_LISTA.findall(texto)} if not (saida / x).exists())
    ferramentas.append({"id": "telas", "nome": "Telas do Farol", "estado": "vermelho" if sem or not texto else "verde",
                        "motivo": "farol.html não existe" if not texto else f"faltam peças da página: {', '.join(sem[:5])}" if sem
                        else "todas as peças da página existem"})
    # os livros entregues: o da lista, os iguais que ele reúne e os que não servem à associação, com o motivo
    farol = arquivo("farol.json")[0] or {}
    lista = [x for a in (farol.get("enquadramento") or [])[:1] for x in a.get("editais") or []]
    casos, disp = farol.get("casos") or {}, dispensados or set()
    incompletos = []
    prontos = [x for x in lista if x.get("etapa") == "farol"]           # o que ainda está na esteira é andamento, não entrega
    for x in prontos:
        falta = [n for c, n, item in CAMPOS if not str(x.get(c) or "").strip() and (x["id"], item) not in disp]
        if x["id"] not in casos:
            falta.append("ficha do projeto")
        if falta:
            incompletos.append({"id": x["id"], "titulo": str(x.get("titulo") or x["id"])[:160], "falta": falta})
    r = {"gerado_em": _agora(), "livros_de": livros_de, "ferramentas": ferramentas, "incompletos": incompletos,
         "entregues": len({x["id"] for x in prontos} | {y["id"] for x in prontos for y in x.get("iguais") or []}),
         "ids": sorted({x["id"] for x in lista} | {y["id"] for x in lista for y in x.get("iguais") or []} | set(fora or {}))}
    (dados / ARQUIVO).write_text(json.dumps(r, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return r


_ULTIMA: dict[str, Any] = {}
_SEM_EMENDAS = [0]                           # leituras seguidas em que a lista de emendas não respondeu


def _valida(d: Any) -> dict[str, Any]:
    """A conferência no formato que a Sala usa. Fora dele (site e produção em versões diferentes), é «sem leitura», e não um erro que derruba a Sala."""
    texto = lambda x, *c: isinstance(x, dict) and all(isinstance(x.get(k), str) for k in c)  # noqa: E731
    ok = (texto(d, "gerado_em") and isinstance(d.get("ids"), list) and isinstance(d.get("ferramentas"), list) and d["ferramentas"]
          and all(texto(x, "id", "nome", "estado", "motivo") for x in d["ferramentas"]) and isinstance(d.get("incompletos"), list)
          and all(texto(x, "id", "titulo") and isinstance(x.get("falta"), list) for x in d["incompletos"]))
    if not ok:
        raise ValueError("a conferência publicada não tem o formato esperado")
    datetime.fromisoformat(d["gerado_em"].replace("Z", "+00:00"))
    return d


def ler_publicada(site: str = SITE, abrir=None, agora: float | None = None) -> dict[str, Any]:
    """A conferência que está no ar, lida pela produção, e se a lista de emendas (o site vizinho) responde. Sem resposta: a última lida, por até
    VALE_MIN; depois, {"motivo": …}, e a Sala diz «sem leitura» em vez de inventar um número."""
    import urllib.request

    def _abrir(url: str, metodo: str = "GET") -> bytes:
        with urllib.request.urlopen(urllib.request.Request(url, method=metodo, headers={"User-Agent": "conferencia/1.0"}), timeout=15) as r:
            return r.read() if metodo == "GET" else b""

    abrir, t = abrir or _abrir, time.monotonic() if agora is None else agora
    try:
        d = _valida(json.loads(abrir(f"{site}Eldorado/dados/{ARQUIVO}?t={int(time.time())}")))
    except Exception as e:  # noqa: BLE001 — a rede falhou ou o site não tem a conferência: a Sala diz isso
        if _ULTIMA and t - _ULTIMA["t"] <= VALE_MIN * 60:
            return _ULTIMA["d"]
        return {"motivo": f"a conferência do Farol não respondeu: {type(e).__name__}: {str(e)[:120]}"}
    d["lido_em"] = _agora()
    _ULTIMA.update(t=t, d=d)
    try:
        abrir(site + EMENDAS, "HEAD")
        _SEM_EMENDAS[0] = 0
    except Exception as e:  # noqa: BLE001 — uma queda da rede não é defeito: acende na terceira leitura seguida, ou já quando o arquivo não existe
        _SEM_EMENDAS[0] += 3 if getattr(e, "code", None) in (404, 410) else 1
        if _SEM_EMENDAS[0] >= 3:
            return {**d, "ferramentas": [{**f, "estado": "vermelho", "motivo": f"a lista de emendas não responde ({type(e).__name__})"}
                                         if f["id"] == "emendas" else f for f in d["ferramentas"]]}
    return d
