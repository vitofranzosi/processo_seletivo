# Specification Quality Checklist: O que eu conduzo e está com outra pessoa

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-21
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- **Sem marcadores `[NEEDS CLARIFICATION]`, e três perguntas abertas ao usuário** (`Q-MA2-1` a
  `Q-MA2-3`), com alternativas, a recomendada e o que cada uma implica, na seção *Perguntas ao
  usuário*. A spec está escrita na recomendada; os requisitos e critérios que dependem da resposta
  dizem qual (FR-10302, FR-10309, FR-10315, FR-10318, SC-4105, SC-4106). Nenhuma delas bloqueia a
  leitura do resto da spec, mas as três precisam de resposta antes do plano.
- **Dependência dura da `161`** (FR-10323): o resolvedor (FR-6906, FR-6907, FR-6916 da `161`) e o
  bloco (FR-6900 da `161`) precisam estar na `main` antes do plano. A spec cita o requisito, e não a
  função, para seguir a forma que a `161` tiver na implementação.
- **Detalhe de implementação, conscientemente**: a FR-10320 a FR-10322 e a SC-4108 falam de consultas,
  no molde da FR-9844 a FR-9847 da `196` — o custo verificado em teste é exigência da Constituição. O
  teto fica para o plano, a partir da medição.
- **Sem taxonomia nova** (D-002): o papel é o texto que o Centro já escreve; o grupo e o nome dele já
  foram decididos na `196` (`Q-MA-13`).
- **Validação com pessoas** (SC-4110): humana, não bloqueia o plano — o W1 que desenha o grupo já foi
  aprovado como referência em 17/12.
- **`/speckit-clarify` de 21/12, por decisão informada**: quatro ambiguidades de redação resolvidas
  sem decisão de produto (o complemento da MA-1 exclui o que é da pessoa e a `196` deixa de fora; a
  unidade do número no resumo; o grupo vazio; o bloco de destino sempre visível a quem conduz). As
  três `Q-MA2-` continuam com o usuário. Revalidado: 16/16 itens.
