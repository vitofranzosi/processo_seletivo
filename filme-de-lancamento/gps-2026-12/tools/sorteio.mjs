// Capturas do sorteio (Edital de sorteio do seed_demo, banco ps_gps_lancamento): a página pública de
// verificação e a tela da gestão. Uso: SISTEMA=http://localhost:8222 node tools/sorteio.mjs
import { BASE, navegador, contexto, gestao, capturar } from './sistema.mjs';
const b = await navegador();
let c = await contexto(b);
await c.page.goto(BASE + '/selecoes/');
const editais = await c.page.evaluate(() => [...document.querySelectorAll('a[href^="/selecoes/"]')].map(a => a.getAttribute('href')).filter(h => /^\/selecoes\/[0-9a-f-]{36}\/$/.test(h)));
let verificar = null;
for (const e of [...new Set(editais)]) { await c.page.goto(BASE + e); verificar = await c.page.evaluate(() => { const a = [...document.querySelectorAll('a[href*="/sorteio/"]')].find(a => /verificar/.test(a.getAttribute('href'))); return a ? a.getAttribute('href') : null; }); if (verificar) { console.log('edital do sorteio:', e); break; } }
if (verificar) { await c.page.goto(BASE + verificar); await capturar(c.page, 'sorteio_verificar'); }
await c.ctx.close();
c = await gestao(b, 'paulo.presidente');
await c.page.goto(BASE + '/gestao/minhas-etapas');
const links = await c.page.evaluate(() => [...document.querySelectorAll('main a[href*="/sorteio"]')].map(a => a.getAttribute('href')));
console.log('gestão:', links.slice(0, 3));
await b.close();
