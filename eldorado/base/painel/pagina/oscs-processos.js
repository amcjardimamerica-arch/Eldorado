/* R110 (titular, 31/12/2026): "O que ainda falta de todos os recursos levantados nos últimos 3 anos?". Cada recurso mostra as seis peças do processo de
   aprovação (origem, plano, parecer, termo, pagamento e contas) e o quadro diz, por ano e por quem paga, o que se tem e o que falta. */
(function(){
  var X=window.OscsUtil, E=X.E, N=X.N, DIN=X.DIN, dia=X.dia, Q=null, busca=null, de=0;
  var ESF=[["federal","União"],["estadual","Estado"],["municipal","Prefeituras"],["outra","Empresas e fundos"]], CURTO=["Origem","Plano","Parecer","Termo","Pagamento","Contas"];
  var DIZ={a:"temos",p:"em parte",f:"está no SEI",n:"não publicado",c:"ainda não chegou a hora",s:"não se aplica"}, SINAL={a:"✓",p:"½",f:"✕",n:"–",c:"…",s:""};
  var TIPO={extrato:"Extrato do termo",gestor:"Gestor da parceria",termo:"Termo publicado",plano:"Plano de trabalho",parecer:"Parecer",autoriza:"Autorização, com base no parecer",contas:"Decisão sobre as contas",projeto:"Projeto inteiro",aditivo:"Aditivo",repasse:"Ato do repasse",chamamento:"Dispensa ou chamamento",empenho:"Nota de empenho",pagamento:"Repasse"};
  function sobe(){return busca=busca||X.baixa("oscs_processos.json").then(function(x){Q=x; if(!de)de=anos().slice(-3)[0]; X.desenha();}).catch(function(){busca=null;});}
  function anos(){var a={}; Q.linhas.forEach(function(l){a[l[0]]=1;}); return Object.keys(a).map(Number).sort();}
  /* na ficha da entidade, em cada recurso */
  function linha(r){if(!r.pz)return ""; var v=r.pd||[];
    return '<div class="os-pcs" role="group" aria-label="Peças do processo">'+r.pz.split("").map(function(c,i){return c==="s"?"":'<span class="os-pc '+c+'" title="'+CURTO[i]+": "+DIZ[c]+'"><i aria-hidden="true">'+SINAL[c]+"</i>"+CURTO[i]+'<span class="os-so"> '+DIZ[c]+"</span></span>";}).join("")+"</div>"+
      (v.length?'<details class="os-tri"><summary>'+(v.length===1?"1 publicação deste processo":N(v.length)+" publicações deste processo")+"</summary><ul>"+v.map(function(d){return "<li>"+(d[1]?dia(d[1])+": ":"")+E(TIPO[d[0]]||d[0])+", "+(X.U(d[3])?X.LK(d[3],d[2]):E(d[2]))+"</li>";}).join("")+"</ul></details>":"");}
  function soma(esf){var c={}, v={}; Q.linhas.forEach(function(l){if(l[0]<de||esf&&l[1]!==esf)return; Object.keys(l[2]).forEach(function(k){c[k]=(c[k]||0)+l[2][k];}); Object.keys(l[3]).forEach(function(k){v[k]=(v[k]||0)+l[3][k];});}); return [c,v];}
  var GR=[["completo","Completo","plano, parecer, termo e pagamento"],["parte","Em parte","falta ao menos uma peça"],["falta","Só origem e pagamento","o plano, o parecer e o termo não estão publicados"],["andamento","Em andamento","ainda não foi pago"],["simples","Sem processo próprio","lista de alimentos ou apoio de empresa"]], COR={completo:"#3f8f5f",parte:"#d1a13a",falta:"#b9574a",andamento:"#4f7fc0",simples:"#7d879a"};
  function barra(c){var t=c.total||1; return '<div class="os-bar" aria-hidden="true">'+GR.map(function(g){return c[g[0]]?'<span style="--c:'+COR[g[0]]+";flex:"+c[g[0]]/t+'"></span>':"";}).join("")+"</div>";}
  function quadro(){
    if(!Q){sobe(); return "";} var g=soma(""), t=g[0].total||0, fim=anos().slice(-1)[0];
    return '<details class="os-cam os-pro" open><summary><b>O que já temos de cada processo, e o que falta</b></summary><div class="os-chips" role="group" aria-label="Desde que ano">'+anos().map(function(a){return '<button class="os-chip" data-pro-de="'+a+'" aria-pressed="'+(a===de)+'">'+(a===fim?"só ":"desde ")+a+"</button>";}).join("")+"</div>"+
      "<p><b>"+N(t)+"</b> processos de "+(de===fim?de:de+" a "+fim)+". Completos: <b>"+N(g[0].completo||0)+"</b>.</p>"+barra(g[0])+'<ul class="os-part">'+GR.map(function(x){return g[0][x[0]]?'<li><i style="--c:'+COR[x[0]]+'"></i><b>'+N(g[0][x[0]])+"</b> "+x[1].toLowerCase()+" <small>("+x[2]+")</small></li>":"";}).join("")+"</ul>"+
      '<div class="os-cal"><table><thead><tr><th>Quem paga</th><th class="n">Processos</th><th class="n">Completos</th><th class="n">Em parte</th><th class="n">Só pagamento</th>'+[1,2,3,5].map(function(i){return '<th class="n">Falta '+CURTO[i].toLowerCase()+"</th>";}).join("")+"</tr></thead><tbody>"+
      ESF.map(function(f){var s=soma(f[0])[0]; if(!s.total)return ""; return "<tr><td><b>"+f[1]+"</b></td>"+[s.total,s.completo,s.parte,s.falta].map(function(z){return '<td class="n">'+N(z||0)+"</td>";}).join("")+[1,2,3,5].map(function(i){var z=(s[i+"f"]||0)+(s[i+"n"]||0); return '<td class="n">'+N(z)+(s[i+"f"]?"<small>"+N(s[i+"f"])+" no SEI</small>":"")+"</td>";}).join("")+"</tr>";}).join("")+"</tbody></table></div>"+
      (Q.motivos.length?"<h4>Por que falta</h4><ul>"+Q.motivos.map(function(m){return "<li><b>"+E(m[0])+":</b> "+E(m[1])+"</li>";}).join("")+"</ul>":"")+
      '<p class="os-nota2">Fora da conta: '+N(g[0].sem_processo||0)+" emendas só indicadas, que ainda não abriram processo, e "+N(Object.keys(Q.automaticos).reduce(function(z,a){return z+(+a>=de?Q.automaticos[a]:0);},0))+" repasses automáticos a escolas (PDDE), que não passam por aprovação. Os diários oficiais do Estado e de Goiânia foram lidos de 2020 a "+dia(Q.lido_em)+"; ato publicado depois entra só com nova leitura.</p></details>";}
  document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-pro-de]"); if(!b)return; de=+b.dataset.proDe; X.desenha(); var z=document.querySelector('[data-pro-de="'+de+'"]'); if(z)z.focus();});
  window.OscsProcessos={linha:linha,quadro:quadro};
})();
