# Feature Specification: Uma vaga por pessoa no curso

**Feature Branch**: `claude/vigorous-feynman-1d77f9`, sobre a `main` em `2e4eab76`

**Created**: 2026-12-24

**Status**: Decidida pelo usuário em 24/12/2026, com o comportamento medido à vista. Implementada nesta branch.

**Input**: a mesma pessoa, aceita na lista reservada e na ampla do mesmo curso, ocupa uma vaga em cada lista. Das três
saídas que não dependem da resposta institucional (avisar, recusar o segundo aceite, recusar a segunda chamada), o usuário
escolheu **recusar a segunda chamada**.

> **Faixa de identificadores.** Esta spec abre em **FR-12500**, **SC-6100** e **UX-3800**. O teto medido em 24/12/2026, em
> todas as branches e worktrees da máquina, era o requisito doze mil quatrocentos e setenta e um, o critério seis mil e nove e a
> diretriz três mil setecentos e cinquenta e dois. As pastas `218` a `222` existem em outras branches.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma decisão de
> outra feature é citada pelo assunto.

## Por que esta feature existe

Quem se inscreve na reserva concorre também à ampla. A `016` cuida do caso em que as duas listas são apuradas juntas: quem
ocupa pela ampla não conta na reservada. Falta o caso em que as duas chamadas vêm em momentos diferentes. Ana aceita a vaga da
PPI; depois abre uma vaga na ampla, a comissão chama Ana por ela, e o aceite é registrado também ali.

Medido em 24/12/2026, na `main` em `2e4eab76`, com uma vaga na ampla e uma na PPI:

- Ana ocupa as duas vagas, em qualquer ordem, também com as duas chamadas em aberto e os aceites no mesmo instante. Nada
  recusa nem avisa.
- Havendo outra pessoa na fila da PPI, Carla, a tela passa a dizer "0 a ocupar" e, ao mesmo tempo, "1 titular a convocar". Se
  Carla aceita, a PPI fica com dois aceites para uma vaga e mostra 1 ocupada. **O GPS passa Ana para a ampla sem ato
  nenhum**, o que o usuário recusou ao tratar da prevalência na `184`.
- Recusar só depois do primeiro aceite não basta: com as duas chamadas em aberto, o caso volta.

**A norma diz que são duas listas, e não duas vagas** (Resolução CS nº 10/2017, arts. 1º e 2º, § 2º). Ela não diz em qual das
duas a pessoa fica quando a segunda chega depois. A pergunta à instituição está no estudo da aptidão por lista, de 24/12/2026.

### O que esta spec cobre, e o que fica fora

**Cobre** a recusa da segunda chamada, por todos os caminhos que convocam; a recusa do segundo aceite, para os pares de
chamadas que já existam; e o que a tela da convocação diz a quem conduz.

**Fica fora:**

- **em qual lista a pessoa fica**, que espera a instituição. Nada aqui move ninguém de lista;
- **a dupla ocupação já gravada**: os dois aceites continuam como estão, e a comissão os resolve caso a caso;
- **a vaga que chega à ampla por reversão da reserva.** Se a PcD cede vagas à ampla, Ana, aceita na PPI, pode passar a contar
  como titular da ampla sem chamada nem aceite. Esta spec impede que ela seja chamada ali, mas a contagem continua a incluí-la nas
  duas. A `184` já recusa o caso análogo no acréscimo de vagas;
- **o alcance do indeferimento** de quem tem aceite noutra lista, que o usuário decidiu em separado e terá spec própria.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Quem já tem vaga ou chamada por uma lista não é chamado por outra (Priority: P1)

A comissão tenta chamar Ana pela ampla. Ana já foi aceita pela PPI, ou tem a convocação da PPI em aberto. O GPS recusa antes
do botão de confirmar, e diz quem, por qual lista, desde quando e o que dá para fazer.

**Why this priority**: é a decisão do usuário. Sem ela, a dupla ocupação continua possível.

**Independent Test**: aceitar a pessoa numa lista, tentar chamá-la pela outra e ver a recusa, sem convocação gravada.

**Acceptance Scenarios**:

1. **Given** Ana aceita na PPI e uma vaga aberta na ampla, **When** a comissão a chama pela ampla, **Then** o GPS recusa, nomeia
   a PPI e a data do aceite, e nada é gravado.
2. **Given** Ana com convocação da PPI em aberto, **When** a comissão a chama pela ampla, **Then** o GPS recusa e pede o desfecho
   daquela convocação antes.
3. **Given** Ana com convocação da ampla em aberto, como suplente, **When** a comissão a chama pela PPI, **Then** o GPS recusa.
   Registrado o aceite na ampla, a próxima pessoa da PPI pode ser chamada.
4. **Given** Ana indeferida na PPI, **When** a comissão a chama pela ampla, **Then** a convocação é registrada.
5. **Given** duas pessoas da comissão chamando Ana ao mesmo tempo, uma por lista, **When** as duas confirmam, **Then** só uma
   convocação é gravada.
6. **Given** a convocação da ampla de Ana em aberto e um aceite dela na PPI anterior a esta feature, **When** a comissão corrige o
   prazo da convocação da ampla, **Then** a correção é aceita.

---

### User Story 2 - A fila não para em silêncio (Priority: P1)

Com Ana à frente na ampla e sem poder ser chamada, quem conduz precisa saber por que e como chamar Bruno, o seguinte. A
passagem à frente continua sendo ato de quem conduz, com registro: o GPS não pula Ana sozinho.

**Why this priority**: sem isso, a recusa troca um defeito por uma vaga parada que ninguém sabe destravar.

**Independent Test**: com Ana à frente e bloqueada, abrir a convocação da ampla, ler o motivo e chamar Bruno com a precedência
declarada.

**Acceptance Scenarios**:

1. **Given** Ana à frente na fila da ampla, aceita na PPI, **When** a tela abre, **Then** a fila diz ao lado do nome dela que já foi
   aceita pela PPI, e explica como chamar a pessoa seguinte.
2. **Given** a mesma fila, **When** a comissão chama Bruno sem marcar a precedência, **Then** a recusa nomeia Ana e diz que ela não
   pode ser chamada por esta lista.
3. **Given** a mesma fila, **When** a comissão marca a precedência, **Then** Bruno é convocado, e a trilha registra que passou à
   frente.
4. **Given** três titulares a convocar, a segunda delas bloqueada, **When** o gesto dos titulares é conferido, **Then** ele alcança só a
   primeira, para na segunda e diz por quê.

---

### User Story 3 - O segundo aceite também é recusado (Priority: P2)

Pares de chamadas em aberto gravados antes desta feature continuam existindo em homologação. Registrado o primeiro aceite, o
segundo é recusado.

**Why this priority**: é proteção para o que já existe. Daqui em diante, a US1 não deixa o par nascer.

**Independent Test**: com um par de chamadas em aberto, registrar um aceite e tentar o outro.

**Acceptance Scenarios**:

1. **Given** as duas convocações em aberto e o aceite registrado numa, **When** a comissão registra o aceite na outra, **Then** o GPS
   recusa, nomeia a lista e a data do primeiro, e a ocupação não muda.
2. **Given** o mesmo par, **When** a página da pessoa abre na segunda lista, **Then** o aceite não é oferecido, e a nota diz por quê.
3. **Given** o mesmo par, **When** os dois aceites são confirmados no mesmo instante, **Then** só um é gravado.
4. **Given** o mesmo par, **When** a comissão registra a desistência, **Then** ela vale para o curso, como a `208` definiu.

### Edge Cases

- **Só sobrou Ana na fila da ampla.** A vaga espera. O GPS não oferece outra saída, porque dizer que a lista esgotou seria decidir
  que ela não vai para a ampla.
- **Ana é reabilitada por recurso** e está no topo da fila da ampla, aceita na PPI. A recusa vale do mesmo jeito. A `019` não deixa
  passar à frente de quem foi reabilitado nem com justificativa; Ana, que não pode ser chamada ali, não segura a fila, e a pessoa
  seguinte é chamada com a precedência declarada.
- **Depois de Ana só há quem foi reclassificado.** Vale o mesmo: a espera pelo último suplente não a inclui.
- **A outra convocação foi corrigida.** Conta a vigente, e não a sucedida.
- **O aceite foi sucedido por indeferimento ou inércia.** Ele deixa de impedir.
- **A chamada feita fora do sistema** (`184`) segue a mesma regra, que já era a dela.

## Requirements *(mandatory)*

### A segunda chamada

- **FR-12500**: Uma convocação nova MUST ser recusada quando a mesma inscrição tiver, por outra lista do mesmo Perfil, convocação
  vigente em aberto ou com aceite ou regularização vigente.
- **FR-12501**: A recusa MUST valer para a chamada individual, para a chamada para regularizar, para o gesto dos titulares e para a
  chamada feita fora do sistema, pela mesma regra.
- **FR-12502**: A correção de uma convocação já registrada MUST NOT ser recusada por esta regra.
- **FR-12503**: A convocação de outra lista encerrada por indeferimento, desistência, não atendimento, inércia ou reclassificação
  MUST NOT impedir a chamada por esta regra. As regras próprias de cada desfecho continuam.
- **FR-12504**: A recusa MUST dizer a pessoa, a lista, a situação e a data, e o que quem conduz pode fazer. MUST NOT dizer nem supor em
  qual lista a pessoa deve ficar.
- **FR-12505**: A conferência que antecede a confirmação MUST aplicar a mesma verificação do registro, e o registro MUST repeti-la com
  o Processo travado.

### A fila

- **FR-12506**: O gesto dos titulares MUST parar na primeira pessoa que esta regra impede, nomeá-la e dizer o motivo. As anteriores
  MUST continuar podendo ser convocadas no mesmo ato.
- **FR-12507**: A pessoa impedida MUST continuar na fila, na posição dela, e o sistema MUST NOT pulá-la por conta própria. Chamar quem
  vem depois MUST exigir a precedência declarada, com o registro que a FR-267 da `019` já pede. A pessoa impedida MUST NOT segurar
  a vez de quem foi reclassificado nem, sendo reabilitada, a de toda a fila.
- **FR-12508**: A recusa por falta de precedência MUST nomear quem está à frente e não pode ser chamado por causa desta regra.

### O segundo aceite

- **FR-12510**: O aceite e a regularização MUST ser recusados quando a mesma inscrição tiver aceite ou regularização vigente em outra
  lista do mesmo Perfil. A recusa MUST nomear a lista e a data.
- **FR-12511**: A FR-12510 MUST valer também para o aceite que sucede outro desfecho.
- **FR-12512**: Os outros desfechos MUST continuar como estão, inclusive o alcance da desistência.
- **FR-12513**: O formulário do desfecho MUST NOT oferecer o aceite nem a regularização que a FR-12510 recusa, e MUST dizer por quê, com
  a frase da recusa.

### O que já existe

- **FR-12520**: Nenhuma convocação, desfecho, efeito ou apuração já gravado MUST mudar por esta feature.

### Diretrizes de interface

- **UX-3800**: Na fila da convocação, ao lado do nome de quem está impedido, o texto MUST dizer a situação e a lista: "com aceite pela
  lista …" ou "com convocação em aberto pela lista …".
- **UX-3801**: Quem está impedido MUST NOT ser opção no seletor de quem convocar.
- **UX-3802**: Com alguém impedido à frente, a seção MUST dizer, antes do formulário, como chamar a pessoa seguinte.
- **UX-3803**: O índice "Neste recorte, agora" MUST NOT mandar chamar, como próxima da fila, quem não pode ser chamado.

## Success Criteria *(mandatory)*

- **SC-6100**: Em nenhuma ordem de chamadas e aceites feita depois desta feature a mesma inscrição fica com aceite em duas listas do
  mesmo Perfil, inclusive com atos simultâneos.
- **SC-6101**: Quem conduz descobre, sem sair da tela da convocação, por que a pessoa à frente não pode ser chamada e como chamar a
  seguinte.
- **SC-6102**: A tela da convocação faz um número fixo de consultas a mais, qualquer que seja o número de pessoas.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Uma: com a pessoa impedida à frente, decidir se chama a seguinte ou se espera a
   instituição.
2. **Gera pendência para Minhas atividades?** Não. A vaga sem chamada já é contada, e continua.
3. **Altera um fluxo existente?** Sim, o de convocar, só onde a mesma pessoa está em duas filas do curso.
4. **Muda tutorial ou ajuda contextual?** Não. A própria tela diz por que e como seguir.
5. **Pede procedimento novo?** Sim, um acerto com a equipe: o que escrever como fundamento ao passar à frente nesse caso.

## Assumptions

- **O curso é o Perfil**, como na desistência da `208`: uma vaga por inscrição em cada Perfil, qualquer que seja o marco.
- **A recusa não é neutra**, e o usuário a escolheu sabendo disso: enquanto a instituição não responde, a pessoa fica na lista em que
  foi chamada primeiro. A resposta pode pedir um ato de passagem para a ampla, que esta spec não cria.
