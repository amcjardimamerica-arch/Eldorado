"""20/12/2026: o aprendizado da verificação externa da fila inteira no Claude no Chrome (listas 1 a 8, 160 livros).

Os casos são reais: o ruído medido no Chrome é barrado e o que o Chrome validou continua passando."""
import json
import re
import tomllib
import unicodedata
from pathlib import Path

from eldorado.motores.pilotos import espiao as E

RAIZ = Path(__file__).resolve().parents[1]


def _sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def _lexicos(motor):
    cfg = tomllib.loads((RAIZ / "eldorado/motores/canal/config" / f"{motor}.toml").read_text(encoding="utf-8"))
    yield cfg.get("lexico", {})
    for f in cfg.get("fonte", []):
        if f.get("lexico"):
            yield f["lexico"]


def _veta(motor, campo, texto):
    return any(re.search(_sa(x[3:]), _sa(texto) if campo != "vetos_endereco" else texto.lower(), re.I)
               for lx in _lexicos(motor) for x in lx.get(campo, []) if x.startswith("re:"))


def test_espiao_barra_investidor_concurso_e_diario_estrangeiro():
    for h in ("api.mziq.com", "www.acheconcursos.com.br", "www.aprovaconcursos.com.br", "babele.co", "www.boe.es",
              "bp-arquivos-fundos.brasilprev.com.br", "alimentacaoescolar.org.br"):
        assert E.RUIDO_DOMINIO.search(h), h
    assert E.RUIDO_CAMINHO.search("/banner/chamamento-publico-de-voluntarios/")
    assert E.RUIDO_CAMINHO.search("/2020/page/40/")
    assert E.RUIDO_CAMINHO.search("/programme")


def test_espiao_mantem_o_que_o_chrome_validou():
    for h in ("www.fundobrasil.org.br", "prosas.com.br", "benfeitoria.com", "www.callofprojects.com.br", "www.boomfestival.org"):
        assert not E.RUIDO_DOMINIO.search(h), h
    assert not E.RUIDO_CAMINHO.search("/edital/geral-2027-fortalecendo-as-bases-da-democracia/")


def test_divulgadores_novos_sao_indicio():
    d = json.loads((RAIZ / "config/missao/republicadores.json").read_text(encoding="utf-8"))
    for h in ("agro2.com.br", "ajunews.com.br", "abmbrasil.com.br", "brcooperativo.com.br"):
        assert h in d["noticia"], h
    assert "buscarlicitacao.com.br" in d["agregador"]


def test_alteditais_barra_mato_grosso_e_uf_isolada_mas_nao_goias():
    assert _veta("site-alteditais", "vetos_pagina", "Território elegível: Centro-Oeste, MT")
    assert _veta("site-alteditais", "vetos_pagina", "Território elegível: SC\nValor: R$ 10.000")
    assert _veta("site-alteditais", "vetos_pagina", "organizações sediadas em Mato Grosso")
    assert not _veta("site-alteditais", "vetos_pagina", "Território elegível: Centro-Oeste, GO")
    assert not _veta("site-alteditais", "vetos_pagina", "Território elegível: DF, GO")
    assert not _veta("site-alteditais", "vetos_pagina", "Território elegível: Nacional")


def test_capitaai_barra_pnae_comodato_e_itaipu_mas_nao_o_edital_de_osc():
    assert _veta("site-capitaai", "vetos", "Aviso de chamada pública PNAE 05/2026")
    assert _veta("site-capitaai", "vetos", "[Encerrado] Edital de fomento 01/2026")
    assert _veta("site-capitaai", "vetos_endereco", "https://capitaai.com.br/captacao/aviso-chamamento-publico-servico-administra-evr57z")
    assert _veta("site-capitaai", "vetos_pagina", "Aquisição de gêneros alimentícios da Agricultura Familiar e do Empreendedor Familiar Rural")
    assert _veta("site-capitaai", "vetos_pagina", "projetos na área de abrangência da Itaipu")
    assert not _veta("site-capitaai", "vetos", "Edital Geral 2027 do Fundo Brasil de Direitos Humanos")


def test_farol_prefeituras_e_fundacoes():
    assert _veta("site-farol-cultural", "vetos_pagina", "Modalidade da contratação: Credenciamento")
    assert _veta("prefeituras-50-go", "vetos_endereco", "https://formosa.go.gov.br/banner/chamamento-publico-de-voluntarios/")
    assert _veta("fundacoes-nacionais", "vetos_endereco", "https://www.fundobrasil.org.br/app/uploads/2026/12/edital-geral.webp")
    assert not _veta("fundacoes-nacionais", "vetos_endereco", "https://www.fundobrasil.org.br/edital/geral-2027-fortalecendo-as-bases-da-democracia/")
