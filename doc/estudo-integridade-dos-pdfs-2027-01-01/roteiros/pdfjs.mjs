// Desenha as páginas pelo pdf.js, o motor do Firefox.
// uso: node pdfjs.mjs <node_modules> <saída> <largura> <altura> <máximo de páginas> < lista
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import { createInterface } from "node:readline";
const [raiz, saida, L, A, maximo] = process.argv.slice(2);
const require = createRequire(raiz + "/");
const { createCanvas } = require("@napi-rs/canvas");
const pdfjs = await import(raiz + "/pdfjs-dist/legacy/build/pdf.mjs");
const largura = +L, altura = +A;
process.on("unhandledRejection", () => {});
for await (const linha of createInterface({ input: process.stdin })) {
  const [id, caminho] = linha.split("\t");
  let r = { abre: false, paginas: 0 };
  const tarefa = pdfjs.getDocument({
    data: new Uint8Array(readFileSync(caminho)), verbosity: 0,
    standardFontDataUrl: raiz + "/pdfjs-dist/standard_fonts/",
    wasmUrl: raiz + "/pdfjs-dist/wasm/", cMapUrl: raiz + "/pdfjs-dist/cmaps/",
  });
  try {
    const doc = await tarefa.promise;
    r = { abre: true, paginas: doc.numPages };
    const tudo = [];
    for (let i = 1; i <= Math.min(doc.numPages, +maximo); i++) {
      const tela = createCanvas(largura, altura);
      const c = tela.getContext("2d");
      c.fillStyle = "#fff"; c.fillRect(0, 0, largura, altura);
      try {
        const p = await doc.getPage(i);
        const v = p.getViewport({ scale: 1 });
        const viewport = p.getViewport({ scale: largura / v.width });
        await p.render({ canvasContext: c, viewport }).promise;
      } catch (e) { r.erroNaPagina = String(e).slice(0, 80); }
      const d = c.getImageData(0, 0, largura, altura).data;
      const cinza = Buffer.alloc(largura * altura);
      for (let k = 0; k < cinza.length; k++)
        cinza[k] = (d[4 * k] * 299 + d[4 * k + 1] * 587 + d[4 * k + 2] * 114) / 1000;
      tudo.push(cinza);
    }
    writeFileSync(`${saida}/${id}.bin`, Buffer.concat(tudo));
  } catch (e) { r.erro = `${e.name}: ${e.message}`.slice(0, 90); r.senha = e.name === "PasswordException"; }
  try { await tarefa.destroy(); } catch {}
  console.log(`${id}\t${JSON.stringify(r)}`);
}
process.exit(0);
