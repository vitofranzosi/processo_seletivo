# Rastreabilidade: exportar e importar Editais entre instalações (255)

Caminhos relativos a `backend/tests/`. `comando` é `integration/editais/test_exportacao.py`; `modelos`, `integration/editais/test_exportacao_nos_modelos.py`; `certame`, `integration/editais/test_exportacao_certame.py`; `matricula`, `integration/editais/test_exportacao_ate_a_matricula.py`; `arquivo`, `unit/editais/test_arquivo_exportado.py`; `tela`, `interface/test_edital_exportado.py`; `jornada`, `navegador/test_jornada_do_edital_exportado.py`.

| Requisito | Teste |
|---|---|
| FR-15900, UX-4700 | `comando::test_so_o_publicado_e_o_encerrado_se_exportam`, `comando::test_o_encerrado_se_exporta`, `comando::test_quem_nao_elabora_e_quem_e_de_outra_unidade_nao_exportam`, `tela::test_a_pagina_do_edital_publicado_oferece_exportar_a_quem_elabora`, `tela::test_quem_nao_elabora_nao_ve_a_oferta_e_a_rota_nao_existe_para_ele`, `tela::test_o_edital_em_elaboracao_nao_tem_pagina_de_exportar` |
| FR-15901 | `comando::test_a_retificacao_em_vigor_vai_e_a_de_vigencia_futura_nao` |
| FR-15902, FR-15908 | `comando::test_o_arquivo_leva_a_versao_que_vigora_fiel_e_com_os_anexos`, `matricula::test_o_edital_encerrado_se_exporta_com_o_que_vigorava` |
| FR-15903, FR-15971, UX-4701 | `tela::test_a_tela_de_exportar_separa_o_que_contem_o_que_nao_se_aplica_e_o_que_nao_esta` |
| FR-15904 | `comando::test_o_manifesto_nao_leva_pessoa_nem_segredo`, `arquivo::test_so_as_chaves_da_lista_e_so_sim_ou_nao_sao_lidas_do_arquivo` |
| FR-15905 | `comando::test_o_que_existia_na_origem_viaja_so_como_noticia`, `tela::test_o_que_existia_depois_da_publicacao_vai_so_como_noticia` |
| FR-15906 | `comando::test_exportar_registra_quem_quando_e_o_resumo_sem_guardar_o_arquivo`, `tela::test_baixar_entrega_o_arquivo_e_registra_a_exportacao`, `tela::test_nenhum_arquivo_fica_guardado_na_instalacao` |
| FR-15907 | `comando::test_o_arquivo_leva_a_versao_que_vigora_fiel_e_com_os_anexos` |
| FR-15909 | `tela::test_o_edital_que_nao_cabe_no_arquivo_nao_se_exporta_e_a_tela_diz_o_limite` |
| FR-15910 | `arquivo::test_o_arquivo_ruim_e_recusado_com_o_motivo`, `arquivo::test_cada_limite_recusa_antes_de_interpretar`, `arquivo::test_o_conteudo_que_incha_ao_descomprimir_para_no_limite`, `arquivo::test_o_anexo_que_nao_e_pdf_e_recusado`, `arquivo::test_nenhum_byte_trocado_derruba_a_leitura`, `comando::test_o_zip_que_declara_menos_do_que_tem_e_recusado_pelo_que_foi_lido` |
| FR-15911 | `arquivo::test_a_versao_do_conteudo_e_conferida_antes_do_resumo`, `tela::test_o_arquivo_recusado_diz_por_que_e_nada_e_gravado` |
| FR-15912 | `modelos::test_o_arquivo_de_versao_anterior_entra_convertido` |
| FR-15913, UX-4704 | `tela::test_a_conferencia_diz_o_que_entra_e_nao_grava`, `tela::test_importar_grava_o_rascunho_e_a_composicao_diz_de_onde_ele_partiu` |
| FR-15914, SC-8903 | `comando::test_nenhuma_recusa_grava_nada`, `tela::test_o_arquivo_recusado_diz_por_que_e_nada_e_gravado`, `tela::test_o_arquivo_maior_que_o_limite_e_recusado_antes_de_ser_lido` |
| FR-15920, UX-4702 | `tela::test_a_porta_partir_de_um_arquivo_diz_os_dois_tipos`, `tela::test_o_arquivo_da_183_segue_pela_conferencia_dele`, `arquivo::test_o_zip_se_reconhece_pelo_comeco_e_nao_pelo_nome` |
| FR-15921 | `comando::test_o_rascunho_com_conteudo_nao_recebe_a_importacao`, `comando::test_quem_nao_elabora_no_destino_nao_importa`, `tela::test_quem_nao_elabora_no_destino_nao_chega_a_porta`, `tela::test_o_rascunho_que_ganhou_conteudo_depois_da_conferencia_e_conflito_explicado` |
| FR-15922, UX-4703 | `comando::test_a_conferencia_diz_tudo_e_nao_deixa_nada`, `tela::test_a_conferencia_diz_o_que_entra_e_nao_grava` |
| FR-15923, UX-4707 | `tela::test_o_arquivo_trocado_entre_conferir_e_importar_nao_e_gravado`, `tela::test_o_vinculo_de_outra_pessoa_nao_serve`, `tela::test_com_o_script_a_conferencia_vem_como_pedaco_da_pagina`, `jornada::test_do_edital_ensaiado_ao_rascunho_importado`, `jornada::test_trocar_o_arquivo_apaga_a_conferencia_e_o_recusado_se_explica` |
| FR-15924 | `comando::test_o_importado_tem_a_configuracao_da_origem_com_identidades_novas`, `comando::test_o_anexo_nasce_no_destino_como_arquivo_proprio_com_os_mesmos_bytes` |
| FR-15925 | `comando::test_a_repeticao_do_mesmo_pedido_termina_onde_o_primeiro_terminou`, `tela::test_o_segundo_clique_termina_onde_o_primeiro_terminou` |
| FR-15926 | `comando::test_a_importacao_nao_cria_edital_nem_submete_nem_publica`, `matricula::test_o_arquivo_do_certame_executado_nao_traz_ninguem` |
| FR-15927 | `comando::test_o_registro_da_importacao_e_a_memoria_dela` |
| FR-15928 | `tela::test_a_conferencia_diz_o_que_entra_e_nao_grava`, `tela::test_reprogramar_leva_a_tela_do_cronograma` |
| FR-15929 | `tela::test_a_importacao_de_outra_unidade_avisa_e_nao_muda_a_unidade`, `comando::test_o_importado_tem_a_configuracao_da_origem_com_identidades_novas` |
| FR-15940, FR-15941, FR-15942, UX-4705 | `comando::test_a_renuncia_ligada_na_origem_e_desligada_no_destino_pede_revisao`, `comando::test_o_que_nao_alcanca_o_edital_nao_aparece`, `arquivo::test_a_diferenca_que_mais_pesa_vem_primeiro_e_a_que_nao_alcanca_nao_vem`, `arquivo::test_instalacoes_iguais_nao_tem_diferenca_e_sem_declaracao_nao_ha_comparacao`, `tela::test_as_diferencas_entre_as_instalacoes_vem_em_tabela_com_o_nivel_em_palavras` |
| FR-15943 | `comando::test_a_renuncia_ligada_na_origem_e_desligada_no_destino_pede_revisao`, `tela::test_as_diferencas_entre_as_instalacoes_vem_em_tabela_com_o_nivel_em_palavras` |
| FR-15944 | `comando::test_sem_os_indicadores_a_comparacao_nao_se_faz` |
| FR-15945 | `comando::test_a_fonte_que_o_destino_nao_tem_pede_a_escolha_ao_importar`, `comando::test_a_fonte_que_a_instalacao_nao_oferece_nao_vale_como_escolha`, `arquivo::test_a_fonte_ausente_se_troca_em_todo_metodo_e_so_nela`, `tela::test_a_fonte_do_sorteio_que_nao_existe_aqui_e_escolhida_na_conferencia`, `jornada::test_a_escolha_da_fonte_do_sorteio_na_conferencia` |
| FR-15950, FR-15951, FR-15952, UX-4706 | `comando::test_o_que_existia_na_origem_viaja_so_como_noticia`, `arquivo::test_o_que_se_refaz_sai_na_ordem_em_que_o_certame_pede`, `tela::test_o_que_refazer_aparece_na_conferencia_na_composicao_e_no_edital_publicado`, `tela::test_o_edital_publicado_lembra_o_que_a_origem_tinha_e_nao_cobra` |
| FR-15960, FR-15961, FR-15963, UX-4709 | `comando::test_o_rascunho_recem_importado_esta_como_entrou`, `comando::test_a_data_e_o_desempate_mudados_aparecem_e_o_resto_fica`, `arquivo::test_o_retrato_conta_o_que_mudou_saiu_e_entrou`, `tela::test_a_revisao_diz_o_que_mudou_desde_a_importacao` |
| FR-15962 | `comando::test_o_registro_da_importacao_e_a_memoria_dela`, `arquivo::test_a_parte_que_o_retrato_nao_tem_nao_e_dita_preservada` |
| FR-15970 | `tela::test_importar_grava_o_rascunho_e_a_composicao_diz_de_onde_ele_partiu` |
| UX-4708 | `tela::test_a_tela_de_exportar_separa_o_que_contem_o_que_nao_se_aplica_e_o_que_nao_esta`, `tela::test_a_conferencia_diz_o_que_entra_e_nao_grava` |
| SC-8900 | `modelos::test_o_modelo_exportado_e_importado_e_o_mesmo_edital`, nos seis modelos do GPS |
| SC-8901 | `certame::test_o_importado_se_conduz_como_o_ensaiado`; `matricula::test_o_edital_importado_publica_o_requerimento_da_origem`, `matricula::test_a_convocada_do_edital_importado_recebe_o_requerimento`, `matricula::test_a_planilha_de_matricula_sai_do_edital_importado`, `matricula::test_o_recurso_se_interpoe_no_edital_importado` |
| SC-8902 | `tela::test_dez_anexos_e_mais_de_vinte_megabytes_passam_pela_tela` |
| SC-8904 | as suítes da `023`, `183`, `188`, `201` e `244`, sem alteração. Em teste existente só mudaram quatro registros que a regra de cada guardião manda acrescentar: o módulo novo em `test_gramatica_das_portas.py`, as duas rotas em `test_continuidade_dos_atos.py`, a tela de exportar em `test_folha_estatica.py` e o teto da convocação em `test_andamento_em_escala.py`, que sobe 1 (D-014) |
| SC-8905 | `modelos::test_o_documento_publicado_no_destino_tem_o_texto_da_origem`, nos seis modelos; pede o `pdftotext`, e pula sem ele |
| SC-8906 | humano, pendente |
| SC-8907 | `matricula::test_o_arquivo_do_certame_executado_nao_traz_ninguem`, `comando::test_o_manifesto_nao_leva_pessoa_nem_segredo` |
