// Capturas do assistente de dúvidas na página pública do Edital (074), no computador e no celular.
// Só o percurso das perguntas SUGERIDAS, que não chama o modelo: a resposta é montada dos dados do
// Edital. A pergunta livre chama o serviço de IA configurado, e este roteiro não a faz.
// Uso: SISTEMA=http://localhost:8223 node tools/assistente.mjs <edital>
import { BASE, navegador, contexto, capturar } from './sistema.mjs';
const E = process.argv[2];
const b = await navegador();
const noPainel = p => p.evaluate(() => [...document.querySelectorAll('#pd-painel button, #pd-painel a, #pd-painel summary')].map(e => `${e.tagName}|${e.name || ''}=${(e.value || '').slice(0, 24)}|${e.innerText.trim().slice(0, 60)}`).slice(0, 30));
const clicar = async (p, re) => { const ok = await p.evaluate(src => { const rx = new RegExp(src, 'i'); const e = [...document.querySelectorAll('#pd-painel button, #pd-painel a, #pd-painel summary')].find(e => rx.test(e.innerText.trim())); if (e) e.click(); return !!e; }, re.source); await p.waitForTimeout(2200); await p.waitForLoadState('networkidle').catch(() => {}); return ok; };
for (const [sufixo, o] of [['', {}], ['_m', { mobile: true }]]) {
  const c = await contexto(b, o); const p = c.page;
  await p.goto(BASE + `/selecoes/${E}/?painel=1`); await p.waitForTimeout(800);
  await capturar(p, 'ia_inicio' + sufixo, { full: false });
  if (!sufixo) console.log(await noPainel(p));
  console.log('pergunta:', await clicar(p, /^Que documentos preciso enviar/)); if (!sufixo) console.log(await noPainel(p));
  await capturar(p, 'ia_pergunta' + sufixo, { full: false });
  const opcao = await p.evaluate(() => { const e = [...document.querySelectorAll('#pd-painel form button[type=submit], #pd-painel form button:not([type])')].find(e => /Especializa|Ampla|inscri/i.test(e.innerText)); if (e) e.click(); return e ? e.innerText.trim().slice(0, 50) : null; });
  await p.waitForTimeout(2200); await p.waitForLoadState('networkidle').catch(() => {});
  console.log('opção:', opcao); if (!sufixo) console.log(await noPainel(p));
  await capturar(p, 'ia_resposta' + sufixo, { full: false });
  console.log('fontes:', await clicar(p, /^Consultar fontes|^Ver fontes|fontes/)); await capturar(p, 'ia_fontes' + sufixo, { full: false });
  await c.ctx.close();
}
await b.close();
