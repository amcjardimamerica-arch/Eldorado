/* O PEDIDO AO GITHUB, usado pelo painel e pela Sala de controle do Farol (R140, 01/01/2027): saiu do dashboard.html, igual. O que sai daqui é só o nome do
   fluxo e os campos dele; nenhum dado de associação (R68, R90). */
/* DISPARO DIRETO (titular, 24/09): o fósforo e a partida do Piloto acionam o GitHub Actions daqui,
   sem abrir o GitHub. Na primeira vez pedem um token (fine-grained, só este repositório, permissão
   Actions: read and write), guardado só neste navegador. */
const GH_REPO="amcjardimamerica-arch/Eldorado";
/* 14/11/2026 (R56, S16 e S18 — a titular: «reiniciei o token 3 vezes e não aceitou»): a página guardava tudo o que era colado
   (aspas, crase, quebra de linha, um rótulo antes do token) e apagava o token em qualquer recusa, com a mesma mensagem para o
   401 e o 403. Agora: só o trecho que é token do GitHub; a conferência no GitHub ANTES de guardar; a mensagem pelo motivo; o
   token só é esquecido no 401; o dono e a validade à vista; o botão «trocar o token». */
window.ghExtrair=function(texto){ const m=String(texto||"").replace(/\s+/g,"").match(/github_pat_[A-Za-z0-9_]+|gh[pousr]_[A-Za-z0-9]{20,}/); return m?m[0]:""; };   // o token nunca tem espaço: a quebra de linha no meio some
window.ghMotivo=function(st){ return st===401?"token inválido ou vencido: gere outro":st===403?"o token não tem a permissão Actions: Read and write"
  :st===404?"o token não alcança o repositório Eldorado":"o GitHub respondeu HTTP "+st; };
window.ghConferir=async function(tok){
  const H={"Authorization":"Bearer "+tok,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"};
  try{
    const r=await fetch(`https://api.github.com/repos/${GH_REPO}/actions/workflows/ciente.yml`,{headers:H});
    if(r.status!==200) return {ok:false,status:r.status,motivo:ghMotivo(r.status)};
    let dono="", vence=r.headers.get("github-authentication-token-expiration")||"";
    try{ const u=await fetch("https://api.github.com/user",{headers:H}); if(u.ok){ dono=(await u.json()).login||""; vence=vence||u.headers.get("github-authentication-token-expiration")||""; } }catch(e){}
    return {ok:true,dono,vence};
  }catch(e){ return {ok:false,status:0,motivo:"sem conexão com o GitHub: "+String(e).slice(0,80)}; }
};
window.ghToken=async function(pedir){
  let t=""; try{ t=localStorage.getItem("eldorado_gh_token")||""; }catch(e){}
  if(t||!pedir) return t;
  const colado=prompt("Cole o token do GitHub (fine-grained, só o repositório Eldorado, permissão Actions: Read and write). Pode colar o texto como veio: a página aproveita só o token. Fica guardado apenas neste navegador.")||"";
  if(!colado.trim()) return "";
  t=ghExtrair(colado);
  if(!t){ alert("O texto colado não tem um token do GitHub (ele começa por github_pat_). Copie de novo, só o token."); return ""; }
  const c=await ghConferir(t);
  if(!c.ok){ alert("O token não foi aceito: "+c.motivo+"."); return ""; }
  try{ localStorage.setItem("eldorado_gh_token",t); localStorage.setItem("eldorado_gh_token_info",JSON.stringify({dono:c.dono,vence:c.vence,em:new Date().toISOString()})); }catch(e){}
  alert("Token aceito"+(c.dono?" — de "+c.dono:"")+(c.vence?"; vence em "+c.vence:"; a validade aparece em github.com/settings/tokens")+".");
  return t;
};
window.ghTrocarToken=async function(){ try{ localStorage.removeItem("eldorado_gh_token"); localStorage.removeItem("eldorado_gh_token_info"); }catch(e){}
  const t=await ghToken(true); if(t&&typeof desenhar==="function") try{ desenhar(); }catch(e){} return t; };
window.ghTokenInfo=function(){ try{ const t=localStorage.getItem("eldorado_gh_token"), i=JSON.parse(localStorage.getItem("eldorado_gh_token_info")||"{}");
  return t?`token de ${i.dono||"?"} · ${i.vence?"vence em "+i.vence:"a validade não é informada ao navegador: confira em github.com/settings/tokens"}`:"sem token neste navegador"; }catch(e){ return "sem token neste navegador"; } };
window.ghDispatch=async function(workflow,inputs){
  const tok=await ghToken(true); if(!tok) return {ok:false,motivo:"sem token"};
  try{
    const r=await fetch(`https://api.github.com/repos/${GH_REPO}/actions/workflows/${workflow}/dispatches`,{method:"POST",
      headers:{"Authorization":"Bearer "+tok,"Accept":"application/vnd.github+json","Content-Type":"application/json","X-GitHub-Api-Version":"2022-11-28"},
      body:JSON.stringify({ref:"main",inputs:inputs||{}})});
    if(r.status===204) return {ok:true};
    if(r.status===401){ try{ localStorage.removeItem("eldorado_gh_token"); localStorage.removeItem("eldorado_gh_token_info"); }catch(e){} }
    return {ok:false,motivo:ghMotivo(r.status)+(r.status===401?" (o token foi esquecido; clique de novo para colar outro)":"")};
  }catch(e){ return {ok:false,motivo:"sem conexão com o GitHub: "+String(e).slice(0,80)}; }
};
