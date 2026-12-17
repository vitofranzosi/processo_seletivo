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

- [ ] No [NEEDS CLARIFICATION] markers remain — **não cumprido, por instrução**: as decisões ficaram
  marcadas **[pendente: …]** e reunidas em § *Decisões pendentes* (seis `Q-SUS-` no escopo, cinco
  `QE-`). A instrução da sessão foi não tomar as decisões `Q-SUS-1` a `Q-SUS-11`.
- [x] Requirements are testable and unambiguous — os não marcados, já; os marcados ficam testáveis
  quando a decisão nomeada for tomada, porque cada alternativa está escrita.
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

- **Não está pronta para o `/speckit-plan`.** O próximo passo é o `/speckit-clarify`, com o usuário,
  sobre as decisões pendentes. As que mais mudam a spec, por ordem: `Q-SUS-1` (alcance sobre os demais
  atos), `Q-SUS-3` com a `QE-2` (retomada e término passado), `Q-SUS-6` (cancelamento pela titular e
  aviso às inscritas) e `QE-4` (motivo publicado × G-2 da `192`, que pode amarrar a L-1 à L-2).
- **Nenhuma decisão bloqueia a spec inteira** (conferido em § *Clarifications*, sessão de 17/12): a
  suspensão das inscrições é necessária em qualquer resposta à `Q-SUS-10`.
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
