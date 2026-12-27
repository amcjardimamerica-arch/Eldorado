/* 26/12/2026 (R93): a planilha da pessoa, lida e guardada só neste navegador. O site é público: nada daqui é enviado, e os nomes das
   colunas vêm da própria planilha. Lê a aba «Para o painel» do .xlsx (um zip com xml), com o que o navegador já tem. */
(function(G){
  var ABA="Para o painel", BANCO="amc-entidades", CHAVE="planilha";
  var limpo=function(s){return s.replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&quot;/g,'"').replace(/&apos;/g,"'").replace(/&#(x?)([0-9a-f]+);/gi,function(_,h,n){return String.fromCodePoint(parseInt(n,h?16:10));}).replace(/&amp;/g,"&");};
  var textos=function(x){var t="",m,re=/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g;while((m=re.exec(x)))t+=m[1];return limpo(t);};
  /* o índice do zip fica no fim do arquivo */
  function indice(b){var v=new DataView(b),i=b.byteLength-22,p,n,k=0,s={};
    while(i>=0&&v.getUint32(i,true)!==0x06054b50)i--; if(i<0)throw new Error("Este arquivo não é uma planilha .xlsx.");
    n=v.getUint16(i+10,true);p=v.getUint32(i+16,true);
    for(;k<n;k++){var a=v.getUint16(p+28,true),e=v.getUint16(p+30,true),c=v.getUint16(p+32,true),o=v.getUint32(p+42,true);
      s[new TextDecoder().decode(new Uint8Array(b,p+46,a))]={modo:v.getUint16(p+10,true),tam:v.getUint32(p+20,true),em:o+30+v.getUint16(o+26,true)+v.getUint16(o+28,true)};
      p+=46+a+e+c;}
    return s;}
  function parte(b,s,nome){var x=s[nome]; if(!x)return Promise.resolve("");
    var d=new Blob([new Uint8Array(b,x.em,x.tam)]); if(!x.modo)return d.text();
    return new Response(d.stream().pipeThrough(new DecompressionStream("deflate-raw"))).text();}
  async function ler(b){
    var s=indice(b), livro=await parte(b,s,"xl/workbook.xml"), rel=await parte(b,s,"xl/_rels/workbook.xml.rels"), id="", m;
    (livro.match(/<sheet\s[^>]*>/g)||[]).forEach(function(t){if(limpo((t.match(/\bname="([^"]*)"/)||[])[1]||"")===ABA)id=(t.match(/r:id="([^"]*)"/)||[])[1];});
    if(!id)throw new Error("A planilha não tem a aba «"+ABA+"».");
    var alvo=(rel.match(/<Relationship\s[^>]*>/g)||[]).filter(function(t){return t.indexOf('Id="'+id+'"')>=0;})[0]||"", cam=((alvo.match(/Target="([^"]*)"/)||[])[1]||"").replace(/^\//,"");
    var soltos=(await parte(b,s,"xl/sharedStrings.xml")).split(/<si(?:\s[^>]*)?>/).slice(1).map(textos), folha=await parte(b,s,cam.indexOf("xl/")===0?cam:"xl/"+cam);
    var linhas=[], re=/<row[\s>][\s\S]*?<\/row>/g;
    while((m=re.exec(folha))){var l={}, c, rc=/<c\s([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g;
      while((c=rc.exec(m[0]))){var col=(c[1].match(/\br="([A-Z]+)/)||[])[1], tp=(c[1].match(/\bt="(\w+)"/)||[])[1], x=c[2]||"", vv=(x.match(/<v[^>]*>([\s\S]*?)<\/v>/)||[])[1];
        l[col]=tp==="inlineStr"?textos(x):vv==null?"":tp==="s"?soltos[+vv]||"":limpo(vv);}
      linhas.push(l);}
    var cab=linhas[0]||{}, cols=Object.keys(cab).filter(function(k){return cab[k];}), kc=cols.filter(function(k){return cab[k]==="CNPJ";})[0];
    if(!kc)throw new Error("A aba «"+ABA+"» não tem a coluna CNPJ.");
    var itens={}, n=0; cols=cols.filter(function(k){return k!==kc;});
    linhas.slice(1).forEach(function(l){var cn=String(l[kc]||"").replace(/\D/g,"").padStart(14,"0"); if(!+cn)return;
      itens[cn]=cols.map(function(k){return String(l[k]||"").trim();}); n++;});
    return {colunas:cols.map(function(k){return cab[k];}),itens:itens,n:n,em:new Date().toISOString()};}
  function banco(modo,f){return new Promise(function(ok,nao){var r=indexedDB.open(BANCO,1);
    r.onupgradeneeded=function(){r.result.createObjectStore("a");}; r.onerror=function(){nao(r.error);};
    r.onsuccess=function(){var t=r.result.transaction("a",modo),q=f(t.objectStore("a")); t.oncomplete=function(){r.result.close();ok(q&&q.result);}; t.onerror=function(){nao(t.error);};};});}
  G.OscsArquivo={ler:ler,
    guarda:function(x){return banco("readwrite",function(s){return s.put(x,CHAVE);});},
    volta:function(){return typeof indexedDB==="undefined"?Promise.resolve(null):banco("readonly",function(s){return s.get(CHAVE);}).catch(function(){return null;});},
    apaga:function(){return banco("readwrite",function(s){return s.delete(CHAVE);});}};
})(typeof window==="undefined"?globalThis:window);
