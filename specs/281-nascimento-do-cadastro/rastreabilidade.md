# Rastreabilidade da 281

`P` é `backend/tests/integration/portal/test_nascimento_do_cadastro.py`; `U`, `backend/tests/unit/editais/test_nascimento_do_cadastro.py`; `C`, `backend/tests/interface/test_nascimento_na_composicao.py`; `R`, `backend/tests/unit/publicacoes/test_redacao_das_frases.py`; `D`, `backend/tests/integration/inscricoes/test_envio_sem_data.py`.

| Requisito | Prova |
|---|---|
| FR-18600 | `U::test_o_tipo_novo_passa_pela_elaboracao_e_pela_publicacao`, `U::test_duas_datas_de_nascimento_no_mesmo_perfil_sao_recusadas`, `C::test_a_escolha_sobrevive_ao_rascunho_e_aparece_na_revisao` |
| FR-18601 | `R::test_a_data_do_cadastro_diz_de_onde_vem`, `backend/tests/unit/publicacoes/test_agrupamento_seguro.py::test_a_data_do_cadastro_nao_se_manda_informar` |
| FR-18602, SC-11600 | `P::test_a_pessoa_ve_a_data_e_nao_a_digita`, `P::test_o_envio_congela_a_mesma_data_nos_dois_lugares`, `P::test_a_data_nao_se_guarda_no_rascunho_nem_por_pedido_montado` |
| FR-18603 | `P::test_corrigir_em_seus_dados_volta_a_inscricao_com_a_data_nova`, `P::test_com_a_data_congelada_a_tela_diz_com_quem_falar`, `P::test_sem_data_no_cadastro_o_envio_leva_ate_ela` |
| FR-18604 | `P::test_mudar_o_cadastro_depois_nao_muda_a_enviada` |
| FR-18605 | `D::test_o_fato_declarado_do_perfil_continua_exigido_com_a_data_no_cadastro`, `D::test_a_inscricao_pede_o_fato_em_branco_mesmo_com_a_data_no_cadastro` |
| FR-18606 | `U::test_a_previa_da_classificacao_trata_como_data`, `P::test_o_envio_congela_a_mesma_data_nos_dois_lugares` |
| FR-18607 | `U::test_so_a_data_de_nascimento_pedida_a_mao_recebe_aviso` |
| UX-7100 | `P::test_a_tela_so_fala_em_desempate_quando_o_edital_a_usa_nele` |
