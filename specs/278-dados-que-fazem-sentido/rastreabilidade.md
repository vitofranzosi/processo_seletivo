# Rastreabilidade da 278

`T` é `backend/tests/integration/portal/test_dados_exigidos_pelo_edital.py`.

| Requisito | Prova |
|---|---|
| FR-18300, SC-11300 | `T::test_o_valor_impossivel_nao_se_guarda_nem_apaga_o_anterior`, `T::test_os_extremos_valem` |
| FR-18301 | `T::test_o_valor_impossivel_nao_se_guarda_nem_apaga_o_anterior`, `T::test_sem_o_dado_o_envio_e_recusado_registrado_e_nada_congela` |
| FR-18302 | `T::test_os_extremos_valem`, `T::test_a_data_futura_passa` |
| FR-18303, SC-11301 | `T::test_o_envio_congela_o_do_rascunho_e_o_esvazia`, `T::test_sem_dado_exigido_a_conferencia_nao_fala_deles` |
| UX-6800 | `T::test_a_pagina_diz_os_limites_de_cada_campo` |
