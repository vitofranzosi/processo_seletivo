# Rastreabilidade — 204

Uma linha por identificador em negrito da [spec](spec.md). Tarefas em [tasks.md](tasks.md); caminhos de teste relativos a `backend/`.

**Conferida na implementação** (22/12/2026, T049): cada arquivo citado existe e exercita o requisito.

| Requisito | Tarefas | Testes / verificação |
|---|---|---|
| FR-10800 | T005, T011, T026 | `tests/integration/editais/test_grupos.py`, `tests/interface/test_composicao_dos_grupos.py` |
| FR-10801 | T005, T019 | `tests/unit/classificacao/test_prioridade_por_grupo.py` |
| FR-10802 | T011, T025 | `tests/integration/editais/test_grupos.py`, `tests/integration/editais/test_validacao_dos_grupos.py` |
| FR-10803 | T029 | `tests/integration/publicacoes/test_documento_com_grupos.py`, `tests/unit/editais/test_clausula_dos_grupos.py` |
| FR-10804 | T005, T030 | `tests/integration/inscricoes/test_escolha_do_grupo.py` (grupo fora do quadro e das prévias de cotas) |
| FR-10805 | T003, T004, T010 | `tests/contract/test_elevacao_degrau_31.py`, `tests/unit/editais/test_forma_do_snapshot.py` |
| FR-10806 | T014, T028 | `tests/contract/test_mutabilidade.py`, `tests/integration/publicacoes/test_retificacao_dos_grupos.py` |
| FR-10807 | T030, T033, T034 | `tests/integration/inscricoes/test_escolha_do_grupo.py` |
| FR-10808 | T006, T033 | `tests/integration/inscricoes/test_grupo_imutavel.py`, `tests/integration/inscricoes/test_escolha_do_grupo.py` |
| FR-10809 | T032, T035 | `tests/integration/portal/test_inscricao_com_grupos.py` |
| FR-10810 | T030, T034 | `tests/integration/inscricoes/test_escolha_do_grupo.py` |
| FR-10811 | T005, T012, T025, T026 | `tests/integration/editais/test_validacao_dos_grupos.py` |
| FR-10812 | T015, T016, T019, T020 | `tests/unit/classificacao/test_prioridade_por_grupo.py`, `tests/unit/classificacao/test_corte_com_grupos.py` |
| FR-10813 | T015, T016, T019 | `tests/unit/classificacao/test_corte_com_grupos.py` |
| FR-10814 | T016 | `tests/unit/classificacao/test_corte_com_grupos.py` |
| FR-10815 | T016 | `tests/unit/classificacao/test_corte_com_grupos.py` (continuação) |
| FR-10816 | T015, T052 | `tests/unit/classificacao/test_prioridade_por_grupo.py`, suíte inteira sem alteração de asserção |
| FR-10817 | T017, T024 | `tests/integration/grupos/test_ordem_e_corte.py` |
| FR-10818 | T017, T023 | `tests/integration/grupos/test_ordem_e_corte.py` |
| FR-10819 | T037, T038 | `tests/integration/grupos/test_vaga_pelo_grupo.py`, `tests/integration/grupos/test_fundamento_do_grupo.py` |
| FR-10820 | T039, T040, T041 | `tests/integration/grupos/test_reserva_antes_do_grupo.py`, `tests/integration/publicacoes/test_documento_com_grupos.py` |
| FR-10821 | T031, T036 | `tests/integration/divulgacao/test_listas_por_grupo.py` |
| FR-10822 | T022, T031, T036 | `tests/integration/divulgacao/test_listas_por_grupo.py` |
| FR-10823 | T031 | `tests/integration/divulgacao/test_listas_por_grupo.py` |
| FR-10824 | T043, T044, T046 | `tests/integration/grupos/test_comprovacao_do_grupo.py`, `tests/interface/test_consolidacao_do_grupo.py` |
| FR-10825 | T008, T043, T045 | `tests/integration/grupos/test_comprovacao_do_grupo.py` |
| FR-10826 | T021, T043 | `tests/integration/grupos/test_comprovacao_do_grupo.py` |
| FR-10827 | T013, T047 | `tests/integration/editais/test_grupos_no_reaproveitamento.py`, `tests/integration/editais/test_modelos_de_referencia.py` |
| FR-10828 | T047, T048 | `tests/referencia_sintetica.py`, `tests/integration/editais/test_modelos_de_referencia.py` |
| FR-10829 | T042 | registro na linha do README e na nota; sem teste — é pendência de governança |
| FR-10830 | T005, T025, T026 | `tests/integration/editais/test_validacao_dos_grupos.py` |
| FR-10831 | T018, T025 | `tests/integration/editais/test_validacao_dos_grupos.py` |
| UX-2500 | T026, T027 | `tests/interface/test_composicao_dos_grupos.py` |
| UX-2501 | T032, T034 | `tests/integration/portal/test_inscricao_com_grupos.py` |
| UX-2502 | T031, T036 | `tests/integration/divulgacao/test_listas_por_grupo.py` |
| UX-2503 | T046 | `tests/interface/test_consolidacao_do_grupo.py` |
| SC-4600 | T016, T017, T053 | `tests/unit/classificacao/test_corte_com_grupos.py`, `verificacao.md` (quickstart §2) |
| SC-4601 | T052 | suíte inteira; as suítes do quickstart §6 sem alteração de asserção |
| SC-4602 | T032 | `tests/integration/portal/test_inscricao_com_grupos.py` |
| SC-4603 | T048 | `tests/integration/editais/test_modelos_de_referencia.py` |
| SC-4604 | — | spec, Clarifications (21/12/2026) |
| SC-4605 | T053 | `verificacao.md` (quickstart §2 a §5, sem convocação fora do sistema) |
| SC-4606 | T039 | `tests/integration/grupos/test_reserva_antes_do_grupo.py` |
