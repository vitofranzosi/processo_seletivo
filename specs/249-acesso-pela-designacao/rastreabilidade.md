# Rastreabilidade: Acesso pela designação (249)

`A` é `backend/tests/seguranca/test_acesso_pela_designacao.py`.

| Requisito | Teste |
|---|---|
| FR-15200, FR-15201, SC-8300 | `A::test_a_designada_entra_sem_papel_nenhum`, `::test_quem_avalia_chega_a_mesa_sem_papel` |
| FR-15202, SC-8303 | `A::test_o_acesso_termina_na_acao_seguinte_com_a_sessao_aberta`, `::test_sair_de_uma_comissao_nao_mexe_na_outra` |
| FR-15203, SC-8301 | `A::test_nenhuma_rota_abre_o_processo_alheio`, `::test_a_lista_e_a_agenda_mostram_so_os_dela`, `::test_a_comissao_nao_abre_o_que_nao_foi_publicado` |
| FR-15204 | `A::test_duas_unidades_sem_misturar` |
| FR-15205 | `A::test_a_entrada_diz_por_que_a_pessoa_entrou` |
| FR-15206 | `A::test_a_designada_entra_sem_papel_nenhum`, que confere o conjunto vazio de permissões |
| FR-15207 | `A::test_quem_pode_suspender`, `::test_quem_nao_gere_acessos_nao_suspende` |
| FR-15208, SC-8302 | `A::test_a_suspensao_corta_so_a_unidade`; `test_entrada_institucional.py::test_a_presidencia_nao_alcanca_quem_a_unidade_suspendeu` |
| FR-15209 | `A::test_o_registro_nao_se_altera_e_vai_a_trilha` |
| FR-15210 | `A::test_suspensa_nao_recebe_papel_nem_funcao` |
| FR-15211 | `A::test_suspender_e_reverter_pela_tela` |
| FR-15212 | `A::test_a_reversao_devolve_so_o_que_continua_vigente` |
| FR-15213 | `A::test_a_presidencia_suspensa_na_unidade_nao_conduz`; `interface/test_integridade_da_equipe.py::test_quem_faz_o_que_marca_quem_esta_suspenso` |
| FR-15214, FR-15215, FR-15216 | `A::test_a_tela_diz_por_que_cada_pessoa_entra`, `::test_suspender_e_reverter_pela_tela` |
| FR-15217 | `interface/test_integridade_da_equipe.py::test_as_telas_dizem_quem_nao_entra_e_quem_resolve` |
| FR-15218 | `integration/avaliacoes/test_aviso_da_programacao.py::test_quem_a_unidade_suspendeu_tambem_nao_recebe` |
| SC-8304 | `A::test_a_resolucao_continua_em_duas_consultas` |
