"""A missão das oportunidades, no contrato da plataforma: itens, chave e portão."""
from __future__ import annotations

import tomllib
from datetime import date
from pathlib import Path

import msgspec

from ..nucleo.contratos import Achado, Descricao, Missao, Saude
from . import chave as _chave
from . import itens as _itens
from . import portao as _portao

RAIZ = Path(__file__).resolve().parents[3]


class MissaoOportunidades(Missao):
    def __init__(self, hoje: str | None = None):
        self.hoje = hoje
        self.declaracao = tomllib.loads((Path(__file__).parent / "oportunidades.toml").read_text(encoding="utf-8"))["missao"]

    def descrever(self) -> Descricao:
        return Descricao(id="oportunidades", tipo="missao", parte="BASE", componente="Missão (finalidade trocável)",
                         finalidade="oportunidades de recursos para organizações da sociedade civil",
                         metrica="decisões contrariadas por veredito (zero) e casos de ouro (100%)")

    def saude(self) -> Saude:
        faltam = [d for d in self.declaracao["dados"] if not (RAIZ / d).exists()]
        return Saude(ok=not faltam, mensagem="dados da missão presentes" if not faltam else f"faltam: {', '.join(faltam)}")

    def itens(self) -> list[dict[str, str]]:
        return _itens.itens()

    def chave(self, achado: Achado) -> str:
        from ..cartorio.identidade import ato_do_generico
        d = achado.dados or {}
        return _chave.chave(achado.titulo or "", d.get("orgao"), d.get("uf"),
                            ato_do_generico(achado.titulo, achado.link_divulgacao or achado.link_oficial, d.get("localidade")))

    def portao(self, achado: Achado) -> tuple[bool, str]:
        item = {**(achado.dados or {}), **msgspec.to_builtins(achado)}
        hoje = self.hoje or date.today().isoformat()
        # 24/12/2026: as regras de endereço (menu, notícia, listagem) só liam `url`, que nenhum achado traz: nunca valeram na entrada. Valem para
        # o link DESCOBERTO; o alvo vigiado e o programa em lei (R60) foram escolhidos, e a página com a inscrição ainda aberta passa
        if not item.get("url") and not item.get("livro_id") and not str(item.get("origem") or "").startswith(("alvo ", "programa ", "pesquisa ")) \
                and not _portao.aberta(item, hoje):
            item["endereco"] = achado.link_divulgacao
        m = _portao.motivo(item, hoje) or _portao.motivo_na_entrada(item, hoje)
        return (m is None, m or "oportunidade")
