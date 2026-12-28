# Feature Specification: O que mudou no cálculo

**Feature Branch**: `claude/229-o-que-mudou-no-calculo`

**Created**: 2026-12-27

**Status**: implementada. É o incremento 2 do [roadmap](../../doc/roadmap-classificacao-explicavel.md), que o usuário mandou seguir
em 27/12/2026. Parte da `228`.

> **Faixa de identificadores.** Esta spec abre em **FR-13100** e **SC-6700**; o teto anterior é o da `228`, FR-13062 e SC-6604.

## Por que esta feature existe

O GPS já recusa gravar um cálculo que mudou entre a conferência e o clique. Mas só dizia "o cálculo mudou": no teste de 27/12/2026,
uma nota consolidada no meio da conferência tirou uma pessoa da faixa, e a página não citou ninguém. Quem recebia a recusa voltava à
lista e tinha de achar a diferença entre 62 pessoas.

**Não muda** quem decide: a assinatura do cálculo continua recusando exatamente o que recusava. Nenhuma tabela, rota ou etapa nova.

## User Scenarios & Testing

### User Story 1: o cálculo mudou enquanto eu conferia (Priority: P1)

A presidência abre a lista. Enquanto lê, a avaliação de Nilton é consolidada. Ela segue para a conferência, ou confirma, e lê: Nilton
entrou em 25º e na faixa, pelo resultado da Etapa; Hugo caiu para 26º e saiu da faixa, porque Nilton passou à frente; outras 36
pessoas mudaram só de posição.

**Independent Test**: refazer o teste de 27/12 e ler as duas pessoas e o motivo, sem voltar à lista.

**Acceptance Scenarios**:

1. **Given** uma mudança entre a lista e a conferência, **When** a conferência abre, **Then** ela nomeia quem mudou, com o antes, o
   agora, o efeito na faixa e a causa.
2. **Given** uma mudança entre a conferência e o clique, **When** se confirma, **Then** nada é gravado, e a mesma conferência volta com
   o que mudou e pronta para confirmar o cálculo de agora.
3. **Given** o gesto que classifica todas as listas, **When** uma é recusada porque o cálculo mudou, **Then** o desfecho diz, numa
   frase, quem mudou nela.

### User Story 2: a ordem emitida ficou para trás (Priority: P2)

Um recurso muda uma nota depois de a lista ser classificada e a faixa, definida. A página diz quem trocaria de lado na faixa.

### Edge Cases

- **EC-1** Sem retrato, ou com ele adulterado: a página diz só que o cálculo mudou, como antes.
- **EC-2** A Retificação que muda a nota de todos: vinte pessoas são nomeadas, e as outras viram contagem.
- **EC-3** Nada mudou de posição nem de nota, e o cálculo é outro: a página diz isso, e se outra pessoa classificou a lista.
- **EC-4** A faixa não pode ser prevista numa das leituras: não há lado a comparar, e a página não o inventa.
- **EC-5** A faixa foi definida em mais de uma vez: a ordem desatualizada não compara lados.

## Requirements

- **FR-13100**: A página MUST nomear só quem mudou de nota, entrou, saiu, ou trocou de lado na faixa. Quem só mudou de posição MUST
  aparecer como contagem.
- **FR-13101**: Para cada pessoa nomeada, MUST dizer a posição e a nota das duas leituras, e se entra ou sai da faixa prevista.
- **FR-13102**: A diferença MUST sair de um retrato da leitura, assinado pelo servidor, que o formulário leva. O retrato MUST NOT
  decidir gravação nenhuma, e o de outra lista MUST NOT ser comparado.
- **FR-13103**: MUST dizer a causa quando um registro a explica: resultado, recurso, inscrição cancelada, eliminação, Retificação, ou
  quem passou à frente. Sem registro, MUST dizer que não sabe.
- **FR-13104**: A recusa por mudança do cálculo MUST voltar à conferência, com nada gravado, o que mudou e o cálculo de agora para
  confirmar.
- **FR-13105**: No gesto de todas as listas, a lista recusada por esse motivo MUST dizer numa frase quem mudou.
- **FR-13106**: Na ordem desatualizada, a página da lista MUST dizer o mesmo em relação ao ato vigente, com os lados da faixa definida
  sobre ele. A tabela posição a posição MUST continuar, recolhida.
- **FR-13107**: Só quem pode classificar leva o retrato.

## Success Criteria

- **SC-6700**: Refeito o teste de 27/12/2026, a página nomeia as duas pessoas e o motivo.
- **SC-6701**: O retrato de uma lista de mil pessoas não passa de 100 KB.
