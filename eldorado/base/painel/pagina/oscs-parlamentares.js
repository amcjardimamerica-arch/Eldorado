/* R102 (titular, 28/12/2026): para onde cada parlamentar mandou emendas e para quais entidades, por ano. O que foi pago e o que só foi indicado
   nunca se somam. Prefeitura, fundo, órgão público e quem não está na lista aparecem só aqui, à parte das entidades. O que o Estado ou a União mandou
   à Prefeitura e ela repassou à entidade aparece sem entrar no total, porque já está no que foi à Prefeitura. A emenda de vários autores não se divide: aparece
   em cada um, marcada como conjunta, e fica fora do total próprio. */
(function(){
  var X=window.OscsUtil, E=X.E, N=X.N, DIN=X.DIN, MAI=X.MAI, dobra=X.dobra, L=null, busca=null, espera=0, S={q:"",anos:[],esf:"",mun:"",ordem:"osc",pag:0};
  function sobe(){return busca=busca||X.baixa("oscs_parlamentares.json").then(function(x){L=x;X.desenha();}).catch(function(){busca=null;X.falhou();});}
  function vale(a,e){return (!S.anos.length||S.anos.indexOf(a)>=0)&&(!S.esf||e===S.esf);}
  /* o que passa pelos filtros: pago às entidades, sem pagamento verificado, em conjunto com outros e pago a órgão público */
  function conta(p,livre){var r={pago:0,falta:0,junto:0,rep:0,pub:0,pubf:0,ent:{},lug:{},esf:{},ne:0,nl:0,n:0};
    p[2].forEach(function(x){if(!vale(x[0],x[1])||(!livre&&S.mun!==""&&x[3]!==+S.mun))return; r.n++; r.ent[x[2]]=1; if(L.municipios[x[3]]!==L.sem_municipio)r.lug[x[3]]=1; if(x[1])r.esf[x[1]]=1; if(x[7]===2)r.rep+=x[4]; else if(x[7])r.junto+=x[4]+x[5]; else{r.pago+=x[4]; r.falta+=x[5];}});
    p[3].forEach(function(x){if(!vale(x[0],x[1])||(!livre&&S.mun!==""&&x[2]!==+S.mun))return; r.n++; r.pub+=x[5]; r.pubf+=x[6]; if(L.municipios[x[2]]!==L.sem_municipio)r.lug[x[2]]=1; r.esf[x[1]]=1;});
    r.ne=Object.keys(r.ent).length; r.nl=Object.keys(r.lug).length; return r;}
  function cargo(p,c){return p[1]==="grupo"?"Emenda coletiva":p[1]==="sem"?"A fonte não diz quem mandou":(p[4][0]?[p[4][0]]:["m","e","f"].filter(function(k){return c.esf[k];}).map(function(k){return L.cargos[k];})).map(MAI).join("; ")+(p[4][1]?" · "+p[4][1]:"");}
  function lets(c){return '<span class="os-lets">'+["m","e","f"].filter(function(k){return c.esf[k];}).map(function(k){return X.letra(k,1,"emenda "+X.ORI[k][1]);}).join("")+"</span>";}
  function quando(){return S.anos.length?" em "+X.lista(S.anos):"";}
  function soFed(){return "O que foi a prefeituras, fundos, órgãos e outros destinos: "+["f","e","m"].filter(function(k){return L.publico[k];}).map(function(k){var a=L.publico[k]; return {f:"emendas federais",e:"do Estado",m:"de Goiânia"}[k]+" de "+a[0]+" a "+a[a.length-1];}).join(", ")+". O que está sem pagamento verificado é o que a lei destinou e a fonte ainda não mostra pago.";}
  function tela(){
    if(!L||!X.dados()){if(!L)sobe();return '<p class="os-vazio">Carregando os parlamentares…</p>';}
    var q=X.LIMPO(S.q).trim(), D=X.dados(), nome={}; if(q.length>3)D.linhas.forEach(function(l){if(X.LIMPO(l[1]+" "+l[2]).indexOf(q)>=0)nome[l[0]]=1;});
    var v=L.linhas.map(function(p,i){return {p:p,i:i,c:conta(p)};}).filter(function(o){return o.c.n&&(!q||X.LIMPO(o.p[0]).indexOf(q)>=0||o.p[2].some(function(x){return nome[x[2]]&&vale(x[0],x[1]);}));});
    var por={osc:function(o){return o.c.pago;},tudo:function(o){return o.c.pago+o.c.pub;},falta:function(o){return o.c.falta+o.c.pubf;},ent:function(o){return o.c.ne;},lug:function(o){return o.c.nl;}}[S.ordem];
    v.sort(function(a,b){return (a.p[1]==="sem")-(b.p[1]==="sem")||(por?por(b)-por(a):0)||a.p[0].localeCompare(b.p[0],"pt");}); if(S.pag*X.POR>=v.length)S.pag=0;
    var chip=function(k,val,t,cor){return '<button class="os-chip" data-pl-'+k+'="'+val+'" aria-pressed="'+(k==="ano"?S.anos.indexOf(val)>=0:S.esf===val)+'"'+(cor?' style="--c:'+cor+'"':"")+">"+t+"</button>";};
    return '<div class="os-chips" role="group" aria-label="Anos: marque um ou mais; sem nenhum, todo o período">'+L.anos.map(function(a){return chip("ano",a,a);}).join("")+'</div><div class="os-chips" role="group" aria-label="Origem da emenda">'+["m","e","f"].map(function(k){return chip("esf",k,"<b>"+X.ORI[k][0]+"</b> "+X.ORI[k][1],X.ORI[k][2]);}).join("")+"</div>"+
      '<p class="os-sr" role="status">'+N(v.length)+" parlamentares"+quando()+'</p><div class="os-filtros"><input class="os-campo" id="os-pl-q" type="search" aria-label="Buscar parlamentar ou entidade" placeholder="parlamentar ou entidade" value="'+E(S.q)+'">'+
      '<select class="os-campo" data-pl-f="mun" aria-label="Município de destino"><option value="">todos os municípios</option>'+L.municipios.map(function(m,i){return [m,i];}).sort(function(a,b){return a[0].localeCompare(b[0],"pt");}).map(function(m){return X.op(m[1],m[0],S.mun);}).join("")+"</select>"+
      '<select class="os-campo" data-pl-f="ordem" aria-label="Ordem">'+[["osc","mais pago a entidades"],["tudo","mais pago no total"],["falta","mais indicado e ainda não pago"],["ent","mais entidades"],["lug","mais municípios"],["nome","ordem alfabética"]].map(function(o){return X.op(o[0],o[1],S.ordem);}).join("")+"</select>"+
      (S.q||S.anos.length||S.esf||S.mun!==""?'<button class="os-bt" data-pl-limpa="1">Limpar filtros</button>':"")+"</div>"+
      (v.length?'<div class="os-par"><div class="os-cab" aria-hidden="true"><span>Parlamentar</span><span>Origem</span><span class="n">Municípios</span><span class="n">Entidades</span><span class="n">Pago a entidades'+quando()+'</span><span class="n">Pago a prefeituras e outros</span></div><ul class="os-lista">'+
      v.slice(S.pag*X.POR,(S.pag+1)*X.POR).map(function(o){var c=o.c; return '<li><button class="os-l" data-pl="'+o.i+'"><span><b>'+E(o.p[0])+"</b><small>"+E(cargo(o.p,c))+"</small></span><span>"+lets(c)+'</span><span class="n" data-r="municípios">'+N(c.nl)+'</span><span class="n" data-r="entidades">'+N(c.ne)+'</span><span class="n" data-r="pago a entidades">'+(c.pago?'<b class="os-v">'+DIN(c.pago)+"</b>":"<em>–</em>")+(c.falta?"<small>"+DIN(c.falta)+" sem pagamento verificado</small>":"")+(c.junto?"<small>"+DIN(c.junto)+" em conjunto</small>":"")+(c.rep?"<small>"+DIN(c.rep)+" pela Prefeitura</small>":"")+'</span><span class="n" data-r="pago a prefeituras e outros">'+(c.pub?DIN(c.pub):"<em>–</em>")+(c.pubf?"<small>"+DIN(c.pubf)+" sem pagamento verificado</small>":"")+"</span></button></li>";}).join("")+"</ul>"+X.pag(v.length,S.pag,"parlamentares").replace(/data-pag=/g,"data-pl-pag=")+"</div>"
      :'<p class="os-vazio">Nenhum parlamentar passa por estes filtros.</p>')+
      '<p class="os-nota">'+soFed()+" O ano é o do pagamento; sem pagamento, o da emenda. A emenda assinada por vários autores aparece em cada um, sem dividir o valor.</p>";
  }
  function anosDe(o){var a=Object.keys(o).map(Number).filter(Boolean).sort(function(x,y){return y-x;}); return a.join(", ")+(o[0]?(a.length?" e ":"")+"sem ano":"");}
  function abre(i){
    var p=L.linhas[i], D=X.dados(), c=conta(p,1), nm={}, an={}, lug={}, ent={}, pub={}; D.linhas.forEach(function(l){nm[l[0]]=l;});
    p[2].filter(function(x){return vale(x[0],x[1]);}).forEach(function(x){var a=an[x[0]]=an[x[0]]||[0,0,0,0], g=lug[x[3]]=lug[x[3]]||[0,0,{},0,0], e=ent[x[2]]=ent[x[2]]||{pg:0,fa:0,jt:0,rp:0,a:{}};
      e.a[x[0]]=1; g[2][x[2]]=1; if(x[7]===2)e.rp+=x[4]; else if(x[7])e.jt+=x[4]+x[5]; else{a[0]+=x[4];a[1]+=x[5];g[0]+=x[4];g[3]+=x[5];e.pg+=x[4];e.fa+=x[5];}});
    p[3].filter(function(x){return vale(x[0],x[1]);}).forEach(function(x){var a=an[x[0]]=an[x[0]]||[0,0,0,0], g=lug[x[2]]=lug[x[2]]||[0,0,{},0,0]; a[2]+=x[5]; a[3]+=x[6]; g[1]+=x[5]; g[4]+=x[6]; var k=x[4]+"|"+x[2]+"|"+x[3], u=pub[k]=pub[k]||{v:0,f:0,a:{},t:x[3]}; u.v+=x[5]; u.f+=x[6];u.a[x[0]]=1;});
    var tab=function(cab,ls){return '<div class="os-rol os-plt"><table><thead><tr>'+cab.map(function(h,j){return "<th"+(j?' class="n"':"")+">"+h+"</th>";}).join("")+"</tr></thead><tbody>"+ls.map(function(l){return "<tr>"+l.map(function(x,j){return "<td"+(j?' class="n" data-r="'+E(cab[j])+'"':"")+">"+x+"</td>";}).join("")+"</tr>";}).join("")+"</tbody></table></div>";};
    var m=function(v){return v?X.real(v):"–";}, pin=function(v,t){return '<div class="os-pin"><b>'+v+"</b><span>"+t+"</span></div>";};
    var es=Object.keys(ent).sort(function(a,b){return ent[b].pg-ent[a].pg||ent[b].fa+ent[b].jt+ent[b].rp-ent[a].fa-ent[a].jt-ent[a].rp;}), ps=Object.keys(pub).sort(function(a,b){return pub[b].v-pub[a].v||pub[b].f-pub[a].f;}), ls=Object.keys(lug).sort(function(a,b){return lug[b][0]+lug[b][1]-lug[a][0]-lug[a][1]||lug[b][3]+lug[b][4]-lug[a][3]-lug[a][4];});
    window.abreModal('<h3 style="margin:0">'+E(p[0])+'</h3><div class="os-tags"><span class="meta">'+E(cargo(p,c))+(S.anos.length?" · só "+X.lista(S.anos):"")+"</span></div>",'<div class="os-f">'+
      '<div class="os-pins">'+pin(c.pago?DIN(c.pago):"–","pago a entidades")+pin(c.falta?DIN(c.falta):"–","a entidades, sem pagamento verificado")+pin(c.pub?DIN(c.pub):"–","pago a prefeituras, fundos, órgãos e outros")+(c.pubf?pin(DIN(c.pubf),"a prefeituras e outros, sem pagamento verificado"):"")+pin(N(c.nl),c.nl===1?"município":"municípios")+"</div>"+
      (c.junto?"<p>Mais "+DIN(c.junto)+" em emendas assinadas com outros autores: não entram nos totais.</p>":"")+(c.rep?"<p>Mais "+DIN(c.rep)+" que a Prefeitura de Goiânia repassou a entidades com dinheiro destas emendas: não entram no total, porque já estão no que foi à Prefeitura.</p>":"")+
      (window.OscsEmendas&&p[1]!=="sem"?'<p><button class="os-bt" data-pl-em="'+i+'">Ver cada emenda, o destino na lei e o processo</button></p>':"")+"<h4>Ano a ano</h4>"+tab(["Ano","Pago a entidades","Sem pagamento verificado","Pago a prefeituras e outros","Prefeituras e outros, sem pagamento verificado"],Object.keys(an).sort(function(a,b){return b-a;}).map(function(a){return ["<b>"+(+a||"Sem ano")+"</b>",m(an[a][0]),m(an[a][1]),m(an[a][2]),m(an[a][3])];}))+
      dobra("Para onde mandou",ls.length,tab(["Município","Entidades","Pago a entidades","Pago a prefeituras e outros","Sem pagamento verificado"],ls.map(function(k){var g=lug[k]; return ["<b>"+E(L.municipios[k])+"</b>",N(Object.keys(g[2]).length),m(g[0]),m(g[1]),m(g[3]+g[4])];})),1)+
      dobra("Para quais entidades",es.length,es.length?tab(["Entidade","Anos","Pago","Sem pagamento verificado"],es.map(function(k){var e=ent[k], l=nm[k]; return ['<button class="os-lkc" data-pl-ent="'+k+'">'+E(l?l[1]:k)+"</button>"+(l?'<br><span class="meta">'+E(D.municipios[l[3]]+" · "+D.areas[l[4]])+"</span>":""),anosDe(e.a),m(e.pg),m(e.fa)+(e.jt?"<small>"+m(e.jt)+" em conjunto</small>":"")+(e.rp?"<small>"+m(e.rp)+" pela Prefeitura</small>":"")];})):"",1)+
      dobra("Para quais prefeituras, fundos, órgãos e outros destinos",ps.length,ps.length?tab(["Quem recebeu","Anos","Pago","Sem pagamento verificado"],ps.map(function(k){var s=k.split("|"); return ["<b>"+E(X.FRA(L.quem[s[0]]))+'</b><br><span class="meta">'+E(L.municipios[s[1]]+" · "+L.tipos[pub[k].t])+"</span>",anosDe(pub[k].a),m(pub[k].v),m(pub[k].f)];})):"")+
      '<p class="meta">'+soFed()+"</p></div>");
  }
  function foca(sel){X.desenha(); var b=document.querySelector&&document.querySelector(sel); if(b)b.focus();}
  document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-pl],[data-pl-ano],[data-pl-esf],[data-pl-pag],[data-pl-limpa],[data-pl-ent],[data-pl-em]"); if(!b)return; var d=b.dataset;
    if(d.pl)abre(+d.pl); else if(d.plEnt)X.abre(d.plEnt);
    else if(d.plEm){var m=document.getElementById("modal"); if(m&&m.open)m.close(); window.OscsEmendas.filtra({q:L.linhas[+d.plEm][0],esf:S.esf,mun:"",para:"",sit:"",pag:0,anos:S.anos.length?S.anos.slice():L.anos.slice()}); X.vai("eme");}
    else if(d.plAno){var y=+d.plAno; S.anos=S.anos.indexOf(y)>=0?S.anos.filter(function(a){return a!==y;}):S.anos.concat(y).sort(); S.pag=0; foca('[data-pl-ano="'+y+'"]');}
    else if(d.plEsf){S.esf=S.esf===d.plEsf?"":d.plEsf; S.pag=0; foca('[data-pl-esf="'+d.plEsf+'"]');}
    else if(d.plPag){S.pag=+d.plPag; X.desenha(); var c=document.getElementById("oscs-caixa"); if(c)c.scrollIntoView({block:"start"});}
    else if(d.plLimpa){S.q=S.esf=S.mun="";S.anos=[];S.pag=0;X.desenha();}});
  document.addEventListener("change",function(ev){var f=ev.target.dataset&&ev.target.dataset.plF; if(!f)return; S[f]=ev.target.value; S.pag=0; X.desenha();});
  document.addEventListener("input",function(ev){if(ev.target.id!=="os-pl-q")return; clearTimeout(espera); espera=setTimeout(function(){S.q=document.getElementById("os-pl-q").value; S.pag=0; X.desenha("os-pl-q");},300);});
  window.OscsParlamentares={tela:tela,abre:abre};
})();
