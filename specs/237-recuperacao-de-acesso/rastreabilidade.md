# Rastreabilidade: Recuperação de acesso (237)

Caminhos relativos a `backend/tests/`. Abreviados: `atos` é `integration/identidade/test_recuperacao.py`; `entrada`, `acceptance/portal/test_recuperar_o_acesso.py`; `pagina`, `integration/apoio/test_recuperar.py`; `avisos`,
`integration/identidade/test_avisos_da_recuperacao.py`; `saiu`, `integration/identidade/test_email_que_saiu.py`; `sessoes`, `integration/portal/test_sessoes_encerradas.py`; `endereco`, `integration/identidade/test_endereco_vigente.py`;
`segundo`, `contract/portal/test_segundo_email.py`; `banco`, `integration/identidade/test_recuperacao_modelo.py`; `juntos`, `integration/identidade/test_recuperacao_concorrente.py`; `jornada`, `navegador/test_jornada_da_recuperacao.py`.

| Requisito | Teste |
|---|---|
| FR-13900 | `segundo::test_o_convite_a_quem_enviou_e_entra_por_um_so`, `segundo::test_quem_nao_enviou_nao_e_convidado` |
| FR-13901 | `segundo::test_a_tela_do_codigo_orienta_igual_com_e_sem_conta` |
| FR-13902 | `segundo::test_a_lista_vazia_pergunta_pelo_outro_email` |
| FR-13910 | `saiu` inteiro; `acceptance/portal/test_reencontrar_participacao.py` |
| FR-13911 | `sessoes` inteiro |
| FR-13912 | `endereco` inteiro; `unit/inscricoes/test_quem_le_o_email.py`; `pagina::test_o_reenvio_diz_para_onde_vai` |
| FR-13913 | `endereco::test_o_aviso_que_esperava_na_fila_vai_ao_principal`, `endereco::test_o_comprovante_nao_atribui_a_mensagem_ao_endereco_antigo` |
| FR-13920 | `atos::test_quem_pediu_nao_aprova_ainda_que_possa_aprovar`, `banco::test_quem_pediu_nao_aprova_nem_gravando_direto`, `authorization/test_papel_da_recuperacao.py` |
| FR-13921 | `atos::test_so_com_inscricao_enviada`, `atos::test_com_inscricao_noutra_unidade_nao_cabe_nem_na_aprovacao`, `pagina::test_a_conta_vazia_leva_a_outra_de_mesmo_cpf` |
| FR-13922 | `atos::test_o_que_falta_ou_nao_serve_e_dito_no_campo`, `pagina::test_a_recusa_aparece_na_pagina_com_o_que_foi_digitado` |
| FR-13923 | `atos::test_o_email_de_outra_conta_com_inscricao_e_recusado_sem_dizer_por_que`, `entrada::test_o_email_que_ganhou_inscricao_no_meio_nao_junta_as_contas` |
| FR-13924 | `banco::test_uma_em_aberto_por_conta_e_por_email`, `atos::test_a_vencida_nao_abre_e_nao_impede_outro_pedido` |
| FR-13925 | `pagina::test_a_jornada_das_duas_pessoas` |
| FR-13926 | `atos::test_encerrar_pede_motivo_e_fecha_a_porta`, `pagina::test_encerrar_pela_pagina_pede_motivo` |
| FR-13927 | `banco::test_a_aprovacao_vence_sozinha`, `entrada::test_o_convite_aberto_nao_sobrevive_a_aprovacao` |
| FR-13928 | `pagina::test_os_quatro_instantes_e_nenhuma_conta_de_prazo` |
| FR-13930 | `entrada::test_ana_volta_e_so_o_email_novo_abre_a_conta`, `entrada::test_cpf_errado_nao_entra_nem_gasta_a_aprovacao`, `entrada::test_recusar_o_convite_nao_gasta_a_aprovacao` |
| FR-13931 | `entrada::test_quem_ja_tinha_uma_conta_vazia_fica_com_uma_so`, `entrada::test_o_convite_largado_noutro_computador_nao_entra_depois`, `juntos` inteiro |
| FR-13932 | `entrada::test_ana_volta_e_so_o_email_novo_abre_a_conta` |
| FR-13940 | `avisos::test_o_pedido_avisa_todos_os_emails_da_conta`, `test_situacoes_de_mensagem.py` |
| FR-13941 | `avisos::test_a_efetivacao_avisa_os_que_sairam_pela_ultima_vez` |
| FR-13942 | `avisos::test_o_email_novo_vai_encoberto_e_sem_link_que_altere`, `avisos::test_a_falha_do_correio_nao_desfaz_o_ato` |
| FR-13943 | `avisos::test_nao_ha_rota_nem_ato_que_reverta`, `avisos::test_desfazer_e_outra_recuperacao` |
| FR-13950, FR-13951 | `avisos::test_cada_passo_vai_a_trilha_com_autor_e_motivo_e_sem_dado_pessoal` |
| SC-7300 | `jornada::test_ana_volta_e_envia_o_documento` |
| SC-7301 | `entrada::test_sem_pedido_ou_sem_aprovacao_ela_ganha_uma_conta_vazia`, `entrada::test_cpf_errado_nao_entra_nem_gasta_a_aprovacao`; o código é a porta de toda entrada |
| SC-7302 | `saiu` e `sessoes` inteiros |
| SC-7303 | `endereco` inteiro; o guardião `unit/inscricoes/test_quem_le_o_email.py` |
| SC-7304 | `entrada::test_ana_volta_e_so_o_email_novo_abre_a_conta` |
| SC-7305 | `avisos::test_cada_passo_vai_a_trilha_com_autor_e_motivo_e_sem_dado_pessoal` |
| SC-7306 | **Pendente**: humana, com duas pessoas da equipe |
