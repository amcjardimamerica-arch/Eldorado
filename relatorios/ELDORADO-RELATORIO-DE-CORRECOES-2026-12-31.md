# Eldorado: relatório da manutenção preditiva

**Data:** 31/12/2026 · **Base:** estado real da produção de 31/12, 08:05 (UTC), e medições dos motores de 24/11 a 24/12
**Onde está o trabalho:** no ramo `claude/trusting-maxwell-075qyx`. **Nada foi à produção**: isso depende da sua autorização (seção 6, decisão 1).

## 1. Resumo

O Eldorado funciona, mas perdia oportunidades reais sem avisar. As três causas principais eram estas:

1. **O prazo era mal lido.** O sistema pegava a data de outra etapa, de outra chamada ou do ano errado, e fechava edital aberto.
2. **O livro saía por falta de dados que o sistema já tinha.** Selos se perdiam no encerramento, e a leitura do Claude valia menos que uma certidão antiga.
3. **A coleta falhava em silêncio.** Página vazia contava como «sem mudança», e edição de diário que não abria contava como «lida, sem nada».

Tudo isso está corrigido no ramo e protegido pelo registro das regras, que hoje tem 930 testes de proteção (travas), somando os antigos e os novos: se alguém desfizer uma correção, o sistema avisa antes de trabalhar.

| O que muda quando o ramo for à produção (ensaio com os dados de hoje) | Hoje | Depois |
|---|---|---|
| Oportunidades no Farol | 173 | 184 |
| Farol em ouro | 63 | 138 |
| Livros excluídos | 9.321 | 9.009 |
| Eventos recusados no ensaio de quatro passagens | n/a | 0 |

- **O ouro sobe** porque 70 livros que já estavam no Farol passam a contar o que o Claude já tinha lido nos editais. Não são oportunidades novas.
- **Entram 19 livros no Farol e saem 8.** Alguns dos que entram não servem à associação: bolsas de residência médica, a vara criminal de Colatina/ES e cadastros do Ministério Público Federal em São Paulo e no Amapá. Precisam do seu «Arquivar».

## 2. O que foi corrigido

### Prazos e encerramento
- **Leitura do prazo.** Num conjunto de 157 editais com o prazo já provado, o Interceptador passou de 31 para 122 acertos, e o Cartório, de 116 para 127.
- **Virada do ano.** A partir de amanhã, edital encerrado não reabre com data inventada de 2027. No código anterior, 14 livros reabririam.
- **Lei Rouanet.** O texto «próxima abertura em 01/02/2027» era lido como último dia. O programa volta ao Farol, em três livros. **Atenção:** o envio de propostas só reabre em 01/02/2027, embora o livro dele apareça como aberto.
- **Livros recuperados.** Cerca de 450 livros voltam da exclusão. Destes, 417 vão para o arquivo: 351 com selo e 66 ainda sem.
- **Data sem sentido.** O «01/01/2111» que alguns sites gravam no que não tem fim passa a contar como inscrição contínua.
- **Dúvida não fecha edital.** Se duas leituras se contradizem, quem decide é o Claude no Chrome.

### Uniões de livros
- Três editais abertos estavam escondidos dentro de outros livros e voltam a ser livros próprios: a **Central de Libras** de Goiânia (até 13/01/2027), o **acolhimento de idosos** de Goiânia (até 15/01/2027) e o edital 05/2026 da Secult-ES.
- **No ensaio, só o dos idosos já aparece no Farol.** O da Central de Libras ainda fica em preparação: como o prazo é 13/01, confira direto no edital. O da Secult-ES é só para distribuidoras de cinema.
- O livro da **UPA Guanabara** mostrava dados do edital dos idosos. Ele perde o ouro indevido e passa a prata. **O prazo que ainda aparece nele (15/01/2027) parece ser o do edital dos idosos:** o Claude no Chrome precisa conferir.
- Unir dois livros não apaga mais a oportunidade: 11 grupos tinham ficado sem nenhum livro vivo.

### Coleta e motores
- **Diário Oficial da União:** 18 edições perdidas entre 26/11 e 21/12 entram na fila e são lidas em cerca de 6 dias depois da implantação. **Atenção ao prazo:** a fila guarda cada edição por 45 dias. Se o ramo entrar depois de 05/01/2027, as mais antigas se perdem.
- **Diário Oficial de Goiás:** a busca enviava literalmente «{termo}» no lugar das palavras. Agora procura chamamento público, termo de fomento, termo de colaboração e organização da sociedade civil.
- **Prefeituras de Goiás:** o motor era abandonado em 26 de 31 dias. O que ele acha antes de cair não se perde mais.
- **22 fontes cegas:** abriam vazias e contavam como «sem mudança».
- **MPT-GO:** a lista de destinação vem vazia desde 21/12. O conserto está no ramo e só vale depois da implantação. Falta conferir ao vivo.
- **Ruído na entrada:** 91 de 619 páginas inúteis passam a ser barradas na porta, sem barrar nenhum dos 51 livros bons do teste.

### Fila do Claude no Chrome
- Na medição de 24/12, os lotes de documentos caíam de 275 para 59, só com o que ele ainda não respondeu.
- A resposta mal escrita não derruba mais a etapa.
- **O seu «Arquivar» passa a valer de fato.** Você ainda não usou o botão. No teste, de 152 livros abertos arquivados, 103 voltariam sozinhos ao Farol na passagem seguinte.
- Quando o Claude propõe tirar um livro do Farol, a proposta aparece no relatório «Para a sua decisão».

### Sala de controle e robustez
- Os alarmes que se repetiam foram corrigidos na causa. A espera pelo Claude deixou de contar como falha.
- **O ciclo que cai deve voltar em cerca de 2 minutos** (estimativa, a confirmar depois da implantação).
- **O disco cheio não apaga mais nada.** Numa simulação, um script de gravação apagaria 3.001 dos 3.002 arquivos do repositório de teste.
- O ciclo que esperava na fila partia de uma cópia velha: isso apagou 49 lotes do Claude do repositório em dezembro.
- **Dois defeitos do próprio ramo, consertados antes de chegar à produção.** Alguns testes de proteção tinham datas fixas e, em cerca de dez dias, parariam o sistema sem defeito nenhum. E, depois de uma parada de mais de uma hora, um mostrador novo da Sala impediria o sistema de partir.
- O painel deixa de guardar cerca de 150 cópias inúteis dos bancos por dia.

### Telas
- A capa, a ficha e o Farol mostram o mesmo dado: 2.858 valores antigos corrigidos, 591 deles no Farol.
- R$ 1.500 aparecia como «R$ 2 mil» na capa.
- A oportunidade aparece no estado em que ela vale, e não no da página em que foi achada.

### O que você vai notar na Sala, sem que nada tenha piorado
- **Pedidos à IA com tempo esgotado:** o número sobe de 9 para cerca de 117 por dia. Antes a conta estava errada.
- **AltEditais** acende dois mostradores quando não termina as fontes, o que antes ficava escondido.
- **«Validação manual»** mostra 85 hoje e deve cair para cerca de 40.

## 3. Motores de busca

Entre 24/11 e 24/12, os 54 motores (mais 5 que já foram juntados a outros) fizeram 38.647 leituras e trouxeram 705 livros novos. **Destes, 343 foram aceitos e não descartados:** 252 já estão no arquivo, em geral encerrados, 78 estão na análise externa e 13 no Farol. Das 1.265 fontes, 900 não trouxeram nada e 24 só falham. Nenhum motor sai (R70).

Esta conta não inclui o Espião, que no mesmo período trouxe cerca de 2.480 livros, 1.397 deles não descartados.

| Motor | Leituras | Livros que ficaram | O que fazer |
|---|---|---|---|
| AltEditais | 41 | 132 | Manter. É o que mais traz, e o mais lento. De 16 a 24/12 não terminou nenhuma fonte; desde 25/12 termina as duas, mas com até três tentativas de 20 minutos. Vale dividir a leitura |
| CapitaAI | 210 | 37 | Manter |
| Diários Municipais de Goiás | 267 | 25 | Manter. Ruído de extratos e credenciamentos, já barrado na entrada |
| Radar de Editais Culturais | 58 | 21 | Manter |
| Prefeituras de Goiás | 15.425 | 14 | Manter. 612 das 706 fontes não trouxeram nada |
| Diário Oficial da União | 133 | 12 | Corrigido: lia só parte das edições |
| Farol Cultural | 150 | 12 | Manter |
| Governo de Goiás | 2.451 | 10 | Manter |
| Fundações Nacionais | 1.216 | 9 | Manter |
| Diário Oficial de Goiás | 287 | 8 | Corrigido: a busca estava quebrada |
| Governo Federal | 1.248 | 7 | Manter. Lento (10 min) |
| Tribunal de Justiça de Goiás | 399 | 6 | Ruído alto: 34 dos 40 livros foram descartados |
| Vagas Terceiro Setor | 60 | 5 | Manter |
| MP-GO | 178 | 4 | Ruído: 16 dos 20 livros foram descartados |
| Editais do Brasil | 121 | 4 | Manter |
| Institutos Empresariais | 1.329 | 4 | 737 achados para 21 aceitos: filtrar melhor na porta |
| Escola Aberta do 3º Setor | 90 | 4 | Manter |
| Prefeitura de Goiânia | 2.973 | 3 | 86 das 95 fontes não trouxeram nada |
| Diário Oficial de Goiânia | 232 | 3 | Ruído de extratos, já barrado |
| Fundações Internacionais | 1.377 | 3 | Traz edições antigas; corrigido em parte |
| GIFE · ABCR · Rede Filantropia | 568 | 6 | Manter |
| MPF e MPU · MPT-GO · Mapas Culturais · Observatório | 810 | 4 | MPT-GO corrigido; os outros, observar |
| **Bancos Públicos · Transferegov · Bússola Social · Mapa das OSC · Prosas** | 1.257 | **0** | Não rendem como busca. Ver decisão 8 |

A tabela mostra os 32 motores de busca. Os outros 22 só acompanham, vigiam, esperam o Claude ou estão em pausa; somaram 9 livros.

## 4. O que não funciona bem

- **O texto das páginas lidas não sai mais do banco** desde 23/11. Eram cerca de 870 MB em 24/12. O banco cresceu 36 MB por dia até essa data e cerca de 19 MB por dia na última semana; a maior parte é esse texto (decisão 2).
- **A Sala é dominada por alarmes de carga:** 98,7% dos 2.299 alarmes de 1 a 24 de dezembro eram «a máquina está ocupada» (decisão 3).
- **Uma das buscas no cadastro de empresas nunca rodou.** O Espião já procura as empresas pelo buscador (5.108 missões desde 19/11). O que nunca rodou é abrir direto o site de cada empresa: 0 de 53.795 missões.
- **As certidões que o Cartório faz sozinho, pela primeira palavra que encontra, erram muito:** de 30% a 44% em Área, Esfera, Modalidade e Território, e 60% em Resultado. Em Valor, só 12%. Por isso a leitura do Claude agora vale mais.
- **O órgão às vezes é lido do ato vizinho.** Nos diários municipais, o chamamento de Alto Horizonte aparece com o órgão de São Francisco de Goiás. O Claude corrige na análise externa.
- **As lições do Claude no Chrome se perdem.** São 1.838, nenhum motor as lê, e vencem entre 08 e 20/01/2027 (decisão 6).
- **A cópia dos livros está no limite.** Tem 92 MB, e acima de 95 MB não vai mais ao GitHub. O sistema continua funcionando, porque a refaz pelos eventos, mas a partida fica mais lenta.
- **Duas conversas corrigem o mesmo sistema.** Entre 25 e 27/12, a validação diária consertou por conta própria defeitos que esta revisão já tinha consertado. Convém uma só por vez mexer no código.
- **Cinco normas não são conferidas desde 22/10:** as resoluções CNAS 14/2014 e 182/2025, cujo site não responde, e a CNAS 109/2009, a CNAS 33/2012 e a CMDCA Goiânia 77/2021, que ainda esperam um endereço oficial.
- **Três pares repetidos continuam separados:** Data Privacy Brasil, Neoenergia e o apoio emergencial do Fundo Brasil. Cada um é a mesma oportunidade em dois livros.

## 5. O que é desnecessário

| Item | Tamanho | O que fazer |
|---|---|---|
| Tabela de recibos e outras 9 tabelas que são gravadas e ninguém lê | 103 MB só a de recibos | Parar de gravar |
| 13 bibliotecas instaladas que nenhum código usa | 282 MB | Retirar da instalação |
| «Etapas concluídas» dentro da memória de busca | cerca de 83 MB | Deixar de indexar: a memória, hoje com 400 MB na produção, cai para 163 com o ramo e para 80 com esta medida |
| Cerca de 20 funções que nenhum código chama | pequeno | Apagar |
| 47 grupos de fontes que leem a mesma página todo dia (118 fontes) | tempo de leitura | Ler uma vez e repartir |
| 173 endereços sem mapa do site, conferidos todo dia | 27 min por dia | Conferir uma vez por semana |
| Sete definições diferentes de «contínuo» no código | n/a | Unificar numa só |
| 9 modelos de consulta do Espião que nunca acertaram | 948 missões em dezembro | Trocar pelos que rendem |

Nenhum destes itens foi retirado, porque vários tocam regras suas.

## 6. Decisões que dependem de você

**1. Levar o ramo à produção?**
A) Sim, agora. B) Sim, em dia e hora que você marcar. C) Ainda não.
*Recomendo B, num horário calmo:* a primeira passagem muda cerca de 1.700 livros de uma vez. **Mas até 05/01/2027:** depois disso começam a se perder as edições do Diário Oficial da União que esperam na fila.

**2. O texto das páginas lidas (não é livro, nem certidão, nem endereço) pode voltar a sair do banco 2 horas depois de lido, como a R35 manda?**
A) Só o que ninguém mais lê. B) Tudo, depois que o Farol guardar os critérios. C) Deixar.
*Recomendo A.* Com C, no ritmo da última semana, o banco ganha cerca de 800 MB a cada seis semanas.

**3. Alarmes de carga na Sala:**
A) Deixar. B) Cor de operação, e só vira falha quando um motor é adiado por mais de 6 horas. C) Mostrador próprio.
*Recomendo B.* Em 25/11 você decidiu que esse alarme continuava igual (R64). A opção B muda essa decisão, com base na R59: amarelo e vermelho só para falha.

**4. Catálogo dentro de outros livros.** Das 256 oportunidades do catálogo, 90 estão hoje dentro de outros livros. Com as correções do ramo, restam 78.
A) Deixar. B) Separar só as de programas diferentes. C) Separar todas.
*Recomendo B.*

**5. Livro sem dados que nunca foi ao Claude: quem tira?** A R27 (26/10) deixa o sistema tirar sozinho. Depois, a R39 (02/11) e a R65 (20/12) dizem que só o Claude tira livro sem estrela. Hoje o sistema ainda aplica a R27: saíram 807 em outubro, 1.011 em novembro e 467 em dezembro.
A) Seguir a mais nova: o Claude vê os que têm sinal de prazo aberto antes de saírem. B) Continuar como está.
*Recomendo A.*

**6. Lições do Claude no Chrome:**
A) Virar uma lista de trabalho por motor. B) Deixar vencer. C) Acabar com esse registro.
*Recomendo A, e antes de 08/01.*

**7. Consultas fracas do Espião:**
A) Deixar. B) Trocar 9 modelos. C) Trocar 19.
*Recomendo B:* pela medição, cerca de 33 livros a mais.

**8. Os cinco motores sem resultado:**
A) Manter como busca diária. B) Passar a vigia: o site continua sendo lido todo dia, mas o que achar não vira mais livro sozinho.
*Recomendo B.* Isso muda o papel que você aprovou em 24/12 (R70). Ler com menos frequência pediria mudar também a R49.

**9. Credenciamento de catadores de outros estados.** São órgãos que o Claude leu e deu por válidos, tirados por um defeito antigo. Pelas suas regras (R52 e R70), edital de governo de outro estado fica guardado. Nenhum paga dinheiro: só entregam material reciclável. Dois do mesmo tipo (Tribunal de Justiça de Alagoas e Instituto Federal do Sul de Minas) estão hoje no Farol.
A) Todos no arquivo, inclusive esses dois. B) Os tirados voltam ao arquivo, e os dois ficam no Farol. C) Deixar como está.
*Recomendo A.*

**10. Prefeitura do interior de outro estado que o Claude leu.** Em 04/11 você mandou guardar no arquivo; em 10/11, a R52 manda sair. O sistema segue a R52. **Confirma?** Também convém alinhar o texto da R27, da R30 e da R52 sobre o Farol.

**11. Página de «resultado» com selo:** 12 livros saíram do arquivo por isso. Ficam ou saem?
*Recomendo que fiquem:* provam que o edital existiu e ajudam a prever o próximo.

**12. Programas permanentes sem edital aberto** (13 livros). Os do catálogo já ficam no arquivo pela R65. Para os outros, a R60 diz que programa de lei vale enquanto a lei valer. Quer que só vão ao Farol quando o órgão estiver recebendo pedidos?
*Recomendo que sim.* É uma exceção à R60, e eu a registro.

**13. Dois livros do Farol (BIP FIA e BIP Esporte) são ouro só porque a Esfera e o Órgão foram dispensados:** ninguém sabe ao certo quem paga. Perdem o ouro até serem lidos de novo?
*Recomendo que sim.*

**14. Achados de 23 a 26/11 que só existem no banco da produção** (461 na medição de 24/12): exportar uma vez para o histórico?
*Recomendo que sim.* Numa reconstrução, 62 livros perderiam todos.

**15. Regra quebrada deve parar o ciclo inteiro ou só avisar?** Hoje para, como está no CLAUDE.md.
*Recomendo manter.*

**16. Livro com o prazo certificado, ou com a fonte dizendo que está aberto, conta como tendo «dados para o selo» (R27).** Já está feito assim no ramo. **Confirma?**

**17. Livros do Farol para você olhar:**
- UPA Guanabara: contrato de R$ 41 milhões com organização social de saúde. Não serve à associação.
- `L-6d1efa554b4dbf5b`: só para institutos de ciência do Paraná, e a primeira fase venceu em 02/12/2026. Recomendo tirar.
- `op-7d7c4125dcc0`: a PNAB de Jataí, com itens de outros assuntos.

## 7. Oportunidades que merecem a sua atenção

Datas lidas pelo sistema: **confira no edital antes de agir.**

| Oportunidade | Prazo | Observação |
|---|---|---|
| **Prêmio Isabel Salgado** (esporte e inclusão) | **05/01/2027, 18h** | **O mais urgente.** No Farol. R$ 90 mil por prêmio, para entidade com projeto esportivo gratuito |
| Ocupação do Centro Cultural UFG, Goiânia (Seacult 03 e 04/2026) | 08/01/2027 | No Farol. Só empresta o espaço: não paga nada. Serve se houver grupo de música, teatro ou dança |
| Doar para Somar 2027, Instituto Max Fabiani | 11/01/2027 | No Farol. R$ 75 mil por entidade, projetos socioeducacionais. Conferir o território no edital |
| Central de Intérpretes de Libras, Goiânia (002/2026) | 13/01/2027, 17h | Estava escondida em outro livro. Ainda em preparação, não aparece no Farol |
| Acolhimento de idosos, Goiânia (001/2026) | 15/01/2027 | Estava escondida em outro livro. Vai ao Farol, em ouro |
| Alto Horizonte (001/2026): centro de acolhimento animal | 20/01/2027 | Estava no livro de outra cidade. Na análise externa, com o órgão ainda lido errado |
| Labora, Fundo Brasil: trabalhadores informais | 05/02/2027 | No Farol |
| Fundo Brasil, Territórios de Direitos | 15/02/2027 | Na análise externa. Até R$ 100 mil; inclui o Cerrado; exige experiência em justiça climática |
| Fundo Brasil, Edital Geral 2027 | 03/03/2027, 18h | No Farol. Até R$ 50 mil por organização de defesa de direitos |
| Senador Canedo, Fundo Municipal de Assistência Social | 10/05/2027 | No Farol. Exige inscrição no conselho municipal |
| Ambev Brasilidades 2027 | 31/08/2027 | No Farol, em ouro. Patrocínio por lei estadual de incentivo, inclusive a de Goiás. Pode fechar antes, se o dinheiro acabar |
| Lei Rouanet | reabre em 01/02/2027 | Tinha sido excluída por erro |
| Ministério Público Federal em Goiás: cadastro para receber bens e valores | contínuo | No Farol. Para entidades sem fins lucrativos de Goiás |
| Seds-GO, credenciamento 001/2026 (auxílio nutricional, água e energia) | 12 meses desde a publicação | No Farol. Entrar no cadastro não garante repasse imediato |
| Semad-GO, Cesto de Projetos para a Biodiversidade Goiana (13/2026) | contínuo | No Farol. Para organizações de Goiás com projeto ambiental |
| Semad-GO, credenciamento 01/2025: sociobiodiversidade do Cerrado | contínuo | Volta ao Farol. Só para associações e cooperativas com sede em Goiás |
| Instituto John Deere, Banco de Projetos | contínuo, avaliação a cada três meses | No Farol. Aceita organizações de Goiás; pode haver prioridade para Catalão e região |
| Patrocínio permanente do BNDES | contínuo | Tinha sido excluído por erro |
| Receita Federal: doação de mercadorias e cessão de bens | contínuo | Tinha sido excluída por erro |
| Computadores para Inclusão | contínuo | Tinha sido excluída por erro |
| Biblioteca Comunitária é Cultura Viva | contínuo | No Farol. É um certificado: não paga dinheiro |
| Fundo Brasil, apoio emergencial | contínuo | Já no Farol. Só para quem está sob ameaça por defender direitos |

## 8. Correções do que eu disse antes

- **Voltam 13 editais ao arquivo por arquivo próprio, e não 19.** A conferência final mostrou que três tinham o prazo de outro edital e três já têm livro vivo.
- **«67 editais reais recusados em dois meses» estava inflado:** eram quatro programas.
- **Livros excluídos com o prazo comprovado:** eram 490 em 24/12, e não 493.
- **Cristalina 001/2026** já encerrou, em 20/11/2026. Eu a citei como aberta.
- **PSA Cerrado em Pé** é só para donos de imóvel rural.
- **Finep dos catadores:** o Claude leu e arquivou, porque é só para empresas.
- **Labora e Ambev 2027** nunca estiveram perdidas. **A Ambev está no Farol:** eu cheguei a dizer que ela estava só na análise externa, e errei (olhei a notícia repetida).
- **«Validação manual»** nunca mostrou 1.113, como eu disse: mostra 85.
- **Secult-ES 05/2026** é só para distribuidoras de cinema: não serve à associação.

## 9. O conselho

| Posição | Conselheiro | Parecer |
|---|---|---|
| Extremamente pessimista | Chief Engineer, sistemas críticos | «Mais de cem correções entrando de uma vez é o maior risco deste trabalho. Se algo sair errado, ninguém saberá qual delas foi. Eu não ligaria sem cópia dos bancos e caminho de volta ensaiado.» |
| Pessimista | Professora de Engenharia de Software | «O leitor de prazos virou um conjunto de exceções. Acerta mais, mas cada edital novo pode trazer uma forma que ninguém previu. Sem medir o acerto todo mês, ele piora em silêncio.» |
| Levemente pessimista | Staff Engineer, plataforma de dados | «Banco que só cresce, cópia no limite de tamanho e duas conversas mexendo no mesmo código. Nada quebra hoje, mas em dois meses quebra.» |
| **Neutro** | CTO, árbitro do conselho | Ver abaixo |
| Levemente otimista | Professor de Ciência da Computação | «A troca de "na dúvida, fecha" por "na dúvida, pergunta" é a mudança mais importante. Custa algumas leituras a mais e deixa de perder edital.» |
| Otimista | Staff Engineer, busca e recuperação | «Os motores já traziam o que importa; o sistema é que jogava fora. Recuperar centenas de livros sem uma leitura nova é ganho puro.» |
| Extremamente otimista | CTO, produtos de IA | «Se a decisão 6 for aprovada, as lições do Chrome viram tarefa por motor, e o Eldorado passa a corrigir parte dos próprios erros.» |

**Decisão do neutro.** As correções devem ir à produção, porque o sistema atual perde oportunidade todos os dias. O risco apontado pelo primeiro conselheiro é real, e por isso valem estas condições:

1. **Antes:** guardar cópia dos dois bancos e anotar o ponto de retorno do código.
2. **Hora:** horário calmo, sem outra conversa mexendo no sistema.
3. **Limites na primeira passagem:** o Farol deve ganhar cerca de 11 livros em relação ao número de antes da implantação, medido no mesmo dia, e nenhum evento pode ser recusado. Se o Farol ficar menor do que era, volta-se ao código anterior.
4. **Nas 24 horas seguintes:** conferir 10 livros que voltaram e 10 que saíram.
5. **Todo mês:** medir de novo o acerto do leitor de prazos nos 157 editais. Abaixo de 120 acertos, investigar.
6. **Um por vez:** só uma conversa altera o código em cada período.

## 10. Como foi conferido, e os limites

- **Bateria inteira de testes:** todos os testes passaram.
- **Bateria com o calendário 45 dias à frente:** todos os testes passaram.
- **Portão das regras com os bancos reais:** as 108 regras estão de pé.
- **Ensaio com os dados de hoje:** quatro passagens seguidas da linha do Cartório. Na primeira mudam cerca de 1.700 livros; na quarta, só 7: o sistema assenta e não fica indo e voltando. Voltam 448 livros da exclusão, 18 deles abertos, e saem 169. Dos que saem, só 4 têm prazo aberto: três concursos públicos de emprego e um chamamento do conselho da criança de São José dos Campos/SP, que está com o prazo do edital de outra cidade. Nenhum livro do catálogo sai.
- **Site gerado inteiro com esses dados:** todas as seções abrem, sem erro de script nem valor quebrado.
- **Conferência final:** seis revisores independentes tentaram quebrar o código e acharam 13 defeitos, confirmados por outros conferentes e corrigidos.

**Não foi conferido:**
- a coleta ao vivo dos sites, porque a rede deste ambiente não alcança a maioria deles;
- o funcionamento no GitHub Actions da produção, que só se vê depois da implantação;
- cada edital aberto um a um no site do órgão, trabalho que é do Claude no Chrome.

**Pequena perda aceita de propósito:** alguns poucos prazos de editais já encerrados podem ficar sem data até o Claude ler.

## A publicação e a volta (31/12/2026, à noite)

**Autorizada pela titular em 31/12/2026**, com a cópia dos bancos antes, a volta sem perguntar se o Farol cair ou o sistema recusar registro na primeira passagem, e a outra conversa parada na hora do envio. As decisões nº 10 e nº 16 estão confirmadas (R129).

**Ensaio com os dados de 31/12, 23h14 (UTC), três passagens seguidas:** o Farol vai de 304 livros, com o código de hoje, para 315; nenhum registro recusado; as mudanças caem de 1.766 na primeira passagem para 7 na terceira. Dos que saem do Farol, dois são por causa das correções: o Instituto Mahle (as cinco chamadas dele acabaram em 23/10/2026; o «5 de janeiro de 2027» era de outro edital, citado na mesma página) e o livro «saiu no doc» (sem prazo confirmado, vai à conferência).

**Desfazer o envio com um `git revert` simples derruba o sistema.** O código antigo recusa o banco na versão 22 e para ao ler no histórico o evento `livro.titulo`. A volta certa, provada com a bateria inteira do código antigo:

1. Desfazer a publicação sobre a main do momento, **menos** estes seis arquivos, que ficam na versão nova: `eldorado/banco/biblioteca/esquema.py`, `eldorado/base/nucleo/eventos.py`, `gravador.py`, `correcoes.py` e `contrato_eventos.py`, e `eldorado/base/aprendizado/avaliar.py`.
2. Em `testes/test_auditoria.py`, a versão do banco é 22, e não 19.
3. Os eventos já gravados ficam: nada do histórico se apaga.
