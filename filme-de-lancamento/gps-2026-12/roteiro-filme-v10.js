'use strict';
/* Roteiro do FILME, versão 10 (25/12/2026). Sobre a versão 9 (roteiro-filme-v9.js), a pedido de quem a
   viu: a tese deixa de dizer "todas cabem" e passa a nomear os tipos de seleção que os modelos do GPS
   cobrem (g01, n08, n10: uma gravação só, cortada na pausa, em duas legendas); o assistente roda na
   infraestrutura "do Cefor, no próprio Ifes" (c06); a inscrição deixa de dizer "sem senha" (c02); a
   mesa diz que cada documento está a um clique (g14); entram os relatórios (g25); e a fala do trecho
   final se divide em duas, cada uma sobre a sua imagem (c07, c08). As outras 40 são as da versão 9.
   `t` é o início da fala e `d` a duração da locução em uso (tools/usar-voz.py as acerta). */
const FALAS = [
  { id: 'n06', t: 6.4, d: 2.42, txt: 'Uma vaga pode mudar uma trajetória.' },
  { id: 'g01', t: 10.2, d: 2.25, txt: 'E cada seleção tem as suas regras.' },
  { id: 'n08', t: 13.2, d: 5.98, txt: 'No GPS cabem seleções muito diferentes: de estudantes,\npara cursos FIC e especializações;' },
  { id: 'n10', t: 19.18, d: 4.44, txt: 'de vagas remanescentes; de tutores;\nde bolsistas de pesquisa e extensão.' },
  { id: 'g02', t: 24.2, d: 4.2, txt: 'E você não começa do zero: parte de um modelo\nou de um edital anterior.' },
  { id: 'g03', t: 29.5, d: 7.01, txt: 'Define os perfis, as vagas e as listas de concorrência:\nampla, pessoas com deficiência, pretos, pardos e indígenas.' },
  { id: 'g04', t: 37.5, d: 5.67, txt: 'Monta as etapas que o edital pedir, eliminatórias\nou classificatórias, com peso e nota mínima.' },
  { id: 'g05', t: 44, d: 2.25, txt: 'Pontua por barema, item a item.' },
  { id: 'g06', t: 47.1, d: 1.34, txt: 'Prevê entrevistas.' },
  { id: 'g07', t: 49.7, d: 4.24, txt: 'E a banca de heteroidentificação,\nsó para quem concorre pela reserva.' },
  { id: 'g08', t: 55.1, d: 5.28, txt: 'Escolhe como classificar: critérios de desempate,\nregra de corte, cadastro de reserva.' },
  { id: 'g09', t: 61.3, d: 3.88, txt: 'Ou sorteio público, pela Loteria Federal,\nque qualquer pessoa confere.' },
  { id: 'g10', t: 66.7, d: 2.15, txt: 'E testa tudo antes de publicar.' },
  { id: 'n01', t: 71.3, d: 3.15, txt: 'E o GPS confere as regras e aponta o que não fecha.' },
  { id: 'g11', t: 75.4, d: 3.51, txt: 'Então o GPS escreve o edital, em linguagem simples.' },
  { id: 'g12', t: 81.7, d: 2.08, txt: 'Publicado, o edital não se altera.' },
  { id: 'r01', t: 85.8, d: 3.48, txt: 'Qualquer mudança é uma retificação, pública e registrada.' },
  { id: 'r02', t: 90.7, d: 5.54, txt: 'É o que dá segurança, transparência e credibilidade,\npara quem organiza e para quem concorre.' },
  { id: 'g24', t: 97.4, d: 2.34, txt: 'E o edital chega a quem busca a vaga.' },
  { id: 'c01', t: 100.2, d: 3.96, txt: 'Para quem se candidata, o caminho precisa ser\nsimples, rápido e claro.' },
  { id: 'n02', t: 105.2, d: 2.92, txt: 'As seleções abertas ficam numa página pública.' },
  { id: 'c03', t: 108.8, d: 3.32, txt: 'Vagas, requisitos, documentos e prazos ficam à vista.' },
  { id: 'c04', t: 113.2, d: 2.47, txt: 'Um edital feito para ser compreendido.' },
  { id: 'c05', t: 116.6, d: 5.28, txt: 'Se restar dúvida, o assistente de IA responde\ncom base no próprio edital e mostra a fonte.' },
  { id: 'c06', t: 122.5, d: 4.6, txt: 'Ele roda na infraestrutura de inteligência artificial\ndo Cefor, no próprio Ifes.' },
  { id: 'c02', t: 128.25, d: 3.5, txt: 'A inscrição leva poucos minutos,\nno computador ou no celular.' },
  { id: 'n03', t: 134.15, d: 2.13, txt: 'A inscrição enviada chega à comissão.' },
  { id: 'n04', t: 137.55, d: 3.83, txt: 'A configuração se faz uma vez.\nDepois, é conferir e confirmar.' },
  { id: 'g13', t: 142.35, d: 6.09, txt: 'As inscrições abrem e fecham automaticamente,\nnos prazos do edital, e já chegam com os documentos.' },
  { id: 'g14', t: 149.55, d: 3.11, txt: 'Na avaliação, cada documento enviado está a um clique.' },
  { id: 'g15', t: 155.95, d: 1.38, txt: 'O sistema calcula.' },
  { id: 'g16', t: 157.75, d: 1.72, txt: 'Quem decide é a comissão.' },
  { id: 'g17', t: 160.95, d: 4.37, txt: 'O GPS distribui as entrevistas:\ndia, hora e sala para cada pessoa.' },
  { id: 'g18', t: 166.95, d: 4.11, txt: 'A banca de heteroidentificação\nregistra pareceres independentes.' },
  { id: 'g19', t: 172.35, d: 3.68, txt: 'Classificar leva dois cliques:\na comissão confere e confirma.' },
  { id: 'g20', t: 178.95, d: 3.42, txt: 'O GPS gera o documento oficial.\nPublicou, está no ar.' },
  { id: 'g21', t: 183.75, d: 3.53, txt: 'O recurso tem prazo, análise e decisão registrados.' },
  { id: 'g22', t: 188.55, d: 5.0, txt: 'Convocar os titulares leva dois cliques, e o sistema\nmostra quem é o próximo da fila.' },
  { id: 'g23', t: 194.95, d: 4.41, txt: 'A qualquer momento, o GPS mostra onde a seleção está\ne o que fazer agora.' },
  { id: 'g25', t: 199.9, d: 4.71, txt: 'E reúne tudo em relatórios: de cada edital\ne de todas as seleções da unidade.' },
  { id: 'n09', t: 205.35, d: 4.0, txt: 'O GPS simplifica a operação.\nA comissão mantém o controle.' },
  { id: 'n05', t: 210.85, d: 2.49, txt: 'Quem se candidata acompanha cada passo.' },
  { id: 'c07', t: 216.75, d: 3.45, txt: 'A cada publicação, sabe o que aconteceu\ne o que vem a seguir.' },
  { id: 'c08', t: 222.65, d: 2.26, txt: 'Se precisa agir, a tela diz o quê.' },
  { id: 'g27', t: 226.35, d: 2.4, txt: 'Até a notícia mais esperada: a vaga.' },
  { id: 'g28', t: 232.65, d: 4.0, txt: 'O acesso à educação pública começa\nmuito antes da sala de aula.' },
  { id: 'g29', t: 238.25, d: 5.73, txt: 'O Ifes Ads aproxima as pessoas das oportunidades.\nO GPS organiza o caminho até a vaga.' },
  { id: 'g30', t: 247.95, d: 2.74, txt: 'GPS. Gestão de Processos Seletivos.' },
  { id: 'n07', t: 251.45, d: 1.74, txt: 'O caminho até a sua vaga.' },
];
const DURACAO = 257.95;
const F = Object.fromEntries(FALAS.map(f => [f.id, f]));
