/* R105 (titular, 28/12/2026): cada emenda com o destino que a lei do orçamento deu, cada mudança de destino, o processo de aprovação com as etapas do plano
   de trabalho e os pagamentos, com quem recebeu e o município. Os dados vêm um arquivo por esfera e ano, só quando a pessoa pede aquele ano. */
(function(){
  var X=window.OscsUtil, E=X.E, N=X.N, DIN=X.DIN, real=X.real, dia=X.dia, dobra=X.dobra, L=null, busca=null, espera=0, V={}, S={q:"",anos:[],esf:"",mun:"",para:"",sit:"",ordem:"valor",pag:0};
  var DOC={e:"Empenho",f:"Ordem bancária",m:"Empenho"};
  function sobe(){return busca=busca||X.baixa("oscs_emendas.json").then(function(x){L=x; if(!S.anos.length)S.anos=[ultimo()]; X.desenha();}).catch(function(){busca=null;X.falhou();});}
  function ultimo(){var a=anos(); return a[a.length-1];}
  function anos(){var a={}; Object.keys(L.anos).forEach(function(s){Object.keys(L.anos[s]).forEach(function(y){a[y]=1;});}); return Object.keys(a).map(Number).sort();}
  function traz(k){return V[k]&&V[k].then?V[k]:V[k]?Promise.resolve(V[k]):(V[k]=X.baixa("oscs_emendas_"+k+".json").then(function(x){x.emendas.forEach(function(e){e.k=k;e.esf=k.charAt(0);e.ano=+k.slice(1);}); V[k]=x; return x;}).catch(function(){delete V[k]; throw 0;}));}
  function pedidos(){var r=[]; ["m","e","f"].forEach(function(s){if(S.esf&&S.esf!==s)return; S.anos.forEach(function(a){if((L.anos[s]||{})[a])r.push(s+a);});}); return r;}
  function destino(e){return e.de||e.lei||[];}
  function todas(e){return destino(e).concat((e.pg||[]).map(function(p){return [p[1],p[2],p[3],p[4],p[5],""];}),(e.em||[]).map(function(p){return [p[1],p[2],p[3],p[4],p[5],""];}),(e.pl||[]).map(function(p){return [p.q,p.c,p.t,p.m,p.v,p.o];}));}
  /* para quem foi: quem recebeu; sem pagamento, quem está na lei ou no plano */
  function quem(e){var g={}, r=[], v=(e.pg||[]).concat(e.em||[]); var poe=function(q,c,t,m,x){if(!q&&!m&&t!=="d")return; var k=(c||q)+"|"+m; if(!g[k]){g[k]=[q,c,t,m,0];r.push(g[k]);} g[k][4]+=x||0;};
    v.forEach(function(p){poe(p[1],p[2],p[3],p[4],p[5]);}); if(!r.length)(e.pl||[]).forEach(function(p){poe(p.q,p.c,p.t,p.m,p.v);}); if(!r.length||e.esf==="e")destino(e).forEach(function(l){if(!r.some(function(z){return (l[1]&&z[1]===l[1])||(l[3]&&z[3]===l[3]);}))poe(l[0],l[1],l[2],l[3],0);});
    return r.sort(function(a,b){return b[4]-a[4];});}
  function pago(e){return (e.pg||[]).reduce(function(t,p){return t+(p[9]&&p[9].length?0:p[5]);},0);}
  function valor(e){return Math.max(pago(e),destino(e).reduce(function(t,l){return t+(l[4]||0);},0));}
  /* mudou de destino: a portaria do Estado diz; em Goiânia, a lei indicava outra entidade */
  function mudou(e){return !!e.rd||(e.mu||[]).some(function(m){return m[4].indexOf("destino")>=0;});}
  function sit(e){return X.MAI(e.s1||"")+(mudou(e)?" · destino alterado":"");}
  function texto(e){return e.tx=e.tx||X.LIMPO([e.n,e.c,e.a,(e.pr||[]).join(" ")].concat(todas(e).map(function(l){return l[0]+" "+l[1]+" "+l[3]+" "+l[5];}),(e.mu||[]).map(function(m){return m[2].concat(m[3]).map(function(l){return l[0]+" "+l[3];}).join(" ");}),(e.pl||[]).map(function(p){return [p.n,p.cv,p.k].join(" ");}),(e.pg||[]).map(function(p){return [p[6],p[7],p[8],p[11],(p[12]||[]).join(" ")].join(" ");})).join(" "));}
  function serve(e,q){
    if(q&&!q.split(/\s+/).every(function(w){return texto(e).indexOf(w)>=0;}))return false;
    if(S.mun&&!todas(e).some(function(l){return l[3]===S.mun;}))return false;
    if(S.para){var t=todas(e).map(function(l){return l[2];}); if(S.para==="o"&&t.indexOf("o")<0||S.para==="m"&&t.indexOf("m")<0||S.para==="x"&&!t.some(function(z){return "eupsx".indexOf(z)>=0;}))return false;}
    if(S.sit==="mudou"&&!mudou(e))return false;
    if(S.sit==="paga"&&!pago(e)||S.sit==="falta"&&pago(e))return false; return true;}
  function chip(k,v,t,at,cor){return '<button class="os-chip" data-em-'+k+'="'+v+'" aria-pressed="'+at+'"'+(cor?' style="--c:'+cor+'"':"")+">"+t+"</button>";}
  function tela(){
    if(!L){sobe();return '<p class="os-vazio">Carregando as emendas…</p>';}
    var ks=pedidos(), falta=ks.filter(function(k){return !V[k]||V[k].then;});
    if(falta.length)Promise.all(falta.map(traz)).then(function(){X.desenha();}).catch(function(){X.falhou();});
    var es=[]; ks.forEach(function(k){if(V[k]&&!V[k].then)es=es.concat(V[k].emendas);});
    var q=X.LIMPO(S.q).trim(), muns={}; es.forEach(function(e){todas(e).forEach(function(l){if(l[3])muns[l[3]]=1;});}); if(S.mun)muns[S.mun]=1;
    var v=es.filter(function(e){return serve(e,q);}), tot=0, tl=0, nm=0; v.forEach(function(e){tot+=pago(e);tl+=valor(e);nm+=mudou(e)?1:0;});
    v.sort(S.ordem==="pago"?function(a,b){return pago(b)-pago(a);}:S.ordem==="num"?function(a,b){return b.ano-a.ano||String(a.n).localeCompare(String(b.n),"pt",{numeric:true});}:S.ordem==="autor"?function(a,b){return (a.a||"zz").localeCompare(b.a||"zz","pt");}:function(a,b){return valor(b)-valor(a);}); if(S.pag*X.POR>=v.length)S.pag=0;
    var sel=function(f,r,os){return '<select class="os-campo" data-em-f="'+f+'" aria-label="'+r+'">'+os.map(function(o){return X.op(o[0],o[1],S[f]);}).join("")+"</select>";};
    return '<div class="os-chips" role="group" aria-label="Ano da emenda: marque um ou mais">'+anos().map(function(a){return chip("ano",a,a,S.anos.indexOf(a)>=0);}).join("")+'</div><div class="os-chips" role="group" aria-label="Origem da emenda">'+["m","e","f"].map(function(k){return chip("esf",k,"<b>"+X.ORI[k][0]+"</b> "+X.ORI[k][1],S.esf===k,X.ORI[k][2]);}).join("")+"</div>"+
      '<div class="os-filtros"><input class="os-campo" id="os-em-q" type="search" aria-label="Buscar emenda" placeholder="parlamentar, entidade, número ou processo" value="'+E(S.q)+'">'+
      sel("mun","Município de destino",[["","todos os municípios"]].concat(Object.keys(muns).sort(function(a,b){return a.localeCompare(b,"pt");}).map(function(m){return [m,m];})))+
      sel("para","Para quem foi",[["","para todos"],["o","para entidades"],["m","para prefeituras e fundos"],["x","para outros destinos"]])+
      sel("sit","Situação",[["","toda situação"],["paga","com pagamento"],["falta","sem pagamento na fonte"],["mudou","destino alterado depois da lei"]])+
      sel("ordem","Ordem",[["valor","maior valor"],["pago","mais paga"],["num","número"],["autor","parlamentar"]])+
      (S.q||S.esf||S.mun||S.para||S.sit?'<button class="os-bt" data-em-limpa="1">Limpar filtros</button>':"")+"</div>"+
      (falta.length&&!es.length?'<p class="os-vazio">Carregando as emendas de '+X.lista(S.anos)+"…</p>":
      '<p class="os-nota" role="status"><b>'+N(v.length)+"</b> emendas de "+X.lista(S.anos)+": "+DIN(tl)+" destinados, "+DIN(tot)+" pagos"+(nm?", "+N(nm)+" com destino alterado":"")+(falta.length?". Carregando o resto…":".")+"</p>"+
      (v.length?'<div class="os-par os-eme"><div class="os-cab" aria-hidden="true"><span>Emenda e parlamentar</span><span>Origem</span><span>Para quem foi</span><span class="n">Destinado</span><span class="n">Pago</span></div><ul class="os-lista">'+
      v.slice(S.pag*X.POR,(S.pag+1)*X.POR).map(function(e){var d=quem(e), p=pago(e), n=d.length;
        return '<li><button class="os-l" data-em="'+e.k+"/"+E(e.c||e.n)+'"><span><b>'+E(e.a||"Autor não informado")+"</b><small>"+E(rotulo(e))+"</small></span><span>"+X.letra(e.esf,1,"emenda "+X.ORI[e.esf][1])+"</span><span>"+(n?d.slice(0,2).map(function(z){return "<b>"+E(z[0]||(z[2]==="d"?"Destino a definir":"Município de "+z[3]))+"</b>"+(z[3]&&z[0].indexOf(z[3])<0?"<small>"+E(z[3])+"</small>":"");}).join("")+(n>2?"<small>e mais "+N(n-2)+"</small>":""):"<small>"+E(X.FRA((destino(e)[0]||[])[5]||"A fonte não informa").slice(0,140))+"</small>")+'</span><span class="n" data-r="destinado">'+(valor(e)?DIN(valor(e)):"<em>–</em>")+'</span><span class="n" data-r="pago">'+(p?'<b class="os-v">'+DIN(p)+"</b>":"<em>–</em>")+"<small>"+E(sit(e))+"</small></span></button></li>";}).join("")+"</ul>"+X.pag(v.length,S.pag,"emendas").replace(/data-pag=/g,"data-em-pag=")+"</div>"
      :'<p class="os-vazio">Nenhuma emenda passa por estes filtros.</p>'))+
      '<p class="os-nota">O ano é o da emenda. Leitura: Estado e União em '+dia(L.lido_em.e)+", Goiânia em "+dia(L.lido_em.m)+". Do Estado, as mudanças de destino são publicadas a partir de 2022; em 2020 e 2021 vale o texto da lei. Da lista de Goiânia de 2020 a 2022, só aparece o que o empenho cita.</p>";
  }
  function rotulo(e){return "Emenda "+(/^sem número/.test(e.n)?"sem número na fonte":"nº "+e.n)+" de "+e.ano;}
  function ent(q,c,t){return t==="o"&&c?'<button class="os-lkc" data-em-ent="'+c+'">'+E(q)+"</button>":"<b>"+E(q||(t==="d"?"A definir":"A lei não dá o nome"))+"</b>";}
  function nota(x){return x?'<br><span class="meta">'+x+"</span>":"";}
  function tab(cab,ls){return '<div class="os-rol os-plt"><table><thead><tr>'+cab.map(function(h,j){return "<th"+(j?' class="n"':"")+">"+h+"</th>";}).join("")+"</tr></thead><tbody>"+ls.map(function(l){return "<tr>"+l.map(function(x,j){return "<td"+(j?' class="n" data-r="'+E(cab[j])+'"':"")+">"+x+"</td>";}).join("")+"</tr>";}).join("")+"</tbody></table></div>";}
  function linhasLei(v,f){return tab([f?"Ação e localizador na lei":"Destino","Município",f?"Empenhado":"Valor"],v.map(function(l){return [(l[2]==="l"?"<b>"+E(X.FRA(l[5]||l[0]))+"</b>"+(l[0]&&l[5]?nota(E(X.FRA(l[0]))):""):ent(l[0],l[1],l[2])+nota(E([l[2]!=="o"&&l[2]!=="d"&&l[0]?X.MAI(L.tipos[l[2]]):"",X.FRA(l[5])].filter(Boolean).join(" · ")))),E(l[3]||"não informado"),l[4]?real(l[4]):"–"];}));}
  function etapas(h,ps){return '<ol class="os-etp">'+h.map(function(x){return "<li><time>"+E(dia(x[0]))+"</time> "+E(ps[x[1]])+"</li>";}).join("")+"</ol>";}
  function plano(p,ps){return '<div class="os-plano">'+ent(p.q,p.c,p.t)+nota(E([p.m,p.i,p.n?(p.i==="Transferência especial"?"plano de ação ":"proposta ")+p.n:"",p.cv?"instrumento "+p.cv:"",p.k?"processo "+p.k:""].filter(Boolean).join(" · ")))+
      "<p>"+(p.v?"<b>"+real(p.v)+"</b>. ":"")+E(X.FRA(p.o||""))+"</p>"+(p.g?'<p class="meta">'+E(p.g)+"</p>":"")+'<p><b>Situação:</b> '+E(p.s||"a fonte não informa")+(p.pt?". Plano de trabalho: "+E(p.pt):"")+(p.im?". Impedimento: "+E(p.im):"")+"</p>"+(p.h&&p.h.length?dobra("Etapas de análise e aprovação",p.h.length,etapas(p.h,ps),p.h.length<9):"")+"</div>";}
  /* o plano de trabalho, o parecer e os despachos que o Estado cita no texto de cada repasse */
  function citados(e){var v=(e.pg||[]).filter(function(p){return p[12]&&p[12].length;}); return v.length?dobra("Plano, parecer e despachos citados em cada repasse",v.length,v.map(function(p){return '<div class="os-plano">'+ent(p[1],p[2],p[3])+nota(E([p[4],p[7]?"processo "+p[7]:"",p[8]].filter(Boolean).join(" · ")))+"<p>"+p[12].map(E).join("; ")+".</p></div>";}).join(""),v.length<7):"";}
  /* o caminho da emenda numa linha do tempo só: lei, mudanças e pagamentos */
  function caminho(e,d){var v=[], a=d.atos;
    if(e.at0>=0&&a[e.at0])v.push([a[e.at0][1],"Entrou na lista de emendas: "+E(a[e.at0][0])+(a[e.at0][2]?" ("+X.LK(a[e.at0][2],"abrir")+")":"")]); else if(d.lei&&d.lei[0]&&!e.fl)v.push(["",E(d.lei[0])+(d.lei[1]?" ("+X.LK(d.lei[1],"abrir")+")":"")]);
    (e.mu||[]).forEach(function(m){v.push([m[0],"Mudou "+X.lista(m[4])+": "+E(a[m[1]][0])+(a[m[1]][2]?" ("+X.LK(a[m[1]][2],"abrir")+")":"")]);});
    var p=(e.pg||[]).slice(); if(p.length>12)v.push([p[p.length-1][0],N(p.length)+" pagamentos, de "+dia(p[0][0])+" a "+dia(p[p.length-1][0])]); else p.forEach(function(x){v.push([x[0],"Pagamento de "+real(x[5])+" a "+E(x[1]||"quem a fonte não informa")+(x[7]?", processo "+E(x[7]):"")]);});
    return v.length?'<ol class="os-etp">'+v.map(function(x){return "<li>"+(x[0]?"<time>"+E(dia(x[0]))+"</time> ":"")+x[1]+"</li>";}).join("")+"</ol>":"";}
  function mostra(e,d,cnpj){
    var f=e.esf==="f", p=pago(e), pl=(e.pl||[]).slice(), pin=function(v,t){return '<div class="os-pin"><b>'+v+"</b><span>"+t+"</span></div>";}, mu=e.mu||[];
    if(cnpj)pl.sort(function(a,b){return (b.c===cnpj)-(a.c===cnpj);});
    var fo=L.fontes[e.esf], fts=[]; for(var i=0;i<fo.length;i+=2)fts.push(X.LK(fo[i+1],fo[i]));
    window.abreModal('<h3 style="margin:0">'+E(rotulo(e))+'</h3><div class="os-tags">'+X.letra(e.esf,1,"emenda "+X.ORI[e.esf][1])+'<span class="meta">'+E([e.a||"Autor não informado na fonte",e.c?"código "+e.c:"",e.tp,e.ar,e.og].filter(Boolean).join(" · "))+"</span></div>",'<div class="os-f">'+
      '<div class="os-pins">'+pin(valor(e)?DIN(valor(e)):"–",f?"empenhado":e.esf==="e"?"na lei e nas portarias":"na lei")+pin(p?DIN(p):"–","pago")+(e.esf==="e"?pin(N(mu.length),mu.length===1?"mudança publicada":"mudanças publicadas"):f?pin(N(pl.length),pl.length===1?"plano ou proposta":"planos ou propostas"):pin(e.rd?"Sim":e.nf?"Conferir":"Não","destino alterado"))+pin(E(X.MAI(e.s1)),"situação")+"</div>"+
      (e.vt?"<p><b>Emenda vetada na lei.</b></p>":"")+(e.pai?"<p>Parte da emenda nº "+E(e.pai)+", que a Prefeitura dividiu.</p>":"")+(e.pp?"<p>A Prefeitura dividiu esta emenda em "+E(X.lista(e.pp))+".</p>":"")+
      "<h4>"+(f?"Destino na lei do orçamento":mu.length?"Destino que a lei deu":"Destino na lei")+"</h4>"+((e.lei||[]).length?linhasLei(e.lei,f):"<p>A fonte não informa o destino na lei.</p>")+
      (f?'<p class="meta">A União publica a ação e o lugar. Quem recebe aparece no plano de trabalho e no pagamento; troca de destinatário não é publicada por emenda.</p>':"")+(e.fl&&!f?'<p class="meta">A lista da lei que foi lida não traz este número: vale o texto do empenho.</p>':"")+
      (e.rd?"<p><b>Mudou de destino:</b> a lei indicava "+E(e.rd)+"; quem recebeu está em Pagamentos. A Prefeitura não publica o ato da mudança.</p>":e.nf?"<p><b>Conferir o destino:</b> o nome de quem recebeu não aparece no texto da lei, e a Prefeitura não publica o ato da mudança.</p>":"")+
      mu.map(function(m){var a=d.atos[m[1]]; return '<h4>Mudança de '+dia(m[0])+": "+E(X.lista(m[4]))+'</h4><p class="meta">'+(a[2]?X.LK(a[2],a[0]):E(a[0]))+"</p><p><b>Saiu</b></p>"+linhasLei(m[2])+"<p><b>Entrou</b></p>"+linhasLei(m[3]);}).join("")+
      "<h4>Processo de aprovação</h4>"+((e.pr||[]).length?"<p>Processo: "+e.pr.map(E).join(", ")+(e.s?". Situação no painel da Prefeitura: "+E(e.s.toLowerCase())+(e.pb?" ("+E(e.pb)+")":""):"")+"</p>":"")+
      (pl.length?pl.slice(0,60).map(function(x){return plano(x,d.passos);}).join(""):'<p class="meta">'+(f?"Nenhuma proposta ligada a esta emenda no Transferegov: o repasse saiu direto ao fundo ou órgão.":e.esf==="e"?"O Estado publica o número do processo e cita, em cada repasse, o plano, o parecer e os despachos. O texto deles fica no SEI.":"O parecer do plano de trabalho fica dentro do processo, no SEI da Prefeitura, e não é publicado.")+"</p>")+
      citados(e)+
      ((e.cv||[]).length?tab(["Instrumento","Assinado em","Valor"],e.cv.map(function(c){return ["<b>"+E(c[1])+"</b>"+nota(E("nº "+c[3]+" · "+X.FRA(c[2]))),dia(c[0]),real(c[4])];})):"")+
      "<h4>Caminho até o pagamento</h4>"+(caminho(e,d)||"<p>A fonte não informa datas.</p>")+
      dobra("Pagamentos",(e.pg||[]).length,(e.pg||[]).length?tab(["Quem recebeu","Município","Data","Valor"],e.pg.map(function(x){return [ent(x[1],x[2],x[3])+nota(E([x[3]!=="o"?X.MAI(L.tipos[x[3]]):"",x[6]?DOC[e.esf]+" "+x[6]:"",x[7]?"processo "+x[7]:"",x[8],x[9]&&x[9].length?"mesmo repasse da emenda "+X.lista(x[9].slice(0,6))+": o valor conta uma vez só":"",x[10]?"ligada à entidade só pelo nome, a conferir":"",x[11]?X.FRA(x[11]):""].filter(Boolean).join(" · "))),E(x[4]||"a fonte não informa"),dia(x[0]),real(x[5])];})):"",1)+
      ((e.em||[]).length?dobra("Empenhado e ainda não pago",e.em.length,tab(["Quem recebe","Município","Desde","Valor"],e.em.map(function(x){return [ent(x[1],x[2],x[3])+nota(x[6]?E("Empenho "+x[6]):""),E(x[4]||"a fonte não informa"),dia(x[0]),real(x[5])];})),1):"")+
      ((e.cp||[]).length?dobra("Compras feitas pelo próprio órgão federal",e.cp.length,tab(["Órgão que comprou","Empenhado","Pago"],e.cp.map(function(c){return ["<b>"+E(c[0])+"</b>"+nota("O que foi comprado e para qual município a fonte não diz por emenda"),real(c[1]),real(c[2])];}))):"")+
      '<p class="meta">Fontes: '+fts.join("; ")+".</p></div>");
  }
  /* "e2024/1000", e o CNPJ de quem pediu, para o plano dele vir primeiro */
  function abre(ref,cnpj){var i=ref.indexOf("/"), k=ref.slice(0,i), n=ref.slice(i+1);
    (L?Promise.resolve():X.baixa("oscs_emendas.json").then(function(x){L=x;if(!S.anos.length)S.anos=[ultimo()];})).then(function(){return traz(k);}).then(function(d){var e=d.emendas.filter(function(x){return (x.c||x.n)===n;})[0]; if(e)mostra(e,d,cnpj);}).catch(function(){X.falhou();});}
  function link(r,cnpj){return r.em?'<br><button class="os-lkc os-lem" data-em="'+E(r.em)+'" data-em-de="'+E(cnpj||"")+'">Ver o destino na lei e o processo</button>':"";}
  function foca(sel){X.desenha(); var b=document.querySelector&&document.querySelector(sel); if(b)b.focus();}
  document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-em],[data-em-ano],[data-em-esf],[data-em-pag],[data-em-limpa],[data-em-ent]"); if(!b)return; var d=b.dataset;
    if(d.em)abre(d.em,d.emDe); else if(d.emEnt)entidade(d.emEnt);
    else if(d.emAno){var y=+d.emAno; S.anos=S.anos.indexOf(y)>=0?S.anos.filter(function(a){return a!==y;}):S.anos.concat(y).sort(); if(!S.anos.length)S.anos=[y]; S.pag=0; foca('[data-em-ano="'+y+'"]');}
    else if(d.emEsf){S.esf=S.esf===d.emEsf?"":d.emEsf; S.pag=0; foca('[data-em-esf="'+d.emEsf+'"]');}
    else if(d.emPag){S.pag=+d.emPag; X.desenha(); var c=document.getElementById("oscs-caixa"); if(c)c.scrollIntoView({block:"start"});}
    else if(d.emLimpa){S.q=S.esf=S.mun=S.para=S.sit="";S.pag=0;X.desenha();}});
  function entidade(c){if(X.dados())X.abre(c); else X.sobe().then(function(){X.abre(c);});}
  document.addEventListener("change",function(ev){var f=ev.target.dataset&&ev.target.dataset.emF; if(!f)return; S[f]=ev.target.value; S.pag=0; X.desenha();});
  document.addEventListener("input",function(ev){if(ev.target.id!=="os-em-q")return; clearTimeout(espera); espera=setTimeout(function(){S.q=document.getElementById("os-em-q").value; S.pag=0; X.desenha("os-em-q");},350);});
  window.OscsEmendas={tela:tela,abre:abre,link:link,filtra:function(o){for(var k in o)S[k]=o[k];}};
})();
