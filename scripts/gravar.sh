#!/usr/bin/env bash
# Grava o trabalho no repositório: os eventos sempre (texto, pequeno); o banco uma vez por dia, ou quando pedido.
# Uso: scripts/gravar.sh [forcar_banco: true|false]  ou  scripts/gravar.sh buscar (só traz a versão da main)
#
# 29/10/2026 (titular): a gravação SEM CÓPIA DO REPOSITÓRIO. Antes, cada gravação (a cada 5 min) montava uma árvore de
# trabalho separada com o repositório inteiro (mais de 1 GB) e tinha 10 min de prazo: com a máquina ocupada pela IA, não
# cabia mais, e desde 28/10 15:18 nada foi gravado (e a gravação final levava os bancos de ~250 MB, acima do limite de
# 100 MB do GitHub). Agora o commit é montado direto no Git (um índice temporário sobre a versão do repositório, só com
# os arquivos novos): segundos, sem disco. Nenhum arquivo acima de 95 MB vai (o GitHub recusaria a gravação inteira); os
# bancos acima do limite ficam (o ciclo os reconstrói dos eventos ao começar: "eldorado aplicar"). Toda falha vira aviso
# visível (::error::), para nunca mais falhar às cegas.
#
# As regras de antes continuam: só os dados (nunca o código nem as configurações); só o que o ciclo escreveu desde a
# marca .inicio_ciclo; a R09: o arquivo de uma passagem começada e não terminada não é gravado; a R08: as remoções dos
# bancos paralelos.
set -u
RAIZ=$(pwd)
LIMITE=$((95 * 1024 * 1024))
# 24/12/2026: a busca da main, a mesma para a gravação, o pedido de implantação e os vereditos («gravar.sh buscar»). O clone do ciclo tem um
# commit só: sem --depth=1, a entrada de um ramo na main trazia a história inteira (26 mil commits) e o pedido de implantação era visto 10 min
# depois. Uma busca de cada vez: ao mesmo tempo, elas disputam o .git/shallow; e as duas travas que uma busca morta deixa (a dele e a da
# referência da main), com que toda busca seguinte falharia, saem com a vez na mão
buscar_main() {
  local g ponta=""; g=$(git rev-parse --git-common-dir) || return 1
  if grep -qsx "$(git rev-parse HEAD)" "$g/shallow"; then ponta=--depth=1; fi      # o repositório de trabalho, com a história, não é cortado
  flock -o -w 60 "$g/busca.trava" sh -c 'rm -f "$0/shallow.lock" "$0/refs/remotes/origin/main.lock"; exec timeout 60 git fetch -q $1 origin main' "$g" "$ponta"
}
if [ "${1:-}" = "buscar" ]; then buscar_main; exit; fi
git config user.name "Eldorado"
git config user.email "eldorado@users.noreply.github.com"
banco=false
ultimo=$(git log -1 --format=%ct -- dados/ 2>/dev/null || echo 0)
if [ "${1:-false}" = "true" ] || [ $(( $(date +%s) - ${ultimo:-0} )) -gt 72000 ]; then banco=true; fi
avisar() { echo "::error::gravação: $*"; }
# 31/12/2026 (R33, R56): o .gz daqui tem todas as linhas que o repositório guarda no .jsonl? O segundo «ciente» do dia, dado com o ciclo em andamento, não
no_gz() { (set -o pipefail; git cat-file blob ":$1" | awk 'FILENAME != "-" { tem[$0] = 1; next } /[}]$/ && !($0 in tem) { exit 1 }' <(gzip -dc "$RAIZ/$1.gz") -); }
nao_entrou() { perdidos=$((perdidos + 1)); rm -f "$copia" "$faltam" "$fonte"; }

# a lista dos arquivos a gravar (os caminhos relativos à raiz)
# a passagem dividida em partes (o diário abre <execução>-2.jsonl a partir de 60 MB) é vista inteira: todas as partes juntas
# 02/11/2026 (titular: "evento recusado (execucao.passo…)" voltando): a telemetria de uma passagem (operacao/<dia>/<execução>)
# não tem o execucao.iniciada (ele fica no histórico), e o arquivo dela subia antes da execução: o Painel, que remonta o
# Cérebro a partir do repositório, recebia os passos de uma execução que ainda não existia (FOREIGN KEY) e cada um virava
# alarme. Agora o arquivo da telemetria segue o da execução: só sobe quando a execução dele (em qualquer dia) terminou.
completo() { local f="$1"
  if [ "${f#operacao/}" != "$f" ]; then
    local nome; nome=$(basename "${f%.jsonl}"); nome="${nome%-[0-9]*}"
    local evs=(eventos/*/*/*/"$nome".jsonl eventos/*/*/*/"$nome"-[0-9]*.jsonl)
    ! cat "${evs[@]}" 2>/dev/null | grep -q '"execucao.iniciada"' || cat "${evs[@]}" 2>/dev/null | grep -q '"execucao.concluida"'
    return
  fi
  local b="${f%.jsonl}"; b="${b%-[0-9]*}"; local partes=("$b.jsonl" "$b"-[0-9]*.jsonl)
  ! cat "${partes[@]}" 2>/dev/null | grep -q '"execucao.iniciada"' || cat "${partes[@]}" 2>/dev/null | grep -q '"execucao.concluida"'; }
LISTA=$(mktemp)
ANDAMENTO=$(mktemp)
for pasta in eventos operacao verificacao dados/ia backups painel_vivo dados/ponte/pedidos relatorios/espiao relatorios/aprendizado correcoes; do   # 25/11 (N-02): a tradução das certidões   # 14/11: os pedidos ao computador local chegam ao repositório   # backups: a cópia dos livros; operacao: a telemetria (30 dias); painel_vivo: a Sala medida pela produção (R53)
  [ -d "$RAIZ/$pasta" ] || continue
  if [ -f "$RAIZ/.inicio_ciclo" ]; then
    find "$pasta" -type f -newer .inicio_ciclo
  else
    find "$pasta" -type f
  fi
done | while read -r f; do
  if { [ "${f#eventos/}" != "$f" ] || [ "${f#operacao/}" != "$f" ]; } && [ "${f%.gz}" = "$f" ] && ! completo "$f"; then echo "em andamento (não gravado): $f" >&2; echo "$f" >> "$ANDAMENTO"; continue; fi
  echo "$f"
done > "$LISTA"
# 22/12/2026 (R09, a passagem cortada): o veredito que uma passagem AINDA EM ANDAMENTO importou (movido para importados/
# depois do começo dela) não entra em importados/ nem sai da caixa no repositório antes de a passagem terminar. Cortada pela
# implantação, os eventos dela não são gravados; sem isto, o veredito ia para importados/ no repositório e nunca mais era
# lido (os 5 livros do Farol de 22/12: o veredito.gravado e a passagem ao arquivo se perderam). O começo da passagem é o
# instante no nome do arquivo de eventos (o id da execução: nanossegundos desde 1970).
desde_andamento=""
while read -r f; do
  [ "${f#eventos/}" != "$f" ] || continue
  n=$(basename "$f"); n="${n%%-*}"; n="${n%.jsonl}"
  case "$n" in [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]*) s=$((10#${n:0:${#n}-9})) ;; *) continue ;; esac
  { [ -z "$desde_andamento" ] || [ "$s" -lt "$desde_andamento" ]; } && desde_andamento=$s
done < "$ANDAMENTO"
rm -f "$ANDAMENTO"
adiado() { [ -n "$desde_andamento" ] && [ -e "$1" ] && [ "$(stat -c %Y "$1")" -ge "$desde_andamento" ]; }
if [ -n "$desde_andamento" ]; then
  while read -r f; do
    case "$f" in verificacao/vereditos/importados/*|verificacao/expurgo/vereditos/importados/*)
      if adiado "$f"; then echo "veredito da passagem em andamento (não gravado): $f" >&2; continue; fi ;;
    esac
    echo "$f"
  done < "$LISTA" > "$LISTA.r09" && mv "$LISTA.r09" "$LISTA"
fi
if [ "$banco" = "true" ]; then
  for f in dados/biblioteca.db dados/cerebro.db; do [ -f "$f" ] && echo "$f" >> "$LISTA"; done
fi

for i in 1 2 3 4; do
  if ! saida=$(buscar_main 2>&1); then avisar "a busca da versão do repositório falhou (${saida:-sem resposta em 60 s})"; sleep $((i * 5)); continue; fi
  base=$(git rev-parse origin/main)      # 24/12/2026: era o FETCH_HEAD, que a busca seguinte de outro processo esvazia ao começar
  INDICE=$(mktemp); rm -f "$INDICE"
  export GIT_INDEX_FILE="$INDICE"
  git read-tree "$base" || { avisar "não leu a versão $base"; unset GIT_INDEX_FILE; sleep $((i * 5)); continue; }
  pulados=0; n=0; perdidos=0
  while read -r f; do
    [ -f "$f" ] || continue
    fonte="$f"; copia=""
    # 03/12/2026 (manutenção da Sala, R35): o diário de NOME FIXO (o Espião, o Interceptador, a máquina…) recebe acréscimos
    # de mais de um ciclo no mesmo dia: o bloco novo começa antes de o anterior terminar de gravar, e cada um subia a SUA
    # cópia do arquivo — a última gravação apagava as linhas da outra (5 quedas por dia em cada piloto, 46 mil eventos de
    # 26/11 a 03/12, entre eles os achados que a passagem já tinha decidido: os 5 «evento recusado» vermelhos da Sala). O
    # arquivo de eventos só recebe acréscimos, então a gravação sobe a UNIÃO: as linhas do repositório que faltam aqui,
    # depois as daqui. Nada se perde, e reler nunca duplica (o gravador ignora o evento já aplicado).
    case "$f" in
      eventos/*.jsonl|operacao/*.jsonl)
        # 24/12/2026: os pilotos escrevem enquanto a gravação lê. A última linha pela metade subia para o repositório e, na gravação
        # seguinte, a união a guardava no meio do arquivo: uma linha corrompida, e o ciclo não aplica mais nenhum evento. Agora sobe
        # uma cópia só com as linhas inteiras (a outra vai na próxima), e a metade que já estiver no repositório não volta
        # 25/12/2026 (R33): com o disco cheio, a cópia, a comparação ou a união saíam vazias ou pela metade e subiam assim: as linhas dos outros ciclos
        # saíam do repositório, e a gravação dizia «gravado». O passo que falha é arquivo que não entrou: é dito e fica para a próxima
        copia=$(mktemp); faltam=$(mktemp); fonte="$copia"
        cp "$f" "$copia" && { [ -z "$(tail -c 1 "$copia")" ] || sed -i '$ d' "$copia"; } || { nao_entrou; continue; }
        [ -s "$copia" ] || { rm -f "$copia" "$faltam"; continue; }      # nenhuma linha inteira ainda: subia vazio, por cima do que o repositório já tem
        if remoto=$(git rev-parse -q --verify "$base:$f" 2>/dev/null) && [ "$remoto" != "$(git hash-object "$copia")" ]; then
          (set -o pipefail; git cat-file blob "$remoto" |
            awk 'NR==FNR { if (length($0)) tem[$0] = 1; next } /[}]$/ && !($0 in tem) && !($0 in visto) { visto[$0] = 1; print }' "$copia" - > "$faltam") || { nao_entrou; continue; }
          if [ -s "$faltam" ]; then        # a união, na ordem dos eventos (toda linha começa pelo id, que segue o tempo)
            fonte=$(mktemp)
            LC_ALL=C sort "$faltam" "$copia" > "$fonte" || { nao_entrou; continue; }
            echo "união com o repositório: $f ($(wc -l < "$faltam") linha(s) de outro ciclo preservada(s))"
          fi
        fi
        rm -f "$faltam";;
    esac
    tam=$(stat -c %s "$fonte")
    if [ "$tam" -gt "$LIMITE" ] && [ -n "$copia" ] && [ "$fonte" != "$copia" ]; then   # a união passaria do limite: sobe a daqui, como antes
      avisar "a união com o repositório passaria de 95 MB; gravado só o arquivo deste ciclo: $f"
      rm -f "$fonte"; fonte="$copia"; tam=$(stat -c %s "$copia")
    fi
    if [ "$tam" -gt "$LIMITE" ]; then
      pulados=$((pulados + 1))
      case "$f" in dados/*.db) echo "banco acima de 95 MB não vai ao repositório (o ciclo o reconstrói dos eventos): $f ($((tam / 1048576)) MB)";;
                   *) avisar "arquivo acima de 95 MB não gravado (o GitHub recusaria a gravação inteira): $f ($((tam / 1048576)) MB)";; esac
      [ "$fonte" = "$f" ] || rm -f "$fonte" "$copia"
      continue
    fi
    if blob=$(git hash-object -w "$fonte") && git update-index --add --cacheinfo "100644,$blob,$f"; then n=$((n + 1)); else perdidos=$((perdidos + 1)); fi
    [ "$fonte" = "$f" ] || rm -f "$fonte" "$copia"
  done < "$LISTA"
  # a consolidação dos bancos (R08): os bancos paralelos que não existem mais saem do repositório
  git ls-files dados/motores dados/especial.db 2>/dev/null | while read -r f; do [ -e "$RAIZ/$f" ] || git update-index --force-remove "$f"; done
  # 29/10/2026: o veredito que o ciclo importou e moveu para importados/ sai da pasta de entrada no repositório (senão o
  # ciclo seguinte o importaria de novo, duplicando as certidões)
  # 30/10/2026: o lote que o sistema apagou (as partes que sobraram, os dias anteriores) sai do repositório; só o sistema
  # gera os lotes, então o arquivo ausente no ciclo é um lote apagado
  # 04/11/2026: só os lotes que o ciclo gera (o do dia e as partes); as versões (R41) e os lotes das partes do Chrome ficam
  git ls-files "verificacao/lotes/*.json" 2>/dev/null | grep -v "/versoes/" | grep -v -- "-externa-" | grep -v -- "-completo" | while read -r f; do [ -e "$RAIZ/$f" ] || git update-index --force-remove "$f"; done
  # 25/11/2026 (N-03, autorizado pela titular): a versão do lote que a máquina tirou (vencida há 7 dias ou repetida — a
  # mesma geração gravada de novo) sai do repositório; a de veredito ainda não importado fica (a máquina a guarda)
  git ls-files "verificacao/lotes/versoes/*.json" 2>/dev/null | eldorado versoes-a-tirar 2>/dev/null | while read -r f; do
    [ -n "$f" ] && [ ! -e "$RAIZ/$f" ] && git update-index --force-remove "$f"; done
  # 05/11/2026: a telemetria que o ciclo compactou (o .gz existe e o .jsonl não) sai do repositório como .jsonl — antes
  # ficava ao lado do .gz (667 arquivos, 156 MB) e era lida duas vezes
  git ls-files "operacao/*.jsonl" 2>/dev/null | while read -r f; do
    [ -e "$RAIZ/$f" ] || { [ -e "$RAIZ/$f.gz" ] && ! no_gz "$f"; } || [ ! -e "$RAIZ/$f.gz" ] || git update-index --force-remove "$f"; done
  # 24/12/2026: a telemetria com mais de 30 dias que a retenção apagou aqui sai também do repositório: apagada só na máquina, os mesmos 4.988
  # arquivos (123 MB) voltavam em cada partida e em cada publicação do site. (Num clone parcial, o ausente só não foi baixado: não sai)
  [ "$(git config --bool core.sparseCheckout)" = "true" ] ||
    git -c core.quotePath=false ls-files "operacao/*" | LC_ALL=C awk -v limite="operacao/$(date -u -d '30 days ago' +%Y/%m/%d)" '$0 < limite' | while read -r f; do
      [ -e "$RAIZ/$f" ] || echo "$f"; done | git update-index --force-remove --stdin
  # 24/12/2026 (R34, R42): o lote de documentos substituído (3 dias sem resposta, ou sem nada mais a pedir) foi guardado em substituidos/
  git ls-files "verificacao/expurgo/lote-chrome-documentos-*.json" 2>/dev/null | while read -r f; do
    [ -e "$RAIZ/$f" ] || [ ! -e "$RAIZ/verificacao/expurgo/substituidos/${f##*/}" ] || git update-index --force-remove "$f"; done
  # 11/12/2026: o mesmo para os vereditos do expurgo (a leitura sem livro, R36): o importado sai da pasta de entrada
  # 12/12/2026: «já importado» é o MESMO conteúdo em importados/ (o nome igual ou o nome com a assinatura); o arquivo novo
  # com o nome de um já importado saía sem ser lido (150 vereditos de 10/12 perdidos)
  # 22/12/2026 (R09): a cópia que a passagem em andamento acabou de importar ainda não conta (fica na caixa até ela terminar)
  importado() { local imp="$RAIZ/${1%/*}/importados" b c; b=$(git rev-parse ":$1" 2>/dev/null) || return 1
    c="$imp/$(basename "$1")"
    { [ -e "$c" ] && [ "$(git hash-object "$c")" = "$b" ]; } || { c="$imp/$(basename "$1" .json)--${b:0:8}.json"; [ -e "$c" ]; } || return 1
    ! adiado "$c"; }
  git ls-files "verificacao/expurgo/vereditos/*.json" 2>/dev/null | grep -v "/importados/" | while read -r f; do
    [ -e "$RAIZ/$f" ] || ! importado "$f" || git update-index --force-remove "$f"; done
  git ls-files "verificacao/vereditos/*.json" 2>/dev/null | grep -v "/importados/" | while read -r f; do
    # 30/10/2026: só sai quando JÁ FOI IMPORTADO (a cópia em importados/ no ciclo); o veredito recém-enviado ainda não está na
    # pasta local (o ciclo o traz na passagem seguinte) e era apagado sem ser importado
    # 12/12/2026: sem cópia de mesmo nome em importados/, só a cópia com a assinatura conta; com ela, só o mesmo conteúdo
    [ -e "$RAIZ/$f" ] || { [ ! -e "$RAIZ/verificacao/vereditos/importados/$(basename "$f")" ] && ! importado "$f"; } || ! importado "$f" || git update-index --force-remove "$f"; done
  # 25/12/2026 (R33): com o disco cheio, o arquivo não entrava na gravação e ela dizia «nada a gravar»; e sem o commit, o envio de «:refs/heads/main»
  # é o pedido de APAGAR a main. Sem a árvore ou o commit, nada é enviado; e o arquivo que não entrou é dito, e a gravação termina em falha
  [ "$perdidos" = 0 ] || avisar "$perdidos arquivo(s) não entraram na gravação (o disco cheio?): ficam para a próxima"
  if ! arvore=$(git write-tree) || [ -z "$arvore" ]; then
    avisar "não montou a árvore da gravação: nada foi enviado"; unset GIT_INDEX_FILE; rm -f "$INDICE"; sleep $((i * 5)); continue
  fi
  if [ "$arvore" = "$(git rev-parse "$base^{tree}")" ]; then
    [ "$perdidos" != 0 ] || echo "nada a gravar"; unset GIT_INDEX_FILE; rm -f "$INDICE" "$LISTA"; [ "$perdidos" = 0 ]; exit
  fi
  commit=$(git commit-tree "$arvore" -p "$base" -m "Eldorado: trabalho até $(date '+%d/%m/%Y %H:%M')")
  unset GIT_INDEX_FILE; rm -f "$INDICE"
  if [ -z "$commit" ]; then avisar "não montou o commit da gravação: nada foi enviado"; sleep $((i * 5)); continue; fi
  if saida=$(git push -q origin "$commit:refs/heads/main" 2>&1); then
    echo "gravado: $n arquivo(s)$([ "$banco" = "true" ] && echo ' · banco incluído quando abaixo do limite')"
    rm -f "$LISTA"
    # o site acompanha o sistema (R09): a gravação automática não aciona outros fluxos, mas o despacho direto aciona
    if [ -n "${GITHUB_TOKEN:-}" ] && [ -n "${GITHUB_REPOSITORY:-}" ]; then
      curl -s -o /dev/null -X POST -H "Authorization: Bearer $GITHUB_TOKEN" \
        "https://api.github.com/repos/$GITHUB_REPOSITORY/actions/workflows/painel.yml/dispatches" -d '{"ref":"main"}' || true
    fi
    [ "$perdidos" = 0 ]; exit
  fi
  echo "o envio foi recusado na tentativa $i: ${saida:0:300}"; sleep $((i * 10))   # outra gravação entrou antes: refaz sobre a versão nova
done
avisar "não gravou depois de 4 tentativas (o último motivo está acima)"
rm -f "$LISTA"
exit 1
