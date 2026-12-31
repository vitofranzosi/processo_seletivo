# Rastreabilidade: A página do Processo, só com o que já se aplica (261)

`P` é `backend/tests/interface/test_pagina_do_processo.py`; `U`, `backend/tests/unit/interface/test_pagina_do_processo.py`; `S`, `backend/tests/interface/test_supervisao.py`; `C`, `backend/tests/seguranca/test_conceder_numa_pagina.py`; `N`, `backend/tests/navegador/test_jornada_da_pagina_do_processo.py`.

| Requisito | Teste |
|---|---|
| FR-16500 | `P::test_antes_da_publicacao_a_pagina_so_diz_o_que_ja_se_aplica`, `U::test_so_ha_o_que_acompanhar_depois_da_primeira_publicacao`, `U::test_o_processo_final_sem_nada_a_mostrar_diz_uma_frase` |
| FR-16501 | `P::test_antes_da_publicacao_a_pagina_so_diz_o_que_ja_se_aplica` |
| FR-16502 | `P::test_o_pulso_agregado_e_estado_do_topo` |
| FR-16503 | `P::test_publicado_o_edital_a_pagina_diz_que_a_lista_nao_e_tudo`, `S::test_sem_nenhuma_condicao_o_processo_tambem_declara_a_ausencia_em_uma_linha` |
| FR-16504 | `P::test_impedidos_sao_desabilitados_e_nomeiam_o_edital`, `P::test_os_atos_nao_estao_em_o_que_fazer_agora` |
| FR-16505 | `C::test_sem_ninguem_para_elaborar_a_pagina_diz_e_diz_a_quem_pedir`, `C::test_a_orientacao_acompanha_o_edital_ate_a_publicacao`, `C::test_varios_editais_na_mesma_etapa_pedem_uma_frase_so`, `C::test_quem_conduz_e_tem_o_ato_nao_le_a_propria_espera` |
| FR-16506 | `C::test_quem_enviou_e_homologou_nao_e_quem_publica` |
| UX-5000 | `P::test_os_marcos_ficam_ao_lado_do_trabalho`, `P::test_sem_marcos_a_pagina_tem_uma_coluna`, `N::test_no_estreito_a_atencao_vem_antes_dos_marcos` |
| UX-5001 | `C::test_sem_ninguem_para_elaborar_a_pagina_diz_e_diz_a_quem_pedir` |
| SC-9500 | Medida em [estado.md](estado.md) |
| SC-9501 | Conferida nos links das 17 combinações, em 31/12/2026 |
| SC-9502 | `N::test_nada_rola_de_lado` |
