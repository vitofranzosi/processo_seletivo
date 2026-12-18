---

description: "Tarefas da tela própria de instrução do recurso"
---

# Tasks: Tela própria de instrução do recurso

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/telas.md](contracts/telas.md), [quickstart.md](quickstart.md)

**Testes**: entram, e vêm antes do código de cada fase. A Constituição exige cobertura específica de
autorização e de recursos (Princípio V), e o plano prevê um teste por requisito.

**Tamanho**: um incremento, um PR. São 24 tarefas, e nenhuma cria entidade, permissão ou migration.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode correr em paralelo (arquivos diferentes, sem dependência pendente)
- **[Story]**: US1 a US4, as histórias da spec

Caminhos relativos à raiz do repositório. `backend/processo_seletivo/` abreviado como `ps/`.

---

## Phase 1: Setup

- [X] T001 Conferir que a worktree está sobre a `main` atual e se o #643 já entrou (`git log --oneline origin/main | grep -i "instruir"`); anotar no PR qual versão de `ps/interface/andamento.py` a T015 vai mudar (R-007)
  - *Feito assim:* o #643 ainda não estava na `main`, e foi trazido por merge para a branch da implementação. A T015 mudou a versão dele, e o conflito fica resolvido na branch.

---

## Phase 2: Foundational (bloqueia todas as histórias)

**Objetivo**: o domínio que a tela pergunta, o seletor da lista, e a porta.

- [X] T002 [P] Testes de unidade de `razao_sem_parecer` (as duas frases de ausência e o vazio, Resultado comum e deliberado) e de `motivo_da_leitura_para_instruir` (com e sem a fundamentação; nenhum conteúdo) em `backend/tests/unit/recursos/test_instruir_leitura.py`
- [X] T003 Em `ps/recursos/application/instruir.py`: extrair `razao_sem_parecer(peca)` de `_exigir_parecer_instruivel`, que passa a chamá-la; acrescentar `OPERACAO_DE_LEITURA = "RECURSO_INSTRUCAO_LER"` e `motivo_da_leitura_para_instruir(peca, *, fundamentacao, documentos)` (R-004, R-005)
- [X] T004 [P] Teste do seletor `recursos_a_instruir`: só recursos em curso (sem decisão, sem juízo negativo), contagem de atos, ordem por interposição, nenhum nome nem protocolo de inscrição na linha, consultas constantes em `backend/tests/unit/recursos/test_recursos_a_instruir.py`
- [X] T005 Implementar `recursos_a_instruir(edital)` em `ps/recursos/application/selectors.py`, reaproveitando `_objeto` e `_situacao`, e **não** `_linha` (R-008, FR-9963)
- [X] T006 Criar `ps/interface/instrucao_do_recurso.py` com `_peca_para_instruir(request, recurso_id)` e `_edital_para_instruir(request, edital_id)`: escopo antes (404 uniforme), depois `pode_gerir_comissao` e `require_authorization_base(…, bases=BASES_DA_GESTAO_DA_COMISSAO)`; devolvem a base (R-002, FR-9951, FR-9952). Nenhuma referência a `recursos_admitir.PERMISSAO` no módulo
- [X] T007 Registrar as rotas `interface:recursos-a-instruir` e `interface:recurso-instrucao`, e apontar `interface:recurso-instruir` para o módulo novo, em `ps/interface/urls.py` (contrato, *Rotas*)
- [X] T008 Pôr o módulo novo em `MODULOS_DE_VIEW` de `backend/tests/test_gramatica_das_portas.py` e uma linha por negativa dele em `specs/033-*/inventario-das-negativas.md` (R-001)

**Checkpoint**: a porta existe e a gramática das portas passa.

---

## Phase 3: User Story 1 — Quem preside instrui sem julgar (P1) 🎯 MVP

**Objetivo**: a presidência, sem o papel de julgar, chega de Minhas atividades à tela e anexa o parecer.

**Teste independente**: o passo 1 do [quickstart](quickstart.md).

- [X] T009 [P] [US1] Testes em `backend/tests/interface/test_tela_de_instrucao.py`: a presidência sem papel abre a lista e a tela (200), anexa o parecer, é redirecionada com `?instruido=1` e lê *"Instrução registrada."*; o parecer não é oferecido de novo; duas instruções sucessivas criam dois atos; o envio repetido não duplica; a recusa (nada marcado, desfecho entre abrir e enviar, base perdida entre abrir e enviar) volta na própria tela com o que foi digitado, ou recusa com a frase das bases; as capacidades da pessoa não mudam (SC-3750, UX-1651)
- [X] T010 [US1] Implementar `recursos_a_instruir` (view), `instrucao_do_recurso` (view) e `instruir_recurso` (movida de `ps/interface/views.py`, com a porta da T006 e o redirecionamento do R-003) em `ps/interface/instrucao_do_recurso.py`
- [X] T011 [P] [US1] Template da lista em `ps/interface/templates/interface/recursos_a_instruir.html`, pelo contrato (*A lista*), com as classes que a lista de quem julga já usa
- [X] T012 [US1] Template da tela em `ps/interface/templates/interface/instrucao_do_recurso.html`, pelo contrato (*A tela de instrução*), com a trilha de navegação da UX-1652; frases conferidas por teste numa linha só
- [X] T013 [P] [US1] Atualizar `test_instruir_o_recurso_e_de_quem_conduz_e_decidir_e_do_julgador` em `backend/tests/interface/test_minhas_atividades_papeis.py`: para a presidência sem o papel de julgar, a linha é pendente, e o link abre a tela de instrução com 200; com dois recursos, abre a lista (FR-9961, FR-9962)
- [X] T014 [P] [US1] Atualizar `c08_destaca_classificar_a_lista` em `backend/tests/integration/treinamento/test_centro_nos_cenarios.py`: as duas ações da presidência voltam, e o link de "Instruir" abre a tela de instrução (SC-3755)
- [X] T015 [US1] Em `_providencias_da_instrucao` de `ps/interface/andamento.py`: o link vai para a tela de instrução (1) ou a lista (N); situação pendente; saem `abre`, `impedida` e `RAZAO_DA_INSTRUCAO_SEM_JULGAR`, se o #643 tiver entrado (R-007)

**Checkpoint**: a presidência instrui o parecer partindo de Minhas atividades.

---

## Phase 4: User Story 2 — A tela mostra só o que se precisa (P1)

**Objetivo**: a tabela da FR-9953, e nada da FR-9954, por ator e por estado.

**Teste independente**: os passos 2 e 5 do [quickstart](quickstart.md).

- [X] T016 [P] [US2] Testes em `backend/tests/interface/test_tela_de_instrucao.py`: a presidência não vê fundamentação nem documentos, e lê a frase do que falta (FR-9956); a presidência, depois de anexar o parecer, continua lendo a frase do que falta, e não *"Não há mais o que anexar"* (contrato, bloco 4); o Gestor vê os dois (FR-9953); recurso decidido e recurso inadmitido mostram o desfecho, o que foi anexado, e nem formulário nem fundamentação (FR-9957); recurso contra a publicação diz por que não há parecer; nenhum estado traz o nome de quem recorreu, o protocolo da inscrição, o texto do parecer, o motivo do juízo ou a motivação da decisão (FR-9954, SC-3754); a lista não traz nome nem protocolo de inscrição (FR-9963); resposta não armazenável nas duas (R-010); orçamento de consultas constante (R-011)
- [X] T017 [US2] Na view da tela, calcular `pode_anexar_documento` num lugar só (R-009) e montar o contexto do contrato: fundamentação e documentos pendem dele; `razao_sem_parecer` para o parecer; `marcar_como_privada` nas duas views, em `ps/interface/instrucao_do_recurso.py`

**Checkpoint**: a tela mostra a tabela da spec para cada ator.

---

## Phase 5: User Story 3 — Instruir e julgar continuam separados (P1)

**Objetivo**: nenhuma das duas telas abre a outra, e o formulário sai da tela de julgamento.

**Teste independente**: a tabela do passo 3 do [quickstart](quickstart.md).

- [X] T018 [P] [US3] Testes da matriz de atores do contrato (*A porta, por ator*), nas três rotas: só julga e sem base → 403 com a frase das bases; outro escopo → 404; presidência de outro Processo → 403; Gestor, presidência, e quem preside e julga → entra; e nenhum texto, botão ou formulário de admissibilidade e de decisão na tela, nem link para a lista ou a peça de quem julga, em `backend/tests/interface/test_tela_de_instrucao.py` (FR-9951, FR-9952, FR-9955, SC-3751, SC-3752, UX-1650, UX-1652)
- [X] T019 [US3] Em `backend/tests/interface/test_instrucao_na_peca.py`: mover para `test_tela_de_instrucao.py` os casos do formulário (o que ele oferece, o que não oferece de novo, o fim depois do desfecho, as duas instruções sucessivas, o envio repetido, a não duplicação de arquivo), sem apagar nenhum sem equivalente; acrescentar o caso do link *"Instruir este recurso"*: só a quem tem a base e com o recurso em curso, e nenhum formulário de instrução na peça (FR-9960)
  - *Feito assim:* os três casos que liam o formulário na peça foram reescritos para o link, e o que o formulário oferecia passou a ser conferido em `test_tela_de_instrucao.py`. Os casos que exercitam o **envio** (as duas instruções sucessivas, o envio repetido, a não duplicação de arquivo, a outra unidade) ficaram onde estavam: a rota manteve o endereço e continua passando. Movê-los só mudaria o arquivo.
- [X] T020 [US3] Tirar o formulário de `ps/interface/templates/interface/recurso.html` e pôr o link no lugar; em `_instrucao_da_peca` de `ps/interface/views.py`, tirar `parecer_instruivel` e `documentos_instruiveis` e manter `pode_instruir` para o link; conferir que o orçamento da peça só caiu (R-006)

**Checkpoint**: a peça de quem julga não instrui; a tela de instrução não julga.

---

## Phase 6: User Story 4 — A trilha diz quem leu para instruir (P2)

**Objetivo**: um registro por abertura da tela em curso, sem conteúdo.

**Teste independente**: o passo 4 do [quickstart](quickstart.md).

- [X] T021 [P] [US4] Testes em `backend/tests/interface/test_tela_de_instrucao.py`: um registro `RECURSO_INSTRUCAO_LER` por abertura em curso, com a base (`comissao:presidir` ou `comissao:gerir`) e o escopo; nenhum com desfecho; nenhum da lista; nenhum traz o texto da fundamentação, do parecer, da razão nem nome de arquivo; o envio continua gravando `RECURSO_INSTRUIR` (FR-9958, FR-9959, SC-3753)
- [X] T022 [US4] Registrar a leitura na view da tela, com `record_event` e a frase da T003, e o rótulo *"Leitura do recurso para instruir"* em `OPERACOES` de `ps/interface/views.py` (R-005)

**Checkpoint**: a trilha responde quem leu o recurso para instruir.

---

## Phase 7: Polish

- [X] T023 Atualizar a Visão do Sistema (`docs/visao-sistema/index.html`, *Instrução: como a prova chega a quem julga*: sai o aviso do papel de julgador, entra a tela) e o achado `doc/achado-instrucao-do-recurso-na-tela-de-julgamento.md` com o desfecho (R-013); a nota das Novidades só se o usuário pedir
- [X] T024 Rodar `cd backend && make lint check test-pg` (as varreduras de vocabulário, acessibilidade, estáticos e citações inclusive) e o [quickstart](quickstart.md) no navegador; marcar as tarefas e registrar o resultado no PR

---

## Phase 8: A pendência pelo que o GPS sabe que falta (decisão de 18/12, depois da implementação)

- [X] T025 [US1] Em `_providencias_da_instrucao` de `ps/interface/andamento.py`: a linha só para o recurso admitido, sem decisão, contra Resultado com parecer de texto e sem o parecer anexado; documento anexado sem parecer não a resolve (FR-9964)
- [X] T026 [P] [US1] Testes: `test_a_pendencia_de_instruir_e_o_parecer_a_anexar_e_nao_a_falta_de_anexo` em `backend/tests/interface/test_minhas_atividades_papeis.py`, e o C08 sem linha nenhuma em `backend/tests/integration/treinamento/test_centro_nos_cenarios.py`
- [X] T027 [US1] A ação *Recursos a instruir* na página do Edital, em `ps/interface/acoes.py`, dentro do bloco que já lê a base, sem contagem; teste em `backend/tests/interface/test_tela_de_instrucao.py` (FR-9965)
- [X] T028 Spec (sessão de 18/12, FR-9964, FR-9965, SC-3755 revista), plano, quickstart, Visão e o achado

---

## Dependencies & Execution Order

- **Setup (T001)** → **Foundational (T002–T008)** → histórias.
- **US1** precisa da Foundational inteira. **US2, US3 e US4** precisam da T010–T012 (as views e os templates existem), e entre si são independentes: mexem em blocos diferentes da mesma view, e por isso correm em sequência no mesmo arquivo, e não em paralelo.
- **Polish** por último.

### Dentro de cada fase

O teste antes do código, e falhando antes de passar.

### Parallel Opportunities

- T002 e T004 (dois arquivos de teste de unidade).
- T009, T011, T013 e T014 (arquivos diferentes), depois da Foundational.
- T016, T018 e T021 escrevem no mesmo arquivo de teste: em sequência.

## Parallel Example: User Story 1

```text
T009 test_tela_de_instrucao.py   (testes da US1)
T011 recursos_a_instruir.html
T013 test_minhas_atividades_papeis.py
T014 test_centro_nos_cenarios.py
```

## Implementation Strategy

**MVP = Foundational + US1.** Com ela a presidência já instrui pela interface, e o achado está
resolvido. Ainda assim, entregar só a US1 deixaria a tela sem a minimização da US2 e o formulário
duplicado na peça, e por isso as quatro histórias vão no mesmo PR, como o plano diz.

## Notes

- Commits pequenos por fase, com a mensagem em português.
- Não rode a suíte inteira enquanto outra sessão a roda no mesmo cluster; rode o diretório tocado.
- Nada aqui grava em tabela append-only nova nem precisa de migration: se uma tarefa parecer pedir,
  ela saiu do plano.
