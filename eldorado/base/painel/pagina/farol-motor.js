/* FAROL DE ALEXANDRIA · O MOTOR DA GESTÃO DA CAPTAÇÃO (titular, 24/12/2026, R73): as contas da gestão, sem tela.
   Usa a lógica do Farol (farol.js) e as regras públicas de dados/farol_gestao.json. Tudo é calculado neste navegador, com o que
   a pessoa cadastrou: nada é enviado. Sem IA: a mesma entrada dá sempre a mesma saída, com o motivo de cada ponto.
   Regra de ouro: o que não foi lido no edital aparece como não lido, e nenhum plano afirma experiência que não foi cadastrada. */
(function(raiz){
"use strict";
const L=typeof module!=="undefined"&&module.exports?require("./farol.js"):raiz.Farol.logica;
const {mais,entre,br,numero,reais,orcamento}=L,PL=typeof module!=="undefined"&&module.exports?require("./farol-plano.js"):raiz.FarolPlano;
const ehData=s=>/^\d{4}-\d{2}-\d{2}/.test(String(s||""));
const cheio=v=>Array.isArray(v)?v.length>0:!!String(v==null?"":v).trim();
const norm=t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const linhas=t=>String(t||"").split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
const lim=(v,a,b)=>Math.max(a,Math.min(b,v));
const um=v=>Math.round(v*10)/10;
const plural=(n,a,b)=>`${n} ${n===1?a:b}`;
const MES=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"];
const mesAno=s=>ehData(s)?`${MES[+s.slice(5,7)-1]}/${s.slice(0,4)}`:"";
const maisMeses=(s,n)=>{const d=new Date(s.slice(0,10)+"T12:00:00Z"),dia=d.getUTCDate();d.setUTCDate(1);d.setUTCMonth(d.getUTCMonth()+n);const u=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0)).getUTCDate();d.setUTCDate(Math.min(dia,u));return d.toISOString().slice(0,10);};

/* ---------- os dias úteis: feriados nacionais, de Goiás e de Goiânia, e os que dependem da Páscoa ---------- */
function pascoa(a){const g=a%19,c=Math.floor(a/100),h=(c-Math.floor(c/4)-Math.floor((8*c+13)/25)+19*g+15)%30,i=h-Math.floor(h/28)*(1-Math.floor(29/(h+1))*Math.floor((21-g)/11)),j=(a+Math.floor(a/4)+i+2-c+Math.floor(c/4))%7,l=i-j,m=3+Math.floor((l+40)/44),d=l+28-31*Math.floor(m/4);
  return `${a}-${String(m).padStart(2,"0")}-${String(d).padStart(2,"0")}`;}
const _fer=new Map();
function feriados(ano,G,local){
  const k=ano+"|"+(local||"");if(_fer.has(k))return _fer.get(k);
  const F=(G||{}).feriados||{},m=new Map(),poe=(l,q)=>(l||[]).forEach(x=>{if(/^\d\d-\d\d$/.test(x.mes_dia||""))m.set(`${ano}-${x.mes_dia}`,x.nome+(q||""));});
  poe(F.nacionais);if(/GO/.test(local||"GO"))poe(F.goias," (Goiás)");if(/goiania/.test(norm(local||"goiania")))poe(F.goiania," (Goiânia)");
  const p=pascoa(ano);m.set(mais(p,-2),"Sexta-feira da Paixão");if(/goiania/.test(norm(local||"goiania")))m.set(mais(p,60),"Corpus Christi (Goiânia)");
  _fer.set(k,m);return m;
}
const semana=s=>new Date(s.slice(0,10)+"T12:00:00Z").getUTCDay();
const feriado=(s,G,local)=>feriados(+s.slice(0,4),G,local).get(s.slice(0,10))||"";
const util=(s,G,local)=>{const d=semana(s);return d!==0&&d!==6&&!feriado(s,G,local);};
function maisUteis(s,n,G,local){let d=s,f=0;while(f<n){d=mais(d,1);if(util(d,G,local))f++;}return d;}
function proximoUtil(s,G,local){let d=s;while(!util(d,G,local))d=mais(d,1);return d;}
function uteisAte(a,b,G,local){let n=0,d=a;if(b<=a)return 0;while(d<b&&n<400){d=mais(d,1);if(util(d,G,local))n++;}return n;}

/* ---------- a linha do tempo: cada evento e a força da prova ---------- */
function forca(x,G){
  const T=((G||{}).questionario||{}).provas||[],tem=new Set((x.provas||[]).map(p=>p.tipo));let n=T.reduce((s,[k,,v])=>s+(tem.has(k)?v:0),0);
  if((x.provas||[]).length&&x.publico)n+=5;n=Math.min(100,n);
  return {pontos:n,nivel:!(x.provas||[]).length?"sem prova":n<35?"prova fraca":n<65?"prova boa":"prova forte",falta:T.filter(([k])=>!tem.has(k)&&k!=="outro").map(([,r,v])=>({nome:r,vale:v}))};
}
const anoDe=x=>ehData(x.data)?+x.data.slice(0,4):+((String(x.ano||"").match(/\d{4}/)||[0])[0]);
const anosDe=x=>{const a=(String(x.ano||"").match(/\d{4}/g)||[]).map(Number);if(ehData(x.data))a.push(+x.data.slice(0,4));if(ehData(x.fim))a.push(+x.fim.slice(0,4));return [...new Set(a)];};
function trajetoria(est,G,hoje){
  const E=(est.perfil||{}).experiencias||[],ano=+hoje.slice(0,4),ev=E.map((x,i)=>({...x,i,ano_n:anoDe(x),forca:forca(x,G)})).filter(x=>cheio(x.texto)||cheio(x.titulo));
  const anos=new Set(ev.flatMap(anosDe)),por={};ev.forEach(x=>{if(x.area)(por[x.area]=por[x.area]||[]).push(x);});
  const vals=ev.map(x=>numero(x.valor)||0);
  return {eventos:[...ev].sort((a,b)=>(b.data||String(b.ano_n)).localeCompare(a.data||String(a.ano_n))),total:ev.length,provados:ev.filter(x=>x.forca.pontos>=35).length,anos:[...anos].sort(),por_area:por,
    publico:ev.reduce((s,x)=>s+(numero(x.publico)||0),0),maior_valor:Math.max(0,...vals),buracos:[1,2,3].map(n=>ano-n).filter(a=>!anos.has(a)&&(!ehData((est.perfil||{}).fundada_em)||a>=+est.perfil.fundada_em.slice(0,4)))};
}
/* quanto o histórico na área do edital vale, de 0 a 1: três eventos bem provados enchem a barra; o que é só relato vale um terço */
function historicoNaArea(est,areas,G,hoje){
  const t=trajetoria(est,G,hoje),na=t.eventos.filter(x=>!areas.length||areas.includes("qualquer")||areas.includes(x.area)),peso=x=>.35+.65*x.forca.pontos/100;
  const v=Math.min(1,na.reduce((s,x)=>s+peso(x),0)/3),p=Math.min(1,Math.max(v,na.length/3)),fora=!na.length&&t.total?Math.min(.25,t.total*.08):0;
  return {v:Math.max(v,fora),p:Math.max(p,fora),na,fora:t.total-na.length,t};
}

/* o radar da associação (R91): quanto cada área está provada, de 0 a 100. Só a prova guardada conta: o evento sem prova vale zero. Um evento com 65 pontos ou
   mais de prova enche a sua parte, e três assim enchem a área. «pode» é até onde ela chega se cada evento já contado ganhar a prova que falta.
   O evento tem a área dos editais (area) e, se a pessoa quiser, a área mais fina (tema), que só vale dentro da mesma área */
function radar(est,G,hoje){
  const A=((G||{}).questionario||{}).areas_radar||[],t=trajetoria(est,G,hoje),acha=(k,a)=>A.find(y=>y.id===k&&y.area===a),onde=x=>(acha(x.tema,x.area)||acha(x.area,x.area)||{}).id||"";
  const eixos=A.map(a=>{const l=t.eventos.filter(x=>onde(x)===a.id);return {...a,eventos:l,n:l.length,com:l.filter(x=>x.forca.pontos>0).length,v:Math.round(Math.min(1,l.reduce((s,x)=>s+Math.min(1,x.forca.pontos/65),0)/3)*100),pode:Math.round(Math.min(1,l.length/3)*100)};});
  const ordem=eixos.filter(x=>x.n).sort((a,b)=>b.v-a.v||b.com-a.com||b.n-a.n),corte=(ordem.filter(x=>x.v)[2]||{}).v||1;
  return {eixos,ordem,top:ordem.filter(x=>x.v>=corte).slice(0,3).map(x=>x.id),provadas:eixos.filter(x=>x.v).length,sem_area:t.eventos.filter(x=>!onde(x)),t};
}

/* ---------- o questionário: a resposta de cada pergunta e a nota de cada bloco ---------- */
function resposta(est,q,G,hoje){
  const [a,b]=String(q.onde||"").split("."),p=est.perfil||{};
  if(a==="linha")return trajetoria(est,G,hoje||"2026-12-24").total||"";
  if(a==="perfil")return p[b];
  if(a==="registros")return L.registro(p,b);
  if(a==="docs")return ((est.docs||{})[b]||{}).tem?"sim":((est.respostas||{})["doc_"+b]||"");
  return (est.respostas||{})[b];
}
function responder(est,q,v){
  const [a,b]=String(q.onde||"").split(".");
  if(a==="perfil")(est.perfil=est.perfil||{})[b]=v;
  else if(a==="registros")((est.perfil=est.perfil||{}).registros=est.perfil.registros||{})[b]=v;
  else if(a==="docs"){const d=(est.docs=est.docs||{})[b]=est.docs[b]||{};d.tem=v==="sim";(est.respostas=est.respostas||{})["doc_"+b]=v;}
  else if(a==="resp")(est.respostas=est.respostas||{})[b]=v;
}
function vale(q,v,est,G,hoje){          // de 0 a 1, ou null se não respondida
  if(q.tipo==="linha"){const t=trajetoria(est,G,hoje);return t.total?Math.min(1,t.eventos.reduce((s,x)=>s+.35+.65*x.forca.pontos/100,0)/4):null;}
  if(!cheio(v))return null;
  if(q.tipo==="sim")return v==="sim"?1:v==="parcial"?.5:0;
  if(q.tipo==="nao")return v==="nao"?1:0;
  if(q.tipo==="escolha"){const o=(q.opcoes||[]).find(x=>x[0]===v);return o?o[2]:null;}
  if(q.tipo==="registro")return v==="tem"?1:0;
  if(q.tipo==="numero")return numero(v)>0?1:0;
  if(q.tipo==="data"&&q.id==="mandato_fim")return v>=hoje?1:0;
  return 1;
}
function questionario(est,G,hoje){
  const Q=G.questionario||{},P=(Q.perguntas||[]).map(q=>{const r=resposta(est,q,G,hoje);return {...q,resposta:r,vale:vale(q,r,est,G,hoje)};});
  const blocos=(Q.blocos||[]).map(b=>{const l=P.filter(q=>q.bloco===b.id),w=l.reduce((s,q)=>s+q.peso,0),f=l.reduce((s,q)=>s+(q.vale||0)*q.peso,0);return {...b,perguntas:l,respondidas:l.filter(q=>q.vale!=null).length,total:l.length,nota:w?Math.round(f/w*100):0};});
  const w=P.reduce((s,q)=>s+q.peso,0),nota=w?Math.round(P.reduce((s,q)=>s+(q.vale||0)*q.peso,0)/w*100):0;
  return {perguntas:P,blocos,respondidas:P.filter(q=>q.vale!=null).length,total:P.length,nota,impedem:P.filter(q=>q.tipo==="nao"&&q.vale===0),proximas:P.filter(q=>q.vale==null).sort((a,b)=>b.peso-a.peso)};
}

/* ---------- os critérios do edital: digitados, lidos pelo Claude ou lidos pelo sistema ---------- */
function tipoDeCriterio(nome,G){const n=norm(nome),t=((G.questionario||{}).criterios||[]).map(([id,rot,rx])=>{const m=n.match(new RegExp(rx));return m?{id,rot,em:m.index}:null;}).filter(Boolean);
  if(!t.length)return {id:"outro",rot:"Outro critério"};const e=t.find(x=>x.id==="experiencia"&&/experienc|curricul|portfolio|trajetoria|historico/.test(n));return e&&e.em<12?e:t.sort((a,b)=>a.em-b.em)[0];}
function criteriosDo(id,c,caso,G){
  const dig=L.criterios((c||{}).criterios).linhas.filter(x=>cheio(x.nome)),lt=((G.leituras||{}).leituras||{})[id],ls=(caso||{}).criterios_lidos;
  const arr=(l,m)=>l.map(x=>({nome:x.nome,peso:x.peso==null?null:+x.peso,trecho:x.trecho||"",url:x.url||"",pagina:x.pagina||null,faz:x.faz==null?null:x.faz,tipo:tipoDeCriterio(x.nome,G),...m}));
  if(dig.length)return {origem:"digitados",rotulo:"Copiados do edital por você",criterios:arr(dig),corte:numero((c||{}).corte),vagas:numero((c||{}).vagas),inscritos:numero((c||{}).inscritos),total:null};
  if(lt&&(lt.criterios||[]).length)return {origem:"claude",rotulo:"Lidos pelo Claude na página do edital em 24/12/2026",criterios:arr(lt.criterios),corte:numero((c||{}).corte)||lt.corte,vagas:numero((c||{}).vagas)||lt.vagas,inscritos:numero((c||{}).inscritos)||lt.inscritos_antes,total:lt.total};
  if(ls&&(ls.criterios||[]).length)return {origem:"sistema",rotulo:"Lidos pelo sistema no texto do edital: confira",criterios:arr(ls.criterios),corte:numero((c||{}).corte)||ls.corte,vagas:numero((c||{}).vagas)||ls.vagas,inscritos:numero((c||{}).inscritos),total:ls.total};
  return {origem:"",rotulo:"Critérios não lidos",criterios:[],corte:numero((c||{}).corte)||(lt||{}).corte||(ls||{}).corte||null,vagas:(lt||{}).vagas||null,inscritos:null,total:null};
}
/* o que a associação tem para mostrar em cada tipo de critério: v é o comprovado e p o possível, de 0 a 1 */
function evidencias(est,caso,pj,G,hoje){
  const R=est.respostas||{},p=est.perfil||{},f=k=>({sim:1,parcial:.5,nao:0})[R[k]],h=historicoNaArea(est,(caso||{}).areas||[],G,hoje),tem=k=>((est.docs||{})[k]||{}).tem;
  const o=orcamento((pj||{}).orcamento),cot=Object.keys(est.cotacoes||{}).length>0,anos=ehData(p.fundada_em)?entre(p.fundada_em,hoje)/365.25:0,comum=(p.areas||[]).some(a=>((caso||{}).areas||[]).includes(a))||((caso||{}).areas||[]).includes("qualquer");
  const S={},poe=(id,itens)=>{let v=0,pp=0;const ja=[],falta=[];for(const [peso,x,sim,nao] of itens){const y=x==null||x===false?0:x===true?1:x;v+=peso*y;pp+=peso;(y>=.5?ja:falta).push(y>=.5?sim:nao);}S[id]={v:lim(v,0,1),p:lim(Math.max(v,pp),0,1),ja:ja.filter(Boolean),falta:falta.filter(Boolean)};};
  const pc=k=>!!pj&&cheio(pj[k]);
  poe("adequacao",[[.35,comum,"a área do edital é da associação","confirme a área no estatuto"],[.5,pc("objetivo")&&pc("metas"),"projeto escrito para o edital","escolha uma das 10 ideias de plano"],[.15,pc("diagnostico"),"justificativa escrita",""]]);
  S.experiencia={v:h.v,p:Math.max(h.p,h.v),ja:h.na.slice(0,3).map(x=>`${x.titulo||x.texto}`.slice(0,90)+` (${x.forca.nivel})`),falta:h.na.length?(h.na.some(x=>x.forca.pontos<65)?["juntar prova aos eventos da área"]:[]):["nenhum evento cadastrado na área do edital"]};
  poe("equipe",[[.35,cheio(p.equipe),"equipe descrita","descreva a equipe"],[.35,f("coordenador"),"coordenação com experiência","indique um coordenador com experiência"],[.3,tem("curriculos"),"currículos guardados","junte os currículos"]]);
  poe("orcamento",[[.5,o.linhas.length>0&&!o.incompletas,"orçamento fechado","feche o orçamento do projeto"],[.2,cot||tem("cotacoes"),"cotações guardadas","junte três cotações por item"],[.15,R.contador==="sim","tem contador","indique o contador"],[.15,f("recurso_terceiros"),"já prestou contas de recurso de terceiros",""]]);
  poe("metas",[[.35,pc("metas"),"metas com indicador","escreva metas que se possam medir"],[.25,pc("cronograma"),"cronograma por etapa","feche o cronograma"],[.2,pc("monitoramento"),"forma de acompanhar descrita","descreva o acompanhamento"],[.2,f("mede"),"a associação já mede resultados","comece a guardar listas e pesquisas"]]);
  poe("inclusao",[[.4,f("inclusao"),"atividades com acessibilidade","planeje a acessibilidade"],[.3,pc("publico"),"público definido no projeto",""],[.3,Math.max(f("diversidade")||0,(f("vulneravel")||0)*.7),"liderança ou público diverso",""]]);
  poe("territorio",[[.35,cheio(R.territorio_txt),"território descrito","descreva os bairros atendidos"],[.3,f("numeros"),"números do território com fonte","levante os números do bairro"],[.35,cheio(p.endereco)&&cheio(p.municipio),"sede no território",""]]);
  poe("relevancia",[[.4,pc("diagnostico"),"problema descrito no projeto","escreva o problema com números"],[.3,f("numeros"),"números com fonte","levante os números do bairro"],[.3,f("vulneravel"),"atende quem mais precisa",""]]);
  poe("parcerias",[[.4,cheio(R.parceiros),"parceiros listados","liste os parceiros"],[.6,tem("cartas_apoio"),"carta de apoio assinada","peça cartas de apoio"]]);
  poe("contrapartida",[[.7,cheio(R.contrapartida),"contrapartida descrita","diga o que a associação oferece"],[.3,numero(R.voluntarios)>0,"voluntários ativos",""]]);
  poe("sustentabilidade",[[.6,pc("sustentabilidade"),"continuidade descrita no projeto","descreva como continua"],[.4,f("outras_fontes"),"tem outra renda",""]]);
  poe("comunicacao",[[.6,f("divulga"),"divulga o que faz","abra uma página ou rede social"],[.4,tem("portfolio"),"portfólio pronto","monte o portfólio"]]);
  S.tempo={v:lim(anos/5,0,1),p:lim(anos/5,0,1),ja:anos?[`${Math.floor(anos)} anos de existência`]:[],falta:anos?[]:["informe a data de abertura do CNPJ"]};
  S.inovacao={v:pj?.4:.2,p:.7,ja:[],falta:["depende da ideia e de quem avalia: mostre o que ninguém faz no bairro"]};
  S.outro={v:.35,p:.7,ja:[],falta:["o Farol não sabe medir este critério: leia o edital"]};
  return S;
}
/* R101 (titular, 27/12/2026): quantas propostas passaram em editais parecidos. A primeira referência que casa com o edital vale; sem nenhuma, nada é dito */
function historicoDe(e,caso,G){
  const lt=((G.leituras||{}).leituras||{})[e.id]||{},t=norm([lt.financiador,e.orgao,lt.nome_curto,e.titulo].filter(Boolean).join(" ")),onde=norm(t+" "+((caso||{}).territorio||"")+" "+(e.uf==="GO"?"goias":"")),publica=(caso||{}).publica!==false;
  const x=((G.historico||{}).referencias||[]).find(r=>r.quando?new RegExp(r.quando).test(t)&&(!r.onde||onde.includes(r.onde)):publica&&r.esfera===(caso||{}).esfera&&!(caso||{}).emenda);
  return x&&x.concorreram?{...x,taxa:Math.round(x.selecionados/x.concorreram*1000)/10}:null;
}
/* A CHANCE: primeiro o que elimina, depois a nota prevista em cada critério. Só há porcentagem quando o edital publica os pesos */
function chance(e,caso,av,est,c,G,hoje,pjAlt,mais_){
  const pj=pjAlt||(est.projetos||[]).find(x=>x.id===(c||{}).projeto),K=criteriosDo(e.id,c,caso,G),S=evidencias(est,caso,pj,G,hoje),pt=av.portao;
  const pesos=K.criterios.length&&K.criterios.every(x=>x.peso>0),n=K.criterios.length;
  const linhas_=K.criterios.map(x=>{const s0=S[x.tipo.id]||S.outro,ad=(mais_||{})[x.tipo.id]||0,s={...s0,v:lim(s0.v+ad,0,1),p:lim(Math.max(s0.p*(mais_&&!ad?.9:1),s0.v)+ad*.4,0,1)},w=pesos?x.peso:100/n,dado=x.faz!=null;return {...x,maximo:um(w),comprovado:um(dado?Math.min(x.faz,w):w*s.v),possivel:um(dado?Math.min(x.faz,w):w*Math.max(s.p,s.v)),ja:s.ja,falta:s.falta,digitado:dado};});
  const max=linhas_.reduce((s,x)=>s+x.maximo,0)||1,comp=Math.round(linhas_.reduce((s,x)=>s+x.comprovado,0)/max*100),poss=Math.round(linhas_.reduce((s,x)=>s+x.possivel,0)/max*100);
  const escala=pesos?(K.total&&K.total>max+.5?K.total:max):null;
  let corte=K.corte!=null&&escala?Math.round(K.corte/escala*100):null;if(corte!=null&&(corte>100||corte<=0))corte=null;
  const q=K.vagas&&K.inscritos?lim(K.vagas/K.inscritos,.005,1):null,H=historicoDe(e,caso,G),qh=q==null&&H?lim(H.selecionados/H.concorreram,.005,1):null,precisa=Math.round(Math.max(corte||0,q!=null?92-42*Math.sqrt(q):qh!=null?Math.max(H.menor_nota||0,92-42*Math.sqrt(qh)):70));
  const conf=pt.conferir.length,P=x=>Math.round(lim(1/(1+Math.exp(-(x-precisa)/8)),.05,.9)*100);
  const m=[],r={criterios:linhas_,origem:K.origem,rotulo:K.rotulo,pesos:pesos?"edital":n?"iguais":"",maximo:um(max),comprovado:comp,possivel:poss,corte,corte_lido:K.corte,vagas:K.vagas,inscritos:K.inscritos,precisa,estimativa:null,conferir:conf,historico:H};
  if(pt.eliminado){const nao=pt.itens.filter(x=>x.situacao==="nao");return {...r,nivel:"fora",titulo:"Não passa na habilitação",porque:nao.map(x=>`${x.nome}: ${x.porque}`).join("; ")};}
  if(!n)return {...r,nivel:"sem_base",titulo:"Sem base para calcular",porque:"O Farol não leu os critérios de julgamento deste edital. Copie do edital, um por linha, e a conta aparece."};
  m.push(corte!=null?`nota mínima do edital: ${corte}%`:"o edital lido não publica nota mínima: a conta usa 70% como referência");
  if(q!=null)m.push(`${K.vagas} vagas para ${K.inscritos} inscritos: na prática é preciso perto de ${precisa}%`);else if(qh!=null)m.push(`em ${H.nome}, ${H.selecionados.toLocaleString("pt-BR")} de ${H.concorreram.toLocaleString("pt-BR")} propostas passaram${H.menor_nota?` e a menor nota que entrou foi ${H.menor_nota}`:""}: na prática é preciso perto de ${precisa}%. O número de inscritos deste edital não é conhecido, e por isso o Farol não mostra uma porcentagem`);else m.push("o número de inscritos não é conhecido: sem ele o Farol mostra os pontos, não uma porcentagem");
  if(conf)m.push(`${plural(conf,"exigência ainda por conferir","exigências ainda por conferir")}: se uma falhar, a chance é zero`);
  if(pesos&&q!=null)r.estimativa={min:P(comp),max:P(poss)};else if(!pesos)m.push("o edital não publica pesos: aqui todos valem igual");
  const alvo=(comp+poss*1.2)/2.2,nivel=alvo>=precisa+8?"alta":alvo>=precisa-12?"media":"baixa";
  return {...r,nivel,titulo:{alta:"Chance boa",media:"Chance média",baixa:"Chance baixa hoje"}[nivel],porque:m.join(". ")+"."};
}

/* ---------- quanto cada projeto pode pedir ---------- */
function teto(e,caso,c,G){
  if(numero((c||{}).valor_pedido))return {valor:numero(c.valor_pedido),moeda:"BRL",origem:"valor que você escolheu pedir"};
  const lt=((G.leituras||{}).leituras||{})[e.id],vp=(lt||{}).valor_projeto;
  if(vp&&vp.max)return {valor:vp.max,min:vp.min||null,moeda:vp.moeda||"BRL",origem:"lido no edital: "+(vp.trecho||"valor por projeto").slice(0,140)};
  const vs=((caso||{}).criterios_lidos||{}).valor_projeto;if(vs&&vs.max)return {valor:vs.max,min:vs.min||null,moeda:"BRL",origem:"lido pelo sistema: "+String(vs.trecho||"").slice(0,140)};
  const t=norm(e.valor||""),m=t.match(/(?:ate|de)?\s*r\$\s*([\d.,]+)(?:\s*(mil|mi|milhao|milhoes)\b)?[^.;]{0,40}?\b(?:por|para cada|cada)\s*(?:projeto|proposta|iniciativa|organizacao)/);
  if(m){const v=numero(m[1])*(m[2]?m[2]==="mil"?1e3:1e6:1);if(v>=1000)return {valor:v,moeda:"BRL",origem:"lido no edital: "+String(e.valor).slice(0,140)};}
  return {valor:null,moeda:"BRL",origem:"o edital lido não diz o valor por projeto"};
}
const cambio=t=>t.moeda&&t.moeda!=="BRL"?`O teto está em ${t.moeda}. Troque pelo valor em reais do dia antes de fechar o orçamento.`:"";

/* ---------- AS DEZ IDEIAS DE PLANO para um edital e uma associação ---------- */
const PADRAO=50000,TETO_EXEMPLO=300000;
/* as palavras que provam trabalho parecido: as genéricas («criança», «saúde») não provam nada */
const GENERICAS=/^(?:crianca|adolescente|jovem|jove|juventude|idos|saude|comunidade|comunitari|esport|cultura|educac?|educa|ambient|clima|servico|escola|familia|participac|qualidade de vida|bem.estar|direito|lazer|digita|tecnolog|renda|mulher|sustentab|convivencia|apresenta|oficina|formacao|urbano|atendimento|desenvolvimento local|infancia|cidadania|genero|igualdade|inclus|prevenc|vulnerab|assistencia|doac|risco|protec|energia|agua|dados|rua)$/;
const proprias=p=>p.split("|").filter(w=>!GENERICAS.test(w));
/* o que a ideia acrescenta a cada critério do edital: é isso que faz uma ideia pontuar mais que a outra */
function reforco(x){const t=norm(x.m.publico+" "+x.m.resumo+" "+x.m.problema),R={};
  if(/mulher|deficien|idos|negr|racial|baixa renda|vulnerab|violencia/.test(t))R.inclusao=.25;if(/baixa renda|violencia|fome|risco|doen|sozinh|isolamento|sem comida/.test(t))R.relevancia=.2;
  if(["mapa","acervo"].includes(x.m.formato)||/tecnolog|robotic|audiovisual|dados/.test(x.m.palavras))R.inovacao=.2;if(["mutirao","feira"].includes(x.m.formato)||x.m.parceiros.split(/,| e /).length>=4)R.parcerias=.15;
  if(/rua|praca|bairro|calcada|terreno|quadra/.test(t))R.territorio=.15;if(["oficinas","formacao","esporte","grupo"].includes(x.m.formato))R.metas=.1;if(x.pal)R.adequacao=Math.min(.15,x.pal*.05);if(x.pub)R.relevancia=(R.relevancia||0)+.1;return R;}
function pessoas(modelo,f,v){const b=modelo.gente||f.gente,n=b*Math.pow(lim((v||PADRAO)/PADRAO,.4,5),.6);return n<100?Math.max(15,Math.round(n/5)*5):Math.round(n/50)*50;}
function medidas(m,f,T,lt){const meses=Math.min(f.meses,lt.duracao_max_meses||f.meses),valor=T.valor?Math.min(T.valor,T.moeda==="BRL"&&T.valor>300000?300000:T.valor):null,V=valor||PADRAO;return {meses,valor,V,g:pessoas(m,f,V)};}
/* com o preço de compra pública, a ideia cabe no valor do edital? (R78) */
function naoCabe(m,f,T,lt,caso){const pr=((((caso||{}).preparo||{}).comum)||{}).precos;if(!pr||T.moeda!=="BRL"||!T.valor)return false;const z=medidas(m,f,T,lt);return PL.orcar(m.itens||f.itens,q=>q==="g"?z.g:q==="m"?z.meses:q,z.V,pr).passa;}
function planos(e,caso,av,est,c,G,hoje,n){
  const B=G.planos||{},lt=((G.leituras||{}).leituras||{})[e.id]||{},p=est.perfil||{},R=est.respostas||{},quantos=n||10;
  const doEdital=((caso||{}).areas||[]).filter(a=>a!=="qualquer"),minhas=p.areas||[],areas=doEdital.length?doEdital:minhas.length?minhas:["desenvolvimento_local","cultura","educacao"];
  const texto=norm([e.titulo,e.objeto,(caso||{}).area_texto,(caso||{}).requisitos,lt.nome_curto,lt.publico_alvo,(lt.temas||[]).join(" "),(lt.criterios||[]).map(x=>x.nome).join(" ")].join(" ")),T=teto(e,caso,c,G),t=trajetoria(est,G,hoje);
  const alvo=norm(lt.publico_alvo||""),PUB=[["mulher",/mulher|genero/],["idos",/idos|envelhec/],["crianca",/crianca|infancia/],["jove",/jove|juventude/],["negr",/negr|racia|afro/],["deficien",/deficien/]];
  const notas=(B.modelos||[]).map(m=>{
    const f=B.formatos[m.formato],na=m.areas.filter(a=>areas.includes(a));let s=0;const pq=[];
    if(na.length){s+=30+10*(na.length-1)+(m.areas[0]===areas[0]?8:0);pq.push(`atende a área ${na.map(a=>((G.areas||{})[a]||a).toLowerCase()).slice(0,2).join(" e ")}`);}
    const pal=[...new Set((texto.match(new RegExp(m.palavras,"g"))||[]))];if(pal.length){s+=Math.min(30,pal.length*7);pq.push(`o edital fala em ${pal.slice(0,3).map(x=>`«${x}»`).join(", ")}`);}
    const pb=PUB.filter(([,rx])=>rx.test(alvo)&&rx.test(norm(m.publico+m.palavras)));if(pb.length){s+=10;pq.push("o público é o que o edital quer atender");}
    if(lt.foco){if(new RegExp(lt.foco.padrao).test(norm([m.nome,m.resumo,m.publico,m.palavras].join(" ")))){s+=26;pq.unshift(`trata do tema do edital: ${lt.foco.nome}`);}else s-=14;}
    if(lt.evitar&&(lt.evitar.formatos.includes(m.formato)||lt.evitar.areas.includes(m.areas[0]))){s-=34;pq.push(`cuidado: ${lt.evitar.porque}`);}
    if(m.areas.some(a=>minhas.includes(a))){s+=8;if(na.length&&m.areas.some(a=>minhas.includes(a)&&na.includes(a)))pq.push("está nas áreas da associação");}
    const ex=t.eventos.filter(x=>m.areas.slice(0,2).includes(x.area)&&(na.length?na.includes(x.area):true)),prox=t.eventos.filter(x=>proprias(m.palavras).some(w=>new RegExp(w).test(norm((x.titulo||"")+" "+(x.texto||"")))));
    const meus=(prox.length?prox:ex).slice(0,3),nivel=m.experiencia||f.experiencia;
    if(prox.length){s+=14;pq.push("a associação já fez algo parecido");}else if(ex.length){s+=6;}
    if(!meus.length)s-=nivel==="exige"?30:nivel==="ajuda"?8:0;
    if(lt.duracao_max_meses&&f.meses>lt.duracao_max_meses)s-=4;
    if(naoCabe(m,f,T,lt,caso)){s-=22;pq.push("cuidado: pelos preços de compras públicas, custa mais do que o edital paga por projeto");}
    return {m,f,s,pq,meus,parecido:prox.length>0,nivel,na,pal:pal.length,pub:pb.length};}).filter(x=>x.na.length||x.s>=14).sort((a,b)=>b.s-a.s||a.m.id.localeCompare(b.m.id));
  const saida=[],cont={};let resto=notas.slice();
  while(saida.length<quantos&&resto.length){resto.sort((a,b)=>(b.s-(cont[b.m.formato]||0)*9)-(a.s-(cont[a.m.formato]||0)*9)||a.m.id.localeCompare(b.m.id));const x=resto.shift();cont[x.m.formato]=(cont[x.m.formato]||0)+1;saida.push(x);}
  return saida.sort((a,b)=>b.s-a.s||a.m.id.localeCompare(b.m.id)).map(x=>{const pj=montar(x,e,caso,est,c,G,hoje,T),ch=chance(e,caso,av,est,c,G,hoje,pj,reforco(x));return {id:x.m.id,nome:x.m.nome,resumo:x.m.resumo,formato:x.f.nome,porque:x.pq,encaixe:lim(Math.round(x.s),5,99),modo:x.meus.length?"com experiência":"estreia",
    experiencia:x.nivel,usa:x.meus.map(y=>y.titulo||y.texto),meses:pj._meses,pessoas:pj._pessoas,valor:pj._valor,valor_origem:pj._origem,cambio:cambio(T),publico:x.m.publico,risco:x.f.risco,parceiros:x.m.parceiros,levantar:x.m.levantar,pontos:ch.criterios.length?{comprovado:ch.comprovado,possivel:ch.possivel,pesos:ch.pesos}:null,projeto:pj};});
}
/* o projeto pronto para editar: só afirma o que está cadastrado; o que depende de levantamento sai marcado com [completar: ...] */
function montar(x,e,caso,est,c,G,hoje,T){
  const {m,f,meus}=x,p=est.perfil||{},R=est.respostas||{},lt=((G.leituras||{}).leituras||{})[e.id]||{};
  const {meses,valor,V,g}=medidas(m,f,T,lt);
  const res=ehData(lt.resultado_em)?lt.resultado_em:"",base=res||(ehData(e.fim)?e.fim:hoje),b0=base<hoje?hoje:base,ini=(maisMeses(b0,res?2:4)).slice(0,8)+"01",fimP=maisMeses(ini,meses),em=q=>maisMeses(ini,Math.min(meses-1,Math.floor(q*meses+1e-9)));
  const ateMes=q=>mesAno(mais(maisMeses(ini,Math.max(1,Math.ceil(q*meses))),-1)),bairro=cheio(R.territorio_txt)?linhas(R.territorio_txt)[0].replace(/[.\s]+$/,""):cheio(p.endereco)?`${p.municipio||""}`:"";
  const quem=cheio(p.razao_social)?p.razao_social:"A associação",sub=s=>s.replace("{g}",g.toLocaleString("pt-BR")),itens=m.itens||f.itens,qt=q=>q==="g"?g:q==="m"?meses:q;
  // R78: o preço de compra pública, os números do bairro e o texto escrito para este edital, quando existem
  const pre=(caso||{}).preparo||{},comum=pre.comum||{},ia=(pre.planos||{})[m.id]||null,num=PL.numerosDoBairro(est,comum.bairros,m),orc=PL.orcar(itens,qt,V,T.moeda==="BRL"?comum.precos:null);
  const hist=meus.length?`${x.parecido?"A associação já fez trabalho parecido":"A associação já atua na área"}: ${meus.map(y=>`${(y.titulo||y.texto).replace(/\s*\(completar[^)]*\)/gi,"").replace(/[.\s]+$/,"")}${y.ano||y.data?` (${y.data?y.data.slice(0,4):y.ano})`:""}`).join("; ")}.`
    :`É a primeira edição deste projeto pela associação. Por isso ele começa em escala possível de cumprir, com parceiro técnico [completar: nome do parceiro que já faz este trabalho] e reunião de acompanhamento a cada mês.`;
  const X={m,f,est,meus,numeros:num,ia,quem,bairro:num?num.bairros.join(", "):bairro,pessoas:g.toLocaleString("pt-BR"),meses,orc},diz=t=>PL.trocar(t,X);
  const local=cheio(R.territorio_txt)||!num?bairro:`${num.bairros.join(num.bairros.length===2?" e ":", ")}${cheio(p.municipio)?`, em ${p.municipio}`:""}`;
  const nv=(orc.linhas.find(l=>/^(?:edi|mutir)/.test(l.un))||{}).n,vezes=t=>nv?t.replace(/^\d+ (edições|mutirões)/,(_,w)=>`${nv} ${nv===1?{"edições":"edição","mutirões":"mutirão"}[w]:w}`):t;   // a meta segue o que o orçamento paga
  const pj={nome:m.nome,area:(x.na&&x.na[0])||m.areas[0],modelo:m.id,
    diagnostico:`${m.problema} ${local?`O projeto atende ${local}.`:"[completar: bairros ou cidade que o projeto atende]"}\n${num?num.texto:`[completar: ${m.levantar}, com a fonte e o ano]`}${ia&&ia.justificativa?`\n${diz(ia.justificativa)}`:""}\n${hist}`,
    publico:`${m.publico[0].toUpperCase()+m.publico.slice(1)}. Meta de ${g.toLocaleString("pt-BR")} ${m.formato==="verde"||m.formato==="mapa"?"participações":"pessoas"} no período. ${f.inclusao}`,
    objetivo:`${m.objetivo}${bairro?`, em ${p.municipio||bairro}`:""}, em ${meses} meses.`,especificos:m.especificos.join("\n"),
    metas:m.metas.map(([a,i,q])=>`${vezes(sub(a))} | ${i} | até ${ateMes(q)}`).join("\n"),
    cronograma:f.etapas.map(([a,i0,i1,r])=>{const a1=mesAno(em(i0)),b1=ateMes(i1);return `${a} | ${a1===b1?a1:`${a1} a ${b1}`} | ${r}`;}).join("\n"),
    equipe:f.equipe.map((q,i)=>i===0&&cheio(p.representante)?`${q} [completar: nome e formação]`:q).join("\n"),orcamento:orc.texto,
    monitoramento:`${f.acompanhamento} A cada três meses, um relatório compara o previsto e o alcançado. As despesas são pagas por transferência, da conta só do projeto, e entram na prestação de contas com nota fiscal. Risco principal e resposta: ${f.risco[0].toLowerCase()+f.risco.slice(1)}`,
    sustentabilidade:`${m.continua} Parceiros a procurar: ${m.parceiros}.`,metodologia:ia&&ia.metodologia?diz(ia.metodologia):"",
    _meses:meses,_pessoas:g,_valor:valor,_origem:T.origem,_inicio:ini,_fim:fimP,_hipotese:valor?"":"O edital lido não diz o valor por projeto. O orçamento usa R$ 50 mil só como exemplo de divisão.",
    _levantar:num?m.levantar:"",_precos:orc.comPreco,_passa:orc.passa};
  if(ia)pj.texto_ia="sim";const K=criteriosDo(e.id,c,caso,G).criterios;if(K.length)pj.respostas=PL.respostas(K,{...X,pj});
  return pj;
}
/* R103: o projeto pronto, sem edital escolhido. É o mesmo texto das ideias de plano; o orçamento é só um exemplo de divisão e a tela diz isso.
   R115: quando o banco tem casos deste tipo já pagos ou com plano aprovado, o exemplo parte do valor do meio deles, e não de um número qualquer */
const milhar=v=>v>=100000?Math.round(v/5000)*5000:Math.round(v/1000)*1000;
function pronto(m,est,G,hoje,comum){
  const f=(G.planos.formatos||{})[m.formato]||((G.feitos||{}).formatos||{})[m.formato],cs=((G.feitos_casos||{}).casos||{})[m.id]||null,base=cs?Math.max(5000,milhar(Math.min(cs.faixa[1],TETO_EXEMPLO))):PADRAO,t=trajetoria(est,G,hoje),prox=t.eventos.filter(x=>proprias(m.palavras).some(w=>new RegExp(w).test(norm((x.titulo||"")+" "+(x.texto||""))))),meus=(prox.length?prox:t.eventos.filter(x=>m.areas.slice(0,2).includes(x.area))).slice(0,3);
  const pj=montar({m,f,meus,parecido:prox.length>0,na:[]},{id:"",titulo:"",fim:""},comum?{preparo:{comum}}:null,est,{},G,hoje,{valor:cs?base:null,moeda:"BRL",origem:"sem edital escolhido"});
  pj._hipotese=`O orçamento reparte ${base.toLocaleString("pt-BR",{style:"currency",currency:"BRL",maximumFractionDigits:0})} só como exemplo${cs?cs.faixa[1]>TETO_EXEMPLO?", abaixo do que os casos do banco costumam receber":", perto do valor do meio dos casos do banco":""}. Troque pelo valor que a fonte aceita, com três cotações por item.`;
  return {id:m.id,nome:m.nome,resumo:m.resumo,formato:f.nome,porque:[],encaixe:null,modo:meus.length?"com experiência":"estreia",experiencia:m.experiencia||f.experiencia,usa:meus.map(y=>y.titulo||y.texto),meses:pj._meses,pessoas:pj._pessoas,valor:null,valor_origem:pj._origem,cambio:"",
    publico:m.publico,risco:f.risco,parceiros:m.parceiros,levantar:m.levantar,areas:m.areas,pontos:null,projeto:pj,casos:cs,exemplo:base,para:m.para||"",fontes:m.fontes||[]};
}
/* a prateleira inteira: os dez pares com fonte, os já feitos por associações e todos os outros modelos. Nenhum fica de fora */
function prateleira(est,G,hoje,comum){
  const B=[...((G.planos||{}).modelos||[]),...((G.feitos||{}).modelos||[])],K=(G.prontos||{}).projetos||[],usa=new Set(K.map(x=>x.modelo));
  const l=[...K.map(x=>({...pronto(B.find(m=>m.id===x.modelo),est,G,hoje,comum),fonte:x.fonte,fontes:[x.fonte],para:x.para,exige:x.exige,falta:x.falta})),...B.filter(m=>!usa.has(m.id)).map(m=>pronto(m,est,G,hoje,comum))];
  const n=x=>x.casos?x.casos.entidades:0;return l.sort((a,b)=>n(b)-n(a));
}
/* o rascunho vira um projeto da associação */
function adotar(plano,novoId){const p={...plano.projeto};for(const k of Object.keys(p))if(k[0]==="_")delete p[k];return {...p,id:novoId,origem:"plano do Farol",nome:plano.nome};}

/* ---------- a lei em cada fase ---------- */
function regime(e,caso,c){
  if((c||{}).regime)return c.regime;const f=caso||{},t=norm(`${e.titulo||""} ${f.modalidade||""} ${(f.contas||{}).fonte||""}`);
  if(/rouanet|salic|pronac/.test(t))return "rouanet";
  if(f.judicial)return "judicial";
  if(/aldir blanc|\bpnab\b|execucao cultural/.test(t)||f.esfera&&f.esfera!=="privada"&&(f.areas||[])[0]==="cultura"&&!f.publica)return "cultura";
  if(f.esfera==="federal")return "parceria_federal";if(f.esfera==="estadual")return "parceria_goias";if(f.esfera==="municipal")return "parceria_goiania";
  if(/US\$|EUR|€|USD/.test(String(e.valor||""))||/internacional/.test(f.territorio||""))return "internacional";
  return "privado";
}
const FASE={};
function faseDe(estado,G){const x=((G.questionario||{}).fases||[]).find(y=>y[0]===estado);return x?{estado:x[0],nome:x[1],lei:x[2],faz:x[3]}:{estado:"em_preparacao",nome:"Em inscrição",lei:"inscricao",faz:""};}
function leiDaFase(rid,fase,G){const r=((G.fases||{}).regimes||[]).find(x=>x.id===rid);return {regime:r,itens:((r||{}).fases||{})[fase]||[]};}
/* o prazo de recurso escrito no edital vale mais que o da regra geral */
function recursoDoEdital(e,caso,G){
  const lt=((G.leituras||{}).leituras||{})[e.id]||{},ls=(caso||{}).criterios_lidos||{};
  if(ls.recurso_dias)return {dias:ls.recurso_dias,uteis:ls.recurso_uteis!==false,origem:"lido pelo sistema no edital: "+(ls.recurso_trecho||"")};
  for(const t of [lt.recurso,(caso||{}).recurso]){const m=norm(t).match(/(\d{1,2})\s*(?:\([a-z ]+\)\s*)?dias?\s*(uteis|corridos)?/);if(m)return {dias:+m[1],uteis:m[2]==="uteis",origem:"lido no edital: "+String(t).slice(0,140)};}
  return null;
}
function obrigacoes(e,caso,c,G,hoje){
  const d=(c||{}).datas||{},x=(c||{}).execucao||{},rid=regime(e,caso,c),R=((G.fases||{}).regimes||[]).find(y=>y.id===rid),saida=[],feito=(c||{}).lei||{},aj=(c||{}).prazos||{};
  const poe=(id,nome,em,base,extra)=>{if(ehData(em))saida.push({id,nome,em:em.slice(0,10),base,feito:!!feito[id],cai:util(em,G)?"":`cai em ${feriado(em,G)||(semana(em)===0?"domingo":"sábado")}: confirme se passa para ${br(proximoUtil(em,G))}`,...extra});};
  const rec=recursoDoEdital(e,caso,G);
  if(ehData(d.resultado)&&["submetida","em_recurso","nao_selecionada"].includes(c.estado)){
    const it=(((R||{}).fases||{}).recurso||[]).find(y=>y.prazo&&["publicacao","resultado","recebimento"].includes(y.prazo.conta_de)&&!/dispensa/.test(y.id));
    const p=ehData(d.recurso_ate)?null:rec||(it?{dias:it.prazo.dias,uteis:it.prazo.uteis,origem:it.base+" (regra geral; o edital pode mudar)"}:null);
    if(ehData(d.recurso_ate))poe("recurso","Último dia para recorrer",d.recurso_ate,"data que você informou",{fase:"recurso",fatal:true});
    else if(p)poe("recurso","Último dia para recorrer",p.uteis?maisUteis(d.resultado,p.dias,G):mais(d.resultado,p.dias),`${plural(p.dias,"dia","dias")} ${p.uteis?"úteis":"corridos"}, ${p.origem}`,{fase:"recurso",fatal:true,estimado:true});
  }
  const ref={fim_vigencia:x.fim,inicio_vigencia:x.inicio,recebimento:d.notificacao};
  const ativas={selecionada:["celebracao"],em_execucao:["celebracao","execucao","contas","encerramento"],prestacao_de_contas:["contas","encerramento"],encerrada:["encerramento"]}[(c||{}).estado]||[];
  for(const f of ativas)for(const it of ((R||{}).fases||{})[f]||[]){
    if(!it.prazo&&aj[it.id]==null)continue;const pz={...(it.prazo||{}),...(aj[it.id]!=null?{dias:+aj[it.id]}:{})};
    if(pz.conta_de==="cada_12_meses"){if(!ehData(x.inicio)||!ehData(x.fim))continue;for(let a=1;a<=6;a++){const dd=maisMeses(x.inicio,12*a);if(dd>=x.fim)break;poe(`${it.id}_${a}`,`${it.texto} (${a}º ano)`,mais(dd,pz.dias),it.base,{fase:f});}continue;}
    const r=ref[pz.conta_de];if(!ehData(r))continue;if(pz.conta_de==="recebimento"&&!ehData(d.notificacao))continue;
    poe(it.id,it.texto,pz.antes?mais(r,-pz.dias):pz.uteis?maisUteis(r,pz.dias,G):mais(r,pz.dias),it.base+(aj[it.id]!=null?" (prazo ajustado por você)":""),{fase:f});
  }
  for(const [i,q] of ((c||{}).parcelas||[]).entries())if(ehData(q.em)&&!q.recebida)poe("parcela_"+i,`Parcela ${q.nome||i+1}: ${reais(numero(q.valor)||0)}`,q.em,"plano de desembolso",{fase:"execucao"});
  if(ehData(d.resultado_previsto)&&c.estado==="submetida"&&!ehData(d.resultado))poe("resultado_previsto","Resultado previsto",d.resultado_previsto,"data do edital",{fase:"resultado"});
  return saida.sort((a,b)=>a.em<b.em?-1:a.em>b.em?1:0);
}

/* ---------- o dinheiro do projeto aprovado ---------- */
function financeiro(c,pj){
  const prev=orcamento((pj||{}).orcamento).linhas,g=((c||{}).gastos||[]).filter(x=>cheio(x.item)||cheio(x.valor)),x=(c||{}).execucao||{},al=[];
  const it=prev.map(p=>{const usado=g.filter(y=>norm(y.item)===norm(p.item)).reduce((s,y)=>s+(numero(y.valor)||0),0);return {item:p.item,previsto:p.total||0,usado,saldo:(p.total||0)-usado};}),solto=g.filter(y=>!prev.some(p=>norm(p.item)===norm(y.item)));
  const receb=((c||{}).parcelas||[]).filter(y=>y.recebida).reduce((s,y)=>s+(numero(y.valor)||0),0),gasto=g.reduce((s,y)=>s+(numero(y.valor)||0),0),total=numero((c||{}).valor_aprovado)||it.reduce((s,y)=>s+y.previsto,0);
  it.filter(y=>y.usado>y.previsto+.01).forEach(y=>al.push(`${y.item}: gasto acima do previsto em ${reais(y.usado-y.previsto)}. Peça a mudança do plano antes de pagar mais.`));
  if(solto.length)al.push(`${plural(solto.length,"gasto sem item","gastos sem item")} no plano de trabalho: pode ser recusado nas contas.`);
  g.forEach(y=>{if(ehData(y.em)&&(ehData(x.inicio)&&y.em<x.inicio||ehData(x.fim)&&y.em>x.fim))al.push(`${y.item||"Gasto"} de ${br(y.em)}: fora da vigência.`);if(!cheio(y.doc))al.push(`${y.item||"Gasto"}${ehData(y.em)?` de ${br(y.em)}`:""}: sem nota fiscal ou recibo.`);if(y.forma==="dinheiro")al.push(`${y.item||"Gasto"}: pago em dinheiro. A regra é transferência para a conta do fornecedor.`);});
  if(gasto>receb+.01&&receb)al.push("O gasto passou do que foi recebido.");
  return {itens:it,soltos:solto,recebido:receb,gasto,saldo:receb-gasto,total,percentual:total?Math.round(gasto/total*100):0,alertas:[...new Set(al)].slice(0,12)};
}

/* ---------- as inscrições permanentes: o que já está pronto e o que falta ---------- */
const SINONIMO={equipe:"curriculos",estrutura:"fotos_sede",projeto:"_projeto",orcamento:"_projeto",plano_acao:"plano_acao",requerimento:"_farol",declaracao:"_farol"};
function inscricao(f,est,hoje){
  const s=(est.inscricoes||{})[f.id]||{},mk=s.itens||{},p=est.perfil||{};
  const it=f.requisitos.map((r,i)=>{const k=SINONIMO[r.doc]||r.doc,d=(est.docs||{})[k];let ok=false,pq="";
    if(mk[i]===true)ok=true,pq="você marcou como pronto";else if(mk[i]===false)pq="você marcou que falta";
    else if(k==="_projeto"){ok=(est.projetos||[]).some(x=>cheio(x.objetivo)&&cheio(x.metas));pq=ok?"há projeto escrito":"escreva um projeto";}
    else if(k==="_farol"){pq="o Farol prepara o texto; assinar é do representante";}
    else if(k==="dirigentes"){ok=!!(d&&d.tem);pq=ok?"guardado":"relação dos dirigentes: fora do painel";}
    else if(k==="experiencia"){ok=(p.experiencias||[]).some(x=>!["marco","titulo"].includes(x.tipo)&&(x.provas||[]).length);pq=ok?"há prova na linha do tempo":"junte provas na linha do tempo";}
    else if(d&&d.tem){const venc=ehData(d.vence_em)&&d.vence_em<hoje;ok=!venc;pq=venc?`venceu em ${br(d.vence_em)}`:"guardado em Documentos";}
    else pq=r.doc?"falta em Documentos":"confira e marque";
    return {...r,i,ok,porque:pq,doc_id:k};});
  const pr=it.filter(x=>x.ok).length,vence=ehData(s.vence)?s.vence:ehData(s.deferida)&&f.validade_meses?maisMeses(s.deferida,f.validade_meses):"";
  return {ficha:f,estado:s.estado||(L.registro(p,f.id)==="tem"?"ativa":""),itens:it,prontos:pr,total:it.length,vence,registro:s};
}
const EST_INSC=[["","Não comecei"],["preparo","Juntando os papéis"],["protocolada","Pedido enviado"],["exigencia","Órgão pediu correção"],["ativa","Tenho, está valendo"],["negada","Foi negada"],["nao_quero","Não serve para nós"]];

/* ---------- o que destrava mais editais ---------- */
function alavancas(lista){          // lista: [{e,av}] só dos editais que servem
  const m=new Map(),poe=(k,nome,e,tipo)=>{const x=m.get(k)||{nome,tipo,editais:[]};x.editais.push(e.id);m.set(k,x);};
  for(const {e,av} of lista){av.faltam.filter(d=>!["plano_trabalho","orcamento"].includes(d.id)&&!d.preparado).forEach(d=>poe("d:"+d.id,d.nome,e,"documento"));
    av.portao.itens.filter(x=>x.situacao==="nao"&&/^cond_/.test(x.id)).forEach(x=>poe("r:"+x.id.replace(/_\d+$/,""),x.nome,e,"registro"));}
  return [...m.values()].map(x=>({...x,quantos:x.editais.length})).sort((a,b)=>b.quantos-a.quantos);
}

/* ---------- o resultado publicado: a associação procura o próprio nome, aqui, sem ninguém saber ---------- */
const VAZIAS=new Set("a o as os de da do das dos e em no na para com associacao instituto fundacao organizacao sociedade civil ltda".split(" "));
function achaNome(ls,p){
  const cn=String(p.cnpj||"").replace(/\D/g,""),toks=[...new Set(norm(String(p.razao_social||"").replace(/\([^)]*\)/g," ")).split(/[^a-z0-9]+/).filter(x=>x.length>2&&!VAZIAS.has(x)))];
  if(!cn&&toks.length<2)return null;let melhor=null;
  for(const l of ls||[]){const n=norm(l),dig=l.replace(/\D/g,"");const s=cn&&dig.includes(cn)?1:toks.filter(t=>new RegExp(`\\b${t}\\b`).test(n)).length/(toks.length||1);if(s>=.75&&(!melhor||s>melhor.s))melhor={s,linha:l};}
  if(!melhor)return null;const n=norm(melhor.linha);
  return {linha:melhor.linha,certeza:melhor.s>=1?"nome igual":"nome parecido",situacao:/\b(?:inabilit|desclassific|nao selecion|nao classific|elimin|indefer|reprov|nao habilit)/.test(n)?"nao":/habilitad|classificad|selecionad|aprovad|homologad|deferid|contemplad|vencedor/.test(n)?"sim":/suplent|cadastro de reserva|lista de espera/.test(n)?"suplente":"ver"};
}
function avisosDeResultado(casos,RES,p,visto){
  const saida=[];for(const [id,c] of Object.entries(casos||{})){if(!["submetida","em_recurso","selecionada","nao_selecionada"].includes(c.estado))continue;const r=((RES||{}).resultados||{})[id];if(!r)continue;
    for(const a of r.achados||[]){const k=`${id}|${a.url}`;saida.push({id,chave:k,visto:!!(visto||{})[k],titulo:c.titulo||r.titulo,achado:a,nome:achaNome(a.linhas,p),lido:a.lido!==false});}}
  return saida.sort((a,b)=>String(b.achado.visto_em||"").localeCompare(String(a.achado.visto_em||"")));
}

/* ---------- A AGENDA: tudo o que tem dia certo, num lugar só ---------- */
const TIPOS={prazo:["Prazo do edital","#B3261E"],preparo:["Preparo","#2B62B8"],resultado:["Resultado","#6C3FB4"],recurso:["Recurso","#B3261E"],contas:["Obrigação do projeto","#0F6E5C"],certidao:["Documento vence","#B26A00"],inscricao:["Registro ou título","#0B7285"],visita:["Visita a empresa","#C96A00"],reuniao:["Reunião","#2B62B8"],evento:["Evento da associação","#0F6E5C"],tarefa:["Tarefa","#44546A"]};
function agenda(ctx,hoje){              // ctx: {est,G,casos:[{id,e,f,c,av}],prm}
  const {est,G,casos,prm}=ctx,ev=[],poe=(id,tipo,data,titulo,mais_)=>{if(ehData(data))ev.push({id,tipo,data:data.slice(0,10),titulo,...mais_});};
  for(const x of casos){const t=x.c.apelido||x.e.titulo||x.c.titulo||"",curto=t.length>70?t.slice(0,68)+"…":t;
    /* o pedido a empresa (R84) não tem prazo de edital: valem o dia de falar com ela e o de voltar a falar */
    if(x.c.empresa){const s=(est.empresas||{})[x.c.empresa.id]||{};if(x.c.estado==="em_preparacao"&&ehData(x.c.alvo))poe(`f_${x.id}`,"reuniao",x.c.alvo,`Levar o pedido: ${curto}`,{caso:x.id});if(ehData(s.retomar)&&["em_preparacao","submetida"].includes(x.c.estado))poe(`r_${x.id}`,"reuniao",s.retomar,`Voltar a falar: ${curto}`,{caso:x.id});}
    else if(x.c.estado==="em_preparacao"){if(ehData(x.e.fim))poe(`f_${x.id}`,"prazo",x.e.fim,`Inscrição fecha: ${curto}`,{caso:x.id,fatal:true});else if(ehData(x.c.alvo))poe(`f_${x.id}`,"prazo",x.c.alvo,`Dia escolhido para enviar: ${curto}`,{caso:x.id});const cr=L.cronograma(x.e,x.c,prm,hoje);if(cr)cr.marcos.forEach((m,i)=>poe(`m_${x.id}_${i}`,"preparo",m.em,`${m.nome}: ${curto}`,{caso:x.id,feito:!!((x.c.marcos||{})[i]),marco:i}));}
    obrigacoes(x.e,x.f,x.c,G,hoje).forEach(o=>poe(`o_${x.id}_${o.id}`,o.fase==="recurso"?"recurso":o.fase==="resultado"?"resultado":"contas",o.em,`${o.nome.length>90?o.nome.slice(0,88)+"…":o.nome}`,{caso:x.id,detalhe:curto,base:o.base,feito:o.feito,fatal:o.fatal,estimado:o.estimado,cai:o.cai,obrigacao:o.id}));}
  const D={...((prm||{}).documentos||{})};((G.questionario||{}).acervo||[]).forEach(a=>D[a.id]=D[a.id]||a);
  for(const [k,d] of Object.entries(est.docs||{})){if(!d||!d.tem||!D[k])continue;const v=ehData(d.vence_em)?d.vence_em:ehData(d.emitida_em)&&D[k].validade?mais(d.emitida_em,D[k].validade):"";if(v)poe(`d_${k}`,"certidao",v,`Vence: ${D[k].nome}`,{doc:k});}
  if(ehData((est.perfil||{}).mandato_fim))poe("mandato","certidao",est.perfil.mandato_fim,"Termina o mandato da diretoria",{doc:"ata_eleicao"});
  for(const f of G.inscricoes||[]){const s=inscricao(f,est,hoje);if(s.vence)poe(`i_${f.id}`,"inscricao",s.vence,`Renovar: ${f.nome}`,{inscricao:f.id});
    if(s.estado==="ativa")(f.obrigacoes||[]).forEach((o,i)=>{if(!/^\d\d-\d\d$/.test(o.mes_dia||""))return;let d=`${hoje.slice(0,4)}-${o.mes_dia}`;if(d<hoje)d=`${+hoje.slice(0,4)+1}-${o.mes_dia}`;poe(`io_${f.id}_${i}`,"inscricao",d,`${o.texto} (${f.nome})`,{inscricao:f.id,feito:((s.registro.feitas||{})[d]||false)});});
    if(ehData(s.registro.prazo))poe(`ip_${f.id}`,"inscricao",s.registro.prazo,`${s.estado==="exigencia"?"Responder ao órgão":s.estado==="negada"?"Recorrer da negativa":"Prazo"}: ${f.nome}`,{inscricao:f.id,fatal:true});}
  for(const a of est.agenda||[])poe(a.id,TIPOS[a.tipo]?a.tipo:"tarefa",a.data,a.titulo||"Sem título",{hora:a.hora||"",ate:a.ate||"",local:a.local||"",com:a.com||"",empresa:a.empresa||"",feito:!!a.feito,manual:true,nota:a.nota||"",caso:a.caso||""});
  return ev.sort((a,b)=>a.data<b.data?-1:a.data>b.data?1:String(a.hora||"99").localeCompare(String(b.hora||"99")));
}
/* a distância no horizonte: perto ocupa muito, longe ocupa pouco (0 é hoje, 1 é o fim da vista) */
const distancia=(dias,vista)=>dias<=0?0:Math.log(1+dias/3)/Math.log(1+(vista||120)/3);
/* o arquivo de agenda (.ics) que o Google Agenda, o Outlook e os outros programas leem, com aviso antes */
function ics(ev,nome){
  const x=t=>String(t||"").replace(/\\/g,"\\\\").replace(/([,;])/g,"\\$1").replace(/\r?\n/g,"\\n"),dob=l=>{const e=new TextEncoder();let s="",n=0,o="";for(const ch of l){const k=e.encode(ch).length;if(n+k>73){o+=s+"\r\n ";s="";n=1;}s+=ch;n+=k;}return o+s;};
  const d=s=>s.replace(/-/g,""),L_=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//AMC Jardim America//Farol de Alexandria//PT-BR","CALSCALE:GREGORIAN",`X-WR-CALNAME:${x(nome||"Farol de Alexandria")}`];
  for(const e of ev){if(e.feito)continue;L_.push("BEGIN:VEVENT",`UID:${e.id}-${d(e.data)}@farol`,`DTSTAMP:${d(e.data)}T000000Z`);
    if(/^\d\d:\d\d$/.test(e.hora||"")){const h=e.hora.replace(":",""),a=/^\d\d:\d\d$/.test(e.ate||"")?e.ate.replace(":",""):String(Math.min(23,+h.slice(0,2)+1)).padStart(2,"0")+h.slice(2);L_.push(`DTSTART:${d(e.data)}T${h}00`,`DTEND:${d(e.data)}T${a}00`);}else L_.push(`DTSTART;VALUE=DATE:${d(e.data)}`,`DTEND;VALUE=DATE:${d(mais(e.data,1))}`);
    L_.push(`SUMMARY:${x(e.titulo)}`);const de=[e.detalhe,e.base&&`Base: ${e.base}`,e.com&&`Com: ${e.com}`,e.nota].filter(Boolean).join("\n");if(de)L_.push(`DESCRIPTION:${x(de)}`);if(e.local)L_.push(`LOCATION:${x(e.local)}`);
    for(const t of e.fatal?["-P7D","-P2D","-PT9H"]:e.hora?["-P1D","-PT1H"]:["-P3D"])L_.push("BEGIN:VALARM","ACTION:DISPLAY",`DESCRIPTION:${x(e.titulo)}`,`TRIGGER:${t}`,"END:VALARM");L_.push("END:VEVENT");}
  L_.push("END:VCALENDAR");return L_.map(dob).join("\r\n")+"\r\n";
}

/* ---------- O QUE FAZER HOJE: de tudo, o que vem primeiro ---------- */
function hojeNoFarol(ctx,ev,avisos,hoje){
  const {est,G}=ctx,A=[],poe=(urg,titulo,porque,ir,rot)=>A.push({urg,titulo,porque,ir,rot});
  avisos.filter(a=>!a.visto).slice(0,4).forEach(a=>poe(1000,`Saiu publicação: ${a.titulo}`,a.nome?`${a.nome.situacao==="sim"?"O nome aparece na lista":a.nome.situacao==="nao"?"O nome aparece como não aprovado":"O nome aparece no documento"}. Confira no oficial.`:"Confira se é o resultado e registre.",{pagina:"processos",caso:a.id},"Ver"));
  for(const e of ev){if(e.feito)continue;const n=entre(hoje,e.data);if(n<-30)continue;const ir=e.caso?{pagina:"processos",caso:e.caso}:e.inscricao?{pagina:"inscricoes",ficha:e.inscricao}:e.doc?{pagina:"associacao",aba:"documentos"}:{pagina:"agenda",dia:e.data};
    if(n<0){if(!e.manual&&e.tipo==="preparo")continue;poe(900+n,e.titulo,`era ${br(e.data)}, há ${plural(-n,"dia","dias")}`,ir,"Resolver");}else if(n<=(e.fatal?10:e.tipo==="certidao"?20:3))poe((e.fatal?800:600)-n*10,e.titulo,n===0?(e.hora?`hoje, às ${e.hora}`:"é hoje"):n===1?"é amanhã":`em ${n} dias, ${br(e.data)}`,ir,e.manual?"Abrir":"Fazer");}
  (ctx.casos||[]).filter(x=>x.c.estado==="em_preparacao"&&!ehData(x.e.fim)&&!ehData(x.c.alvo)).slice(0,3).forEach(x=>poe(500,"Escolha o dia de enviar",`${x.c.apelido||x.e.titulo}: inscrição sempre aberta. Com um dia marcado, o Farol monta o cronograma.`,{pagina:"processos",caso:`${x.id}/prazos`},"Marcar"));
  const q=questionario(est,G,hoje);
  q.impedem.forEach(x=>poe(700,"Há um impedimento a resolver",x.texto,{pagina:"associacao",aba:"questionario"},"Ver"));
  if(q.respondidas<q.total)poe(q.respondidas<12?650:200,q.respondidas?`Faltam ${q.total-q.respondidas} respostas no questionário`:"Responda o questionário da associação",q.proximas[0]?`A próxima que mais pesa: ${q.proximas[0].texto}`:"",{pagina:"associacao",aba:"questionario"},"Responder");
  const t=trajetoria(est,G,hoje);if(t.total&&t.provados<t.total)poe(180,`${plural(t.total-t.provados,"evento sem prova suficiente","eventos sem prova suficiente")}`,"Evento com foto, lista e relatório vale até três vezes mais na nota.",{pagina:"associacao",aba:"linha"},"Juntar provas");
  return A.sort((a,b)=>b.urg-a.urg);
}
/* o mesmo projeto em dois financiamentos ao mesmo tempo: a lei não deixa pagar a mesma despesa duas vezes */
function repetidos(casos){const m={};casos.filter(x=>["selecionada","em_execucao"].includes(x.c.estado)&&x.c.projeto).forEach(x=>(m[x.c.projeto]=m[x.c.projeto]||[]).push(x));return Object.values(m).filter(l=>l.length>1);}
/* o placar: o que o Farol previu e o que aconteceu */
function placar(casos){
  const fim=casos.filter(x=>["selecionada","em_execucao","prestacao_de_contas","encerrada","nao_selecionada"].includes(x.c.estado)),sim=fim.filter(x=>x.c.estado!=="nao_selecionada"),v=l=>l.reduce((s,x)=>s+(numero(x.c.valor_aprovado)||0),0);
  const prev=fim.filter(x=>(x.c.previsao||{}).nivel).map(x=>({titulo:x.c.titulo||x.e.titulo,previu:x.c.previsao.nivel,deu:x.c.estado!=="nao_selecionada"}));
  return {inscritos:casos.filter(x=>x.c.estado&&!["em_preparacao","dispensada"].includes(x.c.estado)).length,decididos:fim.length,aprovados:sim.length,taxa:fim.length?Math.round(sim.length/fim.length*100):null,captado:v(sim),pedido:casos.filter(x=>["submetida","em_recurso"].includes(x.c.estado)).reduce((s,x)=>s+(numero(x.c.valor_pedido)||0),0),previsoes:prev};
}

/* ---------- as emendas parlamentares (o arquivo público do Onisciente, lido do mesmo site) ---------- */
const AREA_EMENDA=[["pessoa_idosa",/idos|terceira idade|longevid/],["crianca_adolescente",/crianc|adolescen|infantil|juvent|menor aprendiz/],["saude",/saude|hospital|medic|terap|pcd|deficien|autis|cancer|oncolog/],["esporte",/esport|futebol|atlet|campeonat|corrida|jiu|karate|judo|capoeira|artes marciais|lutas/],["cultura",/cultur|music|teatro|danca|festiv|festa|carnaval|artist|quadrilha|livro|cinema/],["educacao",/educac|escola|curso|oficina|capacita|aula|ensino/],["meio_ambiente",/ambient|animal|animais|reciclag|sustentab|castrac|horta/],["direitos_humanos",/mulher|negr|lgbt|indigen|direitos humanos|violencia/],["tecnologia",/tecnolog|digital|inovac|informatica/],["desenvolvimento_local",/moradores|bairro|praca|comunit|comerciant|empreend/],["assistencia_social",/social|assistenc|vulnerab|famil|alimento|cesta|acolh/]];
const areasDaEmenda=e=>{const n=norm(`${e.finalidade||""} ${e.entidade||""} ${e.area||""}`),l=AREA_EMENDA.filter(([,r])=>r.test(n)).map(x=>x[0]);return l.length?l:["qualquer"];};
const nomeParl=n=>String(n||"").replace(/^(?:DEP(?:UTAD[OA])?\.?|VER(?:EADOR[A]?)?\.?|SEN(?:ADOR[A]?)?\.?)\s+/i,"").trim();
const idParl=(esfera,n)=>"p-"+esfera.slice(0,3)+"-"+norm(nomeParl(n)).replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,50);
/* grupo "sede": federal gasta fora da cidade por quem só tem sede aqui; não é dinheiro de Goiânia e fica de fora */
/* a emenda é da associação pelo CNPJ; sem CNPJ no cadastro, pelo nome, e a tela pede para conferir */
function emendas(D,est,R){
  if(!D||!Array.isArray(D.emendas))return null;const p=est.perfil||{},doc=String(p.cnpj||"").replace(/\D/g,""),PARA=new Set(["associacao","dos","das","de","do","da","e","os","as","a","o","em"]),chaves=x=>[...new Set(norm(x).replace(/[^a-z0-9 ]+/g," ").split(/\s+/).filter(w=>w.length>1&&!PARA.has(w)))],minhas=chaves(p.razao_social),N=D.entidades||{};
  const pareceNome=n=>{if(minhas.length<2)return false;const c=chaves(n);return minhas.filter(w=>c.includes(w)).length/minhas.length>=.85;},parece=e=>pareceNome(`${e.entidade||""} ${(N[e.cnpj]||{}).razao_social||""}`);
  const T=D.emendas.filter(e=>e.grupo!=="sede"&&e.parlamentar&&!/^(?:bancada|com\.|comiss|relator)/i.test(e.parlamentar)).map(e=>{const nat=(N[e.cnpj]||{}).natureza||"";return {...e,parl:idParl(e.esfera,e.parlamentar),areas:areasDaEmenda(e),osc:/associacao privada|fundacao privada|organizacao social/i.test(nat.normalize("NFD").replace(/[\u0300-\u036f]/g,"")),nossa:doc.length===14&&e.cnpj?e.cnpj===doc?"cnpj":"":parece(e)?"nome":""};});
  juntaRegistro(T,R,doc,pareceNome);
  const m={},ar=p.areas||[];for(const e of T){if(!e.osc||e.ano&&e.ano<+D.exercicio-1)continue;const x=m[e.parl]=m[e.parl]||{id:e.parl,nome:nomeParl(e.parlamentar),esfera:e.esfera,n:0,valor:0,pago:0,afins:0,moradores:0,menor:null,l:[]};x.n++;x.valor+=e.valor||0;x.pago+=e.pago||0;if(e.areas.some(a=>ar.includes(a)))x.afins++;if(/morador|bairro|comunitari/.test(norm(`${e.entidade} ${e.finalidade||""}`)))x.moradores++;if(e.valor&&(x.menor==null||e.valor<x.menor))x.menor=e.valor;x.l.push(e);}
  const parl=Object.values(m).map(x=>({...x,peso:x.afins*2+x.moradores*4+Math.min(x.n,20)*.5+(x.l.some(e=>e.nossa)?100:0)+(x.esfera==="municipal"?6:x.esfera==="estadual"?2:0)})).sort((a,b)=>b.peso-a.peso||b.valor-a.valor);
  return {todas:T,nossas:T.filter(e=>e.nossa),parl};
}
const passoEmenda=e=>{const s=norm(e.situacao);return /nao acatad|cancelad|rejeitad/.test(`${s} ${norm(e.andamento)}`)&&!((e.pago||0)>0)?0:(e.pago||0)>0||(e.recebido||0)>0||(e.pago_pelo_estado||0)>0||/pagamento efetuado|^paga pelo estado|^pago$/.test(s)?4:(e.liquidado||0)>0||/\ba pagar|\bem pagamento/.test(s)?3:(e.empenhado||0)>0||/^empenhada pelo estado|^empenhado$|^assinado$|^termo publicado$/.test(s)?2:1;};
/* R137: o registro do próprio Eldorado, com as emendas de 2020 em diante de cada entidade de Goiás. O Onisciente traz o exercício corrente; a emenda do ano
   passado só está aqui. A mesma emenda nas duas fontes é uma só: pelo número ou, quando o número muda de uma para outra, pelo parlamentar, o ano e o valor */
const chaveEmenda=e=>e.chave||(e.esfera&&e.ano&&e.numero?`${e.esfera[0]}${e.ano}/${e.numero}`:"");
function juntaRegistro(T,R,doc,pareceNome){
  if(!R||!R.itens)return;const C=R.campos||[],L=[];
  if(doc.length===14){if(R.itens[doc])L.push([doc,"cnpj"]);}else for(const c of Object.keys(R.itens))if(pareceNome(R.itens[c][0]))L.push([c,"nome"]);
  const usadas=new Set();
  for(const [cnpj,nossa] of L){
    const H=(R.itens[cnpj][1]||[]).map(l=>Object.fromEntries(C.map((k,i)=>[k,l[i]]))),par=new Map();
    const cabe=e=>e.nossa&&!usadas.has(e)&&(!e.cnpj||e.cnpj===cnpj);
    for(const h of H){const e=h.chave&&T.find(x=>cabe(x)&&chaveEmenda(x)===h.chave);if(e){par.set(h,e);usadas.add(e);}}
    for(const h of H){if(par.has(h))continue;const e=T.find(x=>cabe(x)&&x.esfera===h.esfera&&x.ano===h.ano&&idParl(x.esfera,x.parlamentar)===idParl(h.esfera,h.parlamentar)&&Math.abs((x.valor||0)-(h.valor||0))<.01);if(e){par.set(h,e);usadas.add(e);}}
    for(const h of H){
      const id="g-"+(h.chave||`${h.esfera[0]}${h.ano}/${h.numero||idParl(h.esfera,h.parlamentar)+"-"+Math.round(h.valor||0)}`).replace(/[^a-z0-9]+/gi,"-"),e=par.get(h);
      if(e){e.tambem=id;for(const k of ["pago","empenhado"])e[k]=Math.max(e[k]||0,h[k]||0);for(const k of ["termo","processo","finalidade"])if(!e[k]&&h[k])e[k]=h[k];if((h.pago||0)>0)e.pago_em=h.data;continue;}
      const {data,...x}=h;T.push({...x,id,cnpj,entidade:R.itens[cnpj][0],registro:true,pago_em:(h.pago||0)>0?data:"",empenhos:[],grupo:"destino",parl:idParl(h.esfera,h.parlamentar),areas:areasDaEmenda(h),osc:true,nossa});
    }
  }
}
/* o processo que acompanha a emenda: pelo endereço dela, pela chave ou, no que a pessoa registrou à mão, pelo número do processo */
const soDig=x=>String(x||"").replace(/\D/g,"");
function casoDaEmenda(casos,e){
  const l=Object.entries(casos||{}),k=chaveEmenda(e),pr=soDig(e.processo);
  return l.find(([,c])=>c.emenda&&(c.emenda===e.id||c.emenda===e.tambem||k&&c.emenda_chave===k))||pr.length>=8&&l.find(([,c])=>!c.emenda&&!c.empresa&&soDig(c.protocolo)===pr)||null;
}
const foraEmenda=e=>chaveEmenda(e)||e.id,valorEm=v=>v?v.toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g,"_").replace(".",",").replace(/_/g,"."):"";
const FASE_EMENDA=["","submetida","selecionada","selecionada","em_execucao"],ORDEM_EM=["em_preparacao","submetida","em_recurso","selecionada","em_execucao"];
function novoCasoEmenda(e,hoje,link){
  const t=`Emenda ${e.numero||""} de ${nomeParl(e.parlamentar)}`.replace(/\s+/g," "),c={conferidos:{},estado:FASE_EMENDA[passoEmenda(e)]||"submetida",em:hoje,titulo:t,emenda:e.id,protocolo:e.processo||"",valor_aprovado:valorEm(e.valor),link,
    foto:{em:hoje,e:{id:"",titulo:t,orgao:e.orgao||((e.empenhos||[])[0]||{}).orgao||"",fim:"",valor:e.valor?reais(e.valor):"",objeto:e.finalidade||"",url:link,classe:"apta",condicoes:[],motivos:[],iguais:[]},f:{areas:(e.areas||[]).filter(a=>a!=="qualquer"),esfera:e.esfera,publica:true,emenda:false,judicial:false,documentos:[],leis:[]}}};
  return ligaEmenda(c,e,hoje);
}
/* leva ao processo o que a fonte pública diz: o passo, o termo e o que já foi pago. Só completa o que está vazio, nunca volta uma fase nem passa da execução */
function ligaEmenda(c,e,hoje){
  const p=passoEmenda(e),antes=c.emenda_passo||0,k=chaveEmenda(e);let mudou=false;const poe=(x,v)=>{if(v&&c[x]!==v){c[x]=v;mudou=true;}};
  poe("emenda",e.id);poe("emenda_chave",k);if(!c.termo)poe("termo",e.termo);if(!c.protocolo)poe("protocolo",e.processo);
  if(p!==c.emenda_passo){c.emenda_passo=p;(c.emenda_andamento=c.emenda_andamento||[]).push({em:hoje,passo:p});mudou=true;
    const alvo=ORDEM_EM.indexOf(FASE_EMENDA[p]),la=ORDEM_EM.indexOf(c.estado);if(p>antes&&la>=0&&alvo>la){c.estado=FASE_EMENDA[p];c.em=hoje;}}
  if((e.pago||0)>0){const v=valorEm(e.pago),l=c.parcelas=c.parcelas||[],x=l.find(y=>y.da_fonte);
    if(x){if(x.pago_fonte!==e.pago){x.pago_fonte=e.pago;x.valor=v;if(e.pago_em)x.em=e.pago_em;mudou=true;}}
    else if(!l.length){l.push({nome:"Pago, segundo a fonte pública",em:e.pago_em||"",valor:v,recebida:true,da_fonte:true,pago_fonte:e.pago});mudou=true;}}
  c.emenda_mudou=mudou;return c;
}
/* R137: a emenda achada pelo CNPJ entra sozinha no acompanhamento. Por dentro da janela de três exercícios; a mais antiga fica mapeada, com o botão. A achada só
   pelo nome espera a pessoa confirmar, a não acatada não vira processo, e a que a pessoa tirou não volta sozinha */
const recenteEm=(e,hoje)=>(e.ano||0)>=+hoje.slice(0,4)-2;
const idDoCaso=e=>"M-"+foraEmenda(e).toLowerCase().replace(/[^a-z0-9]+/g,"x");      // o mesmo em toda aba e em todo computador: não nascem dois
function acompanhaEmendas(E,nossas,hoje,novoId,linkDe){
  const r={novas:[],ligadas:0,andaram:[]},casos=E.casos=E.casos||{},fora=E.emendas_fora||{};
  for(const e of nossas||[]){
    if(e.nossa!=="cnpj")continue;const x=casoDaEmenda(casos,e);
    if(x){const c=x[1],tinha=c.emenda,p0=c.emenda_passo;ligaEmenda(c,e,hoje);if(c.emenda_mudou){if(!tinha)r.ligadas++;else if(p0!=null&&c.emenda_passo>p0)r.andaram.push(x[0]);r.mudou=true;}delete c.emenda_mudou;continue;}
    if(fora[foraEmenda(e)]||!recenteEm(e,hoje)||passoEmenda(e)===0)continue;
    let id=idDoCaso(e);if(casos[id])id=novoId("M-");const c=novoCasoEmenda(e,hoje,linkDe(e));c.foto.e.id=id;delete c.emenda_mudou;casos[id]=c;r.novas.push(id);r.mudou=true;
  }
  return r;
}

/* ---------- a captação em empresas ---------- */
const ESTAGIO=[["","A avaliar"],["alvo","Escolhida"],["contato","Contato feito"],["visita","Visita marcada"],["proposta","Proposta entregue"],["apoia","Apoia a associação"],["nao","Não agora"]];
function empresas(lista,est,G){
  const p=est.perfil||{},ar=((G.areas_padrao)||{}),minhas=p.areas||[],cid=norm(p.municipio);
  return (lista||[]).map(x=>{const esg=x.esg||{},t=norm([esg.resumo,esg.apoios,(x.porta||{}).argumento,x.cnae].join(" "));let s=0;const pq=[];
    const na=minhas.filter(a=>ar[a]&&new RegExp(ar[a]).test(t));if(na.length){s+=8+6*Math.min(4,na.length);pq.push(`apoia ${na.slice(0,3).map(a=>((G.areas||{})[a]||a).toLowerCase()).join(", ")}`);}
    if(esg.classe==="ESG declarado"){s+=18;pq.push("tem programa social declarado");}else if(/cabe/i.test(esg.classe||"")){s+=10;pq.push("ainda sem programa social: dá para propor um");}
    if(cid&&norm(x.municipio)===cid){s+=12;pq.push(`fica em ${p.municipio}`);}if(/lucro real/i.test(x.regime||"")){s+=10;pq.push("lucro real: pode deduzir doação e patrocínio");}
    if((x.porta||{}).via)s+=6;if(esg.instituto)s+=4;if(esg.canal)s+=4;if(x.telefone)s+=2;if(/goi[aâ]s|goi[aâ]nia/i.test((esg.resumo||"")+(esg.apoios||"")))s+=6;return {...x,afinidade:lim(s,0,100),porque:pq};}).sort((a,b)=>b.afinidade-a.afinidade||String(a.nome).localeCompare(b.nome));
}
/* A CALCULADORA DAS LEIS DE INCENTIVO (R104): preencheu um campo, os outros se calculam. As tabelas vêm de tributos.json e o percentual de cada lei,
   de incentivos.json. e = {quem, ano, lei, regime, fixo (deduções da pessoa ou margem da empresa), ajuste (o fixo que se deduziu dos dois valores
   escritos), base:{c,v} (o campo que manda na conta), alvo:{c,v} (o percentual ou o valor destinado que a pessoa escolheu)}. */
const cent=x=>Math.round((x+1e-9)*100)/100;
function limiteDaLei(G,x,ano){if(x.limites)return x.limites[ano];if(x.limite!=null)return x.limite;const l=(G.incentivos||[]).find(y=>y.id===x.lei);return l?(+ano>=2027?l.percentual_efetivo_2027:l.percentual_efetivo_2026):null;}
function opcoesTributo(G,quem,ano){
  const T=G.tributos[quem],l=T.opcoes.map(x=>({...x,pct:x.lei||x.limites||x.limite!=null?limiteDaLei(G,x,ano):null}));
  if(quem==="pj"){const t={};l.forEach(x=>{if(x.teto&&x.pct!=null)t[x.teto]=Math.max(t[x.teto]||0,x.pct);});l.filter(x=>x.id==="todas").forEach(x=>{x.pct=+Object.values(t).reduce((a,b)=>a+b,0).toFixed(4);});}
  return l;
}
function impostoPF(T,liquido,bruto){
  if(!(liquido>0))return 0;const [,a,d]=T.faixas.find(f=>f[0]==null||liquido<=f[0]),r=T.reducao,red=bruto<=r.ate?r.valor:bruto<=r.fim?r.fixo-r.fator*bruto:0;
  return Math.max(0,liquido*a/100-d-Math.max(0,red));
}
function rendaDoImposto(T,imposto,ded){let a=0,b=1e5;while(impostoPF(T,b,b+ded)<imposto&&b<1e13)b*=2;for(let i=0;i<120;i++){const m=(a+b)/2;if(impostoPF(T,m,m+ded)<imposto)a=m;else b=m;}return b;}
const tributosPJ=(T,l)=>({imposto:l*T.irpj/100,adicional:Math.max(0,l-T.parcela_isenta_adicional)*T.adicional/100,csll:l*T.csll/100});
/* o que se escreve ou se cola num campo da calculadora (R131): aceita «1.000.000,00», «1,000,000.00», «1.000.000.00» e «1,5 milhão». No percentual, o
   ponto sozinho é decimal. O que não dá para ler fica como campo vazio, nunca como R$ 1,00 */
function lerValor(t,pct){
  if(typeof t==="number")return isFinite(t)?t:null;
  const m=/^\s*(-?)\s*(?:R\$)?\s*(-?)([\d.,\s]*\d[\d.,]*)\s*(mil|milh[oõaã][a-zãõ]*|mi|bi|bilh[oõaã][a-zãõ]*)?\s*%?\s*$/i.exec(String(t||"").replace(/\u00a0/g," "));if(!m)return null;
  let n=m[3].replace(/\s/g,"").replace(/[.,]+$/,"");const v=n.split(",").length-1,p=n.split(".").length-1,u=(m[4]||"").toLowerCase(),fim=n.length-1-Math.max(n.lastIndexOf(","),n.lastIndexOf("."));
  if(v&&p)n=n.lastIndexOf(",")>n.lastIndexOf(".")?n.replace(/\./g,"").replace(",","."):n.replace(/,/g,"");
  else if(v>1)n=n.replace(/,/g,"");else if(v)n=n.replace(",",".");
  else if(p>1)n=fim===3?n.replace(/\./g,""):n.slice(0,-fim-1).replace(/\./g,"")+"."+n.slice(-fim);
  else if(p&&fim===3&&!pct&&!u)n=n.replace(".","");
  const x=parseFloat(n)*(u==="mil"?1e3:u.startsWith("b")?1e9:u?1e6:1);return isFinite(x)?(m[1]||m[2]?-x:x):null;
}
/* quem escreve dois valores da renda (o faturamento e o lucro, ou o bruto e a base) vale nos dois, em qualquer ordem (R131): e.lucro e e.fat guardam o
   que foi escrito, e a margem ou a dedução sai deles. Apagar o campo apaga a lembrança */
function digita(e,c,texto){
  const pj=e.quem==="pj",v=lerValor(texto,c==="fixo"&&pj||c==="pct"),n={...e},vazio=!(v>0),b=(n.base||{}).c,fat=n.fat||(b==="bruto"?n.base.v:0);
  const dois=(f,l)=>{n.base={c:"bruto",v:f};n.ajuste=pj?l/f*100:f-l;return n;};
  delete n.neg;
  if(c==="fixo"){delete n.lucro;n.fixo=vazio?null:pj?Math.min(100,v):v;n.ajuste=null;return n;}
  if(v===0&&(c==="destino"||c==="pct")&&n.base){n.div={};n.alvo=null;return n;}          /* zero é zero; só o campo apagado volta ao máximo (R133) */
  if(vazio){
    if((c==="destino"||c==="pct")&&n.div&&!Object.keys(n.div).length)n.div=null;
    if(v<0&&pj&&(c==="liquido"||c==="imposto"))n.neg=1;
    if(c==="liquido"||c==="imposto"&&pj){delete n.lucro;n.ajuste=null;if(b===c)n.base=n.fat?{c:"bruto",v:n.fat}:null;return n;}
    if(c==="bruto"){delete n.fat;if(b===c){n.base=n.lucro?{c:"liquido",v:n.lucro}:null;if(n.lucro)n.ajuste=null;}return n;}
    if(b===c)n.base=null;else if((n.alvo||{}).c===c)n.alvo=null;return n;}
  if(c==="pct"){n.alvo={c,v:Math.min(100,v)};n.div=null;return n;}
  if(c==="destino")n.div=null;
  if(c==="destino"&&n.base&&n.base.c!=="destino"){n.alvo={c,v};return n;}
  if(c==="bruto"){n.fat=v;if(n.lucro&&v>=n.lucro)return dois(v,n.lucro);if(n.lucro)n.ajuste=null;}
  if(c==="liquido"||c==="imposto"&&pj){n.lucro=c==="imposto"?v/.15:v;if(fat&&n.lucro<=fat)return dois(fat,n.lucro);n.ajuste=null;}
  if(c==="imposto"&&!pj){delete n.lucro;delete n.fat;}
  n.base={c,v};return n;
}
/* a margem de partida da empresa é a do setor; o número dela, quando escrito, vale mais */
const setorDe=(T,id)=>T.setores.lista.find(x=>x.id===id)||T.setores.lista[0];
function setorDoCnae(T,cnae){const c=String(cnae||"").replace(/\D/g,"");let r=null,n=0;if(c)T.setores.lista.forEach(x=>(x.cnae||[]).forEach(k=>{if(c.startsWith(k)&&k.length>n){r=x.id;n=k.length;}}));return r||"geral";}
function calculaTributos(G,e){
  const T=G.tributos[e.quem],pj=e.quem==="pj",ops=opcoesTributo(G,e.quem,e.ano),op=ops.find(x=>x.id===e.lei)||ops[0],dev=op.devolve/100,maxPct=op.pct/dev;
  const fixo=e.ajuste!=null?e.ajuste:e.fixo!=null?e.fixo:pj?setorDe(T,e.setor).margem:0,r={op,ops,fixo,exemplo:pj&&e.ajuste==null&&e.fixo==null,limitePct:op.pct,maxPct,avisos:[]};
  if(pj&&e.regime&&e.regime!=="real")return {...r,sem:T.sem_abatimento};
  if(!e.base){if(e.neg)r.avisos.push("Com prejuízo não há imposto devido, então não há o que abater.");return r;}
  const {c,v}=e.base,alvoPct=(e.alvo||{}).c==="pct"?e.alvo.v:null;
  if(c==="bruto"||c==="liquido"){
    r.bruto=c==="bruto"?v:pj?v/(fixo/100):v+fixo;r.liquido=c==="liquido"?v:pj?v*fixo/100:Math.max(0,v-fixo);
    r.imposto=cent(pj?tributosPJ(T,r.liquido).imposto:impostoPF(T,r.liquido,r.bruto));
  }else{
    r.imposto=c==="imposto"?v:cent(v/((alvoPct||maxPct)/100));
    r.liquido=pj?r.imposto/(T.irpj/100):rendaDoImposto(T,r.imposto,fixo);r.bruto=pj?r.liquido/(fixo/100):r.liquido+fixo;
  }
  r.bruto=cent(r.bruto);r.liquido=cent(r.liquido);
  r.limite=cent(r.imposto*op.pct/100);
  r.destino=c==="destino"?v:(e.alvo||{}).c==="destino"?e.alvo.v:cent(alvoPct!=null?r.imposto*alvoPct/100:r.limite/dev);
  r.pct=r.imposto?(alvoPct!=null?alvoPct:c==="destino"||e.alvo?r.destino/r.imposto*100:maxPct):null;
  r.abate=Math.min(r.limite,cent(r.destino*dev));r.semVolta=cent(r.destino-r.abate);r.excede=cent(Math.max(0,r.destino-r.limite/dev));r.resta=cent(r.imposto-r.abate);
  r.leis=ops.map(x=>{const l=cent(r.imposto*x.pct/100);return {...x,valor:l,doar:cent(l/(x.devolve/100))};});
  if(pj){
    Object.assign(r,(({adicional,csll})=>({adicional:cent(adicional),csll:cent(csll)}))(tributosPJ(T,r.liquido)));
    const dl=limiteDaLei(G,{lei:"doacao_lei_9249"},e.ano),doar=dl==null?0:cent(r.liquido*dl/100),s=l=>{const t=tributosPJ(T,l);return t.imposto+t.adicional+t.csll;};
    if(doar)r.direta={pct:dl,doar,volta:cent(s(r.liquido)-s(r.liquido-doar))};
  }else{
    if(!r.imposto)r.avisos.push("Com esta renda não há imposto devido, então não há o que abater.");
    if((c==="bruto"||e.fixo!=null)&&r.imposto){const S=T.simplificado,simp=cent(impostoPF(T,r.bruto-Math.min(S.teto,r.bruto*S.percentual/100),r.bruto));
      if(simp<r.imposto)r.avisos.push(`Só a declaração completa abate. Na simplificada o imposto seria de ${reais(simp)}, ou ${reais(cent(r.imposto-simp))} a menos. Com estas deduções, a completa sai mais cara, mesmo com a destinação.`);}
    if(r.bruto>T.alta_renda)r.avisos.push("Renda acima de R$ 600.000,00 no ano pode cair no imposto mínimo das altas rendas. Quem paga esse complemento pode não ter ganho com a destinação. Confirme com o contador.");
  }
  if(r.excede)r.avisos.unshift(`O valor destinado passa do limite em ${reais(r.excede)}. Essa parte não volta do imposto.`);
  return r;
}

/* ---------- o máximo de cada lei e a divisão do valor entre elas (R107; titular, 29/12/2026) ----------
   e.div guarda a divisão: {n} é valor escrito em reais; {p} é parte do imposto e acompanha a renda. Sem e.div, a divisão é a do máximo ou a do total pedido.
   Na empresa, cada teto é separado e os tetos se somam. Na pessoa física, tudo cabe em 6% do imposto e só o esporte passa disso, até 7%. */
const DIRETA="direta";
function gruposDe(T,e,ops,base){
  const pj=e.quem==="pj",v=p=>cent(base*p/100),pc=id=>(ops.find(x=>x.id===id)||{}).pct||0;
  if(!pj){const total=Math.max(...ops.map(x=>x.pct)),comum=Math.max(...ops.filter(x=>x.id!=="esporte").map(x=>x.pct));return {total,comum,l:[{id:"comum",nome:`Dividem o limite de ${pt(comum)}% do imposto`,pct:comum,limite:v(comum),leis:ops.filter(x=>x.id!=="esporte").map(x=>x.id)},{id:"esporte",nome:`O esporte passa dos ${pt(comum)}% e leva o total a ${pt(total)}%`,pct:total,limite:v(total),leis:["esporte"]}]};}
  const l=T.tetos.map(([id,nome])=>{const x=ops.filter(y=>y.teto===id),pct=Math.max(...x.map(y=>y.pct));return {id,nome,pct,limite:v(pct),leis:x.map(y=>y.id)};});
  return {total:+l.reduce((a,g)=>a+g.pct,0).toFixed(4),l,pc};
}
const pt=n=>String(+(+n).toFixed(4)).replace(".",",");
function reparte(G,e){
  const T=G.tributos[e.quem],pj=e.quem==="pj",r=calculaTributos(G,{...e,lei:"todas"}),ops=r.ops.filter(x=>x.id!=="todas"&&x.id!=="sem_esporte"),div=e.div||null;
  if(r.sem)return r;
  const imp=r.imposto||0,dv=div&&div[DIRETA]||{},dMax=pj&&r.direta?r.direta.doar:0,dir=dv.m?dMax:cent(dv.n||0),dDed=Math.min(dir,dMax);
  /* artigo 26 (R108): o valor também entra como despesa, baixa o lucro e, com ele, o imposto que serve de base aos limites */
  const cota=x=>x.pct/x.devolve,desp=pj&&div?ops.filter(x=>x.despesa&&div[x.id]):[],t15=pj?T.irpj/100:0,livre=imp-dDed*t15;
  const base=pj?cent(Math.max(0,(livre-desp.reduce((a,x)=>a+(div[x.id].p!=null?0:div[x.id].n||0),0)*t15)/(1+desp.reduce((a,x)=>a+(div[x.id].p!=null?div[x.id].p/x.devolve:0),0)*t15))):imp,g=gruposDe(T,e,ops,base),max=pj?cent(g.l.reduce((a,x)=>a+x.limite,0)):cent(base*g.total/100);
  const partes=ops.map(x=>({...x,limite:cent(base*x.pct/100),maximo:cent(x.despesa&&pj?livre*cota(x)/(1+t15*cota(x)):base*cota(x)),v:0})),de=id=>partes.find(x=>x.id===id);
  if(div)partes.forEach(x=>{const d=div[x.id];x.v=!d?0:d.p!=null?cent(base*d.p/x.devolve):cent(d.n||0);});
  else if(imp){
    const pedido=e.alvo||(e.base||{}).c==="destino"?r.destino:max,k=max?Math.min(1,pedido/max):0,q=pj?g.l.map(x=>[x.leis[0],x.pct]):[["crianca",g.comum],["esporte",+(g.total-g.comum).toFixed(4)]];
    q.forEach(([id,p])=>{de(id).v=cent(base*p/100*k);});de(q[0][0]).v=cent(de(q[0][0]).v+pedido-partes.reduce((a,x)=>a+x.v,0));
  }
  const usa=x=>x.v*x.devolve/100,soma=l=>l.reduce((a,b)=>a+b,0);
  /* no esporte da empresa o limite é um só (R131): o comum vai até 2% e, com o de inclusão, os dois juntos vão até 4% */
  const inc=de("esporte_inclusao"),comum=inc?Math.min(usa(de("esporte")),de("esporte").limite):0,cabe=x=>x===inc?cent(Math.max(0,x.limite-comum)):x.limite;
  g.l.forEach(x=>{const l=x.leis.map(de);x.usado=cent(soma(l.map(usa)));x.abate=Math.min(x.limite,cent(soma(l.map(y=>Math.min(usa(y),cabe(y))))));x.sobra=cent(Math.max(0,x.limite-x.usado));});
  if(inc){const f=g.l.find(x=>x.id==="esporte");f.sobra=cent(Math.min(f.sobra,Math.max(0,inc.limite-comum-Math.min(usa(inc),cabe(inc)))));}
  const abate=pj?cent(soma(g.l.map(x=>x.abate))):Math.min(max,cent(soma(g.l.map(x=>x.abate)))),destino=cent(soma(partes.map(x=>x.v))),usado=cent(soma(g.l.map(x=>x.usado)));
  if(!pj){const [k,f]=g.l;f.limite=cent(Math.max(0,max-k.abate));f.abate=Math.min(f.limite,f.abate);f.sobra=cent(Math.max(0,f.limite-f.abate));k.sobra=cent(Math.min(Math.max(0,k.limite-k.abate),f.sobra));}
  partes.forEach(x=>{x.volta=cent(Math.min(usa(x),cabe(x)));});
  /* duas leis no mesmo limite: o que volta se reparte entre elas, na proporção de cada uma, e a soma nunca passa do limite (R131) */
  g.l.forEach(x=>{const l=x.leis.map(de),q=soma(l.map(y=>y.volta));if(q>x.abate+.005){let falta=x.abate;const k=l.filter(y=>y.volta);k.forEach((y,i)=>{y.volta=i===k.length-1?cent(falta):cent(y.volta*x.abate/q);falta-=y.volta;});}});
  const zero=v=>v<.05?0:cent(v),excede=zero(usado-abate),volta=dDed?poupa(T,r.liquido,dDed):0,v26=pj?cent(soma(partes.filter(x=>x.despesa).map(x=>x.v))):0,volta26=v26?cent(poupa(T,r.liquido,dDed+v26)-volta):0,avisos=r.avisos.filter(a=>!/passa do limite/.test(a));
  if(v26)partes.filter(x=>x.despesa&&x.v).forEach(x=>{x.volta=cent(x.volta+volta26*x.v/v26);});
  if(excede)avisos.unshift(`${reais(excede)} passam do limite. Essa parte não volta do imposto.`);
  if(dir>dMax+.01)avisos.unshift(`A doação direta passa em ${reais(cent(dir-dMax))} do que a lei aceita como despesa.`);
  if(de("esporte_inclusao")&&de("esporte_inclusao").v&&de("esporte").v)avisos.push("O esporte comum e o de inclusão dividem um limite só: juntos vão até 4% do imposto, e o comum, até 2%.");
  return {...r,partes,grupos:g.l,avisos,destino,pct:imp?destino/imp*100:null,abate,excede,limite:max,limitePct:g.total,semVolta:cent(destino-abate),resta:cent(base-abate),
    direta:pj&&r.direta?{...r.direta,v:dir,volta,voltaMax:r.direta.volta}:null,despesa:cent(volta+volta26),despesa26:volta26,semCsll:cent((de("rouanet26_patrocinio")||{despesa:0}).despesa?de("rouanet26_patrocinio").v*T.csll/100:0),total:cent(destino+dir),economia:cent(abate+volta+volta26),bolso:cent(destino+dir-abate-volta-volta26)};
}
const sTudo=(T,l)=>{const t=tributosPJ(T,l);return t.imposto+t.adicional+t.csll;},poupa=(T,l,v)=>cent(sTudo(T,l)-sTudo(T,Math.max(0,l-v)));
const semTotal=e=>({...e,base:(e.base||{}).c==="destino"?{c:"imposto",v:e.imp}:e.base,alvo:null});
/* o mesmo valor em cada forma de destinar (R108; titular, 30/12/2026): o que abate, o que a despesa economiza, o que custa a quem doa e o que chega ao projeto.
   Sem o imposto preenchido, vale para quem tem imposto de sobra e, na empresa, lucro acima da parcela do adicional */
function lado(G,e,valor){
  const T=G.tributos[e.quem],pj=e.quem==="pj",v=lerValor(valor),r=reparte(G,{...e,div:null,alvo:null});if(!(v>0)||r.sem)return null;
  const hip=r.imposto==null,l=hip?1e12:r.liquido,imp=hip?l*(T.irpj||10)/100:r.imposto,t15=(T.irpj||0)/100;
  const linhas=r.partes.map(x=>{const b=x.despesa?Math.max(0,imp-v*t15):imp,limite=cent(b*x.pct/100),abate=Math.min(limite,cent(v*x.devolve/100)),despesa=x.despesa?poupa(T,l,Math.min(v,l)):0,volta=cent(abate+despesa);
    return {id:x.id,nome:x.nome,area:x.area,tipo:x.tipo,devolve:x.devolve,pct:x.pct,vezes:x.pct/x.devolve*100,v,abate,despesa,volta,custo:cent(Math.max(0,v-volta)),cabe:hip?null:x.maximo,passa:!hip&&v>x.maximo+.01,csll:x.id==="rouanet26_patrocinio"&&x.despesa?cent(Math.min(v,l)*T.csll/100):0};});
  if(pj){const D=T.direta,pct=limiteDaLei(G,{lei:"doacao_lei_9249"},e.ano),cabe=hip?null:(r.direta||{}).doar||0,d=hip?v:Math.min(v,cabe),volta=poupa(T,l,d);linhas.push({id:DIRETA,nome:D.nome,area:D.area,tipo:D.tipo,devolve:0,pct,vezes:null,v,abate:0,despesa:volta,volta,custo:cent(v-volta),cabe,passa:!hip&&v>cabe+.01,csll:0});}
  return {v,hip,adicional:pj&&(hip||l>T.parcela_isenta_adicional),linhas};
}
/* as divisões prontas: cada uma preenche os limites com as leis da lista, na ordem */
function sugestoes(G,e){
  const T=G.tributos[e.quem],pj=e.quem==="pj",r=reparte(G,{...e,div:null,alvo:null});if(r.sem||!r.imposto)return [];
  const de=id=>r.partes.find(x=>x.id===id),lista=(T.sugestoes||[]).map(s=>{
    const div={},total=r.limitePct;let comum=pj?0:r.grupos[0].pct,usado=0;
    s.leis.forEach(id=>{if(id===DIRETA){div[id]={m:1};return;}const x=de(id);let p=x.pct;if(!pj){p=id==="esporte"?+(total-usado).toFixed(4):Math.min(p,comum);if(id!=="esporte")comum-=p;usado+=p;}if(p>0)div[id]={p};});
    const n={...semTotal({...e,imp:r.imposto}),div},q=reparte(G,n);delete n.imp;return {id:s.id,nome:s.nome,porque:s.porque,e:n,chega:q.total,volta:q.economia,custa:q.bolso,cem:q.total?cent(q.bolso/q.total*100):0};});
  const m=Math.min(...lista.map(x=>x.cem)),b=lista.filter(x=>x.cem===m).sort((a,c)=>c.chega-a.chega)[0];if(b)b.melhor=1;
  return lista;
}
/* ---------- os outros impostos que se destinam: ICMS, ISS e IPTU (R132; titular, 01/01/2027) ----------
   e.outros[imposto] guarda {v: o imposto escrito, div: {forma: {n: reais} ou {m: 1}}}. Cada programa tem a parte do imposto que pode abater e, às vezes, um
   teto por pessoa, que vale para os impostos dele somados. Não mistura com o imposto de renda: cada um tem o seu limite, e os totais se somam no fim. */
const outroVazio=(e,id)=>(e.outros||{})[id]||{};
function outros(G,e){
  const O=G.tributos.outros,nada={lista:[],total:0,volta:0,fundo:0,custo:0};if(!O)return nada;
  const lista=O.lista.filter(t=>t.quem.includes(e.quem)).map(t=>{const P=O.programas[t.programa],s=outroVazio(e,t.id),ano=s.v>0?cent(s.v*t.meses):null,limite=ano==null?0:cent(ano*P.porcao/100);
    const div=s.div||(ano!=null&&P.teto?{[P.formas[0].id]:{m:1}}:{});
    return {...t,ajuda:e.quem==="pf"&&t.ajuda_pf||t.ajuda,P,posta:!!s.div,v:s.v||null,ano,limite,formas:P.formas.map(f=>({...f,d:ano==null?null:div[f.id]||null,v:0,volta:0,maximo:ano==null?null:cent(Math.min(P.teto||Infinity,limite/(f.devolve/100)))}))};});
  const abate=t=>t.formas.reduce((a,f)=>a+f.v*f.devolve/100,0),posto=t=>t.formas.reduce((a,f)=>a+f.v,0);
  lista.forEach(t=>t.formas.forEach(f=>{if(f.d&&!f.d.m)f.v=cent(f.d.n||0);}));
  /* o máximo que a pessoa escolheu vem antes da doação que a conta põe sozinha, que fica só com o que sobra do teto */
  [...lista.filter(t=>t.posta),...lista.filter(t=>!t.posta)].forEach(t=>t.formas.filter(f=>f.d&&f.d.m).forEach(f=>{const irmas=lista.filter(x=>x.programa===t.programa).reduce((a,x)=>a+posto(x),0);f.v=cent(Math.max(0,Math.min((t.P.teto||Infinity)-irmas,(t.limite-abate(t))/(f.devolve/100))));}));
  lista.forEach(t=>{
    const soma=lista.filter(x=>x.programa===t.programa).reduce((a,x)=>a+posto(x),0),vale=t.P.teto&&soma>t.P.teto?t.P.teto/soma:1,bruto=abate(t)*vale;
    t.total=cent(posto(t));t.irmaos=lista.filter(x=>x!==t&&x.programa===t.programa&&posto(x)>0).map(x=>({curto:x.curto,v:cent(posto(x))}));t.taxa=cent(t.total*(t.P.taxa||0)/100);t.volta=cent(Math.min(t.limite,bruto));t.fundo=cent(t.formas.reduce((a,f)=>a+f.v*f.fundo/100,0));
    let falta=t.volta;const u=t.formas.filter(f=>f.v);u.forEach((f,i)=>{f.volta=i===u.length-1?cent(falta):cent(bruto?f.v*f.devolve/100*vale*t.volta/bruto:0);falta-=f.volta;f.custo=cent(f.v*(1+f.fundo/100)-f.volta);});
    t.custo=cent(t.total+t.fundo-t.volta);t.passaTeto=cent(Math.max(0,t.P.teto?soma-t.P.teto:0));t.passaLimite=cent(Math.max(0,bruto-t.limite));t.resta=t.ano==null?null:cent(t.ano-t.volta);});
  const s=c=>cent(lista.reduce((a,t)=>a+t[c],0));return {lista,total:s("total"),volta:s("volta"),fundo:s("fundo"),custo:s("custo")};
}
const comOutro=(e,id,s)=>({...e,outros:{...(e.outros||{}),[id]:s}});
function digitaOutro(e,id,texto){const v=lerValor(texto),s={...outroVazio(e,id)};if(v>0)s.v=v;else delete s.v;return comOutro(e,id,s);}
/* quem aumenta uma forma faz as outras cederem: primeiro as do mesmo imposto, depois as do outro imposto que divide o teto */
function divideOutro(G,e,id,forma,valor){
  const o=outros(G,e),t=o.lista.find(x=>x.id===id),f=t&&t.formas.find(x=>x.id===forma);if(!f||t.ano==null)return e;
  const max=valor==="max",v=max?f.maximo:Math.max(0,lerValor(valor)||0),n={};o.lista.forEach(x=>{n[x.id]={};x.formas.forEach(y=>{n[x.id][y.id]=y.v;});});n[id][forma]=v;
  let sobra=Math.max(0,t.limite-v*f.devolve/100);t.formas.filter(y=>y!==f).forEach(y=>{const k=Math.min(n[id][y.id],cent(sobra/(y.devolve/100)));n[id][y.id]=k;sobra=Math.max(0,sobra-k*y.devolve/100);});
  if(t.P.teto){let cabe=Math.max(0,t.P.teto-v);[t,...o.lista.filter(x=>x!==t&&x.programa===t.programa)].forEach(x=>x.formas.filter(y=>y!==f).forEach(y=>{n[x.id][y.id]=Math.min(n[x.id][y.id],cent(cabe));cabe-=n[x.id][y.id];}));}
  let r=e;o.lista.forEach(x=>{const s=outroVazio(e,x.id);if(s.v>0)r=comOutro(r,x.id,{...s,div:Object.fromEntries(x.formas.filter(y=>n[x.id][y.id]>0||y===f&&max).map(y=>[y.id,y===f&&max?{m:1}:{n:n[x.id][y.id]}]))});});return r;
}
/* tudo somado: o imposto de renda e os outros, cada um com a sua lei */
function somaTudo(G,e){
  const r=reparte(G,e),o=outros(G,e),l=[...(r.imposto!=null&&!r.sem?[{id:"ir",nome:"Imposto de renda",imposto:r.imposto,recebe:r.total,volta:r.economia,fundo:0,custo:r.bolso}]:[]),...o.lista.filter(t=>t.ano!=null).map(t=>({id:t.id,nome:t.nome,imposto:t.ano,recebe:t.total,volta:t.volta,fundo:t.fundo,custo:t.custo}))],s=c=>cent(l.reduce((a,x)=>a+x[c],0));
  return {linhas:l,recebe:s("recebe"),volta:s("volta"),fundo:s("fundo"),custo:s("custo")};
}
/* o projeto pelo programa local: se cabe no teto por projeto e quantos como este faltam */
function metaOutro(G,e,id,valor){
  const t=outros(G,e).lista.find(x=>x.id===id),v=lerValor(valor);if(!t||!(v>0))return null;
  const max=t.P.projeto.maximo,alvo=Math.min(v,max),este=cent(Math.min(t.P.teto||Infinity,outros(G,e).lista.filter(x=>x.programa===t.programa).reduce((a,x)=>a+x.total,0)));
  return {valor:v,maximo:max,passa:v>max,alvo,este,falta:cent(Math.max(0,alvo-este)),iguais:este?Math.ceil(alvo/este-1e-9):null,minimo:t.P.teto?Math.ceil(alvo/t.P.teto-1e-9):1,primeira:este&&este<alvo*(t.P.projeto.primeira||0)/100-.005?cent(alvo*t.P.projeto.primeira/100):0};
}
function alertasOutro(G,e,id){
  const t=outros(G,e).lista.find(x=>x.id===id),a=[];if(!t||t.ano==null)return a;const P=t.P;
  if(t.passaTeto)a.push(["cuidado",`O valor passa em ${reais(t.passaTeto)} do máximo de ${reais(P.teto)} por investidor. Pela leitura mais segura da lei, essa parte não volta.`]);
  if(t.passaLimite)a.push(["cuidado",P.porcao<100?`O abatimento para em ${reais(t.limite)}, metade do imposto do ano. ${reais(t.passaLimite)} não voltam.`:`O valor passa do ICMS de um ano em ${reais(t.passaLimite)}. O que sobra só pode ser usado nos anos seguintes, e só se a autorização sair no ano da aprovação do projeto.`]);
  if(!P.teto&&t.total){const m=Math.ceil(t.total/t.v-1e-9);a.push(["conta",m<=1?"O crédito cabe no ICMS de um mês.":`O crédito paga o ICMS de cerca de ${m} meses.`]);}
  if(t.total>P.projeto.maximo)a.push(["cuidado",`O valor passa do máximo de um projeto comum, de ${reais(P.projeto.maximo)}. ${P.projeto.texto}`]);
  const m=t.formas.find(f=>f.devolve<100&&f.v),f=t.formas.find(x=>x.fundo&&x.v),cabe=Math.min(t.limite,P.teto||Infinity);
  t.irmaos.forEach(x=>a.push(["conta",`O ${x.curto} já usa ${reais(x.v)} do máximo de ${reais(P.teto)} por investidor. O que for posto aqui pode sair de lá.`]));
  if(t.taxa)a.push(["conta",`O programa cobra taxa de ${P.taxa}%: ${reais(t.taxa)}. A associação prova o pagamento na prestação de contas.`]);
  if(m)a.push(["dica",`Até ${reais(cabe)}, a doação sem a marca custa zero, e com mais 10% ao Fundo de Apoio à Cultura volta tudo, com a marca.${m.v>cabe?" Acima disso, o resto não volta.":""}`]);
  if(f)a.push(["conta",`${reais(cent(f.v*f.fundo/100))} vão ao fundo da cidade e não voltam.`]);
  if(P.teto&&t.ano!=null&&!t.passaTeto&&t.limite>P.teto)a.push(["conta",`Metade do imposto é ${reais(t.limite)}, mas o máximo por investidor é ${reais(P.teto)}.`]);
  if(t.total)a.push(["cuidado",P.espera]);
  return a;
}
/* os impostos novos (R109; titular, 31/12/2026). CBS e IBS: só o patrocínio com marca corre o risco, e a cobrança vem por fora do preço, então sai do que chega.
   Imposto mínimo das altas rendas (Lei 15.270/2025): a renda toda, com os isentos, paga até 10%, e a lei desconta o imposto já reduzido pela destinação */
function consumo(G,e,r){
  const N=G.tributos.novos,c=((N||{}).consumo||{})[e.ano];if(!c||e.quem!=="pj"||r.sem||!r.partes)return null;const pct=c.cbs+c.ibs,v=cent(r.partes.filter(x=>N.marca.includes(x.id)).reduce((a,x)=>a+x.v,0));
  return {pct,desde:c.desde,v,imposto:cent(v-v/(1+pct/100)),cem:cent(100-100/(1+pct/100))};
}
function minimo(G,e,r){
  const Mi=G.tributos.pf.minimo;if(e.quem!=="pf"||!Mi||r.imposto==null)return null;const total=cent((r.bruto||0)+Math.max(0,e.isentos||0));if(total<=Mi.de)return {total,pct:0,valor:0,complemento:0,perde:0};
  const pct=Math.min(Mi.maximo,total/Mi.divisor-Mi.menos),valor=cent(total*pct/100),sem=Math.max(0,valor-r.imposto),com=Math.max(0,valor-(r.imposto-(r.abate||0)));
  return {total,pct,valor,complemento:cent(com),perde:cent(com-sem)};
}
/* o que mexer nesta divisão para custar menos ou não perder o abatimento */
function alertas(G,e,r){
  const T=G.tributos[e.quem],pj=e.quem==="pj",l=[],de=id=>r.partes.find(x=>x.id===id)||{},cem=v=>reais(v);if(r.sem||!r.imposto)return l;
  if(e.div&&pj){const S=r.grupos.find(g=>g.id==="esporte"),cheio=S.sobra<1;r.grupos.forEach(g=>{if(g.sobra>=1)l.push(["dica",`Ainda cabem ${reais(g.sobra)} em ${g.id==="cultura"&&cheio&&(de("esporte").v||de("esporte_inclusao").v)?"Lei Rouanet e Audiovisual":g.nome}, com 100% de volta.`]);});}
  if(e.div&&!pj){const [k,f]=r.grupos;if(f.sobra>=1)l.push(["dica",`Ainda cabem ${reais(f.sobra)} no total, com 100% de volta${k.sobra>=1?k.sobra<f.sobra-.01?`. Em cultura e fundos, até ${reais(k.sobra)}`:", em qualquer das leis":", só em esporte"}.`]);}
  const d26=r.partes.filter(x=>x.despesa&&x.v),pf26=pj?[]:r.partes.filter(x=>x.v&&x.devolve<100);
  if(d26.length){const v=cent(d26.reduce((a,x)=>a+x.v,0)),volta=cent(d26.reduce((a,x)=>a+x.volta,0));
    l.push(["conta",`Artigo 26: dos ${cem(v)}, ${cem(volta)} voltam e ${cem(v-volta)} são custo da empresa.${r.semCsll?` Se a CSLL não aceitar a despesa do patrocínio, o custo sobe para ${cem(v-volta+r.semCsll)}.`:""}`]);
    l.push(["dica","Se o projeto couber no artigo 18, a mesma quantia custa zero, dentro do limite."]);
    if(de("rouanet26_patrocinio").v)l.push(["dica","Se a empresa não fizer questão da marca, a doação devolve R$ 10,00 a mais em cada R$ 100,00 do que o patrocínio."]);}
  if(pf26.length)l.push(["dica","No artigo 26, uma parte fica com quem doa: 20% na doação e 40% no patrocínio. No artigo 18, nada."]);
  if(r.direta&&r.direta.v&&r.grupos.some(g=>g.sobra>=1))l.push(["dica","A doação direta devolve só uma parte. Preencha antes as leis que devolvem 100%."]);
  if(pj&&r.liquido<=T.parcela_isenta_adicional&&(d26.length||r.direta&&r.direta.v))l.push(["conta","Com lucro de até R$ 240.000,00 no ano não há o adicional de 10%. A despesa economiza 24%, e não 34%."]);
  const C=consumo(G,e,r),Mi=minimo(G,e,r);
  if(C&&C.v)l.push(["novo",`Se o Fisco tratar a marca como serviço, a CBS e o IBS levam ${reais(C.imposto)} dos ${reais(C.v)} de patrocínio, a partir de março de 2027. Como doação, sem contrapartida, não pagam.`]);
  if(Mi&&Mi.perde>=1)l.push(["novo",`Renda alta: pelo texto da lei, até ${reais(Mi.perde)} do que se abate podem voltar como complemento do imposto mínimo. O custo final pode chegar a ${reais(cent(r.bolso+Mi.perde))}. A conta não desconta o imposto pago só na fonte nem o redutor de quem recebeu lucro já tributado na empresa.`]);
  if(de("pronon").v||de("pronas").v)l.push(["cuidado","PRONON e PRONAS só servem se houver uma entidade de saúde com ação aprovada. Sem ela, deixe os dois em zero."]);
  if(pj&&r.exemplo&&(e.base||{}).c==="bruto")l.push(["cuidado","O lucro é a média do setor. Peça ao contador o lucro real antes de falar em valor com a empresa."]);
  return l;
}
/* mexeu em uma lei: ela fica com o valor pedido e as que dividem o mesmo limite cedem o que faltar */
function divide(G,e,id,valor){
  const r=reparte(G,e);if(r.sem||r.imposto==null)return e;
  const m=valor==="max",v=m?null:Math.max(0,lerValor(valor)||0),pj=e.quem==="pj",div={},p100=x=>r.imposto?{p:x.v*x.devolve/r.imposto}:{n:x.v};
  r.partes.forEach(x=>{if(x.v)div[x.id]=e.div&&e.div[x.id]?{...e.div[x.id]}:p100(x);});if(e.div&&e.div[DIRETA])div[DIRETA]={...e.div[DIRETA]};
  const base=e.base.c==="destino"?{c:"imposto",v:r.imposto}:e.base,sai=()=>({...e,base,alvo:null,div});
  const cede=(l,cabe)=>{const u=l.reduce((a,x)=>a+x.v*x.devolve/100,0);if(u<=cabe+.02)return;const k=Math.max(0,cabe)/u;l.forEach(x=>{const d=div[x.id];if(!d)return;if(k<1e-6)delete div[x.id];else if(d.p!=null)d.p*=k;else d.n=Math.floor(d.n*k*100)/100;});};
  /* o esporte da empresa (R131): comum e inclusão juntos vão até o limite da inclusão. Mexeu num, o outro cede */
  const trava=quem=>{const q=reparte(G,sai()),a=q.partes.find(x=>x.id==="esporte"),i=q.partes.find(x=>x.id==="esporte_inclusao");if(!i)return;const [fica,cai]=quem==="esporte"?[a,i]:[i,a];cede([cai],i.limite-Math.min(fica.v,fica.limite));};
  if(id===DIRETA){if(m)div[id]={m:1};else if(v)div[id]={n:v};else delete div[id];const q=reparte(G,sai());if(q.excede&&!r.excede){q.grupos.forEach(x=>cede(q.partes.filter(y=>x.leis.includes(y.id)),x.limite));trava("esporte");}return sai();}
  const eu=r.partes.find(x=>x.id===id);if(m)div[id]={p:eu.pct};else if(v)div[id]={n:v};else delete div[id];
  const meu=m?eu.limite:Math.min(eu.limite,v*eu.devolve/100);
  if(pj){cede(r.partes.filter(x=>x.teto===eu.teto&&x!==eu),eu.limite-meu);if(eu.area==="esporte")trava(id);}
  else{const [c,f]=r.grupos,comuns=r.partes.filter(x=>c.leis.includes(x.id)&&x!==eu),total=r.limite;
    if(id==="esporte")cede(comuns,Math.min(c.limite,total-meu));
    else{cede(comuns,c.limite-meu);const u=Math.min(c.limite-meu,comuns.reduce((a,x)=>a+x.v,0));cede(r.partes.filter(x=>x.id==="esporte"),total-meu-u);}}
  if(eu.despesa&&!r.excede){const q=reparte(G,sai());if(q.excede)q.grupos.forEach(x=>cede(q.partes.filter(y=>x.leis.includes(y.id)&&y.id!==id),x.limite-(x.leis.includes(id)?Math.min(x.limite,(q.partes.find(y=>y.id===id).v)*eu.devolve/100):0)));if(pj)trava("esporte");}
  return sai();
}
/* a meta do projeto: por uma lei só, quantos doadores deste tamanho, e de que tamanho seria um doador que paga tudo sozinho */
function metaDoProjeto(G,e,lei,valor){
  const T=G.tributos[e.quem],pj=e.quem==="pj",v=lerValor(valor),r=reparte(G,e);if(!(v>0)||r.sem)return null;
  const dir=lei===DIRETA&&pj,x=dir?null:r.ops.find(y=>y.id===lei)||r.ops.find(y=>y.id==="esporte"),q26=pj&&x&&x.despesa?T.irpj/100:0,pct=dir?limiteDaLei(G,{lei:"doacao_lei_9249"},e.ano):x.pct,cada=r.imposto?(dir?r.direta?r.direta.doar:0:cent(r.imposto*x.pct/x.devolve/(1+q26*x.pct/x.devolve))):0;
  const imposto=dir?v/(pct/100)*T.irpj/100:v*x.devolve/pct+q26*v,lucro=imposto/(T.irpj||100)*100,m={valor:v,lei:dir?T.direta.nome:x.nome,pct,cada,n:cada?Math.ceil(v/cada-1e-9):null,cobre:cada?Math.min(100,cada/v*100):null,imposto:cent(imposto)};
  if(pj)Object.assign(m,{lucro:cent(lucro),bruto:cent(lucro/(r.fixo/100))});else m.bruto=cent(rendaDoImposto(T,imposto,0));
  return m;
}

/* ---------- os papéis que a gestão prepara (blocos para o Word de farol.js) ---------- */
function papeis(tipo,ctx,hoje,x){
  const {est,G}=ctx,p=est.perfil||{},R=est.respostas||{},falta=new Set(),v=(a,r)=>{if(cheio(a))return ehData(a)?br(a):String(a).trim();falta.add(r);return `[preencher: ${r}]`;};
  /* a marca «(completar: ...)» é recado para a associação: sai do texto que vai para fora e vira pendência */
  const semRecado=s=>String(s||"").replace(/\s*[\[(]completar:?([^\])]*)[\])]/gi,(_,q)=>{falta.add(q.trim()||"completar o texto dos eventos");return "";}).trim(),nomeEv=y=>semRecado(y.titulo||y.texto);
  const papel={topo:cheio(p.razao_social)?String(p.razao_social).trim():"",pe:[p.endereco,[p.municipio,p.uf].filter(cheio).join("/"),p.telefone,p.email].filter(cheio).join(" · ")};
  const quem=()=>`${v(p.razao_social,"nome da associação")}, inscrita no CNPJ sob o número ${v(p.cnpj,"CNPJ")}, com sede em ${v(p.endereco,"endereço")}, ${v(p.municipio,"município")}/${v(p.uf,"estado")}, representada por ${v(p.representante,"representante legal")}, ${v(p.cargo,"cargo")}`;
  const assina=[["assina",`${cheio(p.municipio)?p.municipio:"[preencher: município]"}, ____ de ______________ de ________.`],["assina",""],["centro","________________________________________"],["centro",cheio(p.representante)?p.representante:"[preencher: representante legal]"],["centro",cheio(p.cargo)?p.cargo:"[preencher: cargo]"]];
  const fim=(nome,titulo,bl)=>{const s=[...falta];return {papel,nome:(s.length?"RASCUNHO - ":"")+nome,titulo,pendencias:s,blocos:s.length?[...bl,["quebra"],["h2","Pendências deste documento"],...s.map(y=>["li",`falta ${y}`]),["p","Retire esta página antes de enviar."]]:bl};};
  if(tipo==="relatorio"){const ano=x.ano||hoje.slice(0,4),t=trajetoria(est,G,hoje),ev=t.eventos.filter(y=>anosDe(y).includes(+ano)),pub=ev.reduce((s,y)=>s+(numero(y.publico)||0),0),pv=k=>((G.questionario.provas||[]).find(z=>z[0]===k)||[0,k])[1].toLowerCase();
    if(!ev.length)falta.add(`eventos de ${ano} na linha do tempo`);
    return fim(`Relatório de atividades ${ano}`,`Relatório de atividades de ${ano}`,[["h2","1. Quem somos"],["p",`${quem()}.`],["h2","2. Resumo do ano"],["p",ev.length?`${plural(ev.length,"atividade registrada","atividades registradas")}${pub?`, com público somado de ${pub.toLocaleString("pt-BR")} pessoas`:""}.`:"Nenhuma atividade registrada neste ano."],["h2","3. Atividades"],
      ...ev.flatMap(y=>[["h3",nomeEv(y).slice(0,120)],["tabela",[["Quando",ehData(y.data)?br(y.data)+(ehData(y.fim)?` a ${br(y.fim)}`:""):String(y.ano||"")],["O que foi feito",semRecado(y.texto)],["Público",y.publico?String(y.publico):"não registrado"],["Quem apoiou",y.financiador||"recursos próprios"],["Valor",y.valor?reais(numero(y.valor)):"não registrado"],["Provas guardadas",(y.provas||[]).length?(y.provas||[]).map(z=>pv(z.tipo)).join(", "):"nenhuma"]],[2300,7200]]]),
      ["h2","4. Equipe e estrutura"],...(cheio(p.equipe)?linhas(p.equipe).map(y=>["li",y]):[["p",v("","equipe")]]),...(cheio(p.estrutura)?linhas(p.estrutura).map(y=>["li",y]):[]),...assina]);}
  if(tipo==="plano_acao"){const ano=x.ano||String(+hoje.slice(0,4)+1),pj=(est.projetos||[]).filter(y=>cheio(y.objetivo));if(!pj.length)falta.add("projetos escritos");
    return fim(`Plano de ação ${ano}`,`Plano de ação de ${ano}`,[["h2","1. Identificação"],["p",`${quem()}.`],["h2","2. Ações previstas"],...pj.flatMap(y=>[["h3",y.nome||"Projeto"],["p",y.objetivo],["p",`Público: ${y.publico||"[preencher: público]"}`],["tabela",[["Meta","Como medir","Prazo"],...linhas(y.metas).map(z=>{const q=z.split("|").map(k=>k.trim());return [q[0]||"",q[1]||"",q[2]||""];})],[4500,3000,2000],true]]),["h2","3. Recursos"],["p","Recursos próprios, voluntários e os editais e parcerias aprovados no ano. Nenhum valor é dado como certo antes da assinatura."],...assina]);}
  if(tipo==="destinacao"){const e=x.e,T=G.tributos[e.quem],pj=e.quem==="pj",r=reparte(G,e),Q=somaTudo(G,e),loc=outros(G,e).lista.filter(y=>y.total),ir=r.imposto!=null,prog=loc.filter((y,i)=>loc.findIndex(z=>z.programa===y.programa)===i),alvo=x.valor?prog.map(y=>[y,metaOutro(G,e,y.id,x.valor)]).filter(y=>y[1]):[],temP=!!(x.meta&&ir&&r.total)||alvo.length>0,comR=Q.linhas.filter(y=>y.recebe),nome=x.nome||"",usadas=r.partes.filter(y=>y.v),z=T.prazos||G.tributos.prazos,prazo=z[e.quem].replace("{ano}",e.ano).replace("{seguinte}",+e.ano+1),dir=r.direta&&r.direta.v;
    const linha=y=>[y.nome,`${pt(y.pct)}%`,reais(y.maximo),y.v?reais(y.v):"não usada"];
    return fim(`Destinação de imposto ${e.ano}${nome?` - ${nome}`:""}`.slice(0,80),`Quanto dá para destinar em ${e.ano}`,[...(nome?[["p",`À ${nome}`]]:[]),["p",`${quem()}, apresenta uma simulação do imposto que pode virar apoio a projetos${loc.some(y=>y.passaTeto||y.passaLimite)?". Parte do valor passa do limite, como está explicado abaixo":", dentro dos limites da lei"}.`],
      ...(ir?[["h2","1. O que muda para quem doa"],["tabela",[["Imposto de renda devido"+(pj?", à alíquota de 15%":""),reais(r.imposto)],["Máximo que as leis deixam abater",`${reais(r.limite)}, ou ${pt(r.limitePct)}% do imposto`],["Destinação proposta",reais(r.total)],...(r.despesa?[["Abate do imposto",reais(r.abate)],["Economia por entrar como despesa",reais(r.despesa)]]:[]),["Volta como imposto a menos",reais(r.economia)],["Custo final de quem doa",reais(r.bolso)]],[5200,4300]],
      ["h2","2. A divisão entre as leis"],["tabela",[["Lei","Limite","Máximo","Proposta"],...(T.areas||[]).flatMap(a=>r.partes.filter(y=>y.area===a.id)).map(linha),...(r.direta?[[T.direta.nome,`${pt(r.direta.pct)}% do lucro`,reais(r.direta.doar),dir?reais(dir):"não usada"]]:[])],[4300,1500,1900,1800],true],["p",T.teto],...alertas(G,e,r).filter(y=>y[0]==="conta"||y[0]==="novo").map(y=>["li",y[1]])]:[]),
      ...(loc.length?[["h2",`${ir?3:1}. ${ir?"Os outros impostos":"O que muda para quem apoia"}`],["tabela",[["Imposto e lei","Proposta","Volta","Custo"],...loc.flatMap(y=>y.formas.filter(f=>f.v).map(f=>[`${y.nome}: ${f.nome}`,reais(f.v),reais(f.volta),reais(f.custo)])),...(comR.length>1?[...comR.filter(y=>y.id==="ir").map(y=>["Imposto de renda, da parte 1",reais(y.recebe),reais(y.volta),reais(y.custo)]),["Tudo somado",reais(Q.recebe),reais(Q.volta),reais(Q.custo)]]:[])],[4300,1800,1700,1700],true],...loc.map(y=>["p",`${y.nome}: ${reais(y.ano)} no ano. As leis deixam abater até ${reais(Math.min(y.limite,y.P.teto||Infinity))}.`]),...loc.flatMap(y=>alertasOutro(G,e,y.id).filter(z=>z[0]!=="dica").map(z=>z[1])).filter((z,i,l)=>l.indexOf(z)===i).map(z=>["li",z]),["p",pj?G.tributos.outros.aviso:G.tributos.outros.aviso_pf]]:[]),
      ...(temP?[["h2",`${(ir?3:1)+(loc.length?1:0)}. O projeto`],...(x.meta&&ir&&r.total?[["p",`${x.projeto?`${x.projeto}. `:""}Valor a captar: ${reais(x.meta.valor)}, por ${x.meta.lei}.${x.meta.cada?` O máximo de quem recebe esta simulação cobre ${pt(Math.floor(x.meta.cobre*10)/10)}% desse valor.`:""}`]]:[["p",`${x.projeto?`${x.projeto}. `:""}Valor a captar: ${reais(lerValor(x.valor))}.`]]),...alvo.map(([y,m])=>["p",`${/^Lei/.test(y.P.nome)?"Pela":"Pelo"} ${y.P.nome}: esta simulação cobre ${reais(Math.min(m.este,m.alvo))}${m.falta?`, e faltam ${reais(m.falta)}`:""}.${m.passa?` O máximo deste tipo de projeto é ${reais(m.maximo)}.`:""}`])]:[]),
      ["h2",`${(ir?3:1)+(loc.length?1:0)+(temP?1:0)}. Como fazer`],...usadas.flatMap(y=>[["h3",y.nome],["li",`Quem recebe: ${y.recebe}`],["li",`O que faz quem doa: ${y.faz}`]]),...(dir?[["h3",T.direta.nome],["li",`Quem recebe: ${T.direta.recebe}`],["li",`O que faz quem doa: ${T.direta.faz}`]]:[]),...(ir?[["h3","Passo a passo"],...(T.como||[]).map((y,i)=>["p",`${i+1}. ${y}`]),["p",`Prazo: ${prazo}${pj?` ${T.trimestre}`:""}`]]:[]),...prog.flatMap(y=>[["h3",y.P.nome],...y.P.quem_recebe.map(z=>["li",z]),...y.P.como.map((z,i)=>["p",`${i+1}. ${z}`])]),
      ["p",`Esta é uma simulação${pj&&r.exemplo&&(e.base||{}).c==="bruto"?`, com margem de lucro estimada em ${pt(r.fixo)}% pelo setor`:""}. O contador de quem doa confirma os valores antes do depósito.`],["p",`Contato: ${v(p.telefone,"telefone")}, ${v(p.email,"e-mail")}.`],...assina]);}
  if(tipo==="requerimento"){const f=x.ficha,s=inscricao(f,est,hoje);s.itens.filter(y=>!y.ok).forEach(y=>falta.add(`juntar: ${y.texto}`));
    return fim(`Requerimento - ${f.nome}`.slice(0,80),`Requerimento: ${f.nome}`,[["p",`Ao ${f.orgao}`],["p",`${quem()}, vem requerer: ${f.nome}.`],["h2","Fundamento"],...f.base.map(y=>["li",y.norma.replace(/\s*\([^)]*não lid[^)]*\)/i,"")]),["h2","Sobre a associação"],["p",cheio(p.fundada_em)?`CNPJ aberto em ${br(p.fundada_em)}.`:v("","data de abertura do CNPJ")],...trajetoria(est,G,hoje).eventos.slice(0,5).map(y=>["li",`${y.data?br(y.data):y.ano||""}: ${nomeEv(y)}`]),["h2","Documentos juntados"],...s.itens.map(y=>["li",y.texto]),["p","Nestes termos, pede deferimento."],...assina]);}
  if(tipo==="recurso"){const c=x.c,ch=x.chance;v(c.motivo_negativa,"motivo publicado pelo órgão");
    return fim("Recurso administrativo","Recurso contra o resultado",[["p",`À comissão de seleção de ${v(x.e.orgao,"órgão")}`],["p",`Referência: ${c.nome_edital||x.e.titulo||""}. Protocolo da inscrição: ${v(c.protocolo,"número do protocolo")}.`],["p",`${quem()}, apresenta recurso contra o resultado publicado em ${v((c.datas||{}).resultado,"data do resultado")}, pelos motivos a seguir.`],["h2","1. Do prazo"],["p",x.prazo?`O prazo termina em ${br(x.prazo.em)}: ${x.prazo.base}. O recurso é apresentado dentro dele.`:v("","prazo de recurso e a cláusula do edital")],["h2","2. Do que foi decidido"],["p",cheio(c.motivo_negativa)?c.motivo_negativa:"[preencher: motivo publicado pelo órgão]"],["h2","3. Das razões"],
      ...(cheio(c.razoes)?linhas(c.razoes).map(y=>["p",y]):[["p",v("","razões do recurso, item por item, com a cláusula do edital")]]),...(ch&&ch.criterios.length?[["h2","4. Dos critérios do edital e do que foi apresentado"],["tabela",[["Critério","Vale","O que a associação apresentou"],...ch.criterios.map(y=>[y.nome,y.peso!=null?String(y.peso):"sem peso publicado",y.ja.length?y.ja.join("; "):"[completar]"])],[3600,1300,4600],true]]:[]),["h2",ch&&ch.criterios.length?"5. Do pedido":"4. Do pedido"],["p","Pede que o recurso seja recebido e provido, com a revisão da decisão. Se faltar esclarecimento, pede prazo para apresentar o que for necessário."],...assina]);}
  if(tipo==="emenda"){const pj=(est.projetos||[]).find(y=>cheio(y.objetivo)),t=trajetoria(est,G,hoje),o=orcamento((pj||{}).orcamento);if(!pj)falta.add("projeto escrito, com objetivo e orçamento");
    return fim(`Pedido de emenda - ${x.nome}`.slice(0,80),"Pedido de emenda parlamentar",[["p",`Ao gabinete de ${x.nome}`],["p",`${quem()}, pede a destinação de emenda para o projeto a seguir, por parceria com a associação, nos termos da Lei 13.019/2014.`],["h2","1. Quem somos"],["p",cheio(p.fundada_em)?`CNPJ aberto em ${br(p.fundada_em)}.`:v("","data de abertura do CNPJ")],...(t.total?t.eventos.slice(0,5).map(y=>["li",`${y.data?y.data.slice(0,4):y.ano||""}: ${nomeEv(y)}`]):[["p",v("","ações já realizadas pela associação")]]),
      ["h2","2. O projeto"],...(pj?[["p",`${pj.nome}: ${pj.objetivo}`],["p",`Público: ${pj.publico||"[preencher: público]"}`]]:[["p","[preencher: nome e objetivo do projeto]"]]),["h2","3. O valor pedido"],["p",o.total?reais(o.total):v("","valor do projeto")],["h2","4. O que a associação oferece"],["li","plano de trabalho com metas e cronograma"],["li","prestação de contas com notas, fotos e relatório"],["li","divulgação do apoio recebido, no que a lei permitir"],["p",`Contato: ${v(p.telefone,"telefone")}, ${v(p.email,"e-mail")}.`],...assina]);}
  if(tipo==="oficio"||tipo==="proposta"){const em=x.empresa,pj=(est.projetos||[]).find(y=>y.id===x.projeto)||(est.projetos||[]).find(y=>cheio(y.objetivo)),t=trajetoria(est,G,hoje),o=orcamento((pj||{}).orcamento);
    const ini=[["p",`À ${em.nome}`],["p",cheio((est.empresas||{})[em.id||em.cnpj]&&est.empresas[em.id||em.cnpj].contato)?`A/C ${est.empresas[em.id||em.cnpj].contato}`:"A/C responsável por patrocínio e responsabilidade social"]];
    if(tipo==="oficio")return fim(`Pedido de visita - ${em.nome}`.slice(0,80),"Pedido de visita",[...ini,["p",`${quem()}, pede uma conversa de 30 minutos para apresentar o trabalho da associação e uma proposta de parceria.`],...(t.total?[["h2","O que já fizemos"],...t.eventos.slice(0,4).map(y=>["li",`${y.data?y.data.slice(0,4):y.ano||""}: ${nomeEv(y)}`])]:[]),...(pj?[["h2","O que queremos fazer"],["p",`${pj.nome}: ${pj.objetivo}`]]:[]),["p",`Contato: ${v(p.telefone,"telefone")}, ${v(p.email,"e-mail")}.`],...assina]);
    if(!pj)falta.add("projeto para apresentar");
    return fim(`Proposta de parceria - ${em.nome}`.slice(0,80),"Proposta de parceria",[...ini,["h2","1. A associação"],["p",`${quem()}.`],...(t.total?t.eventos.slice(0,5).map(y=>["li",`${y.data?y.data.slice(0,4):y.ano||""}: ${nomeEv(y)}${y.publico?`, com ${y.publico} pessoas`:""}`]):[["p","A associação está começando e apresenta o seu primeiro projeto."]]),["h2","2. O projeto"],["p",pj?`${pj.nome}. ${pj.objetivo}`:""],...(pj?linhas(pj.metas).slice(0,4).map(y=>["li",y.split("|")[0].trim()]):[]),["h2","3. Como apoiar"],
      ["tabela",[["Cota","Parte do projeto","Valor","O que a empresa recebe"],["Apresenta","100%",o.total?reais(o.total):"[completar]","Nome no título, marca em todo o material e visita ao projeto"],["Patrocina","50%",o.total?reais(o.total/2):"[completar]","Marca no material e no local"],["Apoia","20%",o.total?reais(o.total*.2):"[completar]","Marca no material e no relatório"]],[1500,1700,1800,4500],true],["h2","4. Prestação de contas à empresa"],["p","Relatório com fotos, público e despesas até 60 dias depois do fim do projeto. O dinheiro entra em conta só do projeto."],["h2","5. Dedução no imposto"],["p","A empresa no lucro real pode deduzir a doação dentro dos limites da lei. O contador da empresa confirma o enquadramento antes do depósito."],...assina]);}
  if(tipo==="financeira"){const f=financeiro(x.c,x.pj);return fim("Relatório de execução financeira","Relatório de execução financeira",[["p",`Projeto: ${(x.pj||{}).nome||x.e.titulo||""}. Financiador: ${x.e.orgao||""}.`],["h2","1. Resumo"],["tabela",[["Recebido",reais(f.recebido)],["Gasto",reais(f.gasto)],["Saldo",reais(f.saldo)]],[3000,6500]],["h2","2. Previsto e realizado"],["tabela",[["Item","Previsto","Gasto","Saldo"],...f.itens.map(y=>[y.item,reais(y.previsto),reais(y.usado),reais(y.saldo)])],[4100,1800,1800,1800],true],["h2","3. Relação de pagamentos"],["tabela",[["Data","Item","Fornecedor","Documento","Valor"],...((x.c.gastos||[]).map(y=>[br(y.em),y.item||"",y.fornecedor||"",y.doc||"falta",reais(numero(y.valor)||0)]))],[1300,2900,2300,1500,1500],true],...(f.alertas.length?[["h2","4. Pontos a resolver antes de entregar"],...f.alertas.map(y=>["li",y])]:[]),...assina]);}
  return null;
}

/* a ficha para copiar nos portais: um campo de cada vez */
function ficha(est){const p=est.perfil||{},R=est.respostas||{};return [["Nome",p.razao_social],["CNPJ",p.cnpj],["CNPJ só números",String(p.cnpj||"").replace(/\D/g,"")],["Data de abertura",br(p.fundada_em)],["Endereço",p.endereco],["Município",p.municipio],["Estado",p.uf],["Representante legal",p.representante],["Cargo",p.cargo],["Fim do mandato",br(p.mandato_fim)],["E-mail",p.email],["Telefone",p.telefone],["Equipe",p.equipe],["Estrutura",p.estrutura],["Território",R.territorio_txt],["Parceiros",R.parceiros],["Contrapartida",R.contrapartida]].map(([nome,valor])=>({nome,valor:String(valor||"").trim()}));}

/* ---------- ler o pacote .zip da cópia (o que o Farol grava e o que outro programa recomprime) ---------- */
async function abrirZip(buf){
  const u=new Uint8Array(buf),dv=new DataView(u.buffer,u.byteOffset,u.byteLength),dec=new TextDecoder();let f=u.length-22;while(f>=0&&dv.getUint32(f,true)!==0x06054b50)f--;if(f<0)throw new Error("não é um pacote do Farol");
  const n=dv.getUint16(f+10,true);let o=dv.getUint32(f+16,true);const s={};if(n>5000)throw new Error("pacote grande demais");
  for(let i=0;i<n;i++){if(dv.getUint32(o,true)!==0x02014b50)break;const m=dv.getUint16(o+10,true),tc=dv.getUint32(o+20,true),a=dv.getUint16(o+28,true),b=dv.getUint16(o+30,true),c=dv.getUint16(o+32,true),lo=dv.getUint32(o+42,true),nome=dec.decode(u.subarray(o+46,o+46+a)),ini=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true),d=u.subarray(ini,ini+tc);
    if(!nome.endsWith("/"))s[nome]=m===0?d.slice():m===8?new Uint8Array(await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer()):null;o+=46+a+b+c;}
  return s;
}
/* R78: o próprio arquivo do órgão, baixado pela pessoa em Word, volta com os rótulos no lugar e os valores ao lado. Nada sai do navegador */
const DOC=typeof module!=="undefined"&&module.exports?require("./farol-documentos.js"):raiz.FarolDocumentos;
async function preencherDoOrgao(dados,e,caso,est,c){
  const z=await abrirZip(dados);if(!z["word/document.xml"])throw new Error("não é um arquivo do Word (.docx)");
  const r=DOC.preencherArquivo(new TextDecoder().decode(z["word/document.xml"]),DOC.contexto(e,caso,est,c));z["word/document.xml"]=new TextEncoder().encode(r.xml);
  return {arquivo:L.zip(Object.entries(z)),postos:r.postos,faltas:r.faltas};
}
const M={preencherDoOrgao,emendas,passoEmenda,chaveEmenda,casoDaEmenda,foraEmenda,novoCasoEmenda,recenteEm,acompanhaEmendas,nomeParl,pascoa,feriados,feriado,util,maisUteis,proximoUtil,uteisAte,maisMeses,mesAno,semana,forca,trajetoria,anosDe,historicoNaArea,radar,resposta,responder,questionario,tipoDeCriterio,criteriosDo,evidencias,historicoDe,chance,teto,planos,pronto,prateleira,adotar,regime,faseDe,leiDaFase,recursoDoEdital,obrigacoes,financeiro,inscricao,EST_INSC,alavancas,achaNome,avisosDeResultado,TIPOS,agenda,distancia,ics,hojeNoFarol,repetidos,placar,ESTAGIO,empresas,calculaTributos,opcoesTributo,lerValor,outros,digitaOutro,divideOutro,somaTudo,metaOutro,alertasOutro,digita,reparte,divide,lado,sugestoes,alertas,consumo,minimo,metaDoProjeto,setorDoCnae,papeis,ficha,abrirZip,norm,linhas,ehData,cheio,plural};
if(typeof module!=="undefined"&&module.exports)module.exports=M;else raiz.FarolMotor=M;
})(typeof window!=="undefined"?window:globalThis);
