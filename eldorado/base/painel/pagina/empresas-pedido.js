/* R117 (titular, 31/12/2026): o Ranking de empresas voltou para o Farol, na parte Empresas e Entidades, e o pedido vira processo na mesma página.
   AS EMPRESAS DE GOIÁS E O PEDIDO DE DESTINAÇÃO DE RECURSOS (titular, 25/12/2026, 9h10, R84: «As empresas do Farol devem ser transferidas para
   o Eldorado. Apenas o eldorado faz monitoramento de empresas e tendo a possibilidade de criar um pedido de destinação de recursos, apenas a partir dai
   gera um processo o Farol em que a empresa terá um pedido em andamento»).
   No Ranking de empresas entram duas listas: as empresas de Goiás para visitar, que eram do Farol, e os pedidos. Cada empresa, de qualquer lista, tem o botão
   Pedir recursos. O pedido fica SÓ neste navegador: vai para a fila amc_farol_pedidos, que o Farol lê na hora e transforma em processo. Nada é enviado
   à empresa, ao repositório ou a outro site. */
(function(){
"use strict";
const $=id=>document.getElementById(id),esc=t=>String(t==null?"":t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
const web=u=>/^https?:\/\//i.test(String(u||"")),so=t=>String(t||"").replace(/\D/g,""),norm=t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const le=(k,v)=>{try{return JSON.parse(localStorage.getItem(k)||"null")||v;}catch(e){return v;}},br=d=>/^\d{4}-\d\d-\d\d/.test(d||"")?`${d.slice(8,10)}/${d.slice(5,7)}/${d.slice(0,4)}`:"";
const plural=(n,a,b)=>`${n.toLocaleString("pt-BR")} ${n===1?a:b}`,hoje=()=>{const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`;};
const FILA="amc_farol_pedidos",FIM=["encerrada","nao_selecionada","dispensada"];
const FASE={novo:"pedido criado",em_preparacao:"a entregar",submetida:"entregue, à espera da resposta",selecionada:"a empresa vai apoiar",em_execucao:"em execução",prestacao_de_contas:"prestando contas",encerrada:"concluído",nao_selecionada:"não desta vez"};
/* de onde pode sair o dinheiro: o nome aparece no pedido e na fase dele, no Farol */
const CAMINHOS=[["patrocinio","patrocínio, com dinheiro da empresa"],["doacao","doação direta à associação"],["rouanet","Lei Rouanet"],["goyazes","Programa Goyazes"],["esporte","Lei de Incentivo ao Esporte"],["fia","Fundo da Criança e do Adolescente"],["idoso","Fundo da Pessoa Idosa"],["outro","outra lei de incentivo"]];
let GO=null,MO=null,GEST=null,filtro={q:"",cid:"",esg:"",n:40},erroGO=false,lendo=null;

/* ---------- as associações deste navegador e os pedidos de todas elas ---------- */
function associacoes(){
  const l=le("amc_farol_lista",[]).filter(x=>x&&x.id),a=window.Farol&&Farol.associacao?Farol.associacao():"";
  if(a&&!l.some(x=>x.id===a))l.unshift({id:a,nome:""});
  return l.map(x=>{const E=le("amc_farol_v1_"+x.id,{});return {id:x.id,E,nome:(E.perfil||{}).razao_social||x.nome||"A.M.C. Jardim América",ativa:x.id===a};}).sort((p,q)=>q.ativa-p.ativa);
}
function pedidos(){
  const l=[];for(const a of associacoes())for(const [id,c] of Object.entries(a.E.casos||{}))if(c&&c.empresa&&c.estado)l.push({id,assoc:a.id,associacao:a.nome,empresa:c.empresa,estado:c.estado,titulo:c.titulo,caminho:(c.pedido||{}).caminho_nome||"",valor:c.valor_pedido||"",em:(c.pedido||{}).em||c.em||""});
  for(const p of le(FILA,[]))if(p&&p.empresa&&!l.some(x=>x.id===p.id))l.push({id:p.id,assoc:p.assoc,associacao:(associacoes().find(a=>a.id===p.assoc)||{}).nome||"",empresa:p.empresa,estado:"novo",titulo:`${p.empresa.nome}: ${p.projeto_nome||p.caminho_nome}`,caminho:p.caminho_nome||"",valor:p.valor||"",em:p.em});
  return l.sort((a,b)=>FIM.includes(a.estado)-FIM.includes(b.estado)||String(b.em).localeCompare(String(a.em)));
}
const vivo=(id,L)=>(L||pedidos()).find(p=>p.empresa.id===id&&!FIM.includes(p.estado));

/* ---------- a empresa do ranking, no mesmo formato das de Goiás: só o que é público ---------- */
const din=v=>{v=Number(v||0);return v>=1e6?`R$ ${(v/1e6).toFixed(1).replace(".",",")} milhões`:v>=1e3?`R$ ${Math.round(v/1e3)} mil`:`R$ ${Math.round(v)}`;};
const idDe=e=>{const c=so((e.cadastro||{}).cnpj);return c.length===14?c:"e-"+String(e.uid||e.nome).replace(/[^A-Za-z0-9-]+/g,"-").slice(0,60);};
/* R107: a estimativa pública do Eldorado (receita, lucro e imposto por ano) viaja no pedido, para a calculadora do Farol já abrir com ela */
const meio=x=>x&&x.max?Math.round((+x.min+ +x.max)/2):null;
function estimativa(p){const f=meio((p||{}).faturamento),l=meio((p||{}).lucro_estimado),i=(p||{}).irpj||{};return p&&p.apurou&&l?{bruto:f,liquido:l,imposto:i.devido_max?meio({min:i.devido_min,max:i.devido_max}):null,de:p.base_do_calculo||""}:null;}
function doRanking(e){const c=e.cadastro||{},g=e.esg||{},ir=((e.potencial||{}).irpj)||{},leis=((window.EMP||{}).catalogo_de_leis||[]),fez=(e.programas||[]).filter(p=>p.verificado||p.historico).map(p=>(leis.find(l=>l.chave===p.chave)||{}).curto||p.nome).filter(Boolean);
  return {id:idDe(e),nome:e.nome,razao_social:c.razao_social||"",cnpj:c.cnpj||"",cnae:c.cnae_principal||"",municipio:c.municipio||"",uf:c.uf||"",endereco:c.endereco||"",telefone:c.telefone||"",email:c.email||"",site:window._siteUrl?window._siteUrl(e):e.site||"",
    esg:{classe:g.opcao||"",resumo:g.resumo||"",prova:g.prova||"",apoios:e.apoia||""},porta:{argumento:g.argumento||"",via:web(e.endereco_da_porta)?e.endereco_da_porta:""},pode:ir.direcionavel_max?`${din(ir.direcionavel_min)} a ${din(ir.direcionavel_max)}`:"",destinou:fez.join(", "),base:estimativa(e.potencial)};}
const guarda=new Map(),lembra=x=>{guarda.set(x.id,x);return x.id;};

/* ---------- o botão, igual em toda lista e ficha ---------- */
function botao(x,L,grande){const id=lembra(x),p=vivo(id,L);
  return p?`<a class="ped-em" href="#caso/${esc(p.id)}" onclick="event.stopPropagation()" title="${esc(p.titulo)}">${grande?`Pedido em andamento: ${esc(FASE[p.estado])}. Abrir o processo`:"em andamento"}</a>`
    :`<button type="button" class="ped-bt" onclick="event.stopPropagation();AMCPedidos.pedir('${esc(id)}')" aria-label="Pedir recursos a ${esc(x.nome)}">Pedir recursos</button>`;}
let _L=null;const doMomento=()=>{if(!_L){_L=pedidos();setTimeout(()=>{_L=null;},0);}return _L;};      // uma leitura por desenho, não uma por linha

/* ---------- as duas listas no Ranking de empresas ---------- */
const nGO=()=>GO?GO.length:"",nPed=()=>doMomento().filter(p=>!FIM.includes(p.estado)).length;
const abas=at=>[["goias","Goiás, para visitar",nGO(),"#E3AB00"],["pedidos","Pedidos em andamento",nPed(),"#D17600"]].map(([k,r,n,c])=>`<button role="tab" aria-selected="${k===at}" class="ep-aba ${k===at?"on":""}" style="--ac:${c}" onclick="empLista('${k}')"><span>${r}</span><b>${n}</b></button>`).join("");
const outras=()=>[["tributaria","Destinação tributária","destinação tributária","#1E7E4B"],["doadoras","Doação e patrocínio","doação e patrocínio","#0B4EA2"]].map(([k,r,o,c])=>`<button role="tab" aria-selected="false" class="ep-aba" style="--ac:${c}" onclick="empLista('${k}')"><span>${r}</span><b>${window.EMP&&(EMP.empresas||[]).length?EMP.empresas.filter(e=>e.origem===o).length:""}</b></button>`).join("");
const cepDe=x=>+((String(x.endereco||"").match(/CEP\s*(\d{5})/)||[])[1]||0);
const script=u=>new Promise((ok,er)=>{const s=document.createElement("script");s.src=u;s.onload=ok;s.onerror=()=>er(new Error(u));document.head.appendChild(s);});
const json=n=>fetch(`dados/${n}.json?t=${Date.now()}`,{cache:"no-store"}).then(r=>{if(!r.ok)throw new Error(n);return r.json();});
function carrega(){return lendo=lendo||(async()=>{const D=await json("farol_empresas");try{if(!window.FarolMotor&&window.Farol)await script("farol-motor.js");GEST=await json("farol_gestao");}catch(e){}MO=window.FarolMotor||null;GO=D.empresas||[];erroGO=false;})().catch(()=>{erroGO=true;lendo=null;});}
/* a ordem é a da afinidade com a associação em uso; sem o perfil dela, vale o programa social e a cidade */
function ordenadas(){const E=window.Farol?Farol.estado():{};return MO&&GEST?MO.empresas(GO,E,GEST):GO.map(x=>({...x,porque:[],afinidade:0}));}
function tela(el,k){
  if(k==="goias")return telaGoias(el),true;if(k==="pedidos")return telaPedidos(el),true;return false;}
const casca=(k,corpo)=>`<section class="ep"><div class="ep-abas" role="tablist">${outras()}${abas(k)}</div>${corpo}</section>`;
function telaGoias(el){
  if(!GO){el.innerHTML=casca("goias",erroGO?`<p class="ep-vazio">As empresas de Goiás não carregaram agora. <button class="ep-limpa" onclick="empLista('goias')">Tentar de novo</button></p>`:'<p class="ep-carrega">Lendo as empresas de Goiás…</p>');if(!erroGO)carrega().then(()=>{if(window.EMPV.lista==="goias")desenhaApoiadores();});erroGO=false;return;}
  const f=filtro,q=norm(f.q),L=doMomento(),l=ordenadas().filter(x=>(!q||norm([x.nome,x.grupo,x.cnae,(x.esg||{}).resumo].join(" ")).includes(q))&&(!f.cid||x.municipio===f.cid)&&(!f.esg||(x.esg||{}).classe===f.esg)),cid=[...new Set(GO.map(x=>x.municipio).filter(Boolean))].sort(),esg=[...new Set(GO.map(x=>(x.esg||{}).classe).filter(Boolean))].sort();
  const op=(l,v,t)=>`<option value="">${t}</option>${l.map(x=>`<option ${x===v?"selected":""}>${esc(x)}</option>`).join("")}`;
  el.innerHTML=casca("goias",`<p class="ped-frase">Empresas do lucro real com sede em Goiás, já pesquisadas, em ordem de afinidade com a sua associação. Abra uma para ver o que levar, ou crie o pedido direto na linha.</p>
   <div class="ep-filtros"><input id="ped-q" class="ep-campo" placeholder="nome, grupo ou ramo" aria-label="Buscar empresa" value="${esc(f.q)}"><select class="ep-sel" aria-label="Cidade" onchange="AMCPedidos.filtra('cid',this.value)">${op(cid,f.cid,"todas as cidades")}</select><select class="ep-sel" aria-label="Programa social" onchange="AMCPedidos.filtra('esg',this.value)">${op(esg,f.esg,"programa social: todas")}</select>${f.q||f.cid||f.esg?`<button class="ep-limpa" onclick="AMCPedidos.filtra()">limpar filtros</button>`:""}</div>
   <div class="ep-cab ped-l" aria-hidden="true"><span class="ep-meio">Afinidade</span><span>Empresa</span><span>Por que combina</span><span>Programa social</span><span>Contato</span><span>Pedido</span></div>
   <ol class="ep-lista">${l.slice(0,f.n).map(x=>`<li class="ep-l ped-l" tabindex="0" role="button" aria-label="abrir ficha de ${esc(x.nome)}" onclick="AMCPedidos.ficha('${esc(x.id)}')" onkeydown="if(event.target===this&&(event.key==='Enter'||event.key===' ')){event.preventDefault();AMCPedidos.ficha('${esc(x.id)}')}"><span class="ep-esg"><b>${x.afinidade||"–"}</b></span><span class="ep-nome"><b>${esc(x.nome)}</b><small>${esc([x.cnae,x.municipio].filter(Boolean).join(" · "))}</small></span><span class="ped-pq">${esc((x.porque||[]).slice(0,2).join("; ")||"preencha o questionário da associação para comparar")}</span><span class="ped-pq">${esc((x.esg||{}).classe||"não verificado")}</span><span class="ep-ct">${web(x.site)?`<a href="${esc(x.site)}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()">site</a>`:x.telefone?`<a href="tel:${so(x.telefone)}" onclick="event.stopPropagation()">${esc(x.telefone)}</a>`:"<em>a levantar</em>"}</span><span class="ep-ped">${botao(x,L)}</span></li>`).join("")}</ol>
   ${l.length>f.n?`<p style="text-align:center;margin:14px 0"><button type="button" class="ped-bt" onclick="AMCPedidos.filtra('n',${f.n+40})">Mostrar mais ${Math.min(40,l.length-f.n)} de ${l.length-f.n}</button></p>`:""}${l.length?"":'<p class="ep-vazio">Nenhuma empresa com esses filtros.</p>'}`);
  const c=$("ped-q");c.oninput=()=>{clearTimeout(telaGoias.t);telaGoias.t=setTimeout(()=>{const p=c.selectionStart;AMCPedidos.filtra("q",c.value);const n=$("ped-q");if(n){n.focus();n.setSelectionRange(p,p);}},250);};
}
function telaPedidos(el){
  const l=doMomento();
  el.innerHTML=casca("pedidos",`${l.length?`<p class="ped-frase">Cada pedido é um processo de Projetos e editais. A fase, a visita e os documentos ficam lá.</p><ol class="ep-lista">${l.map(p=>`<li class="ep-l ped-p${FIM.includes(p.estado)?" fim":""}"><span class="ep-nome"><b>${esc(p.empresa.nome)}</b></span><span class="ped-pq">${esc([p.titulo.split(": ").slice(1).join(": "),p.valor&&`valor pedido: ${p.valor}`].filter(Boolean).join(" · "))}</span><span class="ped-pq">${esc(p.associacao)}</span><span class="ped-pq"><b>${esc(FASE[p.estado]||"")}</b>${br(p.em)?`<small>criado em ${br(p.em)}</small>`:""}</span><a class="ped-em" href="#caso/${esc(p.id)}">Abrir o processo</a></li>`).join("")}</ol>`
    :`<p class="ep-vazio">Nenhum pedido ainda. Escolha uma empresa em qualquer lista e use Pedir recursos.<br><br><button type="button" class="ped-bt" onclick="empLista('goias')">Ver as empresas de Goiás</button></p>`}<p class="ped-frase">Os pedidos ficam só neste navegador e entram na cópia de segurança do Farol.</p>`);
}

/* ---------- a ficha da empresa de Goiás ---------- */
const elo=(u,t)=>web(u)?`<a class="ped-bt claro" href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(t)}</a>`:"";
const abre=(c,x)=>{if(typeof window.abreModal==="function")return window.abreModal(c,x);$("m-cab").innerHTML=c;$("m-corpo").innerHTML=x;const m=$("modal");if(!m.open)m.showModal();};
const fechaJanela=()=>{const m=$("modal");if(m&&m.open)m.close();};
function ficha(id){
  const x=ordenadas().find(y=>y.id===id);if(!x)return;fechaJanela();
  const c=cepDe(x),perto=c?GO.filter(y=>y.id!==id&&cepDe(y)&&Math.abs(cepDe(y)-c)<=120).sort((a,b)=>Math.abs(cepDe(a)-c)-Math.abs(cepDe(b)-c)).slice(0,5):[],g=x.esg||{};
  abre(`<h3 style="margin:0">${esc(x.nome)}</h3><div class="meta">${esc([x.cnae,x.municipio,x.regime&&x.regime.toLowerCase(),x.grupo&&`grupo ${x.grupo}`].filter(Boolean).join(" · "))}</div>`,
  `<div class="rel-janela ped-j"><div class="ped-topo">${botao(x,null,1)}${elo(x.site,"Site")}${elo((x.porta||{}).via,"Canal de contato")}${elo(g.prova,"Fonte")}</div>
   <div class="fdoc-t">O que levar para a conversa</div><p>${esc((x.porta||{}).argumento||"Sem argumento preparado: leia o site antes da visita.")}</p>${(x.porque||[]).length?`<p><b>Por que combina:</b> ${esc(x.porque.join("; "))}.</p>`:""}<p><b>Programa social:</b> ${esc(g.classe||"não verificado")}. ${esc(g.resumo||"")}</p>${g.apoios?`<p><b>Já apoiou:</b> ${esc(g.apoios)}</p>`:""}
   <div class="fdoc-t">Endereço</div><p>${esc(x.endereco||"não informado")}</p><p>${esc(x.telefone||"")} ${esc(x.email||"")}</p>${x.endereco?elo("https://www.google.com/maps/search/?api=1&query="+encodeURIComponent(`${x.nome} ${x.municipio} GO`),"Ver no mapa"):""}
   ${perto.length?`<div class="fdoc-t">Aproveite a ida: empresas perto</div>${perto.map(y=>`<p class="ped-perto"><span><b>${esc(y.nome)}</b><br><span class="meta">${esc(y.endereco)}</span></span><button type="button" class="ped-bt claro" onclick="AMCPedidos.ficha('${esc(y.id)}')">Ver</button></p>`).join("")}<p class="meta">Pela proximidade do CEP. Confira o trajeto no mapa.</p>`:""}
   <p class="meta">Dados públicos da empresa, conferidos em ${br(x.conferido_em)}.</p></div>`);
}
/* o bloco que entra no alto da ficha das empresas do ranking */
const bloco=e=>`<div class="ped-topo">${botao(doRanking(e),null,1)}</div>`;

/* ---------- o pedido ---------- */
const projetosDe=a=>((a||{}).E||{}).projetos||[];
const opProj=a=>`<option value="">decidir depois</option>${projetosDe(a).map(p=>`<option value="${esc(p.id)}">${esc(p.nome||"projeto sem nome")}</option>`).join("")}`;
function pedir(id){
  const x=guarda.get(id);if(!x)return;fechaJanela();const A=associacoes();if(!A.length)A.push({id:"principal",nome:"A.M.C. Jardim América",E:{},ativa:true});
  abre(`<h3 style="margin:0">Pedir recursos a ${esc(x.nome)}</h3><div class="meta">O pedido abre um processo em Projetos e editais. Nada é enviado à empresa: quem entrega é você.</div>`,
  `<form class="ped-f" id="ped-f" data-id="${esc(id)}" onsubmit="event.preventDefault();AMCPedidos.cria()"><label>Associação que pede<select name="assoc" onchange="AMCPedidos.troca(this.value)">${A.map(a=>`<option value="${esc(a.id)}">${esc(a.nome)}</option>`).join("")}</select></label><label>Projeto<select name="projeto" id="ped-proj">${opProj(A[0])}</select></label>
   <label>Como a empresa ajudaria<select name="caminho">${CAMINHOS.map(([k,r])=>`<option value="${k}">${r}</option>`).join("")}</select></label><label>Valor do pedido<input name="valor" inputmode="decimal" placeholder="opcional, por exemplo 30.000,00"></label>
   <label>Com quem falar<input name="contato" placeholder="opcional"></label><label>Telefone ou e-mail<input name="meio" placeholder="opcional" value=""></label><label>Quando quer falar com ela<input type="date" name="quando" min="${hoje()}"></label><label>Observação<textarea name="nota" rows="1"></textarea></label>
   ${x.pode?`<p class="meta todo">Pela estimativa do Eldorado, ela pode direcionar ${esc(x.pode)} por ano.</p>`:""}<p class="meta todo">Fica só neste navegador e entra na cópia de segurança do Farol. Não escreva CPF, conta bancária nem senha.</p><p class="ped-pe todo"><button type="submit" class="ped-bt forte">Criar o pedido</button></p></form>`);
}
function troca(id){const s=$("ped-proj");if(s)s.innerHTML=opProj(associacoes().find(a=>a.id===id));}
function cria(){
  const f=$("ped-f");if(!f)return;const x=guarda.get(f.dataset.id),v=Object.fromEntries([...new FormData(f)].map(([k,t])=>[k,String(t).trim()])),pj=projetosDe(associacoes().find(a=>a.id===v.assoc)).find(p=>p.id===v.projeto),cam=(CAMINHOS.find(c=>c[0]===v.caminho)||["","apoio"])[1].split(",")[0];
  const p={id:"E-"+Date.now().toString(36)+Math.random().toString(36).slice(2,6),assoc:v.assoc,em:hoje(),empresa:x,caminho:v.caminho,caminho_nome:cam,projeto:v.projeto,projeto_nome:pj?pj.nome||"":"",area:pj?pj.area||"":"",valor:v.valor,contato:v.contato,meio:v.meio,quando:v.quando,nota:v.nota};
  let ok=false;try{const l=le(FILA,[]);localStorage.setItem(FILA,JSON.stringify([...(Array.isArray(l)?l:[]),p]));ok=(localStorage.getItem(FILA)||"").includes(p.id);}catch(e){}
  _L=null;fechaJanela();if(ok)window.dispatchEvent(new CustomEvent("amc-pedido"));      // o Farol, na mesma página, já abre o processo
  if(!ok)return abre('<h3 style="margin:0">O pedido não foi guardado</h3>',"<p>Este navegador não deixou guardar. Saia do modo anônimo, ou libere espaço, e tente de novo.</p>");
  if(window.desenhaApoiadores&&$("rank-apoiadores"))window.desenhaApoiadores();
  abre('<h3 style="margin:0">Pedido criado</h3>',`<p><b>${esc(x.nome)}</b> tem agora um pedido de ${esc(cam)} em andamento. Em Projetos e editais ficam as fases, a visita, o pedido de visita e a proposta em Word.</p><p class="ped-pe"><a class="ped-bt forte" href="#caso/${esc(p.id)}">Abrir o processo</a><button type="button" class="ped-bt claro" onclick="document.getElementById('modal').close()">Continuar aqui</button></p>`);
}

/* ---------- quem chega pelo endereço: farol.html#empresas/goias, ou #empresas/ e o CNPJ ---------- */
const aVista=()=>{const c=$("emp-ranking-caixa");return !!c&&c.getClientRects().length>0;};      // quem já foi para outra tela não recebe a ficha por cima
async function chega(id){
  window.EMPV.lista="goias";window.desenhaApoiadores();if(!id)return;await carrega();if(!aVista())return;if(GO&&GO.some(x=>x.id===id))return ficha(id);
  const R=window.carregaEmpresas?await window.carregaEmpresas():{},e=(R.empresas||[]).find(y=>idDe(y)===id);if(e&&aVista()){window.EMPV.lista=e.origem==="destinação tributária"?"tributaria":"doadoras";window.desenhaApoiadores();window.fichaEmpresa(e.uid);}
}
/* o vidro das abas de Oportunidades Abertas também nestes botões */
const css=document.createElement("style");css.textContent=`
#emp-ranking-caixa :is(.ep-cab,.ep-l):has(>.ep-ped,>.ep-pedc){grid-template-columns:44px minmax(0,1.35fr) minmax(0,1.6fr) 122px 84px 176px 84px 136px}
#emp-ranking-caixa :is(.ep-cab,.ep-l).ped-l{grid-template-columns:78px minmax(0,1.5fr) minmax(0,1.6fr) 170px 110px 136px}#emp-ranking-caixa .ep-l.ped-l{padding:8px 12px!important}#emp-ranking-caixa .ped-l .ep-nome{display:block}#emp-ranking-caixa .ped-l .ep-nome :is(b,small){display:block!important;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#emp-ranking-caixa .ep-l.ped-p{grid-template-columns:minmax(0,1.3fr) minmax(0,1.5fr) minmax(0,1.2fr) minmax(0,1.2fr) 150px;padding:12px 16px!important;cursor:default}#emp-ranking-caixa .ped-p.fim{opacity:.62}
#emp-ranking-caixa .ped-pq{font-size:12.5px;line-height:1.35;color:#d6e0f2;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}#emp-ranking-caixa .ped-pq small{display:block}
#emp-ranking-caixa .ped-frase{margin:14px 2px 4px;font-size:14px;color:#c9d6ee}#emp-ranking-caixa .ep-ped,#emp-ranking-caixa .ep-cab.ped-l>:nth-child(n+5){text-align:right}#emp-ranking-caixa .ep-cab.ped-l>:last-child{padding-right:12px}
.ped-bt,.ped-em{display:inline-flex;align-items:center;justify-content:center;min-height:32px;padding:5px 12px;border-radius:12px;font:700 12.5px "Nunito Sans",system-ui,sans-serif;text-decoration:none;cursor:pointer;white-space:nowrap;transition:background .2s,transform .2s}
#emp-ranking-caixa .ped-bt{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.2);color:#fff}#emp-ranking-caixa .ped-bt:hover{background:rgba(255,255,255,.16);transform:translateY(-1px)}
#emp-ranking-caixa .ped-em{background:rgba(246,234,7,.14);border:1px solid rgba(246,234,7,.5);color:#FBF28E}
:is(.ped-j,.ped-f,.ped-topo,.ped-pe) :is(.ped-bt,.ped-em){min-height:42px;padding:8px 18px;font-size:14.5px;border:1px solid #BCC7DA;background:linear-gradient(180deg,#fff,#EFF3FA);color:#001D7E}:is(.ped-j,.ped-f,.ped-topo,.ped-pe) :is(.ped-em,.ped-bt:not(.claro)){background:#001D7E;border-color:#001D7E;color:#fff}
.ped-topo,.ped-pe{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 14px}.ped-pe{margin:6px 0 0}.ped-j p{margin:4px 0 8px}.ped-j .fdoc-t{margin-top:14px}.ped-perto{display:flex;gap:14px;align-items:center;justify-content:space-between;border-top:1px solid #E1E6EF;padding-top:8px}
.ped-f{display:grid;gap:12px 14px;grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}.ped-f label{display:grid;gap:5px;font-weight:700;font-size:13.5px}.ped-f :is(input,select,textarea){font:inherit;font-weight:400;font-size:15px;padding:9px 12px;border:1px solid #BCC7DA;border-radius:12px;min-height:44px;width:100%;box-sizing:border-box;background:#fff;color:#211915}.ped-f .todo{grid-column:1/-1}.ped-f p{margin:0}.ped-f textarea{resize:vertical}.ped-f .ped-pe{position:sticky;bottom:-16px;background:#fff;padding:10px 0 4px}
/* o céu do painel pinta os textos de apoio de bege: na janela branca eles voltam ao cinza */
:is(.ped-j,.ped-f) .meta,#m-cab:has(+#m-corpo :is(.ped-j,.ped-f)) .meta{color:#4A5163!important;font-size:13px}
:is(.ped-bt,.ped-em):focus-visible{outline:2px solid #85C1EA;outline-offset:2px}
@media(max-width:900px){#emp-ranking-caixa .ep-l.ep-l{grid-template-columns:1fr;grid-template-areas:none}#emp-ranking-caixa .ep-ped{text-align:left}}`;document.head.appendChild(css);
window.addEventListener("storage",ev=>{if(ev.key&&!/^amc_farol/.test(ev.key))return;const c=$("emp-ranking-caixa");if(c&&!c.classList.contains("oculto")&&window.EMPV&&["goias","pedidos"].includes(EMPV.lista))window.desenhaApoiadores();});
window.AMCPedidos={tela,abas,pedirDoRanking:e=>pedir(lembra(doRanking(e))),bloco,ficha,pedir,troca,cria,chega,pedidos,botao:e=>botao(doRanking(e),doMomento()),doRanking,filtra:(k,v)=>{if(!k)filtro={q:"",cid:"",esg:"",n:40};else{filtro[k]=v;if(k!=="n")filtro.n=40;}window.desenhaApoiadores();}};
})();
