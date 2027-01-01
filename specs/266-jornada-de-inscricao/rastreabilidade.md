# Rastreabilidade da 266

`J` é `backend/tests/integration/jornada_de_inscricao/test_jornada.py`; `R`, `backend/tests/interface/test_jornada_no_relatorio.py`; `N`, `backend/tests/navegador/test_jornada_de_inscricao.py`; `P`, `backend/tests/performance/test_jornada_de_inscricao.py`; `Q`, `prova/`.

| Requisito | Prova |
|---|---|
| FR-17000 | `J::test_o_clique_repetido_e_o_codigo_reenviado_nao_somam`, `J::test_endereco_inventado_nao_e_jornada`, `J::test_o_clique_depois_do_prazo_nao_e_jornada`, `J::test_a_sessao_guarda_no_maximo_vinte_vagas` |
| FR-17001 | `J::test_o_codigo_barrado_pelo_limite_nao_apaga_que_o_email_foi_informado`, `J::test_cada_etapa_conta_quem_chegou_a_ela`, `J::test_a_segunda_vaga_clicada_antes_de_entrar_nao_ganha_etapa_que_nao_fez` |
| FR-17002 | `J::test_a_vaga_clicada_antes_de_entrar_por_outra_foi_dispensada`, `J::test_a_etapa_dispensada_nao_e_dita_como_feita` |
| FR-17003 | `J::test_os_tres_comecos`, `J::test_quem_entrou_sem_vaga_e_logo_escolheu_ainda_e_primeiro_acesso` |
| FR-17004, SC-10002 | `J::test_com_a_tabela_travada_a_pessoa_segue_em_menos_de_um_segundo`, `J::test_a_falha_ao_gravar_nao_chega_a_pessoa_e_aparece_na_cobertura` |
| FR-17005 | `J::test_o_computador_compartilhado_comeca_outra_jornada_depois_do_sair` |
| FR-17006 | `backend/tests/integration/portal/test_leitura_sem_escrita.py`, e as colunas de `models.py` |
| FR-17007 | `J::test_o_registro_da_falha_nao_repete_dado` |
| FR-17008 | `J::test_a_falha_ao_gravar_nao_chega_a_pessoa_e_aparece_na_cobertura` |
| FR-17009 | `J::test_o_laboratorio_a_segunda_pessoa_nao_apaga_a_primeira`, `J::test_trocar_o_email_da_conta_nao_separa_os_aparelhos`, `J::test_a_conta_vazia_descartada_leva_a_jornada_para_a_que_fica`, `J::test_quem_troca_de_aparelho_depois_do_email_e_a_mesma_jornada`, `J::test_quem_troca_antes_do_email_conta_duas_e_isso_e_sabido`, `J::test_cancelar_e_refazer_e_uma_jornada_so` |
| FR-17010 | `J::test_cancelar_e_refazer_e_uma_jornada_so` |
| FR-17011 | `R::test_sem_medicao_bastante_a_taxa_nao_se_calcula` |
| FR-17020 | `J::test_com_a_tabela_travada_a_pessoa_segue_em_menos_de_um_segundo`, `J::test_a_falha_ao_gravar_nao_chega_a_pessoa_e_aparece_na_cobertura` |
| FR-17021 | `R::test_com_todos_os_cliques_perdidos_nao_se_diz_que_ninguem_clicou`, `R::test_poucos_passos_perdidos_se_dizem_ao_lado_dos_numeros`, `R::test_muitos_passos_perdidos_tiram_a_taxa_ainda_com_cobertura_cheia` |
| FR-17012 | `J::test_o_banco_recusa_a_fechada_com_pessoa`, `J::test_fechar_nao_muda_numero_nenhum_e_nao_deixa_ligacao` |
| FR-17013 | `J::test_a_volta_na_mesma_sessao_adia_o_fechamento`, `J::test_quem_ainda_anda_nao_se_fecha`, `J::test_quem_volta_depois_de_fechada_comeca_outra` |
| FR-17014 | `J::test_o_rascunho_espera_o_fim_das_inscricoes`, `J::test_o_edital_que_ainda_recebe_segura_o_rascunho` |
| FR-17015, SC-10001 | `J::test_fechar_nao_muda_numero_nenhum_e_nao_deixa_ligacao`, `J::test_duas_limpezas_ao_mesmo_tempo_nao_contam_em_dobro`, `J::test_o_fechamento_que_cai_no_meio_nao_muda_nada` |
| FR-17016 | `J::test_a_limpeza_diaria_fecha`, com `PRAZO` em `fechamento.py` |
| FR-17017 | `J::test_desligada_nada_se_grava_e_a_jornada_segue`, `R::test_desligada_o_que_ja_se_mediu_continua` |
| FR-17018 | `backend/tests/test_configuracao_producao.py::test_a_jornada_de_inscricao_nasce_desligada_e_pede_a_resposta_do_encarregado` |
| FR-17019 | `backend/tests/test_jornada_e_ponta.py` |
| FR-17030 | `R::test_no_edital_cancelado_quem_interrompeu_foi_o_edital`, `R::test_suspensas_a_frase_e_a_da_retomada`, `R::test_encerradas_a_secao_diz_quanto_se_concluiu_e_onde_se_para`, `R::test_abertas_ninguem_parou`, `R::test_o_empate_diz_os_dois_pontos_e_tres_nenhum` |
| FR-17031, FR-17032 | `R::test_encerradas_a_secao_diz_quanto_se_concluiu_e_onde_se_para` |
| FR-17033 | `R::test_a_vaga_pequena_e_a_do_complemento_nao_se_detalham`, `R::test_o_edital_pequeno_so_diz_que_omite`, `R::test_o_grupo_pequeno_de_comeco_nao_aparece_nem_por_subtracao`, `R::test_o_perfil_retirado_entra_na_conta` |
| FR-17034 | `J::test_os_tres_tempos_e_a_retomada`, `R::test_a_duracao_em_palavras` |
| FR-17035 | `R::test_o_pdf_nao_le_nem_traz_a_jornada` |
| FR-17036 | `J::test_os_tres_tempos_e_a_retomada` |
| FR-17037 | `R::test_edital_de_antes_da_medicao_o_diz`, `R::test_desligada_e_sem_medicao_nao_ha_secao` |
| UX-5503 | `R::test_encerradas_a_secao_diz_quanto_se_concluiu_e_onde_se_para`, `R::test_os_tempos_dizem_o_que_sao_e_que_pausas_contam` |
| UX-5500, UX-5501, UX-5502 | `N::test_a_secao_cabe_e_as_barras_dizem_a_coluna`, `R::test_a_barra_leva_a_largura_em_atributo_e_com_ponto` |
| SC-10000 | `Q/prova_da_jornada.py` |
| SC-10003 | `P::test_ler_e_fechar_custam_o_mesmo_em_consultas`, `Q/prova_de_volume.py` |
| SC-10004 | `Q/prova_de_volume.py` |
