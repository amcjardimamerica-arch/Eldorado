mkdir -p estudos/explora/saida
python estudos/explora/api.py estudos/explora/saida/api.json &
python estudos/explora/ibge.py estudos/explora/saida/ibge_ls.json estudos/explora/saida/ibge_go.json || true
wait
