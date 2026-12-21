# Tasks: Quem faz o quê

**Input**: [spec.md](spec.md) (com a Revisão de 21/12/2026), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/bloco.md](contracts/bloco.md), [quickstart.md](quickstart.md).

**Tests**: pedidos pela spec (SC-2290 a SC-2296 são medidos por teste). Cada história escreve os seus
antes da implementação.

Caminhos: `ps/` é `backend/processo_seletivo/`; `tpl/` é `ps/interface/templates/interface/`.

## Phase 1: Setup

- [x] T001 A linha da `161` no README passa a "Em implementação", em `README.md`, e a pasta ganha `rastreabilidade.md` em `specs/161-quem-faz-o-que/rastreabilidade.md`

## Phase 2: Foundational (o resolvedor e o dado da derivação)

**Bloqueia todas as histórias.**

- [x] T002 [P] Testes do resolvedor em `backend/tests/interface/test_responsaveis.py`: cada base pelo predicado da tela (presidência ativa; alocação ativa de membro ativo; conferência com `perfil_id` nulo cobrindo todos; designação sem revogação e com o papel Formalização vigente; papel na unidade pela permissão do catálogo); inativo, revogado e suspenso não contam; a mesma pessoa com bases juntas; `None` para `RETIFICACAO`; sem identificador interno no nome (FR-6906, FR-6907, FR-6908, FR-6916, UX-724)
- [x] T003 [P] `EtapaDoEdital` e `Andamento.etapas` em `ps/interface/andamento.py`, a partir do que `_etapas_no_edital` já leu, com `participantes=None` sem panorama (R-004)
- [x] T004 [P] `pendentes_por_membro_nas_etapas(*, edital, participantes_por_etapa)` em `ps/avaliacoes/application/selectors.py`, numa consulta, com a conta de `pendentes_por_membro` (R-005)
- [x] T005 `ler(edital)` e `Bases.quem_pratica(...)` em `ps/interface/responsaveis.py`, em consultas fixas (R-001, R-003, R-006)

**Checkpoint**: o resolvedor responde por papel, e a derivação expõe as Etapas.

## Phase 3: User Story 1 — A presidência vê quem responde por cada frente (P1) 🎯 MVP

**Goal**: o bloco no Centro, com as frentes, as linhas do Centro e quem pode.

**Independent Test**: no C12, a presidência lê `treino.avaliacao2` na frente Convocação, com a base da alocação à conferência, na mesma providência de "O que fazer agora".

- [x] T006 [P] [US1] Testes da composição em `backend/tests/interface/test_quem_faz_o_que.py`: as linhas são `fase.providencias` nos dois sentidos (SC-2290); a frente pela fase do Centro e a Etapa governada em Vagas (FR-6903); a frente vazia numa linha só (FR-6904); "você" para quem olha (FR-6908); cada Etapa com os alocados e as pendentes, ou sem número sem panorama (FR-6913); conferência e designações com os Perfis (FR-6914, FR-6915)
- [x] T007 [US1] `compor(...)` em `ps/interface/quem_faz_o_que.py`: `Bloco`, `Frente`, `Linha`, `EtapaNaFrente` (data-model)
- [x] T008 [US1] O parcial `tpl/_quem_faz_o_que.html` (contracts/bloco.md) e a inclusão em `tpl/centro_do_edital.html` depois da `cc-grade` e antes de "Onde cada lista está" (FR-6900)
- [x] T009 [US1] Montar o bloco em `ps/interface/centro_do_edital.py` só quando `composto.ve_a_matriz` (FR-6901, FR-6902)
- [x] T010 [US1] As regras de toda classe nova em `ps/interface/static/interface/telas/centro.css`, em lista, cabendo a 375 px (UX-721, UX-723)

## Phase 4: User Story 2 — O que está sem ninguém salta à vista (P1)

**Independent Test**: num Edital com uma Etapa sem alocação, o título conta 1 sem ninguém e a Etapa leva a Alocação por Etapa.

- [x] T011 [P] [US2] Testes em `backend/tests/interface/test_quem_faz_o_que.py`: Etapa sem alocação conta e leva o link a quem conduz; conferência sem alocado não conta (D-008); passagem com a providência de designar e sem designação conta; comissão sem presidência conta, com a frase do Gestor (FR-6912, Q-161-1); Processo encerrado não conta nada da comissão; título sem "0 sem ninguém" (UX-720, SC-2292)
- [x] T012 [US2] As contagens e os links da base (R-009, R-010) em `ps/interface/quem_faz_o_que.py` e no parcial `tpl/_quem_faz_o_que.html`

## Phase 5: User Story 3 — O recurso e o resultado, com quem os pratica na unidade (P2)

**Independent Test**: no C08, a linha do recurso diz que nenhum vínculo de Julgador de recursos está registrado; com o vínculo concedido, nomeia a pessoa.

- [x] T013 [US3] Testes nos cenários em `backend/tests/integration/treinamento/test_quem_faz_o_que_nos_cenarios.py`: C08 sem vínculo e com vínculo concedido; a espera do definitivo com data e origem, sem "sem ninguém" (SC-2291, FR-6910, FR-6926)

## Phase 6: User Story 4 — O bloco não diz o que o GPS não observa (P2)

- [x] T014 [US4] A nota de cobertura (FR-6920) no parcial `tpl/_quem_faz_o_que.html`, e o teste de vocabulário nos cenários C05, C08, C12, C16, C17 em `backend/tests/integration/treinamento/test_quem_faz_o_que_nos_cenarios.py` (SC-2293, FR-6917 a FR-6919)

## Phase 7: User Story 5 — Quem não vê a condução não vê o bloco (P2)

- [x] T015 [US5] Testes em `backend/tests/interface/test_quem_faz_o_que.py`: quem vê e quem não vê (SC-2296); o orçamento — o bloco acrescenta o mesmo número com 1 e 10 alocados e com 1 e 5 designações, e zero para quem não o vê (SC-2294, FR-6923, FR-6924); abrir o Centro não acrescenta linha a tabela nenhuma (SC-2295, FR-6921)

## Phase 8: Polish

- [x] T016 [P] Os cenários das bases: C05 (`treino.avaliacao1`), C12 (`treino.avaliacao2`), C16 (`treino.formalizacao`), C17 (ninguém designado), em `backend/tests/integration/treinamento/test_quem_faz_o_que_nos_cenarios.py` (SC-2291)
- [x] T017 [P] A seção "Quem faz o quê nos cenários" aponta para o bloco, em `doc/cenarios-de-treinamento/guia-da-equipe.md` (FR-6928)
- [x] T018 A matriz `specs/161-quem-faz-o-que/rastreabilidade.md` completa; README e Visão do Sistema na linha da `161`
- [x] T019 `cd backend && make lint check test-pg DB_NAME=ps_161`; conferência no navegador do C08 e do C12 (quickstart)

## Dependencies & Execution Order

- Phase 2 bloqueia tudo; T005 depende de T003 só para o tipo da Etapa.
- US1 (T006–T010) é o MVP; US2 acrescenta contagens e links sobre o `compor` da US1.
- US3, US4 e US5 só acrescentam testes e a nota sobre o mesmo bloco, e podem andar juntas depois da US1.

## Parallel Example

```text
T002, T003 e T004 em paralelo (arquivos diferentes); depois T005.
Depois da US1: T013, T014 e T015 em paralelo.
```

## Implementation Strategy

Um PR só: o bloco sem as contagens não responde a pergunta da segunda entrega ("e o que está sem
ninguém?"), e as histórias P2 são testes e texto sobre o mesmo parcial. O incremento é a Phase 2 + US1 +
US2; as demais fecham o PR.
