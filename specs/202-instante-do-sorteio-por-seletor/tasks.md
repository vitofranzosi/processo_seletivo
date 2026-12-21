# Tasks: O instante do sorteio por data e hora, e não por RFC 3339

**Input**: Design documents from `specs/202-instante-do-sorteio-por-seletor/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/campo-do-instante.md,
quickstart.md

**Tests**: incluídos. A Constituição (V) exige teste para temporalidade e regressão para correção
relevante, e o instante do sorteio é as duas coisas.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivo diferente, sem dependência pendente)
- **[Story]**: a história da spec a que a tarefa serve (US1 a US4)

## Phase 1: Setup

Nada a preparar: nenhuma dependência, migration nem configuração nova.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: o ajudante que a gravação (US1, US2) e a conferência (US3) usam.

- [X] T001 [P] Testes de unidade do ajudante `instante_do_sorteio(digitado, gravado="")` nas cinco linhas da tabela de R-001 — vazio, ilegível, com deslocamento, sem deslocamento no mesmo minuto do gravado (com segundos e com `-02:00`) e sem deslocamento num minuto diferente — e no deslocamento que a zona institucional dá à data, em `backend/tests/unit/interface/test_instante_do_sorteio.py` (FR-10502, FR-10504)
- [X] T002 Implementar `instante_do_sorteio` em `backend/processo_seletivo/interface/forms.py`, com o comentário do porquê (D-001 da spec, R-001), e a forma do campo `instante_no_campo(valor)` (o gravado no fuso institucional, ao minuto; vazio se ilegível, R-004) no mesmo módulo

**Checkpoint**: T001 passa.

---

## Phase 3: User Story 1 — Escolher a data e a hora sem conhecer formato (Priority: P1) 🎯 MVP

**Goal**: o campo vira data e hora nas duas telas, e o informado grava no fuso institucional.

**Independent Test**: gravar o método comum e o de um marco informando `2026-11-20T20:00` e conferir
`2026-11-20T20:00:00-03:00` no rascunho.

- [X] T003 [P] [US1] Testes de interface: o POST com `edital-draw-occurrenceAt=2026-11-20T20:00` e com `marco-‹i›-‹s›-draw-occurrenceAt=2026-11-20T20:00` grava `2026-11-20T20:00:00-03:00`; a página renderiza `type="datetime-local"` nos dois métodos e não contém o exemplo em RFC 3339 nem pede fuso, em `backend/tests/interface/test_instante_do_sorteio_na_composicao.py` (FR-10500 a FR-10502)
- [X] T004 [US1] Em `_metodo_de_sorteio`, passar o digitado por `instante_do_sorteio`, com o oculto `‹base›-draw-occurrenceAtGravado` como `gravado`, antes da queda para o Evento, em `backend/processo_seletivo/interface/forms.py` (contrato: precedência na gravação)
- [X] T005 [US1] Trocar o campo por `datetime-local`, sem `placeholder`, e reescrever a ajuda sem fuso nem formato, no método do marco em `backend/processo_seletivo/interface/templates/interface/_marco.html` (FR-10500, FR-10501)
- [X] T006 [US1] O mesmo no método comum, acrescentando a ajuda acessível que ele não tinha (`aria-describedby`), em `backend/processo_seletivo/interface/templates/interface/compor_classificacao.html` (FR-10501, UX-2202)
- [X] T007 [US1] A primeira opção da escolha do Evento passa a dizer que o instante é informado no campo de data e hora, nos dois templates (UX-2201)

**Checkpoint**: T003 passa; a US1 está entregue.

---

## Phase 4: User Story 2 — Reabrir mostra o gravado, e gravar sem tocar não muda nada (Priority: P1)

**Goal**: o campo mostra o gravado ao minuto, no fuso institucional, e o oculto o preserva.

**Independent Test**: gravar `…T20:00:30-03:00` e `…T21:00:00-02:00`, reabrir, regravar o formulário
como a página o renderizou e comparar.

- [X] T008 [P] [US2] Testes de interface: com o gravado `…T20:00:00-03:00`, `…T21:00:00-02:00` e `…T20:00:30-03:00`, a página mostra `value="2026-11-20T20:00"` e o oculto com o texto gravado; regravar com esses valores preserva o texto gravado; um instante de Evento continua marcando a escolha com o campo vazio; o campo vazio com o método esperando a extração continua gravando `""`; um valor ilegível vindo do POST reexibe o campo vazio e a gravação o recusa (FR-10506); na tela somente leitura o campo aparece desabilitado com o valor gravado (FR-10508), em `backend/tests/interface/test_instante_do_sorteio_na_composicao.py` (FR-10503 a FR-10505, SC-4302)
- [X] T009 [US2] Em `_metodo_para_exibicao`, acrescentar `drawOccurrenceAtNoCampo` (pela `instante_no_campo`), mantendo `drawOccurrenceAt` como o texto gravado, em `backend/processo_seletivo/interface/forms.py` (R-004)
- [X] T010 [US2] Nos dois templates, o `value` do campo passa a `drawOccurrenceAtNoCampo` (vazio quando o instante é de Evento, como hoje), e o oculto `‹prefixo›-occurrenceAtGravado` leva `drawOccurrenceAt` nas mesmas condições, em `_marco.html` e `compor_classificacao.html` (FR-10503, FR-10504, FR-10506)

**Checkpoint**: T008 passa.

---

## Phase 5: User Story 3 — "Conferir na Caixa" lê o instante da tela (Priority: P1)

**Goal**: a conferência considera o informado no campo ou, vazio, o do Evento.

**Independent Test**: o fragmento da conferência, com o instante sem deslocamento e com só o Evento,
cita a data declarada.

- [X] T011 [P] [US3] Testes de interface do fragmento `fragmento-conferir-referencia`: com `‹prefixo›-occurrenceAt=2026-12-06T19:00` e com só `‹prefixo›-occurrenceEvent`, a mensagem de "ainda não realizado" cita 06/12/2026; com os dois, vale o campo; e o `hx-include` do botão nomeia o seletor do Evento, em `backend/tests/interface/test_instante_do_sorteio_na_composicao.py` (FR-10507, SC-4303)
- [X] T012 [US3] No fragmento, ler o instante por `instante_do_sorteio` e cair para `‹prefixo›-occurrenceEvent`, em `backend/processo_seletivo/interface/views.py` (R-005)
- [X] T013 [US3] Acrescentar `#‹prefixo›-occurrenceEvent` ao `hx-include` do botão nos dois templates

**Checkpoint**: T011 passa.

---

## Phase 6: User Story 4 — A recusa diz o campo e o que fazer (Priority: P2)

**Goal**: as três frases de recusa do instante nomeiam «Quando a ocorrência acontece» e dizem o que
fazer, sem identificador técnico, formato nem deslocamento.

**Independent Test**: gravar o método comum com o concurso e sem instante e ler a recusa.

- [X] T014 [P] [US4] Testes: as três frases (ausente, ilegível, sem fuso) contêm «Quando a ocorrência acontece» e nenhuma contém `occurrenceAt`, `RFC 3339` nem um deslocamento como `-03:00`; a de ausência mantém "o instante publicado em que a ocorrência acontece"; e a tela, gravando sem instante, mostra a frase nova, em `backend/tests/unit/editais/test_recusa_do_instante_do_sorteio.py` e `backend/tests/interface/test_instante_do_sorteio_na_composicao.py` (FR-10509, SC-4304)
- [X] T015 [US4] Reescrever as três frases em `backend/processo_seletivo/editais/domain/perfis.py`: a de ausência como caso próprio do `occurrenceAt` no laço de `_validar_metodo_de_sorteio`, e as duas de `_validar_instante_da_ocorrencia`, sem mudar o que a validação aceita (FR-10509, FR-10510, R-003)

**Checkpoint**: T014 passa.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T016 Rodar as suítes que tocam o método do sorteio (`tests/interface/test_metodo_do_marco.py`, `test_padroes_da_composicao.py`, `test_conferencia_sob_demanda.py`, `test_round_trip_do_rascunho.py`, `test_retificar_metodo_de_sorteio.py`, `tests/unit/editais/`, `tests/integration/editais/`) contra PostgreSQL e corrigir o que a mudança quebrar (FR-10510, SC-4305)
- [X] T017 `ruff check` e `ruff format --check` em `backend/`
- [X] T018 Percorrer o `quickstart.md` no navegador, inclusive a 375 px (UX-2200), e registrar o resultado em `specs/202-instante-do-sorteio-por-seletor/verificacao.md`
- [X] T019 Escrever `specs/202-instante-do-sorteio-por-seletor/rastreabilidade.md` com uma linha para cada FR-, SC- e UX- em negrito da spec, e atualizar a linha da `202` no `README.md`

---

## Dependencies & Execution Order

- **Foundational (T001–T002)** bloqueia US1, US2 e US3.
- **US1 (T003–T007)** antes de **US2 (T008–T010)**: os dois mexem nos mesmos templates e na mesma
  leitura do formulário.
- **US3 (T011–T013)** depende só do Foundational; toca a view e uma linha de cada template.
- **US4 (T014–T015)** é independente das demais: só o domínio.
- **Polish (T016–T019)** depois de todas.

### Parallel Opportunities

- T001, T014 e T015 podem correr juntos (arquivos diferentes, sem dependência).
- Os testes de cada história (T003, T008, T011) podem ser escritos antes da implementação dela.

## Implementation Strategy

### MVP First

O MVP é Foundational + US1 + US2: a US1 sozinha troca o campo, mas sem a US2 reabrir um rascunho
apagaria o instante gravado. As duas saem juntas. A US3 tem de vir no mesmo PR, porque a troca do
campo quebra a conferência (D-003 da spec). A US4 é a única que poderia ficar para depois, e é
pequena o bastante para não ficar.
