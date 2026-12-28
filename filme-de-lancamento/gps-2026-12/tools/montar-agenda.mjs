// Monta, pela própria interface, a agenda de entrevistas do cenário C20 (banco ps_gps_lancamento),
// seguindo o guia da equipe: configurar, acrescentar um dia, salvar, preencher e aplicar.
// Uso: SISTEMA=http://localhost:8222 node tools/montar-agenda.mjs <edital> <etapa>
import { BASE, navegador, gestao, capturar } from './sistema.mjs';
const [E, ET] = process.argv.slice(2);
const b = await navegador(); const c = await gestao(b, 'treino.presidencia'); const p = c.page;
const R = `/gestao/editais/${E}/agenda-da-etapa/${ET}`;
const botoes = () => p.evaluate(() => [...document.querySelectorAll('main button, main a.botao, main a.acao')].map(e => `${e.tagName}:${e.name || ''}=${e.value || ''}:${e.innerText.trim().slice(0, 40)}`).slice(0, 40));
// o clique vai por script: o painel fixo da tela cobre parte dos botões, e o clique por coordenada não chega
// (e a tela troca fragmentos por htmx: não há navegação a esperar, só a rede assentar)
const ir = async sel => { await p.evaluate(s => document.querySelector(s).click(), sel); await p.waitForTimeout(1200); await p.waitForLoadState('networkidle').catch(() => {}); };
await p.goto(BASE + R + '/configurar');
await p.check('input[name=forma][value=REMOTA]');
await p.fill('input[name=duracao]', '20'); await p.fill('input[name=intervalo]', '10');
await p.fill('input[name="banca-0-acesso"]', 'https://conferencia.exemplo.test/banca-1');
await p.fill('textarea[name=orientacoes]', 'Entre na sala cinco minutos antes do seu horário, com um documento de identidade em mãos.');
await ir('button[name=acao][value=acrescentar-dia]');
await ir('button[name=acao][value=calcular]');
await capturar(p, 'ag_configurar');
await ir('button[name=acao][value=salvar]');
console.log('depois de salvar:', p.url().replace(BASE, '')); console.log(await botoes());
await b.close();
