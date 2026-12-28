'use strict';
/* AMOSTRA — as três passagens entre a comissão e quem se candidata, redesenhadas (25/12/2026).

   A passagem das versões 5 a 8 eram duas linhas paralelas e um ponto que trocava de linha: abstrata,
   dependia da narração para se entender. Aqui a passagem é o próprio processo seletivo visto dos dois
   lados: a tela da comissão e a tela de quem se candidata, no mesmo quadro, e um fio ligando a mesma
   coisa nas duas — o Edital publicado e a seleção aberta; o protocolo do comprovante e a linha da
   lista de inscrições; o resultado publicado e o resultado no celular. O fio é o do espelho da nota,
   que o filme já usa ("Na mesa da comissão").

   Duas variantes, pela consulta `?v=`:
     · b (padrão) — LADO A LADO: as duas telas ficam nítidas no quadro, comissão à esquerda e
       candidato à direita; quem chega entra pelo seu lado.
     · a — DOIS PLANOS: a tela de quem passa a vez recua, escurece e desfoca; a outra sobe à frente.

   Tudo o que é interface é captura real, com as caixas do inventário. A montagem é o enquadramento
   das duas telas juntas e o fio: o GPS não mostra as duas ao mesmo tempo a ninguém. */

const VARIANTE = Q.get('v') === 'a' ? 'a' : 'b';
const VERDE = '#4ade80', AZUL = '#8ec5ff', VERDE_RGB = [22, 163, 74], AZUL_RGB = [96, 165, 250];

/* os três trechos da amostra: início, a fala que conduz, o instante da passagem e o fim */
const P1 = { a: 0, passa: .9, tese: F.c01.t, b: 8.6 };
const P2 = { a: 8.9, passa: 10.0, b: 13.6 };
const P3 = { a: 13.9, passa: 14.9, texto: 17.6, b: 20.9 };

/* o fundo acompanha o lado, como no filme: verde com a comissão, azul com quem se candidata */
window.FUNDO = (t, g) => {
  g.fillStyle = '#040806'; g.fillRect(0, 0, W, H);
  const vira = a => ease(t, a, a + 1.2, E.inOutCubic);
  const p = t < P2.a - .15 ? vira(P1.passa) : t < P3.a - .15 ? 1 - vira(P2.passa) : vira(P3.passa);
  const cor = [lerp(21, 29, p), lerp(128, 79, p), lerp(61, 145, p)].map(Math.round);
  const rg = g.createRadialGradient(W / 2, H * .56, 0, W / 2, H * .56, W * .62);
  rg.addColorStop(0, `rgba(${cor},${r2(lerp(.20, .30, p))})`); rg.addColorStop(1, `rgba(${cor},0)`);
  g.fillStyle = rg; g.fillRect(0, 0, W, H);
};

/* ---------- os dois aparelhos ---------- */
/* Um aparelho é uma moldura com uma tela real dentro. Não se anima sozinho: a cena lhe dá, a cada
   quadro, o centro, a escala, a opacidade e o desfoque (`por`), e ele devolve onde ficou, no quadro,
   qualquer ponto da captura (`ponto`) — é assim que o fio encontra as duas pontas. */
function aparelho(root, tipo, cap, cam) {
  const cel = tipo === 'celular', M = cel ? 12 : 12, SW = cel ? 420 : 1200, SH = cel ? 907 : 750;
  const el = div(cel ? 'celular' : 'monitor', root), w = SW + 2 * M, h = SH + 2 * M;
  Object.assign(el.style, { width: w + 'px', height: h + 'px', borderRadius: (cel ? 62 : 26) + 'px' });
  /* no celular, a página começa abaixo da faixa de estado, onde fica o recorte da câmera: nada dela é coberto */
  const FAIXA = cel ? 46 : 0;
  if (cel) { const faixa = div('faixa-de-estado', el); Object.assign(faixa.style, { left: M + 'px', top: M + 'px', width: SW + 'px', height: (FAIXA + 2) + 'px' }); }
  const T = tela(el, cap, [M, M + FAIXA, SW, SH - FAIXA]); T.el.style.borderRadius = cel ? '0 0 50px 50px' : '15px'; T.el.style.boxShadow = 'none';
  if (cel) { const fone = div('fone', el); Object.assign(fone.style, { width: '100px', height: '26px', marginLeft: '-50px', top: '22px' }); }
  const A = { el, T, w, h, cam, e: { cx: 0, cy: 0, s: 1 },
    por(e, camera) {
      A.e = e; if (camera) A.cam = camera; T.ver(A.cam);
      op(el, e.o ?? 1); setS(el, 'filter', (e.blur ?? 0) > .05 ? `blur(${r2(e.blur)}px) brightness(${r2(lerp(1, .62, clamp(e.blur / 5)))})` : 'none');
      tr(el, `translate(${r2(e.cx - w / 2)}px,${r2(e.cy - h / 2)}px) scale(${r2(e.s * 1000) / 1000})`);
    },
    /* o ponto (x, y) da captura, em px do quadro */
    ponto(x, y) { const k = SW / A.cam[2], lx = M + (x - A.cam[0]) * k, ly = M + FAIXA + (y - A.cam[1]) * k; return [A.e.cx + (lx - w / 2) * A.e.s, A.e.cy + (ly - h / 2) * A.e.s]; },
    canto() { return [A.e.cx - w * A.e.s / 2, A.e.cy - h * A.e.s / 2]; },
  };
  return A;
}
const entre = (a, b, p) => ({ cx: lerp(a.cx, b.cx, p), cy: lerp(a.cy, b.cy, p), s: lerp(a.s, b.s, p), o: lerp(a.o ?? 1, b.o ?? 1, p), blur: lerp(a.blur ?? 0, b.blur ?? 0, p) });
/* o estado de um aparelho ao longo de quadros-chave [[t, estado, curva], …] */
function estado(t, ks) {
  if (t <= ks[0][0]) return ks[0][1];
  for (let i = 1; i < ks.length; i++) if (t <= ks[i][0]) return entre(ks[i - 1][1], ks[i][1], (ks[i][2] || E.inOutCubic)(prog(t, ks[i - 1][0], ks[i][0])));
  return ks[ks.length - 1][1];
}
/* quem é quem: a etiqueta acompanha o canto do aparelho */
function lado(root, texto, azul) { const e = div('lado' + (azul ? ' azul' : ''), root, `<i></i>${texto}`); return (A, a) => { const [x, y] = A.canto(); op(e, a); tr(e, `translate(${r2(x + 6)}px,${r2(y - 46)}px)`); }; }
/* o fio: sai de onde a coisa está e chega aonde ela aparece */
let FIOS = 0;
function fio(svg, deVerde) {
  const id = 'fio' + (++FIOS), defs = svgEl('defs', svg), grad = svgEl('linearGradient', defs, { id, gradientUnits: 'userSpaceOnUse' });
  const s0 = svgEl('stop', grad, { offset: 0, 'stop-color': deVerde ? VERDE : AZUL }), s1 = svgEl('stop', grad, { offset: 1, 'stop-color': deVerde ? AZUL : VERDE });
  const brilho = svgEl('path', svg, { fill: 'none', 'stroke-width': 14, 'stroke-linecap': 'round', stroke: `url(#${id})`, pathLength: 1, filter: 'url(#blur8)', opacity: .45 });
  const linha = svgEl('path', svg, { fill: 'none', 'stroke-width': 4, 'stroke-linecap': 'round', stroke: `url(#${id})`, pathLength: 1 });
  const chegada = svgEl('circle', svg, { r: 9, fill: deVerde ? AZUL : VERDE });
  return (de, ate, traco, forca, desce) => {
    const dx = (ate[0] - de[0]) * .5, c1 = desce ? [de[0], de[1] + desce] : [de[0] + dx, de[1]];
    const d = `M${r2(de[0])},${r2(de[1])} C ${r2(c1[0])},${r2(c1[1])} ${r2(ate[0] - dx)},${r2(ate[1])} ${r2(ate[0])},${r2(ate[1])}`;
    for (const [k, v] of [['x1', de[0]], ['y1', de[1]], ['x2', ate[0]], ['y2', ate[1]]]) setA(grad, k, r2(v));
    for (const p of [brilho, linha]) { setA(p, 'd', d); setA(p, 'stroke-dasharray', `${r2(traco * 1000) / 1000} 2`); }
    setA(brilho, 'opacity', r2(forca * .45)); setA(linha, 'opacity', r2(forca));
    setA(chegada, 'cx', r2(ate[0])); setA(chegada, 'cy', r2(ate[1])); setA(chegada, 'opacity', r2(forca * clamp((traco - .92) * 14)));
    setA(chegada, 'r', r2(lerp(3, 9, clamp((traco - .92) * 14))));
  };
}
const dizer = (root, X, tam) => (linhas, t0, t1) => linhas.map(([txt, y, dt, azul_]) =>
  say(root, [txt], { size: tam, x: X, y, ax: 0, cls: 'impacto' + (azul_ ? ' azul' : ''), align: 'left' }, t0 + (dt || 0), t1, { by: 'word', st: .1, d: .8 }));

/* ---------- onde cada aparelho fica, em cada variante ---------- */
const POS = VARIANTE === 'b' ? {
  // lado a lado: a comissão à esquerda, quem se candidata à direita, as duas nítidas
  monitorSo: { cx: 960, cy: 510, s: 1.08 }, monitorPar: { cx: 690, cy: 510, s: 1 }, monitorFora: { cx: -800, cy: 510, s: 1, o: 0 },
  celularPar: { cx: 1650, cy: 510, s: .9 }, celularFora: { cx: 2300, cy: 540, s: .9, o: 0 }, celularSo: { cx: 1650, cy: 510, s: .9 },
  monitorSai: { cx: -800, cy: 510, s: 1, o: 0 },
} : {
  // dois planos: quem passa a vez recua e desfoca; quem recebe sobe à frente
  monitorSo: { cx: 960, cy: 510, s: 1.08 }, monitorPar: { cx: 760, cy: 484, s: .82, o: .92, blur: 5 }, monitorFora: { cx: 760, cy: 1560, s: 1.0, o: 0 },
  celularPar: { cx: 1460, cy: 508, s: .9 }, celularFora: { cx: 1460, cy: 1600, s: .9, o: 0 }, celularSo: { cx: 1650, cy: 510, s: .9 },
  monitorSai: { cx: 620, cy: 470, s: .74, o: 0, blur: 8 },
  monitorFrente: { cx: 730, cy: 510, s: 1.04 }, celularRecua: { cx: 1680, cy: 500, s: .74, o: .92, blur: 5 },
};
const selo = root => div('etiqueta-de-amostra', root, VARIANTE === 'b' ? 'Proposta 1 · lado a lado' : 'Proposta 2 · dois planos');

/* =====================================================================================
   1ª passagem — a comissão publica o Edital; a seleção aparece para quem busca a vaga
   ===================================================================================== */
addScene('passagem1', P1.a, P1.b, root => {
  const G = 'f0_g_edital', V = 'f0_m_vitrine';
  const mon = aparelho(root, 'monitor', G, [262, 0, 1178]), cel = aparelho(root, 'celular', V, [0, 129, 390]);
  const fase = achar(G, 'li', /^✓ Edital/), cartao = achar(V, 'li', /^ABERTA Seleção de estudantes/), titulo = achar(V, 'a', /^Seleção de estudantes/);
  const mFase = mon.T.marca(fase, 4, VERDE_RGB), mCartao = cel.T.marca(cartao, 5, AZUL_RGB);
  const svg = newSvg(root), liga = fio(svg, true);
  const quemC = lado(root, 'Comissão'), quemQ = lado(root, 'Quem se candidata', true);
  const diz = dizer(root, 130, 88);
  const tese = diz([['Para quem', 380], ['se candidata,', 478, .5], ['{simples, rápido}', 620, 2.2, true], ['{e claro.}', 718, 3.2, true]], P1.tese + .2, P1.b - .4);
  selo(root);
  const tSai = P1.tese - .6;   // a tela da comissão sai antes de a frase entrar
  return t => {
    mon.por(estado(t, [[P1.passa, POS.monitorSo], [P1.passa + 1.25, POS.monitorPar], [tSai, POS.monitorPar], [tSai + .7, POS.monitorSai, E.inCubic]]));
    cel.por(estado(t, [[P1.passa + .1, POS.celularFora], [P1.passa + 1.3, POS.celularPar, E.outExpo]]));
    mFase(Math.min(clamp((t - P1.a - .6) * 5), 1 - clamp((t - tSai) * 4)));
    mCartao(clamp((t - P1.passa - 1.15) * 5));
    const traco = ease(t, P1.passa + .75, P1.passa + 1.45, E.inOutCubic), some = 1 - clamp((t - tSai + .1) * 5);
    liga(mon.ponto(fase[0] + fase[2] / 2, fase[1] + fase[3] + 6), cel.ponto(cartao[0] - 7, titulo[1] + 20), traco, (t < P1.passa + .7 ? 0 : 1) * some, 150);
    quemC(mon, Math.min(ease(t, P1.a + .3, P1.a + .8, E.outCubic), 1 - clamp((t - tSai) * 4)));
    quemQ(cel, ease(t, P1.passa + 1.0, P1.passa + 1.5, E.outCubic));
    for (const f of tese) f(t);
    op(root, Math.min(ease(t, P1.a, P1.a + .3, E.outCubic), 1 - prog(t, P1.b - .3, P1.b - .02)));
  };
});

/* =====================================================================================
   2ª passagem — a inscrição enviada pelo celular chega à lista da comissão
   ===================================================================================== */
addScene('passagem2', P2.a, P2.b, root => {
  const C = 'f1_h_comprovante', L = 'final_inscricoes';
  const linha = achar(L, 'tr', /^INS-2026-6E8JYAS2 Helena Prado/), prot = achar(C, 'p', /^PROTOCOLO INS-2026-6E8JYAS2/), enviada = achar(C, 'p', /^✓ Inscrição enviada/);
  // o pé da lista, onde está a inscrição que acabou de chegar; a câmera não passa do fim da página
  const mon = aparelho(root, 'monitor', L, [262, SHOTS[L].h - 736, 1178]), cel = aparelho(root, 'celular', C, [0, 24, 390]);
  const mLinha = mon.T.marca([linha[0] + 4, linha[1] + 2, linha[2] - 8, linha[3] - 4], 3, VERDE_RGB), mProt = cel.T.marca(prot, 5, AZUL_RGB), mEnv = cel.T.marca(enviada, 5, AZUL_RGB);
  const svg = newSvg(root), liga = fio(svg, false);
  const quemC = lado(root, 'Comissão'), quemQ = lado(root, 'Quem se candidata', true);
  selo(root);
  const b_ = VARIANTE === 'b';
  return t => {
    cel.por(estado(t, b_ ? [[P2.a, POS.celularSo]] : [[P2.passa, POS.celularSo], [P2.passa + 1.25, POS.celularRecua]]));
    mon.por(estado(t, [[P2.passa + .05, POS.monitorFora], [P2.passa + 1.3, b_ ? POS.monitorPar : POS.monitorFrente, E.outExpo]]));
    mEnv(Math.min(clamp((t - P2.a - .3) * 5), 1 - clamp((t - P2.passa + .2) * 4))); mProt(clamp((t - P2.passa + .15) * 5));
    mLinha(clamp((t - P2.passa - 1.2) * 5));
    const traco = ease(t, P2.passa + .7, P2.passa + 1.4, E.inOutCubic);
    liga(cel.ponto(prot[0] - 7, prot[1] + prot[3] / 2), mon.ponto(linha[0] + linha[2] + 2, linha[1] + linha[3] / 2), traco, t < P2.passa + .65 ? 0 : 1);
    quemQ(cel, ease(t, P2.a + .2, P2.a + .6, E.outCubic));
    quemC(mon, ease(t, P2.passa + 1.0, P2.passa + 1.5, E.outCubic));
    op(root, Math.min(ease(t, P2.a, P2.a + .3, E.outCubic), 1 - prog(t, P2.b - .3, P2.b - .02)));
  };
});

/* =====================================================================================
   3ª passagem — a comissão publica o resultado; quem se candidatou o vê no celular
   ===================================================================================== */
addScene('passagem3', P3.a, P3.b, root => {
  /* do lado da comissão, o Centro de Controle — a tela em que o bloco anterior do filme termina —, com a
     fase "Resultado e recursos" concluída; do outro, a página pública do mesmo resultado, no celular */
  const R = 'final_centro', M_ = 'final_m_resultado_0';
  const tit = achar(R, 'li', /^✓ Resultado e recursos/), h1m = achar(M_, 'h1', /^Resultado definitivo/), primeira = achar(M_, 'tr', /HELENA PRADO/);
  const mon = aparelho(root, 'monitor', R, [262, 0, 1178]), cel = aparelho(root, 'celular', M_, [0, 70, 390]);
  const mTit = mon.T.marca(tit, 3, VERDE_RGB), mTitM = cel.T.marca(h1m, 5, AZUL_RGB), mLinha = cel.T.marca([primeira[0], primeira[1], 358, primeira[3]], 4, AZUL_RGB);
  const svg = newSvg(root), liga = fio(svg, true);
  const quemC = lado(root, 'Comissão'), quemQ = lado(root, 'Quem se candidata', true);
  const diz = dizer(root, 130, 96), texto = diz([['Publicou,', 440], ['{chegou.}', 552, .7, true]], P3.texto, P3.b - .4);
  selo(root);
  const tSai = P3.texto - .75, tRola = P3.texto + .8;
  return t => {
    mon.por(estado(t, [[P3.passa, POS.monitorSo], [P3.passa + 1.25, POS.monitorPar], [tSai, POS.monitorPar], [tSai + .7, POS.monitorSai, E.inCubic]]));
    // depois da passagem, a página rola até a linha de quem se inscreveu — é onde a cena seguinte do filme começa
    cel.por(estado(t, [[P3.passa + .1, POS.celularFora], [P3.passa + 1.3, POS.celularPar, E.outExpo]]), [0, lerp(70, primeira[1] - 330, ease(t, tRola, tRola + 1.1, E.inOutCubic)), 390]);
    mTit(Math.min(clamp((t - P3.a - .6) * 5), 1 - clamp((t - tSai) * 4)));
    mTitM(Math.min(clamp((t - P3.passa - 1.15) * 5), 1 - clamp((t - tRola + .1) * 4))); mLinha(clamp((t - tRola - 1.0) * 5));
    const traco = ease(t, P3.passa + .75, P3.passa + 1.45, E.inOutCubic), some = 1 - clamp((t - tSai + .1) * 5);
    liga(mon.ponto(tit[0] + tit[2] / 2, tit[1] - 6), cel.ponto(h1m[0] - 7, h1m[1] + h1m[3] / 2), traco, (t < P3.passa + .7 ? 0 : 1) * some, -130);
    quemC(mon, Math.min(ease(t, P3.a + .3, P3.a + .8, E.outCubic), 1 - clamp((t - tSai) * 4)));
    quemQ(cel, ease(t, P3.passa + 1.0, P3.passa + 1.5, E.outCubic));
    for (const f of texto) f(t);
    op(root, Math.min(ease(t, P3.a, P3.a + .3, E.outCubic), 1 - prog(t, P3.b - .3, P3.b - .02)));
  };
});
