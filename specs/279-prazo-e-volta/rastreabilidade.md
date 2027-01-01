# Rastreabilidade da 279

`E` é `backend/tests/navegador/test_jornada_do_envio.py`; `P` é `backend/tests/integration/portal/test_prazo_e_volta.py`; `A`, `backend/tests/authorization/test_idor_area.py`; `D`, `backend/tests/integration/portal/test_destino_da_convocacao.py`.

| Requisito | Prova |
|---|---|
| FR-18400, SC-11400 | `P::test_sem_sessao_entra_e_volta_ao_rascunho`, `P::test_sem_sessao_entra_e_volta_a_inscricao_enviada` |
| FR-18401 | `A::test_sem_sessao_nada_e_alcancavel` |
| FR-18402, SC-11401 | `P::test_sem_sessao_entra_e_volta_a_inscricao_enviada`, `D::TestOsDestinosHostis`, `P::test_destino_esquecido_por_outra_aba_nao_desvia_quem_corrige_os_dados` |
| FR-18403 | `P::test_enviar_sem_sessao_nao_envia_e_volta_a_revisao` |
| FR-18404, FR-18405 | `P::test_quem_preenche_le_ate_quando_pode_enviar`, `P::test_encerrado_o_prazo_nada_convida_a_enviar`, `P::test_suspensas_as_inscricoes_nada_convida_a_enviar`, `P::test_prorrogado_o_prazo_a_data_e_a_nova`, `P::test_no_limite_a_data_e_dita_e_a_revisao_nao_convida` |
| FR-18406 | `E::test_a_tela_diz_que_esta_enviando_e_o_segundo_toque_nao_manda_outro`, `E::test_sem_as_declaracoes_nada_se_diz_enviado` |
| UX-6900 | `P::test_com_outra_conta_a_recusa_diz_o_que_conferir`, `P::test_a_pista_do_email_so_aparece_onde_ela_e_verdade` |
