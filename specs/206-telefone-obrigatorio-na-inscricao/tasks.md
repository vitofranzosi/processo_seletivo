# Tasks: Telefone obrigatório no envio da inscrição

**Input**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md` desta pasta.
Caminhos de código relativos a `backend/`.

**Testes**: incluídos. O projeto prende cada requisito por teste (Princípio V), e a matriz de
rastreabilidade cobra `FR-`, `SC-`, `UX-` e os casos-limite.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência pendente)
- **[Story]**: US1 a US4, como na spec

---

## Phase 1: Setup

- [x] T001 Preparar o ambiente da worktree: `uv sync --extra dev --extra assistente`, copiar o `.env`, `make preparar DB_NAME=ps_206` e conferir `manage.py migrate --check` pelo código de saída (quickstart)

---

## Phase 2: Foundational (bloqueia as quatro histórias)

- [x] T002 Escrever em `processo_seletivo/inscricoes/domain/pessoais.py` o conjunto `DDDS` (os 67 códigos de área do Brasil), apertar `telefone_valido` (DDD existente; com onze dígitos, o primeiro depois do DDD é 9; os dígitos depois do DDD não são todos iguais; vazio continua válido) e acrescentar `telefone_serve_para_enviar(valor)` — não vazio e válido (R3; FR-11006, FR-11007, FR-11010)
- [x] T003 [P] Testes da validação em `tests/unit/inscricoes/test_pessoais.py`: DDD inexistente recusado, cada DDD da lista aceito, onze dígitos sem o 9 recusado, fixo de dez dígitos aceito, `(27) 99999-9999` e `(27) 3333-3333` recusados, vazio válido para o rascunho e recusado para o envio, número com código de país recusado, forma guardada inalterada (FR-11006 a FR-11010)
- [x] T004 [P] Acrescentar `TELEFONE = "(27) 99999-0000"` a `tests/fixtures/candidato.py`, com o comentário de que é o telefone de toda inscrição que a suíte envia pelo comando (R9)

**Checkpoint**: a validação nova está testada, e a suíte tem a constante.

---

## Phase 3: User Story 1 — Informar o telefone e enviar a inscrição (P1) 🎯 MVP

**Goal**: o envio recusa sem telefone válido; a tela diz o que falta, onde e para quê.

**Independent Test**: tentar enviar sem telefone e conferir a recusa; informar e conferir o envio e o comprovante.

- [x] T005 [US1] Acrescentar a `enviar_inscricao`, em `processo_seletivo/inscricoes/application/submissao.py`, o passo depois da data de nascimento: sem `telefone_serve_para_enviar(travada.telefone)`, `DomainError("phone_required", "Falta informar um telefone válido em Sua inscrição.", 422)`; comentário com o porquê da posição (R2; FR-11000, FR-11001, FR-11005)
- [x] T006 [US1] Testes do comando em `tests/integration/inscricoes/test_envio_sem_telefone.py`: sem telefone recusa e continua rascunho com a mesma revisão; com telefone envia; rascunho com DDD inexistente gravado pelo ORM é recusado; a recusa vem depois de `birth_date_required` e antes de `missing_required_documents`; a enviada guarda o telefone (FR-11000, FR-11001, FR-11005, SC-4800)
- [x] T007 [US1] Reescrever o campo em `processo_seletivo/portal/templates/portal/inscricao.html`: rótulo "Telefone" com a marca de obrigatório, `required aria-required="true"`, a frase de finalidade com `id` ligado por `aria-describedby`, e a recusa junto ao campo quando `telefone_recusado`; o bloco do alto perde `data-recusa` quando a recusa é só a do telefone; atualizar o comentário do bloco (contracts/portal.md; FR-11019, UX-2700, UX-2701)
- [x] T008 [US1] Ajustar a view `inscricao` em `processo_seletivo/portal/views.py` ao fluxo da R6: inválido não grava; senão grava; `acao=guardar` volta; seguir com telefone vazio fica na tela com `telefone_recusado` e o foco no campo; trocar as duas mensagens pelas do contrato (FR-11003, FR-11008, UX-2702)
- [x] T009 [P] [US1] Trocar as mensagens de `processo_seletivo/portal/static/portal/telefone.js` pelas do contrato, sem "deixe em branco": o campo vazio passa a levar a frase com o exemplo de formato, no lugar da do navegador; atualizar o comentário do cabeçalho (R5; UX-2702)
- [x] T010 [US1] Acrescentar `telefone_pendente` a `_pendencias_da_revisao` em `processo_seletivo/portal/views.py`, e em `processo_seletivo/portal/templates/portal/revisao.html` mostrar a linha "Telefone" sempre (o número, ou "Falta informar." com o link para `portal:inscricao` em `#telefone`) e a recusa no lugar do formulário de envio quando `telefone_pendente` (R7; FR-11004, SC-4804)
- [x] T011 [P] [US1] Conferir que `portal.css` tem regra para toda classe usada nos dois templates e acrescentar a que faltar em `processo_seletivo/portal/static/portal/portal.css`; a 375 px a tela não rola de lado (UX-2703)
- [x] T012 [US1] Testes da tela em `tests/integration/portal/test_telefone_na_inscricao.py`: o GET não diz "opcional", traz a finalidade e o `required`; seguir sem telefone devolve 200 na tela, com a recusa e a modalidade escolhida guardada; seguir com telefone vai à revisão; inválido devolve o digitado; a confirmação de descarte leva o telefone digitado adiante; a revisão de um rascunho sem telefone mostra "Falta informar", o link e nenhum botão de envio; o POST de envio nesse estado é recusado (FR-11003, FR-11004, FR-11008, FR-11019, UX-2700 a UX-2702, SC-4804)

**Checkpoint**: a história 1 funciona sozinha; o resto da suíte ainda quebra onde envia sem telefone (fase 7).

---

## Phase 4: User Story 2 — Guardar o rascunho antes de ter o telefone (P1)

**Goal**: nada além do envio exige telefone.

**Independent Test**: com o telefone em branco, guardar a modalidade e anexar um documento.

- [x] T013 [US2] Testes em `tests/integration/portal/test_telefone_na_inscricao.py`: `acao=guardar` com telefone vazio grava a modalidade e redireciona para a tela; anexar e remover documento com telefone vazio concluem; `acao=guardar` com número pela metade recusa e mantém o digitado (FR-11002)

**Checkpoint**: a promessa "sair e voltar quantas vezes precisar" continua verdadeira.

---

## Phase 5: User Story 3 — Não digitar o telefone de novo (P2)

**Goal**: o rascunho novo nasce com o telefone da última inscrição; o que não tem recebe um ponto de partida na tela.

**Independent Test**: com uma inscrição enviada, abrir outra e conferir o campo preenchido e independente.

- [x] T014 [US3] Escrever `telefone_de_partida(identity_subject, exceto=None)` em `processo_seletivo/inscricoes/application/rascunho.py` — a enviada ou cancelada mais recente da identidade, pelo instante do envio, com telefone válido — e usá-la em `abrir_inscricao` ao criar o rascunho (R4; FR-11011, FR-11012)
- [x] T015 [US3] Na view `inscricao` de `processo_seletivo/portal/views.py`, quando o rascunho está sem telefone e não houve POST, levar ao campo o celular do Requerimento **enviado** da própria inscrição, se válido e formatado, ou `telefone_de_partida`; nada é gravado; conferir os orçamentos de consulta do portal (`tests/integration/portal/test_leitura_sem_escrita.py` e vizinhos) (R4; FR-11013, FR-11014)
- [x] T016 [US3] Testes em `tests/integration/inscricoes/test_telefone_de_partida.py`: nasce com o da enviada mais recente; a cancelada conta; sem anterior nasce vazio; anterior sem telefone nasce vazio; outra identidade com o mesmo CPF não é fonte; trocar na nova não altera a anterior; rascunho de outra vaga não é fonte; telefone anterior inválido pela regra nova não é oferecido (FR-11011 a FR-11013, SC-4802)
- [x] T017 [US3] Testes em `tests/integration/portal/test_telefone_na_inscricao.py`: rascunho sem telefone e Requerimento **enviado** da própria inscrição com celular válido mostra o celular no campo e não grava; Requerimento aberto depois de um rascunho nascido com telefone nasce com o celular (FR-11014)

**Checkpoint**: quem volta não digita o telefone.

---

## Phase 6: User Story 4 — Encontrar o telefone de quem foi convocado (P2)

**Goal**: a ausência do telefone é dita na gestão.

**Independent Test**: abrir o detalhe de uma inscrição com telefone e de uma sem.

- [x] T018 [US4] Em `processo_seletivo/interface/templates/interface/inscricao_detalhe.html`, mostrar a linha "Telefone" sempre: o número, ou "Não informado" (FR-11023)
- [x] T019 [US4] Testes em `tests/integration/interface/test_inscricoes_recebidas.py`: o detalhe da enviada com telefone mostra o número; o da enviada sem telefone diz "Não informado"; a tela da mesa continua sem telefone (FR-11021, FR-11023)

**Checkpoint**: as quatro histórias funcionam.

---

## Phase 7: O passado, os geradores e a suíte

- [x] T020 Teste em `tests/integration/inscricoes/test_envio_sem_telefone.py`: uma inscrição enviada sem telefone (criada como `tests.fixtures.comissao.inscrever` cria) continua igual, linha a linha, depois de outra pessoa enviar pela regra nova, e seu comprovante não muda (FR-11015, FR-11016, FR-11017, SC-4801)
- [x] T021 [P] Telefone fictício no envio dos cenários de treinamento, em `processo_seletivo/treinamento/construcao.py` (`inscrever`), derivado da ordem da pessoa; conferir `tests/integration/treinamento` (FR-11024)
- [x] T022 [P] Telefone fictício nas duas criações de `Inscricao` de `processo_seletivo/processos/management/commands/seed_demo.py` e em `scripts/semear_cancelamento.py` (FR-11024)
- [x] T023 Passar `TELEFONE` a cada helper de `tests/` que monta rascunho para `enviar_inscricao` — os 39 arquivos medidos na R9, mais os que seguem pela tela sem telefone —, sem tocar em `tests.fixtures.comissao.inscrever`; a lista sai de rodar a suíte e ler as falhas `phone_required`
- [x] T024 [P] Teste de varredura em `tests/unit/inscricoes/test_quem_le_o_telefone.py`: a lista literal de quem lê a coluna, sem módulo de aviso, mensagem, publicação, relatório, divulgação ou mesa (FR-11020 a FR-11022, SC-4805). *Mudou na implementação: a varredura prende também o módulo que alguém escrever amanhã, o que um caso por tela não faz; a confirmação por e-mail já tinha o caso dela na `181`.*

**Checkpoint**: a suíte inteira passa contra PostgreSQL.

---

## Phase 8: Polish & Cross-Cutting

- [x] T025 [P] Nota na FR-036 e no SC-UX-001 de `specs/009-inscricao-simples-documentos/spec.md`: alteradas pela `206`, com a redação anterior preservada (FR-11018)
- [x] T026 [P] Escrever `specs/206-telefone-obrigatorio-na-inscricao/rastreabilidade.md` cobrindo FR-11000 a FR-11024, SC-4800 a SC-4806, UX-2700 a UX-2703 e cada caso-limite; SC-4803 e SC-4806 como aferição humana, com o motivo
- [x] T027 [P] Atualizar a linha da `206` no `README.md`. *A Visão do Sistema e o CHANGELOG dela descrevem a `main` e se atualizam no merge; a nota das Novidades só entra depois de o PR estar na `main` (curadoria). Nenhum dos três é desta entrega.*
- [x] T028 `make lint check` e a suíte inteira uma vez: `make test-pg DB_NAME=ps_206`
- [x] T029 Percurso no navegador do quickstart (passos 1 a 7), com captura da tela da inscrição a 375 px e do detalhe na gestão; gravar o resultado em `specs/206-telefone-obrigatorio-na-inscricao/verificacao.md`

---

## Dependencies & Execution Order

- **Fase 2** bloqueia todas: T005 e T008 usam as funções da T002; todo teste usa a T004.
- **US1** (fase 3) é o MVP e não depende de outra história.
- **US2** (fase 4) só tem testes; depende da T008.
- **US3** (fase 5) depende da T002; a T015 mexe na mesma view da T008 e vem depois dela.
- **US4** (fase 6) é independente das demais.
- **Fase 7**: a T023 depende da T005, que é quem faz a suíte quebrar; a T020 depende da T005.
- **Fase 8** depois de tudo.

### Parallel Opportunities

- T003 e T004, depois da T002.
- T009 e T011 com a T007.
- T018 em paralelo com a fase 5.
- T021, T022 e T024 entre si.
- T025, T026 e T027 entre si.

## Implementation Strategy

1. Fases 1 e 2.
2. Fase 3: a recusa e a tela — o MVP. Rodar `tests/unit/inscricoes` e `tests/integration/inscricoes`.
3. Fase 7, T023: a suíte volta ao verde. É o maior volume de edição e o menor risco.
4. Fases 4, 5 e 6, cada uma com o seu checkpoint.
5. Fase 8: documentos, lint, suíte inteira e navegador.

## Acrescentadas na implementação

- [x] T030 [US1] Em `processo_seletivo/portal/static/portal/telefone.js`, deixar a marca de erro com o servidor até a pessoa mexer no campo: o script a refazia ao carregar, pelo comprimento, e apagava a recusa do telefone ausente e a do DDD que não existe. Achado no navegador (`verificacao.md`); a suíte não roda o script
- [x] T031 [US1] Uma regra em `processo_seletivo/portal/static/portal/portal.css`, `.campo input[type=tel]`, para a finalidade e a recusa ficarem no mesmo bloco do campo, logo abaixo dele (UX-2701)
- [x] T032 Entrada `telefone-206` em `.claude/launch.json`, para o servidor da verificação
- [x] T033 Telefone fictício no roteiro `doc/estudo-classificacao-demonstrativa-2026-11-07/reproducao/reproduzir.py`, que envia inscrições pelo comando e passaria a ser recusado na fase 1 (FR-11024). Não foi executado: é roteiro de estudo, fora da suíte
- [x] T034 Preencher o telefone em `tests/navegador/test_jornada_do_requerimento.py` antes do primeiro "Revisar inscrição". Achado da revisão de código: a jornada só roda com o grupo `navegador`, que o CI instala e esta worktree não tinha; ela acionava o botão com o campo vazio e quebraria lá
- [x] T035 Aceitar o número brasileiro escrito com `+55`, em `processo_seletivo/inscricoes/domain/pessoais.py` (`_numero_nacional`), em `telefone.js` e no campo (`tel-national`, vinte caracteres). Achado da revisão de código: a máscara cortava os onze primeiros dígitos e mostrava outro número (FR-11006, *D-005*)

**Estado em 22/12**: todas as tarefas concluídas. A T023 alcançou 51 arquivos de teste: 46 pela chamada a `gravar_dados`, e cinco que seguiam da tela para a revisão sem telefone.
