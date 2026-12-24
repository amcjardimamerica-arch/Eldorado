"""As travas da R66 (titular, 21 e 22/12/2026): o novo Interceptador, prospector de patrocínio privado (ESG), na Fase 0.

Só empresas com sede em Goiás, matriz, ativas, no lucro real (provado pela ECF ou pelo Anexo I da Portaria RFB 319/2023,
ou por lei) e fora do Simples e do MEI hoje; a ordem pelo capital social do maior para o menor; o instituto ou a fundação
só ligado a uma mantenedora do universo; o filtro vale para o que o Interceptador traz; não repete o Espião. Na Fase 0 o
Interceptador da produção segue intacto e nada do sistema chama o estudo."""
import importlib.util
import re
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location("prospeccao_esg_teste", Path("estudos/interceptador_esg_prospeccao.py"))
P = sys.modules.setdefault("prospeccao_esg_teste", importlib.util.module_from_spec(_spec))
_spec.loader.exec_module(P)
ANO = 2026


def _e(b="11111111", **kw):
    base = {"uf": "GO", "matriz": True, "situacao": "02", "ano_ecf": 2024, "capital": 1e6, "natureza": "2054"}
    base.update(kw)
    return P.Empresa(cnpj_basico=b, **base)


def test_o_universo_so_aceita_lucro_real_com_sede_matriz_ativa_em_goias():
    assert P.no_universo(_e(), ANO)[0]
    assert P.no_universo(_e(ano_ecf=None, anexo_i=True), ANO) == (True, "lucro real no Anexo I da Portaria 319/2023")
    assert P.no_universo(_e(ano_ecf=None, cnae="6422100"), ANO)[0]                       # banco: lucro real por lei
    assert P.no_universo(_e(ano_ecf=None), ANO) == (False, "sem prova de lucro real")   # presumido, arbitrado ou sem ECF: fora
    assert P.no_universo(_e(ano_ecf=2019), ANO)[0] is False                               # a prova velha demais não vale
    assert P.no_universo(_e(matriz=False), ANO) == (False, "filial")
    assert P.no_universo(_e(situacao="08"), ANO) == (False, "não está ativa")
    assert P.no_universo(_e(natureza="3999"), ANO) == (False, "não é empresa (natureza jurídica)")   # associação no lucro real: fora


def test_empresa_com_sede_fora_de_goias_fica_fora():
    assert P.no_universo(_e(uf="SP"), ANO) == (False, "sede fora de Goiás")


def test_o_simples_atual_tira_quem_estava_no_lucro_real():
    assert P.no_universo(_e(simples_hoje=True), ANO) == (False, "no Simples ou no MEI hoje")


def test_a_ordem_e_pelo_capital_social_do_maior_para_o_menor():
    lista = [_e("1", capital=5e5), _e("2", capital=9e7), _e("3", capital=9e7, estabelecimentos_go=4), _e("4", capital=2e6)]
    assert [e.cnpj_basico for e in P.ordenar(lista)] == ["3", "2", "4", "1"]


def test_a_entidade_so_entra_ligada_a_mantenedora_no_lucro_real():
    mant = [_e("22222222", razao="JALLES MACHADO S.A.", fantasia="JALLES MACHADO")]
    ents = [_e("33333333", razao="INSTITUTO JALLES MACHADO", natureza="3999", ano_ecf=None),
            _e("44444444", razao="INSTITUTO SEM MANTENEDORA DO UNIVERSO", natureza="3999", ano_ecf=None),
            _e("55555555", razao="JALLES COMERCIO LTDA", natureza="2062", ano_ecf=None)]       # não é entidade
    assert P.vincular_entidades(ents, mant) == [("33333333", "22222222")]
    # a palavra comum não liga (Fase 0, 22/12/2026: «PRODUTORES» ligava 470 entidades a uma mantenedora)
    comuns = [_e(f"6{i:07d}", razao=f"ASSOCIACAO DOS PRODUTORES DE {i}", natureza="3999", ano_ecf=None) for i in range(6)]
    mant2 = [_e("77777777", razao="PRODUTORES REUNIDOS S.A.")]
    assert P.vincular_entidades(comuns, mant2) == []


def test_o_filtro_vale_so_para_o_que_o_interceptador_traz():
    univ = [_e("11111111"), _e("22222222")]
    novas = P.novas_para_o_cadastro(univ, {"11111111000199", "99999999000100"})
    assert [e.cnpj_basico for e in novas] == ["22222222"]        # a já cadastrada não volta nem sai: o cadastro não perde ninguém


def test_a_nota_e_as_duas_oportunidades_e_o_risco_que_corta():
    cortes = P.cortes_de_decil([1e5 * i for i in range(1, 101)])
    ativo = _e(capital=9e6, cnae="1071600", deducoes={"pronac_deducao_ir": {2023: 2e6, 2024: 3e6}, "fundos_idoso": {2024: 2e5}},
               sinais={"instituto": True, "relatorio_sustentabilidade": True, "pagina_esg": True})
    n = P.nota(ativo, cortes, ANO)
    assert 0 <= n["total"] <= 100 and P.classe(n) == "patrocinador_ativo"
    construir = _e(capital=9.9e6, cnae="0111301", estabelecimentos_go=5)
    assert P.classe(P.nota(construir, cortes, ANO)) == "esg_a_construir"
    assert P.classe(P.nota(_e(capital=1e5, cnae="4711301"), cortes, ANO)) == "cadastro"
    assert P.nota(_e(sinais={"riscos": ["trabalho_escravo"]}), cortes, ANO) is None and P.classe(None) == "fora"
    assert P.nota(_e(sinais={"riscos": ["embargo_ambiental"]}), cortes, ANO)["cuidado"] == ["embargo_ambiental"]


def test_nao_repete_o_espiao():
    assert P.ja_coberta("12345678000190", [{"id": "op-1", "cnpj": "12345678000271"}], []) == "oportunidade op-1"
    assert P.ja_coberta("12345678000190", [], [{"cnpj": "12345678000190", "livro_id": "L-9"}]) == "livro L-9"
    assert P.ja_coberta("87654321000190", [{"id": "op-1", "cnpj": "12345678000271"}], []) is None


def test_na_fase_0_o_interceptador_da_producao_segue_intacto():
    """Até a troca (Fase 2), o Interceptador continua completando livros e nenhum arquivo do sistema chama o estudo."""
    fonte = Path("eldorado/motores/pilotos/interceptador.py").read_text(encoding="utf-8")
    assert "ABORDAGENS" in fonte and "PLANO_POR_ITEM" in fonte
    chamam = [str(p) for p in Path("eldorado").rglob("*.py") if re.search(r"interceptador_esg|prospeccao_esg", p.read_text(encoding="utf-8"))]
    assert not chamam, f"o estudo da Fase 0 foi ligado à produção antes da troca: {chamam}"
    prm = P.parametros()
    assert prm["universo"]["regime_aceito"] == "LUCRO REAL" and prm["universo"]["sede_uf"] == "GO" and prm["universo"]["ordem"][0] == "capital_social desc"


def test_a_sombra_so_anota_candidatas():
    """Fase 1 (titular, 22/12/2026: «Montar o teste»): a sombra lê a Biblioteca só para consulta, não escreve SQL e só grava na
    própria pasta; dura 2 semanas e nunca faz a troca sozinha."""
    fonte = Path("estudos/interceptador_esg_sombra.py").read_text(encoding="utf-8")
    assert "mode=ro" in fonte and not re.search(r"\b(INSERT|UPDATE|DELETE|REPLACE INTO|CREATE TABLE)\b", fonte)
    escritas = re.findall(r"([\w\"/ ().]+)\.write_text\(|open\(([^,]+), \"w\"", fonte)
    alvos = {x.strip() for par in escritas for x in par if x.strip()}
    assert alvos <= {"estado_arq", "medidas_arq", '(PASTA / "amostra_chrome.json")', 'PASTA / "candidatas.jsonl"'}, alvos
    assert 'PASTA = AQUI / "interceptador_esg_sombra"' in fonte
    from datetime import date
    assert re.search(r"INICIO, FIM = date\(2026, 12, 22\), date\(2027, 1, 5\)", fonte) and (date(2027, 1, 5) - date(2026, 12, 22)).days == 14
    assert "a troca nunca acontece sozinha" in fonte
    # 22/12/2026: a amostra do dia para conferir é sorteada sem olhar a nota, e a conferência na nuvem não conta para a troca
    assert "hashlib.sha256((c + hoje.isoformat())" in fonte and "não conta para o critério da troca" in fonte


def test_a_troca_mede_cada_classe_pela_sua_regua():
    """Titular, 23/12/2026: «Mude a regra dos 60% e faça todos ajustes necessários». O patrocinador ativo acerta quando tem
    atuação social; o ESG a construir acerta quando AINDA NÃO tem programa social. Cada um precisa de 60% em 20 conferidas
    no Chrome, e a nota à frente do capital 7 dias seguidos; os 60% das duas classes somadas não decidem mais."""
    pat = [True] * 13 + [False] * 7          # 65% em 20
    esg = [True] * 14 + [False] * 6          # 70% em 20 (sem programa social ainda)
    assert P.criterios_da_troca({"patrocinador_ativo": pat, "esg_a_construir": esg}, 7)["cumpridos"]
    assert not P.criterios_da_troca({"patrocinador_ativo": pat, "esg_a_construir": esg}, 6)["cumpridos"]
    assert not P.criterios_da_troca({"patrocinador_ativo": [True] * 3, "esg_a_construir": esg}, 7)["cumpridos"]   # só 3 conferidas
    assert not P.criterios_da_troca({"patrocinador_ativo": [True] * 11 + [False] * 9, "esg_a_construir": esg}, 7)["cumpridos"]
    t = P.parametros()["troca_fase_2"]
    assert "precisao_min" not in t and t["patrocinador_ativo"]["precisao_min"] == 0.6 and t["esg_a_construir"]["conferidas_min"] == 20
    fonte = Path("estudos/interceptador_esg_sombra.py").read_text(encoding="utf-8")
    assert '[not rot[c["cnpj_basico"]] for c in candidatas if c["classe"] == "esg_a_construir"' in fonte   # a régua do ESG a construir


def test_o_radar_so_le_fontes_abertas_e_a_noticia_prova_o_patrocinio():
    """Titular, 23/12/2026: «Noticias e midia devem ser o foco» e «sem bloqueio de robo». O radar parte da notícia e chega
    à empresa; lê só feeds, APIs e dados abertos, registra a recusa e nunca a contorna; grava só na pasta da sombra; a
    notícia ou a lista da Lei Rouanet faz da empresa um patrocinador ativo, com a prova."""
    fonte = Path("estudos/interceptador_esg_radar.py").read_text(encoding="utf-8")
    assert "sqlite3" not in fonte and "INSERT" not in fonte.upper().replace("INSERIR", "")
    assert re.search(r"PASTA = AQUI / \"interceptador_esg_sombra\"", fonte) and "def recusas" in fonte
    assert not re.search(r"(?i)2captcha|anticaptcha|capsolver|undetected|stealth|cloudscraper|playwright|selenium", fonte)
    spec = importlib.util.spec_from_file_location("radar_teste", Path("estudos/interceptador_esg_radar.py"))
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    U = R.Universo([{"cnpj_basico": "06142539", "razao": "JAEPEL PAPEIS E EMBALAGENS S.A", "fantasia": "", "natureza": "2054", "capital_social": "458679131"},
                    {"cnpj_basico": "22222222", "razao": "CAIXA DISTRIBUIDORA LTDA", "fantasia": "", "natureza": "2062", "capital_social": "9000000"},
                    {"cnpj_basico": "33333333", "razao": "RONALDO ALVES DE SOUZA LTDA", "fantasia": "", "natureza": "2062", "capital_social": "9000000"}])
    itens = [{"fonte": "feed:x", "url": "https://jornal/1", "titulo": "Festival em Goiânia",
              "texto": "O festival tem patrocínio da Jaepel, com apoio da Caixa e do cantor Ronaldo Alves."}]
    achados, _ = R.achados_de(itens, U)
    assert [(a["cnpj_basico"], a["url"]) for a in achados] == [("06142539", "https://jornal/1")] and "Jaepel" in achados[0]["trecho"]
    prm = P.parametros()
    n = P.nota(P.Empresa(cnpj_basico="06142539", razao="JAEPEL", uf="GO", capital=1e6, sinais={"patrocinio_noticia": True}), [1e5] * 9, ANO, prm)
    assert n["prova_de_patrocinio"] and P.classe(n, prm) == "patrocinador_ativo"
    so_rouanet = P.nota(P.Empresa(cnpj_basico="06142539", razao="JAEPEL", uf="GO", capital=1e6, sinais={"incentivador_rouanet": True}), [1e5] * 9, ANO, prm)
    assert not so_rouanet["prova_de_patrocinio"]          # a lista do SALIC soma pontos, mas sozinha não prova o patrocínio de hoje
    # 23/12/2026: a notícia só prova se for recente (até 2 anos) e com o patrocínio em Goiás
    from datetime import date as _d
    base = {"tipo": "noticia", "titulo": "Festival em Goiânia", "trecho": "patrocínio da Jaepel"}
    assert P.prova_de_noticia_valida({**base, "data": "Mon, 21 Dec 2026 10:00:00 GMT"}, _d(2026, 12, 23), prm)
    assert not P.prova_de_noticia_valida({**base, "data": "Fri, 15 Dec 2017 10:00:00 GMT"}, _d(2026, 12, 23), prm)      # antiga
    assert not P.prova_de_noticia_valida({**base, "data": ""}, _d(2026, 12, 23), prm)                                    # sem data
    assert not P.prova_de_noticia_valida({"tipo": "noticia", "titulo": "Corinthians e a Neo Química Arena", "trecho": "naming rights",
                                          "data": "Tue, 22 Dec 2026 10:00:00 GMT"}, _d(2026, 12, 23), prm)                 # fora de Goiás
    assert "prova_de_noticia_valida(r, hoje, prm)" in Path("estudos/interceptador_esg_sombra.py").read_text(encoding="utf-8")


def test_o_radar_le_o_texto_inteiro_so_onde_o_robots_libera():
    """Titular, 24/12/2026: «Instalar» (a newspaper4k no radar). A newspaper4k só separa o texto da página que o Leitor já
    baixou (nunca baixa sozinha); antes de abrir a página da notícia, o robots.txt do jornal manda: o que ele não libera
    fica de fora e entra nas recusas; a notícia de patrocínio que o feed trouxe pela metade é lida inteira."""
    fonte = Path("estudos/interceptador_esg_radar.py").read_text(encoding="utf-8")
    assert "newspaper4k==" in Path("pyproject.toml").read_text(encoding="utf-8")
    assert "newspaper4k==" in Path(".github/workflows/sombra-interceptador-esg.yml").read_text(encoding="utf-8")
    assert re.search(r"\.download\(input_html=corpo", fonte) and ".download()" not in fonte
    spec = importlib.util.spec_from_file_location("radar_teste_n4k", Path("estudos/interceptador_esg_radar.py"))
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)

    class LeitorFalso(R.Leitor):
        def __init__(self) -> None:
            super().__init__()
            self.pedidos: list[str] = []

        def ler(self, url: str, tempo: int = 25, limite: int = 3_000_000) -> tuple[int, str, str]:
            self.pedidos.append(url)
            if url.endswith("/robots.txt"):
                return 200, url, "User-agent: *\nDisallow: /fechado/\n"
            corpo = "<html><body><nav>Menu Esporte Política</nav><article><h1>Festival</h1>" + "<p>O festival em Goiânia reuniu famílias. " * 20 \
                + "Os patrocinadores são a Jaepel e a Sicoob.</p></article><aside>Leia também: Caixa abre vagas</aside></body></html>"
            self._conta(url, "200")
            return 200, url, corpo

    R.ROBOS.clear()
    L = LeitorFalso()
    aberto = {"fonte": "feed:x", "url": "https://jornal.go/aberto/1", "titulo": "Festival tem patrocínio", "texto": "O festival tem patrocínio de…"}
    fechado = {"fonte": "feed:x", "url": "https://jornal.go/fechado/2", "titulo": "Outro", "texto": ""}
    completo = {"fonte": "feed:x", "url": "https://jornal.go/aberto/3", "titulo": "Chuva", "texto": "x" * 500}
    conta = R.ler_textos(L, [aberto, fechado, completo], 2, 1)
    assert "https://jornal.go/fechado/2" not in L.pedidos and "https://jornal.go/aberto/3" not in L.pedidos
    assert conta["robots_nao_libera"] == 1 and "jornal.go" in R.Leitor.recusas(L)
    assert "Jaepel" in aberto["texto"] and len(aberto["texto"]) > 400


def test_o_patrocinador_ativo_pela_afinidade_exige_um_sinal_da_propria_empresa():
    """Titular, 24/12/2026: «Aplicar no Interceptor». A lista da Lei Rouanet (e o site) somam pontos, mas sozinhos não fazem
    o patrocinador ativo: pela afinidade, a empresa precisa de pelo menos um sinal próprio (instituto, programa social,
    página de ESG, relatório, patrocínio declarado, projeto em Goiás, notícia de patrocínio, Pacto Global, CVM ASG ou
    Pró-Ética). A conta antiga fica ao lado da nova nas medidas até o relatório final."""
    prm = P.parametros()
    assert prm["classes"]["patrocinador_ativo"]["sinal_proprio_exigido"] is True
    so_lista = {"total": 70.0, "afinidade": 30.0, "capacidade": 20, "potencial": 5, "prova_de_patrocinio": False, "sinais_proprios": []}
    assert P.classe(so_lista, prm) != "patrocinador_ativo"
    assert P.classe({**so_lista, "sinais_proprios": ["instituto"]}, prm) == "patrocinador_ativo"
    n = P.nota(P.Empresa(cnpj_basico="1", razao="X", uf="GO", capital=1e9, sinais={"incentivador_rouanet": True, "site": "https://x"}), [1e5] * 9, ANO, prm)
    assert n["sinais_proprios"] == []
    n2 = P.nota(P.Empresa(cnpj_basico="1", razao="X", uf="GO", capital=1e9, sinais={"incentivador_rouanet": True, "pagina_esg": True}), [1e5] * 9, ANO, prm)
    assert n2["sinais_proprios"] == ["pagina_esg"]
    sombra = Path("estudos/interceptador_esg_sombra.py").read_text(encoding="utf-8")
    assert 'medidas["criterios_da_troca_sem_sinal_proprio"]' in sombra and '"sinal_proprio_exigido": False' in sombra
