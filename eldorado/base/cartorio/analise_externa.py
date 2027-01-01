"""A etapa 5 do Cartório: a ANÁLISE EXTERNA pelo Claude no Chrome (titular, 22/10/2026).

O Cartório prepara o LOTE (os livros na etapa 5, as abertas primeiro, cada um com os links, as certidões com trecho e
página, e o que falta) e importa o VEREDITO que volta do Chrome: por livro, uma das quatro decisões; os itens encontrados
(com o trecho literal, a página e o endereço); as dispensas (com a justificativa: o requisito não existe naquele edital);
e o aprendizado. O Cartório valida e armazena; o livro segue na linha (ouro com prazo aberto → Farol; encerrada →
arquivo; faltando, aguarda novo veredito).

Pastas: verificacao/lotes/ (o que vai ao Chrome) e verificacao/vereditos/ (o que volta; importado, vai a importados/).
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import msgspec

from ..missao import itens as I
from ..nucleo.eventos import Diario, agora
from . import edicao, origem, prazo_da_fonte
from .identidade import _sem_acento, quem_ficou

# R41 (titular, 03/11/2026): nada parcial — a verificação é completa e total, ou não é entregue
ENTREGA_COMPLETA = ("ENTREGA COMPLETA E TOTAL (R41): conte os livros deste lote antes de começar (o total está em 'total_livros'). "
                    "Entregue UM veredito decisivo para CADA livro do lote, num único arquivo, copiando deste arquivo o 'lote' e o "
                    "'gerado_em' (em 'lote_gerado_em'). É proibido reduzir o escopo, escolher uma parte ou entregar parcial. Se não "
                    "conseguir verificar todos, não entregue nada: o sistema recusa por inteiro o veredito que não cobre todos os "
                    "livros, e o trabalho parcial vira retrabalho. ")
DECISOES = ("valido", "encerrada", "arquivar", "descartar")       # as quatro (titular, 04/11/2026)
INSTRUCOES_LEI = ("Persiga o edital oficial, com todas as regras da oportunidade. "
                  "No incentivo fiscal por lei (Rouanet, Goyazes, fundos da criança e do idoso) não há edital comum: "
                  "a lei e o chamamento são o documento oficial — comprove os itens neles. ")
INSTRUCOES = (
    "FLUXO CONTÍNUO: o livro com 'reconferir_fluxo_continuo': true já está no Farol; confirme se o edital continua aberto hoje "
    "(decida 'valido' com o Prazo de inscrição) ou, se fechou, decida 'encerrada' com o motivo. "
    "PRAZO EM DÚVIDA: o livro com 'reconferir_prazo' está no arquivo como encerrado, mas a própria fonte diz que a inscrição vai até 'ate' "
    "(o endereço e o trecho vêm junto). Abra o endereço e o edital: se a inscrição está aberta hoje, decida 'valido' com o Prazo de inscrição "
    "e os itens desta edição; se a data é de outra coisa ou já passou, decida 'encerrada' com o motivo. "
    "EDIÇÃO NOVA: o livro com 'edicao_anterior' abriu outra edição do mesmo programa; traga o endereço e os itens da edição atual, não os da anterior. "
    "EXPURGO JUNTO (R42): esta verificação externa leva o expurgo junto — faça também os lotes de documentos listados em "
    "'expurgo_junto' (pasta verificacao/expurgo; o que não estiver mais lá já foi resolvido ou voltou em outro lote), cada um completo, "
    "num veredito próprio por arquivo. Os livros SEM DADOS (sem site "
    "oficial e sem prazo, marcados com 'verificacao_para_expurgo') vieram do sistema sem nenhuma informação: ache a oportunidade "
    "oficial com os itens ou decida 'descartar' — é o expurgo deles. "
    "EXPURGO (R39): o livro com 'verificacao_para_expurgo': true não tem nenhuma estrela depois das 5 etapas do Cartório; confirme a "
    "oportunidade na fonte oficial (decida 'valido' com os itens) ou, se não for oportunidade ou não existir, decida 'descartar' "
    "com o motivo — só esse veredito libera o expurgo. "
    "Para cada livro: abra o link oficial (e, se preciso, a divulgação). Confira cada certidão na fonte. Para cada item que falta, "
    "traga o valor com o TRECHO LITERAL do documento da oportunidade original, a página e o endereço; informe em 'link_original' o "
    "endereço da oportunidade original (o site do órgão ou do financiador; o livro pode ter só a divulgação); ou a DISPENSA, com a justificativa de que o "
    "requisito não existe naquele edital (escrita como 'não se aplica a este edital porque…' ou 'não há recurso previsto…'; objeto, "
    "órgão, esfera, território e prazo de inscrição nunca se dispensam). Se o livro não for uma oportunidade válida para a missão, "
    "decida 'descartar' com o motivo. "
    "AS QUATRO DECISÕES (titular, 04/11/2026): 'valido' = é oportunidade para o terceiro setor (associação, fundação, OSC), aberta, de fluxo "
    "contínuo ou permanente por lei; 'encerrada' = é oportunidade do terceiro setor com as inscrições encerradas; 'arquivar' = é oportunidade "
    "real do terceiro setor fora do perfil (edital privado ou federal restrito a outra região); 'descartar' = não é oportunidade para o terceiro "
    "setor. A 'encerrada' e a 'arquivar' ficam guardadas para a previsão da próxima edição: traga também nelas os itens que leu, com o trecho "
    "literal e o endereço, ao menos o Prazo de inscrição (o começo e o fim) e o Valor, e em 'edicoes_anteriores' as datas de abertura das "
    "edições anteriores (AAAA-MM-DD). "
    "A BASE DO LIVRO (titular, 25/10/2026): todo livro precisa de cinco dados: o site oficial, o site que divulgou, o prazo de "
    "inscrição, a esfera e a área de atuação; a lista 'buscar' de cada livro diz quais faltam. Traga-os com o trecho de prova. "
    "Se não conseguir validar a oportunidade com esses dados, ou se o livro não for uma oportunidade (um anexo, um resultado, "
    "uma notícia), decida 'descartar': o livro não validado é excluído. "
    "Registre em 'aprendizado' o que o sistema deveria ter feito para achar sozinho (onde estava a informação, que caminho funcionou).")


INSTRUCOES_PAGINAS = (
    "PÁGINAS PARA LER (R70): a lista de 'paginas_para_ler' só abre no navegador. Abra cada uma e traga em 'paginas', no mesmo veredito, "
    "a página (motor e url), 'lida': true ou false com o motivo, e em 'oportunidades' cada edital com inscrição aberta hoje que serve a "
    "uma associação de Goiás (os de Goiás, os nacionais e os internacionais abertos ao Brasil), com titulo, link do edital, orgao, uf e "
    "inscricao_fim (AAAA-MM-DD). Não traga os encerrados nem os de governo de outro estado. A página que pedir senha, cadastro ou "
    "confirmação de que há uma pessoa fica como 'lida': false; não crie conta nem responda à confirmação.")


def qual_decisao(texto: str | None) -> str:
    """Uma das quatro decisões, mesmo escrita com acento, maiúscula ou espaço; ou vazio. 25/12/2026: toda outra palavra valia «valido»: «Descartar» ou
    «unir» levavam ao Farol o livro descartado, e «não verificado» tirava da lista, por 30 dias ou de vez, os 20 livros que a R41 não cobra."""
    d = _sem_acento(str(texto or "")).strip()
    return d if d in DECISOES else ""


class OportunidadeDaPagina(msgspec.Struct):
    titulo: str
    link: str
    link_oficial: str | None = None
    orgao: str | None = None
    uf: str | None = None
    inscricao_fim: str | None = None
    resumo: str | None = None


class PaginaLida(msgspec.Struct):
    motor: str
    url: str
    lida: bool = True
    motivo: str | None = None
    oportunidades: list[OportunidadeDaPagina] = []


class ItemEncontrado(msgspec.Struct):
    item: str
    valor: str
    trecho: str
    pagina: int | None = None
    url: str | None = None


class Dispensa(msgspec.Struct):
    item: str
    justificativa: str


class Veredito(msgspec.Struct):
    livro_id: str
    decisao: str                                   # as quatro decisões de INSTRUCOES
    motivo: str | None = None
    como_encontrou: str | None = None
    itens: list[ItemEncontrado] = []
    dispensas: list[Dispensa] = []
    aprendizado: str | None = None
    link_original: str | None = None          # a oportunidade original, confirmada pelo Chrome (a divulgação fica como estava)
    # 05/11/2026 (titular): as datas de abertura das edições anteriores (AAAA-MM-DD), para a análise preditiva da próxima
    edicoes_anteriores: list[str] = []


class Retorno(msgspec.Struct):
    vereditos: list[Veredito]
    lote: str | None = None
    lote_gerado_em: str | None = None                                # R41: a versão do lote que o Chrome recebeu
    paginas: list[PaginaLida] = []                                   # R70: as listas que só abrem no navegador, lidas pelo Claude


CONFIG = Path("config/cartorio.toml")


def config_analise_externa(caminho: Path = CONFIG) -> dict[str, Any]:
    """A configuração da etapa 5 (config/cartorio.toml, [analise_externa]): maximo_lote (0 ou ausente = todos) e
    tamanho_parte (a divisão do lote para o Chrome)."""
    import tomllib

    try:
        c = tomllib.loads(caminho.read_text(encoding="utf-8")).get("analise_externa", {})
    except (OSError, ValueError):
        c = {}
    return {"maximo_lote": int(c.get("maximo_lote") or 0) or None, "tamanho_parte": int(c.get("tamanho_parte") or 0) or None,
            "triagem_precisao_minima": float(c.get("triagem_precisao_minima") or 0.95),
            "triagem_minimo_vereditos": int(c.get("triagem_minimo_vereditos") or 20)}


# 30/10/2026 (titular: a verificação definitiva): os TIPOS de livro, pelo título e pelos links. Medido sobre 1.522 vereditos
# do Chrome: só o vazio (o título é o identificador, sem link) teve 100% de descarte (75 de 75); anexo 94%, resultado 62%,
# extrato 25% — o título sozinho engana, então só entra na triagem o tipo que os vereditos comprovarem.
TIPOS = {
    "vazio (só o identificador, sem link)": None,
    "anexo, modelo ou formulário": r"(?i)\b(anexo|modelo de|formul[aá]rio|declara[cç][aã]o)\b",
    "resultado ou homologação": r"(?i)\b(resultado|homologa|classifica[cç][aã]o (final|preliminar)|aprovad[oa]s|selecionad[oa]s)\b",
    "retificação ou errata": r"(?i)\b(retifica|errata|prorroga|aditiv|altera[cç][aã]o do edital)\b",
    "extrato, ata ou contrato": r"(?i)\b(extrato|ata de|contrato|termo de (fomento|colabora[cç][aã]o))\b",
    "licitação ou pregão": r"(?i)\b(preg[aã]o|licita[cç][aã]o|tomada de pre[cç]os|dispensa de licita)\b",
}
PREFIXO_TRIAGEM = "[triagem aprendida do Chrome]"
TRIAGEM_MAXIMO = 200   # 10/11/2026: no máximo 200 descartes da triagem por passagem (a volta depois de dias parada)


def tipo_do_livro(livro_id: str, titulo: str | None, link_oficial: str | None, link_divulgacao: str | None) -> str | None:
    import re

    for nome, padrao in TIPOS.items():
        if padrao is None:
            if (titulo or "") == livro_id and not link_oficial and not link_divulgacao:
                return nome
        elif re.search(padrao, titulo or ""):
            return nome
    return None


def triagem_aprendida(con: sqlite3.Connection, cfg: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    """A precisão do descarte do Chrome por tipo de livro (os descartes da própria triagem ficam de fora, para o sistema não
    se reforçar); ativo = precisão >= triagem_precisao_minima em >= triagem_minimo_vereditos vereditos."""
    cfg = cfg or config_analise_externa()
    est: dict[str, list[int]] = {}
    try:
        linhas = con.execute(
            "SELECT v.livro_id, v.decisao, l.titulo, l.link_oficial, l.link_divulgacao FROM veredito v JOIN livro l ON l.id = v.livro_id "
            "WHERE v.origem LIKE '%chrome%' AND COALESCE(v.motivo, '') NOT LIKE ? "
            "AND v.id IN (SELECT MAX(id) FROM veredito WHERE origem LIKE '%chrome%' GROUP BY livro_id)", (PREFIXO_TRIAGEM + "%",)).fetchall()
    except sqlite3.Error:
        return {}
    for i, dec, t, lo, ld in linhas:
        tp = tipo_do_livro(i, t, lo, ld)
        if tp:
            e = est.setdefault(tp, [0, 0])
            e[0] += 1
            e[1] += dec == "descartar"
    return {tp: {"vereditos": n, "precisao": d / n, "ativo": n >= cfg["triagem_minimo_vereditos"] and d / n >= cfg["triagem_precisao_minima"]}
            for tp, (n, d) in est.items()}


def aplicar_triagem(con: sqlite3.Connection, diario, cfg: dict[str, Any] | None = None) -> list[str]:
    """Descarta, sem ir ao Chrome, os livros da etapa 5 de um tipo que a triagem aprendida comprovou (com o motivo)."""
    tri = triagem_aprendida(con, cfg)
    ativos = {k: v for k, v in tri.items() if v["ativo"]}
    if not ativos:
        return []
    vered = {r[0] for r in con.execute("SELECT DISTINCT livro_id FROM veredito WHERE origem LIKE '%chrome%'")}
    alvo = []
    for i, t, lo, ld in con.execute("SELECT l.id, l.titulo, l.link_oficial, l.link_divulgacao FROM livro l JOIN passaporte p ON p.livro_id = l.id "
                                    "WHERE p.fase = 'analise externa' AND l.situacao NOT IN ('excluido', 'unido')"):
        tp = tipo_do_livro(i, t, lo, ld)
        if tp in ativos and i not in vered:
            a = ativos[tp]
            alvo.append({"livro_id": i, "decisao": "descartar",
                         "motivo": f"{PREFIXO_TRIAGEM} tipo '{tp}': o Chrome descartou {a['precisao']:.0%} de {a['vereditos']} vereditos deste tipo"})
    # 10/11/2026 (parecer da Sala, passo 1; R53): a triagem é do PRÓPRIO sistema, não uma entrega do Chrome — a conferência
    # da entrega completa (R41) não se aplica a ela. Antes, cada passagem a chamava com a exigência do lote: o lote
    # «triagem-aprendida» não existe em verificacao/lotes, a triagem era recusada por inteiro e abria um alarme (85 desde 04/11)
    alvo = alvo[:TRIAGEM_MAXIMO]
    if alvo:
        importar(json.dumps({"lote": "triagem-aprendida", "vereditos": alvo}, ensure_ascii=False), con, diario, exigir_completo=False)
    return [x["livro_id"] for x in alvo]


RECONFERIR_DIAS, RECONFERIR_POR_LOTE = 30, 10


PROPOE_O_DESCARTE = "o Claude leu o edital e propõe o descarte"      # do livro do Farol: fica na história dele, e a titular decide


def continuos_a_reconferir(con: sqlite3.Connection, hoje: date, limite: int = RECONFERIR_POR_LOTE) -> list[str]:
    """24/12/2026 (parecer dos motores): o edital contínuo no Farol (aberto, sem data de fim) é lido de novo pelo Chrome a cada
    30 dias, para o Farol não guardar edital morto. Ele continua no Farol enquanto isso; no máximo 10 por lote, os mais antigos
    primeiro. O programa que é só a lei (R60) não entra: não há edital a conferir."""
    corte = (hoje - timedelta(days=RECONFERIR_DIAS)).isoformat()
    try:
        return [r[0] for r in con.execute(
            "SELECT l.id FROM livro l JOIN passaporte p ON p.livro_id = l.id JOIN livro_dados d ON d.livro_id = l.id "
            "LEFT JOIN (SELECT livro_id, MAX(em) AS lido FROM (SELECT livro_id, em FROM veredito WHERE origem LIKE '%chrome%' UNION ALL "
            f"SELECT livro_id, em FROM relatorio_etapa WHERE fase = 'farol' AND gerou LIKE '{PROPOE_O_DESCARTE}%') GROUP BY livro_id) v ON v.livro_id = l.id "
            "WHERE p.fase = 'farol' AND l.situacao NOT IN ('excluido', 'unido') AND d.situacao_prazo = 'aberta' "
            "AND COALESCE(d.inscricao_fim, '') = '' AND COALESCE(d.tipo_livro, '') <> 'mecanismo' AND COALESCE(v.lido, '') < ? "
            "ORDER BY COALESCE(v.lido, ''), l.id LIMIT ?", (corte, limite))]
    except sqlite3.Error:                          # a Biblioteca antiga (os ensaios), sem as colunas
        return []


def _texto_do_livro(lv) -> str:
    return " ".join(str(lv[c] or "") for c in ("titulo", "orgao", "link_oficial", "link_divulgacao"))


def guardados_de_fora(con: sqlite3.Connection) -> set[str]:
    """R70: os livros da etapa 5 que o lote não leva (governo de outro estado ou de capital de fora). A tela conta os que esperam
    o Claude sem eles."""
    from ..missao.fora_de_goias import so_guardado
    try:
        linhas = con.execute("SELECT l.id, l.titulo, l.orgao, l.link_oficial, l.link_divulgacao, d.abrangencia, d.esfera FROM livro l "
                             "JOIN passaporte p ON p.livro_id = l.id JOIN livro_dados d ON d.livro_id = l.id "
                             "WHERE p.fase = 'analise externa' AND l.situacao NOT IN ('excluido', 'unido')").fetchall()
    except sqlite3.Error:
        return set()
    return {r[0] for r in linhas if so_guardado(r[0], r[5], r[6], " ".join(str(x or "") for x in r[1:5]))}


PENDENTES = ("analise externa", "recepcao", "certificacao", "preparacao", "validacao")   # 04/11/2026: as etapas sem decisão


def gerar_lote(con: sqlite3.Connection, hoje: date, maximo: int | None = None,
               fases: tuple[str, ...] = ("analise externa",), reconferir: tuple[str, ...] = (),
               paginas: tuple[dict[str, Any], ...] = (),
               prazos: dict[str, dict[str, str]] | None = None) -> dict[str, Any]:   # maximo None = todos (titular, 29/10/2026)
    con.row_factory = sqlite3.Row
    livros, guardados = [], 0
    from ..missao.fora_de_goias import so_guardado
    # 25/12/2026: `prazos`, os do arquivo que a fonte diz abertos (prazo_da_fonte.em_duvida); e os que abriram uma edição nova
    prazos, abertas = prazos or {}, edicao.aberturas(con)
    a_conferir = (*reconferir, *prazos)
    colunas = {r[1] for r in con.execute("PRAGMA table_info(livro_dados)")}
    tem_base = "base_buscar" in colunas
    extra = (", d.base_buscar, d.base_classe" if tem_base else "") + (", d.esfera AS esfera_ficha" if "esfera" in colunas else ", NULL AS esfera_ficha")
    marcas = ",".join("?" * len(fases))
    for lv in con.execute(f"SELECT l.*, p.fase AS etapa, d.inscricao_fim, d.situacao_prazo, d.abrangencia{extra} FROM livro l "
                          "JOIN passaporte p ON p.livro_id = l.id LEFT JOIN livro_dados d ON d.livro_id = l.id "
                          f"WHERE (p.fase IN ({marcas}) OR l.id IN ({','.join('?' * len(a_conferir))})) AND l.situacao NOT IN ('excluido', 'unido') "
                          "ORDER BY (d.situacao_prazo = 'aberta') DESC, d.inscricao_fim", (*fases, *a_conferir)):
        # 24/12/2026 (R70): o edital de governo de outro estado ou capital continua guardado (R52), sem ocupar a leitura do Claude
        if lv["etapa"] == "analise externa" and lv["id"] not in a_conferir and \
                so_guardado(lv["id"], lv["abrangencia"], lv["esfera_ficha"], _texto_do_livro(lv)):
            guardados += 1
            continue
        certs = I.melhor([dict(c) for c in con.execute("SELECT * FROM certidao WHERE livro_id=? AND situacao IN ('comprovado','dispensado')", (lv["id"],))])
        validas = {k: v for k, v in certs.items() if I.resolvido(v)}
        livros.append({"livro_id": lv["id"], "etapa": lv["etapa"], "titulo": lv["titulo"], "orgao": lv["orgao"], "uf": lv["uf"],
                       "link_oficial": lv["link_oficial"],
                       "link_divulgacao": lv["link_divulgacao"], "estrela": lv["estrela"], "selo_livro": lv["selo_livro"],
                       "prazo": lv["situacao_prazo"], "fim_inscricao": lv["inscricao_fim"],
                       # R39: sem nenhuma estrela depois das 5 etapas do Cartório → o Chrome valida a oportunidade ou o expurgo
                       "verificacao_para_expurgo": (lv["estrela"] or "sem") in ("sem", "") and lv["id"] not in prazos,
                       "certidoes": [{"item": k, "valor": v["valor"], "trecho": v.get("trecho"), "pagina": v.get("pagina")}
                                     for k, v in sorted(validas.items())],
                       "faltam": I.faltando(validas),
                       # a base do livro (25/10/2026): os dados que o Interceptador não achou em 2 tentativas
                       "buscar": json.loads(lv["base_buscar"] or "[]") if tem_base else [], "classe": lv["base_classe"] if tem_base else None,
                       "_abr": lv["abrangencia"]} | ({"reconferir_fluxo_continuo": True} if lv["id"] in reconferir else {})
                      | ({"reconferir_prazo": prazos[lv["id"]]} if lv["id"] in prazos else {})
                      | ({"edicao_anterior": edicao.passada(con, lv["id"], abertas[lv["id"]])} if lv["id"] in abertas else {}))
        if maximo and len(livros) >= maximo:
            break
    # 02/11/2026 (titular, R38): a ordem do Comandante — Goiás → Brasil → internacional → outras capitais e estados
    from ..comandante.cartorio import chave_de_busca
    livros.sort(key=lambda x: chave_de_busca(x.pop("_abr", None), x.get("uf"), (x.get("reconferir_prazo") or {}).get("ate") or x.get("fim_inscricao"),
                                             hoje.isoformat(), len(x.get("faltam") or [])))
    # 01/01/2027 (R134): o livro de endereço que o Claude só descartou vai para o fim do lote, com o aviso da lição; continua nele
    from ..cerebro.aprendizado import livros_de_endereco_frio
    avisos = livros_de_endereco_frio(con)
    for x in livros:
        if x["livro_id"] in avisos:
            x["licao_do_motor"] = avisos[x["livro_id"]]
    livros.sort(key=lambda x: "licao_do_motor" in x)
    # 13/12/2026 (R42: "os lotes de documentos do expurgo pendentes"): o lote que já tem veredito (na caixa ou em importados/)
    # não volta à lista — antes iam todos os 785, inclusive os 661 já decididos
    exp = Path("verificacao/expurgo")
    # 24/12/2026: o recusado por inteiro não respondeu nada (o lote segue pendente), e o reenviado responde com a assinatura no nome
    decididos = {lote_do_veredito(f) for d in (exp / "vereditos", exp / "vereditos" / "importados") if d.exists()
                 for f in d.glob("veredito-*.json") if entrou(f)}
    junto = sorted(f.name for f in exp.glob("lote-chrome-documentos-*.json") if f.stem not in decididos)
    return {"lote": f"lote-{hoje.isoformat()}", "gerado_em": agora(), "total_livros": len(livros),
            # R42 (titular, 03/11/2026): a verificação externa leva o expurgo junto — os lotes de documentos do expurgo
            # pendentes, cada um entregue completo (R41), num veredito próprio em verificacao/expurgo/vereditos/
            "expurgo_junto": junto,
            **({"guardados_de_outros_estados": guardados} if guardados else {}),
            **({"paginas_para_ler": [dict(x) for x in paginas], "instrucoes_das_paginas": INSTRUCOES_PAGINAS} if paginas else {}),
            "instrucoes": ENTREGA_COMPLETA + INSTRUCOES_LEI + INSTRUCOES, "itens_validos": list(I.DOZE),
            "formato_do_veredito": {"vereditos": [{"livro_id": "…", "decisao": "valido | encerrada | arquivar | descartar", "motivo": "…",
                                                   "como_encontrou": "…", "link_original": "…", "edicoes_anteriores": ["AAAA-MM-DD"],
                                                   "itens": [{"item": "…", "valor": "…", "trecho": "…", "pagina": 1, "url": "…"}],
                                                   "dispensas": [{"item": "…", "justificativa": "…"}], "aprendizado": "…"}]},
            "livros": livros}


def paginas_do_claude(pasta: Path = Path("eldorado/motores/canal/config"), prontas: bool = True) -> tuple[dict[str, Any], ...]:
    """24/12/2026 (R70): as listas dos motores que o Claude lê (motor.papel = "claude"), da configuração de cada um. `prontas`: só as
    que já podem ser lidas; as outras esperam o que depende da titular (claude.depende: o cadastro, a assinatura)."""
    import tomllib
    saida = []
    for arq in sorted(pasta.glob("*.toml")):
        try:
            c = tomllib.loads(arq.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        cl = c.get("claude") or {}
        if (c.get("motor") or {}).get("papel") != "claude" or bool(cl.get("depende")) == prontas:
            continue
        saida += [{"motor": c["motor"]["id"], "nome": x["nome"], "url": x["url"], "criterio": cl.get("criterio") or "",
                   **({"depende": cl["depende"]} if cl.get("depende") else {})} for x in cl.get("pagina", [])]
    return tuple(saida)


def atualizar_lote_do_dia(con: sqlite3.Connection, pasta_lotes: Path, hoje: date, saiu: set[str] | None = None,
                          cfg: dict[str, Any] | None = None, paginas: tuple[dict[str, Any], ...] = ()) -> dict[str, Any]:
    """29/10/2026 (titular): o lote do dia leva TODA a fila da etapa 5 (o limite em config/cartorio.toml; 0 = todos) e é
    REGERADO sempre que a lista muda (antes: um arquivo por dia, gravado uma vez, com 40 livros: 186 na fila e 40 no Chrome).
    As abertas primeiro, depois por prazo; o livro que já tem veredito e continua na etapa (faltam itens) vai ao fim, com
    "retorno": true e "faltam" atualizado. Acima de tamanho_parte (50), grava também lote-AAAA-MM-DD-parte-N.json, na mesma
    ordem, mantendo o arquivo completo. Etapa vazia: apaga o arquivo do dia e as partes. `saiu`: os livros que a importação
    desta passagem tirou da etapa (o banco só os mostra fora na aplicação seguinte)."""
    cfg = cfg or config_analise_externa()
    lote = gerar_lote(con, hoje, cfg["maximo_lote"], reconferir=tuple(continuos_a_reconferir(con, hoje)), paginas=paginas,
                      prazos=prazo_da_fonte.em_duvida(con, hoje))
    saiu, abertas = saiu or set(), edicao.aberturas(con)
    vered = {r[0] for r in con.execute("SELECT livro_id, MAX(em) FROM veredito WHERE origem LIKE '%chrome%' OR origem LIKE '%externa%' GROUP BY livro_id")
             if (r[1] or "") >= abertas.get(r[0], "")}        # 25/12/2026: o veredito da edição passada não faz do livro um retorno
    fila = [x for x in lote["livros"] if x["livro_id"] not in saiu]
    novos = [x for x in fila if x["livro_id"] not in vered]
    retornos = [{**x, "retorno": True} for x in fila if x["livro_id"] in vered]
    livros = novos + retornos
    nome = f"lote-{hoje.isoformat()}"
    completo = pasta_lotes / f"{nome}.json"
    try:
        limpar_versoes(pasta_lotes, hoje)   # N-03 (25/11/2026): a cada passagem, pelo último uso; as de veredito pendente ficam
    except OSError:
        pass
    partes_velhas = sorted(pasta_lotes.glob(f"{nome}-parte-*.json"))
    if not livros and not paginas:
        for f in [completo, *partes_velhas]:
            f.unlink(missing_ok=True)
        return {"lote": None, "livros": 0, "partes": [], "mudou": bool(partes_velhas) or completo.exists()}
    antes = None
    if completo.exists():
        try:
            _velho = json.loads(completo.read_text(encoding="utf-8"))
            antes = [x["livro_id"] for x in _velho.get("livros", [])] + [x.get("url") for x in _velho.get("paginas_para_ler", [])] + \
                _velho.get("expurgo_junto", [])
        except (ValueError, OSError):
            antes = None
    ids = [x["livro_id"] for x in livros] + [x["url"] for x in paginas] + lote["expurgo_junto"]     # 24/12/2026: os lotes do expurgo também mudam (R34, R42)
    tam = cfg["tamanho_parte"] or 0
    n_partes = -(-len(livros) // tam) if tam and len(livros) > tam else 0
    nomes_partes = [f"{nome}-parte-{k}" for k in range(1, n_partes + 1)]
    if antes == ids and [f.stem for f in partes_velhas] == nomes_partes:
        return {"lote": nome, "livros": len(livros), "partes": nomes_partes, "mudou": False}
    pasta_lotes.mkdir(parents=True, exist_ok=True)
    # 25/12/2026: o tamanho da parte vai no lote, e com ele na versão guardada: a conferência acha nela os livros da parte entregue (R41)
    base = {k: v for k, v in lote.items() if k != "livros"} | ({"tamanho_parte": tam} if n_partes else {})
    completo.write_text(json.dumps({**base, "lote": nome, "livros": livros}, ensure_ascii=False, indent=1), encoding="utf-8")
    guardar_versao(pasta_lotes, nome, {**base, "lote": nome, "livros": livros})
    for f in partes_velhas:
        if f.stem not in nomes_partes:
            f.unlink(missing_ok=True)
    # 30/10/2026: o lote do dia tem a fila inteira; os lotes de dias anteriores saem (a gravação os tira do repositório)
    # 03/11/2026 (R41): mantidos por 7 dias — o veredito do Chrome que chega depois precisa do lote que ele recebeu
    for f in pasta_lotes.glob("lote-*.json"):
        if f.stem[5:15] < (hoje - timedelta(days=7)).isoformat():
            f.unlink(missing_ok=True)
    for k, np_ in enumerate(nomes_partes):
        parte = livros[k * tam:(k + 1) * tam]
        # R70: as páginas para ler vão uma vez só, na primeira parte
        da_parte = base if k == 0 else {x: v for x, v in base.items() if x not in ("paginas_para_ler", "instrucoes_das_paginas")}
        (pasta_lotes / f"{np_}.json").write_text(json.dumps({**da_parte, "lote": np_, "parte": k + 1, "de": n_partes, "total_livros": len(parte),
                                                              "livros": parte}, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"lote": nome, "livros": len(livros), "partes": nomes_partes, "mudou": True}


def _marca(gerado_em: str) -> str:
    return str(gerado_em).replace(":", "").replace("+0000", "Z")[:20]


RETENCAO_VERSOES_DIAS = 7
INDICE_VERSOES = "indice.json"


def _hash_conteudo(conteudo: dict) -> str:
    """N-03 (25/11/2026): o conteúdo do lote sem a hora de geração (duas gerações iguais têm o mesmo hash)."""
    import hashlib
    corpo = {k: v for k, v in conteudo.items() if k != "gerado_em"}
    return hashlib.sha256(json.dumps(corpo, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _ler_indice(pv: Path) -> dict:
    try:
        d = json.loads((pv / INDICE_VERSOES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d.setdefault("apelidos", {})
    d.setdefault("ultimo", {})
    return d


def _gravar_indice(pv: Path, idx: dict) -> None:
    pv.mkdir(parents=True, exist_ok=True)
    (pv / INDICE_VERSOES).write_text(json.dumps(idx, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


def guardar_versao(pasta_lotes: Path, nome: str, conteudo: dict) -> None:
    """A cópia de cada versão do lote (7 dias), para a conferência da entrega completa (R41) usar a que o Chrome recebeu.

    N-03 (25/11/2026): a versão só é gravada quando o CONTEÚDO mudou (sem a hora de geração). A geração idêntica vira um
    apelido no índice (versoes/indice.json: «<lote>@<hora>» → o arquivo com o mesmo conteúdo) — o veredito que declara
    essa hora continua achando a versão que o Chrome recebeu (R41), sem uma cópia nova de 1,6 MB a cada 5 minutos."""
    if not conteudo.get("gerado_em"):
        return
    pv = pasta_lotes / "versoes"
    pv.mkdir(parents=True, exist_ok=True)
    chave = f"{nome}@{_marca(conteudo['gerado_em'])}"
    h = _hash_conteudo(conteudo)
    idx = _ler_indice(pv)
    u = idx["ultimo"].get(nome)
    if u and u.get("hash") == h and (pv / u["arquivo"]).exists():
        if u["arquivo"] != f"{chave}.json":
            idx["apelidos"][chave] = u["arquivo"]
            _gravar_indice(pv, idx)
        return
    # N-03: a versão é interna (o Chrome recebe o lote, não a versão): sem recuo, 15% menor
    (pv / f"{chave}.json").write_text(json.dumps(conteudo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    idx["ultimo"][nome] = {"arquivo": f"{chave}.json", "hash": h}
    _gravar_indice(pv, idx)


def arquivo_da_versao(pasta_lotes: Path, nome: str, gerado_em: str) -> Path | None:
    """A versão que o Chrome recebeu: o arquivo próprio ou, se a geração era idêntica a uma anterior, o apelido (N-03)."""
    pv = pasta_lotes / "versoes"
    chave = f"{Path(nome).stem}@{_marca(gerado_em)}"
    if (pv / f"{chave}.json").exists():
        return pv / f"{chave}.json"
    alvo = _ler_indice(pv)["apelidos"].get(chave)
    return pv / alvo if alvo and (pv / alvo).exists() else None


def _da_parte(pasta_lotes: Path, nome: str, gerado_em: str) -> dict[str, Any] | None:
    """25/12/2026: a parte N de um lote na versão que o Chrome recebeu. Só o lote inteiro guarda versão, e a parte era conferida contra a da última
    geração: com o lote regravado até 81 vezes num dia, 43 das 78 partes das 14 últimas versões de 24/12 seriam recusadas estando completas. A
    parte N são os livros dela no lote inteiro da mesma hora."""
    m = re.fullmatch(r"(.+)-parte-(\d+)", Path(nome).stem)
    v = arquivo_da_versao(pasta_lotes, m[1], gerado_em) if m else None
    if v is None:
        return None
    lote = json.loads(v.read_text(encoding="utf-8"))
    tam = lote.get("tamanho_parte") or config_analise_externa()["tamanho_parte"] or 50
    livros = lote.get("livros", [])[(int(m[2]) - 1) * tam:int(m[2]) * tam]
    return lote | {"livros": livros} if livros else None


def _dia_da_chave(chave: str) -> str:
    """O dia da geração (lote-AAAA-MM-DD…@AAAA-MM-DDTHHMMSSZ): a hora depois do @; sem ela, o dia do nome do lote."""
    m = re.search(r"@(\d{4}-\d{2}-\d{2})", chave)
    return m.group(1) if m else chave[5:15]


def _protegidas(pv: Path, pasta_vereditos: Path | None) -> set[str]:
    """As versões que um veredito ainda não importado declara (R41: elas ficam até a importação)."""
    out: set[str] = set()
    if pasta_vereditos is None or not pasta_vereditos.exists():
        return out
    idx = _ler_indice(pv)
    for arq in pasta_vereditos.glob("*.json"):
        try:
            d = json.loads(arq.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict) or not d.get("lote") or not d.get("lote_gerado_em"):
            continue
        nome = Path(str(d["lote"])).stem
        for chave in {f"{x}@{_marca(d['lote_gerado_em'])}" for x in (nome, re.sub(r"-parte-\d+$", "", nome))}:      # 25/12/2026: a da parte é a do inteiro
            out.add(f"{chave}.json")
            if chave in idx["apelidos"]:
                out.add(idx["apelidos"][chave])
    return out


def limpar_versoes(pasta_lotes: Path, hoje: date, pasta_vereditos: Path | None = Path("verificacao/vereditos")) -> dict[str, int]:
    """N-03 (25/11/2026, autorizado pela titular): a retenção das versões.

    1. Uma vez: as versões idênticas já gravadas (a mesma geração repetida) viram apelido da primeira.
    2. Sempre: a versão cujo último uso (o arquivo ou um apelido dele) passou de 7 dias sai — menos a que um veredito ainda
       não importado declara (R41). A gravação (scripts/gravar.sh) tira do repositório o que saiu daqui."""
    pv = pasta_lotes / "versoes"
    if not pv.exists():
        return {"duplicadas": 0, "vencidas": 0}
    idx = _ler_indice(pv)
    duplicadas = 0
    if not idx.get("deduplicado"):
        por_lote: dict[str, list[Path]] = {}
        for f in sorted(pv.glob("lote-*.json")):
            por_lote.setdefault(f.stem.split("@")[0], []).append(f)
        for nome, arqs in por_lote.items():
            anterior: tuple[str, str] | None = None
            for f in sorted(arqs, key=lambda x: x.stem.split("@")[-1]):
                try:
                    h = _hash_conteudo(json.loads(f.read_text(encoding="utf-8")))
                except (OSError, ValueError):
                    anterior = None
                    continue
                if anterior and anterior[0] == h:
                    idx["apelidos"][f.stem] = anterior[1]
                    f.unlink(missing_ok=True)
                    duplicadas += 1
                else:
                    anterior = (h, f.name)
            if anterior:
                idx["ultimo"][nome] = {"arquivo": anterior[1], "hash": anterior[0]}
        idx["deduplicado"] = hoje.isoformat()
    corte = (hoje - timedelta(days=RETENCAO_VERSOES_DIAS)).isoformat()
    guardar = _protegidas(pv, pasta_vereditos)
    uso: dict[str, str] = {f.name: _dia_da_chave(f.stem) for f in pv.glob("lote-*.json")}
    for chave, alvo in idx["apelidos"].items():
        if alvo in uso:
            uso[alvo] = max(uso[alvo], _dia_da_chave(chave))
    vencidas = 0
    for nome_arq, dia in uso.items():
        if dia < corte and nome_arq not in guardar:
            (pv / nome_arq).unlink(missing_ok=True)
            vencidas += 1
    idx["apelidos"] = {k: v for k, v in idx["apelidos"].items() if (pv / v).exists() and (_dia_da_chave(k) >= corte or f"{k}.json" in guardar
                                                                                          or v in guardar)}
    idx["ultimo"] = {k: v for k, v in idx["ultimo"].items() if (pv / v["arquivo"]).exists()}
    _gravar_indice(pv, idx)
    return {"duplicadas": duplicadas, "vencidas": vencidas}


def versoes_a_tirar_do_repositorio(caminhos: list[str], pasta_lotes: Path, hoje: date) -> list[str]:
    """N-03: para o gravar.sh — as versões do repositório que a máquina tirou (vencidas ou repetidas). Só sai a que não
    está na pasta E é vencida ou é apelido de outra: a versão que a máquina ainda não trouxe nunca sai por engano."""
    pv = pasta_lotes / "versoes"
    apelidos = _ler_indice(pv)["apelidos"]
    corte = (hoje - timedelta(days=RETENCAO_VERSOES_DIAS)).isoformat()
    out = []
    for c in caminhos:
        n = Path(c.strip()).name
        if not n.startswith("lote-") or not n.endswith(".json") or (pv / n).exists():
            continue
        if _dia_da_chave(n[:-5]) < corte or n[:-5] in apelidos:
            out.append(c.strip())
    return out


def gravar_lote_completo(con: sqlite3.Connection, pasta_lotes: Path, hoje: date, tam: int = 50) -> dict[str, Any]:
    """04/11/2026 (titular): o lote único do Claude no Chrome com TODOS os livros sem decisão (as 5 etapas pendentes),
    em partes de 50, com a versão guardada (R41) — depois dele, nenhuma pendência no sistema."""
    lote = gerar_lote(con, hoje, None, PENDENTES)
    nome = f"lote-{hoje.isoformat()}-externa-completo"   # «-externa-»: a gravação o preserva (as partes do Chrome)
    lote |= {"lote": nome, "total_livros": len(lote["livros"])}
    pasta_lotes.mkdir(parents=True, exist_ok=True)
    (pasta_lotes / f"{nome}.json").write_text(json.dumps(lote, ensure_ascii=False, indent=1), encoding="utf-8")
    guardar_versao(pasta_lotes, nome, lote)
    partes = []
    for k in range(0, len(lote["livros"]), tam):
        parte = lote | {"lote": f"{nome}-parte-{k // tam + 1}", "parte": k // tam + 1, "de": -(-len(lote["livros"]) // tam),
                        "livros": lote["livros"][k:k + tam], "total_livros": len(lote["livros"][k:k + tam])}
        (pasta_lotes / f"{parte['lote']}.json").write_text(json.dumps(parte, ensure_ascii=False, indent=1), encoding="utf-8")
        guardar_versao(pasta_lotes, parte["lote"], parte)
        partes.append(parte["lote"])
    return {"lote": nome, "livros": len(lote["livros"]), "partes": partes, "gerado_em": lote["gerado_em"]}


def _prever_pelas_edicoes(v: "Veredito", diario: Diario) -> None:
    from ..analise.previsao import prever
    datas = []
    for t in v.edicoes_anteriores or []:
        try:
            datas.append(date.fromisoformat(str(t)[:10]))
        except ValueError:
            continue
    p = prever(sorted(set(datas))) if datas else None
    if p:
        diario.emitir("previsao.calculada", "chrome", {"livro_id": v.livro_id, "motores_que_encontraram": "claude no chrome (edições anteriores)",
                                                       "datas_encontrado": ", ".join(sorted({d.isoformat() for d in datas})),
                                                       "proxima_abertura_prevista": p["proxima_abertura_prevista"], "alerta_em": p["alerta_em"],
                                                       "confianca": p["confianca"], "calculada_em": agora()})


# 05/11/2026 (grupo 1): a Regência só autoriza certas passagens — da recepção, só à certificação; da preparação ao Farol,
# só pela validação. O livro decidido pelo Chrome segue o caminho autorizado até o destino.
_CAMINHO = {("recepcao", "arquivo"): ["certificacao", "arquivo"], ("recepcao", "farol"): ["certificacao", "farol"],
            ("preparacao", "farol"): ["validacao", "farol"], ("validacao", "arquivo"): ["arquivo"]}


def levar(cartorio, livro: str, destino: str, motivo: str, gerou: str) -> bool:
    fase = cartorio.passaporte.fase(livro)
    if fase == destino:
        return True
    for passo in _CAMINHO.get((fase, destino), [destino]):
        ok, _ = cartorio.passaporte.mover(livro, passo, motivo if passo == destino else f"{motivo} (caminho autorizado)",
                                          {"gerou": gerou, "analise": "externa"})
        if not ok:
            return False
    return True


def normalizar_retorno(retorno: bytes | str) -> bytes:
    """05/11/2026 (as entregas dos grupos 2 e 3): o veredito do Chrome volta com pequenas variações de formato — os itens e
    as dispensas como dicionário, a página como texto («p. 3», «DOU Seção 3»), o número da página no lugar do endereço,
    número em campo de texto. Normalizado antes da conferência, sem perder informação (a página descrita vai ao trecho)."""
    d = json.loads(retorno)
    s = lambda x: None if x is None else str(x)   # noqa: E731
    for v in d.get("vereditos") or []:
        for k in ("decisao", "motivo", "como_encontrou", "aprendizado", "link_original"):
            if v.get(k) is not None and not isinstance(v[k], str):
                v[k] = str(v[k])
        if isinstance(v.get("itens"), dict):
            v["itens"] = [{"item": k, **(x if isinstance(x, dict) else {"valor": x})} for k, x in v["itens"].items()]
        if isinstance(v.get("dispensas"), dict):
            v["dispensas"] = [{"item": k, "justificativa": j} for k, j in v["dispensas"].items()]
        for it in v.get("itens") or []:
            if "endereco" in it and not it.get("url"):
                it["url"] = it.pop("endereco")
            pg = it.get("pagina")
            if pg is not None and not isinstance(pg, int):
                m = re.match(r"\s*(?:p(?:ág|ag)?\.?\s*)?(\d+)\s*$", str(pg), re.I)
                if m:
                    it["pagina"] = int(m.group(1))
                else:
                    it["trecho"], it["pagina"] = f"{it.get('trecho') or ''} [{pg}]".strip(), None
            if isinstance(it.get("url"), int):
                it["pagina"] = it.get("pagina") if it.get("pagina") is not None else it["url"]
                it["url"] = None
            for k in ("item", "valor", "trecho", "url"):
                if it.get(k) is not None and not isinstance(it[k], str):
                    it[k] = s(it[k])
            for k in [k for k in it if k not in ("item", "valor", "trecho", "pagina", "url")]:
                it.pop(k)
        for di in v.get("dispensas") or []:
            for k in ("item", "justificativa"):
                if di.get(k) is not None and not isinstance(di[k], str):
                    di[k] = s(di[k])
        if v.get("edicoes_anteriores") is not None and not isinstance(v["edicoes_anteriores"], list):
            v["edicoes_anteriores"] = [str(v["edicoes_anteriores"])]
    return json.dumps(d, ensure_ascii=False).encode("utf-8")


def ler_retorno(retorno: bytes | str) -> "Retorno":
    """24/12/2026: o arquivo vazio, cortado no meio ou com outra estrutura derrubava a etapa inteira, a cada passagem: nenhum veredito
    depois dele entrava, e o lote do dia não saía. Todo defeito do arquivo vira «fora do formato», que só diz respeito a ele."""
    try:
        return msgspec.json.decode(normalizar_retorno(retorno), type=Retorno)
    except msgspec.ValidationError:
        raise
    except (ValueError, AttributeError, TypeError, KeyError) as e:
        raise msgspec.ValidationError(f"não deu para ler ({type(e).__name__}): {e}") from e


def conferir_completo(r: "Retorno", con: sqlite3.Connection, pasta_lotes: Path = Path("verificacao/lotes")) -> list[str] | str:
    """R41: os livros do lote que ficaram sem veredito decisivo ([] = completo), ou o motivo da recusa. Não contam como falta
    o livro que entrou no lote depois de o Chrome o receber nem o que já saiu da análise externa."""
    if not r.lote:
        return "o veredito não diz de qual lote é (o campo 'lote', copiado do arquivo do lote)"
    arq, lote = pasta_lotes / f"{Path(r.lote).stem}.json", None
    # 04/11/2026: a VERSÃO do lote que o Chrome recebeu (o lote do dia é regravado; a versão guardada tem a mesma hora)
    if r.lote_gerado_em:
        v = arquivo_da_versao(pasta_lotes, r.lote, r.lote_gerado_em)   # N-03: o arquivo próprio ou o apelido da geração idêntica
        if v is not None:
            arq = v
        else:
            lote = _da_parte(pasta_lotes, r.lote, r.lote_gerado_em)
    if lote is None:
        if not arq.exists():
            return f"o lote {r.lote} não está em {pasta_lotes}"
        lote = json.loads(arq.read_text(encoding="utf-8"))
    esperados = [lv.get("livro_id") for lv in lote.get("livros", []) if lv.get("livro_id")]
    fase = dict(con.execute("SELECT livro_id, fase FROM passaporte").fetchall())
    # 22/12/2026: o livro excluído ou unido não é mais devido (a exclusão lógica não muda a fase do passaporte); o veredito dos
    # 7 livros do Farol de 21/12 foi recusado por inteiro porque o lote ainda cobrava os 8 descartados do veredito anterior
    try:
        fora = {r[0] for r in con.execute("SELECT id FROM livro WHERE situacao IN ('excluido', 'unido')")}
    except sqlite3.Error:
        fora = set()
    entrou = dict(con.execute("SELECT livro_id, entrou_em FROM passaporte").fetchall())
    corte = r.lote_gerado_em or lote.get("gerado_em")
    devidos = [i for i in esperados if fase.get(i) in PENDENTES and i not in fora and not (corte and str(entrou.get(i) or "") > corte)]
    entregues = {v.livro_id for v in r.vereditos if qual_decisao(v.decisao)}
    return [i for i in devidos if i not in entregues]


def receber_paginas(paginas: list[PaginaLida], con: sqlite3.Connection, diario: Diario) -> int:
    """24/12/2026 (R70): cada edital que o Claude achou numa lista entra como achado do motor daquela página, sem decisão: a passagem
    seguinte o leva à Pertinência (o mesmo portão de todos) e, aceito, ele vira livro. O que já está na Biblioteca não se repete."""
    import hashlib
    n, hoje = 0, date.today().isoformat()
    for p in paginas:
        novos = 0
        for o in p.oportunidades if p.lida else []:
            if not str(o.link).startswith("http") or len((o.titulo or "").strip()) < 6 or (o.inscricao_fim and o.inscricao_fim[:10] < hoje):
                continue
            ident = f"{p.motor}-claude-{hashlib.sha256(o.link.encode()).hexdigest()[:16]}"
            if con.execute("SELECT 1 FROM achado WHERE id = ? OR link_divulgacao = ? OR link_oficial = ?", (ident, o.link, o.link)).fetchone():
                continue
            dados = {"uf": o.uf, "orgao": o.orgao, "fim": o.inscricao_fim, "resumo": o.resumo, "fonte": f"leitura do Claude · {p.url}",
                     "origem": "lista lida pelo Claude na verificação externa"}
            diario.emitir("achado.entregue", p.motor, {"id": ident, "motor": p.motor, "encontrado_em": hoje, "link_divulgacao": o.link,
                                                       "link_oficial": o.link_oficial, "titulo": o.titulo.strip()[:300],
                                                       "dados": {k: v for k, v in dados.items() if v}, "decisao": "pendente"})
            novos += 1
        n += novos
        diario.emitir("aprendizado.registrado", "chrome", {
            "modulo": p.motor, "criado_em": agora(), "expira_em": (date.today() + timedelta(days=29)).isoformat(),
            "o_que": (f"página lida pelo Claude: {len(p.oportunidades)} edital(is) aberto(s), {novos} novo(s)" if p.lida
                      else f"página não lida pelo Claude: {p.motivo or 'sem motivo'}")[:2000], "evidencia": p.url})
    return n


def endereco(url: str | None) -> str | None:
    """O endereço que o Claude escreveu, sem a nota que às vezes vem junto («…/editais/15181 (arquivo Edital_003.pdf)»). O número da
    cópia faz parte do nome do arquivo («…/Edital (2).pdf»)."""
    u = str(url or "").strip()
    if not u.startswith("http"):
        return None
    sem_nota = re.split(r"\s+(?:\((?!\d+\)\.\w)|[–—-]\s|e\s+http)", u, maxsplit=1)[0].replace(" ", "%20")
    return next((x for x in (sem_nota, *re.findall(r"https?://[^\s)]+", u)[1:]) if not origem.link_generico(x)), sem_nota)


def lido_em(url: str | None, pagina: int | None) -> dict[str, str]:
    """24/12/2026: a certidão do Chrome guarda o endereço em que o item foi lido (vinha em 7.537 de 7.559 itens e se perdia)."""
    u = endereco(url)
    if u and pagina and re.search(r"(?i)\.pdf(\?[^#]*)?$", u):
        u += f"#page={pagina}"
    return {"justificativa": f"lido em {u}"[:500]} if u else {}


def _serve(url: str | None) -> bool:
    """O endereço que pode ficar como o oficial do livro: nem a inicial do site, nem o site que republica (a lei de um programa serve)."""
    return bool(url) and not origem.link_generico(url) and not origem.eh_republicador(url)


def _da_oportunidade(url: str | None) -> bool:
    """O endereço de UMA oportunidade: o que serve e não é página de lei. É por ele que dois livros se reconhecem."""
    return _serve(url) and origem.link_especifico(url)


def endereco_oficial(v: Veredito) -> str | None:
    """24/12/2026 (R02, R10): o endereço da oportunidade original que o veredito traz. O 'link_original' às vezes volta com a página de
    divulgação ou com a inicial do site, e o edital está nos itens: vale o documento que prova mais itens (no lugar da inicial, só o do
    mesmo site). Sem prova melhor, fica o que o Claude informou."""
    dado = endereco(v.link_original)
    if _serve(dado):
        return dado
    provas = Counter((endereco(i.url) or "").split("#")[0] for i in v.itens)
    do_site = f".{origem.dominio(dado)}" if dado and not origem.eh_republicador(dado) else ""
    return next((u for u, _ in provas.most_common() if _da_oportunidade(u) and f".{origem.dominio(u)}".endswith(do_site)), dado)


def gravar_origem(livro: str, link: str | None, con: sqlite3.Connection, diario: Diario, de_outros: set[str] | None = None) -> bool:
    """A origem que a análise externa confirmou; a divulgação fica como estava, e o endereço confirmado nunca dá lugar a um pior (R02).
    24/12/2026 — `de_outros`, para o livro encerrado, que perdia o endereço achado: é por ele que o sistema volta ao site do financiador à
    espera da próxima edição (originais.py) e reconhece o mesmo edital trazido por outra divulgação. Ele só preenche o que falta: o
    endereço de outro livro não se repete (os segmentos de um mesmo edital virariam um livro só, C-14), e o do mesmo site que o livro já
    trazia não prova nada (em 226 de 473 o Claude devolveu o endereço que recebeu, e vários eram de divulgação)."""
    from .identidade import _link_normal
    divulgacao, atual, cls = con.execute("SELECT l.link_divulgacao, l.link_oficial, d.origem FROM livro l LEFT JOIN livro_dados d "
                                         "ON d.livro_id = l.id WHERE l.id = ?", (livro,)).fetchone()
    if not link or (cls == origem.CONFIRMADO and _serve(atual) and (de_outros is not None or not _serve(link))):
        return False
    if de_outros is not None:
        ja_tinha = {origem.dominio(x) for x in (divulgacao, atual) if x and not origem.link_generico(x)}
        if not _da_oportunidade(link) or origem.dominio(link) in ja_tinha or _link_normal(link) in de_outros:
            return False
        de_outros.add(_link_normal(link))
    diario.emitir("livro.links", "chrome", {"id": livro, "link_divulgacao": divulgacao, "link_oficial": link, "atualizado_em": agora()})
    diario.emitir("livro.origem", "chrome", {"livro_id": livro, "origem": origem.CONFIRMADO,
                                             "origem_motivo": "confirmado pela análise externa (Chrome)"})
    return True


def enderecos_dos_livros(con: sqlite3.Connection) -> set[str]:
    """Os endereços oficiais que os livros vivos já têm."""
    from .identidade import _link_normal
    return {_link_normal(u) for u, in con.execute("SELECT link_oficial FROM livro WHERE link_oficial <> '' AND situacao NOT IN ('excluido', 'unido')")}


def gravar_itens(v: Veredito, diario: Diario) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Os itens lidos e as dispensas do veredito viram certidão: (as certidões, os recusados com o motivo). Nada entra sem o trecho."""
    extras, recusas = {}, []
    for it in v.itens:
        if it.item not in I.DOZE or not it.trecho.strip():
            recusas.append(f"{it.item}: fora dos 12 itens ou sem trecho")
            continue
        c = {"livro_id": v.livro_id, "item": it.item, "valor": it.valor[:300], "trecho": it.trecho[:500], "pagina": it.pagina,
             "fase": "verificacao externa", "situacao": "comprovado", "em": agora(), **lido_em(it.url, it.pagina)}
        diario.emitir("certidao.gravada", "chrome", c)
        extras[it.item] = c
    for d in v.dispensas:
        if d.item not in I.DOZE or not I.dispensa_valida(d.item, d.justificativa):
            recusas.append(f"dispensa de {d.item}: recusada (o núcleo nunca se dispensa; a justificativa precisa dizer que o item "
                           f"não se aplica a este edital, com ao menos 20 caracteres)")
            continue
        c = {"livro_id": v.livro_id, "item": d.item, "valor": None, "fase": "verificacao externa", "situacao": "dispensado",
             "justificativa": d.justificativa[:500], "em": agora()}
        diario.emitir("certidao.gravada", "chrome", c)
        extras[d.item] = c
    return extras, recusas


def selar(cartorio, livro: str, extras: dict[str, dict[str, Any]], confirmada: bool) -> str:
    """25/12/2026 (R10, R57): o que o Claude leu na edição encerrada fica no livro, e o nível dela vira o selo. Os itens eram jogados fora (2.526 de
    597 livros), e o livro ficava sem data para a previsão e sem o selo que o guarda. Devolve o selo."""
    from . import resgate, selos
    from .auditoria import recusa
    novas = {k: c for k, c in extras.items() if c["situacao"] == "dispensado" or not recusa(c)}
    return selos.calcular(cartorio.diario, livro, resgate.certidoes_em_pe(cartorio.con, livro) | novas, [], cartorio.ano, "encerrada",
                          cartorio._livro(livro, None)["selo_livro"], confirmada or cartorio._origem_confirmada(livro))[1]


def motor_de_origem(con: sqlite3.Connection, livro_id: str) -> str:
    """31/12/2026: quem trouxe o livro (o primeiro achado, sem o Interceptador, que só completa): a lição do Chrome sai com o motor
    que precisa aprender, e não só com o número do livro."""
    r = con.execute("SELECT motor FROM achado WHERE livro_id = ? ORDER BY motor = 'interceptador', encontrado_em, id LIMIT 1", (livro_id,)).fetchone()
    return str(r[0]) if r and r[0] else "não registrado"


def importar(retorno: bytes | str, con: sqlite3.Connection, diario: Diario, exigir_completo: bool = True) -> list[dict[str, Any]]:
    """Valida e armazena o veredito do Chrome; o livro segue na linha. Item fora dos 12, sem trecho ou de livro fora da
    etapa 5 é recusado com o motivo (nada entra sem prova)."""
    from .cartorio import Cartorio
    from .manutencao_expurgo import _unioes
    from .passaporte import Passaporte
    r = ler_retorno(retorno)
    if exigir_completo:                                         # R41: nada parcial — ou o lote inteiro, ou nada entra
        falta = conferir_completo(r, con)
        if falta:
            motivo = falta if isinstance(falta, str) else (
                f"entrega parcial do {r.lote}: {len(r.vereditos)} veredito(s), faltam {len(falta)} livro(s): {', '.join(falta[:12])}"
                + ("…" if len(falta) > 12 else "")
                + (f" (vieram com outra palavra no lugar da decisão: {', '.join(sorted(outra))[:80]})"
                   if (outra := {str(v.decisao) or "vazio" for v in r.vereditos if v.livro_id in falta}) else ""))
            # 24/12/2026: o alarme leva os livros da entrega, os que faltam e os que vieram: só fecha com todos respondidos (revisao_alarmes)
            livros = None if isinstance(falta, str) else " ".join([*falta, *(v.livro_id for v in r.vereditos)])
            diario.emitir("alarme.aberto", "analise-externa", {"gravidade": "media", "modulo": "analise-externa", "aberto_em": agora(),
                                                               "mensagem": f"veredito recusado (R41, nada parcial): {motivo}"[:500], "rastro": livros})
            return [{"recusado": f"R41 — veredito recusado por inteiro, nada importado: {motivo}"}]
    receber_paginas(r.paginas, con, diario)                     # R70: os editais das listas que só abrem no navegador
    cartorio = Cartorio(con, None, diario)
    for v in r.vereditos:   # 05/11/2026: a análise preditiva pelas edições anteriores que o Chrome achou nos documentos oficiais
        _prever_pelas_edicoes(v, diario)
    saida, de_outros = [], enderecos_dos_livros(con)
    situacoes, unioes = dict(con.execute("SELECT id, situacao FROM livro").fetchall()), _unioes(con)
    vivos = {i for i, s in situacoes.items() if s not in ("excluido", "unido")}
    proprias = {v.livro_id: qual_decisao(v.decisao) or "valido" for v in r.vereditos}     # 31/12/2026: vale mais que a do reunido a ele
    duvida: dict[str, Any] | None = None                        # a lista do prazo em dúvida, só se alguém precisar dela
    for v in r.vereditos:
        if situacoes.get(v.livro_id) == "unido":
            # 31/12/2026 (R22, R69): reunido a outro depois de o lote sair, o livro revivia com o veredito, em dobro com o que ficou. A leitura é do que ficou
            fica = quem_ficou(v.livro_id, unioes, vivos)
            if fica not in vivos or qual_decisao(v.decisao) != "valido" or proprias.get(fica, "valido") != "valido":
                if fica in vivos and (dita := qual_decisao(v.decisao)):
                    porque = f"o Claude leu o livro {v.livro_id}, reunido a este, e respondeu «{dita}»: {v.motivo or ''}"[:480]
                    diario.emitir("relatorio.etapa", "chrome", {"livro_id": fica, "analise": "externa", "em": agora(), "gerou": porque,
                                                                "fase": Passaporte(con, diario).fase(fica) or "preparacao"})
                saida.append({"livro": v.livro_id, "recusado": f"o livro foi reunido a {fica} depois de o lote sair: o veredito dele não o reabre"})
                continue
            v = msgspec.structs.replace(v, livro_id=fica)
        fase = Passaporte(con, diario).fase(v.livro_id)
        # 29/10/2026 (titular: todo dado de livro é gravado no livro): o veredito vale também para o livro que voltou à
        # preparação (a aberta volta à fila a cada 24 h) e, quando válido, para o que já chegou ao Farol (o trabalho do
        # Chrome se perdia: 7 de 40 recusados no lote de 29/10, com 16 itens comprovados). O descarte de um livro do
        # Farol não é aplicado sozinho: fica para a titular.
        # e (29/10/2026, os remanescentes de 23 a 28/10) para o livro já ARQUIVADO: o válido grava os itens e o veredito no
        # registro da edição encerrada (a revalidação não o tira do arquivo); o descarte o exclui (não era oportunidade)
        if fase not in (*PENDENTES, "farol", "arquivo"):
            saida.append({"livro": v.livro_id, "recusado": f"o livro está na etapa {fase}: o veredito não se aplica"})
            continue
        dita, v = v.decisao, msgspec.structs.replace(v, decisao=qual_decisao(v.decisao))
        if not v.decisao:
            saida.append({"livro": v.livro_id, "recusado": f"«{dita}» não é uma das quatro decisões: nada foi gravado"})
            continue
        if fase == "farol" and v.decisao == "descartar":
            # 31/12/2026 (R34): a proposta sumia sem registro, e o contínuo voltava ao lote todo dia. Não é veredito: quem o lê trataria o livro como descartado
            diario.emitir("relatorio.etapa", "chrome", {"livro_id": v.livro_id, "fase": "farol", "analise": "externa", "em": agora(),
                                                        "gerou": f"{PROPOE_O_DESCARTE} (a decisão é da titular): {v.motivo or ''}"[:480]})
            saida.append({"livro": v.livro_id, "recusado": "o livro está no Farol: o descarte pelo Chrome precisa da decisão da titular",
                          "para_a_titular": v.motivo})
            continue
        if fase == "arquivo" and v.decisao == "valido" and not any(i.item == "Prazo de inscrição" and (i.trecho or "").strip() for i in v.itens):
            duvida = prazo_da_fonte.em_duvida(con, date.today(), 10**6) if duvida is None else duvida
            if v.livro_id in duvida:
                # 31/12/2026: sem o prazo que a pergunta pede, o «valido» não abria o livro e ainda o tirava da lista, sem aviso
                falta = "o «valido» do livro com o prazo em dúvida veio sem o prazo de inscrição: os itens lidos ficam, e ele segue na lista"
                gravar_itens(v, diario)
                diario.emitir("relatorio.etapa", "chrome", {"livro_id": v.livro_id, "fase": "arquivo", "analise": "externa", "em": agora(), "gerou": falta})
                saida.append({"livro": v.livro_id, "recusado": falta})
                continue
        diario.emitir("veredito.gravado", "chrome", {"livro_id": v.livro_id, "origem": "chrome", "decisao": v.decisao, "motivo": v.motivo,
                                                     "como_encontrou": v.como_encontrou, "em": agora()})
        vars(diario).setdefault("julgados_da_passagem", set()).add(v.livro_id)      # 25/12/2026: o banco só o mostra depois; o expurgo corre antes
        if v.aprendizado:
            diario.emitir("aprendizado.registrado", "chrome", {"modulo": "analise externa", "o_que": v.aprendizado[:2000],
                                                               "evidencia": f"veredito do Chrome para {v.livro_id} ({r.lote or 'sem lote'}; "
                                                                            f"motor {motor_de_origem(con, v.livro_id)})",
                                                               "criado_em": agora(), "expira_em": (date.today() + timedelta(days=29)).isoformat()})
        # R44 (titular, 05/11/2026): o catálogo das oportunidades conhecidas (captacao-*) nunca sai do sistema: o descarte vira arquivo
        if v.decisao == "descartar" and str(v.livro_id).startswith("captacao-"):
            v = msgspec.structs.replace(v, decisao="arquivar")
        # 04/11/2026 (titular): a oportunidade do terceiro setor (encerrada ou fora do perfil) fica no banco, no arquivo
        if v.decisao in ("encerrada", "arquivar"):
            # 06/11/2026 (rastreio): o veredito fecha o prazo junto (antes só mudava a etapa e o livro seguia «aberto»)
            diario.emitir("livro.prazo", "analise-externa", {"livro_id": v.livro_id, "situacao_prazo": "encerrada"})
            confirmada = gravar_origem(v.livro_id, endereco_oficial(v), con, diario, de_outros)
            extras, recusas = gravar_itens(v, diario)
            selo = selar(cartorio, v.livro_id, extras, confirmada)
            if fase != "arquivo":
                levar(cartorio, v.livro_id, "arquivo", f"a análise externa confirmou: oportunidade encerrada ({(v.motivo or '')[:200]})",
                      f"oportunidade encerrada (Chrome): {len(extras)} item(ns) ou dispensa(s) da edição guardados; selo do livro {selo}")
            saida.append({"livro": v.livro_id, "arquivado": True, "recusas": recusas})
            continue
        if v.decisao == "descartar":
            diario.emitir("livro.excluido_logicamente", "chrome", {"id": v.livro_id, "atualizado_em": agora(),
                                                                   "justificativa_exclusao": f"descartado na análise externa: {v.motivo or 'sem motivo'}"})
            saida.append({"livro": v.livro_id, "descartado": True})
            continue
        gravar_origem(v.livro_id, endereco_oficial(v), con, diario)
        extras, recusas = gravar_itens(v, diario)
        gerou = f"veredito do Chrome: {len(extras)} item(ns) ou dispensa(s)" + (f"; recusados: {'; '.join(recusas)}" if recusas else "")
        res = cartorio.revalidar(v.livro_id, extras, gerou) | {"recusas": recusas}
        # 04/11/2026 (titular): depois da verificação não fica pendência — o livro validado pelo Chrome que ainda tem item
        # faltando não volta à fila: prazo aberto → Farol (a titular decide com o que se sabe); encerrado ou sem prazo → arquivo
        if res.get("etapa") in PENDENTES:
            fim = con.execute("SELECT inscricao_fim, situacao_prazo FROM livro_dados WHERE livro_id = ?", (v.livro_id,)).fetchone()
            # 05/11/2026: o fluxo contínuo (prazo aberto sem data) também vai ao Farol (antes ia ao arquivo e a devolução
            # automática o trazia de volta à recepção)
            aberta = bool(fim and ((fim[0] and fim[0] >= date.today().isoformat()) or (not fim[0] and fim[1] == "aberta")))
            # 24/12/2026 (parecer dos motores): vale o prazo lido AGORA, com a certidão deste veredito. A ficha do banco é a de
            # antes dele: o Instituto C&A, a Havan e a Flora voltaram «contínuo» do Chrome e foram ao arquivo «sem prazo»
            if res.get("prazo") in ("aberta", "encerrada"):
                aberta = res["prazo"] == "aberta"
            destino = "farol" if aberta else "arquivo"
            motivo = "validado pelo Claude no Chrome com itens ainda faltando: " + (
                "ao Farol com o prazo aberto" if aberta else "ao arquivo (prazo encerrado ou sem prazo)")
            ok = levar(cartorio, v.livro_id, destino, motivo, "validado pela análise externa, sem pendência")
            if ok:
                res["etapa"] = destino
        saida.append(res)
    return saida


def blob_git(corpo: bytes) -> str:
    """A assinatura do arquivo como o git a calcula (a mesma que o gravar.sh lê do índice)."""
    import hashlib

    return hashlib.sha1(b"blob %d\0" % len(corpo) + corpo).hexdigest()


def nome_na_caixa(importados: Path, nome: str, corpo: bytes) -> str | None:
    """12/12/2026: o veredito cujo nome já está em importados/ era pulado sem aviso, mesmo com outro conteúdo (150 dos 256
    vereditos de 10/12 se perderam: as partes 2, 3 e 5 do lote regravado tinham o nome das partes já importadas de manhã).
    Devolve o nome com que o arquivo entra na caixa: o próprio; o próprio com a assinatura, quando o nome já foi usado por
    outro conteúdo; ou None, quando esse mesmo conteúdo já foi importado."""
    b = blob_git(corpo)
    antigo = importados / nome
    if antigo.exists() and blob_git(antigo.read_bytes()) == b:
        return None
    if not antigo.exists():
        return nome
    novo = f"{Path(nome).stem}--{b[:8]}.json"
    return None if (importados / novo).exists() else novo


def assinar_se_repetido(importados: Path, arq: Path) -> Path:
    """Antes de importar: se outro conteúdo já tem esse nome em importados/, o arquivo da caixa ganha a assinatura no nome
    (o registro do primeiro não é apagado pela importação do segundo). Devolve o arquivo, com o nome que ficou."""
    alvo = importados / arq.name
    if alvo.exists() and alvo.read_bytes() != arq.read_bytes():
        novo = arq.with_name(f"{arq.stem}--{blob_git(arq.read_bytes())[:8]}.json")
        arq.rename(novo)
        return novo
    return arq


RECUSA = ".RECUSADO.txt"     # a marca, ao lado do veredito em importados/, de que NADA dele entrou, com o motivo (23/12/2026)


def entrou(arq: Path) -> bool:
    """O veredito valeu: o recusado por inteiro (R41) e o fora do formato têm a marca da recusa ao lado."""
    return not arq.with_name(arq.stem + RECUSA).exists()


def lote_do_veredito(arq: Path) -> str:
    """O lote que o veredito responde, pelo nome do arquivo (sem a assinatura do nome repetido)."""
    return re.sub(r"--[0-9a-f]{8}$", "", arq.stem).removeprefix("veredito-")


def guardar_recusado(arq: Path, importados: Path, motivo: str) -> Path:
    """24/12/2026: o veredito de que nada entrou também sai da caixa, com a marca ao lado. Na caixa, ele abria um alarme por passagem e
    segurava a entrega corrigida: ela vem com o mesmo nome, e o ciclo não troca o arquivo que já está na caixa."""
    import os

    arq = assinar_se_repetido(importados, arq)
    destino = arq.rename(importados / arq.name)
    os.utime(destino)                             # a gravação só leva o que mudou desde o início do ciclo
    destino.with_name(destino.stem + RECUSA).write_text(motivo + "\n", encoding="utf-8")
    return destino


def livros_do_lote(pasta_lotes: Path, lote: str) -> str | None:
    """Os livros de um lote, para o alarme do veredito que não deu para ler: ele se fecha quando todos tiverem resposta (revisao_alarmes)."""
    try:
        livros = json.loads((pasta_lotes / f"{lote}.json").read_text(encoding="utf-8")).get("livros") or []
        return " ".join(str(x["livro_id"]) for x in livros if x.get("livro_id")) or None
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def trazer_vereditos_novos(pasta: Path) -> list[str]:
    """29/10/2026: o ciclo em andamento não via os vereditos enviados ao repositório depois que ele partiu (só os importava
    ao ser religado, e a implantação agora pula o religamento quando o ciclo já tem o código). A cada passagem, os
    vereditos novos da pasta de entrada no repositório vêm para a pasta local (os já importados ficam de fora)."""
    import subprocess

    trazidos: list[str] = []
    try:
        if subprocess.run(["bash", "scripts/gravar.sh", "buscar"], capture_output=True, timeout=130).returncode != 0:      # 24/12/2026: só a ponta
            return trazidos
        nomes = subprocess.run(["git", "ls-tree", "--name-only", "origin/main", f"{pasta.as_posix()}/vereditos/"],
                               capture_output=True, text=True, timeout=30).stdout.split()
        for n in nomes:
            nome = Path(n).name
            if not nome.endswith(".json") or (pasta / "vereditos" / nome).exists():
                continue
            corpo = subprocess.run(["git", "show", f"origin/main:{n}"], capture_output=True, timeout=60)
            if corpo.returncode == 0 and corpo.stdout:
                ja = (pasta / "vereditos" / "importados" / nome).exists()   # 12/12/2026: o nome já usado não basta; o conteúdo decide
                entra = nome_na_caixa(pasta / "vereditos" / "importados", nome, corpo.stdout) if ja else nome
                if entra is None or (pasta / "vereditos" / entra).exists():
                    continue
                (pasta / "vereditos" / entra).write_bytes(corpo.stdout)
                trazidos.append(entra)
        # 04/11/2026 (R41): as versões do lote e os lotes das partes do Chrome, para a conferência da entrega completa
        for sub in ("lotes/versoes/", "lotes/"):
            for n in subprocess.run(["git", "ls-tree", "--name-only", "origin/main", f"{pasta.as_posix()}/{sub}"],
                                    capture_output=True, text=True, timeout=30).stdout.split():
                destino = pasta / sub / Path(n).name
                if not n.endswith(".json") or destino.exists() or (sub == "lotes/" and "-externa-" not in n and "-completo" not in n):
                    continue
                if sub == "lotes/versoes/" and versoes_a_tirar_do_repositorio([n], pasta / "lotes", date.today()):
                    continue          # N-03: a versão que a máquina tirou (vencida ou repetida) não volta
                if sub == "lotes/versoes/" and Path(n).name == INDICE_VERSOES:
                    continue          # o índice é da máquina (o do repositório é a cópia dele)
                corpo = subprocess.run(["git", "show", f"origin/main:{n}"], capture_output=True, timeout=60)
                if corpo.returncode == 0 and corpo.stdout:
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    destino.write_bytes(corpo.stdout)
    except (OSError, subprocess.SubprocessError):
        pass
    return trazidos


def no_analise_externa(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    """Nó da passagem: importa os vereditos novos do Chrome e prepara o lote do dia (se houver livros na etapa 5)."""
    p = Path(parametros.get("dados", "dados")) / "biblioteca.db"
    pasta = Path(parametros.get("pasta", "verificacao"))
    if not p.exists():
        return []
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    resultado = {"importados": 0, "lote": None}
    saiu: set[str] = set()   # os livros que a importação desta passagem tirou da etapa 5
    try:
        (pasta / "vereditos" / "importados").mkdir(parents=True, exist_ok=True)
        trazer_vereditos_novos(pasta)
        for arq in sorted((pasta / "vereditos").glob("*.json")):
            try:
                res = importar(arq.read_bytes(), con, contexto.diario)
                resultado["importados"] += len(res)
                saiu |= {x["livro"] for x in res if x.get("descartado") or x.get("arquivado")
                         or (x.get("etapa") and x.get("etapa") != "analise externa")}
                arq = assinar_se_repetido(pasta / "vereditos" / "importados", arq)   # 12/12/2026: o nome repetido não apaga o registro
                arq.rename(pasta / "vereditos" / "importados" / arq.name)
                # 29/10/2026: o arquivo movido ganha a hora da importação (a gravação só leva o que mudou desde o início do
                # ciclo; com a data antiga, o registro em importados/ não chegava ao repositório)
                import os as _os

                _os.utime(pasta / "vereditos" / "importados" / arq.name)
                # 23/12/2026: o veredito recusado por inteiro (R41) ia para importados/ igual a um aceito, e contava como importado — a
                # recusa de 21/12 só apareceu na conferência do dia seguinte. A marca ao lado diz que NADA dele entrou, e o motivo
                if len(res) == 1 and str(res[0].get("recusado") or "").startswith("R41"):
                    resultado["recusados"] = resultado.get("recusados", 0) + 1
                    resultado["importados"] -= 1
                    (pasta / "vereditos" / "importados" / f"{arq.stem}.RECUSADO.txt").write_text(res[0]["recusado"] + "\n", encoding="utf-8")
            except msgspec.ValidationError as e:
                motivo = f"fora do formato: {str(e)[:200]}"
                contexto.diario.emitir("alarme.aberto", "analise externa", {"gravidade": "media", "modulo": "analise externa", "aberto_em": agora(),
                                                                            "mensagem": f"veredito {arq.name} {motivo}",
                                                                            "rastro": livros_do_lote(pasta / "lotes", lote_do_veredito(arq))})
                guardar_recusado(arq, pasta / "vereditos" / "importados", motivo)
                resultado["recusados"] = resultado.get("recusados", 0) + 1
        # 16/11/2026 (titular): os livros de ouro validados no edital pelos agentes do Claude no Chrome (verificacao/ouro/)
        from .importar_ouro import importar_pasta
        ouro = importar_pasta(con, contexto.diario, pasta / "ouro")
        if ouro:
            resultado["ouro"] = ouro
        from .mecanismo import classificar as _mecanismos  # R60 (C-24): o tipo «mecanismo» e as famílias da mesma lei
        resultado["mecanismo"] = _mecanismos(con, contexto.diario)
        from datetime import datetime as _dt
        from datetime import timezone as _tz

        from .vinculo_empresa import vincular  # C-20: o vínculo empresa–livro (só esfera privada e internacional)
        resultado["vinculo_empresa"] = vincular(con, contexto.diario, _dt.now(_tz.utc).isoformat(timespec="seconds"))
        from ..especial.pesquisa_empresas import importar_pasta as _empresas  # 18/11 (titular): a pesquisa das empresas e o ranking
        resultado["empresas"] = _empresas(con, contexto.diario, pasta / "empresas")   # 25/11: a pasta do nó (o ensaio não lê a da produção)
        hoje = date.today()
        triados = aplicar_triagem(con, contexto.diario)            # 30/10/2026: o que o Chrome sempre descarta não vai a ele
        saiu |= set(triados)
        resultado["triados"] = len(triados)
        r_lote = atualizar_lote_do_dia(con, pasta / "lotes", hoje, saiu, paginas=paginas_do_claude())   # 29/10/2026: depois da importação, sempre atualizado
        resultado.update(lote=r_lote["lote"], livros_no_lote=r_lote["livros"], partes=r_lote["partes"])
    finally:
        con.close()
    return [resultado]
