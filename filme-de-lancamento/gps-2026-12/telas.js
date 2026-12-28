'use strict';
/* Telas reais do GPS como elementos de cena. As capturas vêm de tools/capturas.mjs (3x), com o
   inventário de caixas de cada elemento (`els`, em px CSS da página): é por ele que a cena acha o
   que enquadrar e o que destacar. Nenhuma coordenada de interface é estimada. */
let SHOTS = {};
async function carregarTelas() {
  SHOTS = await (await fetch('capturas/manifest.json', { cache: 'no-store' })).json();
  // além das capturas, o que as cenas pedirem (window.PRE_CARGA): nada pode chegar depois do primeiro quadro
  await Promise.all([...Object.values(SHOTS).map(s => s.src), ...(window.PRE_CARGA || [])].map(src => new Promise(res => {
    const i = new Image(); i.onload = () => i.decode().then(res, res); i.onerror = () => { console.error('captura ausente', src); res(); }; i.src = src;
  })));
}
/* caixa [x, y, w, h] de um elemento da captura: etiqueta (ou a|b), texto (regex) e ocorrência */
function achar(nome, tag, re, n = 0) {
  const s = SHOTS[nome]; if (!s) throw new Error('captura ausente: ' + nome);
  const hits = s.els.filter(e => (!tag || tag.split('|').includes(e[0])) && (!re || re.test(e[2])));
  const h = hits[n < 0 ? hits.length + n : n];
  if (!h) throw new Error(`achar: nada em ${nome} para ${tag} ${re} [${n}]`);
  return h.slice(3, 7);
}
/* janela fixa no palco (box = [x, y, w, h]) com uma câmera sobre a captura */
function tela(parent, nome, box) {
  const s = SHOTS[nome]; if (!s) throw new Error('captura ausente: ' + nome);
  const el = div('tela', parent);
  Object.assign(el.style, { left: box[0] + 'px', top: box[1] + 'px', width: box[2] + 'px', height: box[3] + 'px' });
  const cam = div('camera', el); cam.style.width = s.w + 'px'; cam.style.height = s.h + 'px';
  const img = document.createElement('img'); img.src = s.src; img.style.width = s.w + 'px'; cam.appendChild(img);
  const T = { el, cam, s, box, k: 1,
    /* enquadra a faixa da captura que começa em (x, y) e tem largura w */
    ver(r) { const k = box[2] / r[2]; T.k = k; tr(cam, `scale(${r2(k * 10000) / 10000}) translate(${r2(-r[0])}px,${r2(-r[1])}px)`); },
    /* destaque preso à captura: acompanha a câmera, com contorno de espessura constante na tela */
    marca(r, pad = 5, cor = [22, 163, 74]) {
      const m = div('marca', cam);
      Object.assign(m.style, { left: (r[0] - pad) + 'px', top: (r[1] - pad) + 'px', width: (r[2] + 2 * pad) + 'px', height: (r[3] + 2 * pad) + 'px' });
      return a => { op(m, a); setS(m, 'boxShadow', `0 0 0 ${r2(3.5 / T.k)}px rgb(${cor}), 0 0 ${r2(26 / T.k)}px ${r2(4 / T.k)}px rgba(${cor},.38)`); };
    },
  };
  return T;
}
/* câmera por quadros-chave: [[t, [x, y, w], ease], ...]; a largura interpola em escala logarítmica */
function kcam(t, keys) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) {
    const a = keys[i - 1][1], b = keys[i][1], p = (keys[i][2] || E.inOutCubic)(prog(t, keys[i - 1][0], keys[i][0]));
    return [lerp(a[0], b[0], p), lerp(a[1], b[1], p), Math.exp(lerp(Math.log(a[2]), Math.log(b[2]), p))];
  }
  return keys[keys.length - 1][1];
}

/* ---------- texto cinético com entrada e saída (herdado de shots.js do filme de 14/10) ---------- */
/* say(root, linhas, {x,y,size,cls,ax,ay,maxW}, t0, t1, estilo) → função de atualização */
function say(root, lines, o, t0, t1, st = {}) {
  const tb = textBlock(root, lines, { size: o.size || 96, x: o.x ?? W / 2, y: o.y ?? H / 2, ax: o.ax, ay: o.ay, cls: o.cls || '', maxW: o.maxW || W * .86, align: o.align });
  const by = st.by || 'word';
  const inS = { t: t0, by, st: st.st ?? (by === 'char' ? .022 : .07), d: st.d ?? .7, y: st.y ?? 1.05, blur: st.blur ?? 0, fade: st.fade ?? false, lineLag: st.lineLag ?? .12, s: st.s };
  const outS = t1 == null ? null : { t: t1, by, st: st.ost ?? .02, d: st.od ?? .45, y: st.oy ?? -0.0, fade: true, blur: st.oblur ?? 10 };
  const f = t => {
    const on = t >= t0 - .05 && (t1 == null || t < t1 + (outS.d + outS.st * 30));
    show(tb.root, on);
    if (!on) return;
    animUnits(tb, t, inS, outS);
  };
  f.tb = tb;
  return f;
}
