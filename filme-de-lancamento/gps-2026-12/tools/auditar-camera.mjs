// Audita os enquadramentos do filme em movimento: percorre a linha do tempo a cada `passo` segundos,
// com as legendas ligadas, e mede o que está no quadro pela geometria do próprio palco (as caixas que
// o navegador desenhou), incluindo os estados intermediários de toda animação. Não julga: lista os
// candidatos, para alguém olhar o quadro. O que ele mede:
//   · fora      — a câmera de uma tela passa da borda da captura (apareceria branco que não é da página);
//   · marca     — um destaque aceso que a borda da sua tela ou do quadro corta;
//   · sob       — um destaque aceso debaixo do rótulo ou da legenda;
//   · rotulo    — o rótulo em cima de uma tela;
//   · legenda   — a legenda em cima de um cartão ou da janela do documento (nos aparelhos das
//                 passagens e no celular grande é só informação: `legenda-aparelho`);
//   · seguro    — frase do filme fora da margem de segurança de 5%;
//   · movimento — por tela, quanto tempo a câmera fica parada, deriva ou anda.
// Grava também `cartoes`: cada tela parada, com a caixa no quadro e o intervalo em que aparece — é a
// lista que tools/tinta-na-borda.py usa para procurar, nos quadros do arquivo renderizado, texto
// atravessado pela borda do cartão.
// Uso: node tools/auditar-camera.mjs [saida.json] [passo=0.1]
import fs from 'node:fs';
import { serve, launch } from './lib.mjs';
const [saida = 'out/auditoria-camera.json', passoS = '0.1'] = process.argv.slice(2), passo = +passoS;
const { srv, base } = await serve(); const browser = await launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('[pageerror]', e.message));
await page.goto(`${base}/index.html?render=1&dpr=1&d=f&legendas=1`);
await page.waitForFunction(() => window.READY === true, null, { timeout: 30000 });
const dur = await page.evaluate(() => window.DUR);

const amostra = t => page.evaluate(t => {
  window.renderFrame(t);
  const W = 1920, H = 1080;
  const nomeDe = {}; for (const [k, v] of Object.entries(SHOTS)) nomeDe[new URL(v.src, location.href).pathname] = k;
  const opac = el => { let o = 1; for (let e = el; e && e.id !== 'stage'; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.display === 'none') return 0; o *= +cs.opacity; } return o; };
  const ret = el => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(v => Math.round(v * 10) / 10); };
  const corta = (a, b) => !(a[0] + a[2] <= b[0] + 1 || b[0] + b[2] <= a[0] + 1 || a[1] + a[3] <= b[1] + 1 || b[1] + b[3] <= a[1] + 1);
  const contem = (a, b, f = 2) => b[0] >= a[0] - f && b[1] >= a[1] - f && b[0] + b[2] <= a[0] + a[2] + f && b[1] + b[3] <= a[1] + a[3] + f;
  const rotulos = [...document.querySelectorAll('.rotulo-de-capacidade')].filter(e => opac(e) > .6).map(ret);
  const leg = document.querySelector('#legenda span'), legenda = leg ? ret(leg) : null;
  const achados = [], telas = [];
  for (const el of document.querySelectorAll('.tela')) {
    if (opac(el) < .85 || (el.style.filter && el.style.filter !== 'none')) continue;   // sob o véu de uma frase, a tela está desfocada: não conta
    const cam = el.querySelector('.camera'), m = /scale\(([\d.]+)\) translate\((-?[\d.]+)px, ?(-?[\d.]+)px\)/.exec(cam.style.transform); if (!m) continue;
    const k = +m[1], x = -m[2], y = -m[3], bw = parseFloat(el.style.width), bh = parseFloat(el.style.height);
    const nome = nomeDe[new URL(cam.querySelector('img').src).pathname], s = SHOTS[nome], R = ret(el), cena = el.closest('.scene').dataset.scene;
    const aparelho = el.closest('.celular, .monitor'), modo = aparelho ? (aparelho.classList.contains('celular') ? 'celular' : 'monitor') : el.classList.contains('cartao') ? 'cartao' : el.classList.contains('janela') ? 'janela' : 'cheia';
    if (x < -1 || y < -1 || x + bw / k > s.w + 1 || y + bh / k > s.h + 1) achados.push(['fora', nome, `a câmera passa da captura: ${[Math.round(x), Math.round(y), Math.round(x + bw / k - s.w), Math.round(y + bh / k - s.h)]}`]);
    const noQuadro = [Math.max(R[0], 0), Math.max(R[1], 0), Math.min(R[0] + R[2], W) - Math.max(R[0], 0), Math.min(R[1] + R[3], H) - Math.max(R[1], 0)];
    for (const r of rotulos) if (corta(r, R)) achados.push(['rotulo', nome, 'o rótulo cobre a tela']);
    if (legenda && corta(legenda, R)) achados.push([aparelho ? 'legenda-aparelho' : 'legenda', nome, 'a legenda cobre a tela']);
    for (const mk of cam.querySelectorAll('.marca')) {
      if (+mk.style.opacity < .6) continue;
      const q = ret(mk);
      if (!contem(noQuadro, q, 6)) achados.push(['marca', nome, `destaque cortado pela borda (${q.map(Math.round)})`]);
      for (const r of rotulos) if (corta(q, r)) achados.push(['sob', nome, 'destaque sob o rótulo']);
      if (legenda && corta(q, legenda)) achados.push(['sob', nome, 'destaque sob a legenda']);
    }
    telas.push({ cena, cap: nome, modo, cam: [x, y, bw / k].map(v => Math.round(v * 10) / 10), k, R });
  }
  // os recortes e o painel do assistente não são `.tela`: entram pela caixa e pelos seus destaques
  for (const el of document.querySelectorAll('.recorte-de-tela, .painel-ia')) {
    if (opac(el) < .85) continue;
    const R = ret(el), cena = el.closest('.scene').dataset.scene;
    for (const r of rotulos) if (corta(r, R)) achados.push(['rotulo', cena, 'o rótulo cobre o recorte']);
    if (legenda && corta(legenda, R)) achados.push(['legenda', cena, 'a legenda cobre o recorte']);
    for (const mk of el.querySelectorAll('.marca-ia')) { if (+mk.style.opacity < .6 && mk.style.opacity !== '') continue; const q = ret(mk); if (!contem(R, q, 8)) achados.push(['marca', cena, 'destaque cortado pelo recorte']); if (legenda && corta(q, legenda)) achados.push(['sob', cena, 'destaque sob a legenda']); }
    telas.push({ cena, cap: el.className.split(' ')[0], modo: 'recorte', cam: [0, 0, 1], k: 1, R });
  }
  const seguro = [];
  for (const tb of document.querySelectorAll('.tb')) {
    if (opac(tb) < .6) continue;
    for (const u of tb.querySelectorAll('.w, .c')) {
      if (u.querySelector('.c') || +getComputedStyle(u).opacity < .9) continue;
      const r = u.getBoundingClientRect(); if (r.width && (r.left < 96 || r.right > W - 96 || r.top < 54 || r.bottom > H - 54)) { seguro.push(tb.textContent.slice(0, 50)); break; }
    }
  }
  return { telas, achados, seguro };
}, t);

const linhas = [], tomadas = new Map(), cartoes = new Map();
for (let i = 0; i * passo < dur; i++) {
  const t = Math.round(i * passo * 100) / 100, a = await amostra(t);
  for (const T of a.telas) {
    if (T.modo === 'cartao' || T.modo === 'recorte') {
      const ch = `${T.cena}|${T.cap}|${T.R.map(Math.round)}`, c = cartoes.get(ch);
      if (c) c.ate = t; else cartoes.set(ch, { cena: T.cena, cap: T.cap, modo: T.modo, caixa: T.R, de: t, ate: t });
    }
    if (T.modo === 'celular' || T.modo === 'monitor' || T.modo === 'recorte') continue;
    const chave = `${T.cena}|${T.cap}|${T.modo}|${T.modo === 'cartao' ? T.R.map(Math.round) : ''}`; let tk = tomadas.get(chave);
    if (tk && t - tk.fim > passo * 1.5) { tomadas.set(`${chave}|${tk.de}`, tk); tk = null; }
    if (!tk) { tk = { cena: T.cena, cap: T.cap, modo: T.modo, de: t, cam0: T.cam, deriva: 0, anda: 0, parada: 0, vmax: 0 }; tomadas.set(chave, tk); }
    else {
      // velocidade no quadro: deslocamento da imagem, em px de 1080p por segundo, somado ao que a ampliação desloca na borda
      const dx = (T.cam[0] - tk.ult[0]) * T.k, dy = (T.cam[1] - tk.ult[1]) * T.k, dz = Math.abs(Math.log(T.cam[2] / tk.ult[2])) * 960, v = (Math.hypot(dx, dy) + dz) / passo;
      if (v < 1.5) tk.parada += passo; else if (v < 45) tk.deriva += passo; else tk.anda += passo; tk.vmax = Math.max(tk.vmax, v);
    }
    tk.fim = t; tk.ult = T.cam; tk.cam1 = T.cam;
  }
  for (const [tipo, cap, o] of a.achados) linhas.push({ t, cap, tipo, o });
  for (const s of a.seguro) linhas.push({ t, cap: '', tipo: 'seguro', o: s });
}
await browser.close(); srv.close();

// junta as ocorrências iguais em intervalos
const grupos = [];
for (const l of linhas) { const g = grupos.findLast(g => g.tipo === l.tipo && g.cap === l.cap && g.o === l.o && l.t - g.ate <= passo * 2.5); if (g) g.ate = l.t; else grupos.push({ ...l, de: l.t, ate: l.t }); }
const achados = grupos.map(g => ({ tipo: g.tipo, de: g.de, ate: g.ate, cap: g.cap, o: g.o })).sort((a, b) => a.de - b.de);
const tk = [...tomadas.values()].sort((a, b) => a.de - b.de).map(k => ({ cena: k.cena, cap: k.cap, modo: k.modo, de: k.de, ate: k.fim, cam0: k.cam0, cam1: k.cam1,
  parada: +k.parada.toFixed(1), deriva: +k.deriva.toFixed(1), anda: +k.anda.toFixed(1), vmax: Math.round(k.vmax) }));
fs.writeFileSync(saida, JSON.stringify({ passo, dur, tomadas: tk, cartoes: [...cartoes.values()], achados }, null, 1));
const mmss = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
const paradas = tk.filter(k => k.deriva + k.anda < .15).length;
console.log(`\n== telas (${tk.length}; ${paradas} paradas, ${tk.length - paradas} com movimento) ==`);
for (const k of tk) if (k.deriva + k.anda >= .15) console.log(`${mmss(k.de)}–${mmss(k.ate)}  ${k.modo.padEnd(6)} ${k.cap.padEnd(28)} ${String(k.cam0).padEnd(18)} → ${String(k.cam1).padEnd(18)} parada ${k.parada}s · deriva ${k.deriva}s · anda ${k.anda}s · vmax ${k.vmax}`);
const conta = {}; for (const g of achados) conta[g.tipo] = (conta[g.tipo] || 0) + 1;
console.log(`\n== achados (${achados.length}) == ${JSON.stringify(conta)}`);
for (const g of achados) console.log(`${mmss(g.de)}–${mmss(g.ate)}  ${g.tipo.padEnd(16)} ${String(g.cap).padEnd(28)} ${g.o}`);
