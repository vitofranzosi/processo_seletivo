# Feature Specification: Confirmar vagas em lote

**Feature Branch**: `claude/bulk-outcome-registration-f37fa0`

**Created**: 2026-12-30

**Status**: aprovada pelo usuário em 30/12/2026, com ordem de implementar.

**Input**: relato de um operador, a [auditoria](../../doc/auditoria-desfecho-favoravel-em-lote-2026-12-30.md) dele e as decisões do usuário sobre ela.

> **Faixa de identificadores.** Abre em **FR-15500**, **SC-8500** e **UX-4400**. O teto medido em todas as worktrees em 30/12/2026 era o requisito quinze mil trezentos e vinte e sete.

## Por que esta feature existe

A comissão confere cada documento de cada convocado. Terminada a conferência, o GPS pede que ela entre de novo em cada pessoa para registrar o aceite: seis cliques e um texto digitado por pessoa, para dizer o que a conferência já apurou.

Quem mandava isso era a FR-881 da `050`, de 28/09/2026: *"são decisão sobre uma pessoa"*. Era verdade ali, porque o aceite era a única análise. Desde a `115` e a `211`, a análise vem antes, documento a documento, e o aceite é recusado sem ela. O que resta é a confirmação da autoridade, e ela cabe num ato com o alcance à vista, como a consolidação da `013` e o não atendimento em lote.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Confirmar de uma vez quem está pronto (Priority: P1)

Gustavo conferiu os documentos de cinco convocados. No quadro, vê "5 Prontas para confirmação". Abre a página, lê quem entra e o que cada pessoa vai ler, declara que sabe que o prazo delas ainda corre e confirma cinco vagas.

**Independent Test**: conferir os documentos de cinco pessoas com o prazo em curso, abrir o quadro e confirmar.

1. **Given** cinco pessoas com tudo conferido, **When** Gustavo abre o quadro, **Then** as cinco estão em *prontas para confirmação*, e nenhuma em *prazo em curso*.
2. **Given** a página aberta, **When** ele confirma, **Then** cada pessoa tem um aceite próprio, com o nome dele como autor, e sai uma só apuração.
3. **Given** o aceite registrado, **Then** a pessoa lê no portal que a vaga está confirmada, e o setor da formalização a recebe, como no registro individual.

### User Story 2 — Quem ainda está no prazo só entra por decisão (Priority: P1)

De 280 prontas, 50 ainda estão no prazo. A página propõe confirmar 230. Uma opção inclui as outras 50, e diz o que elas perdem.

**Independent Test**: um recorte com vencimentos diferentes; confirmar sem e com a opção.

1. **Given** prazos misturados, **When** a página abre, **Then** o botão conta só as de prazo encerrado.
2. **Given** a opção marcada, **Then** o botão conta as duas partes.
3. **Given** todas no prazo, **Then** a página não oferece confirmar zero: pede a ciência e conta todas.

### User Story 3 — O que mudou não passa (Priority: P1)

Enquanto Gustavo lê a página, Joana revê um documento e o devolve. Ele confirma: nada é gravado, e a página diz de quem foi a mudança.

**Independent Test**: mudar a conferência, o formulário do Requerimento ou o desfecho de uma pessoa entre a página e o clique.

### Edge Cases

- **Uma pessoa fica pronta depois de a página abrir.** Não entra, e a confirmação das outras não é recusada por isso.
- **Documento considerado não aplicável.** Entra, com a condição do Edital e o motivo de cada um à vista, e a autoridade marca que os viu.
- **O formulário do Requerimento muda depois da página aberta.** Recusa: o que se viu não é mais o que vale.
- **Há mais pessoas do que vagas no recorte.** Ninguém entra: escolher quem fica é decisão.
- **O prazo vence entre a página e o clique.** A pessoa que não foi incluída continua de fora.
- **Uma pessoa é recusada no meio do registro.** Nada é gravado, e a recusa diz o nome dela.
- **Convocação sem vencimento.** Conta como *no prazo*: a pessoa ainda pode enviar.
- **Todas foram retiradas.** Nada a confirmar, e a página diz isso.
- **Processo encerrado, ou quem só confere.** Sem ato: a recusa é a de sempre.

## Requirements *(mandatory)*

### Quem entra

- **FR-15500**: O sistema MUST permitir registrar, num ato confirmado, o **aceite** de várias convocações de um recorte, um desfecho por pessoa. Revê a FR-881 da `050`, só para o aceite de quem o alcance desta spec admite; os outros desfechos continuam individuais.
- **FR-15501**: Alcança a convocação comunicada, sem desfecho nem renúncia à espera, em que tudo o que o Edital exige pelo sistema foi recebido e conferido, e o Requerimento exigido foi enviado.
- **FR-15502**: MUST ficar de fora, mesmo com tudo conferido: a chamada para regularizar; a reaberta pela comissão; quem tem aceite por outra lista do curso; quem voltaria a uma vaga já destinada à ampla concorrência; todas, quando há mais pessoas do que vagas no recorte.
- **FR-15503**: O quadro, o índice, "Minhas atividades", a página e o comando MUST responder pela mesma regra. A pessoa com tudo conferido que a regra não alcança MUST estar em *decidir uma a uma*, com a razão.
- **FR-15504**: Nenhum aceite nasce sem ato de quem conduz a convocação. A conferência de documento continua individual, com o arquivo aberto.

### A página

- **FR-15510**: A página MUST dizer, antes do botão: quem entra; quantas têm o prazo encerrado e quantas ainda estão nele; o que foi conferido, por quem e quando; quem fica de fora e por quê; o texto que cada pessoa lerá; e o que acontece ao confirmar.
- **FR-15511**: Todas MUST vir relacionadas, sem página, cada uma com uma caixa que a retira.
- **FR-15512**: Quem ainda está no prazo MUST ficar fora da contagem inicial, com uma só opção que inclui todas, ao lado da frase de que elas não poderão mais enviar nem corrigir nada nesta convocação. Se todas estão no prazo, a mesma opção é a ciência exigida, e o botão conta todas.
- **FR-15513**: Os documentos considerados não aplicáveis de quem entra MUST vir com a condição publicada e o motivo, e a confirmação MUST exigir a ciência deles (FR-4468 da `131`).
- **FR-15514**: Com script, o botão e o título MUST acompanhar a seleção. Sem script, o botão diz *"Confirmar as vagas marcadas"*, e o ato funciona igual.
- **FR-15515**: Ler a página MUST NOT gravar nada, nem na sessão. Quem ficou pronto depois MUST aparecer sem marca quando a página volta.

### O registro

- **FR-15520**: O comando MUST reler tudo sob a trava e recusar, sem gravar nada, se alguma pessoa escolhida deixou de caber ou se mudou o que a página mostrou dela: conferência, documento, formulário do Requerimento ou fundamento. A recusa diz o nome.
- **FR-15521**: O comando MUST recusar quem está no prazo sem a opção, os não aplicáveis sem a ciência e a escolha vazia, qualquer que seja a origem do pedido.
- **FR-15522**: Cada aceite MUST passar pelo mesmo registro do individual, com as mesmas recusas, efeito e trilha, e a correlação do gesto MUST ser comum. Ou todos são gravados, ou nenhum.
- **FR-15523**: O ato MUST emitir uma só apuração seguinte.
- **FR-15524**: Repetir a confirmação MUST devolver o mesmo resultado, sem gravar de novo.
- **FR-15525**: O fundamento MUST ser derivado do que consta de cada pessoa: documentos conferidos, entrega pessoal registrada, não aplicáveis, Requerimento enviado. MUST NOT dizer que o formulário do Requerimento foi conferido. O complemento é opcional, igual para todas, e a página o mostra antes.
- **FR-15526**: O aviso por e-mail continua opcional e desmarcado (FR-6430 da `156`).

### O quadro e as palavras

- **FR-15530**: O quadro MUST ter o grupo *prontas para confirmação*, o primeiro, com ou sem prazo correndo. Revê a FR-12100, a FR-12101 e a FR-12103 da `216`.
- **FR-15531**: *Prazo em curso* MUST dizer quantas têm documento a conferir, no lugar de "trabalho da comissão". Revê a FR-12104 da `216`.
- **FR-15532**: O formulário do Requerimento MUST ser chamado *"Requerimento de Matrícula (formulário do GPS)"* no quadro e na página da pessoa, e o sinal dele MUST dizer que não passa por conferência. O documento do Edital com o mesmo nome MUST ser dito *arquivo anexado*.

## Diretrizes de experiência

- *Revista pela `263` em 31/12/2026:* UX-4400. A ação do grupo se chama *Conferir confirmações*.
- **UX-4400**: O grupo se chama *Prontas para confirmação*; a ação dele, *Registrar desfechos em lote*; a página, *Confirmar vagas em lote*; o botão final, *Confirmar N vagas*.
- **UX-4401**: Entre as prontas não há filtros: ninguém ali deve nada.

## Success Criteria *(mandatory)*

- **SC-8500**: Confirmar as cinco vagas do relato leva no máximo três cliques a partir do quadro, sem digitar nada.
- **SC-8501**: Confirmar 1.000 vagas, com o aviso por e-mail pedido, cabe na metade do limite de uma requisição em produção (120 s).
- **SC-8502**: Fora identificadores e instantes, o aceite do lote é igual ao individual, para a mesma pessoa e o mesmo fundamento.
- **SC-8503**: Em nenhuma situação da matriz da auditoria o lote grava um aceite que o registro individual recusaria.

## Decisões do usuário (30/12/2026)

- **D-001**: rever a FR-881 para o aceite de quem está pronto. **Sim.**
- **D-002**: incluir quem ainda está no prazo. **Sim, mas fora da seleção inicial**, com uma opção só.
- **D-003**: incluir quem tem documento não aplicável. **Sim, com ciência.**

## Fora do escopo

- Indeferimento, regularização e desistência em lote; um ato para vários recortes; aceite automático.
- Conferência do formulário do Requerimento, e a exigência em dobro no Edital: são de uma auditoria própria.
- Selecionar pessoas no quadro, entre páginas: a página já relaciona todas.
