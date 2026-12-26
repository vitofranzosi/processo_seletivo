'use strict';
/* AMOSTRA das novas passagens entre a comissão e quem se candidata (25/12/2026). Não é o filme: são
   as três trocas de lado, uma depois da outra, para escolher a direção antes de refazer o filme
   inteiro. As falas são as propostas para o lugar de "Do outro lado, …"; `c01` é a da versão 8.
   `t` é o início da fala e `d` a duração medida na voz (out/voz-r9/pf_dora/n). */
const FALAS = [
  { id: 'g24', t: 0.4, d: 2.34, txt: 'E o edital chega a quem busca a vaga.' },
  { id: 'c01', t: 3.7, d: 3.96, txt: 'Para quem se candidata, o caminho precisa ser\nsimples, rápido e claro.' },
  { id: 'n03', t: 9.4, d: 2.13, txt: 'A inscrição enviada chega à comissão.' },
  { id: 'n05', t: 14.3, d: 2.49, txt: 'Quem se candidata acompanha cada passo.' },
];
const DURACAO = 20.9;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
