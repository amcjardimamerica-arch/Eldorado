# Mapa do sistema Eldorado

Gerado pelo comando `eldorado inventario` a partir do código, da passagem e da configuração. É o catálogo da medição e a base do monitoramento em tempo real.

## Situação dos arquivos

| Situação | Arquivos |
|---|---|
| em funcionamento | 266 |
| pacote | 24 |
| desligado (ninguém o usa nem o aciona) | 5 |
| o teste da ponte da HostGator, sob demanda (o ciclo testa a ponte no início) | 1 |
| desligado por desenho | 1 |
| estudo concluído (02/11/2026): os parâmetros da rede (taxa, L2, limiar por pergunta); só sob demanda | 1 |
| estudo concluído (R144, 01/01/2027): a trilha do topo do Início recortada do desenho original; só sob demanda | 1 |


## 01 Operação: o que acorda, implanta e confere o sistema

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 1 | `.github/workflows/implantar.yml` | name: Implantar (parar, implantar e religar) A regra R09 da titular (25/10/2026, a segunda forma): nunca o mei | em funcionamento | passagem |  | 2 |
| 2 | `config/arquivos.json` | O catálogo dos arquivos do sistema (o inventário). | em funcionamento |  | inventario, mapa_arquivos, medicao, comandos | 2 |
| 3 | `config/eldorado.toml` | Configuração do Eldorado. Validada na carga: chave desconhecida ou valor fora do limite impede a passagem. | em funcionamento |  | comandos, config | 4 |
| 4 | `eldorado/__init__.py` |  | pacote |  |  | 306 |
| 5 | `eldorado/base/__init__.py` |  | pacote |  |  | 238 |
| 6 | `eldorado/base/nucleo/comandos.py` | Os comandos da plataforma: os mesmos no GitHub, no computador da titular e (depois) no painel. | em funcionamento | consolidar, copia_livros, drive, manutencao, memoria, analise_externa, releitura, fila, governador, inventario, pilotos, pilotos_permanentes, regencia, relatorio_turno, retencao, pilotos, solucao, agenda, definicao, executor, fila, nos, config, correcoes, eventos, gravador, ia, portao_regras, dados, vivo, api, escada, leve, navegador, ponte_br, cobertura_municipios, fabrica, motor, otimizacao | .github/workflows/eldorado.yml (eldorado permanente) | 12 |
| 7 | `scripts/gerar_ponte.py` | 14/11/2026 (R56, S6): gera a lista DOMINIOS do ponte/ponte.php a partir de config/ponte_dominios.txt (os sites | em funcionamento |  | qualidade | 1 |
| 8 | `scripts/gravar.sh` | !/usr/bin/env bash Grava o trabalho no repositório: os eventos sempre (texto, pequeno); o banco uma vez por di | em funcionamento |  | eldorado | 19 |
| 9 | `scripts/gravar_pasta.sh` | !/usr/bin/env bash Grava só as pastas pedidas, sem trazer o resto do repositório (24/12/2026, R78). O repositó | em funcionamento |  | entidades-recursos, farol-leis, farol-numeros, farol-planos, farol-preparo | 1 |
| 10 | `scripts/guarda_bancos.py` | 23/11/2026 (C-01): a guarda dos bancos entre uma execução e a seguinte (o cache do GitHub Actions). | em funcionamento |  | eldorado, painel | 1 |
| 11 | `scripts/instalar_bibliotecas.py` | As bibliotecas do plano, em camadas independentes (scripts/instalar.sh): o núcleo é obrigatório; cada grupo do | em funcionamento |  | qualidade, instalar | 1 |
| 12 | `.github/workflows/painel.yml` | O painel (titular, 23/10/2026): a imagem atual do sistema. A página é a do Eldorado0 (o HTML, os scripts e as  | em funcionamento | comandos, guarda_bancos, passagem |  | 7 |
| 13 | `.github/workflows/qualidade.yml` | Qualidade: a cada gravação, instala as dependências fixadas, roda o verificador e a bateria inteira. Uma vez p | em funcionamento | comandos, gerar_ponte, instalar_bibliotecas |  | 3 |
| 14 | `scripts/instalar.sh` | !/usr/bin/env bash A instalação completa do Eldorado (plano C: as ferramentas adotadas), usada por todos os fl | em funcionamento | settings, instalar_bibliotecas | eldorado, experimentar-motor | 0 |
| 15 | `.github/workflows/eldorado.yml` | O Eldorado em FUNCIONAMENTO PERMANENTE (titular, 22/10/2026): sem horário fixo, sem trabalho e descanso. Cada  | em funcionamento | ia_local, comandos, gravar, guarda_bancos, instalar, passagem |  | 13 |

## 02 Núcleo: contratos, eventos e gravação

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 16 | `eldorado/base/nucleo/__init__.py` |  | pacote |  |  | 102 |
| 17 | `eldorado/base/nucleo/config.py` | A configuração da plataforma, validada na carga. | em funcionamento |  | comandos | 1 |
| 18 | `eldorado/base/nucleo/contratos.py` | Os contratos do Eldorado. | em funcionamento |  | cartorio, edicao, indice, resgate, pertinencia, regencia, oportunidades, eventos, gravador, registro, motor, espiao, int | 31 |
| 19 | `eldorado/base/nucleo/correcoes.py` | N-02 (manutenção de 25/11/2026; titular autorizou a regravação única em 25/11/2026): a certidão apontava para  | em funcionamento |  | auditoria, cartorio, identidade, solucao, alarmes, comandos, gravador | 3 |
| 20 | `eldorado/base/nucleo/seguranca.py` | A segurança dos textos lidos: os padrões de injeção de instruções (prompt injection). | em funcionamento |  | motor, leitores | 1 |
| 21 | `eldorado/base/nucleo/alarmes.py` | Nenhum erro é engolido: todo erro vira um evento de alarme, e o erro continua subindo. | em funcionamento | correcoes, eventos | regencia, regras, revisao_alarmes, organizar, executor, portao_regras | 2 |
| 22 | `eldorado/base/nucleo/contrato_eventos.py` | O CONTRATO DOS EVENTOS (07/11/2026) — o evento que o banco recusaria é barrado ONDE NASCE, não no gravador. | em funcionamento | esquema, esquema, eventos | eventos | 1 |
| 23 | `eldorado/base/nucleo/eventos.py` | Os eventos: a única forma de escrita do Eldorado. | em funcionamento | contrato_eventos, contratos | licoes_motor, memoria, analise_externa, auditoria, cartorio, certificacao, indice, leitura_efemera, passaporte, resgate, | 77 |
| 24 | `eldorado/base/nucleo/gravador.py` | O gravador único: o único que escreve nos bancos. | em funcionamento | _sqlite, contratos, correcoes, eventos | nos, comandos, estado | 11 |
| 25 | `eldorado/base/nucleo/portao_regras.py` | O portão das regras da titular: confere todas as travas do registro (config/regras_titular.json) antes de o ci | em funcionamento | alarmes, eventos | comandos | 3 |
| 26 | `eldorado/base/nucleo/recibo.py` | A medição de uma chamada: tempo, processador e memória de pico, e se deu certo. | em funcionamento | eventos | regencia, executor | 0 |
| 27 | `eldorado/base/nucleo/registro.py` | O registro dos módulos ligados: confere o contrato antes de aceitar, e arquiva em vez de apagar. | em funcionamento | contratos, eventos | cartorio, encaminhamento, pertinencia, regencia, cartorio | 9 |

## 03 Bancos

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 28 | `eldorado/banco/__init__.py` |  | pacote |  |  | 18 |
| 29 | `eldorado/banco/_sqlite.py` | Abertura padronizada dos bancos SQLite: configurações medidas, criação do esquema, versão e integridade. | em funcionamento |  | esquema, esquema, gravador | 1 |
| 30 | `eldorado/banco/biblioteca/__init__.py` |  | pacote |  |  | 12 |
| 31 | `eldorado/banco/cerebro_db/__init__.py` |  | pacote |  |  | 8 |
| 32 | `eldorado/banco/copia_livros.py` | A cópia de segurança dos livros (titular, 29/10/2026): a cada 3 dias, e SÓ dos livros que mudaram desde a cópi | em funcionamento |  | comandos | 1 |
| 33 | `eldorado/banco/drive.py` | A cópia dos bancos e dos eventos no Drive (plano C: a API do Google; o rclone de alternativa). | em funcionamento |  | comandos | 1 |
| 34 | `eldorado/banco/manutencao.py` | A manutenção dos bancos e a busca por texto (plano C: sqlite-utils). | em funcionamento |  | comandos | 2 |
| 35 | `eldorado/base/especial/__init__.py` |  | pacote |  |  | 8 |
| 36 | `eldorado/base/especial/ativas.py` | R61 (titular, 18/11 e 25/11/2026): a pessoa física sai do cadastro de empresas por EXCLUSÃO LÓGICA — a linha f | em funcionamento |  | vinculo_empresa, pilotos, pesquisa_empresas, dados, legado, ranking, interceptador | 4 |
| 37 | `eldorado/base/especial/registro.py` | O registro das empresas e dos incentivos (na Biblioteca: os livros e as empresas no mesmo banco, titular 24/10 | em funcionamento | eventos | regencia | 1 |
| 38 | `eldorado/banco/biblioteca/esquema.py` | O esquema da Biblioteca (biblioteca.db): os livros e tudo o que se sabe de cada oportunidade. | em funcionamento | _sqlite | consolidar, nos, contrato_eventos | 12 |
| 39 | `eldorado/banco/cerebro_db/esquema.py` | O esquema do banco do Cérebro (cerebro.db): a operação e o aprendizado do sistema, sem nenhuma oportunidade. | em funcionamento | _sqlite | nos, contrato_eventos, estado, espiao | 8 |
| 40 | `eldorado/base/especial/pesquisa_empresas.py` | 18/11/2026 (titular): a pesquisa das empresas financiadoras pelo Claude no Chrome (825 empresas em 3 grupos) e | em funcionamento | vinculo_empresa, ativas | analise_externa | 4 |
| 41 | `eldorado/banco/consolidar.py` | A consolidação dos bancos (titular, 24/10/2026): só o Cérebro tem um banco paralelo, o de aprendizado; os livr | em funcionamento | esquema, estado, espiao | comandos | 1 |

## 04 Execução: workflow, executor e fila (a engenharia do n8n)

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 42 | `eldorado/base/fluxo/__init__.py` |  | pacote |  |  | 25 |
| 43 | `eldorado/base/fluxo/agenda.py` | A agenda: quais módulos estão devidos agora. | em funcionamento |  | regencia, comandos | 5 |
| 44 | `eldorado/base/fluxo/definicao.py` | A definição de um workflow (conceito do n8n, reescrito do zero para o Eldorado). | em funcionamento |  | executor, fila, comandos | 10 |
| 45 | `eldorado/base/fluxo/nos.py` | Os nós próprios da plataforma, usados nos workflows de operação (manutenção, aplicação de eventos). | em funcionamento | esquema, esquema, governador, eventos, gravador | passagem, nó 16 «aplicar_rede»; passagem, nó 18 «aplicar_validacao»; passagem, nó 28 «maquina»; passagem, nó 40 «aplicar | 14 |
| 46 | `workflows/passagem.toml` | A passagem: planejar, acionar, decidir, aplicar, certificar no Cartório, aprender, conferir a completude e med | em funcionamento | previsao, avaliar, curador, memoria, analise_externa, auditoria, cartorio, identidade, manutencao_expurgo, releitura, aprendizado, completude | ciente, eldorado, entidades-recursos, estudo-interceptador-esg, estudo-radar-esg, implantar, painel, sombra-interceptado | 10 |
| 47 | `eldorado/base/fluxo/executor.py` | O executor durável dos workflows. | em funcionamento | definicao, alarmes, eventos, recibo | fila, comandos | 7 |
| 48 | `eldorado/base/fluxo/fila.py` | A fila de tarefas (Huey sobre SQLite): executa workflows, sob o governador e a pausa do sistema. | em funcionamento | governador, definicao, executor | comandos | 1 |

## 05 Comandante: percebe, decide, organiza as filas, comanda os pilotos, parametriza e apresenta

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 49 | `config/agenda.toml` | O PONTO DE PARTIDA do aprendizado (titular, 22/10/2026: o Eldorado não tem horário fixo). Quem decide é o Cére | em funcionamento |  | regencia, comandos, dados | 4 |
| 50 | `config/cargos.toml` | Os cargos da IA (titular, 25/10/2026): uma única Qwen3-8B para o Comandante e os dois pilotos, cada um na SUA  | em funcionamento |  | ia | 2 |
| 51 | `config/ia_local.toml` | A IA local dos pilotos (do Eldorado0, titular, 26/09/2026): um único modelo no sistema, o Qwen3-8B, servido pe | em funcionamento |  | eldorado, farol-planos, leitura-dupla | 1 |
| 52 | `config/modulos.toml` | Os módulos ligados. Cada motor é um arquivo de configuração do motor genérico (eldorado/motores/canal/config/) | em funcionamento | registro, alego-pl, bussola-social, camara-goiania-pl, congresso-nacional, do-goiania, do-goias, dou, editais-do-brasil, empresas-editais-incentivados, estaduais-go-gov, fundacoes-nacionais | encaminhamento, inventario, mapa_arquivos, pilotos_permanentes, regencia, dados, sala | 6 |
| 53 | `eldorado/base/cerebro/__init__.py` |  | pacote |  |  | 74 |
| 54 | `eldorado/base/cerebro/decisao.py` | A decisão do Cérebro: a cada batimento, quais motores acionar, conforme a necessidade (titular, 22/10/2026). | em funcionamento |  | fila, regencia | 1 |
| 55 | `eldorado/base/cerebro/governador.py` | O governador de carga: mantém a máquina abaixo do limite (85%). | em funcionamento | eventos | pilotos_permanentes, regencia, pilotos, fila, nos, comandos | 14 |
| 56 | `eldorado/base/cerebro/livros_motores.py` | Os motores de cada livro e as pesquisas já feitas (comum ao encaminhamento e à vigilância dos sites originais; | em funcionamento | edicao, pontuacao_motores | encaminhamento, originais | 1 |
| 57 | `eldorado/base/cerebro/pilotos.py` | O Cérebro dos pilotos (titular, 22/10/2026): mede a recorrência de cada piloto e manda nova missão sempre que | em funcionamento | identidade, ativas, escada, fonte_oficial, metabusca, leitores, espiao | encaminhamento, pilotos_permanentes, comandos | 6 |
| 58 | `eldorado/base/comandante/__init__.py` | O Comandante (titular, 25/10/2026): o responsável por executar e coordenar todo o sistema — perceber o estado, | pacote |  |  | 40 |
| 59 | `eldorado/base/comandante/destino.py` | K1 (R57, titular, 14/11/2026): a recompensa pelo DESTINO FINAL do livro — o Comandante é medido pelo que o liv | em funcionamento |  | avaliar, ciclo_pilotos, descartes, politica | 2 |
| 60 | `eldorado/base/comandante/finalidade.py` | K2 (R57, titular, 14/11/2026): a finalidade em cada decisão do Comandante — toda decisão leva a FINALIDADE (de | em funcionamento |  | decidir, escolher | 1 |
| 61 | `eldorado/base/comandante/organizar.py` | O Comandante organiza os livros do Cartório (a etapa C6; titular, 25/10/2026: "não existem 5 mil livros e nem  | em funcionamento | auditoria, identidade, localizador, itens, alarmes | passagem, nó 31 «organizar_livros» | 6 |
| 62 | `eldorado/base/comandante/parametros.py` | Os parâmetros do Comandante (as etapas C7 e C9; titular, 25/10/2026). Cada parâmetro de cada etapa vive no Arq | em funcionamento |  | passagem, nó 37 «conferir» | 2 |
| 63 | `eldorado/base/comandante/solucao.py` | A SOLUÇÃO DE CADA LIVRO DA FILA (titular, 20/12/2026 — R65). | em funcionamento | auditoria, edicao, origem, passaporte, itens, correcoes, eventos, interceptador | cartorio, comandos | 5 |
| 64 | `eldorado/base/nucleo/ia.py` | O serviço único de IA dos pilotos (do Eldorado0, titular, 26/09 e 02/10/2026). | em funcionamento | memoria, auditoria, itens, otimizacao | encaminhamento, pilotos_permanentes, apresentar, comandos, interceptador, otimizacao | 14 |
| 65 | `eldorado/base/cerebro/originais.py` | A rede neural vigia os sites ORIGINAIS dos livros (titular, 23/10/2026): com o histórico do livro, ele tem um  | em funcionamento | livros_motores | encaminhamento | 4 |
| 66 | `eldorado/base/cerebro/regencia.py` | A Regência: planeja a passagem, aciona os motores e autoriza cada passagem de livro. | em funcionamento | decisao, governador, rede, registro, agenda, alarmes, contratos, eventos, recibo, registro, sala, escada, motor | passagem, nó 4 «planejar»; passagem, nó 5 «acionar» | 21 |
| 67 | `eldorado/base/comandante/apresentar.py` | O Comandante apresenta à titular (a etapa C10; a fase 6 do desenho, titular, 25/10/2026): o que foi encontrado | em funcionamento | analise_externa, regua, ia | passagem, nó 39 «apresentar» | 8 |
| 68 | `eldorado/base/comandante/biblioteca.py` | O Comandante atualiza a Biblioteca e valida as oportunidades antigas (titular, 25/10/2026). | em funcionamento | auditoria, identidade, passaporte, prazo_da_fonte, resgate, organizar, eventos, fonte_oficial | passagem, nó 32 «atualizar_biblioteca» | 8 |
| 69 | `eldorado/base/comandante/cartorio.py` | O COMANDANTE DO CARTÓRIO (titular, 02/11/2026 — R37 e R38). | em funcionamento | cartorio, solucao, itens, registro, interceptador | passagem, nó 20 «comandante_cartorio» | 4 |
| 70 | `eldorado/base/comandante/descartes.py` | K3 (R57, titular, 14/11/2026): o motivo do descarte volta para o Comandante — cada descarte é classificado nas | em funcionamento | destino | aprendizado, espiao | 1 |
| 71 | `eldorado/base/comandante/escolher.py` | O nó de agente do Comandante (a fase 3 do desenho; a engenharia do n8n, titular, 25/10/2026): no início de cad | em funcionamento | finalidade, parametros | passagem, nó 33 «comandante_escolher» | 3 |
| 72 | `eldorado/base/comandante/politica.py` | A política de decisão do Comandante: o Vowpal Wabbit (o bandido contextual SquareCB), eleito no estudo (92% a  | em funcionamento | destino | ciclo_pilotos, decidir, pilotos | 2 |
| 73 | `eldorado/base/cerebro/fila.py` | A fila do sistema (titular, 22/10/2026): o Eldorado funciona de forma permanente, sem horário de trabalho e de | em funcionamento | decisao, regencia | encaminhamento, comandos | 0 |
| 74 | `eldorado/base/comandante/decidir.py` | O Comandante decide (a etapa C2), em PARALELO com a ordem fixa (a fase 2 do desenho): ordena todos os motores  | em funcionamento | finalidade, politica | passagem, nó 34 «comandante_decidir» | 1 |
| 75 | `eldorado/base/comandante/pilotos.py` | O Comandante comanda os pilotos (a etapa C5; a fase 4 do desenho, titular, 25/10/2026). Cada missão do Espião  | em funcionamento | ciclo_pilotos, governador, decidir, parametros, politica, metabusca | pilotos_permanentes, comandos | 8 |
| 76 | `eldorado/base/cerebro/encaminhamento.py` | A rede neural na fase 3 do Cartório (titular, 22/10/2026): quem age é a rede, não o Cartório. | em funcionamento | leis, passaporte, ciclo_pilotos, fila, livros_motores, originais, pilotos, pilotos_permanentes, rede, regencia, eventos, ia, registro, completa, metabusca, enriquecer, interceptador | passagem, nó 12 «encaminhar»; passagem, nó 13 «espiao»; passagem, nó 14 «originais» | 13 |
| 77 | `eldorado/base/cerebro/pilotos_permanentes.py` | Os pilotos de forma permanente (titular, 25/10/2026: "execute eles de forma permanente, da forma que foram des | em funcionamento | encaminhamento, governador, pilotos, rede, biblioteca, parametros, pilotos, eventos, ia, metabusca, interceptador | encaminhamento, comandos, interceptador | 11 |

## 06 Coleta: os motores, o canivete suíço e a ponte BR

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 78 | `.github/workflows/experimentar-motor.yml` | Experimentar motor (orientação de criação, passo 8): roda o motor inteiro no GitHub, com a internet de verdade | em funcionamento | comandos, instalar |  | 0 |
| 79 | `config/motores_previstos.json` | O estudo da titular: os 47 motores, os alvos e o aprendizado do Eldorado0. | em funcionamento |  | inventario, mapa_arquivos, dados, fabrica | 6 |
| 80 | `config/ponte_dominios.txt` | Os domínios lidos pela ponte da HostGator (o IP brasileiro): a mesma lista que o ponte.php aceita (do Eldorado | em funcionamento |  | ponte_br | 2 |
| 81 | `config/searxng/settings.yml` | O SearXNG do próprio fluxo (plano C: a metabusca própria, sem custo): só local, sem limitador, com a saída em  | em funcionamento |  | mapa_arquivos, instalar | 0 |
| 82 | `eldorado/base/motor_modelo/__init__.py` |  | pacote |  |  | 0 |
| 83 | `eldorado/motores/__init__.py` |  | pacote |  |  | 117 |
| 84 | `eldorado/motores/acesso/__init__.py` |  | pacote |  |  | 31 |
| 85 | `eldorado/motores/canal/__init__.py` |  | pacote |  |  | 52 |
| 86 | `eldorado/motores/canal/estado.py` | O aprendizado de cada motor, entregue ao Cérebro (titular, 24/10/2026): NENHUM motor tem banco de dados. O mot | em funcionamento | esquema, eventos, gravador | consolidar, dados, motor | 7 |
| 87 | `eldorado/motores/descoberta/__init__.py` |  | pacote |  |  | 44 |
| 88 | `eldorado/motores/descoberta/municipios.py` | Os 246 municípios goianos: o nome de cada um no texto, no endereço e na busca aberta por grupo de cidades (02/ | em funcionamento |  | cobertura_municipios, motor | 1 |
| 89 | `eldorado/motores/descoberta/palavras_de_entrada.py` | As palavras que chamam edital, numa lista só, para todos os motores de busca (02/01/2027, item 4 do parecer do | em funcionamento |  | motor | 1 |
| 90 | `eldorado/motores/descoberta/pistas.py` | O formato comum das cinco formas de descoberta: a pista (título, link, data, de onde veio). | em funcionamento |  | motor, arquivos_web, dados_abertos, estrutura_site, mapa_original, metabusca, subpaginas | 18 |
| 91 | `eldorado/motores/descoberta/vigilancia.py` | Forma 5: a vigilância: só segue quando a página mudou. | em funcionamento |  | motor | 2 |
| 92 | `eldorado/motores/leitura/__init__.py` |  | pacote |  |  | 19 |
| 93 | `eldorado/motores/leitura/atos.py` | O recorte dos atos (canivete suíço): a edição inteira de um diário em PDF ou texto → um ato por cabeçalho. | em funcionamento |  | motor, cadeia, interceptador | 3 |
| 94 | `eldorado/motores/leitura/enriquecer.py` | O enriquecimento de cada achado (o canivete do motor padrão; plano C, as ferramentas adotadas): o que o texto  | em funcionamento | valor | encaminhamento, motor, pagina_passada | 2 |
| 95 | `eldorado/motores/leitura/expurgo.py` | O expurgo seguro: tira só o que se repete na faixa do cabeçalho e do rodapé (pela posição na página). | em funcionamento |  | pdf | 1 |
| 96 | `eldorado/motores/leitura/normalizar.py` | A normalização: datas, valores, números por extenso e CNPJ, a partir do texto literal. | em funcionamento | valor | auditoria, janela, motor, periodo, pagina_passada | 6 |
| 97 | `eldorado/motores/leitura/prazo_vigente.py` | O prazo de inscrição vigente na página lida: a pergunta do exige_prazo, igual para todos os motores (02/01/202 | em funcionamento |  | motor, texto_do_financiador | 4 |
| 98 | `ponte/ponte.php` | PONTE BRASIL do Eldorado (25/10/2026): a mesma ponte do Eldorado0, com os domínios de TODOS os motores do sist | em funcionamento |  | ponte_br | 3 |
| 99 | `.github/workflows/ponte-teste.yml` | name: Ponte BR (teste) Testa a ponte da HostGator (o IP brasileiro) com os sites que recusam a nuvem (25/10/20 | o teste da ponte da HostGator, sob demanda (o ciclo testa a ponte no início) | __init__ |  | 0 |
| 100 | `eldorado/motores/canal/cobertura_municipios.py` | A relação de cobertura dos 246 municípios goianos (02/01/2027, item 5 do parecer dos motores): cada um com a f | em funcionamento | municipios | comandos | 2 |
| 101 | `eldorado/motores/canal/periodo.py` | O período de inscrição lido na página, antes de criar o livro (R70, titular, 24/12/2026). | em funcionamento | janela, normalizar | motor | 1 |
| 102 | `eldorado/motores/descoberta/arquivos_web.py` | Forma 4: os arquivos da web: o índice da Wayback Machine lista as URLs já vistas de um domínio (inclusive edit | em funcionamento | pistas | motor | 1 |
| 103 | `eldorado/motores/descoberta/dados_abertos.py` | Forma 2: os dados abertos: as APIs oficiais (pela configuração de cada motor) e os portais CKAN (dados.gov.br  | em funcionamento | pistas | motor | 3 |
| 104 | `eldorado/motores/descoberta/metabusca.py` | Forma 1: a metabusca, o canivete de busca: SearXNG (serviço próprio), o DDGS (Yahoo, Brave, DuckDuckGo e, por  | em funcionamento | pistas | encaminhamento, pilotos, pilotos_permanentes, pilotos, motor, espiao | 8 |
| 105 | `eldorado/motores/acesso/api.py` | Degrau 1: as APIs oficiais (DOU, PNCP, Querido Diário, Transferegov, Câmara, Senado, WordPress, CKAN) com o ht | em funcionamento | escada, ponte_br | releitura, preparo, comandos, completa, motor | 5 |
| 106 | `eldorado/motores/acesso/arquivo_web.py` | Degrau 6: a cópia arquivada (Wayback Machine), quando o site está fora do ar ou bloqueou. | em funcionamento | escada | completa, motor, interceptador | 1 |
| 107 | `eldorado/motores/acesso/completa.py` | A escada completa (os 7 degraus) para quem não é motor: os pilotos e a releitura (o parecer do conselho, 24/10 | em funcionamento | api, arquivo_web, escada, leve, local, navegador, ponte_br | encaminhamento | 4 |
| 108 | `eldorado/motores/acesso/escada.py` | A escada de acesso: do degrau mais leve ao mais forte, aprendendo por domínio qual degrau funciona. | em funcionamento | eventos, ponte_br | releitura, pilotos, regencia, preparo, comandos, api, arquivo_web, completa, leve, local, navegador, ponte_br, motor, fo | 29 |
| 109 | `eldorado/motores/acesso/local.py` | Degrau 9: o computador da titular, quando o próprio site bloqueia o acesso remoto. | em funcionamento | escada | completa, motor | 3 |
| 110 | `eldorado/motores/acesso/navegador.py` | Degraus 3 a 5: os navegadores, para páginas que só existem depois do JavaScript. | em funcionamento | escada | preparo, comandos, completa, motor | 3 |
| 111 | `eldorado/motores/acesso/ponte_br.py` | A ponte da HostGator (titular, 25/10/2026): o IP brasileiro para os sites que recusam a nuvem (a CESE, o TJ-GO | em funcionamento | escada | comandos, api, completa, escada, leve, motor | 5 |
| 112 | `eldorado/motores/descoberta/fonte_oficial.py` | Seguir até a fonte oficial: na página de DIVULGAÇÃO (notícia, post, agregador), o documento OFICIAL do edital. | em funcionamento | origem, escada | pilotos, biblioteca, motor, interceptador | 4 |
| 113 | `eldorado/motores/acesso/leve.py` | Degrau 2: requisição leve com assinatura de navegador real (TLS e cabeçalhos de um Chrome). | em funcionamento | escada, ponte_br | releitura, preparo, comandos, completa, motor | 1 |
| 114 | `eldorado/motores/canal/fabrica.py` | A fábrica de motores: executa a orientação de design (eldorado/motores/skills/criar-motor/SKILL.md). | em funcionamento | motor | comandos | 2 |
| 115 | `eldorado/motores/canal/motor.py` | O motor genérico de canal: um motor é uma CONFIGURAÇÃO (um arquivo TOML), sem código próprio. | em funcionamento | fora_de_goias, regras_portao, contratos, seguranca, api, arquivo_web, escada, leve, local, navegador, ponte_br, estado, periodo, arquivos_web, cadeia, dados_abertos, edicoes, estrutura_site, fonte_oficial, mapa_original, metabusca, municipios, palavras_de_entrada, pistas, subpaginas, texto_do_financiador, vigilancia, atos, enriquecer, leitores, normalizar, ocr, pdf, prazo_vigente | config/modulos.toml (alego-pl); config/modulos.toml (bussola-social); config/modulos.toml (camara-goiania-pl); config/mo | 51 |
| 116 | `eldorado/motores/descoberta/cadeia.py` | A leitura em cadeia (canivete suíço): a lista → cada item → o detalhe → o texto, sem código por fonte. | em funcionamento | estrutura_site, atos, leitores | motor, edicoes | 4 |
| 117 | `eldorado/motores/descoberta/edicoes.py` | O caderno de edições de um diário numerado (02/01/2027, item 6 do parecer dos motores): a última edição vista  | em funcionamento | motor, cadeia | motor | 2 |
| 118 | `eldorado/motores/descoberta/estrutura_site.py` | Forma 3: a estrutura do site: o mapa do site, os feeds (RSS e Atom), a API do WordPress e os links da página. | em funcionamento | pistas, subpaginas | motor, cadeia, mapa_original, subpaginas, texto_do_financiador, interceptador | 15 |
| 119 | `eldorado/motores/descoberta/subpaginas.py` | As subpáginas novas do domínio (titular, 08/11/2026 — R49: a segunda etapa de cada local de busca). | em funcionamento | estrutura_site, pistas | motor, estrutura_site, mapa_original | 4 |
| 120 | `eldorado/motores/descoberta/texto_do_financiador.py` | O texto da própria página do financiador (02/01/2027, item 7 do parecer dos motores): a página que É o edital. | em funcionamento | estrutura_site, prazo_vigente | motor | 4 |
| 121 | `eldorado/motores/descoberta/mapa_original.py` | O mapa do site ORIGINAL (titular, 23/10/2026): com o histórico do livro, ele tem um site de divulgação e um si | em funcionamento | estrutura_site, pistas, subpaginas | motor | 3 |
| 122 | `eldorado/motores/leitura/audio.py` | O leitor de áudio e vídeo (plano C: faster-whisper): transcreve em português as transmissões e os vídeos que a | em funcionamento | leitores | leitores | 1 |
| 123 | `eldorado/motores/leitura/compactado.py` | Arquivos ZIP, 7Z e RAR: abre e entrega cada arquivo interno ao leitor do seu tipo. | em funcionamento | leitores | leitores | 0 |
| 124 | `eldorado/motores/leitura/documento.py` | Documentos DOCX (com cabeçalhos, rodapés e notas), ODT e PPTX (uma página por slide). | em funcionamento | leitores | leitores | 0 |
| 125 | `eldorado/motores/leitura/leitores.py` | O registro dos leitores: o canivete suíço da leitura. | em funcionamento | seguranca, audio, compactado, documento, ocr, pagina, pdf, planilha, universal | releitura, pilotos, acervo, preparo, motor, cadeia, audio, compactado, documento, ocr, pagina, pdf, planilha, universal, | 7 |
| 126 | `eldorado/motores/leitura/ocr.py` | O OCR (reserva, extra 'ocr'): RapidOCR, leve; só para o PDF digitalizado e as imagens. | em funcionamento | leitores | motor, leitores, pdf | 2 |
| 127 | `eldorado/motores/leitura/pagina.py` | A leitura de páginas: estrutura, links, tabelas, texto limpo, dados embutidos e o sistema do site. | em funcionamento | leitores | leitores | 1 |
| 128 | `eldorado/motores/leitura/planilha.py` | Planilhas XLSX, XLS, XLSB e ODS (python-calamine, 13× mais rápido que o openpyxl, medido). Uma página por aba. | em funcionamento | leitores | leitores | 0 |
| 129 | `eldorado/motores/leitura/universal.py` | O leitor universal de reserva (Apache Tika, extra 'universal'): mais de mil formatos, quando nenhum outro lê. | desligado por desenho | leitores | leitores | 1 |
| 130 | `eldorado/motores/leitura/pdf.py` | O leitor de PDF: o texto literal por página (com o expurgo seguro), as tabelas e as páginas que precisam de OC | em funcionamento | expurgo, leitores, ocr | motor, leitores, interceptador | 2 |

## 07 Missão: o perfil do que se procura

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 131 | `config/missao/dispensas_por_regime.json` | Nem todo recurso tem os 12 parâmetros de um edital. Esta matriz diz, para cada TIPO de recurso (regime), quais | em funcionamento |  | mapa_arquivos, medicao, interceptador | 1 |
| 132 | `config/missao/municipios_brasil.json` | Os 5.291 municípios do Brasil (IBGE), para localizar o órgão de cada oportunidade. | em funcionamento |  | mapa_arquivos, biblioteca, regras_portao, territorio, interceptador | 1 |
| 133 | `config/missao/republicadores.json` | Sites que REPUBLICAM oportunidades para divulgação: são INDÍCIO e insumo de busca do Piloto - Interceptador, n | em funcionamento |  | origem, organizar, dados | 5 |
| 134 | `config/missao/territorio_goias.json` | O território de Goiás: os 246 municípios (IBGE, código UF 52), para a regra de abrangência. | em funcionamento |  | identidade, localizador, mapa_arquivos, regras_portao, territorio, oscs, municipios | 1 |
| 135 | `eldorado/base/missao/__init__.py` |  | pacote |  |  | 56 |
| 136 | `eldorado/base/missao/chave.py` | A chave do livro nesta missão: o livro é o PROGRAMA, não a edição. | em funcionamento |  | indice, oportunidades | 3 |
| 137 | `eldorado/base/missao/itens.py` | Os 12 itens do livro e o critério único da estrela (titular, 04/10/2026), aproveitado do Eldorado0. | em funcionamento |  | analise_externa, auditoria, cartorio, certificacao, historia, identidade, prazo_da_fonte, regua, resgate, selos, cartori | 19 |
| 138 | `eldorado/base/missao/territorio.py` | O território, sem biblioteca extra: os estados, os municípios e o texto sem acento. O painel é gerado só com a | em funcionamento |  | auditoria, certificacao, identidade, localizacao, bairros, casos, criterios, escrita, modelos, precos, preparo, resultad | 1 |
| 139 | `eldorado/base/missao/valor.py` | O valor em reais como está escrito no texto, sem nenhuma biblioteca de leitura: a tela e o cartório também o u | em funcionamento |  | certificacao, localizador, enriquecer, normalizar, extratores | 1 |
| 140 | `eldorado/base/missao/aptidao.py` | A aptidão: este edital pode ser disputado pela associação? (22/12/2026, auditoria: o sistema achava, certifica | em funcionamento | territorio | auditoria, enquadramento | 2 |
| 141 | `eldorado/base/missao/regras_portao.py` | As regras do portão da missão das oportunidades — aproveitadas do Eldorado0, com fidelidade. | em funcionamento | territorio | auditoria, resgate, fora_de_goias, portao, motor, interceptador | 18 |
| 142 | `eldorado/base/missao/portao.py` | O portão da missão das oportunidades (titular, 16/10/2026), com as regras aproveitadas do Eldorado0. | em funcionamento | organizar, regras_portao | auditoria, resgate, pertinencia, fora_de_goias, oportunidades | 6 |
| 143 | `eldorado/base/missao/fora_de_goias.py` | O edital de GOVERNO de outro estado (ou da capital dele): guardado, sem ocupar a leitura do Claude (R70, titul | em funcionamento | auditoria, portao, regras_portao, territorio | analise_externa, prazo_da_fonte, motor | 3 |
| 144 | `eldorado/base/missao/oportunidades.py` | A missão das oportunidades, no contrato da plataforma: itens, chave e portão. | em funcionamento | identidade, chave, itens, portao, contratos | passagem, nó «cartorio» (parâmetro); passagem, nó «comandante_cartorio» (parâmetro); passagem, nó «decidir_rede» (parâme | 22 |

## 08 Cartório · recepção e certificação

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 145 | `eldorado/base/cartorio/__init__.py` |  | pacote |  |  | 84 |
| 146 | `eldorado/base/cartorio/certificacao.py` | A certificação: cada item no texto oficial, com o valor, o trecho e a página. | em funcionamento | auditoria, datas_da_inscricao, janela, leitura_corrida, itens, territorio, valor, eventos | auditoria, cartorio, prazo_da_fonte, extratores, pagina_passada | 13 |
| 147 | `eldorado/base/cartorio/origem.py` | A origem da oportunidade, decidida POR LIVRO, com evidência (titular, 23/10/2026). | em funcionamento |  | analise_externa, auditoria, cartorio, identidade, resgate, solucao, bussola_motores, fonte_oficial, espiao, interceptado | 7 |
| 148 | `eldorado/base/cartorio/passaporte.py` | O passaporte: move o livro entre as fases só com a autorização da Regência, e registra as tentativas (até 3). | em funcionamento | auditoria, regencia, eventos | analise_externa, auditoria, cartorio, identidade, resgate, encaminhamento, biblioteca, solucao | 5 |
| 149 | `eldorado/base/cartorio/releitura.py` | A releitura dos documentos herdados sem texto (24/10/2026): a migração do Eldorado0 registrou 4.873 documentos | em funcionamento | sala, api, escada, leve, leitores | passagem, nó 29 «reler_documentos» | 2 |
| 150 | `eldorado/base/cartorio/selos.py` | Os dois selos de cada livro, calculados a cada passagem. | em funcionamento | itens, eventos | analise_externa, auditoria, cartorio, resgate | 1 |
| 151 | `eldorado/base/cartorio/identidade.py` | A identidade das oportunidades (titular, 24/10/2026): a mesma oportunidade não pode ter mais de um livro. O qu | em funcionamento | edicao, localizacao, localizador, origem, passaporte, resgate, organizar, itens, territorio, correcoes | passagem, nó 10 «unir_repetidos» | 16 |
| 152 | `eldorado/base/cartorio/indice.py` | O índice: cria o livro ou vincula ao existente pela chave da missão; reconhece o mesmo edital em canais difere | em funcionamento | identidade, localizador, resgate, chave, contratos, eventos | cartorio | 8 |
| 153 | `eldorado/base/cartorio/cartorio.py` | O Cartório (titular, 22/10/2026): o ORGANIZADOR. Ele não busca nada: é onde o livro recebe informação nova, é | em funcionamento | auditoria, certificacao, edicao, indice, origem, passaporte, prazo_da_fonte, resgate, selos, itens, contratos, correcoes, eventos, registro | passagem, nó 17 «validar»; passagem, nó 8 «cartorio» | 15 |

## 10 Pilotos: o Espião e o Interceptador (comandados pelo Comandante)

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 154 | `eldorado/motores/pilotos/__init__.py` |  | pacote |  |  | 44 |
| 155 | `eldorado/motores/pilotos/extratores.py` | Os extratores determinísticos do Interceptador (titular, 01/11/2026: a melhoria 1 do diagnóstico). | em funcionamento | auditoria, certificacao, datas_da_inscricao, valor | interceptador | 7 |
| 156 | `eldorado/motores/pilotos/otimizacao.py` | A otimização das instruções dos pilotos (plano C: DSPy): a partir das certidões já validadas no banco (o item, | em funcionamento | ia | comandos, ia | 1 |
| 157 | `eldorado/motores/pilotos/pagina_passada.py` | O Espião não traz página velha nem notícia do que já aconteceu (22/12/2026, auditoria). | em funcionamento | certificacao, enriquecer, normalizar | espiao | 2 |
| 158 | `eldorado/motores/pilotos/espiao.py` | O PILOTO ESPIÃO (do Eldorado0, titular, 09 e 16/10/2026): caça só o que nenhum motor alcança. | em funcionamento | esquema, origem, aprendizado, ciclo_pilotos, cartorio, descartes, contratos, escada, metabusca, pagina_passada | consolidar, aprendizado, pilotos | 16 |
| 159 | `eldorado/motores/pilotos/interceptador.py` | O PILOTO INTERCEPTADOR (do Eldorado0, titular, 26/09/2026): "o Espião descobre; o Interceptador comprova". | em funcionamento | auditoria, edicao, identidade, migrados, origem, aprendizado, pilotos_permanentes, cartorio, ativas, itens, regras_portao, contratos, eventos, ia, arquivo_web, escada, estrutura_site, fonte_oficial, atos, leitores, pdf, extratores | encaminhamento, pilotos_permanentes, rede, cartorio, solucao, sala | 25 |

## 11 Verificação externa (o Claude no Chrome)

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 160 | `eldorado/base/cartorio/analise_externa.py` | A etapa 5 do Cartório: a ANÁLISE EXTERNA pelo Claude no Chrome (titular, 22/10/2026). | em funcionamento | previsao, auditoria, cartorio, edicao, identidade, importar_ouro, manutencao_expurgo, mecanismo, origem, passaporte, prazo_da_fonte, resgate, selos, vinculo_empresa, aprendizado, cartorio, pesquisa_empresas, fora_de_goias, itens, eventos | passagem, nó 19 «analise_externa» | 24 |

## 12 Farol e transferência

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 161 | `config/farol.toml` | O Farol de Alexandria (titular, 23/12/2026, R68): os parâmetros da segunda parte do Eldorado, trazidos das pre | em funcionamento |  | casos | 1 |
| 162 | `config/farol_cadastros_mp.json` | Os cadastros permanentes do Ministério Público e o roteiro para pedir os dois, para qualquer associação do Far | em funcionamento |  | casos | 1 |
| 163 | `eldorado/base/farol/__init__.py` | O Farol de Alexandria: a segunda parte do Eldorado, que decide e prepara (titular, 23/12/2026, R68). | pacote |  |  | 24 |
| 164 | `eldorado/base/farol/bairros.py` | Os números oficiais dos bairros de Goiânia para a justificativa dos planos (titular, 24/12/2026: «Construir ne | desligado (ninguém o usa nem o aciona) | territorio |  | 1 |
| 165 | `eldorado/base/farol/casos.py` | O caso de cada oportunidade no Farol: os FATOS do edital que a decisão usa (titular, 23/12/2026, R68). | em funcionamento | identidade, territorio, enquadramento | escrita, gestao, dados | 8 |
| 166 | `eldorado/base/farol/criterios.py` | Os critérios de julgamento do edital, lidos sem IA (titular, 24/12/2026: a chance de ganhar de cada associação | em funcionamento | territorio | gestao | 2 |
| 167 | `eldorado/base/farol/entrega.py` | A ENTREGA NO FAROL, conferida no próprio site que acabou de ser gerado (R140, titular, 01/01/2027: «Os mostrad | em funcionamento |  | dados, vivo | 1 |
| 168 | `eldorado/base/farol/feitos.py` | R115 (titular, 31/12/2026: «Veja no banco de dados os projetos ja feitos e comuns que podem ser executados pel | desligado (ninguém o usa nem o aciona) |  |  | 1 |
| 169 | `eldorado/base/farol/modelos.py` | O modelo do órgão (titular, 24/12/2026: «Construir nessa ordem»; R78): os anexos que o edital manda preencher, | em funcionamento | territorio | preparo | 1 |
| 170 | `eldorado/base/farol/normas.py` | A revisão das normas do Farol (premissa: as leis são relidas todo mês e a mudança avisa; titular, 23/12/2026,  | em funcionamento |  | leis, dados | 1 |
| 171 | `eldorado/base/farol/precos.py` | Os preços de compras públicas para o orçamento dos planos (titular, 24/12/2026: «Construir nessa ordem»; R78). | desligado (ninguém o usa nem o aciona) | territorio |  | 1 |
| 172 | `eldorado/base/farol/preparo_junta.py` | Junta o que as máquinas do preparo leram (farol-preparo.yml): de cada edital fica o registro mais novo; o que  | desligado (ninguém o usa nem o aciona) |  |  | 1 |
| 173 | `eldorado/base/farol/resultados.py` | A busca ativa dos resultados do Farol (titular, 24/12/2026: «vindo ainda buscar ativamente quando os resultado | em funcionamento | territorio | escrita, gestao, preparo | 1 |
| 174 | `eldorado/base/transferencia/__init__.py` |  | pacote |  |  | 1 |
| 175 | `eldorado/base/transferencia/farol.py` | A transferência ao Farol (etapa 08 do plano): o único ponto de comunicação com a segunda metade do sistema. | em funcionamento |  | passagem, nó 22 «farol» | 1 |
| 176 | `eldorado/base/farol/acervo.py` | O acervo de leis do Farol (titular, 31/12/2026, R121): o texto de cada norma que o Farol usa, como a fonte ofi | em funcionamento | preparo, leitores | gestao, dados | 2 |
| 177 | `eldorado/base/farol/escrita.py` | O texto do plano para cada edital, escrito pela inteligência do próprio sistema (titular, 24/12/2026: «Constru | em funcionamento | casos, gestao, preparo, resultados, territorio | preparo | 1 |
| 178 | `eldorado/base/farol/preparo.py` | O preparo de cada edital aberto (titular, 24/12/2026: «Construir nessa ordem»; R78): abre o documento oficial  | em funcionamento | escrita, modelos, resultados, territorio, api, escada, leve, navegador, leitores | acervo, escrita, gestao | 1 |
| 179 | `eldorado/base/farol/gestao.py` | A gestão da captação no Farol: as regras públicas que a página usa (titular, 24/12/2026, R73). | em funcionamento | acervo, casos, criterios, preparo, resultados | escrita, dados | 16 |

## 13 Aprendizado: pertinência, auditoria, completude, avaliação, curador, memória e skills

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 180 | `config/regras.toml` | A tabela única de regras e decisões da titular. Para cada tema, vale a decisão da titular mais recente. As sub | em funcionamento |  | regras | 2 |
| 181 | `config/regras_titular.json` | As regras da titular para o sistema. Cada regra tem as travas (testes) que a defendem: se alguém quebrar a reg | em funcionamento |  | regras, portao_regras | 5 |
| 182 | `eldorado/base/aprendizado/__init__.py` | O Aprendizado (titular, 25/10/2026): o responsável por toda análise e melhoria do sistema — a pertinência, a a | pacote |  |  | 11 |
| 183 | `eldorado/base/aprendizado/avaliar.py` | O Aprendizado avalia as decisões do Comandante (a etapa A4): quando o resultado aparece, cada decisão recebe a | em funcionamento | destino, escolher | passagem, nó 35 «avaliar» | 8 |
| 184 | `eldorado/base/aprendizado/curador.py` | O curador do Aprendizado (a etapa A5; o conceito do curador do Hermes Agent, titular, 25/10/2026). | em funcionamento |  | passagem, nó 36 «curar» | 2 |
| 185 | `eldorado/base/aprendizado/memoria.py` | A memória do Aprendizado (a etapa A6): tudo o que o sistema viveu, pesquisável no Arquivo do Cérebro (titular, | em funcionamento | eventos | passagem, nó 38 «memorizar» | 3 |
| 186 | `eldorado/base/cerebro/completude.py` | A completude do dia: o que estava devido foi lido? O que precisa ser reacionado? | em funcionamento | eventos | passagem, nó 26 «completude» | 2 |
| 187 | `eldorado/base/cerebro/lote.py` | Os modelos em lote do Cérebro (plano C: scikit-learn): para cada pergunta da rede, um modelo treinado com o hi | em funcionamento |  | rede | 1 |
| 188 | `eldorado/base/cerebro/mapa_arquivos.py` | O mapa REAL dos arquivos do sistema (titular, 24/10/2026: nada decorativo nem exemplificativo). | em funcionamento | sinais_motores, eventos | passagem, nó 30 «medir_arquivos» | 3 |
| 189 | `eldorado/base/cerebro/medicao.py` | O motor de indicadores: ponto, círculo e linhas de cada arquivo, e a agregação por componente, parte e sistema | em funcionamento | eventos, sala | passagem, nó 27 «medir» | 4 |
| 190 | `eldorado/base/cerebro/pertinencia.py` | A Pertinência: decide se cada achado é oportunidade (pelo portão da missão) e mede a saída de cada etapa. | em funcionamento | identidade, portao, contratos, eventos, registro | passagem, nó 15 «decidir_rede»; passagem, nó 6 «decidir» | 8 |
| 191 | `eldorado/base/cerebro/regras.py` | A tabela única de regras e decisões da titular (reativada em 25/10/2026: estava inativa, sem nó que a chamasse | em funcionamento | alarmes, eventos | passagem, nó 1 «regras» | 4 |
| 192 | `eldorado/base/cerebro/revisao_alarmes.py` | O ciclo de vida dos alarmes (titular, 25/10/2026: a sala mostrava alarmes antigos, de causas já corrigidas, po | em funcionamento | analise_externa, alarmes | passagem, nó 2 «revisar_alarmes» | 7 |
| 193 | `skills/aprendizado-avaliar-decisoes/SKILL.md` | A skill aprendizado-avaliar-decisoes: Avalia cada decisão do Comandante quando o resultado aparece, pelo desti | em funcionamento |  | curador | 0 |
| 194 | `skills/aprendizado-curador/SKILL.md` | A skill aprendizado-curador: Mantém as skills pelo uso e pelo resultado (ativa, parada, arquivada; nunca apaga | em funcionamento |  | curador | 0 |
| 195 | `skills/aprendizado-memoria/SKILL.md` | A skill aprendizado-memoria: Registra na memória pesquisável (FTS5) tudo o que é novo no Arquivo do Cérebro; o | em funcionamento |  | curador | 0 |
| 196 | `skills/aprendizado-pertinencia/SKILL.md` | A skill aprendizado-pertinencia: Decide se cada achado é uma oportunidade do perfil, pelas regras da missão e  | em funcionamento |  | curador | 0 |
| 197 | `skills/comandante-autorizar-espiao/SKILL.md` | A skill comandante-autorizar-espiao: Autoriza cada missão do Espião pelas quatro regras (3 segundos, a janela  | em funcionamento |  | curador | 0 |
| 198 | `skills/comandante-autorizar-interceptador/SKILL.md` | A skill comandante-autorizar-interceptador: Autoriza cada voo do Interceptador pelas quatro regras e registra  | em funcionamento |  | curador | 0 |
| 199 | `skills/comandante-conferir-20-minutos/SKILL.md` | A skill comandante-conferir-20-minutos: Confere, 20 minutos depois, cada mudança feita em funcionamento: se fo | em funcionamento |  | curador | 0 |
| 200 | `skills/comandante-decidir-coleta/SKILL.md` | A skill comandante-decidir-coleta: Decide quais motores reacionar, pela política aprendida no Arquivo do Céreb | em funcionamento |  | curador | 0 |
| 201 | `skills/comandante-parametrizar/SKILL.md` | A skill comandante-parametrizar: Ajusta os parâmetros de cada etapa no Arquivo do Cérebro, com a versão e a có | em funcionamento |  | curador | 0 |
| 202 | `skills/espiao-missao/SKILL.md` | A skill espiao-missao: Uma missão de busca de oportunidades novas na web, na família de consultas escolhida pe | em funcionamento |  | curador | 1 |
| 203 | `skills/interceptador-plano-de-voo/SKILL.md` | A skill interceptador-plano-de-voo: Um voo pelo plano de voo de um livro: as abordagens em ordem, até comprova | em funcionamento |  | curador | 0 |
| 204 | `eldorado/base/cerebro/inventario.py` | O inventário do sistema (titular, 22/10/2026): todo arquivo, do primeiro ao último no caminho do funcionamento | em funcionamento | mapa_arquivos | comandos | 2 |
| 205 | `eldorado/base/cerebro/rede.py` | A rede neural única, de aprendizado contínuo (River): aprende a cada veredito e dá as notas. | em funcionamento | lote, eventos, motor, interceptador | passagem, nó 24 «rede» | 10 |
| 206 | `eldorado/base/aprendizado/licoes_motor.py` | A lista de trabalho de cada motor, tirada das lições que o Claude deixa a cada livro lido (titular, 01/01/2027 | em funcionamento | aprendizado, eventos | aprendizado | 1 |
| 207 | `eldorado/base/cerebro/aprendizado.py` | O ciclo de aprendizado: temporário (30 dias) → permanente, se funcionou; arquivado, se falhou; vencido, sai. | em funcionamento | licoes_motor, ciclo_pilotos, descartes, eventos, espiao | passagem, nó 25 «aprender» | 5 |
| 208 | `eldorado/base/cartorio/auditoria.py` | A auditoria de cada livro: a validação individual e a decupagem dos dados em colunas (livro_dados). | em funcionamento | certificacao, datas_da_inscricao, edicao, identidade, janela, origem, passaporte, regua, resgate, selos, aprendizado, aptidao, itens, portao, regras_portao, territorio, correcoes, eventos, normalizar | passagem, nó 11 «auditar» | 40 |

## 14 Análise e painel

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 209 | `eldorado/base/analise/__init__.py` |  | pacote |  |  | 4 |
| 210 | `eldorado/base/analise/programas.py` | Os programas que se repetem: o mesmo edital, ano após ano, em livros diferentes (23/12/2026). | em funcionamento | edicao, identidade | previsao, cartorio | 2 |
| 211 | `eldorado/base/painel/__init__.py` |  | pacote |  |  | 59 |
| 212 | `eldorado/base/painel/enquadramento.py` | O Enquadramento: quais oportunidades abertas servem à associação (22/12/2026, auditoria). A aba existia desde  | em funcionamento | edicao, aptidao, territorio | casos, dados | 7 |
| 213 | `eldorado/base/painel/impacto_social.py` | A nota de impacto social da empresa (R74, titular, 24/12/2026: «Revise os critérios de nota para ser 100 apena | em funcionamento |  | ranking | 1 |
| 214 | `eldorado/base/painel/oscs_biblioteca.py` | R106 (titular, 29/12/2026): «O banco de dados está completo com todos planos de tabalho aprovados compactados? | em funcionamento |  | oscs, oscs_planos | 2 |
| 215 | `eldorado/base/painel/oscs_entidade_emendas.py` | R137 (titular, 01/01/2027): «Ao ser diagnosticado uma emena e tendo esta associação vinculo no sistema ela dev | em funcionamento |  | oscs | 1 |
| 216 | `eldorado/base/painel/oscs_guarda.py` | R122 (31/12/2026): conta bancária, agência, chave Pix, CPF, RG e endereço residencial nunca vão ao site. Duas  | em funcionamento |  | oscs, oscs_novos | 1 |
| 217 | `eldorado/base/painel/oscs_sei.py` | R120 (titular, 27 e 31/12/2026): «Quero nome completo do presidente e todos dados declarados no plano de traba | em funcionamento |  | oscs, oscs_processos | 2 |
| 218 | `eldorado/base/painel/pilotos.py` | Os pilotos no site, ligados aos dados (titular, 25/10/2026: sem leitura na página inicial e na sala de control | em funcionamento | itens | dados, vivo | 3 |
| 219 | `eldorado/base/painel/porte_fiscal.py` | 24/12/2026 (titular: «envie para o Eldorado na parte de empresas e inclua no cadastro de contato de cada a opç | em funcionamento |  | ranking | 1 |
| 220 | `eldorado/base/painel/sala.py` | A sala de controle (o plano: base/painel/sala.py): cada mostrador ligado ao dado MEDIDO pelo sistema (titular, | em funcionamento | avaliar, analise_externa, edicao, expurgo_claude, manutencao_expurgo, regua, ciclo_pilotos, mapa_arquivos, pontuacao_motores, sinais_motores, interceptador | passagem, nó 3 «medir_sala» | 16 |
| 221 | `eldorado/base/analise/previsao.py` | A análise (fase F9 do plano): a previsão da próxima abertura, o calendário e a história de cada livro. | em funcionamento | programas | passagem, nó 23 «analise» | 3 |
| 222 | `eldorado/base/painel/cartorio.py` | O Cartório no site, ligado aos dados (titular, 25/10/2026: a página estava estática). | em funcionamento | programas, localizador, regua, itens | dados | 6 |
| 223 | `eldorado/base/painel/oscs_processos.py` | R110 (titular, 31/12/2026): «Quero um repositório completo com todo o processo de aprovação dos recursos, send | em funcionamento | oscs_sei | oscs | 3 |
| 224 | `eldorado/base/painel/ranking.py` | O ranking de empresas (titular, 25/10/2026: a aba "Ranking de empresas" estava zerada: o arquivo ranking_apoia | em funcionamento | ativas, impacto_social, porte_fiscal | dados | 7 |
| 225 | `eldorado/base/painel/bussola_motores.py` | R159 (titular, 02/01/2027): os motores na Bússola — a lista «Nascente», os dias em quadrados e o rio do destin | em funcionamento | origem, pontuacao_motores, dados | dados | 1 |
| 226 | `eldorado/base/painel/dados.py` | Os dados do painel, gerados do sistema novo (titular, 23/10/2026): o site é a imagem atual do sistema. | em funcionamento | previsao, historia, regua, pontuacao_motores, rede, sinais_motores, ativas, acervo, casos, entrega, gestao, normas, itens, bussola_motores, cartorio, enquadramento, legado, oscs, pilotos, ranking, vivo, estado | comandos, bussola_motores, legado, vivo | 25 |
| 227 | `eldorado/base/painel/legado.py` | Os arquivos do painel que o gerador nunca preenchia (titular, 25/10/2026: "pedi para consertar diversas vezes  | em funcionamento | ativas, dados | dados | 1 |
| 228 | `eldorado/base/painel/vivo.py` | A SALA DE CONTROLE DA PRODUÇÃO (titular, 10/11/2026 — R53). | em funcionamento | mapa_arquivos, entrega, dados, pilotos, sala | comandos, dados | 5 |
| 229 | `eldorado/base/painel/oscs.py` | As organizações da sociedade civil de Goiás e os financiadores de projetos (R83, titular, 24/12/2026), na aba  | em funcionamento | oscs_biblioteca, oscs_emendas, oscs_entidade_emendas, oscs_guarda, oscs_novos, oscs_parlamentares, oscs_processos, oscs_sei, oscs_trilha | dados, oscs_emendas, oscs_novos, oscs_parlamentares, oscs_trilha | 16 |
| 230 | `eldorado/base/painel/oscs_novos.py` | O recurso novo das entidades de Goiás entra sozinho no histórico (R98, titular, 27/12/2026: «Ao entrar emendas | em funcionamento | oscs, oscs_guarda | oscs, oscs_planos | 2 |
| 231 | `eldorado/base/painel/oscs_trilha.py` | R101 (titular, 27/12/2026): a trilha de cada recurso das organizações da sociedade civil de Goiás. | em funcionamento | oscs | oscs | 3 |
| 232 | `eldorado/base/painel/oscs_planos.py` | Os planos de trabalho federais das entidades de Goiás, inteiros, das tabelas abertas do Transferegov (R106, ti | desligado (ninguém o usa nem o aciona) | oscs_biblioteca, oscs_novos |  | 1 |
| 233 | `eldorado/base/painel/oscs_emendas.py` | R105 (titular, 28/12/2026): «O endereçamento das emendas na LOA ou remanejamento deve ser indicado no sistema  | em funcionamento | oscs, oscs_parlamentares | oscs, oscs_parlamentares | 2 |
| 234 | `eldorado/base/painel/oscs_parlamentares.py` | R102 (titular, 28/12/2026): «Quero que o Eldorado tenha informações suficientes para mapear onde cada parlamen | em funcionamento | oscs, oscs_emendas | oscs, oscs_emendas | 2 |

## 16 Migração do Eldorado0 (temporária)

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 235 | `config/comparacao.toml` | Os 14 dias de comparação (critério da Fase 7 e da Fase 10): cada motor novo roda em paralelo com o de origem n | em funcionamento |  | medicao, sala | 2 |

## 17 Estudos (sob demanda)

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 236 | `estudos/bench_rede_2026_11_02.py` | Benchmark da rede neural do Cérebro (titular, 02/11/2026): para cada pergunta (oportunidade, ação, motor), com | estudo concluído (02/11/2026): os parâmetros da rede (taxa, L2, limiar por pergunta); só sob demanda |  |  | 1 |
| 237 | `estudos/interceptador_esg_fase0.py` | Fase 0 do novo Interceptador (R66): o estudo do universo de Goiás no lucro real. Roda no GitHub (o fluxo estud | em funcionamento |  | estudo-interceptador-esg | 0 |
| 238 | `estudos/interceptador_esg_prospeccao.py` | O núcleo do novo Interceptador (R66, titular, 21 e 22/12/2026): o prospector de patrocínio privado (ESG). | em funcionamento |  | estudo-interceptador-esg, sombra-interceptador-esg | 1 |
| 239 | `estudos/interceptador_esg_radar.py` | O radar de patrocínio do novo Interceptador (R66; titular, 23/12/2026). | em funcionamento |  | estudo-radar-esg, sombra-interceptador-esg | 2 |
| 240 | `estudos/interceptador_esg_sombra.py` | Fase 1 do novo Interceptador (R66): a SOMBRA de 2 semanas (titular, 22/12/2026: «Montar o teste»). | em funcionamento |  | sombra-interceptador-esg | 2 |
| 241 | `estudos/leitura_dupla.py` | A leitura dupla em OBSERVAÇÃO (titular, 24/12/2026: «Ligar em observação»): cada edital que aguarda o Claude é | em funcionamento |  | leitura-dupla | 2 |
| 242 | `estudos/trilha_inicio/recortar.py` | R144 (titular, 01/01/2027): a trilha do topo do Início recortada do desenho original, sem o fundo. | estudo concluído (R144, 01/01/2027): a trilha do topo do Início recortada do desenho original; só sob demanda |  |  | 0 |

## 18 Outros

| Ordem | Arquivo | Finalidade | Situação | Depende de | Acionado por / usado por | Testes |
|---|---|---|---|---|---|---|
| 243 | `.github/workflows/arquivar.yml` | name: Arquivar (pela titular, no painel) 27/10/2026: o botão "Arquivar" das Oportunidades Abertas grava na Bib | em funcionamento | comandos |  | 1 |
| 244 | `.github/workflows/ciente.yml` | name: Ciente (pela titular, na Sala de controle) 09/11/2026 (titular): o botão «Ciente» da Sala grava no Céreb | em funcionamento | comandos, passagem |  | 1 |
| 245 | `.github/workflows/entidades-recursos.yml` | O recurso novo das entidades de Goiás entra sozinho no histórico (titular, 27/12/2026: «Ao entrar emendas do n | em funcionamento | feitos, oscs_novos, oscs_planos, gravar_pasta, passagem |  | 2 |
| 246 | `.github/workflows/estudo-interceptador-esg.yml` | Fase 0 do novo Interceptador (R66, titular, 21 e 22/12/2026): o estudo do universo de Goiás no lucro real. Rod | em funcionamento | interceptador_esg_fase0, interceptador_esg_prospeccao, passagem |  | 0 |
| 247 | `.github/workflows/estudo-radar-esg.yml` | O radar de patrocínio do novo Interceptador (R66; titular, 23/12/2026: «Noticias e midia devem ser o foco»): o | em funcionamento | interceptador_esg_radar, passagem |  | 0 |
| 248 | `.github/workflows/farol-leis.yml` | O texto das leis da Biblioteca do Farol (titular, 31/12/2026, 20h52; R121): «junte o banco de dados na bibliot | em funcionamento | acervo, gravar_pasta |  | 1 |
| 249 | `.github/workflows/farol-numeros.yml` | Os números que entram nos planos do Farol (titular, 24/12/2026: «Construir nessa ordem»; R78): os preços de co | em funcionamento | bairros, precos, gravar_pasta |  | 0 |
| 250 | `.github/workflows/farol-planos.yml` | O texto do plano para cada edital (titular, 24/12/2026: «Construir nessa ordem»; R78): a IA local (o mesmo Qwe | em funcionamento | ia_local, escrita, gravar_pasta |  | 0 |
| 251 | `.github/workflows/farol-preparo.yml` | O preparo dos editais do Farol (titular, 24/12/2026: «Construir nessa ordem»; R78): abre o edital e os anexos  | em funcionamento | preparo, preparo_junta, gravar_pasta |  | 0 |
| 252 | `.github/workflows/farol-resultados.yml` | A busca ativa dos resultados do Farol (titular, 24/12/2026: «vindo ainda buscar ativamente quando os resultado | em funcionamento | resultados |  | 1 |
| 253 | `.github/workflows/leitura-dupla.yml` | A leitura dupla em observação (titular, 24/12/2026: «Ligar em observação»): os editais que aguardam o Claude s | em funcionamento | ia_local, leitura_dupla |  | 1 |
| 254 | `.github/workflows/sombra-interceptador-esg.yml` | A sombra do novo Interceptador (R66, Fase 1; titular, 22/12/2026: «Montar o teste»): de 22/12/2026 a 05/01/202 | em funcionamento | interceptador_esg_prospeccao, interceptador_esg_radar, interceptador_esg_sombra, passagem |  | 2 |
| 255 | `.github/workflows/vigia.yml` | O VIGIA (titular, 29/10/2026): um olho de fora do ciclo, a cada 30 minutos. Hoje o sistema ficou 12 h sem grav | em funcionamento |  |  | 3 |
| 256 | `config/associacao.toml` | A associação que o Eldorado serve: só fatos públicos, o mínimo para dizer se um edital pode ser disputado por  | em funcionamento |  | aptidao | 1 |
| 257 | `config/cartorio.toml` | O Cartório (titular, 29/10/2026). Quantos livros da fila da análise externa vão no lote do dia ao Claude no Ch | em funcionamento |  | analise_externa | 1 |
| 258 | `config/farol_gestao/continuos.json` | Os editais contínuos do Farol (titular, 24/12/2026: «Coloque esta inscrição no farol como editais continuos, j | em funcionamento |  | gestao | 1 |
| 259 | `config/farol_gestao/fases.json` | A lei em cada fase do processo (R73): o que cada regime de recurso pede da inscrição ao encerramento, com o pr | em funcionamento |  | gestao | 0 |
| 260 | `config/farol_gestao/feitos.json` | Os projetos prontos escritos a partir do que associações de Goiás já fizeram (titular, 31/12/2026, R115). O te | em funcionamento |  | feitos, gestao | 1 |
| 261 | `config/farol_gestao/feitos_casos.json` | Gerado por eldorado/base/farol/feitos.py (R115): o que o levantamento das entidades de Goiás mostra de cada ti | em funcionamento |  | feitos, gestao | 1 |
| 262 | `config/farol_gestao/feriados.json` | Os feriados nacionais, de Goiás e de Goiânia para contar dias úteis (R73). Os que dependem da Páscoa são calcu | em funcionamento |  | gestao | 0 |
| 263 | `config/farol_gestao/ferramentas.json` | As ferramentas de fora que ajudam a captar e a prestar contas (R73), com o custo, como entrar e a data da conf | em funcionamento |  | gestao | 0 |
| 264 | `config/farol_gestao/historico.json` | Quantas propostas de organizações da sociedade civil concorreram e quantas passaram em editais de verdade, par | em funcionamento |  | gestao | 1 |
| 265 | `config/farol_gestao/incentivos.json` | As leis de incentivo e quanto quem doa pode abater em 2026 e 2027 (R73), com a base e o que não foi confirmado | em funcionamento |  | gestao | 0 |
| 266 | `config/farol_gestao/inscricoes.json` | As inscrições permanentes do Farol (R73): títulos, conselhos, portais e leis de incentivo, com o que juntar, a | em funcionamento |  | gestao | 0 |
| 267 | `config/farol_gestao/leis.json` | O acervo de leis do Farol (titular, 31/12/2026, R121): cada norma com o endereço oficial, para que serve, os a | em funcionamento |  | acervo | 1 |
| 268 | `config/farol_gestao/leituras.json` | A leitura dos critérios dos editais abertos, feita pelo Claude (R73): critérios, pesos, corte, vagas e valor p | em funcionamento |  | gestao | 0 |
| 269 | `config/farol_gestao/planos.json` | As ideias de plano de trabalho do Farol (R73): 13 formatos e 56 modelos, com metas, etapas, equipe e divisão d | em funcionamento |  | gestao | 2 |
| 270 | `config/farol_gestao/precos.json` | Os preços de compras públicas que o Farol usa no orçamento dos planos (R78, 24/12/2026). Fonte: pesquisa de pr | em funcionamento |  | precos | 1 |
| 271 | `config/farol_gestao/prontos.json` | Os projetos que a associação pega prontos, sem esperar edital (titular, 28/12/2026, R103). O texto vem do mode | em funcionamento |  | gestao | 1 |
| 272 | `config/farol_gestao/questionario.json` | O questionário da associação no Farol (R73): as perguntas, onde cada resposta é guardada no navegador, o peso, | em funcionamento |  | gestao | 0 |
| 273 | `config/farol_gestao/recursos.json` | Os tipos de recurso que o Farol capta (R121): de onde vem o dinheiro, quem pode, como se capta, o que paga e c | em funcionamento |  | gestao | 0 |
| 274 | `config/farol_gestao/tributos.json` | A calculadora das leis de incentivo (R104, R107, R108 e R109): a tabela do imposto da pessoa física, as alíquo | em funcionamento |  | gestao | 0 |
| 275 | `config/ponte_base.txt` | 14/11/2026 (R56, S6): os domínios que a ponte BR já atendia (sites públicos do catálogo e sufixos públicos do  | em funcionamento |  | ponte_br | 0 |
| 276 | `config/pontuacao_motores.toml` | A pontuação de cada motor (titular, 05/11/2026): os acertos parametrizados com os erros, para a melhoria do mo | em funcionamento |  | pontuacao_motores, bussola_motores | 2 |
| 277 | `eldorado/base/cartorio/datas_da_inscricao.py` | O prazo de inscrição, data por data: cada data do texto com a etapa de que ela é (25/12/2026). | em funcionamento |  | auditoria, certificacao, prazo_da_fonte, extratores | 4 |
| 278 | `eldorado/base/cartorio/importar_ouro.py` | 16/11/2026 (titular): a importação dos LIVROS DE OURO — o resultado da validação de todos os livros no edital, | em funcionamento | analise_externa, cartorio, identidade | analise_externa | 2 |
| 279 | `eldorado/base/cartorio/janela.py` | A janela da inscrição: qual data do texto é o COMEÇO, qual é o FIM e quando a duração dá o fim (titular, 24/12 | em funcionamento | normalizar | auditoria, certificacao, periodo | 1 |
| 280 | `eldorado/base/cartorio/leis.py` | 17/11/2026 (C-21): o acompanhamento das leis — as 27 leis tinham a mesma data de atualização (22/10, a importa | em funcionamento | normas | encaminhamento | 4 |
| 281 | `eldorado/base/cartorio/leitura_corrida.py` | A leitura do texto corrido: o prazo de inscrição e as condições que eliminam (24/12/2026, teste do Farol sem o | em funcionamento |  | certificacao | 1 |
| 282 | `eldorado/base/cartorio/leitura_efemera.py` | R35 — a leitura efêmera (titular, 30/10/2026: "não deve existir cópia de nenhum site; o sistema não é repositó | em funcionamento | eventos | expurgo_claude, manutencao_expurgo | 1 |
| 283 | `eldorado/base/cartorio/localizacao.py` | A localização de cada livro pelas provas que ele próprio tem (titular, 01/11/2026): a UF, o município e a esfe | em funcionamento | territorio | identidade | 3 |
| 284 | `eldorado/base/cartorio/mecanismo.py` | 17/11/2026 (titular, R60 — C-24): o livro de MECANISMO. Programa que tem lei e norma próprias (lei de incentiv | em funcionamento |  | analise_externa | 1 |
| 285 | `eldorado/base/cartorio/migrados.py` | Os livros migrados do Eldorado0 (titular, 01/11/2026): dado histórico, sem nova releitura nem avaliação — exce | em funcionamento |  | expurgo_claude, interceptador | 1 |
| 286 | `eldorado/base/cartorio/regua.py` | A régua única (R46, titular, 05/11/2026; parecer de teste do site, 06/11/2026): UMA função conta as oportunida | em funcionamento | itens | auditoria, historia, apresentar, cartorio, dados, sala | 6 |
| 287 | `eldorado/base/cartorio/vinculo_empresa.py` | 17/11/2026 (titular, decisão de 16/11 — C-20): toda empresa que tem oportunidade tem vínculo empresa–livro; o  | em funcionamento | ativas | analise_externa, pesquisa_empresas | 1 |
| 288 | `eldorado/base/cerebro/relatorio_turno.py` | 14/11/2026 (R55, C8 e C9): o relatório de turno do Espião — gerado na reserva final de cada execução (até 6 h) | em funcionamento |  | ciclo_pilotos, comandos | 1 |
| 289 | `eldorado/base/cerebro/retencao.py` | A retenção da telemetria no Cérebro (titular, 01/11/2026): os dados da operação ficam 30 dias, completos, para | em funcionamento | eventos | comandos | 6 |
| 290 | `eldorado/base/cerebro/sinais_motores.py` | Os SINAIS de cada motor (titular, 05/11/2026: «o sistema deve mostrar o que está ocorrendo além do resultado;  | em funcionamento |  | mapa_arquivos, pontuacao_motores, dados, sala | 6 |
| 291 | `eldorado/base/cartorio/expurgo_claude.py` | O expurgo é do Claude, nunca do sistema (titular, 01/11/2026: "somente o Claude apaga livros e faz expurgos, o | em funcionamento | leitura_efemera, migrados | manutencao_expurgo, sala | 5 |
| 292 | `eldorado/base/cartorio/prazo_da_fonte.py` | O prazo que a própria fonte informa (25/12/2026). | em funcionamento | auditoria, certificacao, datas_da_inscricao, identidade, cartorio, fora_de_goias, itens | analise_externa, cartorio, edicao, resgate, biblioteca | 3 |
| 293 | `eldorado/base/cerebro/pontuacao_motores.py` | A pontuação de cada motor (titular, 05/11/2026): os acertos parametrizados com os erros, para a melhoria do mo | em funcionamento | sinais_motores | ciclo_pilotos, livros_motores, bussola_motores, dados, sala | 2 |
| 294 | `eldorado/base/cartorio/edicao.py` | A edição nova do programa que o livro já guarda (25/12/2026). | em funcionamento | auditoria, identidade, prazo_da_fonte, pertinencia, contratos | programas, analise_externa, auditoria, cartorio, historia, identidade, localizador, livros_motores, solucao, enquadramen | 3 |
| 295 | `eldorado/base/cartorio/manutencao_expurgo.py` | A MANUTENÇÃO DO EXPURGO a cada passagem (titular, 02/11/2026 — R36): a informação coletada que NÃO virou livro | em funcionamento | analise_externa, expurgo_claude, identidade, leitura_efemera | passagem, nó 21 «manutencao_expurgo» | 4 |
| 296 | `eldorado/base/cartorio/resgate.py` | O livro que o Claude leu no edital e deu por real não sai sozinho; o que saiu por engano volta (25/12/2026). | em funcionamento | analise_externa, auditoria, identidade, origem, passaporte, prazo_da_fonte, selos, itens, portao, regras_portao, contratos, eventos | analise_externa, auditoria, cartorio, identidade, indice, biblioteca | 8 |
| 297 | `eldorado/base/cerebro/ciclo_pilotos.py` | O ciclo de aprendizado dos pilotos a cada 100 (titular, 29/09/2026, no Eldorado0: «a cada 100 erros, parâmetro | em funcionamento | aprendizado, pontuacao_motores, relatorio_turno, destino, politica, eventos | aprendizado, encaminhamento, pilotos, sala, espiao | 4 |
| 298 | `eldorado/base/cartorio/historia.py` | A HISTÓRIA COMPLETA DE CADA LIVRO (titular, 02/11/2026): cada livro com todas as suas informações ligadas, sem | em funcionamento | edicao, regua, itens | dados | 6 |
| 299 | `eldorado/base/cartorio/localizador.py` | O índice de localização de cada livro (titular, 24/12/2026 — R69): «o índice deve ser de forma que identificar | em funcionamento | edicao, identidade, organizar, valor | identidade, indice, organizar, cartorio | 6 |

## Os 56 motores (a organização da titular de 09/11/2026: 54 regulares e 2 pilotos, em grupos)

| # | Categoria | Motor | Nome | Agrega | Alvos | Motor no sistema | Situação | Observação |
|---|---|---|---|---|---|---|---|---|
| 1 | EXE | do-goiania | Diário Oficial de Goiânia | 0 | 0 | do-goiania | conforme | criado pela orientação: a lista oficial → o PDF → os atos; o Querido Diário pelo código do município como alternativa |
| 2 | EXE | novo-diarios-municipais-go | Diários Municipais de Goiás | 0 | 0 | novo-diarios-municipais-go | conforme | refeito pela orientação: a edição diária da AGM (atos de dezenas de municípios, com o município de cada ato) e o Querido Diário de Aparecida; o QD só tem texto completo de Goiânia e Aparecida em Goiás |
| 3 | EXE | do-goias | Diário Oficial de Goiás | 0 | 2 | do-goias | conforme | criado pela orientação: a cadeia edições → sumário → matéria; páginas gravadas em 23/10 |
| 4 | EXE | dou | Diário Oficial da União | 0 | 1 | dou | conforme |  |
| 5 | LEG | camara-goiania-pl | Câmara de Goiânia | 0 | 4 | camara-goiania-pl | conforme | todo ato do terceiro setor: o Querido Diário recortado em atos com o léxico estrito; experimento: edital de chamamento, termo de fomento, utilidade pública, PL 288/2026 |
| 6 | LEG | alego-pl | Assembleia Legislativa de Goiás | 0 | 2 | alego-pl | conforme | todo ato do terceiro setor: o portal, o Diário do Estado filtrado e o sistema de consulta pelo computador local; experimento: destinação de emendas, Frente do Terceiro Setor |
| 7 | LEG | congresso-nacional | Congresso Nacional | 0 | 1 | congresso-nacional | conforme | todo ato do terceiro setor: 11 rotas (CMO, orçamento, RSS e 8 de projetos de lei por termo nas duas casas); experimento: 17 projetos de lei, 4 alterando a Lei 13.019 |
| 8 | JUD | judiciario-tjgo | Tribunal de Justiça de Goiás | 2 | 2 | judiciario-tjgo | conforme | criado pelo diagnóstico: o Banco de Projetos Sociais da CGJ-GO (na nuvem) e o portal do TJ-GO pelo computador local (o zero do Eldorado0 era bloqueio); alvo corrigido |
| 9 | JUD | mpgo-destinacao | MP-GO | 0 | 1 | mpgo-destinacao | conforme | criado pela orientação: o portal pelo computador local (a nuvem recebe tempo esgotado); o Diário do Estado filtrado pelo MP, destinação e TAC; o alvo corrigido |
| 10 | JUD | mptgo-destinacao | MPT-GO | 0 | 0 | mptgo-destinacao | conforme | criado pela orientação: a tabela dos editais da PRT 18 por POST na sessão da página; experimento real em 23/10: 30 editais com documento e 6 do RSS do MPT |
| 11 | JUD | mpu-destinacao | MPF e MPU | 1 | 1 | mpu-destinacao | conforme | os editais de doação de bens do MPF em Goiás, as seleções do FDD e o alvo da Receita pela busca do site |
| 12 | LEG | tcm-go | TCM-GO | 0 | 0 | tcm-go | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 13 | LEG | tce-go | TCE-GO | 0 | 0 | tce-go | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 14 | LEG | tcu | TCU | 0 | 0 | tcu | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 15 | EXE | prefeitura-goiania | Prefeitura de Goiânia | 0 | 3 | prefeitura-goiania | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 16 | EXE | prefeituras-50-go | Prefeituras de Goiás | 1 | 2 | prefeituras-50-go | conforme | criado pela orientação: 55 rotas das 25 cidades (WordPress e páginas); 23 respondem da nuvem; Luziânia e Mineiros exigem o Brasil |
| 17 | EXE | estaduais-go-gov | Governo de Goiás | 7 | 10 | estaduais-go-gov | conforme | Secult, SEDS, FAPEG, PNAB Goiás, FICA e o Goyazes; faltam OVG, SEMAD, Goiás Social, fundos estaduais e Anater (endereços a localizar; a API da Anater recusa) e 5 alvos |
| 18 | EXE | governo-federal | Governo Federal | 7 | 4 | governo-federal | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 19 | EXE | site-transferegov | Transferegov | 0 | 4 | site-transferegov | conforme | faltam os 4 alvos |
| 20 | EXE | novo-bancos-publicos | Bancos Públicos | 1 | 4 | novo-bancos-publicos | conforme | criado pela orientação: os editais sociais do Banco do Nordeste, o BNDES Periferias, o Sebrae Goiás pelo Brasil; os 5 alvos |
| 21 | EXE | empresas-editais-incentivados | Leis de Incentivo | 2 | 5 | empresas-editais-incentivados | conforme | criado pela orientação: os chamamentos do Pronas/PCD e do Pronon, a apresentação de projetos e o credenciamento; a Lei de Incentivo ao Esporte pelo Brasil; os 5 alvos |
| 22 | POR | novo-fundacoes-institutos | Institutos Empresariais | 4 | 14 | — | conforme |  |
| 23 | POR | fundacoes-nacionais | Fundações Nacionais | 6 | 7 | fundacoes-nacionais | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 24 | POR | novo-internacional | Fundações Internacionais | 4 | 17 | — | conforme |  |
| 25 | POR | gife | GIFE | 1 | 0 | gife | conforme |  |
| 26 | POR | site-abcr | ABCR | 1 | 0 | site-abcr | conforme |  |
| 27 | POR | site-observatorio-terceiro-setor | Observatório do Terceiro Setor | 1 | 0 | site-observatorio-terceiro-setor | conforme | RSS e página de editais; experimento: 19 (Pague Menos, Smart Fit, Brasilcap, Pretas Potências) |
| 28 | POR | site-rede-filantropia | Rede Filantropia | 1 | 0 | site-rede-filantropia | incompleto | o domínio novo (filantropia.ong) responde, mas a página inicial vem com 8 links e nenhuma oportunidade; falta a página de editais |
| 29 | POR | site-idis | IDIS | 0 | 0 | site-idis | conforme | RSS e página inicial; experimento: 11 (o edital da Zurich via leis de incentivo, Territórios em Rede) |
| 30 | POR | site-capitaai | CapitaAI | 0 | 0 | site-capitaai | conforme | a captação e o mapa do site; experimento: 666 na primeira leitura (o histórico; o Cartório arquiva pelo prazo) |
| 31 | POR | site-prosas | Prosas | 5 | 1 | site-prosas | conforme | os editais carregam por script: precisa do degrau de navegador (extra navegador) no funcionamento; a lista pública chega pelo CapitaAI e pelo Observatório |
| 32 | POR | editais-do-brasil | Editais do Brasil | 11 | 0 | editais-do-brasil | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 33 | POR | bussola-social | Bússola Social | 0 | 1 | bussola-social | criado em 09/11/2026 | organização dos 43 motores (titular, 09/11/2026) |
| 34 | POR | plataforma-mapas-culturais | Mapas Culturais | 1 | 0 | plataforma-mapas-culturais | conforme | a API do Mapa da Cultura e os editais do Ministério da Cultura; experimento: Cultura Viva, PNAB |
| 35 | POR | site-farol-cultural | Farol Cultural | 0 | 0 | site-farol-cultural | conforme | a API dos abertos com o link original; experimento: 15 (chamamentos e credenciamentos de cultura) |
| 36 | POR | site-editais-culturais | Editais Culturais | 0 | 0 | — | conforme |  |
| 37 | IA | piloto-aberto | Piloto - Espião — busca aberta no terceiro setor | 1 | 0 | espiao | conforme | corrigido em 23/10/2026: o Espião nunca recebia missão (a ociosidade não chegava com 45 motores); agora há o mínimo garantido (uma missão a cada 6 h) |
| 38 | IA | piloto-interceptador | Piloto - Interceptador — comprova na fonte oficial | 0 | 0 | interceptador | conforme |  |
| 39 | POR | site-capta | Capta | 0 | 0 | site-capta | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 40 | POR | site-alteditais | AltEditais | 0 | 0 | site-alteditais | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 41 | POR | site-licitario | Licitário | 0 | 0 | site-licitario | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 42 | POR | site-editalong | EditalONG | 0 | 0 | site-editalong | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 43 | POR | site-escola-aberta-3setor | Escola Aberta do 3º Setor | 0 | 0 | site-escola-aberta-3setor | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 44 | POR | site-vagas-terceiro-setor | Vagas Terceiro Setor | 0 | 0 | site-vagas-terceiro-setor | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 45 | POR | site-i3s | Instituto Terceiro Setor | 0 | 0 | site-i3s | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 46 | POR | site-conjunta | Plataforma Conjunta | 0 | 0 | site-conjunta | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 47 | POR | site-rit | RIT | 0 | 0 | site-rit | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 48 | POR | site-radar-editais | Radar de Editais | 0 | 0 | site-radar-editais | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 49 | POR | site-utarget | Utarget | 0 | 0 | site-utarget | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 50 | POR | site-exitos | Êxitos | 0 | 0 | site-exitos | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 51 | POR | site-mapa-osc | Mapa das OSC | 0 | 0 | site-mapa-osc | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 52 | POR | site-agente-cultural | Agente Cultural | 0 | 0 | site-agente-cultural | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 53 | POR | site-radar-editais-culturais | Radar de Editais Culturais | 0 | 0 | site-radar-editais-culturais | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 54 | POR | site-editais-de-cultura | Editais de Cultura | 0 | 0 | site-editais-de-cultura | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 55 | POR | site-editaisculturais-com | Editais Culturais (.com) | 0 | 0 | site-editaisculturais-com | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
| 56 | POR | site-fundingcalls | FundingCalls | 0 | 0 | site-fundingcalls | criado em 09/11/2026 | 09/11/2026 (titular, R51): um motor por site de divulgação |
