/* R106 (titular, 29/12/2026, 19h09): «Veja se a biblioteca tem material de estudo completo para que nas proximas emendas e prestações de contas seja tido um
   histórico para tomada de deciões pelo sistema». A mesma tela serve às Entidades de Goiás e à Biblioteca, as duas no Farol (R117). O estudo vem pronto de
   oscs_biblioteca.py; aqui só se escolhe o quadro mais parecido com o caso. Cada plano inteiro é baixado quando a pessoa abre. */
(function(){
  var B=null, P=null, espera={}, desenha=function(){}, abre=function(){}, ERRO=false;
  var S={parte:"consulta",orgao:"",tipo:"",via:"emenda parlamentar",valor:"",q:"",ano:"",org:"",ct:"",pag:0,item:""};
  var POR=20, MES=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"], ESF={f:"da União",e:"do Estado",m:"de Goiânia",g:"de Goiânia"};
  function E(t){return String(t==null?"":t).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
  function N(n){return Number(n||0).toLocaleString("pt-BR");}
  function real(v){return "R$ "+Number(v||0).toLocaleString("pt-BR",{minimumFractionDigits:2,maximumFractionDigits:2});}
  function din(v){return v>=1e6?"R$ "+(v/1e6).toLocaleString("pt-BR",{maximumFractionDigits:1})+(v>=2e6?" milhões":" milhão"):v>=1e4?"R$ "+N(Math.round(v/1e3))+" mil":real(v);}
  function dia(d){var m=/^(\d{4})-(\d\d)-(\d\d)/.exec(d||""); return m?m[3]+"/"+m[2]+"/"+m[1]:d||"";}
  function chato(t){return String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();}
  function pct(p){var x=100*p[0]/p[1]; return (x>0&&x<1?"menos de 1":x>99&&x<100?"mais de 99":Math.round(x))+"%";}
  function nome(t){t=String(t||""); return t!==t.toUpperCase()?t:t.toLowerCase().replace(/(^|[\s(-])([^\s(-]+)/g,function(m,a,w){return a+(/^(d[aeo]s?|e|em|para|ao?s?|n[ao])$/.test(w)&&a.trim()===""&&a!==""?w:w.charAt(0).toUpperCase()+w.slice(1));});}
  function plural(n,a,b){return N(n)+" "+(n===1?a:b);}
  function num(t){var s=String(t||"").replace(/[^\d,.]/g,""); if(!s)return 0; s=s.indexOf(",")>=0?s.replace(/\./g,"").replace(",","."):s.replace(/\.(?=\d{3}(\D|$))/g,""); return parseFloat(s)||0;}
  function frase(t){t=String(t||""); if(t.length>20&&t===t.toUpperCase()){t=t.toLowerCase();} return t.charAt(0).toUpperCase()+t.slice(1);}
  function baixa(n){return espera[n]=espera[n]||fetch("dados/"+n,{cache:"no-cache"}).then(function(r){if(!r.ok)throw 0;return r.json();}).catch(function(e){delete espera[n];throw e;});}
  function sobe(){return baixa("oscs_biblioteca.json").then(function(x){if(!B){B=x;desenha();}return x;}).catch(function(){ERRO=true;desenha();});}

  /* o quadro mais parecido: com os quatro filtros; sem amostra, solta o valor, depois o caminho, o tipo e por fim o órgão */
  function faixa(v){if(!v)return ""; var f=B.estudo.faixas; for(var i=0;i<f.length;i++)if(f[i][0]==null||v<=f[i][0])return f[i][1]; return "";}
  var SOLTAS=[[1,1,1,1],[1,1,1,0],[1,1,0,0],[1,0,1,0],[1,0,0,0],[0,1,1,0],[0,1,0,0],[0,0,1,0],[0,0,0,0]];
  function busca(c,campo){var m=[c.orgao||"",c.tipo||"",c.via||"",faixa(c.valor)], G=B.estudo.grupos;
    for(var i=0;i<SOLTAS.length;i++){var k=m.map(function(x,j){return SOLTAS[i][j]?x:"";}), g=k.join("")?G[k.join("|")]:B.estudo.todos; if(g&&g[campo])return {v:g[campo],k:k,g:g,certo:m.every(function(x,j){return x===k[j];})};}
    return null;}
  function base(r){var k=r.k.filter(Boolean); return k.length?k.join(", "):"todas as propostas de Goiás";}
  function nota(r,c){return '<small>'+(r.certo?"":"Sem amostra igual ao seu caso. ")+"Base: "+E(base(r))+(c?", "+plural(c,"caso","casos"):"")+".</small>";}
  function meses(d){var x=new Date(); x.setDate(x.getDate()+d); return MES[x.getMonth()]+" de "+x.getFullYear();}

  /* o que o histórico recomenda para um caso: cada linha é uma decisão, com o número que a sustenta */
  function conselho(c){
    var r=[], a=busca(c,"aprovacao"), v=busca(c,"voltou"), vz=busca(c,"voltas"), t=busca(c,"ate_aprovar"), p=busca(c,"ate_pagar"), pr=busca(c,"prorrogou"), ct=busca(c,"problema"), cv=busca(c,"contas_voltou"), al=B.estudo.alteracoes, m=busca(c,"motivos"), me=busca(c,"metas"), it=busca(c,"itens"), vl=busca(c,"valor"), D=B.estudo.motivos;
    if(a)r.push(["Chance de o plano passar",'<b class="bh-n">'+pct(a.v)+"</b> das propostas analisadas foram aprovadas: "+N(a.v[0])+" de "+N(a.v[1])+".",nota(a)]);
    if(v)r.push(["Correções antes de aprovar",(v.v[0]/v.v[1]>.5?"Conte com devolução: ":"")+'<b class="bh-n">'+pct(v.v)+"</b> dos planos aprovados voltaram para corrigir"+(vz?", em geral "+plural(vz.v[0],"vez","vezes"):"")+"."+(v.v[0]/v.v[1]>.5?" Confira a plataforma toda semana e responda no mesmo dia.":""),nota(v,v.v[1])]);
    if(t&&p)r.push(["Quando o dinheiro chega","Da proposta à aprovação, "+N(t.v[0])+" dias; do termo ao primeiro repasse, mais "+N(p.v[0])+". Nos casos lentos, "+N(t.v[2])+" e "+N(p.v[2])+". <b>Enviando hoje, conte com o dinheiro em "+meses(t.v[0]+p.v[0])+" e, se demorar, em "+meses(t.v[2]+p.v[2])+": o cronograma do plano precisa caber nas duas datas.</b>",nota(p,p.v[3])]);
    if(pr)r.push(["Prazo de execução",'<b class="bh-n">'+pct(pr.v)+"</b> das parcerias precisaram de mais prazo. Peça folga já no plano e, se precisar prorrogar, peça antes de 30 dias do fim."+(al&&al.Recusada?" De "+N(al.Recusada+al.Aceita)+" pedidos de mudança decididos, "+N(al.Recusada)+" foram recusados.":""),nota(pr,pr.v[1])]);
    if(me&&it&&vl)r.push(["Tamanho do plano aprovado",plural(me.v[0],"meta","metas")+" e "+plural(it.v[0],"item","itens")+" de gasto, com repasse de "+din(vl.v[0])+" (metade fica entre "+din(vl.v[1])+" e "+din(vl.v[2])+").",nota(vl,vl.v[3])]);
    if(ct)r.push(["Prestação de contas",(ct.v[0]?'<b class="bh-n">'+pct(ct.v).replace(/^m/,"M")+"</b> das contas decididas foram rejeitadas ou ficaram inadimplentes: "+N(ct.v[0])+" de "+N(ct.v[1])+".":"Nenhuma das "+N(ct.v[1])+" contas decididas foi rejeitada.")+(cv?" "+pct(cv.v)+" voltaram para complementar antes da decisão.":""),nota(ct,ct.v[1])]);
    var x="";
    if(m){var tot=m.g.com_parecer; x='<h4>O que os pareceres mais cobram, e como evitar</h4><ul class="bh-mot">'+m.v.slice(0,7).map(function(z){return "<li><b>"+E(D[z[0]][0])+"</b> <span class=bh-ct>"+pct([z[1],tot])+"</span><br>"+E(D[z[0]][1])+"</li>";}).join("")+"</ul>"+nota(m,tot);}
    return '<dl class="bh-dl">'+r.map(function(l){return "<div><dt>"+l[0]+"</dt><dd>"+l[1]+l[2]+"</dd></div>";}).join("")+"</dl>"+x;}

  function parecidos(c,n){var alvo=c.valor||0; return B.linhas.filter(function(l){return (!c.orgao||l[6]===c.orgao)&&(!c.tipo||l[11]===c.tipo)&&(l[9]==="aprovada"||l[9]==="ressalvas"||l[9]==="execucao"||l[9]==="concluida"||l[9]==="analise");}).map(function(l){return [l,(l[9]==="aprovada"?0:l[9]==="execucao"?.6:.4)+(alvo?Math.abs(Math.log((l[8]||1)/alvo)):0)+(2030-l[2])*.08+(l[15]?0:.3)];}).sort(function(a,b){return a[1]-b[1];}).slice(0,n).map(function(x){return x[0];});}
  function linha(l){var r=B.estudo.resultado[l[9]]||""; return '<li><button type="button" class="bh-l" data-bh-plano="'+E(l[0])+'"><b>'+E(frase(l[7]))+"</b><small>"+E([nome(l[4]),l[6],l[2],din(l[8]),r].filter(Boolean).join(" · "))+"</small></button></li>";}

  var PARTES=[["consulta","Consultar um caso"],["contas","Prestação de contas"],["planos","Planos aprovados"],["precos","Preços aprovados"],["caminho","Emendas até o pagamento"]];
  function sel(f,r,v){return '<label class="bh-c"><span>'+r+'</span><select data-bh="'+f+'">'+v.map(function(o){return '<option value="'+E(o[0])+'"'+(String(S[f])===String(o[0])?" selected":"")+">"+E(o[1])+"</option>";}).join("")+"</select></label>";}
  function consulta(){
    var e=B.estudo, c={orgao:S.orgao,tipo:S.tipo,via:S.via,valor:num(S.valor)}, v=parecidos(c,6);
    return '<form class="bh-form" onsubmit="return false">'+sel("orgao","Quem paga",[["","qualquer ministério"]].concat(e.orgaos.map(function(o){return [o,o];})))+sel("tipo","O que o plano faz",[["","qualquer tipo"]].concat(e.tipos.map(function(o){return [o,o];})))+sel("via","De onde vem",[["","qualquer caminho"]].concat(e.vias.slice().reverse().map(function(o){return [o,o];})))+
      '<label class="bh-c"><span>Valor do repasse</span><input data-bh="valor" inputmode="decimal" value="'+E(S.valor)+'" placeholder="200.000"></label></form>'+conselho(c)+
      (v.length?'<h4>Planos aprovados para usar de modelo</h4><ul class="bh-ls">'+v.map(linha).join("")+"</ul>":"")+
      '<p class="bh-nota">É o que aconteceu com outras entidades de Goiás na União. Não é a chance de uma associação específica. Os tempos contam de '+e.desde+" em diante, quando a lei das parcerias passou a valer.</p>";}
  function contas(){
    var e=B.estudo, r=e.todos.contas, R=e.resultado, ordem=Object.keys(R).filter(function(k){return r[k];}), tot=ordem.reduce(function(t,k){return t+r[k];},0), a=e.todos;
    return "<h4>Como terminaram as parcerias</h4>"+barras(ordem.map(function(k){return [R[k],r[k],tot];}))+
      (a.ate_decidir?"<p>O órgão leva em geral "+N(a.ate_decidir[0])+" dias para decidir as contas, e um quarto espera mais de "+N(a.ate_decidir[2])+". Guarde tudo por 10 anos.</p>":"")+
      (a.no_prazo?"<p>"+pct(a.no_prazo)+" enviaram as contas no prazo.</p>":"")+
      "<h4>O que aparece junto das contas com problema</h4><p>A parte rejeitada ou inadimplente em cada grupo, só do que já foi decidido.</p>"+e.fatores.map(function(f){return "<h5>"+E(f.nome)+"</h5>"+barras(f.linhas,1);}).join("")+
      (e.contas_motivos?'<h4>O que os pareceres das contas apontam</h4><ul class="bh-mot">'+e.contas_motivos.v.slice(0,8).map(function(z){return "<li><b>"+E(e.motivos[z[0]][0])+'</b> <span class="bh-ct">'+pct([z[1],e.contas_motivos.n])+"</span><br>"+E(e.motivos[z[0]][1])+"</li>";}).join("")+"</ul><small>Base: "+plural(e.contas_motivos.n,"parceria com o parecer publicado","parcerias com o parecer publicado")+".</small>":"")+
      '<p class="bh-nota">Os prazos e a lei de cada fase estão na Biblioteca do Farol, em <a href="farol.html#biblioteca/fases">A lei em cada fase</a>.</p>';}
  function barras(v,ruim){return '<ul class="bh-bar">'+v.map(function(l){var p=100*l[1]/l[2]; return "<li><span>"+E(l[0])+'</span><i><em style="width:'+Math.max(p,.6)+"%"+(ruim?"":"")+'"></em></i><b>'+(p<10&&p>0?p.toLocaleString("pt-BR",{maximumFractionDigits:1}):Math.round(p))+"%</b><small>"+N(l[1])+(ruim?" de "+N(l[2]):"")+"</small></li>";}).join("")+"</ul>";}
  function planos(){
    var q=chato(S.q).trim(), v=B.linhas.filter(function(l){return (!S.ano||l[2]===+S.ano)&&(!S.org||l[6]===S.org)&&(!S.ct||l[9]===S.ct)&&(!q||q.split(/\s+/).every(function(w){return (l.t=l.t||chato([l[3],l[4],l[5],l[6],l[7],l[14],l[13],l[2]].join(" "))).indexOf(w)>=0;}));}), an={}, og={}, rs={};
    B.linhas.forEach(function(l){an[l[2]]=1;og[l[6]]=1;if(l[9])rs[l[9]]=1;}); if(S.pag*POR>=v.length)S.pag=0; var fim=Math.ceil(v.length/POR);
    return '<form class="bh-form" onsubmit="return false"><label class="bh-c"><span>Buscar</span><input type="search" id="bh-q" data-bh="q" value="'+E(S.q)+'" placeholder="entidade, assunto, cidade ou número"></label>'+sel("ano","Ano",[["","todos"]].concat(Object.keys(an).sort().reverse().map(function(a){return [a,a];})))+sel("org","Quem pagou",[["","todos"]].concat(Object.keys(og).sort(function(a,b){return a.localeCompare(b,"pt");}).map(function(o){return [o,o];})))+sel("ct","Contas",[["","todas"]].concat(Object.keys(B.estudo.resultado).filter(function(k){return rs[k];}).map(function(k){return [k,B.estudo.resultado[k]];})))+"</form>"+
      '<p role="status"><b>'+N(v.length)+"</b> "+(v.length===1?"plano aprovado":"planos aprovados")+', cada um inteiro: justificativa, metas, itens com preço, pareceres e contas.</p><ul class="bh-ls">'+v.slice(S.pag*POR,(S.pag+1)*POR).map(linha).join("")+"</ul>"+
      (fim>1?'<p class="bh-pag"><button type="button" class="bh-bt" data-bh-pag="-1"'+(S.pag?"":" disabled")+">Anterior</button> "+(S.pag+1)+" de "+fim+' <button type="button" class="bh-bt" data-bh-pag="1"'+(S.pag+1<fim?"":" disabled")+">Próxima</button></p>":"")+cobertura();}
  function cobertura(){var c=B.cobertura.filter(function(x){return x[1]>=2020;}), g={}; c.forEach(function(x){var k=g[x[0]]=g[x[0]]||[0,0,0]; k[0]+=x[2];k[1]+=x[3];k[2]+=x[4];});
    return '<div class="bh-nota">'+Object.keys(g).map(function(k){return "<p><b>"+({f:"União",m:"Goiânia",e:"Estado",g:"Goiânia"}[k])+", de 2020 em diante:</b> "+N(g[k][0])+" planos aprovados, "+N(g[k][1])+" com o conteúdo inteiro e "+N(g[k][2])+" com o texto dos pareceres.</p>";}).join("")+
      (g.e?"":"<p><b>Estado:</b> publica o termo e o número do processo; o plano de trabalho fica no SEI estadual, fechado ao público.</p>")+(g.m||g.g?"":"<p><b>Goiânia:</b> os planos estão no SEI da Prefeitura e a leitura está em andamento. Eles entram aqui quando ficarem prontos.</p>")+"</div>";}
  function precos(){
    if(!P){baixa("oscs_precos.json").then(function(x){P=x;x.itens.forEach(function(i){i.t=chato(i[0]);});desenha();}).catch(function(){ERRO=true;desenha();});}
    var q=chato(S.item).trim(), v=P&&q.length>2?P.itens.filter(function(i){return q.split(/\s+/).every(function(w){return i.t.indexOf(w)>=0;});}):[], u=v.map(function(i){return i[3];}).sort(function(a,b){return a-b;}), Q=function(f){return u[Math.min(u.length-1,Math.floor(u.length*f))];};
    return '<form class="bh-form" onsubmit="return false"><label class="bh-c bh-g"><span>O que vai comprar ou contratar</span><input type="search" id="bh-item" data-bh="item" value="'+E(S.item)+'" placeholder="notebook, coordenador, tenda, uniforme"></label></form>'+
      (!P?"<p>Carregando os preços…</p>":q.length<3?"<p>São "+N(P.itens.length)+" itens que a União aprovou em planos de entidades de Goiás, de "+B.estudo.desde+" em diante. Escreva pelo menos três letras.</p>":!v.length?"<p>Nenhum item aprovado com essas palavras.</p>":
      '<p role="status"><b>'+plural(v.length,"item aprovado","itens aprovados")+"</b>. Preço do meio: <b>"+real(Q(.5))+"</b>"+(v.length>=4?"; metade fica entre "+real(Q(.25))+" e "+real(Q(.75)):"")+'.</p><div class="bh-rola"><table><thead><tr><th>Item</th><th class="n">Quantidade</th><th class="n">Preço de cada</th><th class="n">Ano</th><th></th></tr></thead><tbody>'+
      v.slice().sort(function(a,b){return b[4]-a[4]||a[3]-b[3];}).slice(0,60).map(function(i){return "<tr><td>"+E(frase(i[0]))+'</td><td class="n">'+N(i[2])+'</td><td class="n">'+real(i[3])+'</td><td class="n">'+i[4]+'</td><td><button type="button" class="bh-bt" data-bh-plano="'+E(i[5])+'">Ver o plano</button></td></tr>';}).join("")+"</tbody></table></div>"+(v.length>60?"<p>Mostrando os 60 mais novos.</p>":""))+
      '<p class="bh-nota">O preço é o do ano do plano, sem correção, e a unidade pode mudar de um plano para outro. Serve para conferir, não substitui as três cotações.</p>';}
  function caminho(){
    var X=B.emendas||{}, nomes={e:"Estado de Goiás",m:"Prefeitura de Goiânia",f:"União"};
    return "<p>Emendas para entidades: quantas aparecem pagas e quando o dinheiro costuma sair.</p>"+["m","e","f"].filter(function(k){return X[k];}).map(function(k){var a=X[k], ms=[0,0,0,0,0,0,0,0,0,0,0,0], tm=0; Object.keys(a).forEach(function(y){(a[y].mes||[]).forEach(function(n,i){ms[i]+=n;tm+=n;});}); var mx=ms.map(function(n,i){return [n,i];}).sort(function(p,q){return q[0]-p[0];}).slice(0,3).filter(function(z){return z[0];});
      return "<h4>"+nomes[k]+'</h4><div class="bh-rola"><table><thead><tr><th>Ano da emenda</th><th class="n">Emendas para entidades</th><th class="n">Com pagamento</th>'+(k==="f"?"":'<th class="n">Mudaram de destino</th>')+'<th class="n">Dias até o primeiro pagamento, desde 1º de janeiro</th></tr></thead><tbody>'+Object.keys(a).sort().reverse().map(function(y){var x=a[y]; return "<tr><td><b>"+y+"</b>"+(x.aberto?" (em curso)":"")+'</td><td class="n">'+N(x.n)+'</td><td class="n">'+N(x.pagas)+" ("+pct([x.pagas,x.n])+')</td>'+(k==="f"?"":'<td class="n">'+(x.mudou?N(x.mudou):"–")+"</td>")+'<td class="n">'+(x.dias?N(x.dias[0]):"–")+"</td></tr>";}).join("")+"</tbody></table></div>"+
        (mx.length===3?"<p>Os meses com mais pagamentos: "+mx.map(function(z){return MES[z[1]]+" ("+pct([z[0],tm])+")";}).join(", ")+".</p>":"");}).join("")+
      '<p class="bh-nota">«Com pagamento» é o que a fonte mostra. Falta de pagamento pode ser falha da fonte: em Goiânia, a lista de 2021 e 2022 é parcial.</p>';}

  function tela(){
    if(ERRO)return '<div class="bh"><p>O histórico não carregou agora. <button type="button" class="bh-bt" data-bh-tenta="1">Tentar de novo</button></p></div>';
    if(!B){sobe();return '<div class="bh"><p>Carregando o histórico…</p></div>';}
    return '<div class="bh"><div class="bh-abas" role="group" aria-label="Partes do histórico">'+PARTES.map(function(p){return '<button type="button" class="bh-bt" data-bh-parte="'+p[0]+'" aria-pressed="'+(S.parte===p[0])+'">'+p[1]+"</button>";}).join("")+"</div>"+({consulta:consulta,contas:contas,planos:planos,precos:precos,caminho:caminho}[S.parte])()+
      '<p class="bh-nota">Leitura de '+dia(B.lido_em)+". Fontes: "+B.fontes.map(function(f){return '<a href="'+E(f.url)+'" target="_blank" rel="noopener noreferrer">'+E(f.nome)+"</a>";}).join("; ")+".</p></div>";}

  /* o plano inteiro, na ordem em que se escreve um */
  function dobra(t,n,c,ab){return c?'<details class="bh-d"'+(ab?" open":"")+"><summary>"+t+(n?" <small>"+n+"</small>":"")+"</summary>"+c+"</details>":"";}
  function par(t){return String(t||"").split(/\n+/).filter(Boolean).map(function(x){return "<p>"+E(x)+"</p>";}).join("");}
  function plano(p){
    var j=p.ju||{}, ct=p.ct||{}, r=B.linhas.filter(function(l){return l[0]===p.id;})[0], nm={cap:"Capacidade técnica",jus:"Justificativa",car:"Interesses em comum com o órgão",pub:"Público",pro:"Problema que resolve",res:"Resultados esperados",rel:"Ligação com o objetivo do programa"}, D=B.estudo.motivos;
    var pa=(p.pa||[]), ip=(ct.v||p.v||[]);
    return '<div class="bh bh-p"><p>'+E([nome(p.nm),p.mu&&frase(p.mu.toLowerCase()),p.og&&frase(p.og),p.a].filter(Boolean).join(" · "))+"</p>"+(r&&r[9]?"<p><b>"+E(frase(B.estudo.resultado[r[9]]))+"</b></p>":"")+
      '<ul class="bh-dados">'+[["Repasse",ip[1]&&real(ip[1])],["Contrapartida",ip[2]&&real(ip[2])],["Já pago",ct.v&&ct.v[4]&&real(ct.v[4])],["Devolvido",ct.dv&&real(ct.dv)],["Vigência",ct.vg&&ct.vg[0]?dia(ct.vg[0])+" a "+dia(ct.vg[1]):p.vg&&p.vg[0]?dia(p.vg[0])+" a "+dia(p.vg[1]):""],["Proposta",p.np],["Instrumento",p.nr],["Processo",ct.pr],["Emenda de",(p.em||[]).map(function(e){return nome(String(e[0]).toUpperCase().toLowerCase())+" ("+real(e[2])+")";}).join("; ")],["Programa",p.pg]].filter(function(x){return x[1];}).map(function(x){return "<li><small>"+x[0]+"</small>"+E(x[1])+"</li>";}).join("")+"</ul>"+
      "<h4>Objeto</h4>"+par(frase(p.ob))+
      dobra("Justificativa e público","",["jus","pro","pub","res","rel","car","cap"].filter(function(k){return j[k];}).map(function(k){return "<h5>"+nm[k]+"</h5>"+par(j[k]);}).join(""))+
      dobra("Metas e etapas",(p.mt||[]).length||"",(p.mt||[]).map(function(m,i){return "<h5>Meta "+(i+1)+(m[3]?" · "+real(m[3]):"")+"</h5>"+par(m[0])+(m[2]||m[4]?"<p>"+[m[2]?N(m[2])+" "+E((m[1]||"").toLowerCase()):"",m[4]?"de "+dia(m[4])+" a "+dia(m[5]):""].filter(Boolean).join(", ")+"</p>":"")+((m[6]||[]).length?"<ol>"+m[6].map(function(e){return "<li>"+E(e[0])+" <small>"+E([e[2]?N(e[2])+" "+(e[1]||"").toLowerCase():"",e[3]?real(e[3]):"",e[4]?dia(e[4])+" a "+dia(e[5]):""].filter(Boolean).join(" · "))+"</small></li>";}).join("")+"</ol>":"");}).join(""))+
      dobra("Itens e preços",(p.it||[]).length||"",(p.it||[]).length?'<div class="bh-rola"><table><thead><tr><th>Item</th><th class="n">Quantidade</th><th class="n">Preço de cada</th><th class="n">Total</th></tr></thead><tbody>'+p.it.map(function(i){return "<tr><td>"+E(i[0])+"<br><small>"+E(frase(B.naturezas[i[1]]))+(i[5]===2?" · em correção":"")+'</small></td><td class="n">'+N(i[2])+'</td><td class="n">'+real(i[3])+'</td><td class="n">'+real(i[4])+"</td></tr>";}).join("")+"</tbody></table></div>":"")+
      dobra("Cronograma do dinheiro",(p.cr||[]).length||"",(p.cr||[]).length?"<ul>"+p.cr.map(function(c){return "<li>"+(/^\d/.test(c[0])?c[0].slice(5)+"/"+c[0].slice(0,4):E(c[0]))+": "+real(c[2])+(c[1]==="c"?", do órgão":", da entidade")+"</li>";}).join("")+"</ul>":"")+
      dobra("Pareceres",pa.length||"",pa.map(function(x){return "<h5>"+dia(x[0])+" · "+E(x[1])+(x[2]?" · "+E(x[2]):"")+"</h5>"+(x[4].length?"<p>"+x[4].map(function(m){return '<span class="bh-tag">'+E(D[m][0])+"</span>";}).join(" ")+"</p>":"")+par(x[3]);}).join(""))+
      dobra("Mudanças pedidas e aditivos",(p.al||[]).length+(p.ta||[]).length||"",(p.al||[]).map(function(a){return "<p><b>"+dia(a[0])+", "+E(a[1].toLowerCase())+":</b> "+E(a[2])+"</p>";}).join("")+(p.ta||[]).map(function(a){return "<p><b>Aditivo "+E(a[0])+", "+dia(a[2])+", "+E(a[1].toLowerCase())+":</b> "+E(a[4])+"</p>";}).join(""))+
      dobra("Caminho da análise",(p.h||[]).length||"",(p.h||[]).length?'<ol class="bh-cam">'+p.h.map(function(h){return "<li><time>"+dia(h[0])+"</time> "+E(frase(B.situacoes[h[1]].replace(/_/g," ").toLowerCase()).replace("contas"," contas").replace("  "," "))+"</li>";}).join("")+"</ol>":"")+
      (/^p/.test(p.id)?"":'<p><a href="https://discricionarias.transferegov.sistema.gov.br/voluntarias/ConsultarProposta/ResultadoDaConsultaDePropostaDetalharProposta.do?idProposta='+E(p.id)+'&amp;Usr=guest&amp;Pwd=guest" target="_blank" rel="noopener noreferrer">Abrir no Transferegov</a></p>')+'</div>';}
  function mostra(id){return sobe().then(function(){var l=B.linhas.filter(function(x){return x[0]===id;})[0]; if(!l)return; return baixa("oscs_plano_"+(l[1]<10?"0":"")+l[1]+".json").then(function(x){var p=x[id]; abre("Plano de trabalho de "+p.a+(p.nr?", nº "+p.nr:""),plano(p));});});}

  /* a linha que o Farol põe na análise do edital: o que o mesmo ministério fez com planos de Goiás */
  function noEdital(e,caso){
    if(!B){if(!ERRO)sobe();return "";} var t=chato([e.orgao,e.titulo,(caso||{}).esfera].join(" ")); if((caso||{}).esfera&&caso.esfera!=="federal")return ""; var o=B.estudo.orgaos.filter(function(x){return new RegExp("ministerio d[aeo]s? "+chato(x).split(" ")[0]).test(t);})[0]; if(!o)return "";
    var c={orgao:o,tipo:"",via:"",valor:0}, v=busca(c,"voltou"), a=busca(c,"ate_aprovar"), g=busca(c,"ate_pagar"), m=busca(c,"motivos"), D=B.estudo.motivos; if(!a||!a.certo)return "";
    return '<div class="fg-nota azul"><b>O histórico deste ministério com entidades de Goiás.</b> '+(v&&v.certo?pct(v.v)+" dos planos voltaram para corrigir. ":"")+"A aprovação leva em geral "+N(a.v[0])+" dias"+(g&&g.certo?" e o primeiro repasse, mais "+N(g.v[0]):"")+"."+(m&&m.certo?" O que mais pedem: "+m.v.slice(0,3).map(function(z){return D[z[0]][0].toLowerCase();}).join("; ")+".":"")+' <a href="farol.html#biblioteca/historico">Ver o histórico</a></div>';}

  /* no projeto do Farol, em cada fase, o que mais derrubou ou atrasou quem já passou por ela */
  function naFase(f){
    if(!B){if(!ERRO)sobe();return "";} var e=B.estudo, a=e.todos, plano={inscricao:1,resultado:1,recurso:1,celebracao:1}[f], M=plano?{v:a.motivos||[],n:a.com_parecer}:{execucao:1,contas:1,encerramento:1}[f]?e.contas_motivos:null; if(!M||!M.n)return "";
    return '<details class="fg-nota azul bh-fase"><summary><b>'+(plano?"O que os pareceres do plano mais cobram":"O que os pareceres das contas mais cobram")+"</b></summary><ul>"+M.v.slice(0,5).map(function(z){return "<li><b>"+E(e.motivos[z[0]][0])+"</b>, em "+pct([z[1],M.n])+". "+E(e.motivos[z[0]][1])+"</li>";}).join("")+"</ul>"+
      (plano||!a.prorrogou||f!=="execucao"?"":"<p>"+pct(a.prorrogou)+" das parcerias precisaram de mais prazo. O pedido vai antes de 30 dias do fim.</p>")+'<small>Base: '+plural(M.n,"parceria","parcerias")+' de entidades de Goiás com a União. <a href="farol.html#biblioteca/historico">Ver o histórico</a></small></details>';}

  var tempo=0;
  document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-bh-parte],[data-bh-plano],[data-bh-pag],[data-bh-tenta]"); if(!b)return; var d=b.dataset;
    if(d.bhParte){S.parte=d.bhParte;S.pag=0;desenha();} else if(d.bhPlano){b.setAttribute("aria-busy","true"); mostra(d.bhPlano).catch(function(){}).then(function(){b.removeAttribute("aria-busy");});}
    else if(d.bhPag){S.pag=Math.max(0,S.pag+ +d.bhPag);desenha();} else {ERRO=false;desenha();}});
  document.addEventListener("change",function(ev){var t=ev.target, f=t.dataset&&t.dataset.bh; if(!f||t.tagName!=="SELECT"&&f!=="valor")return; S[f]=t.value;S.pag=0;desenha();});
  document.addEventListener("input",function(ev){var t=ev.target, f=t.dataset&&t.dataset.bh; if(f!=="q"&&f!=="item")return; S[f]=t.value;S.pag=0;clearTimeout(tempo);tempo=setTimeout(function(){var id=t.id,p=t.selectionStart;desenha();var n=document.getElementById(id);if(n){n.focus();try{n.setSelectionRange(p,p);}catch(x){}}},220);});
  /* as duas telas moram na mesma página: cada uma se liga, todas se redesenham, e o plano abre na janela de quem está à vista */
  var L=[]; desenha=function(){L.forEach(function(o){if(o.desenha)o.desenha();});};
  abre=function(t,h){var o=L.filter(function(x){return x.abre&&x.vale&&x.vale();})[0]||L.filter(function(x){return x.abre&&!x.vale;})[0]||L.filter(function(x){return x.abre;})[0]; if(o)o.abre(t,h);};
  window.BibliotecaHistorico={liga:function(o){L.push(o);},tela:tela,conselho:function(c){return B?conselho(c):"";},busca:function(c,k){return B?busca(c,k):null;},noEdital:noEdital,naFase:naFase,plano:mostra,sobe:sobe,estado:S,dados:function(){return B;}};
})();
