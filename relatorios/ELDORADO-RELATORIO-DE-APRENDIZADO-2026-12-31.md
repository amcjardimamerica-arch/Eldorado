# Eldorado: relatório de aprendizado

**Data:** 31/12/2026 · Complementa o relatório de correções da mesma data. Aqui está o que o sistema deve aprender e medir daqui para a frente.

## 1. Parâmetros propostos (dependem da sua decisão)

| O quê | Hoje | Proposta | Como saber se funcionou |
|---|---|---|---|
| Alarme de carga na Sala | conta como alarme | cor de operação; falha só com motor adiado mais de 6 horas | alarmes por dia caem de cerca de 96 para menos de 5 |
| Modelos de consulta do Espião | 9 que nunca acertaram continuam em uso | trocar os 9 | livros novos por missão sobem |
| Endereços sem mapa do site | 173 conferidos todo dia | uma vez por semana | 27 minutos por dia livres |
| Etapas concluídas na memória de busca | indexadas | fora do índice | índice cai de 400 MB (163 com o ramo) para 80 MB |
| Texto das páginas lidas | fica no banco | sai 2 horas depois, se ninguém mais o lê | o crescimento diário do banco cai para uma fração do atual (19 MB por dia na última semana) |

## 2. Por motor

**O que se perdia e por quê**

| Causa | Onde aconteceu | Situação |
|---|---|---|
| Fonte morta ou formulário mudado | MPT-GO | corrigido no ramo; falta conferir ao vivo |
| Página que abre vazia e conta como «sem mudança» | 22 fontes e 3 alvos | corrigido |
| Edição que não abre e conta como lida | Diário Oficial da União, Diários Municipais | corrigido |
| Busca mal montada | Diário Oficial de Goiás («{termo}»), 25 prefeituras | corrigido |
| Motor cortado pelo tempo perde o que achou | Prefeituras de Goiás | corrigido |
| Página boa recusada pela palavra «captcha» | 22 fontes | corrigido |
| Edital barrado na porta por engano | 14 credenciamentos de catadores | espera a sua decisão |

**O ruído que entrava**

| Tipo | Motores | Situação |
|---|---|---|
| Extrato, resultado ou termo já firmado | Diários Municipais (35), Diário de Goiânia (17) | barrado pelo começo do ato |
| Credenciamento de prestador e compra pública | Diários Municipais (48), TJ-GO (9) | barrado |
| Link genérico do portal | TJ-GO (25) | em parte |
| Edição de ano anterior | MPF e MPU (11), Internacionais (10) | em parte |
| Concurso, portaria, nomeação ou notícia no lugar de edital | Diário Oficial da União (13), Governo de Goiás (9) | em parte |

**Próximo passo que mais rende:** dividir a leitura do AltEditais. É o motor que mais traz livros aproveitados, e precisa de até três tentativas de 20 minutos para terminar as duas fontes.

## 3. Espião e Interceptador
- A nota do Espião estava errada: mostrava 99,9% de acerto, e o real é 11%. O sistema aprendia que quase toda missão era boa.
- A autorização dos voos do Interceptador mostrava 95% de acerto, e o real é 27%.
- O Espião gastava 53% das vagas em pistas recusadas sem leitura. Agora só gasta com página aberta.
- O extrator do Interceptador (outra ferramenta, diferente da do Cartório) errava 3 em cada 4 respostas de área, esfera e modalidade. Agora essas três perguntas vão para a IA. O extrator fica com datas, valor, anexos, objeto, requisitos, órgão e lugar.

## 4. Leitura de editais: o que aprendemos
1. **A data só vale com a etapa ao lado.** Procurar «inscrição» e pegar a próxima data deixava de achar o prazo certo em um de cada três editais.
2. **Data sem ano toma o ano de quando foi lida,** e não o de hoje.
3. **Prorrogação de outra edição** engana o leitor: só vale se for posterior ao prazo lido.
4. **Cidade citada não é cidade do edital.** Só conta quem publica ou onde se pode participar.
5. **Mesmo diário não é mesmo edital.** Uma edição traz vários chamamentos.
6. **Na dúvida, perguntar.** Fechar por engano custa uma oportunidade; perguntar custa uma leitura.

## 5. O que o próprio trabalho de manutenção ensinou
- **Uma trava deve provar o caminho inteiro.** Duas correções minhas passavam no teste e não funcionavam na prática, porque o teste só olhava uma parte. O revisor independente achou uma, e o ensaio com os dados reais achou a outra.
- **O ensaio com o estado real do dia é indispensável.** Os arquivos de recuperação feitos em 24/12 já estavam velhos em 31/12.
- **Duas conversas no mesmo código** gastaram trabalho em dobro.
- **Rotina sugerida:** medir o leitor de prazos uma vez por mês nos 157 editais já provados, e rodar toda semana a bateria com o calendário 45 dias à frente. Ela está pronta no ramo e começa a rodar sozinha quando ele for à produção.
- **Teste com data fixa é bomba-relógio.** O calendário adiantado achou travas deste ramo que, em dez dias, parariam o sistema sem defeito nenhum.
