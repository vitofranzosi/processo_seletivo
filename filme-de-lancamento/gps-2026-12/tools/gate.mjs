// Gate de legibilidade.
//
// Mede, quadro a quadro, quanto tempo cada texto (elementos com data-gate) fica
// COMPLETO E PARADO na tela — todos os caracteres no lugar, opacos, sem blur,
// glitch ou flash, sem nada por cima e sem se mover — e exige um mínimo
// proporcional ao número de palavras:  mínimo = base + porPalavra × palavras.
// Conta a maior janela contínua de cada aparição (lacunas de até 2 quadros
// são toleradas), não a soma de pedaços.
//
// Uso: node gate.mjs [16x9|9x16|both] [--base=0.6] [--per-word=0.32] [--fps=60] [--fix]
//   --fix  escreve em holds.json os holds (speed ramps de 2 em 2 batidas) que
//          faltam para cada texto reprovado; rode o gate de novo para confirmar.
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, serve, launch, openPage } from './lib.mjs';

const args = process.argv.slice(2);
const opt = (k, d) => { const a = args.find(x => x.startsWith(`--${k}=`)); return a ? +a.split('=')[1] : d; };
const BASE = opt('base', .6), PER_WORD = opt('per-word', .32), FPS = opt('fps', 60);
const FIX = args.includes('--fix');
const which = args.find(a => !a.startsWith('--')) || 'both';
const ARS = which === 'both' ? ['16x9', '9x16'] : [which];
const MOVE = 90 / FPS;          // px por quadro (90 px/s no stage de 1080p) ainda conta como parado
const GAP = 2;

const words = l => l.split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;
const fmt = s => s.toFixed(2).padStart(6);

function reason(p, moving) {
  if (p.inside < .98) return 'fora da tela';
  if (p.flash >= .25) return 'flash';
  if (p.glitch) return 'glitch';
  if (p.blur >= .4) return 'blur';
  if (p.opa <= .95) return 'entrando/saindo';
  if (p.visible < .999) return 'coberto/mascarado';
  if (p.dim <= .9) return 'escurecido';
  if (moving) return 'em movimento';
  return null;
}

async function measure(browser, base, ar) {
  const page = await openPage(browser, base, { ar, dpr: 1 });
  const dur = await page.evaluate(() => window.DUR);
  const n = Math.floor(dur * FPS);
  const apps = [];            // aparições
  const live = new Map();     // label -> aparição corrente
  for (let i = 0; i < n; i++) {
    const r = i / FPS;
    const { c, probe } = await page.evaluate(rr => { window.renderFrame(rr); return { c: window.toComp(rr), probe: window.gateProbe() }; }, r);
    const seen = new Set();
    for (const p of probe) {
      seen.add(p.label);
      let a = live.get(p.label);
      if (!a || i - a.lastFrame > 3) {
        a = { label: p.label, words: words(p.label), start: r, frames: [], lastFrame: i, prev: null };
        apps.push(a); live.set(p.label, a);
      }
      let moving = false;
      if (a.prev && a.prev.length === p.pts.length) {
        for (let k = 0; k < p.pts.length; k++) {
          const [x0, y0, w0] = a.prev[k], [x1, y1, w1] = p.pts[k];
          if (Math.hypot(x1 - x0, y1 - y0) > MOVE || Math.abs(w1 - w0) > MOVE * .5) { moving = true; break; }
        }
      } else moving = !!a.prev;
      const why = p.ok ? reason({ ...p, inside: p.inside }, moving) : reason(p, moving) || 'outro';
      a.frames.push({ i, r, c, ok: !why, why });
      a.prev = p.pts; a.lastFrame = i; a.end = r;
    }
    for (const [l, a] of live) if (!seen.has(l)) a.prev = null;
  }
  await page.close();
  // maior janela contínua por aparição
  for (const a of apps) {
    let best = null, cur = null, gap = 0;
    for (const f of a.frames) {
      if (f.ok) {
        if (!cur) cur = { s: f, e: f }; else cur.e = f;
        gap = 0;
      } else if (cur) {
        if (++gap > GAP) { if (!best || cur.e.r - cur.s.r > best.e.r - best.s.r) best = cur; cur = null; gap = 0; }
      }
    }
    if (cur && (!best || cur.e.r - cur.s.r > best.e.r - best.s.r)) best = cur;
    a.have = best ? best.e.r - best.s.r + 1 / FPS : 0;
    a.run = best;
    a.need = BASE + PER_WORD * a.words;
    a.pass = a.have + 1e-6 >= a.need;
    const why = {};
    for (const f of a.frames) if (!f.ok) why[f.why] = (why[f.why] || 0) + 1;
    a.why = Object.entries(why).sort((x, y) => y[1] - x[1]).slice(0, 2).map(([k, v]) => `${k} ${(v / FPS).toFixed(2)}s`).join(', ');
    delete a.prev;
  }
  return { dur, apps: apps.filter(a => a.frames.length > 2) };
}

const { srv, base } = await serve();
const browser = await launch();
const results = {};
let fails = 0;
for (const ar of ARS) {
  const { dur, apps } = await measure(browser, base, ar);
  results[ar] = apps;
  console.log(`\n=== ${ar} · ${dur.toFixed(2)} s · mínimo = ${BASE}s + ${PER_WORD}s × palavras ===`);
  console.log('  início  parado  mínimo   texto');
  for (const a of apps) {
    if (!a.pass) fails++;
    console.log(`${a.pass ? '✓' : '✗'} ${fmt(a.start)} ${fmt(a.have)} ${fmt(a.need)}   ${a.label}${a.pass ? '' : `   ← ${a.why}`}`);
  }
}

if (FIX) {
  const file = path.join(ROOT, 'holds.json');
  const holds = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : [];
  const page = await openPage(browser, base, { dpr: 1 });
  const beat = await page.evaluate(() => window.BEAT);
  const dcOf = b => page.evaluate(bb => { const E = bb * BEAT, R = E / ((1 - HOLD_S) * HOLD_W); return R - E; }, b);
  // o mesmo texto nas duas proporções, ou textos lidos ao mesmo tempo, dividem
  // um hold: vale o MAIOR déficit da janela, nunca a soma
  const need = [];
  for (const ar of ARS) for (const a of results[ar]) {
    if (a.pass) continue;
    const beats = 2 * Math.ceil((a.need - a.have) / (2 * beat));
    const run = a.run, c0 = run ? run.s.c : a.frames[Math.floor(a.frames.length / 2)].c, c1 = run ? run.e.c : c0;
    const prev = need.find(h => c0 < h.c1 + .05 && c1 > h.c0 - .05);
    if (prev) { prev.beats = Math.max(prev.beats, beats); prev.c0 = Math.max(prev.c0, c0); prev.c1 = Math.min(prev.c1, c1) < prev.c0 ? prev.c0 : Math.min(prev.c1, c1); if (!prev.label.includes(a.label)) prev.label += ` + ${a.label}`; }
    else need.push({ label: a.label, beats, c0, c1 });
  }
  for (const h of need) {
    const dc = await dcOf(h.beats);
    const c = h.c0 + Math.max(.02, (h.c1 - h.c0 - dc) / 2);
    const same = holds.find(x => Math.abs(x.c - c) < .25);
    if (same) { same.beats += h.beats; same.label += ` + ${h.label}`; } else holds.push({ c: Math.round(c * 1000) / 1000, beats: h.beats, label: h.label });
    console.log(`+ hold ${h.beats} batidas em c=${c.toFixed(2)}  (${h.label})`);
  }
  holds.sort((a, b) => a.c - b.c);
  fs.writeFileSync(file, JSON.stringify(holds, null, 1) + '\n');
  await page.close();
}

await browser.close(); srv.close();
console.log(fails ? `\nREPROVADO: ${fails} aparição(ões) abaixo do mínimo` : '\nAPROVADO');
process.exitCode = fails ? 1 : 0;
