# Rastreabilidade: Integridade da equipe (248)

`I` é `backend/tests/interface/test_integridade_da_equipe.py`.

| Requisito | Teste |
|---|---|
| FR-15100, FR-15101, SC-8200 | `I::test_a_saida_vira_pedido_de_redistribuir_e_nao_de_avaliar`, `::test_a_presidencia_ve_o_pedido_em_minhas_atividades`, `::test_duas_avaliacoes_uma_parada_e_outra_em_curso` |
| FR-15102 | `I::test_quem_so_tem_a_alocacao_nao_e_dito_de_avaliar` |
| FR-15103 | `I::test_retiradas_as_paradas_a_proposta_as_inclui`, `::test_so_quem_continua_na_comissao_recebe_o_conselho_de_alocar_de_novo` |
| FR-15104 | `I::test_remover_confere_antes_e_diz_o_que_fica_parado` |
| FR-15105 | `I::test_desmarcar_na_matriz_quem_tem_pendencia_confere_antes`, `::test_o_botao_nenhum_da_coluna_tambem_confere`, `::test_sem_pendencia_a_matriz_grava_direto` |
| FR-15106 | `I::test_a_concluida_nao_e_parada_e_nada_dela_muda` |
| FR-15107, SC-8201 | `I::test_quem_ninguem_conhece_nao_entra`, `::test_na_lista_so_a_desconhecida_fica_de_fora`, `::test_o_email_que_salta_a_conferencia_grava_a_pessoa` |
| FR-15108, FR-15109, SC-8202 | `I::test_as_telas_dizem_quem_nao_entra_e_quem_resolve`, `::test_o_vinculo_noutra_unidade_nao_serve`, `::test_a_identidade_de_demonstracao_nao_e_dita_sem_acesso` |
| FR-15110 | `I::test_quem_faz_o_que_marca_a_presidencia_sem_acesso` |
| FR-15111 | `I::test_sair_da_comissao_encerra_a_conferencia_com_trilha` |
| FR-15112 | `I::test_o_processo_sem_presidencia_pede_a_comissao` |
| FR-15113 | `I::test_a_etapa_impedida_leva_a_comissao` |
| FR-15114 | `I::test_o_membro_antigo_sem_conta_aparece_como_tal`; a avaliação parada, pelos da FR-15101, que são derivação |
| FR-15115 | `I::test_incluir_em_lote_confirma_o_que_fez` |
| FR-15116 | `I::test_dois_atos_da_mesma_etapa_sao_duas_linhas` |
| SC-8203 | `backend/tests/performance/test_comissao_em_escala.py` |
