'use strict';
/* PROVA — "o quadro é o componente" (25/12/2026).

   Na versão 8 a câmera era um retângulo de largura arbitrária sobre a página: aproximar para a letra
   crescer cortava campos, botões e linhas de ajuda na borda direita. A regra proposta:

     1 · a borda do quadro cai na borda de um componente (o fieldset, a seção, o cartão) ou no branco
         da página, nunca no meio de um campo;
     2 · a tela de gestão entra na largura inteira da área de trabalho, numa janela sob o rótulo: o
         rótulo não cobre a interface;
     3 · para ver de perto, recorta-se o componente inteiro, pela caixa que o inventário dá, e não um
         pedaço da linha;
     4 · a câmera fica parada; só anda quando acompanha uma leitura.

   Cada cena aqui é um quadro parado de 2 s. */
const JANELA = [48, 132, 1824, 968], VERDE_RGB = [22, 163, 74];
window.FUNDO = (t, g) => {
  g.fillStyle = '#040806'; g.fillRect(0, 0, W, H);
  const rg = g.createRadialGradient(W / 2, H * .56, 0, W / 2, H * .56, W * .62);
  rg.addColorStop(0, 'rgba(21,128,61,.2)'); rg.addColorStop(1, 'rgba(21,128,61,0)'); g.fillStyle = rg; g.fillRect(0, 0, W, H);
};
/* a área de trabalho da gestão vai de x = 262 a 1428: é a largura que mostra todo campo inteiro */
const AREA = [262, 1166];
const ET = 'rascunho_c_etapas';
addScene('e1', 0, 2, root => {
  const T = tela(root, ET, JANELA); T.el.classList.add('janela'); div('rotulo-de-capacidade', root, '<i></i>Etapas sob medida');
  return () => T.ver([AREA[0], 396, AREA[1]]);
});
addScene('e2', 2, 4, root => {
  const como = achar(ET, 'fieldset', /^Como esta Etapa é concluída/, 1), car = achar(ET, 'fieldset', /^Caráter/, 1), peso = achar(ET, 'label', /^Peso/, 1), nota = achar(ET, 'label', /^Nota mínima/, 0);
  const caixa = [como[0], como[1], car[0] + car[2] - como[0], como[3]];   // a altura é a do grupo da esquerda: logo abaixo começa outro
  const s = SHOTS[ET], rec = [caixa[0] - 12, caixa[1] - 10, caixa[2] + 24, caixa[3] + 18], esc = Math.min(1728 / rec[2], 720 / rec[3]), w = rec[2] * esc, h = rec[3] * esc;
  const c = div('recorte-de-tela', root), f = div('face', c);
  Object.assign(c.style, { width: w + 'px', height: h + 'px', transform: `translate(${r2((W - w) / 2)}px,${r2(170 + (760 - h) / 2)}px)` });
  Object.assign(f.style, { backgroundImage: `url("${s.src}")`, backgroundSize: `${s.w * esc}px ${s.h * esc}px`, backgroundPosition: `${-rec[0] * esc}px ${-rec[1] * esc}px` });
  for (const r of [[car[0] + 4, car[1] + 4, car[2] - 8, 96], [peso[0], peso[1], 290, 64], [nota[0], nota[1], 164, 64]]) { const m = div('marca-ia', c); Object.assign(m.style, { left: ((r[0] - rec[0]) * esc - 6) + 'px', top: ((r[1] - rec[1]) * esc - 6) + 'px', width: (r[2] * esc + 12) + 'px', height: (r[3] * esc + 12) + 'px', boxShadow: `0 0 0 4px rgb(${VERDE_RGB}), 0 0 28px 5px rgba(${VERDE_RGB},.38)` }); }
  div('rotulo-de-capacidade', root, '<i></i>Etapas sob medida');
  return () => {};
});
addScene('e3', 4, 6, root => {
  const crit = achar(ET, 'fieldset', /^CRITÉRIO DO BAREMA 1 DE 4/), rec = [crit[0] - 10, crit[1] - 14, crit[2] + 20, crit[3] + 8], s = SHOTS[ET];   // até antes dos botões do critério seguinte
  const esc = Math.min(1728 / rec[2], 720 / rec[3]), w = rec[2] * esc, h = rec[3] * esc;
  const c = div('recorte-de-tela', root), f = div('face', c);
  Object.assign(c.style, { width: w + 'px', height: h + 'px', transform: `translate(${r2((W - w) / 2)}px,${r2(170 + (760 - h) / 2)}px)` });
  Object.assign(f.style, { backgroundImage: `url("${s.src}")`, backgroundSize: `${s.w * esc}px ${s.h * esc}px`, backgroundPosition: `${-rec[0] * esc}px ${-rec[1] * esc}px` });
  const nome = achar(ET, 'span', /^Titulação na área da Educação$/), cat = achar(ET, 'span', /^CRITÉRIO DO BAREMA 1 DE 4$/), pts = achar(ET, 'input', /^30$/, 0);
  for (const r of [[cat[0] - 4, nome[1] - 4, nome[0] + nome[2] - cat[0] + 8, nome[3] + 8], pts]) { const m = div('marca-ia', c); Object.assign(m.style, { left: ((r[0] - rec[0]) * esc - 6) + 'px', top: ((r[1] - rec[1]) * esc - 6) + 'px', width: (r[2] * esc + 12) + 'px', height: (r[3] * esc + 12) + 'px', boxShadow: `0 0 0 4px rgb(${VERDE_RGB}), 0 0 28px 5px rgba(${VERDE_RGB},.38)` }); }
  div('rotulo-de-capacidade', root, '<i></i>Barema, item a item');
  return () => {};
});
addScene('e4', 6, 8, root => {
  const C = 'f3_marco_conferir', T = tela(root, C, JANELA); T.el.classList.add('janela'); div('rotulo-de-capacidade', root, '<i></i>Classificar · 2 cliques');
  const m = T.marca(achar(C, 'button', /^Classificar 3 listas/), 7, VERDE_RGB);
  return () => { T.ver([AREA[0], 56, AREA[1]]); m(1); };
});
