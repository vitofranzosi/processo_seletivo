# Rastreabilidade: O recurso do marco em duas respostas

Cada requisito e a prova dele. Os arquivos de teste estão em `backend/tests/`; os nomes curtos são:

- **obrigatório** — `unit/editais/test_recurso_do_marco_obrigatorio.py`
- **cartão** — `interface/test_janela_no_assistente.py`
- **linha** — `javascript/classificacao.test.js`
- **revisão** — `unit/interface/test_revisao.py`
- **nasce** — `unit/publicacoes/test_janela_que_nasce.py`
- **API** — `integration/publicacoes/test_janela_que_nasce_pela_api.py`
- **tela da Retificação** — `interface/test_retificar_janela_recursal.py`
- **janela** — `integration/recursos/test_janela.py`
- **nascida** — `integration/recursos/test_janela_nascida_por_retificacao.py`
- **convergência** — `integration/recursos/test_convergencia.py`
- **definitivo** — `integration/divulgacao/test_definitividade.py`
- **condução** — `interface/test_conducao_do_marco.py` e `acceptance/test_us_publicacao_de_resultado.py`
- **matriz** — `integration/recursos/test_matriz_do_recurso_por_sorteio.py`
- **encerramento** — `unit/processos/test_pendencias_do_edital.py`
- **semeia** — `unit/editais/test_quem_semeia_responde_o_recurso.py`
- **modelos** — `integration/editais/test_modelos_de_referencia.py`

| Requisito | Prova |
|---|---|
| FR-11300 | cartão, `test_a_tela_oferece_duas_respostas_e_a_terceira_saiu` |
| FR-11301 | cartão, `test_nenhuma_resposta_vem_marcada_no_marco_que_ainda_nao_respondeu`, `test_a_resposta_gravada_volta_marcada_ao_reabrir` e `test_a_falta_de_resposta_volta_como_falta_e_nunca_como_negativa` |
| FR-11302 | cartão, `test_a_pergunta_esta_a_vista_e_marcada_como_obrigatoria` |
| FR-11303 | cartão, `test_cada_resposta_diz_a_consequencia_em_linguagem_simples` |
| FR-11304 | cartão, `test_o_prazo_mora_sob_a_resposta_que_o_pede_e_a_unidade_nao_e_pergunta` e `test_a_declaracao_positiva_carrega_o_prazo` |
| FR-11305 | cartão, `test_sem_resposta_o_rascunho_grava_e_o_marco_fica_sem_resposta` e `test_o_marco_sem_resposta_e_pendencia_da_etapa_com_o_nome_dele`; obrigatório, `test_a_gravacao_do_rascunho_admite_a_falta_de_resposta` |
| FR-11306 | linha, "o marco sem resposta diz que falta responder, e nunca leva o prazo"; cartão, `test_a_visao_do_conjunto_recebe_a_frase_de_cada_resposta` |
| FR-11307 | cartão, `test_o_cartao_nao_ganha_texto_de_ajuda_visivel` |
| FR-11308 | cartão, `test_a_negativa_nao_grava_o_prazo_digitado_antes_da_troca` e `test_sem_resposta_o_rascunho_grava_e_o_marco_fica_sem_resposta` |
| FR-11309 | revisão, `test_o_marco_de_pontuacao_mostra_a_combinacao_e_nao_o_sorteio` |
| FR-11310 | obrigatório, `test_o_marco_que_cala_e_impeditivo_com_codigo_proprio`, `test_a_recusa_nomeia_o_marco_e_o_perfil_e_diz_onde_resolver` e `test_ha_um_impeditivo_por_marco_que_cala`; cartão, `test_a_pendencia_leva_a_pergunta_daquele_marco_na_etapa_e_na_revisao` |
| FR-11311 | API, `test_o_edital_com_marco_que_cala_nao_publica`; cartão, a pendência da etapa |
| FR-11312 | obrigatório, os dois atos; API, `test_a_retificacao_que_nao_declara_o_recurso_do_marco_calado_e_recusada` e `test_a_retificacao_nao_apaga_a_resposta_publicada`; tela da Retificação, `test_a_retificacao_que_deixa_o_marco_calado_e_recusada_e_diz_por_que` |
| FR-11313 | nasce, `test_a_declaracao_nasce_com_qualquer_das_duas_respostas` e `test_a_guarda_que_recusava_a_negativa_que_nasce_saiu`; API, `test_a_declaracao_nasce_com_qualquer_das_duas_respostas`; tela da Retificação, `test_sem_resposta_a_tela_oferece_a_resposta_e_o_prazo` e `test_a_declaracao_nascida_pela_tela_e_gravada_com_qualquer_das_duas_respostas`; nascida, as duas respostas até a interposição; aplicar aos demais Perfis, `test_a_declaracao_de_recurso_nasce_com_a_resposta_da_origem` |
| FR-11314 | tela da Retificação, `test_o_rotulo_do_vazio_diz_que_o_marco_sem_resposta_impede_o_ato` |
| FR-11315 | obrigatório, `test_a_conferencia_dos_prazos_com_o_cronograma_continua_sendo_aviso` |
| FR-11320 | janela, `test_sem_resposta_a_interposicao_e_recusada_e_nenhuma_peca_nasce` e `test_sem_resposta_a_acao_nao_e_oferecida_na_tela`; convergência, `test_a_ausencia_e_lida_como_a_negativa_e_nunca_como_recurso_sem_prazo` |
| FR-11321 | janela, os casos acima e `test_o_marco_que_nega_nao_oferece_a_acao_nem_aceita_a_interposicao`; marco removido, `test_removido_o_marco_o_prazo_que_a_divulgacao_citou_continua_valendo` |
| FR-11322 | janela, `test_sem_prazo_correndo_a_recusa_nao_diz_que_o_edital_nega` |
| FR-11323 | janela, `test_sem_resposta_o_parecer_le_recurso_nao_admitido` |
| FR-11324 | encerramento, `test_o_marco_sem_resposta_nao_impede_nem_adverte` |
| FR-11325 | janela, `test_a_peca_anterior_sem_prazo_continua_na_fila_como_foi_gravada` |
| FR-11326 | `contract/test_elevacao_degrau_8.py` e a contagem de degraus de `tests/contract/`, sem alteração |
| FR-11330 | definitivo, `test_o_definitivo_nao_pede_declaracao_e_nao_grava_nenhuma` e `test_o_marco_que_nega_o_recurso_publica_o_definitivo_sem_declaracao`; condução, `test_a_definitiva_nao_pede_declaracao_de_encerramento` e a prévia de `test_o_percurso_inteiro_da_divulgacao`; matriz, a coluna "não cabe" |
| FR-11331 | definitivo, `test_a_declaracao_enviada_e_recusada_e_nada_e_publicado` e `test_o_codigo_da_declaracao_exigida_deixou_de_existir`; condução, `test_a_declaracao_enviada_assim_mesmo_nao_publica_nada` |
| FR-11332 | definitivo, `test_recurso_pendente_impede_a_definitiva_e_nao_a_preliminar` e `test_decidido_o_recurso_a_definitiva_passa` |
| FR-11340 | semeia, `test_o_modelo_do_bolsista_esta_na_versao_2_e_ela_diz_que_nao_cabe`, `test_a_versao_1_do_bolsista_continua_no_catalogo_byte_a_byte` e `test_a_versao_2_do_bolsista_so_difere_da_1_na_resposta_do_recurso`; modelos, a aplicação até a submissão |
| FR-11341 | o registro em `doc/revisao-de-dominio-dos-modelos-de-referencia/bolsista-por-carta-e-entrevista-v2.md`, com a prévia |
| FR-11342 | semeia, `test_todo_marco_do_seed_demo_responde_o_recurso`, `test_o_seed_demo_nao_oferece_mais_a_ausencia` e `test_todo_marco_dos_cenarios_de_treinamento_responde_o_recurso` |
| FR-11343 | semeia, `test_a_versao_atual_de_todo_modelo_responde_o_recurso_em_todo_marco` |
| UX-3000, UX-3001, UX-3002 | cartão, os casos da FR-11303, da FR-11307 e da FR-11304 |
| UX-3003 | obrigatório, `test_a_recusa_nomeia_o_marco_e_o_perfil_e_diz_onde_resolver` e `test_na_retificacao_a_recusa_diz_onde_se_declara_ali`; cartão, a pendência da etapa |
| SC-5100 | obrigatório e API, nos dois atos |
| SC-5101 | janela, os casos da ausência — no dia e 400 dias depois; matriz, contra o definitivo e 400 dias depois |
| SC-5102 | matriz, `test_o_sorteio_que_admite_recurso_do_documento_ao_definitivo` e `test_o_sorteio_que_nao_admite_recurso_do_documento_ao_definitivo`; [verificacao.md](verificacao.md), a tela e o documento da demonstração |
| SC-5103 | cartão, `test_cada_resposta_diz_a_consequencia_em_linguagem_simples` |
| SC-5104 | humano, pendente (T053) |
| SC-5105 | [verificacao.md](verificacao.md), a suíte inteira contra PostgreSQL |
