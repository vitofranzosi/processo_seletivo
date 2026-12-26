# Rastreabilidade: Lembretes e notificações da convocação (213)

Caminhos relativos a `backend/tests/`. Abreviações:

- `tx` = `unit/avisos/test_texto_do_lembrete.py` — o horário e os textos
- `lb` = `integration/avisos/test_lembrete_da_convocacao.py` — quem recebe, uma vez só, por SMTP local
- `cr` = `integration/avisos/test_comprovante_de_recebimento.py`
- `pd` = `integration/avisos/test_aviso_de_pendencia.py` — o que a `213` acresce à `134`
- `mc` = `integration/convocacao/test_mensagem_da_convocacao.py`
- `nv` = `navegador/test_jornada_do_lembrete.py`
- `nr` = `test_situacoes_de_mensagem.py` — a FR-084 da `010`

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-11700 | T006, T007 | `lb::test_uma_mensagem_a_quem_ainda_precisa_agir_e_nenhuma_repetida` |
| FR-11701 | T006 | `lb::test_na_mesma_chamada_so_recebe_quem_deve`, `test_so_o_requerimento_falta`, `test_so_o_condicional_falta_e_a_condicao_vai_junto` |
| FR-11702 | T006 | `lb::test_quem_nada_tem_a_fazer_nao_recebe`, `test_o_edital_encerrado_nao_para_o_lembrete`, `test_quem_foi_orientado_ao_balcao_le_a_lista_com_ressalva`, `test_sem_endereco_nada_se_grava`, `test_sem_comunicacao_o_prazo_nao_corre_e_ninguem_e_lembrado` |
| FR-11703 | T002, T008 | `lb::test_o_banco_recusa_o_segundo_lembrete_do_mesmo_vencimento`, `test_duas_execucoes_simultaneas_entregam_uma_mensagem`, `test_corrigido_com_o_mesmo_prazo_nao_repete` |
| FR-11704 | T005 | `tx::test_o_prazo_curto_nao_tem_lembrete`, `lb::test_no_dia_em_que_a_convocacao_chega_ninguem_e_lembrado`, `test_corrigir_so_o_texto_nao_e_comunicar_o_prazo_de_novo`, `lb::test_sem_vencimento_ou_com_prazo_curto_nao_ha_lembrete` |
| FR-11705 | T005 | `tx::test_vale_ate_doze_horas_antes_do_vencimento`, `lb::test_atrasado_vale_ate_doze_horas_antes` |
| FR-11706 | T006 | `lb::test_o_que_muda_entre_a_fila_e_o_envio_o_interrompe`, `test_o_que_falta_mudou_na_fila_e_o_seguinte_sai_certo` |
| FR-11707, FR-11708 | T005 | `tx::test_o_corpo_diz_o_que_falta_primeiro_e_nao_altera_o_prazo` |
| FR-11709 | T006 | `lb::test_uma_mensagem_a_quem_ainda_precisa_agir_e_nenhuma_repetida`, `test_o_historico_nomeia_o_lembrete_e_diz_que_e_do_sistema` |
| FR-11710 | T009 | `lb::test_a_pagina_da_pessoa_diz_antes_e_depois`, `test_a_pagina_diz_por_que_nao_ha_lembrete`; `nv` |
| FR-11720 | T010 | `cr::test_sai_so_no_ultimo_documento_e_diz_o_que_chegou`, `test_com_o_requerimento_so_quando_os_dois_chegam` |
| FR-11721 | T010 | `cr::test_corrigida_a_pendencia_sai_outro`, `test_os_dois_ultimos_ao_mesmo_tempo_dao_um_comprovante` |
| FR-11722 | T010 | `tx::test_o_comprovante_diz_o_que_chegou_e_que_ainda_se_vai_conferir` |
| FR-11723 | T011 | `cr::test_a_falha_do_comprovante_nao_desfaz_o_envio` |
| FR-11724 | — | a página da convocação, que já diz o recebido e a hora (D-011): `interface/test_jornada_do_convocado.py` |
| FR-11730 | T012 | `mc::test_a_corrigida_que_pede_envio_diz_que_o_ja_enviado_vale`, `test_com_documento_devolvido_a_corrigida_manda_enviar_de_novo`; na convocação publicada, já era da `214` |
| FR-11731 | T013 | `pd::test_o_que_nao_foi_enviado_vai_separado_do_que_se_corrige`, `test_enviar_outro_documento_nao_faz_perder_o_aviso` |
| FR-11732 | T013 | `lb::test_um_e_mail_por_dia_entre_o_aviso_da_comissao_e_o_lembrete` |
| FR-11740 | — | já é da `156`: `integration/avisos/test_aviso_do_desfecho.py`. O registro da renúncia não oferece o aviso |
| FR-11750, FR-11751 | T001, T003 | `nr::test_a_revisao_da_213_esta_na_norma_escrita` |
| FR-11752 | T002 | a fila é a da `066`: `nr::test_nenhum_modulo_envia_fora_das_situacoes_declaradas`; e o erro de um não a para: `lb::test_o_erro_na_releitura_de_um_nao_para_os_outros`, `test_os_que_dao_erro_nao_tomam_o_lugar_dos_outros`, `test_o_erro_de_uma_pessoa_nao_tira_o_lembrete_das_outras` |
| FR-11753 | T006, T010 | `lb::test_desligada_nada_se_grava_e_ligada_depois_nao_alcanca_o_passado`, `cr::test_com_os_avisos_desligados_nada_se_grava_nem_depois` |
| UX-3300 a UX-3302 | T005, T010 | `tx` |
| UX-3303 | T009 | `lb::test_a_convocacao_diz_quantas_pessoas_o_sistema_vai_lembrar` |
| SC-5500 a SC-5503 | T008, T011 | os de FR-11700 a FR-11722 |

## O que fica fora desta entrega

- **SC-5504** pede cinco leitores do comprovante, e só a equipe o cumpre.
- **O aviso da `134` por filtro** (a segunda metade da US5): o gesto continua do recorte inteiro, ou de uma
  pessoa. Escolher por filtro depende da Frente 2.
- **Q-LN-7**, ligar em produção o aviso do desfecho, continua com o usuário.
