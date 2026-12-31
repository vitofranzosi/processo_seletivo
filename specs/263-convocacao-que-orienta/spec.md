# Feature Specification: A Convocação que orienta sem repetir

**Feature Branch**: `claude/convocacao-que-orienta`

**Created**: 2026-12-31

**Status**: autorizada pelo usuário em 31/12/2026, sobre os protótipos do mesmo dia, com ajustes de linguagem.

> **Faixa de identificadores.** Abre em **FR-16700**, **SC-9700** e **UX-5200**. Os tetos medidos em 31/12/2026, em todas as worktrees, eram o requisito dezesseis mil seiscentos e sete, o critério nove mil seiscentos e quatro e a UX cinco mil cento e dois, os três da `262`.

## Por que esta feature existe

A tela que conduz a convocação de uma lista contava as mesmas pessoas em três quadros, com um parágrafo para explicar por que dois deles não coincidem. Medido em 31/12/2026, em sete estados:

- com três titulares a convocar, o botão ficava a 1.961 pixels do topo, e a 3.316 no celular;
- o formulário de chamar uma pessoa da fila vinha aberto com zero vaga a ocupar;
- antes da apuração das vagas, a tela tinha cerca de 400 palavras para dizer que ainda não era hora;
- com a faixa esgotada, o índice dizia "Nenhum ato a praticar", e o fim da página mandava pedir a faixa seguinte.

A diretriz do usuário: apresentar a informação necessária, à pessoa certa, no momento em que ela se torna relevante.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem conduz sabe em que pé a lista está e o que fazer (Priority: P1)

Helena abre a convocação. A primeira frase diz quantas vagas há, quantas pessoas foram convocadas e quantas vagas estão confirmadas. Logo abaixo está o que ela pode fazer agora.

**Independent Test**: uma lista percorrida da primeira convocação à vaga confirmada.

1. **Given** três titulares e ninguém convocado, **When** abre a tela, **Then** o formulário da convocação está no lugar principal.
2. **Given** um documento a conferir e uma pendência a avisar, **When** abre a tela, **Then** as duas ações estão no alto, e só o botão do aviso diz "agora".
3. **Given** uma desistência e suplente na fila, **When** abre a tela, **Then** lê "Há 1 vaga disponível após desistência", com o formulário do próximo suplente.

### User Story 2 — O Centro, Minhas atividades e a Convocação dizem o mesmo (Priority: P1)

Helena segue uma providência do Centro e encontra na Convocação a mesma ação, com o mesmo nome.

**Independent Test**: para a mesma pessoa e a mesma lista, as ações das duas telas, comparadas nos dois sentidos.

1. **Given** a faixa esgotada e vaga a ocupar, **When** abre a Convocação, **Then** lê "Solicitar a próxima faixa de classificação", como no Centro.

### User Story 3 — Quem só confere, ou só lê, não vê ato alheio como seu (Priority: P2)

João foi alocado à conferência dos documentos. Lê a situação, a conferência que lhe cabe e com quem está o resto.

**Independent Test**: a mesma lista, por quem só confere e pela auditoria.

### Edge Cases

- **Apuração desatualizada.** A frase diz isso, as causas ficam à vista, e a saída é a primeira ação.
- **Vaga disponível sem causa comprovada.** "Para nova convocação", e não "após desistência".
- **Quem está à frente na fila foi chamado por outra lista do curso.** A fila vem aberta, com o aviso e o caminho.
- **Pessoa vencida com documento a conferir.** É cobrada uma vez, na conferência, como no Centro.
- **Faixa que trouxe gente ainda na Etapa que ela governa.** Nenhuma outra faixa é pedida, e a tela diz o que se espera.
- **Lista sem concorrente com vaga a destinar.** O ato da ocupação aparece, como no Centro.
- **Comunicação de resultado indeterminado.** Não entra na conta das mensagens a enviar: reenviar às cegas a entregaria duas vezes.
- **Titular impedido ao lado de outra ação.** A lista de ações fica no lugar do formulário, para que a razão apareça.
- **Envio de avisos desligado, ou ninguém a avisar.** A tela diz por quê, sem botão.
- **Marco que não convoca.** Sem titulares nem fila, como antes.
- **Endereço que aponta para uma seção recolhida.** O servidor já a abre.

## Requirements *(mandatory)*

- **FR-16700**: A tela MUST começar pela situação da lista, em uma frase e um complemento, separando vagas, pessoas convocadas e vagas confirmadas. Quem encerrou a convocação sem ocupar vaga MUST NOT contar entre as convocadas da frase.
- **FR-16701**: A frase MUST NOT chamar de "ocupada" a vaga que a apuração conta e ninguém confirmou.
- **FR-16702**: A causa de uma vaga disponível MUST ser dita só quando os registros a comprovam: "após desistência" exige que toda vaga da lista tenha tido titular convocado e que toda convocação encerrada sem ocupar tenha sido desistência. Fora disso, "para nova convocação".
- **FR-16703**: Os números da apuração e os das convocações MUST continuar iguais, sob demanda. Apuração desatualizada, pessoas a mais do que vagas e as demais advertências MUST ficar à vista.
- **FR-16704**: "O que fazer agora" MUST listar só o que cabe a quem abriu, na ordem fixa do índice da `143`. Havendo uma ação só, com o formulário nesta tela, o formulário MUST ocupar esse lugar.
- **FR-16705**: A fila com a convocação individual, e a convocação para regularizar, MUST ficar recolhidas enquanto não são a ação do momento, com o resumo no título.
- **FR-16706**: Quem não pratica o ato MUST ler com quem ele está.
- **FR-16707**: Para a mesma pessoa e a mesma lista, as ações desta tela e as do Centro e de Minhas atividades MUST ser as mesmas, e nenhuma delas MUST dizer que não há ação quando outra a mostra. O aviso de pendência é gesto só desta tela.
- **FR-16708**: As operações que o momento não pede MUST ficar em "Precisa fazer outra coisa?", ao lado, sempre com o histórico da lista.
- **FR-16709**: Os endereços das seções MUST continuar valendo. O link da própria tela para uma seção recolhida MUST pedir ao servidor que a abra.
- **FR-16710**: O quadro das pessoas MUST mostrar só os grupos com gente, e nenhum cartão quando há um grupo só. Com até vinte pessoas, os filtros MUST vir recolhidos, salvo quando há filtro aplicado.

### Requisitos de experiência

- **UX-5200**: A ordem é: a situação; as advertências; o que fazer agora, com "Precisa fazer outra coisa?" ao lado; o quadro das pessoas; a fila, a regularização e os números, sob demanda.
- **UX-5201**: O mesmo ato MUST ter o mesmo nome no Centro, em Minhas atividades, na Ocupação e na Convocação. "Suplente" só quando a pessoa é suplente. As telas da gestão da convocação MUST NOT dizer "vaga que vagou".
- **UX-5202**: O botão que age no clique MUST dizer "agora", com as ressalvas ao lado. O que abre conferência ou formulário MUST dizer isso no verbo.
- **UX-5203**: O texto que o candidato lerá MUST ocupar a largura do formulário. A irreversibilidade MUST ser dita antes do botão, com o que corrigir exige.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| FR-5001, FR-5004, UX-370 | `143` | O índice com todas as perguntas dá lugar à frase da situação e às ações de quem abriu. |
| FR-5005, FR-5006, FR-5007, UX-372 | `143` | Os dois grupos de números, iguais, passam a vir sob demanda. |
| FR-5008 e a primeira decisão | `143` | As três áreas dão lugar à ordem da UX-5200, e a fila recolhe quando não é a ação do momento. |
| UX-311 | `134` | O aviso de pendência sobe para "O que fazer agora", com as mesmas duas ressalvas. |
| FR-12104 | `216` | Os grupos vazios deixam de aparecer. |
| FR-15530, UX-4400 | `251` | O caminho para o lote se chama "Conferir confirmações", na ação e no grupo. |

Ficam como estavam a FR-5003 (a ordem não é prioridade), a FR-5009 (os endereços), a FR-5010 a FR-5024, os atos, as conferências e as recusas.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não: nenhum ato novo.
2. **Gera pendência para Minhas atividades?** Não. Três mudam de nome: "Convocar o próximo suplente" ou "Convocar a próxima pessoa da fila", "Solicitar a próxima faixa de classificação" e "Confirmar N vagas". Duas deixam de aparecer quando não cabem: a próxima faixa que não traria ninguém, e a convocação de titular com renúncia à espera, que passa a impedida.
3. **Altera um fluxo existente?** Sim: a tela da convocação muda de ordem, e a fila passa a ser aberta a pedido.
4. **Muda tutorial ou ajuda contextual?** Não: os termos da tela e o "Entenda o ato" continuam.
5. **Pede procedimento novo?** Não.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entram a frase da situação e a lista de ações; saem o índice com zeros, os grupos vazios e as repetições; ficam sob demanda os números, a fila, a regularização e o complemento do fundamento.

## Success Criteria *(mandatory)*

- **SC-9700**: Com chamadas em andamento, a tela tem pelo menos metade das palavras a menos.
- **SC-9701**: Em todos os estados, a primeira ação, ou o começo do formulário dela, está na primeira tela a 1280 por 900.
- **SC-9702**: Em nenhum cenário da suíte as ações desta tela diferem das do Centro para a mesma pessoa e lista.
- **SC-9703**: Nenhum formulário, campo ou destino que a tela oferecia se perde.
- **SC-9704**: A tela não custa mais consultas ao banco do que antes, fora dois estados raros que passam a ler o que o Centro já lia: a lista sem concorrente e a faixa esgotada.

## Fora do escopo

As regras de convocação, classificação, ocupação, suplência, comunicação, prazo, permissão e desfecho; as conferências antes do ato; o portal e o Apoio, que continuam com o rótulo do modelo para a espécie da convocação; a matrícula e o que vem depois dela.
