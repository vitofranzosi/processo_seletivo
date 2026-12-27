# Rastreabilidade: Uma pessoa, do começo ao fim (230)

Caminhos relativos a `backend/tests/`. `tela` = `interface/test_percurso.py`.

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-13200 | T001 | `tela::test_a_pessoa_eliminada`, `tela::test_a_convocacao_fecha_o_percurso` |
| FR-13201 | T002 | `tela::test_a_porta_e_a_da_classificacao`, `tela::test_o_rascunho_e_a_inscricao_de_outro_edital_nao_existem` |
| FR-13202 | T002 | `tela::test_a_pagina_nao_mostra_cpf_nem_grava`, `tela::test_a_explicacao_e_a_da_classificacao_sem_a_tabela_dos_outros` |
| FR-13203 | T001 | `tela::test_quem_espera_le_o_que_falta`, `tela::test_a_inscricao_cancelada`, `tela::test_a_eliminacao_depois_do_aceite_e_o_que_vale`, `tela::test_a_reclassificacao_nao_encerra_o_percurso` |
| FR-13204 | T001 | `tela::test_a_cotista_que_entra_pela_ampla`, `tela::test_a_cotista_que_so_segue_pela_reserva`, `tela::test_quem_saiu_da_reserva_nao_segue_mais_por_ela` |
| FR-13205 | T001 | `tela::test_a_explicacao_e_a_da_classificacao_sem_a_tabela_dos_outros`, `tela::test_a_classificacao_desatualizada_e_dita` |
| FR-13206 | T003 | `tela::test_o_nome_na_lista_e_no_ato_leva_ao_percurso` |
| FR-13207 | T004 | `tela::test_o_corte_diz_por_qual_lista_segue_quem_ficou_fora`, `tela::test_o_corte_nao_diz_que_segue_quem_foi_eliminado` |
| FR-13208 | T002 | nenhum caminho até a página fora da classificação e do corte; decisão registrada na research |
| SC-6800 | T001 | `tela::test_a_pessoa_eliminada`, `tela::test_a_pessoa_fora_da_faixa`, `tela::test_a_cotista_que_entra_pela_ampla` |
| SC-6801 | T006 | pendente, com pessoas |
