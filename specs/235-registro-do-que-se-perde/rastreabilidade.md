# Rastreabilidade: O registro do que hoje se perde (235)

Caminhos relativos a `backend/tests/`. `tent`, `envios`, `prazos`, `erro` e `trilha` são `integration/apoio/test_tentativas.py`, `test_envios.py`, `test_prazos.py`, `test_erro_interno.py` e `test_trilha.py`.

| Requisito | Teste |
|---|---|
| FR-13700 | `tent` inteiro; o requerimento e o documento da convocação usam a mesma porta, pelas views |
| FR-13701 | `tent::test_o_envio_sem_documento_fica_registrado_com_o_que_faltava`, `tent::test_o_instante_e_o_da_chegada_e_nao_o_da_recusa` |
| FR-13702 | `tent::test_o_envio_sem_documento_fica_registrado_com_o_que_faltava`, `tent::test_o_arquivo_recusado_diz_requisito_e_tamanho_e_nunca_o_nome` |
| FR-13703 | `tent::test_o_arquivo_recusado_diz_requisito_e_tamanho_e_nunca_o_nome`, `tent::test_o_recurso_recusado_nao_guarda_o_texto` |
| FR-13704 | `tent::test_a_falha_ao_gravar_nao_muda_a_resposta` |
| FR-13705 | `tent::test_a_falha_ao_gravar_nao_muda_a_resposta`; as suítes do portal, sem mudança |
| FR-13706 | `tent::test_a_inscricao_alheia_nao_escreve_nada`, `tent::test_ha_um_teto_por_pessoa_em_cada_dia`, `tent::test_a_pagina_que_quebra_muito_nao_cala_as_outras`, `tent::test_o_robo_que_troca_de_endereco_nao_enche_a_tabela` |
| FR-13710 | `prazos::test_o_pedido_de_ontem_continua_la_sem_o_que_confere_o_codigo` |
| FR-13711 | `prazos::test_o_pedido_de_ontem_continua_la_sem_o_que_confere_o_codigo`, `prazos::test_o_pedido_vivo_nao_perde_nada` |
| FR-13712 | `prazos::test_guardar_pedidos_antigos_nao_mexe_no_limite`, `prazos::test_o_pedido_barrado_fica_registrado_e_nao_conta_para_o_limite`; `identidade/test_limpeza.py` |
| FR-13713 | `prazos::test_o_pedido_de_ontem_continua_la_sem_o_que_confere_o_codigo` (o uso fica no pedido) |
| FR-13720 | `erro::test_a_falha_no_envio_mostra_o_codigo_e_registra_o_ato`, `erro::test_sem_conexao_em_uso_a_pagina_sai_e_nao_se_abre_outra`, `erro::test_na_gestao_o_registro_nao_diz_pessoa` |
| FR-13721 | `erro::test_o_codigo_se_acha_como_a_pessoa_o_copiou` |
| FR-13722 | `erro::test_toda_linha_da_requisicao_leva_a_correlacao`, `erro::test_a_falha_no_envio_mostra_o_codigo_e_registra_o_ato` |
| FR-13723 | `erro::test_uma_pagina_qualquer_que_falha_diz_qual_era`, `erro::test_sem_conexao_em_uso_a_pagina_sai_e_nao_se_abre_outra` |
| FR-13724 | `erro::test_a_falha_no_envio_mostra_o_codigo_e_registra_o_ato` |
| FR-13725 | `erro::test_a_falha_no_envio_mostra_o_codigo_e_registra_o_ato` |
| FR-13730 | `envios::test_sao_as_sete_mensagens_do_vocabulario`, `envios::test_o_codigo_de_quem_acompanha_nao_e_mensagem_a_candidato` |
| FR-13731 | `envios::test_aceita_recusada_e_fora_do_ar`, `envios::test_a_confirmacao_do_envio_pelo_portal_diz_de_qual_inscricao` |
| FR-13732 | `envios::test_aceita_recusada_e_fora_do_ar`, `envios::test_o_processo_que_cai_no_meio_deixa_indeterminado` |
| FR-13733 | `envios::test_o_registro_nao_guarda_assunto_corpo_nem_codigo` |
| FR-13734 | `integration/avisos/test_despacho.py::test_a_tentativa_guarda_o_identificador_da_mensagem` |
| FR-13735 | as suítes da `019`, da `181` e da `222`, sem mudança |
| FR-13736 | `envios::test_aceita_recusada_e_fora_do_ar`; `test_situacoes_de_mensagem.py` |
| FR-13740 | `prazos::test_os_dois_prazos_e_quem_cai_em_cada_um`, `prazos::test_tentativas_e_envios_vencem_pelos_mesmos_prazos`, `prazos::test_o_prazo_e_configuravel`, `prazos::test_o_ambiente_nao_desliga_o_descarte` |
| FR-13741 | `integration/diagnostico/test_rotinas_e_limpeza.py::test_a_limpeza_roda_as_sete_partes_e_registra` |
| FR-13742 | `prazos::test_tentativas_e_envios_vencem_pelos_mesmos_prazos`; `test_apoio_nao_decide.py` |
| FR-13750 | `trilha::test_trocar_o_principal_e_auditado_e_so_quando_troca`, `trilha::test_reconciliar_e_retomar_ficam_na_conta_que_permanece` |
| FR-13751 | `trilha::test_corrigir_o_cadastro_diz_os_campos_e_nunca_os_valores` |
| FR-13752 | `trilha::test_o_documento_substituido_se_distingue_do_que_ficou` |
| FR-13760 | a §20.3 do manual de implantação |
| SC-7100 | o roteiro da auditoria refeito, no comparativo da `236` |
| SC-7101 | `prazos::test_o_pedido_de_ontem_continua_la_sem_o_que_confere_o_codigo` |
| SC-7102 | `erro::test_a_falha_no_envio_mostra_o_codigo_e_registra_o_ato`, `erro::test_sem_conexao_em_uso_a_pagina_sai_e_nao_se_abre_outra` |
| SC-7103 | `envios::test_aceita_recusada_e_fora_do_ar` |
| SC-7104 | `tent`, `envios` e `trilha`, nos testes de minimização |
| SC-7105 | `prazos::test_tentativas_e_envios_vencem_pelos_mesmos_prazos` |
| EC-1 | `tent::test_a_inscricao_alheia_nao_escreve_nada` |
| EC-2 | `tent::test_ha_um_teto_por_pessoa_em_cada_dia` |
| EC-3 | `tent::test_o_segundo_clique_de_enviar_nao_inventa_recusa` |
| EC-4 | dito no manual, e na tela da `236` |
| EC-5 | `envios::test_o_processo_que_cai_no_meio_deixa_indeterminado` |
| EC-6 | `prazos::test_os_dois_prazos_e_quem_cai_em_cada_um` |
| EC-7 | `trilha::test_reconciliar_e_retomar_ficam_na_conta_que_permanece` |
| EC-8 | decorre da FR-13740: o prazo não consulta recurso |
