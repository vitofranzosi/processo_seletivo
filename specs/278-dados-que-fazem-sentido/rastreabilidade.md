# Rastreabilidade da 278

`T` é `backend/tests/integration/portal/test_dados_exigidos_pelo_edital.py`.

| Requisito | Prova |
|---|---|
| FR-18300, SC-11300 | `T::test_o_valor_impossivel_nao_congela_e_nada_se_perde`, `T::test_os_extremos_valem` |
| FR-18301 | `T::test_o_valor_impossivel_nao_congela_e_nada_se_perde`, `T::test_a_recusa_fica_registrada_para_o_atendimento` |
| FR-18302 | `T::test_os_extremos_valem`, `T::test_a_data_futura_passa` |
| FR-18303, SC-11301 | `T::test_depois_do_envio_a_conferencia_mostra_o_que_foi_declarado`, `T::test_sem_dado_exigido_a_conferencia_nao_fala_deles` |
| UX-6800 | `T::test_a_pagina_diz_os_limites_e_que_sair_perde` |
