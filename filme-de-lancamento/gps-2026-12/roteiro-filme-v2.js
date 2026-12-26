'use strict';
/* Roteiro do FILME, versão 2 (24/12/2026): a profundidade do GPS na frente — a configuração do Edital
   inteira no primeiro ato —, o discurso de abertura como ponto de partida, menos metáfora.
   `t` é o início da fala e `d` a duração da locução em uso (tools/usar-voz.py as acerta). */
const FALAS = [
  { id: 'g01', t: 5.0, d: 3.72, txt: 'Cada seleção tem as suas regras. No GPS, todas cabem.' },
  { id: 'g02', t: 10.0, d: 5.82, txt: 'Você parte de um modelo: sorteio, análise de títulos,\ncarta e entrevista, cadastro de reserva.' },
  { id: 'g03', t: 16.7, d: 7.01, txt: 'Define os perfis, as vagas e as listas de concorrência:\nampla, pessoas com deficiência, pretos, pardos e indígenas.' },
  { id: 'g04', t: 24.7, d: 5.67, txt: 'Monta as etapas que o edital pedir, eliminatórias\nou classificatórias, com peso e nota mínima.' },
  { id: 'g05', t: 31.2, d: 2.25, txt: 'Pontua por barema, item a item.' },
  { id: 'g06', t: 34.3, d: 1.34, txt: 'Prevê entrevistas.' },
  { id: 'g07', t: 36.9, d: 4.24, txt: 'E a banca de heteroidentificação,\nsó para quem concorre pela reserva.' },
  { id: 'g08', t: 42.3, d: 5.28, txt: 'Escolhe como classificar: critérios de desempate,\nregra de corte, cadastro de reserva.' },
  { id: 'g09', t: 48.5, d: 3.88, txt: 'Ou sorteio público, pela Loteria Federal,\nque qualquer pessoa confere.' },
  { id: 'g10', t: 53.9, d: 2.15, txt: 'E testa tudo antes de publicar.' },
  { id: 'g11', t: 60.2, d: 3.51, txt: 'Então o GPS escreve o edital, em linguagem simples.' },
  { id: 'g12', t: 69.0, d: 1.83, txt: 'Publicado, não se reescreve.' },
  { id: 'g13', t: 73.6, d: 2.4, txt: 'As inscrições chegam com os documentos.' },
  { id: 'g14', t: 78.4, d: 2.56, txt: 'A comissão avalia com o documento ao lado.' },
  { id: 'g15', t: 84.2, d: 1.38, txt: 'O sistema calcula.' },
  { id: 'g16', t: 85.9, d: 1.72, txt: 'Quem decide é a comissão.' },
  { id: 'g17', t: 90.0, d: 3.32, txt: 'As entrevistas ganham dia, hora e sala para cada pessoa.' },
  { id: 'g18', t: 96.0, d: 4.11, txt: 'A banca de heteroidentificação\nregistra pareceres independentes.' },
  { id: 'g19', t: 101.8, d: 1.93, txt: 'A classificação sai por lista.' },
  { id: 'g20', t: 104.9, d: 2.26, txt: 'O resultado, como documento oficial.' },
  { id: 'g21', t: 109.6, d: 3.53, txt: 'O recurso tem prazo, análise e decisão registrados.' },
  { id: 'g22', t: 114.8, d: 3.66, txt: 'E a convocação acompanha cada pessoa\naté a vaga ser ocupada.' },
  { id: 'g23', t: 122.0, d: 3.02, txt: 'A qualquer momento, você sabe onde a seleção está.' },
  { id: 'g24', t: 128.5, d: 2.0, txt: 'Do outro lado, quem busca a vaga.' },
  { id: 'g25', t: 132.0, d: 3.68, txt: 'Helena encontra a seleção\ne se inscreve pelo celular, sem senha.' },
  { id: 'g26', t: 141.0, d: 3.47, txt: 'Cada ato da comissão chega até ela como um próximo passo.' },
  { id: 'g27', t: 153.4, d: 1.55, txt: 'Até o último: a vaga.' },
  { id: 'g28', t: 159.2, d: 3.21, txt: 'Menos barreiras entre as pessoas e a educação pública.' },
  { id: 'g29', t: 164.8, d: 5.73, txt: 'O Ifes Ads aproxima as pessoas das oportunidades.\nO GPS organiza o caminho até a vaga.' },
  { id: 'g30', t: 172.3, d: 2.74, txt: 'GPS. Gestão de Processos Seletivos.' },
];
const DURACAO = 182;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
