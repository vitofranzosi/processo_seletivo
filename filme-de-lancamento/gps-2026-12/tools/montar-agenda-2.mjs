// Segundo passo da agenda do C20: preencher automaticamente, aplicar e fotografar a grade montada.
// Uso: SISTEMA=http://localhost:8222 node tools/montar-agenda-2.mjs <edital> <etapa>
import { BASE, navegador, gestao, capturar } from './sistema.mjs';
const [E, ET] = process.argv.slice(2);
const b = await navegador(); const c = await gestao(b, 'treino.presidencia'); const p = c.page;
const R = `/gestao/editais/${E}/agenda-da-etapa/${ET}`;
const botoes = () => p.evaluate(() => [...document.querySelectorAll('main button, main a.botao')].map(e => e.innerText.trim().slice(0, 40)).filter(Boolean).slice(0, 30));
const clicar = async re => { const ok = await p.evaluate(src => { const rx = new RegExp(src); const e = [...document.querySelectorAll('main button, main a.botao, main a')].find(e => rx.test(e.innerText.trim())); if (e) e.click(); return !!e; }, re.source);
  await p.waitForTimeout(1500); await p.waitForLoadState('networkidle').catch(() => {}); return ok; };
await p.goto(BASE + R + '/montar');
console.log('preencher:', await clicar(/^Preencher automaticamente/), await botoes());
console.log('aplicar:', await clicar(/^Aplicar/), p.url().replace(BASE, ''));
await p.goto(BASE + R + '/montar'); await capturar(p, 'ag_montada');
await p.goto(BASE + R + '/conferir'); await capturar(p, 'ag_conferir'); console.log(await botoes());
await b.close();
