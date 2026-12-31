"""O Comandante apresenta à titular (a etapa C10; a fase 6 do desenho, titular, 25/10/2026): o que foi encontrado,
organizado para a decisão humana — as oportunidades que fecham antes, as novidades do dia, o que falta e o estado do
sistema — e o que decidir primeiro e por quê: na hora, pela regra (o que fecha antes; o ouro primeiro) e, quando a IA do cargo
Comandante (com o contexto da memória do Cérebro) responde, com a redação dela. O relatório fica em verificacao/relatorios/
(o texto e os dados) e o painel mostra o mais recente no topo da página inicial."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

PASTA = Path("verificacao/relatorios")
A_CADA_H = 6
PESO = {"ouro": 3, "prata": 2, "bronze": 1}

# a contagem única dos livros no site inteiro (25/10/2026): só os vivos
VIVOS = "FROM passaporte p JOIN livro l ON l.id = p.livro_id WHERE l.situacao NOT IN ('excluido', 'unido')"


def _selo(estrela: str | None, selo: str | None) -> str:
    return max((estrela or "sem", selo or "sem"), key=lambda s: PESO.get(s, 0))


def reunir(dados: Path, agora: datetime) -> dict[str, Any]:
    from ..cartorio.regua import clausula_aberta, estado, orgaos_lidos
    bib = sqlite3.connect(f"file:{dados / 'biblioteca.db'}?mode=ro", uri=True)
    cer = sqlite3.connect(f"file:{dados / 'cerebro.db'}?mode=ro", uri=True)
    hoje, h24 = agora.date(), (agora - timedelta(hours=24)).isoformat()
    try:
        abertas = bib.execute(
            "SELECT l.id, l.titulo, l.orgao, l.uf, d.abrangencia, l.link_oficial, l.estrela, l.selo_livro, d.inscricao_fim, p.fase FROM livro l "
            "JOIN livro_dados d ON d.livro_id = l.id JOIN passaporte p ON p.livro_id = l.id "
            # 16/11/2026 (C-18, R46): as abertas pela régua única (fora do arquivo) — o relatório dizia 294 e a régua 291
            # N-06 (25/11/2026): a MESMA condição da régua (clausula_aberta, sem o mecanismo — R60): 424 aqui, 396 na Sala
            f"WHERE {clausula_aberta(bib)} ORDER BY d.inscricao_fim"
        ).fetchall()
        fecham, orgaos = [], orgaos_lidos(bib)
        for lid, tit, org, uf, abr, link, est, selo, fim, fase in abertas:
            try:
                dias = (datetime.fromisoformat(str(fim)[:10]).date() - hoje).days
            except ValueError:
                continue
            if 0 <= dias <= 7:
                fecham.append(
                    {
                        "livro": lid,
                        "titulo": tit,
                        "orgao": orgaos.get(lid) or org,
                        "uf": estado(uf, abr),
                        "link": link,
                        "selo": _selo(est, selo),
                        "fecha_em": str(fim)[:10],
                        "dias": dias,
                        "fase": fase,
                    }
                )
        fecham.sort(key=lambda x: (x["dias"], -PESO.get(x["selo"], 0)))
        novidades = {
            "achados_aceitos": bib.execute(
                "SELECT COUNT(*) FROM achado WHERE decisao = 'aceito' AND encontrado_em >= ?", (hoje.isoformat(),)
            ).fetchone()[0],
            "livros_novos": bib.execute("SELECT COUNT(*) FROM livro WHERE criado_em >= ?", (h24,)).fetchone()[0],
            "dos_pilotos": bib.execute(
                "SELECT COUNT(*) FROM achado WHERE motor IN ('espiao', 'interceptador') AND encontrado_em >= ?", (hoje.isoformat(),)
            ).fetchone()[0],
        }
        descartes = _descartes_propostos(bib)
        falta = {
            "aguardam_o_chrome": bib.execute(
                "SELECT COUNT(*) " + VIVOS + " AND p.fase = 'analise externa'"
            ).fetchone()[0]
        }

        def um(sql: str, args: tuple = ()) -> Any:
            try:
                return cer.execute(sql, args).fetchone()[0]
            except sqlite3.Error:
                return None

        sistema = {
            "decisoes_do_comandante_24h": um("SELECT COUNT(*) FROM comandante_decisao WHERE em >= ?", (h24,)),
            "missoes_do_espiao_24h": um("SELECT COUNT(*) FROM espiao_missao WHERE em >= ?", (h24,)),
            "alarmes_graves_abertos": um("SELECT COUNT(*) FROM alarme WHERE fechado_em IS NULL AND gravidade IN ('alta', 'critica')"),
        }
    finally:
        bib.close()
        cer.close()
    return {
        "em": agora.isoformat(timespec="seconds"),
        "abertas": len(abertas),
        # 25/12/2026 (R10): pelo nome. Pela posição, a coluna que entrou no meio da consulta em 24/12 tirou o selo da conta do ouro
        "ouro_abertas": sum(_selo(est, selo) == "ouro" for *_, est, selo, _fim, _fase in abertas),
        "fecham_em_7_dias": fecham[:15],
        "fecham_em_7_dias_total": len(fecham),          # C-18: contados antes do corte (a lista mostra 15; eram 45)
        "descartes_propostos": descartes,
        "novidades": novidades,
        "falta": falta,
        "sistema": sistema,
    }



def _descartes_propostos(bib: sqlite3.Connection) -> list[dict[str, str]]:
    """31/12/2026 (R34): os livros do Farol que o Claude leu e propôs descartar, e que ele não deu por válidos depois: quem decide é a titular. O livro sai da
    lista quando ela o arquiva ou quando uma leitura nova o confirma."""
    from ..cartorio.analise_externa import PROPOE_O_DESCARTE
    try:
        return [{"livro": lid, "titulo": tit or lid, "por_que": porque} for lid, tit, porque, _ in bib.execute(
            "SELECT l.id, l.titulo, r.gerou, MAX(r.em) FROM relatorio_etapa r JOIN livro l ON l.id = r.livro_id JOIN passaporte p ON p.livro_id = l.id "
            "WHERE r.fase = 'farol' AND r.gerou LIKE ? AND p.fase = 'farol' AND l.situacao NOT IN ('excluido', 'unido') "
            "AND NOT EXISTS (SELECT 1 FROM veredito v WHERE v.livro_id = l.id AND v.em >= r.em) GROUP BY l.id ORDER BY MAX(r.em) DESC LIMIT 5",
            (f"{PROPOE_O_DESCARTE}%",))]
    except sqlite3.Error:
        return []


def _n7(r: dict) -> int:
    """C-18: os que fecham em 7 dias, contados antes do corte da lista."""
    return r.get("fecham_em_7_dias_total") or len(r["fecham_em_7_dias"])

def prioridades_pela_regra(r: dict[str, Any]) -> list[dict[str, str]]:
    p = [
        {
            "o_que": f"Decidir a inscrição em «{x['titulo'][:90]}» ({x['orgao'] or x['uf'] or ''})",
            "por_que": f"fecha em {x['dias']} dia(s) ({x['fecha_em']}); selo {x['selo']}",
        }
        for x in r["fecham_em_7_dias"][:5]
    ]
    p += [{"o_que": f"Ver se «{x['titulo'][:90]}» fica no Farol", "por_que": x["por_que"][:300]} for x in r.get("descartes_propostos") or []]
    if r["falta"]["aguardam_o_chrome"]:
        p.append(
            {
                "o_que": f"Rodar o lote do Claude no Chrome ({r['falta']['aguardam_o_chrome']} livro(s))",
                "por_que": "a validação final desses livros depende do Chrome",
            }
        )
    if r["sistema"].get("alarmes_graves_abertos"):
        p.append({"o_que": f"Ver os {r['sistema']['alarmes_graves_abertos']} alarme(s) grave(s) abertos", "por_que": "podem estar parando uma etapa"})
    return p


def redigir(r: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """O que decidir primeiro e por quê, pela regra."""
    return {
        # C-18: o total antes do corte
        "resumo": f"{r['abertas']} oportunidades abertas ({r['ouro_abertas']} com ouro); {_n7(r)} fecham em 7 dias.",
        "prioridades": prioridades_pela_regra(r),
    }, "a regra (o que fecha antes; o ouro primeiro)"


def texto(r: dict[str, Any], red: dict[str, Any], autor: str) -> str:
    linhas = [f"# Para a sua decisão — {r['em'][:16].replace('T', ' ')} UTC", "", red.get("resumo", ""), "", "## O que decidir primeiro"]
    linhas += [f"{i}. **{p.get('o_que', '')}** — {p.get('por_que', '')}" for i, p in enumerate(red.get("prioridades", []), 1)]
    if r.get("descartes_propostos"):                         # 31/12/2026 (R11): a IA que redige as prioridades não esconde o que só a titular decide
        linhas += ["", "## O Claude propõe tirar do Farol (a decisão é sua)"] + [f"- {x['titulo']} — {x['por_que']}" for x in r["descartes_propostos"]]
    linhas += ["", "## Fecham em até 7 dias"]
    linhas += [f"- {x['fecha_em']} · {x['selo']} · {x['titulo']} — {x['link'] or ''}" for x in r["fecham_em_7_dias"]] or ["- nenhuma"]
    n, s = r["novidades"], r["sistema"]
    linhas += [
        "",
        "## O dia",
        f"- {n['achados_aceitos']} achados aceitos hoje ({n['dos_pilotos']} dos pilotos); {n['livros_novos']} livros novos em 24 h",
        f"- {r['falta']['aguardam_o_chrome']} livro(s) à espera do Claude no Chrome",
        f"- o Comandante tomou {s.get('decisoes_do_comandante_24h')} decisões e o Espião voou {s.get('missoes_do_espiao_24h')} missões em 24 h",
        f"- {s.get('alarmes_graves_abertos')} alarme(s) grave(s) abertos",
        "",
        f"_Redigido por: {autor}._",
    ]
    return "\n".join(linhas) + "\n"


def _gravar(destino: Path, r: dict[str, Any], red: dict[str, Any], autor: str) -> dict[str, Any]:
    saida, relatorio = {**r, "redacao": red, "redigido_por": autor}, texto(r, red, autor)
    destino.with_suffix(".json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    destino.with_suffix(".md").write_text(relatorio, encoding="utf-8")
    return saida


def _redigir_com_a_ia(ia: Any, r: dict[str, Any], destino: Path) -> None:
    """24/12/2026: a IA do cargo Comandante (com a memória do Cérebro) redige em segundo plano, e o texto dela troca o da regra quando chega. A
    passagem parava os 240 s do prazo, de 4 a 6 vezes por dia, e 503 de 504 relatórios saíram pela regra mesmo assim. O pedido vai sem os endereços
    e os identificadores: a busca na memória usa as palavras mais compridas, e eram todas endereços. Sem resposta, o motivo fica no arquivo."""
    fecham = [{k: v for k, v in x.items() if k not in ("link", "livro", "fase")} for x in r["fecham_em_7_dias"]]
    pedido = (
        "Com estes dados do Eldorado, diga à titular o que ela deve decidir primeiro e por quê (no máximo 5 prioridades, "
        'só com o que está nos dados). Responda em JSON: {"resumo": "...", "prioridades": [{"o_que": "...", "por_que": "..."}]}\n'
        + json.dumps({**r, "fecham_em_7_dias": fecham}, ensure_ascii=False)[:6000]
    )
    motivo = "a resposta não trouxe as prioridades"
    try:
        resposta, _uso = ia.pedir("apresentar à titular", pedido, 900)
        if isinstance(resposta, dict) and resposta.get("prioridades"):
            _gravar(destino, r, resposta, "a IA do Comandante (Qwen3-8B, com a memória do Cérebro)")
            return
    except Exception as e:  # noqa: BLE001 — em segundo plano, a falha que não ficar no arquivo não aparece em lugar nenhum
        motivo = f"{type(e).__name__}: {e}"
    _gravar(destino, {**r, "sem_a_ia": motivo}, *redigir(r))


def apresentar(dados: Path, pasta: Path = PASTA, agora: datetime | None = None, forcar: bool = False) -> dict[str, Any] | None:
    agora = agora or datetime.now(timezone.utc)
    pasta.mkdir(parents=True, exist_ok=True)
    # 05/11/2026: só os relatórios do ciclo (AAAA-MM-DD-HHMM.json). Os relatórios de aprendizado da verificação externa,
    # na mesma pasta, ficavam por último na ordem e não têm «em»: o teste falhava e um relatório novo era gravado a cada
    # chamada (mais de 200 por dia desde 03/11). E só os dos últimos 3 dias ficam (o Comandante lê o mais recente).
    ultimos = sorted(pasta.glob("20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]-[0-9][0-9][0-9][0-9].json"))
    limite = (agora - timedelta(days=3)).strftime("%Y-%m-%d")
    for velho in [*pasta.glob("20*.json"), *pasta.glob("20*.md")]:
        if velho.name[:10] < limite:
            velho.unlink(missing_ok=True)
    if ultimos and not forcar:
        try:
            ult = datetime.fromisoformat(json.loads(ultimos[-1].read_text(encoding="utf-8"))["em"])
            if agora - ult < timedelta(hours=A_CADA_H):
                return None
        except (ValueError, KeyError):
            pass
    from ..nucleo.ia import IA

    r, destino = reunir(dados, agora), pasta / agora.strftime("%Y-%m-%d-%H%M")
    saida = _gravar(destino, r, *redigir(r))
    ia = IA(cargo_nome="comandante")
    if ia.disponivel():
        threading.Thread(target=_redigir_com_a_ia, args=(ia, r, destino), daemon=True, name="relatorio").start()
    return saida


def no_apresentar(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem (o Comandante, C10): o relatório para a titular, no máximo a cada 6 horas."""
    dados = Path(parametros.get("dados", "dados"))
    if not ((dados / "cerebro.db").exists() and (dados / "biblioteca.db").exists()):
        return []
    pasta = Path(parametros.get("pasta", str(PASTA)))
    if not pasta.is_absolute():  # relativa à raiz dos dados (na produção, a do repositório)
        pasta = dados.resolve().parent / pasta
    r = apresentar(dados, pasta)
    return [{"apresentado": bool(r), "por": (r or {}).get("redigido_por")}]
