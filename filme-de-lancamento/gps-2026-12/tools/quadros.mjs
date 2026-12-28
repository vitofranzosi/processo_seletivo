// Fotografa instantes soltos do filme, para conferir a composição sem renderizar tudo.
// Uso: node quadros.mjs <pasta> t1 t2 ... [--legendas]
import path from 'node:path'; import fs from 'node:fs';
import { serve, launch } from './lib.mjs';
const args = process.argv.slice(2), leg = args.includes('--legendas');
const [dir, ...ts] = args.filter(a => a !== '--legendas');
fs.mkdirSync(dir, { recursive: true });
const { srv, base } = await serve(); const browser = await launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('[pageerror]', e.message)); page.on('console', m => { if (m.type() === 'error') console.error('[console]', m.text()); });
await page.goto(`${base}/index.html?render=1&dpr=1&d=${process.env.D || "f"}${process.env.V ? "&v=" + process.env.V : ""}${leg ? '&legendas=1' : ''}`);
await page.waitForFunction(() => window.READY === true, null, { timeout: 15000 });
for (const t of ts) { await page.evaluate(t => window.renderFrame(t), +t); await page.screenshot({ path: path.join(dir, `q_${(+t).toFixed(1).padStart(6, '0')}.jpg`), type: 'jpeg', quality: 88 }); }
await browser.close(); srv.close(); console.log('ok', ts.length);
