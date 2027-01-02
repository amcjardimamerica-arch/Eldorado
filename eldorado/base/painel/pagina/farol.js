/* O FAROL DE ALEXANDRIA (titular, 23/12/2026, R68): a segunda parte do Eldorado — a decisão e o preparo de cada caso.
   Os FATOS do edital vêm do sistema (dados/farol.json, eldorado/base/farol/casos.py). O PERFIL da associação, os documentos,
   os projetos e o andamento ficam SÓ neste navegador (localStorage): o repositório e o site são públicos, e nada daqui é
   enviado para lugar nenhum. Sem IA: a mesma entrada dá sempre a mesma decisão, com o motivo de cada ponto.
   A primeira parte (LOGICA) não usa a tela e é testada fora do navegador; a segunda (TELA) só desenha. */
(function(raiz){
"use strict";
/* ================= LOGICA ================= */
const DIA=864e5;
const iso=d=>d.toISOString().slice(0,10);
const data=s=>new Date(String(s).slice(0,10)+"T12:00:00Z");
const mais=(s,n)=>iso(new Date(data(s).getTime()+n*DIA));
const entre=(a,b)=>Math.round((data(b)-data(a))/DIA);
const ehData=s=>/^\d{4}-\d{2}-\d{2}/.test(String(s||""));
const br=s=>ehData(s)?s.slice(8,10)+"/"+s.slice(5,7)+"/"+s.slice(0,4):"";
const cheio=v=>Array.isArray(v)?v.length>0:!!String(v==null?"":v).trim();
const plural=(n,um,varios)=>`${n} ${n===1?um:varios}`;
const norm=t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();

const ESTADOS=[["em_preparacao","Em preparo"],["submetida","Inscrição enviada"],["em_recurso","Em recurso"],["selecionada","Selecionada"],["nao_selecionada","Não selecionada"],
  ["em_execucao","Em execução"],["prestacao_de_contas","Prestação de contas"],["encerrada","Encerrada"],["dispensada","Dispensada"]];
/* os documentos no modelo do órgão e a conferência final (R78); sem o arquivo, o Farol segue com os documentos gerais */
const DOC=typeof module!=="undefined"&&module.exports?require("./farol-documentos.js"):raiz.FarolDocumentos,PLA=typeof module!=="undefined"&&module.exports?require("./farol-plano.js"):raiz.FarolPlano;
const PERFIL=[["razao_social","Nome completo da associação"],["cnpj","CNPJ"],["fundada_em","Abertura do CNPJ","date"],["endereco","Endereço da sede"],["municipio","Município"],["uf","Estado"],
  ["representante","Representante legal"],["cargo","Cargo"],["mandato_fim","Fim do mandato da diretoria","date"],["email","E-mail"],["telefone","Telefone"]];
const PROJETO=[["diagnostico","O problema e os números do território","Inciso I do artigo 22: a realidade e a ligação dela com as atividades"],["publico","Quem será atendido e quantas pessoas",""],
  ["objetivo","Objetivo geral",""],["especificos","Objetivos específicos","um por linha"],["metas","Metas e como medir","uma por linha: meta | indicador | prazo"],
  ["cronograma","Atividades e cronograma","uma por linha: atividade | quando | responsável"],["equipe","Equipe do projeto","uma pessoa ou função por linha"],
  ["orcamento","Orçamento","um item por linha: item | quantidade | valor unitário"],["monitoramento","Acompanhamento, avaliação e prestação de contas",""],["sustentabilidade","Como continua depois do recurso",""]];
/* os dois campos que ajudam a pontuar e não travam o projeto que não os tem */
const PROJETO_MAIS=[["metodologia","Como o projeto será feito","passo a passo; vazio, o Farol usa a ordem das atividades"],["respostas","Resposta a cada critério do edital","um por linha: critério: o que o projeto faz para atender"]];
const REGISTROS=[["cmdca","Conselho da Criança e do Adolescente"],["cmas","Conselho de Assistência Social"],["cmdpi","Conselho da Pessoa Idosa"],["cneas","Cadastro Nacional de Entidades de Assistência Social (CNEAS)"],["lei_incentivo","Projeto aprovado em lei de incentivo"],
  ["utilidade_municipal","Utilidade pública municipal"],["utilidade_estadual","Utilidade pública estadual"],["cebas","CEBAS"],["mpf_goias","Cadastro no MPF em Goiás"],["mpgo_compor","Cadastro no Ministério Público de Goiás"]];

/* o registro tem três respostas: tem, não tem (ou foi negado) e não informado. A marca antiga, de sim ou não, continua valendo */
const registro=(p,id)=>{const v=((p||{}).registros||{})[id];return v===true||v==="tem"?"tem":v==="nao"?"nao":"";};
function vazio(){return {versao:1,perfil:{areas:[],experiencias:[],registros:{}},docs:{},projetos:[],casos:{}};}
/* o arquivo trazido de fora só entra se tiver a forma certa; o que sobrar é ignorado */
function trazer(bruto){
  const d=typeof bruto==="string"?JSON.parse(bruto):bruto;
  if(!d||typeof d!=="object"||Array.isArray(d)||typeof d.perfil!=="object")throw new Error("não é um arquivo do Farol");
  const base=vazio(),p=d.perfil||{};
  base.perfil=Object.assign(base.perfil,p);
  base.perfil.areas=Array.isArray(p.areas)?p.areas.map(String):[];
  base.perfil.experiencias=(Array.isArray(p.experiencias)?p.experiencias:[]).filter(x=>x&&typeof x==="object");
  base.perfil.registros=p.registros&&typeof p.registros==="object"?p.registros:{};
  for(const k of ["docs","casos"])if(d[k]&&typeof d[k]==="object"&&!Array.isArray(d[k]))base[k]=d[k];
  if(Array.isArray(d.projetos))base.projetos=d.projetos.filter(x=>x&&typeof x==="object"&&x.id);
  for(const k of ["respostas","inscricoes","empresas","cotacoes","vistos","pessoas","notas_cadastro","emendas_fora"])if(d[k]&&typeof d[k]==="object"&&!Array.isArray(d[k]))base[k]=d[k];   // a gestão (R73)
  if(Array.isArray(d.agenda))base.agenda=d.agenda.filter(x=>x&&typeof x==="object"&&x.id);
  for(const k of ["cadastros","arquivos_cadastro"])if(Array.isArray(d[k]))base[k]=d[k].filter(x=>x&&typeof x==="object"&&x.id);   // o cadastro que veio do Drive (R92)
  if(typeof d.em==="string")base.em=d.em;
  return base;
}
const perfilVazio=p=>!p||(!(p.areas||[]).length&&!cheio(p.razao_social)&&!cheio(p.fundada_em)&&!(p.experiencias||[]).length);

/* o dia que vale para a validade dos documentos: o fim da inscrição, a data que a pessoa escolheu ou hoje */
const diaDoCaso=(e,c,hoje)=>ehData(e.fim)?e.fim.slice(0,10):ehData((c||{}).alvo)?c.alvo:hoje;

function validade(doc,def,dia){
  if(!doc||!doc.tem)return {ok:false,porque:"ainda não marcado em Documentos"};
  let vence=doc.vence_em;
  if(!ehData(vence)&&ehData(doc.emitida_em)&&def&&def.validade)vence=mais(doc.emitida_em,def.validade);
  if(ehData(vence))return vence>=dia?{ok:true,vence,porque:`vale até ${br(vence)}`}:{ok:false,vence,porque:`vence em ${br(vence)}, antes do prazo: emitir de novo`};
  if(def&&def.certidao)return {ok:false,porque:"falta a data de validade impressa na certidão"};
  return {ok:true,porque:"marcado como pronto"};
}

/* o cadastro permanente (Ministério Público): o que a associação já tem para ele hoje. O que o sistema não sabe fica «conferir», nunca «pronto» */
function cadastroPermanente(k,prm,est,dia){
  const pf=est.perfil||{},itens=(k.requisitos||[]).map(r=>{
    const def=(prm.documentos||{})[r.doc];
    if(!def)return {...r,situacao:"conferir",porque:"confira à parte: o Farol não guarda este item"};
    if(def.gera)return {...r,situacao:"conferir",porque:def.gera==="plano"?"sai do projeto escolhido":"é assinada para cada órgão"};        // a declaração de um órgão não serve para outro
    if(/, se houver$/.test(r.texto)&&!((est.docs||{})[r.doc]||{}).tem)return {...r,situacao:"conferir",porque:"só se a associação tiver"};
    const v=validade((est.docs||{})[r.doc],def,dia),fim=r.doc==="ata_eleicao"&&ehData(pf.mandato_fim)&&pf.mandato_fim<dia;
    return {...r,situacao:v.ok&&!fim?"pronto":"falta",porque:fim?`o mandato da diretoria terminou em ${br(pf.mandato_fim)}`:v.porque,emitir:def.emitir||""};
  });
  if(k.anos){const lim=ehData(pf.fundada_em)?String(+pf.fundada_em.slice(0,4)+k.anos)+pf.fundada_em.slice(4,10):"";
    itens.unshift({texto:`${plural(k.anos,"ano","anos")} de existência`,situacao:!lim?"conferir":lim<=dia?"pronto":"falta",porque:!lim?"informe a abertura do CNPJ no perfil":lim<=dia?"a associação tem":"a associação ainda não tem"});}
  const n=s=>itens.filter(x=>x.situacao===s).length;
  return {itens,prontos:n("pronto"),faltam:n("falta"),conferir:n("conferir"),registro:registro(pf,k.id)};
}

/* os documentos do caso: o que está pronto, o que vence antes do prazo e o que falta */
function documentosDoCaso(caso,prm,est,c,dia){
  const pj=(est.projetos||[]).find(x=>x.id===(c||{}).projeto),pf=est.perfil||{};
  return (caso.documentos||[]).map(d=>{
    const def=(prm.documentos||{})[d.id]||{nome:d.id,obter:""};let v;
    if(def.gera==="plano"){
      const quer=d.id==="orcamento"?["orcamento"]:["diagnostico","publico","objetivo","metas","cronograma","orcamento"];
      const falta=pj?quer.filter(k=>!cheio(pj[k])):quer;
      v=!pj?{ok:false,porque:"escolha um projeto na parte Projeto"}:falta.length?{ok:false,porque:"no projeto falta: "+falta.map(k=>PROJETO.find(x=>x[0]===k)[1].toLowerCase()).join(", ")}:{ok:true,porque:`pronto, do projeto ${pj.nome||""}`.trim()};
    }else if(def.gera){
      const doc=(est.docs||{})[d.id];
      v=doc&&doc.tem?{ok:true,porque:"assinada e guardada"}:{ok:false,preparado:cheio(pf.razao_social)&&cheio(pf.representante),porque:"o texto sai pronto daqui; falta conferir e assinar"};
    }else v=validade((est.docs||{})[d.id],def,dia);
    if(v.ok&&d.id==="ata_eleicao"&&ehData(pf.mandato_fim)&&pf.mandato_fim<dia)v={ok:false,porque:`o mandato da diretoria termina em ${br(pf.mandato_fim)}, antes do prazo`};
    return {...d,nome:def.nome,obter:def.obter||"",emitir:def.emitir||"",norma:def.norma||"",ok:v.ok,preparado:!!v.preparado,porque:v.porque,vence:v.vence||""};});
}

/* O PORTÃO: cada exigência que elimina. «conferir» nunca vira «atende» sozinho; a marca da pessoa vale mais que a leitura */
function portao(e,caso,est,c,hoje){
  const p=est.perfil||{},dia=diaDoCaso(e,c,hoje),marca=(c||{}).conferidos||{},itens=[];
  const por=(id,nome,situacao,porque)=>{const m=marca[id];
    itens.push(m===true?{id,nome,situacao:"atende",porque:"você conferiu e marcou que atende",manual:true}:m===false?{id,nome,situacao:"nao",porque:"você conferiu e marcou que não atende",manual:true}:{id,nome,situacao,porque});};
  if(ehData(e.fim))por("prazo","Prazo",e.fim.slice(0,10)<hoje?"nao":"atende",e.fim.slice(0,10)<hoje?`encerrou em ${br(e.fim)}`:`${plural(entre(hoje,e.fim),"dia","dias")} até ${br(e.fim)}`);
  else por("prazo","Prazo",e.classe==="mecanismo"?"atende":"conferir",e.classe==="mecanismo"?"fonte permanente, sem data de encerramento":"o edital lido não traz a data de encerramento");
  if(!caso.lido&&e.classe!=="mecanismo")por("leitura","Leitura do edital","conferir","ainda não foi lido inteiro na página oficial; leia antes de decidir");
  por("territorio","Território",caso.territorio?"atende":"conferir",caso.territorio?`vale para ${caso.territorio}`:"o edital lido não diz onde vale");
  por("natureza","Quem pode participar",caso.aceita?"atende":"conferir",caso.aceita||"o edital lido não diz se aceita associação");
  const minhas=p.areas||[],dele=caso.areas||[],comum=minhas.filter(a=>dele.includes(a));
  if(!minhas.length)por("area","Área","conferir","marque as áreas da associação em Documentos");
  else if(!dele.length)por("area","Área","conferir","o edital lido não diz a área");
  else if(comum.length||dele.includes("qualquer"))por("area","Área","atende",comum.length?"a área coincide":"o edital aceita qualquer área social");
  else por("area","Área",caso.lido?"nao":"conferir",caso.lido?"a área do edital não é da associação":"a área lida não coincide com as da associação");
  if(caso.anos){
    if(!ehData(p.fundada_em))por("anos","Tempo de existência","conferir",`pede ${plural(caso.anos,"ano","anos")}; informe a abertura do CNPJ`);
    else{const lim=String(+p.fundada_em.slice(0,4)+caso.anos)+p.fundada_em.slice(4,10);const ok=lim<=dia;
      por("anos","Tempo de existência",ok?"atende":"nao",`pede ${plural(caso.anos,"ano","anos")}; a associação ${ok?"tem":"ainda não tem"}`);}
  }
  (caso.condicoes||[]).forEach((x,i)=>{const r=registro(p,x.id);
    por(`cond_${x.id}_${i}`,r==="nao"?`Falta o registro: ${(REGISTROS.find(y=>y[0]===x.id)||[0,x.nome])[1]}`:"Condição do edital",r==="tem"?"atende":r==="nao"?"nao":"conferir",
      x.nome+(r==="tem"?" (marcado em Documentos)":r==="nao"?" (em Documentos está marcado que não tem; se o edital aceitar pedido em andamento, marque «atende»)":""));});
  return {itens,eliminado:itens.some(x=>x.situacao==="nao"),conferir:itens.filter(x=>x.situacao==="conferir"),atende:itens.filter(x=>x.situacao==="atende")};
}

/* A NOTA de 0 a 100: a comprovada (o que já está demonstrado) e a possível (resolvendo o que depende da associação) */
function avaliar(e,caso,prm,est,c,hoje){
  const p=est.perfil||{},w=prm.pesos||{},dia=diaDoCaso(e,c,hoje);
  const pt=portao(e,caso,est,c,hoje),docs=documentosDoCaso(caso,prm,est,c,dia);
  const area=pt.itens.find(x=>x.id==="area").situacao,terr=pt.itens.find(x=>x.id==="territorio").situacao;
  const exp=p.experiencias||[],dele=caso.areas||[],naArea=exp.filter(x=>!dele.length||dele.includes("qualquer")||dele.includes(x.area));
  const orgao=norm(e.orgao).slice(0,40),jaFinanciou=orgao&&exp.some(x=>{const f=norm(x.financiador);return f.length>3&&(orgao.includes(f)||f.includes(orgao));});
  const financiado=exp.some(x=>cheio(x.financiador)),prontos=docs.filter(d=>d.ok).length;
  const g=(f,m)=>Math.round(f*m*10)/10;
  const D=[
    ["tema","Área",area==="atende"?1:area==="conferir"?.4:0,area==="nao"?0:1,area==="atende"?"a área coincide":"conferir a área com o objeto do edital"],
    ["territorio","Território",terr==="atende"?1:terr==="conferir"?.5:0,terr==="nao"?0:1,terr==="atende"?"o edital vale para a associação":"confirmar no edital onde ele vale"],
    ["experiencia","Experiência",naArea.length>=3?1:naArea.length===2?.8:naArea.length===1?.6:exp.length?.3:0,1,
      naArea.length>=3?"três experiências ou mais na área":naArea.length?`${plural(naArea.length,"experiência","experiências")} na área: registrar mais, até três`:"registrar em Documentos as experiências na área do edital"],
    ["documentacao","Documentos",docs.length?prontos/docs.length:.5,1,docs.length?`${prontos} de ${docs.length} documentos prontos na data`:"o edital lido não lista documentos"],
    ["capacidade","Capacidade",(cheio(p.equipe)?.55:0)+(cheio(p.estrutura)?.45:0),1,cheio(p.equipe)&&cheio(p.estrutura)?"equipe e estrutura descritas":"descrever a equipe e a estrutura em Documentos"],
    ["historico","Histórico",jaFinanciou?1:financiado?.6:0,jaFinanciou?1:financiado?.6:exp.length?0:.6,jaFinanciou?"este financiador já apoiou a associação":financiado?"já executou recurso de terceiros":"registrar quem já financiou projetos da associação"]];
  const dims=D.map(([id,nome,v,m,nota])=>({id,nome,peso:w[id]||0,pontos:g(v,w[id]||0),maximo:g(m,w[id]||0),porque:nota}));
  const nota=Math.round(dims.reduce((s,x)=>s+x.pontos,0)),possivel=Math.max(nota,Math.round(dims.reduce((s,x)=>s+x.maximo,0)));
  const cor=perfilVazio(p)?"cinza":pt.eliminado?"vermelho":nota>=prm.cores.verde&&!pt.conferir.length?"verde":nota>=prm.cores.amarelo?"amarelo":"vermelho";
  const sobe=dims.filter(x=>x.maximo>x.pontos).map(x=>({nome:x.nome,ganho:Math.round((x.maximo-x.pontos)*10)/10,como:x.porque})).sort((a,b)=>b.ganho-a.ganho);
  return {nota,possivel,cor,dims,sobe,portao:pt,documentos:docs,faltam:docs.filter(d=>!d.ok),dias:ehData(dia)&&dia!==hoje||ehData(e.fim)?entre(hoje,dia):null,dia};
}

/* O CONSELHO DE SETE: as posições falam do que está nos fatos do caso; o neutro pondera e a decisão dele é a que vale */
const POSICOES=["Extremamente pessimista","Pessimista","Levemente pessimista","Neutro (ponderador)","Levemente otimista","Otimista","Extremamente otimista"];
const CADEIRAS=["Relatoria de contas públicas em tribunal superior","Doutrina de direito administrativo sobre parcerias","Advocacia do terceiro setor, com pós-doutorado","Procuradoria de contas em fomento e convênios",
  "Cátedra de licitações e contratos","Relatoria de prestações em tribunal de contas estadual","Advocacia de direito financeiro e integridade","Magistratura em direito público","Doutrina de direito constitucional do terceiro setor","Governança de entidades sem fins lucrativos"];
function sorteio(semente,lista,n){          // a mesma semente, o mesmo conselho; outro caso, outro conselho
  let h=2166136261;for(const ch of String(semente))h=Math.imul(h^ch.codePointAt(0),16777619);
  const r=()=>{h=(h+0x6D2B79F5)|0;let t=Math.imul(h^h>>>15,1|h);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};
  const l=[...lista];for(let i=l.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[l[i],l[j]]=[l[j],l[i]];}
  return l.slice(0,n);
}
function conselho(e,caso,av,est,hoje){
  const pt=av.portao,falta=av.faltam,dias=av.dias,h=caso.historico||{},nao=pt.itens.filter(x=>x.situacao==="nao"),q=sorteio(e.id+"|"+hoje.slice(0,4),CADEIRAS,7);
  const nomes=(l,n)=>l.slice(0,n).map(x=>x.nome).join("; ")+(l.length>n?`; e mais ${l.length-n}`:"");
  const L=[[],[],[],[],[],[],[]];
  if(nao.length)L[0].push(`Exigência que elimina: ${nao.map(x=>`${x.nome.toLowerCase()} (${x.porque})`).join("; ")}. Enviada assim, a inscrição é recusada.`);
  if(dias!=null&&dias<=7)L[0].push(`${dias===1?"Resta":"Restam"} ${plural(dias,"dia","dias")}. Certidão pode vencer ou não sair a tempo.`);
  if(falta.length>=5)L[0].push(`Faltam ${falta.length} documentos. É muito trabalho para reunir de uma vez.`);
  if((h.livros||0)<2)L[0].push("O Eldorado não tem outra edição deste financiador. O modo como ele julga é desconhecido.");
  if(!L[0].length)L[0].push("Nenhuma falha que elimine à vista. Isso não garante a habilitação, que é do órgão.");
  if(falta.length)L[1].push(`Pendentes: ${nomes(falta,4)}.`);
  if(perfilVazio(est.perfil))L[1].push("O perfil da associação está em branco. Os documentos sairão incompletos.");
  if(!caso.lido&&pt.conferir.some(x=>x.id==="leitura"))L[1].push("O edital ainda não foi lido inteiro na página oficial. Pode haver exigência que não aparece aqui.");
  if(!L[1].length)L[1].push("Documentos reunidos. Resta a divergência de forma na conferência do órgão.");
  if(pt.conferir.length)L[2].push(`Dependem de conferência: ${pt.conferir.slice(0,3).map(x=>x.porque).join("; ")}.`);
  if(dias!=null&&dias>7&&dias<=20)L[2].push(`${dias} dias é uma janela apertada para certidões e revisão do projeto.`);
  if(!L[2].length)L[2].push("Cenário controlável, desde que cada documento seja conferido com a lista do edital.");
  if(pt.atende.length)L[4].push(`Já atendido: ${pt.atende.map(x=>x.nome.toLowerCase()).filter((x,i,a)=>a.indexOf(x)===i).join(", ")}.`);
  if(av.documentos.length-falta.length>0)L[4].push(`${plural(av.documentos.length-falta.length,"documento pronto","documentos prontos")} para esta inscrição.`);
  if(!L[4].length)L[4].push("O caminho é reunir o que falta.");
  if(pt.itens.find(x=>x.id==="area").situacao==="atende")L[5].push("O objeto do edital está na área em que a associação atua.");
  if(dias!=null&&dias>20)L[5].push(`${dias} dias dão tempo para reunir os documentos e melhorar o projeto.`);
  if((h.livros||0)>=2)L[5].push(`O Eldorado guarda ${h.livros} registros deste financiador. Dá para saber o que ele costuma pedir.`);
  if(!L[5].length)L[5].push("A oportunidade cabe no porte e na atuação de uma associação de bairro.");
  if(!nao.length)L[6].push(`Nenhum impedimento definitivo. Resolvendo o que depende da associação, a nota vai de ${av.nota} a ${av.possivel}.`);
  if(cheio(e.valor))L[6].push(`Recurso em disputa: ${String(e.valor).slice(0,120)}.`);
  L[6].push("Aprovar gera experiência comprovada, que conta nos próximos editais.");
  let decisao,porque;
  const naoGera=falta.filter(x=>!x.preparado);
  if(nao.length){decisao="descartar";porque=`não atende a uma exigência que elimina: ${nao.map(x=>x.nome.toLowerCase()).join(", ")}`;}
  else if(pt.conferir.length){decisao="regularizar antes";porque=`${plural(pt.conferir.length,"ponto do edital precisa","pontos do edital precisam")} de conferência antes de decidir`;}
  else if(dias!=null&&dias<=7&&naoGera.length>=4){decisao="regularizar antes";porque=`${naoGera.length} documentos pendentes para ${plural(dias,"dia","dias")}: risco alto de inscrição incompleta`;}
  else if(falta.length){decisao="concorrer";porque=`nada elimina a associação; ${plural(falta.length,"documento a providenciar","documentos a providenciar")} dentro do prazo`;}
  else{decisao="concorrer";porque="exigências atendidas e documentos reunidos";}
  const parametros=["Conferir cada documento com a lista escrita no edital antes do envio.","Certidão válida no dia do envio, não só no dia da emissão.","Projeto e orçamento no modelo do próprio edital, quando houver.","Campo sem informação fica em branco e vai para a lista de pendências. Nada é preenchido por suposição."];
  if(dias!=null&&dias<=15)parametros.push(`Com ${plural(dias,"dia","dias")}, começar pelo que depende de terceiros: cartório, contador e certidões.`);
  const mitigacao=[...pt.conferir.slice(0,4).map(x=>({risco:x.porque,acao:"confirmar no texto do edital e marcar em «Posso participar?»"})),...falta.slice(0,8).map(x=>({risco:x.nome,acao:x.obter||x.porque}))];
  return {decisao,porque,parametros,mitigacao,posicoes:POSICOES.map((nome,i)=>({nome,cadeira:q[i],pontos:i===3?[`Decisão: ${decisao}. Motivo: ${porque}.`]:L[i]}))};
}

/* O CRONOGRAMA DE TRÁS PARA A FRENTE: com menos dias do que o primeiro marco pede, os marcos se apertam na mesma proporção */
function cronograma(e,c,prm,hoje){
  const fim=ehData(e.fim)?e.fim.slice(0,10):ehData((c||{}).alvo)?c.alvo:null;if(!fim||fim<hoje)return null;
  const total=entre(hoje,fim),maior=Math.max(...prm.marcos.map(m=>m[1])),curto=total<maior;
  return {fim,curto,dias:total,marcos:prm.marcos.map(([nome,d])=>({nome,em:mais(fim,-(curto?Math.floor(d*total/maior):d))}))};
}

/* as linhas «item | quantidade | valor» do orçamento, com o total */
const numero=t=>{let s=String(t||"").replace(/[^\d.,-]/g,"");if(s.includes(","))s=s.replace(/\./g,"").replace(",",".");else if(/^\d{1,3}(\.\d{3})+$/.test(s))s=s.replace(/\./g,"");const n=parseFloat(s);return isNaN(n)?null:n;};
const reais=n=>n==null?"":"R$ "+n.toFixed(2).replace(".",",").replace(/\B(?=(\d{3})+(?!\d))/g,".");
const partes=t=>String(t||"").split(/\r?\n/).map(x=>x.trim()).filter(Boolean).map(x=>x.split("|").map(y=>y.trim()));
function orcamento(texto){
  const linhas=partes(texto).map(([item,q,v])=>{const qt=numero(q),un=numero(v);return {item,quantidade:q||"",unitario:un,total:qt!=null&&un!=null?qt*un:null};});
  return {linhas,total:linhas.reduce((s,x)=>s+(x.total||0),0),incompletas:linhas.filter(x=>x.total==null).length};
}
/* a simulação dos critérios do edital: «critério | peso | quanto a associação faz» */
function criterios(texto){
  const linhas=partes(texto).map(([nome,p,f])=>({nome,peso:numero(p),faz:numero(f)}));
  return {linhas,maximo:linhas.reduce((s,x)=>s+(x.peso||0),0),estimado:linhas.reduce((s,x)=>s+Math.min(x.faz||0,x.peso==null?Infinity:x.peso),0)};
}

/* as contas: Lei 13.019/2014, artigos 68, 69 e 71; Decreto 8.726/2016 para a parceria federal */
function contas(caso,c){
  const x=(c||{}).execucao||{},saida=[];
  if(ehData(x.fim)&&caso.publica){
    saida.push({nome:"Prestação de contas final",em:mais(x.fim,90),base:"até 90 dias depois do fim da vigência, com mais 30 se houver justificativa (Lei 13.019/2014, artigo 69)"});
    saida.push({nome:"Guardar os originais até",em:String(+mais(x.fim,90).slice(0,4)+10)+mais(x.fim,90).slice(4),base:"dez anos, contados do dia seguinte ao da prestação de contas (Lei 13.019/2014, artigo 68)"});
    if(caso.esfera==="federal")saida.push({nome:"Relatório final de execução do objeto",em:mais(x.fim,30),base:"até 30 dias depois do fim da vigência, com mais 15 se for justificado; é o prazo da parceria federal, menor que o da lei (Decreto 8.726/2016, artigo 65)"});
    if(ehData(x.inicio)&&entre(x.inicio,x.fim)>365)
      for(let a=1;a<=5;a++){const f=String(+x.inicio.slice(0,4)+a)+x.inicio.slice(4,10);if(f>=x.fim)break;
        saida.push({nome:`Relatório do ${a}º ano`,em:caso.esfera==="federal"?mais(f,30):f,base:caso.esfera==="federal"?"até 30 dias depois de cada 12 meses (Decreto 8.726/2016, artigo 59)":"ao fim de cada ano, porque a parceria passa de um ano (Lei 13.019/2014, artigo 69)"});}
  }
  return saida.filter(x=>ehData(x.em)).sort((a,b)=>a.em<b.em?-1:1);
}

const ETAPAS=["Exigências conferidas","Documentos reunidos","Projeto escolhido","Projeto completo","Orçamento fechado","Inscrição enviada"];
function etapas(av,c,est){
  const pj=(est.projetos||[]).find(x=>x.id===(c||{}).projeto),o=pj?orcamento(pj.orcamento):{linhas:[]};
  const f=[!av.portao.conferir.length&&!av.portao.eliminado,!av.documentos.some(d=>!d.ok&&!["plano_trabalho","orcamento"].includes(d.id)),!!pj,!!pj&&PROJETO.every(([k])=>cheio(pj[k])),o.linhas.length>0&&!o.incompletas,
    ["submetida","em_recurso","selecionada","nao_selecionada","em_execucao","prestacao_de_contas","encerrada"].includes((c||{}).estado)];
  return {lista:ETAPAS.map((nome,i)=>({nome,feita:f[i]})),prontas:f.filter(Boolean).length,total:f.length,pronto:f.slice(0,5).every(Boolean)};
}

/* ---------- os documentos prontos, em Word (.docx), montados aqui mesmo ---------- */
const DEC27=["não há, em seu quadro de dirigentes, membro de Poder ou do Ministério Público, nem dirigente de órgão ou entidade da administração pública da mesma esfera de governo, nem cônjuge, companheiro ou parente dessas pessoas em linha reta, colateral ou por afinidade, até o segundo grau",
  "não contratará, para prestação de serviços, servidor ou empregado público, inclusive o que exerça cargo em comissão ou função de confiança, do órgão ou da entidade que celebra a parceria, nem seu cônjuge, companheiro ou parente em linha reta, colateral ou por afinidade, até o segundo grau, salvo as hipóteses previstas em lei específica e na lei de diretrizes orçamentárias",
  "não pagará, a qualquer título, com os recursos repassados: membro de Poder ou do Ministério Público, ou dirigente do órgão ou da entidade que celebra a parceria; servidor ou empregado público desse órgão ou entidade, ou seu cônjuge, companheiro ou parente até o segundo grau, salvo as hipóteses previstas em lei; e pessoa condenada por crime contra a administração pública ou o patrimônio público, por crime eleitoral com pena de prisão ou por lavagem ou ocultação de bens, direitos e valores"];
const LEI39=["está regularmente constituída e, se estrangeira, autorizada a funcionar no território nacional","não está omissa no dever de prestar contas de parceria anterior",
  "não tem como dirigente membro de Poder ou do Ministério Público, nem dirigente de órgão ou entidade da administração pública da mesma esfera de governo, nem os respectivos cônjuges, companheiros ou parentes em linha reta, colateral ou por afinidade, até o segundo grau",
  "não teve contas rejeitadas pela administração pública nos últimos cinco anos, salvo as hipóteses que a própria lei admite","não foi punida com as sanções de suspensão, impedimento ou declaração de inidoneidade ainda em vigor",
  "não teve contas de parceria julgadas irregulares ou rejeitadas por Tribunal ou Conselho de Contas, em decisão irrecorrível, nos últimos oito anos","não tem entre seus dirigentes pessoa nas situações do inciso VII do mesmo artigo"];
const linhasDe=t=>String(t||"").split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
function pecas(e,caso,av,cs,est,c,prm,hoje){
  const p=est.perfil||{},pj=(est.projetos||[]).find(x=>x.id===(c||{}).projeto),falta=new Set();
  const v=(valor,rotulo)=>{if(cheio(valor))return String(valor).trim();falta.add(rotulo);return `[preencher: ${rotulo}]`;};
  const pf=k=>v(ehData(p[k])?br(p[k]):p[k],k==="cnpj"?"CNPJ":PERFIL.find(x=>x[0]===k)[1].toLowerCase());
  // a declaração cita o edital pelo número; a manchete da notícia que o Eldorado achou não serve
  const nomeEdital=()=>v(cheio((c||{}).nome_edital)?c.nome_edital:/\d+\/20\d\d/.test(e.titulo||"")&&!/…|\.\.\./.test(e.titulo)?e.titulo:"","nome e número do edital");
  const lista=k=>cheio(p[k])?String(p[k]).split(/\r?\n/).map(x=>x.trim()).filter(Boolean).map(x=>["li",x]):null;
  const quem=()=>`${pf("razao_social")}, inscrita no CNPJ sob o número ${pf("cnpj")}, com sede em ${pf("endereco")}, ${pf("municipio")}/${pf("uf")}`;
  const assina=()=>[["assina",`${pf("municipio")}, ____ de ______________ de ________.`],["assina",""],["centro","________________________________________"],["centro",pf("representante")],["centro",pf("cargo")]];
  const papel={topo:cheio(p.razao_social)?String(p.razao_social).trim():"",pe:[p.endereco,[p.municipio,p.uf].filter(cheio).join("/"),p.telefone,p.email].filter(cheio).join(" · ")};
  const fecha=(pasta,nome,titulo,blocos)=>{(JSON.stringify(blocos).match(/[\[(]completar: [^\])"]{3,160}/g)||[]).forEach(x=>falta.add(x.slice(12)));const s=[...falta];falta.clear();return {papel,pasta,nome:(s.length?"RASCUNHO - ":"")+nome,titulo,pendencias:s,blocos:s.length?[...blocos,["quebra"],["h2","Pendências deste documento"],...s.map(x=>["li",`falta ${x}`]),["p","Retire esta página antes de enviar."]]:blocos};};
  const edital=()=>[["tabela",[["Edital",e.titulo||""],["Quem publica",e.orgao||""],["Inscrições até",ehData(e.fim)?br(e.fim):"sem data de encerramento no edital lido"],["Valor",e.valor?String(e.valor):"não informado"],["Página",e.url||""]],[2600,6900]]];
  const L=[],doOrgao=DOC?DOC.doOrgao(e,caso,est,c):[],temPlano=doOrgao.some(x=>x.tipo==="plano"),cobre=rx=>!!DOC&&DOC.cobre(caso,rx);
  // 01
  L.push(fecha("01 Edital e decisão","Parecer do conselho","Parecer do conselho sobre a participação",[...edital(),["h2","Decisão"],["p",`${cs.decisao[0].toUpperCase()+cs.decisao.slice(1)}: ${cs.porque}.`],["p",`Nota comprovada: ${av.nota} de 100. Nota possível: ${av.possivel} de 100.`],
    ["h2","As sete posições"],...cs.posicoes.flatMap(x=>[["h3",`${x.nome} (${x.cadeira})`],...x.pontos.map(y=>["li",y])]),["h2","Parâmetros de qualidade"],...cs.parametros.map(x=>["li",x]),
    ["h2","Riscos e o que fazer"],["tabela",[["Risco","O que fazer"],...cs.mitigacao.map(x=>[x.risco,x.acao])],[4750,4750],true]]));
  // 02
  L.push(fecha("02 Documentos da associação","Lista de documentos e nota técnica","Documentos pedidos e o que falta",[...edital(),["tabela",[["Documento","Situação","Por que é pedido"],...av.documentos.map(d=>[d.nome,d.ok?"pronto":"falta: "+d.porque,d.origem==="edital"?`o edital pede: ${d.base}`:d.origem==="lei"?d.base:"documento de costume"])],[3300,3000,3200],true],
    ["h2","Como obter o que falta"],...(av.faltam.length?av.faltam.map(d=>["li",`${d.nome}: ${d.obter||d.porque}`]):[["p","Nada falta."]]),["h2","A conferir no edital"],...(av.portao.conferir.length?av.portao.conferir.map(x=>["li",`${x.nome}: ${x.porque}`]):[["p","Nada a conferir."]])]));
  // 03
  const pv=(k)=>v(pj&&pj[k],PROJETO.find(x=>x[0]===k)[1].toLowerCase());
  const lin=k=>cheio(pj&&pj[k])?partes(pj[k]):[[pv(k)]];
  const o=orcamento(pj&&pj.orcamento),tb=(cab,k,larg)=>["tabela",[cab,...lin(k).map(x=>cab.map((_,i)=>x[i]||""))],larg,true];
  L.push(fecha("03 Projeto",temPlano?"Plano de trabalho completo, de apoio (o oficial é o do modelo do edital)":"Plano de trabalho","Plano de trabalho",[["h2","1. Identificação"],["tabela",[["Organização",pf("razao_social")],["CNPJ",pf("cnpj")],["Abertura do CNPJ",pf("fundada_em")],["Endereço",`${pf("endereco")}, ${pf("municipio")}/${pf("uf")}`],["Representante legal",`${pf("representante")}, ${pf("cargo")}`],["Contato",`${pf("email")} · ${pf("telefone")}`],["Projeto",v(pj&&pj.nome,"nome do projeto")]],[2600,6900]],
    ["h2","2. Realidade do território e razão do projeto"],["p",pv("diagnostico")],["h2","3. Público atendido"],["p",pv("publico")],["h2","4. Objetivos"],["p",pv("objetivo")],...lin("especificos").map(x=>["li",x.join(" ")]),
    ["h2","5. Metas e como serão medidas"],tb(["Meta","Indicador","Prazo"],"metas",[4500,3000,2000]),["h2","6. Atividades e cronograma"],tb(["Atividade","Quando","Responsável"],"cronograma",[4500,2500,2500]),
    ...(cheio(pj&&pj.metodologia)?[["h3","Como será feito"],...linhasDe(pj.metodologia).map(x=>["p",x])]:[]),["h2","7. Equipe"],...lin("equipe").map(x=>["li",x.join(" · ")]),["h2","8. Previsão de receitas e despesas"],
    ["tabela",[["Receita","Valor"],["Recurso pedido neste edital",o.total?reais(o.total):v("","orçamento")]],[7700,1800],true],
    ["tabela",[["Item","Quantidade","Valor unitário","Total"],...(o.linhas.length?o.linhas.map(x=>[x.item,x.quantidade,x.unitario==null?v("",`valor de ${x.item}`):reais(x.unitario),x.total==null?"":reais(x.total)]):[[pv("orcamento"),"","",""]]),["Total","","",reais(o.total)]],[4400,1500,1800,1800],true],
    ["h2","9. Acompanhamento, avaliação e prestação de contas"],["p",pv("monitoramento")],["h2","10. Continuidade"],["p",pv("sustentabilidade")],
    ["h2","11. Experiência da organização"],...((p.experiencias||[]).length?p.experiencias.map(x=>["li",[x.ano,x.texto,x.financiador&&`apoio: ${x.financiador}`].filter(Boolean).join(" · ")]):[["p",v("","experiências da associação")]]),...assina()]));
  if(cheio(pj&&pj.respostas))L.push(fecha("03 Projeto","Resposta a cada critério do edital","Como o projeto responde a cada critério de julgamento",[["p",`Projeto: ${v(pj.nome,"nome do projeto")}. Edital: ${nomeEdital()}.`],...linhasDe(pj.respostas).flatMap(x=>{const i=x.indexOf(": ");return i>2&&i<140?[["h3",x.slice(0,i)],["p",x.slice(i+2)]]:[["p",x]];})]));
  // os anexos do próprio edital, preenchidos (R78)
  doOrgao.forEach(x=>{x.faltas.forEach(y=>falta.add(y));L.push({...fecha(x.pasta,x.nome,x.titulo,x.blocos),origem:x.origem,url:x.url,limites:x.limites,faltas:x.faltas});});
  // 04
  if((caso.publica||(caso.documentos||[]).some(d=>d.id==="decl_impedimentos"&&!caso.judicial))&&!cobre(/art(?:igo|\.) ?39|impediment/))
    L.push(fecha("04 Declarações","Declaração de ausência de impedimentos","Declaração de ausência de impedimentos",[["p",`${quem()}, por seu representante legal, ${pf("representante")}, ${pf("cargo")}, declara, para participar do edital «${nomeEdital()}», que a organização e seus dirigentes não incorrem em nenhuma das vedações do Artigo 39 da Lei 13.019/2014, em especial que:`],...LEI39.map(x=>["li",x+";"]),["p","Confira cada item com a situação real da associação e da diretoria antes de assinar."],...assina()]));
  if((caso.publica||(caso.documentos||[]).some(d=>d.id==="decl_estrutura"))&&!cobre(/instalac|condicoes materiais|infraestrutura/))
    L.push(fecha("04 Declarações","Declaração sobre instalações e condições materiais","Declaração sobre instalações e condições materiais",[["p",`${quem()}, por seu representante legal, declara ${cheio(p.estrutura)?"que dispõe de instalações e outras condições materiais para o desenvolvimento das atividades previstas e o cumprimento das metas, e que contratará ou adquirirá com os recursos da parceria o que faltar, conforme o plano de trabalho":"que contratará ou adquirirá com os recursos da parceria as condições materiais para o desenvolvimento das atividades previstas e o cumprimento das metas, conforme o plano de trabalho"}.`],["h2","Estrutura existente"],...(lista("estrutura")||[["p",v("","estrutura da associação")]]),["h2","Equipe existente"],...(lista("equipe")||[["p",v("","equipe da associação")]]),...assina()]));
  const pede=id=>(caso.documentos||[]).some(d=>d.id===id);
  if((caso.publica||pede("decl_dirigentes"))&&!cobre(/dirigentes/))
    L.push(fecha("04 Declarações","Declaração sobre dirigentes e relação nominal","Declaração sobre dirigentes, servidores e pagamentos",[["p",`${quem()}, por seu representante legal, ${pf("representante")}, ${pf("cargo")}, declara, para participar do edital «${nomeEdital()}», nos termos do Artigo 27 do Decreto 8.726/2016 ou da norma local equivalente, que:`],...DEC27.map(x=>["li",x+";"]),
      ["h2","Relação nominal dos dirigentes"],["tabela",[["Nome e cargo","Identidade, órgão emissor e CPF","Endereço residencial, telefone e e-mail"],[`${pf("representante")}, ${pf("cargo")}`,"",""],...Array(5).fill(["","",""])],[3200,2900,3400],true],
      ["p","Preencha a tabela no Word com todos os dirigentes da ata atual. Identidade, CPF e endereço residencial não ficam no painel. Retire esta linha antes de enviar."],...assina()]));
  if(pede("decl_parentesco")&&!cobre(/parente/))
    L.push(fecha("04 Declarações","Declaração de não parentesco","Declaração de que não há parentesco",[["p",`${quem()}, por seu representante legal, ${pf("representante")}, ${pf("cargo")}, declara, para participar do edital «${nomeEdital()}», que nenhum de seus dirigentes é cônjuge, companheiro ou parente, em linha reta, colateral ou por afinidade, até o terceiro grau, de membro ou servidor do órgão que publica o edital${cheio(e.orgao)?` (${e.orgao})`:""}.`],
      ["p","Confira no edital o grau de parentesco e as pessoas que ele indica, e a situação de cada dirigente, antes de assinar. Retire esta linha antes de enviar."],...assina()]));
  // 05
  L.push(fecha("05 Formulário do edital","Dados para copiar no formulário oficial","Dados para copiar no formulário oficial",[["p","O formulário é o do próprio edital. Copie daqui para lá, campo por campo."],...edital(),["h2","Associação"],["tabela",PERFIL.map(([k,r])=>[r,pf(k)]),[3300,6200]],["h2","Projeto"],["tabela",[["Nome",v(pj&&pj.nome,"nome do projeto")],...PROJETO.filter(([k])=>k!=="orcamento").map(([k,r])=>[r,pv(k)]),["Valor total",o.total?reais(o.total):""]],[3300,6200]],["p","CPF, identidade e conta bancária não ficam neste arquivo: digite direto no formulário oficial."]]));
  // 06
  const cr=cronograma(e,c,prm,hoje);
  L.push(fecha("06 Envio","Roteiro do presidente","Roteiro do presidente",[...edital(),["h2","As datas"],...(cr?[["tabela",[["O que fazer","Até"],...cr.marcos.map(m=>[m.nome,br(m.em)])],[6500,3000],true]]:[["p","Este edital não tem data de encerramento. Escolha a data de envio na parte Prazos."]]),
    ["h2","O que só você faz"],...["Conferir e assinar o plano de trabalho e as declarações.","Ler o termo antes de aceitar as condições do edital.","Enviar a inscrição na página oficial, com o seu acesso.","Guardar o recibo com data e hora."].map(x=>["li",x]),
    ["h2","O que ainda falta"],...(av.faltam.length?av.faltam.map(d=>["li",`${d.nome}: ${d.porque}`]):[["p","Nada falta."]]),["h2","Depois do envio"],["p",caso.resultado?`Resultado: ${caso.resultado}.`:"O edital lido não traz a data do resultado: acompanhar a página oficial."],["p",caso.recurso?`Recurso: ${caso.recurso}.`:"O edital lido não traz o prazo de recurso: conferir no texto do edital no dia do resultado."]]));
  // 07
  const ct=caso.contas||{};
  L.push(fecha("07 Prestação de contas","Matriz de prestação de contas","Matriz de prestação de contas",[...edital(),["p",`Onde se presta contas: ${ct.onde||"no lugar e na forma que o termo assinado indicar"}${ct.url?` (${ct.url})`:""}.`],
    ["tabela",[["Meta","Prova da entrega","Despesa ligada","Documento fiscal"],...lin("metas").map(x=>[x[0]||"",x[1]||"relatório, fotos com data e lista de presença","",""])],[3200,2500,1900,1900],true],
    ["h2","Regras"],...(caso.publica?["Conta bancária só do projeto; pagamento por transferência ao fornecedor.","Relatório de execução do objeto, com metas previstas e alcançadas; relatório financeiro quando pedido.","Contas finais até 90 dias depois do fim da vigência, com mais 30 se houver justificativa (Artigo 69 da Lei 13.019/2014).","Guardar os originais por dez anos (Artigo 68 da Lei 13.019/2014)."]:["Seguir o termo assinado com o financiador.","Guardar nota fiscal, comprovante de pagamento e prova da entrega de cada despesa.","Relatório com metas previstas e alcançadas, fotos com data e listas de presença."]).map(x=>["li",x]),...contas(caso,c).map(x=>["li",`${x.nome}: ${br(x.em)}`])]));
  const fp=PLA&&pj?PLA.fontesDePreco(pj.orcamento,((caso.preparo||{}).comum||{}).precos,numero,reais):null;
  if(fp&&fp.linhas.length)L.splice(3,0,fecha("03 Projeto","Fontes dos preços do orçamento","Fontes dos preços do orçamento",[["p",`Referência: ${fp.fonte}. Consulta de ${br(fp.em)}. A mediana é o preço do meio: metade das compras custou menos, metade custou mais.`],["tabela",[["Item","No orçamento","Compra pública","Amostra"],...fp.linhas],[2900,1500,2700,2400],true],
    ...(fp.sem.length?[["h2","Itens que ainda precisam de cotação"],...fp.sem.map(x=>["li",x])]:[]),["p","Muitos editais pedem três cotações de fornecedores locais. Esta folha ajuda a justificar o valor e não substitui a exigência do edital."]]));
  if(DOC){const r=DOC.conferir(e,caso,av,est,c||{},doOrgao,hoje,fp);L.unshift({papel,pasta:"00 Conferência final",nome:r.pronta?"Conferência final, pode assinar":"NÃO ENVIAR AINDA, o que falta",titulo:"Conferência final da pasta contra o edital",pendencias:r.barra.map(x=>x.nome),conferencia:r,blocos:DOC.folhaDaConferencia(r,edital())});}
  return L;
}

const X=t=>String(t==null?"":t).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g,"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
function corpoDocx(titulo,blocos){
  const r=(t,n)=>String(t).split("\n").map((x,i)=>`<w:r>${n?"<w:rPr><w:b/></w:rPr>":""}${i?"<w:br/>":""}<w:t xml:space="preserve">${X(x)}</w:t></w:r>`).join("");
  const par=(est,t,n)=>`<w:p><w:pPr><w:pStyle w:val="${est}"/></w:pPr>${r(t,n)}</w:p>`;
  const tab=(ls,larg,cab)=>`<w:tbl><w:tblPr><w:tblW w:w="${larg.reduce((a,b)=>a+b,0)}" w:type="dxa"/><w:tblBorders>${["top","left","bottom","right","insideH","insideV"].map(b=>`<w:${b} w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>`).join("")}</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="90" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>${larg.map(w=>`<w:gridCol w:w="${w}"/>`).join("")}</w:tblGrid>${ls.map((l,i)=>`<w:tr><w:trPr><w:cantSplit/>${cab&&!i?"<w:tblHeader/>":""}</w:trPr>${larg.map((w,j)=>`<w:tc><w:tcPr><w:tcW w:w="${w}" w:type="dxa"/>${cab&&!i?'<w:shd w:val="clear" w:color="auto" w:fill="E8EEF6"/>':""}</w:tcPr>${par("Celula",l[j]==null?"":l[j],(cab&&!i)||(!cab&&!j))}</w:tc>`).join("")}</w:tr>`).join("")}</w:tbl><w:p><w:pPr><w:pStyle w:val="Celula"/></w:pPr></w:p>`;
  const M={p:"Corpo",assina:"Assina",centro:"Centro",h2:"Heading2",h3:"Heading3"};
  const corpo=blocos.map(b=>b[0]==="tabela"?tab(b[1],b[2],b[3]):b[0]==="quebra"?'<w:p><w:r><w:br w:type="page"/></w:r></w:p>':b[0]==="li"?`<w:p><w:pPr><w:pStyle w:val="Corpo"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>${r(b[1])}</w:p>`:par(M[b[0]],b[1])).join("");
  return `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>${par("Heading1",titulo)}${corpo}<w:sectPr><w:headerReference w:type="default" r:id="rId3"/><w:footerReference w:type="default" r:id="rId4"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1418" w:right="1134" w:bottom="1134" w:left="1247" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>`;
}
const F='<w:rFonts w:ascii="Bookman Old Style" w:hAnsi="Bookman Old Style" w:cs="Bookman Old Style"/>';
const estiloP=(id,nome,ppr,rpr,pai)=>`<w:style w:type="paragraph" ${id==="Normal"?'w:default="1" ':""}w:styleId="${id}"><w:name w:val="${nome}"/>${pai?`<w:basedOn w:val="${pai}"/>`:""}<w:qFormat/><w:pPr>${ppr}</w:pPr><w:rPr>${rpr}</w:rPr></w:style>`;
const ESTILOS=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr>${F}<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="pt-BR"/></w:rPr></w:rPrDefault></w:docDefaults>`
  +estiloP("Normal","Normal","","")+estiloP("Corpo","Corpo",'<w:spacing w:before="0" w:after="120" w:line="276" w:lineRule="auto"/><w:jc w:val="both"/>',"","Normal")+estiloP("Centro","Centro",'<w:keepNext/><w:keepLines/><w:jc w:val="center"/>',"","Normal")+estiloP("Assina","Assina",'<w:keepNext/><w:keepLines/><w:spacing w:before="120" w:after="120"/>',"","Normal")
  +estiloP("Celula","Celula",'<w:spacing w:before="40" w:after="40"/>','<w:sz w:val="20"/>',"Normal")
  +estiloP("Heading1","heading 1",'<w:keepNext/><w:spacing w:before="0" w:after="240"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/>','<w:b/><w:sz w:val="28"/>',"Normal")
  +estiloP("Heading2","heading 2",'<w:keepNext/><w:spacing w:before="240" w:after="100"/><w:outlineLvl w:val="1"/>','<w:b/><w:sz w:val="23"/>',"Normal")
  +estiloP("Heading3","heading 3",'<w:keepNext/><w:spacing w:before="140" w:after="60"/><w:outlineLvl w:val="2"/>','<w:b/><w:sz w:val="22"/>',"Normal")+"</w:styles>";
const NUM=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="454" w:hanging="284"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>`;
const RAIZ_REL='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">';
/* o papel da associação: o nome no alto, o endereço e «Página X de Y» embaixo (o edital costuma pedir timbre e folha numerada) */
const NS='xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"',PEQ='<w:rPr><w:color w:val="595959"/><w:sz w:val="16"/></w:rPr>';
const linhaPapel=(corpo,borda)=>`<w:p><w:pPr><w:pBdr><w:${borda} w:val="single" w:sz="6" w:space="4" w:color="7F7F7F"/></w:pBdr><w:jc w:val="center"/></w:pPr>${corpo}</w:p>`;
const conta=c=>`<w:r>${PEQ}<w:fldChar w:fldCharType="begin"/></w:r><w:r>${PEQ}<w:instrText xml:space="preserve"> ${c} </w:instrText></w:r><w:r>${PEQ}<w:fldChar w:fldCharType="separate"/></w:r><w:r>${PEQ}<w:t>1</w:t></w:r><w:r>${PEQ}<w:fldChar w:fldCharType="end"/></w:r>`;
const miudo=t=>`<w:r>${PEQ}<w:t xml:space="preserve">${X(t)}</w:t></w:r>`;
function docx(titulo,blocos,papel){
  const pp=papel||{},topo=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr ${NS}>${pp.topo?linhaPapel(`<w:r><w:rPr><w:b/><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve">${X(pp.topo)}</w:t></w:r>`,"bottom"):"<w:p/>"}</w:hdr>`;
  const pe=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr ${NS}>${linhaPapel((pp.pe?miudo(pp.pe)+"<w:r><w:br/></w:r>":"")+miudo("Página ")+conta("PAGE")+miudo(" de ")+conta("NUMPAGES"),"top")}</w:ftr>`;
  return zip([["[Content_Types].xml",'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/><Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>'],
    ["_rels/.rels",RAIZ_REL+'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'],
    ["word/_rels/document.xml.rels",RAIZ_REL+'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/><Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>'],
    ["word/document.xml",corpoDocx(titulo,blocos)],["word/styles.xml",ESTILOS],["word/numbering.xml",NUM],["word/header1.xml",topo],["word/footer1.xml",pe]]);
}
/* o pacote zip sem compressão: o formato do .docx e da pasta do caso */
const CRC=(()=>{const t=new Uint32Array(256);for(let i=0;i<256;i++){let c=i;for(let k=0;k<8;k++)c=c&1?0xEDB88320^c>>>1:c>>>1;t[i]=c>>>0;}return t;})();
function zip(arquivos){
  const enc=new TextEncoder(),locais=[],centrais=[];let pos=0;
  const le=(n,b)=>{const a=[];for(let i=0;i<b;i++)a.push(n>>>8*i&255);return a;};
  for(const [nome,conteudo] of arquivos){
    const n=enc.encode(nome),d=typeof conteudo==="string"?enc.encode(conteudo):conteudo;let c=0xFFFFFFFF;for(const x of d)c=CRC[(c^x)&255]^c>>>8;c=(c^0xFFFFFFFF)>>>0;
    const cab=[...le(20,2),...le(0x800,2),0,0,0,0,...le(0x21,2),...le(c,4),...le(d.length,4),...le(d.length,4),...le(n.length,2),0,0];
    locais.push(Uint8Array.from([0x50,0x4B,3,4,...cab]),n,d);
    centrais.push(Uint8Array.from([0x50,0x4B,1,2,...le(20,2),...cab,0,0,0,0,0,0,0,0,0,0,...le(pos,4)]),n);
    pos+=30+n.length+d.length;
  }
  const tc=centrais.reduce((s,x)=>s+x.length,0),fim=Uint8Array.from([0x50,0x4B,5,6,0,0,0,0,...le(arquivos.length,2),...le(arquivos.length,2),...le(tc,4),...le(pos,4),0,0]);
  const tudo=[...locais,...centrais,fim],saida=new Uint8Array(tudo.reduce((s,x)=>s+x.length,0));let o=0;for(const x of tudo){saida.set(x,o);o+=x.length;}
  return saida;
}
const nomeDeArquivo=t=>String(t).replace(/[\\/:*?"<>|\u0000-\u001f]+/g," ").replace(/\s+/g," ").trim().slice(0,90)||"arquivo";

/* R69: o livro que se juntou a outro leva o caso junto; se o livro que ficou já tem um caso começado, os dois ficam guardados */
function seguirUniao(casos,unidos){let n=0;for(const id of Object.keys(casos||{})){const f=(unidos||{})[id];if(!f||f===id||(casos[f]&&casos[f].estado))continue;casos[f]=casos[id];delete casos[id];n++;}return n;}
/* o preparo público (os modelos do órgão, os textos por critério, os números do bairro e os preços) entra nos fatos de cada caso */
function juntarPreparo(f0,j){f0.preparo=true;const comum={bairros:j.bairros||null,precos:j.precos||null};for(const [id,f] of Object.entries(f0.casos||{}))f.preparo={...((j.casos||{})[id]||{}),comum};return f0;}
const LOGICA={juntarPreparo,PROJETO_MAIS,cheio,seguirUniao,vazio,trazer,perfilVazio,registro,validade,documentosDoCaso,cadastroPermanente,portao,avaliar,conselho,cronograma,orcamento,criterios,contas,etapas,pecas,docx,zip,nomeDeArquivo,sorteio,mais,entre,br,ESTADOS,PERFIL,PROJETO,REGISTROS,reais,numero};
if(typeof module!=="undefined"&&module.exports){module.exports=LOGICA;return;}
/* ================= TELA ================= */
let P=null,F0={casos:{},parametros:{documentos:{},areas:{},pesos:{},cores:{verde:70,amarelo:45},marcos:[]},historico:{},normas:{}},EST=vazio(),CHAVE="amc_farol_v1",aberto=null,parte="decisao",projetoAberto=null,salvarEm=null,guardou=true;
const COR={verde:"var(--ok)",amarelo:"var(--alerta)",vermelho:"var(--urgente)",cinza:"#9AA3AF"},NOMECOR={verde:"enquadra",amarelo:"enquadra com pendências",vermelho:"não enquadra",cinza:"sem perfil"};
const SIT={atende:["✓","var(--ok)","atende"],nao:["✗","var(--urgente)","não atende"],conferir:["?","var(--alerta)","conferir"]};
const $=id=>document.getElementById(id);
const esc=t=>String(t==null?"":t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
const elo=(u,t)=>/^https?:\/\//.test(String(u||""))?`<a class="fdoc-bt" href="${esc(u)}" target=_blank rel="noopener noreferrer">${esc(t)} ↗</a>`:"";
const hoje=()=>{const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`;};
const assoc=()=>((P.D.enquadramento||[])[0])||{editais:[],nome:"",associacao:""};
/* o edital que fechou sai da lista do site; o caso começado guarda aqui a foto dele, e o processo trazido de fora tem a própria ficha (R73) */
const naLista=id=>(assoc().editais||[]).find(x=>x.id===id),foto=id=>(EST.casos[id]||{}).foto||{};
const edital=id=>naLista(id)||foto(id).e;
const fatos=id=>F0.casos[id]||foto(id).f;
const casoDe=id=>EST.casos[id]||{};
const calculos=new Map();
const calcula=id=>{if(calculos.has(id))return calculos.get(id);const e=edital(id),f=fatos(id);if(!e||!f)return null;const av=avaliar(e,f,F0.parametros,EST,casoDe(id),hoje());calculos.set(id,av);return av;};

function ler(){if(!guardou)return;try{const t=localStorage.getItem(CHAVE);EST=t?trazer(t):vazio();}catch(e){EST=vazio();}calculos.clear();}
function gravar(){calculos.clear();try{EST.em=new Date().toISOString();localStorage.setItem(CHAVE,JSON.stringify(EST));guardou=true;}catch(e){guardou=false;}}
const depois=()=>{clearTimeout(salvarEm);salvarEm=setTimeout(()=>{salvarEm=null;gravar();P.aoMudar("texto");},500);};
const agoraMesmo=()=>{clearTimeout(salvarEm);salvarEm=null;gravar();};
const digitando=box=>{const a=document.activeElement;return !!(box&&a&&box.contains(a)&&(a.tagName==="TEXTAREA"||a.tagName==="INPUT"&&!["checkbox","file"].includes(a.type)));};
function baixar(nome,conteudo,tipo){const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([conteudo],{type:tipo}));a.download=nome;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000);}
const WORD="application/vnd.openxmlformats-officedocument.wordprocessingml.document";

/* ---- o que a página pede ---- */
const temDados=()=>Object.keys(F0.casos).length>0;
const semPerfil=()=>perfilVazio(EST.perfil);
const dispensada=id=>casoDe(id).estado==="dispensada";
const candidatos=()=>(assoc().editais||[]).filter(e=>F0.casos[e.id]&&!F0.casos[e.id].emenda&&!dispensada(e.id));
function ordenar(l){if(semPerfil()||!temDados())return l;const n=e=>{const a=calcula(e.id);return a?(a.portao.eliminado?-100:0)+a.nota:-1;};return [...l].sort((a,b)=>n(b)-n(a));}
function selo(id){
  const f=fatos(id);if(!f)return "";
  const c=casoDe(id),av=calcula(id),nome=c.estado?(ESTADOS.find(x=>x[0]===c.estado)||[])[1]:"";
  const nota=semPerfil()?`<span class="fx-nota" style="--c:${COR.cinza}" title="preencha o perfil em Documentos para ver a nota">nota —</span>`
    :`<span class="fx-nota" style="--c:${COR[av.cor]}" title="nota comprovada ${av.nota} de 100; possível ${av.possivel}">${av.nota}<small>/100</small></span><span class=meta>${NOMECOR[av.cor]}${av.possivel>av.nota?` · pode chegar a ${av.possivel}`:""}</span>`;
  return `<div class="fx-selo">${f.emenda?`<span class="tag">emenda: só informação</span>`:nota}${nome?`<span class="tag fx-estado">${esc(nome)}</span>`:""}
    <button type="button" class="fdoc-bt principal" data-fx="abrir" data-id="${esc(id)}">${f.emenda&&!c.estado?"Pedir o caso":c.estado?"Continuar o caso":"Abrir o caso"}</button>
    ${dispensada(id)?`<button type="button" class="fdoc-bt" data-fx="voltar-fila" data-id="${esc(id)}">Trazer de volta</button>`:`<button type="button" class="fdoc-bt" data-fx="dispensar" data-id="${esc(id)}">Dispensar</button>`}</div>`;
}
function resumo(){
  const L=candidatos().filter(e=>["apta","condicao"].includes(e.classe)),av=L.map(e=>calcula(e.id)).filter(Boolean),conta=k=>Object.values(EST.casos).filter(c=>k.includes(c.estado)).length;
  const bons=av.filter(a=>!a.portao.eliminado),docs=new Set(av.flatMap(a=>a.faltam.filter(d=>!["plano_trabalho","orcamento"].includes(d.id)).map(d=>d.id)));
  return {pronto:temDados(),semPerfil:semPerfil(),media:semPerfil()||!bons.length?null:Math.round(bons.reduce((s,a)=>s+a.nota,0)/bons.length),avaliadas:bons.length,pendentes:docs.size,elegiveis:L.length,
    preparo:conta(["em_preparacao"]),enviadas:conta(["submetida"]),selecionadas:conta(["selecionada","em_execucao","prestacao_de_contas"]),dispensadas:conta(["dispensada"]),
    dims:semPerfil()||!bons.length?null:bons[0].dims.map((d,i)=>({nome:d.nome,valor:Math.round(bons.reduce((s,a)=>s+a.dims[i].pontos,0)/bons.length/(d.peso||1)*100)}))};
}
function fila(){
  return Object.entries(EST.casos).filter(([id,c])=>["em_preparacao","submetida","em_recurso","selecionada","em_execucao","prestacao_de_contas"].includes(c.estado)&&edital(id)&&fatos(id)).map(([id,c])=>{
    const e=edital(id),et=etapas(calcula(id),c,EST);
    return {id,titulo:e.titulo,associacao:assoc().nome,area:((P.D.editais||[]).find(x=>x.id===id)||{}).area||"",fonte_nome:e.orgao||"",valor_texto:e.valor||"",fim:e.fim,etapas_prontas:et.prontas,etapas_total:et.total,protocolo_pronto:et.pronto};});
}

/* ---- o caso ---- */
const PARTES=[["decisao","Decisão"],["conselho","Conselho"],["documentos","Documentos"],["projeto","Projeto"],["prazos","Prazos"],["arquivos","Arquivos prontos"],["contas","Leis e contas"],["andamento","Andamento"]];
function abrir(id){
  const e=edital(id);if(!e||!fatos(id))return;
  if(!EST.casos[id]||!EST.casos[id].estado){EST.casos[id]=Object.assign({conferidos:{}},EST.casos[id],{estado:"em_preparacao",em:hoje(),titulo:e.titulo});}
  fotografar(id);agoraMesmo();
  aberto=id;parte="decisao";P.irPara("editais");desenhaCaso();P.aoMudar("caso");const b=$("farol-caso");if(b){b.scrollIntoView({block:"start"});const t=b.querySelector("h3");if(t)t.focus({preventScroll:true});}
}
function fotografar(id){const c=EST.casos[id],e=naLista(id),f=F0.casos[id];if(c&&e&&f)c.foto={e:JSON.parse(JSON.stringify({...e,iguais:[]})),f:JSON.parse(JSON.stringify(f)),em:hoje()};}
function fechar(){aberto=null;desenhaCaso();P.aoMudar("caso");}
function desenhaCaso(){
  const box=$("farol-caso");if(!box)return;
  const e=aberto&&edital(aberto),f=aberto&&fatos(aberto);
  for(const x of ["enq-topo","farol-perfis"])if($(x))$(x).style.display=e?"none":"";
  if(!e||!f){box.innerHTML="";return;}
  const c=casoDe(aberto),av=calcula(aberto),cs=conselho(e,f,av,EST,hoje()),et=etapas(av,c,EST);
  const DC={concorrer:"var(--ok)","regularizar antes":"var(--alerta)",descartar:"var(--urgente)"};
  const partes=P.partes?P.partes(c,av):PARTES,extra=P.extra||{};if(!partes.some(x=>x[0]===parte))parte=partes[0][0];
  box.innerHTML=`<div class="cartao faixa-total fx-caso">
    <button type="button" class="fdoc-bt" data-fx="fechar">‹ Todas as oportunidades</button>
    <h3 tabindex="-1" title="${esc(e.titulo)}">${esc(e.titulo)}</h3>
    <div class=meta>${[e.orgao,["","em_preparacao"].includes(c.estado||"")?e.fim?`até ${br(e.fim)}`:"sem data de encerramento":"",e.valor&&String(e.valor).slice(0,90)].filter(Boolean).map(esc).join(" · ")}</div>
    <div class="fx-topo">
      <div class="fx-quadro" style="--c:${COR[av.cor]}"><b>${semPerfil()?"—":av.nota}</b><span>${P.rotuloNota||"nota comprovada"}<br><small>${semPerfil()?"preencha o perfil":`possível: ${av.possivel}`}</small></span></div>
      <div class="fx-quadro" style="--c:${DC[cs.decisao]}"><b class="fx-dec">${esc(cs.decisao)}</b><span><small>${esc(cs.porque)}</small></span></div>
      <div class="fx-quadro" style="--c:#0B4EA2"><b>${et.prontas}/${et.total}</b><span>etapas<br><small>${esc((et.lista.find(x=>!x.feita)||{nome:"tudo feito"}).nome.toLowerCase())}</small></span></div>
      ${elo(e.url,"Página do edital")}
    </div>
    ${semPerfil()?`<div class="fx-aviso">O perfil da associação está em branco neste navegador. <button type="button" class="fdoc-bt principal" data-fx="ir-documentos">Preencher em Documentos</button></div>`:""}
    ${f.emenda?`<div class="fx-aviso">${esc(F0.parametros.aviso_emenda||"")}</div>`:""}
    ${P.abas?P.abas(partes,parte):`<div class="abas fx-abas" role="tablist">${partes.map(([k,r])=>`<button type="button" role="tab" aria-selected="${k===parte}" class="${k===parte?"on":""}" data-fx="parte" data-k="${k}">${r}</button>`).join("")}</div>`}
    <div id="fx-parte">${({decisao:pDecisao,conselho:pConselho,documentos:pDocs,projeto:pProjeto,prazos:pPrazos,arquivos:pArquivos,contas:pContas,andamento:pAndamento,...extra})[parte](e,f,c,av,cs,et)}</div></div>`;
  if(P.aoDesenhar)P.aoDesenhar(parte);
}
const tit=(t,m)=>`<h4>${t}${m?` <span class=meta>${m}</span>`:""}</h4>`;
function pDecisao(e,f,c,av){
  const cr=criterios(c.criterios);
  return tit("As exigências que eliminam","marque o que você conferiu no edital")+`<div class="fx-lista">${av.portao.itens.map(x=>{const s=SIT[x.situacao];return `<div class="fx-item"><i style="color:${s[1]}" title="${s[2]}">${s[0]}</i><div><b>${esc(x.nome)}</b><div class=meta>${esc(x.porque)}</div></div>
      ${x.id==="prazo"&&e.fim?"":`<span class="fx-bts"><button type="button" class="fdoc-bt ${x.manual&&x.situacao==="atende"?"principal":""}" data-fx="marca" data-k="${esc(x.id)}" data-v="1">atende</button><button type="button" class="fdoc-bt ${x.manual&&x.situacao==="nao"?"principal":""}" data-fx="marca" data-k="${esc(x.id)}" data-v="0">não atende</button>${x.manual?`<button type="button" class="fdoc-bt" data-fx="marca" data-k="${esc(x.id)}" data-v="">desfazer</button>`:""}</span>`}</div>`;}).join("")}</div>`
   +(semPerfil()?"":tit("De onde vem a nota")+`<div class="fx-dims">${av.dims.map(d=>`<div><span>${esc(d.nome)}</span><span class="barra" role="img" aria-label="${d.pontos} de ${d.peso} pontos"><i style="width:${d.peso?Math.round(d.pontos/d.peso*100):0}%"></i></span><b>${String(d.pontos).replace(".",",")}<small>/${d.peso}</small></b><small class=meta>${esc(d.porque)}</small></div>`).join("")}</div>
      ${av.sobe.length?tit("O que mais sobe a nota")+`<ol class="fx-ol">${av.sobe.slice(0,4).map(x=>`<li><b>${esc(x.nome)}, até ${String(x.ganho).replace(".",",")} pontos:</b> ${esc(x.como)}</li>`).join("")}</ol>`:""}`)
   +tit("Pontuação do próprio edital","opcional: um critério por linha, no formato critério | peso | quanto a associação faz")+`<textarea data-caso="criterios" rows="4" aria-label="Critérios do edital" placeholder="Experiência na área | 30 | 20">${esc(c.criterios||"")}</textarea><div class=meta id="fx-crit">${cr.linhas.length?`Estimativa: ${cr.estimado} de ${cr.maximo} pontos.`:"O sistema ainda não lê os critérios de julgamento: copie do edital."}</div>`
   +(f.requisitos?tit("O que o edital exige","como foi lido")+`<p>${esc(f.requisitos)}</p>`:"")+(f.anexos?tit("Anexos do edital")+`<p>${esc(f.anexos)}</p>`:"");
}
function pConselho(e,f,c,av,cs){
  return `<p class=meta>Sete posições sobre os fatos deste caso. A posição neutra pondera as outras, e é a que vale.</p><div class="fx-conselho">${cs.posicoes.map((x,i)=>`<section class="${i===3?"neutro":i<3?"contra":"favor"}"><h5>${esc(x.nome)}</h5><div class=meta>${esc(x.cadeira)}</div><ul>${x.pontos.map(y=>`<li>${esc(y)}</li>`).join("")}</ul></section>`).join("")}</div>
   ${tit("Parâmetros de qualidade")}<ul>${cs.parametros.map(x=>`<li>${esc(x)}</li>`).join("")}</ul>${cs.mitigacao.length?tit("Riscos e o que fazer")+`<table class="bz-tab"><thead><tr><th>Risco</th><th>O que fazer</th></tr></thead><tbody>${cs.mitigacao.map(x=>`<tr><td>${esc(x.risco)}</td><td>${esc(x.acao)}</td></tr>`).join("")}</tbody></table>`:""}`;
}
function pDocs(e,f,c,av){
  const OR={edital:"o edital pede",lei:"a lei pede",costume:"de costume"};
  return `<p class=meta>A validade é conferida para o dia ${br(av.dia)}. Marque os documentos uma vez em Documentos: vale para todos os casos.</p>
   <div class="fx-lista">${av.documentos.map(d=>{const df=(F0.parametros.documentos||{})[d.id]||{};return `<div class="fx-item"><i style="color:${d.ok?"var(--ok)":d.preparado?"#0B4EA2":"var(--urgente)"}">${d.ok?"✓":d.preparado?"✎":"✗"}</i><div><b>${esc(d.nome)}</b> <span class=tag>${OR[d.origem]}</span><div class=meta>${esc(d.porque)}</div>${d.base?`<div class=meta>${esc(d.base)}</div>`:""}${d.ok?"":`<div class="fx-como">${esc(d.obter)}</div>`}</div>
     <span class="fx-bts">${!d.ok?elo(d.emitir,"emitir"):""}${df.gera==="plano"?`<button type="button" class="fdoc-bt" data-fx="parte" data-k="projeto">projeto</button>`:df.gera?`<button type="button" class="fdoc-bt" data-fx="tem" data-k="${esc(d.id)}">${d.ok?"desmarcar":"já está assinada"}</button>`:`<button type="button" class="fdoc-bt" data-fx="ir-documentos">marcar</button>`}</span></div>`;}).join("")||"<p>O edital lido não lista documentos. Confira na página oficial.</p>"}</div>`;
}
const campo=(k,r,v,tipo,ajuda,grupo)=>`<label class="fx-campo"><span>${esc(r)}${ajuda?` <small>${esc(ajuda)}</small>`:""}</span>${tipo==="area"?`<textarea rows="4" data-${grupo}="${k}">${esc(v||"")}</textarea>`:`<input type="${tipo||"text"}" data-${grupo}="${k}" value="${esc(v||"")}">`}</label>`;
function formProjeto(pj){
  const o=orcamento(pj.orcamento);
  const daIA=pj.texto_ia==="sim"?Array.isArray(pj.ia)?pj.ia:["diagnostico","metodologia","respostas"].filter(k=>cheio(pj[k])):[];      // o rascunho da IA local é dito onde aparece
  return `<div class="fx-form" data-projeto="${esc(pj.id)}">${daIA.length?`<div class="fx-aviso"><b>Parte deste texto é rascunho da IA do Farol.</b> Ela escreve a partir do edital e não conhece a associação. Leia e ajuste os campos marcados. <button type="button" class="fdoc-bt" data-fx="li-ia" data-k="${esc(pj.id)}">Já li e ajustei</button></div>`:""}${campo("nome","Nome do projeto",pj.nome,"text","","pj")}
    <label class="fx-campo"><span>Área</span><select data-pj="area"><option value="">escolher</option>${Object.entries(F0.parametros.areas||{}).filter(([k])=>k!=="qualquer").map(([k,r])=>`<option value="${esc(k)}" ${pj.area===k?"selected":""}>${esc(r)}</option>`).join("")}</select></label>
    ${[...PROJETO,...PROJETO_MAIS].map(([k,r,a])=>campo(k,r,pj[k],"area",daIA.includes(k)?`rascunho da IA, leia antes de enviar${a?`. ${a}`:""}`:a,"pj")+(k==="orcamento"?`<div class=meta id="fx-total">${o.linhas.length?`Total: ${reais(o.total)}${o.incompletas?` · ${plural(o.incompletas,"linha sem quantidade ou valor","linhas sem quantidade ou valor")}`:""}`:""}</div>`:"")).join("")}</div>`;
}
function pProjeto(e,f,c){
  const pj=EST.projetos.find(x=>x.id===c.projeto);
  return `<div class="fx-linha"><label class="fx-campo"><span>Projeto deste caso</span><select data-fx-muda="projeto-caso"><option value="">escolher</option>${EST.projetos.map(x=>`<option value="${esc(x.id)}" ${x.id===c.projeto?"selected":""}>${esc(x.nome||"sem nome")}</option>`).join("")}</select></label>
    <button type="button" class="fdoc-bt principal" data-fx="novo-projeto-caso">Criar um projeto novo</button>${pj?`<button type="button" class="fdoc-bt" data-fx="copiar-projeto">Copiar para adaptar a este edital</button>`:""}</div>
    ${pj?`<p class=meta>O que você escreve aqui vale para todos os casos que usam este projeto. Para mudar só neste, copie antes.</p>${formProjeto(pj)}`:`<p>O projeto é o coração da inscrição e pode ser usado em vários editais. Escreva uma vez e adapte.</p>`}`;
}
function pPrazos(e,f,c){
  const cr=cronograma(e,c,F0.parametros,hoje());
  return (e.fim?"":campo("alvo","Este edital não tem data de encerramento. Em que dia você quer enviar?",c.alvo,"date","","caso"))
   +(cr?`${cr.curto?`<div class="fx-aviso">Prazo curto: ${plural(cr.dias,"dia","dias")}. As datas foram apertadas na mesma proporção.</div>`:""}<table class="bz-tab"><thead><tr><th>O que fazer</th><th>Até</th></tr></thead><tbody>${cr.marcos.map(m=>`<tr><td>${esc(m.nome)}</td><td><b>${br(m.em)}</b>${m.em<hoje()?' <span style="color:var(--urgente)">passou</span>':""}</td></tr>`).join("")}<tr><td><b>${e.fim?"Fim das inscrições":"Data que você escolheu"}</b></td><td><b>${br(cr.fim)}</b></td></tr></tbody></table>`:e.fim?"<p>O prazo já passou.</p>":"")
   +tit("Depois do envio")+`<p><b>Resultado:</b> ${f.resultado?esc(f.resultado):"o edital lido não informa a data."}</p><p><b>Recurso:</b> ${f.recurso?esc(f.recurso):"o edital lido não informa o prazo. Confira no texto no dia do resultado."}</p>`
   +(((f.historico||{}).edicoes||[]).length?`<p><b>Edições anteriores:</b> encerradas em ${f.historico.edicoes.map(br).join(", ")}.</p>`:"");
}
function pArquivos(e,f,c,av,cs){
  const L=pecas(e,f,av,cs,EST,c,F0.parametros,hoje());
  return campo("nome_edital","Nome e número do edital, como ele se chama",c.nome_edital,"text","entra nas declarações; por exemplo, Edital de Chamamento Público nº 6/2026","caso")+`<p>${L.length} documentos em Word, na ordem da pasta do caso. O que falta aparece como <b>[preencher]</b> no texto e na última página do rascunho. Assinar é só seu.</p>
   <button type="button" class="fdoc-bt principal" data-fx="pasta">Baixar a pasta inteira</button>
   <div class="fx-lista">${L.map((x,i)=>`<div class="fx-item"><i style="color:${x.pendencias.length?"var(--alerta)":"var(--ok)"}">${x.pendencias.length?"✎":"✓"}</i><div><b>${esc(x.titulo)}</b><div class=meta>${esc(x.pasta)} · ${x.pendencias.length?`rascunho, falta: ${esc(x.pendencias.slice(0,5).join(", "))}${x.pendencias.length>5?` e mais ${x.pendencias.length-5}`:""}`:"completo"}</div></div><span class="fx-bts"><button type="button" class="fdoc-bt" data-fx="peca" data-k="${i}">baixar</button></span></div>`).join("")}</div>`;
}
const lei=id=>((((P.D.biblioteca||{}).detalhe||{}).leis||{}).por_tema?Object.values(P.D.biblioteca.detalhe.leis.por_tema).flat():[]).find(x=>x.id===id);
function pContas(e,f,c){
  const x=c.execucao||{},cts=contas(f,c),ls=(f.leis||[]).map(lei).filter(Boolean);
  return tit("Leis do assunto deste edital")+(ls.length?`<ul>${ls.map(l=>`<li>${l.link?`<a href="${esc(l.link)}" target=_blank rel="noopener noreferrer">${esc(l.titulo)}</a>`:esc(l.titulo)}</li>`).join("")}</ul>`:"<p class=meta>Nenhuma lei específica: vale o regulamento do financiador.</p>")
   +tit("Onde se presta contas")+`<p>${f.contas?`${esc(f.contas.fonte)}: ${esc(f.contas.onde)}. ${elo(f.contas.url,"abrir")}`:"Na forma do termo assinado com o financiador."}</p>`
   +(f.publica?`<ul><li>Conta bancária só do projeto.</li><li>Contas finais até 90 dias depois do fim da vigência, com mais 30 se houver justificativa.</li><li>Parceria com mais de um ano presta contas também ao fim de cada ano.</li><li>Originais guardados por dez anos.</li></ul>`:"")
   +tit("Vigência","preencha quando assinar")+`<div class="fx-linha">${campo("inicio","Começo",x.inicio,"date","","exec")}${campo("fim","Fim",x.fim,"date","","exec")}</div>`
   +(cts.length?`<table class="bz-tab"><thead><tr><th>Obrigação</th><th>Data</th><th>Base</th></tr></thead><tbody>${cts.map(k=>`<tr><td>${esc(k.nome)}</td><td><b>${br(k.em)}</b></td><td class=meta>${esc(k.base)}</td></tr>`).join("")}</tbody></table>`:"");
}
function pAndamento(e,f,c,av,cs,et){
  return `<label class="fx-campo"><span>Situação</span><select data-fx-muda="estado">${ESTADOS.map(([k,r])=>`<option value="${k}" ${c.estado===k?"selected":""}>${r}</option>`).join("")}</select></label><p class=meta>Dispensar vale só para a associação: o livro continua no Eldorado.</p>
   ${tit("Etapas")}<div class="fx-lista">${et.lista.map(x=>`<div class="fx-item"><i style="color:${x.feita?"var(--ok)":"#9AA3AF"}">${x.feita?"✓":"○"}</i><div>${esc(x.nome)}</div></div>`).join("")}</div>
   ${campo("anotacao","Anotações",c.anotacao,"area","","caso")}`;
}

/* um cadastro permanente: o que falta, como se envia e a regra oficial de cada exigência */
function umCadastro(k,r){
  const S={pronto:["✓","var(--ok)"],falta:["✗","var(--urgente)"],conferir:["?","#9AA3AF"]};
  return `<div class="fx-tema"><h4>${esc(k.nome)} <span class=meta>${r.registro==="tem"?"já cadastrada":r.registro==="nao"?"marcado que não tem":""}</span></h4><p>${esc(k.para_que)} ${esc(k.quem_pode)}</p>
    <p><b>${plural(r.prontos,"pronto","prontos")}</b>, ${plural(r.faltam,"falta","faltam")}, ${plural(r.conferir,"a conferir","a conferir")}. ${k.conferencia==="confirmado"?"Regra lida no edital oficial":"Regra lida só em parte"} em ${br(((k.fontes||[])[0]||{}).conferido_em||"")}.</p>
    <div class="fx-lista">${r.itens.map(x=>`<div class="fx-item"><i style="color:${S[x.situacao][1]}">${S[x.situacao][0]}</i><div>${esc(x.texto)}<div class=meta>${esc(x.porque)}${x.base?` · ${esc(x.base)}`:""}</div></div><span class="fx-bts">${x.situacao==="falta"?elo(x.emitir,"emitir"):""}</span></div>`).join("")}</div>
    ${tit("Como se faz")}<ol class="fx-ol">${k.passos.map(x=>`<li>${esc(x)}</li>`).join("")}</ol>
    <p><b>Envio:</b> ${esc(k.envio)}<br><b>Resposta:</b> ${esc(k.prazo_orgao)}<br><b>Validade:</b> ${esc(k.validade)}</p>
    ${(k.nao_confirmado||[]).length?`<div class="fx-aviso"><b>O que falta confirmar.</b> ${k.nao_confirmado.map(x=>esc(x.texto||x)).join(" ")}</div>`:""}
    <div class="fx-linha">${elo(k.portal.url,k.portal.nome)}${k.fontes.filter(x=>x.url!==k.portal.url).map(x=>elo(x.url,x.titulo)).join("")}</div></div>`;
}

/* ---- Documentos: o perfil, os documentos, os projetos e a cópia ---- */
function documentos(){
  const box=$("fdoc-lista");if(!box)return;const p=EST.perfil,DC=F0.parametros.documentos||{},h=hoje(),pj=EST.projetos.find(x=>x.id===projetoAberto);
  if(digitando(box))return;                                  // não redesenha embaixo de quem digita
  const abertos=new Set([...box.querySelectorAll("details[open]")].map(x=>x.dataset.k)),primeira=!box.dataset.feito;box.dataset.feito="1";
  const cx=(k,t,m,corpo,ab)=>`<details class="fx-caixa" data-k="${k}" ${(primeira?ab:abertos.has(k))?"open":""}><summary>${t} <span class=meta>${m}</span></summary>${corpo}</details>`;
  const linhaDoc=([k,d])=>{const x=EST.docs[k]||{},v=validade(x,d,h),dd=v.vence?entre(h,v.vence):null,cor=!x.tem?"#9AA3AF":!v.ok?"var(--urgente)":dd!=null&&dd<=15?"var(--alerta)":"var(--ok)";
    return `<div class="fx-item"><i style="color:${cor}">${!x.tem?"○":v.ok?"✓":"✗"}</i><div><label><input type="checkbox" data-doc="${esc(k)}" data-c="tem" ${x.tem?"checked":""}> <b>${esc(d.nome)}</b></label><div class=meta>${x.tem?esc(v.porque)+(dd!=null&&dd>=0?` (${plural(dd,"dia","dias")})`:""):esc(d.obter||"")}</div>
      ${d.certidao?`<div class="fx-linha">${campo("emitida_em","Emitida em",x.emitida_em,"date","","").replace('data-="',`data-doc="${k}" data-c="`)}${campo("vence_em","Vale até",x.vence_em,"date",d.validade?`se vazio, ${d.validade} dias`:"","").replace('data-="',`data-doc="${k}" data-c="`)}</div>`:""}</div><span class="fx-bts">${elo(d.emitir,"emitir")}</span></div>`;};
  const L=Object.entries(DC).filter(([,d])=>d.gera!=="plano"),prontos=L.filter(([k,d])=>validade(EST.docs[k],d,h).ok).length;
  box.innerHTML=`<div class="fx-aviso ok"><b>Fica só neste navegador.</b> Nada daqui vai para a internet. Não digite CPF, identidade, conta bancária nem senha. Baixe uma cópia de vez em quando: limpar o navegador apaga tudo.${guardou?"":' <b style="color:var(--urgente)">Este navegador não deixou guardar: baixe a cópia antes de sair.</b>'}
      <div class="fx-linha" style="margin-top:8px"><button type="button" class="fdoc-bt principal" data-fx="copia">Baixar a cópia</button><label class="fdoc-bt" style="cursor:pointer">Trazer uma cópia<input type="file" accept=".json,application/json" data-fx-muda="trazer" style="position:absolute;opacity:0;width:1px"></label><span class=meta>${EST.em?`guardado em ${br(EST.em.slice(0,10))}`:""}</span></div></div>
   ${cx("perfil","Perfil da associação",semPerfil()?"em branco":`${PERFIL.filter(([k])=>cheio(p[k])).length} de ${PERFIL.length} campos`,`<div class="fx-form dois">${PERFIL.map(([k,r,t])=>campo(k,r,p[k],t,"","perfil")).join("")}</div>
      ${tit("Áreas em que atua")}<div class="fx-marcas">${Object.entries(F0.parametros.areas||{}).filter(([k])=>k!=="qualquer").map(([k,r])=>`<label><input type="checkbox" data-area="${esc(k)}" ${(p.areas||[]).includes(k)?"checked":""}> ${esc(r)}</label>`).join("")}</div>
      ${tit("Registros e títulos")}<div class="fx-form dois">${REGISTROS.map(([k,r])=>`<label class="fx-campo"><span>${esc(r)}</span><select data-registro="${k}">${[["","não informado"],["tem","tem"],["nao","não tem, ou foi negado"]].map(([x,t])=>`<option value="${x}" ${registro(p,k)===x?"selected":""}>${t}</option>`).join("")}</select></label>`).join("")}</div>
      <div class="fx-form dois">${campo("equipe","Equipe",p.equipe,"area","quem faz o quê","perfil")}${campo("estrutura","Estrutura",p.estrutura,"area","sede, equipamentos, espaços cedidos","perfil")}</div>`,semPerfil())}
   ${cx("experiencias","Experiências",plural((p.experiencias||[]).length,"registrada","registradas"),`${(p.experiencias||[]).map((x,i)=>`<div class="fx-exp">${["ano","texto","financiador"].map(k=>campo(k,{ano:"Ano",texto:"O que foi feito e quantas pessoas atendeu",financiador:"Quem apoiou"}[k],x[k],"text","","exp").replace("<input ",`<input data-i="${i}" `)).join("")}<label class="fx-campo"><span>Área</span><select data-exp="area" data-i="${i}"><option value="">escolher</option>${Object.entries(F0.parametros.areas||{}).filter(([k])=>k!=="qualquer").map(([k,r])=>`<option value="${esc(k)}" ${x.area===k?"selected":""}>${esc(r)}</option>`).join("")}</select></label><button type="button" class="fdoc-bt" data-fx="tira-exp" data-k="${i}">retirar</button></div>`).join("")}<button type="button" class="fdoc-bt principal" data-fx="nova-exp">Incluir uma experiência</button>`,semPerfil())}
   ${cx("docs","Documentos e certidões",`${prontos} de ${L.length} prontos hoje`,`<div class="fx-lista">${L.map(linhaDoc).join("")}</div>`,true)}
   ${(F0.parametros.cadastros||[]).length?cx("cadastros","Cadastros no Ministério Público","abertos o ano todo",`<p class=meta>Valem para qualquer associação. Estar no cadastro não garante receber: quem escolhe é o promotor ou o procurador de cada caso.</p>${F0.parametros.cadastros.map(k=>umCadastro(k,cadastroPermanente(k,F0.parametros,EST,h))).join("")}`,false):""}
   ${cx("projetos","Projetos",plural(EST.projetos.length,"projeto","projetos"),`<div class="fx-linha">${EST.projetos.map(x=>`<button type="button" class="fdoc-bt ${x.id===projetoAberto?"principal":""}" data-fx="ver-projeto" data-k="${esc(x.id)}">${esc(x.nome||"sem nome")}</button>`).join("")}<button type="button" class="fdoc-bt" data-fx="novo-projeto">Criar um projeto</button></div>${pj?formProjeto(pj):""}`,true)}`;
}

/* ---- Biblioteca ---- */
const SITLEI={monitorar:"em vigor, acompanhada",vigente:"em vigor",localizar_fonte_oficial_consolidada:"falta o endereço oficial",revisar_em_conjunto_com_normas_supervenientes:"ler com as normas mais novas",revisao_humana_prioritaria:"conferir a redação atual"};
const TEMAS={parcerias_e_fomento:"Parcerias e fomento",gestao_e_controle:"Gestão e controle",crianca_adolescente:"Criança e adolescente",pessoa_idosa:"Pessoa idosa",assistencia_social:"Assistência social",cultura:"Cultura",esporte:"Esporte",constituicao_e_direitos:"Constituição e direitos"};
const MESES=["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"];
function biblioteca(aba){
  const B=P.D.biblioteca||{},pt=((B.detalhe||{}).leis||{}).por_tema||{},H=F0.historico||{},usos={};Object.values(F0.casos).forEach(c=>(c.leis||[]).forEach(l=>usos[l]=(usos[l]||0)+1));
  if(aba==="leis"){const T=F0.parametros.temas_lei||{};
    return `<p class=meta>Cada lei com endereço oficial é relida a cada sete dias. A mudança de redação aparece aqui com a data.</p>`+Object.keys(pt).filter(t=>pt[t].length).sort().map(t=>`<div class="fx-tema"><h4>${esc(TEMAS[t]||t.replace(/_/g," "))} <span class=meta>${esc(T[t]||"")}</span></h4>${pt[t].map(n=>{const r=(F0.normas||{})[n.id]||{},rev=/^revogada/.test(n.situacao||"");
      return `<div class="fx-item"><i style="color:${rev?"var(--urgente)":r.mudou_em?"var(--alerta)":n.link?"var(--ok)":"#9AA3AF"}">${rev?"✗":r.mudou_em?"!":n.link?"✓":"?"}</i><div><b>${n.link?`<a href="${esc(n.link)}" target=_blank rel="noopener noreferrer">${esc(n.titulo)}</a>`:esc(n.titulo)}</b><div class=meta>${rev?"revogada: só para contas antigas":esc(SITLEI[n.situacao]||n.situacao||"")}${n.link&&n.conferida_em?` · conferida em ${br(n.conferida_em)}`:""}${r.mudou_em?` · <b>a redação mudou em ${br(r.mudou_em)}: releia os casos ligados</b>`:""}${usos[n.id]?` · vale para ${plural(usos[n.id],"oportunidade aberta","oportunidades abertas")}`:""}</div></div></div>`;}).join("")}</div>`).join("");}
  if(aba==="oportunidades"){const X=H.exigencias_mais_cobradas||[],R=(P.D.proximas_aberturas||[]).filter(x=>x.base>1),m=Math.max(1,...X.map(x=>x.ocorrencias));
    return `<p class=meta>O que ${(H.editais_lidos||0).toLocaleString("pt-BR")} editais lidos pediram, e quando os mesmos editais costumam abrir.</p><div class="fx-duas"><div>${tit("Documentos mais pedidos")}${X.map(x=>`<div class="fx-barra"><span>${esc(x.exigencia)}</span><span class="barra"><i style="width:${Math.round(x.ocorrencias/m*100)}%"></i></span><b>${x.ocorrencias}</b></div>`).join("")||"<p class=meta>Sem histórico.</p>"}</div>
      <div>${tit("Épocas que se repetem")}${R.map(x=>`<div class="fx-item"><i style="color:#0B4EA2">◷</i><div><b>${esc(MESES[+x.data.slice(5,7)-1])} de ${x.data.slice(0,4)}</b><div>${esc(x.titulo)}</div><div class=meta>${x.base} edições anteriores</div></div></div>`).join("")||"<p class=meta>Ainda não há edital com duas edições na mesma época.</p>"}</div></div>`;}
  if(aba==="associacoes"){const a=assoc(),C=Object.entries(EST.casos).filter(([,c])=>c.estado);
    return `<h4>${esc(a.nome)}</h4><p class=meta>${semPerfil()?"O perfil ainda está em branco neste navegador.":`${(EST.perfil.areas||[]).length} áreas, ${plural((EST.perfil.experiencias||[]).length,"experiência","experiências")} e ${plural(EST.projetos.length,"projeto","projetos")} neste navegador.`}</p>
      ${C.length?`<table class="bz-tab"><thead><tr><th>Caso</th><th>Situação</th><th>Prazo</th><th></th></tr></thead><tbody>${C.map(([id,c])=>{const e=edital(id);return `<tr><td>${esc(e?e.titulo:c.titulo||"oportunidade que saiu da lista")}</td><td>${esc((ESTADOS.find(x=>x[0]===c.estado)||[])[1]||"")}</td><td>${e&&e.fim?br(e.fim):"—"}</td><td>${e?`<button type="button" class="fdoc-bt" data-fx="abrir" data-id="${esc(id)}">abrir</button>`:""}</td></tr>`;}).join("")}</tbody></table>`:"<p>Nenhum caso aberto. Abra um no Enquadramento.</p>"}`;}
  const g=H.regimes||{},n=(g.data_marcada||0)+(g.sem_data||0)+(g.encerrada||0)||1;
  return `<p class=meta>Os livros da Biblioteca pelo tipo de prazo.</p>${[["Com data marcada","data_marcada"],["Sem data de encerramento","sem_data"],["Encerrados, no histórico","encerrada"]].map(([r,k])=>`<div class="fx-barra"><span>${r}</span><span class="barra"><i style="width:${Math.round((g[k]||0)/n*100)}%"></i></span><b>${(g[k]||0).toLocaleString("pt-BR")}</b></div>`).join("")}`;
}

/* ---- as ações ---- */
const novoProjeto=()=>{const x={id:"p"+Date.now().toString(36)+Math.random().toString(36).slice(2,5),nome:"",area:""};EST.projetos.push(x);return x;};
function acao(b){
  const k=b.dataset.k,id=b.dataset.id,c=aberto&&(EST.casos[aberto]=EST.casos[aberto]||{conferidos:{}});
  const refaz=t=>{agoraMesmo();desenhaCaso();P.aoMudar(t||"caso");};
  switch(b.dataset.fx){
    case "abrir":return abrir(id);
    case "fechar":return fechar();
    case "parte":parte=k;return desenhaCaso();
    case "dispensar":EST.casos[id]=Object.assign({conferidos:{}},EST.casos[id],{antes:casoDe(id).estado||"",estado:"dispensada",titulo:(edital(id)||{}).titulo,em:hoje()});return refaz();
    case "voltar-fila":{const x=EST.casos[id];x.estado=x.antes||"";delete x.antes;if(!x.estado&&!Object.keys(x.conferidos||{}).length)delete EST.casos[id];return refaz();}
    case "marca":c.conferidos=c.conferidos||{};if(b.dataset.v==="")delete c.conferidos[k];else c.conferidos[k]=b.dataset.v==="1";return refaz();
    case "tem":{const d=EST.docs[k]=EST.docs[k]||{};d.tem=!d.tem;return refaz();}
    case "ir-documentos":P.irPara("documentos");documentos();return;
    case "novo-projeto-caso":c.projeto=novoProjeto().id;return refaz();
    case "copiar-projeto":{const o=EST.projetos.find(x=>x.id===c.projeto),n=novoProjeto();Object.assign(n,o,{id:n.id,nome:`${o.nome||"projeto"} (adaptado)`});c.projeto=n.id;return refaz();}
    case "li-ia":{const x=EST.projetos.find(y=>y.id===k);if(!x)return;x.texto_ia="lido";delete x.ia;refaz();return documentos();}
    case "novo-projeto":projetoAberto=novoProjeto().id;agoraMesmo();documentos();return;
    case "ver-projeto":projetoAberto=projetoAberto===k?null:k;documentos();return;
    case "nova-exp":(EST.perfil.experiencias=EST.perfil.experiencias||[]).push({ano:"",texto:"",area:"",financiador:""});agoraMesmo();documentos();return;
    case "tira-exp":EST.perfil.experiencias.splice(+k,1);agoraMesmo();documentos();P.aoMudar("perfil");return;
    case "copia":return baixar(`farol-copia-${hoje()}.json`,JSON.stringify(EST,null,1),"application/json");
    case "peca":case "pasta":{const e=edital(aberto),f=fatos(aberto),av=calcula(aberto),L=pecas(e,f,av,conselho(e,f,av,EST,hoje()),EST,c,F0.parametros,hoje());
      if(b.dataset.fx==="peca"){const x=L[+k];return baixar(nomeDeArquivo(x.nome)+".docx",docx(x.titulo,x.blocos,x.papel),WORD);}
      return baixar(`${(L[0].conferencia||{pronta:true}).pronta?"":"NÃO ENVIAR AINDA - "}${nomeDeArquivo(e.titulo).slice(0,60)}.zip`,zip(L.map(x=>[`${x.pasta}/${nomeDeArquivo(x.nome)}.docx`,docx(x.titulo,x.blocos,x.papel)])),"application/zip");}
  }
}
function escreve(el){
  const d=el.dataset,v=el.type==="checkbox"?el.checked:el.value;
  if("perfil" in d)EST.perfil[d.perfil]=v;
  else if("pj" in d){const pj=EST.projetos.find(x=>x.id===el.closest("[data-projeto]").dataset.projeto);if(!pj)return;pj[d.pj]=v;
    if(d.pj==="orcamento"){const o=orcamento(v),t=el.closest("[data-projeto]").querySelector("#fx-total");if(t)t.textContent=o.linhas.length?`Total: ${reais(o.total)}${o.incompletas?` · ${plural(o.incompletas,"linha sem quantidade ou valor","linhas sem quantidade ou valor")}`:""}`:"";}}
  else if("caso" in d&&aberto){EST.casos[aberto][d.caso]=v;if(d.caso==="criterios"&&$("fx-crit")){const r=criterios(v);$("fx-crit").textContent=r.linhas.length?`Estimativa: ${r.estimado} de ${r.maximo} pontos.`:"";}}
  else if("exec" in d&&aberto)(EST.casos[aberto].execucao=EST.casos[aberto].execucao||{})[d.exec]=v;
  else if("exp" in d){const x=(EST.perfil.experiencias||[])[+d.i];if(x)x[d.exp]=v;}
  else if("doc" in d)(EST.docs[d.doc]=EST.docs[d.doc]||{})[d.c]=v;
  else if("area" in d){const s=new Set(EST.perfil.areas||[]);v?s.add(d.area):s.delete(d.area);EST.perfil.areas=[...s];}
  else if("registro" in d)(EST.perfil.registros=EST.perfil.registros||{})[d.registro]=v;
  else return false;
  return true;
}
function ligar(){
  document.addEventListener("click",ev=>{const b=ev.target.closest&&ev.target.closest("[data-fx]");if(b){ev.preventDefault();ev.stopPropagation();acao(b);}});
  document.addEventListener("input",ev=>{const t=ev.target;if(t.closest&&t.closest("#farol-caso,#fdoc-lista,[data-farol-form]")&&t.type!=="checkbox"&&t.type!=="date"&&t.tagName!=="SELECT"&&escreve(t))depois();});
  document.addEventListener("change",ev=>{const t=ev.target;if(!t.closest||!t.closest("#farol-caso,#fdoc-lista,[data-farol-form]"))return;
    if(t.dataset.fxMuda==="trazer"){const f=t.files&&t.files[0];if(!f)return;f.text().then(x=>{const n=trazer(x);if(!semPerfil()&&!confirm("Trocar tudo o que está neste navegador pela cópia escolhida?"))return;EST=n;agoraMesmo();delete $("fdoc-lista").dataset.feito;t.blur();documentos();desenhaCaso();P.aoMudar("perfil");})
      .catch(()=>P.abreModal("<h3 style='margin:0'>A cópia não foi trazida</h3>","<p>O arquivo não é uma cópia do Farol. O que estava aqui continua igual.</p>"));return;}
    if(t.dataset.fxMuda==="projeto-caso"){EST.casos[aberto].projeto=t.value;agoraMesmo();desenhaCaso();P.aoMudar("caso");return;}
    if(t.dataset.fxMuda==="estado"){Object.assign(EST.casos[aberto],{estado:t.value,em:hoje(),titulo:(edital(aberto)||{}).titulo});agoraMesmo();desenhaCaso();P.aoMudar("caso");return;}
    if(t.type==="checkbox"||t.type==="date"||t.tagName==="SELECT"){if(escreve(t)){agoraMesmo();if(t.closest("#farol-caso"))desenhaCaso();else if(t.type==="checkbox")documentos();P.aoMudar("perfil");}}});
  window.addEventListener("storage",ev=>{if(ev.key===CHAVE){ler();documentos();if(!digitando($("farol-caso")))desenhaCaso();P.aoMudar("caso");}});
  window.addEventListener("beforeunload",()=>{if(salvarEm)gravar();});
}
/* a associação em uso (R73): cada uma tem o seu lugar no navegador; sem escolha, é a do Enquadramento */
const ativa=()=>{try{return localStorage.getItem("amc_farol_ativa")||"";}catch(e){return "";}};
function trocar(id){if(salvarEm)agoraMesmo();try{localStorage.setItem("amc_farol_ativa",id);}catch(e){return;}aberto=null;projetoAberto=null;CHAVE="amc_farol_v1_"+id;guardou=true;ler();const b=$("fdoc-lista");if(b)delete b.dataset.feito;}
/* a página entrega os dados e o que fazer quando algo muda; os fatos dos casos vêm num arquivo à parte */
function iniciar(pagina){
  const primeira=!P;P=pagina;
  const a=assoc();CHAVE="amc_farol_v1_"+(ativa()||a.associacao||"");if(CHAVE.endsWith("_"))CHAVE="amc_farol_v1";
  if(primeira)ligar();
  if(salvarEm)agoraMesmo();
  ler();
  return (pagina.farol?Promise.resolve(pagina.farol):fetch("dados/farol.json?t="+Date.now(),{cache:"no-store"}).then(r=>{if(!r.ok)throw new Error("HTTP "+r.status);return r.json();}))
    .then(j=>{if(j&&j.parametros&&j.parametros.documentos)F0=j;else if(j&&j.erro)F0.erro=j.erro;}).catch(e=>{F0.erro=String(e.message||e);})
    .then(()=>F0.preparo?null:fetch("dados/farol_preparo.json?t="+Date.now(),{cache:"no-store"}).then(r=>r.ok?r.json():null).then(j=>{if(j)juntarPreparo(F0,j);}).catch(()=>{}))      // sem ele, os documentos gerais
    .then(()=>{const n=seguirUniao(EST.casos,F0.unidos);Object.keys(EST.casos).filter(id=>EST.casos[id].estado).forEach(fotografar);if(n)agoraMesmo();calculos.clear();documentos();if(!digitando($("farol-caso")))desenhaCaso();P.aoMudar("dados");});
}
raiz.Farol={iniciar,selo,ordenar,resumo,fila,abrir,documentos,biblioteca,dispensada,erro:()=>F0.erro||"",aberto:()=>aberto,
  logica:LOGICA,estado:()=>EST,trazer:n=>{EST=n;agoraMesmo();},gravar:agoraMesmo,reler:()=>{if(!salvarEm)ler();},depois,guardou:()=>guardou,trocar,associacao:()=>CHAVE.replace(/^amc_farol_v1_?/,""),edital,naLista,fatos,calcula,candidatos,dados:()=>F0,parte:k=>{parte=k;desenhaCaso();},
  desenhar:desenhaCaso,fechar,novoProjeto,formProjeto,fotografar};
})(typeof window!=="undefined"?window:globalThis);
