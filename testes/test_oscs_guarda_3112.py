"""R122 (31/12/2026): conta bancária, Pix, CPF, RG e endereço residencial não vão ao site, e a publicação para se um deles sobrar. Números inventados."""
import gzip
import json
from pathlib import Path

import pytest

from eldorado.base.painel import oscs_guarda as g

PROIBIDOS = {
    "Dados: Banco do Brasil Ag.: 1234-5 C/C: 98.765-4 para o repasse": "conta bancária",
    "creditada na conta específica nº 4.321-0, em 2017": "conta bancária",
    "na conta bancária n° 123456-7, do fundo": "conta bancária",
    "Banco Cooperativo Sicredi S.A. 1234 56789-0 Conta corrente": "conta bancária",
    "agência um dois três quatro do banco": "conta bancária",
    "a agência 1 2 3 4 - 5 da Caixa": "conta bancária",
    "chave Pix: contato@exemplo.org.br": "chave Pix",
    "PIX (CNPJ): 11.222.333/0001-81": "chave Pix",
    "presidente, CPF nº 529.982.247-25, requer": "CPF",
    "presidente 529 982 247 25 requer": "CPF",
    "C.P.F.: 52998224725": "CPF",
    "portador da cédula de identidade 1234567 SSP/GO": "RG",
    "RG nº 1.234.567 SSP": "RG",
    "residente e domiciliado na Rua das Flores, quadra 10, casa 11; Jardim Exemplo; Goiânia": "endereço residencial",
}
LIVRES = (
    "prestação de contas 05/2019 a 02/2021, poupança 06/17 a 08/22", "Contemplada no Fundo Social do Sicredi (2024, 2026).", "Rua C-135, esq. c/ C-149, Qd. 287",
    "Agência Municipal do Meio Ambiente, 2026", "CNPJ nº 11.222.333/0001-81", "processo 26.29.000018756-9, documento nº 12508442", "emenda 202640830007",
    "crianças de 8 a 15 anos residentes na região noroeste de Goiânia", "a instituição conta 03 centros cirúrgicos", "Suporte para TV CTA800, 43 a 80", "S.C.C.: 638782",
    "(62) 99999-0000", "sede na Rua 13, nº 518, Setor Oeste",
)


@pytest.mark.parametrize(("texto", "tipo"), PROIBIDOS.items())
def test_o_dado_proibido_e_achado_e_sai(texto, tipo):
    assert tipo in {n for n, _, _ in g.achar(texto)}
    limpo = g.limpar(texto)
    assert g.TIRADO in limpo and not g.achar(limpo)


@pytest.mark.parametrize("texto", LIVRES)
def test_o_que_nao_e_proibido_fica_inteiro(texto):
    assert g.limpar(texto) == texto


def test_a_publicacao_para_e_nao_repete_o_numero():
    with pytest.raises(g.DadoProibido) as e:
        g.conferir({"oscs_fichas.json": {"1": {"planos_sei": [{"ob": "repasse na conta corrente 98.765-4"}]}}})
    assert "oscs_fichas.json" in str(e.value) and "98.765" not in str(e.value)
    g.conferir(g.limpar_tudo({"oscs_fichas.json": {"1": {"planos_sei": [{"ob": "repasse na conta corrente 98.765-4"}]}}}))


@pytest.mark.parametrize("arquivo", sorted(Path("verificacao/oscs").glob("*.json.gz")), ids=lambda p: p.name)
def test_os_arquivos_do_repositorio_estao_limpos(arquivo):
    assert not [(o, n) for o, t in g.textos(json.loads(gzip.decompress(arquivo.read_bytes()))) for n, _, _ in g.achar(t)]
