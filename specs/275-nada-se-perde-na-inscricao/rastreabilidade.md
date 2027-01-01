# Rastreabilidade da 275

`A` é `backend/tests/navegador/test_jornada_do_anexo.py`; `G`, `backend/tests/integration/portal/test_guardar_campos.py`.

| Requisito | Prova |
|---|---|
| FR-18000, UX-6501, SC-11001 | `A::test_escolher_ja_anexa_e_da_para_trocar_e_remover` |
| FR-18001, FR-18002 | `A::test_dois_de_uma_vez_na_conexao_lenta_chegam_os_dois`, `A::test_trocar_o_arquivo_que_esta_subindo_fica_com_o_ultimo`, `A::test_remover_e_escolher_outro_em_seguida_fica_com_o_outro`, `A::test_durante_um_envio_nao_se_remove`, `A::test_a_lista_mostra_o_documento_que_outra_aba_passou_a_exigir` |
| FR-18003 | `A::test_revisar_espera_os_arquivos_e_segue_sozinho`, `A::test_trocar_a_modalidade_nao_interrompe_o_arquivo_e_revisar_depois_vale`, `A::test_revisar_com_algo_por_anexar_avisa_e_o_segundo_toque_segue`, `A::test_trocar_a_modalidade_com_algo_por_anexar_pergunta` |
| FR-18004 | `A::test_recarregar_no_meio_pergunta_e_nao_deixa_meio_arquivo` |
| FR-18005 | `A::test_sem_internet_o_arquivo_continua_escolhido_e_se_tenta_de_novo`, `A::test_a_foto_recusada_diz_o_motivo_e_o_caminho` |
| FR-18006 | `A::test_sem_script_o_botao_anexa` |
| FR-18007 | `A::test_o_telefone_sobrevive_a_recarga`, `A::test_trocar_de_aplicativo_com_o_campo_aberto_guarda`, `A::test_ao_trocar_de_aplicativo_o_pedido_sobrevive_a_pagina`, `A::test_duas_abas_uma_nao_desfaz_a_outra`, `G::test_o_telefone_se_guarda_numa_forma_so`, `G::test_o_grupo_se_guarda`, `G::test_onde_mora_se_guarda_inteiro_ou_nao_se_guarda` |
| FR-18008 | `G::test_guardar_um_campo_nao_toca_nos_outros_nem_confirma_a_tela`, `G::test_a_trilha_registra_so_o_que_mudou` |
| FR-18009, FR-18010 | `A::test_o_telefone_que_nao_se_guarda_a_tela_diz`, `A::test_sem_internet_o_telefone_espera_ela_voltar`, `G::test_o_telefone_pela_metade_nao_apaga_o_que_havia`, `G::test_encerrado_o_prazo_diz_por_que_nao_guardou`, `G::test_de_outra_pessoa_ou_sem_sessao_nada_se_guarda` |
| FR-18011 | `A::test_o_pedido_atrasado_nao_vence_o_mais_novo`, `G::test_o_pedido_atrasado_da_mesma_sessao_se_descarta` |
| UX-6500 | `A::test_o_teclado_continua_no_documento_e_nao_rouba_o_foco_de_quem_saiu` |
| SC-11000 | `A`, inteiro |
