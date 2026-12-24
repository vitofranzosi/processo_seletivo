# Rastreabilidade: A organização do pacote da formalização

`cm` = `tests/unit/formalizacao/test_caminhos.py`; `rl` = `tests/unit/formalizacao/test_relacao.py`; `ex` = `tests/integration/formalizacao/test_exportacao.py`; `nv` =
`tests/navegador/test_jornada_da_formalizacao.py`. Caminhos a partir de `backend/`.

| Requisito | Tarefa | Prova |
|---|---|---|
| FR-12280 | T011, T012 | `ex::test_com_dois_perfis_cada_pessoa_fica_sob_o_seu` |
| FR-12281 | T011, T012, T014 | `cm::test_o_edital_de_um_perfil_so_nao_ganha_a_pasta_dele`; `ex::test_a_pessoa_unica_sai_na_mesma_pasta_do_pacote_de_todos`, `::test_pessoa_unica_completa_sai_num_clique` (Edital de um Perfil) |
| FR-12282 | T011 | `cm::test_a_pasta_traz_o_protocolo_inteiro_mesmo_com_o_nome_cortado`, `::test_homonimos_tem_pastas_diferentes` |
| FR-12283 | T011 | `cm::test_perfis_que_viram_a_mesma_pasta_recebem_sufixo_na_ordem_do_edital`, `::test_nenhuma_pasta_de_perfil_toma_o_nome_de_um_arquivo_da_raiz` |
| FR-12284 | T011, T013 | `cm::test_o_arquivo_diz_de_quem_e_e_o_que_e`, `::test_o_download_individual_usa_a_pessoa_e_o_documento`; `ex::test_o_download_avulso_diz_de_quem_e_e_o_que_e` |
| FR-12285 | T011 | `cm::test_sem_espaco_o_documento_cede_antes_e_nenhum_dos_dois_some`, `::test_dois_documentos_que_viram_o_mesmo_nome_recebem_sufixo_na_ordem_do_requisito`, `::test_o_sufixo_cabe_no_limite_mesmo_com_o_nome_longo` |
| FR-12290 | T010, T011 | `cm::test_nenhum_componente_carrega_separador_controle_ou_reservado`, `::test_o_emoji_que_o_windows_conta_em_dobro_nao_entra_no_nome` |
| FR-12291 | T011 | `cm::test_o_perfil_longo_conserva_o_fim_que_o_distingue` |
| FR-12292 | T011 | `cm::test_o_caminho_completo_cabe_no_windows_com_tudo_no_maximo` |
| FR-12293 | T010, T012 | `cm::test_nenhuma_entrada_sai_da_pasta_da_pessoa` |
| FR-12294 | T020 | `ex::test_completo_mostra_o_resultado_e_o_zip_tem_o_verificado`; `nv::test_cenario_a_define_verifica_completo_e_baixa` |
| FR-12295 | T021, T023 | `ex::test_a_relacao_e_para_trabalhar`, `::test_parcial_nomeia_os_excluidos_antes_do_download` |
| FR-12296 | T021 | `ex::test_a_relacao_e_para_trabalhar` (Álvaro antes de Zélia) |
| FR-12297 | T021 | `ex::test_o_sha256_de_cada_arquivo_e_do_pacote_confere`, `::test_parcial_nomeia_os_excluidos_antes_do_download` |
| FR-12298 | T001, T020 | `apoio.py` lê os dois com BOM e ponto e vírgula; `cm::test_a_celula_que_comecaria_uma_formula_ganha_apostrofo`; `capturas/` |
| FR-12299 | T021, T022 | `ex::test_nenhum_dos_dois_arquivos_traz_cpf_contato_ou_nome_original` |
| FR-12303 | T023, T024 | `rl::test_quem_ficou_de_fora_nao_tem_nenhum_check`, `::test_o_que_nao_se_pede_a_uma_pessoa_se_escreve`; `ex::test_a_relacao_escreve_o_que_falta`, `::test_parcial_nomeia_os_excluidos_antes_do_download` |
| FR-12304 | T023, T024 | `rl::test_os_da_inscricao_vem_antes_e_o_que_nao_se_aplica_a_ninguem_nao_vira_coluna`, `::test_dois_requisitos_de_mesmo_nome_dividem_a_coluna`, `::test_o_arquivo_da_inscricao_aproveitado_aponta_o_documento_em_que_saiu` |
| FR-12300 | T030 | `cm::test_o_nome_do_pacote_nao_tem_dado_pessoal_e_diz_parcial`, `::test_dois_pacotes_do_mesmo_minuto_tem_nomes_diferentes` |
| FR-12301 | T041 | `ex::test_duas_exportacoes_iguais_dao_entradas_identicas`, `::test_defasada_*` (seis casos) |
| FR-12302 | T012 | por desenho: `arquivos_da_pessoa` e `Pacote.acrescentar` não leem de onde o documento veio (D-006) |
| SC-5950 | T014, T044 | `ex::test_com_dois_perfis_cada_pessoa_fica_sob_o_seu`; `verificacao.md` |
| SC-5951 | T001, T044, T045 | `capturas/relacao-no-excel.jpg` |
| SC-5952 | T022 | `ex::test_o_sha256_de_cada_arquivo_e_do_pacote_confere` |
| SC-5953 | T010 | `cm` (nomes hostis nos três níveis) |
| SC-5954 | T030, T041 | `ex::test_duas_exportacoes_iguais_dao_entradas_identicas` |
| SC-5955 | — | **aberto**: é com pessoas (P-1) |
| UX-3745, UX-3746, UX-3747 | T021, T023 | `ex::test_a_relacao_e_para_trabalhar` |
