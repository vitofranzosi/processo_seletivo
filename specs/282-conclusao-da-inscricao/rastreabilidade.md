# Rastreabilidade da 282

`C` é `backend/tests/integration/portal/test_conclusao_da_inscricao.py`; `N`, `backend/tests/navegador/test_jornada_do_envio.py`; `M`, `backend/tests/integration/portal/test_confirmacao_de_inscricao.py`; `I`, `backend/tests/portal/test_evidencia_de_identificacao.py`; `D`, `backend/tests/portal/test_conclusao_depois_de_decidida.py`.

| Requisito | Prova |
|---|---|
| FR-18700, FR-18701 | `C::test_o_essencial_vem_antes_da_prova` |
| FR-18702 | `N::test_a_conclusao_cabe_na_primeira_tela_e_a_impressao_leva_a_prova`, `C::test_o_essencial_vem_antes_da_prova` |
| FR-18703 | `C::test_a_proxima_data_e_a_do_edital_em_vigor`, `C::test_quem_volta_depois_nao_le_uma_data_que_ja_passou`, `D::test_o_edital_que_terminou_diz_como` |
| FR-18704 | `C::test_cancelada_nao_diz_que_foi_enviada_e_a_refeita_tem_a_propria_conclusao`, `D::test_a_que_perdeu_o_efeito_nao_diz_em_destaque_que_foi_enviada` |
| FR-18705 | `M::test_o_comprovante_diz_inscricao_enviada_e_para_onde_foi_a_mensagem`, `I::test_comprovante_confirma_envio_antes_de_indicar_a_acao` |
| FR-18706 | `C::test_os_dados_exigidos_entram_no_comprovante_e_no_codigo`, `C::test_o_comprovante_ja_mostrado_sem_os_dados_continua_o_mesmo`, `C::test_a_mensagem_de_confirmacao_nao_leva_os_dados` |
| FR-18707 | `D::test_a_convocacao_aberta_aparece_e_some_com_a_renuncia`, `D::test_a_vaga_confirmada_nao_le_que_enviar_nao_garante`, `D::test_o_passo_que_falta_vem_com_o_nome_da_etapa`, `D::test_o_passo_em_curso_diz_que_falta` |
| FR-18708 | `C::test_a_data_do_cadastro_nao_sai_no_papel_e_a_conferencia_a_diz` |
| UX-7200, SC-11700 | `N::test_a_conclusao_cabe_na_primeira_tela_e_a_impressao_leva_a_prova` |
| UX-7201 | `C::test_a_tela_nao_sugere_aprovacao` |
