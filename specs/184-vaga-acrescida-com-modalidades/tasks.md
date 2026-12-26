# Tasks: Vaga acrescida em Perfil com modalidades

**Input**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: pedidos — o usuário pediu validação em ambiente isolado dos nove cenários do `quickstart.md`.
Rodar com `DB_NAME=ps184` contra PostgreSQL.

**Escopo**: incremento A (US1 a US5). O incremento B (US6) está na fase final, como tarefas abertas.

## Phase 1: Setup

- [x] T001 Ambiente isolado: `uv sync --extra dev` e banco `ps184` no `backend/` (sem `.env`; variáveis na linha de comando)

## Phase 2: Foundational

- [x] T002 Contas puras da sequência (consumidas, próximas, recorte da posição, devolvidas, conflitos, prefixo) em `backend/processo_seletivo/ocupacao/domain/sequencia.py`
- [x] T003 [P] Testes de unidade das contas, incluindo a tabela da conferência 1, em `backend/tests/unit/ocupacao/test_sequencia.py`
- [x] T004 Modelos `SequenciaDeConvocacao`, `HistoriaExternaRegistrada` e colunas `lote`, `posicoes`, `fato_em`, `sequencia` em `AcrescimoDeVagas`, em `backend/processo_seletivo/ocupacao/models.py`
- [x] T005 Modelo `RegistroDeChamadaExterna` em `backend/processo_seletivo/convocacao/models.py`
- [x] T006 Migrations com gatilho append-only em `backend/processo_seletivo/ocupacao/migrations/0006_sequencia_de_convocacao.py` e `backend/processo_seletivo/convocacao/migrations/`
- [x] T007 Três tabelas em `TABELAS_APPEND_ONLY` em `backend/processo_seletivo/seguranca/papeis.py`; contagens e gatilhos em `backend/tests/migrations/test_migrations.py`; o "78" do `AGENTS.md`
- [x] T008 Nomes das recusas e causas novas em `backend/processo_seletivo/ocupacao/domain/nomes.py`
- [x] T009 Concomitância conta os acréscimos da ampla (`ocupantes_da_ampla` com saldo da linha geral e delta opcional), congelamento `acrescimosDaAmplaLidos` na emissão e causa de obsolescência na `UNION` de `_registros_posteriores`, em `backend/processo_seletivo/ocupacao/application/selectors.py` e `emissao.py` (FR-8613)
- [x] T010 [P] Regressão da concomitância — vagas publicadas sem acréscimo dão o número de antes; titular da ampla por vaga acrescida sai da reservada; reservada fica obsoleta pelo acréscimo da ampla — em `backend/tests/integration/ocupacao/test_acrescimo_no_perfil.py` (classe `TestAConcorrenciaConcomitante`)
- [x] T011 Selector `chamadas_do_perfil` em `backend/processo_seletivo/convocacao/application/selectors.py`

## Phase 3: User Story 1 — transcrever a sequência (P1)

**Independent Test**: registrar pela interface uma sequência de cinco posições com fundamento e lê-la na ocupação.

- [x] T012 [US1] `previa_da_transcricao` e `transcrever_sequencia` (com substituição que preserva consumidas e reversão transcrita) em `backend/processo_seletivo/ocupacao/application/sequencia.py`
- [x] T013 [US1] `sequencia_vigente(edital, perfil_id)` e leitura para a tela (posições por extenso, consumidas, próxima livre) em `backend/processo_seletivo/ocupacao/application/sequencia.py`
- [x] T014 [US1] Reversão transcrita como segunda fonte de `_declaracao` em `backend/processo_seletivo/ocupacao/application/emissao.py` (FR-8611, T-009)
- [x] T015 [US1] Rota, view, conferência e template da transcrição em `backend/processo_seletivo/interface/views_da_sequencia.py`, `urls.py`, `templates/interface/ocupacao_sequencia.html`
- [x] T016 [US1] Bloco "Sequência de convocação" na ocupação e a recusa UX-1083 em `backend/processo_seletivo/interface/templates/interface/ocupacao.html` e `views.py` (`_com_o_acrescimo`)
- [x] T017 [P] [US1] Testes de integração da transcrição (recusas da tabela de `contracts/atos.md`, permissão, idempotência) em `backend/tests/integration/ocupacao/test_acrescimo_no_perfil.py` (classe `TestATranscricao`)

## Phase 4: User Story 2 — acrescentar vagas pelo Perfil (P1)

**Independent Test**: acrescentar 5 vagas e convocar o titular de cada recorte destinado.

- [x] T018 [US2] `previa_do_acrescimo_no_perfil` (conferência da sequência contra o quadro **vigente** — posição livre que nomeia linha removida por Retificação recusa —, destinação, alcançados, conflitos D-007, frase D-009, assinatura) em `backend/processo_seletivo/ocupacao/application/acrescimo_do_perfil.py`
- [x] T019 [US2] `acrescentar_vagas_no_perfil` (lote, emissão da ampla primeiro, pendências por recorte, trilha) no mesmo arquivo
- [x] T020 [US2] View e conferência do acréscimo do Perfil em `backend/processo_seletivo/interface/views_da_sequencia.py` e `templates/interface/ocupacao_acrescimo_no_perfil.html`
- [x] T021 [P] [US2] Integração: únicos e sucessivos (SC-3001), desistência sem posição (FR-8610), cotista na ampla antes de chamada, conflito D-007, acréscimo sem relação segue, CA-15, `ENCERRA`, recorte destinado sem ordem recusa nomeando-o, repetição e prévia vencida, Perfil só geral inalterado, orçamento de consulta constante em acréscimos e posições (SC-3005), em `backend/tests/integration/ocupacao/test_acrescimo_no_perfil.py`

## Phase 5: User Story 3 — a vaga sem candidato (P2)

- [x] T022 [US3] Frase da falta de candidato (reversão declarada, transcrita ou D-009 pendente) na prévia, em `acrescimo_do_perfil.py`
- [x] T023 [P] [US3] Integração: PcD vazia sem reversão fica faltando; com reversão transcrita, a apuração seguinte é pendente e a emissão pela tela cede; posição não é devolvida, em `backend/tests/integration/ocupacao/test_acrescimo_no_perfil.py`

## Phase 6: User Story 4 — desfazer o lote (P2)

- [x] T024 [US4] `previa_do_desfazimento_do_lote` e `desfazer_lote` em `acrescimo_do_perfil.py`
- [x] T025 [US4] View, conferência e lista dos lotes na ocupação em `views_da_sequencia.py` e templates
- [x] T026 [P] [US4] Integração: desfazer anterior com atos posteriores preservados; reuso da posição; trava por recorte, em `backend/tests/integration/ocupacao/test_acrescimo_no_perfil.py`

## Phase 7: User Story 5 — a história externa (P2)

- [x] T027 [US5] `registrar_historia` e as recusas `historia_externa_pendente`/`historia_ja_registrada` com `fato_em` em `sequencia.py` e `acrescimo_do_perfil.py`
- [x] T028 [US5] `registrar_chamada_externa` em `backend/processo_seletivo/convocacao/application/externa.py` (pelo `convocar` com gancho; parâmetro de marca do pedido em `convocar.py`; a trilha cita a data original e o documento)
- [x] T029 [US5] Tela da chamada externa em `views_da_sequencia.py` e `templates/interface/convocacao_chamada_externa.html`, com link na convocação do recorte
- [x] T030 [P] [US5] Integração: data original × registro, prazo, não atendimento aceito, nada enviado, duplicação recusada, em `backend/tests/integration/ocupacao/test_acrescimo_no_perfil.py` (classe `TestAChamadaExterna`, para reusar o cenário)

## Phase 8: Polish

- [x] T031 FR-8625: frase de `reserve_only_with_reserved_lines` em `backend/processo_seletivo/editais/domain/validation.py`, e os testes que a citam
- [x] T032 [P] Testes de interface (rotas, CSP, botões com número, permissão) em `backend/tests/interface/test_acrescimo_no_perfil.py`
- [x] T033 Folha da tela para as classes novas (guardião de acessibilidade) e inventário de negativas para `Http404` novo
- [x] T034 `rastreabilidade.md` com cada FR do incremento A e o teste que o cobre
- [x] T035 `ruff check` e `ruff format --check`; `manage.py makemigrations --check`; diretórios de ocupação, convocação, interface e contratos contra PostgreSQL; depois a suíte inteira, sozinha

## Phase 9: Incremento B — a sequência publicada (US6)

- [x] T036 [US6] Degrau 27 do esquema (`SCHEMA_VERSION`, `DEGRAUS_DE_PERFIL`, `PERFIL_PUBLICADO`, OpenAPI) e guardiões de versão
- [x] T037 [US6] Modelo relacional no Perfil e as quatro travessias da etapa Perfis
- [x] T038 [US6] Verificação de publicação (FR-8629) e Revisão
- [x] T039 [US6] Documento: Perfil único, consolidado, redação versionada; apresentação HTML
- [x] T040 [US6] Contrato de mutabilidade e tela da Retificação (FR-8631) — *concluída pela `225` em 26/12/2026: corrigir e retirar pela tela; nascer continua pela transcrição (`research.md`, T-017)*
- [x] T041 [US6] `sequencia_vigente` lê a publicada antes da transcrita, e a transcrição é recusada (FR-8630)

## Dependencies

T002–T011 antes de tudo; US1 antes de US2 (a sequência); US3 e US4 sobre US2; US5 sobre US1 e US2; Polish no
fim. Incremento B depende de T013.

## Parallel

T003, T010, T017, T021, T023, T026, T030, T032 são arquivos de teste independentes.

## Implementation Strategy

MVP = Phases 2–4 (transcrever e acrescentar), que já destravam o 98/2026 se ninguém foi convocado fora.
Depois US4, US3, US5, Polish. O incremento B em entrega própria.
