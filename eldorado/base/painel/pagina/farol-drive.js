/* O DRIVE COMO REPOSITÓRIO DAS ASSOCIAÇÕES (titular, 25/12/2026, 19h52, R90: «envie para o Google Drive para servir como repositório das Associações […] que o
   Farol busque as Associações no Drive»). O endereço e a chave do Drive ficam só no navegador da pessoa, escritos por um código que ela cola uma vez: não há
   endereço, chave nem dado de associação neste arquivo, porque o repositório é público. Por isso também o Farol nunca manda dado de associação ao GitHub.
   Do outro lado há um programa na conta Google da própria pessoa, que só enxerga a pasta que ele mesmo criou. */
(function(G){
"use strict";
const K="amc_farol_drive",le=(k,f)=>{try{return JSON.parse(localStorage.getItem(k)||"null")||f;}catch(e){return f;}},poe=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v));}catch(e){}};
const ERROS={codigo:"Este código não é o do Drive. Copie de novo, inteiro.",chave:"O Drive não reconheceu a chave. Gere o código de novo.",rede:"O Drive não respondeu. Confira a internet; o Farol tenta de novo sozinho.",grande:"O arquivo passa de 18 MB e ficou só neste navegador."};
class Falha extends Error{constructor(q){super(ERROS[q]||"O Drive recusou o pedido.");this.qual=q;}}
const b64=buf=>{const u=new Uint8Array(buf);let s="";for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s);};
const deB64=t=>{const s=atob(t),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return u.buffer;};
/* o código: AMC1. seguido do endereço do programa, da chave e da página do cadastro, em base64 de endereço */
function abreCodigo(t){let o;try{const m=String(t||"").replace(/\s+/g,"").match(/^AMC1\.([\w-]+)$/),b=m[1].replace(/-/g,"+").replace(/_/g,"/");o=JSON.parse(new TextDecoder().decode(deB64(b+"===".slice((b.length+3)%4))));}catch(e){throw new Falha("codigo");}
  if(!/^https:\/\/script\.google\.com\/(?:a\/macros\/[\w.-]+|macros)\/s\/[\w-]{20,}\/exec$/.test(o.u||"")||!/^[\w-]{32,}$/.test(o.k||""))throw new Falha("codigo");return {u:o.u,k:o.k,p:/^https:\/\/[^\s"'<>]+$/.test(o.p||"")?o.p:""};}
async function pede(acao,extra,cfg){const c=cfg||le(K);if(!c)throw new Falha("codigo");const ac=new AbortController(),t=setTimeout(()=>ac.abort(),90000);let r;
  /* texto simples: o navegador não precisa pedir licença antes, e a resposta vem do domínio de conteúdo do Google */
  try{r=await fetch(c.u,{method:"POST",headers:{"Content-Type":"text/plain;charset=utf-8"},body:JSON.stringify({chave:c.k,acao,...extra}),signal:ac.signal,credentials:"omit",referrerPolicy:"no-referrer"});r=await r.json();}catch(e){throw new Falha("rede");}finally{clearTimeout(t);}
  if(!r||r.ok!==true)throw new Falha(r&&r.erro);return r;}
const D={ligado:()=>!!le(K),pagina:()=>(le(K)||{}).p||"",em:id=>(le(K+"_em",{})[id]||{}).em||"",pasta:id=>(le(K+"_em",{})[id]||{}).url||"",Falha,b64,deB64,abreCodigo};
D.liga=async t=>{const c=abreCodigo(t),r=await pede("teste",{},c);if(/^https:\/\/[^\s"'<>]+$/.test(r.pagina||""))c.p=r.pagina;poe(K,c);return r;};
D.desliga=()=>{poe(K,null);poe(K+"_em",null);};
D.lista=async()=>(await pede("lista")).associacoes||[];
D.baixa=async id=>{const r=await pede("baixa",{arquivo:id});return {nome:r.nome,tipo:r.tipo,dados:deB64(r.b64)};};
D.visto=(pasta,cadastro)=>pede("visto",{pasta,cadastro});
/* guarda uma associação: o que está escrito e só os arquivos que o Drive ainda não tem */
let fila=Promise.resolve();
D.guarda=(id,E,arquivos)=>fila=fila.catch(()=>0).then(async()=>{const T=le(K+"_em",{}),txt=JSON.stringify(E),ja=T[id]||{},sel=txt.length+":"+soma(txt);if(ja.sel===sel&&!ja.falta)return {igual:true};
  const p=E.perfil||{},r=await pede("guarda",{id,nome:p.razao_social||"Associação sem nome",cnpj:p.cnpj||"",dados:txt}),tem=new Set(r.tem||[]);let falta=0;
  for(const a of arquivos){if(tem.has(a.id))continue;if(a.tamanho>18874368){falta++;continue;}await pede("arquivo",{id,arquivo:{id:a.id,nome:a.nome,tipo:a.tipo||"application/octet-stream",b64:b64(a.dados)}});}
  const N=le(K+"_em",{});N[id]={em:new Date().toISOString(),sel,url:/^https:\/\/drive\.google\.com\//.test(r.url||"")?r.url:"",grandes:falta};poe(K+"_em",N);return {falta};});
const soma=t=>{let h=5381;for(let i=0;i<t.length;i++)h=(h*33^t.charCodeAt(i))>>>0;return h.toString(36);};
/* o cadastro que chegou pelo link vira a ficha da associação: só preenche o que está vazio, nunca troca o que já foi escrito no Farol */
D.junta=(E,c,perguntas,responder,resposta,novoId,hoje)=>{const R=c.respostas||{},vazio=v=>v==null||v===""||Array.isArray(v)&&!v.length;let n=0;
  for(const q of perguntas){if(!(q.id in R)||q.tipo==="linha")continue;const v=R[q.id],ops=(q.opcoes||[]).map(o=>o[0]);if(vazio(v)||!vazio(resposta(E,q)))continue;
    if(["sim","nao"].includes(q.tipo)&&!["sim","parcial","nao"].includes(v)||q.tipo==="escolha"&&!ops.includes(v)||q.tipo==="registro"&&!["tem","nao"].includes(v)||q.tipo==="data"&&!/^\d{4}-\d\d-\d\d$/.test(v)||q.tipo==="areas"&&!Array.isArray(v))continue;
    responder(E,q,q.tipo==="areas"?v.map(String).filter(x=>/^[a-z_]{2,30}$/.test(x)):String(v).slice(0,4000));n++;}
  const p=E.perfil=E.perfil||{},L=p.experiencias=p.experiencias||[];for(const e of (c.eventos||[]).slice(0,12)){const t=String(e.titulo||"").trim().slice(0,160);if(!t||L.some(x=>(x.titulo||"").toLowerCase()===t.toLowerCase()))continue;const a=String(e.ano||"").match(/^(?:19|20)\d\d$/);L.push({id:novoId("e"),titulo:t,texto:String(e.texto||"").slice(0,1200)||t,ano:a?a[0]:"",publico:String(e.publico||"").replace(/\D/g,"").slice(0,7),provas:[]});n++;}
  if(c.precisa&&!((E.notas_cadastro||{}).precisa)){E.notas_cadastro={precisa:String(c.precisa).slice(0,3000),quem:String((c.quem||{}).nome||"").slice(0,120),em:c.em||hoje};}
  return n;};
G.FarolDrive=D;
})(typeof window!=="undefined"?window:globalThis);
