O=estudos/explora/saida; mkdir -p $O; rm -f $O/*
python estudos/explora/dic.py $O || true
timeout 1500 python -m eldorado.base.farol.precos --raiz . --amostra $O/amostra.json > $O/log.txt 2>&1 || true
cp verificacao/farol_precos.json $O/ || true
