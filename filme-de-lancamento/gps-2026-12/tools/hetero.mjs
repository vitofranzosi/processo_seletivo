// Capturas da verificação da autodeclaração (cenário C18, banco ps_gps_lancamento): a Etapa vista pela
// presidência e a ficha de um membro da banca. Uso: SISTEMA=http://localhost:8222 node tools/hetero.mjs <edital> <etapa>
import { BASE, navegador, gestao, capturar } from './sistema.mjs';
const [E, ET] = process.argv.slice(2);
const b = await navegador();
let c = await gestao(b, 'treino.presidencia');
await c.page.goto(BASE + `/gestao/editais/${E}/distribuicao/${ET}`); await capturar(c.page, 'het_etapa');
await c.page.goto(BASE + `/gestao/editais/${E}/distribuicao/${ET}/resultados`); await capturar(c.page, 'het_resultados');
await c.ctx.close();
for (const quem of ['treino.avaliacao1', 'treino.avaliacao2']) {
  c = await gestao(b, quem);
  await c.page.goto(BASE + `/gestao/minhas-etapas/${E}/${ET}`); await capturar(c.page, `het_mesa_${quem.slice(-1)}`);
  const fichas = await c.page.evaluate(() => [...document.querySelectorAll('main a[href*="/inscricoes/"]')].map(a => a.getAttribute('href')));
  console.log(quem, fichas.length, 'fichas');
  for (const [i, f] of [...new Set(fichas)].slice(0, 3).entries()) { await c.page.goto(BASE + f); await capturar(c.page, `het_ficha_${quem.slice(-1)}_${i}`); }
  await c.ctx.close();
}
await b.close();
