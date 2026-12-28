'use strict';
/* Roteiro da DEMONSTRAÇÃO B (direção revista): três momentos do storyboard novo, encostados —
   a abertura, um momento de produto ("a comissão avalia") e a virada para quem busca a vaga.
   `t` é o início da fala e `d` a duração medida da locução-guia (roteiro/locucao-demo-b.json). */
const FALAS = [
  { id: 'b1', t: 1.0, d: 1.78, txt: 'Toda seleção é um caminho.' },
  { id: 'b2', t: 4.5, d: 1.24, txt: 'Para quem conduz.' },
  { id: 'b3', t: 6.0, d: 1.9, txt: 'E para quem busca uma vaga.' },
  { id: 'b4', t: 11.4, d: 3.87, txt: 'A comissão avalia com o documento ao lado, item a item.' },
  { id: 'b5', t: 16.9, d: 1.4, txt: 'O sistema calcula.' },
  { id: 'b6', t: 18.7, d: 1.66, txt: 'Quem decide é a comissão.' },
  { id: 'b7', t: 22.0, d: 1.73, txt: 'Agora, o mesmo caminho.' },
  { id: 'b8', t: 24.1, d: 0.96, txt: 'Do outro lado.' },
  { id: 'b9', t: 26.6, d: 3.48, txt: 'Para Helena, cada ato chega como um próximo passo.' },
];
const DURACAO = 31.6;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
