# Rastreabilidade: O que mudou no cálculo (229)

Caminhos relativos a `backend/tests/`. `dom` = `unit/classificacao/test_mudanca.py`; `tela` = `interface/test_o_que_mudou.py`;
`perf` = `performance/test_ordenacao.py`.

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-13100 | T001 | `dom::test_a_nota_que_entra_nomeia_quem_mudou_e_conta_quem_foi_empurrado` |
| FR-13101 | T001, T003 | `tela::test_a_conferencia_diz_quem_mudou_o_efeito_e_a_causa` |
| FR-13102 | T002 | `tela::test_sem_retrato_legivel_a_tela_diz_so_que_mudou` |
| FR-13103 | T002 | `tela::test_o_recurso_e_a_inscricao_cancelada_sao_ditos_como_causa`, `tela::test_o_recurso_e_a_causa_mesmo_com_o_edital_retificado`, `tela::test_quem_volta_por_recurso_numa_etapa_anterior_tem_a_causa_dita` |
| FR-13104 | T003 | `tela::test_a_recusa_volta_a_conferencia_com_o_que_mudou` |
| FR-13105 | T004 | `tela::test_o_gesto_de_todas_as_listas_diz_o_que_mudou_na_recusada`, `tela::test_a_falha_ao_explicar_nao_perde_o_desfecho_do_gesto` |
| FR-13106 | T005 | `tela::test_a_ordem_desatualizada_diz_quem_troca_de_lado_na_faixa_definida`, `tela::test_a_ordem_em_dia_nao_tem_o_bloco` |
| FR-13107 | T002 | `tela::test_a_auditoria_nao_leva_retrato` |
| SC-6700 | T006 | `doc/evidencias-o-que-mudou-2026-12-27.md` |
| SC-6701 | T002 | `perf::test_mil_posicoes_explicadas_no_mesmo_teto_e_com_as_mesmas_consultas` |
