"""O Cartório (titular, 22/10/2026): o ORGANIZADOR. Ele não busca nada: é onde o livro recebe informação nova, é
certificado e classificado (o selo do livro, pelo histórico; a estrela, pela oportunidade aberta) e fica na fase em
que está. Quem age é a rede neural, que aciona o motor da oportunidade ou o Interceptador.

As 5 fases: 1 recepção (liga a informação a um livro); 2 certificação (certifica e classifica); 3 preparação (o pedido
do que falta, para a rede neural); 4 validação (valida a informação adicional e atualiza); 5 análise externa (o Claude no
Chrome, que pode dispensar um item, com o aprendizado). Com todas as informações (estrela de ouro), na fase 2 ou 4,
o livro vai ao Farol, a segunda metade do sistema.

"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import msgspec
import zstandard

from ..missao import itens as I
from ..nucleo.contratos import Achado, Missao
from ..nucleo.correcoes import identidade_da_certidao
from ..nucleo.eventos import Diario, agora
from ..nucleo.registro import instanciar
from . import auditoria, edicao, origem, resgate, selos
from .certificacao import Certificacao, Pagina, endereco_da_pagina
from .indice import FORA, Indice
from .passaporte import SITUACAO, Passaporte

_dz = zstandard.ZstdDecompressor()


SEM_ORIGEM = "os 12 itens, mas a origem não confirmada no site oficial (sem ouro, R10)"


def _sha(a: Achado) -> str | None:
    """A assinatura do documento do achado, onde quer que o motor a tenha posto."""
    return (a.dados or {}).get("documento_sha256") or a.documento_sha256 or (a.documento or {}).get("sha256")


class Cartorio:
    def __init__(self, biblioteca: sqlite3.Connection | None, missao: Missao, diario: Diario, ano_atual: int | None = None):
        self.con, self.diario = biblioteca, diario
        self.indice = Indice(biblioteca, missao, diario)
        self.passaporte = Passaporte(biblioteca, diario)
        self.certificacao = Certificacao(diario)
        self.ano = ano_atual or datetime.now(timezone.utc).year
        # o que esta passagem já fez com cada livro: o banco só o mostra na próxima, e dois achados do mesmo livro podem vir juntos. 25/12/2026: o
        # segundo não via o prazo nem o selo do primeiro; tirava do arquivo o livro que acabara de encerrar e gravava por cima o selo de antes
        self._certas: dict[str, dict[str, dict[str, Any]]] = {}       # as certidões
        self._selos: dict[str, str] = vars(diario).setdefault("selos_da_passagem", {})
        self._aberta: dict[str, dict[str, Any]] = {}                  # a ficha da edição nova que o livro abriu
        self._voltaram: set[str] = set()                              # os que voltaram da exclusão com um achado
        self._dela = auditoria.da_titular(biblioteca) if biblioteca is not None else set()      # os que a titular arquivou

    def _do_motor(self, livro: str, a: Achado, resolvidos: set[str], sha: str | None, enderecos: list[str]) -> dict[str, dict]:
        """Os itens que o motor extraiu com as suas próprias regras (com o valor, o trecho e a página)."""
        novas: dict[str, dict] = {}
        for item, x in ((a.dados or {}).get("itens") or {}).items():
            # 24/12/2026: a mesma régua da auditoria, na entrada: a certidão sem o dado («Resultado» = «Resultado», «Não informado»)
            # era gravada como prova e contestada depois (20% das que vieram por aqui desde novembro)
            if item in resolvidos or item not in I.DOZE or auditoria.conferir_certidao(item, str(x.get("valor") or "")):
                continue
            novas[item] = self._certificar(livro, item, x, sha, enderecos)
        return novas

    def _certificar(self, livro: str, item: str, x: dict[str, Any], sha: str | None, enderecos: list[str]) -> dict[str, Any]:
        # 24/12/2026 (R62): 39% das certidões de dezembro não diziam de que documento saíram; o gravador recusa a assinatura não registrada
        registrado = sha and self.con is not None and self.con.execute("SELECT 1 FROM documento WHERE sha256=?", (sha,)).fetchone()
        c = {"livro_id": livro, "item": item, "valor": str(x["valor"])[:300], "trecho": str(x.get("trecho") or "")[:500], "pagina": x.get("pagina"),
             "fase": "certificacao", "situacao": "comprovado", "em": agora(), **({"documento_sha256": sha} if registrado else {}),
             **endereco_da_pagina(enderecos, x.get("pagina"))}
        self.diario.emitir("certidao.gravada", "cartorio", c)
        return c

    def _abrir_edicao(self, livro: str, nova: dict[str, Any], sha: str | None, enderecos: list[str]) -> None:
        """25/12/2026 (R13, R25): a edição nova entra no livro que esperava por ela. As certidões do que muda a cada edição ficam como as da
        passada; o prazo que a provou é a primeira da nova; o link confirmado era o da outra; e as buscas recomeçam (R26)."""
        for numero in nova["certidoes"]:
            self.diario.emitir("certidao.contestada", "cartorio", {**identidade_da_certidao(self.con, numero), "situacao": edicao.PASSADA})
        if nova["titulo"]:
            self.diario.emitir("livro.titulo", "cartorio", {"id": livro, "titulo": nova["titulo"], "atualizado_em": agora()})
        self.diario.emitir("livro.datas", "cartorio", {"livro_id": livro, "inscricao_inicio": None, "inscricao_fim": nova["fim"].isoformat(),
                                                       "situacao_prazo": "aberta"})
        self.diario.emitir("livro.base", "cartorio", {"livro_id": livro, "base_tentativas": 0, "base_ultima": None})
        self._certas[livro] = {k: c for k, c in self._certas.get(livro, {}).items() if k not in edicao.ITENS} | {
            "Prazo de inscrição": self._certificar(livro, "Prazo de inscrição", nova["prazo"], sha, enderecos)}
        self._aberta[livro] = {"titulo": nova["titulo"] or nova["titulo_anterior"], "link_oficial": None}

    def _reabre(self, livro: str, a: Achado) -> bool:
        """25/12/2026: o livro que saiu só por falta de dados volta com o achado que traz a inscrição aberta (`resgate.reabre`), e segue a linha
        como qualquer outro. Os outros achados dele que vierem nesta passagem já o encontram de volta."""
        if livro not in self._voltaram:
            if not resgate.reabre(self.con, livro, a, date.today(), self._paginas(_sha(a))):
                return False
            fase = self.passaporte.fase(livro) or "recepcao"
            self.diario.emitir("relatorio.etapa", "cartorio", {"livro_id": livro, "fase": fase, "em": agora(), "analise": "interna", "aprendeu": None,
                                                               "gerou": f"o livro voltou ao sistema: {a.motor} trouxe a inscrição aberta", "faltou": None})
            self.diario.emitir("livro.situacao", "cartorio", {"id": livro, "situacao": SITUACAO.get(fase, "em trabalho"), "atualizado_em": agora()})
            self._voltaram.add(livro)
        self.diario.emitir("livro.vinculado", "cartorio", {"achado_id": a.id, "livro_id": livro})
        return True

    def _paginas(self, sha256: str | None) -> list[Pagina]:
        if not sha256 or self.con is None:
            return []
        r = self.con.execute("SELECT id FROM documento WHERE sha256=?", (sha256,)).fetchone()
        if not r:
            return []
        # N-02 (25/11/2026): a página leva a ASSINATURA do documento (vale em qualquer banco), não o número do banco
        return [Pagina(sha256, n, _dz.decompress(t).decode("utf-8")) for n, t in
                self.con.execute("SELECT numero, texto_zstd FROM pagina WHERE documento_id=? ORDER BY numero", (r[0],))]

    def _certidoes(self, livro: str) -> dict[str, dict]:
        certs: dict[str, dict] = {}
        if self.con is not None:
            self.con.row_factory = sqlite3.Row
            certs = I.melhor([dict(c) for c in self.con.execute(
                "SELECT * FROM certidao WHERE livro_id=? AND situacao IN ('comprovado','dispensado')", (livro,))])
        if livro in self._aberta:
            certs = {k: c for k, c in certs.items() if k not in edicao.ITENS}
        return certs | self._certas.get(livro, {})

    def _edicoes(self, livro: str, atual: Achado | None) -> list[selos.Edicao]:
        anos: dict[int, selos.Edicao] = {}
        linhas: list[tuple[str | None, str | None, str | None]] = []
        if self.con is not None:
            linhas = [tuple(r) for r in self.con.execute("SELECT publicado_em, encontrado_em, link_oficial FROM achado WHERE livro_id=?", (livro,))]
        if atual is not None:
            linhas.append((atual.publicado_em, atual.encontrado_em, atual.link_oficial))
        orgao_livro = self._livro(livro, atual).get("orgao") or ""
        for pub, enc, oficial in linhas:
            data = pub or enc
            if data and str(data)[:4].isdigit():
                ano = int(str(data)[:4])
                e = selos.Edicao(ano, bool(oficial and origem.evidencia(oficial, orgao_livro)), bool(pub))   # a origem confirmada pela evidência
                anos[ano] = max(anos.get(ano, e), e, key=lambda x: (x.pagina_oficial, x.data))
        return list(anos.values())

    def _origem_confirmada(self, livro: str) -> bool:
        """O link original da oportunidade está confirmado no livro (a origem decidida por livro)?"""
        if self.con is None or livro in self._aberta:
            return False
        r = self.con.execute("SELECT origem FROM livro_dados WHERE livro_id = ?", (livro,)).fetchone()
        return bool(r and r[0] == origem.CONFIRMADO)

    def _origem(self, livro: str, a: Achado) -> str | None:
        """A divulgação sempre; o link de origem candidato (a busca cega do motor) sem nunca trocar um confirmado; e a origem
        do livro decidida com a evidência do próprio livro (titular, 23/10/2026). Devolve o link confirmado, se houver."""
        atual_link, atual_origem, validado = None, None, False
        if self.con is not None:
            r = self.con.execute("SELECT l.link_oficial, d.origem, d.livro_id FROM livro l LEFT JOIN livro_dados d ON d.livro_id = l.id WHERE l.id = ?",
                                 (livro,)).fetchone()
            if r:
                atual_link, atual_origem, validado = r[0], r[1], r[2] is not None
        aberta = self._aberta.get(livro)
        if aberta:
            atual_link, atual_origem = aberta["link_oficial"], None
        link = atual_link if (atual_origem == origem.CONFIRMADO and atual_link) else (a.link_oficial or atual_link)
        if aberta:
            aberta["link_oficial"] = link
        self.diario.emitir("livro.links", "cartorio", {"id": livro, "link_divulgacao": a.link_divulgacao, "link_oficial": link, "atualizado_em": agora()})
        certs = self._certidoes(livro)
        orgao = (certs.get("Órgão / financiador") or {}).get("valor") or self._livro(livro, a).get("orgao") or (a.dados or {}).get("orgao")
        cls, motivo = origem.classificar(link, orgao, (a.dados or {}).get("localidade"),
                                         confirmado_antes=(atual_origem == origem.CONFIRMADO and link == atual_link))
        if validado:                                                # no livro novo, a validação (auditoria) registra a origem no mesmo ciclo
            self.diario.emitir("livro.origem", "cartorio", {"livro_id": livro, "origem": cls, "origem_motivo": motivo[:300]})
        return link if cls == origem.CONFIRMADO else None

    def _divulgacao(self, livro: str) -> str | None:
        r = self.con.execute("SELECT link_divulgacao FROM livro WHERE id = ?", (livro,)).fetchone() if self.con is not None else None
        return r[0] if r else None

    def _livro(self, livro: str, a: Achado | None) -> dict[str, Any]:
        r = None
        if self.con is not None:
            self.con.row_factory = sqlite3.Row
            r = self.con.execute("SELECT titulo, orgao, uf, link_oficial, selo_livro FROM livro WHERE id=?", (livro,)).fetchone()
        publicado = max([x for x in (self._publicado(livro), getattr(a, "publicado_em", None) if a is not None else None) if x], default=None)
        selo = self._selos.get(livro)
        if r:
            # 14/12/2026 (P1): a data do documento, para o ano da data sem ano
            return {**dict(r), **self._aberta.get(livro, {}), "publicado_em": publicado, "selo_livro": selo or r["selo_livro"]}
        if a is None:
            return {"titulo": None, "orgao": None, "uf": None, "link_oficial": None, "selo_livro": selo}
        return {"titulo": a.titulo, "orgao": (a.dados or {}).get("orgao"), "uf": (a.dados or {}).get("uf"), "link_oficial": a.link_oficial, "selo_livro": selo,
                "publicado_em": publicado}

    def _publicado(self, livro: str) -> str | None:
        """A data de publicação mais recente dos achados do livro (a data do documento, quando a fonte a informa)."""
        if self.con is None:
            return None
        try:
            r = self.con.execute("SELECT MAX(publicado_em) FROM achado WHERE livro_id = ? AND publicado_em IS NOT NULL AND publicado_em <> ''",
                                 (livro,)).fetchone()
        except sqlite3.Error:
            return None
        return r[0] if r else None

    def _decidido(self, livro: str, desde: str | None) -> bool:
        """A régua da edição nova (`prazo_da_fonte.fechado_por_decisao`): fora do perfil pela leitura do Claude, ou achado de antes dela."""
        from .prazo_da_fonte import fechado_por_decisao
        try:
            return self.con is not None and fechado_por_decisao(self.con, livro, desde)
        except sqlite3.Error:                                  # o banco sem a tabela (os ensaios)
            return False

    def processar(self, achados: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """A linha de produção: a informação recebida passa pelas etapas na ordem, sem pular nenhuma; cada etapa
        concluída deixa o seu relatório no livro. O Cartório valida e armazena; não busca e não decide quem age."""
        saida = []
        for bruto in achados:
            a = msgspec.convert({k: v for k, v in bruto.items() if not k.startswith("_")}, Achado)
            # ETAPA 1 · recepção: liga a informação a um livro (a pedida pela rede para um livro vai direto a ele)
            pedido = (a.dados or {}).get("livro_id")
            if pedido and self.passaporte.fase(pedido) is not None:
                livro, novo, como = pedido, False, bruto.get("_como") or f"informação adicional pedida pela rede ({a.motor})"
                self.diario.emitir("livro.vinculado", "cartorio", {"achado_id": a.id, "livro_id": livro})
            else:
                livro, novo, como = self.indice.resolver(a)
                if como.startswith(FORA) and self._reabre(livro, a):
                    como = "a inscrição está aberta na fonte, e o livro tinha saído só por falta de dados"
                elif como.startswith(FORA):                              # 10/11/2026 (parecer, passo 2): a chave é de um livro excluído
                    self.diario.emitir("achado.descartado", "cartorio", {
                        "id": a.id, "motor": a.motor, "encontrado_em": a.encontrado_em, "decisao": "pendente", "link": a.link_divulgacao,
                        "motivo": f"a chave é do livro {livro} ({como[len(FORA):]}): não se cria outro livro com a mesma chave",
                        "descartado_em": agora()})
                    saida.append({"achado": a.id, "livro_excluido": livro, "descartado": "chave de livro excluído"})
                    continue
            fase = self.passaporte.fase(livro)
            if livro in self._dela:        # 25/12/2026 (titular, 27/10 e 05/11): todo achado tirava do arquivo o livro que ela arquivou; só fica ligado
                saida.append({"livro": livro, "novo": False, "como": auditoria.A_TITULAR_ARQUIVOU, "etapa": fase,
                              "_linhagem": {"livro": livro, "achado": a.id}})
                continue
            # 23/12/2026: a página que a volta aos sites oficiais trouxe a um livro arquivado (a possível próxima edição)
            da_volta = fase == "arquivo" and (a.dados or {}).get("origem") == "mapa do site original"
            antes = I.faltando({k: v for k, v in self._certidoes(livro).items() if I.resolvido(v)})
            sha = _sha(a)
            enderecos = (a.documento or {}).get("enderecos") or []
            nova = edicao.nova(self.con, livro, a, date.today(), self._paginas(sha)) if fase == "arquivo" else None
            # 01/01/2027: o achado que não é de outra edição não desfaz a leitura do Claude. O motor que já pesquisava o livro entregava a página
            # depois do «arquivar», e o livro voltava à linha: bolsas só para universidades de Sergipe foram ao Farol com ouro 5 minutos depois
            if fase == "arquivo" and not nova and self._decidido(livro, a.encontrado_em):
                saida.append({"livro": livro, "novo": False, "como": auditoria.O_CLAUDE_DECIDIU, "etapa": fase,
                              "_linhagem": {"livro": livro, "achado": a.id}})
                continue
            if fase in (None, "arquivo"):                          # livro novo, ou nova oportunidade de um livro arquivado
                porque = "livro novo" if fase is None else edicao.motivo(nova) if nova else "nova oportunidade para o livro arquivado"
                recebida = f"nova oportunidade recebida de {a.motor}: {a.titulo[:120]}" + (edicao.ficha_da_anterior(nova, livro) if nova else "")
                self.passaporte.mover(livro, "recepcao", porque, {"gerou": recebida} if fase else None)
                fase = "recepcao"
            if nova:
                self._abrir_edicao(livro, nova, sha, enderecos)
            if fase == "recepcao":
                self.passaporte.mover(livro, "certificacao", "etapa 2: certificar e classificar",
                                      {"gerou": f"informação de {a.motor} ligada ao livro ({como})",
                                       "faltou": None if a.link_oficial else "a origem (só a divulgação): a rede aprofunda"})
                fase = "certificacao"
            validar_depois = fase if fase in ("preparacao", "analise externa") else None
            # 26/10/2026 (o vai e volta: 1.288 idas e 1.264 voltas por semana): o livro só vai à validação se a informação
            # trouxer item novo ou o prazo encerrar; a informação repetida (o motor que relê a mesma fonte) não o move
            divulgacao_antes = self._divulgacao(livro) if da_volta else None
            oficial = self._origem(livro, a)
            for lei in (a.dados or {}).get("leis") or []:                # a legislação que rege o programa
                if self.con is not None and self.con.execute("SELECT 1 FROM lei WHERE id=?", (lei,)).fetchone() is None:
                    self.diario.emitir("alarme.aberto", "cartorio", {"gravidade": "baixa", "modulo": a.motor, "aberto_em": agora(),
                                                                     "mensagem": f"lei {lei} citada pelo motor não está na Biblioteca"})
                    continue
                self.diario.emitir("livro.legislacao", "cartorio", {"livro_id": livro, "lei_id": lei, "papel": "rege o programa", "em": agora()})
            # ETAPA 2 (ou 4) · certificar e classificar: a estrela é da oportunidade aberta; o selo do livro, do histórico
            certidoes = self._certidoes(livro)
            resolvidos = {k for k, c in certidoes.items() if I.resolvido(c)}
            novas = self._do_motor(livro, a, resolvidos, sha, enderecos)           # a extração própria do motor, primeiro
            pular = resolvidos | set(novas) | set((a.dados or {}).get("nao_certificar") or [])
            novas.update(self.certificacao.certificar(livro, self._paginas(sha), pular, enderecos))
            certidoes.update(novas)
            self._certas.setdefault(livro, {}).update(novas)
            dados_livro = self._livro(livro, a)
            situacao = auditoria.prazo({k: v for k, v in certidoes.items() if I.resolvido(v)}, dados_livro, date.today())
            estrela, selo = selos.calcular(self.diario, livro, certidoes, self._edicoes(livro, a), self.ano, situacao, dados_livro.get("selo_livro"),
                                           origem_confirmada=bool(oficial) or self._origem_confirmada(livro))
            self._selos[livro] = selo
            faltam = I.faltando({k: v for k, v in certidoes.items() if I.resolvido(v)})
            relatorio = {"gerou": f"{len(novas)} item(ns) certificado(s) ({', '.join(sorted(novas)) or 'nenhum'}); prazo {situacao}; estrela {estrela}; "
                                  f"selo do livro {selo}", "faltou": ", ".join(faltam) or None,
                         "aprendeu": None if oficial else "a origem ainda não confirmada: a rede aprofunda (Interceptador e Chrome)"}
            if validar_depois and (novas or situacao == "encerrada" or not faltam):   # novo, encerrou, ou já completo
                self.passaporte.mover(livro, "validacao", f"etapa 4: validar a informação adicional ({a.motor})",
                                      {"gerou": f"pedido atendido por {a.motor}: {como}; {len(novas)} item(ns) novo(s)", "faltou": ", ".join(antes) or None,
                                       "analise": "externa" if validar_depois == "analise externa" else "interna"})
                fase = "validacao"
            if fase in ("certificacao", "validacao"):
                if situacao == "encerrada":
                    if divulgacao_antes:          # não era a próxima edição: a ficha do livro continua com a divulgação dela (o catálogo
                        # captacao-178 ficou com um parecer eleitoral do MPF como link em 23/12)
                        self.diario.emitir("livro.links", "cartorio", {"id": livro, "link_divulgacao": divulgacao_antes,
                                                                       "link_oficial": oficial or dados_livro.get("link_oficial"), "atualizado_em": agora()})
                    self.passaporte.mover(livro, "arquivo", "oportunidade arquivada: a estrela virou o selo do livro; aguarda nova oportunidade", relatorio)
                elif not faltam and estrela == "ouro":
                    self.passaporte.mover(livro, "farol", "estrela de ouro com prazo em aberto: ao Farol (a segunda metade do sistema)", relatorio)
                elif not faltam:
                    # 21/12/2026 (R10): os 12 itens sem a origem confirmada no site oficial não são ouro — 7 livros iam ao Farol
                    # com «ouro» lido em página de etiqueta, notícia portuguesa e agregador; a confirmação é do Chrome
                    self.passaporte.mover(livro, "preparacao", f"{SEM_ORIGEM}: estrela {estrela}", relatorio)
                else:
                    self.passaporte.mover(livro, "preparacao", f"etapa 3: o pedido à rede neural — faltam {', '.join(faltam)}", relatorio)
            elif fase == "farol" and situacao == "encerrada":
                self.passaporte.mover(livro, "arquivo", "a oportunidade encerrou: a estrela virou o selo do livro", relatorio)
            saida.append({"livro": livro, "novo": novo, "como": como, "estrela": estrela, "selo_livro": selo, "faltam": faltam, "prazo": situacao,
                          "etapa": self.passaporte.fase(livro), "_linhagem": {"livro": livro, "achado": a.id}})
        return saida


    def revalidar(self, livro: str, extras: dict[str, dict], gerou: str, analise: str = "externa") -> dict[str, Any]:
        """A validação depois da análise externa (etapa 5 → 4): as certidões e dispensas que o veredito trouxe, junto com
        as do livro; ouro com prazo aberto → Farol; encerrada → arquivo; faltando, volta à etapa 5, à espera."""
        if self.passaporte.fase(livro) == "analise externa":
            self.passaporte.mover(livro, "validacao", "etapa 4: validar o veredito da análise externa", {"gerou": gerou, "analise": analise})
        certidoes = {**self._certidoes(livro), **extras}
        validas = {k: v for k, v in certidoes.items() if I.resolvido(v)}
        dados_livro = self._livro(livro, None)
        situacao = "encerrada" if livro in self._dela else auditoria.prazo(validas, dados_livro, date.today())
        estrela, selo = selos.calcular(self.diario, livro, certidoes, self._edicoes(livro, None), self.ano, situacao, dados_livro.get("selo_livro"),
                                       origem_confirmada=self._origem_confirmada(livro))
        self._selos[livro] = selo
        faltam = I.faltando(validas)
        rel = {"gerou": f"validado após a análise externa: prazo {situacao}; estrela {estrela}; selo do livro {selo}", "faltou": ", ".join(faltam) or None}
        if self.passaporte.fase(livro) == "validacao":
            if situacao == "encerrada":
                self.passaporte.mover(livro, "arquivo", "oportunidade arquivada: a estrela virou o selo do livro", rel)
            elif not faltam and estrela == "ouro":
                self.passaporte.mover(livro, "farol", "estrela de ouro com prazo em aberto: ao Farol", rel)
            elif not faltam:            # 21/12/2026 (R10): sem a origem confirmada não é ouro; o Chrome confirma
                self.passaporte.mover(livro, "analise externa", f"{SEM_ORIGEM}: aguarda o Chrome", rel)
            else:
                self.passaporte.mover(livro, "analise externa", f"ainda faltam {', '.join(faltam)}: aguarda novo veredito", rel)
        return {"livro": livro, "estrela": estrela, "selo_livro": selo, "prazo": situacao, "faltam": faltam, "etapa": self.passaporte.fase(livro)}


def no_cartorio(itens: list[dict[str, Any]], parametros: dict[str, Any], contexto) -> list[dict[str, Any]]:
    p = Path(parametros.get("dados", "dados")) / "biblioteca.db"
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True) if p.exists() else None
    try:
        missao = instanciar(parametros.get("missao", "eldorado.base.missao.oportunidades:MissaoOportunidades"), parametros.get("missao_parametros"))
        guardadas = edicao.guardadas(con, date.today()) if con is not None else []
        return Cartorio(con, missao, contexto.diario).processar([*itens, *guardadas])
    finally:
        if con is not None:
            con.close()
