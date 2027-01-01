# Rastreabilidade da 274

`C` é `backend/tests/integration/portal/test_codigo_que_continua.py`; `N`, `backend/tests/navegador/test_jornada_do_codigo_que_continua.py`.

| Requisito | Prova |
|---|---|
| FR-17900, FR-17901 | `C::test_um_toque_confirma_o_codigo_e_abre_a_inscricao`, `C::test_quem_nao_tem_cadastro_segue_para_os_dados`, `C::test_a_vaga_que_nao_recebe_nao_promete`, `C::test_sem_vaga_a_caminho_o_botao_so_entra`, `C::test_acrescentar_email_a_conta_nao_ganha_o_botao` |
| FR-17902 | `C::test_duas_abas_cada_botao_abre_a_vaga_que_nomeou`, `C::test_o_email_informado_numa_aba_vale_para_a_vaga_dela` |
| FR-17903 | `C::test_a_tela_e_a_mesma_para_quem_tem_e_para_quem_nao_tem_conta` |
| FR-17904 | `C::test_o_endereco_compartilhado_para_na_tela_do_codigo`, `C::test_o_codigo_errado_nao_abre_e_a_tela_continua_na_vaga_dela`, `C::test_quem_ja_entrou_por_outra_aba_volta_a_vaga_e_nada_se_abre`, `C::test_passar_dias_entre_a_tela_e_o_codigo_pede_outro_codigo`, `C::test_de_outro_site_o_formulario_nao_entra` |
| FR-17905 | `C::test_a_vaga_forjada_nao_abre_nem_leva_para_fora` |
| FR-17906 | `C::test_o_prazo_que_acaba_com_a_tela_aberta_explica_e_registra`, `C::test_no_limite_volta_a_vaga_e_diz` |
| FR-17907 | `C::test_com_rascunho_continua_o_mesmo`, `C::test_com_a_inscricao_enviada_diz_que_ja_enviou`, `C::test_o_rascunho_de_prazo_encerrado_nao_se_diz_aberto`, `C::test_a_aba_que_ficou_para_tras_diz_o_que_a_vaga_oferece` |
| FR-17908 | `C::test_a_medicao_da_jornada_continua_certa`, `C::test_o_endereco_compartilhado_para_na_tela_do_codigo`, `C::test_a_vaga_que_nao_recebe_nao_comeca_jornada` |
| UX-6400, UX-6401, SC-10900 | `N::test_do_codigo_a_inscricao_sem_voltar_a_vaga`, `N::test_o_toque_duplo_na_conexao_lenta_manda_um_pedido_so` |
