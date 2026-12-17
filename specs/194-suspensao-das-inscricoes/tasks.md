# Tasks: Suspensão e retomada das inscrições

**Input**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: exigidos. O Princípio V pede cobertura específica de autorização e concorrência, e as
garantias desta feature moram no banco (gatilho, trava, privilégio). Rodar contra PostgreSQL, com o banco
`ps_194` (`make test-pg DB_NAME=ps_194`), passando como variável do `make` e não do ambiente
(`CLAUDE.md`). Durante o trabalho, o diretório que a tarefa toca; a suíte inteira só no fim, sozinha no
cluster.

**Escopo**: incremento A (Foundational, US1, US2, US6), incremento B (US3, US5), incremento C (US4, US7 e
Polish). Caminhos relativos a `backend/`, salvo os que começam por `../`.

**Antes de começar**: medir de novo o `M` (`len(TABELAS_APPEND_ONLY)`, 87 em 17/12), o lote PDF/A
(`len(EXEMPLARES)`, 11), as migrations de `inscricoes` (10) e de `avisos` (5), e conferir se o PR #625
(`193`) e o #627 (auditoria) já entraram na `main` (plano, *Coordenação*).

## Phase 1: Setup

- [X] T001 Ambiente isolado: `uv sync --extra dev --extra navegador`; `.env` da worktree com
  `DB_NAME=ps_194` e `POSTGRES_DB=ps_194`; `make preparar DB_NAME=ps_194`, conferindo que a linha da
  proteção não começa por zero.
- [X] T002 Chave `SUSPENSAO_DAS_INSCRICOES`: `true` em `config/settings/base.py` e
  `_booleano("SUSPENSAO_DAS_INSCRICOES", "false")` em `config/settings/production.py`, ao lado da
  `COMUNICADOS_DO_EDITAL`. Acrescentar o caso do padrão desligado em
  `tests/test_configuracao_producao.py`, ao lado do da `192`. Referências: FR-9692, T-011.

## Phase 2: Foundational

A régua do período muda de assinatura aqui, e **todo** chamador quebra até passar a suspensão. Nada de
história começa antes de a suíte do diretório tocado voltar a verde, sem nenhuma suspensão no banco: o
comportamento tem de ser idêntico ao de hoje.

### A régua

- [X] T003 Régua em `processo_seletivo/inscricoes/domain/periodo.py`:
  - `SUSPENSO = "suspenso"`;
  - `Periodo` com `suspensa_desde: datetime | None = None` e `antes_da_abertura: bool = False`;
  - `periodo_de_inscricoes(conteudo, agora, *, suspensao)`, **sem padrão**, com os quatro passos de T-003;
  - `admite_cancelamento(*, status, periodo)`: Edital `PUBLICADO` e período `aberto` ou `suspenso` (T-013);
  - `recebe_inscricoes(*, status, conteudo, agora, suspensao)`, também obrigatório.

  O valor `Suspensao(desde, numero)` em `processo_seletivo/inscricoes/domain/suspensao.py`. Referências:
  FR-9620, FR-9621, FR-9622, FR-9634, FR-9672, FR-9674, T-003.
- [X] T004 [P] Testes da régua em `tests/unit/inscricoes/test_periodo_suspenso.py`, uma tabela de casos:
  - sem suspensão: os quatro estados de hoje, idênticos;
  - suspensão com período aberto: `suspenso`, não aberto;
  - suspensão antes do início: `suspenso` com `antes_da_abertura`; retomada antes do início: `futuro`;
  - término passado com suspensão aberta: `encerrado` com `suspensa_desde`;
  - o mesmo, com o término estendido por Retificação: `suspenso` de novo;
  - período declarado cancelado e não designado: a suspensão é ignorada;
  - `admite_cancelamento` em cada estado.

  Referências: FR-9621, FR-9672, FR-9674.

### Os atos no banco

- [X] T005 Modelos `SuspensaoDasInscricoes` e `RetomadaDasInscricoes` em
  `processo_seletivo/inscricoes/models.py`, com os campos e as constraints de `data-model.md`. Os dois
  são append-only no ORM: `save` e `delete` recusam, como `CancelamentoDaInscricao`. Referências: FR-9600,
  FR-9610, FR-9683, T-002.
- [X] T006 Migration `processo_seletivo/inscricoes/migrations/0011_suspensao.py`:
  - as duas tabelas, o `UniqueConstraint(edital, numero)` e o `CHECK` do motivo;
  - os gatilhos append-only, no molde de `processo_seletivo/comunicados/migrations/0001_comunicados.py:18-55`;
  - o gatilho `BEFORE INSERT` que recusa a segunda suspensão aberta do Edital (T-002);
  - `proteger`/`desproteger` só em PostgreSQL.

  Ajustar a contagem por app em `tests/migrations/test_migrations.py`. Referências: FR-9602, FR-9610,
  FR-9683.
- [X] T007 As duas tabelas em `TABELAS_APPEND_ONLY` (`processo_seletivo/seguranca/papeis.py`). Ajustar as
  contagens dos testes de migrations e de permissões. Referências: FR-9683, T-018.
- [X] T008 [P] Testes de banco em `tests/integration/suspensao/test_append_only.py`:
  - `save` recusa nos dois modelos;
  - `UPDATE` e `DELETE` pelo papel de execução falham por privilégio;
  - os gatilhos recusam como superusuário;
  - a segunda suspensão aberta é recusada pelo gatilho, com a aplicação contornada;
  - a segunda retomada da mesma suspensão é recusada pela unicidade.

  Referências: FR-9602, FR-9610, FR-9683.
- [X] T009 Leituras em `processo_seletivo/inscricoes/application/suspensao.py`:
  `suspensao_aberta(edital_id)` e `suspensoes_abertas(edital_ids)`, uma consulta cada. Referência: T-004.

### Os chamadores da régua

Cada tarefa passa a suspensão obtida por T009 e não muda comportamento. O mapa completo está no plano,
§ *Leitores da régua*.

- [X] T010 Recebimento: `processo_seletivo/inscricoes/application/rascunho.py` (`:181`, `:460`),
  `submissao.py` (`:145`, `:218`) e `requerimentos/application/preencher.py` (`:207`), com a suspensão lida
  **sob a trava**, depois de reler a versão. Referências: FR-9620, FR-9623.
- [X] T011 Cancelamento da titular: `processo_seletivo/inscricoes/application/cancelamento.py:115-120`
  passa a ler `admite_cancelamento`, e não `recebe_inscricoes`; `processo_seletivo/portal/cancelamento.py:258`
  oferece a ação pela mesma função. As recusas da FR-9202 da `190` não mudam. Referências: FR-9634, T-013.
- [X] T012 [P] Portal: `processo_seletivo/portal/views.py` (`:160`, `:377` em lote, `:686`, `:1685`,
  `:1769`) e `portal/ficha.py:385`. Referência: T-004.
- [X] T013 [P] Gestão: `processo_seletivo/interface/andamento.py` (`:2142`, `:2201`), `visao_geral.py`
  (`:444`, `:609` em lote), `supervisao.py` (`:374`, `:460` em lote), `relatorio_do_edital.py` (`:608`,
  `:679`), `views.py:7784` e `centro.py:560`. Referência: T-004.
- [X] T014 [P] Conjunto e sorteio: `processo_seletivo/avaliacoes/application/distribuicao.py:159`,
  `divulgacao/application/inscricoes.py:403`, `sorteios/application/previa.py` (`:125`, `:277`, `:506`) e
  `sorteios/application/relacao.py:97`. Referência: T-012.
- [X] T015 [P] Encerramento: `processo_seletivo/processos/application/pendencias_do_edital.py`
  (`:143-159`, `:286-294`). Referência: T-012.
- [X] T016 [P] Domínio puro: `processo_seletivo/editais/domain/fase_do_evento.py:68` e quem a chama
  (`interface/agenda.py:449,532`); o `Contexto` do Assistente ganha `suspensao`
  (`duvidas/domain/estruturas.py:134`), preenchido em `duvidas/application/consultar.py`, e
  `duvidas/domain/{respostas,fontes,explicacao}.py` o repassam. Referência: T-004.
- [X] T017 [P] Validação do conteúdo: `processo_seletivo/editais/domain/validation.py` (`:3306`, `:3724`,
  `:3769`) passa `suspensao=None`, com o comentário de que antes da publicação não há ato possível.
  Referência: T-003.
- [X] T018 Exaustividade em `tests/test_exaustividade_do_periodo.py`: para cada mapa de estado do período
  (os cinco de T-005 e os templates de § *medições* do research), o estado `suspenso` tem resposta
  definida e diferente de "não iniciada", "não designado", "não declara período" e "sem impedimento".
  Neste ponto o teste falha de propósito: os ramos entram nas histórias, e ele fica verde no fim da US5.
  Marcá-lo `xfail(strict=True)` com o motivo, e tirar a marca na T058. Referências: FR-9622, T-005.

### Autorização e comando
  *Feita sem o `xfail`: os ramos que ela cobra entraram já no incremento A — o Centro, a vitrine,
  a fase do Evento, o encerramento e a linha do andamento.*
- [X] T019 Capacidade `inscricoes:suspender`, só no `"gestor"`, em
  `processo_seletivo/interface/identidade.py:71-90`, com a frase em `DESCRICOES` e o comentário de que ela
  não é a de cancelar. Teste de papel em `tests/authorization/test_papel_da_suspensao.py`, no molde de
  `tests/authorization/test_papel_do_comunicado.py`, e a lista do Gestor em
  `tests/authorization/test_finalizacao.py`. Referências: FR-9680, T-007.
- [X] T020 `comando_de_suspensao` em `processo_seletivo/inscricoes/application/suspensao.py`, no molde de
  `processo_seletivo/comunicados/application/comando.py:189-209`: chave (404), `command_context()`, trava
  do Processo `FOR UPDATE`, releitura do Edital, autorização (404 fora do escopo, 403 dentro sem a
  capacidade), estado, `reserve`. Referências: FR-9670, FR-9680, FR-9681, FR-9692, T-006.

**Checkpoint**: `make test-pg DB_NAME=ps_194` nos diretórios tocados, verde, com zero suspensões.

## Phase 3: User Story 1 — suspender as inscrições com o período aberto (P1) 🎯 MVP

**Goal**: o cenário 1 do quickstart. **Independent Test**: suspender pela interface; o envio posterior
recusado; o rascunho legível; a página diz "suspensas"; nenhuma data muda (SC-3400, SC-3401, SC-3404).

### Documento e prévia

- [X] T021 [US1] Documento em `processo_seletivo/inscricoes/infrastructure/documento_da_suspensao.py`:
  `render_suspensao_pdf(conteudo, previa=False)`, sobre `Composicao(metrica=METRICA_DO_EDITAL)` e
  `render_documento(..., estrito=True)`, no molde de `divulgacao/infrastructure/documento_da_validade.py:86-114`;
  título "Suspensão das inscrições nº N — Edital nº …"; o texto montado pelo GPS (FR-9642) e o motivo em
  parágrafo próprio, rotulado; a prévia com `marca="PRÉVIA"`. Referências: FR-9640, FR-9641, FR-9642,
  FR-9644, T-009.
- [X] T022 [P] [US1] Testes do documento em `tests/unit/inscricoes/test_documento_da_suspensao.py`:
  determinístico; título e número; as frases obrigatórias da FR-9642; nenhuma de "encerradas",
  "prorrogado", "cancelado"; composto em menos de 1 s. Referências: FR-9642, FR-9643.
- [X] T023 [US1] Prévia e assinatura em `processo_seletivo/inscricoes/application/suspensao.py`:
  `previa_da_suspensao(...)` com número, alcance e período publicado, e a assinatura de T-008; detecção de
  CPF no motivo, reusando `processo_seletivo/comunicados/domain/texto.py:148` (`cpfs`), e o limite de 10 a
  1.000 caracteres. Referências: FR-9603, FR-9605, FR-9644, FR-9679, FR-9684, T-008.

### O ato

- [X] T024 [US1] `suspender(...)` em `processo_seletivo/inscricoes/application/suspensao.py`, conforme
  `contracts/atos.md`: recusas `nada_a_suspender` e `ja_suspensas` (a régua relida sob a trava); número
  `max + 1`; autoridade e unidade por `contexto_do_ato` e `colunas_da_unidade`
  (`publicacoes/application/contexto_do_ato.py:51,83`); documento composto; alcance gravado; trilha por
  `auditar` (`avaliacoes/application/trilha.py:28`) com a operação `SUSPENDER_INSCRICOES`; idempotência.
  `IntegrityError` do banco vira 409 `conflict`. Referências: FR-9600, FR-9601, FR-9602, FR-9604, FR-9671,
  FR-9673, FR-9682, T-019.
- [X] T025 [P] [US1] Testes do ato em `tests/integration/suspensao/test_suspender.py`: cada recusa do
  contrato com o seu código; o ato grava o que o data-model diz; datas do Cronograma e inscrições
  idênticas antes e depois (SC-3404); idempotência sem segundo ato; prévia desatualizada recusa.
  Referências: FR-9600 a FR-9605, FR-9673, FR-9677, FR-9679.
- [X] T026 [P] [US1] Concorrência em `tests/integration/suspensao/test_concorrencia.py` (transacional,
  duas conexões): 100 pares envio × suspensão, nenhum envio aceito depois do instante da suspensão; 100
  pares de suspensões concorrentes, exatamente uma por par. Referências: FR-9670, FR-9671, SC-3401,
  SC-3402.

### Avisos
  *O padrão do teste é 25 pares (`SUSPENSAO_PARES_CONCORRENTES`); a medição com 100, da SC-3401 e
  da SC-3402, passou em 17/12, em série, no banco `ps_194_conc`.*
- [X] T027 [US1] Origens `SUSPENSAO` e `RETOMADA` em `processo_seletivo/avisos/domain/nomes.py` (`ORIGENS`,
  `ORIGEM_POR_EXTENSO`) e coluna `ato_da_suspensao` em `processo_seletivo/avisos/models.py`; migration
  `processo_seletivo/avisos/migrations/0006_origem_suspensao.py` no molde da `0005_origem_coincidencia.py`,
  com os quatro CHECKs recriados e o CHECK novo da coluna. Ajustar a contagem por app. Referências:
  FR-9648, T-010.
- [X] T028 [US1] Lote dentro do ato em `processo_seletivo/inscricoes/application/suspensao.py`
  (`criar_avisos_da_suspensao`), no molde de `agendamento/application/avisar.py:82-145`: chave de avisos,
  destinatários (rascunhos e `SUBMETIDA`) com `enderecos_das_inscricoes`, dedupe por `identity_subject`,
  idempotência, `bulk_create`. Os textos da suspensão nos dois casos (`contracts/telas.md` §7), em
  `avisos/application/despacho.py:357-372`, sem o motivo. Referências: FR-9646, FR-9647, FR-9648, FR-9677,
  FR-9678.
- [X] T029 [P] [US1] Testes dos avisos em `tests/integration/suspensao/test_avisos.py`: um aviso por pessoa
  (rascunho, enviada, e quem tem os dois recebe um só); nenhum com a chave de avisos desligada, e o ato
  publicado mesmo assim; sem rascunho, sem aviso; o corpo sem o motivo; o despacho não altera nada.
  Referências: FR-9646 a FR-9648, FR-9677, FR-9678, SC-3409.

### Gestão

- [X] T030 [US1] Cartão "Interromper o Edital" em `processo_seletivo/interface/acoes.py:287-327` e
  `interface/templates/interface/centro_do_edital.html:383-392`: as três ações, a marca reversível ou
  irreversível, a linha sem link com o motivo quando não há o que suspender, e nada de suspender com a
  chave desligada (`contracts/telas.md` §1). Referências: FR-9656, UX-1400.
- [X] T031 [US1] Tela de suspender: views em `processo_seletivo/interface/suspensao.py`, rotas
  `editais/<uuid>/inscricoes/suspender` e `.../previa.pdf` em `interface/urls.py`, template
  `interface/templates/interface/suspender_inscricoes.html` e `interface/static/interface/telas/suspensao.{css,js}`,
  conforme `contracts/telas.md` §2: o que faz, o alcance, motivo e autoridade
  (`_escolha_da_autoridade.html`), prévia na mesma página, publicação desabilitada depois de mudar o
  motivo. Referências: FR-9605, FR-9644, FR-9659, FR-9678, UX-1401, UX-1402, UX-1405.
- [X] T032 [US1] Portas: `interface/suspensao.py` em `MODULOS_DE_VIEW` (`tests/test_gramatica_das_portas.py:30`)
  e a linha da `194` no inventário `../specs/033-navegacao-por-capacidade/inventario-das-negativas.md`
  (tabela "O que mudou"). Referência: FR-9681.
- [X] T033 [P] [US1] Testes da gestão em `tests/interface/test_suspensao_gestao.py` e
  `tests/interface/test_suspensao_permissoes.py`: o cartão por papel e por chave; a tela com o alcance; a
  publicação pela interface; 403 e 404; nenhuma ação com a chave desligada (SC-3407). Referências:
  FR-9656, FR-9680, FR-9681, FR-9692, SC-3407.

### Portal

- [X] T034 [US1] Frase e marca do período em `processo_seletivo/portal/templates/portal/_periodo.html:16-38`,
  `_cartao_da_selecao.html` e `portal/leitura.py:285-321` (marca "Suspensa"), com o link para o documento;
  o desfecho do Edital continua vencendo. Referências: FR-9650, UX-1403.
- [X] T035 [US1] "Edital e documentos": `documentos_publicos(edital)` em
  `processo_seletivo/inscricoes/application/suspensao.py`, contexto em `portal/views.py:786-816`, laço em
  `portal/templates/portal/_documentos_do_edital.html`, condição de `selecao.html:557`, e a rota
  `<uuid:edital_id>/suspensoes/<int:numero>/documento.pdf` em `portal/urls.py`, servindo os bytes
  gravados. A rota pública **não** passa pela chave. `documentos_publicos` é o **único** leitor público
  dos documentos, e a rota do PDF passa por ele: é o ponto onde a decisão da G-2 da `192` se encaixará,
  como o seletor público dos comunicados. Referências: FR-9640, FR-9685, FR-9693.
- [X] T036 [P] [US1] Testes do portal em `tests/portal/test_suspensao_publica.py`: cabeçalho e vitrine com
  "Inscrições suspensas desde …" e a marca; sem "Faltam N dias" (regressão: a condição já exclui); o
  documento em "Edital e documentos" e o PDF; a página igual com a chave desligada (FR-9693). Referências:
  FR-9650, FR-9640, FR-9693.

**Checkpoint**: o cenário 1 do quickstart pela interface, exceto os passos 7 e 8 (US3).

## Phase 4: User Story 2 — retomar antes do término publicado (P1)

**Goal**: o cenário 2. **Independent Test**: suspender e retomar; o envio volta; o rascunho guardado é
enviado; nenhuma superfície diz "prorrogado".

- [X] T037 [US2] Documento da retomada em
  `processo_seletivo/inscricoes/infrastructure/documento_da_suspensao.py`: `render_retomada_pdf`, com o
  instante, o término que vale e a Retificação citada (nula nesta fase). Testes em
  `tests/unit/inscricoes/test_documento_da_suspensao.py`. Referências: FR-9640, FR-9642, FR-9643.
- [X] T038 [US2] `previa_da_retomada` e `retomar(...)` em `processo_seletivo/inscricoes/application/suspensao.py`,
  conforme `contracts/atos.md`: recusas `nao_ha_suspensao`, `termino_publicado_passou` e as comuns;
  `termino_que_vale`; trilha `RETOMAR_INSCRICOES`; avisos aos rascunhos (texto da retomada em
  `avisos/application/despacho.py`). Referências: FR-9610, FR-9611, FR-9612, FR-9614, FR-9615, FR-9646.
- [X] T039 [US2] Tela de retomar: rota `editais/<uuid>/inscricoes/retomar`, template
  `interface/templates/interface/retomar_inscricoes.html`, a linha "Retomar as inscrições" no cartão,
  conforme `contracts/telas.md` §1 e §3. Rota pública `<uuid:edital_id>/retomadas/<int:numero>/documento.pdf`.
  Referências: FR-9615, FR-9656.
- [X] T040 [US2] Histórico na página do Edital: `historico(edital)` e a seção com os pares
  suspensão–retomada, autoria, motivo, alcance, documentos e o link para o Histórico filtrado.
  Referência: FR-9658.
- [X] T041 [P] [US2] Testes em `tests/integration/suspensao/test_retomar.py`: o envio volta até o término
  publicado; o rascunho guardado é enviado sem perda (SC-3404); a segunda retomada recusada; 100 pares de
  retomadas concorrentes (SC-3402); suspender de novo cria a nº 2. Referências: FR-9610, FR-9611, FR-9616,
  SC-3402, SC-3404.
- [X] T042 [P] [US2] Regressão da prorrogação em `tests/portal/test_suspensao_publica.py`: depois de
  suspender e retomar, o Kit (`interface/kit_textos.py:63-69`, `kit_peca.py`), o relatório do Edital e a
  página não dizem "prorrogado". Referência: FR-9654.
  *A página pública está coberta; o Kit e o relatório entram no percurso da T056 (US5).*
**Checkpoint**: incremento A completo junto da US6 — parar e voltar pela interface.

## Phase 5: User Story 6 — a comissão não fecha o conjunto durante a suspensão (P2)

**Goal**: o cenário 5. **Independent Test**: suspenso, distribuir e congelar a relação recusam; encerrar
recusa; cancelar passa.

- [X] T043 [US6] `processo_seletivo/avaliacoes/domain/conjunto.py`: `EM_CURSO` com `SUSPENSO` (`:42`) e a
  redação da suspensão em `recusa_por_inscricoes_em_curso` (`:68-94`), dizendo o que fazer. Referências:
  FR-9659, FR-9660, T-012.
- [X] T044 [US6] `processo_seletivo/processos/application/pendencias_do_edital.py`: impedimento
  `PERIODO_SUSPENSO` em `_do_periodo` (`:143-159`), com a frase em `frase` (`:320`); `_dos_rascunhos`
  conta os rascunhos do Edital suspenso. Referências: FR-9661, T-012.
- [X] T045 [P] [US6] Testes em `tests/integration/suspensao/test_conjunto_e_encerramento.py`: distribuir,
  congelar a relação e aferir recusam com a frase; encerrar recusa com `PERIODO_SUSPENSO`; cancelar
  passa, a retomada é recusada depois, e as superfícies dizem "cancelado"; os demais atos do Edital
  (recurso, resultado, convocação) continuam como antes. Referências: FR-9660, FR-9661, FR-9663, FR-9676.

## Phase 6: User Story 3 — a candidata durante a suspensão (P1)

**Goal**: os passos 7 e 8 do cenário 1. **Independent Test**: com rascunho e inscrição enviada, suspender
e abrir as duas pela área do candidato.

- [X] T046 [US3] Rascunho fechado nos três casos em
  `processo_seletivo/portal/templates/portal/_rascunho_fechado.html:8-19` e `portal/views.py:1760`
  (`_rascunho_fechado`), conforme `contracts/telas.md` §5: suspensas, Edital cancelado, período encerrado;
  o rascunho em leitura, sem gravar, anexar nem enviar. Referências: FR-9630, FR-9631, FR-9632, UX-1404.
- [X] T047 [US3] Requerimento em `processo_seletivo/requerimentos/application/selectors.py:104-108`, com a
  mesma distinção. Referências: FR-9632, UX-1404.
- [X] T048 [US3] Inscrição enviada durante a suspensão: a frase em `portal/situacao.py:270, 335-353` e a ação
  de cancelar oferecida pela `admite_cancelamento`. Referências: FR-9633, FR-9634, FR-9655.
- [X] T049 [P] [US3] Testes em `tests/portal/test_suspensao_candidato.py`: as três frases do rascunho e do
  Requerimento, sem "não pode mais ser" fora do terceiro caso; gravar, anexar e enviar recusados; o
  cancelamento da titular aceito durante a suspensão e recusado depois do término (as recusas da `190`
  intactas); a inscrição enviada continua `SUBMETIDA`. Referências: FR-9630 a FR-9634, FR-9655.

## Phase 7: User Story 5 — todas as superfícies dizem "suspensas" (P2)

**Goal**: o cenário 1, passo 6, e o percurso da SC-3403. **Independent Test**: suspender e percorrer cada
superfície da FR-9650 à FR-9659.

- [X] T050 [US5] Cronograma em `processo_seletivo/portal/leitura.py:37-101` e
  `portal/templates/portal/_cronograma.html`: o terceiro ramo, com o período "Suspenso desde …" e os
  Eventos posteriores "a confirmar"; os ramos do cancelado e do encerrado intactos. Referência: FR-9651.
- [X] T051 [P] [US5] Kit em `processo_seletivo/portal/ficha.py:298-330`: `SEM_MATERIAL` com a frase da
  suspensão, e a volta na retomada. Referência: FR-9652.
- [X] T052 [P] [US5] Assistente em `processo_seletivo/duvidas/domain/{respostas,explicacao,estruturas}.py`:
  `SituacaoDeCalendario` com `suspenso` e a referência ao documento, nas respostas fixas (P-01, P-02) e no
  contexto da pergunta livre. Referência: FR-9653.
- [X] T053 [P] [US5] Gestão: `interface/centro.py:560`, `andamento.py:3553-3565`, `visao_geral.py:124,440`
  (`SituacaoDoPeriodo`), `supervisao.py:366`, `relatorio_do_edital.py`, a Agenda pela `fase_do_evento`, e os
  templates `_linha_do_edital*.html`, `visao_geral.html:48-50` e `_consulta.html:66-69` (filtro).
  Referência: FR-9657.
  *Feito também o que a T053 não nomeava: a P-02 e o resumo da situação do Assistente tiravam o
  período suspenso de "Em andamento", e a Agenda o rotula "inscrições suspensas desde". O relatório
  do Edital trata o número de inscrições como parcial também com elas suspensas.*
- [X] T054 [P] [US5] Área do candidato e vitrine: `portal/views.py` (cartão da inscrição),
  `portal/templates/portal/inscricoes.html:75` e `identificacao.html:37`. Referências: FR-9650, FR-9655.
- [X] T055 [US5] Guardião de vocabulário em `tests/test_vocabulario_da_suspensao.py`, com lista literal
  das superfícies e o teste de alcance (molde de `tests/test_vocabulario_do_aviso.py:19-27, 53`): com
  Edital suspenso, nenhuma contém "abertas", "encerradas" (fora da frase da `QE-2`), "Faltam",
  "prorrogado" ou "não pode mais ser". Referências: FR-9643, SC-3403, T-017.
- [X] T056 [P] [US5] Testes das superfícies em `tests/portal/test_suspensao_publica.py` e
  `tests/interface/test_suspensao_gestao.py`: cada superfície diz "suspensas" com a mesma data; depois da
  retomada, todas voltam ao que diriam sem a suspensão. Referências: FR-9650 a FR-9659, SC-3403.

## Phase 8: User Story 4 — retomar com o término passado, e os casos longos (P2)

**Goal**: os cenários 3 e 4. **Independent Test**: suspender, deixar passar o término, recusar a retomada,
retificar, retomar citando a Retificação; e suspender antes da abertura.

- [X] T057 [US4] Retificação citada em `processo_seletivo/inscricoes/application/suspensao.py`: comparar o
  Evento designado da versão da suspensão com o da versão vigente e citar a última Retificação que tocou o
  período (T-014); o documento e a tela da retomada a dizem. Referências: FR-9613, FR-9675.
- [X] T058 [US4] Término passado durante a suspensão: a frase da `QE-2` em `_periodo.html`, na vitrine, no
  Cronograma e nas superfícies da gestão; a tela da retomada sem formulário, com a frase e o link para a
  Retificação a quem a alcança (`contracts/telas.md` §3). Tirar o `xfail` da T018. Referências: FR-9612,
  FR-9621, FR-9674.
- [X] T059 [US4] Suspensão antes da abertura: a frase "Inscrições suspensas antes da abertura, prevista
  para …" nas mesmas superfícies; a retomada antes e depois do início publicado. Referências: FR-9604,
  FR-9672.
- [X] T060 [P] [US4] Testes em `tests/integration/suspensao/test_casos_longos.py`: os cenários 3 e 4 do
  quickstart; uma Retificação do período publicada durante a suspensão muda a data e não retoma; o
  conjunto se fecha no término com a suspensão aberta (a distribuição passa). Referências: FR-9612,
  FR-9613, FR-9662, FR-9672, FR-9674, FR-9675.

## Phase 9: User Story 7 — quem escreve um comunicado é levado ao ato (P3)

**Goal**: o cenário 7. **Independent Test**: a elaboração de comunicado com e sem a capacidade.

- [X] T061 [US7] `processo_seletivo/interface/templates/interface/comunicado_rascunho.html:52`: as duas
  frases de `contracts/telas.md` §6, com o link só para quem tem `inscricoes:suspender`. Referências:
  FR-9690, FR-9664, T-016.
- [X] T062 [US7] Os três testes da `192` revistos na mesma tarefa: `tests/test_vocabulario_do_comunicado.py`
  (`:94-95`, a frase; `:73-77`, que passa a admitir exatamente o link para a suspensão),
  `tests/interface/test_comunicados_gestao.py:60` e `tests/navegador/test_jornada_do_comunicado.py:87`.
  Referências: FR-9690, T-016.

## Phase 10: Polish & Cross-Cutting

- [X] T063 PDF/A, no lote que estiver na `main` no rebase: `Exemplar("suspensao", …)` e
  `Exemplar("retomada", …)` em `tests/pdfa/exemplares.py`, `EXERCITA` em
  `tests/unit/publicacoes/test_conformidade_pdfa.py`, as contagens, `tests/pdfa/test_exemplares.py` e o
  comentário do job `pdfa` em `../.github/workflows/backend.yml`. Referências: FR-9645, SC-3406, T-009.
- [X] T064 [P] Jornada no navegador em `tests/navegador/test_jornada_da_suspensao.py`: os cenários 1 e 2
  inteiros, com o celular a 375 px sem rolagem horizontal. Referências: SC-3400, SC-3408.
- [X] T065 Documentação: em `../CLAUDE.md`, o `M` medido (T-018) na frase das contagens, o lote PDF/A
  medido e a chave `SUSPENSAO_DAS_INSCRICOES` desligada em produção, com o porquê (`QE-4`); em
  `../README.md`, a linha da `194`. A nota das Novidades **não** entra aqui, e
  `../doc/liberacao-dos-comunicados-2026-12-16.md` **não** é tocado. Referências: FR-9691, T-021.
- [X] T066 Matriz `../specs/194-suspensao-das-inscricoes/rastreabilidade.md`, com cada FR, SC e UX e o
  teste correspondente. Rodar `tests/test_citacoes_de_requisito.py`.
- [X] T067 Auditoria de UI/UX no navegador, em `../specs/194-suspensao-das-inscricoes/auditoria-de-ui.md`,
  no molde da da `192`: o quickstart a 1280 × 900 e a 375 × 812, com o Gestor, a Elaboradora e a
  candidata; achados com gravidade e correção; o que não foi verificado. Conferir em especial a prévia
  desabilitada depois de mudar o motivo, a marca "Suspensa" sem a cor de "Encerrada", e o console sem
  violação de CSP. Corrigir antes do PR o que for de gravidade alta. Referências: SC-3405, SC-3408,
  UX-1400 a UX-1405.
- [X] T068 Verificação final: `make lint check` (os dois passos do lint) e `make test-pg DB_NAME=ps_194`,
  sozinho no cluster. Percorrer o quickstart pela interface, com cronômetro nos cenários 1 e 2
  (SC-3405).
  *Feito em 17/12: `make lint check` limpo e `make test-pg DB_NAME=ps_194` com 24027 passando e 25
  pulados, sozinho no cluster (860 s). O cronômetro da SC-3405 fica para a validação humana.*

## Dependencies & Execution Order

- **Setup (T001–T002)** → **Foundational (T003–T020)** → as histórias. Dentro da Foundational, T003
  antes de tudo; T005–T007 antes de T008 e T009; T009 antes de T010–T016; T019 antes de T020.
- **US1 (T021–T036)** é o MVP. **US2 (T037–T042)** depende da US1 (comando, documento, telas). **US6
  (T043–T045)** depende só da Foundational e de T024.
- **US3 (T046–T049)** depende da US1. **US5 (T050–T056)** depende da US1; T055 depois de T050–T054.
- **US4 (T057–T060)** depende da US2 e da US5 (as frases a que ela acrescenta a da `QE-2`).
- **US7 (T061–T062)** depende de T031 (a tela para onde o link aponta).
- **Polish**: T063 depois de T037; T064 depois da US2; T067 antes da T068; T066 e T068 no fim.

### Paralelo

- Na Foundational: T012–T017 em paralelo, depois de T009 (arquivos diferentes); T004 e T008 junto deles.
- Na US1: T022 junto de T023–T024; T025, T026, T029, T033 e T036 depois das respectivas implementações.
- A US6 e a US3 em paralelo com a US2, depois da US1.
- Na US5: T051–T054 em paralelo.

## Implementation Strategy

1. **Foundational primeiro, e verde sem suspensão**: a troca da assinatura da régua é o risco maior, e
   deve terminar com a suíte do diretório tocado idêntica à de antes.
2. **MVP = US1 + US2 + US6 (incremento A)**: parar e voltar, com documento, aviso, a frase do cabeçalho e
   as recusas da comissão. Demonstrável sozinho, e já cobre o risco que motivou a L-1.
3. **Incremento B = US3 + US5**: a verdade em toda superfície e na área do candidato.
4. **Incremento C = US4 + US7 + Polish**: os casos longos, a ponta da `192`, o PDF/A e o navegador.
5. **Um PR**, com um commit por fase. O merge é do usuário. A chave fica desligada em produção até a G-2
   da `192` (`QE-4`).
