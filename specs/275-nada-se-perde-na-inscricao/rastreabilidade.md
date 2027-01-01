# Rastreabilidade da 275

`A` é `backend/tests/navegador/test_jornada_do_anexo.py`; `G`, `backend/tests/integration/portal/test_guardar_campos.py`.

| Requisito | Prova |
|---|---|
| FR-18000, UX-6501, SC-11001 | `A::test_escolher_ja_anexa_e_da_para_trocar_e_remover` |
| FR-18001, FR-18002 | `A::test_dois_de_uma_vez_na_conexao_lenta_chegam_os_dois`, `G::test_cada_documento_volta_sozinho` |
| FR-18003 | `A::test_revisar_espera_os_arquivos_e_segue_sozinho`, `A::test_trocar_a_modalidade_nao_interrompe_o_arquivo`, `A::test_revisar_com_arquivo_que_falhou_fica_e_mostra_qual` |
| FR-18004 | `A::test_recarregar_no_meio_nao_deixa_meio_arquivo` |
| FR-18005 | `A::test_sem_internet_o_arquivo_continua_escolhido_e_se_tenta_de_novo` |
| FR-18006 | `A::test_sem_script_o_botao_anexa` |
| FR-18007 | `A::test_o_telefone_sobrevive_a_recarga`, `A::test_trocar_de_aplicativo_com_o_campo_aberto_guarda`, `A::test_duas_abas_uma_nao_desfaz_a_outra`, `G::test_o_telefone_se_guarda_numa_forma_so`, `G::test_o_grupo_se_guarda`, `G::test_onde_mora_se_guarda_inteiro_ou_nao_se_guarda` |
| FR-18008 | `G::test_guardar_um_campo_nao_toca_nos_outros_nem_confirma_a_tela`, `G::test_a_trilha_registra_so_o_que_mudou` |
| FR-18009 | `A::test_telefone_pela_metade_nao_se_guarda_nem_acusa`, `G::test_o_telefone_pela_metade_nao_apaga_o_que_havia` |
| FR-18010 | `A::test_sem_internet_o_telefone_espera_ela_voltar`, `G::test_encerrado_o_prazo_diz_por_que_nao_guardou`, `G::test_de_outra_pessoa_ou_sem_sessao_nada_se_guarda` |
| UX-6500 | `A::test_o_teclado_continua_no_documento_e_nao_rouba_o_foco_de_quem_saiu` |
| SC-11000 | `A`, inteiro |
