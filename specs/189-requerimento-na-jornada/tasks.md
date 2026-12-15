# Tarefas — o Requerimento de Matrícula dentro da jornada

**Entrada**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md)

Formato: `[ID] [P?] [História] Descrição — requisitos`. `[P]` pode correr em paralelo (arquivo
diferente, sem dependência).

## Fase 1 — Preparação

- [x] T001 Medir a suíte do Requerimento na `main` (431 casos) como linha de base — SC-3156

## Fase 2 — Fundação (bloqueia as histórias)

- [x] T002 [US3] Injetar no domínio a inscrição encerrada e o Processo final do *na inscrição*
  (`requerimentos/domain/disponibilidade.py`) — FR-9124, FR-9125, FR-9126
- [x] T003 [US3] Ler `recebe_inscricoes` e o status do Processo em `preencher.apurar`, só para o
  requerimento raiz, e recusar na ordem Processo final → inscrição encerrada → prazo — FR-9124,
  FR-9125, FR-9127, FR-9129
- [x] T004 [US3] Frases do encerramento em `requerimentos/application/selectors.leitura` — FR-9128
- [x] T005 [US2] Extrair a conferência de versão, texto e aceite de `enviar` para função comum — FR-9117
- [x] T006 [US2] `enviar_atualizacao`: autorização, conflito pelo vigente exibido, "nada mudou",
  completude, inserção já enviada, trilha; violação da restrição de sucessor vira conflito — FR-9117,
  FR-9118, FR-9119
- [x] T007 [US2] Retirar `atualizar` e reescrever os testes que o usavam — FR-9121, SC-3153
- [x] T008 [P] [US2] Comando `diagnosticar_atualizacoes_nao_enviadas`, somente leitura — FR-9123

## Fase 3 — História 1: continuidade (P1)

- [x] T009 [US1] `portal/requerimento_na_jornada.py`: destino de volta pela Inscrição e pela
  convocação vigente — FR-9101
- [x] T010 [US1] View do Requerimento: guardar volta ao destino; enviar *na inscrição* volta à
  inscrição ancorado no cartão; *na convocação* fica no enviado; recusa pós-gravação por
  redirecionamento — FR-9102, FR-9103, FR-9104, FR-9111
- [x] T011 [US1] Template do Requerimento: volta no topo, etapas e contexto *na inscrição*, frase da
  inscrição pendente, enviado com *Voltar à sua inscrição*, rótulos de *Guardar*, frase de que só
  *Guardar* e *Enviar* gravam — FR-9105, FR-9106, FR-9107, FR-9114, UX-1141
- [x] T012 [US1] Cartão na *Sua inscrição*: estados em palavras, mensagem do ato no cartão, ação sem
  disputar com *Revisar inscrição* — FR-9108, FR-9102, UX-1142, UX-1143
- [x] T013 [US1] Revisão: Requerimento pendente entre as pendências, com caminho, sem formulário de
  envio; enviado no resumo — FR-9109
- [x] T014 [US1] Inscrição enviada: caminho para conferir o Requerimento — FR-9110
- [x] T015 [P] [US1] Sucesso com o tratamento de sucesso (`_mensagens`) — FR-9112
- [x] T016 [P] [US1] Aceite no padrão das declarações da revisão — FR-9113

## Fase 4 — História 2: atualização na tela (P1)

- [x] T017 [US2] Conferência com declaração, aceite, *Enviar atualização* e *Cancelar*; recusa com o
  que foi digitado — FR-9115, FR-9116, FR-9118
- [x] T018 [US2] Legado: *atualização iniciada e não enviada* na página — FR-9122

## Fase 5 — Testes

- [x] T019 [P] Integração: atualização atômica, concorrência, abandono, legado, e as leituras da
  convocação, do dossiê e da exportação — FR-9116 a FR-9122, FR-9131, SC-3152, SC-3153
- [x] T020 [P] Integração: disponibilidade *na inscrição*, prorrogação, Processo final, corrida,
  atualização depois do fim das inscrições — FR-9124 a FR-9129, SC-3154
- [x] T021 [P] Integração: diagnóstico somente leitura — FR-9123
- [x] T022 Tela: `Location` de guardar, enviar e enviar atualização nos dois momentos; caminho de
  volta nos cinco estados; cartão; revisão; inscrição enviada — FR-9101 a FR-9115, FR-9131, SC-3155
- [x] T023 Navegador: da vitrine ao comprovante, só por ações visíveis, a 375, 768 e 1280 px —
  FR-9130, SC-3151, UX-1142, UX-1143
- [x] T024 Navegador: convocação, guardar, enviar, cancelar a atualização e enviar a atualização —
  FR-9111, FR-9115, FR-9120, SC-3152

## Fase 6 — Specs revistas e acabamento

- [x] T025 Acréscimos na `029` (FR-372, FR-405, FR-406, FR-408, FR-410, UX-054), na `118` (FR-3752)
  e na `177` (A-1), com a redação anterior preservada
- [x] T026 Varreduras de vocabulário e de masculino genérico cobrindo os textos novos — UX-1144
- [x] T027 `make lint check test-pg`; a suíte inteira sem falha — SC-3156
- [x] T028 Capturas AS-IS × TO-BE com o roteiro da auditoria; `rastreabilidade.md` e `validacao.md`
  — UX-1145

## Dependências

Fase 2 antes das histórias. T009 antes de T010–T014. T006 antes de T017. Fases 3 e 4 antes da 5.
T027 depois de tudo; T028 por último.
