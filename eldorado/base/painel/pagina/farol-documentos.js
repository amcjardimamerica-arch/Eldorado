/* FAROL DE ALEXANDRIA · OS DOCUMENTOS NO MODELO DO ÓRGÃO E A CONFERÊNCIA FINAL (titular, 24/12/2026: «Construir nessa ordem», R78).
   Só lógica, sem tela. O modelo (os anexos que o edital manda preencher) vem do site, em dados/farol_preparo.json; os dados da associação e
   do projeto, deste navegador: o preenchimento acontece aqui, e nada sai daqui.
   Regra de ouro: o que a associação não cadastrou sai marcado com [preencher: …]; CPF, identidade, conta bancária e assinatura nunca são
   escritos pelo Farol; e a opção que depende da situação real da associação fica em branco, para ela marcar. */
(function(raiz){
"use strict";
const cheio=v=>Array.isArray(v)?v.length>0:!!String(v==null?"":v).trim();
const norm=t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const linhas=t=>String(t||"").split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
const partes=t=>linhas(t).map(l=>l.split("|").map(x=>x.trim()));
const numero=v=>{if(typeof v==="number")return v;let t=String(v==null?"":v).replace(/[^\d.,-]/g,"");if(!t)return null;if(t.includes(","))t=t.replace(/\./g,"").replace(",",".");else if(/^\d{1,3}(\.\d{3})+$/.test(t))t=t.replace(/\./g,"");const n=parseFloat(t);return Number.isFinite(n)?n:null;};
const reais=n=>n==null?"":"R$ "+Number(n).toLocaleString("pt-BR",{minimumFractionDigits:2,maximumFractionDigits:2});
const br=s=>/^\d{4}-\d{2}-\d{2}/.test(String(s||""))?`${s.slice(8,10)}/${s.slice(5,7)}/${s.slice(0,4)}`:String(s||"");
const corta=(t,n)=>t.length<=n?t.replace(/[\s:;,]+$/,""):t.slice(0,n).replace(/\s+\S*$/,"").replace(/[\s:;,]+$/,"")+"…";
const maiuscula=t=>t?t[0].toUpperCase()+t.slice(1):t;

/* ---------- que dado cada rótulo pede: o primeiro que casa vale ---------- */
const PESSOAL=/\bcpf\b|\brg\b|identidade|orgao (?:expedidor|emissor)|expedi|nascimento|nacionalidade|naturalidade|estado civil|profissao|filiacao|titulo de eleitor|\bpis\b|\braca\b|\bcor\b|\bgenero\b|orientacao|endereco residencial|endereco\W+(?:do|da|dos)\W+(?:dirigente|representante|responsavel|presidente)|\bresidente|domiciliad/;
const BANCO=/\bbanco\b|agencia|conta (?:corrente|bancaria|poupanca|especifica)|n[o.º° ]*da conta|\bconta\b|\bpix\b|favorecido/;
const CURTOS=[
  ["edital",/(?:nome|numero|n[o.º°]+|titulo) ?(?:e numero )?d[oe] (?:edital|chamamento)|edital (?:de|n)|chamamento publico n|^(?!.*(?:conforme|\bitem\b|previst)).*\bedital\W*$/],
  ["nome_projeto",/(?:nome|titulo|denominacao) d[oae] ?(?:projeto|proposta|acao|iniciativa|objeto|programa|evento|oficina|servico|atividade)|titulo\W*$|^projeto\W*$/],
  ["email",/e-?mail|correio eletronico|endereco eletronico/],
  ["telefone",/telefone|celular|whats|\bfone\b|\btel\b|contato/],
  ["mandato_fim",/mandato/],
  ["cargo",/\bcargo|\bfuncao|na qualidade de/],
  ["representante",/representante|represent\. legal|presidente|dirigente|responsavel legal|^\W*(?:nome )?(?:completo )?(?:d?[oa]? ?)responsavel\W*$|responsavel pel[ao] (?:proposta|inscricao|entidade|osc|organizacao|instituicao)|sr\W{0,3}\(?a?\)?\W*$|^\W*eu\b|nome (?:completo|legivel)|assinatura/],
  ["razao_social",/razao social|(?:nome|identificacao|denominacao)[^:]{0,14} d?[aeo]?s? ?\(?[ao]?\)? ?(?:entidade|organizacao|instituicao|osc|proponente|associacao|empresa|pessoa juridica|inscrita|interessad|candidat|coletivo|requerente)|^\W*(?:orgao ?\/ ?)?(?:entidade|organizacao|instituicao|osc|proponente|associacao)(?: proponente| da sociedade civil)?(?:\s*\/\s*\w+)?\W*$|nome fantasia|organizacao da sociedade civil\W*(?:osc)?\W*$|\b(?:a|o|da|do|pela|pelo) (?:osc|entidade|organizacao|instituicao|associacao)\W*$/],
  ["cnpj",/cnpj/],
  ["fundada_em",/fundacao|constituicao|data de (?:abertura|criacao)|criada em/],
  ["cep",/\bcep\b/],
  ["bairro",/^\W*bairro/],
  ["municipio_uf",/(?:cidade|municipio|local)\s*[\/e-]+\s*(?:uf|estado)|local ?[-\/] ?uf/],
  ["municipio",/cidade|municipio|\blocal\W*$/],
  ["uf",/\buf\b|^\W*u\.\s?f\.?\W*$|^\W*estado\W*$|^\W*estado d[oa]s? (?!civil)/],
  ["endereco",/endereco|logradouro|\bsede\b|^\W*rua\b|estabelecid|situad[ao]|localizad/],
  ["site",/\bsite\b|pagina (?:na|da) internet|redes? socia|instagram|facebook|homepage/],
  ["valor_total",/custo total|valor (?:total|global|solicitado|do projeto|da proposta|pretendido|do repasse|pleiteado|requerido)|valor \(?r\$|^\W*valor\W*$/],
  ["inicio",/(?:data|mes|previsao) (?:de|do)? ?inicio|\binicio\W*$|^\W*inicio/],
  ["termino",/(?:data|mes|previsao) (?:de|do)? ?(?:termino|fim|conclusao)|\btermino\W*$|^\W*fim\W*$/],
  ["duracao",/duracao|periodo de (?:execucao|realizacao|vigencia)|prazo de (?:execucao|vigencia)|vigencia/],
  ["quantos",/(?:numero|quantidade|n[o.º°]+|total|quantitativo) (?:de|do|estimad[oa] de) (?:beneficiari|pessoas|atendid|participant|publico)|quantas pessoas(?!.*(?:grupo|coletivo|equipe))/],
];
const LONGOS=[
  ["onde",/localizacao|abrangencia|local (?:de|da) (?:execuc|realizac)|onde (?:sera|o projeto|vai)|area de (?:atuacao do projeto|influencia)/],
  ["contrapartida",/contrapartida/],
  ["especificos",/objetivos? especific/],
  ["objetivo",/objetivo (?:geral|principal|central)|^\W*(?:\d[\d.]*\W+)?(?:d?os? )?objetivos?\b(?! especif)|finalidade/],
  ["diagnostico",/justificativa|cenario|diagnostic|realidade|contextualiz|problema|razao do projeto|relevancia|territorio|contexto|por que|importancia|interesse publico/],
  ["publico",/publico|beneficiari|quem sera|clientela|perfil d[oa]s? (?:participante|atendid)/],
  ["metas",/\bmetas?\b|indicador|meios? de verificac|resultados? (?:esperad|a serem|pretendid)|impacto|afericao/],
  ["orcamento",/orcament|custos|plano de aplicac|planilha|receitas e despesas|previsao de (?:receita|despesa)|despesas|memoria de calculo|desembolso|recursos financeiros|detalhamento d[eo]s? (?:recurso|gasto)/],
  ["cronograma",/cronograma|etapas|fases? de execuc/],
  ["metodologia",/metodolog|forma(?:s)? (?:de|e prazos? para a?) ?execuc|modo de execuc|estrategia|descricao d(?:as|e) (?:ativ|ac)|\batividades|\bacoes|desenvolvimento|como sera|modelo de execucao|plano de acao/],
  ["equipe",/equipe|recursos humanos|profissiona|ficha tecnica|corpo tecnico/],
  ["monitoramento",/monitor|avaliac|acompanhament|prestacao de contas|fiscaliza/],
  ["sustentabilidade",/sustentabilidade|continuidade|perenidade|apos o (?:termino|fim)|futuro/],
  ["acessibilidade",/acessib|inclusao|acoes afirmativas/],
  ["parceiros",/parceri|parceiros|\bredes?\b(?! socia)|articulac/],
  ["experiencia",/experiencia|historico|\bhistoria\b|capacidade (?:tecnica|operacional|instalad|gerencial)|curriculo|portfolio|trajetoria|atuacao|quem somos|breve apresentacao|sobre (?:a|o) (?:sua )?(?:organizacao|entidade|instituicao|grupo)|apresentacao da (?:entidade|osc|organizacao|instituicao)|qualificacao tecnica/],
  ["estrutura",/estrutura|instalac|espaco fisico|\bbens\b|equipamentos disponiveis|condicoes materiais/],
  ["comunicacao",/divulgac|comunicac|visibilidade/],
  ["riscos",/riscos?/],
  ["resumo",/resumo|consideracoes gerais|introducao|sintese|sinopse|objeto|descricao (?:do|da|resumida|sucinta|geral)|apresentacao/],
];
/* o documento que é da pessoa ou do banco nunca é preenchido, mesmo quando o rótulo traz outra palavra conhecida */
function rotulo(t,so){const n=norm(t).replace(/\s+/g," ").trim();if(!n)return null;
  if(/(?:orcamento|receita|faturamento|movimenta|captad[oa]|recursos)[^.]{0,60}(?:anual|ano anterior|ultim[oa]s? (?:\w+ )?anos?)/.test(n))return null;   // o dinheiro da associação no ano não é o do projeto
 
  if(/\bcodigo\b|instituicao parceira|instituicao (?:\w+ )?de vinculo|caracterizac/.test(n)&&!/postal|cnpj|cnae/.test(n))return null;
  if(so!=="longo"&&/^data\b.*(?:fundac|constituic|criac|abertura)/.test(n))return ["curto","fundada_em"];if(so!=="longo"&&/^f?uncao do/.test(n))return ["curto","cargo"];
  if(PESSOAL.test(n)&&!/^(?:endereco )?(?:completo )?(?:da )?(?:entidade|osc)\b/.test(n))return ["pessoal",n];if(BANCO.test(n)&&!/contas? (?:publica|rejeitad|de parceria)/.test(n))return ["banco",n];
  if(so!=="longo")for(const [k,rx] of CURTOS)if(rx.test(n))return ["curto",k];
  if(so!=="curto")for(const [k,rx] of LONGOS)if(rx.test(n))return ["longo",k];return null;}

/* na frase comprida vale o assunto que aparece primeiro, e não a ordem da lista */
function primeiro(t){const n=norm(t);let a=null;for(const [k,rx] of LONGOS){const m=n.match(rx);if(m&&(!a||k!=="resumo"&&(a[1]==="resumo"||m.index<a[2])))a=["longo",k,m.index];}return a&&[a[0],a[1]];}

/* ---------- os valores: do perfil, do projeto e do edital ---------- */
function meses(q){                                            // «mar/2027 a abr/2027», «março de 2027», «abril e maio de 2027» → [[2027,2],[2027,3]]
  const N=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"],n=norm(q),s=[];
  const anos=[...n.matchAll(/20\d\d/g)],achados=[...n.matchAll(/\b(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-z]*/g)];
  for(const m of achados){const a=anos.find(x=>x.index>m.index)||anos[anos.length-1];if(a)s.push([+a[0],N.indexOf(m[1])]);}
  if(!s.length)for(const m of n.matchAll(/\b(\d{1,2})\/(20\d\d)\b/g))s.push([+m[2],+m[1]-1]);return s;}
function periodo(pj){const l=partes(pj.cronograma).flatMap(x=>meses(x[1])).map(([a,m])=>a*12+m);if(!l.length)return null;const i=Math.min(...l),f=Math.max(...l),nome=v=>`${["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"][v%12]} de ${Math.floor(v/12)}`;return {i,f,inicio:nome(i),fim:nome(f),meses:f-i+1};}
function orcar(texto){const l=partes(texto).map(([item,q,v])=>{const qt=numero(q),un=numero(v);return {item,quantidade:q||"",unitario:un,total:qt!=null&&un!=null?Math.round(qt*un*100)/100:null};});return {linhas:l,total:l.reduce((s,x)=>s+(x.total||0),0),incompletas:l.filter(x=>x.total==null).length};}
const semMarca=t=>String(t||"").replace(/\s*\(completar[^)]*\)/gi,"").trim();
function metodologia(pj){                                     // a ordem das atividades já cadastradas, em texto; nada além do que está no projeto
  if(cheio(pj.metodologia))return pj.metodologia;const l=partes(pj.cronograma).filter(x=>cheio(x[0]));if(!l.length)return "";
  return "As atividades seguem esta ordem:\n"+l.map((x,i)=>`${i+1}. ${x[0].replace(/[.;]+$/,"")}${x[1]?` (${x[1]})`:""}${x[2]?`, a cargo de ${x[2]}`:""}.`).join("\n")+(cheio(pj.monitoramento)?`\n${pj.monitoramento}`:"");}
const bairroDe=t=>{const m=[...String(t||"").matchAll(/\b(?:Setor|Jardim|Vila|Bairro|Parque|Residencial|Conjunto|Cidade)\s+[^,;–\d]+/g)].map(x=>x[0].replace(/\s*-?\s*CEP.*$/i,"").replace(/^Bairro\s+/,"").trim());return m[m.length-1]||"";};
function contexto(e,caso,est,c){
  const p=est.perfil||{},R=est.respostas||{},pj=(est.projetos||[]).find(x=>x.id===(c||{}).projeto)||{},o=orcar(pj.orcamento),pe=periodo(pj);
  const edital=cheio((c||{}).nome_edital)?c.nome_edital:/\d+\/20\d\d/.test(e.titulo||"")&&!/…|\.\.\./.test(e.titulo)?e.titulo:"",mun=[p.municipio,p.uf].filter(cheio).join("/");
  const cep=(String(p.endereco||"").match(/\d{2}\.?\d{3}-?\d{3}/)||[""])[0],quantos=(norm(pj.publico).match(/(\d[\d.]*) (?:pessoas|participac|vagas|atendiment)/)||[])[1]||"";
  const V={edital,nome_projeto:pj.nome,cargo:p.cargo,representante:p.representante,razao_social:p.razao_social,cnpj:p.cnpj,fundada_em:br(p.fundada_em),email:p.email,telefone:p.telefone,cep,bairro:p.bairro||bairroDe(p.endereco),
    municipio:p.municipio,uf:p.uf,municipio_uf:mun,endereco:cheio(p.endereco)?p.endereco:"",site:p.site||R.site,mandato_fim:br(p.mandato_fim),valor_total:o.total?reais(o.total):"",inicio:pe&&pe.inicio,termino:pe&&pe.fim,duracao:pe&&`${pe.meses} meses, de ${pe.inicio} a ${pe.fim}`,quantos};
  const T={diagnostico:pj.diagnostico,publico:pj.publico,objetivo:pj.objetivo,especificos:pj.especificos,metas:pj.metas,cronograma:pj.cronograma,equipe:pj.equipe,orcamento:pj.orcamento,monitoramento:pj.monitoramento,sustentabilidade:pj.sustentabilidade,
    metodologia:metodologia(pj),estrutura:p.estrutura,parceiros:R.parceiros,contrapartida:R.contrapartida,comunicacao:R.divulga_txt,
    acessibilidade:(linhas(pj.publico).join(" ").match(/[^.]*(?:defici|acessib|libras|rampa|letra ampliada)[^.]*\./gi)||[]).map(x=>x.trim()).join(" "),
    onde:cheio(pj.local)?pj.local:[[...new Set([...[pj.objetivo,pj.especificos,pj.publico,pj.diagnostico].join(" ").matchAll(/\b(?:Setor|Jardim|Vila|Parque|Residencial|Conjunto)\s+[A-ZÀ-Ú][\wà-ú]+(?:\s(?:d[aeo]s?\s)?[A-ZÀ-Ú][\wà-ú]+)*/g)].map(x=>x[0]))].join(", "),mun].filter(cheio).join(", "),
    riscos:(String(pj.monitoramento||"").match(/Risco principal e resposta:[^\n]*/)||[""])[0].replace(/^Risco principal e resposta:\s*/,""),
    resumo:cheio(pj.nome)&&cheio(pj.objetivo)?`${pj.nome}. ${pj.objetivo}`:pj.objetivo,
    experiencia:(p.experiencias||[]).filter(x=>cheio(x.texto)||cheio(x.titulo)).map(x=>[x.ano||br(x.data),semMarca(x.titulo&&x.texto&&x.texto!==x.titulo?`${x.titulo}: ${x.texto}`:x.texto||x.titulo),x.publico&&`${x.publico} pessoas`,x.financiador&&`apoio: ${x.financiador}`].filter(cheio).join(" · ")).join("\n")};
  return {e,caso,est,c:c||{},p,pj,o,pe,V,T};
}
const NOME={edital:"nome e número do edital",nome_projeto:"nome do projeto",cargo:"cargo do representante",representante:"nome do representante",razao_social:"nome da associação",cnpj:"CNPJ",fundada_em:"data de abertura do CNPJ",email:"e-mail",telefone:"telefone",cep:"CEP",bairro:"bairro da sede",
  municipio:"município",uf:"estado",municipio_uf:"município e estado",endereco:"endereço da sede",site:"página ou rede social",mandato_fim:"fim do mandato",valor_total:"orçamento do projeto",inicio:"início do projeto",termino:"fim do projeto",duracao:"duração do projeto",quantos:"número de pessoas atendidas",
  diagnostico:"o problema e os números do território",publico:"quem será atendido",objetivo:"objetivo geral",especificos:"objetivos específicos",metas:"metas e como medir",cronograma:"atividades e cronograma",equipe:"equipe do projeto",orcamento:"orçamento",monitoramento:"acompanhamento e avaliação",sustentabilidade:"continuidade",
  metodologia:"como o projeto será feito",estrutura:"estrutura da associação",parceiros:"parceiros",contrapartida:"contrapartida",comunicacao:"divulgação",acessibilidade:"acessibilidade",riscos:"riscos",resumo:"resumo do projeto",experiencia:"experiências da associação",onde:"onde o projeto acontece"};

/* ---------- as tabelas do modelo ---------- */
const COL={orcamento:[["item",/item|descri|especific|despesa|material|servico|natureza|discrimina|rubrica|elemento/],["un",/\bunid|medida/],["q",/quant|qtd|qte/],["u",/unit/],["t",/total|estimad|medio|concedente|^(?!.*unit).*(?:valor|custo|preco)/]],
  metas:[["a",/\bmeta|resultado|objetivo/],["b",/indicador|verificac|afericao|parametro|meio|evidenc/],["c",/prazo|periodo|quando|termino|^data(?!.*inicio)/]],
  cronograma:[["a",/ativid|etapa|\bacao|\bacoes|fase|descri|meta|especific/],["b",/periodo|quando|prazo|duracao|\bmes(?:es)?\b|data/],["i",/inicio/],["f",/termino|\bfim\b|conclusao/],["c",/respons/]],
  equipe:[["a",/nome|profissional|cargo|funcao|membro|integrante/],["b",/atribui|funcao no|formacao|qualific|carga|vinculo|atividade/]]};
/* a despesa por natureza, quando o modelo separa as tabelas assim: o que é serviço vai como pessoa jurídica, e a associação muda o que for de pessoa física */
const NATUREZA=[["fisica",/pessoas? fisica/],["encargos",/encargos|obrigac/],["passagens",/passage|locomoc/],["diarias",/diaria/],["permanente",/permanente|equipamentos/],["consumo",/consumo|materia(?:l|is)\b/],["juridica",/pessoas? juridica|terceiros|servicos/]];
const naturezaDe=t=>(NATUREZA.find(([,rx])=>rx.test(norm(t)))||[])[0]||"";
const naturezaDoItem=t=>{const n=norm(t);return /encargo|inss|fgts/.test(n)?"encargos":/passage|transporte|combustivel/.test(n)?"passagens":/\bdiarias?\b(?!.*(?:som|palco|tenda))/.test(n)?"diarias":/computador|notebook|impressora|projetor|mobiliario|\bmesas?\b|cadeiras?|aquisicao de equip/.test(n)?"permanente":/\bmaterial\b(?!.*grafic)|materiais|lanche|agua mineral|camiseta|uniforme|\bkits?\b|papelaria|insumos/.test(n)?"consumo":"juridica";};
function juntaRotulos(tb){                                       // «NOME DO» numa linha e «REPRESENTANTE» na outra são o mesmo rótulo
  const T=tb.map(l=>[...l]),abre=/\b(?:d[oae]s?|n[oa]s?|e|ao?|foi|para|com|por|outr[oa]s|breve|represent\.)$/i,segue=/^(?:(?:d[oae]s?|n[oa]s?|e)\s|\(r\$\)|(?:sociais|anterior|legal|institucionais)\b)/i,n=Math.max(...T.map(l=>l.length)),mexeu=new Set();
  for(let j=0;j<n;j++)for(let i=0;i<T.length;i++){let u=i;for(let v=0;v<3&&cheio(T[i][j])&&T[i][j].length<40;v++){
    const k=[u+1,u+2].find(q=>T[q]&&cheio(T[q][j]));if(k===undefined||T[k][j].length>40||T[k].length!==T[i].length||!(abre.test(T[i][j].trim())||segue.test(T[k][j].trim())))break;
    if(cheio(T[i][j+1])&&cheio(T[k][j+1]))break;
    T[i][j]=`${T[i][j].trim()} ${T[k][j].trim()}`;T[k][j]="";if(cheio(T[k][j+1])){T[i][j+1]=T[k][j+1];T[k][j+1]="";}mexeu.add(i);mexeu.add(k);u=k;}}
  const S=[];T.forEach((l,i)=>{if(!l.some(cheio)&&mexeu.has(i))return;const a=S[S.length-1];   // o que ficou solto ao lado do rótulo juntado volta para a linha dele
    if(a&&mexeu.has(a.i)&&!cheio(l[0])&&l.length===a.l.length&&l.every((c,j)=>!cheio(c)||!cheio(a.l[j])))a.l=a.l.map((c,j)=>cheio(c)?c:l[j]);else S.push({i,l});});
  return S.map(x=>x.l);}
function tabelaDoOrgao(tb,X,puxa,grupo,feitas){
  const cab=tb.findIndex(l=>l.filter(c=>cheio(c)).length>=Math.max(2,Math.ceil(l.length*.5)));if(cab<0)return null;const acima=cab?tb[cab-1]:[],H=tb[cab].map((c,j)=>norm(cheio(c)?c:acima[j]||""));
  const NM=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"],mesDe=h=>/^(?:jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-z]*\.?$/.test(h)?NM.indexOf(h.slice(0,3)):-1;
  const grade=H.map((h,j)=>/^(?:mes )?0?(\d{1,2})[ºo°]?(?: mes)?$/.test(h)||mesDe(h)>=0?j:-1).filter(j=>j>=0),porNome=grade.length&&grade.every(j=>mesDe(H[j])>=0);
  const casa=k=>{const m={};H.forEach((h,j)=>{if(grade.includes(j))return;const a=COL[k].find(([n,rx])=>!(n in m)&&rx.test(h));if(a)m[a[0]]=j;});return m;};
  const n=k=>Object.keys(casa(k)).length,O=casa("orcamento");let k="";
  const valor="t" in O&&/valor|custo|preco/.test(H[O.t])&&"item" in O&&!grade.length&&n("orcamento")>=2&&!H.some(h=>/\bmeta|indicador|inicio/.test(h));
  if(("u" in O||"q" in O)&&n("orcamento")>=3||valor)k="orcamento";else if(grade.length>=3)k="cronograma";else if("i" in casa("cronograma")&&n("cronograma")>=2)k="cronograma";else if(n("metas")>=2&&"b" in casa("metas"))k="metas";else if(n("cronograma")>=2)k="cronograma";else if(n("equipe")>=2)k="equipe";
  if(!k)return null;const m=casa(k);let L=k==="orcamento"?X.o.linhas:partes(X.T[k]);
  if(k==="orcamento"){
    const fixas=tb.slice(cab+1).filter(l=>cheio(l[0])&&!/^\W*(?:total|\d+|\.+)/i.test(l[0])&&l.slice(1).every(c=>!cheio(c)));
    if(fixas.length>=3){puxa(`dividir o orçamento nas linhas do modelo («${fixas[0][0].slice(0,40)}», «${fixas[1][0].slice(0,40)}»…)`);return tb;}
    const nat=naturezaDe(grupo),vazia=[...tb.slice(0,cab+1),...Array.from({length:3},()=>H.map(()=>""))];
    if(nat){if(nat==="fisica"&&L.length){puxa("dizer quais serviços do orçamento são de pessoa física (o Farol pôs todos como pessoa jurídica)");return vazia;}
      if(L.length&&feitas.has(nat))return vazia;feitas.add(nat);if(L.length&&!(L=L.filter(x=>naturezaDoItem(x.item)===nat)).length)return vazia;}
    else if(feitas.has("tudo"))return vazia;else feitas.add("tudo");}
  if(!L.length){puxa(NOME[k]);return tb;}
  const saida=L.map(x=>{const r=H.map(()=>"");
    if(k==="orcamento"){const u=(x.item.match(/\(([^()]{2,18})\)\s*$/)||[])[1];if("item" in m)r[m.item]=u&&"un" in m?x.item.replace(/\s*\([^()]*\)\s*$/,""):x.item;if("un" in m)r[m.un]=u||"unidade";if("q" in m)r[m.q]=x.quantidade;if("u" in m)r[m.u]=reais(x.unitario);if("t" in m)r[m.t]=reais(x.total);}
    else{if("a" in m)r[m.a]=x[0]||"";if("b" in m)r[m.b]=x[1]||"";if("c" in m)r[m.c]=x[2]||"";
      if(k==="cronograma"){const ms=meses(x[1]).map(([a,b])=>a*12+b);if(ms.length&&X.pe){const i=Math.min(...ms)-X.pe.i,f=Math.max(...ms)-X.pe.i;grade.forEach((j,g)=>{const v=porNome?(mesDe(H[j])-X.pe.i%12+12)%12:g;if(v>=i&&v<=f)r[j]="X";});const nm=v=>`${String((X.pe.i+v)%12+1).padStart(2,"0")}/${Math.floor((X.pe.i+v)/12)}`;if("i" in m)r[m.i]=nm(i);if("f" in m)r[m.f]=nm(f);}}
      if(k==="equipe"&&!("b" in m)&&"a" in m)r[m.a]=x.join(" · ");}
    return r;});
  if(k==="orcamento"&&"t" in m){const r=H.map(()=>"");r["item" in m?m.item:0]="Total";r[m.t]=reais(L.reduce((s,x)=>s+(x.total||0),0));saida.push(r);}
  tb[cab].forEach((h,j)=>{if(cheio(h)&&!grade.includes(j)&&!saida.some(r=>cheio(r[j]))&&!/^\W*(?:[ºo] )?n[ºo.]*(?: (?:de )?meses)?$|^item$|observ|opcional|contrapartida/.test(norm(h)))puxa(`coluna «${h}» da tabela`);});
  if(k==="cronograma"&&grade.length&&X.pe&&(porNome?grade.length<12&&X.pe.meses>1:X.pe.meses>grade.length))puxa(`o projeto dura ${X.pe.meses} meses e a tabela do modelo tem ${grade.length}`);
  return [...tb.slice(0,cab+1),...saida];
}
function tabelaDeRotulos(bruta,X,puxa,curto,quem){const tb=juntaRotulos(bruta);                       // «Nome da OSC | (vazio)»: o valor entra na casa vazia ao lado, ou depois dos dois-pontos
  return compacta(tb.map(l=>l.map((c,j)=>{
    if(!cheio(c)&&j&&cheio(l[j-1])&&l[j-1].length<90){const r=rotulo(l[j-1]);quem(l[j-1]);if(r)return curto(r,l[j-1]);if(/:\s*$/.test(l[j-1])&&(l[j-1].match(/:/g)||[]).length===1)puxa(l[j-1].replace(/[\s:]+$/,"").slice(0,70));return "";}
    const partes=(String(c).match(/:(?=\s|$)/g)||[]).length;                 // «TELEFONE: E-MAIL: SITE:», três rótulos na mesma casa
    if(partes>1&&/:\s*$/.test(c)&&String(c).length<160&&!cheio(l[j+1])){const ps=String(c).split(/:\s*/).filter(cheio);if(ps.every(x=>x.length<45))return ps.map(x=>{const r=rotulo(x);return `${x}: ${r?curto(r,x):"[preencher]"}`;}).join("\n");}
    const m=String(c).match(/^([^:]{2,80}):\s*(?:____)?\s*$/);if(m&&(l.length===1||cheio(l[j+1])||j===l.length-1)){const r=rotulo(m[1]);if(!r)puxa(m[1].slice(0,70));return r?`${m[1]}: ${curto(r,m[1])}`:c;}
    return c.includes("____")||/\[[^\]]{3,}\]/.test(c)?curto(null,c):c;})));
}
/* o formulário que o PDF espalhou por muitas colunas quase vazias volta a duas: o nome do campo e a resposta */
function compacta(T){
  const n=Math.max(...T.map(l=>l.length)),cs=T.flat();if(n<5||cs.filter(cheio).length>cs.length*.5||T.filter(l=>cheio(l[0])).length<3)return T;
  const nome=x=>x.length<60&&x===x.toUpperCase()&&/[A-ZÀ-Ú]{3}/.test(x),S=[];
  for(const l of T){const c=[];for(let j=1;j<l.length;j++){if(!cheio(l[j]))continue;if(nome(l[j])&&j<l.length-1&&cheio(l[j+1])){c.push(`${l[j]}: ${l[j+1]}`);j++;}else c.push(nome(l[j])&&!/[?:]$/.test(l[j])?`${l[j]}: `:l[j]);}
    if(!cheio(l[0])&&S.length){if(c.length)S[S.length-1][1]=[S[S.length-1][1],...c].filter(cheio).join("\n");}else S.push([l[0]||"",c.join("\n")]);}
  return S;}
const largura=(ls,total)=>{                                     // nenhuma palavra partida no meio: cada coluna tem ao menos a sua palavra mais comprida
  const n=Math.max(...ls.map(l=>l.length)),col=j=>ls.map(l=>String(l[j]||"")),minimo=Array.from({length:n},(_,j)=>Math.min(22,Math.max(3,...col(j).flatMap(c=>c.split(/\s+/).map(w=>w.length)))+2)*105),quer=Array.from({length:n},(_,j)=>Math.min(46,Math.max(3,...col(j).map(c=>c.length))));
  const sm=minimo.reduce((a,b)=>a+b,0),sq=quer.reduce((a,b)=>a+b,0);if(sm>=total)return minimo.map(w=>Math.floor(w/sm*total));return minimo.map((w,j)=>Math.floor(w+(total-sm)*quer[j]/sq));};

/* o que a leitura do PDF partiu ou chamou de título sem ser: a palavra que sobrou na linha de baixo, o campo numerado e o item «a) Descrição…» do plano */
const LIMITE=/(?:m[áa]ximo|at[ée]|limite)[^\d]{0,12}(\d[\d.]*)\s*(caracteres|palavras|linhas|p[áa]ginas|laudas|toques)/i;
const vazia=c=>!cheio(c)||/^\s*clique (?:ou toque )?aqui para inserir|^\s*escolh(?:a|er) um item/i.test(String(c));
/* o formulário do Word que é uma tabela de uma coluna só: a pergunta numa linha e o espaço da resposta na de baixo */
function desenrola(b){
  const L=b[1],uma=L.filter(l=>l.length===1).length;if(L.length<4||uma<L.length*.4||L.some(l=>l.length>2))return [b];const s=[];
  for(let i=0;i<L.length;i++){const l=L[i].map(String),t=l[0].replace(/\s+/g," ").trim(),prox=L[i+1];if(!cheio(t)||vazia(t))continue;
    if(l.length===2){s.push(vazia(l[1])?["campo",t.replace(/:\s*$/,"")]:["p",`${t} ${l[1]}`]);continue;}
    if(!(prox&&prox.length===1&&vazia(prox[0]))){s.push(/lista suspensa/i.test(t)?["campo",(s[s.length-1]||[])[0]==="h"?s.pop()[1]:"Opção da lista"]:t.length<90?["h",t]:["p",t]);continue;}
    i++;const lim=t.match(LIMITE),corte=t.match(/^(.{4,70}?)(?:\s[–-]\s|:\s|\?\s)(.{12,})$/),nome=corte?corte[1]+(t[corte[1].length]==="?"?"?":""):t,r=rotulo(nome,"longo")||rotulo(t.slice(0,160),"longo");
    if((!r||r[0]!=="longo")&&t.length<110){s.push(["campo",t.replace(/:\s*$/,"")]);continue;}
    s.push(["h",nome,lim?{n:+lim[1].replace(/\./g,""),de:norm(lim[2])}:null,r&&r[0]==="longo"?r[1]:""]);if(corte)s.push(["i",corte[2]]);if(!r)s.push(["campo","Resposta"]);}
  return s;}
function arruma(B,tipo){
  const s=[];B=B.flatMap(b=>b[0]==="tab"?desenrola(b):[b]);B.forEach((b,i)=>{const a=s[s.length-1],t=b[0]==="tab"&&b[1].length===1?String(b[1][0].filter(cheio).join(" ")):typeof b[1]==="string"?b[1]:"";
    if(a&&a[0]==="p"&&(b[0]==="campo"||b[0]==="tab")&&/^[a-zà-ú]/.test(t)&&!/[.;:!?]\s*$/.test(a[1])){a[1]+=" "+t+(b[0]==="campo"?":":"");return;}
    const limpo=b[0]==="tab"?b:[b[0],String(b[1]).replace(/[\uE000-\uF8FF]\s*/g,""),...b.slice(2)],prox=B[i+1];
    if(b[0]==="h"&&tipo==="inscricao"&&/^\d+\.\d+/.test(t)&&(!prox||["h","campo"].includes(prox[0]))&&t.length<110&&(rotulo(t,"longo")||[])[0]!=="longo")limpo[0]="campo";
    else if(b[0]==="p"&&tipo==="plano"&&/^[a-z][)-]\s*(?:descricao|previsao|formas?|definicao|plano de|justificativa|metodologia|indicac|identificac|metas|cronograma|objetivo|diagnostico)/.test(norm(t))&&t.length<600)limpo[0]="h";
    s.push(limpo);});
  return s;}
/* ---------- um modelo preenchido: {blocos, faltas, limites} ---------- */
function preencher(modelo,X){
  const faltas=new Set(),limites=[],S=[],postos=new Map(),puxa=t=>faltas.add(t),B=arruma(modelo.blocos||[],modelo.tipo),plano=["plano","inscricao","orcamento","outro"].includes(modelo.tipo);
  const feitas=new Set();let grupo="",outra="";
  // o telefone da testemunha não é o do presidente: enquanto o modelo fala de outra pessoa, os dados dela ficam para ela
  const quem=t=>{const n=norm(t),m=n.match(/testemunha|contador|fiador|(?:responsavel|coordenador|gestor)(?: tecnic[oa])?(?: (?:pel[ao]|d[oae]) (?:projeto|execucao|acompanhamento|elaboracao|atividade))|responsavel tecnic[oa]|coordenador(?! d)|conjuge|agente artistico|\bartista\b|integrante|bolsista/);
    if(m)outra=m[0];else if(/representante|presidente|dirigente|razao social|entidade|instituicao|associacao|\bosc\b|proponente|cnpj/.test(n))outra="";};
  const val=(r,rot)=>{const nome=String(rot||"").replace(/^\d+(?:\.\d+)+\.?\s*/,"").replace(/[\s:_*]+$/,"").slice(0,70),n0=norm(nome).trim();quem(nome);
    if(outra&&(!r||["representante","cargo","email","telefone","endereco","cep","bairro","municipio","uf","municipio_uf","mandato_fim"].includes(r[1])||/^nome/.test(n0))&&!(r&&(r[0]==="pessoal"||r[0]==="longo"))&&!/^(?:local|data)/.test(n0)){puxa(`dados de outra pessoa: ${outra}`);return `[preencher: ${nome||outra}]`;}
    if(/^(?:local\W+(?:e )?)?data(?: d[ao] (?:assinatura|preenchimento))?$/.test(n0))return /local/.test(n0)?`${X.V.municipio_uf||"____________"}, ____ de ______________ de ________`:"____/____/________";
    if(/^complemento$/.test(n0))return "";
    if(/^as+inatura|^rubrica\b|^data (?:e|\/) as+inatura/.test(n0))return "________________________________";   // quem assina é a pessoa; o Farol não escreve nome em lugar de assinatura
    if(/^quant/.test(n0)&&r&&r[1]!=="quantos")r=null;
    if(/^documentos?\b/.test(n0)&&!/cpf|cnpj|identidade/.test(n0)){puxa("anexar: "+nome);return "[anexar]";}
    if(/checkbox|sim ?\/ ?nao|\?$/.test(n0)&&!/^(?:qual|quais|quem|quant|como|onde|por que|nome)/.test(n0)){puxa("responder: "+nome);return `[preencher: ${nome}]`;}
    if(/^0{2}\.?0{3}/.test(n0))r=["curto","cnpj"];
    if(/^nome(?: completo| legivel)?$/.test(n0))r=["curto",/entidade|proponente|organizac|instituic|osc|associac|empresa/.test(norm(grupo))&&!/represent|dirigent|respons/.test(norm(grupo))?"razao_social":"representante"];
    if(/objetivo/.test(norm(grupo))&&/^(?:geral|especificos?)$/.test(n0))r=["longo",n0==="geral"?"objetivo":"especificos"];
    if(!r&&(n0.length<4||/^(?:de|em|a|o|e|inciso|completo|sao|segue|ao|xx|x+)\b.{0,8}$/.test(n0))){puxa("completar uma lacuna do modelo");return "____________";}
    if(!r){puxa(nome||"um campo do modelo");return `[preencher: ${nome||"campo do modelo"}]`;}
    if(r[0]==="pessoal"){puxa("dado pessoal, para digitar no Word: "+nome);return "______________________";}
    if(r[0]==="banco"){puxa("dado bancário, para digitar no Word: "+nome);return "______________________";}
    if(/telefone|celular|fone/.test(n0)&&/e-?mail|eletronico/.test(n0)&&cheio(X.V.telefone)&&cheio(X.V.email))return `${X.V.telefone} · ${X.V.email}`;
    const v=r[0]==="curto"?X.V[r[1]]:X.T[r[1]];if(cheio(v))return String(v).trim();puxa(NOME[r[1]]||nome);return `[preencher: ${NOME[r[1]]||nome}]`;};
  const curto=(r,rot)=>r?val(r,rot):texto(rot);
  function texto(t){                                            // as lacunas dentro da frase
    let s=t.replace(/_{2,}\s*de(?:\s*de)+\s*(20\d\d)?/g,(_,a)=>`\u0001 de \u0001 de \u0001`).replace(/_{2,}(\s*(?:\/|de)\s*)_{2,}(\s*(?:\/|de)\s*)(?:20)?_*\d*/g,"\u0001$1\u0001$2\u0001").replace(/\(?\b(?:Local|Cidade)\s*[-\/e]+\s*(?:UF|Estado|data)\b\)?/gi,m=>/data/i.test(m)?`${X.V.municipio_uf||m}, ____ de ______________ de ________`:X.V.municipio_uf||m);
    const saida=[];let u=0;const rx=/\[([^\]]{3,110})\]|\(\s*((?:inserir|nome|cargo|informar|identifica|cidade|raz[ãa]o|n[úu]mero|preencher|descrever)[^)]{0,90})\)|(?:X{3,}[\/.\-X]*|_{3,}(?:[._\/-]+_{2,})*)(?:\s*\(([^)]{3,80})\))?/gi;
    for(const m of s.matchAll(rx)){saida.push(s.slice(u,m.index));u=m.index+m[0].length;const dica=m[1]||m[2]||m[3],antes=s.slice(Math.max(0,m.index-74),m.index).replace(/\u0001/g," ");
      if(dica&&/^(?:x|\d+|se houver|quando houver|sic|\.+)$/i.test(dica.trim())){saida.push(m[0]);continue;}
      if((m[1]||m[2])&&dica.length>60&&/caso|adot|suprim|descrev|obs|instru/i.test(dica)){const r=rotulo(dica.slice(0,60),"longo");if(r&&r[0]==="longo"&&cheio(X.T[r[1]])){saida.push(val(r,dica));continue;}puxa(dica.slice(0,70));saida.push(m[0]);continue;}
      const ult=dica||(antes.match(/([^,;.(]{3,60})[\s,(]*$/)||["",antes])[1],r=rotulo(ult)||(dica?null:rotulo(antes.slice(-46)));
      if(X.V.municipio_uf&&!dica&&ult.trim().endsWith(X.V.municipio_uf)){saida.push("____ de ______________ de ________");continue;}saida.push(val(r,ult.trim()));}
    s=saida.join("")+s.slice(u);
    if(X.V.municipio_uf&&s.length<90)s=s.replace(/,\s*(?:de\s+){1,2}(?:20)?[\s_]*\.?$/,", ____ de ______________ de ________.");
    return s.replace(/\u0001(\s*(?:\/|de)\s*)\u0001(\s*(?:\/|de)\s*)\u0001/g,(_,a,b)=>`____${a}${/de/.test(a)?"______________":"____"}${b}________`).replace(/([,.;])\s*\1/g,"$1").replace(/\s{2,}/g," ").trim();
  }
  const conteudo=k=>{                                          // o texto do projeto, na forma que ele tem
    if(!cheio(X.T[k])){puxa(NOME[k]);return [["p",`[preencher: ${NOME[k]}]`]];}
    if(k==="orcamento"){const o=X.o;return [["tabela",[["Item","Quantidade","Valor unitário","Total"],...o.linhas.map(x=>[x.item,x.quantidade,reais(x.unitario),reais(x.total)]),["Total","","",reais(o.total)]],[4400,1500,1800,1800],true]];}
    if(k==="metas")return [["tabela",[["Meta","Indicador","Prazo"],...partes(X.T.metas).map(x=>[x[0]||"",x[1]||"",x[2]||""])],[4500,3000,2000],true]];
    if(k==="cronograma")return [["tabela",[["Atividade","Quando","Responsável"],...partes(X.T.cronograma).map(x=>[x[0]||"",x[1]||"",x[2]||""])],[4500,2500,2500],true]];
    if(["especificos","equipe","experiencia","estrutura","parceiros"].includes(k))return linhas(X.T[k]).map(x=>["li",x]);
    return linhas(X.T[k]).map(x=>["p",x]);};
  const mede=(k,l,onde)=>{if(!l||!cheio(X.T[k]))return;const t=String(X.T[k]),n={caracteres:t.length,toques:t.length,palavras:t.split(/\s+/).length,linhas:Math.ceil(t.length/88)+linhas(t).length-1,paginas:t.length/2600,laudas:t.length/2100}[l.de];limites.push({onde:onde.slice(0,80),campo:NOME[k],n:l.n,de:l.de,tem:Math.ceil(n),passou:n>l.n});};
  let campos=[],op=null;
  const despeja=()=>{if(campos.length){S.push(["tabela",campos,[3300,6200]]);campos=[];}},fechaOp=()=>{if(op&&!op.marcada)puxa(`marcar a opção que vale em «${(op.nome||"opções do modelo").slice(0,60)}»`);op=null;};
  const instrucao=b=>b&&(b[0]==="i"||(b[0]==="p"&&(b[1].length<700&&!/____|\bdeclar/i.test(b[1])&&/^(?:[-•(\[]|as consideracoes dever|fundamentar|a partir d|definir|listar|relacionar|especificar|demonstrar|os objetivos especificos (?:caract|dev)|descrev|inform|apresent|detalh|indi|explic|neste|aqui|deve|quais|qual|como|a proposta deve|o proponente|no caso|caso )/i.test(norm(b[1])))));
  const familia={objetivo:["objetivo","especificos"],resumo:["resumo","objetivo"],metas:["metas"],cronograma:["cronograma"],orcamento:["orcamento"],metodologia:["metodologia","cronograma","metas"]};
  for(let i=0;i<B.length;i++){
    if(B[i][0]==="h"&&/se (?:o proponente )?for (?:uma )?pessoa fisica/.test(norm(B[i][1]))&&!/juridica/.test(norm(B[i][1]))){   // a parte da pessoa física não é da associação
      despeja();fechaOp();S.push(["h2",B[i][1]],["p","Não se aplica: a associação é pessoa jurídica."]);let j=i+1;while(j<B.length&&B[j][0]!=="h")j++;i=j-1;continue;}
    const b=B[i],[t,x]=b;if(t!=="op")fechaOp();if(t!=="campo")despeja();
    if(t==="h"||(t==="campo"&&(rotulo(x,"longo")||[])[0]==="longo"&&!(rotulo(x)||[])[0].startsWith("c"))){
      quem(x);const r=(plano||modelo.tipo==="curriculo")&&(x.length<150||/^[a-z][)-]/.test(x))&&!/voce tambem|encoraja|observacoes e comentarios|este documento/.test(norm(x))?(x.length<150&&!/^[a-z][)-]\s/.test(x)?rotulo(x,"longo"):primeiro(x.slice(0,150))):null;let k=b[3]||(r&&r[0]==="longo"?r[1]:"");grupo=x;if(k==="metodologia"&&/acessib/.test(norm(modelo.titulo)))k="acessibilidade";if(modelo.tipo==="orcamento"&&k!=="orcamento")k="";
      let j=i+1,l=b[2]||null;while(j<B.length&&instrucao(B[j])){l=l||B[j][2]||null;j++;}
      const prox=B[j],kp=prox&&(prox[0]==="h"||prox[0]==="campo")&&(rotulo(prox[1],"longo")||[])[1],desce=prox&&(prox[0]==="tab"||(kp&&(familia[k]||[]).includes(kp)&&!(/^[a-z][)-]/.test(x)&&/^[a-z][)-]/.test(prox[1])))||(prox[0]==="campo"&&t==="h"&&(rotulo(prox[1])||[])[0]&&!kp));
      despeja();S.push([t==="h"?"h2":"h3",x]);
      if(k&&!desce){if(postos.has(k))S.push(["p",`Descrito em «${corta(postos.get(k),64)}», neste documento.`]);else{postos.set(k,x);S.push(...conteudo(k));}mede(k,l,x);i=j-1;}
      else if(k&&desce&&prox[0]==="tab"){i=j-1;}
      else if(t==="campo"&&!k)S.push(["p",val(null,x)]);
      continue;}
    if(t==="campo"&&/^(?:pergunta|questao|quesito|responder as questoes|resposta as questoes)s?$/.test(norm(x).replace(/[^a-z ]/g,"").trim()))continue;   // cabeçalho de quadro, não campo
    if(t==="campo"){const r=rotulo(x,modelo.tipo==="declaracao"||modelo.tipo==="carta"?"curto":undefined);campos.push([x,val(r,x)]);continue;}
    if(t==="op"){if(!op){op={nome:grupo,marcada:false};}const n=norm(x),sim=/sem fins (?:lucrativos|economicos)|organizacao da sociedade civil|\bosc\b/.test(n)&&!/\bnao\b|cooperativa/.test(n)&&!op.marcada;if(sim)op.marcada=true;S.push(["p",`(${sim?"X":"  "}) ${x}`]);continue;}
    if(t==="tab"){const tb=x.map(l=>l.map(c=>/^\s*(?:R\$)?\s*(?:0,00|[-–])?\s*$|^\s*x\s*$|^\s*clique (?:ou toque )?aqui para inserir/i.test(String(c))?"":String(c)));if(x.some(l=>l.some(c=>/^\s*x\s*$/i.test(String(c)))))puxa(`marcar a opção que vale em «${(grupo||"quadro do modelo").slice(0,60)}»`);if(tb.slice(0,3).some(l=>{const n=l.map(norm);return n.includes("sim")&&n.includes("nao")&&n.some(c=>/peso|comentario|nota|pontu/.test(c));}))continue;   // a ficha da comissão
      const dir=/dirigent|identidade/.test(norm(tb[0].join(" ")))&&tb[0].length>1;
      let r;if(dir){puxa("dado pessoal, para digitar no Word: relação dos dirigentes");r=[tb[0],...Array.from({length:Math.max(4,tb.length-1)},(_,k)=>tb[0].map((h,j)=>k===0&&!j?[X.V.representante,X.V.cargo].filter(cheio).join(", "):""))];}
      else r=(plano&&tabelaDoOrgao(tb,X,puxa,grupo,feitas))||tabelaDeRotulos(tb,X,puxa,curto,quem);
      const n=Math.max(...r.map(l=>l.length));r=r.map(l=>[...l,...Array(n-l.length).fill("")]);
      const uteis=Array.from({length:n},(_,j)=>j).filter(j=>r.some(l=>cheio(l[j])));if(uteis.length&&uteis.length<n)r=r.map(l=>uteis.map(j=>l[j]));   // a coluna que o PDF inventou sai
      S.push(["tabela",r,largura(r,9500),r[0].filter(cheio).length>=2&&r.length>1&&!/:$/.test(r[0][0])]);continue;}
    if(t==="i"){if(/adotar[áa] uma das|escolher? uma das|conforme a sua situa/i.test(x)){puxa("escolher no texto a redação que vale para a associação e apagar as outras");S.push(["p",x]);}else if(/\bnota\b|^obs/i.test(x))S.push(["p",x]);continue;}
    if(/^_{3,}\W*$/.test(x))continue;
    if(/^nota explicativa/i.test(x)){puxa("ler as notas explicativas do modelo e deixar em cada item só a redação que vale para a associação");continue;}
    if(/adotar[áa] uma das|escolher? uma das .{0,30}(?:reda|op)/i.test(x)){puxa("escolher a redação que vale para a associação e apagar as outras");S.push(["p",x]);continue;}
    if(/nome d[oe]s? dirigente.{0,140}(?:identidade|cpf)/i.test(x)&&x.length<260){puxa("dado pessoal, para digitar no Word: relação dos dirigentes");
      S.push(["tabela",[["Nome do dirigente e cargo","Identidade, órgão expedidor e CPF","Endereço residencial, telefone e e-mail"],[[X.V.representante,X.V.cargo].filter(cheio).join(", "),"",""],...Array(5).fill(["","",""])],[3200,2900,3400],true]);continue;}
    if(/^_{3,}/.test(x)&&/nome|cargo|assinatura|representante|dirigente|presidente/i.test(x)||/^\(?(?:nome|assinatura)\b.{0,90}(?:representante|dirigente|presidente|respons[áa]vel)/i.test(x)&&x.length<150){S.push(["assina",""],["centro","________________________________________"],["centro",val(["curto","representante"])],["centro",val(["curto","cargo"])]);continue;}
    if(/^\W*(?:local|cidade)\b.{0,30}(?:data|de\W*_)/i.test(x)&&x.length<90){S.push(["assina",`${X.V.municipio_uf||"____________"}, ____ de ______________ de ________.`]);continue;}
    S.push([/^(?:[-•●▪]|[a-z]\)|[IVX]+ [-–])\s/.test(x)?"li":"p",texto(x.replace(/^[-•●▪]\s*/,""))]);
  }
  despeja();fechaOp();
  return {blocos:S,faltas:[...faltas],limites};
}

/* ---------- quais modelos entram na pasta e o que eles substituem ---------- */
const PASTA={plano:"03 Projeto",orcamento:"03 Projeto",curriculo:"03 Projeto",declaracao:"04 Declarações",dirigentes:"04 Declarações",carta:"04 Declarações",inscricao:"05 Formulário do edital",outro:"05 Formulário do edital"};
const modelos=caso=>((((caso||{}).preparo||{}).modelos)||[]).filter(m=>m&&m.blocos&&m.quem!=="outro");
const tipos=caso=>new Set(modelos(caso).map(m=>m.tipo));
/* a declaração do órgão toma o lugar da declaração geral do Farol sobre o mesmo assunto */
function cobre(caso,rx){return modelos(caso).some(m=>["declaracao","dirigentes"].includes(m.tipo)&&rx.test(norm(m.titulo+" "+m.blocos.slice(0,12).map(b=>b[0]==="tab"?"":b[1]).join(" ").slice(0,1500))));}
function doOrgao(e,caso,est,c){
  const X=contexto(e,caso,est,c);
  return modelos(caso).map(m=>{const r=preencher(m,X),pg=m.paginas&&m.paginas[0]?`, página ${m.paginas[0]}`:"";
    return {pasta:PASTA[m.tipo]||PASTA.outro,nome:`${m.rotulo?m.rotulo+" - ":""}${m.titulo}`.slice(0,110),titulo:maiuscula(m.titulo),tipo:m.tipo,blocos:r.blocos,faltas:r.faltas,limites:r.limites,url:m.url,origem:`${m.rotulo||"modelo"} do edital${pg}`};});
}

/* ---------- A CONFERÊNCIA FINAL: a pasta pronta contra o edital ---------- */
function conferir(e,caso,av,est,c,prontos,hoje,precos){
  const X=contexto(e,caso,est,c),{pj,o,pe,p}=X,barra=[],aviso=[],ok=[],poe=(l,nome,porque,acao)=>l.push({nome,porque,acao:acao||""}),pr=(caso||{}).preparo||{},lt=pr.leitura||{},vp=lt.valor_projeto||null;
  const nao=av.portao.itens.filter(x=>x.situacao==="nao"),conf=av.portao.conferir;
  nao.forEach(x=>poe(barra,x.nome,x.porque,"Sem isto a inscrição é eliminada."));
  conf.forEach(x=>poe(barra,x.nome,x.porque,"Marque «atende» ou «não atende» em «Posso participar?»."));
  if(!nao.length&&!conf.length)poe(ok,"Exigências que eliminam","todas conferidas");
  av.documentos.filter(d=>!d.ok&&!["plano_trabalho","orcamento"].includes(d.id)&&!d.gera).forEach(d=>poe(barra,d.nome,d.origem==="edital"?`o edital pede: ${d.base}`:d.porque||d.base,d.obter||""));
  if(!cheio(pj.id))poe(barra,"Projeto","nenhum projeto escolhido para este edital","Escolha uma das ideias de plano ou um projeto da associação.");
  else{
    const tudo=JSON.stringify(pj),ab=[...tudo.matchAll(/\[(?:completar|preencher): ([^\]]{3,160})/g)].map(m=>m[1]);
    if(/simula[çc]|exemplo de simula/i.test(tudo))poe(barra,"Projeto de verdade","o texto do projeto diz que é uma simulação","Troque pelo projeto real antes de enviar.");
    ab.forEach(x=>poe(barra,"Trecho por completar no projeto",x));
    if(pj.texto_ia==="sim")poe(aviso,"Texto escrito pela IA do Farol","parte da justificativa, da metodologia e das respostas aos critérios","Leia e ajuste antes de enviar: ele escreve rascunho, não conhece a associação.");
    if(!o.linhas.length||o.incompletas)poe(barra,"Orçamento",o.linhas.length?`${o.incompletas} linha(s) sem quantidade ou valor`:"sem itens");
    const br_=vp&&(!vp.moeda||vp.moeda==="BRL"),T=numero(c.valor_pedido)||(br_&&vp.max)||null,min=(br_&&vp.min)||null;
    if(T&&o.total>T+.5)poe(barra,"Valor acima do limite",`o orçamento soma ${reais(o.total)} e o limite por projeto é ${reais(T)}`,"Corte itens ou reduza as quantidades.");
    else if(min&&o.total&&o.total<min-.5)poe(barra,"Valor abaixo do mínimo",`o orçamento soma ${reais(o.total)} e o mínimo é ${reais(min)}`);
    else if(T&&o.total)poe(ok,"Valor pedido",`${reais(o.total)}, dentro do limite de ${reais(T)}`);
    else if(o.total)poe(aviso,"Limite de valor","o edital lido não diz o valor por projeto","Confira no edital antes de enviar.");
    if(pe){const m=lt.duracao_max_meses||null;if(m&&pe.meses>m)poe(barra,"Duração acima do permitido",`o cronograma tem ${pe.meses} meses e o edital aceita até ${m}`);
      if(e.fim&&pe.i<+e.fim.slice(0,4)*12+ +e.fim.slice(5,7)-1)poe(barra,"Cronograma antes do edital",`a primeira atividade é em ${pe.inicio}, antes do fim das inscrições (${br(e.fim)})`,"Mude as datas do cronograma.");
      const mp=partes(pj.metas).flatMap(x=>meses(x[2])).map(([a,b])=>a*12+b);if(mp.length&&Math.max(...mp)>pe.f)poe(aviso,"Meta depois do fim do projeto","há meta com prazo depois da última atividade do cronograma");}
    else poe(barra,"Cronograma","as atividades estão sem mês e ano");
    const semInd=partes(pj.metas).filter(x=>!cheio(x[1])).length;if(!partes(pj.metas).length)poe(barra,"Metas","sem meta escrita");else if(semInd)poe(aviso,"Metas sem indicador",`${semInd} meta(s) sem dizer como serão medidas`);
    const cot=Object.keys(est.cotacoes||{}).length,cp=((precos||{}).linhas||[]).length;((precos||{}).acima||[]).forEach(x=>poe(aviso,"Preço acima das compras públicas",x,"Reduza ou justifique com três cotações."));
    if(cp)poe(ok,"Preços com fonte pública",`${cp} de ${o.linhas.length} itens`);if(!cot&&o.linhas.length>cp)poe(aviso,"Pesquisa de preços",`${o.linhas.length-cp} item(ns) sem cotação nem fonte pública`,"Junte três cotações desses itens.");
    const cr=(lt.criterios||[]),resp=norm(pj.respostas||"");cr.forEach(x=>{if(!resp.includes(norm(x.nome||x).slice(0,40)))poe(aviso,"Critério sem resposta própria",`«${x.nome||x}»`,"Escreva na parte do projeto que responde aos critérios.");});
    if(cr.length&&cr.every(x=>resp.includes(norm(x.nome||x).slice(0,40))))poe(ok,"Critérios de julgamento",`${cr.length} respondidos, um a um`);
  }
  const M=modelos(caso);
  if(M.length)poe(ok,"Modelos do órgão",`${M.length} preenchidos no formato do edital: ${M.map(m=>m.rotulo||m.titulo).slice(0,8).join(", ")}`);
  else poe(aviso,"Modelos do órgão",pr.situacao==="sem_modelo"?"o edital foi lido e não traz modelo próprio":pr.situacao==="so_pagina"?"o edital está só na página, sem arquivo nem anexo para baixar":"o Farol não encontrou os anexos deste edital","Veja na página oficial se há plano, ficha ou declaração em modelo próprio.");
  const outros=((pr.modelos)||[]).filter(m=>m&&m.quem==="outro");if(outros.length)poe(aviso,"Anexos que só valem em certos casos",outros.map(m=>`${m.rotulo||""} ${m.titulo}`.trim()).join("; ").slice(0,400),"Use só se for o caso da associação ou da equipe.");
  (prontos||[]).forEach(x=>(x.limites||[]).forEach(l=>{if(l.passou)poe(barra,"Texto maior que o permitido",`«${l.onde}» aceita ${l.n} ${l.de} e o texto tem cerca de ${l.tem}`);}));
  (prontos||[]).filter(x=>x.origem).forEach(x=>{const f=x.faltas.filter(y=>!/^dado (?:pessoal|bancário)/.test(y));if(f.length)poe(barra,x.nome,`falta: ${f.slice(0,6).join("; ")}${f.length>6?` e mais ${f.length-6}`:""}`);});
  const pess=(prontos||[]).filter(x=>(x.faltas||[]).some(y=>/^dado (?:pessoal|bancário)/.test(y)));if(pess.length)poe(aviso,"Dados pessoais e bancários",`para digitar no Word, em ${pess.length} documento(s): ${pess.map(x=>x.nome).slice(0,5).join("; ")}`);
  if(!cheio(p.cnpj))poe(barra,"CNPJ","não está no cadastro da associação");
  if(!cheio(X.V.edital))poe(aviso,"Nome do edital","as declarações citam o edital pelo nome e número","Escreva no fim da tela «Prontos em Word».");
  if(e.fim&&hoje&&e.fim<hoje)poe(barra,"Prazo",`as inscrições terminaram em ${br(e.fim)}`);
  const un=l=>{const s=new Set();return l.filter(x=>{const k=x.nome+"|"+x.porque;return s.has(k)?false:(s.add(k),true);});};
  return {pronta:!barra.length,barra:un(barra),avisos:un(aviso),certos:un(ok),em:hoje||""};
}
function folhaDaConferencia(r,cabeca){
  const t=(l,a)=>l.length?[["tabela",[["O que","Por quê","O que fazer"],...l.map(x=>[x.nome,x.porque,x.acao])],[2900,3800,2800],true]]:[["p",a]];
  return [...(cabeca||[]),["h2",r.pronta?"Pronta para a sua leitura e assinatura":`Ainda não envie: ${r.barra.length} ponto(s) impedem`],["p",r.pronta?"Nada do que o Farol sabe conferir impede o envio. A leitura final, a assinatura e o envio são do representante.":"Cada linha abaixo elimina a inscrição ou contraria o edital. Resolva todas e baixe a pasta de novo."],
    ["h2","O que impede o envio"],...t(r.barra,"Nada."),["h2","O que vale conferir"],...t(r.avisos,"Nada."),["h2","O que já está certo"],...(r.certos.length?r.certos.map(x=>["li",`${x.nome}: ${x.porque}`]):[["p","Nada confirmado ainda."]])];
}

/* ---------- o arquivo do próprio órgão (.docx): os rótulos ficam onde estão e o valor entra ao lado ---------- */
function preencherArquivo(xml,X){                                // recebe e devolve o word/document.xml
  const faltas=new Set();let postos=0;const X_=t=>String(t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"),Y=t=>t.replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&quot;/g,'"').replace(/&apos;/g,"'").replace(/&amp;/g,"&");
  const txt=p=>[...p.matchAll(/<w:t(?: [^>]*)?>([\s\S]*?)<\/w:t>/g)].map(m=>Y(m[1])).join("");
  const poe=(p,v)=>{const rpr=(p.match(/<w:rPr>[\s\S]*?<\/w:rPr>/)||[""])[0],r=v.split("\n").map((l,i)=>`<w:r>${rpr}${i?"<w:br/>":""}<w:t xml:space="preserve">${X_(l)}</w:t></w:r>`).join("");return /<\/w:p>$/.test(p)?p.replace(/<\/w:p>$/,r+"</w:p>"):p.replace(/\/>$/,`>${r}</w:p>`);};
  const val=(t)=>{const r=rotulo(t);if(!r)return null;if(r[0]==="pessoal"||r[0]==="banco"){faltas.add("para digitar no Word: "+t.slice(0,70));return null;}const v=r[0]==="curto"?X.V[r[1]]:X.T[r[1]];if(!cheio(v)){faltas.add(NOME[r[1]]);return null;}return String(v).replace(/ \| /g,", ");};
  const P=/<w:p(?: [^>]*)?\/>|<w:p(?: [^>]*)?>[\s\S]*?<\/w:p>/g;
  let s=xml.replace(/<w:tr[ >][\s\S]*?<\/w:tr>/g,tr=>{const cs=tr.match(/<w:tc>[\s\S]*?<\/w:tc>|<w:tc [\s\S]*?<\/w:tc>/g);if(!cs||cs.length<2||/<w:tbl>/.test(tr.slice(5)))return tr;let ant="";
    for(const c of cs){const t=txt(c).trim();if(!t&&ant&&ant.length<90){const v=val(ant);if(v){const ps=c.match(P);if(ps){const u=ps[0],novo=c.replace(u,()=>poe(u,v));tr=tr.replace(ant_c+c,()=>ant_c+novo);postos++;}}}ant=t;var ant_c=c;}return tr;});
  s=s.replace(P,p=>{if(/<w:drawing|<w:pict/.test(p))return p;const t=txt(p).trim(),m=t.match(/^([^:_]{2,110}?)\s*:\s*[_.\s…]*$/);if(!m)return p;const v=val(m[1]);if(!v)return p;postos++;
    const limpo=p.replace(/(<w:t(?: [^>]*)?>)([\s\S]*?)(<\/w:t>)/g,(_,a,b,c)=>a+b.replace(/_{2,}|\.{4,}/g,"")+c);return poe(limpo," "+v);});
  return {xml:s,postos,faltas:[...faltas]};
}
const API={rotulo,contexto,preencher,modelos,tipos,cobre,doOrgao,conferir,folhaDaConferencia,preencherArquivo,periodo,meses,orcar,metodologia,NOME};
if(typeof module!=="undefined"&&module.exports)module.exports=API;else raiz.FarolDocumentos=API;
})(typeof window!=="undefined"?window:globalThis);
