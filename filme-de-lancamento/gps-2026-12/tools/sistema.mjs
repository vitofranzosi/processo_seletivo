// Acesso ao GPS rodando localmente (entrada "filme-gps" do .claude/launch.json, porta 8222) e
// fotografia das telas com o inventário de caixas de cada elemento — é por ele que as cenas acham
// o que enquadrar e destacar, sem estimar coordenada.
// Herdado de tools/sistema.mjs do filme de 14/10/2026; a entrada da gestão mudou desde então (075):
// o seletor de demonstração mora em /gestao/identificar/demonstracao.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';
import { chromePath } from './lib.mjs';

export const BASE = process.env.SISTEMA || 'http://localhost:8222';
const RAIZ = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');

export async function navegador() {
  // o Chromium completo, e não o headless shell: fontes e PDF embutido iguais aos de quem usa
  const cache = path.join(process.env.HOME, 'Library/Caches/ms-playwright');
  const dir = fs.readdirSync(cache).filter(d => /^chromium-\d+$/.test(d)).sort().at(-1);
  const exe = path.join(cache, dir, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
  return chromium.launch({ executablePath: fs.existsSync(exe) ? exe : chromePath(), args: ['--hide-scrollbars', '--font-render-hinting=none'] });
}

export async function contexto(browser, o = {}) {
  const { w = 1440, h = 900, dpr = 3, mobile = false } = o;
  const ctx = await browser.newContext({
    viewport: mobile ? { width: 390, height: 844 } : { width: w, height: h }, deviceScaleFactor: dpr, isMobile: mobile, hasTouch: mobile,
    locale: 'pt-BR', timezoneId: 'America/Sao_Paulo', storageState: o.storageState,
  });
  const page = await ctx.newPage();
  page.on('pageerror', e => console.error('[pageerror]', e.message));
  return { ctx, page };
}

/* gestão: entra pelo seletor de demonstração, com os papéis dados */
export async function gestao(browser, subject, papeis = [], o = {}) {
  const c = await contexto(browser, o);
  await c.page.goto(BASE + '/gestao/identificar/demonstracao');
  // as identidades do seed vêm como botões; a combinação livre fica num <details> fechado
  const sugerida = c.page.locator(`button[name=identidade_sugerida][value="${subject}"]`);
  if (await sugerida.count()) await Promise.all([c.page.waitForNavigation(), sugerida.first().click()]);
  else {
    await c.page.locator('details.avancado > summary').click();
    await c.page.fill('input[name=subject]', subject);
    for (const p of papeis) await c.page.check(`input[type=checkbox][name=papeis][value="${p}"]`);
    await Promise.all([c.page.waitForNavigation(), c.page.click('button.enviar-combinacao')]);
  }
  if (c.page.url().includes('/identificar')) throw new Error(`a entrada de ${subject} foi recusada: ${c.page.url()}`);
  return c;
}

/* fotografa a página e devolve o inventário de caixas (px CSS, coordenadas do documento) */
export async function capturar(page, nome, { full = true, maxH = 5200 } = {}) {
  await page.waitForLoadState('networkidle').catch(() => {});
  await page.evaluate(() => document.fonts.ready);
  const els = await page.evaluate(() => {
    const SEL = 'h1,h2,h3,h4,table,thead,tr,section,fieldset,form,article,nav,aside,header,ol,ul,dl,details,summary,figure,label,select,input,textarea,button,a,p,li,[class]';
    const out = [];
    for (const e of document.querySelectorAll(SEL)) {
      const r = e.getBoundingClientRect();
      if (r.width < 8 || r.height < 6) continue;
      const cs = getComputedStyle(e); if (cs.visibility === 'hidden' || cs.display === 'none') continue;
      const cls = e.className && typeof e.className === 'string' ? e.className : '';
      out.push([e.tagName.toLowerCase(), cls.slice(0, 60), (e.innerText || e.value || '').replace(/\s+/g, ' ').trim().slice(0, 90),
        Math.round(r.left + scrollX), Math.round(r.top + scrollY), Math.round(r.width), Math.round(r.height)]);
    }
    return out;
  });
  const d = await page.evaluate(() => ({ w: document.documentElement.clientWidth, h: document.documentElement.scrollHeight, vh: innerHeight, dpr: devicePixelRatio }));
  const h = full ? Math.min(d.h, maxH) : d.vh;
  const file = path.join(RAIZ, 'capturas', nome + '.png');
  fs.mkdirSync(path.dirname(file), { recursive: true });
  await page.screenshot({ path: file, clip: { x: 0, y: 0, width: d.w, height: h }, fullPage: full });
  const mf = path.join(RAIZ, 'capturas', 'manifest.json');
  const m = fs.existsSync(mf) ? JSON.parse(fs.readFileSync(mf, 'utf8')) : {};
  m[nome] = { src: `capturas/${nome}.png`, w: d.w, h, dpr: d.dpr, url: page.url().replace(BASE, ''), els };
  fs.writeFileSync(mf, JSON.stringify(m));
  console.log(`  ✓ ${nome} ${d.w}×${h} ${m[nome].url}`);
  return m[nome];
}
