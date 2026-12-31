# Rastreabilidade: Vários papéis numa operação (254)

`P` é `backend/tests/seguranca/test_papeis_da_pessoa.py`; `T`, `backend/tests/seguranca/test_telas_de_acesso.py`.

| Requisito | Teste |
|---|---|
| FR-15800 | `P::test_a_lista_tem_uma_linha_por_pessoa_e_se_le_por_papel` |
| FR-15801 | `P::test_inclui_e_retira_na_mesma_conferencia_e_nao_toca_o_que_fica`, `P::test_voltar_e_corrigir_conserva_as_marcas` |
| FR-15802 | `P::test_todo_papel_concedivel_esta_em_um_grupo_e_em_um_so` |
| FR-15803 | `P::test_inclui_e_retira_na_mesma_conferencia_e_nao_toca_o_que_fica` |
| FR-15804 | `P::test_tres_papeis_numa_operacao_com_um_vinculo_e_um_evento_para_cada`, `P::test_se_um_papel_e_recusado_nenhum_e_gravado` |
| FR-15805 | `P::test_o_papel_que_outra_pessoa_concedeu_no_meio_tempo_nao_e_retirado`, `P::test_duas_alteracoes_simultaneas_gravam_uma` |
| FR-15806 | `T::test_autoconcessao_montada_a_mao_e_recusada`, `T::test_sem_motivo_a_confirmacao_volta_e_nada_e_gravado`, `T::test_papel_de_acesso_pela_porta_da_unidade_e_recusado`, `T::test_a_unidade_do_formulario_so_confere_e_nao_decide`, `P::test_quem_esta_suspenso_na_unidade_nao_ganha_papel_mas_pode_perder` |
| FR-15807 | `P::test_a_conferencia_avisa_quando_a_pessoa_fecha_a_cadeia_do_edital` |
| SC-8800 | `backend/tests/navegador/test_jornadas_de_acesso.py`, e a medida em [estado.md](estado.md) |
