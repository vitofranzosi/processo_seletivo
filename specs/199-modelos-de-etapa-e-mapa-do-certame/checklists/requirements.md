# Specification Quality Checklist: Modelos de etapa e mapa do certame (COMP-2)

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-20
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

- **Perguntas deliberadamente abertas, e não marcadores.** `Q-COMP-1` (onde a falta de resposta
  impede) e `Q-COMP-2` (se a Etapa guarda que partiu de um modelo) são decisões do usuário, pela
  instrução da sessão; `Q-VAL-1` a `Q-VAL-8` esperam a validação com os elaboradores (decisão 7).
  Os requisitos que dependem delas dizem qual pergunta os decide (FR-10106, FR-10113, FR-10117). O
  `/speckit-plan` não deve começar pelas partes que elas condicionam antes das respostas.
- **Nomes de código citados.** `jornada()` (da `094`) e "resumo canônico" aparecem porque são o
  vocabulário que fixa a fronteira "sem regra nova" (C-14) e "Etapa igual a qualquer outra"; não são
  escolha de implementação.
- SC-3903, SC-3904 e SC-3908 se medem na sessão com a equipe; os demais, por teste.
- Q-COMP-1 e Q-COMP-2 respondidas pelo usuário em 20/12 (Clarifications). Os links para `doc/auditoria-experiencia-operacional-2026-12-17/` valem depois do merge do PR #655.
