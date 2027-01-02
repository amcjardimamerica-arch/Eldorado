/* O DIA DO ELDORADO (R141; titular, 01/01/2027, 19h56: «pode implantar em todas as páginas do eldorado. O farol deve manter o tema escuro de estrelas»).
   A paisagem (fundo-serra.js) fica atrás das páginas do Eldorado: Início, Oportunidades abertas, Bússola e Cartório. O Calendário voltou ao céu de estrelas
   (R144; 21h10: «Na parte eldorado, calendário, volte ao fundo preto estrelado que estava antes»).
   As vistas antigas do Farol que ainda abrem nesta página (f-editais, f-documentos e f-biblioteca) não a recebem, e farol.html não carrega este arquivo.
   Um desenho só para todas elas: trocar de página não recomeça a paisagem, e fora do Eldorado ela para de desenhar. */
(function(){
  const PAGINAS=["v-inicio","v-editais","v-bussola","v-cartorio"];
  const caixa=document.getElementById("eld-dia"), cv=caixa&&caixa.querySelector("canvas"); if(!cv) return;
  let cena=null;
  function poe(){
    const vis=[...document.querySelectorAll('#palco > section[id^="v-"]')].find(s=>!s.classList.contains("oculto"));
    const app=document.getElementById("app"), dia=!!vis&&PAGINAS.includes(vis.id)&&!!app&&!app.classList.contains("oculto");
    document.body.classList.toggle("eld-dia",dia);
    caixa.hidden=cv.hidden=!dia;
    if(dia&&!cena){ cena=window.FundoSerra(cv,{base:"arte/dia/",dpr:Math.min(1.5,window.devicePixelRatio||1),t0:52});
      /* aparece inteira, de uma vez, quando os desenhos chegam; até lá fica o céu do fundo da página */
      const v=setInterval(()=>{ if(!cena.prontas()) return; clearInterval(v); cena.mede(); caixa.classList.add("pronta"); },80); setTimeout(()=>caixa.classList.add("pronta"),9000); }
    else if(dia&&!caixa.dataset.on) cena.mede();
    if(dia) caixa.dataset.on="1"; else delete caixa.dataset.on;
  }
  const olho=new MutationObserver(poe);
  olho.observe(document.getElementById("palco"),{subtree:true,attributes:true,attributeFilter:["class"]});
  olho.observe(document.getElementById("app"),{attributes:true,attributeFilter:["class"]});
  poe();
})();
