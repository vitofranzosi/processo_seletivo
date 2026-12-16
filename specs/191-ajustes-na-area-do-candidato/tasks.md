# Tasks: Ajustes na Área do Candidato

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/telas.md](contracts/telas.md)

**Testes**: só os arquivos da feature e os que ela toca, contra PostgreSQL (decisão do usuário em
16/12). A suíte inteira fica para o CI.

## Fase 1 — Fundação

- [x] T001 `pendencias_de_identificacao` e os rótulos novos em
  `coincidencias/application/evidencias.py` (D-001, FR-9304, FR-9322)
- [x] T002 A marca do acesso: constante e remoção em `abrir_sessao` e `encerrar`, em
  `portal/identidade.py` (D-002)

## Fase 2 — US1: entender a pendência (P1)

- [x] T003 [US1] `identificacao.html`: bloco `acao-da-pessoa` com motivo, instrução, prazo e envio;
  "Por que isso aconteceu"; estados neutros em `situacao-da-identificacao`; "Ver todas as minhas
  inscrições" (FR-9300–FR-9303, FR-9306, FR-9310–FR-9312, FR-9324)
- [x] T004 [US1] `identificacao_da_inscricao`: prazo urgente, marca do acesso no GET (D-002)
- [x] T005 [US1] `inscricoes.html`: selo e ação com o rótulo novo; o cartão pendente com o peso das
  outras pendências (FR-9304, FR-9313)
- [x] T006 [US1] `comprovante.html`: texto do link (FR-9305)
- [x] T007 [US1] `portal.css`: `acao-da-pessoa`, `situacao-da-identificacao`,
  `pendencias-de-identificacao`, `sair-pelo-cancelamento` (D-005, UX-1160)
- [x] T008 [US1] Testes: motivo, estados neutros, vocabulário e não exposição em todas as telas do
  caso (SC-3172, UX-1161), comprovante

## Fase 3 — US2: ir direto à pendência (P1)

- [x] T009 [US2] `inscricoes`: redirecionamento uma vez por acesso, `?todas=1`, bloco do topo
  (D-003, FR-9320–FR-9323)
- [x] T010 [US2] Testes: primeira abertura, segunda abertura, novo acesso, sem pendência, outro
  destino não consome, duas pendências na ordem da FR-9322, titularidade (SC-3170, FR-9325)
- [x] T011 [US2] Ajustar os testes existentes que abrem "Minhas inscrições" com pendência

## Fase 4 — US3: resolver pelo cancelamento (P2)

- [x] T012 [US3] Oferta de cancelamento na tela da pendência, só na janela da `190` (D-006,
  FR-9330–FR-9333)
- [x] T013 [US3] Testes: oferta na janela, ausência fora dela, pendência some depois do cancelamento
  (FR-9334, SC-3175)

## Fase 5 — US4 e US5: a data de nascimento (P1, P2)

- [x] T014 [US4] `meus_dados`: limites `data-minima`/`data-maxima` na data de Brasília; atributos e
  script em `meus_dados.html`, sem calendário quando somente leitura (FR-9346, FR-9348)
- [x] T015 [US4] `data.js`: máscara com cursor estável, colagem e preenchimento automático (D-007,
  FR-9340–FR-9342, UX-1163)
- [x] T016 [US5] `data.js`: calendário década → ano → mês → dia em `<dialog>`, limites, foco,
  teclado e anúncio (FR-9343–FR-9346, UX-1160, UX-1162)
- [x] T017 [US5] `portal.css`: botão e calendário, a 375 px
- [x] T018 [US4] Testes de servidor: atributos, limites, somente leitura, data aceita como hoje
- [x] T019 [US4][US5] Testes no navegador: máscara, colagem, apagar, calendário com teclado e com
  limites (SC-3173, SC-3174)

## Fase 6 — Acabamento

- [x] T020 Notas de emenda na `182` (FR-8461, UX-1041) e na `180` (UX-1000); README com a 191
- [x] T021 `ruff check` e `ruff format --check`; testes da feature; teste de citações

## Dependências

T001 e T002 antes de tudo. A US2 depende do rótulo da US1 (T005). A US3 depende do template da US1
(T003). A data (Fase 5) é independente das Fases 2 a 4.
