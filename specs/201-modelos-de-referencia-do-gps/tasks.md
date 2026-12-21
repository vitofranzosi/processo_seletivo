# Tasks: Modelos de referência do GPS

**Input**: Design documents from `specs/201-modelos-de-referencia-do-gps/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/telas.md,
contracts/arquivo-do-modelo.md, quickstart.md, revisao-de-dominio.md

**Tests**: pedidos pela spec (FR-10430 a FR-10433, FR-10458, FR-10459, SC-4200 a SC-4211) e pelo
pedido que a originou: unitários, de integração por modelo, de interface, de autorização e de não
regressão da `023`, da `183` e da `188`.

**Caminhos**: relativos a `backend/`, salvo `specs/` e `doc/`.

**Revisada em 21/12** contra as quatro decisões (spec, §Revisão de 21/12). A numeração mudou: as
duas tarefas de revisão de domínio, que eram T015 e T047, são agora **T049** e **T050**, e o código
deixou de esperar por elas (research T-015).

**Não implemente nada desta lista sem ordem expressa do usuário** (brief de 21/12/2026).

**Banco.** `make test-pg DB_NAME=ps_201` — como variável do `make`, porque o `include .env` vence o
ambiente. Enquanto trabalha, rode só os diretórios tocados; a suíte inteira, uma de cada vez.

## Impedimentos, separados

| Para… | O que impede | O que não impede |
|---|---|---|
| **começar a implementação** | o merge desta spec e a ordem do usuário para implementar | a revisão de domínio e Q-MR-6: o código usa o modelo sintético (T010) |
| **incluir cada modelo no catálogo** | a conferência das limitações registrada (T043); o texto revisado e os metadados preenchidos (T044–T048); a revisão de domínio encerrada com a evidência do roteiro (T049, T050), o que pede a pessoa designada (Q-MR-6); a verificação da suíte verde com o arquivo final (T051) | os outros modelos: cada um entra sozinho |
| **concluir a entrega** | cada modelo da leva decidido — no catálogo, ou fora com o registro do motivo (FR-10441); o critério central (SC-4200) verde com ao menos um modelo real; a suíte inteira verde (T056); o roteiro percorrido (T057) | a validação humana SC-4209 (T058), que fica pendente como nas outras features. Q-MR-5 foi decidida em 21/12: nenhum formulário-modelo nesta entrega |

O código pode ir à `main` com o catálogo vazio: a seção "Modelos do GPS" diz que não há modelo nesta
versão, e nada mais muda. Cada modelo entra num PR próprio, depois da revisão dele.

## Phase 1: Setup

- [X] T001 Confirmar a base: `make test-pg DB_NAME=ps_201` com `tests/integration/editais/test_reaproveitamento*.py`, `tests/integration/editais/test_modelos_de_edital.py` e `tests/interface/test_modelos_de_edital.py` verdes, antes de tocar o núcleo
- [X] T002 Criar o pacote `processo_seletivo/editais/referencia/` com `__init__.py`, `catalogo.py` (tupla vazia de modelos, com o docstring que diz por que o catálogo mora no código, D-001) e `modelos/.gitkeep`

## Phase 2: Foundational (bloqueia todas as histórias)

- [X] T003 Extrair `copiar_conteudo(*, actor, edital, conteudo, expected_revision, correlation_id, area, now)` de `copiar_versao`, que passa a ser `elevar` + `copiar_conteudo`, sem mudar o comportamento (research T-004), em `processo_seletivo/editais/application/reaproveitamento.py`
- [X] T004 Rodar sem alterar asserção a suíte da `023`, da `183` e da `188` (`tests/integration/editais/test_reaproveitamento*.py`, `tests/authorization/test_reaproveitamento.py`, `tests/integration/editais/test_modelos_de_edital.py`, `tests/importacao/`, `tests/interface/test_modelos_de_edital.py`) (SC-4207)
- [X] T005 `elevar(conteudo, *, ate=SCHEMA_VERSION)`, com o padrão de hoje, e o guardião de que nenhum degrau reescreve chave existente e de que `elevar(elevar(x, ate=N))` é `elevar(x)` — apontar o que já existir em `tests/unit/publicacoes/`, criar o que faltar (research T-014), em `processo_seletivo/publicacoes/domain/elevacao.py` e `tests/unit/publicacoes/test_elevacao_ate.py`
- [X] T006 Estruturas `ModeloDeReferencia` e `VersaoDeReferencia` (data-model) e a carga com `importlib.resources` e `functools.cache`, que não oferece a versão cujo arquivo não confere com o resumo e registra o motivo no log de erro (research T-010), em `processo_seletivo/editais/referencia/catalogo.py`
- [X] T007 [P] Funções puras de integridade — as dez regras de contracts/arquivo-do-modelo.md: resumos, sem arquivo anexo, âncora existente, origem de toda seção, trechos com espécie e no elemento que apontam, revisão de domínio preenchida, nada de extração, identificação, Unidade, comissão, autoridade ou agenda, todo rótulo de anexo citado é esperado, todo Perfil com marco tem efeito esperado com cláusula —, em `processo_seletivo/editais/domain/referencia.py`
- [X] T008 [P] `deslocar(conteudo, *, ancora_id, data)` e `datas_calculadas(conteudo, *, ancora_id, data, hoje)` — dias corridos sobre a hora de parede em `America/Sao_Paulo`, só `schedule`, sem tocar `normativeRule.effectiveFrom`; a segunda devolve, por Evento, início, término, dia da semana e as marcas "antes de hoje" e "fim de semana" (research T-006; FR-10444, FR-10445, FR-10454), em `processo_seletivo/editais/domain/referencia.py` (depois de T007, mesmo arquivo)
- [X] T009 [P] Acrescentar `("trechos", "Trechos do edital de referência", "conteudo")` a `CATEGORIAS_A_REVISAR` e a função `itens_a_revisar_da_referencia(conteudo, trechos, anexos_esperados)`, que põe os anexos esperados na categoria "anexos" e dá a cada trecho a etapa do elemento onde ele está (research T-008; FR-10428; UX-2106), em `processo_seletivo/editais/domain/modelos.py`
- [X] T010 [P] O modelo sintético de teste (research T-015): um Perfil com sorteio, um com pontuação, Cronograma com a âncora e um Evento antes dela, uma seção com um trecho de cada espécie, um anexo esperado citado no texto, efeito esperado com cláusula; e a fixture que substitui o catálogo por ele, em `tests/referencia_sintetica.py` e `tests/conftest.py`
- [X] T011 [P] Testes unitários de `deslocar` e de `datas_calculadas` — âncora no meio do cronograma, Evento sem término, virada de ano, data no passado, sábado e domingo, intervalos preservados, vigência de Regra Normativa intacta —, em `tests/unit/editais/test_referencia.py`
- [X] T012 [P] Testes unitários do guardião, parametrizados pelo catálogo e pelo modelo sintético: cada uma das dez regras, e um arquivo alterado numa cópia em memória fazendo a conferência falhar com a chave e a versão (FR-10403, FR-10406, FR-10432, FR-10452, FR-10457; SC-4206), em `tests/unit/editais/test_referencia.py`
- [X] T013 [P] Teste unitário de que os itens a revisar de um modelo da instituição não ganham a sétima categoria (FR-10437), em `tests/unit/editais/test_modelos_de_edital.py`

**Checkpoint**: o núcleo partido sem regressão; o catálogo vazio com o guardião verde; o modelo sintético pronto.

## Phase 3: User Story 1 — A Unidade que começa parte de um modelo do GPS (P1) 🎯 MVP

**Goal**: com o modelo sintético — e depois com cada modelo real —, uma instalação sem Edital publicado aplica um modelo, confere as datas e chega à submissão.

**Independent Test**: num banco com as Unidades e nenhum Edital publicado, um Elaborador confere as datas de uma âncora futura, aplica o modelo, corrige uma data no Cronograma, completa o que a composição pede e submete; o banco termina sem Edital publicado nem versão consolidada.

- [X] T014 [US1] Leitura: `oferecidos()`, `obter(actor, chave)` (404 indistinguível para chave inexistente, retirada ou arquivo que não confere) e `ficha(modelo, *, ancora=None)` com características, resumo, síntese, itens a revisar com trechos e anexos esperados, limitações, o Cronograma em distâncias e, com a âncora, as datas calculadas, em `processo_seletivo/editais/application/modelos_de_referencia.py`
- [X] T015 [US1] `aplicar_modelo_de_referencia(*, actor, edital_id, chave, data_ancora, expected_revision, idempotency_key, correlation_id, substituindo)`: trava, reserva da chave com `{"chave", "ancora"}` antes de ler o catálogo, precondições da `188`, recusa sem data, `elevar` → `deslocar` → `copiar_conteudo` com área "Modelo de Edital", evento `APLICAR_MODELO_DE_REFERENCIA` com `reason` = resumo do conteúdo e o `detalhe` de research T-007, inclusive `esquema` e `resumo_aplicado` (FR-10416 a FR-10424, FR-10443, FR-10446), em `processo_seletivo/editais/application/modelos_de_referencia.py`
- [X] T016 [US1] `conferir_modelo_de_referencia`: a aplicação desfeita da `188`, com a data informada ou a do dia (FR-10414, FR-10447), em `processo_seletivo/editais/application/modelos_de_referencia.py`
- [X] T017 [US1] Testes de integração da aplicação com o modelo sintético, em `tests/integration/editais/test_aplicacao_de_referencia.py`:
  - coleções nas contagens do conteúdo, nenhuma identidade do conteúdo no derivado (SC-4202);
  - as datas do rascunho iguais às de `datas_calculadas` para a mesma âncora (FR-10454);
  - uma revisão a mais no Edital, e uma só;
  - idempotência, inclusive com a versão trocada no intervalo; mesma chave com outra data é conflito;
  - substituição só com confirmação;
  - recusa sem data e recusa do domínio deixando o rascunho como estava (FR-10422);
  - conferência sem linha, evento, reserva de chave nem avanço de revisão;
  - o `detalhe` do evento completo, com os dois resumos, o esquema e a âncora.
- [X] T018 [US1] Rotas `modelos-de-edital/gps/<slug:chave>` e `modelos-de-edital/gps/<slug:chave>/aplicar` (contracts/telas.md) em `processo_seletivo/interface/urls.py`
- [X] T019 [US1] Views do detalhe — com `ancora` no GET calculando as datas sem gravar — e da aplicação, com a confirmação de substituição da `188` levando a âncora num oculto e a recusa junto do campo, em `processo_seletivo/interface/modelos_de_edital.py`
- [X] T020 [US1] Template do detalhe na ordem de contracts/telas.md, com a tabela das datas calculadas e as marcas em palavras (UX-2101 a UX-2103, UX-2108) e "Leia o modelo inteiro" recolhido, em `processo_seletivo/interface/templates/interface/modelo_de_referencia.html`
- [X] T021 [US1] A biblioteca em duas seções, "Modelos da instituição" primeiro, cada uma com a sua linha de vazio e de filtro sem resultado, busca e categoria sobre as duas (FR-10409, FR-10411, FR-10415; UX-2107), em `processo_seletivo/interface/modelos_de_edital.py` e `processo_seletivo/interface/templates/interface/modelos_de_edital.html`
- [X] T022 [US1] Renomear o ponto de partida para "Partir de um modelo" (FR-10438) em `processo_seletivo/interface/templates/interface/compor_identificacao.html` e na frase que o cita em `processo_seletivo/interface/templates/interface/modelo_de_edital.html`; ajustar só as asserções que citam o nome e o estado vazio em `tests/interface/test_modelos_de_edital.py` (a exceção da SC-4207)
- [X] T023 [US1] Regras da folha para toda classe nova, sem `}}` nem `%}` no CSS, em `processo_seletivo/interface/static/interface/telas/modelos-de-edital.css`
- [X] T024 [US1] Linhas do inventário de negativas para cada `Http404` nova (`specs/033-*/inventario-das-negativas.md` e `tests/test_gramatica_das_portas.py`), e o template novo na lista literal da varredura de vocabulário em `tests/test_vocabulario_da_composicao.py`
- [X] T025 [US1] Teste de interface do critério central (SC-4200, research T-009), parametrizado pelo modelo sintético e por todo modelo do catálogo: pelo cliente de teste, Gestor cria Processo e Edital; Elaborador abre a biblioteca, o detalhe, calcula as datas com uma âncora futura, aplica, declara a extração do sorteio na Classificação, acrescenta os anexos esperados, submete com a fonte da Caixa simulada da suíte; o Edital fica em revisão, e o banco tem zero Edital publicado e zero `VersaoConsolidada`, em `tests/interface/test_modelos_de_referencia.py`
- [X] T026 [US1] Testes de interface: a biblioteca numa instalação sem modelo da instituição (SC-4201); o detalhe sem destino diz como usar, sem campo nem botão; o GET com âncora não grava nada e marca "antes de hoje" com uma âncora próxima; depois de aplicar, uma data alterada no Cronograma grava como em qualquer Edital (FR-10455); a 375 px sem rolagem horizontal e sem violação de CSP (SC-4208), em `tests/interface/test_modelos_de_referencia.py`
- [X] T027 [P] [US1] Testes de autorização: sem `edital:elaborar` nem `modelo:curar`, a recusa da área; chave inexistente, 404; destino de outra Unidade, 404; curador sem ação nenhuma no detalhe do GPS (FR-10434 a FR-10436), em `tests/authorization/test_modelos_de_referencia.py`

**Checkpoint**: o MVP com o modelo sintético — pronto para a `main` com o catálogo vazio.

## Phase 4: User Story 3 — A suíte acusa o modelo que o GPS deixou de aceitar (P1)

**Goal**: cada modelo do catálogo verificado a cada execução, com o comportamento da Classificação.

**Independent Test**: um valor que a regra vigente recusa, injetado num conteúdo de teste, faz o teste falhar nomeando o modelo e a recusa; um efeito esperado errado no modelo sintético faz a simulação falhar.

- [X] T028 [US3] Módulo `tests/integration/editais/test_modelos_de_referencia.py`, parametrizado pelo catálogo e pelo modelo sintético, com o docstring que diz que ele prova compatibilidade e não adequação (FR-10433), e os casos de research T-009: aplicação numa base sem Edital publicado; impedimentos da submissão iguais aos de `verificacao` pela conferência de `submit_edital`; contagens e ligações (Etapa → Evento, marco → Etapa, corte → Etapa governada, documento → Perfil, quadro → Modalidade); deslocamento; mensagens com chave, versão e recusa (FR-10430, FR-10431)
- [X] T029 [US3] A simulação da Classificação por Perfil com dados fictícios — `simular_sorteio` com material fixo nos de sorteio, `classificacao.application.previa.simular` com as notas de `verificacao` nos de pontuação — conferindo o efeito declarado e citando a cláusula na mensagem; os comportamentos de cada modelo da primeira leva estão na tabela de research T-009 (FR-10459), em `tests/integration/editais/test_modelos_de_referencia.py`
- [X] T030 [US3] Provas do guardião: um conteúdo de teste fora do catálogo com um valor que a regra vigente recusa faz a verificação falhar com a recusa (SC-4205); um efeito esperado trocado faz a simulação falhar, em `tests/integration/editais/test_modelos_de_referencia.py`

## Phase 5: User Story 2 — O rascunho antigo continua explicável (P1)

**Goal**: versão nova e retirada sem alcançar derivados; a aplicação se reconstrói a partir do evento.

**Independent Test**: com uma versão 2 de teste, o derivado da versão 1 não muda; com um degrau de esquema fictício acrescentado depois da aplicação, a reconstrução confere com o resumo aplicado.

- [X] T031 [US2] O banner do derivado lido só do evento — "Este Edital partiu do modelo do GPS «nome», versão N", o edital de referência, a data da âncora, os itens a revisar por categoria com link para a etapa, nenhum link de gestão — num ramo próprio de `_origem_reaproveitada` e no template (FR-10425, FR-10429; UX-2106), em `processo_seletivo/interface/views.py` e `processo_seletivo/interface/templates/interface/compor_base.html`
- [X] T032 [US2] A origem mais recente entre as três operações, e o rótulo da trilha da operação nova em `_motivo_legivel` (research T-005, T-007), em `processo_seletivo/interface/views.py`
- [X] T033 [US2] `aplicacoes_do_modelo_de_referencia(chave, versao=None)` lendo a trilha (FR-10427), em `processo_seletivo/editais/application/modelos_de_referencia.py`
- [X] T034 [US2] `reconstruir(evento)`: carrega o arquivo pela chave e pela versão, confere o resumo do arquivo, eleva até `esquema`, desloca pela âncora registrada e devolve o conteúdo com o resumo (research T-014; FR-10426), em `processo_seletivo/editais/application/modelos_de_referencia.py`
- [X] T035 [US2] Testes, com um catálogo de teste substituído por fixture: versão 2 lançada não muda o derivado da 1 nem o evento dele; o banner continua nomeando a 1; a aplicação seguinte entrega a 2; o modelo retirado deixa de ser oferecido e o banner do derivado continua; a chave e a versão do evento apontam exatamente um arquivo; a reconstrução confere, também com um degrau fictício acrescentado depois da aplicação (SC-4203, SC-4204, SC-4210), em `tests/integration/editais/test_versoes_de_referencia.py`
- [X] T036 [US2] Teste de interface do banner e do rótulo da trilha, e de que o banner some depois da publicação, em `tests/interface/test_modelos_de_referencia.py`

## Phase 6: User Story 4 — A pessoa sabe o que revisar, e de onde veio o texto (P1)

**Goal**: os trechos, onde estiverem, e os anexos esperados no detalhe e no banner; nada disso no documento.

**Independent Test**: aplicado o modelo sintético, o banner nomeia o trecho de cada espécie com o lugar, e o anexo esperado em "Anexos"; a prévia do documento não contém origem, limitação nem motivo.

- [X] T037 [US4] Os trechos com o lugar de cada um e a espécie, e os anexos esperados, no detalhe ("O que você revisa") e no banner, com o caminho para a etapa (FR-10450, FR-10451, FR-10456; UX-2106), em `processo_seletivo/interface/templates/interface/modelo_de_referencia.html` e `processo_seletivo/interface/templates/interface/compor_base.html`
- [X] T038 [US4] Testes: o trecho no nome de um Perfil aparece no banner com o lugar; o anexo esperado aparece em "Anexos"; a prévia do documento do derivado não contém a origem das seções, as limitações nem os motivos (FR-10458, SC-4211); o modelo de sorteio diz que a extração não vem (FR-10412), em `tests/interface/test_modelos_de_referencia.py`
- [X] T039 [US4] Teste de que nenhuma regra de submissão ou de publicação foi acrescentada: os achados de um derivado e de um Edital composto à mão com o mesmo conteúdo são iguais (FR-10453), em `tests/integration/editais/test_aplicacao_de_referencia.py`

## Phase 7: User Story 5 — Os modelos do GPS convivem com os da instituição (P2)

**Goal**: as duas origens lado a lado, sem que a da `188` mude.

**Independent Test**: com um modelo da instituição e o modelo sintético, a biblioteca mostra os dois em suas seções, a busca alcança os dois, e o derivado do modelo da instituição não muda.

- [X] T040 [US5] Testes de convivência: duas seções na ordem de D-009; o filtro que esvazia uma seção a diz vazia sem esconder a outra; nome igual nas duas origens com etiquetas distintas; curador sem ação no modelo do GPS e "Fora da biblioteca" só com os da instituição; o banner e a trilha de um derivado de modelo da instituição iguais aos de antes (FR-10437), em `tests/interface/test_modelos_de_referencia.py`
- [X] T041 [US5] A linha da seção "Modelos do GPS" com o catálogo vazio ("Esta versão do GPS ainda não traz modelos"), e o teste dela, em `processo_seletivo/interface/templates/interface/modelos_de_edital.html` e `tests/interface/test_modelos_de_referencia.py`

## Phase 8: A primeira leva (US1) — corre em paralelo às fases 3 a 7

**Goal**: os modelos 1, 2, 3, 5 e 8 no catálogo, cada um só depois da conferência e da revisão de domínio.

**Independent Test**: T025, T028 e T029 verdes para cada modelo incluído; para cada um dos cinco, a evidência da revisão ou o registro de que ficou fora.

**Executada em 21/12, a pedido do usuário, sem esperar a designação de Q-MR-6** (branch
`claude/201-primeira-leva`). A revisão de domínio de cada modelo é **proposta do agente**, com a
resposta recomendada a cada pergunta do roteiro; **o merge do PR é a aprovação do usuário**, e as
respostas recomendadas passam a ser a revisão. **Desvio de T051**: um PR só, com **um commit por
modelo**, em vez de um PR por modelo — um modelo recusado sai do PR revertendo o commit dele, sem
tocar os outros.

**A leva mudou por decisão do usuário de 21/12** (spec, Clarifications): ficam os modelos **1, 2, 3,
4, 6 e 8**. **O 5 e o 7 saem** — o 14/2026 e o 114/2026 seguem o art. 20 da Portaria CAPES nº
309/2024, e o GPS não representa grupos de prioridade; esperam uma spec deles. **O 4 entra sem a
reserva da SECTI** (T059) e **o 6 com a PPIQ única e a tabela que recomeça da 1ª** (T060).

- [X] T042 [US1] Roteiro de desenvolvimento `scripts/gerar_modelo_de_referencia.py`: recusa produção e exige `REFERENCIA_BANCO` igual ao banco conectado; cria Processo e Edital da Unidade de teste; importa o arquivo-modelo de `doc/biblioteca-de-modelos-2026-12-16/modelos/` com as respostas do catálogo de 16/12 e completa a Classificação pelo `replace_draft` (os passos 2 e 3 de `doc/biblioteca-de-modelos-2026-12-16/scripts/construir_biblioteca.py`, **sem** submeter nem publicar); com `--exportar`, grava `vN.json` (chaves ordenadas, indentação 2) com `edital_snapshot`, esqueletos de `origem_das_secoes`, `trechos`, `anexos_esperados` e `verificacao` — os anexos esperados já pré-preenchidos com os rótulos das advertências `attachment_cited_without_label` —, e imprime os dois resumos (research T-012)
- [X] T043 [US1] Conferir as limitações dos cinco modelos na versão atual do GPS — cada uma confirmada, resolvida ou mudada, com a `193` e a `199` já sabidas (research T-013) — e registrar em `doc/conferencia-dos-modelos-de-referencia-2026-12.md`. É trabalho técnico, contra o código, e não espera a revisão de domínio (FR-10440)
- [X] T044 [US1] Modelo 1: gerar num banco descartável com T042; reescrever pela tela Conteúdo, e pelos nomes de Perfis, Eventos e documentos, o que só valia para o Cefor; reescrever as remissões ao Anexo I para o Cronograma; exportar `processo_seletivo/editais/referencia/modelos/ingresso-por-sorteio-sem-reserva/v1.json` e preencher `origem_das_secoes`, `trechos`, `anexos_esperados` e `verificacao` com as cláusulas da tabela de research T-009 (FR-10448 a FR-10450, FR-10456, FR-10457, FR-10459)
- [X] T045 [P] [US1] Modelo 2, como T044, em `processo_seletivo/editais/referencia/modelos/chamada-publica-por-sorteio/v1.json`
- [X] T046 [P] [US1] Modelo 3, como T044, em `processo_seletivo/editais/referencia/modelos/ingresso-por-sorteio-com-reserva/v1.json`
- [X] T047 [P] [US1] Modelo 5, como T044, em `processo_seletivo/editais/referencia/modelos/bolsistas-por-titulos-e-entrevista/v1.json` — **fora da leva, por decisão do usuário de 21/12** (M5-6: os grupos de prioridade da Portaria CAPES nº 309/2024): sem `v1.json`, com o registro em `doc/revisao-de-dominio-dos-modelos-de-referencia/bolsistas-por-titulos-e-entrevista.md`. O modelo 7 sai pelo mesmo motivo
- [X] T048 [P] [US1] Modelo 8, como T044, em `processo_seletivo/editais/referencia/modelos/bolsista-por-carta-e-entrevista/v1.json`
- [X] T059 [US1] Modelo 4 (decisão de 21/12), como T044, em `processo_seletivo/editais/referencia/modelos/ingresso-por-titulos-com-reserva/v1.json`: o quadro de cada polo é o do público geral do 154/2025 (25, 2 e 9), sem a reserva da SECTI no quadro nem no texto, e o detalhe avisa que reserva a um público específico pede Perfis separados
- [X] T060 [US1] Modelo 6 (decisão de 21/12), como T044, em `processo_seletivo/editais/referencia/modelos/cadastro-de-reserva-por-titulos-com-reserva-de-vagas/v1.json`: as posições de indígenas e quilombolas viram PPIQ, e o texto diz PPIQ; depois da 50ª, a tabela recomeça da 1ª (a resposta institucional registrada pela `184`), e o texto o diz
- [ ] T049 [US1] **Revisão de domínio do modelo 1**, pelo [roteiro](revisao-de-dominio.md): a pessoa designada (Q-MR-6) responde a C-1 a C-5 e a M1-1 a M1-7, lê a prévia do documento de um derivado e registra tudo em `doc/revisao-de-dominio-dos-modelos-de-referencia/ingresso-por-sorteio-sem-reserva.md`. **Encerra** quando existem as quatro evidências do roteiro (registro respondido, respostas aplicadas ao `v1.json`, prévia lida e guardada, entrada no catálogo com a verificação verde). Uma resposta "fora" encerra com o registro e sem a entrada (FR-10441) — **preparada como proposta do agente em 21/12** (registro com a resposta recomendada a cada pergunta, a prévia e a entrada no catálogo); **encerra com o merge do PR**, que é a aprovação do usuário
- [ ] T050 [US1] **Revisão de domínio dos modelos 2, 3, 4, 5, 6 e 8**, como T049, cada um com o seu registro; o M5-6 (grupos de prioridade) e o M8-3 (desempate pela idade) são as respostas que mais provavelmente mudam quem é selecionado, e por isso vêm primeiro — **preparada como proposta do agente em 21/12**, como T049; o modelo 5 **fora** por decisão do usuário, e as perguntas decididas do 4 e do 6 respondidas por ela; **encerra com o merge do PR**
- [X] T051 [US1] Para cada modelo com a revisão encerrada: registrar a versão em `processo_seletivo/editais/referencia/catalogo.py` (resumos, data, revisão, conferência, âncora) e rodar `tests/integration/editais/test_modelos_de_referencia.py` e `tests/interface/test_modelos_de_referencia.py` com ele; um PR por modelo — **feita para os modelos 1, 2, 3, 4, 6 e 8**, num PR só com um commit por modelo (o desvio está no início desta fase)

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T052 [P] Matriz de rastreabilidade cobrindo FR-10400 a FR-10459, SC-4200 a SC-4211 e UX-2100 a UX-2108, em `specs/201-modelos-de-referencia-do-gps/rastreabilidade.md`
- [ ] T053 [P] Nota das Novidades pela curadoria (`doc/curadoria-das-novidades.md`): título que promete o ganho, duas frases em "você", um "Na prática", nenhuma palavra do sistema, em `processo_seletivo/novidades/novidades.toml` — quando o primeiro modelo real entrar no catálogo, e não antes
- [X] T054 [P] Atualizar `doc/biblioteca-de-modelos-2026-12-16/07-disponibilizacao.md` com o quarto caminho — o modelo do GPS, em toda instalação — e o achado B-1 de `06-lacunas-do-gps.md` como respondido por esta feature, sem reescrever o resto do trabalho de 16/12
- [X] T055 `CLAUDE.md`: um parágrafo curto nas armadilhas — versão lançada não se edita, o roteiro de geração não publica, o teste por modelo prova compatibilidade e não adequação — só se a implementação confirmar que alguém tropeçaria nisso
- [X] T056 `cd backend && make lint check test-pg DB_NAME=ps_201`, sozinha no cluster; registrar os números de passados e pulados e conferir que o `M` do `make preparar` não mudou
- [X] T057 Percorrer `specs/201-modelos-de-referencia-do-gps/quickstart.md` num banco recém-preparado (`ps_201_demo`) e registrar o resultado
- [ ] T058 SC-4209 (validação humana, pendente): sessão com a equipe, um elaborador que nunca usou o GPS escolhe o modelo para um problema descrito e chega ao rascunho completo; registrar o tempo e o que travou

## Dependencies & Execution Order

- **Setup (T001–T002)** → **Foundational (T003–T013)** → as histórias.
- **US1 (T014–T027)** é o MVP, com o modelo sintético: T014 → T015 → T016 → T017; as telas (T018–T026) depois de T015; T027 em paralelo com as telas.
- **US3 (T028–T030)** depende de T015. Pode correr junto das telas da US1.
- **US2 (T031–T036)** depende de T015; T034 depende de T005.
- **US4 (T037–T039)** depende de T020 e T031.
- **US5 (T040–T041)** depende de T021.
- **A primeira leva (T042–T051)** depende só da Foundational para começar: T042 e T043 correm junto das fases 3 a 7; T044–T048 dependem de T042; T049–T050 dependem de T044–T048 e da pessoa designada (Q-MR-6); T051 depende de T028–T029 e da revisão encerrada de cada modelo.
- **Polish (T052–T058)** por último; T056 sozinha no cluster.

## Parallel Example

```text
# Foundational, depois de T003–T006:
T007 → T008 (mesmo arquivo)  ‖  T009  ‖  T010
T011 ‖ T012 ‖ T013  (testes unitários)

# US1, depois de T015:
T018–T024 telas  ‖  T027 autorização  ‖  T028–T030 verificação (US3)

# A primeira leva, enquanto o código anda:
T042 roteiro ‖ T043 conferência das limitações
T045 ‖ T046 ‖ T047 ‖ T048  (depois de T044 validar o roteiro; um banco descartável para cada um)
```

## Implementation Strategy

1. **MVP**: Setup, Foundational e US1 com o modelo sintético. O critério central (SC-4200) fica
   provado pelas telas, e o código pode ir à `main` com o catálogo vazio.
2. **Guarda**: US3, antes de qualquer modelo real entrar.
3. **Rastreio e revisão**: US2 e US4.
4. **Convivência**: US5.
5. **A primeira leva**, em paralelo desde o começo, um modelo de cada vez: gerar, revisar o texto,
   responder ao roteiro, registrar, um PR por modelo.
6. **Fechamento**: matriz, Novidades, documentação de 16/12, suíte inteira, roteiro.

O caminho crítico da **entrega** é a revisão de domínio (T049, T050) e a designação de quem a faz
(Q-MR-6); o da **implementação** não passa por ela.
