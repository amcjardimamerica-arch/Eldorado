/* FAROL DE ALEXANDRIA · O PLANO ESCRITO PARA CADA EDITAL (titular, 24/12/2026: «Construir nessa ordem», R78): a resposta a cada critério, os
   números do bairro com fonte e os preços de compras públicas. Só lógica, sem tela. O texto por edital e os números vêm prontos e públicos
   (dados/farol_preparo.json); a experiência, a equipe e o território, do cadastro deste navegador.
   Regra de ouro (R73): nenhum plano afirma experiência, evento ou número que a associação não tenha cadastrado ou que não traga a fonte. */
(function(raiz){
"use strict";
const cheio=v=>Array.isArray(v)?v.length>0:!!String(v==null?"":v).trim();
const norm=t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const linhas=t=>String(t||"").split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
const mil=n=>Math.round(n).toLocaleString("pt-BR"),pct=(a,b)=>b?`${(a/b*100).toLocaleString("pt-BR",{maximumFractionDigits:a/b<.1?1:0})}%`:"",e_=l=>l.length<2?l.join(""):l.slice(0,-1).join(", ")+" e "+l[l.length-1];
const semPonto=t=>String(t||"").trim().replace(/[.;\s]+$/,""),minus=t=>{t=String(t||"").trim();return /^[A-ZÀ-Ú][a-zà-ú ]/.test(t)?t[0].toLowerCase()+t.slice(1):t;};
const semMarca=t=>semPonto(String(t||"").replace(/\s*[\[(]completar[^)\]]*[)\]]/gi,""));

/* ---------- os números do bairro: Censo do IBGE ---------- */
/* os bairros que a associação diz atender; sem isso, os que estão no nome dela; por último, o da sede */
function bairrosDe(est,B){
  if(!B||!B.lista)return [];const p=est.perfil||{},R=est.respostas||{},mun=norm(p.municipio);if(mun&&B.municipio&&mun!==norm(B.municipio))return [];
  const nomes=Object.keys(B.lista).sort((a,b)=>b.length-a.length);
  const acha=t=>{let n=" "+norm(t).replace(/[^a-z0-9]+/g," ")+" ";const s=[];for(const k of nomes){if(k.length<4)continue;for(const v of [k,k.replace(/^setor /,"")])if(v.length>4&&n.includes(` ${v} `)&&(v===k||/\bsetor\b|\bbairro\b/.test(n)||v.includes(" "))){s.push(k);n=n.split(` ${v} `).join(" ");break;}if(s.length>=4)break;}return s;};
  for(const t of [R.territorio_txt,p.bairro,p.razao_social,p.endereco]){const s=cheio(t)?acha(t):[];if(s.length)return s.map(k=>B.lista[k]).filter((x,i,l)=>l.findIndex(y=>(y.cod||y.nome)===(x.cod||x.nome))===i);}return [];}
const FAIXAS=[["i60",/idos|envelhec|60 anos|sozinh/,"pessoas com 60 anos ou mais"],["c14",/crianca|infan|brincar|creche|escolar/,"crianças de 0 a 14 anos"],["j24",/jove|juventude|adolescent/,"adolescentes e jovens de 15 a 24 anos"],
  ["mulheres",/mulher/,"mulheres"],["negros",/negr|racia|afro|quilomb/,"pessoas pretas e pardas"]];
function numerosDoBairro(est,B,m){
  const L=bairrosDe(est,B);if(!L.length)return null;const soma=k=>L.every(x=>x[k]!=null)?L.reduce((s,x)=>s+x[k],0):null,pop=soma("pop");if(!pop)return null;
  const alvo=norm(`${m.publico||""} ${m.problema||""} ${m.nome||""}`),f=FAIXAS.filter(([k,rx])=>rx.test(alvo)&&soma(k)!=null).slice(0,2),nomes=e_(L.map(x=>x.nome)),partes=f.map(([k,,r])=>`${mil(soma(k))} ${r} (${pct(soma(k),pop)})`);
  const dom=soma("dom"),na=soma("nao_alfab");
  // em Goiânia o Censo sai por unidade de planejamento, que leva o nome do bairro: o texto diz isso
  const un=B.unidade?(L.length>1?`As ${B.unidade.replace(/^(\S+?)e\b/,"$1es")} ${nomes} têm, juntas,`:`A ${B.unidade} ${nomes} tem`):L.length>1?`${nomes} têm, juntos,`:`${nomes} tem`;
  let t=`${un} ${mil(pop)} moradores${dom?` em ${mil(dom)} domicílios`:""}`;if(partes.length)t+=`, entre eles ${e_(partes)}`;t+=".";
  if(na&&/alfabetiz|leitura|escola|estud|digital/.test(alvo))t+=` Há ${mil(na)} moradores com 15 anos ou mais que não sabem ler e escrever.`;
  return {texto:`${t} Fonte: ${B.fonte}.`,pop,bairros:L.map(x=>x.nome),fonte:B.fonte,url:B.url};
}

/* ---------- o orçamento com preço de compra pública ---------- */
const chave=t=>norm(t).replace(/[^a-z0-9]+/g," ").trim();
function preco(P,item){return P&&P.itens?P.itens[chave(item)]||P.itens[chave(String(item||"").replace(/\([^()]*\)\s*$/,""))]||null:null;}   // com ou sem a unidade entre parênteses no fim
const ELASTICA=/^(?:hora|encontro|oficina|apresenta|sa[ií]da|di[aá]ria|edi[cç][aã]o|mutir)/;
function orcar(itens,qt,V,P){
  const L=itens.map(([item,un,q,p])=>{const n=qt(q),x=preco(P,item),alvo=V*p/100;if(!x)return {item,un,n,u:Math.floor(alvo/n*100)/100,livre:true};
    const m=ELASTICA.test(un)?Math.max(Math.ceil(n*.5),Math.min(Math.round(n*1.5),Math.round(alvo/x.mediana)))||1:n;return {item,un,n:m,base:n,u:x.mediana,x};});
  const soma=f=>L.filter(f).reduce((s,l)=>s+Math.round(l.n*l.u*100)/100,0);
  for(const l of L)if(l.x&&ELASTICA.test(l.un))while(soma(()=>true)>V&&l.n>Math.max(1,Math.ceil(l.base*.4)))l.n--;
  if(soma(()=>true)>V){L.filter(l=>l.x&&l.x.q1).forEach(l=>{l.u=l.x.q1;});                  // não coube pelo preço do meio: vale o começo da faixa das compras públicas
    for(const l of L)if(l.x&&ELASTICA.test(l.un))while(l.n<l.base&&soma(()=>true)+l.u<=V)l.n++;}
  const fixos=soma(l=>!l.livre),livres=soma(l=>l.livre);if(fixos+livres>V&&livres){const k=Math.max(.45,(V-fixos)/livres);L.filter(l=>l.livre).forEach(l=>{l.u=Math.floor(l.u*k*100)/100;});}
  return {linhas:L,texto:L.map(l=>`${l.item} (${l.un}) | ${l.n} | ${l.u.toFixed(2).replace(".",",")}`).join("\n"),total:soma(()=>true),comPreco:L.filter(l=>l.x).length,passa:soma(()=>true)>V+.5};
}
/* a folha das fontes: cada linha do orçamento com a compra pública que serve de referência */
function fontesDePreco(texto,P,numero,reais){
  if(!P||!P.itens)return {linhas:[],acima:[],sem:[]};const s=[],acima=[],sem=[];
  linhas(texto).map(l=>l.split("|").map(x=>x.trim())).forEach(([item,,v])=>{const x=preco(P,item),u=numero(v);if(!x){sem.push(item);return;}if(u!=null&&u>x.q3*1.1)acima.push(`${item}: ${reais(u)}, e a compra pública típica vai de ${reais(x.q1)} a ${reais(x.q3)}`);
    s.push([item,u==null?"":reais(u),`${reais(x.mediana)} (de ${reais(x.q1)} a ${reais(x.q3)})`,`${x.n} compras de ${x.de} a ${x.ate}${x.descricao?`: ${x.descricao}`:""}`]);});
  return {linhas:s,acima,sem,fonte:P.fonte,url:P.url,em:P.em};
}

/* ---------- a resposta a cada critério ---------- */
/* o texto do servidor chega com as lacunas [BAIRRO], [ASSOCIACAO], [PESSOAS] e [MESES]; aqui elas ganham os dados deste navegador */
function trocar(t,X){return String(t||"").replace(/\[BAIRRO\]/g,X.bairro||"o bairro").replace(/\[ASSOCIACAO\]/g,X.quem).replace(/\[PESSOAS\]/g,X.pessoas).replace(/\[MESES\]/g,X.meses).replace(/\s+([.,;])/g,"$1").replace(/(^|[.!?]\s+)(\p{Ll})/gu,(_,a,b)=>a+b.toUpperCase()).trim();}
function respostas(criterios,X){                                // o que depende do cadastro ou dos números do plano sai da regra, nunca do texto da IA. X: {m,f,pj,est,meus,numeros,ia,quem,bairro,pessoas,meses,orc}
  const {m,f,pj,est,meus}=X,p=est.perfil||{},R=est.respostas||{},prov=x=>(x.provas||[]).length>0,ias=((X.ia||{}).respostas)||[];
  const ev=meus.map(y=>`${semMarca(y.titulo||y.texto)}${y.ano||y.data?` (${y.data?String(y.data).slice(0,4):y.ano})`:""}`);
  const D={
    adequacao:()=>`O projeto trata do objeto do edital: ${minus(semPonto(m.resumo))}. O objetivo é ${minus(semPonto(pj.objetivo))}.`,
    experiencia:()=>ev.length?`${X.quem} já realizou: ${ev.join("; ")}.${meus.some(prov)?" As provas vão anexas.":" [completar: juntar as provas destes eventos]"}`:`É a primeira edição pela associação, em escala possível de cumprir e com parceiro que já faz este trabalho [completar: nome do parceiro e currículo].`,
    equipe:()=>`A equipe tem funções definidas: ${linhas(pj.equipe).map(x=>minus(semMarca(x).split(":")[0])).join(", ")}. [completar: currículo do coordenador]`,
    orcamento:()=>`Cada despesa está ligada a uma atividade${X.orc&&X.orc.comPreco?`, e ${X.orc.comPreco} de ${X.orc.linhas.length} itens têm o preço conferido em compras públicas`:""}. O pagamento é feito por transferência, da conta só do projeto, com nota fiscal.`,
    metas:()=>`As metas podem ser medidas: ${linhas(pj.metas).map(x=>{const [a,b]=x.split("|").map(y=>y.trim());return `${minus(a)}, com ${minus(b)}`;}).join("; ")}.`,
    inclusao:()=>`${semPonto(f.inclusao)}. O público é formado por ${minus(semPonto(m.publico))}.`,
    territorio:()=>`${X.bairro?`O projeto acontece em ${X.bairro}, onde a associação atua.`:"[completar: bairros atendidos]"}${X.numeros?` ${X.numeros.texto}`:""}`,
    relevancia:()=>`${semPonto(m.problema)}.${X.numeros?` ${X.numeros.texto}`:""}`,
    parcerias:()=>cheio(R.parceiros)?`Parceiros da associação: ${linhas(R.parceiros).map(semPonto).join("; ")}.`:`O projeto prevê trabalho conjunto com ${semPonto(m.parceiros)}. [completar: carta de apoio de cada parceiro]`,
    contrapartida:()=>cheio(R.contrapartida)?semPonto(R.contrapartida)+".":cheio(p.estrutura)?`A associação oferece a estrutura que já tem: ${linhas(p.estrutura).map(x=>minus(semPonto(x))).slice(0,2).join("; ")}.`:"[completar: o que a associação oferece como contrapartida]",
    sustentabilidade:()=>semPonto(m.continua)+".",
    comunicacao:()=>`A divulgação é feita no bairro e nas redes da associação, com a marca do financiador, e os resultados são publicados ao fim. ${cheio(R.divulga_txt)?semPonto(R.divulga_txt)+".":""}`,
    tempo:()=>/^\d{4}/.test(p.fundada_em||"")?`A associação existe desde ${p.fundada_em.slice(0,4)}, com atas e estatuto registrados.`:"[completar: data de fundação]",
    inovacao:()=>`${semPonto(m.resumo)}. [completar: o que ninguém faz hoje no bairro e este projeto passa a fazer]`,
    outro:()=>`${semPonto(m.resumo)}. [completar: como o projeto atende a este critério]`};
  return criterios.map(c=>{const nome=String(c.nome||"").replace(/\s+/g," ").replace(/:/g," -").trim().slice(0,130),pessoal=["experiencia","equipe","tempo","contrapartida","orcamento","metas","territorio","parcerias"].includes((c.tipo||{}).id);
    const ia=pessoal?"":trocar((ias.find(x=>norm(x.criterio)===norm(c.nome))||{}).texto,X),base=(D[(c.tipo||{}).id]||D.outro)();
    const t=ia?((c.tipo||{}).id==="territorio"||(c.tipo||{}).id==="relevancia")&&X.numeros?`${ia} ${X.numeros.texto}`:ia:base;return `${nome}${c.peso?` (${String(c.peso).replace(".",",")} pontos)`:""}: ${t.replace(/\s*\n\s*/g," ")}`;}).join("\n");
}
const API={bairrosDe,numerosDoBairro,preco,chave,orcar,fontesDePreco,trocar,respostas,semMarca};
if(typeof module!=="undefined"&&module.exports)module.exports=API;else raiz.FarolPlano=API;
})(typeof window!=="undefined"?window:globalThis);
