import io,json,re,sys,urllib.request,zipfile,html
R="https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/dicionario_de_dados_agregados_por_setores_censitarios_20261113.xlsx"
z=zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(R,headers={"User-Agent":"Mozilla/5.0"}),timeout=200).read()))
ss=[html.unescape("".join(re.findall(r"<t[^>]*>(.*?)</t>",x,re.S))) for x in re.findall(r"<si>(.*?)</si>",z.read("xl/sharedStrings.xml").decode("utf8"),re.S)]
o=[]
for n in z.namelist():
    if n.startswith("xl/worksheets/sheet"):
        for r in re.findall(r"<row .*?</row>",z.read(n).decode("utf8"),re.S):
            c=[ss[int(v)] if 't="s"' in a else v for a,v in re.findall(r"<c ([^>]*)><v>(.*?)</v>",r)]
            if c: o.append(" | ".join(c)[:300])
open(sys.argv[1]+"/dic.txt","w").write("\n".join(o))
