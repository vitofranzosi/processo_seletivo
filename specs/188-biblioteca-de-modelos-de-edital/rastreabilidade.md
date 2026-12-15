# Rastreabilidade — 188

Uma linha por identificador em negrito da [spec](spec.md). Tarefas em [tasks.md](tasks.md); caminhos de teste relativos a `backend/`.

| Requisito | Tarefas | Testes / verificação |
|---|---|---|
| FR-9000 | T004, T005, T010 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/migrations/test_migrations.py` |
| FR-9001 | T004, T005, T010 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/migrations/test_migrations.py` |
| FR-9002 | T004, T005, T010 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/migrations/test_migrations.py` |
| FR-9003 | T004, T005, T010 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/migrations/test_migrations.py` |
| FR-9004 | T005, T015 | `tests/integration/editais/test_modelos_de_edital.py` (`test_o_modelo_nao_se_exclui`) |
| FR-9005 | T004, T005, T010 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/migrations/test_migrations.py` |
| FR-9006 | T010, T014, T019 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9007 | T010, T014, T019 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9008 | T010, T014, T019 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9009 | T010, T014, T019 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9010 | T010, T014, T019 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9011 | T010, T014, T019 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9012 | T010, T014, T019 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9013 | T009, T016 | `tests/authorization/test_modelos_de_edital.py`, `tests/seguranca/test_papel_institucional_administra_unidades.py` |
| FR-9014 | T007, T010, T017 | `tests/unit/editais/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9015 | T007, T010, T017 | `tests/unit/editais/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9016 | T007, T010, T017 | `tests/unit/editais/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9017 | T007, T010, T017 | `tests/unit/editais/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9018 | T007, T010, T017 | `tests/unit/editais/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9019 | T017 | `tests/interface/test_modelos_de_edital.py` |
| FR-9020 | T017 | `tests/interface/test_modelos_de_edital.py` |
| FR-9021 | T017 | `tests/interface/test_modelos_de_edital.py` |
| FR-9022 | T021 | `tests/interface/test_modelos_de_edital.py` (`test_o_quarto_ponto_de_partida`) |
| FR-9023 | T002, T012, T018 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9024 | T002, T012, T018 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9025 | T002, T012, T018 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9026 | T012, T016 | `tests/authorization/test_modelos_de_edital.py` |
| FR-9027 | T012, T016 | `tests/authorization/test_modelos_de_edital.py` |
| FR-9028 | T012 | `tests/integration/editais/test_modelos_de_edital.py` (`test_o_evento_de_aplicacao_nomeia_modelo_versao_e_o_que_revisar`) |
| FR-9029 | T012 | `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9030 | T012 | `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9031 | T002, T003 | `tests/integration/editais/test_reaproveitamento*.py`, `tests/importacao`, `tests/interface/test_modelos_de_edital.py` (`test_o_banner_do_reaproveitamento_continua_o_de_sempre`) |
| FR-9032 | T007 | `tests/unit/editais/test_modelos_de_edital.py` |
| FR-9033 | T022 | `tests/interface/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9034 | T022 | `tests/interface/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9035 | T022 | `tests/interface/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9036 | T022 | `tests/interface/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9037 | T007, T022 | revisão: nenhuma regra nova em `editais/domain/validation.py` |
| FR-9038 | T016, T025 | `tests/authorization/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9039 | T016, T025 | `tests/authorization/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9040 | T016, T025 | `tests/authorization/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9041 | T016, T025 | `tests/authorization/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9042 | T016, T025 | `tests/authorization/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9043 | T016, T025 | `tests/authorization/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| FR-9044 | T020 | `tests/interface/test_modelos_de_edital.py` (`test_o_item_da_barra_aparece_a_quem_elabora`), `tests/interface/test_shell_da_gestao.py` |
| FR-9045 | T009 | `tests/seguranca/test_papel_institucional_administra_unidades.py`, `tests/authorization/test_administrar_unidades.py`, `quickstart.md` |
| FR-9046 | T017, T019 | `tests/interface/test_modelos_de_edital.py` |
| FR-9047 | T012 | `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9048 | T012 | `tests/integration/editais/test_modelos_de_edital.py` |
| FR-9049 | T012 | `tests/integration/editais/test_modelos_de_edital.py` |
| SC-3120 | T013 | `tests/integration/editais/test_modelos_de_edital.py` |
| SC-3121 | T013 | `tests/integration/editais/test_modelos_de_edital.py` |
| SC-3122 | T015 | `tests/integration/editais/test_modelos_de_edital.py` |
| SC-3123 | T013 | `tests/integration/editais/test_modelos_de_edital.py` |
| SC-3124 | T013 | `tests/integration/editais/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| SC-3125 | T016 | `tests/authorization/test_modelos_de_edital.py`, `tests/interface/test_modelos_de_edital.py` |
| SC-3126 | T008 | `tests/unit/editais/test_modelos_de_edital.py` |
| SC-3127 | T008 | `tests/unit/editais/test_modelos_de_edital.py`, `tests/integration/editais/test_modelos_de_edital.py` |
| SC-3128 | T003 | `tests/integration/editais/test_reaproveitamento*.py`, `tests/importacao` |
| SC-3129 | T029 | `capturas/` e console do navegador |
| SC-3130 | — | validação humana pendente (quickstart) |
| UX-1120 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1121 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1122 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1123 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1124 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1125 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1126 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1127 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1128 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
| UX-1129 | T017, T018, T019, T024, T029 | `tests/interface/test_modelos_de_edital.py`, `capturas/` |
