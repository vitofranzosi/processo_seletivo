'use strict';
/* O FILME, versão 2 (3:02). O que mudou em relação à versão 1 (cenas-filme-v1.js), por pedido do
   usuário: o filme passa a mostrar a profundidade do GPS — a configuração do Edital é o primeiro ato
   inteiro, e cada capacidade aparece com a tela real e o nome dela —; abre onde o discurso termina
   ("O caminho até a sua vaga"); e a metáfora do caminho recua: a rota só aparece na virada.

   Tudo o que é interface é captura real do GPS: o certame fictício de `certame/`, dois Editais em
   elaboração derivados de modelos que vêm com o sistema (`certame/modelos.py`) e dois cenários de
   treinamento para a agenda de entrevistas e a banca de heteroidentificação (`certame/cenarios.py`).
   Nenhuma coordenada é estimada.

   Cada cena devolve `update(t)`, com t em segundos do filme; nada depende do quadro anterior. */

const VERDE = '#4ade80', AZUL = '#8ec5ff';
const AZUL_RGB = [96, 165, 250];
const MARCOS = ['Edital', 'Inscrições', 'Avaliação', 'Resultado', 'Convocação', 'Vaga'];

/* ---------- a linha do tempo: o início de cada tomada ---------- */
const M = {
  marca: .7, tese: 5.0,
  // ato 1 — configurar
  modelos: 9.6, listas: 16.3, quadro: 21.6, etapas: 24.3, barema: 30.9, entrevista: 34.0, hetero: 36.6, classificar: 42.0, sorteio: 48.2,
  mural: 53.4, previa: 56.4, edital: 59.6, publicado: 65.8,
  // ato 2 — conduzir
  inscricoes: 73.0, mesa: 78.0, fichaBarema: 80.9, agenda: 89.6, agendaMontada: 91.8, banca: 95.6, ordem: 101.4, resultado: 104.4,
  recurso: 109.2, convocar: 114.4, centro: 121.2,
  // ato 3 — quem busca a vaga
  virada: 128.0, cai: 129.4, celular: 131.4, acesso: 134.6, comprovante: 136.8, situacao: 140.2, espelho: 145.4, convocada: 149.4, vaga: 152.6, saiCelular: 157.4,
  fecho: 158.4, assinatura: 171.6, fim: 182,
};

/* a música: onde o piano entra, onde o pulso anda e onde tudo cala (lido por tools/audio-filme.py) */
for (const t of [M.marca, M.mural, M.centro, M.celular, M.situacao, M.fecho, M.assinatura]) sfx(t, 'piano');
for (const [a, b] of [[M.modelos, M.mural - .4], [M.previa, F.g12.t - .8], [M.inscricoes, F.g15.t - .5], [M.agenda, M.virada - 1.6]]) sfx(a, 'pulso', { d: r2(b - a) });
for (const t of [M.virada + .15, M.assinatura - .45]) sfx(t, 'silencio');

/* o fundo é quase preto; o brilho baixo é verde enquanto o filme anda com quem conduz, azul com
   quem concorre, e volta ao verde na assinatura */
window.FUNDO = (t, g) => {
  g.fillStyle = '#040806'; g.fillRect(0, 0, W, H);
  const p = ease(t, M.cai, M.cai + 1.2, E.inOutCubic) * (1 - ease(t, M.fecho - .4, M.fecho + 1.2, E.inOutCubic));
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
      let rotulo = null;
      if (k.rotulo && (i === 0 || tomadas[i - 1].rotulo !== k.rotulo)) { rotulo = div('rotulo-de-capacidade', root, `<i></i>${k.rotulo}`); sfx(k.de + .1, 'rotulo'); }
      sfx(k.de, 'corte', { n: i ? 1 : 0 });
      for (const m of marcas) if (m.som !== false) sfx(m.a, 'item');
      return { ...k, T: T_, marcas, capa, rotuloEl: rotulo, ate: i + 1 < tomadas.length ? tomadas[i + 1].de : b };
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
      // o rótulo fica enquanto as tomadas seguintes repetem o mesmo nome, e sai com o véu
      ts.forEach((k, i) => {
        if (!k.rotuloEl) return;
        let fim = k.ate; for (let j = i + 1; j < ts.length && ts[j].rotulo === k.rotulo; j++) fim = ts[j].ate;
        const a_ = Math.min(ease(t, k.de + .1, k.de + .5, E.outCubic), 1 - prog(t, fim - .3, fim - .05)) * (1 - v);
        op(k.rotuloEl, a_); tr(k.rotuloEl, `translateY(${r2((1 - ease(t, k.de + .1, k.de + .6, E.outCubic)) * -14)}px)`);
      });
      if (veu) op(veu, v * .88);
      linhas.forEach((f, i) => { f(t); const prox = linhas[i + 1]; if (prox) op(f.tb.root, lerp(1, .42, ease(t, prox.t - .1, prox.t + .5, E.outCubic))); });
      if (selo) op(selo, Math.min(ease(t, a + .4, a + .9, E.outCubic), 1 - prog(t, a + 2.5, a + 3.0)));
      op(root, Math.min(ease(t, a, a + .22, E.outCubic), 1 - prog(t, b - .28, b - .02)));
    };
  });
}

/* =====================================================================================
   ABERTURA — o filme começa onde o discurso termina: a marca, a assinatura e a tese
   ===================================================================================== */
addScene('abertura', 0, M.modelos, root => {
  const svg = newSvg(root);
  const marca = marcaGPS(root, svg, M.marca, M.tese - .3, { y: 400 });
  const assinatura = say(root, ['O caminho até a sua vaga.'], { size: 52, y: 762, cls: 'sent soft' }, M.marca + 1.1, M.tese - .65, { by: 'word', st: .09, d: .8 });
  const t1 = say(root, ['Cada seleção tem as suas regras.'], { size: 112, y: 452, cls: 'impacto' }, F.g01.t - .05, M.modelos - .4, { by: 'word', st: .1, d: .85 });
  const t2 = say(root, ['{No GPS, todas cabem.}'], { size: 112, y: 610, cls: 'impacto' }, F.g01.t + 2.2, M.modelos - .4, { by: 'word', st: .11, d: .85 });
  sfx(F.g01.t, 'frase'); sfx(F.g01.t + 2.2, 'frase', { n: 1 });
  return t => { marca(t); assinatura(t); t1(t); t2(t); op(t1.tb.root, lerp(1, .5, ease(t, F.g01.t + 2.1, F.g01.t + 2.7, E.outCubic))); };
});

/* =====================================================================================
   ATO 1 · CONFIGURAR — o Edital inteiro se configura na tela; cada capacidade, com o seu nome
   ===================================================================================== */
produto('configurar', M.modelos, M.mural, () => [
  { cap: 'rascunho_modelos', de: M.modelos, rotulo: 'Modelos prontos',
    cam: [[M.modelos, [262, 470, 900]], [M.modelos + 2.4, [262, 500, 880], E.lin], [M.listas, [262, 1040, 880], E.inOutCubic]] },
  { cap: 'rascunho_c_perfis', de: M.listas, rotulo: 'Perfis, vagas e listas de concorrência',
    cam: [[M.listas, [286, 1090, 1010]], [M.quadro, [286, 1262, 1010], E.inOutSine]] },
  { cap: 'rascunho_c_perfis', de: M.quadro, rotulo: 'Perfis, vagas e listas de concorrência',
    cam: [[M.quadro, [286, 2372, 1010]], [M.etapas, [290, 2384, 985], E.lin]] },
  { cap: 'rascunho_c_etapas', de: M.etapas, rotulo: 'Etapas sob medida',
    cam: [[M.etapas, [262, 404, 1110]], [M.etapas + 2.3, [262, 410, 1100], E.lin], [M.barema, [262, 896, 1100], E.inOutCubic]] },
  { cap: 'rascunho_c_etapas', de: M.barema, rotulo: 'Barema, item a item',
    cam: [[M.barema, [286, 1372, 1010]], [M.entrevista, [286, 1470, 1000], E.inOutSine]] },
  { cap: 'rascunho2_bolsista_etapas', de: M.entrevista, rotulo: 'Entrevistas',
    cam: [[M.entrevista, [262, 566, 1110]], [M.hetero, [262, 590, 1080], E.lin]] },
  { cap: 'rascunho2_sorteio_etapas', de: M.hetero, rotulo: 'Heteroidentificação',
    cam: [[M.hetero, [262, 1296, 1110]], [M.hetero + 1.8, [262, 1300, 1100], E.lin], [M.classificar, [262, 1560, 1060], E.inOutCubic]],
    marcas: [{ r: achar('rascunho2_sorteio_etapas', 'label', /^Pretos, Pardos e Indígenas \(PPI\)/), a: M.hetero + 3.1, pad: 6 }] },
  { cap: 'rascunho_c_classificacao', de: M.classificar, rotulo: 'Desempate, corte e cadastro de reserva',
    cam: [[M.classificar, [300, 1300, 1060]], [M.classificar + 2.6, [300, 1310, 1050], E.lin], [M.sorteio, [300, 1585, 1050], E.inOutCubic]] },
  { cap: 'rascunho2_sorteio_classificacao', de: M.sorteio, rotulo: 'Sorteio público',
    cam: [[M.sorteio, [262, 1745, 1170]], [M.mural, [262, 1850, 1150], E.inOutSine]] },
], { selo: 'Tela real do GPS · dados fictícios' });

/* o mural: tudo o que acabou de passar, de uma vez — e o que não coube */
addScene('mural', M.mural, M.previa, root => {
  const NOMES = ['Modelos', 'Perfis', 'Vagas', 'Cadastro de reserva', 'Listas de concorrência', 'Cotas', 'Etapas', 'Pesos', 'Nota mínima', 'Barema', 'Entrevistas',
    'Heteroidentificação', 'Critérios de desempate', 'Regra de corte', 'Sorteio público', 'Grupos de prioridade', 'Recursos', 'Cronograma', 'Documentos exigidos'];
  const mural = div('mural', root);
  const fichas = NOMES.map(n => { const s = document.createElement('span'); s.textContent = n; mural.appendChild(s); return s; });
  const frase = say(root, ['E tudo se testa {antes de publicar.}'], { size: 84, y: 800, cls: 'impacto' }, F.g10.t - .05, M.previa - .35, { by: 'word', st: .09, d: .8 });
  sfx(M.mural, 'corte'); sfx(F.g10.t, 'frase');
  return t => {
    fichas.forEach((s, i) => { const a = ease(t, M.mural + .1 + i * .055, M.mural + .6 + i * .055, E.outCubic); op(s, a); tr(s, `translateY(${r2((1 - a) * 18)}px)`); });
    frase(t);
    op(root, Math.min(ease(t, M.mural, M.mural + .2, E.outCubic), 1 - prog(t, M.previa - .25, M.previa - .02)));
  };
});

produto('previa', M.previa, M.publicado, () => [
  { cap: 'previa_classificacao', de: M.previa, rotulo: 'Prévia da classificação',
    cam: [[M.previa, [690, 232, 770]], [M.edital, [708, 258, 742], E.lin]] },
  /* o documento se escreve: uma capa branca desce pela página e a descobre, linha a linha */
  { cap: 'pdf_edital_1', de: M.edital, rotulo: 'O Edital, escrito pelo GPS',
    cam: [[M.edital, [30, 50, 535]], [M.edital + 2.8, [30, 150, 535], E.inOutSine], [M.publicado, [36, 262, 505], E.inOutSine]],
    revela: { de: M.edital + .25, ate: M.edital + 5.0, y0: 56, y1: 590 } },
], { selo: 'Tela real do GPS · dados fictícios' });

produto('publicado', M.publicado, M.inscricoes, () => [
  { cap: 'f0_g_edital', de: M.publicado,
    cam: [[M.publicado, [248, 56, 1190]], [M.publicado + 2.6, [262, 254, 640], E.inOutCubic], [M.inscricoes, [264, 258, 628], E.lin]],
    marcas: [{ r: achar('f0_g_edital', 'li', /^✓ Edital/), a: M.publicado + 2.0, b: M.publicado + 3.2, pad: 3 }] },
], { frase: { veu: F.g12.t - .35, linhas: [{ txt: 'Publicado,', t: F.g12.t, y: 452 }, { txt: '{não se reescreve.}', t: F.g12.t + .75, y: 620 }] } });

/* =====================================================================================
   ATO 2 · CONDUZIR — das inscrições à vaga ocupada
   ===================================================================================== */
produto('inscricoes', M.inscricoes, M.mesa, () => [
  { cap: 'final_inscricoes', de: M.inscricoes, rotulo: 'Inscrições e documentos',
    cam: [[M.inscricoes, [262, 60, 1160]], [M.mesa, [262, 300, 1130], E.inOutSine]],
    revela: { de: M.inscricoes + .4, ate: M.inscricoes + 4.2, y0: 378, y1: 378 + 62 * 18, cor: '#f8f8f8' } },
], { selo: 'Tela real do GPS · dados fictícios' });

produto('mesa', M.mesa, M.agenda, () => {
  const total = achar('mesa_ficha', 'output', /^90 de 100/), linhaDoTotal = achar('mesa_ficha', 'tr', /^Total/);
  const parcelas = [0, 1, 2, 3].map(i => achar('mesa_ficha', 'output', /^\d+$/, i));
  return [
    { cap: 'mesa_ficha_doc', de: M.mesa, rotulo: 'Mesa de avaliação',
      cam: [[M.mesa, [338, 268, 760]], [M.mesa + .4, [334, 264, 768], E.lin], [M.mesa + 2.3, [246, 122, 1178], E.inOutCubic], [M.fichaBarema, [242, 120, 1190], E.lin]] },
    { cap: 'mesa_ficha', de: M.fichaBarema, rotulo: 'Mesa de avaliação',
      cam: [[M.fichaBarema, [258, 690, 1070]], [M.fichaBarema + 1.3, [262, 706, 1040], E.lin], [M.fichaBarema + 2.5, [linhaDoTotal[0] - 18, linhaDoTotal[1] - 205, 820], E.inOutCubic], [M.agenda, [linhaDoTotal[0] - 12, linhaDoTotal[1] - 201, 808], E.lin]],
      marcas: [...parcelas.map((r, i) => ({ r, a: M.fichaBarema + .3 + i * .25, b: M.fichaBarema + 1.4, pad: 7 })),
        { r: total, a: M.fichaBarema + 1.9, b: F.g15.t, pad: 9, som: false }] },
  ];
}, { frase: { veu: F.g15.t - .25, linhas: [{ txt: 'O sistema calcula.', t: F.g15.t, y: 452 }, { txt: 'Quem decide é {a comissão.}', t: F.g16.t, y: 620 }] } });

produto('conduzir', M.agenda, M.virada, () => [
  { cap: 'ag_configurar', de: M.agenda, rotulo: 'Agenda de entrevistas',
    cam: [[M.agenda, [262, 56, 1170]], [M.agendaMontada, [262, 70, 1150], E.lin]],
    marcas: [{ r: achar('ag_configurar', 'p|strong|div|h3', /^Cabem todas as 20 pessoas/), a: M.agenda + .7, pad: 8 }] },
  { cap: 'ag_montada', de: M.agendaMontada, rotulo: 'Agenda de entrevistas',
    cam: [[M.agendaMontada, [262, 112, 1110]], [M.banca, [262, 190, 1010], E.inOutSine]] },
  { cap: 'het_ficha_1_0', de: M.banca, rotulo: 'Banca de heteroidentificação',
    cam: [[M.banca, [262, 150, 1180]], [M.banca + 1.8, [262, 156, 1160], E.lin], [M.ordem, [300, 262, 980], E.inOutCubic]],   // abaixo do cabeçalho, que traz o código do cenário
    marcas: [{ r: achar('het_ficha_1_0', 'p', /^Os demais membros não veem/), a: M.banca + 2.6, pad: 6 }] },
  { cap: 'final_ordem_m2', de: M.ordem, rotulo: 'Classificação por lista',
    cam: [[M.ordem, [262, 196, 1170]], [M.ordem + .9, [262, 200, 1160], E.lin], [M.resultado, [262, 470, 1080], E.inOutCubic]],
    marcas: [{ r: [280, 243, 846, 33], a: M.ordem + .5, b: M.ordem + 2.0, pad: 5 }] },
  { cap: 'pdf_resultado', de: M.resultado, rotulo: 'Resultado em documento oficial',
    cam: [[M.resultado, [30, 56, 535]], [M.resultado + 1.0, [30, 62, 535], E.lin], [M.recurso - .6, [30, 428, 535], E.inOutSine], [M.recurso, [30, 432, 535], E.lin]] },
  { cap: 'final_g_recurso_0', de: M.recurso, rotulo: 'Recursos',
    cam: [[M.recurso, [262, 62, 1130]], [M.recurso + 1.4, [262, 90, 1090], E.lin], [M.convocar, [262, 556, 1040], E.inOutCubic]],
    marcas: [{ r: achar('final_g_recurso_0', 'p', /^Recurso deferido/), a: M.convocar - 1.8, pad: 6 }] },
  { cap: 'final_convocacao', de: M.convocar, rotulo: 'Convocação e documentos',
    cam: [[M.convocar, [262, 372, 1020]], [M.convocar + 2.0, [262, 380, 1000], E.lin], [M.convocar + 5.0, [262, 1206, 1160], E.inOutCubic], [M.centro, [262, 1216, 1150], E.lin]],
    marcas: [{ r: achar('final_convocacao', 'li', /^6 pessoas convocadas/), a: M.convocar + .5, b: M.convocar + 2.2, pad: 4 }] },
  { cap: 'final_centro', de: M.centro, rotulo: 'Centro de Controle',
    cam: [[M.centro, [272, 268, 720]], [M.centro + .8, [274, 266, 730], E.lin], [M.centro + 4.8, [236, 36, 1204], E.inOutCubic], [M.virada, [232, 32, 1212], E.lin]] },
], { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   ATO 3 · QUEM BUSCA A VAGA — o ponto troca de linha, e o celular de Helena conta o resto
   ===================================================================================== */
addScene('candidata', M.virada, M.fecho, root => {
  const Y = 540, AB = 46, XP = 830;
  const svg = newSvg(root);
  const azul = linhaDeLuz(svg, AZUL), verde = linhaDeLuz(svg, VERDE), ponto = pontoDeLuz(svg);
  const v1 = say(root, ['Do outro lado,'], { size: 104, y: 330, cls: 'impacto' }, F.g24.t - .05, M.celular - .25, { by: 'word', st: .11, d: .85 });
  const v2 = say(root, ['{quem busca a vaga.}'], { size: 104, y: 752, cls: 'impacto azul' }, M.cai - .1, M.celular - .25, { by: 'word', st: .12, d: .8 });
  sfx(M.virada + .1, 'linha'); sfx(M.cai, 'cai'); sfx(M.celular, 'celular'); sfx(M.espelho, 'espelho');

  /* o celular: seis telas do portal, na ordem em que Helena as vive */
  const LARG = 560, ALT = 1210, MOLD = 16, CX = 520, TOPO = 58, k = LARG / 390;
  const cel = div('celular', root); cel.style.width = (LARG + 2 * MOLD) + 'px'; cel.style.height = (ALT + 2 * MOLD) + 'px';
  const nota = achar('f4_h_acompanhamento', 'p', /^Habilitada · pontuação 90/), parcela = achar('f4_h_acompanhamento', 'p', /^Máxima 30 · pontuação reconhecida 27/);
  const planos = [
    { cap: 'f0_m_vitrine', de: M.celular, rola: [[M.celular, 40], [M.celular + 1.2, 40], [M.acesso, 300, E.inOutCubic]],
      marcas: [{ r: ['f0_m_vitrine', 'a', /^Seleção de estudantes/], a: M.celular + 2.0 }] },
    { cap: 'f0_m_acesso', de: M.acesso, rola: [[M.acesso, 40]],
      marcas: [{ r: ['f0_m_acesso', 'span', /Não precisa de senha/], a: M.acesso + .5 }] },
    /* só o alto do comprovante: mais abaixo a página mostra CPF, e-mail e telefone. São fictícios,
       mas um CPF válido pode coincidir com o de alguém. */
    { cap: 'f1_h_comprovante', de: M.comprovante, rola: [[M.comprovante, 24]],
      marcas: [{ r: ['f1_h_comprovante', 'p', /^✓ Inscrição enviada/], a: M.comprovante + .5 }] },
    { cap: 'f4_h_acompanhamento', de: M.situacao, rola: [[M.situacao, 300], [M.situacao + 3.4, 300], [M.espelho - .15, nota[1] - 235, E.inOutCubic]],
      marcas: [{ r: nota, a: M.espelho, som: false }, { r: parcela, a: M.espelho + .5, som: false }] },
    { cap: 'f9c_h_convocacao', de: M.convocada, rola: [[M.convocada, 130], [M.convocada + .8, 130], [M.convocada + 2.0, 330, E.inOutCubic]],
      marcas: [{ r: ['f9c_h_convocacao', 'section', /^Seu próximo passo/], a: M.convocada + 2.1 }] },
    { cap: 'final_h_convocacao', de: M.vaga, rola: [[M.vaga, 150], [M.vaga + 2.0, 150], [M.vaga + 3.4, 560, E.inOutCubic]],
      marcas: [{ r: ['final_h_convocacao', 'h2', /^Resultado registrado: Vaga aceita/], a: M.vaga + .6, b: M.vaga + 2.2 }, { r: ['final_h_convocacao', 'section', /^Onde você está/], a: M.vaga + 3.6 }] },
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
    ...dizer([['Helena encontra', 250], ['a seleção.', 346, .5]], F.g25.t, M.acesso - .15),
    ...dizer([['E se inscreve', 250], ['{sem senha.}', 346, .6, true]], M.acesso + .3, M.situacao - .15),
    ...dizer([['Cada ato chega como', 250], ['{um próximo passo.}', 346, 1.15, true]], F.g26.t, M.convocada - .15),
    ...dizer([['Convocada,', 250], ['{sabe o que fazer.}', 346, .6, true]], M.convocada + .4, M.vaga - .15),
    ...dizer([['Até o último:', 250], ['{a vaga.}', 346, .85, true]], F.g27.t, M.saiCelular - .1),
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
   FECHO — o propósito, as duas peças da mesma estratégia, e a assinatura
   ===================================================================================== */
addScene('fecho', M.fecho, M.fim, root => {
  const svg = newSvg(root);
  const p1 = say(root, ['Menos barreiras entre as pessoas'], { size: 100, y: 452, cls: 'impacto' }, F.g28.t - .05, F.g29.t - .5, { by: 'word', st: .1, d: .85 });
  const p2 = say(root, ['{e a educação pública.}'], { size: 100, y: 600, cls: 'impacto' }, F.g28.t + 1.5, F.g29.t - .5, { by: 'word', st: .11, d: .85 });
  const a1 = say(root, ['O Ifes Ads aproxima as pessoas das oportunidades.'], { size: 62, y: 462, cls: 'impacto' }, F.g29.t - .05, M.assinatura - .7, { by: 'word', st: .07, d: .8 });
  const a2 = say(root, ['O GPS organiza {o caminho até a vaga.}'], { size: 62, y: 582, cls: 'impacto' }, F.g29.t + 3.0, M.assinatura - .7, { by: 'word', st: .08, d: .8 });
  const marca = marcaGPS(root, svg, M.assinatura, null, { y: 400 });
  const assinatura = say(root, ['O caminho até a sua vaga.'], { size: 52, y: 762, cls: 'sent soft' }, M.assinatura + 1.5, null, { by: 'word', st: .09, d: .9 });
  const casa = say(root, ['Cefor · Ifes'], { size: 26, y: 912, cls: 'rotulo' }, M.assinatura + 3.8, null, { by: 'char', st: .03, d: .7 });
  casa.tb.root.style.color = '#9fd8b2';
  sfx(F.g28.t, 'frase'); sfx(F.g29.t, 'frase', { n: 1 });
  return t => {
    p1(t); p2(t); a1(t); a2(t); marca(t); assinatura(t); casa(t);
    op(a1.tb.root, lerp(1, .5, ease(t, F.g29.t + 2.9, F.g29.t + 3.5, E.outCubic)));
    op(root, Math.min(ease(t, M.fecho, M.fecho + .3, E.outCubic), 1 - prog(t, M.fim - 4.0, M.fim - .6)));
  };
});
