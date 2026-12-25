/* O FAROL À NOITE (titular, 25/12/2026, R82: «desenhe melhor o farol e faça um estilo com movimento e mais detalhado […] personalidade
   própria e design inovador. Use perfil de noite»). O Farol de Alexandria em facetas, como o pássaro da logomarca, no meio do mar: cada
   data da agenda é um barco, e a distância até a ilha é o tempo que falta. A luz gira e, quando a pessoa escolhe uma data, para no barco dela.
   É desenho em canvas comum, com perspectiva calculada aqui: abre em qualquer computador, sem placa de vídeo e sem programa de fora.
   A cena só anima quando está à vista; quem pede menos movimento no sistema recebe o quadro parado. */
(function(G){
"use strict";
/* ---------- O PÁSSARO NO ALTO DO FAROL (titular, 25/12/2026, 9h10, R84: «deve ter o mesmo movimento do ícone superior central, sem o icone e letras. Ao
   mover o mouse ele vai virar para onde está o cursor»). É o mesmo pássaro da logomarca, com as mesmas peças de amc-menu.js (AMCVivo.Bird): respira, canta,
   ajeita a asa, dá o pulinho e às vezes voa em volta do farol. O que muda: ele olha para o cursor em qualquer ponto da página, com o corpo e com a cabeça ---------- */
G.FarolAve=function(raiz){
  const V=G.AMCVivo,A=G.AMCMenu;if(!V||!V.Bird||!G.AMC_BIRD)return null;
  const cx=document.createElement("div");cx.className="fg-ave";raiz.appendChild(cx);const b=new V.Bird(cx,60);b.rest=1;
  let X=0,Y=0,ang=0,alvo=0,mx=null,my=0,ult=Date.now(),anda=0;const lim=(v,a,c)=>v<a?a:v>c?c:v,fora=()=>raiz.hidden||document.hidden||!cx.isConnected;
  function olha(){if(mx==null||raiz.hidden)return;const r=raiz.getBoundingClientRect(),dx=mx-r.left-X,dy=my-r.top-(Y-b.h*.6);
    if(!b.flying&&Math.abs(dx)>b.w*.16){const f=dx<0?-1:1;if(f!==b.face){b.face=f;b.apply(b);if(!A.reduced()){b.ruffle();b.anim("hop",560);}}}
    alvo=lim(Math.atan2(dy,Math.max(Math.abs(dx),b.w))*180/Math.PI*.42,-17,24)*b.face;if(A.reduced()&&!b.flying){b.ob=ang=alvo;b.apply(b);}else if(!anda){anda=1;requestAnimationFrame(vira);}}
  /* o corpo acompanha a altura do cursor aos poucos */
  function vira(){const d=alvo-ang;ang+=d*.14;if(Math.abs(d)<.15){ang=alvo;anda=0;}b.ob=b.flying?0:ang;if(!b.flying)b.apply(b);if(anda&&!fora())requestAnimationFrame(vira);else anda=0;}
  G.addEventListener("pointermove",e=>{mx=e.clientX;my=e.clientY;olha();},{passive:true});G.addEventListener("scroll",olha,{passive:true});
  setInterval(async()=>{if(fora()||b.flying||A.reduced()){ult=Date.now();return;}const r=Math.random();
    if(Date.now()-ult>9000&&r<.35){ult=Date.now();b.chirp();b.ob=0;const R=Math.min(190,Math.max(90,b.w*2.6)),x=X,y=Y;
      await b.path(t=>[x+(X-x)*t+R*Math.sin(2*Math.PI*t),y+(Y-y)*t-46*Math.sin(Math.PI*t)-22*Math.sin(4*Math.PI*t)],3000);b.s=1;b.flapOn(false);b.at(X,Y);olha();return;}
    if(r<.4)b.chirp();else if(r<.7)b.ruffle();else b.anim("hop",600);},3800);
  return {ave:b,olha,pousa:(x,y,w)=>{if(Math.abs(w-b.w)>.6)b.size(w);X=x;Y=y+b.h*.05;if(!b.flying){b.s=1;b.at(X,Y);}}};};

const R=Math.random,sen=Math.sin,cos=Math.cos,PI=Math.PI,lim=(v,a,b)=>v<a?a:v>b?b:v,mis=(a,b,t)=>a+(b-a)*t;
const cor=(c,a)=>a==null?`rgb(${c[0]|0},${c[1]|0},${c[2]|0})`:`rgba(${c[0]|0},${c[1]|0},${c[2]|0},${a})`,mix=(a,b,t)=>[mis(a[0],b[0],t),mis(a[1],b[1],t),mis(a[2],b[2],t)],hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
/* sorteio com semente: a cena nasce igual todas as vezes */
const semente=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};
const PEDRA=[214,222,244],AREIA=[238,220,184],ROCHA=[92,108,150],LUZ=[255,232,136],FOGO=[255,176,64],LUA=[.62,.42,.66],DIAS=[0,3,7,15,30,60,90,120];
const onda=(x,z,t)=>.085*sen(.8*x+.5*z+1.05*t)+.06*sen(-.55*x+1.15*z+1.3*t)+.035*sen(1.9*x-.8*z+1.9*t);

/* ---------- as peças: cada face é uma lista de pontos com a cor já iluminada pela lua e pelas tochas ---------- */
function peca(L,tochas){
  const face=(p,c,x)=>{const a=p[0],b=p[1],d=p[p.length-1],u=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],v=[d[0]-a[0],d[1]-a[1],d[2]-a[2]],n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],m=Math.hypot(...n)||1;n[0]/=m;n[1]/=m;n[2]/=m;
    const q=p.reduce((s,y)=>[s[0]+y[0]/p.length,s[1]+y[1]/p.length,s[2]+y[2]/p.length],[0,0,0]),l=.16+.74*Math.max(0,n[0]*LUA[0]+n[1]*LUA[1]+n[2]*LUA[2])+.07*Math.max(0,-n[0])+.05*Math.max(0,n[1]);let o=[c[0]*l*.68,c[1]*l*.84,c[2]*l*1.12];
    for(const [tx,ty,tz,f,r] of tochas){const dx=tx-q[0],dy=ty-q[1],dz=tz-q[2],D=Math.hypot(dx,dy,dz)||.01,k=f*Math.max(0,(n[0]*dx+n[1]*dy+n[2]*dz)/D*.75+.25)/(1+(D/r)*(D/r)*2.2);o=[o[0]+c[0]*k,o[1]+c[1]*k*.66,o[2]+c[2]*k*.26];}
    L.push({p,n,q,c:o.map(v=>lim(v,0,255)),...(x||{})});};
  const anel=(n,r,y,g)=>Array.from({length:n},(_,i)=>{const a=g+i/n*2*PI;return [r*cos(a),y,r*sen(a)];});
  /* tronco de n lados, em fiadas de pedra com um leve desencontro de tom */
  const tronco=(n,r0,r1,y0,y1,g,c,fi,col,sorte,var_)=>{for(let j=0;j<fi;j++){const a=mis(y0,y1,j/fi),b=mis(y0,y1,(j+1)/fi),A=anel(n,mis(r0,r1,j/fi),a,g),B=anel(n,mis(r0,r1,(j+1)/fi),b,g);
      for(let i=0;i<n;i++){const k=(i+1)%n;for(let s=0;s<col;s++){const d=(j%2)/col*.5,t0=lim(s/col+(s?d:0),0,1),t1=s===col-1?1:lim((s+1)/col+d,0,1),m=(P,Q,t)=>[mis(P[0],Q[0],t),P[1],mis(P[2],Q[2],t)],v=1+(sorte()-.5)*(var_==null?.16:var_);
        face([m(A[k],A[i],t0),m(A[k],A[i],t1),m(B[k],B[i],t1),m(B[k],B[i],t0)].reverse(),c.map(x=>x*v));}}}};
  const tampa=(n,r,y,g,c)=>face(anel(n,r,y,g).reverse(),c);
  return {face,anel,tronco,tampa};}

/* ---------- a ilha, a ponte, a cidade e a torre ---------- */
function constroi(){
  const s=semente(1231),ILHA=[],FUNDO=[],TORRE=[],JAN=[],PAL=[];const g=PI*.17;
  const TO=[[0,7.55,0,.62,1.25],[1.25,3.95,1.0,.5,.9],[-1.1,3.95,1.15,.45,.9],[.3,1.05,2.0,.75,.9],[-.9,6.05,.7,.35,.6],[.8,6.05,.6,.35,.6]];
  /* a rocha */
  {const {face}=peca(ILHA,TO),n=26,a=Array.from({length:n},(_,i)=>{const t=i/n*2*PI,r=3.05+.42*sen(3*t+1)+.5*(s()-.5);return [t,r];}),pt=(i,k,y)=>{const [t,r]=a[(i+n)%n];return [r*k*1.12*cos(t),y,r*k*.92*sen(t)];};
    const y1=a.map(()=>.16+.34*s()),y2=a.map(()=>.42+.14*s());
    for(let i=0;i<n;i++){const j=(i+1)%n,v=.86+.3*s(),c=ROCHA.map(x=>x*v),c2=mix(ROCHA,AREIA,.35).map(x=>x*v);
      face([pt(i,1.06,-.25),pt(i,.9,y1[i]),pt(j,1.06,-.25)],c);face([pt(j,1.06,-.25),pt(i,.9,y1[i]),pt(j,.9,y1[j])],c.map(x=>x*.9));
      face([pt(i,.9,y1[i]),pt(i,.76,y2[i]),pt(j,.9,y1[j])],c2);face([pt(j,.9,y1[j]),pt(i,.76,y2[i]),pt(j,.76,y2[j])],c2.map(x=>x*.93));
      face([pt(i,.76,y2[i]),[0,.55,0],pt(j,.76,y2[j])],mix(ROCHA,AREIA,.45));}}
  /* a ponte de arcos que vem da cidade, a mesma da imagem do Eldorado */
  const PONTE=[];{const {face}=peca(PONTE,TO),z=.5,y=.92,c=mix(PEDRA,AREIA,.3).map(v=>v*.92);
    for(let i=0;i<9;i++){const x1=-2.05-i*1.55,x0=x1-1.55,r=.56,m=(x0+x1)/2,N=7,arco=Array.from({length:N+1},(_,k)=>{const a=PI-k/N*PI;return [m+r*cos(a),.08+.62*sen(a),z];});
      for(let k=0;k<N;k++){const A=arco[k],B=arco[k+1];face([[A[0],y,z],[B[0],y,z],B,A].reverse(),c.map(v=>v*(.95+.1*s())));}
      face([[x0,y,z],[m-r,y,z],[m-r,-.2,z],[x0,-.2,z]].reverse(),c);face([[m+r,y,z],[x1,y,z],[x1,-.2,z],[m+r,-.2,z]].reverse(),c.map(v=>v*.94));
      face([[x0-.02,y+.13,z+.05],[x1+.02,y+.13,z+.05],[x1+.02,y,z+.05],[x0-.02,y,z+.05]].reverse(),c.map(v=>v*1.12));PONTE.push({luz:[x0,y+.32,z],o:.55});}}
  /* a cidade ao fundo, à esquerda, e a serra do outro lado */
  {const {face}=peca(FUNDO,[]);{const n=16;for(let i=0;i<n;i++){const X=k=>-31+k*(26.6/n),z=k=>-7.4+.5*sen(k*1.7),y=.07;face([[X(i),y,z(i)],[X(i+1),y,z(i+1)],[X(i+1),y,-16],[X(i),y,-16]],[96,104,128].map(v=>v*(.9+.2*s())));face([[X(i),-.05,z(i)+.12],[X(i+1),-.05,z(i+1)+.12],[X(i+1),y,z(i+1)],[X(i),y,z(i)]],[84,92,120]);}}for(let i=0;i<30;i++){const x=-27+i*.8+s()*.3,z=-8-s()*6,w=.55+s()*.75,h=.28+s()*.62,c=[212,196,190].map(v=>v*(.6+.4*s()));if(x>-4.6)continue;const tm=s();
      face([[x,0,z],[x+w,0,z],[x+w,h,z],[x,h,z]],c);face([[x+w,0,z],[x+w,0,z-.6],[x+w,h,z-.6],[x+w,h,z]],c);
      if(tm<.5){face([[x-.07,h,z+.02],[x+w+.07,h,z+.02],[x+w/2,h+.26,z+.02]],c.map(v=>v*1.2));const m=4+(w*3|0);for(let k=0;k<m;k++){const X=x+.05+k*(w-.14)/(m-1);face([[X,0,z+.03],[X+.045,0,z+.03],[X+.045,h,z+.03],[X,h,z+.03]],c.map(v=>v*1.55));}}
      else if(tm<.66){for(let k=0;k<6;k++){const a0=PI*k/6,a1=PI*(k+1)/6,m=x+w/2,r=w*.36;face([[m,h,z],[m-r*cos(a1),h+r*sen(a1),z],[m-r*cos(a0),h+r*sen(a0),z]].reverse(),[208,176,104].map(v=>v*(.6+.09*k)));}}
      const nj=1+(s()*3|0);for(let k=0;k<nj;k++)FUNDO.push({luz:[x+w*(.15+.7*s()),h*(.25+.5*s()),z+.04],o:.3+.45*s(),r:.05});}}
  /* a torre: base murada, três andares (quadrado, oito lados, redondo), a lanterna e o pássaro */
  const {face,anel,tronco,tampa}=peca(TORRE,TO),mold=(n,r,y,h,gi,c)=>{tronco(n,r*.93,r,y,y+h*.45,gi,c,1,1,s,.04);tronco(n,r,r,y+h*.45,y+h,gi,c.map(v=>v*1.1),1,1,s,.04);tampa(n,r,y+h,gi,c);};
  const q=g+PI/4;tronco(4,2.08,2.02,.3,1.02,q,AREIA,3,8,s);tampa(4,2.02,1.02,q,AREIA);mold(4,2.12,1.02,.12,q,PEDRA);
  /* ameias da mureta */
  {const A=anel(4,2.08,1.14,q);for(let i=0;i<4;i++)for(let k=0;k<9;k+=1){const B=A[(i+1)%4],P=A[i],t0=(k+.18)/9,t1=(k+.82)/9,m=t=>[mis(P[0],B[0],t),mis(P[2],B[2],t)],[a,b]=m(t0),[c,d]=m(t1),F_=[[c,1.14,d],[a,1.14,b],[a,1.27,b],[c,1.27,d]];face(F_.slice().reverse(),PEDRA);face(F_,PEDRA.map(v=>v*.8));}}
  tronco(4,1.36,1.12,1.02,3.7,q,mix(PEDRA,AREIA,.4),13,5,s);mold(4,1.3,3.7,.2,q,PEDRA);
  /* os quatro tritões nos cantos do primeiro terraço */
  anel(4,1.14,3.9,q).forEach(([x,y,z])=>{const k=.09;for(let i=0;i<4;i++){const a=i*PI/2,b=a+PI/2;face([[x+k*cos(b),y,z+k*sen(b)],[x+k*cos(a),y,z+k*sen(a)],[x,y+.42,z]].reverse(),[232,196,96]);}});
  const o=g+PI/8;tronco(8,.8,.68,3.9,5.75,o,mix(PEDRA,AREIA,.25),9,2,s);mold(8,.8,5.75,.17,o,PEDRA);
  tronco(14,.48,.43,5.92,6.85,0,mix(PEDRA,AREIA,.15),5,1,s,.1);mold(14,.56,6.85,.13,0,PEDRA);
  /* as janelas: em fila nos andares, umas acesas */
  const janela=(P,B,t,y,w,h,on,arco)=>{const l=Math.hypot(B[0]-P[0],B[2]-P[2]),ux=(B[0]-P[0])/l,uz=(B[2]-P[2])/l,nx=uz,nz=-ux,x=mis(P[0],B[0],t)-nx*-.012,z=mis(P[2],B[2],t)-nz*-.012;JAN.push({x,y,z,ux,uz,n:[nx,0,nz],w,h,on,arco,f:s()*9});};
  for(let j=0;j<5;j++){const y=1.55+j*.45,A=anel(4,mis(1.36,1.12,(y-1.02)/2.68),y,q);for(let i=0;i<4;i++)for(const t of [.25,.5,.75])janela(A[i],A[(i+1)%4],t,y,.1,.2,s()<.62);}
  {const A=anel(4,2.08,.45,q);for(let i=0;i<4;i++){janela(A[i],A[(i+1)%4],.5,.47,.34,.46,true,1);}}
  for(let j=0;j<3;j++){const y=4.3+j*.5,A=anel(8,mis(.8,.68,(y-3.9)/1.85),y,o);for(let i=0;i<8;i++)janela(A[i],A[(i+1)%8],.5,y,.1,.24,(i+j)%3!==0);}
  {const A=anel(14,.46,6.2,0);for(let i=0;i<14;i+=2)janela(A[i],A[(i+1)%14],.5,6.2,.07,.26,true);}
  /* as tamareiras */
  for(const [x,z,h] of [[-2.3,1.35,1.15],[-1.95,1.75,.85],[2.35,.95,1.05],[2.1,1.55,.75],[2.75,.2,.9]])PAL.push({x,z,h,f:s()*6});
  /* as casas do porto, ao pé da muralha */
  const CASA=[];{const {face:f2}=peca(CASA,[[.3,.9,2.9,.9,.9],[-1.6,.8,2.5,.6,.7]]);for(const [x,z,w,h] of [[-1.75,2.0,.5,.36],[-1.15,2.25,.42,.3],[1.05,2.2,.46,.32],[1.6,1.8,.5,.4]]){const y=.42,d=.36,c=[226,214,196],t=[196,104,60];
      f2([[x,y,z],[x+w,y,z],[x+w,y+h,z],[x,y+h,z]],c);f2([[x+w,y,z],[x+w,y,z-d],[x+w,y+h,z-d],[x+w,y+h,z]],c);f2([[x-.05,y+h,z+.05],[x+w+.05,y+h,z+.05],[x+w/2,y+h+.24,z-d/2]],t);f2([[x+w+.05,y+h,z+.05],[x+w+.05,y+h,z-d],[x+w/2,y+h+.24,z-d/2]],t);CASA.push({luz:[x+w*.5,y+h*.45,z+.02],o:.95,r:.055});}}
  const CUP=[];{const k=peca(CUP,[[0,7.5,0,.16,.6]]),D=[[.5,7.9],[.54,8.0],[.49,8.12],[.37,8.28],[.2,8.4],[.06,8.47]],K=[PEDRA,PEDRA,[86,128,206],[74,112,190],[110,160,226]];for(let j=0;j<5;j++)k.tronco(12,D[j][0],D[j+1][0],D[j][1],D[j+1][1],j%2*PI/12,K[j],1,1,s,.22);}
  return {ILHA,PONTE,FUNDO,TORRE,JAN,PAL,CASA,CUP,anel};}

G.FarolCena=function(cv,op){
  op=op||{};const c=cv.getContext("2d"),M=constroi(),par=op.parado||!!(G.matchMedia&&G.matchMedia("(prefers-reduced-motion:reduce)").matches),s=semente(77);
  let W=0,H=0,HC=0,u=1,hy=0,cxs=0,X0=0,f=1,Lx=0,ALTO=0;const CZ=15,CY=4;let dpr=Math.min(op.dpr||G.devicePixelRatio||1,1.75);
  let mx=0,mxA=0,t0=0,T=0,ult=0,anda=0,rafa=0,B=[],alvo=null,sobre=null,fi=.5,fiV=0,tau=.4,vis=true,ceu=null;
  const P=(x,y,z)=>{const k=f/(CZ-z);return [cxs+(x-X0)*k,hy-(y-CY)*k,k];};
  const EST=Array.from({length:430},()=>({x:s(),y:Math.pow(s(),1.25),r:.35+s()*s()*1.35,f:s()*7,v:.5+s()*1.6,c:s()<.14?[255,236,170]:s()<.3?[160,205,255]:[235,242,255]}));
  const VIA=Array.from({length:520},()=>{const t=s(),d=(s()+s()+s()-1.5)*.17;return {x:t,y:.62-t*.62+d,o:.05+.22*s()*(1-Math.abs(d)*4)};});
  function mede(w,h,pe,alto){W=w;H=h;HC=h-(pe||0);mede.alto=alto||0;const base=HC*.855;cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr);const estreita=w<900;u=Math.max(24,Math.min((base-Math.max(mede.alto,HC*.1))/(op.ave?9.36:8.95),w*.05));f=u*CZ;hy=base-u*CY;Lx=w*(estreita?.25:.235);cxs=w/2;X0=(cxs-Lx)/u;ALTO=P(0,8.6,0)[1];
    /* o céu e a lua são pintados uma vez só */
    ceu=op.tela?op.tela(cv.width,cv.height):Object.assign(document.createElement("canvas"),{width:cv.width,height:cv.height});const g=ceu.getContext("2d");g.scale(dpr,dpr);const S=g.createLinearGradient(0,0,0,hy+4);[[0,"#040818"],[.3,"#070F33"],[.62,"#0E2160"],[.86,"#1D4593"],[1,"#4A7CC4"]].forEach(([p,k])=>S.addColorStop(p,k));g.fillStyle=S;g.fillRect(0,0,W,H);
    const V=(x,y,r,k,a)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,cor(k,a));q.addColorStop(.5,cor(k,a*.35));q.addColorStop(1,cor(k,0));g.fillStyle=q;g.fillRect(x-r,y-r,2*r,2*r);};
    V(W*.5,hy*.42,W*.36,[92,110,220],.16);V(W*.2,hy*.8,W*.3,[70,150,220],.14);V(W*.95,hy,W*.35,[133,193,234],.2);
    for(const p of VIA){g.fillStyle=`rgba(200,218,255,${p.o})`;g.fillRect(p.x*W,p.y*hy*1.02,1.1,1.1);}
    /* a lua fica fora da barra de botões: ao lado dela na tela larga, nascendo no mar na estreita */
    const lr=Math.min(38,HC*.055),lx=W*(W>1750||W<900?.845:.945),ly=W>=900&&W<1250?hy-lr*1.7:Math.max(HC*.27,mede.alto+46);V(lx,ly,lr*7,[190,215,255],.3);V(lx,ly,lr*2.4,[225,236,255],.42);g.save();g.beginPath();g.arc(lx,ly,lr,0,2*PI);g.clip();
    const sl=semente(9),N=9,pt=Array.from({length:N*N},(_,i)=>[lx-lr*1.3+(i%N+(sl()-.5)*.7)*lr*2.6/(N-1),ly-lr*1.3+((i/N|0)+(sl()-.5)*.7)*lr*2.6/(N-1)]);for(let j=0;j<N-1;j++)for(let i=0;i<N-1;i++){const a=pt[j*N+i],b=pt[j*N+i+1],d=pt[j*N+N+i],e=pt[j*N+N+i+1];for(const q of [[a,b,d],[b,e,d]]){const x=(q[0][0]+q[1][0]+q[2][0])/3-lx,y=(q[0][1]+q[1][1]+q[2][1])/3-ly,v=lim(.93-x/lr*.16+y/lr*-.1+(sl()-.5)*.16,.55,1);g.fillStyle=g.strokeStyle=cor([238*v,243*v,255*v]);g.beginPath();q.forEach((z,k)=>k?g.lineTo(z[0],z[1]):g.moveTo(z[0],z[1]));g.closePath();g.fill();g.stroke();}}g.restore();
    mede.lua=[lx,ly,lr];
    /* a serra do outro lado do mar */
    const sm=semente(41);[[.0,[24,52,120],20],[.4,[17,40,100],13]].forEach(([d,k,al])=>{let x=W*(.42+d*.3),y=0;g.fillStyle=cor(k);g.beginPath();g.moveTo(x,hy+3);while(x<W+40){x+=26+sm()*46;y=sm();g.lineTo(x,hy-al*(.25+y)*Math.min(1,(x-W*.44)/(W*.3)));}g.lineTo(W+40,hy+3);g.closePath();g.fill();});
    malha();arruma();}
  /* ---------- o mar em facetas ---------- */
  let MZ=[],COL=0,grao=32;function malha(){MZ=[];let y=H-hy+70;while(y>1.6){MZ.push(CZ-f*CY/y);y*=grao>36?.86:.885;y-=1;}COL=Math.ceil(W/Math.max(W/54,grao))+2;}
  const VX=[];
  function mar(t){
    const g=c.createLinearGradient(0,hy,0,H);g.addColorStop(0,"#3F72BC");g.addColorStop(.06,"#1C4796");g.addColorStop(.3,"#0B2566");g.addColorStop(1,"#040E2E");c.fillStyle=g;c.fillRect(0,hy-1,W,H-hy+2);
    const n=MZ.length,lua=mede.lua[0],pass=(W+76)/(COL-1);
    for(let j=0;j<n;j++){const z=MZ[j],k=f/(CZ-z),lin=VX[j]||(VX[j]=[]);for(let i=0;i<COL;i++){const jx=(sen(i*12.99+j*78.2)*43758.5)%1*.55,sx=-38+(i+(j%2)*.5+jx*.8)*pass,x=X0+(sx-cxs)/k,h=onda(x,z,t)*(z<-14?.6:1.15);lin[i]=[x,h,z,sx,hy-(h-CY)*k];}}
    const F=facho(),luzR=(x,z)=>{let d=Math.atan2(z,x)-F.a;d=Math.atan2(sen(d),cos(d));const r=Math.hypot(x,z);return r>2.6?Math.exp(-(d*d)/(.0042+.05/(r*r)))*lim(1.5-r/27,0,1):0;};
    for(let j=n-2;j>=0;j--){const pr=(MZ[j]+0),dist=lim((CZ-pr)/40,0,1);for(let i=0;i<COL-1;i++){const a=VX[j][i],b=VX[j][i+1],d=VX[j+1][i],e=VX[j+1][i+1],tr=j%2?[[a,b,e],[a,e,d]]:[[a,b,d],[b,e,d]];
      for(const q of tr){const [A,E,D]=q,ux=E[0]-A[0],uy=E[1]-A[1],uz=E[2]-A[2],vx=D[0]-A[0],vy=D[1]-A[1],vz=D[2]-A[2];let nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;if(ny<0){nx=-nx;ny=-ny;nz=-nz;}const m=Math.sqrt(nx*nx+ny*ny+nz*nz)||1;nx/=m;ny/=m;nz/=m;
        const X=(A[0]+E[0]+D[0])/3,Z=(A[2]+E[2]+D[2])/3,sx=(A[3]+E[3]+D[3])/3,sy=(A[4]+E[4]+D[4])/3;if(sy>H+30)continue;
        const inc=nx*.62+nz*.5,al=lim(.5+inc*3.1,0,1),fu=Math.pow(1-lim((sy-hy)/(H-hy),0,1),1.7);let r=mis(3,20,al)+fu*34,gg=mis(11,52,al)+fu*64,bb=mis(42,122,al)+fu*84;
        const la=26+(sy-hy)*.32,gl=Math.exp(-((sx-lua)*(sx-lua))/(la*la*2)),br=Math.max(0,inc+.02)*gl*mis(13,4.5,lim((sy-hy)/(HC-hy),0,1))*(.55+.45*sen(X*7+Z*5+t*2.2));if(br>0){r+=150*br;gg+=175*br;bb+=190*br;}
        const lz=luzR(X,Z)*(.5+al*.75);if(lz>.01){r+=196*lz;gg+=172*lz;bb+=74*lz;}
        if(Z>.4&&sx>Lx-70&&sx<Lx+70){const w=8+(sy-hy)*.1,k2=Math.exp(-((sx-Lx)*(sx-Lx))/(w*w*2))*al*1.25;r+=205*k2;gg+=128*k2;bb+=34*k2;}
        c.fillStyle=`rgb(${r>255?255:r|0},${gg>255?255:gg|0},${bb>255?255:bb|0})`;c.beginPath();c.moveTo(A[3],A[4]);c.lineTo(E[3],E[4]);c.lineTo(D[3],D[4]);c.fill();}}}}
  /* ---------- a luz ---------- */
  const TOPO=[0,7.5,0];
  function facho(){return {a:-fi,d:[cos(fi)*cos(tau),-sen(tau),-sen(fi)*cos(tau)]};}
  function raio(sgn,forca,tn){const d=[cos(fi)*cos(tn)*sgn,-sen(tn),-sen(fi)*cos(tn)*sgn];let L=30;const zf=TOPO[2]+d[2]*L;if(zf>CZ-5)L=(CZ-5-TOPO[2])/d[2];let agua=0;if(tn>0){const m=TOPO[1]/sen(tn);if(m<L){L=m;agua=1;}}
    const A=P(...TOPO),E=P(TOPO[0]+d[0]*L,TOPO[1]+d[1]*L,TOPO[2]+d[2]*L),dx=E[0]-A[0],dy=E[1]-A[1],l=Math.hypot(dx,dy)||1,px=-dy/l,py=dx/l,w=L*.055*E[2];
    c.save();c.globalCompositeOperation="lighter";for(const [k,o] of [[1.9,.12],[1.05,.2],[.42,.34]]){const g=c.createLinearGradient(A[0],A[1],E[0],E[1]);g.addColorStop(0,cor(LUZ,o*forca*1.5));g.addColorStop(.35,cor(LUZ,o*forca*.62));g.addColorStop(1,cor(LUZ,o*forca*(agua?.22:0)));c.fillStyle=g;c.beginPath();c.moveTo(A[0]+px*3,A[1]+py*3);c.lineTo(E[0]+px*w*k,E[1]+py*w*k);c.lineTo(E[0]-px*w*k,E[1]-py*w*k);c.lineTo(A[0]-px*3,A[1]-py*3);c.fill();}c.restore();return d;}
  function brilho(x,y,r,k,a){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,cor(k,a));g.addColorStop(.35,cor(k,a*.4));g.addColorStop(1,cor(k,0));c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r);}
  /* ---------- as peças na tela ---------- */
  function pinta(L){for(const o of L){if(o.luz){const [x,y,k]=P(...o.luz);if(x<-20||x>W+20)continue;c.save();c.globalCompositeOperation="lighter";brilho(x,y,k*(o.r?o.r*3.4:.3),FOGO,o.o);c.restore();c.fillStyle="#FFE3A0";c.fillRect(x-k*.022,y-k*.035,k*.044,k*.07);continue;}
      const v=[X0-o.q[0],CY-o.q[1],CZ-o.q[2]];if(o.n[0]*v[0]+o.n[1]*v[1]+o.n[2]*v[2]<=0)continue;c.beginPath();for(let i=0;i<o.p.length;i++){const q=P(...o.p[i]);i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]);}c.closePath();c.fillStyle=c.strokeStyle=cor(o.c);c.lineWidth=.7;c.fill();c.stroke();}}
  function janelas(t){for(const j of M.JAN){const v=(X0-j.x)*j.n[0]+(CZ-j.z)*j.n[2];if(v<=0)continue;const a=P(j.x-j.ux*j.w/2,j.y,j.z-j.uz*j.w/2),b=P(j.x+j.ux*j.w/2,j.y,j.z+j.uz*j.w/2),h=j.h*a[2],m=(a[0]+b[0])/2,r=j.arco?.4:.3,tr=.82+.18*sen(t*3+j.f)*sen(t*1.7+j.f*2);
      if(j.on){c.save();c.globalCompositeOperation="lighter";brilho(m,a[1]-h/2,h*1.5,FOGO,.3*tr);c.restore();}
      c.fillStyle=j.on?cor([255,206*tr,112*tr]):"#0C1A44";c.beginPath();c.moveTo(a[0],a[1]);c.lineTo(a[0],a[1]-h*(1-r));c.quadraticCurveTo(a[0],a[1]-h,m,a[1]-h);c.quadraticCurveTo(b[0],b[1]-h,b[0],b[1]-h*(1-r));c.lineTo(b[0],b[1]);c.fill();}}
  function palmeira(p,t){const b=P(p.x,.45,p.z),v=sen(t*.9+p.f)*.05,q=P(p.x+.12+v,.45+p.h,p.z),k=q[2];c.strokeStyle="#3A3550";c.lineWidth=k*.055;c.lineCap="round";c.beginPath();c.moveTo(b[0],b[1]);c.quadraticCurveTo(b[0]-k*.04,(b[1]+q[1])/2,q[0],q[1]);c.stroke();
    for(let i=0;i<9;i++){const a=-PI*.98+i/8*PI*.96+v,l=k*(.36+.05*sen(i*3)),x=q[0]+cos(a)*l,y=q[1]+sen(a)*l*.55+l*.42*Math.abs(cos(a));c.fillStyle=i%2?"#1F6B5C":"#174F57";c.beginPath();c.moveTo(q[0],q[1]);c.quadraticCurveTo(q[0]+cos(a)*l*.55,q[1]+sen(a)*l*.75-l*.12,x,y);c.quadraticCurveTo(q[0]+cos(a)*l*.45,q[1]+sen(a)*l*.45+l*.06,q[0],q[1]);c.fill();}}
  function lanterna(t){
    const N=8,r=.36,y0=6.98,y1=7.92,col=M.anel(N,r,y0,PI/8),fr=[],tr=[];col.forEach((p,i)=>(p[2]>0?fr:tr).push(p));const coluna=(p,k)=>{const a=P(p[0],y0,p[2]),b=P(p[0],y1,p[2]),w=a[2]*.05;c.fillStyle=k;c.fillRect(a[0]-w,b[1],w*2,a[1]-b[1]);};
    tr.forEach(p=>coluna(p,"#B98A4A"));const [x,y,k]=P(...TOPO);c.save();c.globalCompositeOperation="lighter";const pul=1+.06*sen(t*7)+.04*sen(t*11.3);brilho(x,y,k*3.8*pul,FOGO,.34);brilho(x,y,k*1.05*pul,LUZ,.78);c.restore();
    /* o fogo */
    for(const [w,h,cx] of [[.2,.62,"#FF9A2E"],[.14,.46,"#FFCB47"],[.075,.28,"#FFFBE0"]]){const b=P(0,7.08,0),v=sen(t*8+w*30)*.035*k;c.fillStyle=cx;c.beginPath();c.moveTo(b[0]-w*k,b[1]);c.quadraticCurveTo(b[0]-w*k*1.15,b[1]-h*k*.55,b[0]+v,b[1]-h*k*(1+.07*sen(t*9+w*12)));c.quadraticCurveTo(b[0]+w*k*1.15,b[1]-h*k*.55,b[0]+w*k,b[1]);c.fill();}
    fr.forEach(p=>coluna(p,"#F0D9A0"));
    /* a cúpula, em facetas; o pássaro no alto dela é vivo e fica por cima do desenho (FarolAve) */
    pinta(M.CUP);if(op.ave){const b=P(0,8.44,0);op.ave.pousa(b[0],b[1],k*1.24);}}
  /* ---------- as datas: o tempo em círculos na água e um barco para cada uma ---------- */
  const RMIN=4.7;let RMAX=17;const raioDe=d=>RMIN+d*(RMAX-RMIN);
  function arruma(){const k=f/(CZ-4.4);RMAX=Math.max(8,Math.min(30,Math.hypot(X0+(W*.945-cxs)/k,4.4)));
    const pos=[],AN=[58,-24,34,-8,46,14,-36,70,24,-16,40,4,52,-30,64,10];B.forEach((b,i)=>{const r=raioDe(b.d);let m=null;AN.forEach((g,j)=>{const a=-AN[(j+i*3)%AN.length]*PI/180;let z=-r*sen(a),x=r*cos(a);if(z>4.5){z=4.5-((j*7)%5)*.3;x=Math.sqrt(Math.max(.1,r*r-z*z));}const q=P(x,0,z);if(q[0]<14||q[0]>W-18||q[1]>HC-6)return;let d=1e9;for(const o of pos){const dx=(q[0]-o[0])/1.7,dy=(q[1]-o[1])*1.15;d=Math.min(d,dx*dx+dy*dy);}d=Math.min(d,9000)-j*6;if(!m||d>m.d)m={d,x,z,q};});
      if(!m){const z=1.5,x=Math.sqrt(Math.max(1,r*r-z*z));m={x,z,q:P(x,0,z)};}b.x=m.x;b.z=m.z;b.a=Math.atan2(m.z,m.x);b.f=(i*1.7)%6;pos.push(m.q);});B.ordem=B.slice().sort((a,b)=>a.z-b.z);}
  function circulos(t){c.save();c.textAlign="center";for(const m of op.marcas||[]){const r=raioDe(m.d),pt=[];m.p=null;for(let a=-84;a<=62;a+=2.5){const g=a*PI/180,x=r*cos(g),z=-r*sen(g);if(z>6)continue;const q=P(x,onda(x,z,t)*.8,z);if(q[1]<=HC+12)pt.push(q);if(!m.p){const s=P(x,0,z);if(s[1]<=HC+6)m.p=s;}}
      if(pt.length<2)continue;c.strokeStyle=m.n?"rgba(170,212,255,.34)":"rgba(246,234,7,.75)";c.lineWidth=m.n?1.2:2;c.setLineDash(m.n?[2,7]:[]);c.lineCap="round";c.beginPath();pt.forEach((q,i)=>i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.stroke();}c.setLineDash([]);c.restore();}
  function rotulos(){c.save();c.textAlign="center";let ate=-99;for(const m of op.marcas||[]){if(!m.p)continue;const y=Math.min(m.p[1]+17,HC-5),x=Math.min(m.p[0],W-34);if(x-ate<58)continue;ate=x;c.font=`800 13px "Nunito Sans",sans-serif`;c.lineWidth=4;c.strokeStyle="rgba(4,14,46,.75)";c.fillStyle=m.n?"#CFE4FF":"#F6EA07";c.strokeText(m.r,x,y);c.fillText(m.r,x,y);}c.restore();}
  function barco(b,t){const y=onda(b.x,b.z,t)*1.1,[x,yy,k]=P(b.x,y,b.z),g=(onda(b.x+.5,b.z,t)-onda(b.x-.5,b.z,t))*.8,on=b===alvo||b===sobre,e=k*(on?1.12:1)*(b.fatal?1.12:1)*.74;let da=b.a-facho().a;da=Math.atan2(sen(da),cos(da));const ac=lim(Math.exp(-da*da/.012)+(on?.5:0),0,1),K=hex(b.cor),q=(p,co)=>{c.fillStyle=co;c.beginPath();p.forEach((z,i)=>i?c.lineTo(z[0]*e,-z[1]*e):c.moveTo(z[0]*e,-z[1]*e));c.fill();};
    /* o reflexo da vela e da lanterna na água */
    c.save();c.translate(x,yy);c.globalAlpha=.34+.2*ac;for(let i=0;i<6;i++){const w=(.3-.035*i)*e*(1+.35*sen(t*3+i*2+b.f));c.fillStyle=cor(mix(K,LUZ,.35+.3*ac));c.fillRect(-w+sen(t*2+i+b.f)*e*.05,e*(.12+i*.13),w*2,e*.045);}c.globalAlpha=1;
    if(b.fatal||on){for(let i=0;i<2;i++){const w=((t*.45+i*.5+b.f)%1);c.strokeStyle=on?cor(LUZ,(1-w)*.8):cor([255,130,110],(1-w)*.75);c.lineWidth=1.6;c.beginPath();c.ellipse(0,e*.06,e*(.45+w*.85),e*(.11+w*.2),0,0,2*PI);c.stroke();}}
    c.rotate(-g*.55);const cl=v=>cor(mix(K,[255,255,255],lim(v+ac*.35,0,.85))),es=v=>cor(mix(K,[8,16,54],lim(v-ac*.25,0,1)));
    /* o casco em facetas, o mastro e as duas velas */
    q([[-.5,.2],[.02,.16],[-.02,-.06],[-.34,-.06]],"#5A3B2C");q([[.02,.16],[.56,.24],[.34,-.06],[-.02,-.06]],cor(mix([140,92,60],[255,220,150],ac*.4)));q([[-.52,.25],[.6,.29],[.56,.22],[-.5,.18]],"#D9B27A");
    c.fillStyle="#C9B08A";c.fillRect(-.02*e,-1.24*e,.04*e,1.05*e);q([[.04,1.2],[.04,.32],[.3,.34]],cl(.3));q([[.04,1.2],[.3,.34],[.54,.36]],cl(.08));q([[-.05,1.1],[-.05,.34],[-.24,.33]],es(.12));q([[-.05,1.1],[-.24,.33],[-.42,.35]],es(.34));q([[0,1.36],[0,1.24],[.17,1.29]],b.fatal?"#FF5A48":"#F6EA07");
    c.globalCompositeOperation="lighter";brilho(-.44*e,-.36*e,e*(.34+.3*ac),b.fatal?[255,120,90]:LUZ,.55+.4*ac);c.globalCompositeOperation="source-over";c.fillStyle="#FFF6CF";c.beginPath();c.arc(-.44*e,-.36*e,e*.04,0,2*PI);c.fill();c.restore();b.s=[x,yy-e*.6,e];b.ac=ac;}
  /* as etiquetas não se sobrepõem: a data de todos que couberem e o nome dos primeiros. O lugar é decidido uma vez por escolha ou tamanho de tela,
     para a etiqueta não piscar com a onda; a cada quadro ela só acompanha o barco */
  let LUG=null,chL="";
  const fonteD=`800 12.5px "Nunito Sans",sans-serif`,fonteN=`700 12.5px "Nunito Sans",sans-serif`;
  function lugares(){const oc=[],bate=r=>oc.some(o=>r[0]<o[2]&&r[2]>o[0]&&r[1]<o[3]&&r[3]>o[1]),L=[...new Set([sobre,alvo,...B.filter(b=>b.fatal),...B])].filter(b=>b&&b.s),lim_=op.nomes||5;let nomes=0;LUG=[];
    for(const b of L){const on=b===alvo||b===sobre,[x,y,k]=P(b.x,0,b.z),e=k*.74,topo=y-e*1.46;c.font=fonteD;const wd=c.measureText(b.data).width,tenta=com=>{let tt="",wt=0;if(com){c.font=fonteN;tt=corta(b.titulo,on?46:26);wt=c.measureText(tt).width+9;}const w=wd+wt+18,h=22,x0=lim(x-w/2,6,W-w-6),r=[x0-4,topo-h-6,x0+w+4,topo+6];return bate(r)?null:{b,on,r,w,h,wd,tt};};
      let m=(on||nomes<lim_)&&tenta(1);if(m)nomes++;else m=tenta(0);if(!m)continue;oc.push(m.r);LUG.push(m);}}
  function etiquetas(){const ch=[alvo&&alvo.id,sobre&&sobre.id,W,H,HC,B.length,document.fonts?document.fonts.status:""].join();c.save();c.textBaseline="middle";c.textAlign="left";if(ch!==chL){lugares();chL=ch;}
    for(const m of LUG.slice().reverse()){const {b,on}=m,[x,y,e]=b.s,x0=lim(x-m.w/2,6,W-m.w-6),y0=y-e*.86-m.h;c.globalAlpha=on?1:.94;c.fillStyle=on?"#F6EA07":b.fatal?"rgba(122,22,28,.93)":"rgba(8,20,66,.86)";c.strokeStyle=on?"#fff":b.fatal?"rgba(255,160,146,.8)":"rgba(150,196,245,.5)";c.lineWidth=1;c.beginPath();c.roundRect(x0,y0,m.w,m.h,8);c.fill();c.stroke();
      c.font=fonteD;c.fillStyle=on?"#001D7E":"#FFF3A0";c.fillText(b.data,x0+9,y0+m.h/2+.5);if(m.tt){c.font=fonteN;c.fillStyle=on?"#001D7E":"#F2F6FF";c.fillText(m.tt,x0+m.wd+18,y0+m.h/2+.5);}}c.restore();}
  const corta=(t,n)=>{t=String(t||"");if(t.length<=n)return t;const k=t.slice(0,n);return k.slice(0,Math.max(k.lastIndexOf(" "),n*.6|0))+"…";};
  /* ---------- um quadro ---------- */
  function quadro(t){
    T=t;mxA+=(mx-mxA)*.05;X0=(cxs-Lx)/u+mxA*.32;
    c.setTransform(dpr,0,0,dpr,0,0);c.globalAlpha=1;c.globalCompositeOperation="source-over";c.drawImage(ceu,0,0,W,H);
    for(const e of EST){const o=lim(.55+.45*sen(t*e.v+e.f),.12,1)*(1-e.y*.62),x=e.x*W,y=e.y*hy*.96;c.fillStyle=cor(e.c,o);if(e.r<.9)c.fillRect(x,y,e.r*1.5,e.r*1.5);else{c.beginPath();c.arc(x,y,e.r,0,2*PI);c.fill();if(e.r>1.35&&o>.55){c.strokeStyle=cor(e.c,o*.5);c.lineWidth=.6;c.beginPath();c.moveTo(x-e.r*3.4,y);c.lineTo(x+e.r*3.4,y);c.moveTo(x,y-e.r*3.4);c.lineTo(x,y+e.r*3.4);c.stroke();}}}
    /* a estrela cadente */
    const ec=t%17;if(ec<1.1&&!par){const n=Math.floor(t/17),a=(n*.37)%1,x=W*(.38+a*.35)+ec*230,y=hy*(.1+.25*((n*.61)%1))+ec*92,g=c.createLinearGradient(x-120,y-48,x,y);g.addColorStop(0,"rgba(255,255,255,0)");g.addColorStop(1,`rgba(255,255,255,${.9*sen(ec/1.1*PI)})`);c.strokeStyle=g;c.lineWidth=2;c.beginPath();c.moveTo(x-120,y-48);c.lineTo(x,y);c.stroke();}
    const atras=sen(fi)>0,rs=(sg)=>raio(sg,sg>0?1:.62,sg>0?tau:.03);
    mar(t);pinta(M.FUNDO);circulos(t);
    for(const b of B.ordem||[])if(b.z<0)barco(b,t);
    /* a espuma em volta da rocha */
    c.save();for(let i=0;i<2;i++){c.strokeStyle=`rgba(200,226,255,${.34-.14*i})`;c.lineWidth=1.6-i*.5;c.beginPath();for(let a=0;a<=64;a++){const g=a/64*2*PI,r=3.42+i*.3+.42*sen(3*g+1)+.08*sen(g*9+t*1.3+i),q=P(r*1.1*cos(g),onda(r*cos(g),r*sen(g),t)*.5,r*.92*sen(g));a?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]);}c.stroke();}c.restore();
    if(atras)rs(1);else rs(-1);
    pinta(M.PONTE);pinta(M.ILHA);pinta(M.TORRE);janelas(t);M.PAL.filter(p=>p.z<1).forEach(p=>palmeira(p,t));pinta(M.CASA);M.PAL.filter(p=>p.z>=1).forEach(p=>palmeira(p,t));lanterna(t);
    if(atras)rs(-1);else rs(1);
    const vz=-sen(fi);if(Math.abs(vz)>.72){const [x,y,k]=P(...TOPO),o=Math.pow((Math.abs(vz)-.72)/.28,2);c.save();c.globalCompositeOperation="lighter";brilho(x,y,k*6.5,LUZ,.55*o);c.restore();}
    for(const b of B.ordem||[])if(b.z>=0)barco(b,t);
    rotulos();etiquetas();}
  /* a luz gira sozinha; com uma data escolhida, vai até ela e fica */
  function gira(dt){const b=sobre||alvo;if(b){let d=-b.a-fi;d=Math.atan2(sen(d),cos(d));fiV+=(d*7-fiV*4.6)*dt;const tq=Math.atan2(TOPO[1]-.4,Math.hypot(b.x,b.z));tau+=(tq-tau)*Math.min(1,dt*4);}
    else{fiV+=(.42-fiV)*Math.min(1,dt*1.6);tau+=(.36-tau)*Math.min(1,dt*2);}fi+=fiV*dt;if(fi>PI)fi-=2*PI;if(fi<-PI)fi+=2*PI;}
  function passo(ts){rafa=0;if(!anda)return;if(!cv.isConnected){anda=0;return;}if(ts-ult>=30){const dt=Math.min(.08,(ts-(ult||ts))/1000);ult=ts;if(W&&vis&&!document.hidden){t0+=dt;gira(dt);const a=agora();quadro(t0);folga(agora()-a);}}rafa=requestAnimationFrame(passo);}
  const agora=()=>G.performance?G.performance.now():Date.now();let conta=0,soma=0,nivel=0;
  function folga(ms){soma+=ms;if(++conta<24)return;const m=soma/conta;conta=soma=0;if(m>19&&nivel<3){nivel++;if(nivel===1)dpr=Math.min(dpr,1);else grao=nivel===2?40:52;mede(W,H,H-HC,mede.alto);}}
  function parado(){if(!W)return;const b=sobre||alvo||B[0];if(b){fi=-b.a;tau=Math.atan2(TOPO[1]-.4,Math.hypot(b.x,b.z));}quadro(2.4);}
  const perto=(x,y)=>{let m=null,d=1e9;for(const b of B)if(b.s){const dx=x-b.s[0],dy=y-b.s[1],q=Math.hypot(dx,dy*.8);if(q<Math.max(20,b.s[2]*.72)&&q<d){d=q;m=b;}}return m;};
  if(cv.addEventListener){cv.addEventListener("pointermove",e=>{const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;mx=lim(x/W*2-1,-1,1);const b=perto(x,y);if(b!==sobre){sobre=b;cv.style.cursor=b?"pointer":"";if(op.aoPassar)op.aoPassar(b?b.id:null);if(par)parado();}});
    cv.addEventListener("pointerleave",()=>{mx=0;if(sobre){sobre=null;if(op.aoPassar)op.aoPassar(null);if(par)parado();}});cv.addEventListener("click",()=>{if(sobre&&op.aoEscolher)op.aoEscolher(sobre.id);});
    if(G.IntersectionObserver)new IntersectionObserver(l=>{vis=l[l.length-1].isIntersecting;}).observe(cv);}
  return {mede:(w,h,pe,alto)=>{if(w>0&&h>0&&(w!==W||h!==H||alto!==mede.alto||h-(pe||0)!==HC)){mede(w,h,pe,alto);if(par||!anda)parado();}},barcos:(l,marcas)=>{B=l.map(x=>({...x}));op.marcas=marcas.map(x=>({...x}));alvo=null;sobre=null;chL="";if(W){arruma();if(par)parado();}},
    aponta:id=>{alvo=id==null?null:B.find(b=>b.id===id)||null;if(par)parado();},comeca:()=>{if(B[0]){fi=-B[0].a+.7;}},liga:()=>{if(par){parado();return;}if(!anda){anda=1;ult=0;}if(!rafa)rafa=requestAnimationFrame(passo);},desliga:()=>{anda=0;if(rafa)cancelAnimationFrame(rafa);rafa=0;},
    gira,quadro:(t,g,ta)=>{if(g!=null)fi=g;if(ta!=null)tau=ta;quadro(t);},dias:DIAS,estado:()=>({fi,tau,W,H,B})};};
})(typeof window!=="undefined"?window:globalThis);
