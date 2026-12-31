# Rastreabilidade: O Centro de Controle que orienta sem repetir (262)

`U` é `backend/tests/unit/interface/test_centro_composicao.py`; `P`, `backend/tests/interface/test_centro_do_edital.py`; `C`, `backend/tests/integration/treinamento/test_centro_nos_cenarios.py`; `N`, `backend/tests/navegador/test_jornada_do_centro.py`; `E`, `backend/tests/performance/test_centro_em_escala.py`.

| Requisito | Teste |
|---|---|
| FR-16600 | `U::test_as_linhas_somam_o_numero_do_topo_e_do_mapa`, `P::test_as_acoes_ficam_ao_lado_da_outra_coisa_e_os_documentos_a_vista` |
| FR-16601 | `U::test_o_mesmo_ato_para_a_mesma_tela_e_uma_linha_que_diz_quantas_sao`, `U::test_prazo_ou_destino_diferente_nao_se_junta`, `U::test_a_nota_que_difere_fica_com_o_lugar_dela`, `U::test_o_ato_que_se_repete_em_muitas_telas_e_uma_linha_com_os_lugares` |
| FR-16602 | `U::test_so_ha_fase_consultada_quando_a_pessoa_escolhe_uma`, `P::test_sem_fase_escolhida_o_detalhe_nao_vem`, `N::test_as_acoes_e_a_outra_coisa_lado_a_lado_e_a_fase_sob_demanda` |
| FR-16603 | `U::test_a_celula_da_fase_diz_se_ha_o_que_fazer_ou_o_que_esperar`, `C::test_c12` |
| FR-16604 | `U::test_a_proxima_data_diz_o_acontecimento_e_nunca_o_ato_que_espera`, `U::test_a_proxima_data_e_a_mais_cedo_das_esperas`, `U::test_toda_origem_de_data_tem_o_acontecimento_dela` |
| FR-16605 | `P::test_quem_nao_tem_ato_le_que_nada_depende_dele_e_o_resto_sob_demanda`, `C::conferir_papel`, `U::test_quem_resolve_o_impedimento_nao_le_que_nada_depende_dele`, `U::test_o_que_o_sistema_aceita_pede_atencao_e_nao_e_dito_impedimento`, `U::test_a_pagina_so_promete_o_caminho_que_existe` |
| FR-16606 | `P::test_as_acoes_ficam_ao_lado_da_outra_coisa_e_os_documentos_a_vista` |
| FR-16607 | `U::test_com_muitas_vagas_o_resumo_diz_o_que_ha_em_cada_uma` |
| UX-5100 | `N::test_as_acoes_e_a_outra_coisa_lado_a_lado_e_a_fase_sob_demanda`, `N::test_o_tab_percorre_o_mapa_antes_das_providencias` |
| UX-5101, SC-9601 | `N::test_no_celular_o_atalho_esta_na_primeira_tela_e_leva_as_acoes` |
| UX-5102 | `U::test_cada_explicacao_aparece_uma_vez_com_os_atos_dela` |
| SC-9604 | `E` |
| SC-9600, SC-9602, SC-9603 | Medidos em [estado.md](estado.md) |
