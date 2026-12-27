# Rastreabilidade: A classificação que se explica (228)

Caminhos relativos a `backend/tests/`. Abreviações:

- `dom` = `unit/classificacao/test_explicacao.py`
- `fra` = `unit/interface/test_porque_da_ordem.py`
- `tela` = `interface/test_porque_da_ordem.py`
- `perf` = `performance/test_ordenacao.py`
- `fora` = `integration/classificacao/test_quem_nao_chegou.py`

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-13000 | T001, T004 | `tela::test_a_lista_diz_o_criterio_entre_as_duas_vizinhas`, `tela::test_o_ato_diz_o_mesmo_motivo_que_a_lista_dizia` |
| FR-13001 | T001 | `dom::test_empates_sucessivos_dizem_o_criterio_do_par_e_nao_o_ultimo_do_grupo`, `dom::test_a_razao_dita_separa_de_fato_as_duas_pessoas` |
| FR-13002 | T001 | `dom::test_o_empate_que_fica_diz_quem_divide`, `tela::test_o_empate_que_fica_diz_com_quem_divide`, `fra::test_muitos_na_mesma_posicao_nao_enchem_a_linha` |
| FR-13003 | T001, T003 | `dom::test_o_grupo_de_prioridade_vem_antes_da_nota`, `fra::test_a_prioridade_por_grupo_e_dita_antes_da_nota` |
| FR-13004 | T001 | `dom::test_a_razao_dita_separa_de_fato_as_duas_pessoas`, que confere também a ordem contra o motor |
| FR-13005 | T002, T008 | `tela::test_o_ato_que_nao_se_refaz_mostra_o_gravado_e_avisa` |
| FR-13006 | T001, T004 | `dom::test_a_conta_da_media_ponderada_fecha_na_nota`, `dom::test_a_conta_diz_quando_arredondou`, `tela::test_a_ficha_do_barema_soma_a_nota` |
| FR-13007 | T002 | `tela::test_a_nota_que_o_recurso_fixou_nao_mostra_a_ficha_antiga` |
| FR-13008 | T001, T004 | `dom::test_a_comparacao_so_traz_o_valor_que_entrou_na_conta_de_cada_um`, `tela::test_a_data_que_nao_desempatou_ninguem_nao_aparece` |
| FR-13010 | T003, T017 | `tela::test_cada_lista_diz_as_suas_regras_e_lembra_que_a_vaga_e_uma`, `tela::test_a_classificacao_intermediaria_e_a_final_se_explicam_cada_uma_pela_sua_etapa`, `fra::test_os_criterios_se_numeram_pela_ordem_publicada_e_nao_pela_gravada` |
| FR-13011 | T003, T004, T017 | `tela::test_a_faixa_prevista_e_a_distincao`, `tela::test_com_o_corte_emitido_a_marca_e_a_do_ato`, `fra::test_a_faixa_pelo_quadro_conta_as_vagas_da_lista`, `tela::test_a_faixa_definida_continua_definida_com_o_corte_desatualizado` |
| FR-13012 | T003 | `tela::test_a_faixa_prevista_e_a_distincao`, `tela::test_cada_lista_diz_as_suas_regras_e_lembra_que_a_vaga_e_uma`, `tela::test_sem_reserva_a_pagina_nao_fala_de_duas_listas` |
| FR-13013 | T003 | `tela::test_a_faixa_prevista_e_a_distincao` (nenhum corte e nenhum ato gravado) |
| FR-13014 | T018 | `tela::test_a_chave_esconde_a_explicacao_e_nao_os_avisos`, `navegador/test_chave_da_explicacao.py`, `javascript/explicacao-da-ordem.test.js` |
| FR-13020 | T003, T017 | `tela::test_os_alertas_nomeiam_quem_falta_e_onde_a_faixa_se_decide`, `fra::test_quem_tem_posicao_sem_resultado_na_etapa_de_decisao_e_nomeado`, `fra::test_a_etapa_que_nao_alcanca_a_pessoa_nao_esta_pendente_para_ela` |
| FR-13021 | T003 | `tela::test_os_alertas_nomeiam_quem_falta_e_onde_a_faixa_se_decide` |
| FR-13022 | T003 | `tela::test_o_empate_sem_solucao_na_ultima_posicao_da_faixa` |
| FR-13023 | T003 | `tela::test_sem_nada_a_olhar_nao_ha_bloco`, `tela::test_com_a_lista_classificada_e_em_dia_nao_ha_o_que_olhar` |
| FR-13030 | T006 | `tela::test_a_conferencia_de_uma_lista_e_o_mesmo_numero_de_passos` |
| FR-13031 | T007 | `tela::test_o_gesto_de_todas_as_listas_nomeia_quem_falta` |
| FR-13032 | T007 | `tela::test_o_gesto_de_todas_as_listas_nomeia_quem_falta` |
| FR-13033 | T006 | `tela::test_a_conferencia_de_uma_lista_e_o_mesmo_numero_de_passos` |
| FR-13040 | T008 | `tela::test_o_ato_antigo_se_explica_com_a_regra_e_a_nota_de_entao` |
| FR-13041 | T008 | `tela::test_o_ato_que_nao_se_refaz_mostra_o_gravado_e_avisa`, `contract/test_rotas_da_classificacao.py` |
| FR-13042 | T009 | `tela::test_o_ato_antigo_se_explica_com_a_regra_e_a_nota_de_entao` |
| FR-13043 | T008 | `tela::test_a_explicacao_do_ato_tambem_nao_a_expoe_e_o_registro_continua_inteiro`, `interface/test_legibilidade_da_classificacao.py` |
| FR-13044 | T010 | `tela::test_o_ato_do_sorteio_diz_de_onde_a_ordem_veio` |
| FR-13050 | T005, T017 | `tela::test_a_classificacao_intermediaria_e_a_final_se_explicam_cada_uma_pela_sua_etapa`, `tela::test_quem_a_faixa_nao_alcancou_nao_aparece_como_eliminado`, `fora::test_a_faixa_da_reserva_deixa_de_contar_para_quem_saiu_dela`, `fora::test_quem_a_faixa_nem_considerou_nao_aparece_como_pendente`, `fora::test_enquanto_a_faixa_nao_sai_a_pessoa_espera_por_ela`, `fora::test_quem_ficou_sem_efeito_nao_aparece_como_pendente` |
| FR-13051 | T010, T017 | `tela::test_o_motivo_de_quem_nao_chegou_e_o_da_data_do_ato`, `fora::test_o_motivo_do_cpf_e_o_da_decisao_que_valia_na_data` |
| FR-13060 | T011 | `perf::test_mil_posicoes_explicadas_no_mesmo_teto_e_com_as_mesmas_consultas` |
| FR-13061 | T004 | `tela::test_o_resultado_publico_nao_ganha_o_porque`; nenhuma migration no diff |
| FR-13062 | T004 | `tela::test_a_auditoria_le_a_explicacao_e_nao_ganha_o_ato`, `authorization/test_classificacao.py` |
| UX-4000 | T003 | `tela::test_a_lista_diz_o_criterio_entre_as_duas_vizinhas`, `test_vocabulario_da_composicao.py` |
| UX-4001 | T004 | `interface/test_politica_de_conteudo.py`, e as capturas |
| UX-4002 | T004 | `perf::test_mil_posicoes_explicadas_no_mesmo_teto_e_com_as_mesmas_consultas` (uma célula de motivo por pessoa) |
| UX-4003 | T014 | `interface/test_acessibilidade_da_classificacao.py`, e a medida a 375 px nas evidências |
| SC-6600 | T001 | `dom::test_a_razao_dita_separa_de_fato_as_duas_pessoas`, em 24 populações de 120 pessoas |
| SC-6601 | T008 | `tela::test_o_ato_antigo_se_explica_com_a_regra_e_a_nota_de_entao`, e os 20 atos das evidências |
| SC-6602 | T006 | `tela::test_a_conferencia_de_uma_lista_e_o_mesmo_numero_de_passos` |
| SC-6603 | T011 | `perf::test_mil_posicoes_explicadas_no_mesmo_teto_e_com_as_mesmas_consultas` |
| SC-6604 | T016 | pendente, com pessoas da comissão |
