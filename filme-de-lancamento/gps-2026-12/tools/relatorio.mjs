// O Relatório Consolidado da unidade (100): escolhe os Editais de um ano e fotografa o relatório.
// Uso: SISTEMA=http://localhost:8223 node tools/relatorio.mjs <nome da captura> <ano>
import { BASE, navegador, gestao, capturar } from './sistema.mjs';
const [nome = 'rel_consolidado', ano = '2026'] = process.argv.slice(2);
const browser = await navegador();
const { page, ctx } = await gestao(browser, 'gustavo.gestor', ['gestor']);
await page.goto(BASE + '/gestao/visao-geral/relatorio');
await page.selectOption('select[name=ano]', ano).catch(e => console.warn('  ! ano:', e.message.split('\n')[0]));
await Promise.all([page.waitForLoadState('networkidle'), page.getByRole('button', { name: 'Aplicar' }).click()]);
await capturar(page, nome + '_escolha');
await Promise.all([page.waitForNavigation(), page.getByRole('button', { name: 'Ver relatório' }).click()]);
console.log('  em', page.url());
await capturar(page, nome);
await ctx.close(); await browser.close();
