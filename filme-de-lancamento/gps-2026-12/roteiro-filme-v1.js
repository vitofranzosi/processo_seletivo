'use strict';
/* Roteiro do FILME (3:00, direção B). Falas, tempos e legendas saem daqui.
   `t` é o início da fala e `d` a duração medida da locução-guia (roteiro/locucao-filme.json).
   Trocar a voz: regrave out/voz-f/<id>.wav, atualize `d` (tools/medir-voz.py) e ajuste `t` se preciso. */
const FALAS = [
  { id: 'f01', t: 1.0, d: 1.71, txt: 'Toda seleção é um caminho.' },
  { id: 'f02', t: 4.5, d: 1.19, txt: 'Para quem conduz.' },
  { id: 'f03', t: 6.0, d: 1.64, txt: 'E para quem busca uma vaga.' },
  { id: 'f04', t: 14.4, d: 1.85, txt: 'Tudo começa com um edital.' },
  { id: 'f05', t: 16.8, d: 2.03, txt: 'E o edital começa de um modelo.' },
  { id: 'f06', t: 20.6, d: 1.56, txt: 'Você define as regras.' },
  { id: 'f07', t: 27.0, d: 2.09, txt: 'O GPS escreve o documento.' },
  { id: 'f08', t: 38.4, d: 1.83, txt: 'Publicado, não se reescreve.' },
  { id: 'f09', t: 47.2, d: 3.09, txt: 'As inscrições chegam, cada uma com seus documentos.' },
  { id: 'f10', t: 54.5, d: 3.47, txt: 'A comissão avalia com o documento ao lado, item a item.' },
  { id: 'f11', t: 60.0, d: 1.38, txt: 'O sistema calcula.' },
  { id: 'f12', t: 61.8, d: 1.72, txt: 'Quem decide é a comissão.' },
  { id: 'f13', t: 68.9, d: 2.55, txt: 'O resultado sai como documento oficial.' },
  { id: 'f14', t: 74.8, d: 1.9, txt: 'O recurso tem lugar e prazo.' },
  { id: 'f15', t: 81.2, d: 1.73, txt: 'E convocar é um gesto só.' },
  { id: 'f16', t: 91.4, d: 3.02, txt: 'A qualquer momento, você sabe onde a seleção está.' },
  { id: 'f17', t: 100.4, d: 1.59, txt: 'Agora, o mesmo caminho.' },
  { id: 'f18', t: 102.5, d: 1.04, txt: 'Do outro lado.' },
  { id: 'f19', t: 105.0, d: 1.74, txt: 'Helena encontra a seleção.' },
  { id: 'f20', t: 108.8, d: 1.18, txt: 'Entra sem senha.' },
  { id: 'f21', t: 112.0, d: 1.67, txt: 'E se inscreve pelo celular.' },
  { id: 'f22', t: 118.6, d: 2.49, txt: 'Dali em diante, não precisa procurar:' },
  { id: 'f23', t: 121.9, d: 2.34, txt: 'cada ato chega como um próximo passo.' },
  { id: 'f24', t: 139.6, d: 1.55, txt: 'Até o último: a vaga.' },
  { id: 'f25', t: 149.0, d: 1.85, txt: 'Dois percursos. Um só caminho.' },
  { id: 'f26', t: 156.7, d: 2.74, txt: 'GPS. Gestão de Processos Seletivos.' },
  { id: 'f27', t: 161.2, d: 3.23, txt: 'Do edital ao resultado,\na seleção inteira num só lugar.' },
];
const DURACAO = 180;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
