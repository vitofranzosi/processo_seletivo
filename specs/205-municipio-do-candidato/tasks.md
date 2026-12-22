# Tasks: Município do candidato na inscrição

**Input**: Design documents from `specs/205-municipio-do-candidato/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: incluídos. A Constituição (V) os exige para regra de domínio, autorização, imutabilidade e dado
pessoal.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivo diferente, sem dependência pendente)
- **[Story]**: a história da spec a que a tarefa serve (US1 a US5)

## Phase 1: Setup

- [X] T001 Conferir na `main` a versão do conteúdo publicado e as migrations de `processos` e `inscricoes`; se a `204` tiver entrado, usar a versão seguinte (R-002)
- [X] T002 Gerar `backend/processo_seletivo/shared/static/shared/municipios.json` a partir da lista do IBGE, na forma do data-model, com a fonte e a data anotadas em `backend/processo_seletivo/shared/municipios.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: o que todas as histórias leem.

- [X] T003 [P] Testes em `backend/tests/unit/shared/test_municipios.py`: 27 estados, 5.571 municípios, nenhum nome normalizado repetido no mesmo estado, busca sem acento, caixa nem espaço repetido, "Bom Jesus" em estados diferentes, e nome fora da lista devolvendo nada
- [X] T004 Implementar `backend/processo_seletivo/shared/municipios.py`: leitura única por processo, estados por extenso, busca por estado e nome (FR-10913)
- [X] T005 [P] Testes de unidade de `onde_se_pergunta` e da frase publicada, nas combinações da tabela "Onde se pergunta" do contrato, em `backend/tests/unit/editais/test_residencia.py`
- [X] T006 Implementar `backend/processo_seletivo/editais/domain/residencia.py` (R-010)

**Checkpoint**: T003 e T005 passam.

---

## Phase 3: User Story 1 — Pedir o município na composição do Edital (Priority: P1)

**Goal**: a escolha é gravada, revista, publicada e protegida.

**Independent Test**: compor, publicar e ler a escolha na Revisão e no PDF, sem inscrição.

- [X] T007 [P] [US1] Testes do comando em `backend/tests/integration/editais/test_solicitar_municipio.py`: permissão, outro escopo, fora de elaboração, revisão obsoleta, trilha na mudança, silêncio no mesmo valor, e sobrevivência à gravação das outras etapas (FR-10903, FR-10904)
- [X] T008 [P] [US1] Teste do degrau em `backend/tests/contract/`, no molde de `test_elevacao_degrau_29.py`: acervo anterior lido como `false`, conteúdo gravado e resumo intactos; a fixture `snapshot_publicado.json` fica como está, porque é acervo da versão 12 (FR-10905, SC-4705)
- [X] T009 [P] [US1] Testes da tela em `backend/tests/interface/test_compor_municipio.py`: padrão "Não", gravação de "Sim", somente leitura, escolha disponível com o Requerimento nos três estados, e recusa que devolve o digitado (FR-10900, FR-10901, FR-10902, FR-10919, UX-2603)
- [X] T010 [P] [US1] Testes do documento em `backend/tests/unit/publicacoes/test_municipio_no_documento.py`: as duas frases do contrato e nenhuma com "Não" (FR-10906)
- [X] T011 [US1] Coluna `solicita_municipio` em `backend/processo_seletivo/processos/models.py` e a migration; ajustar o guardião que conta migrations por app, se acusar
- [X] T012 [US1] Comando em `backend/processo_seletivo/editais/application/residencia.py` (R-003)
- [X] T013 [US1] Emitir a chave em `backend/processo_seletivo/publicacoes/application/publish_edital.py`, subir `SCHEMA_VERSION` em `backend/processo_seletivo/shared/canonical.py` e acrescentar o degrau em `backend/processo_seletivo/publicacoes/domain/elevacao.py`
- [X] T014 [US1] Declarar a chave não retificável, com a razão da D-007 da spec, em `backend/processo_seletivo/editais/domain/mutabilidade.py`; nomeá-la em `backend/processo_seletivo/publicacoes/domain/alteracoes.py`; testar a recusa do acréscimo, da troca e da remoção em `backend/tests/integration/editais/test_solicitar_municipio.py` (FR-10907)
- [X] T015 [US1] Conferir o tipo do valor na publicação, em `backend/processo_seletivo/editais/domain/validation.py`
- [X] T016 [US1] Escrever a frase no documento, em `backend/processo_seletivo/publicacoes/infrastructure/pdf.py` e `apresentacao.py`, conferindo os casos em que a seção da inscrição só existe por causa dela
- [X] T017 [US1] Seção "Município do candidato" em `backend/processo_seletivo/interface/templates/interface/compor_inscricao.html`, com leitura em `forms.py` e gravação em `views.py` antes do rascunho, e o rótulo da operação no Histórico
- [X] T018 [US1] Linha na Revisão e caminho de correção, em `backend/processo_seletivo/interface/revisao.py` e no mapa de caminhos de `views.py` (FR-10908)
- [X] T019 [US1] Classificar a chave no assistente, em `backend/processo_seletivo/duvidas/domain/cobertura.py`, e levar a frase à fonte da pergunta livre, em `fontes.py`

**Checkpoint**: T007 a T010 passam; um Edital com "Não" publica documento igual ao de antes.

---

## Phase 4: User Story 2 — Informar onde moro sem perder tempo (Priority: P1)

**Goal**: a pergunta em "Sua inscrição", conferida, congelada e reaproveitada.

**Independent Test**: num Edital com "Sim", enviar uma inscrição com cada espécie de resposta.

- [X] T020 [P] [US2] Testes do domínio em `backend/tests/unit/inscricoes/test_residencia.py`: as três espécies, município fora da lista, estado sem município, estado desconhecido, e município descartado nas espécies sem ele (FR-10912, FR-10913)
- [X] T021 [P] [US2] Testes do ciclo em `backend/tests/integration/inscricoes/test_residencia_na_inscricao.py`: rascunho sem resposta aceito, envio recusado com `residence_required`, valor ignorado quando o Edital não pergunta, restrição do banco, enviada e cancelada imutáveis também por escrita direta (FR-10916, FR-10917, FR-10918)
- [X] T022 [P] [US2] Testes do portal em `backend/tests/integration/portal/test_residencia_no_portal.py`: campos na ordem do contrato, finalidade antes deles, recusa que mantém o digitado e o resto da página, revisão, origem do preenchimento, e página igual à de antes com "Não" (FR-10911, FR-10914, FR-10936, UX-2601, UX-2602, SC-4702)
- [X] T023 [US2] Quatro colunas e a restrição em `backend/processo_seletivo/inscricoes/models.py`, com a migration
- [X] T024 [US2] Leitura e conferência da resposta em `backend/processo_seletivo/inscricoes/domain/residencia.py`
- [X] T025 [US2] Gravar a resposta em `gravar_dados`, em `backend/processo_seletivo/inscricoes/application/rascunho.py`, só quando o Edital pergunta na inscrição e o campo veio
- [X] T026 [US2] Exigir a resposta no envio, em `backend/processo_seletivo/inscricoes/application/submissao.py`
- [X] T027 [US2] Campos em `backend/processo_seletivo/portal/templates/portal/inscricao.html`, leitura e recusas em `backend/processo_seletivo/portal/views.py`, e o caminho da recusa do envio até o campo
- [X] T028 [P] [US2] Seletor de município conforme o estado (R-006, revista) e esconder o município em `backend/processo_seletivo/portal/static/portal/municipio.js`, com teste de script no molde dos vizinhos (FR-10915, R-006)
- [X] T029 [US2] Linha "Onde mora" em `backend/processo_seletivo/portal/templates/portal/revisao.html` e em `backend/processo_seletivo/interface/templates/interface/inscricao_detalhe.html`

**Checkpoint**: T020 a T022 passam.

---

## Phase 5: User Story 3 — Não responder duas vezes (Priority: P1)

**Goal**: a declaração mais recente da pessoa preenche a inscrição e o requerimento.

**Independent Test**: percorrer inscrição e requerimento nos dois momentos e contar os pedidos em branco.

- [X] T030 [P] [US3] Testes de `declaracao_mais_recente` em `backend/tests/integration/requerimentos/test_declaracao_mais_recente.py`: inscrição mais nova e mais velha que o requerimento, rascunho, cancelada, outra pessoa, município do requerimento fora da lista (FR-10921, R-007)
- [X] T031 [P] [US3] Testes do preenchimento em `backend/tests/integration/requerimentos/test_municipio_no_requerimento.py`: as quatro linhas da tabela do data-model, rascunho existente intocado, CEP vencendo, e as mesmas exigências de antes (FR-10922, FR-10923, FR-10924, FR-10925)
- [X] T032 [P] [US3] Testes do Requerimento na inscrição em `backend/tests/integration/portal/test_residencia_no_portal.py`: "Sua inscrição" sem a pergunta, envio sem `residence_required`, e a finalidade no grupo do endereço só com "Sim" (FR-10919, FR-10920)
- [X] T033 [US3] Implementar `backend/processo_seletivo/requerimentos/application/residencia.py`
- [X] T034 [US3] Usá-la na criação do rascunho, em `backend/processo_seletivo/inscricoes/application/rascunho.py`, e em `_copiar_para_a_frente`, em `backend/processo_seletivo/requerimentos/application/preencher.py`
- [X] T035 [US3] Origem do município e finalidade na tela, em `backend/processo_seletivo/portal/requerimento.py` e `backend/processo_seletivo/portal/templates/portal/requerimento.html`

**Checkpoint**: T030 a T032 passam (SC-4701).

---

## Phase 6: User Story 4 — Ver de onde vêm os inscritos (Priority: P1)

**Goal**: a distribuição do Edital e a de cada curso, na página e no PDF.

**Independent Test**: três Perfis, inscrições em vários municípios; conferir página, filtro e PDF.

- [X] T036 [P] [US4] Testes da leitura em `backend/tests/integration/interface/test_distribuicao_geografica.py`: soma igual às inscrições no Edital e em cada Perfil, canceladas e rascunhos fora, menos de 5 em "Outras localidades", "Fora do Brasil", ordem e empate, Perfil omitido, Edital com menos de 5, requerimento como fonte, sucessor ignorado, "Não identificado" (FR-10926, FR-10927, FR-10930, FR-10931, SC-4703, SC-4704)
- [X] T037 [P] [US4] Testes da página e do PDF em `backend/tests/interface/test_relatorio_distribuicao.py`: seção ausente com "Não", filtro, oferta desconhecida, um só Perfil, local da oferta, nota, PDF completo com o filtro aplicado, autorização de sempre, e uma consulta a mais (FR-10928, FR-10929, FR-10932, FR-10933, UX-2604)
- [X] T038 [US4] Implementar `backend/processo_seletivo/interface/distribuicao_geografica.py` (R-008)
- [X] T039 [US4] Ligar a leitura a `montar`, em `backend/processo_seletivo/interface/relatorio_do_edital.py`, reusando a omissão já calculada por Perfil
- [X] T040 [US4] Seção e filtro em `backend/processo_seletivo/interface/relatorio.py` e `backend/processo_seletivo/interface/templates/interface/relatorio_do_edital.html` (R-009)
- [X] T041 [US4] Tabela geral no corpo e por oferta no anexo, em `backend/processo_seletivo/interface/relatorio_pdf.py`

**Checkpoint**: T036 e T037 passam.

---

## Phase 7: User Story 5 — Levar a escolha para o próximo Edital (Priority: P2)

**Goal**: a cópia leva a escolha e diz isso antes.

**Independent Test**: reaproveitar um Edital com "Sim", um com "Não" e um anterior à feature.

- [X] T042 [P] [US5] Testes em `backend/tests/integration/editais/test_municipio_no_reaproveitamento.py`: cópia das três origens, descarte dito, Modelo de Edital, modelo de referência e importação resultando em "Não" (FR-10909, FR-10910)
- [X] T043 [US5] Copiar a escolha em `backend/processo_seletivo/editais/domain/reaproveitamento.py` e `backend/processo_seletivo/editais/application/reaproveitamento.py`, inclusive em rascunho vazio e descarte
- [X] T044 [US5] Dizer a escolha em `reaproveitar.html`, `reaproveitar_confirmar.html` e `modelo_de_edital_confirmar.html`, em `backend/processo_seletivo/interface/templates/interface/`

**Checkpoint**: T042 passa.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T045 [P] Guardião em `backend/tests/integration/inscricoes/test_residencia_nao_vaza.py`: a resposta não aparece no comprovante, nas inscrições publicadas, na trilha, na mesa de avaliação nem na exportação; e nenhum módulo de classificação, sorteio, ocupação, avaliação ou convocação lê as colunas (FR-10934, FR-10935)
- [X] T046 [P] Jornada no navegador em `backend/tests/navegador/test_jornada_do_municipio.py`: escolher na lista, recusa com foco, "Prefiro não informar", 375 px sem rolagem horizontal e crescimento de até 400 px (UX-2600, SC-4700, SC-4706)
- [X] T047 [P] Conferir os tutoriais do Guia do GPS que citam a etapa Inscrição ou o Relatório, em `backend/processo_seletivo/interface/guia_do_gps.py`, e a varredura de vocabulário e o inventário de negativas para as telas tocadas
- [X] T048 `make lint check`, os diretórios tocados e, por fim, a suíte inteira contra PostgreSQL, em `backend/`
- [X] T049 Percorrer o `quickstart.md` no navegador e registrar em `specs/205-municipio-do-candidato/verificacao.md`
- [X] T050 Escrever `specs/205-municipio-do-candidato/rastreabilidade.md`; atualizar o `README.md`, a Visão do Sistema e a nota das Novidades, pela curadoria do projeto. **A nota não entrou neste PR**: pela curadoria, ela só se escreve depois que o PR estiver na `main`
- [ ] T051 **[Humano]** Encarregado de dados: finalidade, base legal e D-006 da spec, com o resultado registrado em `specs/205-municipio-do-candidato/verificacao.md`, antes do primeiro Edital real com "Sim"
- [ ] T052 **[Humano]** Teste com ao menos 5 pessoas do público, registrado em `specs/205-municipio-do-candidato/verificacao.md` (SC-4707)

---

## Dependencies & Execution Order

- **Setup e Foundational (T001–T006)** bloqueiam tudo.
- **US1** bloqueia US2, US3, US4 e US5: a escolha publicada é a entrada de todas.
- **US2** antes de **US3** e de **US4**: as duas leem as colunas da inscrição.
- **US3** e **US4** são independentes entre si. **US5** depende só da US1.
- **Polish** depois de todas. T051 e T052 não bloqueiam o merge.

### Parallel Opportunities

- T003 e T005; os testes T007 a T010; T020 a T022; T030 a T032; T036 e T037.
- US5 inteira pode correr junto da US2. US3 e US4 podem correr juntas.
- T011, T013 e T023 mexem em esquema: uma pessoa ou sessão só.

## Implementation Strategy

O mínimo que entrega valor é US1 + US2 + US3 + US4. A US1 sozinha publica uma escolha sem efeito. A US2 sem a US4
guarda dado pessoal sem uso, e sem a US3 quebra a condição da aprovação. A US5 é pequena e entra no mesmo PR:
sem ela, a cópia perderia a escolha em silêncio.
