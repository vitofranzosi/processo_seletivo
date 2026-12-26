# Tasks: O Requerimento de Matrícula no setor da formalização

`pkg` = `backend/processo_seletivo`; `t` = `backend/tests`.

## Fase 1 — O documento

- [x] T001 [US2] Testar o PDF: campos, os três dados fora, não informado, igual byte a byte, em
  `t/unit/requerimentos/test_documento.py` (FR-12320 a FR-12324)
- [x] T002 [US2] Criar `pkg/requerimentos/infrastructure/documento.py`
- [x] T003 [US2] Exemplar em `t/pdfa/exemplares.py` e a contagem do lote (FR-12324)

## Fase 2 — A escolha e o conjunto

- [x] T010 [US1] Testar a opção, a definição anterior e a leitura em lote em
  `t/integration/formalizacao/test_requerimento.py` (FR-12310 a FR-12313, FR-12330, FR-12333)
- [x] T011 [US1] Identificador, origem e frases em `pkg/formalizacao/domain/nomes.py`; opção em `definir.py`
- [x] T012 [US2] `pkg/formalizacao/application/requerimento.py` e o documento em `conjunto.py` (FR-12330, FR-12333)
- [x] T013 [US2] Resumo e frase em `exportar.py` (FR-12332, FR-12334, FR-12336)
- [x] T014 [US3] A razão da volta em `situacao.py` (FR-12335)
- [x] T015 [US2] A trilha do Edital em `pkg/auditoria/selectors.py` (FR-12340)

## Fase 3 — As telas

- [x] T020 [US1] A opção, o aviso e o atalho em `formalizacao_definicao.html` e `views_formalizacao.py` (FR-12312, FR-12313)
- [x] T021 [US2] O sinal, a página da pessoa e a nota (FR-12331, FR-12332, FR-12337, UX-3750 a UX-3752)
- [x] T022 [US2] Permissões e vazamento em `t/integration/formalizacao/test_requerimento.py` (FR-12331, SC-5960, SC-5961)

## Fase 4 — Fechamento

- [x] T030 Emendar a `117`, a `029` e a `218`, com a redação anterior preservada
- [x] T031 Medir 40 pessoas (SC-5964) e conferir no navegador a 1280 e 375 px
- [x] T032 Rastreabilidade, verificação, README e `AGENTS.md`; `make lint check` e os diretórios tocados

**Dependências**: T002 antes de T012; T011 antes de T012 a T015; a fase 3 depois da 2.
