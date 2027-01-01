# Rastreabilidade da 272

`R` é `backend/tests/interface/test_jornada_no_relatorio.py`; `N`, `backend/tests/navegador/test_jornada_de_inscricao.py`; `P`, `backend/tests/interface/test_jornada_com_poucas_inscricoes.py`.

| Requisito | Prova |
|---|---|
| FR-17600, FR-17601, SC-10600 | `R::test_o_tempo_se_guarda_para_cima_e_a_partir_dos_segundos`, `R::test_as_faixas_dizem_quantas_chegaram_ao_envio` |
| FR-17602, FR-17603 | `R::test_as_faixas_dizem_quantas_chegaram_ao_envio`, `R::test_as_concluidas_sem_clique_ficam_fora_e_se_dizem`, `R::test_poucas_medidas_nao_viram_faixa`, `R::test_abertas_a_frase_diz_ate_agora` |
| FR-17604 | `R::test_as_faixas_dizem_quantas_chegaram_ao_envio`, `R::test_o_comeco_pequeno_tira_as_duas_colunas` |
| FR-17605 | `R::test_ate_abrir_o_formulario_continua_de_cinco_em_cinco` |
| FR-17606 | `R::test_a_metade_e_um_valor_medido`, `R::test_os_tempos_dizem_o_que_sao_e_que_pausas_contam` |
| UX-6100 | `N::test_a_secao_cabe_e_as_barras_dizem_a_coluna` |
