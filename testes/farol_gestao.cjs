// lê um pedido em JSON (stdin), roda o motor da gestão do Farol fora do navegador e devolve o resultado de cada chamada
const L = require("../eldorado/base/painel/pagina/farol.js"), M = require("../eldorado/base/painel/pagina/farol-motor.js");
let t = "";
process.stdin.on("data", (x) => (t += x)).on("end", async () => {
  const { G, prm, hoje, faz } = JSON.parse(t), S = {};
  const est = (x) => L.trazer({ perfil: { areas: [], experiencias: [], registros: {} }, docs: {}, projetos: [], casos: {}, ...(x || {}) });
  for (const [nome, f, a] of faz) {
    const E = est(a.est);
    if (f === "planos") S[nome] = M.planos(a.e, a.f, L.avaliar(a.e, a.f, prm, E, a.c || {}, hoje), E, a.c || {}, G, hoje);
    if (f === "chance") S[nome] = M.chance(a.e, a.f, L.avaliar(a.e, a.f, prm, E, a.c || {}, hoje), E, a.c || {}, G, hoje);
    if (f === "uteis") S[nome] = M.maisUteis(a.de, a.n, G);
    if (f === "obrigacoes") S[nome] = M.obrigacoes(a.e, a.f, a.c, G, hoje);
    if (f === "forca") S[nome] = M.forca(a.x, G);
    if (f === "questionario") S[nome] = M.questionario(E, G, hoje);
    if (f === "avisos") S[nome] = M.avisosDeResultado(a.casos, a.res, a.perfil, {});
    if (f === "agenda" || f === "ics") {
      const casos = Object.entries(E.casos).map(([id, c]) => ({ id, c, e: c.foto.e, f: c.foto.f, av: L.avaliar(c.foto.e, c.foto.f, prm, E, c, hoje) }));
      const ev = M.agenda({ est: E, G, casos, prm }, hoje);
      S[nome] = f === "ics" ? M.ics(ev, "Farol") : ev;
    }
    if (f === "papel") { const x = M.papeis(a.tipo, { est: E, G, casos: [] }, hoje, a.x || {}); S[nome] = { ...x, docx: Buffer.from(L.docx(x.titulo, x.blocos, x.papel)).toString("base64") }; }
    if (f === "zip") { const z = await M.abrirZip(L.zip(a.arquivos.map(([n, v]) => [n, new TextEncoder().encode(v)])).buffer); S[nome] = Object.fromEntries(Object.entries(z).map(([k, v]) => [k, new TextDecoder().decode(v)])); }
    if (f === "trazer") S[nome] = L.trazer(JSON.stringify(E));
  }
  process.stdout.write(JSON.stringify(S));
});
