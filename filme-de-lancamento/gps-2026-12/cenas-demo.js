'use strict';
/* Cenas da demonstração: a abertura (a rota e a marca) e o início do percurso de quem conduz.
   Cada função devolve `update(t)`, com t em segundos do filme; nada depende do quadro anterior. */

/* ---------- a rota: o mesmo caminho, dois percursos ---------- */
const VERDE = '#4ade80', AZUL = '#8ec5ff';
const RX0 = 230, RX1 = 1690, RY = 600, ABERTURA = 44;
const MARCOS = ['Edital', 'Inscrições', 'Avaliação', 'Resultado', 'Convocação', 'Vaga'];
const mx = i => RX0 + i * (RX1 - RX0) / (MARCOS.length - 1);
/* um percurso: sai do Edital, afasta-se `o` px do eixo e volta a ele na vaga */
const percurso = o => `M${RX0},${RY} C ${RX0 + 70},${RY} ${RX0 + 100},${RY - o} ${RX0 + 170},${RY - o} L ${RX1 - 170},${RY - o} C ${RX1 - 100},${RY - o} ${RX1 - 70},${RY} ${RX1},${RY}`;
const HUD = { k: .63, x: 1040, y: 76 };          // a rota recolhida ao topo: escala, centro e altura do eixo
let ROTA = null;

function construirRota(stageLayer) {
  const root = div('layer', stageLayer); root.id = 'rota';
  const svg = newSvg(root);
  const faixa = (cor) => {
    const g = svgEl('g', svg);
    const brilho = svgEl('path', g, { fill: 'none', stroke: cor, 'stroke-width': 14, 'stroke-linecap': 'round', filter: 'url(#blur8)', opacity: .55, pathLength: 1 });
    const linha = svgEl('path', g, { fill: 'none', stroke: cor, 'stroke-width': 5, 'stroke-linecap': 'round', pathLength: 1 });
    return { g, brilho, linha };
  };
  const busca = faixa(AZUL), conduz = faixa(VERDE);
  const pontos = MARCOS.map((nome, i) => {
    const ponta = i === 0 || i === MARCOS.length - 1;
    const g = svgEl('g', svg);
    const aro = svgEl('circle', g, { cx: mx(i), cy: RY, r: 26, fill: 'none', stroke: '#fff', 'stroke-width': 2, opacity: 0 });
    const a = svgEl('circle', g, { cx: mx(i), cy: RY, r: ponta ? 13 : 9, fill: '#06170e', stroke: ponta ? '#fff' : VERDE, 'stroke-width': ponta ? 5 : 4 });
    const b = ponta ? null : svgEl('circle', g, { cx: mx(i), cy: RY, r: 9, fill: '#06170e', stroke: AZUL, 'stroke-width': 4 });
    const rot = div('rot', root, nome);
    return { g, aro, a, b, rot, ponta, x: mx(i), w: 0 };
  });
  for (const p of pontos) p.w = p.rot.offsetWidth;
  /* "você está aqui": o ponto que anda pela rota durante o filme */
  const aqui = svgEl('g', svg);
  const aquiHalo = svgEl('circle', aqui, { r: 30, fill: VERDE, filter: 'url(#blur18)', opacity: .7 });
  const aquiAro = svgEl('circle', aqui, { r: 20, fill: 'none', stroke: '#fff', 'stroke-width': 2.5 });
  const aquiPt = svgEl('circle', aqui, { r: 9, fill: '#fff' });

  const assinatura = div('assinatura', stageLayer, '<div class="sigla">GPS</div><div class="nome">Gestão de Processos Seletivos<span>Cefor · Ifes</span></div>');
  const legenda = div('legenda-da-rota', stageLayer, '<div class="c"><i></i>Quem conduz</div><div class="b"><i></i>Quem busca uma vaga</div>');
  const [legC, legB] = legenda.children;

  /* tempos da abertura */
  const T = { nasce: .5, traco: [1.4, 3.5], abre: [4.3, 5.7], pontos: [5.9, 6.5, 7.1, 7.7], recolhe: [11.5, 13.2], painel: 16.9 };
  [T.nasce, T.traco[1], ...T.pontos].forEach((t, i) => sfx(t, 'marco', { n: i }));
  sfx(T.abre[0], 'abre'); sfx(T.recolhe[0], 'recolhe');

  ROTA = {
    T,
    /* estado do percurso ao longo do filme: [t, marco ativo (pode ser fracionário), percurso: 0 conduz, 1 busca] */
    estado: [[T.painel, 0, 0]],
    update(t) {
      const pTraco = ease(t, ...T.traco, E.inOutCubic);
      const o = ABERTURA * ease(t, ...T.abre, E.inOutCubic);
      const h = ease(t, ...T.recolhe, E.inOutCubic);
      const k = lerp(1, HUD.k, h);
      // o eixo da rota vai do centro do quadro ao topo, encolhendo; o centro desloca-se para dar lugar à assinatura
      tr(root, `translate(${r2(lerp(960, HUD.x, h) - 960 * k)}px,${r2(lerp(0, HUD.y - RY * HUD.k, h))}px) scale(${r2(k * 10000) / 10000})`);
      op(root, clamp(t / .5));
      // na abertura o percurso de quem busca só acende quando a narração chega a ele; no painel, acende o da vez
      const noPainel = prog(t, T.painel - .3, T.painel + .5);
      const forcaC = lerp(1, 1, noPainel);
      const forcaB = lerp(lerp(.28, 1, ease(t, 8.7, 9.5, E.outCubic)), .3, noPainel);
      for (const [f, sinal, forca] of [[conduz, 1, forcaC], [busca, -1, forcaB]]) {
        const d = percurso(sinal * o);
        for (const p of [f.linha, f.brilho]) { setA(p, 'd', d); setA(p, 'stroke-dasharray', `${r2(pTraco * 1000) / 1000} 2`); }
        setA(f.g, 'opacity', r2(forca * clamp(pTraco * 20)));
      }
      pontos.forEach((p, i) => {
        const t0 = i === 0 ? T.nasce : i === pontos.length - 1 ? T.traco[1] - .15 : T.pontos[i - 1];
        const s = spring(t - t0, 2.6, .5), vis = clamp((t - t0) * 8);
        setA(p.g, 'opacity', r2(vis));
        setA(p.g, 'transform', `translate(${p.x} ${RY}) scale(${r2(Math.max(.001, s))}) translate(${-p.x} ${-RY})`);
        setA(p.a, 'cy', p.ponta ? RY : RY - o);
        if (p.b) { setA(p.b, 'cy', RY + o); setA(p.b, 'opacity', r2(forcaB < .5 ? .45 : 1)); }
        // anel que se expande quando o marco nasce
        const q = prog(t, t0, t0 + .9);
        setA(p.aro, 'r', r2(lerp(14, 46, E.outCubic(q)))); setA(p.aro, 'opacity', r2((1 - q) * .7 * vis));
        // rótulo: entre os dois percursos (marcos do meio) ou ao lado (pontas); tamanho constante na tela
        const tr0 = p.ponta ? (i === 0 ? 5.5 : 8.2) : t0 + .12;
        const a = clamp((t - tr0) * 3.2), inv = 1 / k * lerp(1, .86, h);
        const x = p.ponta ? (i === 0 ? p.x - 30 - p.w / 2 * inv : p.x + 30 + p.w / 2 * inv) : p.x;
        op(p.rot, a * (p.ponta ? 1 : clamp(o / ABERTURA * 1.4 - .4)));
        tr(p.rot, `translate(${r2(x - p.w / 2)}px,${r2(RY - 13)}px) scale(${r2(inv * 1000) / 1000})`);
      });
      // o ponto "você está aqui" só existe depois que a rota recolhe
      const e = ROTA.estado; let cur = e[0];
      for (let i = 1; i < e.length; i++) if (t >= e[i][0]) cur = e[i];
      const on = clamp((t - T.painel) * 2.5);
      setA(aqui, 'opacity', r2(on));
      if (on > 0) {
        const cx = mx(cur[1]), ponta = cur[1] === 0 || cur[1] === MARCOS.length - 1;
        const cy = ponta ? RY : RY + (cur[2] ? o : -o);
        const pulso = (t - T.painel) % 1.6 / 1.6;
        for (const c of [aquiHalo, aquiAro, aquiPt]) { setA(c, 'cx', cx); setA(c, 'cy', cy); }
        setA(aquiHalo, 'fill', cur[2] ? AZUL : VERDE);
        setA(aquiAro, 'r', r2(lerp(16, 40, E.outCubic(pulso)))); setA(aquiAro, 'opacity', r2((1 - pulso) * .9));
      }
      op(assinatura, ease(t, T.painel - .2, T.painel + .6, E.outCubic));
      op(legenda, ease(t, T.painel, T.painel + .8, E.outCubic));
      op(legC, cur[2] ? .45 : 1); op(legB, cur[2] ? 1 : .45);
    },
  };
  return ROTA;
}

/* ---------- abertura: a frase, os dois percursos, a marca ---------- */
addScene('abertura', 0, 17.6, root => {
  const frase = say(root, ['Toda seleção é {um caminho.}'], { size: 92, y: 330, cls: 'sent' }, F.n1.t - .15, 4.1, { by: 'word', st: .11, d: .9 });
  const conduz = say(root, ['Quem conduz'], { size: 30, x: 400, y: 498, ax: 0, cls: 'tag conduz' }, F.n2.t + .5, 11.0, { by: 'char', st: .025, d: .6 });
  const busca = say(root, ['Quem busca uma vaga'], { size: 30, x: 400, y: 704, ax: 0, cls: 'tag busca' }, F.n3.t + .35, 11.0, { by: 'char', st: .02, d: .6 });
  const t0 = F.n4.t + .25, t1 = 16.3;
  const gps = textBlock(root, ['GPS'], { size: 330, x: 960, y: 520, cls: 'marca' });
  const nome = say(root, ['Gestão de {Processos Seletivos}'], { size: 58, y: 730, cls: 'sent' }, t0 + .75, t1, { by: 'word', st: .1, d: .9 });
  const casa = say(root, ['Cefor · Ifes'], { size: 26, y: 818, cls: 'tag soft' }, t0 + 1.5, t1, { by: 'char', st: .02, d: .6 });
  sfx(t0, 'marca');
  return (t) => {
    frase(t); conduz(t); busca(t); nome(t); casa(t);
    const on = t >= t0 - .05 && t < t1 + .7; show(gps.root, on);
    if (on) {
      const v = slamVals(t, t0, { d: .7, from: 1.22, blur: 26 }), sai = E.inCubic(prog(t, t1, t1 + .6));
      tbT(gps, 0, -40 * sai, v.s * lerp(1, .92, sai));
      applyFx(gps.root, v.o * (1 - sai), v.blur + 18 * sai);
    }
  };
});

/* ---------- quem conduz · 1. Edital: do modelo à composição ---------- */
addScene('planejar', 16.6, DURACAO, root => {
  const t0 = ROTA.T.painel;
  const painel = div('painel', root);
  sfx(t0, 'painel');
  const selo = div('selo-do-percurso', painel, 'Quem conduz · Edital');
  const titulo = say(painel, ['Do modelo', 'ao {Edital.}'], { size: 86, x: 96, y: 268, ax: 0, cls: 'sent escuro', align: 'left' }, t0 + .7, null, { by: 'word', st: .1, d: .9 });
  const ditos = div('passos-ditos', painel);
  /* cada palavra acende quando a locução a diz (instantes medidos na fala n6) */
  const palavras = [['perfis', 2.55], ['vagas', 3.3], ['etapas', 4.05], ['cronograma', 4.85]].map(([txt, dt]) => ({ el: div('', ditos, `<i></i>${txt}`), t: F.n6.t + dt }));
  palavras.forEach((p, i) => sfx(p.t, 'dito', { n: i }));

  const BOX = [640, 64, 1190, 650];                       // a janela, em coordenadas do painel
  const A = tela(painel, 'g_modelos', BOX), B = tela(painel, 'c_perfis', BOX);
  div('origem', A.el, 'Tela real do GPS · dados de demonstração');
  div('origem', B.el, 'Tela real do GPS · dados de demonstração');
  const gpsModelos = achar('g_modelos', 'h2', /^Modelos do GPS/);
  const camA = [[t0 + .4, [0, 0, 1440]], [F.n5.t + .7, [0, 0, 1440]], [F.n5.t + 2.5, [gpsModelos[0] - 22, gpsModelos[1] - 24, 845]]];
  const troca = F.n6.t - .35;
  const passo = re => achar('c_perfis', 'li', re);
  const marcas = [[passo(/^2 Perfis/), palavras[0].t, palavras[2].t], [passo(/^4 Etapas/), palavras[2].t, palavras[3].t], [passo(/^3 Cronograma/), palavras[3].t, DURACAO]]
    .map(([r, a, b]) => ({ set: B.marca(r), a, b }));
  const camB = [[troca, [236, 52, 1204]], [palavras[0].t - .5, [236, 52, 1204]], [palavras[0].t + .9, [262, 128, 900]]];

  return (t) => {
    const sobe = E.outExpo(prog(t, t0 - .3, t0 + .9));
    const some = E.inOutCubic(prog(t, DURACAO - 1.1, DURACAO - .15));
    tr(painel, `translateY(${r2((1 - sobe) * 960)}px)`); op(painel, 1 - some);
    op(selo, ease(t, t0 + .5, t0 + 1.1, E.outCubic)); tr(selo, `translate(96px,${r2(94 + (1 - ease(t, t0 + .5, t0 + 1.2)) * 14)}px)`);
    titulo(t);
    tr(ditos, 'translate(100px,452px)');
    for (const p of palavras) { const a = ease(t, p.t - .15, p.t + .35, E.outCubic); op(p.el, lerp(.16, 1, a) * clamp((t - F.n6.t + .4) * 2)); tr(p.el, `translateX(${r2((1 - a) * -10)}px)`); }
    const entra = ease(t, t0 + .35, t0 + 1.25, E.outExpo), x = prog(t, troca, troca + .55);
    A.ver(kcam(t, camA)); B.ver(kcam(t, camB));
    op(A.el, entra * (1 - E.inOutCubic(x))); op(B.el, E.inOutCubic(x));
    tr(A.el, `translateY(${r2((1 - entra) * 70)}px)`);
    for (const m of marcas) m.set(Math.min(clamp((t - m.a) * 5), 1 - clamp((t - m.b + .2) * 5)));
  };
});

/* ganchos do palco (main.js): a rota desta direção é uma camada fixa, acima das cenas */
window.MONTAR = camada => construirRota(camada);
window.QUADRO = t => ROTA.update(t);
