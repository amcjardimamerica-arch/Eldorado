# Relatório dos motores do Eldorado — 31/12/2026

Análise de cada um dos 54 motores e dos 2 pilotos, com os dados da produção de 31/12/2026 às 5h05 (Brasília). O que mudou à tarde está dito onde importa. Oito analistas leram o código e o banco. Um nono refez as contas, com a tarefa de derrubar o que estivesse errado, e corrigiu quase todos os números de acerto para baixo.

Nada foi conferido ao vivo na internet. As correções estão no ramo de trabalho e **ainda não estão no site**.

## 1. O resumo

1. **Os motores leem, mas trazem pouco que presta.** Quase todos rodam todo dia sem cair. Nos que mais trazem livros, o acerto fica entre 0% e 6%.
2. **O maior freio está depois dos motores.** O Claude no Chrome ficou parado de 22/12 até hoje. Hoje, em outra conversa, ele leu 90 livros: 8 bons, 7 encerrados, 38 para o arquivo e 37 descartados. Dos 475 que estavam na fila de manhã, restam 386: 19 têm prazo registrado até 15/01, e 248 não têm prazo nenhum.
3. **A verificação do edital é parcial.** Dos 2.999 livros criados em dezembro, 99% tiveram algum texto lido, mas só 12% têm a origem oficial confirmada. Quando a origem é confirmada, o resultado muda: 42 dos 43 livros que o Claude deu por válidos estão nesse grupo.
4. **O aprendizado dos motores não fecha.** Há 2.931 lições guardadas e nenhuma foi usada. Só viraram filtro as que alguém escreveu à mão.
5. **A luz verde mede movimento, não resultado.** Motores que trazem quase só ruído estão verdes. Alguns dos mais certeiros estão em âmbar.
6. **Os arquivos sem a finalidade atingida são 41, mas têm só 12 causas.** Os outros 29 herdaram a cor. A explicação está na seção 4.

### Quem mais contribui

- **Espião:** 51 livros do Farol, 45 achados primeiro por ele. É também quem mais traz ruído.
- **CapitaAI:** 25 livros do Farol, 19 achados primeiro por ele.
- **AltEditais:** 16 livros do Farol, 11 achados primeiro por ele.
- **Os mais certeiros:** Vagas Terceiro Setor (6 em 9), Observatório do Terceiro Setor (9 em 33) e Rede Filantropia (7 em 57). Trazem pouco e bem.

### Quem não funciona

- **Prosas:** nenhum achado aceito desde 09/11. A lista pública responde «a página não existe» desde 31/12, mas já não rendia antes.
- **MPT-GO:** a lista voltou vazia desde 21/12, e 30 editais diferentes estão num livro só, já excluído.
- **Bússola Social:** nenhum livro bom na história; as fontes precisam ser trocadas.
- **Editais Culturais (.com) e i3s (Instituto Terceiro Setor):** o robô não consegue ler. O primeiro depende do Claude, e o segundo espera um passo seu.
- **Editais de Cultura:** fora do ar e em pausa desde 24/12.

Os dois defeitos pedem consertos opostos. **Quem traz lixo** precisa de filtro: Diário Oficial da União, diários municipais, portal do Governo de Goiás. **Quem chega tarde** precisa ler antes: em Fundações Nacionais, 44% dos livros eram editais reais, mas quase todos já encerrados.

## 2. O que corrigi agora, a partir desta análise

Cada item tem um teste que falha se o defeito voltar. Todos esperam a implantação.

| Defeito | O que muda |
|---|---|
| AltEditais e CapitaAI mostram o link oficial, e o sistema o jogava fora se não fosse PDF | O link rotulado como oficial é seguido. Outro divulgador, página inicial e o próprio site continuam recusados |
| Transferegov usava o número do ministério no lugar do número do programa, e vários programas viravam um só | Usa o número do programa. Falta conferir com o arquivo real |
| Prazos como «31/01/27», «05.01.2027», em inglês ou em espanhol eram ignorados, e o edital era barrado | São reconhecidos. «Até 31 de janeiro», sem o ano, só vale se a notícia tiver data |
| Ao completar um livro de Diário Oficial, o sistema abria a edição inteira e podia pegar o prazo de outra cidade | Lê só o ato do livro. Na dúvida, não lê |
| A figura de um anúncio ou um PDF do menu da Câmara passava por edital oficial | São recusados |
| O Interceptador não usava o órgão já certificado para reconhecer o site oficial (437 livros ativos nessa situação) | Usa, com exigência maior: o texto tem de falar do mesmo edital |
| Seis divulgadores fora da lista dos que só republicam | Entraram na lista |

**O que estas correções não fazem:** não refazem os livros antigos. Os prazos já gravados a partir da página errada continuam lá até uma nova leitura.


## 3. O quadro dos 56 (54 motores e 2 pilotos)

«Acerto» é a parte dos livros já decididos que virou oportunidade aproveitável, com a mesma conta para todos. É uma régua dura: o edital verdadeiro que chegou encerrado conta como erro.

- **Funciona mas não cumpre a finalidade:** 19
- **Funciona com ruído:** 18
- **Funciona e rende pouco:** 7
- **Não funciona:** 6
- **Cumpre o papel de vigia:** 4
- **Funciona bem:** 2

| Nº | Motor | Papel | Situação | Verifica o edital? | Aprende? | Acerto |
|---|---|---|---|---|---|---|
| 1 | Diário Oficial de Goiânia | busca | funciona e rende pouco | em parte | não | 2,2% (1 em 46) |
| 2 | Diários Municipais de Goiás | busca | funciona mas não cumpre a finalidade | em parte | em parte | 0% (0 em 143) |
| 3 | Diário Oficial de Goiás | busca | funciona com ruído | em parte | em parte | 3,7% (4 em 107) |
| 4 | Diário Oficial da União | busca | funciona com ruído | em parte | em parte | 1,6% (3 em 185) |
| 5 | Câmara de Goiânia | acompanhamento | funciona mas não cumpre a finalidade | não | em parte | não se mede |
| 6 | Assembleia Legislativa de Goiás | acompanhamento | funciona com ruído | não se aplica | em parte | não se mede |
| 7 | Congresso Nacional | acompanhamento | funciona com ruído | não se aplica | em parte | não se mede |
| 8 | Tribunal de Justiça de Goiás | busca | funciona mas não cumpre a finalidade | em parte | em parte | 6,6% (7 em 106) |
| 11 | MP-GO | busca | funciona com ruído | em parte | sim | 2,4% (1 em 42) |
| 12 | MPT-GO | busca | não funciona | não | não | não vale: 30 editais contam como um livro |
| 13 | MPF e MPU | busca | funciona mas não cumpre a finalidade | em parte | em parte | 4,2% (3 em 71) |
| 14 | TCM-GO | vigia | funciona mas não cumpre a finalidade | não se aplica | não | não se mede |
| 15 | TCE-GO | vigia | funciona mas não cumpre a finalidade | não se aplica | não | não se mede |
| 16 | TCU | vigia | funciona mas não cumpre a finalidade | não se aplica | não | não se mede |
| 17 | Prefeitura de Goiânia | busca | funciona e rende pouco | em parte | não | 2,2% (1 em 45) |
| 19 | Prefeituras de Goiás | busca | funciona com ruído | em parte | em parte | 4,4% (12 em 275) |
| 20 | Governo de Goiás | busca | funciona com ruído | em parte | em parte | 2,1% (8 em 386) |
| 21 | Governo Federal | busca | funciona com ruído | em parte | em parte | 4,3% (8 em 185) |
| 22 | Transferegov | busca | funciona mas não cumpre a finalidade | não | em parte | 0,3% (3 em 1.014) |
| 25 | Bancos Públicos | busca | funciona mas não cumpre a finalidade | em parte | não | 6,5% (3 em 46) |
| 26 | Leis de Incentivo | acompanhamento | funciona mas não cumpre a finalidade | em parte | em parte | não se mede |
| 27 | Institutos Empresariais | busca | funciona com ruído | em parte | em parte | 5,2% (8 em 155) |
| 28 | Fundações Nacionais | busca | funciona com ruído | em parte | em parte | 5,4% (11 em 203) |
| 29 | Fundações Internacionais | busca | funciona com ruído | em parte | em parte | 7,6% (9 em 119) |
| 30 | GIFE | busca | funciona e rende pouco | em parte | em parte | 2,2% (2 em 93) |
| 31 | ABCR | busca | funciona com ruído | em parte | em parte | 6,0% (5 em 83) |
| 32 | Observatório do Terceiro Setor | busca | funciona bem | em parte | em parte | 27,3% (9 em 33) |
| 33 | Rede Filantropia | busca | funciona com ruído | em parte | não | 12,3% (7 em 57) |
| 34 | IDIS | vigia | cumpre o papel de vigia | em parte | sim | não se mede |
| 35 | CapitaAI | busca | funciona com ruído | em parte | em parte | 5,5% (48 em 869) |
| 36 | Prosas | busca | não funciona | em parte | não | 3,4% (1 em 29) |
| 37 | Editais do Brasil | busca | funciona mas não cumpre a finalidade | em parte | em parte | 2,0% (1 em 50) |
| 38 | Bússola Social | busca | não funciona | não | em parte | 0% (0 em 4) |
| 39 | Mapas Culturais | busca | funciona e rende pouco | em parte | em parte | 11,1% (1 em 9) |
| 40 | Farol Cultural | busca | funciona mas não cumpre a finalidade | em parte | em parte | 1,5% (5 em 335) |
| 41 | Editais Culturais | vigia | cumpre o papel de vigia | não | sim | não se mede |
| 44 | Capta | lido pelo Claude | funciona e rende pouco | em parte | não | não se mede |
| 45 | AltEditais | busca | funciona com ruído | em parte | em parte | 4,6% (54 em 1.174) |
| 46 | Licitário | lido pelo Claude | funciona com ruído | em parte | não | não se mede |
| 47 | EditalONG | vigia | cumpre o papel de vigia | não | não | não se mede |
| 48 | Escola Aberta do 3º Setor | busca | funciona e rende pouco | em parte | em parte | 12% (3 em 25) |
| 49 | Vagas Terceiro Setor | busca | funciona bem | em parte | não | 66,7% (6 em 9) |
| 50 | i3s (Instituto Terceiro Setor) | lido pelo Claude | não funciona | não | em parte | não se mede |
| 51 | Plataforma Conjunta | lido pelo Claude | funciona e rende pouco | em parte | em parte | não se mede |
| 52 | RIT | vigia | cumpre o papel de vigia | não | não | não se mede |
| 53 | Radar de Editais | lido pelo Claude | funciona mas não cumpre a finalidade | não | não | não se mede |
| 54 | Utarget | lido pelo Claude | funciona mas não cumpre a finalidade | não | não | não se mede |
| 55 | Êxitos | lido pelo Claude | funciona mas não cumpre a finalidade | não | não | não se mede |
| 56 | Mapa das OSC | busca | funciona mas não cumpre a finalidade | em parte | em parte | 3,3% (1 em 30) |
| 57 | Agente Cultural | lido pelo Claude | funciona mas não cumpre a finalidade | em parte | em parte | não se mede |
| 58 | Radar de Editais Culturais | busca | funciona com ruído | sim | em parte | 6,5% (5 em 77) |
| 59 | Editais de Cultura | pausa | não funciona | não | não | não se mede |
| 60 | Editais Culturais (.com) | lido pelo Claude | não funciona | não | não | não se mede |
| 61 | FundingCalls | lido pelo Claude | funciona mas não cumpre a finalidade | não | não | não se mede |
| — | Piloto Espião | busca na internet | funciona com ruído | em parte | em parte | 1,7% (65 em 3.911) |
| — | Piloto Interceptador | completa os livros | funciona mas não cumpre a finalidade | em parte | em parte | não se mede |

## 4. Por que há arquivos sem a finalidade atingida no mapa

Medição de 31/12, 12:56 (Brasília): 329 arquivos, 287 verdes e **41 em âmbar**. Todos rodam, e nenhum está vermelho.

**O motivo:** pela regra R45, um arquivo só fica verde se **todos** os que o usam cumprem a finalidade. Doze motores acenderam por conta própria. Os outros 29 arquivos são ferramentas comuns a todos os motores (leitor de PDF, buscador, segurança) e herdaram a cor. **Nenhuma dessas 29 tem defeito medido.**

### Os 12 com causa própria

| Motor | Por que acendeu | Diagnóstico |
|---|---|---|
| Prosas | fonte com erro e 37 dias sem novidade | **Defeito real.** O endereço da lista pública precisa ser refeito |
| Transferegov | 28 dias sem novidade | Rendia pouco. O número errado do programa, corrigido agora, é a causa provável |
| Bússola Social | 22 dias | Rende pouco: as fontes não servem |
| Bancos Públicos | 19 dias | Rende pouco: os sites do BNDES e da Caixa não abrem bem para o robô |
| Mapas Culturais | 20 dias | Rende pouco. Três fontes de Goiás já foram corrigidas no ramo |
| Vagas Terceiro Setor | 15 dias | Fim de ano. Olhar de novo por volta de 11/01 |
| Observatório do Terceiro Setor | 14 dias | Fim de ano. Olhar de novo por volta de 11/01 |
| Radar de Editais Culturais | 11 dias | Fim de ano. Olhar de novo por volta de 11/01 |
| GIFE | 14 dias | Normal: já ficou 16 dias em silêncio |
| ABCR | 8 dias | Normal: já ficou 16 dias em silêncio |
| Institutos Empresariais | 7 dias | Normal: já ficou 11 dias em silêncio |
| Diário Oficial de Goiânia | 7 dias | No limite. Não dá para afirmar se é recesso ou falha da busca |

### Os 29 que herdaram a cor

- **O motor genérico:** `motores/canal/motor.py` e `motores/canal/periodo.py`.
- **Descoberta (11):** `__init__`, `arquivos_web`, `cadeia`, `dados_abertos`, `estrutura_site`, `fonte_oficial`, `mapa_original`, `metabusca`, `pistas`, `subpaginas`, `vigilancia`.
- **Leitura (14):** `__init__`, `atos`, `audio`, `compactado`, `documento`, `enriquecer`, `expurgo`, `leitores`, `normalizar`, `ocr`, `pagina`, `pdf`, `planilha`, `universal`.
- **Outros:** `base/nucleo/seguranca.py` e `motores/acesso/arquivo_web.py`.

### O que há de errado no próprio mapa

1. **A cor herdada não informa mais.** O motor genérico está em âmbar há 57 dias seguidos, desde 05/11, porque sempre há algum dos 54 motores em silêncio.
2. **Treze arquivos estão verdes e, pela regra, deveriam estar em âmbar.** O programa pinta o arquivo antes de conhecer a cor de todos os usuários. Corrigir isso cumpre a R45, mas leva o âmbar a cerca de 67 arquivos. A contagem é de um analista só.
3. **O relógio de 7 dias não conhece recesso nem o ritmo de cada site.**
4. **O relógio zera com qualquer entrega, mesmo recusada em seguida.** Farol Cultural e Fundações Internacionais estão verdes por isso.
5. **A luz não mede acerto.** O MP-GO está verde com 0 acerto em 39, e o Vagas Terceiro Setor está em âmbar com o melhor acerto de todos.

Não mudei nenhuma dessas cores: são regras suas. As opções estão na seção 7.

## 5. O aprendizado

- **Motores de busca: o ciclo está aberto.** A lição só vira regra depois de usada três vezes com resultado, e nenhuma parte do sistema marca o uso. As 1.838 lições do Claude vencem entre 08 e 20/01/2027. O texto delas continua guardado nos arquivos dos vereditos.
- **As 158 lições «permanentes» vieram todas do sistema antigo, em 22/10.** Nenhuma nasceu do Eldorado atual.
- **A leitura das listas pelo Claude começou hoje.** Capta, Conjunta, Agente Cultural, Editais Culturais (.com) e FundingCalls foram lidas pela primeira vez. As duas do Licitário não, porque o Chrome desconectou.
- **O veredito do Claude não volta ao motor.** Para o motor, o livro que passou na porta foi um sucesso, mesmo que o Claude o descarte depois.
- **O que foi escrito à mão funciona.** Os filtros do ramo barrariam 163 dos 796 livros descartados pelo Claude e nenhum dos 47 válidos que deu para testar.
- **Os pilotos aprendem melhor.** O Espião dá mais peso às buscas que rendem e aposentou 91 consultas. O Interceptador muda a ordem das tentativas pelo resultado.
- **O que o Claude mais aponta:** fora do território (652), edição antiga (568), página que não é edital (555) e link que não é o oficial (419). O Espião, o AltEditais e o CapitaAI somam 81% das lições.

**Como fechar o ciclo sem o sistema mudar regra sozinho:** a lição entra no nome do motor certo; as iguais viram uma proposta; a proposta é testada contra os livros já decididos; e você recebe a lista pronta para aprovar ou recusar.


## 6. Ficha de cada motor

Cada ficha traz o que funciona, a finalidade, o ruído, se o motor verifica o edital, o que aprendeu e a melhoria que mais rende. Quando o texto e o quadro da seção 3 derem números diferentes, vale o quadro, que usa a mesma conta para todos. As fichas retratam o sistema na manhã de 31/12, antes da leitura feita pelo Claude à tarde.

Os códigos do ruído são estes: **R1** ato depois do edital (resultado, contrato); **R2** compra ou credenciamento de prestador; **R3** fora do território; **R4** edição antiga; **R5** página que não é edital; **R6** dado de outro ato; **R7** nome do site no lugar do órgão; **R8** link que não é o oficial.


### Diários oficiais

#### 1 · Diário Oficial de Goiânia

**Funciona e rende pouco.** Papel: busca. Acerto: 2,2% (1 em 46).

- **Funciona?** Funciona por uma fonte só: a lista oficial dos PDFs do Diário de Goiânia, com 112 achados na história e 20 em dezembro, lida quase sempre no mesmo dia ou no seguinte. As piores: o Querido Diário secou (último achado em 19/12 e só repetia a lista oficial); quatro páginas vêm sempre sem mudança (página oficial, legislação, Portal Expresso e subpáginas); o mapa do site da Prefeitura trouxe 14 notícias velhas em 15 achados. Os achados mais recentes são da edição de 23/12.
- **Cumpre a finalidade?** Este é o motor mais importante para uma associação de Goiânia, e ainda rende pouco. Nenhum dos 25 livros julgados foi confirmado; 5 eram reais, mas encerrados. Há um livro no Farol sem veredito, o da UPA Guanabara, que escondia dois chamamentos de interesse: Central de Libras (até 13/01/2027) e idosos (até 15/01/2027). Ou seja, o motor achou, e a união dos livros escondeu. A luz está amarela, e nesse caso ela é honesta.
- **Ruído:** Ruído médio. Exemplos: Clube de Benefícios do Servidor (Chamamento 034/2026 Semad), que virou dois livros; contrato de estágio de saúde (COAPES); Resolução 90 do Conselho de Assistência Social; e notícias de 2020 e 2021, como Lei Aldir Blanc e Educador Nota 10. Dos 163 atos recortados do Diário, 42 ficaram com título cortado, como «CHAMAMENTO PÚBLICO:».
- **Verifica os editais?** Em parte, com um defeito sério. Comprova em média 5,3 dos 12 itens, e o prazo em só 17%, a pior marca do grupo. Quando o sistema relê o livro, abre o Diário inteiro em vez do ato. Isso aconteceu em 12 livros de Goiânia. Assim, o contrato COAPES e a Resolução 90 receberam o mesmo prazo «16/12/2026», que é de outro ato da edição. Só 14 de 48 livros têm link oficial.
- **Aprendizado:** Não virou filtro. Os dois pedidos do Claude continuam sem efeito: barrar o Clube de Benefícios e tratar título e corpo como um ato só.
- **Já corrigido antes, à espera da implantação:** Libras e idosos voltam a ter livro próprio, separados do livro da UPA. No Diário, o documento passa a ser o ato, e não a edição, na hora de unir livros. A releitura do Diário inteiro não está corrigida.
- **Corrigido agora, à espera da implantação:** a releitura lê só o ato do livro; se não tiver certeza de que é o mesmo ato, não lê nada.
- **O que mais rendia, e já foi feito em parte agora:** Fazer a releitura usar só o ato, nunca o Diário inteiro (primeiro achado do grupo). Depois, consertar o recorte dos atos, para o título cortado não virar um livro separado. O conserto do recorte vale também para o motor dos diários municipais.

#### 2 · Diários Municipais de Goiás

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 0% (0 em 143).

- **Funciona?** Lê e entrega muito: 143 achados em dezembro, o último em 31/12. Quase tudo vem de uma fonte, o Diário da AGM (217 achados, 122 em dezembro). As piores: Querido Diário por termo (245 falhas em 260 leituras, depende do computador local); Diário de Aparecida (nada desde 07/11); DOFEM, Senador Canedo e a pesquisa da AGM, sempre sem mudança; Diário da FGM, vazio; e o mapa do site, que dá erro de leitura. São 14 fontes lidas sem nenhum achado.
- **Cumpre a finalidade?** Não cumpre. De 73 livros julgados, nenhum foi confirmado, e só 3 eram reais, já encerrados. Mesmo assim a luz fica verde, porque ela mede leitura: a nota na Sala é 27,0, com 2 acertos e 108 erros. O material bom existe, como o chamamento 001/2026 de Alto Horizonte, até 20/01/2027. Ele se perde no recorte e na releitura.
- **Ruído:** O maior do grupo. O Diário da AGM traz sobretudo o depois do edital: resultado, habilitação, contrato e termo assinado. Um único resultado da Aldir Blanc de Águas Lindas virou cerca de 11 livros, um por inscrito («PREMIO-00076»). Outros: contratos de Montividiu do Norte e Palmeiras, rescisão em Nerópolis e quiosques de Inhumas. Dos 250 atos recortados, 73 têm título cortado, como «PRÊMIO CULTURA VIVA)».
- **Verifica os editais?** Em parte, e às vezes com dado errado. A releitura abre o Diário inteiro, com dezenas de cidades, e pega prazo de outro município. Isso atingiu 49 livros do Diário da AGM. Exemplos: o credenciamento de saúde de Nova Roma ficou com o prazo do chamamento de Alto Horizonte (20/01/2027); o edital de Alexânia ficou com 10/12, e o certo era 14/12; o de Rubiataba ficou com um prazo de cotação de preços. Comprova em média 5,0 dos 12 itens, com prazo em 27%.
- **Aprendizado:** Em parte. Os vetos de habilitação, de código de inscrito e de «termo de fomento que entre si celebram» viraram filtro. Repassei os achados antigos pela regra de hoje: 63 dos 103 achados de livros descartados já seriam barrados. Não entraram o veto à retificação de cronograma e o de lista tríplice. O veto também só olha o título: como o título vem cortado, «PRÊMIO CULTURA VIVA)» passou em 22/12, embora o texto diga «resultado final».
- **Já corrigido antes, à espera da implantação:** Alto Horizonte e Cristalina ganham livro próprio. O leitor de prazos melhorou, e a página de outra chamada deixa de fornecer prazo em parte dos casos. O relatório trata o órgão errado de Alto Horizonte como algo que o Claude corrige; a causa, a releitura do Diário inteiro, não foi corrigida.
- **Corrigido agora, à espera da implantação:** a releitura lê só o ato do livro; se não tiver certeza de que é o mesmo ato, não lê nada.
- **O que mais rendia, e já foi feito em parte agora:** Fazer a releitura usar só o ato recortado, e refazer as certidões dos livros atingidos. É o conserto que mais devolve confiança a este motor. Em seguida, aplicar o veto ao começo do texto do ato, e não só ao título.

#### 3 · Diário Oficial de Goiás

**Funciona com ruído.** Papel: busca. Acerto: 3,7% (4 em 107).

- **Funciona?** Funciona, mas por uma fonte só: «edições de ontem», com 61 achados, 33 deles em dezembro. As piores fontes: «edições de hoje» não rende desde 23/11, porque roda de madrugada, antes de a edição sair; a busca de texto completo e os atos do Ministério Público nunca acharam nada em 52 leituras; os atos legislativos não geraram livro. Houve 19 falhas em 67 downloads de edições. Nenhum bloqueio em dezembro.
- **Cumpre a finalidade?** Cumpre em parte. De 60 livros julgados, 4 foram confirmados e outros 6 eram reais, mas encerrados. A luz verde mostra que a leitura funciona, não que acha oportunidade: nota 36,8 na Sala, com 6 acertos e 81 erros.
- **Ruído:** Muito ruído, de dois tipos. O primeiro é credenciamento de saúde e compra: Israelândia e Itapirapuã (saúde), Cezarina (merenda), Vila Propício (barracas), Hidrolândia (regularização de imóveis). O segundo é notícia do portal goias.gov.br/governo: 34 achados, 34 excluídos, como «Secult recebe Prêmio Diamante» e «SGG conquista três prêmios». Também entrou uma promoção de servidores (Semad 08/2026).
- **Verifica os editais?** Em parte. Comprova em média 6,6 dos 12 itens, uma das melhores marcas do grupo: território em 97%, valor em 39%, requisitos em 35% e prazo em 30%. O ponto fraco é o link: só 19 de 112 livros têm link oficial, embora o ato publicado no Diário do Estado já seja o documento oficial.
- **Aprendizado:** Em parte. O veto à compra de merenda virou filtro em 20/12. Os dois pedidos do Claude para barrar credenciamento de prestadores de saúde não estão na configuração, e em 29/12 ainda entraram casos desse tipo. O pedido de gravar o próprio ato como link oficial também não foi atendido.
- **Já corrigido antes, à espera da implantação:** A busca de texto completo pedia o texto literal «{termo}» e agora pede a palavra; falta conferir ao vivo. Os atos legislativos e os do Ministério Público passam a ler a edição da véspera. Dois avisos na mesma página não se confundem mais.
- **Corrigido agora, à espera da implantação:** a releitura lê só o ato do livro; se não tiver certeza de que é o mesmo ato, não lê nada.
- **O que mais rendia, e já foi feito em parte agora:** Barrar o credenciamento de prestadores de saúde pelo texto da página, e não só pelo título. Cuidado com Marzagão (Fundo de Assistência Social, 31/12): pode ser de assistência social e deve ser lido antes. Depois, trocar o foco da fonte goias.gov.br/governo, que o motor estadual já lê.

#### 4 · Diário Oficial da União

**Funciona com ruído.** Papel: busca. Acerto: 1,6% (3 em 185).

- **Funciona?** Funciona. Lê o Diário Oficial da União e entrega: 97 achados em dezembro, o último em 31/12. As piores fontes são a «busca por termo» (143 falhas em 172 leituras) e a «Leitura do Jornal» (157 falhas em 281). As duas falham muito, mas são as que mais entregaram na história (192 e 328 achados). Nunca acharam nada o mapa do site, a base mensal e a busca avançada. O INLABS veio sem mudança em 46 de 52 leituras. Houve 306 bloqueios em dezembro, com 6 a 10 por dia entre 20 e 23/12 e nenhum desde 24/12.
- **Cumpre a finalidade?** Cumpre em parte. A finalidade é achar chamamento federal para associações. De cerca de 65 livros já julgados, 4 foram confirmados e outros 5 eram reais, mas já encerrados. A luz verde da Sala mede se ele leu, não se acertou: a nota dele na Sala é 34,4, com 5 acertos e 156 erros.
- **Ruído:** Muito ruído. Entram portarias, leis e resoluções que só citam «chamamento», «prêmio» ou «termo de fomento» no meio do texto. Exemplos de 23 a 31/12: Portarias SE/MinC 334, 335 e 336 (nomeiam servidores para acompanhar um termo já assinado), Lei 15.606 (prêmio às jogadoras da Seleção), Resolução CREF16/RN 117 e dez retificações seguidas da Secadi/MEC. Entram também credenciamento de saúde, compra de alimentos e avisos de prefeituras de outros estados (SP, CE, RS, PB, TO). Chamamentos bons que ele trouxe: Funarte 8/2026 e o dos catadores da Receita (SRRF09, até 31/10/2027, hoje excluído, assunto da decisão 9 do relatório).
- **Verifica os editais?** Em parte. O motor lê o texto da matéria, mas comprova pouco: em média 5,2 dos 12 itens por livro, com prazo em 24%, valor em 23% e requisitos em 19%. Só 29 dos 197 livros têm link oficial gravado, embora o próprio Diário da União seja a publicação oficial. Pior: 12 livros foram descartados porque a página do Diário não abria para o Claude (10 em 14/11 e 2 em 12/12), julgados só pelo título. Não dá para afirmar que algum deles era bom, mas o motor tinha o texto e ele não chegou a quem julgou.
- **Aprendizado:** Em parte. Viraram filtro os vetos de ata, sessão do plenário, criação de comissão e seleção de peritos. O pedido de 10/12 de vetar também portaria sem palavras de fomento só foi aplicado à ata. O veto para designação só pega «designar membros»; por isso «designar os servidores» ainda passa.
- **Já corrigido antes, à espera da implantação:** As 18 edições perdidas entre 26/11 e 21/12 entram numa fila e são lidas aos poucos. O limite de documentos por leitura subiu de 40 para 120.
- **O que mais rende agora:** Barrar pelo tipo do ato: portaria, lei, resolução e decreto só entram se o título trouxer chamamento, edital ou seleção. Junto disso, entregar ao Claude o texto da matéria que o motor já leu, para nenhum livro ser julgado só pelo título.


### Legislativo

#### 5 · Câmara de Goiânia

**Funciona mas não cumpre a finalidade.** Papel: acompanhamento. Acerto: não se mede.

- **Funciona?** Lê 13 fontes por dia, sem erro declarado: 112 execuções em dezembro. Mas a fonte mais importante para a associação é cega. A consulta dos projetos de utilidade pública (SUAP), onde estaria o PL 288/2026, foi lida 52 vezes e nunca trouxe um item. Outras fontes da Câmara falharam muito no passado: a busca (85 de 221), as chamadas públicas (73 de 119) e o processo legislativo (71 de 117). Hoje elas voltaram.
- **Cumpre a finalidade?** Não cumpre a promessa principal, que é vigiar a utilidade pública da associação. A consulta da Câmara não traz nada. A vigia do Diário Oficial passou ao motor do Diário de Goiânia. Lá, os 8 avisos desde 09/11 foram barrados como «ato legislativo», e aviso barrado naquele motor é apagado. Ninguém os vê. A luz verde não é honesta neste ponto.
- **Ruído:** Dos 32 livros, 30 foram expurgados. O maior foco foram os atos do Diário Oficial: 87 achados foram parar em livro expurgado. Exemplos: «Extrato do 1º termo aditivo», «Termo de retificação», «Portaria 763». Houve só uma oportunidade real, o 4º edital participativo de emendas da vereadora Aava Santiago, com R$ 2,5 milhões para projetos em Goiânia. O Claude o confirmou aberto em 01/11, um dia antes do fim.
- **Verifica os editais?** Falha grave no caso que importava. Em vez da notícia do edital, o sistema leu o PDF «presidentes da Câmara», que está no menu do site, e o gravou como link oficial. Isso aconteceu nos 4 achados do motor que ganharam link oficial pelo menu. O Claude teve de achar a página certa.
- **Aprendizado:** Em parte. Despachos e portarias foram barrados pelo título. O pedido do Claude para não usar os arquivos do menu institucional não virou regra. A lição do edital da vereadora também se perdeu: como o motor hoje só acompanha, o 5º edital participativo não viraria livro.
- **Já corrigido antes, à espera da implantação:** No ramo, a consulta geral da Câmara que abria vazia e passava por «sem mudança» foi tratada. Os três pontos da melhoria não estão no ramo.
- **Corrigido agora, à espera da implantação:** o PDF do menu da Câmara não é mais aceito como edital.
- **O que mais rendia, e já foi feito em parte agora:** Fazer com que o edital participativo de emendas dos vereadores volte a abrir livro. É dinheiro para projetos em Goiânia, e o motor já provou que o encontra. Junto com isso, consertar a consulta do SUAP e proibir o menu institucional como link oficial.

#### 6 · Assembleia Legislativa de Goiás

**Funciona com ruído.** Papel: acompanhamento. Acerto: não se mede.

- **Funciona?** Funciona em parte. Em dezembro fez 94 execuções, nenhuma com erro, e lê 14 fontes por dia. O que rende de verdade é a legislação da Casa Civil: 29 achados, com as leis de utilidade pública do Estado. A consulta de projetos da própria Assembleia (ALEGO Digital) é cega: em 52 leituras nunca trouxe um item, e isso não aparece como falha. A página de dados abertos e o Sistema de Emendas não mudaram em 51 das 52 ou 53 leituras.
- **Cumpre a finalidade?** Cumpre metade. Acompanha as leis já sancionadas. Não acompanha os projetos de lei em andamento, que são o que o nome promete. A luz verde diz que leu; não avisa que a fonte dos projetos nunca devolveu nada.
- **Ruído:** Dos 37 livros que abriu antes de virar «só acompanha», 34 foram expurgados, 2 estão no arquivo e 1 está no Farol. Os dois que o Claude validou são formas permanentes de emenda, não editais. O do Farol é do catálogo e veio de uma pesquisa focada, não da leitura do dia. Exemplos de lixo: «Novembro Negro com banda marcial», a página da Comissão de Tributação e uma notícia de 2020 sobre voluntários. O maior foco foi o mapa do site goias.gov.br/institucional, com 18 livros expurgados. Desde 24/12 não abre livro, e o ruído ficou só na lista de leis.
- **Verifica os editais?** Quase não se aplica, porque lei não é edital. O link das leis é o oficial, o PDF da Casa Civil. Mas o título diz só «Declara de utilidade pública a entidade que especifica», sem o nome da entidade. A lista não diz quem ganhou o título.
- **Aprendizado:** Em parte. Viraram filtro: concurso público, nomeação, bolsa de estudo, Probem e eventos como o Novembro Negro. Não virou: barrar as notícias dos gabinetes dos deputados, que o Claude pediu.
- **Já corrigido antes, à espera da implantação:** No geral, a página que abre vazia deixou de contar como «sem mudança» no ramo. A consulta cega da ALEGO Digital é outro caso (responde sem nenhum item), e não achei conserto próprio para ela.
- **O que mais rende agora:** Consertar a consulta dos projetos de lei da ALEGO, ou fazer com que ela apareça como falha enquanto não trouxer nada. Depois, pôr o nome da entidade no título das leis de utilidade pública, lido no próprio PDF.

#### 7 · Congresso Nacional

**Funciona com ruído.** Papel: acompanhamento. Acerto: não se mede.

- **Funciona?** Lê bem: 20 fontes por dia, 133 execuções em dezembro e nenhuma fonte que só falhe. As consultas da Câmara dos Deputados aparecem «sem item» muitas vezes. Isso é natural, pois pedem só o que andou de ontem para hoje, e já trouxeram 23 achados. Sem achado nenhum: o painel do Tesouro e o painel de emendas do TCU, parados em 51 de 52 leituras.
- **Cumpre a finalidade?** Cumpre como acompanhamento. Pegou o prazo das emendas ao Orçamento de 2027: a prorrogação, em 20/11, e o encerramento. Mas o aviso «encerra hoje», de 24/11, só foi registrado em 25/11, um dia depois. A luz verde é honesta quanto à leitura.
- **Ruído:** Nenhum dos 125 livros foi oportunidade: 118 expurgados e 7 no arquivo. Exemplos: 32 achados de cartilhas de emendas dos ministérios, «agendamento de doação de sangue», «Nota Paraná» e a notícia do ajuste fiscal de R$ 1 trilhão. Desde 24/12 não abre livro, salvo pelas duas fontes do prazo das emendas. O ruído continua na lista de leis: notícias como «Vai à sanção prazo maior de proteção a novas variedades de plantas» aparecem como lei «em tramitação».
- **Verifica os editais?** Não se aplica: não há edital. Os projetos de lei têm o link oficial da Câmara e do Senado. Houve erro de leitura: o prazo para senadores apresentarem emendas foi lido como prazo de inscrição, no PL 6287/2026.
- **Aprendizado:** Em parte. Projeto de lei que começa pela sigla («PL 6900/2026») já é reconhecido como ato legislativo, inclusive no portão geral. Não viraram filtro os pedidos do Claude contra «promulga», «ajuste fiscal» e «emenda constitucional», nem a regra de ignorar o prazo dos senadores.
- **Já corrigido antes, à espera da implantação:** O endereço «loa/{hoje+365}» gravado cru como link e o reconhecimento da sigla PL já aparecem corrigidos no código do ramo.
- **O que mais rende agora:** Limpar a lista de leis: só entra o que é projeto, lei ou prazo de emenda ligado ao terceiro setor. E tirar da busca geral as palavras largas demais, como «prazo», «fundo» e «destina».


### Judiciário

#### 8 · Tribunal de Justiça de Goiás

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 6,6% (7 em 106).

- **Funciona?** O motor roda (139 vezes em dezembro, sem erro), mas as fontes próprias do Tribunal não abrem. Notícias falhou 277 vezes em 277. Diário da Justiça, 271 em 271. Editais publicados, 269 em 270. O site recusa a leitura automática. Quase tudo o que ele entrega vem de duas buscas gerais na internet.
- **Cumpre a finalidade?** Não cumpre a principal. Ele deveria trazer editais de penas pecuniárias do TJ de Goiás. Dos 4 livros dele no Farol, nenhum é do Tribunal: são da Secretaria de Desenvolvimento Social, do Ministério Público Federal e do Ministério Público estadual. Só um foi achado por ele primeiro. A luz verde não é honesta sobre isso.
- **Ruído:** De 87 livros decididos, 7 eram bons (8%); 19 eram reais, mas encerrados. Exemplos de lixo: dicionários de inglês (Cambridge, Linguee), editais de Mato Grosso, Minas e Amazonas. Em 25/12 a página de editais abriu uma única vez e entregou 25 papéis antigos de concurso público; 8 deles estão agora na fila do Claude, gastando análise à toa.
- **Verifica os editais?** Em parte. Nos 43 livros guardados, provou objeto em 37, prazo em 32, requisitos em 30 e valor em 22. O link oficial existe em só 11. O órgão sai errado muitas vezes: sem informação, ele escreve 'Tribunal de Justiça de Goiás' até em edital de Senador Canedo ou de Mato Grosso. Há também livros misturados: o edital de Caldas Novas recebeu dados de um edital de cultura de Itajá.
- **Aprendizado:** Em parte. O Claude deu 5 lições em 30 dias. O conserto dos links quebrados entrou no ramo. Os vetos a obra já financiada e o filtro por comarca não entraram.
- **Já corrigido antes, à espera da implantação:** Os links quebrados da busca (/go/v1/) são recusados na origem. Os papéis de concurso, as páginas estrangeiras, o órgão errado e a mistura de livros não estão corrigidos.
- **O que mais rende agora:** Colocar as páginas do Tribunal (editais e notícias) na leitura do Claude no Chrome, que consegue abrir o site. Enquanto isso, barrar os papéis de concurso pelo endereço, e não só pelo título.


### Ministério Público

#### 11 · MP-GO

**Funciona com ruído.** Papel: busca. Acerto: 2,4% (1 em 42).

- **Funciona?** Sim. Rodou 106 vezes em dezembro sem erro e leu 189 fontes. A pior é a de notícias, com 29 falhas em 76 leituras.
- **Cumpre a finalidade?** Cumpre em parte. O alvo principal está no Farol: o cadastro permanente de entidades do COMPOR (Edital 01/2026). Mas foram outros motores que o acharam primeiro, em 10/11; este só chegou a ele em 25/12. O texto da finalidade está velho: fala do edital de 2024 e do Diário do Estado, que saiu da configuração. A luz verde é generosa: a última 'novidade' foi um organograma.
- **Ruído:** De 40 livros decididos, 1 era bom (2,5%). Quase todo o lixo veio das notícias: condenações, operações policiais, posses, carne clandestina. O título vem sujo, com data e categoria grudadas ('18/12/202619h23Operação...').
- **Verifica os editais?** Fraco. O link oficial às vezes aponta para uma resolução de 2024 que nada tem a ver com a notícia; o mesmo arquivo apareceu em 5 notícias diferentes. No cadastro COMPOR, o sistema deu como provado um valor de R$ 28.563,26, mas o Claude diz que não há valor fixo.
- **Aprendizado:** Sim. É o melhor exemplo do grupo: o lixo das notícias virou filtro em 20/12 e 24/12. Depois disso só passaram duas páginas, ambas do próprio COMPOR.
- **Já corrigido antes, à espera da implantação:** Não achamos no ramo conserto específico para o link oficial errado nem para o título sujo. O filtro das notícias já estava na configuração desde 24/12.
- **O que mais rende agora:** Desligar a opção de seguir o primeiro documento da página como oficial na fonte de notícias, para acabar com o link errado. E atualizar o texto da finalidade: vigiar o cadastro COMPOR e avisar quando mudar. O passo que resta é da titular: inscrever a associação no cadastro.

#### 12 · MPT-GO

**Não funciona.** Papel: busca. Acerto: não vale: 30 editais contam como um livro.

- **Funciona?** Não, na parte que importa. A fonte central é a lista de editais do Ministério Público do Trabalho em Goiás, com prazo de cerca de 5 dias. Ela entregou 30 editais em 23 a 25/10 e nada depois. Desde 21/12 a lista chega vazia. O sistema nacional de destinações falhou 200 vezes em 215.
- **Cumpre a finalidade?** Não cumpre, e a luz verde engana. Há um defeito escondido mais grave que a lista vazia. Os 30 editais, todos diferentes, foram parar em um único livro, porque o sistema apaga o número do edital ao comparar. O Claude descartou esse livro em 02/11. Agora qualquer edital novo da lista é tratado como repetido do livro descartado e não volta a nascer. É provável que, mesmo com a lista de volta, nenhum chegue ao Farol.
- **Ruído:** O ruído é pequeno: 12 livros decididos, 1 bom (8%). O bom é um cadastro nacional permanente, vindo das notícias, não um edital da lista. O lixo são notícias de destinação já feita (o hangar em Goiânia) e páginas fixas como 'Entidades Assistenciais'.
- **Verifica os editais?** Não. Os editais da lista são arquivos para baixar, e o Claude tratou alguns como inacessíveis. Como caíram todos no mesmo livro, nenhum foi conferido por si: prazo, bem e valor se perderam.
- **Aprendizado:** Não aprendeu. Não há lição registrada nos últimos 30 dias, e o descarte de um edital passou a valer, sem querer, para todos os outros.
- **Já corrigido antes, à espera da implantação:** A leitura da lista vazia está corrigida no ramo, segundo os relatórios, e falta conferir ao vivo. O número do edital fora da identidade NÃO está corrigido e não aparece nos relatórios. Sem isso, o primeiro conserto não adianta.
- **O que mais rende agora:** Fazer o número do edital contar na identidade do livro para esta lista. Depois, reabrir os editais perdidos e criar um teste com dois editais da lista, que deve gerar dois livros.

#### 13 · MPF e MPU

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 4,2% (3 em 71).

- **Funciona?** Roda (110 vezes em dezembro, 286 leituras, sem erro), mas pode estar cego no principal. As duas páginas do Ministério Público Federal em Goiás, 'bens para doação' e notícias, chegam sem texto e contam como 'sem mudança' (123 de 129 e 128 de 129). O banco de projetos do Conselho Nacional do MP falhou 62 vezes em 100.
- **Cumpre a finalidade?** Não cumpre. Nenhum livro dele está no Farol. O cadastro permanente do MPF em Goiás, que é o alvo dele, está lá, mas quem trouxe foi o motor do Judiciário. A finalidade ainda promete o fundo de direitos difusos (que mudou de motor em 09/11), o MP Militar e o MP do Trabalho, sem fonte para eles. A luz verde não é honesta.
- **Ruído:** De 68 livros decididos, 3 eram bons (4%), nenhum aproveitável em Goiás. O lixo: seleção de estagiários em São Paulo, notícia da Operação Dysnomia no Distrito Federal, e nove editais internos do MPF para escolher procuradores, que parecem chamamento, mas não são.
- **Verifica os editais?** Fraco. Média de 2,8 itens provados por livro. Prazo saiu em 6 dos 71 livros e valor em 8. O link oficial existe em 17. Um manual técnico de construção foi tomado como o edital de uma notícia policial.
- **Aprendizado:** Em parte. O filtro que barra unidades de outros estados entrou em 24/12. Faltam o veto aos editais internos de procuradores e o limite na fonte do Distrito Federal, que o Claude já descreveu com as palavras exatas.
- **Já corrigido antes, à espera da implantação:** A página que abre sem texto passa a aparecer como falha; não confirmamos se estas duas estão na lista das 22. O conserto mostra o problema, mas não traz o conteúdo.
- **O que mais rende agora:** Consertar a leitura das duas páginas de Goiás, que são a razão de existir do motor. Se o motor não conseguir, passar as duas para a leitura do Claude no Chrome.


### Tribunais de Contas

#### 14 · TCM-GO

**Funciona mas não cumpre a finalidade.** Papel: vigia. Acerto: não se mede.

- **Funciona?** Funciona aos soluços. As páginas do portal, da comunicação e das normas falharam em 49 de 89 leituras cada uma. De 25 a 27/12 não leu nenhuma fonte. Hoje lê 4 de 5. A página «acesso à informação» falhou em 56 de 95 e está parada, à espera do computador local.
- **Cumpre a finalidade?** Não cumpre. O papel é avisar normas e cursos de prestação de contas. Os filtros vieram do Judiciário e fazem o contrário: barram a palavra «curso» e não procuram «instrução normativa» nem «prestação de contas». A luz verde não é honesta frente a isso.
- **Ruído:** Os 7 livros foram expurgados. Quase todos eram seleção de professores e mentores da Escola de Contas, que é vaga para pessoa física: «Mentores PCM 2026», «Seleção de Instrutores — Turma 11». Também houve um «Resultado de Chamada Pública».
- **Verifica os editais?** Leu bem o que leu: em média 7,7 dos 12 itens certificados, com 6 de 7 links oficiais. Só que nenhum era edital de apoio.
- **Aprendizado:** Não. Quatro vereditos disseram «vaga de instrutor, pessoa física», e nenhum filtro contra isso foi criado.
- **Já corrigido antes, à espera da implantação:** Sim, em parte. No ramo, o pedido de um mapa do site que não existe já não marca o portal do TCM-GO como «só pelo computador local». Isso explicava semanas sem leitura. Os filtros continuam errados.
- **O que mais rende agora:** Trocar os filtros pelos de norma e curso para entidades, e barrar a seleção de instrutores e mentores. Assim o aviso útil aparece e o lixo conhecido sai.

#### 15 · TCE-GO

**Funciona mas não cumpre a finalidade.** Papel: vigia. Acerto: não se mede.

- **Funciona?** Lê as 5 fontes todo dia. O endereço antigo da prestação de contas falhou em 121 de 138 leituras e foi trocado em 23/12. Desde então não há fonte que só falhe.
- **Cumpre a finalidade?** Não cumpre, embora a luz esteja verde. O papel é avisar quando muda uma norma de prestação de contas. Mas as palavras que ele procura vieram do motor do Judiciário: edital, seleção, projetos, destinação, cadastro. Testei títulos de exemplo: «Instrução Normativa sobre prestação de contas de parcerias» não passa. Ele não veria a novidade que existe para avisar.
- **Ruído:** Um único achado em toda a vida: «Assinatura gratuita do Diário Eletrônico», descartado pelo Claude. Não há ruído, mas também não há sinal.
- **Verifica os editais?** Não se aplica: tribunal de contas não publica edital de apoio.
- **Aprendizado:** Não. O único veredito terminou em «sem mudança no filtro».
- **Já corrigido antes, à espera da implantação:** O endereço do portal e a página de publicações oficiais foram trocados em 23/12, já em produção. As palavras procuradas não foram corrigidas.
- **O que mais rende agora:** Trocar as palavras procuradas por palavras de norma: instrução normativa, resolução normativa, prestação de contas, tomada de contas, termo de fomento, termo de colaboração, parceria, OSC, 13.019 e emendas.

#### 16 · TCU

**Funciona mas não cumpre a finalidade.** Papel: vigia. Acerto: não se mede.

- **Funciona?** Lê as 6 fontes todo dia, sem nenhuma falha: 90 execuções em dezembro. Só a página de notícias trouxe algo em dezembro. As de pesquisa e de dados abertos ficaram iguais em 50 ou 51 de 52 leituras.
- **Cumpre a finalidade?** Não cumpre bem. Deveria avisar mudanças nas regras de transferências, emendas e parcerias com entidades. O que trouxe foi «Ministro toma posse como presidente», «reforma tributária em concessões» e «loterias no esporte». Os filtros são os do Judiciário e deixam passar pela palavra errada.
- **Ruído:** Os 5 livros foram expurgados: todos notícia ou página do próprio tribunal. Desde 24/12 não abre livro.
- **Verifica os editais?** Não se aplica: o TCU não publica edital de apoio.
- **Aprendizado:** Não. O Claude não deu veredito sobre nenhum livro deste motor, e nada mudou nos filtros.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor. O conserto geral da página sem texto, no ramo, pode ajudar nas páginas de pesquisa.
- **O que mais rende agora:** Trocar as palavras procuradas pelas de norma e emenda, e guardar o aviso. O achado de 29/12, sobre contas do Fundeb, foi registrado e apagado na passagem seguinte, sem chegar a tela nenhuma.


### Executivo municipal

#### 17 · Prefeitura de Goiânia

**Funciona e rende pouco.** Papel: busca. Acerto: 2,2% (1 em 45).

- **Funciona?** Funciona, mas rende pouco: 3.079 leituras e 11 achados em dezembro, com 93 bloqueios. Das 94 fontes, 87 nunca acharam nada; as páginas de conselhos e secretarias vêm quase sempre sem mudança. A pior é justamente a mais útil: «SMS Goiânia, editais de chamamento público», com 222 falhas em 228 leituras. Ela depende do computador local, parado para essa fonte desde 29/10. O mapa do site da Saúde cobre parte disso. O Procon falhou 30 vezes em 77.
- **Cumpre a finalidade?** Não cumpre bem. O único confirmado foi o edital Seds 001/2026, que é do Estado, não da Prefeitura. Nenhuma oportunidade própria da Prefeitura foi confirmada. O edital da Aldir Blanc 002/2026 de Goiânia (05/03 a 06/04) foi achado já encerrado, e os chamamentos de Libras e dos idosos vieram pelo Diário Oficial. A luz verde engana: a nota é 39,2, com 3 acertos e 29 erros.
- **Ruído:** O ruído vem da busca aberta na internet, que responde por 30 achados, 21 deles excluídos. Ela traz coisa que não é de Goiânia: Teatro Espanca, CAU de São Paulo, CREA do Paraná, Teatro do Incêndio (SP), Instagram do TCU e concurso do IFG. Também entraram o Termo de Fomento 019/2023, já assinado, e o credenciamento de laboratório 003/2026.
- **Verifica os editais?** Em parte. Comprova em média 5,9 dos 12 itens: valor em 50%, requisitos em 41% e prazo em 33%. Só 15 de 46 livros têm link oficial. Os demais apontam para a página achada na busca, que muitas vezes não é a do órgão.
- **Aprendizado:** Quase nada virou filtro. O pedido de vetar «Termo de Fomento nº», «Termo de Colaboração» e «Extrato», e os endereços de editais de anos antigos, não entrou por inteiro: só «extrato» está vetado. A palavra «termo de fomento» segue como isca. Pela regra de hoje, 16 dos 17 achados de livros descartados ainda entrariam.
- **Já corrigido antes, à espera da implantação:** A busca do site lida como página saiu, porque outra rota já faz a mesma busca (45 leituras, nenhum achado). Uma secretaria com nome repetido contava como já lida; agora tem nome próprio.
- **O que mais rende agora:** Prender a busca aberta a Goiânia: só aceitar o que estiver no site da Prefeitura ou citar Goiânia no título ou no órgão. Junto disso, barrar o termo já assinado e com número.

#### 19 · Prefeituras de Goiás

**Funciona com ruído.** Papel: busca. Acerto: 4,4% (12 em 275).

- **Funciona?** Funciona, com muito esforço para pouco resultado: 16.550 leituras em dezembro para 31 achados. São 688 fontes configuradas e, no histórico de 872, 770 nunca acharam nada. A leitura bate no limite de 20 minutos quase todo dia. As piores fontes: transparência de Anápolis (368 falhas em 368), emendas de Luziânia (365 em 365), transparência de Formosa (364 em 364), parcerias de Luziânia (345 em 345), secretaria de trânsito de Goiás (207 em 219) e chamamento de Luziânia (155 em 193). Dependem do computador local 13 fontes.
- **Cumpre a finalidade?** É o que mais cumpre a finalidade no grupo: 15 confirmados em 160 julgados, e 38 reais quando se contam os encerrados. Trouxe os quatro editais da Aldir Blanc de Quirinópolis, Santo Antônio do Descoberto, Catalão, Itapuranga e itens que hoje estão no Farol. A fraqueza é o tempo: quase todos já encerraram. A luz verde não mostra as fontes mortas nem os dias sem achado (6 dos últimos 12).
- **Ruído:** Ruído alto, porém o menor do grupo. Entram eleição de conselho do Fundeb (Uruaçu, Campo Limpo), expositores de Natal (Goianira), lotes industriais (Bom Jesus), voluntários, escolha de diretores e atas de conselho de 2021. Há também herança de outros estados: 22 livros fora do território.
- **Verifica os editais?** Em parte, e é o melhor do grupo: média de 6,8 dos 12 itens, com objeto em 68%, requisitos em 49% e prazo em 44%. Tem link oficial em 174 dos 280 livros, em geral o site da própria prefeitura.
- **Aprendizado:** Em parte. O veto às imagens de propaganda do site virou filtro. O veto a «voluntários» sem organização social não entrou, e conselho do Fundeb ainda passa (17/12 e 19/12). Pela regra de hoje, 115 dos 160 achados de livros descartados ainda entrariam.
- **Já corrigido antes, à espera da implantação:** Quando a leitura passava do tempo, o achado se perdia; isso foi corrigido. Parte das rotas mortas saiu e buscas foram trocadas.
- **Corrigido agora, à espera da implantação:** a figura do anúncio não é mais aceita como edital.
- **O que mais rendia, e já foi feito em parte agora:** Mudar a ordem da leitura: ler primeiro as cerca de 100 fontes que já renderam, para o limite de tempo nunca cortar as boas. Todas continuam lidas todo dia, como manda a regra R49. Ler as fontes mudas só uma vez por semana mudaria essa regra e depende de decisão da titular.


### Executivo estadual

#### 20 · Governo de Goiás

**Funciona com ruído.** Papel: busca. Acerto: 2,1% (8 em 386).

- **Funciona?** Funciona bem na leitura: 2.438 leituras em dezembro, 56 achados e nenhum bloqueio. Nenhuma fonte falha sempre; cada uma falha umas 9 vezes em 61, por espera do computador local. São 34 fontes sem nenhum achado. As que mais trouxeram lixo: Anater (113 excluídos em 119, já parou em outubro/novembro), mapa da Secult (106 em 109), Aldir Blanc (50 em 63) e Retomada (46 em 48).
- **Cumpre a finalidade?** Cumpre em parte, e é o que mais acerta em número: 26 acertos na Sala, contra 260 erros. Foram 13 confirmados em 209 julgados e 47 reais com os encerrados. Pôs no Farol o edital Seds 001/2026, a inclusão produtiva, o Cesto de Projetos da Semad e a compensação ambiental. A luz verde mostra que ele lê, mas não mostra os 260 erros.
- **Ruído:** Muito ruído, e fácil de tirar: o motor aceita notícia que tenha «prêmio», «inscrição» ou «prorroga» no título. Só em dezembro entraram mais de sete notícias do mesmo Prêmio de Compliance (Agehab, Semad, Emater, Secult, Economia, Fapeg, SGG). Entraram ainda «baixa de inscrição pessoa jurídica», a reabertura do autódromo, o concurso da Assembleia e um pedido de deputado sobre bolsas.
- **Verifica os editais?** Em parte, e é o pior do grupo: média de 4,1 dos 12 itens, com prazo em 22%, requisitos em 25% e valor em 31%. Como muita coisa é notícia, não há edital para ler. Têm link oficial 97 dos 390 livros.
- **Aprendizado:** Em parte. Viraram filtro o plano de aplicação, a permissão de uso, o pregão, a página de edital encerrado e a rota da Polícia Penal. Não entrou o que o Claude pediu em três fichas: barrar «compliance», «conquista», «selo» e «recebe prêmio». O motor de Goiânia já tem «conquista» e «recebe prêmio»; basta copiar. Pela regra de hoje, 255 dos 312 achados de livros descartados ainda entrariam.
- **Já corrigido antes, à espera da implantação:** Dos consertos gerais do ramo, valem para ele o ruído na porta, o título genérico e o leitor de prazos. Não encontrei mudança na configuração própria deste motor, e os vetos de premiação continuam faltando.
- **O que mais rende agora:** Acrescentar os vetos de premiação recebida pelo próprio governo e exigir contexto para as palavras soltas «prêmio», «inscrição» e «prorroga». É uma mudança pequena e tira a maior parte do lixo de dezembro.


### Executivo federal

#### 21 · Governo Federal

**Funciona com ruído.** Papel: busca. Acerto: 4,3% (8 em 185).

- **Funciona?** Sim, funciona. Em dezembro rodou 182 vezes sem erro e leu 1.307 fontes. Nenhuma das 45 fontes falha sempre. O problema são as fontes que abrem e nunca trazem nada: as duas do CNPq, o Portal CultBR e o mapa do site gov.br, que falhou 22 vezes em 72 leituras e sempre volta sem item. As duas fontes do Ministério da Cultura apontam para o mesmo endereço, que chega sem texto.
- **Cumpre a finalidade?** Cumpre em parte. Ele acha editais federais reais (Funarte, Anater, MinC), mas quase todos já estavam encerrados ou fora do perfil. O único livro dele no Farol é um mecanismo permanente de emenda federal para esporte, não um edital, e outros motores chegaram a ele antes. A luz verde diz só que ele lê e entrega; não diz que acerta.
- **Ruído:** De 155 livros decididos, 8 eram bons (5%). Contando os reais já encerrados, 18%. O lixo mais comum: contratação de assistência técnica da Anater (57 de 85 achados descartados), eleições e vagas de conselhos no Ministério dos Direitos Humanos (34 de 39) e a busca aberta na internet. Essa busca trouxe 31 achados e nenhum aberto: prefeituras de Serro-MG, Sertão-RS e Sengés-PR, posts do Instagram e a prova do Instituto Rio Branco.
- **Verifica os editais?** Em parte. Nos 50 livros ainda guardados, provou o prazo em 43, o objeto em 44, o valor em 30 e os requisitos em 29. O link oficial só existe em 20 deles. Quando a fonte é a página do ministério, o link é oficial de verdade; quando vem da busca aberta, muitas vezes é divulgador ou outra prefeitura.
- **Aprendizado:** Em parte. A ampliação das pastas do gov.br em 24/12 funcionou: no dia seguinte vieram editais de cinco órgãos novos. Mas a lição do Claude de barrar 'edital de credenciamento' de prestadores não foi achada na configuração dele.
- **Já corrigido antes, à espera da implantação:** A página que abre sem texto passa a contar como falha visível (fontes cegas). O conserto não traz o conteúdo. A lista de fontes repetidas e a precisão da busca aberta continuam por fazer.
- **O que mais rende agora:** Trocar o foco da busca aberta: só endereços gov.br e só com duas palavras do assunto (por exemplo, chamamento + organização da sociedade civil). Na fonte da Anater, barrar contratação de assistência técnica.

#### 22 · Transferegov

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 0,3% (3 em 1.014).

- **Funciona?** Só em aparência. Rodou 148 vezes em dezembro sem erro e leu 270 fontes, mas entregou 5 achados. As três páginas do portal abrem vazias e são contadas como 'sem mudança' (51 de 52 leituras). A planilha de dados abertos, a fonte boa, falhou 108 vezes em 175; a causa principal foi corrigida em 08/11.
- **Cumpre a finalidade?** Não cumpre. A promessa é trazer programas federais abertos a associações. Desde o início a planilha entregou só 11 programas, e nenhum virou oportunidade. Achamos a causa provável: o motor usa o número do ministério no lugar do número do programa. Assim, depois do primeiro programa de um ministério, os outros parecem 'já entregues' e somem. A luz amarela é honesta.
- **Ruído:** O mais ruidoso do grupo: 4 livros bons em 1.013 decididos (0,4%). Quase tudo é passado: 879 livros em outubro, 134 em novembro e 1 em dezembro. Eram itens de menu dos sites dos ministérios (443 de Direitos Humanos, 395 de Desenvolvimento Social, 362 de Meio Ambiente). Esse ruído já foi cortado.
- **Verifica os editais?** Quase nada. O link leva ao sistema federal, que é oficial, mas o endereço usa o número errado do programa. O sistema também costuma exigir entrada com senha. Por isso o objeto e os requisitos não são lidos: em média, 0,3 item provado por livro.
- **Aprendizado:** O corte do ruído das páginas virou regra e funcionou. Ninguém tinha percebido o problema do número do programa.
- **Já corrigido antes, à espera da implantação:** As três páginas vazias viram falha visível, mas seguem sem dado. O corte da planilha em 6 MB já foi corrigido em 08/11. O número errado do programa NÃO está corrigido e não aparece nos relatórios. O relatório propõe que ele vire vigia: convém consertar o número antes de decidir.
- **Corrigido agora, à espera da implantação:** o motor usa o número do programa, e não o do ministério.
- **O que mais rendia, e já foi feito em parte agora:** Usar o número verdadeiro do programa na planilha. É uma correção pequena e pode destravar todos os programas que hoje somem. Depois, separar os programas em que a entidade já foi indicada por emenda, que não são abertos a todos.


### Sistema S e bancos públicos

#### 25 · Bancos Públicos

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 6,5% (3 em 46).

- **Funciona?** Lê muito e entrega quase nada. Em dezembro fez 106 execuções sem erro, leu 708 fontes, barrou 68.495 itens e aceitou 6. De 48 fontes, 30 nunca deram nada. As piores: OCB de Goiás, com 107 falhas em 133, e BNDES chamadas públicas, com 95 em 126.
- **Cumpre a finalidade?** Não cumpre hoje. Nenhum edital de banco com dinheiro para associação de Goiás chegou ao Farol. O único livro dele lá é a emenda federal para esporte, que não é de banco. Parte disso é natural: bancos abrem poucos editais por ano. A luz amarela é honesta.
- **Ruído:** De 46 livros decididos, 6 eram bons (13%). Mesmo os bons são quase todos programas permanentes, como o Fundo Socioambiental do BNDES, ou para outra região, como o Recaatingar. O lixo vem dos mapas dos sites: 'programa classe média', 'programa de vantagens Nordeste Mais', linhas de crédito para empresa e automobilismo.
- **Verifica os editais?** Em parte. Nos 9 livros ainda guardados, todos têm link oficial. Provou o prazo em 8, o objeto em 7, os requisitos em 6 e o valor em 5. Quando acha um edital de verdade, lê bem.
- **Aprendizado:** Não virou regra. O Claude ensinou a barrar linha de crédito e taxa de juros quando não há dinheiro sem devolução. Isso não está na configuração.
- **Já corrigido antes, à espera da implantação:** Fontes que abrem sem texto (Sest Senat) passam a aparecer como falha. O relatório já propõe que este motor vire vigia, o que combina com o que vimos. O corte da palavra 'programa' e o veto a crédito não estão feitos.
- **O que mais rende agora:** Tirar a palavra solta 'programa' dos termos aceitos nos mapas de site e barrar crédito e juros, salvo quando o texto disser 'não reembolsável'. E passar as chamadas do BNDES para a leitura do Claude, já que o motor não consegue abrir.


### Leis de incentivo fiscal

#### 26 · Leis de Incentivo

**Funciona mas não cumpre a finalidade.** Papel: acompanhamento. Acerto: não se mede.

- **Funciona?** Lê 24 fontes por dia, sem erro geral, mas com três sempre ou quase sempre fora do alcance: Portal do Incentivo — leis federais (302 falhas em 302), Portal do Incentivo — patrocinadores (33 em 33) e FIA Municipal da CNM (67 em 103). A lista nacional de empresas da Lei Rouanet (Salic) responde, mas nunca trouxe nada em 52 leituras.
- **Cumpre a finalidade?** Não cumpre a promessa de achar as empresas que usam leis de incentivo. Nenhuma das 22 fontes do motor grava empresa no cadastro. Quem faz isso é o motor dos institutos (361 empresas goianas da Rouanet e 499 do ICMS). O que este motor faz bem é vigiar a abertura do Pronon, do Pronas, do Goyazes e do Pró-Esporte. A luz verde esconde essa diferença.
- **Ruído:** Dos 130 livros, 115 foram expurgados. Quase tudo veio de uma só fonte: o mapa do site da Secretaria de Cultura, com 89 achados em livro expurgado. Eram notícias antigas: edital de OSCIP de 2013, Funarte de 2011, curso do Pronatec, imprensa do MotoGP. O motor do Governo de Goiás já lê esse mesmo mapa.
- **Verifica os editais?** Em parte. Nos mecanismos o documento é o oficial: Pronon 06/2026 e Pronas 07/2026, com valores, encerrados em 26/10. No conjunto é fraco: só 16 dos 130 livros têm link oficial, 12% têm prazo e 12% têm requisitos. Um edital de proteção de crianças ficou com uma instrução normativa de 2021 como link oficial.
- **Aprendizado:** Em parte. Viraram filtro notícias, cursos, vagas, eventos e a idade máxima de 180 dias. A lição sobre a Petrobras (patrocínio por escolha direta é contínuo) não aparece na configuração do motor.
- **Já corrigido antes, à espera da implantação:** O mapa inexistente do Portal do Incentivo (404 em 269 leituras) saiu em 23/12. No ramo, a Lei de Incentivo ao Esporte deixou de ser página cega.
- **O que mais rende agora:** Fazer o motor cumprir o nome: ler a lista nacional do Salic no formato certo e mandar as empresas para o cadastro. O motor dos institutos já tem o modelo pronto; basta copiar e tirar o recorte de Goiás.


### Editais de empresas privadas

#### 27 · Institutos Empresariais

**Funciona com ruído.** Papel: busca. Acerto: 5,2% (8 em 155); 32% contando os que chegaram encerrados.

- **Funciona?** Sim, com muitas fontes caladas. 166 execuções e 1.422 leituras em dezembro, com 281 bloqueios. Hoje 11 fontes estão presas, entre elas Alcoa (411 falhas em 411), Equatorial Goiás (405 em 407), Santander, Novartis, Zurich, Cargill e Fundação Volkswagen. Outras 63 nunca deram achado.
- **Cumpre a finalidade?** Cumpre em parte. Tem 5 livros no Farol, como o Impactarte e o Prêmio Shell (prazo 04/01/2027). Os 1.459 «achados» que aparecem quase todos são empresas do Salic e do ICMS, não editais. Editais foram 21 aceitos no mês e 9 livros. A luz amarela é justa.
- **Ruído:** Notícias de empresa da Shell, página inicial de instituto (Sicoob, Natura, Localiza) virando livro, edital de 2014 da Fundação Banco do Brasil, edital do conselho de química. A busca aberta gerou 89 livros e só 6 bons.
- **Verifica os editais?** Em parte. 80 de 158 livros têm link e 6,3 dos 12 itens têm prova. A notícia que leva ao Prosas ainda não é seguida até lá em todos os casos.
- **Aprendizado:** Em parte. São 19 lições em 30 dias. Algumas viraram veto («como criar», «exemplos de»). Faltam as mais repetidas: página inicial nunca vira livro, e edital antigo guardado em pasta nova não vale.
- **Já corrigido antes, à espera da implantação:** O relatório já lista 11 fontes deste motor para filtrar melhor na porta. A página vazia contada como lida já foi corrigida no ramo. Os vetos acima ainda não estão na configuração.
- **O que mais rende agora:** Nenhum livro pode ter como link a página inicial de um site. Junto, barrar notícia de empresa («completa N anos», «balanço», «imprensa») e corrigir endereços que mudaram, como o do Instituto Coca-Cola.


### Editais de fundações

#### 28 · Fundações Nacionais

**Funciona com ruído.** Papel: busca. Acerto: 5,4% (11 em 203); 44% contando os que chegaram encerrados.

- **Funciona?** Sim, com partes cegas. 150 execuções e 1.322 leituras em dezembro, com 193 bloqueios. Hoje 8 fontes estão presas esperando o computador local: CEPF Cerrado, CESE e o seu mapa, ChildFund, Fundo da CNBB, INAD (duas) e Max Fabiani.
- **Cumpre a finalidade?** Cumpre em parte. Só 2 livros estão no Farol em nome dele, mais o Edital Geral 2027 do Fundo Brasil, unido a outro. Perdeu o edital «Doar para Somar», do Instituto Max Fabiani (prazo 11/01/2027): a fonte está presa, e quem achou foi o Espião. A luz verde com nota 62 («excelente») não é honesta para 7% de acerto.
- **Ruído:** O maior foi o mapa do INAD: 97 livros, 53 encerrados e 38 descartes, com muitos editais de cultura só de Curitiba. Essa fonte já foi trocada em 27/12. A busca aberta ainda traz página do Instagram, concurso de diplomacia e leilão da ANEEL.
- **Verifica os editais?** Em parte. 92 de 206 livros têm link oficial, e 5,4 dos 12 itens têm prova. Defeito provado: o motor aceita uma imagem de propaganda como se fosse o edital.
- **Aprendizado:** Em parte. Há 21 lições registradas, a maioria sobre o INAD. Entraram o veto de imagem na chegada e o de página de lista do Funbio. Não entraram: ler «Encerrado» no INAD, vetar «só para moradores de outra cidade» e acompanhar o Pró-Memórias, as chamadas da CAIXA e as do Instituto Lojas Renner.
- **Já corrigido antes, à espera da implantação:** A fonte do INAD fora do ar já foi trocada em 27/12. O ramo corrige também a página boa recusada pela palavra «captcha» e o título com código. A imagem como oficial e o veto às próprias fontes continuam abertos.
- **Corrigido agora, à espera da implantação:** a figura do anúncio não é mais aceita como edital, e o prazo da página de divulgação continua valendo.
- **O que mais rendia, e já foi feito em parte agora:** Impedir que imagem conte como documento oficial. No teste com o código real, um edital aberto do Fundo Brasil foi recusado porque o motor trocou a página, que tinha o prazo, pela figura do anúncio. É provável que isso explique a falta do edital Territórios de Direitos (60 propostas de até R$ 100 mil, prazo 15/02/2027), que veio por outro motor em 23/12. A causa desse caso não dá para afirmar.

#### 29 · Fundações Internacionais

**Funciona com ruído.** Papel: busca. Acerto: 7,6% (9 em 119).

- **Funciona?** Sim, com muitas fontes caladas. Rodou em 29 dos 31 dias de dezembro: 158 execuções, 1.402 leituras, 267 bloqueios. Hoje 12 fontes estão presas. Alemanha falhou em 386 de 386 leituras no Rio e 385 de 385 em Recife; a Fundação Interamericana e a Avina também quase nunca abrem.
- **Cumpre a finalidade?** Cumpre em parte. Tem 5 livros no Farol, mas dois são do Fundo Brasil, que é brasileiro. Internacionais de fato são poucos: Oak, L'Oréal e Stavros Niarchos. A luz verde (nota 48) é generosa. 124 de 160 fontes nunca deram nada, mas cerca de 45 são de 25/12: é cedo para julgá-las.
- **Ruído:** Páginas institucionais em inglês: «our funding», lista de doações já feitas, fundos para o Caribe ou só para a Alemanha. A busca aberta gerou 62 livros e só 3 bons.
- **Verifica os editais?** Pouco. 44 de 120 livros têm link e só 2,8 dos 12 itens têm prova, o pior do grupo. O motor não entende prazo em inglês nem em espanhol: no teste, «applications close January 31, 2027» não foi lido como prazo.
- **Aprendizado:** Em parte. O ramo já começou a tratar edições antigas. Não viraram regra: barrar os consulados do Japão que não atendem Goiás e vigiar a página da Embaixada em Brasília; trocar a notícia do Fundo Brasil pelo próprio edital.
- **Já corrigido antes, à espera da implantação:** Edições antigas em chamadas internacionais: corrigido em parte no ramo, segundo o relatório. O prazo em inglês no portão do motor continua aberto.
- **Corrigido agora, à espera da implantação:** o prazo em inglês e em espanhol é reconhecido na porta de entrada.
- **O que mais rendia, e já foi feito em parte agora:** Ensinar o portão a ler prazo em inglês e espanhol. Hoje uma chamada estrangeira aberta é recusada por «não ter prazo». É o conserto que mais muda este motor.


### Sites de divulgação — terceiro setor

#### 30 · GIFE

**Funciona e rende pouco.** Papel: busca. Acerto: 2,2% (2 em 93).

- **Funciona?** Sim. Trabalhou todos os dias de dezembro (81 execuções, 310 leituras, nenhum erro). Mas em dezembro só trouxe 2 achados novos, e um deles era um evento pago. Várias fontes nunca deram nada: o painel de transparência (52 leituras), o GrantLab, o Mosaico e as suas subpáginas.
- **Cumpre a finalidade?** Cumpre pouco. O papel é achar editais do investimento social privado. A fonte principal, a seleção mensal de editais, foi lida 54 vezes e só trouxe itens na edição de novembro. O único livro no Farol é o Prêmio SIM à Igualdade Racial 2027, que a ABCR já tinha achado antes. A luz amarela da Sala (nota 30) é justa.
- **Ruído:** Quase tudo é notícia velha do acervo: 85 dos 93 livros vieram do mapa do site. Havia notícias de 2002 e de 2015, como o Prêmio Ethos de Jornalismo e o Prêmio Eco. Esse ruído já secou: foram 83 livros em outubro, 8 em novembro e 2 em dezembro. Sobra o evento lido como edital: o Congresso GIFE 2027.
- **Verifica os editais?** Em parte. Só 24 dos 93 livros têm link fora da notícia, e 18 deles apontam para outro divulgador, não para o financiador. Em média, só 3,2 dos 12 itens do livro têm prova.
- **Aprendizado:** A maior lição (barrar notícia velha) virou regra: 120 dias de idade e prazo obrigatório. Não viraram regra: barrar Congresso GIFE, seminário e webinar; seguir o link «Edital:» até o financiador.
- **Já corrigido antes, à espera da implantação:** Nada na configuração deste motor. O ramo melhora partes comuns: leitor de prazos, título da página, página vazia que contava como lida, endereço oficial achado pelo Claude.
- **O que mais rende agora:** Na seleção mensal, seguir cada item até o site de quem financia, e não parar na página da Capta ou da ABCR. Junto, barrar no título «Congresso GIFE», «seminário» e «webinar».

#### 31 · ABCR

**Funciona com ruído.** Papel: busca. Acerto: 6,0% (5 em 83); 31% contando os que chegaram encerrados.

- **Funciona?** Sim. Rodou todos os dias (111 execuções em dezembro, sem erro). Em dezembro trouxe 3 achados. A melhor fonte é a categoria Editais, lida pela API do site. A página /editais/ foi lida 52 vezes e nunca deu nada: ela repete a API.
- **Cumpre a finalidade?** Cumpre em parte. Chega cedo: foi o primeiro a achar 6 dos seus 7 livros bons, como o Prêmio Isabel Salgado e o Prêmio SIM, os dois no Farol. A luz amarela (nota 25) é justa para o volume, mas esconde esse mérito.
- **Ruído:** O mapa do site gerou 41 livros e nenhum válido: 32 descartes e 9 encerrados. Exemplos: alerta sobre título de capitalização, Semana do Investimento Social 2020, chamada da Cerbranorte só para Santa Catarina. Em dezembro ainda passou o Festival ABCR 2027, que é evento.
- **Verifica os editais?** Em parte. 44 de 85 livros têm link, e 33 apontam para a fonte de verdade. Em média 5,6 dos 12 itens têm prova. O edital de R$ 1 milhão do Fundo Brasil (prazo 03/03/2027) entrou sem link oficial.
- **Aprendizado:** Em parte. Os vetos de palestra, ingresso e festival foram postos. Não foram: completar com o ano da publicação o prazo sem ano, e procurar o site do prêmio citado na notícia.
- **Já corrigido antes, à espera da implantação:** Nada na configuração. O leitor de prazos do Cartório já foi melhorado no ramo, mas o portão do motor usa outra função, que não mudou.
- **Corrigido agora, à espera da implantação:** «até 31 de janeiro», sem o ano, vale quando a notícia tem data de publicação.
- **O que mais rendia, e já foi feito em parte agora:** Ler «inscrições até 31 de janeiro» com o ano da publicação da notícia. Hoje a notícia sem o ano escrito é barrada. Testei com o código real: uma notícia de 28/12/2026 com esse prazo foi recusada.

#### 32 · Observatório do Terceiro Setor

**Funciona bem.** Papel: busca. Acerto: 27,3% (9 em 33).

- **Funciona?** Sim. 92 execuções e 155 leituras em dezembro, sem erro. Todas as 5 fontes já deram algum resultado. A melhor é o canal de notícias (RSS): 111 leituras e 20 achados.
- **Cumpre a finalidade?** Cumpre. Foi o primeiro a achar 7 dos seus 10 livros bons, e 6 deles só ele achou. Dois estão no Farol: Isabel Salgado e L'Oréal. A luz amarela (nota 41) é injusta para menos: ele acerta mais que motores com luz verde.
- **Ruído:** Pouco. Páginas de seção («Cultura de Doação»), a página geral do Prosas, um videocast. Também chega edital de outro lugar: o da Casa Hacker é só para Campinas.
- **Verifica os editais?** Em boa parte. 26 de 35 livros têm link, e 17 apontam para a fonte. Em média 8,3 dos 12 itens têm prova, o melhor do grupo. O Prêmio L'Oréal ainda aponta para a própria notícia, e o regulamento é um arquivo no site da marca.
- **Aprendizado:** Em parte. Há duas lições registradas, ambas sobre achar o oficial no link «clique aqui». Nenhuma virou regra na configuração.
- **Já corrigido antes, à espera da implantação:** Nada na configuração. O ramo corrigiu parte das uniões de livros. Os dois livros do Isabel Salgado aparecem no Farol nos dados analisados; não dá para afirmar se o código novo vai uni-los.
- **Corrigido agora, à espera da implantação:** o link que o site rotula como oficial (ou «edital completo») passa a ser seguido, mesmo quando não é PDF.
- **O que mais rendia, e já foi feito em parte agora:** Gravar como oficial o destino do «clique aqui» ou «site do prêmio» no fim da notícia, quando levar a outro site. O regulamento em Word (.docx) também deve valer.

#### 33 · Rede Filantropia

**Funciona com ruído.** Papel: busca. Acerto: 12,3% (7 em 57).

- **Funciona?** Sim. 105 execuções em dezembro, sem erro, mas com 85 bloqueios em 170 leituras. Trouxe 6 livros novos no mês, 3 deles no Farol. A página inicial foi lida 115 vezes e nunca deu nada.
- **Cumpre a finalidade?** Cumpre. São 5 livros no Farol: L'Oréal, Amgen 2027, Isabel Salgado, Lojas Renner e Impactarte. A luz verde (nota 44) é aceitável pelo resultado de dezembro.
- **Ruído:** Entram anúncios de empresa e coisas para pessoa física: bolsa de médico em hematologia, Escola 42, chuva nos Emirados. Caso grave: «Cultura Inglesa abre edital», notícia de 19/10/2015, entrou em 29/12/2026. A página mostrava ao lado, em «conteúdo relacionado», o prazo de outro prêmio.
- **Verifica os editais?** Em parte, e melhor que a média: 26 de 57 livros têm link e 7,4 dos 12 itens têm prova. No Prêmio L'Oréal, o «link oficial» gravado é a notícia de outro divulgador.
- **Aprendizado:** Perdeu-se. As 5 lições do Claude não estão na configuração: usar o ano da notícia, seguir o link «AQUI», barrar «fellowship», «residência médica» e «Por: DINO» (anúncio pago), barrar curso para pessoa física.
- **Já corrigido antes, à espera da implantação:** Nada na configuração. O endereço oficial que o Claude no Chrome achou deixou de se perder (já corrigido no ramo).
- **O que mais rende agora:** Conferir o prazo só no texto da própria notícia, sem o bloco «conteúdo relacionado». Isso teria barrado a notícia de 2015. Junto, os vetos de anúncio pago e de bolsa médica.

#### 34 · IDIS

**Cumpre o papel de vigia.** Papel: vigia. Acerto: não se mede.

- **Funciona?** Lê as 4 fontes todo dia, sem falha: 70 execuções em dezembro. O último achado foi em 09/11.
- **Cumpre a finalidade?** O IDIS publica artigos e pesquisas, e raramente uma chamada. Como vigia, serve. Já mostrou valor em dois casos reais, hoje encerrados: «Territórios em Rede», do Einstein com o IDIS (até 30/10), e o edital da Zurich Seguros por leis de incentivo (até 19/10).
- **Ruído:** Dos 15 livros, 13 foram expurgados: «Pesquisa Doação Brasil», a série do Estadão, guias sobre fundos patrimoniais e o encontro de empresas. Todos eram notícia ou estudo.
- **Verifica os editais?** Em parte. Nos dois casos reais chegou ao regulamento em PDF. No «Territórios em Rede», o regulamento está no site do próprio IDIS, que organiza a chamada, e mesmo assim o sistema o marcou como «republicador», ou seja, não oficial.
- **Aprendizado:** Sim. Viraram filtro as palavras pesquisa, relatório, evento, seminário, guia e «Doação Brasil». Desde então não entrou mais nada errado.
- **Já corrigido antes, à espera da implantação:** Papel de vigia já em vigor. A melhoria acima não está no ramo.
- **O que mais rende agora:** Permitir que a chamada em que o IDIS é organizador, com inscrição aberta, abra livro. Sem isso, a próxima «Territórios em Rede» seria só um registro que o sistema apaga.

#### 35 · CapitaAI

**Funciona com ruído.** Papel: busca. Acerto: 5,5% (48 em 869).

- **Funciona?** Funciona. Lê as 7 fontes todo dia, quase sempre em 8 a 15 minutos, sem bloqueio. Uma fonte nunca deu nada em 52 leituras: «quem ganhou (projetos aprovados)». Isso é esperado, porque ela mostra resultado, e não edital aberto. A página de captação rende sozinha 714 dos livros e 19 dos 25 do Farol.
- **Cumpre a finalidade?** Cumpre em parte. É o motor do grupo com mais livros no Farol: 25, entre eles o Prêmio Isabel Salgado, a Biblioteca Comunitária e o Instituto John Deere. Mas alguns servem pouco à associação: a First Solar de Toledo prioriza outros países, e as bolsas de residência médica só servem a hospital. A luz verde só diz que leu hoje.
- **Ruído:** R3 em 25 anotações do Claude, R8 em 8 e R2 em 6. Exemplos: prefeitura do interior de outro estado (Canindé/CE, Lontra/MG, Rolim de Moura/RO), compra de alimentos escrita como captação (Cerquilho/SP, Schroeder) e edital só para pesquisador (Serrapilheira, FAPERGS). O site reescreve o edital com texto de propaganda e diz que associação pode participar quando não pode, como no edital da Finep para catadores, que é só para empresas.
- **Verifica os editais?** Fica no divulgador na maioria das vezes. São 210 livros com algum link em 894, mas 29 desses apontam para outro divulgador. Em dezembro: 22 de 92, metade deles de divulgador (9 são o próprio CapitaAI). Comprovados: prazo 29%, objeto 37%, valor 32%, requisitos 32%. O texto da propaganda pode virar dado errado: o anúncio de assinatura de R$ 147 é lido como um valor da página.
- **Aprendizado:** É o que mais recebeu lições: 33 em 30 dias. Viraram filtro: compra de alimentos, manifestação de interesse, bolsa de pós-doutorado, edital encerrado, Itaipu. Ficaram de fora duas, anotadas como «Falta» em 20/12: o estado do órgão e o link depois de «Página oficial do edital».
- **Já corrigido antes, à espera da implantação:** O reconhecimento do território melhorou no ramo e páginas inúteis são barradas na porta. Mesmo assim, os exemplos acima ainda passam no código do ramo. O link oficial achado pelo Claude já não se perde.
- **Corrigido agora, à espera da implantação:** o link que o site rotula como oficial (ou «edital completo») passa a ser seguido, mesmo quando não é PDF.
- **O que mais rendia, e já foi feito em parte agora:** Primeiro, seguir o link depois de «Página oficial do edital» e tirar os dados só dali. Segundo, ler a prefeitura e o estado no título e no endereço da página. Hoje «Prefeitura Municipal Aracati», no Ceará, entra como se fosse do Brasil inteiro.

#### 36 · Prosas

**Não funciona.** Papel: busca. Acerto: 3,4% (1 em 29).

- **Funciona?** Não funciona como busca. Em dezembro foram 88 execuções e 185 leituras com zero achado. Ele abre páginas, mas não as páginas dos editais: três das entradas devolvem exatamente o mesmo conteúdo, a página comercial do Prosas. A única fonte que mostra os editais de verdade, a lista pública, passou a responder «a página não existe» em 31/12, três vezes. Antes disso, em 54 leituras, também não rendeu nenhum achado.
- **Cumpre a finalidade?** Não cumpre. Promete editais e prêmios para associações e não entrega nada desde 24/11. A Sala mostra amarelo, com o aviso da fonte falhando e dos 37 dias sem novidade. O aviso é correto, mas a cor é branda demais.
- **Ruído:** Não há ruído novo, porque não há achado. O antigo era R3 (São João da Boa Vista/SP, Presidente Prudente/SP, Franco da Rocha/SP) e edital interno da universidade estadual de Mato Grosso do Sul. Também entrou a própria página «Central de Editais — Cadastre-se» como se fosse edital.
- **Verifica os editais?** Quando entregava, chegava perto: 27 dos 29 livros têm link da plataforma. Mas 10 deles apontam para arquivos temporários que vencem, e não para a página do edital. O prazo, escrito no alto da página, só foi comprovado em 31% dos livros. Objeto 59%, valor 41%, requisitos 41%.
- **Aprendizado:** As três lições do último mês se perderam: gravar sempre a página do edital e nunca o arquivo temporário; ler o prazo em «Inscrições a partir de... até...»; barrar edital de outro estado. A lição de 24/12, ler o prazo no cartão da lista, foi aplicada, mas não produziu nenhum livro.
- **Já corrigido antes, à espera da implantação:** No ramo há a correção geral das «22 fontes cegas» e a leitura do prazo no cartão. Nada prova que resolvam o Prosas. A decisão 8 do relatório propõe passá-lo a vigia. Minha leitura: antes disso, consertar a lista pública, porque um vigia que lê a página comercial também não veria nada.
- **O que mais rende agora:** Consertar a entrada. A lista pública é a única porta útil: descobrir o endereço novo dela e provar, com uma página guardada, que os cartões viram achados. Enquanto isso, o motor deve ficar vermelho, e não amarelo. Vale consertar: 10 oportunidades do Farol têm hoje o link oficial no Prosas, todas trazidas por outros caminhos.

#### 37 · Editais do Brasil

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 2,0% (1 em 50).

- **Funciona?** Lê as 4 fontes todo dia, em geral em 9 a 18 minutos. Três execuções foram cortadas aos 20 minutos em dezembro. A fonte «categoria Cultura» nunca deu nada em 52 leituras, embora tenha sido incluída por ter trazido 7 editais numa conferência.
- **Cumpre a finalidade?** Não cumpre. São 56 livros em pouco mais de dois meses, 41 excluídos e nenhum no Farol. A luz verde do dia 31/12 vem de «7 achados», e entre os livros criados nesse dia há concurso público do INSS e dois editais de institutos federais.
- **Ruído:** Muito concurso, bolsa e pesquisa, quase nada para associação. Exemplos: edital do concurso do INSS (31/12), chamadas do CNPq e da FACEPE para pesquisador, Darwin Startups, Programa de Inovação da Sabesp, página genérica da cidade de Patrocínio/MG. Tipos: R5 e R8 (página genérica) e público errado.
- **Verifica os editais?** Raramente. Só 10 dos 56 livros têm link oficial. No caso do INSS, o «oficial» gravado é o próprio site divulgador, com o endereço da mesma página. Comprovados: prazo 34%, objeto 38%, valor 21%, requisitos 20%. Parte do conteúdo é cópia do Diário Oficial da União, que outro motor já lê na origem.
- **Aprendizado:** A análise de 14/11 virou filtros de endereço (notícia, evento, curso). A única lição dos últimos 30 dias se perdeu: pular a categoria «fomento e inovação» e vetar startup, inovação aberta e subvenção para empresa.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor. Os relatórios dizem só «Manter».
- **O que mais rende agora:** Barrar concurso pelo texto da página, não só pelo título. O título vem do endereço («edital pres inss n 6...») e não diz que é concurso, mas a página diz logo no começo. O mapa do site deveria pular a pasta do Diário Oficial, que já é lida por outro motor.

#### 38 · Bússola Social

**Não funciona.** Papel: busca. Acerto: 0% (0 em 4).

- **Funciona?** Lê as páginas sem erro (90 execuções em dezembro), mas nunca trouxe uma oportunidade em toda a vida. O Radar foi lido 52 vezes e não mudou em 51.
- **Cumpre a finalidade?** Não cumpre. Ele lê a vitrine da empresa, e os editais ficam em outros endereços da mesma plataforma. A luz amarela (nota 13) é generosa.
- **Ruído:** Os 4 livros são páginas comerciais da própria Bússola, com o nome do motor no lugar do órgão.
- **Verifica os editais?** Não. Nunca chegou a um edital.
- **Aprendizado:** Em parte. A rota antiga, que dava página inexistente, foi retirada em 14/11. Mas o endereço certo não foi posto no lugar.
- **Já corrigido antes, à espera da implantação:** O relatório já propõe passar a vigia (decisão 8). A troca de fontes é nova e deveria vir antes dessa decisão.
- **O que mais rende agora:** Trocar as fontes. Há editais de verdade em dois lugares que o motor não lê: a seção «editais e oportunidades» do blog e as páginas das empresas (Instituto Porto 2026, Capemisa 2026, ArcelorMittal, Petrobras). Se depois de 30 dias não render, aí sim passar a vigia.


### Sites de divulgação — cultura

#### 39 · Mapas Culturais

**Funciona e rende pouco.** Papel: busca. Acerto: 11,1% (1 em 9).

- **Funciona?** Funciona pela metade. Rodou 159 vezes em dezembro sem erro, mas só a consulta ao mapa cultural nacional dá resultado. As fontes de Goiás, que mais interessam, nunca trouxeram nada: o Mapa Goiano deu 52 leituras e zero item, e Editais Goiás, Aparecida e CultBR mostram só a tela de 'Entrar'. O Mapa Cultura Goiás é a pior: 51 falhas em 90 leituras.
- **Cumpre a finalidade?** Cumpre em parte. A ideia é pegar editais de cultura na plataforma onde são publicados. Na prática ele vê o país e não vê Goiás. A luz amarela é honesta.
- **Ruído:** Pouco volume: 11 livros, 9 decididos, 1 bom (11%). É uma base muito pequena para tirar conclusão. O lixo: edital de Morro do Chapéu, na Bahia; fase de recurso de um edital de intercâmbio; e links que eram páginas de busca.
- **Verifica os editais?** Em parte. A consulta nacional traz título e datas prontos, então o prazo costuma vir certo. Valor quase nunca. O edital Agentes Palmarinos, com prazo até 08/01/2027, está na fila do Claude sem link oficial.
- **Aprendizado:** Em parte. As lições de outros estados viraram o filtro 'Goiás e nacional' em 24/12. Não achamos no código a recusa dos links com modelo não preenchido que o Claude sugeriu.
- **Já corrigido antes, à espera da implantação:** Editais Goiás e Aparecida passam a ser consultados como dados, e o veto a recurso/contrarrazão entrou. CultBR Editais e Mapas SaaS ficaram de fora do conserto.
- **O que mais rende agora:** Fazer com que CultBR Editais e Mapas SaaS sejam consultados como dados, e não como página. O endereço da CultBR já é de consulta de dados, só está marcado do jeito errado.

#### 40 · Farol Cultural

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 1,5% (5 em 335).

- **Funciona?** Lê tudo, todo dia, em poucos minutos, sem erro e sem bloqueio. As 5 fontes respondem. A de Goiás quase não muda: 46 das 54 leituras foram «sem mudança» e ela deu só 5 achados.
- **Cumpre a finalidade?** Não cumpre para a associação: são 337 livros e nenhum no Farol hoje. A luz verde e a nota 40,4 («bom») enganam: 34 dos «acertos» são editais já encerrados.
- **Ruído:** O defeito está na porta de entrada. O mapa do site trouxe 324 dos 337 livros, e nele não vem o estado nem o prazo. As consultas estruturadas do site, que trazem esses dados, quase não geraram livro. Exemplos: Acopiara/CE, Iracema/CE e Canindé/CE (R3); credenciamento de oficineiros em Itambé (R2); residências artísticas no exterior para artista individual, como a Ucross e a Good Hart.
- **Verifica os editais?** Pouco. O site dá o endereço do edital original em cada item, mas só 38 dos 337 livros têm link oficial. Desses, 24 são do Mapa Cultural do Ceará, fora do território. Comprovados: prazo 13%, objeto 14%, valor 12%, requisitos 12%. O Claude viu até a data de início gravada como fim.
- **Aprendizado:** A lição maior foi aplicada em 24/12: só Goiás e nacional. Também entrou o filtro de credenciamento, mas só para uma frase exata do portal de compras. Dois pedidos não viraram parâmetro: vetar residência artística no exterior e ler o campo «ONDE cidade · estado» da ficha.
- **Já corrigido antes, à espera da implantação:** O filtro «só Goiás e nacional» já está valendo desde 24/12. O mapa do site continua criando livro sem o estado: isso não foi corrigido. Os relatórios dizem só «Manter».
- **Corrigido agora, à espera da implantação:** o link que o site rotula como oficial (ou «edital completo») passa a ser seguido, mesmo quando não é PDF.
- **O que mais rendia, e já foi feito em parte agora:** Fazer o livro nascer só das consultas estruturadas do site, que trazem estado, prazo, valor e link original. O mapa do site continua sendo lido todo dia, mas só para avisar. Assim o motor não perde a leitura e deixa de trazer 96% dos livros sem estado.

#### 41 · Editais Culturais

**Cumpre o papel de vigia.** Papel: vigia. Acerto: não se mede.

- **Funciona?** Lê as 2 páginas todo dia, sem falha. O site é que está parado: 100 das 107 leituras sem mudança e nenhuma mudança em dezembro.
- **Cumpre a finalidade?** O nome promete editais de cultura, mas o site vende cursos e modelos de projeto. Como vigia, está certo: olha e não traz lixo. A luz verde é honesta só para «leu».
- **Ruído:** Dos 11 livros, 7 foram expurgados e 4 estão no arquivo, encerrados. Eram concursos de fotografia para pessoa física com taxa paga e páginas de categoria, como «Artes Visuais — Concursos, Prêmios e Editais 2025».
- **Verifica os editais?** Não chega ao edital. Só 1 dos 11 livros tem link, e ele é do próprio site de divulgação. Nenhum tem requisitos lidos.
- **Aprendizado:** Sim. Os vereditos viraram filtro contra cursos, modelos de projeto, categorias, concursos de fora do país e divulgação de festival.
- **Já corrigido antes, à espera da implantação:** Nada a corrigir além do papel de vigia, já em vigor desde 24/12.
- **O que mais rende agora:** Manter como vigia. Trocar a página de literatura pela página «Editais culturais abertos» do próprio site, que é a única onde um edital novo apareceria.


### Sites de divulgação — terceiro setor

#### 44 · Capta

**Funciona e rende pouco.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Em parte. O site recusa o robô em parte dos dias: entre 23 e 28/12 nenhuma fonte foi lida, e de 29 a 31/12 as três voltaram. Desde 19/11 não entra nada novo. A leitura pelo Claude, prevista desde 24/12, ainda não aconteceu.
- **Cumpre a finalidade?** Cumpre pouco. Trouxe 7 livros em toda a vida e 1 está no Farol: o Instituto Impactarte, contínuo, até R$ 150 mil. Mas esse já estava na Biblioteca antes de o Capta o achar. A luz verde é generosa: em dezembro foram 73 leituras de fonte e nenhum achado.
- **Ruído:** De 5 livros decididos, 2 foram dados como válidos. Um é o Impactarte. O outro é o edital da vara criminal de Colatina/ES, que não serve à associação. O lixo foi a página didática «Anexos» do próprio Capta gravada como edital (IACP 2025), o projeto Floresta+ Amazônia sem edital aberto e uma edição de 2024 da Plan International.
- **Verifica os editais?** Chega pouco ao documento oficial. Dos 5 livros com «link oficial», 2 apontam para a página de anexos do próprio Capta. O prazo está comprovado em 43% dos livros. O órgão saiu errado em 3 deles: aparece «Fundo Brasileiro» no Floresta+, no IACP e na vara de Colatina.
- **Aprendizado:** Os vereditos ensinaram que a página «estrutura do projeto / anexos» não é edital e que o motor traz edição de ano anterior. O limite de idade já existia. Nenhum veredito virou ajuste próprio deste motor.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor. A mudança para leitura pelo Claude (R76, 24/12) já está em vigor, mas sem nenhuma leitura feita.
- **O que mais rende agora:** Garantir que o Claude leia a lista do Capta, que mostra a região e o fim da inscrição de cada edital. No motor, vetar a página de anexos, para ela não virar edital nem link oficial.

#### 45 · AltEditais

**Funciona com ruído.** Papel: busca. Acerto: 4,6% (54 em 1.174).

- **Funciona?** Funciona, mas por pouco. As duas fontes (a página de editais e o mapa do site) são lidas e nenhuma só falha. O problema é o tempo: em dezembro, 65 das 144 execuções foram cortadas perto dos 20 minutos sem terminar a leitura. De 16 a 24/12 nenhuma fonte foi terminada, embora alguns achados tenham sido salvos. Desde 25/12 ele termina, mas em geral só na terceira tentativa do dia.
- **Cumpre a finalidade?** Cumpre em parte. É o motor do grupo que mais traz livros: 1.232, com 16 no Farol. A luz verde só diz que ele leu hoje. A nota 56,6 («bom») conta como acerto até edital encerrado ou de outro estado.
- **Ruído:** Principal lixo: R3, edital de outro estado (17 das 20 anotações recentes do Claude). Exemplos: os editais da Secretaria de Cultura de Mato Grosso, como o Festival de Siriri e Cururu 2027. Depois vem edital só para pesquisador ou pessoa física: Programa CAPES Move África e Professores no CERN, ambos entraram em 31/12. Também há R8 (2) e P6 (1). O site já recusou o robô 147 vezes (P2), a última em 02/12.
- **Verifica os editais?** Quase nunca chega ao documento oficial. Só 82 dos 1.232 livros têm link oficial. Dos 181 de dezembro, 13 têm, e 4 desses apontam para outro divulgador. A ficha do site traz o prazo e o valor, mas o livro costuma ficar com o texto do AltEditais. Comprovados, em média: prazo em 35% dos livros, objeto 35%, valor 32%, requisitos 28%. Os livros antigos descartados puxam essa média para baixo.
- **Aprendizado:** Aprendeu a barrar «Centro-Oeste, MT», Norte, Nordeste, Sul e Sudeste, edital encerrado e produtoras de cinema. Isso virou filtro em 10 e 20/12. Dois ensinos ficaram sem conserto. O «Link oficial:» da ficha não é aproveitado: a própria configuração diz «Falta». E chamada só para pós-graduação continua entrando.
- **Já corrigido antes, à espera da implantação:** No ramo, a Sala passa a acender dois mostradores quando ele não termina as fontes. Os filtros de Mato Grosso e de estado isolado já estavam na configuração desde 20/12. Dividir a leitura consta nos relatórios como próximo passo, ainda não feito. O link oficial da ficha não foi corrigido no motor: o ramo só recupera o link que o Claude achou.
- **Corrigido agora, à espera da implantação:** o link que o site rotula como oficial (ou «edital completo») passa a ser seguido, mesmo quando não é PDF.
- **O que mais rendia, e já foi feito em parte agora:** Ler o «Link oficial:» que já está na ficha e abrir esse endereço, mesmo quando não é PDF. É o defeito que mais tira valor deste motor. Em segundo lugar, dividir a leitura do mapa do site em partes, para não ser cortada aos 20 minutos.

#### 46 · Licitário

**Funciona com ruído.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Em parte. A página principal voltou a abrir em 31/12, depois de falhar de 25 a 30/12. O mapa do site segue sem abrir. O robô lê só a lista «para ONG» do Brasil inteiro; a página de Goiás só está na lista do Claude, que ainda não a leu.
- **Cumpre a finalidade?** Cumpre pouco. Trouxe 18 livros, e nenhum chegou ao Farol. Só um achado novo em dezembro (Carnaval de Belém). A luz verde não é honesta frente a zero acertos.
- **Ruído:** De 9 livros com veredito, nenhum foi válido. O problema é a geografia: Aquiraz, Morada Nova, Sobral, Coreaú e Camocim (Ceará), Vila Velha (ES), Ananindeua e Belém (Pará). Há ainda a página «Fomento», que é só a lista do site. O filtro atual barraria 2 dos 18 pelo título.
- **Verifica os editais?** Só 1 dos 18 livros tem link oficial. O site cobra para mostrar o link, então o motor para no resumo. O prazo está comprovado em 17% dos livros e o órgão em 22%. O sistema também não sabe que o Licitário é um site que republica, e aceitaria o endereço dele como oficial.
- **Aprendizado:** O Claude ensinou que o próprio resumo traz a cidade, o estado e o órgão («PA (Municipal)»), o que bastaria para barrar antes. Também ensinou a procurar o título no site oficial. Nada disso virou regra. A análise de 14/11 registrou «sem mudança».
- **Já corrigido antes, à espera da implantação:** Só o filtro geral de cidade de fora, que hoje reconhece 2 dos 18 títulos (Aquiraz/CE e Vila Velha - ES). O resto não.
- **Corrigido agora, à espera da implantação:** o site entrou na lista dos que só republicam: o endereço dele nunca vale como oficial.
- **O que mais rendia, e já foi feito em parte agora:** Trocar a lista que o robô lê: em vez de «para ONG» do Brasil, a página de Goiás. E usar a marca «UF (Municipal)» que vem no texto para barrar cidade de outro estado antes de criar o livro.

#### 47 · EditalONG

**Cumpre o papel de vigia.** Papel: vigia. Acerto: não se mede.

- **Funciona?** Lê as 2 fontes todo dia, sem falha. A página de editais ficou igual em 51 de 52 leituras. O mapa do site é relido por inteiro e nada passa pelos filtros.
- **Cumpre a finalidade?** Nunca trouxe um achado desde 09/11. Para um vigia isso é aceitável, porque a própria página dizia ter zero editais abertos em 24/12. Não dá para afirmar se o site está mesmo sem editais ou se a lista só aparece com o navegador completo.
- **Ruído:** Nenhum livro e nenhum lixo.
- **Verifica os editais?** Não dá para afirmar: nunca houve um edital para conferir.
- **Aprendizado:** Não houve vereditos, então não há o que aprender ainda.
- **Já corrigido antes, à espera da implantação:** O conserto geral do ramo (página vazia vai ao navegador completo) pode mostrar se a lista está escondida. Falta ver depois da implantação.
- **O que mais rende agora:** Conferir uma vez, pelo Claude no Chrome, se a página mostra editais que o robô não vê. Se mostrar, mudar o papel para «lido pelo Claude».

#### 48 · Escola Aberta do 3º Setor

**Funciona e rende pouco.** Papel: busca. Acerto: 12% (3 em 25).

- **Funciona?** Funciona bem. Lê as 3 fontes todo dia em poucos minutos, sem bloqueio. Quem rende é a lista de publicações (23 achados). O mapa do site falhou 8 vezes em 58, mas hoje é lido.
- **Cumpre a finalidade?** Cumpre. Traz poucos editais, porém feitos para associações: apoio da Amgen a associações de pacientes, BNDES+ Diversidade Cultural, creches da Fundação Abrinq. A luz verde é honesta.
- **Ruído:** Pouco. Curso pago da Cruz Vermelha, imersão de marketing para ONGs, notícia de cerimônia de prêmio e apoio individual do Programa Marielle Franco. Caso mais sério: «Festival ABCR 2027 abre chamada para palestrantes» está no Farol com prata. É convite para dar palestra, não recurso.
- **Verifica os editais?** O texto dos posts é bom, por isso os dados são ricos: órgão 86%, objeto 75%, prazo 75%, valor 71%, requisitos 50%. O link oficial é o ponto fraco: 10 dos 28 livros têm, e 3 desses são de outro divulgador. O motor sozinho não gravou nenhum link oficial em 29 achados. Quem achou foram as etapas seguintes ou outros motores.
- **Aprendizado:** A regra de 14/11 foi não mexer, porque os filtros propostos não barravam nada. Fazia sentido com 5 livros. A única lição recente não virou regra: conferir quando o endereço do prêmio termina em .org.br e não em .com.br.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor. O relatório diz «Manter», e concordo.
- **Corrigido agora, à espera da implantação:** o link que o site rotula como oficial (ou «edital completo») passa a ser seguido, mesmo quando não é PDF.
- **O que mais rendia, e já foi feito em parte agora:** Seguir o link do edital dentro do post, mesmo quando ele leva a uma página comum, e não a um PDF. E barrar «chamada para palestrantes», «imersão» e «curso» no título.

#### 49 · Vagas Terceiro Setor

**Funciona bem.** Papel: busca. Acerto: 66,7% (6 em 9).

- **Funciona?** Funciona. Lê a página de editais e a inicial todo dia em segundos, sem falha. As 11 oportunidades entregues vieram quase todas da página de editais. A página inicial nunca deu nada em 52 leituras, mas serve de reserva.
- **Cumpre a finalidade?** Cumpre: divulga editais certos para associações. O volume é baixo por natureza: 4 livros em dezembro. A luz amarela, por 15 dias sem novidade, é prudente e não indica defeito.
- **Ruído:** Quase zero. Nenhum livro foi descartado pelo Claude. Os dois arquivados eram reais, com território errado (R3): Justiça Federal em Fortaleza e Banco da Amazônia.
- **Verifica os editais?** Os dados são os mais completos do grupo: prazo 100% dos livros, órgão 90%, valor 90%, objeto 80%, requisitos 80%. O link: 7 dos 10 têm, e 1 aponta para o Observatório do Terceiro Setor em vez da L'Oréal. A ficha do site tem um campo «Edital completo:», que é o caminho certo para o oficial.
- **Aprendizado:** Não houve lição nos últimos 30 dias nem parâmetro novo desde 09/11. Isso é razoável para um motor sem descarte. O que falta aprender é o prazo por tipo de público e lugar.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor. O relatório diz «Manter», e concordo.
- **Corrigido agora, à espera da implantação:** o link que o site rotula como oficial (ou «edital completo») passa a ser seguido, mesmo quando não é PDF.
- **O que mais rendia, e já foi feito em parte agora:** Aproveitar a ficha fixa do site. Ela traz «Inscrições até», «Abrangência», «Tema» e «Edital completo». Ler a abrangência evita casos como Fortaleza e Amazônia, e ler o campo do edital dá o link oficial direto.

#### 50 · i3s (Instituto Terceiro Setor)

**Não funciona.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Quase não. O site pede confirmação de que há uma pessoa. Em dezembro foram 118 tentativas para 12 leituras. A página inicial abre, mas quase não muda, e pode ser só a tela de confirmação: não dá para afirmar.
- **Cumpre a finalidade?** Não cumpre. Só trouxe um achado na vida, em 09/11: a página de categoria chamada «Edital». Depende da titular fazer a confirmação no navegador dela. A luz verde da Sala não conta isso.
- **Ruído:** Não há veredito próprio. O único achado, de título «Edital», não era um edital. Por ter nome tão genérico, foi colado num livro que reúne 14 motores, sobre outro assunto (o edital Confoco 01/2026, já encerrado).
- **Verifica os editais?** Não. O livro ligado a ele aparece com os 12 itens completos, mas essa informação veio dos outros motores, não do i3s.
- **Aprendizado:** A página de editais que não existia mais (168 falhas em 176 leituras) foi retirada em 24/12. Não há lição de veredito, porque não houve veredito.
- **Já corrigido antes, à espera da implantação:** O endereço morto /edital/ foi retirado em 24/12 e já está na produção. Nada mais no ramo.
- **Corrigido agora, à espera da implantação:** o site entrou na lista dos que só republicam: o endereço dele nunca vale como oficial.
- **O que mais rendia, e já foi feito em parte agora:** A titular abrir o site uma vez no navegador dela e fazer a confirmação, para o Claude poder ler a lista. Enquanto isso, a Sala deve mostrar «espera a titular» em vez de verde.

#### 51 · Plataforma Conjunta

**Funciona e rende pouco.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Hoje não lê. Desde 22/12 as três fontes falham todos os dias, porque o site só abre pelo navegador ou pelo computador da titular. Quando abria (18 a 21/12), trazia novidade. O Claude deveria ler no lugar do robô desde 24/12, e ainda não leu.
- **Cumpre a finalidade?** É o melhor motor do grupo. Trouxe 13 livros, e quase todos os recentes são editais de verdade. Foi ele que trouxe o Prêmio Isabel Salgado, que está no Farol e fecha em 05/01/2027. A luz cinza da Sala é honesta: diz que o site exige coleta local.
- **Ruído:** De 8 livros decididos, 3 foram válidos. O lixo antigo eram aulas do próprio site sobre leis de cultura (3 livros), já barradas. O que resta é edital real, mas para outra região: Cerbranorte (só Santa Catarina), Neoenergia (só onde ela distribui energia) e SoMar Azul (Nordeste).
- **Verifica os editais?** É o que melhor chega ao documento: 6 dos 13 livros têm link fora do site (gov.br, Prosas, IABS, Casa Hacker). O prazo está comprovado em 69% dos livros e os requisitos em 54%. Há erro de órgão: o edital da Neoenergia aparece como sendo da «Fundação Dom Cabral».
- **Aprendizado:** A lição de 14/11 virou regra: as páginas de aula não entram mais, e conferi que as 3 seriam barradas hoje. Duas lições de dezembro se perderam: abrir a categoria certa de um prêmio e só aceitar chamada de energia de quem distribui em Goiás.
- **Já corrigido antes, à espera da implantação:** O veto às páginas de aula já estava em produção. Nada novo deste motor no ramo.
- **O que mais rende agora:** Fazer o Claude ler esta lista primeiro, porque é a que mais rende no grupo. Depois, só aceitar chamada de eficiência energética quando for da Equatorial Goiás ou de outra que distribua em Goiás.

#### 52 · RIT

**Cumpre o papel de vigia.** Papel: vigia. Acerto: não se mede.

- **Funciona?** Lê as 3 fontes todo dia, sem falha. O último achado foi em 09/11, no dia da estreia.
- **Cumpre a finalidade?** A promessa é divulgar oportunidades, mas o site repete títulos de outros portais, muitos de pesquisa científica. Como vigia, está bem. Como busca, não rendia.
- **Ruído:** Os 9 livros foram expurgados, e outros 8 achados foram barrados como listagem. Eram chamadas de fundações de pesquisa de outros estados (Fapesp, Faperj, Fapergs, Fapemig), que são para pesquisador e não para associação. Havia também a página «Busca de chamadas abertas — Portal Gov.br».
- **Verifica os editais?** Não. Só 2 dos 9 livros tinham link do órgão, e nenhum tinha prazo lido.
- **Aprendizado:** Não. A melhoria indicada na Sala, filtrar o que não é para associação, não virou filtro no motor. Hoje quem segura é a exigência de prazo aberto.
- **Já corrigido antes, à espera da implantação:** Papel de vigia já em vigor. O filtro sugerido não está no ramo.
- **O que mais rende agora:** Barrar pelo título as fundações de pesquisa e a chamada para pesquisador. Assim, quando o vigia avisar, o aviso valerá a pena.

#### 53 · Radar de Editais

**Funciona mas não cumpre a finalidade.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Abre sem falha todo dia, mas só vê a página de entrada. A resposta é quase sempre «sem mudança»: uma única mudança em todo o mês de dezembro. A lista fica atrás de um cadastro.
- **Cumpre a finalidade?** Não cumpre, e não por defeito. Nunca trouxe um achado. Espera um cadastro gratuito que só a titular pode abrir. A luz verde da Sala esconde essa espera.
- **Ruído:** Zero livro, zero ruído.
- **Verifica os editais?** Nunca chegou a um edital.
- **Aprendizado:** Não há veredito, então nada foi aprendido. Em novembro foi retirado um endereço que não existia.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor.
- **Corrigido agora, à espera da implantação:** o site entrou na lista dos que só republicam: o endereço dele nunca vale como oficial.
- **O que mais rendia, e já foi feito em parte agora:** A titular abrir o cadastro gratuito. É o passo mais barato do grupo: libera a leitura pelo Claude sem pagar nada.

#### 54 · Utarget

**Funciona mas não cumpre a finalidade.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Abre sem falha todo dia, mas só a parte pública. A página de oportunidades ficou «sem mudança» em 47 de 52 leituras. A lista é só para quem tem conta.
- **Cumpre a finalidade?** Não cumpre, e não por defeito. Nunca trouxe um achado. Espera um cadastro da titular, que é liberado em até um dia útil. A luz verde da Sala esconde essa espera.
- **Ruído:** Zero livro, zero ruído. As páginas barradas em dezembro (775) vêm da parte pública do site.
- **Verifica os editais?** Nunca chegou a um edital.
- **Aprendizado:** Não há veredito, então nada foi aprendido.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor.
- **Corrigido agora, à espera da implantação:** o site entrou na lista dos que só republicam: o endereço dele nunca vale como oficial.
- **O que mais rendia, e já foi feito em parte agora:** A titular pedir o cadastro. Depois, o Claude lê a lista e em poucas semanas se sabe se este site traz algo que os outros não trazem.

#### 55 · Êxitos

**Funciona mas não cumpre a finalidade.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Abre bem: as 3 fontes são lidas todo dia, sem falha. Mas só lê a parte aberta do site. A lista de oportunidades é só para assinante.
- **Cumpre a finalidade?** Não cumpre, e não por defeito. Nunca trouxe um achado. Espera uma decisão da titular: assinar ou não (há teste grátis). A luz verde engana, porque ninguém está lendo as oportunidades.
- **Ruído:** Zero livro, zero ruído. O motor barra cerca de 200 páginas por dia, e são as mesmas páginas públicas.
- **Verifica os editais?** Nunca chegou a um edital. A lista fechada não pode ser lida pelo robô, nem pelo Claude sem a assinatura.
- **Aprendizado:** Não há veredito, então nada foi aprendido.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor.
- **Corrigido agora, à espera da implantação:** o site entrou na lista dos que só republicam: o endereço dele nunca vale como oficial.
- **O que mais rendia, e já foi feito em parte agora:** A titular fazer o teste grátis uma vez e olhar se há editais que os outros motores não trazem. Até lá, a Sala deve mostrar «espera a assinatura», e não verde.

#### 56 · Mapa das OSC

**Funciona mas não cumpre a finalidade.** Papel: busca. Acerto: 3,3% (1 em 30).

- **Funciona?** Lê sem erro todos os dias (69 execuções em dezembro), mas não acha nada desde 05/11. As duas fontes de hoje quase não mudam: 52 leituras cada e nenhum achado.
- **Cumpre a finalidade?** Não cumpre como busca. O site é um cadastro de organizações, com poucos editais próprios. Os 31 livros vieram do quadro do Prosas, que hoje é lido pelo motor do Prosas. A luz verde engana: ele está marcado como fonte esporádica, e o silêncio não pesa na nota.
- **Ruído:** O lixo antigo era do quadro do Prosas: edital interno da UEMS, prefeituras de São Paulo, ficha de organização, e o próprio portal virando livro («Mapa das OSC - área de editais»). Hoje não há ruído, porque não há achado.
- **Verifica os editais?** Nos livros antigos, sim: 27 de 31 têm link, 26 na fonte. Hoje não há o que verificar.
- **Aprendizado:** Em parte. As fontes que davam ruído saíram, e em 24/12 veio a leitura de avisos sem link. Essa leitura ainda não rendeu.
- **Já corrigido antes, à espera da implantação:** A mudança para vigia já está proposta no relatório (decisão 8), à espera da titular. Nada mudou na configuração.
- **O que mais rende agora:** Passar o motor a vigia: olhar a página de editais e avisar quando mudar. Essa proposta já está na decisão 8 do relatório. Assim a luz diz a verdade: ele vigia, não busca.


### Sites de divulgação — cultura

#### 57 · Agente Cultural

**Funciona mas não cumpre a finalidade.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Em parte. O robô lê o site, mas com interrupções: nenhuma fonte foi lida de 21 a 27/12, e todas voltaram a ser lidas de 28 a 31/12. Quem deveria ler a lista desde 24/12 é o Claude no Chrome, e isso ainda não aconteceu nenhuma vez. A principal fonte hoje aparece como «suspeita: nenhum item na resposta»: não dá para afirmar se não há edital aberto ou se a resposta veio vazia por defeito.
- **Cumpre a finalidade?** Cumpre pouco. É a fonte certa para Goiás: os 3 livros que trouxe são de cidades goianas (São João d'Aliança e Senador Canedo). Mas os dois que o Claude leu já estavam encerrados. A luz verde da Sala só diz que o robô abriu o site; não diz que alguém leu a lista.
- **Ruído:** Dos 2 livros decididos pelo Claude, nenhum estava aberto. São editais reais, só que atrasados. O terceiro saiu sem o Claude ver, por falta de dados. O outro erro é o órgão: os 3 livros dizem que quem lança é a «EB Produção», que é só a empresa que publica no site.
- **Verifica os editais?** Lê o objeto e parte dos dados, mas erra no prazo. O site informou inscrições até 20/12/2026 para o edital de Senador Canedo; no edital, o Claude leu 10/09 a 02/10/2026. Em São João d'Aliança, o site dizia 19/11 e o edital, 13/11. A data geral do site não é a data da inscrição. Nenhum dos 3 livros tem link oficial nem prazo comprovado.
- **Aprendizado:** O Claude deixou duas lições. A do órgão errado virou correção no ramo. A outra diz para ler as datas da «Fase de inscrições» e a frase «As inscrições estão encerradas». Essa ainda não virou regra neste motor.
- **Já corrigido antes, à espera da implantação:** Sim, o órgão: a empresa que publica deixou de ser gravada como órgão (toml, 25/12). Vale para achados novos. O prazo da ficha não foi corrigido.
- **O que mais rende agora:** Fazer o motor confiar na data da «Fase de inscrições» da ficha, e não na data geral do site. Se a ficha disser «As inscrições estão encerradas», o livro não deve nascer. Assim, os editais das cidades goianas chegam com o prazo certo.

#### 58 · Radar de Editais Culturais

**Funciona com ruído.** Papel: busca. Acerto: 6,5% (5 em 77).

- **Funciona?** Funciona bem na leitura. Quase tudo vem de uma lista escondida dentro da página, lida todo dia: 85 achados em 47 leituras. As duas fontes que só falhavam (publicações, 22 falhas em 22, e o mapa do site) já foram retiradas em 14 e 17/11. O que sobra delas na Sala é registro velho.
- **Cumpre a finalidade?** Cumpre em parte. É a melhor fonte de cultura do grupo em qualidade de dados, mas o que serve à associação é pouco: dois livros no Farol, o Prêmio Shell de Teatro e o BNDES+ Diversidade Cultural. A luz amarela, por 11 dias sem novidade, é honesta.
- **Ruído:** R3 domina. Em dezembro, 10 dos 46 livros eram da Secretaria de Cultura de Mato Grosso, só para quem tem sede lá. O resto é edital só para artista ou cineasta: Concurso de Fotos da Anatel, Sony Future Filmmaker, Athens Music Week, Filmambiente.
- **Verifica os editais?** Sim, é o melhor dos motores de volume do grupo. 45 dos 77 livros apontam para a fonte oficial, e 32 dos 46 de dezembro. Comprovados: órgão 84%, objeto 81%, valor 60%, requisitos 56%, prazo 53%. O ponto fraco: às vezes abre um anexo (critérios, documentação) em vez do edital principal.
- **Aprendizado:** Em 24/12 passou a barrar edital já encerrado antes de criar o livro. A lição de 10/12, vetar evento no exterior e edital só para fora de Goiás, não virou filtro. Nos últimos 30 dias o registro de lições deste motor está vazio, embora o Claude tenha arquivado 21 livros de dezembro.
- **Já corrigido antes, à espera da implantação:** O edital encerrado já é barrado na entrada desde 24/12. A brecha de Mato Grosso continua aberta.
- **O que mais rende agora:** Fechar a brecha de estado. O filtro da lista deixa passar todo item cujo local é só a sigla, como «MT». Pôr a mesma regra que o Farol Cultural já usa, «só Goiás e nacional».

#### 59 · Editais de Cultura

**Não funciona.** Papel: pausa. Acerto: não se mede.

- **Funciona?** O site saiu do ar. As duas fontes deram «página não existe» em 104 de 125 leituras cada uma. Está em pausa desde 24/12, e a pausa está certa.
- **Cumpre a finalidade?** Não cumpre, porque não há mais o que ler. A luz cinza é honesta. Mas a mensagem «volta se o site voltar» não é verdade hoje: em pausa, o motor não visita o endereço nenhuma vez, então ninguém saberia que o site voltou.
- **Ruído:** Só 3 livros, todos expurgados. Um era a repetição do edital de patrocínios da Embratur 2026, que já tinha livro.
- **Verifica os editais?** Em 1 dos 3 casos chegou ao órgão. Nenhum tinha prazo ou requisitos lidos.
- **Aprendizado:** Só o bastante para pausar. Não há vereditos suficientes para mais.
- **Já corrigido antes, à espera da implantação:** A pausa já está em produção desde 24/12. A visita semanal não existe no ramo.
- **O que mais rende agora:** Uma visita simples por semana ao endereço, só para ver se voltou. Se responder com página de verdade, avisar na Sala.

#### 60 · Editais Culturais (.com)

**Não funciona.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Quase não. O site recusa o robô e, nos últimos dias, a leitura falha: desde 22/12 só uma leitura de uma fonte deu certo (29/12). A leitura pelo Claude, combinada em 24/12, ainda não aconteceu.
- **Cumpre a finalidade?** Não cumpre. Em toda a vida do motor não saiu nenhum achado nem livro. A luz cinza da Sala é honesta, porque avisa que o site exige coleta local.
- **Ruído:** Não há livro, então não há ruído nem precisão a medir. Nos dias em que o site abriu (18 a 21/12), 17 itens por dia foram barrados na entrada. O motivo não fica guardado item a item. Pela configuração, é provável que sejam cidades de Minas Gerais e da Paraíba, mas não dá para afirmar.
- **Verifica os editais?** Nunca chegou a um edital, então não há o que avaliar. A fonte principal traria pronto o começo e o fim da inscrição, a cidade e o estado: é um bom desenho, se o site abrir.
- **Aprendizado:** Não há veredito para ensinar. Os consertos de novembro foram de manutenção: ler todas as páginas da lista e retirar dois endereços que não existiam.
- **Já corrigido antes, à espera da implantação:** Nada específico deste motor.
- **O que mais rende agora:** Pedir ao Claude no Chrome que leia a lista uma vez e conte quantos editais são de Goiás ou nacionais. Se forem zero em algumas semanas, a titular decide se o motor passa a vigia. Ele não precisa sair.


### Sites de divulgação — internacional

#### 61 · FundingCalls

**Funciona mas não cumpre a finalidade.** Papel: lido pelo Claude. Acerto: não se mede.

- **Funciona?** Abre o site todo dia, sem nenhuma falha, e vê cerca de 1.270 links por dia. Mas há uma falha escondida: desde 10/11 o motor exige um prazo escrito na página, e só entende prazo em português. O site é em inglês. Nenhuma chamada em inglês consegue passar pela leitura do texto.
- **Cumpre a finalidade?** Não cumpre. O último achado é de 09/11, um dia antes de a exigência do prazo entrar. A luz verde não é honesta: em dezembro foram 38.598 itens barrados e nenhum aceito. A leitura pelo Claude, combinada em 24/12, também não aconteceu.
- **Ruído:** Tudo o que entrou em 09/11 era lixo: 5 livros, 5 descartes. Exemplos: a página inicial do site, o índice «Embassy grants» em quatro línguas e avisos do tipo «funding page changed, check for new calls», que só dizem que uma página mudou.
- **Verifica os editais?** Nenhum item foi comprovado em nenhum dos 5 livros: 0 de 12. Nunca saiu do agregador para o site do financiador.
- **Aprendizado:** A lição do Claude foi clara: barrar os títulos «funding page changed». Ela não virou regra: testei no código do ramo, e esses títulos ainda passam pelo filtro de palavras. Hoje só não viram livro porque a exigência do prazo barra tudo.
- **Já corrigido antes, à espera da implantação:** Não. O leitor de prazos melhorado no ramo é o do Cartório e do Interceptador; este, da entrada dos motores, segue só em português.
- **Corrigido agora, à espera da implantação:** o prazo em inglês e em espanhol é reconhecido na porta de entrada; o site entrou na lista dos que só republicam.
- **O que mais rendia, e já foi feito em parte agora:** Ensinar o leitor de prazo a entender inglês e espanhol («Deadline: 15 January 2027», «Fecha límite»). Junto, barrar «funding page changed» e a página de índice das embaixadas, para o lixo não voltar com a porta aberta.


### Pilotos

#### Piloto Espião

**Funciona com ruído.** Papel: busca na internet. Acerto: 1,7% (65 em 3.911).

- **Funciona?** Sim. Rodou todos os dias de dezembro: 23.551 missões, sem nenhuma bloqueada. Trouxe 2.120 dos 2.999 livros criados no mês (71%). O que está por baixo é frágil: as vias Google e Mojeek não deram nenhuma pista em dezembro, o DuckDuckGo respondeu 2.095 vezes sempre com zero, e o Marginalia deu 257 pistas no mês. Quem sustenta o Espião são três vias: SearXNG, Bing e Yahoo. Uma em cada dez páginas abertas (8.219) não pôde ser lida.
- **Cumpre a finalidade?** Cumpre em parte. A promessa é achar apoio privado e internacional que nenhum motor alcança, e ele acha: Havan, Petrobras, CSN, EMS, L'Oréal, Ambev, GSK, Instituto ACP. Mas o preço é alto: 84% das páginas que ele abre não têm sinal de oportunidade para associações. A luz verde da Sala diz que ele trabalha, não que ele acerta: a mesma Sala calcula 21% de acerto e chama de «bom».
- **Ruído:** Entre os 609 livros de dezembro que foram decididos pelo Claude ou entregues ao Farol, 24 são oportunidade: 4%. Outros 150 eram editais de verdade, mas já encerrados. O Claude descartou 356. Pelo motivo escrito, 111 são notícias, 56 páginas institucionais ou iniciais, 39 artigos ou estudos, 21 relatórios de empresa, 17 listas ou diretórios, 12 resultados e 10 vagas de emprego. Exemplos reais: a página inicial do Itaú Social, o balanço da SulAmérica, uma cartilha da Unimed Campinas, o estatuto de um Lions Clube e «Gávea encerra gestão de fundos» (fundo de investimento). Nas lições do Claude, os códigos mais citados são R5 (239), R3 (180), R4 (176) e R8 (131). Há também P8: 13.171 das 23.551 missões (56%) repetiram uma pergunta já feita no mesmo mês.
- **Verifica os editais?** Pouco. Ele guarda a página que achou e a chama de «oficial» sempre, mesmo quando é notícia de jornal. Só 272 dos 2.120 livros (13%) têm a origem confirmada como sendo do financiador. Só 13% apontam para um arquivo de edital (PDF ou Word). Depois da ajuda do Interceptador e do Cartório, os livros dele ficam com 7,6 dos 12 itens em média: prazo em 62%, valor em 67%, requisitos em 57%. Completos, 6%.
- **Aprendizado:** Aprende em parte. Os sites ruins que o Claude apontou viraram lista de bloqueio, atualizada até 23/12, e o filtro de página velha foi medido com 1.506 pareceres. Isso funciona. O que se perde: há 576 lições do Claude só para ele, com 558 sugestões diferentes, que nenhum programa lê, e elas vencem em janeiro. Um caso concreto: o Claude avisou que as chamadas do «Nosso Chão» só servem às comunidades atingidas de Maceió e que as da FAPESP são para pesquisadores de São Paulo. As duas páginas estão no Farol. E a escolha do tipo de busca quase não aprende: os cinco tipos mais usados têm notas parecidas, de 10% a 12%, e por isso são sorteados quase por igual.
- **Já corrigido antes, à espera da implantação:** Já corrigido no ramo: as 8 vagas de cada missão agora são só para páginas abertas (53% iam para pistas recusadas sem ler); o filtro de «página de outra coisa» barra mais 91 dos 619 descartes; a nota errada de 99,9% de acerto; o título com código de página. Não corrigido: a memória das páginas recusadas, o prêmio por destino na escolha da busca, o «oficial» automático e as lições que ninguém lê (decisão 6).
- **O que mais rende agora:** Guardar por 30 dias os endereços que ele já abriu e recusou, para não abrir de novo, e passar a premiar o tipo de busca pelo destino final do livro, não por ter achado alguma página. Em segundo lugar, trocar a busca «edições anteriores vencedores»: gastou 1.070 missões no mês, trouxe 42 livros e nenhum bom. Já a busca dentro do site do financiador («site: edital») é a que mais rende: 385 livros e 5 bons.

#### Piloto Interceptador

**Funciona mas não cumpre a finalidade.** Papel: completa os livros. Acerto: não se mede.

- **Funciona?** Sim, voa todos os dias. Em dezembro fez 14.075 passos em 2.743 livros e só 2 achados foram barrados. Em 74% dos passos ele achou algum material. O gargalo é a inteligência local, que lê um pedido por vez: ficou sem ler em 4.132 dos 10.427 passos com material (40%), metade por tempo esgotado ou resposta quebrada e metade porque estava ocupada.
- **Cumpre a finalidade?** Só em parte. Ele deveria comprovar no documento oficial. Preenche itens em 88% dos livros a que entrega material (2.275 de 2.593), mas quase nunca acha o endereço oficial quando o motor não o trouxe. Há uma causa escondida: ele só reconhece um site como oficial se o livro já tiver o nome do órgão. Com o nome, achou o oficial em 35 de 133 livros (26%). Sem o nome, em 1 de 344 (0,3%). A luz verde não é honesta frente a isso: a Sala mede 15% de acerto e chama de «bom».
- **Ruído:** O ruído dele é informação de outro assunto dentro do livro certo. Dois exemplos que estão no Farol: o livro da Profarma tem o prazo e o valor de um texto do Programa Mais Médicos; o do Instituto Reação tem o valor de uma obra do governo do Distrito Federal. A inteligência local também inventa: de 14.590 respostas, o sistema aceitou 7.756 (53%); a maioria das recusas foi porque o trecho citado não existe no documento. Esse freio funciona bem.
- **Verifica os editais?** Em parte. Lê texto de quase todo livro, mas costuma ler a página de divulgação, não o edital. A leitura completa de arquivo com tabelas foi feita em 324 passos; a mídia dos sites WordPress rendeu 3 achados e a secretaria do município, 2. Os itens que ele mais entrega são modalidade, prazo, valor e território. Os mais fracos são prazo de recurso e órgão.
- **Aprendizado:** Pouco. O tempo de voo se ajusta sozinho todo dia, e a ordem das abordagens leva uma preferência aprendida. Os sites divulgadores apontados pelo Claude entraram na lista: conferi três e os três estão lá. Mas são só 9 lições, e nenhuma ensinou o essencial: que sem o nome do órgão ele nunca reconhece o site oficial.
- **Já corrigido antes, à espera da implantação:** Já corrigido no ramo: leitura do prazo (de 31 para 122 acertos em 157 editais); área, esfera e modalidade passam à inteligência local; ela não relê o que já foi achado no mesmo voo; a página de outra chamada não dá mais o prazo; cada certidão diz de que endereço saiu; 30 minutos entre visitas ao mesmo livro. Não corrigido, e não está nos relatórios: o reconhecimento do site oficial quando o livro não tem órgão. No ensaio do ramo, os livros de dezembro sem link caem só de 550 para 525.
- **Corrigido agora, à espera da implantação:** o órgão que o Cartório já certificou passa a servir para reconhecer o endereço oficial.
- **O que mais rendia, e já foi feito em parte agora:** Usar o nome do órgão que o Cartório já certificou, quando o livro não tem um. Dos 532 livros de motores que seguem sem endereço oficial, 455 já têm o órgão certificado e o Interceptador não o usa. Se a taxa de 26% se repetir, seriam uns 90 livros a mais por mês com o endereço oficial (estimativa minha). Também guardar os endereços que ele visitou: hoje fica só a quantidade.


## 7. Decisões que dependem de você

Elas se somam às 17 do Relatório de Correções.

**A. Manter a leitura do Claude no Chrome todo dia.** Ela voltou hoje, com 90 livros, e é o que mais destrava. Recomendo ler primeiro os que vencem antes. Ainda não lidos, com o prazo que o sistema registrou, sem conferência no edital:

- Agentes Palmarinos, agentes de cultura afro-brasileira: 08/01;
- chamamento público 07/2026, termo de execução cultural (cidade ainda não identificada): 13/01.

Dos lidos hoje, estes podem interessar. Os dados são do edital, segundo a leitura do Claude:

- **Acolhimento de idosos, Goiânia (001/2026):** até **15/01/2027**. Exige inscrição nos conselhos de Assistência Social e do Idoso.
- **CASE 2027:** até 15/01/2027. Mentoria gratuita para entidades esportivas; não paga dinheiro.
- **AstraZeneca:** até 05/01/2027, com novas chamadas em fevereiro e em março. Só para quem representa pacientes.
- **Governo do Japão (APC):** contínuo, para projetos comunitários. Goiás é atendido pela Embaixada em Brasília; confirmar com ela antes de montar o projeto.

**B. Cor herdada no mapa.** (1) Deixar como está. (2) Manter a regra e fazer a tela dizer quais motores acenderam cada ferramenta, com destaque só para os que têm causa própria. (3) Espalhar só falha de leitura. **Recomendo a 2**, que não muda a R45. Junto dela, corrigir os 13 verdes indevidos.

**C. Relógio dos 7 dias.** (1) Deixar como está. (2) Comparar cada motor com o ritmo dele, com mínimo de 7 dias, e descontar o recesso de 20/12 a 06/01. **Recomendo a 2.**

**D. Mostrar o acerto ao lado da luz.** Uma segunda marca, «acerta», para motores de busca com pelo menos 20 livros decididos. **Recomendo sim.** Cerca de 9 motores verdes apareceriam com acerto baixo.

**E. Edital contínuo.** Hoje a porta de entrada barra a página que diz «fluxo contínuo» e não traz data. A R70 diz que o contínuo sem fim é aberto, mas a exigência de prazo foi decisão sua em 10/11. **Deixar entrar?** Recomendo sim, só para «inscrições em fluxo contínuo» escrito no texto.

**F. Editais do MPT-GO.** Separar os 30 editais que viraram um livro muda a identidade dos livros e reabre os atingidos. **Recomendo fazer**, como etapa própria, com ensaio antes.

**G. Avisos dos vigias.** Tribunais de contas e outros vigias acham novidades, e o sistema apaga o registro no dia seguinte sem mostrar em nenhuma tela. **Guardar por 30 dias só o título e o link, e mostrar uma lista na Sala?** Toca a R35. Recomendo sim. Vale também para a sanção do projeto de utilidade pública na Câmara de Goiânia, que hoje ninguém avisaria.

**H. Quatro sites esperam um passo seu,** do mais barato ao mais caro: Radar de Editais (cadastro gratuito), Utarget (cadastro liberado em até um dia útil), i3s (confirmar no navegador que há uma pessoa) e Êxitos (assinatura, com teste grátis). Não dá para dizer quanto renderiam: nenhum foi lido por dentro.

**I. Livros do Farol para você olhar.** Vinte e três nunca foram lidos pelo Claude. Alguns não parecem servir: o auxílio a recém-doutor da FAPERGS (Rio Grande do Sul, em ouro), dois do Festival ABCR (convite para palestrantes) e a página inicial da Rede Maceió. Não tirei nenhum.

## 8. O que ainda falta corrigir, em ordem

1. Separar os editais do MPT-GO (decisão F).
2. Achar o novo endereço da lista pública do Prosas, com visita real ao site.
3. Reler os livros de Diário Oficial que ficaram com dado de outra página: 67 de 128 têm dado de página distante, 33 deles no prazo. Nem todos estão errados.
4. Ler o estado e o órgão na página do AltEditais e do CapitaAI, em vez de gravar «Brasil».
5. Trocar as palavras procuradas nos três tribunais de contas: hoje são as do Judiciário.
6. Consertar o recorte dos Diários que corta títulos no meio: 73 de 250 nos municípios e 42 de 163 em Goiânia.
7. Fechar o ciclo das lições, começando por Espião, AltEditais e CapitaAI.
8. Conferir ao vivo Transferegov, Câmara de Goiânia (consulta de projetos) e a lista do MPT.

## 9. O conselho

- **Extremamente pessimista (engenheiro-chefe, obcecado por falhas silenciosas):** «Seis correções novas sem uma visita à internet. O Transferegov foi corrigido contra um arquivo de teste. Sem o arquivo real, isso é uma hipótese bem escrita.»
- **Pessimista (professor de sistemas distribuídos):** «Seguir mais links significa mais leituras. AltEditais já esbarra no limite de 20 minutos. Meçam o tempo na primeira semana.»
- **Levemente pessimista (engenheiro sênior de busca):** «Aceitar mais formas de prazo abre a porta. Alguma notícia velha vai passar. O corte pela data de publicação ajuda, mas não é perfeito.»
- **Neutro (diretora de tecnologia):** o parecer vem abaixo.
- **Levemente otimista (engenheira de dados):** «O link oficial já estava na página. É o ganho mais barato do ano: poupa a etapa mais lenta, que é a leitura pelo Claude.»
- **Otimista (professor de aprendizado de máquina):** «As lições já têm o rótulo certo e milhares de exemplos. Falta só ligar a volta. Poucos sistemas têm esse material pronto.»
- **Extremamente otimista (fundador de um buscador):** «Com origem confirmada, 42 de 43. A receita já está provada. O trabalho agora é levar os outros livros até esse ponto.»

**Decisão do neutro.** O problema principal não é achar mais, é confirmar melhor e a tempo. A ordem é: manter a leitura diária do Claude, implantar o ramo, conferir ao vivo os quatro sites e só então mexer em filtros.

| Medida | Hoje | O que esperar 30 dias após a implantação |
|---|---|---|
| Livros de AltEditais e CapitaAI com link oficial | 14% | 40% ou mais |
| Livros novos com origem confirmada | 12% | 25% ou mais |
| Livro bom perdido por filtro novo | — | zero; se houver um, o filtro sai |
| Leitura do AltEditais | limite de 20 min | dentro do limite; se estourar, reduzir os links seguidos |

As metas são do conselho, não uma previsão medida. **Riscos e proteção:** copiar os dois bancos antes, implantar com o ponto de volta anotado e olhar os livros novos dos três maiores motores no primeiro dia.


## Anexo técnico: onde mexer, motor por motor

Para quem for programar. Os caminhos são do repositório.

- **Diário Oficial de Goiânia:** Releitura: eldorado/motores/canal/motor.py, pesquisar() (linha 1285) e _achado() (1508), e eldorado/motores/pilotos/interceptador.py, _ler() (386). Recorte: eldorado/motores/leitura/atos.py, regex CABECALHO; juntar ao bloco seguinte o cabeçalho sem número nem objeto ou terminado em «:». Em do-goiania.toml: veto a «clube de benefícios» e `idade_maxima_dias` curta no mapa do site.
- **Diários Municipais de Goiás:** 1) eldorado/motores/canal/motor.py, pesquisar() (1285-1304) e _achado(): se o link termina em `#ato-N`, usar o texto guardado do ato ou recortar com leitura/atos.py e passar como `documento_texto`. 2) eldorado/motores/pilotos/interceptador.py, _ler() (386-394): o mesmo recorte. 3) leitura/atos.py: a regex CABECALHO aceita linha no meio de frase que comece por EDITAL/PRÊMIO/TERMO; exigir número ou fim da frase anterior, e corrigir o município herdado do bloco anterior. 4) novo-diarios-municipais-go.toml: vetos de resultado/habilitação/contrato nos primeiros 300 caracteres do ato. 5) Querido Diário: a consulta não leva `territory_ids`.
- **Diário Oficial de Goiás:** eldorado/motores/canal/config/do-goias.toml. Criar em [lexico] `vetos_pagina` com «credenciamento de (pessoas juridicas|profissionais|prestadores) ... (saude|medic|exames|laborator)» e «art. 74, IV» ou «art. 79» combinado com saúde; `salvos` com assistência social, organização da sociedade civil e MROSC. Na fonte «edições de hoje», mudar a hora da leitura ou pedir {hoje-1}, como o ramo já fez em outras duas. Gravar o endereço do protocolo como `link_oficial`.
- **Diário Oficial da União:** eldorado/motores/canal/config/dou.toml, [lexico], linhas 109-110. `termos` traz `pr[êe]mio|premia..|termo de (fomento|colabora)` soltos e casa também no resumo. Acrescentar a `vetos` `^(portaria|lei|resolu[çc][ãa]o|decreto)\b`, com exceção para chamamento/edital no título, e trocar `designa(r)? (os )?membros` por `designa(r)? (os |as )?(membros|servidor)`. No envio à análise externa, anexar o texto do documento guardado e gravar o endereço in.gov.br como `link_oficial`. A retirada das retificações exige cuidado: retificação de prazo de edital vivo interessa.
- **Câmara de Goiânia:** 1) camara-goiania-pl.toml: na fonte «RSS do portal» e na busca, separar uma fonte com cria_livro=true e lexico próprio (termos re:edital participativo|edital .*emendas|chamamento). O achado de 29/10 veio do alvo f260-captacao-069, e CfgAlvo (motor.py, linha 213) não tem o campo cria_livro: acrescentar e repassar em _alvos. 2) Fonte SUAP: a expressão em [[fonte.cadeia]] formato=linhas nunca casou (52/0); capturar a resposta real e refazer. 3) descoberta/fonte_oficial.py (candidatos): recusar /institucional/, presidentes-da-camara e identidade-visual. Refazer também o link em lei leg-camara-goiania-pl-pesquisa-L-fcf07a94cc49d509, que aponta o PDF errado.
- **Assembleia Legislativa de Goiás:** eldorado/motores/canal/config/alego-pl.toml: a fonte «ALEGO — proposições do ano» (cadeia html, seletor div.kt-widget5__item) tem motor_fonte com leituras=52, achados=0, falhas=0 e situação «suspeita: nenhum item na resposta». Capturar pela ponte BR o HTML que chega de fato (a configuração já anota Cloudflare Turnstile) e corrigir o seletor ou a espera. Acrescentar vetos_endereco = ["re:/noticias-dos-gabinetes/"]. Para o nome da entidade, extrair o art. 1º do PDF e juntar ao título.
- **Congresso Nacional:** congresso-nacional.toml: dar à fonte «Senado — notícias (RSS)» um lexico próprio, só com terceiro setor, OSC, sem fins lucrativos, 13.019, utilidade pública e emendas parlamentares, com vetos re:promulga|ajuste fiscal|emenda constitucional|meta fiscal. Em base/cerebro/encaminhamento.py, ato_legislativo(): exigir número de proposição ou fonte de API; notícia sem número não vira lei.registrada. O mapa www.gov.br/sitemap.xml.gz gerou 35 achados fora do tema e se repete em outros 3 motores.
- **Tribunal de Justiça de Goiás:** eldorado/motores/canal/config/judiciario-tjgo.toml: vetos_endereco = ["re:/files/concursos/"] e léxico próprio (pecuni|destina|entidade|projeto) na fonte 'TJGO — editais publicados'; metabuscas com site:tjgo.jus.br; páginas principais como [claude]; órgão padrão só quando o domínio for tjgo.jus.br. Vínculo indevido: 'Edital 01/2026' da PNAB Itajá e um edital de 2023 dentro do livro L-d0db9024a60f8b46. Encerrar na fila os 8 livros de /files/concursos/.
- **MP-GO:** eldorado/motores/canal/config/mpgo-destinacao.toml: seguir_oficial = true na fonte de notícias faz RCPJ_17de2024.pdf virar link oficial de 5 livros; aceitar só PDF cujo texto do link tenha edital|cadastro|destina. Limpar o prefixo de data, hora e categoria do título. Reescrever finalidade. Conferir o Valor certificado de captacao-196.
- **MPT-GO:** eldorado/base/missao/chave.py, normalizar() tira 'nº <número>' e todos os dígitos; sobra 'destinacao recursos ou bens', com 3 palavras próprias, então generico() em eldorado/base/cartorio/identidade.py devolve falso e nem o link nem o número entram na chave (ato_do_generico devolve None). Teste com o código do ramo: 32 achados, 2 chaves. indice.resolver() devolve FORA e cartorio.processar() emite achado.descartado; a única saída é resgate.reabre, que exige inscrição aberta trazida pela fonte e exclusão por falta de dados, e este livro saiu por descarte do Claude. Corrigir levando o número do procedimento para a chave quando o título for do tipo 'Edital de destinação de recursos ou bens nº X'. Trava com testes/paginas/ministerios-publicos. Verificar também a ordem da tabela: as 30 linhas vão de 17/12/2025 a 27/05/2026, nenhuma de junho a outubro, então não são as mais recentes; a causa não foi provada.
- **MPF e MPU:** eldorado/motores/canal/config/mpu-destinacao.toml: região '#content-core' volta vazia (assinatura e3b0c442...) em 'bens para doação', 'MPF em Goiás — notícias' e no alvo 208; trocar o seletor ou usar a página renderizada. Vetos: 're:4[aª] ?(e 6[aª] )?ccr' na fonte meio ambiente e patrimônio; na fonte MPDFT aceitar só 'destina|doação|prestação pecuniária|edital' e vetar /portal/pdf/servicos/, BIM, caderno, manual, Operação. Atualizar finalidade.
- **TCM-GO:** eldorado/motores/canal/config/tcm-go.toml, [lexico]: mesmos termos e vetos do judiciario-cnj. Novos termos: instru[çc][ãa]o normativa, resolu[çc][ãa]o normativa, presta[çc][ãa]o de contas, 13.019, osc, termo de (fomento|colabora), parceria, curso. Vetos: instrutor|mentor|sele[çc][ãa]o interna de professor|resultado. Retirar «(^| )curso( |$)» e «auditori».
- **TCE-GO:** eldorado/motores/canal/config/tce-go.toml, [lexico]: termos hoje = re:edital|sele[çc]|projetos|destina|cadastr|entidade|recursos de presta. Substituir pelo léxico de normas e tirar dos vetos «auditori», «relat[óo]rio» e o termo «curso». Cuidado: termos_em="titulo". A página de atos normativos (gnoi.tce.go.gov.br) não mudou em 51 de 52 leituras; não dá para afirmar se é falta de ato novo ou página montada por script.
- **TCU:** eldorado/motores/canal/config/tcu.toml, [lexico]: termos copiados do judiciario-cnj, que casam trechos do resumo colado ao título; trocar pelo léxico de normas e emendas. Para guardar o aviso, ver o achado do grupo sobre MOTORES_LEGISLATIVOS em base/cartorio/leitura_efemera.py. As páginas pesquisa.apps.tcu.gov.br são aplicações de script: «sem mudança» em 51 de 52 pode ser casca vazia; conferir ao vivo.
- **Prefeitura de Goiânia:** eldorado/motores/canal/config/prefeitura-goiania.toml: na fonte de busca da linha 25 (`"termo de fomento" edital Goiânia inscrições`), acrescentar `site:goiania.go.gov.br` ou um `lexico` da fonte com `exige_na_pagina` de Goiânia. Em `vetos` (722), incluir `^.{0,40}termo de (fomento|colabora[çc][ãa]o) n` e, em `vetos_endereco`, `/DadosINTER/Sicon/` de anos antigos. Tirar `termo de (fomento|colabora)` solto de `termos` (721), exigindo edital ou chamamento junto.
- **Prefeituras de Goiás:** Ordem das fontes em eldorado/motores/canal/motor.py pelo histórico de achados e pela data do último achado (não confirmei se já existe alguma ordenação). Em eldorado/motores/canal/config/prefeituras-50-go.toml, `vetos` com `conselho (do |de acompanhamento .{0,30})?fundeb|cacs|expositor|distrito industrial|locacao comercial|leilao de imoveis`, e `voluntari` com exceção para organização da sociedade civil. Procurar endereço novo para Anápolis, Formosa e Luziânia: a fonte fica, só muda a rota.
- **Governo de Goiás:** eldorado/motores/canal/config/estaduais-go-gov.toml, linha 497 (`vetos`): acrescentar `compliance|conquist|recebe(u)? (o )?pr[êe]mio|\bselos? (diamante|ouro)|n[ií]vel diamante|tricampe|baixa de inscri|benef[ií]cios fiscais|aut[óo]dromo`. Linha 495 (`termos`): trocar `inscric`, `prorroga` e `premio|premiacao` soltos pelas formas com contexto já usadas em prefeitura-goiania.toml (721). Antes de aplicar, repassar os livros confirmados: no meu repasse, os achados do Programa Goyazes já não passam no léxico atual, e não conferi se ele entra por outra rota. Seria bom garanti-lo em `salvos` ou como alvo fixo.
- **Governo Federal:** eldorado/motores/canal/config/governo-federal.toml: consultas da metabusca com site:gov.br; veto '^edital de credenciamento' e termos de ATER na fonte Anater chamadas; léxico de fonte para MDHC participação social (vetar eleição, conselho, Conanda, suplência); juntar as duas entradas do MinC que usam a mesma URL inscricoes-abertas, trocando uma por outro endereço útil. MinC (2) e MEMP assinam com o sha do texto vazio (e3b0c442...).
- **Transferegov:** eldorado/motores/descoberta/dados_abertos.py, siconv_programas(): _col(cab,'cod','programa') pega a primeira coluna que casa. Simulado com um cabeçalho em que COD_ORGAO_SUP_PROGRAMA vem antes de COD_PROGRAMA (ordem reproduzida de memória, a conferir no arquivo real), devolve COD_ORGAO_SUP_PROGRAMA e funde dois programas em um, somando naturezas e o maior prazo. Os 11 códigos entregues são todos do tipo NN000 (22000, 24000, 26000, 28000, 36000, 42000, 44000, 49000, 51000, 53000, 69000), formato de órgão. O teste usa um cabeçalho sem COD_ORGAO_SUP_PROGRAMA e por isso não vê. Corrigir: procurar primeiro o nome exato COD_PROGRAMA, com trava usando o cabeçalho real; reabrir as chaves entregues com o código errado. Separar dt_fim de proponente específico (hoje max(fim, fim_esp)).
- **Bancos Públicos:** eldorado/motores/canal/config/novo-bancos-publicos.toml: retirar 'programa' isolado do léxico das fontes de sitemap (caixa, bnb, bb, goiasfomento); vetos 're:linha de cr[eé]dito|taxa de juros' condicionados à ausência de 'não reembolsável'; unir as duas entradas da mesma página do BNB (com e sem /web/guest), aproveitando uma para outro endereço; BNDES chamadas públicas e OCB/GO como página [claude].
- **Leis de Incentivo:** empresas-editais-incentivados.toml, fonte «Salic — incentivadores pessoa jurídica de todo o Brasil»: está tipo="pagina" sobre uma API em JSON, por isso 0 link em 52 leituras. Trocar por tipo="cadeia", itens="_embedded.incentivadores", paginação e destino="especial" com o mapa [especial], como em novo-fundacoes-institutos.toml (linha 58 em diante). O mesmo vale para «Salic — projetos (API pública)», 52 leituras e 0 achado. Tirar deste motor a repetição do mapa goias.gov.br/cultura, mantido em estaduais-go-gov (R70 não impede: a fonte continua lida). Dar cria_livro=true às publicações do Goyazes com o léxico de abertura.
- **Institutos Empresariais:** eldorado/motores/canal/config/novo-fundacoes-institutos.toml: em vetos_endereco, incluir `re:^https?://[^/]+/?$` e `/imprensa/`; em vetos, «retrospectiva», «balanco», «Edital público concluído» para fbb.org.br; trocar alvos institucionais (raiz) pela página de editais. Separar na Sala os registros do Salic dos editais.
- **Fundações Nacionais:** eldorado/motores/descoberta/fonte_oficial.py candidatos(): recusar .webp/.jpg/.jpeg/.png/.gif/.svg. motor.py _achado(): somar o texto da página da notícia ao do documento seguido antes de exige_prazo. fundacoes-nacionais.toml: o veto `re:/noticias?/` barra os endereços das próprias fontes Sicredi Cerrado GO, Sicredi Planalto Central e Fundação Abrinq; dar lexico próprio a essas fontes ou trocar o veto por exceção.
- **Fundações Internacionais:** motor.py _prazo_vigente_no_texto(): aceitar deadline/closing date/applications close/plazo/fecha límite com «January 31, 2027», «31 January 2027», «31 de enero de 2027». novo-internacional.toml: incluir «open call», «small grants», «request for applications» no léxico; o veto /news/ barra a própria fonte da UEFA, que ainda aponta para a edição de 2019; tirar o alvo f260-captacao-253 (Microsoft, cai na página comercial) por endereço correto.
- **GIFE:** eldorado/motores/canal/config/gife.toml: acrescentar «congresso gife», «seminario», «webinar» aos vetos do léxico. eldorado/motores/descoberta/fonte_oficial.py candidatos(): aceitar também o link comum rotulado «Edital:», «site oficial», «regulamento» quando o domínio não for republicador (config/missao/republicadores.json).
- **ABCR:** eldorado/motores/canal/motor.py _prazo_vigente_no_texto(): data sem ano herda o ano de pista.data (virada para o ano seguinte só se o mês já passou na publicação), reaproveitando eldorado/base/cartorio/janela.py. Em site-abcr.toml, deixar o mapa do site só para caminhos /editais/.
- **Observatório do Terceiro Setor:** eldorado/motores/descoberta/fonte_oficial.py candidatos(): pontuar âncoras «clique aqui», «saiba mais», «site do prêmio», «regulamento» para domínio externo não listado em config/missao/republicadores.json. Evitar gravar como oficial um endereço do próprio republicador.
- **Rede Filantropia:** motor.py _achado() (perto da l.1508-1585): extrair o texto principal antes de exige_prazo e _velha_pela_pagina, hoje feitos sobre a página inteira. site-rede-filantropia.toml: vetos «fellowship», «residencia medica», «bootcamp», «por: dino», «a partir de 18 anos»; atualizar a finalidade, que ainda diz que o site recusa acesso de fora, embora a API já responda.
- **IDIS:** eldorado/motores/canal/config/site-idis.toml: criar uma fonte sobre o feed com cria_livro=true e lexico={termos=["re:abre(m)? inscri|inscri[çc][õo]es abertas|chamada p[úu]blica"], exige_prazo=true}. Isso altera o papel dado na R70 só para essa fonte, então pede o seu sim. Na classificação de link oficial, tratar idis.org.br/wp-content/uploads/*Regulamento* como fonte do organizador.
- **CapitaAI:** 1) fonte_oficial.candidatos (ver site-alteditais). 2) base/missao/regras_portao.py, municipal_fora_de_goias: testado no código do ramo, devolve vazio para o slug «prefeitura-municipal-aracati» e para os títulos de Caucaia, Sinop, Porto Belo, Lupércio e José de Freitas. Reconhecer «prefeitura-municipal-<cidade>» no endereço e a UF no corpo («Município de X/UF»). 3) PESQUISADOR em regras_portao.py não pega «Recém-Doutor» nem PIBIC. 4) config: [canivete]/extração ignorar o bloco de assinatura do site.
- **Prosas:** config/site-prosas.toml: tirar as leituras repetidas que caem na mesma página comercial («Prosas — editais», «Central de Editais» e o alvo f260-captacao-218 têm assinatura idêntica 9a8adfb8...; já constava na lição de 08/11). Rever /selecao/widgets/listagem-editais (404 em 31/12), com releitura e trava de página guardada. Em 26/12 a página mudou e a execução registrou 0 achados e 0 barrados, o que indica que nenhum cartão foi extraído (hipótese a conferir ao vivo). fonte_oficial.py: normalizar todo link prosas para https://prosas.com.br/editais/<id> e nunca gravar objectstorage.*oraclecloud.com nem prosas-prod-files.s3. Sala (base/painel/dados.py): fonte principal que lê sempre a mesma página comercial deve contar como fonte cega.
- **Editais do Brasil:** config/editais-do-brasil.toml: acrescentar vetos_pagina = ["re:edital de concurso publico", "re:concurso publico nacional unificado", "re:vagas para professor|processo seletivo simplificado"]; em vetos_endereco, "re:/diario-oficial/" para o que vem do mapa e "re:/fomento-e-inovacao"; em vetos, "re:startups?|inovacao aberta|facepe|cnpq". Hoje o motor não tem vetos_pagina. fonte_oficial.candidatos também deve recusar o link com âncora para o mesmo site: a função mesmo_site() existe, mas candidatos() não a usa.
- **Bússola Social:** eldorado/motores/canal/config/bussola-social.toml: incluir [[fonte]] tipo pagina https://blog.bussolasocial.com.br/editais-e-oportunidades/ e as páginas https://investidor.bussolasocial.com.br/<empresa>/editais/<slug> (testar antes: a raiz investidor.* dava 404). Tirar a vitrine /bussola-editais de cria_livro e vetar livro cujo link seja a URL da própria fonte.
- **Mapas Culturais:** eldorado/motores/canal/config/plataforma-mapas-culturais.toml: as fontes CultBR Editais (.../api/opportunity/find) e Mapas SaaS continuam com tipo = "pagina" no ramo; passar para o mesmo tipo de API usado no mapa nacional, com os campos de data de inscrição. Conferir depois o retorno ao vivo.
- **Farol Cultural:** config/site-farol-cultural.toml: na [[fonte]] «Mapa do site — farolcultural.art» e na «Farol Cultural — editais», não criar livro. Hoje o campo cria_livro só tem efeito em motor de papel acompanha/vigia (motor.py, linha 1581); precisa de um campo equivalente por fonte para o papel busca. No regex «vetos», acrescentar «res-artis|residencia artistica|call for artists|dgartes». Em vetos_pagina, «tipo:?\s*credenciamento». Com a UF do slug desconhecida, goias_nacional não barra: municipal_fora_de_goias e publica_de_outro_estado devolvem falso para «municipio-de-itambe-...».
- **Editais Culturais:** eldorado/motores/canal/config/site-editais-culturais.toml: a segunda fonte é /literatura/. A página /editais-culturais-abertos-2025/ foi achada em 24/10 e barrada como listagem. O parecer de 08/11 registrou que a versão 2026 estava sem edital: vale vigiar a mudança dela, com papel de vigia, sem criar livro.
- **Capta:** Em site-capta.toml, [lexico]: `vetos_endereco = ["re:/estrutura-do-projeto/"]`. O veto só age na entrada da pista; `_seguir_oficial` (motor.py) também precisa recusar como oficial um endereço do mesmo domínio do republicador. O leitor de prazo do `exige_prazo` não aceita «fluxo contínuo» (ver achados do grupo), e por isso um novo Impactarte não entraria.
- **AltEditais:** eldorado/motores/descoberta/fonte_oficial.py, candidatos(): só aceita href que case com DOCUMENTO ou PLATAFORMA_OFICIAL. Testei com HTML simulado: página oficial secel.mt.gov.br/w/..., finep.gov.br/w/... e pncp.gov.br/app/editais/... são descartadas, e só mapacultural passa. Mudança: aceitar qualquer domínio que não seja agregador quando o rótulo for «Link oficial», «Página oficial do edital» ou «edital oficial na fonte», e ler também a URL escrita em texto puro. Leitura em lotes: guardar o ponto de parada do mapa em motores/canal/motor.py. Léxico em config/site-alteditais.toml: vetar «pos-graduandos|pesquisa cientifica|minter|dinter» no título.
- **Licitário:** site-licitario.toml: acrescentar a [[fonte]] https://licitario.com.br/fomento/uf/go como principal. Motor: extrair `([A-Z]{2}) \((Municipal|Estadual)\)` da página lida para `pista.extra.uf` e repassar em `municipal_fora_de_goias` depois da leitura; hoje ele só roda sobre o título e o resumo (motor.py:1486). config/missao/republicadores.json: incluir licitario.com.br no grupo agregador.
- **EditalONG:** eldorado/motores/canal/config/site-editalong.toml: se a lista vier por script, definir [acesso] espera_seletor na página /editais, ou usar papel="claude" com a seção [claude]. Já há releitura quando a regra muda, então o ajuste vale na leitura seguinte.
- **Escola Aberta do 3º Setor:** fonte_oficial.candidatos (ver site-alteditais): link externo com texto «edital», «regulamento», «inscreva-se», «site oficial» deve valer mesmo sem PDF. config/site-escola-aberta-3setor.toml, em vetos: acrescentar "re:palestrantes?|\bimersao\b|\bcursos?\b". O portão do ramo (nao_e_oportunidade), testado com o título do Festival ABCR, não o barra.
- **Vagas Terceiro Setor:** config/site-vagas-terceiro-setor.toml: vetos_pagina para «Abrangência:» com outro estado ou região sem Goiás nem nacional (mesmo molde do site-alteditais). No achado de 16/12 o texto saiu «Abrangência: Tema: Edital completo:» com os valores vazios: conferir se o leitor perde esses campos. fonte_oficial.candidatos deve aceitar o link rotulado «Edital completo».
- **i3s (Instituto Terceiro Setor):** sinais_motores.py: cinza para papel «claude» com `depende`. site-i3s.toml: `vetos_endereco = ["re:/category/"]` e título exato «edital» no veto, como já existe nos motores de cultura (`^(editais|oportunidades|...)$`). Página inicial: 87 falhas em 120 leituras.
- **Plataforma Conjunta:** Em site-conjunta.toml, [lexico].vetos: acrescentar `neoenergia|cemig|coelba|cosern|celpe|elektro` só para o caso de «eficiência energética», com `salvos = ["re:equatorial|goias"]`. A chamada da Equatorial Goiás (L-3eec9433b1907a0c, válida até 09/11/2026) saiu da própria Conjunta, mas foi o Espião que a trouxe em 27/10, antes de este motor existir. Dezembro: 109 execuções, 42 leituras de fonte, última leitura boa em 21/12.
- **RIT:** eldorado/motores/canal/config/site-rit.toml, [lexico].vetos: acrescentar re:fapesp|faperj|fapergs|fapemig|fapesc|cnpq|capes|finep|patentes|licit[áa]rio|^categoria:|^busca de. Os endereços repetidos têm sufixo numérico (…-fapesp-138, -137, -136): a repetição deve ser reconhecida pelo título, não pelo endereço.
- **Radar de Editais:** Depois do cadastro, tirar `depende` de [claude] em site-radar-editais.toml, e a página entra sozinha no lote (analise_externa.py, paginas_do_claude). Até lá, luz cinza em sinais_motores.py. As duas fontes são telas de entrada do aplicativo (50 de 52 e 46 de 47 leituras sem mudança).
- **Utarget:** Depois do cadastro, tirar `depende` de [claude] em site-utarget.toml. Até lá, luz cinza em sinais_motores.py para papel «claude» com `depende`.
- **Êxitos:** sinais_motores.py: para papel «claude» com `claude.depende` preenchido, devolver luz cinza e o texto do que depende da titular. Hoje a luz vem só da leitura do robô (`luz = ... else verde`). Dezembro: 61 execuções, 93 leituras de fonte, 6.192 barrados, 0 achados.
- **Mapa das OSC:** eldorado/motores/canal/config/site-mapa-osc.toml: papel = "vigia", mantendo as 2 fontes e blocos_sem_link. Depende da decisão da titular (R70).
- **Agente Cultural:** No site-agente-cultural.toml, `fim = registrationTo` alimenta `_prazo_estruturado_vigente` (motor.py:498), que dispensa `exige_prazo` e anula `barra_encerrada` (motor.py:1611). Mudança: ligar `barra_encerrada = true` e, para esta fonte, fazer a data da «Fase de inscrições» e o texto de encerradas valerem mais que `registrationTo`. Dezembro: 94 execuções, 72 leituras de fonte, 0 achados. Falhas acumuladas: 59 de 92 na API e 54 de 93 em cada página, com motivo «coleta local».
- **Radar de Editais Culturais:** config/site-radar-editais-culturais.toml: em caminhos.itens, a condição «!contains(local, ' · ')» aceita local = 'MT'; trocar por local vazio ou reg Nacional/Internacional ou starts_with(local,'GO'). Em [lexico], territorio = "goias_nacional". Testado no código do ramo: publica_de_outro_estado reconhece «Secel-MT» e barraria 20 livros criados desde 11/11 (9 arquivados, 2 descartados, 2 excluídos, 7 aguardando), sem barrar nenhum dos bons. Também vetar no título «filmmaker|mostra competitiva|concurso de fotos|showcase». Como o R52 e o R70 mandam guardar edital de governo de outro estado, a mudança pede a decisão da titular, como a que ela tomou para o Farol Cultural em 24/12.
- **Editais de Cultura:** eldorado/motores/canal/motor.py, buscar(): com papel=="pausa", o método retorna antes de qualquer acesso. Acrescentar uma sonda semanal (um pedido leve à fonte principal) que registre «o endereço respondeu» e acenda um sinal de operação, sem reativar sozinho. O motor em pausa ainda é acionado 1 ou 2 vezes por dia sem fazer nada; custa quase zero.
- **Editais Culturais (.com):** API /api/public/editais?page={pagina}: 69 falhas em 99 leituras. Página /editais: 65 em 101. Dezembro: 96 execuções, 29 leituras de fonte, 238 barrados, 0 achados. Mudança útil: guardar no Cérebro a contagem por motivo de `_barradas_na_entrada` (motor.py:1457), que hoje só vai ao relatório da execução.
- **FundingCalls:** `_prazo_vigente_no_texto` (eldorado/motores/canal/motor.py:511) só procura inscri|prazo|até|encerr|limite|período, seguido de dd/mm/aaaa ou «dd de mês de aaaa». Acrescentar deadline|closes|closing|due|fecha límite|cierre e os formatos «15 January 2027», «January 15, 2027», «2027-01-15» e «15 de enero de 2027». No toml: vetos `funding page changed|check for new calls` e vetos_endereco `/embassy-grants|^https://fundingcalls\.org/?$`. Testar também a exigência de citar o Brasil, para não abrir demais.
- **Piloto Espião:** eldorado/motores/pilotos/espiao.py: (1) missao(): a página com «sem sinal de oportunidade para OSC» não entra em self.conhecidos nem é gravada; precisa de memória no Cérebro (evento) com o sha1 do link e validade, consultada junto com self.barrados. 66.624 páginas nessa situação em dezembro, 37.431 delas em missões de consulta repetida. (2) O reforço da família é +1 se achados>0 (a/b: publico_apoio 437/3434, rastro 451/3216, operador 444/3421, empresa_semente 359/3321, internacional 350/3184); deveria usar o destino (regra R57), como faz ciclo_pilotos.fator_familia. (3) RECENTE_DIAS=3 permite repetir a consulta até 11 vezes no mês. (4) documento.oficial=True fixo em todo Achado do Espião: trocar por origem.evidencia ou por not origem.eh_republicador. (5) O achado não leva dados.escada: 2.390 de 2.390 sem degrau registrado. (6) O bloqueio de Portugal só tem sapo.pt e recuperarportugal.gov.pt; a lição sobre domínios .pt (SCML, Gulbenkian, BPI) não virou regra. A decisão 7 do relatório (9 modelos fracos) já cobre parte da troca de consultas.
- **Piloto Interceptador:** eldorado/motores/pilotos/interceptador.py. fila() e carregar() montam Livro com r["orgao"] (l.orgao); _achado() chama origem.evidencia(u, lv.orgao), que devolve None quando não há órgão nem localidade. Mudança: orgao = r["orgao"] or valor da certidão «Órgão / financiador», passar lv.municipio como localidade e refazer a escolha do oficial depois de extrair os itens (det/itens_ia). Com o órgão, _mapa_oficial (site do cadastro) e _a4 também passam a servir a esses livros. Gravar «enderecos» no resultado de tentativa.registrada (hoje só len(urls)). Trava: livro sem orgao, com órgão certificado e página do domínio dele, tem de sair com link_oficial. Limites da medida: a tabela pagina vem vazia nesta cópia do banco, então não reli os textos.
