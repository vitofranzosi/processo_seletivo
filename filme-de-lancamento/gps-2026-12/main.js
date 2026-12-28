'use strict';
/* Montagem das camadas, fundo, legendas, player de pré-visualização e API de render.
   Derivado do main.js do filme de 14/10/2026 (processo-seletivo-video). */
const RENDER = Q.has('render'), LEGENDAS = Q.get('legendas') === '1';
let FRAME = 0, FPS_R = 30, DUR_ = 0;
const bgC = document.createElement('canvas'); bgC.className = 'layer'; stage.appendChild(bgC);
const fx = div('layer'); fx.id = 'fx';
let bctx, gctx, grainC, grainTiles = [], legEl;

function drawBg(t) {
  const g = bctx, dpr = bgC.width / W;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (window.FUNDO) return window.FUNDO(t, g);        // a direção B pinta o próprio fundo
  const rg = g.createRadialGradient(W / 2, H * .5, 0, W / 2, H * .5, W * .78);
  rg.addColorStop(0, '#0f4a2d'); rg.addColorStop(.5, '#0c3b24'); rg.addColorStop(1, '#051a10');
  g.fillStyle = rg; g.fillRect(0, 0, W, H);
  // malha de pontos que deriva devagar: a "carta" por baixo da rota
  const sp = 54, ox = (t * 6) % sp, oy = (t * 3.5) % sp;
  g.fillStyle = 'rgba(160,235,190,.07)';
  for (let x = -sp + ox; x < W + sp; x += sp) for (let y = -sp + oy; y < H + sp; y += sp) g.fillRect(x - 1.1, y - 1.1, 2.2, 2.2);
}
function makeGrain() {
  const gw = W / 2, gh = H / 2; grainC.width = gw; grainC.height = gh; grainC.style.width = W + 'px'; grainC.style.height = H + 'px';
  const r = rng(99);
  for (let k = 0; k < 6; k++) { const id = gctx.createImageData(gw, gh), d = id.data; for (let i = 0; i < d.length; i += 4) { const v = r() * 255; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255; } grainTiles.push(id); }
}
let legAtual = null;
function drawLegenda(t) {
  if (!LEGENDAS) return;
  // a última que começou: duas legendas da mesma frase se sucedem sem intervalo, e vale a segunda
  const f = FALAS.findLast(f => t >= f.t - .05 && t < f.t + f.d + .35) || null;
  if (f !== legAtual) { legAtual = f; legEl.innerHTML = f ? `<span>${f.txt.replaceAll('\n', '<br>')}</span>` : ''; }
}
function renderFrame(t) {
  FRAME = Math.round(t * FPS_R);
  drawBg(t);
  for (const s of SCENES) { const vis = t >= s.a && t < s.b; show(s.root, vis); if (vis) s.update(t); }
  if (window.QUADRO) window.QUADRO(t);
  drawLegenda(t);
  op(fx, Math.min(prog(t, 0, .7), 1 - prog(t, DUR_ - .6, DUR_ - .05)));
  gctx.putImageData(grainTiles[FRAME % grainTiles.length], 0, 0);
}
async function init() {
  for (const f of ['850 100px Inter', '700 40px Inter', '500 40px Inter', '400 40px Inter']) await document.fonts.load(f);
  await document.fonts.ready;
  await carregarTelas();
  const dpr = RENDER ? (+Q.get('dpr') || 1) : Math.min(2, devicePixelRatio || 1);
  FPS_R = +Q.get('fps') || 30;
  bgC.width = W * dpr; bgC.height = H * dpr; bgC.style.width = W + 'px'; bgC.style.height = H + 'px'; bctx = bgC.getContext('2d');
  DUR = DUR_ = DURACAO;
  const camadaDasCenas = div('layer', fx), camadaDaRota = div('layer', fx);
  if (window.MONTAR) window.MONTAR(camadaDaRota);    // antes das cenas: na direção A elas leem os tempos da rota
  for (const s of SCENES) { s.root = div('layer scene', camadaDasCenas); s.root.dataset.scene = s.name; s.update = s.build(s.root, s); }
  legEl = div('', stage); legEl.id = 'legenda';
  const vig = div('layer'); vig.id = 'vig';
  grainC = document.createElement('canvas'); grainC.id = 'grain'; grainC.className = 'layer'; stage.appendChild(grainC);
  gctx = grainC.getContext('2d'); makeGrain();
  window.CUES = CUES.slice().sort((a, b) => a.t - b.t);
  window.renderFrame = renderFrame; window.DUR = DUR_; window.FALAS_ = FALAS;
  window.READY = true;
  if (!RENDER) startPlayer(); else renderFrame(+Q.get('t') || 0);
}
function startPlayer() {
  document.body.classList.add('preview');
  const hud = document.getElementById('hud'); hud.hidden = false;
  const fit = () => { STAGE_SCALE = Math.min(innerWidth / W, (innerHeight - 48) / H); stage.style.transform = `scale(${STAGE_SCALE})`; stage.style.marginBottom = (H * STAGE_SCALE - H) + 'px'; stage.style.marginRight = (W * STAGE_SCALE - W) + 'px'; };
  fit(); addEventListener('resize', fit);
  const audio = document.getElementById('audio'); audio.src = `out/mix-${DIRECAO}.wav`;
  const scrub = document.getElementById('scrub'), tc = document.getElementById('tc'), btn = document.getElementById('play');
  let t = +Q.get('t') || 0, playing = false, last = 0;
  const seek = v => { t = clamp(v, 0, DUR_ - .001); if (playing && audio.readyState > 1) audio.currentTime = t; };
  const toggle = () => { playing = !playing; btn.textContent = playing ? '❚❚' : '▶'; if (playing) { audio.currentTime = t; audio.play().catch(() => {}); } else audio.pause(); last = performance.now(); };
  scrub.max = DUR_; btn.onclick = toggle; scrub.oninput = () => seek(+scrub.value);
  addEventListener('keydown', e => { if (e.code === 'Space') { e.preventDefault(); toggle(); } if (e.code === 'ArrowRight') seek(t + (e.shiftKey ? 1 / 30 : 1)); if (e.code === 'ArrowLeft') seek(t - (e.shiftKey ? 1 / 30 : 1)); });
  const loop = now => { if (playing) { if (!audio.paused && audio.readyState > 1) t = audio.currentTime; else t += (now - last) / 1000; if (t >= DUR_) { t = 0; audio.currentTime = 0; } } last = now; renderFrame(t); scrub.value = t; tc.textContent = t.toFixed(2) + ' s'; requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
}
init();
