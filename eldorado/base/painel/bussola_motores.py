"""R159 (titular, 02/01/2027): os motores na Bússola — a lista «Nascente», os dias em quadrados e o rio do destino, com a regra de quem achou primeiro.

A metodologia (a mesma para todos os motores):
  - a oportunidade é do PRIMEIRO motor que a achou, contando os livros que foram unidos. O Interceptador e a análise externa não
    descobrem, completam: nunca são o primeiro;
  - no primeiro motor ela tem a cor do próprio resultado: AZUL aproveitada · VERDE em verificação · LARANJA descarte · VERMELHO ruído;
  - no segundo motor em diante, ou quando o livro já existia antes de qualquer motor a achar, ela é CIANO (já conhecida), com o
    nome de quem achou primeiro;
  - na linha do Interceptador, que trabalha nos livros dos outros, a cor é a do resultado, também com o nome de quem achou primeiro;
  - o DIA: cinza não executado · amarelo funcionou, sem oportunidade · verde achou, sem edital conhecido · azul achou, com edital
    conhecido · vermelho falha. O dia em que o motor saiu e não leu nenhuma fonte é vermelho se o site a
    recusou e cinza se não, e o texto do dia diz que ele saiu. O número é o de oportunidades achadas no dia; o que era ruído aparece
    na lista do dia, mas não conta;
  - EDITAL CONHECIDO: a origem confirmada no site do órgão ou do financiador, ou o documento oficial já lido pelo sistema, num
    endereço que é da oportunidade (nunca a página inicial de um site nem a de quem só divulgou).

Dois produtos: dados/bussola_motores.json (a lista) e dados/bussola/<motor>.json (os detalhes, lidos só quando o motor é aberto).
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from ..cartorio import origem as O
from ..cerebro.pontuacao_motores import REAIS, _vereditos, apelidos_leves, parametros, regras_de_erro, resultado_do_livro

NAO_DESCOBREM = {"interceptador", "analise-externa"}
NOME_PILOTO = {"espiao": "piloto-aberto", "interceptador": "piloto-interceptador"}          # a Biblioteca grava o nome curto
CURTO = {v: k for k, v in NOME_PILOTO.items()}
OUTROS_NOMES = {"analise-externa": "Claude (análise externa)"}
VERIFICA = {"coleta": "recepção", "recepcao": "recepção", "certificacao": "certificação", "investigacao": "investigação", "preparacao": "preparação",
            "validacao": "validação", "verificacao externa": "análise externa", "analise externa": "análise externa"}
RUIDO = {"noticia": "notícia", "pagina_institucional": "página institucional", "compra_ou_contrato": "compra ou contrato",
         "nao_e_para_osc": "não é para associação", "vaga_ou_curso": "vaga ou curso", "anexo_ou_lista": "anexo ou lista",
         "produto_financeiro": "produto financeiro", "ato_legislativo": "ato legislativo", "link_quebrado": "link quebrado",
         "pagina_inicial": "página inicial de site", "ano_inventado": "ano trocado", "replicador": "cópia de outro site"}
DESCARTE = {"fora_da_abrangencia": "fora da área da associação", "encerrada": "já encerrada", "encerrado_no_agregador": "já encerrada",
            "outros": "outro motivo da conferência"}
DEGRAUS = {"api": "dados abertos do site", "leve": "leitura direta", "lightpanda": "navegador rápido", "patchright": "navegador completo",
           "camoufox": "navegador discreto", "arquivo": "cópia arquivada", "local": "computador local"}
TIPOS = {"pagina": "página", "mapa": "mapa do site", "wordpress": "busca interna do site", "metabusca": "busca na internet", "cadeia": "leitura em cadeia",
         "api": "dados abertos", "feed": "lista de novidades", "siconv": "base do Transferegov"}
ANTES = timedelta(hours=12)                                                     # o livro nasce do achado em minutos; mais velho que isso, já existia


def edital_conhecido(origem: str | None, link: str | None, documento_oficial: bool) -> bool:
    if not link or O.link_generico(link):
        return False
    return origem == O.CONFIRMADO or (documento_oficial and not O.eh_republicador(link))


def _dia(iso: str | None) -> str:
    from .dados import _data_br
    return _data_br(iso) or ""


def _dia_do_achado(em: str, criado: str) -> str:
    """O dia de Brasília. O achado guarda só a data, em hora universal: o que nasceu depois das 21h de Brasília está com a data do dia
    seguinte, e quem diz a hora é a criação do livro, no mesmo dia universal."""
    return _dia(criado) if len(em) == 10 and criado[:10] == em else _dia(em)


def _br(iso: str | None) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if iso and len(iso) >= 10 else ""


def _momento(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")[:19])


def _uniao(bib: sqlite3.Connection) -> dict[str, str]:
    """Cada livro unido → o livro que ficou (a corrente para no primeiro livro vivo: a união desfeita ou invertida não manda nele)."""
    direto = {r[0]: r[1] for r in bib.execute("SELECT livro_unido, livro_que_fica FROM uniao ORDER BY em, rowid")}
    unidos = {r[0] for r in bib.execute("SELECT id FROM livro WHERE situacao = 'unido'")}
    saida = {}
    for lid in direto.keys() & unidos:
        vistos, x = {lid}, lid
        while x in unidos and x in direto and direto[x] not in vistos:
            x = direto[x]
            vistos.add(x)
        saida[lid] = x
    return saida


def destinos(bib: sqlite3.Connection, raiz: Path, hoje: str) -> dict[str, dict[str, Any]]:
    """{livro: a cor do resultado (ap, ve, de, ru), a situação por extenso, o edital, o prazo}, sem olhar qual motor achou."""
    regras, ver = regras_de_erro(parametros(raiz / "config/pontuacao_motores.toml")), _vereditos(raiz)
    lidos = {r[0] for r in bib.execute("SELECT DISTINCT c.livro_id FROM certidao c JOIN documento d ON d.id = c.documento_id "
                                       "WHERE d.oficial = 1 AND c.situacao = 'comprovado'")}
    unido, herdado = _uniao(bib), {}
    for lid, v in ver.items():                                                 # a oportunidade conferida num livro que depois foi unido
        if v[0] in REAIS and unido.get(lid, lid) != lid:
            herdado[unido[lid]] = v                                            # do mais antigo para o mais novo: fica o último
    saida = {}
    for r in bib.execute("SELECT l.id, l.titulo, l.situacao, p.fase, l.criado_em, COALESCE(l.justificativa_exclusao, ''), l.link_oficial, "
                         "l.link_divulgacao, d.origem, d.situacao_prazo, d.inscricao_fim FROM livro l "
                         "LEFT JOIN livro_dados d ON d.livro_id = l.id LEFT JOIN passaporte p ON p.livro_id = l.id"):
        lid, titulo, sit, fase, criado, just, link, divulga, orig, sp, fim = tuple(r)
        veredito = ver.get(lid) or (herdado.get(lid) if sit != "excluido" else None)
        res, tipo = resultado_do_livro((sit, fase, criado, just), veredito, regras)
        fim = (fim or "")[:10]
        venceu = fim < hoje if fim else sp == "encerrada"                       # a data lida vale mais que o rótulo do arquivo
        dec = (veredito or ("", ""))[0]
        prazo = (f"encerrada em {_br(fim)}" if fim else "encerrada") if venceu else f"inscrições até {_br(fim)}" if fim else "sem data de fim"
        if dec == "encerrada" and not venceu and fase != "farol":              # a conferência no edital vale mais que a data projetada
            venceu, fim, prazo = True, "", "encerrada na conferência do edital"
        if res == "erros":
            cor, txt = ("ru", f"Ruído: {RUIDO[tipo]}") if tipo in RUIDO else ("de", f"Descartada: {DESCARTE.get(tipo or '', 'outro motivo da conferência')}")
            motivo = RUIDO.get(tipo or "") or DESCARTE.get(tipo or "", DESCARTE["outros"])
        elif res == "acertos":
            cor, motivo, txt = "ap", "", (f"No Farol, {prazo}" if fase == "farol"
                                   else f"Oportunidade real, fora do perfil da associação: {prazo}" if dec == "arquivar"
                                   else f"Edital conferido, de volta à {VERIFICA[fase]}: {prazo}" if fase in VERIFICA
                                   else f"Edital conferido, no arquivo: {prazo}")
        elif fase in VERIFICA:
            cor, motivo, txt = "ve", "", f"Em verificação ({VERIFICA[fase]}), {prazo}"
        else:                                                                  # no arquivo sem ter sido conferida: não está em verificação nem foi aproveitada
            motivo = "já encerrada" if venceu else "arquivada com o prazo aberto" if fim else "arquivada sem prazo conhecido"
            cor, txt = "de", f"No arquivo: {prazo}" if fim or venceu else "No arquivo, sem prazo conhecido"
        saida[lid] = {"t": titulo or "", "c": cor, "s": txt, "m": motivo, "criado": criado, "l": link or divulga or "",
                      "e": edital_conhecido(orig, link, lid in lidos), "p": fim}
    return saida


def achados(bib: sqlite3.Connection, apelidos: dict[str, str]) -> tuple[dict[str, dict[str, str]], dict[str, tuple[str, str]], dict[str, int]]:
    """Por motor, cada livro e quando o motor o achou pela primeira vez; por livro, o primeiro motor que descobre; e os registros
    de cada motor, com as repetições."""
    unido, por, primeiro, registros = _uniao(bib), defaultdict(dict), {}, Counter()
    for mot, lid, em in bib.execute("SELECT motor, livro_id, encontrado_em FROM achado ORDER BY encontrado_em, rowid"):
        mot = apelidos.get(mot, mot)
        registros[mot] += 1
        if not lid:
            continue
        lid = unido.get(lid, lid)
        por[mot].setdefault(lid, em)
        if mot not in NAO_DESCOBREM:
            primeiro.setdefault(lid, (mot, em))
    return por, primeiro, registros


def antes_dele(lid: str, mot: str, destino: dict[str, Any], primeiro: dict[str, tuple[str, str]]) -> tuple[str, str] | None:
    """Quem já conhecia a oportunidade quando este motor a achou: ('motor', desde) ou ('biblioteca', desde). None: este motor foi o primeiro."""
    dono = primeiro.get(lid)
    if dono is None or _momento(destino["criado"]) < _momento(dono[1]) - ANTES:
        return "biblioteca", _dia(destino["criado"])                            # o livro já existia antes de qualquer motor o achar
    return None if dono[0] == mot else (dono[0], _dia_do_achado(dono[1], destino["criado"]))


def claro(erro: str | None) -> tuple[str, str, str]:
    """O erro técnico da fonte em português: (o grupo, o que houve, o que fazer)."""
    e = erro or ""
    if "coleta local" in e:
        return "local", "Só abre no computador local", "É informação, não defeito: o sistema volta a tentar a escada inteira uma vez por semana."
    if re.search(r"\b(404|410)\b", e):
        return "sumiu", "A página não existe mais neste endereço", "Procurar o endereço novo da publicação e trocar na configuração."
    if re.search(r"\b40[13]\b|captcha|recus|robots|cloudflare", e, re.I):
        return "recusa", "O site recusou a leitura automática", "Tentar outro degrau da escada ou a ponte pelo Brasil."
    if re.search(r"não encontrado na página|ParseError|JSON|not well|decode|Expecting|bloco", e):
        return "formato", "A página mudou de formato", "Reler a estrutura da página e corrigir o leitor."
    if re.search(r"nenhum degrau|timeout|timed out|tempo|conex|connect|resolve|DNS|SSL|cert|\b5[02]\d\b", e, re.I):
        return "mudo", "O site não respondeu", "O sistema tenta de novo sozinho; se durar, conferir se o site mudou."
    return "outro", "Falha de leitura", "Abrir o registro técnico."


def _licoes(cfg: dict[str, Any]) -> list[dict[str, str]]:
    """As melhorias aplicadas, com a data (as lições da configuração do motor: «24/12/2026 (quem): o que mudou»)."""
    saida = []
    for lic in (cfg.get("aprendizado") or {}).get("licoes", []):
        m = re.match(r"(\d\d)/(\d\d)/(\d{4})\s*(?:\(([^)]*)\))?:?\s*(.*)", str(lic), re.S)
        saida.append({"d": f"{m[3]}-{m[2]}-{m[1]}", "q": (m[4] or "")[:80], "t": (m[5] or str(lic))[:420]} if m else {"d": "", "q": "", "t": str(lic)[:420]})
    return sorted(saida, key=lambda x: x["d"], reverse=True)


def _falhas(fontes: list[Any]) -> list[dict[str, Any]]:
    saida = []
    for f in fontes:
        sit, falhas = f["situacao"] or "", f["falhas"] or 0
        if sit.startswith("erro") or falhas:
            g, q, fazer = claro(f["ultimo_erro"])
            saida.append({"n": f["nome"][:110], "agora": sit.startswith("erro"), "g": g, "q": q, "f": fazer, "x": falhas, "l": f["leituras"] or 0,
                          "u": (f["ultima"] or "")[:16], "t": (f["ultimo_erro"] or "")[:230]})
    return sorted(saida, key=lambda f: (not f["agora"], f["g"] == "local", -f["x"]))


def _tam(v: Any) -> int:
    return len(v) if isinstance(v, (list, dict)) else 0


def _ferramentas(cfg: dict[str, Any], fontes: list[Any]) -> dict[str, Any]:
    lex, lei, lista = cfg.get("lexico") or {}, cfg.get("leitura") or {}, cfg.get("fonte") or []
    sabe = [("Filtros que barram ruído", sum(_tam(lex.get(k)) for k in ("vetos", "vetos_endereco", "vetos_pagina", "vetos_inicio"))),
            ("Regras de entrada", _tam(lex.get("termos"))), ("Fundações e programas vigiados", _tam(cfg.get("alvo"))),
            ("Documentos lidos por vez", lei.get("max_documentos") or 0), ("Idade máxima da publicação, em dias", lex.get("idade_maxima_dias") or 0)]
    tambem = [("abre a página de cada achado", lei.get("paginas_dos_achados")), ("segue até o site oficial", lei.get("seguir_oficial")),
              ("exige prazo de inscrição", lex.get("exige_prazo")), ("confere o território", lex.get("territorio"))]
    return {"esc": [DEGRAUS.get(x, x) for x in (cfg.get("acesso") or {}).get("degraus", [])],
            "fon": Counter(TIPOS.get(f.get("tipo", "pagina"), f.get("tipo", "pagina")) for f in lista).most_common(),
            "nf": len(fontes) or len(lista), "ok": sum(1 for f in fontes if not (f["situacao"] or "").startswith("erro")),
            "sabe": [[r, n] for r, n in sabe if n], "tambem": [r for r, v in tambem if v],
            "rotas": [[f.get("nome", ""), f.get("url", "")] for f in lista]
            + [[a.get("nome", ""), (a.get("enderecos") or [""])[0]] for a in cfg.get("alvo", [])]}


def _primeiros(conhecidas: list[tuple[str, bool]]) -> tuple[str, int]:
    """(quem achou primeiro as oportunidades do dia, quantas já eram conhecidas). Com mais de um, cada nome com a sua contagem, e vem
    antes quem achou a que tem edital conhecido, que é a que dá a cor azul ao dia."""
    conta = Counter(n for n, _ in conhecidas)
    com_edital = {n for n, e in conhecidas if e}
    ordem = sorted(conta, key=lambda n: (n not in com_edital, -conta[n], n))
    return ("" if not ordem else ordem[0] if len(ordem) == 1 else ", ".join(f"{n} ({conta[n]})" for n in ordem)), len(conhecidas)


def montar(sis: Any, oficiais: list[dict], status: list[dict], pontuacao: dict[str, Any], raiz: Path, fichas: set[str] | None = None,
           abates: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """(a lista da Bússola, {motor: os detalhes}). oficiais: a lista de motores.json (o calendário e o rendimento de cada motor)."""
    bib, ap, hoje = sis.bib, apelidos_leves(), sis.hoje
    dest, (por, primeiro, registros) = destinos(bib, raiz, hoje), achados(bib, ap)
    nomes = {CURTO.get(m["id"], m["id"]): re.sub(r"^Piloto - ", "Piloto ", m["nome"]) for m in sis.estudo} | OUTROS_NOMES
    vai = Counter(lid for mot, livros in por.items() if mot not in NAO_DESCOBREM for lid in livros)     # quantos motores acharam cada livro
    luzes = {s["id"]: s for s in status}
    estudo = {m["id"]: m for m in sis.estudo}
    barrados: dict[str, Counter] = defaultdict(Counter)
    d30 = (date.fromisoformat(hoje) - timedelta(days=30)).isoformat()
    for mot, motivo, n in sis.cer.execute("SELECT motor, motivo, COUNT(*) FROM motor_retorno WHERE decisao = 'barrado' AND em >= ? GROUP BY 1, 2", (d30,)):
        barrados[ap.get(mot, mot)][re.sub(r"\s*\(.*?\)", "", motivo or "sem motivo registrado").split(" — ")[0][:90]] += n
    investigados: dict[str, dict[str, str]] = defaultdict(dict)                 # o dia → os livros em que o Interceptador trabalhou
    unido = _uniao(bib)
    for lid, em in bib.execute("SELECT livro_id, em FROM tentativa WHERE ferramenta LIKE 'abordagem %' ORDER BY em"):
        investigados[_dia(em)][unido.get(lid, lid)] = em
    lista, detalhes, mudar = [], {}, []                                         # mudar: só se aplica no fim, com todos os motores prontos
    for o in oficiais:
        mid, curto = o["id"], CURTO.get(o["id"], o["id"])
        cfg, pt, st = sis.configs.get(mid, {}), pontuacao.get(curto) or {}, luzes.get(mid, {})
        piloto_int = curto == "interceptador"
        meus = {lid: em for lid, em in por.get(curto, {}).items() if lid in dest}
        if piloto_int:                                                        # ele não descobre: o rio dele é o dos livros em que trabalhou
            meus = {lid: em for d in sorted(investigados) for lid, em in investigados[d].items() if lid in dest}
        cores: dict[str, str] = {}
        quem: dict[str, tuple[str, str]] = {}
        motivos: dict[str, Counter] = {"de": Counter(), "ru": Counter()}
        for lid in meus:
            antes = antes_dele(lid, curto, dest[lid], primeiro)
            if antes:
                quem[lid] = antes
            cores[lid] = "ja" if antes and not piloto_int else dest[lid]["c"]
            if cores[lid] in motivos:
                motivos[cores[lid]][dest[lid]["m"]] += 1
        rio = Counter(cores.values())
        do_dia: dict[str, list[str]] = defaultdict(list)
        if piloto_int:
            for d, livros in investigados.items():
                do_dia[d] = [lid for lid in livros if lid in dest]
        else:
            for lid, em in meus.items():
                do_dia[_dia_do_achado(em, dest[lid]["criado"])].append(lid)
        usados: dict[str, dict[str, Any]] = {}
        dias, porque = [], {}
        for x in o["dias"]:
            d, livros = x["d"], do_dia.get(x["d"], [])
            serve = [lid for lid in livros if dest[lid]["c"] != "ru"]
            cor = ("azul" if any(dest[lid]["e"] for lid in serve) else "verde") if serve else \
                "amarelo" if livros or x["cor"] == "verde" else x["cor"]          # só ruído no dia, ou o livro saiu da Biblioteca: funcionou
            mudar.append((x, {"cor": cor, "n": len(serve)}))                   # a mesma régua no calendário de motores.json (R46)
            dias.append([d, cor, len(serve), *_primeiros([(nomes.get(quem[lid][0], "a Biblioteca"), dest[lid]["e"]) for lid in serve if lid in quem]),
                         x.get("f", 0), x.get("x", 0)])
            if livros:
                porque[d] = livros
                for lid in livros:
                    usados[lid] = dest[lid]
        fontes = sis.estado(mid)
        fal, lic, fer, a = _falhas(fontes), _licoes(cfg), _ferramentas(cfg, fontes), (abates or {}).get(mid) or {}
        nfal = [sum(f["agora"] and f["g"] != "local" for f in fal), sum(f["agora"] and f["g"] == "local" for f in fal), sum(not f["agora"] for f in fal)]
        m3 = pt.get("m3d") or {}
        if m3.get("dias"):                                                    # o mostrador 3D: os mesmos 8 dias, com as mesmas cores
            mudar.append((m3, {"dias": [[z[1], z[2]] for z in dias if z[0] <= hoje][-8:]}))
        lista.append({"id": mid, "r": o.get("rank"), "n": o["nome"], "g": o.get("tipo") or "", "piloto": mid in CURTO,
                      "fam": (cfg.get("motor") or {}).get("grupo") or estudo.get(mid, {}).get("tipo") or "", "luz": st.get("luz") or "cinza",
                      "ult": st.get("ultima_leitura") or o.get("ultima_leitura") or "", "nota": pt.get("nota"), "fx": pt.get("faixa"),
                      "f": {"uni": len(meus), **{k: rio.get(k, 0) for k in ("ap", "ve", "ja", "de", "ru")}}, "dias": dias,
                      "mel": sum(1 for x in lic if x["d"]), "fon": fer["nf"], "nfal": nfal, "ab": a.get("n", 0)})
        recentes = sorted(meus, key=lambda lid: meus[lid], reverse=True)[:12]
        for lid in recentes:
            usados[lid] = dest[lid]
        detalhes[mid] = {
            "id": mid, "desc": re.sub(r"\.?\s*Rendimento em 30 dias.*", "", o.get("descricao") or ""), "res": st.get("resultado") or "",
            "obs": st.get("observacoes") or [], "diag": (o.get("diagnostico") or {}).get("motivo_zero", ""), "uf": (cfg.get("motor") or {}).get("uf", ""),
            "url": re.sub(r"\{.*", "", o.get("url") or ""), "rend": o.get("rendimento") or {}, "reg": registros.get(curto, 0),
            "hora": (sis.agenda.get(mid) or {}).get("horarios", []), "porque": (sis.agenda.get(mid) or {}).get("motivo", ""),
            "agr": [z.get("nome") or z.get("site") for z in o.get("agregados") or []], "comp": pt.get("componentes") or {}, "prec": pt.get("precisao"),
            "ac": [pt.get("acertos") or 0, pt.get("erros") or 0], "serie": [[z["semana"], z["acertos"], z["erros"]] for z in pt.get("serie", [])],
            "afazer": [[z.get("parcela"), z["indicacao"]] for z in pt.get("melhorias", [])],
            "m3": {k: m3.get(k, 0) for k in ("exec", "falhas", "ach", "acc", "livros", "estrelas", "hl", "ha")},
            "motivos": {k: v.most_common() for k, v in motivos.items()}, "barrados": barrados[curto].most_common(8), "lic": lic, "fer": fer, "fal": fal[:60],
            "aposentados": (cfg.get("aprendizado") or {}).get("rotas_que_falharam", []), "abates": a, "dias": porque, "recentes": recentes,
            "op": {lid: {"t": v["t"][:170], "c": cores.get(lid) or v["c"], "s": v["s"], "e": v["e"], "l": v["l"], "p": v["p"], "r": int(v["c"] == "ru"),
                         "em": _dia_do_achado(meus[lid], v["criado"]) if lid in meus else "",
                         "q": [nomes.get(quem[lid][0], "a Biblioteca"), quem[lid][1]] if lid in quem else None,
                         "k": vai[lid], "f": fichas is None or lid in fichas} for lid, v in usados.items()}}
    for alvo, novo in mudar:
        alvo.update(novo)
    return {"hoje": hoje, "metodologia": __doc__.split("\n\n")[1], "motores": lista}, detalhes


def gravar(saida: Path, detalhes: dict[str, dict[str, Any]]) -> None:
    pasta = saida / "dados" / "bussola"
    pasta.mkdir(parents=True, exist_ok=True)
    for mid, v in detalhes.items():
        (pasta / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', mid)}.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
