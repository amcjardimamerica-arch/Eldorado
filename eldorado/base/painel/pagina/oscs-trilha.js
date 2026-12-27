/* R101 (titular, 27/12/2026): a trilha de cada recurso das entidades de Goiás e os caminhos do dinheiro.
   Em cada recurso: o objeto, como a entidade foi escolhida, de quanto em quanto tempo o dinheiro sai e como se presta contas. O que a fonte
   declara vem separado da regra geral do caminho. Os detalhes só são baixados quando a pessoa abre. */
(function(){
  var X=window.OscsUtil, E=X.E, U=X.U, LK=X.LK, N=X.N, DIN=X.DIN, MAI=X.MAI, dia=X.dia, dobra=X.dobra, campos=X.campos;
  var C=null, T=null, busca=null, buscaT=null, MES=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"];
  var CORSEL={emenda:"#2563EB",concorrencia:"#1F7A4D",credenciamento:"#1F7A4D",automatica:"#6b7280",patrocinio:"#8a6416",especifico:"#B45309",dispensa:"#B45309",inexigibilidade:"#B45309",escolha:"#8a6416",nv:"#6b7280"};
  var CURTO={emenda:"Sem concorrência, por emenda",concorrencia:"Com concorrência",credenciamento:"Credenciamento",automatica:"Automático",patrocinio:"Com patrocinador",especifico:"Sem concorrência, escolha do órgão",dispensa:"Sem concorrência, dispensa",inexigibilidade:"Sem concorrência, inexigível",escolha:"Escolha de quem doa",nv:"Escolha não informada na fonte"};
  function caminhos(){return C?Promise.resolve(C):busca=busca||X.baixa("oscs_caminhos.json").then(function(x){C=x;return x;}).catch(function(e){busca=null;throw e;});}
  function termos(){return T?Promise.resolve(T):buscaT=buscaT||X.baixa("oscs_termos.json").then(function(x){T=x;return x;}).catch(function(e){buscaT=null;throw e;});}
  function modo(id){return C.modalidades.filter(function(m){return m.id===id;})[0]||{};}
  function etiqueta(k){return '<i class="os-st" style="--c:'+(CORSEL[k]||"#6b7280")+'">'+E(CURTO[k]||CURTO.nv)+"</i>";}
  function pct(a,b){return b?String(Math.round(1000*a/b)/10).replace(".",",")+"%":"–";}
  function itens(v){return (v||[]).length?"<ul>"+v.map(function(x){return "<li>"+E(x)+"</li>";}).join("")+"</ul>":"";}
  /* o que aparece na linha do recurso: para que serve e como a entidade foi escolhida; o resto abre */
  function objeto(r){var o=X.FRA(r.objeto), de={projeto:"nome do projeto na lista do edital",empenho:"texto do empenho da Prefeitura",regra:"regra do programa; a fonte não detalha por entidade",acao:"a fonte traz só a ação do orçamento"}[r.obj_de];
    return o?'<p class="os-obj"><b>Objeto:</b> '+E(o)+(de?' <span class="meta">('+E(de)+")</span>":"")+"</p>":'<p class="os-obj meta"><b>Objeto:</b> a fonte não informa</p>';}
  function resumo(r){var k=(r.sel||["nv"])[0]; if(!r.via)return "";
    return '<details class="os-tri" data-via="'+E(r.via)+'" data-sel="'+E((r.sel||["nv",0]).join("|"))+'" data-inst="'+E(r.inst||"")+'"><summary>Como veio: '+etiqueta(k)+"</summary><div>Carregando…</div></details>";}
  function detalhe(d){
    var id=d.dataset.via, s=d.dataset.sel.split("|"), inst=d.dataset.inst, alvo=d.querySelector("div");
    Promise.all([caminhos(),inst?termos():null]).then(function(){
      var m=modo(id), x=inst&&T[inst]||null, ev=x&&x.sel&&x.sel[0]===s[0]?x.sel[2]:"", uso=m.uso||{};
      alvo.innerHTML='<p><b>Caminho:</b> '+E(m.nome||"não verificado")+"</p>"+
        "<p><b>Seleção:</b> "+E((C.selecao||{})[s[0]]||"")+". "+(ev?E(ev)+".":s[1]==="1"?'<span class="meta">Declarado na fonte.</span>':s[0]==="nv"?"":'<span class="meta">Regra geral deste caminho; a fonte deste recurso não detalha.</span>')+"</p>"+
        (x?campos([["Instrumento",MAI(x.t)+(/^\w{6}$/.test(inst)?" nº "+inst:inst.split(":")[2]?" nº "+inst.split(":")[2]:"")],["Órgão que repassou",MAI(x.g)],["Programa",x.p],["Processo",x.k],["Unidade que assinou",x.un],["Assinado em",dia(x.a),1],["Vigência",x.v&&(x.v[0]||x.v[1])?dia(x.v[0])+" a "+(dia(x.v[1])||"sem data"):"",1],["Situação do termo",x.s],["Limite para prestar contas",dia(x.l),1],["Valor do repasse",x.r?X.real(x.r)+(x.rq?" ("+x.rq+")":""):""],["Já pago",x.d?X.real(x.d)+(x.ur?", último em "+dia(x.ur):""):"",1],["Contrapartida",x.c?X.real(x.c):""],["Aditivos",x.n?String(x.n):""]])+
          (x.pa?"<p><b>Público:</b> "+E(X.FRA(x.pa))+"</p>":"")+(x.pb?"<p><b>Problema que resolve:</b> "+E(X.FRA(x.pb))+"</p>":"")+(x.re?"<p><b>Resultado esperado:</b> "+E(X.FRA(x.re))+"</p>":"")+
          ((x.m||[]).length?"<p><b>Metas do plano de trabalho:</b></p><ul>"+x.m.map(function(q){return "<li>"+E(X.FRA(q[0]))+(q[1]?" · "+X.real(q[1]):"")+"</li>";}).join("")+"</ul>":"")+
          ((x.i||[]).length?"<p><b>Em que o dinheiro é gasto:</b> "+x.i.map(function(q){return E(q[0])+" "+X.real(q[1]);}).join(" · ")+"</p>":"")+((x.im||[]).length?"<p><b>Maiores itens:</b> "+x.im.map(function(q){return E(X.FRA(q[0]))+" "+X.real(q[1]);}).join(" · ")+"</p>":"")+(U(x.u)?"<p>"+LK(x.u,"Abrir o termo publicado pelo órgão")+"</p>":""):"")+
        (m.periodicidade?"<p><b>De quanto em quanto tempo:</b> "+E(m.periodicidade)+"</p>":"")+((m.como_captar||[]).length?"<p><b>Como captar por este caminho:</b></p>"+itens(m.como_captar):"")+(m.prestacao_contas?"<p><b>Prestação de contas:</b> "+E(m.prestacao_contas)+"</p>":"")+
        (m.id?'<p><button type="button" class="os-bt cl" data-cam="'+E(m.id)+'">Ver o caminho completo</button></p>':"");
    }).catch(function(){alvo.textContent="Os detalhes não carregaram. Feche e abra de novo.";});
  }
  /* a tela dos caminhos: os números de Goiás, a época de cada ministério e os cartões */
  var ESF=[["federal","Federal"],["estadual","Estado de Goiás"],["municipal","Municipal"],["privada","Privado e Justiça"]];
  function escolha(){var s={}, tot=0; Object.keys(C.escolha).forEach(function(k){Object.keys(C.escolha[k]).forEach(function(c){s[c]=(s[c]||0)+C.escolha[k][c];tot+=C.escolha[k][c];});});
    var v=Object.keys(s).sort(function(a,b){return s[b]-s[a];}); return {v:v.map(function(k){return [k,s[k],100*s[k]/tot];}),tot:tot};}
  function tela(){
    if(!C){caminhos().then(function(){X.desenha();}).catch(function(){X.falhou();});return '<p class="os-vazio">Carregando os caminhos do dinheiro…</p>';}
    var e=escolha(), H=C.historico||{}, g=((H.geral||{})["Goiás"]||{}), b=((H.geral||{}).Brasil||{}), ab=g.aberto||[0,0,0], em=g.emenda||[0,0,0], ba=b.aberto||[0,0,0], be=b.emenda||[0,0,0];
    return '<div class="os-cam"><h3>Como o dinheiro chega às entidades de Goiás</h3><p>De '+N(e.tot)+" pagamentos desde "+C.desde+", sem contar o Dinheiro Direto na Escola, veja como a entidade foi escolhida:</p>"+
      '<div class="os-bar" role="img" aria-label="'+E(e.v.map(function(x){return CURTO[x[0]]+": "+Math.round(x[2])+"%";}).join("; "))+'">'+e.v.map(function(x){return '<span style="width:'+x[2].toFixed(2)+"%;--c:"+CORSEL[x[0]]+'"></span>';}).join("")+"</div>"+
      '<ul class="os-part">'+e.v.map(function(x){return '<li><i style="--c:'+CORSEL[x[0]]+'"></i>'+E(CURTO[x[0]])+": <b>"+pct(x[2],100)+"</b> ("+N(x[1])+")</li>";}).join("")+"</ul>"+
      (ba[0]?'<h3>Chance histórica no Governo Federal</h3><div class="os-pins">'+[["Programa aberto a todos, Brasil",ba],["Programa aberto a todos, Goiás",ab],["Com emenda, Brasil",be],["Com emenda, Goiás",em]].map(function(x){return '<div class="os-pin"><b>'+pct(x[1][1],x[1][0])+"</b><span>"+E(x[0])+": "+N(x[1][1])+" de "+N(x[1][0])+" propostas viraram termo</span></div>";}).join("")+'</div><p class="os-nota2">'+E(H.como_ler)+" Período: "+E(H.periodo)+". "+LK(H.fonte,"Fonte: dados abertos do Transferegov")+". É o que aconteceu com outras entidades, não a chance de uma entidade específica.</p>":"")+
      calendario(H)+goias(H)+
      "<h3>Os caminhos</h3>"+ESF.map(function(q){var v=C.modalidades.filter(function(m){return m.esfera===q[0];}).sort(function(a,b){return ((b.uso||{}).n||0)-((a.uso||{}).n||0);}); return v.length?"<h4>"+q[1]+'</h4><div class="os-cams">'+v.map(cartao).join("")+"</div>":"";}).join("")+"</div>";}
  function cartao(m){var u=m.uso; return '<button type="button" class="os-cart" data-cam="'+E(m.id)+'"><b>'+E(m.nome)+"</b>"+etiqueta(m.codigo)+"<small>"+E(m.instrumento)+"</small><small>"+(u?N(u.n)+(u.n===1?" recurso":" recursos")+" em "+N(u.entidades)+(u.entidades===1?" entidade":" entidades")+(u.pago?", "+DIN(u.pago)+" recebidos":""):"nenhum recurso lido em Goiás por este caminho")+"</small></button>";}
  function calendario(H){var v=(H.orgaos||[]).filter(function(o){return o.editais;}); if(!v.length)return "";
    return "<h3>Quando cada ministério costuma abrir</h3><p>Programas abertos a qualquer entidade, de "+E(H.periodo)+'. A próxima janela é uma dedução pelo que se repetiu, não uma data anunciada.</p><div class="os-rol os-cal"><table><thead><tr><th>Ministério</th><th>Época</th><th class="n">Concorrência típica</th><th class="n">Aprovadas</th></tr></thead><tbody>'+
      v.map(function(o,i){return '<tr><td><button type="button" class="os-lk" data-org="'+(H.orgaos.indexOf(o))+'">'+E(o.orgao)+"</button><small>"+N(o.editais)+(o.editais===1?" programa":" programas")+" em "+o.anos.length+(o.anos.length===1?" ano":" anos")+"</small></td><td>"+E(o.previsao.texto)+'</td><td class="n" data-r="propostas por programa">'+N(Math.round(o.mediana))+'</td><td class="n" data-r="aprovadas">'+pct(o.assinados,o.propostas)+"<small>"+N(o.assinados)+" de "+N(o.propostas)+"</small></td></tr>";}).join("")+"</tbody></table></div>";}
  function goias(H){var v=H.goias||[]; if(!v.length)return "";
    return '<h3>Editais de Goiás: quantos passaram e a nota de corte</h3><div class="os-rol os-cal"><table><thead><tr><th>Edital</th><th class="n">Concorreram</th><th class="n">Selecionados</th><th class="n">Menor nota que entrou</th></tr></thead><tbody>'+
      v.map(function(x){return "<tr><td>"+LK(x.url,x.edital)+"<small>"+E(MAI(x.mede))+(x.so_classificados?"; a lista não mostra os desclassificados":"")+'</small></td><td class="n" data-r="concorreram">'+N(x.concorreram)+'</td><td class="n" data-r="selecionados">'+N(x.selecionados)+" ("+String(x.taxa).replace(".",",")+'%)</td><td class="n" data-r="menor nota">'+(x.menor_nota?String(x.menor_nota).replace(".",","):"sem nota")+"</td></tr>";}).join("")+"</tbody></table></div>";}
  function abre(id){caminhos().then(function(){var m=modo(id); if(!m.id)return; var u=m.uso||{}, J=(m.janelas||[]).slice().sort(function(a,b){return String(b.abre||b.mes||b.ano).localeCompare(String(a.abre||a.mes||a.ano));});
    window.abreModal('<h3 style="margin:0">'+E(m.nome)+'</h3><div class="os-tags">'+etiqueta(m.codigo)+'<span class="meta">'+E(m.orgao)+"</span></div>",'<div class="os-f"><h4>A trilha do dinheiro</h4><p>'+E(m.como_o_dinheiro_sai)+"</p>"+
      "<h4>Como a entidade é escolhida</h4><p>"+E(m.selecao_detalhe||MAI(m.selecao))+"</p><h4>Quando abre</h4><p>"+E(m.periodicidade)+"</p>"+
      (J.length?dobra("Editais e janelas de 2022 em diante",J.length,'<ul class="os-jnl">'+J.map(function(j){return "<li><b>"+(j.abre?dia(j.abre)+(j.fecha?" a "+dia(j.fecha):""):j.mes?MES[+j.mes.slice(5)-1]+" de "+j.mes.slice(0,4):j.fecha?"até "+dia(j.fecha):j.ano)+":</b> "+(U(j.url)?LK(j.url,j.nome):E(j.nome))+(j.inscritos?" · "+N(j.inscritos)+" inscritos":"")+(j.selecionados?" · "+N(j.selecionados)+" selecionados":"")+(j.valor?" · "+DIN(j.valor):"")+"</li>";}).join("")+"</ul>",1):"")+
      ((m.exigencias||[]).length?"<h4>O que pede da entidade</h4>"+itens(m.exigencias):"")+((m.como_captar||[]).length?"<h4>Como captar</h4>"+itens(m.como_captar):"")+"<h4>Prestação de contas</h4><p>"+E(m.prestacao_contas)+"</p>"+
      ((m.base_legal||[]).length?"<h4>Base legal</h4><ul>"+m.base_legal.map(function(l){return "<li>"+(U(l.url)?LK(l.url,l.norma):"<b>"+E(l.norma)+"</b>")+": "+E(l.diz)+"</li>";}).join("")+"</ul>":"")+
      (u.n?"<h4>Em Goiás</h4><p>"+N(u.n)+" recursos em "+N(u.entidades)+" entidades"+(u.pago?", "+DIN(u.pago)+" recebidos":"")+". "+(u.anos||[]).map(function(a){return a[0]+": "+N(a[1]);}).join(" · ")+"</p>":"")+
      dobra("O que não foi confirmado",(m.nao_confirmado||[]).length,itens(m.nao_confirmado))+dobra("Páginas lidas",(m.fontes||[]).length,(m.fontes||[]).length?"<ul>"+m.fontes.map(function(f){return "<li>"+LK(f)+"</li>";}).join("")+"</ul>":"")+"</div>");});}
  function abreOrg(i){var o=C.historico.orgaos[i]; if(!o)return;
    window.abreModal('<h3 style="margin:0">'+E(o.orgao)+'</h3><div class="os-tags"><span class="meta">Programas abertos a qualquer entidade, '+E(C.historico.periodo)+"</span></div>",'<div class="os-f"><div class="os-pins os-p2"><div class="os-pin"><b>'+pct(o.assinados,o.propostas)+"</b><span>das "+N(o.propostas)+' propostas viraram termo</span></div><div class="os-pin"><b>'+N(o.go[1])+" de "+N(o.go[0])+"</b><span>propostas de Goiás viraram termo</span></div></div><p>"+E(o.previsao.texto)+"</p><h4>Programas</h4><ul class=\"os-jnl\">"+
      o.lista.map(function(x){return "<li><b>"+dia(x.abre)+(x.fecha?" a "+dia(x.fecha):"")+":</b> "+E(X.FRA(x.nome))+" · "+N(x.propostas)+(x.propostas===1?" proposta":" propostas")+", "+N(x.assinados)+" com termo</li>";}).join("")+"</ul>"+(o.editais>o.lista.length?'<p class="meta">Os '+o.lista.length+" mais recentes de "+o.editais+".</p>":"")+"</div>");}
  if(document.addEventListener){
    document.addEventListener("toggle",function(ev){var d=ev.target; if(d&&d.classList&&d.classList.contains("os-tri")&&d.open&&!d.dataset.ok){d.dataset.ok="1";detalhe(d);}},true);
    document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-cam],[data-org]"); if(!b)return; if(b.dataset.cam)abre(b.dataset.cam); else abreOrg(+b.dataset.org);});}
  window.OscsTrilha={objeto:objeto,resumo:resumo,tela:tela,abre:abre};
})();
