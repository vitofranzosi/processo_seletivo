# Rastreabilidade: Configurar o sorteio sem erro de preenchimento

Cada requisito e a prova dele. Os arquivos de teste estão em `backend/tests/`; os nomes curtos são:

- **leitura** — `unit/interface/test_leitura_do_sorteio.py`
- **etapa** — `interface/test_leitura_do_sorteio_na_composicao.py`
- **recusas** — `unit/editais/test_recusas_do_sorteio_na_lingua_da_tela.py`
- **nomes** — `interface/test_nomes_do_sorteio.py`
- **documento** — `unit/publicacoes/test_documento_nao_segue_os_nomes_da_tela.py`

| Requisito | Prova |
|---|---|
| FR-11100, FR-11101 | leitura, `test_so_o_evento_escolhido_diz_o_dia_da_semana_e_de_onde_veio` |
| FR-11102 | leitura, `test_a_data_informada_vale_e_o_evento_escolhido_e_dito_ignorado` |
| FR-11103 | leitura, `test_a_leitura_e_a_gravacao_concordam_em_toda_combinacao` e `test_reaberta_a_data_gravada_e_do_evento_so_quando_coincide`; etapa, o fragmento |
| FR-11104 | etapa, `test_a_ajuda_e_visivel_no_bloco_do_edital_e_so_nele` |
| FR-11105 | leitura, o domingo é dito e não recusado; recusas, nenhuma nova |
| FR-11106 | etapa, `test_o_fragmento_do_marco_traz_o_corte_e_nao_o_caminho` |
| FR-11107 | etapa, `test_somente_leitura_mostra_a_leitura_e_nao_pede_o_fragmento` |
| FR-11110, FR-11111 | leitura, `test_o_estado_diz_o_que_falta_e_nunca_so_declarado` e `test_cedo_demais_e_a_regra_da_102_e_nenhuma_outra` |
| FR-11112 | `javascript/classificacao.test.js`; etapa, `test_o_cartao_diz_qual_sorteio_usa_e_repete_o_estado`; navegador |
| FR-11113, FR-11114 | etapa, `test_o_fragmento_le_a_tela_e_nao_grava_nem_consulta_a_caixa`; `interface/test_conferencia_sob_demanda.py` |
| FR-11115, FR-11116 | recusas, por campo, no Edital e no marco |
| FR-11117 | recusas, `test_so_a_etapa_que_habilita_explica_que_criou_um_sorteio_proprio` |
| FR-11118 | recusas, `test_a_falta_da_extracao_nao_supoe_de_onde_o_edital_partiu` |
| FR-11119 | os testes de aceitação e recusa das specs 021, 026, 032, 035, 102, 116 e 202, com só o texto atualizado |
| FR-11145 | etapa, `test_a_ajuda_a_vista_e_uma_frase_e_o_resto_fica_a_um_clique` |
| FR-11146 | etapa, `test_duas_datas_trazem_o_botao_que_resolve`; leitura, a data do Evento ignorado; navegador |
| FR-11147 | leitura, `test_cedo_demais_e_dito_junto_da_data_antes_de_o_resto_estar_pronto` |
| FR-11150 | etapa, `test_sem_regra_nenhuma_o_edital_recebe_a_sugestao_e_nada_vem_preenchido` e `test_o_cartao_nao_oferece_a_sugestao`; leitura, a sugestão |
| FR-11151 | etapa, `test_com_qualquer_regra_declarada_a_sugestao_some`; navegador |
| FR-11152 | etapa, `test_somente_leitura_nao_recebe_a_sugestao`; `unit/editais/test_regras_usuais_do_sorteio.py`; navegador |
| FR-11153, SC-4909 | etapa, `test_as_regras_usuais_enviadas_sao_gravadas_como_a_tela_as_mostrou`; `unit/editais/test_regras_usuais_do_sorteio.py`; navegador |
| FR-11154 | `test_conferencia_sob_demanda.py`, o número em branco; leitura, `test_com_o_numero_em_branco_a_tela_oferece_o_ultimo_concurso`; navegador |
| FR-11155 | `test_conferencia_sob_demanda.py`, sem fonte escolhida; navegador |
| FR-11156 | navegador |
| FR-11157 | etapa, `test_a_opcao_do_evento_traz_o_dia_da_semana` |
| UX-2806 | navegador |
| FR-11120 | etapa, `test_o_campo_do_concurso_nao_traz_numero_para_copiar` |
| FR-11121, FR-11124 | leitura, `test_o_caminho_separa_a_extracao_do_sorteio_e_nao_data_o_sorteio` |
| FR-11122 | leitura, `test_a_janela_tem_comeco_e_fim_e_um_minuto_se_le_um_minuto` e a fonte com horário |
| FR-11123 | `unit/interface/test_revisao.py`, a janela do sorteio do Edital e a do próprio |
| FR-11125 | leitura, `test_sem_dado_ou_inviavel_a_janela_diz_por_que` |
| FR-11126 | leitura, `test_como_saira_no_edital_e_o_texto_do_documento` e o do sorteio próprio |
| FR-11127 | etapa, `test_a_frase_do_corte_aparece_junto_dos_campos_dele` |
| FR-11128 | leitura, `test_incompleto_o_texto_nomeia_o_que_falta_pelos_nomes_da_tela` |
| FR-11129, FR-11134 | etapa, `test_a_pagina_traz_as_partes_na_ordem_e_a_extracao_primeiro` |
| FR-11130, FR-11131 | leitura, `test_a_frase_das_regras_so_existe_completa_e_abre_os_campos_quando_desconhecida`; etapa, o bloco vazio |
| FR-11132 | etapa, `test_o_cartao_diz_qual_sorteio_usa_e_repete_o_estado` |
| FR-11133 | etapa, `test_o_como_preencher_explica_cada_campo_com_a_frase_dele` |
| FR-11135 | `unit/sorteios/test_simulacao_populacao.py` |
| FR-11140, FR-11141, FR-11142 | nomes, a varredura e a tabela única |
| FR-11143 | documento, os três casos; `unit/publicacoes/test_pdf_classificacao.py` |
| UX-2800 | etapa, `test_a_ajuda_e_visivel_no_bloco_do_edital_e_so_nele`; `interface/test_acessibilidade_da_classificacao.py` |
| UX-2801 | etapa, `test_a_data_que_vale_e_regiao_viva_ligada_ao_campo` |
| UX-2802 | navegador, a 375 px e a 1280 px |
| UX-2803 | leitura, estado e origem são texto |
| UX-2804 | `interface/test_folha_estatica.py`, as folhas partilhadas |
| UX-2805 | `test_vocabulario_da_composicao.py` |
| SC-4900, SC-4901 | leitura; navegador |
| SC-4902 | recusas |
| SC-4903 | nomes |
| SC-4904 | documento |
| SC-4905 | a suíte |
| SC-4906 | navegador, Edital 93/2027 |
| SC-4907 | **pendente**: teste com três pessoas |
| SC-4908 | **em parte**: regiões, rótulos e descrições pela suíte; leitor de tela pendente |
