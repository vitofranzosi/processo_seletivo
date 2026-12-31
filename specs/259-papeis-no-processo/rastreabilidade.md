# Rastreabilidade: Papéis na unidade ou num Processo só (259)

`A` é `backend/tests/authorization/test_papel_no_processo.py`; `U`, `backend/tests/seguranca/test_papel_em_tres_unidades.py`; `R`, `backend/tests/authorization/test_papel_no_processo_com_resultado.py`; `Q`, `backend/tests/seguranca/test_quatro_papeis_em_tres_unidades.py`; `J`, `backend/tests/navegador/test_jornada_do_papel_no_processo.py`.

| Requisito | Teste |
|---|---|
| FR-16300 | `A::test_no_processo_o_papel_oferece_o_mesmo_que_na_unidade` |
| FR-16301 | `U::test_o_edital_futuro_do_processo_tambem_e_dela`, `U::test_o_fim_de_um_processo_nao_para_os_outros` |
| FR-16302 | `Q::test_ana_conclui_em_cada_lugar_o_que_lhe_cabe_ali_e_nada_mais`, `U::test_cada_unidade_so_da_o_que_foi_concedido_nela`, `U::test_revogar_num_processo_deixa_os_outros_vinculos` |
| FR-16303 | `U::test_quem_so_tem_papel_num_processo_entra_e_trabalha`, `A::test_a_pagina_do_processo_dela_oferece_o_trabalho` |
| FR-16304 | `A::test_as_rotas_de_outro_processo_nao_existem`, `A::test_o_que_ela_abre_nao_conta_dos_outros`, `U::test_retifica_so_no_processo_dela` |
| FR-16305 | `A::test_nenhum_comando_alcanca_outro_processo`, `A::test_todo_comando_do_papel_diz_o_objeto` |
| FR-16306 | `A::test_so_as_portas_leem_o_vinculo`, `U::test_conceder_num_processo_pela_tela` |
| FR-16307 | `U::test_unidade_e_processo_que_nao_combinam_sao_impossiveis` |
| FR-16308 | `Q::test_suspender_em_serra_nao_para_o_julgamento_em_vitoria`, `U::test_a_segregacao_continua_comparando_a_pessoa`, `U::test_suspender_numa_unidade_nao_toca_as_outras` |
| FR-16309 | `U::test_cada_papel_conclui_a_sua_parte_no_processo_e_so_nele`, `A::test_todo_comando_do_papel_diz_o_objeto`, `U::test_o_que_o_processo_nao_aceita` |
| FR-16310 | `U::test_quem_administra_uma_unidade_nao_ve_nem_altera_a_outra`, `U::test_quem_nao_administra_acessos_nao_chega_a_escolha` |
| FR-16311 | `U::test_administrar_o_acesso_nao_abre_o_edital` |
| FR-16312 | `U::test_com_muitos_processos_a_escolha_e_por_busca_e_pagina` |
| FR-16313 | `U::test_conceder_num_processo_pela_tela`, `U::test_tirar_da_unidade_avisa_o_que_fica_nos_processos` |
| FR-16314 | `J::test_dar_o_papel_num_processo_entre_muitos`, `U::test_trocar_de_unidade_em_outra_aba_nao_grava_na_errada` |
| FR-16315 | `A::test_a_equipe_mostra_os_papeis_ao_lado_da_comissao` |
| FR-16317 | `Q::test_quem_julga_num_processo_ve_o_mesmo_que_quem_julga_na_unidade`, `A::test_no_processo_o_papel_oferece_o_mesmo_que_na_unidade` |
| FR-16316 | `U::test_o_modelo_de_aviso_da_unidade_nao_muda_por_quem_publica_num_processo` |
| SC-9300 | `A::test_nenhum_comando_alcanca_outro_processo` |
| SC-9301 | `A::test_no_processo_o_papel_oferece_o_mesmo_que_na_unidade`, `R::test_com_resultado_o_papel_oferece_o_mesmo_nos_dois_alcances` |
| SC-9302 | `U::test_o_custo_nao_cresce_com_os_processos` |
