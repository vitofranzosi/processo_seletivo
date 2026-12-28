'use strict';
/* O FILME, versão 11. A imagem é a da versão 10; muda a narração, gerada no ElevenLabs na voz
   escolhida por quem aprova o filme, e com ela os tempos: a linha do tempo se alonga onde a voz
   nova é mais lenta, e os destaques que seguem palavras leem os tempos da voz nova
   (out/voz-eleven/tempos.json, de tools/voz-eleven.py). O que segue é o registro da versão 10.

   O FILME, versão 10 (4:17). Sete ajustes pedidos por quem viu a versão 9 (cenas-filme-v9.js), sem
   mexer na ordem das cenas nem no que já estava aprovado:

   · a tese deixa de prometer que "todas cabem" e nomeia os tipos de seleção; na tela, os seis modelos
     que vêm com o GPS acendem inteiros quando são ditos (as marcas por etiqueta se encavalavam);
   · o assistente de IA roda na infraestrutura "do Cefor, no próprio Ifes";
   · a inscrição deixa de dizer "sem senha";
   · a mesa de avaliação volta a ser a tela real num quadro só, e não dois cartões rearrumados;
   · entram os relatórios, do Edital e da unidade, depois do Centro de Controle;
   · no trecho final, "se precisa agir" é dito sobre a tela que pede a ação, e não antes dela;
   · no fecho, as marcas do Ifes Ads e do GPS se desenham com as suas frases, e a do GPS cresce até
     virar a assinatura.

   O que segue é o registro da versão 9, que continua valendo.

   O FILME, versão 9 (4:08). Três correções pedidas por quem viu a versão 8, todas de acabamento:

   1 · AS PASSAGENS entre a comissão e quem se candidata deixam de ser duas linhas paralelas e um
       ponto que troca de linha. Agora são as duas telas reais no mesmo quadro — a da comissão à
       esquerda, a de quem se candidata à direita —, com um fio ligando a mesma coisa nas duas: o
       Edital publicado e a seleção aberta; o protocolo do comprovante e a linha da lista de
       inscrições; o resultado concluído e o resultado no celular. As duas ficam nítidas enquanto o
       fio se desenha; depois, a de destino ganha o quadro e conduz à cena seguinte. É montagem: o
       GPS não mostra as duas telas ao mesmo tempo a ninguém.

   2 · O ENQUADRAMENTO passa a ser o do componente. Na versão 8 a câmera era um retângulo de largura
       arbitrária sobre a página: aproximar para a letra crescer cortava campos, botões e frases na
       borda, o rótulo cobria a tela e nenhuma das 38 tomadas ficava parada
       (tools/auditar-camera.mjs). Agora cada tomada mostra um ou mais CARTÕES, e cada cartão é a
       caixa de um componente da tela real (o fieldset, a seção, a linha da tabela), tirada do
       inventário e ampliada até ocupar a área segura do quadro — abaixo da faixa do rótulo, acima
       da faixa da legenda. A câmera fica parada. Só se move onde o movimento é a própria
       demonstração: o Edital e o resultado que se escrevem, e a página que rola no celular.

   3 · A PERSONAGEM sai da narração: o trecho final fala de quem se candidata, e não de Helena, que
       só aparecia aos 3:20. O nome segue na tela como uma linha do resultado, porque é dado.

   A ordem das cenas, os três atributos (flexibilidade, eficiência operacional, experiência de quem
   se candidata) e o fecho são os da versão 8 (cenas-filme-v8.js).

   Tudo o que é interface é captura real do GPS: o certame fictício de `certame/`, dois Editais em
   elaboração derivados de modelos que vêm com o sistema (`certame/modelos.py`) e dois cenários de
   treinamento para a agenda de entrevistas e a banca de heteroidentificação (`certame/cenarios.py`).
   Nenhuma coordenada é estimada: as caixas vêm do inventário (`achar`, `porClasse`).

   Cada cena devolve `update(t)`, com t em segundos do filme; nada depende do quadro anterior. */

const VERDE = '#4ade80', AZUL = '#8ec5ff';
const AZUL_RGB = [96, 165, 250], VERMELHO_RGB = [248, 113, 113], VERDE_RGB = [22, 163, 74];

/* ---------- a linha do tempo: o início de cada tomada ---------- */
const M = {
  marca: 0.7, tese: 6.4, tese2: 10.2,
  // 1 · a equipe configura e publica
  modelos: 16.48, listas: 30.58, quadro: 34.86, etapas: 39.57, barema: 46.32, entrevista: 49.53, hetero: 52.17, classificar: 57.57, sorteio: 64.06,
  mural: 69.61, previa: 72.75, confere: 74.55, impede: 76.85, edital: 78.98, publicado: 85.25, retificacao: 90.52, garantias: 96.2,
  // 2 · o Edital chega a quem busca a vaga, que descobre, entende e se inscreve
  virada: 103.14, cai: 104.04, simples: 106.12, vitrine: 111.68, portal: 115.28, linguagem: 120.06, ia: 123.61, iaResposta: 126.61,
  inscricao: 135.57, celular: 136.37, comprovante: 138.97,
  // 3 · a inscrição chega à comissão, que conduz — e cada ato custa pouco
  volta: 141.81, sobe: 142.21, teseOp: 145.45, inscricoes: 150.96, chegam: 155.63, mesa: 158.26, fichaBarema: 162.37, agenda: 170.09, agendaMontada: 172.98, banca: 176.93,
  ordem: 182.43, confirma: 184.95, ordemFeita: 187.09, resultado: 189.49, noAr: 192.3, recurso: 194.85,
  convocar: 199.93, convConfere: 202.13, proximo: 203.53, centro: 205.93,
  // 4 · o que a comissão publica chega a quem se candidatou, até a vaga
  desce: 223.72, cai3: 224.52, acompanha: 229.78, espelho: 233.38, convocada: 236.03, vaga: 239.29, saiCelular: 245.46,
  fecho: 246.46, assinatura: 262.18, fim: 274.65,
};

/* a música: onde o piano entra, onde o pulso anda e onde tudo cala (lido por tools/audio-filme.py) */
for (const t of [M.marca, M.mural, M.garantias, M.simples, M.ia, M.teseOp, M.centro, M.assinatura]) sfx(t, 'piano');
/* a passagem para o fecho: o piano entra quando o resultado chega ao celular, recomeça na notícia da
   vaga e de novo no propósito; cada entrada corta a anterior (`d`), para duas frases do piano não se
   cruzarem. A trilha sobe 2 dB da vaga até a assinatura (`cresce`). Ninguém ouviu: é desenho, não escuta. */
sfx(M.acompanha, 'piano', { d: r2(F.g27.t - .3 - M.acompanha) });
sfx(F.g27.t - .3, 'piano', { d: r2(F.g28.t - .5 - (F.g27.t - .3)) });
sfx(F.g28.t - .5, 'piano');
sfx(M.vaga, 'cresce', { d: r2(M.assinatura - M.vaga) });
for (const [a, b] of [[M.modelos, M.mural - .4], [M.previa, F.g12.t + 2.14], [M.vitrine, M.volta - .6], [M.inscricoes, F.g15.t - .5], [M.agenda, M.desce - .6]]) sfx(a, 'pulso', { d: r2(b - a) });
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

/* ---------- caixas ---------- */
/* a caixa de um elemento pela classe (o texto de dois cartões pode começar igual; a classe, não) */
function porClasse(nome, tag, cls, n = 0) {
  const s = SHOTS[nome]; if (!s) throw new Error('captura ausente: ' + nome);
  const hits = s.els.filter(e => e[0] === tag && (' ' + (e[1] || '') + ' ').includes(' ' + cls + ' '));
  if (!hits[n]) throw new Error(`porClasse: nada em ${nome} para ${tag}.${cls} [${n}]`);
  return hits[n].slice(3, 7);
}
/* a caixa com folga, e a caixa que contém duas */
const cx = (r, p = 8, q) => [r[0] - p, r[1] - (q ?? p), r[2] + 2 * p, r[3] + 2 * (q ?? p)];
const une = (a, b) => { const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]); return [x, y, Math.max(a[0] + a[2], b[0] + b[2]) - x, Math.max(a[1] + a[3], b[1] + b[3]) - y]; };

/* ---------- peças ---------- */

/* A marca do GPS, desenhada como na vinheta do estudo de identidade (marca.js): um ponto verde se
   alonga e desenha os degraus; quando o caminho termina, surge o destino, em vermelho; o símbolo
   abre espaço e a sigla chega. A forma é a do arquivo, sem brilho nem contorno a mais: uma marca em
   avaliação não se enfeita. Devolve update(t), com `sigla` (o instante em que a sigla entra) para as
   cenas acertarem o que vem depois.
   o = { y: centro vertical, k: escala, traco: duração do desenho, sai: [início, fim] da saída,
         pose: t → { x, y, k } — o centro e a escala ao longo do tempo, quando a marca viaja (o fecho) } */
function marcaGPS(root, svg, t0, sai, o = {}) {
  const dur = o.traco ?? 1.15;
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
  const f = t => {
    const on = t >= t0 - .05 && (sai == null || t < sai + .05); show(g, on); if (!on) return;
    // sozinho, o símbolo fica no centro; com a sigla, quem fica no centro é a assinatura inteira
    const P = o.pose ? o.pose(t) : { x: W / 2, y: o.y ?? 470, k: o.k ?? 3 }, k = P.k, cy = P.y;
    const xSo = P.x - 50 * k, xJunto = P.x - MARCA.larg / 2 * k, y0 = cy - 47.34 * k;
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
    setA(g, 'transform', `translate(${r2(P.x)} ${r2(cy)}) scale(${r2(e * 1000) / 1000}) translate(${r2(-P.x)} ${r2(-cy)}) translate(${r2(lerp(xSo, xJunto, abre))} ${r2(y0)}) scale(${r2(k * 1000) / 1000})`);
    setA(g, 'opacity', r2(1 - s));
  };
  f.sigla = tSigla;
  return f;
}

/* A marca do Ifes Ads, animada: os quadros do vídeo que o usuário entregou, já separados do fundo
   branco e com as cores de fundo escuro (tools/marca-ifes-ads.py; as medidas estão em marca.js).
   Devolve update(t, t0, x, y, k, a): o quadro de t, com o centro da marca pronta em (x, y). */
function marcaAds(root) {
  const A = MARCA_ADS, el = div('marca-ads', root);
  Object.assign(el.style, { width: A.fw + 'px', height: A.fh + 'px', backgroundImage: `url("${A.src}")`, backgroundSize: `${A.fw * A.cols}px auto` });
  return (t, t0, x, y, k, a) => {
    const i = clamp(Math.floor((t - t0) * A.fps + 1e-4), 0, A.n - 1);
    setS(el, 'backgroundPosition', `${-(i % A.cols) * A.fw}px ${-Math.floor(i / A.cols) * A.fh}px`);
    tr(el, `translate(${r2(x - A.cx * k)}px,${r2(y - A.cy * k)}px) scale(${r2(k * 1000) / 1000})`);
    op(el, t < t0 ? 0 : a);
  };
}

/* A área segura do quadro para a interface: abaixo da faixa do rótulo e acima da faixa da legenda. */
const SEG = { x: 96, y: 150, w: 1728, h: 750 };
/* a janela do documento que se escreve é a própria área segura: a legenda fica abaixo dela */
const JANELA = [SEG.x, SEG.y, SEG.w, SEG.h];
/* Dispõe os cartões de uma tomada na área segura. Cada cartão é { r: caixa na captura, f: fator }; a
   escala é a maior em que o conjunto cabe (`esc` a limita), em coluna ou em linha (`em: 'linha'`).
   Um cartão com `box` já vem colocado. */
function dispor(cs, o) {
  if (cs.every(c => c.box)) return cs;
  const gap = o.gap ?? 28, col = o.em !== 'linha', soma = a => a.reduce((x, y) => x + y, 0);
  const ws = cs.map(c => c.r[2] * (c.f || 1)), hs = cs.map(c => c.r[3] * (c.f || 1)), n = cs.length;
  const E_ = Math.min(o.esc ?? 99, col ? (SEG.h - gap * (n - 1)) / soma(hs) : (SEG.w - gap * (n - 1)) / soma(ws), col ? SEG.w / Math.max(...ws) : SEG.h / Math.max(...hs));
  const Wt = col ? Math.max(...ws) * E_ : soma(ws) * E_ + gap * (n - 1), Ht = col ? soma(hs) * E_ + gap * (n - 1) : Math.max(...hs) * E_;
  let x = SEG.x + (SEG.w - Wt) / 2, y = SEG.y + (SEG.h - Ht) / 2;
  return cs.map((c, i) => {
    const w = ws[i] * E_, h = hs[i] * E_, box = col ? [o.alinha === 'esq' ? x : x + (Wt - w) / 2, y, w, h] : [x, o.alinha === 'topo' ? y : y + (Ht - h) / 2, w, h];
    if (col) y += h + gap; else x += w + gap;
    return { ...c, box: box.map(v => Math.round(v)) };
  });
}
/* um cartão já colocado: a caixa `r`, ampliada `esc` vezes, com o canto em (X, Y) */
const posto = (r, esc, X, Y, o = {}) => ({ r, box: [Math.round(X), Math.round(Y), Math.round(r[2] * esc), Math.round(r[3] * esc)], ...o });
const dentro = (r, c) => { const x = c[0] + c[2] / 2, y = c[1] + c[3] / 2; return x >= r[0] && x <= r[0] + r[2] && y >= r[1] && y <= r[1] + r[3]; };

/* Um momento de PRODUTO: tomadas com corte seco entre elas.
   tomada = { cap, de, rotulo,
              cartoes: [{ r, f, de | acende }], em, esc, gap, alinha   // os componentes, parados (`acende`: entra apagado e acende)
            | janela: true, cam: [[t, [x, y, w], ease], ...]  // o documento que se escreve: a câmera acompanha
              marcas: [{ r, a, b, pad, cor }],
              revela: { de, ate, y0, y1 }                     // uma capa desce e descobre a página; com `linhas`, em degraus
                    | { de, ate, linhas: [y…], x, w, cor, cartao },
              cliques: [{ r, t }] }                           // o cursor vai até a caixa `r` e clica em `t`
   frase  = { veu, linhas: [{ txt, t, y, size }] } — a tela desfoca e a frase fica só. */
function produto(nome, a, b, tomadas_, o_ = {}) {
  addScene(nome, a, b, root => {
    // as tomadas chegam como função: `achar` só funciona depois que as capturas foram carregadas
    const tomadas = typeof tomadas_ === 'function' ? tomadas_() : tomadas_, o = typeof o_ === 'function' ? o_() : o_;
    const ts = tomadas.map((k, i) => {
      const pecas = k.janela ? [{ r: null, box: JANELA }] : dispor(k.cartoes, k);
      const Ts = pecas.map(c => {
        const T_ = tela(root, c.cap || k.cap, c.box); T_.el.classList.add(k.janela ? 'janela' : 'cartao');
        if (c.r) T_.ver([c.r[0], c.r[1], c.r[2]]);
        if (c.de != null && c.de > k.de + .05) sfx(c.de, 'item');
        if (c.acende != null && c.som !== false) sfx(c.acende, 'item');
        return { T: T_, c };
      });
      const cabe = r => Ts.filter(p => k.janela || dentro(p.c.r, r));
      const marcas = (k.marcas || []).flatMap(m => cabe(m.r).map(p => ({ ...m, p, set: p.T.marca(m.r, m.pad ?? 6, m.cor) })));
      let capa = null;
      if (k.revela) {
        const p = Ts[k.revela.cartao ?? 0], rc = p.c.r || [0, 0, p.T.s.w, 0];
        capa = div('capa', p.T.cam); capa.style.left = (k.revela.x ?? rc[0]) + 'px'; capa.style.width = (k.revela.w ?? (p.c.r ? rc[2] : p.T.s.w)) + 'px';
        capa.style.height = (p.T.s.h + 200) + 'px'; capa.style.setProperty('--cor', k.revela.cor || '#fff');
      }
      // o cursor mora na captura, como os destaques: mantém o tamanho no quadro
      const cliques = (k.cliques || []).map(c => {
        const p = cabe(c.r)[0], anel = div('anel-do-clique', p.T.cam), seta = div('cursor', p.T.cam, CURSOR);
        sfx(c.t, 'item');
        return { ...c, p, anel, seta, x: c.r[0] + c.r[2] * (c.fx ?? .5), y: c.r[1] + c.r[3] * .58 };
      });
      let rotulo = null;
      if (k.rotulo && (i === 0 || tomadas[i - 1].rotulo !== k.rotulo)) { rotulo = div('rotulo-de-capacidade', root, `<i></i>${k.rotulo}`); sfx(k.de + .1, 'rotulo'); }
      sfx(k.de, 'corte', { n: i ? 1 : 0 });
      const ditas = new Set();
      for (const m of marcas) if (m.som !== false && !ditas.has(m.a)) { ditas.add(m.a); sfx(m.a, 'item'); }
      return { ...k, Ts, marcas, capa, cliques, rotuloEl: rotulo, ate: i + 1 < tomadas.length ? tomadas[i + 1].de : b };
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
        const on = t >= k.de && t < k.ate;
        for (const p of k.Ts) show(p.T.el, on && (p.c.de == null || t >= p.c.de - .02));
        if (!on) continue;
        for (const p of k.Ts) {
          if (k.janela) p.T.ver(kcam(t, k.cam));
          else if (p.c.de != null) { const e = ease(t, p.c.de, p.c.de + .45, E.outCubic); op(p.T.el, e); tr(p.T.el, `translateY(${r2((1 - e) * 22)}px)`); }
          else if (p.c.acende != null) op(p.T.el, lerp(.34, 1, ease(t, p.c.acende, p.c.acende + .4, E.outCubic)));
          setS(p.T.el, 'filter', v > .01 ? `blur(${r2(v * 22)}px)` : 'none');
        }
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
          const e = 1 / c.p.T.k, chega = ease(t, c.t - .85, c.t - .15, E.inOutCubic), aperta = 1 - .14 * Math.max(0, 1 - Math.abs(t - c.t) / .09);
          op(c.seta, clamp((t - c.t + .95) * 6));
          tr(c.seta, `translate(${r2(c.x + (1 - chega) * 150 * e)}px,${r2(c.y + (1 - chega) * 90 * e)}px) scale(${r2(e * aperta * 1000) / 1000})`);
          const p = prog(t, c.t, c.t + .42);
          op(c.anel, t < c.t ? 0 : (1 - p) * .9);
          tr(c.anel, `translate(${r2(c.x)}px,${r2(c.y)}px) scale(${r2(e * lerp(.25, 1.25, E.outCubic(p)) * 1000) / 1000})`);
        }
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
      op(cartao, clamp((t - a) * 5)); tr(cartao, `translate(${o.X}px,${r2(o.Y + (1 - sobe) * 22)}px)`);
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

/* ---------- os dois aparelhos das passagens ---------- */
/* Um aparelho é uma moldura com telas reais dentro: o computador da comissão e o celular de quem se
   candidata, da mesma família. Não se anima sozinho: a cena lhe dá, a cada quadro, o centro, a
   escala, a opacidade e o desfoque (`por`), e ele devolve onde ficou, no quadro, qualquer ponto da
   captura (`ponto`) — é assim que o fio encontra as duas pontas.
   plano = { cap, de, cam: [x, y, w] | rola: [[t, y, ease], …], marcas: [{ r, a, b, cor }] } */
function aparelho(root, tipo, planos_) {
  const cel = tipo === 'celular', MOLD = 12, SW = cel ? 420 : 1200, SH = cel ? 907 : 750, w = SW + 2 * MOLD, h = SH + 2 * MOLD;
  /* no celular, a página começa abaixo da faixa de estado, onde fica o recorte da câmera: nada dela é coberto */
  const FAIXA = cel ? 46 : 0, LARG = cel ? 390 : null;
  const el = div(cel ? 'celular' : 'monitor', root);
  Object.assign(el.style, { width: w + 'px', height: h + 'px', borderRadius: (cel ? 62 : 26) + 'px' });
  if (cel) { const faixa = div('faixa-de-estado', el); Object.assign(faixa.style, { left: MOLD + 'px', top: MOLD + 'px', width: SW + 'px', height: (FAIXA + 2) + 'px' }); }
  const planos = planos_.map((p, i, todos) => {
    const T_ = tela(el, p.cap, [MOLD, MOLD + FAIXA, SW, SH - FAIXA]); T_.el.style.borderRadius = cel ? '0 0 50px 50px' : '15px'; T_.el.style.boxShadow = 'none';
    const marcas = (p.marcas || []).map(m => { if (m.som !== false) sfx(m.a, 'item'); return { ...m, set: T_.marca(m.r, m.pad ?? 5, m.cor || (cel ? AZUL_RGB : VERDE_RGB)) }; });
    return { ...p, T: T_, marcas, ate: i + 1 < todos.length ? todos[i + 1].de : Infinity };
  });
  if (cel) { const fone = div('fone', el); Object.assign(fone.style, { width: '100px', height: '26px', marginLeft: '-50px', top: '22px' }); }
  const A = { el, w, h, e: { cx: 0, cy: 0, s: 1 }, cam: [0, 0, 1],
    por(t, e) {
      A.e = e; op(el, e.o ?? 1); setS(el, 'filter', (e.blur ?? 0) > .05 ? `blur(${r2(e.blur)}px)` : 'none');
      tr(el, `translate(${r2(e.cx - w / 2)}px,${r2(e.cy - h / 2)}px) scale(${r2(e.s * 1000) / 1000})`);
      for (const p of planos) {
        const on = t >= p.de - .02 && t < p.ate + .3; show(p.T.el, on); if (!on) continue;
        const cam = p.rola ? [0, kf(t, p.rola), LARG] : p.cam; p.T.ver(cam); if (t < p.ate) A.cam = cam;
        op(p.T.el, p === planos[0] ? 1 : clamp((t - p.de) / .28));          // fusão curta: dentro do aparelho não confunde
        for (const m of p.marcas) m.set(Math.min(clamp((t - m.a) * 5), 1 - clamp((t - (m.b ?? p.ate) + .3) * 5)));
      }
    },
    /* o ponto (x, y) da captura à vista, em px do quadro */
    ponto(x, y) { const k = SW / A.cam[2], lx = MOLD + (x - A.cam[0]) * k, ly = MOLD + FAIXA + (y - A.cam[1]) * k; return [A.e.cx + (lx - w / 2) * A.e.s, A.e.cy + (ly - h / 2) * A.e.s]; },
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
/* O fio: nasce num ponto de onde a coisa está e se desenha até onde ela aparece. O sentido é o do
   desenho; a origem leva um ponto pequeno e a chegada, um maior, que só acende quando o fio chega.
   É fino e sem brilho forte: liga, não enfeita. `desce` faz o fio sair para baixo (ou para cima, se
   negativo), quando a origem está no meio de uma fileira. */
let FIOS = 0;
function fio(svg, deVerde) {
  const id = 'fio' + (++FIOS), defs = svgEl('defs', svg), grad = svgEl('linearGradient', defs, { id, gradientUnits: 'userSpaceOnUse' });
  svgEl('stop', grad, { offset: 0, 'stop-color': deVerde ? VERDE : AZUL }); svgEl('stop', grad, { offset: 1, 'stop-color': deVerde ? AZUL : VERDE });
  const brilho = svgEl('path', svg, { fill: 'none', 'stroke-width': 10, 'stroke-linecap': 'round', stroke: `url(#${id})`, pathLength: 1, filter: 'url(#blur8)' });
  const linha = svgEl('path', svg, { fill: 'none', 'stroke-width': 3.5, 'stroke-linecap': 'round', stroke: `url(#${id})`, pathLength: 1 });
  const origem = svgEl('circle', svg, { r: 6, fill: deVerde ? VERDE : AZUL }), chegada = svgEl('circle', svg, { fill: deVerde ? AZUL : VERDE });
  return (de, ate, traco, forca, desce) => {
    const dx = (ate[0] - de[0]) * .5, c1 = desce ? [de[0], de[1] + desce] : [de[0] + dx, de[1]];
    const d = `M${r2(de[0])},${r2(de[1])} C ${r2(c1[0])},${r2(c1[1])} ${r2(ate[0] - dx)},${r2(ate[1])} ${r2(ate[0])},${r2(ate[1])}`;
    for (const [k, v] of [['x1', de[0]], ['y1', de[1]], ['x2', ate[0]], ['y2', ate[1]]]) setA(grad, k, r2(v));
    for (const p of [brilho, linha]) { setA(p, 'd', d); setA(p, 'stroke-dasharray', `${r2(traco * 1000) / 1000} 2`); }
    setA(brilho, 'opacity', r2(forca * .28)); setA(linha, 'opacity', r2(forca));
    setA(origem, 'cx', r2(de[0])); setA(origem, 'cy', r2(de[1])); setA(origem, 'opacity', r2(forca));
    const chegou = clamp((traco - .93) * 16);
    setA(chegada, 'cx', r2(ate[0])); setA(chegada, 'cy', r2(ate[1])); setA(chegada, 'opacity', r2(forca * chegou)); setA(chegada, 'r', r2(lerp(3, 9, chegou)));
  };
}
/* onde cada aparelho fica: a comissão à esquerda, quem se candidata à direita */
const POS = {
  monitorSo: { cx: 960, cy: 510, s: 1.08 }, monitorPar: { cx: 690, cy: 510, s: 1 }, monitorFora: { cx: -800, cy: 510, s: 1, o: 0 },
  celularPar: { cx: 1650, cy: 510, s: .9 }, celularFora: { cx: 2300, cy: 540, s: .9, o: 0 }, celularBaixo: { cx: 1650, cy: 1500, s: .9, o: 0 },
  /* a perspectiva de destino ganha o quadro, e a de origem recua sem sumir de vez */
  celularFrente: { cx: 1662, cy: 506, s: .94 }, monitorFrente: { cx: 740, cy: 510, s: 1.06 }, celularRecua: { cx: 1700, cy: 510, s: .8, o: .5 },
  /* o celular da cena final: grande, mas à direita da legenda de duas linhas (que vai até x = 1366) */
  celularGrande: { cx: 1634, cy: 600, s: 1.15 },
};
/* frases ao lado de uma tela: uma ideia de cada vez */
const dizerEm = (root, X, tam) => (linhas, t0, t1) => linhas.map(([txt, y, dt, azul_]) =>
  say(root, [txt], { size: tam, x: X, y, ax: 0, cls: 'impacto' + (azul_ ? ' azul' : ''), align: 'left' }, t0 + (dt || 0), t1, { by: 'word', st: .1, d: .8 }));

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
  const v2 = say(root, ['{uma trajetória.}'], { size: 112, y: 610, cls: 'impacto' }, F.n06.t + 1.6, M.tese2 - .45, { by: 'word', st: .12, d: .85 });
  const t1 = say(root, ['Cada seleção tem as suas regras.'], { size: 112, y: 452, cls: 'impacto' }, F.g01.t + .1, M.modelos - .4, { by: 'word', st: .1, d: .85 });
  /* a segunda linha é o começo da fala seguinte; a enumeração que vem depois dela já é sobre os modelos */
  const t2 = say(root, ['{No GPS cabem seleções muito diferentes.}'], { size: 84, y: 610, cls: 'impacto' }, F.n08.t + .1, M.modelos - .4, { by: 'word', st: .11, d: .85 });
  sfx(F.n06.t, 'frase'); sfx(F.g01.t + .1, 'frase'); sfx(F.n08.t + .1, 'frase', { n: 1 });
  return t => { marca(t); assinatura(t); v1(t); v2(t); t1(t); t2(t); op(t1.tb.root, lerp(1, .5, ease(t, F.n08.t, F.n08.t + .6, E.outCubic))); };
});

/* Os tipos de seleção que a fala enumera (n08 e n10 são uma gravação só, e os tempos, medidos nela,
   contam do início de n08) e o modelo do GPS que cada um acende. Só se diz o que os seis modelos do
   catálogo cobrem: cursos FIC e vagas remanescentes (sorteio sem reserva), especializações (por
   títulos e por sorteio, com reserva), vagas remanescentes (chamada pública), tutores e bolsistas. */
const TIPOS = [
  [/^Ingresso em curso por sorteio, sem reserva/, 4.4],        // "para cursos FIC"
  [/^Ingresso em curso por análise de títulos/, 5.35],          // "e especializações"
  [/^Ingresso em curso por sorteio, com reserva/, 5.6],
  [/^Chamada pública com cadastro por sorteio/, 6.82],          // "de vagas remanescentes"
  [/^Cadastro de reserva por títulos/, 8.34],                    // "de tutores"
  [/^Seleção de bolsista de pesquisa ou extensão/, 9.3],       // "de bolsistas de pesquisa e extensão"
];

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
const T_ETAPA = r2(F.g04.t + 2), T_RESERVA = r2(F.g07.t + 1.91), T_DESEMPATE = r2(F.g08.t + 1.7);
produto('configurar', M.modelos, T_RESERVA, () => {
  const MO = 'rascunho_modelos', P = 'rascunho_c_perfis', ET = 'rascunho_c_etapas', EB = 'rascunho2_bolsista_etapas', ES = 'rascunho2_sorteio_etapas';
  // dois modelos da biblioteca: o título e as etiquetas de cada um; depois, os cartões inteiros
  const titulo = re => achar(MO, 'h3', re), etiquetas = re => achar(MO, 'ul', re), modelo = re => achar(MO, 'li', re);
  const A_ = /^Cadastro de reserva por títulos/, B_ = /^Chamada pública com cadastro/;
  // cada lista de concorrência: a linha do alto do seu grupo (a legenda, o código, a denominação e o percentual)
  const lista = n => { const f = achar(P, 'fieldset', /^MODALIDADE DE CONCORRÊNCIA/, n); return [f[0] - 8, f[1] - 8, f[2] + 16, 115]; };
  // o quadro de vagas: o rótulo de cada lista e o campo logo abaixo dele (20 + 3 + 40 px)
  const vagas = n => { const l = achar(P, 'label', [/^Ampla concorrência$/, /^Pessoas com deficiência \(PCD\)$/, /^Pessoas pretas, pardas e indígenas \(PPI\)$/][n]); return [l[0] - 8, l[1] - 7, 338, 72]; };
  // uma Etapa: como é concluída (com a nota mínima), o caráter e o peso — três grupos inteiros
  const como = achar(ET, 'fieldset', /^Como esta Etapa é concluída/, 1), car = achar(ET, 'fieldset', /^Caráter/, 1);
  const carater = achar(ET, 'label', /^Eliminatória$/, 1), classif = achar(ET, 'label', /^Classificatória$/, 1);
  const peso = achar(ET, 'label', /^Peso/, 1), notaMin = achar(ET, 'label', /^Nota mínima/, 0);
  const rComo = [como[0] - 6, como[1] - 6, como[2] + 12, como[3] + 10], rCar = [car[0] - 12, car[1] - 8, car[2] + 20, classif[1] + classif[3] - car[1] + 30], rPeso = [peso[0] - 16, peso[1] - 10, 312, 90];   // até antes do campo vizinho ("Avaliações por inscrição")
  const EE = 2.3, wE = (rComo[2] + rPeso[2]) * EE + 56, xE = (W - wE) / 2, yE = SEG.y + (SEG.h - rComo[3] * EE) / 2, hD = (rCar[3] + rPeso[3]) * EE + 40, yD = yE + (rComo[3] * EE - hD) / 2;
  // a primeira Etapa, dos botões da sua legenda até antes dos botões da seguinte
  const fs1 = achar(ET, 'fieldset', /^ETAPA DE AVALIAÇÃO 1 DE 4/), etapa1 = [fs1[0] - 8, fs1[1] - 18, fs1[2] + 16, fs1[3] + 20];
  // o barema: o alto de cada critério (a legenda, o nome, a pontuação máxima e como a comissão pontua)
  const criterio = n => { const c = achar(ET, 'fieldset', /^CRITÉRIO DO BAREMA/, n); return [c[0] - 8, c[1] - 13, c[2] + 16, 214]; };
  const legenda = n => { const c = achar(ET, 'span', /^CRITÉRIO DO BAREMA \d DE 4$/, n), nome = achar(ET, 'span', [/^Titulação na área da Educação$/, /^Experiência docente na educação profissional$/][n]); return [c[0] - 4, nome[1] - 4, nome[0] + nome[2] - c[0] + 8, nome[3] + 8]; };
  const pontos = n => achar(ET, 'input', /^30$/, n);
  // a Etapa de entrevista de outro Edital: a legenda e o nome
  const fsE = achar(EB, 'fieldset', /^ETAPA DE AVALIAÇÃO 1 DE 1/), nomeE = achar(EB, 'p', /^Nome da Etapa/);
  // a Etapa de verificação: a legenda, o nome e o Evento do Cronograma, na largura inteira
  const fsH = achar(ES, 'fieldset', /^ETAPA DE AVALIAÇÃO 2 DE 3/);
  /* os seis modelos que vêm com o GPS, três por fileira: o título e as etiquetas de cada um. Entram
     apagados e cada um acende inteiro quando a fala diz o seu tipo de seleção. */
  const EM = 1.49, GM = 36, LM = 370 * EM;
  const seis = TIPOS.map(([re, dt], i) => {
    const li = achar(MO, 'li', re), h3 = achar(MO, 'h3', re), uls = SHOTS[MO].els.filter(e => e[0] === 'ul' && / etiquetas-do-modelo /.test(' ' + e[1] + ' ')).map(e => e.slice(3, 7));
    const ul = uls.find(u => dentro(li, u)), u = une(h3, ul), r = [u[0] - 14, u[1] - 14, u[2] + 28, u[3] + 19];   // abaixo, só 5 px: a descrição começa 8 px depois das etiquetas
    return { r, dt, col: i % 3, fil: Math.floor(i / 3) };
  });
  const altF = [0, 1].map(f => Math.max(...seis.filter(c => c.fil === f).map(c => c.r[3])) * EM);
  const xM = SEG.x + (SEG.w - (3 * LM + 2 * GM)) / 2, yM = SEG.y + (SEG.h - (altF[0] + GM + altF[1])) / 2;
  const modelos6 = seis.map(c => posto(c.r, EM, xM + c.col * (LM + GM), yM + c.fil * (altF[0] + GM), { acende: r2(F.n08.t + c.dt) }));
  return [
  // "de estudantes, para cursos FIC e especializações; de vagas remanescentes; de tutores; de bolsistas…"
  { cap: MO, de: M.modelos, rotulo: 'Modelos prontos',
    cartoes: modelos6,
    marcas: modelos6.map(c => ({ r: c.r, a: c.acende, b: c.acende + 1.3, pad: -5, som: false })) },
  // "parte de um modelo": os dois modelos, inteiros
  { cap: MO, de: F.g02.t - .1, rotulo: 'Modelos prontos', em: 'linha', gap: 36,
    cartoes: [{ r: cx(modelo(A_), 6) }, { r: cx(modelo(B_), 6) }] },
  // as listas de concorrência do Perfil
  { cap: P, de: M.listas, rotulo: 'Perfis, vagas e listas de concorrência', gap: 24,
    cartoes: [0, 1, 2].map(n => ({ r: lista(n), de: M.listas + .12 * n })) },
  // o quadro de vagas: cada lista entra quando a fala a diz
  { cap: P, de: M.quadro, rotulo: 'Perfis, vagas e listas de concorrência', esc: 3.2, gap: 26,
    cartoes: [0, 1, 2].map(n => ({ r: vagas(n), de: n ? F.g03.t + [3.98, 4.55, 6.07][n] - .1 : null })) },
  // visão geral: uma Etapa do Edital, inteira
  { cap: ET, de: M.etapas, rotulo: 'Etapas sob medida',
    cartoes: [{ r: etapa1 }] },
  // de perto: o caráter; depois, o peso e a nota mínima
  { cap: ET, de: T_ETAPA, rotulo: 'Etapas sob medida',
    cartoes: [posto(rComo, EE, xE, yE), posto(rCar, EE, xE + rComo[2] * EE + 56, yD), posto(rPeso, EE, xE + rComo[2] * EE + 56, yD + rCar[3] * EE + 40)],
    marcas: [{ r: [carater[0] - 4, carater[1], 122, classif[1] + classif[3] - carater[1] + 2], a: T_ETAPA + .3, pad: 4 },
      { r: [peso[0] - 2, peso[1], 288, 64], a: F.g04.t + 4.35, pad: 4 }, { r: [notaMin[0], notaMin[1], 164, 64], a: F.g04.t + 5.14, pad: 6 }] },
  // o barema: dois critérios, e cada um acende — item a item
  { cap: ET, de: M.barema, rotulo: 'Barema, item a item', gap: 24,
    cartoes: [0, 1].map(n => ({ r: criterio(n), de: n ? M.barema + 1.0 : null })),
    marcas: [0, 1].flatMap(n => [{ r: legenda(n), a: M.barema + .35 + n * 1.1, pad: 4 }, { r: pontos(n), a: M.barema + .5 + n * 1.1, pad: 5, som: false }]) },
  // a Etapa de entrevista, num Edital nascido de outro modelo
  { cap: EB, de: M.entrevista, rotulo: 'Entrevistas', esc: 3,
    cartoes: [{ r: [fsE[0] - 8, fsE[1] - 16, nomeE[0] + nomeE[2] - fsE[0] + 16, nomeE[1] + nomeE[3] - fsE[1] + 24] }],
    marcas: [{ r: achar(EB, 'span', /^Entrevista$/), a: M.entrevista + .45, pad: 6 }] },
  // a Etapa de verificação; a restrição a quem concorre pela reserva vem no recorte
  { cap: ES, de: M.hetero, rotulo: 'Heteroidentificação',
    cartoes: [{ r: [fsH[0] - 8, fsH[1] - 16, fsH[2] + 16, 126] }],
    marcas: [{ r: achar(ES, 'span', /^Verificação da veracidade da autodeclaração/), a: M.hetero + .5, pad: 6 }] },
  ];
}, { selo: 'Tela real do GPS · dados fictícios' });

/* recorte: a quem a Etapa se aplica — é a tela dizendo "só para quem concorre pela reserva" */
recorte('reserva', T_RESERVA, M.classificar, {
  cap: 'rascunho2_sorteio_etapas', rec: [289, 1664, 440, 126], esc: 3, X: 300, Y: 500, selo: true,
  marcas: [{ r: achar_('rascunho2_sorteio_etapas', 'label', /^Só as inscrições destas Modalidades$/, 1), a: F.g07.t + 2.26, pad: 8 },
    { r: achar_('rascunho2_sorteio_etapas', 'label', /^Pretos, Pardos e Indígenas \(PPI\)/), a: F.g07.t + 2.86, pad: 8, som: false }],
  textos: root => [
    linhaDe(root, 'Heteroidentificação,', { size: 104, y: 222 }, T_RESERVA + .1, M.classificar - .35),
    linhaDe(root, '{só para quem concorre pela reserva.}', { size: 80, y: 356, maxW: 1640 }, F.g07.t + 2.11, M.classificar - .35),
  ],
});

produto('classificar', M.classificar, M.sorteio, () => {
  const C = 'rascunho_c_classificacao';
  const h4 = achar(C, 'h4', /^Critérios de desempate$/), crit = achar(C, 'fieldset', /^CRITÉRIO DE DESEMPATE/), remover = achar(C, 'p', /^Remover este critério/);
  const corte = achar(C, 'details', /^Regra de corte/);
  return [
  // os critérios de desempate: o título e o primeiro critério, até antes do "remover"
  { cap: C, de: M.classificar, rotulo: 'Desempate, corte e cadastro de reserva',
    cartoes: [{ r: [h4[0] - 16, h4[1] - 16, crit[2] + 32, remover[1] - 8 - (h4[1] - 16)] }],
    marcas: [{ r: h4.map((v, i) => i === 2 ? 240 : v), a: T_DESEMPATE + .25, pad: 6 }] },
  // a regra de corte, inteira
  { cap: C, de: F.g08.t + 3.1, rotulo: 'Desempate, corte e cadastro de reserva',
    cartoes: [{ r: cx(corte, 16) }],
    marcas: [{ r: achar(C, 'summary', /^Regra de corte/).map((v, i) => i === 2 ? 290 : v), a: F.g08.t + 3.35, pad: 6 }] },
  ];
});

/* recorte: as regras do sorteio, como a tela as mostra — a fonte dos números e o algoritmo que
   qualquer pessoa pode refazer */
recorte('sorteio', M.sorteio, M.mural, {
  cap: 'rascunho2_sorteio_classificacao', rec: [287, 2114, 783, 187], esc: 2.1, X: 138, Y: 480,
  textos: root => [
    linhaDe(root, 'Sorteio público, pela Loteria Federal,', { size: 88, y: 208, maxW: 1640 }, M.sorteio + .15, M.mural - .35),
    linhaDe(root, '{que qualquer pessoa confere.}', { size: 88, y: 338, maxW: 1640 }, F.g09.t + 2.61, M.mural - .35),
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

produto('previa', M.previa, M.publicado, () => {
  const PV = 'previa_classificacao', RV = 'rascunho2_sorteio_revisao';
  // a simulação: o cabeçalho do painel com a população fictícia, e o que a regra daria
  const cabeca = porClasse(PV, 'div', 'cabeca-do-painel'), candidatos = porClasse(PV, 'div', 'candidatos');
  const regra = achar(PV, 'p', /^A faixa é o trecho/), numeros = porClasse(PV, 'div', 'numeros');
  // a conferência: o que impede a submissão, no alto da página e na lista do que falta
  const h2 = achar(RV, 'h2', /^Como este Edital vai andar$/), imp = achar(RV, 'p', /^1 impedimento para submeter/), impede = achar(RV, 'li', /^IMPEDE Sorteio deste Edital/);
  return [
  { cap: PV, de: M.previa, rotulo: 'Prévia da classificação', gap: 30,
    cartoes: [{ r: cx(une(cabeca, candidatos), 8) }, { r: (u => [u[0] - 8, u[1] - 2, u[2] + 16, u[3] + 10])(une(regra, numeros)), de: M.previa + .5 }] },   // acima, rente ao parágrafo: logo antes há outra linha
  /* a conferência antes de publicar: o rascunho nascido do modelo de sorteio ainda não declarou a
     extração, e o GPS impede a submissão dizendo o que falta. São dezenas de regras como esta. */
  { cap: RV, de: M.confere, rotulo: 'O GPS confere antes de publicar', gap: 40,
    cartoes: [{ r: [h2[0] - 16, h2[1] - 8, 628, imp[1] + imp[3] - h2[1] + 18], f: 1.8 }, { r: [impede[0] - 8, impede[1] - 4, impede[2] + 16, impede[3] + 12], de: M.impede }],
    marcas: [{ r: [imp[0] - 2, imp[1] - 2, 344, imp[3] + 4], a: M.confere + .4, pad: 4, cor: VERMELHO_RGB },
      { r: impede, a: M.impede + .3, pad: 1, cor: VERMELHO_RGB }] },
  /* o documento se escreve: uma capa branca desce pela página e a descobre, linha a linha, e a
     câmera acompanha a escrita — é o único movimento desta parte, e é ele a demonstração */
  { cap: 'pdf_edital_1', de: M.edital, rotulo: 'O Edital, escrito pelo GPS', janela: true,
    /* a capa desce a 108 px/s e a câmera a acompanha, com a linha que se escreve a dois terços da
       janela (232 px de página); a câmera para no sumário, e a escrita termina sozinha */
    cam: [[M.edital, [30, 50, 535]], [M.edital + .3, [30, 50, 535], E.lin], [M.edital + 4.19, [30, 470, 535], E.lin], [M.publicado, [30, 470, 535], E.lin]],
    revela: { de: M.edital - .1, ate: M.edital + 5.0, y0: 168, y1: 720, curva: E.lin } },
  ];
}, { selo: 'Tela real do GPS · dados fictícios' });

/* =====================================================================================
   A IMUTABILIDADE — publicado não se altera; toda mudança é retificação; e o que isso dá ao certame
   ===================================================================================== */
produto('publicado', M.publicado, M.retificacao, () => [
  // as fases de abertura do Edital, no mapa da gestão: "Edital · Concluída · Publicado"
  { cap: 'f0_g_edital', de: M.publicado, esc: 3.4,
    cartoes: [{ r: (g => [g[0] - 10, g[1] - 10, g[2] + 14, g[3] + 20])(achar('f0_g_edital', 'section', /^ABERTURA/)) }],   // à direita, só até antes do grupo seguinte
    marcas: [{ r: achar('f0_g_edital', 'li', /^✓ Edital/), a: M.publicado + .3, b: M.publicado + 1.2, pad: 3 }] },
], { frase: { veu: F.g12.t - .2, linhas: [{ txt: 'Publicado,', t: F.g12.t, y: 452 }, { txt: '{o edital não se altera.}', t: F.g12.t + 0.97, y: 620 }] } });

/* a prova: a página pública de um Edital retificado — o aviso no alto e a Retificação na lista de documentos */
produto('retificacao', M.retificacao, M.garantias, () => {
  const PE = 'p_edital', aviso = achar(PE, 'p', /^Este Edital foi retificado/), docs = achar(PE, 'section', /^Edital e documentos/);
  return [
  { cap: PE, de: M.retificacao, rotulo: 'Retificação pública e registrada', gap: 30,
    cartoes: [{ r: [aviso[0] - 8, aviso[1] - 8, 880, aviso[3] + 16], f: 1.3 }, { r: cx(docs, 8), de: F.r01.t + 2.19 }],
    marcas: [{ r: achar(PE, 'li', /^Retificação .* O que mudou/), a: F.r01.t + 2.79, pad: 2 }] },
  ];
}, { selo: 'Tela real do GPS · dados fictícios' });

addScene('garantias', M.garantias, M.virada, root => {
  const linhas = [['Segurança.', 0.46], ['Transparência.', 1.45], ['{Credibilidade.}', 2.41]].map(([txt, dt], i) =>
    say(root, [txt], { size: 124, y: 312 + i * 150, cls: 'impacto' }, F.r02.t + dt, M.virada - .4, { by: 'char', st: .028, d: .7 }));
  // a ponte para a troca de lado: as três valem para os dois
  linhas.push(say(root, ['Para quem organiza e para quem concorre.'], { size: 56, y: 800, cls: 'sent soft' }, F.r02.t + 3.61, M.virada - .4, { by: 'word', st: .07, d: .7 }));
  sfx(M.garantias, 'corte'); [0.46, 1.45, 2.41].forEach((dt, i) => sfx(F.r02.t + dt, 'frase', { n: i ? 1 : 0 }));   // a quarta linha, menor, entra sem batida
  return t => { for (const f of linhas) f(t); op(root, Math.min(ease(t, M.garantias, M.garantias + .2, E.outCubic), 1 - prog(t, M.virada - .25, M.virada - .02))); };
});

/* =====================================================================================
   AS PASSAGENS — a seleção é uma só; o filme a acompanha passando da tela de quem conduz à tela de
   quem busca a vaga, e de volta, na ordem em que as coisas acontecem. Em cada passagem as duas telas
   ficam no quadro, nítidas, e um fio liga a mesma coisa nas duas.
   ===================================================================================== */

/* 1ª passagem — a comissão publicou o Edital; a seleção aparece, aberta, para quem busca a vaga.
   Depois, a tese desse lado: simples, rápido e claro. */
addScene('virada', M.virada, M.vitrine, root => {
  const G = 'f0_g_edital', V = 'f0_m_vitrine', passa = M.cai, tSai = F.c01.t - .6;
  const fase = achar(G, 'li', /^✓ Edital/), cartao = achar(V, 'li', /^ABERTA Seleção de estudantes/), titulo = achar(V, 'a', /^Seleção de estudantes/);
  const mon = aparelho(root, 'monitor', [{ cap: G, de: M.virada, cam: [262, 0, 1178], marcas: [{ r: fase, a: M.virada + .5, b: tSai + .3, pad: 4 }] }]);
  const cel = aparelho(root, 'celular', [{ cap: V, de: M.virada, cam: [0, SHOTS[V].h - 799, 390], marcas: [{ r: cartao, a: passa + 1.45, som: false }] }]);
  const svg = newSvg(root), liga = fio(svg, true);
  const quemC = lado(root, 'Comissão'), quemQ = lado(root, 'Quem se candidata', true);
  const diz = dizerEm(root, 130, 88);
  const tese = diz([['Para quem', 380], ['se candidata,', 478, .5], ['{simples, rápido}', 620, 2.29, true], ['{e claro.}', 718, 3.52, true]], F.c01.t + .2, M.vitrine - .4);
  sfx(passa, 'celular'); sfx(passa + .75, 'linha'); sfx(passa + 1.45, 'espelho'); sfx(F.c01.t + .2, 'frase'); sfx(F.c01.t + 2.49, 'frase', { n: 1 });
  return t => {
    mon.por(t, estado(t, [[passa, POS.monitorSo], [passa + 1.25, POS.monitorPar], [tSai, POS.monitorPar], [tSai + .7, POS.monitorFora, E.inCubic]]));
    // as duas nítidas enquanto o fio se desenha; depois, quem busca a vaga ganha o quadro
    cel.por(t, estado(t, [[passa + .1, POS.celularFora], [passa + 1.3, POS.celularPar, E.outExpo], [tSai, POS.celularPar], [tSai + 1.0, POS.celularFrente]]));
    const traco = ease(t, passa + .75, passa + 1.45, E.inOutCubic), some = 1 - clamp((t - tSai + .1) * 5);
    liga(mon.ponto(fase[0] + fase[2] / 2, fase[1] + fase[3] + 6), cel.ponto(cartao[0] - 7, titulo[1] + 20), traco, (t < passa + .7 ? 0 : 1) * some, 150);
    quemC(mon, Math.min(ease(t, M.virada + .3, M.virada + .8, E.outCubic), 1 - clamp((t - tSai) * 4)));
    quemQ(cel, ease(t, passa + 1.0, passa + 1.5, E.outCubic));
    for (const f of tese) f(t);
    op(root, Math.min(ease(t, M.virada, M.virada + .3, E.outCubic), 1 - prog(t, M.vitrine - .28, M.vitrine - .02)));
  };
});

/* =====================================================================================
   QUEM BUSCA A VAGA — descobre, entende e se inscreve: simples, rápido e claro
   ===================================================================================== */

/* a seleção aberta, na página pública: primeiro a página; depois, o cartão da seleção */
produto('vitrine', M.vitrine, M.portal, () => {
  const V = 'f0_p_vitrine', sel = porClasse(V, 'li', 'selecao'), aberta = achar(V, 'p', /^Inscrições abertas desde/);
  return [
  { cap: V, de: M.vitrine, rotulo: 'Seleções abertas, em página pública',
    cartoes: [{ r: [0, 0, 1440, 750] }], marcas: [{ r: sel, a: M.vitrine + .5, pad: 4, cor: AZUL_RGB }] },
  { cap: V, de: M.vitrine + 1.4, rotulo: 'Seleções abertas, em página pública',
    cartoes: [{ r: cx(sel, 8) }], marcas: [{ r: aberta, a: M.vitrine + 2.0, pad: 6, cor: AZUL_RGB }] },
  ];
}, { selo: 'Tela real do GPS · dados fictícios' });

/* a página da seleção: o que a pessoa precisa saber está à vista — a vaga inteira e o prazo */
produto('portal', M.portal, M.linguagem, () => {
  const E_ = 'f0_p_edital', vaga = porClasse(E_, 'li', 'perfil'), prazo = porClasse(E_, 'li', 'marco');
  const vagas = achar(E_, 'p', /^6 vagas imediatas/), req = achar(E_, 'p', /^REQUISITOS$/), dip = achar(E_, 'li', /^Diploma de graduação/), docs = achar(E_, 'summary', /^2 documentos obrigatórios/);
  const em = (r, dt) => ({ r, a: F.c03.t + dt, pad: 6, cor: AZUL_RGB });
  return [
  { cap: E_, de: M.portal, rotulo: 'Vagas, requisitos, documentos e prazos à vista', gap: 26, alinha: 'esq',
    cartoes: [{ r: cx(vaga, 8) }, { r: cx(prazo, 8), de: F.c03.t + 2.25 }],
    marcas: [em(vagas, 0.19), em([req[0], req[1], 646, dip[1] + dip[3] - req[1]], 0.7), em(docs, 1.87), { ...em(prazo, 2.6), pad: 3, som: false }] },
  ];
});

/* o Edital em linguagem simples: o sumário, que são as perguntas de quem vai se inscrever */
produto('linguagem', M.linguagem, M.ia, () => [
  { cap: 'pdf_edital_1', de: M.linguagem, rotulo: 'Edital em linguagem simples',
    cartoes: [{ r: [30, 448, 535, 232] }] },
], { selo: 'Tela real do GPS · dados fictícios' });

/* o assistente de IA: o painel real, de pé — primeiro com as perguntas sugeridas, depois com a resposta e as fontes */
addScene('ia', M.ia, M.inscricao, root => {
  // só o alto do painel (pergunta, resposta e o começo das fontes), para a letra crescer sem ele descer à faixa da legenda
  // o recorte termina entre duas linhas da primeira fonte: depois de "obrigatório", antes dos atalhos
  const painel = achar('ia_fontes', 'dialog', /^Assistente do edital/), literal = achar('ia_fontes', 'p', /^obrigatório$/), REC = [painel[0], 0, painel[2], literal[1] + literal[3] + 2], esc = 1.36;
  const cartao = div('painel-ia', root);
  Object.assign(cartao.style, { width: REC[2] * esc + 'px', height: REC[3] * esc + 'px' });
  const faces = ['ia_inicio', 'ia_fontes'].map(n => { const s = SHOTS[n], f = div('face', cartao); Object.assign(f.style, { backgroundImage: `url("${s.src}")`, backgroundSize: `${s.w * esc}px ${s.h * esc}px`, backgroundPosition: `${-REC[0] * esc}px ${-REC[1] * esc}px` }); return f; });
  const X0 = 1190, Y0 = 22;
  const destaque = (r, cor) => { const m = div('marca-ia', cartao); Object.assign(m.style, { left: ((r[0] - REC[0]) * esc - 6) + 'px', top: ((r[1] - REC[1]) * esc - 6) + 'px', width: (r[2] * esc + 12) + 'px', height: (r[3] * esc + 12) + 'px', boxShadow: `0 0 0 3.5px rgb(${cor}), 0 0 26px 4px rgba(${cor},.38)` }); return m; };
  const mPergunta = destaque(achar('ia_fontes', 'h3', /^Pergunta 1/), AZUL_RGB);
  const mFontes = destaque(achar('ia_fontes', 'summary', /^Consultar fontes/), AZUL_RGB);
  const etiqueta = say(root, ['Assistente de IA'], { size: 30, x: 130, y: 250, ax: 0, cls: 'rotulo', align: 'left' }, M.ia + .3, M.inscricao - .4, { by: 'char', st: .02, d: .5 });
  etiqueta.tb.root.style.color = AZUL;
  const dizer = dizerEm(root, 130, 82);
  const textos = [
    ...dizer([['Responde com base', 370], ['no próprio edital.', 468, .45], ['{E mostra a fonte.}', 566, 2.09, true]], F.c05.t + 2.39, F.c06.t - .3),
    ...dizer([['Na infraestrutura de IA', 370], ['{do Cefor,}', 468, 2.34, true], ['{no próprio Ifes.}', 566, 3.31, true]], F.c06.t + .3, M.inscricao - .4),
  ];
  const selo = div('selo-de-tela esq', root, 'Tela real do GPS · dados fictícios');
  sfx(M.ia, 'corte'); sfx(M.ia + .1, 'celular'); sfx(M.iaResposta, 'item'); sfx(F.c05.t + 4.58, 'item'); sfx(F.c06.t + .3, 'frase'); sfx(F.c06.t + 2.69, 'frase', { n: 1 });
  return t => {
    const sobe = ease(t, M.ia, M.ia + 1.0, E.outExpo);
    op(cartao, clamp((t - M.ia) * 4)); tr(cartao, `translate(${X0}px,${r2(Y0 + (1 - sobe) * 22)}px)`);
    op(faces[1], clamp((t - M.iaResposta) / .3));
    op(mPergunta, Math.min(clamp((t - M.iaResposta - .5) * 5), 1 - clamp((t - F.c05.t - 4.38) * 4)));
    op(mFontes, clamp((t - F.c05.t - 4.58) * 5));
    etiqueta(t); for (const f of textos) f(t);
    op(selo, Math.min(ease(t, M.ia + .6, M.ia + 1.1, E.outCubic), 1 - prog(t, M.ia + 3.0, M.ia + 3.5)));
    op(root, Math.min(ease(t, M.ia, M.ia + .22, E.outCubic), 1 - prog(t, M.inscricao - .28, M.inscricao - .02)));
  };
});

/* A inscrição, e a 2ª passagem. A mesma página no computador e no celular — do acesso ao
   comprovante; depois a tela de quem se inscreveu fica, a página pública sai, e do outro lado chega a
   lista de inscrições da comissão, com a linha do mesmo protocolo. */
addScene('inscricao', M.inscricao, M.teseOp, root => {
  const PG = 'f0_p_edital', AC = 'f0_m_acesso', CP = 'f1_h_comprovante', L = 'final_inscricoes', passa = M.sobe, tFoco = M.teseOp - 1.0;
  const linha = achar(L, 'tr', /^INS-2026-6E8JYAS2 Helena Prado/), prot = achar(CP, 'p', /^PROTOCOLO INS-2026-6E8JYAS2/);
  const pagina = aparelho(root, 'monitor', [{ cap: PG, de: M.inscricao, cam: [0, 40, 1440], marcas: [{ r: achar(PG, 'a', /^Ver vagas e inscrever-se/), a: M.inscricao + .4, b: M.celular + 1.2, pad: 6, cor: AZUL_RGB }] }]);
  // o pé da lista, onde está a inscrição que acabou de chegar; a câmera não passa do fim da página
  const lista = aparelho(root, 'monitor', [{ cap: L, de: M.volta, cam: [262, SHOTS[L].h - 736, 1178], marcas: [{ r: [linha[0] + 4, linha[1] + 2, linha[2] - 8, linha[3] - 4], a: passa + 1.4, pad: 3, som: false }] }]);
  const cel = aparelho(root, 'celular', [
    { cap: AC, de: M.celular, rola: [[M.celular, 40]], marcas: [{ r: achar(AC, 'button', /^Receber código de acesso/), a: M.celular + 1.3 }] },
    /* só o alto do comprovante: mais abaixo a página mostra CPF, e-mail e telefone. São fictícios,
       mas um CPF válido pode coincidir com o de alguém. */
    { cap: CP, de: M.comprovante, rola: [[M.comprovante, 24]], marcas: [{ r: achar(CP, 'p', /^✓ Inscrição enviada/), a: M.comprovante + .6, b: M.volta + .5 }, { r: prot, a: M.volta + .35, som: false }] },
  ]);
  const svg = newSvg(root), liga = fio(svg, false);
  const quemC = lado(root, 'Comissão'), quemQ = lado(root, 'Quem se candidata', true);
  const rot = div('rotulo-de-capacidade', root, '<i></i>Inscrição no computador ou no celular');
  sfx(M.inscricao, 'corte'); sfx(M.celular, 'celular'); sfx(M.inscricao + .1, 'rotulo'); sfx(passa, 'celular'); sfx(passa + .7, 'linha'); sfx(passa + 1.4, 'espelho');
  return t => {
    pagina.por(t, estado(t, [[M.volta - .1, POS.monitorPar], [M.volta + .55, POS.monitorFora, E.inCubic]]));
    lista.por(t, estado(t, [[passa + .05, POS.monitorFora], [passa + 1.3, POS.monitorPar, E.outExpo], [tFoco, POS.monitorPar], [tFoco + .9, POS.monitorFrente]]));
    cel.por(t, estado(t, [[M.celular, POS.celularBaixo], [M.celular + 1.15, POS.celularPar, E.outExpo], [tFoco, POS.celularPar], [tFoco + .9, POS.celularRecua]]));
    const traco = ease(t, passa + .7, passa + 1.4, E.inOutCubic);
    liga(cel.ponto(prot[0] - 7, prot[1] + prot[3] / 2), lista.ponto(linha[0] + linha[2] + 2, linha[1] + linha[3] / 2), traco, t < passa + .65 ? 0 : 1);
    op(rot, Math.min(ease(t, M.inscricao + .1, M.inscricao + .5, E.outCubic), 1 - prog(t, M.volta - .35, M.volta - .1)));
    quemQ(cel, Math.min(ease(t, M.volta + .2, M.volta + .7, E.outCubic), 1 - clamp((t - tFoco) * 2) * .5));
    quemC(lista, ease(t, passa + 1.0, passa + 1.5, E.outCubic));
    op(root, Math.min(ease(t, M.inscricao, M.inscricao + .22, E.outCubic), 1 - prog(t, M.teseOp - .28, M.teseOp - .02)));
  };
});

/* =====================================================================================
   A COMISSÃO CONDUZ — a tese da operação: o que se configurou uma vez, agora se confere e confirma
   ===================================================================================== */
addScene('teseOp', M.teseOp, M.inscricoes, root => {
  const s1 = say(root, ['Configura uma vez.'], { size: 112, y: 452, cls: 'impacto' }, F.n04.t - .05, M.inscricoes - .4, { by: 'word', st: .1, d: .85 });
  const s2 = say(root, ['{Depois, é conferir e confirmar.}'], { size: 100, y: 610, cls: 'impacto' }, F.n04.t + 2.3, M.inscricoes - .4, { by: 'word', st: .11, d: .85 });
  sfx(F.n04.t, 'frase'); sfx(F.n04.t + 2.3, 'frase', { n: 1 });
  return t => {
    s1(t); s2(t); op(s1.tb.root, lerp(1, .5, ease(t, F.n04.t + 2.2, F.n04.t + 2.8, E.outCubic)));
    op(root, Math.min(ease(t, M.teseOp, M.teseOp + .25, E.outCubic), 1 - prog(t, M.inscricoes - .28, M.inscricoes - .02)));
  };
});

/* =====================================================================================
   A COMISSÃO CONDUZ — das inscrições à vaga ocupada
   ===================================================================================== */
/* O mesmo cartão da página pública em três dias do calendário do certame: o banco é um só, e o que
   muda é o relógio do servidor (13/11, 16/11 e 28/11). Ninguém abriu nem fechou: os prazos são os
   do Edital publicado. A data ao alto diz de quando é cada captura. */
const T_ABRE = r2(F.g13.t + 0.9), T_FECHA = r2(F.g13.t + 1.4);
recorte('prazos', M.inscricoes, M.chegam, {
  estados: [{ cap: 'f0antes_p_vitrine', de: M.inscricoes }, { cap: 'f0_p_vitrine', de: T_ABRE }, { cap: 'f0fim_p_vitrine', de: T_FECHA }],
  rec: [14, 349, 620, 398], esc: 1.68, X: 800, Y: 226, selo: true, rotulo: 'Inscrições nos prazos do edital' + AUTO,
  marcas: [{ r: achar_('f0antes_p_vitrine', 'p', /^Inscrições começam em/), a: M.inscricoes + .7, b: T_ABRE - .05, pad: 7, som: false },
    { r: achar_('f0_p_vitrine', 'p', /^Inscrições abertas desde/), a: T_ABRE + .05, b: T_FECHA - .05, pad: 7 },
    { r: achar_('f0fim_p_vitrine', 'p', /^Inscrições encerradas em/), a: T_FECHA + .05, pad: 7 }],
  textos: root => [
    linhaDe(root, 'Abrem e fecham', { size: 84, x: 110, y: 470, ax: 0, maxW: 620 }, F.g13.t + .7, M.chegam - .35),
    linhaDe(root, '{automaticamente.}', { size: 84, x: 110, y: 572, ax: 0, maxW: 620 }, F.g13.t + 1.85, M.chegam - .35),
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

/* as inscrições chegam: a tabela da gestão, linha a linha */
produto('inscricoes', M.chegam, M.mesa, () => {
  const FI = 'final_inscricoes', tab = achar(FI, 'table'), linhas = [0, 1, 2, 3, 4, 5, 6].map(i => 378 + 62 * i);
  return [
  { cap: FI, de: M.chegam, rotulo: 'Chegam com os documentos',
    cartoes: [{ r: [tab[0] - 8, tab[1] - 8, tab[2] + 16, linhas[6] - tab[1] + 10] }],
    revela: { de: M.chegam + .15, ate: M.chegam + 2.0, linhas, cor: '#f8f8f8' } },
  ];
});

produto('mesa', M.mesa, M.agenda, () => {
  /* a mesma tela, fotografada numa janela mais baixa (1440 × 580): o visor do documento acompanha a
     altura da janela, e assim ele, os dados da inscrição e os documentos apresentados cabem inteiros
     num quadro só, como a avaliadora os vê */
  const MD = 'mesa2_tela', MF = 'mesa_ficha';
  const visor = porClasse(MD, 'aside', 'painel-documento'), ficha = porClasse(MD, 'dl', 'ficha'), apresentados = achar(MD, 'section', /^Documentos apresentados/);
  const abrir = [0, 1].map(n => achar(MD, 'a', /^Abrir$/, n)), barra = porClasse(MD, 'div', 'barra-do-painel');
  const tabela = porClasse(MF, 'table', 'tabela-da-ficha'), total = achar(MF, 'output', /^90 de 100/), parcelas = [0, 1, 2, 3].map(i => achar(MF, 'output', /^\d+$/, i));
  return [
    // a tela da avaliadora: o documento aberto à esquerda; à direita, a inscrição e os documentos, cada um com o seu "Abrir"
    { cap: MD, de: M.mesa, rotulo: 'Mesa de avaliação',
      cartoes: [{ r: cx(une(visor, une(ficha, apresentados)), 10) }],
      marcas: [...abrir.map((r, i) => ({ r, a: F.g14.t + 1.1 + i * .2, b: F.g14.t + 2.5, pad: 5, som: i === 0 })),
        { r: [barra[0] + 6, barra[1] + 8, 200, barra[3] - 16], a: F.g14.t + 2.4, pad: 2 }] },
    // a ficha do barema, inteira: as parcelas e o total que o sistema soma
    { cap: MF, de: M.fichaBarema, rotulo: 'Mesa de avaliação',
      cartoes: [{ r: cx(tabela, 8) }],
      marcas: [...parcelas.map((r, i) => ({ r, a: M.fichaBarema + .3 + i * .25, b: M.fichaBarema + 1.6, pad: 7 })),
        { r: total, a: M.fichaBarema + 1.8, b: F.g15.t, pad: 9, som: false }] },
  ];
}, { frase: { veu: F.g15.t - .25, linhas: [{ txt: 'O sistema calcula.', t: F.g15.t, y: 452 }, { txt: 'Quem decide é {a comissão.}', t: F.g16.t, y: 620 }] } });

/* Da agenda ao Centro de Controle. Nos atos que a comissão pratica, o rótulo diz quanto custa: o
   botão que abre a conferência e o botão que confirma são os dois cliques, e a tela real os mostra. */
produto('conduzir', M.agenda, M.desce, () => {
  const AG = 'ag_configurar', AM = 'ag_montada', HF = 'het_ficha_1_0', F3 = 'f3_marco', FC_ = 'f3_marco_conferir', OR = 'final_ordem_m2', PR = 'final_p_resultado_0',
    RC = 'final_g_recurso_0', CV = 'f8_g_convocacao', CC = 'f8_g_convocar_conferir', PX = 'f9c_g_convocacao', CE = 'final_centro';
  // a agenda: o que se configurou (atendimento, dias e horários) e, ao lado, o veredito do GPS
  const config = cx(une(achar(AG, 'section', /^1 Atendimento/), achar(AG, 'section', /^2 Dias e horários/)), 8), veredito = porClasse(AG, 'div', 'veredito');
  const cabe = cx(une(veredito, porClasse(AG, 'div', 'medidor')), 8);
  // a grade do dia: as abas e sete horários
  const abas = achar(AM, 'nav', /^Seg\., 25\/01/), horarios = [334, 375, 417, 459, 501, 543, 584, 626];
  // a banca: a seção da avaliação, até a conclusão da análise
  const aval = achar(HF, 'section', /^Avaliação/), conclusao = achar(HF, 'fieldset', /^Conclusão da análise/), independentes = achar(HF, 'p', /^Os demais membros não veem/);
  // classificar: as três listas do marco e os gestos; depois, a conferência inteira
  const cabecalho = achar(F3, 'thead'), gestos = porClasse(F3, 'div', 'gestos'), bClassificar = achar(F3, 'button', /^Classificar as listas do marco/), bDefinir = achar(F3, 'button', /^Definir até onde se chama/);
  const h1c = achar(FC_, 'h1', /^Confira antes de confirmar/), confirmar = porClasse(FC_, 'form', 'confirmar'), bConfirma = achar(FC_, 'button', /^Classificar 3 listas/);
  const ordem = achar(OR, 'section', /^Ordem calculada/), posicoes = [556, 595, 635, 674, 714, 753, 793, 832, 872];
  // o recurso: a peça, com o prazo; e a admissibilidade e a decisão
  const peca = achar(RC, 'h2', /^A peça$/), fichaR = porClasse(RC, 'dl', 'ficha'), admiss = achar(RC, 'h2', /^Admissibilidade$/), decisao = achar(RC, 'p', /^Erro material de soma/), deferido = achar(RC, 'p', /^Recurso deferido/);
  // convocar: quem será convocado e o botão que abre a conferência; depois, o que acontece ao confirmar
  const h2cv = achar(CV, 'h2', /^Convocar os titulares num ato só$/), quem = porClasse(CV, 'ol', 'consequencias'), bConferir = achar(CV, 'button', /^Conferir antes de convocar as 4/);
  const aoConfirmar = porClasse(CC, 'section', 'ao-confirmar'), bConvocar = achar(CC, 'button', /^Convocar 4 pessoas e enviar 4 mensagens/);
  const fila = achar(PX, 'ol', /Diana Ferraz .* próxima da fila/), h2px = achar(PX, 'h2', /^Quem pode ser chamado$/);
  // o Centro de Controle: o mapa das fases e, depois, "O que fazer agora"
  const agora = porClasse(CE, 'section', 'cc-agora'), destaque = porClasse(CE, 'article', 'cc-destaque');
  /* os relatórios: o do Edital do filme (o título e os principais números) e o consolidado da unidade
     (o título, com o conjunto, e a tabela por Edital). O consolidado é do banco de demonstração, que
     tem cinco Editais publicados; o certame do filme tem um só. */
  const RE = 'rel_relatorio', RU = 'rel_consolidado_l';
  const h1e = achar(RE, 'h1', /^Relatório do Edital/), numeros = achar(RE, 'section', /^Principais números/);
  const h1u = achar(RU, 'h1', /^Relatório Consolidado/), conjunto = achar(RU, 'p', /^Publicados em 2026/), porEdital = une(achar(RU, 'h2', /^Por Edital$/), achar(RU, 'table', /^Vagas imediatas, inscrições/));
  return [
  { cap: AG, de: M.agenda, rotulo: 'Distribuição das entrevistas' + AUTO, em: 'linha', esc: 1, gap: 40,
    cartoes: [{ r: config, f: 1.2 }, { r: cabe, f: 2.3, de: M.agenda + .5 }],
    marcas: [{ r: porClasse(AG, 'p', 'titulo-do-veredito'), a: M.agenda + 1.0, pad: 8 }] },
  /* a grade se preenche: dia, hora e pessoa, uma linha de cada vez. A captura é a da agenda já
     distribuída pelo GPS; a sequência é da montagem. */
  { cap: AM, de: M.agendaMontada, rotulo: 'Distribuição das entrevistas' + AUTO,
    cartoes: [{ r: [abas[0] - 8, abas[1] - 8, abas[2] + 16, horarios[7] + 1 - (abas[1] - 8)] }],
    revela: { de: M.agendaMontada + .2, ate: M.agendaMontada + 2.4, linhas: horarios, cor: '#fff' } },
  { cap: HF, de: M.banca, rotulo: 'Banca de heteroidentificação', esc: 2.7,
    cartoes: [{ r: [aval[0] - 16, aval[1] - 8, 656, conclusao[1] + conclusao[3] - aval[1] + 11] }],   // até o fim do grupo, antes do rótulo "Parecer"
    marcas: [{ r: [independentes[0] - 2, independentes[1], 420, independentes[3]], a: F.g18.t + 2.01, pad: 6 }] },
  // classificar: o gesto do marco (1º clique) e a conferência que o confirma (2º), para as três listas
  { cap: F3, de: M.ordem, rotulo: 'Classificar · 2 cliques', gap: 36,
    cartoes: [{ r: [cabecalho[0] - 8, cabecalho[1] - 8, cabecalho[2] + 16, 232] }, { r: [gestos[0] - 18, gestos[1] - 10, bDefinir[0] + bDefinir[2] - gestos[0] + 36, gestos[3] + 26], f: 1.4 }],   // acima, só até o fim do parágrafo de ajuda
    marcas: [{ r: bClassificar, a: M.ordem + .7, pad: 5 }],
    cliques: [{ r: bClassificar, t: M.confirma - .3 }] },
  { cap: FC_, de: M.confirma, rotulo: 'Classificar · 2 cliques',
    cartoes: [{ r: [h1c[0] - 8, h1c[1] - 8, h1c[2] + 16, confirmar[1] + confirmar[3] - h1c[1] + 16] }],
    marcas: [{ r: bConfirma, a: M.confirma + .5, pad: 7 }],
    cliques: [{ r: bConfirma, t: M.ordemFeita - .3 }] },
  /* confirmou: a ordem aparece, posição a posição. A tela real já chega pronta; a sequência é da montagem. */
  { cap: OR, de: M.ordemFeita, rotulo: 'Classificação por lista',
    cartoes: [{ r: [ordem[0] - 8, ordem[1] - 8, ordem[2] + 16, posicoes[8] + 1 - (ordem[1] - 8)] }],
    revela: { de: M.ordemFeita + .15, ate: M.ordemFeita + 1.75, linhas: posicoes, cor: '#f8f8f8' } },
  /* o documento se escreve, como o Edital se escreveu: quem compõe o PDF é o GPS. A câmera acompanha a escrita. */
  { cap: 'pdf_resultado', de: M.resultado, rotulo: 'Documento oficial do resultado' + AUTO, janela: true,
    cam: [[M.resultado, [30, 56, 535]], [M.resultado + .25, [30, 56, 535], E.lin], [M.noAr, [30, 569, 535], E.lin]],
    revela: { de: M.resultado - .05, ate: M.noAr, y0: 150, y1: 731, curva: E.lin } },
  // a página pública do mesmo resultado: publicar e estar no ar são o mesmo ato
  { cap: PR, de: M.noAr, rotulo: 'Publicou, está no ar',
    cartoes: [{ r: [0, 0, 780, 340] }],
    marcas: [{ r: [20, 74, 556, 40], a: M.noAr + .5, pad: 3 }] },
  { cap: RC, de: M.recurso, rotulo: 'Recursos', gap: 30,
    cartoes: [{ r: [peca[0] - 16, peca[1] - 8, peca[2] + 32, fichaR[1] + fichaR[3] - peca[1] + 16] }, { r: [admiss[0] - 16, admiss[1] - 8, admiss[2] + 32, decisao[1] + decisao[3] - admiss[1] + 16], de: M.recurso + 2.0 }],
    marcas: [{ r: [deferido[0] - 2, deferido[1], 604, deferido[3]], a: M.convocar - 1.8, pad: 6 }] },
  // convocar os titulares: o botão que confere (1º clique) e a página que confirma (2º)
  { cap: CV, de: M.convocar, rotulo: 'Convocar os titulares · 2 cliques', gap: 36,
    cartoes: [{ r: [h2cv[0] - 8, h2cv[1] - 8, h2cv[2] + 16, quem[1] + quem[3] - h2cv[1] + 14] }, { r: cx(bConferir, 18), f: 1.6 }],
    marcas: [{ r: bConferir, a: M.convocar + .9, pad: 6 }],
    cliques: [{ r: bConferir, t: M.convConfere - .3 }] },
  { cap: CC, de: M.convConfere, rotulo: 'Convocar os titulares · 2 cliques',
    cartoes: [{ r: cx(aoConfirmar, 8) }],
    marcas: [{ r: bConvocar, a: M.convConfere + .3, pad: 7 }],
    cliques: [{ r: bConvocar, t: M.proximo - .3 }] },
  // depois da chamada, a tela já diz quem é a próxima da fila para a vaga que vagar
  { cap: PX, de: M.proximo, rotulo: 'O sistema mostra quem é o próximo',
    cartoes: [{ r: [h2px[0] - 8, h2px[1] - 8, h2px[2] + 16, fila[1] + fila[3] - h2px[1] + 16] }],
    marcas: [{ r: achar(PX, 'li', /Diana Ferraz .* próxima da fila/), a: M.proximo + .5, pad: 2 }] },
  // onde a seleção está: o mapa das fases, inteiro
  { cap: CE, de: M.centro, rotulo: 'Centro de Controle',
    cartoes: [{ r: cx(porClasse(CE, 'div', 'cc-grupos'), 8) }] },
  // e o que fazer agora
  { cap: CE, de: F.g23.t + 3.29, rotulo: 'Centro de Controle', esc: 2.5,   // fica até os relatórios entrarem
    cartoes: [{ r: [agora[0] - 8, agora[1] - 8, agora[2] + 16, destaque[1] + destaque[3] - agora[1] + 18] }] },
  // "de cada edital": o relatório do Edital que o filme acompanhou
  { cap: RE, de: F.g25.t - .15, rotulo: 'Relatório do Edital', gap: 30,
    cartoes: [{ r: [h1e[0] - 10, h1e[1] - 10, h1e[2] + 20, h1e[3] + 20] }, { r: cx(numeros, 10), de: F.g25.t + .45 }] },
  // "e de todas as seleções da unidade": o consolidado
  { cap: RU, de: F.g25.t + 2.89, rotulo: 'Relatório consolidado da unidade', gap: 30,
    cartoes: [{ r: [h1u[0] - 10, h1u[1] - 10, h1u[2] + 20, conjunto[1] + conjunto[3] - h1u[1] + 20] }, { r: cx(porEdital, 10), de: F.g25.t + 3.34 }] },
  /* a frase que conclui o bloco entra sobre os relatórios, como "O sistema calcula…" entrou sobre a mesa */
  ];
}, { selo: 'Tela real do GPS · dados fictícios',
  frase: { veu: F.n09.t - .3, linhas: [{ txt: 'O GPS simplifica a operação.', t: F.n09.t, y: 452, size: 112 }, { txt: 'A comissão mantém {o controle.}', t: F.n09.t + 2.95, y: 610, size: 112 }] } });

/* =====================================================================================
   QUEM SE CANDIDATA, DE NOVO — a 3ª passagem, o resultado publicado, o próximo passo, e a vaga
   ===================================================================================== */
/* Do lado da comissão, o Centro de Controle — a tela em que o bloco anterior termina —, com a fase
   "Resultado e recursos" concluída; do outro, a página pública do mesmo resultado, no celular. As
   duas ficam ligadas; depois o celular ganha o quadro e é nele que a cena segue: o que a comissão
   faz chega a quem se candidatou como situação, e a tela diz se pede ação. */
addScene('passos', M.desce, M.fecho, root => {
  const svg = newSvg(root), CE = 'final_centro', RS = 'final_m_resultado_0', AC = 'f4_h_acompanhamento';
  const passa = M.cai3, tSai = M.desce + 3.1, tRola = tSai + 1.5;
  const fase = achar(CE, 'li', /^✓ Resultado e recursos/), h1m = achar(RS, 'h1', /^Resultado definitivo/), primeira = achar(RS, 'tr', /HELENA PRADO/);
  const nota = achar(AC, 'p', /^Habilitada · pontuação 90/), parcela = achar(AC, 'p', /^Máxima 30 · pontuação reconhecida 27/);
  const mon = aparelho(root, 'monitor', [{ cap: CE, de: M.desce, cam: [262, 0, 1178], marcas: [{ r: fase, a: M.desce + .5, b: tSai + .3, pad: 4 }] }]);
  const cel = aparelho(root, 'celular', [
    // o resultado, na página pública: é o que a comissão publicou; a página rola até a linha de quem se inscreveu
    { cap: RS, de: M.desce, rola: [[tRola, 70], [tRola + 1.1, primeira[1] - 330, E.inOutCubic]],
      marcas: [{ r: h1m, a: passa + 1.45, b: tRola + .2, som: false }, { r: [primeira[0], primeira[1], 358, primeira[3]], a: tRola + 1.1 }] },
    { cap: AC, de: M.acompanha, rola: [[M.acompanha, 300], [M.acompanha + 2.2, 300], [M.espelho - .15, nota[1] - 235, E.inOutCubic]],
      marcas: [{ r: achar(AC, 'h3', /^O que fazer/), a: M.acompanha + 1.0, b: M.acompanha + 2.6 }, { r: nota, a: M.espelho, som: false }, { r: parcela, a: M.espelho + .5, som: false }] },
    /* "Se precisa agir, a tela diz o quê": a fala c08 começa com esta tela, e o destaque do próximo
       passo acende quando ela diz "a tela diz o quê" (1,11 s) */
    { cap: 'f9c_h_convocacao', de: M.convocada, rola: [[M.convocada, 130], [M.convocada + .35, 130], [F.c08.t + 1.29, 330, E.inOutCubic]],
      marcas: [{ r: achar('f9c_h_convocacao', 'section', /^Seu próximo passo/), a: F.c08.t + 1.44 }] },
    { cap: 'final_h_convocacao', de: M.vaga, rola: [[M.vaga, 150], [M.vaga + 1.6, 150], [M.vaga + 2.8, 560, E.inOutCubic]],
      marcas: [{ r: achar('final_h_convocacao', 'h2', /^Resultado registrado: Vaga aceita/), a: M.vaga + .5, b: M.vaga + 2.1 }, { r: achar('final_h_convocacao', 'section', /^Onde você está/), a: M.vaga + 3.0 }] },
  ]);
  const liga = fio(svg, true);
  const quemC = lado(root, 'Comissão'), quemQ = lado(root, 'Quem se candidata', true);
  const dizer = dizerEm(root, 130, 80);
  const textos = [
    ...dizer([['Publicou,', 250], ['{chegou.}', 346, .7, true]], tSai + .7, M.acompanha - .15),
    ...dizer([['Sabe o que aconteceu', 250], ['{e o que vem a seguir.}', 346, 1.46, true]], F.c07.t + 1.28, M.convocada - .15),
    ...dizer([['Precisa agir?', 250], ['{A tela diz o quê.}', 346, 1.14, true]], F.c08.t + .05, M.vaga - .15),
    ...dizer([['Até a notícia', 250], ['mais esperada:', 346, 1.16], ['{a vaga.}', 442, 2.6, true]], F.g27.t, M.saiCelular - .1),
  ];
  // o espelho: o total que a avaliadora viu na mesa, ao lado da nota que a pessoa vê no celular
  const tot = achar('mesa_ficha_doc', 'tr', /^Total/), esc = 2.7, REC = [tot[0], tot[1] - 9, 286, 56];
  const esp = div('espelho', root), s = SHOTS.mesa_ficha_doc, rec = div('recorte', esp);
  Object.assign(rec.style, { width: REC[2] * esc + 'px', height: REC[3] * esc + 'px', backgroundImage: `url("${s.src}")`,
    backgroundSize: `${s.w * esc}px ${s.h * esc}px`, backgroundPosition: `${-REC[0] * esc}px ${-REC[1] * esc}px`, top: '44px' });
  div('de-onde', esp, 'Na mesa da comissão');
  const EX = 130, EY = 640;
  const defs = svgEl('defs', svg), grad = svgEl('linearGradient', defs, { id: 'espelho-fio', x1: 0, y1: 0, x2: 1, y2: 0 });
  svgEl('stop', grad, { offset: 0, 'stop-color': VERDE }); svgEl('stop', grad, { offset: 1, 'stop-color': AZUL });
  const espelho = svgEl('path', svg, { fill: 'none', 'stroke-width': 3, 'stroke-linecap': 'round', stroke: 'url(#espelho-fio)', pathLength: 1 });
  const selo = div('selo-de-tela esq', root, 'Tela real do GPS · dados fictícios');
  sfx(M.desce, 'corte'); sfx(passa, 'celular'); sfx(passa + .75, 'linha'); sfx(passa + 1.45, 'espelho'); sfx(M.espelho, 'espelho');
  const desce = { ...POS.celularGrande, cy: POS.celularGrande.cy + 340, o: 0 };
  return t => {
    mon.por(t, estado(t, [[passa, POS.monitorSo], [passa + 1.25, POS.monitorPar], [tSai, POS.monitorPar], [tSai + .7, POS.monitorFora, E.inCubic]]));
    // as duas nítidas enquanto o fio se desenha; depois o celular vem para a frente, e a cena é dele
    cel.por(t, estado(t, [[passa + .1, POS.celularFora], [passa + 1.3, POS.celularPar, E.outExpo], [tSai, POS.celularPar], [tSai + 1.2, POS.celularGrande],
      [M.saiCelular, POS.celularGrande], [M.saiCelular + .9, desce, E.inCubic]]));
    const traco = ease(t, passa + .75, passa + 1.45, E.inOutCubic), some = 1 - clamp((t - tSai + .1) * 5);
    liga(mon.ponto(fase[0] + fase[2] / 2, fase[1] - 6), cel.ponto(h1m[0] - 7, h1m[1] + h1m[3] / 2), traco, (t < passa + .7 || t > tSai + .2 ? 0 : 1) * some, -130);
    quemC(mon, Math.min(ease(t, M.desce + .3, M.desce + .8, E.outCubic), 1 - clamp((t - tSai) * 4)));
    quemQ(cel, Math.min(ease(t, passa + 1.0, passa + 1.5, E.outCubic), 1 - clamp((t - tSai) * 3)));
    for (const f of textos) f(t);
    op(selo, Math.min(ease(t, tSai + 1.4, tSai + 2.0, E.outCubic), 1 - prog(t, tSai + 3.6, tSai + 4.1)));
    // o fio do espelho sai da nota, no celular, e chega ao total que a comissão viu
    const visto = Math.min(ease(t, M.espelho, M.espelho + .5, E.outCubic), 1 - prog(t, M.convocada - .45, M.convocada - .1));
    op(esp, visto); tr(esp, `translate(${EX}px,${r2(EY + (1 - visto) * 26)}px)`);
    const [nx, ny] = cel.ponto(nota[0] - 8, nota[1] + nota[3] / 2), ex = EX + REC[2] * esc + 6, ey = EY + 44 + REC[3] * esc / 2;
    setA(espelho, 'd', `M${r2(ex)},${r2(ey)} C ${r2(ex + 110)},${r2(ey)} ${r2(nx - 110)},${r2(ny)} ${r2(nx)},${r2(ny)}`);
    const p = ease(t, M.espelho + .05, M.espelho + .7, E.inOutCubic);
    // desenha-se do celular para a mesa: o traço cresce a partir da ponta da direita
    setA(espelho, 'stroke-dasharray', `0 ${r2((1 - p) * 1000) / 1000} ${r2(p * 1000) / 1000} 2`);
    setA(espelho, 'opacity', r2(t < M.espelho ? 0 : visto));
    op(root, Math.min(ease(t, M.desce, M.desce + .25, E.outCubic), 1 - prog(t, M.fecho - .3, M.fecho - .02)));
  };
});

/* =====================================================================================
   FECHO — o propósito, as duas peças da mesma estratégia, e a assinatura
   ===================================================================================== */
addScene('fecho', M.fecho, M.fim, root => {
  const svg = newSvg(root);
  const p1 = say(root, ['O acesso à educação pública'], { size: 96, y: 452, cls: 'impacto' }, F.g28.t - .05, F.g29.t - .6, { by: 'word', st: .11, d: .9 });
  const p2 = say(root, ['{começa muito antes da sala de aula.}'], { size: 88, y: 600, cls: 'impacto' }, F.g28.t + 1.6, F.g29.t - .6, { by: 'word', st: .12, d: .9 });
  const a1 = say(root, ['O Ifes Ads aproxima as pessoas das oportunidades.'], { size: 62, y: 462, cls: 'impacto' }, F.g29.t - .05, M.assinatura - .7, { by: 'word', st: .07, d: .8 });
  const a2 = say(root, ['O GPS organiza {o caminho até a vaga.}'], { size: 62, y: 582, cls: 'impacto' }, F.g29.t + 3.72, M.assinatura - .7, { by: 'word', st: .08, d: .8 });
  /* As duas marcas, cada uma com a sua frase. A do Ifes Ads se forma no centro enquanto a locução diz
     o que ele faz — o ponto, as linhas que chegam até ele, o nome —; quando a fala passa ao GPS, ela
     vai para a esquerda e a do GPS se desenha à direita: o caminho anda com "organiza o caminho" e o
     ponto vermelho chega com "até a vaga" (as pausas da fala g29 estão a 3,30 s e 5,08 s). É a
     coreografia do vídeo das duas marcas que o usuário entregou, com as proporções dele (a do Ifes
     Ads tem 1,64 vez a largura da do GPS). Depois a do Ifes Ads sai e a do GPS cresce até o centro:
     é ela a assinatura, num gesto só, sem se desenhar de novo. */
  const KP = .9, YM = 292, X_ADS = 701, X_GPS = 1320, KA = 520 / MARCA_ADS.larg;
  const tAds = F.g29.t - .15, tVai = F.g29.t + 3.37, tGps = F.g29.t + 3.92, tCresce = M.assinatura - .1;
  const ads = marcaAds(root);
  const marca = marcaGPS(root, svg, tGps, null, { traco: 1.6, pose: t => {
    const p = ease(t, tCresce, tCresce + 1.1, E.inOutCubic);
    return { x: lerp(X_GPS, W / 2, p), y: lerp(YM, 370, p), k: lerp(KP, 2.8, p) };
  } });
  sfx(tAds + .2, 'marca'); sfx(tAds + .45, 'linha');
  /* a sigla já está na tela quando a locução a diz; o nome por extenso entra quando é dito; a frase fecha */
  const nome = say(root, ['Gestão de Processos Seletivos'], { size: 36, y: 792, cls: 'rotulo' }, F.g30.t + 1.14, null, { by: 'char', st: .02, d: .6 });
  const assinatura = say(root, ['O caminho até a sua vaga.'], { size: 65, y: 614, cls: 'sent soft' }, F.n07.t - .05, null, { by: 'word', st: .09, d: .9 });
  const casa = say(root, ['Cefor · Ifes'], { size: 28, y: 876, cls: 'rotulo' }, F.n07.t + 2.35, null, { by: 'char', st: .03, d: .7 });
  casa.tb.root.style.color = '#9fd8b2';
  sfx(F.g28.t, 'frase'); sfx(F.g29.t, 'frase', { n: 1 });
  return t => {
    p1(t); p2(t); a1(t); a2(t); marca(t); nome(t); assinatura(t); casa(t);
    ads(t, tAds, lerp(W / 2, X_ADS, ease(t, tVai, tVai + .8, E.inOutCubic)), YM - 3, KA, 1 - prog(t, M.assinatura - .7, M.assinatura - .15));
    op(a1.tb.root, lerp(1, .5, ease(t, F.g29.t + 3.62, F.g29.t + 4.22, E.outCubic)));
    op(root, Math.min(ease(t, M.fecho, M.fecho + .3, E.outCubic), 1 - prog(t, M.fim - 4.0, M.fim - .6)));
  };
});
