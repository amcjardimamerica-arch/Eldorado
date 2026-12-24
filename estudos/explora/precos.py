import json,re,sys,time,collections,statistics,urllib.request,urllib.parse,concurrent.futures as cf
B="https://dadosabertos.compras.gov.br";O=sys.argv[1]
def g(u,n=3):
    for k in range(n):
        try:
            r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"})
            with urllib.request.urlopen(r,timeout=70) as f: return json.loads(f.read())
        except Exception as e: err=repr(e);time.sleep(2+2*k)
    return {"erro":err}
def paginas(base,mx=40,tam=500):
    r=g(f"{base}{'&' if '?' in base else '?'}pagina=1&tamanhoPagina={tam}");L=r.get("resultado") or [];T=min(mx,r.get("totalPaginas") or 1);info={k:v for k,v in r.items() if k!='resultado'}
    if T>1:
        with cf.ThreadPoolExecutor(5) as ex:
            for x in ex.map(lambda p:g(f"{base}{'&' if '?' in base else '?'}pagina={p}&tamanhoPagina={tam}"),range(2,T+1)): L+=x.get("resultado") or []
    return L,info
S,i=paginas(B+"/modulo-servico/6_consultarItemServico");print("servicos",len(S),i,list(S[0]) if S else '')
cat=sorted({(x.get("codigoServico") or x.get("codigoItemCatalogo"),x.get("nomeServico") or x.get("descricaoServico") or "",x.get("statusServico")) for x in S},key=str)
json.dump(cat,open(O+"/servicos.json","w"),ensure_ascii=False)
P,i=paginas(B+"/modulo-material/3_consultarPdmMaterial");print("pdm",len(P),i,list(P[0]) if P else '')
rx=re.compile(r"camiset|camisa|trof[eé]u|medalha|bola|colete|squeeze|garrafa|bon[eé]|caderno|caneta|l[aá]pis|papel sulfite|papel a4|tinta|pincel|cartolina|banner|faixa|crach|certificado|apostila|mochila|sacola|muda|adubo|enxada|luva|cesta b|kit lanche|sandu|suco|biscoito|fruta|[aá]gua mineral|livro|notebook|projetor|caixa ac|microfone|cadeira|mesa|tenda|instrumento musical|viol[aã]o|tambor|figurino|rede (?:de )?v|cone|absorvente|fralda",re.I)
json.dump([{k:x.get(k) for k in ("codigoPdm","nomePdm","codigoClasse","nomeClasse")} for x in P if rx.search(str(x.get("nomePdm")))],open(O+"/pdm.json","w"),ensure_ascii=False)
rs=re.compile(r"instrutor|oficina|\bcurso|treinamento|aula|palestra|sonoriza|ilumina[cç]|palco|tenda|toldo|banheiro|sanit[aá]rio|gerador|brigad|vigil|seguran|lanche|refei|buffet|coffee|event|art[ií]stic|apresenta|show|músic|music|gr[aá]fic|impress|banner|encaderna|cont[aá]b|transporte|loca[cç][aã]o de ve|loca[cç][aã]o ve|[oô]nibus|\bvan\b|limpeza|arbitragem|esport|recrea|monitor|psic[oó]l|assist[eê]ncia social|publicid|divulga|design|filmag|fotogr|audiovis|libras|tradu|website|\bsite\b|programa|jardin|plantio|paisag|cadeira|mesa|mobili|carro de som|uniform|confec",re.I)
alvo=[c for c in cat if rs.search(c[1])]
print("servicos alvo",len(alvo))
def resumo(c):
    L,i=paginas(f"{B}/modulo-pesquisa-preco/3_consultarServico?codigoItemCatalogo={c[0]}&dataCompraInicio=2025-06-01",2)
    U=collections.defaultdict(list)
    for x in L:
        if x.get("precoUnitario"): U[x.get("nomeUnidadeMedida") or ""].append((x["precoUnitario"],x))
    s={}
    for u,v in sorted(U.items(),key=lambda y:-len(y[1]))[:5]:
        p=sorted(a for a,_ in v);n=len(p);s[u]={"n":n,"q1":p[n//4],"med":p[n//2],"q3":p[3*n//4],"ex":[(a,(x.get("descricaoDetalhadaItem") or "")[:110],(x.get("estado"))) for a,x in v[:5]]}
    return c,i.get("totalRegistros"),s
fim=time.time()+600;R=[]
with cf.ThreadPoolExecutor(6) as ex:
    for f in cf.as_completed([ex.submit(resumo,c) for c in alvo]):
        try:
            c,t,s=f.result()
            if s: R.append([c[0],c[1],t,s])
        except Exception as e: pass
json.dump(R,open(O+"/precos.json","w"),ensure_ascii=False,indent=0);print("com preco",len(R))
j=g(B+"/v3/api-docs")
json.dump({k:[(p.get("name"),p.get("description"),p.get("required"),(p.get("schema") or {}).get("enum")) for p in v["get"].get("parameters",[])] for k,v in j.get("paths",{}).items() if "pesquisa-preco" in k or "material/3" in k or "material/4" in k},open(O+"/params.json","w"),ensure_ascii=False,indent=0)
