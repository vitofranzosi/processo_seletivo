# Specification Quality Checklist: Suspensão e retomada das inscrições

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-17
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain — das onze decisões no escopo, o usuário decidiu dez nas
  duas rodadas do `/speckit-clarify` de 17/12. A `Q-SUS-10` continua aberta, mas não muda requisito:
  decide se a L-1 se cumpre com esta spec, no registro da liberação (FR-9691).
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

- **Pronta para o `/speckit-plan`** depois da segunda rodada do `/speckit-clarify` (17/12), que decidiu
  `QE-1`, `Q-SUS-2`, `Q-SUS-4`, `QE-3` e `QE-5`, todas com a recomendação.
- **Decisão contra a recomendação, em 17/12:** a `QE-4` ficou com a alternativa (c). A suspensão vem
  indisponível em produção até a G-2 da `192`, e por isso a L-1 e a L-2 passam a esperar a mesma
  decisão. A FR-9693 foi acrescentada como consequência: desligar a funcionalidade não pode retomar as
  inscrições.
- **A `Q-SUS-10` não bloqueia o plano** (conferido em § *Clarifications*, sessão de 17/12): a suspensão
  das inscrições é necessária em qualquer resposta a ela.
- **Detalhe técnico deliberado, e não vazamento:** a FR-9678 nomeia a chave `AVISOS_AOS_CANDIDATOS`,
  porque o caso-limite é o de um ambiente com ela desligada; a SC-3406 nomeia o validador de PDF/A, que é
  exigência da `178`; a FR-9683 cita gatilho e privilégio, porque é a regra de imutabilidade do
  `CLAUDE.md`. Os demais requisitos ficam em linguagem de domínio.
- **Os casos-limite viraram requisitos** (FR-9670 a FR-9679); a seção *Edge Cases* é só índice deles.
- **Contradição procurada** entre as alternativas recomendadas e a Constituição: a alternativa (b) da
  `Q-SUS-3` tensiona o Princípio II (fonte única do Cronograma), e está dito na própria decisão. A
  alternativa (C) da `Q-SUS-1` é recusada pelo Princípio IV. Nenhuma recomendação exige emenda.
- **A auditoria ainda não está na `main`** (PR #627, aberto em 17/12): o link do *Input* só resolve
  depois do merge dela.
