'use strict';
/* Roteiro do FILME, versão 3 (24/12/2026). Sobre a versão 2, a pedido do usuário: a imutabilidade
   dita por inteiro (publicado não se altera; toda mudança é retificação; segurança, transparência,
   credibilidade), a tese do lado do candidato (simples, rápido, claro; computador e celular; sabe o
   próximo passo e se precisa agir) e o assistente de IA.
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
  { id: 'g12', t: 66.5, d: 2.08, txt: 'Publicado, o edital não se altera.' },
  { id: 'r01', t: 70.6, d: 3.48, txt: 'Qualquer mudança é uma retificação, pública e registrada.' },
  { id: 'r02', t: 75.5, d: 3.88, txt: 'É o que dá segurança, transparência\ne credibilidade ao certame.' },
  { id: 'g13', t: 81.0, d: 2.4, txt: 'As inscrições chegam com os documentos.' },
  { id: 'g14', t: 85.8, d: 2.56, txt: 'A comissão avalia com o documento ao lado.' },
  { id: 'g15', t: 91.6, d: 1.38, txt: 'O sistema calcula.' },
  { id: 'g16', t: 93.3, d: 1.72, txt: 'Quem decide é a comissão.' },
  { id: 'g17', t: 97.4, d: 3.32, txt: 'As entrevistas ganham dia, hora e sala para cada pessoa.' },
  { id: 'g18', t: 103.4, d: 4.11, txt: 'A banca de heteroidentificação\nregistra pareceres independentes.' },
  { id: 'g19', t: 109.2, d: 1.93, txt: 'A classificação sai por lista.' },
  { id: 'g20', t: 112.3, d: 2.26, txt: 'O resultado, como documento oficial.' },
  { id: 'g21', t: 117.0, d: 3.53, txt: 'O recurso tem prazo, análise e decisão registrados.' },
  { id: 'g22', t: 122.2, d: 3.66, txt: 'E a convocação acompanha cada pessoa\naté a vaga ser ocupada.' },
  { id: 'g23', t: 129.4, d: 3.02, txt: 'A qualquer momento, você sabe onde a seleção está.' },
  { id: 'g24', t: 135.9, d: 2.0, txt: 'Do outro lado, quem busca a vaga.' },
  { id: 'c01', t: 139.0, d: 4.68, txt: 'Para quem se candidata, o GPS foi pensado\npara ser simples, rápido e claro.' },
  { id: 'c02', t: 144.9, d: 3.82, txt: 'A inscrição leva minutos, sem senha,\nno computador ou no celular.' },
  { id: 'c03', t: 149.3, d: 3.32, txt: 'Vagas, requisitos, documentos e prazos ficam à vista.' },
  { id: 'c04', t: 153.8, d: 2.53, txt: 'O edital já vem em linguagem simples.' },
  { id: 'c05', t: 157.2, d: 8.42, txt: 'E, se ainda restar dúvida, o assistente de inteligência artificial\najuda a esclarecer, com base no próprio edital,\ne mostra de onde tirou a resposta.' },
  { id: 'c06', t: 166.2, d: 4.05, txt: 'Ele roda na infraestrutura de inteligência artificial\ndo próprio Ifes.' },
  { id: 'c07', t: 171.6, d: 6.31, txt: 'Depois, cada ato da comissão chega até Helena como um próximo passo.\nE ela sabe se precisa fazer algo.' },
  { id: 'g27', t: 181.5, d: 1.55, txt: 'Até o último: a vaga.' },
  { id: 'g28', t: 186.4, d: 3.21, txt: 'Menos barreiras entre as pessoas e a educação pública.' },
  { id: 'g29', t: 192.0, d: 5.73, txt: 'O Ifes Ads aproxima as pessoas das oportunidades.\nO GPS organiza o caminho até a vaga.' },
  { id: 'g30', t: 199.5, d: 2.74, txt: 'GPS. Gestão de Processos Seletivos.' },
];
const DURACAO = 209.2;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
