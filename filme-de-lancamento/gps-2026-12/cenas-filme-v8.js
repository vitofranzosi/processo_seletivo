'use strict';
/* O FILME, versão 8 (4:07). A narração é a da versão 7, com a fala do assistente encurtada; o que
   mudou foi a imagem, a pedido de quem viu a folha de cenas: eram 36 tomadas em tela cheia, quase
   todas com a mesma composição. Agora são três modos, alternados:

     · visão geral: a tela de borda a borda, para situar;
     · aproximação: a tela numa janela sob a faixa do rótulo (`janela`), fechada no que a fala
       aponta, com a letra da interface acima de 30 px no quadro de 1080;
     · recorte: um pedaço contíguo da tela real, ampliado sobre o fundo do filme, com a frase em
       letra grande (`recorte`) — a restrição da heteroidentificação, as regras do sorteio e o
       cartão público da seleção, que abre e fecha as inscrições sozinho.

   E a operação passa a acontecer na tela: o cursor clica os dois botões de classificar e os dois
   de convocar, a agenda e a classificação se preenchem linha a linha, o documento do resultado se
   escreve. O cursor e o preenchimento em sequência são recurso de montagem entre duas telas reais:
   o sistema troca de página, não anima. cenas-filme-v7.js guarda a anterior.

   Versão 7 (4:11). É a versão 6 com seis falas novas ou reescritas, para a narração dizer dois
   atributos que as telas já mostravam. Flexibilidade: os três "Diferentes…" caem sobre a biblioteca
   de modelos, cada um acendendo o que a tela tem daquilo (públicos, critérios, formas de seleção).
   Eficiência operacional: o que o GPS faz sozinho leva o selo "automático" no rótulo, e o bloco da
   comissão termina em "O GPS simplifica a operação. A comissão mantém o controle.", sobre o Centro
   de Controle. Ordem e telas são as da versão 5 (cenas-filme-v6.js guarda a anterior).

   Versão 6 (3:57). É a versão 5 com nove falas revistas, para dizer também por que o GPS
   existe: a abertura começa pelo que uma vaga significa, com pausa antes da tese; as garantias valem
   "para quem organiza e para quem concorre"; o lado da candidata e o fecho foram reescritos, mais
   pausados; e a assinatura é dita. A ordem e as telas são as da versão 5 (cenas-filme-v5.js).

   Versão 5 (3:47). A seleção contada na ordem em que acontece, com três trocas de lado:

     1 · a equipe configura e publica (o que era o primeiro ato, inteiro);
     2 · do outro lado, quem busca a vaga descobre a seleção, entende e se inscreve;
     3 · de volta, a comissão conduz — e cada ato diz quanto custa: conferir e confirmar;
     4 · do outro lado, a candidata vê o que foi publicado e segue até a vaga.

   Sobre a versão 4 (cenas-filme-v4.js), a pedido do usuário: as cenas são as mesmas, reordenadas; o
   que entrou foi a operação pelo esforço ("Configura uma vez. Depois, é conferir e confirmar",
   classificar e convocar em dois cliques, "publicou, está no ar"), a conferência que impede publicar
   o que não fecha, a página pública das seleções e o resultado no celular da candidata. A passagem
   entre os lados é a rota das duas linhas, que antes aparecia uma vez só.

   Tudo o que é interface é captura real do GPS: o certame fictício de `certame/`, dois Editais em
   elaboração derivados de modelos que vêm com o sistema (`certame/modelos.py`) e dois cenários de
   treinamento para a agenda de entrevistas e a banca de heteroidentificação (`certame/cenarios.py`).
   Nenhuma coordenada é estimada.

   Cada cena devolve `update(t)`, com t em segundos do filme; nada depende do quadro anterior. */

const VERDE = '#4ade80', AZUL = '#8ec5ff';
const AZUL_RGB = [96, 165, 250], VERMELHO_RGB = [248, 113, 113];

/* ---------- a linha do tempo: o início de cada tomada ---------- */
const M = {
  marca: .7, tese: 6.4, tese2: 10.2,
  // 1 · a equipe configura e publica
  modelos: 14.9, listas: 26.3, quadro: 30.2, etapas: 34.3, barema: 40.9, entrevista: 44.0, hetero: 46.6, classificar: 52.0, sorteio: 58.2,
  mural: 63.4, previa: 66.4, confere: 68.2, impede: 69.6, edital: 72.0, publicado: 78.2, retificacao: 82.6, garantias: 87.6,
  // 2 · do outro lado: quem busca a vaga descobre, entende e se inscreve
  virada: 94.2, cai: 95.6, simples: 97.0, vitrine: 102.0, portal: 105.6, linguagem: 110.0, ia: 113.4, iaResposta: 116.4,
  inscricao: 124.5, celular: 125.3, comprovante: 127.9,
  // 3 · de volta: a comissão conduz, e cada ato custa pouco
  volta: 130.5, sobe: 131.7, teseOp: 133.3, inscricoes: 137.9, chegam: 142.5, mesa: 145.2, fichaBarema: 148.1, agenda: 155.8, agendaMontada: 158.3, banca: 161.8,
  ordem: 167.2, confirma: 169.4, ordemFeita: 171.4, resultado: 173.8, noAr: 176.3, recurso: 178.6,
  convocar: 183.4, convConfere: 185.6, proximo: 187.0, centro: 189.4,
  // 4 · do outro lado: a candidata acompanha até a vaga
  desce: 200.4, cai3: 201.6, passos: 204.0, acompanha: 206.8, espelho: 210.4, convocada: 213.0, vaga: 216.2, saiCelular: 221.4,
  fecho: 222.4, assinatura: 235.6, fim: 247.4,
};

/* a música: onde o piano entra, onde o pulso anda e onde tudo cala (lido por tools/audio-filme.py) */
for (const t of [M.marca, M.mural, M.garantias, M.simples, M.ia, M.teseOp, M.centro, M.assinatura]) sfx(t, 'piano');
/* a passagem para o fecho: o piano entra com Helena, recomeça na notícia da vaga e de novo no
   propósito; cada entrada corta a anterior (`d`), para duas frases do piano não se cruzarem. A
   trilha sobe 2 dB da vaga até a assinatura (`cresce`). Ninguém ouviu: é desenho, não escuta. */
sfx(M.acompanha, 'piano', { d: r2(F.g27.t - .3 - M.acompanha) });
sfx(F.g27.t - .3, 'piano', { d: r2(F.g28.t - .5 - (F.g27.t - .3)) });
sfx(F.g28.t - .5, 'piano');
sfx(M.vaga, 'cresce', { d: r2(M.assinatura - M.vaga) });
for (const [a, b] of [[M.modelos, M.mural - .4], [M.previa, F.g12.t + 1.6], [M.vitrine, M.volta - .6], [M.inscricoes, F.g15.t - .5], [M.agenda, M.desce - .6]]) sfx(a, 'pulso', { d: r2(b - a) });
for (const t of [M.virada + .15, M.assinatura - .45]) sfx(t, 'silencio');

/* o fundo acompanha o lado: verde com a equipe, azul com quem busca a vaga */
window.FUNDO = (t, g) => {
  g.fillStyle = '#040806'; g.fillRect(0, 0, W, H);
  const vira = (a, d = 1.2) => ease(t, a, a + d, E.inOutCubic);
  const p = vira(M.cai) - vira(M.sobe) + vira(M.cai3) - vira(M.fecho - .4, 1.6);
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
/* A marca do GPS, desenhada como na vinheta do estudo de identidade (marca.js): um ponto verde se
   alonga e desenha os degraus; quando o caminho termina, surge o destino, em vermelho; o símbolo
   abre espaço e a sigla chega. A forma é a do arquivo, sem brilho nem contorno a mais: uma marca em
   avaliação não se enfeita. Devolve update(t), com `sigla` (o instante em que a sigla entra) para as
   cenas acertarem o que vem depois.
   o = { y: centro vertical, k: escala, traco: duração do desenho, sai: [início, fim] da saída } */
function marcaGPS(root, svg, t0, sai, o = {}) {
  const k = o.k ?? 3, cy = o.y ?? 470, dur = o.traco ?? 1.15;
  const tTraco = t0 + .4, tChega = tTraco + dur + .1, tSigla = tChega + .5;
  const g = svgEl('g', svg);
  // a semente é um quadrado de cantos redondos, da largura do traço: ao partir, os cantos se desfazem
  const semente = svgEl('rect', g, { fill: MARCA.verde });
  const caminho = svgEl('path', g, { d: MARCA.caminho, fill: 'none', stroke: MARCA.verde, 'stroke-width': 18, 'stroke-linejoin': 'round', 'stroke-linecap': 'butt', pathLength: 1 });
  const [px, py, pr] = MARCA.ponto;
  const onda = svgEl('circle', g, { cx: px, cy: py, fill: 'none', stroke: MARCA.vermelho, 'stroke-width': 1.2 });
  const ponto = svgEl('circle', g, { cx: px, cy: py, fill: MARCA.vermelho });
  const sigla = svgEl('g', g);
  svgEl('path', svgEl('g', sigla, { transform: MARCA.siglaG }), { d: MARCA.sigla, transform: MARCA.siglaT, fill: MARCA.branco });
  sfx(tTraco, 'linha'); sfx(tChega, 'marca');
  // sozinho, o símbolo fica no centro do quadro; com a sigla, quem fica no centro é a assinatura inteira
  const xSo = W / 2 - 50 * k, xJunto = W / 2 - MARCA.larg / 2 * k, y0 = cy - 47.34 * k;
  const f = t => {
    const on = t >= t0 - .05 && (sai == null || t < sai + .05); show(g, on); if (!on) return;
    const m = 9 * clamp(spring(t - t0, 3.0, .6), 0, 1.3);
    setA(semente, 'x', r2(9 - m)); setA(semente, 'y', r2(85.679 - m)); setA(semente, 'width', r2(2 * m)); setA(semente, 'height', r2(2 * m));
    setA(semente, 'rx', r2(m * (1 - prog(t, tTraco - .05, tTraco + .16))));
    const p = ease(t, tTraco, tTraco + dur, E.inOutCubic);
    setA(caminho, 'stroke-dasharray', `${r2(p * 1000) / 1000} 2`); show(caminho, p > 0);
    setA(ponto, 'r', r2(pr * clamp(spring(t - tChega, 2.6, .5), 0, 1.4)));
    const q = prog(t, tChega, tChega + .7);
    setA(onda, 'r', r2(lerp(pr, pr + 15, E.outCubic(q)))); setA(onda, 'opacity', r2(t < tChega ? 0 : (1 - q) * .7));
    const abre = ease(t, tSigla - .15, tSigla + .75, E.inOutCubic), vem = ease(t, tSigla, tSigla + .7, E.outCubic);
    setA(sigla, 'opacity', r2(vem)); setA(sigla, 'transform', `translate(${r2((1 - vem) * 10)} 0)`);
    const s = sai == null ? 0 : E.inCubic(prog(t, sai - .4, sai)), e = lerp(1, 1.05, s);
    setA(g, 'transform', `translate(${W / 2} ${cy}) scale(${r2(e * 1000) / 1000}) translate(${-W / 2} ${-cy}) translate(${r2(lerp(xSo, xJunto, abre))} ${r2(y0)}) scale(${k})`);
    setA(g, 'opacity', r2(1 - s));
  };
  f.sigla = tSigla;
  return f;
}

/* Um momento de PRODUTO: tomadas com corte seco entre elas.
   tomada = { cap, de, cam: [[t, [x, y, w], ease], ...], marcas: [{ r, a, b, pad, cor }],
              janela,                       // a tela numa janela sob a faixa do rótulo, e não de borda a borda
              revela: { de, ate, y0, y1 }   // uma capa desce e descobre a página; com `linhas`, desce em degraus
                    | { de, ate, linhas: [y…], x, w, cor },
              cliques: [{ r, t }] }         // o cursor vai até a caixa `r` e clica em `t`
   frase  = { veu, linhas: [{ txt, t, y, size }], apaga } — a tela desfoca e a frase fica só. */
const JANELA = [48, 132, 1824, 968];
function produto(nome, a, b, tomadas_, o_ = {}) {
  addScene(nome, a, b, root => {
    // as tomadas chegam como função: `achar` só funciona depois que as capturas foram carregadas
    const tomadas = typeof tomadas_ === 'function' ? tomadas_() : tomadas_, o = typeof o_ === 'function' ? o_() : o_;
    const ts = tomadas.map((k, i) => {
      const T_ = tela(root, k.cap, k.janela ? JANELA : [0, 0, W, H]); T_.el.classList.add(k.janela ? 'janela' : 'cheia');
      const marcas = (k.marcas || []).map(m => ({ ...m, set: T_.marca(m.r, m.pad ?? 6, m.cor) }));
      let capa = null;
      if (k.revela) {
        capa = div('capa', T_.cam); capa.style.left = (k.revela.x ?? 0) + 'px'; capa.style.width = (k.revela.w ?? T_.s.w) + 'px';
        capa.style.height = (T_.s.h + 200) + 'px'; capa.style.setProperty('--cor', k.revela.cor || '#fff');
      }
      // o cursor mora na captura, como os destaques: acompanha a câmera e mantém o tamanho no quadro
      const cliques = (k.cliques || []).map(c => {
        const anel = div('anel-do-clique', T_.cam), seta = div('cursor', T_.cam, CURSOR);
        sfx(c.t, 'item');
        return { ...c, anel, seta, x: c.r[0] + c.r[2] * (c.fx ?? .5), y: c.r[1] + c.r[3] * .58 };
      });
      let rotulo = null;
      if (k.rotulo && (i === 0 || tomadas[i - 1].rotulo !== k.rotulo)) { rotulo = div('rotulo-de-capacidade', root, `<i></i>${k.rotulo}`); sfx(k.de + .1, 'rotulo'); }
      sfx(k.de, 'corte', { n: i ? 1 : 0 });
      for (const m of marcas) if (m.som !== false) sfx(m.a, 'item');
      return { ...k, T: T_, marcas, capa, cliques, rotuloEl: rotulo, ate: i + 1 < tomadas.length ? tomadas[i + 1].de : b };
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
        if (k.capa) {
          const R = k.revela; let y;
          if (R.linhas) {   // em degraus: uma linha de cada vez, cada uma assentando depressa
            const n = R.linhas.length - 1, fi = prog(t, R.de, R.ate) * n, i = Math.min(n - 1, Math.floor(fi));
            y = fi >= n ? R.linhas[n] : lerp(R.linhas[i], R.linhas[i + 1], E.outCubic(clamp((fi - i) / .55)));
          } else y = lerp(R.y0, R.y1, ease(t, R.de, R.ate, R.curva || E.inOutSine));
          setS(k.capa, 'top', r2(y) + 'px');
        }
        for (const c of k.cliques) {
          const e = 1 / k.T.k, chega = ease(t, c.t - .85, c.t - .15, E.inOutCubic), aperta = 1 - .14 * Math.max(0, 1 - Math.abs(t - c.t) / .09);
          op(c.seta, clamp((t - c.t + .95) * 6));
          tr(c.seta, `translate(${r2(c.x + (1 - chega) * 190 * e)}px,${r2(c.y + (1 - chega) * 130 * e)}px) scale(${r2(e * aperta * 1000) / 1000})`);
          const p = prog(t, c.t, c.t + .42);
          op(c.anel, t < c.t ? 0 : (1 - p) * .9);
          tr(c.anel, `translate(${r2(c.x)}px,${r2(c.y)}px) scale(${r2(e * lerp(.25, 1.25, E.outCubic(p)) * 1000) / 1000})`);
        }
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
/* a seta do cursor: o desenho comum de um ponteiro, com a ponta na origem */
const CURSOR = '<svg width="34" height="46" viewBox="0 0 17 23"><path d="M1 1v17.2l4.2-3.9 2.9 6.9 2.8-1.2-2.9-6.8h6z" fill="#fff" stroke="#0b1a12" stroke-width="1.3" stroke-linejoin="round"/></svg>';

/* Um RECORTE: um pedaço contíguo da tela real (`rec`, em px da página), ampliado `esc` vezes e posto
   sobre o fundo do filme, com a frase em letra grande. Nada é redesenhado: é a mesma captura, vista
   de perto. `estados` troca a captura por baixo do mesmo recorte (a mesma página, noutro dia).
   o = { cap | estados: [{ cap, de }], rec, esc, X, Y, marcas: [{ r, a, b, cor }], rotulo, selo,
         textos(root) → [funções de say], extra(root, cartao) → update(t) } */
function recorte(nome, a, b, o) {
  addScene(nome, a, b, root => {
    const estados = o.estados || [{ cap: o.cap, de: a }], esc = o.esc, [rx, ry, rw, rh] = o.rec;
    const cartao = div('recorte-de-tela', root);
    Object.assign(cartao.style, { width: rw * esc + 'px', height: rh * esc + 'px' });
    const faces = estados.map(e => {
      const c = SHOTS[e.cap]; if (!c) throw new Error('captura ausente: ' + e.cap);
      const f = div('face', cartao);
      Object.assign(f.style, { backgroundImage: `url("${c.src}")`, backgroundSize: `${c.w * esc}px ${c.h * esc}px`, backgroundPosition: `${-rx * esc}px ${-ry * esc}px` });
      return f;
    });
    const marcas = (o.marcas || []).map(m_ => {
      const m = { ...m_, r: m_.r.depois ? m_.r.depois() : m_.r };
      const el = div('marca-ia', cartao), cor = m.cor || [22, 163, 74], pad = m.pad ?? 6;
      Object.assign(el.style, { left: ((m.r[0] - rx) * esc - pad) + 'px', top: ((m.r[1] - ry) * esc - pad) + 'px', width: (m.r[2] * esc + 2 * pad) + 'px', height: (m.r[3] * esc + 2 * pad) + 'px',
        boxShadow: `0 0 0 4px rgb(${cor}), 0 0 28px 5px rgba(${cor},.38)` });
      if (m.som !== false) sfx(m.a, 'item');
      return { ...m, el };
    });
    const rot = o.rotulo ? div('rotulo-de-capacidade', root, `<i></i>${o.rotulo}`) : null;
    const textos = o.textos ? o.textos(root) : [];
    const selo = o.selo ? div('selo-de-tela', root, 'Tela real do GPS · dados fictícios') : null;
    const extra = o.extra ? o.extra(root, cartao) : null;
    sfx(a, 'corte'); sfx(a + .1, 'celular'); if (rot) sfx(a + .1, 'rotulo');
    return t => {
      const sobe = ease(t, a, a + .9, E.outExpo);
      op(cartao, clamp((t - a) * 5)); tr(cartao, `translate(${o.X}px,${r2(o.Y + (1 - sobe) * 260)}px)`);
      faces.forEach((f, i) => op(f, i === 0 ? 1 : clamp((t - estados[i].de) / .28)));
      for (const m of marcas) op(m.el, Math.min(clamp((t - m.a) * 5), 1 - clamp((t - (m.b ?? b + 1)) * 5)));
      if (rot) { op(rot, Math.min(ease(t, a + .1, a + .5, E.outCubic), 1 - prog(t, b - .3, b - .05))); tr(rot, `translateY(${r2((1 - ease(t, a + .1, a + .6, E.outCubic)) * -14)}px)`); }
      for (const f of textos) f(t);
      if (extra) extra(t);
      if (selo) op(selo, Math.min(ease(t, a + .5, a + 1.0, E.outCubic), 1 - prog(t, b - .9, b - .4)));
      op(root, Math.min(ease(t, a, a + .22, E.outCubic), 1 - prog(t, b - .28, b - .02)));
    };
  });
}
/* a frase de um recorte: uma linha, que encolhe até caber em `maxW` */
const linhaDe = (root, txt, o, t0, t1) => say(root, [txt], { size: o.size, x: o.x, y: o.y, ax: o.ax, maxW: o.maxW, cls: 'impacto' + (o.azul ? ' azul' : ''), align: o.ax === 0 ? 'left' : undefined }, t0, t1, { by: 'word', st: .1, d: .8 });

/* =====================================================================================
   ABERTURA — o filme começa onde o discurso termina: a marca, a assinatura e a tese
   ===================================================================================== */
addScene('abertura', 0, M.modelos, root => {
  const svg = newSvg(root);
  // a assinatura da marca: a logo e, logo abaixo, a frase — na proporção do estudo de identidade
  const marca = marcaGPS(root, svg, M.marca, M.tese - .3, { y: 450, k: 3 });
  const assinatura = say(root, ['O caminho até a sua vaga.'], { size: 70, y: 712, cls: 'sent soft' }, marca.sigla + .75, M.tese - .65, { by: 'word', st: .09, d: .8 });
  /* a primeira frase fica sozinha no quadro, e sai antes de a tese entrar: a pausa é dela */
  const v1 = say(root, ['Uma vaga pode mudar'], { size: 112, y: 452, cls: 'impacto' }, F.n06.t - .05, M.tese2 - .45, { by: 'word', st: .1, d: .85 });
  const v2 = say(root, ['{uma trajetória.}'], { size: 112, y: 610, cls: 'impacto' }, F.n06.t + 1.15, M.tese2 - .45, { by: 'word', st: .12, d: .85 });
  const t1 = say(root, ['Cada seleção tem as suas regras.'], { size: 112, y: 452, cls: 'impacto' }, F.g01.t + .1, M.modelos - .4, { by: 'word', st: .1, d: .85 });
  const t2 = say(root, ['{No GPS, todas cabem.}'], { size: 112, y: 610, cls: 'impacto' }, F.g01.t + 2.35, M.modelos - .4, { by: 'word', st: .11, d: .85 });
  sfx(F.n06.t, 'frase'); sfx(F.g01.t + .1, 'frase'); sfx(F.g01.t + 2.35, 'frase', { n: 1 });
  return t => { marca(t); assinatura(t); v1(t); v2(t); t1(t); t2(t); op(t1.tb.root, lerp(1, .5, ease(t, F.g01.t + 2.25, F.g01.t + 2.85, E.outCubic))); };
});

/* Os três tempos da fala n08, medidos na voz (tools/pausas-da-fala.py), e o que cada um acende na
   biblioteca: os públicos, no filtro; depois, nas etiquetas dos modelos, os critérios e as formas de
   seleção. O corte da primeira tomada para a segunda cai no segundo "Diferentes". */
const TEMPOS_DA_TRIADE = [0, 1.86, 3.77], T_CRITERIOS = r2(F.n08.t + TEMPOS_DA_TRIADE[1] - .12);
function TRIADE(tomada) {
  const li = (re, n = 0) => achar('rascunho_modelos', 'li', re, n);
  const quando = k => F.n08.t + TEMPOS_DA_TRIADE[k] + .12, sai = F.g02.t + .5;
  if (tomada === 0) {
    const de = li(/^Estudantes$/), ate = li(/^Outras seleções$/);
    return [{ r: [de[0], de[1], ate[0] + ate[2] - de[0], de[3]], a: quando(0), pad: 6 }];
  }
  const grupo = (k, rs, a0) => rs.map((r, i) => ({ r, a: (a0 ?? quando(k)) + i * .12, b: sai, pad: 5, som: i === 0 && a0 == null }));
  return [
    ...grupo(0, [li(/^Tutores$/, 1), li(/^Estudantes$/, 1)], T_CRITERIOS),          // os públicos seguem acesos nas etiquetas
    ...grupo(1, [li(/^Classificação por pontuação$/), li(/^Ações afirmativas$/), li(/^Barema$/)]),
    ...grupo(2, [li(/^Sorteio$/), li(/^Cadastro de reserva$/), li(/^Documentos na convocação$/)]),
  ];
}

/* uma caixa pedida fora de cena: devolve a promessa, e `recorte` a resolve ao montar */
const achar_ = (...args) => ({ depois: () => achar(...args) });

/* o selo do que o sistema faz sozinho: vai dentro do rótulo da capacidade */
const AUTO = ' <b class="auto">automático</b>';

/* =====================================================================================
   A EQUIPE CONFIGURA — o Edital inteiro se configura na tela; cada capacidade, com o seu nome
   ===================================================================================== */
/* Os tempos das falas vêm da voz (tools/pausas-da-fala.py): em g03 a enumeração das listas começa a
   3,54 s; em g04, "com peso e nota mínima" a 4,35 s; em g07, "só para quem concorre" a 2,22 s; em
   g08, os três critérios a 1,73 s; em g09, "que qualquer pessoa confere" a 2,49 s. */
const T_ETAPA = r2(F.g04.t + 2.2), T_RESERVA = r2(F.g07.t + 2.0), T_DESEMPATE = r2(F.g08.t + 1.6);
produto('configurar', M.modelos, T_RESERVA, () => {
  const P = 'rascunho_c_perfis', ET = 'rascunho_c_etapas';
  // o rótulo de cada lista e o campo logo abaixo dele (20 + 3 + 40 px)
  const vagas = n => { const l = achar(P, 'label', [/^Ampla concorrência$/, /^Pessoas com deficiência \(PCD\)$/, /^Pessoas pretas, pardas e indígenas \(PPI\)$/][n]); return [l[0] - 4, l[1] - 2, 330, 67]; };
  // a legenda de um critério do barema: a categoria e o nome, na mesma linha
  const legenda = n => { const c = achar(ET, 'span', /^CRITÉRIO DO BAREMA \d DE 4$/, n), nome = achar(ET, 'span', [/^Titulação na área da Educação$/, /^Experiência docente na educação profissional$/][n]); return [c[0] - 4, nome[1] - 4, nome[0] + nome[2] - c[0] + 8, nome[3] + 8]; };
  const pontos = n => achar(ET, 'input', /^30$/, n);
  const carater = achar(ET, 'label', /^Eliminatória$/, 1), classif = achar(ET, 'label', /^Classificatória$/, 1);
  const peso = achar(ET, 'label', /^Peso/, 1), notaMin = achar(ET, 'label', /^Nota mínima/, 0);
  return [
  // "Diferentes públicos": o filtro da biblioteca, de perto
  { cap: 'rascunho_modelos', de: M.modelos, rotulo: 'Modelos prontos',
    cam: [[M.modelos, [262, 112, 830]], [T_CRITERIOS, [262, 118, 815], E.lin]],
    marcas: TRIADE(0) },
  // "Diferentes critérios", "Diferentes formas de seleção": as etiquetas dos modelos; depois, a biblioteca desce
  { cap: 'rascunho_modelos', de: T_CRITERIOS, rotulo: 'Modelos prontos',
    cam: [[T_CRITERIOS, [270, 520, 830]], [F.g02.t - .1, [270, 526, 818], E.lin], [F.g02.t + 1.6, [262, 1000, 900], E.inOutCubic], [M.listas, [262, 1040, 900], E.lin]],
    marcas: TRIADE(1) },
  // visão geral: as listas de concorrência do Perfil
  { cap: P, de: M.listas, rotulo: 'Perfis, vagas e listas de concorrência',
    cam: [[M.listas, [286, 1052, 1010]], [M.quadro, [286, 1200, 1000], E.inOutSine]] },
  // aproximação: o quadro de vagas, e cada lista acende quando a fala a diz
  { cap: P, de: M.quadro, rotulo: 'Perfis, vagas e listas de concorrência', janela: true,
    cam: [[M.quadro, [270, 2392, 760]], [M.etapas, [274, 2398, 740], E.lin]],
    marcas: [0, 1, 2].map(n => ({ r: vagas(n), a: F.g03.t + [3.6, 4.3, 5.55][n], pad: 5 })) },
  // visão geral: as Etapas do Edital
  { cap: ET, de: M.etapas, rotulo: 'Etapas sob medida', janela: true,
    cam: [[M.etapas, [262, 376, 1110]], [T_ETAPA, [262, 420, 1090], E.lin]] },
  // aproximação: o caráter de uma Etapa; depois, o peso e a nota mínima
  { cap: ET, de: T_ETAPA, rotulo: 'Etapas sob medida', janela: true,
    cam: [[T_ETAPA, [660, 900, 740]], [F.g04.t + 3.9, [664, 904, 730], E.lin], [F.g04.t + 4.6, [284, 940, 730], E.inOutCubic], [M.barema, [286, 944, 722], E.lin]],
    marcas: [{ r: [carater[0] - 6, carater[1] - 3, 124, classif[1] + classif[3] - carater[1] + 6], a: T_ETAPA + .3, b: F.g04.t + 4.3, pad: 6 },
      { r: [peso[0], peso[1], 290, 64], a: F.g04.t + 4.7, pad: 6 }, { r: [notaMin[0], notaMin[1], 164, 64], a: F.g04.t + 5.15, pad: 6, som: false }] },
  // o barema: dois critérios no quadro, e cada um acende — item a item
  { cap: ET, de: M.barema, rotulo: 'Barema, item a item',
    cam: [[M.barema, [286, 1380, 1010]], [M.entrevista, [286, 1388, 1000], E.lin]],
    marcas: [0, 1].flatMap(n => [{ r: legenda(n), a: M.barema + .35 + n * 1.0, pad: 4 }, { r: pontos(n), a: M.barema + .5 + n * 1.0, pad: 5, som: false }]) },
  // aproximação: a Etapa de entrevista, num Edital nascido de outro modelo
  { cap: 'rascunho2_bolsista_etapas', de: M.entrevista, rotulo: 'Entrevistas', janela: true,
    cam: [[M.entrevista, [288, 556, 800]], [M.hetero, [290, 560, 780], E.lin]],
    marcas: [{ r: achar('rascunho2_bolsista_etapas', 'span', /^Entrevista$/), a: M.entrevista + .45, pad: 6 }] },
  // visão geral: a Etapa de verificação; a restrição a quem concorre pela reserva vem no recorte
  { cap: 'rascunho2_sorteio_etapas', de: M.hetero, rotulo: 'Heteroidentificação',
    cam: [[M.hetero, [262, 1232, 1110]], [T_RESERVA, [262, 1238, 1090], E.lin]],
    marcas: [{ r: achar('rascunho2_sorteio_etapas', 'span', /^Verificação da veracidade da autodeclaração/), a: M.hetero + .5, pad: 6 }] },
  ];
}, { selo: 'Tela real do GPS · dados fictícios' });

/* recorte: a quem a Etapa se aplica — é a tela dizendo "só para quem concorre pela reserva" */
recorte('reserva', T_RESERVA, M.classificar, {
  cap: 'rascunho2_sorteio_etapas', rec: [289, 1664, 440, 126], esc: 3, X: 300, Y: 500, selo: true,
  marcas: [{ r: achar_('rascunho2_sorteio_etapas', 'label', /^Só as inscrições destas Modalidades$/, 1), a: F.g07.t + 2.35, pad: 8 },
    { r: achar_('rascunho2_sorteio_etapas', 'label', /^Pretos, Pardos e Indígenas \(PPI\)/), a: F.g07.t + 3.0, pad: 8, som: false }],
  textos: root => [
    linhaDe(root, 'Heteroidentificação,', { size: 104, y: 222 }, T_RESERVA + .1, M.classificar - .35),
    linhaDe(root, '{só para quem concorre pela reserva.}', { size: 80, y: 356, maxW: 1640 }, F.g07.t + 2.22, M.classificar - .35),
  ],
});

produto('classificar', M.classificar, M.sorteio, () => {
  const C = 'rascunho_c_classificacao';
  return [
  // visão geral: a classificação do marco
  { cap: C, de: M.classificar, rotulo: 'Desempate, corte e cadastro de reserva',
    cam: [[M.classificar, [300, 1248, 1060]], [T_DESEMPATE, [300, 1256, 1044], E.lin]] },
  // aproximação: os critérios de desempate; depois, a regra de corte
  { cap: C, de: T_DESEMPATE, rotulo: 'Desempate, corte e cadastro de reserva', janela: true,
    cam: [[T_DESEMPATE, [312, 1596, 800]], [F.g08.t + 2.9, [314, 1602, 790], E.lin], [F.g08.t + 3.6, [312, 1296, 800], E.inOutCubic], [M.sorteio, [314, 1300, 790], E.lin]],
    marcas: [{ r: achar(C, 'h4', /^Critérios de desempate$/).map((v, i) => i === 2 ? 240 : v), a: T_DESEMPATE + .25, b: F.g08.t + 3.1, pad: 6 },
      { r: achar(C, 'summary', /^Regra de corte/).map((v, i) => i === 2 ? 290 : v), a: F.g08.t + 3.7, pad: 6 }] },
  ];
});

/* recorte: as regras do sorteio, como a tela as mostra — a fonte dos números e o algoritmo que
   qualquer pessoa pode refazer */
recorte('sorteio', M.sorteio, M.mural, {
  cap: 'rascunho2_sorteio_classificacao', rec: [287, 2114, 783, 187], esc: 2.1, X: 138, Y: 480,
  textos: root => [
    linhaDe(root, 'Sorteio público, pela Loteria Federal,', { size: 88, y: 208, maxW: 1640 }, M.sorteio + .15, M.mural - .35),
    linhaDe(root, '{que qualquer pessoa confere.}', { size: 88, y: 338, maxW: 1640 }, F.g09.t + 2.49, M.mural - .35),
  ],
});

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
    cam: [[M.previa, [690, 232, 770]], [M.confere, [704, 252, 748], E.lin]] },
  /* a conferência antes de publicar: o rascunho nascido do modelo de sorteio ainda não declarou a
     extração, e o GPS impede a submissão dizendo o que falta. São dezenas de regras como esta. */
  { cap: 'rascunho2_sorteio_revisao', de: M.confere, rotulo: 'O GPS confere antes de publicar',
    cam: [[M.confere, [262, 392, 1000]], [M.impede, [262, 402, 990], E.lin]],
    marcas: [{ r: achar('rascunho2_sorteio_revisao', 'p', /^1 impedimento para submeter/), a: M.confere + .4, pad: 6, cor: VERMELHO_RGB }] },
  { cap: 'rascunho2_sorteio_revisao', de: M.impede, rotulo: 'O GPS confere antes de publicar',
    cam: [[M.impede, [262, 3170, 1000]], [M.edital, [262, 3190, 985], E.lin]],
    marcas: [{ r: achar('rascunho2_sorteio_revisao', 'li', /^IMPEDE Sorteio deste Edital/), a: M.impede + .3, pad: 6, cor: VERMELHO_RGB }] },
  /* o documento se escreve: uma capa branca desce pela página e a descobre, linha a linha */
  { cap: 'pdf_edital_1', de: M.edital, rotulo: 'O Edital, escrito pelo GPS',
    /* A revelação já começa com o cabeçalho à vista e desce sem parar: na versão 2 a página ficava
       dois segundos quase toda em branco, porque a curva arrancava devagar do topo. */
    cam: [[M.edital, [30, 50, 535]], [M.edital + 1.2, [30, 70, 535], E.lin], [M.edital + 3.6, [30, 190, 535], E.inOutSine], [M.publicado, [36, 262, 505], E.inOutSine]],
    revela: { de: M.edital - .1, ate: M.edital + 3.9, y0: 168, y1: 600, curva: E.lin } },
], { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   A IMUTABILIDADE — publicado não se altera; toda mudança é retificação; e o que isso dá ao certame
   ===================================================================================== */
produto('publicado', M.publicado, M.retificacao, () => [
  { cap: 'f0_g_edital', de: M.publicado,
    cam: [[M.publicado, [262, 254, 660]], [M.retificacao, [264, 258, 640], E.lin]],
    marcas: [{ r: achar('f0_g_edital', 'li', /^✓ Edital/), a: M.publicado + .3, b: M.publicado + 1.2, pad: 3 }] },
], { frase: { veu: F.g12.t - .2, linhas: [{ txt: 'Publicado,', t: F.g12.t, y: 452 }, { txt: '{o edital não se altera.}', t: F.g12.t + .7, y: 620 }] } });

/* a prova: a página pública de um Edital retificado, com a Retificação e o que mudou */
produto('retificacao', M.retificacao, M.garantias, () => [
  { cap: 'p_edital', de: M.retificacao, rotulo: 'Retificação pública e registrada',
    cam: [[M.retificacao, [0, 470, 1180]], [M.retificacao + 1.6, [0, 480, 1160], E.lin], [M.retificacao + 3.0, [0, 1196, 1160], E.inOutCubic], [M.garantias, [0, 1210, 1140], E.lin]],
    marcas: [{ r: achar('p_edital', 'p', /^Este Edital foi retificado/), a: M.retificacao + .4, b: M.retificacao + 1.8, pad: 6 },
      { r: achar('p_edital', 'li', /^Retificação .* O que mudou/), a: M.retificacao + 3.3, pad: 4 }] },
], { selo: 'Tela real do GPS · dados fictícios' });

addScene('garantias', M.garantias, M.virada, root => {
  const linhas = [['Segurança.', 0], ['Transparência.', 1.25], ['{Credibilidade.}', 2.6]].map(([txt, dt], i) =>
    say(root, [txt], { size: 124, y: 312 + i * 150, cls: 'impacto' }, F.r02.t + dt, M.virada - .4, { by: 'char', st: .028, d: .7 }));
  // a ponte para a troca de lado: as três valem para os dois
  linhas.push(say(root, ['Para quem organiza e para quem concorre.'], { size: 56, y: 800, cls: 'sent soft' }, F.r02.t + 3.7, M.virada - .4, { by: 'word', st: .07, d: .7 }));
  sfx(M.garantias, 'corte'); [0, 1.25, 2.6].forEach((dt, i) => sfx(F.r02.t + dt, 'frase', { n: i ? 1 : 0 }));   // a quarta linha, menor, entra sem batida
  return t => { for (const f of linhas) f(t); op(root, Math.min(ease(t, M.garantias, M.garantias + .2, E.outCubic), 1 - prog(t, M.virada - .25, M.virada - .02))); };
});

/* =====================================================================================
   AS TROCAS DE LADO — a seleção é uma só; o filme a acompanha passando de quem conduz a quem busca
   a vaga, e de volta, na ordem em que as coisas acontecem
   ===================================================================================== */

/* Duas linhas: a verde, da equipe, e a azul, de quem busca a vaga. O ponto passa de uma à outra.
   É a mesma passagem nas três trocas; `paraAzul` diz o sentido. Devolve update(t). */
function trocaDeLado(root, t0, tPassa, tSome, paraAzul) {
  const Y = 540, AB = 46, XP = 830;
  const svg = newSvg(root), azul = linhaDeLuz(svg, AZUL), verde = linhaDeLuz(svg, VERDE), ponto = pontoDeLuz(svg);
  sfx(t0 + .1, 'linha'); sfx(tPassa, 'cai');
  return t => {
    const traco = ease(t, t0, t0 + .9, E.outCubic), q = clamp(spring(t - tPassa, 2.1, .62), 0, 1.2), p = paraAzul ? q : 1 - q;
    const some = ease(t, tSome - .35, tSome + .25, E.inOutCubic), y1 = Y - AB, y2 = Y + AB;
    verde.set(`M-40,${y1} L${W + 40},${y1}`, traco, lerp(1, .22, clamp(p)) * (1 - some));
    azul.set(`M-40,${y2} L${W + 40},${y2}`, traco, lerp(.25, 1, clamp(p)) * (1 - some));
    ponto(XP, lerp(y1, y2, p), mix(VERDE, AZUL, clamp(p)), ((t - t0) % 1.5) / 1.5, clamp((t - t0 - .45) * 4) * (1 - some));
  };
}

/* 1ª troca — publicado o Edital, do outro lado está quem busca a vaga; e a tese desse lado */
addScene('virada', M.virada, M.vitrine, root => {
  const troca = trocaDeLado(root, M.virada, M.cai, M.simples, true);
  const v1 = say(root, ['Do outro lado,'], { size: 104, y: 330, cls: 'impacto' }, F.g24.t - .05, M.simples - .3, { by: 'word', st: .11, d: .85 });
  const v2 = say(root, ['{quem busca a vaga.}'], { size: 104, y: 752, cls: 'impacto azul' }, M.cai - .1, M.simples - .3, { by: 'word', st: .12, d: .8 });
  const s1 = say(root, ['Para quem se candidata,'], { size: 100, y: 452, cls: 'impacto' }, F.c01.t - .05, M.vitrine - .4, { by: 'word', st: .1, d: .85 });
  const s2 = say(root, ['{simples, rápido e claro.}'], { size: 100, y: 604, cls: 'impacto azul' }, F.c01.t + 2.2, M.vitrine - .4, { by: 'word', st: .16, d: .85 });
  sfx(F.c01.t, 'frase'); sfx(F.c01.t + 2.2, 'frase', { n: 1 });
  return t => {
    troca(t); v1(t); v2(t); s1(t); s2(t);
    op(root, Math.min(ease(t, M.virada, M.virada + .25, E.outCubic), 1 - prog(t, M.vitrine - .28, M.vitrine - .02)));
  };
});

/* um celular com uma sequência de telas; devolve { el, k, update(t) → rolagem de cada tela } */
function celular(root, planos_, o) {
  const LARG = o.LARG, ALT = Math.round(LARG * 2.16), MOLD = Math.round(LARG * .0286), k = LARG / 390;
  const el = div('celular', root);
  Object.assign(el.style, { width: (LARG + 2 * MOLD) + 'px', height: (ALT + 2 * MOLD) + 'px', borderRadius: Math.round(LARG * .15) + 'px' });
  const planos = planos_.map((p, i, todos) => {
    const P = tela(el, p.cap, [MOLD, MOLD, LARG, ALT]); P.el.style.borderRadius = Math.round(LARG * .121) + 'px';
    const marcas = (p.marcas || []).map(m => { const r = typeof m.r[0] === 'string' ? achar(...m.r) : m.r; if (m.som !== false) sfx(m.a, 'item'); return { ...m, set: P.marca(r, 6, AZUL_RGB) }; });
    return { ...p, P, marcas, ate: i + 1 < todos.length ? todos[i + 1].de : o.sai + 1 };
  });
  const fone = div('fone', el);
  Object.assign(fone.style, { width: Math.round(LARG * .236) + 'px', height: Math.round(LARG * .06) + 'px', marginLeft: -Math.round(LARG * .118) + 'px', top: Math.round(LARG * .057) + 'px' });
  return { el, k, MOLD, LARG,
    update(t) {
      const sobe = ease(t, o.sobe, o.sobe + 1.15, E.outExpo), desce = E.inCubic(prog(t, o.sai, o.sai + .9));
      op(el, clamp((t - o.sobe) * 4) * (1 - desce));
      tr(el, `translate(${o.CX - (LARG + 2 * MOLD) / 2}px,${r2(o.TOPO + (1 - sobe) * 520 + desce * 260)}px) perspective(2200px) rotateX(${r2((1 - sobe) * 16)}deg) scale(${r2(lerp(.92, 1, sobe) * 1000) / 1000})`);
      const rolagens = {};
      for (const pl of planos) {
        const on = t >= pl.de - .02 && t < pl.ate + .3; show(pl.P.el, on); if (!on) continue;
        const y = kf(t, pl.rola); pl.P.ver([0, y, 390]); rolagens[pl.cap] = y;
        op(pl.P.el, pl === planos[0] ? 1 : clamp((t - pl.de) / .28));          // fusão curta: dentro do celular não confunde
        for (const m of pl.marcas) m.set(Math.min(clamp((t - m.a) * 5), 1 - clamp((t - (m.b ?? pl.ate) + .3) * 5)));
      }
      return rolagens;
    } };
}
/* frases ao lado de uma tela: uma ideia de cada vez */
const dizerEm = (root, X, tam) => (linhas, t0, t1) => linhas.map(([txt, y, dt, azul_]) =>
  say(root, [txt], { size: tam, x: X, y, ax: 0, cls: 'impacto' + (azul_ ? ' azul' : ''), align: 'left' }, t0 + (dt || 0), t1, { by: 'word', st: .1, d: .8 }));

/* =====================================================================================
   QUEM BUSCA A VAGA — descobre, entende e se inscreve: simples, rápido e claro
   ===================================================================================== */

/* a seleção aberta, na página pública */
produto('vitrine', M.vitrine, M.portal, () => [
  { cap: 'f0_p_vitrine', de: M.vitrine, rotulo: 'Seleções abertas, em página pública',
    cam: [[M.vitrine, [0, 0, 1320]], [M.vitrine + .9, [0, 6, 1300], E.lin], [M.vitrine + 2.1, [0, 262, 900], E.inOutCubic], [M.portal, [0, 264, 892], E.lin]],
    marcas: [{ r: achar('f0_p_vitrine', 'li', /^ABERTA Seleção de estudantes/), a: M.vitrine + .9, pad: 6, cor: AZUL_RGB }] },
], { selo: 'Tela real do GPS · dados fictícios' });

/* a página da seleção: o que a pessoa precisa saber está à vista */
produto('portal', M.portal, M.linguagem, () => {
  const E_ = 'f0_p_edital', vagas = achar(E_, 'p', /^6 vagas imediatas/), req = achar(E_, 'p', /^REQUISITOS$/), dip = achar(E_, 'li', /^Diploma de graduação/);
  const docs = achar(E_, 'summary', /^2 documentos obrigatórios/), prazo = achar(E_, 'li', /^Inscrições pelo Portal de Seleções/);
  const em = (r, dt) => ({ r, a: F.c03.t + dt, pad: 6, cor: AZUL_RGB });
  return [
  { cap: E_, de: M.portal, rotulo: 'Vagas, requisitos, documentos e prazos à vista',
    cam: [[M.portal, [0, 56, 1260]], [M.portal + .3, [0, 62, 1255], E.lin], [M.portal + 1.1, [0, 690, 1010], E.inOutCubic], [F.c03.t + 1.95, [0, 694, 1006], E.lin], [F.c03.t + 2.5, [430, 640, 1010], E.inOutCubic], [M.linguagem, [432, 644, 1000], E.lin]],
    marcas: [{ ...em(vagas, .6), b: F.c03.t + 2.2 }, { ...em([req[0], req[1], 646, dip[1] + dip[3] - req[1]], 1.05), b: F.c03.t + 2.2 }, { ...em(docs, 1.6), b: F.c03.t + 2.2 }, em(prazo, 2.45)] },
  ];
});

/* o Edital em linguagem simples e, por cima dele, o assistente de IA */
produto('linguagem', M.linguagem, M.iaResposta, () => [
  { cap: 'pdf_edital_1', de: M.linguagem, rotulo: 'Edital em linguagem simples',
    cam: [[M.linguagem, [40, 300, 500]], [M.ia, [40, 426, 500], E.inOutSine]] },
  { cap: 'ia_inicio', de: M.ia, rotulo: 'Assistente de IA',
    cam: [[M.ia, [0, 0, 1440]], [M.ia + .8, [10, 0, 1430], E.lin], [M.iaResposta, [560, 0, 880], E.inOutCubic]] },
], { selo: 'Tela real do GPS · dados fictícios' });

addScene('ia', M.iaResposta, M.inscricao, root => {
  /* o painel do assistente, recortado da tela real e posto de pé: no quadro 16:9 ele ficaria uma tira */
  // só os 640 px de cima (pergunta, resposta e o começo das fontes), para a letra crescer
  const s = SHOTS.ia_fontes, painel = achar('ia_fontes', 'dialog', /^Assistente do edital/), REC = [painel[0], 0, painel[2], 640], esc = 1.6;
  const cartao = div('painel-ia', root);
  Object.assign(cartao.style, { width: REC[2] * esc + 'px', height: REC[3] * esc + 'px', backgroundImage: `url("${s.src}")`,
    backgroundSize: `${s.w * esc}px ${s.h * esc}px`, backgroundPosition: `${-REC[0] * esc}px ${-REC[1] * esc}px` });
  const X0 = 1128, Y0 = 28;
  const destaque = (r, cor) => { const m = div('marca-ia', cartao); Object.assign(m.style, { left: ((r[0] - REC[0]) * esc - 6) + 'px', top: ((r[1] - REC[1]) * esc - 6) + 'px', width: (r[2] * esc + 12) + 'px', height: (r[3] * esc + 12) + 'px', boxShadow: `0 0 0 3.5px rgb(${cor}), 0 0 26px 4px rgba(${cor},.38)` }); return m; };
  const mPergunta = destaque(achar('ia_fontes', 'h3', /^Pergunta 1/), AZUL_RGB);
  const mFontes = destaque(achar('ia_fontes', 'summary', /^Consultar fontes/), AZUL_RGB);
  const etiqueta = say(root, ['Assistente de IA'], { size: 30, x: 130, y: 250, ax: 0, cls: 'rotulo', align: 'left' }, M.iaResposta + .3, M.inscricao - .4, { by: 'char', st: .02, d: .5 });
  etiqueta.tb.root.style.color = AZUL;
  const dizer = dizerEm(root, 130, 82);
  const textos = [
    ...dizer([['Responde com base', 370], ['no próprio edital.', 468, .45], ['{E mostra a fonte.}', 566, 1.25, true]], M.iaResposta + .3, F.c06.t - .3),
    ...dizer([['Na infraestrutura de IA', 370], ['{do próprio Ifes.}', 468, 1.5, true]], F.c06.t, M.inscricao - .4),
  ];
  const selo = div('selo-de-tela esq', root, 'Tela real do GPS · dados fictícios');
  sfx(M.iaResposta, 'corte'); sfx(M.iaResposta + .1, 'celular'); sfx(F.c05.t + 4.2, 'item'); sfx(F.c06.t, 'frase');
  return t => {
    const sobe = ease(t, M.iaResposta, M.iaResposta + 1.0, E.outExpo);
    op(cartao, clamp((t - M.iaResposta) * 4)); tr(cartao, `translate(${X0}px,${r2(Y0 + (1 - sobe) * 360)}px)`);
    op(mPergunta, Math.min(clamp((t - M.iaResposta - .6) * 5), 1 - clamp((t - F.c05.t - 4.0) * 4)));
    op(mFontes, clamp((t - F.c05.t - 4.2) * 5));
    etiqueta(t); for (const f of textos) f(t);
    op(selo, Math.min(ease(t, M.iaResposta + .6, M.iaResposta + 1.1, E.outCubic), 1 - prog(t, M.iaResposta + 3.0, M.iaResposta + 3.5)));
    op(root, Math.min(ease(t, M.iaResposta, M.iaResposta + .22, E.outCubic), 1 - prog(t, M.inscricao - .28, M.inscricao - .02)));
  };
});

/* a inscrição: a mesma página no computador, e o celular ao lado — do acesso sem senha ao comprovante */
addScene('inscricao', M.inscricao, M.volta, root => {
  const T_ = tela(root, 'f0_p_edital', [0, 0, W, H]); T_.el.classList.add('cheia');
  const cam = [[M.inscricao, [0, 56, 1260]], [M.volta, [0, 84, 1225], E.lin]];
  const abrir = T_.marca(achar('f0_p_edital', 'a', /^Ver vagas e inscrever-se/), 6);
  const rot = div('rotulo-de-capacidade', root, '<i></i>Inscrição sem senha, no computador ou no celular');
  const cel = celular(root, [
    { cap: 'f0_m_acesso', de: M.celular, rola: [[M.celular, 40]], marcas: [{ r: ['f0_m_acesso', 'span', /Não precisa de senha/], a: M.celular + 1.3 }] },
    /* só o alto do comprovante: mais abaixo a página mostra CPF, e-mail e telefone. São fictícios,
       mas um CPF válido pode coincidir com o de alguém. */
    { cap: 'f1_h_comprovante', de: M.comprovante, rola: [[M.comprovante, 24]], marcas: [{ r: ['f1_h_comprovante', 'p', /^✓ Inscrição enviada/], a: M.comprovante + .6 }] },
  ], { LARG: 400, CX: 1590, TOPO: 120, sobe: M.celular, sai: M.volta - .9 });
  sfx(M.inscricao, 'corte'); sfx(M.celular, 'celular'); sfx(M.inscricao + .1, 'rotulo');
  return t => {
    T_.ver(kcam(t, cam)); cel.update(t);
    abrir(Math.min(clamp((t - M.inscricao - .4) * 5), 1 - clamp((t - M.celular - .9) * 4)));
    op(rot, Math.min(ease(t, M.inscricao + .1, M.inscricao + .5, E.outCubic), 1 - prog(t, M.volta - .3, M.volta - .05)));
    op(root, Math.min(ease(t, M.inscricao, M.inscricao + .22, E.outCubic), 1 - prog(t, M.volta - .28, M.volta - .02)));
  };
});

/* 2ª troca — a inscrição enviada chega do outro lado, à comissão */
addScene('volta', M.volta, M.teseOp, root => {
  const troca = trocaDeLado(root, M.volta, M.sobe, M.teseOp, false);
  const v1 = say(root, ['Do outro lado,'], { size: 104, y: 330, cls: 'impacto' }, F.n03.t - .05, M.teseOp - .3, { by: 'word', st: .11, d: .85 });
  const v2 = say(root, ['{a comissão recebe.}'], { size: 104, y: 752, cls: 'impacto' }, M.sobe - .1, M.teseOp - .3, { by: 'word', st: .12, d: .8 });
  return t => {
    troca(t); v1(t); v2(t);
    op(root, Math.min(ease(t, M.volta, M.volta + .25, E.outCubic), 1 - prog(t, M.teseOp - .28, M.teseOp - .02)));
  };
});

/* =====================================================================================
   A COMISSÃO CONDUZ — a tese da operação: o que se configurou uma vez, agora se confere e confirma
   ===================================================================================== */
addScene('teseOp', M.teseOp, M.inscricoes, root => {
  const s1 = say(root, ['Configura uma vez.'], { size: 112, y: 452, cls: 'impacto' }, F.n04.t - .05, M.inscricoes - .4, { by: 'word', st: .1, d: .85 });
  const s2 = say(root, ['{Depois, é conferir e confirmar.}'], { size: 100, y: 610, cls: 'impacto' }, F.n04.t + 2.1, M.inscricoes - .4, { by: 'word', st: .11, d: .85 });
  sfx(F.n04.t, 'frase'); sfx(F.n04.t + 2.1, 'frase', { n: 1 });
  return t => {
    s1(t); s2(t); op(s1.tb.root, lerp(1, .5, ease(t, F.n04.t + 2.0, F.n04.t + 2.6, E.outCubic)));
    op(root, Math.min(ease(t, M.teseOp, M.teseOp + .25, E.outCubic), 1 - prog(t, M.inscricoes - .28, M.inscricoes - .02)));
  };
});

/* =====================================================================================
   A COMISSÃO CONDUZ — das inscrições à vaga ocupada
   ===================================================================================== */
/* O mesmo cartão da página pública em três dias do calendário do certame: o banco é um só, e o que
   muda é o relógio do servidor (13/11, 16/11 e 28/11). Ninguém abriu nem fechou: os prazos são os
   do Edital publicado. A data ao alto diz de quando é cada captura. */
const T_ABRE = r2(F.g13.t + .9), T_FECHA = r2(F.g13.t + 1.65);
recorte('prazos', M.inscricoes, M.chegam, {
  estados: [{ cap: 'f0antes_p_vitrine', de: M.inscricoes }, { cap: 'f0_p_vitrine', de: T_ABRE }, { cap: 'f0fim_p_vitrine', de: T_FECHA }],
  rec: [14, 349, 620, 398], esc: 1.72, X: 786, Y: 222, selo: true, rotulo: 'Inscrições nos prazos do edital' + AUTO,
  marcas: [{ r: achar_('f0antes_p_vitrine', 'p', /^Inscrições começam em/), a: M.inscricoes + .7, b: T_ABRE - .05, pad: 7, som: false },
    { r: achar_('f0_p_vitrine', 'p', /^Inscrições abertas desde/), a: T_ABRE + .05, b: T_FECHA - .05, pad: 7 },
    { r: achar_('f0fim_p_vitrine', 'p', /^Inscrições encerradas em/), a: T_FECHA + .05, pad: 7 }],
  textos: root => [
    linhaDe(root, 'Abrem e fecham', { size: 84, x: 110, y: 470, ax: 0, maxW: 620 }, F.g13.t + .7, M.chegam - .35),
    linhaDe(root, '{automaticamente.}', { size: 84, x: 110, y: 572, ax: 0, maxW: 620 }, F.g13.t + 1.9, M.chegam - .35),
  ],
  extra: (root, cartao) => {
    const dia = div('dia-do-certame', root, '<span>No calendário do certame</span>');
    const datas = ['13/11/2026', '16/11/2026', '28/11/2026'].map(d => { const b = document.createElement('b'); b.textContent = d; dia.appendChild(b); return b; });
    const quando = [M.inscricoes, T_ABRE, T_FECHA];
    return t => {
      op(dia, ease(t, M.inscricoes + .3, M.inscricoes + .8, E.outCubic));
      datas.forEach((b, i) => { const entra = clamp((t - quando[i]) / .25), sai = i + 1 < 3 ? clamp((t - quando[i + 1]) / .25) : 0; op(b, i === 0 ? 1 - sai : entra * (1 - sai)); tr(b, `translateY(${r2((1 - (i === 0 ? 1 : entra)) * 14 - sai * 14)}px)`); });
    };
  },
});
produto('inscricoes', M.chegam, M.mesa, () => [
  { cap: 'final_inscricoes', de: M.chegam, rotulo: 'Chegam com os documentos',
    cam: [[M.chegam, [262, 150, 1160]], [M.mesa, [262, 210, 1140], E.inOutSine]],
    revela: { de: M.chegam + .15, ate: M.chegam + 2.2, linhas: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(i => 378 + 62 * i), cor: '#f8f8f8' } },
]);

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

/* Da agenda ao Centro de Controle. Nos atos que a comissão pratica, o rótulo diz quanto custa: o
   botão que abre a conferência e o botão que confirma são os dois cliques, e a tela real os mostra. */
produto('conduzir', M.agenda, M.desce, () => [
  { cap: 'ag_configurar', de: M.agenda, rotulo: 'Distribuição das entrevistas' + AUTO,
    cam: [[M.agenda, [262, 56, 1170]], [M.agenda + .7, [270, 60, 1150], E.lin], [M.agendaMontada, [470, 96, 940], E.inOutSine]],
    marcas: [{ r: achar('ag_configurar', 'p|strong|div|h3', /^Cabem todas as 20 pessoas/), a: M.agenda + .7, pad: 8 }] },
  /* a grade se preenche: dia, hora e pessoa, uma linha de cada vez. A captura é a da agenda já
     distribuída pelo GPS; a sequência é da montagem. */
  { cap: 'ag_montada', de: M.agendaMontada, rotulo: 'Distribuição das entrevistas' + AUTO, janela: true,
    cam: [[M.agendaMontada, [252, 252, 822]], [M.banca, [254, 262, 810], E.lin]],
    revela: { de: M.agendaMontada + .2, ate: M.agendaMontada + 2.6, linhas: [334, 375, 417, 459, 501, 543, 584, 626, 668, 710], x: 290, w: 740, cor: '#fff' } },
  { cap: 'het_ficha_1_0', de: M.banca, rotulo: 'Banca de heteroidentificação',
    cam: [[M.banca, [262, 150, 1180]], [M.banca + 1.8, [262, 156, 1160], E.lin], [M.ordem, [300, 262, 980], E.inOutCubic]],   // abaixo do cabeçalho, que traz o código do cenário
    marcas: [{ r: achar('het_ficha_1_0', 'p', /^Os demais membros não veem/), a: M.banca + 2.6, pad: 6 }] },
  // classificar: o gesto do marco (1º clique) e a conferência que o confirma (2º), para as três listas
  { cap: 'f3_marco', de: M.ordem, rotulo: 'Classificar · 2 cliques',
    cam: [[M.ordem, [262, 290, 1080]], [M.ordem + .3, [262, 292, 1076], E.lin], [M.ordem + 1.2, [262, 388, 900], E.inOutCubic], [M.confirma, [262, 392, 894], E.lin]],
    marcas: [{ r: achar('f3_marco', 'button', /^Classificar as listas do marco/), a: M.ordem + 1.0, pad: 7 }],
    cliques: [{ r: achar('f3_marco', 'button', /^Classificar as listas do marco/), t: M.confirma - .3 }] },
  { cap: 'f3_marco_conferir', de: M.confirma, rotulo: 'Classificar · 2 cliques',
    cam: [[M.confirma, [262, 6, 1010]], [M.ordemFeita, [262, 10, 1000], E.lin]],
    marcas: [{ r: achar('f3_marco_conferir', 'button', /^Classificar 3 listas/), a: M.confirma + .5, pad: 7 }],
    cliques: [{ r: achar('f3_marco_conferir', 'button', /^Classificar 3 listas/), t: M.ordemFeita - .3 }] },
  /* confirmou: a ordem aparece, posição a posição. A tela real já chega pronta; a sequência é da montagem. */
  { cap: 'final_ordem_m2', de: M.ordemFeita, rotulo: 'Classificação por lista', janela: true,
    cam: [[M.ordemFeita, [268, 470, 900]], [M.resultado, [270, 478, 888], E.lin]],
    revela: { de: M.ordemFeita + .15, ate: M.ordemFeita + 1.75, linhas: [556, 595, 635, 674, 714, 753, 793, 832, 872], x: 270, w: 1160, cor: '#f8f8f8' } },
  /* o documento se escreve, como o Edital se escreveu: quem compõe o PDF é o GPS */
  { cap: 'pdf_resultado', de: M.resultado, rotulo: 'Documento oficial do resultado' + AUTO,
    cam: [[M.resultado, [30, 56, 535]], [M.resultado + .8, [30, 62, 535], E.lin], [M.noAr, [30, 300, 535], E.inOutSine]],
    revela: { de: M.resultado + .05, ate: M.resultado + 2.2, y0: 150, y1: 640, curva: E.lin } },
  // a página pública do mesmo resultado: publicar e estar no ar são o mesmo ato
  { cap: 'final_p_resultado_0', de: M.noAr, rotulo: 'Publicou, está no ar',
    cam: [[M.noAr, [0, 0, 1230]], [M.noAr + .4, [0, 2, 1220], E.lin], [M.noAr + 1.4, [0, 10, 980], E.inOutCubic], [M.recurso, [0, 12, 972], E.lin]],
    marcas: [{ r: achar('final_p_resultado_0', 'h1', /^Resultado definitivo/), a: M.noAr + .5, pad: 6 }] },
  { cap: 'final_g_recurso_0', de: M.recurso, rotulo: 'Recursos',
    cam: [[M.recurso, [262, 62, 1130]], [M.recurso + 1.2, [262, 90, 1090], E.lin], [M.convocar, [262, 556, 1040], E.inOutCubic]],
    marcas: [{ r: achar('final_g_recurso_0', 'p', /^Recurso deferido/), a: M.convocar - 1.8, pad: 6 }] },
  // convocar os titulares: o botão que confere (1º clique) e a página que confirma (2º)
  { cap: 'f8_g_convocacao', de: M.convocar, rotulo: 'Convocar os titulares · 2 cliques',
    cam: [[M.convocar, [262, 1150, 1100]], [M.convocar + .5, [262, 1156, 1100], E.lin], [M.convocar + 1.2, [262, 1770, 1100], E.inOutCubic], [M.convConfere, [262, 1778, 1100], E.lin]],
    marcas: [{ r: achar('f8_g_convocacao', 'button', /^Conferir antes de convocar as 4/), a: M.convocar + 1.15, pad: 7 }],
    cliques: [{ r: achar('f8_g_convocacao', 'button', /^Conferir antes de convocar as 4/), t: M.convConfere - .3 }] },
  { cap: 'f8_g_convocar_conferir', de: M.convConfere, rotulo: 'Convocar os titulares · 2 cliques',
    cam: [[M.convConfere, [400, 560, 1030]], [M.proximo, [404, 564, 1022], E.lin]],
    marcas: [{ r: achar('f8_g_convocar_conferir', 'button', /^Convocar 4 pessoas e enviar 4 mensagens/), a: M.convConfere + .3, pad: 7 }],
    cliques: [{ r: achar('f8_g_convocar_conferir', 'button', /^Convocar 4 pessoas e enviar 4 mensagens/), t: M.proximo - .3 }] },
  // depois da chamada, a tela já diz quem é a próxima da fila para a vaga que vagar
  { cap: 'f9c_g_convocacao', de: M.proximo, rotulo: 'O sistema mostra quem é o próximo', janela: true,
    cam: [[M.proximo, [270, 2150, 900]], [M.centro, [272, 2158, 885], E.lin]],
    marcas: [{ r: achar('f9c_g_convocacao', 'li', /Diana Ferraz .* próxima da fila/), a: M.proximo + .5, pad: 5 }] },
  { cap: 'final_centro', de: M.centro, rotulo: 'Centro de Controle',
    cam: [[M.centro, [272, 262, 760]], [F.g23.t + 1.9, [274, 258, 772], E.lin], [F.g23.t + 3.1, [262, 500, 840], E.inOutCubic], [F.n09.t, [262, 508, 830], E.lin], [M.desce, [262, 512, 826], E.lin]],
    marcas: [{ r: achar('final_centro', 'section', /^O que fazer agora/), a: F.g23.t + 3.0, pad: 6 }] },
  /* a frase que conclui o bloco entra sobre o Centro de Controle, como "O sistema calcula…" entrou sobre a mesa */
], { selo: 'Tela real do GPS · dados fictícios',
  frase: { veu: F.n09.t - .3, linhas: [{ txt: 'O GPS simplifica a operação.', t: F.n09.t, y: 452, size: 112 }, { txt: 'A comissão mantém {o controle.}', t: F.n09.t + 2.34, y: 610, size: 112 }] } });

/* 3ª troca — o que a comissão publicou chega a quem se inscreveu */
addScene('desce', M.desce, M.passos, root => {
  const troca = trocaDeLado(root, M.desce, M.cai3, M.passos, true);
  const v1 = say(root, ['Do outro lado,'], { size: 104, y: 330, cls: 'impacto' }, F.n05.t - .05, M.passos - .3, { by: 'word', st: .11, d: .85 });
  const v2 = say(root, ['{Helena acompanha cada passo.}'], { size: 104, y: 752, cls: 'impacto azul' }, M.cai3 - .1, M.passos - .3, { by: 'word', st: .12, d: .8 });
  return t => {
    troca(t); v1(t); v2(t);
    op(root, Math.min(ease(t, M.desce, M.desce + .25, E.outCubic), 1 - prog(t, M.passos - .28, M.passos - .02)));
  };
});

/* =====================================================================================
   QUEM BUSCA A VAGA, DE NOVO — o resultado publicado, o próximo passo, e a vaga
   ===================================================================================== */
/* os próximos passos: o que a comissão faz chega ao candidato como situação — e diz se pede ação */
addScene('passos', M.passos, M.fecho, root => {
  const svg = newSvg(root);
  const nota = achar('f4_h_acompanhamento', 'p', /^Habilitada · pontuação 90/), parcela = achar('f4_h_acompanhamento', 'p', /^Máxima 30 · pontuação reconhecida 27/);
  const primeira = achar('final_m_resultado_0', 'tr', /HELENA PRADO/);
  const CX = 520, TOPO = 58;
  const cel = celular(root, [
    // o resultado, na página pública: é o que a comissão acabou de publicar
    { cap: 'final_m_resultado_0', de: M.passos, rola: [[M.passos, 70], [M.passos + 1.1, 70], [M.acompanha - .3, primeira[1] - 330, E.inOutCubic]],
      marcas: [{ r: primeira, a: M.passos + 2.0 }] },
    { cap: 'f4_h_acompanhamento', de: M.acompanha, rola: [[M.acompanha, 300], [M.acompanha + 2.2, 300], [M.espelho - .15, nota[1] - 235, E.inOutCubic]],
      marcas: [{ r: ['f4_h_acompanhamento', 'h3', /^O que fazer/], a: M.acompanha + 1.0, b: M.acompanha + 2.3 }, { r: nota, a: M.espelho, som: false }, { r: parcela, a: M.espelho + .5, som: false }] },
    { cap: 'f9c_h_convocacao', de: M.convocada, rola: [[M.convocada, 130], [M.convocada + .7, 130], [M.convocada + 1.9, 330, E.inOutCubic]],
      marcas: [{ r: ['f9c_h_convocacao', 'section', /^Seu próximo passo/], a: M.convocada + 2.0 }] },
    { cap: 'final_h_convocacao', de: M.vaga, rola: [[M.vaga, 150], [M.vaga + 1.6, 150], [M.vaga + 2.8, 560, E.inOutCubic]],
      marcas: [{ r: ['final_h_convocacao', 'h2', /^Resultado registrado: Vaga aceita/], a: M.vaga + .5, b: M.vaga + 1.8 }, { r: ['final_h_convocacao', 'section', /^Onde você está/], a: M.vaga + 3.0 }] },
  ], { LARG: 560, CX, TOPO, sobe: M.passos, sai: M.saiCelular });
  const dizer = dizerEm(root, 990, 80);
  const textos = [
    ...dizer([['Publicou,', 250], ['{ela já vê.}', 346, .7, true]], M.passos + .4, M.acompanha - .15),
    ...dizer([['Sabe o que aconteceu', 250], ['{e o que vem a seguir.}', 346, 2.1, true]], F.c07.t + .9, M.convocada - .15),
    ...dizer([['Precisa agir?', 250], ['{A tela diz o quê.}', 346, .9, true]], M.convocada + .3, M.vaga - .15),
    ...dizer([['Até a notícia', 250], ['que ela esperava:', 346, .55], ['{a vaga.}', 442, 1.75, true]], F.g27.t, M.saiCelular - .1),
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
  const selo = div('selo-de-tela', root, 'Tela real do GPS · dados fictícios');
  sfx(M.passos, 'celular'); sfx(M.espelho, 'espelho');
  return t => {
    const yr = cel.update(t).f4_h_acompanhamento || 0;
    for (const f of textos) f(t);
    op(selo, Math.min(ease(t, M.passos + .9, M.passos + 1.5, E.outCubic), 1 - prog(t, M.passos + 3.0, M.passos + 3.5)));
    const visto = Math.min(ease(t, M.espelho, M.espelho + .5, E.outCubic), 1 - prog(t, M.convocada - .45, M.convocada - .1));
    op(esp, visto); tr(esp, `translate(${EX}px,${r2(EY + (1 - visto) * 26)}px)`);
    const nx = CX - cel.LARG / 2 + (nota[0] + nota[2]) * cel.k + 10, ny = TOPO + cel.MOLD + (nota[1] + nota[3] / 2 - yr) * cel.k;
    const ex = EX - 4, ey = EY + 44 + REC[3] * esc / 2;
    setA(fio, 'd', `M${r2(nx)},${r2(ny)} C ${r2(nx + 120)},${r2(ny)} ${r2(ex - 120)},${r2(ey)} ${ex},${r2(ey)}`);
    setA(fio, 'stroke-dasharray', `${r2(ease(t, M.espelho + .05, M.espelho + .7, E.inOutCubic) * 1000) / 1000} 2`);
    setA(fio, 'opacity', r2(t < M.espelho ? 0 : visto));
    op(root, Math.min(ease(t, M.passos, M.passos + .25, E.outCubic), 1 - prog(t, M.fecho - .3, M.fecho - .02)));
  };
});

/* =====================================================================================
   FECHO — o propósito, as duas peças da mesma estratégia, e a assinatura
   ===================================================================================== */
addScene('fecho', M.fecho, M.fim, root => {
  const svg = newSvg(root);
  const p1 = say(root, ['O acesso à educação pública'], { size: 96, y: 452, cls: 'impacto' }, F.g28.t - .05, F.g29.t - .6, { by: 'word', st: .11, d: .9 });
  const p2 = say(root, ['{começa muito antes da sala de aula.}'], { size: 88, y: 600, cls: 'impacto' }, F.g28.t + 1.75, F.g29.t - .6, { by: 'word', st: .12, d: .9 });
  const a1 = say(root, ['O Ifes Ads aproxima as pessoas das oportunidades.'], { size: 62, y: 462, cls: 'impacto' }, F.g29.t - .05, M.assinatura - .7, { by: 'word', st: .07, d: .8 });
  const a2 = say(root, ['O GPS organiza {o caminho até a vaga.}'], { size: 62, y: 582, cls: 'impacto' }, F.g29.t + 3.0, M.assinatura - .7, { by: 'word', st: .08, d: .8 });
  /* a sigla entra quando a locução a diz; o nome por extenso, quando é dito; a frase fecha */
  const marca = marcaGPS(root, svg, M.assinatura, null, { y: 370, k: 2.8, traco: .95 });
  const nome = say(root, ['Gestão de Processos Seletivos'], { size: 36, y: 792, cls: 'rotulo' }, F.g30.t + 1.0, null, { by: 'char', st: .02, d: .6 });
  const assinatura = say(root, ['O caminho até a sua vaga.'], { size: 65, y: 614, cls: 'sent soft' }, F.n07.t - .05, null, { by: 'word', st: .09, d: .9 });
  const casa = say(root, ['Cefor · Ifes'], { size: 28, y: 876, cls: 'rotulo' }, F.n07.t + 2.0, null, { by: 'char', st: .03, d: .7 });
  casa.tb.root.style.color = '#9fd8b2';
  sfx(F.g28.t, 'frase'); sfx(F.g29.t, 'frase', { n: 1 });
  return t => {
    p1(t); p2(t); a1(t); a2(t); marca(t); nome(t); assinatura(t); casa(t);
    op(a1.tb.root, lerp(1, .5, ease(t, F.g29.t + 2.9, F.g29.t + 3.5, E.outCubic)));
    op(root, Math.min(ease(t, M.fecho, M.fecho + .3, E.outCubic), 1 - prog(t, M.fim - 4.0, M.fim - .6)));
  };
});
