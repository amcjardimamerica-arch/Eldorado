/* A SALA DE CONTROLE NO FAROL (R140, titular, 01/01/2027). O desenho e as contas são os que estavam no dashboard.html (R53: a medição é a da produção, como
   está). Três blocos, como antes: o servidor, o mapa dos arquivos e a Sala. O HTML entra na seção #v-neural de farol.html na primeira vez que a parte abre. */
(function(){ const casa=document.getElementById("v-neural"); if(!casa||casa.dataset.ok) return; casa.dataset.ok="1"; casa.innerHTML=`
<div class="obs" id="nv-obs">
  <canvas class="ceu" id="nv-ceu" aria-hidden="true"></canvas>
  <div class="palco" id="nv-palco">
  <svg class="rede" id="nv-rede" aria-hidden="true"></svg>
    <div class="topo">
      <div class="titulo"><h2>O sistema inteiro</h2><p>Da coleta do Eldorado à entrega no Farol, com os dois bancos de dados. Cada constelação é uma etapa e cada estrela da Coleta, um motor. Clique em qualquer etapa, mostrador ou estrela para abrir o detalhe.</p>
        <div class="vidro nucleo" onclick="nvVisao(this)" title="abrir a composição do índice"><div id="nv-indice" style="width:150px"></div><div class="contagens" id="nv-contagens"></div></div>
        <div class="vidro esteira"><h3>O caminho do dado</h3><div class="tubo" id="nv-tubo"></div><div class="faint" id="nv-leitura" style="font-size:12px;margin-top:10px">lendo…</div><div id="nv-mudou" style="font-size:12px;margin-top:8px;line-height:1.45"></div></div></div>
      <div class="vidro alarmes"><h3 id="nv-alarmes-tit">Painel de alarmes</h3><div class="janelas" id="nv-janelas"></div></div>
      <div class="vidro maquina" id="nv-maquina" aria-label="O servidor do sistema: processador, memória, disco, GPU e rede"><h3>O servidor do sistema</h3><div class="faint">lendo…</div></div>
    </div>
    <div id="nv-faixas"></div>
    <div class="nervoso">
      <div class="vidro"><div style="padding:16px 18px 0" class="lista"><h4>Sistema nervoso · fluxos automáticos</h4></div><div class="fluxos" id="nv-fluxos"></div><div style="padding:0 18px 16px;font-size:13px" id="nv-token"></div></div>
      <div class="vidro tempo" id="nv-tempo"></div>
    </div>
    <section class="vidro mapa-arq" id="nv-mapa" aria-label="Mapa dos arquivos do sistema">
      <div class="mapa-topo"><div><h3 class="mx">Mapa dos arquivos do sistema</h3>
        <p class="faint">O mapa REAL: cada ligação é extraída do código e das configurações que a produção executa (as importações, os nós dos workflows, os fluxos do GitHub, o registro dos motores, os eventos que gravam os bancos e as tabelas lidas). <span id="nv-mapa-em"></span></p></div>
        <input id="nv-mapa-q" type="search" placeholder="buscar arquivo, componente ou ligação" aria-label="buscar no mapa"></div>
      <div class="mapa-leg"><span><i class="pt" style="background:#16a34a"></i>ponto: funcionamento (rodou sem erro quando chamado)</span><span><i class="pt anel" style="border-color:#d97706"></i>círculo: finalidade (verde, âmbar, vermelho)</span>
        <span><i class="ln" style="background:#7fb0de"></i>usa</span><span><i class="ln" style="background:#16a34a"></i>é usado por</span><span><i class="ln" style="background:#dc2626"></i>ligação em erro</span><span><i class="pt" style="background:#a3a3a3"></i>sem medição ou parado</span></div>
      <div class="mapa-placar" id="nv-mapa-placar"></div>
      <div class="mapa-cols" id="nv-mapa-cols"></div>
      <svg class="mapa-linhas" id="nv-mapa-linhas" aria-hidden="true"></svg>
      <aside class="mapa-ficha" id="nv-mapa-ficha" aria-live="polite"></aside>
    </section>
  </div>
  <div class="dica" id="nv-dica"></div>
  <div class="veu" id="nv-veu"></div>
  <div class="holo" id="nv-holo" role="dialog" aria-modal="true"></div>
</div>
`; })();
/* O servidor do sistema (titular, 24/10/2026): a última leitura do servidor do GitHub onde o sistema roda (o governador
   grava a cada passagem): o processador, a memória, o disco e a GPU, com a marca do alvo de 85%, e as últimas 3 horas. */
(function(){
  const $=id=>document.getElementById(id), pc=v=>v==null?"—":Math.round(v*100)+"%";
  /* 04/11/2026: o escape deste bloco (a lista dos processos usava um que não existe aqui; o erro caía no catch e o mostrador
     inteiro ficava em «lendo…») */
  const e=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const cor=v=>v==null?"#8B93B8":v>=.95?"#FF6B6B":v>=.85?"#FFB347":v>=.6?"#5EE6C8":"#7fb0de";
  function med(nome,v,extra){ return `<div class="med"><small>${nome}</small><b style="color:${cor(v)}">${pc(v)}</b><div class="barra"><i style="width:${Math.min(100,Math.round((v||0)*100))}%;background:${cor(v)}"></i><span class="alvo" title="alvo: 85%"></span></div>${extra?`<div class="rod">${extra}</div>`:""}</div>`; }
  function curva(S){ if(!S||S.length<2) return ""; const W=260,H=54, t0=new Date(S[0].em).getTime(), t1=new Date(S[S.length-1].em).getTime()||t0+1;
    const x=e=>((new Date(e).getTime()-t0)/Math.max(1,t1-t0))*W, y=v=>H-(v||0)*H, L=k=>S.map((p,i)=>(i?"L":"M")+x(p.em).toFixed(1)+","+y(p[k]).toFixed(1)).join("");
    return `<svg class="curva" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" preserveAspectRatio="none"><line x1="0" x2="${W}" y1="${y(.85)}" y2="${y(.85)}" stroke="#EAF2FF" stroke-dasharray="3 3" opacity=".5"/><path d="${L("p")}" fill="none" stroke="#5EE6C8" stroke-width="1.6"/><path d="${L("m")}" fill="none" stroke="#b89cf5" stroke-width="1.6"/></svg><div class="rod"><span style="color:#5EE6C8">processador</span> · <span style="color:#b89cf5">memória</span> · tracejado: o alvo de 85% · últimas 3 h</div>`; }
  /* 04/11/2026 (titular): os processos que mais ocupam a memória, no tamanho da janela do mostrador */
  function procs(M){ const L=(M.processos||[]); if(!L.length) return `<div class="rod">os processos aparecem na próxima leitura da máquina</div>`;
    const mx=Math.max(...L.map(x=>x.mb||0),1);
    return `<div class="rod nv-procs"><div style="margin-bottom:4px">processos que mais ocupam a memória</div>`+L.map(x=>`<div class="nv-proc" title="${e(x.nome)}: ${x.mb} MB"><span class="n">${e(x.nome)}</span><span class="b"><i style="width:${Math.max(2,Math.round(100*(x.mb||0)/mx))}%"></i></span><span class="v">${(x.mb||0)>=1024?((x.mb/1024).toFixed(1)+" GB"):(x.mb+" MB")}</span></div>`).join("")+`</div>`; }
  function desenhar(M){ const el=$("nv-maquina"); if(!el) return;
    if(!M||!M.em){ el.innerHTML='<h3>O servidor do sistema</h3><div class="faint">aguardando a primeira leitura do servidor (a cada 5 minutos)</div>'; return; }
    const relogio=x=>`<div class="med" title="${x.motivo||""}">${window.nvMostrador?window.nvMostrador(x,84):""}<small>${x.nome}</small><div class="rod">${x.id==="sv_rede"&&M.rede?`↓ ${M.rede.entrada_mb_s} · ↑ ${M.rede.saida_mb_s} MB/s`:(x.id==="sv_gpu"?"sem placa de vídeo":(x.motivo||"").split(" · ")[0])}</div></div>`;
    el.innerHTML=`<h3>O servidor do sistema</h3><div class="mq">${(M.instrumentos||[]).map(relogio).join("")}</div>`+
      curva(M.serie)+procs(M); }
  function ler(){ fetch("dados/sala_controle.json?"+Date.now()).then(r=>r.json()).then(d=>desenhar(d.maquina)).catch(()=>{}); }
  const alvo=$("nv-maquina"); if(!alvo) return; let t=null;
  new IntersectionObserver(es=>{ if(es.some(x=>x.isIntersecting)){ ler(); clearInterval(t); t=setInterval(ler,60000);} else clearInterval(t); }).observe(alvo);
})();
/* O mapa dos arquivos do sistema (titular, 24/10/2026): o mapa REAL (dados/mapa_arquivos.json, extraído do código e das
   configurações que a produção executa) com a medição de cada arquivo: o ponto, o círculo e as ligações. */
(function(){
  const $=id=>document.getElementById(id), esc=v=>String(v??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const COR={v:"var(--v)",a:"var(--am)",r:"var(--r)",c:"var(--c)"}, NOMEC={v:"verde",a:"âmbar",r:"vermelho",c:"cinza"};
  const PC={BASE:"var(--acc)",MOTORES:"var(--mot)",BANCO:"var(--ban)"}, NP={BASE:"Base",MOTORES:"Motores",BANCO:"Banco"};
  const TIPO={importa:"importa",fluxo:"fluxo (nó do workflow)",sequencia:"sequência do fluxo",configura:"configura",grava:"grava (evento)",le:"lê",aciona:"aciona (produção)",define:"define o esquema"};
  let M=null, POR={}, USA={}, USADO={}, fixo=null, ativo=null, carregado=0, aVista=false;
  function carregar(){ if(Date.now()-carregado<300000) return; carregado=Date.now();   // R140: relido a cada 5 minutos com o mapa à vista, e de novo quando falha
    fetch("dados/mapa_arquivos.json?"+Date.now()).then(r=>r.json()).then(d=>{ if(M&&M.medido_em===d.medido_em) return; M=d; montar(); filtrar(); if(fixo) POR[fixo]?abrir(fixo):fechar(); })
      .catch(()=>{ carregado=0; if(!M) $("nv-mapa-cols").innerHTML='<div class="faint">o mapa dos arquivos não respondeu; a página tenta de novo sozinha</div>'; }); }
  setInterval(()=>{ if(aVista&&!document.hidden) carregar(); },60000);
  function montar(){ POR={}; USA={}; USADO={}; M.nos.forEach((n,i)=>{POR[n.id]=n; n.k=i; USA[n.id]=[]; USADO[n.id]=[];});
    M.arestas.forEach(a=>{ if(USA[a.de]) USA[a.de].push(a); if(USADO[a.para]) USADO[a.para].push(a); });
    $("nv-mapa-em").textContent=M.medido_em?`Medido pela própria produção em ${new Date(M.medido_em).toLocaleString("pt-BR")}.`:((M.fonte||{}).motivo||"");
    const cont=k=>M.nos.filter(n=>n.p===k).length, parados=M.nos.filter(n=>!n.alcancado).length;
    $("nv-mapa-placar").innerHTML=[[M.nos.length,"arquivos"],[M.arestas.length,"ligações reais"],[cont("v"),"funcionando"],[cont("r"),"em erro"],[cont("c"),"sem medição ou parados"],
      [M.nos.filter(n=>n.c==="v").length,"finalidade cumprida"],[parados,"fora da produção"],[M.nos.filter(n=>n.id.endsWith(".py")&&!n.testado).length,"código sem teste"],
      [M.nos.filter(n=>(n.c==="a"||n.c==="r")&&!n.h).length,"causas próprias (âmbar ou vermelho)"],[M.nos.filter(n=>n.h).length,"âmbar herdado de quem usa"]]
      .map(([v,t])=>`<div><b>${v}</b>${esc(t)}</div>`).join("");
    const G={BASE:{},MOTORES:{},BANCO:{}}; M.nos.forEach(n=>{(G[n.parte][n.componente]=G[n.parte][n.componente]||[]).push(n);});
    const ordem=(a,b)=>a[0].startsWith("motor ")-b[0].startsWith("motor ")||a[0].localeCompare(b[0]);
    $("nv-mapa-cols").innerHTML=["BASE","MOTORES","BANCO"].map(p=>`<div class="mapa-col"><h4><i class="pt" style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${PC[p]}"></i>${NP[p]} · ${M.nos.filter(n=>n.parte===p).length}</h4>`+
      Object.entries(G[p]).sort(ordem).map(([g,L])=>`<div class="mapa-grupo"><div class="gt">${esc(g)}</div>`+L.map(n=>`<button class="st" id="ma-${n.k}" data-c="${esc(n.id)}" title="${esc(n.m||"")}"
        data-b="${esc((n.id+" "+g+" "+(n.f||"")+" "+(USA[n.id]||[]).map(a=>a.rotulo).join(" ")).toLowerCase())}"><i class="dot" style="background:${COR[n.p]||COR.c};--anel:${COR[n.c]||COR.c}"></i><span>${esc(n.id.replace("eldorado/",""))}</span><small>${(USA[n.id].length+USADO[n.id].length)}</small></button>`).join("")+`</div>`).join("")+`</div>`).join("");
  }
  const el=c=>POR[c]?$("ma-"+POR[c].k):null;
  function desenhar(c){ const sv=$("nv-mapa-linhas"), S=$("nv-mapa"); sv.innerHTML=""; S.querySelectorAll(".st.sel,.st.lig").forEach(e=>e.classList.remove("sel","lig")); if(!c){S.classList.remove("foco"); return;}
    const e=el(c); if(!e) return; S.classList.add("foco"); e.classList.add("sel"); const R=S.getBoundingClientRect(), cen=x=>{const r=x.getBoundingClientRect(); return [r.left-R.left+10,r.top-R.top+r.height/2];};
    const [x1,y1]=cen(e); let o=""; const L=M.linhas||{};
    const ln=(a,outro,base)=>{ const b=el(outro); if(!b||b.classList.contains("oculto")) return; b.classList.add("lig"); const [x2,y2]=cen(b); const dx=Math.max(50,Math.abs(x2-x1)*.35);
      const cor=L[a.de+">"+a.para]==="r"?"var(--r)":base; o+=`<path d="M${x1},${y1} C${x1-dx},${y1} ${x2-dx},${y2} ${x2},${y2}" fill="none" stroke="${cor}" stroke-width="1.7" opacity=".9"/><circle cx="${x2}" cy="${y2}" r="3.4" fill="${cor}"/>`; };
    USA[c].forEach(a=>ln(a,a.para,"var(--acc)")); USADO[c].forEach(a=>ln(a,a.de,"var(--v)")); sv.innerHTML=o+`<circle cx="${x1}" cy="${y1}" r="5" fill="var(--acc)"/>`; }
  function lista(L,lado){ if(!L.length) return "—"; return L.map(a=>{const o=lado==="usa"?a.para:a.de; return `<div><code>${esc(o.replace("eldorado/",""))}</code> · ${esc(TIPO[a.tipo]||a.tipo)}${a.rotulo?" · "+esc(a.rotulo):""}</div>`;}).join(""); }
  function abrir(c){ const n=POR[c]; if(!n) return; fixo=c; desenhar(c); const F=$("nv-mapa-ficha");
    F.innerHTML=`<button class="fechar" id="nv-mapa-fx">Fechar</button><div class="faint">${esc(NP[n.parte])} · ${esc(n.componente)}</div><h3 class="mx" style="margin:6px 0 4px;font-size:15px">${esc(n.id)}</h3>
      <dl><dt>Finalidade</dt><dd>${esc(n.f||"—")}</dd>
      <dt>Funcionamento (o ponto)</dt><dd><b style="color:${COR[n.p]}">${NOMEC[n.p]}</b> · ${esc(n.m||"")}</dd>
      <dt>Finalidade cumprida (o círculo)</dt><dd><b style="color:${COR[n.c]}">${NOMEC[n.c]}</b></dd>
      <dt>Na produção</dt><dd>${n.alcancado?"alcançado a partir dos fluxos da produção":"<b style='color:var(--c)'>fora do funcionamento</b>: nenhum fluxo da produção o alcança"}${n.id.endsWith(".py")?(n.testado?" · com teste":" · <b>sem teste</b>"):""}</dd>
      ${n.tabelas&&n.tabelas.length?`<dt>Tabelas</dt><dd>${n.tabelas.map(t=>`<code>${esc(t)}</code>`).join(" ")}</dd>`:""}
      <dt>Usa (${USA[c].length})</dt><dd>${lista(USA[c],"usa")}</dd><dt>É usado por (${USADO[c].length})</dt><dd>${lista(USADO[c],"usado")}</dd></dl>`;
    F.classList.add("aberta"); $("nv-mapa").classList.add("com-ficha"); requestAnimationFrame(()=>desenhar(c)); $("nv-mapa-fx").onclick=fechar; }
  function fechar(){ $("nv-mapa-ficha").classList.remove("aberta"); $("nv-mapa").classList.remove("com-ficha"); fixo=null; ativo=null; desenhar(null); }
  document.addEventListener("click",ev=>{ const b=ev.target.closest("#nv-mapa .st"); if(b) abrir(b.dataset.c); });
  document.addEventListener("mouseover",ev=>{ const b=ev.target.closest("#nv-mapa .st"); if(b&&!fixo&&b.dataset.c!==ativo){ativo=b.dataset.c; desenhar(ativo);} });
  document.addEventListener("keydown",e=>{ if(e.key==="Escape"&&fixo) fechar(); });
  addEventListener("resize",()=>{ if(fixo||ativo) desenhar(fixo||ativo); });
  document.addEventListener("input",ev=>{ if(ev.target.id==="nv-mapa-q") filtrar(); });
  function filtrar(){ const t=($("nv-mapa-q").value||"").trim().toLowerCase();
    document.querySelectorAll("#nv-mapa .st").forEach(e=>e.classList.toggle("oculto",!!t&&!e.dataset.b.includes(t))); if(fixo) desenhar(fixo); }
  const io=new IntersectionObserver(es=>{ aVista=es.some(x=>x.isIntersecting); if(aVista) carregar(); else if(fixo) fechar(); }); const alvo=$("nv-mapa"); if(alvo) io.observe(alvo);
})();
(function(){
  const COR={verde:"#5EE6C8",amarelo:"#FFB347",vermelho:"#FF6B6B",cinza:"#8B93B8",operacao:"#7DB4FF"}, EST={verde:"normal",amarelo:"atenção",vermelho:"alarme",cinza:"sem leitura",operacao:"operação · pede o ciente"};
  // 17/11/2026 (R59): o indicador de operação fora da faixa tem cor própria e pede o ciente — não é falha
  const corDe=x=>x&&x.classe==="operacao"&&(x.estado==="amarelo"||x.estado==="vermelho")?"operacao":(x?x.estado:"cinza");
  const ETAPAS=[   /* 18/10/2026 (titular): os 9 compartimentos da sala, na ordem do workflow; a Regência avalia cada um */
    {id:"regencia",nome:"Regência",faz:"A rede neural organiza todas as informações do sistema, avalia se cada compartimento está sendo cumprido e aciona as ferramentas para chegar aos livros completos.",ids:["rg_regencia","pa_passagem","pa_falhas","al_abertos","ma_cobertura","ma_esgotados","dg_finalidade","ma_memoria_etapa"]},
    {id:"coleta",nome:"Coleta",faz:"Os motores encontram as oportunidades; cada motor é uma estrela e precisa ler dentro da sua cadência.",ids:["mo_saude","mo_sinais","mo_cadencia","mo_retentativa","mo_fora_da_fila","es_coleta"]},
    {id:"certificacao",nome:"Certificação",faz:"O Cartório, hub dos livros: cada livro é verificado um a um, com todas as ferramentas e até 3 tentativas por ferramenta.",ids:["ca_12","es_esteira_parada","es_parcial"]},
    {id:"investigacao",nome:"Investigação",faz:"O Interceptador e os Pilotos pesquisam o que o Cartório não alcança.",ids:["pi_interceptador","pi_espiao","pi_piloto","pi_missoes","pi_vagas"]},
    {id:"externa",nome:"Verificação externa",faz:"A exceção: o que esgotou as tentativas vai ao Claude no Chrome, que resolve de forma definitiva.",ids:["ve_para_o_chrome","de_decisoes","es_expurgo","ve_bloqueadas","ve_importado","al_externa"]},
    {id:"repositorio",nome:"Repositório",faz:"Os dois bancos de dados, a Biblioteca e o Cérebro: íntegros, com a cópia em dia e sem dado recusado. Um registro por oportunidade, nenhum dado fora dos livros.",ids:["bd_integridade","bd_copia","bd_recusados","ab_link_oficial","es_banco_unico","hi_crescimento"]},
    {id:"biblioteca",nome:"Biblioteca",faz:"Cada oportunidade tem o seu livro, com histórico e motor que vigia a próxima edição.",ids:["hi_uso","es_orfaos"]},
    {id:"aprendizado",nome:"Comandante e Aprendizado",faz:"O Comandante decide (em paralelo com a ordem fixa, por enquanto) e o Aprendizado mede: a rede, as decisões avaliadas e o rendimento contra a ordem fixa.",ids:["rn_auc","rn_precisao","rn_revocacao","rn_brier","rn_treino","cm_comparacao","cm_decisoes","rn_acerto_50","rn_rotulos"]},
    {id:"farol",nome:"Farol de Alexandria",faz:"O fim do caminho: o que foi validado chega ao Farol, chega completo, e cada ferramenta do Farol abre com os dados dela. Aqui só entram erros e falhas.",ids:["fa_entrega","fa_incompletas","fa_ferramentas","fa_local"]}];
  const CURTO={bd_integridade:"defeitos nos bancos",bd_copia:"dias desde a cópia dos livros",bd_recusados:"dados recusados pelo banco",fa_entrega:"validadas que não chegaram",fa_incompletas:"entregues com dado faltando",fa_ferramentas:"ferramentas com erro",fa_local:"falhas neste computador",rg_regencia:"compartimentos cumpridos",fl_fila:"livros prontos na fila",mo_retentativa:"aguardando nova tentativa",mo_fora_da_fila:"fora da fila",es_curadoria:"links aprovados",es_parcial:"documentos sem texto",es_expurgo:"indicados para o expurgo",es_banco_unico:"bancos fora dos livros",ma_cobertura:"cobertura do dia",ma_esgotados:"sem leitura completa",mo_saude:"funcionando",mo_cadencia:"fora da cadência",es_coleta:"coletados",rn_auc:"discernimento",
    rn_precisao:"precisão",rn_revocacao:"revocação",rn_brier:"erro de calibração",cm_comparacao:"Comandante × ordem fixa",cm_decisoes:"decisões do Comandante",rn_treino:"idade do modelo",es_abertas:"abertas",es_livros:"com livro",es_vigilancia:"livros vigiados",
    ca_12:"itens certificados",pi_interceptador:"na fila do Interceptador",pi_espiao:"achados do Espião aceitos",pi_piloto:"tentativas do Interceptador",em_rankings:"empresas nos rankings",es_validadas:"validadas",es_fichas:"fichas",de_decisoes:"livros aguardando o Claude",al_externa:"alimentação externa",dg_finalidade:"finalidade do sistema",hi_uso:"arquivos sem uso",hi_frio:"pacotes no arquivo frio"};
  /* 18/10 (titular): na Coleta, cada MOTOR é uma estrela — amarela/vermelha quando há atenção/erro */
  const estrelasMotores=et=>{ if(et.id!=="coleta"||!SC) return ""; const c=(SC.compartimentos||[]).find(x=>x.id==="coleta"); const M=(c&&c.estrelas)||[];
    if(!M.length) return ""; const ord={vermelho:0,amarelo:1,cinza:2,verde:3}; const L=[...M].sort((a,b)=>(ord[a.estado]??2)-(ord[b.estado]??2));
    return `<div class="faint" style="font-size:12px;margin:2px 0 6px">${L.length} motores · ${L.filter(m=>m.estado==="vermelho").length} em erro · ${L.filter(m=>m.estado==="amarelo").length} em atenção</div><div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:8px">`+
      L.map(m=>`<span title="${e(m.nome)} — ${e(m.resultado)}" style="color:${COR[m.estado]||COR.cinza};font-size:15px;line-height:1">★</span>`).join("")+`</div>`; };
  let SC=null, foco=null, ESTRELAS=[], NOS=[], ativa=false, quieto=matchMedia("(prefers-reduced-motion: reduce)").matches;
  /* 02/11/2026 (titular): o alarme de SOBRECARGA tem a marca de ciência — ao abrir, «Ciente — retirar o alerta» o tira do
     painel neste navegador; se a sobrecarga voltar a acontecer (outra ocorrência), ele reaparece */
  const CIENTE_K="sala-cientes";
  const cientes=()=>{ try{ return JSON.parse(localStorage.getItem(CIENTE_K)||"{}")||{}; }catch(err){ return {}; } };
  const ehSobrecarga=a=>/comandante:carga/.test(a.modulo||"")||/carga está acima/i.test((a.motivo||"")+" "+(a.nome||""));
  const marcaCiente=a=>String(a.quando||"")+"|"+String(a.repeticoes||"");
  function filtraCientes(d){ if(!d) return d; const c=cientes(); d.anunciadores=(d.anunciadores||[]).filter(a=>!(ehSobrecarga(a)&&c[a.id]===marcaCiente(a))); return d; }
  window.nvCiente=function(id){ const a=((SC&&SC.anunciadores)||[]).find(x=>x.id===id); if(!a) return; const c=cientes(); c[id]=marcaCiente(a);
    try{ localStorage.setItem(CIENTE_K,JSON.stringify(c)); }catch(err){} filtraCientes(SC); nvFecha(); desenha(); };
  window.nvAlerta=function(id,origem){ const a=((SC&&SC.anunciadores)||[]).find(x=>x.id===id); if(!a) return; const H=$("nv-holo"), V=$("nv-veu"); foco=null;
    H.innerHTML=`<div class="conteudo"><button class="fechar" onclick="nvFecha()">Fechar</button><div class="faint" style="font-size:13px">alarme do sistema${a.modulo?" · "+e(a.modulo):""}</div>
      <h3>${e(a.nome||"Alarme")}</h3><p style="color:#C9CFEA;margin:6px 0;max-width:80ch">${e(a.motivo||"")}</p>
      <div class="faint">aberto em ${dm(a.quando)}${a.repeticoes?` · ${a.repeticoes} ocorrência(s)`:""}</div>
      ${ehSobrecarga(a)?`<div style="margin-top:18px"><button class="nv-ciente" type="button" onclick="nvCiente('${e(a.id)}')">Ciente — retirar o alerta</button>
      <div class="faint" style="font-size:12.5px;margin-top:8px;max-width:70ch">A sobrecarga é a proteção do governador funcionando: os voos do Interceptador caem para 2 e, com a memória acima de 92% por 15 minutos, o ciclo é reiniciado. Ao marcar ciente, o alerta sai do painel neste navegador; se a sobrecarga voltar a acontecer, ele reaparece.</div></div>`:""}</div>`;
    abrirJanela(H,V,origem); };
  const $=id=>document.getElementById(id);
  const e=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const n=v=>v==null?"—":typeof v==="number"?v.toLocaleString("pt-BR",{maximumFractionDigits:Math.abs(v)<1&&v!==0?3:1}):e(v);
  const idade=h=>h==null?"sem registro":h<1?`há ${Math.max(1,Math.round(h*60))} min`:h<48?`há ${Math.round(h)} h`:`há ${Math.round(h/24)} dias`;
  const dm=q=>{const t=new Date(q);return isNaN(t)?"—":t.toLocaleString("pt-BR",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}).replace(",","");};
  const I=id=>(SC.instrumentos||[]).find(x=>x.id===id);
  const PT={success:"concluído",failure:"falhou",in_progress:"em execução",queued:"na fila",pending:"aguardando",cancelled:"cancelado",completed:"concluído",skipped:"pulado",waiting:"aguardando"};
  /* 29/10/2026: em execução é verde (o ciclo é permanente, por desenho); a cor é a da última execução TERMINADA:
     falha vermelho, sucesso verde, cancelada (pela implantação) cinza */
  // 25/12/2026 (R45): o fluxo de agenda que não roda dentro do limite dele é amarelo, com o motivo: parado há 7 dias, o Vigia seguia verde
  const atrasoFluxo=f=>f.limite_h&&f.idade_h>f.limite_h?` · atrasado (limite: ${n(f.limite_h)} h)`:"";
  const luzFluxo=f=>{const c=f.situacao==="completed"?f.conclusao:(f.ultima_conclusao||null);
    return c==="failure"?"vermelho":atrasoFluxo(f)?"amarelo":(f.situacao!=="completed"||c==="success")?"verde":"cinza";};
  // 24/12/2026 (R59): a cor que conta para a etapa, igual à de sala.py (efetivo e ORDEM): a operação não a tira do verde
  const efetivo=x=>{const c=corDe(x); return c==="operacao"?"verde":c;};
  const pior=L=>["vermelho","amarelo","cinza","verde"].find(k=>L.some(x=>x&&efetivo(x)===k))||"cinza";
  /* mostrador: arco de 270°, faixas normal/atenção/alarme no anel externo, valor em arco luminoso e ponto-ponteiro */
  window.nvMostrador=(x,t)=>mostrador(x,t);
  function mostrador(x,t){
    const esc=x.escala||[0,1], [a,b]=esc, v=typeof x.valor==="number"?x.valor:null, c=t/2, r=t*.36, R=t*.45, A0=135, A1=405;
    const ang=q=>A0+(A1-A0)*Math.min(1,Math.max(0,(q-a)/(b-a))), P=(g,rr)=>[c+rr*Math.cos(g*Math.PI/180),c+rr*Math.sin(g*Math.PI/180)];
    const arc=(g0,g1,rr)=>{const [x0,y0]=P(g0,rr),[x1,y1]=P(g1,rr);return `M${x0.toFixed(1)} ${y0.toFixed(1)} A${rr} ${rr} 0 ${g1-g0>180?1:0} 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`;};
    let z=""; const f=x.faixa;
    if(f){const N=f.normal||[null,null],AL=f.alarme||[null,null], seg=(q0,q1,cor)=>{if(q1>q0) z+=`<path d="${arc(ang(q0),ang(q1),R)}" stroke="${cor}" stroke-width="${t*.022}" fill="none" opacity=".9"/>`;};
      const lo=AL[0]!=null?AL[0]:a, no=N[0]!=null?N[0]:lo, hi=AL[1]!=null?AL[1]:b, nh=N[1]!=null?N[1]:hi;
      seg(a,lo,COR.vermelho); seg(lo,no,COR.amarelo); seg(no,nh,COR.verde); seg(nh,hi,COR.amarelo); seg(hi,b,COR.vermelho);}
    let tk=""; for(let i=0;i<=27;i++){const g=A0+i*10,[x0,y0]=P(g,r+t*.05),[x1,y1]=P(g,r+t*(i%3?.075:.095));tk+=`<line x1="${x0.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${x1.toFixed(1)}" y2="${y1.toFixed(1)}" stroke="rgba(234,242,255,${i%3?.18:.4})" stroke-width="1"/>`;}
    const gv=v==null?A0:ang(v), L=Math.PI*r*(270/180), frac=(gv-A0)/270, [px,py]=P(gv,r), cor=COR[corDe(x)]||COR.cinza, id="g"+Math.random().toString(36).slice(2,8);
    const txt=v==null?"—":(x.unidade==="%"?Math.round(v)+"%":n(v));
    return `<svg viewBox="0 0 ${t} ${t}" width="${t}" height="${t}" role="img" aria-label="${e(x.nome)}: ${txt}"><defs><linearGradient id="${id}" x1="0" x2="1"><stop offset="0" stop-color="#9B8CFF"/><stop offset="1" stop-color="${cor}"/></linearGradient>
      <filter id="${id}b"><feGaussianBlur stdDeviation="2.4"/></filter></defs>${z}${tk}
      <path d="${arc(A0,A1-.01,r)}" stroke="rgba(255,255,255,.07)" stroke-width="${t*.06}" fill="none" stroke-linecap="round"/>
      <path class="va" d="${arc(A0,A1-.01,r)}" stroke="url(#${id})" stroke-width="${t*.06}" fill="none" stroke-linecap="round" style="stroke-dasharray:${L.toFixed(1)};stroke-dashoffset:${(L*(1-frac)).toFixed(1)}" data-l="${L.toFixed(1)}" data-o="${(L*(1-frac)).toFixed(1)}"/>
      <g class="vivo" data-c="${c}" data-a="${(gv-A0).toFixed(1)}"><circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="${t*.06}" fill="${cor}" filter="url(#${id}b)"/><circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="${t*.028}" fill="#fff"/></g>
      <text x="${c}" y="${c+t*.05}" text-anchor="middle" font-family="Michroma,Saira,sans-serif" font-size="${t*(txt.length>5?.13:.16)}" fill="#EAF2FF">${txt}</text></svg>`;
  }
  function trilha(id,w=180){ const v=(SC.historico||[]).map(p=>(p.v||{})[id]).filter(q=>typeof q==="number"); if(v.length<2) return `<span class="faint">a tendência aparece depois de duas passagens</span>`;
    const mn=Math.min(...v),mx=Math.max(...v),h=30,dx=w/(v.length-1);
    return `<svg width="${w}" height="${h}"><polyline points="${v.map((y,i)=>`${(i*dx).toFixed(1)},${(h-3-(mx===mn?h/2:(y-mn)/(mx-mn)*(h-6))).toFixed(1)}`).join(" ")}" fill="none" stroke="#5EE6C8" stroke-width="1.8"/></svg>`; }
  function faixaTxt(f,u){ if(!f) return "sem régua (o instrumento fica cinza)"; if(f.regra) return f.regra; const N=f.normal||[null,null],A=f.alarme||[null,null],p=[],s=u?" "+u:"";
    if(N[0]!=null||N[1]!=null) p.push("normal "+(N[0]!=null&&N[1]!=null?`de ${n(N[0])} a ${n(N[1])}`:N[0]!=null?`a partir de ${n(N[0])}`:`até ${n(N[1])}`)+s);
    if(A[0]!=null) p.push(`alarme abaixo de ${n(A[0])}${s}`); if(A[1]!=null) p.push(`alarme acima de ${n(A[1])}${s}`); return p.join("; "); }
  const linhas=(obj,lim=6,fmt,tipo)=>Object.entries(obj||{}).sort((a,b)=>(typeof b[1]==="number"?b[1]:0)-(typeof a[1]==="number"?a[1]:0)).slice(0,lim)
    .map(([k,v])=>`<div${tipo?` data-det="${tipo}|${e(k)}"`:""}><span title="${e(k)}">${e(k)}</span><b>${fmt?fmt(v):n(v)}</b></div>`).join("");
  /* o que cada etapa lista ao lado dos mostradores (resumo) e no holograma (completo) */
  function resumo(et){ const D=SC.detalhes||{}, M=SC.mimico||[];
    switch(et.id){
      case "regencia":{const c={}; (D.maestro||[]).forEach(m=>c[m.cobertura||"—"]=(c[m.cobertura||"—"]||0)+1); return `<h4>Cobertura dos ${n((D.maestro||[]).length)} motores planejados</h4>`+linhas(c,5);}
      case "coleta":{const f=(D.motores||[]).filter(m=>m.luz==="vermelho"), a=(D.motores||[]).filter(m=>m.luz==="amarelo");
        /* 05/11/2026 (titular): além das falhas, os motores com SINAL de perda (fonte pendente ou abandonada, sem novidade) */
        return `<h4>Motores em falha (${f.length})</h4>`+(f.slice(0,5).map(m=>`<div title="${e(m.resultado||"")}"><span>${e(m.nome)}</span><b style="color:${COR.vermelho}">falha</b></div>`).join("")||"<div><span>nenhum</span></div>")
          +`<h4>Motores com sinal de perda (${a.length})</h4>`+(a.slice(0,8).map(m=>`<div title="${e(m.resultado||"")}"><span>${e(m.nome)}</span><b style="color:${COR.amarelo}">${e(((m.resultado||"").split("⚠")[1]||"sinal").trim().slice(0,46))}</b></div>`).join("")||"<div><span>nenhum</span></div>");}
      case "repositorio": return `<h4>De onde vêm as abertas</h4>`+linhas(D.por_origem,6);
      case "aprendizado":{const R=D.rede_entregou||{}; /* 29/10/2026: os números da rede (antes lia campos que não existem: NaN) */ return `<h4>O que a rede entregou</h4><div><span>pendentes avaliados</span><b>${n(R.pendentes_avaliados)}</b></div><div><span>pendentes prováveis reais</span><b>${n(R.pendentes_provaveis_reais)}</b></div><div><span>decisões usadas para aprender</span><b>${n(R.decisoes_no_treino)}</b></div>${R.aviso?`<div class="faint" style="font-size:12px">${e(R.aviso)}</div>`:""}`+linhas(D.proximo_passo,4);}
      case "biblioteca": return `<h4>Estantes das abertas</h4>`+linhas(D.estantes,4);
      case "certificacao": return `<h4>Eficiência por item</h4>`+Object.entries(D.cartorio_itens||{}).sort((a,b)=>(a[1].eficiencia||0)-(b[1].eficiencia||0)).slice(0,5)
        .map(([k,v])=>`<div style="display:block"><span style="display:flex;justify-content:space-between"><span>${e(k)}</span><b>${Math.round(100*(v.eficiencia||0))}%</b></span><div class="barra"><i style="width:${Math.round(100*(v.eficiencia||0))}%"></i></div></div>`).join("");
      case "investigacao": return `<h4>Fila do Interceptador</h4>`+linhas(D.interceptador_fila,4)+`<h4 style="margin-top:10px">A escada de acesso em uso</h4>`+(Object.keys(D.escada||{}).length?linhas(D.escada,8):`<div class="faint" style="font-size:12px">ainda sem registro: a escada passou a registrar o degrau em 29/10/2026</div>`);
      case "externa": return `<h4>Fila de reprocessamento</h4>`+linhas(Object.fromEntries(Object.entries(D.reprocessar||{}).map(([k,v])=>[k.split(":")[0].split("→")[0].trim(),v])),4);
      case "farol":{ const F=D.farol||{}, E=F.ferramentas||[], R=E.filter(x=>x.estado!=="verde"), q=L=>(L||[]).slice(0,4).map(x=>`<div title="${e(x.titulo)}${x.falta?": falta "+e(x.falta.join(", ")):""}"><span>${e(x.titulo)}</span><b style="color:${COR.amarelo}">${e(x.falta?"falta "+x.falta.join(", "):"não chegou")}</b></div>`).join("");
        if(!F.lido_em) return `<h4>A entrega no Farol</h4><div class="faint" style="font-size:12.5px">${e(F.motivo||"aguardando a primeira conferência da produção")}</div>`+locais(6);
        return `<h4>Ferramentas do Farol · ${n(E.length-R.length)} de ${n(E.length)} sem erro</h4>`+R.slice(0,4).map(x=>`<div title="${e(x.motivo)}"><span>${e(x.nome)}</span><b style="color:${COR[x.estado]}">${e(x.motivo.slice(0,40))}</b></div>`).join("")+q(F.faltam)+q(F.incompletos)+locais(6); }
    } return ""; }
  function contadores(et){ const R=SC.instrumentos||[], M=SC.mimico||[]; const c=(v,t)=>`<div class="cnt"><b>${n(v)}</b><small>${e(t)}</small></div>`;
    switch(et.id){
      case "regencia": return c((SC.detalhes?.maestro||[]).length,"motores planejados hoje");
      case "repositorio": return c(M[2]?.valor,"abertas (agora)")+c(M[7]?.valor,"validadas no Farol")+c((M[2]?.valor||0)-(M[7]?.valor||0),"em verificação (na esteira)");
      case "externa": return c(M[6]?.valor,"na verificação externa")+c(Object.values(SC.detalhes?.reprocessar||{}).reduce((s,x)=>s+(x||0),0),"a reprocessar");
      case "farol": return c(M[7]?.valor,"validadas (agora)")+((SC.detalhes||{}).farol?.entregues!=null?c(SC.detalhes.farol.entregues,"entregues no Farol"):"");
    } return ""; }
  function pulso(et){ const L=et.ids.map(I).filter(x=>x&&x.id!=="fa_local"); const q=L.filter(x=>x.quando).sort((a,b)=>String(b.quando).localeCompare(String(a.quando)))[0];
    const base=L.find(x=>typeof x.valor==="number");
    return `<div class="pulso cam" style="--d:.8"><div>último sinal <b>${q?idade(q.idade_h):"—"}</b></div><div class="faint" style="margin:3px 0 6px">${q?e(q.nome)+" · a cada "+n(q.cadencia_h)+" h":"aguardando a primeira leitura"}</div>${base?trilha(base.id,170):""}</div>`; }
  /* 09/11/2026 (titular): o cartão de cada etapa em três linhas — os RELÓGIOS dos parâmetros mais importantes (só com a faixa
     do bom e do ruim) no topo; os demais NÚMEROS compactos na linha de baixo; o ÚLTIMO SINAL na última linha */
  const ehRelogio=x=>x.relogio&&x.escala&&typeof x.valor==="number";
  function medidas(et){ const L=et.ids.map(I).filter(Boolean), R=L.filter(ehRelogio), N=L.filter(x=>!ehRelogio(x));
    const rel=R.map(x=>`<button class="med cam" style="--d:1.6" onclick="event.stopPropagation();nvHolo('${et.id}',this,'${x.id}')">${mostrador(x,104)}<small>${e(CURTO[x.id]||x.nome)}</small></button>`).join("");
    const num=N.map(x=>`<button class="cnt-c cam" style="--d:1.2;--c:${COR[corDe(x)]||COR.cinza}" onclick="event.stopPropagation();nvHolo('${et.id}',this,'${x.id}')" title="${e(x.motivo||"")}"><b class="mx">${n(x.valor)}</b><small>${e(CURTO[x.id]||x.nome)}</small></button>`).join("");
    return `${rel?`<div class="med-rel">${rel}</div>`:""}<div class="med-num">${num}${contadores(et)}</div>`; }
  /* holograma: nasce do elemento clicado (morph do retângulo de origem até o centro) */
  function completo(et){ const D=SC.detalhes||{}; let h="";
    if(et.id==="regencia") h=`<div class="bloco"><h4>Plano do maestro · ${n((D.maestro||[]).length)} motores</h4><div class="matriz">${(D.maestro||[]).map(m=>`<span data-det="maestro|${e(m.motor)}" title="${e(m.motor)} · ${e(m.cobertura)} · tentativas ${n(m.tentativas)}"><i style="background:${m.cobertura==="completa"?COR.verde:m.cobertura==="parcial"?COR.amarelo:m.cobertura==="pendente_local"?COR.violeta||"#9B8CFF":COR.cinza}"></i>${e(m.motor)}</span>`).join("")}</div></div>`;
    if(et.id==="coleta") h=`<div class="bloco"><h4>Cada motor · ${n((D.motores||[]).length)}</h4><div class="matriz">${(D.motores||[]).map(m=>`<span data-det="motor|${e(m.id)}" title="${e(m.resultado)}"><i style="background:${m.luz==="vermelho"?COR.vermelho:m.luz==="verde"?COR.verde:COR.cinza}"></i>${e(m.nome)}</span>`).join("")}</div></div>`;
    if(et.id==="repositorio"||et.id==="aprendizado") h=`<div class="bloco"><h4>Próximo passo de cada aberta</h4><div class="lista">${linhas(D.proximo_passo,10,null,"passo")}</div></div><div class="bloco"><h4>Etapa da esteira</h4><div class="lista">${linhas(D.por_etapa,9,null,"etapa")}</div></div><div class="bloco"><h4>De onde vêm as abertas</h4><div class="lista">${linhas(D.por_origem,9,null,"origem")}</div></div>`;
    if(et.id==="biblioteca") h=`<div class="bloco"><h4>Estantes</h4><div class="lista">${linhas(D.estantes,4,null,"estante")}</div></div>`;
    if(et.id==="certificacao") h=`<div class="bloco"><h4>Os 12 itens</h4><div class="lista">${Object.entries(D.cartorio_itens||{}).map(([k,v])=>`<div style="display:block" data-det="item|${e(k)}"><span style="display:flex;justify-content:space-between"><span>${e(k)}</span><b>${Math.round(100*(v.eficiencia||0))}% · ${n(v.obtidos)} obtidos de ${n(v.faltavam)}</b></span><div class="barra"><i style="width:${Math.round(100*(v.eficiencia||0))}%"></i></div></div>`).join("")}</div></div>`;
    if(et.id==="investigacao") h=`<div class="bloco"><h4>Últimas missões do Interceptador</h4><div class="lista">${(D.interceptador_missoes||[]).map((m,ix)=>`<div data-det="missao|${ix}"><span title="${e(m.alvo)}">${dm(m.em)} · ${e(m.alvo)}</span><b>${e(m.modo)}</b></div>`).join("")}</div></div>
      <div class="bloco"><h4>Famílias de busca do Espião</h4><div class="lista">${Object.entries(D.espiao_familias||{}).sort((a,b)=>(b[1].usos||0)-(a[1].usos||0)).map(([k,v])=>`<div data-det="familia|${e(k)}"><span>${e(k.replace(/_/g," "))}</span><b>${n(v.usos)} voos · ${n(v.achados)} achados · ${n(v.empresas)} empresas</b></div>`).join("")}</div></div>`;
    if(et.id==="externa") h=`<div class="bloco"><h4>Fila de reprocessamento</h4><div class="lista">${linhas(D.reprocessar,14,null,"reproc")}</div></div>`;
    if(et.id==="repositorio") h=`<div class="bloco"><h4>Os bancos de dados</h4><div class="lista">${(D.bancos||[]).map(b=>`<div title="${e(b.motivo)}"><span>${e(b.nome)}: ${e(b.motivo)}</span><b style="color:${COR[b.estado]||COR.cinza}">${EST[b.estado]||"sem leitura"}</b></div>`).join("")||"<div><span>aguardando a conferência da produção</span></div>"}</div></div>`+h;
    if(et.id==="farol"){ const F=D.farol||{}; const li=(t,L,v)=>(L||[]).length?`<div class="bloco"><h4>${t} · ${n(L.length)}</h4><div class="lista">${L.map(x=>`<div title="${e(x.titulo)}"><span>${e(x.titulo)}</span><b style="color:${COR.amarelo}">${e(v(x))}</b></div>`).join("")}</div></div>`:"";
      h=`<div class="bloco"><h4>Cada ferramenta do Farol${F.lido_em?` · conferidas ${dm(F.lido_em)}`:""}</h4><div class="lista">${(F.ferramentas||[]).map(x=>`<div title="${e(x.motivo)}"><span>${e(x.nome)}: ${e(x.motivo)}</span><b style="color:${COR[x.estado]||COR.cinza}">${EST[x.estado]||"sem leitura"}</b></div>`).join("")||`<div><span>${e(F.motivo||"aguardando a primeira conferência da produção")}</span></div>`}</div></div>`
        +li("Validadas que não chegaram ao Farol",F.faltam,()=>"não chegou")+li("Entregues com dado faltando",F.incompletos,x=>"falta "+x.falta.join(", "))
        +`<div class="bloco"><h4>Neste computador</h4><div class="lista">${locais(99)}</div><p class="faint" style="font-size:12.5px;margin:10px 0 0">Esta conferência é feita aqui, no seu navegador, e não sai dele.</p>${(LOCAL?.falhas||[]).length?`<p style="margin:10px 0 0"><button class="nv-ciente" type="button" onclick="event.stopPropagation();nvLimpaLocal()">Já vi: limpar os erros das telas</button></p>`:""}</div>`; }
    return h; }
  /* R140: a conferência deste computador (farol-gestao.js, AMCFarolLocal). Vira um instrumento como os outros, só nesta tela; nada é enviado */
  let LOCAL=null;
  function locais(lim){ if(!LOCAL) return ""; const r=LOCAL.itens.filter(x=>lim>50||!x.ok);
    return r.map(x=>`<div title="${e(x.motivo)}"><span>${e(x.nome)}: ${e(x.motivo)}</span><b style="color:${x.ok?COR.verde:COR.vermelho}">${x.ok?"normal":"falha"}</b></div>`).join("")
      +(lim>50?LOCAL.falhas.map(f=>`<div title="${e(f.erro)}"><span>${e(f.onde)}: ${e(f.erro)}</span><b>${dm(f.em)}</b></div>`).join(""):""); }
  async function juntaLocal(d){ if(!d||!window.AMCFarolLocal) return d; try{ LOCAL=await window.AMCFarolLocal.confere(); }catch(err){ LOCAL={itens:[{nome:"Conferência deste computador",ok:false,motivo:String(err.message||err).slice(0,120)}],falhas:[]}; }
    const mal=LOCAL.itens.filter(x=>!x.ok), est=mal.length?"vermelho":"verde";
    d.instrumentos=(d.instrumentos||[]).filter(x=>x.id!=="fa_local").concat({id:"fa_local",nome:"O Farol neste computador",valor:mal.length,estado:est,classe:"falha",quando:new Date().toISOString(),idade_h:0,cadencia_h:0.25,
      motivo:mal.length?mal.map(x=>x.nome+": "+x.motivo).join("; "):"guardar, ler, anexos e telas sem falha",faz:"Confere, neste navegador, se o Farol guarda e lê o que você escreve, abre os arquivos anexados, grava no Drive (quando ligado) e se alguma tela falhou.",
      efeito:"o que você escreve fica guardado e as telas abrem",resultado:mal.length?"há falha neste computador":"nenhuma falha",faixa:{regra:"verde sem nenhuma falha; alarme com qualquer uma"}});
    if(d.contagem&&!d._local){ d.contagem[est]=(d.contagem[est]||0)+1; } else if(d.contagem&&d._local!==est){ d.contagem[d._local]--; d.contagem[est]=(d.contagem[est]||0)+1; } d._local=est; return d; }
  window.nvLimpaLocal=async function(){ window.AMCFarolLocal.limpa(); await juntaLocal(SC); nvFecha(); desenha(); };
  function instrumentoHtml(x){ return `<div class="inst" id="nv-i-${x.id}" data-det="hist|${x.id}" title="clique para ver o histórico das leituras">${ehRelogio(x)?mostrador(x,120):`<div class="mx" style="font-size:26px;align-self:center;text-align:center">${n(x.valor)}<div class="faint" style="font:500 13px Saira Semi Condensed">${e(x.unidade||"")}</div></div>`}
      <div><h4>${e(x.nome)}</h4><span style="color:${COR[corDe(x)]};font-weight:600;font-size:13.5px">${EST[corDe(x)]}</span> <span class="faint" style="font-size:13px">· ${e(x.motivo)}</span>
      <dl><dt>O que faz</dt><dd>${e(x.faz)}</dd><dt>Acionado</dt><dd>${x.quando?dm(x.quando)+" · "+idade(x.idade_h):"sem registro"} (a cada ${n(x.cadencia_h)} h)</dd>
      <dt>Efeito</dt><dd>${e(x.efeito)}</dd><dt>Resultado</dt><dd><b>${n(x.valor)} ${e(x.unidade||"")}</b> — ${e(x.resultado)}</dd><dt>Faixa</dt><dd>${e(faixaTxt(x.faixa,x.unidade))}</dd>
      <dt>Tendência</dt><dd>${trilha(x.id)}</dd></dl>${cienteHtml(x)}</div></div>`; }
  /* 09/11/2026 (titular): o «ciente» da lição de cada alerta (o do Farol saiu com o aviso de prazo perto: R140, só falhas)
     (a lição é validada e entra no aprendizado permanente). Grava no Cérebro pelo fluxo ciente.yml; o navegador já reflete */
  function cienteHtml(x){
    if(x.licao){ const L=x.licao, ok=L.validada||cienteSala("aprendizado",[L.chave]);
      return `<div class="ciente-b licao"><div><b>Aprendizado deste alerta</b> — ${e(L.texto)}</div>${ok?`<span class="ciente-ok">validado${L.validada_em?" em "+e(String(L.validada_em).slice(0,16).replace("T"," ")):" (registrando)"}</span>`
        :`<button class="bt-ciente" onclick="event.stopPropagation();nvCienteLicao('${e(x.id)}',this)">Ciente — validar o aprendizado</button>${ajudaToken()}`}</div>`; }
    return ""; }
  // 14/11/2026 (R56, S18): o estado do token, o botão «trocar o token» e os passos para gerar um token novo
  function ajudaToken(){ return ` <span class="meta" style="display:block;margin-top:6px">${e(window.ghTokenInfo?ghTokenInfo():"")} · <a href="#" onclick="event.preventDefault();event.stopPropagation();ghTrocarToken()">trocar o token</a>
    <details onclick="event.stopPropagation()" style="display:inline"><summary style="display:inline;cursor:pointer;text-decoration:underline">como gerar o token</summary>
    <ol style="margin:6px 0 0 18px"><li>No GitHub: Settings → Developer settings → Personal access tokens → <b>Fine-grained tokens</b> → Generate new token.</li>
    <li>Repository access: só o repositório <b>Eldorado</b>.</li><li>Permissions → Repository → <b>Actions: Read and write</b>.</li>
    <li>Validade: a maior que o GitHub oferecer.</li><li>Copie o token (começa por <code>github_pat_</code>) e cole aqui; a página confere antes de guardar.</li>
    <li>Não use o token de administração do projeto: esta página guarda o token no navegador.</li></ol></details></span>`; }
  function cienteSala(tipo,lista){ try{ const C=JSON.parse(localStorage.getItem("eldorado_ciente_"+tipo)||"[]"); return lista.every(k=>C.includes(k)); }catch(e){ return false; } }
  function marcaCienteSala(tipo,lista){ try{ const k="eldorado_ciente_"+tipo, C=JSON.parse(localStorage.getItem(k)||"[]"); localStorage.setItem(k,JSON.stringify([...new Set([...C,...lista])].slice(-500))); }catch(e){} }
  window.nvCienteLicao=async function(id,bt){ const x=I(id); if(!x||!x.licao) return; bt.disabled=true; bt.textContent="registrando…";
    const r=await ghDispatch("ciente.yml",{tipo:"aprendizado",chave:x.licao.chave,texto:x.licao.texto});
    if(r&&r.ok){ marcaCienteSala("aprendizado",[x.licao.chave]); bt.outerHTML=`<span class="ciente-ok">validado — entra no aprendizado permanente</span>`; }
    else { bt.disabled=false; bt.textContent="Ciente — validar o aprendizado"; alert("O ciente não chegou ao sistema ("+((r&&r.motivo)||"sem resposta")+")."); } };
  const SIGN={estante:{ouro:"livro com recorrência comprovada: dá para prever a próxima edição com segurança",prata:"há histórico anterior, mas falta prova para prever com segurança",
      bronze:"só a edição atual: o livro ainda precisa de histórico",sem_livro:"oportunidade aberta ainda sem livro na Biblioteca"},
    origem:{agregador:"veio de um agregador de editais (pista; a prova é no site oficial)",interceptador:"veio da investigação do Interceptador",site_oficial:"lida direto no site oficial",
      espiao:"descoberta pelo Piloto Espião",querido_diario:"publicação no Querido Diário",pncp:"Portal Nacional de Contratações Públicas",revisao:"incluída pela revisão humana",diario_oficial:"diário oficial"}};
  function detalheItem(tipo,chave){ const D=SC.detalhes||{};
    if(tipo==="motor"||tipo==="maestro"){ const mo=(D.motores||[]).find(m=>m.id===chave||m.nome===chave), pl=(D.maestro||[]).find(m=>m.motor===chave||(mo&&m.motor===mo.id));
      return `<b>${e(mo?.nome||chave)}</b> <span class="faint">(${e(chave)})</span><br>${mo?`estado: <span class="luz ${mo.luz==="vermelho"?"vermelho":mo.luz==="verde"?"verde":mo.luz==="amarelo"?"amarelo":"cinza"}" style="width:9px;height:9px"></span> ${mo.luz==="vermelho"?"em falha":mo.luz==="verde"?"funcionando":"inativo"} · última leitura ${dm(mo.ultima_leitura)}<br>resultado do dia: ${e(mo.resultado||"—")}<br>`:""}
        ${pl?`plano do maestro hoje: cobertura <b>${e(pl.cobertura)}</b> · prioridade ${n(pl.prioridade)} · diagnóstico ${e(pl.diagnostico||"—")} · tentativas hoje ${n(pl.tentativas)} · coleta ${e(pl.coleta||"—")}${pl.abertura_proxima?` · ${n(pl.abertura_proxima)} livros com abertura próxima no índice`:""}`:"sem plano do maestro para hoje"}`; }
    if(tipo==="hist"){ const L=(SC.historico||[]).map(q=>({em:q.em,v:(q.v||{})[chave]})).filter(q=>typeof q.v==="number").slice(-12).reverse(), x=I(chave);
      return `<b>Histórico das leituras · ${e(x?.nome||chave)}</b><br>${L.length?L.map(q=>`${dm(q.em)} — <b>${n(q.v)}</b> ${e(x?.unidade||"")}`).join("<br>"):"<span class='faint'>as leituras se acumulam a cada passagem do maestro</span>"}`; }
    if(tipo==="missao"){ const m=(D.interceptador_missoes||[])[+chave]; return m?`<b>Missão de ${dm(m.em)}</b><br>alvo: ${e(m.alvo)}<br>modo: ${e(m.modo)}${m.resultado?`<br>resultado: ${e(m.resultado)}`:""}`:"—"; }
    if(tipo==="familia"){ const f=(D.espiao_familias||{})[chave]||{}; const tx=f.usos?Math.round(100*(f.achados||0)/f.usos):0;
      return `<b>Família de busca: ${e(chave.replace(/_/g," "))}</b><br>${n(f.usos)} voos · ${n(f.achados)} achados (${tx}% dos voos) · ${n(f.empresas)} empresas novas<br><span class="faint">o Espião usa mais as famílias que rendem mais (aprendizado por recompensa)</span>`; }
    if(tipo==="item"){ const v=(D.cartorio_itens||{})[chave]||{}; return `<b>${e(chave)}</b><br>faltavam ${n(v.faltavam)} · obtidos na fonte oficial ${n(v.obtidos)} · dispensados ${n(v.dispensados)} · eficiência <b>${Math.round(100*(v.eficiencia||0))}%</b><br><span class="faint">eficiência = obtidos ÷ itens que faltavam quando entraram no Cartório</span>`; }
    const mapa={passo:D.proximo_passo,etapa:D.por_etapa,estante:D.estantes,origem:D.por_origem,reproc:D.reprocessar}[tipo]||{}; const v=mapa[chave], tot=Object.values(mapa).reduce((s,q)=>s+(typeof q==="number"?q:0),0);
    const sig=(SIGN[tipo]||{})[chave]||{passo:"é o próximo passo que a esteira dará com estas oportunidades",etapa:"é a etapa da esteira em que estas oportunidades estão agora",reproc:"é o motivo pelo qual estes registros voltaram para ser relidos na fonte"}[tipo]||"";
    return `<b>${e(chave)}</b><br><b>${n(v)}</b> de ${n(tot)} (${tot?Math.round(100*v/tot):0}%)${sig?`<br><span class="faint">${e(sig)}</span>`:""}`; }
  function ligarDetalhes(H){ H.onclick=ev=>{ const el=ev.target.closest("[data-det]"); if(!el||!H.contains(el)||ev.target.closest("a,.fechar")) return;
      const prox=el.nextElementSibling; if(prox&&prox.classList.contains("det-caixa")){ prox.remove(); return; }
      H.querySelectorAll(".det-caixa").forEach(c=>c.remove()); const [tipo,...r]=el.dataset.det.split("|"); const c=document.createElement("div"); c.className="det-caixa"; c.innerHTML=detalheItem(tipo,r.join("|"));
      el.insertAdjacentElement("afterend",c); }; }
  window.nvVisao=function(origem){ const H=$("nv-holo"),V=$("nv-veu"); foco=null; document.querySelectorAll("#nv-rede g.cons.acesa").forEach(g=>g.classList.remove("acesa")); const ord=["vermelho","amarelo","operacao","cinza","verde"];
    H.innerHTML=`<div class="conteudo"><button class="fechar" onclick="nvFecha()">Fechar</button><div class="faint" style="font-size:13px">observatório</div><h3>Índice de saúde do sistema: ${n(SC.indice_saude)}</h3>
      <p style="color:#C9CFEA;margin:0;max-width:80ch">Cada instrumento conta 100 quando normal, 50 em atenção e 0 em alarme; o de operação conta como normal e o sem leitura fica fora. O índice é a média. Clique num instrumento para abrir a etapa dele.</p>
      ${ord.map(k=>{const L=(SC.instrumentos||[]).filter(x=>corDe(x)===k); return L.length?`<div class="bloco"><h4><span class="luz ${k}"></span>&nbsp; ${EST[k]} · ${L.length}</h4><div class="lista">${L.map(x=>`<div onclick="nvHolo('${(ETAPAS.find(t=>t.ids.includes(x.id))||{id:"regencia"}).id}',this,'${x.id}')" style="cursor:pointer"><span>${e(x.nome)}</span><b>${n(x.valor)} ${e(x.unidade||"")}</b></div>`).join("")}</div></div>`:"";}).join("")}</div>`;
    abrirJanela(H,V,origem,null); };
  window.nvHolo=function(etId,origem,instId){
    const et=ETAPAS.find(x=>x.id===etId); if(!et) return; const H=$("nv-holo"), V=$("nv-veu"); foco=etId; document.querySelectorAll("#nv-rede g.cons.acesa").forEach(g=>g.classList.remove("acesa")); acenderConstelacao(etId,true);
    const L=et.ids.map(I).filter(Boolean);
    const C=CONSTELACOES[et.id];
    H.innerHTML=`<div class="conteudo"><button class="fechar" onclick="nvFecha()">Fechar</button>${C?`<div class="cabeca-const">${desenhoConst(C)}<div><span class="faint" style="font-size:12.5px">constelação desta etapa</span><br><b>${e(C.nome)}</b><br><span style="color:#C9CFEA;font-size:13.5px">${e(C.rel)}</span></div></div>`:""}<div class="faint" style="font-size:13px">etapa ${ETAPAS.indexOf(et)+1} de ${ETAPAS.length} · ${EST[pior(L)]}</div>
      <h3>${e(et.nome)}</h3><p style="color:#C9CFEA;margin:0;max-width:80ch">${e(et.faz)}</p>${L.length?`<div class="grade">${L.map(instrumentoHtml).join("")}</div>`:""}${completo(et)}</div>`;
    abrirJanela(H,V,origem,instId); observarVivos(H);
  };
  function desenhoConst(C){ const w=96,h=64; return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">${C.a.map(([a,b])=>{const A=C.p[a],B=C.p[b];return `<line x1="${(4+A[0]*(w-8)).toFixed(1)}" y1="${(4+A[1]*(h-8)).toFixed(1)}" x2="${(4+B[0]*(w-8)).toFixed(1)}" y2="${(4+B[1]*(h-8)).toFixed(1)}" stroke="rgba(155,140,255,.75)" stroke-width="1.2"/>`;}).join("")}
      ${C.p.map(([x,y,m])=>`<circle cx="${(4+x*(w-8)).toFixed(1)}" cy="${(4+y*(h-8)).toFixed(1)}" r="${m===1?2.8:m===2?2.1:1.5}" fill="#EAF2FF"/>`).join("")}</svg>`; }
  function abrirJanela(H,V,origem,instId){ ligarDetalhes(H);
    clearTimeout(H._tFecha); clearTimeout(H._tPronta); H._sessao=(H._sessao||0)+1; const sessao=H._sessao;   // cancela o fechamento pendente
    H.style.transition="none"; H.style.transform="none"; H.style.display="block"; H.classList.remove("pronta");
    const w=H.offsetWidth, h=Math.min(H.offsetHeight, Math.round(innerHeight*.86));   // tamanho real, sem a transformação anterior
    const o=(origem&&origem.getBoundingClientRect)?origem.getBoundingClientRect():{left:innerWidth/2-40,top:innerHeight/2-20,width:80,height:40};
    H.style.transform=`translate(${o.left-innerWidth/2}px,${o.top-innerHeight/2}px) scale(${o.width/w},${o.height/h})`;
    V.classList.add("on"); void H.offsetWidth;
    H.style.transition=quieto?"none":"transform .55s cubic-bezier(.2,.85,.2,1)"; H.style.transform=`translate(${-w/2}px,${-h/2}px) scale(1,1)`;
    H.scrollTop=0; H.classList.add("pronta");
    requestAnimationFrame(()=>{ if(H._sessao===sessao&&!instId) H.scrollTop=0; });   // a janela de uma etapa abre sempre no começo
    H._tPronta=setTimeout(()=>{ if(H._sessao!==sessao) return; if(!instId) H.scrollTop=0; if(instId){const el=$("nv-i-"+instId); if(el){H.scrollTop=Math.max(0,el.offsetTop-90); el.style.borderColor="rgba(94,230,200,.7)";}} H.querySelector(".fechar").focus({preventScroll:true});},quieto?0:380);
    H._origem=origem;
  }
  window.nvFluxo=function(i,origem){ const f=(SC.fluxos||[])[i]; if(!f) return; const H=$("nv-holo"),V=$("nv-veu"); foco=null; document.querySelectorAll("#nv-rede g.cons.acesa").forEach(g=>g.classList.remove("acesa"));
    H.innerHTML=`<div class="conteudo"><button class="fechar" onclick="nvFecha()">Fechar</button><div class="faint" style="font-size:13px">sistema nervoso · fluxo automático</div>
      <h3>${e(f.nome)}</h3><div style="margin:8px 0 4px"><span class="luz ${luzFluxo(f)}"></span>&nbsp; última execução <b>${PT[f.conclusao||f.situacao]||e(f.situacao)}</b> · ${dm(f.quando)} · ${idade(f.idade_h)}${atrasoFluxo(f)}</div>
      <div class="grade" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr))">
        <div class="inst" style="grid-template-columns:1fr"><div><h4>Execução</h4><dl><dt>Situação</dt><dd>${e(PT[f.situacao]||f.situacao)}</dd><dt>Resultado</dt><dd>${e(PT[f.conclusao]||f.conclusao||"em andamento")}</dd>
          <dt>Duração</dt><dd>${f.duracao_min!=null?n(f.duracao_min)+" min":"—"}</dd><dt>Disparo</dt><dd>${e({schedule:"agenda automática",workflow_dispatch:"disparo manual ou por outro fluxo",push:"gravação no repositório"}[f.evento]||f.evento||"—")}</dd></dl>
          ${f.url?`<p style="margin:12px 0 0"><a href="${e(f.url)}" target="_blank" rel="noopener" style="color:var(--aurora)">Abrir a execução no GitHub</a></p>`:""}</div></div>
        <div class="inst" style="grid-template-columns:1fr"><div><h4>Últimas execuções</h4><div class="lista">${(f.ultimas||[]).map(u=>`<div><span><span class="luz ${luzFluxo(u)}" style="width:9px;height:9px;margin-right:8px"></span>${dm(u.quando)}</span><b>${e(PT[u.conclusao||u.situacao]||u.situacao)}</b></div>`).join("")||"<div><span>sem registro</span></div>"}</div></div></div>
      </div></div>`;
    abrirJanela(H,V,origem,null); };
  window.nvFecha=function(){ const H=$("nv-holo"),V=$("nv-veu"); if(H.style.display!=="block") return; const o=H._origem&&H._origem.getBoundingClientRect?H._origem.getBoundingClientRect():null;
    const r={width:H.offsetWidth,height:Math.min(H.offsetHeight,Math.round(innerHeight*.86))}; H.classList.remove("pronta");
    clearTimeout(H._tPronta); const sessao=H._sessao;
    if(o&&!quieto){ H.style.transform=`translate(${o.left-innerWidth/2}px,${o.top-innerHeight/2}px) scale(${o.width/r.width},${o.height/r.height})`;
      H._tFecha=setTimeout(()=>{ if(H._sessao===sessao) H.style.display="none"; },520); } else H.style.display="none";
    V.classList.remove("on"); foco=null; document.querySelectorAll("#nv-rede g.cons.acesa").forEach(g=>g.classList.remove("acesa")); };
  /* céu: estrelas de fundo e estrelas de dados (os motores); constelações ligam as etapas; o sinal viaja entre elas */
  const CONSTELACOES={
    regencia:{nome:"Lira",rel:"o instrumento do maestro",p:[[.50,.05,1],[.66,.14,3],[.42,.36,3],[.38,.62,3],[.60,.95,2],[.73,.70,3]],a:[[0,1],[0,2],[2,3],[3,4],[4,5],[5,2]]},
    coleta:{nome:"Virgem",rel:"a espiga: a colheita",p:[[.56,.95,1],[.62,.74,3],[.45,.55,2],[.40,.38,3],[.28,.22,2],[.70,.50,3],[.88,.44,3],[.25,.70,3],[.08,.88,3]],a:[[0,1],[1,2],[2,5],[5,6],[2,3],[3,4],[1,7],[7,8]]},
    repositorio:{nome:"Ursa Maior",rel:"a grande concha que guarda",p:[[.72,.14,1],[.74,.46,2],[.52,.54,2],[.49,.26,3],[.33,.18,2],[.19,.22,2],[.04,.38,2]],a:[[0,1],[1,2],[2,3],[3,0],[3,4],[4,5],[5,6]]},
    aprendizado:{nome:"Sagitário",rel:"o arqueiro: precisão",p:[[.40,.84,1],[.43,.56,2],[.20,.66,3],[.52,.34,3],[.66,.55,2],[.82,.44,2],[.84,.72,3],[.69,.78,2]],a:[[2,1],[1,3],[3,4],[4,1],[4,5],[5,6],[6,7],[7,4],[7,0],[0,1]]},
    biblioteca:{nome:"Ursa Menor",rel:"a Polar diz onde buscar",p:[[.04,.20,1],[.22,.26,3],[.38,.36,3],[.55,.44,3],[.80,.30,2],[.83,.58,3],[.60,.64,3]],a:[[0,1],[1,2],[2,3],[3,4],[4,5],[5,6],[6,3]]},
    certificacao:{nome:"Libra",rel:"a balança: certificar",p:[[.50,.08,2],[.20,.44,2],[.14,.88,3],[.76,.40,3],[.82,.82,3]],a:[[0,1],[0,3],[1,3],[1,2],[3,4]]},
    investigacao:{nome:"Órion",rel:"o caçador",p:[[.20,.12,1],[.75,.16,2],[.48,.02,3],[.38,.52,2],[.48,.50,2],[.58,.48,2],[.28,.92,2],[.80,.88,1]],a:[[0,2],[2,1],[0,3],[1,5],[3,4],[4,5],[3,6],[5,7]]},
    externa:{nome:"Cruzeiro do Sul",rel:"a orientação final",p:[[.50,.96,1],[.45,.04,2],[.86,.46,1],[.14,.40,3],[.62,.56,3]],a:[[1,0],[2,3]]},
    farol:{nome:"Carina",rel:"Canopo guia os navegadores",p:[[.04,.30,1],[.30,.48,3],[.50,.60,2],[.86,.78,1],[.70,.40,2],[.96,.46,3],[.56,.18,3]],a:[[0,1],[1,2],[2,3],[2,4],[4,5],[4,6]]}};
  function semente(s){let h=2166136261;for(const c of String(s)){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return ()=>{h^=h<<13;h^=h>>>17;h^=h<<5;return ((h>>>0)%10000)/10000;};}
  let FUNDO=[];
  function montarCeu(){ const P=$("nv-palco"), W=P.clientWidth, H=P.scrollHeight, rnd=semente("eldorado"); ESTRELAS=[];
    // o fundo: estrelas na TELA (fixas ao rolar), não no conteúdo
    FUNDO=[]; for(let i=0;i<300;i++) FUNDO.push({x:rnd(),y:rnd(),r:rnd()*1.1+.2,a:rnd()*.6+.15,tw:rnd()*6.28});
    const faixas=[...document.querySelectorAll("#v-neural .faixa")], top=P.getBoundingClientRect().top;
    const pl=P.getBoundingClientRect().left;
    NOS=faixas.map((f,k)=>{const r=f.getBoundingClientRect(), xs=[.18,.82]; return {x:r.left-pl+r.width*xs[k%2],xin:r.left-pl+r.width*xs[(k+1)%2],y:r.top-top+r.height/2,y0:r.top-top,y1:r.bottom-top,id:f.dataset.et};});
    const motores=(SC.detalhes?.motores||[]), nc=NOS.find(x=>x.id==="coleta"), cobre=nc?[nc.y0+10,nc.y1-10]:[0,H];
    motores.forEach(m=>{const g=semente(m.id); ESTRELAS.push({x:W*.04+g()*W*.92,y:cobre[0]+g()*(cobre[1]-cobre[0]),r:2.1,a:.95,tw:g()*6.28,dado:m});});
    // estrelas de ERRO: cada instrumento em alarme (vermelha cintilante) ou em atenção (âmbar) atrás da faixa da sua etapa
    ETAPAS.forEach(et=>{ const no=NOS.find(x=>x.id===et.id); if(!no) return; const erros=[];
      et.ids.map(I).filter(x=>x&&["vermelho","amarelo"].includes(efetivo(x))).forEach(x=>erros.push({nome:x.nome,motivo:x.motivo,nivel:x.estado}));
      (SC.fluxos||[]).filter(f=>f.conclusao==="failure"&&(/farol|painel/i.test(f.nome||"")?"farol":"regencia")===et.id).forEach(f=>erros.push({nome:"Fluxo com falha: "+f.nome,motivo:"última execução falhou",nivel:"vermelho"}));
      (SC.anunciadores||[]).filter(a=>a.id==="es_vigilancia_resumo"&&et.id==="biblioteca").forEach(a=>erros.push({nome:a.nome,motivo:a.motivo,nivel:a.nivel}));
      erros.forEach((er,k)=>{ const g=semente(et.id+":"+k+":"+er.nome); ESTRELAS.push({x:W*.05+g()*W*.9,y:no.y0+14+g()*(no.y1-no.y0-28),r:2.4,a:1,tw:g()*6.28,erro:er}); }); });
    NOS.forEach((no,k)=>{ const C=CONSTELACOES[no.id]; if(!C){no.cons=[];no.arestas=[];return;} const ah=no.y1-no.y0-34, aw=Math.min(W*.30,ah*1.9), x0=W*(k%2?.40:.36)-aw/2+W*.08;
      no.cons=C.p.map(([x,y,m])=>({x:x0+x*aw,y:no.y0+17+y*ah,m})); no.arestas=C.a; no.nome=C.nome; no.rel=C.rel; no.lx=x0; no.ly=no.y0+14; });
    redeSVG(W,H); }
  // a rede, presa ao conteúdo: as linhas entre as etapas (com o sinal correndo), as constelações e as estrelas de dado
  function redeSVG(W,H){ const sv=$("nv-rede"); if(!sv) return; sv.setAttribute("height",H); sv.style.height=H+"px"; sv.setAttribute("viewBox",`0 0 ${W} ${H}`);
    const f=v=>v.toFixed(1); let o=`<defs><radialGradient id="nvbr"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".18" stop-color="#EAF2FF"/><stop offset="1" stop-color="#EAF2FF" stop-opacity="0"/></radialGradient>
      <radialGradient id="nvvm"><stop offset="0" stop-color="#fff"/><stop offset=".2" stop-color="#FF3D4F"/><stop offset="1" stop-color="#FF3D4F" stop-opacity="0"/></radialGradient>
      <radialGradient id="nvam"><stop offset="0" stop-color="#fff"/><stop offset=".2" stop-color="#FFC266"/><stop offset="1" stop-color="#FFC266" stop-opacity="0"/></radialGradient>
      <radialGradient id="nvsn"><stop offset="0" stop-color="#5EE6C8" stop-opacity=".95"/><stop offset="1" stop-color="#5EE6C8" stop-opacity="0"/></radialGradient></defs>`;
    for(let i=0;i<NOS.length-1;i++){ const A=NOS[i],B=NOS[i+1], ay=A.y1+2, by=B.y0-2, c1=ay+(by-ay)*.95, c2=by-(by-ay)*.95, d=`M${f(A.x)},${f(ay)} C${f(A.x)},${f(c1)} ${f(B.x)},${f(c2)} ${f(B.x)},${f(by)}`;
      o+=`<path d="${d}" fill="none" stroke="rgba(130,180,240,.8)" stroke-width="2"/>`;
      for(const [px,py] of [[A.x,ay],[B.x,by]]) o+=`<circle cx="${f(px)}" cy="${f(py)}" r="3.6" fill="#EAF2FF"/><circle cx="${f(px)}" cy="${f(py)}" r="9" fill="none" stroke="rgba(94,230,200,.55)" stroke-width="1"/>`;
      if(!quieto) for(let k=0;k<3;k++) o+=`<circle r="9" fill="url(#nvsn)"><animateMotion dur="2.2s" begin="${(-(k/3+i*.11)*2.2).toFixed(2)}s" repeatCount="indefinite" path="${d}"/></circle>`; }
    for(const no of NOS){ if(!no.cons||!no.cons.length) continue; o+=`<g class="cons${foco===no.id||no.hover?" acesa":""}" data-et="${no.id}">`;
      (no.arestas||[]).forEach(([a,b])=>{const P1=no.cons[a],P2=no.cons[b]; if(P1&&P2) o+=`<line x1="${f(P1.x)}" y1="${f(P1.y)}" x2="${f(P2.x)}" y2="${f(P2.y)}"/>`;});
      no.cons.forEach(p=>{ const r=(p.m===1?3.4:p.m===2?2.5:1.8); o+=`<circle cx="${f(p.x)}" cy="${f(p.y)}" r="${(r*1.6).toFixed(1)}" fill="url(#nvbr)" style="fill:url(#nvbr)"/>`; }); o+=`</g>`; }
    for(const s of ESTRELAS){ if(s.erro&&s.erro.nivel==="amarelo") o+=`<circle class="ambar" cx="${f(s.x)}" cy="${f(s.y)}" r="11" fill="url(#nvam)"/>`;
      else if((s.erro&&s.erro.nivel==="vermelho")||(s.dado&&s.dado.luz==="vermelho")) o+=`<g class="vermelha"><circle cx="${f(s.x)}" cy="${f(s.y)}" r="18" fill="url(#nvvm)"/><path d="M${f(s.x-16)},${f(s.y)}H${f(s.x+16)}M${f(s.x)},${f(s.y-16)}V${f(s.y+16)}" stroke="rgba(255,120,130,.8)" stroke-width="1"/></g>`;
      else if(s.dado) o+=`<circle cx="${f(s.x)}" cy="${f(s.y)}" r="8" fill="${s.dado.luz==="verde"?COR.verde:s.dado.luz==="amarelo"?COR.amarelo:COR.cinza}" opacity="${s.dado.luz==="amarelo"?".9":".55"}"/><circle cx="${f(s.x)}" cy="${f(s.y)}" r="2.6" fill="#EAF2FF"/>`; }
    sv.innerHTML=o; }
  function acenderConstelacao(id,sim){ const g=document.querySelector(`#nv-rede g.cons[data-et="${id}"]`); if(g) g.classList.toggle("acesa",!!sim); }
  // ponteiros vivos: cada luz oscila em torno do valor (ruído suave de duas frequências), só nos mostradores visíveis
  const VIS_G=new Set(); const obsG=new IntersectionObserver(es=>es.forEach(en=>{ en.target.querySelectorAll(".vivo").forEach(g=>en.isIntersecting?VIS_G.add(g):VIS_G.delete(g)); }));
  function observarVivos(raiz){ raiz.querySelectorAll("svg").forEach(s=>{ if(s.querySelector(".vivo")) obsG.observe(s); }); }
  function vivos(t){ if(!ativa&&!$("nv-holo").classList.contains("pronta")) return; if(quieto) return;
    let k=0; VIS_G.forEach(g=>{ k++; if(!g.isConnected){ VIS_G.delete(g); return; }
      const c=+g.dataset.c, a=+g.dataset.a, amp=Math.min(5,4+(270-a)*0), fi=k*1.7;
      const d=amp*(Math.sin(t/430+fi)*.6+Math.sin(t/167+fi*2.3)*.3+Math.sin(t/1210+fi*.7)*.4);
      const lim=Math.max(-a,Math.min(270-a,d)); g.setAttribute("transform",`rotate(${lim.toFixed(2)} ${c} ${c})`); }); }
  const SPR={}; function sprite(nome,cor,r){ if(SPR[nome]) return SPR[nome]; const c=document.createElement("canvas"); c.width=c.height=r*2; const g=c.getContext("2d");
    const hg=g.createRadialGradient(r,r,0,r,r,r); hg.addColorStop(0,"rgba(255,255,255,.95)"); hg.addColorStop(.18,cor); hg.addColorStop(1,"rgba(0,0,0,0)"); g.fillStyle=hg; g.beginPath(); g.arc(r,r,r,0,6.28); g.fill(); return SPR[nome]=c; }
  let ultimoQuadro=0, pedido=0;
  function quadro(){ if(pedido&&window.cancelAnimationFrame) cancelAnimationFrame(pedido); pedido=requestAnimationFrame(desenharCeu); }   // R140: um laço só, por mais que a aba troque
  let ultimoFundo=0;
  function desenharCeu(t){ if(ativa&&t-ultimoQuadro<32){ quadro(); return; } ultimoQuadro=t;
    vivos(t); const cv=$("nv-ceu"); if(!cv||!ativa) return;
    if(t-ultimoFundo>=120||!ultimoFundo){ ultimoFundo=t;   // o fundo fixo: só o cintilar, sem acompanhar a rolagem
      const dpr=Math.min(1.5,devicePixelRatio||1), W=cv.clientWidth, Hh=cv.clientHeight;
      if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(Hh*dpr)){cv.width=Math.round(W*dpr);cv.height=Math.round(Hh*dpr);}
      const g=cv.getContext("2d"); g.setTransform(dpr,0,0,dpr,0,0); g.clearRect(0,0,W,Hh); g.fillStyle="#EAF2FF";
      /* 02/11/2026: os pontos fixos deram lugar ao céu do calendário (hoje, o do Farol) */ g.globalAlpha=1; }
    quadro(); }
  function interacoes(){ const P=$("nv-palco"), dica=$("nv-dica");
    document.querySelectorAll("#v-neural .faixa").forEach(f=>{ const no=()=>NOS.find(x=>x.id===f.dataset.et);
      // página estática (titular, 11/10): só a constelação da etapa acende com o mouse
      f.addEventListener("pointerenter",()=>{const k=no(); if(k){k.hover=true; acenderConstelacao(k.id,true);}});
      f.addEventListener("pointerleave",()=>{const k=no(); if(k){k.hover=false; acenderConstelacao(k.id,false);}}); });
    // números que sobem ao entrar na tela
    const io=new IntersectionObserver(es=>es.forEach(en=>{ if(!en.isIntersecting||quieto) return; en.target.querySelectorAll(".va").forEach(p=>{p.style.transition="none";p.style.strokeDashoffset=p.dataset.l; void p.getBoundingClientRect(); p.style.transition="stroke-dashoffset 1.3s cubic-bezier(.2,.8,.2,1)"; p.style.strokeDashoffset=p.dataset.o;}); io.unobserve(en.target); }),{threshold:.35});
    document.querySelectorAll("#v-neural .faixa").forEach(f=>io.observe(f));
    if(P._ligado) return; P._ligado=true;   // R140: a Sala é redesenhada a cada leitura; estes ouvintes são ligados uma vez só
    // estrela de dado: passar o mouse diz qual motor é; clicar abre a coleta
    P.addEventListener("pointermove",ev=>{ const sobreVidro=!!ev.target.closest(".vidro"); const pr=P.getBoundingClientRect(), x=ev.clientX-pr.left, y=ev.clientY-pr.top;
      // sinapse entre as faixas: o nó de saída ou de entrada diz de qual etapa para qual
      if(!sobreVidro){ for(let k=0;k<NOS.length-1;k++){ const A=NOS[k],Bn=NOS[k+1]; const pa=[A.x,A.y1+2], pb=[Bn.x,Bn.y0-2];
          if(Math.hypot(pa[0]-x,pa[1]-y)<14||Math.hypot(pb[0]-x,pb[1]-y)<14||(y>A.y1&&y<Bn.y0&&Math.abs(x-(A.x+(Bn.x-A.x)*((y-A.y1)/Math.max(1,Bn.y0-A.y1))))<40&&false)){
            const nA=(ETAPAS.find(t=>t.id===A.id)||{}).nome, nB=(ETAPAS.find(t=>t.id===Bn.id)||{}).nome;
            dica.style.display="block";dica.style.left=(ev.clientX+14)+"px";dica.style.top=(ev.clientY+12)+"px";
            dica.innerHTML=`<b>Sinapse</b><br>${e(nA)} → ${e(nB)}<br><span style="color:#8B93B8">clique para abrir ${e(nB)}</span>`; P.style.cursor="pointer"; P._estrela={sinapse:Bn.id}; return; } } }
      const s=ESTRELAS.find(q=>(q.dado||q.erro)&&Math.hypot(q.x-x,q.y-y)<12); if(s){dica.style.display="block";dica.style.left=(ev.clientX+14)+"px";dica.style.top=(ev.clientY+12)+"px";
        dica.innerHTML=s.dado?`<b>${e(s.dado.nome)}</b><br><span style="color:${s.dado.luz==="vermelho"?COR.vermelho:COR.verde}">${s.dado.luz==="vermelho"?"em falha":"funcionando"}</span> · ${e(s.dado.resultado||"")}`
          :`<b>${e(s.erro.nome)}</b><br><span style="color:${COR[s.erro.nivel]}">${EST[s.erro.nivel]}</span> · ${e(s.erro.motivo||"")}`; P.style.cursor="pointer"; P._estrela=s;}
      else {dica.style.display="none"; P.style.cursor=""; P._estrela=null;} });
    P.addEventListener("click",ev=>{ const s=P._estrela; if(!s||ev.target.closest(".vidro")) return; const o={getBoundingClientRect:()=>({left:ev.clientX-6,top:ev.clientY-6,width:12,height:12})};
      if(s.sinapse) return nvHolo(s.sinapse,o); if(s.dado) return nvHolo("coleta",o); if(s.erro){ const et=ETAPAS.find(t=>s.y>=(NOS.find(q=>q.id===t.id)||{}).y0&&s.y<=(NOS.find(q=>q.id===t.id)||{}).y1); return nvHolo(et?et.id:"regencia",o); } });
    const vis=new IntersectionObserver(es=>{ const v=es[0].isIntersecting&&!document.hidden; if(v&&!ativa){ativa=true;quadro();} else if(!v) ativa=false; });
    vis.observe($("nv-obs")); document.addEventListener("visibilitychange",()=>{ if(document.hidden) ativa=false; else if(!$("v-neural").classList.contains("oculto")){ativa=true;quadro();} });
    addEventListener("resize",()=>montarCeu());
    let espera=null; new ResizeObserver(()=>{ clearTimeout(espera); espera=setTimeout(()=>{ if(SC) montarCeu(); },150); }).observe($("nv-palco"));
  }
  function barraRolagem(){ document.documentElement.style.setProperty("--sbw",(innerWidth-document.documentElement.clientWidth)+"px"); }
  addEventListener("resize",barraRolagem);
  function desenha(){ barraRolagem(); const d=SC, c=d.contagem||{}, M=d.mimico||[];
    $("nv-indice").innerHTML=mostrador({nome:"Índice de saúde",valor:d.indice_saude,escala:[0,100],faixa:{normal:[80,null],alarme:[50,null]},estado:d.indice_saude>=80?"verde":d.indice_saude>=50?"amarelo":"vermelho"},150);
    $("nv-contagens").innerHTML=`<div class="faint" style="font-size:13px">índice de saúde do sistema</div>`+["verde","amarelo","vermelho","cinza"].map(k=>`<span style="color:${COR[k]}"><span class="luz ${k}"></span><b style="color:#EAF2FF">${c[k]||0}</b>&nbsp;${EST[k]}</span>`).join("");
    const etFl=f=>/farol|painel/i.test(f.nome||"")?"farol":"regencia";
    const etDe=id=>(ETAPAS.find(t=>t.ids.includes(id))||{}).id||"regencia";
    const jan=(d.instrumentos||[]).map(x=>({id:x.id,nome:x.nome,nivel:corDe(x),motivo:x.motivo,et:etDe(x.id)})).concat((d.anunciadores||[]).filter(a=>!(d.instrumentos||[]).some(x=>x.id===a.id)).map(a=>({id:a.id,nome:a.nome,nivel:a.nivel,motivo:a.motivo,anun:true,et:"regencia"})));
    const ord={vermelho:0,amarelo:1,operacao:2,cinza:3,verde:4}; jan.sort((a,b)=>ord[a.nivel]-ord[b.nivel]);
    /* 06/11/2026 (parecer): o mesmo universo da legenda do índice — os instrumentos; os anunciadores, à parte */
    { const ji=jan.filter(j=>!j.anun), ja=jan.filter(j=>j.anun), op=ji.filter(j=>j.nivel==="operacao").length;
      $("nv-alarmes-tit").textContent=`Painel de alarmes · ${ji.filter(j=>j.nivel!=="verde").length-op} de ${ji.length} instrumentos fora do verde`+(op?` · ${op} de operação`:"")+(ja.length?` · ${ja.length} anunciador(es) aceso(s)`:""); }
    $("nv-janelas").innerHTML=jan.map(j=>`<button class="jan ${j.nivel}" title="${e(j.motivo)}" onclick="${j.anun?`nvAlerta('${e(j.id)}',this)`:`nvHolo('${j.et}',this,'${e(j.id)}')`}"><span class="luz ${j.nivel==="verde"?"verde":j.nivel}"></span>${e(j.nome)}</button>`).join("");
    const TUBO={"Coleta":"coleta","Livros novos":"repositorio","Abertas":"repositorio","Livros vivos":"biblioteca","Esteira do Cartório":"certificacao","Fila do Interceptador":"investigacao","Verificação externa":"externa","Validadas no Farol":"farol","Entregues no Farol":"farol"};   /* R140: os nomes de hoje, sem a janela; antes não batiam e toda caixa abria a etapa do Farol */
    $("nv-tubo").innerHTML=M.map(m=>`<button onclick="nvHolo('${TUBO[String(m.etapa).replace(/ \(.*$/,"")]||"regencia"}',this)" title="abrir a etapa"><b>${n(m.valor)}</b><small>${e(m.etapa)}</small></button>`).join("");
    nvFonte(); nvMudou(d);
    $("nv-faixas").innerHTML=ETAPAS.map((et,k)=>{ const L=et.ids.map(I).filter(Boolean); const p=(d.fluxos||[]).some(f=>f.conclusao==="failure"&&etFl(f)===et.id)?pior([...L,{estado:"amarelo"}])
        :pior(L.length?L:[{estado:"cinza"}]);   /* 02/11/2026 (titular): a Verificação externa pelo estado dos seus instrumentos, como as demais (antes: amarela com qualquer livro na fila do Chrome, sem nenhum instrumento que mostrasse o motivo) */
      return `<div class="faixa vidro" data-et="${et.id}" tabindex="0" role="button" aria-label="Etapa ${k+1}: ${e(et.nome)}, ${EST[p]}" onclick="nvHolo('${et.id}',this)" onkeydown="if(event.key==='Enter')nvHolo('${et.id}',this)">
        <div class="etq cam" style="--d:.6"><span class="num">${String(k+1).padStart(2,"0")}</span><div><h3>${e(et.nome)}</h3><p>${e(et.faz)}</p>
          <span class="est" style="background:${COR[p]}22;color:${COR[p]}">${EST[p]}</span></div></div>
        <div class="medidas">${medidas(et)}${pulso(et)}</div>
        <div class="lista cam" style="--d:1">${estrelasMotores(et)}${resumo(et)}</div></div>`; }).join("");
    $("nv-token").innerHTML=ajudaToken();   // R56: o lugar fixo de ver e trocar o token
    $("nv-fluxos").innerHTML=(d.fluxos||[]).map((f,i)=>{const k=luzFluxo(f);
      return `<button class="fl" onclick="nvFluxo(${i},this)" title="abrir o detalhe do fluxo"><span class="luz ${k}"></span><span>${e(f.nome)}<br><small class="faint">${idade(f.idade_h)} · ${e(PT[f.conclusao||f.situacao]||f.situacao)}${atrasoFluxo(f)}</small></span></button>`;}).join("")||`<div class="fl">a leitura dos fluxos acontece na próxima passagem do maestro</div>`;
    $("nv-tempo").innerHTML=`<div class="lista"><h4>Linha do tempo · acionamentos</h4></div><div class="rol">`+(d.linha_do_tempo||[]).map(t=>{ /* 29/10/2026: o sistema publica {em, evento}; antes a página lia quando/nome/estado e desenhava linhas vazias */
      const q=t.quando||t.em, nm=t.nome||t.evento||"", es=t.estado||(/falh|erro|recus/i.test(nm)?"vermelho":"verde");
      return `<button class="ev" onclick="nvHolo('${(ETAPAS.find(x=>x.ids.includes(t.id))||{id:"regencia"}).id}',this,'${e(t.id||"")}')" title="abrir o detalhe"><b>${dm(q)}</b><span><span class="luz ${es}" style="width:9px;height:9px;margin-right:8px"></span>${e(nm)}${t.sub?` · <span class="faint">${e(t.sub)}</span>`:""}</span></button>`;}).join("")||`<div class="ev">nenhum acionamento registrado nas últimas horas</div>`+`</div>`;
    requestAnimationFrame(()=>{ montarCeu(); interacoes(); observarVivos($("nv-palco")); });
  }
  /* R53 (titular, 10/11/2026): a Sala é a medida PELA PRODUÇÃO — a página diz de onde veio, quando foi medida, a idade
     agora (atualizada a cada minuto) e o que mudou desde a medição anterior; sem a medição da produção, diz isso. */
  function nvFonte(){ const el=$("nv-leitura"); if(!el||!SC) return; const f=SC.fonte||{};
    if(f.origem!=="produção"){ el.innerHTML=`<b style="color:${COR.amarelo}">Aguardando a medição da produção</b> · ${e(f.motivo||"")}`; return; }
    const med=new Date(f.medido_em), idade=Math.max(0,Math.round((Date.now()-med.getTime())/60000));
    /* 11/11/2026 (reanálise): a produção avisa quando encerra a execução — religando (âmbar) até o prazo; depois, PARADA */
    if(f.religando_desde){ const r=new Date(f.religando_desde), ha=Math.max(0,Math.round((Date.now()-r.getTime())/60000)), esp=f.religando_espera_min||45,
        hr=r.toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"}), hmed=med.toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"});
      el.innerHTML= ha<=esp
        ? `<span class="luz amarelo" style="width:9px;height:9px;margin-right:6px"></span><b style="color:${COR.amarelo}">A produção está religando</b> desde ${hr} (${e(f.religando_motivo||"troca de ciclo")}) · há ${ha} min · a medição volta em cerca de 20 min · última medição da produção às ${hmed}`
        : `<span class="luz vermelho" style="width:9px;height:9px;margin-right:6px"></span><b style="color:${COR.vermelho}">A produção está PARADA há ${ha} min</b> (encerrou às ${hr}: ${e(f.religando_motivo||"troca de ciclo")}, e não voltou a medir) · religar em GitHub → Actions → Eldorado → Run workflow · última medição às ${hmed}`;
      return; }
    const k=idade<=30?"verde":idade<=60?"amarelo":"vermelho", hm=x=>x.toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"});
    el.innerHTML=`<span class="luz ${k}" style="width:9px;height:9px;margin-right:6px"></span><b style="color:#EAF2FF">Medida pela própria produção</b> às ${hm(med)}`
      +` (${dm(f.medido_em)}) · há ${idade} min${f.execucao?` · execução ${e(f.execucao)}`:""}${f.ciclo?` · ciclo ${e(f.ciclo)}`:""}`
      +` · nova medição a cada ${e(f.intervalo_min||15)} min (limite ${e(f.intervalo_max_min||15)} min)`
      +(k!=="verde"?` · <b style="color:${COR[k]}">medição atrasada: a produção não publicou nos últimos ${idade} min</b>`:""); }
  function nvMudou(d){ const el=$("nv-mudou"); if(!el) return; const m=d.mudancas; if(!m){ el.innerHTML=""; return; }
    const it=(l,c,s)=>(l||[]).slice(0,6).map(x=>`<span style="color:${COR[c]}">${s} ${e(x.nome)} <small class="faint">(${e(EST[x.antes]||x.antes)} → ${e(EST[x.agora]||x.agora)})</small></span>`).join(" · ");
    el.innerHTML=`<b>O que mudou</b>${m.desde?` desde ${dm(m.desde)}`:""}: ${e(m.resumo)}`
      +((m.melhoraram||[]).length?`<br>${it(m.melhoraram,"verde","▲")}`:"")+((m.pioraram||[]).length?`<br>${it(m.pioraram,"vermelho","▼")}`:""); }
  setInterval(()=>{ if(!document.hidden&&SC) nvFonte(); },60000);
  window.desenhaNeural=async function(){
    if(SC){ await juntaLocal(SC); desenha(); ativa=true; quadro(); return; }
    for(const u of ["dados/sala_controle.json?t="+Date.now(),"dados/sala_controle.json?v="+Date.now()]){
      try{ const r=await fetch(u,{cache:"no-store"}); if(r.ok){ SC=filtraCientes(await r.json()); await juntaLocal(SC); break; } }catch(err){} }
    if(!SC){ $("nv-leitura").textContent="A leitura da Sala não chegou; a página tenta de novo sozinha a cada minuto."; return; }
    desenha(); };
  // 14/10 (titular): dados em tempo real — a cada 1 minuto busca a leitura; se mudou, redesenha sem mexer na rolagem
  // nem fechar a janela aberta (o fluxo 37 refaz a leitura logo que qualquer fluxo de dados termina)
  setInterval(async()=>{
    if(!SC&&!document.hidden&&!$("v-neural").classList.contains("oculto")) return desenhaNeural();
    if(document.hidden||!SC||$("v-neural").classList.contains("oculto")||(document.getElementById("nv-holo")||{style:{}}).style.display==="block") return;   // janela aberta: espera fechar
    try{ const r=await fetch("dados/sala_controle.json?t="+Date.now(),{cache:"no-store"});
      if(!r.ok) return; const novo=await r.json(); if(!novo||novo.em===SC.em) return;
      await juntaLocal(novo); const y=window.scrollY; SC=filtraCientes(novo); desenha(); requestAnimationFrame(()=>window.scrollTo(0,y)); }catch(err){}
  },60000);
  // portal: a janela, o véu e a dica ficam no corpo da página — nenhum container do painel a recorta
  (function(){ const P=document.createElement("div"); P.id="nv-portal"; document.body.appendChild(P); ["nv-veu","nv-holo","nv-dica"].forEach(k=>{const el=$(k); if(el) P.appendChild(el);}); })();
  $("nv-veu").addEventListener("click",()=>nvFecha());
  document.addEventListener("keydown",ev=>{ if(ev.key==="Escape") nvFecha(); });
})();
