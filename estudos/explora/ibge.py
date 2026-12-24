import io,json,sys,urllib.request,zipfile,re
S={}
def b(u,t=240):
    r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(r,timeout=t) as f: return f.read()
R="https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/"
def ls(u):
    try: return re.findall(r'href="([^"?/][^"]*)"',b(u,60).decode('utf8','ignore'))
    except Exception as e: return [repr(e)]
S["raiz"]=ls(R)
for d in S["raiz"]:
    if 'gregados' in d:
        S[d]=ls(R+d)
        for x in S[d]:
            if x.endswith('/'): S[d+x]=ls(R+d+x)
json.dump(S,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
Z=[k+x for k,v in S.items() if 'gregados' in k for x in v if re.search(r'airro',k+x) and x.lower().endswith('.zip') and 'csv' in (k+x).lower()]
print(Z)
G={}
for z in Z[:30]:
    try:
        c=zipfile.ZipFile(io.BytesIO(b(R+z)))
        for n in c.namelist():
            if not n.lower().endswith('.csv'): continue
            ls_=c.read(n).decode('latin-1').splitlines()
            go=[l for l in ls_ if '5208707' in l]
            G[z+'::'+n]={"cab":ls_[0][:3000],"n":len(ls_),"go":len(go),"am":[l[:3000] for l in go if re.search('JARDIM AM|Jardim Am',l)][:3] or [l[:1500] for l in go[:2]]}
    except Exception as e: G[z]=repr(e)
json.dump(G,open(sys.argv[2],"w"),ensure_ascii=False,indent=1)
