# Tasks: O recurso do marco em duas respostas

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md)

**Formato**: `[ID] [P?] [US?] descrição` — `[P]` pode correr em paralelo; `[USn]` é a história que a
tarefa serve. Os caminhos partem de `backend/`.

## Fase 1 — O domínio: quem publica e quem lê

- [x] T001 [US2] `processo_seletivo/editais/domain/perfis.py`: `_validar_janela_recursal` ganha o modo
  que exige a declaração; a gravação do rascunho continua admitindo a ausência (FR-11305, FR-11310).
- [x] T002 [US2] `processo_seletivo/editais/domain/validation.py`: `_coerencia_da_janela_recursal`
  acusa o marco sem resposta com `appeal_declaration_required`, nomeando marco e Perfil, em todo ato
  (FR-11310 a FR-11312).
- [x] T003 [US3] `processo_seletivo/recursos/domain/janela.py`: `admite_recurso` responde `False` para a
  ausência (FR-11320).
- [x] T004 [US3] `processo_seletivo/recursos/application/interpor.py`: `_janela` recusa sem prazo, com a
  frase própria; `_no_prazo` e `situacao_do_prazo` deixam de responder "aberto" sem janela (FR-11321 a
  FR-11323).
- [x] T005 [US3] `processo_seletivo/processos/application/pendencias_do_edital.py`: sai a advertência do
  prazo não declarado (FR-11324).
- [x] T006 [US5] `processo_seletivo/publicacoes/domain/changes.py` e quem a chamava: sai a guarda da
  negativa que nasce (FR-11313).
- [x] T007 [US4] `processo_seletivo/divulgacao/application/publicar.py` e
  `divulgacao/domain/publicabilidade.py`: a declaração deixa de ser exigida e passa a ser sempre
  recusada (FR-11330 a FR-11332).

## Fase 2 — As fixtures e os dados de demonstração

- [x] T010 `tests/fixtures/`: os construtores de marco declaram a resposta, e `levar_a_publicacao`
  responde "não cabe" no marco que a fixture não declarou (`com_o_recurso_respondido`); os casos que
  publicam o definitivo deixam de mandar a declaração.
- [x] T013 `tests/fixtures/`: `publicando_em_silencio` monta o Edital publicado antes da regra — o do
  corpus do piloto, o do acervo —, e `cenario_julgavel` entrega o prazo já vencido, com
  `envelhecer_a_publicacao` e `recuar_o_recurso`.
- [x] T011 [P] [US6] `processo_seletivo/processos/management/commands/seed_demo.py`: todo marco semeado
  declara; sai o cenário da ausência (FR-11342).
- [x] T012 [P] [US6] `processo_seletivo/treinamento/construcao.py` e
  `coincidencias/management/commands/preparar_validacao_cpf_coincidente.py`: declaram, e deixam de mandar
  a declaração do definitivo (FR-11342).

## Fase 3 — A tela de quem elabora

- [x] T020 [US1] `interface/templates/interface/_marco.html`: a pergunta fora do bloco recolhido, duas
  respostas, nenhuma marcada, o prazo sob a resposta que o pede, a unidade oculta (FR-11300 a FR-11304,
  UX-3000 a UX-3002).
- [x] T021 [US1] `interface/forms.py`: `_janela_recursal`, `_declaracao_do_marco` e
  `blocos_opcionais_do_marco` com dois valores e a ausência (FR-11301, FR-11308).
- [x] T022 [US1] `interface/static/interface/classificacao.js` e o teste em `tests/javascript/`: a
  coluna Recurso diz a resposta ou que falta responder (FR-11306).
- [x] T023 [US1] `interface/templates/interface/_como_preencher_o_marco.html`: a ajuda das duas
  respostas (FR-11307, UX-3001).
- [x] T024 [US2] `interface/revisao.py`: a linha do recurso diz que falta responder (FR-11309).
- [x] T025 [US5] `interface/retificacao.py` e `interface/aplicacao_na_retificacao.py`: as duas respostas
  no nascimento e o rótulo do vazio (FR-11313, FR-11314).
- [x] T026 [US4] `interface/conducao_do_marco.py`, `interface/views.py`,
  `templates/interface/previa_de_publicacao.html` e `marco_conferir.html`: o campo da declaração sai
  (FR-11330).

## Fase 4 — O modelo de referência

- [x] T030 [US6] `processo_seletivo/editais/referencia/modelos/bolsista-por-carta-e-entrevista/v2.json`
  e `catalogo.py`: a versão 2, atual (FR-11340).
- [x] T031 [US6] `doc/revisao-de-dominio-dos-modelos-de-referencia/`: o registro da versão 2, os
  metadados e a prévia do derivado (FR-11341).
- [x] T032 [US6] guardião: nenhum modelo atual traz marco sem resposta (FR-11343).

## Fase 5 — Os testes

- [x] T040 `tests/integration/recursos/test_janela.py`, `tests/interface/test_janela_no_assistente.py`
  e `tests/interface/test_retificar_janela_recursal.py` reescritos para a regra nova.
- [x] T041 os casos novos de cada requisito, como a [rastreabilidade](rastreabilidade.md) os nomeia.
- [x] T042 os testes das specs superadas (`018`, `036`, `048`, `113`) atualizados onde fixavam o
  silêncio.
- [x] T043 `tests/integration/recursos/test_matriz_do_recurso_por_sorteio.py`: a matriz do achado,
  refeita com as duas respostas pelo caminho real (SC-5101, SC-5102).

## Fase 6 — Fecho

- [x] T050 a jornada no navegador com as duas respostas, registrada em [verificacao.md](verificacao.md)
  (SC-5102).
- [x] T051 [P] notas nas specs superadas (`018`, `048`, `113`), linha no `README` e as armadilhas
  no `AGENTS.md`.
- [x] T052 `make lint check` e a suíte inteira contra PostgreSQL (SC-5105).
- [ ] T053 **(humano)** a validação da SC-5104 com a equipe que elabora Editais.
- [x] T054 **(usuário)** a aprovação da versão 2 do modelo do bolsista, no merge do PR (D-007).
  *(26/12/2026, `225`: o PR foi mergeado, que era a aprovação pedida.)*
- [ ] T055 **(depois do merge)** a nota nas Novidades do GPS, a Visão do Sistema e o `CHANGELOG`
  dela. A nota só entra com o PR na `main` (`doc/curadoria-das-novidades.md`); o rascunho e os
  trechos a atualizar estão em [verificacao.md](verificacao.md).
