// A prévia da classificação do Edital 900 em elaboração: abre o fragmento pela própria tela e fotografa.
// Uso: SISTEMA=http://localhost:8224 node tools/previa.mjs <edital>
import { BASE, navegador, gestao, capturar } from './sistema.mjs';
const b = await navegador(); const c = await gestao(b, 'ana.elaboradora'); const p = c.page;
await p.goto(BASE + `/gestao/editais/${process.argv[2]}/compor/classificacao`);
const alvos = await p.evaluate(() => [...document.querySelectorAll('main button, main a')].filter(e => /pr[ée]via|simul/i.test(e.innerText + (e.getAttribute('hx-get') || ''))).map(e => `${e.tagName}|${e.innerText.trim().slice(0, 50)}|${e.getAttribute('hx-get') || e.getAttribute('href') || ''}`));
console.log(alvos.slice(0, 8));
const ok = await p.evaluate(() => { const e = [...document.querySelectorAll('main button, main a')].find(e => /fragmentos\/previa-da-classificacao/.test(e.getAttribute('hx-get') || '') || /^(Ver a prévia|Simular|Prévia)/i.test(e.innerText.trim())); if (e) e.click(); return !!e; });
await p.waitForTimeout(2500); await p.waitForLoadState('networkidle').catch(() => {});
console.log('abriu:', ok); if (ok) await capturar(p, 'previa_classificacao');
await b.close();
