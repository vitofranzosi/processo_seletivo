'use strict';
/* Roteiro do FILME, versão 5 (24/12/2026): a seleção contada na ordem em que acontece, com três
   trocas de lado. A equipe configura e publica; quem busca a vaga descobre, entende e se inscreve; a
   comissão conduz, e cada ato diz quanto custa ("dois cliques"); a candidata acompanha até a vaga.
   As falas `n..` são novas; g02, g19, g20, g22 e c07 foram reescritas; as demais são as da versão 4
   (roteiro-filme-v4.js), em outra ordem.
   `t` é o início da fala e `d` a duração da locução em uso (tools/usar-voz.py as acerta). */
const FALAS = [
  { id: 'g01', t: 6.4, d: 3.72, txt: 'Cada seleção tem as suas regras. No GPS, todas cabem.' },
  { id: 'g02', t: 11.4, d: 4.04, txt: 'Você não começa do zero: parte de um modelo\nou de um edital anterior.' },
  { id: 'g03', t: 17.0, d: 7.01, txt: 'Define os perfis, as vagas e as listas de concorrência:\nampla, pessoas com deficiência, pretos, pardos e indígenas.' },
  { id: 'g04', t: 25.0, d: 5.67, txt: 'Monta as etapas que o edital pedir, eliminatórias\nou classificatórias, com peso e nota mínima.' },
  { id: 'g05', t: 31.5, d: 2.25, txt: 'Pontua por barema, item a item.' },
  { id: 'g06', t: 34.6, d: 1.34, txt: 'Prevê entrevistas.' },
  { id: 'g07', t: 37.2, d: 4.24, txt: 'E a banca de heteroidentificação,\nsó para quem concorre pela reserva.' },
  { id: 'g08', t: 42.6, d: 5.28, txt: 'Escolhe como classificar: critérios de desempate,\nregra de corte, cadastro de reserva.' },
  { id: 'g09', t: 48.8, d: 3.88, txt: 'Ou sorteio público, pela Loteria Federal,\nque qualquer pessoa confere.' },
  { id: 'g10', t: 54.2, d: 2.15, txt: 'E testa tudo antes de publicar.' },
  { id: 'n01', t: 59.2, d: 3.15, txt: 'E o GPS confere as regras e aponta o que não fecha.' },
  { id: 'g11', t: 63.3, d: 3.51, txt: 'Então o GPS escreve o edital, em linguagem simples.' },
  { id: 'g12', t: 69.6, d: 2.08, txt: 'Publicado, o edital não se altera.' },
  { id: 'r01', t: 73.7, d: 3.48, txt: 'Qualquer mudança é uma retificação, pública e registrada.' },
  { id: 'r02', t: 78.6, d: 3.88, txt: 'É o que dá segurança, transparência\ne credibilidade ao certame.' },
  { id: 'g24', t: 83.7, d: 2.0, txt: 'Do outro lado, quem busca a vaga.' },
  { id: 'c01', t: 86.4, d: 4.68, txt: 'Para quem se candidata, o GPS foi pensado\npara ser simples, rápido e claro.' },
  { id: 'n02', t: 92.1, d: 2.92, txt: 'As seleções abertas ficam numa página pública.' },
  { id: 'c03', t: 95.7, d: 3.32, txt: 'Vagas, requisitos, documentos e prazos ficam à vista.' },
  { id: 'c04', t: 100.1, d: 2.53, txt: 'O edital já vem em linguagem simples.' },
  { id: 'c05', t: 103.5, d: 8.42, txt: 'E, se ainda restar dúvida, o assistente de inteligência artificial\najuda a esclarecer, com base no próprio edital,\ne mostra de onde tirou a resposta.' },
  { id: 'c06', t: 112.5, d: 4.05, txt: 'Ele roda na infraestrutura de inteligência artificial\ndo próprio Ifes.' },
  { id: 'c02', t: 117.7, d: 3.82, txt: 'A inscrição leva minutos, sem senha,\nno computador ou no celular.' },
  { id: 'n03', t: 124.5, d: 2.08, txt: 'Do outro lado, a comissão recebe.' },
  { id: 'n04', t: 127.2, d: 3.83, txt: 'A configuração se faz uma vez.\nDepois, é conferir e confirmar.' },
  { id: 'g13', t: 132.0, d: 2.4, txt: 'As inscrições chegam com os documentos.' },
  { id: 'g14', t: 136.3, d: 2.56, txt: 'A comissão avalia com o documento ao lado.' },
  { id: 'g15', t: 141.9, d: 1.38, txt: 'O sistema calcula.' },
  { id: 'g16', t: 143.6, d: 1.72, txt: 'Quem decide é a comissão.' },
  { id: 'g17', t: 146.9, d: 3.32, txt: 'As entrevistas ganham dia, hora e sala para cada pessoa.' },
  { id: 'g18', t: 152.9, d: 4.11, txt: 'A banca de heteroidentificação\nregistra pareceres independentes.' },
  { id: 'g19', t: 158.3, d: 3.68, txt: 'Classificar leva dois cliques:\na comissão confere e confirma.' },
  { id: 'g20', t: 164.3, d: 3.67, txt: 'O resultado sai como documento oficial.\nPublicou, está no ar.' },
  { id: 'g21', t: 169.1, d: 3.53, txt: 'O recurso tem prazo, análise e decisão registrados.' },
  { id: 'g22', t: 173.9, d: 5.0, txt: 'Convocar os titulares leva dois cliques, e o sistema\nmostra quem é o próximo da fila.' },
  { id: 'g23', t: 180.3, d: 3.02, txt: 'A qualquer momento, você sabe onde a seleção está.' },
  { id: 'n05', t: 185.3, d: 3.06, txt: 'Do outro lado, Helena vê cada resultado publicado.' },
  { id: 'c07', t: 191.6, d: 5.64, txt: 'Cada ato da comissão chega até ela como um próximo passo.\nE ela sabe se precisa fazer algo.' },
  { id: 'g27', t: 201.6, d: 1.55, txt: 'Até o último: a vaga.' },
  { id: 'g28', t: 206.0, d: 3.21, txt: 'Menos barreiras entre as pessoas e a educação pública.' },
  { id: 'g29', t: 210.8, d: 5.73, txt: 'O Ifes Ads aproxima as pessoas das oportunidades.\nO GPS organiza o caminho até a vaga.' },
  { id: 'g30', t: 219.0, d: 2.74, txt: 'GPS. Gestão de Processos Seletivos.' },
];
const DURACAO = 227.4;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
