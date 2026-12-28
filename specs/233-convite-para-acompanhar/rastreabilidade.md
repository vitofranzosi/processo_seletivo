# Rastreabilidade: Convite para acompanhar as inscrições (233)

Caminhos relativos a `backend/tests/`. `convite` = `captacao/test_convites.py`; `js` = `javascript/central.test.js`; `nav` =
`navegador/test_central_de_captacao.py`.

| Requisito | Teste |
|---|---|
| FR-13500 | `convite::test_so_convida_quem_gere_a_comissao`, `convite::test_a_presidencia_convida_e_acompanha_so_os_editais_dela`, `convite::test_o_centro_do_edital_leva_ao_convite_quem_convida` |
| FR-13501 | `convite::test_o_mesmo_email_acompanha_varios_editais_num_painel_so`, `convite::test_o_mesmo_email_nao_e_convidado_duas_vezes_no_mesmo_edital` |
| FR-13502 | `convite::test_do_convite_ao_painel` |
| FR-13503 | `convite::test_do_convite_ao_painel`, `convite::test_o_email_que_nao_sai_nao_desfaz_o_convite_e_pode_ser_reenviado` |
| FR-13504 | `convite::test_do_convite_ao_painel`, `convite::test_o_link_encaminhado_nao_abre_e_o_codigo_vai_ao_convidado`, `convite::test_o_codigo_de_um_email_nao_entra_por_outro`, `convite::test_o_codigo_vale_pelo_link_de_qualquer_convite_do_mesmo_email`, `convite::test_depois_de_sete_dias_o_codigo_e_pedido_de_novo` |
| FR-13505 | `convite::test_retirar_vale_na_consulta_seguinte_e_so_naquele_edital`, `convite::test_retirado_e_reconvidado_o_aparelho_antigo_pede_outro_codigo` |
| FR-13506 | `convite::test_a_encerrada_continua_por_trinta_dias_e_so_para_quem_a_acompanha`, `js` (a encerrada) |
| FR-13507 | `convite::test_a_presidencia_convida_e_acompanha_so_os_editais_dela` |
| FR-13508 | `convite::test_do_convite_ao_painel`, `convite::test_sair_esquece_o_aparelho`, `nav::test_o_convidado_entra_pelo_celular` |
| FR-13509 | `convite::test_a_trilha_diz_quem_convidou_e_nao_leva_nome_nem_email`, `convite::test_o_email_que_nao_sai_nao_desfaz_o_convite_e_pode_ser_reenviado`, `convite::test_o_codigo_que_nao_sai_nao_leva_o_email_ao_log` |
| FR-13510 | `convite::test_o_centro_do_edital_leva_ao_convite_quem_convida` |
| SC-7003 | `nav::test_o_convidado_entra_pelo_celular` |
| SC-7004 | a leitura é a mesma da central, `captacao/leitura.py`, com outro filtro; `convite::test_a_encerrada_continua_por_trinta_dias_e_so_para_quem_a_acompanha` confere o total |
| EC-1 | `convite::test_o_email_que_nao_sai_nao_desfaz_o_convite_e_pode_ser_reenviado` |
| EC-2 | `convite::test_o_mesmo_email_nao_e_convidado_duas_vezes_no_mesmo_edital` |
| EC-3 | o fim é lido do Cronograma vigente (`convites.periodos`); a leitura da Retificação é a da `232`, `captacao/test_central.py::test_a_prorrogacao_aparece_na_leitura_seguinte` |
| EC-4 | `convite::test_o_edital_encerrado_sai_do_painel` |
| EC-5 | `convite::test_quem_tambem_e_da_gestao_ve_a_soma` |
| EC-7 | `convite::test_a_tela_nao_diz_que_enviou_o_codigo_que_nao_saiu`, `convite::test_o_codigo_ja_usado_nao_e_anunciado_de_novo` |
| EC-8 | `nav::test_o_periodo_cancelado_nao_diz_a_data_que_nao_chegou` |
| EC-6 | `convite::test_retirar_vale_na_consulta_seguinte_e_so_naquele_edital` |

## Capturas

[Quem acompanha](capturas/quem-acompanha.jpg), a tela de quem convida, e [o painel no celular](capturas/convidado-no-celular.jpg), do convidado. Os dados são de teste.
