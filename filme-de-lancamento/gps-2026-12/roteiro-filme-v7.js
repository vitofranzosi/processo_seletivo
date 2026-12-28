'use strict';
/* Roteiro do FILME, versão 7 (25/12/2026): a ordem e as telas são as da versão 5; a narração é a da
   versão 6 com seis falas novas ou reescritas, para dizer com clareza dois atributos que o filme já
   mostrava. Flexibilidade: "Diferentes públicos. Diferentes critérios. Diferentes formas de seleção."
   (n08), antes de "você não começa do zero" (g02). Eficiência operacional: o que o GPS faz sozinho
   (g13, g17, g20, g23) e a conclusão do bloco, "O GPS simplifica a operação. A comissão mantém o
   controle." (n09). As demais são as da versão 6 (roteiro-filme-v6.js).
   `t` é o início da fala e `d` a duração da locução em uso (tools/usar-voz.py as acerta). */
const FALAS = [
  { id: 'n06', t: 6.4, d: 2.42, txt: 'Uma vaga pode mudar uma trajetória.' },
  { id: 'g01', t: 10.2, d: 3.85, txt: 'E cada seleção tem as suas regras. No GPS, todas cabem.' },
  { id: 'n08', t: 15.3, d: 5.68, txt: 'Diferentes públicos. Diferentes critérios.\nDiferentes formas de seleção.' },
  { id: 'g02', t: 21.4, d: 4.2, txt: 'E você não começa do zero: parte de um modelo\nou de um edital anterior.' },
  { id: 'g03', t: 26.7, d: 7.01, txt: 'Define os perfis, as vagas e as listas de concorrência:\nampla, pessoas com deficiência, pretos, pardos e indígenas.' },
  { id: 'g04', t: 34.7, d: 5.67, txt: 'Monta as etapas que o edital pedir, eliminatórias\nou classificatórias, com peso e nota mínima.' },
  { id: 'g05', t: 41.2, d: 2.25, txt: 'Pontua por barema, item a item.' },
  { id: 'g06', t: 44.3, d: 1.34, txt: 'Prevê entrevistas.' },
  { id: 'g07', t: 46.9, d: 4.24, txt: 'E a banca de heteroidentificação,\nsó para quem concorre pela reserva.' },
  { id: 'g08', t: 52.3, d: 5.28, txt: 'Escolhe como classificar: critérios de desempate,\nregra de corte, cadastro de reserva.' },
  { id: 'g09', t: 58.5, d: 3.88, txt: 'Ou sorteio público, pela Loteria Federal,\nque qualquer pessoa confere.' },
  { id: 'g10', t: 63.9, d: 2.15, txt: 'E testa tudo antes de publicar.' },
  { id: 'n01', t: 68.9, d: 3.15, txt: 'E o GPS confere as regras e aponta o que não fecha.' },
  { id: 'g11', t: 73.0, d: 3.51, txt: 'Então o GPS escreve o edital, em linguagem simples.' },
  { id: 'g12', t: 79.3, d: 2.08, txt: 'Publicado, o edital não se altera.' },
  { id: 'r01', t: 83.4, d: 3.48, txt: 'Qualquer mudança é uma retificação, pública e registrada.' },
  { id: 'r02', t: 88.3, d: 5.54, txt: 'É o que dá segurança, transparência e credibilidade,\npara quem organiza e para quem concorre.' },
  { id: 'g24', t: 95.1, d: 2.0, txt: 'Do outro lado, quem busca a vaga.' },
  { id: 'c01', t: 97.8, d: 3.96, txt: 'Para quem se candidata, o caminho precisa ser\nsimples, rápido e claro.' },
  { id: 'n02', t: 102.8, d: 2.92, txt: 'As seleções abertas ficam numa página pública.' },
  { id: 'c03', t: 106.4, d: 3.32, txt: 'Vagas, requisitos, documentos e prazos ficam à vista.' },
  { id: 'c04', t: 110.8, d: 2.47, txt: 'Um edital feito para ser compreendido.' },
  { id: 'c05', t: 114.2, d: 8.42, txt: 'E, se ainda restar dúvida, o assistente de inteligência artificial\najuda a esclarecer, com base no próprio edital,\ne mostra de onde tirou a resposta.' },
  { id: 'c06', t: 123.2, d: 4.05, txt: 'Ele roda na infraestrutura de inteligência artificial\ndo próprio Ifes.' },
  { id: 'c02', t: 128.4, d: 3.82, txt: 'A inscrição leva minutos, sem senha,\nno computador ou no celular.' },
  { id: 'n03', t: 135.2, d: 2.08, txt: 'Do outro lado, a comissão recebe.' },
  { id: 'n04', t: 137.9, d: 3.83, txt: 'A configuração se faz uma vez.\nDepois, é conferir e confirmar.' },
  { id: 'g13', t: 142.7, d: 6.09, txt: 'As inscrições abrem e fecham automaticamente,\nnos prazos do edital, e já chegam com os documentos.' },
  { id: 'g14', t: 149.9, d: 2.56, txt: 'A comissão avalia com o documento ao lado.' },
  { id: 'g15', t: 155.5, d: 1.38, txt: 'O sistema calcula.' },
  { id: 'g16', t: 157.2, d: 1.72, txt: 'Quem decide é a comissão.' },
  { id: 'g17', t: 160.5, d: 4.37, txt: 'O GPS distribui as entrevistas:\ndia, hora e sala para cada pessoa.' },
  { id: 'g18', t: 166.5, d: 4.11, txt: 'A banca de heteroidentificação\nregistra pareceres independentes.' },
  { id: 'g19', t: 171.9, d: 3.68, txt: 'Classificar leva dois cliques:\na comissão confere e confirma.' },
  { id: 'g20', t: 177.9, d: 3.42, txt: 'O GPS gera o documento oficial.\nPublicou, está no ar.' },
  { id: 'g21', t: 182.7, d: 3.53, txt: 'O recurso tem prazo, análise e decisão registrados.' },
  { id: 'g22', t: 187.5, d: 5.0, txt: 'Convocar os titulares leva dois cliques, e o sistema\nmostra quem é o próximo da fila.' },
  { id: 'g23', t: 193.9, d: 4.41, txt: 'A qualquer momento, o GPS mostra onde a seleção está\ne o que fazer agora.' },
  { id: 'n09', t: 199.0, d: 4.0, txt: 'O GPS simplifica a operação.\nA comissão mantém o controle.' },
  { id: 'n05', t: 204.5, d: 2.68, txt: 'Do outro lado, Helena acompanha cada passo.' },
  { id: 'c07', t: 210.8, d: 4.71, txt: 'A cada publicação, ela sabe o que aconteceu,\no que vem a seguir e se precisa agir.' },
  { id: 'g27', t: 220.8, d: 2.49, txt: 'Até a notícia que ela esperava: a vaga.' },
  { id: 'g28', t: 227.1, d: 4.0, txt: 'O acesso à educação pública começa\nmuito antes da sala de aula.' },
  { id: 'g29', t: 232.7, d: 5.73, txt: 'O Ifes Ads aproxima as pessoas das oportunidades.\nO GPS organiza o caminho até a vaga.' },
  { id: 'g30', t: 241.1, d: 2.74, txt: 'GPS. Gestão de Processos Seletivos.' },
  { id: 'n07', t: 244.6, d: 1.74, txt: 'O caminho até a sua vaga.' },
];
const DURACAO = 251.1;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
