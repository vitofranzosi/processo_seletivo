# Rastreabilidade da 280

`T` é `backend/tests/integration/portal/test_dados_exigidos_pelo_edital.py`; `N`, `backend/tests/navegador/test_jornada_dos_dados_do_edital.py`; `G`, `backend/tests/integration/inscricoes/test_gate_do_portal.py`.

| Requisito | Prova |
|---|---|
| FR-18500, SC-11500 | `T::test_o_que_se_responde_fica_no_rascunho_e_volta_a_tela`, `T::test_avancar_sem_javascript_guarda_e_leva_a_revisao`, `N::test_de_sua_inscricao_ao_envio_sem_perder_nada`, `N::test_trocar_de_aplicativo_com_o_campo_aberto_guarda`, `N::test_sem_internet_a_tela_diz_e_guarda_quando_ela_volta` |
| FR-18501 | `T::test_o_valor_impossivel_nao_se_guarda_nem_apaga_o_anterior`, `T::test_trocar_de_modalidade_conserva_os_dados`, `N::test_o_que_nao_serve_a_tela_diz_e_nao_guarda` |
| FR-18502 | `T::test_guardar_um_dado_nao_toca_no_outro_nem_no_telefone`, `T::test_duas_abas_a_atrasada_nao_desfaz_a_mais_nova`, `N::test_duas_abas_cada_uma_guarda_so_o_que_mudou_nela`, `T::test_a_aba_antiga_nao_devolve_o_dado_que_outra_corrigiu`, `N::test_a_aba_antiga_que_so_troca_a_concorrencia_nao_desfaz_o_dado_da_outra` |
| FR-18503, SC-11501 | `T::test_avancar_sem_javascript_guarda_e_leva_a_revisao`, `G::test_o_gate_esconde_o_envio_ate_o_reconhecimento` |
| FR-18504 | `T::test_a_retificacao_que_troca_o_dado_conserva_so_o_que_ainda_vale`, `T::test_corrigir_so_o_nome_do_dado_conserva_a_resposta`, `T::test_a_pagina_de_antes_da_retificacao_nao_apaga_o_dado_que_nao_mostrava`, `T::test_guardar_um_dado_que_o_edital_ja_trocou_nao_diz_guardado` |
| FR-18505 | `T::test_o_envio_congela_o_do_rascunho_e_o_esvazia`, `T::test_o_envio_confere_de_novo_o_que_esta_guardado`, `T::test_o_banco_recusa_dado_de_rascunho_numa_enviada` |
| FR-18506 | `T::test_sem_o_dado_o_envio_e_recusado_registrado_e_nada_congela`, `G::test_o_gate_esconde_o_envio_ate_o_reconhecimento`, `T::test_o_apoio_ve_que_falta_e_nao_ve_o_valor` |
| FR-18507 | `T::test_a_trilha_registra_a_gravacao_sem_o_valor`, `T::test_outra_pessoa_nao_guarda_nem_le` |
| FR-18508 | `T::test_o_que_mudou_depois_da_revisao_nao_congela_sem_ser_lido`, `T::test_a_data_do_cadastro_tambem_e_conferida` |
| UX-7000 | `T::test_faltando_um_dado_a_pessoa_cai_no_campo_e_o_resto_fica_guardado` |
| UX-7001 | `T::test_o_dado_em_meses_ajuda_a_converter` |
