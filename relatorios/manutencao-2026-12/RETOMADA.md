# Retomada da revisão do Eldorado

Suspensa em 25/12/2026, a pedido da titular. Volta na quinta-feira, 31/12/2026, às 08:00 (horário de Brasília).
Esta pasta é provisória: serve para o trabalho não se perder com a máquina da nuvem. Sai do ramo quando a revisão terminar.

## O pedido da titular
Revisão completa (arquitetura, funções, finalidades), com as melhorias feitas; os motores de busca que não funcionam ou trazem ruído,
com as melhorias; e um relatório à parte do que não funciona bem ou é desnecessário e do que pode ser feito.
Nada vai para a produção (`main`) sem a autorização dela.

## O que há aqui
- `consertos/`: consertos prontos, com a trava de cada um, ainda não aplicados no ramo. São `git format-patch`; a base é o commit
  indicado em «Onde parou». Aplicar com `git am -3` ou `git apply -3`, uma área por vez, com os testes.
- `material.tar.xz`: os roteiros de medida, as listas de testes e de defeitos plantados, os achados das equipes, os vereditos dos
  conferentes e as medidas usadas no relatório. Sem banco e sem texto de site.

## Onde parou
Primeira guarda, feita em 25/12/2026 às 08:55, enquanto o fechamento continua.
- O ramo `claude/trusting-maxwell-075qyx` está no commit `e60c8dbe9e`, com a bateria inteira aprovada.
- `consertos/minha.patch` (três commits, base `e60c8dbe9e`) e `minha-sem-commit.patch` (por cima deles): a segunda leva de defeitos
  pequenos, o encerramento e a volta dos livros, e as uniões até o passo B, ainda sem as travas do passo B.
- `consertos/telas.patch` e `nucleo.patch`: base no segundo commit de `minha.patch`. `fila.patch` e `prazo.patch`: base no terceiro.

## O que falta, na ordem
1. **Separação dos livros unidos por engano** (`separar_os_da_mesma_edicao`, em `cartorio/identidade.py`): a UPA Guanabara
   (L-8183db260095f473) guarda os dados do edital dos idosos (L-5560743c78cb29e1) e da Central de Libras (L-9cf596f17e1e945e);
   Sergipe 005/2026 (L-fa1ecd6d56a1a4bc) está dentro do 002/2026; SECULT-ES 05/2026 (L-289bfeed17dbe819) está dentro do 02/2026.
   Regra: separa quando a união foi «o mesmo documento oficial» de uma edição do Diário, ou quando os dois têm número de edital e
   os números não se cruzam; contesta as cópias «(da união com o livro X)»; as certidões próprias do que fica voltam a contar; os
   dois livros não são auditados na mesma passagem; uma vez só. O modelo testado está em
   `material.tar.xz: revisao3/revisao3/chegada/correcoes_propostas.patch` e `revisao3/revisao3/unioes/conf/patch_todos.diff`.
   Trava intocável: `test_o_edital_engolido_pela_edicao_do_diario_volta_a_ser_livro`.
2. **Integrar os consertos prontos** de `consertos/`: telas (TEL-1 a TEL-8) e núcleo (NUC3-1 a NUC3-6 e N4), lendo cada um antes;
   depois o que as equipes da fila do Claude e do leitor de prazos já fecharam.
3. **Terminar a fila do Claude** (FILA-1 a FILA-8) e **o leitor de prazos** (P1 a P7, os quatro novos, Rouanet, N3): os achados e os
   vereditos estão em `material.tar.xz: achados/achados_fila.txt`, `vereditos_fila.txt`, `achados_prazo.txt`, `vereditos_prazo.txt`.
4. **CHE-3, segunda parte:** L-ae38ecab3c6438dd (CMDCA de São José dos Campos) não pode entrar no Farol com o prazo de outra cidade.
5. **Arquivo de eventos da manutenção:** recuperar os 3 livros do ENC-3 (L-7425d2190da9795f, op-debd61efb3d2, L-41466d47b8af0221) e os
   cerca de 20 editais reais do ENC-6 (a lista está no fim desta nota), conferindo antes se já há livro vivo do mesmo edital
   (`h76_a2_equivalentes.py`); gerar de novo os arquivos que dependem da cópia viva (`gera_26.py`, `gera_30.py`).
6. **Última conferência independente** do código integrado, uma pessoa por área.
7. **Juntar o `main`** (R78, R79, R80 e o que entrou depois), refazer o inventário, subir `VERSAO_DO_PRAZO` para a hora do último
   commit que muda a leitura (nunca no futuro).
8. **Ensaio com os dados reais** (`ensaio_ordem.py`, na ordem de `workflows/passagem.toml`) contra a produção de agora, o ensaio do
   site e a observação das telas; bateria inteira, também com o relógio 45 dias à frente; o portão das regras com os bancos reais.
9. **O relatório à parte**, com o conselho de sete opiniões, a tabela dos motores e as decisões da titular; e a pergunta sobre levar o
   ramo à produção.

## Como refazer o ambiente
A pasta temporária da sessão pode não existir mais. `S` é a pasta temporária da sessão nova.
1. `python3.12 -m venv $S/venv` e `pip install -r requisitos.txt` (do material: as versões que eu usei), depois `pip install --no-deps -e .`.
2. Extrair o material: `tar xJf relatorios/manutencao-2026-12/material.tar.xz -C <pasta vazia>`; os roteiros usam o caminho antigo da
   pasta temporária: trocar por `S`.
3. Cópia viva dos bancos: `sincronizar.sh bancos` (do material) sobre o `main` de agora; `preparar.sh` da skill de manutenção faz o mesmo.
4. Testar e enviar: `testa_envia.sh "<testes>" 4` (bateria inteira numa cópia, em quatro partes; só envia se tudo passar).

## Livros do ENC-6 a recuperar para o arquivo, com o selo (editais reais que saíram por falta do selo)
Goiás: L-a0c17715cd8b4aef, L-a4301f3a02febe10, L-e29c219c8a763652, L-73e88ba0a7d63317, L-778340d3016179d6.
Outros: L-1c7324ce48e25571, L-20188d6fcf10a32a, L-2b993a0d548603d8, L-37d69289db14be01, L-59ac19abbe98cca5, L-61ed1d63a0c5698d,
L-62230a9e8a338416, L-a1de841728d86751, L-cdd07c190bc4e9ce, L-a7ac9583306138a8, L-c1f3d76d61bf47ae, L-d3d3398bf09e0bb5,
L-de54992c055d7df1, L-f82c8fb925ed7275, L-fe7476b3b6af17e9.
A conferir antes: L-92f9fa0c4aea3b3f, L-82016d4f25d4dbda, L-d9dc9326bd54e791, L-f87b9b5343677682.
Ficam fora: L-b46508a7eb384ff9 (interior de outro estado, R52) e os demais dos 79 (notícias e páginas de listagem).
