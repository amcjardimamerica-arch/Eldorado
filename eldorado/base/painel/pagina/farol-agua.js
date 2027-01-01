/* A água dos tanques da calculadora (R133; titular, 01/01/2027: «Quero que a parte amarela do liquido seja melhor desenhada para ter movimento de água natural»).
   O tanque continua sendo desenhado pela tela: a altura e as camadas vêm do HTML, e aqui só se pinta o líquido. A superfície é uma corda de água: cada coluna puxa as
   vizinhas, a onda anda, bate na parede e volta. Por cima dela vão as ondulações pequenas, com a velocidade que a água dá a cada comprimento de onda. Quem muda o
   valor derrama água: o nível sobe com inércia e o tanque balança até assentar. Sem movimento no sistema da pessoa, fica um quadro parado. */
(function(){"use strict";
const calmo=window.matchMedia?matchMedia("(prefers-reduced-motion: reduce)"):{matches:false},T=new Map(),G=260,PASSO=1/120;let rodando=0,antes=0;
const rgb=c=>{const m=/^#([0-9a-f]{6})$/i.exec(String(c).trim());return m?[0,2,4].map(i=>parseInt(m[1].slice(i,i+2),16)):[42,116,198];},
  mix=(a,b,k)=>a.map((x,i)=>Math.round(x+(b[i]-x)*k)),cor=(c,a)=>`rgba(${c[0]},${c[1]},${c[2]},${a==null?1:a})`,BR=[255,255,255],ESC=[4,12,44];
/* as ondulações: comprimento (em partes da largura), altura, sentido e fase. A conta da velocidade é a da água funda: raiz de g vezes k */
const ONDAS=[[1.35,1,1,0],[.74,.62,-1,1.7],[.43,.36,1,4.1],[.26,.2,-1,2.6]];
function novo(q){
  const c=document.createElement("canvas");c.className="ck-agua";c.setAttribute("aria-hidden","true");q.prepend(c);q.classList.add("agua");
  const s={q,c,x:c.getContext("2d"),w:0,h:0,n:0,y:[],v:[],nivel:0,vn:0,alvo:0,cam:[],passa:false,alheio:false,t:Math.random()*50,rajada:0,bolhas:[],visto:true,jorro:0,sujo:true};
  s.ob=new MutationObserver(()=>{if(!q.classList.contains("agua"))q.classList.add("agua");s.sujo=true;if(calmo.matches)para(s);else liga();});
  s.ob.observe(q,{attributes:true,attributeFilter:["class","style"],childList:true,subtree:true});
  if(window.IntersectionObserver){s.io=new IntersectionObserver(l=>{s.visto=l[l.length-1].isIntersecting;if(s.visto)liga();});s.io.observe(q);}
  if(window.ResizeObserver){s.rz=new ResizeObserver(()=>{if(calmo.matches)para(s);});s.rz.observe(q);}
  q.addEventListener("pointermove",e=>{const r=q.getBoundingClientRect(),y=(e.clientY-r.top)/r.height;if(!calmo.matches&&s.nivel>.02&&y>1-s.nivel-.25)toca(s,(e.clientX-r.left)/r.width,Math.max(-5,Math.min(5,(e.movementX||0)*.9)),.07);},{passive:true});
  T.set(q,s);return s;
}
/* quem pede menos movimento vê a água já assentada */
function para(s){le(s);s.nivel=s.alvo;s.vn=0;s.jorro=0;s.bolhas=[];s.y.fill(0);s.v.fill(0);if(s.n)pinta(s);}
/* um empurrão na superfície: onde (0 a 1), força e largura */
function toca(s,onde,forca,larg){for(let i=0;i<s.n;i++){const d=(i/(s.n-1)-onde)/larg;s.v[i]+=forca*12*Math.exp(-d*d);}}
function le(s){
  s.sujo=false;const l=s.q.querySelector(".ck-l"),w=s.q.clientWidth,h=s.q.clientHeight;if(!l||!w||!h)return;
  const vz=s.q.classList.contains("vazio"),a=vz?0:Math.min(.965,(parseFloat(l.style.height)||0)/100);
  if(w!==s.w||h!==s.h){const d=Math.min(2,window.devicePixelRatio||1);s.w=w;s.h=h;s.c.width=Math.round(w*d);s.c.height=Math.round(h*d);s.x.setTransform(d,0,0,d,0,0);s.n=Math.max(16,Math.round(w/3.5));s.y=new Array(s.n).fill(0);s.v=new Array(s.n).fill(0);}
  const d=a-s.alvo;if(Math.abs(d)>.002&&!calmo.matches){const f=Math.max(-1,Math.min(1,d*3)),la=Math.random()<.5?1:-1;for(let i=0;i<s.n;i++)s.v[i]+=Math.cos(Math.PI*i/(s.n-1))*la*f*34;if(d>.02)s.jorro=Math.min(.9,.35+d*.7);}
  s.alvo=a;s.passa=s.q.classList.contains("passa");s.alheio=s.q.classList.contains("alheio");
  const is=[...l.querySelectorAll("i")],cam=is.map(i=>({p:+i.style.flexGrow||1,x:i.classList.contains("corx"),c:rgb(getComputedStyle(i).getPropertyValue("--c"))})),so=cam.reduce((x,y)=>x+y.p,0)||1;cam.forEach(y=>{y.p/=so;});
  if(cam.length)s.cam=cam;                                                                 /* ao esvaziar, a cor de antes desce junto com a água */
}
function anda(s,dt){
  s.t+=dt;const k=70*(s.alvo-s.nivel)-10.5*s.vn;s.vn+=k*dt;s.nivel=Math.max(0,s.nivel+s.vn*dt);s.jorro=Math.max(0,s.jorro-dt);
  const n=s.n,dx=s.w/(n-1),c2=(155/dx)**2,fre=Math.exp(-(s.passa?.75:1.25)*dt),y=s.y,v=s.v;
  for(let i=0;i<n;i++){const e=y[i?i-1:1],d=y[i<n-1?i+1:n-2];v[i]+=(c2*(e+d-2*y[i])-5*y[i])*dt;}
  for(let i=0;i<n;i++)v[i]*=fre;
  let m=0;for(let i=0;i<n;i++){y[i]+=v[i]*dt;m+=y[i];}m/=n;const lim=Math.min(13,s.h*.1);for(let i=0;i<n;i++){y[i]-=m;if(y[i]>lim||y[i]<-lim){y[i]=Math.sign(y[i])*lim;v[i]*=.5;}}
  if(s.jorro>0)toca(s,.5+Math.sin(s.t*9)*.02,-(1.6+Math.random()*2.4)*dt*34,.05);
  if((s.rajada-=dt)<0){s.rajada=.5+Math.random()*1.5;toca(s,Math.random(),(Math.random()-.5)*(s.passa?5:2.6),.08+Math.random()*.16);}
  const alt=s.nivel*s.h,lot=alt<22?0:Math.round(s.w/26)+(s.jorro>0?6:0);
  if(s.bolhas.length<lot&&Math.random()<dt*(s.jorro>0?26:1.7))s.bolhas.push({x:s.jorro>0?.5+(Math.random()-.5)*.3:.08+Math.random()*.84,y:s.jorro>0?alt*(.45+Math.random()*.4):2,r:.7+Math.random()*Math.random()*2.1,f:Math.random()*6.3});
  s.bolhas=s.bolhas.filter(b=>{b.y+=(11+b.r*13)*dt;b.x+=Math.sin(s.t*3.1+b.f)*.05*dt;if(b.y<alt-2)return true;if(b.r>1.3)toca(s,b.x,-.45,.035);return false;});
}
/* a altura da água na frente e no fundo do tanque: a parede puxa a água um pouco para cima, como no vidro */
function beira(s,fundo){
  const n=s.n,h=s.h,base=h-s.nivel*h,f=Math.min(1,s.nivel*h/20)*Math.min(4.2,1.5+s.w/90)*(s.passa?1.5:1)*.62*Math.min(1,.45+h/300),o=[];
  for(let i=0;i<n;i++){const u=i/(n-1),x=u*s.w;let z=0;
    for(const [l,a,d,p] of ONDAS){const k=2*Math.PI/(l*Math.max(90,s.w));z+=a*Math.sin(k*x-d*Math.sqrt(G*k)*s.t+p+(fundo?1.15:0));}
    const j=fundo?Math.min(n-1,Math.max(0,i+(i<n/2?2:-2))):i,men=1.9*(Math.exp(-x/4.5)+Math.exp(-(s.w-x)/4.5));
    o.push(base+z*f*(fundo?.72:1)-s.y[j]*(fundo?.7:1)-men-(fundo?Math.min(8.5,3+s.w*.027,2.5+h*.05)*Math.min(1,s.nivel*h/14):0));}
  return o;
}
const traco=(g,s,o,vira)=>{const n=s.n,X=i=>i/(n-1)*s.w;if(vira){for(let i=n-1;i>0;i--)g.quadraticCurveTo(X(i),o[i],(X(i)+X(i-1))/2,(o[i]+o[i-1])/2);g.lineTo(0,o[0]);}
  else{for(let i=0;i<n-1;i++)g.quadraticCurveTo(X(i),o[i],(X(i)+X(i+1))/2,(o[i]+o[i+1])/2);g.lineTo(s.w,o[n-1]);}};
function pinta(s){
  const g=s.x,w=s.w,h=s.h,n=s.n;g.clearRect(0,0,w,h);if(s.nivel*h<.8||!s.cam.length)return;
  const F=beira(s,false),B=beira(s,true),alt=s.nivel*h,topo=h-alt;
  const OU=s.passa?[[255,196,186],[226,86,70],[255,236,232]]:s.alheio?[[206,222,246],[134,166,214],[244,248,255]]:[[255,240,120],[240,182,0],[255,251,214]];
  /* 1. o plano da água, visto um pouco de cima: o fundo é mais claro e a frente mais funda */
  let p=g.createLinearGradient(0,topo-9,0,topo+4);p.addColorStop(0,cor(OU[0],.96));p.addColorStop(.55,cor(mix(OU[0],OU[1],.55),.97));p.addColorStop(1,cor(OU[1]));
  g.beginPath();g.moveTo(0,B[0]);traco(g,s,B);traco(g,s,F.slice(),true);g.closePath();g.fillStyle=p;g.fill();
  g.save();g.clip();                                                                       /* os reflexos correm dentro do plano */
  for(let i=1;i<n-1;i++){const inc=(F[i+1]-F[i-1])*.5+(B[i+1]-B[i-1])*.5,br=Math.max(0,1-Math.abs(inc+.55)*1.9);if(br<.05)continue;const X=i/(n-1)*w,Y=(F[i]+B[i])/2+Math.sin(s.t*2.1+i*.9)*1.1;g.fillStyle=cor(BR,br*.62);g.beginPath();g.ellipse(X,Y,w/(n-1)*1.25,.85,0,0,7);g.fill();}
  g.restore();g.beginPath();g.moveTo(0,B[0]);traco(g,s,B);g.strokeStyle=cor(OU[2],.5);g.lineWidth=.9;g.stroke();
  /* 2. o corpo: uma camada para cada forma de envio, com a divisa que também se mexe */
  const corpo=()=>{g.beginPath();g.moveTo(0,F[0]);traco(g,s,F);g.lineTo(w,h);g.lineTo(0,h);g.closePath();};
  g.save();corpo();g.clip();let de=h;
  s.cam.forEach((m,i)=>{const ul=i===s.cam.length-1,at=ul?topo-16:de-alt*m.p,on=x=>ul?at:at+(Math.sin(x/w*7+s.t*1.05+i*2)*1.1+Math.sin(x/w*13-s.t*1.5+i)*.6)*Math.min(1,alt*m.p/14)-(s.y[Math.round(x/w*(n-1))]||0)*.22;
    g.beginPath();g.moveTo(0,de+3);g.lineTo(0,on(0));for(let x=4;x<w;x+=4)g.lineTo(x,on(x));g.lineTo(w,on(w));g.lineTo(w,de+3);g.closePath();
    if(m.x){g.fillStyle="rgba(128,160,212,.34)";g.fill();g.save();g.clip();g.strokeStyle="rgba(196,214,244,.34)";g.lineWidth=3.4;const vai=(s.t*3)%12;for(let x=-h-12;x<w+12;x+=12){g.beginPath();g.moveTo(x+vai,de+4);g.lineTo(x+vai+(de-at)+8,at-4);g.stroke();}g.restore();}
    else{const q=g.createLinearGradient(0,Math.max(topo,at),0,de);q.addColorStop(0,cor(mix(m.c,BR,.2),.95));q.addColorStop(.35,cor(m.c,.97));q.addColorStop(1,cor(mix(m.c,ESC,.3)));g.fillStyle=q;g.fill();}
    if(!ul){g.beginPath();g.moveTo(0,on(0));for(let x=4;x<=w;x+=4)g.lineTo(x,on(x));g.strokeStyle="rgba(255,255,255,.55)";g.lineWidth=1.3;g.stroke();}
    de=at;});
  /* 3. a luz que entra pela superfície: o dourado que se espalha, os fachos que dançam e a sombra das paredes */
  const fd=Math.min(30,alt*.6);p=g.createLinearGradient(0,topo-4,0,topo+fd);p.addColorStop(0,cor(OU[1],.62));p.addColorStop(.35,cor(OU[1],.2));p.addColorStop(1,cor(OU[1],0));g.fillStyle=p;g.fillRect(0,topo-16,w,fd+16);
  if(alt>26){g.globalCompositeOperation="lighter";for(let i=0;i<4;i++){const X=w*(.12+.25*i)+Math.sin(s.t*.55+i*1.9)*w*.09,L=w*(.05+.03*Math.sin(s.t*.8+i*2.3)),des=alt*.34,a=.075+.045*Math.sin(s.t*1.15+i*1.4);p=g.createLinearGradient(0,topo,0,topo+alt*.9);p.addColorStop(0,cor([255,250,220],Math.max(0,a)));p.addColorStop(1,"rgba(255,250,220,0)");g.fillStyle=p;g.beginPath();g.moveTo(X-L,topo-10);g.lineTo(X+L,topo-10);g.lineTo(X+L*2.1-des*.5,h);g.lineTo(X-L*1.6-des*.5,h);g.closePath();g.fill();}g.globalCompositeOperation="source-over";}
  p=g.createLinearGradient(0,0,w,0);p.addColorStop(0,"rgba(4,12,44,.26)");p.addColorStop(.16,"rgba(4,12,44,0)");p.addColorStop(.8,"rgba(4,12,44,0)");p.addColorStop(1,"rgba(4,12,44,.3)");g.fillStyle=p;g.fillRect(0,topo-16,w,alt+16);
  for(const b of s.bolhas){const X=b.x*w,Y=h-b.y;g.beginPath();g.arc(X,Y,b.r,0,7);g.fillStyle="rgba(255,255,255,.16)";g.fill();g.strokeStyle="rgba(255,255,255,.5)";g.lineWidth=.6;g.stroke();g.beginPath();g.arc(X-b.r*.32,Y-b.r*.36,b.r*.28,0,7);g.fillStyle="rgba(255,255,255,.85)";g.fill();}
  g.restore();
  /* 4. a beira da frente: o fio de luz engrossa na crista e some no vale */
  const crista=o=>Math.max(0,Math.min(1,.5+(topo-o)*.14));p=g.createLinearGradient(0,0,w,0);for(let i=0;i<=12;i++)p.addColorStop(i/12,cor(OU[2],.4+crista(F[Math.round(i/12*(n-1))])*.58));
  g.beginPath();g.moveTo(0,F[0]-.4);traco(g,s,F.map(o=>o-.4-crista(o)*.5));traco(g,s,F.map(o=>o+.5+crista(o)*.9),true);g.closePath();g.fillStyle=p;g.fill();
  /* 5. o fio que derrama enquanto o valor sobe */
  if(s.jorro>0&&topo>14){const a=Math.min(1,s.jorro*3.2),X=w*.5,l=y=>2.5-1.1*y/topo+Math.sin(y*.16-s.t*19)*.5,c=s.cam[s.cam.length-1];p=g.createLinearGradient(X-3,0,X+3,0);const b=c.x?[150,180,226]:c.c;p.addColorStop(0,cor(mix(b,ESC,.15),.85*a));p.addColorStop(.4,cor(mix(b,BR,.6),.95*a));p.addColorStop(1,cor(b,.85*a));
    const fim=F[Math.round(n/2)]-2;g.beginPath();g.moveTo(X-l(0),0);for(let y=0;y<=fim;y+=4)g.lineTo(X-l(y)+Math.sin(y*.05-s.t*6)*.6,y);for(let y=fim;y>=0;y-=4)g.lineTo(X+l(y)+Math.sin(y*.05-s.t*6)*.6,y);g.closePath();g.fillStyle=p;g.fill();
    g.strokeStyle=cor(OU[2],.7*a);g.lineWidth=1;g.beginPath();g.ellipse(X,fim+1,6+Math.sin(s.t*16)*2,1.8,0,0,7);g.stroke();}
}
function quadro(ms){
  rodando=0;if(calmo.matches){antes=0;T.forEach(para);return;}const dt=Math.min(.05,(ms-(antes||ms))/1000);antes=ms;let vivo=false;
  T.forEach((s,q)=>{if(!q.isConnected){s.ob.disconnect();if(s.io)s.io.disconnect();if(s.rz)s.rz.disconnect();T.delete(q);return;}if(!s.visto)return;if(s.sujo||s.w!==q.clientWidth||s.h!==q.clientHeight)le(s);if(!s.n||s.alvo===0&&s.nivel<.004){s.nivel=0;s.vn=0;s.bolhas=[];if(s.n)pinta(s);return;}vivo=true;for(let r=dt;r>1e-4;r-=PASSO)anda(s,Math.min(PASSO,r));pinta(s);});
  if(vivo&&!document.hidden)rodando=requestAnimationFrame(quadro);else antes=0;
}
function liga(){if(!rodando&&!calmo.matches&&!document.hidden){antes=0;rodando=requestAnimationFrame(quadro);}}
/* chamada pela calculadora depois de desenhar: põe a água nos tanques novos e acorda o movimento */
function olha(raiz){(raiz||document).querySelectorAll(".ck-q").forEach(q=>{const s=T.get(q)||novo(q);if(calmo.matches)para(s);});liga();}
document.addEventListener("visibilitychange",liga);if(calmo.addEventListener)calmo.addEventListener("change",()=>{if(calmo.matches)T.forEach(para);else liga();});
window.FarolAgua={olha,estado:q=>T.get(q)};
})();
