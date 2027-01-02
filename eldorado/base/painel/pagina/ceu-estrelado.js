/* O CÉU ESTRELADO DO ELDORADO NO FAROL (R118; titular, 31/12/2026: «Coloque o fundo das paginas do farol com o mesmo fundo estrelado do Eldorado. Na parte
   de oportunidades abertas, painel de controle o fundo estrelado é o padrão. Aplique ele no Farol, exceto na agenda»).
   É a única rotina do céu: serve às páginas do Farol e ao Calendário do Eldorado (R144).
   A caixa #fg-ceu só existe à noite e fora da Agenda (body.ceu); escondida, o desenho para sozinho. */
(function(){
  const $=i=>document.getElementById(i);
  function ceuEm(cvId,raizId,fator=1){   /* 01/11/2026: o céu do calendário, reutilizável (também nas Oportunidades abertas) */
    const cv=$(cvId), raiz=$(raizId); if(!cv||!raiz) return;
    const x=cv.getContext("2d"), parado=matchMedia("(prefers-reduced-motion: reduce)").matches;
    const CORES=["255,246,229","245,217,160","207,224,255","255,236,210"];
    let E=[], w=0, h=0, dpr=1;
    function montar(){
      dpr=Math.min(2,window.devicePixelRatio||1); w=window.innerWidth; h=window.innerHeight; CACHE.clear();
      cv.width=Math.round(w*dpr); cv.height=Math.round(h*dpr); x.setTransform(dpr,0,0,dpr,0,0);
      /* 30/10/2026 (titular: "cintilantes, não pontos; brilho intermitente como estrelas de verdade"): as maiores com o
         brilho em cruz (hastes finas que esmaecem); o brilho oscila de forma IRREGULAR, como a cintilação da atmosfera — uma
         ondulação lenta somada a um tremor rápido, diferente para cada estrela */
      const n=Math.round(Math.min(1800,w*h/800)*fator); E=[];   /* 01/11/2026: o fator de densidade (as Oportunidades abertas: 70%) */
      for(let i=0;i<n;i++){const k=Math.random(), cruz=k<.16, media=k<.4;
        E.push({x:Math.random()*w,y:Math.random()*h,r:cruz?1.1+Math.random()*.9:media?.8+Math.random()*.5:.5+Math.random()*.45,
                h:cruz?5+Math.random()*9:0,b:.25+Math.random()*.35,v1:.4+Math.random()*1.1,v2:3+Math.random()*5,v3:1.3+Math.random()*2.2,
                f1:Math.random()*6.283,f2:Math.random()*6.283,f3:Math.random()*6.283,c:CORES[Math.random()<.5?0:Math.random()<.5?2:Math.random()<.5?1:3]});}
    }
    // a estrela cintilante desenhada UMA vez (o brilho em cruz e o halo) e guardada; a cada quadro só muda a transparência
    const CACHE=new Map();
    function imagem(s){ const k=s.c+"|"+Math.round(s.h)+"|"+Math.round(s.r*10); let c=CACHE.get(k); if(c) return c;
      const L=Math.ceil(s.h)+2, D=L*2; c=document.createElement("canvas"); c.width=D*dpr; c.height=D*dpr; const g=c.getContext("2d"); g.scale(dpr,dpr);
      for(const [dx,dy] of [[1,0],[0,1]]){const gr=g.createLinearGradient(L-dx*s.h,L-dy*s.h,L+dx*s.h,L+dy*s.h);
        gr.addColorStop(0,`rgba(${s.c},0)`);gr.addColorStop(.5,`rgba(${s.c},.9)`);gr.addColorStop(1,`rgba(${s.c},0)`);
        g.strokeStyle=gr;g.lineWidth=.9;g.beginPath();g.moveTo(L-dx*s.h,L-dy*s.h);g.lineTo(L+dx*s.h,L+dy*s.h);g.stroke();}
      const gl=g.createRadialGradient(L,L,0,L,L,s.r*3.2);gl.addColorStop(0,`rgba(${s.c},.6)`);gl.addColorStop(1,`rgba(${s.c},0)`);
      g.fillStyle=gl;g.beginPath();g.arc(L,L,s.r*3.2,0,6.283);g.fill();
      c._L=L; CACHE.set(k,c); return c; }
    function pintar(t){
      x.clearRect(0,0,w,h);
      for(const s of E){
        const lento=(Math.sin(t*s.v1+s.f1)+1)/2, tremor=Math.sin(t*s.v2+s.f2)*Math.sin(t*s.v3+s.f3);
        const al=parado?s.b+.3:Math.max(.03,Math.min(1,s.b*.35+.85*Math.pow(lento,2.2)+.18*tremor));
        if(s.h){ const im=imagem(s); x.globalAlpha=al; x.drawImage(im,s.x-im._L,s.y-im._L,im._L*2,im._L*2); x.globalAlpha=1; }
        x.fillStyle=`rgba(${s.c},${al})`; x.fillRect(s.x-s.r,s.y-s.r,s.r*2,s.r*2);
      }
    }
    let ult=0;
    function quadro(ms){ requestAnimationFrame(quadro);
      if(document.hidden||ms-ult<33||raiz.closest(".oculto")||!raiz.offsetParent) return; ult=ms; pintar(ms/1000); }
    montar(); pintar(0);
    if(!parado) requestAnimationFrame(quadro);
    addEventListener("resize",()=>{montar();pintar(performance.now()/1000);});
  }
  ceuEm("fg-estrelas","fg-ceu",0.7);
  ceuEm("sj-estrelas","sj");   /* R144 (01/01/2027): o Calendário do Eldorado voltou ao céu dele, com a densidade inteira; em cada página só existe uma das duas telas */
})();
