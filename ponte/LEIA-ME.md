# A ponte Brasil

Alguns portais só abrem para endereço brasileiro: o TJ-GO, o MP-GO, a Câmara e a Prefeitura de Goiânia, as prefeituras de Goiás. O Eldorado roda no
GitHub, fora do Brasil. A ponte é uma página (`ponte.php`) na hospedagem brasileira da titular (a HostGator): ela lê a página pública com o IP
brasileiro e a devolve. Todo o trabalho continua no sistema, e nada depende do computador da titular (R56).

## Quem passa por ela

- **Os domínios de `config/ponte_dominios.txt`** (os que recusam a nuvem) vão direto por ela.
- **Todo motor**, quando os dois degraus da nuvem falham: é o degrau P da escada (`eldorado/motores/acesso/ponte_br.py`).
- **O Espião**, nos sites privados fora da lista: no máximo 300 pedidos a cada 6 horas.

## A lista de domínios

Fora do Espião, a ponte só abre os domínios da lista `DOMINIOS`, dentro do `ponte.php`. A lista é a união de dois arquivos: `config/ponte_dominios.txt`
(os que vão direto por ela) e `config/ponte_base.txt` (os que ela só atende). Para acrescentar um domínio:

1. escreva-o num dos dois arquivos;
2. rode `python scripts/gerar_ponte.py`, que refaz a lista (o fluxo de qualidade confere com `--conferir`);
3. envie o `ponte.php` para `public_html/ponte/`, na hospedagem, mantendo a linha `const CHAVE` do arquivo que já está lá.

Enquanto o terceiro passo não é feito, a ponte recusa o domínio novo («dominio fora da lista da ponte»).

## Instalar do zero

1. Envie `ponte.php` para `public_html/ponte/`.
2. Troque a `CHAVE`, no início do arquivo, por uma frase longa.
3. Crie dois segredos no GitHub (Settings → Secrets and variables → Actions):
   - `ELDORADO_PONTE_URL` = `https://SEU-DOMINIO/ponte/ponte.php`
   - `ELDORADO_PONTE_CHAVE` = a mesma frase da `CHAVE`

Para conferir: `eldorado ponte-br`, ou o fluxo `ponte-teste`, que mostra o que cada site respondeu.

## Segurança

- Não é um proxy aberto: só aceita pedido assinado com a chave, com menos de 5 minutos, e só abre destino público.
- Limites: 120 pedidos por minuto e 16 MB por página. Não guarda nada.
- A chave fica só no `ponte.php` da hospedagem e nos segredos do GitHub: nunca em arquivo do repositório nem no chat.
- Um portal pode recusar também o endereço da hospedagem. Aí a escada segue para os degraus seguintes.
