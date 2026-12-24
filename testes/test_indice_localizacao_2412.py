"""R69 (titular, 24/12/2026): o índice de localização do livro — o prazo, o local, o objeto e o valor individualizam cada
livro, indicam o que já existe (sem duplicar), agregam os do mesmo programa e servem à pesquisa."""
from pathlib import Path
from types import SimpleNamespace

from eldorado.base.cartorio import auditoria, identidade
from eldorado.base.cartorio import localizador as L
from eldorado.base.nucleo.eventos import criar, ler

AGORA = "2026-12-24T12:00:00+00:00"


def _lv(i, titulo, fim="2027-01-05", valor="R$ 90 mil", **k):
    return L.completar({"id": i, "titulo": titulo, "fim": fim, "valor_texto": valor, "area": "CUL", "beneficio": "PRJ", "local": "BR", **k})


# 200 livros de outros assuntos: a raridade da palavra só existe numa biblioteca de verdade
_LETRAS = "abcdefghij"
OUTROS = [_lv(f"o{n}", f"Edital fluvial{_LETRAS[n // 100]}{_LETRAS[n // 10 % 10]}{_LETRAS[n % 10]}", fim="2025-03-01") for n in range(200)]


def _juntos(*livros):
    return {frozenset((a, b)) for a, b, _s, _m in L.repetidos([*OUTROS, *livros])}


def test_as_quatro_partes_do_indice():
    lv = _lv("a", "Senador Canedo — SEMASC abre chamamento para acolhimento de idosos", fim="2027-02-15", valor="R$ 600 mil para o serviço",
             local="GO-SENADOR", uf="GO", area="ASS", beneficio="GES", orgao="Prefeitura de Senador Canedo")
    assert L.montar(lv["partes"]).startswith("2027-02-15 · GO-SENADOR-CANEDO · ASS-GES-") and lv["partes"]["valor"] == "600000"
    p = L.partes({"titulo": "Edital contínuo de apoio", "prazo_texto": "Inscrições em fluxo contínuo", "local": "?", "uf": "MS"})
    assert (p["prazo"], p["local"], p["valor"]) == ("CONTINUO", "MS", "?")                          # o que falta fica marcado, não se inventa
    assert L.partes({"titulo": "Centro de Teatroaté 30 de abr. de 2027", "valor_texto": "cessão gratuita do espaço"}) | {} == {
        "prazo": "2027-04-30", "local": "?", "objeto": "GER-CENTRO-TEATRO", "valor": "0"}
    assert L.valores("de US$ 25.000 a US$ 50.000 e R$ 1,5 milhão; ingresso de R$ 100") == {("US", 25000), ("US", 50000), ("", 1500000)}


def test_dois_livros_nunca_ficam_com_o_mesmo_indice():
    iguais = [_lv("a", "Edital Azul"), _lv("b", "Edital Azul"), _lv("c", "Edital Azul")]
    ix = L.indices(iguais)
    assert L.lugar("2027-01-08 · GO-GOIANIA · CUL-EVE · 0") == "Goiânia" and L.lugar("? · BR · CUL · ?") is None
    assert len(set(ix.values())) == 3 and ix["b"] == ix["a"] + " /2" and ix["c"].endswith(" /3")


def test_o_indice_indica_o_livro_que_ja_existe():
    a = _lv("a", "Prêmio Isabel Salgado destina R$ 975 mil a iniciativas esportivas")
    b = _lv("b", "OSCs lideradas por atletas podem receber R$ 90 mil no Prêmio Isabel Salgado", oficial="https://outro.org/noticia/1")
    assert _juntos(a, b) == {frozenset("ab")}
    assert _juntos(_lv("a", "Chamada do Instituto Impactarte", fim=None, prazo_texto="fluxo contínuo", valor="até R$ 150 mil"),
                   _lv("b", "Edital Impactarte", fim=None, prazo_texto="fluxo contínuo", valor="R$ 150.000,00")) == {frozenset("ab")}


def test_as_quatro_partes_iguais_bastam_mesmo_com_outro_nome():
    a = _lv("a", "Senador Canedo — SEMASC abre seleção", local="GO-?", uf="GO", valor="4 projetos, até R$ 480 mil",
            objeto_texto="proteção e defesa dos direitos de crianças e adolescentes")
    b = _lv("b", "Fundo Municipal — edital para OSCs inscritas no conselho", local="GO-?", uf="GO", municipio="Senador Canedo",
            valor="R$ 480.000,00", objeto_texto="projetos de defesa dos direitos de crianças e adolescentes")
    assert _juntos(a, b) == {frozenset("ab")}
    assert not _juntos(a, {**b, "partes": {**b["partes"], "local": "GO-GOIANIA"}})


def test_o_que_difere_no_indice_continua_separado():
    n = "Chamada eficiência energética Energisa concessionária"
    assert not _juntos(_lv("a", n, valor="R$ 4 milhões"), _lv("b", n, valor="R$ 7 milhões"))                        # o valor
    assert not _juntos(_lv("a", n), _lv("b", n, fim="2027-02-05"))                                                  # o prazo (R22)
    assert not _juntos(_lv("a", n, local="PB"), _lv("b", n, local="TO"))                                            # o local
    assert not _juntos(_lv("a", n + " nº 01/2026"), _lv("b", n + " nº 02/2026"))                                    # o número do edital
    f = "Funarte ocupação espaços Mapoteca"
    assert not _juntos(_lv("a", f + " teatro"), _lv("b", f + " circo"))                                             # o objeto
    assert not _juntos(_lv("a", n, fim=None), _lv("b", n, fim=None))                                                # sem prazo não prova
    assert not _juntos(_lv("a", n, veredito="valido"), _lv("b", n, veredito="descartar"))                           # o Chrome separou
    assert not _juntos(_lv("a", "PNAB Alto Horizonte"), _lv("b", "Alto Horizonte edital"))                          # só o lugar em comum


def test_o_catalogo_e_o_mecanismo_nao_se_unem_pelo_indice():
    n = "Prêmio Isabel Salgado iniciativas esportivas"
    assert not _juntos(_lv("captacao-001", n), _lv("b", n)) and not _juntos(_lv("a", n, tipo_livro="mecanismo"), _lv("b", n))   # R44, R60


def _banco(gravador, livros, trecho="até {} por projeto"):
    evs = []
    for i, (lid, titulo, valor) in enumerate(livros):
        evs += [criar("livro.criado", "t", {"id": lid, "missao": "oportunidades", "chave": lid, "titulo": titulo, "link_divulgacao": f"https://s{i}.org/x",
                                            "estrela": "sem", "selo_livro": "sem", "informacoes_validadas": 0, "situacao": "em trabalho",
                                            "criado_em": f"2026-12-0{1 + i % 9}T00:00:00+00:00", "atualizado_em": AGORA}),
                criar("livro.decupado", "t", {"livro_id": lid, "validacao": "aprovado", "inscricao_fim": "2027-01-05" if valor else "2025-03-01",
                                              "situacao_prazo": "aberta", "validado_em": AGORA})]
        if valor:
            evs.append(criar("certidao.gravada", "t", {"livro_id": lid, "item": "Valor", "valor": valor, "pagina": 1, "trecho": trecho.format(valor),
                                                       "fase": "certificacao", "situacao": "comprovado", "em": AGORA}))
    assert gravador.aplicar(evs).ok


OUTROS_NO_BANCO = [(o["id"], o["titulo"], None) for o in OUTROS]


def test_a_passagem_reune_pelo_indice_e_grava_um_indice_por_livro(bancos, gravador, diario, tmp_path):
    from eldorado.base.comandante.organizar import no_organizar_livros
    _banco(gravador, [("A", "Prêmio Isabel Salgado destina recursos a iniciativas esportivas", "R$ 90 mil"),
                      ("B", "Atletas podem concorrer no Prêmio Isabel Salgado", "R$ 90 mil"), *OUTROS_NO_BANCO])
    cx = SimpleNamespace(diario=diario)
    assert identidade.no_unir_repetidos([], {"dados": str(tmp_path)}, cx)[0]["unidos"] == 1
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    b = bancos["biblioteca"]
    assert b.execute("SELECT COUNT(*) FROM livro WHERE id IN ('A','B')").fetchone()[0] == 2                          # nada se apaga (R17, R35)
    assert b.execute("SELECT COUNT(*) FROM uniao").fetchone()[0] == 1
    assert no_organizar_livros([], {"dados": str(tmp_path)}, cx)[0]["indices_gravados"] == 201
    assert gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    total, distintos = b.execute("SELECT COUNT(*), COUNT(DISTINCT d.indice) FROM livro l JOIN livro_dados d ON d.livro_id = l.id "
                                 "WHERE l.situacao <> 'unido'").fetchone()
    assert total == distintos == 201
    assert no_organizar_livros([], {"dados": str(tmp_path)}, cx)[0]["indices_gravados"] == 0                         # sem mudança, sem evento


def test_o_achado_novo_encontra_o_livro_pelo_indice(bancos, gravador, diario):
    from eldorado.base.cartorio.indice import Indice
    from eldorado.base.missao.oportunidades import MissaoOportunidades
    from eldorado.base.nucleo.contratos import Achado
    _banco(gravador, [("A", "Prêmio Isabel Salgado destina recursos a iniciativas esportivas", "R$ 90 mil"), *OUTROS_NO_BANCO])
    ind = Indice(bancos["biblioteca"], MissaoOportunidades(), diario)
    a = Achado(id="n1", motor="m", titulo="Atletas concorrem no Prêmio Isabel Salgado: R$ 90 milaté 5 de jan. de 2027", encontrado_em="2026-12-24",
               link_divulgacao="https://agregador.org/9", dados={})
    livro, novo, como = ind.resolver(a)
    assert (livro, novo) == ("A", False) and "o mesmo índice" in como
    outro = Achado(id="n2", motor="m", titulo="Edital Orquestra Sinfônica Jovem: R$ 40 milaté 5 de jan. de 2027", encontrado_em="2026-12-24",
                   link_divulgacao="https://agregador.org/10", dados={})
    assert ind.resolver(outro)[1] is True


def test_o_valor_nao_e_cortado_e_o_cortado_se_completa(bancos, gravador, diario, tmp_path):
    from eldorado.base.cartorio.certificacao import PADROES
    from eldorado.motores.leitura.normalizar import valor_inteiro
    from eldorado.motores.pilotos.extratores import REAIS
    for t in ("R$ 30 milhões", "R$ 3,2 milhões", "R$ 1 milhão", "R$ 25 mil", "R$ 1.500,00"):
        assert PADROES["Valor"][0].search(f"destina {t} ao edital").group(1) == t and REAIS.search(f"destina {t} ao edital").group(0) == t
    assert valor_inteiro("R$ 30 mil", "destina R$ 30 milhões ao") == "R$ 30 milhões" and valor_inteiro("R$ 30 mil", "até R$ 30 mil por") == "R$ 30 mil"
    _banco(gravador, [("A", "Edital das Águas", "R$ 30 mil")], trecho="destina {}hões ao edital")
    b = bancos["biblioteca"]
    assert auditoria.completar_valores(b, diario) == 1 and gravador.aplicar(list(ler(tmp_path / "eventos"))).ok
    assert [tuple(r) for r in b.execute("SELECT valor, situacao FROM certidao ORDER BY id")] == [("R$ 30 mil", "contestado"), ("R$ 30 milhões", "comprovado")]
    assert auditoria.completar_valores(b, diario) == 0


def test_a_pagina_mostra_e_pesquisa_pelo_indice():
    h = Path("eldorado/base/painel/pagina/dashboard.html").read_text(encoding="utf-8")
    assert "window.IndiceLivro=" in h and h.count("IndiceLivro.acha(") >= 4 and "IndiceLivro.legivel(c.indice,c.lugar)" in h
    assert 'id="a4-mes"' in h and 'id="a4-valor"' in h and "livros deste programa" in h
    p = Path("eldorado/base/painel/cartorio.py").read_text(encoding="utf-8")
    assert '"indice": lv["indice"]' in p and '"familia": familias.get(' in p


def test_o_caso_do_farol_segue_o_livro_que_ficou(bancos, gravador):
    """O caso começado (R68) num livro que se juntou a outro não some: vai com ele; com dois casos começados, os dois ficam."""
    import json
    import shutil
    import subprocess

    from eldorado.base.farol.casos import unidos
    _banco(gravador, [("A", "Um", "R$ 1 mil"), ("B", "Dois", "R$ 1 mil"), ("C", "Tres", "R$ 1 mil")])
    evs = [criar("livro.unido", "t", {"livro_que_fica": f, "livro_unido": u, "em": AGORA, "motivo": "t"}) for f, u in (("B", "C"), ("A", "B"))]
    evs += [criar("livro.situacao", "t", {"id": x, "situacao": "unido", "atualizado_em": AGORA}) for x in "BC"]
    assert gravador.aplicar(evs).ok and unidos(bancos["biblioteca"]) == {"B": "A", "C": "A"}
    if not shutil.which("node"):
        return
    js = ("const F=require('./eldorado/base/painel/pagina/farol.js');const u={B:'A',D:'E'};"
          "const c={B:{estado:'em_preparacao'},D:{estado:'x'},E:{estado:'y'},Z:{estado:'z'}};const n=F.seguirUniao(c,u);console.log(JSON.stringify([n,c]))")
    n, c = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, timeout=60).stdout)
    assert n == 1 and c == {"A": {"estado": "em_preparacao"}, "D": {"estado": "x"}, "E": {"estado": "y"}, "Z": {"estado": "z"}}


def test_a_tela_publica_sem_as_bibliotecas_de_leitura():
    """24/12/2026: a publicação do painel instala só o básico. O índice puxou uma biblioteca de leitura e a tela parou de ser
    publicada, com a bateria inteira verde (ela instala tudo). Nenhum módulo que a tela usa pode depender delas."""
    import subprocess
    import sys
    codigo = """
import importlib, sys
fora = {'price_parser', 'validate_docbr', 'dateparser', 'pymupdf', 'pypdfium2', 'selectolax', 'charset_normalizer', 'docx2python', 'httpx',
        'curl_cffi', 'primp', 'protego', 'tenacity', 'feedparser', 'jmespath', 'resiliparse', 'chompjs'}
class Barra:
    def find_spec(self, nome, *_):
        if nome.split('.')[0] in fora:
            raise ModuleNotFoundError('fora da publicação: ' + nome)
sys.meta_path.insert(0, Barra())
fila = ['eldorado.base.painel.cartorio', 'eldorado.base.painel.dados', 'eldorado.base.farol.casos', 'eldorado.base.cartorio.localizador',
        'eldorado.base.cartorio.indice', 'eldorado.base.cartorio.identidade']
for m in fila:
    importlib.import_module(m)
print('ok', len(fila))
"""
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and r.stdout.startswith("ok"), r.stderr[-600:]
