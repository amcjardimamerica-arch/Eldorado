/* O DRIVE COMO REPOSITÓRIO DAS ASSOCIAÇÕES (titular, 25/12/2026, 19h52, R90: «envie para o Google Drive para servir como repositório das Associações […] que o
   Farol busque as Associações no Drive»). O endereço e a chave do Drive ficam só no navegador da pessoa, escritos por um código que ela cola uma vez: não há
   endereço, chave nem dado de associação neste arquivo, porque o repositório é público. Por isso também o Farol nunca manda dado de associação ao GitHub.
   Do outro lado há um programa na conta Google da própria pessoa, que só enxerga a pasta que ele mesmo criou.
   Desde 26/12/2026 (R92) o navegador também se liga por um link que vale uma vez, escrito num documento particular da mesma pasta: a chave é sorteada aqui e
   nunca aparece na tela, nem no link. */
(function(G){
"use strict";
const K="amc_farol_drive",le=(k,f)=>{try{return JSON.parse(localStorage.getItem(k)||"null")||f;}catch(e){return f;}},poe=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v));}catch(e){}};
const ERROS={codigo:"Este código não é o do Drive. Copie de novo, inteiro.",chave:"O Drive não reconheceu a chave. Gere o código de novo.",rede:"O Drive não respondeu. Confira a internet; o Farol tenta de novo sozinho.",link:"O link não está inteiro. Abra de novo o documento no seu Drive.",usado:"Este link já foi usado. Abra de novo o documento no seu Drive: o link novo já está lá.",grande:"O arquivo passa de 18 MB e ficou só neste navegador."};
class Falha extends Error{constructor(q){super(ERROS[q]||"O Drive recusou o pedido.");this.qual=q;}}
const b64=buf=>{const u=new Uint8Array(buf);let s="";for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s);};
const deB64=t=>{const s=atob(t),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return u.buffer;};
const ENDERECO=/^https:\/\/script\.google\.com\/(?:a\/macros\/[\w.-]+|macros)\/s\/[\w-]{20,}\/exec$/,PAGINA_=/^https:\/\/[^\s"'<>]+$/,deEndereco=t=>{const b=t.replace(/-/g,"+").replace(/_/g,"/");return JSON.parse(new TextDecoder().decode(deB64(b+"===".slice((b.length+3)%4))));};
/* o link do documento do Drive: o endereço do programa e o segredo que vale uma vez */
function abreLink(t){let o;try{o=deEndereco(String(t||"").match(/^[\w-]+$/)[0]);}catch(e){throw new Falha("link");}if(!ENDERECO.test(o.u||"")||!/^[0-9a-f]{64}$/.test(o.t||""))throw new Falha("link");return {u:o.u,t:o.t,p:PAGINA_.test(o.p||"")?o.p:""};}
/* o código: AMC1. seguido do endereço do programa, da chave e da página do cadastro, em base64 de endereço */
function abreCodigo(t){let o;try{o=deEndereco(String(t||"").replace(/\s+/g,"").match(/^AMC1\.([\w-]+)$/)[1]);}catch(e){throw new Falha("codigo");}
  if(!ENDERECO.test(o.u||"")||!/^[\w-]{32,}$/.test(o.k||""))throw new Falha("codigo");return {u:o.u,k:o.k,p:PAGINA_.test(o.p||"")?o.p:""};}
async function pede(acao,extra,cfg){const c=cfg||le(K);if(!c)throw new Falha("codigo");const ac=new AbortController(),t=setTimeout(()=>ac.abort(),90000);let r;
  /* texto simples: o navegador não precisa pedir licença antes, e a resposta vem do domínio de conteúdo do Google */
  try{r=await fetch(c.u,{method:"POST",headers:{"Content-Type":"text/plain;charset=utf-8"},body:JSON.stringify({chave:c.k,acao,...extra}),signal:ac.signal,credentials:"omit",referrerPolicy:"no-referrer"});r=await r.json();}catch(e){throw new Falha("rede");}finally{clearTimeout(t);}
  if(!r||r.ok!==true)throw new Falha(r&&r.erro);return r;}
const D={ligado:()=>!!le(K),pagina:()=>(le(K)||{}).p||"",em:id=>(le(K+"_em",{})[id]||{}).em||"",pasta:id=>(le(K+"_em",{})[id]||{}).url||"",Falha,b64,deB64,abreCodigo,abreLink,mesmo:u=>(le(K)||{}).u===u};
D.liga=async t=>{const c=abreCodigo(t),r=await pede("teste",{},c);if(PAGINA_.test(r.pagina||""))c.p=r.pagina;outroDrive(c.u);poe(K,c);return r;};
/* a chave deste navegador nasce aqui e vai uma vez só, para o programa da própria pessoa, que guarda apenas a impressão dela */
D.ligaPor=async o=>{const k=[...crypto.getRandomValues(new Uint8Array(32))].map(x=>x.toString(16).padStart(2,"0")).join(""),r=await pede("ligar",{token:o.t,nova:k},{u:o.u,k:""});outroDrive(o.u);poe(K,{u:o.u,k,p:PAGINA_.test(r.pagina||"")?r.pagina:o.p});return r;};
/* a marca da última versão do Drive que este navegador já conhece (R143): sem ela, a ficha mudada em outro computador passaria despercebida */
D.marca=id=>(le(K+"_em",{})[id]||{}).marca||"";D.selo=t=>t.length+":"+soma(t);
D.vi=(id,marca,sel,em)=>{const N=le(K+"_em",{}),x=N[id]=N[id]||{};x.marca=marca;if(sel!=null)x.sel=sel;if(em&&!x.em)x.em=em;poe(K+"_em",N);};
/* o que já saiu daqui: o último inteiro (sel) e os três últimos textos mandados (foi), mesmo que um anexo tenha falhado depois. É assim que este navegador reconhece a própria ficha */
D.meu=(id,s)=>{const x=le(K+"_em",{})[id]||{};return x.sel===s||(x.foi||[]).includes(s);};
D.larga=id=>{const N=le(K+"_em",{});delete N[id];poe(K+"_em",N);};
/* o que se sabia do Drive vai com a que foi para Excluídas, e volta com ela */
D.sabe=id=>le(K+"_em",{})[id]||null;D.lembra=(id,x)=>{if(!x)return;const N=le(K+"_em",{});N[id]=x;poe(K+"_em",N);};
D.esquece=id=>{const N=le(K+"_em",{});if(N[id]){N[id].sel="";poe(K+"_em",N);}};
const outroDrive=u=>{if(!D.mesmo(u))poe(K+"_em",null);};   // as marcas são de cada Drive: no novo, tudo sobe de novo
D.desliga=()=>{poe(K,null);poe(K+"_em",null);};
D.lista=async()=>(await pede("lista")).associacoes||[];
D.baixa=async id=>{const r=await pede("baixa",{arquivo:id});return {nome:r.nome,tipo:r.tipo,dados:deB64(r.b64)};};
D.visto=(pasta,cadastro)=>pede("visto",{pasta,cadastro});
/* guarda uma associação: o que está escrito e só os arquivos que o Drive ainda não tem */
let fila=Promise.resolve();
D.guarda=(id,E,arquivos)=>fila=fila.catch(()=>0).then(async()=>{const T=le(K+"_em",{}),txt=JSON.stringify(E),ja=T[id]||{},sel=D.selo(txt);if(ja.sel===sel)return {igual:true,falta:ja.grandes||0};
  {const N=le(K+"_em",{}),x=N[id]=N[id]||{};x.foi=[sel,...(x.foi||[]).filter(y=>y!==sel)].slice(0,3);poe(K+"_em",N);}
  const p=E.perfil||{},r=await pede("guarda",{id,nome:p.razao_social||"Associação sem nome",cnpj:p.cnpj||"",dados:txt}),tem=new Set(r.tem||[]);let falta=0;
  for(const a of arquivos){if(tem.has(a.id))continue;if(a.tamanho>18874368){falta++;continue;}await pede("arquivo",{id,arquivo:{id:a.id,nome:a.nome,tipo:a.tipo||"application/octet-stream",b64:b64(a.dados)}});}
  const N=le(K+"_em",{});if(!N[id])return {falta};   // excluída enquanto subia: a marca apagada não volta
  N[id]={...N[id],em:new Date().toISOString(),sel,url:/^https:\/\/drive\.google\.com\//.test(r.url||"")?r.url:"",grandes:falta};poe(K+"_em",N);return {falta};});
const soma=t=>{let h=5381;for(let i=0;i<t.length;i++)h=(h*33^t.charCodeAt(i))>>>0;return h.toString(36);};
/* o cadastro que chegou pelo link vira a ficha da associação: só preenche o que está vazio, nunca troca o que já foi escrito no Farol. Devolve o que entrou, com
   o valor, para a pessoa poder desfazer, e o que veio diferente do que já estava aqui, para ela escolher (R92) */
const vazio=v=>v==null||v===""||Array.isArray(v)&&!v.length,liso=t=>String(t==null?"":t).normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g,""),txt=(t,n)=>String(t==null?"":t).trim().slice(0,n);
const serve=(q,v)=>!(["sim","nao"].includes(q.tipo)&&!["sim","parcial","nao"].includes(v)||q.tipo==="escolha"&&!(q.opcoes||[]).some(o=>o[0]===v)||q.tipo==="registro"&&!["tem","nao"].includes(v)||q.tipo==="data"&&!/^\d{4}-\d\d-\d\d$/.test(v)||q.tipo==="areas"&&!Array.isArray(v));
const igual=(a,b)=>Array.isArray(b)?b.every(x=>(a||[]).includes(x)):liso(a)===liso(b);
function gente(R){const nomes=l=>(Array.isArray(l)?l:[]).map(x=>txt(x&&x.nome||x,120)).filter(Boolean).slice(0,40).map(nome=>({nome})),d=R.diretoria||{},v=Array.isArray(R.voluntarios_lista)?R.voluntarios_lista:[];
  return {diretoria:(Array.isArray(d)?d:Object.keys(d).map(cargo=>({cargo,nome:d[cargo]}))).map(x=>({cargo:txt((x||{}).cargo,60),nome:txt((x||{}).nome,120)})).filter(x=>x.nome).slice(0,40),conselho:nomes(R.conselho_fiscal),suplentes:nomes(R.suplentes),
    voluntarios:v.map(x=>({nome:txt((x||{}).nome,120),profissao:txt((x||{}).profissao,80),funcao:txt((x||{}).funcao,80),whatsapp:txt((x||{}).whatsapp,30)})).filter(x=>x.nome).slice(0,200)};}
D.junta=(E,c,perguntas,responder,resposta,novoId,hoje)=>{const R=c.respostas||{},r={preenchidos:[],diferentes:[],eventos:[],pessoas:[]};
  for(const q of perguntas){if(!(q.id in R)||q.tipo==="linha")continue;let v=R[q.id];if(vazio(v)||!serve(q,v))continue;v=q.tipo==="areas"?v.map(String).filter(x=>/^[a-z_]{2,30}$/.test(x)):String(v).slice(0,4000);if(vazio(v))continue;
    const a=resposta(E,q);if(vazio(a)){responder(E,q,v);r.preenchidos.push({id:q.id,v});}else if(!igual(a,v))r.diferentes.push({id:q.id,v});}
  const p=E.perfil=E.perfil||{},L=p.experiencias=p.experiencias||[];for(const e of (c.eventos||[]).slice(0,12)){const t=txt(e.titulo,160);if(!t||L.some(x=>(x.titulo||"").toLowerCase()===t.toLowerCase()))continue;const a=String(e.ano||"").match(/^(?:19|20)\d\d$/),id=novoId("e");L.push({id,titulo:t,texto:String(e.texto||"").slice(0,1200)||t,ano:a?a[0]:"",publico:String(e.publico||"").replace(/\D/g,"").slice(0,7),provas:[]});r.eventos.push(id);}
  const P=gente(R),T=E.pessoas=E.pessoas||{};for(const k of Object.keys(P)){if(!P[k].length)continue;if(vazio(T[k])){T[k]=P[k];r.pessoas.push(k);}else if(liso(T[k].map(x=>x.nome).sort())!==liso(P[k].map(x=>x.nome).sort()))r.diferentes.push({id:"pessoas."+k,v:P[k]});}
  if(c.precisa&&!((E.notas_cadastro||{}).precisa)){E.notas_cadastro={precisa:String(c.precisa).slice(0,3000),quem:txt((c.quem||{}).nome,120),em:c.em||hoje};r.precisa=true;}
  return r;};
/* desfaz um cadastro: sai só o que ele preencheu e ninguém mudou depois */
D.retira=(E,r,perguntas,responder,resposta)=>{for(const x of r.preenchidos||[]){const q=perguntas.find(y=>y.id===x.id);if(q&&JSON.stringify(resposta(E,q))===JSON.stringify(x.v))responder(E,q,Array.isArray(x.v)?[]:"");}
  const p=E.perfil||{};p.experiencias=(p.experiencias||[]).filter(e=>!(r.eventos||[]).includes(e.id)||(e.provas||[]).length);for(const k of r.pessoas||[])if(E.pessoas)delete E.pessoas[k];if(r.precisa)delete E.notas_cadastro;
  for(const [k,d] of Object.entries(E.docs||{}))if((d.arquivos||[]).some(a=>a.cad===r.id)){d.arquivos=d.arquivos.filter(a=>a.cad!==r.id);if(!d.arquivos.length&&(r.docs||[]).includes(k)){d.tem=false;delete (E.respostas||{})["doc_"+k];}}
  E.arquivos_cadastro=(E.arquivos_cadastro||[]).filter(a=>a.cad!==r.id);};
D.liso=liso;
G.FarolDrive=D;
})(typeof window!=="undefined"?window:globalThis);
