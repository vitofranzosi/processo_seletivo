# Rastreabilidade: O Requerimento de Matrícula no setor da formalização

`rq` = `tests/integration/formalizacao/test_requerimento.py`; `dc` = `tests/unit/requerimentos/test_documento.py`; `qs` =
`tests/interface/test_quadro_do_setor.py`; `pa` = `tests/unit/publicacoes/test_conformidade_pdfa.py`. Caminhos a partir de
`backend/`.

| Requisito | Tarefa | Prova |
|---|---|---|
| FR-12310 | T010, T011, T020 | `rq::test_e_a_ultima_opcao_desmarcada_e_diz_o_que_leva`; `qs::test_o_requerimento_so_e_dito_onde_o_edital_o_pede` |
| FR-12311 | T010 | `rq::test_incluir_e_uma_versao_com_motivo_e_historico`; as recusas de quem não define são as da `117` |
| FR-12312 | T010, T020 | `rq::test_sem_inclui_lo_nada_muda_para_o_setor`, `::test_o_atalho_marca_os_documentos_e_nao_ele` |
| FR-12313 | T020 | `rq::test_e_a_ultima_opcao_desmarcada_e_diz_o_que_leva` |
| FR-12320 | T001, T002, T012 | `dc::test_traz_quem_e_o_que_declarou_e_quando` |
| FR-12321 | T001, T002 | `dc::test_nao_traz_os_tres_dados_e_diz_quais_sao`, `::test_os_campos_de_fora_existem` |
| FR-12322 | T001 | `dc::test_o_que_a_pessoa_nao_declarou_sai_como_nao_informado` |
| FR-12323 | T001 | `dc::test_o_mesmo_requerimento_da_sempre_o_mesmo_arquivo` |
| FR-12324 | T003, T012 | `pa`, com o exemplar `requerimento`; nada grava: a fonte devolve bytes em memória |
| FR-12330 | T012, T022 | `rq::test_o_setor_o_ve_baixa_e_a_trilha_do_edital_o_alcanca`, `::test_ninguem_mais_o_alcanca`, `::test_fora_da_definicao_o_endereco_nao_existe` |
| FR-12331 | T021, T022 | `rq::test_nenhum_dado_declarado_sai_do_pdf` |
| FR-12332 | T013, T021 | `rq::test_o_setor_o_ve_baixa_e_a_trilha_do_edital_o_alcanca`, `::test_o_pacote_o_traz_com_as_duas_relacoes_e_o_resumo` |
| FR-12333 | T012 | `rq::test_sem_envio_e_nao_apresentado_e_a_pessoa_sai_no_pacote` |
| FR-12334 | T013 | `rq::test_o_pacote_o_traz_com_as_duas_relacoes_e_o_resumo`; `dc::test_o_tamanho_previsto_cobre_o_real` |
| FR-12335 | T014 | `rq::test_atualizar_numa_chamada_nova_devolve_a_pessoa_com_a_razao`, `::test_incluir_depois_do_pacote_devolve_pela_definicao` |
| FR-12336 | T013 | `rq::test_o_resumo_da_verificacao_cobre_o_arquivo_gerado` |
| FR-12337 | T021 | `rq::test_sem_inclui_lo_nada_muda_para_o_setor`; `qs::test_a_exigencia_do_requerimento_sai_da_versao_mais_recente` |
| FR-12340 | T015, T022 | `rq::test_o_setor_o_ve_baixa_e_a_trilha_do_edital_o_alcanca`, `::test_nenhum_dado_declarado_sai_do_pdf` |
| SC-5960 | T022 | `rq::test_ninguem_mais_o_alcanca` |
| SC-5961 | T001, T022 | `dc::test_nao_traz_os_tres_dados_e_diz_quais_sao`; `rq::test_nenhum_dado_declarado_sai_do_pdf` |
| SC-5962 | T001 | `dc::test_o_mesmo_requerimento_da_sempre_o_mesmo_arquivo` |
| SC-5963 | T010 | `rq::test_sem_inclui_lo_nada_muda_para_o_setor` |
| SC-5964 | T031 | `rq::test_as_consultas_nao_crescem_com_as_pessoas`; a medida está em [verificacao.md](verificacao.md) |
| UX-3750, UX-3752 | T021 | `rq`, nos testes da página e do pacote |
| UX-3751 | T020 | `rq::test_e_a_ultima_opcao_desmarcada_e_diz_o_que_leva` |
