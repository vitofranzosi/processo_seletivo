# Feature Specification: A vaga e a classificação que esperam quem falta

**Feature Branch**: `claude/vagas-e-classificacao-integras`

**Created**: 2026-12-31

**Status**: autorizada pelo usuário em 31/12/2026, com condições, sobre os defeitos reproduzidos no estudo do mesmo dia.

> **Faixa de identificadores.** Abre em **FR-16900**, **SC-9900** e **UX-5400**. Os tetos medidos em 31/12/2026, em todas as worktrees, eram o requisito dezesseis mil oitocentos e dez, o critério nove mil oitocentos e quatro e a UX cinco mil trezentos e três, os três da `264`.

## Por que esta feature existe

Dois atos que não se desfazem eram aceitos cedo demais, e um empate derrubava a página do Edital. Os três foram reproduzidos em 31/12/2026, num Edital fictício de 120 inscrições, quatro listas e 40 vagas:

1. **As vagas reservadas passaram à ampla concorrência com cotistas classificados.** Classificadas as listas, e sem ninguém ter definido até onde se chama, "Definir quem ocupa cada vaga" levou as 20 vagas reservadas. Havia 47 pessoas classificadas pelas reservas. Definir de novo depois não trouxe as vagas de volta. Só acontece no Edital que declara a reversão pela quantidade que ficou sem preencher.
2. **Uma lista com 2 inscrições à espera de avaliação foi gravada sem ninguém**, declarando que ninguém concorreu. É a P-1 da `128`, que esperava decisão.
3. **Um empate na última vaga apagava "O que fazer agora".** A exceção subia crua: o Centro caía numa página sem orientação, e definir as vagas da lista reservada respondia erro interno.

## O que o usuário decidiu

- Não transferir vaga reservada enquanto houver pendência que possa alterar legitimamente quem a ocupa, **sem proibir em geral** a ocupação antes da Etapa seguinte, e sem resolver a decisão em aberto da `155` sobre quando há saldo reversível.
- A opção B da P-1 da `128`: impedir a declaração de que ninguém concorreu enquanto alguém ainda espera; preservar a classificação parcial, a lista sem inscrito e a de quem já foi eliminado, dizendo a razão certa de cada uma.
- Tratar o empate como pendência explícita, com orientação.
- Registros anteriores: só diagnóstico, sem alterar nada.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A vaga reservada espera quem ainda pode ocupá-la (Priority: P1)

Helena preside a comissão. As listas estão classificadas, e ela abre "Definir quem ocupa cada vaga no marco". A conferência deixa a ampla concorrência seguir e diz, em cada lista reservada, o que falta.

**Independent Test**: a mesma lista, da classificação à vaga cedida, pela conferência em lote e pela tela da lista.

1. **Given** listas classificadas e ninguém chamado, **When** define a ocupação da reservada, **Then** o GPS recusa, diz quantas pessoas estão classificadas e que falta definir até onde se chama.
2. **Given** parte das pessoas chamadas ainda sem resultado na Etapa seguinte, **When** define, **Then** recusa e diz quantas esperam e em qual Etapa.
3. **Given** todas decididas e vaga sobrando, **When** abre a conferência, **Then** lê quantas vagas passam à ampla e que isso não se desfaz, e a confirmação as passa, como antes.

### User Story 2 — A lista só sai vazia quando não resta ninguém (Priority: P1)

**Independent Test**: a mesma lista com gente à espera, com todos eliminados e sem inscrito.

1. **Given** três inscrições à espera de resultado, **When** classifica a lista, **Then** o GPS recusa e diz a Etapa que falta.
2. **Given** as três eliminadas, **When** classifica, **Then** grava a lista vazia, e a tela diz que as três foram eliminadas.
3. **Given** uma pessoa com resultado e duas à espera, **When** classifica, **Then** grava a classificação parcial, como antes.
4. **Given** as três eliminadas e uma com recurso sem decisão contra a eliminação, **When** classifica, **Then** o GPS recusa e diz que o recurso precisa ser julgado primeiro. Julgar não depende da lista.

### User Story 3 — O empate aparece, e o resto da página continua (Priority: P1)

**Independent Test**: um empate na última vaga, com as listas já apuradas, no Centro, na ocupação e na convocação.

### Edge Cases

- **Reversão por esgotamento, ou nenhuma.** A ocupação não move vaga ao ser definida, e não espera ninguém: defini-la cedo se corrige com outra.
- **Corte que não alimenta Etapa.** Definido até onde se chama, não há resultado posterior a esperar.
- **Quem ficou fora do corte, ou a vaga que se abre por desistência.** É a decisão em aberto da `155` sobre o saldo. Nada muda.
- **Quem já ocupa pela ampla.** Não disputa a vaga reservada, e não a segura.
- **Lista de sorteio.** Quem concorre é a relação congelada, e a pontuação das Etapas não conta. Onde há Etapa de habilitação, quem ainda pode ser habilitado, ou já foi e não está no sorteio, segura a vaga; e o sorteio que ficou para trás também.
- **Empate na ampla sem ninguém da lista reservada.** Qualquer desempate deixa a reservada como está: ela segue, com quem ocupa a ampla com certeza já descontado.
- **Convocação já feita, com o empate por resolver.** Corrigi-la continua possível.
- **Duas listas que cedem no mesmo lote.** A vaga que a primeira cede pode levar alguém da segunda à ampla. O que a segunda cederia muda, e ela é recusada para conferir de novo.
- **Marco publicado sem regra de corte.** O GPS não sabe quem ocupa. Com gente classificada, a vaga não passa. O Edital novo de sorteio não se publica mais assim (FR-752 da `046`).
- **O corte da ampla saiu, e o da lista reservada não.** Quem a ampla deixou de fora ainda espera: a faixa da própria lista pode alcançá-lo.
- **Sucessora emitida pelo desfecho de uma convocação.** Continua sem mover vaga e sem recusar.

## Requirements *(mandatory)*

- **FR-16900**: A definição de quem ocupa as vagas de uma lista reservada MUST ser recusada quando cederia vaga pelo saldo e, naquela lista, houver: inscrição que ainda pode entrar na classificação; classificação desatualizada; gente classificada sem a definição de até onde se chama, ou com ela desatualizada; pessoa chamada à Etapa seguinte sem resultado nela; ou recurso, ou reavaliação, sem resposta, contra resultado de qualquer Etapa. A recusa MUST dizer quantas pessoas e o que fazer.
- **FR-16901**: Sem cessão a fazer, ou sem pendência, a definição MUST continuar como era. A condição MUST NOT usar a faixa como critério de quem ainda pode ocupar a vaga que sobra: isso é a decisão em aberto da `155`.
- **FR-16902**: A conferência em lote, a tela da ocupação, o Centro e Minhas atividades MUST perguntar à mesma conta que grava, e MUST NOT oferecer o que ela recusa. Onde ela cederia vaga, a conferência e a tela MUST dizer quantas passam, e que isso não se desfaz, antes do botão.
- **FR-16903**: A classificação vazia MUST ser recusada enquanto alguma inscrição da lista ainda puder chegar a ela: sem resultado numa Etapa anterior, e não eliminada, ou à espera da definição de quem avança num marco anterior, ou com reavaliação determinada e não cumprida, ou com recurso sem decisão que possa devolvê-la à lista. O recurso devolve quando alcança toda Etapa que tirou a pessoa, ou, para quem só ficou além do corte, alguma Etapa que a classificação daquele corte lê. Decidido o recurso a favor da pessoa, a lista MUST esperar que o corte anterior, que ficou desatualizado, seja refeito; quando ele veio de sorteio, que a pessoa habilitada entre no sorteio. Vale para toda lista, inclusive a ampla concorrência. O recurso inadmitido, o já decidido, o de outra lista e o que não alcança o que tirou a pessoa MUST NOT segurar a lista.
- **FR-16904**: A classificação parcial, a da lista sem inscrito e a da lista em que todos já saíram MUST continuar possíveis. A tela, a conferência e o Centro MUST dizer qual das duas últimas é.
- **FR-16905**: O empate que atravessa a última vaga MUST ser recusado pelo nome, também quando está na ampla, alcança alguém da reservada e se define a reservada, e MUST NOT interromper leitura nenhuma.
- **FR-16906**: Com esse empate, nenhuma convocação nova MUST sair daquelas listas. O Centro, a ocupação e a convocação MUST mostrar quantas pessoas empataram, em que lugar, e como se resolve. O que já foi convocado segue.
- **FR-16907**: Um comando de leitura MUST listar as cessões pelo saldo e as classificações vazias gravadas com gente por decidir na data do ato, sem alterar nada e sem nome, CPF ou protocolo.

### Requisitos de experiência

- **UX-5400**: A recusa da vaga reservada MUST dizer a consequência que ela evita: passar vaga reservada para a ampla concorrência, sem volta.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| P-1 | `128` | Decidida: a opção B (FR-16903). |
| FR-4205 | `128` | A lista vazia só se emite sem ninguém à espera. |
| FR-4671 | `135` | A frase diz que ninguém **concorre** pela lista, e a nota diz por quê. |
| FR-12768 | `225` | A espera deixa de ser só a da verificação: a última frase, de que a reversão "não muda em mais nada", cai. |
| R-002 | `095` | A recusa do empate da ampla, na reservada, deixa de escapar sem nome. |

## Decisões do usuário

Tomadas em 31/12/2026, depois da revisão independente:

- O recurso ainda sem decisão segura a lista vazia quando pode devolver alguém a ela (FR-16903).
- A direção sobre o prazo de recurso em curso e o resultado provisório é não transferir a vaga reservada enquanto o recurso ainda puder mudar o resultado, **sem impedir a convocação de quem já está habilitado**. Hoje os dois atos são um só, e separá-los é trabalho próprio, fora desta entrega. Aqui, só o recurso já interposto segura a vaga.
- Nenhuma alteração retroativa. O comando só diagnostica.

Em aberto:

1. **Quando há saldo reversível**, da `155`.
2. **O que fazer com os registros anteriores** que o comando encontrar. Nenhum ato desfaz a cessão pelo saldo.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. As recusas apontam para atos que já existem.
2. **Gera pendência para Minhas atividades?** Não. O que falta já é providência de alguém.
3. **Altera um fluxo existente?** Sim: dois atos passam a esperar.
4. **Exige ajuda nova?** Não: a recusa diz o que fazer.
5. **Afeta a base de conhecimento do Assistente?** Não.

## Success Criteria *(mandatory)*

- **SC-9900**: No percurso do estudo, nenhuma vaga reservada passa à ampla antes de se definir quem avança e de a Etapa seguinte decidir quem foi chamado.
- **SC-9901**: Os testes que reproduzem os três defeitos falham no código anterior e passam no novo; os que guardam os fluxos válidos passam nos dois.
- **SC-9902**: A conferência em lote, a tela, o Centro e o comando dão a mesma resposta para a mesma lista.
- **SC-9903**: Com o empate na última vaga, o Centro mostra "O que fazer agora".
