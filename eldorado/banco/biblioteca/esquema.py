"""O esquema da Biblioteca (biblioteca.db): os livros e tudo o que se sabe de cada oportunidade.

Esquema executado e testado em 22/10/2026. O banco só guarda, impõe as regras e oferece as visões; só o gravador escreve.
"""
from __future__ import annotations

from pathlib import Path

from .._sqlite import abrir as _abrir

VERSAO = 22

DDL_V2 = r"""
CREATE TABLE livro_dados (livro_id TEXT PRIMARY KEY REFERENCES livro(id),
  abrangencia TEXT CHECK (abrangencia IN ('municipal_go','estadual_go','capital_outro_estado','municipal_fora_go','estadual_outro_estado','nacional','internacional','indeterminado')),
  municipio TEXT, uf TEXT, esfera TEXT CHECK (esfera IN ('municipal','estadual','federal','privada','internacional') OR esfera IS NULL),
  inscricao_inicio TEXT, inscricao_fim TEXT, resultado_em TEXT, recurso_dias INTEGER, valor_min REAL, valor_max REAL, modalidade TEXT, area TEXT,
  situacao_prazo TEXT CHECK (situacao_prazo IN ('aberta','encerrada','sem prazo')),
  link_oficial_tipo TEXT CHECK (link_oficial_tipo IN ('fonte','republicador','ausente')),
  validacao TEXT NOT NULL CHECK (validacao IN ('aprovado','revisar','expurgado')), motivos TEXT, validado_em TEXT NOT NULL);
CREATE INDEX livro_dados_abrangencia ON livro_dados(abrangencia);
CREATE INDEX livro_dados_prazo ON livro_dados(situacao_prazo, inscricao_fim)
"""

DDL = r"""
PRAGMA foreign_keys=ON;
CREATE TABLE evento_aplicado (id TEXT PRIMARY KEY, tipo TEXT NOT NULL, aplicado_em TEXT NOT NULL);
CREATE TRIGGER evento_aplicado_imutavel BEFORE UPDATE ON evento_aplicado BEGIN SELECT RAISE(ABORT,'evento aplicado não se altera'); END;

CREATE TABLE livro (id TEXT PRIMARY KEY, missao TEXT NOT NULL, chave TEXT NOT NULL, titulo TEXT, tema TEXT,
  orgao TEXT, uf TEXT, municipio_ibge TEXT, link_divulgacao TEXT, link_oficial TEXT,
  estrela TEXT CHECK (estrela IN ('sem','bronze','prata','ouro')), selo_livro TEXT CHECK (selo_livro IN ('sem','bronze','prata','ouro')),
  informacoes_validadas INTEGER NOT NULL DEFAULT 0,
  situacao TEXT NOT NULL CHECK (situacao IN ('em trabalho','aguardando','verificacao externa','finalizado','transferido ao farol','excluido','unido')),
  justificativa_exclusao TEXT, criado_em TEXT NOT NULL, atualizado_em TEXT NOT NULL,
  UNIQUE (missao, chave), CHECK (situacao <> 'excluido' OR justificativa_exclusao IS NOT NULL));
CREATE TABLE achado (id TEXT PRIMARY KEY, motor TEXT NOT NULL, encontrado_em TEXT NOT NULL, publicado_em TEXT,
  link_divulgacao TEXT NOT NULL, link_oficial TEXT, titulo TEXT, dados TEXT NOT NULL,
  documento_id INTEGER REFERENCES documento(id), veio_de_copia_arquivada INTEGER NOT NULL DEFAULT 0, pista INTEGER NOT NULL DEFAULT 0,
  decisao TEXT CHECK (decisao IN ('pendente','aceito','barrado')) DEFAULT 'pendente', motivo TEXT, livro_id TEXT REFERENCES livro(id));
CREATE TABLE uniao (livro_que_fica TEXT REFERENCES livro(id), livro_unido TEXT REFERENCES livro(id), em TEXT NOT NULL, motivo TEXT NOT NULL,
  PRIMARY KEY (livro_que_fica, livro_unido));
CREATE TABLE passaporte (livro_id TEXT PRIMARY KEY REFERENCES livro(id),
  fase TEXT NOT NULL CHECK (fase IN ('coleta','certificacao','investigacao','verificacao externa','farol')), entrou_em TEXT NOT NULL);
CREATE TABLE passagem (id INTEGER PRIMARY KEY, livro_id TEXT NOT NULL REFERENCES livro(id), de TEXT, para TEXT NOT NULL, em TEXT NOT NULL,
  autorizado_por TEXT NOT NULL CHECK (autorizado_por = 'regencia'), motivo TEXT);
CREATE TABLE tentativa (livro_id TEXT REFERENCES livro(id), fase TEXT, ferramenta TEXT, numero INTEGER CHECK (numero BETWEEN 1 AND 3),
  em TEXT NOT NULL, resultado TEXT, proxima_em TEXT, PRIMARY KEY (livro_id, fase, ferramenta, numero));
CREATE TABLE item (missao TEXT, codigo TEXT, nome TEXT NOT NULL, como_prova TEXT, PRIMARY KEY (missao, codigo));
CREATE TABLE documento (id INTEGER PRIMARY KEY, url TEXT NOT NULL, sha256 TEXT NOT NULL UNIQUE, tipo TEXT, paginas INTEGER,
  obtido_em TEXT NOT NULL, oficial INTEGER NOT NULL DEFAULT 0, drive_id TEXT, leitor TEXT, versao_leitor TEXT);
CREATE TABLE pagina (documento_id INTEGER REFERENCES documento(id), numero INTEGER, texto_zstd BLOB NOT NULL, caracteres INTEGER NOT NULL,
  expurgado INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (documento_id, numero));
CREATE VIRTUAL TABLE busca USING fts5(texto, content='', contentless_delete=1, tokenize='unicode61 remove_diacritics 2');
CREATE TABLE busca_mapa (rowid INTEGER PRIMARY KEY, documento_id INTEGER NOT NULL, numero INTEGER NOT NULL);
CREATE TABLE certidao (id INTEGER PRIMARY KEY, livro_id TEXT NOT NULL REFERENCES livro(id), item TEXT NOT NULL, valor TEXT,
  documento_id INTEGER REFERENCES documento(id), pagina INTEGER, trecho TEXT, fase TEXT NOT NULL,
  situacao TEXT NOT NULL CHECK (situacao IN ('comprovado','dispensado','pendente','contestado')), justificativa TEXT, em TEXT NOT NULL,
  CHECK (situacao <> 'dispensado' OR justificativa IS NOT NULL));
CREATE TABLE veredito (id INTEGER PRIMARY KEY, livro_id TEXT NOT NULL REFERENCES livro(id),
  origem TEXT NOT NULL CHECK (origem IN ('titular','chrome','interceptador','regra')), decisao TEXT NOT NULL, motivo TEXT, como_encontrou TEXT, em TEXT NOT NULL);
CREATE TABLE relatorio_etapa (id INTEGER PRIMARY KEY, livro_id TEXT NOT NULL REFERENCES livro(id), fase TEXT NOT NULL,
  gerou TEXT NOT NULL, aprendeu TEXT, faltou TEXT, analise TEXT CHECK (analise IN ('interna','externa')) DEFAULT 'interna', em TEXT NOT NULL);
CREATE TABLE previsao (livro_id TEXT PRIMARY KEY REFERENCES livro(id), motores_que_encontraram TEXT, datas_encontrado TEXT,
  proxima_abertura_prevista TEXT, alerta_em TEXT, confianca REAL, calculada_em TEXT NOT NULL);
CREATE TABLE transferencia (livro_id TEXT REFERENCES livro(id), em TEXT NOT NULL, versao_formato TEXT NOT NULL, PRIMARY KEY (livro_id, em));
CREATE TABLE analise_rede (id INTEGER PRIMARY KEY, livro_id TEXT NOT NULL REFERENCES livro(id), em TEXT NOT NULL, nota REAL,
  pertinencia REAL, explicacao TEXT, modelo_versao TEXT NOT NULL);
CREATE TABLE lei (id TEXT PRIMARY KEY, esfera TEXT, numero TEXT, ementa TEXT, situacao TEXT, link_oficial TEXT, atualizada_em TEXT NOT NULL);
CREATE INDEX achado_livro ON achado(livro_id); CREATE INDEX achado_motor ON achado(motor, encontrado_em);
CREATE INDEX certidao_livro ON certidao(livro_id); CREATE INDEX passagem_livro ON passagem(livro_id, em);
CREATE INDEX livro_situacao ON livro(situacao); CREATE INDEX previsao_abertura ON previsao(proxima_abertura_prevista);
-- regras do banco: nada se apaga nem se sobrescreve
CREATE TRIGGER livro_nao_se_apaga BEFORE DELETE ON livro BEGIN SELECT RAISE(ABORT,'livro não se apaga: use a exclusão lógica'); END;
CREATE TRIGGER livro_identidade_fixa BEFORE UPDATE OF id, missao, chave, criado_em ON livro BEGIN SELECT RAISE(ABORT,'a identidade do livro não se altera'); END;
CREATE TRIGGER achado_nao_se_apaga BEFORE DELETE ON achado BEGIN SELECT RAISE(ABORT,'achado não se apaga'); END;
CREATE TRIGGER certidao_nao_se_sobrescreve BEFORE UPDATE OF valor, documento_id, pagina, trecho ON certidao BEGIN SELECT RAISE(ABORT,'prova não se sobrescreve: grave nova e conteste a anterior'); END;
CREATE TRIGGER certidao_nao_se_apaga BEFORE DELETE ON certidao BEGIN SELECT RAISE(ABORT,'prova não se apaga'); END;
CREATE TRIGGER relatorio_imutavel BEFORE UPDATE ON relatorio_etapa BEGIN SELECT RAISE(ABORT,'relatório de etapa não se altera'); END;
CREATE TRIGGER relatorio_nao_se_apaga BEFORE DELETE ON relatorio_etapa BEGIN SELECT RAISE(ABORT,'relatório de etapa não se apaga'); END;
CREATE TRIGGER passagem_imutavel BEFORE UPDATE ON passagem BEGIN SELECT RAISE(ABORT,'passagem não se altera'); END;
CREATE TRIGGER veredito_imutavel BEFORE UPDATE ON veredito BEGIN SELECT RAISE(ABORT,'veredito não se altera'); END;
CREATE TRIGGER analise_rede_imutavel BEFORE UPDATE ON analise_rede BEGIN SELECT RAISE(ABORT,'a análise da rede não se altera: grave uma nova'); END;
CREATE TRIGGER pagina_imutavel BEFORE UPDATE ON pagina BEGIN SELECT RAISE(ABORT,'o texto de uma página não se altera'); END;
-- visões que alimentam as telas (toda tela de oportunidade lê daqui)
CREATE VIEW calendario AS
  SELECT l.id, l.titulo, l.tema, l.uf, 'aberta' AS tipo, NULL AS data_prevista, l.estrela, l.selo_livro FROM livro l
   WHERE l.situacao IN ('em trabalho','aguardando','verificacao externa','finalizado')
  UNION ALL SELECT l.id, l.titulo, l.tema, l.uf, 'prevista', p.proxima_abertura_prevista, l.estrela, l.selo_livro
   FROM previsao p JOIN livro l ON l.id = p.livro_id WHERE p.proxima_abertura_prevista IS NOT NULL AND l.situacao NOT IN ('excluido', 'unido');
CREATE VIEW historia_do_livro AS
  SELECT livro_id, encontrado_em AS em, 'achado' AS tipo, motor || ': ' || COALESCE(titulo,'') AS texto FROM achado WHERE livro_id IS NOT NULL
  UNION ALL SELECT livro_id, em, 'passagem', COALESCE(de,'início') || ' → ' || para || COALESCE(' (' || motivo || ')','') FROM passagem
  UNION ALL SELECT livro_id, em, 'tentativa', fase || ' · ' || ferramenta || ' · tentativa ' || numero || ' · ' || COALESCE(resultado,'') FROM tentativa
  UNION ALL SELECT livro_id, em, 'certidão', item || ' · ' || situacao FROM certidao
  UNION ALL SELECT livro_id, em, 'relatório ' || analise, fase || ': ' || gerou FROM relatorio_etapa
  UNION ALL SELECT livro_id, em, 'veredito', origem || ': ' || decisao FROM veredito
  UNION ALL SELECT livro_id, em, 'análise da rede', 'nota ' || COALESCE(nota,'') || ' · ' || COALESCE(explicacao,'') FROM analise_rede
  UNION ALL SELECT livro_id, em, 'transferência', 'ao Farol (formato ' || versao_formato || ')' FROM transferencia;
CREATE VIEW selos AS SELECT estrela, selo_livro, COUNT(*) AS livros FROM livro WHERE situacao NOT IN ('excluido', 'unido') GROUP BY estrela, selo_livro;
CREATE VIEW achados_por_motor AS SELECT motor, COUNT(*) AS achados, SUM(decisao='aceito') AS aceitos, SUM(decisao='barrado') AS barrados, MAX(encontrado_em) AS ultimo FROM achado GROUP BY motor;
"""


DDL_V3 = r"""
CREATE TABLE expurgo_externo (id INTEGER PRIMARY KEY, em TEXT NOT NULL, por TEXT NOT NULL, motivo TEXT NOT NULL, livros INTEGER NOT NULL,
  linhas INTEGER NOT NULL, ids TEXT NOT NULL);
CREATE TRIGGER expurgo_externo_sem_alteracao BEFORE UPDATE ON expurgo_externo BEGIN SELECT RAISE(ABORT, 'o registro do expurgo não se altera'); END;
CREATE TRIGGER expurgo_externo_sem_apagar BEFORE DELETE ON expurgo_externo BEGIN SELECT RAISE(ABORT, 'o registro do expurgo não se apaga'); END
"""

DDL_V4 = r"""
CREATE TABLE livro_lei (livro_id TEXT NOT NULL REFERENCES livro(id), lei_id TEXT NOT NULL REFERENCES lei(id), papel TEXT NOT NULL,
  em TEXT NOT NULL, PRIMARY KEY (livro_id, lei_id));
CREATE INDEX livro_lei_lei ON livro_lei(lei_id)
"""

DDL_V5 = r"""
CREATE TABLE passaporte_v5 (livro_id TEXT PRIMARY KEY REFERENCES livro(id),
  fase TEXT NOT NULL CHECK (fase IN ('recepcao','certificacao','preparacao','validacao','analise externa','farol')), entrou_em TEXT NOT NULL);
INSERT INTO passaporte_v5 SELECT livro_id, CASE fase WHEN 'coleta' THEN 'recepcao' WHEN 'investigacao' THEN 'preparacao'
  WHEN 'verificacao externa' THEN 'analise externa' ELSE fase END, entrou_em FROM passaporte;
DROP TABLE passaporte;
ALTER TABLE passaporte_v5 RENAME TO passaporte
"""

DDL_V6 = r"""
CREATE TABLE passaporte_v6 (livro_id TEXT PRIMARY KEY REFERENCES livro(id),
  fase TEXT NOT NULL CHECK (fase IN ('recepcao','certificacao','preparacao','validacao','analise externa','farol','arquivo')),
  entrou_em TEXT NOT NULL);
INSERT INTO passaporte_v6 SELECT livro_id, fase, entrou_em FROM passaporte;
DROP TABLE passaporte;
ALTER TABLE passaporte_v6 RENAME TO passaporte
"""

DDL_V7 = r"""
ALTER TABLE livro_dados ADD COLUMN origem TEXT;
ALTER TABLE livro_dados ADD COLUMN origem_motivo TEXT
"""

DDL_V8 = r"""
ALTER TABLE livro_dados ADD COLUMN escada TEXT
"""

# 9: os livros e as empresas no mesmo banco (titular, 24/10/2026; o desenho do plano): as tabelas da base Especial
DDL_V9 = r"""
CREATE TABLE IF NOT EXISTS empresa (cnpj TEXT PRIMARY KEY, razao_social TEXT NOT NULL, nome_fantasia TEXT, uf TEXT, municipio_ibge TEXT, porte TEXT,
  atividade_principal TEXT, regime_tributario TEXT, site TEXT, descoberta_por TEXT CHECK (descoberta_por IN ('espiao','motor','importacao','titular')),
  descoberta_em TEXT NOT NULL, atualizada_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incentivo (id INTEGER PRIMARY KEY, cnpj TEXT NOT NULL REFERENCES empresa(cnpj),
  lei TEXT NOT NULL CHECK (lei IN ('FIA','Idoso','Esporte','Rouanet','Pronas','Pronon','Goyazes','ICMS','PAT','outra')),
  ano INTEGER, valor REAL, comprovado INTEGER NOT NULL DEFAULT 0, fonte TEXT NOT NULL, em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ranking (cnpj TEXT REFERENCES empresa(cnpj), criterio TEXT, posicao INTEGER, pontos REAL, calculado_em TEXT NOT NULL, PRIMARY KEY (cnpj, criterio, calculado_em));
CREATE TABLE IF NOT EXISTS oportunidade_empresa (id TEXT PRIMARY KEY, cnpj TEXT NOT NULL REFERENCES empresa(cnpj), titulo TEXT NOT NULL, tipo TEXT,
  link_oficial TEXT, abertura TEXT, encerramento TEXT, encontrada_por TEXT, encontrada_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vinculo_livro (cnpj TEXT REFERENCES empresa(cnpj), livro_id TEXT NOT NULL, papel TEXT, em TEXT NOT NULL, PRIMARY KEY (cnpj, livro_id, papel));
CREATE TABLE IF NOT EXISTS aprofundamento (id INTEGER PRIMARY KEY, cnpj TEXT NOT NULL REFERENCES empresa(cnpj), piloto TEXT NOT NULL DEFAULT 'interceptador',
  o_que TEXT NOT NULL, achou TEXT, fonte TEXT, em TEXT NOT NULL);
CREATE TRIGGER empresa_nao_se_apaga BEFORE DELETE ON empresa BEGIN SELECT RAISE(ABORT,'empresa não se apaga'); END;
CREATE TRIGGER incentivo_nao_se_sobrescreve BEFORE UPDATE OF valor, ano, lei ON incentivo BEGIN SELECT RAISE(ABORT,'incentivo não se sobrescreve'); END;
CREATE VIEW empresas_com_oportunidade_aberta AS
  SELECT e.cnpj, e.razao_social, o.titulo, o.encerramento FROM empresa e JOIN oportunidade_empresa o ON o.cnpj = e.cnpj WHERE o.encerramento IS NULL OR o.encerramento >= date('now');
"""

# 10: a situação "unido" (titular, 24/10/2026: oportunidades idênticas em vários livros são reunidas num só; o livro
# unido não se apaga, só deixa de ser oportunidade, e aponta para o que fica pela tabela uniao) -- reconstrucao
DDL_V10 = r"""
-- reconstrucao
DROP TRIGGER IF EXISTS livro_nao_se_apaga;
DROP TRIGGER IF EXISTS livro_identidade_fixa;
CREATE TABLE livro_v10 (id TEXT PRIMARY KEY, missao TEXT NOT NULL, chave TEXT NOT NULL, titulo TEXT, tema TEXT,
  orgao TEXT, uf TEXT, municipio_ibge TEXT, link_divulgacao TEXT, link_oficial TEXT,
  estrela TEXT CHECK (estrela IN ('sem','bronze','prata','ouro')), selo_livro TEXT CHECK (selo_livro IN ('sem','bronze','prata','ouro')),
  informacoes_validadas INTEGER NOT NULL DEFAULT 0,
  situacao TEXT NOT NULL CHECK (situacao IN ('em trabalho','aguardando','verificacao externa','finalizado','transferido ao farol','excluido','unido')),
  justificativa_exclusao TEXT, criado_em TEXT NOT NULL, atualizado_em TEXT NOT NULL,
  UNIQUE (missao, chave), CHECK (situacao <> 'excluido' OR justificativa_exclusao IS NOT NULL));
INSERT INTO livro_v10 (id, missao, chave, titulo, tema, orgao, uf, municipio_ibge, link_divulgacao, link_oficial, estrela, selo_livro, informacoes_validadas, situacao, justificativa_exclusao, criado_em, atualizado_em) SELECT id, missao, chave, titulo, tema, orgao, uf, municipio_ibge, link_divulgacao, link_oficial, estrela, selo_livro, informacoes_validadas, situacao, justificativa_exclusao, criado_em, atualizado_em FROM livro;
DROP TABLE livro;
ALTER TABLE livro_v10 RENAME TO livro;
CREATE INDEX livro_situacao ON livro(situacao);
CREATE TRIGGER livro_nao_se_apaga BEFORE DELETE ON livro BEGIN SELECT RAISE(ABORT,'livro não se apaga: use a exclusão lógica'); END;
CREATE TRIGGER livro_identidade_fixa BEFORE UPDATE OF id, missao, chave, criado_em ON livro BEGIN SELECT RAISE(ABORT,'a identidade do livro não se altera'); END
"""

# 11: o código de cada oportunidade (titular, 25/10/2026): NÍVEL · ÁREA · PRAZO · SITE (o índice da identidade)
DDL_V11 = r"""
ALTER TABLE livro_dados ADD COLUMN codigo TEXT;
CREATE INDEX IF NOT EXISTS livro_dados_codigo ON livro_dados(codigo)
"""

# 12: a ficha completa de cada empresa (titular, 25/10/2026: as 22.174 empresas do Eldorado0, com o cadastro, o potencial,
# o Salic e os programas validados, unificadas às da Biblioteca)
DDL_V12 = r"""
ALTER TABLE empresa ADD COLUMN ficha TEXT
"""
# 13: a base de cada livro (titular, 25/10/2026): a classe, o que buscar, as tentativas do Interceptador e a última
DDL_V13 = r"""
ALTER TABLE livro_dados ADD COLUMN base_classe TEXT;
ALTER TABLE livro_dados ADD COLUMN base_buscar TEXT;
ALTER TABLE livro_dados ADD COLUMN base_tentativas INTEGER NOT NULL DEFAULT 0;
ALTER TABLE livro_dados ADD COLUMN base_ultima TEXT
"""

# 14 (R35, titular, 30/10/2026): o achado que NÃO virou livro pode sair da Biblioteca (o registro do descarte fica no
# Cérebro: achado_descartado); o achado ligado a um livro continua protegido
DDL_V14 = r"""
DROP TRIGGER IF EXISTS achado_nao_se_apaga;
CREATE TRIGGER achado_nao_se_apaga BEFORE DELETE ON achado WHEN OLD.livro_id IS NOT NULL BEGIN SELECT RAISE(ABORT,'achado de livro não se apaga'); END
"""

# 15 (titular, 16/11/2026): o livro de ouro — o código novo (ABRANGÊNCIA-OBJETO-AÇÃO-NNNN), a subclassificação interna (o
# número e o ano do edital, que distinguem editais de mesmo nome) e a classificação completa (o objeto, a ação, o parecer, o
# «validar da próxima vez»), validados no edital pelo Claude no Chrome
DDL_V15 = r"""
ALTER TABLE livro_dados ADD COLUMN codigo_ouro TEXT;
ALTER TABLE livro_dados ADD COLUMN edital_numero TEXT;
ALTER TABLE livro_dados ADD COLUMN edital_ano INTEGER;
ALTER TABLE livro_dados ADD COLUMN catalogo_ouro TEXT;
CREATE INDEX IF NOT EXISTS livro_dados_codigo_ouro ON livro_dados(codigo_ouro)
"""

# 16 (titular, 17/11/2026 — R60): o tipo do livro — «mecanismo» (programa regulado por lei: sem edital, a informação vem da
# lei, vigência contínua) ou «edital»
DDL_V16 = r"""
ALTER TABLE livro_dados ADD COLUMN tipo_livro TEXT
"""

# 17 (titular, 18/11/2026): o perfil da empresa financiadora — a pesquisa no Claude no Chrome (825 empresas, 3 grupos): ESG,
# instituto, programas, leis confirmadas, projetos em Goiás, canal para apresentar projeto, melhor caminho e mês, parecer
DDL_V17 = r"""
CREATE TABLE IF NOT EXISTS empresa_perfil (cnpj TEXT PRIMARY KEY REFERENCES empresa(cnpj), situacao_cadastral TEXT, site_oficial TEXT, grupo_economico TEXT, unidades_em_goias TEXT, atua_em_goiania TEXT, pagina_esg TEXT, instituto_ou_fundacao TEXT, politica_investimento_social TEXT, programas_proprios TEXT, o_que_financiam TEXT, quem_pode_participar TEXT, valor_por_projeto TEXT, recorrencia_mes_abertura TEXT, datas_edicoes_anteriores TEXT, situacao_hoje TEXT, leis_confirmadas TEXT, anos_destinou TEXT, valor_destinado_por_ano TEXT, projetos_em_goias TEXT, como_escolhe_projetos TEXT, mes_decide_destinacao TEXT, patrocinio_direto TEXT, doacao_de_bens TEXT, relatorio_sustentabilidade TEXT, valor_investimento_social TEXT, temas_e_publico TEXT, territorios_prioritarios TEXT, canal_para_projeto TEXT, area_responsavel TEXT, obrigacoes_que_geram_recurso TEXT, risco_ou_cuidado TEXT, atuacao_goias TEXT, melhor_caminho_de_entrada TEXT, melhor_mes_para_procurar TEXT, parecer_resumido TEXT, buscas_sem_atuacao TEXT,
  fontes TEXT, buscas TEXT, nao_encontrados TEXT, pesquisa TEXT, pesquisado_em TEXT NOT NULL)
"""

# 18 (titular, 18/11/2026 — R61; implantado em 25/11/2026, C-08 de 23/11): o cadastro das financiadoras — o tipo
# (Empresa, Fundação ou Fundo), o estado da SEDE separado da atuação DECLARADA por projeto (a base do filtro por estado e do
# mapa), a lista «a identificar» (o registro sem CNPJ não entra com «nome:…») e a saída das pessoas físicas (o identificador
# interno «E0:», sem CNPJ) por EXCLUSÃO LÓGICA (titular, 25/11/2026): a linha fica no banco (R35: as empresas ficam) e sai
# de todas as telas, do ranking, do Espião e dos vínculos
DDL_V18 = r"""
ALTER TABLE empresa ADD COLUMN tipo TEXT CHECK (tipo IS NULL OR tipo IN ('Empresa', 'Fundação', 'Fundo'));
ALTER TABLE empresa ADD COLUMN excluida_em TEXT;
ALTER TABLE empresa ADD COLUMN motivo_exclusao TEXT;
ALTER TABLE empresa_perfil ADD COLUMN sede_uf TEXT;
ALTER TABLE empresa_perfil ADD COLUMN atuacao_declarada TEXT;
CREATE TABLE IF NOT EXISTS empresa_a_identificar (nome TEXT PRIMARY KEY, cnpjs TEXT, pesquisa TEXT, motivo TEXT, dados TEXT, em TEXT NOT NULL)
"""

# 19 (titular, 24/12/2026 — R69): o índice de localização do livro, PRAZO · LOCAL · OBJETO · VALOR (localizador.py)
DDL_V19 = r"""
ALTER TABLE livro_dados ADD COLUMN indice TEXT;
CREATE INDEX IF NOT EXISTS livro_dados_indice ON livro_dados(indice)
"""

# 20 (24/12/2026): o que a Biblioteca guarda de um livro se acha pelo livro. Estas quatro tabelas não tinham índice: a história de
# cada um dos 3.898 livros vivos lia as 351 mil linhas dos relatórios inteiras (157 s dos 206 s de cada geração do site)
DDL_V20 = r"""
CREATE INDEX IF NOT EXISTS relatorio_livro ON relatorio_etapa(livro_id);
CREATE INDEX IF NOT EXISTS veredito_livro ON veredito(livro_id);
CREATE INDEX IF NOT EXISTS analise_rede_livro ON analise_rede(livro_id);
CREATE INDEX IF NOT EXISTS vinculo_livro_livro ON vinculo_livro(livro_id)
"""

# 21 (31/12/2026, o teste de carga): antes de descartar um documento, o sistema confere se alguma certidão ou achado o usa, e o banco confere
# de novo ao apagar. Sem índice, cada documento lia as 104 mil certidões inteiras (com os 27 estados simulados, 187 ms; com ele, 0,02 ms)
DDL_V21 = r"""
CREATE INDEX IF NOT EXISTS certidao_documento ON certidao(documento_id);
CREATE INDEX IF NOT EXISTS achado_documento ON achado(documento_id);
CREATE INDEX IF NOT EXISTS uniao_unido ON uniao(livro_unido)
"""

# 22 (31/12/2026, o teste de carga): «qual foi o veredito deste livro?» lia os 15 mil vereditos inteiros, livro a livro, em cinco etapas da passagem:
# a conta crescia com o quadrado do acervo. Só pelo livro (sem a data): dentro dele, a ordem das linhas continua a mesma de antes.
# As passagens de fase só crescem (227 mil), e três perguntas sobre elas (a edição que abriu, a volta do Claude, a ida ao Farol) liam todas, umas 30
# vezes por passagem. Os índices parciais guardam só as linhas da pergunta, e o SQLite só os usa com a condição escrita igual (`para = 'recepcao'`)
DDL_V22 = r"""
CREATE INDEX IF NOT EXISTS veredito_livro ON veredito(livro_id);
CREATE INDEX IF NOT EXISTS passagem_recepcao ON passagem(livro_id, em, motivo) WHERE para = 'recepcao';
CREATE INDEX IF NOT EXISTS passagem_do_chrome ON passagem(livro_id, em) WHERE de = 'analise externa';
CREATE INDEX IF NOT EXISTS passagem_farol ON passagem(livro_id, em) WHERE para = 'farol';
CREATE INDEX IF NOT EXISTS passagem_da_titular ON passagem(em) WHERE motivo LIKE 'pela titular%'
"""

MIGRACOES = {2: DDL_V2, 3: DDL_V3, 4: DDL_V4, 5: DDL_V5, 6: DDL_V6, 7: DDL_V7, 8: DDL_V8, 9: DDL_V9, 10: DDL_V10, 11: DDL_V11, 12: DDL_V12, 13: DDL_V13, 14: DDL_V14, 15: DDL_V15, 16: DDL_V16, 17: DDL_V17, 18: DDL_V18, 19: DDL_V19, 20: DDL_V20, 21: DDL_V21, 22: DDL_V22}   # 2: a decupagem (livro_dados); 3: o registro do expurgo; 4: a legislação (livro_lei);
# 5: as 5 fases do Cartório no passaporte (titular, 22/10/2026); 6: o arquivo (o livro aguardando nova oportunidade);
# 7: a origem decidida por livro (confirmado, candidato, ausente) e o motivo (titular, 23/10/2026);
# 9: as empresas (a antiga base Especial) dentro da Biblioteca;
# 8: a escada no livro (o motor e o degrau de acesso que obtiveram a oportunidade; titular, 24/10/2026)


def abrir(caminho: str | Path):
    return _abrir(caminho, DDL + ";\n" + DDL_V2 + ";\n" + DDL_V3 + ";\n" + DDL_V4 + ";\n" + DDL_V5 + ";\n" + DDL_V6 + ";\n" + DDL_V7 + ";\n" + DDL_V8 + ";\n" + DDL_V9 + ";\n" + DDL_V11 + ";\n" + DDL_V12 + ";\n" + DDL_V13 + ";\n" + DDL_V14 + ";\n" + DDL_V15 + ";\n" + DDL_V16 + ";\n" + DDL_V17 + ";\n" + DDL_V18 + ";\n" + DDL_V19 + ";\n" + DDL_V20 + ";\n" + DDL_V21 + ";\n" + DDL_V22, VERSAO, MIGRACOES)
