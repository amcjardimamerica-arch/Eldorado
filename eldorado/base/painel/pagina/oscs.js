/* R83 (titular, 24/12/2026): as OSCs de Goiás e os financiadores de projetos, na aba ao lado do Ranking de empresas.
   A lista é compacta e a ficha de cada entidade só é baixada ao abrir.
   R93 (titular, 26/12/2026): a lista como a do ranking, com a emenda do ano, os recursos do ano e o contato; a ficha nova, com os dados
   cadastrais completos num campo que abre; e a planilha da pessoa, lida só neste navegador (oscs-arquivo.js). */
(function(){
  var E=function(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});};
  var U=function(u){return /^https?:\/\//i.test(u||"")?u:"";};
  var LK=function(u,t){return U(u)?'<a href="'+E(u)+'" target="_blank" rel="noopener noreferrer">'+E(t||u)+'</a>':E(t||"");};
  var N=function(n){return Number(n||0).toLocaleString("pt-BR");};
  var DIN=function(v){v=Number(v||0);return v>=1e9?"R$ "+(v/1e9).toFixed(1).replace(".",",")+" bi":v>=1e6?"R$ "+(v/1e6).toFixed(1).replace(".",",")+" mi":v>=1e3?"R$ "+Math.round(v/1e3)+" mil":"R$ "+Math.round(v);};
  var CNPJ=function(c){return String(c).replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/,"$1.$2.$3/$4-$5");};
  var LIMPO=function(s){return String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();};
  var MAI=function(s){s=String(s||"");return s.charAt(0).toUpperCase()+s.slice(1);};
  var COR={"assistência social":"#E3AB00","saúde":"#D64545","pessoa com deficiência":"#8E6BD8","educação":"#4C8DF6","cultura":"#D1609B","esporte":"#2E9E62","meio ambiente":"#4FAF3A","proteção animal":"#C98A3B","direitos e cidadania":"#D17600","desenvolvimento rural e comunitário":"#8BA63A","pesquisa e tecnologia":"#35A7B5","religião":"#7E8CA6","associação de moradores":"#4C75B4","profissional e empresarial":"#9A7B5F","outra":"#7a7f88"};
  /* o que cada valor é: o pago nunca se mistura com o indicado (R45) */
  var SIT={pago:"pago",captado:"captado",assinado:"assinado, pagamento não verificado",empenhado:"empenhado, ainda não pago","não acatada":"não acatada, sem valor","termo publicado":"publicado pelo órgão",aprovado:"aprovado, captação não verificada",indicado:"indicado no orçamento, pagamento não verificado",selecionado:"selecionada",destinado:"destinado","recebe alimentos":"recebe alimentos, não dinheiro",declarado:"declarado pela entidade ao Ipea",publicado:"publicado"};
  var S={aba:"ent",q:"",area:"",mun:"",com:"",em:"",aut:"",des:"",ordem:"emenda",pag:0,fq:"",fpais:"",fmot:"",fforma:"",fpag:0}, D=null, F=null, FI=null, CA=null, P=null, POR=60;
  /* a emenda do ano: o que está pago, só empenhado ou só indicado nunca se confunde */
  var EM={paga:["Emenda recebida","#2f8a5f"],empenhada:["Empenhada, sem pagamento","#2b6cb0"],indicada:["Só indicada","#8a6a1e"]};
  var ESF={f:"federal",e:"estadual",m:"municipal"};
  function sitEm(l){var e=l[15]; return !e?"":e[2]>0?"paga":e[1]>0?"empenhada":"indicada";}
  /* a planilha da pessoa (só neste navegador): o valor de uma coluna pelo nome */
  function meu(cn,col){var i=P?P.colunas.indexOf(col):-1, x=i>=0&&P.itens[cn]; return x?x[i]:"";}
  function tel(t){var p=String(t).split(/[;·|]/)[0], n=p.split("[")[0].trim(), d=n.replace(/\D/g,""), r=p.slice(p.split("[")[0].length); return d.length>9?'<a href="tel:+55'+d.slice(0,11)+'">'+E(n)+"</a>"+(r?" "+E(r):""):E(p);}
  /* a chamada com data só aparece como aberta até o fim do prazo */
  function aberta(x){var a=x.aberto_agora||{}; return a.titulo&&(!a.ate||a.ate>=new Date(Date.now()-108e5).toISOString().slice(0,10))?a:null;}
  function baixa(n){return fetch("dados/"+n+"?t="+Date.now(),{cache:"no-store"}).then(function(r){if(!r.ok)throw 0;return r.json();});}
  function el(){return document.getElementById("oscs-caixa");}
  function op(v,t,s){return '<option value="'+E(v)+'"'+(String(v)===String(s)?" selected":"")+">"+E(t)+"</option>";}
  function pag(tot,at,nome){var ult=Math.max(0,Math.ceil(tot/POR)-1); if(!ult)return "";
    return '<nav class="os-pag" aria-label="Páginas"><button class="os-bt" data-pag="'+(at-1)+'" '+(at?"":"disabled")+'>Anterior</button><span>'+N(at*POR+1)+" a "+N(Math.min(tot,(at+1)*POR))+" de "+N(tot)+" "+nome+'</span><button class="os-bt" data-pag="'+(at+1)+'" '+(at<ult?"":"disabled")+">Próxima</button></nav>";}
  function abas(){return '<div class="os-abas" role="group" aria-label="Qual cadastro"><button class="os-bt" data-cad="ent" aria-current="'+(S.aba==="ent")+'">Entidades de Goiás<b>'+(D?N(D.total):"")+'</b></button><button class="os-bt" data-cad="fin" aria-current="'+(S.aba==="fin")+'">Financiadores de projetos<b>'+(F?N(F.total):"")+"</b></button></div>";}

  function entidades(){
    var q=LIMPO(S.q).trim(), qn=q.replace(/\D/g,""), cnt={}, ce={paga:0,empenhada:0,indicada:0}, A=D.ano;
    var base=D.linhas.filter(function(l){
      if(q&&!(LIMPO(l[1]+" "+l[2]).indexOf(q)>=0||(qn.length>5&&l[0].indexOf(qn)>=0)))return false;
      if(S.mun!==""&&l[3]!==+S.mun)return false;
      if(S.aut!==""&&!(l[15]&&l[15][3].indexOf(+S.aut)>=0))return false;
      if(S.des&&(S.des==="*"?!meu(l[0],"Destaque"):meu(l[0],"Destaque")!==S.des))return false;
      if(S.com==="ano"&&!l[16])return false; if(S.com==="anopago"&&!(l[16]&&l[16][0]))return false;
      if(S.com==="site"&&!l[10])return false; if(S.com==="recurso"&&!l[8])return false; if(S.com==="pago"&&!l[7])return false;
      if(S.com==="projeto"&&!l[9])return false; if(S.com==="empresa"&&l[13].indexOf("empresa")<0&&!l[14])return false;
      if(S.com==="contato"&&!l[17]&&!meu(l[0],"Telefone")&&!meu(l[0],"E-mail"))return false;
      return true;});
    base.forEach(function(l){var k=S.area===""||l[4]===+S.area?sitEm(l):""; if(k)ce[k]++;});
    if(S.em)base=base.filter(function(l){var k=sitEm(l); return S.em==="alguma"?k:S.em==="antes"?l[18]&&l[18]<A:k===S.em;});
    base.forEach(function(l){cnt[l[4]]=(cnt[l[4]]||0)+1;});
    var v=S.area===""?base:base.filter(function(l){return l[4]===+S.area;});
    var nota=function(l){var e=l[15]||[0,0,0], r=l[16]||[0,0]; return [e[2],e[1],r[0],e[0],r[1],l[7]];};
    var por={emenda:function(a,b){var x=nota(a),y=nota(b),i=0; for(;i<x.length;i++)if(x[i]!==y[i])return y[i]-x[i]; return 0;}, ano:function(a,b){return (b[16]||[0])[0]-(a[16]||[0])[0]||(b[16]||[0,0])[1]-(a[16]||[0,0])[1];},
      valor:function(a,b){return b[7]-a[7]||b[8]-a[8];}, nome:function(a,b){return a[1].localeCompare(b[1],"pt");}, nova:function(a,b){return String(b[6]).localeCompare(String(a[6]));},
      destaque:function(a,b){var x=meu(a[0],"Ordem"),y=meu(b[0],"Ordem"); return (x?+x:1e9)-(y?+y:1e9);}};
    v=v.slice().sort(por[S.ordem]||por.emenda);
    if(S.pag*POR>=v.length)S.pag=0;
    var c=D.contagem||{}, tem=S.q||S.area!==""||S.mun!==""||S.com||S.em||S.aut!==""||S.des, dest={};
    if(P)D.linhas.forEach(function(l){var x=meu(l[0],"Destaque"); if(x)dest[x]=(dest[x]||0)+1;});
    return '<div class="os-chips" role="group" aria-label="Emenda parlamentar de '+A+'">'+[["","Todas",D.total]].concat(Object.keys(EM).map(function(k){return [k,EM[k][0]+(k==="paga"?" em "+A:""),ce[k]];})).map(function(o){
        return '<button class="os-chip" data-em="'+o[0]+'" aria-pressed="'+(S.em===o[0])+'"'+(o[0]?' style="--c:'+EM[o[0]][1]+'"':"")+">"+E(o[1])+" <b>"+N(o[2])+"</b></button>";}).join("")+"</div>"+
      '<p class="os-nota">'+N(c.recurso_no_ano)+" entidades têm recurso declarado em "+A+", de qualquer fonte. Em "+N(c.emenda_paga)+", há emenda já paga, no total de "+DIN(c.valor_emenda_pago)+". O traço quer dizer que nada foi achado nas fontes lidas.</p>"+
      '<div class="os-filtros"><input class="os-campo" id="os-q" type="search" aria-label="Buscar entidade" placeholder="nome, sigla ou CNPJ" value="'+E(S.q)+'">'+
      '<select class="os-campo" data-f="area" aria-label="Área de atuação"><option value="">todas as áreas</option>'+D.areas.map(function(a,i){return op(i,MAI(a)+" ("+N(cnt[i]||0)+")",S.area);}).join("")+"</select>"+
      '<select class="os-campo" data-f="mun" aria-label="Município"><option value="">todos os municípios</option>'+D.municipios.map(function(m,i){return op(i,m,S.mun);}).join("")+"</select>"+
      '<select class="os-campo" data-f="em" aria-label="Emenda parlamentar">'+[["","com ou sem emenda"],["paga","emenda recebida em "+A],["empenhada","empenhada, ainda sem pagamento"],["indicada","só indicada no orçamento"],["alguma","qualquer emenda de "+A],["antes","recebeu emenda antes de "+A]].map(function(o){return op(o[0],o[1],S.em);}).join("")+"</select>"+
      '<select class="os-campo" data-f="aut" aria-label="Parlamentar"><option value="">todos os parlamentares</option>'+D.autores.map(function(a,i){return [a,i];}).sort(function(a,b){return a[0].localeCompare(b[0],"pt");}).map(function(a){return op(a[1],a[0],S.aut);}).join("")+"</select>"+
      '<select class="os-campo" data-f="com" aria-label="Recursos e contato">'+[["","todos os recursos"],["ano","recurso declarado em "+A],["anopago","recurso pago em "+A],["pago","valor pago em qualquer ano"],["empresa","com empresa apoiadora"],["projeto","com projeto"],["contato","com telefone ou e-mail"],["site","com site"]].map(function(o){return op(o[0],o[1],S.com);}).join("")+"</select>"+
      (P&&Object.keys(dest).length?'<select class="os-campo" data-f="des" aria-label="Destaque da sua planilha"><option value="">destaque: todos</option>'+op("*","só os destacados",S.des)+Object.keys(dest).sort().map(function(k){return op(k,k+" ("+N(dest[k])+")",S.des);}).join("")+"</select>":"")+
      '<select class="os-campo" data-f="ordem" aria-label="Ordem">'+[["emenda","maior emenda recebida"],["ano","mais recursos em "+A],["valor","maior valor em todos os anos"],["nome","ordem alfabética"],["nova","mais novas primeiro"]].concat(P&&P.colunas.indexOf("Ordem")>=0?[["destaque","ordem da sua planilha"]]:[]).map(function(o){return op(o[0],o[1],S.ordem);}).join("")+"</select>"+
      (tem?'<button class="os-bt" data-limpa="1">Limpar filtros</button>':"")+"</div>"+
      (v.length?'<div class="os-ent"><div class="os-cab" aria-hidden="true"><span>#</span><span>Entidade</span><span>Área</span><span>Emenda em '+A+"</span><span>Parlamentar</span><span>Recursos em "+A+'</span><span>Contato</span></div><ul class="os-lista">'+
      v.slice(S.pag*POR,(S.pag+1)*POR).map(function(l,i){var a=D.areas[l[4]], k=sitEm(l), e=l[15], r=l[16], t=meu(l[0],"Telefone"), m=meu(l[0],"E-mail"), ds=meu(l[0],"Destaque");
        return '<li class="os-l"><span class="os-n">'+(S.pag*POR+i+1)+'</span><span><button class="os-abre" data-ent="'+l[0]+'"><b>'+E(l[1])+"</b></button><small>"+CNPJ(l[0])+" · "+E(D.municipios[l[3]])+'</small></span><span><i class="os-et" style="--c:'+(COR[a]||"#7a7f88")+'">'+E(MAI(a))+"</i></span><span>"+
          (k?'<b class="os-v">'+DIN(k==="paga"?e[2]:k==="empenhada"?e[1]:e[0])+'</b><i class="os-st" style="--c:'+EM[k][1]+'">'+(k==="paga"?"recebida":k==="empenhada"?"empenhada":"só indicada")+"</i>":"<em>–</em>")+"</span><span>"+
          (k&&e[3].length?"<b>"+E(D.autores[e[3][0]])+"</b><small>"+(e[3].length>1?"e mais "+(e[3].length-1)+" · ":"")+E(e[5].split("").map(function(x){return ESF[x];}).join(" e "))+"</small>":"<em>–</em>")+"</span><span>"+
          (r?(r[0]?"<b>"+DIN(r[0])+"</b><small>pagos</small>":"<b>"+r[1]+(r[1]>1?" registros":" registro")+"</b><small>sem pagamento verificado</small>"):l[7]?"<small>"+DIN(l[7])+" até "+l[12]+"</small>":"<em>–</em>")+'</span><span class="os-ct">'+
          (t||m?(t?tel(t):"")+(m?"<small>"+E(m.split(/[;|]/)[0])+"</small>":""):l[17]?'<span class="os-sim">'+["","telefone","e-mail","telefone e e-mail"][l[17]&3]+(l[17]&4?" <small>a conferir</small>":"")+"</span>":l[10]?LK(l[10],"site"):"<em>–</em>")+(ds?'<i class="os-st" style="--c:#b0812c">'+E(ds)+"</i>":"")+"</span></li>";}).join("")+"</ul>"+pag(v.length,S.pag,"entidades")+"</div>"
      :'<p class="os-vazio">Nenhuma entidade passa por estes filtros.</p>')+planilha()+
      '<p class="os-nota">Fontes: '+E(D.fontes.join("; "))+". Levantamento de "+E(String(D.levantado_em||"").split("-").reverse().join("/"))+".</p>";
  }
  function planilha(){
    return '<div class="os-minha"><b>Minha planilha</b><span>'+(P?N(P.n)+" entidades, lida em "+E(new Date(P.em).toLocaleDateString("pt-BR"))+". Fica só neste navegador.":"Abra aqui a sua planilha para ver os seus contatos e as suas anotações nesta lista. Ela é lida neste navegador e não é enviada a lugar nenhum.")+"</span>"+
      '<label class="os-bt">'+(P?"Trocar a planilha":"Abrir a planilha")+'<input type="file" id="os-arq" accept=".xlsx"></label>'+(P?'<button class="os-bt" data-tira="1">Tirar deste navegador</button>':"")+(S.aviso?'<span class="os-aviso" role="alert">'+E(S.aviso)+"</span>":"")+"</div>";}
  function financiadores(){
    var q=LIMPO(S.fq).trim(), I=F.itens, paises={}, formas={};
    I.forEach(function(x){paises[x.pais]=(paises[x.pais]||0)+1; if(x.forma)formas[x.forma]=(formas[x.forma]||0)+1;});
    var v=I.filter(function(x){
      if(q&&LIMPO([x.nome,x.sigla,(x.temas||[]).join(" "),x.o_que_financia,x.pais].join(" ")).indexOf(q)<0)return false;
      if(S.fpais&&x.pais!==S.fpais)return false; if(S.fforma&&x.forma!==S.fforma)return false;
      if(S.fmot==="sim"&&!x.motores.length)return false; if(S.fmot==="nao"&&x.motores.length)return false; if(S.fmot==="aberto"&&!aberta(x))return false; if(S.fmot==="brasil"&&x.aceita_brasil!=="sim")return false; return true;});
    if(S.fpag*POR>=v.length)S.fpag=0;
    return '<p class="os-nota">'+N(F.total)+" fundações, institutos, fundos e organismos que pagam projetos de outras entidades. "+N(F.com_motor)+" já são lidos por um motor de busca do Eldorado.</p>"+
      '<div class="os-filtros"><input class="os-campo" id="os-fq" type="search" aria-label="Buscar financiador" placeholder="nome ou tema" value="'+E(S.fq)+'">'+
      '<select class="os-campo" data-f="fpais" aria-label="País"><option value="">todos os países</option>'+Object.keys(paises).filter(Boolean).sort(function(a,b){return paises[b]-paises[a];}).map(function(p){return op(p,p+" ("+paises[p]+")",S.fpais);}).join("")+"</select>"+
      '<select class="os-campo" data-f="fforma" aria-label="Como recebe pedidos"><option value="">todas as formas de pedir</option>'+Object.keys(formas).sort().map(function(p){return op(p,p+" ("+formas[p]+")",S.fforma);}).join("")+"</select>"+
      '<select class="os-campo" data-f="fmot" aria-label="Situação">'+[["","todas as situações"],["sim","lidos por um motor"],["nao","ainda sem motor"],["brasil","aceitam o Brasil, conferido"],["aberto","com chamada aberta"]].map(function(o){return op(o[0],o[1],S.fmot);}).join("")+"</select>"+
      (S.fq||S.fpais||S.fforma||S.fmot?'<button class="os-bt" data-limpa="1">Limpar filtros</button>':"")+"</div>"+
      (v.length?'<div class="os-fin"><div class="os-cab" aria-hidden="true"><span>Financiador</span><span>País</span><span>Como recebe</span><span>Temas</span><span>Motor de busca</span></div><ul class="os-lista">'+
      v.slice(S.fpag*POR,(S.fpag+1)*POR).map(function(x){return '<li><button class="os-l" data-fin="'+I.indexOf(x)+'"><span><b>'+E(x.nome)+"</b><small>"+E(MAI(x.tipo||""))+"</small></span><span>"+E(x.pais||"não verificado")+"</span><span>"+E(MAI(x.forma||"não verificado"))+"</span><span><small>"+E((x.temas||[]).join(", ")||"não verificado")+"</small></span><span>"+
        (x.motores.length?'<span class="os-sim">'+E(x.motores.join(", "))+"</span>":"<em>ainda não</em>")+"</span></button></li>";}).join("")+"</ul>"+pag(v.length,S.fpag,"financiadores")+"</div>"
      :'<p class="os-vazio">Nenhum financiador passa por estes filtros.</p>');
  }
  function vale(v,cf){return (v||[]).map(function(x){return E(x)+((cf||[]).indexOf(x)>=0?' <span class="meta">(a conferir)</span>':"");}).join(" · ");}
  function linha(r,v){return v?"<p><b>"+r+":</b> "+v+"</p>":"";}
  function real(v){return v?"R$ "+Number(v).toLocaleString("pt-BR",{maximumFractionDigits:0}):"–";}
  function dia(d){return E(String(d||"").split("-").reverse().join("/"));}
  function dobra(t,n,corpo,aberta){return corpo?'<details class="os-dob"'+(aberta?" open":"")+"><summary>"+t+(n?" <b>"+N(n)+"</b>":"")+"</summary>"+corpo+"</details>":"";}
  function campos(v){return '<dl class="os-dl">'+v.filter(function(x){return x[1];}).map(function(x){return "<div><dt>"+E(x[0])+"</dt><dd>"+(x[2]?x[1]:E(x[1]))+"</dd></div>";}).join("")+"</dl>";}
  function tabEmendas(v){return '<div class="os-rol"><table><thead><tr><th>Parlamentar</th><th>Objeto</th><th class="n">Destinado</th><th class="n">Empenhado</th><th class="n">Pago</th></tr></thead><tbody>'+v.map(function(r){
    var d=r.destinado, p=r.pago||(r.situacao==="pago"?r.valor:0), em=r.empenhado; if(!d&&!p&&!em)d=r.valor;
    return "<tr><td><b>"+E(r.autor||r.origem||"")+'</b><br><span class="meta">'+E([r.ano,r.mecanismo&&/^emenda (federal|estadual|municipal) \S/.test(r.mecanismo)?r.mecanismo.replace("emenda ","nº ").replace(/nº (\S+) (.+)/,"$1, nº $2"):r.esfera].filter(Boolean).join(", "))+"</span></td><td>"+E(r.objeto||r.mecanismo||"")+'<br><span class="meta">'+E(MAI(SIT[r.situacao]||r.situacao||""))+(r.data?", empenho de "+dia(r.data):"")+(r.andamento?" · na fonte: "+E(r.andamento.toLowerCase()):"")+(r.processo?" · processo "+E(r.processo):"")+(U(r.fonte)?" · "+LK(r.fonte,"fonte"):"")+'</span></td><td class="n">'+real(d)+'</td><td class="n">'+real(em)+'</td><td class="n">'+real(p)+"</td></tr>";}).join("")+"</tbody></table></div>";}
  function abre(cnpj){
    var l=D.linhas.filter(function(x){return x[0]===cnpj;})[0]; if(!l)return;
    var mostra=function(){var f=(FI||{})[cnpj]||{}, c=f.contato||{}, todos=f.recursos||[], ps=f.projetos||[], A=D.ano, k=sitEm(l), e=l[15]||[0,0,0], r16=l[16]||[0,0], area=D.areas[l[4]];
      var em=todos.filter(function(r){return r.tipo==="emenda";}).sort(function(a,b){return (b.ano||0)-(a.ano||0);}), rs=todos.filter(function(r){return r.tipo!=="emenda";});
      var cd={}, x=CA&&CA.itens[cnpj]; if(x)CA.campos.forEach(function(n,i){cd[n]=x[i];});
      var meus=P&&P.itens[cnpj]?P.colunas.map(function(n,i){return [n,P.itens[cnpj][i]];}).filter(function(y){return y[1]&&y[0]!=="Ordem";}):[];
      var pin=function(v,t){return '<div class="os-pin"><b>'+v+"</b><span>"+t+"</span></div>";};
      window.abreModal('<h3 style="margin:0">'+E(l[1])+'</h3><div class="os-tags"><i class="os-et cl" style="--c:'+(COR[area]||"#7a7f88")+'">'+E(MAI(area))+'</i><span class="meta">'+E(D.municipios[l[3]])+", GO</span>"+(k?'<i class="os-st" style="--c:'+EM[k][1]+'">'+E(EM[k][0]+(k==="paga"?" em "+A:""))+"</i>":"")+"</div>",'<div class="os-f">'+
        '<div class="os-pins">'+pin(e[2]?DIN(e[2]):k?"R$ 0":"–","emenda paga em "+A)+pin(k?DIN(Math.max(e[0],e[1])):"–","emenda destinada em "+A)+pin(r16[0]?DIN(r16[0]):r16[1]?N(r16[1])+(r16[1]>1?" registros":" registro"):"–","recursos de "+A+(r16[1]&&!r16[0]?", sem pagamento verificado":", todas as fontes"))+pin(l[7]?DIN(l[7]):"–","pago em todos os anos")+"</div>"+
        (meus.length?'<div class="os-meu"><h4>Da minha planilha <small class="meta">só neste navegador</small></h4>'+campos(meus.map(function(y){return y[0]==="Telefone"?[y[0],tel(y[1])+(/[;|]/.test(y[1])?E(y[1].slice(y[1].search(/[;|]/))):""),1]:y;}))+"</div>":"")+
        "<h4>Contato</h4>"+(l[10]||c.telefones||c.emails||c.endereco||f.redes?campos([["Telefone",vale(c.telefones,c.conferir),1],["E-mail",vale(c.emails,c.conferir),1],["Site",l[10]?LK(l[10])+(l[11]?"":' <span class="meta">(a confirmar se é da entidade)</span>'):"",1],["Redes",Object.keys(f.redes||{}).map(function(n){return U(f.redes[n])?LK(f.redes[n],MAI(n)):E(MAI(n)+": "+f.redes[n]);}).join(" · "),1],["Endereço",c.endereco||""],["De onde veio",c.fonte?(U(c.pagina)?LK(c.pagina,c.fonte):E(c.fonte))+(c.data?", "+dia(c.data):""):"",1]]):"<p>Nenhum contato publicado pela entidade nas fontes lidas.</p>")+
        dobra("Dados cadastrais completos",0,campos([["CNPJ",CNPJ(l[0])],["Razão social",l[2]||l[1]],["Nome usado",l[1]],["Situação na Receita",MAI(cd.situacao)],["Natureza jurídica",MAI(D.naturezas[l[5]])],["Abertura",dia(cd.abertura)||l[6]],["Atividade principal",cd.cnae],["Área de atuação",MAI(area)],["Município",D.municipios[l[3]]+", GO"],["Bairro",cd.bairro],["Endereço",cd.endereco],["CEP",String(cd.cep||"").replace(/^(\d{5})(\d{3})$/,"$1-$2")],["Filiais em Goiás",cd.filiais?String(cd.filiais):""],["Conferido em",cd.conferido?dia(cd.conferido):""]]))+
        "<h4>Emendas parlamentares</h4>"+(em.length?tabEmendas(em.slice(0,10))+dobra("Demais emendas",em.length-10>0?em.length-10:0,em.length>10?tabEmendas(em.slice(10)):""):"<p>Nenhuma emenda achada nas fontes lidas.</p>")+
        dobra("Outros recursos",rs.length,rs.length?'<div class="os-rol"><table><thead><tr><th>Quem deu</th><th>Como</th><th>Ano</th><th class="n">Valor</th></tr></thead><tbody>'+rs.map(function(r){return "<tr><td>"+E(r.origem||"")+"</td><td>"+E(r.mecanismo||"")+'<br><span class="meta">'+E(SIT[r.situacao]||r.situacao||"")+(U(r.fonte)?" · "+LK(r.fonte,"fonte"):"")+"</span></td><td>"+E(r.ano||"–")+'</td><td class="n">'+real(r.valor)+"</td></tr>";}).join("")+"</tbody></table></div>"+(f.n_recursos>todos.length?'<p class="meta">Mostramos '+todos.length+" de "+f.n_recursos+" registros.</p>":""):"")+
        dobra("Projetos",f.n_projetos||ps.length,ps.length?ps.map(function(p){return "<p><b>"+E(p.nome)+"</b>"+(p.ano?" ("+E(p.ano)+")":"")+(p.o_que?". "+E(p.o_que):"")+' <span class="meta">'+E(p.via||"")+(U(p.fonte)?" · "+LK(p.fonte,"fonte"):"")+"</span></p>";}).join("")+(f.n_projetos>ps.length?'<p class="meta">Mostramos '+ps.length+" de "+f.n_projetos+".</p>":""):"")+
        dobra("Quem apoia, segundo o site da entidade",(f.apoiadores||[]).length,f.apoiadores?"<p>"+f.apoiadores.map(function(a){return E(a.nome)+(a.rotulo?" ("+E(a.rotulo)+")":"");}).join(", ")+"</p>":"")+
        dobra("Títulos e certificações",(f.titulos||[]).length,f.titulos?f.titulos.map(function(t){return "<p>"+E(t.titulo)+": "+E(t.situacao||"")+(t.fim?", até "+dia(t.fim):"")+"</p>";}).join(""):"")+
        dobra("Trajetória",0,f.trajetoria?"<p>"+E(f.trajetoria)+(U(f.trajetoria_fonte)?" "+LK(f.trajetoria_fonte,"Fonte"):"")+"</p>":"")+
        '<p class="meta" style="margin-top:14px">'+(todos.length||ps.length?"":"Recursos e projetos: não verificado, porque nenhuma das listas lidas traz esta entidade. ")+E((f.fontes||[]).join("; "))+"</p></div>");};
    if(FI&&CA)return mostra();
    Promise.all([baixa("oscs_fichas.json"),baixa("oscs_cadastro.json")]).then(function(x){FI=x[0];CA=x[1];mostra();}).catch(function(){FI=CA=null;window.abreModal("<h3 style=\"margin:0\">"+E(l[1])+"</h3>","<p>A ficha não carregou. Feche e tente de novo.</p>");});
  }
  function abreFin(i){var x=F.itens[i]; if(!x)return; var a=aberta(x)||{}, p=x.prova||{};
    window.abreModal('<h3 style="margin:0">'+E(x.nome)+'</h3><div class="meta">'+E(MAI(x.tipo||""))+" · "+E(x.pais||"")+"</div>",'<div class="os-f">'+
      linha("O que financia",E(x.o_que_financia||""))+linha("Temas",E((x.temas||[]).join(", ")))+linha("Como recebe pedidos",E(x.forma||"não verificado"))+linha("Quando costuma abrir",E(x.periodo||""))+linha("Valor",E(x.valor||""))+
      linha("Aceita organização do Brasil",E(x.aceita_brasil||"não verificado"))+linha("Restrição",E(x.restricao||""))+linha("Exigências",E(x.exigencias||""))+
      (a.titulo?linha("Aberto agora",(U(a.url)?LK(a.url,a.titulo):E(a.titulo))+(a.ate?" · prazo: "+E(a.ate.split("-").reverse().join("/")):a.prazo?" · prazo: "+E(a.prazo):"")):"")+
      linha("Página das chamadas",U(x.pagina_editais)?LK(x.pagina_editais):"não verificada")+linha("Site",LK(x.site))+
      linha("Motor de busca",x.motores.length?E(x.motores.join(", ")):"nenhum motor lê este site ainda")+
      (p.trecho?'<h4>Trecho da página</h4><p>“'+E(p.trecho)+"” "+(U(p.url)?LK(p.url,"Fonte"):"")+"</p>":"")+"</div>");}
  function desenha(foco){
    var c=el(); if(!c)return;
    c.innerHTML=abas()+(S.aba==="ent"?(D?entidades():'<p class="os-vazio">Carregando as entidades…</p>'):(F?financiadores():'<p class="os-vazio">Carregando os financiadores…</p>'));
    if(foco){var i=document.getElementById(foco); if(i){i.focus();var n=i.value.length;i.setSelectionRange(n,n);}}
  }
  var espera;
  function liga(c){ if(c.dataset.ok)return; c.dataset.ok="1";
    c.addEventListener("click",function(ev){var b=ev.target.closest("button"); if(!b)return;
      if(b.dataset.cad){S.aba=b.dataset.cad;carrega();}
      else if(b.dataset.em!=null){S.em=S.em===b.dataset.em?"":b.dataset.em;S.pag=0;desenha();}
      else if(b.dataset.tira)window.OscsArquivo.apaga().then(function(){P=null;S.des="";S.aviso="";if(S.ordem==="destaque")S.ordem="emenda";desenha();});
      else if(b.dataset.ent)abre(b.dataset.ent); else if(b.dataset.fin)abreFin(+b.dataset.fin);
      else if(b.dataset.pag){if(S.aba==="ent")S.pag=+b.dataset.pag;else S.fpag=+b.dataset.pag;desenha();c.scrollIntoView({block:"start"});}
      else if(b.dataset.limpa){if(S.aba==="ent"){S.q=S.area=S.mun=S.com=S.em=S.aut=S.des="";S.pag=0;}else{S.fq=S.fpais=S.fforma=S.fmot="";S.fpag=0;}desenha();}});
    c.addEventListener("change",function(ev){if(ev.target.id==="os-arq")return traz(ev.target.files[0]); var f=ev.target.dataset.f; if(!f)return; S[f]=ev.target.value; S.pag=0;S.fpag=0; desenha();});
    c.addEventListener("input",function(ev){var i=ev.target.id; if(i!=="os-q"&&i!=="os-fq")return; clearTimeout(espera); espera=setTimeout(function(){S[i==="os-q"?"q":"fq"]=document.getElementById(i).value;S.pag=0;S.fpag=0;desenha(i);},300);});}
  function traz(a){if(!a)return; S.aviso="Lendo a planilha…"; desenha();
    a.arrayBuffer().then(window.OscsArquivo.ler).then(function(x){P=x;S.aviso="";S.pag=0;if(x.colunas.indexOf("Ordem")>=0)S.ordem="destaque";desenha();return window.OscsArquivo.guarda(x);})
      .catch(function(e){S.aviso=P?"A planilha abriu, mas este navegador não deixou guardar: abra de novo na próxima vez.":(e&&e.message)||"A planilha não abriu.";desenha();});}
  var lido=0;
  function carrega(){desenha();
    if(!lido&&window.OscsArquivo){lido=1;window.OscsArquivo.volta().then(function(x){if(x&&x.itens){P=x;if(D)desenha();}});}
    var falhou=function(){var c=el(); if(c)c.innerHTML=abas()+'<p class="os-vazio">A lista não carregou. Recarregue a página para tentar de novo.</p>';};
    if(S.aba==="ent"&&!D)baixa("oscs_goias.json").then(function(x){D=x;desenha();}).catch(falhou);
    if(S.aba==="fin"&&!F)baixa("financiadores.json").then(function(x){F=x;desenha();}).catch(falhou);}
  window.desenhaOscs=function(){var c=el(); if(!c)return; liga(c); carrega();};
})();
