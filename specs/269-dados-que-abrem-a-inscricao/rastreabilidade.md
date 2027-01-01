# Rastreabilidade da 269

`D` é `backend/tests/integration/portal/test_dados_que_abrem_a_inscricao.py`; `N`, `backend/tests/navegador/test_jornada_dos_dados_que_abrem.py`.

| Requisito | Prova |
|---|---|
| FR-17300, FR-17301, FR-17303 | `D::test_um_toque_guarda_os_dados_e_abre_a_inscricao` |
| FR-17302 | `D::test_o_erro_depois_do_prazo_nao_troca_a_vaga_da_tela`, `D::test_a_vaga_aberta_e_a_que_a_tela_nomeou_e_nao_a_da_outra_aba` |
| FR-17304 | `D::test_o_toque_repetido_leva_a_mesma_inscricao` |
| FR-17305 | `D::test_o_prazo_que_acaba_com_a_tela_aberta_guarda_os_dados_e_explica`, `D::test_as_inscricoes_suspensas_entre_a_tela_e_o_toque`, `D::test_o_limite_atingido_volta_a_pagina_da_vaga`, `D::test_a_vaga_retirada_com_a_tela_aberta_diz_que_os_dados_ficaram` |
| FR-17306 | `D::test_com_a_inscricao_ja_enviada_o_botao_nao_promete_abrir`, `D::test_com_o_prazo_ja_acabado_o_botao_nao_promete`, `D::test_quem_so_veio_corrigir_um_dado_nao_abre_inscricao`, `D::test_sem_vaga_a_caminho_a_tela_so_guarda` |
| FR-17307, SC-10301 | `D::test_o_endereco_forjado_guarda_os_dados_e_nao_abre_nada`, `D::test_sem_sessao_o_formulario_nao_grava_nem_abre` |
| FR-17308 | `D::test_a_medicao_da_jornada_continua_certa`, `D::test_a_inscricao_sem_clique_gravado_ganha_comeco`, `D::test_o_prazo_que_acaba_com_a_tela_aberta_guarda_os_dados_e_explica` |
| FR-17309 | `D::test_a_aba_de_quem_saiu_nao_grava_na_conta_de_quem_entrou`, `D::test_a_vaga_sem_a_conta_nao_grava` |
| FR-17310 | `D::test_o_aviso_da_reconciliacao_aparece_antes_de_perder_a_validade` |
| UX-5800, UX-5801, UX-5802, SC-10300 | `N::test_um_toque_depois_dos_dados` |
