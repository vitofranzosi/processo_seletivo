# Rastreabilidade: A conferência da convocação com uma decisão (215)

Caminhos relativos a `backend/tests/`. Abreviações:

- `tela` = `interface/test_conferencia_da_convocacao_215.py`
- `nav` = `navegador/test_jornada_da_conferencia_215.py`; `enter` = `navegador/test_enter_nao_convoca.py`
- `lugar` = `integration/convocacao/test_lugar_da_publicacao.py`
- `tempo` = `unit/convocacao/test_tempo_ate_o_prazo.py`; `fund` = `unit/convocacao/test_fundamento.py`
- `125` = `interface/test_conferencia_do_texto.py`; `140` = `interface/test_conferencia_ao_convocar.py`
- `152` = `interface/test_conferencia_da_chamada.py`; `159` = `interface/test_convocar_e_publicar_na_tela.py`

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-11900 | T011 | `tela::test_o_resumo_responde_e_ha_um_botao_que_convoca`, `140::test_a_conferencia_diz_quem_o_texto_o_prazo_e_quem_fica_de_fora`, `152::test_a_chamada_para_regularizar_passa_pela_mesma_conferencia` |
| FR-11901 | T005, T011 | `tela::test_o_resumo_responde_e_ha_um_botao_que_convoca` |
| FR-11902 | T005, T011 | `tela::test_o_resumo_responde_e_ha_um_botao_que_convoca` |
| FR-11903 | T005, T011 | `152::test_a_conferencia_diz_a_pessoa_a_especie_o_texto_e_o_prazo`, `152::test_a_chamada_para_regularizar_passa_pela_mesma_conferencia` |
| FR-11904 | T011 | `152::test_quem_passa_a_frente_e_dito_e_sem_a_marca_e_recusado`, `152::test_a_chamada_para_regularizar_passa_pela_mesma_conferencia`, `tela::test_o_prazo_curto_avisa_e_nao_impede` |
| FR-11905 | T011 | `140::test_a_conferencia_diz_quem_o_texto_o_prazo_e_quem_fica_de_fora` |
| FR-11906 | T011, T012 | `nav::test_um_botao_e_so_as_regras_do_lugar_marcado` |
| FR-11907 | T011 | `125::test_com_complemento_a_previa_vem_antes_e_nao_pratica_nada`, `140::test_a_mensagem_conferida_e_a_que_sai` |
| FR-11908 | T011 | `125::test_texto_editado_na_previa_volta_a_previa`, `tela::test_o_prazo_se_altera_na_pagina_e_o_invalido_volta_no_campo` |
| FR-11909 | T011 | `159::test_por_mensagem_a_conferencia_mostra_o_publico_e_a_confirmacao_publica` |
| FR-11910 | T010, T013 | `tela::test_sem_resposta_nada_vem_marcado_e_confirmar_sem_marcar_e_recusado` |
| FR-11911 | T010, T012 | `nav::test_um_botao_e_so_as_regras_do_lugar_marcado`, `tela::test_em_outro_lugar_tambem_se_reaproveita_e_nao_pede_autoridade` |
| FR-11912 | T001 | `lugar::test_vale_a_do_ato_mais_recente`, `lugar::test_a_chamada_externa_registrada_depois_nao_e_resposta`, `lugar::test_por_mensagem_nao_houve_pergunta` |
| FR-11913 | T010, T013 | `tela::test_a_segunda_convocacao_ja_traz_a_resposta`, `tela::test_alterar_prevalece_sobre_a_resposta_e_nao_perde_nada`, `nav::test_alterado_o_lugar_a_resposta_antiga_nao_volta` |
| FR-11914 | nenhuma | reservado para a entrega que puser o lugar no Edital; nada a provar aqui |
| FR-11915 | T001, T013 | `lugar::test_a_retificacao_faz_a_pergunta_voltar`, `tela::test_retificado_no_meio_a_conferencia_volta_e_pergunta` |
| FR-11916 | T013 | `tela::test_sem_resposta_nada_vem_marcado_e_confirmar_sem_marcar_e_recusado`, `tela::test_retificado_no_meio_a_conferencia_volta_e_pergunta`, `140::test_o_alcance_que_mudou_depois_da_conferencia_recusa_com_a_razao` |
| FR-11917 | T006 | `lugar::test_a_trilha_diz_de_qual_publicacao_o_item_veio` |
| FR-11918 | T010 | `tela::test_a_segunda_convocacao_ja_traz_a_resposta`, `159::test_a_recusa_fica_na_conferencia_com_o_preenchido_e_a_mesma_chave_conclui` |
| FR-11919 | T010, T011 | `tela::test_por_mensagem_nao_se_pergunta_o_lugar` |
| FR-11920 | T011 | `nav::test_um_botao_e_so_as_regras_do_lugar_marcado` |
| FR-11921 | T011 | `140::test_por_publicacao_a_conferencia_nao_promete_envio`, `152::test_por_publicacao_a_conferencia_nao_promete_envio` |
| FR-11922 | nenhuma | a `214` não está nesta branch; o grupo a que a orientação pertence existe |
| FR-11925 | T003, T011 | `tempo::test_o_tempo_e_a_regua_das_48_horas`, `tela::test_o_prazo_curto_avisa_e_nao_impede` |
| FR-11926 | T003, T013 | `tela::test_o_tempo_que_passa_nao_faz_a_conferencia_voltar` |
| FR-11930 | T011 | `140::test_a_conferencia_diz_quem_o_texto_o_prazo_e_quem_fica_de_fora` |
| FR-11931 | T011 | `tela::test_o_resumo_responde_e_ha_um_botao_que_convoca`, `nav::test_um_botao_e_so_as_regras_do_lugar_marcado` |
| FR-11932 | T011 | `140::test_cancelar_volta_a_tela_do_mesmo_recorte` |
| FR-11933 | T013 | `140::test_a_conferencia_nao_envia_nao_convoca_e_nao_grava_nada`, `140::test_a_confirmacao_repetida_nao_duplica_nada`, `140::test_quem_nao_pode_convocar_continua_recusado`, `enter::test_o_enter_no_item_do_edital_nao_convoca_e_o_botao_convoca` |
| FR-11934 | T013 | `tela::test_o_prazo_se_altera_na_pagina_e_o_invalido_volta_no_campo`, `tela::test_confirmar_com_o_prazo_mudado_volta_com_o_novo`, `nav::test_o_prazo_e_o_texto_se_atualizam_antes_de_escolher_quem_assina` |
| FR-11940 | T020 | `tela::test_depois_no_gps_diz_onde_ate_quando_e_leva_ao_aviso` |
| FR-11941 | T020 | `tela::test_depois_no_gps_diz_onde_ate_quando_e_leva_ao_aviso`, `tela::test_depois_fora_do_gps_leva_ao_registro` |
| FR-11942 | T021 | leitura da tela; sem teste próprio |
| FR-11950 | T004 | `fund::test_cada_especie_cita_o_edital_a_vaga_a_lista_e_a_apuracao` |
| FR-11951 | T004 | `tela::test_o_texto_antigo_nao_muda_e_a_correcao_usa_o_novo` |
| FR-11952 | T004 | `125::test_confirmada_a_previa_o_candidato_le_o_mesmo_texto` |
| FR-11960 | T030 | `tela::test_a_correcao_traz_a_resposta_e_tem_um_botao`, `tela::test_a_correcao_recusada_devolve_o_lugar_o_item_e_a_autoridade`, `tela::test_retificado_com_o_cartao_aberto_a_correcao_pergunta_sem_marca` |
| FR-11961 | T031 | `tela::test_a_pagina_de_publicacao_traz_o_item` |
| FR-11962 | T032 | usa o mesmo parcial de quem assina; os testes da `159` para as pendentes |
| SC-5700 | T016 | `nav::test_a_segunda_convocacao_sai_sem_digitar_nada_e_cabe_na_tela`, `nav::test_por_mensagem_ha_um_botao_e_cabe_na_tela` |
| SC-5701 | T016 | `nav::test_a_segunda_convocacao_sai_sem_digitar_nada_e_cabe_na_tela` |
| SC-5702 | T016 | `nav::test_um_botao_e_so_as_regras_do_lugar_marcado`, `nav::test_por_mensagem_ha_um_botao_e_cabe_na_tela` |
| SC-5703 | T016 | `nav::test_um_botao_e_so_as_regras_do_lugar_marcado` |
| SC-5704 | T003 | `tempo::test_o_tempo_e_a_regua_das_48_horas` |
| SC-5705 | T006 | `lugar::test_a_trilha_diz_de_qual_publicacao_o_item_veio` |
| SC-5706 | T004 | `tela::test_o_texto_antigo_nao_muda_e_a_correcao_usa_o_novo` |
| SC-5707 | T016 | `nav::test_a_segunda_convocacao_sai_sem_digitar_nada_e_cabe_na_tela`, e as alturas em `verificacao.md` |
| SC-5708 | T002, T014 | `tela::test_a_conferencia_custa_o_mesmo_com_mais_titulares_e_mais_convocacoes`, `lugar::test_a_leitura_nao_cresce_com_as_convocacoes` |
| SC-5709 | T044 | com pessoas, depois do merge |
| UX-3500, UX-3503, UX-3504 | T012 | as capturas, em `verificacao.md` |
| UX-3501 | T011 | `tela::test_a_pagina_nao_usa_as_palavras_de_quem_conduz` |
| UX-3502 | T011 | leitura da tela |
| UX-3505 | T016 | `nav::test_pelo_teclado_se_escolhe_e_a_recusa_fica_ligada_ao_campo`; sem script, todo caso de `tela` |
