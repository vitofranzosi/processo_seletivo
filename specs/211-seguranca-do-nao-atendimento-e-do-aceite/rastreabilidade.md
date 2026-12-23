# Rastreabilidade: Segurança do não atendimento e do aceite

Os casos `RT-` estão em [testes-de-regressao.md](testes-de-regressao.md). Onde eles moram:

- `tests/unit/convocacao/test_resposta.py`, `test_alcance.py`, `test_desfechos_cabiveis.py`;
- `tests/integration/convocacao/test_lote_pela_resposta.py` (RT-01 a RT-26, RT-44);
- `tests/integration/convocacao/test_aceite_com_requerimento.py` (RT-27 a RT-36, RT-62);
- `tests/integration/convocacao/test_nao_atendimento_individual.py` (RT-46 a RT-50, RT-64, RT-65);
- `tests/interface/test_vencidas_na_convocacao.py` (RT-24, RT-39, RT-45, RT-47, RT-49 a RT-53, RT-63, RT-66, RT-70, RT-71);
- `tests/unit/interface/test_andamento_situacoes.py`, `test_conducao_da_convocacao.py` (RT-37 a RT-43);
- `tests/integration/portal/test_rascunho_anexado.py` (RT-54 a RT-57);
- `tests/integration/convocacao/test_inventariar_desfechos_sem_lastro.py` (RT-59 a RT-61, RT-69);
- `tests/unit/convocacao/test_resposta.py` e `test_lote_pela_resposta.py` (RT-67, RT-68).

| Requisito | Tarefa | Casos |
|---|---|---|
| FR-11500 a FR-11508 | T002, T003, T053 | RT-01 a RT-19, RT-64, RT-67 |
| FR-11510, FR-11511 | T006 | RT-01 a RT-21 |
| FR-11512, FR-11513 | T007, T009 | RT-09, RT-24 |
| FR-11514 | T007 | RT-22, RT-23 |
| FR-11515, FR-11516 | T008 | RT-26 |
| FR-11517 | T047 | RT-66 |
| FR-11518 | T056 | RT-70, RT-71 |
| FR-11520 a FR-11523 | T016, T017 | RT-46 a RT-51, RT-64, RT-65 |
| FR-11525 | T017, T018 | RT-47 |
| FR-11524 | T018 | RT-52, RT-53 |
| FR-11530 a FR-11535 | T021, T022 | RT-27 a RT-35, RT-62 |
| FR-11536 a FR-11538 | T023, T054 | RT-36, RT-45, RT-63, RT-68 |
| FR-11540 a FR-11542 | T025, T055 | RT-59 a RT-61, RT-69 |
| FR-11550 a FR-11554 | T011, T012, T013 | RT-37 a RT-40 |
| FR-11555 a FR-11557 | T014 | RT-41 a RT-43 |
| FR-11558 | T003 | RT-44 |
| FR-11560 a FR-11563 | T031 | RT-54 a RT-58 |
| FR-11570 | T002, T007 | RT-21; os testes de hoje da `019` e da `115` |
| FR-11571 | — | nenhum código de papel, permissão ou configuração no diff |
| UX-3100, UX-3101 | T009 | RT-24, T042 |
| UX-3102 | T023 | T042 |
| UX-3103 | T017 | RT-49, T042 |
| UX-3104 | T031 | T042 |
| UX-3105 | T012 | RT-38 |
| SC-5300, SC-5303 | T041 | RT-21, RT-39 |
| SC-5301 | T021, T022 | RT-27 a RT-34 |
| SC-5302 | T022 | RT-35 |
| SC-5304 | T031 | RT-54 a RT-57 |
| SC-5305 | T003 | RT-44 |
| SC-5306 | T046 | com pessoas |
| SC-5307 | T016 | RT-46, RT-64, RT-65 |
