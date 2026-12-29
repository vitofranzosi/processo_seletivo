# Rastreabilidade: O Requerimento de Matrícula alinhado à norma (242)

Caminhos relativos a `backend/tests/`. `norma` é `integration/requerimentos/test_alinhado_a_norma.py`; `resp`, `integration/convocacao/test_assinatura_do_responsavel.py`; `elab`, `interface/test_assinatura_na_elaboracao.py`; `nav`, `navegador/test_jornada_do_responsavel.py`; `req`, `navegador/test_jornada_do_requerimento.py`; `pdf`,
`unit/requerimentos/test_documento.py`; `col`, `unit/matriculas/test_colunas.py`.

| Requisito | Teste |
|---|---|
| FR-14420 | `norma::test_cada_nacionalidade_envia_sem_rg_e_sem_declarar_nada_falso` |
| FR-14421 | `norma::test_cada_nacionalidade_envia_sem_rg_e_sem_declarar_nada_falso`, `req::test_a_nacionalidade_diz_o_que_se_pergunta` |
| FR-14422 | `norma::test_o_que_cabe_e_falta_continua_impedindo`, `integration/requerimentos/test_validacao.py` |
| FR-14423 | `col::test_a_brasileira_nascida_no_exterior_sai_como_br`, `col::test_o_estrangeiro_sai_nomeado_com_o_pais` |
| FR-14430 | `interface/test_dossie_requerimento.py::TestComAPermissao::test_o_rotulo_da_renda_diz_que_ela_e_por_pessoa` |
| FR-14431 | `test_dado_sensivel_do_requerimento.py`; nenhum campo pede valor nem número de pessoas |
| FR-14432 | `norma::test_a_soma_da_familia_nao_se_copia_e_continua_legivel`, `pdf::test_a_renda_declarada_como_soma_e_nomeada_como_soma` |
| FR-14433 | `col::test_renda_traz_a_faixa_por_pessoa`, `integration/matriculas/test_lacunas.py::test_o_aviso_da_renda_so_vem_com_quem_declarou_a_soma` |
| FR-14440 | `norma::test_cada_nacionalidade_envia_sem_rg_e_sem_declarar_nada_falso` |
| FR-14441 | `norma::test_o_rg_pela_metade_e_aceito`, `pdf::test_sem_rg_o_documento_diz_nao_informado` |
| FR-14450 | `resp::test_o_menor_nao_envia_sem_responsavel_em_qualquer_edital`, `resp::test_trocar_a_data_no_requerimento_nao_dispensa_o_responsavel`, `nav::test_a_data_diz_se_a_parte_aparece` |
| FR-14451 | `resp::test_do_maior_nada_se_grava`, `resp::test_o_cpf_do_responsavel_e_conferido_e_nao_e_o_da_propria_pessoa` |
| FR-14452 | `nav::test_pelo_gps_a_mae_assina_e_a_comissao_confere`; há campos para uma pessoa só |
| FR-14453 | `pdf::test_o_do_menor_traz_o_responsavel_e_o_campo_de_assinatura` |
| FR-14454 | `nav::test_pelo_gps_a_mae_assina_e_a_comissao_confere`, `pdf::test_o_do_menor_traz_o_responsavel_e_o_campo_de_assinatura` |
| FR-14456 | `elab::test_o_nome_e_o_texto_nao_fazem_a_exigencia`, `resp::test_onde_o_edital_dispensa_o_menor_segue_como_o_adulto` |
| FR-14457 | `elab::test_gravar_a_etapa_nao_apaga_a_exigencia_nem_pergunta_por_ela`, `integration/editais/test_assinatura_pelo_modelo.py` |
| FR-14458 | `elab::test_a_publicacao_recusa_o_que_o_gps_nao_teria_como_cobrar`, `elab::test_a_conferencia_da_publicacao_traz_o_impeditivo` |
| FR-14459 | `elab::test_o_nome_e_o_texto_nao_fazem_a_exigencia`, `resp::test_onde_o_edital_dispensa_o_menor_segue_como_o_adulto` |
| FR-14460 | `resp::test_o_maior_no_mesmo_edital_nao_encontra_nada_disto`, `resp::test_o_menor_assina_envia_a_comissao_confere_e_so_entao_aceita` |
| FR-14461 | `resp::test_o_menor_assina_envia_a_comissao_confere_e_so_entao_aceita`, `resp::test_a_assinatura_recusada_volta_com_o_motivo_e_se_corrige` |
| FR-14462 | `resp::test_fora_do_portal_a_assinatura_se_registra_e_segura_o_aceite`, `resp::test_a_trilha_diz_quem_registrou_e_nada_do_responsavel`, `resp::test_a_pessoa_le_onde_a_assinatura_se_entrega`, `resp::test_por_outro_canal_so_a_assinatura_nao_e_ter_atendido_a_tudo`, `nav::test_no_balcao_a_assinatura_se_registra_a_parte` |
| FR-14463 | `resp::test_fora_do_portal_a_assinatura_se_registra_e_segura_o_aceite`, `resp::test_vencido_o_prazo_a_pessoa_respondeu_e_nada_e_condicional` |
| FR-14464 | `resp::test_atualizar_o_requerimento_pede_outra_assinatura`, `resp::test_a_chamada_seguinte_so_aproveita_a_assinatura_que_ainda_vale`, `resp::test_o_registro_do_balcao_vale_para_o_envio_que_a_tela_mostrou`, `resp::test_conferir_o_arquivo_de_antes_da_atualizacao_explica_a_recusa` |
| FR-14465 | `nav::test_pelo_gps_a_mae_assina_e_a_comissao_confere` |
| FR-14466 | `resp::test_o_setor_recebe_o_assinado_do_menor_e_le_nao_se_aplica_no_maior` |
| FR-14470 | `resp::test_antes_dos_dezesseis_nao_se_declara_emancipacao`, `nav::test_a_data_diz_se_a_parte_aparece` |
| FR-14471 | `resp::test_a_declaracao_de_emancipacao_nao_libera_sozinha`, `resp::test_a_prova_recusada_admite_voltar_ao_responsavel` |
| FR-14472 | `nav::test_a_emancipada_apresenta_a_prova` |
| FR-14473 | O dossiê diz "Declarada pelo estudante; a declaração não é prova" (`requerimentos/domain/rotulos.py`) |
| FR-14480 | `nav::test_pelo_gps_a_mae_assina_e_a_comissao_confere` |
| FR-14481 | A condição publicada, como nos demais documentos (`131`) |
| FR-14482 | `nav::test_no_balcao_a_assinatura_se_registra_a_parte` |
| SC-7802 | `norma::test_cada_nacionalidade_envia_sem_rg_e_sem_declarar_nada_falso` |
| SC-7803 | `col::test_renda_traz_a_faixa_por_pessoa` |
| SC-7804 | `norma::test_sao_treze_os_obrigatorios_de_quem_nasceu_no_brasil` |
| SC-7805 | `resp`, nas três formas de atender |
| SC-7806 | `resp::test_onde_o_edital_dispensa_o_menor_segue_como_o_adulto` |
| SC-7807 | `integration/editais/test_assinatura_pelo_modelo.py` |
| SC-7808 | Humana, por fazer |
