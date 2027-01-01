# Rastreabilidade da 286

`F` é `backend/tests/navegador/test_jornada_da_foto_nas_outras_telas.py`.

| Requisito | Prova |
|---|---|
| FR-19200 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_fotografar_conferir_e_enviar_na_identificacao`, `F::test_substituir_o_enviado_por_uma_foto` |
| FR-19201 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_o_requerimento_assinado_a_mao_vai_num_pdf_so` |
| FR-19202 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_fotografar_conferir_e_enviar_na_identificacao` |
| FR-19203 | `F::test_cancelar_a_foto_devolve_o_arquivo_que_estava_escolhido`, `F::test_o_removido_nao_volta_com_o_cancelamento`, `F::test_a_foto_escolhida_no_campo_tambem_no_computador` |
| FR-19204 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_na_identificacao_o_pdf_segue_sem_mudar_e_apaga_o_aviso` |
| FR-19205 | `F::test_sair_com_foto_escolhida_pergunta_e_a_removida_nao`, `F::test_fotografar_conferir_e_enviar_na_identificacao` |
| FR-19206 | `F::test_a_internet_que_cai_deixa_a_foto_escolhida` |
| FR-19207 | `F::test_a_convocacao_sem_os_recursos_fica_como_era`, `F::test_a_identificacao_sem_script_fica_como_era` |
| UX-7600, SC-12200 | `F::test_fotografar_conferir_e_enviar_na_convocacao` |
| UX-7601 | `F::test_o_requerimento_assinado_a_mao_vai_num_pdf_so` |
| SC-12201 | a fixture `tela`, que reprova qualquer violação da política |
