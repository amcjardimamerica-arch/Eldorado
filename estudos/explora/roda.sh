mkdir -p estudos/explora/saida
python estudos/explora/utp.py estudos/explora/saida || true
timeout 1100 python estudos/explora/precos.py estudos/explora/saida > estudos/explora/saida/log.txt 2>&1 || true
