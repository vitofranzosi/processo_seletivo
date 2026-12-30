# Rastreabilidade: A base de CEP vem com o sistema (245)

Caminhos relativos a `backend/tests/`. `base` é `integration/requerimentos/test_base_de_cep.py`.

| Requisito | Teste |
|---|---|
| FR-14700, SC-8000 | `base::test_responde_sem_banco_e_sem_carga` |
| FR-14701 | `base::test_a_base_inteira_esta_ali_na_forma_esperada` |
| FR-14702 | `integration/diagnostico/test_sondas.py::test_a_base_de_cep_ausente_ou_ilegivel_e_falha`, `::test_a_base_de_cep_responde_sem_ninguem_ter_carregado_nada` |
| FR-14703 | `base::test_nao_sobrou_tabela_nem_comando_nem_temporizador` |
| FR-14704 | `base::test_o_gerador_da_o_mesmo_arquivo_para_os_mesmos_dados` |
| FR-14705, FR-14706 | `base::test_base_ilegivel_nao_impede_e_o_log_nao_leva_o_cep`; `integration/requerimentos/test_cep.py::TestBaseVazia` |
