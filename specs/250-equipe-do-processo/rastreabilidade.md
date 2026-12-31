# Rastreabilidade: Equipe do Processo (250)

`E` é `backend/tests/interface/test_equipe_do_processo.py`; `N`, `backend/tests/navegador/test_jornada_da_equipe.py`; `I`, `backend/tests/interface/test_integridade_da_equipe.py`.

| Requisito | Teste |
|---|---|
| FR-15300 | `E::test_os_enderecos_antigos_levam_a_equipe`, `::test_quem_nao_gere_nem_preside_nao_procura` |
| FR-15301 | `I::test_as_telas_dizem_quem_nao_entra_e_quem_resolve`; `test_presidencia_suspensa.py` |
| FR-15302 | `E::test_o_homonimo_traz_o_email_em_toda_parte` |
| FR-15303 | `E::test_a_busca_devolve_so_nome_e_email_e_guarda_o_termo_fora_do_endereco`, `::test_a_busca_pede_tres_letras_e_para_em_dez`, `::test_quem_nao_gere_nem_preside_nao_procura` |
| FR-15304 | `E::test_a_lista_colada_resolve_cada_um_e_junta_o_repetido` |
| FR-15305 | `E::test_ninguem_vem_marcado_para_presidir` |
| FR-15306 | `E::test_montar_a_equipe_e_um_ato_so`, `::test_o_que_falha_no_meio_nao_deixa_metade`, `::test_o_segundo_envio_da_mesma_chave_nao_inclui_de_novo` |
| FR-15307 | `E::test_quem_esta_suspenso_fica_de_fora_e_os_demais_entram`; `I::test_na_lista_so_a_desconhecida_fica_de_fora` |
| FR-15308 | `E::test_a_matriz_mostra_quem_atua_e_quantos_o_edital_pede`, `::test_a_coluna_da_conferencia_designa_e_retira` |
| FR-15309 | `E::test_a_celula_inteira_e_o_alvo_da_marca`; `test_acessibilidade.py::test_a_moldura_que_fixa_o_cabecalho_da_matriz_tem_altura_propria` |
| FR-15310, FR-15311, SC-8404 | `N::test_a_mudanca_por_salvar_se_ve_se_desfaz_e_se_protege` |
| FR-15312 | `I::test_desmarcar_na_matriz_quem_tem_pendencia_confere_antes` |
| FR-15313 | `E::test_passar_a_presidencia_nao_tira_ninguem`, `::test_duas_presidencias_passam_o_cargo_por_uma_delas`, `::test_uma_das_presidencias_volta_a_ser_membro_e_a_ultima_nao` |
| FR-15314 | `E::test_quem_fica_mantem_o_que_nao_passou`, `::test_substituir_a_presidencia_passa_a_presidencia` |
| FR-15315, SC-8405 | `E::test_quem_assume_recebe_as_pendentes_e_a_concluida_fica`, `::test_o_impedimento_de_quem_assume_deixa_sem_avaliador_e_diz_qual`, `::test_a_inscricao_que_nao_espera_mais_nao_trava_a_troca` |
| FR-15316 | `E::test_o_painel_mostra_as_opcoes_e_abre_so_a_escolhida`; `I::test_remover_confere_antes_e_diz_o_que_fica_parado` |
| FR-15317 | `E::test_o_painel_diz_o_que_acontece_antes`, `::test_a_previa_diz_o_que_a_regra_vai_recusar` |
| FR-15318 | `E::test_a_equipe_pronta_diz_isso`, `::test_a_inscricao_que_ninguem_pode_avaliar_aparece`, `::test_a_avaliacao_parada_leva_a_redistribuicao` |
| FR-15319, FR-15321 | `E::test_o_suspenso_nao_conta_como_apto_e_o_trabalho_dele_aparece` |
| FR-15320 | `E::test_a_avaliacao_parada_leva_a_redistribuicao`; `I::test_as_telas_dizem_quem_nao_entra_e_quem_resolve` |
| FR-15322 | `E::test_as_responsabilidades_separam_os_quatro_niveis`, `::test_a_conferencia_aparece_uma_vez_nas_responsabilidades`, `::test_a_formalizacao_so_se_designa_por_quem_pode` |
| FR-15323 | `test_jornada_dos_documentos_da_convocacao.py`; `E::test_quem_confere_um_perfil_nao_e_alterado_pela_coluna` |
| FR-15324 | `E::test_reaproveitar_mostra_e_so_traz_o_que_existe_aqui`, `::test_quem_so_preside_nao_ve_os_outros_processos` |
| FR-15325 | `E::test_quem_foi_suspenso_no_meio_nao_vem` |
| FR-15326, SC-8402 | `N::test_no_celular_cada_pessoa_e_uma_linha` |
| FR-15327 | `test_caminho_ate_a_mesa.py`, `test_pagina_do_processo.py` |
| FR-15328 | `tests/unit/interface/test_andamento_situacoes.py` |
| FR-15329 | `E::test_quem_esta_sem_atribuicao_se_acha_num_clique`, `::test_a_coluna_inteira_e_um_clique_e_o_inverso_tambem` |
| SC-8400 | `N::test_montar_a_equipe_em_seis_cliques`; `E::test_montar_a_equipe_e_um_ato_so` |
| SC-8401 | `N::test_trocar_um_avaliador_em_quatro_cliques` |
| SC-8403 | `E::test_a_leitura_nao_cresce_com_a_equipe`; `test_comissao_em_escala.py` |
