/* R83 (titular, 24/12/2026): as OSCs de Goiás e os financiadores de projetos, na aba ao lado do Ranking de empresas.
   A lista é compacta e a ficha de cada entidade só é baixada ao abrir. */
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
  var SIT={pago:"pago",captado:"captado",assinado:"assinado, pagamento não verificado","termo publicado":"publicado pelo órgão",aprovado:"aprovado, captação não verificada",indicado:"indicado no orçamento, pagamento não verificado",selecionado:"selecionada",destinado:"destinado","recebe alimentos":"recebe alimentos, não dinheiro",declarado:"declarado pela entidade ao Ipea",publicado:"publicado"};
  var S={aba:"ent",q:"",area:"",mun:"",com:"",ordem:"valor",pag:0,fq:"",fpais:"",fmot:"",fforma:"",fpag:0}, D=null, F=null, FI=null, POR=60;
  /* a chamada com data só aparece como aberta até o fim do prazo */
  function aberta(x){var a=x.aberto_agora||{}; return a.titulo&&(!a.ate||a.ate>=new Date(Date.now()-108e5).toISOString().slice(0,10))?a:null;}
  function baixa(n){return fetch("dados/"+n+"?t="+Date.now(),{cache:"no-store"}).then(function(r){if(!r.ok)throw 0;return r.json();});}
  function el(){return document.getElementById("oscs-caixa");}
  function op(v,t,s){return '<option value="'+E(v)+'"'+(String(v)===String(s)?" selected":"")+">"+E(t)+"</option>";}
  function pag(tot,at,nome){var ult=Math.max(0,Math.ceil(tot/POR)-1); if(!ult)return "";
    return '<nav class="os-pag" aria-label="Páginas"><button class="os-bt" data-pag="'+(at-1)+'" '+(at?"":"disabled")+'>Anterior</button><span>'+N(at*POR+1)+" a "+N(Math.min(tot,(at+1)*POR))+" de "+N(tot)+" "+nome+'</span><button class="os-bt" data-pag="'+(at+1)+'" '+(at<ult?"":"disabled")+">Próxima</button></nav>";}
  function abas(){return '<div class="os-abas" role="group" aria-label="Qual cadastro"><button class="os-bt" data-cad="ent" aria-current="'+(S.aba==="ent")+'">Entidades de Goiás<b>'+(D?N(D.total):"")+'</b></button><button class="os-bt" data-cad="fin" aria-current="'+(S.aba==="fin")+'">Financiadores de projetos<b>'+(F?N(F.total):"")+"</b></button></div>";}

  function entidades(){
    var q=LIMPO(S.q).trim(), qn=q.replace(/\D/g,""), cnt={};
    var base=D.linhas.filter(function(l){
      if(q&&!(LIMPO(l[1]+" "+l[2]).indexOf(q)>=0||(qn.length>5&&l[0].indexOf(qn)>=0)))return false;
      if(S.mun!==""&&l[3]!==+S.mun)return false;
      if(S.com==="site"&&!l[10])return false; if(S.com==="recurso"&&!l[8])return false; if(S.com==="pago"&&!l[7])return false;
      if(S.com==="projeto"&&!l[9])return false; if(S.com==="empresa"&&l[13].indexOf("empresa")<0&&!l[14])return false; if(S.com==="emenda"&&l[13].indexOf("emenda")<0)return false;
      cnt[l[4]]=(cnt[l[4]]||0)+1; return true;});
    var v=S.area===""?base:base.filter(function(l){return l[4]===+S.area;});
    if(S.ordem==="nome")v=v.slice().sort(function(a,b){return a[1].localeCompare(b[1],"pt");});
    if(S.ordem==="nova")v=v.slice().sort(function(a,b){return String(b[6]).localeCompare(String(a[6]));});
    if(S.pag*POR>=v.length)S.pag=0;
    var c=D.contagem||{};
    return '<p class="os-nota">'+N(D.total)+" entidades ativas com sede em Goiás. Achamos recurso recebido, aprovado ou indicado em "+N(c.com_recurso)+", projeto em "+N(c.com_projeto)+" e site em "+N(c.com_site)+'. Nas outras, ainda não foi verificado.</p>'+
      '<div class="os-filtros"><input class="os-campo" id="os-q" type="search" aria-label="Buscar entidade" placeholder="nome, sigla ou CNPJ" value="'+E(S.q)+'">'+
      '<select class="os-campo" data-f="area" aria-label="Área de atuação"><option value="">todas as áreas</option>'+D.areas.map(function(a,i){return op(i,MAI(a)+" ("+N(cnt[i]||0)+")",S.area);}).join("")+"</select>"+
      '<select class="os-campo" data-f="mun" aria-label="Município"><option value="">todos os municípios</option>'+D.municipios.map(function(m,i){return op(i,m,S.mun);}).join("")+"</select>"+
      '<select class="os-campo" data-f="com" aria-label="O que já foi achado">'+[["","com ou sem recurso achado"],["recurso","com recurso achado"],["pago","com valor pago"],["empresa","com empresa apoiadora"],["emenda","com emenda"],["projeto","com projeto"],["site","com site"]].map(function(o){return op(o[0],o[1],S.com);}).join("")+"</select>"+
      '<select class="os-campo" data-f="ordem" aria-label="Ordem">'+[["valor","maior valor recebido primeiro"],["nome","ordem alfabética"],["nova","mais novas primeiro"]].map(function(o){return op(o[0],o[1],S.ordem);}).join("")+"</select>"+
      (S.q||S.area!==""||S.mun!==""||S.com?'<button class="os-bt" data-limpa="1">Limpar filtros</button>':"")+"</div>"+
      (v.length?'<div class="os-ent"><div class="os-cab" aria-hidden="true"><span>Entidade</span><span>Área</span><span>Município</span><span>Recursos achados</span><span>Site</span></div><ul class="os-lista">'+
      v.slice(S.pag*POR,(S.pag+1)*POR).map(function(l){var a=D.areas[l[4]];
        return '<li><button class="os-l" data-ent="'+l[0]+'"><span><b>'+E(l[1])+"</b><small>"+CNPJ(l[0])+(l[6]?" · desde "+E(l[6]):"")+'</small></span><span><i class="os-et" style="--c:'+(COR[a]||"#7a7f88")+';font-style:normal">'+E(MAI(a))+"</i></span><span>"+E(D.municipios[l[3]])+"</span><span>"+
          (l[7]?'<b class="os-v">'+DIN(l[7])+"</b><small>pagos"+(l[12]?", o último em "+l[12]:"")+"</small>":l[8]?"<b>"+l[8]+(l[8]>1?" registros":" registro")+"</b><small>sem pagamento verificado</small>":l[9]?"<b>"+l[9]+(l[9]>1?" projetos":" projeto")+"</b><small>valor não verificado</small>":"<em>não verificado</em>")+
          "</span><span>"+(l[10]?'<span class="os-sim">'+(l[11]?"tem":"a confirmar")+"</span>":"<em>–</em>")+"</span></button></li>";}).join("")+"</ul>"+pag(v.length,S.pag,"entidades")+"</div>"
      :'<p class="os-vazio">Nenhuma entidade passa por estes filtros.</p>')+
      '<p class="os-nota">Fontes: '+E(D.fontes.join("; "))+". Levantamento de "+E(String(D.levantado_em||"").split("-").reverse().join("/"))+".</p>";
  }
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
  function linha(r,v){return v?"<p><b>"+r+":</b> "+v+"</p>":"";}
  function abre(cnpj){
    var l=D.linhas.filter(function(x){return x[0]===cnpj;})[0]; if(!l)return;
    var mostra=function(){var f=(FI||{})[cnpj]||{}, c=f.contato||{}, rs=f.recursos||[], ps=f.projetos||[];
      window.abreModal('<h3 style="margin:0">'+E(l[1])+'</h3><div class="meta">'+E(MAI(D.areas[l[4]]))+" · "+E(D.municipios[l[3]])+", GO</div>",'<div class="os-f">'+
        linha("Razão social",E(l[2]||l[1]))+linha("CNPJ",CNPJ(l[0])+(D.naturezas[l[5]]?" · "+E(D.naturezas[l[5]]):"")+(l[6]?" · aberta em "+E(l[6]):""))+
        linha("Site",l[10]?LK(l[10])+(l[11]?"":' <span class="meta">(a confirmar se é da entidade)</span>'):"não verificado")+
        linha("Telefone",E((c.telefones||[]).join(" · ")))+linha("E-mail",E((c.emails||[]).join(" · ")))+linha("Endereço",E(c.endereco||""))+
        linha("Redes",Object.keys(f.redes||{}).map(function(k){return U(f.redes[k])?LK(f.redes[k],MAI(k)):E(MAI(k)+": "+f.redes[k]);}).join(" · "))+
        (f.trajetoria?"<h4>Trajetória</h4><p>"+E(f.trajetoria)+(U(f.trajetoria_fonte)?" "+LK(f.trajetoria_fonte,"Fonte"):"")+"</p>":"")+
        (f.titulos?"<h4>Títulos e certificações</h4>"+f.titulos.map(function(t){return "<p>"+E(t.titulo)+": "+E(t.situacao||"")+(t.fim?", até "+E(t.fim.split("-").reverse().join("/")):"")+"</p>";}).join(""):"")+
        (f.apoiadores?"<h4>Quem apoia, segundo o site da entidade</h4><p>"+f.apoiadores.map(function(a){return E(a.nome)+(a.rotulo?" ("+E(a.rotulo)+")":"");}).join(", ")+"</p>":"")+
        "<h4>De onde veio o dinheiro</h4>"+(rs.length?'<div class="os-rol"><table><thead><tr><th>Quem deu</th><th>Como</th><th>Ano</th><th>Valor</th></tr></thead><tbody>'+rs.map(function(r){return "<tr><td>"+E(r.origem||"")+"</td><td>"+E(r.mecanismo||"")+'<br><span class="meta">'+E(SIT[r.situacao]||r.situacao||"")+(U(r.fonte)?" · "+LK(r.fonte,"fonte"):"")+"</span></td><td>"+E(r.ano||"–")+'</td><td class="n">'+(r.valor?"R$ "+Number(r.valor).toLocaleString("pt-BR",{maximumFractionDigits:0}):"–")+"</td></tr>";}).join("")+"</tbody></table></div>"+(f.n_recursos>rs.length?'<p class="meta">Mostramos '+rs.length+" de "+f.n_recursos+" registros.</p>":""):"<p>Não verificado: nenhuma das listas lidas traz esta entidade.</p>")+
        "<h4>Projetos</h4>"+(ps.length?ps.map(function(p){return "<p><b>"+E(p.nome)+"</b>"+(p.ano?" ("+E(p.ano)+")":"")+(p.o_que?". "+E(p.o_que):"")+' <span class="meta">'+E(p.via||"")+(U(p.fonte)?" · "+LK(p.fonte,"fonte"):"")+"</span></p>";}).join("")+(f.n_projetos>ps.length?'<p class="meta">Mostramos '+ps.length+" de "+f.n_projetos+".</p>":""):"<p>Não verificado.</p>")+
        '<p class="meta" style="margin-top:14px">'+E((f.fontes||[]).join("; "))+"</p></div>");};
    if(FI)return mostra(); baixa("oscs_fichas.json").then(function(x){FI=x;mostra();}).catch(function(){FI=null;window.abreModal("<h3 style=\"margin:0\">"+E(l[1])+"</h3>","<p>A ficha não carregou. Feche e tente de novo.</p>");});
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
      else if(b.dataset.ent)abre(b.dataset.ent); else if(b.dataset.fin)abreFin(+b.dataset.fin);
      else if(b.dataset.pag){if(S.aba==="ent")S.pag=+b.dataset.pag;else S.fpag=+b.dataset.pag;desenha();c.scrollIntoView({block:"start"});}
      else if(b.dataset.limpa){if(S.aba==="ent"){S.q=S.area=S.mun=S.com="";S.pag=0;}else{S.fq=S.fpais=S.fforma=S.fmot="";S.fpag=0;}desenha();}});
    c.addEventListener("change",function(ev){var f=ev.target.dataset.f; if(!f)return; S[f]=ev.target.value; S.pag=0;S.fpag=0; desenha();});
    c.addEventListener("input",function(ev){var i=ev.target.id; if(i!=="os-q"&&i!=="os-fq")return; clearTimeout(espera); espera=setTimeout(function(){S[i==="os-q"?"q":"fq"]=document.getElementById(i).value;S.pag=0;S.fpag=0;desenha(i);},300);});}
  function carrega(){desenha();
    var falhou=function(){var c=el(); if(c)c.innerHTML=abas()+'<p class="os-vazio">A lista não carregou. Recarregue a página para tentar de novo.</p>';};
    if(S.aba==="ent"&&!D)baixa("oscs_goias.json").then(function(x){D=x;desenha();}).catch(falhou);
    if(S.aba==="fin"&&!F)baixa("financiadores.json").then(function(x){F=x;desenha();}).catch(falhou);}
  window.desenhaOscs=function(){var c=el(); if(!c)return; liga(c); carrega();};
})();
