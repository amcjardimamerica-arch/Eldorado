"""O portão da missão das oportunidades (titular, 16/10/2026), com as regras aproveitadas do Eldorado0.

Cada achado passa por aqui antes de virar livro. O que não é oportunidade é barrado com o motivo (e contado, nunca
guardado como livro). Diferença de princípio em relação ao Eldorado0: nenhuma regra é pulada por erro. Se uma regra
quebrar, o erro sobe, e a Pertinência barra o achado com alarme (o Eldorado0 deixava o achado passar em silêncio).
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from . import regras_portao as R

SERVICO = re.compile(
    r"^\s*(?:obter|solicitar|emitir|consultar|agendar|renovar|requerer|acessar|pagar|cadastrar|atualizar|imprimir|verificar|declarar)\b", re.I
)


# 24/12/2026 (manutenção, R70): o motor do Diário guarda o começo de cada ato (`inicio`; no DOU, `resumo`), e o portão só lia o título, que
# ali quase sempre é genérico («EDITAL DE CHAMAMENTO PÚBLICO Nº 02/2026»). De 249 atos dos municípios, 167 eram resultado, rescisão, termo já
# firmado ou compra; o começo do ato diz isso com todas as letras
DIARIO_OFICIAL = re.compile(r"(?i)//(?:www\.)?in\.gov\.br/|queridodiario|/diariooficial/|sigpub|#ato-\d+$")
JA_DECIDIDO = re.compile(
    r"(?i)\btorna(?:m|-se)? p[úu]blic[oa]s? (?:o |a |os |as )?(?:extrato|resultado|homologa|rela[çc][ãa]o d[oa]s? (?:habilitad|selecionad|classificad))|"
    r"^.{0,160}\bresultado (?:final|preliminar|definitivo|parcial|complementar)\b|^.{0,120}\b(?:rescis[ãa]o a[oa]? |fica rescindid)|"
    r"\bsem chamamento p[úu]blico, por|^.{0,200}\b(?:que entre si (?:celebram|fazem|firmam)|que firmam o munic[íi]pio)\b")
ATO_FIRMADO = re.compile(r"(?i)^\W*(?:contrato\b|(?:termo de (?:fomento|colabora[çc][ãa]o|parceria)|acordo de coopera[çc][ãa]o)\s*(?:$|n\b|n[º°.o]|firmado|"
                         r"a ser celebrado|que entre si)|termo autorizativo|ratifica[çc][ãa]o\b|dispensa\b|despacho\b|parecer\b|adjudica[çc][ãa]o\b|"
                         r"aviso de (?:contrata[çc][ãa]o direta|anula[çc][ãa]o|homologa[çc][ãa]o|adjudica[çc][ãa]o)|pr[êe]mio-\d{3})")
COMPRA = re.compile(r"(?i)\bcredenciamento\b.{0,400}(?:pessoas? (?:f[íi]sicas?|jur[íi]dicas?)|empresas?\b|profissiona|prestador|presta[çc][ãa]o de servi|"
                    r"leiloeir|fornecedor|supermercado|institui[çc][õo]es financeiras|sa[úu]de|cl[íi]nic|laborat[óo]ri|m[ée]dic|ve[íi]culos)|"
                    r"g[êe]neros\b.{0,30}aliment|alimenta[çc][ãa]o escolar|\blicita(?:nte|[çc][ãa]o|t[óo]rio)|permiss[ãa]o de uso|"
                    r"processo seletivo simplificado|14\.133")
# o que faz de um ato desses uma chance para a associação: a parceria com entidade, o fomento à cultura, a doação de bens, os catadores
PARCERIA = re.compile(r"(?i)sociedade civil|\boscs?\b|sem fins (?:lucrativos|econ[ôo]micos)|13\.019|organiza[çc][õãa]\w* socia|terceiro setor|filantr[óo]pic|"
                      r"associa[çc]|entidades? (?:benefic|assist|privadas? sem)|catador|doa[çc][ãa]o|desfazimento|aldir blanc|\bpnab\b|14\.399|"
                      r"\bcultura(?:l|is)?\b")
CONTINUO = re.compile(r"(?i)\bcont[íi]nu[oa]s?\b|permanente|a qualquer (?:tempo|momento)")
DE_OUTRO_ESTADO = "município de outro estado (não capital)"
VIRADA_DIAS = 120                 # o ano só «passou» 120 dias depois da virada (a mesma folga do Espião, em pagina_passada.py)


def motivo(a: dict, hoje: str | None = None) -> str | None:
    """O motivo para NÃO aceitar o achado; None se for oportunidade."""
    hoje = hoje or date.today().isoformat()
    titulo = str(a.get("titulo") or a.get("nome") or "").strip()
    if len(titulo) < 6:
        return "sem título"
    item = {**a, "titulo": titulo}
    m = R.nao_e_oportunidade(item)
    if m:
        return m
    if R.municipal_fora_de_goias(item) and _publica(item):  # 26/10/2026 (titular): só as públicas; as privadas ficam
        return DE_OUTRO_ESTADO
    if SERVICO.search(titulo):  # 22/10/2026: carta de serviços não é oportunidade
        return "serviço público ao cidadão (carta de serviços) — não é oportunidade"
    url = f"{a.get('url') or a.get('link_divulgacao') or ''} {a.get('link_oficial') or ''}"
    if "pncp.gov.br" in url:
        m = R.veredito_por_titulo(titulo, str(a.get("url") or a.get("link_divulgacao") or ""), a.get("uf"), a.get("fim"))
        if m:
            return f"PNCP — {m}"
    fim = str(a.get("fim") or a.get("prazo_fim") or "")[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", fim) and fim < hoje:
        return f"prazo encerrado em {fim}"
    return None


def aberta(a: dict, hoje: str) -> bool:
    """O achado mostra uma inscrição que ainda vale: o prazo lido na página (ou dado pela fonte) por vencer, ou o fluxo contínuo."""
    prazos = [str(x.get("data")) for x in ((a.get("canivete") or {}).get("datas") or []) if x.get("prazo")]
    return max([str(a.get("fim") or ""), *prazos])[:10] >= hoje or bool(
        CONTINUO.search(f"{a.get('titulo') or ''} {a.get('inicio') or ''} {a.get('resumo') or ''}"))


def motivo_na_entrada(a: dict, hoje: str | None = None) -> str | None:
    """O que só o achado mostra: o começo do ato do Diário e o ano da edição. Não vale para o livro que já existe (a ficha dele tem o prazo
    e a leitura do Chrome), nem para a informação pedida para um livro."""
    if a.get("livro_id"):
        return None
    if m := R.ruido_novo_na_entrada(a):                 # 02/01/2027: só o achado novo; o livro que já está no sistema fica (titular)
        return m
    hoje = hoje or date.today().isoformat()
    titulo = str(a.get("titulo") or "").strip()
    inicio = a.get("inicio") or (a.get("resumo") if DIARIO_OFICIAL.search(str(a.get("link_divulgacao") or "")) else "")
    inicio = re.sub(r"\s+", " ", str(inicio or "")).strip()
    # sem o texto do ato, o título não decide sozinho contra a página: «TERMO DE FOMENTO Nº 002/2026», de Catalão, era um edital com inscrição aberta
    if (ATO_FIRMADO.search(titulo) and (inicio or not aberta(a, hoje))) or (inicio and JA_DECIDIDO.search(inicio)):
        return "ato de execução (resultado, rescisão ou termo já firmado) — não é edital aberto"
    ato = f"{titulo.split(' — ', 1)[-1]} {inicio}"          # o DOU põe a seção antes («Aviso de Licitação — …»): ela não diz o que é o ato
    if inicio and (m := COMPRA.search(ato)) and not PARCERIA.search(ato):
        return f"compra ou credenciamento de prestador ({m.group(0)[-40:].strip()}) — não é fomento a OSC"
    anos = [int(x) for x in re.findall(r"(?<!\d)(20[12]\d)(?!\d)", titulo)]
    virada = date.fromisoformat(hoje) - timedelta(days=VIRADA_DIAS)
    if anos and max(anos) < virada.year and str(a.get("publicado_em") or "")[:10] < virada.isoformat() and not aberta(a, hoje):
        return "edital de ano anterior, sem prazo vigente"
    return None


def _publica(item: dict) -> bool:
    """A oportunidade é pública? (a regra territorial vale só para as públicas: titular, 26/10/2026)"""
    from ..comandante.organizar import natureza

    texto = f"{item.get('orgao') or ''} {item.get('link_oficial') or ''} {item.get('url') or item.get('link_divulgacao') or ''} {item.get('titulo') or ''}"
    return natureza(texto, item.get("esfera")) == "PUB"
