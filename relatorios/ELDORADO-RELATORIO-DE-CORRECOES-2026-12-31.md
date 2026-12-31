# Eldorado: relatório da manutenção preditiva

> **Rascunho.** Os campos entre chaves esperam os números das últimas conferências.

**Data:** 31/12/2026 · **Base:** estado real da produção de 31/12, 08:05 (UTC), e medições dos motores de 24/11 a 24/12
**Onde está o trabalho:** no ramo `claude/trusting-maxwell-075qyx`. **Nada foi à produção**: isso depende da sua autorização (seção 6, decisão 1).

## 1. Resumo

O Eldorado funciona, mas perdia oportunidades reais sem avisar. As três causas principais eram estas:

1. **O prazo era mal lido.** O sistema pegava a data de outra etapa, de outra chamada ou do ano errado, e fechava edital aberto.
2. **O livro saía por falta de dados que o sistema já tinha.** Selos se perdiam no encerramento, e a leitura do Claude valia menos que uma certidão antiga.
3. **A coleta falhava em silêncio.** Página vazia contava como «sem mudança», e edição de diário que não abria contava como «lida, sem nada».

Tudo isso está corrigido no ramo, com 983 travas no registro das regras: se alguém desfizer uma correção, o sistema avisa antes de trabalhar.

| O que muda quando o ramo for à produção (ensaio com os dados de hoje) | Hoje | Depois |
|---|---|---|
| Oportunidades no Farol | 173 | 184 |
| Farol em ouro | 63 | 138 |
| Livros excluídos | 9.321 | 9.009 |
| Eventos recusados no ensaio de quatro passagens | n/a | 0 |

## 2. O que foi corrigido

### Prazos e encerramento
- **Leitura do prazo.** Num conjunto de 157 editais com o prazo já provado, o Interceptador passou de 31 para 122 acertos, e o Cartório, de 116 para 127.
- **Virada do ano.** A partir de amanhã, edital encerrado não reabre com data inventada de 2027. No código anterior, 14 livros reabririam.
- **Lei Rouanet.** O texto «próxima abertura em 01/02/2027» era lido como último dia. O programa volta ao Farol.
- **Livros recuperados.** Cerca de 450 livros voltam da exclusão, quase todos para o arquivo, com o selo. A maioria tinha prazo comprovado.
- **Dúvida não fecha edital.** Se duas leituras se contradizem, quem decide é o Claude no Chrome.

### Uniões de livros
- Três editais abertos estavam escondidos dentro de outros livros e voltam a ser livros próprios: a **Central de Libras** de Goiânia (até 13/01/2027), o **acolhimento de idosos** de Goiânia (até 15/01/2027) e o edital 05/2026 da Secult-ES.
- O livro da **UPA Guanabara** mostrava dados do edital dos idosos. Ele perde o ouro indevido e passa a prata.
- Unir dois livros não apaga mais a oportunidade: 11 grupos tinham ficado sem nenhum livro vivo.

### Coleta e motores
- **Diário Oficial da União:** 18 edições perdidas entre 26/11 e 21/12 serão lidas em 6 dias.
- **Diário Oficial de Goiás:** a busca enviava literalmente «{termo}» no lugar das palavras. Agora procura chamamento público, termo de fomento, termo de colaboração e organização da sociedade civil.
- **Prefeituras de Goiás:** o motor era abandonado em 26 de 31 dias. O que ele acha antes de cair não se perde mais.
- **22 fontes cegas:** abriam vazias e contavam como «sem mudança».
- **MPT-GO:** a lista de destinação voltou a ser lida. Estava vazia desde 21/12.
- **Ruído na entrada:** 91 de 619 páginas inúteis passam a ser barradas na porta, sem barrar nenhum dos 51 livros bons do teste.

### Fila do Claude no Chrome
- Os lotes de documentos caem de 275 para 59, só com o que ele ainda não respondeu.
- A resposta mal escrita não derruba mais a etapa.
- **O seu «Arquivar» passa a valer de fato.** Antes, 103 dos 152 livros abertos do Farol voltariam na passagem seguinte.
- Quando o Claude propõe tirar um livro do Farol, a proposta aparece no relatório «Para a sua decisão».

### Sala de controle e robustez
- Os alarmes que se repetiam foram corrigidos na causa. A espera pelo Claude deixou de contar como falha.
- **O ciclo que cai volta em cerca de 2 minutos.**
- **O disco cheio não apaga mais nada.** Numa simulação, um script de gravação apagaria 3.001 dos 3.002 arquivos do repositório de teste.
- O ciclo que esperava na fila partia de uma cópia velha: isso apagou 49 lotes do Claude do repositório em dezembro.
- O painel deixa de guardar cerca de 150 cópias inúteis dos bancos por dia.

### Telas
- A capa, a ficha e o Farol mostram o mesmo dado: 2.858 valores antigos corrigidos, 591 deles no Farol.
- R$ 1.500 aparecia como «R$ 2 mil» na capa.
- A oportunidade aparece no estado em que ela vale, e não no da página em que foi achada.

### O que você vai notar na Sala, sem que nada tenha piorado
- **Pedidos à IA com tempo esgotado:** o número sobe de 9 para cerca de 117 por dia. Antes a conta estava errada.
- **AltEditais** acende dois mostradores: ele não termina as fontes, e isso ficava escondido.
- **«Validação manual»** mostra 65, e não 1.113.

## 3. Motores de busca

Entre 24/11 e 24/12, 54 motores fizeram 38.647 leituras e trouxeram 705 livros novos, dos quais **343 eram oportunidades de verdade**. Das 1.265 fontes, 900 não trouxeram nada e 24 só falham. Nenhum motor sai (R70).

| Motor | Leituras | Oportunidades reais | O que fazer |
|---|---|---|---|
| AltEditais | 41 | 132 | Manter. É o melhor e o mais lento (20 min); a leitura precisa ser dividida |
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

## 4. O que não funciona bem

- **O texto das páginas lidas não sai mais do banco** desde 23/11. São cerca de 870 MB, e o banco cresce 36 MB por dia (decisão 2).
- **A Sala é dominada por alarmes de carga:** 98,7% dos 2.299 alarmes de dezembro eram «a máquina está ocupada» (decisão 3).
- **A busca direta no cadastro de empresas nunca rodou:** 0 de 47.052 missões.
- **Certidões automáticas pela primeira palavra da página erram muito.** Comparadas ao Claude (certas e erradas): Resultado 8 e 12; Território 40 e 23; Área 38 e 30; Esfera 57 e 29; Modalidade 49 e 21; Valor 36 e 5. Por isso a leitura do Claude agora vale mais.
- **O órgão às vezes é lido do ato vizinho.** Nos diários municipais, o chamamento de Alto Horizonte aparece com o órgão de São Francisco de Goiás. O Claude corrige na análise externa.
- **As lições do Claude no Chrome se perdem.** São 1.838, nenhum motor as lê, e vencem entre 08 e 20/01/2027 (decisão 6).
- **A cópia dos livros está no limite.** Tem 92 MB, e acima de 95 MB não vai mais ao GitHub. O sistema continua funcionando, porque a refaz pelos eventos, mas a partida fica mais lenta.
- **Duas conversas corrigem o mesmo sistema.** Entre 25 e 27/12, a validação diária consertou por conta própria defeitos que esta revisão já tinha consertado. Convém uma só por vez mexer no código.
- **Duas leis nunca foram conferidas** desde 22/10: resoluções CNAS 14/2014 e 182/2025.
- **Dois pares repetidos continuam separados:** Data Privacy Brasil e Neoenergia. São a mesma oportunidade em dois livros.

## 5. O que é desnecessário

| Item | Tamanho | O que fazer |
|---|---|---|
| Tabela de recibos e outras 9 tabelas que são gravadas e ninguém lê | 103 MB só a de recibos | Parar de gravar |
| 13 bibliotecas instaladas que nenhum código usa | 282 MB | Retirar da instalação |
| Memória das «etapas concluídas» | 163 MB, ficaria em 80 | Deixar de indexar |
| Cerca de 20 funções que nenhum código chama | pequeno | Apagar |
| 47 grupos de fontes que leem a mesma página todo dia (118 fontes) | tempo de leitura | Ler uma vez e repartir |
| 173 endereços sem mapa do site, conferidos todo dia | 27 min por dia | Conferir uma vez por semana |
| Sete definições diferentes de «contínuo» no código | n/a | Unificar numa só |
| Mais de metade dos modelos de consulta fracos do Espião (9 de 16) | 948 missões | Trocar pelos que rendem |

Nenhum destes itens foi retirado, porque vários tocam regras suas.

## 6. Decisões que dependem de você

**1. Levar o ramo à produção?**
A) Sim, agora. B) Sim, em dia e hora que você marcar. C) Ainda não.
*Recomendo B, num horário calmo:* a primeira passagem muda cerca de 1.700 livros de uma vez.

**2. O texto das páginas lidas (não é livro, nem certidão, nem endereço) pode voltar a sair do banco 2 horas depois de lido, como a R35 manda?**
A) Só o que ninguém mais lê. B) Tudo, depois que o Farol guardar os critérios. C) Deixar.
*Recomendo A.* Com C, esse texto dobra em cerca de seis semanas.

**3. Alarmes de carga na Sala:**
A) Deixar. B) Cor de operação, e só vira falha quando um motor é adiado por mais de 6 horas. C) Mostrador próprio.
*Recomendo B.*

**4. Catálogo dentro de outros livros.** Das 256 oportunidades do catálogo, 89 estão dentro de outros livros.
A) Deixar. B) Separar só as de programas diferentes. C) Separar todas.
*Recomendo B.*

**5. Livro sem dados que nunca foi ao Claude pode sair pela regra automática (R27), ou só o Claude tira (R39)?**
Hoje sai: 807 em outubro, 1.011 em novembro, cerca de 360 em dezembro.
*Recomendo que só o Claude tire quando houver sinal de prazo aberto.*

**6. Lições do Claude no Chrome:**
A) Virar uma lista de trabalho por motor. B) Deixar vencer. C) Acabar com esse registro.
*Recomendo A, e antes de 08/01.*

**7. Consultas fracas do Espião:**
A) Deixar. B) Trocar 9 modelos. C) Trocar 19.
*Recomendo B:* pela medição, cerca de 33 livros a mais.

**8. Os cinco motores sem resultado:**
A) Manter como busca diária. B) Passar a vigia, com leitura mais leve, sem sair do sistema.
*Recomendo B.*

**9. Credenciamento de catadores de outros estados.** São 14 órgãos com inscrição aberta entre 2027 e 2035 (Defensoria do Paraná, TST, tribunais e outros), tirados por um defeito antigo.
A) Farol. B) Arquivo. C) Fora.
*Recomendo C, se a associação não atua com catadores nesses estados.*

**10. Prefeitura do interior de outro estado que o Claude leu.** Em 04/11 você mandou guardar no arquivo; em 10/11, a R52 manda sair. O sistema segue a R52. **Confirma?** Também convém alinhar o texto da R27, da R30 e da R52 sobre o Farol.

**11. Página de «resultado» com selo:** 12 livros saíram do arquivo por isso. Ficam ou saem?
*Recomendo que fiquem:* provam que o edital existiu e ajudam a prever o próximo.

**12. Programas permanentes sem edital aberto** (13 livros): vão ao Farol só com a página do órgão?
*Recomendo que não,* até haver janela aberta.

**13. Quatro livros do Farol são ouro só porque a Esfera ou o Órgão foi dispensado.** Perdem o ouro até serem lidos de novo?
*Recomendo que sim.*

**14. Achados de 23 a 26/11 que só existem no banco da produção** (461): exportar uma vez para o histórico?
*Recomendo que sim.* Numa reconstrução, 62 livros perderiam todos.

**15. Regra quebrada deve parar o ciclo inteiro ou só avisar?** Hoje para, como está no CLAUDE.md.
*Recomendo manter.*

**16. Recompensa do Espião (R48):** pela família da missão (11% de êxito) ou só pela missão exata (6%)?
*Recomendo manter pela família.*

**17. Livro com o prazo certificado, ou com a fonte dizendo que está aberto, conta como tendo «dados para o selo» (R27).** Já está feito assim no ramo. **Confirma?**

**18. Livros do Farol para você olhar:** UPA Guanabara (contrato com organização social de saúde), um edital só para institutos de ciência do Paraná (`L-6d1efa554b4dbf5b`), a PNAB de Jataí com itens de outros assuntos (`op-7d7c4125dcc0`) e duas páginas que parecem listas de blog (`L-d8eb38c5ccea9088`, `L-e1ba224ea72e45da`).

## 7. Oportunidades abertas que merecem a sua atenção

Datas lidas pelo sistema: **confira no edital antes de agir.**

| Oportunidade | Prazo | Observação |
|---|---|---|
| Central de Intérpretes de Libras, Goiânia (002/2026) | 13/01/2027 | Estava escondida em outro livro |
| Acolhimento de idosos, Goiânia (001/2026) | 15/01/2027 | Estava escondida em outro livro |
| Alto Horizonte (001/2026): centro de acolhimento animal | 20/01/2027 | Estava no livro de outra cidade. Na análise externa, e com o órgão ainda lido errado |
| Ocupação do Centro Cultural UFG, Goiânia (Seacult 03 e 04/2026) | 08/01/2027 | No Farol. Para grupos e artistas, pessoa física ou jurídica |
| Labora, Fundo Brasil: trabalhadores informais | 05/02/2027 | No Farol |
| Paraíba, Secties (0002/2026): ciência e inovação | 24/03/2027 | Contínuo |
| Senador Canedo, Fundo Municipal de Assistência Social | 10/05/2027 | No Farol. Exige inscrição no conselho municipal |
| Ambev Brasilidades 2027 | 31/08/2027 | Na análise externa |
| Lei Rouanet | reabre em 01/02/2027 | Tinha sido excluída por erro |
| Patrocínio permanente do BNDES | contínuo | Tinha sido excluído por erro |
| Receita Federal: doação de mercadorias e cessão de bens | contínuo | Tinha sido excluída por erro |
| Credenciamento da Semad-GO (01/2025): sociobiodiversidade do Cerrado | contínuo | Volta ao Farol. Só para associações e cooperativas com sede em Goiás |
| Computadores para Inclusão | contínuo | Tinha sido excluída por erro |
| Biblioteca Comunitária é Cultura Viva | contínuo | No Farol |
| Fundo Brasil, apoio emergencial a defensores de direitos humanos | contínuo | Volta ao Farol |

## 8. Correções do que eu disse antes

- **Voltam 13 editais ao arquivo por arquivo próprio, e não 19.** A conferência final mostrou que três tinham o prazo de outro edital e três já têm livro vivo.
- **«67 editais reais recusados em dois meses» estava inflado:** eram quatro programas.
- **Livros excluídos com o prazo comprovado:** são 490, e não 493.
- **Cristalina 001/2026** já encerrou, em 20/11/2026. Eu a citei como aberta.
- **PSA Cerrado em Pé** é só para donos de imóvel rural.
- **Finep dos catadores:** o Claude leu e arquivou, porque é só para empresas.
- **Labora e Ambev 2027** nunca estiveram perdidas.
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
| Extremamente otimista | CTO, produtos de IA | «Com as lições do Chrome virando tarefa por motor, o Eldorado passa a se corrigir sozinho. Nenhum concorrente de captação faz isso.» |

**Decisão do neutro.** As correções devem ir à produção, porque o sistema atual perde oportunidade todos os dias. O risco apontado pelo primeiro conselheiro é real, e por isso valem estas condições:

1. **Antes:** guardar cópia dos dois bancos e anotar o ponto de retorno do código.
2. **Hora:** horário calmo, sem outra conversa mexendo no sistema.
3. **Limites na primeira passagem:** o Farol deve ficar perto de 184, e nenhum evento pode ser recusado. Se o Farol cair abaixo de 173, volta-se ao código anterior.
4. **Nas 24 horas seguintes:** conferir 10 livros que voltaram e 10 que saíram.
5. **Todo mês:** medir de novo o acerto do leitor de prazos nos 157 editais. Abaixo de 120 acertos, investigar.
6. **Um por vez:** só uma conversa altera o código em cada período.

## 10. Como foi conferido, e os limites

- **Bateria inteira de testes:** todos os testes passaram.
- **Bateria com o calendário 45 dias à frente:** {BATERIA45}
- **Portão das regras com os bancos reais:** {PORTAO}
- **Ensaio com os dados de hoje:** quatro passagens seguidas da linha do Cartório. Na primeira mudam cerca de 1.700 livros; na quarta, só 7: o sistema assenta e não fica indo e voltando. Voltam 448 livros da exclusão, 18 deles abertos, e saem 169. Dos que saem, só 4 têm prazo aberto: três concursos públicos de emprego e um chamamento de Salgueiro/PE. Nenhum livro do catálogo sai.
- **Site gerado inteiro com esses dados:** todas as seções abrem, sem erro de script nem valor quebrado.
- **Conferência final:** seis revisores independentes tentaram quebrar o código e acharam 13 defeitos, todos confirmados por outros dois e corrigidos.

**Não foi conferido:**
- a coleta ao vivo dos sites, porque a rede deste ambiente não alcança a maioria deles;
- o funcionamento no GitHub Actions da produção, que só se vê depois da implantação;
- cada edital aberto um a um no site do órgão, trabalho que é do Claude no Chrome.

**Pequenas perdas aceitas de propósito:** três prazos corretos, de editais já encerrados, deixaram de ser lidos sozinhos e ficam sem data até o Claude ler.
