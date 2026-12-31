# Rastreabilidade: Conceder acesso numa página (260)

`C` é `backend/tests/seguranca/test_conceder_numa_pagina.py`; `U`, `backend/tests/seguranca/test_papel_em_tres_unidades.py`; `P`, `backend/tests/seguranca/test_papeis_da_pessoa.py`; `J`, `backend/tests/navegador/test_jornada_de_conceder.py`.

| Requisito | Teste |
|---|---|
| FR-16400 | `J::test_do_processo_recem_criado_ao_papel_concedido`, `P::test_tres_papeis_numa_operacao_com_um_vinculo_e_um_evento_para_cada` |
| FR-16401 | `C::test_os_papeis_so_aparecem_depois_de_quem_e_onde` |
| FR-16402 | `C::test_trocar_a_pessoa_ou_o_lugar_le_os_papeis_de_novo`, `J::test_do_processo_recem_criado_ao_papel_concedido` |
| FR-16403 | `C::test_a_pagina_sugere_os_cinco_mais_novos_e_so_eles_saem_do_banco`, `U::test_com_muitos_processos_a_escolha_e_por_busca_e_pagina` |
| FR-16404 | `C::test_trocar_a_unidade_em_outra_aba_para_as_escolhas`, `U::test_trocar_de_unidade_em_outra_aba_nao_grava_na_errada`, `J::test_a_escolha_recusada_mostra_o_motivo`, `J::test_sem_sessao_a_escolha_leva_a_entrada`, `J::test_a_recusa_sai_da_tela_quando_se_troca_a_pessoa` |
| FR-16405 | `C::test_sem_ninguem_para_elaborar_a_pagina_diz_e_diz_a_quem_pedir`, `C::test_com_quem_elabore_a_pagina_nomeia_e_diz_o_que_falta_depois`, `C::test_uma_pessoa_so_nos_tres_papeis_nao_leva_o_edital_a_publicacao`, `C::test_quem_nao_conduz_nao_le_o_preparo`, `C::test_na_demonstracao_continua_a_frase_de_antes` |
| FR-16406 | `C::test_sem_ninguem_para_elaborar_a_pagina_diz_e_diz_a_quem_pedir`, `C::test_a_equipe_diz_o_que_falta_e_quando`, `C::test_o_que_falta_agora_acompanha_o_edital` |
| FR-16407 | `C::test_a_equipe_diz_o_que_falta_e_quando`, `backend/tests/interface/test_equipe_do_processo.py::test_sem_pendencia_a_equipe_mostra_so_os_numeros`, `C::test_o_que_falta_agora_acompanha_o_edital` |
| FR-16408 | `C::test_quem_conduz_e_concede_parte_do_processo` |
| FR-16409 | `C::test_a_lista_vazia_nao_diz_que_a_unidade_nao_tem_processo` |
| FR-16410 | `C::test_so_a_unidade_ativa_e_so_codigo_e_titulo`, `U::test_tirar_da_unidade_avisa_o_que_fica_nos_processos` |
| SC-9400 | Medida em [estado.md](estado.md) |
| SC-9401 | `J::test_do_processo_recem_criado_ao_papel_concedido`, `J::test_o_foco_vai_a_pergunta_que_falta` |
