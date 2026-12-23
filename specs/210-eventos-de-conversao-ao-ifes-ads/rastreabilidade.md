# Rastreabilidade: Envio dos eventos de conversão ao ifes-ads

Requisito → desenho → tarefa → prova.

- `INS` = `integration/integracao_ifes_ads/test_inscricao_e_edital.py`; `ENT` = `integration/integracao_ifes_ads/test_entrega.py`
- `CON` = `integration/integracao_ifes_ads/test_convocacao.py`; `CCR` = `integration/integracao_ifes_ads/test_concorrencia.py`
- `DOM` = `unit/integracao_ifes_ads/test_dominio.py`; `CLI` = `unit/integracao_ifes_ads/test_cliente_e_configuracao.py`
- `PON` = `test_integracao_ifes_ads_e_ponta.py`; `PRD` = `test_configuracao_producao.py`
- `PRM` = `integration/test_database_permissions.py`; `HOM` = `seguranca/test_homologacao_preservada.py`

Os caminhos são de `backend/tests/`. `D-` é do [research](research.md); "contrato" é [contracts/ifes-ads-eventos.md](contracts/ifes-ads-eventos.md).

| Requisito | Desenho | Tarefa | Prova |
|---|---|---|---|
| FR-11400 | D-001, D-002, D-013 | T010, T022, T048 | INS (`os_atos_nao_chamam_o_ifes_ads`, `com_o_ifes_ads_fora_do_ar_o_ato_conclui`), PON |
| FR-11401 | D-002, D-003 | T010, T022 | INS (`a_execucao_so_le_as_tabelas_dos_atos`) |
| FR-11402 | D-001 | T022, T044 | CCR |
| FR-11403 | D-008, D-009 | T020, T022 | ENT (`o_tempo_esgotado`, `o_teto_de_quantidade`, `o_teto_de_tempo`) |
| FR-11404 | D-003 | T010, T011, T042 | INS (inclusive `a_retificacao_futura_de_edital_cancelado_nao_o_reabre`), CON |
| FR-11405 | D-003 | T010 | CON (`a_correcao_da_convocacao_nao_gera_convocada`, `para_regularizar`) |
| FR-11406 | D-003, D-012 | T010 | INS (`ato_anterior_ao_marco_nunca_gera_evento`) |
| FR-11407 | D-003 | T010 | por construção: a descoberta não filtra edital, e o GPS não conhece campanha; INS envia editais sem campanha |
| FR-11408 | contrato, D-004 | T011 | INS e CON (chaves exatas de cada corpo) |
| FR-11409 | D-004 | T009, T011 | DOM (e-mails), INS (`a_inscricao_enviada_chega_com_o_cpf_e_os_emails`, `os_emails_sao_os_confirmados`) |
| FR-11410 | contrato | T011 | INS e CON (chaves exatas; `candidato` só na inscrição enviada) |
| FR-11411 | contrato | T007 | DOM (tabela do desfecho), CON |
| FR-11412 | D-005 | T006 | DOM (`o_mesmo_ato_da_sempre_o_mesmo_id_evento`), ENT (mesmo `id_evento` nas tentativas) |
| FR-11413 | D-004 | T011 | INS (`o_conteudo_nao_e_guardado`) |
| FR-11414 | contrato, D-008 | T020, T021 | CLI (assinatura conferida com a fórmula da H17), ENT (`a_assinatura_errada_e_recusada`) |
| FR-11415 | D-007 | T020 | CLI (tabela de respostas), ENT (a tabela pelo fio) |
| FR-11416 | D-006, D-014 | T008, T022, T024 | DOM (escada e prazo), ENT (`espera_o_degrau`, `expira_e_alerta`) |
| FR-11417 | D-001 | T022 | ENT (`a_tentativa_interrompida_volta_a_fila`) |
| FR-11418 | D-009 | T022 | ENT (`o_evento_em_falha_nao_segura_os_seguintes`, `a_excecao_inesperada_num_evento_nao_segura_a_fila`), CON (ordem) |
| FR-11419 | data-model | T003, T004, T005 | ENT (ORM e gatilho), PRM, HOM |
| FR-11420 | D-007 | T022, T047 | ENT (`cpf_e_email_nao_ficam_no_registro_nem_no_log`) |
| FR-11421 | D-011 | T021, T032 | INS (`desligada_nada_se_envia_e_nada_se_perde`), CLI, PRD |
| FR-11422 | D-011 | T021, T032 | INS (`o_comando_incompleto_recusa_nomeando_o_item`), CLI, PRD |
| FR-11423 | D-010 | T022, T023, T046 | ENT (alertas, `a_pendencia_antiga_alerta_uma_vez_por_dia`) |
| FR-11424 | D-013 | T030 | ENT (`a_situacao_mostra_totais_pendente_e_falhas`, `o_evento_sem_resultado_e_pendente_na_situacao_e_no_alerta`) |
| FR-11425 | D-006, D-013 | T031 | ENT (liberação, prazo recomeçado, liberação recusada) |
| FR-11426 | spec | — | fora do código: a finalidade vai ao encarregado de dados (quickstart, §1); a minimização é FR-11409 e FR-11410 |
| FR-11427 | spec | — | fora do GPS: a política de privacidade do Ifes; a integração não liga antes dela (quickstart, §1; guia de implantação) |
| SC-5200 | D-002 | T045 | INS (`com_o_ifes_ads_fora_do_ar_o_ato_conclui`). A medida de tempo de 30 envios fica para a homologação (T053) |
| SC-5201 | D-009 | T022 | ENT (entrega na primeira execução); a taxa real, na homologação (T053) |
| SC-5202 | D-009, D-014 | T024, T045a | ENT (`a_volta_do_ifes_ads_acaba_com_a_espera`, `a_sonda_tenta_o_mais_antigo`, `so_a_falha_de_quando_o_destino_estava_fora_acaba_com_a_volta`) |
| SC-5203 | D-007 | T047 | ENT (`cpf_e_email_nao_ficam_no_registro_nem_no_log`) |
| SC-5204 | quickstart, §6 | T053 | pendente: a homologação no CEF-GPS. O teste local de ponta a ponta com a H17 (quickstart, §7: funil, resiliência e conferência) passou em 23/12/2026 |
| SC-5205 | D-010 | T022, T023 | ENT (`cada_resposta_e_classificada_e_alerta_quando_deve`) |
