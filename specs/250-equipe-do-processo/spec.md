# Feature Specification: Equipe do Processo

**Feature Branch**: `claude/250-equipe-do-processo`, sobre a `249`

**Created**: 2026-12-30

**Status**: Implementada e mergeada em 30/12/2026 (#802)

**Input**: a [segunda rodada do protótipo](../../doc/auditoria-equipes-2026-12-30/rodada-2.md), aprovada pelo usuário em 30/12/2026 com refinamentos, sem terceira rodada.

**Numeração**: `FR-15300` a `FR-15329`, `SC-8400` a `SC-8405`.

## Por que esta feature existe

Quem monta a equipe percorria duas telas para dizer quem participa e quem faz o quê, digitava e-mail exato, e não via o que faltava. Esta página responde às três perguntas num lugar só: quem trabalha neste Processo, quem faz o quê, e o que ainda falta definir.

Ela **substitui** Comissão e Alocação por Etapa. Os endereços antigos levam a ela, e as regras continuam nos comandos que já existem.

## Decisões do usuário (30/12/2026)

1. A presidência se escolhe explicitamente. Ninguém vem marcado.
2. Alterar a presidência, substituir, remover e alterar a atuação são quatro operações, cada uma com a consequência dita antes. Quem deixa a presidência pode continuar como membro.
3. As células da matriz mostram que são editáveis, e a mudança por salvar se distingue e se protege.
4. Busca por nome e e-mail, com 3 letras, 10 resultados e só nome e e-mail, para quem gere a comissão.
5. Homônimos inequívocos em toda operação.
6. Linguagem: "Redistribuir avaliações", "Designar avaliadores", "Remover", "Sem atribuição definida".
7. No celular, lista compacta com detalhe que se abre.
8. A prontidão conta quem pode de fato trabalhar.
9. Reaproveitar equipe com revisão. Não vêm trabalho, decisão, permissão nem designação de formalização.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Montar a equipe (Priority: P1)

1. **Given** um Processo sem equipe, **When** a gestora abre a página, **Then** ela já pode procurar pessoas, sem outro clique.
2. **Given** três pessoas escolhidas, **When** ela marca quem preside e as Etapas dos demais, e confirma, **Then** as três entram com a função e as Etapas, num ato só.
3. **Given** uma lista colada em que uma pessoa não pode entrar, **When** ela confirma, **Then** as outras entram, e a tela diz por que aquela não.

### User Story 2 — Ver e ajustar quem faz o quê (Priority: P1)

1. **Given** um Processo com dois Editais, **When** se abre a página, **Then** a matriz mostra um Edital por vez, com quantas pessoas aptas cada Etapa tem e quantas o Edital pede.
2. **Given** uma marca mudada e não salva, **When** a pessoa tenta sair, trocar de Edital ou de vista, **Then** é avisada antes de perder a mudança.
3. **Given** a vista por responsabilidade, **When** se abre, **Then** diz o que é do Processo, do Edital, da Etapa e da unidade, e quem pode mudar cada um.

### User Story 3 — Trocar pessoas (Priority: P1)

1. **Given** um avaliador com avaliações pendentes, **When** outra pessoa assume as atribuições escolhidas, **Then** as pendentes passam a ela, salvo as que uma regra recusar, que ficam ditas e sem avaliador; e as concluídas não mudam.
2. **Given** quem preside, **When** passa a presidência, **Then** pode continuar como membro, com as Etapas que tinha.

### User Story 4 — Saber o que falta (Priority: P1)

1. **Given** qualquer pendência, **When** se abre a página, **Then** ela está no alto, com a ação que a resolve ou quem a resolve.

### User Story 5 — Reaproveitar (Priority: P2)

1. **Given** um Processo anterior da unidade, **When** se escolhe a equipe dele, **Then** cada pessoa e cada função são revisadas antes; o que não existe aqui é dito, e não vem.

### Edge Cases

- **EC-1. Edital não publicado.** As pessoas entram; as Etapas esperam a publicação, e a página diz isso.
- **EC-2. Conferência por Perfil.** Na matriz, a coluna diz que a pessoa confere só alguns Perfis e não a altera; quem ajusta é a vista por responsabilidade.
- **EC-3. Sem script.** Tudo funciona por envio comum; perdem-se o aviso de mudança por salvar e as setas do teclado.
- **EC-4. Duas pessoas editando.** Vale a recusa que já existe: a comissão mudou, recarregue.
- **EC-5. Processo encerrado.** A página se lê, e não oferece mudança.

## Requirements *(mandatory)*

**A página**

- **FR-15300**: A página DEVE ter um endereço, `/processos/<id>/equipe`, com a porta de hoje: quem gere a comissão ou a preside. Os endereços de Comissão e de Alocação DEVEM levar a ela.
- **FR-15301**: As regras DEVEM continuar nos comandos existentes. A página NÃO PODE decidir por conta própria quem conduz, avalia ou confere: lê os seletores da comissão e o resolvedor da `161`.
- **FR-15302**: Toda pessoa DEVE aparecer com o e-mail quando houver homônimo na equipe, em toda lista, escolha e conferência. Na busca e na inclusão, o e-mail aparece sempre.

**Adicionar**

- **FR-15303**: Quem gere a comissão DEVE poder procurar por nome ou e-mail, com ao menos três letras e no máximo dez resultados, só nome e e-mail. A permissão é conferida antes da consulta, e o termo NÃO PODE ir ao endereço. Emenda a FR-018 da `011` e a FR-3112 da `107`.
- **FR-15304**: DEVE ser possível escolher várias pessoas, e colar uma lista de e-mails, antes de gravar.
- **FR-15305**: Nenhuma pessoa PODE vir marcada para presidir.
- **FR-15306**: A inclusão com presidência e Etapas DEVE ser um ato só: ou tudo entra, ou nada.
- **FR-15307**: Quem não pode entrar DEVE ficar de fora com o motivo, sem impedir as demais.

**A matriz**

- **FR-15308**: A matriz DEVE mostrar um Edital por vez, com as Etapas dele e a conferência dos documentos, e dizer em cada coluna quantas pessoas aptas há e quantas o Edital pede.
- **FR-15309**: A célula vazia DEVE ter marca visível de que se escolhe ali. A linha e a coluna sob o ponteiro ou o foco DEVEM se destacar, e o cabeçalho e os nomes DEVEM ficar fixos na rolagem.
- **FR-15310**: As setas DEVEM mover o foco entre as células, e o espaço, marcar.
- **FR-15311**: A mudança por salvar DEVE se distinguir da salva, sem depender só de cor, com a contagem e o botão de desfazer. Sair da página com mudança por salvar DEVE pedir confirmação.
- **FR-15312**: Salvar DEVE usar a conferência da `248` quando alguém deixa avaliações pendentes.

**Trocar**

- **FR-15313**: Passar a presidência DEVE perguntar o que acontece com quem preside: continua como membro ou preside junto. NÃO PODE remover ninguém. Havendo mais de uma presidência, uma delas DEVE poder voltar a ser membro sem escolher outra, e substituir uma NÃO PODE alterar as demais.
- **FR-15314**: Substituir DEVE deixar escolher as atribuições que passam, e se quem sai deixa a comissão ou continua com o resto.
- **FR-15315**: Na substituição, as avaliações pendentes das Etapas escolhidas DEVEM passar pela distribuição que existe, com impedimento, exposição a parecer e agenda. As recusadas ficam sem avaliador e são ditas. As concluídas NÃO PODEM mudar.
- **FR-15316**: Remover DEVE continuar pela conferência da `248`. O painel da pessoa DEVE mostrar primeiro as opções, e abrir só a escolhida.
- **FR-15317**: Cada operação DEVE dizer a consequência antes da confirmação.

- **FR-15329**: DEVE ser possível ver só quem está sem atribuição definida, com a contagem da equipe inteira, e marcar uma Etapa inteira de uma vez, para todas menos quem preside, como na inclusão em lote.

**A prontidão**

- **FR-15318**: A prontidão DEVE vir de leitura, sem estado gravado, e trazer: presidência que conduz; Etapa com menos pessoas aptas do que o Edital pede; inscrição que ninguém da Etapa pode avaliar, por impedimento; avaliação parada; membro sem conta ou suspenso.
- **FR-15319**: Pessoa apta DEVE ser a alocada, com conta e sem suspensão. Emenda nenhuma na regra de quem conduz (227).
- **FR-15320**: Cada pendência DEVE ter a ação que a resolve, ou dizer quem resolve.
- **FR-15321**: Quem está suspenso com avaliações pendentes DEVE aparecer na prontidão com a quantidade.

**Por responsabilidade**

- **FR-15322**: A vista DEVE separar o que é do Processo, do Edital, de cada Etapa e da unidade, e dizer quem pode mudar o que a pessoa não pode.
- **FR-15323**: A alocação à conferência por Perfil DEVE continuar possível ali.

**Reaproveitar**

- **FR-15324**: DEVE oferecer Processos da unidade cuja comissão a pessoa pode gerir, e revisar pessoa por pessoa e função por função.
- **FR-15325**: Os vínculos DEVEM ser reconferidos na confirmação: conta, suspensão e Etapa de mesmo nome neste Processo. NÃO PODEM vir avaliações, decisões, papéis, conferência de documentos nem designação de formalização.

**No celular**

- **FR-15326**: Abaixo de 760 px, cada pessoa DEVE ocupar uma linha compacta, com o que faz em resumo, e abrir as Etapas sob demanda.
- **FR-15328**: O ato que o Centro de Controle e Minhas atividades pedem quando a Etapa não tem ninguém DEVE se chamar "Designar avaliadores", como o botão da página. Emenda a FR-9821 da `196`.
- **FR-15327**: A página do Processo e as demais telas DEVEM ter um caminho só, "Equipe", no lugar dos dois de antes.

## Success Criteria *(mandatory)*

- **SC-8400**: Montar três pessoas em três Etapas custa no máximo seis cliques, numa página.
- **SC-8401**: Passar um avaliador com trabalho em andamento custa no máximo quatro cliques, e nenhuma avaliação fica parada em silêncio.
- **SC-8402**: Uma equipe de 26 pessoas ocupa no máximo metade dos 7.300 px que o protótipo ocupava a 375 px.
- **SC-8403**: A leitura da página custa um número de consultas que não cresce com o tamanho da comissão.
- **SC-8404**: Nenhuma mudança por salvar se perde sem aviso.
- **SC-8405**: Quem recebe a atribuição a encontra em Minhas atividades na ação seguinte.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não.
2. **Gera pendência para Minhas atividades?** Não: a prontidão mora na página, e os atos do certame continuam onde estão.
3. **Altera um fluxo existente?** Sim: Comissão e Alocação por Etapa viram uma página.
4. **Muda tutorial ou ajuda contextual?** Sim: os textos que citam as duas telas.
5. **Pede procedimento novo?** Não. Sem migration.
