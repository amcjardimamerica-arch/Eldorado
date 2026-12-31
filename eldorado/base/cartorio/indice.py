"""O índice: cria o livro ou vincula ao existente pela chave da missão; reconhece o mesmo edital em canais diferentes.

A semelhança do título (MinHash, datasketch) só vincula quando a UF é a mesma: programas diferentes de estados
diferentes nunca são unidos por engano. Unir dois livros existentes registra a união; nenhum é apagado.
"""
from __future__ import annotations

import re
import sqlite3
from functools import lru_cache
from typing import Any

from datasketch import MinHash, MinHashLSH

from ..missao.chave import chave as chave_sem_link
from ..missao.chave import normalizar
from ..nucleo.contratos import Achado, Missao
from ..nucleo.eventos import Diario, agora
from .identidade import _link, _numeros, generico, lugar_normal, quem_ficou, sem_codigo_de_pagina, titulo_normal
from .resgate import SEM_DADOS

LIMIAR = 0.8
FORA = "fora da esteira: "   # o prefixo do «como» para a chave de um livro excluído (o Cartório não cria livro)
LIDO_E_DESCARTADO = re.compile(r"(?i)an[áa]lise externa|pelo Claude|pelo Chrome|titular")   # quem excluiu leu a página (a exclusão da migração não leu)


def _leu_e_descartou(porque: str | None) -> bool:
    """Quem tirou o livro tinha lido a página? 25/12/2026: a regra automática dos «sem dados para o selo» assina «(regra da titular, 26/10/2026)» e
    passava por leitura. O anúncio novo, na mesma página, era recusado e apagado: em 60 dias, quatro programas reais (o Criança Esperança 2027, o
    PPCAAM 01/2026, a EDP e o BB Mãos Dadas) só voltaram por outro endereço."""
    return not (porque or "").startswith(SEM_DADOS) and bool(LIDO_E_DESCARTADO.search(porque or ""))


def _mesma_uf(a: str | None, b: str | None) -> bool:
    """UFs diferentes nunca se unem; a que falta não separa, nem a «BR» da fonte nacional, que não diz o estado (só com o mesmo título e o mesmo link)."""
    return not (a and b and a != b and "BR" not in (a, b))


def _edicao(link: str | None) -> str | None:
    """A edição do Diário do ato (`…pdf#ato-390` → `…pdf`)."""
    return re.sub(r"#ato-\d+$", "", _link(link)) if "#ato-" in (link or "") else None


_VAZIO = MinHash(num_perm=128)


@lru_cache(maxsize=65536)
def _minhash(texto: str) -> MinHash:
    """Semelhança pelas palavras do título normalizado (sem número do ato, ano e palavras vazias). 31/12/2026 (o teste de carga): só depende do
    título, e quatro etapas da passagem refaziam a de todos os livros; quem a recebe só a lê."""
    m = _VAZIO.copy()                             # as permutações são sempre as mesmas: sorteá-las de novo a cada título era metade da conta
    for p in set(normalizar(texto).split()) or {""}:
        m.update(p.encode())
    return m


class Indice:
    def __init__(self, biblioteca: sqlite3.Connection | None, missao: Missao, diario: Diario, missao_id: str = "oportunidades"):
        self.missao, self.diario, self.missao_id = missao, diario, missao_id
        self._por_chave: dict[str, str] = {}
        self._por_titulo_link: dict[tuple[str, str], tuple[str, str | None]] = {}   # o mesmo título e o mesmo link: (livro, UF)
        self._uf: dict[str, str | None] = {}
        self._lsh = MinHashLSH(threshold=LIMIAR, num_perm=128)
        self._fora: dict[str, tuple[str, str]] = {}                      # a chave de um livro excluído ou unido: (livro, situação)
        self._fora_link: dict[tuple[str, str], tuple[str, str]] = {}     # e o título com o link dele (24/12/2026)
        from .localizador import Fichario
        self._fichario = Fichario(biblioteca)                             # R69 (24/12/2026): o índice prazo · local · objeto · valor
        self._uniao: dict[str, str] = {}                                  # o livro unido → o livro que ficou
        self._por_edicao: dict[tuple[str, str], list[tuple[str, str, str]]] = {}   # (a edição do Diário, o nº do edital): [(livro, órgão, lugar)]
        if biblioteca is not None:
            for lid, t, lo, ld, uf in biblioteca.execute("SELECT id, titulo, link_oficial, link_divulgacao, uf FROM livro WHERE missao=? "
                                                         "AND situacao NOT IN ('excluido', 'unido')", (missao_id,)):
                for u in (lo, ld):
                    if u:
                        self._por_titulo_link.setdefault((titulo_normal(t), _link(u)), (lid, uf))
            for r in biblioteca.execute("SELECT id, chave, titulo, uf FROM livro WHERE missao=? AND situacao NOT IN ('excluido', 'unido')", (missao_id,)):
                self._lembrar(r[0], r[1], r[2] or "", r[3])
            for lid, t, orgao, lo, ld, lugar in biblioteca.execute(
                    "SELECT l.id, l.titulo, l.orgao, l.link_oficial, l.link_divulgacao, (SELECT json_extract(a.dados, '$.localidade') FROM achado a "
                    "WHERE a.livro_id = l.id AND json_valid(a.dados) ORDER BY a.rowid LIMIT 1) FROM livro l WHERE l.missao=? "
                    "AND l.situacao NOT IN ('excluido', 'unido') AND (l.link_oficial LIKE '%#ato-%' OR l.link_divulgacao LIKE '%#ato-%')", (missao_id,)):
                self._lembrar_edicao(lid, t, orgao, lugar, lo, ld)
            # 10/11/2026 (parecer da Sala, passo 2): as chaves dos livros EXCLUÍDOS e UNIDOS também são lembradas. O banco
            # exige a chave única entre TODOS os livros (UNIQUE (missao, chave)); o índice só olhava os vivos e criava de
            # novo o livro com a chave de um excluído: o livro.criado era recusado e os 11 eventos seguintes caíam em cascata
            # 24/12/2026 (R11, R22): a página que o Claude leu e descartou voltava como livro novo quando outra fonte a trazia com outro estado ou
            # órgão (a chave muda), e ocupava de novo a fila do Chrome; a do livro unido virava outro livro da mesma oportunidade
            for lid, ch, sit, t, lo, ld, porque in biblioteca.execute(
                    "SELECT id, chave, situacao, titulo, link_oficial, link_divulgacao, justificativa_exclusao FROM livro WHERE missao=? "
                    "AND situacao IN ('excluido', 'unido')", (missao_id,)):
                self._fora[ch] = (lid, sit)
                if sit == "unido" or generico(titulo_normal(t)) or _leu_e_descartou(porque):
                    for u in (lo, ld):
                        if u:
                            self._fora_link.setdefault((titulo_normal(t), _link(u)), (lid, sit))
            try:
                self._uniao = dict(biblioteca.execute("SELECT livro_unido, livro_que_fica FROM uniao ORDER BY em, rowid").fetchall())   # vale a última
            except sqlite3.Error:
                self._uniao = {}

    def _lembrar(self, livro: str, chave: str, titulo: str, uf: str | None) -> None:
        self._por_chave[chave] = livro
        self._uf[livro] = uf
        if titulo and livro not in self._lsh:
            self._lsh.insert(livro, _minhash(titulo))

    def _lembrar_edicao(self, livro: str, titulo: str | None, orgao: str | None, lugar: str | None, *links: str | None) -> None:
        for e in {_edicao(u) for u in links} - {None}:
            for n in _numeros(titulo):
                self._por_edicao.setdefault((e, n), []).append((livro, titulo_normal(orgao), lugar_normal(lugar)))

    def _da_mesma_edicao(self, titulo: str | None, orgao: str | None, lugar: str | None, *links: str | None) -> str | None:
        """O livro vivo que já guarda este edital: a mesma edição do Diário, o mesmo número, e o lugar e o órgão que não se contradigam (um deles, ao
        menos, dito nos dois). 25/12/2026: o aviso, o edital e os envelopes do 001/2026 de Alto Horizonte abriam dois livros. Só o número ou só o prazo
        não bastam: a UPA e a Central de Libras de Goiânia saíram na mesma edição, as duas com o nº 002/2026."""
        o, onde = titulo_normal(orgao), lugar_normal(lugar)
        achou = {lid for e in {_edicao(u) for u in links} - {None} for n in _numeros(titulo) for lid, o2, onde2 in self._por_edicao.get((e, n), ())
                 if (onde == onde2 or not (onde and onde2)) and (not (o and o2) or o.startswith(o2) or o2.startswith(o)) and ((onde and onde2) or (o and o2))}
        return next(iter(achou)) if len(achou) == 1 else None

    def _saiu_pelo_link(self, titulo: str, links: list[str], uf: str | None) -> tuple[str, str] | None:
        for u in links:
            livro, situacao = self._fora_link.get((titulo, u), (None, ""))
            if livro and (situacao == "excluido" or _mesma_uf(self._uf.get(quem_ficou(livro, self._uniao, self._uf)), uf)):
                return livro, situacao
        return None

    def resolver(self, achado: Achado) -> tuple[str, bool, str]:
        """Devolve (livro, novo?, como). Grava a criação e o vínculo como eventos."""
        d = achado.dados or {}
        chave = self.missao.chave(achado)
        t = titulo_normal(achado.titulo)
        links = [_link(u) for u in (achado.link_oficial, achado.link_divulgacao) if u] if achado.titulo else []
        livro, como = self._por_chave.get(chave), "mesma chave"
        if livro is None:                                             # a oportunidade que já tem livro agrega a ele (24/10/2026)
            for u in links:
                achou = self._por_titulo_link.get((t, u))
                # a UF do livro que a auditoria corrigiu difere da que a fonte repete: até 24/12/2026 a chave (sem o link) os ligava
                if achou and (_mesma_uf(achou[1], d.get("uf")) or achou[0] == self._por_chave.get(chave_sem_link(achado.titulo, d.get("orgao"), d.get("uf")))):
                    livro, como = achou[0], "a mesma oportunidade (o mesmo título e o mesmo link)"
                    break
        if livro is None and achado.titulo and not generico(t):       # R22: o título genérico não se parece com nada; só o link o liga
            for candidato in self._lsh.query(_minhash(achado.titulo)):
                if self._uf.get(candidato) and self._uf.get(candidato) == d.get("uf"):
                    livro, como = candidato, "mesmo edital em outro canal (título semelhante, mesma UF)"
                    break
        do_diario = (achado.titulo, d.get("orgao"), d.get("localidade"), achado.link_oficial, achado.link_divulgacao)
        if livro is None and (lid := self._da_mesma_edicao(*do_diario)):
            livro, como = lid, "o mesmo edital (a mesma edição do Diário, o mesmo número e o mesmo órgão ou lugar)"
        fora = self._fora.get(chave) or self._saiu_pelo_link(t, links, d.get("uf"))
        if livro is None and fora is None and achado.titulo and (existe := self._fichario.achar(achado)):   # R69
            livro, como = existe
        if livro is None and fora:                                    # 10/11/2026 (passo 2): a chave já tem livro, fora da esteira
            destino = quem_ficou(fora[0], self._uniao, self._uf)       # o unido: segue a união até o livro que ficou
            if fora[1] == "unido" and destino in self._uf:             # o livro que ficou está vivo: a informação vai a ele
                livro, como = destino, f"mesma chave do livro unido {fora[0]} (vai ao livro que ficou)"
            else:                                                       # o excluído não renasce: quem decide é o Cartório
                return destino if fora[1] == "unido" else fora[0], False, f"{FORA}{fora[1]}"
        novo = livro is None
        if novo:
            livro, como = f"L-{chave[:16]}", "livro novo"
            titulo = sem_codigo_de_pagina(achado.titulo) or achado.titulo      # 25/12/2026: a chave segue o título como veio (é a que o banco guarda)
            self.diario.emitir("livro.criado", "indice", {
                "id": livro, "missao": self.missao_id, "chave": chave, "titulo": titulo, "tema": d.get("tema") or d.get("area"),
                "orgao": d.get("orgao"), "uf": d.get("uf"), "link_divulgacao": achado.link_divulgacao, "link_oficial": achado.link_oficial,
                "estrela": "sem", "selo_livro": "sem", "informacoes_validadas": 0, "situacao": "em trabalho", "criado_em": agora(), "atualizado_em": agora()})
            self._lembrar(livro, chave, achado.titulo or "", d.get("uf"))
            self._fichario.lembrar(livro, achado)
            self._lembrar_edicao(livro, *do_diario)
            for u in links:
                self._por_titulo_link.setdefault((t, u), (livro, d.get("uf")))
        self.diario.emitir("livro.vinculado", "indice", {"achado_id": achado.id, "livro_id": livro})
        return livro, novo, como

    def unir(self, fica: str, unido: str, motivo: str) -> None:
        self.diario.emitir("livro.unido", "indice", {"livro_que_fica": fica, "livro_unido": unido, "em": agora(), "motivo": motivo})


def linha(con: sqlite3.Connection, sql: str, *args: Any) -> list[dict[str, Any]]:
    con.row_factory = sqlite3.Row
    return [dict(r) for r in con.execute(sql, args)]
