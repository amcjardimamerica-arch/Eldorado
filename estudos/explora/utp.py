import io,json,sys,urllib.request,zipfile
R="https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/"
def b(u,t=240):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=t) as f: return f.read()
G={}
S="Agregados_por_Setores_Censitarios/Agregados_por_SubDistrito_csv/Agregados_por_subdistritos_"
for n in ("basico_BR_20260520","alfabetizacao_BR","cor_ou_raca_BR","demografia_BR","parentesco_BR","caracteristicas_domicilio1_BR_20261021"):
    try:
        z=zipfile.ZipFile(io.BytesIO(b(R+S+n+".zip")))
        for a in z.namelist():
            L=z.read(a).decode("latin-1").splitlines();G[n]={"cab":L[0],"l":[x for x in L if '5208707' in x]}
    except Exception as e: G[n]=repr(e)
json.dump(G,open(sys.argv[1]+"/utp.json","w"),ensure_ascii=False,indent=0)
d=b(R+"Agregados_por_Setores_Censitarios/dicionario_de_dados_agregados_por_setores_censitarios_20261113.xlsx")
import zipfile as Z,re
z=Z.ZipFile(io.BytesIO(d));ss=[re.sub(r"<[^>]+>","",x) for x in re.findall(r"<si>(.*?)</si>",z.read("xl/sharedStrings.xml").decode("utf8"),re.S)]
out=[]
for n in z.namelist():
    if n.startswith("xl/worksheets/sheet"):
        for r in re.findall(r"<row .*?</row>",z.read(n).decode("utf8"),re.S):
            c=[ss[int(v)] if t=='s' else v for t,v in [(m[0],m[1]) for m in re.findall(r'<c [^>]*?(?:t="(\w+)")?[^>]*?><v>(.*?)</v>',r)] if v]
            if c: out.append(" | ".join(c)[:300])
open(sys.argv[1]+"/dic.txt","w").write("\n".join(out))
