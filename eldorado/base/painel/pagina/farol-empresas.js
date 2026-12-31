/* EMPRESAS E ENTIDADES, NO FAROL (R118, titular, 31/12/2026: «na parte Eldorado, oportunidades abertas, existem 2 ícones de ranking de empresas e entidades de Goiás.
   transfira estes ícones para o Farol criando um ícone novo […] Como são empresas e entidades elas não costumam gerar oportunidades automaticamente e demanda
   prospecção e parcerias, sendo tarefa direto do Farol»).
   Este arquivo é o Ranking de empresas (a lista, a ficha e o pergaminho), que morava no dashboard.html. Os dados são os mesmos, feitos pelos mesmos geradores
   (ranking.py, oscs.py): só a tela mudou de lugar. farol-gestao.js abre a parte e carrega este arquivo, empresas-pedido.js e as telas das entidades (oscs*.js). */
(function(){
"use strict";
const $=id=>document.getElementById(id);
const esc=s=>String(s??"—").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const br=iso=>{if(!iso)return "—";const d=new Date(String(iso).slice(0,10)+"T00:00:00");return isNaN(d)?iso:d.toLocaleDateString("pt-BR");};
/* a janela da ficha: a mesma do painel, criada aqui; as telas das entidades e o pedido também a usam */
if(!$("modal")){const d=document.createElement("dialog");d.id="modal";d.setAttribute("aria-labelledby","m-cab");d.innerHTML='<div class="mcab" id="m-cab"></div><div class="mcorpo" id="m-corpo"></div><div class="mpe"><button type="button">fechar</button></div>';
  d.lastChild.firstChild.onclick=()=>d.close();document.body.appendChild(d);}
/* quem saiu da parte antes de a ficha carregar não a recebe por cima de outra tela */
function abreModal(cab,corpo){if($("fg-emp").hidden)return;$("m-cab").innerHTML=cab;$("m-corpo").innerHTML=corpo;$("m-corpo").scrollTop=0;if(!$("modal").open)$("modal").showModal();}
window.abreModal=abreModal;

/* EMPRESAS QUE PODEM FINANCIAR — reconstruído do zero em 22/09.
   Duas listas, e só duas: quem doa com verba própria e quem direciona imposto. As descobertas
   do Piloto ficam no posto dele, não aqui — esta tela é para decidir a quem pedir, e só entra
   empresa já qualificada. Cada linha carrega o máximo de informação útil sem virar parágrafo,
   e a lista corre na página, sem rolagem interna. */
window.EMP=null;
window.EMPV={lista:"tributaria",pagina:0,q:"",uf:"",porte:"",so:""};
/* Duas listas INDEPENDENTES, cada uma com a sua pontuação. A mesma empresa pode estar nas
   duas, com posição própria em cada: o que a qualifica para direcionar imposto não é o que
   a qualifica para doar do próprio caixa. */
/* CATÁLOGO DE RESERVA. As oito leis são referência estável, não dado de varredura: ficam
   aqui dentro para que a coluna nunca dependa de o arquivo de dados trazê-las. Já houve
   um caso em que uma varredura do CI regenerou o ranking sem esta chave e a coluna da
   destinação tributária ficou vazia — a de doação seguiu, porque lê outro campo. */
const LEIS_PADRAO=[{"chave": "rouanet", "curto": "Rouanet", "nome": "Lei Rouanet", "cor": "#C2185B", "lei": "Lei 8.313/1991", "orgao": "Ministério da Cultura (SALIC)", "teto": "4% do IRPJ devido", "porta": "projeto precisa estar aprovado no SALIC antes de a empresa destinar"}, {"chave": "fia", "curto": "FIA", "nome": "Fundo da Criança e do Adolescente", "cor": "#E8890C", "lei": "Lei 8.069/1990 (ECA)", "orgao": "CMDCA do município", "teto": "1% do IRPJ devido", "porta": "a entidade precisa estar inscrita no CMDCA; a destinação é ao fundo, não à entidade"}, {"chave": "esporte", "curto": "Esporte", "nome": "Lei de Incentivo ao Esporte", "cor": "#1E8E3E", "lei": "Lei 11.438/2006", "orgao": "Ministério do Esporte", "teto": "1% do IRPJ devido", "porta": "projeto aprovado no Ministério do Esporte; inclui paradesporto"}, {"chave": "idoso", "curto": "Idoso", "nome": "Fundo do Idoso", "cor": "#8E24AA", "lei": "Lei 12.213/2010", "orgao": "Conselho Municipal do Idoso", "teto": "1% do IRPJ devido", "porta": "inscrição no conselho do idoso; destinação ao fundo municipal"}, {"chave": "pronon", "curto": "PRONON", "nome": "PRONON", "cor": "#D2492A", "lei": "Lei 12.715/2012", "orgao": "Ministério da Saúde", "teto": "1% do IRPJ devido", "porta": "projeto de atenção oncológica credenciado no Ministério da Saúde"}, {"chave": "pronas", "curto": "PRONAS", "nome": "PRONAS/PCD", "cor": "#00838F", "lei": "Lei 12.715/2012", "orgao": "Ministério da Saúde", "teto": "1% do IRPJ devido", "porta": "projeto de reabilitação ou inclusão da pessoa com deficiência credenciado"}, {"chave": "goyazes", "curto": "Goyazes", "nome": "Fundo de Cultura de Goiás (Goyazes)", "cor": "#0B4EA2", "lei": "Lei estadual 15.633/2006", "orgao": "Secult-GO", "teto": "conforme edital estadual", "porta": "seleção por edital estadual; alcance restrito a Goiás"}, {"chave": "pat", "curto": "PAT", "nome": "Programa de Alimentação do Trabalhador", "cor": "#6D4C41", "lei": "Lei 6.321/1976", "orgao": "Ministério do Trabalho", "teto": "dedução sobre despesa", "porta": "benefício do próprio quadro de empregados; não financia projeto externo"}];
function leis(R){ const c=(R&&R.catalogo_de_leis)||[]; return c.length?c:LEIS_PADRAO; }
const LISTAS={
  tributaria:{rot:"Destinação tributária",cor:"#1E7E4B",fundo:"#EAF6EF",cat:"destinacao_tributaria",
    origem:"destinação tributária",
    sub:"imposto que a empresa já deve ao fisco e escolhe para onde vai — não sai do caixa dela. O pedido vai ao setor fiscal ou à contabilidade, depende de Lucro Real e tem teto por lei."},
  doadoras:{rot:"Doação e patrocínio",cor:"#0B4EA2",fundo:"#EFF5FD",cat:"patrocinio_privado",
    origem:"doação e patrocínio",
    sub:"dinheiro do próprio bolso: patrocínio de evento, projeto social, verba de marketing no terceiro setor. O pedido vai ao marketing, ao instituto ou à diretoria, e a conversa é de contrapartida."}};

function _din(v){ v=Number(v||0);
  if(v>=1e9)return "R$ "+(v/1e9).toFixed(1).replace(".",",")+" bi";
  if(v>=1e6)return "R$ "+(v/1e6).toFixed(1).replace(".",",")+" mi";
  if(v>=1e3)return "R$ "+Math.round(v/1e3)+" mil";
  return "R$ "+Math.round(v); }
function _fx(a,b){ return b?_din(a)+" a "+_din(b):""; }
const CRIT_COR={valor:"#0B4EA2",continuidade:"#1E8E3E",causas:"#E8890C",programa:"#8E24AA",goias:"#00838F"};
const CRIT_CURTO={valor:"Valor",continuidade:"Anos",causas:"Causas",programa:"Programa",goias:"Em Goiás"};
function _corCrit(k){ return CRIT_COR[k]||"#5B7A9E"; }
/* 24/12/2026 (titular): a opção ESG, a mesma nas duas listas. Sem pesquisa, sem etiqueta; site não lido fica branco (R45). Verde #00FF00 só para o ESG declarado; laranja para «cabe criar». */
const ESG_OPC=[["ESG declarado","sim"],["cabe criar ESG","criar"],["ESG não verificado","cinza"]];
function _tagEsg(e){ const g=e.esg; if(!g||!g.opcao) return ""; const c=(ESG_OPC.find(o=>o[0]===g.opcao)||["","cinza"])[1];
  return `<i class="ep-tag-esg ${c}" title="${esc(g.resumo||g.tipo||g.achado||"")}">${esc(g.opcao)}</i>`; }
function _curtoCrit(k){ return CRIT_CURTO[k]||k; }
function _curto(n){ return String(n||"")
  .replace("Fundo da Criança e do Adolescente","FIA · criança")
  .replace("Lei de Incentivo ao Esporte","Lei do Esporte")
  .replace("Fundo de Cultura de Goiás (Goyazes)","Goyazes")
  .replace("Programa de Alimentação do Trabalhador","PAT"); }
function _capital(v){ const n=Number(String(v||"").replace(/[^\d]/g,"")); return n?_din(n):""; }

window.carregaEmpresas=async function(){ if(window.EMP)return window.EMP;
  // são 27 MB, refeitos poucas vezes por dia: o navegador confere com o servidor (ETag) e só baixa de novo se mudou
  for(let i=0;i<2&&!window.EMP;i++){ try{ const r=await fetch("dados/ranking_apoiadores.json",{cache:"no-cache"}); if(r.ok) window.EMP=await r.json(); }catch(e){} }
  // 24/12/2026: sem o arquivo, a lista diz que não veio; antes, a tela se redesenhava sem parar e travava o painel
  return window.EMP=window.EMP||{empresas:[],erro:true}; };

window.empLista=function(k){ window.EMPV.lista=k; window.EMPV.pagina=0; window.desenhaApoiadores(); };
window.empPagina=function(n){ window.EMPV.pagina=n; window.desenhaApoiadores();
  const c=$("emp-ranking-caixa"); if(c&&c.scrollIntoView)c.scrollIntoView({block:"start"}); };
window.empFiltro=function(c,v){ window.EMPV[c]=v; window.EMPV.pagina=0; window.desenhaApoiadores(); };
window.empLimpa=function(){ window.EMPV.q="";window.EMPV.uf="";window.EMPV.so="";window.EMPV.lei="";window.EMPV.dest="";window.EMPV.nivel="";window.EMPV.esg="";
  window.EMPV.pagina=0; window.desenhaApoiadores(); };

function _filtra(e){ const F=window.EMPV, c=e.cadastro||{}, pt=e.potencial||{};
  if(F.uf && (c.uf||"")!==F.uf) return false;
  // 25/09 (titular): tipo de recurso (lei) e estado de DESTINO do recurso aplicado (estado do projeto que recebeu)
  if(F.nivel && e.nivel!==F.nivel) return false;
  if(F.esg && (e.esg||{}).opcao!==F.esg) return false;
  if(F.lei && !(e.programas||[]).some(p=>p.chave===F.lei && (p.verificado||p.historico))) return false;
  if(F.dest && !(((e.salic||{}).destino||{})[F.dest])) return false;
  if(F.so==="contato" && !(c.telefone||c.email||e.site)) return false;
  if(F.so==="site" && !e.site) return false;   // 24/12/2026 (titular): a opção do site
  if(F.so==="valor" && !pt.apurou) return false;
  if(F.so==="goias" && (c.uf||"")!=="GO") return false;
  if(F.q){ const s=[e.nome,c.razao_social,c.nome_fantasia,c.cnae_principal,c.municipio,e.apoia,e.programa]
      .filter(Boolean).join(" ").toLowerCase();
    if(!s.includes(F.q.toLowerCase())) return false; }
  return true; }

window.desenhaApoiadores=function(){
  const el=$("rank-apoiadores"); if(!el)return;
  if(window.AMCPedidos&&window.AMCPedidos.tela(el,window.EMPV.lista))return;   // 25/12/2026 (R84): as empresas que eram do Farol e os pedidos de recursos
  const cx=$("emp-ranking-caixa"); if(!window.EMP&&cx&&cx.classList.contains("oculto")) return;   // 31/12/2026: 27 MB que só o Ranking usa; ao abrir a aba, AMCEmpresas.mostra chama de novo
  if(!window.EMP){ el.innerHTML='<p class="ep-carrega">Carregando as empresas mapeadas…</p>';
    window.carregaEmpresas().then(()=>window.desenhaApoiadores()); return; }
  const R=window.EMP;
  if(R.erro){ el.innerHTML='<p class="ep-vazio">A lista de empresas não carregou. Confira a internet. <button type="button" class="ep-limpa" onclick="EMP=null;desenhaApoiadores()">Tentar de novo</button></p>'; return; }
  if(!(R.empresas||[]).length){
    el.innerHTML='<p class="ep-vazio">A lista de empresas ainda não foi gerada. Ela aparece aqui assim que o sistema publicar o ranking.</p>'; return; }

  const F=window.EMPV, L=LISTAS[F.lista];
  const daLista=(R.empresas||[]).filter(e=>e.origem===L.origem);
  const cfg=((R.listas||{})[L.cat])||{};
  const filtradas=daLista.filter(_filtra);
  const paginas=[]; for(let i=0;i<filtradas.length;i+=100)
    paginas.push({n:paginas.length+1,de:i+1,ate:Math.min(i+100,filtradas.length)});
  const pg=paginas[F.pagina]||paginas[0]||{n:1,de:1,ate:0};
  const fatia=filtradas.slice(pg.de-1,pg.ate);
  const somaMin=fatia.reduce((s,e)=>s+(((e.potencial||{}).irpj||{}).direcionavel_min||0),0);
  const somaMax=fatia.reduce((s,e)=>s+(((e.potencial||{}).irpj||{}).direcionavel_max||0),0);
  const ufs=[...new Set(daLista.map(e=>(e.cadastro||{}).uf).filter(Boolean))].sort();
  const comValor=fatia.filter(e=>(e.potencial||{}).apurou).length;

   const _quando=R.gerado_em?new Date(R.gerado_em).toLocaleString("pt-BR",{day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit",timeZone:"America/Sao_Paulo"}):"—";
  el.innerHTML=`<div class="meta ep-quando" style="margin:0 0 8px">Dados atualizados em <b>${_quando}</b> (Brasília) — o ranking é refeito todos os dias com o catálogo de incentivos (Rouanet, Goyazes, Lei de Incentivo ao Esporte, PRONON, PRONAS…).</div>
  <section class="ep" style="--c:${L.cor};--f:${L.fundo}">
    <div class="ep-abas" role="tablist">
      ${Object.entries(LISTAS).map(([k,v])=>{const n=(R.empresas||[]).filter(e=>e.origem===v.origem).length;
        return `<button role="tab" aria-selected="${k===F.lista}" class="ep-aba ${k===F.lista?"on":""}"
          style="--ac:${v.cor}" onclick="empLista('${k}')"><span>${esc(v.rot)}</span><b>${n}</b></button>`;}).join("")}${window.AMCPedidos?window.AMCPedidos.abas(F.lista):""}
    </div>
    <p class="ep-sub">${esc(L.sub)}</p>

    <div class="ep-resumo">
      <div><span class="ep-rot">Nesta página</span><b>${fatia.length}</b><small>de ${filtradas.length} na lista${filtradas.length!==daLista.length?` (${daLista.length} sem filtro)`:""}</small></div>
      ${somaMax?`<div><span class="ep-rot">IRPJ direcionável por ano</span><b class="ep-din">${_fx(somaMin,somaMax)}</b><small>estimado em ${comValor} das ${fatia.length}</small></div>`:""}
      <div><span class="ep-rot">Nota média desta página</span><b>${Math.round(fatia.reduce((s,e)=>s+(e.pontos_lista||0),0)/(fatia.length||1))}</b><small>de ${cfg.teto||100} possíveis nos critérios desta lista</small></div>
      <div><span class="ep-rot">Dados levantados</span><b class="ep-conf">${Math.round((cfg.confianca_media||0)*100)}%</b><small>dos critérios têm dado; o resto aparece como não levantado</small></div>
    </div>

    ${(cfg.criterios||[]).length?`<details class="ep-crit"><summary>Como esta lista é pontuada — ${(cfg.criterios||[]).length} critérios, ${cfg.teto} pontos</summary>
      <table class="ep-crit-t"><tbody>${(cfg.criterios||[]).map(c=>`<tr><td class=p>${c.peso}</td><td class=r>${esc(c.rotulo)}</td><td class=q>${esc(c.porque)}</td></tr>`).join("")}</tbody></table>
      ${(cfg.criterios_sem_dado||[]).length?`<p class="ep-crit-f"><b>Ainda sem dado em parte das empresas:</b> ${(cfg.criterios_sem_dado||[]).join(" · ")}. Um critério sem dado não vira zero: fica como <i>não levantado</i>, e a nota carrega essa ressalva.</p>`:""}
    </details>`:""}
    <div class="ep-filtros">
      <input id="ep-q" class="ep-campo" placeholder="nome, razão social, atividade ou cidade" value="${esc(F.q)}">
      <select id="ep-uf" class="ep-sel"><option value="">todos os estados (sede)</option>${ufs.map(u=>`<option ${F.uf===u?"selected":""} value="${esc(u)}">${esc(u)}</option>`).join("")}</select>
      <select id="ep-nivel" class="ep-sel" onchange="EMPV.nivel=this.value;EMPV.pagina=0;desenhaApoiadores()"><option value="">todos os níveis</option>${["Parceira social","Destinadora ativa","Destinadora eventual","Potencial","A prospectar"].map(n=>`<option ${F.nivel===n?"selected":""} value="${n}">${n}${(R.niveis||{})[n]!=null?" ("+R.niveis[n]+")":""}</option>`).join("")}</select>
      <select id="ep-lei" class="ep-sel" onchange="EMPV.lei=this.value;EMPV.pagina=0;desenhaApoiadores()"><option value="">todos os tipos de recurso</option>${(R.catalogo_de_leis||[]).map(l=>`<option ${F.lei===l.chave?"selected":""} value="${esc(l.chave)}">${esc(l.curto||l.nome)}</option>`).join("")}</select>
      <select id="ep-dest" class="ep-sel" onchange="EMPV.dest=this.value;EMPV.pagina=0;desenhaApoiadores()"><option value="">qualquer estado de destino</option>${(R.estados_de_destino||[]).map(u=>`<option ${F.dest===u?"selected":""} value="${esc(u)}">destino: ${esc(u)}</option>`).join("")}</select>
      <select id="ep-esg" class="ep-sel" aria-label="ESG da empresa" onchange="empFiltro('esg',this.value)"><option value="">ESG: todas</option>${ESG_OPC.map(([o])=>`<option ${F.esg===o?"selected":""} value="${o}">${o} (${daLista.filter(e=>(e.esg||{}).opcao===o).length})</option>`).join("")}</select>
      <select id="ep-so" class="ep-sel"><option value="">todas</option>
        <option ${F.so==="contato"?"selected":""} value="contato">com contato</option>
        <option ${F.so==="site"?"selected":""} value="site">com site</option>
        <option ${F.so==="valor"?"selected":""} value="valor">com valor estimado</option>
        <option ${F.so==="goias"?"selected":""} value="goias">só de Goiás</option></select>
      ${(F.q||F.uf||F.so||F.lei||F.dest||F.nivel||F.esg)?`<button class="ep-limpa" onclick="empLimpa()">limpar filtros</button>`:""}
    </div>


    <div class="ep-cab" aria-hidden="true">
      <span>#</span><span>Empresa</span><span>${F.lista==="tributaria"?"Já destinou por":"Como apoia"}</span>
      <span class="ep-meio">ESG</span><span class="ep-meio">Nota social</span><span>${F.lista==="tributaria"?"Pode direcionar":"Levantado"}</span><span>Contato</span>${window.AMCPedidos?'<span class="ep-pedc">Pedido</span>':""}</div>


    <ol class="ep-lista" start="${pg.de}">
    ${fatia.map(e=>{const c=e.cadastro||{}, pt=e.potencial||{}, ir=pt.irpj||{};
      const contato=e.site?{h:e.site,t:"site",e:true}
        :c.email?{h:"mailto:"+c.email,t:c.email,e:false}
        :c.telefone?{h:"tel:"+String(c.telefone).replace(/\D/g,""),t:String(c.telefone),e:false}:null;
      return `<li class="ep-l" tabindex="0" role="button" aria-label="abrir ficha de ${esc(e.nome)}, ${e.n_na_lista}ª da lista"
        onclick="fichaEmpresa('${esc(e.uid)}')" onkeydown="if(event.target===this&&(event.key==='Enter'||event.key===' ')){event.preventDefault();fichaEmpresa('${esc(e.uid)}')}">
        <span class="ep-pos">${e.n_na_lista||e.posicao}</span>
        <span class="ep-nome"><b>${esc(e.nome)}</b>${e.nivel?`<i class="ep-nivel n${e.nivel_ordem||5}" title="${esc((e.pontuacao||{}).porque||"")}">${esc(e.nivel)}</i>`:""}${c.cnpj?`<small>${esc(c.cnpj)}</small>`:`<small class="ep-falta">CNPJ a levantar</small>`}</span>
        <span class="ep-prog">${(()=>{const C=(e.pontuacao||{}).componentes||{};
          if(F.lista==="tributaria"){
            // TODAS as leis sempre à vista: colorida quando há destinação registrada,
            // apagada quando não há. Assim a linha mostra o que existe E o que falta.
            const meus={}; (e.programas||[]).forEach(p=>meus[p.chave]=p);
            return leis(R).map(L=>{const m=meus[L.chave];
              const cls=!m?"nao":((m.verificado||m.historico)?"fez":"nao");   // aceso = participou; cinza = não participou
              const t=!m?`${L.nome} — nenhuma destinação registrada. ${L.lei} · ${L.orgao} · até ${L.teto}`
                       :`${L.nome} — ${m.verificado?"VERIFICADO em fonte oficial: "+(m.prova||""):m.historico?"já destinou":"citado, a confirmar"}. ${L.lei} · ${L.orgao} · até ${L.teto}. Como se entra: ${L.porta}`;
              return `<i class="ep-lei ${cls}" style="--lc:${L.cor}" title="${esc(t)}">${esc(L.curto)}</i>`;}).join("");
          }
          return (cfg.criterios||[]).map(c=>`<i class="ep-lei ${C[c.chave]?"fez":"nao"}" style="--lc:${_corCrit(c.chave)}"
            title="${esc(c.rotulo)}: ${C[c.chave]||0} de ${c.peso}. ${esc(c.porque)}">${esc(_curtoCrit(c.chave))}</i>`).join("");
          })()}</span>
        <span class="ep-cesg">${_tagEsg(e)||'<em title="ninguém pesquisou o ESG desta empresa ainda">–</em>'}</span>
        <span class="ep-esg" title="impacto social: ${esc((e.pontuacao||{}).porque||"")}"><b>${e.pontos_lista??0}</b>
          <small>${(e.pontuacao||{}).base??"–"} de 100 · ${esc(e.nivel||"—")}</small></span>
        <span class="ep-valor">${F.lista==="tributaria"
          ? (pt.apurou?`<b>${_fx(ir.direcionavel_min,ir.direcionavel_max)}</b><small>${ir.teto_pct}% do IRPJ</small>`
                      :`<em>${esc((pt.motivo||"sem estimativa").split("—")[0].trim().slice(0,34))}</em>`)
          : `<b class="ep-conf">${5-((e.pontuacao||{}).a_pesquisar||[]).length}/5</b>`}</span>
        <span class="ep-ct">${contato
          ? `<a href="${esc(contato.h)}"${contato.e?' target="_blank" rel="noopener noreferrer"':""} onclick="event.stopPropagation()">${esc(contato.t)}</a>`
          : `<em>a levantar</em>`}</span>
        ${window.AMCPedidos?`<span class="ep-ped">${window.AMCPedidos.botao(e)}</span>`:""}
      </li>`;}).join("")}
    </ol>
    ${paginas.length>1?(()=>{const atual=F.pagina, ult=paginas.length-1;   /* 01/11/2026: a paginação compacta, abaixo da lista */
      const mostra=[...new Set([0,1,2,atual-2,atual-1,atual,atual+1,atual+2,ult])].filter(i=>i>=0&&i<=ult).sort((a,b)=>a-b);
      let html="", ant=-1; mostra.forEach(i=>{ if(i-ant>1) html+=`<span class="ep-rot">…</span>`; const x=paginas[i];
        html+=`<button class="ep-pg ${i===atual?"on":""}" onclick="empPagina(${i})" title="empresas ${x.de} a ${x.ate}"><b>${x.de}–${x.ate}</b></button>`; ant=i; });
      return `<nav class="ep-paginas" aria-label="Páginas do ranking"><button class="ep-pg" ${atual?"":"disabled"} onclick="empPagina(${Math.max(0,atual-1)})">Anterior</button>${html}<span class="ep-rot">${paginas.length} páginas</span><button class="ep-pg" ${atual<ult?"":"disabled"} onclick="empPagina(${Math.min(ult,atual+1)})">Próxima</button></nav>`;})():""}
    ${!fatia.length?`<p class="ep-vazio">Nenhuma empresa desta lista passa pelos filtros. ${(F.q||F.uf||F.porte||F.so||F.esg)?'<button class="ep-limpa" onclick="empLimpa()">Limpar filtros</button>':""}</p>`:""}
    <p class="ep-pe"><b>A nota mede o impacto social comprovado, igual nas duas listas:</b> o dinheiro em projetos sociais (30), a continuidade (20), as causas apoiadas (15), o programa social próprio (20) e o projeto em Goiás (15). O ICMS, o porte e o cadastro não dão ponto. O valor que a empresa pode direcionar é estimado e não entra na nota.</p>
  </section>`;

  const q=$("ep-q"); if(q){ q.oninput=()=>{clearTimeout(window._epT);window._epT=setTimeout(()=>empFiltro("q",q.value),250);};
    if(F.q){ q.focus({preventScroll:true}); q.setSelectionRange(q.value.length,q.value.length); } }
  const uf=$("ep-uf"); if(uf)uf.onchange=()=>empFiltro("uf",uf.value);
  const pt=$("ep-pt"); if(pt)pt.onchange=()=>empFiltro("porte",pt.value);
  const so=$("ep-so"); if(so)so.onchange=()=>empFiltro("so",so.value);
};

// 24/12/2026 (titular: «inclua no cadastro de contato de cada a opção do site»): o site em toda ficha, com o que falta dito
const _siteUrl=window._siteUrl=e=>{const s=String(e.site||"").trim(); return /^https?:\/\//i.test(s)?s:/^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(s)?"https://"+s:"";};
function _siteHtml(e){
  const s=((e.porte_fiscal||{}).site)||{}, u=_siteUrl(e);
  if(u) return `<div class="rel-linha"><b>Site:</b> <a href="${esc(u)}" target=_blank rel="noopener noreferrer">${esc(u)}</a>${s.abertura&&s.endereco===e.site?` <span class=meta>(${esc(s.abertura)})</span>`:""}</div>`;
  const falta=s.endereco?`a confirmar se é da empresa: ${s.endereco}`:s.situacao==="procurado e não localizado"?"procurado em 24/12/2026 e não localizado":"a levantar";
  return `<div class="rel-linha"><b>Site:</b> <span class=meta>${esc(falta)}</span></div>`;
}
// 24/12/2026 (titular): a receita e os impostos; o publicado e a estimativa nossa nunca se misturam
function _porteHtml(p){
  if(!p||!p.receita) return "";
  const r=p.receita, i=p.impostos||{}, d=p.destinacao||{}, pub=r.tipo==="publicada";
  const v=x=>x>0?_din(x):"R$ 0", fx=a=>!a?"":a[0]===a[1]?v(a[0])+(a[0]>0?" (do balanço)":""):`${v(a[0])} a ${v(a[1])}`;
  const fonte=/^https?:\/\//i.test(r.fonte||"")?` · <a href="${esc(r.fonte)}" target=_blank rel="noopener noreferrer">fonte</a>`:"";
  const L=(n,x)=>x?`<tr><td>${n}</td><td class=v>${x}</td></tr>`:"", l=(n,x)=>x?`<div class="rel-linha"><b>${n}:</b> ${esc(String(x))}</div>`:"";
  return `<div class="ep-conta" style="margin-top:10px">
    <span class="ep-rot">Receita por ano · ${pub?"publicada":"estimativa nossa"}</span>
    <div class="ep-conta-v">${pub?_din(r.valor):`${_din(r.min)} a ${_din(r.max)}`}</div>
    <div class=meta>${pub?`${esc(r.o_que_mede||"receita")} de ${esc(String(r.ano||""))}${r.confianca?" · "+esc(r.confianca):""}`:`valor central ${_din(r.valor)} · confiança ${esc(r.confianca||"baixa")} · ${esc(r.como||"")}`}${fonte}</div>
    <span class="ep-rot" style="display:block;margin-top:10px">Impostos por ano · faixa estimada por nós</span>
    <table class="ep-leis"><tbody>${L("ICMS pago a Goiás",fx(i.icms_goias))}${L("IRPJ e CSLL",fx(i.irpj_csll))}${L("PIS e Cofins",fx(i.pis_cofins))}${L("ISS",fx(i.iss))}${L("<b>Total</b>",fx(i.total))}</tbody></table>
    ${l("O que o balanço publicou",i.publicado)}
    <details class="ep-como"><summary>De onde veio cada imposto</summary><p>${esc(i.como||"")}. O imposto pago por empresa é sigiloso; a faixa serve só de ordem de grandeza.</p></details>
    <span class="ep-rot" style="display:block;margin-top:10px">O que oferecer a ela</span>
    ${l("Caminho",d.caminho)}${l("Doação direta, limite estimado em 2027",d.doacao_direta_2027?_din(d.doacao_direta_2027):"")}
    ${l("Já deduziu para fins sociais em 2023",d.deduzido_2023_por_lei)}${l("Leis que não usou em 2023",d.leis_nao_usadas_2023)}${l("Anos em que destinou imposto",d.anos)}
    ${l("Projetos apoiados no Goyazes",d.goyazes_projetos?`${d.goyazes_projetos}${d.goyazes_edicoes?", em "+d.goyazes_edicoes:""}`:"")}${l("Posição no ICMS de Goiás em 2025",d.icms_posicao_2025?d.icms_posicao_2025+"ª das 500 maiores":"")}
    ${l("Incentivo de ICMS",d.incentivo_icms)}${l("FCO aprovado",d.fco?_din(d.fco):"")}
  </div>`;
}

window.fichaEmpresa=async function(uid,opc){
  const R=window.EMP||{}, e=(R.empresas||[]).find(x=>x.uid===uid); if(!e)return;
  // 01/11/2026 (titular): a empresa no popup "Pergaminho"; sem 3D (ou no botão "Ficha completa"), a ficha de hoje
  if(!(opc&&opc.classico)&&window.abrirPergaminhoEmpresa){ try{ if(await window.abrirPergaminhoEmpresa(e)) return; }catch(x){} }
  const _hist=e.salic?await historicoRouanet((e.cadastro||{}).cnpj):null;
  const c=e.cadastro||{}, pt=e.potencial||{}, ir=pt.irpj||{};
  const L=Object.values(LISTAS).find(v=>v.origem===e.origem)||LISTAS.doadoras;
  const li=(r,v)=>v?`<div class="rel-linha"><b>${r}:</b> ${esc(String(v))}</div>`:"";
  // 29/09 (titular): DOSSIÊ INVESTIGATIVO do Interceptador — composição, contatos, projetos e atuação no terceiro setor
  if(!window._DOSS){ try{ const r=await fetch("dados/dossies_empresas.json"); window._DOSS=r.ok?await r.json():{itens:[]}; }catch(x){ window._DOSS={itens:[]}; } }
  const _c8=String(c.cnpj||"").replace(/\D/g,"").slice(0,8);
  const DZ=((window._DOSS||{}).itens||[]).find(d=>(_c8&&String(d.cnpj||"").slice(0,8)===_c8)||String(d.nome||"").toLowerCase()===String(e.nome||"").toLowerCase());
  const dossHtml=DZ?`<div class="doss"><div class="doss-t">Dossiê investigativo <span class=meta>· Piloto - Interceptador · ${br(String(DZ.em||"").slice(0,10))} · completude ${DZ.completude??0}/6</span></div>
      ${DZ.resumo?`<div style="margin-bottom:4px">${esc(DZ.resumo)}</div>`:""}
      ${DZ.socios?`<div class="rel-linha"><b>Sócios e administradores:</b> ${DZ.socios}</div>`:""}
      ${DZ.contatos?`<div class="rel-linha"><b>Contatos:</b> ${[...(DZ.contatos.telefones||[]),DZ.contatos.email,DZ.contatos.site].filter(Boolean).map(x=>esc(String(x))).join(" · ")||"—"}${DZ.contatos.endereco?" · "+esc(DZ.contatos.endereco):""}</div>`:""}
      ${(DZ.projetos||[]).length?`<div class="rel-linha"><b>Projetos e incentivos verificados:</b> ${DZ.projetos.map(p=>`${esc(p.mecanismo)}${p.anos?" ("+esc(String(p.anos))+")":""}`).join(" · ")}</div>`:""}
      <div class=meta>${DZ.atua===true?"atua no terceiro setor":DZ.atua===false?"sem atuação social identificada no site":""}</div></div>`
    :`<div class="doss"><div class="doss-t">Dossiê investigativo</div><div class=meta>ainda não elaborado — as empresas de Goiás do cadastro entram na fila do Interceptador logo depois das missões especiais</div></div>`;
  abreModal(
   `<h3 style="margin:0">${esc(e.nome)}</h3>
    <div class=meta><span class="ep-selo" style="background:${L.cor}">${esc(L.rot)}</span>posição ${e.posicao}${c.uf?" · "+esc(c.uf):""}${_tagEsg(e)}</div>`,
   `<div class="rel-janela">${window.AMCPedidos?window.AMCPedidos.bloco(e):""}${dossHtml}
      ${pt.apurou?`<div class="ep-conta">
        <span class="ep-rot">Pode direcionar por ano</span>
        <div class="ep-conta-v">${_fx(ir.direcionavel_min,ir.direcionavel_max)}</div>
        <table class="ep-leis"><tbody>${Object.values(ir.por_lei||{}).map(l=>
          `<tr><td>${esc(l.nome)}</td><td class=p>${l.limite_pct}%</td><td class=v>${_fx(l.min,l.max)}</td><td class=s>${esc(l.serve_para)}</td></tr>`).join("")}</tbody></table>
        <details class="ep-como"><summary>Como se chegou a esses valores</summary>
          ${pt.passos?`<ol>${pt.passos.map(x=>`<li>${esc(x)}</li>`).join("")}</ol>`:`<ol><li>${esc(pt.base_do_calculo)}</li>
            <li>faturamento estimado de ${_din(pt.faturamento.min)} a ${_din(pt.faturamento.max)} por ano</li>
            <li>margem de ${pt.margem_usada_pct}% → lucro de ${_din(pt.lucro_estimado.min)} a ${_din(pt.lucro_estimado.max)}</li>
            <li>IRPJ devido de ${_din(ir.devido_min)} a ${_din(ir.devido_max)}, somando 15% mais o adicional de 10% sobre o que passa de R$ 240 mil</li>
            <li>até ${ir.teto_pct}% disso pode ir para as leis de incentivo</li></ol>`}
          <p>${esc(pt.aviso)}</p></details>
        <p class="ep-icms"><b>ICMS:</b> ${esc(pt.icms.porque)}</p>
      </div>`:`<div class="ep-conta sem"><b>Sem estimativa de valor.</b> ${esc(pt.motivo||"dados do cadastro insuficientes")}.</div>`}
      ${_porteHtml(e.porte_fiscal)}
      ${(()=>{const P=e.pontuacao||{}, C=P.componentes, crit=(((R.listas||{})[L.cat]||{}).criterios)||[]; if(!C||!crit.length) return "";
        // R74 (titular, 24/12/2026): a nota é o impacto social comprovado. Três estados: pontuou; verificado, não tem; falta pesquisar
        const diz=String(P.porque||"").split(" · "), falta=P.a_pesquisar||[];
        const item=(c,i)=>{const n=C[c.chave]||0, t=n?"fez":falta.includes(c.chave)?"sem":"nao";
          return `<div class="ep-nt ${t}"><span class="ep-nt-ico" aria-hidden="true">${n?"&#10003;":t==="sem"?"?":"&#8722;"}</span>
            <span class="ep-nt-txt"><b>${esc(c.rotulo)}</b><small>${esc(c.porque)}</small></span>
            <span class="ep-nt-val">${esc(String(diz[i]||"").replace(/: \d+$/,""))}</span><span class="ep-nt-pt">${n?`+${n} de ${c.peso}`:`<i>0</i> de ${c.peso}`}</span></div>`;};
        return `<div class="fdoc-t" style="margin-top:4px">Nota de impacto social: ${e.pontos_lista??0} de 100 <span class=meta>· só chega a 100 quem tem o máximo nos cinco critérios</span></div>
          ${e.porta_de_entrada?`<div class=meta style="margin-bottom:8px"><b>Porta de entrada:</b> ${esc(e.porta_de_entrada)}</div>`:""}
          <div class="ep-nt-bloco">${crit.map(item).join("")}</div>
          ${falta.length?`<p class="ep-crit-f">${falta.length===1?"Um critério ainda não foi pesquisado":falta.length+" critérios ainda não foram pesquisados"}: a nota pode subir quando o Eldorado pesquisar a empresa.</p>`:""}`;})()}
      ${(()=>{const meus={};(e.programas||[]).forEach(x=>meus[x.chave]=x);
        const cat=leis(R); if(!cat.length)return "";
        const com=cat.filter(L=>meus[L.chave]), sem=cat.filter(L=>!meus[L.chave]);
        return `<div class="ep-progs" style="margin-top:14px">
          <div class="ep-progs-t">Programas de incentivo
            <span class=meta>${com.length} com registro · ${sem.length} sem registro</span></div>
          ${com.map(L=>{const m=meus[L.chave];return `<div class="ep-prog-l ${m.historico?"fez":"cit"}" style="--lc:${L.cor}">
            <div class="ep-prog-c"><b style="color:${L.cor}">${esc(L.nome)}</b><span class="ep-prog-s">${m.historico?"já destinou":"citado — a confirmar"}</span></div>
            <div class="ep-prog-d"><span>${esc(L.lei)}</span><span>${esc(L.orgao)}</span><span>até ${esc(L.teto)}</span></div>
            <div class="ep-prog-p"><b>Como se entra:</b> ${esc(L.porta)}</div>
            ${m.prova?`<div class="ep-prog-e">${esc(m.prova)}</div>`:""}</div>`;}).join("")}
          ${sem.length?`<div class="ep-progs-sem"><b>Sem registro de destinação:</b>
            ${sem.map(L=>`<i class="ep-lei nao" style="--lc:${L.cor}" title="${esc(L.nome)} · ${esc(L.lei)} · ${esc(L.orgao)} · até ${esc(L.teto)}. Como se entra: ${esc(L.porta)}">${esc(L.curto)}</i>`).join("")}
            <p>Não quer dizer que a empresa não possa: quer dizer que não achamos registro público. Cada uma tem teto próprio e soma ao que ela já faz.</p></div>`:""}
        </div>`;})()}
      ${false?`<div class="ep-progs">
        ${(e.programas||[]).map(pr=>`<div class="ep-prog-l ${pr.historico?"fez":"cit"}">
          <div class="ep-prog-c"><b>${esc(pr.nome)}</b><span class="ep-prog-s">${pr.verificado?"verificado em fonte oficial ("+esc(pr.fonte||"")+")":pr.historico?"já destinou":"citado — a confirmar"}</span></div>
          <div class="ep-prog-d"><span>${esc(pr.lei)}</span><span>${esc(pr.orgao)}</span><span>até ${esc(pr.teto)}</span></div>
          <div class="ep-prog-p"><b>Como se entra:</b> ${esc(pr.porta)}</div>
          ${pr.prova?`<div class="ep-prog-e">${esc(pr.prova)}</div>`:""}</div>`).join("")}
      </div>`:""}
      ${e.tambem_em?`<div class="ep-dupla-box"><b>Esta empresa também está na outra lista</b>
        <p>Aparece em <b>${esc(e.tambem_em.lista==="destinacao_tributaria"?"Destinação tributária":"Doação e patrocínio")}</b>, na ${e.tambem_em.posicao}ª posição de lá. São caminhos diferentes e podem ser pedidos separadamente — um pelo setor fiscal, outro pelo marketing.</p></div>`:""}
      <div class="fdoc-t" style="margin-top:14px">Identificação</div>
      ${li("Razão social",c.razao_social)}${li("Nome fantasia",c.nome_fantasia)}${li("CNPJ",c.cnpj)}
      ${li("Atividade principal",(c.cnae_codigo?c.cnae_codigo+" — ":"")+(c.cnae_principal||""))}
      ${(c.cnaes_secundarios||[]).length?`<div class="rel-linha"><b>Outras atividades:</b> ${(c.cnaes_secundarios||[]).map(esc).join(" · ")}</div>`:""}
      ${li("Natureza jurídica",c.natureza_juridica)}${li("Porte",c.porte)}${li("Situação cadastral",c.situacao)}
      ${li("Capital social",_capital(c.capital_social))}${li("Início de atividade",c.abertura)}
      ${li("Município",[c.municipio,c.uf].filter(Boolean).join("/"))}${li("Endereço",c.endereco)}
      <div class="fdoc-t" style="margin-top:14px">Como chegar até ela</div>
      ${_siteHtml(e)}${li("Telefone",c.telefone)}${li("E-mail",c.email)}
      ${!(c.telefone||c.email||e.site)?`<div class="rel-linha meta">Nenhum contato no cadastro. O primeiro passo é levantar o canal de responsabilidade social no site da empresa.</div>`:""}
      ${(c.qsa||[]).length?`<div class="fdoc-t" style="margin-top:14px">Quem responde pela empresa</div>
        <ul class="rel-lista">${(c.qsa||[]).map(s=>`<li>${esc(s.nome)}${s.qualificacao?` — <span class=meta>${esc(s.qualificacao)}</span>`:""}</li>`).join("")}</ul>`:""}
      ${(e.por||[]).length?`<div class="fdoc-t" style="margin-top:14px">Por que está nesta lista</div>
        <ul class="rel-lista">${(e.por||[]).slice(0,8).map(x=>`<li>${esc(String(x))}</li>`).join("")}</ul>`:""}
      ${(e.programa||e.apoia||e.via_de_entrada||e.endereco_da_porta)?`<div class="fdoc-t" style="margin-top:14px">Investimento social conhecido</div>${li("Programa",e.programa)}${li("Apoia",e.apoia)}${li("Via de entrada",e.via_de_entrada)}${li("Onde pedir",e.endereco_da_porta)}`:""}
      ${e.esg?`<div class="fdoc-t" style="margin-top:14px">ESG ${_tagEsg(e)}</div>
        ${li("O que foi encontrado",(e.esg.achado||"")+(e.esg.tipo?" ("+e.esg.tipo+")":""))}${li("Resumo",e.esg.resumo)}
        ${/^https?:\/\/\S+$/.test(e.esg.prova||"")?`<div class="rel-linha"><b>Prova:</b> <a href="${esc(e.esg.prova)}" target=_blank rel="noopener noreferrer">${esc(e.esg.prova)}</a></div>`:li("Prova",e.esg.prova)}
        ${li("Como abordar",e.esg.argumento)}${li("Pesquisado em",br(String(e.esg.em||"").slice(0,10)))}`:""}
      <div class="ep-futuro"><b>Relatório completo desta empresa</b>
        <p>Quem decide, projetos já apoiados e contatos diretos entram aqui quando você enviar o material.</p>
        ${(c.a_completar||[]).length?`<p class=meta>Ainda falta no cadastro: ${(c.a_completar||[]).join(", ")}.</p>`:""}</div>
      ${htmlHistoricoRouanet(e,_hist)}
    </div>`);
};
window.fichaApoiador=window.fichaEmpresa;   // nome antigo, para não quebrar chamada remanescente

/* HISTÓRICO DE DOAÇÕES (Rouanet) dentro da ficha da empresa (titular, 25/09): as doadoras vivem na lista de
   destinação tributária, não numa segunda lista. O histórico vem em fatias pelo começo do CNPJ
   (dados/doadoras/h/NN.json), carregado só quando a ficha abre. */
const _doaFatias={}; const _brl=v=>"R$ "+Number(v||0).toLocaleString("pt-BR",{maximumFractionDigits:0});
window.historicoRouanet=async function(cnpj){
  const cn=String(cnpj||"").replace(/\D/g,""); if(cn.length<8) return null;
  const f=cn.slice(0,2); if(!_doaFatias[f]){ try{ const r=await fetch(`dados/doadoras/h/${f}.json?v=${Date.now()}`); _doaFatias[f]=r.ok?await r.json():{}; }catch(e){ _doaFatias[f]={}; } }
  return _doaFatias[f][cn]||null;
};
window.htmlHistoricoRouanet=function(e,h){
  const s=e.salic||{}; if(!s.total&&!h) return "";
  const anos=h?Object.entries(h.por_ano):[], mx=Math.max(1,...anos.map(a=>a[1]));
  return `<div class="fdoc-t">Histórico de doações — Lei Rouanet (base pública do SALIC)</div>
    <p><b>Total destinado:</b> ${_brl(s.total)}${(s.anos||[]).length?` · anos: ${s.anos.join(", ")}`:""}</p>`+
    (h?`${anos.map(([a,v])=>`<div style="display:grid;grid-template-columns:44px 1fr 120px;gap:8px;align-items:center;font-size:12px"><span>${a}</span><div class="hist-barra" style="width:${Math.max(2,100*v/mx)}%"></div><span style="text-align:right;font-variant-numeric:tabular-nums">${_brl(v)}</span></div>`).join("")}
        <div class="fdoc-t">Estado de destino do recurso</div><div class="cfg-tags">${Object.entries(h.por_uf_destino||{}).map(([u,v])=>`<span>${esc(u)} · ${_brl(v)}</span>`).join("")||"<span class=meta>sem estado identificado</span>"}</div>
        <div class="fdoc-t">Projetos apoiados (mais recentes)</div><table class="cfg-t"><tbody>${(h.projetos||[]).slice(0,40).map(x=>`<tr><td>${esc(x.data||"")}</td><td>${esc(x.projeto||"PRONAC "+x.pronac)}</td><td>${esc(x.uf||"")}</td><td style="text-align:right;white-space:nowrap">${_brl(x.valor)}</td></tr>`).join("")}</tbody></table>`
      :`<p class=meta>O ano a ano, os projetos apoiados e o estado de destino desta empresa estão sendo coletados no servidor, das maiores doadoras para as menores; aparecem aqui assim que a coleta passar por ela.</p>`);
};

/* ===== A EMPRESA NO PERGAMINHO (titular, 01/11/2026): o popup "Pergaminho" (pergaminho.js/css, carregados só ao abrir) ===== */
(function(){
  // as cópias da formatação da ficha (o bloco do ranking é isolado): o valor em mil, mi, bi; o catálogo de leis dos dados
  const din=v=>{ v=Number(v||0); if(v>=1e9)return "R$ "+(v/1e9).toFixed(1).replace(".",",")+" bi"; if(v>=1e6)return "R$ "+(v/1e6).toFixed(1).replace(".",",")+" mi";
    if(v>=1e3)return "R$ "+Math.round(v/1e3)+" mil"; return "R$ "+Math.round(v); };
  const fx=(a,b)=>b?din(a)+" a "+din(b):"";
  const leisDe=R=>((R&&R.catalogo_de_leis)||[]);
  const corta=(t,n)=>{t=String(t==null?"":t).replace(/\s+/g," ").trim();return t.length>n?t.slice(0,n-1)+"…":t;};
  async function dossie(c){
    if(!window._DOSS){ try{ const r=await fetch("dados/dossies_empresas.json"); window._DOSS=r.ok?await r.json():{itens:[]}; }catch(x){ window._DOSS={itens:[]}; } }
    const c8=String((c||{}).cnpj||"").replace(/\D/g,"").slice(0,8);
    return ((window._DOSS||{}).itens||[]).find(d=>c8&&String(d.cnpj||"").slice(0,8)===c8)||null;
  }
  function conteudo(e,DZ){
    const R=window.EMP||{}, c=e.cadastro||{}, pt=e.potencial||{}, ir=pt.irpj||{};
    const faixa=pt.apurou?fx(ir.direcionavel_min,ir.direcionavel_max):"";
    const meus={}; (e.programas||[]).forEach(p=>meus[p.chave]=p);
    // 01/11/2026: a página do pergaminho comporta poucas linhas: duas, com os nomes curtos das leis
    const lista=a=>a.length>1?a.slice(0,-1).join(", ")+" e "+a[a.length-1]:(a[0]||"");
    const fez=[],nao=[],conf=[]; leisDe(R).forEach(L=>{const m=meus[L.chave],n=L.curto||L.nome; if(!m) nao.push(n); else if(m.verificado||m.historico) fez.push(n); else conf.push(n);});
    const leisTxt=[fez.length?"Já destinou: "+lista(fez):"Nenhuma destinação registrada", nao.length?"Sem registro: "+lista(nao):"", conf.length?"A confirmar: "+lista(conf):""].filter(Boolean).map(x=>corta(x,70));
    // as leis com o mesmo valor numa linha só (o pé da página não comporta uma linha por lei)
    const grupos={}; Object.values(ir.por_lei||{}).forEach(l=>{const mx=Number(l.max||0); if(!mx)return; (grupos[mx]=grupos[mx]||[]).push(l.curto||l.nome||l.lei||"");});
    const ord=Object.keys(grupos).map(Number).sort((a,b)=>b-a), um=ord.filter(v=>grupos[v].length===1);
    const porLei=ord.length?[corta(ord.map(v=>grupos[v].length===1?`${String(grupos[v][0]).replace("Lei ","")} até ${din(v)}`:`${um.length?"outras leis":"cada lei"} até ${din(v)}${grupos[v].length>1?" cada":""}`).join("; ")+".",75)]:[];
    const cont=["Site: "+(e.site||"a levantar"), c.email&&("E-mail: "+c.email), c.telefone&&("Telefone: "+c.telefone)];
    if(DZ&&DZ.contatos){ (DZ.contatos.telefones||[]).slice(0,2).forEach(x=>cont.push("Telefone: "+x)); if(DZ.contatos.email) cont.push("E-mail: "+DZ.contatos.email); }
    if(c.endereco) cont.push("Endereço: "+c.endereco);
    if(DZ&&DZ.socios) cont.push(corta("Sócios e administradores: "+String(DZ.socios).replace(/<[^>]+>/g,""),110));
    else if((c.qsa||[]).length) cont.push("Sócios e administradores: "+c.qsa.map(s=>s.nome).join(", "));
    const contatos=[...new Set(cont.filter(Boolean).map(x=>corta(x,90)))].slice(0,6);
    return {titulo:e.nome,
      capa:{titulo:corta(e.nome,70), linha1:corta(`${e.n_na_lista||e.posicao}ª da lista${e.nivel?" · "+e.nivel:""}${c.uf?" · "+c.uf:""}`,70),
        linha2:faixa?"Até "+din(ir.direcionavel_max)+" por ano":corta(c.cnpj?"CNPJ "+c.cnpj:"CNPJ não divulgado",28), selo:"A.M.C. Jardim América", data:new Date().toISOString()},
      paginas:[
        {kicker:"Apresentação", titulo:corta(e.nome_fantasia||e.nome,60), texto:[
          corta(`CNPJ ${c.cnpj||"não divulgado"} · ${[c.municipio,c.uf].filter(Boolean).join("/")||"local não informado"}`,110),
          corta(`${c.cnae||c.cnae_principal||"Atividade não informada"} · porte ${c.porte||"não informado"}`,140),
          corta(`Nota ${e.pontos_lista??"—"} de 100 na lista${e.nivel?" · nível "+e.nivel:""}${e.esg?" · "+e.esg.opcao:""}.`,100)]},
        {kicker:"Potencial", titulo:"Quanto pode direcionar",
          destaque:{grande:faixa?din(ir.direcionavel_max):"—", legenda:faixa?"por ano · desde "+din(ir.direcionavel_min):corta(pt.motivo||"sem estimativa de valor",50)},
          texto:porLei.length?porLei:[faixa?"Estimativa pelo imposto devido e pelos tetos de cada lei.":"O valor aparece quando o cadastro da empresa tiver os dados necessários."]},
        {kicker:"Leis de incentivo", titulo:"Onde já destinou", itens:leisTxt.slice(0,7)},
        {kicker:"Contato", titulo:"Como chegar à empresa", itens:contatos.length>1||e.site?contatos:["Site: a levantar","Nenhum contato público localizado ainda.","O dossiê do Interceptador completa os contatos."],
          rodape:"Fonte: lista oficial, cadastro da Receita Federal e o dossiê do Interceptador."}]};
  }
  let carga=null, ultimo=null; const ROLO=(window.FAROL_EMP||{}).rolo||["pergaminho.css","pergaminho.js"];
  const script=u=>new Promise((ok,erro)=>{const s=document.createElement("script");s.src=u;s.onload=ok;s.onerror=()=>erro(new Error(u));document.head.appendChild(s);});
  function carregar(){
    if(carga) return carga;
    carga=(async()=>{
      /* R118: no Farol ficam os dados da associação, e nada vem de fora: o 3D é o do giroscópio, e as letras estão em arte/ */[ROLO[0]].forEach(h=>{const l=document.createElement("link");l.rel="stylesheet";l.href=h;document.head.appendChild(l);});
      if(!window.THREE) await script("giroscopio/three.min.js");
      if(!window.THREE.RoomEnvironment) await script("giroscopio/RoomEnvironment.js");
      if(!window.PergaminhoPopup) await script(ROLO[1]);
      window.PergaminhoPopup.start(window.PERGAMINHO_DESIGNS.pergaminho);
      const bar=document.querySelector(".pg-overlay .pg-bar");
      if(bar){ const b=document.createElement("button"); b.type="button"; b.className="pg-btn pg-ficha"; b.textContent="Ficha completa";
        b.onclick=()=>{ const u=ultimo; window.PergaminhoPopup.fechar(); setTimeout(()=>{ if(u&&window.fichaEmpresa) window.fichaEmpresa(u,{classico:true}); },520); };
        bar.appendChild(b);
        // 24/12/2026 (titular): a opção do site da empresa, ao lado da ficha completa
        const s=document.createElement("button"); s.type="button"; s.className="pg-btn pg-site"; s.textContent="Abrir o site"; s.hidden=true;
        s.onclick=()=>{ if(s.dataset.u) window.open(s.dataset.u,"_blank","noopener,noreferrer"); };
        bar.appendChild(s);
        // 25/12/2026 (titular, R84): o pedido de destinação de recursos nasce aqui e vira processo no Farol
        if(window.AMCPedidos){ const p=document.createElement("button"); p.type="button"; p.className="pg-btn pg-pedido"; p.textContent="Pedir recursos";
          p.onclick=()=>{ const u=ultimo; window.PergaminhoPopup.fechar(); setTimeout(()=>{ const x=((window.EMP||{}).empresas||[]).find(y=>y.uid===u); if(x) window.AMCPedidos.pedirDoRanking(x); },520); };
          bar.insertBefore(p,bar.firstChild); } }
      return true;
    })().catch(e=>{carga=null;console.warn("pergaminho indisponível:",e&&e.message);return false;});
    return carga;
  }
  window.abrirPergaminhoEmpresa=async function(e){
    try{ if(!(await carregar())||!window.PergaminhoPopup) return false;
      ultimo=e.uid; const DZ=await dossie(e.cadastro); if($("fg-emp").hidden) return true;
      const s=document.querySelector(".pg-overlay .pg-site"), u=window._siteUrl?window._siteUrl(e):"";
      if(s){ s.hidden=!u; s.dataset.u=u; }
      window.PergaminhoPopup.abrir(conteudo(e,DZ));
      // a proteção: se o rolo não começar a animar em 8 s (máquina sem aceleração 3D), fecha e abre a ficha de hoje
      setTimeout(()=>{ const S=window.PergaminhoPopup._state||{}; if(S.phase==="appear"&&!(S.a>0)){
        const ov=document.querySelector(".pg-overlay"); if(ov){ ov.hidden=true; ov.classList.remove("pg-in"); } S.phase="hidden";
        if(window.fichaEmpresa) window.fichaEmpresa(e.uid,{classico:true}); } },8000);
      return true;
    }catch(x){ console.warn("pergaminho:",x&&x.message); return false; }
  };
  window._pergaminhoConteudo=conteudo;
})();

/* ===== A PARTE: qual das duas telas está à vista, e a ficha de quem chegou pelo endereço ===== */
let lidas=0;
const rolo=()=>{const o=document.querySelector(".pg-overlay");return !!o&&o.getClientRects().length>0;};
window.AMCEmpresas={lendo:rolo,
fecha(){if($("modal").open)$("modal").close();if(rolo()&&window.PergaminhoPopup)window.PergaminhoPopup.fechar();},
mostra(aba,id){
  $("emp-ranking-caixa").classList.toggle("oculto",aba!=="ranking");$("oscs-caixa").classList.toggle("oculto",aba!=="entidades");
  if(aba==="entidades")return window.desenhaOscs();
  if((window.EMP&&window.EMP.erro)||Date.now()-lidas>36e5){window.EMP=null;lidas=Date.now();}                 // depois de uma hora aberta, confere se o ranking mudou
  if(id)return window.AMCPedidos.chega(id==="goias"?"":id);
  window.desenhaApoiadores();
}};
/* quem deixa o Ranking aberto e volta à página depois de uma hora recebe a lista nova (são 27 MB: só na volta, e nunca por cima de uma ficha aberta) */
document.addEventListener("visibilitychange",()=>{
  if(document.hidden||!lidas||Date.now()-lidas<=36e5||$("fg-emp").hidden||$("emp-ranking-caixa").classList.contains("oculto")||$("modal").open||rolo())return;
  window.AMCEmpresas.mostra("ranking");
});
})();
