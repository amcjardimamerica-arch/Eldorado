# Correções dos motores, mapa do sistema e teste de carga — 31/12/2026

Continuação do «Relatório dos motores» do mesmo dia. As correções estão no ramo de trabalho e **ainda não estão no site**. O ambiente em que trabalho não abre os sites das fontes: o que depende disso está marcado como «conferir ao vivo».

## 1. O resumo

1. **Os motores foram corrigidos.** 47 dos 56 tiveram o filtro ou as fontes mudados. Repassei neles tudo o que já tinham trazido: **919 achados ruins a mais seriam barrados na porta, e nenhum livro bom do histórico se perde**.
2. **As páginas que não funcionam eram 127.** 12 foram corrigidas ou já estavam sãs, 20 estão certas e apenas vazias, e 4 foram retiradas por serem repetidas. As outras 91 não se resolvem só com programa (seção 3).
3. **O Interceptador ainda não mudou de finalidade.** A busca de empresas para patrocínio e ESG em Goiás existe só como teste, ao lado do sistema. Em produção ele continua completando livros (seção 4).
4. **O mapa tem 42 arquivos sem a finalidade atingida, e nenhum por defeito de programa.** 13 são motores sem oportunidade nova há dias; 29 herdaram a cor deles (seção 5).
5. **O sistema não está ocioso, mas a máquina tem folga.** Aguenta mais dois ou três estados do jeito que está. **Não aguenta o Brasil inteiro:** faltam horas no dia para a coleta, e o site passaria do tamanho que o GitHub aceita (seção 6).

## 2. O que mudou em cada motor

«Ruins barrados a mais» é a diferença entre o código de antes e o de agora, com os mesmos achados do histórico. «Reais perdidos» são editais verdadeiros que já tinham chegado encerrados ou fora do perfil. Nenhum deles estava aberto; mesmo assim, estão contados aqui.

| Motor | Ruins barrados a mais | Reais perdidos | Bons perdidos |
|---|---|---|---|
| estaduais-go-gov | 120 | 2 | 0 |
| dou | 117 | 0 | 0 |
| prefeituras-50-go | 77 | 0 | 0 |
| empresas-editais-incentivados | 67 | 0 | 0 |
| do-goias | 46 | 0 | 0 |
| site-alteditais | 41 | 2 | 0 |
| judiciario-tjgo | 29 | 2 | 0 |
| novo-bancos-publicos | 29 | 0 | 0 |
| fundacoes-nacionais | 28 | 0 | 0 |
| novo-fundacoes-institutos | 28 | 0 | 0 |
| novo-internacional | 27 | 0 | 0 |
| site-abcr | 23 | 0 | 0 |
| do-goiania | 21 | 0 | 0 |
| editais-do-brasil | 20 | 0 | 0 |
| mpu-destinacao | 20 | 0 | 0 |
| site-farol-cultural | 20 | 2 | 0 |
| gife | 18 | 0 | 0 |
| alego-pl | 16 | 0 | 0 |
| prefeitura-goiania | 16 | 0 | 0 |
| novo-diarios-municipais-go | 15 | 4 | 0 |
| site-mapa-osc | 13 | 0 | 0 |
| site-radar-editais-culturais | 13 | 0 | 0 |
| site-prosas | 12 | 0 | 0 |
| mpgo-destinacao | 10 | 0 | 0 |
| site-idis | 10 | 0 | 0 |
| site-rede-filantropia | 10 | 0 | 0 |
| tcm-go | 10 | 0 | 0 |
| camara-goiania-pl | 9 | 0 | 0 |
| governo-federal | 9 | 0 | 0 |
| site-rit | 8 | 0 | 0 |
| site-fundingcalls | 7 | 0 | 0 |
| congresso-nacional | 6 | 0 | 0 |
| mptgo-destinacao | 5 | 0 | 0 |
| plataforma-mapas-culturais | 4 | 0 | 0 |
| bussola-social | 3 | 0 | 0 |
| site-observatorio-terceiro-setor | 3 | 0 | 0 |
| site-editais-culturais | 2 | 0 | 0 |
| site-escola-aberta-3setor | 2 | 0 | 0 |
| site-capitaai | 1 | 0 | 0 |
| site-capta | 1 | 0 | 0 |
| site-licitario | 1 | 0 | 0 |
| tce-go | 1 | 0 | 0 |
| tcu | 1 | 0 | 0 |
| **Total** | **919** | **12** | **0** |

**Ressalva.** A prova usa o passado. Um edital com título muito diferente de tudo o que já veio pode se comportar de outro modo. Por isso toda palavra que podia barrar um edital bom ganhou uma exceção: quando o título chama entidades ou projetos, ela deixa de barrar.

### O que valeu para todos

- **Espião:** a página recusada fica anotada e não é reaberta por 30 dias (7, se for edital). A página vazia, que só diz «carregando», não conta como lida. Buscador fora do ar é tentado a cada 6 horas.
- **Aprendizado:** a primeira lição automática entrou. Site com três ou mais descartes seguidos passa a ser aberto por último (hoje, 20 sites).
- **Edital de outro estado:** o sistema reconhece melhor o edital de prefeitura de fora de Goiás e o que é aberto a todo o país.
- **Banco:** cinco índices novos deixam as etapas pesadas mais rápidas (seção 6).

### O que cada um recebeu

**dou.** No Diário da União o título costuma dizer só «Aviso de Chamamento Público nº 3»; o objeto está na primeira frase. O motor agora lê o título junto com essa frase e barra compra, aluguel de imóvel, carro-pipa, concurso e pessoal, bolsa de pesquisa para pessoa física, resultado e edital deserto. Também olha o tipo do ato: portaria, resolução, decreto e lei só entram quando a primeira frase abre inscrição ou edital. A prefeitura de outro estado que não é capital passou a sair pelo órgão escrito no próprio Diário (o nome do estado de São Paulo era confundido com a capital). *Pendente:* 78 descartados ainda passam: chamamentos de conselhos profissionais, catadores, desfazimento de bens e alterações de editais do Ministério da Cultura. O começo do ato não prova que não servem, e barrar poderia perder edital bom. Dois livros bons já ficavam barrados pela régua antes desta mudança (um edital da Secadi publicado com o tipo «Extrato» e um item da pesquisa focada) e continuam assim.

**do-goias.** A pasta do Diário em que o ato foi publicado agora conta: Concursos, Revogações, Termos de Convênios, Acordos e Benefícios Previdenciários não viram livro. Também saem regularização fundiária, barracas, roçagem e estágio. Pelo texto do ato, saem o credenciamento de serviço de saúde (salvo quando fala em entidade sem fins lucrativos), de leiloeiro e de maestro, e o cadastro de reserva. O mapa do site do Governo continua lido todo dia, mas só entrega página que anuncia chamamento, edital ou inscrição dos últimos seis meses; antes trazia notícia de prêmio que o governo ganhou. *Pendente:* Os títulos «Chamamento 01» de municípios só se decidem lendo o texto; o efeito do novo veto pelo texto precisa ser conferido nas próximas edições.

**do-goiania.** O campo do extrato «Chamamento público: celebração sem chamamento público» não vira mais livro. Saem também o clube de benefícios do servidor, a eleição de conselheiro e a prefeitura que procura patrocinador para si. O mapa do site da Prefeitura, que trazia notícia de 2019 a 2021, só entrega página dos últimos seis meses que anuncia chamamento, edital ou inscrição. O recorte dos atos também foi corrigido (ver os Diários Municipais). *Pendente:* A ata de julgamento de credenciamento (8 registros descartados do mesmo ato) continua entrando: um teste antigo exige que esse tipo de ato seja entregue, e não mexi nele. Está nas decisões.

**novo-diarios-municipais-go.** O título cortado pela quebra de linha volta a ficar inteiro, e o pedaço que virava livro separado volta para o ato de onde saiu. A numeração dos atos não mudou, então os endereços já guardados continuam valendo. O município agora vem do cabeçalho de cada bloco; antes aparecia «Saúde», «Nerópolis Extrato De Termo» ou a cidade errada. O começo do ato passou a barrar resultado, contrato firmado, compra de alimentos, moradia, servidor, concurso e ponto de venda. A busca por termo do Querido Diário foi refeita. *Pendente:* Os 4 arquivados que passam a ser barrados, um a um: Santa Tereza 004/2026 (compra de agricultores familiares); Goiatuba 003/2026 (resultado do programa Moradia Digna, para famílias); Goiatuba 004/2026 (contrato já firmado com leiloeiro); Adelândia (indicação de conselheiros do Fundeb). Nenhum destina recurso a associação. O recorte novo precisa ser conferido ao vivo nas próximas edições.

**tce-go.** As palavras de busca eram as do Judiciário (edital, seleção, cadastro). Agora o motor procura norma: instrução, resolução, prestação e tomada de contas, parceria com organização social, emenda e transferência. Saíram seleção de instrutor, mentoria e assinatura de boletim. O papel não mudou: só vigia, sem criar livro. *Pendente:* Conferir ao vivo se os títulos reais das normas trazem essas palavras. O aviso de norma não fica guardado hoje (ver as decisões).

**tcm-go.** A mesma troca de palavras do TCE-GO. O motor só achava seleção de instrutores e mentores da Escola de Contas. *Pendente:* Conferir ao vivo; as cinco páginas dependem em parte do computador da titular.

**tcu.** A mesma troca de palavras do TCE-GO. Notícia de posse e de seleção para encontros não entra mais. *Pendente:* As páginas de pesquisa do TCU são montadas por programa no navegador e aparecem quase sempre «sem mudança»; é preciso conferir ao vivo se a leitura chega ao conteúdo.

**prefeituras-50-go.** 1) As fontes que já trouxeram achado (97 das 841 lidas) passam a ser lidas primeiro em cada dia. Antes delas só vêm as atrasadas, para nenhuma deixar de ser lida (R49). Esta ordem vale para todos os motores. 2) A busca que o site da cidade responde vazia deixa de aparecer como suspeita: 11 buscas de 9 cidades mais a busca aberta de Goiás. 3) O endereço errado de Rio Verde foi trocado pela página de parcerias com OSC. 4) Saem na entrada os descartes que se repetiram: conselho do FUNDEB, expositor de feira, lote industrial, leilão, bolsa de transporte, jogos, prestação de contas, eleição de conselho. *Pendente:* Nove páginas só abrem pelo computador da titular. O endereço novo de Rio Verde precisa ser conferido ao vivo. Na primeira leitura, as páginas serão relidas uma vez, porque o filtro mudou. A bolsa atleta continua entrando, porque uma trava já existente a trata como edital esperado.

**prefeitura-goiania.** Recebeu os mesmos filtros novos das prefeituras. Na busca aberta por termo de fomento, saem os termos já assinados, as listas de documentos, os conselhos profissionais de outros estados e os concursos. *Pendente:* A página de chamamentos da Secretaria de Saúde só abre pelo computador da titular. As publicações do Instagram continuam entrando: barrá-las tiraria um edital real do histórico.

**estaduais-go-gov.** Saem na entrada: prêmio e selo que o próprio governo recebeu, áudio do edital, lista de resultado por categoria, exposição prorrogada, benefício fiscal, sorteio da Nota Fiscal Goiana, cursos, pagamento por serviço ambiental e conselhos. *Pendente:* Os 2 registros reais que saíram são o mesmo documento: a lista por categoria (Música) do edital Ocupa Goiás – Brasilidades & Futuros 2027. O edital principal tem registro próprio e continua passando. Os 34 bons que já eram barrados antes não mudaram.

**alego-pl.** Continua só acompanhando. Saem as notícias de curso, plantão, cargo e reunião sobre emendas, a doação de sangue e as notícias dos gabinetes dos deputados. *Pendente:* A lista de proposições do ano nunca trouxe item (52 leituras) e precisa ser vista ao vivo. O nome da entidade no título da lei de utilidade pública, sugerido no parecer, não foi feito.

**camara-goiania-pl.** Continua só acompanhando. Nas notícias do portal e nos 4 pontos vigiados da Câmara, o título que diz que abre edital, chamamento ou inscrição agora abre livro; o projeto de lei segue sem livro (R70). A leitura dos projetos de utilidade pública aceita mais de uma forma de texto. Saem contratação de médicos, organização social da saúde e anexo solto. *Pendente:* A leitura dos projetos de utilidade pública só foi testada com textos de exemplo; falta conferir com a página verdadeira.

**congresso-nacional.** Continua só acompanhando. As notícias do Senado agora só entram quando falam do terceiro setor ou de emenda parlamentar; antes bastava aparecer prazo, fundo ou emenda. Os comunicados da Comissão de Orçamento, com o prazo das emendas, não mudaram. As 4 buscas da Câmara dos Deputados sem novidade deixam de aparecer como suspeitas. *Pendente:* O mapa do site do gov.br veio vazio na última leitura; conferir ao vivo.

**governo-federal.** Saem na entrada: eleição de conselho, representante em comissão, ata, recurso e prazo de recurso, banco de currículos e exame de aptidão. *Pendente:* As chamadas da Anater para contratar assistência técnica continuam entrando (ver decisões). A resposta a impugnação também, porque uma trava já existente manda deixá-la passar. Duas fontes leem a mesma página do Ministério da Cultura; deixei como está. A busca aberta ainda traz editais de municípios de outros estados.

**site-transferegov.** A página de download de dados entregava o menu do portal como se fosse oportunidade. Agora só segue o link que fala de edital, chamamento, seleção ou programa aberto. *Pendente:* Três telas de consulta do portal abrem vazias, porque o conteúdo só aparece no navegador. A maioria dos ruins restantes vem de como os pontos vigiados eram lidos no passado.

**plataforma-mapas-culturais.** O CultBR Editais era lido como página comum, mas o endereço é o da consulta de dados. Agora é lido como consulta, só com inscrições abertas e dono institucional. Saem os botões de filtro do mapa, que entravam com o título Edital, e o cadastro permanente dos pontos de cultura. *Pendente:* Conferir ao vivo se o CultBR responde à consulta. O Mapa Cultura Goiás só abre pelo computador da titular.

**site-alteditais.** A cidade passou a ser lida no título e no resumo que a própria página publica (por exemplo, «... – Riversul/SP»). A prefeitura do interior de outro estado sai mesmo quando a lista não traz o estado, e também quando o motor já seguiu até o documento oficial, porque a ficha continua sendo conferida. Saem ainda os editais que a verificação externa costuma descartar: startup, bolsa e fixação de doutor, evento científico, produtora de cinema e comarca de Minas. O evento científico da Funape, de Goiás, continua entrando. *Pendente:* A leitura do lugar foi provada com os 564 achados que têm a ficha guardada. Os mais antigos não têm ficha e não puderam ser medidos.

**site-capitaai.** O motor lê a prefeitura no guia da página («Como aplicar no edital Prefeitura Municipal de Aracati») e no endereço cortado. Quando o endereço já mostra a cidade, nem gasta a leitura. O caso de Aracati, do Ceará, que entrou como Brasil, agora é barrado. Editais de conselho e de fundo municipal continuam entrando, porque dois deles (Joinville e Lagarto) foram dados por abertos em 01/11. *Pendente:* Decisão da titular sobre os conselhos e fundos municipais de fora. A página de assinatura do site, para ver o documento completo, continua sem resposta.

**site-farol-cultural.** O lugar que a ficha marca («onde Itambé · PR») passou a valer. Saem também as residências e bolsas de artista no exterior, os prêmios de composição e o credenciamento de artistas. *Pendente:* 216 dos 264 ruins ainda passam, porque muitos não têm a ficha guardada para medir.

**editais-do-brasil.** Deixam de virar livro as aulas e testes do próprio site, as páginas genéricas das fundações de pesquisa, a página de cidade (Patrocínio/MG), a eleição de conselho e o edital de concurso público. O concurso é reconhecido pela ficha do Diário Oficial, e não pela palavra «concurso», que está em todas as páginas do site. O site também passou à lista dos que só divulgam e nunca servem de fonte oficial. *Pendente:* O corte do concurso pela ficha foi provado só com o texto de exemplo do teste.

**site-radar-editais-culturais.** Saem o prêmio de autor inédito, a inscrição de filme em mostra e a escalação de músicos de festival. *Pendente:* O edital de governo de outro estado continua entrando. Só muda por decisão da titular.

**site-licitario.** O motor lê o órgão e o estado escritos na ficha («Prefeitura de Aquiraz», «CE (Municipal)»), e a página de entrada do site deixa de virar livro. O papel não mudou: continua lido pelo Claude. *Pendente:* O site só abre no computador da titular ou no navegador. A página só de Goiás (licitario.com.br/fomento/uf/go) pode ser útil, mas não foi incluída sem conferência ao vivo.

**site-agente-cultural.** A consulta de editais abertos respondia certo, mas vazia, e o painel a marcava como suspeita. Agora aparece como vazia. A página que diz «inscrições encerradas» não entra mais. *Pendente:* Conferir ao vivo se a consulta volta a trazer item quando houver edital aberto.

**site-conjunta.** O edital com inscrição em fluxo contínuo deixa de ser barrado por não ter data final. A frase precisa falar da inscrição; «serviço contínuo» não basta. *Pendente:* O site recusa a nuvem. A leitura depende do Claude no navegador ou do computador da titular.

**site-fundingcalls.** O aviso «a página mudou, procure novas chamadas», o índice das embaixadas e a página inicial deixam de virar livro. Só entra a chamada com ficha própria. *Pendente:* Continua lido pelo Claude, e ainda não trouxe uma oportunidade válida.

**site-capta.** O edital em fluxo contínuo deixa de ser barrado por não ter data final. O guia «estrutura do projeto» do próprio site não vira mais livro nem é tomado por documento oficial. *Pendente:* O site recusa a nuvem em parte dos dias.

**site-prosas.** 1) Nova fonte principal: centraldeeditais.prosas.com.br. Os endereços antigos prosas.com.br/editais e produtos.prosas.com.br/editais abrem uma página comercial. 2) A leitura passa a aceitar editais que a lista abre em outro subdomínio (prosas.com.br/editais/número); antes esses links eram jogados fora. 3) O link oficial guardado passa a ser a página pública do edital; antes ia a tela de edição, que pede senha, ou um arquivo cujo endereço vence. 4) Saem pelo título os avisos internos da universidade estadual de MS, a seleção de pessoal, o cartão do menu e editais públicos de Uberlândia, Ourinhos e Franco da Rocha. Nenhuma fonte antiga saiu. *Pendente:* Conferir ao vivo a central nova: o endereço aparece nos buscadores, mas daqui o site não abre. Restam 11 RUIM que passam, em boa parte editais municipais cujo título não diz a cidade; o texto da página diria, mas não temos amostra guardada para provar a regra.

**site-escola-aberta-3setor.** Curso, imersão e formação de carreira saem pelo título. *Pendente:* O edital só para Campinas e o de creches do Norte e Nordeste, arquivados pelo Claude em 31/12, têm o lugar decidido no texto; continuam indo ao Claude. A chamada de palestrantes do Festival ABCR está em 'decisões'.

**site-vagas-terceiro-setor.** Nada. É o motor com melhor aproveitamento do grupo e as fontes estão lendo. *Pendente:* Vetar por região no texto da página (campo Abrangência) ficou sem prova: os valores guardados estão vazios.

**gife.** Saem pelo título: congresso, seminário, encontro, curso, prêmio de jornalismo, bolsa de estudo e notícia de prêmio já entregue. *Pendente:* Os 43 RUIM restantes são quase todos notícias antigas do acervo (2001 a 2015), que a idade máxima de 120 dias já barra hoje e a régua não mede.

**site-abcr.** Saem pelo título: curso, congresso, conferência, vaga em grupo ou conselho e notícia de prêmio já ganho. Do mapa do site só entra o que está em /editais/; o edital novo continua vindo pela categoria Editais. *Pendente:* Parte dos 29 restantes são editais de outros estados que só o texto revela.

**site-rede-filantropia.** Saem pelo título: fellowship médico, ENAC, PND, trainee, formação gratuita, palestrantes e lote de ingresso. Além disso, a notícia antiga não passa mais por nova por causa do prazo de outra notícia, citada em 'Conteúdo relacionado' (o edital da Cultura Inglesa, de 2015, entrou em 29/12 por isso). Essa segunda correção está no programa comum e vale para todos os motores. *Pendente:* O texto da finalidade ainda diz que o site só abre pelo computador da titular; já responde da nuvem. Não alterei porque o texto se repete em arquivos fora do meu alcance.

**site-observatorio-terceiro-setor.** Saem videocast, a página da seção 'Cultura de Doação' e formação gratuita de pessoa física. *Pendente:* O link oficial escondido em 'clique aqui' continua sem ser seguido: mudaria todos os motores e não há página guardada para medir o ruído.

**site-mapa-osc.** Os mesmos vetos do Prosas e a mesma correção do link oficial (18 achados tinham a tela de edição e 13 tinham arquivo de endereço que vence). *Pendente:* Os achados já gravados com link ruim não foram corrigidos; a mudança vale para as próximas leituras. Passar a só vigiar depende da titular.

**bussola-social.** As páginas comerciais (soluções, serviços, inscrições e a inicial) saem pelo endereço. Entraram três fontes: a seção 'editais e oportunidades' do blog e as listas da Petrobras e da Takeda na plataforma. *Pendente:* Conferir ao vivo as três fontes novas. Os buscadores mostram posts do blog e editais dessas empresas, não as páginas de lista; o formato /empresa/editais é o que já funciona para a Caixa. Se alguma der 'página não existe', deve ser retirada.

**site-idis.** Artigo, entrevista, estudo e guia saem pelo título. Continua só vigiando. *Pendente:* Se deve criar livro para as chamadas do próprio IDIS: decisão da titular.

**site-rit.** Chamadas de pesquisa (Faperj, Fapergs, Fapesc, CNPq, Capes, Finep) e páginas de busca copiadas de outros portais saem pelo título. Continua só vigiando.

**site-editalong.** Nada: as fontes leem sem falha.

**site-editais-culturais.** Os prêmios do próprio portal, concurso de fotografia e o anúncio de divulgação de evento saem pelo título. Continua só vigiando. *Pendente:* Pela busca, o portal lista sobretudo concursos de pessoa física; não há motivo para novas páginas.

**site-editais-de-cultura.** Nada: está em pausa por decisão da titular (R70), porque o site saiu do ar. *Pendente:* Uma conferência semanal para notar se o site voltou: decisão da titular.

**site-editaisculturais-com.** Nada: a leitura é do Claude no Chrome, que leu a página em 31/12 e não achou oportunidade. *Pendente:* Nada no motor.

**site-exitos.** Nada: a página abre, mas a lista fica atrás de assinatura. *Pendente:* Assinatura ou teste do serviço, pela titular.

**site-i3s.** A página da categoria 'Edital' não vira mais livro. *Pendente:* A confirmação de que há uma pessoa, no navegador da titular.

**site-radar-editais.** Nada: a página abre, mas a lista fica atrás de cadastro. *Pendente:* Cadastro gratuito, pela titular.

**site-utarget.** Nada: a página abre, mas a lista fica atrás de cadastro com aprovação. *Pendente:* Cadastro, pela titular (a aprovação leva cerca de um dia útil).

**mptgo-destinacao.** 1) O número do edital da tabela do MPT conta na identidade do livro (identidade.py); o código do endereço (arq=) não conta, para o mesmo edital não virar livro novo se o site mudar o código. 2) A tabela agora é pedida com os campos que mandam ordenar: tudo indica que o site devolvia os 30 editais mais antigos (dez/2025 a maio/2026). 3) Notícia de doação já feita e itens de menu (notificações, tutorial, lista de entidades) não viram livro. *Pendente:* Conferir ao vivo a ordem da tabela (dedução pelo programa da página, sem acesso ao site) e se a lista voltou a trazer itens (conserto feito antes no ramo). Não testei com o livro antigo descartado presente no banco. O Sistema de Destinações do MPT bloqueia a nuvem.

**mpu-destinacao.** As duas páginas do MPF em Goiás passam a ser lidas pela região #content (a antiga não existe na página de notícias). Saem compras antigas do Amapá, estágio, edital só para procuradores (4ª CCR), operação policial e menus da Receita. Finalidade reescrita: o FDD já tinha saído e o MPT tem motor próprio. *Pendente:* Conferir ao vivo as duas páginas do MPF. Não há fonte para o Ministério Público Militar. O alvo da Receita (208) continua entregando pouco. O MPDFT não ganhou filtro próprio, só os vetos.

**mpgo-destinacao.** Não viram livro: a marca do projeto em imagem, o organograma e a página do COMPOR, atos internos (salvo os que falam de destinação ou entidade), a eleição de procurador-geral, o edital só para municípios e a página de compras. Finalidade reescrita: vigiar o cadastro COMPOR 01/2026, e não o edital de 2024. *Pendente:* O título das notícias ainda vem com data e assunto colados. O valor de R$ 28.563,26 do item captacao-196 parece duvidoso; fica no banco e não foi tocado.

**judiciario-tjgo.** Saem pelo endereço: listas dos concursos do Tribunal, dicionários estrangeiros, documentos de licitação e Tribunais de MT, PB, RS, MG e AM (o do RN fica, porque tem mecanismo validado). O livro achado na busca aberta em outro site não recebe mais o Tribunal de Goiás como órgão (motor.py). *Pendente:* Notícias, Diário e editais publicados do Tribunal bloqueiam a nuvem: a parte principal continua dependendo do computador da titular ou do Claude no Chrome. Livros já gravados com o órgão errado não foram corrigidos.

**novo-bancos-publicos.** A palavra «programa» sozinha não abre mais livro (trazia programa de pontos, gás do povo, classe média); vale programa de apoio, patrocínio ou fomento. Vetos para fundo de investimento, anexo, minuta, seleção de diretor e linha de crédito. *Pendente:* Uma das buscas no Diário Oficial do alvo 176 deu 404: conferir ao vivo. Caixa patrocínios vem quase sem texto. BNDES e OCB/GO bloqueiam a nuvem.

**empresas-editais-incentivados.** Vetos para a notícia antiga dos mapas da Secult e do Esporte: oficina, curso, Canto da Primavera, Tenpo, festival, elenco, conselhos. O papel (acompanha) e todas as fontes ficaram como estavam. *Pendente:* A lista nacional de empresas do Salic lê 0 itens em 52 leituras: ligá-la depende de decisão. A fonte «Salic — projetos» não foi alterada. Portal do Incentivo e FIA/CNM bloqueiam a nuvem.

**fundacoes-nacionais.** O filtro de notícias barrava as próprias páginas da Sicredi (Cerrado GO e Planalto Central) e da Fundação Abrinq: agora elas passam, e «Fundo Social» com inscrição é reconhecido. Saem chamadas de pesquisa (CNPq, Fapesp), leilão, eleição de conselho e páginas de lista. *Pendente:* Dos 59 descartados que ainda passam, muitos são editais verdadeiros já descartados pelo Chrome: o título não basta para separar. CEPF, CESE, ChildFund, CNBB, INAD e Max Fabiani bloqueiam a nuvem.

**novo-fundacoes-institutos.** Não viram livro: página que só lista editais de outros (GIFE, Prosas, Mapa das OSC), pôster e modelo de formulário, podcast e notícia do instituto. «Prêmio Shell anuncia indicados» ficou de fora do veto, porque está ligado a um livro bom. *Pendente:* Instituto Coca-Cola: não procurei o endereço novo, e hoje ele não é fonte do motor. Equatorial Goiás, Alcoa, Volkswagen, Santander, Zurich, Novartis e Cargill bloqueiam a nuvem.

**novo-internacional.** O filtro de notícias barrava a UEFA: agora passa. Novas palavras: convocatoria, open call, request for applications, letter of inquiry e os fundos da Embaixada dos Países Baixos. Saem bolsa de pessoa física, perguntas frequentes, lista do que já foi doado e páginas de agregadores. Três endereços trocados: UEFA (era a edição de 2019), consulado alemão no Recife e Microsoft. *Pendente:* Conferir ao vivo os três endereços. IAF, Avina, ACNUR, Ibermúsicas, IberCultura, San Zeno, Marchig e Alemanha bloqueiam a nuvem.

**espiao.** 1) Memória das páginas recusadas: a página aberta e recusada não é aberta de novo por 30 dias. A página inicial, a listagem e o endereço que fala de edital voltam em 7 dias, porque ali um edital pode abrir a qualquer hora. A página que não abriu não entra na memória e é tentada de novo. A vaga poupada vai para uma página nova. Fica no Cérebro, sem tabela nova, só com um código do endereço (sem endereço nem texto), e se apaga sozinha em 30 dias.
2) O sorteio próprio do Espião passa a usar o destino final dos livros (Farol, arquivo, descarte). O Comandante, que escolhe a família na maioria das missões, já usava essa conta; quem ainda contava 'achou alguma página' era só o sorteio de reserva do Espião.
3) A pergunta «edições anteriores vencedores» passa a ser feita cerca de 1 vez em 10. Continua medida e volta ao normal se trouxer um livro ao Farol.
4) A busca dentro de um site que o próprio Espião recusa (governo ou já lido por outro motor) não gasta mais missão quando há outro modo de perguntar.
5) Distribuidoras de energia, cooperativas e embaixadas estavam na fila, mas nenhuma família de busca as chamava. Agora chama.
6) Página de Portugal só entra se falar do Brasil ou dos países de língua portuguesa (lição do Claude).
7) A página de jornal ou agregador conhecido não sai mais com o selo de documento oficial. O endereço dela não foi alterado no livro.
8) O buscador que só falha ou devolve zero passa a ser tentado uma vez a cada 6 horas, e não a cada missão. *Pendente:* Conferir ao vivo se a proporção de páginas novas por missão sobe. Portugal: o texto das páginas antigas não está guardado, então conferi só títulos e vereditos. Nenhum livro de Portugal foi dado como válido pelo Claude, mas alguns editais portugueses reais, encerrados ou arquivados, podem deixar de entrar. Não fiz: registrar no achado por qual via a página foi aberta (o parecer apontou que falta).

**aprendizado (ciclo dos pilotos e das lições).** Uma primeira lição passa a ser usada sozinha. O site de que o Claude descartou 3 livros ou mais trazidos pelo Espião, sem nenhum aproveitado por motor algum, é aberto por último na missão. Nunca é barrado. Cada lição fica escrita com os livros que a provam, conta os julgamentos seguintes e depois vira permanente ou é arquivada pelo ciclo que já existia. Um só livro aproveitado tira o site da lista na atualização do dia. A missão registra quantas páginas foram para o fim da fila. *Pendente:* As 1.838 lições escritas em texto pelo Claude continuam sem leitura automática (decisão da titular ainda aberta). A lição usada aqui sai dos vereditos, não desses textos. O ganho é pequeno: cada busca traz até 10 páginas para 8 vagas.

**interceptador novo (patrocínio e ESG em Goiás, R66, ainda em teste).** O teste existe e anda, mas a mudança de finalidade AINDA NÃO chegou ao sistema: o Interceptador em uso continua completando livros. Corrigi só os arquivos de estudo, sem ligar nada à produção e sem mudar critério nem parâmetro.
1) Site da empresa certa. Quando não sabia o site, o robô chutava «nome.com.br» e aceitava, e empresas ganhavam o site de outras (Rio Claro Minerals ficou com o da operadora Claro; Safra Forte, com o do Banco Safra). Agora exige na página o CNPJ ou o nome inteiro da empresa. Também passa a tentar o endereço do e-mail que a própria empresa declarou no CNPJ: 1.554 das empresas sem site tinham um e nunca foi tentado.
2) Notícia para a empresa certa. A notícia do «Sicoob Centro-Sul» também valia para a Centro-Oeste; «doação de órgãos», «mais apoio do que precisávamos», «apoio da PRF» e o nome citado só na frase seguinte contavam como patrocínio. Não contam mais.
3) Andamento. 148 empresas já vistas voltavam todo dia e tomavam 37% da rodada. Agora voltam uma vez só, e a rodada divide o que falta pelos dias que restam (ela usava menos de 2 dos 95 minutos).
4) Conferência. Um simples «fale conosco», anotado como genérico, contava como atuação social em 31 empresas; não conta mais.
5) Avisos. A candidata sem razão social leva o nome fantasia e um alerta; a lista do dia para o Chrome traz todos os patrocinadores ativos por conferir; as medidas dizem quantas empresas foram conferidas desde o começo do teste.
6) Notícias. Troquei três endereços fora do ar, e a leitura ficou mais tolerante a feeds malformados. *Pendente:* O QUE FALTA PARA A FASE 2 (só depois de 05/01/2027 e com aviso à titular):
a) Conferir no Chrome os 23 patrocinadores ativos ainda sem conferência (lista em amostra_chrome.json, a partir da próxima rodada).
b) Código que não existe: o piloto dentro do sistema, com voo por empresa; a gravação das empresas novas e do perfil na Biblioteca; o registro das duas oportunidades; o ajuste do Comandante, da Sala, dos números de desempenho e das regras que hoje falam em livro; o contato e os pedidos de patrocínio ligados à candidata; e o aprendizado pela conferência.
c) Onde apareceria: a tela «Empresas» do Farol já existe, com 313 empresas (37 dos 49 ativos já estão lá). Ela lê arquivos de pesquisa, não o que o Interceptador acha; falta essa ligação. A Biblioteca já tem a tabela de oportunidades de empresas, mas sem as duas classes novas. O nome da OSC e do evento patrocinado também não é guardado separado: das 169 notícias únicas, cerca de 88 falam de evento e 46 de entidade.
d) Função antiga: pela R66, o livro com item faltando vai direto ao Claude no Chrome. Hoje ele preenche itens em 88% dos livros a que leva material; ao sair, essa carga cai no Chrome. Sugiro uma semana de medida com o antigo desligado só para parte dos livros.
e) Riscos: a cobertura está em 49,5% do universo e, por ora, 772 sites não contam até serem revistos; 744 empresas (6,4%), entre elas a Ecovias do Araguaia, estão sem razão social, natureza e capital, porque um arquivo da Receita não foi lido na Fase 0, e por isso ficam no fim da fila. O código agora avisa, mas é preciso refazer a Fase 0. O teste no GitHub também não enxerga a Biblioteca, então os incentivos de lá só entraram nas primeiras empresas.

**interceptador atual (completa os livros).** O defeito principal do parecer (não usar o órgão já certificado para reconhecer o site oficial) já estava corrigido no ramo. Acrescentei o que restava de barato: ele passa a registrar quais endereços visitou (até 3, só o endereço), não apenas quantos. *Pendente:* O órgão certificado ainda não é usado para procurar o site no cadastro de empresas nem em outros livros do mesmo órgão. Não mexi: esse órgão às vezes é o do divulgador, e o material entraria sem conferência. A inteligência local lenta (40% do material sem leitura) também não se resolve aqui.

## 3. As páginas que não funcionam

| Situação | Quantas | O que falta |
|---|---|---|
| Dependem do seu computador ou do Claude no Chrome | 46 | O site recusa a nuvem. Leitura pelo Chrome |
| Conferir ao vivo | 38 | Mudei o endereço ou a forma de ler; a prova vem na primeira leitura depois da implantação |
| Certas, só estão vazias | 20 | Nada |
| Corrigidas ou já sãs | 12 | Nada |
| Sem conserto | 7 | Ver abaixo |
| Retiradas por serem repetidas | 4 | Nada |

**Sem conserto:** o site Editais de Cultura saiu do ar (duas páginas); os buscadores Marginalia, Google e Mojeek recusam o robô; cinco endereços de notícias (OVG, FAEG, Catalão, Goiás EC e Anapolina) não existem mais; parte das páginas que o Espião acha não abre; e a lista nacional de incentivadores da Lei Rouanet espera uma decisão sua.

**Falta conferir na internet** que os endereços novos respondem. A lista completa está no fim deste relatório.

## 4. O Interceptador: foi feito?

**Só em parte.** A regra está registrada (R66) e o robô de teste roda todo dia desde 22/12. A troca não aconteceu, e o teste termina em **05/01/2027**.

O robô de teste tinha quatro defeitos, já corrigidos: adivinhava o site da empresa e às vezes pegava o de outra; creditava notícia à empresa errada; revisitava as mesmas 148 empresas todo dia; e contava qualquer «fale conosco» como sinal de ação social.

| Critério para a troca | Mínimo | Hoje |
|---|---|---|
| Empresas que já patrocinam, conferidas no Chrome | 20 | **19** |
| Acerto nessas empresas | 60% | 63% (12 de 19) |
| Acerto em empresas com ESG a construir | 60% | 79% (34 de 43) |
| Dias seguidos à frente do atual | 7 | 10 |

A lista de patrocinadores ativos caiu de 49 para 42: as que saíram estavam lá por erro do robô. As conferências são todas anteriores ao teste; falta conferir empresas que ele indicou. A próxima rodada refaz as visitas antigas, e estes números podem mudar.

**O que falta para trocar:**
1. Conferir no Chrome cerca de 23 patrocinadores ativos.
2. Pôr o robô dentro do sistema, com as empresas gravadas na Biblioteca.
3. Criar os dois tipos de oportunidade: patrocinador ativo e ESG a construir.
4. Ajustar o Comandante e a Sala de controle.
5. Mostrar o resultado no lugar novo do Farol, «Empresas e Entidades».
6. Completar 744 empresas que estão sem razão social.

**Recomendo** prolongar o teste até 31/01/2027 e só trocar depois da conferência no Chrome. O Interceptador atual completa os livros. Se ele sair sem substituto, os livros param de ser completados.

## 5. O mapa do sistema, de novo

Situação da produção em 31/12, às 18h26: **330 arquivos, 287 cumprindo a finalidade, 42 sem a finalidade atingida e 1 em outra situação.**

- **13 têm causa própria, e todos são motores** sem oportunidade nova há 7 a 37 dias: Bússola Social, Diário de Goiânia, Diário de Goiás, GIFE, Bancos Públicos, Fundações e Institutos, Mapas Culturais, ABCR, Observatório do Terceiro Setor, Prosas, Radar de Editais Culturais, Transferegov e Vagas do Terceiro Setor.
- **29 herdaram a cor** porque trabalham com esses motores.
- **Nenhum arquivo falhou como programa.**

**O que esperar depois da implantação.** Não prometo que tudo fique verde. O filtro novo barra ruído, e o ruído às vezes acendia a luz verde. Alguns motores podem ficar em âmbar por mais tempo, e isso será mais verdadeiro. A cor só volta quando chegar oportunidade nova de verdade.

**Robustez do conjunto.** O ponto fraco não está nos arquivos. Está na leitura final pelo Claude no Chrome: cerca de 90 livros por dia, com 386 na fila.

## 6. Teste de resistência

Nada foi implantado. Multipliquei uma cópia dos bancos e medi. **Nenhum outro estado foi ligado.**

### Hoje: ocioso ou no limite?

| Medida (14 dias) | Valor | Leitura |
|---|---|---|
| Processador | 30% em média; 73% nos picos | Folga |
| Memória | 56% em média; 89,5% no pior momento | Folga média, pico alto |
| Tempo ocupado por dia | 20 a 22 horas de passagens | Quase o dia todo |
| Parte da passagem que é coleta | cerca de 13% | O resto é organizar, certificar e publicar |
| Crescimento em dezembro | Biblioteca de 729 para 1.649 MB; Cérebro de 1.426 para 2.059 MB | Rápido |

**Conclusão: a máquina tem folga, a agenda não.** O sistema passa quase o dia todo trabalhando em sequência, com o processador pela metade. Cabe mais trabalho se as etapas ficarem mais curtas, e foi isso que as correções fizeram.

### O Brasil inteiro com a cobertura de Goiás

Simulei os outros 26 estados: banco de 2,4 GB, 95.814 livros.

| Etapa | Hoje, antes | Hoje, agora | 27 estados, antes | 27 estados, agora |
|---|---|---|---|---|
| Unir livros repetidos | 5,9 s | 4,0 s | 88,8 s | 31,9 s |
| Auditar | 5,4 s | 4,9 s | 56,8 s | 50,9 s |
| Planejar | 1,9 s | 1,8 s | 49,1 s | 49,5 s |
| Comandante no Cartório | 7,4 s | 2,3 s | 31,2 s | 13,3 s |
| **As 19 etapas medidas** | **42,5 s** | **30,7 s** | **339 s** | **230 s** |

Os resultados das etapas são os mesmos antes e depois, evento por evento. Só o número sorteado do planejamento muda, como em qualquer rodada.

**O que aguenta**
- **O banco de dados.** Não quebrou nem perdeu registro; as etapas medidas levam menos de 4 minutos.
- **A memória das etapas:** pico de 1,7 GB.

**O que não aguenta**

| Limite | Conta | Situação |
|---|---|---|
| Horas de coleta | cerca de 66 horas de motor por dia; em paralelo, 30 horas | **Não cabe em 24 horas** |
| Tamanho do site | 1.404 MB; o GitHub Pages aceita 1.000 MB | **Não publica** |
| Leitura pelo Claude no Chrome | 90 livros por dia, já com fila | **Para primeiro** |
| Repositório | 3,8 GB hoje, com cerca de 550 gravações por dia | Incha rápido |
| Memória para montar o site | 5 GB | Aperta |

**Quantos estados cabem hoje:** pela agenda, **mais dois ou três**, com pouca folga. Pela fila do Chrome, **nenhum**, enquanto ela não zerar. É uma estimativa: cada estado tem diários e sites próprios, e o tempo real só aparece ligando o primeiro.

**Antes de crescer, nesta ordem:**
1. Zerar a fila do Chrome e medir quantos livros ele lê por dia sem parar.
2. Publicar o site por estado, baixando só o que a pessoa abre.
3. Coletar em várias máquinas ao mesmo tempo, com um só gravador.
4. Tirar o histórico de eventos do repositório principal.
5. Ligar **um** estado de teste por 30 dias, com meta de acerto, antes do segundo.

## 7. O conselho

Sete pareceres simulados, com os perfis que você definiu.

- **Extremamente pessimista (engenharia de confiabilidade):** «Vocês filtram o passado. O próximo edital bom terá um título que ninguém previu.» Exige que o barrado fique visível por 30 dias.
- **Pessimista (engenharia-chefe):** «Noventa e uma páginas ainda dependem de alguém ou de conferência. Sem a primeira leitura ao vivo, conserto de endereço é promessa.»
- **Levemente pessimista (ciência da computação):** «O Chrome é o funil. Coletar mais antes de ler mais só aumenta a fila.»
- **Neutro:** decide abaixo.
- **Levemente otimista (engenharia sênior):** «Barrar tanto ruído sem perder um livro bom do histórico é a melhor notícia do mês.»
- **Otimista (direção de tecnologia):** «O banco aguentou 27 estados numa máquina comum. O caro já está pronto; falta a logística.»
- **Extremamente otimista (engenharia da computação):** «Com o site por estado e a coleta em paralelo, este é o primeiro radar nacional de recursos para associações.»

**Decisão do neutro.** Implantar as correções e não ligar outro estado agora. Parâmetros de qualidade:

| O que vigiar | Limite | Se passar |
|---|---|---|
| Edital bom barrado, na amostra semanal de 50 barrados | 0 | Afrouxar a palavra que barrou |
| Endereços novos que não respondem em 7 dias | até 5 | Voltar ao Chrome |
| Fila do Chrome | cair toda semana | Não acrescentar fonte |
| Duração da passagem, em 95% das vezes | até 18 minutos | Investigar antes de crescer |
| Tamanho do site | até 700 MB | Separar por estado |

## 8. Decisões que preciso de você

1. **Interceptador:** prolongar o teste até 31/01/2027? *Recomendo sim.*
2. **Interceptador:** aceitar as conferências antigas ou refazer com as empresas que o robô indicou? *Recomendo refazer.*
3. **Empresas em recuperação judicial e cooperativas:** entram na busca de patrocínio? *Recomendo cooperativas sim; recuperação judicial não.*
4. **Seleção de espetáculos** (Canto da Primavera, Tenpo), quando o título não cita entidade: hoje é barrada. *Recomendo manter.*
5. **«Prêmio Nacional» de prefeitura de outro estado:** hoje entra. *Recomendo manter, porque pode ser aberto a entidade de Goiás.*
6. **Lista nacional de incentivadores da Lei Rouanet:** ligar traria empresas de todo o país para o cadastro. *Recomendo trazer só as de Goiás.*
7. **CapitaAI:** o plano pago mostra mais dados. *Recomendo decidir depois de 30 dias com o filtro novo.*
8. **Cadastros que só você pode fazer:** Radar de Editais, Utarget, Êxitos e Instituto Terceiro Setor.
9. **Dois cadastros que podem render recurso:** Edital 01/2026 do COMPOR, do Ministério Público de Goiás, e o Banco de Projetos da Corregedoria do Tribunal de Justiça. Confira o prazo de cada um.
10. **Prosas e Bússola Social:** reavaliar em 30 dias e retirar se não renderem? *Recomendo sim.*
11. **Lições antigas:** 1.838 vencem entre 08 e 20/01/2027. *Recomendo guardar só as que viraram regra.*

## 9. Como foi testado

- Cada correção tem teste que falha se o defeito voltar. Nenhuma trava sua foi afrouxada.
- Dois revisores independentes atacaram o resultado em três rodadas. A última achou sete defeitos, um médio e seis pequenos: corrigi cinco e retirei a mudança que causava os outros dois.
- A bateria inteira passou (mais de 3.000 testes), e o portão com uma cópia dos dados reais confirmou as 110 regras de pé, com 947 travas.

## 10. Lista das páginas

### Sem conserto

- **site-editais-de-cultura** · Página de editais (editaisdecultura.com.br): Motor em pausa (R70). Procurei um endereço novo e não achei.
- **site-editais-de-cultura** · Mapa do site (editaisdecultura.com.br): A mesma.
- **empresas-editais-incentivados** · Salic — incentivadores de todo o Brasil: não alterada: ligar traria empresas de todo o país para o cadastro (ver decisões)
- **espiao** · buscador Marginalia: Mantido (regra das rotas que se somam). Passa a ser tentado uma vez a cada 6 horas; antes a resposta «zero» o fazia parecer vivo.
- **espiao** · buscadores Google e Mojeek: Nada a mudar.
- **espiao** · páginas achadas que não abrem (8.219 em dezembro): Ficam fora da memória das recusadas, para serem tentadas de novo.
- **interceptador novo (radar de notícias)** · OVG, Sistema FAEG, Prefeitura de Catalão, Goiás EC, Anapolina: Procurei OVG, FAEG, Catalão e Goiás EC na busca e não achei prova de feed novo; a Anapolina não pesquisei. Mantidos sem mudança.

### Depende do computador da titular ou do Claude no Chrome

- **dou** · alvo f260-captacao-207 (página inicial do DOU): Nenhuma: não é defeito do leitor.
- **do-goias** · DOE — downloads das edições: Mantida; as edições são lidas por outra rota.
- **do-goias** · Diário Oficial do Estado — página da Secretaria-Geral de Governo: Mantida.
- **novo-diarios-municipais-go** · Diário Oficial dos Municípios (FGM) — consulta geral: Mantida. Procurei endereço melhor na internet e não encontrei prova.
- **tcm-go** · TCM-GO — acesso à informação: Mantida.
- **tcm-go** · TCM-GO — portal: Mantida.
- **tcm-go** · TCM-GO — comunicação (notícias e orientações): Mantida.
- **tcm-go** · TCM-GO — instruções e resoluções normativas: Mantida; é a fonte mais ligada à nova finalidade de vigiar norma.
- **tcm-go** · TCM-GO — Escola de Contas: Mantida.
- **prefeituras-50-go** · Anápolis — Subdomínio transparencia: Mantida. As páginas de Acesso à Informação e o mapa do site de Anápolis continuam lidos.
- **prefeituras-50-go** · Luziânia — Convênios concedidos, Emendas estaduais e Emendas municipais (3 fontes): Mantidas até alguém abrir no navegador; se não existirem, podem sair.
- **prefeituras-50-go** · Formosa — Subdomínios transparencia, educacao e biblioteca (3 fontes): Mantidas. O mapa do site e o Acesso à Informação de Formosa cobrem os chamamentos.
- **prefeituras-50-go** · São Luís de Montes Belos — Subdomínio emendas: Mantida.
- **prefeituras-50-go** · Rio Verde — Subdomínio educacao; Trindade — Subdomínio secit; Senador Canedo — Subdomínio selecao; Santa Helena de Goiás — busca por chamamento: Mantidas.
- **prefeituras-50-go** · Luziânia — tabelas de editais e de termos e busca de chamamentos; Rio Verde — biblioteca, leis, esportes e mapa do site: Nada a mudar.
- **prefeituras-50-go** · Mineiros — mapa do site: Mantida e ainda marcada como suspeita, porque nunca trouxe nada.
- **prefeitura-goiania** · SMS Goiânia — editais de chamamento público: Mantida. O mapa do site da Saúde cobre uma parte.
- **alego-pl** · ALEGO — proposições do ano: Mantida como suspeita. As leis estaduais seguem vindo pela Casa Civil.
- **camara-goiania-pl** · Câmara de Goiânia — chamadas públicas e processo legislativo: Nada a mudar.
- **site-transferegov** · Transferegov — consulta de programas, fundo a fundo e portal (3 telas): Mantidas. Os programas vêm pelos dados abertos.
- **plataforma-mapas-culturais** · Mapa Cultura Goiás (instância nova): Mantida.
- **site-licitario** · Licitário — página de editais: Mantida. O Claude já lê essa página na verificação externa.
- **site-licitario** · mapa do site (licitario.com.br): Mantida. Incluir o endereço na lista da ponte é ação da titular.
- **site-agente-cultural** · Agente Cultural — as duas páginas do site: Mantidas, sem mudança.
- **site-conjunta** · As três fontes da Plataforma Conjunta: Mantidas. O Claude já lê a lista completa no navegador, conforme a decisão de 24/12.
- **site-capta** · As três fontes da Capta (publicações, página de editais e mapa do site): Mantidas. O Claude também lê a página de editais.
- **site-editaisculturais-com** · Página de editais: O Claude no Chrome leu em 31/12, sem oportunidade.
- **site-editaisculturais-com** · Editais abertos a OSC (API pública): Coberta pela leitura da página no Chrome.
- **site-i3s** · Página inicial (i3s.org.br): Espera a confirmação da titular no navegador dela.
- **mptgo-destinacao** · MPT — Sistema de Destinações: nenhuma possível daqui; fonte mantida
- **mpu-destinacao** · CNMP — Banco de Projetos: fonte mantida
- **judiciario-tjgo** · TJGO — notícias; Diário da Justiça Eletrônico; editais publicados: fontes mantidas; decisão sobre a leitura pelo Chrome listada
- **judiciario-tjgo** · TRF1 — repositório de portarias (DSpace): fonte mantida
- **novo-bancos-publicos** · Sistema OCB/GO; BNDES — chamadas públicas da área social: fontes mantidas
- **novo-bancos-publicos** · alvo 220 (BNDES Fundo Socioambiental): nenhuma
- **novo-bancos-publicos** · Caixa — patrocínios: nenhuma possível daqui
- **empresas-editais-incentivados** · Portal do Incentivo (duas páginas): fontes mantidas
- **empresas-editais-incentivados** · FIA Municipal (CNM): fonte mantida
- **fundacoes-nacionais** · CESE (editais e mapa); Instituto INAD (duas páginas); CEPF Cerrado; CNBB; Max Fabiani; ChildFund: fontes mantidas
- **novo-fundacoes-institutos** · Alcoa (página); Equatorial Goiás: fontes mantidas; pelos editais que a busca mostrou, a Alcoa só apoia cidades onde atua, nenhuma em Goiás
- **novo-fundacoes-institutos** · Volkswagen (página e mapa); Santander (duas); Novartis; Zurich; Cargill; Shell (página e mapa): fontes mantidas
- **novo-internacional** · Alemanha — projetos de pequeno porte (Rio): fonte mantida; o consulado do Rio atende só RJ, MG e ES
- **novo-internacional** · Inter-American Foundation (duas páginas e mapa); Avina (página e mapa): fontes mantidas
- **novo-internacional** · IberCultura Viva; Ibermúsicas; ACNUR; San Zeno; Marchig: fontes mantidas; «convocatoria» agora é reconhecida quando a página abrir
- **interceptador novo (radar de notícias)** · O Popular, Sebrae Goiás, Vila Nova FC: Mantidos e registrados como recusa; a regra proíbe contornar.
- **interceptador novo (radar de notícias)** · Diário de Goiás, Diário da Manhã, Portal 6: Mantidos; o que abre continua sendo lido.

### Conferir ao vivo

- **dou** · DOU — Leitura do Jornal: Nenhuma: a última leitura, de 31/12, está «lida». A busca por termo é a rota de reserva.
- **dou** · DOU — busca por termo (ontem e hoje, todas as seções e extras): Nenhuma: voltou a ser lida em 31/12. Mantida.
- **dou** · DOU — base de dados mensal (XML, dados abertos): Mantida; sem prova de endereço novo.
- **dou** · DOU — busca avançada: Mantida. É só a página do formulário; os resultados vêm pela busca por termo.
- **dou** · Mapa do site — www.in.gov.br: Mantida.
- **do-goias** · Diário Oficial de Goiás — busca de texto completo: avisos de chamamento público: Quando a resposta vier no formato certo e vazia, não será mais pintada como suspeita. Se vier texto sem nenhum aviso recortado, segue suspeita.
- **novo-diarios-municipais-go** · Mapa do site — www.diarioficialdosmunicipios.com.br: Mantida: não achei prova forte de endereço novo e não retirei fonte.
- **prefeituras-50-go** · Rio Verde — fundo da pessoa idosa (edital): Trocado por www.rioverde.go.gov.br/parcerias-com-oscs/. O edital de 2026 do fundo municipal, localizado na busca, diz que é publicado ali. A fonte ganhou nome novo.
- **prefeituras-50-go** · Piracanjuba — mapa do site: Mantida como suspeita, para continuar à vista. O site oficial e a busca de Piracanjuba também são lidos.
- **camara-goiania-pl** · SUAP da Câmara — projetos de lei de utilidade pública do ano: A leitura passou a aceitar as variações mais prováveis.
- **congresso-nacional** · Mapa do site — www.gov.br: Mantida como suspeita.
- **governo-federal** · Mapa do site — www.gov.br: Mantida: retirar fonte que ainda responde é decisão da titular.
- **plataforma-mapas-culturais** · CultBR Editais — oportunidades da PNAB nacional: Passou a ser lido como consulta, com prazo e dono da oportunidade.
- **plataforma-mapas-culturais** · Mapas Culturais SaaS — instâncias da plataforma: Mantida; os botões de filtro deixam de virar livro.
- **site-prosas** · Lista pública de editais (prosas.com.br/selecao/widgets/listagem-editais): Mantida, porque uma trava exige essa fonte. A central nova entrou como principal.
- **site-prosas** · prosas.com.br/editais, a de prêmios, produtos.prosas.com.br/editais e o alvo f260-captacao-218: Mantidas por serem lidas todo dia. A lista passa a vir da central nova.
- **site-prosas** · Página da Fundação Palmares no Prosas: Passa a aceitar esses links e será relida uma vez.
- **mptgo-destinacao** · MPT-GO (PRT 18ª Região) — editais de destinação: a sessão já estava corrigida no ramo; incluí os campos de ordenação e o número do edital na identidade
- **mpgo-destinacao** · MP-GO — notícias: nenhuma troca; o endereço voltou a responder
- **mpu-destinacao** · MPF em Goiás — notícias e bens para doação: trocada a região lida para #content, provada nas páginas guardadas
- **judiciario-tjgo** · Mapa do site — www.tjgo.jus.br/templates/tjgo: nenhuma; não foi possível saber daqui se o arquivo ainda tem endereços
- **judiciario-tjgo** · buscas abertas (duas): filtro de endereços limpo; nada a trocar
- **novo-bancos-publicos** · Mapa do site — www.caixa.gov.br:80: filtro corrigido; endereço mantido, por falta de prova de outro
- **empresas-editais-incentivados** · Mapa do site — www.gov.br: nenhuma
- **fundacoes-nacionais** · busca aberta: chamada pública projetos sociais: nenhuma
- **novo-fundacoes-institutos** · buscas abertas (duas): filtro limpo de páginas que só listam editais
- **novo-internacional** · Alemanha — projetos de pequeno porte (Recife): endereço trocado; se for bloqueio, a falha continua
- **novo-internacional** · ONU Mulheres Brasil: não trocada: a busca mostra notícias em outros endereços, mas não prova uma página de lista
- **novo-internacional** · UEFA Foundation for Children: trocada para a página inicial, e exceção no filtro
- **novo-internacional** · alvo 253 (Microsoft): trocado pela página de apoio a entidades, que aparece na busca no próprio site; material da empresa diz que ela não aceita pedido espontâneo de doação
- **espiao** · buscador DuckDuckGo: Mantido, com a mesma tentativa a cada 6 horas.
- **espiao** · buscador Brave: Já estava corrigido no ramo; conferi no código e não mexi.
- **interceptador novo (radar de notícias)** · O Hoje (ohoje.com.br): Troquei para ohoje.com/feed/. O feed ainda não foi aberto.
- **interceptador novo (radar de notícias)** · Goiás Agora (goiasagora.go.gov.br): Troquei para goias.gov.br/feed/, onde também saem notícias da OVG. O feed ainda não foi aberto.
- **interceptador novo (radar de notícias)** · Sistema FIEG (sistemafieg.org.br): Troquei para fieg.com.br/feed/. Não provei que esse site tem feed.
- **interceptador novo (radar de notícias)** · Jornal Opção, Mais Goiás, Curta Mais, ACIEG, Prefeitura de Aparecida, Atlético Goianiense: O leitor agora aceita os dois defeitos comuns de feed; se ainda vier zero, o registro mostra o começo da resposta.
- **interceptador novo (radar de notícias)** · GDELT (base aberta de notícias): O registro passa a guardar o aviso que o GDELT devolve.
- **interceptador novo (radar de notícias)** · Fecomércio GO e Federação Goiana de Futebol: Mantidos; não pesquisei endereço novo.

### Corrigida

- **do-goias** · Mapa do site — goias.gov.br/governo: Continua lida todo dia, agora só com chamamento, edital ou inscrição dos últimos seis meses.
- **novo-diarios-municipais-go** · Querido Diário — busca por termo em todos os municípios goianos cobertos: Refeita: pede Goiânia e Aparecida de Goiânia, os dois municípios goianos cobertos, e recorta os atos dos últimos 10 dias. A primeira leitura precisa ser conferida, porque o site não abre daqui.
- **tce-go** · TCE-GO — prestação de contas: Já tinha sido trocada em 23/12 pela página de publicações oficiais; o erro é registro antigo.
- **site-transferegov** · Transferegov — programas (dados abertos): Nada a mudar.
- **site-transferegov** · Transferegov — download de dados abertos: Ganhou um filtro que só deixa passar edital, chamamento, seleção ou programa aberto.
- **site-agente-cultural** · Agente Cultural — consulta de editais abertos: A resposta certa e vazia agora aparece como vazia. A resposta de erro continua sendo falha.
- **site-escola-aberta-3setor** · Mapa do site (escolaaberta3setor.org.br): Nenhuma nova: em 31/12 leu normalmente. O erro mostrado é o último registrado.
- **gife** · Mapa do site (paineldetransparencia.gife.org.br): Nenhuma nova: em 31/12 leu normalmente.
- **site-abcr** · Mapa do site (captadores.org.br): Em 31/12 leu normalmente. Agora só entram os endereços de /editais/.
- **site-abcr** · Publicações (API do WordPress): Nenhuma: em 31/12 leu normalmente.
- **bussola-social** · Bússola Editais (bussolasocial.com.br/bussola-editais): Mantida. Entraram o blog e as listas da Petrobras e da Takeda, a conferir ao vivo.
- **fundacoes-nacionais** · Sicredi Cerrado GO; Sicredi Planalto Central; Fundação Abrinq: exceção no filtro de notícias, com teste

### Retirada (redundante)

- **site-radar-editais-culturais** · publicações (API do WordPress) e mapa do site: Nada a fazer no motor. A lista principal da página é lida normalmente.
- **site-i3s** · Página de editais (i3s.org.br/edital/): Já tinha sido retirada em 24/12; os editais aparecem na página inicial, que segue lida.
- **empresas-editais-incentivados** · Mapa do site — portaldoincentivo.com.br: já tinha saído da configuração em 23/12; é só histórico
- **fundacoes-nacionais** · Mapa do site — institutoinad.org.br: já tinha sido trocado em 27/12; é só histórico

### Vazia legitima

- **do-goias** · Diário Oficial de Goiás — edições de hoje: A consulta que respondeu sem publicação passa a aparecer como «lida, sem publicação». A resposta em formato desconhecido continua suspeita.
- **do-goias** · Diário Oficial do Estado — as matérias do Ministério Público, da destinação e do TAC: Edição lida sem matéria do assunto passa a aparecer como «lida, sem publicação».
- **do-goias** · Diário Oficial do Estado — os atos legislativos do terceiro setor: Mesma correção.
- **do-goiania** · Querido Diário — Goiânia pelo código do município (5208707), últimos 3 dias: Mantida; não é mais pintada como suspeita. A lista oficial da Prefeitura cobre as edições.
- **do-goiania** · Querido Diário — Goiânia: os atos do terceiro setor: Mesma correção.
- **do-goiania** · Querido Diário — Goiânia: utilidade pública e Jardim América: Mesma correção.
- **novo-diarios-municipais-go** · Querido Diário — Aparecida de Goiânia (5201405), últimos 3 dias: O município agora fica no ato, e a consulta vazia não é mais suspeita.
- **prefeituras-50-go** · Buscas de publicações vazias: Caldas Novas (2), Inhumas (2), Cidade Ocidental, Cristalina, Goianésia, Itumbiara, Jaraguá, Jataí e Quirinópolis: Agora aparece como vazia, com a consulta respondida.
- **prefeituras-50-go** · Busca aberta: chamamento público organizações da sociedade civil Goiás: Deixa de aparecer como suspeita.
- **congresso-nacional** · Câmara dos Deputados — proposições (4 buscas): Agora aparece como vazia, e não como suspeita.
- **site-capitaai** · CapitaAI — quem ganhou (projetos aprovados): Mantida.
- **editais-do-brasil** · Editais do Brasil — categoria Cultura: Mantida.
- **judiciario-tjgo** · TJ-GO — notícias (RSS); Transparência — arrecadação; Corregedoria — SIPEC: nenhuma
- **novo-bancos-publicos** · GoiásFomento (página e mapa); Caixa pela Bússola; Sesc Goiás (três páginas): nenhuma
- **empresas-editais-incentivados** · Incentiva Goiás; Goyazes (portal, empresas e mapa): nenhuma
- **fundacoes-nacionais** · Abong (mapa); Fundo Ecos (página e mapa): nenhuma
- **novo-fundacoes-institutos** · Mapa da Alcoa; Fundação Banco do Brasil (página e mapa); alvo 232 (Neoenergia): nenhuma
- **novo-internacional** · alvo 255 (Climate Justice Resilience Fund); mapa brasil.diplo.de; Action for Democracy (página e mapa): nenhuma
- **espiao** · SearXNG e Yahoo respondendo zero em parte das buscas: Nada a mudar.
- **interceptador novo (radar de notícias)** · Google Notícias: Nada a mudar.

