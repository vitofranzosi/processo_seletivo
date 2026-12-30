# Rastreabilidade: Confirmar vagas em lote (251)

Caminhos relativos a `backend/tests/`. `comando` é `integration/convocacao/test_confirmar_vagas.py`; `tela`, `interface/test_confirmar_vagas.py`; `regra`, `unit/convocacao/test_atendimento.py`; `quadro`, `unit/interface/test_quadro_da_convocacao.py`; `nav`, `navegador/test_jornada_de_confirmar_vagas.py`; `custo`, `performance/test_confirmar_vagas.py`.

| Requisito | Teste |
|---|---|
| FR-15500 | `comando::test_as_cinco_do_relato_num_ato_so` |
| FR-15501 | `comando::test_a_matriz_no_prazo_e_depois_dele`, `regra::test_quem_nao_foi_comunicado_renunciou_ou_tem_desfecho_nao_esta_pronto`, `comando::test_a_entrega_pessoal_registrada_entra_e_o_fundamento_a_diz` |
| FR-15502 | `regra::test_a_pronta_que_o_lote_do_aceite_nao_alcanca_se_decide_uma_a_uma`, `comando::test_o_que_o_recorte_impede_deixa_todas_de_fora_e_a_razao_aparece`, `comando::test_quem_ja_tem_aceite_por_outra_lista_fica_de_fora` |
| FR-15503 | `regra::test_o_grupo_das_prontas_e_o_alcance_sao_as_mesmas_pessoas`, `tela::test_a_atividade_o_indice_e_o_quadro_contam_as_mesmas`, `quadro::test_a_pronta_fora_do_lote_diz_por_que_se_decide_uma_a_uma` |
| FR-15504 | `comando::test_quem_nao_conduz_nao_confirma`, `tela::test_quem_so_le_ve_o_grupo_e_nao_o_ato` |
| FR-15510 | `tela::test_as_cinco_do_relato_do_quadro_ao_portal`, `tela::test_com_prazos_misturados_so_os_encerrados_entram_sem_a_opcao` |
| FR-15511 | `comando::test_quem_foi_retirada_continua_como_estava`, `nav::test_a_contagem_acompanha_a_escolha_e_o_teclado_basta` |
| FR-15512 | `tela::test_com_prazos_misturados_so_os_encerrados_entram_sem_a_opcao`, `nav::test_do_quadro_a_confirmacao_em_tres_cliques` |
| FR-15513 | `tela::test_os_nao_aplicaveis_vem_com_a_condicao_e_o_motivo`, `comando::test_o_fundamento_diz_o_nao_aplicavel_e_exige_a_ciencia_tambem_no_prazo` |
| FR-15514 | `javascript/confirmar-vagas.test.js`, `nav::test_sem_script_o_ato_e_o_mesmo` |
| FR-15515 | `tela::test_a_recusa_volta_com_a_escolha_e_quem_chegou_sem_marca`, `comando::test_quem_fica_pronto_depois_nao_entra_nem_atrapalha` |
| FR-15520 | `comando::test_o_que_mudou_recusa_tudo_e_diz_de_quem` |
| FR-15521 | `comando::test_o_fundamento_diz_o_nao_aplicavel_e_exige_a_ciencia_tambem_no_prazo`, `comando::test_a_escolha_vazia_e_recusada` |
| FR-15522 | `comando::test_a_falha_de_uma_nao_grava_ninguem_e_diz_quem`, `comando::test_as_cinco_do_relato_num_ato_so` |
| FR-15523 | `comando::test_as_cinco_do_relato_num_ato_so` |
| FR-15524 | `comando::test_repetir_devolve_o_mesmo_e_outra_chave_e_recusada`, `tela::test_o_duplo_clique_confirma_uma_vez` |
| FR-15525 | `comando::test_as_cinco_do_relato_num_ato_so`, `tela::test_o_complemento_digitado_e_mostrado_antes_de_valer` |
| FR-15526 | `comando::test_o_aviso_sai_so_quando_pedido_e_um_por_pessoa` |
| FR-15530 | `quadro::test_as_prontas_tem_grupo_proprio_sem_matriz_nem_filtro` |
| FR-15531 | `quadro::test_os_grupos_somam_todas_e_o_primeiro_com_gente_vem_aberto` |
| FR-15532 | `quadro::test_o_requerimento_anexado_e_o_formulario_nao_se_confundem` |
| UX-4400 | `tela::test_as_cinco_do_relato_do_quadro_ao_portal`, `nav::test_do_quadro_a_confirmacao_em_tres_cliques` |
| UX-4401 | `quadro::test_as_prontas_tem_grupo_proprio_sem_matriz_nem_filtro` |
| SC-8500 | `nav::test_do_quadro_a_confirmacao_em_tres_cliques` |
| SC-8501 | `custo::test_o_tempo_com_o_aviso_pedido`, sob demanda: 7,9 s em 30/12/2026 |
| SC-8502 | `comando::test_o_aceite_do_lote_e_o_individual` |
| SC-8503 | `comando::test_a_matriz_no_prazo_e_depois_dele` |
