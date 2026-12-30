# Rastreabilidade: Nome social, da inscrição à matrícula (243)

Caminhos relativos a `backend/tests/`. `ato` é `integration/nome_social/test_o_ato.py`; `saiu`, `integration/nome_social/test_o_que_ja_saiu.py`; `ve`, `integration/nome_social/test_quem_ve_o_que.py`; `nav`, `navegador/test_jornada_do_nome_social.py`; `civil`, `unit/identidade/test_quem_le_o_nome_civil.py`.

| Requisito | Teste |
|---|---|
| FR-14500 | `nav::test_lia_informa_e_quem_confere_ve_os_dois`, `ato::test_o_que_a_tela_recusa` |
| FR-14501 | `ato::test_vale_na_hora_e_em_todas_as_inscricoes`, `ato::test_mudar_e_retirar_deixam_historico_e_a_trilha_nao_diz_o_nome`, `ato::test_a_inscricao_aberta_depois_ja_nasce_com_ele` |
| FR-14502 | `ve::test_nenhuma_tela_da_gestao_traz_o_civil_fora_das_declaradas`, `ato::test_gravar_em_nome_e_recusado` |
| FR-14503 | `nav::test_lia_informa_e_quem_confere_ve_os_dois`, `ve::test_quem_so_acompanha_nao_ve_o_civil_nos_documentos`, `ve::test_conferir_identidade_revela_o_civil_com_motivo`, `ve::test_o_portal_mostra_o_civil_so_a_propria_pessoa`, `ve::test_o_pacote_do_setor_traz_os_dois_na_relacao_e_o_social_nas_pastas` |
| FR-14504 | `saiu::test_a_lista_publicada_depois_traz_so_o_social`, `ve::test_o_pacote_do_setor_traz_os_dois_na_relacao_e_o_social_nas_pastas` |
| FR-14505 | `saiu::test_a_relacao_do_sorteio_continua_conferindo`, `saiu::test_a_pagina_da_agenda_continua_a_que_o_pdf_publicou`, `saiu::test_o_comprovante_e_o_do_dia_do_envio`, `ato::test_a_enviada_so_aceita_o_nome_da_conta`, `ato::test_o_historico_nao_se_reescreve` |
| FR-14506 | `integration/matriculas/test_lacunas.py::test_a_planilha_leva_o_civil_e_o_relatorio_diz_o_social` |
| FR-14507 | `ve::test_o_setor_acha_pelos_dois_nomes_e_a_comissao_so_pelo_social`, `ve::test_o_setor_acha_pelo_civil_quem_deixou_de_ser_apta` |
| EC-7 | `ato::test_a_aba_aberta_antes_nao_retira_o_nome_informado_noutra`, `ato::test_retirar_e_de_quem_ve_o_nome_na_tela` |
| FR-14508 | `ato::test_mudar_e_retirar_deixam_historico_e_a_trilha_nao_diz_o_nome` |
| FR-14509 | `ato::test_o_menor_diz_com_quem_pede_e_vale_na_hora`, `ato::test_o_menor_corrige_outro_dado_ou_retira_sem_o_responsavel`, `ato::test_do_adulto_nao_se_guarda_responsavel`, `nav::test_teo_tem_dezesseis_anos` |
| FR-14510 | `nav::test_lia_informa_e_quem_confere_ve_os_dois` |
| FR-14511 | `civil::test_so_os_declarados_leem_o_nome_civil` |
| SC-7900 | `ve::test_nenhuma_tela_da_gestao_traz_o_civil_fora_das_declaradas`, `ve::test_o_portal_mostra_o_civil_so_a_propria_pessoa` |
| SC-7901 | As suítes anteriores, com os documentos e as listas que já conferiam byte a byte |
| SC-7902 | `saiu::test_a_lista_de_inscritos_publicada_nao_muda`, `saiu::test_a_relacao_do_sorteio_continua_conferindo` |
| SC-7903 | `ve::test_nenhuma_tela_da_gestao_traz_o_civil_fora_das_declaradas`, `civil::test_quem_mostra_o_civil_na_gestao_passa_pela_porta_da_conferencia` |
