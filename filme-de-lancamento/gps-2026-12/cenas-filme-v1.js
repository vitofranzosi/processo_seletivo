'use strict';
/* O FILME (3:00), na direção B: doze momentos de três tipos — impacto (frase em tela cheia),
   produto (interface em tela cheia) e respiro (rota, pausa, música).

   A rota aparece quatro vezes e some: na abertura, numa passagem, na virada e no encerramento.
   Tudo o que é interface é captura real do GPS sobre o certame fictício de `certame/`; nenhuma
   coordenada é estimada — as cenas acham o que enquadrar pelo inventário de cada captura.

   Cada cena devolve `update(t)`, com t em segundos do filme; nada depende do quadro anterior. */

const VERDE = '#4ade80', AZUL = '#8ec5ff';
const AZUL_RGB = [96, 165, 250];
const MARCOS = ['Edital', 'Inscrições', 'Avaliação', 'Resultado', 'Convocação', 'Vaga'];

/* ---------- a linha do tempo: o início de cada momento ---------- */
const M = {
  abertura: 0, marca: 8.9, modelo: 13.6, compor: 19.6, quadro: 21.4, mapa: 23.2, edital: 26.2,
  publicado: 34.6, passagem: 43.0, inscricoes: 46.4, mesa: 54.0, barema: 57.35, ordem: 64.7, resultado: 68.4, recurso: 74.0,
  convocar: 80.4, centro: 90.4, virada: 100.0, cai: 102.5, celular: 104.1,
  acesso: 108.4, comprovante: 111.6, situacao: 117.6, espelho: 125.6, convocada: 130.6, vaga: 138.6, saiCelular: 146.6,
  fecho: 147.6, assinatura: 156.0, fim: 180,
};

/* o fundo é quase preto; o brilho baixo é verde enquanto o filme anda com quem conduz, azul com
   quem concorre, e volta ao verde na assinatura */
/* a música: onde o piano entra, onde o pulso anda e onde tudo cala (lido por tools/audio-filme.py) */
for (const t of [M.marca, M.passagem, M.centro, M.celular, M.situacao, M.convocada, M.assinatura, M.assinatura + 11.7]) sfx(t, 'piano');
for (const [a, b] of [[M.modelo, F.f08.t - .6], [M.inscricoes, F.f11.t - .4], [M.ordem, M.virada - 1.6]]) sfx(a, 'pulso', { d: r2(b - a) });
for (const t of [M.virada + .15, M.assinatura - .45]) sfx(t, 'silencio');

window.FUNDO = (t, g) => {
  g.fillStyle = '#040806'; g.fillRect(0, 0, W, H);
  const p = ease(t, M.cai, M.cai + 1.2, E.inOutCubic) * (1 - ease(t, M.fecho + 1.5, M.assinatura, E.inOutCubic));
  const cor = [lerp(21, 29, p), lerp(128, 79, p), lerp(61, 145, p)].map(Math.round);
  const rg = g.createRadialGradient(W / 2, H * .56, 0, W / 2, H * .56, W * .62);
  rg.addColorStop(0, `rgba(${cor},${r2(lerp(.20, .30, p))})`); rg.addColorStop(1, `rgba(${cor},0)`);
  g.fillStyle = rg; g.fillRect(0, 0, W, H);
};

/* ---------- peças ---------- */
function linhaDeLuz(svg, cor) {
  const g = svgEl('g', svg);
  const brilho = svgEl('path', g, { fill: 'none', stroke: cor, 'stroke-width': 18, 'stroke-linecap': 'round', filter: 'url(#blur8)', opacity: .5, pathLength: 1 });
  const linha = svgEl('path', g, { fill: 'none', stroke: cor, 'stroke-width': 5, 'stroke-linecap': 'round', pathLength: 1 });
  return { g, set(d, traco = 1, forca = 1) { for (const p of [brilho, linha]) { setA(p, 'd', d); setA(p, 'stroke-dasharray', `${r2(traco * 1000) / 1000} 2`); } setA(g, 'opacity', r2(forca)); } };
}
/* o ponto "você está aqui" */
function pontoDeLuz(svg) {
  const g = svgEl('g', svg);
  const halo = svgEl('circle', g, { r: 34, filter: 'url(#blur18)', opacity: .8 });
  const aro = svgEl('circle', g, { fill: 'none', stroke: '#fff', 'stroke-width': 2.5 });
  const nucleo = svgEl('circle', g, { r: 12, fill: '#fff' });
  return (x, y, cor, pulso, forca) => {
    for (const c of [halo, aro, nucleo]) { setA(c, 'cx', r2(x)); setA(c, 'cy', r2(y)); }
    setA(halo, 'fill', cor); setA(aro, 'r', r2(lerp(16, 44, E.outCubic(pulso)))); setA(aro, 'opacity', r2((1 - pulso) * .85));
    setA(g, 'opacity', r2(forca));
  };
}
/* A marca: o GPS nasce de um ponto. Devolve update(t). */
function marcaGPS(root, svg, t0, sai, o = {}) {
  const y = o.y ?? 470;
  const gps = textBlock(root, ['GPS'], { size: 340, x: 960, y, cls: 'marca' });
  const nome = say(root, ['Gestão de {Processos Seletivos}'], { size: 54, y: y + 220, cls: 'sent' }, t0 + .55, sai == null ? null : sai - .35, { by: 'word', st: .09, d: .8 });
  const aro = svgEl('circle', svg, { cx: 960, cy: 540, fill: 'none', stroke: '#fff', 'stroke-width': 3 });
  sfx(t0, 'marca');
  return t => {
    nome(t);
    const q = prog(t, t0 - .05, t0 + .9);
    setA(aro, 'r', r2(lerp(6, 520, E.outCubic(q)))); setA(aro, 'opacity', r2(t < t0 - .05 ? 0 : (1 - q) * .55));
    const on = t >= t0 - .05; show(gps.root, on);
    if (on) {
      const v = slamVals(t, t0, { d: .75, from: 1.28, blur: 30 }), s = sai == null ? 0 : E.inCubic(prog(t, sai - .4, sai));
      tbT(gps, 0, 0, v.s * lerp(1, 1.06, s)); applyFx(gps.root, v.o * (1 - s), v.blur + 22 * s);
    }
  };
}

/* Um momento de PRODUTO: tomadas em tela cheia, com corte seco entre elas.
   tomada = { cap, de, cam: [[t, [x, y, w], ease], ...], marcas: [{ r, a, b, pad, cor }], revela: { de, ate, y0, y1 } }
   frase  = { veu, linhas: [{ txt, t, y, size }], apaga } — a tela desfoca e a frase fica só. */
function produto(nome, a, b, tomadas_, o_ = {}) {
  addScene(nome, a, b, root => {
    // as tomadas chegam como função: `achar` só funciona depois que as capturas foram carregadas
    const tomadas = typeof tomadas_ === 'function' ? tomadas_() : tomadas_, o = typeof o_ === 'function' ? o_() : o_;
    const ts = tomadas.map((k, i) => {
      const T_ = tela(root, k.cap, [0, 0, W, H]); T_.el.classList.add('cheia');
      const marcas = (k.marcas || []).map(m => ({ ...m, set: T_.marca(m.r, m.pad ?? 6, m.cor) }));
      let capa = null;
      if (k.revela) { capa = div('capa', T_.cam); capa.style.width = T_.s.w + 'px'; capa.style.height = (T_.s.h + 200) + 'px'; capa.style.setProperty('--cor', k.revela.cor || '#fff'); }
      sfx(k.de, 'corte', { n: i ? 1 : 0 });
      for (const m of marcas) if (m.som !== false) sfx(m.a, 'item');
      return { ...k, T: T_, marcas, capa, ate: i + 1 < tomadas.length ? tomadas[i + 1].de : b };
    });
    const selo = o.selo ? div('selo-de-tela', root, o.selo) : null;
    let veu = null, linhas = [];
    if (o.frase) {
      veu = div('veu', root);
      linhas = o.frase.linhas.map(l => { sfx(l.t, 'frase', { n: linhas.length ? 1 : 0 }); const f = say(root, [l.txt], { size: l.size || 138, y: l.y, cls: 'impacto' }, l.t - .05, b - .45, { by: 'word', st: .12, d: .85 }); f.t = l.t; return f; });
    }
    return t => {
      const v = o.frase ? ease(t, o.frase.veu, o.frase.veu + .7, E.inOutCubic) : 0;
      for (const k of ts) {
        const on = t >= k.de && t < k.ate; show(k.T.el, on); if (!on) continue;
        k.T.ver(kcam(t, k.cam));
        for (const m of k.marcas) m.set(Math.min(clamp((t - m.a) * 6), 1 - clamp((t - (m.b ?? k.ate) + .25) * 5)));
        if (k.capa) setS(k.capa, 'top', r2(lerp(k.revela.y0, k.revela.y1, ease(t, k.revela.de, k.revela.ate, E.inOutSine))) + 'px');
        setS(k.T.el, 'filter', v > .01 ? `blur(${r2(v * 22)}px)` : 'none');
      }
      if (veu) op(veu, v * .88);
      linhas.forEach((f, i) => { f(t); const prox = linhas[i + 1]; if (prox) op(f.tb.root, lerp(1, .42, ease(t, prox.t - .1, prox.t + .5, E.outCubic))); });
      if (selo) op(selo, Math.min(ease(t, a + .4, a + .9, E.outCubic), 1 - prog(t, a + 2.5, a + 3.0)));
      op(root, Math.min(ease(t, a, a + .22, E.outCubic), 1 - prog(t, b - .28, b - .02)));
    };
  });
}

/* =====================================================================================
   1 e 2 · ABERTURA E MARCA — a frase, a linha que vira dois percursos, os percursos que viram a marca
   ===================================================================================== */
addScene('abertura', 0, M.modelo, root => {
  const X0 = 300, X1 = 1620, AB = 52;
  const T = { linha: [2.5, 4.0], sobe: [3.7, 4.5], verde: [4.5, 5.5], azul: [6.0, 7.0], colapso: [8.15, 8.85] };
  const frase1 = say(root, ['Toda seleção'], { size: 148, y: 392, cls: 'impacto' }, F.f01.t - .1, 3.7, { by: 'word', st: .16, d: 1.0 });
  const frase2 = say(root, ['é {um caminho.}'], { size: 148, y: 552, cls: 'impacto' }, F.f01.t + .55, 3.7, { by: 'word', st: .16, d: 1.0 });
  const svg = newSvg(root), grupo = svgEl('g', svg);
  const azul = linhaDeLuz(grupo, AZUL), verde = linhaDeLuz(grupo, VERDE), branca = linhaDeLuz(grupo, '#eafff1');
  const ini = svgEl('circle', grupo, { r: 12, fill: '#040806', stroke: '#fff', 'stroke-width': 5 });
  const fim = svgEl('circle', grupo, { r: 12, fill: '#fff' });
  const caminho = (y, o) => `M${X0},${y} C ${X0 + 90},${y} ${X0 + 130},${y - o} ${X0 + 220},${y - o} L ${X1 - 220},${y - o} C ${X1 - 130},${y - o} ${X1 - 90},${y} ${X1},${y}`;
  const rotC = say(root, ['Quem conduz'], { size: 30, x: X0 + 230, y: 540 - AB - 54, ax: 0, cls: 'rotulo', align: 'left' }, F.f02.t + .1, 7.95, { by: 'char', st: .022, d: .55 });
  const rotB = say(root, ['Quem busca uma vaga'], { size: 30, x: X0 + 230, y: 540 + AB + 54, ax: 0, cls: 'rotulo', align: 'left' }, F.f03.t + .25, 7.95, { by: 'char', st: .018, d: .55 });
  rotC.tb.root.style.color = VERDE; rotB.tb.root.style.color = AZUL;
  const marca = marcaGPS(root, svg, M.marca, M.modelo);
  sfx(T.linha[0], 'linha'); sfx(T.verde[0], 'abre'); sfx(T.azul[0], 'abre', { n: 1 }); sfx(T.colapso[0], 'recolhe');
  return t => {
    frase1(t); frase2(t); rotC(t); rotB(t); marca(t);
    const traco = ease(t, ...T.linha, E.inOutCubic);
    const y = lerp(770, 540, ease(t, ...T.sobe, E.inOutCubic));
    const oC = AB * ease(t, ...T.verde, E.outBackS(1.1)), oB = AB * ease(t, ...T.azul, E.outBackS(1.1));
    const k = 1 - E.inExpo(prog(t, ...T.colapso));                    // os dois percursos recolhem ao ponto
    setA(grupo, 'transform', `translate(960 0) scale(${r2(Math.max(.0001, k) * 1000) / 1000} 1) translate(-960 0)`);
    setA(grupo, 'opacity', t < T.colapso[1] ? 1 : 0);
    const aberto = ease(t, T.verde[0], T.verde[0] + .5, E.outCubic);
    branca.set(caminho(y, 0), traco, 1 - aberto);
    verde.set(caminho(y, oC * k), traco, aberto);
    azul.set(caminho(y, -oB * k), traco, aberto * lerp(.25, 1, ease(t, T.azul[0], T.azul[0] + .5, E.outCubic)));
    setA(ini, 'cx', X0); setA(ini, 'cy', y); setA(ini, 'opacity', r2(clamp((t - T.linha[0] + .2) * 5)));
    setA(fim, 'cx', X1); setA(fim, 'cy', y); setA(fim, 'opacity', r2(clamp((t - T.linha[1] + .15) * 6)));
  };
});

/* =====================================================================================
   3 · DO MODELO AO EDITAL — quatro tomadas: a biblioteca, a composição, o mapa, o documento
   ===================================================================================== */
produto('modelo', M.modelo, M.publicado, () => [
  { cap: 'rascunho_modelos', de: M.modelo,
    cam: [[M.modelo, [262, 470, 900]], [F.f05.t, [262, 500, 870], E.lin], [M.compor, [262, 1028, 860], E.inOutCubic]],
    marcas: [{ r: achar('rascunho_modelos', 'li', /^Ingresso em curso por análise de títulos/), a: F.f05.t + 1.2, pad: 4 }] },
  { cap: 'rascunho_c_identificacao', de: M.compor, cam: [[M.compor, [262, 62, 1010]], [M.quadro, [262, 74, 980], E.lin]] },
  { cap: 'rascunho_c_perfis', de: M.quadro, cam: [[M.quadro, [286, 2372, 1010]], [M.mapa, [290, 2384, 985], E.lin]] },
  { cap: 'rascunho_c_revisao', de: M.mapa, cam: [[M.mapa, [262, 244, 1060]], [M.edital, [262, 330, 1020], E.lin]] },
  /* o documento se escreve: uma capa branca desce pela página e a descobre, linha a linha */
  { cap: 'pdf_edital_1', de: M.edital,
    cam: [[M.edital, [30, 50, 535]], [M.edital + 3.4, [30, 150, 535], E.inOutSine], [M.publicado, [36, 262, 505], E.inOutSine]],
    revela: { de: M.edital + .25, ate: M.edital + 5.6, y0: 56, y1: 590 } },
], { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   4 · PUBLICADO, NÃO SE REESCREVE — o Edital no ar, e a frase
   ===================================================================================== */
produto('publicado', M.publicado, M.passagem, () => [
  { cap: 'f0_g_edital', de: M.publicado,
    cam: [[M.publicado, [248, 56, 1190]], [M.publicado + 3.2, [262, 254, 640], E.inOutCubic], [M.passagem, [264, 258, 628], E.lin]],
    marcas: [{ r: achar('f0_g_edital', 'li', /^✓ Edital/), a: M.publicado + 2.4, b: M.publicado + 3.9, pad: 3 }] },
], { frase: { veu: F.f08.t - .35, linhas: [{ txt: 'Publicado,', t: F.f08.t, y: 452 }, { txt: '{não se reescreve.}', t: F.f08.t + .75, y: 620 }] } });

/* =====================================================================================
   5 · PASSAGEM — a rota volta por três segundos: o ponto anda do Edital às Inscrições
   ===================================================================================== */
addScene('passagem', M.passagem, M.inscricoes, root => {
  const Y = 540, AB = 46, X0 = 250, X1 = 1670, mx = i => X0 + i * (X1 - X0) / 5;
  const svg = newSvg(root), azul = linhaDeLuz(svg, AZUL), verde = linhaDeLuz(svg, VERDE);
  const rotulos = MARCOS.map((nome, i) => {
    const pino = svgEl('circle', svg, { cx: mx(i), cy: Y - AB, r: 7, fill: '#040806', stroke: VERDE, 'stroke-width': 3 });
    const tb = textBlock(root, [nome], { size: 22, x: mx(i), y: Y - AB - 50, cls: 'rotulo' });
    return { pino, tb };
  });
  const ponto = pontoDeLuz(svg);
  sfx(M.passagem + .05, 'linha'); sfx(M.passagem + 1.3, 'passo');
  return t => {
    const traco = ease(t, M.passagem, M.passagem + .8, E.outCubic);
    verde.set(`M-40,${Y - AB} L${W + 40},${Y - AB}`, traco, 1);
    azul.set(`M-40,${Y + AB} L${W + 40},${Y + AB}`, traco, .25);
    const anda = ease(t, M.passagem + 1.3, M.passagem + 2.5, E.inOutCubic);
    rotulos.forEach((r, i) => {
      const a = clamp((t - M.passagem - .3 - i * .07) * 4);
      setA(r.pino, 'opacity', r2(a)); op(r.tb.root, a * (i === 1 ? lerp(.5, 1, anda) : i === 0 ? lerp(1, .5, anda) : .5));
    });
    ponto(lerp(mx(0), mx(1), anda), Y - AB, VERDE, ((t - M.passagem) % 1.5) / 1.5, clamp((t - M.passagem - .5) * 4));
    op(root, Math.min(ease(t, M.passagem, M.passagem + .25, E.outCubic), 1 - prog(t, M.inscricoes - .28, M.inscricoes - .02)));
  };
});

produto('inscricoes', M.inscricoes, M.mesa, () => [
  { cap: 'final_inscricoes', de: M.inscricoes,
    cam: [[M.inscricoes, [262, 60, 1160]], [M.mesa, [262, 300, 1130], E.inOutSine]],
    /* as linhas chegam: a capa desce uma inscrição de cada vez */
    revela: { de: M.inscricoes + .5, ate: M.inscricoes + 5.6, y0: 378, y1: 378 + 62 * 18, cor: '#f8f8f8' } },
], { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   6 · A COMISSÃO AVALIA — o diploma, o barema, o total, e a frase
   ===================================================================================== */
produto('mesa', M.mesa, M.ordem, () => {
  const total = achar('mesa_ficha', 'output', /^90 de 100/), linhaDoTotal = achar('mesa_ficha', 'tr', /^Total/);
  const parcelas = [0, 1, 2, 3].map(i => achar('mesa_ficha', 'output', /^\d+$/, i));
  return [
    { cap: 'mesa_ficha_doc', de: M.mesa,
      cam: [[M.mesa, [338, 268, 760]], [M.mesa + .5, [334, 264, 768], E.lin], [M.mesa + 2.6, [246, 122, 1178], E.inOutCubic], [M.barema + .4, [240, 118, 1196], E.lin]] },
    { cap: 'mesa_ficha', de: M.barema,
      cam: [[M.barema, [258, 690, 1070]], [M.barema + 1.45, [262, 706, 1040], E.lin], [M.barema + 2.65, [linhaDoTotal[0] - 18, linhaDoTotal[1] - 205, 820], E.inOutCubic], [M.ordem, [linhaDoTotal[0] - 12, linhaDoTotal[1] - 201, 808], E.lin]],
      marcas: [...parcelas.map((r, i) => ({ r, a: M.barema + .35 + i * .3, b: M.barema + 1.6, pad: 7 })),
        { r: total, a: M.barema + 1.9, b: F.f11.t, pad: 9, som: false }] },
  ];
}, { selo: 'Tela real do GPS · dados fictícios',
  frase: { veu: F.f11.t - .15, linhas: [{ txt: 'O sistema calcula.', t: F.f11.t, y: 452 }, { txt: 'Quem decide é {a comissão.}', t: F.f12.t, y: 620 }] } });

/* =====================================================================================
   7 · O RESULTADO E O RECURSO — a ordem, o documento oficial, o recurso com prazo e decisão
   ===================================================================================== */
produto('resultado', M.ordem, M.convocar, () => [
  { cap: 'final_ordem_m2', de: M.ordem,
    cam: [[M.ordem, [262, 462, 1170]], [M.resultado, [262, 490, 1040], E.inOutSine]],
    marcas: [{ r: achar('final_ordem_m2', 'tr', /^1º/), a: M.ordem + 1.0, pad: 2 }] },
  { cap: 'pdf_resultado', de: M.resultado,
    cam: [[M.resultado, [30, 56, 535]], [M.resultado + 1.2, [30, 62, 535], E.lin], [M.recurso - .6, [30, 428, 535], E.inOutSine], [M.recurso, [30, 432, 535], E.lin]] },
  { cap: 'final_g_recurso_0', de: M.recurso,
    cam: [[M.recurso, [262, 62, 1130]], [M.recurso + 2.6, [262, 150, 1040], E.inOutSine], [M.convocar, [262, 556, 1040], E.inOutSine]],
    marcas: [{ r: achar('final_g_recurso_0', 'p', /^Recurso deferido/), a: M.convocar - 2.0, pad: 6 }] },
], { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   8 · CONVOCAR — os números da chamada e o quadro de quem atendeu
   ===================================================================================== */
produto('convocar', M.convocar, M.centro, () => [
  { cap: 'final_convocacao', de: M.convocar,
    cam: [[M.convocar, [262, 56, 1170]], [M.convocar + 2.6, [262, 372, 1020], E.inOutCubic], [M.convocar + 4.6, [262, 380, 1000], E.lin], [M.centro - 1.8, [262, 1206, 1160], E.inOutCubic], [M.centro, [262, 1216, 1150], E.lin]],
    marcas: [{ r: achar('final_convocacao', 'li', /^6 pessoas convocadas/), a: M.convocar + 2.9, b: M.convocar + 4.7, pad: 4 }] },
], { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   9 · O CENTRO DE CONTROLE — a seleção de ponta a ponta numa tela
   ===================================================================================== */
produto('centro', M.centro, M.virada, () => [
  { cap: 'final_centro', de: M.centro,
    cam: [[M.centro, [272, 268, 720]], [M.centro + 1.0, [274, 266, 730], E.lin], [M.centro + 6.2, [236, 36, 1204], E.inOutCubic], [M.virada, [232, 32, 1212], E.lin]] },
], { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   10 e 11 · A VIRADA E O CAMINHO DE HELENA — o ponto troca de percurso; o celular conta o resto
   ===================================================================================== */
addScene('candidata', M.virada, M.fecho, root => {
  const Y = 540, AB = 46, XP = 830;
  const svg = newSvg(root);
  const azul = linhaDeLuz(svg, AZUL), verde = linhaDeLuz(svg, VERDE), ponto = pontoDeLuz(svg);
  const v1 = say(root, ['Agora, o mesmo caminho.'], { size: 104, y: 330, cls: 'impacto' }, F.f17.t - .05, M.celular - .25, { by: 'word', st: .11, d: .85 });
  const v2 = say(root, ['Do outro lado.'], { size: 104, y: 752, cls: 'impacto azul' }, F.f18.t - .02, M.celular - .25, { by: 'word', st: .12, d: .8 });
  sfx(M.virada + .1, 'linha'); sfx(M.cai, 'cai'); sfx(M.celular, 'celular'); sfx(M.espelho, 'espelho');

  /* o celular: seis telas do portal, na ordem em que Helena as vive */
  const LARG = 560, ALT = 1210, MOLD = 16, CX = 520, TOPO = 58, k = LARG / 390;
  const cel = div('celular', root); cel.style.width = (LARG + 2 * MOLD) + 'px'; cel.style.height = (ALT + 2 * MOLD) + 'px';
  const nota = achar('f4_h_acompanhamento', 'p', /^Habilitada · pontuação 90/), parcela = achar('f4_h_acompanhamento', 'p', /^Máxima 30 · pontuação reconhecida 27/);
  const planos = [
    { cap: 'f0_m_vitrine', de: M.celular, rola: [[M.celular, 40], [M.celular + 1.6, 40], [M.acesso, 300, E.inOutCubic]],
      marcas: [{ r: ['f0_m_vitrine', 'a', /^Seleção de estudantes/], a: M.celular + 2.6 }] },
    { cap: 'f0_m_acesso', de: M.acesso, rola: [[M.acesso, 40]],
      marcas: [{ r: ['f0_m_acesso', 'span', /Não precisa de senha/], a: M.acesso + .7 }] },
    /* O comprovante em dois quadros, e não numa rolagem: entre o protocolo e os documentos a página
       mostra CPF, e-mail e telefone. São fictícios, mas um CPF válido pode coincidir com o de alguém. */
    { cap: 'f1_h_comprovante', de: M.comprovante, rola: [[M.comprovante, 24]],
      marcas: [{ r: ['f1_h_comprovante', 'p', /^✓ Inscrição enviada/], a: M.comprovante + .7 }] },
    { cap: 'f1_h_comprovante', de: M.comprovante + 3.0, rola: [[M.comprovante + 3.0, 1092], [M.situacao, 1104, E.lin]],   // para antes da linha que traz o endereço do servidor local
      marcas: [{ r: ['f1_h_comprovante', 'h2', /^Documentos apresentados/], a: M.comprovante + 3.5 }] },
    { cap: 'f4_h_acompanhamento', de: M.situacao, rola: [[M.situacao, 300], [M.situacao + 5.2, 300], [M.espelho - .15, nota[1] - 235, E.inOutCubic]],
      marcas: [{ r: nota, a: M.espelho, som: false }, { r: parcela, a: M.espelho + .5, som: false }] },
    { cap: 'f9c_h_convocacao', de: M.convocada, rola: [[M.convocada, 130], [M.convocada + 1.6, 130], [M.convocada + 3.4, 330, E.inOutCubic]],
      marcas: [{ r: ['f9c_h_convocacao', 'section', /^Seu próximo passo/], a: M.convocada + 3.6 }] },
    { cap: 'final_h_convocacao', de: M.vaga, rola: [[M.vaga, 150], [M.vaga + 3.4, 150], [M.vaga + 5.4, 560, E.inOutCubic]],
      marcas: [{ r: ['final_h_convocacao', 'h2', /^Resultado registrado: Vaga aceita/], a: M.vaga + 1.0, b: M.vaga + 3.6 }, { r: ['final_h_convocacao', 'section', /^Onde você está/], a: M.vaga + 5.6 }] },
  ].map((p, i, todos) => {
    const P = tela(cel, p.cap, [MOLD, MOLD, LARG, ALT]);
    const marcas = p.marcas.map(m => { const r = Array.isArray(m.r) && typeof m.r[0] === 'string' ? achar(...m.r) : m.r; if (m.som !== false) sfx(m.a, 'item'); return { ...m, set: P.marca(r, 6, AZUL_RGB) }; });
    return { ...p, P, marcas, ate: i + 1 < todos.length ? todos[i + 1].de : M.fecho };
  });
  div('fone', cel);
  const selo = div('selo-de-tela', root, 'Tela real do GPS · dados fictícios');

  /* o que se lê ao lado do celular: uma ideia de cada vez */
  const X = 990, dizer = (linhas, t0, t1) => linhas.map(([txt, y, dt, azul_]) => say(root, [txt], { size: 84, x: X, y, ax: 0, cls: 'impacto' + (azul_ ? ' azul' : ''), align: 'left' }, t0 + (dt || 0), t1, { by: 'word', st: .1, d: .8 }));
  const textos = [
    ...dizer([['Helena encontra', 250], ['a seleção.', 346, .5]], F.f19.t, M.acesso - .15),
    ...dizer([['Entra', 250], ['{sem senha.}', 346, .35, true]], F.f20.t, M.comprovante - .15),
    ...dizer([['E se inscreve', 250], ['pelo celular.', 346, .6]], F.f21.t, M.situacao - .15),
    ...dizer([['Não precisa', 250], ['procurar.', 346, .8]], F.f22.t + .9, F.f23.t - .2),
    ...dizer([['Cada ato chega como', 250], ['{um próximo passo.}', 346, 1.15, true]], F.f23.t, M.convocada - .15),
    ...dizer([['Convocada,', 250], ['{sabe o que fazer.}', 346, .7, true]], M.convocada + 1.0, M.vaga - .15),
    ...dizer([['Até o último:', 250], ['{a vaga.}', 346, 1.0, true]], F.f24.t, M.saiCelular - .1),
  ];
  // o espelho: o total que a avaliadora viu na mesa, ao lado da nota que Helena vê
  const tot = achar('mesa_ficha_doc', 'tr', /^Total/), esc = 2.7, REC = [tot[0], tot[1] - 9, 286, 56];
  const esp = div('espelho', root), s = SHOTS.mesa_ficha_doc, rec = div('recorte', esp);
  Object.assign(rec.style, { width: REC[2] * esc + 'px', height: REC[3] * esc + 'px', backgroundImage: `url("${s.src}")`,
    backgroundSize: `${s.w * esc}px ${s.h * esc}px`, backgroundPosition: `${-REC[0] * esc}px ${-REC[1] * esc}px`, top: '44px' });
  div('de-onde', esp, 'Na mesa da comissão');
  const EX = 994, EY = 640;
  const defs = svgEl('defs', svg), grad = svgEl('linearGradient', defs, { id: 'fio', x1: 0, y1: 0, x2: 1, y2: 0 });
  svgEl('stop', grad, { offset: 0, 'stop-color': AZUL }); svgEl('stop', grad, { offset: 1, 'stop-color': VERDE });
  const fio = svgEl('path', svg, { fill: 'none', 'stroke-width': 3, 'stroke-linecap': 'round', stroke: 'url(#fio)', pathLength: 1 });

  return t => {
    // as duas linhas atravessam o quadro; o ponto começa na verde e cai para a azul
    const traco = ease(t, M.virada, M.virada + .9, E.outCubic);
    const p = clamp(spring(t - M.cai, 2.1, .62), 0, 1.2);
    const some = ease(t, M.celular - .15, M.celular + .55, E.inOutCubic);
    const y1 = Y - AB, y2 = Y + AB;
    verde.set(`M-40,${y1} L${W + 40},${y1}`, traco, lerp(1, .22, clamp(p)) * (1 - some));
    azul.set(`M-40,${y2} L${W + 40},${y2}`, traco, lerp(.25, 1, clamp(p)) * (1 - some));
    ponto(XP, lerp(y1, y2, p), mix(VERDE, AZUL, clamp(p)), ((t - M.virada) % 1.5) / 1.5, clamp((t - M.virada - .45) * 4) * (1 - some));
    v1(t); v2(t);
    // o celular sobe, de leve inclinado, e assenta de frente; no fim, desce
    const sobe = ease(t, M.celular, M.celular + 1.15, E.outExpo), desce = E.inCubic(prog(t, M.saiCelular, M.fecho - .1));
    op(cel, clamp((t - M.celular) * 4) * (1 - desce));
    tr(cel, `translate(${CX - (LARG + 2 * MOLD) / 2}px,${r2(TOPO + (1 - sobe) * 520 + desce * 260)}px) perspective(2200px) rotateX(${r2((1 - sobe) * 16)}deg) scale(${r2(lerp(.92, 1, sobe) * 1000) / 1000})`);
    let yr = 0;
    for (const pl of planos) {
      // entre uma tela e a seguinte, uma fusão curta: dentro do celular ela não confunde
      const on = t >= pl.de - .02 && t < pl.ate + .3; show(pl.P.el, on); if (!on) continue;
      const y = kf(t, pl.rola); pl.P.ver([0, y, 390]); op(pl.P.el, pl === planos[0] ? 1 : clamp((t - pl.de) / .28));
      if (pl.cap === 'f4_h_acompanhamento') yr = y;
      for (const m of pl.marcas) m.set(Math.min(clamp((t - m.a) * 5), 1 - clamp((t - (m.b ?? pl.ate) + .3) * 5)));
    }
    for (const f of textos) f(t);
    op(selo, Math.min(ease(t, M.celular + .9, M.celular + 1.5, E.outCubic), 1 - prog(t, M.celular + 3.4, M.celular + 4.0)));
    // o espelho e o fio que liga a nota do celular ao total da mesa
    const visto = Math.min(ease(t, M.espelho, M.espelho + .5, E.outCubic), 1 - prog(t, M.convocada - .45, M.convocada - .1));
    op(esp, visto); tr(esp, `translate(${EX}px,${r2(EY + (1 - visto) * 26)}px)`);
    const nx = CX - LARG / 2 + (nota[0] + nota[2]) * k + 10, ny = TOPO + MOLD + (nota[1] + nota[3] / 2 - yr) * k;
    const ex = EX - 4, ey = EY + 44 + REC[3] * esc / 2;
    setA(fio, 'd', `M${r2(nx)},${r2(ny)} C ${r2(nx + 120)},${r2(ny)} ${r2(ex - 120)},${r2(ey)} ${ex},${r2(ey)}`);
    setA(fio, 'stroke-dasharray', `${r2(ease(t, M.espelho + .05, M.espelho + .7, E.inOutCubic) * 1000) / 1000} 2`);
    setA(fio, 'opacity', r2(t < M.espelho ? 0 : visto));
    op(root, Math.min(ease(t, M.virada, M.virada + .25, E.outCubic), 1 - prog(t, M.fecho - .3, M.fecho - .02)));
  };
});

/* =====================================================================================
   12 · ENCERRAMENTO — os dois percursos se fecham num só, e dele nasce a assinatura
   ===================================================================================== */
addScene('fecho', M.fecho, M.fim, root => {
  const Y = 540, AB = 46;
  const svg = newSvg(root), azul = linhaDeLuz(svg, AZUL), verde = linhaDeLuz(svg, VERDE), branca = linhaDeLuz(svg, '#eafff1');
  const T = { entra: [M.fecho, M.fecho + 1.0], junta: [M.fecho + 3.0, M.fecho + 4.3], recolhe: [M.assinatura - .75, M.assinatura - .05] };
  const d1 = say(root, ['Dois percursos.'], { size: 128, y: 310, cls: 'impacto' }, F.f25.t - .05, M.assinatura - 1.5, { by: 'word', st: .14, d: .9 });
  const d2 = say(root, ['{Um só caminho.}'], { size: 128, y: 770, cls: 'impacto' }, F.f25.t + 1.45, M.assinatura - 1.5, { by: 'word', st: .14, d: .9 });
  const marca = marcaGPS(root, svg, M.assinatura, null, { y: 400 });
  const frase = say(root, ['Do edital ao resultado,', 'a seleção inteira num só lugar.'], { size: 50, y: 772, cls: 'sent soft' }, F.f27.t - .05, null, { by: 'word', st: .07, d: .9 });
  const casa = say(root, ['Cefor · Ifes'], { size: 26, y: 920, cls: 'rotulo' }, F.f27.t + 4.6, null, { by: 'char', st: .03, d: .7 });
  casa.tb.root.style.color = '#9fd8b2';
  sfx(M.fecho + .05, 'linha'); sfx(T.junta[0], 'abre', { n: 2 }); sfx(T.recolhe[0], 'recolhe');
  return t => {
    const traco = ease(t, ...T.entra, E.outCubic), j = ease(t, ...T.junta, E.inOutCubic);
    const k = 1 - E.inExpo(prog(t, ...T.recolhe)), o = AB * (1 - j);
    const x0 = 960 - 1000 * k, x1 = 960 + 1000 * k, vivo = t < T.recolhe[1] ? 1 : 0;
    verde.set(`M${r2(x0)},${Y - o} L${r2(x1)},${Y - o}`, traco, (1 - j) * vivo);
    azul.set(`M${r2(x0)},${Y + o} L${r2(x1)},${Y + o}`, traco, (1 - j) * vivo);
    branca.set(`M${r2(x0)},${Y} L${r2(x1)},${Y}`, 1, j * vivo);
    d1(t); d2(t); marca(t); frase(t); casa(t);
    op(root, Math.min(ease(t, M.fecho, M.fecho + .3, E.outCubic), 1 - prog(t, M.fim - 4.2, M.fim - .6)));
  };
});
