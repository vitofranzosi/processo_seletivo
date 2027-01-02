# Feature Specification: Convocar os titulares de todas as listas numa conferência

**Feature Branch**: `claude/292-convocar-todas-as-listas`

**Created**: 2027-01-01

**Status**: só especificação. O usuário aprovou o conceito em 01/01/2027 e pediu para avaliar esta spec e o protótipo antes de qualquer código. **Não implementar sem nova autorização.**

> **Faixa de identificadores.** Abre em **FR-19800**, **SC-12800** e **UX-8200**.

## Por que esta feature existe

Classificar, publicar, definir quem avança e definir as vagas já se fazem em todas as listas numa conferência. Convocar, não: com três listas, são nove telas, onze cliques, o mesmo prazo e a mesma assinatura digitados três vezes, e três publicações. Quem conduz volta ao Centro entre uma e outra para descobrir qual falta.

## Apresentação, operação e regra

O pedido do usuário foi separar as três, e não alterar nenhuma regra.

| Tipo | O que muda |
|---|---|
| **Apresentação** | Uma tela com todas as listas, uma conferência e uma resposta. |
| **Operação** | Um ato convoca por várias listas; um prazo e uma assinatura valem para todas; a publicação é uma, com as listas separadas. |
| **Regra** | Nada. Quem pode ser chamado, em que ordem, com que prazo, por quem e com que efeito é o que as specs `019`, `050`, `159`, `217` e `223` já dizem. |

**A convocação lista a lista continua existindo**, inteira, e é por ela que se faz o que o ato conjunto não faz.

## Equivalência com a convocação lista a lista

Experimento de 01/01/2027, em cópias do mesmo banco: de um lado, o comando de hoje uma vez por lista; do outro, as mesmas funções num ato só. Detalhe em [research.md](research.md).

| Comparado | Resultado |
|---|---|
| Quem é convocado, por qual lista, espécie, número da chamada, explicação, prazo, autor | Igual, pessoa a pessoa |
| Documentos pedidos a cada pessoa | Iguais |
| Apuração, ordem, corte e versão do Edital que cada convocação cita | Iguais |
| Quem fica para chamar depois, e a conta das vagas de cada lista | Iguais |
| Pessoas publicadas, e avisos por e-mail | Iguais |
| Com duas mensagens que falham: convocações, mensagens e publicados | Iguais |
| **Publicações** | **Diferente: uma, no lugar de uma por lista** |
| **Número de ordem das publicações seguintes** | **Diferente, por consequência** |

E quatro diferenças de comportamento. As três primeiras são escolha; a última é o custo de gravar tudo junto:

| Situação | Hoje, lista a lista | No ato conjunto |
|---|---|---|
| Uma lista muda entre conferir e confirmar | Só ela é recusada; as outras já foram | Nada é gravado, e a conferência volta com a diferença |
| Falha ao gravar | Só a lista daquele ato | Nada é gravado |
| Começo do prazo, por publicação no GPS | Um instante por lista | O mesmo para todas |
| Quanto tempo os outros atos do Processo esperam | Um pouco a cada lista | Uma vez só, e por mais tempo: 2,8 s com 70 pessoas em nove listas |

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Convocar de uma vez (Priority: P1)

1. **Given** três listas com titulares, **When** a presidência informa o prazo e quem assina, **Then** confere as pessoas de cada lista numa página e confirma uma vez.
2. **Given** uma lista sem vagas e outra com pendência, **When** confere, **Then** lê por que cada uma fica fora, e convoca pelas demais.
3. **Given** uma lista só com titulares, **When** abre, **Then** o caminho é o de hoje, na própria lista.

### User Story 2 — Nada muda sem que se veja (Priority: P1)

1. **Given** uma pessoa trocada por outra numa lista, com a mesma quantidade, **When** confirma, **Then** nada é gravado, e a página diz quem entrou e quem saiu.
2. **Given** um clique repetido, **When** o segundo chega, **Then** devolve o que o primeiro fez.

### User Story 3 — Registro e comunicação são coisas diferentes (Priority: P1)

1. **Given** dezenove convocações e duas mensagens que falham, **When** termina, **Then** lê "19 convocações registradas", "17 mensagens enviadas" e "2 não saíram", com o caminho para reenviar só as duas.
2. **Given** um Edital que convoca por publicação no GPS, **When** confirma, **Then** a publicação nasce no mesmo ato, e o aviso que não sai não atrasa o prazo.
3. **Given** um Edital que publica fora do GPS, **When** confirma, **Then** nada é publicado nem enviado, e a próxima atividade é registrar a publicação.

### Edge Cases

- **A mesma pessoa em duas listas.** O GPS não escolhe por qual ela fica nem a pula (`223`): a lista em que ela apareceria de novo fica fora, com o nome dela.
- **Suplente, regularização, precedência, correção.** Ficam na tela da lista.
- **Listas do mesmo curso com documentos diferentes.** Cada pessoa recebe a mensagem da lista dela.
- **Prazo diferente para uma lista.** Convoca-se por ela em separado.
- **Listas sem vencimento informado.** Permitido, como hoje, com o aviso da `290`.
- **Resultado ainda preliminar.** O aviso da `291`, sem impedir.
- **Sorteio.** O ato é o mesmo: a ordem já vem da classificação.
- **Mais pessoas do que o envio suporta num pedido.** Ver a decisão Q-1.

## Requirements *(mandatory)*

### O alcance

- **FR-19800**: O ato MUST reunir os titulares das listas de **um** Perfil, na mesma classificação. Perfis diferentes MUST ficar em atos diferentes.
- **FR-19801**: O alcance de cada lista MUST ser o que a convocação dela teria hoje (`050`, FR-861), calculado pela mesma função.
- **FR-19802**: A lista cuja convocação seria recusada hoje MUST ficar fora, com a razão e o caminho. A que não tem titular a chamar MUST ser dita à parte, e não como pendência.
- **FR-19803**: A pessoa que já entraria por uma lista MUST NOT entrar por outra: a lista seguinte MUST ficar fora, com o nome dela.
- **FR-19804**: As listas MUST ser praticadas na ordem em que o Edital as apresenta, com a ampla primeiro. Essa ordem MUST NOT alterar o resultado de nenhuma delas.

### A conferência

- **FR-19805**: A conferência MUST mostrar as pessoas de cada lista, o prazo, quem assina, como as pessoas ficam sabendo, o que fica público e o que acontece ao confirmar.
- **FR-19806**: O que se confirma MUST cobrir as pessoas de todas as listas, na ordem, o prazo, a assinatura, o lugar da publicação e os textos. Mudando qualquer um, nada MUST ser gravado, e a página MUST mostrar a diferença.
- **FR-19807**: As contagens MUST separar pessoas de listas.

### O ato

- **FR-19808**: As convocações conferidas MUST ser gravadas todas ou nenhuma, com um prazo e uma autoridade.
- **FR-19809**: Cada convocação MUST passar pelas mesmas recusas da individual (`050`, FR-864).
- **FR-19810**: Repetir a confirmação MUST NOT convocar, enviar nem publicar de novo.
- **FR-19811**: Por publicação no GPS, a publicação MUST nascer na mesma transação, uma só, com um grupo por lista (`159`).
- **FR-19812**: Por mensagem, os envios MUST acontecer depois de gravar, um por pessoa. A falha de uma MUST NOT desfazer convocação nem impedir as outras, e a relação publicada MUST trazer só quem recebeu (`159`).
- **FR-19813**: Por publicação fora do GPS, nada MUST ser publicado nem enviado antes do registro.

### Depois

- **FR-19814**: A resposta MUST dizer quantas convocações foram registradas, quantas comunicações saíram e o que pede atenção, com o caminho.
- **FR-19815**: A resposta MUST dizer a próxima atividade e a data, e deixar para depois o que é de outra pessoa.

### O que continua

- **FR-19816**: A convocação lista a lista MUST continuar disponível em todas as situações em que está hoje, e a tela MUST dizer que ela existe.
- **FR-19817**: Permissões, prazos, ordem de chamada, distribuição de vagas e condições de publicação MUST NOT mudar.

- **UX-8200**: O botão que abre a conferência MUST dizer "Conferir convocação de N pessoas", com "Nada será enviado nesta etapa" logo abaixo.
- **UX-8201**: Pessoas, listas, prazo e quem assina MUST ter o maior destaque da conferência.
- **UX-8202**: No celular, a página MUST NOT rolar para o lado, e cada lista MUST virar um bloco.

## Success Criteria

- **SC-12800**: Três listas convocadas em três telas e três cliques, com dois campos.
- **SC-12801**: Em todos os casos da equivalência, as convocações, os documentos, os avisos e as pessoas publicadas são os mesmos do caminho lista a lista.
- **SC-12802**: Com 300 pessoas, a confirmação responde dentro do limite do servidor.

## Decisões que esperam o usuário

- **Q-1. Muitas mensagens num pedido.** Por mensagem individual, o envio acontece no próprio clique. Medido: 70 pessoas em nove listas gravam em 2,8 s, sem contar o correio. Com 300, a estimativa é de 12 s para gravar; se cada envio levar de meio segundo a um, são de 2 a 5 minutos, acima dos 120 s do servidor. Três saídas: limitar o ato conjunto por mensagem a uma quantidade segura; enviar depois, pela fila que já entrega os avisos; ou deixar como está e avisar. **Recomendo o limite**, porque a fila mudaria quando o prazo começa. A publicação no GPS não tem esse problema.
- **Q-2. Uma publicação por ato.** Muda a aparência da página pública: uma relação com três grupos, no lugar de três relações. Recomendo, e vale confirmar com o Cefor.
- **Q-3. Tudo ou nada.** Já decidido pelo usuário; registrado aqui porque é a maior diferença para hoje.

## Fora do escopo

A vaga reservada que passa à ampla (`268`), a convocação de suplentes em conjunto, vários cursos num ato, e mudar a forma de comunicar.
