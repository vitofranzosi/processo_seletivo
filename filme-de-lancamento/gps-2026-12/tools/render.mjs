// Renderiza o filme quadro a quadro (Chromium headless) e codifica com ffmpeg.
// Uso: node render.mjs [fps=30] [dpr=1] [workers=6]
// Gera out/<nome>.mp4 (limpo) e out/<nome>-legendado.mp4 (legendas queimadas), ambos com out/mix.wav.
import fs from 'node:fs'; import path from 'node:path'; import { spawnSync } from 'node:child_process';
import { ROOT, serve, launch } from './lib.mjs';
const [fpsS = '30', dprS = '1', wS = '6'] = process.argv.slice(2);
const fps = +fpsS, dpr = +dprS, workers = +wS, D = process.env.D || 'f', nome = process.env.NOME || (D === 'f' ? 'gps-filme-de-lancamento' : `gps-demonstracao-${D.toUpperCase()}`);
const out = path.join(ROOT, 'out');
const { srv, base } = await serve(); const browser = await launch();
const abrir = async leg => { const p = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: dpr });
  p.on('pageerror', e => console.error('[pageerror]', e.message));
  await p.goto(`${base}/index.html?render=1&dpr=${dpr}&fps=${fps}&d=${D}${process.env.V ? '&v=' + process.env.V : ''}${leg ? '&legendas=1' : ''}`);
  await p.waitForFunction(() => window.READY === true, null, { timeout: 30000 }); return p; };
const dur = await (async () => { const p = await abrir(false); const d = await p.evaluate(() => window.DUR); await p.close(); return d; })();
const total = Math.round(dur * fps);
for (const leg of [false, true]) {
  const dir = path.join(out, `quadros_${D}_${fps}_${dpr}x${leg ? '_leg' : ''}`);
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const t0 = Date.now();
  await Promise.all(Array.from({ length: workers }, async (_, k) => {
    const page = await abrir(leg);
    for (let i = k; i < total; i += workers) { await page.evaluate(t => window.renderFrame(t), i / fps); await page.screenshot({ path: path.join(dir, String(i).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 94 }); }
    await page.close();
  }));
  console.log(`${leg ? 'legendado' : 'limpo'}: ${total} quadros em ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  const mp4 = path.join(out, `${nome}${leg ? '-legendado' : ''}.mp4`);
  // JPEG chega em faixa completa/BT.601; converte para faixa de TV/BT.709. Áudio normalizado a -16 LUFS.
  const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', path.join(dir, '%05d.jpg'), '-i', path.join(out, `mix-${D}.wav`),
    '-vf', `scale=${1920 * dpr}:${1080 * dpr}:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p`,
    '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high',
    '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', mp4], { stdio: 'inherit' });
  console.log(r.status === 0 ? `ok ${mp4}` : 'ffmpeg falhou');
}
await browser.close(); srv.close();
