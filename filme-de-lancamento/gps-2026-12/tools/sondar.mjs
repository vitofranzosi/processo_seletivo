// Sonda uma página da gestão: links, formulários e campos. Uso: node tools/sondar.mjs <quem> <rota> [regex de link]
import { BASE, navegador, gestao } from './sistema.mjs';
const [quem, rota, re = '.'] = process.argv.slice(2);
const b = await navegador(); const c = await gestao(b, quem, [], { dpr: 1 });
const r = await c.page.goto(BASE + rota); console.log('HTTP', r.status(), c.page.url().replace(BASE, ''));
console.log(JSON.stringify(await c.page.evaluate(src => ({
  links: [...new Set([...document.querySelectorAll('main a[href]')].map(a => a.getAttribute('href') + ' | ' + a.innerText.trim().slice(0, 50)).filter(h => new RegExp(src).test(h)))].slice(0, 30),
  forms: [...document.querySelectorAll('main form')].map(f => ({ action: f.getAttribute('action'), method: f.method, campos: [...f.querySelectorAll('input,select,textarea,button')].map(e => `${e.tagName.toLowerCase()}[${e.type || ''}] ${e.name}=${(e.value || '').slice(0, 30)} ${e.required ? '*' : ''} ${(e.innerText || '').trim().slice(0, 30)}`).slice(0, 24) })).slice(0, 6),
}), re), null, 1));
await b.close();
