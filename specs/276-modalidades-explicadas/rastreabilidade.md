# Rastreabilidade da 276

`M` é `backend/tests/integration/portal/test_modalidades_explicadas.py`; `N`, `backend/tests/navegador/test_jornada_das_modalidades.py`; `E`, `backend/tests/interface/test_explicacao_da_modalidade.py`.

| Requisito | Prova |
|---|---|
| FR-18100, FR-18102 | `M::test_cada_modalidade_diz_para_quem_e_e_nada_vem_marcado`, `M::test_sem_explicacao_aparece_so_o_nome` |
| FR-18101 | `M::test_cada_modalidade_diz_para_quem_e_e_nada_vem_marcado`, `M::test_sem_ampla_na_vaga_nao_se_promete_a_ampla` |
| FR-18103 | `M::test_onde_a_ampla_ja_vinha_marcada_continua`, `M::test_sem_escolher_nao_se_avanca`, `backend/tests/integration/inscricoes/test_ampla_sem_modalidade.py` |
| FR-18104 | `M::test_guardar_a_escolha_volta_ao_mesmo_ponto_e_diz_ali`, `N::test_tocar_no_cartao_guarda_e_a_pessoa_continua_ali`, `N::test_corrigir_depressa_a_escolha_fica_com_a_ultima`, `N::test_a_recusa_do_telefone_depois_de_escolher_fica_na_tela` |
| FR-18105 | `M::test_a_revisao_destaca_a_escolha_e_a_consequencia`, `M::test_a_revisao_da_ampla_ja_marcada_tambem_diz_a_consequencia`, `M::test_a_vaga_de_modalidade_unica_nao_fala_de_consequencia`, `N::test_a_revisao_mostra_a_escolha_e_a_consequencia`, `M::test_a_ampla_que_o_perfil_nao_apontou_nao_vira_reserva` |
| FR-18106 | `E::test_a_elaboracao_oferece_a_explicacao_e_a_revisao_diz_qual_falta`, `backend/tests/interface/test_round_trip_do_rascunho.py`, `backend/tests/interface/test_retificar_modalidade.py` |
| FR-18107, SC-11100 | `backend/processo_seletivo/portal/templates/portal/inscricao.html`, sem campo além da modalidade, e nenhuma migration |
| UX-6600 | `N::test_tocar_no_cartao_guarda_e_a_pessoa_continua_ali` |
| UX-6601 | `N::test_pelas_setas_se_percorrem_todas_e_so_a_ultima_se_guarda`, `N::test_das_setas_direto_para_revisar_num_clique_so` |
