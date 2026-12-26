'use strict';
/* Núcleo do motor: cada quadro é função pura de t (segundos). Nada de CSS
   animation/transition — o renderizador busca qualquer t em qualquer ordem. */

const Q = new URLSearchParams(location.search);
const PORTRAIT = false;                   // o filme é 16:9; a adaptação vertical fica para depois
const W = 1920, H = 1080;
const LP = (l, p) => l;
/* 120 BPM: a batida tem meio segundo e o compasso, dois — a conta das cenas fica legível */
const BPM = 120, BEAT = 60 / BPM, BAR = BEAT * 4;
const bt = (bar, beat = 0) => bar * BAR + beat * BEAT;
let DUR = 0;                              // definido pela linha do tempo (timeline.js)
let STAGE_SCALE = 1;

/* Paleta: os tokens do próprio sistema (_tokens.css.html) mais um verde luminoso para o escuro */
const C = {
  verde: '#15803d', verdeTexto: '#146c37', verdeEscuro: '#0b5a2a', verdeClaro: '#e7f5ec',
  abyss: '#040d08', deep: '#07160e', night: '#0b2015', ink: '#1c1c1c', fraco: '#555555',
  glow: '#34d27b', glowHi: '#d9ffe8', acc: '#4ade80', mint: '#e7f5ec', paper: '#f4f7f5',
  muted: '#8fa398', border: '#d4d4d4', err: '#e0565b', amber: '#f2b544',
  // compat com funções herdadas
  teal: '#15803d', tealL: '#22a352', tealD: '#0b5a2a', navy: '#0b2015', cream: '#f4f7f5', text2: '#555555',
};

/* ---------- matemática ---------- */
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const prog = (t, a, b) => clamp((t - a) / (b - a));
const E = {
  lin: x => x,
  inQuad: x => x * x, outQuad: x => 1 - (1 - x) * (1 - x),
  inCubic: x => x * x * x, outCubic: x => 1 - Math.pow(1 - x, 3),
  inOutCubic: x => (x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  outQuart: x => 1 - Math.pow(1 - x, 4),
  outQuint: x => 1 - Math.pow(1 - x, 5),
  inOutQuint: x => (x < .5 ? 16 * x ** 5 : 1 - Math.pow(-2 * x + 2, 5) / 2),
  outExpo: x => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x)),
  inExpo: x => (x <= 0 ? 0 : Math.pow(2, 10 * x - 10)),
  inOutExpo: x => (x <= 0 ? 0 : x >= 1 ? 1 : x < .5 ? Math.pow(2, 20 * x - 10) / 2 : (2 - Math.pow(2, -20 * x + 10)) / 2),
  outBack: x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
  outBackS: s => x => 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2),
  inOutSine: x => -(Math.cos(Math.PI * x) - 1) / 2,
};
const ease = (t, a, b, fn = E.outExpo) => fn(prog(t, a, b));
/* mola amortecida: dt em segundos desde o gatilho */
function spring(dt, f = 2.6, z = .42) {
  if (dt <= 0) return 0;
  const w = 2 * Math.PI * f, wd = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * dt) * (Math.cos(wd * dt) + (z * w / wd) * Math.sin(wd * dt));
}
/* keyframes: [[t, valor, easeAteEsteKey], ...] — valor numérico */
function kf(t, keys) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, v1, fn] = keys[i];
    if (t <= t1) { const [t0, v0] = keys[i - 1]; return lerp(v0, v1, (fn || E.inOutCubic)(prog(t, t0, t1))); }
  }
  return keys[keys.length - 1][1];
}
function rng(seed) {
  let a = seed >>> 0;
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
function hex(c) { const n = parseInt(c.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
function mix(a, b, t) { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(lerp(v, B[i], t))).join(',')})`; }
/* pulso de batida: 1 no tempo da batida, decai */
function beatPulse(t, from = 0, to = DUR, k = 9) {
  if (t < from || t > to) return 0;
  const ph = (t - from) % BEAT;
  return Math.exp(-k * ph);
}

/* ---------- DOM ---------- */
const stage = document.getElementById('stage');
stage.style.width = W + 'px'; stage.style.height = H + 'px';
function div(cls, parent, html) {
  const e = document.createElement('div');
  if (cls) e.className = cls;
  if (html != null) e.innerHTML = html;
  (parent || stage).appendChild(e);
  return e;
}
function svgEl(tag, parent, attrs = {}) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function setS(e, k, v) {
  const c = e._c || (e._c = {});
  if (c[k] !== v) { c[k] = v; e.style[k] = v; }
}
function setA(e, k, v) {
  const c = e._a || (e._a = {});
  if (c[k] !== v) { c[k] = v; e.setAttribute(k, v); }
}
function show(e, on) { setS(e, 'display', on ? '' : 'none'); }
function op(e, v) { setS(e, 'opacity', String(Math.round(clamp(v) * 1000) / 1000)); }
function tr(e, s) { setS(e, 'transform', s); }
const r2 = v => Math.round(v * 100) / 100;
function rel(el, ref) {
  const a = el.getBoundingClientRect(), b = (ref || stage).getBoundingClientRect();
  return { x: (a.left - b.left) / STAGE_SCALE, y: (a.top - b.top) / STAGE_SCALE, w: a.width / STAGE_SCALE, h: a.height / STAGE_SCALE };
}

/* ---------- cues de som (lidos pelo gerador de áudio) ---------- */
const CUES = [];
function sfx(t, type, o = {}) { CUES.push({ t: Math.round(t * 10000) / 10000, type, ...o }); }

/* ---------- tipografia cinética ---------- */
function textBlock(parent, lines, o = {}) {
  const root = div('tb ' + (o.cls || ''), parent);
  let size = o.size || 120;
  root.style.fontSize = size + 'px';
  if (o.align) root.style.textAlign = o.align;
  const chars = [], words = [], lns = [];
  let accent = false;
  lines.forEach((line, li) => {
    const ln = div('ln', root), inner = div('lni', ln);
    lns.push(ln);
    line.split(' ').forEach(wt => {
      const w = document.createElement('span'); w.className = 'w'; inner.appendChild(w);
      const wo = { el: w, li, chars: [] }; words.push(wo);
      for (const ch of wt) {
        if (ch === '{') { accent = true; continue; }
        if (ch === '}') { accent = false; continue; }
        const c = document.createElement('span');
        c.className = 'c' + (accent ? ' acc' : '');
        c.textContent = ch; w.appendChild(c);
        const co = { el: c, li, wi: words.length - 1, i: chars.length };
        chars.push(co); wo.chars.push(co);
      }
    });
  });
  root.dataset.gate = lines.join(' ').replace(/[{}]/g, '');
  const tb = { root, chars, words, lines: lns, size, bx: 0, by: 0, w: 0, h: 0 };
  measure(tb);
  if (o.maxW && tb.w > o.maxW) { size = size * o.maxW / tb.w; root.style.fontSize = size + 'px'; tb.size = size; measure(tb); }
  if (o.x != null) place(tb, o.x, o.y, o.ax ?? .5, o.ay ?? .5);
  return tb;
}
function measure(tb) {
  tb.w = Math.max(...tb.lines.map(l => l.firstChild.offsetWidth));
  tb.h = tb.root.offsetHeight;
}
function place(tb, x, y, ax = .5, ay = .5) {
  tb.bx = x - ax * tb.w; tb.by = y - ay * tb.h; tb.ax = ax; tb.ay = ay;
  tb.root.style.width = tb.w + 'px';
  if (!tb.root.style.textAlign) tb.root.style.textAlign = ax === 0 ? 'left' : ax === 1 ? 'right' : 'center';
  tb.root.style.transformOrigin = `${ax * 100}% ${ay * 100}%`;
  tbT(tb);
}
function tbT(tb, dx = 0, dy = 0, s = 1, extra = '') {
  tr(tb.root, `translate(${r2(tb.bx + dx)}px,${r2(tb.by + dy)}px) scale(${r2(s * 1000) / 1000})${extra}`);
}
/* centro de um caractere no stage — chamar só na construção, antes de animar */
function charX(tb, co) { const r = rel(co.el); return r.x + r.w / 2; }

/* anima unidades (char|word|line) com entrada e saída por máscara/blur */
function animUnits(tb, t, inS, outS) {
  const by = (inS && inS.by) || 'char';
  const units = by === 'word' ? tb.words : by === 'line' ? tb.lines.map((l, li) => ({ el: l.firstChild, li })) : tb.chars;
  const n = units.length;
  units.forEach((u, i) => {
    let y = 0, x = 0, o = 1, bl = 0, s = 1, rot = 0;
    if (inS) {
      const idx = inS.rev ? n - 1 - i : i;
      const lag = inS.lineLag ? u.li * inS.lineLag : 0;
      const t0 = inS.t + idx * (inS.st ?? .02) + lag;
      const p = (inS.ease || E.outExpo)(prog(t, t0, t0 + (inS.d ?? .55)));
      y += (1 - p) * (inS.y ?? 1.05);
      x += (1 - p) * (inS.x ?? 0);
      if (inS.fade) o *= p;
      if (inS.blur) bl += (1 - p) * inS.blur;
      if (inS.s != null) s *= lerp(inS.s, 1, p);
      if (inS.rot) rot += (1 - p) * inS.rot;
      if (t < t0) o = inS.fade ? 0 : (inS.hideBefore ? 0 : o);
    }
    if (outS) {
      const idx = outS.rev ? n - 1 - i : i;
      const t0 = outS.t + idx * (outS.st ?? .015);
      const p = (outS.ease || E.inExpo)(prog(t, t0, t0 + (outS.d ?? .4)));
      y -= p * (outS.y ?? 1.05);
      x += p * (outS.x ?? 0);
      if (outS.fade) o *= 1 - p;
      if (outS.blur) bl += p * outS.blur;
    }
    tr(u.el, `translate(${r2(x)}em,${r2(y * 100) / 100}em)${s !== 1 ? ` scale(${r2(s)})` : ''}${rot ? ` rotate(${r2(rot)}deg)` : ''}`);
    op(u.el, o);
    setS(u.el, 'filter', bl > .05 ? `blur(${r2(bl)}px)` : 'none');
  });
}
/* "slam": bloco inteiro entra em escala com blur */
function slamVals(t, t0, o = {}) {
  const p = (o.ease || E.outExpo)(prog(t, t0, t0 + (o.d ?? .26)));
  return { s: lerp(o.from ?? 1.5, 1, p), blur: (1 - p) * (o.blur ?? 22), o: clamp(p * 3) };
}
function applyFx(e, o, blur) { op(e, o); setS(e, 'filter', blur > .05 ? `blur(${r2(blur)}px)` : 'none'); }

/* ---------- linha luminosa (o "rastro") ---------- */
function glowPath(svg, d, o = {}) {
  const g = svgEl('g', svg);
  const glow = svgEl('path', g, { d, fill: 'none', stroke: o.glow || C.glow, 'stroke-width': o.gw ?? 16, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', filter: 'url(#blur8)', opacity: o.go ?? .8 });
  const core = svgEl('path', g, { d, fill: 'none', stroke: o.core || C.glowHi, 'stroke-width': o.w ?? 4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
  const halo = svgEl('circle', g, { r: o.hr ? o.hr * 3 : 22, fill: C.glow, filter: 'url(#blur18)', opacity: .9 });
  const head = svgEl('circle', g, { r: o.hr ?? 7, fill: '#fff' });
  const gp = {
    g, glow, core, head, halo, len: core.getTotalLength(), samples: null,
    setD(d2) { setA(glow, 'd', d2); setA(core, 'd', d2); gp.len = core.getTotalLength(); gp.samples = null; },
    set(tail, hd, opac = 1, headOn = true) {
      const L = gp.len; tail = clamp(tail); hd = clamp(hd);
      const seg = Math.max(0, hd - tail) * L;
      for (const p of [glow, core]) { setA(p, 'stroke-dasharray', `${r2(seg)} ${r2(L * 2 + 10)}`); setA(p, 'stroke-dashoffset', r2(-tail * L)); }
      setA(g, 'opacity', r2(opac));
      const pt = core.getPointAtLength(hd * L);
      const vis = headOn && seg > .5 && hd < .999 ? 1 : 0;
      setA(head, 'cx', r2(pt.x)); setA(head, 'cy', r2(pt.y)); setA(head, 'opacity', vis);
      setA(halo, 'cx', r2(pt.x)); setA(halo, 'cy', r2(pt.y)); setA(halo, 'opacity', vis * .9);
      return pt;
    },
    /* fração de comprimento onde o caminho atinge x (primeira vez) */
    fracAtX(x) {
      if (!gp.samples) { gp.samples = []; for (let i = 0; i <= 400; i++) gp.samples.push(core.getPointAtLength(gp.len * i / 400).x); }
      const s = gp.samples; for (let i = 0; i < s.length; i++) if (s[i] >= x) return i / 400; return 1;
    },
  };
  return gp;
}
function newSvg(parent) { return svgEl('svg', parent, { class: 'layer', viewBox: `0 0 ${W} ${H}`, width: W, height: H, style: 'overflow:visible' }); }
/* tempo em que ease(prog(t,a,b)) atinge f */
function invEase(f, a, b, fn) { let lo = 0, hi = 1; for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (fn(m) < f) lo = m; else hi = m; } return a + (b - a) * (lo + hi) / 2; }

function cls(e, name, on) { const c = e._k || (e._k = {}); if (c[name] !== on) { c[name] = on; e.classList.toggle(name, on); } }
/* integra uma velocidade definida por keyframes lineares [[t, v], ...] de keys[0][0] até t */
function integ(t, keys) {
  let acc = 0;
  for (let i = 1; i < keys.length; i++) {
    const [t0, v0] = keys[i - 1], [t1, v1] = keys[i];
    if (t <= t0) break;
    const te = Math.min(t, t1), ve = lerp(v0, v1, (te - t0) / (t1 - t0));
    acc += (v0 + ve) / 2 * (te - t0);
  }
  const [tl, vl] = keys[keys.length - 1];
  if (t > tl) acc += vl * (t - tl);
  return acc;
}

/* ---------- cenas ---------- */
const SCENES = [];
function addScene(name, a, b, build) { SCENES.push({ name, a, b, build }); }


