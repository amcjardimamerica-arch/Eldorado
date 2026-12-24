#!/usr/bin/env bash
# Grava só as pastas pedidas, sem trazer o resto do repositório (24/12/2026, R78). O repositório recebe um commit a cada poucos minutos, com
# bancos de quase 100 MB: a máquina que trabalha por horas e depois pede «git pull» baixa tudo isso e estoura o prazo, e o trabalho dela se
# perde. Aqui vem só a lista de arquivos da versão nova; o que mudou nas pastas entra por cima, direto no Git.
# Uso: scripts/gravar_pasta.sh "mensagem" pasta [pasta…]      (o ramo é $GITHUB_REF_NAME)
set -u
MSG="$1"; shift
for p in "$@"; do git add -A -- "$p" 2>/dev/null || true; done                # a pasta que ainda não existe não impede as outras
MUDOU=$(mktemp); git diff --cached --name-status --no-renames HEAD -- "$@" > "$MUDOU"
[ -s "$MUDOU" ] || { echo "nada a gravar"; exit 0; }
MEU=$(git write-tree)
for i in 1 2 3 4 5 6 7 8; do
  if timeout 180 git fetch -q --depth=1 --filter=blob:none origin "$GITHUB_REF_NAME"; then
    BASE=$(git rev-parse FETCH_HEAD); INDICE=$(mktemp -u)
    GIT_INDEX_FILE="$INDICE" git read-tree "$BASE"
    while IFS=$'\t' read -r tipo f; do
      if [ "$tipo" = D ]; then GIT_INDEX_FILE="$INDICE" git update-index --force-remove -- "$f"
      else GIT_INDEX_FILE="$INDICE" git update-index --add --cacheinfo "100644,$(git rev-parse "$MEU:$f"),$f"; fi
    done < "$MUDOU"
    ARVORE=$(GIT_INDEX_FILE="$INDICE" git write-tree --missing-ok); rm -f "$INDICE"
    [ "$ARVORE" = "$(git rev-parse "$BASE^{tree}")" ] && { echo "já estava gravado"; exit 0; }
    NOVO=$(git commit-tree "$ARVORE" -p "$BASE" -m "$MSG")
    if git push -q origin "$NOVO:refs/heads/$GITHUB_REF_NAME"; then
      echo "gravado: $(wc -l < "$MUDOU") arquivo(s)"
      git commit -qm "$MSG"                                          # aqui, o que já foi gravado deixa de ser novidade
      exit 0
    fi
  fi
  sleep $((i * 5 + RANDOM % 10))                                     # outra máquina gravou antes: refaz sobre a versão nova
done
echo "::error::não gravou depois de 8 tentativas: $MSG"
exit 1
