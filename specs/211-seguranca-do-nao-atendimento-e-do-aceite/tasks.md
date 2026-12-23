# Tasks: Segurança do não atendimento e do aceite

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[testes-de-regressao.md](testes-de-regressao.md)

**Formato**: `[ID] [P?] [US?] descrição`. Os caminhos partem de `backend/`. Os `RT-` são os casos de
regressão.

## Fase 0 — Aprovação

- [x] T001 Aprovada em 23/12/2026. A Q-4 mudou o desenho (FR-11520 a FR-11525), e a Q-5 separou as
  exigências já atendidas (FR-11508).

## Fase 1 — A leitura da resposta (base das Histórias 1, 3 e 4)

- [x] T002 `processo_seletivo/convocacao/domain/resposta.py`: a situação, pura, na ordem do
  data-model; teste de tabela em `tests/unit/convocacao/test_resposta.py` com as combinações (FR-11500 a
  FR-11505, FR-11507, FR-11508).
- [x] T003 `processo_seletivo/convocacao/application/resposta.py`: os insumos do recorte por conjunto, com
  os requerimentos vigentes numa consulta; teste de contagem com 3 e com 100 (FR-11506, FR-11558, RT-44).
- [x] T004 `tests/fixtures/`: o cenário do lote passa a pedir documentos; os testes da seção 8 que
  dependem dele continuam **verdes com o código de hoje**.

## Fase 2 — O lote (História 1, P1)

- [x] T005 [US1] Escrever RT-01 a RT-26, e ver falhar os que devem falhar.
- [x] T006 [US1] `convocacao/domain/alcance.py`: `vencidas` exclui por situação, com as razões contadas
  (FR-11510, FR-11511).
- [x] T007 [US1] `convocacao/application/fluxo.py`: prévia com o que não chegou e a relação das de fora;
  travas das inscrições e releitura no gesto (FR-11512 a FR-11514).
- [x] T008 [US1] `convocacao/domain/fundamento.py` e a trilha do desfecho (FR-11515, FR-11516).
- [x] T009 [US1] `interface/templates/interface/convocacao.html` e `views.py`: a seção, conforme
  `contracts/telas.md` (FR-11513, UX-3100, UX-3101). Classe nova tem regra na folha.

## Fase 3 — A lista de trabalho (História 3, P1)

- [x] T010 [US3] Escrever RT-37 a RT-45.
- [x] T011 [US3] `interface/andamento.py`, `_convocacao` e `_documentos`: a partição do data-model, com a
  espera só do prazo em curso (FR-11553, FR-11554).
- [x] T012 [US3] `interface/andamento.py`, `situacoes_da_convocacao`: a ordem, os textos e a providência
  nova; a chave dela entra em `antes`, de `_vaga_sem_quem_a_ocupe` (FR-11550 a FR-11552, UX-3105).
- [x] T013 [US3] `specs/196-…/matriz-de-cobertura.md` e `interface/cobertura.py`: a linha do ato novo e o
  texto da linha 72.
- [x] T014 [US3] `interface/conducao_da_convocacao.py`: passo e índice (FR-11555 a FR-11557).

## Fase 4 — O individual (História 4, P2)

- [x] T015 [US4] Escrever RT-46 a RT-53.
- [x] T016 [US4] `convocacao/domain/desfechos_cabiveis.py`, `nomes.py` e `convocacao/application/
  desfechar.py`: a recusa a quem respondeu, a declaração dos outros canais e a trilha (FR-11520 a
  FR-11523). O lote chama `registrar` sem declaração, porque só alcança quem não a exige.
- [x] T017 [US4] `interface/views.py`, `conferencia_do_texto.py` e o template da conferência: o nome do
  caso, a nota e a marca, fora dos campos que voltam ocultos (FR-11521, FR-11525, UX-3103).
- [x] T018 [US4] `convocacao/application/documentos.py` e `domain/documentos.py`: o atalho do indeferimento
  com o requerimento (FR-11524).

## Fase 5 — O aceite (História 2, P1)

- [x] T020 [US2] Escrever RT-27 a RT-36, RT-62 e RT-63.
- [x] T021 [US2] `convocacao/domain/desfechos_cabiveis.py`: `inclusao_sem_requerimento`, em `impedimento` e
  `cabiveis` (FR-11530, FR-11532 a FR-11534).
- [x] T022 [US2] `convocacao/application/desfechar.py`: a guarda, depois da dos documentos, com a leitura
  da exportação, sob as travas existentes (FR-11531, FR-11535).
- [x] T023 [US2] `interface/views.py`, `convocacao.html` e a página de documentos da pessoa: a linha do
  Requerimento, a nota do seletor e o estado pronta (FR-11536 a FR-11538, UX-3102).

## Fase 6 — O inventário (História 6, P3)

- [x] T025 [US6] `convocacao/management/commands/inventariar_desfechos_sem_lastro.py`, com RT-59 a RT-61
  (FR-11540 a FR-11542).

## Fase 7 — O rascunho (História 5, P2)

- [x] T030 [P] [US5] Escrever RT-54 a RT-58.
- [x] T031 [US5] `portal/templates/portal/`: `_resumo_documentos.html`, `_documentos.html`,
  `_ajuda_da_acao.html` e `revisao.html` (`_rascunho_fechado.html` já dizia o certo); a folha do portal, para o destaque e a
  ausência da marca (FR-11560 a FR-11563, UX-3104).
- [x] T032 [US5] Os três testes que citam o texto antigo (seção 8 dos testes).

## Fase 8 — Fechamento

- [x] T040 `seed_demo` e os cenários de treinamento: rodar num banco novo, e enviar o requerimento antes do
  aceite onde faltar.
- [x] T041 Reproduzir o cenário dos 100 pelo roteiro do [quickstart](quickstart.md); registrar números e
  capturas em `verificacao.md` (SC-5300, SC-5303).
- [x] T042 No navegador, em 375 e 1280 px: a seção, o cartão, a decisão individual e o rascunho.
- [ ] T043 Rodar o inventário em homologação e registrar o resultado (Q-1). No banco de desenvolvimento,
  nenhum caso (`verificacao.md`).
- [x] T044 `AGENTS.md`: o comando e a armadilha das fixtures. O Guia não tem tutorial que cite o lote.
- [ ] T044a Depois do merge: Visão do Sistema e a nota das Novidades, conforme
  `doc/curadoria-das-novidades.md`.
- [x] T045 `make lint check test-pg`, depois da última mudança de código.
- [x] T047 [US1] O aviso das entregas fora do GPS, antes do botão do lote (FR-11517), com RT-66. Nascida da
  análise de consistência.
- [x] T048 Os casos que a análise achou sem teste próprio: RT-25, RT-37, RT-40 e RT-43; e a medição da
  SC-5305 com 3 e com 100.
- [ ] T046 A SC-5306, com cinco pessoas. É do usuário.

## Dependências

T001 → T002 → T003 → T004 → Fases 2, 3 e 4, nesta ordem. A Fase 5 usa T003. A Fase 6 usa T002.
A Fase 7 não depende de nada além de T001.

## Fase 9: Convergência

- [x] T049 Corrigir o cabeçalho de `convocacao/application/fluxo.py`, que chamava o lote de juízo do relógio,
  per FR-11510 (contradicts)
- [x] T050 Dizer "pelo sistema" no passo da chamada vencida sem envio, per FR-11517 e FR-11555 (partial)
- [x] T051 Nomear a condição por verificar na recusa de quem está à espera da comissão, per FR-11521 (partial)
- [x] T052 Dizer na spec que a linha do Requerimento é da chamada sem desfecho, per FR-11536 (partial)

## Fase 10: Revisão de código do PR

- [x] T053 Contar como resposta o Requerimento enviado nesta chamada que um rascunho legado sucedeu, per
  FR-11501 (RT-67)
- [x] T054 Não dizer pronta a chamada nova de quem enviou o Requerimento em chamada anterior, per FR-11537 (RT-68)
- [x] T055 Ler, no inventário, o não atendimento como no dia em que foi registrado, per FR-11540 (RT-69)

## Fase 11: A auditoria do lote

- [x] T056 Exigir a conferência no registro em lote, com ou sem complemento, per FR-11518 (RT-70, RT-71)
