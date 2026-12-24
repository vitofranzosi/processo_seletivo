# Tasks: A organização do pacote da formalização

**Input**: [spec.md](spec.md), [plan.md](plan.md). Caminhos a partir de `backend/`; `pkg` é `processo_seletivo`. Os testes
são exigidos pela Constituição (V). `[P]` pode correr em paralelo.

## Fase 1 — As regras e a norma

- [x] T001 Testar no Excel em português a vírgula e o ponto e vírgula, com captura (FR-12298; D-004)
- [x] T002 Emendar a FR-3677, a FR-3686, a FR-3687, a FR-3712 e a FR-3713 da `117`, preservando a redação anterior

## Fase 2 — Achar a pessoa e o documento (US1, P1)

- [x] T010 [US1] Atualizar e ampliar `tests/unit/formalizacao/test_caminhos.py`: Perfil, pessoa e arquivo; Perfil único;
  colisões; cortes; nomes hostis nos três níveis; 160 caracteres (FR-12280 a FR-12285, FR-12290 a FR-12293; SC-5953)
- [x] T011 [US1] Reescrever `pkg/formalizacao/domain/caminhos.py` (FR-12280 a FR-12285, FR-12290 a FR-12292)
- [x] T012 [US1] Ligar as pastas dos Perfis em `_ler_pessoa`, `_ler` e `_montar` de `pkg/formalizacao/application/exportar.py`
  (FR-12280, FR-12281, FR-12293, FR-12302)
- [x] T013 [US1] Trocar o nome do download avulso em `pkg/interface/views_formalizacao.py`, com teste (FR-12284)
- [x] T014 [US1] Provar em `tests/integration/formalizacao/test_exportacao.py` o pacote com dois Perfis, e a pessoa única na
  mesma pasta (FR-12281; SC-5950)

## Fase 3 — A relação e a conferência técnica (US2, P1; US3, P2)

- [x] T020 [US2] Trocar `manifesto` por `indice`, com ponto e vírgula, e gravar os dois arquivos em
  `pkg/formalizacao/infrastructure/pacote.py` (FR-12294, FR-12298)
- [x] T021 [US2] Montar as duas tabelas em `pkg/formalizacao/application/exportar.py` (FR-12295 a FR-12297, FR-12299;
  UX-3745, UX-3746)
- [x] T022 [US2] [US3] Atualizar `tests/integration/formalizacao/apoio.py` e `test_exportacao.py`: colunas, ordem sem acento,
  parcial, SHA-256 pelo caminho, nada de CPF (SC-5952)

- [x] T023 [US2] Trocar a relação por uma linha por pessoa e uma coluna por documento, em
  `pkg/formalizacao/application/exportar.py` (FR-12295, FR-12303, FR-12304; UX-3745, UX-3747; D-007)
- [x] T024 [US2] Provar em `test_exportacao.py` a matriz, o parcial, o que falta por extenso, os requisitos de mesmo nome e o
  arquivo aproveitado (FR-12303, FR-12304)

## Fase 4 — O nome do pacote (US4, P2)

- [x] T030 [US4] `nome_do_pacote` com o identificador da exportação, e o teste de dois pacotes no mesmo minuto (FR-12300;
  SC-5954)

## Fase 5 — Fecho

- [x] T040 [P] Atualizar `tests/navegador/test_jornada_da_formalizacao.py`
- [x] T041 Provar que duas exportações iguais dão entradas iguais e que o comprovante confere (FR-12301; SC-5954)
- [x] T042 [P] Escrever `rastreabilidade.md` e atualizar a da `117`
- [x] T043 `make lint check` e os diretórios tocados no PostgreSQL
- [x] T044 Gerar um pacote real, extrair, abrir a relação no Excel e registrar em `verificacao.md` (SC-5950 a SC-5952)
- [x] T045 Gerar o pacote de novo com a relação em matriz, abrir no Excel e atualizar `verificacao.md` e `exemplos/` (SC-5951)

**Dependências**: T011 antes de T012, T013, T021 e T030; T020 antes de T021. A SC-5955 é com pessoas e fica aberta (P-1).
