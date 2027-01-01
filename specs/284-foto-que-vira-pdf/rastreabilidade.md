# Rastreabilidade da 284

`F` é `backend/tests/navegador/test_jornada_da_foto.py`; `J`, `backend/tests/javascript/foto.test.js`.

| Requisito | Prova |
|---|---|
| FR-19000 | `F::test_fotografar_conferir_e_anexar`, `F::test_a_foto_escolhida_no_campo_tambem_vira_pdf_e_no_computador` |
| FR-19001 | `F::test_fotografar_conferir_e_anexar`, `F::test_a_foto_escolhida_no_campo_tambem_vira_pdf_e_no_computador`, `J` |
| FR-19002 | `F::test_fotografar_conferir_e_anexar`, `F::test_cancelar_pergunta_e_nao_anexa_nada`, `F::test_cancelar_enquanto_prepara_nao_traz_a_foto_de_volta` |
| FR-19011 | `F::test_a_pagina_que_ia_seguir_sozinha_espera_a_foto`, `F::test_a_troca_de_modalidade_que_esperava_fica_para_depois_da_foto`, `F::test_sair_com_foto_por_anexar_pergunta`, `F::test_esc_repetido_nao_leva_as_paginas` |
| FR-19003, FR-19004 | `F::test_frente_e_verso_num_arquivo_so`, `F::test_ampliar_mostra_a_letra_pequena` |
| FR-19005 | `F::test_fotografar_conferir_e_anexar`, `J` |
| FR-19006 | `F::test_o_pdf_escolhido_segue_sem_um_byte_de_diferenca` |
| FR-19007 | `F::test_conferir_enquanto_outro_documento_sobe`, `F::test_duas_fotos_escolhidas_antes_de_o_script_chegar_se_conferem_uma_a_uma`, `F::test_o_documento_que_deixou_de_ser_pedido_nao_recebe_a_foto`, `F::test_sem_internet_o_pdf_da_foto_fica_para_tentar_de_novo` |
| FR-19008 | `F::test_fotografar_conferir_e_anexar`, `J` |
| FR-19009 | `F::test_sem_script_continua_so_pdf`, `F::test_navegador_sem_os_recursos_continua_so_pdf` |
| FR-19010 | `F::test_o_que_passa_do_limite_nao_se_anexa` |
| UX-7400, SC-12000 | `F::test_fotografar_conferir_e_anexar` |
| UX-7401 | `F::test_cancelar_pergunta_e_nao_anexa_nada`, `F::test_o_foco_volta_ao_documento_mesmo_com_a_lista_trocada`, `F::test_cancelada_a_foto_do_campo_nada_parece_escolhido`, `F::test_o_teclado_ve_onde_esta_no_campo_de_arquivo` |
| SC-12001 | a fixture `tela` de `F`, que reprova qualquer violação da política |
