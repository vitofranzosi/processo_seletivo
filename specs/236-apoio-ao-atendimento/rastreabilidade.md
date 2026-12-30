# Rastreabilidade: Apoio ao atendimento (236)

Caminhos relativos a `backend/tests/`. `acesso`, `procura`, `pessoa`, `convocada` e `codigo` são `integration/apoio/test_acesso_da_consulta.py`, `test_procura.py`, `test_pessoa.py`, `test_convocada.py` e `test_codigo_e_equipe.py`; `nav` é `navegador/test_jornada_do_apoio.py`.

| Requisito | Teste |
|---|---|
| FR-13800 | `acesso::test_o_papel_so_consulta_e_so_o_gestor_reenvia`, `acesso::test_nenhum_outro_papel_abre` |
| FR-13801 | `acesso::test_outra_unidade_responde_como_inexistente`, `pessoa::test_a_mensagem_de_inscricao_em_outra_unidade_nao_aparece`, `pessoa::test_o_codigo_pedido_noutra_unidade_nao_aparece`, `procura::test_duas_contas_com_o_mesmo_cpf_levam_uma_a_outra`, `procura::test_a_outra_conta_so_se_diz_a_unidade_que_tem_a_inscricao`, `procura::test_cpf_diferente_nao_liga_conta_nenhuma` |
| FR-13802 | `acesso::test_a_consulta_vai_a_trilha_uma_vez_sem_o_endereco`, `acesso::test_o_endereco_consultado_nao_vai_a_trilha` |
| FR-13803 | `acesso::test_abrir_as_paginas_nao_muda_nada` |
| FR-13810 | `procura::test_acha_por_nome_email_e_cpf`, `procura::test_acha_pelo_protocolo_inteiro_e_nao_por_parte`, `procura::test_o_codigo_de_referencia_e_reconhecido_e_o_nome_de_oito_letras_nao`, `procura::test_o_nome_se_acha_sem_acento_e_por_palavras` |
| FR-13811 | `procura::test_o_termo_nao_vai_ao_endereco_e_o_cpf_sai_mascarado`, `procura::test_mais_de_vinte_sao_vinte_e_o_aviso` |
| FR-13812 | `procura::test_o_termo_nao_vai_ao_endereco_e_o_cpf_sai_mascarado` |
| FR-13813 | `procura::test_o_endereco_que_nunca_entrou_aparece_com_a_hipotese`, `procura::test_o_dominio_provavel_e_so_o_que_difere_por_pouco`, `procura::test_a_pagina_do_endereco_diz_possivel_e_nao_certeza`, `procura::test_quem_so_foi_barrado_no_limite_da_rede_tambem_se_acha`, `procura::test_o_codigo_para_acrescentar_um_email_se_acha_pelo_endereco_novo`, `procura::test_a_caixa_e_a_resposta_dizem_a_causa_registrada`, `procura::test_quem_foi_barrado_no_limite_le_o_que_fazer` |
| FR-13814 | `procura::test_a_falha_geral_pede_quantidade_e_proporcao` |
| FR-13820 | `pessoa::test_o_resumo_nunca_deixa_a_convocacao_de_fora`, `pessoa::test_com_uma_inscricao_so_o_resumo_nao_repete_o_edital`, `pessoa::test_impedida_e_com_prazo_o_aviso_vem_primeiro_com_o_telefone` (a ordem); comparativo da auditoria |
| FR-13821 | `pessoa::test_a_recusa_depois_do_ultimo_uso_e_impedimento_provavel`, `pessoa::test_basta_um_email_bom_para_nao_haver_impedimento`, `pessoa::test_a_falha_do_servico_e_duvida_e_nao_impedimento`, `pessoa::test_a_recusa_do_remetente_ou_do_conteudo_e_problema_nosso` |
| FR-13822 | `pessoa::test_impedida_e_com_prazo_o_aviso_vem_primeiro_com_o_telefone`, `pessoa::test_impedida_sem_prazo_nao_expoe_o_telefone` |
| FR-13823 | `pessoa::test_nem_cpf_completo_nem_telefone_nem_nome_de_arquivo`; `pessoa::test_a_inscricao_sem_efeito_diz_o_que_o_portal_diz`; comparativo, perguntas 12 e 13 |
| FR-13824 | `convocada::test_com_resultado_o_requerimento_nao_nega_a_convocacao`, `pessoa::test_a_inscricao_sem_efeito_nao_recorre_mesmo_com_prazo_aberto`, `pessoa::test_o_edital_que_terminou_e_dito_no_resumo_e_na_resposta`, `convocada::test_quem_renunciou_depois_do_aceite_nao_aparece_com_a_vaga`, `convocada::test_a_renuncia_tornada_sem_efeito_devolve_o_aceite`, `convocada::test_com_resultado_registrado_nada_mais_espera_a_conferencia`, `convocada::test_o_recurso_aberto_diz_que_nao_e_do_resultado_da_convocacao`, `pessoa::test_o_rascunho_diz_ate_quando_e_o_que_falta`, `pessoa::test_a_enviada_pode_cancelar_e_nao_tem_o_que_recorrer`, `pessoa::test_convocada_diz_o_prazo_e_que_pode_renunciar`, `pessoa::test_os_documentos_da_convocacao_dizem_o_que_falta_e_o_motivo`, `pessoa::test_quem_renunciou_nao_e_mandado_atender`, `pessoa::test_edital_sem_data_de_termino_nao_inventa_prazo`, `pessoa::test_quem_atingiu_o_teto_nao_pode_enviar_outra`, `pessoa::test_o_requerimento_fechado_diz_a_causa_e_nao_so_prazo`, `convocada::test_com_documento_a_enviar_diz_o_proximo_passo_do_portal`, `convocada::test_quem_ja_entregou_tudo_aguarda_a_comissao`, `convocada::test_o_documento_devolvido_e_dito_no_resumo_e_na_resposta`, `convocada::test_depois_do_prazo_so_quem_entregou_tudo_aguarda`, `convocada::test_com_o_processo_encerrado_ninguem_e_mandado_atender` |
| FR-13825 | `pessoa::test_aceita_nunca_e_dita_entregue_e_codigo_usado_e_recebida`, `pessoa::test_o_motivo_da_recusa_e_dito_em_palavras`, `pessoa::test_a_confirmacao_que_caiu_no_meio_nao_e_dita_como_nao_enviada`, `pessoa::test_a_mensagem_do_codigo_pedido_noutra_unidade_tambem_nao` |
| FR-13826 | `pessoa::test_a_linha_reune_as_tres_fontes_na_ordem`, `pessoa::test_o_filtro_por_edital_deixa_so_os_dele`, `pessoa::test_vinte_por_vez_e_depois_todos` |
| FR-13827 | `pessoa::test_a_pagina_lembra_que_a_ausencia_nao_prova` |
| FR-13828 | `pessoa::test_motivo_sem_frase_aparece_com_o_codigo` |
| FR-13830, FR-13831 | `codigo::test_o_codigo_diz_quando_o_que_quem_e_a_situacao`, `codigo::test_com_as_inscricoes_suspensas_nao_se_manda_tentar`, `codigo::test_a_falha_de_outra_pagina_nao_e_a_mesma` |
| FR-13832 | `codigo::test_sem_edital_a_falha_aparece_sem_dizer_quem`, `codigo::test_o_codigo_de_outra_unidade_e_o_inexistente_respondem_igual` |
| FR-13840 | `codigo::test_a_pagina_diz_a_comissao_a_etapa_e_o_que_depende_dela` |
| FR-13841 | `codigo::test_o_que_depende_dela_e_o_que_minhas_atividades_mostra`, `codigo::test_o_edital_que_nao_pode_ser_lido_e_dito_e_nao_vira_nada` |
| FR-13842 | `codigo::test_o_nao_publicado_nao_se_nomeia_a_quem_nao_o_le` |
| FR-13850 | `pessoa::test_a_resposta_leva_so_fatos_e_nenhum_dado_a_mais`, `procura::test_a_caixa_e_a_resposta_dizem_a_causa_registrada`, `procura::test_o_codigo_errado_e_dito_na_resposta` |
| FR-13851 | `acesso::test_so_o_gestor_reenvia_a_confirmacao`, `pessoa::test_o_gestor_reenvia_ao_email_da_inscricao_e_fica_na_trilha`, `pessoa::test_sem_tentativa_anterior_o_reenvio_nao_manda_nada` |
| FR-13852 | Não há comando que a envie nem modelo que a guarde |
| FR-13860, FR-13861, FR-13862 | `integration/apoio/test_telas_que_ja_existiam.py` |
| SC-7200 | [Comparativo da auditoria](../../doc/auditoria-suporte-ao-usuario-2026-12-28/comparativo.md) |
| SC-7201, SC-7204 | `nav::test_do_email_ate_a_pessoa_em_dois_gestos` |
| SC-7202 | `pessoa::test_o_volume_de_registros_nao_multiplica_as_consultas` |
| SC-7203 | `pessoa::test_nem_cpf_completo_nem_telefone_nem_nome_de_arquivo` |
