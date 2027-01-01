/* A BIBLIOTECA DO FAROL: O TEXTO DAS LEIS E OS TIPOS DE RECURSO (titular, 31/12/2026, 20h52, R121): «Faça as pesquisas e junte o banco de dados na
   biblioteca com toda a legislação aplicável», «Quero que as leis de destinação tributária e que impactem o farol sejam colocadas na biblioteca como
   repositório particular», «Todas as informações de cada tipo de recurso captado deve ter orientação e dados na biblioteca para alimentar o sistema».
   O índice vem em farol_gestao.json (acervo e recursos); o texto de uma lei é baixado só quando ela é aberta (dados/leis/<id>.json). A base legal escrita
   em qualquer ficha, fase ou incentivo abre a lei no artigo citado, por G.acervo.ligas, que o servidor monta. Nada aqui sai do navegador. */
(function(){
"use strict";
let X=null,CAM=null,camErro=false;
const TXT={},espera={},S={velhas:false,q:"",tudo:"",achados:null,lendo:false,ult:""};
const g=()=>X.G(),A=()=>g().acervo||{itens:[],temas:[],ligas:{}},lei=id=>A().itens.find(x=>x.id===id),esc=t=>X.esc(t),perto=t=>X.norm(t);
const SIT={"em vigor":["ok","em vigor"],revogada:["ur","revogada"]},sit=x=>{const s=SIT[x.situacao]||["al",x.situacao];return `<span class="fg-tag ${s[0]}">${esc(s[1])}</span>`;};
const rumo=(id,art)=>`#biblioteca/normas/${id}${art?`/${encodeURIComponent(art)}`:""}`;
/* a base legal: cada norma do acervo vira a ligação para o texto dela; a fonte oficial fica ao lado */
function base(t,url,rot){
  const L=(A().ligas||{})[t],f=X.web(url)?`<a class="ac-f" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${rot||"fonte"} ↗</a>`:"";
  if(!L)return X.web(url)?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(t)}</a>`:esc(t);
  let h="",p=0;for(const [a,b,id,art] of L){h+=esc(t.slice(p,a))+`<a href="${rumo(id,art)}" title="Ler o texto na Biblioteca">${esc(t.slice(a,b))}</a>`;p=b;}
  return h+esc(t.slice(p))+(f?" "+f:"");
}
/* ---------- a lista das leis, por assunto ---------- */
const linha=x=>`<div class="ac-li"><div><a href="${rumo(x.id)}"><b>${esc(x.nome)}</b></a> <span class="meta">${esc(x.norma)}</span><p>${esc(x.para_que)}</p></div><span class="fi-c">${x.situacao==="em vigor"?"":sit(x)}${x.mudou_em?`<span class="fg-tag al">mudou em ${X.br(x.mudou_em)}</span>`:""}</span></div>`;
function outras(){const tem=new Set(A().itens.map(x=>x.id));return (g().leis||[]).filter(x=>!tem.has(x.id));}
/* a norma já citada cujo texto ainda não foi lido na fonte oficial: fica à vista, com o endereço, até a leitura semanal trazê-la (R131) */
function espera_(acha,q){const l=(A().a_ler||[]).filter(x=>acha(`${x.norma} ${x.nome} ${x.para_que} lei norma`));return X.quadro("Citadas, com o texto ainda por ler",l.length,l.length?`<p class="meta">O sistema tenta ler toda semana. Até lá, confira na fonte antes de usar.</p>${l.map(x=>`<div class="ac-li"><div><b>${esc(x.nome)}</b> <span class="meta">${esc(x.norma)}</span><p>${esc(x.para_que)}</p>${x.onde?`<p class="meta">Onde achar: ${esc(x.onde)}.</p>`:""}</div>${x.url?X.elo(x.url,"Abrir na fonte"):""}</div>`).join("")}`:"",q);}
function lista(acha,q){
  const I=A().itens.filter(x=>acha(`${x.norma} ${x.nome} ${x.para_que} ${(x.chaves||[]).map(c=>c.para).join(" ")} lei norma`)),O=outras().filter(x=>acha(x.titulo));
  const n=A().itens.filter(x=>x.tem_texto).length,grupos=A().temas.map(t=>{const l=I.filter(x=>x.tema===t.id);return X.quadro(esc(t.nome),l.length,l.length?`<p class="meta">${esc(t.resumo)}</p>${l.map(linha).join("")}`:"",q||t.id==="destinacao");}).join("")+espera_(acha,q)+(q?X.quadro("Outras leis acompanhadas",O.length,O.map(x=>`<div class="ac-li"><div><b>${esc(x.titulo)}</b></div>${X.elo(x.link,"Ler a lei")}</div>`).join(""),1):"");
  if(q)return grupos;
  return `<section class="fg-cx ac-t"><p><b>${X.plural(n,"norma","normas")} com o texto guardado aqui</b>, lido na fonte oficial. Toda semana o sistema lê de novo e avisa o artigo que mudou.</p>
    <div class="ac-q"><input class="fg-busca" type="search" data-m="ac-tudo" value="${esc(S.tudo)}" placeholder="Procurar dentro do texto de todas as leis: prestação de contas, captação…" aria-label="Procurar dentro do texto de todas as leis">${X.bt("ac-tudo","Procurar",{},"forte")}</div>${achados()}</section>${grupos}`;
}
function achados(){
  if(S.lendo)return `<p class="meta" role="status">Lendo o texto das leis…</p>`;if(!S.achados)return "";const {q,l,de,n,falhou}=S.achados;
  return `<div role="status"><p><b>${X.plural(n,"artigo","artigos")}</b> com «${esc(q)}» em ${X.plural(de,"norma","normas")}${de>l.length?`; aqui, as ${l.length} com mais artigos`:""}.${falhou?` ${X.plural(falhou,"lei não abriu","leis não abriram")} agora.`:""}</p>${l.map(({x,arts})=>`<div class="ac-a"><b>${esc(x.nome)}</b> <span class="meta">${esc(x.norma)}</span>${arts.slice(0,4).map(([a,t])=>`<p><a href="${rumo(x.id,a)}">${a?`Artigo ${esc(a)}`:"Abertura"}</a> ${esc(t)}</p>`).join("")}${arts.length>4?`<p class="meta">e mais ${arts.length-4}</p>`:""}</div>`).join("")}</div>`;
}
const baixa=id=>TXT[id]?Promise.resolve(TXT[id]):espera[id]=espera[id]||X.pegar("leis/"+id).then(d=>TXT[id]=d.blocos).finally(()=>{delete espera[id];});
async function procura(t){
  const q=perto(t).trim(),w=q.split(/\s+/).filter(Boolean);S.tudo=t;if(q.length<3){S.achados=null;return X.desenha();}
  S.lendo=true;X.desenha();const fila=A().itens.filter(x=>x.tem_texto);let l=[],n=0,falhou=0;
  await Promise.all([0,1,2,3,4,5,6,7].map(async()=>{for(let x;x=fila.shift();){try{await baixa(x.id);}catch(e){falhou++;}}}));
  for(const x of A().itens){const b=TXT[x.id];if(!b)continue;const por=new Map();for(const y of b)if(y.length===2){const k=y[0];por.set(k,(por.get(k)||"")+" "+y[1]);}
    const arts=[];for(const [a,s] of por){const m=perto(s);if(!m.includes(q)&&!(w.length>1&&w.every(z=>m.includes(z))))continue;const i=Math.max(0,(m.indexOf(q)<0?m.indexOf(w[0]):m.indexOf(q))-70);arts.push([a,(i?"…":"")+s.slice(i,i+230).trim()+"…",m.includes(q)]);}
    if(arts.length)l.push({x,arts});}
  /* havendo a expressão inteira, só ela conta; as palavras soltas valem quando a expressão não aparece em lugar nenhum */
  if(l.some(y=>y.arts.some(z=>z[2])))l=l.map(y=>({x:y.x,arts:y.arts.filter(z=>z[2])})).filter(y=>y.arts.length);
  n=l.reduce((t,y)=>t+y.arts.length,0);l.sort((a,b)=>b.arts.length-a.arts.length);S.achados={q:t,l:l.slice(0,30),de:l.length,n,falhou};S.lendo=false;X.desenha();
}
/* ---------- uma lei: para que serve, os artigos que importam, onde o Farol usa e o texto ---------- */
function usos(id){
  const L=A().ligas||{},cita=o=>{let s=false;const a=y=>{if(s||!y)return;if(Array.isArray(y))return y.forEach(a);if(typeof y==="object")for(const [k,v] of Object.entries(y)){if((k==="base"||k==="norma")&&typeof v==="string"){if((L[v]||[]).some(z=>z[2]===id))s=true;}else a(v);}};a(o);return s;};
  const r=(g().recursos||[]).filter(x=>x.leis.some(l=>l.id===id)).map(x=>[`#biblioteca/recursos/${x.id}`,x.nome]),f=(g().inscricoes||[]).filter(cita).map(x=>[`#inscricoes/${x.id}`,x.nome]),i=(g().incentivos||[]).filter(cita).map(x=>["#biblioteca/incentivo",x.nome]);
  return [["Tipos de recurso",r],["Inscrições e cadastros",f],["Percentuais da calculadora",i]].filter(x=>x[1].length);
}
function uma(id,art){
  const x=lei(id);if(!x)return `<div class="fg-vazio">Esta lei não está no acervo. <a href="#biblioteca/normas">Ver todas</a></div>`;
  const U=usos(id),b=TXT[id];if(!b&&x.tem_texto&&!espera[id])baixa(id).then(()=>X.desenha()).catch(()=>{TXT[id]=[];X.desenha();});
  if(b)chega(id+"/"+(art||""),art);
  const mudou=new Set(x.mudou||[]),chave=new Map((x.chaves||[]).map(c=>[c.art,c.para]));
  const corpo=!x.tem_texto?`<p>O texto ainda não foi lido. Abra na fonte oficial.</p>`:!b?`<p class="meta" role="status">Abrindo o texto…</p>`:!b.length?`<p>O texto não abriu agora. Confira a internet ou use a fonte oficial.</p>`:texto(b,chave,mudou,art);
  const velhas=b?b.filter(y=>y.length===3).length:0;
  return `<section class="fg-cx ac-h"><p class="meta"><a href="#biblioteca/normas">Leis e normas</a></p><h2>${esc(x.nome)}</h2><p><b>${esc(x.norma)}</b> ${sit(x)}</p><p>${esc(x.para_que)}</p>${x.nota?`<div class="fg-nota azul">${esc(x.nota)}</div>`:""}${x.mudou_em?`<div class="fg-nota">A redação mudou na leitura de ${X.br(x.mudou_em)}: ${(x.mudou||[]).slice(0,12).map(a=>`<a href="${rumo(id,a)}">artigo ${esc(a)}</a>`).join(", ")}. Releia antes de usar.</div>`:""}
    <div class="fg-bts">${X.elo(x.url,"Abrir na fonte oficial","fg-bt forte")}</div><p class="meta">${x.lida_em?`Texto lido na fonte oficial em ${X.br(x.lida_em)}.`:""} ${x.parte?"A lei é grande: aqui ficam só os artigos do assunto.":""} Para citar em documento, confira na fonte.</p></section>
  ${chave.size?`<section class="fg-cx"><h2>Os artigos que importam</h2><div class="ac-c">${[...chave].map(([a,p])=>`<a href="${rumo(id,a)}"${a===art?' aria-current="true"':""}><b>Artigo ${esc(a)}</b><span>${esc(p)}</span></a>`).join("")}</div></section>`:""}
  ${U.length?`<section class="fg-cx"><h2>Onde o Farol usa</h2>${U.map(([n,l])=>`<p><b>${n}:</b> ${l.map(([h,t])=>`<a href="${h}">${esc(t)}</a>`).join("; ")}.</p>`).join("")}</section>`:""}
  <section class="fg-cx ac-x"><div class="ac-q"><h2>O texto</h2>${b&&b.length?`<input class="fg-busca" type="search" data-m="ac-q" value="${esc(S.q)}" placeholder="Procurar nesta lei" aria-label="Procurar nesta lei">`:""}${velhas?X.bt("ac-velhas",S.velhas?"Esconder a redação antiga":"Mostrar a redação antiga",{},"nu"):""}</div><div id="ac-texto">${corpo}</div></section>`;
}
function texto(b,chave,mudou,art){
  const q=perto(S.q).trim();let h="",atual=null;const por=[];
  for(const y of b){if(y[0]!==atual||!por.length){por.push({a:y[0],l:[]});atual=y[0];}por[por.length-1].l.push(y);}
  const vistos=new Set();let n=0;
  for(const p of por){const l=p.l.filter(y=>S.velhas||y.length===2);if(!l.length)continue;if(q&&!perto(l.map(y=>y[1]).join(" ")).includes(q))continue;n++;
    const id=p.a&&!vistos.has(p.a)?` id="ac-${esc(p.a)}"`:"";vistos.add(p.a);
    h+=`<div class="ac-p${chave.has(p.a)?" on":""}${p.a&&p.a===art?" aqui":""}"${id}>${chave.has(p.a)&&id?`<span class="fg-tag luz">${esc(chave.get(p.a))}</span>`:""}${mudou.has(p.a)&&id?`<span class="fg-tag al">mudou na última leitura</span>`:""}${l.map(y=>`<p${y.length===3?' class="velha"':""}>${y.length===3?'<span class="meta">redação antiga: </span>':""}${esc(y[1])}</p>`).join("")}</div>`;}
  return (q?`<p class="meta" role="status">${X.plural(n,"trecho","trechos")} com «${esc(S.q)}».</p>`:"")+(h||"<p>Nada nesta lei com essas palavras.</p>");
}
function leva(art){if(!art||typeof document==="undefined")return;const e=document.getElementById("ac-"+art);if(e)e.scrollIntoView({block:"start",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"});}
/* uma lei ou um tipo aberto por dentro começa no alto dele, ou no artigo citado; ao Voltar, a página fica onde estava */
function chega(k,art){if(S.ult===k)return;const antes=S.ult;S.ult=k;if(art||antes)setTimeout(()=>art?leva(art):topo(),80);}
function topo(){const e=typeof document!=="undefined"&&document.querySelector(".bb>.ac-h,.bb>.ac-t,.bb>.ac-g");if(!e)return;const y=e.getBoundingClientRect().top;if(y<90||y>innerHeight*.7)e.scrollIntoView({block:"start"});}
if(typeof document!=="undefined")document.addEventListener("click",e=>{const a=e.target.closest&&e.target.closest('#fg-mesa a[href^="#biblioteca/normas/"]');if(!a)return;S.ult="-";if(a.getAttribute("href")===location.hash)leva(decodeURIComponent(location.hash.split("/")[3]||""));},true);
/* ---------- os tipos de recurso ---------- */
const ul=(l,c)=>l&&l.length?`<ul${c?` class="${c}"`:""}>${l.map(t=>`<li>${esc(t)}</li>`).join("")}</ul>`:"",pc=x=>x.percentual_efetivo_2027==null?esc(x.sem_percentual||"não confirmado"):`${String(x.percentual_efetivo_2027).replace(".",",")}%`;
const recurso=id=>(g().recursos||[]).find(x=>x.id===id),doTipo=ficha=>(g().recursos||[]).filter(r=>r.fichas.includes(ficha)),doRegime=r=>(g().recursos||[]).filter(x=>x.regimes.includes(r));
const buscaR=x=>`${x.nome} ${x.resumo} ${x.de_onde_vem} ${x.quem_pode} ${x.passos.join(" ")} ${x.pode_pagar.join(" ")} ${x.nao_pode.join(" ")} ${x.contas} ${x.cuidado.join(" ")}`;
function recursos(acha){
  const l=(g().recursos||[]).filter(x=>acha(buscaR(x)));
  return l.length?`<div class="fi-g ac-g">${l.map(x=>`<a class="fi" href="#biblioteca/recursos/${x.id}"><b>${esc(x.nome)}</b><span>${esc(x.resumo)}</span><span class="meta">${[X.plural(x.leis.length,"lei","leis"),x.fichas.length?X.plural(x.fichas.length,"inscrição","inscrições"):""].filter(Boolean).join(" · ")}</span></a>`).join("")}</div>`:"";
}
function umRecurso(id){
  const x=recurso(id);if(!x)return `<div class="fg-vazio">Este tipo não existe mais. <a href="#biblioteca/recursos">Ver todos</a></div>`;
  const I=x.incentivos.map(i=>(g().incentivos||[]).find(y=>y.id===i)).filter(Boolean),F=x.fichas.map(i=>(g().inscricoes||[]).find(y=>y.id===i)).filter(Boolean),R=x.regimes.map(i=>((g().fases||{}).regimes||[]).find(y=>y.id===i)).filter(Boolean);
  if(x.modalidades.length&&!CAM&&!camErro&&!espera.cam)espera.cam=X.pegar("oscs_caminhos").then(d=>{CAM=d.modalidades||[];}).catch(()=>{camErro=true;}).finally(()=>{delete espera.cam;X.desenha();});
  const M=CAM?x.modalidades.map(i=>CAM.find(y=>y.id===i)).filter(Boolean):[],cx=(t,c)=>c?`<section class="fg-cx"><h2>${t}</h2>${c}</section>`:"";
  return `<section class="fg-cx ac-h"><p class="meta"><a href="#biblioteca/recursos">Tipos de recurso</a></p><h2>${esc(x.nome)}</h2><p>${esc(x.resumo)}</p>
    <div class="bb-t"><b>De onde vem</b><p>${esc(x.de_onde_vem)}</p></div><div class="bb-t"><b>Quem pode</b><p>${esc(x.quem_pode)}</p></div><div class="bb-t"><b>Quando</b><p>${esc(x.quando)}</p></div></section>
  ${cx("Como se capta",`<ol>${x.passos.map(p=>`<li>${esc(p)}</li>`).join("")}</ol>`)}
  ${cx("O que o dinheiro paga",x.pode_pagar.length||x.nao_pode.length?`${x.pode_pagar.length?`<h3>Pode</h3>${ul(x.pode_pagar,"ac-sim")}`:""}${x.nao_pode.length?`<h3>Não pode</h3>${ul(x.nao_pode,"ac-nao")}`:""}`:"")}
  ${cx("Prestação de contas",`<p>${esc(x.contas)}</p>`)}
  ${cx("Cuidados",ul(x.cuidado))}
  ${cx("Quanto quem doa abate em 2027",I.length?`${I.map(y=>`<div class="bb-t"><b>${pc(y)}</b><div><p>${esc(y.nome)}</p><span class="meta">${esc(y.limite)}</span></div></div>`).join("")}<div class="fg-bts"><a class="fg-bt" href="#captacao/leis">Fazer a conta na calculadora</a></div>`:"")}
  ${cx("As leis deste dinheiro",`<div class="ac-c">${x.leis.map(l=>{const y=lei(l.id);return y?`<a href="${rumo(l.id,l.art)}"><b>${esc(y.norma)}${l.art?`, artigo ${esc(l.art)}`:""}</b><span>${esc(l.diz)}</span></a>`:"";}).join("")}</div>`)}
  ${cx("Inscrições e cadastros no Farol",F.length?`<div class="fg-lista">${F.map(f=>`<div class="ac-li"><div><a href="#inscricoes/${f.id}"><b>${esc(f.nome)}</b></a><p>${esc(f.para_que)}</p></div><span class="fi-c">${X.conf(f.conferencia,f.falta)}</span></div>`).join("")}</div>`:"")}
  ${cx("Por qual caminho o dinheiro chega",M.length?M.map(m=>X.dobra(esc(m.nome),esc(m.orgao),"",`<p>${esc(m.como_o_dinheiro_sai)}</p><p><b>Escolha:</b> ${esc(m.selecao)}. ${esc(m.selecao_detalhe||"")}</p>${m.periodicidade?`<p><b>Época:</b> ${esc(m.periodicidade)}</p>`:""}${(m.exigencias||[]).length?`<h3>O que se exige</h3>${ul(m.exigencias)}`:""}${(m.como_captar||[]).length?`<h3>Como captar</h3>${ul(m.como_captar)}`:""}${m.prestacao_contas?`<p><b>Contas:</b> ${esc(m.prestacao_contas)}</p>`:""}${(m.nao_confirmado||[]).length?`<p class="meta"><b>Não confirmado:</b> ${m.nao_confirmado.map(esc).join("; ")}.</p>`:""}`)).join(""):x.modalidades.length&&!camErro?`<p class="meta">Abrindo os caminhos…</p>`:"")}
  ${cx("A lei em cada fase",R.length?`<p>${R.map(r=>`<button type="button" class="fg-bt" data-a="ac-regime" data-v="${r.id}">${esc(r.nome)}</button>`).join(" ")}</p>`:"")}`;
}
/* ---------- as entradas ---------- */
const partes={lista,recursos};
function normas(acha,q,b,c){if(!q&&!b)chega("leis");if(q||!b)return lista(acha,q);return uma(b,c);}
function tipos(acha,q,b){if(!q)chega("tipo/"+(b||""));return q?recursos(acha):b?umRecurso(b):`<p class="meta" style="margin:0 0 12px">De onde vem cada dinheiro, quem pode, como se capta, o que paga e como se presta contas.</p>${recursos(acha)}`;}
const ACAO={"ac-velhas":()=>{S.velhas=!S.velhas;X.desenha();},"ac-tudo":()=>{const i=document.querySelector('[data-m="ac-tudo"]');procura(i?i.value:"");}};
window.FarolAcervo={liga:x=>{X=x;},base,normas,tipos,leva,doTipo,doRegime,recurso,lei,partes,ACAO,quantas:()=>A().itens.length,busca:v=>{S.q=v;},tudo:v=>{S.tudo=v;},S,texto};
})();
