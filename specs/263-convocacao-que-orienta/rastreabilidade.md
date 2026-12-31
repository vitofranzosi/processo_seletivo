# Rastreabilidade: A Convocação que orienta sem repetir (263)

`U` é `backend/tests/unit/interface/test_agora_na_convocacao.py`; `T`, `backend/tests/interface/test_agora_na_convocacao.py`; `Q`, `backend/tests/interface/test_quadro_do_atendimento.py`; `C`, `backend/tests/integration/treinamento/test_convocacao_pelas_perguntas.py`.

| Requisito | Teste |
|---|---|
| FR-16700, FR-16701 | `U::test_a_situacao_em_uma_frase`, `U::test_quem_encerrou_sem_ocupar_nao_conta_entre_as_convocadas`, `U::test_a_frase_nao_atribui_a_suplente_o_prazo_de_outra` |
| FR-16702 | `U::test_a_vaga_disponivel_diz_a_causa_so_quando_ela_esta_comprovada`, `T::test_outro_desfecho_nao_vira_desistencia` |
| FR-16703 | `C::test_c10`, `T::test_a_apuracao_obsoleta_fica_a_vista_com_a_causa_e_a_saida` |
| FR-16704 | `U::test_a_unica_acao_com_formulario_aqui_ocupa_o_lugar_principal`, `U::test_o_formulario_nao_esconde_o_que_esta_parado`, `T::test_da_primeira_chamada_a_vaga_confirmada`, `T::test_a_pendencia_de_quem_ja_saiu_nao_tira_o_formulario_do_lugar` |
| FR-16705, FR-16709 | `T::test_a_convocacao_individual_fora_da_ordem_continua_a_mao`, `T::test_a_secao_pedida_no_endereco_vem_aberta` |
| FR-16706 | `U::test_quem_nao_pratica_le_com_quem_esta_o_ato`, `T::test_quem_so_confere_documentos_tem_so_a_conferencia`, `T::test_a_auditoria_le_e_nada_lhe_e_oferecido`, `T::test_a_apuracao_obsoleta_e_dita_a_quem_so_le` |
| FR-16707, SC-9702 | `T::conferir`, em cada cenário do arquivo; `U::test_a_vaga_sem_ninguem_a_chamar_diz_o_ato_ou_por_que_nao_ha`, `T::test_com_a_etapa_governada_em_aberto_nao_se_pede_outra_faixa` |
| FR-16708 | `T::test_a_convocacao_individual_fora_da_ordem_continua_a_mao`, `backend/tests/interface/test_depois_da_vaga.py`, `backend/tests/interface/test_publicacao_de_convocados.py` |
| FR-16710 | `Q::test_cada_pessoa_esta_em_um_grupo_e_a_soma_e_a_das_convocadas`, `T::test_o_filtro_por_passo_tem_volta`, `T::test_sessenta_convocadas_para_sessenta_vagas` |
| UX-5200 | `C::test_c10` |
| UX-5201 | `T::conferir`, que compara os nomes; `U::test_suplente_so_quem_e_suplente` |
| UX-5202 | `U::test_so_a_acao_que_age_no_clique_diz_agora`, `backend/tests/interface/test_telas_de_resultado_e_atos.py` |
| UX-5203 | `T::test_a_convocacao_individual_fora_da_ordem_continua_a_mao` |
| SC-9700, SC-9701, SC-9703, SC-9704 | Medidos em [estado.md](estado.md) |
