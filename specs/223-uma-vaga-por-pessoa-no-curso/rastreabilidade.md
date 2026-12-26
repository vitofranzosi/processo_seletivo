# Rastreabilidade: Uma vaga por pessoa no curso (223)

Caminhos relativos a `backend/tests/`. Abreviações:

- `ato` = `integration/convocacao/test_uma_vaga_por_pessoa.py`
- `tela` = `interface/test_uma_vaga_por_pessoa_na_tela.py`
- `ext` = `integration/ocupacao/test_acrescimo_no_perfil.py`; `ren` = `integration/convocacao/test_renuncia_concorrente.py`

| Requisito | Tarefa | Teste |
|---|---|---|
| FR-12500 | T004 | `ato::TestASegundaChamada::test_aceita_na_reserva_nao_e_chamada_pela_ampla`, `ato::TestASegundaChamada::test_com_a_outra_em_aberto_tambem_nao` |
| FR-12501 | T004 | `ato::TestASegundaChamada::test_com_a_outra_em_aberto_tambem_nao`, `ato::TestAFila::test_o_gesto_dos_titulares_para_nela`, `ato::TestASegundaChamada::test_a_chamada_para_regularizar_tambem_e_recusada`, `ext::TestAChamadaExterna::test_a_mesma_pessoa_noutro_recorte_e_recusada` |
| FR-12502 | T004 | `ato::TestASegundaChamada::test_a_correcao_do_par_antigo_continua_possivel` |
| FR-12503 | T004 | `ato::TestASegundaChamada::test_encerrada_a_outra_ela_volta_a_ser_chamada`, `ato::TestASegundaChamada::test_o_aceite_sucedido_deixa_de_impedir` |
| FR-12504 | T004 | `ato::TestASegundaChamada::test_aceita_na_reserva_nao_e_chamada_pela_ampla`, `ato::TestASegundaChamada::test_com_a_outra_em_aberto_tambem_nao` |
| FR-12505 | T004, T005 | `ato::TestASegundaChamada::test_a_conferencia_recusa_antes_do_botao`, `ato::TestAoMesmoTempo::test_duas_chamadas` |
| FR-12506 | T006 | `ato::test_o_gesto_alcanca_quem_vem_antes_e_para_na_impedida`, `ato::TestAFila::test_o_gesto_dos_titulares_para_nela`, `tela::test_o_gesto_dos_titulares_nao_a_oferece` |
| FR-12507 | T007 | `ato::TestAFila::test_ela_continua_na_fila_e_a_seguinte_pede_precedencia`, `ato::TestAFila::test_a_reabilitada_impedida_nao_segura_a_fila` |
| FR-12508 | T007 | `ato::TestAFila::test_ela_continua_na_fila_e_a_seguinte_pede_precedencia` |
| FR-12510 | T009, T010 | `ato::TestOSegundoAceite::test_do_par_antigo_so_um_aceite_se_registra`, `ato::TestAoMesmoTempo::test_dois_aceites` |
| FR-12511 | T009 | `ato::TestOSegundoAceite::test_nem_sucedendo_outro_desfecho` |
| FR-12512 | T009 | `ato::TestOSegundoAceite::test_os_outros_desfechos_continuam`; a desistência do par, nos casos da `208` |
| FR-12513 | T009 | `tela::test_do_par_antigo_o_segundo_aceite_nao_e_oferecido` |
| FR-12520 | T001 | sem migration nem escrita sobre o gravado; o par antigo se lê e se corrige em `ato::TestASegundaChamada::test_a_correcao_do_par_antigo_continua_possivel` |
| UX-3800 | T008 | `tela::test_a_fila_diz_a_situacao_e_o_seletor_nao_a_oferece`, `tela::test_quem_so_consulta_tambem_le_a_situacao` |
| UX-3801 | T008 | `tela::test_a_fila_diz_a_situacao_e_o_seletor_nao_a_oferece` |
| UX-3802 | T008 | `tela::test_a_frente_a_secao_ensina_a_chamar_a_seguinte` |
| UX-3803 | T008 | `tela::test_a_frente_a_secao_ensina_a_chamar_a_seguinte` |
| SC-6100 | T005, T010 | `ato::TestAoMesmoTempo`, `ren::test_renunciar_e_ser_convocada_por_outra_lista` |
| SC-6101 | T008 | `tela::test_a_frente_a_secao_ensina_a_chamar_a_seguinte` |
| SC-6102 | T001 | `ato::test_a_leitura_faz_as_mesmas_consultas_com_uma_ou_varias_pessoas` |
