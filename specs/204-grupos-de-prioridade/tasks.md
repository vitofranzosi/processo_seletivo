# Tasks: Grupos de prioridade

**Input**: [spec.md](spec.md) (clarificada em 21/12/2026), [plan.md](plan.md), [research.md](research.md)
(T-001 a T-014), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: incluídos. A Constituição (V) exige cobertura específica de classificação, recursos,
publicação e Retificação, e a regra desta feature muda quem é selecionado. Cada teste é escrito antes
do código que o faz passar.

**Caminhos**: relativos a `backend/`; `bp/` abrevia `backend/processo_seletivo/`.

**Rodar**: `make test-pg DB_NAME=ps_204` com `PYTEST_ADDOPTS` restrito ao diretório tocado; a suíte
inteira, uma vez, no fim (CLAUDE.md: uma suíte de cada vez no cluster).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa incompleta)
- **[Story]**: a história da spec (US1 a US6)

---

## Phase 1: Setup

- [X] T001 Conferir que a worktree tem `.env`, `uv sync --extra dev` e banco próprio (`make preparar DB_NAME=ps_204`); registrar na nota compartilhada das sessões a faixa e o banco
- [X] T002 Rodar `make test-pg DB_NAME=ps_204 PYTEST_ADDOPTS="tests/unit/classificacao tests/integration/classificacao tests/contract"` antes de tocar no código, para ter a linha de base dos casos que a feature atravessa

---

## Phase 2: Foundational (bloqueia todas as histórias)

**Purpose**: o esquema e o conteúdo publicado. Sem eles nenhuma história grava nem publica.

- [X] T003 Escrever `tests/contract/test_elevacao_degrau_31.py`: conteúdo de esquema 30 elevado ganha `priorityGroups: []` na raiz, `groupPriority: false` em cada marco e `provesPriorityGroup: false` em cada Etapa, sem reescrever chave existente (contrato `contracts/conteudo-publicado.md`)
- [X] T004 Subir `SCHEMA_VERSION` para 31 com o parágrafo do degrau em `bp/shared/canonical.py`, e acrescentar os três degraus em `bp/publicacoes/domain/elevacao.py` (`DEGRAUS_DA_RAIZ`, `DEGRAUS_DE_MARCO`, `DEGRAUS`), cada um com o comentário de por que a ausência é verdade sobre o acervo (research T-003)
- [X] T005 Criar o modelo `GrupoDePrioridade` (Edital, posição, nome, definição; unicidade de posição e de nome normalizado por Edital) e os booleanos `MarcoClassificatorio.prioridade_por_grupo` e `EtapaAvaliacao.comprova_o_grupo` em `bp/editais/models/`, com a migration `bp/editais/migrations/0039_grupos_de_prioridade.py`
- [X] T006 [P] Acrescentar `grupo_id` a `Inscricao` em `bp/inscricoes/models.py`, com `bp/inscricoes/migrations/0013_grupo_da_inscricao.py`; conferir que o gatilho `inscricao_enviada_imutavel` passa a proteger a coluna na enviada (teste em `tests/integration/inscricoes/test_grupo_imutavel.py`)
- [X] T007 [P] Acrescentar `grupo_id` a `PosicaoNaOrdem` em `bp/classificacao/models.py`, com `bp/classificacao/migrations/0008_grupo_na_posicao.py`
- [X] T008 [P] Acrescentar `grupo_comprovado_id` a `ResultadoEtapa` em `bp/resultados/models.py`, com `bp/resultados/migrations/0009_grupo_comprovado.py`
- [X] T009 Atualizar as contagens de migration por app nos dois dicionários `esperadas` de `tests/migrations/test_migrations.py` (editais 39, inscricoes 13, classificacao 8, resultados 9), cada uma com o comentário "Sobe para N com a 204"; rodar `manage.py migrate --check` e conferir que o `provisionar_papeis` continua imprimindo "N de 91"
- [X] T010 Serializar os grupos, `groupPriority` e `provesPriorityGroup` em `bp/publicacoes/application/publish_edital.py` (`edital_snapshot`), e acrescentar os três ao Edital máximo de `tests/fixtures/snapshot.py` e a `tests/unit/editais/test_forma_do_snapshot.py`
- [X] T011 Criar o comando `atualizar_grupos` em `bp/editais/application/grupos.py` (recebe a lista ordenada, reescreve posições contíguas, recusa nome vazio, definição vazia, nome repetido e lista de um só), com testes em `tests/integration/editais/test_grupos.py`
- [X] T012 Levar os dois booleanos pelo `replace_draft` em `bp/editais/application/draft.py` e pelo serializer da API em `bp/editais/api/serializers.py`; atualizar o OpenAPI
- [X] T013 Remapear a identidade dos grupos na cópia e na aplicação de modelo: `mapa_de_identidades` e `remapear` em `bp/editais/domain/reaproveitamento.py`, e a chamada a `atualizar_grupos` em `copiar_conteudo` (`bp/editais/application/reaproveitamento.py`), com caso em `tests/integration/editais/test_reaproveitamento.py` (os grupos viajam com identidade nova, na ordem)
- [X] T014 Decidir cada campo novo no contrato de mutabilidade (`bp/editais/domain/mutabilidade.py`, `CONTRATO` e `PODE_PASSAR_A_EXISTIR`) conforme research T-009, até `tests/contract/test_mutabilidade.py` passar

**Checkpoint**: o conteúdo publicado leva os grupos; nada ainda os consome.

---

## Phase 3: User Story 1 — Convocar para a Entrevista o Grupo 1 primeiro (P1) 🎯 MVP

**Goal**: a ordem de um marco com prioridade por grupo põe o grupo antes da nota, e o corte completa
com o grupo seguinte na mesma emissão (Q-GP-2).

**Independent Test**: o cenário do 14/2026 (quickstart §2): alvo 10; 6, 3 e 20 inscritos; o melhor
externo com a maior nota → convocados 6 + 3 + 1.

### Tests for User Story 1

- [X] T015 [P] [US1] Escrever `tests/unit/classificacao/test_prioridade_por_grupo.py` sobre `ordenar_com_trajetoria`: grupo antes da nota; empate 1,1,3 só dentro do grupo; posição contínua entre grupos; sem prioridade, ordem idêntica à de hoje (FR-10812, FR-10813, FR-10816)
- [X] T016 [P] [US1] Escrever `tests/unit/classificacao/test_corte_com_grupos.py` sobre `faixa.calcular` com as posições da partição: o cenário SC-4600; 15 do Grupo 1 → só Grupo 1; empate na 10ª dentro do Grupo 2 não traz o Grupo 3; excedente e continuação na mesma ordem (FR-10812 a FR-10815)
- [X] T017 [P] [US1] Escrever `tests/integration/grupos/test_ordem_e_corte.py`: compor, publicar, inscrever, consolidar, emitir ordem e corte de ponta a ponta; o `universo` do ato leva `participantGroups`; a posição grava `grupo_id`; o motivo do item diz "pela prioridade" ou "para completar" (FR-10817, FR-10818)
- [X] T018 [P] [US1] Escrever `tests/integration/editais/test_validacao_dos_grupos.py`: os cinco achados da research T-008, cada um com o código e o campo (FR-10802, FR-10811, FR-10830, FR-10831)

### Implementation for User Story 1

- [X] T019 [US1] Implementar a partição por grupo em `bp/classificacao/domain/desempate.py` (`ordenar_com_trajetoria`, antes da partição por pontuação), acionada por um parâmetro com o grupo efetivo de cada classificável
- [X] T020 [US1] Levar o grupo efetivo a `preparar` em `bp/classificacao/domain/universo_classificavel.py` e a `calcular_ordem` em `bp/classificacao/application/calculo.py` — o declarado da inscrição, ou o comprovado do Resultado vigente da Etapa com `comprova_o_grupo` (research T-002), numa consulta por recorte
- [X] T021 [US1] Gravar `participantGroups` no `universo` (`_resumo_do_universo`, `bp/classificacao/application/calculo.py`) e compará-lo em `comparar` (`bp/classificacao/domain/universo.py`), com ato sem a chave comparando igual
- [X] T022 [US1] Gravar `grupo_id` em `PosicaoNaOrdem` e incluí-lo na assinatura da proposta em `bp/classificacao/application/emissao.py`; reaplicar na reprodução em `bp/classificacao/application/reproducao.py`
- [X] T023 [US1] Dizer o grupo e "pela prioridade" ou "para completar" no motivo do item do corte (`_motivo`, `bp/classificacao/application/corte.py`), derivado da ordem (research T-011)
- [X] T024 [US1] Levar o grupo à prévia e à simulação: `bp/classificacao/application/previa.py` e os candidatos fictícios de `bp/classificacao/domain/cenarios_da_previa.py`; a prévia mostra o grupo e "para completar" (FR-10817)
- [X] T025 [US1] Implementar as regras da research T-008 em `bp/editais/domain/validation.py`, chamadas de `validate_for_publication`, com os `Campo` novos
- [X] T026 [US1] Composição: o bloco "Grupos de prioridade" na etapa Classificação (`bp/interface/forms.py`, `bp/interface/views.py` no ramo `classificacao` de `_gravar_etapa`, chamando `atualizar_grupos` antes do `replace_draft`), a caixa "Prioridade por grupo" no formulário do marco (`marco_do_formulario`) e a de "É nesta Etapa que o grupo se comprova" na Etapa; templates e folha da gestão (UX-2500; contrato `contracts/telas.md`)
- [X] T027 [US1] Escrever `tests/interface/test_composicao_dos_grupos.py`: gravar, reordenar, recusas nomeando o campo, a caixa do marco só com grupos, a explicação no marco terminal, CSP e regra de folha para toda classe nova
- [X] T028 [US1] Revisão e Retificação: os grupos, os marcos com prioridade e a Etapa da comprovação na revisão (`bp/interface/revisao.py`) e na Retificação (`bp/interface/retificacao.py`); o guardião `_recusar_grupos_mudados_apos_envio` em `bp/publicacoes/application/retificacoes.py`, com teste em `tests/integration/publicacoes/test_retificacao_dos_grupos.py` (nome e definição passam; acrescentar, retirar e reordenar depois da primeira inscrição enviada são recusados com a frase do contrato) (FR-10806)
- [X] T029 [US1] A cláusula gerada dos grupos no documento do Edital em `bp/publicacoes/infrastructure/pdf.py` (grupos na ordem, com definição; a Etapa em que a prioridade se aplica e quantos por código), com teste em `tests/integration/publicacoes/test_documento_com_grupos.py`; documento de Edital sem grupos idêntico (FR-10803)

**Checkpoint**: SC-4600 pela interface de gestão.

---

## Phase 4: User Story 2 — O candidato escolhe o grupo, e as listas saem por grupo (P1)

**Goal**: escolha obrigatória na inscrição, congelada no envio, visível no comprovante; listas
publicadas divididas por grupo.

**Independent Test**: inscrever-se pelo portal num Edital com grupos; publicar a lista de inscritos e o
resultado.

### Tests for User Story 2

- [X] T030 [P] [US2] Escrever `tests/integration/inscricoes/test_escolha_do_grupo.py`: envio sem grupo recusado nomeando o campo; grupo e Modalidade em campos distintos; grupo congelado no envio; Edital sem grupos sem o campo (FR-10807, FR-10808, FR-10810)
- [X] T031 [P] [US2] Escrever `tests/integration/divulgacao/test_listas_por_grupo.py`: lista de inscritos e resultado divididos por grupo, na ordem, dentro de cada lista de Modalidade; Edital sem grupos com saída idêntica (FR-10821 a FR-10823)
- [X] T032 [P] [US2] Escrever `tests/integration/portal/test_inscricao_com_grupos.py`: os rádios com nome e definição (UX-2501), o comprovante com a linha "Grupo", o comprovante de inscrição enviada antes idêntico byte a byte (FR-10809, SC-4602)

### Implementation for User Story 2

- [X] T033 [US2] `_grupo_escolhido` em `bp/inscricoes/application/rascunho.py` e a reconferência e o congelamento no `compare_and_swap` de `bp/inscricoes/application/submissao.py`
- [X] T034 [US2] Portal: o POST e as opções em `bp/portal/views.py` (`inscricao`), o grupo de rádios em `bp/portal/templates/portal/inscricao.html`, o repasse em `descarte.html`, a regra em `bp/portal/static/portal/portal.css`
- [X] T035 [US2] O par `("Grupo", nome)` em `_dados_do_comprovante` (`bp/portal/views.py`), e a linha na área do candidato (`portal/inscricoes.html`, `portal/acompanhamento.html`)
- [X] T036 [US2] A subdivisão por grupo em `projetar` (`bp/divulgacao/domain/inscricoes.py`) e em `compor` (`bp/divulgacao/domain/conteudo.py`, coluna em `COLUNAS_DA_POSICAO`, lida de `PosicaoNaOrdem.grupo_id`), e os templates das publicações (UX-2502)

**Checkpoint**: histórias 1 e 2 juntas são o modelo 5 sem a comprovação.

---

## Phase 5: User Story 3 — O grupo segue depois da Etapa (P2)

**Goal**: o marco terminal ordena pelo grupo; a convocação esgota o grupo anterior antes do seguinte
(Q-GP-3). A regra já sai da T-001 e do impeditivo FR-10831; esta fase prova e explica.

**Independent Test**: quickstart §3 — 62 do Grupo 1 contra 95 do Grupo 3, uma vaga.

- [X] T037 [P] [US3] Escrever `tests/integration/grupos/test_vaga_pelo_grupo.py`: a vaga vai ao do Grupo 1 com 62; sem classificado no Grupo 1, ao 1º do Grupo 2; resultado final dividido por grupo (FR-10819, cenários da história 3)
- [X] T038 [US3] Acrescentar ao `fundamento` da convocação o grupo do convocado e, quando for o caso, que o grupo anterior se esgotou na lista, em `bp/convocacao/application/convocar.py` (`convocar` e `convocar_em_sequencia`) (research T-011)

---

## Phase 6: User Story 4 — Grupo e reserva de vagas no mesmo Edital (P2)

**Goal**: a lista é decidida antes do grupo; o grupo ordena dentro de cada lista (Q-GP-4).

**Independent Test**: quickstart §4 (SC-4606).

- [X] T039 [P] [US4] Escrever `tests/integration/grupos/test_reserva_antes_do_grupo.py`: o cenário SC-4606; o corte de cada lista ordenado pelo grupo; a reversão à ampla seguida pelo grupo na ampla; a concorrência concomitante (o PPIQ do Grupo 2 também na ampla, pela posição do grupo); a sequência da `184` com Perfil de grupos
- [X] T040 [US4] O fundamento da convocação em sequência cita a posição e a ordem dos grupos (`bp/convocacao/application/convocar.py`, `convocar_em_sequencia`)
- [X] T041 [US4] A frase "a reserva de vagas se aplica antes da prioridade por grupo" na cláusula gerada, quando o Edital tem Modalidade, em `bp/publicacoes/infrastructure/pdf.py`, com caso em `tests/integration/publicacoes/test_documento_com_grupos.py` (FR-10820)
- [ ] T042 [US4] Registrar na seção de pendências do `README` da linha da 204 e na nota compartilhada que a precedência da reserva aguarda confirmação da procuradoria (FR-10829); nenhuma mudança de código

---

## Phase 7: User Story 5 — Comprovar o grupo declarado (P3)

**Goal**: o grupo comprovado como consequência do Resultado da Etapa marcada, com recurso e
obsolescência (Q-GP-5, research T-006).

**Independent Test**: quickstart §5.

- [X] T043 [P] [US5] Escrever `tests/integration/grupos/test_comprovacao_do_grupo.py`: registrar o Grupo 2 para quem declarou o 1; sem vínculo, o último; recusar grupo de prioridade maior ou igual ao declarado; a ordem fica obsoleta e o corte emitido antes é acusado; recurso provido devolve o declarado; o julgamento não rebaixa mais (pejus) (FR-10824 a FR-10826)
- [X] T044 [US5] Gravar `grupo_comprovado_id` na consolidação em `bp/resultados/application/consolidacao.py`, só na Etapa com `comprova_o_grupo`, com o motivo obrigatório quando diferente do declarado
- [X] T045 [US5] Carregar o grupo no Resultado sucessor do recurso (`_superar`, `bp/recursos/application/julgar.py`) e tratar o rebaixamento como piora em `bp/recursos/domain/pejus.py`
- [X] T046 [US5] A tela de consolidação com o campo "Grupo comprovado" (UX-2503) e a linha "Grupo considerado" no acompanhamento do candidato; teste em `tests/interface/test_consolidacao_do_grupo.py`

---

## Phase 8: User Story 6 — Os modelos de referência levam grupos (P3)

**Goal**: o conteúdo canônico de um modelo da `201` declara grupos, e aplicar o modelo os cria.

**Independent Test**: aplicar o segundo modelo sintético e conferir os grupos e o marco do derivado.

- [X] T047 [US6] Criar o segundo modelo sintético `sintetico-com-grupos` em `tests/referencia_sintetica.py` e `tests/modelos_de_referencia_com_grupos/sintetico-com-grupos/v1.json` (três grupos, Prova de Títulos como Etapa da comprovação, marco dos títulos e marco terminal com prioridade); gerar os resumos por `test_regerar` e copiá-los para `VERSAO` (research T-012) (FR-10827, FR-10828)
- [X] T048 [US6] Conferir que a verificação da `201` aplica os dois modelos sintéticos a cada execução, e que o `v1` antigo (esquema 29) eleva para 31 com `priorityGroups: []` (SC-4603)

---

## Phase 9: Polish & Cross-Cutting

- [X] T049 [P] Escrever `rastreabilidade.md` final, uma linha por identificador em negrito da spec, com tarefas e testes (o esboço vem com as tarefas)
- [X] T050 [P] Ajuda contextual: o bloco que explica o corte do marco e a ajuda da inscrição dizem o que é o grupo (Operação e ajuda, pergunta 4); conferir a varredura de vocabulário e acrescentar as telas novas à lista literal dela, se alguma escapar
- [ ] T051 [P] Atualizar a linha da 204 no `README.md` (situação, faixa usada) e, no `CLAUDE.md`, nada do `M` (continua 91); registrar na nota compartilhada o fechamento
- [ ] T052 Rodar `cd backend && make lint check` (os dois passos do `ruff`) e a suíte inteira `make test-pg DB_NAME=ps_204`, sozinha no cluster; comparar pulados com a linha de base da T002, por arquivo e motivo
- [ ] T053 Percorrer o quickstart §2 a §5 pela interface, com o seletor de identidade, e registrar a evidência em `verificacao.md`
- [ ] T054 Atualizar a M5-6 em `specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md` para apontar a `204` como a resposta, no PR que trouxer o modelo 5 — não neste

---

## Dependencies & Execution Order

- **Setup (T001–T002)** → **Foundational (T003–T014)** → histórias.
- **US1 (T015–T029)** depende só do Foundational. É o MVP.
- **US2 (T030–T036)** depende do Foundational; T036 depende de T022 (o grupo na posição).
- **US3 (T037–T038)** depende de US1 (a ordem) e de T025 (o impeditivo do marco terminal).
- **US4 (T039–T042)** depende de US1 e US3 (o fundamento).
- **US5 (T043–T046)** depende de US1 (o grupo efetivo e a obsolescência, T020–T021).
- **US6 (T047–T048)** depende do Foundational e de US1.
- **Polish** por último.

### Parallel Opportunities

- No Foundational: T006, T007 e T008 (três apps, três migrations).
- Em US1: os testes T015 a T018 juntos; depois T019–T022 em sequência (mesmo domínio), e T025–T029
  em paralelo entre si (validação, composição, Retificação, documento).
- Em US2: T030 a T032 juntos; T034–T035 (portal) em paralelo com T036 (divulgação).
- US5 e US6 em paralelo, depois de US1.

## Implementation Strategy

1. **Incremento A** (plano, Fase 1): Setup, Foundational, US1, US2 e US3 — a regra inteira para um
   Edital sem reserva. Parar e validar o quickstart §2 e §3.
2. **Incremento B**: US4 — a reserva primeiro, quase só prova e texto.
3. **Incremento C**: US5 e US6 — a comprovação e os modelos.
4. **Fora desta feature**: a volta dos modelos 5 e 7, cada uma num PR próprio, com a revisão de domínio
   (T054 vai nesse PR); e a confirmação da procuradoria (FR-10829).
