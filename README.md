# Eldorado

Plataforma modular de busca de dados na internet. A missão atual é encontrar **oportunidades de recursos para organizações da sociedade civil**: cada oportunidade vira um **livro**, com os dados validados no documento oficial, a história de como foi encontrada e a previsão da próxima edição.

## As três partes

| Parte | O que é | Natureza |
| --- | --- | --- |
| **Base** (`eldorado/base`) | O Cérebro (Regência, Pertinência e aprendizado), o Cartório, as etapas, a missão, a análise e o painel | Fixa |
| **Motores** (`eldorado/motores`) | Os 59 motores de canal, os 2 pilotos e as ferramentas de acesso, leitura e descoberta | Modular |
| **Banco de dados** (`eldorado/banco`) | A Biblioteca, o Especial (empresas) e o banco do Cérebro, em SQLite | Modular |

A mecânica é única: a Regência planeja e aciona; cada módulo **só grava eventos**; o **gravador único** aplica os eventos aos bancos; a Pertinência mede e o Cérebro aprende; o painel mostra as visões geradas dos bancos. Nada se apaga nem se sobrescreve, e nenhum PDF ou imagem fica dentro do sistema (os originais vão ao Drive; o banco guarda o texto literal comprimido).

## Como está em funcionamento

| Parte | Situação (22/12/2026) |
| --- | --- |
| O ciclo permanente (`.github/workflows/eldorado.yml`) | roda sem parar, em blocos; cada passagem percorre os 40 passos de `workflows/passagem.toml` |
| Os motores | 59 regulares e 2 pilotos, cada um só configuração (`eldorado/motores/canal/config/`) |
| A verificação externa | o Claude no Chrome lê cada livro antes do Farol; só ele dispensa um item ou um livro |
| O Farol de Alexandria (23/12/2026, R68; revisto em 24/12 com cinco simulações de editais reais) | a decisão e o preparo de cada caso (`config/farol.toml`, `eldorado/base/farol/`, `painel/pagina/farol.js`); o perfil da associação fica só no navegador dela |
| O painel | publicado pelo fluxo `painel.yml`; a aba Enquadramento diz quais oportunidades servem à associação |

As regras da titular estão em `config/regras_titular.json`, cada uma com o teste que a defende (`eldorado travas`). Leia
`CLAUDE.md` antes de mudar qualquer parte.

## Comandos

```bash
pip install -e ".[testes,leitura,acesso,descoberta]"   # opcionais: navegador, tor, metabusca, ocr, universal, idioma, leitura_completa

eldorado iniciar                        # cria (ou confere) os três bancos
eldorado executar workflows/passagem.toml    # a passagem completa
eldorado executar workflows/manutencao.toml
eldorado retomar <workflow> <execucao>  # retoma do passo em que parou
eldorado aplicar                        # aplica aos bancos os eventos pendentes (sem duplicar)
eldorado maquina                        # uso da máquina, folga até 85% e tamanho de cada parte
eldorado devidos                        # módulos devidos agora (uma passagem por janela)
eldorado migrar <cópia do Eldorado0> --aprendizado APRENDIZADO-ELDORADO.json   # importa e confere
eldorado pausar | despausar
eldorado trabalhar                      # consumidor da fila, sob o governador
```

Códigos de saída: 0 deu certo · 1 falhou · 75 adiado (sistema pausado ou sem folga na máquina).

## Testes

```bash
pytest
```

O fluxo **Qualidade** (`.github/workflows/qualidade.yml`) roda o verificador e a bateria inteira a cada gravação.

## Documentação

- `config/regras_titular.json`: as regras da titular, com a data, o motivo, onde são cumpridas e as travas
- `MAPA-DO-SISTEMA.md`: cada arquivo, a finalidade, quem o usa e os testes (gerado por `eldorado inventario`)
- `estudos/`: os estudos e planos que apoiaram as decisões

## Licença

AGPL-3.0-or-later. Uso aberto; quem modificar e oferecer o sistema deve abrir o código.
