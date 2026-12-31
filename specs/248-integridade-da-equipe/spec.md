# Feature Specification: Integridade da equipe do Processo Seletivo

**Feature Branch**: `claude/248-integridade-da-equipe`

**Created**: 2026-12-30

**Status**: Implementada e mergeada em 30/12/2026 (#796)

**Input**: auditoria das equipes ([`doc/auditoria-equipes-2026-12-30/`](../../doc/auditoria-equipes-2026-12-30/README.md)), achados G1 a G5 e M1. O usuário autorizou em 30/12 corrigir os defeitos operacionais em entrega independente da reformulação visual, e pediu para não mudar a política de acesso sem aprovação específica.

**Numeração**: `FR-15100` a `FR-15116`, `SC-8200` a `SC-8203`. O teto medido em 30/12, com a branch da `247`, era o requisito catorze mil novecentos e cinquenta e dois e o critério oito mil cento e cinco.

## Por que esta feature existe

Uma comissão pode ficar quebrada sem ninguém perceber. Percorrido na tela, com login institucional:

- um avaliador saiu com 4 avaliações pendentes, com um clique e sem aviso. Ninguém mais podia concluí-las, e o Centro apontava como responsável um colega que não tinha nenhuma;
- a tela mandava "devolver a alocação", e isso não devolvia o trabalho;
- um nome digitado no lugar do e-mail virou um membro que nunca entra, igual ao verdadeiro;
- quem saiu continuou listado como conferente dos documentos;
- quem preside e quem avalia podiam não ter acesso à unidade, e nenhuma tela da comissão dizia.

**Fica fora:** a página "Equipe do Processo", a busca por nome, o reaproveitamento de equipe e a política de acesso. O membro sem acesso continua sem acesso; o que muda é que a tela passa a dizer.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Nenhuma avaliação fica parada sem que alguém saiba (Priority: P1)

**Independent Test**: retirar da comissão um avaliador com avaliações pendentes e concluídas, e seguir o que o Centro pede até a última ficar com outra pessoa.

**Acceptance Scenarios**:

1. **Given** um avaliador com 4 avaliações pendentes e 2 concluídas, **When** a presidência pede para removê-lo da comissão, **Then** a tela diz que as 4 vão ficar paradas e que as 2 continuam valendo, e nada muda até a confirmação.
2. **Given** a remoção confirmada, **When** a presidência abre o Centro ou Minhas atividades, **Then** há um ato para redistribuir 4 inscrições, e o Centro não diz que outro avaliador pode concluí-las.
3. **Given** as avaliações paradas, **When** a presidência abre a Distribuição da Etapa e retira as 4, **Then** elas voltam a "sem avaliador", e a proposta de distribuição as inclui.
4. **Given** a matriz de alocação, **When** a presidência desmarca alguém com avaliação pendente, **Then** a mesma conferência aparece antes de gravar.

### User Story 2 — A comissão só tem gente de verdade, e diz quem ainda não entra (Priority: P1)

**Independent Test**: com o seletor de demonstração desligado, incluir por e-mail desconhecido, por nome e por e-mail de quem já entrou.

**Acceptance Scenarios**:

1. **Given** a entrada só institucional, **When** o texto não é de ninguém que já entrou, **Then** a inclusão é recusada, com o que fazer.
2. **Given** uma lista em que só uma linha é desconhecida, **When** se confirma, **Then** as conhecidas entram e a desconhecida fica de fora, dita antes.
3. **Given** um membro sem acesso à unidade, **When** se abre a comissão ou a alocação, **Then** a situação aparece junto do nome, com quem pode resolver.

### User Story 3 — Quem sai, sai de tudo (Priority: P2)

1. **Given** um membro alocado à conferência dos documentos, **When** ele sai da comissão, **Then** a alocação à conferência termina no mesmo ato, com trilha, e a tela deixa de listá-lo.

### User Story 4 — O Processo sem comissão pede uma (Priority: P2)

1. **Given** um Processo ativo sem presidência, **When** o Gestor abre a página do Processo, **Then** o próximo passo é constituir a comissão.
2. **Given** o mesmo Processo, **When** ele abre o Centro, **Then** a linha impedida leva à tela da comissão.

### Edge Cases

- **EC-1. Etapa com duas avaliações por inscrição, uma parada e outra em curso.** A inscrição aparece para redistribuir e continua como "avaliar" para quem tem a outra.
- **EC-2. Quem foi só desalocado continua na comissão.** Alocar de novo devolve o trabalho, e a tela o diz. Quem saiu da comissão e voltou é membro novo: não recebe de volta.
- **EC-3. A inscrição já consolidada.** Não conta como parada: não há mais o que concluir.
- **EC-4. O seletor de demonstração ligado.** As identidades são texto livre por desenho, e a inclusão continua a aceitá-las.
- **EC-5. Processo encerrado.** Nada se pede nem se oferece.

## Requirements *(mandatory)*

**Avaliações paradas**

- **FR-15100**: Avaliação parada DEVE ser a Atribuição ativa, sem avaliação concluída, cujo membro não está alocado à Etapa. É leitura: nenhum campo novo a guarda.
- **FR-15101**: O Centro e Minhas atividades DEVEM pedir a quem conduz a redistribuição das inscrições com avaliação parada, com a quantidade e o caminho. A inscrição sem nenhuma outra avaliação em curso NÃO PODE contar como "avaliar".
- **FR-15102**: "Quem faz o quê", na linha de avaliar, DEVE nomear só quem tem avaliação pendente naquela Etapa.
- **FR-15103**: A Distribuição DEVE listar as avaliações paradas por pessoa, sem as concluídas, e oferecer retirá-las de uma vez, pela conferência que já existe. A orientação de alocar de novo DEVE aparecer só para quem continua na comissão.
- **FR-15104**: Remover da comissão DEVE passar por uma conferência que diga as funções que a pessoa deixa, quantas avaliações ficam paradas e quantas concluídas continuam valendo.
- **FR-15105**: Desmarcar na matriz de alocação alguém com avaliação pendente DEVE passar pela mesma conferência. Sem avaliação pendente, a gravação continua direta.
- **FR-15106**: O sistema NÃO PODE redistribuir sozinho, nem tocar avaliação concluída, autoria ou histórico.

- **FR-15116**: Minhas atividades DEVE mostrar todos os atos em aberto de uma mesma Etapa. Dois atos diferentes eram fundidos numa linha, e o segundo sumia.

**Membros**

- **FR-15107**: Com o seletor de demonstração desligado, a inclusão DEVE recusar quem não é pessoa institucional conhecida, no servidor, também quando o pedido salta a conferência. Na lista, as demais entram. Emenda a FR-022 da `011` e a FR-12764 da `225`, que aceitavam o texto como está.
- **FR-15108**: As telas da comissão e da alocação DEVEM dizer, junto do nome, quem ainda não consegue entrar: sem conta institucional, sem acesso à unidade, ou com o acesso suspenso. Não depender só de cor.
- **FR-15109**: Quando houver alguém sem acesso, a tela da comissão DEVE nomear quem administra os acessos da unidade.
- **FR-15110**: "Quem faz o quê" DEVE marcar quem tem a função e ainda não tem acesso à unidade.
- **FR-15111**: Remover da comissão DEVE encerrar também as alocações à conferência, no mesmo ato e com trilha. A tela DEVE listar só membros ativos.

**Por onde começar**

- **FR-15112**: A página do Processo ativo sem presidência DEVE oferecer ao Gestor constituir a comissão como próximo passo.
- **FR-15113**: No Centro, a Etapa impedida por falta de presidência DEVE levar quem pode resolver à tela da comissão.

**O que já existe**

- **FR-15114**: Os casos anteriores DEVEM aparecer nas mesmas telas, por derivação, sem comando e sem alterar dado: a avaliação parada, no Centro e na Distribuição; o membro sem conta ou sem acesso, na comissão. A alocação à conferência de quem já saiu fica como está no banco: não dá acesso, e deixa de ser listada.
- **FR-15115**: Incluir em lote e alocar à conferência DEVEM confirmar o que foi feito, como os demais atos da tela.

## Success Criteria *(mandatory)*

- **SC-8200**: Depois de qualquer saída da comissão ou de uma Etapa, a soma das avaliações pendentes é igual às que têm quem as conclua mais as que o Centro pede para redistribuir.
- **SC-8201**: Em produção, nenhuma inclusão nova cria membro sem pessoa institucional.
- **SC-8202**: Numa comissão com um membro sem acesso, a tela da comissão e a da alocação o mostram sem nenhum clique.
- **SC-8203**: As telas da comissão e da alocação continuam com número constante de consultas.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não: mostra uma que existia e ninguém via, redistribuir o que ficou parado.
2. **Gera pendência para Minhas atividades?** Sim, para quem conduz: redistribuir inscrições de quem saiu da Etapa.
3. **Altera um fluxo existente?** Sim: remover da comissão, e desmarcar quem tem trabalho pendente, ganham uma conferência; incluir quem nunca entrou passa a ser recusado.
4. **Muda tutorial ou ajuda contextual?** Só os textos das telas alteradas.
5. **Pede procedimento novo?** Não. Nenhuma migration e nenhum comando.
