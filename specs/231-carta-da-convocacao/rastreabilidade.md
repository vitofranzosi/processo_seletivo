# Rastreabilidade: A carta da convocação (231)

Caminhos relativos a `backend/tests/`. `texto` = `unit/avisos/test_carta_da_convocacao.py`; `tela` = `interface/test_carta_da_convocacao.py`;
`galeria` = `unit/test_apresentacao_dos_emails.py`; `nav` = `navegador/test_carta_da_convocacao_231.py`.

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-13300 | T002, T004 | `tela::test_a_especie_decide_a_carta_e_o_painel`, `tela::test_para_regularizar_nao_ha_carta_nem_painel`, `texto::test_a_correcao_vence_a_carta`, `unit/convocacao/test_escolha_da_mensagem.py::TestACadeia::test_quem_e_chamado_para_vaga_recebe_a_carta` |
| FR-13301 | T002 | `texto::test_a_ordem_da_carta` |
| FR-13302 | T002, T004 | `texto::test_so_o_primeiro_nome`, `tela::test_a_carta_sai_assinada_por_quem_assina_a_publicacao` |
| FR-13303 | T002, T004 | `tela::test_a_carta_sai_assinada_por_quem_assina_a_publicacao`, `tela::test_por_mensagem_individual_a_carta_e_assinada_pela_unidade`, `texto::test_sem_publicacao_assina_a_unidade` |
| FR-13304 | T002, T004 | `texto::test_a_chamada_seguinte_e_a_matricula`, `integration/convocacao/test_mensagem_da_convocacao.py::TestAsVariantes::test_a_ressalva_com_o_requerimento` |
| FR-13305 | T002 | `texto::test_nenhuma_carta_promete_elogia_ou_supoe_genero`, `test_vocabulario_da_convocacao.py` |
| FR-13306 | T003, T004 | `texto::test_o_html_da_carta_diz_tudo_o_que_o_texto_diz`, `galeria::test_o_html_nao_diz_nada_que_o_texto_nao_diga` |
| FR-13307 | T003 | `nav::test_nenhum_email_passa_da_largura_do_celular` |
| FR-13310 | T005 | `tela::test_o_painel_abre_a_pagina_e_o_prazo_vem_logo_abaixo` |
| FR-13311 | T005 | `tela::test_sem_painel_depois_de_responder_vencida_com_resultado_ou_nao_comunicada`, `tela::test_a_convocacao_corrigida_nao_tem_painel` |
| FR-13312 | T005 | `nav::test_o_painel_nao_tira_o_prazo_da_primeira_tela`, `navegador/test_jornada_do_atendimento.py::test_a_pagina_nas_quatro_larguras` |
| FR-13313 | T005 | `nav::test_o_painel_nao_tira_o_prazo_da_primeira_tela` |
| FR-13320 | T006 | `tela::test_a_carta_sai_assinada_por_quem_assina_a_publicacao`, `tela::test_com_os_avisos_desligados_nao_ha_email_para_ler` |
| FR-13321 | T007 | `tela::test_o_email_como_ele_chega_nao_grava_nada`, `nav::test_a_previa_abre_noutra_aba_e_a_conferencia_fica` |
| SC-6900 | T004 | `texto::test_as_duas_formas_dizem_a_mesma_carta` |
| SC-6901 | T008 | `nav::test_nenhum_email_passa_da_largura_do_celular`, `nav::test_o_prazo_da_carta_cabe_na_primeira_tela` |
| SC-6902 | T006 | `interface/test_conferencia_da_convocacao_215.py::test_o_resumo_responde_e_ha_um_botao_que_convoca` |

**Capturas:** [as quatro cartas](capturas/cartas.jpg), [a conferência](capturas/conferencia.jpg), [a prévia](capturas/previa.jpg) e o painel no
[computador](capturas/painel-1280.jpg) e no [celular](capturas/painel-375.jpg). A galeria inteira está em
[`doc/galeria-dos-emails`](../../doc/galeria-dos-emails/depois/index.html).

**Falta, e é humano:** ler a carta em Gmail, Outlook e no celular, em modo claro e escuro.
