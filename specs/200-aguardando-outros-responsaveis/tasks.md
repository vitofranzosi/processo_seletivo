# Tasks: O que eu conduzo e está com outra pessoa

**Input**: [spec.md](spec.md) (com a revisão da implementação), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md), [contracts/grupo.md](contracts/grupo.md),
[quickstart.md](quickstart.md).

**Tests**: pedidos pela spec (SC-4100 a SC-4109 são medidos por teste). Cada história escreve os seus
junto com a implementação.

Caminhos: `ps/` é `backend/processo_seletivo/`; `tpl/` é `ps/interface/templates/interface/`; `t/` é
`backend/tests/`.

## Phase 1: Setup

- [x] T001 A linha da `200` no README diz "Em implementação", em `README.md`, e a pasta ganha `rastreabilidade.md` em `specs/200-aguardando-outros-responsaveis/rastreabilidade.md`

## Phase 2: Foundational (a peça comum da `161`, e o campo)

**Bloqueia todas as histórias.**

- [x] T002 `_falta` → `frase_da_falta` e `_etapa_da` → `etapa_da` em `ps/interface/quem_faz_o_que.py`, sem mudar o corpo, com os chamadores do módulo (R-004)
- [x] T003 `Linha` ganha `quem`, `falta`, `ver_no_centro` e `passou`, com padrão vazio, e `Atividades` ganha `com_outros` em `ps/interface/atividades.py` (data-model)

**Checkpoint**: a página continua igual para todos.

## Phase 3: User Story 1 — A presidência vê o que espera outro papel (P1) 🎯 MVP

**Goal**: o grupo, com o ato, o papel e "Ver no Centro", nos Editais que a pessoa conduz.

**Independent Test**: no C08, `treino.presidencia` vê "Decidir 1 recurso" no grupo, com "quem julga recursos"; o Julgador o vê em "Requerem sua ação"; no C04, depois de emitir a ordem, "Publicar o resultado" com "quem publica resultado".

- [x] T004 [P] [US1] Testes puros em `t/unit/interface/test_aguardando_outros_responsaveis.py`: `de_outros` pega só `DE_OUTRO` não condicional (nem `SUA`, nem `AGUARDA`, nem `IMPEDIDO`, nem condicional); `ver_no_centro` é o Centro do Edital com `#qf-‹fase›` pela `fase_da_providencia` (FR-10303, FR-10305, FR-10312)
- [x] T005 [US1] `de_outros(itens)` e `linhas_com_outros(itens, edital, base, governadas, *, bases=None, agora)` em `ps/interface/atividades.py`; em `ler`, as linhas das bases `PRESIDENCIA` e `GESTAO`, ordenadas por `ordenar` e agrupadas por `agrupar_entre_editais` (R-002, R-008)
- [x] T006 [US1] O parcial `tpl/_atividade_com_outros.html` (UX-2000: situação "Com outro papel", ato sem link, "com ‹papel›", data com "termina/terminou em" e a origem, "Ver no Centro"; fundida com cada Edital na lista aberta) e a seção `<details id="com_outros">` em `tpl/minhas_etapas.html`, fora do agrupamento por Edital (FR-10300, FR-10306, FR-10312, FR-10314)
- [x] T007 [US1] As regras das classes novas em `ps/interface/static/interface/telas/minhas-etapas.css`, com a quebra dos nomes a 375 px (UX-2000, UX-2002)
- [x] T008 [US1] Cenários C08 e C04 em `t/integration/treinamento/test_aguardando_outros_nos_cenarios.py`: a presidência vê no grupo; o Julgador e a Publicadora, em "Requerem sua ação" e sem o grupo; a linha leva a `#qf-resultado`… e não tem link de ato; o recurso decidido sai do grupo (SC-4100, SC-4101, SC-4109)

**Checkpoint**: o critério do plano de evolução passa.

## Phase 4: User Story 2 — A linha diz na mão de quem (P1)

**Goal**: os nomes pelo resolvedor da `161`, e a ausência.

**Independent Test**: C05 nomeia `treino.avaliacao1`; C16 nomeia a pessoa designada; com vínculo de Julgador, o recurso a nomeia; sem, diz a ausência.

- [x] T009 [P] [US2] Testes puros: com `Bases` montadas à mão, a linha nomeia; `[]` dá a frase da `161`; papel sem base dá `None`; o ato com "; faltam " não repete nomes (FR-10309, FR-10310), em `t/unit/interface/test_aguardando_outros_responsaveis.py`
- [x] T010 [US2] Em `ler`, `responsaveis.ler(edital)` só nos Editais com linha no grupo, e `quem_pratica` por linha, em `ps/interface/atividades.py` (R-003)
- [x] T011 [US2] Cenários C05, C16, C18 e o C08 com vínculo de Julgador concedido, em `t/integration/treinamento/test_aguardando_outros_nos_cenarios.py` (SC-4105, UX-2003)

## Phase 5: User Story 3 — Nada se repete, nada se pratica dali (P1)

**Goal**: o grupo é o complemento da MA-1.

**Independent Test**: a presidência com o papel Publicador vê "Publicar o resultado" uma vez, em "Requerem sua ação".

- [x] T012 [US3] O acúmulo no C04 e o invariante de "uma vez e só uma" — toda providência a praticar e não condicional dos Editais conduzidos aparece exatamente uma vez: no grupo, se `DE_OUTRO`; senão, fora dele; e nenhum ato do grupo está noutro grupo — em cada cenário dos testes, e o vocabulário do grupo, em `t/integration/treinamento/test_aguardando_outros_nos_cenarios.py` (SC-4102, SC-4103, SC-4106)

## Phase 6: User Story 4 — O Gestor, onde ninguém preside (P2)

- [x] T013 [US4] Em `t/interface/test_aguardando_outros_responsaveis.py`: o Gestor não tem linha do Processo com presidência ativa, e tem depois de a presidência ser inativada (SC-4104)

## Phase 7: User Story 5 — Quem não conduz não vê o grupo, nem paga por ele (P2)

- [x] T014 [US5] Em `t/interface/test_aguardando_outros_responsaveis.py`: o avaliador, o Publicador e o Julgador sem condução não têm o grupo nem o número; o resolvedor não roda (SC-4104, FR-10322)

## Phase 8: A página — resumo, filtros, cobertura, nada gravado, custo

- [x] T015 `Resumo.com_outros`, a opção do filtro de situação, o filtro por Edital e por papel valendo para o grupo, `total`/`vazia`/`bases` e a seção com "Mostrar mais", em `ps/interface/atividades.py` e `tpl/minhas_etapas.html` (FR-10316, FR-10317, D-008)
- [x] T016 A nota de cobertura deixa de apontar "o que está com outra pessoa" e passa a dizer os atos de antes da publicação e a carga das pessoas, em `ps/interface/atividades.py` (FR-10318)
- [x] T017 [P] Testes da página em `t/interface/test_aguardando_outros_responsaveis.py`: resumo e filtros; "Nada depende de você agora" com só linhas do grupo; abrir a página não grava (nenhum INSERT, UPDATE ou DELETE) (FR-10316, FR-10317, FR-10319, SC-4107)
- [x] T018 O custo em `t/performance/test_minhas_atividades_em_escala.py`: o resolvedor uma vez por Edital com linha e no máximo `TETO_DO_RESOLVEDOR` consultas cada; o mesmo com 1 e com 30 Editais conduzidos; o mesmo com 1 e com 10 pessoas no papel; e os tetos por Edital da `196` revistos só se a medição mostrar linha no grupo (FR-10320, FR-10321, SC-4108)

## Phase 9: Polish

- [x] T019 [P] O guia da equipe: a linha do grupo na tabela de Minhas atividades, com o C08 e o C04, e o que a presidência vê no exercício do C08, em `doc/cenarios-de-treinamento/guia-da-equipe.md` (FR-10324)
- [x] T020 [P] A medição no [quickstart](quickstart.md), a rastreabilidade completa e a linha da `200` no README (FR-10325)
- [x] T021 Conferência no navegador: C08 e C04 como a presidência, a 1024 px e a 375 px, e "Ver no Centro" abrindo o bloco (SC-4100, SC-4101, SC-4109, UX-2002)
- [x] T022 `make lint check test-pg DB_NAME=ps_200`

## Phase 10: O code review do #664

- [x] T023 O seletor de Edital diz "só com outros responsáveis" quando o Edital só tem linha no grupo, em `ps/interface/atividades.py` (`Opcao.so_com_outros`) e `tpl/minhas_etapas.html`
- [x] T024 `Atividades.bases` volta a ser só do trabalho da pessoa; `bases_com_outros` alimenta só o filtro por papel, que rotula a opção da condução, em `ps/interface/atividades.py` (R-009)
- [x] T025 A memória da requisição no resolvedor (`responsaveis.ler(memoria=…)`), e o guardião com 1 e 30 Editais **com** linha em `t/performance/test_minhas_atividades_em_escala.py` (R-003)
- [x] T026 O limiar de "Agrupar por Edital" sem o grupo, em `ps/interface/atividades.py`
- [x] T027 `?quem=1` abre o bloco no Centro pelo servidor, em `ps/interface/centro_do_edital.py` e `tpl/_quem_faz_o_que.html` (R-005)
- [x] T028 `andamento.FALTAM_PARECERES`, a constante comum da frase da Etapa restrita, em `ps/interface/andamento.py`
- [x] T029 A dica de "Onde encontro" diz a restrição ("nos Editais que você conduz"), em `ps/interface/atividades.py`
- [x] T030 O acúmulo com o Julgador (C08) e com a designação para a formalização (C16), em `t/integration/treinamento/test_aguardando_outros_nos_cenarios.py`

## Phase 11: A segunda revisão do #664

- [x] T031 `Opcao.com_outros`: a opção de Edital diz "N com outros responsáveis", sozinha ou depois dos atos e da espera, em `ps/interface/atividades.py` e `tpl/minhas_etapas.html`; o contrato volta ao código
- [x] T032 O teste das chaves da memória do resolvedor, com dois Processos em unidades diferentes, em `t/interface/test_aguardando_outros_responsaveis.py`
- [x] T033 O limiar do resumo e o grupo: o código segue a FR-9850 da `196` ("somados todos os grupos"); a revisão propôs não contar o grupo, e o usuário decidiu em 21/12: "Sim, como está". O teste `test_duas_linhas_proprias_e_quatro_no_grupo_mostram_o_resumo` prende a decisão, em `t/interface/test_aguardando_outros_responsaveis.py`

## Dependencies

- Phase 2 antes de tudo. US1 antes de US2 (a linha existe antes dos nomes). US3, US4, US5 e a Phase 8 dependem de US1 e são independentes entre si. Polish por último.

## Parallel Example

- T004 e T009 (testes puros) com T006 e T007 (apresentação): arquivos diferentes.
- T019 e T020 enquanto a suíte roda.

## Implementation Strategy

MVP = Phases 1–3: o grupo com o papel cumpre o critério do plano. Os nomes (US2) e o resto completam a
spec no mesmo PR; a entrega é uma só, porque o grupo sem os nomes contraria a `Q-MA2-1`.
