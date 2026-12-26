// Exporta para out/cues.json os instantes de som que as cenas declaram (sfx) e as falas do roteiro,
// e grava as legendas (SRT e VTT) a partir das mesmas falas. Uso: node cues.mjs
import fs from 'node:fs'; import path from 'node:path';
import { ROOT, serve, launch } from './lib.mjs';
const { srv, base } = await serve(); const browser = await launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
page.on('pageerror', e => console.error('[pageerror]', e.message));
await page.goto(`${base}/index.html?render=1&dpr=1&d=${process.env.D || 'f'}`);
await page.waitForFunction(() => window.READY === true, null, { timeout: 20000 });
const data = await page.evaluate(() => ({ dur: window.DUR, cues: window.CUES, falas: window.FALAS_ }));
await browser.close(); srv.close();
const out = path.join(ROOT, 'out'); fs.mkdirSync(out, { recursive: true });
const D = process.env.D || 'f';
fs.writeFileSync(path.join(out, `cues-${D}.json`), JSON.stringify(data, null, 1));
const tc = (t, sep) => { const ms = Math.round(t * 1000), h = Math.floor(ms / 3600000), m = Math.floor(ms / 60000) % 60, s = Math.floor(ms / 1000) % 60;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}${sep}${String(ms % 1000).padStart(3, '0')}`; };
// a legenda sai 0,35 s depois da fala, ou antes, se a seguinte já começou
const fim = (f, i, todas) => Math.min(f.t + f.d + .35, todas[i + 1] ? todas[i + 1].t - .02 : Infinity);
fs.writeFileSync(path.join(ROOT, 'roteiro', D === 'f' ? 'legendas-filme.srt' : `legendas-demo-${D}.srt`), data.falas.map((f, i) => `${i + 1}\n${tc(f.t, ',')} --> ${tc(fim(f, i, data.falas), ',')}\n${f.txt}\n`).join('\n'));
fs.writeFileSync(path.join(ROOT, 'roteiro', D === 'f' ? 'legendas-filme.vtt' : `legendas-demo-${D}.vtt`), 'WEBVTT\n\n' + data.falas.map((f, i) => `${tc(f.t, '.')} --> ${tc(fim(f, i, data.falas), '.')}\n${f.txt}\n`).join('\n'));
console.log('cues', data.cues.length, 'falas', data.falas.length, 'dur', data.dur);
