/* OS MOTORES NA BÚSSOLA (R159, titular, 02/01/2027): «Use este design mesmo para os motores. Requalifique as cores apenas».
   Os dados: dados/bussola_motores.json (a lista) e dados/bussola/<motor>.json (os detalhes, só quando o motor é aberto), de
   eldorado/base/painel/bussola_motores.py, onde está a regra de quem achou primeiro. O fogo, o fósforo, o livro em 3D e os mostradores
   são os do painel (iconeMotor, iconesAcao, fichaOportunidade, m3dJanela). */
(function(){
"use strict";
const E=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])), N=n=>Number(n||0).toLocaleString("pt-BR");
const br=d=>d?d.slice(0,10).split("-").reverse().join("/"):"—", dm=d=>br(d).slice(0,5), pc=(a,b)=>b?Math.round(100*a/b):0, url=u=>/^https?:/.test(u||"")?E(u):"", cap=s=>s?s[0].toUpperCase()+s.slice(1):"";
const local=iso=>{ if(!iso||iso.length<11) return iso||""; const t=new Date(iso); return isNaN(t)?iso:new Date(t.getTime()-3*3600e3).toISOString(); }, hr=iso=>local(iso).slice(11,16);   // a hora de Brasília
const rot=x=>x[1]==="cinza"&&x[6]?`saiu ${x[6]===1?"1 vez":x[6]+" vezes"} e não leu nenhuma fonte`:ROT[x[1]];   // cinza que saiu: não dizer «não executado»
const plural=s=>String(s||"").replace(/(\d+) ([^·:,.]*?\(\w+\)[^·:,.]*)/g,(a,n,x)=>n+" "+x.replace(/\((\w+)\)/g,+n===1?"":"$1"));
const MES=["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"], SE=["dom","seg","ter","qua","qui","sex","sáb"];
const ROT={cinza:"não executado",amarelo:"funcionou, sem oportunidade",verde:"achou, sem edital conhecido",azul:"achou, com edital conhecido",vermelho:"falha, inoperante",futuro:"ainda não chegou"};
const FLUXO=[["ap","#1F5FD0","aproveitados"],["ve","#1E9A55","em verificação"],["ja","#14B8D4","já conhecidos"],["de","#EF8A17","descarte"],["ru","#D0342C","ruído"]];
const ST={verde:"Funcionando",amarelo:"Atenção",vermelho:"Falha",cinza:"Sem leitura"}, FX={excelente:"excelente",bom:"bom",atencao:"atenção",critico:"crítico",formacao:"em formação"};
const P={mel:'<path d="M4 17l5-5 4 3 7-8M15 7h5v5"/>',fer:'<path d="M14.5 6.5a4 4 0 0 1 5-1.5l-2.7 2.7 1.5 1.5L21 6.5a4 4 0 0 1-5.500 5L8 19a2 2 0 0 1-3-3l7.500-7.500a4 4 0 0 1 2-2z"/>',fal:'<path d="M12 4 21 19H3zM12 10v4M12 16.700v.1"/>',fecha:'<path d="M6 6l12 12M18 6 6 18"/>',ant:'<path d="M6 15l6-6 6 6"/>',pro:'<path d="M6 9l6 6 6-6"/>'};
const FM={verde:'<circle cx="6" cy="6" r="5"/>',amarelo:'<path d="M6 .8 11.600 11H.4z"/>',vermelho:'<rect x="1" y="1" width="10" height="10" rx="1.500"/>',cinza:'<circle cx="6" cy="6" r="4" fill="none" stroke="currentColor" stroke-width="2"/>'};
const svg=k=>`<svg viewBox="0 0 24 24" aria-hidden="true">${P[k]}</svg>`, $=i=>document.getElementById(i);
let F=null, B=null, pedido=null, mes=0, sel="", DET={}, ordem="", sit="", ultimoHtml="", lido=0, volta=null;

const M=id=>((B||{}).motores||[]).find(m=>m.id===id);
const luz=m=>{ const S=F.statusMotor({id:m.id,dias:[],ultima_leitura:m.ult}); return ST[S&&S.luz]?S.luz:ST[m.luz]?m.luz:"cinza"; };
const curto=m=>m.n.replace(/^Piloto - /,"Piloto ").split(" — "), nr=m=>m.piloto?"IA":String(m.r||"").padStart(2,"0");
const st=m=>{ const l=luz(m); return `<span class="bmo-st ${l}"><svg viewBox="0 0 12 12" fill="currentColor" aria-hidden="true">${FM[l]}</svg>${ST[l]}</span>`; };
const fogo=m=>`${F.iconeMotor(m.id,F.mtAtivo(m.id))}${F.iconesAcao(m.id,m.n)}`;
const ic=(k,m,r,n,f)=>`<button class="bmo-ic" data-bmo="${k}" aria-label="${E(r)}" title="${E(r)}">${svg(k)}<em class="${n?f||"":"z"}">${n}</em></button>`;

/* o mês à mostra: o de hoje ou o anterior (os que o sistema publica) */
const mesDe=(h,recuo)=>{ const d=new Date(+h.slice(0,4),+h.slice(5,7)-1+recuo,1); return {a:d.getFullYear(),m:d.getMonth(),n:new Date(d.getFullYear(),d.getMonth()+1,0).getDate(),id:`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}`,sem:d.getDay()}; };
const temAntes=(ms,h,recuo)=>{ const k=mesDe(h,recuo-1).id; return ms.some(m=>m.dias.some(x=>x[0].startsWith(k)&&x[1]!=="cinza")); };   // R40: só volta se há registro do mês anterior, em qualquer mês do ano
const oMes=()=>mesDe((B||{}).hoje||new Date().toISOString().slice(0,10),mes);
const nomeMes=()=>{ const q=oMes(); return `<div class="bmo-mes"><button data-bmo="mes" data-v="-1" ${temAntes(B.motores,B.hoje,mes)?"":"disabled"} aria-label="Mês anterior">‹</button><b>${MES[q.m]} de ${q.a}</b><button data-bmo="mes" data-v="1" ${mes>=0?"disabled":""} aria-label="Mês seguinte">›</button></div>`; };
/* um dia: [data, cor, achadas, quem achou primeiro, quantas já conhecidas, falhas, execuções] */
function dia(m,x){ const [d,cor,n,quem,ja]=x, w=new Date(d+"T12:00:00").getDay();
  const t=`${SE[w]} ${dm(d)}: ${rot(x)}${n?`, ${n} ${n===1?"oportunidade":"oportunidades"}`:""}${ja?`; ${ja} já ${ja===1?"conhecida":"conhecidas"} (primeiro: ${quem})`:""}`;
  return `<button class="bmo-d bq-${cor}${d===B.hoje?" hj":""}" data-bmo="dia" data-d="${d}" title="${E(t)}" aria-label="${E(t)}" ${cor==="futuro"?"disabled":""}><small>${+d.slice(8)}</small><b>${n||(cor==="vermelho"?"×":"")}</b>${ja?"<em></em>":""}</button>`; }
const doMes=m=>{ const q=oMes(), R=Object.fromEntries(m.dias.map(x=>[x[0],x])); return Array.from({length:q.n},(_,i)=>{ const k=`${q.id}-${String(i+1).padStart(2,"0")}`; return R[k]||[k,k>B.hoje?"futuro":"cinza",0,"",0,0,0]; }); };
const dias=m=>{ const L=doMes(m).map(x=>dia(m,x)); return `<div class="bmo-dias" role="group" aria-label="Dias de ${MES[oMes().m]}"><div>${L.slice(0,15).join("")}</div><div>${L.slice(15).join("")}</div></div>`; };

/* o rio: cada braço termina na linha do seu número; a grossura é a parte dos achados */
function rio(m,H){ const T=m.f.uni, p=FLUXO.map(x=>[...x,m.f[x[0]]||0]), h=H/5, e=H*.82, mx=Math.max(1,...p.map(x=>x[3])); let y=(H-e)/2, o="";
  if(!T) o=`<path d="M0 ${H/2}H200" stroke="#B9C4D6" stroke-width="2" stroke-dasharray="5 6"/>`;
  else p.forEach((x,i)=>{ if(!x[3]) return; const a=e*x[3]/T, f=Math.min(h-3,Math.max(2.5,(h-3)*Math.sqrt(x[3]/mx))), c=h*i+h/2;
    o+=`<path fill="${x[1]}" d="M0 ${y}H30C100 ${y} 90 ${c-f/2} 165 ${c-f/2}H200V${c+f/2}H165C90 ${c+f/2} 100 ${y+a} 30 ${y+a}H0z"><title>${x[2]}: ${x[3]}</title></path>`; y+=a; });
  return `<div class="bmo-rio"><div><b>${N(T)}</b><small>${m.id==="piloto-interceptador"?"livros trabalhados":"achados"}</small></div><svg viewBox="0 0 200 ${H}" preserveAspectRatio="none" style="height:${H}px" role="img" aria-label="${p.map(x=>x[2]+" "+x[3]).join(", ")}">${o}</svg><ul>${p.map(x=>`<li class="${x[3]?"":"z"}" style="height:${h}px"><b>${N(x[3])}</b>${x[2]}</li>`).join("")}</ul></div>`; }
const nota=m=>`<div class="bmo-nota">${m.nota==null?"—":Math.round(m.nota)}<small>nota, ${FX[m.fx]||"sem medida"}</small></div>`;

/* a lista, nos grupos da organização dos motores (R50) */
const ruim=m=>(m.f.de||0)+(m.f.ru||0);
function filtra(){ const q=(($("mt-busca")||{}).value||"").toLowerCase(); let L=B.motores.filter(m=>(!q||(m.n+" "+m.fam).toLowerCase().includes(q))&&(!sit||(sit==="fal"?m.nfal[0]>0:luz(m)===sit)));
  if(ordem) L=[...L].sort((a,b)=>ordem==="ap"?b.f.ap-a.f.ap:ordem==="ru"?ruim(b)-ruim(a):(a.nota??1e9)-(b.nota??1e9)); return L; }
const linha=m=>`<div class="mt-item bmo-li${sel===m.id?" sel":""}" data-id="${E(m.id)}" data-cfg-clique="1"><div class="bmo-fg">${fogo(m)}</div>
  <div><button class="bmo-n" data-bmo="abre"><span>${nr(m)}</span> ${E(curto(m)[0])}</button><div class="bmo-l2">${st(m)}<small>${m.ult?dm(local(m.ult))+" "+hr(m.ult):"nunca leu"}</small></div></div>
  ${dias(m)}${rio(m,86)}${nota(m)}<div class="bmo-ics">${ic("mel",m,`Melhorias aplicadas: ${m.mel}`,m.mel)}${ic("fer",m,`Ferramentas e fontes: ${m.fon} fontes`,m.fon)}${ic("fal",m,`Falhas: ${m.nfal[0]} fontes falhando agora`,m.nfal[0],"f")}</div></div>`;
const opc=(v,t,a)=>`<option value="${v}" ${a===v?"selected":""}>${t}</option>`;
function grupos(){ const G=[]; filtra().forEach(m=>{ const g=ordem?"":m.piloto?"Pilotos":m.fam||"Outros"; let x=G.find(z=>z[0]===g); if(!x) G.push(x=[g,[]]); x[1].push(m); }); return G; }   // a ordem da tela, também para «próximo motor»
function html(){ const n=l=>B.motores.filter(m=>l==="fal"?m.nfal[0]>0:luz(m)===l).length, G=grupos();
  return `<div class="bmo"><div class="bmo-pc">${nomeMes()}<select data-bmo-sel="sit" aria-label="Situação">${opc("",`Todas as situações (${B.motores.length})`,sit)}${Object.keys(ST).map(k=>opc(k,`${ST[k]} (${n(k)})`,sit)).join("")}${opc("fal",`Com fonte falhando agora (${n("fal")})`,sit)}</select>
    <select data-bmo-sel="ordem" aria-label="Ordem">${opc("","Pela ordem dos motores",ordem)}${opc("ap","Mais aproveitados",ordem)}${opc("ru","Mais ruído e descarte",ordem)}${opc("no","Menor nota primeiro",ordem)}</select></div>
    <div class="bmo-leg"><div><b>Cor do dia</b>${["cinza","amarelo","verde","azul","vermelho"].map(k=>`<span><i class="bq-${k}"></i>${ROT[k]}</span>`).join("")}<span><i style="background:#14D0EE;border-radius:50%;box-shadow:0 0 0 1px #0A7F94"></i>outro motor achou antes</span></div>
    <div><b>Destino</b>${FLUXO.map(x=>`<span><i style="background:${x[1]}"></i>${x[2]}</span>`).join("")}</div></div>
    ${G.map(([g,ms])=>`${g?`<h3 class="bmo-gr">${E(g)} (${ms.length})</h3>`:""}${ms.map(linha).join("")}`).join("")||'<p class="bmo-va">Nenhum motor neste filtro.</p>'}</div>`; }

function pinta(){ const a=$("mt-lista"); if(!a||!F) return; let h;
  if(!B){ h='<p class="bmo-va">Carregando os motores…</p>'; carrega(); } else if(B.erro||!B.motores.length){ h=`<p class="bmo-va">A lista dos motores não saiu nesta publicação${B.erro?": "+E(B.erro):"."}</p>`; } else h=html();
  if(h===ultimoHtml&&a.firstElementChild) return;                              // nada mudou: a tela, o foco e a rolagem ficam como estão
  const f=document.activeElement, guarda=f&&a.contains(f)?[f.closest("[data-id]")?.dataset.id,f.dataset.bmo,f.dataset.d,f.dataset.v]:null;
  ultimoHtml=h; a.innerHTML=h;
  if(guarda&&guarda[0]){ const q=[...a.querySelectorAll(`[data-id="${CSS.escape(guarda[0])}"] [data-bmo]`)].find(x=>x.dataset.bmo===guarda[1]&&x.dataset.d===guarda[2]); if(q) q.focus({preventScroll:true}); } else if(guarda&&guarda[1]==="mes") focaMes(a.querySelector(".bmo-mes"),guarda[3]); }
const focaMes=(onde,v)=>{ if(!onde) return; const q=onde.querySelector(`[data-v="${v}"]:not(:disabled)`)||onde.querySelector("button:not(:disabled)"); if(q) q.focus({preventScroll:true}); };   // o botão pode ter ficado desativado: vai ao outro
function carrega(){ if(pedido) return pedido; pedido=fetch("dados/bussola_motores.json?v="+Date.now()).then(r=>{ if(!r.ok) throw new Error("HTTP "+r.status); return r.json(); })
  .then(j=>{ const novo=!B||j.gerado_em!==B.gerado_em; B=j; lido=Date.now(); if(novo) DET={}; pinta(); if(window.pintarSelos) pintarSelos(); }).catch(e=>{ if(!B){ const a=$("mt-lista"); if(a){ ultimoHtml=""; a.innerHTML='<p class="bmo-va">A lista dos motores não carregou agora. <button class="bmo-bt" data-bmo="recarrega">Tentar de novo</button></p>'; } } }).finally(()=>{ pedido=null; }); return pedido; }
const detalhe=async id=>DET[id]||(DET[id]=await fetch(`dados/bussola/${encodeURIComponent(id.replace(/[^A-Za-z0-9_.-]/g,"_"))}.json?v=${encodeURIComponent(B.gerado_em||"")}`).then(r=>{ if(!r.ok) throw new Error("HTTP "+r.status); return r.json(); }));

/* uma oportunidade: a cor do destino, o nome (abre o livro), a situação, quem achou primeiro e o edital */
const op=(id,o)=>`<div class="bmo-op"><i class="c-${o.c}" title="${E((FLUXO.find(x=>x[0]===o.c)||[])[2])}"></i><button class="t" data-bmo="${o.f?"livro":"pagina"}" data-l="${E(id)}">${E(o.t)}</button>${url(o.l)?`<a href="${url(o.l)}" target="_blank" rel="noopener noreferrer">${o.e?"edital oficial ↗":"publicação ↗"}</a>`:"<span></span>"}
  <div>${E(o.s)}${o.e?"":" · edital ainda não conhecido"}</div>${o.q?`<div class="q">${o.q[0]==="a Biblioteca"?`Já estava na Biblioteca desde ${br(o.q[1])}`:`Achada primeiro por ${E(o.q[0])}, em ${br(o.q[1])}`}</div>`:o.k>1?`<div>Este motor achou primeiro; ${o.k-1===1?"mais um motor trouxe":`mais ${o.k-1} motores trouxeram`} depois</div>`:""}</div>`;

/* ── as janelas ── */
function janela(id,classe){ let v=$(id); if(!v){ v=document.createElement("div"); v.id=id; v.className="bmo-v "+classe; v.hidden=true; v.innerHTML='<div class="bmo-j" role="dialog" aria-modal="true" tabindex="-1"></div>'; document.body.append(v); v.addEventListener("click",e=>{ if(e.target===v) fecha(id); }); } return v; }
function mostraJ(id,h,rotulo){ const v=$(id), j=v.firstElementChild; if(v.hidden){ v._volta=document.activeElement; v.hidden=false; document.documentElement.classList.add("bmo-aberta"); } j.innerHTML=h; j.setAttribute("aria-label",rotulo); j.focus({preventScroll:true}); }
function fecha(id){ const v=$(id); if(!v||v.hidden) return; v.hidden=true; if(id==="bmo-det"){ sel=""; document.querySelectorAll(".bmo-li.sel").forEach(l=>l.classList.remove("sel")); }
  if(![...document.querySelectorAll(".bmo-v")].some(x=>!x.hidden)) document.documentElement.classList.remove("bmo-aberta"); const q=v._volta&&v._volta.isConnected?v._volta:document.querySelector(`.bmo-li[data-id="${CSS.escape(v.dataset.id||"")}"] .bmo-n`); if(q) q.focus({preventScroll:true}); }
const fechar='<button class="bmo-ic" data-bmo="fecha" aria-label="Fechar" title="Fechar">'+svg("fecha")+"</button>";

async function abreDia(id,d){ const m=M(id); janela("bmo-dia","dia"); const x=m.dias.find(z=>z[0]===d)||[d,"cinza",0,"",0,0,0], w=new Date(d+"T12:00:00").getDay();
  const cab=`<div class="bmo-cab"><div><h2>${SE[w]}, ${+d.slice(8)} de ${MES[+d.slice(5,7)-1]}</h2><p>${nr(m)} ${E(curto(m)[0])}: ${rot(x)}${x[2]?`, ${x[2]} ${x[2]===1?"oportunidade":"oportunidades"}`:""}</p></div><div class="ac">${fechar}</div></div>`;
  mostraJ("bmo-dia",cab+'<div class="bmo-rola"><p>Carregando…</p></div>',"Oportunidades do dia"); $("bmo-dia").dataset.id=id; $("bmo-dia").dataset.d=d; let c;
  try{ const D=await detalhe(id), L=(D.dias||{})[d]||[], S=L.filter(l=>D.op[l]&&!D.op[l].r), R=L.filter(l=>D.op[l]&&D.op[l].r), pes={ap:0,ve:1,ja:2,de:3};
    $("bmo-dia")._D=D;   /* r: o resultado é ruído, mesmo quando a cor é ciano porque outro motor achou antes: não conta no dia */
    S.sort((a,b)=>(D.op[b].e-D.op[a].e)||(pes[D.op[a].c]-pes[D.op[b].c]));
    c=(S.length?S.map(l=>op(l,D.op[l])).join(""):`<p>${{cinza:x[6]?"O motor saiu neste dia, mas nenhuma fonte foi lida.":"O motor não foi executado neste dia.",vermelho:"Nenhuma leitura deste dia deu certo. O motivo está nas Falhas do motor.",amarelo:"O motor funcionou e não havia oportunidade nova."}[x[1]]||"Nenhuma oportunidade neste dia."}</p>`)+(R.length?`<h4 style="margin:16px 0 4px">Ruído do dia, que não conta (${R.length})</h4>${R.map(l=>op(l,D.op[l])).join("")}`:"")+(x[5]?`<p class="bmo-nt">${x[5]===1?"Uma execução falhou":x[5]+" execuções falharam"} neste dia.</p>`:"");
  }catch(e){ c=`<p>As oportunidades deste dia não carregaram agora. <button class="bmo-bt" data-bmo="dia" data-d="${d}">Tentar de novo</button></p>`; }
  const v=$("bmo-dia"); if(!v.hidden&&v.dataset.id===id&&v.dataset.d===d) v.querySelector(".bmo-rola").innerHTML=c; }

const barra=(r,n,mx,c)=>`<div class="bmo-br"><span>${E(r)}</span><i class="${c}" style="width:${Math.max(2,100*n/mx)}%"></i><b>${N(n)}</b></div>`;
const S={
res:(m,D)=>`<p>${E(cap(D.desc))}</p><p>${st(m)} Última leitura: ${m.ult?`${br(local(m.ult))} às ${hr(m.ult)}`:"nenhuma"}. ${E(cap(plural((D.res||"").replace(/ · \d+ fonte\(s\) exigem coleta local.*/,""))))}</p>${D.diag&&luz(m)!=="verde"?`<p class="bmo-ind">${E(D.diag)}</p>`:""}
  <div class="bmo-kv d2"><div><b>${N(D.m3.hl)}</b>leituras hoje</div><div><b>${N(D.m3.ha)}</b>achados em 24 horas</div><div><b>${E((D.hora||[]).join(", ")||"—")}</b>horas de saída</div><div><b>${E(D.uf==="BR"?"Brasil":D.uf||"—")}</b>território</div></div>${D.porque?`<p class="bmo-nt" style="margin-top:8px">${E(D.porque)}</p>`:""}
  ${D.obs.length?`<h4>Observações</h4>${D.obs.map(o=>`<p class="bmo-ind">${E(cap(plural(o)))}</p>`).join("")}`:""}${D.agr.length?`<h4>Sites reunidos a este motor</h4><p>${D.agr.map(E).join(", ")}</p>`:""}
  <p class="bmo-nt" style="margin-top:8px">${E(m.g)}. ${url(D.url)?`<a href="${url(D.url)}" target="_blank" rel="noopener noreferrer">Abrir a página da fonte ↗</a>`:""}</p>${(D.abates||{}).n?`<p class="bmo-nt">Achados registrados pelo piloto, com as repetições: ${N(D.abates.n)}.</p>`:""}
  <button class="bmo-bt" data-bmo="config">Configuração completa</button><button class="bmo-bt" data-bmo="m3d">Mostradores em 3D</button>`,
des:(m,D)=>{ const f=m.f, k=D.motivos||{}, mx=Math.max(1,...[...(k.ru||[]),...(k.de||[])].map(x=>x[1])); return `<div class="bmo-kv">${FLUXO.map(x=>`<div style="border-left:5px solid ${x[1]}"><b>${N(f[x[0]])}</b>${x[2]}</div>`).join("")}<div><b>${N(f.uni)}</b>no total</div></div>
  <p class="bmo-nt" style="margin-top:8px">${N(D.reg)} registros, com as repetições. Já conhecidos: outro motor achou antes, ou o livro já existia na Biblioteca.</p>${(k.ru||[]).length?`<h4>Ruído: nunca foi oportunidade</h4>${k.ru.map(x=>barra(cap(x[0]),x[1],mx,"c-ru")).join("")}`:""}${(k.de||[]).length?`<h4>Descarte: saiu na conferência</h4>${k.de.map(x=>barra(cap(x[0]),x[1],mx,"c-de")).join("")}`:""}
  ${D.barrados.length?`<h4>Barrados na entrada, antes de virar livro (30 dias)</h4>${D.barrados.map(x=>`<div class="bmo-br"><span>${E(cap(x[0]))}</span><span></span><b>${N(x[1])}</b></div>`).join("")}`:""}`; },
num:(m,D)=>{ const r=D.rend, x=D.m3, W=B.pesos||{}, mx=Math.max(1,...D.serie.map(s=>s[1]+s[2])); return `<p class="bmo-nt">Últimos 30 dias</p><div class="bmo-kv"><div><b>${N(r.execucoes_30d)}</b>execuções</div><div><b>${N(x.exec)}</b>fontes lidas</div><div><b>${N(x.falhas)}</b>falhas (${pc(x.falhas,x.exec)}%)</div><div><b>${N(x.ach)}</b>registros</div><div><b>${N(x.acc)}</b>aceitos (${pc(x.acc,x.ach)}%)</div><div><b>${N(x.livros)}</b>livros novos</div><div><b>${N(x.estrelas)}</b>com estrela</div><div><b>${N(r.com_estrela)}</b>com estrela, na história</div></div>
  ${m.nota==null?"":`<h4>A nota ${Math.round(m.nota)}, parte por parte</h4>${[["precisao","Acerto dos livros"],["rendimento","Quantidade aproveitada"],["local","Qualidade do lugar"],["saude","Funcionamento"]].map(k=>`<div class="bmo-br"><span>${k[1]}</span><span style="background:#E6ECF5;border-radius:5px"><i style="width:${Math.min(100,100*(D.comp[k[0]]||0)/(W[k[0]]||1))}%;background:var(--az)"></i></span><b>${N(D.comp[k[0]])}/${W[k[0]]||"—"}</b></div>`).join("")}<p class="bmo-nt">${Math.round(100*(D.prec||0))}% de acerto: ${N(D.ac[0])} certos e ${N(D.ac[1])} errados, entre os livros que este motor foi o primeiro a registrar.</p>`}
  ${D.serie.length?`<h4>Oito semanas: certos e errados</h4><div class="bmo-sem">${D.serie.map(s=>`<div title="${dm(s[0])}: ${s[1]} certos, ${s[2]} errados"><i class="c-de" style="height:${52*s[2]/mx}px"></i><i class="c-ap" style="height:${52*s[1]/mx}px"></i>${dm(s[0])}</div>`).join("")}</div>`:""}`; },
cal:(m)=>{ const q=oMes(); return `${nomeMes()}<div class="bmo-cal" style="margin-top:8px">${SE.map(x=>`<span>${x}</span>`).join("")}${"<span></span>".repeat(q.sem)}${doMes(m).map(x=>dia(m,x)).join("")}</div><p class="bmo-nt" style="margin-top:8px">O número é o de oportunidades achadas no dia. Clique no dia para ver cada uma. O ponto ciano avisa que outro motor achou antes.</p>`; },
ach:(m,D)=>`${D.recentes.length?`<p class="bmo-nt">As ${D.recentes.length} mais recentes de ${N(m.f.uni)}. Clique no nome para abrir o livro.</p>${D.recentes.map(l=>op(l,{...D.op[l],s:`${D.op[l].s}, vista em ${br(D.op[l].em)}`})).join("")}`:"<p>Nenhuma oportunidade reconhecida nesta fonte até agora.</p>"}${/estaduais-go-gov$/.test(m.id)?F.orgaosEstaduaisHtml():""}`,
mel:(m,D)=>{ const a=D.lic.filter(x=>x.d), s=D.lic.filter(x=>!x.d); return `${D.afazer.length?`<h4 style="margin-top:0">A fazer (${D.afazer.length})</h4>${D.afazer.map(x=>`<p class="bmo-ind">${x[0]?`<b>${Math.round(100*x[0])}% dos erros.</b> `:""}${E(plural(x[1]))}</p>`).join("")}`:""}<h4>Aplicadas (${a.length})</h4>${a.length?`<ol class="bmo-lin">${a.map(x=>`<li><b>${br(x.d)}${x.q?", "+E(x.q):""}</b>${E(x.t)}</li>`).join("")}</ol>`:"<p>Nenhuma melhoria com data registrada.</p>"}${s.length?`<details><summary>Lições sem data (${s.length})</summary><ul>${s.map(x=>`<li>${E(x.t)}</li>`).join("")}</ul></details>`:""}`; },
fer:(m,D)=>{ const f=D.fer; if(!f.esc.length&&!f.nf) return "<p>Este é um piloto: trabalha com inteligência artificial e busca aberta, sem lista própria de fontes.</p>"; return `${f.esc.length?`<h4 style="margin-top:0">Como ele abre um site, do mais simples ao mais completo</h4><div class="bmo-esc">${f.esc.map((x,i)=>`<span style="width:${58+i*7}%">${E(x)}</span>`).join("")}</div>`:""}<h4>Onde ele procura: ${N(f.nf)} fontes, ${N(f.ok)} respondendo</h4>${f.fon.map(x=>barra(cap(x[0]),x[1],f.fon[0][1],"c-ve")).join("")}
  ${f.sabe.length?`<h4>O que ele sabe fazer</h4><div class="bmo-kv">${f.sabe.map(x=>`<div><b>${N(x[1])}</b>${E(x[0])}</div>`).join("")}</div>`:""}${f.tambem.length?`<p class="bmo-nt" style="margin-top:8px">Também ${f.tambem.map(E).join(", ")}.</p>`:""}${f.rotas.length?`<details><summary>Ver as fontes (${N(f.rotas.length)})</summary><ul>${f.rotas.map(x=>`<li>${/^https?:[^{]*$/.test(x[1]||"")?`<a href="${url(x[1])}" target="_blank" rel="noopener noreferrer">${E(x[0]||x[1])}</a>`:E(x[0])}</li>`).join("")}</ul></details>`:""}`; },
fal:(m,D)=>{ const a=D.fal.filter(f=>f.agora&&f.g!=="local"), l=D.fal.filter(f=>f.agora&&f.g==="local"), r=D.fal.filter(f=>!f.agora), c=f=>`<div class="bmo-fl ${f.agora&&f.g!=="local"?"g":""}"><b>${E(f.n)}</b><p>${E(f.q)}. Falhou em ${N(f.x)} de ${N(f.l)} leituras; última tentativa ${f.u?`${br(local(f.u+":00Z"))} às ${hr(f.u+":00Z")}`:"sem registro"}.</p>${f.agora?`<p><b>O que fazer:</b> ${E(f.f)}</p>`:""}${f.t?`<details><summary>Registro técnico</summary>${E(f.t)}</details>`:""}</div>`;
  return `<div class="bmo-kv"><div><b>${m.nfal[0]}</b>falhando agora</div><div><b>${m.nfal[1]}</b>só no computador local</div><div><b>${m.nfal[2]}</b>já falharam e voltaram</div></div><h4>Falhando agora</h4>${a.length?a.map(c).join(""):'<p class="bmo-bom">Nenhuma fonte falhando por defeito.</p>'}${l.length?`<details><summary>Só no computador local (${m.nfal[1]}): informação</summary>${l.map(c).join("")}</details>`:""}${r.length?`<details><summary>Falharam e voltaram (${m.nfal[2]})</summary>${r.map(c).join("")}</details>`:""}${D.aposentados.length?`<details><summary>Endereços aposentados (${D.aposentados.length})</summary><ul>${D.aposentados.map(x=>`<li>${E(x)}</li>`).join("")}</ul></details>`:""}`; }};
const AB=[["res","Resumo"],["des","Destino dos achados"],["num","Desempenho"],["cal","Calendário"],["ach","Oportunidades"],["mel","Melhorias"],["fer","Ferramentas"],["fal","Falhas"]];
async function abre(id,aba,botao){ const m=M(id); if(!m) return; sel=id; document.querySelectorAll(".bmo-li").forEach(l=>l.classList.toggle("sel",l.dataset.id===id)); janela("bmo-det","det"); $("bmo-det").dataset.id=id;
  const c=curto(m), cab=`<div class="bmo-cab"><div class="fg">${fogo(m)}</div><div><h2>${nr(m)} ${E(c[0])}</h2><p>${E(c.slice(1).join(" — ")||m.g)}</p></div><div class="ac"><button class="bmo-ic" data-bmo="ir" data-v="-1" aria-label="Motor anterior" title="Motor anterior">${svg("ant")}</button><button class="bmo-ic" data-bmo="ir" data-v="1" aria-label="Próximo motor" title="Próximo motor">${svg("pro")}</button>${fechar}</div></div>`;
  const capa=`<div class="bmo-capa"><div>${nomeMes()}${dias(m)}</div>${rio(m,118)}</div>`, pos=$("bmo-det").hidden?0:($("bmo-det").querySelector(".bmo-rola")||{}).scrollTop||0;
  if(!DET[id]) mostraJ("bmo-det",cab+`<div class="bmo-rola">${capa}<p class="bmo-va">Carregando os detalhes…</p></div>`,"Detalhes do motor");
  let corpo; try{ const D=await detalhe(id); $("bmo-det")._D=D; corpo=`<div class="bmo-pan">${AB.map(([k,t])=>`<div id="bmo-${k}" tabindex="-1" class="${aba===k?"foco":""}"><h3>${t}</h3>${S[k](m,D)}</div>`).join("")}</div>`; }
  catch(e){ corpo='<p class="bmo-va">Os detalhes deste motor não carregaram agora. <button class="bmo-bt" data-bmo="abre">Tentar de novo</button></p>'; }
  if(sel!==id) return; mostraJ("bmo-det",cab+`<div class="bmo-rola">${capa}${corpo}</div>`,`Detalhes do motor ${c[0]}`);
  const R=$("bmo-det").querySelector(".bmo-rola"); if(aba===null){ R.scrollTop=pos; focaMes($("bmo-det").querySelector((botao.cal?"#bmo-cal":".bmo-capa")+" .bmo-mes"),botao.v); } else if(aba){ const x=$("bmo-"+aba); if(x) x.scrollIntoView({block:"nearest"}); } }

/* ── os cliques ── */
document.addEventListener("click",e=>{ const b=e.target.closest("[data-bmo]"), L=e.target.closest(".bmo-li,.bmo-v"); if(!b&&!(L&&L.matches(".bmo-li"))) return;
  const id=(L||{dataset:{}}).dataset.id||sel, k=b?b.dataset.bmo:"";
  if(!b){ if(!e.target.closest("button,a,summary,select,input")) abre(id); return; }
  if(k==="abre") abre(id); else if(["mel","fer","fal"].includes(k)) abre(id,k); else if(k==="dia") abreDia(id,b.dataset.d); else if(k==="fecha") fecha(b.closest(".bmo-v").id); else if(k==="recarrega"){ b.disabled=true; carrega(); }
  else if(k==="mes"){ mes=Math.min(0,mes+ +b.dataset.v); pinta(); if(b.closest("#bmo-det")) abre(id,null,{v:b.dataset.v,cal:!!b.closest("#bmo-cal")}); }
  else if(k==="ir"){ const L=grupos().flatMap(g=>g[1]), i=L.findIndex(m=>m.id===sel); if(L.length) abre(L[(i+ +b.dataset.v+L.length)%L.length].id); }
  else if(k==="config"){ if(window.abreConfigMotor) abreConfigMotor(id); } else if(k==="m3d"){ const pt=(window._PONT||{}).motores||{}; m3dJanela(pt[id]?id:{"piloto-aberto":"espiao","piloto-interceptador":"interceptador"}[id]||id); }
  else if(k==="livro"||k==="pagina"){ const o=((L&&L._D)||DET[id]||{op:{}}).op[b.dataset.l];   /* os dados são os da janela à mostra, mesmo se saiu publicação nova */ if(!o) return; if(k==="livro") F.fichaOportunidade({id:b.dataset.l,titulo:o.t,url:o.l,url_fonte:o.l,prazo_fim:o.p||null}); else if(url(o.l)) window.open(o.l,"_blank","noopener,noreferrer"); } });
document.addEventListener("change",e=>{ const k=e.target.dataset&&e.target.dataset.bmoSel; if(k==="sit") sit=e.target.value; else if(k==="ordem") ordem=e.target.value; else return; pinta(); const s=document.querySelector(`[data-bmo-sel="${k}"]`); if(s) s.focus(); });
document.addEventListener("keydown",e=>{ const v=["bmo-dia","bmo-det"].map($).find(x=>x&&!x.hidden); if(!v) return; const livro=window.LivroPopup&&LivroPopup._state&&LivroPopup._state.phase!=="hidden", mod=$("modal"); if(livro||(mod&&mod.open)) return;   // o livro e a caixa de aviso ficam por cima: fecham primeiro
  if(e.key==="Escape"){ fecha(v.id); return; } if(e.key!=="Tab") return;
  const L=[...v.querySelectorAll("button:not(:disabled),a[href],summary,select")].filter(x=>x.offsetParent), a=document.activeElement; if(!L.length) return;
  if(e.shiftKey&&(a===L[0]||!v.contains(a)||a===v.firstElementChild)){ e.preventDefault(); L[L.length-1].focus(); } else if(!e.shiftKey&&(a===L[L.length-1]||!v.contains(a))){ e.preventDefault(); L[0].focus(); } },true);
/* o fogo e o fósforo dos detalhes mudam de estado junto com a lista */
const refaz=()=>{ const v=$("bmo-det"); if(v&&!v.hidden&&M(v.dataset.id)){ const f=v.querySelector(".bmo-cab .fg"); if(f) f.innerHTML=fogo(M(v.dataset.id)); } };
setInterval(()=>{ const s=$("v-bussola"); if(B&&s&&!s.classList.contains("oculto")&&!document.hidden&&Date.now()-lido>8*60e3) carrega(); },60e3);      // a publicação é a cada 15 minutos
window.BussolaMotores={desenha:f=>{ F=f||F; const s=$("v-bussola"); if(!B&&s&&s.classList.contains("oculto")) return; pinta(); refaz(); },abre,abreDia,gerado:()=>(B||{}).erro?null:(B||{}).gerado_em};
document.addEventListener("amc-vista",e=>{ if(e.detail==="bussola") BussolaMotores.desenha(); });
})();
