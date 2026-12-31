"""25/12/2026 (R27, R52): a palavra comum, o nome de pessoa ou de empresa e o nome curto de uma cidade de Goiás não provam a cidade de outro estado.

«O município do interior de outro estado é expurgado», «só com o nome numa única UF»: a régua achava a cidade na primeira palavra do endereço. Saúde
(BA), Patrocínio (MG), Cultura, Votorantim e Valparaíso (SP) são cidades, e «Saúde abre credenciamento» era uma página de Anápolis. Dos 526.582
endereços que os motores já viram, 19.359 eram barrados assim, 3.260 deles em sites públicos de Goiás; agora são 12.182, e nenhum município de
verdade passou a entrar. A validação também expulsava a empresa pela regra do município, que a titular quis só para os editais públicos."""
import json
from datetime import date

import msgspec
import pytest
from conftest import AGORA, ev
from test_comandante_expurgo import _l
from test_edicao_nova_2512 import Linha, _certidao
from test_selo_ao_encerrar_2512 import DEPOIS, _como, _expurgo

from eldorado.base.cartorio import auditoria
from eldorado.base.missao import regras_portao as R
from eldorado.base.missao.regras_portao import municipal_fora_de_goias as fora
from eldorado.base.nucleo.eventos import Evento

VOLTAM = "eventos/2026/12/24/manutencao-territorio-20261224.jsonl"
FORA = "validação de 22/10/2026: município de outro estado, fora das capitais"


@pytest.fixture
def linha(gravador, bancos, tmp_path):
    return Linha(gravador, bancos, tmp_path)


def test_a_primeira_palavra_nao_prova_a_cidade():
    for titulo, endereco in (("saude abre credenciamento para entidades", "https://noticias.org.br/saude-abre-credenciamento/"),
                             ("Patrocínio de Projetos – Instituto Unimed", "https://institutounimed.azurewebsites.net/patrocinio/"),
                             ("Pronon 2026", "https://www.gov.br/saude"),
                             ("votorantim social", "https://www.responsabilidadesocial.com/noticias/votorantim-social/"),
                             ("carlos chagas edital de pesquisa em saude 2026", "https://fcc.org.br/carlos-chagas-edital")):
        assert fora({"titulo": titulo, "url": endereco, "uf": "BR"}) is None, titulo
    # com a sigla do estado ao lado, a mesma palavra é a cidade
    for titulo in ("patrocinio mg edital 01 2026 para osc", "saude ba chamamento publico 02 2026", "votorantim sp edital de cultura 2026"):
        assert "município de outro estado" in (fora({"titulo": titulo, "uf": "BR"}) or ""), titulo
    # e o nome que só pode ser cidade continua valendo sozinho, no título ou no endereço
    assert "garanhuns" in fora({"titulo": "garanhuns lanca edital do ciclo carnavalesco"})
    assert "garanhuns" in fora({"titulo": "Edital 2027", "url": "https://agregador.com.br/editais/garanhuns-pe-edital-ciclo-2027"})


def test_o_nome_curto_da_cidade_de_goias_nao_e_a_de_outro_estado():
    """«Valparaíso lança editais da PNAB» é a de Goiás: três livros saíram como a de São Paulo."""
    for titulo in ("valparaiso lanca editais da pnab com inscricoes abertas para diversos segmentos culturais", "corumba lanca edital de cultura",
                   "santa rosa abre inscricoes para edital da pnab"):
        assert fora({"titulo": titulo, "url": f"https://goiasemfolhas.com.br/{titulo.replace(' ', '-')}/"}) is None, titulo
    prefeitura = {"titulo": "Edital de cultura 2026", "orgao": "Prefeitura de Valparaíso"}
    assert fora(prefeitura) is None and fora(prefeitura | {"uf": "GO"}) is None
    assert fora(prefeitura | {"orgao": "Prefeitura de Estrela"}) is None                                 # «Estrela do Norte» existe em Goiás e em São Paulo
    # com qualquer prova do outro estado, é a de lá: a sigla no título, a UF da fonte ou o site da prefeitura
    assert "valparaiso" in fora({"titulo": "valparaiso sp edital 01 2026"}) and "corumba" in fora({"titulo": "corumba ms edital de cultura"})
    assert "(SP)" in fora(prefeitura | {"uf": "SP"}) and "(SP)" in fora(prefeitura | {"url": "https://www.valparaiso.sp.gov.br/edital"})
    for uf in ("GO", "BR", ""):                                                                          # 10/11/2026: a UF do replicador não vale
        assert "(PE)" in fora({"titulo": "Edital de cultura 2026", "orgao": "Prefeitura de Garanhuns", "uf": uf}), uf


def test_a_pagina_do_site_publico_de_goias_e_de_goias():
    """O endereço da página de Goiânia, de Anápolis, da ALEGO ou do Ministério Público do estado não é o de uma cidade de outro estado."""
    for site in ("www.anapolis.go.gov.br", "goias.gov.br", "portal.al.go.leg.br", "www.tjgo.jus.br", "www.mpgo.mp.br", "www.go.gov.br"):
        assert fora({"titulo": "garanhuns recebe premio em goias", "url": f"https://{site}/garanhuns-recebe-premio"}) is None, site
    for site in ("cultura.go.gov.br.exemplo.com", "www.garanhuns.pe.gov.br", "naogoias.gov.br", "www.mpgo.mp.br.net"):
        assert fora({"titulo": "garanhuns lanca edital", "url": f"https://{site}/garanhuns-lanca-edital"}), site
    # vale também pelo site em que o edital foi divulgado
    assert fora({"titulo": "garanhuns recebe premio", "url": "https://noticia.com.br/garanhuns", "link_divulgacao": "https://goias.gov.br/cultura/garanhuns"}) is None


def test_a_lista_so_tem_nome_de_uma_cidade_so_e_de_fora_de_goias():
    """O nome que existe em dois estados, ou em Goiás, já não decidia: na lista só entra o que mudaria a resposta."""
    dados = json.loads(open("config/missao/municipios_brasil.json", encoding="utf-8").read())
    assert "R52" in dados["nomes_que_nao_provam"]["o_que_e"]
    nomes = [n.strip() for k, v in dados["nomes_que_nao_provam"].items() if k != "o_que_e" for n in v.split(",")]
    assert len(nomes) == len(set(nomes)) == len(R._nomes_que_nao_provam()) > 600
    assert not [n for n in nomes if len(dados["municipios"].get(n) or []) != 1 or dados["municipios"][n] == ["GO"]]
    assert {"saude", "patrocinio", "votorantim", "carlos chagas"} <= set(nomes) and not {"garanhuns", "campinas", "mossoro"} & set(nomes)


# ------------------------------------------------------------------------------- a validação: a empresa fica, o público sai
def test_a_regra_do_municipio_nao_expulsa_a_empresa(linha):
    casos = {"empresa": ("Edital de projetos sociais em Itajaí", "Porto do Vale S.A.", "privada", "fica"),
             "sem-esfera": ("Edital de projetos sociais em Itajaí", "Comissão organizadora", None, "sai"),
             "prefeitura": ("Edital de projetos sociais", "Prefeitura de Itajaí", "privada", "sai"),                # a esfera lida errada não a salva
             "fundacao": ("Edital de projetos sociais", "Fundação Cultural de Itajaí", "privada", "sai"),
             "municipal": ("Edital de projetos sociais em Itajaí", "Fundo do Idoso", "Municipal", "sai")}
    for lid, (titulo, orgao, esfera, _) in casos.items():
        _l(linha.b, lid, titulo, orgao, f"https://itajai.example.org/{lid}", fase="analise externa", uf="SC", dias=1)
        linha.b.execute("UPDATE livro_dados SET validado_em = '2026-11-01T00:00:00+00:00'")      # validado antes das certidões: a passagem o confere em qualquer dia
        linha.b.commit()
        linha.gravar([_certidao(lid, "Território", "Município de Itajaí"), *([_certidao(lid, "Esfera", esfera)] if esfera else [])])
    linha.no(auditoria.no_auditar)
    ficha = dict(linha.b.execute("SELECT livro_id, abrangencia FROM livro_dados").fetchall())
    assert set(ficha.values()) == {"municipal_fora_go"}, ficha                                      # a cidade é a mesma, e está certa
    assert {lid: "sai" if _como(linha, lid)[0] == "excluido" else "fica" for lid in casos} == {lid: c[3] for lid, c in casos.items()}
    linha.gravar([ev("livro.titulo", id="empresa", titulo="Edital de projetos sociais em Itajaí 2026", atualizado_em=DEPOIS)])
    linha.no(auditoria.no_auditar)
    _expurgo(linha)
    assert _como(linha, "empresa")[0] != "excluido"


def test_as_empresas_que_tinham_saido_voltam_e_ficam(linha):
    """Porto Itapoá (dois editais encerrados, que dão a previsão do próximo) e o patrocínio do Instituto Unimed, para o Claude conferir."""
    with open(VOLTAM, "rb") as f:
        eventos = [msgspec.json.decode(x, type=Evento) for x in f]
    livros = {"L-a00975ca5852e412": ("Porto Itapoá lança 2º Edital de Projetos Incentivados 2026 - Porto Itapoá", None, "arquivo",
                                     "https://www.portoitapoa.com/sustentabilidade/porto-itapoa-lanca-2o-edital-de-projetos-incentivados-2026/"),
              "L-96b73fde2a094bb3": ("Porto Itapoá apoia edital nacional de educação com foco em projetos locais - Porto Itapoá", None, "preparacao",
                                     "https://www.portoitapoa.com/sustentabilidade/porto-itapoa-apoia-edital-nacional-de-educacao-com-foco-em-projetos-locais/"),
              "L-92e01aa63b52fd87": ("Patrocínio de Projetos &#8211; Instituto Unimed", "Instituto Unimed", "preparacao",
                                     "https://institutounimed.azurewebsites.net/patrocinio/")}
    assert {e.dados.get("livro_id") or e.dados.get("id") for e in eventos} == set(livros)
    for lid, (titulo, orgao, fase, link) in livros.items():
        _l(linha.b, lid, titulo, orgao, link, fase=fase, uf=None, dias=30)
    linha.b.commit()
    prazo = next(e.dados for e in eventos if e.tipo == "certidao.gravada")
    linha.gravar([ev("documento.registrado", sha256=prazo["documento_sha256"], url=livros["L-96b73fde2a094bb3"][3], obtido_em=AGORA),
                  _certidao("L-a00975ca5852e412", "Prazo de inscrição", "16 de setembro de 2026", trecho="de 30 de julho a 16 de setembro de 2026"),
                  _certidao("L-92e01aa63b52fd87", "Modalidade", "patrocínio"),
                  *(ev("livro.excluido_logicamente", id=lid, justificativa_exclusao=FORA, atualizado_em=AGORA) for lid in livros)])
    assert {_como(linha, lid)[0] for lid in livros} == {"excluido"}
    linha.gravar(eventos)
    esperado = {"L-a00975ca5852e412": ("aguardando", "arquivo", "sem", "bronze"), "L-96b73fde2a094bb3": ("aguardando", "arquivo", "sem", "bronze"),
                "L-92e01aa63b52fd87": ("em trabalho", "preparacao", "sem", "sem")}
    for _ in range(3):
        assert {lid: _como(linha, lid) for lid in livros} == esperado
        linha.no(auditoria.no_auditar)
        _expurgo(linha)
    assert date.fromisoformat(linha.b.execute("SELECT inscricao_fim FROM livro_dados WHERE livro_id = 'L-96b73fde2a094bb3'").fetchone()[0]) == date(2026, 6, 26)
