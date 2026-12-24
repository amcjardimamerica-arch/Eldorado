import json,sys,time,urllib.request,urllib.parse
S={}
def g(n,u,corte=6000):
    try:
        r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"})
        with urllib.request.urlopen(r,timeout=90) as f: t=f.read().decode('utf8','ignore'); st=f.status
    except urllib.error.HTTPError as e: st,t=e.code,e.read().decode('utf8','ignore')[:1500]
    except Exception as e: st,t=0,repr(e)
    S[n]={"url":u,"st":st,"n":len(t),"t":t[:corte]};time.sleep(1);return t
q=urllib.parse.quote
for t in (9514,9606,9605,4714,9923,10061,9543,9542,9930,9925,9883,1209,10089,10295,9546,4712,9880,10070):
    x=g(f"meta{t}",f"https://servicodados.ibge.gov.br/api/v3/agregados/{t}/metadados",100)
    try:
        m=json.loads(x);S[f"meta{t}"]["t"]={"nome":m["nome"],"niveis":m["nivelTerritorial"],"per":m["periodicidade"],"var":[(v["id"],v["nome"]) for v in m["variaveis"]],"cl":[(c["id"],c["nome"],[(k["id"],k["nome"]) for k in c["categorias"]][:40]) for c in m["classificacoes"]]}
    except Exception as e: pass
x=g("agregados_censo","https://servicodados.ibge.gov.br/api/v3/agregados?periodo=P22&nivel=N102",60000)
x=g("agregados_n102","https://servicodados.ibge.gov.br/api/v3/agregados?nivel=N102",60000)
g("bairros_goiania","https://servicodados.ibge.gov.br/api/v3/agregados/9514/localidades/N102",3000)
g("sub","https://servicodados.ibge.gov.br/api/v1/localidades/municipios/5208707/subdistritos",3000)
g("ftp","https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/",5000)
g("ftp2","https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/Agregados_por_Bairro_csv/",5000)
g("ftp3","https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/",5000)
B="https://dadosabertos.compras.gov.br"
g("cg_docs",B+"/v3/api-docs",150000)
g("cg_mat",B+"/modulo-pesquisa-preco/1_consultarMaterial?pagina=1&tamanhoPagina=10&codigoItemCatalogo=465549")
g("cg_ser",B+"/modulo-pesquisa-preco/3_consultarServico?pagina=1&tamanhoPagina=10&codigoItemCatalogo=14664")
for t in ("oficina","sonorizacao","lanche"): g("cg_cat_"+t,B+f"/modulo-servico/6_consultarItemServico?pagina=1&tamanhoPagina=50&nomeServico={t}",4000)
g("pncp_busca","https://pncp.gov.br/api/search/?q="+q("oficineiro de música hora aula")+"&tipos_documento=contrato&pagina=1&tam_pagina=5&ordenacao=-data")
g("pncp_atas","https://pncp.gov.br/api/search/?q="+q("oficineiro hora aula")+"&tipos_documento=edital&ufs=GO&pagina=1&tam_pagina=5&status=encerradas")
json.dump(S,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
