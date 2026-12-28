// Sonda: papéis oferecidos pelo seletor e Editais do banco de demonstração.
import { BASE, navegador, contexto } from './sistema.mjs';
const b = await navegador();
const { page } = await contexto(b, { dpr: 1 });
await page.goto(BASE + '/gestao/identificar/demonstracao');
console.log(await page.evaluate(() => ({
  papeis: [...document.querySelectorAll('input[type=checkbox][name=papeis]')].map(e => e.value),
  sugeridas: [...document.querySelectorAll('button[name=identidade_sugerida]')].map(e => e.value + ' | ' + e.innerText.replace(/\s+/g, ' ').slice(0, 60)),
})));
await b.close();
