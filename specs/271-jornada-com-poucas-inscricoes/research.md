# Decisões da 271

## D-001 — O erro do estudo, e de onde vinha

O estudo de 31/12 propunha mostrar "menos de 5 jornadas concluídas" e a última perda como "a maioria". Três defeitos:

1. **Não escondia nada.** O alto do relatório já dizia "4 inscrições enviadas", "outras 66 iniciadas e não enviadas" **e**, numa frase da `190`, "1 inscrição foi cancelada pela titular". O estudo não viu a terceira.
2. **Podia ser falso.** Concluída inclui a cancelada: 4 ativas podem ser 9 concluídas.
3. **Deixava a subtração aberta.** Mostrar "70 abriram" ao lado de 66 rascunhos e 3 ativas dá 1 cancelada, com ou sem a frase.

A frase da `190` também contrariava a FR-2587 da `100`, que omite os totais não públicos do Edital pequeno. Era anterior à jornada, e só apareceu quando se cruzaram as seções.

## D-002 — Tirar da conta, em vez de esconder o número

Esconder uma célula não protege quando as outras somam. A seção do Edital pequeno passa a ser feita **só** com três coisas: quem parou antes de abrir, os rascunhos e as ativas. As duas últimas já estão no alto da página. Nada ali depende de cancelamento, e por isso não há conta que o revele.

O preço: as "jornadas iniciadas" desse Edital não incluem quem cancelou e não refez. A página o diz sempre; se só dissesse quando há alguém, o aviso seria a revelação.

## D-003 — Quem decide é o número já visível

Usar as concluídas para decidir ("há cinco ou mais, então mostro") parecia mais preciso. Revelaria: com 4 ativas à vista, a seção inteira diria "houve cancelamento", e a reduzida, "não houve". Com as ativas, a escolha não conta nada de novo. Custo aceito: o Edital com 4 ativas e 30 canceladas não diz as 30 no relatório. Elas continuam na Supervisão e na lista de inscrições.

## D-004 — Por vaga, as ativas em todo Edital

A omissão por vaga olhava só para as enviadas, e calava a vaga com mais perdas. As ativas de cada perfil são públicas; o que se acrescenta é quantas pararam, de quem nenhum documento publica o nome. Contando ativas, e não concluídas, a tabela não diz de que vaga foi um cancelamento, nem no Edital grande.

Esse número de quem parou junta quem não abriu e quem deixou em rascunho, e o relatório não dá os rascunhos do perfil pequeno: só a soma aparece.

## D-006 — O que a revisão independente achou

A primeira versão passava nos testes e falhava em três lugares, todos reproduzidos por quem revisou:

- **A cobertura contava quem cancelou.** Sem ativa nem rascunho, "a medição não alcançou inscrições suficientes" só podia falar de uma cancelada.
- **A vaga em que só houve cancelada entrava na tabela com zero**, e fazia outra linha sumir.
- **"Ninguém clicou" sumia** quando alguém tinha cancelado.

Resta um caso, aceito: depois de trinta dias a jornada fechada não diz se a pessoa cancelou. Num Edital pequeno em que faltou medir o clique de alguém, uma cancelada fechada pode encobrir essa falta. Não revela nada a quem lê; só torna o aviso de medição incompleta menos sensível.

O anexo do relatório dizia que o GPS não registra cancelamento nem desistência de inscrição. Deixou de ser verdade na `190`, e a frase saiu.

## D-005 — O que a regra não protege

Quem tem acesso à lista de inscrições vê as canceladas pelo nome: é o trabalho dele. A regra protege o relatório, que se imprime e circula. E quem guardar a página de ontem pode compará-la com a de hoje; isso já valia para o alto do relatório.
