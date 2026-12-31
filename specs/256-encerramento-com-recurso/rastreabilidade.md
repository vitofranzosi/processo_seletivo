# Rastreabilidade: O encerramento espera o que se deve a quem recorreu (256)

`E` é `backend/tests/integration/processos/test_encerramento_e_o_recurso.py`; `R`, `backend/tests/integration/divulgacao/test_resultado_proprio_da_etapa.py`; `T`, `backend/tests/interface/test_advertencia_do_encerramento_do_processo.py`.

| Requisito | Teste |
|---|---|
| FR-16000 | `E::test_o_recurso_sem_decisao_impede_e_o_indeferido_libera`, `E::test_a_providencia_impede_ate_a_ordem_que_a_cita_ser_publicada` |
| FR-16001 | `E::test_a_analise_das_inscricoes_com_prazo_aberto_impede_encerrar_o_edital`, `R::test_convocacao_preliminar_e_definitiva_sem_ato_de_ordenacao` |
| FR-16002, SC-9000 | `E::test_a_correcao_direta_impede_ate_a_classificacao_corrigida_ser_publicada`, `E::test_a_reavaliacao_impede_ate_ser_cumprida_e_publicada`, `R::test_convocacao_preliminar_e_definitiva_sem_ato_de_ordenacao` |
| FR-16003 | `E::test_o_resultado_por_divulgar_que_abre_recurso_impede`, `E::test_sem_recurso_previsto_o_resultado_por_divulgar_nao_impede`, `R::test_convocacao_preliminar_e_definitiva_sem_ato_de_ordenacao` |
| FR-16004 | `E::test_o_cancelado_nao_prende_o_processo_e_o_recurso_continua_como_estava` |
| FR-16005 | `E::test_depois_do_fim_nao_se_divulga_o_que_abriria_prazo`, `E::test_sem_recurso_previsto_o_resultado_por_divulgar_nao_impede` |
| FR-16006 | `T::test_o_recurso_que_impede_o_edital_impede_o_processo` |
| SC-9001 | `E::test_o_processo_concluido_encerra` |
