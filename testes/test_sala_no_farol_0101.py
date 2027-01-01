"""R140 (titular, 01/01/2027): a Sala de controle é o último botão do Farol e mede o sistema inteiro; do Farol e dos bancos, só erro e falha."""
import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from eldorado.base.farol import entrega
from eldorado.base.painel import sala

PAGINA = Path("eldorado/base/painel/pagina")
T = datetime.now(timezone.utc).replace(microsecond=0)
LIVRO = {"id": "L-1", "titulo": "Edital de apoio a projetos culturais", "orgao": "Instituto Exemplo", "url": "https://exemplo.org/edital", "objeto": "Cultura", "etapa": "farol"}


def _le(nome: str) -> str:
    return (PAGINA / nome).read_text(encoding="utf-8")


def _site(pasta: Path, editais=(LIVRO,), casos=("L-1",), **troca) -> Path:
    """Um site pequeno com tudo o que cada ferramenta do Farol lê."""
    partes: dict[str, dict] = {}
    for _, _, arquivos in entrega.FERRAMENTAS:
        for arq, chaves in arquivos.items():
            partes.setdefault(arq, {"algo": 1}).update({c: [1] for c in chaves})
    partes["farol.json"].update(casos={c: {} for c in casos}, enquadramento=[{"editais": list(editais)}])
    partes["farol_gestao.json"]["acervo"] = {"itens": [{"id": "lei-1", "tem_texto": True}, {"id": "lei-2"}]}
    (pasta / "dados/leis").mkdir(parents=True)
    (pasta / "dados/leis/lei-1.json").write_text("{}")
    (pasta / "farol.html").write_text('<script src="farol.js?v=1"></script><script>window.X={js:["tela.js"]}</script>')
    for n in ("farol.js", "tela.js"):
        (pasta / n).write_text("1")
    for arq, v in partes.items():
        (pasta / "dados" / arq).write_text(json.dumps(troca.get(arq.split(".")[0], v)))
    return pasta


@pytest.fixture
def bancos(tmp_path):
    from eldorado.banco.biblioteca.esquema import abrir as ab
    from eldorado.banco.cerebro_db.esquema import abrir as ac

    return ab(tmp_path / "b.db"), ac(tmp_path / "c.db")


def _no_farol(b: sqlite3.Connection, lid: str, horas: float) -> None:
    em = (T - timedelta(hours=horas)).isoformat()
    b.execute("INSERT INTO livro (id, missao, chave, titulo, orgao, situacao, link_oficial, criado_em, atualizado_em) "
              "VALUES (?, 'oportunidades', ?, ?, 'Instituto Exemplo', 'em trabalho', 'https://exemplo.org/edital', ?, ?)", (lid, lid, f"Edital {lid}", em, em))
    b.execute("INSERT INTO passaporte (livro_id, fase, entrou_em) VALUES (?, 'farol', ?)", (lid, em))
    b.execute("INSERT INTO livro_dados (livro_id, validacao, validado_em, situacao_prazo, inscricao_fim, origem) VALUES (?, 'revisar', ?, 'aberta', ?, 'candidato')",
              (lid, em, (T + timedelta(days=30)).date().isoformat()))
    b.commit()


def _medir(bancos, raiz: Path, **k) -> dict:
    d = sala.montar(*bancos, raiz, [], agora=T, **k)
    return {**{x["id"]: x for x in d["instrumentos"]}, "detalhes": d["detalhes"], "etapas": {c["id"]: c["estado"] for c in d["compartimentos"]}}


def test_a_sala_e_o_ultimo_botao_do_farol_e_saiu_do_eldorado():
    menu, painel, farol, js = _le("amc-menu.js"), _le("dashboard.html"), _le("farol.html"), _le("farol-gestao.js")
    listas = [json.loads(x) for x in re.findall(r'"opcoes": (\[[^\]]+\])', menu)]
    assert [x[-1] == "Sala de controle" for x in listas] == ["Projetos e editais" in x for x in listas] and sum("Sala de controle" in x for x in listas) == 1
    assert re.search(r"const AREAS=\[(.+?)\];", js).group(1).endswith('["sala","Sala de controle"]')
    assert 'id="v-neural"' not in painel and 'id="v-neural"' in farol and "farol.html#sala" in painel and "farol.html#sala" in menu
    assert "sala-controle.js" in farol and '<script src="sala-controle.js"' not in farol                      # só é baixada quando a parte abre
    from eldorado.base.painel import dados
    assert {"sala-controle.js", "sala-controle.css", "github-pedido.js"} <= set(dados.VERSIONADOS)


def test_a_conferencia_acusa_arquivo_que_falta_vazio_ou_quebrado(tmp_path):
    r = entrega.conferir(_site(tmp_path / "bom"))
    assert {x["estado"] for x in r["ferramentas"]} == {"verde"} and not r["incompletos"] and r["ids"] == ["L-1"]
    assert json.loads((tmp_path / "bom/dados/farol_entrega.json").read_text())["entregues"] == 1
    s = _site(tmp_path / "ruim", ranking_apoiadores={"empresas": []}, oscs_processos={"erro": "não montou", "linhas": [1]}, oscs_fichas={})
    (s / "dados/farol_resultados.json").unlink()
    (s / "dados/oscs_emendas.json").write_text("{quebrado")
    (s / "dados/leis/lei-1.json").unlink()
    (s / "tela.js").unlink()
    ruins = {x["id"]: x["motivo"] for x in entrega.conferir(s, erros={"editais": "o enquadramento falhou"})["ferramentas"] if x["estado"] != "verde"}
    assert set(ruins) == {"ranking", "parcerias", "entidades", "resultados", "emendas", "leis", "telas", "editais"}
    assert "falta o arquivo" in ruins["resultados"] and "não abre" in ruins["emendas"] and "tela.js" in ruins["telas"] and "não montou" in ruins["parcerias"]


def test_o_que_chega_sem_orgao_ou_sem_ficha_e_acusado(tmp_path):
    editais = [{**LIVRO, "iguais": [{"id": "L-9"}]}, {**LIVRO, "id": "L-2", "orgao": " "}, {**LIVRO, "id": "L-3"}, {**LIVRO, "id": "L-4", "objeto": ""},
               {**LIVRO, "id": "L-5", "orgao": "", "etapa": "analise externa"}]                                 # ainda na esteira: andamento, não entrega
    r = entrega.conferir(_site(tmp_path, editais, ("L-1", "L-2", "L-4")), fora={"L-7": "só para prefeituras"}, dispensados={("L-4", "Objeto")})
    assert {x["id"]: x["falta"] for x in r["incompletos"]} == {"L-2": ["órgão"], "L-3": ["ficha do projeto"]}
    assert r["entregues"] == 5 and set(r["ids"]) == {"L-1", "L-2", "L-3", "L-4", "L-5", "L-9", "L-7"}                # o que não serve à associação chegou, e o Farol diz por quê


def test_o_orgao_certificado_entra_quando_o_livro_nao_tem():
    assert 'd.get("orgao") or c.get("Órgão / financiador")' in Path("eldorado/base/painel/enquadramento.py").read_text(encoding="utf-8")


def test_a_sala_acusa_o_validado_que_nao_chegou_e_da_o_tempo_de_publicar(bancos, tmp_path):
    for lid, h in (("L-1", 50), ("L-perdido", 20), ("L-de-agora", 0.5)):
        _no_farol(bancos[0], lid, h)
    e = entrega.conferir(_site(tmp_path / "site"))
    i = _medir(bancos, tmp_path, entrega=e)
    assert i["fa_entrega"]["valor"] == 1 and i["fa_entrega"]["estado"] == "amarelo" and "L-perdido" in i["fa_entrega"]["motivo"]
    assert [x["id"] for x in i["detalhes"]["farol"]["faltam"]] == ["L-perdido"] and i["etapas"]["farol"] == "amarelo"
    assert i["fa_ferramentas"]["valor"] == 0 and i["fa_ferramentas"]["estado"] == "verde"
    velha = {**e, "gerado_em": (T - timedelta(hours=9)).isoformat()}                                       # o site parou de ser refeito
    i = _medir(bancos, tmp_path, entrega=velha)
    assert i["fa_ferramentas"]["estado"] == "vermelho" and "9" in i["fa_ferramentas"]["motivo"]
    for de in ((T - timedelta(days=5)).isoformat(), "desconhecida"):                                       # página nova com livros velhos (C-03) não passa por em dia
        assert _medir(bancos, tmp_path, entrega={**e, "livros_de": de})["fa_ferramentas"]["estado"] == "vermelho"
    i = _medir(bancos, tmp_path, entrega={**e, "livros_de": (T - timedelta(hours=48)).isoformat()})
    assert i["fa_entrega"]["valor"] == 0 and "2 nova(s) à espera" in i["fa_entrega"]["motivo"]              # nunca «todas chegaram» quando não chegaram


def test_sem_a_conferencia_a_sala_diz_sem_leitura(bancos, tmp_path):
    for e in (None, {"motivo": "a conferência do Farol não respondeu"}):
        i = _medir(bancos, tmp_path, entrega=e)
        assert all(i[k]["valor"] is None and i[k]["estado"] == "cinza" and i[k]["motivo"] for k in ("fa_entrega", "fa_incompletas", "fa_ferramentas"))
        assert i["detalhes"]["farol"]["motivo"]


def test_a_producao_le_o_site_e_guarda_a_ultima_leitura(monkeypatch):
    monkeypatch.setattr(entrega, "_ULTIMA", {})
    monkeypatch.setattr(entrega, "_SEM_EMENDAS", [0])
    certa = {"gerado_em": T.isoformat(), "ferramentas": [{"id": "emendas", "nome": "Emendas", "estado": "verde", "motivo": "ok"}], "ids": ["L-1"], "incompletos": []}
    boa = json.dumps(certa).encode()

    def no_ar(url, metodo="GET"):
        if "onisciente" in url:
            raise OSError("fora do ar")
        return boa

    def caiu(url, metodo="GET"):
        raise OSError("sem rede")

    assert entrega.ler_publicada(abrir=caiu, agora=0)["motivo"].startswith("a conferência do Farol não respondeu")
    cores = [entrega.ler_publicada(abrir=no_ar, agora=100)["ferramentas"][0]["estado"] for _ in range(3)]
    assert cores == ["verde", "verde", "vermelho"]                                                          # a lista de emendas mora no site vizinho; uma queda da rede não acende
    d = entrega.ler_publicada(abrir=caiu, agora=100 + 59 * 60)
    assert d["ids"] == ["L-1"] and d["lido_em"] and d["ferramentas"][0]["estado"] == "verde"                # a guardada é a leitura boa, sem a marca
    for ruim in ({**certa, "gerado_em": None}, {**certa, "ferramentas": ["x"]}, {**certa, "incompletos": [{"id": "a"}]}, []):
        assert "motivo" in entrega.ler_publicada(abrir=lambda u, m="GET", r=ruim: json.dumps(r).encode(), agora=10**6)       # formato de outra versão não derruba a Sala
    assert "motivo" in entrega.ler_publicada(abrir=caiu, agora=100 + 61 * 60)
    vivo = Path("eldorado/base/painel/vivo.py").read_text(encoding="utf-8")
    assert "entrega = ler_publicada()" in vivo and "entrega=entrega" in vivo


def test_o_banco_com_defeito_e_acusado(bancos, tmp_path, monkeypatch):
    i = _medir(bancos, tmp_path)
    assert (i["bd_integridade"]["valor"], i["bd_integridade"]["estado"]) == (0, "verde") and [x["nome"] for x in i["detalhes"]["bancos"]] == ["Biblioteca", "Cérebro"]
    assert i["bd_copia"]["estado"] == "cinza"                                                              # nenhuma cópia: não se inventa número
    (tmp_path / "backups/livros").mkdir(parents=True)
    (tmp_path / "backups/livros/indice.json").write_text(json.dumps({"copias": [{"em": (T - timedelta(days=d)).isoformat()} for d in (12, 8)]}))
    bancos[1].execute("INSERT INTO alarme(aberto_em, modulo, gravidade, mensagem) VALUES (?, 'gravador', 'alta', 'evento recusado: achado sem título')", (T.isoformat(),))
    bancos[1].commit()
    i = _medir(bancos, tmp_path)
    assert (i["bd_copia"]["valor"], i["bd_copia"]["estado"]) == (8.0, "vermelho") and (i["bd_recusados"]["valor"], i["bd_recusados"]["estado"]) == (1, "amarelo")

    arq = tmp_path / "ruim.db"
    c = sqlite3.connect(arq)
    c.execute("CREATE TABLE t(a)")
    c.executemany("INSERT INTO t VALUES (?)", [("x" * 500,)] * 200)
    c.commit()
    c.close()
    d = bytearray(arq.read_bytes())
    d[4096 * 3:4096 * 5] = b"\xff" * 8192
    arq.write_bytes(d)
    ruim = sqlite3.connect(arq)
    r = {x["nome"]: x["estado"] for x in sala._bancos(ruim, bancos[1])}
    assert r == {"Biblioteca": "vermelho", "Cérebro": "verde"}
    cheio, preso = tmp_path / "preso.db", sqlite3.connect(tmp_path / "preso.db", isolation_level=None)
    preso.execute("CREATE TABLE t(a)")
    preso.execute("BEGIN EXCLUSIVE")
    assert sala._bancos(sqlite3.connect(cheio, timeout=0), bancos[1])[0]["estado"] == "cinza"               # ocupado não é defeito


def test_a_sala_nao_mede_agenda_nem_prazo(bancos, tmp_path):
    """«Não é para criar coisas por criar nem monitorar agendas ou processos, quero apenas conferencias de erros e falhas»."""
    assert sala.ETAPAS["farol"] == ["fa_entrega", "fa_incompletas", "fa_ferramentas"] and "fa_fecham_7d" not in Path("eldorado/base/painel/sala.py").read_text(encoding="utf-8")
    i = _medir(bancos, tmp_path)
    novos = [x for k, x in i.items() if k.startswith(("fa_", "bd_"))]
    assert len(novos) == 6 and all(x["classe"] == "falha" and x["faixa"] for x in novos)
    assert "fa_fecham_7d" not in _le("sala-controle.js")


def test_a_conferencia_do_navegador_nao_guarda_falha_que_passou():
    """Uma queda de internet não deixa a Sala acesa por sete dias, e a falha de gravar no Drive só sai com uma gravação boa."""
    js, s = _le("farol-gestao.js"), _le("sala-controle.js")
    olha = js[js.index("async function olhaDrive()"):].split("\n", 1)[0]
    assert "kGravou" not in olha and js.count("grava(kGravou,") == 2 and "ler(kGravou)||dr.erro" in js
    for parte in ("Dados do Farol", "Sala de controle: carregar", "Empresas e Entidades: carregar", "Projetos e editais"):
        assert f'abriu("{parte}")' in js and f'anota("{parte}",e,1)' in js
    assert "ResizeObserver loop" in js and '$("nv-holo").style.display==="block"' in js and "#nv-mapa-ficha.aberta" in js       # o Esc fecha a janela, e não a Sala
    assert s.count("requestAnimationFrame(desenharCeu)") == 1 and "cancelAnimationFrame(pedido)" in s and '$("nv-token").innerHTML=ajudaToken()' in s
