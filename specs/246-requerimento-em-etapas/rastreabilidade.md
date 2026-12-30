# Rastreabilidade: O Requerimento de Matrícula em etapas (246)

Caminhos relativos a `backend/tests/`. `par` é `interface/test_requerimento_em_partes.py`; `jor`, `interface/test_requerimento_na_jornada.py`; `red`, `interface/test_portal_sem_redigitar.py`; `nav`, `navegador/test_jornada_do_requerimento_sem_perdas.py`; `req`, `navegador/test_jornada_do_requerimento.py`; `resp`, `navegador/test_jornada_do_responsavel.py`.

| Requisito | Teste |
|---|---|
| FR-14800 | `par::test_uma_parte_por_vez_ate_a_conferencia`, `resp::test_a_data_diz_se_a_parte_aparece` |
| FR-14801 | `par::test_uma_parte_por_vez_ate_a_conferencia` |
| FR-14802 | `par::test_retoma_na_primeira_parte_em_que_falta_algo`, `nav::test_voltar_e_atualizar_mostram_o_que_esta_salvo` |
| FR-14803 | `par::test_o_que_falta_fica_na_parte_e_o_resto_ja_esta_salvo`, `par::test_voltar_salva_e_nao_cobra` |
| FR-14804 | `par::test_corrigir_uma_parte_volta_a_conferencia`, `par::test_ficar_menor_ao_corrigir_abre_a_parte_do_responsavel`, `par::test_a_conferencia_antiga_nao_envia_o_que_ela_nao_mostrou` |
| FR-14805 | `par::test_retoma_na_primeira_parte_em_que_falta_algo`, `nav::test_sair_com_resposta_por_salvar_pede_confirmacao` |
| FR-14806 | `par::test_o_que_falta_fica_na_parte_e_o_resto_ja_esta_salvo`, `par::test_a_pagina_nova_nao_cobra_nada`, `par::test_o_valor_que_nao_se_le_volta_com_a_frase`, `nav::test_a_data_que_nao_existe_se_explica_no_campo`, `par::test_o_cep_pela_metade_volta_com_o_que_se_digitou`, `resp::test_quem_corrige_a_data_para_menos_de_dezesseis_nao_fica_preso`, `resp::test_a_recusa_do_envio_abre_a_parte_que_se_fechou` |
| FR-14807 | `par::test_a_marca_de_opcional_e_a_do_envio` |
| FR-14808 | `par::test_a_filiacao_fica_a_vista_e_os_documentos_recolhidos`, `nav::test_so_com_o_teclado` |
| FR-14809 | `nav::test_o_cep_traz_o_endereco_e_leva_ao_numero`, `req::test_trocar_o_cep_troca_o_endereco_que_veio_dele` |
| FR-14810 | `par::TestDuasJanelas`, `nav::TestDuasJanelas`, `nav::test_a_resposta_que_se_perdeu_nao_vira_conflito`, `nav::test_o_que_outra_janela_ja_enviou_nao_parece_falta_de_internet` |
| FR-14811 | `par::TestASessaoQueAcaba`, `nav::test_entra_de_novo_noutra_janela_e_nada_se_perde` |
| FR-14812 | `par::test_enviar_duas_vezes_e_um_envio_so`, `par::test_a_recusa_que_se_perdeu_nao_acusa_outra_janela`, `par::test_mandar_de_novo_a_mesma_atualizacao_nao_e_conflito`, `nav::test_o_envio_que_se_perdeu_e_um_envio_so`, `nav::test_o_toque_duplo_grava_uma_vez` |
| FR-14813 | `par::TestAAtualizacao`, `req::test_na_convocacao_guardar_enviar_cancelar_e_atualizar` |
| FR-14814 | `jor::test_enviar_volta_a_convocacao_que_diz_o_proximo_passo` |
| FR-14815 | `par::test_o_aceite_dado_continua_e_o_de_outra_versao_nao` |
| FR-14816 | `nav::TestAConexaoQueCai` |
| UX-4170 | `nav::test_as_linhas_fecham_na_margem_do_painel` |
| UX-4171 | `par::test_o_que_falta_fica_na_parte_e_o_resto_ja_esta_salvo` |
| UX-4172 | `jor::test_o_formulario_tem_etapa_contexto_volta_e_um_contador_so` |
| UX-4173 | `nav::test_so_com_o_teclado`; a auditoria, a 320 px |
| UX-4174 | `nav::test_as_linhas_fecham_na_margem_do_painel`, `par::test_cada_assunto_tem_nome` |
| UX-4175 | `par::test_o_municipio_do_cep_e_texto`, `req::test_trocar_o_cep_troca_o_endereco_que_veio_dele` |
| UX-4176 | `par::test_as_faixas_da_renda_ficam_a_vista`, `nav::test_so_com_o_teclado` |
| UX-4177 | `par::test_a_conferencia_se_le_como_a_pessoa_leria` |
| SC-8010 | `req`, `resp` e a auditoria |
| SC-8011 | `nav` |
| SC-8012 | `red::test_os_unicos_campos_sao_os_do_formulario_do_requerimento` e as suítes da `029`, da `031`, da `221` e da `242`, sem mudança |
| SC-8013 | Humana |
