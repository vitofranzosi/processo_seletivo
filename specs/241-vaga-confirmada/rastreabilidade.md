# Rastreabilidade: A vaga confirmada diz o que é e o que vem depois (241)

Caminhos relativos a `backend/tests/`. `unidade` é `unit/portal/test_atendimento.py`; `tela`, `interface/test_portal_atendimento.py`; `situacao`, `unit/portal/test_situacao_da_inscricao.py`; `texto`, `interface/test_depois_da_vaga.py`.

| Requisito | Teste |
|---|---|
| FR-14300 | `unidade::test_a_vaga_confirmada_diz_a_noticia_e_a_quem_perguntar`, `situacao::test_desfecho_aceite_e_vaga_confirmada`, `interface/test_portal_caminho_da_convocacao.py` |
| FR-14301 | `interface/test_carta_da_convocacao.py::test_a_vaga_confirmada_tem_painel_com_a_noticia`, `unit/portal/test_frases_do_desfecho.py`, `tela::test_externo_aceito_diz_o_que_vem_depois` |
| FR-14302 | `unidade::test_o_trecho_da_matricula_ou_o_caminho_do_edital`, `unidade::test_o_acesso_ao_curso_vem_primeiro`, `unidade::test_sem_a_da_matricula_vem_a_da_convocacao` |
| FR-14303 | `tela::test_externo_aceito_diz_o_que_vem_depois` |
| FR-14304 | `unidade::test_o_trecho_da_matricula_ou_o_caminho_do_edital`, `unidade::test_a_vaga_confirmada_diz_a_noticia_e_a_quem_perguntar`, `tela::test_externo_aceito_diz_o_que_vem_depois` |
| FR-14305 | `tela::test_a_vaga_confirmada_mostra_so_as_datas_por_vir`, `tela::test_com_o_edital_encerrado_nenhuma_data_se_anuncia`, `tela::test_antes_do_resultado_nenhuma_data_disputa_com_a_da_convocacao` |
| FR-14306 | `situacao::test_desfecho_aceite_e_vaga_confirmada`, `situacao::test_linha_1_decidida_leva_ao_que_foi_enviado` |
| FR-14307 | `unidade::test_a_situacao_e_sua_parte` |
| FR-14308 | Revisão das frases; nenhuma cita quem procura a pessoa, data nem setor |
| FR-14309 | `texto::test_quem_ja_tinha_a_vaga_confirmada_le_o_texto`, `texto::test_quem_nao_gere_a_comissao_nao_escreve`, `texto::test_o_comando_recusa_o_perfil_de_fora_e_o_edital_cancelado`, `texto::test_encerrado_o_processo_o_texto_fica_e_nao_muda` |
| FR-14310 | `texto::test_atualizar_grava_outro_e_apagar_retira`, `texto::test_o_que_nao_muda_nada_ou_passa_do_limite_e_recusado`, `texto::test_quem_escreve_sobre_texto_que_mudou_e_avisado`, `texto::test_o_conflito_mostra_o_que_a_outra_pessoa_publicou`, `texto::test_em_todos_nao_substitui_o_que_mudou_noutro_perfil`, `unit/convocacao/test_append_only.py` |
| FR-14311 | `texto::test_vale_em_todos_os_perfis_e_a_tela_diz_quantos_substitui` |
| FR-14312 | `texto::test_quem_ja_tinha_a_vaga_confirmada_le_o_texto`, `texto::test_cancelado_o_edital_o_texto_nao_aparece` |
| FR-14313 | `texto::test_so_quem_teve_a_vaga_confirmada_le`, `texto::test_ninguem_recebe_email` |
| FR-14314 | `texto::test_a_tela_mostra_o_que_o_edital_ja_diz` |
| FR-14315 | `texto::test_a_convocacao_da_gestao_diz_se_ha_texto_e_leva_a_ele`, `texto::test_encerrado_o_processo_nada_se_oferece_escrever` |
| SC-7700 | `unidade::test_os_modelos_do_sistema_tem_trecho_a_mostrar` |
| SC-7701 | `unidade::test_os_outros_resultados_ficam_como_eram` |
| SC-7703 | `texto::test_quem_ja_tinha_a_vaga_confirmada_le_o_texto`, `navegador/test_jornada_depois_da_vaga.py` |
| SC-7702 | Pendente: pede cinco pessoas |
