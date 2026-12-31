# Rastreabilidade: a retenção e a página "Dúvidas dos visitantes" (258)

Caminhos relativos a `backend/tests/`. `retencao` é `integration/duvidas/test_retencao_das_perguntas.py`; `pagina`, `portal/test_assistente_na_pagina.py`; `gestao`, `interface/test_duvidas_dos_visitantes.py`; `esclareceu`, `portal/test_esclareceu.py`; `nav`, `navegador/test_jornada_das_duvidas_dos_visitantes.py`.

| Requisito | Teste |
|---|---|
| FR-16200 | `retencao::test_so_a_pagina_publica_e_so_o_que_passou_do_corte`, `retencao::test_a_rotina_diaria_limpa_com_a_role_de_producao` |
| FR-16201 | `retencao::test_com_a_rotina_diaria_nada_passa_do_que_se_diz_ao_candidato` |
| FR-16202 | `duvidas/domain/retencao.py`; `retencao::test_com_a_rotina_diaria_nada_passa_do_que_se_diz_ao_candidato` |
| FR-16203 | `retencao::test_os_numeros_sao_os_mesmos_depois_de_limpar_e_de_limpar_de_novo`, `retencao::test_o_mes_e_o_da_zona_institucional_e_os_editais_nao_se_misturam` |
| FR-16204 | `retencao::test_a_parte_conta_uma_vez_por_resposta_e_so_o_que_e_do_edital` |
| FR-16205 | `retencao::test_a_limpeza_que_cai_no_meio_nao_muda_nada` |
| FR-16206 | `retencao::test_duas_limpezas_ao_mesmo_tempo_somam_uma_vez` |
| FR-16207 | `retencao::test_a_conversa_que_atravessa_o_corte_conta_uma_vez` |
| FR-16208 | `retencao::test_as_contagens_nao_levam_a_uma_pergunta` |
| FR-16209 | `pagina::test_a_conversa_termina_antes_de_as_perguntas_dela_sairem`, `pagina::test_o_envio_que_nao_grava_nao_mantem_viva_a_conversa_apagada`, `pagina::test_nova_conversa_comeca_a_contar_dali`, `pagina::test_marca_ilegivel_na_sessao_nao_quebra_o_envio` |
| FR-16210 | `retencao::test_quem_le_durante_a_limpeza_ve_os_mesmos_numeros` |
| FR-16211 | a situação do `RA-3` e do `RA-12` em `duvidas/domain/habilitacao.py`, que a página lista |
| FR-16212 | `gestao::test_quem_nao_gere_a_comissao_nao_le_nem_ve_o_link`, `gestao::test_o_gestor_e_a_presidencia_leem_e_o_membro_comum_nao`, `gestao::test_edital_de_outra_unidade_e_404_e_so_se_le` |
| FR-16213 | `gestao::test_so_a_pagina_publica_conta` |
| FR-16214 | `gestao::test_o_resumo_e_a_tabela_fecham_entre_si` |
| FR-16215 | `gestao::test_a_lista_traz_cada_pergunta_uma_vez_e_os_filtros_a_repartem`, `gestao::test_resposta_barrada_nao_mostra_o_texto_que_ninguem_leu` |
| FR-16216 | `gestao::test_a_lista_traz_cada_pergunta_uma_vez_e_os_filtros_a_repartem` |
| FR-16217 | `gestao::test_a_resposta_com_trecho_que_nao_esclareceu_abre_com_a_resposta_e_a_fonte`, `gestao::test_a_versao_anterior_se_diz_da_resposta_e_nao_da_falha` |
| FR-16218 | `gestao::test_pagina_de_vinte_em_vinte_e_o_filtro_continua` |
| FR-16219 | `gestao::test_o_resumo_e_a_tabela_fecham_entre_si` |
| FR-16220 | `retencao::test_a_parte_conta_uma_vez_por_resposta_e_so_o_que_e_do_edital` |
| FR-16221 | `gestao::test_a_pagina_diz_os_dois_periodos_e_nao_afirma_que_falta_no_edital` |
| FR-16222 | `gestao::test_com_as_perguntas_ja_fora_os_numeros_continuam_e_a_pagina_diz`, `gestao::test_os_outros_vazios_dizem_qual_e_a_razao`, `gestao::test_com_o_servico_fora_do_ar_a_pagina_nao_diz_que_achou_tudo` |
| FR-16223 | `gestao::test_edital_de_outra_unidade_e_404_e_so_se_le` |
| FR-16224 | `gestao::test_a_pagina_diz_os_dois_periodos_e_nao_afirma_que_falta_no_edital`, `gestao::test_todo_tipo_de_resposta_tem_nome_na_gestao` |
| FR-16225 | `gestao::test_a_lista_traz_cada_pergunta_uma_vez_e_os_filtros_a_repartem` |
| FR-16226 | `esclareceu::test_sem_informacao_o_assistente_fala_por_si_e_nao_pelo_edital` |
| FR-16227 | `esclareceu::test_o_painel_orienta_sobre_dados_pessoais_e_diz_o_prazo_da_retencao` |
| FR-16228 | `esclareceu::test_o_painel_orienta_sobre_dados_pessoais_e_diz_o_prazo_da_retencao` |
| FR-16229 | `esclareceu::test_o_prototipo_da_gestao_nao_diz_o_prazo_da_pagina_publica` |
| FR-16230 | `gestao::test_todas_traz_o_universo_inclusive_o_que_esclareceu_e_o_que_falhou`, `gestao::test_pergunta_vazia_ou_longa_demais_nao_quebra_a_lista` |
| FR-16231 | `gestao::test_resposta_barrada_nao_mostra_o_texto_que_ninguem_leu`, `gestao::test_todas_traz_o_universo_inclusive_o_que_esclareceu_e_o_que_falhou` |
| FR-16232 | `gestao::test_o_percentual_nao_arredonda_as_pontas`, `gestao::test_o_resumo_e_a_tabela_fecham_entre_si` |
| SC-9200 | `retencao::test_os_numeros_sao_os_mesmos_depois_de_limpar_e_de_limpar_de_novo`, `retencao::test_duas_limpezas_ao_mesmo_tempo_somam_uma_vez` |
| SC-9201 | `retencao::test_a_limpeza_que_cai_no_meio_nao_muda_nada` |
| SC-9202 | `retencao::test_as_contagens_nao_levam_a_uma_pergunta` |
| SC-9203 | `nav::test_do_edital_a_resposta_que_nao_esclareceu`; com pessoas, falta testar |
| SC-9204 | `gestao::test_quem_nao_gere_a_comissao_nao_le_nem_ve_o_link`, `gestao::test_o_gestor_e_a_presidencia_leem_e_o_membro_comum_nao`, `gestao::test_edital_de_outra_unidade_e_404_e_so_se_le` |
| SC-9205 | `gestao::test_as_consultas_nao_crescem_com_as_perguntas` |
| SC-9206 | `nav::test_do_edital_a_resposta_que_nao_esclareceu` |
| UX-4900 | `nav::test_do_edital_a_resposta_que_nao_esclareceu` |
| UX-4901 | `nav::test_do_edital_a_resposta_que_nao_esclareceu` |
| UX-4902 | `gestao::test_a_resposta_com_trecho_que_nao_esclareceu_abre_com_a_resposta_e_a_fonte` |
| UX-4903 | `gestao::test_a_lista_traz_cada_pergunta_uma_vez_e_os_filtros_a_repartem` |
| UX-4904 | `gestao::test_o_resumo_e_a_tabela_fecham_entre_si` |
| UX-4905 | o bloco "O que estes números não dizem", na captura 1 |
| UX-4906 | a página não carrega script próprio |
