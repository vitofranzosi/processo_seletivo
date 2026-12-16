# Specification Quality Checklist: Comunicados do Edital

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-16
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

- **Detalhe técnico deliberado, em três lugares, e não vazamento.** A D-004 cita o mecanismo do link
  no PDF (`/URI`, anotação imprimível), porque a decisão revista de 16/12 pediu a investigação, e a
  conclusão é técnica. A G-1 cita o módulo da recusa em estado final, porque a decisão de governança
  precisa mostrar onde mora a invariante. A SC-3206 nomeia o validador de PDF/A, que é exigência da `178`.
  Os requisitos (FR-) ficam em linguagem de domínio.
- **Os casos-limite viraram requisitos** (FR-9450 a FR-9459); a seção *Edge Cases* é só índice deles.
- **Decisões de governança:** a G-1 (a exceção do Processo encerrado) foi apresentada antes da
  implementação, como a decisão de 16/12 manda, e **aprovada pelo usuário em 16/12/2026**; a FR-9432
  a encoda. A G-2 (dado pessoal exposto) continua aberta, por ser institucional e jurídica: a spec a
  desenha sem implementá-la, e ela bloqueia só a liberação em produção (L-2).
- **Contradição procurada, e não encontrada,** entre as decisões Q-COM-1 a Q-COM-12 e a Constituição.
  A tensão da Q-COM-5 é com uma invariante de spec (a FR-035 da `001`, como foi implementada), e não com
  a Constituição; por isso é G-1, e não emenda.
