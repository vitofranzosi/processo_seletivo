# Rastreabilidade: O contato do Edital (238)

Caminhos relativos a `backend/tests/`. `regra` = `unit/editais/test_contato_do_edital.py`; `jornada` = `integration/contato/test_contato_do_edital.py`;
`canal` = `integration/portal/test_saidas_e_falhas.py`.

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-14000, FR-14002, FR-14003, FR-14004 | T001 | `regra::test_o_contato_se_guarda_numa_forma_so`, `regra::test_e_mail_que_nao_e_um_endereco_so_e_recusado`, `regra::test_telefone_invalido_e_recusado_e_nao_corrigido`, `regra::test_a_marca_de_whatsapp_cai_sem_telefone` |
| FR-14001 | T003 | `jornada::test_criar_sem_e_mail_valido_nao_grava_nada`, `interface/test_processo.py::test_criar_processo_com_o_primeiro_edital` |
| FR-14005, FR-14013, FR-14021 | T004 | `interface/test_compor.py::test_identificacao_alterada_persiste_e_e_auditada`, `interface/test_compor.py::test_contato_invalido_e_recusado_junto_do_campo`, `jornada::test_o_rascunho_troca_o_contato_e_o_silencio_o_preserva` |
| FR-14006 | T001 | Por inspeção: não há campo de credencial no modelo nem nas telas |
| FR-14007 | T015 | `interface/test_reaproveitar.py::test_a_escolha_lista_a_origem_elegivel_e_a_copia_preenche_o_assistente` |
| FR-14008 | T015 | `test_sem_dado_pessoal_da_amostra.py`, `integration/test_seed_demo.py` |
| FR-14009 | T018 | `regra::test_o_contato_se_guarda_numa_forma_so`, `regra::test_horario_longo_demais_e_recusado`, `regra::test_horario_sem_e_mail_nao_entra_por_retificacao`, `jornada::test_o_horario_entra_e_sai_por_retificacao` |
| FR-14010, FR-14011, FR-14012, FR-14014 | T005 | `regra::test_o_item_e_a_linha_do_resumo`, `jornada::test_o_documento_traz_o_item_e_a_linha_do_resumo` |
| FR-14015, FR-14024, FR-14026 | T002, T005 | `regra::test_sem_contato_nao_ha_item_nem_linha`, `jornada::test_o_acervo_sem_contato_fica_como_estava`, `integration/publicacoes/test_elevacao_de_versao.py` |
| FR-14016 | T004 | Por construção: o item sai do dado, e nenhuma tela o edita |
| FR-14017 | T007 | `regra::test_o_contato_escrito_no_texto_adverte_e_nao_impede` |
| FR-14018 | T014 | `integration/editais/test_atendimento_nos_modelos_do_gps.py::test_a_versao_anterior_fica_e_so_muda_o_que_o_registro_diz`, `modelos_de_referencia/` |
| FR-14020 | T002 | `contract/test_mutabilidade.py`, `contract/test_forma_publicada.py` |
| FR-14022, FR-14025 | T008, T018 | `jornada::test_a_retificacao_troca_e_o_documento_publicado_nao_muda`, `jornada::test_o_acervo_declara_o_contato_por_retificacao`, `jornada::test_o_e_mail_declarado_nao_se_apaga`, `regra::test_telefone_sem_e_mail_nao_entra_por_retificacao`, `jornada::test_o_horario_entra_e_sai_por_retificacao` |
| FR-14023 | T007 | `regra::test_a_falta_so_impede_a_publicacao`, `jornada::test_a_publicacao_recusa_o_edital_sem_contato` |
| FR-14030, FR-14031, FR-14032, FR-14035 | T009 | `regra::test_a_resposta_vai_ao_contato_ou_a_quem_envia`, `jornada::test_a_resposta_vai_ao_contato_do_edital_e_a_dos_demais_a_quem_envia` |
| FR-14033 | T009 | `integration/avisos/test_despacho.py::test_a_resposta_vai_ao_contato_em_vigor_na_hora_do_envio` |
| FR-14034 | T009 | `test_situacoes_de_mensagem.py::test_todo_remetente_diz_a_quem_se_responde`, `captacao/test_convites.py::test_do_convite_ao_painel` (o convite da `233`) |
| FR-14036 | T009 | Sem mudança de código: os casos do correio de homologação já existentes |
| FR-14040, FR-14043 | T010 | `jornada::test_a_resposta_vai_ao_contato_do_edital_e_a_dos_demais_a_quem_envia`, `integration/avisos/test_despacho.py::test_a_resposta_vai_ao_contato_em_vigor_na_hora_do_envio` |
| FR-14041, FR-14042 | T010 | `jornada::test_o_canal_e_o_do_edital_senao_o_da_unidade`, `interface/test_portal_atendimento.py::test_o_contato_e_link_quando_ha_canal` |
| FR-14044 | T006 | `jornada::test_a_pagina_publica_mostra_o_contato_vigente` |
| FR-14045 | T013 | `unit/duvidas/test_canal.py::test_o_contato_declarado_e_o_primeiro_canal_e_o_texto_diferente_diverge` |
| FR-14050 | T012 | `test_configuracao_producao.py::test_o_canal_de_atendimento_deixou_de_ser_configuracao` |
| FR-14051, FR-14052 | T011 | `canal`, `jornada::test_antes_de_provar_quem_e_so_o_destino_conta` |
| FR-14053 | T012 | `authorization/test_administrar_unidades.py`, `interface/test_telas_de_unidades.py` |
| FR-14054 | T012 | `jornada::test_o_diagnostico_acusa_a_unidade_ativa_sem_canal` |
| FR-14055 | T010, T011 | `unit/convocacao/test_mensagem.py`, `canal::test_sem_atendimento_declarado_a_frase_generica_e_o_que_sobra` |
| UX-4100, UX-4102 | T003, T004 | `interface/test_processo.py::test_criar_processo_com_o_primeiro_edital`, `interface/test_compor.py::test_contato_invalido_e_recusado_junto_do_campo` |
| UX-4101 | T004 | `interface/test_compor.py::test_identificacao_alterada_persiste_e_e_auditada` (o servidor), `javascript/telefone.test.js` (a máscara) |
| UX-4103 | T006 | `jornada::test_a_pagina_da_gestao_diz_o_contato_e_como_ele_muda` |
| SC-7400, SC-7403, SC-7404 | T009 | `jornada::test_a_resposta_vai_ao_contato_do_edital_e_a_dos_demais_a_quem_envia`, `test_situacoes_de_mensagem.py::test_todo_remetente_diz_a_quem_se_responde` |
| SC-7401 | T003, T007 | `jornada::test_criar_sem_e_mail_valido_nao_grava_nada`, `jornada::test_a_publicacao_recusa_o_edital_sem_contato` |
| SC-7402 | T004, T005, T006 | `regra::test_o_item_e_a_linha_do_resumo`, `jornada::test_a_pagina_publica_mostra_o_contato_vigente`; prévia, papel e página leem a mesma regra |
| SC-7405 | T002 | `jornada::test_a_retificacao_troca_e_o_documento_publicado_nao_muda` |
| SC-7406, SC-7408 | T010 | `jornada::test_o_canal_e_o_do_edital_senao_o_da_unidade` |
| SC-7407 | — | Humano, na homologação: conferido em 29/12/2026 (abaixo) |
| SC-7409 | T011, T012 | `test_configuracao_producao.py::test_o_canal_de_atendimento_deixou_de_ser_configuracao`, `canal` |

**Conferência humana:** o SC-7407. O usuário respondeu a uma mensagem real da homologação e a resposta saiu endereçada ao contato do Edital,
conforme informou em 29/12/2026. É também o que prova que o servidor institucional aceita `Reply-To` diferente do `From`.

**Antes de atualizar cada ambiente:** o canal de atendimento do Cefor, na tela Unidades.
