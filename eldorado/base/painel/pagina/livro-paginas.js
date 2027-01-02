/* O LIVRO DA OPORTUNIDADE (titular, 02/11/2026): a capa e as 4 páginas aprovadas no canvas, montadas com a história
   completa do livro (dados/cartorio/<id>.json → historia). As páginas viram as texturas do livro 3D da titular (a capa e, ao virar,
   1 | 2 e 3 | 4). Sem botões que levem a outras páginas: o livro traz a informação completa. */
(function () {
  "use strict";
  const E = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const DOZE = ["Objeto", "Prazo de inscrição", "Resultado", "Prazo de recurso", "Valor", "Órgão / financiador", "Território", "Esfera", "Requisitos", "Anexos", "Modalidade", "Área de atuação"];
  const CURTO = { "Prazo de inscrição": "Prazo", "Prazo de recurso": "Recurso", "Órgão / financiador": "Órgão", "Área de atuação": "Área" };
  const MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
  const FASES = [["recepcao", "Recepção"], ["certificacao", "Certificação"], ["preparacao", "Preparação"], ["validacao", "Validação"], ["analise externa", "Análise ext."], ["farol", "Farol"], ["arquivo", "Arquivo"]];
  const DEGRAUS = [["1", "API oficial"], ["2", "pedido leve"], ["P", "ponte BR"], ["3", "nav. leve"], ["4", "Patchright"], ["5", "Camoufox"], ["6", "arquivo"], ["7", "local"]];
  const META_H = 72;   // a meta de horas por etapa (o traço da esteira); a definir pela titular
  let LOGO = "logo-amc.png";   // vira imagem de dados antes do desenho (o html2canvas não espera a imagem externa)
  const logoDados = async () => { if (LOGO.startsWith("data:")) return; try { const b = await (await fetch("logo-amc.png")).blob();
    LOGO = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result); fr.onerror = () => r("logo-amc.png"); fr.readAsDataURL(b); }); } catch (e) {} };

  const d = v => v ? new Date(String(v).length <= 10 ? v + "T12:00:00" : v) : null;
  const dm = v => { const x = d(v); return x ? String(x.getDate()).padStart(2, "0") + "/" + String(x.getMonth() + 1).padStart(2, "0") : ""; };
  const dmy = v => { const x = d(v); return x ? dm(v) + "/" + x.getFullYear() : ""; };
  const hm = v => { const x = d(v); return x ? String(x.getHours()).padStart(2, "0") + ":" + String(x.getMinutes()).padStart(2, "0") : ""; };
  const dia = v => { const x = d(v); return x ? x.getDate() + " de " + MESES[x.getMonth()] + " de " + x.getFullYear() : ""; };
  const reais = v => { v = Number(v || 0); if (!v) return ""; const f = (n, s) => (Number.isInteger(n) ? n : n.toFixed(1).replace(".", ",")) + s;
    return v >= 1e9 ? "R$ " + f(+(v / 1e9).toFixed(1), " bi") : v >= 1e6 ? "R$ " + f(+(v / 1e6).toFixed(1), " milhões") : v >= 1e5 ? "R$ " + f(Math.round(v / 1e3), " mil")
      : v >= 1e3 && !(v % 1e3) ? "R$ " + v / 1e3 + " mil"           // 31/12/2026 (R40): R$ 1.500 saía «R$ 2 mil» na capa e R$ 1.500,00 na ficha
        : "R$ " + v.toLocaleString("pt-BR", { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }); };
  const horas = h => h == null ? "—" : h < 1 ? "&lt;1 h" : Math.round(h) + " h";
  const curto = u => String(u || "").replace(/^https?:\/\//, "").replace(/^www\./, "");
  const abr = a => ({ nacional: "Nacional", estadual_go: "Estadual (GO)", municipal_go: "Municipal (GO)", estadual_outro_estado: "Estadual (outro estado)",
    capital_outro_estado: "Capital de outro estado", municipal_fora_go: "Municipal (fora de GO)", internacional: "Internacional", indeterminado: "Indeterminada" }[a] || a || "—");

  // ---- os 12 itens, já escolhidos pela régua do sistema (historia.py; 25/12/2026): a página não decide qual certidão vale
  const itens = H => H.itens || {};
  const est = c => !c ? ["nr", "○", "não encontrado"] : c.situacao === "comprovado" ? ["ok", "✓", c.valor] : c.situacao === "dispensado" ? ["di", "⊘", "dispensado"] : ["ab", "!", "em aberto"];

  // o título da capa cabe sempre acima do valor e da data (o tamanho cai com o comprimento; acima de 120 letras, corta)
  const cortaTit = (t, n = 120) => { t = String(t || "").trim(); return t.length > n ? t.slice(0, n - 3).replace(/\s+\S*$/, "") + "…" : t; };
  const tamTit = t => { const n = cortaTit(t).length; return n <= 45 ? 46 : n <= 70 ? 40 : n <= 95 ? 34 : 30; };
  // ---- a capa (modelo E): as faixas na cor da estrela; sem estrela, só o ornamento
  function capa(H) {
    const L = H.livro || {}, D = H.dados || {}, s = L.estrela;
    const metal = ["ouro", "prata", "bronze"].includes(s) ? s : null;
    // 25/12/2026 (R40, R69): a quantia que a ficha não lê em reais («US$ 7.000 a 20.000», «até 25% da receita») vai como foi certificada, em letra
    // menor: em 17 das 255 abertas a capa dizia «—», com o valor escrito na página ao lado. A de «R$» sem número na ficha a régua recusou («R$ 8»)
    const c = itens(H)["Valor"], lido = c && c.situacao === "comprovado" && /\d/.test(c.valor || "") && !/R\$/.test(c.valor) ? cortaTit(c.valor, 60) : "";
    const num = reais(D.valor_max || D.valor_min), valor = num || lido || "—", fim = dmy(D.inscricao_fim) || "—";
    return `<div class="lp2-capa"><div class="lp2-moldura${metal ? "" : " so"}">
      <div class="lp2-placa"><img src="${LOGO}" alt="A.M.C. Jardim América"></div>
      <h1 class="lp2-tit" style="font-size:${tamTit(L.titulo)}px">${E(cortaTit(L.titulo))}</h1>
      ${metal ? `<div class="lp2-faixas"><div class="lp2-faixa ${metal}"><div class="lab">Valor</div><div class="num"${num || !lido ? "" : ' style="font-size:32px"'}>${E(valor)}</div></div>
        <div class="lp2-faixa ${metal}"><div class="lab">Inscrição até</div><div class="num">${E(fim)}</div></div></div>`
        : `<div class="lp2-orn"><i></i><b></b><i></i></div>`}
    </div></div>`;
  }

  // ---- página 1 (e a 4, com a paleta laranja): faixa, ficha 3×3 e mosaico 3×4
  function ficha(H, opc) {
    const L = H.livro || {}, D = H.dados || {}, it = itens(H), docs = H.documentos || [];
    const motores = (H.motores || []).slice().sort((a, b) => (a === H.motor_que_gerou ? -1 : b === H.motor_que_gerou ? 1 : 0));
    const edital = D.link_oficial_tipo === "fonte" || docs.some(x => x.oficial) ? "encontrado" : "não encontrado";
    const drive = docs.some(x => x.drive_id) ? "no Drive" : "não enviado";
    const v = k => (it[k] && it[k].situacao === "comprovado") ? it[k].valor : "";
    const uf = D.uf || L.uf, estado = uf === "BR" ? "Nacional (BR)" : (uf || "—");
    const resol = DOZE.filter(k => it[k] && it[k].situacao !== "contestado").length;
    const tiles = DOZE.map(k => { const [c, i, t] = est(it[k]); return `<div class="t t${c}"><span class="cap ${c}">${i} ${E(CURTO[k] || k)}</span><span class="tv">${E(String(t || "").slice(0, 70))}</span></div>`; }).join("");
    const cel = (cap, val, x) => `<div class="cel"><div class="cap">${cap}</div><div class="v ${x || ""}">${E(val || "—")}</div></div>`;
    return `<div class="lp2-pg${opc && opc.passada ? " passada" : ""}">
      <div class="lp2-band"><div class="lin"><span class="cap ac">${opc && opc.passada ? "4 · Oportunidade anterior" : "1 · Dados do livro"}</span><span class="cap cl">${E(L.id)}</span></div>
        <h2>${E(cortaTit(L.titulo) || "—")}</h2>
        <div class="chips"><span class="chip cheio">Estrela ${E(L.estrela || "sem")}</span><span class="chip">Livro ${L.selo_livro && L.selo_livro !== "sem" ? E(L.selo_livro) : "sem selo"}</span></div></div>
      <div class="lp2-corpo">
        <div class="grade">${cel("Área", D.area || L.tema)}${cel("Estado", estado)}${cel("Limite", dmy(D.inscricao_fim), "fort")}
          ${cel("Órgão", L.orgao || v("Órgão / financiador"))}${cel("Esfera", D.esfera || v("Esfera"))}${cel("Abrangência", abr(D.abrangencia))}
          ${cel("Motores", motores.length ? motores.length + (H.motor_que_gerou ? " · " + H.motor_que_gerou.replace(/^site-/, "") + " gerou" : "") : "—")}${cel("Edital", edital)}${cel("Drive", drive, drive === "no Drive" ? "" : "ab")}</div>
        <div class="v cz">${motores.length ? "Motores: " + E(motores.join(", ")) : "Motores: —"}</div>
        <div class="v"><span class="cap">Divulgação </span>${E(curto(L.link_divulgacao).slice(0, 90) || "—")}</div>
        <div class="v"><span class="cap">Oficial </span>${E(curto(L.link_oficial) || "—")}</div>
        <div class="lin"><span class="cap fort">Checklist dos 12 itens</span><span class="cap fort">${resol} de 12</span></div>
        <div class="mosaico">${tiles}</div>
        ${opc && opc.parecer ? `<div class="quadro"><div class="cap">Parecer sobre a oportunidade anterior</div><div class="v">${opc.parecer}</div></div>` : ""}
      </div></div>`;
  }

  // ---- página 2: placar, escada, esteira e tentativas
  function tempos(H) {
    const ps = (H.passagens || []).slice().sort((a, b) => String(a.em).localeCompare(String(b.em))), t = {};
    ps.forEach((p, i) => { const fim = i + 1 < ps.length ? d(ps[i + 1].em) : new Date(); t[p.para] = (t[p.para] || 0) + Math.max(0, (fim - d(p.em)) / 36e5); });
    return t;
  }
  function tentativas(H) {
    const out = (H.tentativas || []).map(x => { let r = {}; try { r = JSON.parse(x.resultado || "{}"); } catch (e) { r = {}; }
      const motor = /^motor/.test(x.ferramenta || ""), nome = motor ? String(x.ferramenta).replace(/^motor\s*/, "") : (r.abordagem ? String(x.ferramenta || "").replace(/^abordagem\s*/, "") + " · " + r.abordagem : x.ferramenta);
      const res = r["sem material"] ? "sem material" : (r.trouxe ? "trouxe" : (r.material || r.enderecos) ? "com material" : "sem material");
      return { em: x.em, quem: motor ? "Motor" : "Interceptador", cls: "vi", txt: nome + " · " + res }; });
    (H.vereditos || []).filter(v => /chrome|externa/.test(v.origem || "")).forEach(v => out.push({ em: v.em, quem: "Claude Chrome", cls: "tl", txt: v.decisao + " · " + String(v.motivo || "").slice(0, 70) }));
    return out.sort((a, b) => String(a.em).localeCompare(String(b.em)));
  }
  function etapas(H, f) {
    const P = H.passaporte || {}, t = tempos(H), it = itens(H), D = H.dados || {};
    const chrome = (H.vereditos || []).filter(v => /chrome|externa/.test(v.origem || "")).length, nt = (H.tentativas || []).length;
    const resol = DOZE.filter(k => it[k] && it[k].situacao !== "contestado").length;
    const fase = (FASES.find(x => x[0] === P.fase) || [P.fase, P.fase || "—"])[1];
    const agora = P.entrou_em ? (new Date() - d(P.entrou_em)) / 36e5 : null;
    // a escada: o que cada degrau conseguiu (o degrau do livro e o de cada achado)
    const cod = s => { const m = String(s || "").match(/degrau\s+([0-9P])/i) || String(s || "").match(/^\s*([0-9P])\s*·/); return m ? m[1].toUpperCase() : null; };
    const obt = {};
    (H.achados || []).forEach(a => { const c = a.escada && cod(a.escada.degrau); if (c) (obt[c] = obt[c] || []).push(dm(a.encontrado_em) + " · " + (a.escada.motor || a.motor) + (a.escada.fonte ? " · " + a.escada.fonte : "") + " → " + (a.decisao === "aceito" ? "achado aceito" : a.decisao || "achado")); });
    const cl = cod(D.escada); if (cl) (obt[cl] = obt[cl] || []).push("último acesso do livro · " + String(D.escada).split("·")[0].trim());
    const maior = Math.max(-1, ...Object.keys(obt).map(k => DEGRAUS.findIndex(x => x[0] === k)));
    const esc = DEGRAUS.map(([c, n], i) => { const ok = obt[c]; return `<div class="deg ${ok ? "ok" : "nao"}" style="margin-left:${i * 13}px"><span class="v ${ok ? "tl fort" : "cz"}">${c} · ${n}</span><span class="v ${ok ? "" : "cz"}">${ok ? E(ok.join(" · ").slice(0, 150)) : i > maior ? "não precisou" : "sem registro neste livro"}</span></div>`; }).join("");
    const linhas = FASES.filter(([k]) => k !== "arquivo" || t[k] != null).map(([k, n]) => { const h = t[k], atual = k === P.fase, w = h == null ? 0 : Math.max(1, Math.min(100, h / 120 * 100));
      const cor = atual ? "#E8952B" : h != null && h > META_H ? "#7B6CE0" : "#14A88C";
      return `<div class="esteira"><span class="v ${atual ? "am fort" : ""}">${n}${atual ? " ● agora" : h != null ? " ✓" : ""}</span><div class="trilho"><div style="width:${w}%;background:${cor}"></div><i class="meta"></i></div><span class="m ${atual ? "am" : h != null && h > META_H ? "vi" : "tl"}">${h == null ? "—" : horas(h)}</span></div>`; }).join("");
    const tl = tentativas(H).slice(-8).map(x => `<div class="v">${dm(x.em)} ${hm(x.em)}</div><div class="v ${x.cls} fort">${E(x.quem)}</div><div class="v">${E(x.txt)}</div>`).join("");
    return `<div class="lp2-pg branco"><div class="lp2-corpo">
      <div class="lin"><span class="cap">2 · Etapas cumpridas na coleta</span><span class="cap am">${E(fase)}${agora != null ? " · " + horas(agora) : ""}</span></div>
      <div class="placar"><div class="card"><div class="cap">Etapa atual</div><div class="m am g">${E(fase)}</div></div><div class="card"><div class="cap">Nesta etapa</div><div class="m g">${horas(agora)}</div></div>
        <div class="card"><div class="cap">Itens</div><div class="m g">${resol}/12</div></div><div class="card"><div class="cap">Tentativas</div><div class="m g">${nt} + ${chrome}</div></div></div>
      <div class="cap">Escada de acesso · o que cada degrau conseguiu</div><div class="escada">${esc}</div>
      <div class="cap">Esteira · horas gastas e meta (traço = ${META_H} h)</div><div class="esteiras">${linhas}</div>
      <div class="card tent"><div class="cap">Relatório de tentativas · Interceptador ${nt} · Chrome ${chrome}</div><div class="tab3">${tl || '<div class="v cz">nenhuma tentativa registrada</div>'}</div></div>
    </div></div>`;
  }

  // ---- página 3: o diário (datas centralizadas, hora de cada registro) e as duas peças
  const FIM_CHROME = dec => /descart/.test(dec) ? "Eliminou a oportunidade." : /encerrad|arquiv/.test(dec) ? "Arquivou a oportunidade." : /pendente/.test(dec) ? "Análise pendente." : "Inseriu os dados na oportunidade.";
  function diario(H) {
    const ent = [];
    const autorFase = { recepcao: ["Cartório", "car", "CA"], certificacao: ["Cartório", "car", "CA"], validacao: ["Cartório", "car", "CA"], preparacao: ["Rede neural", "cer", "RN"], farol: ["Farol", "cer", "FA"], arquivo: ["Cartório", "car", "CA"] };
    (H.relatorios || []).forEach(r => { const a = autorFase[r.fase]; if (!a) return; ent.push({ em: r.em, a, txt: (r.gerou || "") + (r.faltou ? " · faltou: " + r.faltou : "") }); });
    tentativas(H).filter(x => x.quem !== "Claude Chrome").forEach(x => ent.push({ em: x.em, a: x.quem === "Motor" ? ["Motor de origem", "mot", "MO"] : ["Interceptador", "int", "IN"], txt: x.txt }));
    (H.vereditos || []).forEach(v => { const ch = /chrome|externa/.test(v.origem || ""); ent.push({ em: v.em, a: ch ? ["Claude no Chrome", "chrome", "CC"] : ["Titular", "cmd", "TI"], txt: (v.decisao || "") + ": " + (v.motivo || ""), fim: ch ? FIM_CHROME(v.decisao || "") : null }); });
    (H.unioes || []).forEach(u => ent.push({ em: u.em, a: ["Comandante", "cmd", "CO"], txt: "Uniu " + u.livro_unido + ": " + (u.motivo || "") }));
    ent.sort((x, y) => String(x.em).localeCompare(String(y.em)));
    const ult = ent.slice(-9), antes = ent.length - ult.length;
    let html = antes > 0 ? `<div class="v cz centro">${antes} registro(s) anterior(es) no histórico</div>` : "", diaAtual = "";
    ult.forEach(x => { const dd = dia(x.em); if (dd !== diaAtual) { diaAtual = dd; html += `<div class="dia">${E(dd)}</div>`; }
      html += `<div class="ent${x.a[1] === "chrome" ? " ch" : ""}"><div class="av ${x.a[1]}">${x.a[2]}</div><div><div class="cap${x.a[1] === "chrome" ? " tl" : ""}">${E(x.a[0])} · ${hm(x.em)}</div><div class="v">${E(String(x.txt).slice(0, 220))}</div>${x.fim ? `<div class="v fort tl">${E(x.fim)}</div>` : ""}</div></div>`; });
    const leis = H.leis || [], prev = (H.previsoes || []).filter(p => p.proxima_abertura_prevista).slice(-1)[0];
    return `<div class="lp2-pg"><div class="lp2-corpo">
      <div class="cap">3 · Decisões sobre o livro</div>
      <div class="janela"><div class="barra"><span class="cap ac">Diário · quem escreveu</span><span class="cap cl">${ent.length} registros</span></div><div class="reg">${html || '<div class="v cz centro">sem registros</div>'}</div></div>
      <div class="pecas"><div class="peca"><span class="ic">§</span><div><div class="cap ac">Legislação aplicável</div><div class="v claro fort">${leis.length ? E(leis.map(l => l.lei_id + (l.papel ? " (" + l.papel + ")" : "")).join("; ").slice(0, 90)) : "Nenhuma lei ligada"}</div></div></div>
        <div class="peca"><span class="ic">↻</span><div><div class="cap ac">Próxima previsão</div><div class="v claro fort">${prev ? E(dmy(prev.proxima_abertura_prevista) + (prev.confianca != null ? " · confiança " + Math.round(prev.confianca * 100) + "%" : "")) : "Sem previsão"}</div></div></div></div>
    </div></div>`;
  }

  // ---- página 4: a oportunidade anterior (mesmo padrão da 1, em laranja) com o parecer
  function anterior(H) {
    const A = (H.anteriores || [])[0];
    if (!A) return ficha({ livro: { id: "", titulo: "Sem oportunidade anterior registrada" }, dados: {}, documentos: [], motores: [] },
      { passada: true, parecer: "Este livro não tem oportunidade anterior registrada. Quando uma edição for arquivada, os dados dela aparecem aqui e a análise preditiva passa a prever a próxima abertura." });
    const u = A.uniao || {}, it = itens(A), n = DOZE.filter(k => it[k] && it[k].situacao !== "contestado").length;
    const par = `Registro anterior «${E(A.livro.titulo)}», criado em ${E(dmy(A.livro.criado_em))}, com estrela ${E(A.livro.estrela || "sem")} e ${n} de 12 itens resolvidos. ` +
      (u.em ? `Unido a este livro em ${E(dmy(u.em))}: ${E(String(u.motivo || "").slice(0, 160))}.` : "");
    // 25/12/2026: a edição passada do próprio livro (a nova abriu nele mesmo)
    if (A.edicao) return ficha({ livro: A.livro, dados: A.dados || {}, itens: A.itens, documentos: [], motores: [] }, { passada: true,
      parecer: `Edição anterior «${E(A.livro.titulo)}»: as inscrições foram até ${E(dmy((A.dados || {}).inscricao_fim) || "data não registrada")}, com ${n} de 12 itens resolvidos. ` +
        `A edição atual abriu neste mesmo livro em ${E(dmy(A.edicao.abriu_a_atual_em))}.` });
    return ficha({ livro: A.livro, dados: A.dados || {}, itens: A.itens, documentos: [], motores: [] }, { passada: true, parecer: par });
  }

  // ---- o livro 3D com os textos reais por cima (titular, 02/11/2026): nada é desenhado nas texturas; a capa e as páginas
  // são elementos da página, nítidos, selecionáveis e atualizados, encaixados na capa e nas duas páginas do livro 3D
  async function ficheiro(o) {
    const ids = [o && o.id, o && o.livro_vinculado && (o.livro_vinculado.id || o.livro_vinculado), o && o.livro_id].filter(x => typeof x === "string" && x);
    for (const id of ids) { try { const r = await fetch("dados/cartorio/" + encodeURIComponent(id.replace(/[^A-Za-z0-9_.-]/g, "_")) + ".json?v=" + Date.now(), { cache: "no-store" }); if (r.ok) { const f = await r.json(); if (f && f.historia) return f; } } catch (e) {} }
    return o && o.historia ? o : null;
  }
  let atual = null, telas = [], camada = null, laco = 0, renova = 0, chave = "";
  const PW = 620, PH = 868;
  function montar(H) { telas = [capa(H), ficha(H), etapas(H, {}), diario(H), anterior(H)]; if (camada) pintar(true); }
  function criarCamada() {
    const dlg = document.querySelector(".lp-overlay .lp-dialog"); if (!dlg) return null;
    if (camada && camada.isConnected) return camada;
    camada = document.createElement("div"); camada.className = "lp2-camada";
    camada.innerHTML = '<div class="lp2-sobre lp2-sc"></div><div class="lp2-sobre lp2-se"></div><div class="lp2-sobre lp2-sd"></div>';
    dlg.appendChild(camada);
    camada.querySelector(".lp2-sc").addEventListener("click", () => { const st = window.LivroPopup._state; if (st.phase === "cover" || st.phase === "appear") window.LivroPopup.proxima(); });
    return camada;
  }
  let par = -1;
  function pintar(forca) {
    if (!camada) return; const st = window.LivroPopup._state, p = st.f < 0.5 ? 0 : 1;
    if (forca || p !== par) { par = p; camada.querySelector(".lp2-sc").innerHTML = telas[0];
      camada.querySelector(".lp2-se").innerHTML = telas[1 + p * 2]; camada.querySelector(".lp2-sd").innerHTML = telas[2 + p * 2]; }
  }
  function encaixa(el, q, mostra) {
    if (!q || !mostra) { el.style.visibility = "hidden"; return; }
    const s = Math.min(q.w / PW, q.h / PH);
    el.style.visibility = "visible"; el.style.transform = `translate(${q.x + (q.w - PW * s) / 2}px, ${q.y + (q.h - PH * s) / 2}px) scale(${s})`;
  }
  function quadro() {
    const LP = window.LivroPopup; if (!LP || !camada) return;
    const a = LP.areas(), st = LP._state;
    if (st.phase === "hidden") { camada.style.display = "none"; laco = 0; clearInterval(renova); return; }
    if (!a) { camada.style.display = "none"; laco = requestAnimationFrame(quadro); return; }   // 02/01/2027: na primeira vez o livro 3D ainda se monta; a camada espera por ele
    camada.style.display = ""; pintar(false);
    const capaVis = st.phase === "cover" || (st.phase === "appear" && st.a > 0.97);
    encaixa(camada.querySelector(".lp2-sc"), a.capa, capaVis);
    encaixa(camada.querySelector(".lp2-se"), a.esq, st.phase === "open"); encaixa(camada.querySelector(".lp2-sd"), a.dir, st.phase === "open");
    laco = requestAnimationFrame(quadro);
  }
  async function conteudo3D(o) {
    const f = await ficheiro(o); if (!f) return null;
    atual = o; montar(f.historia); chave = JSON.stringify(f.historia).length + ":" + (f.historia.passaporte || {}).entrou_em;
    const L = f.historia.livro || {}, D = f.historia.dados || {};
    setTimeout(() => { if (criarCamada()) { par = -1; pintar(true); cancelAnimationFrame(laco); laco = requestAnimationFrame(quadro); } }, 0);
    clearInterval(renova);   // os dados do livro se atualizam sozinhos enquanto ele está aberto
    renova = setInterval(async () => { const g = await ficheiro(atual); if (!g) return; const k = JSON.stringify(g.historia).length + ":" + (g.historia.passaporte || {}).entrou_em; if (k !== chave) { chave = k; montar(g.historia); } }, 60000);
    return { titulo: L.titulo, capaCor: "#0F1E3D",
      capa: { numero: L.id || "", titulo: L.titulo || "", periodo: D.inscricao_fim ? "Inscrições até " + dmy(D.inscricao_fim) : "", prazo: "", resumo: "", selo: "A.M.C. Jardim América", data: new Date().toISOString() },
      paginas: [{ cor: "#FBF7EE", texto: "" }, { cor: "#FFFFFF", texto: "" }, { cor: "#FBF7EE", texto: "" }, { cor: "#FBF1E6", texto: "" }] };
  }
  window.LivroPaginas = { conteudo3D, _paginas: H => [capa(H), ficha(H), etapas(H, {}), diario(H), anterior(H)] };
})();
