'use strict';
/* Direção B — a demonstração revista. Três momentos do storyboard novo:
     1. abertura: a frase, a linha que vira dois percursos, e os percursos que viram a marca;
     2. produto: a mesa de avaliação em tela cheia, do diploma ao total, e a frase de impacto;
     3. a virada: o ponto troca de percurso, e a mesma nota aparece no celular de quem concorre.
   A rota não é faixa fixa: aparece na abertura e na virada, e some para a interface ocupar a tela.
   Cada cena devolve `update(t)`, com t em segundos do filme. */

const VERDE = '#4ade80', AZUL = '#8ec5ff';
/* instantes das passagens */
const T = { linha: [2.5, 4.0], sobe: [3.7, 4.5], verde: [4.5, 5.5], azul: [6.0, 7.0], colapso: [8.15, 8.85], marca: 8.9, corteMesa: 10.9,
  barema: 14.25, total: [15.7, 16.9], veu: 16.75, corteVirada: 21.6, cai: 24.1, celular: 25.7, espelho: 29.3 };

/* o fundo é quase preto; um brilho baixo, verde, vira azul quando o filme passa para quem concorre */
window.FUNDO = (t, g) => {
  g.fillStyle = '#040806'; g.fillRect(0, 0, W, H);
  const p = ease(t, T.cai, T.cai + 1.2, E.inOutCubic);
  const cor = [lerp(21, 29, p), lerp(128, 79, p), lerp(61, 145, p)].map(Math.round);
  const rg = g.createRadialGradient(W / 2, H * .56, 0, W / 2, H * .56, W * .62);
  rg.addColorStop(0, `rgba(${cor},${r2(lerp(.20, .30, p))})`); rg.addColorStop(1, `rgba(${cor},0)`);
  g.fillStyle = rg; g.fillRect(0, 0, W, H);
};

function linhaDeLuz(svg, cor) {
  const g = svgEl('g', svg);
  const brilho = svgEl('path', g, { fill: 'none', stroke: cor, 'stroke-width': 18, 'stroke-linecap': 'round', filter: 'url(#blur8)', opacity: .5, pathLength: 1 });
  const linha = svgEl('path', g, { fill: 'none', stroke: cor, 'stroke-width': 5, 'stroke-linecap': 'round', pathLength: 1 });
  return { g, set(d, traco = 1, forca = 1) { for (const p of [brilho, linha]) { setA(p, 'd', d); setA(p, 'stroke-dasharray', `${r2(traco * 1000) / 1000} 2`); } setA(g, 'opacity', r2(forca)); } };
}

/* ---------- 1. abertura ---------- */
addScene('abertura', 0, T.corteMesa, root => {
  const X0 = 300, X1 = 1620, AB = 52;
  const frase1 = say(root, ['Toda seleção'], { size: 148, y: 392, cls: 'impacto' }, F.b1.t - .1, 3.7, { by: 'word', st: .16, d: 1.0 });
  const frase2 = say(root, ['é {um caminho.}'], { size: 148, y: 552, cls: 'impacto' }, F.b1.t + .55, 3.7, { by: 'word', st: .16, d: 1.0 });
  const svg = newSvg(root);
  const grupo = svgEl('g', svg);
  const azul = linhaDeLuz(grupo, AZUL), verde = linhaDeLuz(grupo, VERDE), branca = linhaDeLuz(grupo, '#eafff1');
  const ini = svgEl('circle', grupo, { r: 12, fill: '#040806', stroke: '#fff', 'stroke-width': 5 });
  const fim = svgEl('circle', grupo, { r: 12, fill: '#fff' });
  const caminho = (y, o) => `M${X0},${y} C ${X0 + 90},${y} ${X0 + 130},${y - o} ${X0 + 220},${y - o} L ${X1 - 220},${y - o} C ${X1 - 130},${y - o} ${X1 - 90},${y} ${X1},${y}`;
  const rotC = say(root, ['Quem conduz'], { size: 30, x: X0 + 230, y: 540 - AB - 54, ax: 0, cls: 'rotulo', align: 'left' }, F.b2.t + .1, 7.95, { by: 'char', st: .022, d: .55 });
  const rotB = say(root, ['Quem busca uma vaga'], { size: 30, x: X0 + 230, y: 540 + AB + 54, ax: 0, cls: 'rotulo', align: 'left' }, F.b3.t + .25, 7.95, { by: 'char', st: .018, d: .55 });
  rotC.tb.root.style.color = VERDE; rotB.tb.root.style.color = AZUL;
  // a marca
  const gps = textBlock(root, ['GPS'], { size: 340, x: 960, y: 470, cls: 'marca' });
  const nome = say(root, ['Gestão de {Processos Seletivos}'], { size: 54, y: 690, cls: 'sent' }, T.marca + .55, 10.55, { by: 'word', st: .09, d: .8 });
  const aro = svgEl('circle', svg, { cx: 960, cy: 540, fill: 'none', stroke: '#fff', 'stroke-width': 3 });
  sfx(T.linha[0], 'linha'); sfx(T.verde[0], 'abre'); sfx(T.azul[0], 'abre', { n: 1 }); sfx(T.colapso[0], 'recolhe'); sfx(T.marca, 'marca');
  return (t) => {
    frase1(t); frase2(t); rotC(t); rotB(t); nome(t);
    const traco = ease(t, ...T.linha, E.inOutCubic);
    const y = lerp(770, 540, ease(t, ...T.sobe, E.inOutCubic));
    const oC = AB * ease(t, ...T.verde, E.outBackS(1.1)), oB = AB * ease(t, ...T.azul, E.outBackS(1.1));
    const col = E.inExpo(prog(t, ...T.colapso));                       // os dois percursos recolhem ao ponto
    const k = 1 - col;
    setA(grupo, 'transform', `translate(960 0) scale(${r2(Math.max(.0001, k) * 1000) / 1000} 1) translate(-960 0)`);
    setA(grupo, 'opacity', t < T.colapso[1] ? 1 : 0);
    const aberto = ease(t, T.verde[0], T.verde[0] + .5, E.outCubic);
    branca.set(caminho(y, 0), traco, 1 - aberto);
    verde.set(caminho(y, oC * k), traco, aberto);
    azul.set(caminho(y, -oB * k), traco, aberto * lerp(.25, 1, ease(t, T.azul[0], T.azul[0] + .5, E.outCubic)));
    setA(ini, 'cx', X0); setA(ini, 'cy', y); setA(ini, 'opacity', r2(clamp((t - T.linha[0] + .2) * 5)));
    setA(fim, 'cx', X1); setA(fim, 'cy', y); setA(fim, 'opacity', r2(clamp((t - T.linha[1] + .15) * 6)));
    // o ponto em que tudo se junta abre num aro, e dali nasce a marca
    const q = prog(t, T.marca - .05, T.marca + .9);
    setA(aro, 'r', r2(lerp(6, 520, E.outCubic(q)))); setA(aro, 'opacity', r2(t < T.marca - .05 ? 0 : (1 - q) * .55));
    const on = t >= T.marca - .05; show(gps.root, on);
    if (on) {
      const v = slamVals(t, T.marca, { d: .75, from: 1.28, blur: 30 }), sai = E.inCubic(prog(t, 10.5, T.corteMesa));
      tbT(gps, 0, 0, v.s * lerp(1, 1.06, sai)); applyFx(gps.root, v.o * (1 - sai), v.blur + 22 * sai);
    }
  };
});

/* ---------- 2. produto: a comissão avalia ---------- */
addScene('mesa', T.corteMesa, T.corteVirada, root => {
  const CHEIA = [0, 0, W, H];
  const A = tela(root, 'mesa_ficha_doc', CHEIA), B = tela(root, 'mesa_ficha', CHEIA);
  A.el.classList.add('cheia'); B.el.classList.add('cheia');
  const selo = div('selo-de-tela esq', root, 'Mesa de avaliação · tela real do GPS, com dados fictícios');
  // A: do nome no diploma ao documento inteiro, com a ficha da candidata ao lado
  const camA = [[T.corteMesa, [338, 268, 760]], [T.corteMesa + .5, [334, 264, 768], E.lin], [13.5, [246, 122, 1178], E.inOutCubic], [T.barema + .4, [240, 118, 1196], E.lin]];
  // B: o barema inteiro e, depois, o total — a câmera chega nele quando a locução diz "o sistema calcula"
  const total = achar('mesa_ficha', 'output', /^90 de 100/), linhaDoTotal = achar('mesa_ficha', 'tr', /^Total/);
  const camB = [[T.barema, [258, 690, 1070]], [T.total[0], [262, 706, 1040], E.lin], [T.total[1], [linhaDoTotal[0] - 18, linhaDoTotal[1] - 205, 820], E.inOutCubic], [T.corteVirada, [linhaDoTotal[0] - 12, linhaDoTotal[1] - 201, 808], E.lin]];
  const parcelas = [0, 1, 2, 3].map(i => achar('mesa_ficha', 'output', /^\d+$/, i));
  const itens = parcelas.map((r, i) => ({ set: B.marca(r, 7), t: T.barema + .35 + i * .3 }));
  const marcaDoTotal = B.marca([total[0], total[1], total[2], total[3]], 9);
  itens.forEach((m, i) => sfx(m.t, 'item', { n: i })); sfx(T.total[1] - .25, 'total'); sfx(T.corteMesa, 'corte'); sfx(T.barema, 'corte', { n: 1 }); sfx(F.b5.t, 'frase'); sfx(F.b6.t, 'frase', { n: 1 });
  const veu = div('veu', root);
  const f1 = say(root, ['O sistema calcula.'], { size: 138, y: 452, cls: 'impacto' }, F.b5.t - .05, 21.15, { by: 'word', st: .13, d: .85 });
  const f2 = say(root, ['Quem decide é {a comissão.}'], { size: 138, y: 620, cls: 'impacto' }, F.b6.t - .05, 21.15, { by: 'word', st: .11, d: .85 });
  return (t) => {
    const troca = t >= T.barema ? 1 : 0;                              // corte seco: fundir duas interfaces densas vira dupla exposição
    A.ver(kcam(t, camA)); B.ver(kcam(t, camB));
    op(A.el, 1 - troca); op(B.el, troca);
    for (const m of itens) m.set(Math.min(clamp((t - m.t) * 7), 1 - clamp((t - T.total[0]) * 3)));
    marcaDoTotal(Math.min(clamp((t - T.total[1] + .75) * 4), 1 - clamp((t - T.veu - .1) * 4)));
    // a interface recua para trás de um véu e desfoca: a frase fica sozinha
    const v = ease(t, T.veu, T.veu + .7, E.inOutCubic);
    setS(B.el, 'filter', v > .01 ? `blur(${r2(v * 22)}px)` : 'none');
    op(veu, v * .88);
    op(selo, Math.min(ease(t, T.corteMesa + .4, T.corteMesa + .9, E.outCubic), 1 - prog(t, T.corteMesa + 2.5, T.corteMesa + 3.0)));
    f1(t); f2(t);
    // a primeira linha cede a vez à segunda, sem sair de cena
    op(f1.tb.root, lerp(1, .42, ease(t, F.b6.t - .1, F.b6.t + .5, E.outCubic)));
    op(root, Math.min(ease(t, T.corteMesa, T.corteMesa + .22, E.outCubic), 1 - prog(t, T.corteVirada - .28, T.corteVirada - .02)));
  };
});

/* ---------- 3. a virada: o mesmo caminho, do outro lado ---------- */
addScene('virada', T.corteVirada, DURACAO, root => {
  const Y = 540, AB = 46, XP = 830;
  const svg = newSvg(root);
  const azul = linhaDeLuz(svg, AZUL), verde = linhaDeLuz(svg, VERDE);
  const ponto = svgEl('g', svg);
  const halo = svgEl('circle', ponto, { r: 34, filter: 'url(#blur18)', opacity: .8 });
  const aro = svgEl('circle', ponto, { fill: 'none', stroke: '#fff', 'stroke-width': 2.5 });
  const nucleo = svgEl('circle', ponto, { r: 12, fill: '#fff' });
  const f1 = say(root, ['Agora, o mesmo caminho.'], { size: 104, y: 330, cls: 'impacto' }, F.b7.t - .05, 25.45, { by: 'word', st: .11, d: .85 });
  const f2 = say(root, ['Do outro lado.'], { size: 104, y: 752, cls: 'impacto azul' }, F.b8.t - .02, 25.45, { by: 'word', st: .12, d: .8 });
  sfx(T.corteVirada + .1, 'linha'); sfx(T.cai, 'cai'); sfx(T.celular, 'celular'); sfx(T.espelho, 'espelho');

  // o celular de Helena: a página de acompanhamento, no dia em que o resultado preliminar saiu
  const LARG = 560, ALT = 1210, MOLD = 16, CX = 520, TOPO = 58;
  const cel = div('celular', root); cel.style.width = (LARG + 2 * MOLD) + 'px'; cel.style.height = (ALT + 2 * MOLD) + 'px';
  div('fone', cel);
  const P = tela(cel, 'f4_h_acompanhamento', [MOLD, MOLD, LARG, ALT]);
  const nota = achar('f4_h_acompanhamento', 'p', /^Habilitada · pontuação 90/);
  const parcela = achar('f4_h_acompanhamento', 'p', /^Máxima 30 · pontuação reconhecida 27/);
  const rolagem = [[T.celular, 300], [27.5, 300], [T.espelho - .15, nota[1] - 235, E.inOutCubic]];
  const marcaDaNota = P.marca(nota, 6, [96, 165, 250]), marcaDaParcela = P.marca(parcela, 5, [96, 165, 250]);
  const k = LARG / 390;
  const seloP = div('selo-de-tela', root, 'Portal do candidato · tela real do GPS, com dados fictícios');
  const g1 = say(root, ['Para Helena,'], { size: 84, x: 990, y: 250, ax: 0, cls: 'impacto', align: 'left' }, F.b9.t - .05, null, { by: 'word', st: .1, d: .8 });
  const g2 = say(root, ['cada ato chega como'], { size: 84, x: 990, y: 346, ax: 0, cls: 'impacto', align: 'left' }, F.b9.t + .75, null, { by: 'word', st: .1, d: .8 });
  const g3 = say(root, ['{um próximo passo.}'], { size: 84, x: 990, y: 442, ax: 0, cls: 'impacto azul', align: 'left' }, F.b9.t + 1.9, null, { by: 'word', st: .1, d: .8 });
  // o espelho: o total que a avaliadora viu na mesa, ao lado da nota que Helena vê
  const tot = achar('mesa_ficha_doc', 'tr', /^Total/), esc = 2.7, REC = [tot[0], tot[1] - 9, 286, 56];
  const esp = div('espelho', root), s = SHOTS.mesa_ficha_doc;
  const rec = div('recorte', esp);
  Object.assign(rec.style, { width: REC[2] * esc + 'px', height: REC[3] * esc + 'px', backgroundImage: `url("${s.src}")`,
    backgroundSize: `${s.w * esc}px ${s.h * esc}px`, backgroundPosition: `${-REC[0] * esc}px ${-REC[1] * esc}px`, top: '44px' });
  div('de-onde', esp, 'Na mesa da comissão');
  const EX = 994, EY = 640;
  const fio = svgEl('path', svg, { fill: 'none', 'stroke-width': 3, 'stroke-linecap': 'round', stroke: 'url(#fioB)', pathLength: 1 });
  const defs = svgEl('defs', svg), grad = svgEl('linearGradient', defs, { id: 'fioB', x1: 0, y1: 0, x2: 1, y2: 0 });
  svgEl('stop', grad, { offset: 0, 'stop-color': AZUL }); svgEl('stop', grad, { offset: 1, 'stop-color': VERDE });

  return (t) => {
    // as duas linhas atravessam o quadro; o ponto começa na verde e cai para a azul
    const traco = ease(t, T.corteVirada, T.corteVirada + .9, E.outCubic);
    const queda = spring(t - T.cai, 2.1, .62), p = clamp(queda, 0, 1.2);
    const some = ease(t, T.celular - .15, T.celular + .55, E.inOutCubic);
    const y1 = Y - AB, y2 = Y + AB;
    verde.set(`M-40,${y1} L${W + 40},${y1}`, traco, lerp(1, .22, clamp(p)) * (1 - some));
    azul.set(`M-40,${y2} L${W + 40},${y2}`, traco, lerp(.25, 1, clamp(p)) * (1 - some));
    const py = lerp(y1, y2, p);
    const pulso = ((t - T.corteVirada) % 1.5) / 1.5;
    for (const c of [halo, aro, nucleo]) { setA(c, 'cx', XP); setA(c, 'cy', r2(py)); }
    setA(halo, 'fill', mix(VERDE, AZUL, clamp(p)));
    setA(aro, 'r', r2(lerp(16, 44, E.outCubic(pulso)))); setA(aro, 'opacity', r2((1 - pulso) * .85));
    setA(ponto, 'opacity', r2(clamp((t - T.corteVirada - .45) * 4) * (1 - some)));
    f1(t); f2(t);
    // o celular sobe, de leve inclinado, e assenta de frente
    const sobe = ease(t, T.celular, T.celular + 1.15, E.outExpo);
    op(cel, clamp((t - T.celular) * 4));
    tr(cel, `translate(${CX - (LARG + 2 * MOLD) / 2}px,${r2(TOPO + (1 - sobe) * 520)}px) perspective(2200px) rotateX(${r2((1 - sobe) * 16)}deg) scale(${r2(lerp(.92, 1, sobe) * 1000) / 1000})`);
    const yr = kf(t, rolagem);
    P.ver([0, yr, 390]);
    const visto = ease(t, T.espelho, T.espelho + .5, E.outCubic);
    marcaDaNota(visto); marcaDaParcela(ease(t, T.espelho + .5, T.espelho + 1.0, E.outCubic));
    g1(t); g2(t); g3(t);
    op(seloP, Math.min(ease(t, T.celular + .9, T.celular + 1.5, E.outCubic), 1 - prog(t, T.espelho - .4, T.espelho)));
    // o espelho e o fio que liga a nota do celular ao total da mesa
    op(esp, visto); tr(esp, `translate(${EX}px,${r2(EY + (1 - visto) * 26)}px)`);
    const nx = CX - LARG / 2 + (nota[0] + nota[2]) * k + 10, ny = TOPO + MOLD + (nota[1] + nota[3] / 2 - yr) * k;
    const ex = EX - 4, ey = EY + 44 + REC[3] * esc / 2;
    setA(fio, 'd', `M${r2(nx)},${r2(ny)} C ${r2(nx + 120)},${r2(ny)} ${r2(ex - 120)},${r2(ey)} ${ex},${r2(ey)}`);
    setA(fio, 'stroke-dasharray', `${r2(ease(t, T.espelho + .05, T.espelho + .7, E.inOutCubic) * 1000) / 1000} 2`);
    setA(fio, 'opacity', t < T.espelho ? 0 : 1);
    op(root, Math.min(ease(t, T.corteVirada, T.corteVirada + .25, E.outCubic), 1 - prog(t, DURACAO - .7, DURACAO - .1)));
  };
});
