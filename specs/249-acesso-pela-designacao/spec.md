# Feature Specification: Acesso pela designação, e suspensão na unidade

**Feature Branch**: `claude/249-acesso-pela-designacao`, sobre a `248`

**Created**: 2026-12-30

**Status**: Implementada e mergeada em 30/12/2026 (#799)

**Input**: a proposta de [acesso pela designação](../../doc/auditoria-equipes-2026-12-30/proposta-acesso-pela-designacao.md), aprovada pelo usuário em 30/12/2026, com a suspensão por unidade como condição.

**Numeração**: `FR-15200` a `FR-15218`, `SC-8300` a `SC-8304`.

## Por que esta feature existe

Quem era designado para uma comissão ainda dependia de outra pessoa lhe conceder um papel na unidade. Sem ele, lia "Sem acesso vigente". A designação passa a bastar, enquanto dura e só para o que ela alcança. E a unidade ganha o corte que faltava: suspender alguém nela, sem afetar as outras.

## Decisões do usuário (30/12/2026)

1. A participação válida na comissão de Processo ativo fundamenta o acesso necessário à função.
2. O acesso é derivado do vínculo. Nenhum papel é concedido automaticamente.
3. Termina com a saída da comissão, o encerramento ou o cancelamento do Processo.
4. Os demais vínculos são independentes. Formalização e papéis específicos seguem as regras deles.
5. A unidade pode suspender alguém, e a suspensão prevalece sobre papéis e designações, inclusive novas.
6. A tela de Acessos explica por que cada pessoa tem acesso.

As respostas às quatro investigações pedidas estão em [research.md](research.md).

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A designação abre a porta (Priority: P1)

**Independent Test**: designar para a comissão alguém sem papel nenhum, e entrar como essa pessoa.

1. **Given** uma pessoa sem papel na unidade, **When** ela é incluída na comissão de um Processo que não terminou, **Then** ela entra e vê esse Processo e o trabalho dela.
2. **Given** essa pessoa, **When** ela procura outro Processo publicado da unidade, na lista ou pelo endereço, **Then** ele não aparece, e o endereço responde como inexistente.
3. **Given** a única comissão dela, **When** ela é removida, ou o Processo encerra ou é cancelado, **Then** ela perde o acesso na ação seguinte, com a sessão aberta.
4. **Given** duas comissões, **When** sai de uma, **Then** a outra continua como estava.

### User Story 2 — A unidade suspende, e reverte (Priority: P1)

1. **Given** alguém que atua em duas unidades, **When** uma a suspende, com motivo, **Then** ela para naquela unidade na ação seguinte e continua na outra.
2. **Given** a suspensão, **When** alguém tenta incluí-la numa comissão ou conceder-lhe papel naquela unidade, **Then** o GPS recusa e diz por quê.
3. **Given** a suspensão, **When** ela é revertida, com motivo, **Then** voltam os papéis e as comissões ainda vigentes, e só eles.
4. **Given** alguém com avaliações pendentes ou na presidência, **When** se confere a suspensão, **Then** a tela diz o que fica parado.

### User Story 3 — A tela de Acessos explica (Priority: P2)

1. **Given** a tela de Acessos da unidade, **When** ela é aberta, **Then** mostra também quem entra pela comissão, e por qual Processo.
2. **Given** uma pessoa, **When** se abre a página dela, **Then** estão ali os papéis, as comissões, as suspensões e o que cada um permite.

### Edge Cases

- **EC-1. Papel e comissão ao mesmo tempo.** Vale a soma: com qualquer papel na unidade, a leitura é a de quem tem papel.
- **EC-2. O papel é revogado e a comissão continua.** A pessoa segue entrando, só com o alcance da comissão. Para impedir, remove-se da comissão ou suspende-se.
- **EC-3. Processo em elaboração.** A designação já dá acesso; o que ainda não foi publicado continua fechado (112).
- **EC-4. Reabertura do Processo.** Não existe no GPS: encerrado e cancelado são finais. Se vier a existir, o acesso volta sozinho, porque é lido do estado.
- **EC-5. Unidade ativa suspensa.** A pessoa cai em "Sem acesso", que oferece as outras unidades.
- **EC-6. A única presidência é suspensa na unidade.** A condução passa ao Gestor, como na suspensão institucional (227).
- **EC-7. Suspensões da unidade e institucional juntas.** Cada uma tem a sua reversão. Reverter uma não reverte a outra.

## Requirements *(mandatory)*

**O acesso derivado**

- **FR-15200**: A pessoa institucional DEVE ter ator na unidade quando tiver papel vigente nela **ou** integrar comissão ativa de Processo dela que não esteja encerrado nem cancelado. Emenda a FR-3018 e a FR-3019 da `106`.
- **FR-15201**: O ator derivado só da comissão NÃO PODE ter permissão nenhuma. A autorização continua vindo do vínculo, objeto a objeto.
- **FR-15202**: O acesso derivado DEVE ser lido a cada ação, e NÃO PODE ser gravado como papel. A saída e o fim do Processo valem na ação seguinte.
- **FR-15203**: Quem entra só pela comissão DEVE alcançar somente os Processos dela, na lista, na agenda, nas buscas e pelo endereço. Os demais respondem como inexistentes, ainda que publicados.
- **FR-15204**: Escopos distintos NÃO PODEM se misturar: cada unidade derivada entra no seletor, e a troca vai à trilha.
- **FR-15205**: A entrada na trilha DEVE dizer se foi por papel ou por comissão.
- **FR-15206**: Formalização, Publicador, Julgador de recursos e os demais papéis NÃO PODEM ser derivados.

**A suspensão na unidade**

- **FR-15207**: Quem tem `acesso:gerir` na unidade DEVE poder suspender e reverter nela, com motivo. Ninguém suspende nem reverte a si mesmo; quem administra os acessos da unidade só é suspenso pelo nível institucional.
- **FR-15208**: A suspensão DEVE prevalecer sobre papel e comissão naquela unidade, e NÃO PODE alcançar outra.
- **FR-15209**: Suspensão e reversão DEVEM ser registros que não se alteram nem se excluem, com quem, quando, a unidade e o motivo, e ir à trilha.
- **FR-15210**: Enquanto durar, o GPS DEVE recusar papel novo, inclusão em comissão, presidência e designação para a formalização naquela unidade.
- **FR-15211**: A conferência da suspensão DEVE mostrar os acessos que param, as presidências e as avaliações pendentes. Nada é redistribuído sozinho.
- **FR-15212**: A reversão DEVE devolver só o que ainda estiver vigente. Emenda nenhuma na suspensão institucional da `107`, que continua como está.
- **FR-15213**: A presidência suspensa na unidade NÃO PODE contar como quem conduz (227, FR-12900), e "Quem faz o quê" DEVE marcar quem está suspenso.

**A tela de Acessos**

- **FR-15214**: A tela da unidade DEVE listar quem entra pela comissão, com o Processo e a função, e as suspensões abertas.
- **FR-15215**: A página da pessoa DEVE dizer por que ela tem acesso: cada papel, com quem o concedeu, e cada comissão, com quem a incluiu. Só alcança quem consta naquela unidade.
- **FR-15216**: O histórico da unidade DEVE incluir as suspensões e as reversões.

**O que muda na `248`**

- **FR-15217**: As telas da comissão deixam de avisar "sem acesso à unidade", que não acontece mais, e continuam a avisar quem não tem conta e quem está suspenso.
- **FR-15218**: O aviso da programação de quem avalia (179) NÃO PODE ir a quem está suspenso na unidade.

## Success Criteria *(mandatory)*

- **SC-8300**: Uma pessoa sem papel, designada, entra e chega ao trabalho dela sem nenhum ato de quem administra acessos.
- **SC-8301**: Nenhuma rota da gestão com Processo ou Edital responde a quem entra só por comissão fora dos Processos dela.
- **SC-8302**: Com a suspensão na unidade, nenhuma ação nela é aceita, e nenhuma ação em outra é recusada por causa dela.
- **SC-8303**: Encerrado o Processo, quem entrava só por ele não age mais na gestão.
- **SC-8304**: A resolução da identidade continua em duas consultas por ação.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Tira uma: conceder o papel de Integrante a cada membro. Cria outra, rara: suspender na unidade.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Sim: a designação basta para entrar.
4. **Muda tutorial ou ajuda contextual?** Sim. O papel Integrante da unidade passa a ser só para quem precisa ver os Processos publicados sem integrar comissão.
5. **Pede procedimento novo?** Uma migration (`seguranca/0004`) e a segunda passada do provisionamento, como toda tabela que só recebe inclusão.
