# Rastreabilidade da 271

`P` é `backend/tests/interface/test_jornada_com_poucas_inscricoes.py`; `R`, `backend/tests/interface/test_jornada_no_relatorio.py`; `C`, `backend/tests/integration/inscricoes/test_cancelamento_efeitos.py`; `N`, `backend/tests/navegador/test_jornada_de_inscricao.py`.

| Requisito | Prova |
|---|---|
| FR-17500 | `P::test_as_perdas_aparecem_e_os_cancelamentos_nao_mudam_a_pagina`, `P::test_com_pouca_gente_a_secao_so_diz_que_omite` |
| FR-17501, FR-17504 | `P::test_quatro_ativas_e_mais_de_cinco_concluidas_nao_viram_menos_de_cinco` |
| FR-17502, SC-10500 | `P::test_as_perdas_aparecem_e_os_cancelamentos_nao_mudam_a_pagina`, `P::test_em_nenhum_estado_a_pagina_denuncia_quem_cancelou`, `P::test_fechadas_as_jornadas_a_pagina_tambem_nao_denuncia`, `P::test_quem_cancelou_e_refaz_conta_como_quem_so_abriu` |
| FR-17503 | `P::test_as_perdas_aparecem_e_os_cancelamentos_nao_mudam_a_pagina` |
| FR-17505 | `P::test_o_pdf_tambem_nao_denuncia`, `P::test_antes_de_abrir_o_periodo_nao_se_fala_de_cancelamento`, `C::test_com_menos_de_cinco_inscricoes_o_relatorio_nao_diz_se_houve_cancelamento` |
| FR-17506 | `P::test_a_vaga_de_poucas_inscricoes_e_muita_desistencia_aparece`, `P::test_a_vaga_de_pouco_movimento_leva_outra_junto`, `R::test_a_vaga_pequena_que_perdeu_muita_gente_aparece`, `R::test_o_perfil_retirado_entra_na_conta` |
| FR-17507 | `P::test_sem_cobertura_as_perdidas_de_quem_vale_ainda_contam`, `P::test_a_cobertura_ruim_do_edital_pequeno_nao_diz_quantas` |
| UX-6000 | `N::test_a_secao_cabe_e_as_barras_dizem_a_coluna` |
| SC-10501 | `P::test_com_cinco_ativas_o_relatorio_volta_a_dizer_tudo` |
