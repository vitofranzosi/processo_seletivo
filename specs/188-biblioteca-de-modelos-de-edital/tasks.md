# Tasks: Biblioteca institucional de Modelos de Edital

**Input**: Design documents from `specs/188-biblioteca-de-modelos-de-edital/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/telas.md, quickstart.md

**Tests**: pedidos pelo encaminhamento do usuário (§8). São testes unitários, de integração, de
autorização e de interface, e regressão do `023` e da `183`.

**Caminhos**: relativos a `backend/`, salvo `specs/`.

## Phase 1: Setup

- [x] T001 Confirmar a base: `make test-pg DB_NAME=ps_188` com `tests/integration/editais/test_reaproveitamento.py` verde, antes de tocar o núcleo

## Phase 2: Foundational (bloqueia todas as histórias)

- [x] T002 Extrair `copiar_versao(...)` de `reaproveitar_edital`, sem mudar o comportamento (research T-001), em `processo_seletivo/editais/application/reaproveitamento.py`
- [x] T003 Rodar a suíte do reaproveitamento (`tests/integration/editais/test_reaproveitamento*.py`, `tests/authorization/test_reaproveitamento.py`, `tests/integration/editais/test_barema.py`, `tests/unit/editais/test_regra_cpf_publicacao_e_reaproveitamento.py`) sem alterar asserção (SC-3128)
- [x] T004 Criar `ModeloDeEdital` (data-model) em `processo_seletivo/editais/models/modelos.py` e exportá-lo em `processo_seletivo/editais/models/__init__.py`
- [x] T005 Criar a migration `processo_seletivo/editais/migrations/0037_modelo_de_edital.py`, com a unicidade por `Lower(nome)`, o *check* de nome não vazio e o gatilho `BEFORE DELETE`
- [x] T006 Subir a contagem de `editais` de 36 para 37 em `tests/migrations/test_migrations.py`, com a nota da `188`
- [x] T007 [P] Criar as funções puras `caracteristicas`, `resumo_do_conteudo`, `itens_a_revisar`, `sintese_das_etapas`, `corresponde_a_busca` e `CATEGORIAS` em `processo_seletivo/editais/domain/modelos.py`
- [x] T008 [P] Testes unitários das funções puras: cada característica (FR-9015), cada categoria de revisão (FR-9032), a síntese e a busca sem acento, em `tests/unit/editais/test_modelos_de_edital.py`
- [x] T009 Acrescentar `modelo:curar` a `PAPEIS_INSTITUCIONAIS[ADMINISTRADOR_INSTITUCIONAL]` em `processo_seletivo/seguranca/acessos.py`, com o comentário do caminho das `110` e `170`

## Phase 3: User Story 2 — O curador disponibiliza (P1)

**Goal**: o registro e a curadoria.
**Independent Test**: o curador disponibiliza um modelo de Edital do Cefor, e a leitura dos oferecidos o devolve a um elaborador de outra Unidade.

- [x] T010 [US2] Serviços `disponibilizar`, `bases_elegiveis`, `oferecidos`, `obter_oferecido`, `todos_para_curadoria` e `aplicacoes_do_modelo`, com a trilha, em `processo_seletivo/editais/application/modelos.py`
- [x] T011 [US2] Testes de integração: disponibilizar fixa a vigente; nome repetido recusado; Edital em elaboração ou cancelado fora das bases; a trilha com quem e quando; o oferecido visível de outra Unidade, em `tests/integration/editais/test_modelos_de_edital.py`

## Phase 4: User Story 1 — O Elaborador parte de um modelo (P1, MVP)

**Goal**: aplicar e conferir.
**Independent Test**: um Edital vazio do `campus-a` recebe a versão-base de um modelo do Cefor, com evento próprio.

- [x] T012 [US1] `aplicar_modelo` (trava, elegibilidade, reserva, precondições, `copiar_versao`, evento `APLICAR_MODELO_DE_EDITAL` com o `detalhe`) e `conferir_modelo` (aplicação desfeita) em `processo_seletivo/editais/application/modelos.py`
- [x] T013 [US1] Testes de integração da aplicação, em `tests/integration/editais/test_modelos_de_edital.py`:
  - coleções íntegras;
  - nenhuma identidade da base;
  - entre Unidades;
  - anexo próprio;
  - idempotência;
  - substituição só com confirmação;
  - recusa inteira por regra endurecida;
  - conferência sem resíduo;
  - esquema antigo;
  - nada operacional;
  - o `detalhe` do evento.

## Phase 5: User Story 3 — O modelo evolui sem alcançar os derivados (P1)

**Goal**: editar, atualizar a versão, descontinuar e reativar.
**Independent Test**: depois de aplicar, nenhuma alteração do modelo muda o derivado, e a próxima aplicação usa a versão nova.

- [x] T014 [US3] Serviços `editar`, `atualizar_versao`, `descontinuar` e `reativar`, com a revisão e a trilha de antes e depois, em `processo_seletivo/editais/application/modelos.py`
- [x] T015 [US3] Testes em `tests/integration/editais/test_modelos_de_edital.py`:
  - a versão fixada depois de uma Retificação;
  - a atualização só para o mesmo Edital e recusada quando já é a atual;
  - revisão obsoleta;
  - descontinuado fora dos oferecidos e recusado na aplicação;
  - base cancelada fora dos oferecidos;
  - derivados intactos;
  - `delete()` e gatilho recusam.

## Phase 6: User Story 6 — Usar o modelo não abre a Unidade de origem (P1)

**Goal**: segregação.
**Independent Test**: os testes negativos respondem 404 e 403 onde a spec diz.

- [x] T016 [US6] Testes de autorização em `tests/authorization/test_modelos_de_edital.py`:
  - a curadoria sem `modelo:curar` é recusada;
  - o curador é recusado em `replace_draft`, `reaproveitar_edital` e `aplicar_modelo` sem `edital:elaborar`;
  - a aplicação sobre Edital de outro escopo responde 404;
  - o elaborador do `campus-a` recebe 404 nas páginas de gestão do Edital-base, antes e depois de aplicar;
  - o modelo descontinuado responde como inexistente.

## Phase 7: Interface — US1, US2, US3, US4 e US5

**Goal**: as telas do contrato, o quarto ponto de partida e o banner.

- [x] T017 [US5] Telas da biblioteca e do detalhe (`biblioteca`, `detalhe`) em `processo_seletivo/interface/modelos_de_edital.py`, com os templates `processo_seletivo/interface/templates/interface/modelos_de_edital.html` e `modelo_de_edital.html`
- [x] T018 [US1] Ação `aplicar` e a confirmação de substituição em `processo_seletivo/interface/modelos_de_edital.py` e `processo_seletivo/interface/templates/interface/modelo_de_edital_confirmar.html`
- [x] T019 [US2] Curadoria: `disponibilizar`, `editar`, `atualizar`, `descontinuar` e `reativar`, com o formulário em `processo_seletivo/interface/templates/interface/modelo_de_edital_formulario.html`
- [x] T020 Rotas em `processo_seletivo/interface/urls.py`, e o item "Modelos de Edital" com `pode_ver_modelos_de_edital` em `processo_seletivo/interface/navegacao.py`
- [x] T021 [US1] O quarto ponto de partida (`pode_partir_de_modelo`) em `processo_seletivo/interface/views.py` e `processo_seletivo/interface/templates/interface/compor_identificacao.html`
- [x] T022 [US4] O banner do modelo, com os itens a revisar e sem link para a base (`_origem_reaproveitada`, research T-007), em `processo_seletivo/interface/views.py` e `processo_seletivo/interface/templates/interface/compor_base.html`
- [x] T023 Rótulos legíveis dos seis eventos no dicionário da trilha em `processo_seletivo/interface/views.py`
- [x] T024 [P] Folha da tela em `processo_seletivo/interface/static/interface/telas/modelos-de-edital.css`, com regra para toda classe nova, sem `}}` nem `%}`
- [x] T025 Testes de interface em `tests/interface/test_modelos_de_edital.py`:
  - a biblioteca, a busca e o filtro;
  - o estado vazio;
  - o detalhe com e sem destino;
  - a aplicabilidade;
  - aplicar pela tela;
  - o quarto item;
  - o banner e os itens a revisar;
  - a curadoria pela tela;
  - 403 sem permissão;
  - o item da barra.
- [x] T026 Ajustar os guardiões que listam telas e itens:
  - `tests/interface/test_shell_da_gestao.py`;
  - `tests/test_vocabulario_da_composicao.py`, se a tela usar os termos dela;
  - `tests/interface/test_acessibilidade.py`;
  - a folha estática.

  Rodar cada guardião.

## Phase 8: Polish

- [x] T027 [P] Matriz de rastreabilidade `specs/188-biblioteca-de-modelos-de-edital/rastreabilidade.md`, cobrindo FR-9000 a FR-9049, SC-3120 a SC-3130 e UX-1120 a UX-1129
- [x] T028 [P] Documentação operacional: a nota de deploy do `quickstart.md`. **A nota das Novidades fica para depois do merge**: a regra de `novidades.toml` é que a nota só entra quando todos os PRs que ela cita estão na `main`
- [x] T029 Validação visual no navegador, a 1280 e a 375 px, sem violação de CSP. As capturas foram feitas no painel do navegador da sessão; o grupo `navegador` (Playwright), que gravaria arquivos, não está instalado nesta worktree
- [ ] T030 `make lint check` e a suíte inteira contra PostgreSQL, uma vez

## Dependencies

- O T002 e o T003 precedem o T012. O T004 e o T005 precedem o T010.
- O T007 precede o T010, o T012 e o T017.
- O T010 precede o T012, porque `obter_oferecido` é usado na aplicação.
- O T012 e o T014 precedem o T017 a o T022.
- O T030 é o último.

## Parallel Opportunities

- T007 e T008 junto com T004 e T005.
- T024, T027 e T028 em paralelo com T025 e T026.

## Implementation Strategy

O MVP é o T001 a o T013, mais o T017, o T018, o T020 e o T021. Com isso o elaborador aplica um
modelo pela tela. As outras fases completam a curadoria, a segregação provada e o banner. Tudo
num PR só, como as features anteriores.
