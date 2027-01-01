# Parecer de cada motor do Eldorado
**01/01/2027 · aprendizado, arquitetura, ruído e cobertura dos editais que uma OSC de Goiás pode aproveitar**

Este documento é análise. Nenhuma das melhorias abaixo foi aplicada.

## 1. A resposta curta

**O Eldorado já acha a maior parte, mas ainda não acha todos.** Numa lista independente de 52 oportunidades, feita fora do sistema, 39 puderam ser medidas:

| Resultado | Quantas |
|---|---|
| Achadas a tempo | 33 (85%) |
| Achadas tarde | 3 |
| Perdidas | 3 |

O ponto mais fraco são os municípios goianos: **5 de 8** a tempo. A amostra é pequena e serve de termômetro, não de prova.

**O desenho dos motores está certo e não deve ser refeito.** O que falta são consertos pontuais em peças comuns, que melhoram dezenas de motores de uma vez.

| Situação dos 56 (54 motores e 2 pilotos) | Quantos |
|---|---|
| Cumpre a finalidade | 6 |
| Cumpre em parte | 28 |
| Não cumpre | 22 |

«Não cumpre» não quer dizer que o motor deva sair (R70). Cinco estão parados por motivo de fora: quatro esperam cadastro e um tem o site fora do ar.

**Atenção à data destes números.** As correções de 31/12 entraram depois da leitura diária de 01/01. O efeito delas só aparece a partir de 02/01.

## 2. O que é urgente nesta semana

1. **Edição do Diário de Goiânia de 31/12 não foi lida.** Na virada, o sistema pede só o ano novo em 7 endereços (Goiânia, ALEGO, Câmara e 4 do Senado), e a lista de 2027 ainda estava vazia.
2. **Edital 04/2026 de Aparecida de Goiânia, até 08/01/2027.** O Claude leu a prorrogação em 10/12, mas a data gravada no livro continuou sendo a antiga. Só aceita OSC com sede em Aparecida.
3. **AstraZeneca:** o primeiro corte é 05/01. Há outros dois, de 01 a 26/02 e de 29/03 a 23/04, que o livro não guarda. Vale só para associação que represente pacientes, familiares ou cuidadores.
4. **Três livros do Farol não dão recurso a OSC:** um de Birigui, que pede apoio em vez de oferecer, e dois do Festival ABCR, que chamam palestrantes. Só o Claude no Chrome pode dispensá-los.

## 3. Os defeitos comuns que mais escondem edital

Além da revisão independente, repeti em teste os dois primeiros e conferi o terceiro no código.

| Defeito | O que acontece | Motores atingidos |
|---|---|---|
| Leitor de prazo | «Prazo de inscrição» numa linha e a data na linha de baixo: o sistema não vê a data e recusa o edital aberto. Também não lê 2027-01-31 nem datas em inglês | Cerca de 30 |
| Ano no endereço | Na virada, só pede o ano novo quando o ano vem depois do «?» | 4 motores, 7 endereços |
| Mapa do site | Para em 2.000 páginas e, em sites sem data, começa pelas mais antigas. As novas podem nunca ser vistas | Goiânia, Anápolis, Jataí, Itumbiara, Senador Canedo e outros |
| Página que não abriu | É recusada como «sem prazo», como se tivesse sido lida | Os que exigem prazo |
| Palavras de entrada | «Concurso de projetos para entidades» é recusado | 49 de 54 motores |
| Edital contínuo | Sem data de fim, é recusado. Só Capta e Conjunta aceitam, mas metade do Farol não tem data de fim | Quase todos |
| Texto da página | O motor lê só os links da página do financiador. Se a própria página for o edital, não entra | Fundações e internacional |
| Da notícia ao edital | «Clique aqui», «regulamento» e «inscreva-se» são ignorados | Sites de divulgação |

Quantos editais bons já se perderam por esses defeitos **não foi possível medir**: o sistema conta o que barra, mas não guarda o motivo. Por isso medir é uma das melhorias.

## 4. De onde vem o ruído

- **Edital que já nasce vencido:** 939 dos 2.771 livros de 30 dias (34%) tinham prazo anterior à própria criação; 797 vieram do Espião. Barrar a seco seria erro: 27 livros bons cairiam por data gravada errada.
- **Edital real, mas para outro público ou lugar:** pesquisa, pessoa física, outro estado. Em sites como AltEditais e CapitaAI, o filtro de título já não resolve; falta ler «quem pode participar».
- **Trabalho repetido:** o AltEditais reabre todo dia as páginas já recusadas e gasta quase uma hora para trazer de 0 a 13 achados.

## 5. O aprendizado

O motor fica sabendo se a porta aceitou o item. **Nunca fica sabendo se o Claude depois aprovou ou descartou o livro.** São 9.976 respostas «aceito» e 2.825 «barrado», nenhuma com o veredito. As lições da R134 começaram em 01/01 e ordenam as filas do Interceptador e do Claude, mas ainda não chegam ao motor.

O caminho seguro: devolver o veredito para **ordenar** a busca; quando a mesma causa se repetir, o sistema propõe um filtro, testa contra todos os livros bons e só aplica com aprovação.

## 6. A ordem recomendada

**1. Agir nesta semana: reler as listas de 2026 (edição de Goiânia de 31/12), ler o ano novo e o anterior durante todo janeiro, e levar ao Claude no Chrome os editais de Aparecida (até 08/01/2027), o corte da AstraZeneca (05/01) e os livros do Farol que não dão recurso (Birigui e os dois do Festival ABCR).**
- Motores: do-goiania, camara-goiania-pl, alego-pl, congresso-nacional, prefeituras-50-go, dou
- Ganho: Recupera a edição de 31/12 e fecha o buraco de todo janeiro em 7 fontes. Os casos urgentes ainda têm prazo correndo.
- Esforço: Baixo (o conserto do ano e um lote do Claude)
- Como medir: Trava: endereço com «?ano=» devolve 2027 e 2026. Em produção: a lista de Goiânia deixa de ler «nenhum item», e a edição de 31/12 aparece lida.
- Onde: eldorado/motores/canal/motor.py:385-399 (enderecos_do_ano olha só o caminho, não o que vem depois do «?»); do-goiania.toml:68; alego-pl.toml:57; camara-goiania-pl.toml:53; congresso-nacional.toml:119-170
- Não muda nenhuma regra sua.

**2. Consertar o leitor de prazo: aceitar a data na linha de baixo do rótulo, 2027-01-31, «Jan 31, 2027» e francês, alemão e italiano; e separar «não consegui abrir a página» de «li e não tem prazo», com nova tentativa no dia seguinte.**
- Motores: Todos os que exigem prazo (cerca de 30)
- Ganho: Edital aberto deixa de ser barrado por engano. É o defeito provado que atinge mais motores ao mesmo tempo. A quantidade perdida não foi medida.
- Esforço: Baixo
- Como medir: Trava com páginas reais nas duas formas; repasse nos livros já julgados sem mudar nenhum descartado para aceito por data de publicação ou de resultado.
- Onde: eldorado/motores/canal/motor.py:541-588 e 1715-1755; eldorado/motores/canal/estado.py
- Não muda nenhuma regra sua.

**3. Fazer o mapa do site trazer primeiro as páginas mais novas: abrir antes o mapa interno de número maior, juntar tudo e só então cortar em 2.000; e incluir a lista de publicações com data nos sites que ainda não a têm.**
- Motores: prefeitura-goiania, prefeituras-50-go, do-goiania, camara-goiania-pl, site-alteditais, site-capitaai, site-abcr, site-observatorio-terceiro-setor
- Ganho: Volta a enxergar as publicações novas de prefeituras grandes (Goiânia, Anápolis, Jataí, Itumbiara, Senador Canedo), hoje quase sem nenhum achado por mapa.
- Esforço: Baixo
- Como medir: Trava: num site de 6.500 páginas, a mais nova tem de sair. Em produção: a data da página mais nova lida por mapa e os achados desses sites.
- Onde: eldorado/motores/descoberta/estrutura_site.py:94-128 (modelo pronto em subpaginas.py); motor.py:1525-1540
- Não muda nenhuma regra sua.

**4. Lista única de palavras que chamam edital, com um teste de cerca de 20 títulos que todo motor de busca precisa aceitar: «chamamento público nº», «extrato do edital», «concurso de projetos», «prorrogação», «convocação para seleção de OSC», «apoia organizações», PNAB e Cultura Viva. As palavras soltas que barram passam a «duvidoso».**
- Motores: Todos os de busca, começando pelos diários, governo-federal, novo-bancos-publicos, mptgo-destinacao, plataforma-mapas-culturais e site-agente-cultural
- Ganho: Hoje «concurso de projetos para entidades» é barrado em 49 dos 54 motores, e «extrato do edital» nos diários de Goiás.
- Esforço: Médio
- Como medir: Trava com os títulos-padrão. Antes de ligar, repasse nos 368 livros bons (nenhum pode cair) e nos 6.132 descartados (medir quantos voltam).
- Onde: eldorado/base/motor_modelo/ e eldorado/motores/canal/config/*.toml; motor.py:590-630 (marca «duvidoso:», já pronta)
- Não muda nenhuma regra sua.

**5. Cobrir os municípios goianos que não têm fonte: uma só fonte que pergunta ao site de cada prefeitura por «chamamento» e «edital», e uma busca aberta por grupo de cidades. Começar por Guapó, Maurilândia e Santa Bárbara de Goiás.**
- Motores: prefeituras-50-go
- Ganho: Foi onde a amostra independente mais perdeu: só 5 de 8 editais municipais chegaram a tempo.
- Esforço: Médio
- Como medir: Cada município goiano com uma fonte que respondeu nos últimos 7 dias ou com o motivo escrito; acerto municipal acima de 85% na amostra do mês.
- Onde: eldorado/motores/canal/config/prefeituras-50-go.toml (modelo de Goiatuba nas linhas 2928-2929)
- Não muda nenhuma regra sua.

**6. Diários: guardar o número da última edição lida e cobrar cada número pulado; consertar a busca do Diário do Estado, que nunca trouxe nada; completar com os diários próprios das cidades grandes, depois de conferir de quem é o endereço rotulado FGM.**
- Motores: do-goias, do-goiania, novo-diarios-municipais-go, dou
- Ganho: Nenhuma edição some em silêncio, e a busca volta a servir de rede para o que o recorte perde.
- Esforço: Médio
- Como medir: A edição de 03/11/2026 devolve Guapó no teste; zero edição pulada sem aviso; a busca sai do zero em 15 dias.
- Onde: do-goias.toml:94-118; motor.py (_fila, perto da linha 1253); novo-diarios-municipais-go.toml:81
- Não muda nenhuma regra sua.

**7. Ler o texto da própria página do financiador, e não só os links dela. Só vira livro se tiver chamada, público de entidades e prazo aberto ou contínuo.**
- Motores: novo-fundacoes-institutos, fundacoes-nacionais, novo-internacional
- Ganho: Abre a porta para dezenas de páginas que hoje não têm como virar edital.
- Esforço: Médio
- Como medir: Fontes desses motores com pelo menos um achado em 60 dias; aproveitamento desses livros acima do atual dos motores comuns (6%).
- Onde: eldorado/motores/canal/motor.py:1115-1145 (_descobrir_bruto); os três .toml
- Não muda nenhuma regra sua.

**8. Aceitar o edital de fluxo contínuo quando a página diz com clareza que recebe proposta o ano todo, barrando «somente convidadas».**
- Motores: Os de busca com exige_prazo, começando por fundacoes-nacionais, novo-internacional, site-abcr, site-observatorio-terceiro-setor, site-rede-filantropia, site-capitaai e site-alteditais
- Ganho: Metade do Farol (106 de 203 livros) não tem data de fim, parte por ser lei ou programa permanente. Hoje só Capta e Conjunta aceitam esse tipo.
- Esforço: Baixo
- Como medir: Contínuos novos aprovados pelo Claude por mês; descarte desses livros abaixo de 50%.
- Onde: campo aceita_continuo, que já existe, nos .toml; motor.py (_continuo)
- **Precisa da sua decisão.**

**9. Dar lugar próprio ao edital que serve a OSC de outro município de Goiás, com o nome do município, separado da lista da associação; e corrigir o estado gravado errado.**
- Motores: Todos (muda a régua do destino, não os motores)
- Ganho: É a finalidade pedida: todas as OSCs de Goiás. O efeito imediato é pequeno; o ganho vem nos próximos editais.
- Esforço: Médio
- Como medir: Zero edital goiano aberto para OSC arquivado só pelo município; nenhum livro de órgão goiano com outro estado gravado.
- Onde: eldorado/base/cartorio/analise_externa.py; eldorado/base/missao/ (Enquadramento) e fora_de_goias.py; telas do Farol e da Sala
- **Precisa da sua decisão.**

**10. Incluir as fontes que faltam, começando pelas que atendem Goiás ou fecham em janeiro e fevereiro: assistência social de Goiânia (/semasdh), Embaixada do Japão, CAU/GO, CREA-GO, página própria da Saneago, financiadores internacionais e páginas de bens doados da Justiça do Trabalho e Eleitoral. Avisar o motor no mês em que cada um costuma abrir.**
- Motores: prefeitura-goiania, novo-fundacoes-institutos, novo-internacional, judiciario-tjgo, novo-bancos-publicos, bussola-social
- Ganho: Portas que hoje ninguém lê. A secretaria de /semasdh publicou o edital de idosos que está no Farol.
- Esforço: Médio, em lotes pequenos
- Como medir: Cada fonte nova com leitura confirmada em 7 dias; quantos editais bons vieram delas em 90 dias.
- Onde: os .toml desses motores; verificacao/oscs/financiadores-2026-12-25.json (campo do período)
- Não muda nenhuma regra sua.

**11. Sites que o robô não abre: levar ao lote diário do Claude no Chrome e liberar o Espião enquanto a fonte do motor estiver em erro há mais de 3 dias. Nada à espera do computador da titular.**
- Motores: novo-fundacoes-institutos, fundacoes-nacionais, judiciario-tjgo, site-prosas, espiao
- Ganho: Equatorial Goiás falhou 408 de 410 leituras; há 51 fontes paradas à espera do computador. O acesso continua sem contornar bloqueio.
- Esforço: Médio
- Como medir: Zero fonte pendente do computador; data da última leitura do Claude à vista, com aviso depois de 7 dias.
- Onde: [claude.pagina] dos .toml; analise_externa.py:344 (paginas_do_claude, que hoje só aceita o motor inteiro, R70); espiao.py:663 e 938
- **Precisa da sua decisão.**

**12. Seguir da notícia até quem paga: aceitar «clique aqui», «regulamento», «inscreva-se» e o endereço escrito por extenso, desde que o destino tenha nome ou número em comum com o título. E reunir os repetidos do Farol (Isabel Salgado, Fundo Brasil, CFH).**
- Motores: site-abcr, site-observatorio-terceiro-setor, site-rede-filantropia, gife, site-capitaai, site-alteditais, espiao
- Ganho: Livro com edital oficial aproveita cerca de quatro vezes mais (17,5% contra 4,1%, segundo o parecer) e poupa a leitura do Claude. Saem do Farol 5 livros repetidos.
- Esforço: Médio
- Como medir: Livros com oficial na chegada por motor; zero endereço oficial errado numa amostra de 50; um só livro por edital no Farol, sem unir livros pela mesma lei.
- Onde: eldorado/motores/descoberta/fonte_oficial.py (ROTULO_OFICIAL e candidatos); eldorado/base/cartorio/identidade.py:383
- Não muda nenhuma regra sua.

**13. Porta contra o edital vencido: o Interceptador não trabalha livro já encerrado (pode entrar logo) e o Espião lê o prazo antes de criar livro. Vencido vira lembrete da próxima edição; contínuo, programa em lei e dúvida sempre passam.**
- Motores: espiao, interceptador e os motores comuns
- Ganho: 939 dos 2.771 livros de 30 dias nasceram com prazo vencido. Sobra tempo para o que está aberto.
- Esforço: Médio
- Como medir: Nascidos vencidos abaixo de 5%; nenhum dos 368 livros bons barrado no ensaio (27 deles cairiam com a regra seca).
- Onde: eldorado/motores/pilotos/espiao.py e interceptador.py; eldorado/base/missao/portao.py
- **Precisa da sua decisão.**

**14. Gravar no livro o prazo que o Claude leu, com todas as janelas do edital: no fim de uma, o livro fica «reabre em…». E a vigilância passa a notar quando só a data da inscrição mudou.**
- Motores: Cartório; todos os motores que vigiam páginas
- Ganho: 33 livros têm prazo futuro escrito no veredito e data vencida ou vazia no livro, entre eles Aparecida. Evita perder os dois próximos cortes da AstraZeneca.
- Esforço: Médio
- Como medir: Zero livro com prazo do veredito diferente do gravado; a AstraZeneca volta sozinha em 01/02/2027.
- Onde: eldorado/base/cartorio/analise_externa.py (importar), janela.py e prazo_da_fonte.py; eldorado/motores/descoberta/vigilancia.py (VOLATIL)
- Não muda nenhuma regra sua.

**15. Medir o que se perde e aprender com isso: guardar por motivo o que cada filtro barrou, conferir uma amostra, comparar todo mês com 30 a 40 editais achados fora do sistema, e devolver ao motor o resultado da leitura do Claude, só para ordenar. Filtro novo só com teste e aprovação.**
- Motores: Todos
- Ganho: Hoje ninguém sabe quanto edital bom cai nos filtros: foram 4,8 milhões de barrados em 30 dias (com repetição) sem motivo guardado.
- Esforço: Baixo para a contagem; médio para o resto
- Como medir: 100% dos barrados com motivo; menos de 1% de edital bom na amostra; acerto mensal acima de 90%; livros bons sobre decididos de 6% para 12% em 60 dias, sem cair o número de bons.
- Onde: eldorado/base/cerebro/regencia.py:224; eldorado/motores/canal/estado.py:191; eldorado/base/aprendizado/licoes_motor.py
- **Precisa da sua decisão.**

## 7. O conselho de sete

| Posição | Conselheiro | Parecer |
|---|---|---|
| Extremamente pessimista | Chief Engineer | Prometer «todos os editais» é prometer o impossível. Ninguém sabe o que os filtros mataram. Nada novo deve entrar antes de o sistema dizer por que recusou cada item |
| Pessimista | Professor de Engenharia da Computação | Abrir as palavras de entrada em 49 motores de uma vez pode devolver o ruído cortado em dezembro. Cada palavra nova precisa passar pelos 6.132 descartados antes de ligar |
| Levemente pessimista | Staff Engineer | Os consertos de 31/12 ainda não foram provados em produção. Mudar mais coisas agora mistura as causas. Uma mudança por vez, com sete dias de comparação |
| Neutro | Professor de Ciência da Computação | Ver a decisão abaixo |
| Levemente otimista | CTO | O leitor de prazo, a virada do ano e o mapa do site são consertos pequenos com efeito em dezenas de motores |
| Otimista | Staff Engineer de busca | Uma só fonte nova, que pergunta ao site de cada prefeitura, cobre os municípios que faltam sem criar 200 motores |
| Extremamente otimista | Chief Engineer de dados | Com o veredito do Claude voltando ao motor e uma conferência mensal, o Eldorado passa a dizer com número quanto falta para achar tudo |

**Decisão do neutro.** Fazer primeiro o que é defeito provado e não muda regra: itens 1 a 7 da ordem. Ao mesmo tempo, guardar o motivo de cada recusa. Só depois abrir filtros e contínuos.

**Parâmetros de qualidade e proteção contra risco:**
- nenhum dos 368 livros bons de hoje pode cair em qualquer mudança;
- todo filtro novo é testado antes no histórico de descartados, e cada conserto ganha uma trava;
- uma mudança por vez, com sete dias antes e sete depois;
- metas: amostra mensal acima de 90% a tempo no geral e 85% nos municípios; livros nascidos vencidos abaixo de 5%; zero edição de diário pulada sem aviso.

## 8. O que não vale mudar

Motor como configuração sobre um código único, motor sem banco, escada de acesso, marca de «sem mudança» e o número de motores. O Espião traz 52 livros do Farol que só ele achou: a porta dele deve ser mais firme, mas ele não deve ser desligado.

## 9. O que a revisão independente derrubou ou corrigiu

- **Derrubado:** que o edital de cultura da Holanda teria sido escondido pela união. É o mesmo edital, e a união está certa.
- **Derrubado:** que as leis da ALEGO, da Câmara e do Congresso enchem a fila do Claude. Isso já foi resolvido em 24/12.
- **Corrigido:** o «livro-ímã», que juntava editais de cidades diferentes, também já foi resolvido em 24/12. Resta conferir os atos antigos.
- **Corrigido:** o ganho de mandar editais de outro estado para o fim da fila é pequeno, porque isso já acontece.
- **Não conferido:** se a fonte com o rótulo «FGM» é do Piauí, e se os avisos dos tribunais de contas já aparecem em outra tela.

## 10. Decisões que dependem de você

1. **Edital contínuo:** aceitar sem data de fim quando a página diz claramente que recebe propostas o ano todo? Hoje vale a sua ordem de 10/11, que exige prazo.
2. **OSC de outro município de Goiás:** criar uma lista separada para os editais que não servem à sua associação, mas servem a outra OSC goiana?
3. **Sites que recusam o robô** (Equatorial Goiás, CESE e outros): incluí-los na leitura diária do Claude no Chrome?
4. **Edital já vencido:** virar só lembrete da próxima edição, sem criar livro?
5. **Lição que vira filtro:** aceitar que o sistema proponha filtros testados, que só entram com o seu sim?
6. **Cadastros gratuitos ou de teste** em i3s, Radar de Editais, Utarget e Êxitos: fazer ou deixar os motores em espera?

## 11. Os motores em uma tabela

| Nº | Motor | Situação | Primeira melhoria |
|---|---|---|---|
| 1 | Diário Oficial de Goiânia | Cumpre em parte | Na virada do ano, ler a lista do ano novo e a do ano anterior durante janeiro, e reler já a lista de 2026 para recuperar a edição de 31/12. |
| 2 | Diários Municipais de Goiás | Cumpre em parte | Retirar o diário que é do Piauí e colocar no lugar os diários próprios de Anápolis, Caldas Novas, Itumbiara, Jataí, Valparaíso, Cidade Ocidental e o serviço de Aparecida. |
| 3 | Diário Oficial de Goiás | Cumpre em parte | Preencher órgão e município pela pasta do diário e compor o título com objeto, valor e período. |
| 4 | Diário Oficial da União | Cumpre em parte | Salvar «extrato do edital/chamamento» do veto geral de extrato. |
| 5 | Câmara Municipal de Goiânia | Não cumpre | Consertar ou substituir as três fontes que nunca renderam: projetos de utilidade pública, painel de emendas e TransWeb. Começar por uma visita com o Claude no Chrome. |
| 6 | Assembleia Legislativa de Goiás (ALEGO) e Casa Civil | Cumpre em parte | Refazer o caminho dos projetos de lei da ALEGO, começando por ver no Chrome como a consulta e os dados abertos respondem. |
| 7 | Congresso Nacional | Cumpre em parte | Só criar livro quando for edital ou chamamento. Todo o resto vai ao quadro de leis, com número obrigatório. |
| 8 | Judiciário (TJGO, CNJ e Justiça Federal em Goiás) | Cumpre em parte | Trocar as duas buscas genéricas por uma roda de buscas por comarca e por ano, algumas por dia, começando por Goiânia em janeiro |
| 11 | Ministério Público de Goiás | Cumpre em parte | Aceitar só documento que fale de edital, cadastro ou Destina ao procurar o oficial |
| 12 | Ministério Público do Trabalho em Goiás | Não cumpre | Conferir ao vivo a lista em 02/01 e, se vier vazia, consertar o pedido |
| 13 | Ministério Público da União (MPF, CNMP e MPDFT) | Não cumpre | Recusar endereço de unidade do MPF de outro estado, mantendo Goiás e as páginas nacionais |
| 14 | Tribunal de Contas dos Municípios de Goiás | Não cumpre | Dar um lugar na tela aos avisos dos três tribunais: título, data e link por 30 dias |
| 15 | Tribunal de Contas do Estado de Goiás | Não cumpre | Vigiar o catálogo de normas do tribunal (gnoi), pelo número da última resolução |
| 16 | Tribunal de Contas da União | Não cumpre | Trocar a página de pesquisa pelos dados abertos do tribunal, com consulta por palavra |
| 17 | Prefeitura de Goiânia | Não cumpre | Incluir o site atual da assistência social: a página de editais e as publicações do WordPress de /semasdh. Manter o /sedhs até ficar provado que morreu. |
| 19 | Prefeituras das 50 maiores cidades de Goiás | Cumpre em parte | Criar uma busca aberta por grupo de cidades fora das 49, com o site oficial indicado na pergunta, começando pelas 13 que já tiveram edital real. |
| 20 | Órgãos do Estado de Goiás | Cumpre em parte | Ler as publicações com data de todas as secretarias em goias.gov.br que oferecerem essa lista. |
| 21 | Governo Federal | Cumpre em parte | Pôr «chamamento», «credenciamento de entidades» e «inscrições abertas» na lista de palavras que chamam edital. |
| 22 | Transferegov | Não cumpre | Conferir a planilha real e o motivo do «nenhum item», e deixar um arquivo pequeno de exemplo como trava. |
| 25 | Bancos públicos e Sistema S | Não cumpre | Acrescentar «chamamento», «patrocínio», «matchfunding», «periferias», «investimento social» e «fundo socioambiental», sempre com veto a crédito, financiamento e agência. |
| 26 | Empresas e editais com incentivo fiscal | Não cumpre | Transformar o motor em calendário das leis de incentivo: para cada lei, situação, abertura, fim e página oficial, avisando só quando mudar. |
| 27 | Institutos Empresariais | Cumpre em parte | Ler o TEXTO da própria página do instituto, além dos links. Se ela tiver chamada, público de entidades e prazo aberto, vira livro com esse endereço. Se não tiver, guarda só a impressão digital do texto e volta a olhar quando mudar. |
| 28 | Fundações Nacionais | Cumpre em parte | Consertar a leitura do prazo quando a data está na linha de baixo e aceitar mais formas de escrever a data. |
| 29 | Fundações Internacionais | Cumpre em parte | Incluir já a Embaixada do Japão em Brasília, o IKI Small Grants e os financiadores com janela em janeiro e fevereiro (Graham, Mohamed bin Zayed, IUCN NL, Nexans). |
| 30 | GIFE | Cumpre em parte | Aviso próprio quando a seleção mensal passar 35 dias sem edição nova, e uma leitura única pelo Claude no Chrome para dizer se ela acabou ou mudou de título |
| 31 | ABCR | Cumpre em parte | Aceitar «inscrições em fluxo contínuo» sem data, como já se faz no Capta e na Conjunta |
| 32 | Observatório do Terceiro Setor | Cumpre | Seguir o link final da notícia até quem paga o edital |
| 33 | Rede Filantropia | Cumpre | Exigir, só nos resultados do buscador, que a data da publicação seja lida e recente; sem data, não entra |
| 34 | IDIS | Cumpre em parte | Abrir livro só quando o título disser que há inscrição, edital ou chamada aberta; o resto segue vigiado |
| 35 | CapitaAI | Cumpre em parte | Arquivar, e não barrar, a chamada de fundação estadual de pesquisa de outro estado e a bolsa acadêmica, sem gastar a leitura do Claude |
| 36 | Prosas | Não cumpre | Uma leitura da central nova pelo Claude no Chrome, guardando só a estrutura da lista para o teste, e então acertar o leitor |
| 37 | Editais do Brasil | Não cumpre | Não deixar virar livro o que vem da pasta do Diário Oficial copiado |
| 38 | Bússola Social | Cumpre em parte | Acrescentar as listas dos investidores já conhecidos: capemisa_social, arcelormittal e portoseguro |
| 39 | Mapas Culturais | Cumpre em parte | Usar nas fontes do Mapa Goiano a lista de palavras do próprio motor e acrescentar «entidades culturais» e «Lei Goyazes». |
| 40 | Farol Cultural | Não cumpre | Tratar «página do edital» como título genérico e usar o título do endereço antes dos vetos. |
| 41 | Editais Culturais | Cumpre em parte | Abrir «Editais Culturais Abertos» como lista, e não como edital. |
| 44 | Capta | Cumpre | Registrar a data da última leitura do Claude em cada página do lote e acender aviso na Sala depois de 7 dias sem leitura |
| 45 | AltEditais | Cumpre em parte | Lembrar as páginas recusadas por 30 dias (7 quando puder reabrir), como o Espião já faz |
| 46 | Licitário | Não cumpre | Pôr a página de Goiás no próximo lote do Claude e registrar o resultado, mesmo que seja «nada aberto» |
| 47 | EditalONG | Não cumpre | Uma única leitura pelo Claude no Chrome: há editais que o robô não vê? O site ainda é atualizado? |
| 48 | Escola Aberta do 3º Setor | Cumpre | Vetar chamada de palestrante, curso e imersão, inclusive «chamada para palestrantes». |
| 49 | Vagas Terceiro Setor | Cumpre | Reconhecer o link quando o rótulo vem antes dele («Edital completo: endereço»). |
| 50 | Instituto Terceiro Setor (i3s) | Não cumpre | Decidir se vale fazer o cadastro. Enquanto isso, mostrar na Sala a situação «espera a titular», e não verde. |
| 51 | Plataforma Conjunta | Cumpre | No mapa do site, aceitar todo endereço novo em /recurso-financeiro/ como aviso para o Claude ler, sem exigir a palavra «edital». |
| 52 | RIT | Cumpre em parte | Vetar título que é nome de lista: «Chamadas e Editais», «Editais de fomento abertos», «Busca de Chamadas». |
| 53 | Radar de Editais | Não cumpre | A titular fazer o cadastro gratuito. Depois, uma leitura de teste pelo Claude, comparando com o que o Farol já tem. |
| 54 | Utarget | Não cumpre | Pedir o cadastro e fazer um único teste de leitura comparado com o Farol, antes de investir em filtro. |
| 55 | Êxitos | Não cumpre | Usar o teste grátis uma vez: o Claude lê a lista inteira e compara com a Biblioteca. |
| 56 | Mapa das OSC | Não cumpre | Passar a vigia: avisar só se a página de editais do Ipea mudar. |
| 57 | Agente Cultural | Cumpre em parte | Tirar o filtro de palavras desta fonte, ou usar a lista do motor 39. Num site que só publica oportunidade de cultura, o filtro deve ser prazo e lugar. |
| 58 | Radar de Editais Culturais | Cumpre em parte | Levar o estado e a cidade do campo «local» para o livro, no lugar de «BR». |
| 59 | Editais de Cultura | Não cumpre | Uma visita leve por semana enquanto em pausa, avisando se o site voltar. |
| 60 | Editais Culturais (.com) | Não cumpre | Passar a vigia, com leitura pelo Claude de tempos em tempos. |
| 61 | FundingCalls | Cumpre em parte | Ler só as chamadas novas, pelo número do endereço, e mandar ao Claude apenas as que citem Brasil, América Latina ou «worldwide». Apagar a fonte repetida. |
| – | Piloto Espião | Cumpre em parte | Porta com prova de inscrição: data futura, «inscrições abertas» ou contínuo declarado. Sem prova, vira pista para reler em 7 ou 30 dias, sem criar livro. |
| – | Piloto Interceptador | Cumpre em parte | Concluir a conversão da R66: conferir no Chrome pelo menos 50 «patrocinadoras ativas» e, com 60% ou mais, ligar a função nova de vez. |

## 12. O parecer de cada motor

### 1 · Diário Oficial de Goiânia

**Situação: cumpre em parte** (`do-goiania`)

> **Nota da revisão:** No teste da revisão, «Edital FMDCA 2027 para seleção de projetos» passa. O que cai é «prorrogação», «extrato do edital» e «concurso de projetos».

**O que mudou desde 31/12.** Três mudanças.

1) Os dois chamamentos bons que estavam escondidos dentro do livro da UPA Guanabara ganharam livro próprio e estão no Farol: a Central de Libras (até 13/01/2027, L-b4768013a1cdad87) e o acolhimento de idosos (até 15/01/2027, L-f217ffaf98bcac9b). A UPA Guanabara foi para o arquivo em 01/01, porque só aceita Organização Social de saúde.

2) Os filtros novos e o recorte novo dos atos entraram no código, mas ainda não trabalharam numa edição de verdade. A leitura de 01/01 aconteceu entre 03:05 e 03:25 (UTC), e a primeira versão com as correções foi fechada às 03:58. O primeiro dia real é 02/01. O efeito em produção está «não conferido».

3) Apareceu um defeito de virada de ano, e ele é urgente. A lista oficial é pedida com o ano no endereço («?ano=2027»). Em 01/01 ela veio vazia, porque a Prefeitura ainda não tinha edição de 2027. O motor não voltou a olhar a lista de 2026. Com isso a edição de 31/12 não foi lida. A leitura anterior tinha sido na madrugada do próprio dia 31, antes de a edição sair.

**Aprendizado.** O que aprendeu e já virou filtro: clube de benefícios, extratos, resultados, erratas, pessoal. Também aprendeu que a releitura deve olhar só o ato, e não a edição inteira.

Repassei os achados guardados pelos filtros de hoje. Dos achados cujo livro o Claude descartou, 88 de 109 seriam barrados agora. Nenhum livro válido ou do Farol seria perdido.

O que o Claude ensinou e ainda não entrou:

- chamamento de gestão de unidade de saúde por Organização Social (contrato de gestão, «qualificação como OS») ainda passa; foi o caso da UPA Guanabara;
- «prazo para esclarecimentos» não é prazo de inscrição;
- editais da mesma edição devem ser separados por número, secretaria e página;
- ata de julgamento de credenciamento ainda entra;
- a página da cultura municipal com os editais da PNAB foi indicada e não é lida por este motor.

Falha no modo de aprender: o motor registra como «aceito» tudo o que passou na porta (190 registros). Ele nunca recebe de volta que o Claude descartou o livro depois. Além disso, o aprendizado por endereço (R134) quase não serve aqui: o bom e o ruim saem do mesmo endereço. Num diário, o que ensina é a secretaria e o tipo de ato.

**Arquitetura e desenho.** O desenho serve: pegar a edição, recortar os atos e filtrar cada ato. O ponto fraco é a entrada. O motor olha «as 3 edições mais recentes» e não guarda quais já leu. Se um dia falha ou se saem várias edições extras, perde-se edição sem aviso.

O que eu mudaria:

1) Caderno de edições. O nome do arquivo tem número seguido (8920 em 09/12, 8930 em 23/12). Basta o Cérebro lembrar o último número lido. Cada número pulado vira pendência até ser lido. Isso resolve a virada do ano, feriado e edição extra.

2) Em janeiro, ler a lista do ano novo e a do ano anterior.

3) Página vazia deve contar como falha, com aviso, e não como «sem novidade».

4) Menos fontes. O texto do diário pelo Querido Diário secou desde 19/12; a página oficial, a legislação e o Portal Expresso não renderam nada em 52 leituras. Devem ficar em conferência semanal ou sair.

Motor continua sem banco (R). O número da edição fica no Cérebro, que é onde o aprendizado mora.

**Ruído.** Era o pior ponto: 1 livro aproveitado em 46 no balanço de 31/12 (2,2%). Hoje são 50 livros, com 39 excluídos, 8 aguardando, 2 no Farol e 1 unido.

O ruído tem três origens: pedaços soltos de atos grandes virando livro, extratos e resultados de parcerias já feitas, e chamamentos que só servem a Organização Social.

O recorte novo e os vetos novos cortam os dois primeiros. Falta o terceiro: barrar quando o texto fala em «contrato de gestão» ou «qualificação como Organização Social», com ressalva quando também aceitar «organização da sociedade civil».

Há um filtro exagerado: a retificação que prorroga inscrições é barrada só neste motor, porque o título começa por «retificação». Uma prorrogação é notícia boa e deve passar quando o título também diz edital ou chamamento.

**Cobertura para OSC de Goiás.** Achou os dois chamamentos da Prefeitura que hoje estão abertos no Farol. Isso é o serviço central dele.

O que ainda perde ou pode perder:

- a edição de 31/12 e qualquer edição de virada, feriado ou extra;
- títulos com «extrato do edital de chamamento», «retificação/prorrogação», «edital de concurso de projetos», «edital FMDCA nº…», «manifestação de interesse social» e «edital nº… – secretaria», quando o resumo não traz a palavra certa. Testei esses títulos contra o filtro atual e foram barrados;
- atos da cultura municipal publicados em página própria, como imagem dentro do PDF;
- avisos de lei sancionada de utilidade pública: são barrados como «ato legislativo» e ninguém vê, embora interessem ao acompanhamento da Câmara.

Dois livros antigos seguem com prazo errado (16/12/2026): o da COAPES e o da Resolução 90.

**Melhorias propostas**

1. **Na virada do ano, ler a lista do ano novo e a do ano anterior durante janeiro, e reler já a lista de 2026 para recuperar a edição de 31/12.** Ganho: Recupera a edição perdida agora e evita o mesmo buraco todo janeiro. Vale também para ALEGO, Câmara e Senado. Medida: Edições de 30/12, 31/12 e 01/01 constam como lidas; teste com data de 01/01 que falha se só o ano novo for pedido. Esforço pequeno. Risco: Baixo. Uma leitura a mais por fonte em janeiro; contar como um só lugar lido no dia (R49). Onde: eldorado/motores/canal/motor.py:385 (enderecos_do_ano só troca ano no caminho, não depois do «?») e config/do-goiania.toml:68.
2. **Caderno de edições: guardar o último número de edição lido e transformar cada número pulado em pendência de leitura.** Ganho: Nenhuma edição some em silêncio. Medida: Quantidade de números pulados sem leitura = 0 no relatório diário. Esforço médio. Risco: Número pode pular por decisão da Prefeitura; após três tentativas marcar «não existe». Onde: motor.py (_fila, perto da linha 1253) e um campo no Cérebro; config/do-goiania.toml:76 (limite = 3).
3. **Barrar chamamento exclusivo de Organização Social de saúde e ata de julgamento de credenciamento.** Ganho: Elimina a repetição do caso UPA Guanabara. Medida: O livro L-8183db260095f473 seria barrado; os dois do Farol continuam passando. Esforço pequeno. Risco: Perder OSC que também seja OS. Ressalva quando o texto cita organização da sociedade civil ou termo de colaboração. Onde: config/do-goiania.toml, vetos de página e vetos de início.
4. **Deixar passar «retificação», «prorrogação» e «extrato» quando o título também diz edital ou chamamento; incluir FMDCA/CMDCA, fundo do idoso, concurso de projetos e manifestação de interesse social.** Ganho: Recupera prorrogações de prazo e editais de fundos, hoje barrados pelo título. Medida: Os títulos do teste passam; repassar os 109 descartados e exigir que não entrem mais que 5 a mais. Esforço pequeno. Risco: Um pouco mais de ruído; o teste de repasse mostra quanto. Onde: config/do-goiania.toml, salvos e termos.
5. **Separar um livro por edital (número + secretaria + página) e não aceitar prazo de «esclarecimentos» como prazo de inscrição; corrigir COAPES e Resolução 90.** Ganho: Evita edital bom escondido no livro de outro, como a Central de Libras. Medida: Nenhum livro de diário com dois números de edital diferentes. Esforço médio. Risco: Duplicar o mesmo edital republicado; unir pelo número e pela secretaria. Onde: eldorado/motores/diarios/atos.py e canivete de datas.

<details><summary>Evidências</summary>

- achado motor='do-goiania': 230 achados, 50 livros; passaporte: 2 no Farol; livro: 39 excluídos, 8 aguardando
- Repasse dos achados pelo filtro atual (script próprio sobre _motivo_entrada, título e resumo guardados): descartados 88 barrados e 21 que passam; 0 válido ou Farol barrado
- motor_fonte: lista oficial 89 achados em 126 leituras; 01/01 com assinatura de texto vazio (e3b0c442…) e «suspeita: nenhum item na resposta»
- config/do-goiania.toml:68 (ano={hoje:%Y}) e :76 (limite = 3); motor.py:385-399
- git: primeira versão com as correções é 3aa0fb6, de 01/01/2027 03:58 UTC; leitura do dia entre 03:05 e 03:25 UTC
- Veredito Chrome de 01/01 em L-8183db260095f473: exige qualificação como Organização Social de saúde
- motor_retorno: 190 aceito, 78 extrato, 9 ato legislativo

</details>

### 2 · Diários Municipais de Goiás

**Situação: cumpre em parte** (`novo-diarios-municipais-go`)

> **Nota da revisão:** Que a fonte com o rótulo «FGM» seja do Piauí não foi conferido pela revisão. É preciso abrir o endereço antes de trocar.

**O que mudou desde 31/12.** Saiu do zero. No balanço de 31/12 tinha 0 aproveitado em 143. Hoje tem dois editais válidos e no Farol:

- Alto Horizonte, chamamento para uma OSC gerir o centro de acolhimento animal, teto de R$ 708.145,56, até 20/01/2027 (L-0bc89279c9c90886);
- Formosa, cadastro permanente de OSCs da saúde, por 12 meses, sem garantia de repasse (L-54a477a01a92b3a4).

O recorte novo e o município tirado do cabeçalho do bloco já estão no código, mas só serão usados em leitura real em 02/01.

Dois problemas novos ou que continuam:

- uma fonte chamada de diário goiano é, pelo arquivo guardado no próprio repositório, o diário dos municípios do Piauí;
- a busca por palavra no Querido Diário, corrigida, segue parada por uma pendência antiga que dura 168 horas. Ela só se solta por volta de 03/01, 03:17 (UTC).

**Aprendizado.** É o motor com mais lições escritas (41). Já viraram filtro: pedido de patrocínio («captação de apoio»), licitação, pessoal, resultado e extrato.

No repasse com os filtros de hoje, 69 de 122 achados descartados seriam barrados. Os outros 53 ainda passam. Nenhum livro bom seria perdido.

O que o Claude ensinou e ainda não entrou:

- credenciamento comum pela Lei 14.133 (rádio, clínica, fornecedor) não é parceria com OSC;
- título sozinho («EDITAL DE CHAMAMENTO», «AVISO DE EDITAL») não diz nada: é preciso juntar o parágrafo seguinte, que traz o objeto;
- só usar dados do mesmo ato;
- portais próprios indicados: «outras publicações» de Alto Horizonte e a página da cultura de Águas Lindas, que mostra a data de encerramento;
- chamamento de catadores serve só a cooperativa ou associação de catadores. É real, mas deveria vir marcado com o público, não misturado.

O retorno ao motor está pobre: 274 registros «aceito» significam apenas «passou na porta».

**Arquitetura e desenho.** O motor carrega quase tudo numa fonte só: o diário da AGM (260 dos 323 achados). Essa fonte mostra apenas a edição do dia. Não há fila: se a leitura falha num dia, a edição daquele dia se perde.

Mudanças de desenho:

1) Guardar o número da publicação da AGM. O arquivo traz número seguido e data (114695 em 21/12, 114696 em 22/12, 114697 em 23/12). Com isso dá para pedir o que faltou.

2) Ler o ato em duas peças: cabeçalho (município, órgão) e objeto (primeiro parágrafo). Filtrar pelo objeto, e não só pelo título. É a mudança que mais corta ruído aqui, porque metade dos títulos é genérica.

3) Mapa de cobertura por cidade: para cada município, em que diário ele publica e quando foi lido. Hoje ninguém sabe dizer que cidade está descoberta.

4) Retirar fontes mortas e colocar no lugar os diários próprios das cidades grandes.

5) Quando a configuração de uma fonte muda, apagar a pendência antiga dela. Senão a correção espera uma semana para valer.

**Ruído.** São 166 livros: 120 excluídos, 44 aguardando, 2 no Farol. Entre os já julgados pelo Claude: 77 descartados, 7 arquivados, 4 encerrados, 2 válidos.

Ruído que ainda passa, com exemplos de dezembro: credenciamento comum (L-e67112ba2b3e9342), «termo de referência – Lei 14.133» (L-ff117bf0fb691cd8), termo de fomento já assinado com APAE (L-48f16445a11dac70), vários avisos de números diferentes colados no mesmo livro (L-ed322a12f183abee).

O corte sem perder edital bom vem de olhar o objeto: se o ato cita a Lei 14.133 e não cita a 13.019, a Lei Aldir Blanc, a Lei Paulo Gustavo nem «organização da sociedade civil», é contratação comum. Essa regra deve ser testada antes contra todos os livros válidos.

**Cobertura para OSC de Goiás.** Aqui está a maior perda dos sete motores.

Comparei os livros goianos aprovados pelo Claude ou no Farol, criados desde 01/11/2026. São 44. Só 8 passaram por algum destes sete motores. Os demais vieram de sites de prefeitura, agregadores e outros motores.

Exemplos municipais que os diários não trouxeram: PNAB de Adelândia, projetos culturais de Sanclerlândia, quatro editais de Quirinópolis, chamamento de Itapuranga, CMDCA de Catalão. Alguns podem não ter saído no diário da AGM; isso está «não conferido».

Fontes que faltam, conforme a lista de cidades guardada no próprio repositório: diários próprios de Anápolis, Caldas Novas, Itumbiara, Jataí, Cidade Ocidental e Valparaíso. Águas Lindas, Catalão, Formosa, Luziânia, Novo Gama e Rio Verde publicam no Diário do Estado, pela mesma lista. Aparecida tem serviço próprio, mas a página lida hoje volta vazia. Senador Canedo também não rendeu em 53 leituras.

Além disso, o filtro de título barra «extrato do edital de chamamento», «concurso de projetos», «edital FMDCA», «manifestação de interesse social», «doação de bens a entidades» e «concurso cultural – prêmio».

**Melhorias propostas**

1. **Retirar o diário que é do Piauí e colocar no lugar os diários próprios de Anápolis, Caldas Novas, Itumbiara, Jataí, Valparaíso, Cidade Ocidental e o serviço de Aparecida.** Ganho: Cobre cidades grandes que hoje só aparecem por acaso, e para de gastar leitura com outro estado. Medida: Por cidade: dias lidos e atos recortados; ao menos um ato por semana em cada cidade nova. Esforço grande. Risco: Endereços precisam ser conferidos ao vivo; alguns sites podem bloquear. Não contornar. Cada local só em um motor (R50). Onde: config/novo-diarios-municipais-go.toml:81 (hoje rotulada FGM) e novas entradas com recorte de atos. **Depende da sua decisão.**
2. **Fila das edições da AGM pelo número da publicação, para recuperar dia não lido.** Ganho: A fonte que responde por 260 de 323 achados deixa de depender de uma única leitura diária. Medida: Dias úteis sem edição lida = 0; conferir 30/10, 09/11, 16/11, 17/11, 25/11, 16/12, 18/12, 24/12 e 31/12, que não têm entrega registrada. Esforço médio. Risco: O endereço antigo pode não abrir sem a página do dia; conferir ao vivo. Onde: motor.py (_fila só aceita endereço com data) e a fonte AGM do toml.
3. **Filtrar pelo objeto do ato: juntar o parágrafo seguinte ao título genérico e separar Lei 14.133 de parceria com OSC.** Ganho: Ataca os 53 achados descartados que ainda passam. Medida: Repasse dos guardados: passar de 69 para ao menos 100 barrados em 122, com 0 válido perdido. Esforço médio. Risco: Edital de cultura às vezes cita a 14.133 junto; a regra exige ausência de todas as leis de fomento. Onde: eldorado/motores/diarios/atos.py e vetos_pagina do toml.
4. **Apagar a pendência antiga quando a configuração da fonte muda.** Ganho: A correção do Querido Diário vale no mesmo dia, não uma semana depois. Medida: Após implantar mudança numa fonte, a próxima leitura tenta de novo. Esforço pequeno. Risco: Toca a R56 (subir a escada uma vez por semana); uma tentativa extra só quando há mudança. Onde: eldorado/motores/acesso/escada.py:162 (RESUBIR_PENDENTE_H = 168). **Depende da sua decisão.**
5. **Trazer para este motor as páginas próprias indicadas pelo Claude: outras publicações de Alto Horizonte e cultura de Águas Lindas, se nenhum outro motor já as lê.** Ganho: Dá o edital completo, e não só o aviso. Medida: Links oficiais preenchidos nos livros dessas cidades. Esforço pequeno. Risco: Repetir local de outro motor (R50). Onde: toml, fontes do tipo página. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- achado: 323 achados, 166 livros; AGM 260 achados em 136 leituras (motor_fonte)
- Vereditos Chrome: L-0bc89279c9c90886 válido em 31/12; L-54a477a01a92b3a4 válido em 01/01
- testes/paginas/novo-diarios-municipais-go/92bb84a180bf.json: lista de cidades do Querido Diário liga diarioficialdosmunicipios.org a município do Piauí; 53 leituras, 0 achado
- escada.py:162 RESUBIR_PENDENTE_H = 168.0; busca por termo do Querido Diário com 249 falhas em 264
- Repasse pelo filtro atual: descartados 69 barrados, 53 passam; 0 válido ou Farol perdido
- Consulta veredito+passaporte+achado: 44 livros de Goiás bons criados desde 01/11/2026, 8 com achado de algum dos sete motores
- DOE de Aparecida: assinatura de texto vazio contada como «sem mudança»

</details>

### 3 · Diário Oficial de Goiás

**Situação: cumpre em parte** (`do-goias`)

> **Nota da revisão:** Parte do resultado zero vem de um defeito de união de livros que já foi corrigido em 24/12. O teste certo é repetir a edição de 03/11/2026.

**O que mudou desde 31/12.** O acerto medido em 31/12 era de 4 em 107 (3,7%). Hoje são 125 livros, com 87 excluídos, 38 aguardando e nenhum no Farol.

Em 01/01 entraram 12 livros novos. Um deles parecia ótimo: a chamada da SEMAD de até R$ 4 milhões para projetos ambientais urbanos. O Claude abriu e viu que só prefeitura pode participar (item 3.1). Foi para o arquivo, corretamente.

A busca por palavra, que tinha um erro de configuração corrigido em 24/12, continua sem render: 0 em 53 leituras.

As correções de 31/12 (nome da pasta, vetos, mapa do site só dos últimos 180 dias) ainda não foram usadas numa leitura real. Em 01/01 a fonte «edições de ontem» veio vazia, com suspeita.

**Aprendizado.** Já virou filtro: extrato, termo aditivo, resultado, pessoal, notícia antiga do mapa do site. O endereço goias.gov.br/governo está marcado como frio e vai para o fim da fila (R134), sem ser bloqueado.

No repasse com os filtros de hoje, 31 de 58 achados descartados seriam barrados; 27 ainda passam. Nenhum válido seria perdido.

Das 23 lições, estas ainda não entraram:

- «SISLOG» e «Agente de Contratação» no texto indicam compra pública, não parceria;
- chamada da alimentação escolar (PNAE) serve a agricultor familiar e cooperativa; não é edital de OSC em geral;
- credenciamento de saúde comum não serve;
- assentamento de terrenos da CODEGO não serve;
- compor o título com objeto, valor e período;
- a página do próprio ato é o link oficial;
- PNAB de município vale só para quem é daquela cidade.

A lição nova da SEMAD deve virar leitura obrigatória do público: «exclusivamente os municípios» é motivo de arquivo.

**Arquitetura e desenho.** O desenho tem uma vantagem que os outros diários não têm: cada ato tem endereço próprio e vem numa pasta com o nome do órgão ou da cidade («DOE - CEZARINA»). O motor desperdiça isso. Quase todos os livros ficam sem órgão, e títulos como «Edital» ou «Chamamento 015» entram sem dizer de quem.

O que eu mudaria:

1) Órgão e município sempre vindos da pasta. Título composto: tipo + número + órgão + objeto.

2) Ler a edição de hoje à tarde, ou não ler. Ela é pedida às 00:07 de Brasília, antes de o diário existir. «Ontem» já cobre tudo no dia seguinte.

3) Fila para edição que veio vazia ou falhou.

4) Ler do próprio ato a frase de quem pode participar antes de criar o livro.

5) Separar o mapa de páginas goias.gov.br/governo do diário. São notícias, não atos, e respondem por 40 achados.

**Ruído.** Livros julgados: 51 descartados, 10 arquivados, 5 encerrados, 4 válidos.

O que ainda passa, com exemplos: notícia da Secult sobre prêmio de compliance (L-257ec42fff5ce91e), lista de projetos já aprovados (L-e6fa31d285b48877), chamada de alimentação escolar (L-6876fb92f62a5b9a), credenciamento (L-d868bda828fee352), aviso de adiamento de compra (L-9402d417674170f0).

Corte seguro: veto a SISLOG, Agente de Contratação, agricultura familiar/PNAE e CODEGO, com ressalva quando o texto cita «organização da sociedade civil», Lei 13.019 ou lei de cultura. As notícias do site do governo devem só entrar quando o próprio título disser edital, chamamento ou inscrição aberta.

**Cobertura para OSC de Goiás.** Trouxe bons editais municipais que saem no Diário do Estado: dois de Padre Bernardo e um de Cromínia, todos da Aldir Blanc. Já encerraram ou ficaram sem prazo.

Perda provada: o Chamamento 004/2026 da Polícia Penal, para OSCs, saiu no Diário Oficial do Estado de 03/11/2026, páginas 21 e 22. O livro (L-5996b8e3b057b0bf, válido) chegou por agregadores em 06/11. Este motor fez 8 achados naquele dia e não trouxe esse. A causa está «não conferida»; pode ser título, pasta ou arquivo que falhou.

Também não há resultado da busca por texto, dos atos do Ministério Público (0 em 53) e dos legislativos (1 em 53). Seis cidades grandes publicam aqui (Águas Lindas, Catalão, Formosa, Luziânia, Novo Gama e Rio Verde, pela lista guardada no repositório); por isso esta é uma fonte municipal importante, e o município precisa aparecer no livro.

**Melhorias propostas**

1. **Preencher órgão e município pela pasta do diário e compor o título com objeto, valor e período.** Ganho: Acaba o livro chamado só «Edital»; o Claude e a titular decidem pelo nome. Medida: Livros novos do DOE com órgão preenchido: meta 95%. Esforço pequeno. Risco: Pasta com grafia errada («PADRE BERNRDO»); comparar com a lista oficial de municípios. Onde: config/do-goias.toml e leitura do «caminho» na cadeia do DOE (eldorado/motores/canal/motor.py).
2. **Investigar por que o chamamento 004/2026 da Polícia Penal (edição de 03/11/2026, páginas 21-22) não entrou e transformar o caso em teste.** Ganho: Fecha um buraco provado, que pode estar escondendo outros. Medida: O ato passa no teste e entraria como livro. Esforço pequeno. Risco: Nenhum. Onde: testes do do-goias; edição guardada em página ou nova leitura.
3. **Trocar a leitura da edição «de hoje» à meia-noite por uma leitura à tarde, ou retirá-la.** Ganho: Menos leituras inúteis; edital visto no mesmo dia. Medida: Leituras com edição existente sobre o total; hoje 33 achados em 144 leituras. Esforço pequeno. Risco: Mudar o horário toca a R49 (cada lugar uma vez por dia). Onde: config/do-goias.toml, fonte «edições de hoje». **Depende da sua decisão.**
4. **Vetos de compra pública (SISLOG, Agente de Contratação), PNAE e CODEGO; e leitura da cláusula «quem pode participar», com motivo «só município».** Ganho: Ataca os 27 achados descartados que ainda passam. Medida: Repasse: barrados de 31 para ao menos 45 de 58, com 0 válido perdido. Esforço pequeno. Risco: Chamada que aceita prefeitura e OSC; exigir a palavra «exclusivamente» ou equivalente. Onde: config/do-goias.toml (vetos_pagina).
5. **Conferir ao vivo a busca por texto do DOE; se continuar em zero por 15 dias, substituir ou retirar.** Ganho: A busca é a rede de segurança para o que o recorte perde. Hoje não há rede. Medida: Ao menos um resultado para termo que sabidamente existe na edição. Esforço médio. Risco: O site pode limitar consultas. Onde: config/do-goias.toml, fonte de busca.

<details><summary>Evidências</summary>

- achado: 179 achados, 125 livros; 51 descartar, 10 arquivar, 5 encerrada, 4 válido; 0 Farol
- motor_fonte: ontem 74 achados em 144 leituras; hoje 33 em 144; busca 0 em 53; Ministério Público 0 em 53
- Veredito Chrome de 01/01 em L-bb3b082a7f8b7bc6: «Poderão participar deste Edital exclusivamente os municípios do Estado de Goiás»
- L-5996b8e3b057b0bf: link diario_oficial_2026-11-03_pags_21_e_22.pdf; achados de outros-agregadores, estaduais-go-gov e outros, nenhum do do-goias; do-goias teve 8 achados em 03/11
- Válidos deste motor: L-58b97cfc36c67eb5, L-a456d9bccbfc1a33, L-838ae7e5b0464e90 e captacao-034
- Repasse pelo filtro atual: descartados 31 barrados, 27 passam; 0 válido perdido

</details>

### 4 · Diário Oficial da União

**Situação: cumpre em parte** (`dou`)

**O que mudou desde 31/12.** O acerto em 31/12 era de 3 em 185 (1,6%). Hoje são 234 livros: 178 excluídos, 53 aguardando, 2 com presença no Farol.

No dia 01/01 entraram 22 livros novos e, entre os julgados, nenhum era válido. Vieram concursos (AGU, Defensoria) e uma portaria que só tinha o número «13.019» por coincidência. Essa leitura foi feita antes dos filtros novos.

Os bloqueios do site, que foram 306 em dezembro, estavam em zero em janeiro. É um só dia; não dá para comemorar.

Achei um falso bom no Farol: a chamada do Instituto Federal de São Paulo, campus Birigui (L-ff0cfda82019bdcc), marcada como ouro e como se fosse do Maranhão. O texto pede que empresas e entidades APOIEM a formatura da escola. Ou seja, é para dar, não para receber. Nenhum Claude julgou esse livro ainda.

**Aprendizado.** Este é o motor que mais barra: 1.249 extratos, 179 resultados e 135 atos de municípios de fora foram cortados. Os vetos por tipo de ato entraram em 31/12. A fila de edições perdidas também, depois de 18 edições perdidas entre 26/11 e 21/12.

No repasse com o filtro de hoje, 166 de 256 achados descartados seriam barrados. O filtro novo também barraria o falso bom de Birigui, o que é correto.

Mas achei uma perda real: o Edital Secadi/Setec nº 2/2026, de apoio a entidades de Hip-Hop, aprovado pelo Claude em novembro, hoje seria barrado, porque o DOU o classificou como «Extrato». A lição é clara: «extrato de edital» não é «extrato de contrato».

Das 49 lições, ainda faltam: ligar a retificação ao edital original; separar atos pelo número final do endereço; conferir o CAU/GO; comparar o órgão do ato com o estado; tratar doação de bens e chamada de catadores como tipo próprio.

**Arquitetura e desenho.** O desenho de duas portas (ler o jornal inteiro e buscar por palavra) é bom. O problema é tratar tudo com o mesmo filtro de título.

O DOU entrega dados prontos que os outros diários não têm: tipo do ato, órgão, seção e resumo. O filtro deve usar esses campos em camadas:

1) tipo do ato: elimina concurso, mensagem, decreto, licitação;
2) órgão e estado: elimina campus, prefeitura e conselho de outro estado;
3) resumo: diz quem pode participar e se o dinheiro vai para a OSC ou sai dela;
4) só então o título.

A regra da Lei 13.019 deve exigir «Lei nº 13.019», não só o número.

Fontes que só gastam leitura: base mensal, busca avançada, INLABS e mapa, todas em zero. Manter uma reserva e retirar as demais. O INLABS exige cadastro; sem ele a fonte não pode render.

**Ruído.** Dos 104 livros com decisão do Claude, 74 foram descartados, 21 arquivados, 5 encerrados, 3 válidos, 1 pendente.

Ainda passam: retificações soltas (L-639b50b117def64d, L-f5d60a39d8360ed0), concurso (L-25c62a68a9bf9be0, L-abfc267a2af62c5d), decreto (L-ceb659925671f003), mensagem presidencial (L-10fa78c1be7e1d9e).

Corte seguro:

- tipos «Decreto» e «Mensagem» fora deste motor, porque lei é papel do motor do Congresso;
- «procurador», «defensor público» e «concurso público» no título do edital;
- pedido de apoio, patrocínio ou doação para o próprio órgão;
- retificação só quando achar o edital de origem.

Tudo com ressalva para «extrato do edital» e «extrato do chamamento».

**Cobertura para OSC de Goiás.** Traz pouco para Goiás, mas é a fonte certa dos chamamentos federais. Entre os aprovados estão o Secadi e o L-bc1e609b79a80dbc.

O que pode estar perdendo:

- «Extrato de edital de chamamento», perda comprovada por um caso;
- «Edital de credenciamento de entidades» e «edital de habilitação de OSC», barrados no teste de títulos;
- «concurso de projetos», «convocação de entidades para apresentar projetos» e prêmios culturais chamados «concurso»;
- edital sem objeto no título, quando o resumo não traz a palavra;
- as 18 edições perdidas em novembro e dezembro: a fila foi criada; a recuperação efetiva está «não conferida».

A busca por palavra teve 143 falhas em 173 leituras, e a leitura do jornal 157 em 282. Mesmo zerados os bloqueios, a taxa de falha deve ficar à vista todo dia.

**Melhorias propostas**

1. **Salvar «extrato do edital/chamamento» do veto geral de extrato.** Ganho: Recupera um tipo de edital bom já perdido no teste. Medida: L-be75e8f5923c10ce volta a passar; os 1.249 extratos de parceria continuam barrados. Esforço pequeno. Risco: Extrato de termo que cita «edital nº»; exigir que o resumo fale em abertura, seleção ou inscrição. Onde: eldorado/motores/canal/config/dou.toml:110 (veto \bextrato\b) e :113 (salvos só cobrem aviso, edital, chamamento e retificação).
2. **Tirar do Farol, com leitura do Claude no Chrome, a chamada de Birigui, que pede apoio em vez de oferecer.** Ganho: A titular deixa de ver como ouro um edital que custaria dinheiro à associação. Medida: Livro com veredito registrado. Esforço pequeno. Risco: Nenhum; a dispensa é só pelo Claude no Chrome, como manda a regra. Onde: livro L-ff0cfda82019bdcc.
3. **Exigir «Lei nº 13.019» por extenso e barrar tipos Decreto e Mensagem, concurso de procurador e defensor.** Ganho: Corta o ruído visto em 01/01. Medida: L-df580f34395ebce5, L-25c62a68a9bf9be0, L-ceb659925671f003 e L-10fa78c1be7e1d9e barrados. Esforço pequeno. Risco: Decreto que muda a regra das parcerias deve continuar chegando pelo motor do Congresso. Onde: dou.toml:109 (termo 13\.019) e vetos_inicio.
4. **Filtro em camadas: tipo do ato, órgão/estado, público e direção do dinheiro, e só depois o título.** Ganho: Ataca os 90 achados descartados que ainda passam. Medida: Repasse: barrados de 166 para ao menos 210 de 256, com 0 válido perdido. Esforço médio. Risco: Órgão federal com sede em outro estado e edital nacional; só cortar quando o objeto for local. Onde: motor.py (_motivo_entrada) e dou.toml.
5. **Painel de edições: quais foram lidas, quais falharam, quais saíram da fila. Retirar as fontes em zero.** Ganho: Saber, e não supor, que nenhum dia ficou para trás. Medida: Edições perdidas = 0; fontes sem uso retiradas. Esforço médio. Risco: Retirar reserva útil; manter uma. Onde: config e relatório diário do motor. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- achado: 589 achados, 234 livros; 01/01: 31 achados, 22 livros
- motor_fonte: Leitura do Jornal 1.894 achados, 282 leituras, 157 falhas; busca por termo 267 achados, 173 leituras, 143 falhas
- Repasse pelo filtro atual: descartados 166 barrados, 90 passam; barrados entre os bons: L-be75e8f5923c10ce (válido, encerrado) e L-ff0cfda82019bdcc (Farol, falso bom)
- Resumo guardado de L-ff0cfda82019bdcc: «chamada que visa atrair apoio de pessoas jurídicas… com ou sem fins lucrativos»; livro_dados: uf MA, órgão em São Paulo
- dou.toml:109, 110 e 113
- motor_retorno: 1.249 extrato, 179 resultado, 135 município de fora

</details>

### 5 · Câmara Municipal de Goiânia

**Situação: não cumpre** (`camara-goiania-pl`)

> **Nota da revisão:** Este motor também já não cria livro desde 24/12 (R70).

**O que mudou desde 31/12.** Nenhum achado novo em janeiro; o último é de 18/12. O recesso explica parte do silêncio, mas não tudo: três fontes nunca renderam.

As correções de 31/12 (busca de projetos ampliada e regra para só criar livro quando o projeto realmente abre edital) estão no código e ainda não foram usadas em leitura real.

No dia 01/01 a consulta de projetos veio vazia. Ela pede o ano no endereço, e 2027 ainda não tem projeto. É o mesmo defeito da virada do ano.

**Aprendizado.** Há só duas lições escritas, sinal de que o motor quase não é ensinado:

- o PDF do menu do site não é documento oficial do edital;
- projeto aprovado vai para o acompanhamento de leis, e só vira oportunidade quando é sancionado.

No repasse com os filtros de hoje, só 6 de 34 achados descartados seriam barrados pelo título. Mas essa conta não mostra tudo: a regra nova age depois, decidindo se vira livro ou só registro de lei.

O que falta aprender: que nomes de comissões, de vereadores e de matérias de imprensa não são oportunidade, e quais projetos interessam de fato à titular.

**Arquitetura e desenho.** O papel dele, pela R70, é acompanhar leis, não achar editais. O desenho atual mistura os dois. Por isso a medida certa não é «quantos editais», e sim: quantos projetos que afetam associações foram vistos, e em quanto tempo.

Eu separaria em três trilhos:

1) Projetos de lei de interesse do terceiro setor: utilidade pública, fundos, subvenção, parceria. Entram no quadro de leis, com número obrigatório.

2) Emendas impositivas dos vereadores. Este é o dinheiro. Precisa de calendário próprio, com prazos de indicação e de entrega de documentos.

3) Chamamento da própria Câmara. É raro; uma página conferida por dia basta.

E ligaria o motor ao Diário Oficial: a sanção sai lá e hoje é barrada como ato legislativo sem chegar a este motor.

**Ruído.** 166 achados viraram 32 livros, nenhum bom: 16 descartados, 1 encerrado, 15 sem decisão do Claude.

Foi ruído de notícia e de projeto comum virando livro. A cura não é mais veto de palavra. É não criar livro de projeto de lei. Ele fica no acompanhamento até virar lei ou edital.

Gasto inútil de leitura: a página geral do sistema de projetos não mudou em 150 de 154 leituras; a busca no site falhou 85 vezes em 222; chamadas públicas, 73 em 120.

**Cobertura para OSC de Goiás.** Como motor de edital, não perde quase nada, porque a Câmara quase não publica edital para OSC.

Como motor de acompanhamento, está praticamente cego:

- projetos de utilidade pública: 0 em 53 leituras;
- painel de emendas: 0 em 53;
- TransWeb: 0 em 53.

A emenda impositiva municipal é fonte real de dinheiro para OSC de Goiânia e hoje não é vista por este motor. Se as três páginas têm conteúdo e o motor não o enxerga, ou se exigem navegação que ele não faz, está «não conferido»; precisa de uma visita.

**Melhorias propostas**

1. **Consertar ou substituir as três fontes que nunca renderam: projetos de utilidade pública, painel de emendas e TransWeb. Começar por uma visita com o Claude no Chrome.** Ganho: O motor passa a enxergar o que é a razão de ele existir. Medida: Ao menos os projetos de utilidade pública de 2026 listados; comparar com a contagem do site. Esforço médio. Risco: Painel pode ser feito em programa que só abre no navegador. Onde: config/camara-goiania-pl.toml e filtro dos projetos (SUAP).
2. **Calendário das emendas impositivas de Goiânia: abertura, prazo de indicação e prazo de documentos da entidade.** Ganho: Mostra à titular quando procurar o vereador. É dinheiro que não passa por edital. Medida: Datas de 2027 registradas com a fonte. Esforço médio. Risco: Confundir prazo do vereador com inscrição de OSC; rotular de modo claro. Onde: fonte nova neste motor e aviso no quadro de leis, não no Farol como edital comum. **Depende da sua decisão.**
3. **Ler o ano anterior durante janeiro.** Ganho: Projetos de dezembro não somem na virada. Medida: Leitura de 02/01 deixa de vir vazia. Esforço pequeno. Risco: Baixo. Onde: motor.py:385 e a fonte com «&ano=» do toml.
4. **Levar o aviso de sanção visto no Diário Oficial ao acompanhamento de leis.** Ganho: A lei aprovada é avisada no dia da sanção. Hoje nove avisos foram barrados e ninguém viu. Medida: Os nove casos aparecem no quadro de leis. Esforço médio. Risco: Encher o quadro com leis comuns; exigir tema do terceiro setor (R14). Onde: motivo «ato legislativo» no do-goiania e eldorado/base/cerebro/encaminhamento.py:83.
5. **Trocar o órgão «ALEGO» por Câmara de Goiânia nos alvos rotulados errado.** Ganho: Nome certo na ficha. Medida: Nenhum alvo da Câmara com órgão ALEGO. Esforço pequeno. Risco: Nenhum. Onde: config/camara-goiania-pl.toml, alvos f260-captacao-069, 107, 113 e 152.

<details><summary>Evidências</summary>

- achado: 166 achados, 32 livros, último em 18/12/2026; 16 descartar, 1 encerrada, 15 sem decisão do Claude; 0 válido
- motor_fonte: utilidade pública 0/53, painel de emendas 0/53, TransWeb 0/53; projetos geral 150 de 154 sem mudança; busca 85 falhas em 222; chamadas 73 falhas em 120
- Repasse pelo filtro atual: descartados 6 barrados, 28 passam pelo título (a regra de criar livro age depois e não foi medida)
- motor_retorno do do-goiania: 9 barrados por «ato legislativo»
- Consulta sobre vereditos e Farol: nenhum livro bom com achado deste motor

</details>

### 6 · Assembleia Legislativa de Goiás (ALEGO) e Casa Civil

**Situação: cumpre em parte** (`alego-pl`)

> **Nota da revisão:** A proposta de tirar as leis da fila do Claude já está feita desde 24/12 (R70): desde 25/12 este motor não criou nenhum livro. Sobra só exigir o número antes de gravar «em tramitação».

**O que mudou desde 31/12.** 80 achados e 37 livros. Há um no Farol, a inclusão produtiva de famílias (captacao-109, aprovada). A notícia de que a SERINT reabria a janela das emendas impositivas foi aprovada em novembro e já encerrou.

Em 01/01 a consulta de proposições veio vazia, pelo ano no endereço. Mas ela já era zero em 53 leituras, então o defeito é anterior à virada.

O reconhecimento do nome da entidade no título da lei, pendente em 31/12, continua pendente. As correções ainda não passaram por leitura real.

**Aprendizado.** Lições: gabinetes, o programa Probem, requerimentos e concursos não são oportunidade. Concurso já virou veto.

Dos 9 achados descartados que refiz pelo filtro de hoje, 5 seriam barrados e 4 passam. Nenhum bom seria perdido. A amostra é pequena.

27 dos 37 livros não têm decisão do Claude. Sem decisão, o motor não aprende. Este é o motor em que a falta de professor mais pesa.

Falta ensinar a diferença entre três coisas: lei que declara utilidade pública (interessa só à entidade citada), lei que muda regra para todas e emenda que dá dinheiro.

**Arquitetura e desenho.** O motor promete projetos de lei da ALEGO, mas na prática traz leis já publicadas pela Casa Civil (29 achados em 55 leituras) e páginas do site do governo. O caminho dos projetos está cego.

Eu reorganizaria assim:

1) Casa Civil continua como fonte das leis prontas, porque funciona.

2) Projetos da ALEGO por uma consulta que realmente responda. Dados abertos é o caminho natural; hoje está em zero e precisa de visita.

3) Emendas impositivas estaduais como trilho próprio: portaria da SERINT, calendário e manual.

4) Título da lei montado com número, entidade, município e assunto, lidos do PDF.

O mapa de goias.gov.br/administracao parece mais do motor do governo estadual do que deste. Pela R50 (cada lugar num só motor), convém decidir o dono.

**Ruído.** Ruído baixo em quantidade, mas alto em proporção: 2 aprovados contra 8 descartados, e 27 sem decisão.

A maior parte é lei que só declara utilidade pública de uma entidade. Não é lixo para a R14, mas não é oportunidade. O corte certo é de destino: essas leis ficam no quadro de leis, sem livro aguardando o Claude.

Páginas institucionais antigas do mapa do site devem obedecer ao limite de 180 dias já criado.

**Cobertura para OSC de Goiás.** Perde, hoje, tudo o que está em tramitação na ALEGO: proposições 0 em 53 leituras, dados abertos 0, notícias 0, sistema de emendas 0.

Para OSC goiana, o que mais importa ali é a emenda impositiva estadual. A janela de novembro foi vista porque saiu em notícia da SERINT, e não pelo sistema de emendas. Foi sorte, não desenho.

Vários registros do Farol e da base citam a ALEGO como órgão de emendas federais, o que confunde a leitura.

**Melhorias propostas**

1. **Refazer o caminho dos projetos de lei da ALEGO, começando por ver no Chrome como a consulta e os dados abertos respondem.** Ganho: O motor passa a fazer o que o nome promete. Medida: Projetos do terceiro setor listados por mês, comparados com a contagem do site. Esforço médio. Risco: A página pode depender de navegador; se houver bloqueio, não contornar. Onde: config/alego-pl.toml, fontes de proposições e dados abertos.
2. **Trilho das emendas impositivas estaduais: portarias, calendário e manual da SERINT.** Ganho: A titular sabe antes quando a janela de 2027 abre. Medida: Portaria e datas de 2027 registradas no dia da publicação. Esforço médio. Risco: Prazo do deputado lido como prazo de inscrição da OSC. Onde: alego-pl.toml, com destaque no quadro; fonte goias.gov.br/institucional, que já rende. **Depende da sua decisão.**
3. **Montar o título com número, entidade e município lidos do PDF da lei.** Ganho: A titular reconhece a entidade sem abrir o arquivo. Medida: Leis de utilidade pública com entidade no título: 95%. Esforço pequeno. Risco: Nome cortado por quebra de linha. Onde: regra de título em alego-pl e leitura do PDF.
4. **Mandar a lei de utilidade pública direto ao quadro de leis, sem criar livro na fila do Claude, e exigir número para registrar «em tramitação».** Ganho: Libera a fila do Claude para editais. Medida: Livros deste motor sem decisão caem de 27 para perto de zero. Esforço pequeno. Risco: Lei que cria fundo ou programa precisa continuar virando aviso. Onde: eldorado/base/cerebro/encaminhamento.py:83-94. **Depende da sua decisão.**
5. **Ler também o ano anterior em janeiro.** Ganho: Projetos de dezembro não desaparecem. Medida: Leitura de 02/01 com itens de 2026, depois que a fonte for consertada. Esforço pequeno. Risco: Baixo. Onde: motor.py:385 e fonte com «?ano=».

<details><summary>Evidências</summary>

- achado: 80 achados, 37 livros; 8 descartar, 2 válido, 27 sem decisão; captacao-109 no Farol
- L-3ac58797b318ca1d: notícia da SERINT sobre a janela de emendas de 2026, válida, encerrada em 09/11/2026
- motor_fonte: Casa Civil 29 achados em 55 leituras; proposições, dados abertos, notícias e sistema de emendas 0 em 53
- Repasse pelo filtro atual: descartados 5 barrados, 4 passam; 0 bom perdido
- encaminhamento.py:83-94 (ato_legislativo)

</details>

### 7 · Congresso Nacional

**Situação: cumpre em parte** (`congresso-nacional`)

> **Nota da revisão:** A proposta de só criar livro para edital já está feita desde 24/12 (R70): desde 25/12 não nasceu livro daqui. Os 125 livros citados são antigos.

**O que mudou desde 31/12.** 186 achados e 125 livros. Nenhum aprovado e nenhum no Farol: 63 descartados, 1 arquivado, 118 excluídos, 7 aguardando. Como ele é motor de acompanhar leis, isso não é fracasso por si só. Mas 125 livros de um motor que não busca edital mostram que o destino está errado.

O filtro das notícias do Senado entrou em 31/12 e ainda não foi usado em leitura real.

Em 01/01 as quatro fontes do Senado vieram vazias, pelo ano de 2027 no endereço.

**Aprendizado.** É o motor com mais endereços marcados como frios: quatro, entre Câmara, Congresso e Senado. Pela R134 eles vão para o fim da fila, sem bloqueio. Isso economiza, mas não ensina o que presta.

Das 20 lições, ainda não viraram filtro:

- notícia de crédito extraordinário, «vai à sanção» ou «vai à promulgação»;
- páginas de serviços de outros estados no portal gov.br;
- informativos da Comissão de Orçamento, que devem ir ao calendário;
- «apresentação de emendas» é prazo de parlamentar, não inscrição de OSC;
- acompanhar o plano de 2027 do Fundo Nacional sobre Mudança do Clima.

No repasse, só 13 de 72 achados descartados seriam barrados na entrada. Os outros 59 passam pelo filtro de título. Parte deles hoje pode ser desviada para o quadro de leis; isso o repasse não mede.

**Arquitetura e desenho.** O desenho precisa separar duas saídas: lei e dinheiro.

1) Lei: proposta que muda a vida das OSCs. Precisa de número, situação e data. Só cria aviso quando a situação muda.

2) Dinheiro: orçamento, emendas e as cartilhas do Transferegov. Isso é calendário e orientação, não edital.

Notícia não deveria criar livro em nenhum caso. Ela só serve para atualizar uma proposta que já tem número.

Há leitura repetida: o mapa do gov.br (38 achados) também é lido por outros motores, como o do governo federal e o de editais incentivados. Pela R50, um só deve ser dono.

A consulta da Câmara olha de ontem até hoje. Se falhar um dia, pode deixar buraco. Se a fila de repetição cobre esse caso, está «não conferido». Uma janela de sete dias resolveria de modo simples, pois item repetido já é reconhecido.

**Ruído.** O ruído vem de notícia e de projeto comum tratados como oportunidade. Exemplos: medida provisória de defesa civil (L-dbc59222060b4bc0), promulgação de emenda constitucional (L-51a27aa6b16a5941), projeto sobre habitação (L-f1a8939b27fb8333).

Atenção a um caso diferente: o PL 6245/2026, que altera a Lei 13.019 (L-2fde46a7e10bcd9f), foi descartado como edital, e com razão. Mas é justamente o tipo de lei que este motor existe para acompanhar. Precisa aparecer no quadro de leis. Se aparece, está «não conferido».

Corte: nada vira livro sem ser edital ou chamamento. Com isso, praticamente todo o ruído deste motor sai da fila do Claude sem perda.

**Cobertura para OSC de Goiás.** Não há edital bom que se possa apontar como perdido por ele. O papel é outro.

Como vigia de leis, enxerga Câmara e Senado razoavelmente: notícias do Senado 28 achados, sociedade civil 13, Câmara OSC 10, sem fins lucrativos 9. Zeradas: TCU, Tesouro e uma das fontes do Senado sobre OSC.

Falta o que mais ajuda uma OSC goiana: o calendário das emendas federais de 2027 e a relação de programas abertos a entidades no Transferegov. Se outro motor já cobre os programas, o correto é ligar os dois, e não ler duas vezes.

**Melhorias propostas**

1. **Só criar livro quando for edital ou chamamento. Todo o resto vai ao quadro de leis, com número obrigatório.** Ganho: Tira da fila do Claude quase todos os 125 livros deste tipo, nenhum aprovado até hoje. Medida: Livros novos por mês deste motor perto de zero; propostas no quadro com número: 100%. Esforço pequeno. Risco: Programa federal anunciado só em notícia; a fonte do Transferegov e o DOU cobrem. Onde: config/congresso-nacional.toml (cria_livro_se, hoje usado na Câmara) e eldorado/base/cerebro/encaminhamento.py:83-94. **Depende da sua decisão.**
2. **Em janeiro ler o ano anterior nas quatro fontes do Senado, e usar janela de sete dias na Câmara.** Ganho: Nenhuma proposta de fim de ano se perde. Medida: Leitura de 02/01 com itens; nenhum dia sem cobertura. Esforço pequeno. Risco: Baixo; repetidos já são reconhecidos. Onde: motor.py:385 e congresso-nacional.toml.
3. **Calendário das emendas federais: Comissão de Orçamento, prazos de indicação e de cadastro da entidade.** Ganho: Transforma informativo ignorado em aviso útil à titular. Medida: Datas de 2027 registradas com fonte e rótulo «prazo do parlamentar». Esforço médio. Risco: Prazo do parlamentar virar prazo de inscrição, erro que já ocorreu. Onde: fontes de comunicados da comissão, que já rendem (11 achados). **Depende da sua decisão.**
4. **Deixar o mapa do gov.br em um único motor.** Ganho: Menos leitura repetida e menos livro duplicado. Medida: Um só motor com esse endereço. Esforço pequeno. Risco: Cada motor filtra de modo diferente; juntar os termos antes de tirar. Toca a R50. Onde: congresso-nacional.toml e os motores governo-federal e empresas-editais-incentivados. **Depende da sua decisão.**
5. **Acompanhar por número as propostas que mexem na Lei 13.019, começando pelo PL 6245/2026, e corrigir o órgão «ALEGO» do alvo federal.** Ganho: A titular vê cedo mudança de regra que atinge todas as OSCs. Medida: PL 6245/2026 presente no quadro com situação atualizada. Esforço pequeno. Risco: Nenhum relevante. Onde: lista de acompanhamento do quadro de leis; alvo f260-captacao-200.

<details><summary>Evidências</summary>

- achado: 186 achados, 125 livros; 63 descartar, 1 arquivar; 118 excluídos, 7 aguardando; 0 válido, 0 Farol
- motor_fonte: mapa gov.br 38, notícias do Senado 28 em 118 leituras, cartilhas Transferegov 25, sociedade civil 13, comissão de orçamento 11; zero em TCU, Tesouro e Senado OSC
- Repasse pelo filtro atual: descartados 13 barrados, 59 passam na entrada
- Em 01/01 as quatro fontes do Senado com «?ano={hoje:%Y}» vieram com «suspeita: nenhum item na resposta»
- Livros citados: L-dbc59222060b4bc0, L-2fde46a7e10bcd9f, L-51a27aa6b16a5941, L-f1a8939b27fb8333

</details>

### 8 · Judiciário (TJGO, CNJ e Justiça Federal em Goiás)

**Situação: cumpre em parte** (`judiciario-tjgo`)

**O que mudou desde 31/12.** Os filtros foram reescritos em 31/12, mas ainda não entraram em nenhuma leitura. A leitura de 01/01 foi de madrugada, antes da implantação do meio-dia. O efeito só aparece a partir de 02/01 (não conferido). Nos testes que fiz sem rede, os filtros novos ainda barram títulos bons e deixam passar alguns ruins.

**Aprendizado.** É o motor com mais lições do Claude neste grupo: 44. O que elas ensinaram: muita página é notícia velha, resultado, edital de outro estado ou edital já encerrado. Parte virou filtro em 31/12. Ainda não entraram três lições: exigir o site do próprio órgão como prova, levar «comarca de…» ao tribunal do estado certo e juntar repetidos pelo número do edital. Também falta a lição do calendário: as mesmas comarcas abrem todo ano, quase nos mesmos meses, e o motor não guarda isso. Hoje a lição fica escrita, mas não muda o filtro sozinha.

**Arquitetura e desenho.** O desenho atual não serve bem para este tribunal. As páginas próprias do TJGO recusam o robô quase sempre. Quem trabalha de verdade são duas buscas abertas na internet, com perguntas genéricas. O melhor desenho tem três pernas. Primeira: buscas com o nome de cada comarca e do ano, porque os editais em PDF aparecem nos buscadores mesmo com o site fechado. Segunda: um calendário por comarca, que aumenta a atenção no mês em que ela costuma abrir. Terceira: as páginas do TJGO na lista que o Claude lê no Chrome, caminho que já existe para outros sites. Não se deve tentar furar o bloqueio. Além disso, o motor põe «Tribunal de Justiça de Goiás» como órgão em quase tudo o que acha, mesmo quando o edital é do Ministério Público Federal.

**Ruído.** O motor levou 123 livros. Dos 72 já decididos, 41 foram descartados, 18 estavam encerrados, 8 foram arquivados e 5 valeram. O ruído vem das buscas abertas, que trazem comarcas de Mato Grosso, Paraíba e Rio Grande do Norte, e de editais antigos do próprio TJGO. Dos 110 livros com o TJGO como órgão, 68 não têm nenhum endereço do TJGO. Cortes seguros: reconhecer o tribunal de outro estado pelo endereço, recusar leilão, citação e interdição, e pôr a trava de Goiás também nas fontes do CNJ. Nenhum desses cortes tira edital goiano.

**Cobertura para OSC de Goiás.** Em 2026 houve editais em Itaberaí, Caldas Novas, Cocalzinho, Alexânia, Anápolis, Rio Verde, Serranópolis, Goiatuba, Jaraguá e Goiânia. Não encontrei livro de Cocalzinho, Alexânia e Goiatuba. O de Jaraguá chegou ao sistema em 09/11 por outro motor e a este em 12/12, depois do prazo de 02/11. Caldas Novas deu certo: ficou no Farol de 16/11 até o prazo de 18/12. Já Ipameri e Catalão receberam o veredito «fora do território», porque a régua olhava só Goiânia. Para servir a OSCs de todo o estado, isso precisa mudar. Atenção a janeiro: em 2026 a Vara de Execução Penal de Goiânia recebeu projetos de 09 a 30/01. Busquei em 01/01/2027 e ainda não achei o edital de 2027. Faltam também o Tribunal do Trabalho e o Tribunal Eleitoral de Goiás, que doam computadores, móveis e veículos a entidades.

**Melhorias propostas**

1. **Trocar as duas buscas genéricas por uma roda de buscas por comarca e por ano, algumas por dia, começando por Goiânia em janeiro** Ganho: Achar os editais das comarcas mesmo com o site do tribunal fechado ao robô Medida: Das 10 comarcas com edital de 2026 listadas, quantas viram livro; meta 9 de 10 Esforço médio. Risco: Mais buscas por dia; repartir as comarcas pela semana Onde: eldorado/motores/canal/config/judiciario-tjgo.toml, fontes de metabusca.
2. **Pôr as páginas de notícias, editais e diário do TJGO na lista lida pelo Claude no Chrome** Ganho: Ler a fonte oficial sem contornar bloqueio Medida: Editais do TJGO achados na página oficial por mês; hoje 281 falhas em 281 leituras nas notícias Esforço médio. Risco: Aumenta o trabalho diário do Claude; toca a R70, pois o motor passaria a ter dois papéis Onde: judiciario-tjgo.toml (bloco claude) e paginas_do_claude em eldorado/base/cartorio/analise_externa.py, que hoje só aceita motor inteiro com papel claude (R70). **Depende da sua decisão.**
3. **Calendário por comarca: guardar o mês em que cada uma abriu e reforçar a busca um mês antes** Ganho: Chegar no começo do prazo; as janelas duram de duas a quatro semanas Medida: Dias entre a abertura e a chegada do livro; em Jaraguá chegou 40 dias depois do fim Esforço médio. Risco: A comarca pode mudar o mês; o calendário só reforça, nunca desliga a busca Onde: Cérebro (aprendizado, por evento) e consultas do motor.
4. **Consertar os filtros: aceitar «Chamamento Público nº», «habilitação de entidades», «recebe projetos», «abre edital para entidades» e «concurso de projetos»; recusar leilão, citação e interdição** Ganho: Não perder o edital pelo jeito de escrever o título Medida: Trava com os títulos testados neste parecer: todos os bons passam e os ruins caem Esforço pequeno. Risco: Algum ruído novo de «recebe projetos»; exigir a palavra entidade ou projeto social junto Onde: judiciario-tjgo.toml, léxicos das fontes SJGO (avisos e notícias), notícias e editais publicados do TJGO.
5. **Dizer o órgão certo em cada fonte e deixar o órgão vazio quando o endereço for de outra casa** Ganho: Acaba o edital do Ministério Público Federal com o nome do TJGO na tela Medida: Livros com órgão TJGO e sem endereço do TJGO: hoje 68 de 110; meta zero nos novos Esforço pequeno. Risco: Baixo; o órgão vazio é completado depois na análise Onde: eldorado/motores/canal/motor.py, CfgFonte (107-146) e montagem do achado (perto da linha 1765).
6. **Trava de Goiás nas fontes do CNJ e recusa pelo endereço do tribunal de outro estado (tjmt, tjrn e outros)** Ganho: Menos livros de outros estados na fila do Claude Medida: Livros descartados de outro estado por mês Esforço pequeno. Risco: Um programa nacional do CNJ não pode cair; manter a exceção «goiás e nacional» Onde: judiciario-tjgo.toml, léxico próprio das fontes reunidas.
7. **Edital de comarca goiana deixa de ser descartado por não ser de Goiânia; a tela diz quais municípios ele atende** Ganho: Serve às OSCs de todo o estado, como o pedido manda Medida: Editais de comarca goiana com veredito «fora do território»: meta zero Esforço médio. Risco: Mais livros no Farol que não servem a quem é de Goiânia; por isso a marca do município Onde: Régua de território da análise externa (R30 e R38). **Depende da sua decisão.**
8. **Criar fontes para os bens doados pelo Tribunal do Trabalho (TRT-18) e pelo Tribunal Eleitoral de Goiás** Ganho: Computadores, móveis e veículos para entidades Medida: Avisos de doação achados por semestre Esforço pequeno. Risco: Os endereços precisam ser conferidos ao vivo antes (não conferido) Onde: judiciario-tjgo.toml, novas fontes.

<details><summary>Evidências</summary>

- Livros e vereditos: biblioteca.db, achado por motor × veredito (g8_q.py): 123 livros; 41 descartar, 18 encerrada, 8 arquivar, 5 valido, 51 sem veredito
- Falhas por fonte: cerebro.db, motor_fonte: notícias 281/281, Diário 275/275, editais publicados 273/274, TRF1 DSpace 159/175
- Livros por fonte: buscas abertas 66 e 37, pesquisa focada 24, editais publicados 18 (um livro pode vir de mais de uma)
- Passaram pelo Farol alguma vez: 13 livros do motor (tabela passagem, para='farol')
- Órgão: 110 livros com órgão TJGO, 68 sem tjgo.jus.br nos links
- L-339b1ac4add060f9: edital do MPF em Goiás, no Farol, com o órgão TJGO
- L-d0db9024a60f8b46 (Caldas Novas): Farol de 16/11 a 19/12/2026; L-7b05737b9b9b3679 (Ipameri) e L-5a2f6d55e64b2e31 (Catalão): «fora_do_territorio»
- Tempo de leitura desde 20/12: média 402 s, máximo 1.231 s
- Lições: LICOES-POR-MOTOR.md, 44
- Cobertura: WebSearch de 01/01/2027, PDFs de 2026 indexados em tjgo.jus.br; edital 01/2027 da VEP de Goiânia não encontrado

</details>

### 11 · Ministério Público de Goiás

**Situação: cumpre em parte** (`mpgo-destinacao`)

**O que mudou desde 31/12.** Em 31/12 o motor passou a exigir título de edital nas notícias e a finalidade foi reescrita. A leitura de 01/01 abriu todas as fontes, mas ainda com a regra antiga e sem achado. O efeito do conserto é não conferido. O endereço de notícias que dava erro já voltou a abrir.

**Aprendizado.** Recebeu 15 lições do Claude. A principal virou filtro: só interessa título de edital, não notícia de operação ou denúncia. Duas não entraram: não seguir documento de outro assunto dentro da página e não tirar prazo de um ato vizinho. Por isso alguns livros ganharam como «edital» uma lista de promotorias ou um processo de outro tema.

**Arquitetura e desenho.** O desenho serve: o site abre e as notícias são a melhor porta. Dois pontos mudam. O recorte do título gruda a data, a hora e a área no texto, e isso atrapalha o filtro e a tela. E o motor, ao procurar o edital oficial, pega qualquer PDF da página. Ele deve aceitar só o PDF cujo nome ou texto do link fale de edital, cadastro ou do programa Destina. O roteiro do COMPOR já está no Farol e não precisa de novo motor.

**Ruído.** São 43 livros. Dos 11 decididos, 9 foram descartados, 1 arquivado e 1 valeu; 39 estão excluídos. O ruído vem de notícias comuns e de documentos errados: o mesmo PDF de outro assunto (RCPJ 17/2024) aparece como edital oficial em 4 livros, e a lista das promotorias em 2. O filtro de 31/12 corta as notícias; falta cortar o PDF alheio.

**Cobertura para OSC de Goiás.** O edital principal, o cadastro do COMPOR (01/2026), está no Farol, mas outro motor o achou antes. Faltam os editais das Promotorias do interior, que saem com outras palavras. O filtro novo barra «MPGO recebe projetos de entidades para o Destina» e «Promotoria de Anápolis seleciona projetos sociais». Também barra o Fundo Estadual de Direitos Difusos. E um chamamento bom cai se o título disser quando sai o resultado.

**Melhorias propostas**

1. **Aceitar só documento que fale de edital, cadastro ou Destina ao procurar o oficial** Ganho: Acaba o PDF errado como edital e o prazo de outro ato Medida: Livros novos com PDF alheio como oficial: hoje 7 dos 9 oficiais são errados ou de outro assunto pelo nome do arquivo; meta zero Esforço pequeno. Risco: Um edital com nome de arquivo estranho fica sem oficial; vale então o texto do link Onde: mpgo-destinacao.toml l.83 (seguir_oficial) e a escolha do link oficial em motor.py.
2. **Limpar data, hora e área do começo do título antes do filtro** Ganho: Título limpo na tela e comparação correta entre livros Medida: Títulos começando por data: meta zero nos novos Esforço pequeno. Risco: Muda a identidade do livro; conferir para não criar repetidos Onde: Recorte das notícias em mpgo-destinacao.toml e motor.py.
3. **Ampliar as palavras: recebe projetos, seleciona projetos, habilitação, Fundo de Direitos Difusos; e vetar «resultado» só quando ele for o assunto do título** Ganho: Pega editais das Promotorias do interior Medida: Trava com os títulos testados; editais de Promotorias achados por trimestre Esforço pequeno. Risco: Algumas notícias a mais; exigir entidade ou projeto junto Onde: mpgo-destinacao.toml l.46.
4. **Busca por Promotoria das maiores cidades goianas mais a palavra edital ou destinação** Ganho: Alcança o interior, que não sobe para a capa do site Medida: Cidades com ao menos um edital achado no ano Esforço médio. Risco: Ruído das buscas abertas; exigir o endereço do MP-GO Onde: mpgo-destinacao.toml, nova fonte de metabusca.

<details><summary>Evidências</summary>

- 43 livros; 9 descartar, 1 valido, 1 arquivar, 32 sem veredito; 39 excluídos (g8_q.py, biblioteca.db)
- Notícias: 77 leituras, 29 falhas antigas, 29 achados (motor_fonte)
- PDF oficial: 11_51_18_184_RCPJ_17de2024.pdf em 4 livros, Lista_das_Promotorias em 2; só 9 dos 43 têm oficial
- Passaram pelo Farol: 2 livros; hoje captacao-196
- Teste sem rede do léxico com o código atual (g8_lex.py)
- Regra gravada na última leitura 8e39d3629e00, regra atual 3efd77be5939
- LICOES-POR-MOTOR.md: 15 lições; 106 execuções em dezembro

</details>

### 12 · Ministério Público do Trabalho em Goiás

**Situação: não cumpre** (`mptgo-destinacao`)

**O que mudou desde 31/12.** Em 31/12 foram mudados o pedido à lista de editais e o modo de separar cada edital pelo número. A última leitura foi às 03:27 de 01/01 (horário universal), antes da implantação: a lista voltou sem nenhum item. Falta ver a leitura de 02/01 (não conferido).

**Aprendizado.** Não tem nenhuma lição do Claude. O motivo é simples: quase nada chegou a ele. Os 30 editais lidos em outubro caíram todos num livro só, que foi descartado em 02/11. O sistema aprendeu uma coisa errada: que aquilo já foi entregue. A lição certa, «um número de edital, um livro», entrou no código em 31/12, mas só vale para o que for lido de novo.

**Arquitetura e desenho.** O alvo está certo: a lista oficial de editais da Procuradoria em Goiás. O problema é a ponte. O motor faz um pedido técnico que o site mudou, e a lista vazia passou meses como «sem mudança». Foram 105 de 124 leituras assim. É preciso uma segunda porta: a página de notícias e a de doações do mesmo órgão, que abrem como página comum. Assim, se a lista quebrar de novo, o motor não fica cego. Os 30 editais antigos precisam ser liberados uma vez para nova entrega.

**Ruído.** São 13 livros. Dos 7 decididos, 6 foram descartados e 1 valeu. O ruído é baixo em número; o defeito é falta, não excesso. Um tipo ainda passa: a notícia de dinheiro já entregue, como «destina R$ 300 mil a entidades». Basta recusar a frase com valor quando não houver edital, inscrição ou cadastro.

**Cobertura para OSC de Goiás.** Perdeu o Edital de Desfazimento 1/2026, de bens do MPT em Goiás, que teve fase para associações em março de 2026. Perdeu também o chamamento para associações e cooperativas de catadores. O filtro barra «habilitação de projetos sociais» e «seleção de projetos sociais». O cadastro nacional de reversões está no Farol, e é o único bom resultado do motor.

**Melhorias propostas**

1. **Conferir ao vivo a lista em 02/01 e, se vier vazia, consertar o pedido** Ganho: Volta a única fonte oficial completa Medida: Itens lidos por dia na lista: hoje zero, meta cerca de 30 Esforço pequeno. Risco: O site pode mudar outra vez; por isso a segunda porta Onde: mptgo-destinacao.toml, cadeia e l.39.
2. **Liberar uma vez os 30 editais presos no livro descartado, para virarem um livro cada** Ganho: Recupera o que se perdeu e mostra quais ainda estão abertos Medida: Número de editais distintos com livro próprio: hoje zero dos 30 Esforço pequeno. Risco: Muitos estarão encerrados e vão ao arquivo; é a decisão F, em aberto Onde: Registro de entregues no Cérebro (motor_entregue), por evento; livro L-69f00759c23ac762. **Depende da sua decisão.**
3. **Segunda porta: notícias e a página de doações e convênios da Procuradoria em Goiás** Ganho: Pega desfazimento de bens e chamamento de catadores Medida: Os dois editais de 2026 citados passam no filtro e viram livro no teste Esforço pequeno. Risco: Notícia comum; filtrar por edital, doação, desfazimento e chamamento Onde: mptgo-destinacao.toml, nova fonte de página.
4. **Abrir o filtro para habilitação e seleção de projetos sociais e recusar notícia de valor já destinado** Ganho: Menos perda e menos notícia Medida: Trava com os títulos testados Esforço pequeno. Risco: Baixo Onde: mptgo-destinacao.toml l.83-86.
5. **Aposentar ou ler pelo Claude o Sistema de Destinações, que quase nunca abre** Ganho: Menos tempo gasto em falha Medida: 200 falhas em 216 leituras; meta zero leitura inútil Esforço pequeno. Risco: Perder fonte se ela voltar; manter uma tentativa por semana Onde: mptgo-destinacao.toml, fonte do Sistema de Destinações.

<details><summary>Evidências</summary>

- Lista: 124 leituras, 105 sem mudança, assinatura de página vazia (e3b0c442), situação «suspeita: nenhum item na resposta» em 01/01 às 03:27Z (motor_assinatura e motor_fonte)
- 13 livros; 6 descartar, 1 valido, 6 sem veredito (biblioteca.db)
- Sistema de Destinações: 200 falhas em 216 (motor_fonte)
- L-69f00759c23ac762 descartado em 02/11; 44 registros em motor_entregue
- Passou pelo Farol: 1 livro, L-b9cfa19c7c4b36f6
- Regra gravada 2e4af66d2408, atual 71a0993e8008
- WebSearch de 01/01/2027: Edital de Desfazimento 1/2026 e chamamento de catadores, no site prt18.mpt.mp.br
- 143 execuções em dezembro

</details>

### 13 · Ministério Público da União (MPF, CNMP e MPDFT)

**Situação: não cumpre** (`mpu-destinacao`)

**O que mudou desde 31/12.** Em 31/12 o ponto de leitura das duas páginas do MPF em Goiás foi corrigido. Nas cópias guardadas para teste, a região nova tem texto. Ainda não houve leitura com ela (não conferido). Um conserto anterior, de 25/12, não bastou: em 26/12 as duas páginas voltaram a ser guardadas vazias.

**Aprendizado.** Recebeu 5 lições do Claude, pouco para 40 descartes. Elas dizem o óbvio que o filtro não aplica: edital de São Paulo ou do Amapá não serve a Goiás. Isso não virou regra. Os 50 achados barrados por serem «edital de ano anterior» mostram que o freio de data funciona. O que não funciona é o freio de lugar.

**Arquitetura e desenho.** O motor olha para o lado errado. As duas páginas de Goiás, que são a razão dele existir, vieram vazias em quase todas as leituras. Enquanto isso, o mapa do site inteiro do MPF trouxe editais de outras unidades. O desenho deve se inverter: Goiás primeiro, com a unidade lida direto, e o mapa nacional só para endereços de Goiás ou de alcance nacional. A unidade está escrita no próprio endereço, então o corte é exato.

**Ruído.** São 71 livros: 40 descartados, 3 arquivados, 2 encerrados e nenhum válido; 26 sem veredito. Só 8 têm no endereço a unidade de Goiás; 18 são de São Paulo e 16 do Amapá. O mapa do site responde por 41 livros. Recusar endereço de unidade de outro estado tiraria ao menos 40 dos 71 e nenhum edital goiano.

**Cobertura para OSC de Goiás.** O edital 18/2025 do MPF em Goiás, de cadastro permanente de entidades, chegou por este motor, mas os dois livros foram excluídos. Quem o levou ao Farol foi o motor do Judiciário. Também passou o edital de doação de bens 1/2025. Não encontrei edital de 2026 do MPF em Goiás. O filtro barra «seleciona entidades para receber recursos» e «MPF abre inscrições». O Ministério Público Militar não tem fonte; vale mais pôr uma busca do que um motor novo.

**Melhorias propostas**

1. **Recusar endereço de unidade do MPF de outro estado, mantendo Goiás e as páginas nacionais** Ganho: Corta mais da metade do ruído sem perder edital goiano Medida: Livros de outras unidades: 40 de 71 hoje; meta zero Esforço pequeno. Risco: Chamada nacional publicada por outra unidade; deixar passar se o título disser «nacional» Onde: mpu-destinacao.toml l.97-102, vetos_endereco (/unidades/pr-XX/ diferente de pr-go).
2. **Conferir em 02/01 se as duas páginas de Goiás vêm com texto** Ganho: Volta a enxergar Goiás Medida: Assinatura diferente da vazia e pelo menos um item lido Esforço pequeno. Risco: Se vier vazia, usar o navegador completo para essas duas páginas Onde: mpu-destinacao.toml l.24 e 31.
3. **Ampliar o filtro: seleciona, habilitação, abre inscrições, abre cadastro, sempre com entidades, instituições ou projetos** Ganho: Não perder edital pelo verbo do título Medida: Trava com os títulos testados Esforço pequeno. Risco: Só fazer junto com o corte por unidade, para não aumentar ruído Onde: mpu-destinacao.toml l.97-102.
4. **Edital de cadastro permanente só sai quando o órgão o revoga; o ano antigo no número não pode excluí-lo** Ganho: Não repetir o que houve com o edital 18/2025 Medida: Trava com o edital 18/2025: fica vivo e com o órgão certo Esforço médio. Risco: Cadastro antigo já fechado pode ficar; reconferir a cada trimestre. É a decisão E, em aberto Onde: Filtro de ano na porta e aceita_continuo no léxico. **Depende da sua decisão.**
5. **Filtro próprio para o MPDFT (só o Entorno goiano) e uma busca pelo Ministério Público Militar** Ganho: Menos notícia do Distrito Federal e uma fonte que falta Medida: Livros do MPDFT aceitos sobre entregues Esforço pequeno. Risco: Baixo Onde: mpu-destinacao.toml, fontes do MPDFT.

<details><summary>Evidências</summary>

- 71 livros: 40 descartar, 3 arquivar, 2 encerrada, 0 valido, 26 sem veredito (biblioteca.db)
- Unidade no endereço: pr-sp 18, pr-ap 16, pr-go 8, pr-pi 2, outras 5, sem unidade 22 (consulta ao link de divulgação)
- Por fonte: mapa www.mpf.mp.br 41 livros; bens para doação 6
- Páginas de Goiás: 124 de 130 e 129 de 130 sem mudança, assinatura vazia gravada em 26/12 (motor_assinatura)
- Cópias de teste com texto em #content: testes/paginas/ministerios-publicos/9f28ac412f48.html e a5c9af82cdc7.html
- L-8648ae3ee58d9870 e L-749ecb0a34c8aad1 excluídos; L-339b1ac4add060f9 no Farol pelo motor 8
- Regra gravada 98958a268e17, atual 8978d728de8
- Passaram pelo Farol alguma vez: 3; hoje: 0 atribuídos a este motor
- LICOES-POR-MOTOR.md: 5

</details>

### 14 · Tribunal de Contas dos Municípios de Goiás

**Situação: não cumpre** (`tcm-go`)

**O que mudou desde 31/12.** Passou a ter a tarefa clara de vigia: avisar mudança de norma sobre parcerias e emendas, sem criar livro. A lista de palavras foi trocada. Em 01/01 as 5 fontes abriram, mas ainda com as palavras antigas. Nenhum aviso com a regra nova foi visto (não conferido).

**Aprendizado.** Não tem lição nenhuma. É natural em parte: o Claude julga livros, e este motor não deve fazer livros. Mas isso o deixa sem professor. A solução é medir de outro jeito: quantas normas importantes saíram e quantas ele avisou. Hoje ninguém registra isso.

**Arquitetura e desenho.** Para achar edital, este motor não serve, e está certo que não sirva: o tribunal quase não abre edital para OSC. O valor dele é avisar mudança de regra que afeta emenda e parceria com prefeitura. Falta o fim do caminho. O aviso é barrado na porta, porque não é livro, e apagado na passagem seguinte. Ou seja, mesmo quando acerta, ninguém vê. Os três motores de contas usam a mesma lista de palavras e podem partilhar uma configuração só, continuando os três na Bússola. Este ainda é lento: gastou 888 segundos na última leitura.

**Ruído.** Foram 7 livros na vida, 4 descartados e 5 excluídos, todos de antes de ele virar vigia. Agora não cria livro, então o ruído na fila tende a zero. Nos testes, a lista nova ainda deixaria passar «celebra parceria com a universidade». Basta exigir, junto de «parceria», a palavra entidade, OSC, emenda ou a lei das parcerias (MROSC).

**Cobertura para OSC de Goiás.** Existe norma que interessa: a Instrução Normativa 02/2025, sobre prestação de contas de parceria. Não há registro de aviso dela. O filtro barra a forma curta «IN nº 010/2026», muito usada, e «Resolução Administrativa». Também barra doação de bens do tribunal, o único tipo de oportunidade direta que ele poderia trazer. Edital perdido deste tribunal: nenhum encontrado.

**Melhorias propostas**

1. **Dar um lugar na tela aos avisos dos três tribunais: título, data e link por 30 dias** Ganho: Sem isso o motor trabalha e ninguém vê Medida: Avisos vistos por mês; hoje zero Esforço médio. Risco: Toca a R35 (sem cópia de site): guardar só título, data e link. É a decisão G, em aberto Onde: eldorado/base/cartorio/leitura_efemera.py:45-98 e eldorado/base/cerebro/pertinencia.py:33-34. **Depende da sua decisão.**
2. **Aceitar a forma curta «IN nº» e «Resolução Administrativa», e exigir OSC, emenda ou MROSC junto de «parceria» e «prestação de contas»** Ganho: Avisa a norma certa e corta o convênio comum Medida: Trava com os títulos testados Esforço pequeno. Risco: Baixo Onde: tcm-go.toml l.66-67.
3. **Deixar doação ou desfazimento de bens para entidade virar livro** Ganho: Aproveita a única oportunidade direta do tribunal Medida: Editais de bens achados por ano Esforço pequeno. Risco: Toca a R70, que separa vigia de busca Onde: tcm-go.toml, cria_livro_se. **Depende da sua decisão.**
4. **Corrigir o estado do motor de BR para GO e limitar o tempo de leitura** Ganho: Dado certo e ciclo mais leve Medida: Tempo médio: hoje 210 s, máximo 888 s; meta 120 s Esforço pequeno. Risco: Cortar fonte lenta; a que sobrar fica para o próximo acionamento Onde: tcm-go.toml (uf) e tempo máximo do motor.

<details><summary>Evidências</summary>

- 7 livros, 4 descartar, 5 excluídos; últimas entregas em 11/11 (biblioteca.db)
- Falhas: portal, comunicação e normas 49 de 90; acesso à informação 56 de 97; Escola 24 de 71 (motor_fonte)
- Leitura de 01/01 das 03:27 às 03:42Z: 5 fontes, 888 s
- Regra gravada 11354f6adaf7, atual 405bce20e2f0
- LICOES-POR-MOTOR.md: 0
- IN 02/2025 achada por WebSearch; o conteúdo da RN 02/2026 é não conferido
- Teste sem rede do léxico (g8_lex.py)

</details>

### 15 · Tribunal de Contas do Estado de Goiás

**Situação: não cumpre** (`tce-go`)

**O que mudou desde 31/12.** Ganhou a mesma tarefa de vigia e a mesma lista de palavras do TCM. Abre as 5 fontes sem falha e é rápido. A leitura de 01/01 ainda usou a regra antiga; o efeito da nova é não conferido.

**Aprendizado.** Nenhuma lição e um único achado na vida: uma página de assinatura do diário, descartada. O motor nunca foi posto à prova. O melhor professor para ele é a norma que já existe: a Resolução Normativa 4/2025, sobre parcerias com entidades. Ela deve virar teste: se o filtro não a avisa, está errado.

**Arquitetura e desenho.** É o mais saudável dos três por dentro: abre sempre, em cerca de 33 segundos. Falha no que procura. A página de atos ficou «sem mudança» em 52 de 53 leituras. O endereço da resolução citada fica em outro sistema do tribunal, o de normas (gnoi). Vigiar esse catálogo direto é melhor que vigiar a capa. Como nos outros dois, o aviso hoje é apagado antes de alguém ver.

**Ruído.** Praticamente zero: 1 achado, 1 descarte. O risco é o inverso, o silêncio. Com a lista nova, o único ruído visto nos testes foi «celebra parceria com a UFG». Exigir OSC, entidade ou emenda junto resolve.

**Cobertura para OSC de Goiás.** Não perde edital de OSC conhecido, porque não achei nenhum deste tribunal. Perdeu a norma que mais importa a quem recebe dinheiro do Estado: a resolução sobre parcerias com entidades. O motor antigo não a avisou. Doação de bens do tribunal também seria barrada pelo filtro.

**Melhorias propostas**

1. **Vigiar o catálogo de normas do tribunal (gnoi), pelo número da última resolução** Ganho: Vê a norma no dia em que sai, e não a capa Medida: Resoluções do ano lidas sobre publicadas; a RN 4/2025 passa no teste Esforço médio. Risco: O catálogo pode não abrir ao robô (não conferido); manter a página atual Onde: tce-go.toml, fonte de atos normativos.
2. **Trava com a RN 4/2025: o filtro tem de avisá-la** Ganho: O motor passa a ter uma prova de que serve Medida: Teste verde com a norma real e vermelho sem ela Esforço pequeno. Risco: Nenhum Onde: testes, com o léxico de tce-go.toml l.66-67.
3. **Mostrar os avisos na tela por 30 dias, junto com os do TCM e do TCU** Ganho: O acerto chega à titular Medida: Avisos vistos por mês; hoje zero Esforço médio. Risco: R35; decisão G Onde: leitura_efemera.py e pertinencia.py. **Depende da sua decisão.**
4. **Aceitar «IN nº» curta e «Resolução Administrativa», exigir OSC ou emenda junto de «parceria», e corrigir o estado para GO** Ganho: Menos silêncio e menos convênio comum Medida: Trava com os títulos testados Esforço pequeno. Risco: Baixo Onde: tce-go.toml l.66-67 e uf.

<details><summary>Evidências</summary>

- 1 achado na vida, em 09/11, descartado (biblioteca.db)
- Atos normativos: 52 de 53 leituras sem mudança; prestação de contas antiga 121 falhas de 138, trocada em 23/12 (motor_fonte)
- Tempo médio de leitura 33 s desde 20/12
- Regra gravada 11354f6adaf7, atual 405bce20e2f0
- RN 4/2025 achada por WebSearch no sistema gnoi do tribunal
- LICOES-POR-MOTOR.md: 0

</details>

### 16 · Tribunal de Contas da União

**Situação: não cumpre** (`tcu`)

**O que mudou desde 31/12.** Recebeu a tarefa de vigia e a lista de palavras dos outros dois. Duas das fontes principais, a pesquisa de acórdãos e normas e os dados abertos, continuavam vazias na leitura de 01/01 e marcadas como «sem mudança».

**Aprendizado.** Nenhuma lição e nenhum veredito. Em 29/12 ele avisou uma notícia sobre contas do Fundeb, que foi barrada e apagada. Dela se tira a lição que falta: «prestação de contas» sozinha não basta, tem de ser conta de entidade, de parceria ou de emenda.

**Arquitetura e desenho.** O motor tenta ler uma página que só se monta com programa no navegador. O robô recebe a casca vazia e acha que nada mudou. Foi assim em 52 de 53 leituras nas duas fontes. O melhor caminho é usar os dados abertos que o tribunal oferece para máquinas, pedindo só acórdãos e normas com as palavras certas. Se não der, abrir essas duas páginas no navegador completo. E, como nos outros dois, falta um lugar na tela para o aviso.

**Ruído.** Foram 5 livros, todos excluídos, sem nenhum julgado. Dos títulos de teste, ainda passa «TCU aprova prestação de contas do presidente». O assunto do TCU é muito largo; aqui o corte precisa ser mais duro que nos tribunais de Goiás. Exigir duas ideias no mesmo título: a norma ou decisão, e OSC, emenda, parceria ou Sistema S.

**Cobertura para OSC de Goiás.** O TCU não abre edital para OSC que eu tenha encontrado. Nesse ponto não há perda conhecida. O que ele perde é mudança de regra para emenda federal e parceria. A Instrução Normativa 104/2026, sobre o Sistema S, é exemplo de norma a vigiar, pois o Sistema S patrocina entidades. Não achei aviso específico dela no sistema.

**Melhorias propostas**

1. **Trocar a página de pesquisa pelos dados abertos do tribunal, com consulta por palavra** Ganho: Sai da cegueira e lê só o que interessa Medida: Itens lidos por dia nas duas fontes: hoje zero Esforço médio. Risco: Endereço e formato precisam ser conferidos ao vivo (não conferido) Onde: tcu.toml, fontes «pesquisa integrada» e «dados abertos da pesquisa».
2. **Exigir duas ideias no título: norma ou acórdão, mais OSC, emenda, parceria ou Sistema S** Ganho: Corta Fundeb e contas do presidente Medida: Trava com o aviso de 29/12 e os títulos testados Esforço pequeno. Risco: Acórdão com título seco pode cair; ler a ementa quando houver Onde: tcu.toml l.72-73.
3. **Mostrar os avisos na tela por 30 dias, com os do TCM e do TCE** Ganho: O aviso de 29/12 não teria sumido Medida: Avisos vistos por mês; hoje zero Esforço médio. Risco: R35; decisão G Onde: leitura_efemera.py e pertinencia.py. **Depende da sua decisão.**
4. **Uma configuração comum para os três tribunais, mantendo os três motores na Bússola** Ganho: Conserta-se a lista de palavras uma vez só Medida: Listas iguais nos três: trava que compara a parte comum Esforço pequeno. Risco: O TCU precisa de regra mais dura; a parte comum não pode apagar isso. A R50 fica respeitada, pois nenhum motor sai Onde: tcm-go.toml, tce-go.toml e tcu.toml; apoio em motor.py.

<details><summary>Evidências</summary>

- Pesquisa integrada e dados abertos: 53 leituras, 52 sem mudança, assinatura vazia gravada em 26/12, situação «sem mudança» em 01/01 (motor_assinatura e motor_fonte)
- 5 livros, 0 vereditos, todos excluídos; 7 entregas (biblioteca.db)
- Aviso de 29/12 sobre contas do Fundeb barrado e apagado (pertinencia.py:33-34; leitura_efemera.py:45-98)
- Regra gravada 11354f6adaf7, atual 405bce20e2f0
- 91 execuções em dezembro; tempo médio 30 s
- IN 104/2026 achada por WebSearch

</details>

### 17 · Prefeitura de Goiânia

**Situação: não cumpre** (`prefeitura-goiania`)

**O que mudou desde 31/12.** Ganhou os filtros novos das prefeituras. Na busca aberta passaram a sair termos já assinados, listas de documentos, conselhos de outros estados e concursos (16 ruins a mais barrados, no teste de 31/12). De 31/12 a 01/01 fez 8 execuções e trouxe 5 achados. Os que conferi de 01/01 não eram editais novos da Prefeitura: um termo de fomento da OVG, um edital estadual de 2024 e uma página de lista.

**Aprendizado.** O Claude deixou 7 lições: resultado ou execução no lugar de edital (2), credenciamento ou compra (2), página de lista (1), link genérico (1) e fora do território (1). Parte virou filtro em 31/12. O que ainda não entrou: barrar endereços antigos da pasta /DadosINTER/Sicon/<ano>. Instagram e Facebook continuam de propósito, porque um edital real veio dali. Nenhum endereço deste motor entrou na lista dos «frios» (8 ou mais livros lidos e nenhum aproveitado). Pela R134, a lição muda só a ordem da fila; não vi no motor.py nada que a transforme sozinha em busca ou filtro.

**Arquitetura e desenho.** O desenho serve, mas está apontado para os lugares errados. São 94 fontes e 88 dos 101 registros de fonte nunca trouxeram nada. Muitas são páginas institucionais que não publicam edital. O caminho principal da assistência social é o endereço antigo (/sedhs). O site atual da secretaria (/semasdh) não é fonte deste motor. A leitura das publicações do portal (WordPress) cobre só o site principal, não os sites das secretarias. Além disso, ela lê só as «publicações», e não as páginas fixas nem os arquivos, onde costuma ficar o PDF do edital. Melhor desenho: poucas rotas que publicam, por secretaria, mais o Diário Oficial como rede de segurança (ele já é de outro motor).

**Ruído.** Dos 27 livros já julgados, 16 foram descartados e só 1 é válido, e esse é do Estado. Em dezembro foram 103.364 itens barrados para 11 achados. Repassei o filtro atual sobre os 19 achados descartados: 9 ainda passariam pelo título, 7 deles de fontes que continuam ativas. A repetição não mede idade nem prazo, que também barram. Três dos 7 vêm do mapa do site da Saúde e dois da página de chamamentos da Saúde, que mistura credenciamento de laboratório com parceria. Corte seguro: na Saúde, exigir no mesmo título ou resumo uma palavra de OSC, parceria ou Lei 13.019.

**Cobertura para OSC de Goiás.** Achei na base 48 livros reais de Goiânia. Este motor não viu 44 deles, e 13 eram bons. Dezessete dos 44 têm título que o filtro barraria. Os dois editais da assistência social de dezembro (idosos 001/2026, prazo 15/01/2027; Central de Libras 002/2026, prazo 13/01/2027) chegaram pelo Espião e pelo motor do Diário de Goiânia, não por este. Faltam: /semasdh, as publicações de /secult, a pasta /cultura (13 editais reais passaram por ela) e as emendas participativas de vereadores. Título barrado hoje, por exemplo: «Lei Municipal de Incentivo à Cultura 2026 abre inscrições».

**Melhorias propostas**

1. **Incluir o site atual da assistência social: a página de editais e as publicações do WordPress de /semasdh. Manter o /sedhs até ficar provado que morreu.** Ganho: Alcança a secretaria que publicou os dois editais bons de dezembro Medida: Editais da SEMASDH achados primeiro por este motor, em 60 dias (hoje 0) Esforço pequeno. Risco: Endereço visto só na busca da web; conferir ao vivo antes Onde: eldorado/motores/canal/config/prefeitura-goiania.toml (fonte nova).
2. **Ler as publicações do WordPress também em /secult e nas demais secretarias que têm site próprio.** Ganho: Troca páginas mudas por listas com data Medida: Livros reais com endereço goiania.go.gov.br que o motor viu (hoje 4 de 48) Esforço pequeno. Risco: Algum site pode não ter a lista aberta; não conferido Onde: prefeitura-goiania.toml (fontes do tipo wordpress).
3. **Acrescentar palavras que chamam edital: «Edital 08», «Lei Municipal de Incentivo à Cultura», «FAC», «convocação pública», «emendas participativas». E fazer «vagas», «convocação», «cursos» e «aluno» deixarem de barrar quando o título fala de entidade ou projeto («duvidoso»).** Ganho: No teste com as palavras novas, 4 dos 19 títulos reais barrados voltam (editais PNAB, já encerrados) e nenhum descartado volta Medida: Repetir o teste sobre os livros reais de Goiânia; meta: menos de 10 barrados pelo título Esforço pequeno. Risco: Baixo; o efeito do «duvidoso» foi testado só com títulos-exemplo Onde: prefeitura-goiania.toml, [lexico] (linha 719).
4. **Exigir palavra de OSC ou parceria nas duas rotas da Saúde.** Ganho: Corta 5 dos 7 descartes que ainda passariam Medida: Descartes vindos da Saúde, por mês Esforço pequeno. Risco: Título seco («Chamamento 005/2026») pode esconder edital bom: mandar para conferência, sem apagar Onde: prefeitura-goiania.toml, léxico das fontes da SMS e do mapa saude.goiania.go.gov.br (R50).
5. **Trocar as páginas que nunca trouxeram nada por rotas que publicam, começando pela SMS (224 falhas em 231 leituras) e pelo Procon (30 em 78).** Ganho: Tempo de leitura aplicado onde há edital Medida: Fontes que nunca trouxeram nada (hoje 88 de 101) Esforço médio. Risco: A R19 pede decisão para trocar ou retirar alvo morto; a R49 mantém a leitura diária Onde: prefeitura-goiania.toml. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- r1.py/s1.txt: motor_fonte e execucao_motor: 101 fontes, 88 sem achado, 5.521 leituras, 274 falhas; dezembro 143 execuções, 11 achados, 103.364 barrados
- r6.py: 47 livros, 27 julgados, 1 bom; r7.py: 9 de 19 achados descartados ainda passam, 7 em fonte ativa
- r2.py/s2.txt: 48 livros reais de Goiânia, 44 não vistos pelo motor, 13 bons
- r5.py: pasta goiania.go.gov.br/cultura com 13 livros reais, sem fonte; semasdh com 1 real, sem fonte
- grep «semasdh» nos .toml: nenhuma ocorrência em prefeitura-goiania.toml
- Livros L-b4768013a1cdad87 (Libras) e L-5560743c78cb29e1 (idosos): achados por do-goiania e espiao
- eldorado/motores/canal/descoberta/estrutura_site.py:137-150: o leitor de WordPress usa só a lista de publicações (posts)
- Contradição a conferir: o livro L-c3a609cd6b90c67a tem título de edital 002/2026 da SEMASDH e link oficial de um edital PNAB da Secult

</details>

### 19 · Prefeituras das 50 maiores cidades de Goiás

**Situação: cumpre em parte** (`prefeituras-50-go`)

**O que mudou desde 31/12.** As fontes que já renderam passaram a ser lidas primeiro (97 de 841). Busca vazia não é mais tratada como suspeita. O endereço morto de Rio Verde foi trocado. 77 ruins a mais são barrados. De 31/12 a 01/01 fez 9 execuções, com 5 achados, e a execução ficou mais longa: 872 segundos em média, contra 631 em dezembro.

**Aprendizado.** São 8 lições: compra (2), território (2), página de lista (2), resultado (1), ano anterior (1) e ato vizinho (1); uma lição pode ter mais de um motivo. O endereço da Prefeitura de Águas Lindas entrou na lista dos «frios» e vai ao fim da fila. Ainda não entraram: barrar «voluntários» e «processo seletivo simplificado» quando não há OSC, e barrar arquivo com «resultado» ou «homologa» no nome. A lição muda a ordem da fila, não o filtro.

**Arquitetura e desenho.** É o motor mais pesado do grupo: 688 fontes em 49 cidades, quase todas páginas fixas (571). Das 873 fontes registradas, 771 nunca trouxeram nada. A busca aberta e os mapas dos sites são o que rende. Nos mapas, o título é só um pedaço do endereço, então página antiga e página de menu parecem edital. Melhor desenho: uma ficha por cidade, com no máximo três rotas provadas (lista de chamamentos, publicações com data e busca com o site da cidade), e as páginas mudas no fim da fila. Como várias cidades usam o mesmo fornecedor de site (acessoainformacao.<cidade>.go.gov.br), uma única receita serviria a muitas, inclusive fora das 49.

**Ruído.** Dos 160 livros julgados, 124 foram descartados e 12 são bons. Em dezembro foram barrados 1.368.464 itens para 31 achados. Repassei o filtro atual sobre os 222 achados descartados: 114 ainda passam pelo título e 87 deles são de fonte ativa (a idade e o prazo não entram nessa conta). Vêm sobretudo dos mapas de Jaraguá, Águas Lindas, Planaltina e Porangatu e da página de editais de Catalão. Exemplos recentes: eleição do conselho de saúde de Jaraguá (17/12), «Edital FUNDEB 2026» (19/12), corrida de rua, recurso da PNAB e página da lei Aldir Blanc. Corte seguro: barrar eleição de conselho, corrida, recurso, anexos e página que só explica a lei.

**Cobertura para OSC de Goiás.** A base tem 80 livros reais de municípios goianos. Este motor não viu 60, e 14 eram bons; vieram dos diários e de sites agregadores. Goiás tem 246 municípios e o motor cobre 49. Já houve edital real fora da lista em Alto Horizonte (fundo do meio ambiente 001/2026, válido), Adelândia, Gouvelândia, Colinas do Sul, Cromínia, Montividiu, Petrolina, São João d'Aliança, Silvânia, Rubiataba, Ceres, Orizona e Mossâmedes. Falta também o portal de cultura de Aparecida.

**Melhorias propostas**

1. **Criar uma busca aberta por grupo de cidades fora das 49, com o site oficial indicado na pergunta, começando pelas 13 que já tiveram edital real.** Ganho: Chega às cidades pequenas, hoje só vistas pelo diário ou por agregador Medida: Editais de cidades fora das 49 achados por mês por este motor Esforço médio. Risco: Mais ruído; começar com limite de 10 achados por site. Mudar o nome ou a finalidade do motor é decisão dela Onde: eldorado/motores/canal/config/prefeituras-50-go.toml (fontes metabusca) ou motor novo a partir do motor modelo. **Depende da sua decisão.**
2. **Cortar o ruído que se repete: eleição de conselho, corrida, recurso da PNAB, anexos soltos, página explicativa da lei e Fundeb.** Ganho: Ataca os descartes recentes, de 17 e 19/12 Medida: Achados descartados que ainda passam (hoje 87 em fonte ativa), sem perder nenhum livro real no mesmo teste Esforço pequeno. Risco: Baixo, se testado antes contra os 130 livros reais do domínio .go.gov.br Onde: prefeituras-50-go.toml, [lexico] vetos (linha 5395).
3. **Fazer «vagas», «convocação», «cursos» e «aluno» deixarem de barrar quando o título fala de OSC, entidade ou creche conveniada.** Ganho: Evita perder título como «Convocação Pública para seleção de OSC» Medida: Lista fixa de títulos-padrão; todos devem passar Esforço pequeno. Risco: Entre os livros reais já guardados só 1 foi barrado por veto, portanto o ganho é preventivo Onde: prefeituras-50-go.toml, vetos com a marca «duvidoso:».
4. **Achar endereço vivo para as fontes que falham sempre: Anápolis transparência (371 de 371), Luziânia convênios e emendas (três fontes, 368 e 367 falhas) e Formosa transparência (367 de 367).** Ganho: Cinco portas hoje fechadas em três cidades grandes Medida: Falhas por fonte em 7 dias Esforço médio. Risco: O site pode recusar leitura automática; não contornar. A R19 pede decisão para trocar Onde: prefeituras-50-go.toml. **Depende da sua decisão.**
5. **Ler o título verdadeiro e a data da página antes de aceitar o que vem do mapa do site.** Ganho: Separa página velha de edital novo Medida: Descartes vindos de mapa de site, por mês Esforço médio. Risco: Uma leitura a mais por candidato; aplicar só aos que já passaram no filtro Onde: eldorado/motores/canal/descoberta/estrutura_site.py:94-128 e motor.py (_achado, linha 1685).
6. **Incluir o portal de cultura de Aparecida e a receita comum dos sites acessoainformacao.<cidade>.go.gov.br.** Ganho: Editais de cultura que hoje chegam só por agregador Medida: Editais de Aparecida achados primeiro aqui Esforço pequeno. Risco: Endereços não conferidos ao vivo Onde: prefeituras-50-go.toml.

<details><summary>Evidências</summary>

- r1.py/s1.txt: 873 fontes registradas, 771 sem achado, 54.465 leituras, 6.765 falhas; dezembro 163 execuções, 31 achados, 1.368.464 barrados, 263 bloqueios
- r6.py: 283 livros, 160 julgados, 12 bons
- r7.py: 222 achados descartados, 114 passam, 87 em fonte ativa; 130 livros reais no domínio .go.gov.br, 25 com título barrado, 4 recuperados com palavras novas
- r2.py/s2.txt: 80 livros reais de municípios goianos, 60 não vistos, 14 bons
- r5.py: cidades com livro real e sem fonte
- r6.py, dezembro: entre os achados com fonte registrada, a busca aberta trouxe 14 e nenhum mapa passou de 3
- Contradição a conferir: o livro das Residenciais Santa Edwiges tem veredito de descarte e está no Farol (s3.txt)

</details>

### 20 · Órgãos do Estado de Goiás

**Situação: cumpre em parte** (`estaduais-go-gov`)

> **Nota da revisão:** O veto a /tags/ e /categoria/ vale só neste motor. Como regra geral, atingiria dois livros do Farol.

**O que mudou desde 31/12.** Foi o motor com maior ganho de limpeza: 120 ruins a mais barrados. O preço foram 2 livros reais, já encerrados, que o filtro novo também barraria (anexos por categoria). Os dois achados de 30 e 31/12 foram descartados: um guia de inscrição no CNPJ para produtor rural e uma página de etiqueta do site da Cultura.

**Aprendizado.** É o que mais ensinou: 25 lições. Treze dizem que o link era página de lista, e não o edital; cinco, que era resultado; duas avisam que o portão barrou edital real. A rota da Polícia Penal já existe. Ainda não entraram: barrar páginas de etiqueta e de categoria (/tags/, /categoria/) e exigir contexto para as palavras soltas «inscrição», «prêmio» e «prorroga». Não há endereço «frio».

**Arquitetura e desenho.** O desenho serve e dá o melhor resultado do grupo no Farol: 4 livros, todos achados primeiro por ele. O ponto fraco é que só 4 secretarias (Cultura, Social, Fapeg e Meio Ambiente) são lidas pela lista de publicações, que traz título e data. As outras são lidas por página fixa ou mapa. Como os sites ficam todos em goias.gov.br/<órgão>, a mesma receita de publicações pode ser tentada em todos. Outro ganho é abrir a página de lista e entregar o edital de dentro dela, pois 13 das 25 lições são disso.

**Ruído.** De 208 julgados, 164 foram descartados e 9 são bons. Dezembro teve 1.233.640 itens barrados para 56 achados. Dos 336 achados descartados, 219 ainda passariam pelo título, mas só 86 são de fonte que continua ativa. Duas fontes respondem por 64 dos 86: Retomada, chamamentos (40) e Fapeg (24). Depois vêm Agricultura (6) e SECTI (5). Como são arquivos do mesmo edital ou bolsas de pesquisa, o corte é agrupar os documentos de um mesmo chamamento e, na Fapeg, exigir OSC ou entidade sem fins lucrativos. A repetição não mede idade nem prazo.

**Cobertura para OSC de Goiás.** Há 133 livros reais do Estado na base. Este motor nunca foi associado a 94 deles, 56 bons; muitos são anteriores a ele ou foram cadastrados como programa. Entre os perdidos: a portaria da «última janela» das emendas impositivas 2026 (veio da Assembleia), a SECTI 002/2026 Cidadão Tech 60+ e o Ocupa Goiás MITsp. Faltam como fonte: Parques de Goiás (tem edital no Farol), Indústria e Comércio e Infraestrutura (seinfra). Faltam palavras: «emenda impositiva», «cesto de projetos», «cadastro de entidades», «seleciona entidades».

**Melhorias propostas**

1. **Ler as publicações com data de todas as secretarias em goias.gov.br que oferecerem essa lista.** Ganho: Título e data reais no lugar de pedaço de endereço Medida: Secretarias lidas com data; editais estaduais achados primeiro aqui Esforço médio. Risco: Alguma secretaria pode não abrir a lista; não conferido Onde: eldorado/motores/canal/config/estaduais-go-gov.toml (fontes wordpress; hoje 4).
2. **Incluir goias.gov.br/parquesdegoias, /industriaecomercio e /seinfra.** Ganho: Parques tem 1 livro, real e bom, sem fonte que o leia; Infraestrutura tem 1 real Medida: Achados dessas pastas em 90 dias Esforço pequeno. Risco: Parques pode mudar pouco; custo de leitura mínimo Onde: estaduais-go-gov.toml.
3. **Abrir a palavra «emenda» só no contexto certo: janela, indicação, alteração ou OSC beneficiária, e entregar como aviso de prazo.** Ganho: Avisa a janela das emendas estaduais, ligada ao acompanhamento da R135 Medida: Portaria de janela de 2027 recebida no dia em que sair Esforço pequeno. Risco: Notícia política sobre emendas; exigir «portaria», «janela» ou «prazo» Onde: estaduais-go-gov.toml, [lexico] (linha 491), fonte goias.gov.br/institucional.
4. **Abrir a página de lista e entregar o edital de dentro; juntar edital, anexos e avisos do mesmo número.** Ganho: Ataca 13 das 25 lições e os 40 descartes da Retomada Medida: Lições «página de lista» por mês Esforço médio. Risco: Juntar editais diferentes de mesmo número; conferir órgão e ano Onde: motor.py:1512-1600 (subpáginas) e configuração das fontes Retomada, SECTI e Fapeg.
5. **Barrar /tags/ e /categoria/ e pedir contexto para «inscrição», «prêmio» e «prorroga». Ao mesmo tempo, deixar passar «Retificação … novo prazo».** Ganho: Corta os dois erros de 30 e 31/12 e recupera reaberturas de prazo Medida: Lista de títulos-padrão mais o teste contra livros reais Esforço pequeno. Risco: Retificação sem prazo novo volta como ruído; exigir «prazo», «prorroga» ou «reabre» Onde: estaduais-go-gov.toml, [lexico].

<details><summary>Evidências</summary>

- r1.py/s1.txt: 82 fontes, 34 mudas, 9.894 leituras, 606 falhas; dezembro 449 execuções, 56 achados, 1.233.640 barrados, 0 bloqueios
- r6.py: 392 livros, 208 julgados, 9 bons, 44 reais
- r7.py: 336 achados descartados, 219 passam, 86 em fonte ativa (Retomada 40, Fapeg 24)
- r2.py/s2.txt: 133 livros reais do Estado, 94 não associados, 56 bons
- r5.py: goias.gov.br/parquesdegoias e /seinfra com livro real e sem fonte; /industriaecomercio sem fonte
- Livro L-3ac58797b318ca1d (última janela das emendas): achado por alego-pl
- r4.py: 25 lições, 13 de página de lista

</details>

### 21 · Governo Federal

**Situação: cumpre em parte** (`governo-federal`)

**O que mudou desde 31/12.** Mudou pouco: só 9 ruins a mais barrados. Conferindo agora, apareceu um defeito grave que o relatório de 31/12 não trazia: a lista de palavras que chamam edital não tem «chamamento». Em 01/01 a busca aberta trouxe eleição de conselho de um município de fora.

**Aprendizado.** São 27 lições: ano anterior (7), resultado (5), compras (4) e outras. Parte virou veto em 31/12, como eleição de conselho, ata e recurso. A pasta do Ministério do Desenvolvimento Social entrou nos endereços «frios» e vai ao fim da fila. Ainda não entrou: trocar essa pasta geral pela pasta fina dos editais. Também falta a lição mais importante: o modo como o governo escreve o título («Chamamento Público nº…»).

**Arquitetura e desenho.** O desenho com uma fonte por ministério serve, mas o filtro geral precisa de conserto já. Ele só aceita título com «edital», «chamada», «convocat», «programa», «prêmio», «seleção», «fomento», «mostra» ou «residência». «Chamamento Público nº 01/2027» é barrado nas 23 fontes que não têm filtro próprio, entre elas Funarte, Desenvolvimento Social, Direitos Humanos, Igualdade Racial, Mulheres, Meio Ambiente, Palmares e Saúde. Já «Ações e Programas», um item de menu, passa. Fora isso, o gov.br muda de pasta: a Funarte passou parte dos editais para /fomento/chamadas-2026, e o motor lê /editais. Na virada do ano, a leitura já recua sozinha ao ano anterior quando a página nova não existe (motor.py:1073-1097), e isso está certo.

**Ruído.** Dos 135 livros julgados, 96 foram descartados e 7 são bons. Dos 155 achados descartados, 140 ainda passam pelo título e 137 são de fonte ativa (idade e prazo não entram na conta). Anater responde por 63 (55 e 8), Direitos Humanos, participação social, por 27, Desenvolvimento Social por 12 e Meio Ambiente por 9. Cinco são editais de consultoria do Ministério da Justiça com o PNUD, descartados em 25/12. Corte: na Anater, exigir entidade sem fins lucrativos e Goiás ou nacional; tirar consultoria UGP-PNUD; trocar «programa» e «seleção» soltos por expressões completas.

**Cobertura para OSC de Goiás.** A base tem 160 livros federais reais. Este motor não achou 142 deles, e 55 eram bons. Vieram do Diário Oficial (17), CapitaAI (14), AltEditais (8) e Espião (7). Os 8 livros da pasta nova da Funarte incluem 6 bons. Jardim Botânico do Rio tem 2 livros, ambos bons, e nenhum motor o lê. Também sem fonte em nenhum motor: Comunicações, MEC, Turismo, Pesca, Povos Indígenas e Funai, IBAMA, ICMBio, Ciência e Tecnologia, Museus, Biblioteca Nacional, Integração Regional, Conab, Embrapa e Sudeco. Nem todos servem a OSC de Goiás. A Pesca publicou o edital 01/2026 e o IBAMA tem página de chamamentos (visto na busca, não conferido ao vivo).

**Melhorias propostas**

1. **Pôr «chamamento», «credenciamento de entidades» e «inscrições abertas» na lista de palavras que chamam edital.** Ganho: No teste, 13 dos 87 títulos federais reais hoje barrados voltam a passar, 4 deles válidos, e nenhum achado descartado volta Medida: Títulos reais federais barrados: de 87 para 74 em 167; depois, achados bons por mês Esforço pequeno. Risco: Baixo. Esse teste não enxerga o ruído novo, porque o barrado não é guardado; acompanhar por 15 dias Onde: eldorado/motores/canal/config/governo-federal.toml, [lexico].termos.
2. **Ler também a pasta /funarte/pt-br/fomento e as chamadas do ano, com recuo ao ano anterior.** Ganho: A pasta nova tem 8 livros, 6 reais e 6 bons, achados por outros Medida: Editais da Funarte achados primeiro aqui Esforço pequeno. Risco: O mesmo edital em duas pastas; a união de livros resolve Onde: governo-federal.toml, fontes da Funarte (linhas 135 e 144).
3. **Criar fontes para os órgãos que faltam, um por um, só com página de editais confirmada: Jardim Botânico, IBAMA, Pesca, Comunicações, Povos Indígenas, Museus e Sudeco.** Ganho: Reduz os 142 livros federais que o motor não viu Medida: Cobertura federal por mês (hoje 18 de 160) Esforço médio. Risco: Edital restrito a outro bioma ou estado; o território precisa ser lido no edital Onde: governo-federal.toml.
4. **Apertar Anater, participação social e UGP-PNUD, e trocar «programa» e «seleção» soltos por expressões completas.** Ganho: Ataca cerca de 95 dos 137 descartes que ainda passariam Medida: Descartes por fonte, no mês Esforço pequeno. Risco: Perder chamada da Anater para entidade rural; manter quando houver «sem fins lucrativos» Onde: governo-federal.toml, léxico por fonte (R50).
5. **Quando a consulta ao portal de contratações (PNCP) devolver uma página no lugar dos dados, tentar de novo mais tarde e avisar.** Ganho: 59 falhas em 221 leituras hoje Medida: Taxa de falha da fonte em 15 dias Esforço pequeno. Risco: Insistir demais no site; manter espera e limite Onde: motor.py:1280-1340 (_api) e fonte «API do PNCP — propostas abertas».
6. **Guardar só para este motor as perguntas da busca aberta com site:gov.br e excluir diários de municípios de outros estados.** Ganho: Menos livro de Sergipe e de conselho municipal Medida: Achados da busca aberta fora de Goiás e não nacionais Esforço pequeno. Risco: Perder parceria divulgada só em site próprio; outros motores cobrem Onde: governo-federal.toml, fonte metabusca.

<details><summary>Evidências</summary>

- governo-federal.toml [lexico]: termos = edital/chamada/convocat/programa/prêmio/seleção/fomento/mostra/residência
- lx2.py: «Chamamento Público nº 01/2027» barrado em 23 fontes sem léxico próprio
- r7.py: 167 livros reais em www.gov.br, 87 títulos barrados, 13 recuperados, 0 descartado voltaria; 155 achados descartados, 140 passam, 137 em fonte ativa
- r6.py: 203 livros, 135 julgados, 7 bons, 39 reais; API do PNCP 221 leituras, 59 falhas
- r5.py: pasta funarte/pt-br/fomento/chamadas-2026 com 8 livros, 6 reais e 6 bons; gov.br/jbrj com 2 livros bons e sem fonte
- r2.py/s2.txt: 160 livros federais reais, 142 não achados por ele, 55 bons
- motor.py:1073-1097 (_pagina_do_ano): recuo ao ano anterior já existe

</details>

### 22 · Transferegov

**Situação: não cumpre** (`site-transferegov`)

**O que mudou desde 31/12.** A correção do código do programa na planilha entrou em 31/12. Mas a última leitura que vi, de 01/01 às 03:07, terminou como «suspeita: nenhum item na resposta». Não conferi se foi antes ou depois de a correção ser implantada. Não há achado no banco desde 30/12. Ao simular a leitura, apareceram dois defeitos novos.

**Aprendizado.** São 5 lições e 7 endereços «frios», quase todos portas de entrada de portais (página inicial do gov.br, do Esporte, do BNDES e do próprio Transferegov). O aprendizado principal já foi aplicado: uma página-alvo sem palavras de busca entrega só ela mesma, e não o menu inteiro. Ainda não entraram: ler o prazo na coluna certa e procurar a página do órgão como link oficial, porque o link de hoje leva a um sistema com senha.

**Arquitetura e desenho.** O motor precisa ser simplificado. Três telas do sistema abrem vazias e quase sempre voltam «sem mudança». O valor está em uma só coisa: a planilha pública de programas. Ela deve ser o centro, com três campos lidos corretamente: estado, prazo e quem pode propor. Na simulação, um programa só para Bahia e Ceará foi tratado como nacional. O prazo usado foi o maior entre o aberto a todos e o de «proponente específico», ou seja, a entidade já escolhida. Assim, um programa fechado parece aberto. Ressalva: montei a simulação com os nomes de coluna de memória; o cabeçalho real não foi conferido. Os alvos de ministérios já são lidos pelo motor federal e poderiam sair daqui sem perda.

**Ruído.** É o maior ruído histórico do grupo: 988 livros julgados, 983 descartados e 2 bons. Quase tudo é de outubro e novembro; em dezembro foi criado 1 livro. A torneira já foi fechada: dos 1.361 achados descartados, só 26 vêm de fonte que continua ativa, e 25 são itens de menu da página de dados abertos («Perguntas Frequentes», «Mapa das OSCs»). O próximo ruído pode vir da própria planilha, com programa de outro estado ou já destinado.

**Cobertura para OSC de Goiás.** Este deveria ser o radar dos programas federais abertos a OSC. Entregou 2 itens ao Farol (coleta seletiva e credenciamento de agências executoras do Meio Ambiente, com prazo até 07/06/2027). O restante depende de a planilha voltar a render. Hoje ele não avisa a janela de emenda parlamentar, que não é edital aberto, mas interessa a quem já tem emenda. Também não lê nenhum documento do edital.

**Melhorias propostas**

1. **Conferir a planilha real e o motivo do «nenhum item», e deixar um arquivo pequeno de exemplo como trava.** Ganho: Sem isso o motor está praticamente parado Medida: Programas lidos por dia (hoje 0) Esforço pequeno. Risco: O arquivo pode ter mudado de formato; a trava avisa Onde: eldorado/motores/canal/descoberta/dados_abertos.py:163-222 e teste novo.
2. **Guardar todos os estados do programa. Aceitar só quando for nacional ou incluir Goiás ou o Distrito Federal.** Ganho: Impede edital só de outros estados de entrar como nacional Medida: Trava com três casos: BA+CE recusa, GO+SP aceita, nacional aceita Esforço pequeno. Risco: Campo vazio pode ser nacional de verdade: aceitar, com aviso Onde: dados_abertos.py:220.
3. **Usar só o prazo de recebimento aberto a todos. Programa apenas para proponente específico não vira edital.** Ganho: Acaba com edital vencido mostrado como aberto Medida: Trava com prazo aberto vencido e específico vigente; deve sair encerrado Esforço pequeno. Risco: Nomes das colunas a conferir no arquivo real Onde: dados_abertos.py:200-206.
4. **Entregar a janela de emenda parlamentar como aviso de prazo, separado dos editais.** Ganho: A associação com emenda não perde o prazo de cadastro da proposta Medida: Avisos enviados para emendas acompanhadas Esforço médio. Risco: Tipo de entrega novo; a titular precisa aprovar como aparece no Farol Onde: dados_abertos.py e evento para o acompanhamento de emendas (R135). **Depende da sua decisão.**
5. **Procurar a página pública do órgão (nome e número do programa) e usá-la como link oficial, mantendo o código do Transferegov nos dados.** Ganho: Quem abre o livro vê o edital, e não uma tela de senha Medida: Livros deste motor com link público Esforço médio. Risco: Casar com programa errado; exigir número e órgão iguais Onde: motor.py (_achado, linha 1685) ou etapa da certidão.
6. **Passar ao motor federal os alvos de Direitos Humanos, Meio Ambiente, Desenvolvimento Social e Esporte, e manter aqui só o Transferegov.** Ganho: Fim da leitura dobrada e da principal origem dos 983 descartes Medida: Páginas lidas por mais de um motor Esforço pequeno. Risco: O motor não sai (R70); muda só o alvo, com decisão pela R19 Onde: site-transferegov.toml (4 alvos). **Depende da sua decisão.**

<details><summary>Evidências</summary>

- r6.py: 1.014 livros, 988 julgados, 2 bons; 1 criado em dezembro
- r7.py: 1.361 achados descartados; só 26 em fonte ativa (25 do menu de dados abertos)
- s1.txt: planilha com 176 leituras, 108 falhas, 11 achados; última em 01/01 03:07 «suspeita: nenhum item na resposta»
- dados_abertos.py:200-206 (prazo), 217 (link), 220 (estado único)
- sic.py: simulação com colunas reproduzidas de memória; cabeçalho real não conferido
- r4.py: 5 lições e 7 endereços frios

</details>

### 25 · Bancos públicos e Sistema S

**Situação: não cumpre** (`novo-bancos-publicos`)

**O que mudou desde 31/12.** O ruído foi praticamente resolvido: mais 29 ruins barrados. O que aparece agora é o contrário: o filtro ficou apertado demais para o jeito como banco escreve. A cobertura não mudou.

**Aprendizado.** São 4 lições. A principal: crédito é empréstimo e não serve, só interessa dinheiro sem devolução. Outra pede que se leia a ficha do Sesc Goiás pelos campos «Abertura» e «Situação: Disponível». A nota de 31/12 diz que a palavra «programa» só vale com apoio ou seleção, mas ela ainda aparece solta no filtro do motor e em fontes como Sebrae, Sesc e Senar. Na prática, os vetos novos seguram o ruído. Vale acertar o texto ou o filtro.

**Arquitetura e desenho.** O desenho de páginas fixas serve mal a este assunto. Banco e Sistema S lançam poucos editais, em páginas de campanha que mudam de nome. Também têm canais permanentes de patrocínio, que não têm cara de edital. Melhor separar em dois grupos: «chamadas com prazo», com busca aberta por banco, e «portas permanentes» (patrocínio, fundo socioambiental), vigiadas e avisadas só quando a situação muda. Os alvos que consultam o Diário Oficial da União repetem trabalho de outro motor.

**Ruído.** Baixo hoje. Dos 30 julgados, 22 foram descartados e 3 são bons. Repassando o filtro atual, só 3 dos 26 achados descartados passariam, e 2 são do Banco do Nordeste, que não atende Goiás. Foram 68.495 itens barrados em dezembro para 6 achados. O risco é barrar demais: no teste foram recusados «Patrocínio a eventos 2027», «Matchfunding BNDES+ 2027», «BNDES Periferias» e «Chamamento Público nº 01/2027».

**Cobertura para OSC de Goiás.** Há 104 livros reais de bancos e Sistema S na base. Este motor não achou 100, e 23 eram bons. O Espião trouxe 32, CapitaAI 10 e AltEditais 9. Exemplo perdido: Matchfunding BNDES+ Diversidade Cultural, aberto até 10/02/2027. Faltam como fonte o patrocínio do BNDES, a página do matchfunding, o BRB, a Sudeco e o Sebrae Goiás. Banco do Nordeste, Banco da Amazônia e Banrisul não atendem Goiás e só gastam leitura. Não encontrei na busca da web chamada de 2027 da Caixa, da Fundação Banco do Brasil nem da Sudeco (não conferido ao vivo). O único item dele no Farol é uma emenda federal de esporte, que não é de banco.

**Melhorias propostas**

1. **Acrescentar «chamamento», «patrocínio», «matchfunding», «periferias», «investimento social» e «fundo socioambiental», sempre com veto a crédito, financiamento e agência.** Ganho: Os 4 títulos de banco barrados no teste voltam a entrar Medida: Lista de títulos-padrão de banco; livros reais vistos por ele (hoje 4 de 104) Esforço pequeno. Risco: «Patrocínio» traz notícia de evento; exigir «inscrição», «proposta», «seleção» ou «edital» Onde: eldorado/motores/canal/config/novo-bancos-publicos.toml, [lexico] (linha 284).
2. **Criar perguntas de busca por instituição: BNDES, Caixa, Banco do Brasil e sua Fundação, BRB, Sudeco, Sebrae, Sesc, Senac e Senar.** Ganho: É o caminho pelo qual os outros motores acham esses editais Medida: Achados bons por mês (criados em dezembro: 2 livros, nenhum bom) Esforço médio. Risco: Notícia e concurso; usar os vetos já testados Onde: novo-bancos-publicos.toml (fontes metabusca).
3. **Cadastrar as portas permanentes de patrocínio e avisar só quando abrirem ou mudarem.** Ganho: Avisa o ciclo de 2027, que aparecia como «em breve» na busca Medida: Dias entre a abertura e o aviso Esforço médio. Risco: Endereço visto só na busca; conferir antes Onde: novo-bancos-publicos.toml (fonte com papel de vigia), começando pelo patrocínio do BNDES.
4. **Trocar os endereços que falham: OCB Goiás (109 de 136), BNDES chamadas (100 de 131), GoiásFomento (35 de 77), Caixa (30 de 78), Sesc Goiás (30 de 78) e BNDES Fundo Social (48 de 181).** Ganho: Reabre as portas mais importantes do tema Medida: Falhas em 7 dias Esforço médio. Risco: Site que recusa robô não deve ser contornado; a R19 pede decisão para trocar alvo Onde: novo-bancos-publicos.toml. **Depende da sua decisão.**
5. **Pausar ou reapontar o Banco do Nordeste e outros que não atendem Goiás.** Ganho: Tira 2 dos 3 descartes que ainda passam Medida: Achados fora do território Esforço pequeno. Risco: Pode haver edital nacional de incentivo; manter só o que disser «nacional» Onde: novo-bancos-publicos.toml. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- s1.txt: 48 fontes, 30 mudas, 3.040 leituras, 511 falhas; dezembro 107 execuções, 6 achados, 68.495 barrados
- r6.py: 46 livros, 30 julgados, 3 bons
- r7.py: 26 achados descartados, 3 passam, 2 em fonte ativa (Banco do Nordeste)
- lx2.py: títulos de banco barrados pelo filtro atual
- r2.py/s2.txt: 104 livros reais do tema, 100 não achados, 23 bons
- WebSearch de 01/01/2027: nenhuma chamada de 2027 de Caixa, Fundação BB ou Sudeco; não conferido ao vivo

</details>

### 26 · Empresas e editais com incentivo fiscal

**Situação: não cumpre** (`empresas-editais-incentivados`)

**O que mudou desde 31/12.** Passou a barrar 67 ruins a mais. Não trouxe livro novo em dezembro nem nos primeiros dias verificados. A distância entre o que promete (achar as empresas que usam incentivo) e o que faz continua a mesma.

**Aprendizado.** São 5 lições: ano anterior (3) e página que abriu sem texto (2). A do Pronon já foi atendida: a página de chamamentos com «Status: Aberto» é fonte. Ainda não entrou: retirar a página /legislacao/ do Pronon e Pronas, que continua como fonte e gerou 2 descartes. A lição de que o patrocínio da Petrobras é contínuo pede vigilância, e não busca de edital.

**Arquitetura e desenho.** O motor mistura três trabalhos. Primeiro, acompanhar as leis de incentivo. Segundo, avisar quando abre a inscrição. Terceiro, descobrir empresas patrocinadoras. Ele faz parte do primeiro, pouco do segundo e nada do terceiro, porque nenhuma fonte dele grava empresa. Quem grava é o motor de fundações e institutos, e a base já tem dados de incentivo importados. Melhor desenho: este motor vira o «calendário das leis de incentivo», com prazo de abertura e fim por lei, e a lista de empresas fica com quem já a faz. A lista pública do Salic é dado, mas foi lida como página: 52 leituras e nenhum item.

**Ruído.** Hoje é pequeno: 24 julgados, 14 descartados e 2 bons. Só 4 dos 16 achados descartados ainda passariam, 2 em fonte ativa, ambos da página de legislação do Pronon. O ruído antigo vinha dos mapas da Cultura (92 achados) e do Esporte (13), que o motor estadual também lê. O desperdício está nas falhas: 962 em 3.317 leituras. Foram 122.779 itens barrados em dezembro para 4 achados e nenhum livro novo.

**Cobertura para OSC de Goiás.** Os 2 itens do Farol são programas permanentes (paradesporto pela Lei do Esporte e imposto de renda de empresa para o fundo da criança). Falta avisar janelas curtas. O Pró-Goiás Esporte, por exemplo, abriu por poucos dias em dezembro de 2025 (visto na busca, não conferido ao vivo); já é fonte, mas precisa de aviso rápido. Faltam a Lei de Incentivo à Cultura de Goiânia, os fundos do idoso e a Lei de Incentivo à Reciclagem. As páginas dos conselhos da criança estadual e municipal citadas nos alvos estão mortas, e a do conselho nacional pede senha.

**Melhorias propostas**

1. **Transformar o motor em calendário das leis de incentivo: para cada lei, situação, abertura, fim e página oficial, avisando só quando mudar.** Ganho: A OSC sabe a tempo quando inscrever o projeto Medida: Dias entre a abertura da inscrição e o aviso, por lei Esforço médio. Risco: Muda a finalidade escrita do motor; o motor continua existindo (R70) Onde: eldorado/motores/canal/config/empresas-editais-incentivados.toml (papel «acompanha»). **Depende da sua decisão.**
2. **Decidir de vez quem descobre empresas: registrar na finalidade que a tarefa é do motor de fundações e institutos, ou dar a este uma lista com recorte de Goiás.** Ganho: Acaba a promessa que não se cumpre Medida: Empresas com atuação em Goiás acrescentadas por mês Esforço médio. Risco: Lista nacional inteira traria milhares de empresas sem ligação com Goiás Onde: empresas-editais-incentivados.toml e config/regras_titular.json (R66 e R136). **Depende da sua decisão.**
3. **Trocar as fontes mortas: Portal do Incentivo (307 falhas em 307 e 38 em 38), fundos da criança na CNM (72 de 108), Incentiva Goiás (57 de 96) e Goyazes.org (29 de 76 em cada uma).** Ganho: Ataca mais de metade das 962 falhas Medida: Falhas por semana Esforço médio. Risco: Talvez não exista substituto; então pôr em pausa, com decisão (R19) Onde: empresas-editais-incentivados.toml. **Depende da sua decisão.**
4. **Incluir Lei de Incentivo à Cultura de Goiânia, fundos do idoso estadual e municipal e Lei de Incentivo à Reciclagem.** Ganho: Três caminhos de captação que hoje ninguém acompanha com prazo Medida: Leis com data conferida no calendário Esforço médio. Risco: Endereços a conferir ao vivo Onde: empresas-editais-incentivados.toml.
5. **Tirar a página /legislacao/ do Pronon e Pronas e deixar só a de chamamentos; não repetir os mapas da Cultura e do Esporte do motor estadual.** Ganho: Zera o ruído que ainda passa e evita leitura dobrada Medida: Descartes por mês; páginas lidas por dois motores Esforço pequeno. Risco: Conferir antes se o estadual lê exatamente as mesmas páginas Onde: empresas-editais-incentivados.toml. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- s1.txt: 35 fontes, 23 mudas, 3.317 leituras, 962 falhas; dezembro 134 execuções, 4 achados, 122.779 barrados, 100 bloqueios
- r6.py: 130 livros, 24 julgados, 2 bons, 0 criado como primeiro achado em dezembro
- r7.py: 16 achados descartados, 4 passam, 2 em fonte ativa (legislação do Pronon)
- r6.py, empresas por origem: 21.836 de importação, 1.127 de motor, 58 da titular; leis já importadas: Rouanet, PAT, Esporte, Pronon, ICMS, Pronas e Goyazes
- Salic: 52 leituras, 0 item (s1.txt)
- Livros captacao-052 e captacao-119: os dois do Farol achados primeiro por ele
- Pró-Goiás Esporte: visto na busca da web, páginas oficiais não abertas

</details>

### 27 · Institutos Empresariais

**Situação: cumpre em parte** (`novo-fundacoes-institutos`)

> **Nota da revisão:** «Nunca gravar livro com a página inicial» não pode ser regra seca: 19 livros bons têm achado com a página inicial. O certo é procurar a página exata e, sem achar, mandar conferir. A Saneago já aparece numa busca aberta; falta a página própria dela.

**O que mudou desde 31/12.** Os filtros novos barram 28 resultados ruins a mais no histórico, sem perder nenhum bom. Saíram as páginas que só listam editais de terceiros, podcast, modelo de pôster e notícia. O endereço do Instituto Coca-Cola deixou de ser lido. Dos livros cujo veredito vigente é de 31/12 ou 01/01, quatro são válidos: o edital de patrocínio do CRQ-12 (R$ 100 mil, conselho que atende Goiás, prazo gravado 31/03/2027), «Como Solicitar uma Doação» do iCS, o apoio do Instituto ACP e o edital do Impactarte. Hoje são 6 livros no Farol; em 4 deles este motor foi o primeiro a achar. O que não mudou: seis fontes continuam em erro porque o site recusa a nuvem.

**Aprendizado.** O QUE O CLAUDE ENSINOU: 30 lições no arquivo diário; só 2 já barram alguma coisa. Por assunto: 18 de data ou edição passada, 13 de filtro na porta, 7 de página de lista, 5 de território (uma lição pode ter mais de um assunto).

O QUE VIROU FILTRO: o concurso público de banca já é barrado (testei). Entraram também os vetos de 31/12.

O QUE AINDA NÃO ENTROU, com teste feito: (1) a página inicial do Instituto Natura ainda passa com o título «Edital Instituto Natura», embora três lições digam que a raiz do site nunca é livro; (2) «completa 20 anos» ainda passa; (3) a notícia com prazo sem ano deve usar o ano da publicação: a leitura do prazo já faz isso quando sabe a data da publicação, mas não conferi se a data chega em todas as fontes; (4) «apenas convidadas» ou «mediante convite» não conta como oportunidade; (5) a lista de cidades sem Goiânia deve ir ao arquivo; (6) vigiar os institutos Chamex e Localiza, cujos endereços não estão em nenhum motor.

A lição de ouro é a do CRQ-12: conselhos profissionais também patrocinam projetos. Ela pede procurar os outros conselhos, e isso ainda não foi feito.

**Arquitetura e desenho.** O desenho serve para site com lista de editais. Não serve para três coisas que são justamente o dia a dia dos institutos:

1. A página que É o edital. O motor abre a página do instituto e recolhe só os LINKS dela. Se a própria página diz «inscrições abertas até 15 de março», nada acontece. As 14 fontes do tipo «chamadas» foram lidas 277 vezes e nunca deram um achado. Parte pode ser falta de chamada aberta em dezembro, mas o desenho garante que o texto da página não seja considerado.

2. A oportunidade sem prazo. O motor exige data e recusa fluxo contínuo na busca normal. Mesmo assim, dois dos livros válidos mais recentes não têm prazo gravado (iCS e Instituto ACP).

3. A empresa que recebe proposta o ano inteiro ou em época certa (janela anual). Não há agenda por época dentro do motor.

Há também mistura de funções: a lista de contribuintes do ICMS e a do Salic alimentam a base de EMPRESAS, mas rodam dentro do motor de EDITAIS. Em dezembro o motor aparece com 1.463 itens aceitos, e só 21 achados de edital entraram na Biblioteca desde 01/12. Quem olha o painel pensa que ele rende muito.

**Ruído.** Dos 158 livros que passaram por ele, 130 têm veredito: 69 descartados (53%), 40 encerrados, 6 arquivados e 15 aproveitados (10 válidos, 2 de fluxo contínuo, 2 verificados, 1 mantido). O ruído de quantidade já caiu muito: desde 01/12 ele foi o primeiro a achar só 5 livros. O problema hoje é mais de falta do que de sobra. Na porta, 158.534 itens barrados em dezembro.

O que corta o resto sem perder edital bom: nunca gravar livro com a página inicial como endereço (guardar como pista, e só virar livro quando houver página própria ou texto de chamada); barrar «somente convidadas»; e tratar os 24 endereços fixos («alvos»), lidos 3.927 vezes para 55 achados, com a mesma exigência de chamada aberta das demais fontes.

**Cobertura para OSC de Goiás.** O QUE ELE PERDE E POR QUÊ:

(a) Sites que recusam a nuvem: Equatorial Goiás (408 falhas em 410 leituras), Alcoa (413 em 414), Santander Amigo de Valor e Parceiro do Idoso, Novartis, Zurich, Cargill; Shell falha às vezes (12 em 61). A Equatorial é a mais grave: é a distribuidora de Goiás, e uma lição lembra a Jornada Equatorial, com inscrição em abril, que inclui Goiás.

(b) Financiadores que ele não lê: de 167 do cadastro que aceitam entidade brasileira, 66 não têm o site em nenhum motor. Deste motor, os mais úteis a Goiás: Saneago Patrocínios (janelas de 1 a 30/04 e 1 a 31/10), Mosaic Edital da Água (Catalão, Ouvidor e Rio Verde), EDP, AXIA Energia, Ambev, Anglo American (Barro Alto e Niquelândia), Cencosud/Bretas, Grupo HDI, MOL Impacto com RD Saúde, Novo Nordisk. As janelas são do cadastro de 25/12; não reconferi nos sites.

(c) Conselhos profissionais (o CRQ-12 provou que existe) e cooperativas Sicoob: nenhum motor tem o endereço do Sicoob nem do CRQ-12.

(d) Endereços com ano fixo que vencem: Zurich «leis-de-incentivo-2026» e Cargill «semeia-2026».

Nas buscas na internet que fiz hoje não confirmei nenhum edital empresarial aberto para Goiás que o sistema tenha perdido.

**Melhorias propostas**

1. **Ler o TEXTO da própria página do instituto, além dos links. Se ela tiver chamada, público de entidades e prazo aberto, vira livro com esse endereço. Se não tiver, guarda só a impressão digital do texto e volta a olhar quando mudar.** Ganho: As 14 fontes que nunca deram nada passam a poder dar edital. Medida: Fontes «chamadas» com ao menos um achado: hoje 0 de 14. Conferir antes contra o histórico quantos ruins entrariam. Esforço médio. Risco: Página institucional que fala de «editais» em geral virar livro; por isso exigir prazo aberto ou fluxo contínuo declarado. Não copia o site (R35): guarda só a impressão digital. Onde: eldorado/motores/canal/motor.py, _descobrir_bruto (linhas 1115-1145), com campo novo nas fontes «— chamadas» do novo-fundacoes-institutos.toml; trava em testes.
2. **Incluir os financiadores que faltam, começando por Saneago, Mosaic, EDP, AXIA, Ambev e Anglo American; depois os conselhos profissionais que atendem Goiás e as cooperativas Sicoob do estado.** Ganho: São quem tem operação e dinheiro em Goiás. Medida: Financiadores que aceitam Brasil sem site em motor: hoje 66 de 167 no total; meta zero ou motivo escrito. Esforço médio. Risco: Parte dos sites pode recusar a nuvem (Ambev e Bretas já recusaram). Onde: eldorado/motores/canal/config/novo-fundacoes-institutos.toml, a partir de verificacao/oscs/financiadores-2026-12-25.json.
3. **Levar os sites que recusam a nuvem ao lote diário do Claude no Chrome (papel que a R70 já prevê), começando por Equatorial Goiás, e parar de tentar várias vezes por dia pelo caminho que nunca abriu.** Ganho: Sai de «pendente no computador local» uma fonte goiana importante, sem depender do computador da titular. Medida: Falhas: Equatorial 408 de 410, Alcoa 413 de 414. Depois: página lida ao menos uma vez por semana. Esforço pequeno. Risco: Aumenta o lote do Claude em até 7 páginas. Não se contorna o bloqueio: se o Chrome também for recusado, anota-se e para. A R49 pede leitura diária: a frequência no Chrome precisa ser combinada. Onde: seção [claude.pagina] do .toml e a montagem do lote da verificação externa. **Depende da sua decisão.**
4. **Nunca gravar livro com a página inicial do site; barrar «apenas convidadas» e «mediante convite»; barrar aniversário do instituto.** Ganho: Aplica lições repetidas do Claude que hoje estão só no papel. Medida: Lições «abertas» do motor: hoje 28 de 30. Descartes evitados no histórico, com zero bom perdido. Esforço pequeno. Risco: Dois livros hoje no Farol têm a página inicial como divulgação (Instituto ACP e Impactarte). Por isso a regra deve trocar o endereço pela página certa ou mandar ao Claude, e não barrar. Onde: motor.py (_achado, regra geral) e vetos do .toml; testar contra todos os livros bons antes.
5. **Agenda por época: para cada financiador com janela conhecida, avisar o motor e o Espião no mês certo e procurar o edital do ano novo; tirar o ano fixo dos endereços.** Ganho: Saneago (abril e outubro), Equatorial (abril), Chamex (março e abril) e Salvador Arena não dependem da sorte. Medida: Editais anuais achados com 15 dias ou mais de prazo; hoje não medido. Esforço médio. Risco: A época do ano passado pode mudar: é aviso de procura, nunca prazo do livro (R57 exige data de edição anterior). Onde: campo «periodo» do cadastro de financiadores; objetivo «na época» do Espião; .toml.
6. **Contar separado o que é base de empresas (ICMS e Salic) e o que é edital.** Ganho: Mostra o rendimento verdadeiro. Medida: Dezembro: 1.463 «aceitos» no painel contra 21 achados de edital na Biblioteca. Esforço pequeno. Risco: Nenhum nos dados; só muda a conta. Onde: painel e saúde dos motores; as fontes continuam no mesmo motor.

<details><summary>Evidências</summary>

- Banco da cópia (último veredito 01/01/2027 16:08 UTC), roteiro g27/q.py: achado, livro, veredito (chrome e titular, o último de cada livro), passaporte, motor_fonte e execucao_motor
- q.py: 158 livros, 130 com veredito, 6 no Farol, 73 sem link oficial; 109 fontes registradas, 63 sem nenhum achado, 6 em erro
- roteiro g27/q2.py: 14 fontes «chamadas», 277 leituras, 89 falhas, 0 achado; 24 alvos, 3.927 leituras, 55 achados; busca aberta 305 leituras, 133 achados
- motor.py:1115-1145 (só links) e execução do MotorCanal: exige_prazo verdadeiro, aceita_continuo falso
- roteiro g27/t4.py: «Edital Instituto Natura» na raiz passa; «completa 20 anos» passa; banca de concurso barrada
- relatorios/aprendizado/licoes_por_motor.json: 30 lições, 2 já barradas
- relatorios/ELDORADO-RELATORIO-CORRECOES-DOS-MOTORES-E-CARGA-2026-12-31.md: 28 ruins barrados a mais, 0 bons perdidos

</details>

### 28 · Fundações Nacionais

**Situação: cumpre em parte** (`fundacoes-nacionais`)

**O que mudou desde 31/12.** Os filtros novos barram 28 ruins a mais, sem perder bom. O filtro de notícia deixou de barrar Sicredi Cerrado GO, Sicredi Planalto Central e Abrinq; «Fundo Social» passou a ser reconhecido; saíram chamadas de pesquisador, leilão e listas. Dos livros deste motor com veredito vigente entre 31/12 e 01/01, dois são válidos (iCS e Instituto ACP, ambos sem prazo gravado) e três foram ao arquivo. Há 3 livros dele no Farol, mas em nenhum ele foi o primeiro a achar. Sete fontes estão em erro: seis dependem de caminho que não abre e uma (mapa do INAD) foi trocada em 27/12.

**Aprendizado.** É o motor com mais lições repetidas e menos lições aplicadas: 29 lições, 22 distintas, e nenhuma marcada como já barrada. Por assunto: 26 de data ou edição passada, 25 de filtro na porta, 22 de link oficial, 17 de território.

A maioria diz a mesma coisa: o INAD é um divulgador, a própria página dele já mostra «Encerrado» ou «Inscrições encerradas em», e o oficial é o site de quem paga. O mapa do INAD, que trazia o pior, já foi trocado. Mas o título de um edital do INAD ainda passa na porta (testei); não conferi se a leitura seguinte barra pelo selo «Encerrado» em todos os casos.

AINDA NÃO ENTROU: Fundo Ecos, um livro por página /edital/ e ano tirado do número do edital; post do Instagram como link oficial (um desses ainda passa na porta); cidades de região metropolitana de outro estado; Caixa Fundo Socioambiental como fonte direta (o endereço não está em nenhum motor); Comuá, usar o «Saiba mais» como link oficial.

**Arquitetura e desenho.** O desenho serve em parte: as buscas próprias da Comuá e do Fundo Baobá funcionam. Três defeitos pesam:

1. Ele chega depois. Em 78 dos 206 livros outro motor achou antes, e nos 3 do Farol também. Ou seja, sozinho ele quase não acrescenta: depende de duas buscas abertas (106 leituras, 58 achados) e do INAD (103 achados pelo mapa, quase tudo encerrado).

2. As páginas dos fundos são lidas só pelos links: das 17 fontes «chamadas», 14 nunca deram nada em 398 leituras.

3. Leitura do prazo. Quando a página mostra «Prazo de inscrição» numa linha e a data na linha de baixo, o leitor não enxerga a data e o edital é barrado como «sem prazo». É assim que muitos sites de fundos mostram o prazo.

Também não reconhece nenhum título em inglês nos testes que fiz, e há fundos que publicam em duas línguas.

**Ruído.** Dos 206 livros, 147 têm veredito: 71 encerrados (48%), 55 descartados (37%), 8 arquivados e 13 aproveitados (12 válidos e 1 contínuo). O ruído é, acima de tudo, de edital VENCIDO, quase todo vindo do INAD. Em dezembro o motor barrou 174.535 itens na porta e aceitou 28.

O que corta sem perder bom: reconhecer o selo «Encerrado» e a frase «Inscrições encerradas em <data passada>»; ler a cidade do proponente («domiciliadas no município de…»); e usar o INAD só como pista para chegar ao site de quem paga.

**Cobertura para OSC de Goiás.** O QUE PERDE E POR QUÊ:

(a) Sites que recusam a nuvem: CESE (82 falhas em 116), Fundo Nacional de Solidariedade da CNBB, ChildFund, CEPF Cerrado e Instituto Max Fabiani (20 falhas em 21 cada um, ou próximo). O edital «Doar para Somar», do Max Fabiani, com prazo 11/01/2027, só entrou porque o Espião o achou. O CEPF Cerrado interessa diretamente a Goiás.

(b) Fundos que não estão em nenhum motor: Fundo ELAS+, Fundação Salvador Arena (9 a 30/03), Instituto Cactus (abril), CEERT, Movimento Arredondar (contínuo), Pacto Contra a Fome, Transparência Internacional Brasil (prioriza o Centro-Oeste), ACT e Ceweb/CGI.br. Janelas tiradas do cadastro de 25/12, não reconferidas.

(c) Caixa Fundo Socioambiental, ensinado pelo Claude e ainda fora.

(d) Sicredi: o motor já lê o Sicredi e o filtro foi corrigido. A busca de hoje mostrou que o Fundo Social da Sicredi Cerrado GO abre todo ano (edital de 2026 prorrogado em maio) e publica tudo na página «documentos e relatórios» da cooperativa. Não achei edital de 2027. Não conferi se é essa a página que o motor lê.

(e) Fundos contínuos ficam de fora por exigência de data.

**Melhorias propostas**

1. **Consertar a leitura do prazo quando a data está na linha de baixo e aceitar mais formas de escrever a data.** Ganho: Edital aberto deixa de ser barrado como «sem prazo». Vale para todo motor que exige prazo. Medida: Meu teste com 20 frases reconheceu 5. Meta: 18 ou mais, sem data falsa nos livros já encerrados. Esforço pequeno. Risco: Pegar uma data de outra coisa (resultado, vigência). Limitar a 160 letras, preferir a data mais próxima e testar no histórico. Onde: eldorado/motores/canal/motor.py:556-588 (o trecho (.{0,160}) para na quebra de linha); trava com páginas reais.
2. **INAD só como pista: se a página disser «Encerrado», parar; se aberta, seguir o botão «Acessar Edital» e gravar o site de quem paga como oficial.** Ganho: Corta a maior origem de encerrados e melhora o link oficial (95 livros sem link). Medida: Encerrados mais descartados do INAD; hoje 71 encerrados e 55 descartados no motor inteiro. Esforço pequeno. Risco: Página do INAD com selo atrasado; quando a data do texto for futura, a data vale mais que o selo. Onde: eldorado/motores/canal/config/fundacoes-nacionais.toml (vetos_texto e seguir_oficial).
3. **Transformar as páginas de fundo em leitura do próprio texto (mesma mudança do motor 27) e incluir Caixa FSA, ELAS+, Salvador Arena, Cactus, CEERT, Transparência Internacional Brasil e Arredondar.** Ganho: É o que pode fazer o motor achar PRIMEIRO. Medida: Livros do Farol em que ele foi o primeiro: hoje 0 de 3. Fontes «chamadas» que já deram algo: hoje 3 de 17. Esforço médio. Risco: Páginas institucionais; exigir chamada mais prazo ou contínuo declarado. Onde: motor.py (_descobrir_bruto) e fundacoes-nacionais.toml.
4. **Levar CESE, CNBB, ChildFund, CEPF Cerrado e Max Fabiani ao lote do Claude no Chrome e, enquanto isso, deixar o Espião trazer páginas desses sites.** Ganho: Fecha um buraco real: hoje o Espião é proibido de trazer esses sites e o motor não os abre. Medida: Sites em erro sem nenhuma outra porta: hoje 5; meta 0. Esforço pequeno. Risco: Pequeno aumento do lote. A frequência no Chrome toca a R49 (leitura diária). Onde: [claude.pagina] do .toml; espiao.py:663 e 938 (o site «já vigiado» é recusado mesmo quando o motor não consegue abri-lo). **Depende da sua decisão.**
5. **Aceitar o fluxo contínuo quando a página disser claramente que recebe proposta o ano todo.** Ganho: iCS e Arredondar, por exemplo, entram por regra e não por sorte. Medida: Livros contínuos aproveitados: hoje 1 com esse veredito, e 2 válidos sem prazo. Esforço pequeno. Risco: Toca a decisão da titular de 10/11 (só chamada com prazo vigente) e a R70 (o contínuo é aberto). Pede a palavra dela. Onde: fundacoes-nacionais.toml: aceita_continuo = true, com veto de «somente convidadas». **Depende da sua decisão.**

<details><summary>Evidências</summary>

- q.py: 206 livros, 128 achados primeiro por ele; 147 com veredito (71 encerrada, 55 descartar, 12 válido, 1 fluxo contínuo, 8 arquivar); 3 no Farol, 0 primeiro; 95 sem link oficial
- q.py: dezembro 154 execuções, 1.369 leituras, 28 aceitos, 174.535 barrados, 194 bloqueios; 77 fontes, 48 sem achado, 7 em erro
- q2.py: 17 fontes «chamadas», 14 sem achado, 398 leituras, 130 falhas
- motor.py:556-588 e testes g27/t.py a t3.py (20 frases, 5 reconhecidas; rótulo e data em linhas separadas não reconhecidos)
- g27/t4.py: edital do INAD e post do Instagram passam na porta; o site do Max Fabiani e o da CESE constam como «vigiados»
- relatorios/aprendizado/licoes_por_motor.json: 29 lições, 22 distintas, 0 já barradas
- Busca na internet de 01/01/2027: página «documentos e relatórios» da Sicredi Cerrado GO com editais do Fundo Social até 2026

</details>

### 29 · Fundações Internacionais

**Situação: cumpre em parte** (`novo-internacional`)

**O que mudou desde 31/12.** Os filtros novos barram 27 ruins a mais sem perder bom. O motor passou a entender «convocatoria», «open call» e termos de fundos holandeses, e três endereços foram corrigidos (UEFA, consulado japonês do Recife e Microsoft). É um dos que melhor evoluíram em qualidade: desde 01/12 foi o primeiro a achar só 3 livros, e 2 já são válidos. Em 01/01 foram confirmados o 7º Prêmio de Turismo Responsável WTM 2027 (prazo 29/01/2027) e a página de doações da Oak Foundation. São 6 livros no Farol, 3 achados primeiro por ele. Seguem em erro os consulados alemães do Rio e do Recife, a Inter-American Foundation, a ACNUR e outros.

**Aprendizado.** Poucas lições (5 no arquivo diário, 7 na lista de trabalho), e nenhuma marcada como aplicada. Três são de ouro para Goiás:

1. Japão (APC): cada consulado atende uma região; para Goiás vale só a Embaixada em Brasília. Testei: a página do consulado do Recife ainda passa, e o site da Embaixada em Brasília não está em nenhum motor.

2. IKI (Alemanha): o «Medium Grants» é só para entidade alemã; o caminho da entidade brasileira é o «Small Grants» (iki-small-grants.de), que não está em nenhum motor. O Espião voltou a trazer duas páginas do IKI, ambas arquivadas em 01/01: a lição não chegou aonde devia.

3. Fundo Brasil: quando o link é de notícia, seguir até a página /edital/. O livro do Farol ainda usa o endereço da notícia.

Também ficou sem aplicar: descartar o endereço que redireciona para a página inicial; e o concurso do Banco Mundial para órgãos públicos, que ainda passa na porta.

**Arquitetura e desenho.** É o motor com mais endereços e o pior uso deles: 160 fontes no histórico, 124 sem nenhum achado. Os motivos são de desenho:

1. Lê só os links. As páginas de financiador estrangeiro costumam trazer a chamada no próprio texto («Applications open until…»). Das 51 fontes «chamadas», 44 nunca deram nada em 1.967 leituras.

2. Entende pouca data estrangeira. Não reconheceu nos testes «Jan 31, 2027», «31 Jan 2027», «due February 28, 2027», «Submit by March 1, 2027», «2027-02-15», nem as formas em francês, alemão e italiano.

3. Entende poucos títulos. «Apply now», «Applications open for the 2027 Prize», «How to apply» e «Bando 2027» são barrados.

4. Recusa fluxo contínuo na busca normal. Justamente duas das conquistas no Farol (Oak e Stavros Niarchos) não têm prazo gravado: entraram por outra porta (os endereços fixos), não pela busca normal.

5. Não pergunta, antes de criar o livro, a questão que decide tudo: uma entidade brasileira, com sede no Centro-Oeste, pode se inscrever diretamente?

**Ruído.** Dos 120 livros, 106 têm veredito: 73 descartados (69%), 18 encerrados, 3 arquivados, 1 inaplicável e 11 aproveitados (10 válidos e 1 contínuo). É a maior proporção de descarte entre os três motores de fundações. A maior origem é a busca aberta em inglês, com 74 achados em 183 leituras, seguida dos endereços fixos (49 achados em 3.717 leituras), que muitas vezes são a página inicial da fundação.

O que corta sem perder bom: uma pergunta de elegibilidade na porta («Brazil», «Latin America», «Global South» ou «worldwide», e nada como «registered in Germany», «US 501(c)(3) only», «by invitation»); e vetar as representações que não atendem Goiás.

**Cobertura para OSC de Goiás.** O QUE PERDE E POR QUÊ:

(a) Embaixada do Japão em Brasília (APC), que atende Goiás: só aparece pela busca aberta. É a falta mais importante deste motor.

(b) IKI Small Grants.

(c) Financiadores do cadastro sem site em motor: Graham Foundation (15/01 a 25/02/2027), Mohamed bin Zayed (31/01, 31/05 e 15/10), IUCN NL (janeiro), Nexans (fevereiro), Alstom (fevereiro a abril), OEI, COALAR, Cisco, Adveniat, DKA e Sternsinger (obras católicas), Equality Fund, FIFA Foundation, adidas, Reece, UK PACT. As datas vêm do cadastro de 25/12 e não foram reconferidas. Três vencem nas próximas semanas.

(d) Editais da ONU para entidades: o portal de compras e chamadas UNGM não está em nenhum motor (conferi a configuração). É pista a avaliar, não fonte confirmada.

(e) Inter-American Foundation (186 falhas em 206), ACNUR, Ibermúsicas e IberCultura Viva, que recusam a nuvem. As embaixadas e consulados só valem quando a jurisdição inclui Goiás: os dois consulados alemães em erro (388 falhas em 389 e 387 em 388) gastam tentativas; segundo a revisão de 31/12 o do Rio atende RJ, MG e ES. A do Recife: jurisdição não conferida.

**Melhorias propostas**

1. **Incluir já a Embaixada do Japão em Brasília, o IKI Small Grants e os financiadores com janela em janeiro e fevereiro (Graham, Mohamed bin Zayed, IUCN NL, Nexans).** Ganho: Fontes que atendem Goiás e que fecham em semanas. Medida: Número dessas 6 fontes lidas todo dia: hoje 0; meta 6 em uma semana. Esforço pequeno. Risco: Algum site pode recusar a nuvem; então vai ao Claude no Chrome. Onde: eldorado/motores/canal/config/novo-internacional.toml.
2. **Ensinar o leitor de prazos a entender as datas estrangeiras e a linha de baixo; ampliar os títulos aceitos («apply», «applications open», «grant-making», «bando», «appel à projets»).** Ganho: Editais estrangeiros deixam de ser barrados por falta de data ou título. Medida: 5 de 20 frases reconhecidas hoje; meta 18. Comparar quantos barrados «sem prazo» passam a entrar e quantos são bons. Esforço pequeno. Risco: Data americana (mês antes do dia) lida ao contrário: só aceitar a numérica ambígua quando o dia passar de 12 ou o site disser o formato; senão, mandar conferir. Onde: motor.py:556-588 e léxico do .toml; trava com frases reais em seis línguas.
3. **Ler o texto da própria página do financiador (mudança comum aos motores 27, 28 e 29).** Ganho: É aqui que rende mais: 44 fontes hoje mudas. Medida: Fontes «chamadas» que já deram algo: hoje 7 de 51. Esforço médio. Risco: Mais páginas permanentes entrando; por isso vem junto com a pergunta de elegibilidade. Onde: motor.py, _descobrir_bruto (1115-1145).
4. **Porta de elegibilidade: só vira livro se a página aceitar Brasil, América Latina, Sul Global ou o mundo; barra «só entidade alemã/americana», «por convite», «sem chamada aberta agora» e consulado que não atende Goiás. Em dúvida, vai ao Claude com a pergunta escrita.** Ganho: Ataca os 69% de descarte. Medida: 73 descartes em 106 vereditos; testar nos 11 aproveitados, com zero perda. Esforço médio. Risco: Página que não diz quem pode participar: nesse caso não barrar, mandar conferir. Onde: novo-internacional.toml (exige_brasil e vetos_texto) e as mesmas frases no Espião.
5. **Aceitar fluxo contínuo quando a página descreve como pedir a doação e não está fechada nem é por convite.** Ganho: Misereor, Otto per Mille, Pollination Project, Oak e semelhantes entram por regra. Medida: Livros sem prazo validados; hoje Oak e Stavros Niarchos estão no Farol. Esforço pequeno. Risco: Toca a decisão da titular de 10/11 (prazo vigente) e a R70. Onde: novo-internacional.toml (aceita_continuo). **Depende da sua decisão.**
6. **Tirar da leitura os locais que não servem a Goiás: consulado alemão do Rio (e o do Recife, se confirmado) e consulados do Japão fora de Brasília.** Ganho: Menos tentativas inúteis, sem perder nada que Goiás possa usar. Medida: 775 falhas somadas nos dois consulados alemães. Esforço pequeno. Risco: Conferir antes a jurisdição de cada um. Tirar local toca a R49 e a R70 (endereço sai por decisão). Onde: novo-internacional.toml. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- q.py: 120 livros, 99 primeiro; 106 com veredito (73 descartar, 18 encerrada, 3 arquivar, 1 inaplicável, 10 válido, 1 fluxo contínuo); 6 no Farol, 3 primeiro; 76 sem link oficial
- q.py: dezembro 161 execuções, 1.487 leituras, 19 aceitos, 105.434 barrados, 269 bloqueios; 160 fontes, 124 sem achado
- q2.py: 51 fontes «chamadas», 44 sem achado, 1.967 leituras; 21 alvos, 3.717 leituras, 49 achados; busca aberta 299 leituras, 86 achados
- Pesquisa nos .toml: nenhum com emb-japan, iki-small-grants, grahamfoundation ou ungm
- g27/t4.py: APC do Recife, IKI Medium Grants e concurso do Banco Mundial passam na porta
- relatorios/aprendizado/licoes_por_motor.json (5 lições) e marcador trabalho:novo-internacional no Cérebro (7 lições)
- verificacao/oscs/financiadores-2026-12-25.json: 167 aceitam Brasil, 66 sem site em nenhum motor

</details>

### 30 · GIFE

**Situação: cumpre em parte** (`gife`)

**O que mudou desde 31/12.** Os filtros de 31/12 (congresso, seminário, curso, prêmio de jornalismo) já estão na configuração: o «14º Congresso GIFE», que virou livro em 08/12, hoje sairia. Nenhum achado novo em 31/12 nem em 01/01. O quadro não mudou: 93 livros, 88 lidos pelo Claude, 2 válidos, 1 no Farol (Prêmio SIM, que outros motores acharam antes).

**Aprendizado.** Aprendeu o principal: notícia velha do acervo não entra mais (idade máxima de 120 dias e prazo obrigatório). Aprendeu também a barrar evento pago. O que o Claude ensinou e ainda não entrou: ir da notícia ao site do financiador quando o texto diz «Acesse: endereço»; não aceitar política de privacidade como edital; quando a notícia traz dois prazos, separar por categoria. São 12 lições guardadas, sobretudo de edição antiga (7). O motor não usa nenhuma sozinho.

**Arquitetura e desenho.** O desenho tem fontes demais para pouco resultado: 10 fontes, e 5 delas nunca trouxeram nada em 53 a 59 leituras (GrantLab, Mosaico, painel de transparência e os dois mapas de site desses endereços), além da categoria «editais». A melhor ideia do motor é a «seleção mensal»: uma lista curada, lida edital por edital, com o link de quem paga. Ela depende de o título seguir um molde (ter «editais» e depois «inscri») e de cada parágrafo ter certos verbos. Se o GIFE mudar o jeito de escrever, a fonte silencia e a Sala mostra «sem mudança», que parece normal. Ela está assim em 53 de 55 leituras. O desenho deve girar em torno dessa seleção, com um aviso quando passar um mês sem edição nova.

**Ruído.** 64 dos 88 livros lidos foram descartados e 21 já estavam encerrados. Quase todo o ruído veio do mapa do site: 63 descartes, 20 encerrados e 1 válido. Esse ruído secou: 2 livros novos em dezembro. Os filtros de hoje barrariam 21 dos 64 descartes só pelo título; os outros são notícia antiga, que a idade já corta. Não precisa de mais vetos.

**Cobertura para OSC de Goiás.** Perde pouco que outro motor não ache, porque republica. O risco real é a seleção mensal parada desde novembro: não conferi ao vivo se o GIFE deixou de publicá-la ou se o molde parou de reconhecê-la. Perde também o edital de inscrição contínua, porque exige uma data. A ligação com o financiador é fraca: nos 2 achados que viraram livro bom, o motor não gravou o site oficial em nenhum.

**Melhorias propostas**

1. **Aviso próprio quando a seleção mensal passar 35 dias sem edição nova, e uma leitura única pelo Claude no Chrome para dizer se ela acabou ou mudou de título** Ganho: A única lista curada do motor deixa de falhar em silêncio Medida: Data do último item novo da fonte no Cérebro; pelo menos uma edição por mês desmembrada Esforço pequeno. Risco: Aviso falso em janeiro, mês de recesso Onde: eldorado/motores/canal/config/gife.toml (fonte «a seleção mensal…», filtro lista='(?i)editais.*inscri'); situação da fonte em motor.py:_por_que_muda.
2. **Parar de gastar leitura com GrantLab, Mosaico e painel de transparência, que não publicam edital aberto: mantê-los só para vigiar** Ganho: Menos leituras diárias sem resultado e relatório mais limpo Medida: 0 achados em 53 a 59 leituras cada; conferir 30 dias depois que nenhum edital saiu deles Esforço pequeno. Risco: Toca a R49 (todo local é lido todo dia) e a R51 (quem decide o local que sai é a titular) Onde: gife.toml, as cinco [[fonte]] com 0 achados. **Depende da sua decisão.**
3. **Seguir o link do financiador quando o texto diz «clique aqui», «acesse», «regulamento» ou «inscreva-se»** Ganho: O livro nasce com o edital verdadeiro, e não com a notícia Medida: Achados de livros bons com link oficial gravado pelo motor: hoje 0 de 2 Esforço médio. Risco: Seguir link errado; exigir outro domínio e que o texto lido fale do mesmo edital Onde: eldorado/motores/descoberta/fonte_oficial.py: ROTULO_OFICIAL e candidatos() (melhoria comum).

<details><summary>Evidências</summary>

- biblioteca.db, achado + veredito (origem chrome/titular, último de cada livro): 93 livros; descartar 64, encerrada 21, válido 2, arquivar 1
- cerebro.db, motor_fonte motor='gife': seleção mensal 55 leituras, 53 sem mudança, 6 achados; GrantLab 53/0, Mosaico 53/0, painel 53/0, mapas 53/0 e 59/0, categoria editais 53/0
- Achados por fonte × veredito: mapa do site = 63 descartes, 20 encerradas, 1 válido
- Teste do léxico atual sobre os títulos já trazidos: 21 de 64 descartes barrados; os 2 livros bons passam
- Lições: relatorios/aprendizado/LICOES-POR-MOTOR.md, seção gife
- WebSearch de 01/01/2027: não mostrou edição de dezembro ou janeiro da seleção (isso não prova que não exista)

</details>

### 31 · ABCR

**Situação: cumpre em parte** (`site-abcr`)

**O que mudou desde 31/12.** Mudou para melhor no resultado: agora tem 3 livros no Farol (eram 2 na ficha), porque o edital de R$ 1 milhão do Fundo Brasil, achado em 23/12, foi validado em 31/12. O motor foi o primeiro a achar 2 dos 3. O mapa do site agora só entrega o que está na pasta /editais/. A pasta captadores.org.br/abcr virou «endereço frio»: 12 livros lidos, nenhum aproveitado.

**Aprendizado.** É um bom exemplo de lição que virou filtro: palestrante, ingresso, curso, congresso e assunto interno da associação já saem. O prazo sem ano («até 31 de janeiro») passou a valer com a data da notícia; testei e funciona. Falta entrar: quando a notícia fala em «site oficial do prêmio», ir até ele; e juntar pelo endereço oficial. O edital do Fundo Brasil está hoje em duplicidade no Farol, um livro vindo da ABCR e outro de outro motor.

**Arquitetura e desenho.** O desenho serve e é o modelo para sites de notícia: uma consulta direta à categoria «Editais», pelos mais novos, com filtro de título, idade e prazo. É rápido (cerca de 20 segundos por execução). As outras três fontes repetem a principal: a página /editais/ deu 0 achados em 53 leituras e a categoria deu 1 (um evento, descartado). Ficam como reserva. O que falta é o passo seguinte: da notícia ao edital.

**Ruído.** 50 descartes e 19 encerrados em 81 livros lidos; 7 válidos (8,6%). O mapa do site respondia por 33 descartes e nenhum válido, e já foi cortado. Os filtros de hoje barram 24 dos 50 descartes pelo título e nenhum dos 7 bons. Em dezembro entraram só 3 achados: 2 bons e 1 evento.

**Cobertura para OSC de Goiás.** Boa para editais nacionais de fundações e empresas. Escapou o edital contínuo do Instituto Impactarte: a notícia está na própria ABCR, e o livro, hoje no Farol, veio por outro motor. A causa provável é a exigência de data de encerramento, que barra quem diz «fluxo contínuo».

**Melhorias propostas**

1. **Aceitar «inscrições em fluxo contínuo» sem data, como já se faz no Capta e na Conjunta** Ganho: Recupera o tipo de edital que ficou de fora (Impactarte) Medida: Livros contínuos trazidos em 30 dias e quantos o Claude aproveitou Esforço pequeno. Risco: Página antiga que diz «contínuo» e já fechou; a idade máxima de 120 dias reduz isso Onde: eldorado/motores/canal/config/site-abcr.toml, [lexico]: aceita_continuo = true. **Depende da sua decisão.**
2. **Gravar o site do financiador citado na notícia** Ganho: Poupa a leitura mais cara, a do Claude, e ajuda a juntar os repetidos Medida: Link oficial gravado pelo motor nos achados de livros bons: hoje 0 de 7 Esforço médio. Risco: Link errado; conferir se o texto fala do mesmo edital Onde: fonte_oficial.py:candidatos() (melhoria comum).
3. **Unir os dois livros do Fundo Brasil que têm o mesmo endereço oficial** Ganho: A titular vê cada oportunidade uma vez Medida: Livros vivos do Farol com o mesmo endereço específico: zero Esforço pequeno. Risco: Unir chamadas diferentes publicadas na mesma página Onde: regra de união (eldorado/base/cartorio/origem.py: link_especifico); livros L-bc5f4a71593d0717 e L-71793fd77976440f.

<details><summary>Evidências</summary>

- achado + veredito: 85 livros, 81 lidos, 7 válidos, 50 descartes, 19 encerradas; 3 no Farol, 2 achados primeiro por ele
- motor_fonte: API 121 leituras e 43 achados; mapa 121/72; página 53/0; categoria 53/1
- Por fonte: mapa = 33 descartes, 11 encerradas, 0 válidos
- cerebro.db, medicao 'motores:frios': captadores.org.br/abcr = 12
- motor.py:556 (_prazo_vigente_no_texto) testado: «inscrições até 31 de janeiro» com publicação em 28/12/2026 → 31/01/2027
- L-0059dea383da1a71 (Impactarte): tem link de captadores.org.br/editais e não foi trazido por site-abcr
- Farol: L-bc5f4a71593d0717 e L-71793fd77976440f com o mesmo link oficial

</details>

### 32 · Observatório do Terceiro Setor

**Situação: cumpre** (`site-observatorio-terceiro-setor`)

**O que mudou desde 31/12.** Nada de novo entrou em 31/12 nem em 01/01; o último achado é de 21/12. O acerto, pelos livros que o Claude leu, é de 9 válidos em 25 (36%), o melhor deste grupo entre os que trazem volume. Saíram videocast, página de seção e formação gratuita.

**Aprendizado.** Poucas lições (2), porque erra pouco. As duas dizem a mesma coisa: o edital verdadeiro está no último link da notícia («clique aqui», «site do prêmio»), e o regulamento em Word da própria empresa vale como oficial. Isso ainda não entrou: testei o programa com «clique aqui», «site do prêmio» e «regulamento» apontando para outro site, e ele ignora os três quando não é arquivo.

**Arquitetura e desenho.** Serve bem. O canal de notícias (RSS) é leve e traz a maior parte. As outras quatro fontes são redundância barata e ajudam: o Prêmio L'Oréal veio da seção temática, e o caso de Campinas, do mapa. Não mexer no descobrir; melhorar só o «chegar ao edital».

**Ruído.** Baixo: 8 descartes e 1 arquivado em 25 lidos. Os filtros de hoje já barram 4 dos 8 pelo título, e os 9 bons passam. O que sobra é edital para uma só cidade (Casa Hacker, Campinas), que só o texto revela.

**Cobertura para OSC de Goiás.** Traz o que quase ninguém traz: um livro do Farol veio só por ele, embora seja repetido de outro. A notícia do Impactarte, contínuo, também está neste site e não entrou por este motor. O prazo médio ao chegar é curto: metade dos abertos tinha 15 dias ou menos pela frente.

**Melhorias propostas**

1. **Seguir o link final da notícia até quem paga o edital** Ganho: Livro completo no primeiro dia, num motor em que um de cada três serve Medida: Link oficial gravado pelo motor nos achados bons: hoje 6 de 14; meta de 11 (meta minha, não medida) Esforço médio. Risco: «Clique aqui» que leva a propaganda; abrir só um por notícia e conferir o texto Onde: eldorado/motores/descoberta/fonte_oficial.py: ROTULO_OFICIAL e candidatos(); aceitar página comum, não só arquivo, quando for outro site e não for divulgador.
2. **Juntar o Prêmio Isabel Salgado, hoje em quatro livros do Farol, todos com o mesmo endereço oficial** Ganho: Farol sem repetição Medida: Um só livro vivo para prosas.com.br/editais/19305 Esforço pequeno. Risco: Um deles trata da formação em gestão ligada ao prêmio, não da inscrição: conferir antes de unir Onde: regra de união; L-6ffc3de3644dc637, L-eb55fa742194c28a, L-81b8292ce6a136d3, L-156d269d243e0a12.
3. **Aceitar inscrição contínua** Ganho: Traz casos como o Impactarte Medida: Contínuos trazidos e aproveitados em 30 dias Esforço pequeno. Risco: Baixo, pela idade máxima de 180 dias Onde: site-observatorio-terceiro-setor.toml: aceita_continuo = true. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- achado + veredito: 35 livros, 25 lidos, 9 válidos, 8 descartes, 5 encerradas, 1 arquivar; 2 no Farol
- motor_fonte: RSS 112 leituras/20 achados; seção 52/4; mapa 52/7; página 112/1; categoria 52/1
- fonte_oficial.candidatos testado com HTML simulado: «clique aqui», «site do prêmio» e «regulamento» para página de outro site → lista vazia; «Link oficial» → aceito
- livro_dados.inscricao_fim × data do achado: 16 abertos ao chegar, mediana de 15,5 dias
- Farol: 4 livros vivos com prosas.com.br/editais/19305

</details>

### 33 · Rede Filantropia

**Situação: cumpre** (`site-rede-filantropia`)

**O que mudou desde 31/12.** A notícia de 2015 (Cultura Inglesa) foi arquivada, e o defeito que a deixou entrar foi corrigido: a data do bloco de notícias relacionadas não conta mais. Entraram filtros para bolsa médica, trainee e exames. Sem achado novo desde 29/12. São 5 livros vivos no Farol, 2 achados primeiro por ele.

**Aprendizado.** As lições que estavam perdidas em 31/12 viraram filtro em boa parte. Falta: o texto que diz «inscrições pelo site: endereço», escrito sem link; o programa de pesquisa científica (o dos Emirados ainda passaria); e não dar ao edital o estado da sede do divulgador: a ficha das Lojas Renner ficou «SP», e o programa é nacional.

**Arquitetura e desenho.** Serve, com uma troca de peso. A consulta direta ao site é pequena e certeira: 4 achados, 2 no Farol. A busca aberta em buscador é larga e suja: 54 achados e a maior parte do ruído, mas 4 dos livros do Farol passaram por ela. Por isso não deve sair. Deve passar por um filtro mais duro: resultado de buscador só entra com data de publicação recente. A página inicial deu 0 achados em 116 leituras.

**Ruído.** 24 descartes, 2 arquivados e 17 encerrados em 51 lidos; 7 válidos (14%). Dos 24 descartes, 21 passaram pela busca aberta. Os filtros atuais barram 10 pelo título, e os 7 bons passam. Quem chega encerrado (17) é mais problema de atraso do que de lixo.

**Cobertura para OSC de Goiás.** Boa em prêmios de empresa e saúde (Amgen, L'Oréal, Renner). A palavra «encerra» está entre os vetos do título: um título como «encerra amanhã o prazo do edital…» é barrado. Não achei caso real perdido por isso, mas é um risco desnecessário.

**Melhorias propostas**

1. **Exigir, só nos resultados do buscador, que a data da publicação seja lida e recente; sem data, não entra** Ganho: Corta a origem de 21 dos 24 descartes Medida: Descartes vindos da busca aberta em 30 dias; os 4 livros do Farol que passaram por ela têm de continuar entrando no teste Esforço médio. Risco: Página boa sem data visível; testar antes com o histórico Onde: site-rede-filantropia.toml, [fonte.lexico] da «busca aberta»; motor.py:_velha_pela_pagina.
2. **Ler o endereço escrito por extenso («inscrições pelo site www…») como candidato a oficial** Ganho: Chega ao edital de quem não põe link Medida: Link oficial gravado pelo motor nos achados bons: hoje 1 de 8 Esforço médio. Risco: Endereço citado que não é do edital; confirmar pelo texto Onde: fonte_oficial.py:candidatos(), lendo também o texto, não só os links.
3. **Trocar o veto «encerra» por «inscrições encerradas» e acrescentar «programa de pesquisa»** Ganho: Deixa de barrar o último aviso de um edital aberto e barra a chamada científica Medida: Os 7 bons continuam passando; o caso dos Emirados passa a sair Esforço pequeno. Risco: Muito baixo Onde: site-rede-filantropia.toml, segundo item de vetos.

<details><summary>Evidências</summary>

- achado + veredito: 57 livros, 51 lidos, 7 válidos, 24 descartar, 2 arquivar, 17 encerrada; 5 no Farol, 2 primeiro
- motor_fonte: API 57 leituras/4 achados; página inicial 116/0; busca aberta 116/54; subpáginas 53/4
- Por fonte: busca aberta = 21 descartes, 18 encerradas, 4 Farol, 2 válidos
- L-685e78aea0974656 (Cultura Inglesa) → arquivar; motor.py:638 (_sem_relacionadas)
- L-274d0251602f77df: uf SP em programa nacional (lição e tabela livro)
- site-rede-filantropia.toml, vetos, segundo item: termina em «/encerra»

</details>

### 34 · IDIS

**Situação: cumpre em parte** (`site-idis`)

**O que mudou desde 31/12.** Entraram filtros para artigo, entrevista, estudo e guia. Nenhum achado novo; o último é de 09/11. A decisão que falta (criar livro para a chamada do próprio IDIS) continua sem resposta.

**Aprendizado.** Aprendeu a calar: os filtros atuais barram os 12 descartes do histórico. Mas aprendeu demais em duas palavras: o título que tem «pesquisa» ou «patrimônio» é barrado mesmo quando fala em edital. Testei «edital de pesquisa de impacto social para OSCs» e «edital de patrimônio cultural para OSCs»: os dois saem.

**Arquitetura e desenho.** Como vigia está certo e é barato. O problema é o papel. O achado de um vigia não vira livro. O IDIS às vezes é o próprio organizador da chamada («Territórios em Rede», com o Einstein). Se isso se repetir, o sistema vê, registra e não avisa ninguém. A peça já existe: um campo que deixa abrir livro só quando o título diz que abre inscrição, usado na Câmara de Goiânia.

**Ruído.** Zero hoje. No passado, 12 descartes em 13 livros lidos, todos artigo ou estudo.

**Cobertura para OSC de Goiás.** Perde a chamada do próprio IDIS, que é rara e boa. Também trata o regulamento guardado no site dele como de mero divulgador.

**Melhorias propostas**

1. **Abrir livro só quando o título disser que há inscrição, edital ou chamada aberta; o resto segue vigiado** Ganho: A próxima «Territórios em Rede» vira livro no dia Medida: Livros criados em 90 dias; aceitável até 1 descarte por mês Esforço pequeno. Risco: Muda o papel dado na R70, mesmo que só para esses títulos Onde: site-idis.toml, nas fontes: cria_livro_se = "abre(m)? inscri/inscricoes abertas/chamada publica/edital" (motor.py:_abre_livro). **Depende da sua decisão.**
2. **Tornar condicionais os vetos «pesquisa», «patrimônio», «evento» e «fórum»: não valem quando o título chama entidades ou projetos** Ganho: Não cala um edital verdadeiro por uma palavra Medida: Os 12 descartes continuam barrados no teste; os dois títulos de exemplo passam Esforço pequeno. Risco: Mínimo, porque continua sendo vigia Onde: site-idis.toml, segundo item de vetos: prefixo «duvidoso:», que já existe.

<details><summary>Evidências</summary>

- achado + veredito: 15 livros, 13 lidos, 12 descartar, 1 manter; último achado 09/11/2026
- motor_fonte: RSS 108 leituras/7 achados; página 108/4; mapa 53/5; busca «chamada» 53/0
- Teste do léxico: 12 de 12 descartes barrados
- motor.py:1782 (_abre_livro) e CfgFonte.cria_livro_se
- relatorios/ELDORADO-RELATORIO-CORRECOES…-2026-12-31.md, site-idis: «Pendente: … decisão da titular»

</details>

### 35 · CapitaAI

**Situação: cumpre em parte** (`site-capitaai`)

**O que mudou desde 31/12.** Em 31/12 passou a ler a prefeitura no guia da página e a seguir o link rotulado como oficial. De 31/12 a 01/01 criou 7 livros: 6 já foram arquivados e 1 não foi lido. É amostra pequena. Dos 9 achados desses dois dias, 5 já trazem link oficial (em dezembro eram 24 de 131). Há 23 livros vivos no Farol, 16 achados primeiro por ele e 13 só por ele.

**Aprendizado.** É o segundo que mais recebeu lições: 160. As de compra pública, merenda, PMI e Itaipu viraram filtro. O que a lista de trabalho mais aponta hoje: fora do território (83), edição antiga (22) e link oficial genérico (21). Não entraram: a fundação de pesquisa de outro estado (Sergipe, três vezes, em 01/01); o preço da assinatura do site (R$ 147) lido como valor do edital; e juntar com o livro que já está no Farol (dois repetidos em 01/01). O mecanismo novo de «endereço frio» quase não ajuda aqui: ele mede por pasta do site, e quase tudo vem de uma só, /captacao, onde estão os bons e os ruins.

**Arquitetura e desenho.** O desenho funciona e é rápido (8 a 18 minutos por dia). Dois ajustes. Primeiro, o mapa geral do site não serve: a memória do sistema registra 6.290 endereços, e 4.784 são páginas de «mapa das emendas»; como a leitura para em 2.000, gasta-se a vaga com o que não é edital. Essa fonte rendeu 2 livros do Farol e 66 não aproveitados. Segundo, o texto do site é propaganda reescrita: nenhum dado da ficha deveria valer sem o edital oficial aberto. O motor deve ser tratado como indicador de endereço, não como fonte de conteúdo.

**Ruído.** 813 livros lidos: 576 descartados, 86 arquivados, 94 encerrados, 46 válidos (5,7%). Os filtros de hoje já barrariam 270 dos 576 descartes. Nos 104 não aproveitados lidos desde 10/12, os motivos mais citados são pesquisa e universidade (21) e sede ou domicílio fora de Goiás (18). A palavra «encerrado» colada no título pede cuidado: o site marca assim dois editais que estão vivos no Farol (Instituto ACP e First Solar Toledo).

**Cobertura para OSC de Goiás.** É um dos dois motores de divulgação que mais alimentam o Farol. Tem um ponto cego: oito livros contínuos do Farol passaram por aqui, mas a exigência de data barra os próximos que só digam «contínuo». O site tem 102 páginas de «empresas patrocinadoras», que não são edital, mas servem ao Interceptador na busca de patrocínio.

**Melhorias propostas**

1. **Arquivar, e não barrar, a chamada de fundação estadual de pesquisa de outro estado e a bolsa acadêmica, sem gastar a leitura do Claude** Ganho: Tira da fila o tipo de ruído mais citado desde 10/12 Medida: No histórico, a expressão que testei pega 39 não aproveitados e 3 dados como bons (Finep/PRONINC, Facepe/museus e Fapergs/recém-doutor): o filtro só entra depois de tratar os três Esforço médio. Risco: Perder chamada de pesquisa que aceita associação, como a da Finep: por isso arquivar, não barrar. A dispensa continua só do Claude no Chrome Onde: eldorado/base/missao/regras_portao.py (PESQUISADOR) com a lista das fundações de fora de GO; exceção quando o título chama entidades ou projetos. **Depende da sua decisão.**
2. **Trocar o mapa geral pelo filtro da pasta /captacao/** Ganho: A leitura deixa de ser tomada pelas páginas de emendas Medida: Endereços lidos por dia e achados que vieram só dessa fonte Esforço pequeno. Risco: Baixo: a fonte «mapa do site de captação» já cobre essa pasta. Conferir que o filtro age antes do limite de 2.000 Onde: site-capitaai.toml, fonte «Mapa do site — capitaai.com.br»: filtro = { link = "/captacao/" }.
3. **Ignorar preço de assinatura e qualquer valor da ficha quando não houver edital oficial lido** Ganho: Acaba o erro dos R$ 147 Medida: Livros deste motor com valor tirado do próprio divulgador: zero Esforço pequeno. Risco: Livro sem valor até achar o oficial, o que é mais honesto Onde: eldorado/motores/leitura/enriquecer.py e certificação do valor: recusar trecho com «assin», «plano», «por mês» quando o domínio é divulgador.
4. **Não barrar pelo «encerrado» do título quando o livro é contínuo ou já está vivo no Farol; conferir no site oficial** Ganho: Não perde a reabertura de um edital contínuo Medida: Os 2 casos do Farol deixam de ser barrados no teste Esforço médio. Risco: Algumas páginas a mais para ler Onde: site-capitaai.toml, veto «encerrad[oa]\s*$».

<details><summary>Evidências</summary>

- achado + veredito: 897 livros, 813 lidos, 46 válidos, 576 descartar, 86 arquivar, 94 encerrada; Farol 23, primeiro em 16, só ele em 13
- Por fonte: captação = 21 Farol e 22 válidos; mapa geral = 2 Farol, 1 válido, 38 descartar, 28 arquivar
- motor_mapa_dominio.vistas: 6.290 endereços (mapa-das-emendas 4.784; captacao 893; empresas-patrocinadoras 102)
- estrutura_site.py:94 mapa_do_site(limite=2000)
- achado de 31/12 a 01/01: 9, com link oficial em 5; dezembro (1 a 30): 131 e 24
- L-0e73b041d2c427ae (R$ 147) e vereditos FAPITEC de 01/01/2027
- Teste do léxico: 270 de 576 descartes barrados; 3 livros do Farol e 6 válidos também barrariam, entre eles os marcados «encerrado»

</details>

### 36 · Prosas

**Situação: não cumpre** (`site-prosas`)

> **Nota da revisão:** A lacuna é real, mas os editais citados chegaram por outros motores.

**O que mudou desde 31/12.** A correção de 31/12 entrou no ar e a primeira leitura foi feita em 01/01 às 04h33. O endereço novo (centraldeeditais.prosas.com.br) abriu, mas não rendeu nenhum achado: 14 itens foram barrados na porta naquela execução, e o motivo não fica guardado. A lista pública antiga continua com «a página não existe» (7 falhas). Ou seja: o conserto abriu uma porta, mas ainda não se provou que por ela passam editais. O último achado que veio das próprias fontes é de 09/11.

**Aprendizado.** As três lições do Claude foram escritas no programa em 31/12: guardar a página pública do edital, não guardar arquivo que vence e barrar cidade de outro estado. Falta a prova de que funcionam, porque nada entrou depois. Há um descompasso: o motor aprendeu a ler bem uma página que ele ainda não consegue alcançar.

**Arquitetura e desenho.** O desenho está voltado para a vitrine, e a riqueza está em outro lugar. O Prosas é onde muitos editais moram, cada um com um número (prosas.com.br/editais/19305). Outros motores trouxeram 88 livros com link do Prosas que este motor nunca viu, 17 deles válidos. Três fontes abrem a mesma página comercial e duas subpáginas vigiam a mesma coisa. O desenho melhor: uma fonte de lista (a central nova), uma rota pelas páginas de cada patrocinador e a leitura direta do número quando outro motor citar o Prosas. O site pede que robôs não o leiam; vale só o caminho já decidido pela titular, sem contornar bloqueio.

**Ruído.** Nenhum hoje, porque nada chega. No passado: 16 descartes e 1 arquivado em 22 lidos, com 1 válido. Os filtros atuais barram 10 dos 17.

**Cobertura para OSC de Goiás.** É a maior lacuna deste grupo. Exemplos que existiam no Prosas e vieram por outros: Prêmio Isabel Salgado, Edital Social Anglo American Níquel, Ambev Bora Impactar, Funarte Marc Ferrez e BIP FIA. O sistema não os perdeu, mas chegou a eles por terceiros e, às vezes, tarde.

**Melhorias propostas**

1. **Uma leitura da central nova pelo Claude no Chrome, guardando só a estrutura da lista para o teste, e então acertar o leitor** Ganho: Saber se a lista está lá e por que 14 itens foram barrados Medida: Pelo menos 1 edital aberto entregue em 7 dias Esforço médio. Risco: A central pode montar a lista por script e não mostrar nada ao robô Onde: site-prosas.toml, fonte «Central de Editais (endereço novo)»; teste com um modelo da página montado à mão (sem cópia do site, R35).
2. **Se em 30 dias a central não render, passar o motor ao papel «lido pelo Claude», com a central como página do lote** Ganho: O melhor site de editais sociais passa a ser lido de verdade Medida: Editais do Prosas por mês trazidos por este motor Esforço pequeno. Risco: Aumenta a carga do Claude e muda o papel dado na R70 Onde: site-prosas.toml: papel = "claude" e [claude]. **Depende da sua decisão.**
3. **Incluir as páginas de patrocinadores já vistas no banco: bipesporte.prosas.com.br e boraimpactar.prosas.com.br, ao lado da Palmares** Ganho: Duas portas menores, com lista própria de editais Medida: Achados por fonte em 30 dias Esforço pequeno. Risco: Sem garantia de edital aberto; não conferi ao vivo. Fonte nova exige o sim da titular (R51) Onde: site-prosas.toml, novas [[fonte]] com links_de = ["prosas.com.br"]. **Depende da sua decisão.**
4. **Tirar a repetição: «Prosas — editais», «prêmios», «Central de Editais» de produtos.prosas e o alvo leem a mesma página comercial** Ganho: A Sala para de mostrar «sem mudança», que esconde a falha Medida: 103 de 110 e 51 de 53 leituras sem mudança Esforço pequeno. Risco: Toca a R49 e a R51 se o local sair; alternativa sem decisão: marcar como página comercial Onde: site-prosas.toml. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- motor_fonte em 01/01/2027: central nova, 1 leitura, 0 achados, «lida, sem item novo do tema»; widget, 58 leituras, 7 falhas, «status 404»
- execucao_motor 2027-01-01T04:33: 0 achados, 14 barrados
- achado: último encontrado em 09/11/2026; 29 livros, 22 lidos, 1 válido
- Livros com domínio prosas.com.br trazidos só por outros motores: 88 (17 válidos, 22 encerrados, 25 descartar, 12 não lidos, 9 arquivar, 2 com outras marcas)
- motor_mapa_dominio: bipesporte.prosas.com.br e boraimpactar.prosas.com.br aparecem como domínio visitado
- WebSearch de 01/01/2027: a página de editais do Mapa das OSC (mapaosc.ipea.gov.br/editais) continua apontando para o Prosas

</details>

### 37 · Editais do Brasil

**Situação: não cumpre** (`editais-do-brasil`)

> **Nota da revisão:** Na pasta do Diário Oficial, a revisão contou 11 descartados, e não 14, e nenhum livro bom. O veto é seguro.

**O que mudou desde 31/12.** O ruído cresceu na virada do ano: em 31/12 e 01/01 entraram 12 páginas, todas do Diário Oficial copiado por este site. Nenhuma foi aproveitada: 11 dos 12 livros lidos ou excluídos são concurso, processo seletivo ou ato interno. O filtro novo entrou no ar depois dessas leituras: a execução seguinte, às 04h34 de 01/01, não trouxe nada. A pasta /diario-oficial já é «endereço frio».

**Aprendizado.** Esta é a lição mais clara do grupo, e está só pela metade: o sistema sabe que a pasta do Diário Oficial nunca deu nada, mas usa isso apenas para pôr o livro no fim da fila. Não impede a entrada. As lições do Claude pedem o veto de «convocação», «candidatos aprovados» e «processo seletivo simplificado» no começo do ato. O último não está na configuração para o texto da página, só para o título, e o título é «edital n 42 de 30 de dezembro», que não diz nada.

**Arquitetura e desenho.** O desenho tem um erro de origem: lê a cópia de uma coisa que outro motor já lê no original. O motor do Diário Oficial da União lê o próprio Diário, com recorte por ato. Aqui a mesma matéria chega sem título útil. Sem essa pasta, sobra a pasta /oportunidade, que é o motor de verdade e é pequena. Há ainda um defeito de leitura: o livro «Edital da Finep de R$ 50 milhões para cooperativas de catadores» aponta para a página do «Prêmio GovTech Summit 2027»; título e endereço são de coisas diferentes.

**Ruído.** 45 livros lidos: 40 descartados, 3 arquivados, 1 encerrado, 1 válido. Diário Oficial: 14 descartes em 14 lidos. Pasta /oportunidade: 26 descartes, 7 arquivados e 1 válido. O único válido é um edital da fundação de pesquisa de Pernambuco, que não parece servir a associação de Goiás.

**Cobertura para OSC de Goiás.** Nenhum livro no Farol em mais de dois meses. Um livro bom do Farol (Biblioteca Comunitária é Cultura Viva) tem página neste site, mas veio pelo motor antigo que lhe deu origem. Para associação de Goiás, este motor hoje não acrescenta nada que outro não traga.

**Melhorias propostas**

1. **Não deixar virar livro o que vem da pasta do Diário Oficial copiado** Ganho: Corta 14 de 14 descartes lidos dessa pasta, sem perder nenhum bom Medida: Zero livros dessa pasta em 30 dias; conferir no motor do DOU que os atos do dia foram vistos lá Esforço pequeno. Risco: Muito baixo: a fonte continua sendo lida (R49) e o original já é lido pelo motor 4 Onde: editais-do-brasil.toml, vetos_endereco: acrescentar "re:/diario-oficial/".
2. **Exigir que a página da pasta /oportunidade fale em organização, associação, entidade, coletivo ou projeto social** Ganho: Ataca os outros 26 descartes: pesquisador, startup e inovação para empresa Medida: Repassar pelo histórico e contar; só ligar se nenhum bom cair Esforço pequeno. Risco: O menu do site pode conter essas palavras; usar o texto principal Onde: editais-do-brasil.toml: exige_na_pagina, campo que já existe (motor.py:_motivo_da_leitura).
3. **Corrigir o título trocado com o endereço de outro item** Ganho: O livro diz o que o link mostra Medida: Trava com uma página de dois cartões vizinhos Esforço médio. Risco: Causa ainda não confirmada Onde: estrutura_site.links / titulo_do_bloco, caso L-edd7ffccc764c92e; verificar também a união de livros, que pode ser a causa.
4. **Se em 60 dias seguir sem livro no Farol, passar a vigia** Ganho: Nenhum ruído, e o site continua lido Medida: Livros no Farol em 60 dias Esforço pequeno. Risco: Muda papel (R70) Onde: editais-do-brasil.toml: papel = "vigia". **Depende da sua decisão.**

<details><summary>Evidências</summary>

- motor_entregue: 7 em 31/12 (03h36 a 03h39) e 5 em 01/01 (03h23 a 03h28), todos de /diario-oficial
- execucao_motor 2027-01-01T04:34: 0 achados, 1.963 barrados
- Veredito por pasta: /diario-oficial = 14 descartar, 4 não lidos; /oportunidade = 26 descartar, 7 arquivar, 1 encerrada, 1 válido, 13 não lidos
- cerebro.db 'motores:frios': editaisdobrasil.com/diario-oficial = 10
- editais-do-brasil.toml, [lexico]: vetos_pagina tem só duas expressões de concurso
- L-edd7ffccc764c92e: título da Finep com link …/premio-govtech-summit-2027…
- config/dou.toml: o motor 4 lê o DOU na origem

</details>

### 38 · Bússola Social

**Situação: cumpre em parte** (`bussola-social`)

**O que mudou desde 31/12.** É a melhor notícia do grupo. As fontes novas foram lidas pela primeira vez em 01/01, às 15h27, e duas funcionaram: a página da Petrobras trouxe o «Edital Catadores OGR 2026» e a da Takeda trouxe o «1º CAPTA 2026». São os primeiros editais de verdade na vida do motor. Os dois ainda não foram lidos pelo Claude. Outros dois itens da Petrobras, de 2021, foram barrados pelo portão. A terceira fonte, o blog, falhou duas vezes com «a página não existe», e pela própria observação da configuração deve ser corrigida ou retirada.

**Aprendizado.** Tinha uma lição só, e ela foi atendida em parte: as páginas comerciais não viram mais livro. Falta tirar o alvo antigo (a vitrine da Bússola), que já virou livro três vezes por ser a própria página da fonte, e a regra simples «livro não pode ter como link a página da própria fonte nem como órgão o nome do motor».

**Arquitetura e desenho.** O desenho novo é o certo: a Bússola é a porta de inscrição de vários financiadores, e cada um tem a sua lista em /nome/editais. O motor deve virar «a lista dos investidores», com uma linha por financiador. Hoje são dois, e o banco já conhece outros três endereços. A lista completa de investidores não está em nenhuma página que eu tenha visto. Cada nome novo que aparecer em qualquer motor deveria ser sugerido para entrar aqui.

**Ruído.** Ao todo, 6 livros: 4 lidos, nenhum válido, todos páginas da própria empresa. A partir de agora o ruído provável é o edital antigo, pois a lista da Petrobras ainda mostra 2021. O portão barrou os dois.

**Cobertura para OSC de Goiás.** Faltam os financiadores que usam a Bússola e já apareceram: Capemisa Social, Porto Seguro (Grande São Paulo) e ArcelorMittal. Nas notícias aparecem também Futuro Bem Maior (nacional, encerrou em 17/08/2026) e Casa dos Ventos. Para Goiás, os que mais interessam são os nacionais: Petrobras, Takeda, Capemisa e Futuro Bem Maior.

**Melhorias propostas**

1. **Acrescentar as listas dos investidores já conhecidos: capemisa_social, arcelormittal e portoseguro** Ganho: De dois para cinco financiadores pelo mesmo caminho que acabou de funcionar Medida: Cada lista lida sem erro; editais abertos por lista em 60 dias Esforço pequeno. Risco: Porto e ArcelorMittal costumam ser regionais: o filtro de território precisa ler a página. Fonte nova pede o sim (R51) Onde: bussola-social.toml, novas [[fonte]] em https://investidor.bussolasocial.com.br/<nome>/editais. **Depende da sua decisão.**
2. **Corrigir ou retirar o endereço do blog, que não existe** Ganho: Sem falha diária na Sala. O blog tem posts nessa pasta, mas não uma página de lista Medida: Situação da fonte no Cérebro sem «404» Esforço pequeno. Risco: Nenhum: a configuração já previa isso Onde: bussola-social.toml, fonte «Bússola — blog, editais e oportunidades».
3. **Regra geral: nenhum livro pode ter como link a página da própria fonte** Ganho: Acaba a vitrine virando livro, aqui e nos outros motores Medida: Livros com link igual a uma fonte: contar antes e depois Esforço pequeno. Risco: Página única que é, ela mesma, o edital: abrir exceção para alvo e para quem publica o próprio edital Onde: motor.py:_motivo_entrada, comparar pista.link com os endereços de [[fonte]] e [[alvo]]; retirar o alvo f260-captacao-217.
4. **Quando qualquer motor achar link investidor.bussolasocial.com.br/<nome>, sugerir esse nome como fonte nova** Ganho: A cobertura cresce sozinha, com aprovação humana Medida: Nomes sugeridos por mês Esforço médio. Risco: Baixo; só sugere Onde: lista no Cérebro, por evento, lida no relatório do motor.

<details><summary>Evidências</summary>

- motor_fonte em 01/01/2027: Petrobras 1 leitura/3 achados; Takeda 1/1; blog 2 leituras, 2 falhas, 404
- achado de 01/01: …/petrobras/editais/955 (aceito, L-e8f6cbcdefd44514), …/takeda/editais/914 (aceito, L-de64b4452fcc6690), 242 e 239 de 2021 (barrados)
- achados de outros motores com investidor.bussolasocial.com.br: portoseguro, capemisa_social, arcelormittal, petrobras
- LICOES-POR-MOTOR.md, seção bussola-social (captacao-217)
- WebSearch de 01/01/2027: Futuro Bem Maior com inscrição só pela Bússola até 17/08/2026 (diariodopara.com.br); Casa dos Ventos até 24/03/2026 (opovo.com.br). O nome de cada um no endereço da Bússola não foi conferido

</details>

### 39 · Mapas Culturais

**Situação: cumpre em parte** (`plataforma-mapas-culturais`)

**O que mudou desde 31/12.** A configuração foi trocada em 31/12 às 19h14 (commit eee3f9dfb4). Aparecida de Goiânia e a CultBR passaram a ser lidas pelo endereço de dados da plataforma, e o cadastro permanente de pontos de cultura saiu. A leitura de 01/01 (03h UTC) ainda foi feita com a configuração antiga, então nenhum efeito foi visto ao vivo. Números: 11 livros, 7 decididos, 1 bom. Esse bom (Biblioteca Comunitária é Cultura Viva, do Ministério da Cultura) está no Farol, mas outro motor o achou antes.

**Aprendizado.** O motor recebeu 3 lições: a regra para a plataforma do Ceará (fonte que já saiu), ler o Mapa da Cultura com a página montada pelo navegador, e não aceitar nome de pessoa como órgão. A troca do órgão já foi feita em Aparecida, com nome fixo. Há uma lição nova: a Secretaria de Cultura de Goiás passou seus editais para o sistema Baru 2.0, com login, e o Mapa Goiano não teve nenhuma oportunidade criada em 30 dias. Essa lição ainda não virou mudança de fonte.

**Arquitetura e desenho.** O desenho é bom: lê dados organizados, com prazo e link. Há três pontos fracos. (1) As duas fontes do Mapa Goiano têm uma lista de palavras própria, mais estreita que a do motor. Ela não conhece PNAB, Cultura Viva, pontos de cultura nem termo de execução cultural. (2) A fonte das instâncias da plataforma (mapassaas) ainda é lida como página comum e só trouxe lixo. (3) A fonte federal não informa o estado, e município de fora passa quando o órgão vem com nome genérico.

**Ruído.** Pouco. De 13 achados únicos nos eventos, 6 são lixo que as palavras de hoje já barram: telas de busca chamadas «Edital», cadastro de pontos, recurso e contrarrazão. Dois editais de Morro do Chapéu (BA) ainda passariam hoje. No teste, só são barrados quando o órgão vem escrito como prefeitura.

**Cobertura para OSC de Goiás.** Perda comprovada: entre 11/11 e 10/12 a plataforma de Aparecida tinha 7 editais da PNAB abertos. O Radar de Editais Culturais achou os 7, e este motor leu a mesma plataforma 53 vezes sem achar nenhum. A leitura nova deve corrigir, mas não foi conferida ao vivo. Faltam as plataformas próprias de outros municípios goianos. O Baru 2.0 não tem fonte em nenhum motor, e só as páginas públicas da Secult são lidas, pelo motor estadual.

**Melhorias propostas**

1. **Usar nas fontes do Mapa Goiano a lista de palavras do próprio motor e acrescentar «entidades culturais» e «Lei Goyazes».** Ganho: Passam chamadas de PNAB, Cultura Viva e subsídio a espaços, hoje barradas no teste. Medida: Os 7 títulos simulados barrados hoje passam, e os 6 lixos do histórico continuam barrados. Esforço pequeno. Risco: Pode entrar mais chamada só para artista pessoa física. A leitura da página filtra. Onde: eldorado/motores/canal/config/plataforma-mapas-culturais.toml, léxico das fontes do Mapa Goiano.
2. **Conferir na próxima leitura diária se Aparecida e CultBR entregam dados, e avisar na Sala quando uma fonte goiana ler 30 dias sem achado e outro motor trouxer edital do mesmo endereço.** Ganho: Evita repetir o caso de Aparecida: 53 leituras vazias com 7 editais abertos. Medida: Nenhum endereço goiano achado por outro motor e vazio no motor dono por mais de 7 dias. Esforço médio. Risco: Alerta falso em plataforma que está mesmo vazia. Onde: eldorado/base/cerebro/sinais_motores.py; eventos motor.fonte.
3. **Ler o município e o estado no fim do título («- Cidade/UF») e no resumo antes de criar o livro.** Ganho: Corta município do interior de outros estados, como já manda a regra de território. Medida: Os 2 de Morro do Chapéu barrados. Nenhum de Goiás perdido. Esforço pequeno. Risco: Cidade com o mesmo nome em Goiás. Exigir a sigla junto. Onde: eldorado/motores/canal/motor.py, _motivo_entrada.
4. **Trocar a fonte das instâncias (mapassaas) pelo endereço de dados, ou retirar se ele não existir.** Ganho: Fim de uma fonte com 43 falhas em 89 leituras e 3 achados inúteis. Medida: Achados úteis da fonte em 30 dias. Esforço pequeno. Risco: Nenhum conhecido. Onde: mesmo toml, fonte «Mapas Culturais SaaS».

<details><summary>Evidências</summary>

- biblioteca.db (após «FIM 0»), achado × último veredito origem chrome/titular: 11 livros; 4 descartar, 1 encerrada, 1 valido, 1 arquivar; 1 no Farol, primeiro motor outros-agregadores
- Eventos motor.fonte de 01/01: Aparecida 53 leituras, 53 sem mudança, 0 achados; mapassaas 89 leituras, 43 falhas, 3 achados
- biblioteca.db: achado com link portaldacultura.aparecida: site-radar-editais-culturais 7, plataforma-mapas-culturais 0
- plataforma-mapas-culturais.toml:91-97 (Aparecida por API) e :118 (termos do motor)
- Teste com o filtro real: 7 títulos goianos simulados barrados por «léxico» nas fontes do Mapa Goiano
- WebSearch: goias.gov.br/cultura/secult-goias-apresenta-nova-plataforma-baru-2-0-a-classe-artistica/

</details>

### 40 · Farol Cultural

**Situação: não cumpre** (`site-farol-cultural`)

**O que mudou desde 31/12.** Houve filtros novos em 31/12, ainda sem leitura registrada com eles. Os 12 achados de 01/01 entraram com a regra antiga e são do mesmo tipo de ruído. Hoje são 339 livros, 289 decididos e 4 bons (1,4%). Um está no Farol (Arranjos Regionais de Manaus), e outro motor o achou antes.

**Aprendizado.** É o motor que mais ensinou: 28 lições (14 de edição antiga, 11 de fora do território, 4 de credenciamento). Parte virou veto de palavra, mas o veto não funciona na fonte principal, porque o motor não vê o título verdadeiro. Ainda não entraram: ler «ONDE cidade · UF», tirar o estado do domínio oficial (Ceará, Espírito Santo, Pernambuco), usar a data final e guardar o link «edital oficial na fonte».

**Arquitetura e desenho.** Achei a causa do ruído. Na página de editais, quase todo link tem o texto «página do edital →», e o motor usa esse texto como título. Por isso os vetos de residência artística, credenciamento e resultado não têm o que barrar. O título verdadeiro está no endereço do link. O conserto é pequeno: tratar «página do edital» como título genérico e usar o endereço. Além disso, o território só é julgado antes de abrir a página. Depois da leitura, só cidade do interior é conferida.

**Ruído.** Alto. Dos 225 achados da página, 224 têm o título «página do edital». Com a regra de hoje, 147 ainda passam, e 108 deles são residências artísticas no exterior. Usando o endereço como título, passam 17, entre eles os goianos de Porangatu e Sanclerlândia. Essa página gerou 41 ligações com livros e nenhum bom, então o conserto não perde edital bom conhecido. O mapa do site tem ruído parecido: passam 257 de 371, e só 3 foram bons.

**Cobertura para OSC de Goiás.** Achou bons de Goiás: Sanclerlândia (pela lista de Goiás) e Guarinos (pelo mapa do site). A lista só de Goiás acertou 1 em 4 decididos, a melhor proporção do motor. As listas nacionais leem só as páginas 1 e 2.

**Melhorias propostas**

1. **Tratar «página do edital» como título genérico e usar o título do endereço antes dos vetos.** Ganho: Corta cerca de 88% do que a página ainda deixaria passar (147 para 17). Medida: Achados da fonte no histórico: 147 para 17, com Porangatu e Sanclerlândia mantidos. Esforço pequeno. Risco: Endereço sem palavras claras. Nesse caso, abrir a página e usar o título dela. Onde: eldorado/motores/canal/motor.py, TITULO_GENERICO e o trecho de título perto da linha 1762.
2. **Julgar o território de novo depois de ler a ficha: campo «ONDE», órgão e domínio oficial do estado.** Ganho: Barra municípios do Ceará, Espírito Santo e outros que chegam pelo mapa do site. Medida: Livros do motor fora de Goiás por semana. Nenhum dos 2 goianos bons perdido. Esforço médio. Risco: A regra R27/R52 mantém governo estadual e capital de outros estados. O corte vale só para o interior. Onde: eldorado/motores/canal/motor.py, _lugar_de_fora.
3. **Dar prioridade à lista de Goiás e ler mais páginas da lista nacional por dados. O mapa do site fica só para Goiás e nacional.** Ganho: Mais edital goiano e menos leitura inútil. Medida: Bons por 100 livros, hoje 1,4. Tempo de leitura, hoje cerca de 9.900 s desde 01/12. Esforço médio. Risco: O mapa do site trouxe 3 dos 4 bons. Por isso restringir, e não desligar. Onde: eldorado/motores/canal/config/site-farol-cultural.toml.
4. **Guardar o link «edital oficial na fonte» da ficha.** Ganho: O livro nasce com o endereço oficial e junta certo com os de outros motores. Medida: Percentual de livros do motor com link oficial. Esforço pequeno. Risco: Nenhum conhecido. Onde: eldorado/motores/descoberta/fonte_oficial.py.

<details><summary>Evidências</summary>

- biblioteca.db: 339 livros; 242 descartar, 33 encerrada, 9 arquivar, 4 valido, 1 verificado_prata; 1 no Farol (L-593f097401ade5d8, primeiro site-alteditais)
- Por fonte: «Farol Cultural — editais» 39 descartar, 1 arquivar, 1 sem decisão, 0 valido; «abertos de Goiás» 3 descartar, 1 valido; mapa do site 3 valido
- Simulação com _motivo_entrada + _lugar_de_fora sobre os eventos: 225 achados, 147 passam; com o endereço como título, 17
- cerebro.db, execucao_motor desde 01/12: 87 execuções, 149 achados, 9.899 s
- relatorios/aprendizado/LICOES-POR-MOTOR.md: 28 lições

</details>

### 41 · Editais Culturais

**Situação: cumpre em parte** (`site-editais-culturais`)

**O que mudou desde 31/12.** Nada de novo. Segue como vigia, lido todo dia sem novidade. 11 livros, 8 decididos, nenhum bom.

**Aprendizado.** Não há lição registrada na lista de trabalho. O que ele ensinou já está aplicado: as páginas de seção («Artes Visuais — Concursos, Prêmios e Editais 2025») e os concursos de fotografia não são edital.

**Arquitetura e desenho.** O site mistura divulgação paga de concursos com seções fixas. O papel de vigia é o certo, e um motor mais complexo não se paga aqui.

**Ruído.** Zero hoje. Dos 15 achados de outubro, as palavras atuais barram 13. Passam dois: «Editais Culturais Abertos 2026», que é uma lista, e um concurso de fotografia.

**Cobertura para OSC de Goiás.** Nenhum edital para OSC de Goiás perdido foi encontrado. O conteúdo é de concurso para artistas.

**Melhorias propostas**

1. **Abrir «Editais Culturais Abertos» como lista, e não como edital.** Ganho: Aproveita a única página do site que pode citar editais. Medida: Número de editais distintos tirados da lista em 30 dias. Se for zero, manter só a vigia. Esforço pequeno. Risco: Pouco retorno. Onde: eldorado/motores/canal/config/site-editais-culturais.toml.
2. **Manter como vigia, sem investir mais.** Ganho: Custo baixo: 332 s de leitura desde 01/12. Medida: Achados úteis por trimestre. Esforço pequeno. Risco: Nenhum. Onde: mesmo arquivo.

<details><summary>Evidências</summary>

- biblioteca.db: 11 livros; 7 descartar, 1 encerrada; 0 no Farol
- cerebro.db, execucao_motor desde 01/12: 63 execuções, 0 achados, 332 s
- Eventos motor.fonte: 108 leituras, 101 sem mudança em cada fonte
- Simulação sobre 15 achados: 13 barrados por léxico

</details>

### 44 · Capta

**Situação: cumpre** (`site-capta`)

**O que mudou desde 31/12.** Foi o que mais melhorou. A leitura pelo Claude, prevista desde 24/12, aconteceu em 31/12 e 01/01 e rendeu: agora são 4 livros no Farol, eram 1. Três chegaram pela leitura do Claude: Patrocínios Claro, Microapoio da Awesome Foundation e Instituto ACP. Os dois primeiros só este motor trouxe. A inscrição contínua passou a ser aceita, e a página didática «anexos» não vira mais livro.

**Aprendizado.** É a prova de que mudar quem lê valeu mais do que mudar filtro. As 4 lições são todas úteis e de um mesmo tipo: vigiar a página do próprio financiador, e não a notícia (Claro, Awesome Foundation). Isso ainda não virou nada. Os endereços oficiais descobertos aqui deveriam ser vigiados diretamente.

**Arquitetura e desenho.** O desenho atual (o Claude lê a lista, o robô tenta em paralelo) é o certo para um site que recusa a nuvem em parte dos dias: 55 falhas em 96 leituras da consulta direta. O robô teve 0 achados em dezembro. Ele fica como reserva, sem custo. Melhoria de desenho: a leitura do Claude deve ter dia certo e registro próprio, para a Sala saber se ela foi feita.

**Ruído.** Muito baixo: 8 lidos, 4 válidos, 2 arquivados, 1 descartado, 1 encerrado. Metade serve, a melhor proporção do grupo, com número pequeno.

**Cobertura para OSC de Goiás.** Cobre bem o que é contínuo e pequeno, que quase nenhum outro motor pega. Um livro do Farol, a doação do Governo do Japão (APC), está neste site e veio por outro caminho. O risco é a leitura parar de novo, como parou de 24 a 30/12.

**Melhorias propostas**

1. **Registrar a data da última leitura do Claude em cada página do lote e acender aviso na Sala depois de 7 dias sem leitura** Ganho: A parada de dezembro não se repete sem ninguém ver Medida: Dias desde a última leitura, por página Esforço pequeno. Risco: Nenhum Onde: painel: luz dos motores de papel «claude»; marca por evento no Cérebro.
2. **Transformar em vigia o endereço oficial dos contínuos já aprovados (Claro, Awesome Foundation, Impactarte, ACP)** Ganho: Saber no dia se fechou, mudou valor ou abriu ciclo Medida: Última visita de cada um no Cérebro Esforço pequeno. Risco: Baixo Onde: vigiar_original (motor.py:1378), que já visita o site oficial do livro: conferir se os quatro estão na rotina.
3. **Corrigir o título do livro do Instituto ACP, que é uma frase solta de outro divulgador («A Conjunta considera que este edital…»)** Ganho: A titular entende o que é Medida: Título com o nome do financiador e da chamada Esforço pequeno. Risco: Nenhum Onde: livro op-bb807427da98; regra de título (motor.py:_titulo_declarado).

<details><summary>Evidências</summary>

- achado: 31/12 e 01/01, fonte «leitura do Claude», Impactarte, ACP, Claro e Awesome Foundation
- achado + veredito: 11 livros, 8 lidos, 4 válidos; Farol vivo 4; só deste motor: L-3124b5aab705eea6 e L-a7a98bd5361874d5
- motor_fonte: API 96 leituras/55 falhas; página 71/24; mapa 74/28
- execucao_motor desde 02/12: 0 achados do robô em 101 execuções
- site-capta.toml: aceita_continuo = true; vetos_endereco /estrutura-do-projeto/
- op-037cacc836ae (APC do Japão): tem link de capta.org.br e não veio por site-capta

</details>

### 45 · AltEditais

**Situação: cumpre em parte** (`site-alteditais`)

**O que mudou desde 31/12.** O Farol subiu de 16 para 25 livros deste motor, porque o Claude leu a fila. Ele foi o primeiro em 15 e o único em 13. Dos 15 livros criados em 31/12 e 01/01, 12 foram arquivados e 3 são válidos (Cavalo Crioulo, Alternativa Film Festival e Prêmio UNESCO). A cidade de outro estado passou a sair pela ficha. O link oficial não melhorou: 1 em 18 nos últimos dois dias.

**Aprendizado.** É o site com mais lições: 290. Viraram filtro: região e estado da ficha, edital encerrado, startup, bolsa e produtora de cinema. O que mais aparece agora, e ainda não entrou, é o público: CAPES, CNPq, prêmio de conto, de roteiro, de fotografia. São editais reais que nunca servem a uma associação. O «endereço frio» não funciona aqui: das 2.676 páginas conhecidas, 2.629 estão na mesma pasta (/oportunidades). O jeito de aprender deste motor precisa ser por quem pode participar e por órgão, não por pasta.

**Arquitetura e desenho.** Aqui o desenho precisa mudar, por dois motivos. Primeiro, releitura: ao terminar a lista, o motor apaga a memória do que já recusou e no dia seguinte abre tudo de novo. São 52 a 58 minutos por dia, em três acionamentos, para trazer de 0 a 13 achados. Segundo, corte: a leitura do mapa do site para em 2.000 endereços, e a memória do sistema já tem 2.676. Cerca de 676 podem não ser olhados pelo mapa. Não conferi se os novos ficam no começo ou no fim da lista; se ficarem no fim, são eles que se perdem. O Espião já tem a solução pronta: lembrar por 30 dias a página recusada, ou 7 dias quando pode reabrir.

**Ruído.** 1.004 lidos: 634 descartados, 168 arquivados, 139 encerrados, 60 válidos (6%). Os filtros de título de hoje barram só 39 dos 802 não aproveitados. O ruído que resta não está no título, e sim em quem pode participar. Nos 175 não aproveitados desde 10/12, os motivos citam: fora de Goiás (44), pesquisa e universidade (30), pessoa física (30), artista ou autor (15). É barato de ler, porque a ficha do site diz o público.

**Cobertura para OSC de Goiás.** Principal motor de divulgação para o Farol, junto do CapitaAI. Perde por três razões: o corte nos 2.000, a exigência de data que barra o contínuo e o tempo gasto relendo. Chega em cima da hora: metade dos abertos tinha 12 dias ou menos pela frente.

**Melhorias propostas**

1. **Lembrar as páginas recusadas por 30 dias (7 quando puder reabrir), como o Espião já faz** Ganho: De quase uma hora por dia para poucos minutos (estimativa não medida); sobra tempo para as páginas novas Medida: Minutos por dia e execuções cortadas aos 20 min: desde 02/12, 67 de 147 Esforço médio. Risco: Página que muda depois de recusada: por isso os 7 dias quando a recusa foi por falta de prazo. A fonte continua lida todo dia (R49) Onde: motor.py:buscar() (a «rodada» que se apaga ao terminar) + pilotos/espiao.py:_memoria_dos_recusados; guardar por evento no Cérebro, só a marca do endereço.
2. **Ler o mapa inteiro, sem o corte de 2.000, com os de data mais nova primeiro** Ganho: Até 676 páginas que talvez nunca sejam vistas Medida: Endereços lidos × endereços do mapa; achados vindos da parte antes cortada Esforço pequeno. Risco: Sem a memória da melhoria anterior, aumenta o tempo: fazer as duas juntas Onde: estrutura_site.py:94 mapa_do_site(limite=2000): ordenar os endereços pela data antes de cortar e permitir limite por fonte.
3. **Ler na ficha o campo de quem pode participar e mandar direto ao arquivo o que é só para pessoa física, pesquisador ou universidade** Ganho: Ataca os dois públicos que mais aparecem no que não serve Medida: Repassar os 1.004 lidos: nenhum dos 60 válidos pode cair; contar quantos dos 802 saem Esforço médio. Risco: A ficha errar o público, como já ocorreu no CapitaAI: por isso arquivar, com volta fácil. Arquivar sem a leitura do Claude muda a rotina Onde: leitura/pagina.py já lê o bloco de dados da página (JSON-LD); usar em motor.py:_motivo_da_leitura, com destino «arquivo», sem descartar. **Depende da sua decisão.**
4. **Colher o PDF oficial e o endereço do órgão que a página mostra no texto** Ganho: Edital oficial no primeiro dia Medida: Achados com link oficial: novembro 21 de 313, dezembro 14 de 233, últimos dois dias 1 de 18 Esforço médio. Risco: Mais leituras; só fazer depois da memória Onde: fonte_oficial.py:candidatos(): endereços escritos por extenso e links .gov.br/…/editais.

<details><summary>Evidências</summary>

- achado + veredito: 1.231 livros, 1.004 lidos, 60 válidos, 634 descartar, 168 arquivar, 139 encerrada; Farol 25, primeiro em 15, único em 13
- execucao_motor: 28/12 a 01/01 = 54, 54, 52, 58 e 56 min por dia; 67 de 147 execuções desde 02/12 com 19 min ou mais
- motor_mapa_dominio.vistas: 2.676 endereços, 2.629 em /oportunidades; estrutura_site.py:94 limite=2000
- motor.py:buscar(), comentário de 24/12/2026: «terminada, a leitura seguinte começa de novo, com todas as páginas»
- Teste do léxico atual: 35 de 634 descartes e 4 de 168 arquivados barrados pelo título
- livro_dados.inscricao_fim × achado: 452 abertos ao chegar, mediana de 12 dias

</details>

### 46 · Licitário

**Situação: não cumpre** (`site-licitario`)

**O que mudou desde 31/12.** A lista «para ONG» voltou a falhar em 01/01 às 10h («o site só abre pelo computador local»), como o mapa do site. As duas páginas que o Claude deveria ler, a de Goiás e a de ONG, não têm nenhum achado registrado até agora: Capta já rendeu por esse caminho, o Licitário não. O filtro que lê cidade e estado na ficha entrou em 31/12, mas não chegou nada para testá-lo.

**Aprendizado.** Duas das três lições viraram filtro em 31/12: barrar a página «/fomento», que é só a lista, e ler «CE (Municipal)» e «Prefeitura de…» na ficha. A terceira falta: buscar o edital oficial pelo título, já que o site cobra para mostrar o link.

**Arquitetura e desenho.** O papel está certo (lido pelo Claude), mas a execução não chegou. A página certa é a de Goiás (/fomento/uf/go): é o único site do grupo com lista separada por estado. Ler a lista nacional pelo robô só trouxe Ceará, Pará e Espírito Santo. O robô deve sair do centro, e a página de Goiás deve ser a primeira do lote do Claude.

**Ruído.** 9 livros lidos: 7 descartados, 1 arquivado, 1 encerrado, nenhum válido. Os 9 não lidos têm o mesmo perfil. A causa é o lugar.

**Cobertura para OSC de Goiás.** Seria útil para chamamento de prefeitura goiana que não aparece em Diário. Não dá para afirmar quanto renderia: não encontrei o site nos buscadores e ninguém leu a página de Goiás ainda.

**Melhorias propostas**

1. **Pôr a página de Goiás no próximo lote do Claude e registrar o resultado, mesmo que seja «nada aberto»** Ganho: Saber se o motor tem serventia Medida: Quantos chamamentos de Goiás a página mostra e quantos o sistema já tinha Esforço pequeno. Risco: Nenhum Onde: site-licitario.toml, [claude.pagina] (já está lá); conferir por que não gerou registro na análise externa.
2. **Para cada item de Goiás, procurar o título no Diário dos Municípios, no PNCP e no site da prefeitura** Ganho: Edital oficial sem pagar o site Medida: Livros do Licitário com link oficial: hoje 3 de 18 Esforço médio. Risco: Título genérico («Chamamento 01») dá resultado errado; exigir cidade e número Onde: Interceptador, que já completa livros pelo título.
3. **Se em 60 dias a página de Goiás não trouxer nada inédito, passar a vigia** Ganho: Menos uma página para o Claude Medida: Inéditos em 60 dias Esforço pequeno. Risco: Muda a R70 Onde: site-licitario.toml: papel. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- motor_fonte: lista para ONG 77 leituras, 31 falhas, 18 achados; mapa 80/36/0; última 01/01/2027 10h00, «pendente no computador local»
- achado: último em 03/12/2026 (Carnaval de Belém); nenhum com fonte «leitura do Claude»
- veredito: 7 descartar, 1 arquivar, 1 encerrada
- site-licitario.toml: [[claude.pagina]] /fomento/uf/go e /fomento/para/ong
- WebSearch de 01/01/2027: nenhum resultado de licitario.com.br

</details>

### 47 · EditalONG

**Situação: não cumpre** (`site-editalong`)

**O que mudou desde 31/12.** Nada. A página foi lida em 01/01 e continua igual: 52 de 53 leituras sem mudança. O conserto geral que manda a página vazia ao navegador completo já está no ar e não mudou o resultado.

**Aprendizado.** Não há o que aprender: nenhum achado, nenhum livro, nenhuma lição em quase dois meses.

**Arquitetura e desenho.** É um vigia que talvez vigie uma parede. A página dizia ter zero editais em 24/12. Não se sabe se o site está abandonado ou se a lista só aparece para quem entra. Um vigia só tem valor se conseguir ver a mudança, e isso nunca foi provado aqui. O custo é quase nulo (menos de um segundo por execução), então não atrapalha.

**Ruído.** Zero.

**Cobertura para OSC de Goiás.** Não acrescenta nada hoje. Um livro encerrado e um descartado com link deste site vieram por outros motores, o que indica que ele já publicou alguma coisa.

**Melhorias propostas**

1. **Uma única leitura pelo Claude no Chrome: há editais que o robô não vê? O site ainda é atualizado?** Ganho: Decide o destino do motor com um fato Medida: Número de editais visíveis e data do mais recente Esforço pequeno. Risco: Nenhum Onde: lote da verificação externa: https://editalong.com/editais.
2. **Conforme a resposta: lido pelo Claude, se houver editais; em pausa, se estiver abandonado** Ganho: A Sala para de mostrar como saudável um motor que nunca viu nada Medida: Papel definido em até 15 dias Esforço pequeno. Risco: Muda o papel dado na R70; o motor continua na Bússola Onde: site-editalong.toml: papel. **Depende da sua decisão.**
3. **Na Sala, todo vigia que nunca achou nada em 50 leituras aparece como «nunca provou que vê»** Ganho: Honestidade do painel, no espírito da R45 Medida: Quantos vigias caem nessa marca Esforço pequeno. Risco: Nenhum Onde: luz dos motores de papel «vigia».

<details><summary>Evidências</summary>

- motor_fonte: página 53 leituras/52 sem mudança/0 achados; mapa 53/0
- achado: 0 registros do motor em toda a história
- execucao_motor desde 02/12: 62 execuções, 0 achados, 496 barrados
- 2 livros com domínio editalong.com trazidos por outros motores (1 encerrada, 1 descartar)
- WebSearch de 01/01/2027: nenhum resultado de editalong.com
- site-editalong.toml: papel_motivo

</details>

### 48 · Escola Aberta do 3º Setor

**Situação: cumpre** (`site-escola-aberta-3setor`)

**O que mudou desde 31/12.** Em 31/12 eram 3 bons em 25. Agora são 4 bons em 14 decididos pela conta do último veredito, com 28 livros e 3 no Farol. Só um dos 3 chegou primeiro por este motor, e é ruído: o Festival ABCR, que chama palestrantes.

**Aprendizado.** Três lições. A do prazo «até D de mês» sem ano já está no leitor, que usa o ano da publicação. Faltam duas: olhar a região no título («Norte e Nordeste», «Campinas») antes do corpo, e tratar os endereços .com.br e .org.br como o mesmo site.

**Arquitetura e desenho.** Boa: lê as publicações do site pelos dados, e isso basta. O mapa do site quase não soma (5 achados em 59 leituras, 8 falhas). O motor não aceita edital de fluxo contínuo, sem data final, e por isso perde esse tipo.

**Ruído.** Médio. Exemplos que passam hoje: Festival ABCR, «20 creches do Norte e Nordeste», «projetos comunitários em Campinas», «Grande São Paulo», «Rio de Janeiro». Título com lugar fechado de outro estado e sem «nacional» no texto pode ser barrado sem perda conhecida.

**Cobertura para OSC de Goiás.** Cobre bem chamadas nacionais. Perde títulos como «seleciona ONGs», «oferece recursos para organizações sociais» e «doa equipamentos», que não estão na lista de palavras, e os de fluxo contínuo.

**Melhorias propostas**

1. **Vetar chamada de palestrante, curso e imersão, inclusive «chamada para palestrantes».** Ganho: Tira do Farol um item que não dá recurso à entidade. Medida: Festival ABCR barrado e os 4 bons mantidos. Esforço pequeno. Risco: O livro que já está no Farol só sai por decisão do Claude no Chrome (regra da titular). Onde: eldorado/motores/canal/config/site-escola-aberta-3setor.toml, vetos; conferir também a porta comum em eldorado/base/missao/regras_portao.py.
2. **Ler a região do título antes do corpo e barrar quando for fechada fora de Goiás.** Ganho: Corta pelo menos 4 achados do histórico. Medida: Norte e Nordeste, Campinas, Grande São Paulo e Rio de Janeiro barrados. Esforço pequeno. Risco: Capital de outro estado permanece pela regra R52. Separar capital de «região fechada» exige cuidado, e mudar isso exigiria decisão da titular. Onde: eldorado/motores/canal/motor.py, _lugar_de_fora. **Depende da sua decisão.**
3. **Aceitar fluxo contínuo quando a página disser isso com clareza, como o motor Conjunta já faz.** Ganho: Editais permanentes de fundações deixam de ser perdidos. Medida: Número de contínuos aceitos e acerto deles em 60 dias. Esforço pequeno. Risco: Notícia sem data entrar como contínua. Exigir a expressão «fluxo contínuo». Onde: mesmo toml, aceita_continuo. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- biblioteca.db: 28 livros; 6 descartar, 4 valido, 2 arquivar, 1 encerrada, 1 verificado_prata; 3 no Farol, 1 como primeiro
- Livro L-da33de2be920259b (Festival ABCR): fase farol, sem veredito do Chrome
- Simulação: 31 achados do histórico, 28 passam
- Teste com títulos simulados: «Instituto X seleciona ONGs…», «Programa oferece recursos…» e «Fundação doa equipamentos…» barrados por léxico
- exige_prazo do toml: a data obrigatória segue decisão da titular de 10/11/2026, por isso a mudança do contínuo precisa dela

</details>

### 49 · Vagas Terceiro Setor

**Situação: cumpre** (`site-vagas-terceiro-setor`)

**O que mudou desde 31/12.** Nada mudou na configuração. 10 livros, 9 decididos, 7 bons, 5 no Farol. Em 2 deles este motor foi o primeiro: Prêmio Isabel Salgado e o edital alemão de clima. É o melhor acerto do grupo.

**Aprendizado.** Quatro lições, nenhuma aplicada: barrar «Amazônia» quando Goiás ou o país todo não são citados, barrar edital da Justiça Federal do Ceará, e seguir o link até a página oficial ou o Prosas.

**Arquitetura e desenho.** Simples e eficiente: uma lista curta, bem escrita por gente. O ponto fraco é o link oficial. Quando a ficha escreve «Edital completo:» antes do link, e o link mostra só o endereço, o leitor não o reconhece. Testei com um exemplo montado. O formato da página real não foi conferido.

**Ruído.** Baixo. Dos editais, só 3 eram de outra região (Xingu, Fortaleza, Amazônia). Houve também 10 notícias antigas do site cqcs.com.br sobre o prêmio Mapfre, trazidas pela procura do link oficial. Todas usam o título do edital, e por isso passam.

**Cobertura para OSC de Goiás.** Boa para prêmios e chamadas nacionais. Perde fluxo contínuo e títulos com «doa» ou «seleciona ONGs». Não traz edital municipal goiano.

**Melhorias propostas**

1. **Reconhecer o link quando o rótulo vem antes dele («Edital completo: endereço»).** Ganho: Mais livros com endereço oficial, aqui e em todos os sites com ficha parecida. Medida: Livros do motor com link oficial. O exemplo de teste passa de 0 para 1 candidato. Esforço pequeno. Risco: Pegar um link vizinho errado. Limitar ao mesmo parágrafo. Onde: eldorado/motores/descoberta/fonte_oficial.py, candidatos e _rotulado.
2. **Não aceitar notícia de outro site como «página oficial» só por ter as mesmas palavras.** Ganho: Evita repetir os 10 achados do cqcs.com.br. Medida: Achados únicos por edital: hoje o Mapfre tem 12 ou mais. Esforço médio. Risco: Financiador que só divulga por notícia. Manter quando o domínio for do próprio financiador. Onde: fonte_oficial.py e a descoberta de subpáginas.
3. **Veto de região fechada quando nem Goiás nem «todo o Brasil» aparecem.** Ganho: Corta os 3 regionais do histórico. Medida: Xingu, Fortaleza e Amazônia barrados. Os 5 do Farol mantidos. Esforço pequeno. Risco: Um dos regionais (Xingu) foi julgado válido pelo Claude, e Fortaleza é capital (R52). Por isso precisa de decisão. Onde: eldorado/motores/canal/config/site-vagas-terceiro-setor.toml. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- biblioteca.db: 10 livros; 7 valido, 2 arquivar; 5 no Farol, 2 como primeiro (L-156d269d243e0a12 e L-3f08477185493fa8)
- Eventos motor.achado de 14/11 e 09/12: 10 links de cqcs.com.br com o mesmo título Mapfre
- L-e48606ac444e4e72 (Norte Energia, Xingu): último veredito valido
- Teste de fonte_oficial.candidatos com HTML de exemplo: rótulo antes do link devolve lista vazia; rótulo dentro do link devolve 6,0 pontos

</details>

### 50 · Instituto Terceiro Setor (i3s)

**Situação: não cumpre** (`site-i3s`)

**O que mudou desde 31/12.** Sem mudança prática. A página inicial voltou a abrir em 01/01, mas nada foi achado. 1 livro em toda a vida do motor, já no arquivo.

**Aprendizado.** Nenhuma lição. O único achado foi uma página de categoria chamada «Edital», que as palavras atuais já barram.

**Arquitetura e desenho.** O site divulga conteúdo do próprio instituto, e a área de editais depende de cadastro. Ler a página inicial com a escada inteira de tentativas não resolve. Sem o cadastro, o certo é uma visita leve.

**Ruído.** Zero achados desde 01/12. O custo é de tentativas: 87 falhas em 121 leituras.

**Cobertura para OSC de Goiás.** Não conferido o que existe atrás do cadastro. Não dá para dizer que perde edital.

**Melhorias propostas**

1. **Decidir se vale fazer o cadastro. Enquanto isso, mostrar na Sala a situação «espera a titular», e não verde.** Ganho: A Sala deixa de dar por bom um motor que não pode trabalhar. Medida: Motores com dependência pendente em cor própria: 50, 53, 54 e 55. Esforço pequeno. Risco: Nenhum. Onde: eldorado/base/cerebro/sinais_motores.py:150. **Depende da sua decisão.**
2. **Trocar a leitura da página inicial pelas publicações do site, se ele as oferecer em dados, com uma tentativa por dia.** Ganho: Menos falhas e uma chance real de ver edital novo. Medida: Falhas por leitura, hoje 72%. Esforço pequeno. Risco: Não conferido se o site oferece esses dados. Onde: eldorado/motores/canal/config/site-i3s.toml.

<details><summary>Evidências</summary>

- biblioteca.db: 1 livro, no arquivo, sem veredito
- Eventos motor.fonte: 121 leituras, 87 falhas, 0 achados
- cerebro.db, execucao_motor desde 01/12: 121 execuções, 13 fontes lidas, 9 bloqueios
- sinais_motores.py:150: só o papel pausa vira cinza

</details>

### 51 · Plataforma Conjunta

**Situação: cumpre** (`site-conjunta`)

**O que mudou desde 31/12.** Foi o motor que mais melhorou. Em 31/12 o Claude leu a lista no Chrome e trouxe 10 oportunidades. Hoje são 22 livros, 18 decididos, 11 bons, 9 no Farol, e em 4 este motor foi o primeiro. Em 01/01 o Claude abriu as 24 da lista uma a uma, sem novidade.

**Aprendizado.** Quatro lições. A principal: edital de eficiência energética só serve quando é da distribuidora que atende Goiás (Equatorial Goiás ou Chesp). Falta virar filtro: o da Neoenergia ainda passa. O comentário rico que o Claude escreve ao ler a lista se perde, porque o sistema guarda só a frase «página lida, N editais».

**Arquitetura e desenho.** O robô depende de um site que costuma só abrir no navegador (72 falhas em 107 leituras). O que funciona é a leitura pelo Claude, prevista na regra R76. O desenho certo é esse: o Claude lê a lista, e o mapa do site serve só para avisar que há endereço novo. O mapa usa o endereço como título, e as palavras atuais barram 4 dos 10 que testei, entre eles BNDES+ Diversidade Cultural, IKI Small Grants e FID, todos bons ou reais.

**Ruído.** Baixo. Sobram regionais (Xingu, Nordeste, Campinas, Braço do Norte, São Francisco) e a Neoenergia, trazidos pelo mapa do site: cerca de 8 em 2 meses.

**Cobertura para OSC de Goiás.** Ótima para fundações e fundos internacionais. O risco é nos dias sem leitura do Claude: o mapa do site perderia os de título sem a palavra «edital» ou «prêmio».

**Melhorias propostas**

1. **No mapa do site, aceitar todo endereço novo em /recurso-financeiro/ como aviso para o Claude ler, sem exigir a palavra «edital».** Ganho: Não perde BNDES+, IKI, FID e semelhantes quando a leitura da lista atrasar. Medida: 10 de 10 endereços do teste passam, contra 6 hoje. Esforço pequeno. Risco: Entram alguns encerrados. A leitura da página os barra. Onde: eldorado/motores/canal/config/site-conjunta.toml, fonte do mapa.
2. **Guardar o texto completo da leitura de lista feita pelo Claude e ligá-lo à lista de trabalho do motor.** Ganho: O que o Claude aprende lendo a lista passa a servir. Medida: Lições por leitura de lista: hoje zero. Esforço pequeno. Risco: Nenhum. Regra R134: lição não barra sozinha. Onde: eldorado/base/cartorio/analise_externa.py:736 (receber_paginas) e eldorado/base/aprendizado/licoes_motor.py.
3. **Filtro de eficiência energética: só Equatorial Goiás e Chesp.** Ganho: Corta Neoenergia, CPFL, Cemig e outras. Medida: Neoenergia barrada. Equatorial Goiás passa. Esforço pequeno. Risco: Chamada nacional de distribuidora. Checar a palavra «nacional». Onde: mesmo toml, vetos.

<details><summary>Evidências</summary>

- biblioteca.db: 22 livros; 11 valido, 4 descartar, 2 arquivar, 1 itens_do_edital; 9 no Farol, 4 como primeiro
- verificacao/vereditos/importados/veredito-lote-2026-12-31-externa-lido-01.json e veredito-lote-2027-01-01-externa-lido-15.json, campo paginas
- Eventos motor.fonte: 3 fontes com 107 leituras e 72 falhas cada; mapa 13 achados
- Teste com _motivo_entrada sobre 10 endereços: 4 barrados por léxico (BNDES+, IKI, FID e Apoios de Resposta Rápida)

</details>

### 52 · RIT

**Situação: cumpre em parte** (`site-rit`)

**O que mudou desde 31/12.** Nada de novo. Vigia, com leitura diária sem achado desde novembro. 9 livros, 1 decidido (descartado), 8 parados na análise externa.

**Aprendizado.** Nenhuma lição registrada. O motor mostrou que o site republica títulos de páginas de outras instituições («Chamadas de Propostas – FAPESP»), sem ser a fonte do edital.

**Arquitetura e desenho.** É um repetidor automático. Os títulos são de páginas de listagem, não de editais. Como vigia, serve. Como busca, não.

**Ruído.** Dos 17 achados únicos, 11 são barrados pelas palavras de hoje e 6 passam, todos listas: «Editais de fomento abertos em todo o Brasil», «Chamadas e Editais – FAPEMIG» e a página geral da PNAB.

**Cobertura para OSC de Goiás.** Nenhum edital aproveitável por OSC de Goiás encontrado. Não há sinal de perda.

**Melhorias propostas**

1. **Vetar título que é nome de lista: «Chamadas e Editais», «Editais de fomento abertos», «Busca de Chamadas».** Ganho: Zera o ruído do histórico. Medida: 17 de 17 barrados, contra 11 hoje. Nenhum bom existe para perder. Esforço pequeno. Risco: Nenhum conhecido. Onde: eldorado/motores/canal/config/site-rit.toml, vetos.
2. **Manter só a fonte de publicações e tirar as que nunca trouxeram nada.** Ganho: Menos leitura: 1.179 s e 96 fontes lidas desde 01/12 para zero achado. Medida: Tempo por mês. Esforço pequeno. Risco: Baixo. Onde: mesmo arquivo.

<details><summary>Evidências</summary>

- biblioteca.db: 9 livros; 1 descartar; 8 em análise externa, 1 em preparação
- cerebro.db, execucao_motor desde 01/12: 73 execuções, 23.680 itens barrados (repetidos a cada leitura), 0 achados
- Eventos motor.retorno: 8 barrados como «página de listagem»
- Simulação: 17 achados, 6 passam

</details>

### 53 · Radar de Editais

**Situação: não cumpre** (`site-radar-editais`)

**O que mudou desde 31/12.** Nada mudou. Nunca trouxe um livro. Continua à espera do cadastro gratuito, que só a titular pode fazer.

**Aprendizado.** Nada aprendido, porque nunca leu a lista de editais, só a apresentação do site.

**Arquitetura e desenho.** O desenho de robô não serve para site com login. O caminho é a leitura pelo Claude no Chrome, com a conta da titular, como na Conjunta. Até lá, a visita diária só confirma que a página pública não mudou.

**Ruído.** Nenhum: 53 leituras, 50 sem mudança, zero achados.

**Cobertura para OSC de Goiás.** Não conferido o que há na área fechada. É a única forma de saber se o motor vale a pena.

**Melhorias propostas**

1. **A titular fazer o cadastro gratuito. Depois, uma leitura de teste pelo Claude, comparando com o que o Farol já tem.** Ganho: Resposta em um dia: ou vira motor útil, ou passa a vigia. Medida: Número de editais abertos na lista que o Farol não tem. Esforço pequeno. Risco: Depende da conta pessoal. Não pode virar a única via (regra: nada depende do computador da titular). Onde: cadastro no site; depois o papel claude em eldorado/motores/canal/config/site-radar-editais.toml. **Depende da sua decisão.**
2. **Mostrar cor própria na Sala enquanto espera o cadastro.** Ganho: Fim do verde enganoso. Medida: Motor 53 deixa de aparecer verde. Esforço pequeno. Risco: Nenhum. Onde: eldorado/base/cerebro/sinais_motores.py:150.

<details><summary>Evidências</summary>

- biblioteca.db: 0 livros
- cerebro.db, execucao_motor desde 01/12: 64 execuções, 0 achados, 538 s
- Eventos motor.fonte: 53 leituras, 50 sem mudança; 48 leituras, 47 sem mudança

</details>

### 54 · Utarget

**Situação: não cumpre** (`site-utarget`)

**O que mudou desde 31/12.** Nada mudou. Zero livros. Espera o cadastro, cuja liberação pode levar um dia útil segundo o parecer de 31/12.

**Aprendizado.** Nenhuma lição. Os 842 itens barrados desde 01/12 são textos de propaganda da empresa, repetidos a cada dia.

**Arquitetura e desenho.** A lista de oportunidades está atrás de login. As duas páginas públicas não trazem edital. Como no motor 53, só a leitura assistida pelo Claude faz sentido.

**Ruído.** Nenhum livro de ruído. Há só leitura diária sem proveito, de baixo custo (164 s desde 01/12).

**Cobertura para OSC de Goiás.** Não conferido. Sem acesso, não se sabe se tem editais que os outros motores não têm.

**Melhorias propostas**

1. **Pedir o cadastro e fazer um único teste de leitura comparado com o Farol, antes de investir em filtro.** Ganho: Decide o futuro do motor com fato. Medida: Editais novos para o Farol em uma leitura. Esforço pequeno. Risco: Serviço comercial: conferir se o cadastro é mesmo sem custo. Onde: cadastro no site; depois eldorado/motores/canal/config/site-utarget.toml. **Depende da sua decisão.**
2. **Espaçar as visitas das páginas públicas enquanto espera.** Ganho: Economia pequena. Medida: Leituras por mês, de cerca de 60 para 4. Esforço pequeno. Risco: Toca a regra R49 (leitura diária). Onde: mesmo arquivo, cadência. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- biblioteca.db: 0 livros
- cerebro.db, execucao_motor desde 01/12: 63 execuções, 842 barrados, 0 achados, 164 s
- Eventos motor.fonte: 53 leituras, 47 sem mudança; 53 leituras, 24 sem mudança

</details>

### 55 · Êxitos

**Situação: não cumpre** (`site-exitos`)

**O que mudou desde 31/12.** Nada mudou. Zero livros. O site é por assinatura, com período de teste grátis.

**Aprendizado.** Nenhuma lição. As três páginas públicas lidas não têm edital.

**Arquitetura e desenho.** Três fontes públicas lidas por dia para um conteúdo que está na área paga. O desenho atual não pode cumprir a finalidade. É caso de decisão de compra, não de programação.

**Ruído.** Nenhum livro. 6.392 itens de navegação barrados desde 01/12, sempre os mesmos.

**Cobertura para OSC de Goiás.** Não conferido. Um agregador pago só compensa se trouxer edital que os gratuitos não trazem.

**Melhorias propostas**

1. **Usar o teste grátis uma vez: o Claude lê a lista inteira e compara com a Biblioteca.** Ganho: Resposta clara sobre assinar ou não. Medida: Editais abertos para Goiás ou nacionais que o Eldorado não tinha. Esforço pequeno. Risco: Cobrança automática ao fim do teste: cancelar antes. Regra R35: não copiar o site, só anotar os editais e seus links oficiais. Onde: cadastro no site; leitura no Chrome. **Depende da sua decisão.**
2. **Se não assinar, passar a vigia com uma só fonte.** Ganho: Menos leitura inútil e situação honesta na Sala. Medida: Fontes lidas, de 3 para 1. Esforço pequeno. Risco: Nenhum. O motor continua na Bússola. Onde: eldorado/motores/canal/config/site-exitos.toml. **Depende da sua decisão.**

<details><summary>Evidências</summary>

- biblioteca.db: 0 livros
- cerebro.db, execucao_motor desde 01/12: 63 execuções, 96 fontes lidas, 6.392 barrados, 0 achados
- Eventos motor.fonte: 3 fontes com 53 leituras, 0 achados, 0 falhas

</details>

### 56 · Mapa das OSC

**Situação: não cumpre** (`site-mapa-osc`)

**O que mudou desde 31/12.** Nada mudou. 31 livros, 25 decididos, 1 bom, nenhum no Farol. Sem achado novo desde 05/11.

**Aprendizado.** Uma lição. O fato principal já é conhecido: os editais mostrados no site vêm do Prosas, que tem motor próprio. Todo o resultado deste motor veio dessa janela do Prosas.

**Arquitetura e desenho.** Como motor de busca, é repetido. O valor real do site é outro: é a base oficial de organizações do Brasil, não um divulgador de editais. O papel certo é vigia, proposta que já espera a titular desde 31/12.

**Ruído.** Dos 42 achados únicos dos eventos, a maioria era de outros estados ou de universidade (11 só da estadual de Mato Grosso do Sul). Desde que a janela passou ao motor Prosas, o ruído é zero.

**Cobertura para OSC de Goiás.** Não perde edital que o motor Prosas leia. Se algum edital da janela do Ipea não sai no Prosas, não foi conferido.

**Melhorias propostas**

1. **Passar a vigia: avisar só se a página de editais do Ipea mudar.** Ganho: Papel igual ao que ele faz de verdade. Medida: Alertas úteis por trimestre. Esforço pequeno. Risco: Nenhum edital depende dele hoje. Onde: eldorado/motores/canal/config/site-mapa-osc.toml, papel. **Depende da sua decisão.**
2. **Conferir uma vez, no motor Prosas, se a janela do Ipea mostra algum edital que a lista do Prosas não mostra.** Ganho: Fecha a dúvida de cobertura. Medida: Diferença entre as duas listas no mesmo dia. Esforço pequeno. Risco: Nenhum. Onde: motor Prosas.

<details><summary>Evidências</summary>

- biblioteca.db: 31 livros; 19 descartar, 3 encerrada, 1 aberta, 1 arquivar, 1 valido (L-c5240359ed3a9737); 0 no Farol
- Eventos motor.fonte: editais 53 leituras, 50 sem mudança, 0 achados
- WebSearch: a página mapaosc.ipea.gov.br/editais informa parceria com o Prosas

</details>

### 57 · Agente Cultural

**Situação: cumpre em parte** (`site-agente-cultural`)

**O que mudou desde 31/12.** O site voltou a abrir em 01/01, depois de 59 falhas em 93 leituras. Nesse dia o Claude conferiu as 81 oportunidades e nenhuma estava com inscrição aberta. 3 livros, 2 decididos, ambos encerrados.

**Aprendizado.** Duas lições: ler as datas da «Fase de inscrições» e a frase «As inscrições estão encerradas». A segunda já virou veto. A primeira entrou só em parte, e falta tirar o órgão do nome «PNAB – Município».

**Arquitetura e desenho.** É uma das poucas plataformas usadas por municípios goianos pequenos (Senador Canedo, Padre Bernardo, São João d'Aliança, Piracanjuba). Isso lhe dá valor maior do que o número de livros mostra. O defeito é a lista de palavras estreita, sem PNAB, pontos de cultura, Cultura Viva, subsídio ou termo de execução cultural.

**Ruído.** Quase nenhum: 3 achados, todos de Goiás e reais, mas descobertos já encerrados ou perto disso.

**Cobertura para OSC de Goiás.** Perda provável e evitável. No teste, títulos como «PNAB Ciclo 2 – Rede de Pontos de Cultura de Padre Bernardo» e «Credenciamento de entidades culturais sem fins lucrativos» são barrados antes de abrir. São títulos simulados no padrão do site, não perdas provadas.

**Melhorias propostas**

1. **Tirar o filtro de palavras desta fonte, ou usar a lista do motor 39. Num site que só publica oportunidade de cultura, o filtro deve ser prazo e lugar.** Ganho: Nenhum edital municipal goiano perdido pelo nome. Medida: 7 títulos de teste passam, contra 0 hoje. Esforço pequeno. Risco: Mais chamada só para pessoa física. O volume é pequeno: 81 itens em toda a plataforma. Onde: eldorado/motores/canal/config/site-agente-cultural.toml, termos.
2. **Usar só a data da «Fase de inscrições» para dizer se está aberto, e ligar a barreira de encerrado.** Ganho: Não cria livro de edital já fechado e não perde o aberto por outra data. Medida: Os 2 encerrados do histórico não virariam livro. Esforço pequeno. Risco: Oportunidade sem essa fase: manter a data geral como reserva. Onde: mesmo toml (barra_encerrada) e motor.py, _prazo_estruturado_vigente.
3. **Alerta quando o site ficar mais de 3 dias sem abrir.** Ganho: Edital municipal fica poucos dias aberto. Falha longa é perda certa. Medida: Dias seguidos sem leitura boa. Esforço pequeno. Risco: Nenhum. Onde: eldorado/base/cerebro/sinais_motores.py.

<details><summary>Evidências</summary>

- biblioteca.db: 3 livros; 2 encerrada, 1 em análise externa; 0 no Farol
- Eventos motor.fonte: API 93 leituras, 59 falhas; páginas 94 leituras, 54 falhas
- veredito-lote-2027-01-01-externa-lido-15.json, campo paginas: 81 oportunidades, filtro «Inscrições abertas» vazio
- Teste com _motivo_entrada: 7 títulos simulados barrados por «léxico»

</details>

### 58 · Radar de Editais Culturais

**Situação: cumpre em parte** (`site-radar-editais-culturais`)

> **Nota da revisão:** A união de livros de cidades diferentes foi corrigida em 24/12 e 31/12. Falta provar com editais novos.

**O que mudou desde 31/12.** Entraram alguns vetos (prêmio de autor inédito, mostra, escalação). Em 01/01 ainda chegaram 3 de outros estados (Piauí, Mato Grosso e Distrito Federal). 82 livros, 46 decididos, 5 bons, 2 no Farol.

**Aprendizado.** 21 lições, 9 delas de território. Aprendeu a tirar município do interior de fora, mas não governo estadual. Falta aplicar: ler o órgão e o estado do item, ligar o diário oficial à matéria certa, e juntar repetidos por órgão, número e ano.

**Arquitetura e desenho.** A fonte é excelente: uma lista feita por gente, com estado, cidade, prazo e órgão. O motor aproveita prazo e órgão, mas não leva o estado: todo item sai marcado «BR», até os de Aparecida e Itajá. Por isso o filtro de território, que já está ligado, não age sobre governo de outro estado, e o livro goiano perde a força de prova do lugar.

**Ruído.** Dos 87 achados da lista, 84 passam hoje. Informando o estado ao filtro, 23 a mais são barrados, todos de governos de outros estados (11 de Mato Grosso). No histórico, nenhum bom está entre os itens de Mato Grosso ou de outros estados: os 5 bons são nacionais ou de Goiás.

**Cobertura para OSC de Goiás.** É o melhor achador de edital municipal goiano do grupo: 33 chamadas de Goiás em dois meses, e em 27 foi o primeiro motor. Mas quase nada disso chegou à associação. Dos 33, 10 foram excluídos por «sem prazo aberto», embora o motor tivesse trazido a data (por exemplo 10/12 em cinco de Aparecida). Outros 4 foram arquivados com data errada, de outro edital. E o de Itajá foi colado num edital de penas pecuniárias de Caldas Novas. Em 25/12 o sistema passou a respeitar a data da fonte, o que deve evitar isso. Nenhum goiano novo chegou desde então para provar.

**Melhorias propostas**

1. **Levar o estado e a cidade do campo «local» para o livro, no lugar de «BR».** Ganho: O livro goiano nasce como goiano e com a cidade certa. Medida: 33 de 33 itens goianos com estado GO. Hoje saem como BR. Esforço pequeno. Risco: Com o estado informado, o filtro já ligado passa a barrar governo de outro estado (ver a próxima linha). Onde: eldorado/motores/canal/config/site-radar-editais-culturais.toml, caminhos.
2. **Confirmar que, neste motor, governo de outro estado não interessa, e então deixar o filtro barrar.** Ganho: Menos 23 livros de ruído em 87 achados, cerca de 26%. Medida: 84 para 61 passando, com os 5 bons mantidos. Esforço pequeno. Risco: A regra geral mantém os estaduais de fora. Por isso a decisão é da titular. Onde: mesmo toml, territorio (regras R27, R52 e R70). **Depende da sua decisão.**
3. **Mandar na frente ao Claude todo edital municipal goiano com prazo curto trazido por este motor.** Ganho: Esses editais ficam de 2 a 20 dias abertos. Dos 33 achados, 23 nunca tiveram leitura decisiva do Claude. Medida: Edital goiano aberto lido em até 48 horas. Esforço médio. Risco: Atrasa um pouco a fila nacional. Onde: eldorado/base/cartorio/analise_externa.py, ordem da fila (R38, Goiás primeiro).
4. **Proibir união de livros quando as cidades são diferentes, mesmo com o mesmo número de edital.** Ganho: Evita repetir o caso Itajá e Caldas Novas. Medida: PNAB Itajá 001/2026 fica em livro próprio. Esforço médio. Risco: Separar o mesmo edital descrito de dois jeitos. Exigir cidade provada nos dois lados. Onde: eldorado/base/cartorio/identidade.py.

<details><summary>Evidências</summary>

- biblioteca.db: 82 livros; 30 arquivar, 6 descartar, 5 encerrada, 5 valido; 2 no Farol (L-e037786a7a46ec2c, primeiro; L-bddec0922e2efd7d)
- Consulta dos achados com resumo iniciado por GO: 33 itens; 10 livros com justificativa «sem dados para o selo… sem prazo aberto»: Professor Jamil, Alto Paraíso, Cristalina, Santa Rita do Araguaia 24/11, Mairipotaba e Aparecida 02, 03, 04, 06 e 08
- Data errada: Aparecida 01 e 07 (livro com 15/07/2026, fonte com 10/12/2026), L-9ed9488759c5232d (16/07 contra 23/11) e Brazabrantes (18/11 contra 16/12)
- L-9158fe2be9ae41ae (Aparecida 07, Pontos de Cultura): link oficial apontando para goiania.go.gov.br
- L-d0db9024a60f8b46: achados de Itajá e da comarca de Caldas Novas no mesmo livro
- eldorado/base/cartorio/prazo_da_fonte.py (commit c5e6017eb3, 25/12) cita Aparecida 01 e 07 e Brazabrantes
- Simulação: 84 passam; com o estado/órgão informado, 61 passam e 23 são barrados
- Quais desses editais aceitavam associação: não conferido um a um. Parte era só para pessoa física

</details>

### 59 · Editais de Cultura

**Situação: não cumpre** (`site-editais-de-cultura`)

**O que mudou desde 31/12.** Está em pausa desde 24/12, porque o site responde «página não encontrada». Nada mudou. 3 livros, 1 decidido (descartado).

**Aprendizado.** Nenhuma lição de conteúdo. A lição é de saúde: foram 104 falhas em 125 leituras antes da pausa. Um site morto precisa ser reconhecido mais cedo.

**Arquitetura e desenho.** A pausa é correta, mas é cega: o motor para de vez e ninguém confere se o site voltou. A visita semanal proposta em 31/12 não foi feita.

**Ruído.** Nenhum hoje.

**Cobertura para OSC de Goiás.** A busca na internet não mostrou o site no ar. Nenhuma perda conhecida.

**Melhorias propostas**

1. **Uma visita leve por semana enquanto em pausa, avisando se o site voltar.** Ganho: O motor volta sozinho quando o site voltar. Serve a todo motor em pausa. Medida: 1 visita por semana registrada. Aviso em até 7 dias da volta. Esforço pequeno. Risco: Domínio comprado por outro dono: avisar, não religar sozinho. Onde: eldorado/motores/canal/motor.py, buscar(), caso papel pausa.
2. **Procurar o novo endereço ou os perfis dos organizadores uma vez.** Ganho: Decide se o motor tem futuro. Ele continua na Bússola. Medida: Endereço achado ou não. Esforço pequeno. Risco: Nenhum. Onde: pesquisa única pelo Claude.

<details><summary>Evidências</summary>

- biblioteca.db: 3 livros; 1 descartar; 3 em análise externa
- Eventos motor.fonte: 125 leituras, 104 falhas, última em 24/12/2026, erro 404
- cerebro.db, execucao_motor desde 01/12: 120 execuções, 0 fontes lidas, 138 bloqueios
- WebSearch: nenhum resultado do site

</details>

### 60 · Editais Culturais (.com)

**Situação: não cumpre** (`site-editaisculturais-com`)

**O que mudou desde 31/12.** O Claude leu o site em 31/12 e 01/01: três páginas, só duas chamadas abertas, ambas de cinema do Banco do Nordeste, fora de Goiás. Continua sem nenhum livro desde que nasceu.

**Aprendizado.** Nenhuma lição guardada. O que o Claude viu nas duas leituras (site pequeno, sem Goiás) ficou só no arquivo do veredito, porque o sistema não grava esse texto.

**Arquitetura e desenho.** O robô falha em cerca de 7 de cada 10 tentativas. A leitura pelo Claude funciona, mas o conteúdo não justifica leitura diária. Por ora, é caso de vigia.

**Ruído.** Nenhum livro. O custo é de tempo: 1.478 s desde 01/12 para 29 leituras boas em 100 execuções.

**Cobertura para OSC de Goiás.** Nada perdido para Goiás nas duas leituras completas. A lista de palavras é a mesma lista estreita dos sites de cultura, sem PNAB nem pontos de cultura. Se um dia publicar um edital desses, o motor o barraria.

**Melhorias propostas**

1. **Passar a vigia, com leitura pelo Claude de tempos em tempos.** Ganho: Menos tentativa inútil e menos tempo do Claude. Medida: Editais novos por leitura, hoje 0 em 2. Esforço pequeno. Risco: Toca as regras R49 (leitura diária) e R70 (papéis). Onde: eldorado/motores/canal/config/site-editaisculturais-com.toml. **Depende da sua decisão.**
2. **Usar a lista de palavras ampliada de cultura.** Ganho: Não perde PNAB ou Cultura Viva quando aparecer. Medida: Os títulos de teste do motor 57 passam. Esforço pequeno. Risco: Nenhum: volume quase zero. Onde: mesmo arquivo, termos.

<details><summary>Evidências</summary>

- biblioteca.db: 0 livros
- Eventos motor.fonte: API 103 leituras, 73 falhas; página 105 leituras, 69 falhas
- Vereditos de lista de 31/12 e 01/01, campo paginas: 0 novas nos dois dias
- cerebro.db, execucao_motor desde 01/12: 100 execuções, 29 fontes lidas, 0 achados

</details>

### 61 · FundingCalls

**Situação: cumpre em parte** (`site-fundingcalls`)

**O que mudou desde 31/12.** Mudou o julgamento. O relatório de 31/12 dizia que ele só tinha dado livro descartado. O banco de hoje mostra dois livros válidos no Farol, confirmados pelo Claude em 31/12 e em 01/01: «Conexões Culturais 2027», da Embaixada dos Países Baixos, e «Human Rights Fund 2027 (MRF)», os dois com prazo 19/02/2027. No primeiro ou no segundo (só em um deles) ele foi o primeiro a achar. Os filtros novos barram 7 ruins a mais: «funding page changed», o índice de embaixadas e a página inicial. Testei e estão funcionando.

**Aprendizado.** Uma lição no arquivo diário (três na lista mais completa). A principal já virou filtro: o aviso «a página do doador mudou» não é edital, e hoje é barrado pelo título.

FALTA: (1) barrar pelo texto «We do not have any open funding opportunities»; (2) barrar o que vale só para a Ásia; (3) a vírgula inglesa no valor: «R$ 90,000» foi lido como noventa reais; (4) o principal ensinamento: quando ele achar um doador que serve, ler direto o site do doador. A Embaixada dos Países Baixos publica chamadas para o Brasil todo ano em dezembro; a página oficial dela deve ser vigiada sem depender deste divulgador.

**Arquitetura e desenho.** O site é um índice mundial feito por terceiros. O papel certo dele é o que já tem: o Claude lê a página e traz só o que serve ao Brasil (R70). O robô, por sua vez, abre todo dia, olha cerca de 1.270 links e não aceita nada: em dezembro foram 63 passagens, 39.868 itens barrados e zero aceitos.

Dois defeitos pequenos: as duas fontes configuradas apontam para o MESMO endereço, então a leitura é repetida; e o link gravado é o do divulgador, com 5 dos 7 livros sem link oficial. O motor também exige prazo e não aceita contínuo.

Não vale investir muito em robô aqui. Vale garantir que a leitura do Claude aconteça e que cada achado ensine o endereço oficial aos motores 29 e 60 em diante.

**Ruído.** Como livro, quase nenhum: 7 livros em toda a vida, 5 descartados e 2 válidos. Como trabalho inútil, sim: 39.868 itens barrados em dezembro para zero aceito. Custa pouco (64 leituras no mês), mas suja a estatística.

O corte sem perda: ler uma vez o endereço (e não duas), comparar só os números de chamada novos (os endereços são /calls/2945, /calls/3047, em ordem) e abrir apenas as novas que citem Brasil, América Latina ou o mundo.

**Cobertura para OSC de Goiás.** Ele ajuda com chamadas de embaixadas e fundos internacionais que publicam em inglês. Perde: o que o índice não traz; o que o título não deixa claro que vale para o Brasil; e o fluxo contínuo. Não medi quantas chamadas abertas do índice valem para o Brasil hoje (não conferido; exigiria abrir o site).

Fonte que falta por causa dele: a página do Brasil no site dos Países Baixos (netherlandsandyou.nl), que já teve chamadas para 2025, 2026 e 2027. Outra candidata a pista do mesmo tipo é o fundsforNGOs, que não está em nenhum motor; precisa de avaliação, porque boa parte é paga e repetida.

**Melhorias propostas**

1. **Ler só as chamadas novas, pelo número do endereço, e mandar ao Claude apenas as que citem Brasil, América Latina ou «worldwide». Apagar a fonte repetida.** Ganho: De cerca de 1.270 links por dia para as poucas chamadas novas, sem perder nenhuma. Medida: Dezembro: 39.868 barrados e 0 aceitos. Meta: menos de 50 itens por dia, todos novos. Esforço pequeno. Risco: Chamada antiga que reabre com o mesmo número; guardar também a data de prazo e reler quando mudar. Onde: eldorado/motores/canal/config/site-fundingcalls.toml (duas fontes com a mesma URL) e seção [claude.pagina].
2. **Cada achado bom ensina o endereço oficial: trocar o link do divulgador pelo do doador e propor o doador como fonte do motor 29. Começar pelos Países Baixos.** Ganho: No ano que vem o edital é achado na fonte, sem intermediário. Medida: Livros sem link oficial: hoje 5 de 7. Doadores que passaram a fonte própria: hoje 0. Esforço pequeno. Risco: Conferir se a página dos Países Baixos abre pela nuvem. Onde: seguir_oficial do .toml; novo-internacional.toml.
3. **Terminar as três lições: veto do texto «não temos chamadas abertas», veto de «só Ásia» e leitura do valor com vírgula inglesa.** Ganho: Evita repetir descarte e valor errado. Medida: Lições aplicadas: hoje 1 de 3. Esforço pequeno. Risco: «R$ 90,000» e «R$ 90,00» são ambíguos: três algarismos depois da vírgula é milhar. Onde: site-fundingcalls.toml (vetos_texto) e o leitor de valores comum.
4. **Manter o motor na Bússola com papel «Claude», mas medi-lo pelo número de chamadas que o Claude leu e aproveitou, e não pelos links barrados.** Ganho: O painel deixa de mostrar como parado um motor que acabou de dar dois editais ao Farol. Medida: Aproveitados 2 de 7 livros decididos. Esforço pequeno. Risco: Nenhum; respeita a R51 e a R70. Onde: painel de saúde dos motores.

<details><summary>Evidências</summary>

- q.py: 7 livros, 6 primeiro; 5 descartar, 2 válido (31/12/2026 e 01/01/2027); 2 no Farol, 1 primeiro; 5 sem link oficial
- q.py: desde 01/12, 63 execuções, 64 leituras, 0 aceitos, 39.868 barrados, 0 bloqueios
- site-fundingcalls.toml: duas fontes com a URL https://fundingcalls.org/
- g27/t4.py: «Funding page changed» e o índice de embaixadas barrados; «Small Grants for NGOs» passa
- relatorios/aprendizado/licoes_por_motor.json e LICOES-POR-MOTOR.md
- Relatório de 31/12, ficha do motor 61: 5 livros, 5 descartes (situação anterior)

</details>

### Piloto Espião

**Situação: cumpre em parte** (`espiao`)

> **Nota da revisão:** Duas correções. A porta com prova de inscrição só pode entrar se aceitar o edital contínuo: 27 dos 70 livros bons que ele trouxe não têm data de fim, e 24 estão no Farol. E os sites bloqueados não estão totalmente sem cobertura: ele já trouxe 4 achados do Max Fabiani e 21 da Equatorial.

**O que mudou desde 31/12.** Passou a lembrar por 30 dias as páginas que já abriu e recusou (7 dias para página permanente ou de edital). Desde 31/12 isso evitou 417 aberturas repetidas. Parou de tratar jornal como fonte oficial, deixa 22 sites frios para o fim, só aceita página de Portugal que fale do Brasil e ganhou temas novos (distribuidoras de energia, cooperativas, embaixadas). Consulta em torno de 940 a 1.060 missões por dia. Hoje tem 70 livros no Farol, 63 achados primeiro por ele: eram 51 e 45 no relatório de 31/12.

Não ficou pronto: registrar qual caminho de leitura abriu a página.

**Aprendizado.** É o que mais recebe lição do Claude: 1.894 na última contagem. Quase sete em cada dez pedem «veto na porta»; as outras falam de data, link oficial e território.

O QUE ELE USA DE VERDADE: a cada 100 missões o Cérebro mede o destino dos livros e muda o peso de cada família. Hoje as mais fortes são rastro de patrocínio (1,18), financiador internacional (1,17) e público com apoio de empresa (1,15). As mais fracas: não financeiro (0,25), setor com região (0,59), italiano (0,59), empresa semente (0,65).

PROBLEMA NA MEDIDA: o «financiador internacional» está entre os preferidos, mas tem 212 descartes em 375 livros já decididos (57%) e 13 válidos. «Empresa semente» tem 227 descartes em 313 (73%). O arquivo de edição passada conta meio acerto, e isso infla famílias que trazem coisa velha.

O QUE NÃO ENTROU: lição de um site não chega à porta. Exemplo: o IKI, já ensinado, voltou e foi arquivado de novo em 01/01. E o Programa Valor Social da Ailos/Viacredi entrou por duas páginas diferentes no mesmo dia, ambas arquivadas.

**Arquitetura e desenho.** A ideia é boa e insubstituível: é quem mais enche o Farol. O desenho da porta é que é frouxo.

1. Basta a página ter uma palavra de edital e uma de entidade nas primeiras 6.000 letras. Não se pergunta se há inscrição aberta. Por isso chegam regulamentos velhos, resultados e páginas institucionais.

2. Ele é proibido de trazer site que algum motor já lê (1.054 recusas desde 31/12) e todo site de governo (1.055). O segundo é correto. O primeiro cria buraco: se o motor não consegue abrir aquele site, ninguém traz. Hoje isso vale para Santander, Novartis, CESE, Max Fabiani e Inter-American Foundation. E vale para o site inteiro, mesmo que o motor leia só uma página dele.

3. A «varredura direta», que visitaria o site das empresas goianas do cadastro, nunca rodou: só é acionada quando todos os buscadores param ao mesmo tempo ou depois de 5 missões vazias. Não há nenhuma missão dela registrada no Cérebro.

4. Depende de poucos buscadores: desde 31/12 só o SearXNG e, com menos, o Yahoo trazem resultado; vários respondem vazio.

5. As perguntas são montadas por combinação, sem ligação com a época do ano em que cada edital abre, salvo a parte de previsão.

**Ruído.** Dos 4.371 livros, 1.941 têm veredito: 1.135 descartados (58%), 419 encerrados (22%), 313 arquivados e 74 aproveitados (3,8%). Outros 2.430 ainda não têm veredito externo: é a maior fila que um motor joga sobre o Claude. Dos 2.228 livros achados primeiro por ele desde 01/12, 1.218 estão sem veredito, 522 foram descartados, 457 estavam encerrados ou foram ao arquivo e 31 são válidos.

Por volume: 23.079 missões em dezembro trouxeram 165.266 resultados e 2.737 livros ou pistas. Ou seja, cerca de 745 missões por válido de dezembro, conta aproximada porque falta decidir mais da metade.

O corte que menos arrisca: exigir uma destas provas antes de criar livro (data futura de inscrição; frase de inscrição aberta; contínuo declarado). O que não tiver prova não é apagado: fica como pista para reler, sem ir ao Claude. Precisa ser testado nos 74 aproveitados antes de ligar.

**Cobertura para OSC de Goiás.** Acha o que ninguém acha: patrocínio de empresa, edital em jornal do interior, associação do setor. Perde:

(a) sites que o motor dono não consegue abrir;
(b) empresas de Goiás com site no cadastro, que a varredura deveria visitar e não visita;
(c) editais anuais fora da época em que a pergunta foi sorteada;
(d) o site oficial: o endereço gravado como oficial é sempre o da página achada, então a notícia vira «link oficial». No relatório de dezembro só 13% das origens estavam confirmadas.

Cooperativas (Sicoob, Ailos, Sicredi de outras regiões) aparecem muito e quase sempre são de outro estado: é preciso perguntar pela cooperativa que atende Goiás.

**Melhorias propostas**

1. **Porta com prova de inscrição: data futura, «inscrições abertas» ou contínuo declarado. Sem prova, vira pista para reler em 7 ou 30 dias, sem criar livro.** Ganho: Alivia a fila do Claude, que é o gargalo. Medida: Descartados mais encerrados: 1.554 de 1.941 decididos (80%). Ensaiar no histórico: quantos sairiam e quantos dos 74 bons se perderiam (meta zero). Esforço médio. Risco: Página que mostra o prazo só dentro do PDF: olhar o PDF antes de mandar para a pista. Não toca a regra da dispensa, porque não é livro ainda. Onde: eldorado/motores/pilotos/espiao.py (julgamento do candidato, perto das linhas 640-700), reusando o leitor de prazos já consertado.
2. **Liberar o site «já vigiado» quando a fonte do motor está falhando há mais de 3 dias ou quando a página é de outra parte do site.** Ganho: Fecha o buraco de Santander, CESE, Max Fabiani e outros. Medida: 1.054 recusas por esse motivo desde 31/12; contar quantas eram de fonte em erro. Esforço pequeno. Risco: Pode trazer repetidos; a conferência «já está na Biblioteca» segura. Onde: espiao.py:663 e 938-945 (vigiados_pelos_motores), lendo o estado da fonte no Cérebro.
3. **Ligar de verdade a varredura das empresas de Goiás: uma parte fixa das missões por dia visita a página de patrocínio, social ou editais do site da empresa.** Ganho: Busca dirigida a quem tem dinheiro em Goiás, sem depender de buscador. Medida: Missões de varredura registradas: hoje 0. Meta: 5% das missões por duas semanas e comparar o acerto. Esforço médio. Risco: Encontro com o novo papel do Interceptador (R66): o Espião procura edital ABERTO; o Interceptador levanta a empresa. A divisão já está na fala da titular. Onde: espiao.py:878 (varredura) e eldorado/base/cerebro/pilotos.py:113-142 (só é chamada em bloqueio).
4. **Ordenar as famílias só por livro válido ou no Farol entre os já decididos nos últimos 60 dias; dar menos peso a arquivo e a edição passada.** Ganho: O esforço vai para o que dá edital aberto. Medida: Válidos entre decididos por família: hoje 3,1% em «rastro de patrocínio» (11 de 355) e 3,5% em «financiador internacional» (13 de 375). Esforço pequeno. Risco: Muda a R47 e a R57, que fixam quanto vale o arquivo. Só com decisão. Onde: eldorado/base/cerebro/ciclo_pilotos.py (fatores) . **Depende da sua decisão.**
5. **Fazer a lição chegar à porta: a cada dia, as lições repetidas viram propostas de veto, testadas contra todos os livros bons, e só as sem perda entram.** Ganho: Evita o mesmo site voltar (IKI, Ailos). Medida: Lições aplicadas sobre recebidas; site já ensinado que volta: meta zero. Esforço médio. Risco: A R134 diz que a lição nunca barra. Por isso a proposta vira filtro só depois do teste e da aprovação. Onde: licoes_motor.py, marcador trabalho:espiao, e os vetos do Espião. **Depende da sua decisão.**
6. **Seguir da notícia até o site de quem paga e gravar os dois endereços separados; registrar que caminho abriu a página.** Ganho: O livro já chega com o oficial, e o Interceptador e o Claude gastam menos. Medida: Origem confirmada: 13% em dezembro. Esforço médio. Risco: Seguir o link errado; exigir que a página citada fale do mesmo edital. Onde: espiao.py (montagem do achado: oficial igual à divulgação).

<details><summary>Evidências</summary>

- q.py: 4.371 livros, 4.296 primeiro; 1.941 com veredito (1.135 descartar, 419 encerrada, 313 arquivar, 70 válido, 2 manter, 1 itens do edital, 1 aberta); 70 no Farol, 63 primeiro
- q.py: 2.228 livros criados desde 01/12, 1.218 sem veredito, 31 válidos
- q2.py, tabela espiao_missao: dezembro até o dia 30, 23.079 missões, 165.266 resultados, 2.737 achados; de 31/12 a 01/01, 1.631 missões, 14.293 resultados, 203 achados
- q2.py, motivos desde 31/12 16h: sem sinal 2.702; governo 1.055; já vigiado 1.054; já na Biblioteca 591; já aberta e recusada 417; não lida 447
- q2.py, vereditos por família (campo familia do achado) e medicao ciclo:espiao de 01/01/2027 16:14
- q2.py: nenhuma família de cadastro ou varredura em espiao_missao; pilotos.py:113-142 mostra quando seria chamada
- espiao.py:649, 663, 938-945
- g27/t4.py: 402 sites «vigiados», entre eles Max Fabiani, CESE, Santander, Novartis e IAF
- Relatório de 31/12, ficha do Espião: 51 no Farol, 45 primeiro, 13% de origem confirmada

</details>

### Piloto Interceptador

**Situação: cumpre em parte** (`interceptador`)

> **Nota da revisão:** A titular decidiu em 01/01/2027 que ele continua sem data de fim (R136). O pedido de prorrogar o teste até 31/01 perdeu o sentido; valem a conferência no Chrome e o critério de 60%. Medida de hoje: 14 de 24 patrocinadoras ativas confirmadas (58,3%).

**O que mudou desde 31/12.** Passou a usar o órgão certificado para reconhecer o site oficial, guarda os endereços que visitou, só aceita documento da busca que seja do mesmo edital e manda para o fim da fila os livros de endereço frio (R134). A ordem das tentativas foi refeita em 31/12 pelo rendimento real.

A mudança maior, da R66, ainda não aconteceu na produção: ele continua completando livros, enquanto a busca de empresas patrocinadoras e com ESG roda em teste, ao lado. O teste termina em 05/01/2027.

**Aprendizado.** É o único dos seis que já muda sozinho a ordem de trabalho pelo que dá certo. Rendimento medido em 31/12: a verificação prévia (abordagem 12) acerta 70%; a página do livro (1) 50%; a 9, 38%; a 10, 28%; a 6, 18%. Quatro quase não servem: a 2 (PNCP) 0%, a 5 (número do edital) 0,5%, a 11 (secretaria da prefeitura) 1% e a 4 (site do órgão) 3%. Mesmo assim continuam na lista.

LIÇÕES: 14, nenhuma marcada como aplicada. As importantes: não completar «07/04» com o ano que vem (isso transformou notícia de 2022 em oportunidade aberta); em edital por chamadas, só vale o prazo da chamada que está aberta; procurar no PNCP pelo CNPJ e pelo objeto; ler PDF que chega como arquivo; para edital anual, procurar o regulamento do ano. O rendimento zero da abordagem do PNCP é a prova de que essa lição precisa entrar: ela só funciona quando o livro JÁ tem o endereço do PNCP.

DO TESTE ESG: a escolha pelo método novo acerta mais que pelo capital da empresa: 60% contra 44% nas 25 primeiras, 46% contra 34% nas 50 primeiras.

**Arquitetura e desenho.** Há dois motores dentro de um nome só, e é preciso separar.

FUNÇÃO ANTIGA (completar o livro): passa por 5.188 livros. Tem um gargalo, a inteligência artificial que atende um pedido por vez; em dezembro ela não leu 40% do material. E trabalha às cegas quando não sabe quem publica: achou o oficial em 26% dos livros com órgão e em 0,3% dos sem órgão. A titular já disse que essa função ficou obsoleta com a verificação diária do Claude.

FUNÇÃO NOVA (achar patrocinador em Goiás): o desenho do teste é bom. Junta cadastro, visita ao site e sinais de ação social, e dá uma nota. Dois limites: visitou 53% das 11.658 empresas, e várias fontes de notícia e de entidades (OVG, FAEG, Fecomércio, FIEG, ACIEG, clubes) não trouxeram nada.

MELHOR DESENHO: o Interceptador assume a função nova. Da antiga fica só um serviço leve de completar, para os livros do Farol e os que vão ao Claude, usando as abordagens que rendem. O resto sai.

**Ruído.** Ele não cria livro; o ruído aqui é trabalho gasto em livro que não vale. Dos livros que ele completou, 3.022 têm veredito, e 2.226 foram descartados ou encerrados (74%); 207 foram aproveitados. Completar depois, e só o que passou pela porta do Espião, evitaria boa parte.

Segundo ruído: tentativas que quase nunca dão certo (abordagens 2, 4, 5 e 11).

No teste ESG, das 24 empresas «patrocinadoras ativas» conferidas no Chrome, 14 têm mesmo ação social (58%). O critério combinado é 60%: ainda falta pouco. Em 31/12 estava em 62% com 21 conferidas, ou seja, a amostra é pequena e oscila.

**Cobertura para OSC de Goiás.** Para achar editais, ele só ajuda de lado. O que Goiás pode ganhar está na função nova: 52 empresas já marcadas como patrocinadoras ativas e 563 com ESG a construir, entre 6.205 visitadas. São entidades e empresas que não publicam edital e a quem se pode apresentar projeto.

O que se perde hoje: 47% das empresas do universo ainda não visitadas; as entidades patronais e de classe que não deram retorno; e a ligação entre as duas pontas: quando ele acha a página «patrocínio» de uma empresa, isso deveria virar fonte do motor 27 no mesmo dia, para o edital aberto ser achado por quem busca edital. Não encontrei essa ligação automática (não conferi toda a fase de teste).

Restam 787 livros em que ele trabalhou e que ainda não têm link oficial.

**Melhorias propostas**

1. **Concluir a conversão da R66: conferir no Chrome pelo menos 50 «patrocinadoras ativas» e, com 60% ou mais, ligar a função nova de vez.** Ganho: O piloto passa a fazer o que a titular pediu em 21/12. Medida: Confirmadas 14 de 24 (58%); critério 60%. Visitadas 6.205 de 11.658. Esforço médio. Risco: Ligar com amostra pequena. Prorrogar e ligar são decisões dela (R66). Onde: estudos/interceptador_esg_sombra e eldorado/motores/pilotos/interceptador.py; registro da decisão em config/regras_titular.json. **Depende da sua decisão.**
2. **Ponte com os motores: toda página de patrocínio, edital ou investimento social achada vira proposta de fonte do motor 27 e pergunta do Espião.** Ganho: A base de empresas passa a gerar editais, e não só uma lista. Medida: Páginas de patrocínio de empresas de Goiás lidas todo dia; hoje não medido. Esforço médio. Risco: Encher o motor 27 de página institucional; só entra a que tiver formulário, edital ou chamada. Onde: saída do piloto por evento, lida na configuração dos motores; cadastro de financiadores (R83).
3. **Completar só os livros que valem: os do Farol e os que irão ao Claude. Tirar do rodízio as abordagens 4, 5 e 11 e a 2 na forma atual.** Ganho: Libera a inteligência artificial e o tempo para a função nova. Medida: Rendimento 0%, 0,5%, 1% e 3%; IA sem ler 40% em dezembro. Meta: abaixo de 10% sem leitura. Esforço pequeno. Risco: Toca a R26 (duas tentativas por livro e depois o Claude): os livros fora da lista iriam direto ao Claude. Medir uma semana com a parte desligada. Onde: interceptador.py:443-491 e 535; ordem em ciclo_pilotos.py. **Depende da sua decisão.**
4. **Procurar no PNCP pelo CNPJ do órgão e pelo objeto, e usar o órgão certificado para achar o site no cadastro.** Ganho: Onde há órgão, o oficial foi achado 26 vezes em 100; sem órgão, quase nunca. Medida: 787 livros sem link oficial; eram 455 com órgão certificado e sem endereço em 31/12. Esforço médio. Risco: Edital de mesmo objeto de outro ano: exigir ano e número. Onde: interceptador.py: _a2 (443), _a4 (467) e _mapa_oficial, que hoje usam só o órgão escrito no livro.
5. **Regra de data sem ano: nunca completar com o ano seguinte; usar a data da publicação ou deixar sem prazo e pedir conferência. Em edital por chamadas, só o prazo da chamada aberta.** Ganho: Impede notícia antiga de virar oportunidade com estrela. Medida: Os dois casos viram teste; conferir antes se a correção de 31/12 do leitor de prazos já os cobre (não conferido). Esforço pequeno. Risco: Alguns livros ficam sem prazo e vão ao Claude. Onde: extrator de prazos do Interceptador; trava com os dois livros das lições (op-4471eceed259 e op-bdda6f400ec9).

<details><summary>Evidências</summary>

- q.py: 5.188 livros, 13.092 achados, 7.211 desde 01/12; 3.022 com veredito (1.591 descartar, 635 encerrada, 588 arquivar, 207 aproveitados somando válido, verificados, manter, aberta, contínuo e itens do edital, e 1 pendente); 116 no Farol; 787 sem link oficial
- medicao ciclo:interceptador de 31/12/2026 19:51: rendimento por abordagem (12: 0,696; 1: 0,497; 9: 0,384; 10: 0,279; 6: 0,18; 3: 0,156; 7: 0,1; 4: 0,029; 11: 0,01; 5: 0,005; 2: 0,0)
- interceptador.py:443-447 (PNCP só quando o livro já tem o endereço), 467-470 (sem órgão, não faz nada)
- estudos/interceptador_esg_sombra/medidas.json: universo 11.658; visitadas 6.205; 52 ativas; 563 a construir; 14 de 24 conferidas; precisão nas 25 primeiras 0,60 contra 0,44
- Relatório de 31/12, ficha do Interceptador: 40% sem leitura da IA; oficial 35 de 133 com órgão e 1 de 344 sem
- config/regras_titular.json: R26 e R66
- relatorios/aprendizado/licoes_por_motor.json: 14 lições, 0 já barradas

</details>

## 13. Como foi feito e os limites

- Seis analistas dividiram os motores por família, um estudou a arquitetura, um testou a cobertura com buscas na internet e um revisor independente tentou derrubar os achados principais. Os pareceres individuais da seção 12 são dos analistas; a revisão conferiu os pontos de maior efeito, não cada linha.
- Base: cópias da Biblioteca e do Cérebro de 01/01/2027, só para leitura, e o código do dia.
- **Nenhum site foi aberto ao vivo.** O que depende disso está escrito como «não conferido».
- As contagens variam um pouco entre analistas, porque alguns contam livros e outros contam achados, ou usam janelas diferentes.

