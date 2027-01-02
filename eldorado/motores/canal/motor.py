"""O motor genérico de canal: um motor é uma CONFIGURAÇÃO (um arquivo TOML), sem código próprio.

A cada passagem, para cada fonte: acessa pela escada; vigia (página sem mudança não é relida); descobre as pistas pela
forma da fonte; pré-filtra pelo léxico; não entrega de novo; lê o documento oficial (texto literal, nunca o binário);
entrega o achado; e aprende com o retorno da Pertinência. Uma fonte com problema nunca derruba o motor: vira registro.
"""
from __future__ import annotations

import hashlib
import html
import itertools
import re
import tomllib
import unicodedata
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ...base.nucleo.contratos import Achado, Descricao, Motor, Plano, Retorno, Saude
from ..acesso.api import DegrauAPI
from ..acesso.arquivo_web import DegrauArquivo
from ..acesso.escada import Bloqueado, Escada, Indisponivel, Pendente
from ..acesso.leve import DegrauLeve
from ..acesso.local import DegrauLocal
from ..acesso.navegador import DegrauLightpanda, DegrauNavegador
from ..descoberta import arquivos_web, dados_abertos, edicoes, estrutura_site, vigilancia
from ..descoberta.metabusca import Metabusca
from ..descoberta.municipios import citados, na_pergunta
from ..descoberta.palavras_de_entrada import (  # noqa: F401
    CHAMADA_A_ENTIDADES,
    CHAMADA_DE_FOMENTO,
    EXPRESSOES,
    chama_edital,
    chama_entidades_ou_projetos,
    sem_falsos_barrados,
)
from ..descoberta.pistas import Pista
from ..leitura import leitores
from ..leitura.pdf import LeitorPDF
from ..leitura.prazo_vigente import DIZ_O_COMECO, DIZ_O_FIM, DO_COMECO_AO_FIM, PODE_TER_VOLTADO, Duvida, prazo_duvidoso, prazo_vigente
from .estado import NAO_ABRIU_DIAS, EstadoMotor

DOCUMENTO = re.compile(r"(?i)(?:\.(pdf|docx?|xlsx?|ods|odt|pptx|zip|7z|rar)|/pdf/?)(?:$|\?)")   # 08/11: ".../123/pdf" (APIs de legislação)
VISTA_PLONE = re.compile(r"(?i)(\.(?:pdf|docx?|xlsx?|ods|odt|pptx))/view/?$")   # 08/11/2026: "arquivo.pdf/view" → "arquivo.pdf"
# 08/11/2026 (parecer dos motores): o texto de link que não diz o que é ("Clique aqui e leia o edital", "Saiba mais sobre
# ...", "Doacao de bens.PDF") não é título de oportunidade. Na página, o link genérico é menu ou chamada de notícia e sai na
# entrada; no documento (PDF), o título vem da primeira linha do próprio documento que diz o que ele é.
TITULO_GENERICO = re.compile(r"(?i)^\s*(clique|clicando|leia|saiba|veja|confira|acesse|acessar|baixe|baixar|download|"
                             r"mais informa|ver mais|ler mais|aqui\b|link\b|anexo\s*[ivx\d]*\s*$|"
                             r"[\w ._-]{1,160}\.(pdf|docx?|odt|xlsx?)\s*$)")
NOME_DE_ARQUIVO = re.compile(r"(?i)^\s*[\w ._-]{1,160}\.(pdf|docx?|odt|xlsx?)\s*$")   # o título é o nome do arquivo: o link se lê
PAGINA_VAZIA = re.compile(r"(?i)(nenhum|n[ãa]o (h[áa]|existem?|foram encontrad[oa]s?)|sem)\s+(\w+\s+){0,3}(edital|editais|chamamentos?|registros?|"
                          r"resultados?|publica[çc][õo]es|itens|documentos?|arquivos?|dados|oportunidades)|\b0 (editais|resultados|registros)")
LINHA_DE_TITULO = re.compile(r"(?i)\b(edital|chamamento|chamada p[úu]blica|sele[çc][ãa]o|aviso|pr[êe]mio|doa[çc][ãa]o|credenciamento|"
                             r"cadastr|destina[çc][ãa]o)\b")


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CfgMotor(_Base):
    id: str
    nome: str
    categoria: str
    finalidade: str
    canal: Literal["api", "diario", "paginas", "portal"] = "paginas"
    uf: str | None = None
    orgao: str | None = None
    # a reorganização da titular (19/10/2026): a categoria do estudo e os nomes que o motor já teve ou os motores que ele
    # reúne; o histórico desses nomes é lido como do próprio motor (o motor leva o aprendizado dos que reúne)
    categoria_estudo: Literal["EXE", "JUD", "LEG", "POR", "IA"] | None = None
    tipo_finalidade: Literal["descoberta", "recorrencia"] = "descoberta"   # oportunidades novas, ou as edições de programas conhecidos
    destino: Literal["biblioteca", "especial"] = "biblioteca"   # especial: o motor entrega empresas e incentivos (a base Especial)
    nomes_anteriores: list[str] = Field(default_factory=list)
    # 09/11/2026 (titular, a organização dos 43 motores, R50): a posição do motor (1 a 43, a ordem de config/motores_previstos.json)
    # e o grupo (Diários oficiais, Legislativo, Judiciário, Ministério Público, Tribunais de Contas, Executivo municipal...)
    numero: int | None = Field(None, ge=1, le=99)
    grupo: str | None = None
    # 24/12/2026 (titular: «Aplicar assim», R70): o papel do motor. busca = o achado pode virar livro; acompanha (o Legislativo e
    # as leis de incentivo) e vigia (a fonte que não publica edital) = lido todo dia, e o achado é registrado sem criar livro;
    # claude = a lista só abre no navegador, e o Claude a lê na verificação externa ([claude]); pausa = o endereço saiu do ar
    papel: Literal["busca", "acompanha", "vigia", "claude", "pausa"] = "busca"
    papel_motivo: str | None = None


class CfgPaginacao(_Base):
    inicio: int = 1
    maximo: int = Field(50, ge=1, le=1000)    # 27/10/2026: até o fim real (o total ou a página vazia), não 5 páginas
    total: str | None = None                  # onde está o total de páginas na resposta (jmespath)
    passo: int = Field(1, ge=1)               # 17/11/2026 (C-20): o tamanho da página — {deslocamento} = (página − início) × passo


class CfgElo(_Base):
    """Um elo da leitura em cadeia (descoberta/cadeia.py)."""
    formato: Literal["json", "html", "atos", "linhas"]
    itens: str = ""                         # jmespath (json), seletor CSS (html) ou o padrão dos cabeçalhos (atos; vazio = o padrão)
    campos: dict[str, str] = Field(default_factory=dict)
    url: str | None = None
    filtro: dict[str, str] = Field(default_factory=dict)
    limite: int = Field(5000, ge=1, le=20000)   # 27/10/2026: o diário lido até a última matéria (antes, 300)
    corpo: dict[str, str] = Field(default_factory=dict)


class CfgPistaCadeia(_Base):
    """Como os campos do último elo viram a pista: modelos com {campo}."""
    titulo: str
    link: str
    resumo: str | None = None
    texto: str | None = None             # o texto do ato já lido (o motor não baixa de novo o documento inteiro)


class CfgFonte(_Base):
    """Uma fonte. No endereço: {hoje:%Y%m%d}, {hoje-1:%d-%m-%Y}, {hoje+500:%Y%m%d}, {pagina} e cada chave de `valores`
    (uma consulta por combinação de valores)."""
    nome: str
    url: str
    tipo: Literal["pagina", "feed", "mapa", "wordpress", "ckan", "api", "metabusca", "wayback", "siconv", "cadeia"] = "pagina"
    seletor: str | None = None
    termos: str | None = None
    caminhos: dict[str, str] = Field(default_factory=dict)
    valores: dict[str, list[str | int]] = Field(default_factory=dict)
    paginacao: CfgPaginacao | None = None
    json_em: str | None = None                # o seletor EXATO do JSON dentro de uma página HTML
    exige_brasil: bool = False
    papel: Literal["principal", "alternativa"] = "principal"   # todo motor tem ao menos duas rotas: a principal e a alternativa
    cadeia: list[CfgElo] = Field(default_factory=list)          # tipo "cadeia": os elos, do primeiro (o endereço da fonte) ao último
    especial: dict[str, Any] = Field(default_factory=dict)      # destino especial: o mapa desta fonte (vale sobre o do motor)
    pista: CfgPistaCadeia | None = None
    # 02/01/2027 (item 6 do parecer): o diário numerado, na fonte em cadeia: onde está, em cada item da lista de edições, o número e a data
    # dela (como nos campos do primeiro elo). O Cérebro guarda a última edição, e o número pulado é cobrado até ser lido
    edicoes: dict[Literal["numero", "data"], str] = Field(default_factory=dict)
    # 08/11/2026: o filtro da fonte (campo → expressão): só seguem as pistas cujos campos casam — titulo, resumo, link ou
    # qualquer dado do item (orgao, uf, municipio, dono...). Ex.: o dono institucional de uma oportunidade do Mapa da Cultura.
    filtro: dict[str, str] = Field(default_factory=dict)
    # 09/11/2026 (R50, os motores reunidos): o destino e o léxico DESTA fonte, que valem sobre os do motor — o motor que reúne
    # outros mantém o filtro de cada fonte (o léxico do motor de origem) e a base de empresas (destino especial) dentro de
    # um motor da Biblioteca (o motor-gife reunido nos institutos empresariais)
    destino: Literal["biblioteca", "especial"] | None = None
    lexico: CfgLexico | None = None
    # 24/12/2026 (R70): num motor que só acompanha ou vigia, a fonte que ainda abre livro (o aviso do prazo das emendas)
    cria_livro: bool = False
    # 31/12/2026 (R70, «menos nas fontes que abrem edital ou chamamento»): no portal que mistura notícia e edital, só abre livro o título
    # que casa com esta expressão (o 4º edital participativo de emendas da Câmara de Goiânia entrou só como acompanhamento)
    cria_livro_se: str | None = None
    # 24/12/2026 (Mapa das OSC): o edital publicado num bloco que abre na própria página, sem link (o da LBV foi lido 44 vezes
    # sem o motor perceber); cada bloco com título de edital e inscrição no texto vira uma pista da própria página
    blocos_sem_link: bool = False
    # 25/12/2026: mudar este texto manda reler a página uma vez, mesmo sem mudança nela (quando o leitor do sistema melhora)
    releitura: str = ""
    # 31/12/2026 (Prosas): os outros sites cujos links também são da lista. A central de editais fica num subdomínio e abre cada edital em
    # prosas.com.br: só os links do próprio subdomínio contavam, e a lista vinha vazia
    links_de: list[str] = Field(default_factory=list)
    # 02/01/2027 (item 5 do parecer): os municípios que esta fonte cobre (a relação dos 246: cobertura_municipios.py). Na metabusca, entram na
    # pergunta no lugar de {municipios}, e só fica a página que cita um deles
    municipios: list[str] = Field(default_factory=list)
    # as perguntas em rodízio, uma por dia: a fonte é lida todo dia (R49), e o que muda é o assunto
    termos_do_dia: list[str] = Field(default_factory=list)
    exige_prazo: bool = False                 # o mesmo do léxico, só para esta fonte, com o resto do léxico do motor
    texto_da_pagina: bool | None = None       # 02/01/2027: o mesmo da leitura do motor, só para esta fonte (false: a página de quem só divulga)


class CfgAcesso(_Base):
    # o motor padrão: a escada completa (ela só sobe quando o degrau de baixo falha; ter todos não custa nada quando tudo
    # funciona e salva a leitura quando o site bloqueia ou só existe com script)
    degraus: list[Literal["api", "leve", "lightpanda", "patchright", "camoufox", "arquivo", "local"]] = [
        "api", "leve", "lightpanda", "patchright", "camoufox", "arquivo", "local"]
    intervalo_s: float = 1.0
    espera_seletor: str | None = None
    tentativas: int = Field(2, ge=1, le=3)
    # o tempo máximo de uma leitura do motor (24/10/2026: o motor das prefeituras levava mais de 19 min e segurava a
    # passagem inteira): passado o tempo, ele para entre uma fonte e outra e continua na próxima passagem (as fontes
    # lidas há mais tempo vêm primeiro)
    tempo_maximo_s: float = Field(1200, ge=30)   # 27/10/2026: 20 min por acionamento (+5 de folga na Regência)


class CfgLeitura(_Base):
    documentos: bool = True
    seguir_oficial: bool = False              # na página de divulgação, achar e ler o documento oficial do edital
    paginas_dos_achados: bool = False         # a página do achado como documento oficial (ex.: a íntegra da matéria do DOU)
    tabelas: Literal["nao", "uteis", "todas"] = "uteis"
    max_documentos: int = Field(20, ge=0, le=500)
    # 02/01/2027 (item 7 do parecer): nas fontes do tipo pagina, a própria página também pode ser o edital, e não só os links dela: com a chamada, o
    # público de entidades e o prazo aberto no texto, ela vira achado (descoberta/texto_do_financiador.py); só volta se a chamada ou o prazo mudar
    texto_da_pagina: bool = False


class CfgLexico(_Base):
    """termos: no título e no resumo (basta um); vetos: só no título; salvos: título que nunca é vetado.
    Um item com o prefixo "re:" é uma expressão; a comparação é sempre sem acento e sem distinguir maiúsculas."""
    termos: list[str] = Field(default_factory=list)
    vetos: list[str] = Field(default_factory=list)
    salvos: list[str] = Field(default_factory=list)
    termos_em: Literal["tudo", "titulo"] = "tudo"   # "titulo": em sites de notícias, o título de um edital diz que é edital
    # 08/11/2026 (parecer dos motores): os filtros de ENTRADA, antes de qualquer leitura ou entrega.
    # idade_maxima_dias: a pista com data conhecida (a publicação do WordPress, o lastmod do mapa do site, o feed, a data da
    # API) mais velha que isto não entra (o mapa do site reabria o acervo de anos; sem data, a pista entra).
    idade_maxima_dias: int | None = Field(None, ge=1, le=3650)
    # territorio: "goias" aplica na entrada a mesma regra territorial do portão (R27: a municipal PÚBLICA de cidade de outro
    # estado que não é capital não entra); "livre" não filtra (as privadas e as nacionais ficam sempre).
    # "goias_nacional" (24/12/2026, R70): além disso, não entra o edital de governo de outro estado nem de capital de fora
    territorio: Literal["livre", "goias", "goias_nacional"] = "livre"
    # 10/11/2026 (titular): exige_prazo — o site de divulgação lido pelo mapa do site só vira livro quando a página lida traz um
    # PRAZO DE INSCRIÇÃO VIGENTE (uma data perto de «inscrição/prazo/até/encerra», de hoje a ~1 ano); sem ele, a página não
    # entra (o mapa do site trazia centenas de editais antigos, sem título nem prazo, e cada um virava livro)
    exige_prazo: bool = False
    # 14/11/2026 (a análise externa em 3 grupos): vetos_endereco — o veto aplicado ao ENDEREÇO do achado (o blog, a notícia, o
    # estágio, a licitação moram no caminho do endereço, com título de arquivo ou genérico que o veto do título não pega)
    vetos_endereco: list[str] = Field(default_factory=list)
    # 10/12/2026 (verificação externa da fila inteira no Chrome): vetos_pagina — o veto aplicado ao TEXTO da página lida (a ficha
    # do agregador que diz «Status: Edital encerrado» ou «[Encerrado]», a ficha de outro território), quando o título não mostra
    vetos_pagina: list[str] = Field(default_factory=list)
    # 31/12/2026 (os descartes dos diários): vetos_inicio — o veto aplicado ao título JUNTO com o começo do ato. Nos diários o título é só
    # «Aviso de Chamamento Público Nº 3», e o objeto (a compra, a locação de imóvel, o resultado) está na primeira frase. Os salvos, que
    # olham só o título, não valem aqui
    vetos_inicio: list[str] = Field(default_factory=list)
    # 24/12/2026 (parecer dos motores, R70): exige_na_pagina — o ato ou a página lida só vira livro com uma destas expressões no
    # texto (nos diários, o chamamento ou a inscrição; o termo já firmado e a compra citavam o assunto e entravam)
    exige_na_pagina: list[str] = Field(default_factory=list)
    # 24/12/2026 (R70): barra_encerrada — o período de inscrição é lido ANTES de criar o livro; a página que só fala de inscrição
    # já vencida não entra (metade do que o Governo de Goiás trazia). Sem período legível, com reabertura ou contínuo, entra
    barra_encerrada: bool = False
    # 31/12/2026 (parecer dos motores, R27/R52): lugar_da_pagina — a prefeitura do interior de outro estado também sai quando só a ficha do
    # site de divulgação (o órgão, o título da página) ou o endereço dizem a cidade; lugar_poupa: o que fica mesmo assim
    lugar_da_pagina: bool = False
    lugar_poupa: list[str] = Field(default_factory=list)
    # 31/12/2026 (R70, «contínuo sem fim é aberto»): com exige_prazo, a página que diz inscrição em fluxo contínuo entra sem a data
    aceita_continuo: bool = False
    # 02/01/2027 (item 4 do parecer dos motores): entrada_comum — a lista única de palavras que chamam edital (descoberta/palavras_de_entrada.py)
    # vale além dos termos deste léxico, e as palavras soltas dela não barram. false, com o motivo: a lista da fonte é estreita de propósito
    entrada_comum: bool = True


CfgFonte.model_rebuild()        # 09/11/2026: o léxico por fonte (CfgLexico é declarado depois de CfgFonte)


class CfgNormas(_Base):
    """Seguir, na página de legislação, os links das normas mais recentes (onde estão de fato os prazos e limites)."""
    padrao: str = "resolucao|instrucao normativa|portaria|decreto"
    excluir: str = "aprovad|resultado|homolog|habilitad|governanca|diario[ _-]?oficial|\\bdoe\\b|edicao|_pag_"
    maximo: int = Field(3, ge=1, le=10)


class CfgExtracao(_Base):
    """A análise própria do motor: para cada item, as expressões que reconhecem o valor no SEU tipo de texto (o primeiro
    grupo é o valor; sem grupo, o trecho todo). nao_certificar: os itens que a extração genérica não deve tentar nesse
    tipo de fonte (no texto de uma lei, a "data do resultado" seria a data da própria lei)."""
    itens: dict[str, list[str]] = Field(default_factory=dict)
    nao_certificar: list[str] = Field(default_factory=list)


class CfgAlvo(_Base):
    """Um ponto de captação vigiado pelo motor do seu canal (estudo da titular, 19/10/2026): lido na janela prevista da
    próxima edição. A previsão é aprendida pelo próprio motor (os meses em que o alvo mudou); a configurada vale antes."""
    id: str
    nome: str
    enderecos: list[str] = Field(min_length=1)       # o primeiro que funciona é a rota; os outros, as alternativas
    orgao: str | None = None
    previsao_meses: list[int] = Field(default_factory=list)
    seletor: str | None = None                        # a região do conteúdo (portais grandes: os menus não entram)
    cria_livro_se: str | None = None                  # 31/12/2026: o mesmo da fonte (o título que abre livro num motor que só acompanha)


class CfgCanivete(_Base):
    """O motor padrão (titular, 23/10/2026): toda a caixa de ferramentas do plano ligada por padrão; um motor desliga o que
    não fizer sentido nele. As habilidades de leitura (OCR, leitor universal, navegador) estão na escada e na leitura;
    estas enriquecem cada achado (leitura/enriquecer.py)."""
    ligado: bool = True
    idioma: bool = True
    publicacao: bool = True
    datas: bool = True
    valores: bool = True
    metadados: bool = True
    texto_principal: bool = True
    arquivar: bool = True                   # arquivar no Wayback a página da oportunidade com prazo (a prova guardada)
    arquivar_por_execucao: int = Field(3, ge=0, le=20)
    ponte_br: bool = True                   # a ponte da HostGator (o IP brasileiro): na escada, depois dos degraus da nuvem
    # 08/11/2026 (R49): a segunda etapa de cada local — as subpáginas novas do domínio (o mapa do site; sem ele, o feed)
    subpaginas: bool = True
    subpaginas_janela_dias: int = Field(3, ge=1, le=30)
    subpaginas_por_dominio: int = Field(10, ge=1, le=50)

    def habilidades(self) -> tuple[str, ...]:
        return tuple(h for h in ("idioma", "publicacao", "datas", "valores", "metadados", "texto_principal") if getattr(self, h))


class CfgAprendizado(_Base):
    """O aprendizado mora dentro do motor (nunca no sistema); só o próprio motor (ou a titular) o altera."""
    licoes: list[str] = Field(default_factory=list)
    bloqueios_conhecidos: list[str] = Field(default_factory=list)
    alternativas_para_bloqueio: list[str] = Field(default_factory=list)
    rotas_que_falharam: list[str] = Field(default_factory=list)


class CfgMetrica(_Base):
    """A métrica da finalidade: ATINGE se leu dentro da cadência e entregou ao menos um achado aceito no período; NÃO
    ATINGE se ficou sem leitura além do dobro da cadência ou se todos os achados foram barrados."""
    cadencia_h: float = Field(24, gt=0)
    periodo_dias: int = Field(14, ge=1)
    # a fonte esporádica (25/10/2026): a finalidade é a vigilância sem erro (a fonte que só abre chamadas poucas vezes ao ano)
    esporadica: bool = False


class CfgPaginaDoClaude(_Base):
    nome: str
    url: str


class CfgClaude(_Base):
    """24/12/2026 (R70): as listas que só abrem no navegador, lidas pelo Claude na verificação externa. `depende`: o que falta
    da titular para a leitura começar (o cadastro, a assinatura, a confirmação humana); vazio, a página já vai no lote."""
    pagina: list[CfgPaginaDoClaude] = Field(default_factory=list)
    criterio: str = ""
    depende: str | None = None


class CfgPrograma(_Base):
    """A oportunidade é o próprio programa (incentivo fiscal, fundo, mecanismo permanente): o livro é relido sempre que
    a página oficial (a legislação, a norma vigente) muda, e o Cartório recertifica os itens a partir do texto oficial."""
    titulo: str
    orgao: str
    link_divulgacao: str
    link_oficial: str
    documentos: list[str]
    modalidade: str | None = None
    normas: CfgNormas | None = None
    extracao: "CfgExtracao | None" = None           # as regras de extração do texto das normas do programa (não valem para as outras fontes)


class CfgLegislacao(_Base):
    """As leis que regem o que o motor encontra (identificadores dos livros de leis da Biblioteca)."""
    leis: list[str] = Field(default_factory=list)
    notas: str | None = None


class Configuracao(_Base):
    motor: CfgMotor
    fonte: list[CfgFonte] = Field(default_factory=list)
    acesso: CfgAcesso = CfgAcesso()
    leitura: CfgLeitura = CfgLeitura()
    lexico: CfgLexico = CfgLexico()
    programa: CfgPrograma | None = None
    legislacao: CfgLegislacao = CfgLegislacao()
    extracao: CfgExtracao = CfgExtracao()
    alvo: list[CfgAlvo] = Field(default_factory=list)
    especial: dict[str, Any] = Field(default_factory=dict)   # destino especial: o mapa dos campos da empresa e do incentivo ({campo})
    canivete: CfgCanivete = CfgCanivete()
    aprendizado: CfgAprendizado = CfgAprendizado()
    metrica: CfgMetrica = CfgMetrica()
    claude: CfgClaude | None = None
    alvos: dict[str, Any] = Field(default_factory=dict)
    metas: dict[str, Any] = Field(default_factory=dict)
    agenda: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _aceitavel(self) -> "Configuracao":
        """O registro recusa motor sem finalidade ou sem nenhuma rota (fonte, alvo ou programa)."""
        if not self.motor.finalidade.strip():
            raise ValueError("motor sem finalidade")
        if not (self.fonte or self.alvo or self.programa):
            raise ValueError("motor sem nenhuma rota (fonte, alvo ou programa)")
        if self.motor.papel == "claude" and not (self.claude and self.claude.pagina):
            raise ValueError("motor lido pelo Claude sem nenhuma página ([claude])")
        if self.motor.papel != "busca" and not self.motor.papel_motivo:
            raise ValueError("motor com papel próprio sem o motivo (papel_motivo)")
        return self


DATA_MODELO = re.compile(r"\{hoje(?P<d>[+-]\d+)?(?::(?P<f>[^}]+))?\}")


def hoje_local() -> date:
    """A data de hoje no fuso do Brasil (as edições e os prazos são do horário de Brasília)."""
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


def preencher(modelo: str, hoje: date, valores: dict[str, Any] | None = None) -> str:
    """{hoje:%Y%m%d}, {hoje-1:%d-%m-%Y}, {hoje+500:%Y%m%d} e as chaves de `valores` ({pagina}, {mod}...)."""
    t = DATA_MODELO.sub(lambda m: (hoje + timedelta(days=int(m.group("d") or 0))).strftime(m.group("f") or "%Y-%m-%d"), modelo)
    for k, v in (valores or {}).items():
        t = t.replace("{" + k + "}", str(v))
    return t


def combinacoes(valores: dict[str, list], hoje: date) -> list[dict[str, str]]:
    """Cada combinação de `valores`, com os modelos de data preenchidos; sem valores, uma combinação vazia."""
    return [dict(zip(valores, (preencher(str(v), hoje) for v in c), strict=True)) for c in itertools.product(*valores.values())]


# 24/12/2026: a fonte que pede a edição de ontem pelo endereço só a pede dois dias: a que não abriu nesse prazo se perdia (18 edições do
# Diário Oficial da União, de 26/11 a 21/12). O endereço que não abriu fica na fila da fonte (estado.abrir_fila), por até 45 dias, e a cada
# dia a leitura pede mais POR_LER_POR_VEZ deles, depois de ler a edição do dia: a volta não vira uma centena de pedidos ao mesmo site.
# Com o site lento (em 23/11 duas consultas levaram 13 min), a fila espera o dia seguinte: senão os 20 min do motor iam só em listas, sem
# entregar um ato, e as mesmas listas eram pedidas de novo a cada passagem.
EDICAO_DE_ONTEM = re.compile(r"\{hoje-1:[^}]*%d")
UM_DIA = re.compile(r"\{hoje(?:-1)?:[^}]*%d")                 # um só no endereço: a lista das edições daquele dia (dois: a busca num intervalo)
POR_LER_POR_VEZ = 6
POR_LER_ATE_S = 120                          # a leitura da fonte, com as listas do dia, que já passou disto não pede mais nada da fila
POR_LER_DIAS = 45
PAGINAS_POR_GRUPO = 6                        # 02/01/2027: as páginas abertas por dia em cada busca por grupo de cidades
BUSCADOR_RESPONDEU = re.compile(r"(?:searxng|ddgs-\w+): (?:[1-9]\d* pista|0 pista\(s\), 0 nova\(s\)$)")     # um buscador geral olhou
RELER = "páginas fora da fila: reler"         # 02/01/2027: a assinatura da lista que tem página que não abriu e não coube na fila
FALHAS_NA_FILA, FALHAS_NA_LISTA = 3, 20      # as falhas seguidas que calam, no acionamento, o site que abriu outra página, e a lista que mudou
DE_NOVO_POR_VEZ = 12                         # 02/01/2027: as páginas que não abriram, pedidas de novo por acionamento do motor


ANO_NO_CAMINHO = re.compile(r"(?<!\d)20\d\d(?!\d)")
SO_O_ANO = re.compile(r"\{hoje(?:[+-]\d+)?:%Y\}")
PAGINA_AUSENTE = re.compile("(?is)<(title|h1)\\b[^>]*>[^<]{0,120}(?:p[áa]gina n[ãa]o (?:foi )?(?:encontrada|localizada)|page not found|\\b404\\b)")


def enderecos_do_ano(modelo: str, hoje: date) -> list[str]:
    """24/12/2026: o endereço que leva o ano («…/edital-2026-pnab/», «…/editais/{hoje:%Y}»), do ano mais novo ao mais antigo que
    vale ler. O ano escrito na configuração já passou: primeiro a página do ano corrente (sem isto o motor vigiaria a de 2026
    para sempre, «sem mudança», e perderia a de 2027). O ano vem do modelo de data: a do ano anterior é a reserva enquanto a
    nova não é publicada (na virada, a listagem de 2026 ainda tem edital aberto). Sem ano no caminho, ou com a data inteira:
    só o próprio endereço."""
    from urllib.parse import urlsplit
    atual = preencher(modelo, hoje) if "{hoje" in modelo else modelo
    caminho = urlsplit(atual).path
    anos = [int(a) for a in ANO_NO_CAMINHO.findall(caminho)]
    if not anos or ("{hoje" in modelo and not SO_O_ANO.search(modelo)):
        return [atual]
    escrito = max(anos)
    candidatos = {escrito, escrito - 1} if "{hoje" in modelo else {escrito, *(a for a in (hoje.year, hoje.year - 1) if a > escrito)}
    return [atual.replace(caminho, re.sub(rf"(?<!\d){escrito}(?!\d)", str(ano), caminho), 1) for ano in sorted(candidatos, reverse=True)]


def modelos_da_virada(modelo: str, hoje: date) -> list[str]:
    """02/01/2027 (parecer dos motores): a lista que leva o ano depois do «?» («…?ano={hoje:%Y}») responde em 1º de janeiro, mas vazia, e o
    que saiu nos últimos dias de dezembro só está na do ano anterior (a edição de 31/12 do Diário de Goiânia se perdia). Ali a do ano
    anterior não é reserva: durante todo janeiro as duas são lidas. Nos outros meses, ou com o mês e o dia no endereço: só a do ano."""
    if hoje.month != 1 or "{hoje:%Y}" not in modelo.partition("?")[2] or {m.group(0) for m in DATA_MODELO.finditer(modelo)} != {"{hoje:%Y}"}:
        return [modelo]
    return [modelo, modelo.replace("{hoje:%Y}", str(hoje.year - 1))]


def _agora() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _dia_local(quando: Any) -> date | None:
    """O dia de Brasília de uma hora gravada; sem hora: None."""
    try:
        return datetime.fromisoformat(str(quando)).astimezone(ZoneInfo("America/Sao_Paulo")).date()
    except ValueError:
        return None


def _para_data(data: Any) -> date | None:
    """A data de uma pista (ISO, aaaa/mm/dd, dd/mm/aaaa, aaaammdd ou a do e-mail/RSS); desconhecida: None."""
    if not data:
        return None
    s = str(data).strip()
    try:
        if re.match(r"\d{4}[-/]\d{2}[-/]\d{2}", s):
            return date(int(s[:4]), int(s[5:7]), int(s[8:10]))
        if re.match(r"\d{2}/\d{2}/\d{4}", s):
            return date(int(s[6:10]), int(s[3:5]), int(s[:2]))
        if re.fullmatch(r"\d{8}(\d{6})?", s):
            return date(int(s[:4]), int(s[4:6]), int(s[6:8]))
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(s).date()
    except (ValueError, TypeError, IndexError):
        return None


def _idade_dias(data: Any) -> int | None:
    """A idade, em dias, de uma data de pista; desconhecida: None."""
    d = _para_data(data)
    return (hoje_local() - d).days if d else None


def _data_iso(data: Any) -> str | None:
    """08/11/2026: a data de publicação do achado sempre em ISO (aaaa-mm-dd). Antes ia o começo do texto da fonte
    ("Mon, 03 No", "05/11/2026", "2026/08/27"), e o Cartório perdia a edição (o ano é lido dos 4 primeiros caracteres)."""
    d = _para_data(data)
    return d.isoformat() if d else None


_MESES = {m: i for i, m in enumerate(("janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro",
                                        "outubro", "novembro", "dezembro"), 1)}


def _data_da_pagina(html: bytes | str | None, url: str) -> str | None:
    """08/11/2026: a data de publicação da página de divulgação (htmldate, a mesma do canivete), para a pista que veio sem
    data (as listas de links e as buscas HTML não trazem a data da notícia)."""
    if not html:
        return None
    try:
        from ..leitura.enriquecer import publicacao
        return publicacao(html.decode("utf-8", errors="replace") if isinstance(html, bytes) else html, url)
    except Exception:  # noqa: BLE001 — sem a data, a pista segue como antes
        return None


_MES_CURTO = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}


def _prazo_no_titulo(titulo: str) -> date | None:
    """O prazo que o próprio título declara ("até 22 de out. de 2026", "até o dia 5 de novembro de 2026", "até 30/11/2026");
    sem prazo no título: None."""
    s = _sem_acento(titulo)
    m = re.search(r"ate (?:o dia )?(\d{1,2})o? de ([a-z]{3})[a-z]*\.? de (\d{4})\b", s) or \
        re.search(r"ate (?:o dia )?(\d{1,2})/(\d{1,2})/(\d{4})\b", s)
    if not m:
        return None
    try:
        mes = int(m.group(2)) if m.group(2).isdigit() else _MES_CURTO.get(m.group(2))
        return date(int(m.group(3)), mes, int(m.group(1))) if mes else None
    except ValueError:
        return None


def _variantes_do_endereco(link: str) -> list[str]:
    """O endereço e as formas equivalentes: com e sem www., com e sem a barra final, http e https (o próprio primeiro)."""
    m = re.match(r"(?i)^(https?)://(www\.)?([^/?#]+)(.*)$", link or "")
    if not m:
        return [link]
    resto = m.group(4)
    sem_barra = resto.rstrip("/") if resto not in ("", "/") else resto
    com_barra = (resto + "/") if resto and not resto.endswith("/") and "?" not in resto and "#" not in resto else resto
    restos = {resto, sem_barra, com_barra}
    saida = [link]
    for esquema in ("https", "http"):
        for www in ("www.", ""):
            for r in restos:
                v = f"{esquema}://{www}{m.group(3)}{r}"
                if v not in saida:
                    saida.append(v)
    return saida


def _datar_pela_pagina(pista: Pista, html: bytes | str | None) -> None:
    """Dá à pista sem data a data de publicação lida na página. Não vale para o alvo vigiado: a data do portal não é a data
    de uma edição (viraria edição falsa no selo e na previsão do Cartório)."""
    if pista.data or str(pista.origem or "").startswith("alvo "):
        return
    data = _data_da_pagina(html, pista.link)
    if data:
        pista.data, pista.extra = data, {**(pista.extra or {}), "data_lida_na_pagina": True}


def orgao_real(orgao: str | None, motor: str) -> str | None:
    """17/11/2026 (C-11): o órgão do achado nunca é o nome do próprio motor — nos agregadores o alvo traz o site como órgão
    e o livro nascia com o agregador no lugar do financiador (13 livros). Sem o financiador, o órgão fica vazio."""
    if not orgao:
        return None
    sa = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().split("—")[0].strip()  # noqa: E731
    return None if sa(orgao).startswith(sa(motor)) or sa(motor).startswith(sa(orgao)) else orgao


def _mesmo_site(a: str | None, b: str | None) -> bool:
    """O mesmo endereço ou o mesmo órgão por trás dele: www.tjgo.jus.br e corregedoria.tjgo.jus.br."""
    x, y = ((urllib.parse.urlsplit(u or "").hostname or "").split(".")[-3:] for u in (a, b))
    return bool(x) and x == y


def _prazo_estruturado_vigente(pista) -> bool:
    """17/11/2026 (relatório de aprendizado de 16/11): o prazo que a própria fonte informa (o fim da inscrição na API, em
    pista.extra["fim"]) vale antes do texto — o Agente Cultural tinha 2 chamamentos de Goiás abertos e não entregava nenhum,
    porque o prazo vinha num campo da API e não no texto da página."""
    fim = (getattr(pista, "extra", None) or {}).get("fim")
    if isinstance(fim, dict):
        fim = fim.get("date")
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)|(\d\d)/(\d\d)/(20\d\d)", str(fim or ""))
    if not m:
        return False
    data = f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m.group(1) else f"{m.group(6)}-{m.group(5)}-{m.group(4)}"
    return data >= hoje_local().isoformat()[:10]


def _texto_simples(conteudo: bytes | str | None) -> str:
    """O texto da página, sem o código (para procurar o prazo)."""
    from selectolax.lexbor import LexborHTMLParser
    arvore = LexborHTMLParser(conteudo.decode("utf-8", errors="replace") if isinstance(conteudo, bytes) else conteudo or "")
    for no in arvore.css("script, style, nav, aside, footer"):
        no.decompose()
    return arvore.body.text(separator="\n", strip=True) if arvore.body else ""


def _prazo_vigente_no_texto(texto: str, horizonte_dias: int = 400, publicado: str | None = None) -> date | None:
    """10/11/2026: o prazo de inscrição vigente no texto, de hoje a horizonte_dias. 02/01/2027: a leitura mora em leitura/prazo_vigente.py (a data
    na linha de baixo do rótulo, seis línguas, e nunca a data de publicação, resultado, recurso ou evento)."""
    return prazo_vigente(texto, hoje_local(), horizonte_dias, publicado)


def _pergunta_do_prazo(texto: str, publicado: str | None = None) -> date | Duvida | None:
    """02/01/2027: a pergunta do exige_prazo tem três respostas: o prazo lido, o prazo duvidoso (a página entra, com a marca para conferir) e nenhum."""
    return _prazo_vigente_no_texto(texto, publicado=publicado) or prazo_duvidoso(texto, hoje_local(), publicado=publicado)


# 31/12/2026 (a revisão dos filtros): o veto com «duvidoso:» na frente usa uma palavra que também aparece em edital bom («capacitação»,
# «bolsa», «compra de alimentos»). Ele não vale quando o título (ou o começo do ato, em vetos_inicio) chama ou seleciona entidades, ou quando
# abre edital de projetos ou de fomento (a PNAB, o patrocínio, a subvenção, o Fundo do Idoso), que quase nunca diz «entidade» no título.
# Quando o motor precisa de uma exceção só dele, ela vai entre colchetes: «duvidoso[pecuniari|13.019]:re:/licitacao/» também não vale com
# esse trecho no título (o edital da prefeitura e o da vara raramente dizem no título que chamam entidades)
DUVIDOSO = "duvidoso:"
_DUVIDOSO_PROPRIO = re.compile(r"duvidoso\[(.+?)\]:(?=re:|\S)")
# 31/12/2026 (R70): o contínuo dito da inscrição; o «contínuo» solto (o serviço, a formação) não vale por prazo
_INSCRICAO_CONTINUA = re.compile(r"(?:inscric|prazo|submiss|propost)[^.;\n]{0,60}(?:fluxo|carater) continuo"
                                 r"|fluxo continuo[^.;\n]{0,60}(?:inscric|prazo|submiss|propost)"
                                 r"|inscric(?:ao|oes) (?:permanentes?|continuas?)\b")

RELACIONADAS = re.compile(r"(?i)\b(?:conte[úu]dos?|not[íi]cias|posts|mat[ée]rias|artigos|publica[çc][õo]es) relacionad[oa]s?\b")
_INSCRICAO_COM_DATA = re.compile(r"(?i)(?:inscri[çc]|prazo|prorrog|encerra|at[ée] )[^\n]{0,80}?(?:\d{1,2}/\d{1,2}/\d{4}|\d{1,2}º? de [a-zç]+ de \d{4})")


def _sem_relacionadas(texto: str) -> str:
    """O texto sem o bloco de notícias relacionadas. A mesma expressão no menu ou no alto da página não corta o edital que vem depois:
    só é o bloco quando o edital já passou (a inscrição com data ficou para trás, ou já se leu mais da metade do texto). No meio da
    página, sai só a lista de chamadas, e o resto do edital continua."""
    for m in RELACIONADAS.finditer(texto):
        inicio, no_fim = m.start(), m.start() * 2 >= len(texto)
        if _INSCRICAO_COM_DATA.search(texto[:inicio]) or (no_fim and inicio >= 400):
            return texto[:inicio] if no_fim else texto[:inicio] + "\n" + texto[m.end() + 1500:]
    return texto


def _cita_data_recente(texto: str, limite_dias: int) -> bool:
    """O texto cita uma data dentro da janela (ou futura: o prazo de inscrição)? A trava contra a data errada da página:
    a notícia antiga só cita datas antigas; a página nova (ou republicada) cita o prazo de agora."""
    hoje = hoje_local()
    s = _sem_acento(texto or "")[:200000]
    for m in re.finditer(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b|\b(\d{1,2})o? de (" + "|".join(_MESES) + r") de (\d{4})\b", s, re.I):
        try:
            d = date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m.group(1) else \
                date(int(m.group(6)), _MESES[m.group(5).lower()], int(m.group(4)))
        except ValueError:
            continue
        if -3 * 366 <= (hoje - d).days <= limite_dias:
            return True
    return False


def _prefeitura_de_outro_estado(url: str) -> bool:
    """O endereço de prefeitura/câmara de outro estado que não é capital (cidade.uf.gov.br / cidade.uf.leg.br)."""
    m = re.match(r"https?://(?:www\.)?([\w-]+)\.([a-z]{2})\.(?:gov|leg)\.br", url or "", re.I)
    if not m or m.group(2).lower() in ("go", "df"):
        return False
    from ...base.missao.regras_portao import _CAPITAIS_SEM_ESPACO, uf_por_municipio
    cidade = m.group(1).lower()
    if re.sub(r"[^a-z]", "", cidade) in _CAPITAIS_SEM_ESPACO:
        return False
    # só quando o nome do subdomínio é de fato um município daquela UF (detran.rj.gov.br é órgão estadual: fica)
    return (uf_por_municipio(f"município de {cidade.replace('-', ' ')}") or "").upper() == m.group(2).upper()


def _titulo_do_documento(documento: dict | None) -> str | None:
    """A primeira linha do documento que diz o que ele é (edital, chamamento, aviso...), para o achado de título genérico."""
    if not documento:
        return None
    for pagina in documento.get("paginas") or []:
        for linha in str(pagina).splitlines()[:80]:
            linha = re.sub(r"\s+", " ", linha).strip(" -–:•")
            if 12 <= len(linha) <= 220 and LINHA_DE_TITULO.search(linha):
                return linha
    return None


CODIGO_DO_ENDERECO = re.compile(r"\s+[0-9a-f]{8}(?: [0-9a-f]{4}){3} [0-9a-f]{12}$")      # o identificador no fim do endereço, inteiro


def _titulo_da_pagina(do_endereco: str, canivete: dict | None) -> str | None:
    """27/12/2026: o mapa do site só dá o endereço, e o livro nascia com ele no título («capes edital no 28 2026 … 6a5c7819 a175 4»).
    O título que a própria página publica (og:title) toma o lugar, quando fala da mesma coisa que o endereço."""
    palavras = lambda t: {w for w in re.findall(r"[a-z]{4,}", _sem_acento(t)) if not re.fullmatch(r"[a-f]+", w)}  # noqa: E731
    for m in (canivete or {}).get("metadados") or []:
        t = re.sub(r"\s+", " ", html.unescape(str(m.get("og:title") or ""))).strip()
        proprias = palavras(t)
        if len(t) >= 12 and proprias and len(proprias & palavras(do_endereco)) >= max(1, len(proprias) * 0.3):
            return t
    return None


def _sem_acento(t: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))


class _SiteCalado(Exception):
    """O site não respondeu a nenhum degrau, nem ao primeiro pedido da segunda etapa."""


# o site respondeu, ainda que recusando ou sem o arquivo: os outros pedidos da segunda etapa custam pouco
RESPONDEU = re.compile(r"não existe|status \d|desafio|quase vazia|em laço")


def _titulo_declarado(titulo: str | None, endereco: str) -> str | None:
    """25/12/2026: o título que a própria página declara, sem o nome do site, para a página achada pelo endereço (a segunda etapa). Só vale
    quando fala do mesmo assunto do endereço: o de muitos portais é só o nome do site. A primeira linha do texto com «edital» ou «cadastro»
    podia ser uma frase do meio: a formação da 42 São Paulo entrou com o título «Não há prova teórica. Os exames são práticos…»."""
    def palavras(t: str) -> set[str]:
        return set(re.findall(r"[a-z]{4,}|\d+", _sem_acento(t)))

    assunto = palavras(endereco)
    partes = re.split(r"(\s*[|»]\s*|\s[-–—]\s)", re.sub(r"\s+", " ", titulo or "").strip())
    while len(partes) > 1 and not palavras(partes[-1]) & assunto:              # «… - Rede Filantropia»
        del partes[-2:]
    while len(partes) > 1 and not palavras(partes[0]) & assunto:               # «Prefeitura de X | …»
        del partes[:2]
    t = "".join(partes)
    return t[:300] if len(t.split()) >= 3 and len(palavras(t) & assunto) >= max(2, len(assunto) // 2) else None


class MotorCanal(Motor):
    _falta_do_ano: str | None = None             # 02/01/2027: por que a lista do ano novo não abriu, na leitura em curso
    _edital_fora: str | None = None              # o edital citado pela página em leitura, que não abriu

    def __init__(self, configuracao: str | Path, dados: str | Path = "dados/motores", ponte: str | Path = "dados/ponte",
                 lightpanda: str | None = None, mirror_wayback: str | None = None):
        self.caminho = Path(configuracao)
        self.cfg = Configuracao(**tomllib.loads(self.caminho.read_text(encoding="utf-8")))
        self.estado = EstadoMotor(dados, self.cfg.motor.id, especial=self.cfg.motor.destino == "especial",   # o aprendizado, no Cérebro
                                  anteriores=self.cfg.motor.nomes_anteriores)
        self.relatorio: list[str] = []
        self.escada = Escada(self._degraus(ponte, lightpanda, mirror_wayback), intervalo_padrao=self.cfg.acesso.intervalo_s,
                             tentativas=self.cfg.acesso.tentativas)
        self.leitura = leitores.padrao()
        from ..leitura.ocr import disponivel as ocr_disponivel
        self.leitura.registrar(LeitorPDF(tabelas=self.cfg.leitura.tabelas, ocr=ocr_disponivel()))
        self.relatorio: list[str] = []

    def _degraus(self, ponte, lightpanda, mirror):
        mapa = {"api": lambda: DegrauAPI(), "leve": lambda: DegrauLeve(),
                "lightpanda": lambda: DegrauLightpanda(binario=lightpanda, espera_seletor=self.cfg.acesso.espera_seletor),
                "patchright": lambda: DegrauNavegador("patchright", self.cfg.acesso.espera_seletor),
                "camoufox": lambda: DegrauNavegador("camoufox", self.cfg.acesso.espera_seletor),
                "arquivo": lambda: DegrauArquivo(mirror) if mirror else DegrauArquivo(), "local": lambda: DegrauLocal(ponte)}
        from ..acesso.ponte_br import DegrauPonteBR
        mapa["ponte"] = DegrauPonteBR
        nomes = list(self.cfg.acesso.degraus)
        if self.cfg.canivete.ponte_br and "ponte" not in nomes:      # a ponte no canivete (25/10/2026): depois da nuvem
            pesados = [nomes.index(d) for d in ("lightpanda", "patchright", "camoufox", "arquivo", "local") if d in nomes]
            nomes.insert(min(pesados) if pesados else len(nomes), "ponte")   # antes do primeiro degrau pesado
        degraus = []
        for d in nomes:
            try:
                degraus.append(mapa[d]())
            except Exception as e:  # noqa: BLE001 — o degrau que não pode ser montado aqui (o navegador ausente) é pulado
                self.relatorio.append(f"degrau {d} indisponível neste ambiente: {type(e).__name__}")
        return degraus

    # ------------------------------------------------------------------ contrato
    def descrever(self) -> Descricao:
        m = self.cfg.motor
        return Descricao(id=m.id, tipo="motor", parte="MOTORES", componente=f"Motores · {m.categoria}", finalidade=m.finalidade,
                         metrica="as 6 metas de qualidade (frescor, bloqueio, rendimento, precisão, cobertura dos alvos, prova)")

    def saude(self) -> Saude:
        return Saude(ok=bool(self.cfg.fonte), mensagem=f"{len(self.cfg.fonte)} fonte(s); degraus {', '.join(self.cfg.acesso.degraus)}")

    def planejar(self, plano: Plano) -> list[str]:
        return [f.nome for f in self.cfg.fonte] + list(plano.alvos)

    def painel(self) -> dict[str, Any]:
        return {**self.estado.painel(), "ultimo_relatorio": self.relatorio, "degraus_aprendidos": self.escada.aprendido}

    def aprender(self, retornos: list[Retorno]) -> None:
        for r in retornos:
            self.estado.retorno(r.achado, getattr(r, "fonte", None), r.decisao, r.motivo, _agora())

    # ------------------------------------------------------------------ busca
    def buscar(self, plano: Plano) -> Iterable[Achado]:
        self.relatorio = []
        if self.cfg.motor.papel == "pausa":                      # R70: volta quando o endereço voltar; a configuração fica guardada
            self.relatorio.append(f"em pausa: {self.cfg.motor.papel_motivo}")
            self.incompleto, self._barradas_na_entrada = False, {}
            return
        if self.cfg.programa:
            achado = self._programa()
            if achado:
                yield achado
        import time as _t
        self._inicio_leitura = _t.monotonic()
        # as fontes lidas há mais tempo primeiro: o motor que parou pelo tempo máximo continua de onde parou
        # 31/12/2026: com nenhuma atrasada, as que já trouxeram achado vêm antes, na primeira passada do dia (nas prefeituras, 97 de 688)
        fontes = sorted(self.cfg.fonte, key=lambda f: (self._vez(f.nome), self._ultima(f.nome)))
        self.incompleto = False                  # 27/10/2026: o trabalho do dia não terminou; o Comandante aciona de novo
        self._barradas_na_entrada: dict[str, int] = {}
        yield from self._de_novo()
        for fonte in fontes:
            if self._acabou_o_tempo("as fontes restantes"):
                return
            self._lexico_fonte = self._lexico_da(fonte)           # 09/11/2026 (R50): o léxico desta fonte, quando ela tem o próprio
            if self._lida_hoje(fonte.nome):                      # R49: cada local uma vez por dia
                self.relatorio.append(f"{fonte.nome}: já lida hoje (R49: uma leitura por dia em cada local)")
                continue
            relida = self.estado.assinatura(fonte.nome) == RELER      # a lista só volta pelas páginas que ficaram fora da fila
            transbordou, a_de_antes = self.estado.transbordo(fonte.nome)
            try:
                pistas = self._descobrir(fonte)
            except Pendente as e:
                self.relatorio.append(f"{fonte.nome}: entregue ao computador local ({e})")
                self.estado.leitura(fonte.nome, _agora(), erro=f"pendente no computador local: {str(e)[:260]}")
                continue
            except (Bloqueado, Indisponivel, ValueError) as e:
                self.relatorio.append(f"{fonte.nome}: não lida ({e})")
                self.estado.leitura(fonte.nome, _agora(), erro=str(e)[:300])
                continue
            except Exception as e:  # noqa: BLE001 — uma fonte nunca derruba o motor (24/10/2026: as prefeituras caíram por um site)
                self.relatorio.append(f"{fonte.nome}: erro inesperado ({type(e).__name__}: {str(e)[:200]})")
                self.estado.leitura(fonte.nome, _agora(), erro=f"{type(e).__name__}: {str(e)[:250]}")
                continue
            if pistas is None:
                self.relatorio.append(f"{fonte.nome}: sem mudança desde a última leitura")
                self.estado.leitura(fonte.nome, _agora(), sem_mudanca=True)
                continue
            entregues = 0
            # 02/01/2027: o que veio é só da lista do ano anterior, e a do ano novo não abriu: entrega-se o que veio, e a fonte fica em erro
            falta = f"a lista do ano novo não abriu: {self._falta_do_ano}"[:300] if self._falta_do_ano else None
            if (fonte.destino or self.cfg.motor.destino) == "especial":     # 09/11/2026 (R50): o destino da fonte vale sobre o do motor
                for pista in pistas:
                    a = self._registro_especial(fonte, pista)
                    if a is not None:
                        entregues += 1
                        yield a
                self.estado.leitura(fonte.nome, _agora(), achados=entregues, erro=falta)
                self.relatorio.append(f"{fonte.nome}: {len(pistas)} registro(s), {entregues} para a base Especial" + (f" · {falta}" if falta else ""))
                continue
            proprios = {self.cfg.programa.link_divulgacao.rstrip("/"), self.cfg.programa.link_oficial.rstrip("/")} if self.cfg.programa else set()
            parou = False
            # 24/12/2026: a página lida e recusada (sem prazo vigente, com veto) não era lembrada; na fonte grande o motor relia as
            # mesmas a cada acionamento, batia no tempo máximo e nunca passava delas (o AltEditais, desde 15/12). A rodada guarda
            # o que já foi lido até a fonte terminar; terminada, a leitura seguinte começa de novo, com todas as páginas.
            lidas = antes = self.estado.rodada(fonte.nome)
            mudou = not relida or self.estado.assinatura(fonte.nome) != a_de_antes
            if relida and mudou:
                lidas = antes = set()                               # a lista mudou de verdade: todas são lidas de novo
            da_lista: list[Achado] = []
            seguidas: dict[str, int] = {}                           # por site: as falhas seguidas entre as que já estavam na fila
            for pista in pistas:
                if _t.monotonic() - self._inicio_leitura > self.cfg.acesso.tempo_maximo_s:
                    # 27/10/2026: o tempo dentro de uma fonte grande (o diário): a fonte não é dada como lida e volta primeiro
                    self.relatorio.append(f"{fonte.nome}: tempo máximo no meio da fonte; o restante fica para o próximo acionamento")
                    self.incompleto, parou = True, True
                    lidas = lidas - {self.estado._marca_da_pagina(u) for u in self.estado.de_fora(fonte.nome)}
                    if lidas != antes:
                        self.estado.guardar_rodada(fonte.nome, lidas, _agora())
                    self.estado.gravar_nao_abriu(fonte.nome, _agora())
                    if fonte.tipo in ("pagina", "cadeia"):            # sem isto a volta diria «sem mudança» e o resto da lista se perdia
                        self.estado.gravar_assinatura(fonte.nome, "interrompida no meio", _agora())
                    break
                if pista.link.rstrip("/") in proprios:
                    continue                                        # o próprio programa já é entregue pela seção programa
                chave = self._chave(pista)
                if not self._passa_entrada(pista) or self._ja_entregue(chave) or self.estado._marca_da_pagina(chave) in antes:
                    continue
                if self.estado.tentada_hoje(fonte.nome, pista.link, hoje_local()):
                    continue                                        # não abriu hoje mesmo: a próxima tentativa é a de amanhã
                site = urllib.parse.urlsplit(pista.link).netloc
                # tem a vez dela na fila: o site continua fora hoje, ou é o edital que falta. A lista que abriu e mudou mostra o site vivo: uma página
                # que nunca abre não cala as outras, e só muitas falhas seguidas param a leitura
                if (x := self.estado.na_fila(fonte.nome, pista.link)) and \
                        ((site in self._calados and not mudou) or seguidas.get(site, 0) >= FALHAS_NA_LISTA or (relida and x.get("edital"))):
                    continue
                try:
                    achado = self._achado(fonte, pista, entregues)
                except Exception as e:  # noqa: BLE001 — um achado nunca derruba o motor: registrado, segue para o próximo
                    self.relatorio.append(f"{fonte.nome}: o achado {pista.link[:120]} falhou ({type(e).__name__}: {str(e)[:150]})")
                    continue
                falhou = achado is None and self.estado.tentada_hoje(fonte.nome, pista.link, hoje_local())
                seguidas[site] = seguidas.get(site, 0) + bool(x and not x.get("edital")) if falhou else 0
                if achado is None:
                    lidas = lidas | {self.estado._marca_da_pagina(chave)}
                    continue
                if chave != pista.link and (igual := self._ja_veio_pelo_link(achado, da_lista)):
                    self.estado.marcar_entregue(chave, _agora(), igual.id, fonte.nome)
                    continue
                entregues += 1
                self.estado.marcar_entregue(chave, _agora(), achado.id, fonte.nome)
                da_lista.append(achado)
                yield achado
            if parou:
                return                                              # a fonte pela metade não é dada como lida: volta primeiro
            if falta:                                               # a nova tentativa de hoje pede só a lista do ano novo, e as recusadas não são relidas
                lidas = lidas - {self.estado._marca_da_pagina(u) for u in self.estado.de_fora(fonte.nome)}
                if lidas != antes:
                    self.estado.guardar_rodada(fonte.nome, lidas, _agora())
                self.estado.gravar_assinatura(f"virada · {fonte.nome}", hoje_local().isoformat(), _agora())
                self.estado.leitura(fonte.nome, _agora(), achados=entregues, erro=falta)
                self.relatorio.append(f"{fonte.nome}: {len(pistas)} pista(s), {entregues} achado(s) · {falta}")
                continue
            fora = self.estado.de_fora(fonte.nome) if fonte.tipo in ("pagina", "cadeia") else set()      # os outros tipos já são lidos inteiros todo dia
            desde = transbordou or hoje_local()
            if fora and (hoje_local() - desde).days < NAO_ABRIU_DIAS:
                # só voltam as que não couberam: as já lidas e recusadas ficam na rodada. E o site que bloqueia de vez para no fim do prazo da fila
                self.estado.guardar_transbordo(fonte.nome, desde, _agora())
                self.estado.guardar_rodada(fonte.nome, lidas - {self.estado._marca_da_pagina(u) for u in fora}, _agora())
                self.estado.gravar_assinatura(fonte.nome, RELER, _agora())
                self.relatorio.append(f"{fonte.nome}: {len(fora)} página(s) que não abriram não couberam na fila; a lista é relida no dia seguinte")
            else:
                if self.estado.rodada(fonte.nome):                  # a gravada, não «antes»: a lista que mudou na releitura esvazia só a memória
                    self.estado.guardar_rodada(fonte.nome, set(), _agora())   # a rodada terminou: a próxima lê tudo de novo
                if transbordou and not fora:
                    self.estado.guardar_transbordo(fonte.nome, None, _agora())
            muda = None if entregues else self._por_que_muda(fonte, pistas)
            self.estado.leitura(fonte.nome, _agora(), achados=entregues, detalhe=muda)
            self.relatorio.append(f"{fonte.nome}: {len(pistas)} pista(s), {entregues} achado(s)" + (f" · {muda}" if muda else ""))
        self._lexico_fonte = None                                # os alvos e as subpáginas: o léxico do motor
        yield from self._alvos()
        yield from self._subpaginas()
        if self._barradas_na_entrada:
            self.relatorio.append("barradas na entrada: " + "; ".join(f"{k} ({v})" for k, v in sorted(self._barradas_na_entrada.items(), key=lambda x: -x[1])))

    def _de_novo(self) -> Iterable[Achado]:
        """02/01/2027: as páginas que não abriram nos outros dias, pedidas de novo antes das fontes (o prazo delas está correndo). A lista sem
        mudança não é relida e a segunda etapa não repete endereço: sem esta fila, um dia de site fora do ar perdia o edital para sempre."""
        import time
        inicio, pedidas = time.monotonic(), 0
        self._calados: set[str] = set()                             # os sites que continuam fora do ar neste acionamento
        editais_fora: set[str] = set()
        seguidas: dict[str, int] = {}                               # só os sites que abriram alguma página neste acionamento
        das_fontes = {f.nome: f for f in self.cfg.fonte}
        # primeiro as páginas que não abriram; depois as que abriram e só esperam o edital citado
        for do_edital, (nome, fila) in itertools.product((False, True), self.estado.nao_abertas(hoje_local()).items()):
            base = das_fontes.get(nome)
            if base is None and not nome.startswith(("subpáginas · ", "alvo · ")):       # a fonte saiu da configuração
                fila.clear()
            fonte = base or CfgFonte(nome=nome, url=next(iter(fila), "https://"), tipo="pagina", papel="alternativa")
            self._lexico_fonte = self._lexico_da(fonte)
            entregues = 0
            for link, x in list(fila.items()):
                site = urllib.parse.urlsplit(link).netloc
                if bool(x.get("edital")) != do_edital or not self.estado.e_a_vez(x, hoje_local()) or site in self._calados or x.get("edital") in editais_fora:
                    continue
                if pedidas >= DE_NOVO_POR_VEZ or time.monotonic() - inicio > POR_LER_ATE_S:
                    break
                pista = Pista(titulo=x["titulo"], link=link, origem=x.get("origem") or "", data=x.get("data"), resumo=x.get("resumo"),
                              extra=x.get("extra") or {})
                if self._ja_entregue(self._chave(pista)) or not self._passa_entrada(pista):
                    self.estado.tirar_nao_abriu(nome, link)
                    continue
                pedidas += 1
                try:
                    achado = self._achado(fonte, pista, 0)
                except Exception as e:  # noqa: BLE001 — uma página nunca derruba o motor: fica na fila e volta amanhã
                    self.estado.guardar_nao_abriu(nome, pista, f"{type(e).__name__}: {str(e)[:120]}", hoje_local())
                    continue
                if achado is None and self.estado.tentada_hoje(nome, link, hoje_local()):       # voltou para a fila: os outros do mesmo site esperam
                    edital = (self.estado.na_fila(nome, link) or {}).get("edital")
                    if edital:
                        editais_fora.add(edital)
                    elif site not in seguidas or seguidas[site] >= FALHAS_NA_FILA - 1:       # fora do ar, ou só algumas páginas dele?
                        self._calados.add(site)
                    else:
                        seguidas[site] += 1
                    continue
                seguidas[site] = 0
                self.estado.tirar_nao_abriu(nome, link)             # abriu: a resposta agora é a da leitura
                if self.estado.transbordo(nome)[0]:                 # o site voltou a abrir: o prazo das que não couberam na fila conta de novo
                    self.estado.guardar_transbordo(nome, hoje_local(), _agora(), manter=True)
                if achado is not None:
                    entregues += 1
                    self.estado.marcar_entregue(self._chave(pista), _agora(), achado.id, nome)
                    yield achado
            self.estado.gravar_nao_abriu(nome, _agora())
            if entregues:
                self.relatorio.append(f"{nome}: {entregues} achado(s) em página que não tinha aberto antes")
        self._lexico_fonte = None

    def _ultima(self, nome: str) -> str:
        """A hora da última leitura deste lugar: os lidos há mais tempo vêm primeiro, e o que não coube num dia abre o seguinte (em ordem
        fixa, num dia de poucos acionamentos, a sobra seria sempre a mesma)."""
        return str(self.estado._fonte(nome).get("ultima") or "")

    def _vez(self, nome: str) -> int:
        """31/12/2026: 0, a atrasada (não lida nem ontem nem hoje): sempre a primeira, para nenhuma deixar de ser lida (R49); 1, a que já
        trouxe achado e ainda não foi tentada hoje, para o tempo do acionamento não acabar antes dela; 2, as outras."""
        f = self.estado._fonte(nome)
        dia = _dia_local(f.get("ultima"))
        if dia is None or dia < hoje_local() - timedelta(days=1):
            return 0
        return 1 if f.get("achados") and dia != hoje_local() else 2

    def _acabou_o_tempo(self, resto: str) -> bool:
        """O tempo do acionamento, olhado a cada fonte e, desde 24/12/2026, a cada alvo e a cada domínio da segunda etapa: o motor das
        prefeituras entrava nas subpáginas de 103 domínios com o tempo no fim, e a Regência o abandonava quase todo dia."""
        import time as _t
        if _t.monotonic() - self._inicio_leitura <= self.cfg.acesso.tempo_maximo_s:
            return False
        self.relatorio.append(f"tempo máximo ({self.cfg.acesso.tempo_maximo_s:.0f} s): {resto} ficam para o próximo acionamento")
        self.incompleto = True
        return True

    def _por_que_muda(self, fonte: CfgFonte, pistas: list[Pista]) -> str:
        """24/12/2026 (R70): por que a fonte não trouxe nada nesta leitura. 1.158 das 1.641 fontes nunca tinham trazido um achado, e
        a página vazia parecia igual à página que não carregou. O motivo vai à situação da fonte, no Cérebro."""
        if n := self.estado.tentadas_hoje(fonte.nome, hoje_local()):      # 02/01/2027
            return f"lida, e {n} página(s) não abriram: voltam no dia seguinte"
        if pistas:
            return "lida, sem item novo do tema"
        if fonte.tipo == "cadeia" and self.__dict__.get("_vazia_da_cadeia"):
            return f"lida, sem publicação: {self.__dict__.pop('_vazia_da_cadeia')}"
        texto = self.__dict__.pop("_texto_da_ultima_pagina", None) if fonte.tipo == "pagina" else None
        if texto is not None and PAGINA_VAZIA.search(texto):
            return "vazia, dito pela própria página"
        if texto is not None and len(texto) < 400:
            return "suspeita: a página veio quase sem texto"
        # 31/12/2026: a consulta que respondeu direito e não tinha nada (a busca do WordPress por «chamamento», a API da Câmara com o que
        # andou ontem) aparecia como suspeita todo dia; as três cidades quebradas de verdade se perdiam no meio de vinte normais
        if self.__dict__.pop("_antes_do_filtro", 0):
            return "lida, sem item novo do tema"
        if self.__dict__.pop("_lista_vazia", False):                 # só quando a resposta trouxe mesmo a lista, e ela veio sem item
            return "vazia: a consulta respondeu, sem publicação do tema"
        return "suspeita: nenhum item na resposta"

    def _registro_especial(self, fonte: CfgFonte, pista: Pista) -> Achado | None:
        """Destino especial: a empresa e o incentivo, pelo mapa [especial] (modelos com os campos do item)."""
        from ..descoberta.cadeia import formatar
        item = (pista.extra or {}).get("_item") or {}
        def campo(v):
            return formatar(v, item).strip() if isinstance(v, str) else v
        mapa = fonte.especial or self.cfg.especial
        dados = {k: campo(v) for k, v in mapa.items() if k != "incentivo"}
        if isinstance(mapa.get("incentivo"), dict):
            dados["incentivo"] = {k: campo(v) for k, v in mapa["incentivo"].items()}
        if not dados.get("cnpj"):
            return None
        m = self.cfg.motor
        return Achado(id=f"{m.id}-{hashlib.sha256((dados['cnpj'] + fonte.nome).encode()).hexdigest()[:16]}", motor=m.id, encontrado_em=_agora()[:10],
                      link_divulgacao=fonte.url if fonte.url.startswith("http") else pista.link, link_oficial=pista.link or None,
                      titulo=str(dados.get("razao_social") or dados["cnpj"])[:200], dados={"especial": dados, "fonte": fonte.nome})

    def _na_janela(self, alvo: CfgAlvo, mes: int) -> bool:
        """A janela prevista da próxima edição: os meses configurados, ou os aprendidos (com 3 ou mais mudanças), com um
        mês de folga de cada lado; sem previsão, o alvo é lido sempre."""
        meses = set(alvo.previsao_meses) or (set(self.estado.meses_do_alvo(alvo.id)) if len(self.estado.meses_do_alvo(alvo.id)) >= 3 else set())
        return not meses or any(((mes - m) % 12) in (0, 1, 11) for m in meses)

    def _alvos(self) -> Iterable[Achado]:
        """Os pontos de captação vigiados: na janela, a primeira rota que funciona; mudou, registra o mês (a previsão se
        aprende) e entrega os links que passam no léxico, ou a própria página do alvo."""
        mes = int(_agora()[5:7])
        for alvo in sorted(self.cfg.alvo, key=lambda a: self._ultima(f"alvo · {a.id}")):
            # 08/11/2026: com o território de Goiás (R27), o alvo que é município de outro estado (não capital) não é lido —
            # os alvos "espalhados" do PNCP vigiavam prefeituras do RS, MT, CE, SE... (16 erros "fora da abrangência")
            if self.cfg.lexico.territorio != "livre":
                from ...base.missao.regras_portao import municipal_fora_de_goias
                if municipal_fora_de_goias({"titulo": alvo.nome, "orgao": alvo.orgao or "", "url": alvo.enderecos[0], "uf": None}) \
                        or _prefeitura_de_outro_estado(alvo.enderecos[0]):
                    self.relatorio.append(f"alvo {alvo.nome}: fora do território (município de outro estado, R27) — não lido")
                    continue
            if self._lida_hoje(f"alvo · {alvo.id}"):                 # R49: cada local uma vez por dia
                self.relatorio.append(f"alvo {alvo.nome}: já lido hoje (R49)")
                continue
            if self._acabou_o_tempo("os alvos restantes"):
                return
            if not self._na_janela(alvo, mes):                     # R49 (titular, 08/11/2026): a janela prevista não impede a
                self.relatorio.append(f"alvo {alvo.nome}: fora da janela prevista — lido assim mesmo (R49)")   # leitura diária
            for n, url in enumerate(alvo.enderecos):
                fonte = CfgFonte(nome=f"alvo · {alvo.id}", url=url, tipo="pagina", papel="principal" if n == 0 else "alternativa", seletor=alvo.seletor,
                                 cria_livro_se=alvo.cria_livro_se, texto_da_pagina=False)   # o alvo já entrega a própria página
                try:
                    pistas = self._descobrir(fonte)
                    url = self.endereco_lido                        # 24/12/2026: o endereço lido (com a data preenchida), nunca o modelo:
                    # o alvo da LOA entregava «…/loa/{hoje+365:%Y}» como link do livro
                except (Bloqueado, Indisponivel, Pendente, ValueError) as e:
                    self.estado.leitura(fonte.nome, _agora(), erro=f"{url}: {str(e)[:250]}")
                    continue                                        # a próxima rota do alvo
                except Exception as e:  # noqa: BLE001 — um alvo nunca derruba o motor
                    self.estado.leitura(fonte.nome, _agora(), erro=f"{url}: {type(e).__name__}: {str(e)[:220]}")
                    self.relatorio.append(f"alvo {alvo.nome}: erro inesperado ({type(e).__name__})")
                    continue
                if pistas is None:
                    self.estado.leitura(fonte.nome, _agora(), sem_mudanca=True)
                    self.relatorio.append(f"alvo {alvo.nome}: sem mudança")
                    break
                self.estado.mudanca_do_alvo(alvo.id, _agora())
                entregues = 0
                # 08/11/2026: sem léxico próprio (termos), o alvo entrega só a própria página quando ela muda: colher todos os
                # links de um portal sem léxico entregava os menus inteiros (o Transferegov: 524 páginas institucionais)
                if not self.cfg.lexico.termos:
                    pistas = []
                for pista in pistas:
                    if self._passa_entrada(pista) and not self._ja_entregue(pista.link):
                        a = self._achado(fonte, pista, entregues)
                        if a is not None:
                            entregues += 1
                            self.estado.marcar_entregue(pista.link, _agora(), a.id, fonte.nome)
                            yield a
                if not entregues and not self.estado.ja_entregue(f"{url}#{_agora()[:7]}"):
                    a = self._achado(fonte, Pista(titulo=alvo.nome, link=url, origem=f"alvo {alvo.id} mudou"), 0)
                    if a is not None:
                        entregues += 1
                        self.estado.marcar_entregue(f"{url}#{_agora()[:7]}", _agora(), a.id, fonte.nome)
                        yield a
                self.estado.leitura(fonte.nome, _agora(), achados=entregues)
                self.relatorio.append(f"alvo {alvo.nome}: mudou ({entregues} achado(s))")
                break

    def _programa(self) -> Achado | None:
        """O livro do programa: entregue de novo só quando o texto oficial muda (nova norma, novo prazo)."""
        pr, m = self.cfg.programa, self.cfg.motor
        textos, alertas, origens, injecoes = [], [], [], []
        for i, url in enumerate(pr.documentos):
            try:
                bruto = self.escada.buscar(url).conteudo
                lido = self.leitura.ler(bruto, url)
                textos.append(lido.texto)
                origens.append(url)
                injecoes.append(lido.dados.get("injecao"))
            except (Bloqueado, Indisponivel, Pendente, leitores.SemLeitor) as e:
                alertas.append(f"{url}: {str(e)[:150]}")
                continue
            if i == 0 and pr.normas:                                   # as normas mais recentes da página de legislação
                from ..descoberta import fonte_oficial
                for n in fonte_oficial.normas_recentes(bruto, url, pr.normas.padrao, pr.normas.maximo, pr.normas.excluir):
                    try:
                        lido_n = self.leitura.ler(self.escada.buscar(n["url"]).conteudo, n["url"])
                        textos.append(lido_n.texto)
                        origens.append(n["url"])
                        injecoes.append(lido_n.dados.get("injecao"))
                    except (Bloqueado, Indisponivel, Pendente, leitores.SemLeitor) as e:
                        alertas.append(f"norma {n['texto'][:60]}: {str(e)[:120]}")
        if not textos:
            self.relatorio.append(f"programa: nenhum documento oficial lido ({'; '.join(alertas)})")
            self.estado.leitura("programa", _agora(), erro="; ".join(alertas)[:300])
            return None
        sha = hashlib.sha256("\n".join(re.sub(r"\s+", " ", t) for t in textos).encode()).hexdigest()
        chave = f"programa:{sha[:24]}"
        if self.estado.ja_entregue(chave):
            self.relatorio.append("programa: o texto oficial não mudou")
            self.estado.leitura("programa", _agora(), sem_mudanca=True)
            return None
        aid = f"{m.id}-programa-{sha[:12]}"
        self.estado.marcar_entregue(chave, _agora(), aid, "programa")
        self.estado.leitura("programa", _agora(), achados=1)
        self.relatorio.append(f"programa: texto oficial novo ou alterado ({len(textos)} documento(s))" + (f"; {len(alertas)} não lido(s)" if alertas else ""))
        return Achado(id=aid, motor=m.id, encontrado_em=_agora()[:10], link_divulgacao=pr.link_divulgacao, link_oficial=pr.link_oficial, titulo=pr.titulo,
                      dados={"uf": m.uf, "orgao": pr.orgao, "modalidade": pr.modalidade, "leis": self.cfg.legislacao.leis, "fonte": "programa",
                             "origem": "programa (legislação e norma vigente)", "documentos_lidos": origens,
                             **self._extrair(textos, pr.extracao)},
                      documento={"url": pr.link_oficial, "sha256": sha, "tipo": "html", "leitor": "programa (páginas oficiais)", "oficial": False,
                                 "paginas": textos, "alertas": alertas, "injecao": next((x for x in injecoes if x), None)})

    def _descobrir(self, f: CfgFonte) -> list[Pista] | None:
        self._lista_vazia, self._falta_do_ano = False, None
        pistas = self._descobrir_bruto(f)
        self._antes_do_filtro = len(pistas or [])
        if pistas is None or not f.filtro:
            return pistas
        def campo(p: Pista, nome: str) -> str:
            return str({"titulo": p.titulo, "resumo": p.resumo, "link": p.link, "data": p.data}.get(nome) or (p.extra or {}).get(nome) or "")
        ficam = [p for p in pistas if all(re.search(rx, campo(p, nome), re.I) for nome, rx in f.filtro.items())]
        if len(ficam) < len(pistas):
            barradas = self.__dict__.setdefault("_barradas_na_entrada", {})
            barradas["filtro da fonte"] = barradas.get("filtro da fonte", 0) + len(pistas) - len(ficam)
        return ficam

    def _pagina_do_ano(self, f: CfgFonte) -> tuple[Any, CfgFonte]:
        """A página lida e a fonte com o endereço que respondeu (enderecos_do_ano). Só passa ao ano anterior quando a página do
        ano não existe; o bloqueio e a falha de rede sobem como sempre (não dizem nada sobre a página)."""
        from urllib.parse import urlsplit
        enderecos = enderecos_do_ano(f.url, hoje_local())
        for n, url in enumerate(enderecos):
            ultimo = n == len(enderecos) - 1
            try:
                r = self.escada.buscar(url)
            except Indisponivel as e:
                if ultimo or "não existe" not in str(e):
                    raise
                continue
            ano = max(ANO_NO_CAMINHO.findall(urlsplit(url).path), default="")
            # o site que manda o endereço inexistente para a página inicial, ou que responde 200 com «página não encontrada»
            if ultimo or (ano in str(r.url) and not PAGINA_AUSENTE.search(r.conteudo[:200_000].decode("utf-8", errors="replace"))):
                if n:
                    self.relatorio.append(f"{f.nome}: a página do ano novo ainda não existe; lida a de {ano} ({url})")
                self.endereco_lido = url
                return r, f.model_copy(update={"url": url})
        raise Indisponivel(f"{f.nome}: nenhum endereço")            # não chega aqui: o último endereço devolve ou levanta

    # 25/12/2026 (validação diária): a página sem mudança não era relida nem quando a REGRA de leitura mudava. O filtro ou o
    # leitor corrigido só valia no dia em que o site mudasse (a lista pública do Prosas ficou «sem mudança» em 45 de 46
    # leituras, também depois da correção de 24/12). A assinatura passa a levar a regra: mudou a regra, a página é relida
    def _regra_da_fonte(self, f: CfgFonte) -> str:
        import hashlib
        partes = [str(f.seletor), str(f.blocos_sem_link), repr(sorted(f.filtro.items())), f.releitura,
                  (f.lexico or self.cfg.lexico).model_dump_json(exclude_defaults=True),
                  self.cfg.leitura.model_dump_json(exclude_defaults=True, exclude={"texto_da_pagina"})]
        if self._le_o_texto(f):                                     # 02/01/2027: só as fontes que passam a ler o texto são relidas; os alvos, não
            partes.append("o texto da página")
        if self._usa_lista_comum(f.lexico or self.cfg.lexico):      # 02/01/2027: palavra nova na lista comum manda reler a página uma vez
            partes.append(EXPRESSOES)
        return hashlib.sha256("|".join(partes).encode()).hexdigest()[:12]

    def _assinatura_com_a_regra(self, f: CfgFonte, conteudo: str) -> str:
        return f"{conteudo} {self._regra_da_fonte(f)}"

    def _pagina_ja_lida(self, f: CfgFonte, conteudo: str) -> bool:
        antes = self.estado.assinatura(f.nome)
        nova = self._assinatura_com_a_regra(f, conteudo)
        if antes == conteudo and not f.releitura:      # a assinatura de antes de 25/12 não diz a regra: vale, e passa a dizer
            self.estado.gravar_assinatura(f.nome, nova, _agora())
            return True
        return not vigilancia.mudou(antes, nova)

    def _le_o_texto(self, f: CfgFonte) -> bool:
        return f.tipo == "pagina" and (self.cfg.leitura.texto_da_pagina if f.texto_da_pagina is None else f.texto_da_pagina)

    def _da_propria_pagina(self, f: CfgFonte, conteudo: bytes) -> Pista | None:
        """02/01/2027 (item 7 do parecer): a própria página como edital. A chave (a chamada e o prazo) toma o lugar do endereço no registro do que já
        foi entregue: a página permanente não volta todo dia, e a prorrogação e a edição nova voltam."""
        if not self._le_o_texto(f):
            return None
        from ..descoberta.texto_do_financiador import chamada_da_pagina, nome_na_chave
        # «até 15 de março», sem o ano: só com a data que a página declara; a calculada seria a de uma notícia do lado, e a chamada de 2024 reabriria
        m = re.search(rb"""<meta[^>]+article:published_time["'][^>]*content=["'](20\d\d-\d\d-\d\d)""", conteudo)
        publicado = m[1].decode() if m else None
        try:
            date.fromisoformat(publicado or "")
        except ValueError:                                          # «2027-02-30»: a data impossível é como se não houvesse
            publicado = None
        continua = lambda t: self._continuo(Pista(titulo="", link=f.url, origem=""), None, t)  # noqa: E731
        c = chamada_da_pagina(conteudo, f.url, lambda t: _prazo_vigente_no_texto(_sem_relacionadas(t), publicado=publicado), continua, publicado)
        if c is None:
            return None
        fim = c.prazo.isoformat() if c.prazo else None
        # as datas divergentes sem dono não dão fim (a data errada passaria por prazo informado pela fonte): a chave guarda a última delas
        marca = hashlib.sha256(f"{f.url.rstrip('/')}|{nome_na_chave(c.titulo)}|{fim or c.ultima or 'continuo'}".encode()).hexdigest()[:16]
        return Pista(titulo=c.titulo, link=f.url, origem="texto da própria página",
                     extra={"chave_da_chamada": f"chamada:{marca}", **({"fim": fim} if fim else {})})

    @staticmethod
    def _chave(pista: Pista) -> str:
        """O que identifica a pista no registro do que já foi entregue: o endereço ou, no texto da própria página, a chamada e o prazo."""
        return (pista.extra or {}).get("chave_da_chamada") or pista.link

    @staticmethod
    def _ja_veio_pelo_link(achado: Achado, da_lista: list[Achado]) -> Achado | None:
        """O achado desta leitura que é o mesmo edital da própria página: o mesmo documento, ou o nome dela inteiro no título dele."""
        palavras = lambda t: set(re.findall(r"[a-z]{3,}|\d+", _sem_acento(t or "")))  # noqa: E731
        nome, oficial = palavras(achado.titulo), achado.link_oficial
        return next((a for a in da_lista if (oficial and oficial in (a.link_divulgacao, a.link_oficial)) or nome <= palavras(a.titulo)), None)

    def _descobrir_bruto(self, f: CfgFonte) -> list[Pista] | None:
        buscar = self.escada.buscar
        if f.tipo == "pagina":
            r, f = self._pagina_do_ano(f)
        elif f.tipo in ("feed", "mapa", "wordpress", "ckan") and "{hoje" in f.url:     # os modelos de data no endereço
            f = f.model_copy(update={"url": preencher(f.url, hoje_local())})
        if f.tipo == "pagina":
            ass = vigilancia.assinatura(r.conteudo, f.seletor)
            try:
                propria = self._da_propria_pagina(f, r.conteudo)
            except Exception as e:  # noqa: BLE001 — o texto da página nunca derruba a leitura dos links dela
                propria = None
                self.relatorio.append(f"{f.nome}: o texto da própria página não foi lido ({type(e).__name__}: {str(e)[:120]})")
            if propria:                                             # a assinatura não vê as datas: a prorrogação é mudança
                ass = f"{ass} {self._chave(propria)}"
            if self._pagina_ja_lida(f, ass):
                return None
            chave, regiao = (f.url, f.seletor or ""), f"região · {f.nome}"
            guardada = self.estado.assinatura(regiao) if f.seletor else None
            if guardada:
                estrutura_site.REGIOES[chave] = guardada
            pistas = estrutura_site.links(lambda _u, r=r: r, f.url, seletor=f.seletor, tambem=f.links_de)
            if (aprendida := estrutura_site.REGIOES.get(chave)) and aprendida != guardada:
                self.estado.gravar_assinatura(regiao, aprendida, _agora())
            if f.blocos_sem_link:
                pistas = estrutura_site.blocos_sem_link(r.conteudo, f.url) + pistas
            if not pistas:
                self._texto_da_ultima_pagina = estrutura_site.texto_visivel(r.conteudo)
            self.estado.gravar_assinatura(f.nome, self._assinatura_com_a_regra(f, ass), _agora())
            if propria:                                             # o link da página para ela mesma (o menu) não é outro edital
                ela = set(_variantes_do_endereco(f.url))
                pistas = [p for p in pistas if p.link.split("#")[0] not in ela] + [propria]      # por último: o link com o edital vale mais
            return pistas
        if f.tipo == "feed":
            return estrutura_site.feed(buscar, f.url)
        if f.tipo == "mapa":
            pistas = estrutura_site.mapa_do_site(buscar, f.url, prefere=f.filtro.get("link"))
            if pistas:                                       # 02/01/2027: a medida do mapa (o parecer, item 3): a página mais nova que ele trouxe
                nova = max((d for p in pistas if (d := _data_iso(p.data))), default=None)
                self.relatorio.append(f"{f.nome}: mapa do site com {len(pistas)} página(s); a mais nova é {'de ' + nova if nova else 'sem data'}")
            return pistas
        if f.tipo == "wordpress":
            try:
                pistas = estrutura_site.wordpress(buscar, f.url, f.termos)
                self._lista_vazia = not pistas                # a API respondeu com a lista, e a lista é vazia
                return pistas
            except ValueError as e:
                # 17/11/2026 (C-10): a API do WordPress que responde sem JSON (página de erro, bloqueio, site que deixou de ser
                # WordPress) cai, na mesma leitura, para os links da página inicial do site — e fica registrado
                from urllib.parse import urlsplit
                raiz = "{0.scheme}://{0.netloc}/".format(urlsplit(f.url))
                self.relatorio.append(f"{f.nome}: a API do WordPress respondeu sem JSON ({str(e)[:80]}); lida a página {raiz}")
                return estrutura_site.links(buscar, raiz, True, None)
        if f.tipo == "ckan":
            return dados_abertos.ckan(buscar, f.url, f.termos or "")
        if f.tipo == "api":
            return self._api(f)
        if f.tipo == "cadeia":
            return self._cadeia(f)
        if f.tipo == "siconv":
            return dados_abertos.siconv_programas(buscar, f.url, hoje_local().isoformat())
        if f.tipo == "wayback":
            from ..acesso.escada import dominio
            return arquivos_web.indice_wayback(buscar, dominio(f.url))
        if f.municipios:
            return self._busca_por_cidades(f)
        pistas, relato = Metabusca(buscar, searxng=f.url or None).consultar(f.termos or "")
        self.relatorio.extend(f"{f.nome}: {x}" for x in relato)
        return pistas

    def _consultas(self, f: CfgFonte, hoje: date, ate_aqui: Callable[[], tuple[list[Any], list[Any]]]) -> Iterable[tuple[str, dict[str, str]]]:
        """Os endereços da fonte (modelo e valores). Na virada, depois dos do ano novo, confere em ate_aqui (os motivos do que falhou e o que
        veio) se a lista que importa falhou: a do ano anterior sempre responde e faria a fonte parecer sadia o mês inteiro. Já lida hoje a do
        ano anterior, a nova tentativa do dia pede só a do ano novo."""
        import os
        modelos = modelos_da_virada(f.url, hoje)
        if self.estado.assinatura(f"virada · {f.nome}") == hoje.isoformat() and os.environ.get("ELDORADO_FORCAR") != "1":
            modelos = modelos[:1]
        for n, modelo in enumerate(modelos):
            for vals in combinacoes(f.valores, hoje):
                yield modelo, vals
            motivos, vieram = ate_aqui()
            if not n and len(modelos) > 1 and not vieram:            # «não existe» não é falha: a lista do ano novo ainda não foi criada
                self._falta_do_ano = next((str(m) for m in motivos if "não existe" not in str(m)), None)

    def _busca_por_cidades(self, f: CfgFonte) -> list[Pista]:
        """02/01/2027 (item 5 do parecer): a busca aberta por um grupo de municípios sem endereço oficial conhecido. Um só canivete de busca
        para todos os grupos: o buscador que falhou num descansa também nos outros."""
        perguntas = f.termos_do_dia or [f.termos or ""]
        pergunta = preencher(perguntas[hoje_local().toordinal() % len(perguntas)], hoje_local(), {"municipios": na_pergunta(f.municipios)})
        if not hasattr(self, "_busca_das_cidades"):
            self._busca_das_cidades = Metabusca(self.escada.buscar, searxng=f.url or None, tematicas=False)
        pistas, relato = self._busca_das_cidades.consultar(pergunta)
        self.relatorio.extend(f"{f.nome}: {x}" for x in relato)
        ficam = [p for p in pistas if citados(f"{p.titulo} {p.resumo or ''}", f.municipios, p.link) and self._passa_entrada(p)
                 and not self._ja_entregue(p.link)]
        if not ficam and not any(BUSCADOR_RESPONDEU.match(x) for x in relato):
            # ninguém olhou a cidade: a fonte tenta de novo. O zero do Marginalia (índice pequeno) ou o do SearXNG com buscadores mudos não é resposta
            raise Indisponivel("nenhum buscador geral respondeu: " + "; ".join(relato)[:200])
        self._lista_vazia = not ficam
        # as vagas do dia: primeiro as nunca abertas, depois as abertas há mais tempo; por fim as que não abriram, que já têm a fila delas
        olhadas, hoje = self.estado.olhadas(f.nome), hoje_local().isoformat()
        ficam = [p for p in ficam if olhadas.get(self._marca_olhada(p)) != hoje]      # R49: a que a fila das que não abriram já leu hoje
        vagas = PAGINAS_POR_GRUPO - (sum(d == hoje for d in olhadas.values()) if self.estado.rodada(f.nome) else 0)     # a leitura cortada pelo tempo continua
        ficam.sort(key=lambda p: (self.estado.na_fila(f.nome, p.link) is not None, olhadas.get(self._marca_olhada(p), "")))
        return ficam[:max(vagas, 0)]

    def _marca_olhada(self, p: Pista) -> str:
        """A página com o prazo aberto que a busca mostra dela: a edição nova no mesmo endereço conta como página nunca aberta."""
        prazo = _pergunta_do_prazo(f"{p.titulo or ''}\n{p.resumo or ''}", _data_iso(p.data))
        prazo = prazo.dia if isinstance(prazo, Duvida) else prazo
        return self.estado._marca_da_pagina(f"{p.link} {prazo or ''}")

    def _cadeia(self, f: CfgFonte) -> list[Pista] | None:
        """A leitura em cadeia: os itens do último elo viram pistas; sem nada novo desde a última leitura, None."""
        import hashlib
        import time

        from ..descoberta.cadeia import Elo, Falha, Vazia, formatar, percorrer
        if not f.cadeia or f.pista is None:
            raise ValueError("fonte em cadeia sem elos ou sem o modelo da pista")
        relato: list[str] = []
        self.__dict__.pop("_vazia_da_cadeia", None)
        elos = [Elo(**e.model_dump()) for e in f.cadeia]
        hoje, inicio = hoje_local(), time.monotonic()
        fila, pedidos = self._fila(f, hoje), set()
        de_um_dia = len(UM_DIA.findall(f.url)) == 1
        sessao = {"sessao": True} if any(e.corpo for e in elos) else {}
        listas: dict[str, bytes | None] = {}                         # as listas de edições desta leitura, para o caderno do diário numerado

        def buscar(url: str, *corpo: Any) -> Any:
            pedidos.add(url)
            r = self.escada.buscar(url, *corpo, **sessao)
            if url in listas:
                listas[url] = r.conteudo
            return r

        def ler(url: str, guardado: dict[str, Any] | None = None) -> tuple[list[dict[str, Any]], list[Exception]]:
            """24/12/2026: os itens (da cadeia inteira ou, no que estava na fila, do elo que tinha falhado em diante) e os motivos do que não
            abriu. Antes a falha era só uma linha do relatório, e a lista vazia passava por boa: 2.471 leituras em cadeia, nenhuma falha.
            O que abriu sai da fila; o documento que não abriu fica nela (menos o do formulário: o endereço não diz o que foi pedido)."""
            ja, comeco, motivos = len(relato), guardado.get("elo", 0) if guardado else 0, []
            if f.edicoes and not comeco:
                listas[url] = None
            itens = percorrer(buscar, url, elos[comeco:], relato, guardado.get("item")) if guardado else percorrer(buscar, url, elos, relato)
            for u in pedidos - {x.endereco for x in relato if isinstance(x, Falha)}:
                fila.pop(u, None)
            for x in [x for x in relato[ja:] if isinstance(x, Falha)]:
                n = comeco + x.elo
                if "não existe" in str(x.motivo) and (x.endereco in fila if guardado else de_um_dia and not n):
                    fila.pop(x.endereco, None)                       # não houve edição, a de hoje ainda não saiu ou o documento saiu do site
                    relato.append(Vazia("a edição desse dia não existe ou ainda não saiu"))
                    continue
                motivos.append(x.motivo)
                if n and x.endereco and not elos[n].corpo:
                    fila.setdefault(x.endereco, {"em": hoje.isoformat(), "elo": n, "item": x.item})
            return itens, motivos
        itens: list[dict[str, Any]] = []
        motivos: list[Exception] = []
        # 24/12/2026: a busca do Diário Oficial de Goiás pedia o texto literal «{termo}»
        for modelo, vals in self._consultas(f, hoje, lambda: (motivos, itens)):      # noqa: B023 — o que se acumulou até ali
            if f.paginacao is None:
                novos, falhou = ler(preencher(modelo, hoje, vals))
                itens, motivos = itens + novos, motivos + falhou
                continue
            pg = f.paginacao.inicio                 # 17/11/2026 (C-20): a lista inteira, página após página, até vir vazia
            for pg in range(f.paginacao.inicio, f.paginacao.inicio + f.paginacao.maximo):
                novos, falhou = ler(preencher(modelo, hoje, {**vals, "pagina": pg, "deslocamento": (pg - f.paginacao.inicio) * f.paginacao.passo}))
                itens, motivos = itens + novos, motivos + falhou
                if not novos:
                    break
            relato.append(f"{pg - f.paginacao.inicio + 1} página(s) lida(s), {len(itens)} item(ns)")
        conferir_edicoes = self._cobrar_edicoes(f, elos, listas, pedidos, relato, fila, hoje) if f.edicoes else lambda: None
        if motivos and not itens:
            conferir_edicoes()
            self.relatorio.extend(f"{f.nome}: {x}" for x in relato[:10])
            raise motivos[0]
        atrasados: list[dict[str, Any]] = []
        for url in self._da_vez(f.nome, fila, pedidos, inicio):
            vieram, falhou = ler(url, fila[url])
            atrasados += vieram
            if falhou:
                if url in fila:                                      # falhou de novo: vai para o fim da fila, até o dia seguinte
                    fila[url] = fila.pop(url)
                break
        conferir_edicoes()
        self.relatorio.extend(f"{f.nome}: {x}" for x in relato[:10])
        if not itens and any(isinstance(x, Vazia) for x in relato):     # 31/12/2026: o dia sem publicação não é defeito da fonte
            self._vazia_da_cadeia = next(str(x) for x in relato if isinstance(x, Vazia))

        def em_pistas(itens: list[dict[str, Any]]) -> list[Pista]:
            pistas = [Pista(titulo=formatar(f.pista.titulo, i), link=formatar(f.pista.link, i), origem=f.nome,
                            data=str(i["data"]) if i.get("data") else None,   # 08/11/2026: a idade e a publicação também na cadeia
                            resumo=formatar(f.pista.resumo, i) if f.pista.resumo else None,
                            extra={**({"documento_texto": formatar(f.pista.texto, i)} if f.pista.texto else {}),
                                   **{k: i[k] for k in ("orgao", "edicao", "data", "protocolo", "caminho", "localidade",   # 08/11: e o prazo,
                                                        "uf", "municipio", "cidade", "inicio", "fim", "valor") if i.get(k)},   # o lugar e o valor
                                   **({"_item": {k: v for k, v in i.items() if k != "texto"}} if (f.destino or self.cfg.motor.destino) == "especial" else {})})
                      for i in itens]
            return [p for p in pistas if p.titulo.strip() and p.link.startswith("http")]
        pistas, atrasadas = em_pistas(itens), em_pistas(atrasados)
        ass = hashlib.sha256("\n".join(sorted(p.link for p in pistas)).encode()).hexdigest()
        if self._falta_do_ano:                                       # nem «sem mudança» nem lida: a lista do ano novo ainda falta
            return pistas + atrasadas
        if pistas and self._pagina_ja_lida(f, ass):
            return atrasadas or None
        self.estado.gravar_assinatura(f.nome, self._assinatura_com_a_regra(f, ass), _agora())
        return pistas + atrasadas

    def _cobrar_edicoes(self, f: CfgFonte, elos: list[Any], listas: dict[str, bytes | None], pedidos: set[str], relato: list[str],
                        fila: dict[str, dict[str, Any]], hoje: date) -> Callable[[], None]:
        """02/01/2027 (item 6 do parecer): o diário numerado. Anota no caderno as edições que as listas mostram e põe na fila o que falta: o
        documento que a própria lista aponta ou, no diário pedido por dia, as listas dos dias entre as duas edições lidas. Devolve a conferência,
        para depois de a fila ser lida."""
        from ..descoberta.cadeia import Falha, formatar
        caderno = self.estado.abrir_caderno(f.nome)
        por_dia = len(UM_DIA.findall(f.url)) == 1 and EDICAO_DE_ONTEM.search(f.url) is not None

        def vistas() -> dict[int, list[edicoes.Edicao]]:
            saida: dict[int, list[edicoes.Edicao]] = {}
            for url, conteudo in listas.items():
                for e in edicoes.da_lista(conteudo, url, elos[0], f.edicoes, _para_data) if conteudo else []:
                    saida.setdefault(e.numero, []).append(e)
            return saida

        def endereco(e: edicoes.Edicao) -> str:
            return formatar(elos[1].url or "", e.item) if len(elos) > 1 else ""

        def dias(x: dict[str, Any]) -> list[str]:
            """As listas dos dias em que a edição que falta pode ter saído, com o que a fila guarda de cada uma."""
            if not (por_dia and x["de"] and x["ate"]):
                return []
            de, ate = date.fromisoformat(x["de"]), date.fromisoformat(x["ate"])
            return [(de + timedelta(days=n + 1)).isoformat() for n in range((ate - de).days or 1)][:POR_LER_DIAS]
        antes, na_lista = caderno.get("ultima"), vistas()
        if aviso := edicoes.anotar(caderno, [e for v in na_lista.values() for e in v], hoje):
            self.relatorio.append(f"{f.nome}: {aviso}")
        cobradas = {int(n) for n in caderno.get("faltam", {})} | ({antes} if antes is not None else set())
        if caderno.get("ultima") != antes or "enderecos" not in caderno:
            lidos = set(caderno.get("enderecos") or []) if antes is not None else {endereco(e) for v in na_lista.values() for e in v}
            caderno["enderecos"] = [endereco(e) for e in na_lista.get(caderno.get("ultima"), [])]
        else:
            lidos = set(caderno["enderecos"])
        for n in sorted(cobradas & set(na_lista)):                   # da última já vista, só a edição extra, que leva o mesmo número
            for e in na_lista[n]:
                if (u := endereco(e)) and u not in pedidos and u not in lidos:
                    fila.setdefault(u, {"em": hoje.isoformat(), "elo": 1, "item": e.item})
        for n, x in caderno.get("faltam", {}).items():
            for dia in dias(x) if int(n) not in na_lista else []:
                if (u := preencher(f.url, date.fromisoformat(dia))) not in pedidos:
                    fila.setdefault(u, {"em": dia})

        def conferir() -> None:
            falhas = [x for x in relato if isinstance(x, Falha)]
            agora, abertos = vistas(), pedidos - {x.endereco for x in falhas}
            responderam = pedidos - {x.endereco for x in falhas if "não existe" not in str(x.motivo)}     # o dia com 404 é dia sem edição

            def lida(n: int) -> bool | None:
                x = caderno["faltam"][str(n)]
                guardados = x.setdefault("enderecos", [])
                guardados += [u for e in agora.get(n, []) if (u := endereco(e)) and u not in guardados]
                if guardados:
                    x["enderecos"] = [u for u in guardados if u not in abertos]
                    if not x["enderecos"]:
                        return True
                    return False if all(u in pedidos and u not in fila for u in x["enderecos"]) else None    # pedido, e o site disse que não existe
                if por_dia:
                    return False if all(preencher(f.url, date.fromisoformat(d)) in responderam for d in dias(x)) else None
                return False if len(agora) > 1 else None             # a lista do ano sem o número; a página só da edição do dia nada prova
            self.relatorio.extend(f"{f.nome}: {x}" for x in edicoes.conferir(caderno, hoje, lida))
        return conferir

    def _fila(self, f: CfgFonte, hoje: date) -> dict[str, dict[str, Any]]:
        """O que falta ler desta fonte (24/12/2026): o que não abriu nos outros dias e, na fonte que pede a edição de ontem, a leitura de
        hoje e a dos dias em que o motor não rodou. Quem lê tira da fila o endereço que abre."""
        novos: dict[str, dict[str, Any]] = {}
        if f.paginacao is None and EDICAO_DE_ONTEM.search(f"{f.url} {f.valores}"):
            ultima = _dia_local(self.estado._fonte(f.nome).get("ultima")) or hoje
            for n in range(min(max((hoje - ultima).days, 1), POR_LER_DIAS)):
                dia = hoje - timedelta(days=n)
                for vals in combinacoes(f.valores, dia):
                    novos.setdefault(preencher(f.url, dia, vals), {"em": dia.isoformat()})
        fila = self.estado.abrir_fila(f.nome, novos)
        for url in [u for u, x in fila.items() if (hoje - date.fromisoformat(x["em"])).days > POR_LER_DIAS]:
            del fila[url]
        return fila

    def _da_vez(self, fonte: str, fila: dict[str, dict[str, Any]], pedidos: set[str], inicio: float) -> Iterable[str]:
        """Os endereços da fila que esta leitura (começada em inicio) pede, um a um, enquanto o site responde depressa."""
        import time
        da_vez = [u for u in fila if u not in pedidos][:POR_LER_POR_VEZ]
        for n, url in enumerate(da_vez):
            if url not in fila:                                      # já abriu nesta leitura: a lista de um dia traz o documento dele
                continue
            if time.monotonic() - inicio > POR_LER_ATE_S:
                self.relatorio.append(f"{fonte}: o site está lento; {len(da_vez) - n} endereço(s) da fila ficam para o dia seguinte")
                return
            yield url

    def _api(self, f: CfgFonte) -> list[Pista]:
        """Uma consulta por combinação de valores, com paginação; a primeira falha de uma combinação não derruba as outras."""
        import functools
        import time

        import jmespath
        hoje, inicio = hoje_local(), time.monotonic()
        pistas: list[Pista] = []
        erros: list[str] = []
        fila, pedidos, abriu = self._fila(f, hoje), set(), False
        vazias: list[bool] = []                                      # cada resposta trouxe a lista no lugar certo, e sem item?
        buscar = functools.partial(self.escada.buscar, serve=lambda r: dados_abertos.traz_os_dados(r.conteudo, f.json_em)) if f.json_em \
            else self.escada.buscar

        def ler(url: str, qual: Any) -> Any:
            """O que a consulta trouxe; None se ela não abriu (o motivo fica em erros)."""
            nonlocal abriu
            pedidos.add(url)
            try:
                doc = dados_abertos.carregar_json(buscar, url, f.json_em)
            except (Bloqueado, Indisponivel, Pendente, ValueError) as e:
                if isinstance(e, Pendente) and not abriu:
                    raise
                erros.append(f"{type(e).__name__}: {str(e)[:220]} · {url.split('?')[0]} {qual}")   # o motivo primeiro
                return None
            abriu = True
            fila.pop(url, None)
            return doc
        for modelo, vals in self._consultas(f, hoje, lambda: (erros, pistas)):       # noqa: B023 — o que se acumulou até ali
            paginas = range(f.paginacao.inicio, f.paginacao.inicio + f.paginacao.maximo) if f.paginacao else [None]
            for pg in paginas:
                url = preencher(modelo, hoje, {**vals, **({"pagina": pg, "deslocamento": (pg - f.paginacao.inicio) * f.paginacao.passo}
                                                          if pg is not None else {})})
                doc = ler(url, {k: (v[:30] + "…" if len(v) > 30 else v) for k, v in vals.items()})
                if doc is None:
                    break
                novas = dados_abertos.pistas_da_api(doc, f.caminhos, f"{f.nome}")
                vazias.append(jmespath.search(f.caminhos["itens"], doc) == [])
                self._lista_vazia = all(vazias)                      # a consulta que mudou de formato não se esconde atrás de outra vazia
                pistas += novas
                total = jmespath.search(f.paginacao.total, doc) if f.paginacao and f.paginacao.total else None
                if not novas or pg is None or (total is not None and pg >= int(total)):
                    break
            if f.json_em and not abriu:                              # nenhum degrau trouxe os dados: uma subida da escada por leitura
                break
        if erros:
            self.relatorio.extend(f"{f.nome}: {e}" for e in erros[:10])
        if erros and not pistas:
            raise Bloqueado("; ".join(erros[:3]))
        for url in self._da_vez(f.nome, fila, pedidos, inicio):
            doc = ler(url, "(da fila)")
            if doc is None:                                          # falhou de novo: vai para o fim da fila, até o dia seguinte
                fila[url] = fila.pop(url)
                self.relatorio.append(f"{f.nome}: {erros[-1]}")
                break
            vazias.append(jmespath.search(f.caminhos["itens"], doc) == [])
            self._lista_vazia = all(vazias)
            pistas += dados_abertos.pistas_da_api(doc, f.caminhos, f"{f.nome}")
        return pistas

    @staticmethod
    def _casa(texto: str, itens: list[str], titulo: str | None = None) -> bool:
        poupa = None
        for x in itens:
            if m := _DUVIDOSO_PROPRIO.match(x):
                if re.search(_sem_acento(m[1]), texto if titulo is None else titulo, re.I):
                    continue
                x = DUVIDOSO + x[m.end():]
            if x.startswith(DUVIDOSO):
                if poupa is None:
                    poupa = chama_entidades_ou_projetos(texto if titulo is None else titulo)
                if poupa:
                    continue
                x = x[len(DUVIDOSO):]
            if x.startswith("re:"):
                if re.search(_sem_acento(x[3:]), texto, re.I):
                    return True
            elif _sem_acento(x) in texto:
                return True
        return False

    def _extrair(self, paginas: list[str], ex: "CfgExtracao | None" = None) -> dict[str, Any]:
        """A extração própria do motor: o primeiro trecho, na ordem das páginas, que casa com a expressão de cada item."""
        ex = ex or self.cfg.extracao
        itens: dict[str, dict] = {}
        for item, padroes in ex.itens.items():
            for n, texto in enumerate(paginas, 1):
                t = re.sub(r"[ \t]+", " ", leitores.sem_ligaduras(texto))
                achou = next((m for rx in padroes if (m := re.search(rx, t, re.I | re.S))), None)
                if achou:
                    valor = re.sub(r"\s+", " ", achou.group(1) if achou.lastindex else achou.group(0)).strip(" .;:,–-")
                    trecho = re.sub(r"\s+", " ", t[max(0, achou.start() - 80):achou.end() + 80]).strip()
                    itens[item] = {"valor": valor[:300], "trecho": trecho[:500], "pagina": n}
                    break
        # o item que o motor declara como seu nunca vai para a extração genérica, mesmo quando a dele não encontra
        nao = sorted(set(ex.nao_certificar) | set(ex.itens))
        return {k: v for k, v in (("itens", itens), ("nao_certificar", nao)) if v}

    def vigiar_original(self, livro: dict[str, Any], intervalo_dias: float = 7, maximo: int = 10, limite_s: float | None = None) -> list[Achado]:
        """O mapa do site ORIGINAL do livro (a origem confirmada), pedido pela rede neural (titular, 23/10/2026): as URLs
        novas que têm a ver com o livro (a próxima oportunidade, os arquivos, os dados). O motor guarda o que já viu de cada
        domínio (nunca o livro); na primeira visita, a base: só o que for relevante e recente; cada domínio, no máximo uma
        vez por intervalo."""
        from datetime import datetime, timedelta, timezone

        from ..descoberta import mapa_original as M
        link = livro.get("link_oficial")
        if not link:
            return []
        raiz = M.base(link)
        dominio = raiz.split("//", 1)[-1]
        antes = self.estado.mapa_verificado_em(dominio)
        if antes and datetime.fromisoformat(antes) > datetime.now(timezone.utc) - timedelta(days=intervalo_dias):
            return []
        import time
        fim = time.monotonic() + limite_s if limite_s else None

        def _buscar(u: str):                                 # 22/12/2026: o site lento para no limite, e a visita fica registrada
            if fim and time.monotonic() > fim:
                raise Indisponivel(f"o tempo deste site acabou ({limite_s:.0f} s)")
            return self.escada.buscar(u, leves=True)
        try:
            pistas, completa = M.urls_recentes(_buscar, raiz)
        except M.SiteForaDoAr as e:                          # visitado: volta na próxima semana, e a vez passa ao site seguinte
            self.relatorio.append(f"mapa do site original {dominio}: {str(e)[:200]}")
            self.estado.marcar_mapa(dominio, [], _agora())
            return []
        vistas = self.estado.mapa_visto(dominio)
        primeira = not vistas
        palavras = M.palavras_proprias(f"{livro.get('titulo') or ''} {livro.get('programa') or ''}")
        if not str(livro.get("id") or "").startswith("captacao-"):      # 23/12/2026: na ficha do financiador, o nome da casa É o assunto
            palavras -= M.palavras_da_casa(pistas, palavras)
        numero = livro.get("numero")
        arquivado = livro.get("fase") == "arquivo"
        entregar: list[tuple[Pista, str]] = []
        for p in pistas:
            if p.link in vistas or p.link.rstrip("/") == link.rstrip("/"):
                continue
            motivo = None if arquivado and M.passada(p.link) else M.relevancia(p.link, palavras, numero)
            # na leitura parcial (o site grande, ou o tempo) a página velha pode só não ter sido vista antes: vale a recente
            if motivo and ((not primeira and completa) or M.recente(p)):
                entregar.append((p, motivo))
        # C-01: o mapa só é marcado depois da entrega — a página relevante que não abriu fica para a próxima vigília
        relevantes = {p.link for p, _ in entregar}
        nesta_rodada = {p.link for p, _ in entregar[:maximo]}
        self.relatorio.append(f"mapa do site original {dominio}: {len(pistas)} URL(s), {len(entregar)} nova(s) do livro"
                              f"{' (primeira visita: a base)' if primeira else ''}")
        achados = []
        m = self.cfg.motor
        for p, motivo in entregar[:maximo]:
            documento = None
            try:
                r = _buscar(p.link)
                lido = self.leitura.ler(r.conteudo, p.link)
                documento = {"url": p.link, "sha256": lido.sha256, "tipo": lido.tipo, "leitor": lido.leitor, "oficial": False,
                             "paginas": [x.texto for x in lido.paginas], "alertas": lido.alertas, "injecao": lido.dados.get("injecao")}
            except (Bloqueado, Indisponivel, Pendente, leitores.SemLeitor) as e:
                self.relatorio.append(f"mapa do site original: {p.link} não lido ({str(e)[:120]})")
            achados.append(Achado(id=f"{m.id}-mapa-{hashlib.sha256(p.link.encode()).hexdigest()[:16]}", motor=m.id, encontrado_em=_agora()[:10],
                                  link_divulgacao=p.link, link_oficial=p.link, titulo=livro.get("titulo") or p.titulo,
                                  dados={"livro_id": livro["id"], "origem": "mapa do site original", "motivo": motivo, "modificado_em": p.data},
                                  documento=documento))
        # vista: a página não relevante e a entregue nesta rodada (com ou sem documento: o achado chega com o link, C-01); a
        # relevante que ficou além do limite da rodada volta na próxima vigília (antes era marcada e se perdia)
        self.estado.marcar_mapa(dominio, [p.link for p in pistas if p.link not in relevantes or p.link in nesta_rodada], _agora())
        return achados

    def pesquisar(self, livro: dict[str, Any]) -> Achado | None:
        """A pesquisa focada pedida pela rede neural (fase 3 do Cartório): o motor da oportunidade relê a divulgação e o
        oficial do livro, segue até o documento e aplica a sua extração própria. A informação vai direto ao livro."""
        import msgspec
        link = livro.get("link_oficial") or livro.get("link_divulgacao")
        if not link:
            return None
        leitura = self.cfg.leitura.model_copy(update={"documentos": True, "paginas_dos_achados": True, "seguir_oficial": True,
                                                       "max_documentos": max(1, self.cfg.leitura.max_documentos)})
        extra: dict[str, Any] = {}
        if re.search(r"#ato-\d+$", link):                             # 31/12/2026: o ato, nunca a edição inteira do Diário
            from ..leitura.atos import ato_do_endereco
            try:
                texto = ato_do_endereco(self.leitura.ler(self.escada.buscar(link).conteudo, link).texto, link, livro.get("titulo"))
            except (Bloqueado, Indisponivel, Pendente, leitores.SemLeitor):
                texto = None
            if not texto:
                return None
            extra = {"documento_texto": texto}
        original, self.cfg = self.cfg, self.cfg.model_copy(update={"leitura": leitura})
        try:
            fonte = CfgFonte(nome="pesquisa focada", url=livro.get("link_divulgacao") or link)
            a = self._achado(fonte, Pista(titulo=livro.get("titulo") or "", link=link, origem="pesquisa focada pedida pela rede neural", extra=extra), 0)
        finally:
            self.cfg = original
        if a is None or not a.documento:
            return None
        a.dados.pop("sem_livro", None)                              # a informação de um livro que já existe chega a ele (R70)
        return msgspec.structs.replace(a, id=f"{self.cfg.motor.id}-pesquisa-{livro['id']}-{_agora()[:10]}",
                                       dados={**(a.dados or {}), "livro_id": livro["id"], "origem": "pesquisa focada pedida pela rede neural"})

    def _seguir_oficial(self, pista: Pista) -> tuple[str, str, dict] | None:
        """Da página de divulgação ao documento oficial: (oficial, divulgação, documento lido) ou None."""
        from ..descoberta import fonte_oficial
        try:
            pagina = self.escada.buscar(pista.link)
            _datar_pela_pagina(pista, pagina.conteudo)                # 08/11/2026: a data lida na própria divulgação
            self._texto_da_divulgacao = _texto_simples(pagina.conteudo)
            self._html_da_divulgacao = pagina.conteudo.decode("utf-8", errors="replace") if isinstance(pagina.conteudo, bytes) else pagina.conteudo
            cands = fonte_oficial.candidatos(pagina.conteudo, pista.link, pista.titulo)
        except (Bloqueado, Indisponivel, Pendente) as e:
            self.relatorio.append(f"seguir até o oficial: divulgação não lida ({pista.link}: {str(e)[:120]})")
            return None
        for c in cands:
            try:
                r = self.escada.buscar(c["url"])
                lido = self.leitura.ler(r.conteudo, c["url"])
            except (Bloqueado, Indisponivel, Pendente, leitores.SemLeitor) as e:
                self.relatorio.append(f"seguir até o oficial: {c['url']} não lido ({str(e)[:120]})")
                if "não existe" not in str(e):                       # 02/01/2027: o prazo pode estar só no edital que não abriu
                    self._nao_abriu, self._edital_fora = f"o edital não abriu: {str(e)[:140]}", c["url"]
                continue
            doc = {"url": c["url"], "sha256": lido.sha256, "tipo": lido.tipo, "leitor": lido.leitor, "oficial": not r.copia_arquivada,
                   "paginas": [p.texto for p in lido.paginas], "alertas": lido.alertas + [f"achado a partir da divulgação ({c['pontos']} pontos)"],
                   "injecao": lido.dados.get("injecao")}
            return fonte_oficial.endereco_que_fica(c["url"], pista.link), pista.link, doc
        return None

    def _lida_hoje(self, nome: str) -> bool:
        """R49 (titular, 08/11/2026): o local lido HOJE (no dia de Brasília) sem erro não se lê de novo no mesmo dia; com erro
        (bloqueio, pendente no computador local), tenta de novo."""
        import os
        if os.environ.get("ELDORADO_FORCAR") == "1":                # o acionamento à mão (a titular força a leitura) vale sempre
            return False
        f = self.estado._fonte(nome)
        return f.get("situacao") != "erro" and _dia_local(f.get("ultima")) == hoje_local()

    def _subpaginas(self) -> Iterable[Achado]:
        """R49: a segunda etapa de cada local — as subpáginas novas do domínio de cada fonte e de cada alvo, uma vez por dia
        (descoberta/subpaginas.py). As que o léxico aceita viram achado como qualquer pista."""
        cv = self.cfg.canivete
        if not cv.subpaginas:
            return
        from urllib.parse import urlsplit

        from ..descoberta import subpaginas as S
        def base(u: str) -> str:
            s = urlsplit(preencher(u, hoje_local()) if "{hoje" in u else u)
            return f"{s.scheme}://{s.netloc}".lower() if s.netloc else ""

        com_mapa = {base(f.url) for f in self.cfg.fonte if f.tipo == "mapa" and f.url}
        bases = [base(f.url) for f in self.cfg.fonte if f.tipo in ("pagina", "feed", "wordpress") and f.url]
        for a in self.cfg.alvo:
            if not a.enderecos:
                continue
            if self.cfg.lexico.territorio != "livre":              # o alvo fora do território (R27) não tem a segunda etapa
                from ...base.missao.regras_portao import municipal_fora_de_goias
                if municipal_fora_de_goias({"titulo": a.nome, "orgao": a.orgao or "", "url": a.enderecos[0], "uf": None}) \
                        or _prefeitura_de_outro_estado(a.enderecos[0]):
                    continue
            bases.append(base(a.enderecos[0]))
        vistos: set[str] = set()
        unicas = []
        for b in bases:                                            # o mesmo domínio com e sem www. é um só
            chave = (urlsplit(b).hostname or "").removeprefix("www.")
            if b and chave not in vistos and b not in com_mapa and not S.SEM_DOMINIO.search(urlsplit(b).hostname or ""):
                vistos.add(chave)
                unicas.append(b)
        bases = sorted(unicas, key=lambda b: self._ultima(f"subpáginas · {urlsplit(b).netloc}"))

        abriu: list[str] = []

        def ler(url: str) -> bytes | None:
            """O mapa ou o feed que não existe só não dá a segunda etapa. O site que não respondeu nem ao robots.txt não recebe os outros
            quatro pedidos (25/12/2026): cada um esperava o tempo inteiro, até 4 minutos por site e por dia."""
            try:
                conteudo = self.escada.buscar(url, mapa=True).conteudo
            except Exception as e:  # noqa: BLE001
                if not abriu and not RESPONDEU.search(str(e)):
                    raise _SiteCalado(str(e)[:160]) from e
                conteudo = None
            abriu.append(url)
            return conteudo

        for raiz in bases:
            host = urlsplit(raiz).netloc
            nome = f"subpáginas · {host}"
            if self._lida_hoje(nome):
                continue
            if self._acabou_o_tempo("as subpáginas dos domínios restantes"):
                return
            abriu.clear()
            try:
                vistas = self.estado.mapa_visto(host)
                pistas, memorizar, rota = S.novas(ler, raiz, hoje_local(), vistas, cv.subpaginas_janela_dias)
            except _SiteCalado as e:                                # não é falha a repetir em cada acionamento: volta amanhã, com o motivo
                pistas, memorizar, rota = [], [], "o site não respondeu à segunda etapa"
                self.relatorio.append(f"{nome}: {rota} ({e})")
            except Exception as e:  # noqa: BLE001 — a segunda etapa nunca derruba o motor
                self.estado.leitura(nome, _agora(), erro=f"{type(e).__name__}: {str(e)[:200]}")
                continue
            if memorizar:
                self.estado.marcar_mapa(host, memorizar, _agora())
            entregues = 0
            for pista in pistas:
                idade = _idade_dias(pista.data)
                if idade is not None and idade > cv.subpaginas_janela_dias:
                    continue
                if entregues >= cv.subpaginas_por_dominio:
                    break
                if not self._passa_entrada(pista) or self._ja_entregue(pista.link):
                    continue
                if self.estado.tentada_hoje(nome, pista.link, hoje_local()):
                    continue
                fonte = CfgFonte(nome=nome, url=raiz + "/", tipo="mapa", papel="alternativa")
                try:
                    a = self._achado(fonte, pista, entregues)
                except Exception as e:  # noqa: BLE001
                    self.relatorio.append(f"{nome}: o achado {pista.link[:100]} falhou ({type(e).__name__})")
                    continue
                if a is not None:
                    entregues += 1
                    self.estado.marcar_entregue(pista.link, _agora(), a.id, nome)
                    yield a
            # 25/12/2026 (R70, o motivo de a fonte não trazer nada): 173 dos 275 domínios sem mapa nem feed apareciam como «sem mudança»
            sem_rota = rota if rota == S.SEM_ROTA or not abriu else None
            self.estado.leitura(nome, _agora(), achados=entregues, sem_mudanca=not pistas and not sem_rota, detalhe=sem_rota)
            self.relatorio.append(f"{nome}: {rota}; {len(pistas)} página(s) nova(s), {entregues} achado(s)")

    def _ja_entregue(self, link: str) -> bool:
        """08/11/2026 (parecer): o mesmo edital pelo RSS (www.) e pela página (sem www., com ou sem a barra final) entrava duas
        vezes. Confere o endereço e as variantes dele no registro de entregues (o registro não muda: compatível com o que já
        foi entregue)."""
        return any(self.estado.ja_entregue(v) for v in _variantes_do_endereco(link))

    def _lexico_da(self, fonte: CfgFonte) -> CfgLexico | None:
        """O léxico próprio da fonte (None: o do motor); com exige_prazo na fonte, o mesmo léxico pedindo prazo aberto."""
        return (fonte.lexico or self.cfg.lexico).model_copy(update={"exige_prazo": True}) if fonte.exige_prazo else fonte.lexico

    def _lx(self) -> CfgLexico:
        """09/11/2026 (R50): o léxico em uso — o da fonte que está sendo lida, quando ela tem o próprio, ou o do motor."""
        return getattr(self, "_lexico_fonte", None) or self.cfg.lexico

    def _velha_pela_pagina(self, pista: Pista, documento: dict | None) -> bool:
        """08/11/2026 (parecer): a idade também depois da leitura, quando a pista veio sem data e a data foi lida na página
        (a notícia de 2019 achada pela busca HTML). Não vale para o alvo vigiado (o portal muda e a data dele é a do
        portal) nem quando o texto cita uma data dentro da janela (o prazo de agora): a data da página pode estar errada."""
        lx = self._lx()
        extra = pista.extra or {}
        if not (lx.idade_maxima_dias and extra.get("data_lida_na_pagina") and pista.data) or str(pista.origem or "").startswith("alvo ") or \
                extra.get("chave_da_chamada"):                       # a página permanente do financiador: a data é a do portal
            return False
        idade = _idade_dias(pista.data)
        if idade is None or idade <= lx.idade_maxima_dias:
            return False
        # 31/12/2026: a data do bloco de notícias relacionadas é de outra oportunidade (a notícia de 2015 passava por nova)
        if documento and _cita_data_recente(_sem_relacionadas("\n".join(documento.get("paginas") or [])), lx.idade_maxima_dias):
            return False
        motivo = f"publicada há mais de {lx.idade_maxima_dias} dias (data lida na página)"
        if not hasattr(self, "_barradas_na_entrada"):
            self._barradas_na_entrada = {}
        self._barradas_na_entrada[motivo] = self._barradas_na_entrada.get(motivo, 0) + 1
        return True

    def _passa_entrada(self, pista: Pista) -> bool:
        """O filtro de entrada (08/11/2026): o léxico, o título genérico de link, a idade e o território. A pista que não passa
        não é lida nem entregue (o motivo vai ao relatório, contado por fonte)."""
        motivo = self._motivo_entrada(pista)
        if motivo:
            if not hasattr(self, "_barradas_na_entrada"):
                self._barradas_na_entrada = {}
            self._barradas_na_entrada[motivo] = self._barradas_na_entrada.get(motivo, 0) + 1
            return False
        return True

    def _motivo_entrada(self, pista: Pista) -> str | None:
        # 02/01/2027: o texto da própria página já provou a chamada, e o endereço foi escolhido na configuração: do léxico, só os vetos do título
        da_pagina = bool((pista.extra or {}).get("chave_da_chamada"))
        if not self._passa_lexico(pista.titulo, pista.resumo or "", "" if da_pagina else pista.link or "", chamada=da_pagina):
            return "léxico"
        if TITULO_GENERICO.search(pista.titulo or "") and not NOME_DE_ARQUIVO.search(pista.titulo or "") and not DOCUMENTO.search(pista.link or ""):
            return "título genérico de link (menu ou chamada de notícia)"
        if (pista.extra or {}).get("situacao") == "encerrada":    # 08/11/2026: o rótulo ao lado do link ("Encerrado")
            return "situação encerrada no item da lista"
        lx = self._lx()
        if lx.idade_maxima_dias:
            # sem a data da fonte, a data no começo do título ("05/12/2023 | EDITAL ...", comum nas tabelas das prefeituras)
            inicio = re.match(r"\s*(\d{2}/\d{2}/\d{4})", pista.titulo or "")
            idade = _idade_dias(pista.data or (inicio.group(1) if inicio else None))
            # 25/12/2026: a data da fonte pode ser a da abertura; o edital aberto há seis meses, com a inscrição ainda aberta, não é velho
            if idade is not None and idade > lx.idade_maxima_dias and not _prazo_estruturado_vigente(pista):
                return f"publicada há mais de {lx.idade_maxima_dias} dias"
            fim = _prazo_no_titulo(pista.titulo or "")             # 08/11/2026: "… até 22 de out. de 2026" (os agregadores)
            if fim is not None and fim < hoje_local():
                return "prazo de inscrição vencido (no título)"
        if lx.territorio != "livre":
            from ...base.missao.regras_portao import municipal_fora_de_goias
            orgao = str((pista.extra or {}).get("orgao") or "")
            uf = str((pista.extra or {}).get("uf") or "").upper() or None     # 08/11: a UF do item, quando a fonte traz
            r = {"titulo": f"{pista.titulo} {(pista.resumo or '')[:300]}", "orgao": orgao, "url": pista.link, "uf": uf}
            if municipal_fora_de_goias(r):
                return "município de outro estado (não capital)"
            if lx.territorio == "goias_nacional":
                from ...base.missao.fora_de_goias import publica_de_outro_estado
                if publica_de_outro_estado(r):
                    return "governo de outro estado (o motor lê só Goiás e nacional)"
        return None

    def _usa_lista_comum(self, lx: CfgLexico) -> bool:
        """02/01/2027: a lista única de palavras que chamam edital vale em todo motor que busca edital; não no que só acompanha ou vigia."""
        return lx.entrada_comum and self.cfg.motor.papel in ("busca", "claude")

    def _passa_lexico(self, titulo: str, resumo: str = "", link: str = "", chamada: bool = False) -> bool:
        lx = self._lx()
        t, tudo = _sem_acento(titulo), _sem_acento(f"{titulo} {resumo}")
        comum = self._usa_lista_comum(lx)
        if lx.termos and not chamada and not self._casa(t if lx.termos_em == "titulo" else tudo, lx.termos) and not (comum and chama_edital(t)):
            return False
        if comum:                                                      # «extrato do edital», «concurso de projetos»: a palavra solta não barra
            t, tudo = sem_falsos_barrados(t), sem_falsos_barrados(tudo)
        if lx.vetos_endereco and link and self._casa(link.lower(), lx.vetos_endereco, tudo) and not self._casa(t, lx.salvos):
            return False
        if lx.vetos_inicio and self._casa(tudo, lx.vetos_inicio):      # 31/12/2026: o objeto está no começo do ato, não no título
            return False
        return not (lx.vetos and self._casa(t, lx.vetos) and not self._casa(t, lx.salvos))

    def _achado(self, fonte: CfgFonte, pista: Pista, n: int) -> Achado | None:
        degrau_lista = getattr(self.escada, "ultimo_degrau", None)
        r = None
        documento = None
        if fonte.municipios and fonte.tipo == "metabusca":          # 02/01/2027: a vez desta página na busca por grupo de cidades
            self.estado.olhou(fonte.nome, self._marca_olhada(pista), hoje_local())
        # o link encontrado é a DIVULGAÇÃO; a origem é só o candidato da busca cega (seguir_oficial), decidida por livro depois
        oficial, divulgacao = None, pista.link
        # 08/11/2026: o "arquivo.pdf/view" do Plone (gov.br, MPT) é a página de exibição; o arquivo é o endereço sem o /view
        doc_link = VISTA_PLONE.sub(r"\1", pista.link)
        ler = (self.cfg.leitura.documentos and DOCUMENTO.search(doc_link)) or (self.cfg.leitura.paginas_dos_achados and not DOCUMENTO.search(doc_link))
        texto_do_ato = (pista.extra or {}).get("documento_texto")
        html_bruto = titulo_da_pagina = None
        divulgado = ""                                              # a página que levou ao oficial: o prazo pode estar só nela
        self._texto_da_divulgacao, self._nao_abriu, self._edital_fora = "", "", None
        self._html_da_divulgacao = None
        if fora := self._lugar_de_fora(pista, None):                # o endereço já diz a cidade: nem se gasta a leitura
            self._barrar(fora)
            return None
        if texto_do_ato:                                            # o ato já recortado do documento oficial: é o próprio documento
            from ...base.nucleo.seguranca import injecao
            documento = {"url": pista.link, "sha256": hashlib.sha256(texto_do_ato.encode()).hexdigest(), "tipo": "ato", "leitor": "atos",
                         "oficial": False, "paginas": [texto_do_ato], "alertas": [], "injecao": injecao(texto_do_ato)}   # o ato como publicado
            ler = False
        if self.cfg.leitura.seguir_oficial and not texto_do_ato and not DOCUMENTO.search(doc_link) and n < self.cfg.leitura.max_documentos:
            self._texto_da_divulgacao = ""
            achado_oficial = self._seguir_oficial(pista)
            divulgado = self._texto_da_divulgacao if achado_oficial else ""
            if achado_oficial:
                oficial, divulgacao, documento = achado_oficial
                ler = False
            else:                                                   # 31/12/2026: o edital publicado no Prosas é a própria página dele
                from ..descoberta.fonte_oficial import edital_do_prosas
                oficial = edital_do_prosas(pista.link)
        if ler and n >= self.cfg.leitura.max_documentos:
            self._nao_abriu = f"o teto de {self.cfg.leitura.max_documentos} documentos desta leitura acabou antes dela"
        elif ler:
            try:
                r = self.escada.buscar(doc_link)
                lido = self.leitura.ler(r.conteudo, doc_link)
            except (Bloqueado, Indisponivel, Pendente, leitores.SemLeitor) as e:
                # o achado não se perde por causa do documento: ele segue sem o documento, que é lido depois (Fase 8)
                segue = "" if self._lx().exige_prazo else ", achado entregue sem ele"
                self.relatorio.append(f"{fonte.nome}: documento não lido{segue} ({pista.link}: {str(e)[:200]})")
                r = lido = None
                divulgado = self._texto_da_divulgacao                # 02/01/2027: a página abriu no primeiro pedido e não no segundo: vale o que se leu
                if not divulgado.strip() and "não existe" not in str(e):
                    self._nao_abriu = str(e)[:160] or type(e).__name__
            if lido is not None:
                titulo_da_pagina = lido.dados.get("titulo") if lido.tipo == "html" else None       # o do PDF é o nome do arquivo de quem o fez
                documento = {"url": doc_link, "sha256": lido.sha256, "tipo": lido.tipo, "leitor": lido.leitor, "oficial": False,
                             "paginas": [p.texto for p in lido.paginas], "alertas": lido.alertas, "injecao": lido.dados.get("injecao")}
                if not "".join(documento["paginas"]).strip():
                    self._nao_abriu, self._edital_fora = "abriu sem nenhum texto", None
                if lido.tipo in ("html", "pagina") and r is not None:
                    html_bruto = r.conteudo.decode("utf-8", errors="replace")
                    _datar_pela_pagina(pista, html_bruto)             # 08/11/2026: a data lida na própria página
        if self._velha_pela_pagina(pista, documento):
            return None
        if fora := self._lugar_de_fora(pista, self._html_da_divulgacao or html_bruto):
            self._barrar(fora)
            return None
        if self._lx().vetos_pagina and documento:                     # 10/12/2026: o veto pelo texto da página lida
            corpo = _sem_acento(" ".join(str(x) for x in (documento.get("paginas") or []))[:60000] + " " + divulgado[:6000])
            tit = _sem_acento(pista.titulo or "")
            if self._casa(corpo, self._lx().vetos_pagina, tit) and not self._casa(tit, self._lx().salvos):
                motivo = "a página lida casa com um veto do motor (vetos_pagina)"
                if not hasattr(self, "_barradas_na_entrada"):
                    self._barradas_na_entrada = {}
                self._barradas_na_entrada[motivo] = self._barradas_na_entrada.get(motivo, 0) + 1
                return None
        duvida = None
        if self._lx().exige_prazo and not str(pista.origem or "").startswith("alvo ") and not _prazo_estruturado_vigente(pista) and \
                not self._continuo(pista, documento, divulgado):
            resposta = _pergunta_do_prazo("\n".join([pista.titulo or "", pista.resumo or "", *((documento or {}).get("paginas") or []), divulgado]),
                                          _data_iso(pista.data))
            if resposta is None and self._nao_abriu and fonte.nome != "pesquisa focada" and \
                    not (self._edital_fora and self._prazo_ja_passou(pista, documento)):
                # 02/01/2027: não abriu não é «li e não tem prazo»: volta no dia seguinte
                self.estado.guardar_nao_abriu(fonte.nome, pista, self._nao_abriu, hoje_local(), urllib.parse.urlsplit(self._edital_fora or "").netloc or None)
                self._barrar("a página não abriu: volta no dia seguinte (exige_prazo)")
                return None
            if resposta is None:
                self._barrar("sem prazo de inscrição vigente na página lida (exige_prazo)")
                return None
            duvida = resposta if isinstance(resposta, Duvida) else None
        motivo = self._motivo_da_leitura(pista, documento)
        if motivo:
            self._barrar(motivo)
            return None
        if duvida:                                                    # entra como as outras, sem data de fim: o Interceptador e o Cartório conferem
            self._contar_duvida()
        canivete = self._canivete(documento, texto_do_ato, html_bruto, pista.link)
        escada = {"motor": self.cfg.motor.id, "fonte": fonte.nome, "degrau": (r.degrau if ler and r is not None else None) or degrau_lista}
        m = self.cfg.motor
        chave = hashlib.sha256(self._chave(pista).encode()).hexdigest()[:16]
        titulo = pista.titulo
        do_endereco = (pista.extra or {}).get("titulo_do_endereco")
        do_mapa = pista.origem == "mapa do site"                  # 27/12/2026: o endereço não é título
        da_pagina = (_titulo_da_pagina(titulo, canivete) or _titulo_declarado(titulo_da_pagina, titulo)) if do_endereco or do_mapa else None
        if not da_pagina and (TITULO_GENERICO.search(titulo or "") or do_endereco):   # 08/11: do próprio documento
            da_pagina = _titulo_do_documento(documento)
        titulo = da_pagina or CODIGO_DO_ENDERECO.sub("", titulo or "") or titulo
        org = orgao_real(m.orgao, self.cfg.motor.nome)   # C-11: o órgão nunca é o próprio motor
        if fonte.tipo == "metabusca" and not _mesmo_site(pista.link, self.cfg.fonte[0].url):
            org = None                                   # 31/12/2026: a busca aberta traz qualquer site: a Prefeitura de Senador Canedo não é o Tribunal
        return Achado(id=f"{m.id}-{chave}", motor=m.id, encontrado_em=_agora()[:10], link_divulgacao=divulgacao, link_oficial=oficial,
                      titulo=titulo[:300], publicado_em=_data_iso(pista.data),
                      dados={"uf": m.uf, "orgao": org, **{k: v for k, v in pista.extra.items() if k != "documento_texto"}, "fonte": fonte.nome,
                             "origem": pista.origem,
                             **({"prazo_a_conferir": f"{duvida.dia:%d/%m/%Y}: {duvida.frase}"} if duvida else {}),
                             **({"sem_livro": self._sem_livro()} if self._sem_livro() and not self._abre_livro(fonte, titulo) else {}),
                             **(self._extrair(documento["paginas"]) if documento and self.cfg.extracao.itens else {}),
                             **({"leis": self.cfg.legislacao.leis} if self.cfg.legislacao.leis else {}),
                             **({"resumo": pista.resumo} if pista.resumo else {}),
                             **({"canivete": canivete} if canivete else {}), "escada": escada}, documento=documento)

    def _prazo_ja_passou(self, pista: Pista, documento: dict | None) -> bool:
        """02/01/2027: a página abriu, o edital citado não, e o prazo está escrito nela, e passou: o edital não precisa ser lido. Na dúvida (fala
        em prorrogação ou reabertura, tem data futura, só diz quando a inscrição começou, ou a página saiu depois desse prazo, que então é de
        outro edital), ela espera o edital."""
        from ..leitura import normalizar
        from .periodo import ABERTO_SEM_FIM
        hoje, publicado = hoje_local(), _para_data(pista.data)
        texto = _sem_relacionadas("\n".join([pista.titulo or "", pista.resumo or "",
                                             self._texto_da_divulgacao or "\n".join((documento or {}).get("paginas") or [])]))
        datas = normalizar.datas_com_posicao(texto, publicado)
        if PODE_TER_VOLTADO.search(_sem_acento(texto)) or ABERTO_SEM_FIM.search(texto.lower()) or any(d >= hoje for _, d in datas):
            return False
        fim = prazo_vigente(texto, hoje - timedelta(days=3650), 3650, _data_iso(pista.data))       # a última data de inscrição, também a passada
        if not fim or (publicado and publicado > fim):
            return False
        if any(hoje.year <= int(a) != fim.year for a in re.findall(r"(?<!\d)20\d\d(?!\d)", f"{texto} {self._edital_fora or ''}")):
            return False                                             # a página que guarda as edições antigas e cita a deste ano
        antes = 0
        for onde, d in datas:                                        # essa data é mesmo um fim, e não o começo?
            anuncio = _sem_acento(texto[max(antes, onde - 90):onde])
            if d == fim and (DIZ_O_FIM.search(anuncio) or (antes and DO_COMECO_AO_FIM.fullmatch(anuncio))) and not DIZ_O_COMECO.search(anuncio):
                return True
            antes = onde + 6
        return False

    def _abre_livro(self, fonte: CfgFonte, titulo: str) -> bool:
        """No motor que só acompanha: a fonte que abre edital, ou, na que mistura, o título que diz que é edital."""
        return fonte.cria_livro or bool(fonte.cria_livro_se and re.search(_sem_acento(fonte.cria_livro_se), _sem_acento(titulo or ""), re.I))

    def _sem_livro(self) -> str | None:
        """R70: o motivo pelo qual o achado deste motor não vira livro; None no motor que busca."""
        m = self.cfg.motor
        nome = {"acompanha": "só acompanhamento", "vigia": "só vigilância"}.get(m.papel)
        return f"{nome}, sem criar livro: {m.papel_motivo}" if nome else None

    def _barrar(self, motivo: str) -> None:
        barradas = self.__dict__.setdefault("_barradas_na_entrada", {})
        barradas[motivo] = barradas.get(motivo, 0) + 1

    def _contar_duvida(self) -> None:
        """Uma linha só no relatório, com o total até aqui (o acionamento pode acabar no meio, pelo tempo)."""
        fica = [x for x in self.relatorio if not x.startswith("prazo a conferir: ")]
        self._duvidosas = self.__dict__.get("_duvidosas", 0) + 1 if len(fica) < len(self.relatorio) else 1
        self.relatorio = [*fica, f"prazo a conferir: {self._duvidosas} página(s) entraram com o prazo duvidoso (exige_prazo)"]

    def _lugar_de_fora(self, pista: Pista, html: str | None) -> str | None:
        """31/12/2026 (R27/R52): a cidade do interior de outro estado dita só na ficha ou no endereço da divulgação (lugar_da_pagina)."""
        lx = self._lx()
        if not lx.lugar_da_pagina or str(pista.origem or "").startswith(("alvo ", "pesquisa focada")) or (pista.extra or {}).get("uf") == "GO":
            return None
        from ...base.missao import fora_de_goias
        cabecalho = ""
        if html:
            from ..leitura.enriquecer import metadados
            try:
                metas = metadados(html, pista.link)
            except Exception:  # noqa: BLE001 — a marcação quebrada da página não derruba o achado: fica só o texto dela
                metas = []
            cabecalho = fora_de_goias.cabecalho_da_pagina(metas, _texto_simples(html))
        cidade = fora_de_goias.cidade_de_fora(cabecalho, pista.link, pista.titulo or "")
        if not cidade or self._casa(_sem_acento(f"{pista.titulo} {cabecalho} {pista.link}"), lx.lugar_poupa):
            return None
        return "prefeitura do interior de outro estado, dita na ficha ou no endereço da divulgação (lugar_da_pagina)"

    def _continuo(self, pista: Pista, documento: dict | None, divulgado: str) -> bool:
        """31/12/2026 (R70): a página diz que a inscrição é em fluxo contínuo (aceita_continuo)."""
        return self._lx().aceita_continuo and bool(_INSCRICAO_CONTINUA.search(_sem_acento("\n".join(
            [pista.titulo or "", pista.resumo or "", *((documento or {}).get("paginas") or []), divulgado])[:60000])))

    def _motivo_da_leitura(self, pista: Pista, documento: dict | None) -> str | None:
        """24/12/2026 (R70): os dois filtros pelo texto lido, antes de criar o livro. Sem texto lido, nada é barrado aqui (o livro
        segue e o Cartório confere); o alvo vigiado também não (a página dele muda, e o que vale é a mudança)."""
        lx = self._lx()
        if not documento or str(pista.origem or "").startswith(("alvo ", "pesquisa focada")):
            return None
        paginas = [str(x) for x in (documento.get("paginas") or [])]
        if not "".join(paginas).strip():
            return None
        if lx.exige_na_pagina and not self._casa(_sem_acento(" ".join([pista.titulo or "", *paginas])[:200000]), lx.exige_na_pagina):
            return "o texto lido não abre chamamento nem inscrição (exige_na_pagina)"
        if lx.barra_encerrada or self.cfg.lexico.barra_encerrada:   # vale também para a fonte reunida, com léxico próprio
            from .periodo import inscricao_vencida
            fim = inscricao_vencida("\n".join([pista.titulo or "", pista.resumo or "", *paginas]), _para_data(pista.data), hoje_local())
            if fim and not _prazo_estruturado_vigente(pista):
                return "inscrição encerrada, lida antes de criar o livro (barra_encerrada)"
        return None

    def _canivete(self, documento: dict | None, texto_do_ato: str | None, html: str | None, url: str) -> dict | None:
        """O enriquecimento do achado (o motor padrão): idioma, publicação, datas, valores, metadados e o texto principal;
        o texto principal substitui o da página no documento (sem menus e rodapés), em vez de se repetir nos dados."""
        if not self.cfg.canivete.ligado:
            return None
        from ..leitura.enriquecer import enriquecer
        texto = "\n".join(documento["paginas"]) if documento else (texto_do_ato or "")
        if not texto and not html:
            return None
        r = enriquecer(texto, html, url, self.cfg.canivete.habilidades())
        feitos = getattr(self, "_arquivados", 0)
        import os
        if (self.cfg.canivete.arquivar and os.environ.get("ELDORADO_ARQUIVAR", "sim") != "nao" and feitos < self.cfg.canivete.arquivar_por_execucao
                and any(d.get("prazo") for d in r.get("datas", []))):
            self._arquivados = feitos + 1
            try:
                from ..descoberta.arquivos_web import arquivar
                copia = arquivar(url)
                if copia:
                    r["arquivo_wayback"] = copia
            except Exception as e:  # noqa: BLE001 — arquivar é um extra: a falha fica registrada, o achado segue
                r.setdefault("falhas", []).append(f"arquivar: {type(e).__name__}")
        principal = r.pop("texto_principal", None)
        if principal and documento and documento.get("tipo") in ("html", "pagina"):
            documento["paginas"] = [principal]
            documento["alertas"] = [*documento.get("alertas", []), "texto principal (trafilatura)"]
        return r or None


def apelidos(pasta: str | Path = Path(__file__).parent / "config") -> dict[str, str]:
    """Cada nome anterior (ou motor reunido) → o motor de hoje, a partir das configurações."""
    import tomllib
    mapa: dict[str, str] = {}
    for p in Path(pasta).glob("*.toml"):
        m = tomllib.loads(p.read_text(encoding="utf-8")).get("motor", {})
        for antigo in m.get("nomes_anteriores", []):
            mapa[antigo] = m["id"]
    return mapa
