# Rastreabilidade: O Sorteio que orienta sem repetir (264)

`U` é `backend/tests/unit/interface/test_agora_no_sorteio.py`; `J`, `backend/tests/interface/test_jornada_do_sorteio.py`; `X`, `backend/tests/interface/test_sorteio_extracao_inviavel.py`.

| Requisito | Teste |
|---|---|
| FR-16800 | `U::test_a_situacao_em_uma_frase_e_a_acao_da_vez`, `U::test_a_lista_vazia_nao_conta_nas_frases`, `U::test_a_lista_que_espera_a_habilitacao_nao_e_lista_sem_ninguem`, `U::test_com_as_inscricoes_suspensas_a_frase_e_a_da_recusa` |
| FR-16801, SC-9802 | `J::test_a_acao_da_vez_e_a_mesma_no_centro_em_cada_estado`, `U::test_sem_derivacao_os_formularios_continuam` |
| FR-16802 | `J::test_nada_preparado_a_vez_e_congelar_e_o_formulario_esta_no_alto`, `backend/tests/unit/interface/test_jornada_do_sorteio.py::test_o_preliminar_divulgado_nao_aparece_como_nada_divulgado`, `U::test_com_listas_em_situacoes_diferentes_a_frase_diz_quantas` |
| FR-16803 | `J::test_a_conferencia_inteira_vem_antes_do_botao`, `U::test_a_anulacao_so_e_a_vez_com_os_dois_insumos` |
| FR-16804 | `J::test_uma_sorteada_e_a_outra_nao`, `J::test_a_ampla_fixada_e_a_ppi_pendente` |
| FR-16805 | `J::test_a_espera_da_extracao_nao_mostra_acao_como_se_fosse_a_vez`, `J::test_com_congelar_como_a_vez_sortear_a_outra_continua_no_cartao_dela`, `U::test_com_uma_retificacao_por_vir_suceder_nao_e_a_acao_da_vez` |
| FR-16806 | `J::test_a_auditoria_le_a_situacao_e_com_quem_esta_sem_controle`, `U::test_quem_nao_pratica_le_com_quem_esta` |
| FR-16807 | `U::test_enquanto_a_data_nao_chega_nao_ha_acao_e_a_fonte_continua_consultavel`, `J::test_o_sorteio_concluido_diz_com_quem_esta_o_proximo_passo`, `U::test_anular_sem_extracao_nova_manda_retificar` |
| FR-16808 | `J::test_a_semente_espera_a_outra_vaga_que_usa_a_mesma_extracao`, `J::test_enquanto_a_data_nao_chega_a_tela_diz_que_vaga_ainda_falta_congelar` |
| FR-16809 | `U::test_as_relacoes_presas_sao_ditas_uma_vez_por_causa`, `X::test_com_o_concurso_trocado_depois_de_congelar_a_tela_manda_suceder` |
| FR-16810 | `U::test_o_que_impede_uma_lista_e_dito_mesmo_quando_outra_tem_acao`, `U::test_a_lista_que_so_a_retificacao_destrava_nao_segura_as_outras`, `U::test_a_anular_e_a_sortear_a_frase_e_da_acao` |
| UX-5300 | `J::test_a_ampla_fixada_e_a_ppi_pendente`, `backend/tests/interface/test_andamento_transicoes.py` |
| UX-5301 | `backend/tests/interface/test_recortes_alinhados.py` |
| UX-5302 | `backend/tests/integration/treinamento/test_chegada_e_volta_nos_cenarios.py` |
| UX-5303 | `J::test_com_a_semente_o_sorteio_e_a_vez_e_os_numeros_vem_antes_do_ato` |
| SC-9804 | `J::test_a_tela_nao_custa_mais_consultas_por_vaga_da_mesma_extracao` |
| SC-9800, SC-9801, SC-9803 | Medidos em [estado.md](estado.md) |
