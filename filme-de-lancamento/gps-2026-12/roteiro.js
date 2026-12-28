'use strict';
/* Roteiro da DEMONSTRAÇÃO (trecho 0:00–0:29 do filme): falas, tempos e legendas saem daqui.
   `t` é o início da fala e `d` a duração medida da locução-guia (roteiro/locucao-demo.json).
   A legenda de cada fala fica no ar de t até t + d + 0,35 s. */
const FALAS = [
  { id: 'n1', t: 1.6, d: 1.78, txt: 'Toda seleção é um caminho.' },
  { id: 'n2', t: 4.4, d: 3.76, txt: 'De um lado, quem conduz: a unidade, a comissão.' },
  { id: 'n3', t: 8.9, d: 2.11, txt: 'Do outro, quem busca uma vaga.' },
  { id: 'n4', t: 12.2, d: 4.04, txt: 'O GPS acompanha os dois, do primeiro ao último passo.' },
  { id: 'n5', t: 18.0, d: 2.26, txt: 'O caminho começa antes do edital.' },
  { id: 'n6', t: 21.0, d: 5.97, txt: 'A equipe parte de um modelo, e define os perfis,\nas vagas, as etapas e o cronograma.' },
];
const DURACAO = 29;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
