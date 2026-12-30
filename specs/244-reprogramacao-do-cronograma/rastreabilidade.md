# Rastreabilidade: Reprogramar o Cronograma (244)

Caminhos relativos a `backend/tests/`. `tela` é `interface/test_reprogramar_cronograma.py`; `conta`, `unit/editais/test_reprogramacao.py`; `jornada`, `navegador/test_jornada_da_reprogramacao.py`.

| Requisito | Teste |
|---|---|
| FR-14600 | `tela::test_no_modelo_do_gps_so_as_datas_mudam`, `tela::test_nas_extracoes_reais_so_as_datas_mudam`, `tela::test_no_edital_reaproveitado_so_as_datas_mudam`, `tela::test_no_modelo_da_instituicao_so_as_datas_mudam`, `tela::test_no_edital_composto_a_mao_so_as_datas_mudam` |
| FR-14601, SC-7954 | `tela::test_fora_da_elaboracao_a_tela_nao_existe`, `tela::test_quem_nao_elabora_nao_reprograma`, `tela::test_outra_unidade_e_quem_nao_entrou` |
| FR-14602 | `tela::test_o_edital_de_2025_vai_para_2027_com_uma_data`, `tela::test_o_cronograma_vazio_nao_oferece_e_a_rota_volta` |
| FR-14603, FR-14604 | `tela::test_a_importacao_pergunta_e_manter_e_o_de_sempre`, `tela::test_a_importacao_leva_a_reprogramacao_com_o_mesmo_rascunho` |
| FR-14605 | `conta::test_a_partida_e_a_inscricao_ou_o_primeiro_a_comecar` |
| FR-14606, UX-4151 | `tela::test_o_edital_de_2025_vai_para_2027_com_uma_data` |
| FR-14607, SC-7952 | `conta::test_o_ano_errado_e_suspeito_e_so_ele`, `conta::test_o_cronograma_comum_nao_e_suspeito`, `tela::test_nas_extracoes_reais_so_as_datas_mudam` |
| FR-14608, FR-14609 | `tela::test_a_partida_suspeita_exige_resposta`, `tela::test_a_partida_corrigida_leva_os_eventos_para_o_ano_certo`, `tela::test_a_partida_confirmada_segue_com_ela`, `conta::test_a_correcao_vale_para_a_conta_e_nao_mexe_no_termino` |
| FR-14610 | `conta::test_todos_andam_os_mesmos_dias_e_guardam_a_hora`, `conta::test_atravessar_o_29_de_fevereiro_conta_dias` |
| FR-14611 | `tela::test_o_modelo_aplicado_continua_reconstruivel`; os testes da `201`, sem alteração |
| FR-14612 | `tela::_reprogramar_e_comparar`: calcular não grava nada, em toda origem |
| FR-14613 | `conta::test_so_as_datas_mudam`, `tela::_reprogramar_e_comparar` |
| FR-14614, UX-4152, UX-4153 | `conta::test_as_marcas_dizem_e_nao_impedem` |
| FR-14615 | `conta::test_o_que_impede_de_gravar`, `tela::test_as_datas_impossiveis_nao_se_gravam`, `tela::test_o_evento_longe_demais_se_diz_e_nao_derruba_a_pagina` |
| FR-14616 | `tela::test_o_edital_de_2025_vai_para_2027_com_uma_data` |
| FR-14617 | `tela::test_a_extracao_do_sorteio_aparece_e_nao_anda` |
| FR-14618, SC-7953 | `tela::test_recalcular_guarda_o_ajuste_e_a_outra_acao_o_desfaz`, `tela::test_a_partida_fora_da_janela_nao_perde_o_ajuste`, `tela::test_a_data_recusada_devolve_a_previa_com_os_ajustes` |
| FR-14619, FR-14620 | Postergados |
| FR-14621 | `jornada::test_desistir_nao_muda_nada` |
| FR-14622 | `jornada::test_da_edicao_passada_a_nova` |
| FR-14623 | `tela::test_o_que_se_grava_e_o_que_a_previa_mostra`, `tela::test_mudar_a_partida_e_gravar_sem_calcular_volta_para_conferir` |
| FR-14624 | `tela::test_o_rascunho_mudado_no_meio_recusa_e_mantem_so_os_ajustes`, `tela::test_a_corrida_dentro_da_gravacao_tambem_volta`, `tela::test_o_segundo_clique_nao_grava_de_novo` |
| FR-14625, SC-7951 | `tela::_reprogramar_e_comparar`, `tela::test_sem_o_registro_a_gravacao_se_desfaz` |
| FR-14626 | `tela::test_o_registro_diz_o_antes_o_depois_e_o_que_foi_a_mao` |
| FR-14627 | Os Eventos gravados são os de sempre: nenhum campo novo |
| FR-14630 a FR-14637, SC-7955 | Entrega 1B, postergada |
| UX-4150 | `jornada::test_da_edicao_passada_a_nova[375]`; a tela não tem script próprio |
| UX-4154 | `interface/test_selo_do_cronograma.py`, sem alteração |
| SC-7950 | `tela::test_o_edital_de_2025_vai_para_2027_com_uma_data` |
| SC-7956 | Humano, pendente |
