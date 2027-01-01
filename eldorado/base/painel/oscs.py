"""As organizações da sociedade civil de Goiás e os financiadores de projetos (R83, titular, 24/12/2026), na aba ao lado do
Ranking de empresas (R128, 31/12/2026: as duas no Farol, em Empresas e Entidades).

A origem são os arquivos de verificacao/oscs/ (o levantamento nas listas oficiais e nos sites); nenhum banco novo (R08). A lista
do site é compacta e a ficha de cada entidade só é baixada ao abrir. O financiador ligado a um motor é MEDIDO na configuração
dos motores a cada publicação, nunca copiado do levantamento (R20).

R93 (titular, 26/12/2026): a emenda parlamentar do ano, com o valor destinado, o empenhado e o pago (que nunca se somam), o recurso
declarado no ano, e os dados cadastrais completos, num arquivo à parte que só desce ao abrir a ficha.

R97 (titular, 27/12/2026): o histórico por ano, esfera e tipo de recurso, em cinco anos que avançam sozinhos, e o total recebido.

R101 (titular, 27/12/2026): cada recurso traz o objeto e a trilha (oscs_trilha.py), e a aba ganha os caminhos do dinheiro e o histórico dos editais."""
from __future__ import annotations

import gzip
import json
import re
import tomllib
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

PASTA = Path("verificacao") / "oscs"
MOTORES = Path(__file__).parents[2] / "motores" / "canal" / "config"
CHAVES_DE_ENDERECO = {"url", "urls", "enderecos"}
DE_TODOS = {"goias.gov.br", "gov.br", "sites.google.com", "docs.google.com", "instagram.com", "facebook.com", "linktr.ee"}
PUBLICO = ("cnpj", "nome", "razao", "municipio", "area", "natureza", "ano", "fontes", "pago", "site", "contato", "redes", "trajetoria",
           "trajetoria_fonte", "titulos", "projetos", "n_projetos", "recursos", "n_recursos", "apoiadores", "no_ano", "cadastro", "presidente",
           "declarado", "plano")
PAGAS = ("pago", "captado")
SEM_RECURSO = ("não acatada", "não contemplada", "suplente")   # a entidade concorreu ou foi indicada, mas não levou: nunca conta (R101)
CONTATO_PUBLICO = ("Processo", "Receita", "Transferegov")   # documento público (R93); outra página pública só com o endereço dela; o particular nunca
DO_CADASTRO = ("abertura", "situacao", "cnae", "bairro", "cep", "endereco", "filiais", "conferido")   # a ordem das colunas de oscs_cadastro.json
FORA_DE_GOIAS = "Fora de Goiás"   # R105: a entidade com sede em outro estado que recebeu emenda para Goiás; a cidade vai no endereço
DA_FICHA = ("contato", "presidente", "declarado", "plano", "planos_sei",
            "redes", "trajetoria", "trajetoria_fonte", "titulos", "projetos", "n_projetos", "recursos", "n_recursos", "apoiadores", "fontes")


# R100: só organização da sociedade civil, sem vínculo direto com o poder público; o indireto, como o da escola, entra
FORA_DO_RECORTE = re.compile(
    r"^(sindicato|sind\b|secretaria (municipal|estadual|de estado)|prefeitura (municipal|de )|fundo (municipal|estadual)|municipio d|camara municipal"
    r"|autarquia|conselho tutelar|conselho estadual|conselh[o0] municipal (dos direitos|de (educacao|saude|assistencia|desenvolvimento|cultura|turismo|meio))"
    r"|conselho regional d[aeo] (educacao|subsecretaria|coordenacao)|crece\b|subsecretaria|federacao.*\btrabalhador|(primeira )?central.*trabalhador"
    r"|federacao (da agricultura e pecuaria|do comercio|das industrias)|consorcio\b|condom[ií]nio|partido (d|social|liberal|verde|comunista|popular)"
    r"|comissao (provis|de formatura)|associacao d[aeo]s? (comissao de formatura|formandos)|formandos|turma de |ordem dos advogados)"
    r"|(coo?r?de?r?nacao|subsecretaria)( metropolitana)?( regional)?( metropolitana)? d[aeo] educacao|entidades sindicais|fundo de pensao")


def fora_do_recorte(e: dict[str, Any]) -> bool:
    """Órgão público, sindicato, ou o que não é organização da sociedade civil (condomínio, partido, comissão de formatura, consórcio)."""
    nome = unicodedata.normalize("NFD", str(e.get("razao") or e.get("nome") or "")).encode("ascii", "ignore").decode().lower()
    return str(e.get("natureza") or "").startswith("entidade sindical") or bool(FORA_DO_RECORTE.search(nome))


def _host(url: str | None) -> str:
    return (urlsplit(str(url or "")).hostname or "").lower().removeprefix("www.")


def _ler(pasta: Path, prefixo: str) -> dict[str, Any]:
    """O levantamento mais recente (o nome termina na data)."""
    for f in sorted(pasta.glob(prefixo + "-20*.json*"), reverse=True):
        bruto = f.read_bytes()
        return json.loads(gzip.decompress(bruto) if f.suffix == ".gz" else bruto)
    return {}


def fontes_dos_motores(config: Path = MOTORES) -> dict[str, list[tuple[str, str]]]:
    """domínio -> [(motor, endereço)] do que os motores leem hoje."""
    saida: dict[str, list[tuple[str, str]]] = {}

    def anda(v: Any, chave: str, motor: str) -> None:
        if isinstance(v, dict):
            for k, x in v.items():
                anda(x, k, motor)
        elif isinstance(v, list):
            for x in v:
                anda(x, chave, motor)
        elif chave in CHAVES_DE_ENDERECO and str(v).startswith("http"):
            saida.setdefault(_host(v), []).append((motor, str(v)))

    for f in sorted(config.glob("*.toml")):
        t = tomllib.loads(f.read_text(encoding="utf-8"))
        anda(t, "", (t.get("motor") or {}).get("nome") or f.stem)
    return saida


def motores_do_financiador(x: dict[str, Any], fontes: dict[str, list[tuple[str, str]]]) -> list[str]:
    """Os motores que leem o site do financiador; nos domínios de muitos donos, só o mesmo endereço."""
    achou = set()
    for u in (x.get("pagina_editais"), x.get("site")):
        h = _host(u)
        achou |= {m for m, e in fontes.get(h, []) if h not in DE_TODOS or e.rstrip("/") == str(u).rstrip("/")}
    return sorted(achou)


def _do_ano(e: dict[str, Any], ano: int, autores: dict[str, int]) -> list[Any]:
    """[emenda do ano, recurso do ano, contato público (1 telefone, 2 e-mail, mais 4 se tudo a conferir), último ano com emenda paga]: o que a linha mostra."""
    x, c = e.get("no_ano") or {}, e.get("contato") or {}
    if y := e.get("declarado"):
        c = {**c, **{k: [*(c.get(k) or []), *(y.get(k) or [])] for k in ("telefones", "emails")}}
    em, vals = x.get("emenda") or {}, {*(c.get("telefones") or []), *(c.get("emails") or [])}
    pagas = [r.get("ano") or 0 for r in e.get("recursos") or [] if r.get("tipo") == "emenda" and r["situacao"] in PAGAS]
    quem = [autores.setdefault(a, len(autores)) for a in em.get("autores") or []]
    return [[em["destinado"], em["empenhado"], em["pago"], quem, em["n"], em["esferas"]] if em.get("n") else 0,
            [x.get("pago") or 0, x["n"]] if x.get("n") else 0,
            (1 if c.get("telefones") else 0) + (2 if c.get("emails") else 0) + (4 if vals and not vals - set(c.get("conferir") or []) else 0),
            max(pagas, default=0)]


def _parlamentares(rec: list[dict[str, Any]], autores: dict[str, int]) -> list[list[int]]:
    """[ano, parlamentar] de cada emenda, de todos os anos: o filtro da tela (R99)."""
    return sorted({(r.get("ano") or 0, autores.setdefault(r["autor"], len(autores))) for r in rec
                   if r.get("tipo") == "emenda" and r.get("autor") and not (r.get("dup") or r.get("conf")) and r["situacao"] not in SEM_RECURSO}, reverse=True)  # type: ignore[arg-type]


def recebido(r: dict[str, Any]) -> float:
    """O dinheiro que a fonte mostra pago; o indicado, o empenhado e o publicado sem pagamento valem zero."""
    return float((r.get("pago") or 0) if r.get("tipo") == "emenda" else (r.get("valor") or 0) if r["situacao"] in PAGAS else 0)


def historico(e: dict[str, Any]) -> list[list[Any]]:
    """[ano (0 = sem ano na fonte), esfera (m, e, f ou vazio), é emenda, recebido, registros sem pagamento], do mais novo ao mais antigo. O registro
    marcado `dup` é o mesmo dinheiro visto em outra lista: nunca se soma."""
    g: dict[tuple[int, str, int], list[float]] = {}
    for r in e.get("recursos") or []:
        if r.get("dup") or r.get("conf") or r["situacao"] in SEM_RECURSO:   # conf (R102): ligada à entidade só pelo nome, a conferir
            continue
        x = g.setdefault((r.get("ano") or 0, str(r.get("esfera") or "")[:1], int(r.get("tipo") == "emenda")), [0, 0])
        x[0] += recebido(r)
        x[1] += not recebido(r)
    return [[*k, round(v[0]), int(v[1])] for k, v in sorted(g.items(), reverse=True)]


def anos_dos_botoes(hist: list[list[list[Any]]], ano: int, quantos: int = 5) -> list[int]:
    """Os cinco anos mais recentes, terminando no mais novo que tiver recurso: entrando 2027, a janela anda sozinha."""
    fim = max([ano, *(x[0] for h in hist for x in h if x[0] <= ano + 1)])
    return list(range(fim - quantos + 1, fim + 1))


def _letras(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalnum())


def grafia_dos_municipios(arquivo: Path = Path("config/missao/territorio_goias.json")) -> dict[str, str]:
    """R102 (28/12/2026): o mesmo município com e sem acento é um só, com o nome do IBGE."""
    return {_letras(m): m for m in json.loads(arquivo.read_text(encoding="utf-8"))["municipios"]} if arquivo.is_file() else {}


def montar(raiz: Path = Path("."), config: Path = MOTORES) -> dict[str, Any]:
    from . import oscs_biblioteca as biblioteca  # R106: os planos de trabalho inteiros e o que eles ensinam
    from . import oscs_emendas as emendas  # R105: o destino na lei, as mudanças e o processo de cada emenda
    from . import oscs_entidade_emendas as emendas_entidade
    from . import oscs_guarda as guarda  # R122: conta, Pix, CPF, RG e moradia nunca saem; sobrando um, a publicação para
    from . import oscs_parlamentares as parlamentares
    from . import oscs_processos as pecas  # R110: o que já se tem de cada processo de aprovação e o que falta
    from . import oscs_sei as sei  # R120: o que a entidade declarou no plano de trabalho entregue à Prefeitura de Goiânia
    from . import oscs_trilha as trilha
    from .oscs_novos import ler_novos, refazer, somar  # R98: o que entrou depois do levantamento, lido pelo próprio Eldorado
    novos, t = ler_novos(raiz), trilha.ler(raiz)
    d, f = somar(_ler(raiz / PASTA, "oscs-go"), novos), _ler(raiz / PASTA, "financiadores")
    if t.get("instrumentos"):
        refazer(d, trilha.incluir(d, t))
        trilha.trilhar(d, t)
    liga, outros = emendas.ligar(emendas.ler(raiz)), novos.get("para_outros") or []
    lido_em = max([str(d.get("levantado_em") or ""), *(x["em"] for x in (novos.get("leituras") or {}).values())]) or None
    ents, ibge = d.get("entidades") or [], grafia_dos_municipios()
    for e in ents:
        e["municipio"] = ibge.get(_letras(e["municipio"]), e["municipio"])
    sei.completar_fichas(ents, sei.ler(raiz))
    areas = [a for a, _ in Counter(e["area"] for e in ents).most_common()]
    muns = sorted({e["municipio"] for e in ents})
    nats = sorted({e.get("natureza") or "" for e in ents})
    ia, im, na = ({x: i for i, x in enumerate(v)} for v in (areas, muns, nats))
    ano = int(d.get("ano_ref") or str(d.get("levantado_em") or "0")[:4])
    linhas, fichas, cadastro = [], {}, {}
    autores: dict[str, int] = {}
    for e in ents:
        ficha = {k: e[k] for k in DA_FICHA if e.get(k)}
        if ficha.get("recursos"):
            ficha["recursos"] = [{**{k: v for k, v in r.items() if k != "chaves"},
                                  **({"em": x} if (x := liga(r)) else {})} for r in ficha["recursos"]]
        if set(ficha) - {"fontes"}:
            fichas[e["cnpj"]] = ficha
        s = e.get("site") or {}
        rec = e.get("recursos") or []
        linhas.append([e["cnpj"], e["nome"], e["razao"] if e["razao"].lower() != e["nome"].lower() else "", im[e["municipio"]], ia[e["area"]],
                       na[e.get("natureza") or ""], e.get("ano") or "", e.get("pago") or 0, e.get("n_recursos") or 0, e.get("n_projetos") or 0,
                       s.get("url") or "", 1 if s.get("lido") and s.get("confere") != "não confirmado" else 0,
                       max((r.get("ano") or 0 for r in rec if r["situacao"] in ("pago", "captado")), default=0),   # o último ano PAGO
                       sorted({r["tipo"] for r in rec if r.get("tipo")}), len(e.get("apoiadores") or []), *_do_ano(e, ano, autores),
                       historico(e), _parlamentares(rec, autores)])
        if e.get("cadastro"):
            cadastro[e["cnpj"]] = [e["cadastro"].get(k) or "" for k in DO_CADASTRO]
    anos = anos_dos_botoes([x[19] for x in linhas], ano)       # na linha, os cinco mais novos; no filtro, todos desde 2020 (R102)
    motores = fontes_dos_motores(config)
    fin = [{**{k: v for k, v in x.items() if v not in (None, "", [], {})}, "motores": motores_do_financiador(x, motores)} for x in f.get("financiadores") or []]
    saida = {
        "oscs_goias.json": {"levantado_em": lido_em, "regra": d.get("regra"), "fontes": d.get("fontes") or [],
                            "total": len(linhas), "areas": areas, "municipios": muns, "naturezas": nats, "ano": ano,
                            "anos": anos, "filtro": list(range(min(parlamentares.DESDE, anos[0]), anos[-1] + 1)),
                            "cobertura": d.get("cobertura") or [], "autores": list(autores),
                            "linhas": linhas,
                            "contagem": {"com_site": sum(bool(x[10]) for x in linhas), "com_recurso": sum(x[8] > 0 for x in linhas),
                                         "com_valor_pago": sum(x[7] > 0 for x in linhas), "com_projeto": sum(x[9] > 0 for x in linhas),
                                         "emenda_paga": sum(bool(x[15]) and x[15][2] > 0 for x in linhas), "emenda_no_ano": sum(bool(x[15]) for x in linhas),
                                         "valor_emenda_pago": sum(x[15][2] for x in linhas if x[15]), "recurso_no_ano": sum(bool(x[16]) for x in linhas)}},
        "oscs_fichas.json": fichas,
        "oscs_cadastro.json": {"campos": list(DO_CADASTRO), "itens": cadastro},
        **trilha.publicar(d, t),
        **parlamentares.publicar(d, raiz, outros),
        **emendas.publicar(d, raiz, outros),
        **biblioteca.publicar(biblioteca.ler(raiz), emendas.ler(raiz), {e["cnpj"]: e["area"] for e in ents}, ano),
        "financiadores.json": {"levantado_em": f.get("levantado_em"), "total": len(fin), "com_motor": sum(bool(x["motores"]) for x in fin), "itens": fin},
    }
    saida.update(pecas.completar(saida, raiz))
    # R137: as emendas de cada entidade num arquivo só, para o Farol achar a da associação sem perguntar o CNPJ dela a ninguém
    saida["oscs_entidade_emendas.json"] = emendas_entidade.por_entidade(saida["oscs_fichas.json"], {e["cnpj"]: e["razao"] for e in ents}, lido_em)
    saida = guarda.limpar_tudo(saida)
    guarda.conferir(saida)
    return saida


def so_publico(dados: dict[str, Any]) -> list[str]:
    """O que não pode ir ao repositório público: campo fora da lista, ou contato que não veio do site da própria entidade."""
    faltas = []
    for e in dados.get("entidades") or []:
        if fora_do_recorte(e):
            faltas.append(f"{e['cnpj']}: não é organização da sociedade civil")
        if set(e) - set(PUBLICO):
            faltas.append(f"{e['cnpj']}: {sorted(set(e) - set(PUBLICO))}")
        c = e.get("contato") or {}
        oficial = str(c.get("fonte") or "").startswith(CONTATO_PUBLICO) or (c.get("fonte") and _host(c.get("pagina")))
        if c and not (e.get("site") or {}).get("lido") and not oficial:
            faltas.append(f"{e['cnpj']}: contato sem o site da entidade lido nem fonte oficial")
        # R100: o que o documento público da emenda declara vai à ficha, celular incluído, com o processo; CPF, RG, conta bancária e moradia nunca
        for k in ("declarado", "plano"):
            x = e.get(k) or {}
            if x and not (x.get("documento") and (x.get("processo") or x.get("data"))):
                faltas.append(f"{e['cnpj']}: {k} sem o documento de onde veio")
            rotulos = " ".join([*x, *(str(c[0]) for c in x.get("campos") or [])]).lower()
            if re.search(r"\b(cpf|rg|identidade|ag[êe]ncia|conta (corrente|banc[áa]ria))\b", rotulos):
                faltas.append(f"{e['cnpj']}: {k} com dado pessoal ou bancário")
            if re.search(r"\b(casa|apto?|apartamento|fundos)\b", str(x.get("endereco") or "").lower()):
                faltas.append(f"{e['cnpj']}: {k} com endereço de moradia")
        if set(e.get("presidente") or {}) - {"nome", "cargo", "origem", "ano", "data", "processo", "receita"}:
            faltas.append(f"{e['cnpj']}: dado do presidente além do nome e da origem")
        if any(re.search(r"\(\d\d\) 9\d{4}", str(t)) for k in ("telefones", "whatsapp") for t in c.get(k) or []) and not (e.get("site") or {}).get("lido"):
            faltas.append(f"{e['cnpj']}: celular sem o site da entidade nem o documento da emenda")
        if re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", json.dumps(e, ensure_ascii=False)):
            faltas.append(f"{e['cnpj']}: CPF")
    return faltas
