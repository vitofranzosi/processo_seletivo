// Capturas de UM momento do certame (banco e relógio em certame/.momento, servidor "filme-gps-certame").
// Uso: SISTEMA=http://localhost:8224 node tools/momento.mjs <momento> [filtro]
// Os identificadores e a sessão da candidata vêm de out/ids-<momento>.json (certame/momento.py).
// A sessão da gestão é aberta a cada tela: com o relógio deslocado ela dura segundos.
import fs from 'node:fs'; import path from 'node:path';
import { BASE, navegador, contexto, gestao, capturar } from './sistema.mjs';
import { ROOT } from './lib.mjs';
const [momento, filtro = ''] = process.argv.slice(2);
// IDS=<momento> lê os identificadores de outro momento: o mesmo banco, fotografado com outro relógio
const I = JSON.parse(fs.readFileSync(path.join(ROOT, `out/ids-${process.env.IDS || momento}.json`), 'utf8'));
const E = I.edital, H = I.pessoas.C01 || {}, [M1, M2] = I.marcos, ET = I.etapas;
const browser = await navegador();

async function abrir(quem, o = {}) {
  if (quem === 'publico') return contexto(browser, o);
  if (I.pessoas[quem]) { const c = await contexto(browser, o); await c.ctx.addCookies([{ name: 'sessionid', value: I.pessoas[quem].sessao, url: BASE }]); return c; }
  return gestao(browser, quem, [], o);
}
/* uma tela: entra, navega, prepara (opcional), fotografa; devolve o que `colhe` extrair da página */
async function tela(quem, nome, rota, o = {}) {
  if (filtro && !nome.includes(filtro) && !o.sempre) return null;
  let c, fruto = null;
  try {
    c = await abrir(quem, o);
    const r = await c.page.goto(BASE + rota);
    if (!r || r.status() >= 400) console.warn(`  ! ${nome}: HTTP ${r && r.status()} em ${rota}`);
    else {
      if (o.prep) await o.prep(c.page);
      if (o.colhe) fruto = await o.colhe(c.page);
      if (!o.semFoto) await capturar(c.page, `${momento}_${nome}`);
    }
  } catch (e) { console.warn(`  ! ${nome}: ${e.message.split('\n')[0]}`); }
  if (c) await c.ctx.close();
  return fruto;
}
const link = re => page => page.evaluate(src => { const rx = new RegExp(src); const a = [...document.querySelectorAll('a[href]')].find(a => rx.test(a.getAttribute('href'))); return a ? a.getAttribute('href') : null; }, re.source);
const links = re => page => page.evaluate(src => { const rx = new RegExp(src); return [...new Set([...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => rx.test(h)))]; }, re.source);
async function baixar(quem, rota, arquivo) {
  const c = await abrir(quem); const r = await c.page.request.get(BASE + rota);
  if (r.ok()) { const f = path.join(ROOT, 'capturas/pdf', arquivo); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, await r.body()); console.log(`  ✓ pdf/${arquivo}`); }
  else console.warn(`  ! ${arquivo}: HTTP ${r.status()} em ${rota}`);
  await c.ctx.close();
}
/* clica no primeiro botão ou link cujo texto casa, e espera a tela seguinte assentar */
const clicar = re => async page => {
  const ok = await page.evaluate(src => { const rx = new RegExp(src); const b = [...document.querySelectorAll('button, a.botao')].find(b => rx.test(b.textContent.trim().replace(/\s+/g, ' '))); if (b) b.click(); return !!b; }, re.source);
  if (!ok) throw new Error('botão não encontrado: ' + re.source);
  await page.waitForLoadState('networkidle'); await page.waitForTimeout(600);
};
const M = { mobile: true };
const PLANOS = {
  async rascunho() {
    await tela('ana.elaboradora', 'modelos', '/gestao/modelos-de-edital');
    for (const s of ['identificacao', 'perfis', 'cronograma', 'etapas', 'classificacao', 'revisao']) await tela('ana.elaboradora', 'c_' + s, `/gestao/editais/${E}/compor/${s}`);
    await baixar('ana.elaboradora', `/gestao/editais/${E}/previa/documento`, 'edital-previa.pdf');
  },
  /* os dois Editais nascidos de modelos do GPS (certame/modelos.py), e as etapas que faltavam do 900 */
  async rascunho2() {
    for (const s of ['inscricao', 'cronograma']) await tela('ana.elaboradora', 'c_' + s, `/gestao/editais/${E}/compor/${s}`);
    for (const [nome, id] of Object.entries(I.modelos)) for (const s of ['perfis', 'etapas', 'classificacao', 'revisao'])
      await tela('ana.elaboradora', `${nome}_${s}`, `/gestao/editais/${id}/compor/${s}`);
    await tela('ana.elaboradora', 'modelo_sorteio', '/gestao/modelos-de-edital/gps/ingresso-por-sorteio-com-reserva');
  },
  async f0() {
    await tela('publico', 'm_vitrine', '/selecoes/', M);
    await tela('publico', 'p_vitrine', '/selecoes/');
    await tela('publico', 'm_edital', `/selecoes/${E}/`, M);
    await tela('publico', 'm_acesso', '/selecoes/acesso', M);
    const pdf = await tela('publico', 'p_edital', `/selecoes/${E}/`, { colhe: link(/\.pdf/), sempre: true });
    if (pdf) await baixar('publico', pdf, 'edital.pdf');
    await tela('gustavo.gestor', 'g_edital', `/gestao/editais/${E}/`);
    await tela('demo.auditor', 'g_auditoria', `/gestao/editais/${E}/auditoria`);
  },
  /* a operação pelo esforço: o gesto do marco antes de classificar, e a conferência que o confirma */
  async f3() {
    await tela('paulo.presidente', 'marco', `/gestao/editais/${E}/marcos/${M1}/conducao`);
    await tela('paulo.presidente', 'marco_conferir', `/gestao/editais/${E}/marcos/${M1}/conducao`, { prep: clicar(/^Classificar as listas do marco/) });
  },
  /* os titulares ainda por convocar: o botão que confere e a página que confirma */
  async f8() {
    await tela('paulo.presidente', 'g_convocacao', `/gestao/editais/${E}/marcos/${M2}/convocacao`);
    await tela('paulo.presidente', 'g_convocar_conferir', `/gestao/editais/${E}/marcos/${M2}/convocacao`, { prep: clicar(/^Conferir antes de convocar as? \d+/) });
  },
  /* o banco de f0 com o relógio depois do fim das inscrições (28/11): a mesma página, já encerrada.
     Ninguém fechou nada: o prazo publicado venceu. Uso: IDS=f0 node tools/momento.mjs f0fim */
  async f0fim() {
    await tela('publico', 'p_edital', `/selecoes/${E}/`);
    await tela('publico', 'p_vitrine', '/selecoes/');
  },
  /* e o mesmo banco antes da abertura (13/11): a seleção publicada, com as inscrições por começar.
     Uso: IDS=f0 node tools/momento.mjs f0antes */
  async f0antes() {
    await tela('publico', 'p_vitrine', '/selecoes/');
  },
  async f1() {
    await tela('C01', 'h_comprovante', `/selecoes/inscricoes/${H.inscricao}/comprovante`, M);
    await tela('C01', 'h_acompanhamento', `/selecoes/inscricoes/${H.inscricao}/acompanhamento`, M);
    await tela('C01', 'h_inscricoes', '/selecoes/inscricoes/', M);
    await tela('gustavo.gestor', 'g_inscricoes', `/gestao/editais/${E}/inscricoes`);
  },
  async mesa() {
    await tela('joana.avaliadora', 'ficha', `/gestao/minhas-etapas/${E}/${ET.CUR}/inscricoes/${H.inscricao}`);
    // o diploma aberto no visualizador da própria Mesa: é o gesto de "Abrir" que a tela registra
    await tela('joana.avaliadora', 'ficha_doc', `/gestao/minhas-etapas/${E}/${ET.CUR}/inscricoes/${H.inscricao}`, { prep: async page => {
      await page.locator('span.entrega a.acao').first().click({ timeout: 8000 }); await page.waitForTimeout(4000); } });
  },
  /* a mesma tela numa janela mais baixa (1440 × 580): o visor acompanha a altura da janela, e assim o
     documento, os dados da inscrição e os documentos apresentados cabem num quadro só, sem corte */
  async mesa2() {
    await tela('joana.avaliadora', 'tela', `/gestao/minhas-etapas/${E}/${ET.CUR}/inscricoes/${H.inscricao}`, { h: 580, prep: async page => {
      await page.locator('span.entrega a.acao').first().click({ timeout: 8000 }); await page.waitForTimeout(4000); } });
  },
  async f4() {
    await tela('C01', 'h_acompanhamento', `/selecoes/inscricoes/${H.inscricao}/acompanhamento`, M);
    await tela('paulo.presidente', 'ordem_m1', `/gestao/editais/${E}/marcos/${M1}`);
  },
  async f9c() {
    await tela('C01', 'h_acompanhamento', `/selecoes/inscricoes/${H.inscricao}/acompanhamento`, M);
    await tela('C01', 'h_convocacao', `/selecoes/inscricoes/${H.inscricao}/convocacao`, M);
    await tela('paulo.presidente', 'g_convocacao', `/gestao/editais/${E}/marcos/${M2}/convocacao`);
  },
  async final() {
    await tela('C01', 'h_acompanhamento', `/selecoes/inscricoes/${H.inscricao}/acompanhamento`, M);
    await tela('C01', 'h_convocacao', `/selecoes/inscricoes/${H.inscricao}/convocacao`, M);
    await tela('paulo.presidente', 'centro', `/gestao/editais/${E}/`);
    await tela('paulo.presidente', 'ordem_m2', `/gestao/editais/${E}/marcos/${M2}`);
    await tela('paulo.presidente', 'convocacao', `/gestao/editais/${E}/marcos/${M2}/convocacao`);
    await tela('gustavo.gestor', 'inscricoes', `/gestao/editais/${E}/inscricoes`);
    const res = await tela('publico', 'p_edital', `/selecoes/${E}/`, { colhe: links(/\/selecoes\/resultados\/[0-9a-f-]+\/$/), sempre: true }) || [];
    console.log('  resultados públicos:', res.length);
    for (const [i, r] of res.entries()) { await tela('publico', `p_resultado_${i}`, r); await tela('publico', `m_resultado_${i}`, r, M); await baixar('publico', r + 'documento.pdf', `resultado-${i}.pdf`); }
    const recs = await tela('rita.julgadora', 'g_recursos', `/gestao/editais/${E}/recursos`, { colhe: links(/\/gestao\/recursos\/[0-9a-f-]+$/), sempre: true }) || [];
    for (const [i, r] of recs.entries()) await tela('rita.julgadora', `g_recurso_${i}`, r);
  },
  /* os relatórios (099 e 100): o do Edital e o consolidado da unidade. Uso: IDS=final node tools/momento.mjs rel */
  async rel() {
    await tela('gustavo.gestor', 'relatorio', `/gestao/editais/${E}/relatorio`);
    await tela('gustavo.gestor', 'visao', '/gestao/visao-geral');
    await tela('gustavo.gestor', 'consolidado_escolha', '/gestao/visao-geral/relatorio');
  },
};
await PLANOS[momento]();
await browser.close();
