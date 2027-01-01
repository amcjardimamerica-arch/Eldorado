/* R83 (titular, 24/12/2026): as OSCs de Goiás e os financiadores de projetos, na aba ao lado do Ranking de empresas (R128: as duas no Farol, em Empresas e Entidades).
   A lista é compacta e a ficha de cada entidade só é baixada ao abrir.
   R93 (titular, 26/12/2026): a lista como a do ranking, com a emenda do ano, os recursos do ano e o contato; a ficha nova, com os dados
   cadastrais completos num campo que abre; e a planilha da pessoa, lida só neste navegador (oscs-arquivo.js).
   R97 (titular, 27/12/2026): seis colunas: entidade com o CNPJ, área, anos, origem do recurso (M, E, F), total recebido e o ícone dos dados e
   contatos. O botão do ano abre a janela com quem enviou, o tipo e o valor.
   R99 (titular, 27/12/2026): os anos do alto são filtros, um ou vários ao mesmo tempo, e a lista, as letras, o total e a janela passam a
   mostrar só eles; sem nenhum, todo o período. A ficha traz todas as fontes de todos os anos. O clique fora fecha a janela.
   R105 (titular, 28/12/2026): cada emenda leva ao destino na lei, às mudanças e ao processo (oscs-emendas.js).
   R102 (titular, 28/12/2026): os filtros de ano começam em 2020 (a linha segue com cinco botões) e há a visão por parlamentar (oscs-parlamentares.js).
   R101 (titular, 27/12/2026): cada recurso mostra o objeto e como veio, e a aba ganha os caminhos do dinheiro (oscs-trilha.js). */
(function(){
  var E=function(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});};
  var U=function(u){return /^https?:\/\//i.test(u||"")?u:"";};
  var LK=function(u,t){return U(u)?'<a href="'+E(u)+'" target="_blank" rel="noopener noreferrer">'+E(t||u)+'</a>':E(t||"");};
  var N=function(n){return Number(n||0).toLocaleString("pt-BR");};
  var DIN=function(v){v=Number(v||0);return v>=1e9?"R$ "+(v/1e9).toFixed(1).replace(".",",")+" bi":v>=1e6?"R$ "+(v/1e6).toFixed(1).replace(".",",")+" mi":v>=1e3?"R$ "+Math.round(v/1e3)+" mil":"R$ "+Math.round(v);};
  var CNPJ=function(c){return String(c).replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/,"$1.$2.$3/$4-$5");};
  var LIMPO=function(s){return String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();};
  /* o objeto que a fonte escreve todo em maiúsculas sai em letra comum */
  var FRA=function(s){s=String(s||"");return s.length>12&&s===s.toUpperCase()?s.charAt(0)+s.slice(1).toLowerCase():s;};
  var MAI=function(s){s=String(s||"");return s.charAt(0).toUpperCase()+s.slice(1);};
  var COR={"assistência social":"#E3AB00","saúde":"#D64545","pessoa com deficiência":"#8E6BD8","educação":"#4C8DF6","cultura":"#D1609B","esporte":"#2E9E62","meio ambiente":"#4FAF3A","proteção animal":"#C98A3B","direitos e cidadania":"#D17600","desenvolvimento rural e comunitário":"#8BA63A","pesquisa e tecnologia":"#35A7B5","religião":"#7E8CA6","associação de moradores":"#4C75B4","profissional e empresarial":"#9A7B5F","outra":"#7a7f88"};
  /* o que cada valor é: o pago nunca se mistura com o indicado (R45) */
  var SIT={pago:"pago",captado:"captado",assinado:"assinado, pagamento não verificado",empenhado:"empenhado, ainda não pago","sem pagamento na fonte":"empenhado, pagamento não informado na fonte","não acatada":"não acatada, sem valor","termo publicado":"publicado pelo órgão",aprovado:"aprovado, captação não verificada",indicado:"indicado no orçamento, pagamento não verificado",selecionado:"selecionada",destinado:"destinado","recebe alimentos":"recebe alimentos, não dinheiro",declarado:"declarado pela entidade ao Ipea",publicado:"publicado","não contemplada":"concorreu e não foi selecionada",suplente:"ficou como suplente"};
  /* concorreu ou foi indicada e não levou: aparece só na ficha e nunca conta */
  var NAOLEVOU=["não acatada","não contemplada","suplente"];
  var S={aba:"ent",q:"",area:"",mun:"",com:"",em:"",aut:"",des:"",anos:[],esf:"",so:"",ordem:"total",pag:0,fq:"",fpais:"",fmot:"",fforma:"",fpag:0}, D=null, F=null, FI=null, CA=null, P=null, POR=60;
  /* a origem do dinheiro público (R97): a letra vem sempre com o nome por extenso para quem não vê a cor */
  var ORI={m:["M","municipal","#1F7A4D"],e:["E","estadual","#B45309"],f:["F","federal","#2563EB"]};
  function letra(k,cheia,t){return '<i class="os-let'+(cheia?"":" vz")+'" style="--c:'+ORI[k][2]+'" title="'+E(t)+'"><span aria-hidden="true">'+ORI[k][0]+'</span><span class="os-sr">'+E(t)+"</span></i>";}
  function recebido(r){return r.tipo==="emenda"?r.pago||0:r.situacao==="pago"||r.situacao==="captado"?r.valor||0:0;}
  /* o histórico da linha: [ano (0 = sem ano), esfera, é emenda, recebido, registros sem pagamento] */
  function noFiltro(l){return l[19].filter(function(h){return (!S.anos.length||S.anos.indexOf(h[0])>=0)&&(!S.esf||h[1]===S.esf)&&(S.so!=="emenda"||h[2]);});}
  function soma(v){return v.reduce(function(t,h){return t+h[3];},0);}
  /* a emenda nos anos marcados (ou em todos): paga, ou só destinada ou empenhada */
  function sitEm(l){var v=l[19].filter(function(h){return h[2]&&(!S.anos.length||S.anos.indexOf(h[0])>=0);}); return !v.length?"":v.some(function(h){return h[3]>0;})?"paga":"semPagar";}
  function lista(v){return v.length<2?String(v[0]||""):v.slice(0,-1).join(", ")+" e "+v[v.length-1];}
  function anosVistos(){return S.anos.length?S.anos:D.anos;}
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
  function abas(){return '<div class="os-abas" role="group" aria-label="Qual cadastro"><button class="os-bt" data-cad="ent" aria-current="'+(S.aba==="ent")+'">Entidades de Goiás<b>'+(D?N(D.total):"")+'</b></button><button class="os-bt" data-cad="fin" aria-current="'+(S.aba==="fin")+'">Financiadores de projetos<b>'+(F?N(F.total):"")+'</b></button><button class="os-bt" data-cad="par" aria-current="'+(S.aba==="par")+'">Por parlamentar</button><button class="os-bt" data-cad="eme" aria-current="'+(S.aba==="eme")+'">Emendas e processos</button><button class="os-bt" data-cad="cam" aria-current="'+(S.aba==="cam")+'">Caminhos do dinheiro</button><button class="os-bt" data-cad="bib" aria-current="'+(S.aba==="bib")+'">Biblioteca de planos e contas</button></div>';}

  function doAno(l,a){var v=l[19].filter(function(h){return h[0]===a;}), t=soma(v); return !v.length?0:t>0?2:1;}
  function botoes(l){return '<span class="os-anos">'+anosVistos().map(function(a){var k=doAno(l,a), t=k===2?DIN(soma(l[19].filter(function(h){return h[0]===a;})))+" recebidos":k?"destinado ou publicado, sem pagamento verificado":"nenhum recurso nos dados lidos";
    return '<button class="os-ano k'+k+'" data-hist="'+l[0]+'" data-ano="'+a+'"'+(k?"":" disabled")+' title="'+a+": "+t+'" aria-label="'+E(a+", "+t+", "+l[1])+'">'+String(a).slice(2)+"</button>";}).join("")+"</span>";}
  function origem(l){var x={}, fora=0; noFiltro(l).forEach(function(h){if(h[1])x[h[1]]=x[h[1]]||h[3]>0;else fora=1;});
    var v=["m","e","f"].filter(function(k){return k in x;}).map(function(k){return letra(k,x[k],"recurso "+ORI[k][1]+(x[k]?" recebido":", sem pagamento verificado"));}).join("");
    return v||fora?'<span class="os-lets">'+v+"</span>"+(fora?"<small>"+(v?"e ":"")+"privado</small>":""):"<em>–</em>";}
  function entidades(){
    var q=LIMPO(S.q).trim(), qn=q.replace(/\D/g,""), cnt={}, chip=S.anos.length||S.esf||S.so;
    var base=D.linhas.filter(function(l){
      if(q&&!(LIMPO(l[1]+" "+l[2]).indexOf(q)>=0||(qn.length>5&&l[0].indexOf(qn)>=0)))return false;
      if(S.mun!==""&&l[3]!==+S.mun)return false;
      if(S.aut!==""&&!l[20].some(function(x){return x[1]===+S.aut&&(!S.anos.length||S.anos.indexOf(x[0])>=0);}))return false;
      if(S.des&&(S.des==="*"?!meu(l[0],"Destaque"):meu(l[0],"Destaque")!==S.des))return false;
      if(S.com==="recurso"&&!l[8])return false; if(S.com==="pago"&&!l[7])return false; if(S.com==="site"&&!l[10])return false;
      if(S.com==="projeto"&&!l[9])return false; if(S.com==="empresa"&&l[13].indexOf("empresa")<0&&!l[14])return false;
      if(S.com==="contato"&&!l[17]&&!meu(l[0],"Telefone")&&!meu(l[0],"E-mail"))return false;
      if(S.em){var k=sitEm(l); if(!(S.em==="alguma"?k:k===S.em))return false;}
      return !chip||noFiltro(l).length>0;});
    base.forEach(function(l){cnt[l[4]]=(cnt[l[4]]||0)+1;});
    var v=S.area===""?base:base.filter(function(l){return l[4]===+S.area;});
    var val=function(l){return chip?soma(noFiltro(l)):l[7];}, emd=function(l){return soma(noFiltro(l).filter(function(h){return h[2];}));}, reg=function(l){return noFiltro(l).reduce(function(t,h){return t+h[4]+(h[3]>0);},0);};
    var nota={}; v.forEach(function(l){nota[l[0]]=S.ordem==="emendas"?[emd(l),val(l),reg(l)]:chip?[val(l),reg(l),l[7]]:[l[7],reg(l),l[9]];});
    var por={nota:function(a,b){var x=nota[a[0]],y=nota[b[0]],i=0; for(;i<3;i++)if(x[i]!==y[i])return y[i]-x[i]; return 0;}, nome:function(a,b){return a[1].localeCompare(b[1],"pt");}, nova:function(a,b){return String(b[6]).localeCompare(String(a[6]));},
      destaque:function(a,b){var x=meu(a[0],"Ordem"),y=meu(b[0],"Ordem"); return (x?+x:1e9)-(y?+y:1e9);}};
    v=v.slice().sort(por[S.ordem]||por.nota);
    if(S.pag*POR>=v.length)S.pag=0;
    var tem=S.q||S.area!==""||S.mun!==""||S.com||S.em||S.aut!==""||S.des||chip, dest={};
    if(P)D.linhas.forEach(function(l){var x=meu(l[0],"Destaque"); if(x)dest[x]=(dest[x]||0)+1;});
    var bt=function(k,val,t,cor){return '<button class="os-chip" data-'+k+'="'+val+'" aria-pressed="'+(k==="ano"?S.anos.indexOf(val)>=0:String(S[k])===String(val))+'"'+(cor?' style="--c:'+cor+'"':"")+">"+t+"</button>";};
    return '<div class="os-chips" role="group" aria-label="Anos: marque um ou mais; sem nenhum, todo o período">'+(D.filtro||D.anos).map(function(a){return bt("ano",a,a);}).join("")+'</div><div class="os-chips" role="group" aria-label="Origem e tipo do recurso">'+["m","e","f"].map(function(k){return bt("esf",k,"<b>"+ORI[k][0]+"</b> "+ORI[k][1],ORI[k][2]);}).join("")+bt("so","emenda","Só emendas parlamentares")+"</div>"+
      '<p class="os-sr" role="status">'+N(v.length)+(v.length===1?" entidade":" entidades")+(S.anos.length?", recursos de "+lista(S.anos):"")+"</p>"+
      '<div class="os-filtros"><input class="os-campo" id="os-q" type="search" aria-label="Buscar entidade" placeholder="nome, sigla ou CNPJ" value="'+E(S.q)+'">'+
      '<select class="os-campo" data-f="area" aria-label="Área de atuação"><option value="">todas as áreas</option>'+D.areas.map(function(a,i){return op(i,MAI(a)+" ("+N(cnt[i]||0)+")",S.area);}).join("")+"</select>"+
      '<select class="os-campo" data-f="mun" aria-label="Município"><option value="">todos os municípios</option>'+D.municipios.map(function(m,i){return op(i,m,S.mun);}).join("")+"</select>"+
      '<select class="os-campo" data-f="em" aria-label="Emenda parlamentar">'+[["","com ou sem emenda"],["paga","com emenda recebida"],["semPagar","com emenda, sem pagamento verificado"],["alguma","com qualquer emenda"]].map(function(o){return op(o[0],o[1],S.em);}).join("")+"</select>"+
      '<select class="os-campo" data-f="aut" aria-label="Parlamentar"><option value="">parlamentar: todos</option>'+D.autores.map(function(a,i){return [a,i];}).sort(function(a,b){return a[0].localeCompare(b[0],"pt");}).map(function(a){return op(a[1],a[0],S.aut);}).join("")+"</select>"+
      '<select class="os-campo" data-f="com" aria-label="Recursos e contato">'+[["","com ou sem recurso"],["pago","com valor recebido"],["recurso","com qualquer recurso nos dados"],["empresa","com empresa apoiadora"],["projeto","com projeto"],["contato","com telefone ou e-mail"],["site","com site"]].map(function(o){return op(o[0],o[1],S.com);}).join("")+"</select>"+
      (P&&Object.keys(dest).length?'<select class="os-campo" data-f="des" aria-label="Destaque da sua planilha"><option value="">destaque: todos</option>'+op("*","só os destacados",S.des)+Object.keys(dest).sort().map(function(k){return op(k,k+" ("+N(dest[k])+")",S.des);}).join("")+"</select>":"")+
      '<select class="os-campo" data-f="ordem" aria-label="Ordem">'+[["total",chip?"maior valor no filtro":"maior total recebido"],["emendas","maior total em emendas"],["nome","ordem alfabética"],["nova","mais novas primeiro"]].concat(P&&P.colunas.indexOf("Ordem")>=0?[["destaque","ordem da sua planilha"]]:[]).map(function(o){return op(o[0],o[1],S.ordem);}).join("")+"</select>"+
      (tem?'<button class="os-bt" data-limpa="1">Limpar filtros</button>':"")+"</div>"+
      (v.length?'<div class="os-ent"><div class="os-cab" aria-hidden="true"><span>Entidade</span><span>Área de atuação</span><span>Recursos por ano</span><span>Origem</span><span class="n">Total recebido'+(S.anos.length?" em "+lista(S.anos):"")+'</span><span>Dados</span></div><ul class="os-lista">'+
      v.slice(S.pag*POR,(S.pag+1)*POR).map(function(l){var a=D.areas[l[4]], ds=meu(l[0],"Destaque"), em=emd(l), tt=val(l), ct=(l[17]&1)||meu(l[0],"Telefone")||(l[17]&2)||meu(l[0],"E-mail");
        return '<li class="os-l"><span><b>'+E(l[1])+"</b><small>"+CNPJ(l[0])+" · "+E(D.municipios[l[3]])+"</small>"+(ds?'<i class="os-st" style="--c:#8a6416">'+E(ds)+"</i>":"")+'</span><span><i class="os-et" style="--c:'+(COR[a]||"#7a7f88")+'">'+E(MAI(a))+"</i></span><span>"+botoes(l)+"</span><span>"+origem(l)+'</span><span class="n">'+
          (tt?'<b class="os-v">'+DIN(tt)+"</b>":"<em>–</em>")+(tt&&S.anos.length?'<small class="os-qd">em '+lista(S.anos)+"</small>":"")+(S.so||!em?"":em<tt?"<small>"+DIN(em)+" em emendas</small>":"<small>tudo em emendas</small>")+
          '</span><span class="os-ct"><button class="os-ico'+(ct?"":" sem")+'" data-ent="'+l[0]+'" title="Dados e contatos'+(ct?"":" (sem telefone nem e-mail)")+'" aria-label="'+E("Dados e contatos de "+l[1]+(ct?"":", sem telefone nem e-mail"))+'"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="8.6" cy="10.4" r="1.9"/><path d="M5.6 15.8c.5-1.7 1.6-2.5 3-2.5s2.5.8 3 2.5M14.5 10h4M14.5 13.6h4"/></svg></button></span></li>';}).join("")+"</ul>"+pag(v.length,S.pag,"entidades")+"</div>"
      :'<p class="os-vazio">Nenhuma entidade passa por estes filtros.</p>')+lido_()+planilha()+
      '<p class="os-nota">Fontes: '+E(D.fontes.join("; "))+". Levantamento de "+E(String(D.levantado_em||"").split("-").reverse().join("/"))+".</p>";
  }
  /* o que foi lido em cada fonte: o ano apagado não prova que a entidade não recebeu */
  function lido_(){return (D.cobertura||[]).length?'<details class="os-dob os-cob"><summary>O que foi lido em cada fonte</summary><p>O ano apagado quer dizer que nada foi achado nas fontes lidas. Não prova que a entidade não recebeu.</p><ul>'+D.cobertura.map(function(c){return "<li>"+(c.esfera?letra(c.esfera,1,ORI[c.esfera][1])+" ":"")+"<b>"+E(c.fonte)+":</b> "+E(c.lido)+(c.falta?' <span class="os-falta">'+E(c.falta)+"</span>":"")+" <i>"+(c.sozinho?"O que entrar de "+E(c.desde)+" em diante vem sozinho, "+E(c.sozinho)+". Última leitura em "+E(String(c.em).split("-").reverse().join("/"))+".":"Recurso novo daqui só entra com leitura à mão.")+"</i></li>";}).join("")+"</ul></details>":"";}
  /* o objeto e a trilha de cada recurso (R101) */
  function TRI(f,r){return window.OscsTrilha?window.OscsTrilha[f](r):"";}
  /* a janela do ano: quem enviou, de que tipo e quanto */
  function linhasRec(v,comAno){return '<div class="os-rol os-rec"><table><thead><tr><th>Quem enviou</th><th class="os-tp">Tipo de recurso</th>'+(comAno===1?"<th>Ano</th>":"")+'<th class="n">Valor</th></tr></thead><tbody>'+v.map(function(r){var p=recebido(r), k=(r.esfera||"").charAt(0), x=p||r.empenhado||r.destinado||r.valor;
    return "<tr><td><b>"+E(r.autor||r.origem||"não informado")+"</b>"+(r.orgao&&r.orgao!==r.origem?'<br><span class="meta">'+E("pago por: "+r.orgao)+"</span>":"")+TRI("objeto",r)+TRI("resumo",r)+(window.OscsProcessos?window.OscsProcessos.linha(r):"")+(window.OscsEmendas?window.OscsEmendas.link(r):"")+"</td><td>"+(ORI[k]?letra(k,1,"recurso "+ORI[k][1])+" ":"")+E(MAI(r.especie||r.tipo||""))+(comAno===2&&r.tipo==="emenda"?tres(r):"")+'<br><span class="meta">'+E(p<0?"Devolução ou estorno":MAI(SIT[r.situacao]||r.situacao||""))+(r.conf?" · ligada à entidade só pelo nome, a conferir":"")+(U(r.fonte)?" · "+LK(r.fonte,"fonte"):"")+"</span></td>"+(comAno===1?'<td class="os-an">'+E(r.ano||"sem ano")+"</td>":"")+'<td class="n">'+(x?real(x)+(r.por_ano?"<small>por ano, previsto</small>":""):"não informado")+"</td></tr>";}).join("")+"</tbody></table></div>";}
  /* os três valores da emenda nunca se somam: destinado, empenhado e pago (R93) */
  function tres(r){var v=[["Destinado",r.destinado],["Empenhado",r.empenhado],["Pago",r.pago||(r.situacao==="pago"?r.valor:0)]].filter(function(x){return x[1];}).map(function(x){return x[0]+" "+real(x[1]);});
    var m=[/^emenda (federal|estadual|municipal) \S/.test(r.mecanismo||"")?r.mecanismo.replace(/^emenda \S+ /,"nº "):"",r.data?"empenho de "+dia(r.data):"",r.andamento?"na fonte: "+r.andamento.toLowerCase():"",r.processo?"processo "+r.processo:""].filter(Boolean).join(" · ");
    return (v.length?'<br><span class="meta">'+v.join(" · ")+"</span>":"")+(m?'<br><span class="meta">'+E(m)+"</span>":"");}
  function porTipo(v){var g={}; v.forEach(function(r){var k=MAI(r.especie||r.tipo||"outro"); g[k]=(g[k]||0)+recebido(r);}); return Object.keys(g).filter(function(k){return g[k];}).sort(function(a,b){return g[b]-g[a];}).map(function(k){return E(k)+": "+DIN(g[k]);}).join(" · ");}
  function abreAno(cnpj,ano){
    var l=D.linhas.filter(function(x){return x[0]===cnpj;})[0]; if(!l)return;
    var mostra=function(){var todos=(((FI||{})[cnpj]||{}).recursos||[]).filter(function(r){return !r.dup&&NAOLEVOU.indexOf(r.situacao)<0;}), v=todos.filter(function(r){return r.ano===ano;}), ini=D.anos[0];
      var vem=function(a,b){return recebido(b)-recebido(a)||(b.empenhado||b.destinado||b.valor||0)-(a.empenhado||a.destinado||a.valor||0);};
      var pg=v.filter(recebido).sort(vem), np=v.filter(function(r){return !recebido(r);}).sort(vem), an=todos.filter(function(r){return !r.ano||r.ano<ini;}).sort(function(a,b){return (b.ano||0)-(a.ano||0)||vem(a,b);}), tA=pg.reduce(function(t,r){return t+recebido(r);},0), tV=an.reduce(function(t,r){return t+recebido(r);},0), sel=S.anos.length?S.anos:null, tS=sel?soma(l[19].filter(function(h){return sel.indexOf(h[0])>=0;})):l[7];
      window.abreModal('<h3 style="margin:0">'+E(l[1])+'</h3><div class="os-tags"><span class="meta">'+CNPJ(l[0])+'</span></div><div class="os-anos os-jan" role="group" aria-label="Ano">'+botoes(l).replace('data-ano="'+ano+'"','data-ano="'+ano+'" aria-current="true"')+"</div>",'<div class="os-f">'+
        '<div class="os-pins os-p2"><div class="os-pin"><b>'+(tA?real(tA):"R$ 0")+"</b><span>recebido em "+ano+'</span></div><div class="os-pin"><b>'+(tS?real(tS):"R$ 0")+"</b><span>total recebido em "+(sel?lista(sel):"todos os anos lidos")+"</span></div></div>"+
        (pg.length?"<h4>Recebido em "+ano+"</h4>"+(porTipo(pg)?"<p>"+porTipo(pg)+"</p>":"")+linhasRec(pg):"<p>Nenhum pagamento de "+ano+" nos dados lidos.</p>")+
        (np.length?"<h4>Destinado ou publicado, sem pagamento verificado</h4><p>Não entra no total recebido.</p>"+linhasRec(np):"")+
        (sel?"":dobra("Antes de "+ini+(tV?": "+DIN(tV)+" recebidos":""),an.length,an.length?linhasRec(an,1):""))+lido_()+"</div>");
      var at=document.querySelector&&document.querySelector(".os-jan [aria-current]"); if(at)at.focus();};
    comFicha(l,mostra);
  }
  function comFicha(l,mostra){
    if(FI&&CA)return mostra();
    Promise.all([baixa("oscs_fichas.json"),baixa("oscs_cadastro.json")]).then(function(x){FI=x[0];CA=x[1];mostra();}).catch(function(){FI=CA=null;window.abreModal("<h3 style=\"margin:0\">"+E(l[1])+"</h3>","<p>A ficha não carregou. Feche e tente de novo.</p>");});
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
  /* quem responde pela entidade: o nome da última emenda conhecida; se a Receita traz outro, os dois aparecem, com a origem e a data */
  function quem(p){var r=p.receita, emenda=p.origem!=="Receita Federal";
    return "<p><b>"+E(p.nome)+'</b> <span class="meta">'+E(MAI(p.cargo)+(emenda?", declarado na emenda de "+p.ano+", documento de ":", segundo a Receita Federal"+(p.data?", desde ":"")))+dia(p.data)+(p.processo?", processo "+E(p.processo):"")+"</span></p>"+
      (r?"<p><b>"+E(r.nome)+'</b> <span class="meta">Na Receita Federal'+(r.data?", desde "+dia(r.data):"")+". Os dois nomes não batem: a conferir.</span></p>":"");}
  /* o que a entidade declarou em documento público: contatos, celular incluído, e depois o plano de trabalho inteiro (R100) */
  function origemDoc(x){return [["Documento",x.documento],["Processo",x.processo],["Data",dia(x.data),1]];}
  function declarado(x){return campos([["Telefone",(x.telefones||[]).map(function(t){return tel(t);}).join(" · "),1],["WhatsApp",(x.whatsapp||[]).map(function(t){return tel(t);}).join(" · "),1],["E-mail",(x.emails||[]).join(" · ")],["Endereço da entidade",x.endereco]].concat(origemDoc(x)));}
  function plano(x){return campos((x.campos||[]).concat(origemDoc(x)));}
  /* R120: cada plano que a entidade entregou no SEI de Goiânia, do mais novo ao mais antigo, com o que ele declara */
  function doSei(v){return v.map(function(p,i){return dobra(dia(p.d)+(p.v?": "+DIN(p.v):"")+(p.de?", "+E(p.de):""),0,campos([["Objeto",p.ob],["Valor pedido no plano",p.v?"R$ "+Number(p.v).toLocaleString("pt-BR",{minimumFractionDigits:2}):""],["Emenda",(p.em||"")+(p.de?(p.em?", ":"")+p.de:"")],["Secretaria",p.og],["Processo",p.p],["Documento","nº "+p.n+(p.pg?", "+N(p.pg)+(p.pg===1?" página":" páginas"):"")+(p.vs?", a mais nova de "+p.vs+" versões":"")],["De onde veio","SEI da Prefeitura de Goiânia, pesquisa pública"]]),!i&&v.length<4);}).join("");}
  /* todas as fontes de recurso, ano a ano, do mais novo ao mais antigo */
  function vemAntes(a,b){return recebido(b)-recebido(a)||(b.empenhado||b.destinado||b.valor||0)-(a.empenhado||a.destinado||a.valor||0);}
  function anoAno(v){var g={}; v.forEach(function(r){(g[r.ano||0]=g[r.ano||0]||[]).push(r);});
    return Object.keys(g).sort(function(a,b){return b-a;}).map(function(a){var x=g[a].sort(vemAntes), t=x.reduce(function(s,r){return s+recebido(r);},0), q=porTipo(x);
      return dobra((+a?a:"Sem ano na fonte")+": "+(t?DIN(t)+" recebidos":"nenhum pagamento verificado"),x.length,(q?"<p>"+q+"</p>":"")+linhasRec(x,2),1);}).join("");}
  function abre(cnpj){
    var l=D.linhas.filter(function(x){return x[0]===cnpj;})[0]; if(!l)return;
    var mostra=function(){var f=(FI||{})[cnpj]||{}, c=f.contato||{}, todos=(f.recursos||[]).filter(function(r){return !r.dup;}), ps=f.projetos||[], area=D.areas[l[4]];
      var vem=soma(l[19].filter(function(h){return h[2];})), sem=l[19].reduce(function(t,h){return t+h[4];},0), an=l[19].map(function(h){return h[0];}).filter(Boolean), de=Math.min.apply(null,an), ate=Math.max.apply(null,an);
      var cd={}, x=CA&&CA.itens[cnpj]; if(x)CA.campos.forEach(function(n,i){cd[n]=x[i];});
      var meus=P&&P.itens[cnpj]?P.colunas.map(function(n,i){return [n,P.itens[cnpj][i]];}).filter(function(y){return y[1]&&y[0]!=="Ordem";}):[];
      var pin=function(v,t){return '<div class="os-pin"><b>'+v+"</b><span>"+t+"</span></div>";};
      window.abreModal('<h3 style="margin:0">'+E(l[1])+'</h3><div class="os-tags"><i class="os-et cl" style="--c:'+(COR[area]||"#7a7f88")+'">'+E(MAI(area))+'</i><span class="meta">'+E(D.municipios[l[3]])+(D.municipios[l[3]]==="Fora de Goiás"?"":", GO")+"</span>"+"</div>",'<div class="os-f">'+
        '<div class="os-pins">'+pin(l[7]?DIN(l[7]):"–","recebido"+(an.length?de===ate?" em "+de:" de "+de+" a "+ate:"")+", todas as fontes")+pin(vem?DIN(vem):"–","em emendas parlamentares")+pin(l[7]-vem>0?DIN(l[7]-vem):"–","em outros recursos")+pin(sem?N(sem):"–",sem===1?"registro sem pagamento verificado":"registros sem pagamento verificado")+"</div>"+
        (meus.length?'<div class="os-meu"><h4>Da minha planilha <small class="meta">só neste navegador</small></h4>'+campos(meus.map(function(y){return y[0]==="Telefone"?[y[0],tel(y[1])+(/[;|]/.test(y[1])?E(y[1].slice(y[1].search(/[;|]/))):""),1]:y;}))+"</div>":"")+
        (f.presidente?"<h4>Presidente em exercício</h4>"+quem(f.presidente):"")+(f.declarado&&!(l[10]||c.telefones||c.emails||c.endereco||f.redes)?"":"<h4>Contato</h4>")+(l[10]||c.telefones||c.emails||c.endereco||f.redes?campos([["Telefone",vale(c.telefones,c.conferir),1],["WhatsApp",vale(c.whatsapp,c.conferir),1],["E-mail",vale(c.emails,c.conferir),1],["Site",l[10]?LK(l[10])+(l[11]?"":' <span class="meta">(a confirmar se é da entidade)</span>'):"",1],["Redes",Object.keys(f.redes||{}).map(function(n){return U(f.redes[n])?LK(f.redes[n],MAI(n)):E(MAI(n)+": "+f.redes[n]);}).join(" · "),1],["Endereço",c.endereco||""],["De onde veio",c.fonte?(U(c.pagina)?LK(c.pagina,c.fonte):E(c.fonte))+(c.data?", "+dia(c.data):""):"",1]]):(f.declarado?"":"<p>Nenhum contato publicado pela entidade nas fontes lidas.</p>"))+
        (f.declarado?"<h4>Declarado no documento da emenda</h4>"+declarado(f.declarado):"")+
        (f.plano?"<h4>Plano de trabalho</h4>"+plano(f.plano):"")+
        (f.planos_sei?"<h4>Planos de trabalho entregues à Prefeitura de Goiânia</h4>"+doSei(f.planos_sei):"")+
        dobra("Dados cadastrais completos",0,campos([["CNPJ",CNPJ(l[0])],["Razão social",l[2]||l[1]],["Nome usado",l[1]],["Situação na Receita",MAI(cd.situacao)],["Natureza jurídica",MAI(D.naturezas[l[5]])],["Abertura",dia(cd.abertura)||l[6]],["Atividade principal",cd.cnae],["Área de atuação",MAI(area)],["Município",D.municipios[l[3]]+", GO"],["Bairro",cd.bairro],["Endereço",cd.endereco],["CEP",String(cd.cep||"").replace(/^(\d{5})(\d{3})$/,"$1-$2")],["Filiais em Goiás",cd.filiais?String(cd.filiais):""],["Conferido em",cd.conferido?dia(cd.conferido):""]]))+
        "<h4>Recursos de todas as fontes, em todos os anos</h4>"+(todos.length?anoAno(todos):"<p>Nenhum recurso achado nas fontes lidas.</p>")+
        dobra("Projetos",f.n_projetos||ps.length,ps.length?ps.map(function(p){return "<p><b>"+E(p.nome)+"</b>"+(p.ano?" ("+E(p.ano)+")":"")+(p.o_que?". "+E(p.o_que):"")+' <span class="meta">'+E(p.via||"")+(U(p.fonte)?" · "+LK(p.fonte,"fonte"):"")+"</span></p>";}).join("")+(f.n_projetos>ps.length?'<p class="meta">Mostramos '+ps.length+" de "+f.n_projetos+".</p>":""):"")+
        dobra("Quem apoia, segundo o site da entidade",(f.apoiadores||[]).length,f.apoiadores?"<p>"+f.apoiadores.map(function(a){return E(a.nome)+(a.rotulo?" ("+E(a.rotulo)+")":"");}).join(", ")+"</p>":"")+
        dobra("Títulos e certificações",(f.titulos||[]).length,f.titulos?f.titulos.map(function(t){return "<p>"+E(t.titulo)+": "+E(t.situacao||"")+(t.fim?", até "+dia(t.fim):"")+"</p>";}).join(""):"")+
        dobra("Trajetória",0,f.trajetoria?"<p>"+E(f.trajetoria)+(U(f.trajetoria_fonte)?" "+LK(f.trajetoria_fonte,"Fonte"):"")+"</p>":"")+
        '<p class="meta" style="margin-top:14px">'+(todos.length||ps.length?"":"Recursos e projetos: não verificado, porque nenhuma das listas lidas traz esta entidade. ")+E((f.fontes||[]).join("; "))+"</p></div>");};
    comFicha(l,mostra);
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
    c.innerHTML=abas()+(S.aba==="ent"?(D?entidades():'<p class="os-vazio">Carregando as entidades…</p>'):S.aba==="cam"?window.OscsTrilha.tela():S.aba==="par"?window.OscsParlamentares.tela():S.aba==="eme"?(window.OscsProcessos?window.OscsProcessos.quadro():"")+window.OscsEmendas.tela():S.aba==="bib"?window.BibliotecaHistorico.tela():(F?financiadores():'<p class="os-vazio">Carregando os financiadores…</p>'));
    if(foco){var i=document.getElementById(foco); if(i){i.focus();var n=i.value.length;i.setSelectionRange(n,n);}}
  }
  var espera;
  function liga(c){ if(c.dataset.ok)return; c.dataset.ok="1";
    /* os anos dentro da janela trocam a própria janela */
    if(document.addEventListener)document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest(".os-jan button[data-hist]"); if(!b)return; abreAno(b.dataset.hist,+b.dataset.ano);});
    /* o clique fora da janela fecha; o toque tem de começar e terminar fora, para quem seleciona um texto não perder a leitura */
    if(document.addEventListener){var fora=0, eFora=function(ev){var m=ev.target; if(!m||m.id!=="modal"||!m.open||!m.querySelector(".os-f"))return null; var r=m.getBoundingClientRect(); return ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom?m:null;};
      document.addEventListener("pointerdown",function(ev){fora=eFora(ev)?1:0;}); document.addEventListener("click",function(ev){var m=fora&&eFora(ev); if(m)m.close();});}
    c.addEventListener("click",function(ev){var b=ev.target.closest("button"); if(!b)return;
      if(b.dataset.cad){S.aba=b.dataset.cad;carrega();}
      else if(b.dataset.hist)abreAno(b.dataset.hist,+b.dataset.ano);
      else if(b.dataset.ano||b.dataset.esf||b.dataset.so){var k=b.dataset.ano?"ano":b.dataset.esf?"esf":"so", y=+b.dataset.ano;
        if(k==="ano")S.anos=S.anos.indexOf(y)>=0?S.anos.filter(function(a){return a!==y;}):S.anos.concat(y).sort(); else S[k]=S[k]===b.dataset[k]?"":b.dataset[k]; S.pag=0;desenha();var nb=el().querySelector&&el().querySelector(".os-chip[data-"+k+'="'+b.dataset[k]+'"]'); if(nb)nb.focus();}
      else if(b.dataset.tira)window.OscsArquivo.apaga().then(function(){P=null;S.des="";S.aviso="";if(S.ordem==="destaque")S.ordem="total";desenha();});
      else if(b.dataset.ent)abre(b.dataset.ent); else if(b.dataset.fin)abreFin(+b.dataset.fin);
      else if(b.dataset.pag){if(S.aba==="ent")S.pag=+b.dataset.pag;else S.fpag=+b.dataset.pag;desenha();c.scrollIntoView({block:"start"});}
      else if(b.dataset.limpa){if(S.aba==="ent"){S.q=S.area=S.mun=S.com=S.em=S.aut=S.des=S.esf=S.so="";S.anos=[];S.pag=0;}else{S.fq=S.fpais=S.fforma=S.fmot="";S.fpag=0;}desenha();}});
    c.addEventListener("change",function(ev){if(ev.target.id==="os-arq")return traz(ev.target.files[0]); var f=ev.target.dataset.f; if(!f)return; S[f]=ev.target.value; S.pag=0;S.fpag=0; desenha();});
    c.addEventListener("input",function(ev){var i=ev.target.id; if(i!=="os-q"&&i!=="os-fq")return; clearTimeout(espera); espera=setTimeout(function(){S[i==="os-q"?"q":"fq"]=document.getElementById(i).value;S.pag=0;S.fpag=0;desenha(i);},300);});}
  function traz(a){if(!a)return; S.aviso="Lendo a planilha…"; desenha();
    a.arrayBuffer().then(window.OscsArquivo.ler).then(function(x){P=x;S.aviso="";S.pag=0;if(x.colunas.indexOf("Ordem")>=0)S.ordem="destaque";desenha();return window.OscsArquivo.guarda(x);})
      .catch(function(e){S.aviso=P?"A planilha abriu, mas este navegador não deixou guardar: abra de novo na próxima vez.":(e&&e.message)||"A planilha não abriu.";desenha();});}
  var lido=0;
  function carrega(){desenha();
    if(!lido&&window.OscsArquivo){lido=1;window.OscsArquivo.volta().then(function(x){if(x&&x.itens){P=x;if(D)desenha();}});}
    var falhou=function(){var c=el(); if(c)c.innerHTML=abas()+'<p class="os-vazio">A lista não carregou. Recarregue a página para tentar de novo.</p>';};
    if((S.aba==="ent"||S.aba==="par")&&!D)baixa("oscs_goias.json").then(function(x){D=x;desenha();}).catch(falhou);
    if(S.aba==="fin"&&!F)baixa("financiadores.json").then(function(x){F=x;desenha();}).catch(falhou);}
  window.OscsUtil={dados:function(){return D;},sobe:function(){return D?Promise.resolve(D):baixa("oscs_goias.json").then(function(x){D=x;return x;});},vai:function(a){S.aba=a;carrega();var c=el(); if(c)c.scrollIntoView({block:"start"});},letra:letra,ORI:ORI,abre:abre,LIMPO:LIMPO,lista:lista,op:op,pag:pag,POR:POR,E:E,U:U,LK:LK,N:N,DIN:DIN,MAI:MAI,FRA:FRA,real:real,dia:dia,dobra:dobra,campos:campos,baixa:baixa,desenha:function(){desenha();},falhou:function(){var c=el(); if(c)c.innerHTML=abas()+'<p class="os-vazio">Os caminhos não carregaram. Recarregue a página para tentar de novo.</p>';}};
  if(window.BibliotecaHistorico)window.BibliotecaHistorico.liga({vale:function(){var c=el();return !!c&&c.getClientRects().length>0;},desenha:function(){if(S.aba==="bib"&&this.vale())desenha();},abre:function(t,h){window.abreModal('<h3 style="margin:0">'+E(t)+"</h3>",h);}});
  window.desenhaOscs=function(){var c=el(); if(!c)return; liga(c); carrega();};
})();
