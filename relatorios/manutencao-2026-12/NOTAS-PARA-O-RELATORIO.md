# Notas para o relatório à parte

Rascunho de trabalho (25/12/2026). Os números são da cópia viva de 24/12, 17:05 UTC; medir de novo antes de escrever o relatório.
Os achados completos, com arquivo e linha, estão em `material.tar.xz: achados/`.

## A. Decisões que dependem da titular
1. **Catálogo dentro de outros livros:** 89 das 256 oportunidades do catálogo estão dentro de outros livros. (A) deixar; (B, recomendada)
   separar as de programas diferentes (136, 134, 137, 182, 072 e 200 do 045; 176; 025; 012; 186 e 187 do 166; 191…) e manter juntas as
   que usam a mesma rota legal; (C) separar todas. Duas do catálogo já não se reúnem sozinhas.
2. **R27 × R39:** o livro sem dados que nunca foi ao Claude pode ser excluído pela regra automática (R27) ou só o Claude tira (R39)?
   Desde 02/11: 771 na análise externa, 375 na preparação, 162 no arquivo.
3. **Texto das páginas (R35):** parou de sair do banco em 23/11 (cerca de 9.500 documentos, 870 de 1.498 MB, 36 MB por dia). (A) volta
   a sair 2 horas depois de lido, só o que ninguém mais lê; (B) tudo, depois que o Farol guardar os critérios; (C) deixar: dobra em
   seis semanas.
4. **Alarme de carga (R64 × R59):** 2.270 dos 2.299 alarmes de 01 a 24/12 são de carga. (A) deixar; (B, recomendada) carga na lista
   com a cor de operação e fora da conta, e motor adiado por mais de 6 horas conta como falha; (C) mostrador próprio.
5. **Credenciamento de catadores de outros estados:** 14 órgãos (DPE-PR, CPTM, TST, TJTO, TJAL, TRT4, TRT16, TRE-RN, MP-PR…) tirados
   pelo defeito antigo do portão, abertos até 2027–2035: Farol, arquivo ou fora?
6. **Consultas fracas do Espião (R47):** 16 modelos de consulta. (A) deixar; (B, recomendada) a régua da R47 no modelo da consulta:
   9 modelos, 948 missões, +33 livros vivos; (C) 19 modelos; (D) 31.
7. **Recompensa do Espião (R48, item 3):** pela família (11% de êxito) ou só pela missão exata (6%)?
8. **Lições do Chrome (R24):** 1.838 lições de 10 a 22/12 que nada lê e que vencem de 08 a 20/01/2027. (A, recomendada) lista de
   trabalho por motor; (B) deixar vencer; (C) acabar com o aprendizado temporário.
9. **Achados que só existem no banco da produção (R62 × R09):** 461 dos pilotos, de 23 a 26/11; numa reconstrução, 62 livros perdem
   todos. (A) exportar uma vez; (B) deixar.
10. **O que é escrito e nunca lido (R19):** tabelas recibo (103 MB), plano, acionamento, rotulo, modulo, workflow, cobertura_dia,
    storage, aprofundamento, expurgo_externo; cinco visões; 13 bibliotecas (282 MB); chaves de configuração sem leitor.
11. **As vagas da IA (R24):** o Interceptador pede as vagas 2 e 3 de um servidor com 0 a 2. (A) 4 vagas; (B) só a 2; (C) deixar.
12. **Memória da etapa concluída (R24):** 67% da busca na memória é «etapa concluída»; sem ela, 163 → 80 MB.
13. **Endereços sem mapa nem feed (R49):** 173 domínios, cerca de 27 minutos por dia para nada. (A) conferir uma vez por semana se
    ganharam mapa; (B) deixar.
14. **O formulário que só um degrau envia (R33):** registrar a exceção técnica à regra do degrau aprendido.
15. **Prefeitura do interior de outro estado que o Claude mandou arquivar:** a decisão de 04/11 guardava; a R52 (10/11) manda sair. O
    sistema segue a R52. Confirmar e registrar.
16. **O Farol e a regra do lugar:** a R27 diz que o Farol nunca é tocado, a R30 diz que a regra vale para ele, a R52 deixa o Farol
    fora da revisão. O sistema segue a R30. Alinhar os textos.
17. **Página de resultado com selo no arquivo:** 12 livros saíram da produção em 24/12. Fica no arquivo ou sai?
18. **Mecanismos permanentes sem edital aberto no Farol** (13 e a captacao-177): com só a página do órgão, vão ao Farol?
19. **Dispensa de Esfera e de Órgão:** 176 dispensas antigas; 4 livros do Farol são ouro só por elas. Perdem o ouro?
20. **R27 × prazo da fonte e prazo certificado:** o livro com o prazo certificado, ou com a fonte dizendo que está aberto, tem «dados
    para o selo» (já feito assim). Confirmar.
21. **Livros do Farol a conferir:** UPA Guanabara (contrato com organização social); L-d8eb38c5ccea9088 e L-e1ba224ea72e45da (páginas
    de listagem de blog); L-6d1efa554b4dbf5b (só ICT do Paraná); L-a3a16700f2c8294b e L-cfeafb190cee8347 (fora da geografia);
    op-7d7c4125dcc0 (PNAB Jataí com itens de outros assuntos); os dois pares repetidos (Data Privacy Brasil e Neoenergia).
22. **Portão das regras quebrado:** deve parar o ciclo ou só avisar?
23. **NUC-9 (depois de 05/01/2027):** a otimização semanal da IA está parada desde 24/10.

## B. O que não funciona bem, com o número
- 5 motores de busca sem nenhuma oportunidade real em 30 dias: Bancos Públicos, Transferegov, Bússola Social, Mapa das OSC, Prosas.
- 612 das 706 fontes das prefeituras nunca trouxeram nada, e 450 nunca mudam. A R49 e a R50 as mantêm.
- A varredura direta das empresas do cadastro (R55) tem 0 missões em 47.052: nunca rodou.
- Certidões automáticas pela primeira palavra da página, contra a leitura do Claude (certas/erradas): Área 38/30, Esfera 57/29,
  Modalidade 49/21, Território 40/23, Valor 36/5, Resultado 8/12.
- 26% dos pedidos à IA estouravam os 150 segundos. A Sala passa a mostrar cerca de 117 por dia, em vez de 9: nada piorou, a conta
  é que estava errada.
- Fila de documentos do Claude: só 3 a 5% dos documentos com sinal são oportunidade.
- Sete definições de «contínuo» no código, contra a R46.
- 36 fontes mortas na triagem; cerca de metade já saiu da configuração.
- As leis res-cnas-14-2014 e res-cnas-182-2025 nunca foram conferidas desde 22/10.
- O histórico tem 1,39 GB, e a cópia dos livros está em 96 MB, perto do limite de 95 MB por arquivo.

## C. Oportunidades abertas que o sistema perdia (conferir as datas antes de citar)
Goiás: Alto Horizonte 001/2026 (até 20/01/2027); Formosa, credenciamento de OSC na saúde (contínuo); Goiânia, Central de Libras
002/2026 (até 13/01/2027) e idosos 001/2026 (até 15/01/2027); Cristalina 001/2026 (catadores); cadastro permanente do MP-GO/COMPOR.
Nacionais: patrocínio permanente do BNDES (op-819a3a56e365); Labora 2027 (já no Farol); Ambev 2027 (já no Farol, L-e07be56f48ae2056);
PCA 2027 (até 31/03/2027); doação de mercadorias da Receita Federal; Computadores para Inclusão; Biblioteca Comunitária é Cultura Viva.
Outros estados: Sergipe 005/2026 (até 30/12/2026); Secult-ES 05/2026 (até 15/02/2027).
PSA Cerrado em Pé (Semad-GO, 01/12/2026 a 31/03/2027): é para donos de imóvel rural.

## D. Correções do que já foi dito à titular
- «67 editais reais recusados em dois meses» estava inflado: eram quatro programas reais.
- A Ambev 2027 não estava perdida: há outro livro dela no Farol. A Finep dos catadores o Claude leu e arquivou (só empresas).
- O CMDCA 01/2026 não vai ao Farol: é de São José dos Campos, com o prazo do edital de outra cidade.
- São 490, e não 493, os livros excluídos com o prazo comprovado.
- «Validação manual» mostra 65, e não 1.113.

## E. O que muda na primeira passagem da produção (medir de novo com o código final)
Cerca de 485 livros voltam da exclusão, quase todos para o arquivo, com o selo; 197 uniões; 143 saem do arquivo para o descarte;
o Farol passa de 155 para cerca de 177; 63 livros do Farol passam de prata para ouro; 685 do arquivo ganham ou sobem o selo.
