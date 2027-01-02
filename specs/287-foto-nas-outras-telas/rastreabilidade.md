# Rastreabilidade da 287

`F` é `backend/tests/navegador/test_jornada_da_foto_nas_outras_telas.py`.

| Requisito | Prova |
|---|---|
| FR-19300 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_fotografar_conferir_e_enviar_na_identificacao`, `F::test_substituir_o_enviado_por_uma_foto` |
| FR-19301 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_o_requerimento_assinado_a_mao_vai_num_pdf_so` |
| FR-19302 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_fotografar_conferir_e_enviar_na_identificacao` |
| FR-19303 | `F::test_cancelar_a_foto_devolve_o_arquivo_que_estava_escolhido`, `F::test_o_removido_nao_volta_com_o_cancelamento`, `F::test_a_foto_escolhida_no_campo_tambem_no_computador`, `F::test_a_foto_arrastada_e_cancelada_devolve_o_ultimo_arquivo` |
| FR-19304 | `F::test_fotografar_conferir_e_enviar_na_convocacao`, `F::test_na_identificacao_o_pdf_segue_sem_mudar_e_apaga_o_aviso` |
| FR-19305 | `F::test_sair_com_foto_escolhida_pergunta_e_a_removida_nao`, `F::test_a_mesma_foto_em_dois_documentos_avisa_e_o_lote_parcial_guarda_a_segunda`, `F::test_o_requerimento_assinado_a_mao_vai_num_pdf_so`, `F::test_fotografar_conferir_e_enviar_na_identificacao`, `F::test_com_a_sessao_expirada_baixar_leva_a_tela_de_acesso` |
| FR-19306 | `F::test_a_internet_que_cai_deixa_a_foto_escolhida`, `F::test_na_identificacao_nao_se_comeca_foto_durante_o_envio` |
| FR-19307 | `F::test_a_convocacao_sem_os_recursos_fica_como_era`, `F::test_a_identificacao_sem_script_fica_como_era` |
| UX-7700, SC-12300 | `F::test_fotografar_conferir_e_enviar_na_convocacao` |
| UX-7701 | `F::test_o_requerimento_assinado_a_mao_vai_num_pdf_so` |
| SC-12301 | a fixture `tela`, que reprova qualquer violação da política |
