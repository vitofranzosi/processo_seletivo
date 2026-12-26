// Capturas (3x) das telas reais que o filme usa. Uso: node capturas.mjs [filtro]
// O servidor é a entrada "filme-gps" do .claude/launch.json, sobre o banco ps_gps_lancamento.
import { BASE, navegador, contexto, gestao, capturar } from './sistema.mjs';

const filtro = process.argv[2] || '';
const D = process.env.EDITAL_EM_ELABORACAO || '9bd7c7af-3758-4d17-9565-4df2227233bb';   // 76/2027
const A = process.env.EDITAL_ABERTO || 'b02bb799-1117-4b59-acc5-918ccf60a85b';           // 01/2026
const LISTA = [
  // [persona, nome, rota, opções]
  ['publico', 'g_entrada', '/gestao/identificar', { full: false }],
  ['publico', 'p_vitrine', '/selecoes/', {}],
  ['publico', 'p_edital', `/selecoes/${A}/`, {}],
  ['movel', 'm_vitrine', '/selecoes/', {}],
  ['movel', 'm_edital', `/selecoes/${A}/`, {}],
  ['elaboradora', 'g_modelos', '/gestao/modelos-de-edital', {}],
  ['elaboradora', 'g_lista', '/gestao/', {}],
  ...['identificacao', 'perfis', 'cronograma', 'etapas', 'classificacao', 'revisao'].map(s => ['elaboradora', 'c_' + s, `/gestao/editais/${D}/compor/${s}`, {}]),
  ['gestor', 'g_visao', '/gestao/visao-geral', {}],
  ['gestor', 'g_agenda', '/gestao/agenda', {}],
  ['gestor', 'g_centro', `/gestao/editais/${A}/`, {}],
];
const browser = await navegador();
const ctxs = {};
const persona = async p => ctxs[p] ||= (
  p === 'publico' ? await contexto(browser) :
  p === 'movel' ? await contexto(browser, { mobile: true }) :
  p === 'elaboradora' ? await gestao(browser, 'ana.elaboradora', ['elaborador']) :
  await gestao(browser, 'gustavo.gestor', ['gestor']));
for (const [p, nome, rota, o] of LISTA) {
  if (filtro && !nome.includes(filtro)) continue;
  try {
    const { page } = await persona(p);
    const r = await page.goto(BASE + rota);
    if (!r || r.status() >= 400) { console.warn(`  ! ${nome}: HTTP ${r && r.status()} em ${rota}`); continue; }
    await capturar(page, nome, o);
  } catch (e) { console.warn(`  ! ${nome}: ${e.message.split('\n')[0]}`); }
}
await browser.close();
