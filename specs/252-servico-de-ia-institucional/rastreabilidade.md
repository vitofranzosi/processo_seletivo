# Rastreabilidade: O serviço de IA institucional (252)

Caminhos relativos a `backend/tests/`. `transporte`, `destino`, `litellm` e `contagem` são de `unit/ia/`; `configuracao`, `conferencia` e `servico`, de `integration/ia/`; `tela` é `interface/test_servico_de_ia.py`; `nav`, `navegador/test_jornada_do_servico_de_ia.py`.

| Requisito | Teste |
|---|---|
| FR-15600 | `unit/ia/test_fronteira.py` |
| FR-15601 | `servico::test_sem_configuracao_vale_o_ambiente_e_com_ela_a_da_interface` |
| FR-15602 | `test_configuracao_producao.py` |
| FR-15603 | `transporte::test_nenhum_adaptador_segue_redirecionamento`, `transporte::test_a_listagem_tambem_nao_segue` |
| FR-15604 | `destino::test_o_resto_e_recusado`, `destino::test_a_implantacao_autoriza_um_nome_so_com_https` |
| FR-15605 | `destino::test_http_so_por_extenso_e_nunca_em_producao` |
| FR-15606 | `transporte::test_a_rede_que_falha_vira_codigo` |
| FR-15607 | `litellm::test_o_pedido_leva_as_tres_recusas_e_os_parametros` |
| FR-15608 | `litellm::test_quem_respondeu_vem_dos_cabecalhos_e_nao_do_modelo` |
| FR-15609 | `transporte::test_cada_recusa_tem_o_seu_codigo_e_nao_repete_o_servico` |
| FR-15610 | `transporte::test_cada_recusa_tem_o_seu_codigo_e_nao_repete_o_servico` |
| FR-15611 | `configuracao::test_o_percurso_grava_a_configuracao_a_trilha_e_nenhuma_chave_em_claro` |
| FR-15612 | `configuracao::test_o_arquivo_nasce_so_do_dono_e_nunca_e_sobrescrito`, `configuracao::test_a_chave_de_cifra_se_troca_por_uma_linha_a_mais` |
| FR-15613 | `servico::test_a_chave_ilegivel_nao_derruba_a_pergunta` |
| FR-15614 | `configuracao::test_a_chave_presa_a_um_endereco_nao_abre_para_outro` |
| FR-15615 | `tela::test_a_chave_nao_aparece_em_pagina_nenhuma`, `tela::test_cada_recusa_diz_o_que_fazer_e_a_chave_nao_volta`, `servico::test_a_chave_nao_aparece_no_log_nem_na_troca`, `tela::test_a_pagina_de_erro_da_depuracao_nao_mostra_a_chave` |
| FR-15616 | `configuracao::test_a_chave_nova_entra_e_a_anterior_some`, `configuracao::test_a_limpeza_apaga_as_conferencias_velhas_e_a_chave_esquecida` |
| FR-15617 | `configuracao::test_a_configuracao_nao_se_altera_nem_se_apaga` |
| FR-15618 | `configuracao::test_a_que_esta_em_uso_continua_ate_a_nova_ser_aprovada_e_confirmada`, `configuracao::test_so_a_conferencia_aprovada_e_recente_passa_a_valer` |
| FR-15619 | `configuracao::test_quem_nao_administra_nao_faz_nada`, `tela::test_quem_nao_administra_nao_chega`, `tela::test_a_demonstracao_nao_chega` |
| FR-15620 | `configuracao::test_o_percurso_grava_a_configuracao_a_trilha_e_nenhuma_chave_em_claro` |
| FR-15621 | `configuracao::test_limite_fora_da_faixa_e_recusado`, `tela::test_a_chave_se_troca_e_os_limites_mudam_com_motivo` |
| FR-15622 | `conferencia::test_o_modelo_que_atende_passa_nos_seis` |
| FR-15623 | `conferencia::test_cada_passo_faz_no_maximo_uma_conversa` |
| FR-15624 | `conferencia::test_quem_ignora_o_formato_reprova_e_o_recado_nao_traz_a_chave` |
| FR-15625 | `conferencia::test_quem_corta_sem_avisar_reprova`, `conferencia::test_o_maior_contexto_que_passar_e_o_que_vale`, `conferencia::test_contexto_pequeno_demais_reprova_sem_ler` |
| FR-15626 | `conferencia::test_o_que_o_servico_nao_informa_fica_nao_comprovado_e_nao_impede` |
| FR-15627 | `conferencia::test_substituto_reprova`, `conferencia::test_processamento_fora_do_ifes_reprova` |
| FR-15628 | `tela::test_do_zero_ao_modelo_em_uso` |
| FR-15629 | `conferencia::test_quem_ignora_o_formato_reprova_e_o_recado_nao_traz_a_chave` |
| FR-15630 | `tela::test_do_zero_ao_modelo_em_uso` |
| FR-15631 | `contagem::test_o_tokenizer_certo_e_reconhecido_e_o_errado_nao` |
| FR-15632 | `conferencia::test_modelo_de_outra_familia_conta_por_estimativa_so_fora_de_producao`, `servico::test_a_estimativa_tambem_atende` |
| FR-15633 | `servico::test_o_nome_do_servidor_do_modelo_e_reconhecido_e_a_troca_dele_suspende`, `servico::test_quem_nao_foi_conferido_suspende_e_nada_mais_chega_ao_modelo` |
| FR-15634 | `servico::test_quem_nao_foi_conferido_suspende_e_nada_mais_chega_ao_modelo`, `configuracao::test_trocar_a_chave_ou_o_limite_nao_tira_a_suspensao` |
| FR-15635 | `servico::test_chave_recusada_ou_servico_fora_nao_suspende_e_volta_sozinho` |
| FR-15636 | `servico::test_a_chave_ilegivel_nao_derruba_a_pergunta`, `nav::test_da_chave_ao_visitante_conversando` |
| FR-15637 | `tela::test_do_zero_ao_modelo_em_uso` |
| FR-15638 | `tela::test_a_situacao_vem_antes_com_o_proximo_passo` |
| FR-15639 | `tela::test_do_zero_ao_modelo_em_uso` |
| FR-15640 | `interface/test_habilitacao_do_assistente.py` |
| FR-15641 | `integration/diagnostico/test_servico_de_ia.py` |
| FR-15642 | `configuracao::test_a_limpeza_apaga_as_conferencias_velhas_e_a_chave_esquecida` |
| UX-4500 | `nav::test_da_chave_ao_visitante_conversando` |
| UX-4501 | leitura das telas; o recado técnico fica à parte |
| UX-4502 | `tela::test_do_zero_ao_modelo_em_uso` |
| SC-8600 | `nav::test_da_chave_ao_visitante_conversando` |
| SC-8601 | os três testes da FR-15615 e `configuracao::test_o_percurso_grava_a_configuracao_a_trilha_e_nenhuma_chave_em_claro` |
| SC-8602 | `transporte::test_nenhum_adaptador_segue_redirecionamento` |
| SC-8603 | `servico::test_quem_nao_foi_conferido_suspende_e_nada_mais_chega_ao_modelo` |
| SC-8604 | `configuracao::test_a_que_esta_em_uso_continua_ate_a_nova_ser_aprovada_e_confirmada` |
| SC-8605 | `integration/ia/test_margem_da_estimativa.py` |
| SC-8606 | humano, no LiteLLM do Ifes |
