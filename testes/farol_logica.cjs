// lê um pedido em JSON (stdin), roda a decisão do Farol fora do navegador e devolve o resultado
const F = require("../eldorado/base/painel/pagina/farol.js");
let t = "";
process.stdin.on("data", (x) => (t += x)).on("end", () => {
  const { e, caso, prm, est, c, hoje } = JSON.parse(t);
  const av = F.avaliar(e, caso, prm, est, c, hoje), cs = F.conselho(e, caso, av, est, hoje), L = F.pecas(e, caso, av, cs, est, c, prm, hoje);
  let recusou = false;
  try { F.trazer("[1,2]"); } catch (x) { recusou = true; }
  process.stdout.write(JSON.stringify({ cad: (prm.cadastros || []).map((k) => ({ id: k.id, ...F.cadastroPermanente(k, prm, est, hoje) })), registros: F.REGISTROS.map((x) => x[0]), av, cs, cron: F.cronograma(e, c, prm, hoje), contas: F.contas(caso, c), recusou, etapas: F.etapas(av, c, est),
    orc: F.orcamento("Som | 2 | 1.500,00\nLanche | 100 | 12,50\nBanner | 1 |"),
    pecas: L.map((x) => ({ pasta: x.pasta, nome: x.nome, pendencias: x.pendencias, docx: Buffer.from(F.docx(x.titulo, x.blocos, x.papel)).toString("base64") })) }));
});
